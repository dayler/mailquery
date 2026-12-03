"""Unit tests for .agents/skills/mplan/scripts/session-telemetry.py and its adapters."""
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

SCRIPT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", ".agents", "skills", "mplan", "scripts", "session-telemetry.py")
)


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

    def test_dsh_bucket_name_and_env_override(self) -> None:
        dsh = self.mod.ADAPTERS["dsh"]
        with mock.patch("os.path.abspath", side_effect=lambda value: value):
            self.assertEqual(
                dsh.bucket_name_for_path("/Users/dayler/dev/github/mailquery"),
                "--Users-dayler-dev-github-mailquery--",
            )
        with mock.patch.dict(os.environ, {"AGENT_TELEMETRY_BUCKET": "/tmp/custom-bucket"}, clear=False):
            self.assertEqual(dsh.default_bucket("/any/repo"), "/tmp/custom-bucket")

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

    def test_claude_adapter_parses_jsonl_and_deduplicates_message_ids(self) -> None:
        claude = self.mod.ADAPTERS["claude"]
        with mock.patch("os.path.abspath", side_effect=lambda value: value):
            self.assertEqual(
                claude.bucket_name_for_path("/Users/dayler/dev/github/mailquery"),
                "-Users-dayler-dev-github-mailquery",
            )
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "sess-1.jsonl")
            records = [
                {"type": "user", "sessionId": "claude-abc", "slug": "fix-bug", "timestamp": "2026-12-01T10:00:00Z"},
                {
                    "type": "assistant",
                    "sessionId": "claude-abc",
                    "timestamp": "2026-12-01T10:01:00Z",
                    "message": {
                        "id": "msg_1",
                        "model": "claude-sonnet-4",
                        "content": [{"type": "tool_use", "name": "Read"}],
                        "usage": {
                            "input_tokens": 1000,
                            "cache_read_input_tokens": 4000,
                            "cache_creation_input_tokens": 500,
                            "output_tokens": 200,
                        },
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "claude-abc",
                    "timestamp": "2026-12-01T10:01:05Z",
                    "message": {
                        "id": "msg_1",
                        "model": "claude-sonnet-4",
                        "content": [],
                        "usage": {
                            "input_tokens": 1000,
                            "cache_read_input_tokens": 4000,
                            "cache_creation_input_tokens": 500,
                            "output_tokens": 350,
                        },
                    },
                },
            ]
            with open(log, "w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")

            row = claude.summarize(log)
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row["id"], "claude-abc")
            self.assertEqual(row["session"], "fix-bug")
            self.assertEqual(row["calls"], 1)
            self.assertEqual(row["output_tokens"], 350)
            self.assertEqual(row["peak_context"], 5500)
            self.assertEqual(row["top_tools"], {"Read": 1})

    def test_codex_adapter_parses_rollout_jsonl(self) -> None:
        codex = self.mod.ADAPTERS["codex"]
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "rollout-2026-12-01.jsonl")
            records = [
                {
                    "type": "session_meta",
                    "timestamp": "2026-12-01T12:00:00Z",
                    "payload": {"id": "codex-xyz", "cwd": tmp},
                },
                {
                    "type": "turn_context",
                    "timestamp": "2026-12-01T12:00:05Z",
                    "payload": {"model": "gpt-5-codex"},
                },
                {
                    "type": "response_item",
                    "timestamp": "2026-12-01T12:00:10Z",
                    "payload": {"type": "function_call", "name": "shell"},
                },
                {
                    "type": "event_msg",
                    "timestamp": "2026-12-01T12:00:30Z",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {
                                "input_tokens": 10000,
                                "cached_input_tokens": 7000,
                                "output_tokens": 400,
                            }
                        },
                    },
                },
            ]
            with open(log, "w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")

            row = codex.summarize(log)
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row["id"], "codex-xyz")
            self.assertEqual(row["calls"], 1)
            self.assertEqual(row["input_tokens"], 3000)
            self.assertEqual(row["cache_read_tokens"], 7000)
            self.assertEqual(row["peak_context"], 10000)
            self.assertEqual(row["models"], ["gpt-5-codex"])
            self.assertEqual(row["top_tools"], {"shell": 1})

            out = io.StringIO()
            with redirect_stdout(out):
                rc = self.mod.main(["--harness", "auto", "--json", log])
            self.assertEqual(rc, 0)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["harness"], "codex")
            self.assertEqual(len(payload["sessions"]), 1)

    def test_codex_matches_repo_requires_path_boundary(self) -> None:
        codex = self.mod.ADAPTERS["codex"]
        with tempfile.TemporaryDirectory() as tmp:
            repo_a = os.path.join(tmp, "app")
            repo_b = os.path.join(tmp, "app-other")
            os.makedirs(repo_a)
            os.makedirs(repo_b)
            log = os.path.join(tmp, "rollout.jsonl")
            with open(log, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"type": "session_meta", "payload": {"id": "c1", "cwd": repo_b}}) + "\n")
            self.assertFalse(codex._matches_repo(log, repo_a))
            self.assertTrue(codex._matches_repo(log, repo_b))

    def test_claude_inline_sidechain_does_not_self_parent(self) -> None:
        claude = self.mod.ADAPTERS["claude"]
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "main.jsonl")
            records = [
                {"type": "user", "sessionId": "same-id", "timestamp": "2026-12-01T10:00:00Z"},
                {
                    "type": "assistant",
                    "sessionId": "same-id",
                    "isSidechain": True,
                    "timestamp": "2026-12-01T10:01:00Z",
                    "message": {
                        "id": "m1",
                        "usage": {"input_tokens": 500, "output_tokens": 50},
                    },
                },
            ]
            with open(log, "w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")
            row = claude.summarize(log)
            self.assertIsNotNone(row)
            assert row is not None
            self.assertIsNone(row["parent"])
            summary = self.mod.compute_summary([{**row, "flag": "ok"}])
            self.assertEqual(summary["lead"]["sessions"], 1)
            self.assertEqual(summary["subagents"]["sessions"], 0)

    def test_qwen_adapter_parses_jsonl_and_worktree_buckets(self) -> None:
        qwen = self.mod.ADAPTERS["qwen"]
        with mock.patch("os.path.abspath", side_effect=lambda value: value):
            self.assertEqual(
                qwen.bucket_name_for_path("/Users/dayler/dev/github/mailquery/.worktrees/m01"),
                "-Users-dayler-dev-github-mailquery--worktrees-m01",
            )
        with tempfile.TemporaryDirectory() as tmp:
            bucket = os.path.join(tmp, "-repo")
            worktree = os.path.join(tmp, "-repo--worktrees-m01")
            os.makedirs(bucket)
            os.makedirs(worktree)
            log = os.path.join(bucket, "sess-qwen.jsonl")
            records = [
                {"type": "workspace-directories", "sessionId": "qwen-abc", "directories": [tmp]},
                {"type": "runtime-config", "sessionId": "qwen-abc", "model": "token-plan/qwen4-max", "timestamp": 1000},
                {"type": "ai-title", "sessionId": "qwen-abc", "aiTitle": "Fix the scan"},
                {
                    "type": "user",
                    "sessionId": "qwen-abc",
                    "timestamp": "2026-12-01T10:00:00Z",
                    "message": {"role": "user", "content": "hi"},
                },
                {
                    "type": "user",
                    "sessionId": "qwen-abc",
                    "timestamp": "2026-12-01T10:00:30Z",
                    "toolUseResult": {},
                },
                {
                    "type": "assistant",
                    "sessionId": "qwen-abc",
                    "timestamp": "2026-12-01T10:01:00Z",
                    "message": {
                        "id": "msg_1",
                        "model": "qwen4-max",
                        "content": [{"type": "tool_use", "name": "Bash"}],
                        "usage": {
                            "input_tokens": 10_000,
                            "cache_read_input_tokens": 7_000,
                            "cache_creation_input_tokens": 0,
                            "output_tokens": 400,
                        },
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "qwen-abc",
                    "timestamp": "2026-12-01T10:02:00Z",
                    "message": {
                        "id": "msg_2",
                        "model": "qwen4-max",
                        "content": [],
                        "usage": {
                            "input_tokens": 20_000,
                            "cache_read_input_tokens": 15_000,
                            "cache_creation_input_tokens": 0,
                            "output_tokens": 500,
                        },
                    },
                },
            ]
            with open(log, "w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")
            with open(os.path.join(worktree, "child.jsonl"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"type": "workspace-directories", "sessionId": "child"}) + "\n")

            row = qwen.summarize(log)
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row["id"], "qwen-abc")
            self.assertEqual(row["session"], "Fix the scan")
            self.assertEqual(row["calls"], 2)
            self.assertEqual(row["turns"], 1)
            self.assertEqual(row["input_tokens"], 8_000)
            self.assertEqual(row["cache_read_tokens"], 22_000)
            self.assertEqual(row["prompt_tokens"], 30_000)
            self.assertEqual(row["output_tokens"], 900)
            self.assertEqual(row["peak_context"], 20_000)
            self.assertEqual(row["models"], ["qwen4-max"])
            self.assertEqual(row["top_tools"], {"Bash": 1})

            listed = [p for p, _ in qwen.list_sessions([bucket], recent=None)]
            self.assertEqual(
                sorted(os.path.basename(p) for p in listed),
                ["child.jsonl", "sess-qwen.jsonl"],
            )

            claude_like = os.path.join(tmp, "claude.jsonl")
            with open(claude_like, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"type": "user", "sessionId": "c1", "timestamp": "2026-12-01T10:00:00Z"}) + "\n")
                fh.write(json.dumps({
                    "type": "assistant",
                    "sessionId": "c1",
                    "timestamp": "2026-12-01T10:01:00Z",
                    "message": {"id": "m1", "usage": {"input_tokens": 500, "output_tokens": 50}},
                }) + "\n")
            self.assertIsNone(qwen.summarize(claude_like))

    def test_harness_none_emits_skipped_json(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = self.mod.main(["--harness", "none", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["skipped"])
        self.assertEqual(payload["sessions"], [])

    def test_auto_detection_prefers_most_recent_mtime(self) -> None:
        existing = tempfile.gettempdir()
        fake_claude = mock.MagicMock()
        fake_claude.default_bucket.return_value = existing
        fake_claude.list_sessions.return_value = [(os.path.join(existing, "new.jsonl"), 200.0)]

        fake_dsh = mock.MagicMock()
        fake_dsh.default_bucket.return_value = existing
        fake_dsh.list_sessions.return_value = [(os.path.join(existing, "old"), 100.0)]

        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch.object(self.mod, "ADAPTERS", {"dsh": fake_dsh, "claude": fake_claude}):
            name, paths, reason = self.mod.select_adapter("auto", [], "/repo", None)

        self.assertIsNone(reason)
        self.assertEqual(name, "claude")
        self.assertEqual(paths, [os.path.join(existing, "new.jsonl")])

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
        self.assertEqual(summary["subagents"]["alerts"], 1)
        self.assertEqual(summary["total"]["calls"], 140)
        self.assertEqual(summary["total"]["cache_hit_pct"], 85.0)

        fake_adapter = mock.MagicMock()
        fake_adapter.summarize.side_effect = rows
        out = io.StringIO()
        with mock.patch.object(self.mod, "select_adapter", return_value=("dsh", ["d1", "d2"], None)), \
             mock.patch.object(self.mod, "ADAPTERS", {"dsh": fake_adapter}), \
             redirect_stdout(out):
            rc = self.mod.main(["--tree"])
        self.assertEqual(rc, 0)
        rendered = out.getvalue()
        self.assertIn("summary:", rendered)
        self.assertIn("lead", rendered)
        self.assertIn("subagents", rendered)
        self.assertIn("total", rendered)


if __name__ == "__main__":
    unittest.main()
