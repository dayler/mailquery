"""Search, new-mail, show and mailboxes queries.

Applies the configured scope (declared accounts only,
INBOX always included), deduplicates by ``global_message_id`` with INBOX
priority, bounds content scans (``--text``) and assembles the JSON message
objects. This module renders no JSON: it returns plain dictionaries that the
CLI wraps with ``ok``/``command``/``generated_at``.

Everything backend-specific goes through :class:`mailquery.backends.base.MailBackend`:
this module holds no SQL and no COM, never opens a database, a
``.emlx`` file or a mail client on its own, and never writes anything.
"""

from __future__ import annotations

import re
import time
import unicodedata
import dataclasses
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from functools import cmp_to_key
from typing import TYPE_CHECKING, Any, Callable, Collection, Iterable, Mapping, NamedTuple, Sequence

from mailquery import config as config_module
from mailquery import output
from mailquery import uid as uid_module
from mailquery.attachments import classify_name
from mailquery.attachments.cache import cached_path as attachment_cached_path
from mailquery.backends.base import ExcludedStoreError, MessageNotFound
from mailquery.errors import MailqueryError
from mailquery.plugins import wrap_driver
from mailquery.plugins.api import call_optional_operation
from mailquery.state import Cursor, EmittedUid

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery.backends.base import AccountRow, BodyRow, MailBackend, MailboxRow
    from mailquery.config import Config
    from mailquery.state import StateStore

#: Built-in drivers: their ``show`` attachment fallback predates the
#: ``attachments`` metadata operation; the API 1 ``attachments`` call is
#: preferred for every driver once it is implemented.
_INTERNAL_DRIVERS = frozenset({"apple_mail", "outlook"})


# Limits fixed by the product contract.
SEARCH_MAX_LIMIT = 200
NEW_MAX_LIMIT = 500
MAX_SCAN_HARD_LIMIT = 50_000

#: Keys ``search --group-by`` accepts, in the order its help lists them.
GROUP_KEYS = ("from", "domain", "mailbox", "account", "day", "week", "month", "thread")
#: Grouping keys of one run, at most.
GROUP_MAX_KEYS = 2
#: Groups one response delivers, at most.
GROUP_MAX_GROUPS = 50
#: Messages per group without ``--limit``.
GROUP_DEFAULT_LIMIT = 5
#: Messages per group with ``--limit``, at most.
GROUP_MAX_LIMIT = 50

#: Canonical key order of every ``search``/``new`` row of ``messages[]``.
SEARCH_ROW_FIELDS = (
    "uid",
    "message_id",
    "conversation_id",
    "duplicate_count",
    "subject",
    "from",
    "to",
    "cc",
    "date_sent",
    "date_received",
    "mailbox",
    "is_read",
    "is_flagged",
    "has_attachments",
    "size_bytes",
    "snippet",
    "body",
)

#: Keys of every ``search``/``new`` row when no ``--fields`` is given.
DEFAULT_ROW_FIELDS = (
    "uid",
    "subject",
    "from",
    "date_received",
    "is_read",
    "has_attachments",
)

#: Canonical key order of the ``show`` ``message`` object.
SHOW_FIELDS = (
    "uid",
    "message_id",
    "conversation_id",
    "subject",
    "from",
    "to",
    "cc",
    "date_sent",
    "date_received",
    "mailbox",
    "is_read",
    "is_flagged",
    "has_attachments",
    "size_bytes",
    "headers",
    "body_text",
    "body_truncated",
    "quoted_chars",
    "attachments",
    "partial",
    "readable",
    "source",
)

#: Canonical key order of every folder of ``mailboxes``.
MAILBOX_FIELDS = ("name", "path", "url", "total", "unread", "included")

#: Row fields that require reading the body of the message.
_SEARCH_BODY_FIELDS = frozenset({"snippet", "body"})

#: ``show`` fields that require reading the body, with and without delivering it.
_SHOW_BODY_READ_FIELDS = frozenset(
    {
        "body_text",
        "body_truncated",
        "quoted_chars",
        "attachments",
        "partial",
        "readable",
        "source",
    }
)
_SHOW_BODY_DELIVERED_FIELDS = _SHOW_BODY_READ_FIELDS - {"attachments"}

#: Fields whose delivery counts the body in the content signals and warnings.
_BODY_DELIVERED_FIELDS = _SEARCH_BODY_FIELDS | _SHOW_BODY_DELIVERED_FIELDS


# Stable warning strings ("warnings[]").
NO_ACCOUNTS_WARNING = (
    "W_NO_ACCOUNTS: no accounts are declared in config.toml; nothing is observed"
)
LABELS_UNAVAILABLE_WARNING = (
    "W_ACCOUNT_LABELS_UNAVAILABLE: account labels are unavailable; UUIDs are shown instead"
)
_ATTACHMENTS_UNAVAILABLE_WARNING = (
    "W_ATTACHMENTS_UNAVAILABLE: attachment names come from the envelope index; "
    "the message body could not be read"
)
FIRST_RUN_WARNING_TEMPLATE = (
    "W_FIRST_RUN: first run: emitted the messages received in the last "
    "{lookback} before the newest message"
)


# --------------------------------------------------------------------------- #
# Field selection
# --------------------------------------------------------------------------- #


def search_row_fields(requested: Sequence[str] | None) -> tuple[str, ...]:
    """Delivered row fields of ``search``/``new`` in their canonical order.

    Without a selection the default row is delivered; otherwise the default row
    is extended with the requested fields, and ``all`` delivers the full row.
    """
    names = tuple(requested or ())
    if "all" in names:
        return SEARCH_ROW_FIELDS
    wanted = set(DEFAULT_ROW_FIELDS) | set(names)
    return tuple(name for name in SEARCH_ROW_FIELDS if name in wanted)


#: Characters of ``body_text`` one ``show`` response may carry in total.
SHOW_BODY_TOTAL_CHARS = 60_000

#: Fields of a ``show`` message delivered without ``--fields``.
SHOW_DEFAULT_FIELDS = (
    "uid",
    "subject",
    "from",
    "date_received",
    "body_text",
    "body_truncated",
    "quoted_chars",
    "attachments",
)


def show_message_fields(requested: Sequence[str] | None) -> tuple[str, ...]:
    """Delivered message fields of ``show`` in their canonical order.

    Without a selection the default row is delivered; with ``all``, the whole
    message. Otherwise ``uid`` plus the requested fields, and ``body_truncated``
    and ``quoted_chars`` always come with ``body_text``.
    """
    names = tuple(requested or ())
    if "all" in names:
        return SHOW_FIELDS
    if requested is None:
        return SHOW_DEFAULT_FIELDS
    wanted = {"uid"} | set(names)
    if "body_text" in wanted:
        wanted.add("body_truncated")
        wanted.add("quoted_chars")
    return tuple(name for name in SHOW_FIELDS if name in wanted)


# Relative-time parsing.
_RELATIVE_UNITS = {
    "min": 60,
    "h": 60 * 60,
    "d": 24 * 60 * 60,
    "w": 7 * 24 * 60 * 60,
    "mo": 30 * 24 * 60 * 60,
    "y": 365 * 24 * 60 * 60,
}
_RELATIVE_PATTERN = re.compile(r"^(\d+)(min|h|d|w|mo|y)$")
_WILDCARD_SPLIT = re.compile(r"([*?])")


@dataclass(frozen=True)
class Filters:
    """Validated CLI filters for ``search``."""

    subject: tuple[str, ...] = ()
    text: tuple[str, ...] = ()
    from_: tuple[str, ...] = ()
    to: tuple[str, ...] = ()
    cc: tuple[str, ...] = ()
    not_from: tuple[str, ...] = ()
    not_subject: tuple[str, ...] = ()
    since: float | None = None
    until: float | None = None
    unread: bool = False
    flagged: bool = False
    has_attachments: bool = False
    include_mailboxes: tuple[str, ...] = ()
    limit: int | None = None


@dataclass(frozen=True)
class ScanStats:
    mode: str
    candidates: int
    messages_read: int
    duration_ms: int


@dataclass
class _DriverRun:
    """One driver participating in a command: its backend and its resolved scope.

    ``allowed_ids`` and ``mailbox_map`` start with the declared accounts' folders
    and grow with the ``--include-mailbox`` folders that belong to this driver;
    ``label_map`` is filled after the candidate rows of the driver are
    known (dedupe/display only need it for those rows).
    """

    driver: str
    backend: "MailBackend"
    accounts: "dict[str, AccountRow]"
    mailbox_map: "dict[Any, MailboxRow]"
    allowed_ids: frozenset[Any]
    label_map: "dict[Any, set[Any]]" = field(default_factory=dict)



# --------------------------------------------------------------------------- #
# Time values and wildcards (pure helpers, exported)
# --------------------------------------------------------------------------- #


def parse_relative_time(value: str, now: datetime | None = None) -> float:
    """Parse an ISO date or relative value into Unix seconds (E_BAD_TIME).

    Accepted inputs are ISO 8601 values (``2026-11-01``,
    ``2026-11-01T22:54:03-04:00``), the keywords ``now``/``today``/
    ``yesterday`` and the relative offsets ``30min``, ``24h``, ``7d``, ``1w``,
    ``2w``, ``1mo``, ``2mo``, ``6mo`` and ``1y``. Dates without a time are
    interpreted as local midnight; relative values are computed against
    ``now`` (local time by default). Invalid values raise ``E_BAD_TIME``.
    """
    reference = now if now is not None else datetime.now()
    text = "" if value is None else str(value).strip()
    if not text:
        raise _bad_time(value)

    lowered = text.lower()
    if lowered == "now":
        return float(reference.timestamp())
    if lowered == "today":
        return float(_local_midnight(reference).timestamp())
    if lowered == "yesterday":
        return float((_local_midnight(reference) - timedelta(days=1)).timestamp())

    relative = _RELATIVE_PATTERN.match(lowered)
    if relative is not None:
        amount = int(relative.group(1))
        unit = relative.group(2)
        return float(reference.timestamp() - amount * _RELATIVE_UNITS[unit])

    parsed = _parse_iso_datetime(text)
    if parsed is None:
        raise _bad_time(value)
    return float(parsed.timestamp())


def wildcard_to_regex(pattern: str) -> str:
    """Translate ``*``/``?`` wildcards into a case-insensitive regex string.

    Everything that is not a wildcard is escaped with :func:`re.escape`, so the
    result can be fed to :func:`re.search` (with ``re.IGNORECASE``) without any
    further quoting. Without wildcards the result is a plain escaped substring.
    """
    pieces: list[str] = []
    for chunk in _WILDCARD_SPLIT.split("" if pattern is None else str(pattern)):
        if chunk == "*":
            pieces.append(".*")
        elif chunk == "?":
            pieces.append(".")
        elif chunk:
            pieces.append(re.escape(chunk))
    return "".join(pieces)


def matches(pattern: str, text: str) -> bool:
    """Case-insensitive wildcard/substring match against untrusted text.

    ``*`` matches any sequence and ``?`` any single character; a pattern
    without wildcards is a plain substring. Both sides lose terminal escapes and
    invisible characters before matching and are Unicode-normalized (NFKD,
    combining marks removed, casefolded), so accented and unaccented spellings
    of the same word match each other and an invisible character no longer
    hides a match.
    """
    if pattern is None:
        return True
    raw_pattern = output.sanitize_text(str(pattern))
    if not raw_pattern:
        return True
    expression = wildcard_to_regex(_fold(raw_pattern))
    haystack = output.sanitize_text("" if text is None else str(text))
    return re.search(expression, _fold(haystack), re.IGNORECASE) is not None


# --------------------------------------------------------------------------- #
# Driver pool (multi-driver engine)
# --------------------------------------------------------------------------- #


def _native_driver(backend: "MailBackend | None", native: str | None) -> str:
    """Native driver name of the command (injected backend or the platform)."""
    if native:
        return str(native)
    driver = _driver(backend) if backend is not None else ""
    return driver or str(uid_module.platform_native_driver())


def _driver_pool(
    backend: "MailBackend | None",
    drivers: "Mapping[str, MailBackend] | None",
    native: str | None,
) -> tuple[str, "dict[str, MailBackend]"]:
    """Native driver name and every backend the caller opened for this command.

    ``backend`` is the platform driver (``None`` when the config does not declare
    it); ``drivers`` maps the other declared drivers. The order is the caller's:
    native first, then the mapping order. Every backend is wrapped with the
    driver-call wrapper, so all metadata operations are mapped and bounded by the
    metadata deadline (the wrapper is idempotent: wrapping twice is a no-op).
    """
    native_name = _native_driver(backend, native)
    pool: dict[str, Any] = {}
    if backend is not None:
        key = _driver(backend) or native_name
        pool[key] = wrap_driver(
            backend, driver=key, internal=key in _INTERNAL_DRIVERS
        )
    for name, driver_backend in (drivers or {}).items():
        key = str(name)
        if key not in pool:
            pool[key] = wrap_driver(
                driver_backend, driver=key, internal=key in _INTERNAL_DRIVERS
            )
    return native_name, pool


def _scopes_by_driver(resolved: Sequence[Any]) -> "dict[str, list[Any]]":
    """Resolved scopes grouped by driver, in ``[scope]`` block order."""
    groups: dict[str, list[Any]] = {}
    for scope in resolved:
        groups.setdefault(str(getattr(scope, "driver", "") or ""), []).append(scope)
    return groups


def _driver_runs(
    groups: "Mapping[str, Sequence[Any]]", pool: "Mapping[str, MailBackend]"
) -> "dict[str, _DriverRun]":
    """Backend, accounts and folders of every driver that declares an account."""
    runs: dict[str, _DriverRun] = {}
    for driver, scopes in groups.items():
        backend = pool.get(driver)
        if backend is None:
            raise uid_module.driver_unknown(driver)
        runs[driver] = _DriverRun(
            driver=driver,
            backend=backend,
            accounts=_accounts_by_uuid(backend),
            mailbox_map=_mailbox_map(backend, scopes),
            allowed_ids=frozenset(
                mailbox["id"]
                for scope in scopes
                for mailbox in getattr(scope, "mailboxes", ()) or ()
            ),
        )
    return runs


def _apply_include_mailboxes(
    runs: "Mapping[str, _DriverRun]",
    includes: "Sequence[tuple[str, MailboxRow]]",
) -> None:
    """Add the ``--include-mailbox`` folders to the run of their own driver."""
    for driver, mailbox in includes:
        run = runs.get(driver)
        if run is None:  # pragma: no cover - includes resolve inside declared scopes
            continue
        run.allowed_ids = frozenset((*run.allowed_ids, mailbox["id"]))
        run.mailbox_map.setdefault(mailbox["id"], mailbox)


