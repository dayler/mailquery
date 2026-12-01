#!/usr/bin/env python3
"""Summarize DSH session telemetry per session: LLM calls, prompt/output tokens
and peak prompt context. Flags sessions that exceed injected limits.

The orchestrator injects the effective limits (from the CLAUDE.md limits table
or the plan protocol override); this script holds no policy of its own.

Usage:
  python3 scripts/session-telemetry.py [--call-limit N] [--context-limit N]
                                       [--json] [session-dir-or-bucket ...]
Default bucket: ~/.dsh/sessions/--Users-dayler-dev-github-mailquery--
Requires the zstd CLI on PATH.
"""
import argparse
import json
import os
import subprocess
import sys

DEFAULT_BUCKET = "~/.dsh/sessions/--Users-dayler-dev-github-mailquery--"


def iter_records(session_dir):
    archive = os.path.join(session_dir, "session.v4.jsonl.zstd")
    if not os.path.isfile(archive):
        return
    proc = subprocess.run(["zstd", "-dcf", archive], capture_output=True)
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def summarize(session_dir):
    calls = prompt = output = peak = 0
    name = os.path.basename(session_dir)[:8]
    for rec in iter_records(session_dir):
        data = rec.get("data") or {}
        if rec.get("type") == "subagent/descriptor":
            name = data.get("label") or name
        usage = data.get("usage")
        if not isinstance(usage, dict) or "inputTokens" not in usage:
            continue
        calls += 1
        ctx = (usage.get("inputTokens", 0) + usage.get("cacheReadTokens", 0)
               + usage.get("cacheWriteTokens", 0))
        prompt += ctx
        output += usage.get("outputTokens", 0)
        peak = max(peak, ctx)
    if calls == 0:
        return None
    return {"session": name, "calls": calls, "prompt_tokens": prompt,
            "output_tokens": output, "peak_context": peak}


def collect(paths):
    dirs = []
    for arg in paths:
        if os.path.isfile(os.path.join(arg, "session.v4.jsonl.zstd")):
            dirs.append(arg)
        elif os.path.isdir(arg):
            dirs.extend(sorted(
                os.path.join(arg, d) for d in os.listdir(arg)
                if os.path.isdir(os.path.join(arg, d))))
    rows = [r for r in (summarize(d) for d in dirs) if r]
    rows.sort(key=lambda r: r["calls"], reverse=True)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", default=[os.path.expanduser(DEFAULT_BUCKET)])
    ap.add_argument("--call-limit", type=int, default=100,
                    help="max LLM calls before ALERT (inject tool-call-budget)")
    ap.add_argument("--context-limit", type=int, default=150_000,
                    help="max peak prompt context tokens before ALERT (inject peak-context-tokens)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()
    paths = args.paths or [os.path.expanduser(DEFAULT_BUCKET)]
    rows = collect(paths)
    for r in rows:
        r["flag"] = "ALERT" if (r["calls"] > args.call_limit
                                or r["peak_context"] > args.context_limit) else "ok"
    if args.json:
        print(json.dumps({"call_limit": args.call_limit,
                          "context_limit": args.context_limit, "sessions": rows}))
        return
    print(f"limits: calls>{args.call_limit} or peak>{args.context_limit}")
    print(f"{'session':<26}{'calls':>6}{'prompt_M':>10}{'out_k':>8}{'peak_k':>8}  flag")
    for r in rows:
        print(f"{r['session']:<26}{r['calls']:>6}{r['prompt_tokens']/1e6:>10.2f}"
              f"{r['output_tokens']/1e3:>8.0f}{r['peak_context']/1e3:>8.0f}  {r['flag']}")


if __name__ == "__main__":
    main()