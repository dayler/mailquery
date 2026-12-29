"""Error hierarchy and stable exit codes for mailquery.

Every user-facing failure is represented by a :class:`MailqueryError` carrying
a stable ``E_*`` code (the contract consumed by the agent harness), a human
message and an actionable hint. The CLI maps each error to its exit code and
renders it as a flat JSON envelope with root keys ``ok``, ``command``,
``code``, ``errors`` and ``hint``.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any, Final

from mailquery.output import sanitize_text

#: Shape of a plugin-owned error code inside one failure line.
_PLUGIN_CODE_RE: Final[re.Pattern[str]] = re.compile(r"[A-Z0-9_]{1,64}")

# Exit code -> error codes. Exit 0 means success.
_EXIT_ERRORS: Final[dict[int, tuple[str, ...]]] = {
    1: ("E_INTERNAL",),
    2: (
        "E_USAGE",
        "E_CONFIG_INVALID",
        "E_CONFIG_ACCOUNT_UNKNOWN",
        "E_ACCOUNT_AMBIGUOUS",
        "E_ACCOUNT_NOT_IN_SCOPE",
        "E_MAILBOX_NOT_FOUND",
        "E_BAD_TIME",
        "E_BAD_FILTER",
        "E_DRIVER_UNKNOWN",
        "E_ATTACHMENTS_DISABLED",
    ),
    3: (
        "E_STORE_NOT_FOUND",
        "E_SCHEMA_UNSUPPORTED",
        "E_PERMISSION",
        "E_STATE_CORRUPT",
        "E_CLIENT_UNSUPPORTED",
        "E_DEPENDENCY_MISSING",
        "E_CLIENT_TIMEOUT",
        "E_PLUGIN_INCOMPATIBLE",
        "E_PLUGIN_FAILED",
        "E_ATTACHMENT_UNAVAILABLE",
        "E_ATTACHMENT_UNREADABLE",
        "E_IO",
    ),
    4: (
        "E_TIME_OUT_OF_RANGE",
        "E_SCAN_TOO_LARGE",
        "E_INCLUDE_MAILBOX_DISABLED",
        "E_ATTACHMENT_BLOCKED",
        "E_ATTACHMENT_TOO_LARGE",
    ),
    5: ("E_LOCKED", "E_CLIENT_BUSY"),
    6: ("E_CLIENT_NOT_RUNNING",),
}

CODE_EXIT: Final[dict[str, int]] = {
    code: exit_code for exit_code, codes in _EXIT_ERRORS.items() for code in codes
}


def exit_code_for(code: str) -> int:
    """Return the documented exit code for an ``E_*`` code.

    Unknown codes are internal errors (exit 1).
    """
    return CODE_EXIT.get(code, 1)


def is_valid_plugin_code(value: Any) -> bool:
    """Return True when ``value`` is a valid plugin-owned error code."""
    return isinstance(value, str) and _PLUGIN_CODE_RE.fullmatch(value) is not None


def sanitize_plugin_code(value: Any) -> str | None:
    """Return ``value`` when it is a valid plugin-owned code, else ``None``."""
    return value if is_valid_plugin_code(value) else None


def _single_line(value: Any) -> str:
    """Sanitized text on a single line without surrounding whitespace."""
    text = sanitize_text(str(value))
    return text.replace("\n", " ").replace("\t", " ").strip()


def format_error_line(
    source: str,
    code: str,
    message: str,
    plugin_code: str | None = None,
) -> str:
    """Render one error line in the flat error grammar.

    ``source`` is ``"core"`` for core failures or the driver identifier for
    plugin failures; ``code`` is the generic core code that fixes the exit
    code. A valid plugin-owned ``plugin_code`` is appended as
    ``<code>|<plugin_code>`` on plugin lines and an invalid one is omitted.
    ``message`` loses terminal escapes and invisible characters and is kept on
    a single line.
    """
    source_text = _single_line(source) or "core"
    code_text = _single_line(code) or "E_INTERNAL"
    message_text = _single_line(message)
    plugin = None if source_text == "core" else sanitize_plugin_code(plugin_code)
    if plugin is None:
        return f"{source_text} [{code_text}]: {message_text}"
    return f"{source_text} [{code_text}|{plugin}]: {message_text}"


def build_error_payload(
    command: str,
    code: str,
    errors: Sequence[str],
    hint: str | None = None,
) -> dict:
    """Build the flat JSON envelope of a failure with one or more errors.

    ``code`` is the generic core code that fixes the exit code; an unknown code
    becomes ``E_INTERNAL``. ``errors`` holds the already formatted failure
    lines: it must not be empty, duplicates are removed keeping the first
    occurrence and every line is kept on a single line. ``hint`` is the single
    optional suggestion; it loses terminal escapes and invisible characters
    and an empty or missing hint becomes ``None``.
    """
    lines: list[str] = []
    seen: set[str] = set()
    for raw in errors:
        line = _single_line(raw)
        if not line or line in seen:
            continue
        seen.add(line)
        lines.append(line)
    if not lines:
        raise ValueError("at least one error line is required")
    resolved = _single_line(code)
    if resolved not in CODE_EXIT:
        resolved = "E_INTERNAL"
    hint_text = None if hint is None else sanitize_text(str(hint))
    if hint_text is not None and not hint_text.strip():
        hint_text = None
    return {
        "ok": False,
        "command": _single_line(command) or "-",
        "code": resolved,
        "errors": lines,
        "hint": hint_text,
    }


class MailqueryError(Exception):
    """A documented, user-facing mailquery failure.

    ``code`` is the stable machine-readable identifier, ``message`` the short
    explanation and ``hint`` an actionable suggestion shown to the harness.
    ``log_message`` is the same text without the data that must not reach the log
    (paths, folders, accounts, terms, uids...); the log writes it when present
    and ``message`` otherwise.
    """

    def __init__(
        self,
        code: str,
        message: str,
        hint: str = "",
        log_message: str | None = None,
    ) -> None:
        self.code = code if code in CODE_EXIT else "E_INTERNAL"
        self.message = message
        self.hint = hint
        self.log_message = log_message
        super().__init__(message)

    @property
    def exit_code(self) -> int:
        return CODE_EXIT[self.code]

    def __str__(self) -> str:  # pragma: no cover - trivial formatting
        if self.hint:
            return f"{self.code}: {self.message} (hint: {self.hint})"
        return f"{self.code}: {self.message}"

    def to_payload(self, command: str) -> dict:
        """Render this error as the flat JSON error envelope.

        The single failure line follows the core error grammar; ``message`` and
        a non-empty ``hint`` lose terminal escapes and invisible characters. An
        empty ``hint`` becomes ``null``.
        """
        line = format_error_line("core", self.code, self.message)
        return build_error_payload(command, self.code, [line], self.hint)


def usage_error(message: str, hint: str = "", log_message: str | None = None) -> MailqueryError:
    return MailqueryError("E_USAGE", message, hint, log_message)


def config_error(message: str, hint: str = "", log_message: str | None = None) -> MailqueryError:
    return MailqueryError("E_CONFIG_INVALID", message, hint, log_message)


def bad_time(value: str) -> MailqueryError:
    return MailqueryError(
        "E_BAD_TIME",
        f"invalid time value: {value!r}",
        "use ISO 8601 (2026-11-01) or a relative value: 30min, 24h, 7d, 2w, "
        "1mo, 6mo, 1y, today, yesterday, now",
    )


def bad_filter(message: str, hint: str = "") -> MailqueryError:
    return MailqueryError("E_BAD_FILTER", message, hint)


def error_detail(exc: Exception) -> str:
    """One-line ``doctor`` detail for an exception: ``CODE: message`` or ``Type: text``."""
    if isinstance(exc, MailqueryError):
        return f"{exc.code}: {exc.message}"
    text = str(exc).strip()
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__
