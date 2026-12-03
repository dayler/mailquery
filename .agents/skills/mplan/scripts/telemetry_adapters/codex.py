"""Codex CLI session telemetry adapter (~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl)."""
import collections
import datetime
import json
import os

NAME = "codex"


def default_bucket(repo_root: str) -> str | None:
    override = os.environ.get("AGENT_TELEMETRY_BUCKET", "").strip()
    if override:
        return os.path.expanduser(override)
    return os.path.expanduser("~/.codex/sessions")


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


def _matches_repo(session_file: str, repo_root: str | None) -> bool:
    if not repo_root:
        return True
    target = os.path.realpath(repo_root)
    try:
        fh = open(session_file, "r", encoding="utf-8", errors="replace")
    except OSError:
        return False
    with fh:
        for idx, line in enumerate(fh):
            if idx > 10:
                break
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("type") == "session_meta":
                cwd = (rec.get("payload") or {}).get("cwd")
                if not cwd:
                    return False
                cwd_real = os.path.realpath(str(cwd))
                return cwd_real == target or cwd_real.startswith(target + os.sep)
    return False


def _walk_codex_dir(root_dir: str, filter_repo: bool, repo_root: str | None) -> list[tuple[str, float]]:
    found: list[tuple[str, float]] = []
    for root, _dirs, files in os.walk(root_dir):
        for fname in files:
            if not fname.endswith(".jsonl"):
                continue
            full = os.path.join(root, fname)
            if filter_repo and not _matches_repo(full, repo_root):
                continue
            found.append((full, os.path.getmtime(full)))
    return found


def list_sessions(paths: list[str], recent: int | None, repo_root: str | None = None) -> list[tuple[str, float]]:
    entries: list[tuple[str, float]] = []
    default_root = os.path.abspath(os.path.expanduser("~/.codex/sessions"))
    for arg in paths:
        if os.path.isfile(arg) and arg.endswith(".jsonl"):
            entries.append((arg, os.path.getmtime(arg)))
        elif os.path.isdir(arg):
            filter_repo = os.path.abspath(arg) == default_root
            entries.extend(_walk_codex_dir(arg, filter_repo, repo_root))
    entries.sort(key=lambda item: item[1], reverse=True)
    if recent is not None and recent > 0:
        entries = entries[:recent]
    return entries


def summarize(session_file: str) -> dict | None:
    sid = os.path.splitext(os.path.basename(session_file))[0]
    calls = input_toks = cache_read = output = peak = turns = 0
    first_ts = last_ts = None
    models: set[str] = set()
    tools: collections.Counter = collections.Counter()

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
            ts = _parse_ts_ms(rec.get("timestamp"))
            if ts is not None:
                first_ts = ts if first_ts is None else min(first_ts, ts)
                last_ts = ts if last_ts is None else max(last_ts, ts)
            rtype = rec.get("type")
            payload = rec.get("payload") or {}
            if rtype == "session_meta" and payload.get("id"):
                sid = str(payload["id"])
            elif rtype == "turn_context":
                turns += 1
                if payload.get("model"):
                    models.add(str(payload["model"]))
            elif rtype == "response_item" and payload.get("type") == "function_call":
                tools[str(payload.get("name") or "?")] += 1
            elif rtype == "event_msg" and payload.get("type") == "token_count":
                info = payload.get("info") or {}
                last_usage = info.get("last_token_usage") or {}
                if not isinstance(last_usage, dict) or "input_tokens" not in last_usage:
                    continue
                calls += 1
                in_t = int(last_usage.get("input_tokens") or 0)
                cr_t = int(last_usage.get("cached_input_tokens") or 0)
                out_t = int(last_usage.get("output_tokens") or 0)
                non_cached = max(0, in_t - cr_t)
                input_toks += non_cached
                cache_read += cr_t
                output += out_t
                peak = max(peak, in_t)

    if calls == 0:
        return None
    prompt = input_toks + cache_read
    dur_s = round((last_ts - first_ts) / 1000.0, 1) if first_ts and last_ts else 0.0
    return {
        "id": sid,
        "session": sid[:12],
        "parent": None,
        "origin": "codex",
        "depth": 0,
        "calls": calls,
        "turns": turns,
        "prompt_tokens": prompt,
        "input_tokens": input_toks,
        "cache_read_tokens": cache_read,
        "cache_write_tokens": 0,
        "output_tokens": output,
        "peak_context": peak,
        "models": sorted(models),
        "top_tools": dict(tools.most_common(6)),
        "first_ts": first_ts,
        "last_ts": last_ts,
        "duration_s": dur_s,
    }
