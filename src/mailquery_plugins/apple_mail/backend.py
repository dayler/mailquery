"""Apple Mail backend: read-only plugin over the Envelope Index and ``.emlx`` files.

It imports only the public plugin API and its sibling ``apple_mail`` modules,
and never opens the store or any ``.emlx`` for writing.
"""

from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, Sequence

from mailquery.plugins import (
    PLUGIN_API, AccountRow, AttachmentMetadataRow, BodyRow, Capabilities, HeaderRow,
    MailBackend, MailboxRow, MessageRow, PluginContext, PluginError, Reason,
)
from mailquery_plugins.apple_mail import emlx
from mailquery_plugins.apple_mail.accounts import W_ACCOUNT_LABELS_UNAVAILABLE, AccountLabels
from mailquery_plugins.apple_mail.store import detect_version, open_store, probe_envelope_index
from mailquery_plugins.apple_mail.store_query import _table_columns, run_query

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery_plugins.apple_mail.store import EnvelopeStore, Mailbox

BACKEND_NAME = "apple_mail"
_PLUGIN_CODE_UNSUPPORTED_OS = "E_APPLE_MAIL_UNSUPPORTED_OS"
_PLUGIN_CODE_PERMISSION = "E_APPLE_MAIL_STORE_PERMISSION"
_PLUGIN_CODE_BUSY = "E_APPLE_MAIL_STORE_BUSY"
_PLUGIN_CODE_NOT_FOUND = "E_APPLE_MAIL_STORE_NOT_FOUND"
_PLUGIN_CODE_SCHEMA = "E_APPLE_MAIL_SCHEMA_UNSUPPORTED"
_PLUGIN_CODE_INTERNAL = "E_APPLE_MAIL_STORE_INTERNAL"

# Pattern columns used by the feature-detected SELECT; the order is fixed.
_ROW_COLUMNS = (
    "uid", "global_message_id", "subject", "sender_name", "sender_address", "date_sent",
    "date_received", "mailbox_id", "read", "flagged", "size", "message_id",
    "has_attachments", "conversation_id",
)

_PLACEHOLDER_CHUNK = 500

# Apple Mail uids are plain integers.
_UID_PATTERN = re.compile(r"[+-]?[0-9]+")


