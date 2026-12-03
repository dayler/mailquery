#!/usr/bin/env python3
"""Summarize DSH session telemetry: LLM calls, token usage, peak context,
models and wall duration. Flags sessions that exceed injected limits.

Usage:
  python3 scripts/session-telemetry.py [--call-limit N] [--context-limit N]
                                       [--recent N] [--session ID_OR_LABEL]
                                       [--parent ID_PREFIX] [--tree] [--summary]
                                       [--fail-on-alert] [--json]
                                       [session-dir-or-bucket ...]
Default bucket is derived from the repository root (override via DSH_TELEMETRY_BUCKET).
Requires the zstd CLI on PATH.
"""
import argparse
import collections
import datetime
import json
import os
import re
import subprocess
import sys


def bucket_name_for_path(path: str) -> str:
    norm = os.path.abspath(path)
    slug = re.sub(r"[\\/:]+", "-", norm).strip("-")
    return f"--{slug}--"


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


def default_bucket(cwd: str | None = None) -> str:
    override = os.environ.get("DSH_TELEMETRY_BUCKET", "").strip()
    if override:
        return os.path.expanduser(override)
    root = resolve_repo_root(cwd)
    return os.path.expanduser(os.path.join("~/.dsh/sessions", bucket_name_for_path(root)))


def iter_records(session_dir: str):
    archive = os.path.join(session_dir, "session.v4.jsonl.zstd")
    if not os.path.isfile(archive):
        return
    proc = subprocess.run(["zstd", "-dcf", archive], capture_output=True)
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def summarize(session_dir: str):
    sid = os.path.basename(session_dir)
    calls = input_toks = cache_read = cache_write = output = peak = turns = 0
    label = title = parent = origin = None
    depth = 0
    first_ts = last_ts = None
    models: set[str] = set()
    tools: collections.Counter = collections.Counter()

    for rec in iter_records(session_dir):
        rtype = rec.get("type")
        data = rec.get("data") or {}
        ts = rec.get("time")
        if isinstance(ts, (int, float)):
            first_ts = ts if first_ts is None else min(first_ts, ts)
            last_ts = ts if last_ts is None else max(last_ts, ts)
        if rtype == "session":
            parent = rec.get("parentSession")
            origin = rec.get("origin")
            depth = rec.get("delegationDepth", 0)
            if first_ts is None and isinstance(rec.get("createdAt"), (int, float)):
                first_ts = rec["createdAt"]
        elif rtype == "subagent/descriptor":
            label = data.get("label") or label
            if data.get("agentModel"):
                models.add(f"{data.get('agentProvider', '?')}/{data['agentModel']}")
        elif rtype == "session/title":
            title = data.get("title") or title
        elif rtype == "request/header":
            cfg = (data.get("header") or {}).get("config") or {}
            if cfg.get("model"):
                models.add(f"{cfg.get('provider', '?')}/{cfg['model']}")
        elif rtype == "turn/start":
            turns += 1
        elif rtype == "tool/call":
            tools[data.get("name") or data.get("tool") or "?"] += 1
        elif rtype == "assistant/message":
            usage = data.get("usage")
            if not isinstance(usage, dict) or "inputTokens" not in usage:
                continue
            calls += 1
            in_t = usage.get("inputTokens", 0)
            cr_t = usage.get("cacheReadTokens", 0)
            cw_t = usage.get("cacheWriteTokens", 0)
            ctx = in_t + cr_t + cw_t
            input_toks += in_t
            cache_read += cr_t
            cache_write += cw_t
            output += usage.get("outputTokens", 0)
            peak = max(peak, ctx)

    if calls == 0:
        return None
    prompt = input_toks + cache_read + cache_write
    dur_s = round((last_ts - first_ts) / 1000.0, 1) if first_ts and last_ts else 0.0
    return {
        "id": sid,
        "session": label or title or sid[:12],
        "parent": parent,
        "origin": origin,
        "depth": depth,
        "calls": calls,
        "turns": turns,
        "prompt_tokens": prompt,
        "input_tokens": input_toks,
        "cache_read_tokens": cache_read,
        "cache_write_tokens": cache_write,
        "output_tokens": output,
        "peak_context": peak,
        "models": sorted(models),
        "top_tools": dict(tools.most_common(6)),
        "first_ts": first_ts,
        "last_ts": last_ts,
        "duration_s": dur_s,
    }


def list_session_dirs(paths: list[str], recent: int | None) -> list[str]:
    dirs: list[str] = []
    for arg in paths:
        if os.path.isfile(os.path.join(arg, "session.v4.jsonl.zstd")):
            dirs.append(arg)
        elif os.path.isdir(arg):
            entries = [
                os.path.join(arg, d) for d in os.listdir(arg)
                if os.path.isfile(os.path.join(arg, d, "session.v4.jsonl.zstd"))
            ]
            dirs.extend(entries)
    dirs.sort(key=lambda p: os.path.getmtime(os.path.join(p, "session.v4.jsonl.zstd")), reverse=True)
    if recent is not None and recent > 0:
        dirs = dirs[:recent]
    return dirs


def filter_rows(rows: list[dict], session_q: str | None, parent_q: str | None) -> list[dict]:
    if parent_q:
        pq = parent_q.lower()
        by_id = {r["id"]: r for r in rows}
        children: dict[str, list[str]] = collections.defaultdict(list)
        for r in rows:
            if r["parent"] and r["parent"] in by_id:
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
        if p and p in by_id:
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
    leads = [r for r in rows if not r["parent"] or r["parent"] not in by_id]
    subagents = [r for r in rows if r["parent"] and r["parent"] in by_id]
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=[])
    ap.add_argument("--call-limit", type=int, default=100,
                    help="max LLM calls before ALERT")
    ap.add_argument("--context-limit", type=int, default=150_000,
                    help="max peak prompt context tokens before ALERT")
    ap.add_argument("--recent", type=int, default=None,
                    help="scan only the N most recently modified sessions")
    ap.add_argument("--session", default=None,
                    help="filter by session id prefix or label substring")
    ap.add_argument("--parent", default=None,
                    help="include matching root session id prefix and all its descendants")
    ap.add_argument("--tree", action="store_true",
                    help="print hierarchy with models, cache split, duration, and aggregated totals")
    ap.add_argument("--summary", action="store_true",
                    help="print aggregated lead/subagents/total summary")
    ap.add_argument("--fail-on-alert", action="store_true",
                    help="exit with status 1 if any reported session is flagged ALERT")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    paths = args.paths or [default_bucket()]
    dirs = list_session_dirs(paths, args.recent)
    rows = [r for r in (summarize(d) for d in dirs) if r]
    rows = filter_rows(rows, args.session, args.parent)
    for r in rows:
        r["flag"] = "ALERT" if (r["calls"] > args.call_limit
                                or r["peak_context"] > args.context_limit) else "ok"

    summary = compute_summary(rows)
    if not args.tree:
        rows.sort(key=lambda r: r["calls"], reverse=True)

    if args.json:
        print(json.dumps({
            "call_limit": args.call_limit,
            "context_limit": args.context_limit,
            "sessions": rows,
            "summary": summary,
        }))
    elif args.tree:
        print(f"limits: calls>{args.call_limit} or peak>{args.context_limit}")
        print_tree(rows)
        print_summary(summary)
    else:
        print(f"limits: calls>{args.call_limit} or peak>{args.context_limit}")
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
