"""Unit tests for scripts/session-telemetry.py."""
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

SCRIPT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts", "session-telemetry.py"))


def load_module():
    spec = importlib.util.spec_from_file_location("session_telemetry", SCRIPT_PATH)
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


class TestSessionTelemetry(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_module()

    def test_bucket_name_for_path_matches_dsh_convention(self) -> None:
        self.assertEqual(
            self.mod.bucket_name_for_path("/Users/dayler/dev/github/mailquery"),
            "--Users-dayler-dev-github-mailquery--",
        )

    def test_default_bucket_respects_env_override(self) -> None:
        with mock.patch.dict(os.environ, {"DSH_TELEMETRY_BUCKET": "/tmp/custom-bucket"}):
            self.assertEqual(self.mod.default_bucket(), "/tmp/custom-bucket")

    def test_resolve_repo_root_from_worktree_returns_main_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "main-repo")
            wt = os.path.join(tmp, "wt-m01")
            os.makedirs(repo)
            git(repo, "init", "-b", "develop")
            git(repo, "config", "user.name", "Test")
            git(repo, "config", "user.email", "test@example.com")
            with open(os.path.join(repo, "README.md"), "w", encoding="utf-8") as fh:
                fh.write("hello\n")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "init")
            git(repo, "worktree", "add", "-b", "m01", wt)

            resolved = os.path.realpath(self.mod.resolve_repo_root(wt))
            self.assertEqual(resolved, os.path.realpath(repo))

    def test_compute_summary_and_tree_output(self) -> None:
        rows = [
            {
                "id": "root00000001",
                "session": "lead",
                "parent": None,
                "calls": 30,
                "input_tokens": 100_000,
                "cache_read_tokens": 900_000,
                "cache_write_tokens": 0,
                "prompt_tokens": 1_000_000,
                "output_tokens": 20_000,
                "peak_context": 90_000,
                "models": ["p/m1"],
                "first_ts": 1000,
                "last_ts": 61_000,
                "duration_s": 60.0,
                "flag": "ok",
            },
            {
                "id": "sub000000002",
                "session": "M01",
                "parent": "root00000001",
                "calls": 110,
                "input_tokens": 200_000,
                "cache_read_tokens": 800_000,
                "cache_write_tokens": 0,
                "prompt_tokens": 1_000_000,
                "output_tokens": 30_000,
                "peak_context": 160_000,
                "models": ["p/m1"],
                "first_ts": 2000,
                "last_ts": 62_000,
                "duration_s": 60.0,
                "flag": "ALERT",
            },
        ]
        summary = self.mod.compute_summary(rows)
        self.assertEqual(summary["lead"]["sessions"], 1)
        self.assertEqual(summary["lead"]["calls"], 30)
        self.assertEqual(summary["lead"]["alerts"], 0)
        self.assertEqual(summary["subagents"]["sessions"], 1)
        self.assertEqual(summary["subagents"]["calls"], 110)
        self.assertEqual(summary["subagents"]["alerts"], 1)
        self.assertEqual(summary["total"]["calls"], 140)
        self.assertEqual(summary["total"]["total_tokens"], 2_050_000)
        self.assertEqual(summary["total"]["cache_hit_pct"], 85.0)
        self.assertEqual(summary["total"]["peak_context"], 160_000)

        out = io.StringIO()
        with mock.patch.object(self.mod, "list_session_dirs", return_value=["d1", "d2"]), \
             mock.patch.object(self.mod, "summarize", side_effect=rows), \
             redirect_stdout(out):
            rc = self.mod.main(["--tree", "/tmp/dummy"])
        self.assertEqual(rc, 0)
        rendered = out.getvalue()
        self.assertIn("summary:", rendered)
        self.assertIn("lead", rendered)
        self.assertIn("subagents", rendered)
        self.assertIn("total", rendered)

        out_json = io.StringIO()
        with mock.patch.object(self.mod, "list_session_dirs", return_value=["d1", "d2"]), \
             mock.patch.object(self.mod, "summarize", side_effect=rows), \
             redirect_stdout(out_json):
            rc_j = self.mod.main(["--json", "/tmp/dummy"])
        self.assertEqual(rc_j, 0)
        payload = json.loads(out_json.getvalue())
        self.assertEqual(payload["summary"]["total"]["calls"], 140)


if __name__ == "__main__":
    unittest.main()
