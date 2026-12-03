#!/usr/bin/env python3
"""Verify a completed milestone worktree in a single bounded command.

Checks clean git working tree, commit log, `git diff --check`, diff summary,
Python source limits on touched files, optional test suite log status, and
optional session telemetry limits.

Exit codes:
  0  All checks passed.
  1  One or more checks failed.
  2  Invalid arguments, worktree, or base ref.
"""
import argparse
import ast
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any

MAX_LINE_LENGTH = 120
MAX_NESTING = 4
SCOPE_LINE_LIMITS = {
    "src/": 800,
    "scripts/": 800,
    "tests/": 1050,
}
RAN_RE = re.compile(r"^Ran \d+ tests? in ")
STATUS_RE = re.compile(r"^(OK|FAILED)(\s+\(.*\))?$")
FAIL_RE = re.compile(r"^(FAIL|ERROR): .+")
MAX_PLAIN_LINES = 40


def resolve_telemetry_bucket(worktree: str | None = None) -> str:
    override = os.environ.get("DSH_TELEMETRY_BUCKET", "").strip()
    if override:
        return os.path.expanduser(override)
    base_cmd = ["git", "-C", worktree] if worktree else ["git"]
    common = run_cmd(base_cmd + ["rev-parse", "--path-format=absolute", "--git-common-dir"])
    root = ""
    if common.returncode == 0:
        common_dir = common.stdout.strip()
        if common_dir and os.path.basename(common_dir) == ".git":
            root = os.path.dirname(common_dir)
    if not root:
        top = run_cmd(base_cmd + ["rev-parse", "--show-toplevel"])
        if top.returncode == 0 and top.stdout.strip():
            root = top.stdout.strip()
    if not root:
        root = os.path.abspath(worktree or os.getcwd())
    slug = re.sub(r"[\\/:]+", "-", os.path.abspath(root)).strip("-")
    return os.path.expanduser(os.path.join("~/.dsh/sessions", f"--{slug}--"))

CONTROL_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.Try,
    ast.With,
    ast.AsyncWith,
)
if hasattr(ast, "Match"):
    CONTROL_NODES = CONTROL_NODES + (ast.Match,)
if hasattr(ast, "TryStar"):
    CONTROL_NODES = CONTROL_NODES + (ast.TryStar,)


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def scope_limit_for(rel_path: str) -> int | None:
    norm = rel_path.replace("\\", "/")
    if not norm.endswith(".py"):
        return None
    for prefix, limit in SCOPE_LINE_LIMITS.items():
        if norm.startswith(prefix):
            return limit
    return None


def _max_nesting_in_body(stmts: list[ast.stmt], depth: int) -> int:
    best = depth
    for node in stmts:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(node, ast.If):
            best = max(best, _max_nesting_in_if(node, depth + 1))
        elif isinstance(node, CONTROL_NODES):
            best = max(best, _max_nesting_in_control(node, depth + 1))
    return best


def _max_nesting_in_if(node: ast.If, depth: int) -> int:
    best = max(depth, _max_nesting_in_body(node.body, depth))
    if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
        best = max(best, _max_nesting_in_if(node.orelse[0], depth))
    elif node.orelse:
        best = max(best, _max_nesting_in_body(node.orelse, depth))
    return best


def _max_nesting_in_control(node: ast.AST, depth: int) -> int:
    best = depth
    for field in ("body", "orelse", "finalbody"):
        child_stmts = getattr(node, field, None)
        if isinstance(child_stmts, list) and child_stmts:
            best = max(best, _max_nesting_in_body(child_stmts, depth))
    for handler in getattr(node, "handlers", []) or []:
        best = max(best, _max_nesting_in_body(handler.body, depth))
    for case in getattr(node, "cases", []) or []:
        best = max(best, _max_nesting_in_body(case.body, depth))
    return best


def measure_python_source(source: str) -> dict[str, int]:
    lines = source.splitlines()
    long_lines = sum(1 for line in lines if len(line) > MAX_LINE_LENGTH)
    max_nesting = 0
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {"lines": len(lines), "long_lines": long_lines, "max_nesting": max_nesting}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            depth = _max_nesting_in_body(node.body, 0)
            if depth > max_nesting:
                max_nesting = depth
    return {"lines": len(lines), "long_lines": long_lines, "max_nesting": max_nesting}


