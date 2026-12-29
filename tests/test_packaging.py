"""TC-06, PKG-01, PKG-02, PKG-03, PKG-04, DOC-07, DOC-16 and DOC-28: packaging,
dependencies, embedded resources and consumer documents.

``develop`` carries a development pre-release declared only in
``mailquery.__version__``, not yet released: the tests derive every expected
version from the package instead of pinning a literal (PKG-02).
"""

import contextlib
import importlib.metadata
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

import mailquery
from mailquery import resources
from mailquery.backends.registry import BackendRegistry, package_version

from tests.fakes.plugin import FakeEntryPoint
from tests.test_smoke import version_line_regex

try:
    from mailquery import cli
except ImportError:  # the command parser imports the configuration CLI module
    cli = None

ROOT = Path(__file__).resolve().parent.parent
ENTRY_POINT_GROUP = "mailquery.backends"
EXPECTED_TARGETS = {
    "apple_mail": "mailquery_plugins.apple_mail:AppleMailBackend",
    "outlook": "mailquery_plugins.outlook:OutlookBackend",
}
CSS_INLINE_REQUIREMENT = "css-inline~=0.23.1"
ADVISORIES_URL = "https://github.com/Stranger6667/css-inline/security/advisories"


def _load() -> dict:
    with open(ROOT / "pyproject.toml", "rb") as fh:
        return tomllib.load(fh)


def _is_git_worktree() -> bool:
    """A linked worktree has a ``.git`` file; the main checkout has a ``.git`` directory."""
    return (ROOT / ".git").is_file()


def _assert_version_from_package(case: unittest.TestCase) -> None:
    """``pyproject.toml`` has no literal version: it reads ``mailquery.__version__``."""
    document = _load()
    case.assertNotIn("version", document["project"])
    case.assertIn("version", document["project"].get("dynamic", []))
    case.assertEqual(
        document["tool"]["setuptools"]["dynamic"]["version"],
        {"attr": "mailquery.__version__"},
    )


