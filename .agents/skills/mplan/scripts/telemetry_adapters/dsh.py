"""DSH session telemetry adapter (~/.dsh/sessions/--<slug>--/*/session.v4.jsonl.zstd)."""
import collections
import json
import os
import re
import shutil
import subprocess

NAME = "dsh"


def bucket_name_for_path(path: str) -> str:
    norm = os.path.abspath(path)
    slug = re.sub(r"[\\/:]+", "-", norm).strip("-")
    return f"--{slug}--"


def default_bucket(repo_root: str) -> str | None:
    override = (
        os.environ.get("AGENT_TELEMETRY_BUCKET", "").strip()
        or os.environ.get("DSH_TELEMETRY_BUCKET", "").strip()
    )
    if override:
        return os.path.expanduser(override)
    return os.path.expanduser(os.path.join("~/.dsh/sessions", bucket_name_for_path(repo_root)))


def list_sessions(paths: list[str], recent: int | None, repo_root: str | None = None) -> list[tuple[str, float]]:
    if shutil.which("zstd") is None:
        return []
    entries: list[tuple[str, float]] = []
    for arg in paths:
        direct = os.path.join(arg, "session.v4.jsonl.zstd")
        if os.path.isfile(direct):
            entries.append((arg, os.path.getmtime(direct)))
        elif os.path.isdir(arg):
            for name in os.listdir(arg):
                archive = os.path.join(arg, name, "session.v4.jsonl.zstd")
                if os.path.isfile(archive):
                    entries.append((os.path.join(arg, name), os.path.getmtime(archive)))
    entries.sort(key=lambda item: item[1], reverse=True)
    if recent is not None and recent > 0:
        entries = entries[:recent]
    return entries


def _iter_records(session_dir: str):
    archive = os.path.join(session_dir, "session.v4.jsonl.zstd")
    if not os.path.isfile(archive) or shutil.which("zstd") is None:
        return
    proc = subprocess.run(["zstd", "-dcf", archive], capture_output=True)
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def summarize(session_dir: str) -> dict | None:
    sid = os.path.basename(session_dir)
    calls = input_toks = cache_read = cache_write = output = peak = turns = 0
    compactions = tool_calls = reads = grep_glob = read_chars = 0
    read_call_ids: set[str] = set()
    label = title = parent = origin = None
    depth = 0
    first_ts = last_ts = None
    models: set[str] = set()
    tools: collections.Counter = collections.Counter()

    for rec in _iter_records(session_dir):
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
        elif rtype == "compaction/start":
            compactions += 1
        elif rtype == "tool/call":
            tname = data.get("name") or data.get("tool") or "?"
            tools[tname] += 1
            tool_calls += 1
            if tname == "read":
                reads += 1
                cid = data.get("callId")
                if isinstance(cid, str) and cid:
                    read_call_ids.add(cid)
            elif tname in ("grep", "glob"):
                grep_glob += 1
        elif rtype == "tool/result":
            msg = data.get("message") or {}
            cid = msg.get("toolCallId")
            if isinstance(cid, str) and cid in read_call_ids:
                content = msg.get("content") or []
                if isinstance(content, list):
                    read_chars += sum(len(c.get("text", "")) for c in content if isinstance(c, dict))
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
        "tool_calls": tool_calls,
        "compactions": compactions,
        "reads": reads,
        "grep_glob": grep_glob,
        "read_chars": read_chars,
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