def check_python_limits(worktree: str, base: str) -> tuple[list[dict[str, Any]], list[str]]:
    proc = run_cmd(["git", "-C", worktree, "diff", "--name-only", "--diff-filter=ACMR", f"{base}...HEAD"])
    if proc.returncode != 0:
        return [], [f"git diff --name-only failed: {proc.stderr.strip()}"]
    checked: list[dict[str, Any]] = []
    alerts: list[str] = []
    for rel_path in [line.strip() for line in proc.stdout.splitlines() if line.strip()]:
        line_limit = scope_limit_for(rel_path)
        if line_limit is None:
            continue
        abs_path = os.path.join(worktree, rel_path)
        if not os.path.isfile(abs_path):
            continue
        with open(abs_path, "r", encoding="utf-8", errors="replace") as fh:
            cur = measure_python_source(fh.read())
        base_proc = run_cmd(["git", "-C", worktree, "show", f"{base}:{rel_path}"])
        is_new = base_proc.returncode != 0
        base_m = None if is_new else measure_python_source(base_proc.stdout)
        violations = evaluate_file_limits(rel_path, line_limit, cur, base_m)
        checked.append({"path": rel_path, "is_new": is_new, **cur, "violations": violations})
        alerts.extend(violations)
    return checked, alerts


def evaluate_file_limits(
    rel_path: str,
    line_limit: int,
    cur: dict[str, int],
    base: dict[str, int] | None,
) -> list[str]:
    violations: list[str] = []
    if base is None:
        if cur["lines"] > line_limit:
            violations.append(f"{rel_path}: {cur['lines']} lines exceeds limit {line_limit}")
        if cur["long_lines"] > 0:
            violations.append(f"{rel_path}: {cur['long_lines']} line(s) exceed {MAX_LINE_LENGTH} chars")
        if cur["max_nesting"] > MAX_NESTING:
            violations.append(f"{rel_path}: nesting depth {cur['max_nesting']} exceeds limit {MAX_NESTING}")
        return violations

    if cur["lines"] > line_limit and cur["lines"] > base["lines"]:
        violations.append(f"{rel_path}: legacy file grew over limit ({base['lines']} -> {cur['lines']} > {line_limit})")
    if cur["long_lines"] > base["long_lines"]:
        added = cur["long_lines"] - base["long_lines"]
        violations.append(f"{rel_path}: added {added} line(s) over {MAX_LINE_LENGTH} chars")
    if cur["max_nesting"] > MAX_NESTING and cur["max_nesting"] > base["max_nesting"]:
        violations.append(
            f"{rel_path}: nesting depth increased over limit ({base['max_nesting']} -> {cur['max_nesting']})"
        )
    return violations


def check_suite_log(log_path: str) -> tuple[dict[str, Any], list[str]]:
    if not os.path.isfile(log_path):
        return {"path": log_path, "ok": False, "summary": [], "failures": []}, [f"suite log not found: {log_path}"]
    ran_lines: list[str] = []
    status_lines: list[str] = []
    failures: list[str] = []
    with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            if RAN_RE.match(line):
                ran_lines.append(line)
            elif STATUS_RE.match(line):
                status_lines.append(line)
            elif FAIL_RE.match(line):
                failures.append(line)
    last_ran = ran_lines[-1] if ran_lines else ""
    last_status = status_lines[-1] if status_lines else ""
    ok = bool(last_ran) and last_status.startswith("OK")
    alerts: list[str] = []
    if not ok:
        detail = last_status or "missing OK summary"
        alerts.append(f"suite log not OK ({detail})")
    info = {
        "path": log_path,
        "ok": ok,
        "ran": last_ran,
        "status": last_status,
        "failures": failures[:5],
    }
    return info, alerts


def check_allowed_paths(worktree: str, base: str, allowed_patterns: list[str]) -> list[str]:
    if not allowed_patterns:
        return []
    proc = run_cmd(["git", "-C", worktree, "diff", "--name-only", f"{base}...HEAD"])
    if proc.returncode != 0:
        return [f"git diff --name-only failed: {proc.stderr.strip()}"]
    norm_patterns = [p.replace("\\", "/") for p in allowed_patterns]
    alerts: list[str] = []
    for raw in proc.stdout.splitlines():
        rel_path = raw.strip().replace("\\", "/")
        if not rel_path:
            continue
        if not any(rel_path == pat or fnmatch.fnmatchcase(rel_path, pat) for pat in norm_patterns):
            alerts.append(f"out-of-scope file: {rel_path}")
    return alerts