class AppleMailBackend(MailBackend):
    """``MailBackend`` over the Apple Mail ``Envelope Index`` and ``.emlx`` files."""

    driver = BACKEND_NAME
    plugin_api = PLUGIN_API
    capabilities: Capabilities = {
        "network": False,
        "readonly": "structural",
        "body_local": True,
        "attachments": "local",
        "native_order": "numeric",
        "execution": "worker_thread",
        "accepts_uuid_prefix": True,
    }

    @classmethod
    def check_compatibility(cls) -> None:
        """Reject every operating system other than macOS."""
        if sys.platform != "darwin":
            raise PluginError(
                Reason.OS_INCOMPATIBLE, hint="Apple Mail is available on macOS only",
                detail=f"unsupported operating system: {sys.platform}",
                log_message="Apple Mail plugin requires macOS",
                plugin_code=_PLUGIN_CODE_UNSUPPORTED_OS,
            )

    def __init__(
        self,
        context: PluginContext | None = None,
        *,
        store: "EnvelopeStore | None" = None,
        labels: AccountLabels | None = None,
        mail_root: Path | None = None,
        accounts_db: Path | None = None,
        tmp_root: Path | None = None,
    ) -> None:
        self._context = context
        self._store = store
        self._labels = labels
        self._mail_root = Path(mail_root) if mail_root is not None else None
        self._accounts_db = Path(accounts_db) if accounts_db is not None else None
        resolved_tmp = tmp_root if tmp_root is not None else (
            context.tmp_dir if context is not None else None
        )
        self._tmp_root = Path(resolved_tmp) if resolved_tmp is not None else None
        self._tables: frozenset[str] | None = None
        self._labels_warning_emitted = False

    @property
    def store(self) -> "EnvelopeStore":
        """The read-only :class:`EnvelopeStore` (opened on first use)."""
        if self._store is None:
            self._store = open_store(mail_root=self._mail_root, tmp_root=self._tmp_root)
        return self._store

    @property
    def labels(self) -> AccountLabels:
        """The account label resolver (created on first use)."""
        if self._labels is None:
            self._labels = AccountLabels(self._accounts_db, tmp_dir=self._tmp_root)
        return self._labels

    @property
    def connection(self) -> sqlite3.Connection:
        """The read-only connection owned by the store (read on every use)."""
        return _sql_connection(self.store)

    @property
    def tables(self) -> frozenset[str]:
        """Tables present in the Envelope Index (feature detection, cached)."""
        if self._tables is None:
            try:
                rows = run_query(self.connection, "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")
            except sqlite3.Error:
                rows = ()
            self._tables = frozenset(str(row[0]) for row in rows)
        return self._tables

    def describe(self) -> dict[str, Any]:
        """Version and strategy data for the connection log line and ``doctor``."""
        store = self.store
        version = getattr(store, "version", None)
        fingerprint = store.fingerprint()
        schema_ok = all(fingerprint.values()) if isinstance(fingerprint, dict) else True
        return {
            "backend": BACKEND_NAME,
            "version": getattr(version, "version", "-") if version is not None else "-",
            "mail_root": str(getattr(version, "mail_root", "")) if version is not None else "",
            "strategy": getattr(store, "strategy", "-"),
            "schema_ok": schema_ok,
        }

    def accounts(self) -> list[AccountRow]:
        """Accounts of the labels database, then the store-only accounts."""
        self._warn_labels_unavailable()
        store_accounts: dict[str, str] = {}
        for mailbox in self.store.mailboxes:
            if mailbox.account_uuid and mailbox.account_uuid not in store_accounts:
                store_accounts[mailbox.account_uuid] = mailbox.account_kind
        rows: list[AccountRow] = []
        labelled: set[str] = set()
        for entry in self.labels.all():
            if entry.uuid in labelled:
                continue
            labelled.add(entry.uuid)
            rows.append({
                "uuid": entry.uuid, "label": entry.label or entry.uuid,
                "email": entry.email, "local": bool(entry.local),
            })
        for uuid, kind in store_accounts.items():
            if uuid in labelled:
                continue
            # ``get`` also matches case variants of the uuid.
            entry = self.labels.get(uuid)
            rows.append({
                "uuid": uuid,
                "label": (entry.label or uuid) if entry is not None else uuid,
                "email": entry.email if entry is not None else None,
                "local": bool(entry.local) if entry is not None else kind == "local",
            })
        return rows

    def _warn_labels_unavailable(self) -> None:
        """Emit the session warning once when the accounts database cannot be read."""
        if self._labels_warning_emitted:
            return
        self._labels_warning_emitted = True
        warning = self.labels.unavailable_warning()
        if warning is None or self._context is None:
            return
        detail = warning.split(": ", 1)
        self._context.emit_warning(W_ACCOUNT_LABELS_UNAVAILABLE, detail[1] if len(detail) > 1 else "")

    def mailboxes(self) -> list[MailboxRow]:
        """Every folder with its counters recalculated from the store."""
        return [_mailbox_row(mailbox) for mailbox in self.store.mailboxes_with_counters()]

    def mailboxes_without_counters(self, account_uuids: Sequence[str] | None = None) -> list[MailboxRow]:
        """Every folder with ``total``/``unread`` as ``None``, optionally filtered."""
        mailboxes = self.store.mailboxes
        if account_uuids is not None:
            wanted = {str(uuid).casefold() for uuid in account_uuids if uuid}
            mailboxes = tuple(
                mailbox for mailbox in mailboxes if mailbox.account_uuid.casefold() in wanted
            )
        return [_mailbox_row(mailbox) for mailbox in mailboxes]

    def resolve_mailbox(self, account_uuid: str, ref: str) -> MailboxRow | None:
        """Folder for ``ref`` in the account, or ``None``."""
        mailbox = self.store.resolve_mailbox(account_uuid, ref)
        return _mailbox_row(mailbox) if mailbox is not None else None

    def query(
        self,
        mailbox_ids: Sequence[Any],
        since: float | None = None,
        until: float | None = None,
        unread: bool = False,
        flagged: bool = False,
        has_attachments: bool = False,
        order: str = "desc",
    ) -> list[MessageRow]:
        """Metadata rows of the requested mailboxes and filters."""
        return _fetch_rows(
            self.connection, self.tables, mailbox_ids, since=since, until=until,
            unread=unread, flagged=flagged, has_attachments=has_attachments, order=order,
        )

    def membership(self, uids: Sequence[Any]) -> dict[Any, set[Any]]:
        """Label memberships per uid (Gmail labels); the physical folder is in the row."""
        return _fetch_label_mailboxes(self.connection, self.tables, uids)

    def duplicate_counts(self, mailbox_ids: Sequence[Any]) -> dict[Any, int]:
        """Count, in the scope, the copies of each global message key."""
        return _fetch_duplicate_counts(self.connection, self.tables, mailbox_ids)

    def recipients(self, uids: Sequence[Any]) -> dict[Any, Any]:
        """Recipients (to/cc) per uid, keyed as the requested uid values."""
        fetched = _fetch_recipients(self.connection, self.tables, uids)
        return {uid: fetched.get(int(uid), {"to": [], "cc": []}) for uid in uids}

    def attachment_names(self, uid: Any) -> list[str]:
        """Attachment names stored in the Envelope Index for one message."""
        return _fetch_attachment_names(self.connection, self.tables, _native_uid(uid))

    def find_message(self, uid: Any) -> tuple[MessageRow, MailboxRow | None] | None:
        """Message row and its folder, or ``None``."""
        rows = _fetch_rows(self.connection, self.tables, (), uid=int(uid))
        if not rows:
            return None
        row = rows[0]
        mailbox = self._physical_mailbox(row)
        return row, (_mailbox_row(mailbox) if mailbox is not None else None)

    def load_body(self, row: MessageRow) -> BodyRow:
        """Parse the ``.emlx`` of the message's physical folder (never downloads)."""
        parsed, path, warnings = _load_emlx(
            self.store, self._physical_mailbox(row), int(row["uid"])
        )
        if parsed is None:
            return _missing_body(path, warnings)
        partial = bool(parsed.partial)
        readable = bool(parsed.readable)
        return {
            "available": bool(parsed.available), "readable": readable, "partial": partial,
            "headers": dict(parsed.headers or {}), "body_text": parsed.body_text or "",
            "body_html": parsed.body_html,
            "attachments": (
                [{"name": str(name)} for name in getattr(parsed, "attachments", ()) or ()]
                if readable else []
            ),
            "source": {"location": str(path), "partial": partial}, "warnings": warnings,
            "authentication_results": parsed.authentication_results, "reply_to": parsed.reply_to,
            "reply_evidence": bool(parsed.reply_evidence),
        }

    def load_headers(self, row: MessageRow) -> HeaderRow | None:
        """Read only the header block of the message's ``.emlx``, or ``None``."""
        mailbox = self._physical_mailbox(row)
        if mailbox is None:
            return None
        try:
            path = emlx.resolve_path(self.store, mailbox, int(row["uid"]))
        except Exception:
            return None
        if path is None:
            return None
        parsed = emlx.parse_emlx_headers(path)
        return {
            "headers": dict(parsed.headers),
            "authentication_results": parsed.authentication_results,
            "reply_to": parsed.reply_to, "read": bool(parsed.read),
        }

    def attachments(self, uid: Any) -> list[AttachmentMetadataRow]:
        """Ordered attachment metadata of one message (S/MIME raises)."""
        native_uid = _native_uid(uid)
        found = self.find_message(native_uid)
        if found is None:
            return []
        row, _mailbox = found
        path = _emlx_path(self.store, self._physical_mailbox(row), native_uid)
        if path is None:
            return _stored_attachment_rows(self.connection, self.tables, native_uid)
        parsed = emlx.parse_attachments(path, native_uid=native_uid)
        if parsed.smime is not None:
            raise _smime_unreadable()
        if not parsed.readable:
            return _stored_attachment_rows(self.connection, self.tables, native_uid)
        return [
            {
                "index": item.index, "name": item.name, "size_bytes": item.size_bytes,
                "native_order_key": item.native_order_key,
                "unavailable_reason": item.unavailable_reason,
            }
            for item in parsed.items
        ]

    def attachment_stream(self, uid: Any, index: int) -> Iterable[bytes]:
        """Decoded bytes of attachment ``index`` of one message."""
        native_uid = _native_uid(uid)
        found = self.find_message(native_uid)
        if found is None:
            raise emlx.AttachmentReadError("not_local", "the message does not exist")
        row, _mailbox = found
        path = _emlx_path(self.store, self._physical_mailbox(row), native_uid)
        if path is None:
            raise emlx.AttachmentReadError("not_local", "the .emlx file is missing")
        yield from emlx.attachment_stream(path, int(index), native_uid=native_uid)

    @staticmethod
    def parse_native_id(native_id: str) -> int:
        """Validate the native part of a prefixed uid: an integer."""
        if not isinstance(native_id, str) or _UID_PATTERN.fullmatch(native_id) is None:
            raise PluginError(
                Reason.INVALID_UID,
                hint="Apple Mail uids are integers; run `mailquery search` to find the uid",
                detail="expected an integer", log_message="invalid Apple Mail uid",
            )
        return int(native_id)

    def doctor_checks(self) -> list[dict[str, Any]]:
        """``store``, ``envelope_index``, ``schema``, ``readonly_strategy``, ``accounts_db``."""
        checks: list[dict[str, Any]] = []

        def record(name: str, ok: bool, detail: str) -> None:
            checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})

        mail_root = self._mail_root
        if mail_root is None and self._store is not None:
            mail_root = getattr(getattr(self._store, "version", None), "mail_root", None)
        version = None
        try:
            version = detect_version(mail_root)
            record("store", True, f"{version.version} at {version.mail_root}")
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            record("store", False, _error_detail(exc))
        if version is None:
            record("envelope_index", False, "not evaluated: store failed")
        else:
            try:
                probe_envelope_index(version, tmp_root=self._tmp_root)
                record("envelope_index", True, str(version.envelope_index))
            except Exception as exc:  # noqa: BLE001 - diagnostics only
                version = None
                record("envelope_index", False, _error_detail(exc))
        if version is None:
            record("schema", False, "not evaluated: envelope_index failed")
            record("readonly_strategy", False, "not evaluated: envelope_index failed")
        else:
            self._record_schema_checks(record, mail_root, version)
        self._record_accounts_check(record)
        return checks

    def _record_schema_checks(self, record: Any, mail_root: Path | None, version: Any) -> None:
        """Record the ``schema`` and ``readonly_strategy`` checks of the open store."""
        store = None
        open_error: Exception | None = None
        try:
            store = open_store(mail_root=mail_root, tmp_root=self._tmp_root)
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            open_error = exc
        if store is None:
            detail = _error_detail(open_error) if open_error else "store is not open"
            record("schema", False, detail)
            record("readonly_strategy", False, detail)
            return
        try:
            missing = [table for table, present in store.fingerprint().items() if not present]
            if missing:
                record("schema", False, f"missing tables: {', '.join(missing)}")
            else:
                record("schema", True, "all required tables present")
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            record("schema", False, _error_detail(exc))
        strategy = getattr(store, "strategy", None)
        if not strategy:
            try:
                strategy = "live_ro" if Path(f"{version.envelope_index}-shm").exists() else "copy_ro"
            except Exception:  # pragma: no cover - defensive
                strategy = "unknown"
        record(
            "readonly_strategy", True,
            f"{strategy}: Envelope Index opened read-only (mode=ro, query_only=ON)",
        )
        try:
            store.close()
        except Exception:  # noqa: BLE001 - best effort
            pass

    def _record_accounts_check(self, record: Any) -> None:
        """Record the ``accounts_db`` check of the labels resolver."""
        try:
            labels = self._labels or AccountLabels(self._accounts_db, tmp_dir=self._tmp_root)
            if labels.available:
                record("accounts_db", True, f"{len(labels.all())} account label(s) available")
            else:
                record("accounts_db", False, "Accounts4.sqlite unavailable; only UUID account identifiers work")
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            record("accounts_db", False, _error_detail(exc))

    def close(self) -> None:
        """Close the store's SQLite connection (and its temporary copy)."""
        if self._store is not None:
            self._store.close()

    def _physical_mailbox(self, row: MessageRow) -> "Mailbox | None":
        """The store mailbox whose rowid matches the row's physical mailbox."""
        wanted = int(row["mailbox_id"])
        for candidate in self.store.mailboxes:
            if candidate.rowid == wanted:
                return candidate
        return None


