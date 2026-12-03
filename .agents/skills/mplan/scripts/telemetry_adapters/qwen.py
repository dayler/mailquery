"""Qwen Code session telemetry adapter (~/.qwen/projects/-<slug>/<session-id>.jsonl)."""
import collections
import datetime
import json
import os
import re

NAME = "qwen"

# Record types emitted only by Qwen Code; used to tell its files apart from
# Claude Code transcripts, whose message shape is otherwise compatible.
MARKER_TYPES = frozenset(
    {
        "runtime-config",
        "active-leaf",
        "ai-title",
        "last-prompt",
        "workspace-directories",
        "worktree-state",
    }
)


def bucket_name_for_path(path: str) -> str:
    norm = os.path.abspath(path)
    return re.sub(r"[^A-Za-z0-9-]", "-", norm)


def default_bucket(repo_root: str) -> str | None:
    override = (
        os.environ.get("AGENT_TELEMETRY_BUCKET", "").strip()
        or os.environ.get("QWEN_TELEMETRY_BUCKET", "").strip()
    )
    if override:
        return os.path.expanduser(override)
    return os.path.expanduser(os.path.join("~/.qwen/projects", bucket_name_for_path(repo_root)))


def _parse_ts_ms(raw: object) -> float | None:
    if isinstance(raw, (int, float)):
        return float(raw)
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.timestamp() * 1000.0
    except ValueError:
        return None


def _bucket_files(directory: str) -> list[str]:
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    found: list[str] = []
    for name in names:
        if not name.endswith(".jsonl"):
            continue
        full = os.path.join(directory, name)
        if os.path.isfile(full):
            found.append(full)
    return found


def _worktree_buckets(directory: str) -> list[str]:
    """Sibling buckets of the same repository, one per git worktree."""
    parent = os.path.dirname(os.path.abspath(directory))
    prefix = os.path.basename(os.path.abspath(directory)) + "--"
    try:
        names = os.listdir(parent)
    except OSError:
        return []
    return [
        os.path.join(parent, name)
        for name in names
        if name.startswith(prefix) and os.path.isdir(os.path.join(parent, name))
    ]


def list_sessions(paths: list[str], recent: int | None, repo_root: str | None = None) -> list[tuple[str, float]]:
    entries: dict[str, float] = {}
    for arg in paths:
        if os.path.isfile(arg) and arg.endswith(".jsonl"):
            entries[arg] = os.path.getmtime(arg)
            continue
        if not os.path.isdir(arg):
            continue
        for bucket in [arg, *_worktree_buckets(arg)]:
            for full in _bucket_files(bucket):
                entries[full] = os.path.getmtime(full)
    ordered = sorted(entries.items(), key=lambda item: item[1], reverse=True)
    if recent is not None and recent > 0:
        ordered = ordered[:recent]
    return ordered


def _record_tool_uses(content: object, tools: collections.Counter) -> None:
    if not isinstance(content, list):
        return
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            tools[str(block.get("name") or "?")] += 1


def summarize(session_file: str) -> dict | None:
    sid = os.path.splitext(os.path.basename(session_file))[0]
    label = parent = None
    turns = 0
    first_ts = last_ts = None
    models: set[str] = set()
    tools: collections.Counter = collections.Counter()
    usage_by_msg: dict[str, tuple[int, int, int, int]] = {}
    anon_usages: list[tuple[int, int, int, int]] = []
    saw_marker = False

    try:
        fh = open(session_file, "r", encoding="utf-8", errors="replace")
    except OSError:
        return None

    with fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            rtype = rec.get("type")
            if rtype in MARKER_TYPES:
                saw_marker = True
            ts = _parse_ts_ms(rec.get("timestamp"))
            if ts is not None:
                first_ts = ts if first_ts is None else min(first_ts, ts)
                last_ts = ts if last_ts is None else max(last_ts, ts)
            if rec.get("sessionId") and not rec.get("isSidechain"):
                sid = str(rec["sessionId"])
            if rec.get("isSidechain") and rec.get("sessionId") and parent is None:
                parent = str(rec["sessionId"])
            if rtype == "ai-title" and rec.get("aiTitle"):
                label = str(rec["aiTitle"])
            elif rtype == "user" and "toolUseResult" not in rec:
                turns += 1
            elif rtype == "runtime-config" and rec.get("model"):
                models.add(str(rec["model"]).split("/")[-1])
            msg = rec.get("message")
            if not isinstance(msg, dict):
                continue
            if rtype == "assistant" and msg.get("model"):
                models.add(str(msg["model"]).split("/")[-1])
            _record_tool_uses(msg.get("content"), tools)
            usage = msg.get("usage")
            if not isinstance(usage, dict) or "input_tokens" not in usage:
                continue
            row = (
                int(usage.get("input_tokens") or 0),
                int(usage.get("cache_read_input_tokens") or 0),
                int(usage.get("cache_creation_input_tokens") or 0),
                int(usage.get("output_tokens") or 0),
            )
            mid = msg.get("id")
            if mid:
                usage_by_msg[str(mid)] = row
            else:
                anon_usages.append(row)

    if not saw_marker:
        return None
    all_usages = list(usage_by_msg.values()) + anon_usages
    if not all_usages:
        return None
    if parent == sid:
        parent = None
    non_cached = cache_read = cache_write = output = peak = 0
    for in_t, cr_t, cw_t, out_t in all_usages:
        non_cached += max(0, in_t - cr_t - cw_t)
        cache_read += cr_t
        cache_write += cw_t
        output += out_t
        peak = max(peak, in_t)
    prompt = non_cached + cache_read + cache_write
    dur_s = round((last_ts - first_ts) / 1000.0, 1) if first_ts and last_ts else 0.0
    return {
        "id": sid,
        "session": label or sid[:12],
        "parent": parent,
        "origin": "qwen",
        "depth": 1 if parent else 0,
        "calls": len(all_usages),
        "turns": turns,
        "prompt_tokens": prompt,
        "input_tokens": non_cached,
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