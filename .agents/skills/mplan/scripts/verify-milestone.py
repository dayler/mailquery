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
import shlex
import subprocess
import sys
from typing import Any

RAN_RE = re.compile(r"^Ran \d+ tests? in ")
STATUS_RE = re.compile(r"^(OK|FAILED)(\s+\(.*\))?$")
FAIL_RE = re.compile(r"^(FAIL|ERROR): .+")
COV_TOTAL_RE = re.compile(r"^TOTAL\s+.*?(\d+(?:\.\d+)?%)\s*$")
HANDOFF_REF_RE = re.compile(r"work/M[0-9]+[a-z]?-handoff\.md")
DIFF_STAT_TABLE_RE = re.compile(r"^\|\s*[^\n|]+\s*\|\s*\d+\s+[+-]+\s*\|")
MAX_PLAIN_LINES = 40
DEFAULT_EVIDENCE_MAX_LINES = 35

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


def parse_scope_limits(raw_items: list[str]) -> tuple[dict[str, int], str | None]:
    limits: dict[str, int] = {}
    for item in raw_items:
        if "=" not in item:
            return {}, f"invalid --scope-limit {item!r}: expected PREFIX=INT"
        prefix, val_str = item.rsplit("=", 1)
        prefix = prefix.replace("\\", "/").strip()
        try:
            limit = int(val_str.strip())
        except ValueError:
            return {}, f"invalid --scope-limit {item!r}: line limit must be an integer"
        if not prefix or limit <= 0:
            return {}, f"invalid --scope-limit {item!r}: prefix must be non-empty and limit > 0"
        limits[prefix] = limit
    return limits, None


def scope_limit_for(rel_path: str, scope_limits: dict[str, int]) -> int | None:
    norm = rel_path.replace("\\", "/")
    if not norm.endswith(".py"):
        return None
    for prefix, limit in scope_limits.items():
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


def measure_python_source(source: str, max_line_length: int | None) -> dict[str, int]:
    lines = source.splitlines()
    long_lines = sum(1 for line in lines if max_line_length is not None and len(line) > max_line_length)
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