def _mailbox_row(mailbox: "Mailbox") -> MailboxRow:
    """Common-model row of one store mailbox."""
    total, unread = mailbox.message_count, mailbox.unread_count
    return {
        "id": mailbox.rowid, "account_uuid": mailbox.account_uuid,
        "name": mailbox.name, "path": mailbox.path, "url": mailbox.url,
        "is_inbox": bool(mailbox.is_inbox), "is_aggregate": bool(mailbox.is_aggregate),
        "total": int(total) if total is not None else None, "unread": int(unread) if unread is not None else None,
    }


def _error_detail(exc: BaseException | None) -> str:
    """One-line ``doctor`` detail of a plugin or store exception."""
    if exc is None:
        return "unknown error"
    if isinstance(exc, PluginError):
        reason = exc.reason.value if isinstance(exc.reason, Reason) else str(exc.reason)
        text = exc.detail or exc.hint or exc.log_message or reason
        return f"{reason}: {text}"
    text = str(exc).strip()
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def _sql_connection(store: "EnvelopeStore") -> sqlite3.Connection:
    """Return the read-only connection owned by the store."""
    connection = getattr(store, "connection", None)
    if connection is None:
        raise PluginError(
            Reason.UNREADABLE,
            hint="run `mailquery doctor` and reinstall the plugin",
            detail="the mail store does not expose a SQLite connection",
            log_message="the mail store does not expose a SQLite connection",
            plugin_code=_PLUGIN_CODE_INTERNAL,
        )
    return connection