def _include_rows(
    includes: "Sequence[tuple[str, MailboxRow]]",
) -> "tuple[MailboxRow, ...]":
    """The included mailboxes as rows (the shape ``_require_bounded_scan`` wants)."""
    return tuple(mailbox for _driver, mailbox in includes)


def _run_backends(runs: "Mapping[str, _DriverRun]") -> "dict[str, MailBackend]":
    return {driver: run.backend for driver, run in runs.items()}


def _page_recipients(
    page: Sequence[dict], runs: "Mapping[str, _DriverRun]"
) -> "dict[str, dict[Any, Any]]":
    """To/Cc of the page rows, fetched once per driver."""
    grouped: dict[str, list[dict]] = {}
    for row in page:
        grouped.setdefault(str(row["_mq_driver"]), []).append(row)
    return {
        driver: runs[driver].backend.recipients([row["uid"] for row in rows])
        for driver, rows in grouped.items()
    }


def _activation_warnings(
    backends: "Iterable[MailBackend]", excluded: Sequence[dict]
) -> list[str]:
    """Scope warnings of the run: excluded stores first, then labels (deduplicated)."""
    warnings = [_store_excluded_warning(entry) for entry in excluded]
    for backend in backends:
        warnings.extend(_labels_warnings(backend))
    return list(dict.fromkeys(warnings))


def _driver_output_order(
    config: "Config",
    native: str,
    groups: "Mapping[str, Sequence[Any]]",
    pool: "Mapping[str, MailBackend]",
) -> list[str]:
    """Drivers in the order their ``[scope]`` blocks first appear."""
    order: list[str] = []
    for entry in config.scopes:
        driver = str(entry.driver or native)
        if driver not in order and (driver in groups or driver in pool):
            order.append(driver)
    for driver in groups:
        if driver not in order:
            order.append(driver)
    if not config.scopes and native in pool and native not in order:
        order.insert(0, native)
    return order


def _merge_ordered(
    canonical: "Mapping[str, Sequence[dict]]",
    backends: "Mapping[str, MailBackend]",
    *,
    descending: bool,
) -> list[dict]:
    """Merge per-driver lists in the total order.

    Rows are tagged with their driver (``_mq_driver``, internal only) because the
    merged page is built with the backend and scope of each row's driver. The
    sort is stable: rows equal in ``(date_received, driver, native_order_key)``
    keep the per-driver backend order (deterministic; the uid is never compared).
    """
    merged: list[dict] = []
    for driver, rows in canonical.items():
        for row in rows:
            tagged = dict(row)
            tagged["_mq_driver"] = driver
            merged.append(tagged)

    def compare(left: dict, right: dict) -> int:
        return _compare_total_order(left, right, backends, descending=descending)

    merged.sort(key=cmp_to_key(compare))
    return merged


def _compare_total_order(
    left: dict,
    right: dict,
    backends: "Mapping[str, MailBackend]",
    *,
    descending: bool,
) -> int:
    """Compare two tagged rows in the total order of the command."""
    left_date, right_date = _date_key(left), _date_key(right)
    if left_date != right_date:
        return _direction(left_date > right_date, descending)
    left_driver, right_driver = str(left["_mq_driver"]), str(right["_mq_driver"])
    if left_driver != right_driver:
        return -1 if left_driver < right_driver else 1
    backend = backends[left_driver]
    left_key = _native_order_key(backend, left)
    right_key = _native_order_key(backend, right)
    if left_key == right_key:
        return 0
    return _direction(left_key > right_key, descending)


def _direction(is_greater: bool, descending: bool) -> int:
    """``-1`` when the left value sorts first according to the direction."""
    if descending:
        return -1 if is_greater else 1
    return 1 if is_greater else -1


# --------------------------------------------------------------------------- #
# Public commands
# --------------------------------------------------------------------------- #


def _notify_printed_messages(
    runs: "Mapping[str, _DriverRun]", rows: Sequence[dict]
) -> None:
    """Tell each driver which of its messages the response prints.

    One call per driver with printed rows, carrying the native ids of its rows
    without repeating and in the order of the response. A driver without the
    optional ``printed_messages`` hook receives nothing; its return value is
    ignored. A failure aborts the command before any output or state is written.
    """
    printed: dict[str, list[str]] = {}
    seen: dict[str, set[str]] = {}
    for row in rows:
        driver = str(row["_mq_driver"])
        native_id = str(row["uid"])
        if native_id in seen.setdefault(driver, set()):
            continue
        seen[driver].add(native_id)
        printed.setdefault(driver, []).append(native_id)
    for driver, native_ids in printed.items():
        run = runs.get(driver)
        if run is None:  # pragma: no cover - merged rows always belong to a run
            continue
        call_optional_operation(
            "printed_messages",
            run.backend,
            native_ids,
            driver=driver,
            internal=driver in _INTERNAL_DRIVERS,
        )


def run_search(
    backend: "MailBackend | None",
    config: "Config",
    filters: Filters,
    *,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
    url_mode: str = "neutralize",
    fields: Sequence[str] | None = None,
    group_by: Sequence[str] | None = None,
    count: bool = False,
    keep_quoted: bool = False,
    max_bytes: int | None = None,
    compact: bool = False,
    generated_at: str | None = None,
) -> dict:
    """Return the ``search`` payload.

    Without grouping or counting:
    ``{"count", "truncated", "hint", "messages", "scan", "warnings"}``. With
    ``group_by`` the messages are grouped by one or two of :data:`GROUP_KEYS`
    and ``groups`` replaces ``messages``: every group carries its keys in the
    requested order, its ``count`` and its newest messages (at most
    ``filters.limit``, five by default), and the response carries at most
    :data:`GROUP_MAX_GROUPS` groups. With ``count`` only
    ``{"count", "hint", "warnings", "scan"}`` is returned.

    The scope is the set of accounts declared in ``config.toml`` (INBOX always
    included) plus their ``mailbox_list`` folders and the ``--include-mailbox``
    folders of this run. Every declared driver is queried with the same filters;
    the per-driver results are deduplicated inside their driver,
    merged with the total order ``(date_received DESC, driver ASC,
    native_order_key DESC)`` and paginated after the merge. Grouping and
    counting happen after the filters and the deduplication. A row dropped by
    ``filters.not_from`` or ``filters.not_subject`` is never a candidate: its
    recipients and body are not read.

    ``fields`` extends the default row with the requested fields (``all``
    delivers the full row); the body is read only when the row delivers
    ``snippet`` or ``body`` or when ``--text`` filters on it. ``url_mode``
    renders the URLs of the content fields (``neutralize``, ``keep`` or
    ``strip``); the link and sender signals do not depend on it. A
    ``search`` without results of a read account carries the scope hint of
    :func:`_no_results_hint`; ``count`` returns only scope warnings.
    """
    started = time.perf_counter()
    delivered = search_row_fields(fields)
    group_keys = tuple(group_by or ())
    loads_body = bool(_SEARCH_BODY_FIELDS & set(delivered))
    native_name, pool = _driver_pool(backend, drivers, native)

    excluded: list[dict] = []
    resolved = _resolved_scope(config, backend, excluded, drivers=drivers, native=native_name)
    runs = _driver_runs(_scopes_by_driver(resolved), pool)

    text_terms = _filter_terms(filters.text)
    mode = "text" if text_terms else "metadata"
    opens_recipients = {
        driver: _recipients_open_items(run.backend) for driver, run in runs.items()
    }
    opens_any = any(opens_recipients.values())
    content_flags = _content_flags(filters, opens_any)
    warning_backends = (
        [run.backend for run in runs.values()] if runs else list(pool.values())
    )
    scope_warnings = _activation_warnings(warning_backends, excluded)

    includes = _include_entries(
        backend, resolved, filters.include_mailboxes, drivers=drivers, native=native_name
    )
    scope_size = _scope_size(resolved, includes)
    if not resolved and not includes:
        return _empty_search_result(
            mode,
            started,
            [NO_ACCOUNTS_WARNING, *scope_warnings],
            _no_results_hint(*scope_size),
        )
    _apply_include_mailboxes(runs, includes)
    if not any(run.allowed_ids for run in runs.values()):
        return _empty_search_result(
            mode, started, scope_warnings, _no_results_hint(*scope_size)
        )

    if content_flags:
        _require_bounded_scan(
            resolved, _include_rows(includes), filters, content_flags, opens_any
        )

    warnings: list[str] = list(scope_warnings)
    opened_before = {
        driver: _items_opened(run.backend) for driver, run in runs.items()
    }
    pending: list[tuple[_DriverRun, list[dict]]] = []
    candidates = 0
    for driver, run in runs.items():
        ids = sorted(run.allowed_ids)
        if not ids:
            pending.append((run, []))
            continue
        rows = run.backend.query(
            ids,
            since=filters.since,
            until=filters.until,
            unread=filters.unread,
            flagged=filters.flagged,
            has_attachments=filters.has_attachments,
            order="desc",
        )
        # On Windows --to/--cc open every candidate: they are applied after the
        # max_scan check and the candidates are counted before them.
        rows = _apply_pattern_filters(
            rows, filters, run.backend, recipients=not opens_recipients[driver]
        )
        candidates += len(rows)
        pending.append((run, rows))

    # The multi-driver bound is the sum of every driver's candidates: one
    # budget for the merged command.
    if content_flags:
        max_scan = _effective_max_scan(config)
        if candidates > max_scan:
            raise _scan_too_large(content_flags, candidates, max_scan, opens_any)

    canonical: dict[str, list[dict]] = {}
    scan_reads: dict[str, int] = {driver: 0 for driver in runs}
    for run, rows in pending:
        driver_backend = run.backend
        recipient_terms = (
            (_filter_terms(filters.to), _filter_terms(filters.cc))
            if opens_recipients[run.driver]
            else ((), ())
        )
        if text_terms:
            rows, scan_warnings, scan_reads[run.driver] = _scan_bodies(
                driver_backend, rows, text_terms, recipient_terms
            )
            # A body read only to filter --text is not delivered.
            if loads_body:
                warnings.extend(scan_warnings)
        elif any(recipient_terms):
            rows = _filter_recipients(rows, *recipient_terms, driver_backend)
        run.label_map = driver_backend.membership([row["uid"] for row in rows])
        duplicate_counts = driver_backend.duplicate_counts(run.allowed_ids)
        canonical[run.driver] = _dedupe(
            rows, run.mailbox_map, run.label_map, duplicate_counts, driver_backend
        )

    merged = _merge_ordered(canonical, _run_backends(runs), descending=True)
    if count:
        return {
            "count": len(merged),
            "hint": _no_results_hint(*scope_size) if not merged else None,
            "warnings": list(scope_warnings),
            "scan": _scan_dict(
                mode,
                candidates,
                _counted_reads(runs, opened_before, scan_reads, {}),
                started,
            ),
        }
    if group_keys:
        return _grouped_search(
            merged,
            runs,
            group_keys,
            fields=delivered,
            limit=filters.limit,
            loads_body=loads_body,
            cached_bodies=bool(text_terms),
            url_mode=url_mode,
            keep_quoted=keep_quoted,
            mode=mode,
            candidates=candidates,
            started=started,
            warnings=warnings,
            scope_size=scope_size,
            opened_before=opened_before,
            scan_reads=scan_reads,
            max_bytes=max_bytes,
            compact=compact,
            generated_at=generated_at,
        )
    limit = _search_limit(config, filters.limit)
    page = merged[:limit]
    truncated = len(merged) > limit

    recipients = (
        _page_recipients(page, runs)
        if "to" in delivered or "cc" in delivered
        else {}
    )
    messages, body_warnings, reads, row_warnings = _build_messages(
        page,
        runs,
        recipients,
        fields=delivered,
        loads_body=loads_body,
        cached_bodies=bool(text_terms),
        url_mode=url_mode,
        keep_quoted=keep_quoted,
    )
    messages_read = _counted_reads(runs, opened_before, scan_reads, reads)
    scan = _scan_dict(mode, candidates, messages_read, started)
    head_warnings = list(warnings)
    standard_warnings = list(head_warnings)
    if truncated:
        standard_warnings.append(_truncated_warning(len(merged) - limit))
    standard_warnings.extend(body_warnings)

    def _standard_payload() -> dict:
        return {
            "count": len(messages),
            "truncated": truncated,
            "hint": _search_hint(truncated) if merged else _no_results_hint(*scope_size),
            "messages": messages,
            "scan": scan,
            "warnings": standard_warnings,
        }

    def _cut_payload(length: int) -> dict:
        cut_warnings = list(head_warnings)
        cut_warnings.append(_results_bytes_warning(len(merged) - length))
        cut_warnings.extend(_flatten_warnings(row_warnings[:length]))
        return {
            "count": length,
            "truncated": True,
            "hint": _search_bytes_hint(page[length - 1]),
            "messages": messages[:length],
            "scan": scan,
            "warnings": cut_warnings,
        }

    def _candidate_payload(candidate: int) -> dict:
        if candidate == len(page):
            return _standard_payload()
        return _cut_payload(candidate)

    length = len(page)
    if max_bytes is not None and page:
        length = _max_bytes_length(
            len(page),
            _candidate_payload,
            command="search",
            compact=compact,
            generated_at=generated_at,
            max_bytes=max_bytes,
        )
        length = _retreat_to_second(page, length)
    payload = _standard_payload() if length == len(page) else _cut_payload(length)
    _notify_printed_messages(runs, page[:length])
    return payload