def check_python_limits(
    worktree: str,
    base: str,
    scope_limits: dict[str, int],
    max_line_length: int | None,
    max_nesting: int | None,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not scope_limits and max_line_length is None and max_nesting is None:
        return [], []
    proc = run_cmd(["git", "-C", worktree, "diff", "--name-only", "--diff-filter=ACMR", f"{base}...HEAD"])
    if proc.returncode != 0:
        return [], [f"git diff --name-only failed: {proc.stderr.strip()}"]
    checked: list[dict[str, Any]] = []
    alerts: list[str] = []
    for rel_path in [line.strip() for line in proc.stdout.splitlines() if line.strip()]:
        if not rel_path.replace("\\", "/").endswith(".py"):
            continue
        line_limit = scope_limit_for(rel_path, scope_limits)
        if scope_limits and line_limit is None and max_line_length is None and max_nesting is None:
            continue
        abs_path = os.path.join(worktree, rel_path)
        if not os.path.isfile(abs_path):
            continue
        with open(abs_path, "r", encoding="utf-8", errors="replace") as fh:
            cur = measure_python_source(fh.read(), max_line_length)
        base_proc = run_cmd(["git", "-C", worktree, "show", f"{base}:{rel_path}"])
        is_new = base_proc.returncode != 0
        base_m = None if is_new else measure_python_source(base_proc.stdout, max_line_length)
        violations = evaluate_file_limits(rel_path, line_limit, max_line_length, max_nesting, cur, base_m)
        checked.append({"path": rel_path, "is_new": is_new, **cur, "violations": violations})
        alerts.extend(violations)
    return checked, alerts


def evaluate_file_limits(
    rel_path: str,
    line_limit: int | None,
    max_line_length: int | None,
    max_nesting: int | None,
    cur: dict[str, int],
    base: dict[str, int] | None,
) -> list[str]:
    violations: list[str] = []
    if base is None:
        if line_limit is not None and cur["lines"] > line_limit:
            violations.append(f"{rel_path}: {cur['lines']} lines exceeds limit {line_limit}")
        if max_line_length is not None and cur["long_lines"] > 0:
            violations.append(f"{rel_path}: {cur['long_lines']} line(s) exceed {max_line_length} chars")
        if max_nesting is not None and cur["max_nesting"] > max_nesting:
            violations.append(f"{rel_path}: nesting depth {cur['max_nesting']} exceeds limit {max_nesting}")
        return violations

    if line_limit is not None and cur["lines"] > line_limit and cur["lines"] > base["lines"]:
        violations.append(f"{rel_path}: legacy file grew over limit ({base['lines']} -> {cur['lines']} > {line_limit})")
    if max_line_length is not None and cur["long_lines"] > base["long_lines"]:
        added = cur["long_lines"] - base["long_lines"]
        violations.append(f"{rel_path}: added {added} line(s) over {max_line_length} chars")
    if max_nesting is not None and cur["max_nesting"] > max_nesting and cur["max_nesting"] > base["max_nesting"]:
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
    telemetry_cmd: str | None = None,
) -> tuple[dict[str, Any], list[str], list[str]]:
    if telemetry_cmd:
        base_cmd = shlex.split(telemetry_cmd)
    else:
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-telemetry.py")
        if not os.path.isfile(script_path):
            warn = "telemetry skipped: session-telemetry.py unavailable"
            return {"skipped": True, "reason": warn}, [], [warn]
        base_cmd = [sys.executable, script_path]

    cmd = base_cmd + [
        "--session", session_q,
        "--call-limit", str(call_limit),
        "--context-limit", str(context_limit),
        "--json",
    ]
    try:
        proc = subprocess.run(cmd, cwd=worktree, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as exc:
        warn = f"telemetry skipped: failed to run telemetry command ({exc})"
        return {"skipped": True, "reason": warn}, [], [warn]
    if proc.returncode != 0:
        warn = f"telemetry skipped: telemetry command exited {proc.returncode}"
        return {"skipped": True, "reason": warn}, [], [warn]
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {"skipped": False, "matched": 0}, ["telemetry: invalid JSON from telemetry command"], []

    if data.get("skipped"):
        warn = str(data.get("reason") or "telemetry skipped: no harness session data available")
        return {"skipped": True, "reason": warn}, [], [warn]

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
    ev = payload.get("evidence")
    if ev is not None:
        ev_status = "PASS" if ev["ok"] else "FAIL"
        lines.append(
            f"evidence: {ev_status} ({ev['path']}, lines={ev['lines']}/{ev['max_lines']}, "
            f"cov={ev['coverage']}, handoff_ref={ev['handoff_ref']})"
        )
    prop = payload.get("proposals")
    if prop is not None:
        if prop["present"]:
            lines.append(f"proposals: present ({prop['path']}, lines={prop['lines']})")
        else:
            lines.append(f"proposals: none ({prop['path']})")
    for warn in payload.get("warnings") or []:
        lines.append(f"WARN: {warn}")
    for alert in payload.get("alerts") or []:
        lines.append(f"ALERT: {alert}")
    if len(lines) > MAX_PLAIN_LINES:
        lines = lines[: MAX_PLAIN_LINES - 1] + ["... (output truncated)"]
    return "\n".join(lines)


def _resolve_in_worktree(worktree: str, rel_or_abs: str) -> str:
    if os.path.isabs(rel_or_abs):
        return rel_or_abs
    return os.path.join(worktree, rel_or_abs)


def _touched_src_files(worktree: str, base: str) -> list[str]:
    proc = run_cmd(["git", "-C", worktree, "diff", "--name-only", f"{base}...HEAD"])
    return [line.strip() for line in proc.stdout.splitlines() if line.strip().startswith("src/")]


def check_evidence_file(
    worktree: str,
    base: str,
    evidence_arg: str,
    max_lines: int,
) -> tuple[dict[str, Any], list[str]]:
    full_path = _resolve_in_worktree(worktree, evidence_arg)
    rel_display = evidence_arg.replace("\\", "/")
    alerts: list[str] = []
    if not os.path.isfile(full_path):
        alerts.append(f"evidence file missing: {rel_display}")
        return {
            "ok": False,
            "path": rel_display,
            "lines": 0,
            "max_lines": max_lines,
            "coverage": "missing",
            "handoff_ref": "ok",
        }, alerts

    with open(full_path, encoding="utf-8") as fh:
        raw_lines = fh.read().splitlines()
    line_count = len(raw_lines)
    text = "\n".join(raw_lines)
    if line_count == 0:
        alerts.append(f"evidence file is empty: {rel_display}")
    if line_count > max_lines:
        alerts.append(f"evidence file exceeds {max_lines} lines: {rel_display} has {line_count} lines")

    low = text.lower()
    required_checks = [
        ("Git", ("**git:**", "- git:")),
        ("ACs -> tests", ("**acs", "ac-")),
        ("Goldens", ("**goldens:**", "- goldens:")),
        ("Risks/Riesgos", ("**risks", "**riesgos")),
    ]
    for label, markers in required_checks:
        if not any(m in low for m in markers):
            alerts.append(f"evidence missing required field {label!r}: {rel_display}")

    has_src = bool(_touched_src_files(worktree, base))
    cov_line = next((ln for ln in raw_lines if "**cov:**" in ln.lower() or ln.lower().startswith("- cov:")), "")
    cov_status = "none"
    if cov_line:
        if "%" in cov_line:
            cov_status = "yes"
        elif "deferred" in cov_line.lower() or "diferida" in cov_line.lower():
            cov_status = "deferred"
        else:
            cov_status = "unparsed"
    if has_src and cov_status not in ("yes", "deferred"):
        alerts.append(f"evidence missing coverage (or explicit deferred reason) for src/ changes: {rel_display}")

    if any(DIFF_STAT_TABLE_RE.match(ln) for ln in raw_lines):
        alerts.append(f"evidence contains forbidden diff --stat table: {rel_display}")

    handoff_status = "ok"
    plan_root = os.path.dirname(os.path.dirname(os.path.abspath(full_path)))
    for ref in set(HANDOFF_REF_RE.findall(text)):
        if not os.path.isfile(os.path.join(plan_root, ref)):
            handoff_status = "missing"
            alerts.append(f"evidence references nonexistent handoff file: {ref}")

    return {
        "ok": len(alerts) == 0,
        "path": rel_display,
        "lines": line_count,
        "max_lines": max_lines,
        "coverage": cov_status,
        "handoff_ref": handoff_status,
    }, alerts


def check_proposals_file(worktree: str, proposals_arg: str) -> dict[str, Any]:
    full_path = _resolve_in_worktree(worktree, proposals_arg)
    rel_display = proposals_arg.replace("\\", "/")
    if not os.path.isfile(full_path):
        return {"present": False, "path": rel_display, "lines": 0}
    with open(full_path, encoding="utf-8") as fh:
        count = sum(1 for _ in fh)
    return {"present": True, "path": rel_display, "lines": count}


def _parse_cov_log(cov_log_path: str) -> str:
    if not os.path.isfile(cov_log_path):
        return "<X>% total (`<mod>` <Y>%)"
    with open(cov_log_path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            match = COV_TOTAL_RE.match(line.strip())
            if match:
                return f"{match.group(1)} total"
    return "<X>% total (`<mod>` <Y>%)"


def emit_evidence_scaffold(
    worktree: str,
    base: str,
    evidence_arg: str,
    suite_info: dict[str, Any] | None,
    cov_log: str | None,
) -> str:
    full_path = _resolve_in_worktree(worktree, evidence_arg)
    branch = run_cmd(["git", "-C", worktree, "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip() or "HEAD"
    base_sha = run_cmd(["git", "-C", worktree, "rev-parse", "--short", base]).stdout.strip() or base
    stem = os.path.splitext(os.path.basename(full_path))[0]
    cov_val = _parse_cov_log(cov_log) if cov_log else "<X>% total (`<mod>` <Y>%) | or deferred (<reason>)"
    if suite_info is not None:
        suite_val = f"{'OK' if suite_info['ok'] else 'FAIL'} ({suite_info.get('ran') or 'no summary'})"
    else:
        suite_val = "not run (fill if milestone runs full suite)"

    lines = [
        f"# Evidence — {stem}",
        f"- **Git:** `{branch}` | base `{base_sha}`",
        "- **one:** <N> tests OK (<duration>) — `<test modules>`",
        f"- **cov:** {cov_val}",
        f"- **suite:** {suite_val}",
        "- **ACs -> tests:**",
        "  - AC-<N>: `<ID range>` (`<test module>`)",
        "- **Goldens:** none",
        "- **Risks / debt / decisions / pending:** none",
    ]
    os.makedirs(os.path.dirname(os.path.abspath(full_path)), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return full_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify a milestone worktree against repository gates.")
    parser.add_argument("--worktree", required=True, help="Path to the milestone worktree or checkout.")
    parser.add_argument("--base", required=True, help="Base branch or commit ref to compare against.")
    parser.add_argument("--session", default=None, help="Optional session ID prefix or label for telemetry.")
    parser.add_argument(
        "--suite-log",
        default=None,
        help="Optional path to a unittest suite log file.",
    )
    parser.add_argument("--call-limit", type=int, default=100, help="Max LLM calls before telemetry ALERT.")
    parser.add_argument("--context-limit", type=int, default=150_000, help="Max peak context tokens before ALERT.")
    parser.add_argument(
        "--scope-limit",
        action="append",
        default=[],
        help="Repeatable Python file line limit as PREFIX=INT (e.g. src/=800).",
    )
    parser.add_argument("--max-line-length", type=int, default=None, help="Optional max Python line length.")
    parser.add_argument("--max-nesting", type=int, default=None, help="Optional max Python control-flow nesting.")
    parser.add_argument(
        "--telemetry-cmd",
        default=None,
        help="Optional telemetry command override (default: sibling session-telemetry.py).",
    )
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
    parser.add_argument("--evidence", default=None, help="Optional milestone evidence file path to validate.")
    parser.add_argument(
        "--evidence-max-lines",
        type=int,
        default=DEFAULT_EVIDENCE_MAX_LINES,
        help=f"Maximum allowed lines in the evidence file (default: {DEFAULT_EVIDENCE_MAX_LINES}).",
    )
    parser.add_argument("--proposals", default=None, help="Optional milestone proposals file path to inspect.")
    parser.add_argument(
        "--emit-evidence",
        default=None,
        help="Emit a compact objective evidence scaffold at this path (ignores it in the clean check).",
    )
    parser.add_argument("--cov-log", default=None, help="Optional coverage log file parsed by --emit-evidence.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    worktree = os.path.abspath(args.worktree)

    scope_limits, scope_err = parse_scope_limits(args.scope_limit)
    if scope_err:
        print(f"error: {scope_err}", file=sys.stderr)
        return 2
    if args.max_line_length is not None and args.max_line_length <= 0:
        print("error: --max-line-length must be > 0", file=sys.stderr)
        return 2
    if args.max_nesting is not None and args.max_nesting <= 0:
        print("error: --max-nesting must be > 0", file=sys.stderr)
        return 2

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
    if args.emit_evidence:
        emit_rel = os.path.relpath(_resolve_in_worktree(worktree, args.emit_evidence), worktree).replace("\\", "/")
        dirty_lines = [ln for ln in dirty_lines if not ln.replace("\\", "/").endswith(emit_rel)]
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

    python_files, py_alerts = check_python_limits(
        worktree, args.base, scope_limits, args.max_line_length, args.max_nesting,
    )
    functional_alerts.extend(py_alerts)

    scope_alerts = check_allowed_paths(worktree, args.base, args.allowed_path)
    functional_alerts.extend(scope_alerts)

    suite_info = None
    if args.suite_log:
        suite_info, suite_alerts = check_suite_log(args.suite_log)
        functional_alerts.extend(suite_alerts)

    if args.emit_evidence:
        emit_evidence_scaffold(worktree, args.base, args.emit_evidence, suite_info, args.cov_log)

    evidence_info = None
    if args.evidence:
        evidence_info, ev_alerts = check_evidence_file(
            worktree, args.base, args.evidence, args.evidence_max_lines,
        )
        functional_alerts.extend(ev_alerts)

    proposals_info = None
    if args.proposals:
        proposals_info = check_proposals_file(worktree, args.proposals)

    telemetry_info = None
    telemetry_status = "none"
    if args.session:
        telemetry_info, telem_alerts, telem_warns = check_telemetry(
            args.session,
            args.call_limit,
            args.context_limit,
            worktree=worktree,
            telemetry_cmd=args.telemetry_cmd,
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
        "evidence": evidence_info,
        "proposals": proposals_info,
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