def _scope_predicate(mailbox_ids: Iterable[int], tables: frozenset[str], alias: str = "m") -> tuple[str, list[Any]]:
    """Return the scope ``WHERE`` fragment: direct mailbox or label membership."""
    ids = list(dict.fromkeys(int(rowid) for rowid in mailbox_ids))
    if not ids:
        return "", []
    placeholders = ", ".join("?" for _ in ids)
    clause = f"({alias}.mailbox IN ({placeholders})"
    params: list[Any] = list(ids)
    if "labels" in tables:
        clause += (
            f" OR EXISTS (SELECT 1 FROM labels l WHERE l.message_id = {alias}.ROWID"
            f" AND l.mailbox_id IN ({placeholders}))"
        )
        params.extend(ids)
    return clause + ")", params


def _select_sql(tables: frozenset[str], *, conversation_column: bool = False) -> str:
    """Build the feature-detected metadata SELECT (columns in ``_ROW_COLUMNS``)."""
    joins: list[str] = []
    subject = "COALESCE(sub.subject, '')"
    if "subjects" in tables:
        joins.append("LEFT JOIN subjects sub ON sub.ROWID = m.subject")
    else:
        subject = "''"
    sender_name = "COALESCE(sender.comment, '')"
    sender_address = "COALESCE(sender.address, '')"
    if "addresses" in tables:
        joins.append("LEFT JOIN addresses sender ON sender.ROWID = m.sender")
    else:
        sender_name = sender_address = "''"
    message_id = (
        "COALESCE((SELECT mgd.message_id_header FROM message_global_data "
        "mgd WHERE mgd.ROWID = m.global_message_id LIMIT 1), '')"
        if "message_global_data" in tables else "''"
    )
    has_attachments = (
        "EXISTS (SELECT 1 FROM attachments att WHERE att.message = m.ROWID)"
        if "attachments" in tables else "0"
    )
    columns = ",\n       ".join((
        "m.ROWID", "COALESCE(m.global_message_id, 0)", subject, sender_name,
        sender_address, "m.date_sent", "m.date_received", "m.mailbox",
        "COALESCE(m.read, 0)", "COALESCE(m.flagged, 0)", "COALESCE(m.size, 0)",
        message_id, has_attachments,
        "m.conversation_id" if conversation_column else "NULL",
    ))
    return f"SELECT {columns}\nFROM messages m\n{' '.join(joins)}"


