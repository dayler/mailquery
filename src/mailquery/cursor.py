"""Stateless pagination cursors for ``search``.

A cursor carries the position of the last delivered row so the next call can
continue after it without comparing native identifiers across calls. The token
holds the second of the last row, the uids delivered in that second, a
fingerprint of the filters and the truncated lower time bound.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping, Protocol, Sequence

from mailquery import uid as uid_module
from mailquery.errors import MailqueryError
from mailquery.search_filters import _filter_terms, _not_subject_groups

#: Uids a cursor remembers from the last delivered second.
MAX_SEEN = 5
#: Prefix of the encoded token.
CURSOR_PREFIX = "mqc1_"
#: Version of the token schema.
CURSOR_VERSION = 1

#: Hint of a flat ``search`` page truncated by ``--limit``.
SEARCH_LIMIT_HINT = (
    "pass --cursor with next_cursor to continue, or narrow the filters / raise --limit"
)
#: Hint of a flat ``search`` page truncated by ``--max-bytes``.
SEARCH_BYTES_HINT = (
    "pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes"
)

_HEX_DIGEST = re.compile(r"^[0-9a-f]{12}$")
_BASE64_URL = re.compile(r"^[A-Za-z0-9_-]+$")
_TOKEN_KEYS = frozenset({"v", "d", "seen", "q", "s"})


class FilterFields(Protocol):
    """Attributes of the validated filters a cursor depends on."""

    subject: tuple[str, ...]
    not_subject: tuple[str, ...]
    from_: tuple[str, ...]
    not_from: tuple[str, ...]
    to: tuple[str, ...]
    cc: tuple[str, ...]
    text: tuple[str, ...]
    text_any: tuple[str, ...]
    unread: bool
    flagged: bool
    has_attachments: bool
    include_mailboxes: tuple[str, ...]
    since: float | None
    until: float | None
    since_raw: str | None
    until_raw: str | None


@dataclass(frozen=True)
class SearchCursor:
    """Decoded position of a previous ``search`` page."""

    version: int
    date_received: int | None
    seen: tuple[str, ...]
    query_hash: str
    since: int | None


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _invalid(message: str) -> MailqueryError:
    return MailqueryError(
        "E_USAGE",
        message,
        "pass the next_cursor value returned by a previous search",
    )


def row_uid(row: Mapping[str, Any]) -> str:
    """Emitted uid of an internal row: ``"<driver>:<native_id>"``."""
    return uid_module.format_uid(str(row["_mq_driver"]), str(row["uid"]))


def row_second(row: Mapping[str, Any]) -> int | None:
    """Integer second of a row's ``date_received``, or ``None``."""
    value = row.get("date_received")
    return int(value) if value is not None else None


def _mailbox_refs(values: Sequence[str]) -> list[str]:
    return [
        part.strip()
        for raw in values or ()
        for part in str(raw).split(",")
        if part.strip()
    ]


def compute_query_hash(
    *,
    subject: Sequence[str],
    not_subject: Sequence[str],
    from_: Sequence[str],
    not_from: Sequence[str],
    to: Sequence[str],
    cc: Sequence[str],
    text: Sequence[str],
    text_any: Sequence[str],
    unread: bool,
    flagged: bool,
    has_attachments: bool,
    include_mailboxes: Sequence[str],
    since_raw: str | None,
    until_raw: str | None,
) -> str:
    """Twelve hex characters of the SHA-256 of the normalized selection filters.

    Presentation, page size and execution options are not part of the
    fingerprint, so two calls that select the same rows share it.
    """
    payload = {
        "subject": list(_filter_terms(subject, split=True)),
        "not_subject": [list(group) for group in _not_subject_groups(not_subject)],
        "from": list(from_),
        "not_from": list(not_from),
        "to": list(to),
        "cc": list(cc),
        "text": list(_filter_terms(text)),
        "text_any": list(_filter_terms(text_any)),
        "unread": bool(unread),
        "flagged": bool(flagged),
        "has_attachments": bool(has_attachments),
        "include_mailboxes": _mailbox_refs(include_mailboxes),
        "since": since_raw.strip() if since_raw else None,
        "until": until_raw.strip() if until_raw else None,
    }
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def filters_query_hash(filters: FilterFields) -> str:
    """Fingerprint of the filters that select the rows of a page."""
    return compute_query_hash(
        subject=filters.subject,
        not_subject=filters.not_subject,
        from_=filters.from_,
        not_from=filters.not_from,
        to=filters.to,
        cc=filters.cc,
        text=filters.text,
        text_any=filters.text_any,
        unread=filters.unread,
        flagged=filters.flagged,
        has_attachments=filters.has_attachments,
        include_mailboxes=filters.include_mailboxes,
        since_raw=filters.since_raw,
        until_raw=filters.until_raw,
    )


