"""Read-only SQLite helpers for the Apple Mail Envelope Index.

Opens the database in read-only URI mode with ``query_only`` enabled, retries a
locked database once, maps lock, permission, missing-store and schema failures
to plugin errors, and feature-detects the required schema columns.
"""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Sequence

from mailquery.plugins import PluginError, Reason

# Minimum column fingerprint required from each table. Keys are
# table names, values the columns that must exist for the schema to be usable.
REQUIRED_COLUMNS: dict[str, tuple[str, ...]] = {
    "messages": (
        "ROWID",
        "message_id",
        "global_message_id",
        "sender",
        "subject",
        "date_sent",
        "date_received",
        "mailbox",
        "flags",
        "read",
        "flagged",
        "deleted",
        "size",
    ),
    "subjects": ("ROWID", "subject"),
    "addresses": ("ROWID", "address", "comment"),
    "recipients": ("message", "address", "type", "position"),
    "mailboxes": ("ROWID", "url"),
    "labels": ("message_id", "mailbox_id"),
    "attachments": ("message", "name"),
    "message_global_data": ("ROWID", "message_id_header"),
}

# Connection strategies.
STRATEGY_LIVE = "live_ro"
STRATEGY_COPY = "copy_ro"

_RETRY_DELAY_SECONDS = 0.1

# Serializes the statements issued on connections shared by worker threads.
_QUERY_LOCK = threading.RLock()

# Plugin-owned codes appended to the mapped core error.
_PLUGIN_CODE_PERMISSION = "E_APPLE_MAIL_STORE_PERMISSION"
_PLUGIN_CODE_BUSY = "E_APPLE_MAIL_STORE_BUSY"
_PLUGIN_CODE_NOT_FOUND = "E_APPLE_MAIL_STORE_NOT_FOUND"
_PLUGIN_CODE_SCHEMA = "E_APPLE_MAIL_SCHEMA_UNSUPPORTED"
_PLUGIN_CODE_INTERNAL = "E_APPLE_MAIL_STORE_INTERNAL"

_BUSY_HINT = (
    "close Apple Mail or wait a moment and retry; mailquery "
    "never forces a lock on the live database"
)

_MAILBOX_COUNTERS_QUERY = """
    WITH memberships AS (
        SELECT m.mailbox AS mailbox_id, m.ROWID AS message_rowid
        FROM messages AS m
        WHERE COALESCE(m.deleted, 0) = 0
        UNION
        SELECT l.mailbox_id AS mailbox_id, l.message_id AS message_rowid
        FROM labels AS l
        JOIN messages AS m ON m.ROWID = l.message_id
        WHERE COALESCE(m.deleted, 0) = 0
    )
    SELECT mb.ROWID AS rowid,
           COUNT(mem.message_rowid) AS message_count,
           COALESCE(
               SUM(
                   CASE
                       WHEN mem.message_rowid IS NOT NULL
                            AND COALESCE(msg.read, 0) = 0
                       THEN 1 ELSE 0
                   END
               ), 0
           ) AS unread_count
    FROM mailboxes AS mb
    LEFT JOIN memberships AS mem ON mem.mailbox_id = mb.ROWID
    LEFT JOIN messages AS msg ON msg.ROWID = mem.message_rowid
    GROUP BY mb.ROWID
"""


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #


def _permission_error(path: Path, action: str, detail: str = "") -> PluginError:
    """Plugin error for a store path that cannot be read, opened or created."""
    reason = detail or "permission denied"
    return PluginError(
        Reason.PERMISSION,
        hint="grant Full Disk Access to the app running mailquery "
        "(System Settings -> Privacy & Security -> Full Disk Access) and retry",
        detail=f"cannot {action} {path}: {reason}",
        log_message=f"cannot {action} a store path: permission denied",
        plugin_code=_PLUGIN_CODE_PERMISSION,
    )


def _store_not_found(
    message: str, hint: str, log_message: str | None = None
) -> PluginError:
    """Plugin error for a missing or unreadable Apple Mail store."""
    return PluginError(
        Reason.STORE_NOT_FOUND,
        hint=hint,
        detail=message,
        log_message=log_message or "Apple Mail store not found",
        plugin_code=_PLUGIN_CODE_NOT_FOUND,
    )


def _schema_unsupported(message: str, hint: str) -> PluginError:
    """Plugin error for an unsupported Envelope Index version or schema."""
    return PluginError(
        Reason.SCHEMA_UNSUPPORTED,
        hint=hint,
        detail=message,
        log_message="Apple Mail store schema is not supported",
        plugin_code=_PLUGIN_CODE_SCHEMA,
    )


def _busy_error(message: str) -> PluginError:
    """Plugin error for an Envelope Index locked by another process."""
    return PluginError(
        Reason.BUSY,
        hint=_BUSY_HINT,
        detail=message,
        log_message="the Envelope Index is locked",
        plugin_code=_PLUGIN_CODE_BUSY,
    )


def _internal_error(
    message: str, hint: str = "", log_message: str | None = None
) -> PluginError:
    """Plugin error for an unexpected store failure that is not a lock or permission."""
    return PluginError(
        Reason.UNREADABLE,
        hint=hint,
        detail=message,
        log_message=log_message or "Apple Mail store operation failed",
        plugin_code=_PLUGIN_CODE_INTERNAL,
    )