def _fetch_rows(
    connection: sqlite3.Connection,
    tables: frozenset[str],
    mailbox_ids: Sequence[int],
    *,
    since: float | None = None,
    until: float | None = None,
    unread: bool = False,
    flagged: bool = False,
    has_attachments: bool = False,
    order: str = "desc",
    uid: int | None = None,
) -> list[dict]:
    """Execute the metadata query and return plain row dictionaries."""
    where: list[str] = ["m.deleted = 0"]
    params: list[Any] = []
    if uid is not None:
        where.append("m.ROWID = ?")
        params.append(int(uid))
    else:
        scope_sql, scope_params = _scope_predicate(mailbox_ids, tables)
        if not scope_sql:
            return []
        where.append(scope_sql)
        params.extend(scope_params)
    if since is not None:
        where.append("m.date_received IS NOT NULL AND m.date_received >= ?")
        params.append(float(since))
    if until is not None:
        where.append("m.date_received IS NOT NULL AND m.date_received < ?")
        params.append(float(until))
    if unread:
        where.append("COALESCE(m.read, 0) = 0")
    if flagged:
        where.append("COALESCE(m.flagged, 0) = 1")
    if has_attachments:
        if "attachments" not in tables:  # pragma: no cover - schema validated
            return []
        where.append("EXISTS (SELECT 1 FROM attachments att2 WHERE att2.message = m.ROWID)")
    order_sql = "m.date_received DESC, m.ROWID DESC" if order == "desc" else "m.date_received ASC, m.ROWID ASC"
    conversation_column = "conversation_id" in _table_columns(connection, "messages")
    sql = (
        f"{_select_sql(tables, conversation_column=conversation_column)}\n"
        f"WHERE {' AND '.join(where)}\nORDER BY {order_sql}"
    )
    try:
        values = run_query(connection, sql, params)
    except sqlite3.Error as exc:
        raise _query_error(exc) from exc
    return [_row_dict(value) for value in values]