def run_new(
    backend: "MailBackend | None",
    config: "Config",
    state_store: "StateStore",
    *,
    peek: bool = False,
    limit: int | None = None,
    clock: Callable[[], float] | None = None,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
    url_mode: str = "neutralize",
    fields: Sequence[str] | None = None,
    keep_quoted: bool = False,
    max_bytes: int | None = None,
    compact: bool = False,
    generated_at: str | None = None,
) -> dict:
    """Return ``{"count", "messages", "truncated", "scan", "cursor", "warnings"}``.

    Messages with a null, non-positive or future ``date_received`` (relative to
    ``clock``, Unix seconds, ``time.time`` by default) never enter ``new`` and
    never move the cursor.

    The cursor is global (one ``last_date_received``/``last_uid``): every
    declared driver is queried with the same watermark and lookback and each one
    contributes its deduplicated messages to the merged ascending order
    ``(date_received ASC, driver ASC, native_order_key ASC)``.
    The first run emits the window ``[D - lookback, D]`` over the merged set
    (``D`` = newest valid date of the merged set, the newest ``limit`` of them)
    and reports ``W_FIRST_RUN`` last. Later runs emit, in arrival order, the
    messages received since ``cursor - lookback`` whose prefixed uid is not in
    the ring. ``peek`` never writes state. ``fields`` extends the default row;
    the cursor advances the same way with any selection.
    """
    started = time.perf_counter()
    delivered = search_row_fields(fields)
    loads_body = bool(_SEARCH_BODY_FIELDS & set(delivered))
    now = float(clock()) if clock is not None else time.time()
    native_name, pool = _driver_pool(backend, drivers, native)

    excluded: list[dict] = []
    resolved = _resolved_scope(config, backend, excluded, drivers=drivers, native=native_name)
    runs = _driver_runs(_scopes_by_driver(resolved), pool)

    app_state = state_store.load()
    previous = app_state.cursor
    previous_payload = _cursor_payload(previous)
    limit_value = _new_limit(config, limit)
    lookback_seconds = int(config.new.lookback_seconds)
    first_run = previous is None
    first_run_warnings = (
        [FIRST_RUN_WARNING_TEMPLATE.format(lookback=config.new.lookback)]
        if first_run
        else []
    )

    # Scope warnings of any run come first; W_FIRST_RUN is always last.
    scope_warnings: list[str] = [] if resolved else [NO_ACCOUNTS_WARNING]
    warning_backends = (
        [run.backend for run in runs.values()] if runs else list(pool.values())
    )
    scope_warnings.extend(_activation_warnings(warning_backends, excluded))
    if not resolved or not any(run.allowed_ids for run in runs.values()):
        return _new_result(
            started,
            scope_warnings + first_run_warnings,
            previous_payload,
            previous_payload,
            candidates=0,
            messages_read=0,
        )

    ring: set = set()
    if previous is None:
        newest_date: int | None = None
        for run in runs.values():
            if not run.allowed_ids:
                continue
            newest = _newest_scoped_message(
                run.backend, sorted(run.allowed_ids), now
            )
            if newest is not None and (newest_date is None or newest[0] > newest_date):
                newest_date = int(newest[0])
        if newest_date is None:
            return _new_result(
                started,
                scope_warnings + first_run_warnings,
                None,
                None,
                candidates=0,
                messages_read=0,
            )
        threshold = newest_date - lookback_seconds
    else:
        threshold = int(previous.last_date_received) - lookback_seconds
        ring = set(app_state.emitted_uids)

    opened_before = {driver: _items_opened(run.backend) for driver, run in runs.items()}
    canonical: dict[str, list[dict]] = {}
    candidates = 0
    for driver, run in runs.items():
        ids = sorted(run.allowed_ids)
        rows = run.backend.query(ids, since=threshold, order="asc") if ids else []
        rows = [
            row
            for row in rows
            if _has_valid_date(row, now)
            and _prefixed_uid(run.backend, row["uid"]) not in ring
        ]
        candidates += len(rows)
        run.label_map = run.backend.membership([row["uid"] for row in rows])
        duplicate_counts = run.backend.duplicate_counts(run.allowed_ids)
        canonical[driver] = _dedupe(
            rows, run.mailbox_map, run.label_map, duplicate_counts, run.backend
        )

    merged = _merge_ordered(canonical, _run_backends(runs), descending=False)
    truncated = len(merged) > limit_value
    if first_run:
        # --limit keeps the most recent messages of the window.
        page = merged[-limit_value:]
    else:
        page = merged[:limit_value]

    recipients = (
        _page_recipients(page, runs)
        if "to" in delivered or "cc" in delivered
        else {}
    )
    messages, body_warnings, reads, row_warnings = _build_messages(
        page,
        runs,
        recipients,
        fields=delivered,
        loads_body=loads_body,
        cached_bodies=False,
        url_mode=url_mode,
        keep_quoted=keep_quoted,
    )
    messages_read = 0
    for driver, run in runs.items():
        before = opened_before[driver]
        if before is not None:
            messages_read += _items_opened(run.backend) - before
        else:
            messages_read += reads.get(driver, 0)
    scan = _scan_dict("metadata", candidates, messages_read, started)
    emitted = [
        EmittedUid(
            date_received=_date_key(row),
            driver=str(row["_mq_driver"]),
            native_order_key=_native_order_key(
                runs[str(row["_mq_driver"])].backend, row
            ),
            uid=_prefixed_uid(runs[str(row["_mq_driver"])].backend, row["uid"]),
        )
        for row in page
    ]

    def _cursor_after(length: int) -> dict | None:
        """Cursor of the response that delivers ``length`` items, without saving."""
        if peek or not length:
            return previous_payload
        subset = emitted[-length:] if first_run else emitted[:length]
        candidate = state_store.record_new(
            app_state, subset, lookback_seconds, command="new"
        )
        return _cursor_payload(candidate.cursor)

    def _delivered(length: int) -> list:
        return messages[-length:] if first_run else messages[:length]

    def _row_warnings_of(length: int) -> list[str]:
        return _flatten_warnings(row_warnings[-length:] if first_run else row_warnings[:length])

    head_warnings = list(scope_warnings)
    standard_warnings = list(head_warnings)
    if truncated:
        standard_warnings.append(_truncated_warning(len(merged) - limit_value))
    standard_warnings.extend(body_warnings)
    standard_warnings.extend(first_run_warnings)

    def _standard_payload() -> dict:
        return {
            "count": len(messages),
            "truncated": truncated,
            "hint": _new_hint(truncated),
            "messages": messages,
            "scan": scan,
            "cursor": {
                "previous": previous_payload,
                "current": _cursor_after(len(page)),
            },
            "warnings": standard_warnings,
        }

    def _cut_payload(length: int) -> dict:
        cut_warnings = list(head_warnings)
        cut_warnings.append(_results_bytes_warning(len(merged) - length))
        cut_warnings.extend(_row_warnings_of(length))
        cut_warnings.extend(first_run_warnings)
        return {
            "count": length,
            "truncated": True,
            "hint": _new_bytes_hint(),
            "messages": _delivered(length),
            "scan": scan,
            "cursor": {
                "previous": previous_payload,
                "current": _cursor_after(length),
            },
            "warnings": cut_warnings,
        }

    def _candidate_payload(candidate: int) -> dict:
        if candidate == len(page):
            return _standard_payload()
        return _cut_payload(candidate)

    length = len(page)
    if max_bytes is not None and page:
        length = _max_bytes_length(
            len(page),
            _candidate_payload,
            command="new",
            compact=compact,
            generated_at=generated_at,
            max_bytes=max_bytes,
        )
    payload = _standard_payload() if length == len(page) else _cut_payload(length)
    delivered_rows = _delivered_rows(page, length, first_run)
    _notify_printed_messages(runs, delivered_rows)
    if not peek and delivered_rows:
        new_state = state_store.record_new(
            app_state,
            emitted[-length:] if first_run else emitted[:length],
            lookback_seconds,
            command="new",
        )
        state_store.save(new_state)
        payload["cursor"] = {
            "previous": previous_payload,
            "current": _cursor_payload(new_state.cursor),
        }
    return payload


def run_show(
    backend: "MailBackend | None",
    config: "Config",
    uid: Any,
    *,
    driver: str | None = None,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
    url_mode: str = "neutralize",
    fields: Sequence[str] | None = None,
    show_native_id: bool = False,
    keep_quoted: bool = False,
) -> dict:
    """Return ``{"message", "warnings"}`` for one uid of a declared account.

    The driver of the uid prefix is the one that serves ``show``: the
    core splits the prefix, resolves only that driver's ``[scope]`` blocks and
    calls its ``find_message``/``load_body`` plus the API 1 ``attachments``
    operation (the core composes ``{index, name, cached_path}``). ``show``
    writes only to the native id cache, through a driver that uses it. A uid in
    an undeclared account (or with no declared accounts)
    raises ``E_ACCOUNT_NOT_IN_SCOPE``. A uid that does not exist, or is deleted,
    raises ``E_USAGE`` with an actionable hint. A uid whose store is excluded
    (Outlook) raises ``E_ACCOUNT_NOT_IN_SCOPE`` with the reason, declared or not.

    ``fields`` selects the delivered message fields (``uid`` is always
    delivered; without ``fields`` the whole message is). The body is read only
    when a body field or ``attachments`` is selected, and the attachments are
    queried only when ``attachments`` is delivered. ``url_mode`` renders the
    URLs of the subject, the names, the headers and the body before the body is
    truncated. With ``show_native_id`` the message is built as without the
    option and only its ``uid`` changes: the driver's optional
    ``display_native_id`` hook returns the native form rendered after the driver
    prefix, and a driver without that hook leaves the uid unchanged.
    """
    delivered = show_message_fields(fields)
    delivered_set = set(delivered)
    reads_body = bool(_SHOW_BODY_READ_FIELDS & delivered_set)
    delivers_body = bool(_SHOW_BODY_DELIVERED_FIELDS & delivered_set)
    needs_attachments = "attachments" in delivered_set
    needs_headers = "headers" in delivered_set
    native_name, pool = _driver_pool(backend, drivers, native)
    target = str(driver or (backend is not None and _driver(backend)) or native_name)
    target_backend = pool.get(target)
    if target_backend is None:  # pragma: no cover - the CLI opens the target driver
        raise uid_module.driver_unknown(target)

    target_config = _config_for_driver(config, target, native_name)
    excluded: list[dict] = []
    resolved = _resolved_scope(
        target_config, target_backend, excluded, native=target, with_mailboxes=False
    )
    accounts = _accounts_by_uuid(target_backend)
    declared = {_scope_account_uuid(scope) for scope in resolved}
    show_uid = uid_module.format_uid(target, str(uid))

    try:
        found = target_backend.find_message(uid)
    except MessageNotFound as exc:
        raise _message_not_found(show_uid, exc.hint) from None
    except ExcludedStoreError as exc:
        raise _excluded_store_error(show_uid, exc.entry) from None
    # A backend may word the not-found hint itself (Outlook points to excluded_stores).
    not_found_hint = getattr(target_backend, "not_found_hint", None)
    if found is None:
        raise _message_not_found(show_uid, not_found_hint)
    row, mailbox = found
    account_uuid = mailbox["account_uuid"] if mailbox is not None else ""
    if not account_uuid:
        raise _message_not_found(show_uid, not_found_hint)
    if account_uuid not in declared:
        raise MailqueryError(
            "E_ACCOUNT_NOT_IN_SCOPE",
            f"message uid {show_uid} belongs to account {account_uuid!r}, "
            "which is not declared in config.toml",
            "only accounts declared with a [scope.<account>] block are read; "
            "declare the account in ~/.mailquery/config.toml",
            "the message belongs to an account that is not declared",
        )
    if "to" in delivered_set or "cc" in delivered_set or needs_headers:
        recipients = target_backend.recipients([uid])
        to_list, cc_list = _recipient_lists(recipients, uid)
    else:
        to_list, cc_list = [], []

    warnings = _activation_warnings([target_backend], excluded)
    message_warnings: list[str] = []
    if reads_body:
        body = _load_body(target_backend, row, with_details=True)
        if delivers_body:
            message_warnings.extend(body.warnings)
    else:
        body, _read = _headers_body(target_backend, row)
    fields = _content_fields(
        row,
        to_list,
        cc_list,
        body,
        delivered_set,
        keep_quoted=keep_quoted,
        internal=target in _INTERNAL_DRIVERS,
    )

    body_text = ""
    body_truncated = False
    if reads_body and body.readable:
        rendered = _rendered_body(fields.body_text, url_mode)
        body_text, body_truncated = output.truncate_body(
            rendered, output.SHOW_BODY_MAX_CHARS
        )


    attachments: list[dict] = []
    if needs_attachments:
        attachments = _show_attachments(
            target_backend,
            config,
            show_uid,
            uid,
            target,
            row,
            body,
            message_warnings,
        )

    message = _message_metadata(accounts, row, mailbox, target, fields, url_mode)
    if needs_headers:
        message["headers"] = _show_headers(body.headers, row, fields, url_mode)
    if reads_body:
        message.update(
            {
                "body_text": body_text,
                "body_truncated": body_truncated,
                "quoted_chars": fields.quoted_chars,
                "partial": body.partial,
                "readable": body.readable,
                "source": {
                    "emlx_path": body.source.get("emlx_path"),
                    "partial": bool(body.source.get("partial")),
                },
            }
        )
    if needs_attachments:
        message["attachments"] = attachments
    if show_native_id:
        native_form = call_optional_operation(
            "display_native_id",
            target_backend,
            str(row["uid"]),
            driver=target,
            internal=target in _INTERNAL_DRIVERS,
        )
        if native_form is not None:
            message["uid"] = f"{target}:{native_form}"
    delivered_uid = str(message["uid"])
    message_warnings.extend(_content_warnings(delivered_uid, fields))
    named_warnings = _message_warnings(
        message_warnings,
        delivered_uid,
        show_uid,
        (*_native_parts(show_uid), *_native_parts(str(row["uid"]))),
    )
    return {
        "message": _ordered_fields(message, delivered),
        "warnings": [*warnings, *named_warnings],
        "call_warnings": list(warnings),
        "message_warnings": named_warnings,
    }


def run_mailboxes(
    backend: "MailBackend | None",
    config: "Config",
    *,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
    fields: Sequence[str] | None = None,
) -> dict:
    """Return ``{"accounts", "excluded_stores", "warnings"}``.

    Drivers are concatenated in the order their ``[scope]`` blocks first appear
    in the config: each account of the driver (declared first, with its
    ``declared`` flag) carries its folders in ``mailboxes[]``, and then its
    ``excluded_stores[]``. The native driver stays out of a command whose
    config declares only other drivers; with no ``[scope]`` blocks at all it is
    listed with every account undeclared (2.0.1 behavior: discovery and
    ``W_NO_ACCOUNTS``).

    Every folder carries ``path`` and ``included``; ``name``, ``url``,
    ``total`` and ``unread`` are added only when ``fields`` requests them, in
    the order of :data:`MAILBOX_FIELDS`. Without ``total`` or ``unread`` the
    folders are listed without counting any message (a driver that offers a
    counter-less catalog is asked for it).
    """
    requested = frozenset(fields or ())
    need_counters = bool(requested & {"total", "unread"})
    native_name, pool = _driver_pool(backend, drivers, native)
    excluded: list[dict] = []
    resolved = _resolved_scope(config, backend, excluded, drivers=drivers, native=native_name)
    groups = _scopes_by_driver(resolved)
    order = _driver_output_order(config, native_name, groups, pool)

    warnings: list[str] = []
    if not resolved:
        warnings.append(NO_ACCOUNTS_WARNING)
    warnings.extend(_activation_warnings([pool[driver] for driver in order], excluded))

    accounts: list[dict] = []
    excluded_stores: list[dict] = []
    seen_accounts: set[tuple[str, str]] = set()
    for driver in order:
        driver_backend = pool.get(driver)
        if driver_backend is None:  # pragma: no cover - pool holds every driver in order
            continue
        accounts_by_uuid = _accounts_by_uuid(driver_backend)
        if need_counters:
            backend_mailboxes = list(driver_backend.mailboxes())
        else:
            backend_mailboxes = list(config_module.listed_mailboxes(driver_backend))
        scopes = groups.get(driver, ())
        declared_ids = {_scope_account_uuid(scope) for scope in scopes}
        allowed_ids = {
            mailbox["id"]
            for scope in scopes
            for mailbox in getattr(scope, "mailboxes", ()) or ()
        }
        driver_accounts: list[dict] = []
        account_by_uuid: dict[str, dict] = {}
        for scope in scopes:
            uuid = _scope_account_uuid(scope)
            key = (driver, uuid)
            if not uuid or key in seen_accounts:
                continue
            seen_accounts.add(key)
            account = _account_payload(accounts_by_uuid, uuid)
            account["declared"] = True
            account["mailboxes"] = []
            account_by_uuid[uuid] = account
            driver_accounts.append(account)
        for mailbox in backend_mailboxes:
            uuid = str(mailbox["account_uuid"] or "")
            key = (driver, uuid)
            if not uuid or key in seen_accounts:
                continue
            seen_accounts.add(key)
            account = _account_payload(accounts_by_uuid, uuid)
            account["declared"] = uuid in declared_ids
            account["mailboxes"] = []
            account_by_uuid[uuid] = account
            driver_accounts.append(account)
        missing_account = any(
            str(mailbox["account_uuid"] or "") not in account_by_uuid
            for mailbox in backend_mailboxes
        )
        if missing_account:
            # A folder without an account is grouped under the empty account,
            # added once in the position where the folders are walked.
            account = _account_payload(accounts_by_uuid, "")
            account["declared"] = "" in declared_ids
            account["mailboxes"] = []
            account_by_uuid[""] = account
            driver_accounts.append(account)
        for mailbox in backend_mailboxes:
            uuid = str(mailbox["account_uuid"] or "")
            account_by_uuid[uuid]["mailboxes"].append(
                _listed_mailbox_payload(mailbox, allowed_ids, requested)
            )
        accounts.extend(driver_accounts)
        excluded_stores.extend(driver_backend.excluded_stores())

    return {
        "accounts": accounts,
        "excluded_stores": excluded_stores,
        "warnings": warnings,
    }


