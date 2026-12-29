#!/usr/bin/env python3
"""Summarize agent session telemetry across supported harnesses.

Facade that dispatches session discovery and parsing to harness adapters under
`telemetry_adapters/` (`dsh`, `claude`, `codex`, `qwen`) and provides unified
filtering, tree rendering, aggregated totals, and limit alerts.

Usage:
  python3 session-telemetry.py [--harness auto|dsh|claude|codex|qwen|none]
                               [--call-limit N] [--context-limit N]
                               [--recent N] [--session ID_OR_LABEL]
                               [--parent ID_PREFIX] [--tree] [--summary]
                               [--fail-on-alert] [--json]
                               [session-path-or-bucket ...]
"""
import argparse
import collections
import datetime
import json
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from telemetry_adapters import ADAPTERS  # noqa: E402


def resolve_repo_root(cwd: str | None = None) -> str:
    base_cmd = ["git", "-C", cwd] if cwd else ["git"]
    common = subprocess.run(
        base_cmd + ["rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True,
        text=True,
    )
    if common.returncode == 0:
        common_dir = common.stdout.strip()
        if common_dir and os.path.basename(common_dir) == ".git":
            return os.path.dirname(common_dir)
    top = subprocess.run(base_cmd + ["rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode == 0 and top.stdout.strip():
        return top.stdout.strip()
    return os.path.abspath(cwd or os.getcwd())


def detect_env_harness() -> str | None:
    if os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_ENTRYPOINT"):
        return "claude"
    if os.environ.get("CODEX_CI") or os.environ.get("CODEX_SANDBOX") or os.environ.get("CODEX_THREAD_ID"):
        return "codex"
    if os.environ.get("DSH_SESSION_ID") or os.environ.get("DSH_TELEMETRY_BUCKET"):
        return "dsh"
    return None


def _detect_adapter_for_paths(paths: list[str], repo_root: str) -> tuple[str | None, list[tuple[str, float]]]:
    best_name: str | None = None
    best_entries: list[tuple[str, float]] = []
    best_mtime = -1.0
    for name, adapter in ADAPTERS.items():
        entries = adapter.list_sessions(paths, recent=None, repo_root=repo_root)
        if not entries or entries[0][1] <= best_mtime:
            continue
        if adapter.summarize(entries[0][0]) is None:
            continue
        best_name = name
        best_entries = entries
        best_mtime = entries[0][1]
    return best_name, best_entries


def select_adapter(
    harness: str,
    explicit_paths: list[str],
    repo_root: str,
    recent: int | None,
) -> tuple[str | None, list[str], str | None]:
    if harness == "none":
        return None, [], "telemetry disabled (--harness none)"

    if harness != "auto":
        adapter = ADAPTERS.get(harness)
        if adapter is None:
            return None, [], f"unknown telemetry harness: {harness}"
        paths = explicit_paths or ([b] if (b := adapter.default_bucket(repo_root)) else [])
        entries = adapter.list_sessions(paths, recent=recent, repo_root=repo_root)
        if not entries and not explicit_paths:
            return harness, [], f"no {harness} session bucket found for repository"
        return harness, [p for p, _ in entries], None

    if explicit_paths:
        name, entries = _detect_adapter_for_paths(explicit_paths, repo_root)
        if name is None:
            return None, [], "no compatible session files found in provided paths"
        if recent is not None and recent > 0:
            entries = entries[:recent]
        return name, [p for p, _ in entries], None

    env_hint = detect_env_harness()
    if env_hint and env_hint in ADAPTERS:
        adapter = ADAPTERS[env_hint]
        bucket = adapter.default_bucket(repo_root)
        if bucket:
            entries = adapter.list_sessions([bucket], recent=recent, repo_root=repo_root)
            if entries:
                return env_hint, [p for p, _ in entries], None

    best_name: str | None = None
    best_entries: list[tuple[str, float]] = []
    best_mtime = -1.0
    for name, adapter in ADAPTERS.items():
        bucket = adapter.default_bucket(repo_root)
        if not bucket or not os.path.exists(bucket):
            continue
        entries = adapter.list_sessions([bucket], recent=recent, repo_root=repo_root)
        if entries and entries[0][1] > best_mtime:
            best_name = name
            best_entries = entries
            best_mtime = entries[0][1]

    if best_name is None:
        return None, [], "no compatible harness session bucket found"
    return best_name, [p for p, _ in best_entries], None


def filter_rows(rows: list[dict], session_q: str | None, parent_q: str | None) -> list[dict]:
    if parent_q:
        pq = parent_q.lower()
        by_id = {r["id"]: r for r in rows}
        children: dict[str, list[str]] = collections.defaultdict(list)
        for r in rows:
            if r["parent"] and r["parent"] != r["id"] and r["parent"] in by_id:
                children[r["parent"]].append(r["id"])
        matched_roots = [r["id"] for r in rows if r["id"].lower().startswith(pq)]
        keep: set[str] = set()
        stack = list(matched_roots)
        while stack:
            cur = stack.pop()
            if cur in keep:
                continue
            keep.add(cur)
            stack.extend(children.get(cur, []))
        rows = [r for r in rows if r["id"] in keep]
    if session_q:
        sq = session_q.lower()
        rows = [
            r for r in rows
            if r["id"].lower().startswith(sq) or sq in r["session"].lower()
        ]
    return rows


def fmt_dur(seconds: float) -> str:
    mins = seconds / 60.0
    if mins >= 60:
        return f"{int(mins // 60)}h{int(mins % 60):02d}m"
    return f"{mins:.0f}m"


def fmt_utc(ms: int | float | None) -> str:
    if not ms:
        return "?"
    return datetime.datetime.fromtimestamp(ms / 1000.0, datetime.timezone.utc).strftime("%m-%d %H:%MZ")


def print_tree(rows: list[dict]) -> None:
    by_id = {r["id"]: r for r in rows}
    children: dict[str, list[str]] = collections.defaultdict(list)
    roots: list[str] = []
    for r in rows:
        p = r["parent"]
        if p and p != r["id"] and p in by_id:
            children[p].append(r["id"])
        else:
            roots.append(r["id"])
    roots.sort(key=lambda sid: by_id[sid]["first_ts"] or 0)

    def walk(sid: str, indent: int) -> None:
        r = by_id[sid]
        models = ",".join(m.split("/")[-1] for m in r["models"]) or "?"
        pad = "  " * indent
        print(
            f"{pad}{sid[:12]} {fmt_utc(r['first_ts'])} {fmt_dur(r['duration_s']):>6} "
            f"calls={r['calls']:>4} in={r['input_tokens']/1e3:>6.0f}k "
            f"cacheR={r['cache_read_tokens']/1e6:>6.2f}M out={r['output_tokens']/1e3:>5.0f}k "
            f"peak={r['peak_context']/1e3:>4.0f}k {r['flag']:<5} [{models}] {r['session'][:48]}"
        )
        for child in sorted(children.get(sid, []), key=lambda c: by_id[c]["first_ts"] or 0):
            walk(child, indent + 1)

    for root in roots:
        walk(root, 0)


def _aggregate_rows(rows: list[dict]) -> dict:
    calls = sum(r["calls"] for r in rows)
    in_toks = sum(r["input_tokens"] for r in rows)
    cache_read = sum(r["cache_read_tokens"] for r in rows)
    cache_write = sum(r["cache_write_tokens"] for r in rows)
    output = sum(r["output_tokens"] for r in rows)
    prompt = sum(r["prompt_tokens"] for r in rows)
    peak = max((r["peak_context"] for r in rows), default=0)
    alerts = sum(1 for r in rows if r.get("flag") == "ALERT")
    hit_pct = round(100.0 * cache_read / prompt, 1) if prompt > 0 else 0.0
    return {
        "sessions": len(rows),
        "calls": calls,
        "input_tokens": in_toks,
        "cache_read_tokens": cache_read,
        "cache_write_tokens": cache_write,
        "output_tokens": output,
        "prompt_tokens": prompt,
        "total_tokens": prompt + output,
        "cache_hit_pct": hit_pct,
        "peak_context": peak,
        "alerts": alerts,
    }


def compute_summary(rows: list[dict]) -> dict:
    by_id = {r["id"]: r for r in rows}
    leads = [r for r in rows if not r["parent"] or r["parent"] == r["id"] or r["parent"] not in by_id]
    subagents = [r for r in rows if r["parent"] and r["parent"] != r["id"] and r["parent"] in by_id]
    return {
        "lead": _aggregate_rows(leads),
        "subagents": _aggregate_rows(subagents),
        "total": _aggregate_rows(rows),
    }


def print_summary(summary: dict) -> None:
    print("summary:")
    print(f"  {'group':<10}{'sess':>5}{'calls':>6}{'in_k':>8}{'cacheR_M':>10}{'out_k':>8}"
          f"{'total_M':>9}{'hit%':>7}{'peak_k':>8}{'alerts':>7}")
    for group in ("lead", "subagents", "total"):
        g = summary[group]
        print(
            f"  {group:<10}{g['sessions']:>5}{g['calls']:>6}"
            f"{g['input_tokens']/1e3:>8.0f}{g['cache_read_tokens']/1e6:>10.2f}"
            f"{g['output_tokens']/1e3:>8.0f}{g['total_tokens']/1e6:>9.2f}"
            f"{g['cache_hit_pct']:>6.1f}%{g['peak_context']/1e3:>8.0f}{g['alerts']:>7}"
        )


def _evaluate_orchestrator_health(
    rows: list[dict],
    adapter_name: str,
    compaction_limit: int,
    read_limit: int,
    cursor_path: str | None,
    as_json: bool,
    fail_on_alert: bool,
) -> int:
    by_id = {r["id"]: r for r in rows}
    leads = [r for r in rows if not r.get("parent") or r["parent"] == r["id"] or r["parent"] not in by_id]
    candidates = leads or rows
    if not candidates:
        if as_json:
            print(json.dumps({"harness": adapter_name, "supported": False, "reason": "no matching session"}))
        else:
            print("orchestrator health: no matching session")
        return 0

    candidates.sort(key=lambda r: r.get("last_ts") or r.get("first_ts") or 0, reverse=True)
    lead = candidates[0]
    if "compactions" not in lead or "reads" not in lead:
        payload = {
            "harness": adapter_name,
            "id": lead["id"],
            "supported": False,
            "reason": f"unsupported by adapter {adapter_name}",
        }
        if as_json:
            print(json.dumps(payload))
        else:
            print(f"orchestrator: {lead['id'][:12]} | health: n/a (unsupported by adapter {adapter_name})")
        return 0

    prev = {"compactions": 0, "reads": 0, "grep_glob": 0, "read_chars": 0}
    if cursor_path and os.path.isfile(cursor_path):
        try:
            with open(cursor_path, encoding="utf-8") as fh:
                saved = json.load(fh)
            if saved.get("id") == lead["id"]:
                prev = saved
        except (OSError, json.JSONDecodeError):
            pass

    delta_comp = max(0, lead["compactions"] - int(prev.get("compactions", 0)))
    delta_reads = max(0, lead["reads"] - int(prev.get("reads", 0)))
    delta_grep = max(0, lead.get("grep_glob", 0) - int(prev.get("grep_glob", 0)))
    delta_chars = max(0, lead.get("read_chars", 0) - int(prev.get("read_chars", 0)))

    if cursor_path:
        os.makedirs(os.path.dirname(os.path.abspath(cursor_path)), exist_ok=True)
        with open(cursor_path, "w", encoding="utf-8") as fh:
            json.dump({
                "id": lead["id"],
                "compactions": lead["compactions"],
                "reads": lead["reads"],
                "grep_glob": lead.get("grep_glob", 0),
                "read_chars": lead.get("read_chars", 0),
            }, fh)

    comp_alert = delta_comp > compaction_limit
    read_alert = delta_reads > read_limit
    has_alert = comp_alert or read_alert
    payload = {
        "harness": adapter_name,
        "supported": True,
        "id": lead["id"],
        "llm_calls": lead["calls"],
        "tool_calls": lead.get("tool_calls", 0),
        "peak_context": lead["peak_context"],
        "cache_read_tokens": lead["cache_read_tokens"],
        "cursor_used": bool(cursor_path),
        "delta": {
            "compactions": delta_comp,
            "reads": delta_reads,
            "grep_glob": delta_grep,
            "read_chars": delta_chars,
        },
        "limits": {"compactions": compaction_limit, "reads": read_limit},
        "alerts": {
            "compactions": comp_alert,
            "reads": read_alert,
        },
        "flag": "ALERT" if has_alert else "ok",
    }
    if as_json:
        print(json.dumps(payload))
    else:
        c_tag = " [ALERT]" if comp_alert else ""
        r_tag = " [ALERT]" if read_alert else ""
        scope = "delta (since cursor)" if cursor_path else "cumulative"
        print(
            f"orchestrator: {lead['id'][:12]} | llm_calls={lead['calls']} | "
            f"tool_calls={lead.get('tool_calls', 0)} | peak={lead['peak_context']/1e3:.0f}k | "
            f"cacheRead={lead['cache_read_tokens']/1e6:.2f}M"
        )
        print(
            f"{scope}: compactions={delta_comp} (limit {compaction_limit}){c_tag} | "
            f"reads={delta_reads} (limit {read_limit}){r_tag} | "
            f"grep_glob={delta_grep} | read_chars={delta_chars/1e3:.1f}k"
        )
    return 1 if (fail_on_alert and has_alert) else 0


def main(argv: list[str] | None = None) -> int:
    default_harness = (os.environ.get("AGENT_TELEMETRY_HARNESS") or "auto").strip().lower()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=[])
    ap.add_argument(
        "--harness",
        choices=["auto", "none", *sorted(ADAPTERS.keys())],
        default=default_harness if default_harness in {"auto", "none", *ADAPTERS} else "auto",
        help="telemetry adapter to use (default: AGENT_TELEMETRY_HARNESS or auto)",
    )
    ap.add_argument("--call-limit", type=int, default=100, help="max LLM calls before ALERT")
    ap.add_argument("--context-limit", type=int, default=150_000, help="max peak prompt context tokens before ALERT")
    ap.add_argument("--recent", type=int, default=None, help="scan only the N most recently modified sessions")
    ap.add_argument("--session", default=None, help="filter by session id prefix or label substring")
    ap.add_argument("--parent", default=None, help="include matching root session id prefix and all its descendants")
    ap.add_argument("--tree", action="store_true", help="print hierarchy with models, cache split, and totals")
    ap.add_argument("--summary", action="store_true", help="print aggregated lead/subagents/total summary")
    ap.add_argument("--fail-on-alert", action="store_true", help="exit 1 if any reported session is flagged ALERT")
    ap.add_argument(
        "--orchestrator-health",
        action="store_true",
        help="report root-session compaction and read health (informative unless --fail-on-alert)",
    )
    ap.add_argument("--cursor", default=None, help="cursor JSON file for per-batch/wave orchestrator deltas")
    ap.add_argument("--compaction-limit", type=int, default=3, help="max orchestrator compactions before ALERT")
    ap.add_argument("--read-limit", type=int, default=8, help="max orchestrator reads before ALERT")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    repo_root = resolve_repo_root()
    adapter_name, session_paths, skip_reason = select_adapter(args.harness, args.paths, repo_root, args.recent)
    if skip_reason is not None:
        empty_summary = compute_summary([])
        if args.json:
            print(json.dumps({
                "harness": adapter_name or args.harness,
                "skipped": True,
                "reason": skip_reason,
                "call_limit": args.call_limit,
                "context_limit": args.context_limit,
                "sessions": [],
                "summary": empty_summary,
            }))
        else:
            print(f"telemetry skipped: {skip_reason}")
        return 0

    adapter = ADAPTERS[adapter_name]
    rows = [r for r in (adapter.summarize(p) for p in session_paths) if r]
    rows = filter_rows(rows, args.session, args.parent)
    if args.orchestrator_health:
        return _evaluate_orchestrator_health(
            rows,
            adapter_name,
            args.compaction_limit,
            args.read_limit,
            args.cursor,
            args.json,
            args.fail_on_alert,
        )
    for r in rows:
        r["flag"] = "ALERT" if (r["calls"] > args.call_limit
                                or r["peak_context"] > args.context_limit) else "ok"

    summary = compute_summary(rows)
    if not args.tree:
        rows.sort(key=lambda r: r["calls"], reverse=True)

    if args.json:
        print(json.dumps({
            "harness": adapter_name,
            "skipped": False,
            "call_limit": args.call_limit,
            "context_limit": args.context_limit,
            "sessions": rows,
            "summary": summary,
        }))
    elif args.tree:
        print(f"harness: {adapter_name} | limits: calls>{args.call_limit} or peak>{args.context_limit}")
        print_tree(rows)
        print_summary(summary)
    else:
        print(f"harness: {adapter_name} | limits: calls>{args.call_limit} or peak>{args.context_limit}")
        print(f"{'id':<13}{'session':<26}{'calls':>6}{'prompt_M':>10}{'out_k':>8}{'peak_k':>8}  flag")
        for r in rows:
            print(f"{r['id'][:12]:<13}{r['session'][:25]:<26}{r['calls']:>6}"
                  f"{r['prompt_tokens']/1e6:>10.2f}{r['output_tokens']/1e3:>8.0f}"
                  f"{r['peak_context']/1e3:>8.0f}  {r['flag']}")
        if args.summary:
            print_summary(summary)

    if args.fail_on_alert and any(r["flag"] == "ALERT" for r in rows):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