def check_telemetry(
    session_q: str,
    call_limit: int,
    context_limit: int,
    worktree: str | None = None,
) -> tuple[dict[str, Any], list[str], list[str]]:
    bucket = resolve_telemetry_bucket(worktree)
    if shutil.which("zstd") is None or not os.path.isdir(bucket):
        warn = "telemetry skipped: zstd or DSH session bucket unavailable"
        return {"skipped": True, "reason": warn}, [], [warn]

    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-telemetry.py")
    cmd = [
        sys.executable, script_path,
        "--session", session_q,
        "--call-limit", str(call_limit),
        "--context-limit", str(context_limit),
        "--json",
        bucket,
    ]
    proc = run_cmd(cmd)
    if proc.returncode != 0:
        warn = f"telemetry skipped: session-telemetry.py exited {proc.returncode}"
        return {"skipped": True, "reason": warn}, [], [warn]
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {"skipped": False, "matched": 0}, ["telemetry: invalid JSON from session-telemetry.py"], []

    sessions = data.get("sessions") or []
    if not sessions:
        return {"skipped": False, "matched": 0}, [f"telemetry: no session matched {session_q!r}"], []

    sessions_sorted = sorted(sessions, key=lambda r: r.get("last_ts") or r.get("first_ts") or 0, reverse=True)
    primary = sessions_sorted[0]
    alerts: list[str] = []
    warnings: list[str] = []
    if len(sessions_sorted) > 1:
        warnings.append(
            f"telemetry matched {len(sessions_sorted)} sessions for {session_q!r}; "
            f"evaluated most recent {str(primary.get('id') or '')[:12]} (pass exact ID prefix)"
        )
    is_alert = primary.get("flag") == "ALERT"
    if is_alert:
        alerts.append(
            f"telemetry ALERT: calls={primary['calls']}/{call_limit}, "
            f"peak_context={primary['peak_context']}/{context_limit}"
        )
    info = {
        "skipped": False,
        "matched": len(sessions_sorted),
        "id": primary.get("id"),
        "calls": primary.get("calls"),
        "peak_context": primary.get("peak_context"),
        "prompt_tokens": primary.get("prompt_tokens"),
        "flag": "ALERT" if is_alert else "ok",
    }
    return info, alerts, warnings


