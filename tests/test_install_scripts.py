"""Tests for the deployment scripts and the example configuration template.

These tests never install anything and never touch the real ~/.mailquery: they
validate syntax, help/plan output, the config template and the safety rules of
the installers.
"""

from __future__ import annotations

import atexit
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv
from pathlib import Path

import mailquery

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
INSTALL_SH = SCRIPTS_DIR / "install.sh"
INSTALL_PS1 = SCRIPTS_DIR / "install.ps1"
INSTALL_BAT = SCRIPTS_DIR / "install.bat"
SKILLS_DIR = REPO_ROOT / "skills"
SKILLS_INSTALL_SH = SKILLS_DIR / "install.sh"
SKILLS_INSTALL_PS1 = SKILLS_DIR / "install.ps1"
TEMPLATE = REPO_ROOT / "docs" / "config.example.toml"

#: Full ``mailquery -v`` line of the current package (derived from
#: ``mailquery.__version__``, never from a literal; includes the new ``drivers:`` part).
GOOD_VERSION = (
    f"mailquery {mailquery.__version__} (Python 3.14.0; "
    f"Windows 10.0.26200 AMD64; drivers: outlook {mailquery.__version__})"
)
#: Malformed ``mailquery -v`` line lacking the ``drivers:`` segment.
BAD_VERSION = f"mailquery {mailquery.__version__} (Python 3.14.0)"
#: A ``major.minor.patch`` version with an optional PEP 440 pre-release (``3.0.0a3``).
_VERSION = r"\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?"
#: ``3.0.0`` as the final release (the ``3.0.0a3`` pre-release is not published 3.0.0).
_FINAL_3_0_0 = r"\b3\.0\.0(?!(?:a|b|rc)\d)"

SH = shutil.which("sh")
PWSH = shutil.which("pwsh") or shutil.which("powershell")


# Isolation: no subprocess may see the user's real home.
_ISOLATED_HOME = tempfile.mkdtemp(prefix="mailquery-test-home-")
atexit.register(shutil.rmtree, _ISOLATED_HOME, ignore_errors=True)