def _readme(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    """Body of the level-2 section whose heading line contains ``heading``."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.startswith("## ") and heading in line:
            start = index
            break
    if start is None:
        return ""
    body = []
    for line in lines[start + 1:]:
        if line.startswith("## ") or line.startswith("# "):
            break
        body.append(line)
    return "\n".join(body)


def _subsection(text: str, heading: str) -> str:
    """Body of the level-3 subsection whose heading line contains ``heading``."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.startswith("### ") and heading in line:
            start = index
            break
    if start is None:
        return ""
    body = []
    for line in lines[start + 1:]:
        if line.startswith("### ") or line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def _installed_version() -> str | None:
    try:
        return importlib.metadata.version("mailquery")
    except importlib.metadata.PackageNotFoundError:
        return None


def _assert_installed_version(case: unittest.TestCase, installed: str | None) -> None:
    """Compare ``__version__`` with the installed distribution, skipping stale worktrees."""
    if installed is None:
        return
    if _is_git_worktree() and installed != mailquery.__version__:
        case.skipTest(
            "worktree editable metadata differs from __version__; "
            "the main checkout refresh checks it after integration"
        )
    case.assertEqual(installed, mailquery.__version__)


class PackagingTests(unittest.TestCase):
    def test_tc_06_01_version_entry_points_and_console_script(self):
        """TC-06.01: version read from the package, entry point group and console script."""
        project = _load()["project"]
        _assert_version_from_package(self)
        self.assertEqual(mailquery.__version__.split(".")[0], "3", "develop carries the 3.x major")
        self.assertEqual(
            project.get("entry-points", {}).get(ENTRY_POINT_GROUP), EXPECTED_TARGETS
        )
        self.assertEqual(project["scripts"], {"mailquery": "mailquery.cli:main"})
        self.assertGreaterEqual(self._requires_python(project["requires-python"]), (3, 11))

    @staticmethod
    def _requires_python(spec: str) -> tuple[int, int]:
        m = re.fullmatch(r"\s*>=\s*(\d+)\.(\d+)(?:\.\d+)?\s*", spec)
        assert m is not None, spec
        return int(m.group(1)), int(m.group(2))

    def test_tc_06_02_version_matches_metadata_and_entry_points_resolve(self):
        """TC-06.02: ``__version__`` matches the distribution; injected metadata resolves both drivers."""
        installed = _installed_version()
        _assert_installed_version(self, installed)
        injected = [FakeEntryPoint(name, target) for name, target in EXPECTED_TARGETS.items()]
        declared = BackendRegistry(entry_points=injected).declared(
            sorted(EXPECTED_TARGETS)
        )
        self.assertEqual({item["driver"] for item in declared}, set(EXPECTED_TARGETS))
        self.assertEqual({item["plugin_api"] for item in declared}, {1})

    def test_tc_06_03_runtime_dependencies_are_css_inline_and_pywin32(self):
        """TC-06.03: the runtime dependencies are css-inline and the Windows-only pywin32."""
        deps = _load()["project"]["dependencies"]
        norm = [re.sub(r"\s+", "", d).replace("'", '"') for d in deps]
        self.assertEqual(norm, [CSS_INLINE_REQUIREMENT, 'pywin32;sys_platform=="win32"'])


class PluginPackagingTests(unittest.TestCase):
    def test_pkg_01_01_pyproject_declares_the_backend_entry_point_group(self) -> None:
        """PKG-01.01: ``mailquery.backends`` declares apple_mail and outlook with their targets."""
        groups = _load()["project"].get("entry-points", {})
        self.assertIn(ENTRY_POINT_GROUP, groups)
        self.assertEqual(groups[ENTRY_POINT_GROUP], EXPECTED_TARGETS)

    def test_pkg_01_02_installed_metadata_matches_injected_and_static_metadata(self) -> None:
        """PKG-01.02: pyproject declares both plugin entry points; installed metadata matches it."""
        declared_targets = _load()["project"]["entry-points"][ENTRY_POINT_GROUP]
        self.assertEqual(declared_targets, EXPECTED_TARGETS)
        injected = [
            FakeEntryPoint(name, target)
            for name, target in EXPECTED_TARGETS.items()
        ]
        registry = BackendRegistry(entry_points=injected)
        drivers = sorted(EXPECTED_TARGETS)
        self.assertEqual(
            {item["driver"]: item["plugin_api"] for item in registry.declared(drivers)},
            {driver: 1 for driver in drivers},
        )
        installed = {
            entry.name: entry.value
            for entry in importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
        }
        if not installed:
            self.skipTest(
                "the installed mailquery distribution does not expose "
                f"{ENTRY_POINT_GROUP} (stale editable install; reinstall to exercise this case)"
            )
        if installed != declared_targets and _is_git_worktree():
            self.skipTest(
                "worktree editable metadata differs from pyproject.toml; "
                "the main checkout refresh checks it after integration"
            )
        self.assertEqual(installed, declared_targets)

    def test_pkg_01_03_version_and_console_script_are_unchanged(self) -> None:
        """PKG-01.03: the version is read from ``mailquery.__version__``; console script unchanged."""
        project = _load()["project"]
        _assert_version_from_package(self)
        _assert_installed_version(self, package_version())
        self.assertEqual(project["scripts"], {"mailquery": "mailquery.cli:main"})


class ReleasePackagingTests(unittest.TestCase):
    def test_pkg_02_01_packaging_is_ready_without_a_version_bump(self) -> None:
        """PKG-02.01: entry points/console script are final and the version is the development major."""
        project = _load()["project"]
        _assert_version_from_package(self)
        self.assertEqual(project["scripts"], {"mailquery": "mailquery.cli:main"})
        self.assertEqual(project.get("entry-points", {}).get(ENTRY_POINT_GROUP), EXPECTED_TARGETS)
        self.assertEqual(mailquery.__version__.split(".")[0], "3")
        installed = _installed_version()
        _assert_installed_version(self, installed)

    def test_pkg_02_03_smoke_install_version_regex_is_derived_from_the_package(self) -> None:
        """PKG-02.03: SMOKE-INSTALL.02 accepts the current ``-v`` line without a literal version."""
        backend = "outlook" if sys.platform == "win32" else "apple_mail"
        version = mailquery.__version__
        line = (
            f"mailquery {version} (Python 3.14.0; "
            f"Windows 10.0.26200 AMD64; drivers: {backend} {version})\n"
        )
        self.assertRegex(line, version_line_regex(backend))
        both = (
            f"mailquery {version} (Python 3.14.0; "
            f"Darwin 27.0.0 arm64; drivers: apple_mail {version}, outlook {version})\n"
        )
        for driver in ("apple_mail", "outlook"):
            with self.subTest(driver=driver):
                self.assertRegex(both, version_line_regex(driver))
        if version != "2.0.0":
            stale = (
                f"mailquery 2.0.0 (Python 3.14.0; "
                f"Windows 10.0.26200 AMD64; drivers: {backend} 2.0.0)\n"
            )
            self.assertNotRegex(stale, version_line_regex(backend))


class DependencyPackagingTests(unittest.TestCase):
    def test_pkg_03_01_css_inline_is_a_patch_range_without_a_platform_marker(self) -> None:
        """PKG-03.01: the css-inline entry is the literal patch range ``css-inline~=0.23.1``."""
        deps = _load()["project"]["dependencies"]
        entries = [dep for dep in deps if dep.strip().lower().startswith("css-inline")]
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry, CSS_INLINE_REQUIREMENT)
        self.assertNotIn("==", entry)
        self.assertNotIn(">=", entry)
        self.assertNotIn(";", entry)
        self.assertNotIn("<", entry)

    def test_pkg_03_02_pywin32_is_the_only_windows_marker(self) -> None:
        """PKG-03.02: pywin32 is the only dependency with the ``sys_platform == "win32"`` marker."""
        deps = _load()["project"]["dependencies"]
        marked = [dep for dep in deps if ";" in dep]
        self.assertEqual(marked, ['pywin32; sys_platform == "win32"'])

    def test_pkg_03_03_coverage_configuration_guards_the_suite(self) -> None:
        """PKG-03.03: the 85 % gate, branch coverage, the source packages and no runtime dependency."""
        data = _load()
        self.assertEqual(data["tool"]["coverage"]["report"]["fail_under"], 85)
        self.assertIs(data["tool"]["coverage"]["run"]["branch"], True)
        self.assertEqual(
            data["tool"]["coverage"]["run"]["source"],
            ["src/mailquery", "src/mailquery_plugins"],
        )
        deps = data["project"]["dependencies"]
        self.assertFalse(any("coverage" in dep for dep in deps), deps)