def _listed_mailbox_payload(
    mailbox: "MailboxRow", allowed_ids: set[Any], requested: frozenset[str]
) -> dict:
    """One ``mailboxes`` folder: ``path``/``included`` always, the rest on request."""
    values = {
        "name": mailbox["name"],
        "path": mailbox["path"],
        "url": mailbox["url"],
        "total": mailbox.get("total"),
        "unread": mailbox.get("unread"),
        "included": mailbox["id"] in allowed_ids,
    }
    return {
        name: values[name]
        for name in MAILBOX_FIELDS
        if name in ("path", "included") or name in requested
    }


# --------------------------------------------------------------------------- #
# Backend access
# --------------------------------------------------------------------------- #


def _accounts_by_uuid(backend: "MailBackend") -> "dict[str, AccountRow]":
    return {account["uuid"]: account for account in backend.accounts()}


def _mailbox_map(backend: "MailBackend", resolved: Sequence[Any]) -> "dict[Any, MailboxRow]":
    """Folders by ``id``; only the declared accounts' folders are used (scope, dedupe,
    display), so a backend may list only those (Outlook reads no other store)."""
    declared = list(dict.fromkeys(_scope_account_uuid(scope) for scope in resolved))
    return {
        mailbox["id"]: mailbox
        for mailbox in config_module.listed_mailboxes(backend, [uuid for uuid in declared if uuid])
    }


def _has_valid_date(row: dict, now: float) -> bool:
    """``0 < date_received <= now``: null, non-positive and future dates never enter ``new``."""
    value = row.get("date_received")
    return value is not None and 0 < value <= now


def _newest_scoped_message(
    backend: "MailBackend", mailbox_ids: Sequence[Any], now: float
) -> tuple[int, Any] | None:
    """``(date_received, uid)`` of the newest message with a valid date."""
    for row in backend.query(mailbox_ids, order="desc"):
        if _has_valid_date(row, now):
            return int(row["date_received"]), row["uid"]
    return None


# --------------------------------------------------------------------------- #
# Scope resolution
# --------------------------------------------------------------------------- #


def _resolved_scope(
    config: "Config",
    backend: "MailBackend | None",
    excluded: list[dict] | None = None,
    *,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
    with_mailboxes: bool = True,
) -> list[Any]:
    """Resolve ``[scope.*]`` accounts through :mod:`mailquery.config`.

    ``excluded`` receives the entry of each declared account that is an
    excluded store (Outlook). ``drivers`` maps the other declared
    backends and ``native`` names the platform driver. With
    ``with_mailboxes=False`` the declared accounts' folders are not listed and
    every resolved scope has ``mailboxes=()``.

    The catalog handed to :mod:`mailquery.config` uses the wrapped drivers,
    so the ``accounts``/``mailboxes``/``resolve_mailbox`` calls of the scope
    resolution are mapped and bounded too.
    """
    native_name, pool = _driver_pool(backend, drivers, native)
    native_backend = pool.get(native_name)
    other_backends = {
        name: instance for name, instance in pool.items() if name != native_name
    }
    resolved = config_module.resolve_scope(
        config,
        native_backend,
        excluded=excluded,
        drivers=other_backends,
        native=native_name,
        with_mailboxes=with_mailboxes,
    )
    return list(resolved or ())


def _scope_account_uuid(scope: Any) -> str:
    return str(getattr(scope, "account_uuid", "") or "")


def _scope_mailboxes(
    resolved: Sequence[Any], extra: Iterable["MailboxRow"] = ()
) -> tuple["MailboxRow", ...]:
    """Return the resolved mailboxes in order, without duplicates."""
    unique: dict[Any, "MailboxRow"] = {}
    for scope in resolved:
        for mailbox in getattr(scope, "mailboxes", ()) or ():
            unique.setdefault(mailbox["id"], mailbox)
    for mailbox in extra:
        unique.setdefault(mailbox["id"], mailbox)
    return tuple(unique.values())


def _scope_size(
    resolved: Sequence[Any], includes: "Sequence[tuple[str, MailboxRow]]"
) -> tuple[int, int]:
    """Read accounts and searched folders of the resolved scope.

    Every account of ``resolved`` is read (an excluded store never resolves).
    Its folders are counted once whatever listed them (INBOX, ``mailbox_list``
    or ``--include-mailbox``). No driver is called.
    """
    folders: dict[tuple[str, str], set[Any]] = {}
    for scope in resolved:
        key = (str(getattr(scope, "driver", "") or ""), _scope_account_uuid(scope))
        bucket = folders.setdefault(key, set())
        for mailbox in getattr(scope, "mailboxes", ()) or ():
            bucket.add(mailbox["id"])
    for driver, mailbox in includes:
        folders.setdefault(
            (driver, str(mailbox["account_uuid"] or "")), set()
        ).add(mailbox["id"])
    return len(folders), sum(len(bucket) for bucket in folders.values())


def _include_entries(
    backend: "MailBackend | None",
    resolved: Sequence[Any],
    references: Sequence[str],
    *,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
) -> "tuple[tuple[str, MailboxRow], ...]":
    """Resolve ``--include-mailbox`` refs inside the declared accounts.

    Values may be repeated or comma-separated, and each item is a folder name,
    path or URL as shown by ``mailquery mailboxes``. The result is a sequence of
    ``(driver, mailbox)`` pairs: with more than one driver the same folder id may
    belong to two drivers, so the driver is part of the identity. A folder that
    only exists in an undeclared account raises ``E_ACCOUNT_NOT_IN_SCOPE``; a
    folder that does not exist in any declared account raises
    ``E_MAILBOX_NOT_FOUND``.
    """
    if not references:
        return ()
    _native_name, pool = _driver_pool(backend, drivers, native)
    declared = {
        (str(getattr(scope, "driver", "") or ""), _scope_account_uuid(scope))
        for scope in resolved
    }
    selected: list[tuple[str, MailboxRow]] = []
    seen: set[tuple[str, Any]] = set()
    for raw in references:
        if raw is None:
            continue
        for reference in str(raw).split(","):
            reference = reference.strip()
            if not reference:
                continue
            found = _resolve_reference(pool, resolved, reference)
            if found is not None:
                driver, mailbox = found
                key = (driver, mailbox["id"])
                if key not in seen:
                    seen.add(key)
                    selected.append((driver, mailbox))
                continue
            elsewhere = _find_reference_outside_scope(pool, declared, reference)
            if elsewhere is not None:
                driver, account_uuid = elsewhere
                raise MailqueryError(
                    "E_ACCOUNT_NOT_IN_SCOPE",
                    f"mailbox {reference!r} belongs to account "
                    f"{account_uuid!r}, which is not declared in config.toml",
                    "only accounts declared with a [scope.<account>] block are "
                    "read; declare the account in ~/.mailquery/config.toml or "
                    "drop --include-mailbox",
                    "an included mailbox belongs to an account that is not declared",
                )
            raise _include_mailbox_not_found(pool, resolved, reference)
    return tuple(selected)


def _resolve_include_mailboxes(
    backend: "MailBackend | None",
    resolved: Sequence[Any],
    references: Sequence[str],
    *,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
) -> tuple["MailboxRow", ...]:
    """The included mailboxes as rows (compatibility wrapper around ``_include_entries``)."""
    return tuple(
        mailbox
        for _driver, mailbox in _include_entries(
            backend, resolved, references, drivers=drivers, native=native
        )
    )


def _resolve_reference(
    pool: "Mapping[str, MailBackend]", resolved: Sequence[Any], reference: str
) -> "tuple[str, MailboxRow] | None":
    for scope in resolved:
        driver = str(getattr(scope, "driver", "") or "")
        account_uuid = _scope_account_uuid(scope)
        if not account_uuid:
            continue
        backend = pool.get(driver)
        if backend is None:  # pragma: no cover - every resolved driver is opened
            continue
        try:
            mailbox = backend.resolve_mailbox(account_uuid, reference)
        except MailqueryError:
            raise
        except Exception:
            mailbox = None
        if mailbox is not None:
            return driver, mailbox
    return None


def _find_reference_outside_scope(
    pool: "Mapping[str, MailBackend]",
    declared: "set[tuple[str, str]]",
    reference: str,
) -> "tuple[str, str] | None":
    for driver, backend in pool.items():
        driver_declared = {
            account_uuid for scope_driver, account_uuid in declared if scope_driver == driver
        }
        seen: set[str] = set()
        for mailbox in config_module.listed_mailboxes(backend):
            account_uuid = mailbox["account_uuid"]
            if not account_uuid or account_uuid in driver_declared or account_uuid in seen:
                continue
            seen.add(account_uuid)
            try:
                candidate = backend.resolve_mailbox(account_uuid, reference)
            except MailqueryError:
                raise
            except Exception:
                candidate = None
            if candidate is not None:
                return driver, account_uuid
    return None


def _include_mailbox_not_found(
    pool: "Mapping[str, MailBackend]", resolved: Sequence[Any], reference: str
) -> MailqueryError:
    """``E_MAILBOX_NOT_FOUND`` with the folders of every declared account.

    The single-driver hint keeps the 2.0.1 wording (the config helper); with
    several drivers each declared account is prefixed with its driver.
    """
    drivers = list(
        dict.fromkeys(str(getattr(scope, "driver", "") or "") for scope in resolved)
    )
    if len(drivers) == 1:
        ordered = dict.fromkeys(_scope_account_uuid(scope) for scope in resolved)
        return config_module.include_mailbox_not_found(
            reference, [uuid for uuid in ordered if uuid], pool[drivers[0]]
        )
    parts: list[str] = []
    for driver in drivers:
        backend = pool[driver]
        accounts = _accounts_by_uuid(backend)
        backend_mailboxes = config_module.listed_mailboxes(backend)
        for scope in resolved:
            if str(getattr(scope, "driver", "") or "") != driver:
                continue
            account_uuid = _scope_account_uuid(scope)
            if not account_uuid:
                continue
            account = accounts.get(account_uuid) or {}
            label = str(account.get("label") or account_uuid)
            folders = sorted(
                {
                    str(mailbox["path"] or mailbox["name"])
                    for mailbox in backend_mailboxes
                    if mailbox["account_uuid"] == account_uuid
                }
            )
            parts.append(f"[{driver}] {label}: {', '.join(folders) or '(no folders)'}")
    return MailqueryError(
        "E_MAILBOX_NOT_FOUND",
        f"mailbox {reference!r} was not found in the declared accounts",
        f"valid folders: {'; '.join(parts)}; run `mailquery mailboxes` to list "
        "names, paths and URLs",
        "an included mailbox was not found in the declared accounts",
    )


def _recipients_open_items(backend: "MailBackend") -> bool:
    """Whether evaluating ``--to``/``--cc`` opens every item (Outlook)."""
    return bool(getattr(backend, "recipients_open_items", False))


def _items_opened(backend: "MailBackend") -> int | None:
    """Items the backend opened so far (Outlook), or ``None`` (Apple Mail).

    With it, ``scan.messages_read`` is the number of items opened;
    without it, the bodies read (``_was_read``).
    """
    opened = getattr(backend, "items_opened", None)
    return None if opened is None else int(opened)


def _content_flags(filters: Filters, opens_recipients: bool) -> tuple[str, ...]:
    """Flags that force reading message content: ``--text``, and ``--to``/``--cc``
    where the recipients are read from each item."""
    flags: list[str] = []
    if _filter_terms(filters.text):
        flags.append("--text")
    if opens_recipients:
        if _filter_terms(filters.to):
            flags.append("--to")
        if _filter_terms(filters.cc):
            flags.append("--cc")
    return tuple(flags)


def _flag_names(flags: Sequence[str]) -> str:
    if len(flags) == 1:
        return flags[0]
    return ", ".join(flags[:-1]) + " and " + flags[-1]


def _require_bounded_scan(
    resolved: Sequence[Any],
    include: Sequence["MailboxRow"],
    filters: Filters,
    content_flags: Sequence[str] = ("--text",),
    opens_recipients: bool = False,
) -> None:
    """Reject content-reading queries without a narrowing filter.

    Validated once for every flag in ``content_flags``. Where ``--to``/``--cc``
    open every item they do not narrow, and the error names the flags that
    force reading content and lists only the filters that narrow.
    """
    has_filter = bool(
        filters.since is not None
        or filters.until is not None
        or _filter_terms(filters.subject, split=True)
        or _filter_terms(filters.from_)
        or (
            not opens_recipients
            and (_filter_terms(filters.to) or _filter_terms(filters.cc))
        )
    )
    has_extra_folder = any(
        not mailbox["is_inbox"] for mailbox in _scope_mailboxes(resolved)
    ) or any(not mailbox["is_inbox"] for mailbox in include)
    if has_filter or has_extra_folder:
        return
    if not opens_recipients:
        raise MailqueryError(
            "E_UNBOUNDED_SCAN",
            "--text without a narrowing filter would read every message in the scope",
            "add --since, --until, --from, --to, --cc, --subject or "
            "--include-mailbox (for example: mailquery search --text invoice --since 30d)",
        )
    example = (
        "mailquery search --text invoice --since 30d" if "--text" in content_flags else "--since 30d"
    )
    raise MailqueryError(
        "E_UNBOUNDED_SCAN",
        f"{_flag_names(content_flags)} without a narrowing filter would read every "
        "message in the scope",
        f"add --since, --until, --from, --subject or --include-mailbox (for example: {example})",
    )