def format_plain(payload: dict[str, Any]) -> str:
    lines = [
        f"status: {payload['status']}",
        f"functional_status: {payload['functional_status']}",
        f"telemetry_status: {payload['telemetry_status']}",
        f"worktree: {payload['worktree']}",
        f"base: {payload['base']}",
        f"clean: {payload['clean']}",
        f"commits: {len(payload['commits'])}",
    ]
    for commit in payload["commits"][:5]:
        lines.append(f"  {commit}")
    if len(payload["commits"]) > 5:
        lines.append(f"  ... (+{len(payload['commits']) - 5} more)")
    if payload["diff_stat_summary"]:
        lines.append(f"diff_stat: {payload['diff_stat_summary']}")
    lines.append(f"python_files_checked: {len(payload['python_files'])}")
    suite = payload.get("suite")
    if suite is not None:
        lines.append(f"suite: {'OK' if suite['ok'] else 'FAIL'} ({suite.get('ran') or 'no summary'})")
        for fail in suite.get("failures") or []:
            lines.append(f"  {fail}")
    telem = payload.get("telemetry")
    if telem is not None:
        if telem.get("skipped"):
            lines.append(f"telemetry: skipped ({telem.get('reason')})")
        elif telem.get("matched", 0) > 0:
            lines.append(
                f"telemetry: {telem['flag']} calls={telem['calls']} "
                f"peak={telem['peak_context']} prompt={telem['prompt_tokens']}"
            )
    for warn in payload.get("warnings") or []:
        lines.append(f"WARN: {warn}")
    for alert in payload.get("alerts") or []:
        lines.append(f"ALERT: {alert}")
    if len(lines) > MAX_PLAIN_LINES:
        lines = lines[: MAX_PLAIN_LINES - 1] + ["... (output truncated)"]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify a milestone worktree against repository gates.")
    parser.add_argument("--worktree", required=True, help="Path to the milestone worktree or checkout.")
    parser.add_argument("--base", required=True, help="Base branch or commit ref to compare against.")
    parser.add_argument("--session", default=None, help="Optional session ID prefix or label for telemetry.")
    parser.add_argument("--suite-log", default=None, help="Optional path to a run-test.py suite log.")
    parser.add_argument("--call-limit", type=int, default=100, help="Max LLM calls before telemetry ALERT.")
    parser.add_argument("--context-limit", type=int, default=150_000, help="Max peak context tokens before ALERT.")
    parser.add_argument(
        "--allowed-path",
        action="append",
        default=[],
        help="Repeatable glob pattern of allowed modified file paths relative to repo root.",
    )
    parser.add_argument(
        "--telemetry-warn-only",
        action="store_true",
        help="Report telemetry alerts as warnings without failing the exit code.",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    worktree = os.path.abspath(args.worktree)

    if not os.path.isdir(worktree):
        print(f"error: worktree directory does not exist: {worktree}", file=sys.stderr)
        return 2
    if run_cmd(["git", "-C", worktree, "rev-parse", "--git-dir"]).returncode != 0:
        print(f"error: not a git repository: {worktree}", file=sys.stderr)
        return 2
    if run_cmd(["git", "-C", worktree, "rev-parse", "--verify", f"{args.base}^{{commit}}"]).returncode != 0:
        print(f"error: invalid base ref: {args.base}", file=sys.stderr)
        return 2

    functional_alerts: list[str] = []
    telemetry_alerts: list[str] = []
    warnings: list[str] = []

    status_proc = run_cmd(["git", "-C", worktree, "status", "--short"])
    dirty_lines = [line for line in status_proc.stdout.splitlines() if line.strip()]
    clean = len(dirty_lines) == 0
    if not clean:
        functional_alerts.append(f"dirty working tree ({len(dirty_lines)} item(s))")

    log_proc = run_cmd(["git", "-C", worktree, "log", "--oneline", f"{args.base}..HEAD"])
    commits = [line.strip() for line in log_proc.stdout.splitlines() if line.strip()]

    diff_check_proc = run_cmd(["git", "-C", worktree, "diff", "--check", f"{args.base}...HEAD"])
    diff_check_ok = diff_check_proc.returncode == 0 and not diff_check_proc.stdout.strip()
    if not diff_check_ok:
        functional_alerts.append("git diff --check reported whitespace or conflict marker issues")

    stat_proc = run_cmd(["git", "-C", worktree, "diff", "--stat", f"{args.base}...HEAD"])
    stat_lines = [line.strip() for line in stat_proc.stdout.splitlines() if line.strip()]
    diff_stat_summary = stat_lines[-1] if stat_lines else ""

    python_files, py_alerts = check_python_limits(worktree, args.base)
    functional_alerts.extend(py_alerts)

    scope_alerts = check_allowed_paths(worktree, args.base, args.allowed_path)
    functional_alerts.extend(scope_alerts)

    suite_info = None
    if args.suite_log:
        suite_info, suite_alerts = check_suite_log(args.suite_log)
        functional_alerts.extend(suite_alerts)

    telemetry_info = None
    telemetry_status = "none"
    if args.session:
        telemetry_info, telem_alerts, telem_warns = check_telemetry(
            args.session, args.call_limit, args.context_limit, worktree=worktree,
        )
        warnings.extend(telem_warns)
        if telemetry_info.get("skipped"):
            telemetry_status = "skipped"
        elif telem_alerts:
            telemetry_status = "ALERT"
            telemetry_alerts.extend(telem_alerts)
        else:
            telemetry_status = "ok"

    functional_status = "PASS" if not functional_alerts else "FAIL"
    if args.telemetry_warn_only and telemetry_alerts:
        warnings.extend(telemetry_alerts)
        alerts = list(functional_alerts)
    else:
        alerts = functional_alerts + telemetry_alerts

    passed = len(alerts) == 0
    payload = {
        "status": "PASS" if passed else "FAIL",
        "functional_status": functional_status,
        "telemetry_status": telemetry_status,
        "worktree": worktree,
        "base": args.base,
        "clean": clean,
        "commits": commits,
        "diff_check_ok": diff_check_ok,
        "diff_stat_summary": diff_stat_summary,
        "python_files": python_files,
        "suite": suite_info,
        "telemetry": telemetry_info,
        "warnings": warnings,
        "alerts": alerts,
    }
    if args.as_json:
        print(json.dumps(payload))
    else:
        print(format_plain(payload))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