class ReadmeCssInlineTests(unittest.TestCase):
    def test_doc_07_01_readme_has_the_css_inline_security_update(self) -> None:
        """DOC-07.01: README.md documents the css-inline security update procedure."""
        section = _section(_readme("README.md"), "Install, upgrade and uninstall")
        body = _subsection(section, "Security update of `css-inline`")
        self.assertTrue(body)
        for command in (
            "pipx runpip mailquery show css-inline",
            'pipx runpip mailquery install --upgrade "css-inline~=0.23.1"',
            "pipx reinstall mailquery",
            'pipx runpip mailquery install "css-inline==',
        ):
            self.assertIn(command, body)
        self.assertIn(ADVISORIES_URL, body)

    def test_doc_07_02_spanish_readme_has_the_css_inline_security_update(self) -> None:
        """DOC-07.02: README.es.md documents the css-inline security update procedure."""
        section = _section(_readme("README.es.md"), "Instalar, actualizar y desinstalar")
        body = _subsection(section, "Actualización de seguridad de `css-inline`")
        self.assertTrue(body)
        for command in (
            "pipx runpip mailquery show css-inline",
            'pipx runpip mailquery install --upgrade "css-inline~=0.23.1"',
            "pipx reinstall mailquery",
            'pipx runpip mailquery install "css-inline==',
        ):
            self.assertIn(command, body)
        self.assertIn(ADVISORIES_URL, body)

    def test_doc_07_03_both_readmes_name_css_inline_where_it_is_needed(self) -> None:
        """DOC-07.03: both READMEs name css-inline in the intro, requirements and test steps."""
        for name, requirements, tests in (
            ("README.md", "Requirements", "Running the tests"),
            ("README.es.md", "Requisitos", "Ejecutar los tests"),
        ):
            text = _readme(name)
            intro = text.split("\n## ", 1)[0]
            self.assertIn("css-inline", intro, name)
            self.assertIn("css-inline", _section(text, requirements), name)
            test_steps = _section(text, tests)
            self.assertIn("css-inline", test_steps, name)
            self.assertIn("coverage run", test_steps, name)
            self.assertIn("coverage report", test_steps, name)

    def test_doc_07_04_readmes_drop_the_standard_library_only_claim(self) -> None:
        """DOC-07.04: neither README claims the tool uses the standard library only."""
        for name in ("README.md", "README.es.md"):
            flat = " ".join(_readme(name).lower().split())
            self.assertNotIn("standard library only", flat, name)
            self.assertNotIn("solo biblioteca estándar", flat, name)


class JsonLogDocumentationTests(unittest.TestCase):
    """DOC-18.01: the two READMEs document the optional JSON Lines log."""

    def test_doc_18_01_readmes_document_the_json_log(self) -> None:
        """DOC-18.01: both READMEs document [runtime.logging].json, mailquery.jsonl and one active format per run."""
        for name, section, sentence in (
            (
                "README.md",
                "Logs and privacy",
                "Each run writes only the file of the active format",
            ),
            (
                "README.es.md",
                "Logs y privacidad",
                "Cada ejecución escribe solo el archivo de su formato",
            ),
        ):
            text = _readme(name)
            flat = " ".join(text.split())
            self.assertIn("[runtime.logging].json", text, name)
            self.assertIn("mailquery.jsonl", text, name)
            self.assertIn(sentence, flat, name)
            body = _section(text, section)
            for needle in ("mailquery.log", "mailquery.jsonl", "ts", "traceback"):
                self.assertIn(needle, body, f"{name} {section}")
            row = next(
                line for line in text.splitlines() if line.startswith("| `E_INTERNAL` (1)")
            )
            self.assertIn("mailquery.log", row, name)
            self.assertIn("mailquery.jsonl", row, name)


#: Obsolete Outlook uid texts that the consumer documents must not carry.
OBSOLETE_UID_TEXTS = (
    "expected an uppercase hexadecimal EntryID",
    "mailquery show outlook:00000000A1B2C3D4",
    "`show` never writes",
    "`show` nunca escribe",
    "show never writes",
    "EntryID largo",
    "long EntryID",
    "EntryID hexadecimal",
)
#: An example uid must not print the EntryID as an uppercase hexadecimal string.
UPPERCASE_UID_EXAMPLE = re.compile(r"outlook:[0-9A-F]{6,}")
#: Placeholder for the native form, admitted only where the option is documented.
NATIVE_ID_MARKER = "outlook:<EntryID>"


