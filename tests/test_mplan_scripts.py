"""Unit tests for mplan mechanical scripts and telemetry/verify extensions."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, ".agents", "skills", "mplan", "scripts")


def _run_script(
    script_name: str,
    args: list[str],
    cwd: str | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    script_path = os.path.join(SCRIPTS_DIR, script_name)
    return subprocess.run(
        [sys.executable, script_path, *args],
        cwd=cwd or REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


def _git(cwd: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["GIT_AUTHOR_NAME"] = "Test"
    env["GIT_AUTHOR_EMAIL"] = "test@example.com"
    env["GIT_COMMITTER_NAME"] = "Test"
    env["GIT_COMMITTER_EMAIL"] = "test@example.com"
    return subprocess.run(
        ["git", "-C", cwd, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )


class TestPlanLog(unittest.TestCase):
    def test_add_auto_relaunches_query_and_render_bilingual(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan_dir = os.path.join(tmp, "demo-plan")
            os.makedirs(plan_dir)

            r1 = _run_script("plan-log.py", [
                "add", "--plan-dir", plan_dir, "--event", "relaunch", "--item", "M06",
                "--transition", "🟡→🟡", "--evidence", "work/M06-handoff.md",
                "--note", "Retry test", "--date", "2026-12-28",
            ])
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertIn("relaunches=1", r1.stdout)

            r2 = _run_script("plan-log.py", [
                "add", "--plan-dir", plan_dir, "--event", "milestone_close", "--item", "M06",
                "--transition", "🟡→✅", "--commit", "0b20431", "--suite", "148 OK",
                "--cov", "deferred M09", "--evidence", "evidencia/M06.md", "--date", "2026-12-28",
            ])
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertIn("relaunches=1", r2.stdout)

            r_rel = _run_script("plan-log.py", [
                "relaunches", "--plan-dir", plan_dir, "--item", "M06", "--split-at", "2", "--stop-at", "3",
            ])
            self.assertEqual(r_rel.returncode, 0)
            self.assertIn("relaunches=1", r_rel.stdout)
            self.assertIn("action=continue", r_rel.stdout)

            r_tail = _run_script("plan-log.py", ["tail", "--plan-dir", plan_dir, "--n", "2"])
            self.assertEqual(r_tail.returncode, 0)
            self.assertEqual(len(r_tail.stdout.strip().splitlines()), 2)

            r_en = _run_script("plan-log.py", ["render", "--plan-dir", plan_dir, "--output", "LOG.md"])
            self.assertEqual(r_en.returncode, 0)
            self.assertIn("lang=en", r_en.stdout)
            with open(os.path.join(plan_dir, "LOG.md"), encoding="utf-8") as fh:
                en_text = fh.read()
            self.assertIn("**Table: Execution log**", en_text)
            self.assertIn("`evidencia/M06.md`", en_text)

            r_es = _run_script("plan-log.py", ["render", "--plan-dir", plan_dir, "--output", "BITACORA.md"])
            self.assertEqual(r_es.returncode, 0)
            self.assertIn("lang=es", r_es.stdout)
            with open(os.path.join(plan_dir, "BITACORA.md"), encoding="utf-8") as fh:
                es_text = fh.read()
            self.assertIn("**Tabla: Bitácora de ejecución**", es_text)

    def test_cp1252_stdout_handles_unicode_transitions(self) -> None:
        cp1252_env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        with tempfile.TemporaryDirectory() as tmp:
            plan_dir = os.path.join(tmp, "cp1252-plan")
            os.makedirs(plan_dir)

            r_add = _run_script(
                "plan-log.py",
                [
                    "add", "--plan-dir", plan_dir, "--event", "milestone_close", "--item", "M01",
                    "--transition", "🟡→✅", "--date", "2026-12-29",
                ],
                env=cp1252_env,
            )
            self.assertEqual(r_add.returncode, 0, r_add.stderr)
            self.assertIn("🟡→✅", r_add.stdout)

            r_tail = _run_script("plan-log.py", ["tail", "--plan-dir", plan_dir, "--n", "1"], env=cp1252_env)
            self.assertEqual(r_tail.returncode, 0, r_tail.stderr)
            self.assertIn("🟡→✅", r_tail.stdout)


class TestPlanState(unittest.TestCase):
    def test_status_range_expansion_and_updates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mp = os.path.join(tmp, "MASTER-PLAN.md")
            with open(mp, "w", encoding="utf-8") as fh:
                fh.write(
                    "# Plan\n\n"
                    "| Milestone | UC | Estado | Depende de | ACs | Oleada | Lote |\n"
                    "|---|---|---|---|---|---|---|\n"
                    "| [M15a — A](M15a.md) | UC1 | ✅ | — | AC-1 | 10 | 4 |\n"
                    "| [M15b — B](M15b.md) | UC1 | 🟢 | — | AC-1 | 10 | 4 |\n"
                    "| [M15c — C](M15c.md) | UC1 | ⚪ | — | AC-1 | 10 | 4 |\n"
                    "| [M16 — Close](M16.md) | UC1 | ⚪ | M15a–M15c | AC-2 | 11 | 4 |\n\n"
                    "| Fase | Contenido | Estado |\n"
                    "|---|---|---|\n"
                    "| 0 Prep | base | ⚪ |\n"
                    "| 1 Impl | waves | ⚪ |\n"
                )

            st = _run_script("plan-state.py", ["status", tmp, "--json"])
            self.assertEqual(st.returncode, 0, st.stderr)
            data = json.loads(st.stdout)
            self.assertEqual(data["done"], 2)
            self.assertEqual(data["next_wave"], 10)
            self.assertEqual(data["next_wave_milestones"], ["M15c"])

            u1 = _run_script("plan-state.py", ["set-status", tmp, "M15c", "✅"])
            self.assertEqual(u1.returncode, 0, u1.stderr)
            st2 = _run_script("plan-state.py", ["status", tmp, "--json"])
            data2 = json.loads(st2.stdout)
            self.assertEqual(data2["next_wave"], 11)
            self.assertEqual(data2["next_wave_milestones"], ["M16"])

            u2 = _run_script("plan-state.py", ["set-phase", tmp, "0", "🟢"])
            self.assertEqual(u2.returncode, 0, u2.stderr)
            with open(mp, encoding="utf-8") as fh:
                content = fh.read()
            self.assertIn("| 0 Prep | base | 🟢 |", content)

    def test_cp1252_stdout_handles_unicode_status_updates(self) -> None:
        cp1252_env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        with tempfile.TemporaryDirectory() as tmp:
            mp = os.path.join(tmp, "MASTER-PLAN.md")
            with open(mp, "w", encoding="utf-8") as fh:
                fh.write(
                    "# Plan\n\n"
                    "| Milestone | Status | Depends on | Wave | Batch |\n"
                    "|---|---|---|---|---|\n"
                    "| M01 | ⚪ | — | 1 | 1 |\n\n"
                    "| Phase | Content | Status |\n"
                    "|---|---|---|\n"
                    "| 0 Prep | base | ⚪ |\n"
                )

            r_ms = _run_script("plan-state.py", ["set-status", tmp, "M01", "✅"], env=cp1252_env)
            self.assertEqual(r_ms.returncode, 0, r_ms.stderr)
            self.assertIn("M01 ⚪ -> ✅", r_ms.stdout)

            r_ph = _run_script("plan-state.py", ["set-phase", tmp, "0", "🟢"], env=cp1252_env)
            self.assertEqual(r_ph.returncode, 0, r_ph.stderr)
            self.assertIn("phase 0 ⚪ -> 🟢", r_ph.stdout)

            r_help = _run_script("plan-state.py", ["set-status", "--help"], env=cp1252_env)
            self.assertEqual(r_help.returncode, 0, r_help.stderr)


class TestPrepareScribeBrief(unittest.TestCase):
    def test_generates_pointer_brief(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _git(tmp, "init", "-b", "feature/demo-batch-1")
            plan_dir = os.path.join(tmp, "docs", "plan", "demo")
            os.makedirs(os.path.join(plan_dir, "work"))
            os.makedirs(os.path.join(plan_dir, "evidencia"))
            with open(os.path.join(plan_dir, "REGLAS.md"), "w", encoding="utf-8") as fh:
                fh.write("# Reglas\n")
            with open(os.path.join(plan_dir, "BITACORA.md"), "w", encoding="utf-8") as fh:
                fh.write("# Bitacora\n")
            with open(os.path.join(plan_dir, "work", "M01-proposals.md"), "w", encoding="utf-8") as fh:
                fh.write("line1\nline2\n")
            with open(os.path.join(plan_dir, "evidencia", "M01.md"), "w", encoding="utf-8") as fh:
                fh.write("# Evidencia M01\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-m", "init")
            base_sha = _git(tmp, "rev-parse", "HEAD").stdout.strip()

            res = _run_script("prepare-scribe-brief.py", [
                "--plan-dir", "docs/plan/demo", "--batch", "1", "--base", base_sha,
                "--milestones", "M01", "--worktree", tmp,
            ], cwd=tmp)
            self.assertEqual(res.returncode, 0, res.stderr)
            out_file = os.path.join(plan_dir, "work", "scribe-b1-brief.md")
            self.assertTrue(os.path.isfile(out_file))
            with open(out_file, encoding="utf-8") as fh:
                brief = fh.read()
            self.assertIn("M01-proposals.md` (2 lines)", brief)
            self.assertIn("plan-log.py render", brief)
            self.assertIn("BITACORA.md", brief)


class TestPlanPreflight(unittest.TestCase):
    def test_checks_files_symbols_legacy_caps_and_catalogs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _git(tmp, "init", "-b", "main")
            os.makedirs(os.path.join(tmp, "src"))
            os.makedirs(os.path.join(tmp, "docs", "prd"))
            plan_dir = os.path.join(tmp, "docs", "plan", "p1")
            os.makedirs(plan_dir)
            with open(os.path.join(tmp, "src", "mod.py"), "w", encoding="utf-8") as fh:
                fh.write("def hello():\n    return 1\n" + "\n" * 10)
            with open(os.path.join(tmp, "docs", "prd", "spec.md"), "w", encoding="utf-8") as fh:
                fh.write("RF-01 and RF-12\n")
            os.makedirs(os.path.join(tmp, ".agents"))
            with open(os.path.join(tmp, ".agents", "mplan.json"), "w", encoding="utf-8") as fh:
                json.dump({
                    "preflight": {
                        "scope_limits": {"src/": 5},
                        "id_catalogs": [{"prefix": "RF-", "paths": ["docs/prd/"]}],
                    }
                }, fh)
            with open(os.path.join(plan_dir, "M01-demo.md"), "w", encoding="utf-8") as fh:
                fh.write(
                    "# M01\n\n## Code entry points\n"
                    "- `src/mod.py` (`hello`) and bare mention `errors.py`\n"
                    "- free-form prose without path\n"
                )
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-m", "init")

            res = _run_script("plan-preflight.py", [
                "--plan-dir", "docs/plan/p1", "--milestones", "M01", "--base", "HEAD",
                "--repo-root", tmp, "--json",
            ], cwd=tmp)
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["status"], "WARN")
            self.assertEqual(payload["files_ok"], 1)
            self.assertEqual(payload["symbols_ok"], 1)
            self.assertIn("src/mod.py", payload["legacy_over_limit"])
            self.assertEqual(payload["next_free_ids"], ["RF-13"])


class TestVerifyMilestoneExtensions(unittest.TestCase):
    def test_emit_and_validate_evidence_and_proposals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _git(tmp, "init", "-b", "main")
            os.makedirs(os.path.join(tmp, "src"))
            with open(os.path.join(tmp, "src", "app.py"), "w", encoding="utf-8") as fh:
                fh.write("x = 1\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-m", "base")
            base_sha = _git(tmp, "rev-parse", "HEAD").stdout.strip()

            with open(os.path.join(tmp, "src", "app.py"), "w", encoding="utf-8") as fh:
                fh.write("x = 2\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-m", "change src")

            with tempfile.TemporaryDirectory() as log_tmp:
                cov_log = os.path.join(log_tmp, "cov.log")
                with open(cov_log, "w", encoding="utf-8") as fh:
                    fh.write("TOTAL    10    1    90.0%\n")

                ev_rel = os.path.join("docs", "plan", "p1", "evidencia", "M01.md")
                emit = _run_script("verify-milestone.py", [
                    "--worktree", tmp, "--base", base_sha,
                    "--emit-evidence", ev_rel, "--cov-log", cov_log,
                ])
                self.assertEqual(emit.returncode, 0, emit.stdout + emit.stderr)

            ev_abs = os.path.join(tmp, ev_rel)
            self.assertTrue(os.path.isfile(ev_abs))
            with open(ev_abs, encoding="utf-8") as fh:
                ev_text = fh.read()
            self.assertIn("90.0% total", ev_text)

            prop_rel = os.path.join("docs", "plan", "p1", "work", "M01-proposals.md")
            os.makedirs(os.path.dirname(os.path.join(tmp, prop_rel)), exist_ok=True)
            with open(os.path.join(tmp, prop_rel), "w", encoding="utf-8") as fh:
                fh.write("- update catalog\n")

            _git(tmp, "add", ".")
            _git(tmp, "commit", "-m", "add evidence and proposals")

            check = _run_script("verify-milestone.py", [
                "--worktree", tmp, "--base", base_sha,
                "--evidence", ev_rel, "--evidence-max-lines", "35",
                "--proposals", prop_rel,
            ])
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("evidence: PASS", check.stdout)
            self.assertIn("proposals: present", check.stdout)

            # Oversized evidence fails gate.
            with open(ev_abs, "a", encoding="utf-8") as fh:
                fh.write("\n".join(f"extra {i}" for i in range(40)) + "\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-m", "bloat evidence")
            fail = _run_script("verify-milestone.py", [
                "--worktree", tmp, "--base", base_sha,
                "--evidence", ev_rel, "--evidence-max-lines", "35",
            ])
            self.assertEqual(fail.returncode, 1)
            self.assertIn("exceeds 35 lines", fail.stdout)


class TestOrchestratorHealthTelemetry(unittest.TestCase):
    @unittest.skipIf(shutil.which("zstd") is None, "zstd CLI required for DSH adapter test")
    def test_dsh_orchestrator_health_cursor_deltas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sess_dir = os.path.join(tmp, "session-abc123")
            os.makedirs(sess_dir)
            records = [
                {"type": "session", "createdAt": 1000},
                {"type": "compaction/start", "time": 1100},
                {"type": "compaction/start", "time": 1200},
                {"type": "tool/call", "time": 1300, "data": {"callId": "c1", "name": "read"}},
                {
                    "type": "tool/result",
                    "time": 1350,
                    "data": {"message": {"toolCallId": "c1", "content": [{"type": "text", "text": "hello world"}]}},
                },
                {"type": "tool/call", "time": 1400, "data": {"callId": "c2", "name": "grep"}},
                {
                    "type": "assistant/message",
                    "time": 1500,
                    "data": {"usage": {"inputTokens": 1000, "cacheReadTokens": 5000, "outputTokens": 200}},
                },
            ]
            jsonl_path = os.path.join(sess_dir, "session.v4.jsonl")
            with open(jsonl_path, "w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")
            subprocess.run(["zstd", "-q", "-o", jsonl_path + ".zstd", jsonl_path], check=True)
            os.remove(jsonl_path)

            cursor = os.path.join(tmp, "cursor.json")
            r1 = _run_script("session-telemetry.py", [
                "--harness", "dsh", "--orchestrator-health",
                "--cursor", cursor, "--compaction-limit", "1", "--read-limit", "5",
                "--json", sess_dir,
            ])
            # Informative by default: exit 0 even with ALERT.
            self.assertEqual(r1.returncode, 0, r1.stderr)
            d1 = json.loads(r1.stdout)
            self.assertEqual(d1["flag"], "ALERT")
            self.assertEqual(d1["delta"]["compactions"], 2)
            self.assertEqual(d1["delta"]["reads"], 1)
            self.assertEqual(d1["delta"]["read_chars"], 11)

            # Second run with same cursor has 0 delta -> ok.
            r2 = _run_script("session-telemetry.py", [
                "--harness", "dsh", "--orchestrator-health",
                "--cursor", cursor, "--compaction-limit", "1", "--read-limit", "5",
                "--fail-on-alert", "--json", sess_dir,
            ])
            self.assertEqual(r2.returncode, 0, r2.stderr)
            d2 = json.loads(r2.stdout)
            self.assertEqual(d2["flag"], "ok")
            self.assertEqual(d2["delta"]["compactions"], 0)


if __name__ == "__main__":
    unittest.main()