def page_bounds(
    filters: FilterFields, cursor: SearchCursor | None
) -> tuple[int | None, float | None]:
    """Lower and upper received bounds of the page a cursor continues."""
    if cursor is None:
        since = int(filters.since) if filters.since is not None else None
        return since, filters.until
    if cursor.date_received is None:
        return cursor.since, filters.until
    next_until = float(cursor.date_received + 1)
    if filters.until is None:
        return cursor.since, next_until
    return cursor.since, min(filters.until, next_until)


def cursor_since(filters: FilterFields, cursor: SearchCursor | None) -> int | None:
    """``s`` of an emitted cursor: the previous anchor or the page-one bound."""
    if cursor is not None:
        return cursor.since
    return int(filters.since) if filters.since is not None else None


def encode_cursor(
    *,
    date_received: int | None,
    seen: Sequence[str],
    query_hash: str,
    since: int | None,
    raw: bool = False,
) -> str:
    """Token of a position, encoded as ``mqc1_<base64url>`` unless ``raw``."""
    body = json.dumps(
        {
            "v": CURSOR_VERSION,
            "d": date_received,
            "seen": list(seen),
            "q": query_hash,
            "s": since,
        },
        separators=(",", ":"),
        ensure_ascii=False,
    )
    if raw:
        return body
    encoded = base64.urlsafe_b64encode(body.encode("utf-8")).decode("ascii")
    return CURSOR_PREFIX + encoded.rstrip("=")


def _decode_body(token: str, *, raw: bool) -> str:
    if raw:
        return token
    if not token.startswith(CURSOR_PREFIX):
        raise _invalid("invalid cursor token: expected the mqc1_ prefix")
    encoded = token[len(CURSOR_PREFIX):]
    if not encoded or not _BASE64_URL.fullmatch(encoded):
        raise _invalid("invalid cursor token: expected base64url without padding")
    padded = encoded + "=" * (-len(encoded) % 4)
    try:
        return base64.urlsafe_b64decode(padded).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError) as exc:
        raise _invalid("invalid cursor token: corrupt base64url payload") from exc


def _parse_body(body: str) -> SearchCursor:
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise _invalid("invalid cursor token: malformed JSON") from exc
    if not isinstance(data, dict) or set(data) != _TOKEN_KEYS:
        raise _invalid("invalid cursor token: unexpected fields")
    version = data["v"]
    if not _is_int(version) or version != CURSOR_VERSION:
        raise _invalid("invalid cursor token: unsupported version")
    date_received = data["d"]
    if date_received is not None and not _is_int(date_received):
        raise _invalid("invalid cursor token: d must be an integer or null")
    seen = data["seen"]
    if (
        not isinstance(seen, list)
        or not 1 <= len(seen) <= MAX_SEEN
        or not all(isinstance(entry, str) and entry for entry in seen)
    ):
        raise _invalid("invalid cursor token: seen must hold 1 to 5 uids")
    query_hash = data["q"]
    if not isinstance(query_hash, str) or not _HEX_DIGEST.fullmatch(query_hash):
        raise _invalid("invalid cursor token: q must be 12 lowercase hex characters")
    since = data["s"]
    if since is not None and not _is_int(since):
        raise _invalid("invalid cursor token: s must be an integer or null")
    return SearchCursor(
        version=version,
        date_received=date_received,
        seen=tuple(seen),
        query_hash=query_hash,
        since=since,
    )


def decode_cursor(token: str, *, raw: bool) -> SearchCursor:
    """Validated cursor of ``token``; ``raw`` accepts the compact JSON form."""
    if not isinstance(token, str) or not token:
        raise _invalid("invalid cursor token: expected a non-empty string")
    return _parse_body(_decode_body(token, raw=raw))


def validate_cursor_cli_args(
    cursor_token: str | None,
    raw_cursor: bool,
    *,
    only_count: bool,
    group_by: Sequence[str],
) -> SearchCursor | None:
    """Reject cursor options combined with ``--count``/``--group-by``.

    Returns the decoded cursor when a token was passed.
    """
    if cursor_token is not None or raw_cursor:
        if only_count:
            raise MailqueryError(
                "E_USAGE",
                "--cursor and --raw-cursor cannot be combined with --count",
                "drop --cursor/--raw-cursor or drop --count",
            )
        if group_by:
            raise MailqueryError(
                "E_USAGE",
                "--cursor and --raw-cursor cannot be combined with --group-by",
                "drop --cursor/--raw-cursor or drop --group-by",
            )
    if cursor_token is None:
        return None
    return decode_cursor(cursor_token, raw=raw_cursor)