def _conversation_id(value: Any) -> str | None:
    """Native conversation id in decimal; ``NULL``, ``0`` and ``-1`` mean none."""
    try:
        number = int(value) if value is not None else 0
    except (TypeError, ValueError):
        return None
    if number in (0, -1):
        return None
    return str(number)


def _row_dict(values: Sequence[Any]) -> dict:
    """Common-model row from one feature-detected SELECT row."""
    data = dict(zip(_ROW_COLUMNS, values))
    uid = int(data["uid"])
    return {
        "uid": uid, "native_order_key": str(uid),
        "dedupe_key": int(data["global_message_id"] or 0),
        "subject": str(data["subject"] or ""),
        "sender_name": str(data["sender_name"] or ""),
        "sender_address": str(data["sender_address"] or ""),
        "date_sent": data["date_sent"], "date_received": data["date_received"],
        "mailbox_id": int(data["mailbox_id"] or 0),
        "read": int(data["read"] or 0), "flagged": int(data["flagged"] or 0),
        "size": int(data["size"] or 0), "message_id": str(data["message_id"] or ""),
        "has_attachments": bool(data["has_attachments"]),
        "conversation_id": _conversation_id(data.get("conversation_id")),
    }


def _fetch_recipients(
    connection: sqlite3.Connection, tables: frozenset[str], uids: Sequence[int]
) -> dict[int, dict[str, list[dict]]]:
    """Return ``{uid: {"to": [...], "cc": [...]}}`` for the requested uids."""
    if not uids or "recipients" not in tables or "addresses" not in tables:
        return {}
    unique = list(dict.fromkeys(int(uid) for uid in uids))
    result: dict[int, dict[str, list[dict]]] = {}
    for chunk in _chunks(unique, _PLACEHOLDER_CHUNK):
        placeholders = ", ".join("?" for _ in chunk)
        sql = (
            "SELECT r.message, r.type, COALESCE(a.address, ''), COALESCE(a.comment, '') "
            "FROM recipients r JOIN addresses a ON a.ROWID = r.address "
            f"WHERE r.message IN ({placeholders}) "
            "ORDER BY r.message, COALESCE(r.position, 0)"
        )
        try:
            rows = run_query(connection, sql, chunk)
        except sqlite3.Error as exc:  # pragma: no cover - schema validated
            raise _query_error(exc) from exc
        for message_uid, recipient_type, address, name in rows:
            bucket = result.setdefault(int(message_uid), {"to": [], "cc": []})
            entry = {"name": str(name or ""), "address": str(address or "")}
            kind = 0 if recipient_type is None else int(recipient_type)
            if kind == 1:
                bucket["cc"].append(entry)
            elif kind == 0:
                bucket["to"].append(entry)
    return result


