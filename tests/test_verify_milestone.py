"""Unit tests for .agents/skills/mplan/scripts/verify-milestone.py."""
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

SCRIPT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", ".agents", "skills", "mplan", "scripts", "verify-milestone.py")
)
PY_LIMIT_FLAGS = [
    "--scope-limit", "src/=800",
    "--scope-limit", "scripts/=800",
    "--scope-limit", "tests/=1050",
    "--max-line-length", "120",
    "--max-nesting", "4",
]


def load_module():
    spec = importlib.util.spec_from_file_location("verify_milestone", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def git(repo: str, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return proc.stdout.strip()


def write_text(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class TestVerifyMilestone(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_module()
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "repo")
        os.makedirs(self.repo)
        git(self.repo, "init", "-b", "base")
        git(self.repo, "config", "user.name", "Test User")
        git(self.repo, "config", "user.email", "test@example.com")
        write_text(os.path.join(self.repo, "src", "legacy.py"), "\n".join(f"x_{i} = {i}" for i in range(820)) + "\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "initial")
        git(self.repo, "checkout", "-b", "feature-m01")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = self.mod.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_clean_milestone_within_limits_and_ok_suite_log_passes(self) -> None:
        write_text(os.path.join(self.repo, "src", "clean.py"), "def greet(name: str) -> str:\n    return name\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "add clean module")

        suite_log = os.path.join(self.tmp.name, "suite.log")
        write_text(
            suite_log,
            "........\n----------------------------------------------------------------------\n"
            "Ran 8 tests in 0.05s\n\nOK\n",
        )

        rc, stdout, stderr = self._run_main(["--worktree", self.repo, "--base", "base", "--suite-log", suite_log])
        self.assertEqual(rc, 0, stderr + stdout)
        self.assertIn("status: PASS", stdout)
        self.assertIn("suite: OK", stdout)

    def test_dirty_working_tree_fails(self) -> None:
        write_text(os.path.join(self.repo, "src", "untracked.py"), "a = 1\n")
        rc, stdout, _ = self._run_main(["--worktree", self.repo, "--base", "base"])
        self.assertEqual(rc, 1)
        self.assertIn("status: FAIL", stdout)
        self.assertIn("dirty working tree", stdout)

    def test_new_src_file_over_line_or_length_or_nesting_limit_fails(self) -> None:
        long_line = "x = '" + ("a" * 125) + "'\n"
        deep_code = (
            "def f(a):\n"
            "    if a:\n"
            "        for i in a:\n"
            "            while i:\n"
            "                with open('x') as fh:\n"
            "                    if fh:\n"
            "                        return 1\n"
        )
        write_text(os.path.join(self.repo, "src", "bad.py"), long_line + deep_code)
        write_text(
            os.path.join(self.repo, "src", "too_long.py"),
            "\n".join(f"v_{i} = {i}" for i in range(805)) + "\n",
        )
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "add violating file")

        rc, stdout, _ = self._run_main(["--worktree", self.repo, "--base", "base", *PY_LIMIT_FLAGS])
        self.assertEqual(rc, 1)
        self.assertIn("exceed 120 chars", stdout)
        self.assertIn("nesting depth 5 exceeds limit 4", stdout)
        self.assertIn("805 lines exceeds limit 800", stdout)

        rc_nolimit, stdout_nolimit, _ = self._run_main(["--worktree", self.repo, "--base", "base"])
        self.assertEqual(rc_nolimit, 0, stdout_nolimit)
        self.assertIn("python_files_checked: 0", stdout_nolimit)

    def test_legacy_file_over_limit_without_growth_passes(self) -> None:
        legacy_path = os.path.join(self.repo, "src", "legacy.py")
        with open(legacy_path, "r", encoding="utf-8") as fh:
            lines = fh.readlines()
        lines[0] = "x_0 = 999\n"
        with open(legacy_path, "w", encoding="utf-8") as fh:
            fh.writelines(lines)
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "edit legacy without growing")

        rc, stdout, stderr = self._run_main(["--worktree", self.repo, "--base", "base"])
        self.assertEqual(rc, 0, stderr + stdout)
        self.assertIn("status: PASS", stdout)

    def test_failed_suite_log_fails(self) -> None:
        suite_log = os.path.join(self.tmp.name, "suite-fail.log")
        write_text(
            suite_log,
            "FAIL: test_broken (tests.test_x.T)\nRan 10 tests in 0.1s\n\nFAILED (failures=1)\n",
        )
        rc, stdout, _ = self._run_main(["--worktree", self.repo, "--base", "base", "--suite-log", suite_log])
        self.assertEqual(rc, 1)
        self.assertIn("suite log not OK", stdout)

    def test_json_mode_outputs_structured_payload(self) -> None:
        write_text(os.path.join(self.repo, "scripts", "helper.py"), "def ok():\n    return True\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "add helper script")

        rc, stdout, _ = self._run_main(["--worktree", self.repo, "--base", "base", *PY_LIMIT_FLAGS, "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(stdout)
        self.assertEqual(data["status"], "PASS")
        self.assertTrue(data["clean"])
        self.assertEqual(len(data["python_files"]), 1)
        self.assertEqual(data["python_files"][0]["path"], "scripts/helper.py")

    def test_telemetry_skipped_missing_and_multi_session(self) -> None:
        real_sub_run = subprocess.run

        def make_sub_mock(telem_proc: subprocess.CompletedProcess[str]):
            def fake_sub(cmd, *args, **kwargs):
                if any("session-telemetry.py" in str(part) for part in cmd):
                    return telem_proc
                return real_sub_run(cmd, *args, **kwargs)
            return fake_sub

        skipped_proc = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout=json.dumps({"skipped": True, "reason": "no harness data", "sessions": []}),
            stderr="",
        )
        with mock.patch("os.path.isfile", return_value=True), \
             mock.patch("subprocess.run", side_effect=make_sub_mock(skipped_proc)):
            rc, stdout, _ = self._run_main(["--worktree", self.repo, "--base", "base", "--session", "abc"])
        self.assertEqual(rc, 0)
        self.assertIn("telemetry_status: skipped", stdout)
        self.assertIn("WARN: no harness data", stdout)

        empty_proc = subprocess.CompletedProcess(
            args=[], returncode=0, stdout=json.dumps({"sessions": []}), stderr="",
        )
        with mock.patch("os.path.isfile", return_value=True), \
             mock.patch("subprocess.run", side_effect=make_sub_mock(empty_proc)):
            rc2, stdout2, _ = self._run_main(["--worktree", self.repo, "--base", "base", "--session", "missing"])
        self.assertEqual(rc2, 1)
        self.assertIn("no session matched", stdout2)

        multi_proc = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout=json.dumps({
                "sessions": [
                    {
                        "id": "newer",
                        "calls": 20,
                        "peak_context": 50_000,
                        "prompt_tokens": 100_000,
                        "last_ts": 2000,
                        "flag": "ok",
                    },
                    {
                        "id": "older-alert",
                        "calls": 130,
                        "peak_context": 160_000,
                        "prompt_tokens": 500_000,
                        "last_ts": 1000,
                        "flag": "ALERT",
                    },
                ]
            }),
            stderr="",
        )
        with mock.patch("os.path.isfile", return_value=True), \
             mock.patch("subprocess.run", side_effect=make_sub_mock(multi_proc)):
            rc3, stdout3, _ = self._run_main(["--worktree", self.repo, "--base", "base", "--session", "m01"])
        self.assertEqual(rc3, 0)
        self.assertIn("functional_status: PASS", stdout3)
        self.assertIn("telemetry_status: ok", stdout3)
        self.assertIn("WARN: telemetry matched 2 sessions", stdout3)

    def test_telemetry_primary_alert_separates_status_and_supports_warn_only(self) -> None:
        alert_proc = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout=json.dumps({
                "sessions": [
                    {
                        "id": "primary-alert",
                        "calls": 130,
                        "peak_context": 160_000,
                        "prompt_tokens": 500_000,
                        "last_ts": 3000,
                        "flag": "ALERT",
                    },
                ]
            }),
            stderr="",
        )
        real_sub_run = subprocess.run

        def fake_alert(cmd, *args, **kwargs):
            if any("custom-telem.py" in str(part) for part in cmd):
                return alert_proc
            return real_sub_run(cmd, *args, **kwargs)

        with mock.patch("subprocess.run", side_effect=fake_alert):
            rc, stdout, _ = self._run_main([
                "--worktree", self.repo, "--base", "base",
                "--telemetry-cmd", "python3 custom-telem.py",
                "--session", "prim", "--json",
            ])
            rc_warn, stdout_warn, _ = self._run_main([
                "--worktree", self.repo, "--base", "base",
                "--telemetry-cmd", "python3 custom-telem.py",
                "--session", "prim", "--telemetry-warn-only", "--json",
            ])

        data = json.loads(stdout)
        self.assertEqual(rc, 1)
        self.assertEqual(data["status"], "FAIL")
        self.assertEqual(data["functional_status"], "PASS")
        self.assertEqual(data["telemetry_status"], "ALERT")
        self.assertTrue(any("telemetry ALERT: calls=130/100" in a for a in data["alerts"]))

        data_warn = json.loads(stdout_warn)
        self.assertEqual(rc_warn, 0)
        self.assertEqual(data_warn["status"], "PASS")
        self.assertEqual(data_warn["functional_status"], "PASS")
        self.assertEqual(data_warn["telemetry_status"], "ALERT")
        self.assertEqual(data_warn["alerts"], [])
        self.assertTrue(any("telemetry ALERT: calls=130/100" in w for w in data_warn["warnings"]))

    def test_allowed_path_passes_in_scope_and_fails_out_of_scope(self) -> None:
        write_text(os.path.join(self.repo, "src", "allowed.py"), "x = 1\n")
        write_text(os.path.join(self.repo, "docs", "extra.md"), "# extra\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "add in-scope and out-of-scope files")

        rc_ok, stdout_ok, _ = self._run_main([
            "--worktree", self.repo, "--base", "base",
            "--allowed-path", "src/*.py",
            "--allowed-path", "docs/extra.md",
        ])
        self.assertEqual(rc_ok, 0, stdout_ok)
        self.assertIn("status: PASS", stdout_ok)

        rc_fail, stdout_fail, _ = self._run_main([
            "--worktree", self.repo, "--base", "base",
            "--allowed-path", "src/*.py",
        ])
        self.assertEqual(rc_fail, 1)
        self.assertIn("functional_status: FAIL", stdout_fail)
        self.assertIn("out-of-scope file: docs/extra.md", stdout_fail)

    def test_invalid_base_exits_two(self) -> None:
        rc, _, stderr = self._run_main(["--worktree", self.repo, "--base", "nonexistent-ref"])
        self.assertEqual(rc, 2)
        self.assertIn("invalid base ref", stderr)

    def test_missing_telemetry_binary_skips_cleanly(self) -> None:
        rc, stdout, _ = self._run_main([
            "--worktree", self.repo, "--base", "base",
            "--telemetry-cmd", "nonexistent-telemetry-bin-xyz",
            "--session", "abc",
        ])
        self.assertEqual(rc, 0, stdout)
        self.assertIn("telemetry_status: skipped", stdout)
        self.assertIn("WARN: telemetry skipped", stdout)


if __name__ == "__main__":
    unittest.main()