def validate_cursor_since_max_age(
    cursor: SearchCursor | None,
    max_age_seconds: int | None,
    now: float,
    max_age_text: str,
) -> None:
    """Reject a cursor anchor older than ``max_age`` (``E_TIME_OUT_OF_RANGE``)."""
    if cursor is None or cursor.since is None or max_age_seconds is None:
        return
    if cursor.since < now - max_age_seconds:
        raise MailqueryError(
            "E_TIME_OUT_OF_RANGE",
            f"the cursor was created outside the allowed "
            f'[commands.search].max_age = "{max_age_text}"',
            "rerun the search without --cursor or raise "
            "[commands.search].max_age in ~/.mailquery/config.toml",
        )


def validate_time_window_max_age(
    bounds: Sequence[tuple[str, str | None, float | None]],
    cursor: SearchCursor | None,
    max_age_seconds: int | None,
    now: float,
    max_age_text: str,
) -> None:
    """Reject a resolved window bound or cursor anchor older than ``max_age``."""
    if max_age_seconds is None:
        return
    cutoff = now - max_age_seconds
    for option, value, resolved in bounds:
        if resolved is not None and resolved < cutoff:
            raise MailqueryError(
                "E_TIME_OUT_OF_RANGE",
                f'{option} {value!r} is older than the allowed '
                f'[commands.search].max_age = "{max_age_text}"',
                f"request a window inside the last {max_age_text} (for example: "
                f"--since 3mo) or raise [commands.search].max_age in "
                "~/.mailquery/config.toml",
            )
    validate_cursor_since_max_age(cursor, max_age_seconds, now, max_age_text)


def next_cursor_state(
    previous: SearchCursor | None,
    delivered_uids: Sequence[str],
    date_received: int | None,
) -> tuple[int | None, tuple[str, ...]]:
    """Anchor and ``seen`` uids of a page that ends in ``date_received``.

    The uids delivered in the same second accumulate over consecutive pages,
    keeping the last :data:`MAX_SEEN`; a new second restarts the list.
    """
    uids = tuple(delivered_uids)
    if previous is not None and previous.date_received == date_received:
        return date_received, (previous.seen + uids)[-MAX_SEEN:]
    return date_received, uids[-MAX_SEEN:]


def page_cursor(
    page: Sequence[Mapping[str, Any]],
    length: int,
    previous: SearchCursor | None,
    query_hash: str,
    since: int | None,
    *,
    raw: bool,
) -> str:
    """Token that continues after the first ``length`` rows of ``page``."""
    delivered = page[:length]
    anchor = row_second(delivered[-1])
    uids = [row_uid(row) for row in delivered if row_second(row) == anchor]
    date_received, seen = next_cursor_state(previous, uids, anchor)
    return encode_cursor(
        date_received=date_received,
        seen=seen,
        query_hash=query_hash,
        since=since,
        raw=raw,
    )


def apply_cursor_slice(rows: Sequence[Mapping[str, Any]], cursor: SearchCursor) -> list:
    """Rows of ``rows`` that come after the position of ``cursor``.

    ``rows`` are in ``search`` order (newest first). Rows newer than the anchor
    are dropped; the rows of the anchor second that survive are those after the
    last uid of ``cursor.seen``. An empty anchor second continues with the older
    rows. A non-empty anchor second without any remembered uid raises
    ``E_USAGE`` because the boundary changed.
    """
    same_second: list = []
    older: list = []
    for row in rows:
        second = row_second(row)
        if cursor.date_received is None:
            if second is None:
                same_second.append(row)
        elif second is not None and second == cursor.date_received:
            same_second.append(row)
        elif second is None or second < cursor.date_received:
            older.append(row)
    if not same_second:
        return older
    seen = set(cursor.seen)
    matches = [
        index for index, row in enumerate(same_second) if row_uid(row) in seen
    ]
    if not matches:
        raise MailqueryError(
            "E_USAGE",
            "the pagination boundary changed since the cursor was issued",
            "rerun the search without --cursor",
        )
    return same_second[matches[-1] + 1:] + older