def _fetch_attachment_names(connection: sqlite3.Connection, tables: frozenset[str], uid: int) -> list[str]:
    """Attachment names of one message stored in the Envelope Index."""
    if "attachments" not in tables:  # pragma: no cover - schema validated
        return []
    sql = "SELECT COALESCE(name, '') FROM attachments WHERE message = ? ORDER BY ROWID"
    try:
        rows = run_query(connection, sql, (int(uid),))
    except sqlite3.Error as exc:  # pragma: no cover - schema validated
        raise _query_error(exc) from exc
    return [str(row[0]) for row in rows if row[0]]


def _native_uid(uid: Any) -> int:
    """Native uid handed by the core (an ``int`` for Apple Mail)."""
    return uid if isinstance(uid, int) and not isinstance(uid, bool) else int(uid)


def _emlx_path(store: "EnvelopeStore", mailbox: "Mailbox | None", native_uid: int) -> Path | None:
    """``.emlx`` path of one message; resolution failures are a miss."""
    if mailbox is None:  # pragma: no cover - the store maps every message row
        return None
    try:
        return emlx.resolve_path(store, mailbox, native_uid)
    except Exception:  # noqa: BLE001 - an unreadable store path is not local
        return None


def _stored_attachment_rows(
    connection: sqlite3.Connection, tables: frozenset[str], native_uid: int
) -> list[dict[str, Any]]:
    """``Envelope Index`` attachment names when the body cannot be read."""
    names = _fetch_attachment_names(connection, tables, native_uid)
    return [
        {
            "index": index, "name": name, "size_bytes": None,
            "native_order_key": str(index), "unavailable_reason": "not_local",
        }
        for index, name in enumerate(names, start=1)
    ]


def _smime_unreadable() -> PluginError:
    """Plugin error for an S/MIME protected message."""
    return PluginError(
        Reason.SMIME, hint="S/MIME attachments cannot be extracted",
        log_message="message is S/MIME protected",
    )


def _fetch_label_mailboxes(
    connection: sqlite3.Connection, tables: frozenset[str], uids: Sequence[int]
) -> dict[int, set[int]]:
    """Return ``{message_uid: {mailbox_id, ...}}`` for the label memberships."""
    if not uids or "labels" not in tables:
        return {}
    unique = list(dict.fromkeys(int(uid) for uid in uids))
    result: dict[int, set[int]] = {}
    for chunk in _chunks(unique, _PLACEHOLDER_CHUNK):
        placeholders = ", ".join("?" for _ in chunk)
        sql = f"SELECT l.message_id, l.mailbox_id FROM labels l WHERE l.message_id IN ({placeholders})"
        try:
            rows = run_query(connection, sql, chunk)
        except sqlite3.Error as exc:  # pragma: no cover - schema validated
            raise _query_error(exc) from exc
        for message_uid, mailbox_id in rows:
            result.setdefault(int(message_uid), set()).add(int(mailbox_id))
    return result