def _env(home: Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    isolated = str(home) if home is not None else _ISOLATED_HOME
    env["HOME"] = isolated
    env["USERPROFILE"] = isolated
    return env


def _run_sh(*arguments: str, home: Path | None = None) -> subprocess.CompletedProcess[str]:
    assert SH is not None
    return subprocess.run(
        [SH, str(INSTALL_SH), *arguments],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=_env(home),
        timeout=60,
    )


class DeploymentFilesTest(unittest.TestCase):
    def test_expected_files_exist(self) -> None:
        for path in (INSTALL_SH, INSTALL_PS1, INSTALL_BAT, TEMPLATE):
            self.assertTrue(path.is_file(), f"missing {path}")
        self.assertTrue(os.access(INSTALL_SH, os.X_OK), "install.sh must be executable")

    def test_gitattributes_keeps_script_line_endings(self) -> None:
        content = (REPO_ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("*.sh text eol=lf", content)
        self.assertIn("*.ps1 text eol=crlf", content)
        self.assertIn("*.bat text eol=crlf", content)

    def test_bat_wrapper_delegates_to_powershell(self) -> None:
        content = INSTALL_BAT.read_text(encoding="utf-8")
        lowered = content.lower()
        self.assertIn("powershell", lowered)
        self.assertIn("install.ps1", content)
        self.assertIn("ERRORLEVEL", content)

    def test_ps1_exposes_expected_parameters(self) -> None:
        content = INSTALL_PS1.read_text(encoding="utf-8")
        for parameter in (
            "DryRun",
            "PrintConfig",
            "NoConfig",
            "ForceConfig",
            "Python",
            "FromGit",
            "Uninstall",
            "Purge",
        ):
            self.assertIn(f"${parameter}", content, parameter)
            self.assertIn(f"[switch]$" if parameter not in ("Python",) else "[string]$", content)


class ConfigTemplateTest(unittest.TestCase):
    def test_template_is_valid_toml_with_defaults(self) -> None:
        from mailquery.config import load_config

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            shutil.copy(TEMPLATE, home / "config.toml")
            config = load_config(home)

        self.assertEqual(config.scopes, ())
        self.assertFalse(config.has_scopes)
        self.assertEqual(config.logging.level, "info")
        self.assertEqual(config.logging.max_size_mb, 10)
        self.assertEqual(config.search.default_limit, 20)
        self.assertEqual(config.search.max_scan, 5000)
        self.assertEqual(config.search.max_age, "1y")
        self.assertEqual(config.search.max_age_seconds, 365 * 86400)
        self.assertEqual(config.new.default_limit, 100)
        self.assertEqual(config.new.lookback_seconds, 600)

    def test_template_has_no_active_scope_blocks(self) -> None:
        for lineno, line in enumerate(TEMPLATE.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("[scope"):
                self.assertTrue(
                    stripped.startswith("#"),
                    f"scope block must stay commented at line {lineno}: {stripped}",
                )

    def test_template_documents_every_configurable_section(self) -> None:
        content = TEMPLATE.read_text(encoding="utf-8")
        for section in ("[runtime.logging]", "[commands.search]", "[commands.new]", "[scope."):
            self.assertIn(section, content)


@unittest.skipUnless(SH is not None, "POSIX shell is not available")
class InstallShTest(unittest.TestCase):
    def test_syntax_is_valid(self) -> None:
        result = subprocess.run(
            [SH, "-n", str(INSTALL_SH)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_env(),
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_help_exits_zero(self) -> None:
        result = _run_sh("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Usage: scripts/install.sh", result.stdout)
        self.assertIn("--dry-run", result.stdout)
        self.assertIn("--print-config", result.stdout)

    def test_print_config_matches_template(self) -> None:
        result = _run_sh("--print-config")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, TEMPLATE.read_text(encoding="utf-8"))

    def test_dry_run_prints_plan_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            result = _run_sh("--dry-run", home=home)
            self.assertEqual(result.returncode, 0, result.stderr)
            combined = result.stdout + result.stderr
            self.assertIn("dry-run", combined.lower())
            self.assertIn("Deployment plan", combined)
            self.assertIn("config", combined)
            self.assertFalse((home / ".mailquery").exists(), "dry-run must not create the app home")

    def test_dry_run_with_no_config_mentions_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            result = _run_sh("--dry-run", "--no-config", home=home)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("skipped (--no-config)", result.stdout + result.stderr)

    def test_dry_run_uninstall_and_purge(self) -> None:
        result = _run_sh("--dry-run", "--uninstall", "--purge")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("uninstall", result.stderr.lower())
        self.assertIn("rm -rf", result.stderr)

    def test_unknown_option_is_usage_error(self) -> None:
        result = _run_sh("--unknown-option")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown option", result.stderr)

    def test_purge_requires_uninstall(self) -> None:
        result = _run_sh("--purge")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--purge requires --uninstall", result.stderr)

    def test_force_config_rejects_no_config(self) -> None:
        result = _run_sh("--force-config", "--no-config")
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot be combined", result.stderr)

    def test_dry_run_never_overwrites_existing_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            config_dir = home / ".mailquery"
            config_dir.mkdir(parents=True)
            existing = config_dir / "config.toml"
            existing.write_text("# user config\n", encoding="utf-8")
            result = _run_sh("--dry-run", home=home)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("already exists", result.stdout + result.stderr)
            self.assertEqual(existing.read_text(encoding="utf-8"), "# user config\n")


@unittest.skipUnless(PWSH is not None, "PowerShell is not available")
class InstallPs1Test(unittest.TestCase):
    def test_script_parses(self) -> None:
        assert PWSH is not None
        command = (
            "$errors = $null; "
            "[void][System.Management.Automation.Language.Parser]::ParseFile("
            f"'{INSTALL_PS1}', [ref]$null, [ref]$errors); "
            "if ($errors.Count -gt 0) { "
            "$errors | ForEach-Object { Write-Output $_.Message }; exit 1 }"
        )
        result = subprocess.run(
            [PWSH, "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_env(),
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_dry_run(self) -> None:
        assert PWSH is not None
        result = subprocess.run(
            [
                PWSH,
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(INSTALL_PS1),
                "-DryRun",
                "-NoConfig",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_env(),
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Deployment plan", result.stdout + result.stderr)


@unittest.skipUnless(sys.platform == "win32" and PWSH is not None, "UT-INS-01 runs only on win32 with PowerShell")
class InstallPs1FinalCheckTest(unittest.TestCase):
    """UT-INS-01: final check of install.ps1 with fake pipx and mailquery shims."""

    GOOD_VERSION = GOOD_VERSION
    BAD_VERSION = BAD_VERSION

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.mkdtemp(prefix="mailquery-ins-")
        cls.addClassCleanup(shutil.rmtree, cls._tmp, ignore_errors=True)
        cls.venvs = Path(cls._tmp) / "venvs"
        cls.venv = cls.venvs / "mailquery"
        venv.create(cls.venv, with_pip=False)
        cls.bin = Path(cls._tmp) / "bin"
        cls.bin.mkdir()
        (cls.bin / "pipx.cmd").write_text(
            "@echo off\r\n"
            'echo pipx %*>>"%MQ_FAKE_LOG%"\r\n'
            'if defined MQ_FAKE_STDERR echo %MQ_FAKE_STDERR% 1>&2\r\n'
            'if "%~1"=="list" if defined MQ_FAKE_LIST echo %MQ_FAKE_LIST%\r\n'
            'if "%~1"=="environment" echo %MQ_FAKE_VENVS%\r\n'
            "exit /b 0\r\n",
            encoding="ascii",
        )
        (cls.bin / "mailquery.cmd").write_text(
            "@echo off\r\n"
            'echo mailquery %*>>"%MQ_FAKE_LOG%"\r\n'
            'if "%~1"=="-v" goto version\r\n'
            "exit /b 0\r\n"
            ":version\r\n"
            "echo %MQ_FAKE_VERSION%\r\n"
            "exit /b %MQ_FAKE_VERSION_RC%\r\n",
            encoding="ascii",
        )

    def _site_packages_stub(self) -> Path:
        return self.venv / "Lib" / "site-packages" / "win32com"

    def _run(
        self,
        *,
        win32com_ok: bool,
        version: str,
        version_rc: int = 0,
        pipx_stderr: str = "",
        pipx_list: str = "",
    ):
        stub = self._site_packages_stub()
        shutil.rmtree(stub, ignore_errors=True)
        if win32com_ok:
            stub.mkdir(parents=True)
            (stub / "__init__.py").write_text("", encoding="utf-8")
        home = Path(tempfile.mkdtemp(prefix="home-", dir=self._tmp))
        log = Path(self._tmp) / "calls.log"
        log.write_text("", encoding="ascii")
        env = _env(home)
        env["PATH"] = str(self.bin) + os.pathsep + env.get("PATH", "")
        env["MQ_FAKE_LOG"] = str(log)
        env["MQ_FAKE_VENVS"] = str(self.venvs)
        env["MQ_FAKE_VERSION"] = version
        env["MQ_FAKE_VERSION_RC"] = str(version_rc)
        if pipx_stderr:
            env["MQ_FAKE_STDERR"] = pipx_stderr
        if pipx_list:
            env["MQ_FAKE_LIST"] = pipx_list
        assert PWSH is not None
        result = subprocess.run(
            [PWSH, "-NoProfile", "-NonInteractive", "-File", str(INSTALL_PS1)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=120,
        )
        return result, home, log.read_text(encoding="ascii")

    def test_ut_ins_01_01_win32com_import_failure_is_reported(self) -> None:
        """UT-INS-01.01: import win32com fails in the venv => hint and exit != 0."""
        result, _home, _calls = self._run(win32com_ok=False, version=self.GOOD_VERSION)
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("win32com", output)
        self.assertIn("pipx reinstall mailquery", output)

    def test_ut_ins_01_02_bad_version_output_is_reported(self) -> None:
        """UT-INS-01.02: mailquery -v fails or lacks 'drivers:' => hint and exit != 0."""
        wrong, _home, _calls = self._run(
            win32com_ok=True,
            version=self.BAD_VERSION,
        )
        wrong_output = wrong.stdout + wrong.stderr
        self.assertNotEqual(wrong.returncode, 0, wrong_output)
        self.assertIn("pipx reinstall mailquery", wrong_output)
        failing, _home, _calls = self._run(
            win32com_ok=True, version=self.GOOD_VERSION, version_rc=1
        )
        failing_output = failing.stdout + failing.stderr
        self.assertNotEqual(failing.returncode, 0, failing_output)
        self.assertIn("pipx reinstall mailquery", failing_output)

    def test_ut_ins_01_03_success_seeds_config_with_restricted_acl(self) -> None:
        """UT-INS-01.03: everything fine => exit 0 and config.toml seeded with a restricted ACL."""
        result, home, calls = self._run(win32com_ok=True, version=self.GOOD_VERSION)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertNotIn("only runs on macOS", output)
        config = home / ".mailquery" / "config.toml"
        self.assertTrue(config.is_file(), output)
        self.assertEqual(config.read_text(encoding="utf-8"), TEMPLATE.read_text(encoding="utf-8"))
        acl = subprocess.run(
            ["icacls", str(config)], capture_output=True, text=True, encoding="utf-8", timeout=30
        )
        self.assertEqual(acl.returncode, 0, acl.stderr)
        self.assertNotIn("(I)", acl.stdout, "inherited ACEs must be removed")
        self.assertIn(os.environ.get("USERNAME", ""), acl.stdout)
        self.assertIn("mailquery --help", calls)
        self.assertIn("mailquery doctor", calls)
        self.assertNotIn("Stop-Process -Name mailquery", output)

    def test_ut_ins_01_04_pipx_stderr_warning_does_not_break_detection(self) -> None:
        """UT-INS-01.04: stderr warnings from pipx do not break detection and print the lock hint."""
        result, _home, calls = self._run(
            win32com_ok=True,
            version=self.GOOD_VERSION,
            pipx_stderr="Failed to delete trash entry. You may need to delete it manually.",
            pipx_list=f"package mailquery {mailquery.__version__}, installed using Python 3.14.7",
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("pipx reinstall mailquery", calls)
        self.assertIn("check: win32com importable;", output)
        self.assertIn("mailquery mcp serve", output)
        self.assertIn("Stop-Process -Name mailquery", output)
        self.assertIn("Remove-Item -Force", output)


# --------------------------------------------------------------------------- #
# PKG-02 — packaging / version derivation (no bump)
# --------------------------------------------------------------------------- #


class InstallerVersionTest(unittest.TestCase):
    def test_pkg_02_02_good_version_is_the_full_current_version_line(self) -> None:
        """PKG-02.02: GOOD_VERSION is the full current ``-v`` line, derived (not just the version)."""
        version = mailquery.__version__
        self.assertTrue(GOOD_VERSION.startswith(f"mailquery {version} (Python "))
        self.assertIn(f"drivers: outlook {version})", GOOD_VERSION)
        self.assertNotRegex(GOOD_VERSION, _FINAL_3_0_0)
        self.assertRegex(
            GOOD_VERSION,
            rf"^mailquery {_VERSION} \(Python \d+\.\d+\.\d+; .+; "
            rf"drivers: outlook {_VERSION}\)$",
        )

    def test_install_ps1_version_check_accepts_good_and_rejects_bad_sample(self) -> None:
        """The install.ps1 version regex matches GOOD_VERSION and rejects BAD_VERSION."""
        ps1_text = INSTALL_PS1.read_text(encoding="utf-8")
        match = re.search(r'\$versionOutput\s+-notmatch\s+"([^"]+)"', ps1_text)
        self.assertIsNotNone(match, "install.ps1 must check $versionOutput with -notmatch")
        assert match is not None
        pattern = match.group(1)
        self.assertIsNotNone(re.search(pattern, GOOD_VERSION, re.IGNORECASE))
        self.assertIsNone(re.search(pattern, BAD_VERSION, re.IGNORECASE))


# --------------------------------------------------------------------------- #
# INS-SMOKE-01 — installers (AC-21)
# --------------------------------------------------------------------------- #


class InstallerSmokeTest(unittest.TestCase):
    def test_ins_smoke_01_01_installers_validate_and_dry_run(self) -> None:
        """INS-SMOKE-01.01: syntax/help/print-config/dry-run of the installers still pass."""
        if SH is None:
            self.skipTest("POSIX shell is not available")
        for script in (INSTALL_SH, SKILLS_INSTALL_SH):
            with self.subTest(script=script.name):
                result = subprocess.run(
                    [SH, "-n", str(script)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=_env(),
                    timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
        help_result = _run_sh("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        for option in ("--dry-run", "--print-config", "--no-config"):
            with self.subTest(option=option):
                self.assertIn(option, help_result.stdout)
        printed = _run_sh("--print-config")
        self.assertEqual(printed.returncode, 0, printed.stderr)
        self.assertEqual(printed.stdout, TEMPLATE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            dry = _run_sh("--dry-run", "--no-config", home=home)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("Deployment plan", dry.stdout + dry.stderr)
            self.assertFalse((home / ".mailquery").exists())
        if PWSH is not None:
            for script in (INSTALL_PS1, SKILLS_INSTALL_PS1):
                with self.subTest(script=script.name):
                    result = subprocess.run(
                        [
                            PWSH,
                            "-NoProfile",
                            "-NonInteractive",
                            "-Command",
                            "$errors = $null; "
                            "[void][System.Management.Automation.Language.Parser]::ParseFile("
                            f"'{script}', [ref]$null, [ref]$errors); "
                            "if ($errors.Count -gt 0) { exit 1 }",
                        ],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        env=_env(),
                        timeout=60,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_ins_smoke_01_02_template_documents_attachments_and_is_valid_toml(self) -> None:
        """INS-SMOKE-01.02: the config template documents [commands.attachments] and stays valid TOML."""
        import tomllib

        from mailquery.config import load_config

        template = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("# [commands.attachments]", template)
        for default in ("enabled = true", "max_file_size_mb = 100", "max_total_size_mb = 200", "max_count = 50"):
            with self.subTest(default=default):
                self.assertIn(default, template)
        self.assertEqual(tomllib.loads(template), {}, "the template keeps every section commented")
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / ".mailquery"
            home.mkdir()
            (home / "config.toml").write_text(template, encoding="utf-8")
            config = load_config(home)
        self.assertEqual(config.attachments.enabled, True)
        self.assertEqual(config.attachments.max_file_size_mb, 100)
        self.assertEqual(config.attachments.max_total_size_mb, 200)
        self.assertEqual(config.attachments.max_count, 50)

    def test_ins_smoke_01_03_installers_mention_plugins_and_keep_the_native_backend_check(self) -> None:
        """INS-SMOKE-01.03: installers mention `pipx inject`; `mailquery -v` checks the drivers list."""
        sh_text = INSTALL_SH.read_text(encoding="utf-8")
        ps1_text = INSTALL_PS1.read_text(encoding="utf-8")
        skills_sh = SKILLS_INSTALL_SH.read_text(encoding="utf-8")
        self.assertIn("pipx inject mailquery", sh_text)
        self.assertIn("pipx inject mailquery", ps1_text)
        self.assertIn("drivers:", ps1_text)
        self.assertIn("mailquery -v", ps1_text)
        self.assertIn("mailquery", skills_sh)


# --------------------------------------------------------------------------- #
# UT-INS-02 — installers show the deprecation notice (AC-151, RF-101)
# --------------------------------------------------------------------------- #


class InstallerDeprecationNoticeTest(unittest.TestCase):
    """UT-INS-02: the installers point at PyPI and the CLI subcommands."""

    NOTICE_TOKENS = (
        "pipx install mailquery",
        "uv tool install mailquery",
        "mailquery init",
        "mailquery mcp install",
        "mailquery skill install",
    )

    def _assert_notice(self, path: Path) -> None:
        content = path.read_text(encoding="utf-8")
        self.assertIn("deprecated", content.lower(), str(path))
        for token in self.NOTICE_TOKENS:
            with self.subTest(script=path.name, token=token):
                self.assertIn(token, content)

    def _run_sh_script(self, script: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        assert SH is not None
        return subprocess.run(
            [SH, str(script), *arguments],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_env(),
            timeout=60,
        )

    def _assert_sh_syntax(self, script: Path) -> None:
        assert SH is not None
        result = subprocess.run(
            [SH, "-n", str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_env(),
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def _assert_ps1_parses(self, script: Path) -> None:
        if PWSH is None:
            return
        command = (
            "$errors = $null; "
            "[void][System.Management.Automation.Language.Parser]::ParseFile("
            f"'{script}', [ref]$null, [ref]$errors); "
            "if ($errors.Count -gt 0) { exit 1 }"
        )
        result = subprocess.run(
            [PWSH, "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_env(),
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_ut_ins_02_01_scripts_install_sh_deprecation_notice(self) -> None:
        """UT-INS-02.01: scripts/install.sh carries the notice and keeps help/dry-run."""
        self._assert_notice(INSTALL_SH)
        if SH is None:
            self.skipTest("POSIX shell is not available")
        self._assert_sh_syntax(INSTALL_SH)
        help_result = _run_sh("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            dry = _run_sh("--dry-run", "--no-config", home=home)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            combined = dry.stdout + dry.stderr
            for token in self.NOTICE_TOKENS:
                with self.subTest(token=token):
                    self.assertIn(token, combined)
            self.assertFalse((home / ".mailquery").exists())

    def test_ut_ins_02_02_scripts_install_ps1_deprecation_notice(self) -> None:
        """UT-INS-02.02: scripts/install.ps1 carries the notice and still parses."""
        self._assert_notice(INSTALL_PS1)
        self._assert_ps1_parses(INSTALL_PS1)

    def test_ut_ins_02_03_scripts_install_bat_deprecation_notice(self) -> None:
        """UT-INS-02.03: scripts/install.bat carries the notice and keeps delegating."""
        self._assert_notice(INSTALL_BAT)
        self.assertIn("install.ps1", INSTALL_BAT.read_text(encoding="utf-8"))

    def test_ut_ins_02_04_skills_install_sh_deprecation_notice(self) -> None:
        """UT-INS-02.04: skills/install.sh carries the notice and keeps help/dry-run."""
        self._assert_notice(SKILLS_INSTALL_SH)
        if SH is None:
            self.skipTest("POSIX shell is not available")
        self._assert_sh_syntax(SKILLS_INSTALL_SH)
        help_result = self._run_sh_script(SKILLS_INSTALL_SH, "--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills"
            dry = self._run_sh_script(SKILLS_INSTALL_SH, "--dry-run", "--path", str(target))
            self.assertEqual(dry.returncode, 0, dry.stderr)
            combined = dry.stdout + dry.stderr
            for token in self.NOTICE_TOKENS:
                with self.subTest(token=token):
                    self.assertIn(token, combined)
            self.assertFalse(target.exists())

    def test_ut_ins_02_05_skills_install_ps1_deprecation_notice(self) -> None:
        """UT-INS-02.05: skills/install.ps1 carries the notice and still parses."""
        self._assert_notice(SKILLS_INSTALL_PS1)
        self._assert_ps1_parses(SKILLS_INSTALL_PS1)


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