def _scan_too_large(
    content_flags: Sequence[str], candidates: int, max_scan: int, opens_recipients: bool
) -> MailqueryError:
    """``E_SCAN_TOO_LARGE``; the hint lists only the filters that narrow."""
    if not opens_recipients:
        return MailqueryError(
            "E_SCAN_TOO_LARGE",
            f"--text would read {candidates} messages, above the configured "
            f"maximum of {max_scan}",
            "narrow the query with --since, --until, --from, --to, --cc or "
            "--subject, or raise [search].max_scan (maximum 50000)",
        )
    return MailqueryError(
        "E_SCAN_TOO_LARGE",
        f"{_flag_names(content_flags)} would read {candidates} messages, above the "
        f"configured maximum of {max_scan}",
        "narrow the query with --since, --until, --from or --subject, or raise "
        "[search].max_scan (maximum 50000)",
    )


def _recipient_lists(
    recipients: dict[Any, dict[str, list[dict]]], uid: Any
) -> tuple[list[dict], list[dict]]:
    """To and Cc rows of one message with their display names sanitized.

    The addresses are identifiers and are copied unchanged.
    """
    bucket = recipients.get(uid, {})
    return _sanitized_recipients(bucket.get("to", [])), _sanitized_recipients(
        bucket.get("cc", [])
    )


def _sanitized_recipients(entries: Iterable[dict]) -> list[dict]:
    """Copies of recipient rows with ``name`` stripped of terminal and invisible text."""
    cleaned: list[dict] = []
    for entry in entries:
        item = dict(entry)
        name = item.get("name")
        if name is not None:
            item["name"] = output.sanitize_text(str(name))
        cleaned.append(item)
    return cleaned


# --------------------------------------------------------------------------- #
# Filtering, scan and dedupe
# --------------------------------------------------------------------------- #


def _apply_pattern_filters(
    rows: list[dict],
    filters: Filters,
    backend: "MailBackend",
    *,
    recipients: bool = True,
) -> list[dict]:
    """Apply the wildcard/substring filters (accent- and case-insensitive).

    The exclusions drop rows first, so an excluded message never opens its
    recipient list. ``--not-from`` drops a row whose sender name or address
    matches any of its values; ``--not-subject`` drops a row whose subject
    matches every term of any of its values. Without ``recipients`` the
    ``--to``/``--cc`` filters are left to the caller.
    """
    if not rows:
        return []
    not_from_terms = _filter_terms(filters.not_from)
    not_subject_groups = _not_subject_groups(filters.not_subject)
    if not_from_terms:
        rows = [
            row
            for row in rows
            if not any(matches(term, _sender_haystack(row)) for term in not_from_terms)
        ]
    if rows and not_subject_groups:
        rows = [
            row
            for row in rows
            if not any(
                _matches_all_terms(group, row["subject"]) for group in not_subject_groups
            )
        ]
    subject_terms = _filter_terms(filters.subject, split=True)
    from_terms = _filter_terms(filters.from_)
    to_terms = _filter_terms(filters.to) if recipients else ()
    cc_terms = _filter_terms(filters.cc) if recipients else ()

    if subject_terms:
        rows = [
            row
            for row in rows
            if _matches_all_terms(subject_terms, row["subject"])
        ]
    if from_terms:
        rows = [
            row
            for row in rows
            if _terms_match_any(from_terms, [_sender_haystack(row)])
        ]
    if rows and (to_terms or cc_terms):
        rows = _filter_recipients(rows, to_terms, cc_terms, backend)
    return rows


def _filter_recipients(
    rows: list[dict],
    to_terms: Sequence[str],
    cc_terms: Sequence[str],
    backend: "MailBackend",
) -> list[dict]:
    """Keep the rows whose To and Cc match ``to_terms`` and ``cc_terms``."""
    if not rows:
        return []
    recipients = backend.recipients([row["uid"] for row in rows])
    if to_terms:
        rows = [
            row
            for row in rows
            if _terms_match_any(
                to_terms, _recipient_haystacks(recipients, row["uid"], "to")
            )
        ]
    if rows and cc_terms:
        rows = [
            row
            for row in rows
            if _terms_match_any(
                cc_terms, _recipient_haystacks(recipients, row["uid"], "cc")
            )
        ]
    return rows


def _scan_bodies(
    backend: "MailBackend",
    rows: list[dict],
    terms: Sequence[str],
    recipient_terms: tuple[Sequence[str], Sequence[str]] = ((), ()),
) -> tuple[list[dict], list[str], int]:
    """Bounded ``--text`` scan: read the candidate rows in order and match.

    With ``recipient_terms`` (``--to``, ``--cc`` where they open each item),
    each row's recipients are checked first and its body is read only if they
    match, so the item is opened once.
    """
    matched: list[dict] = []
    warnings: list[str] = []
    messages_read = 0
    load = _body_loader(backend)
    for row in rows:
        if any(recipient_terms) and not _filter_recipients([row], *recipient_terms, backend):
            continue
        body = _received_body(load(row))
        row_uid = uid_module.format_uid(getattr(backend, "driver", ""), str(row["uid"]))
        warnings.extend(
            _message_warnings(body.warnings, row_uid, row_uid, _native_parts(row_uid))
        )
        if _was_read(body):
            messages_read += 1
        if not body.available or not body.readable:
            continue
        if not _matches_all_terms(terms, body.text):
            continue
        matched_row = dict(row)
        matched_row["_body_text"] = body.text
        matched_row["_body_partial"] = body.partial
        matched_row["_body_hidden_chars"] = body.hidden_chars
        matched_row["_body_authentication_results"] = body.authentication_results
        matched_row["_body_reply_to"] = body.reply_to
        matched_row["_body_quote_segments"] = body.quote_segments
        matched_row["_body_reply_evidence"] = body.reply_evidence
        matched.append(matched_row)
    return matched, warnings, messages_read


def _was_read(body: "_LoadedBody") -> bool:
    """Whether loading the body touched a message (a located file or a read item)."""
    return body.source.get("emlx_path") is not None or bool(body.available)


def _dedupe(
    rows: list[dict],
    mailbox_map: dict[Any, "MailboxRow"],
    label_map: dict[Any, set[Any]],
    duplicate_counts: dict[Any, int],
    backend: "MailBackend",
) -> list[dict]:
    """Dedupe by the global message key (INBOX > normal folder > aggregate).

    The canonical copy is chosen by that mailbox priority, and the result
    is returned in the total order ``(date_received DESC, driver
    ASC, native_order_key DESC)``. Messages without a usable
    ``global_message_id`` are unique.
    """
    if not rows:
        return []
    inbox_ids = {rowid for rowid, mailbox in mailbox_map.items() if mailbox["is_inbox"]}
    aggregate_ids = {
        rowid for rowid, mailbox in mailbox_map.items() if mailbox["is_aggregate"]
    }
    groups: dict[tuple[str, Any], list[dict]] = {}
    for row in rows:
        global_id = int(row.get("global_message_id") or 0)
        key = ("global", global_id) if global_id else ("uid", row["uid"])
        groups.setdefault(key, []).append(row)

    canonical: list[dict] = []
    for (kind, _identifier), group in groups.items():
        chosen = dict(
            min(
                group,
                key=lambda row: _dedupe_sort_key(
                    row, inbox_ids, aggregate_ids, label_map, backend
                ),
            )
        )
        if kind == "global":
            global_id = int(chosen.get("global_message_id") or 0)
            chosen["duplicate_count"] = int(
                duplicate_counts.get(global_id, len(group))
            )
        else:
            chosen["duplicate_count"] = 1
        canonical.append(chosen)
    return _ordered(canonical, backend, descending=True)


def _dedupe_sort_key(
    row: dict,
    inbox_ids: set[Any],
    aggregate_ids: set[Any],
    label_map: dict[Any, set[Any]],
    backend: "MailBackend",
) -> tuple[int, int, Any]:
    return (
        _mailbox_priority_for_row(row, inbox_ids, aggregate_ids, label_map),
        _date_key(row),
        _native_order_key(backend, row),
    )


def _mailbox_priority_for_row(
    row: dict,
    inbox_ids: set[Any],
    aggregate_ids: set[Any],
    label_map: dict[Any, set[Any]],
) -> int:
    mailbox_id = row["mailbox_id"]
    if mailbox_id in inbox_ids:
        return 0
    if label_map.get(row["uid"], set()) & inbox_ids:
        return 0
    if mailbox_id in aggregate_ids:
        return 2
    return 1


# --------------------------------------------------------------------------- #
# Message assembly
# --------------------------------------------------------------------------- #


class _ContentFields(NamedTuple):
    """Sanitized content of one message, before the URL display mode.

    ``signals``, ``hidden_chars``, ``auth_failure`` and ``reply_mismatch`` feed
    the content warnings and do not depend on the URL display mode.
    """

    subject: str
    sender_name: str
    to_list: list[dict]
    cc_list: list[dict]
    body_text: str
    quoted_chars: int
    hidden_chars: int
    signals: output.UrlSignals
    auth_failure: str | None
    reply_mismatch: bool


def _stripped_body(
    row: dict,
    body: "_LoadedBody",
    *,
    keep_quoted: bool,
    internal: bool,
) -> tuple[str, int]:
    """Body text of one message without its quoted text, and the characters removed.

    A native driver reports the segments and the reply evidence it found while
    converting its body; for any other driver the quote marks are read from the
    plain text of the body it delivers and only the subject can prove a reply.
    """
    if not body.readable:
        return "", 0
    if internal and body.quote_segments:
        segments = body.quote_segments
        evidence = body.reply_evidence
    else:
        segments = output.plain_text_quotes(body.text)
        evidence = False
    stripped = output.strip_quoted_text(
        segments,
        reply_evidence=evidence,
        subject=str(row.get("subject") or ""),
        keep_quoted=keep_quoted,
    )
    return stripped.text, stripped.quoted_chars


def _content_fields(
    row: dict,
    to_list: list[dict],
    cc_list: list[dict],
    body: "_LoadedBody",
    delivered: Collection[str],
    *,
    keep_quoted: bool = False,
    internal: bool = False,
) -> _ContentFields:
    """Sanitize the content fields and count the signals of one message.

    The subject, the sender name, the recipient names and the whole body lose
    terminal escapes and invisible characters. The link signals count only the
    fields this response delivers, plus the addresses of the delivered sender
    and recipient fields, before the URL display mode is applied and before the
    snippet or the body truncation. An unreadable body contributes no text.
    """
    subject = output.sanitize_text(str(row.get("subject") or ""))
    sender_name = output.sanitize_text(str(row.get("sender_name") or ""))
    to_list = _sanitized_recipients(to_list)
    cc_list = _sanitized_recipients(cc_list)
    body_text, quoted_chars = _stripped_body(
        row, body, keep_quoted=keep_quoted, internal=internal
    )
    texts: list[str] = []
    if "subject" in delivered:
        texts.append(subject)
    if "from" in delivered:
        texts.append(sender_name)
    if "to" in delivered:
        texts.extend(str(entry.get("name") or "") for entry in to_list)
    if "cc" in delivered:
        texts.extend(str(entry.get("name") or "") for entry in cc_list)
    delivers_body = bool(_BODY_DELIVERED_FIELDS & set(delivered))
    if delivers_body:
        texts.append(body_text)
    addresses: list[str] = []
    if "from" in delivered:
        addresses.append(str(row.get("sender_address") or ""))
    if "to" in delivered:
        addresses.extend(str(entry.get("address") or "") for entry in to_list)
    if "cc" in delivered:
        addresses.extend(str(entry.get("address") or "") for entry in cc_list)
    return _ContentFields(
        subject=subject,
        sender_name=sender_name,
        to_list=to_list,
        cc_list=cc_list,
        body_text=body_text,
        quoted_chars=quoted_chars,
        hidden_chars=int(body.hidden_chars) if delivers_body else 0,
        signals=output.count_url_signals(texts, addresses),
        auth_failure=output.sender_auth_failure(body.authentication_results),
        reply_mismatch=output.reply_to_mismatch(
            body.reply_to, row.get("sender_address")
        ),
    )


def _native_parts(uid_text: str) -> tuple[str, ...]:
    """The native part of a prefixed uid, when it carries a driver prefix."""
    _driver, separator, native_part = uid_text.partition(":")
    return (native_part,) if separator else ()


def _message_warning_uid(
    warning: str,
    delivered_uid: str,
    prefixed_uid: str,
    native_parts: Sequence[str],
) -> str:
    """Return a message warning that names ``delivered_uid``.

    A warning that already names the delivered uid is returned unchanged. One
    that names the prefixed uid gets that form replaced. One that names only the
    native part of the message as ``uid <native>`` gets the delivered uid in
    place of the bare native id. Any other warning gets `` in <uid>`` appended.
    """
    if delivered_uid in warning:
        return warning
    if prefixed_uid and prefixed_uid != delivered_uid and prefixed_uid in warning:
        return warning.replace(prefixed_uid, delivered_uid)
    for native_part in native_parts:
        if not native_part:
            continue
        pattern = re.compile(r"uid " + re.escape(native_part) + r"(?![A-Za-z0-9_-])")
        replaced, count = pattern.subn("uid " + delivered_uid, warning)
        if count:
            return replaced
    return f"{warning} in {delivered_uid}"


def _message_warnings(
    warnings: Iterable[str],
    delivered_uid: str,
    prefixed_uid: str,
    native_parts: Sequence[str],
) -> list[str]:
    """Every warning of one message, each one naming its delivered uid."""
    return [
        _message_warning_uid(warning, delivered_uid, prefixed_uid, native_parts)
        for warning in warnings
    ]


def _content_warnings(uid: str, fields: _ContentFields) -> list[str]:
    """The content warnings of one message, in their canonical order."""
    return output.content_warnings(
        uid,
        fields.hidden_chars,
        fields.signals,
        fields.auth_failure,
        fields.reply_mismatch,
    )


def _rendered_body(body_text: str, url_mode: str) -> str:
    """The body text with its URLs rendered in ``url_mode``."""
    return output.render_urls(body_text, url_mode) if body_text else ""


def _rendered_recipients(entries: Iterable[dict], url_mode: str) -> list[dict]:
    """Copies of the recipient rows with the names rendered in ``url_mode``."""
    rendered: list[dict] = []
    for entry in entries:
        item = dict(entry)
        if item.get("name") is not None:
            item["name"] = output.render_urls(str(item["name"]), url_mode)
        rendered.append(item)
    return rendered