def _temporary_dir_inside_store_error(tmp_dir: Path) -> PluginError:
    """Plugin error for a temporary directory inside the Apple Mail store."""
    return PluginError(
        Reason.PERMISSION,
        hint="point the temporary directory to the app home (~/.mailquery/tmp)",
        detail=f"refusing to use {tmp_dir} as a temporary directory: "
        "it is inside the Apple Mail store",
        log_message="refusing to use a temporary directory inside the Apple Mail store",
        plugin_code=_PLUGIN_CODE_PERMISSION,
    )


# --------------------------------------------------------------------------- #
# Read-only SQLite connection helpers
# --------------------------------------------------------------------------- #


def _connect_readonly(path: Path) -> sqlite3.Connection:
    """Open ``path`` in SQLite read-only URI mode with ``query_only`` set."""
    uri = Path(path).expanduser().resolve().as_uri() + "?mode=ro"
    # The connection is read-only and every statement is serialized by
    # _QUERY_LOCK, so it may be used from each worker thread of the runtime.
    connection = sqlite3.connect(uri, uri=True, check_same_thread=False)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only=ON")
    except (sqlite3.Error, OSError):
        connection.close()
        raise
    return connection


def _is_busy(exc: sqlite3.Error) -> bool:
    """Return True when ``exc`` says the database is locked or busy."""
    text = str(exc).lower()
    return "locked" in text or "busy" in text


def run_query(
    connection: sqlite3.Connection,
    sql: str,
    params: Sequence[Any] = (),
    *,
    first: bool = False,
) -> Any:
    """Run a read query; a locked database is retried once after 100 ms.

    Returns ``fetchall()`` (or ``fetchone()`` with ``first``). A lock that
    persists raises ``PluginError`` with ``Reason.BUSY``; any other
    ``sqlite3`` error propagates.
    """
    with _QUERY_LOCK:
        for attempt in (1, 2):
            try:
                cursor = connection.execute(sql, params)
                return cursor.fetchone() if first else cursor.fetchall()
            except sqlite3.OperationalError as exc:
                if not _is_busy(exc):
                    raise
                if attempt == 1:
                    time.sleep(_RETRY_DELAY_SECONDS)
                    continue
                raise _busy_error("the Envelope Index is locked by another process") from exc
    raise _internal_error(  # pragma: no cover - the loop always returns/raises
        "the Envelope Index query failed", "retry the command"
    )


def _connect_with_retry(path: Path) -> sqlite3.Connection:
    """Open the database, retrying once after a short delay when locked."""
    for attempt in (1, 2):
        try:
            return _connect_readonly(path)
        except sqlite3.OperationalError as exc:
            locked = _is_busy(exc)
            if locked and attempt == 1:
                time.sleep(_RETRY_DELAY_SECONDS)
                continue
            if locked:
                raise _busy_error(f"the Envelope Index is locked: {path} ({exc})") from exc
            raise _store_not_found(
                f"cannot open the Envelope Index at {path}: {exc}",
                "check that the file is a readable SQLite database and that the "
                "app running mailquery has Full Disk Access",
                "cannot open the Envelope Index",
            ) from exc
        except sqlite3.Error as exc:
            raise _internal_error(
                f"cannot open Envelope Index at {path}: {exc}",
                "verify the file is a readable SQLite database",
                "cannot open the Envelope Index",
            ) from exc
        except OSError as exc:
            # macOS TCC (/Full Disk Access) can surface as a raw PermissionError
            # or OSError from sqlite3.connect(), not only as sqlite3.Error.
            raise _permission_error(path, "open", str(exc)) from exc
    raise _internal_error(  # pragma: no cover - the loop always returns/raises
        f"cannot open Envelope Index at {path}",
        "restart mailquery and retry",
        "cannot open the Envelope Index",
    )


# --------------------------------------------------------------------------- #
# Schema fingerprint and counters
# --------------------------------------------------------------------------- #


def _table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    quoted = table.replace('"', '""')
    with _QUERY_LOCK:
        try:
            rows = connection.execute(f'PRAGMA table_info("{quoted}")').fetchall()
        except sqlite3.Error:
            return set()
    return {str(row[1]) for row in rows}  # column name is field 1


def _schema_fingerprint(connection: sqlite3.Connection) -> dict[str, bool]:
    result: dict[str, bool] = {}
    for table, required in REQUIRED_COLUMNS.items():
        columns = _table_columns(connection, table)
        result[table] = all(column in columns for column in required)
    return result


def _missing_columns(connection: sqlite3.Connection) -> list[str]:
    missing: list[str] = []
    for table, required in REQUIRED_COLUMNS.items():
        columns = _table_columns(connection, table)
        missing.extend(f"{table}.{column}" for column in required if column not in columns)
    return missing


def _mailbox_counters(connection: sqlite3.Connection) -> dict[int, tuple[int, int]]:
    """Recalculate counts from ``messages`` + ``labels``.

    Membership is ``messages.mailbox = X`` OR a ``labels`` row pointing at X,
    so a Gmail message physically stored in ``[Gmail]/All Mail`` still counts
    for INBOX/label mailboxes. The counters stored in ``mailboxes`` are
    ignored on purpose: Apple Mail reports unreliable values for virtual
    folders.
    """
    rows = run_query(connection, _MAILBOX_COUNTERS_QUERY)
    return {
        int(row["rowid"]): (int(row["message_count"] or 0), int(row["unread_count"] or 0))
        for row in rows
    }
