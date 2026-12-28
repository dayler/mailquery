"""Warning construction and grouping shared by the command payloads.

``costly_scan_warning`` reports a text-mode search that read many bodies or
spent a long time scanning. ``plugin_unavailable_warning`` reports a declared
plugin that failed or is incompatible. ``assemble_search_warnings`` fixes the
order of the warnings of ``search``. ``group_warnings`` collapses repeated
``W_*`` codes into one compact line, kept at the position of the first
occurrence, and handles any plugin-owned code generically.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

#: Bodies read by a text scan from which the costly-scan warning applies.
COSTLY_SCAN_MIN_READS = 150
#: Scan duration in milliseconds from which the costly-scan warning applies.
COSTLY_SCAN_MIN_DURATION_MS = 3000
#: Warning of a text search that scanned many bodies or took a long time.
W_COSTLY_SCAN = (
    "W_COSTLY_SCAN: read {messages_read} bodies in {seconds} s; "
    "filter these results or use show UID instead of rescanning"
)
#: Warning emitted when ``--include-mailbox`` expands search scope beyond ``config.toml``.
W_SCOPE_EXPANDED = "W_SCOPE_EXPANDED: searched extra mailbox(es) outside config.toml: {folders}"
#: Warning emitted when a declared plugin cannot be used in the current runtime.
W_PLUGIN_UNAVAILABLE = "W_PLUGIN_UNAVAILABLE"

_WARNING_CODE_RE = re.compile(
    r"^[ \t]*(W_[A-Z0-9_]{1,62})(?:[ \t]*\([0-9]+\))?[ \t]*:"
)
_WARNING_CODE_FULL_RE = re.compile(r"W_[A-Z0-9_]{1,62}")
_PLUGIN_CODE_FULL_RE = re.compile(r"[A-Z0-9_]{1,64}")

#: Codes whose compact item is ``<uid> (<n>)``.
_COUNT_CODES = frozenset(
    {
        "W_EXTERNAL_LINKS",
        "W_SCRIPT_LINK",
        "W_LONG_URL",
        "W_NON_ASCII_DOMAIN",
        "W_HIDDEN_CONTENT",
    }
)
#: Codes whose compact item is just ``<uid>``, taken after the last `` in ``.
_UID_CODES = frozenset(
    {
        "W_REPLY_TO_MISMATCH",
        "W_HTML_NO_TEXT",
        "W_ATTACHMENTS_UNAVAILABLE",
    }
)
#: Codes whose compact item is ``<uid> (<motivo>)`` with the body-failure rules.
_BODY_FAILURE_CODES = frozenset({"W_BODY_UNREADABLE"})

_ATTACHMENT_RE = re.compile(r"^attachment\s+(\d+)\s+contains\s+(.+?)\s+in\s+(\S+)$")
_UID_AFTER_RE = re.compile(r"(?:^|\s)uid\s+(\S+)")


def warning_code(warning: Any) -> str:
    """Return the ``W_*`` code of a warning, or ``""`` when it has none.

    Both individual (``W_CODE: ...``) and grouped (``W_CODE (N): ...``) forms
    are recognized. A non-string value has no code.
    """
    if not isinstance(warning, str):
        return ""
    match = _WARNING_CODE_RE.match(warning)
    return match.group(1) if match else ""


def is_valid_warning_code(code: Any) -> bool:
    """Return True when ``code`` matches ``W_[A-Z0-9_]{1,62}``."""
    return isinstance(code, str) and _WARNING_CODE_FULL_RE.fullmatch(code) is not None


def _single_line(value: Any) -> str:
    """Sanitized text on a single line without surrounding whitespace."""
    from mailquery.output import sanitize_text

    text = sanitize_text(str(value))
    return text.replace("\n", " ").replace("\t", " ").strip()


def plugin_unavailable_warning(
    driver: str,
    code: str,
    message: str,
    plugin_code: str | None = None,
) -> str:
    """Render the warning for a declared plugin that failed or is incompatible.

    The format is ``W_PLUGIN_UNAVAILABLE: <driver> [<code>]: <message>``, or
    ``W_PLUGIN_UNAVAILABLE: <driver> [<code>|<plugin_code>]: <message>`` when
    ``plugin_code`` is a valid plugin-owned code. An invalid plugin code is
    omitted, and every field loses terminal escapes and invisible characters
    and is kept on a single line.
    """
    driver_text = _single_line(driver)
    code_text = _single_line(code)
    message_text = _single_line(message)
    plugin = None
    if isinstance(plugin_code, str) and _PLUGIN_CODE_FULL_RE.fullmatch(plugin_code):
        plugin = plugin_code
    bracket = f"{code_text}|{plugin}" if plugin is not None else code_text
    return f"{W_PLUGIN_UNAVAILABLE}: {driver_text} [{bracket}]: {message_text}"


def scope_expanded_warning(folders: Sequence[str]) -> str | None:
    """Return ``W_SCOPE_EXPANDED`` when ``folders`` names extra mailboxes, else ``None``."""
    unique = list(dict.fromkeys(str(folder).strip() for folder in folders if str(folder).strip()))
    if not unique:
        return None
    return W_SCOPE_EXPANDED.format(folders=", ".join(unique))


def costly_scan_warning(scan: Mapping[str, Any]) -> str | None:
    """Return the costly-scan warning of a text scan, or ``None``.

    The warning applies only when ``scan["mode"]`` is ``"text"`` and the scan
    read at least :data:`COSTLY_SCAN_MIN_READS` bodies or lasted at least
    :data:`COSTLY_SCAN_MIN_DURATION_MS` milliseconds. The duration is shown in
    seconds with one decimal.
    """
    if not isinstance(scan, Mapping) or scan.get("mode") != "text":
        return None
    reads = scan.get("messages_read") or 0
    duration = scan.get("duration_ms") or 0
    if reads < COSTLY_SCAN_MIN_READS and duration < COSTLY_SCAN_MIN_DURATION_MS:
        return None
    seconds = f"{round(duration / 1000, 1):.1f}"
    return W_COSTLY_SCAN.format(messages_read=reads, seconds=seconds)


def assemble_search_warnings(
    scope_warnings: Sequence[str],
    scan: Mapping[str, Any],
    *,
    truncated_warning: str | None = None,
    message_warnings: Sequence[str] = (),
) -> list[str]:
    """Return the warnings of ``search`` in response order.

    Scope warnings come first, then the truncation warning when present, then
    the costly-scan warning when it applies, and finally the per-message
    warnings.
    """
    warnings = list(scope_warnings)
    if truncated_warning:
        warnings.append(truncated_warning)
    costly = costly_scan_warning(scan)
    if costly is not None:
        warnings.append(costly)
    warnings.extend(message_warnings)
    return warnings


def group_warnings(
    warnings: Sequence[str],
    *,
    attachments: Sequence[Mapping[str, Any]] | None = None,
) -> list[str]:
    """Collapse repeated ``W_*`` codes into one compact warning each.

    A code that appears once keeps its original text. A code that appears two
    or more times becomes ``W_CODE (<N>): <item>, ...`` at the position of its
    first occurrence, with one compact item per occurrence. Warnings without a
    ``W_*`` code are kept unchanged.
    """
    codes = [warning_code(warning) for warning in warnings]
    counts = Counter(code for code in codes if code)
    emitted: set[str] = set()
    grouped: list[str] = []
    for warning, code in zip(warnings, codes):
        if not code or counts[code] < 2:
            grouped.append(warning)
            continue
        if code in emitted:
            continue
        emitted.add(code)
        items = [
            _compact_item(candidate, code, attachments)
            for candidate, candidate_code in zip(warnings, codes)
            if candidate_code == code
        ]
        grouped.append(f"{code} ({counts[code]}): {', '.join(items)}")
    return grouped


def _compact_item(
    warning: str,
    code: str,
    attachments: Sequence[Mapping[str, Any]] | None,
) -> str:
    """Return the compact item of one occurrence of ``code``.

    Codes without a known core compaction rule, including every plugin-owned
    ``W_*`` code, use their detail as the compact item.
    """
    detail = _detail(warning)
    if code == "W_SENDER_AUTH_FAILED":
        return _sender_auth_item(detail)
    if code in _COUNT_CODES:
        return _count_item(detail, code)
    if code in _UID_CODES:
        return _uid_item(detail)
    if code in _BODY_FAILURE_CODES:
        return _body_failure_item(detail)
    if code == "W_ATTACHMENT_ACTIVE_CONTENT":
        return _attachment_item(detail, attachments)
    return detail


def _detail(warning: str) -> str:
    """Text after the first ``: `` of a warning, or the warning itself."""
    _code, separator, detail = warning.partition(": ")
    return detail if separator else warning


def _sender_auth_item(detail: str) -> str:
    """``<uid> (<results>)`` of a ``W_SENDER_AUTH_FAILED`` warning."""
    results, separator, uid = detail.rpartition(" in ")
    if not separator or not results.strip() or not uid.strip():
        return detail
    return f"{uid.strip()} ({results.strip()})"


def _count_item(detail: str, code: str) -> str:
    """``<uid> (<n>)`` of a warning that counts affected items."""
    separator_text = " of " if code == "W_HIDDEN_CONTENT" else " in "
    before, separator, uid = detail.rpartition(separator_text)
    count = before.split(" ", 1)[0] if before else ""
    if not separator or not uid.strip() or not count.isdigit():
        return detail
    return f"{uid.strip()} ({count})"


def _uid_item(detail: str) -> str:
    """``<uid>`` taken after the last `` in `` of the detail."""
    _before, separator, uid = detail.rpartition(" in ")
    if separator and uid.strip():
        return uid.strip()
    return detail.strip()


def _body_failure_item(detail: str) -> str:
    """``<uid> (<motivo>)`` of an unreadable body.

    In ``... in <uid>`` the motivo is the text before `` in ``. In
    ``... for uid <uid> ...`` the uid follows ``for uid `` and the motivo is
    the rest with that fragment removed and repeated spaces collapsed.
    """
    match = _UID_AFTER_RE.search(detail)
    if match:
        uid = match.group(1)
        removed = detail.replace(f"for uid {uid}", " ", 1)
        motivo = re.sub(r"\s+", " ", removed).strip()
        return f"{uid} ({motivo})"
    before, separator, uid = detail.rpartition(" in ")
    if separator and before.strip() and uid.strip():
        return f"{uid.strip()} ({before.strip()})"
    return detail.strip()


def _attachment_item(
    detail: str,
    attachments: Sequence[Mapping[str, Any]] | None,
) -> str:
    """``<sanitized_name> (<kind>)`` of an active-content attachment warning."""
    match = _ATTACHMENT_RE.match(detail.strip())
    if match is None:
        return detail
    index = int(match.group(1))
    kind = match.group(2).strip()
    name = _attachment_name(index, attachments) or f"attachment {index}"
    return f"{name} ({kind})"


def _attachment_name(
    index: int,
    attachments: Sequence[Mapping[str, Any]] | None,
) -> str | None:
    """Sanitized name of the delivered attachment with ``index``, if any."""
    if attachments is None:
        return None
    for attachment in attachments:
        if not isinstance(attachment, Mapping):
            continue
        try:
            attachment_index = int(attachment.get("index"))
        except (TypeError, ValueError):
            continue
        if attachment_index != index:
            continue
        name = attachment.get("sanitized_name")
        return str(name) if name else None
    return None
