"""Best-effort local query telemetry written to ``~/.mailquery/logs/``.

The module builds one record with eleven fixed keys per executed command and
appends it to ``queries.jsonl`` (JSON Lines) or ``queries.csv`` (RFC 4180 with
``\\n`` terminators), rotating the active file by size and keeping five
backups. Every I/O failure is ignored; callers only invoke this module when
telemetry is enabled and pass the already serialized standard output so the
response size is measured without serializing twice. ``source`` is derived
from the ``MAILQUERY_CALLER`` environment variable at write time.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import shlex
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from mailquery import __version__, _platform
from mailquery.config_schema import TelemetryConfig
from mailquery.logging_setup import current_run_id

JSONL_FILENAME = "queries.jsonl"
CSV_FILENAME = "queries.csv"
CSV_COLUMNS = (
    "ts",
    "run_id",
    "version",
    "source",
    "command",
    "args",
    "drivers",
    "duration_ms",
    "response_bytes",
    "response_chars",
    "result",
)
_CSV_HEADER = ",".join(CSV_COLUMNS) + "\n"
BYTES_PER_MIB = 1_048_576
BACKUP_COUNT = 5

_ERROR_LINE_RE = re.compile(
    r"^\s*(?P<source>[^\s\[]+)\s*\[(?P<code>[A-Z0-9_]+)(?:\|(?P<plugin>[A-Z0-9_]+))?\]"
)
_STRUCTURED_ERROR_RE = re.compile(
    r"^(?P<source>[^:\s]+):(?P<code>E_[A-Z0-9_]+)(?:\|(?P<plugin>[A-Z0-9_]+))?$"
)
_BARE_CODE_RE = re.compile(r"^E_[A-Z0-9_]+$")
_WARNING_CODE_RE = re.compile(r"^\s*(W_[A-Z0-9_]{1,62})(?:\s*\([0-9]+\))?\s*:")
_PLUGIN_WARNING_RE = re.compile(
    r"^\s*W_PLUGIN_UNAVAILABLE:\s*(?P<driver>\S+)\s*\[(?P<code>[^\]]+)\]"
)


def record_query(
    *,
    home: Path,
    command: str,
    args: Sequence[str] = (),
    drivers: Sequence[str] = (),
    duration_ms: int = 0,
    stdout_text: str = "",
    exit_code: int = 0,
    code: str = "OK",
    errors: Sequence[Any] = (),
    warnings: Sequence[Any] = (),
    payload: Mapping[str, Any] | None = None,
    telemetry: TelemetryConfig | None = None,
) -> None:
    """Append one telemetry record for a post-config command execution.

    ``args`` is the raw argument vector and ``stdout_text`` the exact string
    written to standard output. ``warnings`` must be the raw warnings captured
    before they are grouped; ``errors`` holds raw failure lines or objects
    with a ``code`` attribute. On success ``payload`` is the command payload
    used to extract the per-command metrics. ``telemetry`` supplies the output
    format and size limit; it defaults to :class:`TelemetryConfig`.
    """
    settings = telemetry if telemetry is not None else TelemetryConfig()
    exit_value = int(exit_code)
    raw_errors: Sequence[Any] = errors
    if exit_value != 0 and not raw_errors and isinstance(payload, Mapping):
        raw_errors = payload.get("errors") or ()
    resolved_code = _resolve_code(exit_value, code, payload)
    result = _build_result(exit_value, resolved_code, raw_errors, warnings, command, payload)
    record = {
        "ts": _timestamp(),
        "run_id": current_run_id(),
        "version": __version__,
        "source": _source(),
        "command": str(command),
        "args": [str(argument) for argument in args],
        "drivers": _unique_drivers(drivers),
        "duration_ms": int(duration_ms),
        "response_bytes": len(stdout_text.encode("utf-8")),
        "response_chars": len(stdout_text),
        "result": result,
    }
    try:
        _write_event(Path(home), settings, record)
    except OSError:
        return


def _source() -> str:
    return "mcp" if os.environ.get("MAILQUERY_CALLER") == "mcp" else "cli"


def _timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def _unique_drivers(drivers: Sequence[Any]) -> list[str]:
    seen: set[str] = set()
    names: list[str] = []
    for driver in drivers:
        name = str(driver)
        if not name or name in seen:
            continue
        seen.add(name)
        names.append(name)
    return names


def _resolve_code(exit_code: int, code: str, payload: Mapping[str, Any] | None) -> str:
    if exit_code == 0:
        return "OK"
    if isinstance(code, str) and code.startswith("E_"):
        return code
    if isinstance(payload, Mapping):
        candidate = payload.get("code")
        if isinstance(candidate, str) and candidate.startswith("E_"):
            return candidate
    return "E_INTERNAL"


def _build_result(
    exit_code: int,
    code: str,
    errors: Sequence[Any],
    warnings: Sequence[Any],
    command: str,
    payload: Mapping[str, Any] | None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "exit_code": exit_code,
        "code": code,
        "errors": [] if exit_code == 0 else _structured_errors(errors),
        "warnings": _structured_warnings(warnings),
    }
    if exit_code == 0 and isinstance(payload, Mapping):
        result.update(_command_metrics(command, payload))
    return result


def _format_error(source: str, code: str, plugin: str | None) -> str:
    if plugin:
        return f"{source}:{code}|{plugin}"
    return f"{source}:{code}"


def _structured_errors(raw_errors: Sequence[Any]) -> list[str]:
    codes: list[str] = []
    for raw in raw_errors:
        extracted = _structured_error(raw)
        if extracted:
            codes.append(extracted)
    return codes


def _structured_error(raw: Any) -> str:
    if isinstance(raw, str):
        match = _ERROR_LINE_RE.match(raw)
        if match is not None:
            return _format_error(match.group("source"), match.group("code"), match.group("plugin"))
        stripped = raw.strip()
        match = _STRUCTURED_ERROR_RE.match(stripped)
        if match is not None:
            return _format_error(match.group("source"), match.group("code"), match.group("plugin"))
        if _BARE_CODE_RE.match(stripped):
            return f"core:{stripped}"
        return ""
    value = getattr(raw, "code", None)
    if not isinstance(value, str) or not value:
        return ""
    source = getattr(raw, "source", None) or getattr(raw, "driver", None) or "core"
    plugin = getattr(raw, "plugin_code", None)
    return _format_error(str(source), value, plugin if isinstance(plugin, str) else None)


def _structured_warnings(raw_warnings: Sequence[Any]) -> list[str]:
    codes: list[str] = []
    seen: set[str] = set()
    for raw in raw_warnings:
        extracted = _structured_warning(raw)
        if not extracted or extracted in seen:
            continue
        seen.add(extracted)
        codes.append(extracted)
    return codes


def _structured_warning(raw: Any) -> str:
    if not isinstance(raw, str):
        return ""
    match = _WARNING_CODE_RE.match(raw)
    if match is None:
        return ""
    code = match.group(1)
    if code != "W_PLUGIN_UNAVAILABLE":
        return code
    plugin = _PLUGIN_WARNING_RE.match(raw)
    if plugin is None:
        return code
    driver = plugin.group("driver").strip()
    bracket = plugin.group("code").strip()
    return f"{code}:{driver}:{bracket}"


def _int_value(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _length(value: Any, fallback: Any) -> int:
    if isinstance(value, (list, tuple)):
        return len(value)
    return _int_value(fallback)


def _mapping_list(value: Any) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, Mapping)]


def _command_metrics(command: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    if command == "search":
        return _search_metrics(payload)
    if command == "new":
        return {
            "count": _int_value(payload.get("count")),
            "truncated": bool(payload.get("truncated")),
        }
    if command == "show":
        return _show_metrics(payload)
    if command == "attachment":
        return _attachment_metrics(payload)
    if command == "mailboxes":
        return {"count": _length(payload.get("accounts"), payload.get("count"))}
    if command == "doctor":
        return {"failed_checks": _failed_checks(payload)}
    return {}


def _search_metrics(payload: Mapping[str, Any]) -> dict[str, Any]:
    metrics: dict[str, Any] = {"count": _int_value(payload.get("count"))}
    if "truncated" in payload:
        metrics["truncated"] = bool(payload.get("truncated"))
    scan = payload.get("scan")
    scan_map = scan if isinstance(scan, Mapping) else {}
    metrics["scan"] = {
        "mode": str(scan_map.get("mode", "")),
        "candidates": _int_value(scan_map.get("candidates")),
        "messages_read": _int_value(scan_map.get("messages_read")),
    }
    return metrics


def _show_metrics(payload: Mapping[str, Any]) -> dict[str, Any]:
    messages = payload.get("messages")
    count = len(messages) if isinstance(messages, list) else _int_value(payload.get("count"))
    metrics: dict[str, Any] = {"count": count}
    failed = payload.get("failed")
    failed_count = len(failed) if isinstance(failed, list) else 0
    if failed_count > 0:
        metrics["failed_count"] = failed_count
    undelivered = payload.get("not_delivered")
    undelivered_count = len(undelivered) if isinstance(undelivered, list) else 0
    if undelivered_count > 0:
        metrics["not_delivered_count"] = undelivered_count
    return metrics


def _attachment_metrics(payload: Mapping[str, Any]) -> dict[str, Any]:
    attachments = payload.get("attachments")
    entries = attachments if isinstance(attachments, list) else []
    count = len(entries) if isinstance(attachments, list) else _int_value(payload.get("count"))
    cached = sum(
        1 for entry in entries if isinstance(entry, Mapping) and entry.get("cached")
    )
    size = sum(
        _int_value(entry.get("size_bytes"))
        for entry in entries
        if isinstance(entry, Mapping)
    )
    return {"count": count, "cached_count": cached, "attachments_bytes": size}


def _failed_checks(payload: Mapping[str, Any]) -> int:
    failed = 0
    for check in _mapping_list(payload.get("checks")):
        if check.get("ok") is False:
            failed += 1
    for plugin in _mapping_list(payload.get("plugins")):
        for check in _mapping_list(plugin.get("checks")):
            if check.get("ok") is False:
                failed += 1
    return failed


def _jsonl_line(record: Mapping[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"


def _csv_row(record: Mapping[str, Any]) -> str:
    row = (
        str(record["ts"]),
        str(record["run_id"]),
        str(record["version"]),
        str(record["source"]),
        str(record["command"]),
        shlex.join(str(argument) for argument in record["args"]),
        ",".join(str(driver) for driver in record["drivers"]),
        str(record["duration_ms"]),
        str(record["response_bytes"]),
        str(record["response_chars"]),
        json.dumps(record["result"], ensure_ascii=False, separators=(",", ":")),
    )
    buffer = io.StringIO(newline="")
    csv.writer(buffer, lineterminator="\n").writerow(row)
    return buffer.getvalue()


def _rotate(path: Path) -> None:
    for index in range(BACKUP_COUNT, 0, -1):
        source = path if index == 1 else path.with_name(f"{path.name}.{index - 1}")
        target = path.with_name(f"{path.name}.{index}")
        if source.exists():
            os.replace(source, target)


def _append_private(path: Path, text: str) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(descriptor, "a", encoding="utf-8", newline="") as handle:
        _platform.fchmod_private(handle.fileno())
        handle.write(text)


def _write_event(home: Path, settings: TelemetryConfig, record: Mapping[str, Any]) -> None:
    logs_dir = home / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    _platform.chmod_private_dir(logs_dir)
    csv_mode = settings.format == "csv"
    name = CSV_FILENAME if csv_mode else JSONL_FILENAME
    path = logs_dir / name
    header = _CSV_HEADER if csv_mode else ""
    body = _csv_row(record) if csv_mode else _jsonl_line(record)
    try:
        size = path.stat().st_size if path.exists() else 0
    except OSError:
        size = 0
    limit = int(settings.max_size_mb) * BYTES_PER_MIB
    if size > 0 and size + len(body.encode("utf-8")) > limit:
        _rotate(path)
        size = 0
    text = body if size > 0 else header + body
    _append_private(path, text)
