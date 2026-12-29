"""Attachment error wording that keeps the driver's timeout hint and detail.

The engine calls these helpers without importing ``mailquery.plugins``: the
driver exception is read by duck typing.
"""

from __future__ import annotations

from typing import Any

from mailquery.attachments.sanitize import display_name
from mailquery.errors import MailqueryError
from mailquery.output import sanitize_text

TIMEOUT_HINT = (
    "raise [commands.attachments].timeout_seconds in ~/.mailquery/config.toml if the "
    'driver is slow; run "mailquery doctor" and do not retry in a loop'
)
_TIMEOUT_LOG = "attachment did not respond within the timeout"
_HINT_MAX_BYTES = 300
_DETAIL_MAX_BYTES = 200


def timeout_error(
    uid: str,
    index: int | None,
    name: str,
    *,
    hint: str = "",
    detail: str = "",
) -> MailqueryError:
    """``E_CLIENT_TIMEOUT`` of an attachment, with optional driver text."""
    if index is None:
        message = f"attachments of message {uid} did not respond within the timeout"
    else:
        message = (
            f"attachment {index} ('{display_name(name)}') of message {uid} "
            "did not respond within the timeout"
        )
    if detail:
        message = f"{message}: {detail}"
    return MailqueryError(
        "E_CLIENT_TIMEOUT", message, hint or TIMEOUT_HINT, _TIMEOUT_LOG
    )


def reason_timeout_error(
    uid: str, index: int | None, name: str, exc: Exception
) -> MailqueryError | None:
    """Keep the driver's timeout hint and detail, or ``None`` when it brings none."""
    hint = _field(getattr(exc, "hint", ""), _HINT_MAX_BYTES)
    detail = _field(getattr(exc, "detail", ""), _DETAIL_MAX_BYTES)
    if not hint and not detail:
        return None
    return timeout_error(uid, index, name, hint=hint, detail=detail)


def _field(value: Any, max_bytes: int) -> str:
    """Sanitize one driver error field and bound it to ``max_bytes`` UTF-8 bytes."""
    if not isinstance(value, str) or not value:
        return ""
    try:
        cleaned = sanitize_text(value)
    except Exception:  # noqa: BLE001 - a broken plugin string must not crash the core
        return ""
    cleaned = cleaned.replace("\n", " ").replace("\t", " ").strip()
    encoded = cleaned.encode("utf-8", "replace")
    if len(encoded) <= max_bytes:
        return cleaned
    return encoded[:max_bytes].decode("utf-8", "ignore")