def _fetch_duplicate_counts(
    connection: sqlite3.Connection,
    tables: frozenset[str],
    mailbox_ids: Iterable[int],
) -> dict[int, int]:
    """Count, in the scope, the copies of each ``global_message_id``."""
    clause, params = _scope_predicate(mailbox_ids, tables)
    if not clause:
        return {}
    sql = (
        "SELECT m.global_message_id, COUNT(*) FROM messages m "
        f"WHERE m.deleted = 0 AND {clause} GROUP BY m.global_message_id"
    )
    counts: dict[int, int] = {}
    try:
        rows = run_query(connection, sql, params)
    except sqlite3.Error as exc:  # pragma: no cover - schema validated
        raise _query_error(exc) from exc
    for global_id, count in rows:
        if global_id:
            counts[int(global_id)] = int(count)
    return counts


def _missing_body(path: Any, warnings: list[str]) -> BodyRow:
    """Body row of a message whose ``.emlx`` cannot be resolved or parsed."""
    partial = bool(path is not None and str(path).endswith(".partial.emlx"))
    return {
        "available": False, "readable": False, "partial": partial,
        "headers": {}, "body_text": "", "body_html": None, "attachments": [],
        "source": {"location": str(path) if path is not None else None, "partial": partial},
        "warnings": warnings, "authentication_results": None, "reply_to": None, "reply_evidence": False,
    }


def _load_emlx(store: "EnvelopeStore", mailbox: "Mailbox | None", uid: int) -> tuple[Any, Any, list[str]]:
    """Resolve and parse one ``.emlx``, turning failures into warnings."""
    warnings: list[str] = []
    label = f"{BACKEND_NAME}:{uid}"
    if mailbox is None:  # pragma: no cover - defensive, the store maps every row
        warnings.append(f"W_BODY_UNREADABLE: no mailbox information for uid {label}")
        return None, None, warnings
    try:
        path = emlx.resolve_path(store, mailbox, uid)
    except Exception as exc:
        warnings.append(
            f"W_BODY_UNREADABLE: cannot resolve the .emlx path for uid {label} "
            f"({type(exc).__name__})"
        )
        return None, None, warnings
    if path is None:
        warnings.append(f"W_EMLX_MISSING: no .emlx file for uid {label}")
        return None, None, warnings
    try:
        parsed = emlx.parse_emlx(path)
    except Exception as exc:
        warnings.append(
            f"W_BODY_UNREADABLE: cannot read the .emlx for uid {label} "
            f"({type(exc).__name__})"
        )
        return None, path, warnings
    for warning in getattr(parsed, "warnings", ()) or ():
        if warning:
            warnings.append(str(warning))
    if not bool(getattr(parsed, "available", True)) and not _has_warning(
        warnings, emlx.W_BODY_UNREADABLE, emlx.W_EMLX_MISSING
    ):
        warnings.append(f"W_BODY_UNREADABLE: the .emlx for uid {label} is not available")
    if not bool(getattr(parsed, "readable", True)) and not _has_warning(
        warnings, emlx.W_EMLX_CORRUPT, emlx.W_BODY_UNREADABLE
    ):
        warnings.append(f"W_EMLX_CORRUPT: the .emlx for uid {label} could not be parsed")
    return parsed, path, warnings


def _chunks(items: Sequence[Any], size: int) -> Iterable[Sequence[Any]]:
    """Split ``items`` into consecutive slices of at most ``size`` elements."""
    for start in range(0, len(items), size):
        yield items[start : start + size]


def _has_warning(warnings: Sequence[str], *codes: str) -> bool:
    """Whether any warning starts with one of the given codes."""
    return any(
        any(str(warning).startswith(code) for code in codes) for warning in warnings
    )


def _query_error(exc: sqlite3.Error) -> PluginError:
    """Plugin error for a failed metadata query: busy or unreadable store."""
    message = str(exc).lower()
    if "locked" in message or "busy" in message:
        return PluginError(
            Reason.BUSY,
            hint="retry the command (the harness should only retry exit code 5)",
            detail="the Envelope Index is locked by another process",
            log_message="the Envelope Index is locked",
            plugin_code=_PLUGIN_CODE_BUSY,
        )
    return PluginError(
        Reason.UNREADABLE,
        hint="run `mailquery doctor` and check that the Mail store schema is supported",
        detail=f"the Envelope Index query failed: {exc}",
        log_message="the Envelope Index query failed",
        plugin_code=_PLUGIN_CODE_INTERNAL,
    )