class McpDocumentationTests(unittest.TestCase):
    """DOC-17 — README and skill documentation of the MCP server."""

    def test_doc_17_01_readmes_document_registration_tools_and_permissions(self) -> None:
        """DOC-17.01: both READMEs document registration, tools, parameter mapping and permissions."""
        for name in ("README.md", "README.es.md"):
            with self.subTest(document=name):
                text = _readme(name)
                self.assertIn(
                    "claude mcp add --scope user mailquery -- mailquery mcp serve", text
                )
                self.assertIn("mcpServers", text)
                self.assertIn('"command": "mailquery"', text)
                self.assertIn('"args": ["mcp", "serve"]', text)
                for tool in ("search", "new", "show", "attachment", "mailboxes", "doctor"):
                    self.assertIn(tool, text)
                self.assertIn("include_mailbox", text)
                self.assertIn("--include-mailbox", text)
        english = _readme("README.md")
        self.assertIn("Full Disk Access", english)
        self.assertIn("same session", english)
        self.assertIn("integrity level", english)
        spanish = _readme("README.es.md")
        self.assertIn("Acceso total al disco", spanish)
        self.assertIn("misma sesión", spanish)
        self.assertIn("nivel de integridad", spanish)

    def test_doc_17_02_skill_uses_mcp_tools_when_available(self) -> None:
        """DOC-17.02: the skill prefers the MCP tools and deduces the exit code from error.code."""
        skill = (ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")
        flat = " ".join(skill.split())
        self.assertIn("MCP tools", flat)
        self.assertIn("use its tools instead of the CLI", flat)
        self.assertIn("`code`", flat)
        self.assertIn("`errors`", flat)
        self.assertIn("mcp serve", flat)

    @unittest.skipIf(cli is None, "the CLI command parser is unavailable")
    def test_doc_17_03_no_six_command_wording(self) -> None:
        """DOC-17.03: READMEs, skill, skills README and helps say no 'six commands'."""
        documents = [
            _readme("README.md"),
            _readme("README.es.md"),
            (ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8"),
            (ROOT / "skills" / "README.md").read_text(encoding="utf-8"),
        ]
        for text in documents:
            self.assertNotIn("six commands", text.lower())
            self.assertNotIn("seis comandos", text.lower())
        for argv in (["--help"], ["mcp", "--help"], ["mcp", "serve", "--help"]):
            stdout = io.StringIO()
            with (
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as raised,
            ):
                cli.build_parser().parse_args(argv)
            self.assertEqual(raised.exception.code, 0)
            self.assertNotIn("six commands", stdout.getvalue().lower())
            self.assertNotIn("seis comandos", stdout.getvalue().lower())


class ConsumerDocumentsTests(unittest.TestCase):
    """DOC-16: the consumer documents of the Outlook short uid and of the version."""

    @staticmethod
    def _consumer_documents() -> list[tuple[str, str]]:
        paths = [
            ROOT / "README.md",
            ROOT / "README.es.md",
            ROOT / "skills" / "mailquery" / "SKILL.md",
            ROOT / "docs" / "INTERFACES.md",
        ]
        paths += sorted((ROOT / "docs" / "recipes").glob("*.md"))
        paths += sorted((ROOT / "docs" / "security").glob("*.md"))
        return [
            (str(path.relative_to(ROOT)), path.read_text(encoding="utf-8"))
            for path in paths
        ]

    def test_doc_16_01_readmes_document_the_native_id_debugging_option(self) -> None:
        """DOC-16.01: both READMEs present ``--show-native-id`` as a debugging option; the skill omits it."""
        for name, phrase in (
            ("README.md", "debugging option"),
            ("README.es.md", "opción de depuración"),
        ):
            show = _subsection(_readme(name), "mailquery show")
            self.assertTrue(show, name)
            self.assertIn("--show-native-id", show, name)
            self.assertIn(phrase, show, name)
            self.assertIn("EntryID", show, name)
        skill = (ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("show-native-id", skill)

    def test_doc_16_02_consumer_documents_drop_the_obsolete_uid_texts(self) -> None:
        """DOC-16.02: consumer documents carry no obsolete uid text; the native marker only documents the option."""
        for name, text in self._consumer_documents():
            for phrase in OBSOLETE_UID_TEXTS:
                self.assertNotIn(phrase, text, f"{name}: {phrase}")
            self.assertIsNone(UPPERCASE_UID_EXAMPLE.search(text), name)
            for match in re.finditer(re.escape(NATIVE_ID_MARKER), text):
                window = text[max(0, match.start() - 400):match.start()]
                self.assertIn(
                    "--show-native-id",
                    window,
                    f"{name}: {NATIVE_ID_MARKER} outside the option description",
                )

    def test_doc_16_03_version_is_declared_only_in_the_package(self) -> None:
        """DOC-16.03: no consumer document nor the PRD repeats a pre-release number of the version."""
        _assert_version_from_package(self)
        release = re.match(r"\d+\.\d+\.\d+", mailquery.__version__)
        assert release is not None, mailquery.__version__
        pre_release = re.compile(
            re.escape(release.group(0)) + r"(?:(?:a|b|rc)\d+|-(?:alpha|beta|rc)\.\d+)"
        )
        documents = [ROOT / "README.md", ROOT / "README.es.md", ROOT / "docs" / "INTERFACES.md"]
        documents += sorted((ROOT / "docs" / "security").rglob("*.md"))
        documents += [
            path
            for path in sorted((ROOT / "docs" / "prd").rglob("*.md"))
            if path.name not in ("HISTORIAL.md", "D-registro-decisiones.md")
        ]
        for path in documents:
            with self.subTest(document=path.relative_to(ROOT).as_posix()):
                self.assertIsNone(pre_release.search(path.read_text(encoding="utf-8")))

    def test_doc_16_04_readmes_describe_the_native_id_cache(self) -> None:
        """DOC-16.04: both READMEs document ``~/.mailquery/db/cache.db`` and that uninstalling keeps it."""
        for name, section_heading, cache_phrase in (
            ("README.md", "Install, upgrade and uninstall", "native id cache"),
            ("README.es.md", "Instalar, actualizar y desinstalar", "caché de ids nativos"),
        ):
            text = _readme(name)
            self.assertIn("~/.mailquery/db/", text, name)
            self.assertIn("cache.db", text, name)
            self.assertIn(cache_phrase, text, name)
            section = _section(text, section_heading)
            self.assertIn("pipx uninstall", section, name)
            self.assertIn("cache.db", section, name)


class SearchMaxAgeDocumentationTests(unittest.TestCase):
    """DOC-26 — ``--since`` mandatory and ``[commands.search].max_age`` in the consumer documents (AC-128)."""

    READMES = ("README.md", "README.es.md")
    #: Any ``mailquery search `` occurrence in the consumer documents.
    SEARCH_INVOCATION = re.compile(r"mailquery search ")

    @staticmethod
    def _skill() -> str:
        return (ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")

    def test_doc_26_01_config_example_declares_max_age_and_loads(self) -> None:
        """DOC-26.01: config.example.toml declares ``max_age = "1y"`` with ``"none"`` and ``3mo``, and uncommenting ``[commands.search]`` loads."""
        from mailquery.config import load_config

        template = (ROOT / "docs" / "config.example.toml").read_text(encoding="utf-8")
        lines = template.splitlines()
        start = next(i for i, line in enumerate(lines) if line.strip() == "# [commands.search]")
        end = next(
            i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("# [")
        )
        block = "\n".join(lines[start:end])
        self.assertIn('# max_age = "1y"', block)
        self.assertIn('"none"', block)
        self.assertIn("1d..100y", block)
        self.assertIn("3mo", block)
        uncommented = []
        for index, line in enumerate(lines):
            if (
                start <= index < end
                and (
                    line.strip() == "# [commands.search]"
                    or re.match(r"^# (?:default_limit|max_scan|max_age) =", line) is not None
                )
            ):
                uncommented.append(line.lstrip("# "))
            else:
                uncommented.append(line)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "config.toml").write_text("\n".join(uncommented), encoding="utf-8")
            config = load_config(home)
        self.assertEqual(config.search.default_limit, 20)
        self.assertEqual(config.search.max_scan, 5000)
        self.assertEqual(config.search.max_age, "1y")
        self.assertEqual(config.search.max_age_seconds, 365 * 86400)

    def test_doc_26_02_readmes_document_since_max_age_and_the_error(self) -> None:
        """DOC-26.02: both READMEs document mandatory ``--since``, ``[commands.search].max_age``, ``E_TIME_OUT_OF_RANGE`` and ``3mo``; no ``E_UNBOUNDED_SCAN``."""
        needles = {
            "README.md": (
                "`--since` is **mandatory**",
                "[commands.search].max_age",
                "E_TIME_OUT_OF_RANGE",
                "--since 3mo",
                '"none"',
            ),
            "README.es.md": (
                "`--since` es **obligatorio**",
                "[commands.search].max_age",
                "E_TIME_OUT_OF_RANGE",
                "--since 3mo",
                '"none"',
            ),
        }
        for name, group in needles.items():
            text = _readme(name)
            for needle in group:
                self.assertIn(needle, text, f"{name} lacks {needle!r}")
            self.assertNotIn("E_UNBOUNDED_SCAN", text, name)

    def test_doc_26_03_skill_documents_since_max_age_and_the_agent_rule(self) -> None:
        """DOC-26.03: the skill documents mandatory ``--since``, ``[commands.search].max_age``, ``E_TIME_OUT_OF_RANGE`` and the ``3mo`` rule; no ``E_UNBOUNDED_SCAN``."""
        skill = self._skill()
        for needle in (
            "`--since` is mandatory",
            "[commands.search].max_age",
            "E_TIME_OUT_OF_RANGE",
            "--since 3mo",
            "never try to bypass `[commands.search].max_age`",
        ):
            self.assertIn(needle, skill, needle)
        self.assertIn(
            "ask the user before searching further back",
            " ".join(skill.split()),
            "the agent must ask the user before searching further back",
        )
        self.assertNotIn("E_UNBOUNDED_SCAN", skill)

    def test_doc_26_04_search_examples_always_include_since(self) -> None:
        """DOC-26.04: every ``mailquery search `` example in the READMEs and the skill includes ``--since``."""
        documents = [
            (name, _readme(name)) for name in self.READMES
        ] + [("skills/mailquery/SKILL.md", self._skill())]
        for name, text in documents:
            for match in self.SEARCH_INVOCATION.finditer(text):
                rest = text[match.end():].split("\n", 1)[0]
                if "--since " in rest or rest.startswith("--since="):
                    continue
                lineno = text[:match.start()].count("\n") + 1
                line = text.splitlines()[lineno - 1]
                self.fail(f"{name}:{lineno}: 'mailquery search' without --since: {line!r}")

    def test_doc_26_05_modified_tables_keep_their_title(self) -> None:
        """DOC-26.05: the tables touched by DOC-26 (exit codes and troubleshooting in both READMEs, the skill command table) carry a title line above."""
        sections = {
            "README.md": ("Exit codes", "Troubleshooting"),
            "README.es.md": ("Códigos de salida", "Problemas típicos"),
        }
        for name, headings in sections.items():
            text = _readme(name)
            for heading in headings:
                body = _section(text, heading)
                self.assertTrue(body, f"{name}: section {heading!r} not found")
                self.assertEqual(
                    self._untitled_tables(body),
                    [],
                    f"{name} {heading}: tables without a title",
                )
        skill = self._skill()
        self.assertEqual(
            self._untitled_tables(skill),
            [],
            "skills/mailquery/SKILL.md: table without a title",
        )

    @staticmethod
    def _untitled_tables(text: str) -> list[int]:
        """Numbers of the first row of each table block without a title line above (blank lines allowed)."""
        lines = text.splitlines()
        problems: list[int] = []
        for index, line in enumerate(lines):
            if not line.lstrip().startswith("|"):
                continue
            if index > 0 and lines[index - 1].lstrip().startswith("|"):
                continue
            above = index - 1
            while above >= 0 and not lines[above].strip():
                above -= 1
            if above < 0 or not (
                lines[above].startswith("**Table: ") or lines[above].startswith("**Tabla: ")
            ):
                problems.append(index + 1)
        return problems


class SearchTextAnyDocumentationTests(unittest.TestCase):
    """DOC-27: the consumer documents describe the disjunctive body filter ``--text-any``."""

    READMES = ("README.md", "README.es.md")

    #: Claims the disjunctive body filter retires.
    FORBIDDEN = (
        re.compile(r"`--text`\s+is\s+the\s+only\s+(?:body\s+)?filter", re.IGNORECASE),
        re.compile(
            r"`--text`\s+es\s+el\s+único\s+(?:filtro\s+de\s+)?cuerpo", re.IGNORECASE
        ),
        re.compile(r"\brepeatable\s+flags\s+are\s+AND\b"),
        re.compile(r"\bRepetir\s+un\s+flag\s+también\s+es\s+AND\b"),
        re.compile(r"\bthere\s+is\s+no\s+OR\b", re.IGNORECASE),
        re.compile(r"\bno\s+hay\s+OR\b", re.IGNORECASE),
    )

    #: Sentences that assert AND repetition of the positive filters.
    AND_CLAIM = re.compile(
        r"(?:positive filters?|filtros positivos)[^.!?]*\bAND\b", re.IGNORECASE
    )

    @staticmethod
    def _skill() -> str:
        """Text of the installed skill document."""
        return (ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")

    def _documents(self) -> list[tuple[str, str]]:
        """Name and text of the three consumer documents."""
        return [(name, _readme(name)) for name in self.READMES] + [
            ("skills/mailquery/SKILL.md", self._skill())
        ]

    @staticmethod
    def _flat(text: str) -> str:
        """Text with every run of whitespace collapsed to one space."""
        return " ".join(text.split())

    def test_doc_27_01_readmes_document_the_body_or_filter(self) -> None:
        """DOC-27.01: both READMEs document --text-any (text_any in MCP), its OR semantics,
        the AND combination with --text, max_scan and the anti-bloat guidance."""
        shared = (
            "`--text-any`",
            "`text_any`",
            "[commands.search].max_scan",
            "E_SCAN_TOO_LARGE",
            "`--count`",
            "`--group-by`",
            "`show`",
        )
        english = (
            "repeating `--text-any` is OR",
            "combine with AND",
            "do not raise `--limit`",
        )
        spanish = (
            "repetir `--text-any` es OR",
            "se combinan con AND",
            "no subas `--limit`",
        )
        for name, extra in (("README.md", english), ("README.es.md", spanish)):
            with self.subTest(name=name):
                flat = self._flat(_readme(name))
                for needle in shared + extra:
                    self.assertIn(needle, flat, f"{name} lacks {needle!r}")

    def test_doc_27_02_skill_documents_the_body_or_filter(self) -> None:
        """DOC-27.02: the skill documents --text-any, text_any, the AND combination
        with --text and the anti-bloat guidance."""
        flat = self._flat(self._skill())
        for needle in (
            "`--text-any`",
            "`text_any`",
            "Repeated `--text-any` is OR",
            "combine with AND",
            "Do not raise `--limit`",
            "`--count`",
            "`--group-by`",
            "`show`",
        ):
            self.assertIn(needle, flat, f"the skill lacks {needle!r}")

    def test_doc_27_03_text_any_examples_include_since(self) -> None:
        """DOC-27.03: every search example that uses --text-any in the READMEs and the skill also passes --since."""
        for name, text in self._documents():
            checked = 0
            for line in text.splitlines():
                stripped = line.strip()
                if "mailquery search " not in stripped or "--text-any" not in stripped:
                    continue
                checked += 1
                self.assertIn(
                    "--since",
                    stripped,
                    f"{name}: --text-any example without --since: {stripped!r}",
                )
            self.assertGreater(checked, 0, f"{name}: no --text-any example found")

    def test_doc_27_04_no_obsolete_body_filter_claims(self) -> None:
        """DOC-27.04: no consumer document claims that --text is the only body filter
        or that every positive filter repeats with AND without the --text-any exception."""
        for name, text in self._documents():
            flat = self._flat(text)
            for pattern in self.FORBIDDEN:
                match = pattern.search(flat)
                self.assertIsNone(match, f"{name}: {match.group(0) if match else ''}")
            for sentence in re.split(r"(?<=[.!?])\s+", flat):
                if not self.AND_CLAIM.search(sentence):
                    continue
                self.assertIn(
                    "`--text-any`",
                    sentence,
                    f"{name}: AND claim without the --text-any exception: {sentence!r}",
                )


class SearchMatchesDocumentationTests(unittest.TestCase):
    """DOC-28: the consumer documents describe the match context of ``search --matches``."""

    READMES = ("README.md", "README.es.md")

    #: Literal help line of ``--matches`` in ``search --help``.
    HELP = (
        "include a context snippet and hit count for each --text match "
        "(requires --text; not valid with --count)"
    )

    #: Needles common to the English and the Spanish README.
    SHARED = (
        "`--matches`",
        "`matches`",
        "`matches[]`",
        "`pattern`",
        "`in`",
        "`text`",
        "`hits`",
        "`--text`",
        "`--count`",
        "`--fields`",
        "`--fields all`",
        "`--keep-quoted`",
        "`--group-by`",
        "`--max-bytes`",
        "`--strip-links`",
        "`W_HIDDEN_CONTENT`",
        "`E_USAGE`",
        "`show`",
    )

    #: Needles that only the English README carries.
    ENGLISH = (
        "requires at least one non-empty `--text` pattern",
        "cannot be combined with `--count`",
        "in the same call, instead of one `show` per row or repeated body searches",
    )

    #: Needles that only the Spanish README carries.
    SPANISH = (
        "Requiere al menos un patrón `--text` no vacío",
        "no se puede combinar con `--count`",
        "en lugar de un `show` por fila o de repetir búsquedas de cuerpo",
    )

    #: Claims that retire the snippet as the only body preview in ``search``.
    FORBIDDEN = (
        re.compile(
            r"`snippet`\s+is\s+the\s+only\s+(?:body\s+)?(?:preview|snippet)",
            re.IGNORECASE,
        ),
        re.compile(
            r"(?:only|unique)\s+(?:body\s+)?preview\s+in\s+`?search", re.IGNORECASE
        ),
        re.compile(r"`snippet`\s+es\s+la\s+única", re.IGNORECASE),
        re.compile(
            r"única\s+(?:vista\s+previa|forma\s+de\s+ver)\s+(?:del\s+)?cuerpo",
            re.IGNORECASE,
        ),
    )

    @staticmethod
    def _skill() -> str:
        """Text of the installed skill document."""
        return (ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")

    @staticmethod
    def _flat(text: str) -> str:
        """Text with every run of whitespace collapsed to one space."""
        return " ".join(text.split())

    @unittest.skipIf(cli is None, "the CLI command parser is unavailable")
    def test_doc_28_01_search_help_documents_the_flag(self) -> None:
        """DOC-28.01: search --help carries the literal --matches contract text."""
        stdout = io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as raised,
        ):
            cli.build_parser().parse_args(["search", "--help"])
        self.assertEqual(raised.exception.code, 0)
        flat = self._flat(stdout.getvalue())
        self.assertIn("--matches", flat)
        self.assertIn(self.HELP, flat)

    def test_doc_28_02_readmes_document_the_match_context(self) -> None:
        """DOC-28.02: both READMEs document --matches, its requirements, the keys of
        matches[], its interactions and the guidance against one show per row or
        repeated body searches."""
        for name, extra in (
            ("README.md", self.ENGLISH),
            ("README.es.md", self.SPANISH),
        ):
            with self.subTest(name=name):
                flat = self._flat(_readme(name))
                for needle in self.SHARED + extra:
                    self.assertIn(needle, flat, f"{name} lacks {needle!r}")

    def test_doc_28_03_skill_documents_the_match_context(self) -> None:
        """DOC-28.03: the skill documents --matches (matches in MCP) and the guidance
        to use it with --text instead of one show per row or a repeated search."""
        flat = self._flat(self._skill())
        for needle in (
            "`--matches`",
            "`matches`",
            "`pattern`",
            "`in`",
            "`text`",
            "`hits`",
            "`--text`",
            "`--count`",
            "`--fields`",
            "`--keep-quoted`",
            "`--max-bytes`",
            "`W_HIDDEN_CONTENT`",
            "`show`",
            "in the same call, instead of one `show` per row or a repeated search",
        ):
            self.assertIn(needle, flat, f"the skill lacks {needle!r}")

    def test_doc_28_04_no_snippet_only_body_preview_claims(self) -> None:
        """DOC-28.04: no consumer document claims that snippet is the only body
        preview in search."""
        documents = [(name, _readme(name)) for name in self.READMES]
        documents.append(("skills/mailquery/SKILL.md", self._skill()))
        for name, text in documents:
            flat = self._flat(text)
            for pattern in self.FORBIDDEN:
                match = pattern.search(flat)
                self.assertIsNone(match, f"{name}: {match.group(0) if match else ''}")


class EmbeddedResourcesPackagingTests(unittest.TestCase):
    """PKG-04: embedded resources read through importlib.resources."""

    RESOURCES = {
        "config.example.toml": ROOT / "docs" / "config.example.toml",
        "SKILL.md": ROOT / "skills" / "mailquery" / "SKILL.md",
    }

    def test_pkg_04_01_embedded_resources_match_repo_byte_for_byte(self) -> None:
        """PKG-04.01: both readers return the repository sources byte for byte."""
        for name, reader in (
            ("config.example.toml", resources.read_config_example),
            ("SKILL.md", resources.read_skill_markdown),
        ):
            with self.subTest(name=name):
                self.assertEqual(reader().encode("utf-8"), self.RESOURCES[name].read_bytes())
        path = resources.skill_resource_path()
        self.assertTrue(path)
        self.assertTrue(Path(path).is_file())

    def _copy_package_tree(self, tree: Path, declared: list[str]) -> None:
        for source in (ROOT / "src" / "mailquery").rglob("*.py"):
            target = tree / source.relative_to(ROOT / "src")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        for name in declared:
            target = tree / "mailquery" / "data" / name
            target.write_bytes((ROOT / "src" / "mailquery" / "data" / name).read_bytes())

    def _read_isolated(self, tree: Path, empty: Path, home: Path) -> dict:
        script = (
            "import json, mailquery\n"
            "from mailquery import resources\n"
            "print(json.dumps({'file': mailquery.__file__, "
            "'config': resources.read_config_example(), "
            "'skill': resources.read_skill_markdown(), "
            "'path': resources.skill_resource_path()}))\n"
        )
        env = os.environ.copy()
        env.update({"PYTHONPATH": str(tree), "HOME": str(home), "USERPROFILE": str(home)})
        result = subprocess.run(
            [sys.executable, "-c", script], cwd=empty, env=env,
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def _build_wheel_members(self, root: Path) -> dict[str, bytes] | None:
        try:
            import setuptools.build_meta  # noqa: F401
        except ImportError:
            return None
        if importlib.util.find_spec("wheel") is None:
            return None
        project = root / "project"
        wheel_dir = root / "wheel"
        wheel_dir.mkdir()
        project.mkdir()
        for name in ("pyproject.toml", "README.md", "LICENSE"):
            shutil.copy2(ROOT / name, project / name)
        shutil.copytree(ROOT / "src", project / "src", ignore=shutil.ignore_patterns("__pycache__"))
        builder = "import sys, setuptools.build_meta as b\nprint(b.build_wheel(sys.argv[1]))\n"
        result = subprocess.run(
            [sys.executable, "-c", builder, str(wheel_dir)], cwd=project,
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        import zipfile

        # build_wheel prints the wheel name on the last stdout line; some
        # setuptools versions log the build steps to stdout before it.
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        self.assertTrue(lines, result.stdout)
        with zipfile.ZipFile(wheel_dir / lines[-1].strip()) as archive:
            names = archive.namelist()
            return {
                member: archive.read(f"mailquery/data/{member}")
                for member in self.RESOURCES
                if f"mailquery/data/{member}" in names
            }

    def test_pkg_04_02_built_wheel_reads_resources_isolated(self) -> None:
        """PKG-04.02: package-data and an isolated tree expose the resources without the repo."""
        files = _load()["tool"]["setuptools"].get("package-data", {}).get("mailquery.data")
        self.assertEqual(files, ["config.example.toml", "SKILL.md"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = root / "tree"
            empty = root / "empty"
            home = root / "home"
            empty.mkdir()
            home.mkdir()
            self._copy_package_tree(tree, files)
            payload = self._read_isolated(tree, empty, home)
            self.assertEqual(Path(payload["file"]).resolve().parent, (tree / "mailquery").resolve())
            for name, reader in (
                ("config.example.toml", "config"),
                ("SKILL.md", "skill"),
            ):
                self.assertEqual(payload[reader], self.RESOURCES[name].read_text(encoding="utf-8"))
            self.assertTrue(payload["path"])
            members = self._build_wheel_members(root)
            if members is not None:
                for name in files:
                    self.assertIn(name, members)
                    self.assertEqual(members[name], self.RESOURCES[name].read_bytes())


if __name__ == "__main__":
    unittest.main()