def _build_messages(
    page: Sequence[dict],
    runs: "Mapping[str, _DriverRun]",
    recipients: "Mapping[str, dict[Any, Any]]",
    *,
    fields: Sequence[str],
    loads_body: bool,
    cached_bodies: bool,
    url_mode: str,
    keep_quoted: bool = False,
) -> tuple[list[dict], list[str], "dict[str, int]", list[list[str]]]:
    """Build the merged page, reading only the returned page of each driver.

    The body always comes from the message's physical mailbox (a Gmail message
    labelled INBOX is stored under ``[Gmail]/All Mail``), while the reported
    ``mailbox`` is the effective in-scope one (INBOX). Without ``loads_body``
    the body is never read: the sender headers come from the ``load_headers``
    hook of the driver when it has one, and only a message whose header block
    was read counts in ``messages_read``. The body warnings are accumulated per
    message and flattened in message order, followed by the content warnings of
    that message; a body read only to filter ``--text`` delivers no body
    warnings. ``messages_read`` is returned per driver so the caller can combine
    it with the ``items_opened`` hook of a driver that opens items instead of
    bodies (Outlook). The fourth value keeps the warnings of every row, in row
    order, so a caller that drops rows also drops their warnings.
    """
    messages: list[dict] = []
    warnings: list[list[str]] = []
    messages_read: dict[str, int] = {driver: 0 for driver in runs}
    for row in page:
        driver = str(row["_mq_driver"])
        run = runs[driver]
        display_mailbox = _display_mailbox(
            row, run.mailbox_map, run.allowed_ids, run.label_map
        )
        to_list, cc_list = _recipient_lists(recipients.get(driver, {}), row["uid"])
        body: _LoadedBody
        if loads_body and (not cached_bodies or "_body_text" in row):
            if cached_bodies and "_body_text" in row:
                body = _cached_body(row)
            else:
                body = _load_body(run.backend, row)
                if _was_read(body):
                    messages_read[driver] += 1
        elif cached_bodies and "_body_text" in row:
            body = _cached_body(row)
        else:
            body, header_read = _headers_body(run.backend, row)
            if header_read:
                messages_read[driver] += 1
        fields_content = _content_fields(
            row,
            to_list,
            cc_list,
            body,
            fields,
            keep_quoted=keep_quoted,
            internal=driver in _INTERNAL_DRIVERS,
        )
        message = _message_payload(
            run.accounts,
            row,
            display_mailbox,
            driver,
            body,
            fields_content,
            url_mode,
            fields,
        )
        delivered_uid = str(message["uid"])
        prefixed_uid = str(row["uid"])
        warnings.append(
            [
                *_message_warnings(
                    body.warnings if loads_body else (),
                    delivered_uid,
                    prefixed_uid,
                    _native_parts(prefixed_uid),
                ),
                *_content_warnings(delivered_uid, fields_content),
            ]
        )
        messages.append(message)
    return messages, _flatten_warnings(warnings), messages_read, warnings


def _flatten_warnings(groups: Iterable[Sequence[str]]) -> list[str]:
    """Warnings of every message, flattened in message order."""
    return [warning for group in groups for warning in group]


# --------------------------------------------------------------------------- #
# Grouping (``--group-by``)
# --------------------------------------------------------------------------- #


def _grouped_search(
    rows: Sequence[dict],
    runs: "Mapping[str, _DriverRun]",
    keys: Sequence[str],
    *,
    fields: Sequence[str],
    limit: int | None,
    loads_body: bool,
    cached_bodies: bool,
    url_mode: str,
    keep_quoted: bool = False,
    mode: str,
    candidates: int,
    started: float,
    warnings: list[str],
    scope_size: tuple[int, int],
    opened_before: "Mapping[str, int | None]",
    scan_reads: "Mapping[str, int]",
    max_bytes: int | None = None,
    compact: bool = False,
    generated_at: str | None = None,
) -> dict:
    """Build the grouped response of ``search``.

    ``rows`` are the deduplicated messages in the total order. Every group
    carries its keys in the order requested, its total ``count`` and at most
    ``limit`` messages (five without ``--limit``); the grouping ``from`` and
    ``mailbox`` keys are not repeated in the rows. A row of a group is built
    like a row of ``search``, so its warnings follow the delivered fields. Only
    the emitted rows are read. More than :data:`GROUP_MAX_GROUPS` groups
    truncate the response and add the group warning and hint.
    """
    groups = _build_groups(rows, runs, keys)
    beyond_cap = len(groups) > GROUP_MAX_GROUPS
    row_fields = _group_row_fields(fields, keys)
    per_group = _group_limit(limit)
    payload_groups: list[dict] = []
    group_printed: list[list[dict]] = []
    group_warnings: list[list[str]] = []
    reads: dict[str, int] = {driver: 0 for driver in runs}
    for group in groups[:GROUP_MAX_GROUPS]:
        page = group["rows"][:per_group] if per_group else []
        group_printed.append(page)
        recipients = (
            _page_recipients(page, runs)
            if "to" in row_fields or "cc" in row_fields
            else {}
        )
        messages, warnings_of_group, group_reads, _rows = _build_messages(
            page,
            runs,
            recipients,
            fields=row_fields,
            loads_body=loads_body,
            cached_bodies=cached_bodies,
            url_mode=url_mode,
            keep_quoted=keep_quoted,
        )
        group_warnings.append(warnings_of_group)
        for driver, reads_count in group_reads.items():
            reads[driver] += reads_count
        entry = {
            key: group["values"][position]
            for position, key in enumerate(keys)
        }
        entry["count"] = len(group["rows"])
        entry["messages"] = messages
        payload_groups.append(entry)
    scan = _scan_dict(
        mode,
        candidates,
        _counted_reads(runs, opened_before, scan_reads, reads),
        started,
    )
    head_warnings = list(warnings)
    no_results_hint = None if rows else _no_results_hint(*scope_size)

    def _standard_payload() -> dict:
        standard_warnings = list(head_warnings)
        if beyond_cap:
            standard_warnings.append(
                _group_truncated_warning(len(groups) - GROUP_MAX_GROUPS)
            )
        standard_warnings.extend(_flatten_warnings(group_warnings))
        return {
            "count": len(rows),
            "truncated": beyond_cap,
            "hint": (
                _group_hint(len(groups) - GROUP_MAX_GROUPS)
                if beyond_cap
                else no_results_hint
            ),
            "groups": payload_groups,
            "scan": scan,
            "warnings": standard_warnings,
        }

    def _cut_payload(count: int) -> dict:
        cut_warnings = list(head_warnings)
        cut_warnings.append(_groups_bytes_warning(len(groups) - count))
        cut_warnings.extend(_flatten_warnings(group_warnings[:count]))
        return {
            "count": len(rows),
            "truncated": True,
            "hint": _groups_bytes_hint(len(groups) - count),
            "groups": payload_groups[:count],
            "scan": scan,
            "warnings": cut_warnings,
        }

    def _candidate_payload(candidate: int) -> dict:
        if candidate == len(payload_groups):
            return _standard_payload()
        return _cut_payload(candidate)

    count = len(payload_groups)
    if max_bytes is not None and payload_groups:
        count = _max_bytes_length(
            len(payload_groups),
            _candidate_payload,
            command="search",
            compact=compact,
            generated_at=generated_at,
            max_bytes=max_bytes,
        )
    payload = _standard_payload() if count == len(payload_groups) else _cut_payload(count)
    _notify_printed_messages(
        runs, [row for delivered in group_printed[:count] for row in delivered]
    )
    return payload


def _build_groups(
    rows: Sequence[dict], runs: "Mapping[str, _DriverRun]", keys: Sequence[str]
) -> list[dict]:
    """Group the deduplicated rows in the group order.

    Returns one ``{"values": tuple, "rows": [...]}`` per combination with
    messages; the rows keep the total order (newest first). Groups without a
    ``null`` key come first, by their newest message (descending), and a group
    whose messages have no date comes after the dated ones; ties and the groups
    with a ``null`` key are ordered by their keys ascending, ``null`` last.
    """
    buckets: dict[tuple[Any, ...], dict] = {}
    for row in rows:
        run = runs[str(row["_mq_driver"])]
        values = tuple(_group_value(key, row, run) for key in keys)
        identity = tuple(
            _group_identity(key, value) for key, value in zip(keys, values)
        )
        buckets.setdefault(identity, {"values": values, "rows": []})["rows"].append(
            row
        )
    groups = list(buckets.values())
    groups.sort(key=lambda group: _group_order(group, keys))
    return groups


def _group_value(key: str, row: dict, run: "_DriverRun") -> Any:
    """Value of one grouping key for one message.

    ``from`` is the sender address in lowercase (``null`` without an address),
    ``domain`` its part after the last ``@`` (``null`` without an address or an
    ``@``), ``day``/``week``/``month`` come from ``date_received`` in the local
    zone (``null`` without a valid date), ``mailbox`` is ``"<label>/<path>"`` and
    ``account`` the label of the account of the reported mailbox (or its uuid),
    and ``thread`` is the conversation of the row as ``"<driver>:<native_id>"``
    (``null`` without a valid native id).
    """
    if key in ("from", "domain"):
        address = str(row.get("sender_address") or "")
        if key == "from":
            return address.lower() or None
        if "@" not in address:
            return None
        return address.rsplit("@", 1)[1].lower() or None
    if key in ("day", "week", "month"):
        moment = _group_date(row.get("date_received"))
        return _group_date_value(key, moment)
    if key == "thread":
        return _format_conversation_id(run.driver, row.get("conversation_id"))
    mailbox = _display_mailbox(row, run.mailbox_map, run.allowed_ids, run.label_map)
    if key == "account":
        return _account_label(run.accounts, mailbox)
    return _mailbox_label_path(run.accounts, mailbox)


def _group_identity(key: str, value: Any) -> Any:
    """Hashable identity of one grouping value."""
    return (key, value)


def _group_date_value(key: str, moment: "date | None") -> str | None:
    """Calendar value of a ``day``, ``week`` or ``month`` grouping key."""
    if moment is None:
        return None
    if key == "day":
        return moment.isoformat()
    if key == "month":
        return f"{moment.year:04d}-{moment.month:02d}"
    calendar = moment.isocalendar()
    return f"{calendar.year}-W{calendar.week:02d}"


def _group_date(value: Any) -> "date | None":
    """Local calendar date of a received timestamp (``null`` without a valid date)."""
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return None
    if seconds <= 0:
        return None
    try:
        moment = datetime.fromtimestamp(seconds, tz=timezone.utc).astimezone(
            output.LOCAL_ZONE
        )
    except (OverflowError, OSError, ValueError):
        return None
    return moment.date()


def _group_order(group: dict, keys: Sequence[str]) -> tuple:
    """Sort key of one group: dated groups by their newest message, then keys."""
    values = group["values"]
    sort_values = tuple(
        _group_sort_value(key, value) for key, value in zip(keys, values)
    )
    if any(value is None for value in values):
        return (2, 0, sort_values)
    newest = max((_date_key(row) for row in group["rows"]), default=0)
    if newest <= 0:
        return (1, 0, sort_values)
    return (0, -newest, sort_values)


def _group_sort_value(key: str, value: Any) -> tuple[int, Any]:
    """Ascending sort value of one key, with ``null`` last."""
    if value is None:
        return (1, "")
    return (0, str(value))


def _group_row_fields(
    delivered: Sequence[str], keys: Sequence[str]
) -> tuple[str, ...]:
    """Row fields of the group messages: the grouping key is not repeated.

    ``from`` and ``mailbox`` repeat the key value and ``thread`` repeats the
    ``conversation_id``, so those fields are left out of the group rows.
    """
    hidden = set(keys) & {"from", "mailbox"}
    if "thread" in keys:
        hidden.add("conversation_id")
    return tuple(name for name in delivered if name not in hidden)


def _group_limit(limit: int | None) -> int:
    """Messages per group: ``--limit`` (0 to 50) or five by default."""
    if limit is None:
        return GROUP_DEFAULT_LIMIT
    return max(0, min(int(limit), GROUP_MAX_LIMIT))


def _group_hint(remaining: int) -> str:
    """Hint of a response truncated to :data:`GROUP_MAX_GROUPS` groups."""
    return f"{remaining} more group(s); refine the filters"


def _group_truncated_warning(remaining: int) -> str:
    """``W_RESULTS_TRUNCATED`` of a response with more than the maximum groups."""
    return f"W_RESULTS_TRUNCATED: {_group_hint(remaining)}"


def _counted_reads(
    runs: "Mapping[str, _DriverRun]",
    opened_before: "Mapping[str, int | None]",
    scanned: "Mapping[str, int]",
    built: "Mapping[str, int]",
) -> int:
    """Messages read by the run.

    A driver that opens items instead of bodies reports the opened items;
    otherwise the bodies read by the ``--text`` scan and by the delivered rows
    are added per driver.
    """
    total = 0
    for driver, run in runs.items():
        before = opened_before[driver]
        if before is not None:
            total += _items_opened(run.backend) - before
        else:
            total += scanned.get(driver, 0) + built.get(driver, 0)
    return total


def _config_for_driver(config: "Config", driver: str, native: str) -> "Config":
    """The config with only the ``[scope]`` blocks of ``driver`` (show dispatch)."""
    scopes = tuple(
        entry for entry in config.scopes if str(entry.driver or native) == driver
    )
    if len(scopes) == len(config.scopes):
        return config
    return dataclasses.replace(config, scopes=scopes)


def _show_attachments(
    backend: "MailBackend",
    config: "Config",
    show_uid: str,
    native_uid: Any,
    driver: str,
    row: dict,
    body: "_LoadedBody",
    warnings: list[str],
) -> list[dict]:
    """``show.attachments``: one entry per attachment of the message.

    ``{"index", "name", "cached_path"}`` with the original name and the stable
    1..N index of the driver. ``name`` loses terminal escapes and invisible
    characters; ``cached_path`` is computed with the cache helper from the
    original name, so the file the engine writes is the one ``show`` reports, and
    is ``null`` when the name is not safe or the cached entry is not a regular
    file; ``show`` never creates, opens or reads a cache entry. A driver with
    ``attachments: "none"`` returns ``[]``.

    The API 1 ``attachments(uid)`` operation is the source of truth for every
    driver that implements it. Until then a built-in driver falls back
    to the 2.0.1 sources (MIME names of a readable body, the envelope index for
    an unreadable non-S/MIME body). A driver may signal an S/MIME or unreadable
    message by raising the attachment-protocol error from ``attachments()``:
    ``show`` then returns ``[]`` and keeps only the body
    warning, without ``W_ATTACHMENTS_UNAVAILABLE``.
    """
    capabilities = getattr(backend, "capabilities", None) or {}
    if str(capabilities.get("attachments", "local")) == "none":
        return []
    entries = _driver_attachments(backend, native_uid)
    smime = (not body.readable) and _is_smime_body(body)
    if not body.readable and smime:
        names: list[tuple[int, str]] = []
    elif body.readable:
        names = (
            _metadata_pairs(entries)
            if entries is not None
            else _body_pairs(body)
        )
    else:
        names = _unreadable_names(
            backend, native_uid, row, entries, warnings, driver in _INTERNAL_DRIVERS
        )
    return [
        {
            "index": index,
            "name": output.sanitize_text(name),
            "cached_path": _show_cached_path(config.home, show_uid, index, name),
        }
        for index, name in names
    ]


