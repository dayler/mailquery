"""Unit tests for .agents/skills/mplan/scripts/ci-watch-gh.py."""
import importlib.util
import io
import json
import os
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

SCRIPT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", ".agents", "skills", "mplan", "scripts", "ci-watch-gh.py")
)


def load_module():
    spec = importlib.util.spec_from_file_location("watch_ci", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_proc(stdout: str = "", stderr: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr=stderr)


class TestWatchCI(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_module()

    def _run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = self.mod.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_discover_after_two_empty_polls_then_success(self) -> None:
        sha = "abcdef1234567890"
        run_entry = {
            "databaseId": 101,
            "headSha": sha,
            "status": "in_progress",
            "conclusion": None,
            "url": "https://github.com/org/repo/actions/runs/101",
            "workflowName": "Tests",
            "event": "pull_request",
        }
        view_ok = {
            "conclusion": "success",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [
                {"databaseId": 1, "name": "linux", "conclusion": "success", "steps": []},
                {"databaseId": 2, "name": "macos", "conclusion": "success", "steps": []},
            ],
        }
        responses = [
            make_proc("[]"),
            make_proc("[]"),
            make_proc(json.dumps([run_entry])),
            make_proc(""),  # gh run watch
            make_proc(json.dumps(view_ok)),
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=responses):
            rc, stdout, stderr = self._run_main(["--sha", "abcdef1", "--poll-interval", "0"])

        self.assertEqual(rc, 0, stderr)
        self.assertIn("CI status: success", stdout)
        self.assertIn("reruns_used: 0/2", stdout)
        self.assertIn("jobs: 2/2 passed", stdout)

    def test_recoverable_cancelled_job_triggers_rerun_and_succeeds(self) -> None:
        sha = "1234567890abcdef"
        run_entry = {
            "databaseId": 202,
            "headSha": sha,
            "status": "queued",
            "conclusion": None,
            "url": "https://github.com/org/repo/actions/runs/202",
        }
        view_cancelled = {
            "conclusion": "cancelled",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [
                {"databaseId": 11, "name": "ubuntu-latest", "conclusion": "success", "steps": []},
                {"databaseId": 12, "name": "macos-latest", "conclusion": "cancelled", "steps": []},
            ],
        }
        view_in_progress = {
            "conclusion": None,
            "status": "in_progress",
            "url": run_entry["url"],
            "attempt": 2,
            "jobs": [],
        }
        view_ok = {
            "conclusion": "success",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 2,
            "jobs": [
                {"databaseId": 11, "name": "ubuntu-latest", "conclusion": "success", "steps": []},
                {"databaseId": 12, "name": "macos-latest", "conclusion": "success", "steps": []},
            ],
        }
        calls: list[list[str]] = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            return responses.pop(0)

        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc(""),  # watch #1
            make_proc(json.dumps(view_cancelled)),
            make_proc(""),  # gh run rerun 202 --failed
            make_proc(json.dumps(view_in_progress)),
            make_proc(""),  # watch #2
            make_proc(json.dumps(view_ok)),
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=fake_run):
            rc, stdout, _ = self._run_main(["--sha", "1234567", "--poll-interval", "0"])

        self.assertEqual(rc, 0)
        self.assertIn("reruns_used: 1/2", stdout)
        self.assertIn(["gh", "run", "rerun", "202", "--failed"], calls)
        view_calls = [c for c in calls if len(c) >= 3 and c[:3] == ["gh", "run", "view"]]
        self.assertTrue(view_calls)
        for cmd in view_calls:
            json_fields = cmd[cmd.index("--json") + 1]
            self.assertIn("attempt", json_fields.split(","))
            self.assertNotIn("runAttempt", json_fields)

    def test_real_failure_does_not_rerun_and_exits_one(self) -> None:
        sha = "deadbeef12345678"
        run_entry = {
            "databaseId": 303,
            "headSha": sha,
            "status": "completed",
            "conclusion": "failure",
            "url": "https://github.com/org/repo/actions/runs/303",
        }
        view_failed = {
            "conclusion": "failure",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [
                {"databaseId": 21, "name": "ubuntu-latest", "conclusion": "success", "steps": []},
                {
                    "databaseId": 22,
                    "name": "windows-latest",
                    "conclusion": "failure",
                    "steps": [{"name": "Run unittest", "conclusion": "failure"}],
                },
            ],
        }
        calls: list[list[str]] = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            return responses.pop(0)

        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc(""),  # watch
            make_proc(json.dumps(view_failed)),
            make_proc("FAIL: test_example\nAssertionError: boom\n"),  # --log-failed
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=fake_run):
            rc, stdout, _ = self._run_main(["--sha", "deadbee", "--poll-interval", "0"])

        self.assertEqual(rc, 1)
        self.assertIn("windows-latest: failure failed_step=Run unittest", stdout)
        self.assertIn("AssertionError: boom", stdout)
        self.assertFalse(any("rerun" in c for c in calls))

    def test_persistent_cancelled_exhausts_max_reruns(self) -> None:
        sha = "cafebabe12345678"
        run_entry = {
            "databaseId": 404,
            "headSha": sha,
            "status": "completed",
            "conclusion": "cancelled",
            "url": "https://github.com/org/repo/actions/runs/404",
        }
        view_cancelled = {
            "conclusion": "cancelled",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [
                {"databaseId": 31, "name": "macos-latest", "conclusion": "cancelled", "steps": []},
            ],
        }
        view_restarted = {
            "conclusion": None,
            "status": "queued",
            "url": run_entry["url"],
            "attempt": 2,
            "jobs": [],
        }
        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc(""),  # watch #1
            make_proc(json.dumps(view_cancelled)),
            make_proc(""),  # rerun #1
            make_proc(json.dumps(view_restarted)),
            make_proc(""),  # watch #2
            make_proc(json.dumps(view_cancelled)),
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=responses):
            rc, stdout, _ = self._run_main(["--sha", "cafebab", "--max-reruns", "1", "--poll-interval", "0"])

        self.assertEqual(rc, 1)
        self.assertIn("reruns_used: 1/1", stdout)
        self.assertIn("macos-latest: cancelled", stdout)

    def test_discovery_timeout_exits_two(self) -> None:
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("time.monotonic", side_effect=[0.0, 5.0, 11.0]), \
             mock.patch("subprocess.run", return_value=make_proc("[]")):
            rc, _, stderr = self._run_main(["--sha", "abcdef1", "--discover-timeout", "10", "--poll-interval", "1"])

        self.assertEqual(rc, 2)
        self.assertIn("timed out", stderr)

    def test_json_mode_returns_valid_payload(self) -> None:
        sha = "feedface12345678"
        run_entry = {
            "databaseId": 505,
            "headSha": sha,
            "status": "completed",
            "conclusion": "success",
            "url": "https://github.com/org/repo/actions/runs/505",
        }
        view_ok = {
            "conclusion": "success",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [{"databaseId": 41, "name": "linux", "conclusion": "success", "steps": []}],
        }
        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc(""),
            make_proc(json.dumps(view_ok)),
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=responses):
            rc, stdout, _ = self._run_main(["--sha", "feedfac", "--json"])

        self.assertEqual(rc, 0)
        data = json.loads(stdout)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["run_id"], 505)
        self.assertEqual(data["sha"], "feedfac")
        self.assertEqual(data["reruns_used"], 0)
        self.assertEqual(data["jobs_passed"], 1)
        self.assertEqual(data["jobs_total"], 1)

    def test_missing_gh_exits_two(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            rc, _, stderr = self._run_main(["--sha", "abcdef1"])
        self.assertEqual(rc, 2)
        self.assertIn("gh", stderr)

    def test_watch_exits_while_in_progress_continues_until_completed(self) -> None:
        sha = "1122334455667788"
        run_entry = {
            "databaseId": 606,
            "headSha": sha,
            "status": "in_progress",
            "conclusion": None,
            "url": "https://github.com/org/repo/actions/runs/606",
        }
        view_active = {
            "conclusion": None,
            "status": "in_progress",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [{"databaseId": 51, "name": "linux", "conclusion": None, "steps": []}],
        }
        view_ok = {
            "conclusion": "success",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [{"databaseId": 51, "name": "linux", "conclusion": "success", "steps": []}],
        }
        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc("", "connection reset", returncode=1),  # premature watch exit
            make_proc(json.dumps(view_active)),
            make_proc(""),  # second watch
            make_proc(json.dumps(view_ok)),
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=responses):
            rc, stdout, _ = self._run_main(["--sha", "1122334", "--poll-interval", "0"])

        self.assertEqual(rc, 0)
        self.assertIn("CI status: success", stdout)
        self.assertIn("jobs: 1/1 passed", stdout)

    def test_view_run_transient_failure_recovers_on_retry(self) -> None:
        sha = "8877665544332211"
        run_entry = {
            "databaseId": 707,
            "headSha": sha,
            "status": "completed",
            "conclusion": "success",
            "url": "https://github.com/org/repo/actions/runs/707",
        }
        view_ok = {
            "conclusion": "success",
            "status": "completed",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [{"databaseId": 61, "name": "linux", "conclusion": "success", "steps": []}],
        }
        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc(""),
            make_proc("", "HTTP 502 Bad Gateway", returncode=1),
            make_proc(json.dumps(view_ok)),
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=responses):
            rc, stdout, _ = self._run_main(["--sha", "8877665", "--poll-interval", "0"])

        self.assertEqual(rc, 0)
        self.assertIn("CI status: success", stdout)

    def test_view_run_persistent_failure_exposes_stderr(self) -> None:
        sha = "aabbccddeeff0011"
        run_entry = {
            "databaseId": 808,
            "headSha": sha,
            "status": "completed",
            "conclusion": "success",
            "url": "https://github.com/org/repo/actions/runs/808",
        }
        err_proc = make_proc("", 'Unknown JSON field: "badField"\n', returncode=1)
        responses = [
            make_proc(json.dumps([run_entry])),
            make_proc(""),
            err_proc,
            err_proc,
            err_proc,
        ]
        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=responses):
            rc, stdout, stderr = self._run_main(["--sha", "aabbccd", "--poll-interval", "0", "--json"])

        self.assertEqual(rc, 2)
        data = json.loads(stdout)
        self.assertEqual(data["status"], "error")
        self.assertIn("Unknown JSON field", data["error"])
        self.assertIn("Unknown JSON field", stderr)

    def test_watch_exhausts_active_rewatch_limit(self) -> None:
        sha = "9988776655443322"
        run_entry = {
            "databaseId": 909,
            "headSha": sha,
            "status": "in_progress",
            "conclusion": None,
            "url": "https://github.com/org/repo/actions/runs/909",
        }
        view_active = {
            "conclusion": None,
            "status": "in_progress",
            "url": run_entry["url"],
            "attempt": 1,
            "jobs": [],
        }

        def fake_run(cmd, **_kwargs):
            if cmd[:3] == ["gh", "run", "list"]:
                return make_proc(json.dumps([run_entry]))
            if cmd[:3] == ["gh", "run", "watch"]:
                return make_proc("", "disconnected", returncode=1)
            return make_proc(json.dumps(view_active))

        with mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("time.sleep", return_value=None), \
             mock.patch("subprocess.run", side_effect=fake_run):
            rc, stdout, stderr = self._run_main(["--sha", "9988776", "--poll-interval", "0"])

        self.assertEqual(rc, 2)
        self.assertIn("CI status: error", stdout)
        self.assertIn("remained in_progress", stdout)
        self.assertIn("remained in_progress", stderr)


if __name__ == "__main__":
    unittest.main()