def _driver_attachments(
    backend: "MailBackend", native_uid: Any
) -> list[Mapping[str, Any]] | None:
    """Metadata rows of the driver, or ``None`` when it only has the 2.0.1 fallback.

    A protocol error from ``attachments()`` (S/MIME/unreadable message) becomes
    an empty list for ``show``: the body warning already explains it.
    """
    try:
        entries = backend.attachments(native_uid)
    except NotImplementedError:
        return None
    except MailqueryError as exc:
        if exc.code == "E_ATTACHMENT_UNREADABLE":
            return []
        raise
    return [entry for entry in (entries or []) if isinstance(entry, Mapping)]


def _metadata_pairs(
    entries: Iterable[Mapping[str, Any]] | None,
) -> list[tuple[int, str]]:
    """Ordered ``(index, original name)`` pairs of the driver metadata rows."""
    pairs = [
        (int(entry.get("index") or position), str(entry.get("name") or ""))
        for position, entry in enumerate(entries or [], start=1)
    ]
    return sorted(pairs, key=lambda pair: pair[0])


def _body_pairs(body: "_LoadedBody") -> list[tuple[int, str]]:
    """``(index, name)`` pairs from the MIME names of a readable body (2.0.1)."""
    return [
        (index, str(entry.get("name") or ""))
        for index, entry in enumerate(body.attachments, start=1)
    ]


def _unreadable_names(
    backend: "MailBackend",
    native_uid: Any,
    row: dict,
    entries: Iterable[Mapping[str, Any]] | None,
    warnings: list[str],
    internal: bool,
) -> list[tuple[int, str]]:
    """Attachment names of an unreadable non-S/MIME body."""
    if not internal:
        return _metadata_pairs(entries)
    hook = getattr(backend, "unreadable_attachments", None)
    if callable(hook):
        hook_names, hook_warning = hook(row)
        if hook_warning:
            warnings.append(str(hook_warning))
        if entries is not None:
            return _metadata_pairs(entries)
        return [
            (index, str(name))
            for index, name in enumerate(hook_names or (), start=1)
        ]
    if entries is not None:
        names = _metadata_pairs(entries)
        if names:
            warnings.append(_ATTACHMENTS_UNAVAILABLE_WARNING)
        return names
    stored = [str(name) for name in (backend.attachment_names(native_uid) or ())]
    if stored:
        warnings.append(_ATTACHMENTS_UNAVAILABLE_WARNING)
    return [
        (index, str(name)) for index, name in enumerate(stored, start=1)
    ]


def _is_smime_body(body: "_LoadedBody") -> bool:
    """Whether the 2.0.1 body warnings mark the message as S/MIME."""
    return any("S/MIME" in str(warning) for warning in body.warnings)


def _show_cached_path(
    home: Any, show_uid: str, index: int, name: str
) -> str | None:
    """``cached_path`` of one attachment: safe name plus a regular cache file only."""
    try:
        if classify_name(name).blocked:
            return None
        path = attachment_cached_path(home, show_uid, name, index)
    except (OSError, ValueError):  # pragma: no cover - defensive, no writes happen
        return None
    return None if path is None else str(path)


def _message_payload(
    accounts: "dict[str, AccountRow]",
    row: dict,
    mailbox: "MailboxRow | None",
    driver: str,
    body: "_LoadedBody",
    fields: _ContentFields,
    url_mode: str,
    delivered: Sequence[str],
) -> dict:
    """The ``search``/``new`` row of one message, with the delivered fields only.

    ``duplicate_count`` is computed for every row (the dedupe already needs it)
    even when it is not delivered.
    """
    message = _message_metadata(accounts, row, mailbox, driver, fields, url_mode)
    message["duplicate_count"] = int(row.get("duplicate_count", 1))
    if "snippet" in delivered:
        message["snippet"] = _body_snippet(fields.body_text, url_mode)
    if "body" in delivered:
        message["body"] = _body_payload(
            body, fields.body_text, url_mode, fields.quoted_chars
        )
    return _ordered_fields(message, delivered)


def _format_conversation_id(driver: str, value: Any) -> str | None:
    """Opaque ``"<driver>:<native_id>"`` of a conversation, or ``None``.

    A value that is not a string with the native-id format means no
    conversation: it is not an error and raises no warning.
    """
    if not uid_module.is_valid_native_id(value):
        return None
    return f"{driver}:{value}"


def _message_metadata(
    accounts: "dict[str, AccountRow]",
    row: dict,
    mailbox: "MailboxRow | None",
    driver: str,
    fields: _ContentFields,
    url_mode: str,
) -> dict:
    """Metadata fields shared by the ``search``/``new`` row and the ``show`` message.

    The subject, the sender name and the recipient names lose terminal escapes
    and invisible characters and then render their URLs in ``url_mode``;
    ``uid``, ``message_id``, the addresses and the mailbox identifiers are
    copied unchanged.
    """
    return {
        "uid": uid_module.format_uid(driver, str(row["uid"])),
        "message_id": row.get("message_id") or "",
        "conversation_id": _format_conversation_id(
            driver, row.get("conversation_id")
        ),
        "subject": output.render_urls(fields.subject, url_mode),
        "from": {
            "name": output.render_urls(fields.sender_name, url_mode),
            "address": row.get("sender_address") or "",
        },
        "to": _rendered_recipients(fields.to_list, url_mode),
        "cc": _rendered_recipients(fields.cc_list, url_mode),
        "date_sent": output.iso_timestamp(row.get("date_sent")),
        "date_received": output.iso_timestamp(row.get("date_received")),
        "mailbox": _mailbox_label_path(accounts, mailbox),
        "is_read": bool(row.get("read")),
        "is_flagged": bool(row.get("flagged")),
        "has_attachments": bool(row.get("has_attachments")),
        "size_bytes": int(row.get("size") or 0),
    }


def _ordered_fields(values: Mapping[str, Any], order: Sequence[str]) -> dict:
    """The message fields in the canonical key order of the command."""
    return {name: values[name] for name in order}


def _display_mailbox(
    row: dict,
    mailbox_map: dict[Any, "MailboxRow"],
    allowed_ids: frozenset[Any] | None,
    label_map: dict[Any, set[Any]],
) -> "MailboxRow | None":
    """Pick the mailbox reported for a message.

    A message included through a label (Gmail INBOX lives physically in
    ``[Gmail]/All Mail``) is reported as the in-scope label mailbox (INBOX),
    which is what a search scoped to INBOX should show.
    """
    mailbox_id = row["mailbox_id"]
    direct = mailbox_map.get(mailbox_id)
    if allowed_ids is None or direct is None:
        return direct
    if mailbox_id in allowed_ids:
        return direct
    candidates = [
        mailbox_map[label_id]
        for label_id in label_map.get(row["uid"], set())
        if label_id in allowed_ids and label_id in mailbox_map
    ]
    if candidates:
        return min(candidates, key=_mailbox_priority)
    return direct


def _mailbox_priority(mailbox: "MailboxRow") -> int:
    if mailbox["is_inbox"]:
        return 0
    if mailbox["is_aggregate"]:
        return 2
    return 1


def _mailbox_label_path(
    accounts: "dict[str, AccountRow]", mailbox: "MailboxRow | None"
) -> str:
    """``"<account label>/<path>"`` of a mailbox, joining only its non-empty parts.

    The label falls back to the account uuid and an empty part is left out, so a
    folder without an account is ``"<path>"``, an account without a path is
    ``"<label>"`` and a message with neither is ``""``.
    """
    if mailbox is None:  # pragma: no cover - defensive, the backend maps every row
        return ""
    label = _account_label(accounts, mailbox)
    path = str(mailbox["path"] or "")
    return "/".join(part for part in (label, path) if part)


def _account_label(
    accounts: "dict[str, AccountRow]", mailbox: "MailboxRow | None"
) -> str:
    """Label of the account of a mailbox, or its uuid (``""`` without a mailbox)."""
    if mailbox is None:  # pragma: no cover - defensive, the backend maps every row
        return ""
    return str(_account_payload(accounts, mailbox["account_uuid"])["label"])


def _account_payload(accounts: "dict[str, AccountRow]", uuid: str) -> dict:
    account_uuid = str(uuid or "")
    entry = accounts.get(account_uuid) if account_uuid else None
    if entry is not None:
        return {
            "uuid": account_uuid,
            "label": str(entry["label"] or account_uuid),
            "email": entry["email"],
        }
    return {"uuid": account_uuid, "label": account_uuid, "email": None}


def _store_excluded_warning(entry: dict) -> str:
    """``W_STORE_EXCLUDED: <label> at <path> is excluded: <reason>`` (no `` at`` without path)."""
    return f"W_STORE_EXCLUDED: {_store_where(entry)} is excluded: {entry.get('reason')}"


def _store_where(entry: dict) -> str:
    """``<label> at <path>`` of an excluded store, or just ``<label>`` when it has no path."""
    where = str(entry.get("label") or "")
    if entry.get("path"):
        where += f" at {entry['path']}"
    return where


def _labels_warnings(backend: "MailBackend") -> list[str]:
    """``W_ACCOUNT_LABELS_UNAVAILABLE`` for data commands."""
    return [] if backend.labels_available else [LABELS_UNAVAILABLE_WARNING]


# --------------------------------------------------------------------------- #
# Bodies
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class _LoadedBody:
    """Body of one message as read by the core.

    ``headers`` and ``attachments`` are filled by the full ``load_body``
    (``show``); the body-only loader leaves them empty. ``hidden_chars`` counts
    the text omitted from an HTML body, and ``authentication_results`` and
    ``reply_to`` carry the sender headers when the driver reads them (a driver
    or plugin without them leaves ``0``/``None``). ``warnings`` belongs to this
    message and the caller flattens the warnings of the page in message order.
    """

    text: str
    available: bool
    readable: bool
    partial: bool
    headers: dict
    attachments: tuple
    source: dict
    warnings: tuple[str, ...]
    hidden_chars: int = 0
    authentication_results: str | None = None
    reply_to: str | None = None
    quote_segments: tuple = ()
    reply_evidence: bool = False


def _load_body(
    backend: "MailBackend", row: dict, *, with_details: bool = False
) -> _LoadedBody:
    """Read the body of one message and keep its per-message warnings.

    ``with_details`` uses the full ``load_body`` (headers and attachment names,
    as ``show`` needs them); without it the body-only loader is used.
    """
    loader = backend.load_body if with_details else _body_loader(backend)
    return _received_body(loader(row))


def _received_body(loaded: "BodyRow") -> _LoadedBody:
    """Normalize the body row a driver returns into :class:`_LoadedBody`."""
    return _LoadedBody(
        text=loaded.get("body_text") or "",
        available=bool(loaded.get("available")),
        readable=bool(loaded.get("readable")),
        partial=bool(loaded.get("partial")),
        headers=dict(loaded.get("headers") or {}),
        attachments=tuple(loaded.get("attachments") or ()),
        source=dict(loaded.get("source") or {}),
        warnings=tuple(str(warning) for warning in (loaded.get("warnings") or ())),
        hidden_chars=int(loaded.get("hidden_chars") or 0),
        authentication_results=loaded.get("authentication_results"),
        reply_to=loaded.get("reply_to"),
        quote_segments=tuple(loaded.get("quote_segments") or ()),
        reply_evidence=bool(loaded.get("reply_evidence")),
    )


def _cached_body(row: dict) -> _LoadedBody:
    """Body of a row already read by the ``--text`` scan, without new warnings."""
    partial = bool(row.get("_body_partial", False))
    return _LoadedBody(
        text=str(row.get("_body_text") or ""),
        available=True,
        readable=True,
        partial=partial,
        headers={},
        attachments=(),
        source={"emlx_path": None, "partial": partial},
        warnings=(),
        hidden_chars=int(row.get("_body_hidden_chars") or 0),
        authentication_results=row.get("_body_authentication_results"),
        reply_to=row.get("_body_reply_to"),
        quote_segments=tuple(row.get("_body_quote_segments") or ()),
        reply_evidence=bool(row.get("_body_reply_evidence")),
    )


def _body_loader(backend: "MailBackend") -> Callable[[dict], "BodyRow"]:
    """``load_body``, or the backend's body-only ``load_snippet`` when it has one.

    ``search``/``new`` use only the body; ``show`` always calls ``load_body``
    (attachments and headers).
    """
    loader = getattr(backend, "load_snippet", None)
    return loader if callable(loader) else backend.load_body


#: Body of a message whose body was not read: no text, no headers, no warnings.
_EMPTY_BODY = _LoadedBody(
    text="",
    available=False,
    readable=False,
    partial=False,
    headers={},
    attachments=(),
    source={},
    warnings=(),
)


def _headers_body(backend: "MailBackend", row: dict) -> tuple[_LoadedBody, bool]:
    """Sender headers of one message read without its body.

    Uses the optional ``load_headers`` hook of a native driver; a driver that
    does not have it (any plugin) yields no sender headers. The returned flag
    tells whether the header block was read, so the caller can count it in
    ``messages_read``.
    """
    hook = getattr(backend, "load_headers", None)
    if not callable(hook):
        return _EMPTY_BODY, False
    loaded = hook(row)
    read = bool(loaded.get("read"))
    body = _LoadedBody(
        text="",
        available=False,
        readable=False,
        partial=False,
        headers=dict(loaded.get("headers") or {}),
        attachments=(),
        source={},
        warnings=(),
        authentication_results=loaded.get("authentication_results"),
        reply_to=loaded.get("reply_to"),
    )
    return body, read


def _body_snippet(body_text: str, url_mode: str) -> str:
    """One-line snippet of the body text, after rendering its URLs in ``url_mode``."""
    return output.make_snippet(_rendered_body(body_text, url_mode))


def _body_payload(
    body: "_LoadedBody",
    body_text: str,
    url_mode: str,
    quoted_chars: int = 0,
) -> dict:
    """The ``body`` object of the ``search``/``new`` row."""
    return {
        "available": body.available,
        "readable": body.readable,
        "partial": body.partial,
        "truncated": _snippet_truncated(body_text, url_mode),
        "quoted_chars": quoted_chars,
    }


def _snippet_truncated(body_text: str, url_mode: str) -> bool:
    """Whether the one-line body exceeds the snippet length after rendering URLs."""
    if not body_text:
        return False
    rendered = _rendered_body(body_text, url_mode)
    single_line = " ".join(rendered.split())
    return len(single_line) > output.SNIPPET_CHARS


def _show_headers(
    raw_headers: dict,
    row: dict,
    fields: _ContentFields,
    url_mode: str,
) -> dict[str, str]:
    """The six ``show.headers`` values sanitized and with their URLs rendered.

    A header value repeats the message text (a subject, a name or a
    ``Message-ID``) and is untrusted like it.
    """
    sender = _format_address(fields.sender_name, row.get("sender_address"))
    to_value = ", ".join(
        _format_address(entry.get("name"), entry.get("address"))
        for entry in fields.to_list
    )
    cc_value = ", ".join(
        _format_address(entry.get("name"), entry.get("address"))
        for entry in fields.cc_list
    )
    date_value = output.iso_timestamp(
        row.get("date_sent") or row.get("date_received")
    ) or ""
    headers = {
        "From": _header_lookup(raw_headers, "From") or sender,
        "To": _header_lookup(raw_headers, "To") or to_value,
        "Cc": _header_lookup(raw_headers, "Cc") or cc_value,
        "Subject": _header_lookup(raw_headers, "Subject") or fields.subject,
        "Date": _header_lookup(raw_headers, "Date") or date_value,
        "Message-ID": _header_lookup(raw_headers, "Message-ID")
        or str(row.get("message_id") or ""),
    }
    return {
        name: output.render_urls(output.sanitize_text(value), url_mode)
        for name, value in headers.items()
    }


def _header_lookup(headers: dict, name: str) -> str:
    wanted = name.lower()
    for key, value in headers.items():
        if str(key).strip().lower() == wanted:
            if value is None:
                return ""
            return str(value)
    return ""


def _format_address(name: str | None, address: str | None) -> str:
    clean_name = str(name or "").strip()
    clean_address = str(address or "").strip()
    if clean_name and clean_address:
        return f"{clean_name} <{clean_address}>"
    return clean_address or clean_name


# --------------------------------------------------------------------------- #
# ``new`` helpers
# --------------------------------------------------------------------------- #


def _new_result(
    started: float,
    warnings: Sequence[str],
    previous_payload: dict | None,
    current_payload: dict | None,
    *,
    candidates: int,
    messages_read: int,
) -> dict:
    return {
        "count": 0,
        "truncated": False,
        "hint": None,
        "messages": [],
        "scan": _scan_dict("metadata", candidates, messages_read, started),
        "cursor": {"previous": previous_payload, "current": current_payload},
        "warnings": list(warnings),
    }


def _cursor_payload(cursor: Cursor | None) -> dict | None:
    if cursor is None:
        return None
    return {
        "last_date_received": int(cursor.last_date_received),
        "last_uid": cursor.last_uid,
        "lookback_seconds": int(cursor.lookback_seconds),
    }


# --------------------------------------------------------------------------- #
# Limits, patterns and small utilities
# --------------------------------------------------------------------------- #


def _search_limit(config: "Config", limit: int | None) -> int:
    raw = limit if limit is not None else getattr(config.search, "default_limit", 20)
    return _bounded_limit(raw, SEARCH_MAX_LIMIT, 20)


def _new_limit(config: "Config", limit: int | None) -> int:
    raw = limit if limit is not None else getattr(config.new, "default_limit", 100)
    return _bounded_limit(raw, NEW_MAX_LIMIT, 100)


def _bounded_limit(raw: Any, maximum: int, fallback: int) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = fallback
    return max(1, min(value, maximum))


def _effective_max_scan(config: "Config") -> int:
    try:
        value = int(getattr(config.search, "max_scan", 5000))
    except (TypeError, ValueError):  # pragma: no cover - validated by config
        return 5000
    return max(1, min(value, MAX_SCAN_HARD_LIMIT))


def _filter_terms(values: Iterable[str], *, split: bool = False) -> tuple[str, ...]:
    """Turn filter values into comparable terms.

    Every value loses terminal escapes and invisible characters before it is
    used as a pattern, so a value copied from the output matches the message
    whose raw text carries those characters, and an empty value contributes
    no term. With ``split`` (``--subject`` and ``--not-subject``) each value
    is split on whitespace into AND terms, with or without wildcards. Without
    it (``--text``, ``--from``, ``--to``, ``--cc`` and ``--not-from``) the
    whole value is one pattern. Whether repeated values are ANDed or ORed is
    decided by the caller.
    """
    terms: list[str] = []
    for value in values or ():
        if value is None:
            continue
        text = output.sanitize_text(str(value)).strip()
        if not text:
            continue
        if split:
            terms.extend(part for part in text.split() if part)
        else:
            terms.append(text)
    return tuple(terms)


def _matches_all_terms(terms: Sequence[str], text: str) -> bool:
    return all(matches(term, text) for term in terms)


def _not_subject_groups(values: Iterable[str]) -> tuple[tuple[str, ...], ...]:
    """AND terms of every ``--not-subject`` value, each value kept apart.

    A repeated value adds its own group, so a row is dropped when it matches
    every term of any group. A value without terms contributes no group.
    """
    groups: list[tuple[str, ...]] = []
    for value in values or ():
        terms = _filter_terms((value,), split=True)
        if terms:
            groups.append(terms)
    return tuple(groups)


def _terms_match_any(terms: Sequence[str], texts: Sequence[str]) -> bool:
    pool = [text for text in texts if text is not None]
    if not pool:
        return False
    return all(any(matches(term, text) for text in pool) for term in terms)


def _sender_haystack(row: dict) -> str:
    return _format_address(row.get("sender_name"), row.get("sender_address"))


def _recipient_haystacks(
    recipients: dict[Any, dict[str, list[dict]]], uid: Any, kind: str
) -> list[str]:
    bucket = recipients.get(uid, {})
    return [
        _format_address(entry.get("name"), entry.get("address"))
        for entry in bucket.get(kind, [])
    ]


def _date_key(row: dict) -> int:
    value = row.get("date_received")
    return int(value) if value is not None else 0


def _delivered_rows(page: Sequence[dict], length: int, first_run: bool) -> list[dict]:
    """Rows a ``new`` response delivers: the newest ones on the first run."""
    if not length:
        return []
    return list(page[-length:] if first_run else page[:length])


def _retreat_to_second(page: Sequence[dict], length: int) -> int:
    """Move a cut that falls inside a second block back to that block's start.

    ``length`` is a prefix length of ``page``, whose rows come newest first.
    When the last delivered row and the first omitted row share the same
    ``date_received`` second, the cut moves to the first row of that second so
    that no message of a second is split between two pages. When that would
    leave no row, the whole block of the first second of the page is delivered
    instead, even if it exceeds ``--max-bytes``. Rows with a null
    ``date_received`` are cut row by row.
    """
    if not 0 < length < len(page):
        return length
    last = page[length - 1]
    following = page[length]
    if last.get("date_received") is None or following.get("date_received") is None:
        return length
    second = _date_key(last)
    if _date_key(following) != second:
        return length
    start = length - 1
    while (
        start > 0
        and page[start - 1].get("date_received") is not None
        and _date_key(page[start - 1]) == second
    ):
        start -= 1
    if start > 0:
        return start
    end = length
    while (
        end < len(page)
        and page[end].get("date_received") is not None
        and _date_key(page[end]) == second
    ):
        end += 1
    return end


def _driver(backend: "MailBackend") -> str:
    """Driver name of a backend (``driver`` in protocol v1)."""
    return str(getattr(backend, "driver", "") or "")


def _prefixed_uid(backend: "MailBackend", uid: Any) -> str:
    """``"<driver>:<native_id>"`` of a native uid.

    The core is the only place that builds the emitted uid; the adapters keep
    exchanging their native uid (``int`` on Apple Mail, upper-case hex on Outlook).
    """
    try:
        return uid_module.format_uid(_driver(backend), str(uid))
    except MailqueryError:  # pragma: no cover - adapters always emit valid native ids
        return str(uid)


def _native_order_key(backend: "MailBackend", row: dict) -> int | str:
    """Typed native order key of a row.

    The driver reports ``native_order_key`` as a string; the core compares it as
    an integer when the capability ``native_order`` is ``numeric`` (Apple Mail)
    and as text otherwise (Outlook and plugins). The uid is never compared as text.
    """
    raw = str(row.get("native_order_key", ""))
    if str(getattr(backend, "native_order", "text")) == "numeric":
        try:
            return int(raw)
        except (TypeError, ValueError):  # pragma: no cover - the contract fixes the shape
            return 0
    return raw


def _ordered(
    rows: Sequence[dict], backend: "MailBackend", *, descending: bool
) -> list[dict]:
    """Sort rows in the driver's total order.

    ``descending`` is ``search``/``show`` (``date DESC, driver ASC, key DESC``);
    ``ascending`` is ``new`` (``date ASC, driver ASC, key ASC``). Three stable
    sorts keep the two directions without needing an invertible text key.
    """
    ordered = list(rows)
    ordered.sort(key=lambda row: _native_order_key(backend, row), reverse=descending)
    driver = _driver(backend)
    ordered.sort(key=lambda _row: driver)
    ordered.sort(key=_date_key, reverse=descending)
    return ordered


def _fold(text: str) -> str:
    """Normalize text for accent- and case-insensitive matching."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return without_marks.casefold()


def _local_midnight(reference: datetime) -> datetime:
    return reference.replace(hour=0, minute=0, second=0, microsecond=0)


def _parse_iso_datetime(text: str) -> datetime | None:
    candidate = text.strip()
    if not candidate:
        return None
    if candidate.endswith(("Z", "z")):
        candidate = candidate[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(candidate)
    except ValueError:
        return None


def _scan_dict(
    mode: str, candidates: int, messages_read: int, started: float
) -> dict:
    return {
        "mode": mode,
        "candidates": int(candidates),
        "messages_read": int(messages_read),
        "duration_ms": int(round((time.perf_counter() - started) * 1000)),
    }


def _empty_search_result(
    mode: str, started: float, warnings: Sequence[str], hint: str | None
) -> dict:
    return {
        "count": 0,
        "truncated": False,
        "hint": hint,
        "messages": [],
        "scan": _scan_dict(mode, 0, 0, started),
        "warnings": list(warnings),
    }


def _no_results_hint(accounts: int, folders: int) -> str | None:
    """``hint`` of a ``search`` without results (``null`` when no account is read).

    Names the folders and accounts searched, without folder or account names,
    and points to the commands that widen the scope. It is built from the
    already resolved scope, so it never calls a driver.
    """
    if not accounts:
        return None
    return (
        f"no messages matched in {folders} folder(s) of {accounts} account(s); "
        'run "mailquery mailboxes" to see other folders, or add --include-mailbox'
    )


def _results_bytes_warning(remaining: int) -> str:
    """``W_RESULTS_TRUNCATED`` of a response cut by ``--max-bytes``."""
    return f"W_RESULTS_TRUNCATED: {remaining} more message(s) omitted by --max-bytes"


def _groups_bytes_warning(remaining: int) -> str:
    """``W_RESULTS_TRUNCATED`` of a grouped response cut by ``--max-bytes``."""
    return f"W_RESULTS_TRUNCATED: {remaining} more group(s) omitted by --max-bytes"


def _search_bytes_hint(row: dict) -> str:
    """Hint of a ``search`` response cut by ``--max-bytes``."""
    timestamp = output.iso_timestamp(row.get("date_received"))
    if timestamp is None:
        return "raise --max-bytes, reduce --fields or narrow the filters"
    return (
        f"pass --until {timestamp} to continue, or raise --max-bytes / "
        "narrow the filters"
    )


def _new_bytes_hint() -> str:
    """Hint of a ``new`` response cut by ``--max-bytes``."""
    return (
        "raise --max-bytes, reduce --fields or process the mail across several "
        "runs"
    )


def _groups_bytes_hint(remaining: int) -> str:
    """Hint of a grouped response cut by ``--max-bytes``."""
    return (
        f"{remaining} more group(s) omitted by --max-bytes; lower --limit, "
        "reduce --fields, raise --max-bytes or refine the filters"
    )


def _envelope_size(
    command: str,
    payload: dict,
    *,
    compact: bool,
    generated_at: str | None,
) -> int:
    """UTF-8 size in bytes of the definitive response of one command payload."""
    return output.json_utf8_size(
        output.build_success_envelope(command, payload, generated_at=generated_at),
        compact=compact,
    )


def _max_bytes_length(
    length: int,
    build: Callable[[int], dict],
    *,
    command: str,
    compact: bool,
    generated_at: str | None,
    max_bytes: int,
) -> int:
    """Largest prefix or suffix length that fits in ``max_bytes``, at least one.

    ``build`` returns the payload of the response that would deliver the first
    (or last) ``length`` items. A response always delivers at least one item.
    """
    for candidate in range(length, 0, -1):
        if (
            _envelope_size(
                command,
                build(candidate),
                compact=compact,
                generated_at=generated_at,
            )
            <= max_bytes
        ):
            return candidate
    return 1


def _truncated_warning(remaining: int) -> str:
    return (
        f"W_RESULTS_TRUNCATED: {remaining} more messages match; refine the "
        "filters or raise --limit"
    )


def _search_hint(truncated: bool) -> str | None:
    if not truncated:
        return None
    return f"refine the filters or raise --limit (max {SEARCH_MAX_LIMIT})"


def _new_hint(truncated: bool) -> str | None:
    if not truncated:
        return None
    return f"raise --limit (max {NEW_MAX_LIMIT}) or process the mail across several runs"


def _bad_time(value: Any) -> MailqueryError:
    from mailquery.errors import bad_time

    return bad_time("" if value is None else value)


def _excluded_store_error(uid: Any, entry: dict) -> MailqueryError:
    """``E_ACCOUNT_NOT_IN_SCOPE`` for a uid of an excluded store."""
    where = _store_where(entry)
    return MailqueryError(
        "E_ACCOUNT_NOT_IN_SCOPE",
        f"message uid {uid} belongs to {where}, which is excluded: {entry.get('reason')}",
        "excluded stores are never read; see excluded_stores in `mailquery mailboxes` "
        "for the reason",
        f"the message belongs to an excluded store: {entry.get('reason')}",
    )


def _message_not_found(uid: Any, hint: str | None = None) -> MailqueryError:
    """``E_USAGE`` for a uid ``show`` cannot find; ``hint`` overrides the Apple Mail one."""
    from mailquery.errors import usage_error

    return usage_error(
        f"message uid {uid!r} was not found",
        hint
        or "run `mailquery search` to find the uid; deleted messages and orphan "
        ".emlx files are not shown",
        "message uid was not found",
    )


