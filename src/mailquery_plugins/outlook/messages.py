"""Outlook items: table reads, uid mapping and message queries.

This module holds the item and table constants, the mapping between the
permanent EntryID of an item and its short uid part, the per-command item
cache, and the message operations: ``query``, ``membership``,
``duplicate_counts``, ``recipients`` and ``find_message``. MAPI property tags
and value helpers live in :mod:`com_proxy`; every item is read from the
read-only COM proxy without opening the mail client directly.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterator, Protocol, Sequence

from mailquery.plugins import (
    SHORT_ID_ALPHABET,
    MailboxRow,
    MessageNotFound,
    MessageRow,
    PluginContext,
    PluginError,
    Reason,
    Uid,
)

from .com_proxy import (
    E_FAIL,
    MAPI_E_INVALID_ENTRYID,
    MAPI_E_NOT_FOUND,
    PID_LID_SMART_NO_ATTACH,
    PR_ADDRTYPE,
    PR_CLIENT_SUBMIT_TIME,
    PR_CONVERSATION_ID,
    PR_EMAIL_ADDRESS,
    PR_FLAG_STATUS,
    PR_HASATTACH,
    PR_INTERNET_MESSAGE_ID,
    PR_LONGTERM_ENTRYID_FROM_TABLE,
    PR_MESSAGE_CLASS,
    PR_MESSAGE_DELIVERY_TIME,
    PR_MESSAGE_FLAGS,
    PR_MESSAGE_SIZE,
    PR_MSG_STATUS,
    PR_SENDER_ADDRTYPE,
    PR_SENDER_EMAIL_ADDRESS,
    PR_SENDER_ENTRYID,
    PR_SENDER_NAME,
    PR_SENDER_SMTP_ADDRESS,
    PR_SMTP_ADDRESS,
    PR_SUBJECT,
    ComCallError,
    ReadOnlyCom,
    as_int,
    entry_key,
    get_property,
    hex_value,
    order_key,
    recipient_address,
    smtp_address,
    text,
    utc_epoch,
)

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

#: Length of the short id the driver uses as the uid part of an item.
SHORT_ID_LENGTH = 10

#: Uid part of an item: a short id, with the ``-<seq>`` suffix of a collision.
_UID_PART_PATTERN = re.compile(
    r"[%s]{%d}(?:-(?:[2-9]|[1-9][0-9]+))?" % (SHORT_ID_ALPHABET, SHORT_ID_LENGTH)
)

# OlDownloadState: only a full item keeps the attachment bytes in the local store.
OL_HEADER_ONLY = 0
OL_FULL_ITEM = 1

# OlBodyFormat
OL_FORMAT_PLAIN = 1
OL_FORMAT_HTML = 2
OL_FORMAT_RTF = 3

# OlItemType and folder table constants.
OL_MAIL_ITEM = 0
OL_USER_ITEMS = 0

#: Columns added to an item table, in this order, after the default ones; the
#: same properties (except the table-only long-term EntryID) are read from an
#: opened item by ``find_message``.
MESSAGE_COLUMNS = (
    PR_LONGTERM_ENTRYID_FROM_TABLE,
    PR_MESSAGE_DELIVERY_TIME,
    PR_CLIENT_SUBMIT_TIME,
    PR_SUBJECT,
    PR_SENDER_NAME,
    PR_SENDER_SMTP_ADDRESS,
    PR_SENDER_EMAIL_ADDRESS,
    PR_SENDER_ADDRTYPE,
    PR_SENDER_ENTRYID,
    PR_MESSAGE_FLAGS,
    PR_FLAG_STATUS,
    PR_MESSAGE_SIZE,
    PR_INTERNET_MESSAGE_ID,
    PR_HASATTACH,
    PID_LID_SMART_NO_ATTACH,
    PR_MSG_STATUS,
    PR_CONVERSATION_ID,
)
#: Columns of the Message-ID count of ``duplicate_counts``.
DEDUPE_COLUMNS = (PR_INTERNET_MESSAGE_ID, PR_MSG_STATUS)
#: Columns of the folder counters of ``mailboxes``.
COUNTER_COLUMNS = (PR_MESSAGE_FLAGS, PR_MSG_STATUS)
#: Rows per ``Table.GetArray`` call (bulk read).
TABLE_CHUNK_ROWS = 1000

#: DASL restriction matching the searchable classes of :func:`is_searchable_class`
#: (``=`` and ``LIKE`` on the class are case-insensitive, verified on the host).
SEARCHABLE_CLASS_RESTRICTION = (
    f"(\"{PR_MESSAGE_CLASS}\" = 'IPM.Note' OR \"{PR_MESSAGE_CLASS}\" LIKE 'IPM.Note.%' OR "
    f"\"{PR_MESSAGE_CLASS}\" = 'IPM.Schedule.Meeting' OR "
    f"\"{PR_MESSAGE_CLASS}\" LIKE 'IPM.Schedule.Meeting.%')"
)
#: Rows of a searchable class (Outlook keeps this positive restriction cached, so
#: counting it is cheap even on a large folder; ``NOT``/``<>`` restrictions are
#: evaluated again on every call: verified on the host).
SEARCHABLE_CLASS_FILTER = "@SQL=" + SEARCHABLE_CLASS_RESTRICTION
#: Rows of a searchable class whose ``PR_MSG_STATUS`` can hold the IMAP deletion mark
#: (DASL has no bit test; Python classifies these rows).
DELETION_CANDIDATES_FILTER = (
    f"@SQL={SEARCHABLE_CLASS_RESTRICTION} AND \"{PR_MSG_STATUS}\" >= 8"
)
#: Rows that may not be searchable: another class, or a ``PR_MSG_STATUS`` that can
#: hold the IMAP deletion mark (only for a folder with rows of other classes).
COUNTER_EXCEPTIONS_FILTER = (
    f"@SQL=(NOT {SEARCHABLE_CLASS_RESTRICTION}) OR "
    f"\"{PR_MSG_STATUS}\" >= 8"  # MSGSTATUS_DELMARKED: every value with the bit is >= 8
)

#: Default columns of ``Folder.GetTable``; added ones follow them.
TABLE_DEFAULT_COLUMNS = (
    "EntryID",
    "Subject",
    "CreationTime",
    "LastModificationTime",
    "MessageClass",
)
_MESSAGE_CLASS_COLUMN = TABLE_DEFAULT_COLUMNS.index("MessageClass")
MSGFLAG_READ = 0x1
MSGSTATUS_DELMARKED = 0x8
FLAG_STATUS_FLAGGED = 2  # PR_FLAG_STATUS: 1 = completed, 2 = flagged
OL_TO = 1  # Recipient.Type (3 = Bcc, never reported)
OL_CC = 2

#: GetItemFromID failures meaning "no such item" and "the item cannot be opened".
ITEM_NOT_FOUND_HRESULTS = frozenset({MAPI_E_NOT_FOUND, MAPI_E_INVALID_ENTRYID})
ITEM_UNOPENABLE_HRESULTS = frozenset({E_FAIL})

#: Marker of an item that exists but cannot be opened.
UNOPENABLE = object()

#: Margins of the DASL date pre-filter: Outlook ignores seconds, so it is
#: widened by whole minutes and the exact cut is done in Python.
FILTER_MARGIN_BEFORE = timedelta(minutes=1)
FILTER_MARGIN_AFTER = timedelta(minutes=2)
#: Opened items kept per command (the first ones opened, which are the newest
#: candidates in ``search`` order), so the page's recipients and bodies open each
#: item once. The maximum ``--limit`` fits.
ITEM_CACHE_SIZE = 200
_UNIX_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

#: Hint when a uid is not found.
NOT_FOUND_HINT = (
    "run `mailquery search` to find the uid; a message of a store that is not "
    "read is not found"
)
#: Hint of a uid that is not in the native id cache or names no existing message.
REPEAT_SEARCH_HINT = (
    "the uid is not in the native id cache or its message no longer exists; run "
    "`mailquery search` or `mailquery new` again to get its current uid"
)
#: Hint of a uid part with an invalid form.
SHORT_UID_HINT = (
    "Outlook uids are short ids as printed by `mailquery search` and `mailquery new`; "
    "run `mailquery search` to find the uid of a message"
)


# --------------------------------------------------------------------------- #
# Low-level helpers
# --------------------------------------------------------------------------- #


def is_searchable_class(message_class: Any) -> bool:
    """Mail (``IPM.Note`` and ``IPM.Note.*``, S/MIME included) or a meeting item.

    Every ``IPM.Schedule.Meeting.*`` class counts (requests, cancellations,
    responses); receipts (``IPM.Report.*``), tasks, posts and the rest do not.
    """
    if not isinstance(message_class, str):
        return False
    folded = message_class.casefold()
    return (
        folded == "ipm.note"
        or folded.startswith("ipm.note.")
        or folded == "ipm.schedule.meeting"
        or folded.startswith("ipm.schedule.meeting.")
    )


def is_smime_class(message_class: Any) -> bool:
    """S/MIME encrypted or signed mail (``IPM.Note.SMIME`` and ``IPM.Note.SMIME.*``)."""
    if not isinstance(message_class, str):
        return False
    folded = message_class.casefold()
    return folded == "ipm.note.smime" or folded.startswith("ipm.note.smime.")


def dasl_time(epoch: float, margin: timedelta) -> str | None:
    """``YYYY-MM-DD HH:MM`` (UTC) of ``epoch + margin``; ``None`` outside the MAPI date range."""
    try:
        moment = _UNIX_EPOCH + timedelta(seconds=math.floor(epoch)) + margin
    except (OverflowError, ValueError):
        return None
    if not 1601 <= moment.year <= 4500:
        return None
    return moment.strftime("%Y-%m-%d %H:%M")


def date_filter(since: float | None, until: float | None) -> str:
    """DASL pre-filter on the delivery time, at minute granularity and widened.

    DASL compares in UTC (verified on the host). ``""`` without dates; a bound
    outside the MAPI date range is simply not pre-filtered.
    """
    clauses: list[str] = []
    if since is not None:
        start = dasl_time(since, -FILTER_MARGIN_BEFORE)
        if start is not None:
            clauses.append(f"\"{PR_MESSAGE_DELIVERY_TIME}\" >= '{start}'")
    if until is not None:
        end = dasl_time(until, FILTER_MARGIN_AFTER)
        if end is not None:
            clauses.append(f"\"{PR_MESSAGE_DELIVERY_TIME}\" < '{end}'")
    return "@SQL=" + " AND ".join(clauses) if clauses else ""


def table_rows(
    folder: ReadOnlyCom, filter_text: str, columns: Sequence[str]
) -> Iterator[tuple[Any, dict[str, Any]]]:
    """``(MessageClass, {column: value})`` of each row of ``folder.GetTable`` with ``columns`` added.

    ``Columns.Add`` only changes the in-memory view of the table. A property
    missing in a row is ``None``.
    """
    table = folder.GetTable(filter_text, OL_USER_ITEMS)
    table_columns = table.Columns
    for column in columns:
        table_columns.Add(column)
    first = len(TABLE_DEFAULT_COLUMNS)
    while True:
        # Rows in bulk: one call per TABLE_CHUNK_ROWS rows; past the end Outlook returns ().
        chunk = table.GetArray(TABLE_CHUNK_ROWS)
        if not chunk:
            break
        for values in chunk:
            yield values[_MESSAGE_CLASS_COLUMN], dict(zip(columns, values[first:]))
        if len(chunk) < TABLE_CHUNK_ROWS:
            break


def searchable_row(message_class: Any, props: dict[str, Any]) -> bool:
    """Searchable class (mail or meeting) and not marked deleted by IMAP."""
    return is_searchable_class(message_class) and not (
        as_int(props.get(PR_MSG_STATUS)) & MSGSTATUS_DELMARKED
    )


def parse_native_id(native_id: str) -> str:
    """Validate the native part of a prefixed uid: a short id with an optional suffix.

    Pure and offline. The core splits ``"<driver>:<native_id>"`` at the first
    ``:`` and hands only ``native_id`` to the adapter.
    """
    if not isinstance(native_id, str) or _UID_PART_PATTERN.fullmatch(native_id) is None:
        raise PluginError(
            Reason.INVALID_UID,
            hint=SHORT_UID_HINT,
            detail="expected a short id",
            log_message="invalid uid part: expected a short id",
        )
    return native_id


class FolderProvider(Protocol):
    """Store and folder operations the message service reads from."""

    @property
    def folder_objects(self) -> dict[str, Any]:
        """Folder proxy of each listed mailbox, by its ``id``."""
        ...

    def folder_object(self, mailbox_id: Any) -> Any:
        """Folder proxy of a listed mailbox ``id``."""
        ...

    def store_of(self, entry_id: str, *, candidate: bool) -> Any:
        """Store whose record key is inside ``entry_id``."""
        ...

    def walked(self, info: Any) -> list[MailboxRow]:
        """Listed folders of one candidate store."""
        ...

    def listed_folder(self, info: Any, folder: Any, folder_id: str) -> MailboxRow | None:
        """Listed row of one folder of a candidate store."""
        ...

    def entry_address(self, entry_id: Any) -> str:
        """Address of the account whose user has this EntryID, or ``""``."""
        ...

    def recipient_entry_address(self, recipient: Any) -> str:
        """Address of a recipient by its ``EntryID``, or ``""``."""
        ...


class MessagesService:
    """Per-command state and operations over Outlook items.

    It maps EntryIDs to their short uid part through the plugin context native
    id cache (or an in-memory map when the context offers no cache), caches
    opened items and built rows for one command, and reads message rows,
    recipients, membership and dedupe keys from the read-only COM proxy.
    """

    def __init__(
        self,
        context: PluginContext,
        app: Callable[[], ReadOnlyCom],
        folders: FolderProvider,
    ) -> None:
        self._context = context
        self._app = app
        self._folders = folders
        #: Uid part of each EntryID read in this execution.
        self._entry_parts: dict[str, str] = {}
        #: EntryID of each uid part read or resolved in this execution.
        self._part_entries: dict[str, str] = {}
        #: In-memory replacement of the native id cache when the context has none.
        self._memory_parts: dict[str, str] = {}
        self._memory_reverse: dict[str, str] = {}
        self._memory_seq: dict[str, int] = {}
        #: Folder ``id`` of each item EntryID returned by ``query``/``find_message``.
        self._uid_folders: dict[str, str] = {}
        #: Dedupe key of each Internet Message-ID.
        self._message_keys: dict[str, int] = {}
        #: ``GetItemFromID`` result of the first :data:`ITEM_CACHE_SIZE` EntryIDs
        #: opened, plus the last one opened.
        self._items: dict[str, Any] = {}
        self._last_item: tuple[str, Any] | None = None
        #: Item EntryIDs whose item was opened.
        self._opened: set[str] = set()
        #: ``recipients`` result of each item EntryID read so far.
        self._recipient_cache: dict[str, dict[str, list[dict[str, str]]]] = {}
        #: Message class of each EntryID whose row was built in this execution.
        self._row_classes: dict[str, str] = {}

    # -- uid boundary -------------------------------------------------------- #

    def _cache(self) -> Any:
        return self._context.native_ids

    def _memory_assign(self, entry_ids: Sequence[str]) -> dict[str, str]:
        parts: dict[str, str] = {}
        for entry_id in entry_ids:
            part = self._memory_parts.get(entry_id)
            if part is None:
                base = str(self._context.short_id(entry_id) or "")
                sequence = self._memory_seq.get(base, 0) + 1
                self._memory_seq[base] = sequence
                part = base if sequence == 1 else f"{base}-{sequence}"
                self._memory_parts[entry_id] = part
                self._memory_reverse[part] = entry_id
            parts[entry_id] = part
        return parts

    def assign_parts(self, entry_ids: Sequence[str]) -> None:
        """Assign the uid part of each EntryID with one call to the cache."""
        pending = [entry_id for entry_id in dict.fromkeys(entry_ids) if entry_id]
        if not pending:
            return
        cache = self._cache()
        if cache is not None:
            parts = cache.assign(pending)
        else:
            parts = self._memory_assign(pending)
        for entry_id, part in parts.items():
            self._entry_parts[entry_id] = part
            self._part_entries.setdefault(part, entry_id)

    def entry_id(self, uid_part: str) -> str:
        """EntryID of the uid part, resolved in this execution or in the cache.

        A part without an EntryID in this execution and without a row in the
        cache is a message that no longer exists: :class:`MessageNotFound`.
        """
        entry_id = self._part_entries.get(uid_part)
        if entry_id is not None:
            return entry_id
        cache = self._cache()
        resolved = cache.resolve(uid_part) if cache is not None else self._memory_reverse.get(
            uid_part
        )
        if resolved is None:
            raise MessageNotFound(REPEAT_SEARCH_HINT)
        self._part_entries[uid_part] = resolved
        self._entry_parts[resolved] = uid_part
        return resolved

    def uid_part(self, entry_id: str) -> str:
        """Uid part of an EntryID: its row, its part in this execution, or a new one."""
        part = self._entry_parts.get(entry_id)
        if part is not None:
            return part
        self.assign_parts([entry_id])
        return self._entry_parts[entry_id]

    def printed_messages(self, native_ids: Sequence[str]) -> None:
        """Register in the cache the messages whose uid parts the response prints."""
        entry_ids = [self.entry_id(part) for part in dict.fromkeys(native_ids)]
        if not entry_ids:
            return
        cache = self._cache()
        if cache is not None:
            cache.register(entry_ids)

    def display_native_id(self, native_id: str) -> str:
        """Native form (the EntryID) of a uid part printed by this driver."""
        return self.entry_id(native_id)

    def discard_absent(self, entry_id: str) -> None:
        """Delete the cache row of an EntryID whose message no longer exists."""
        cache = self._cache()
        if cache is not None:
            cache.discard(entry_id)
        self._memory_parts.pop(entry_id, None)
        part = self._entry_parts.pop(entry_id, None)
        if part is not None:
            self._part_entries.pop(part, None)
            self._memory_reverse.pop(part, None)

    # -- items --------------------------------------------------------------- #

    def message_key(self, message_id: Any) -> int | None:
        """Dedupe key of an Internet Message-ID; ``None`` when missing or empty."""
        value = text(message_id)
        if not value:
            return None
        return self._message_keys.setdefault(value, len(self._message_keys) + 1)

    def store_of(self, entry_id: str, *, candidate: bool) -> Any:
        """Store whose record key is inside ``entry_id`` (candidate or excluded)."""
        return self._folders.store_of(entry_id, candidate=candidate)

    def open_item(self, entry_id: str, info: Any = None) -> Any:
        """``GetItemFromID`` on the EntryID's candidate store.

        ``None`` when the store or the item does not exist, :data:`UNOPENABLE`
        when the item exists but cannot be opened; other COM errors propagate.
        Each EntryID is opened once per command while it stays cached (the first
        :data:`ITEM_CACHE_SIZE` EntryIDs and the last one).
        """
        if entry_id in self._items:
            return self._items[entry_id]
        if self._last_item is not None and self._last_item[0] == entry_id:
            return self._last_item[1]
        info = info if info is not None else self._folders.store_of(entry_id, candidate=True)
        if info is None or not info.store_id:
            return None
        try:
            item = self._app().Session.GetItemFromID(entry_id, info.store_id)
        except ComCallError as exc:
            if exc.hresult in ITEM_NOT_FOUND_HRESULTS:
                return None
            if exc.hresult not in ITEM_UNOPENABLE_HRESULTS:
                raise
            item = UNOPENABLE
        else:
            self._opened.add(entry_id)
        if len(self._items) < ITEM_CACHE_SIZE:
            self._items[entry_id] = item
        self._last_item = (entry_id, item)
        return item

    def open_candidate(self, entry_id: str, info: Any) -> Any:
        """``GetItemFromID`` of an EntryID of a mounted, readable candidate store.

        A not-found HRESULT confirms that the message is absent: its cache row is
        deleted and the result is ``None``, so the caller reports a missing
        message. Any other result keeps the row: the opened item,
        :data:`UNOPENABLE` when it exists but cannot be opened, or the COM error
        of the cause, which propagates.
        """
        item = self.open_item(entry_id, info)
        if item is None:
            self.discard_absent(entry_id)
        return item

    # -- rows ---------------------------------------------------------------- #

    def _message_row(
        self, entry_id: str, props: dict[str, Any], mailbox_id: str, message_class: Any
    ) -> MessageRow:
        """Common-model row from the item properties (a table row or an opened item).

        ``uid`` is the uid part of the EntryID; ``native_order_key`` is the EntryID.
        The sender address is the one the item carries; without one, it is the
        address of the account whose user has that EntryID, else ``""``.
        """
        message_id = text(props.get(PR_INTERNET_MESSAGE_ID))
        sender_address = smtp_address(
            props.get(PR_SENDER_SMTP_ADDRESS),
            props.get(PR_SENDER_EMAIL_ADDRESS),
            props.get(PR_SENDER_ADDRTYPE),
        )
        if not sender_address:
            sender_address = self._folders.entry_address(props.get(PR_SENDER_ENTRYID))
        self._row_classes[entry_id] = text(message_class)
        return MessageRow(
            uid=self.uid_part(entry_id),
            native_order_key=entry_id,
            dedupe_key=self.message_key(message_id),
            subject=text(props.get(PR_SUBJECT)),
            sender_name=text(props.get(PR_SENDER_NAME)),
            sender_address=sender_address,
            date_sent=utc_epoch(props.get(PR_CLIENT_SUBMIT_TIME)),
            date_received=utc_epoch(props.get(PR_MESSAGE_DELIVERY_TIME)),
            mailbox_id=mailbox_id,
            read=1 if as_int(props.get(PR_MESSAGE_FLAGS)) & MSGFLAG_READ else 0,
            flagged=1 if props.get(PR_FLAG_STATUS) == FLAG_STATUS_FLAGGED else 0,
            size=as_int(props.get(PR_MESSAGE_SIZE)),
            message_id=message_id,
            conversation_id=hex_value(props.get(PR_CONVERSATION_ID)) or None,
            has_attachments=props.get(PR_HASATTACH) is True
            and props.get(PID_LID_SMART_NO_ATTACH) is not True,
        )

    def message_class_of(self, row: MessageRow) -> str:
        """Message class of the item a row describes, or ``""`` when unknown.

        Rows built in this execution remember the class of their EntryID; a row
        from elsewhere is looked up by its uid part.
        """
        key = row.get("native_order_key")
        if isinstance(key, str) and key in self._row_classes:
            return self._row_classes[key]
        uid = str(row.get("uid") or "")
        if not uid:
            return ""
        try:
            entry_id = self.entry_id(uid)
        except MessageNotFound:
            return ""
        return self._row_classes.get(entry_id, "")

    def _find_in_tables(
        self, entry_id: str, listed: dict[str, MailboxRow]
    ) -> tuple[MessageRow, MailboxRow] | None:
        """Row of an item that cannot be opened, from the tables of its store's listed folders."""
        objects = self._folders.folder_objects
        for mailbox_id, mailbox in listed.items():
            folder = objects.get(mailbox_id)
            if folder is None:
                continue
            for message_class, props in table_rows(folder, "", MESSAGE_COLUMNS):
                if hex_value(props[PR_LONGTERM_ENTRYID_FROM_TABLE]) != entry_id:
                    continue
                if not searchable_row(message_class, props):
                    return None
                self._uid_folders[entry_id] = mailbox_id
                row = self._message_row(entry_id, props, mailbox_id, message_class)
                return row, MailboxRow(**mailbox)
        return None

    # -- backend protocol ---------------------------------------------------- #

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
        """Searchable items of the folders, read from ``Folder.GetTable``.

        No item is opened. ``uid`` is the short id assigned to the permanent
        EntryID, the ``native_order_key``; every EntryID read is assigned with one
        call to the cache. Dates come from the MAPI UTC properties; the DASL date
        pre-filter is widened by whole minutes and ``since`` (inclusive) /
        ``until`` (exclusive) are cut to the second here. Total order
        ``(date_received, native_order_key)``, the EntryID compared as a string;
        ``order="desc"`` reverses it.
        """
        filter_text = date_filter(since, until)
        found: list[tuple[str, str, dict[str, Any], str]] = []
        for mailbox_id in dict.fromkeys(mailbox_ids):
            folder = self._folders.folder_object(mailbox_id)
            if folder is None:
                continue
            for message_class, props in table_rows(folder, filter_text, MESSAGE_COLUMNS):
                if not searchable_row(message_class, props):
                    continue
                entry_id = hex_value(props[PR_LONGTERM_ENTRYID_FROM_TABLE])
                if not entry_id:
                    continue
                found.append((entry_id, mailbox_id, props, message_class))
        self.assign_parts([entry_id for entry_id, _mailbox, _props, _class in found])
        rows: list[MessageRow] = []
        for entry_id, mailbox_id, props, message_class in found:
            row = self._message_row(entry_id, props, mailbox_id, message_class)
            received = row["date_received"]
            if since is not None and (received is None or received < since):
                continue
            if until is not None and (received is None or received >= until):
                continue
            if (unread and row["read"]) or (flagged and not row["flagged"]):
                continue
            if has_attachments and not row["has_attachments"]:
                continue
            self._uid_folders[entry_id] = mailbox_id
            rows.append(row)
        rows.sort(key=order_key, reverse=order == "desc")
        return rows

    def membership(self, uids: Sequence[Uid]) -> dict[Uid, set[Any]]:
        """The folder of each known uid: an Outlook item lives in exactly one folder."""
        result: dict[Uid, set[Any]] = {}
        for uid in dict.fromkeys(uids):
            entry_id = self.entry_id(str(uid))
            if entry_id in self._uid_folders:
                result[uid] = {self._uid_folders[entry_id]}
        return result

    def duplicate_counts(self, mailbox_ids: Sequence[Any]) -> dict[Any, int]:
        """Searchable copies per Internet Message-ID in the folders.

        A missing or empty Message-ID has no key: the message is unique.
        """
        counts: dict[int, int] = {}
        for mailbox_id in dict.fromkeys(mailbox_ids):
            folder = self._folders.folder_object(mailbox_id)
            if folder is None:
                continue
            for message_class, props in table_rows(folder, "", DEDUPE_COLUMNS):
                if not searchable_row(message_class, props):
                    continue
                key = self.message_key(props[PR_INTERNET_MESSAGE_ID])
                if key is not None:
                    counts[key] = counts.get(key, 0) + 1
        return counts

    def recipients(self, uids: Sequence[Uid]) -> dict[Uid, Any]:
        """``{uid: {"to": [...], "cc": [...]}}`` from each opened item.

        The address is the SMTP address the item carries (``PR_SMTP_ADDRESS``,
        else ``PR_EMAIL_ADDRESS`` only when the address type is SMTP). Without
        one, it is the address of the account whose user has the recipient
        ``EntryID``; without a match it is ``""``. It is never an Exchange DN and
        never comes from the address book. Bcc is not reported. Items that cannot
        be found or opened are left out. Each item's recipients are read once per
        command.
        """
        result: dict[Uid, Any] = {}
        for uid in dict.fromkeys(uids):
            entry_id = self.entry_id(str(uid))
            cached = self._recipient_cache.get(entry_id)
            if cached is not None:
                result[uid] = cached
                continue
            item = self.open_item(entry_id)
            if item is None or item is UNOPENABLE:
                continue
            bucket: dict[str, list[dict[str, str]]] = {"to": [], "cc": []}
            recipients = item.Recipients
            for position in range(1, recipients.Count + 1):
                recipient = recipients.Item(position)
                kind = recipient.Type
                if kind not in (OL_TO, OL_CC):
                    continue
                address = recipient_address(recipient.PropertyAccessor)
                if not address:
                    address = self._folders.recipient_entry_address(recipient)
                entry = {"name": text(recipient.Name), "address": address}
                bucket["to" if kind == OL_TO else "cc"].append(entry)
            self._recipient_cache[entry_id] = bucket
            result[uid] = bucket
        return result

    def find_message(self, uid: Uid) -> tuple[MessageRow, MailboxRow | None] | None:
        """Row and listed folder of a uid of a candidate store, or ``None``.

        The store comes from the EntryID (bytes 4..20 = ``PR_RECORD_KEY``). A uid
        of a store that is not a readable candidate (including an excluded one)
        is not found. A failed ``GetItemFromID`` of a mounted, readable candidate
        store is a confirmed absence: the cache row is deleted and
        :class:`MessageNotFound` carries the repeat-the-search hint. Not a
        searchable item, IMAP-deleted or outside the listed folders (hidden,
        calendar...) gives ``None`` and the row stays. An item that exists but
        cannot be opened gets its row from the folder tables of its store. The
        folder of an opened item is located from its ancestors; the store's
        folder tree is walked only when that fails or the item cannot be opened.
        """
        entry_id = self.entry_id(str(uid))
        info = self._folders.store_of(entry_id, candidate=True)
        if info is None:
            return None
        item = self.open_candidate(entry_id, info)
        if item is None:
            raise MessageNotFound(REPEAT_SEARCH_HINT)
        if item is UNOPENABLE:
            listed = {row["id"]: row for row in self._folders.walked(info)}
            return self._find_in_tables(entry_id, listed)
        folder = item.Parent
        folder_id = folder.EntryID
        mailbox = self._folders.listed_folder(info, folder, folder_id)
        message_class = item.MessageClass
        if mailbox is None or not is_searchable_class(message_class):
            return None
        accessor = item.PropertyAccessor
        props = {schema: get_property(accessor, schema) for schema in MESSAGE_COLUMNS[1:]}
        if as_int(props[PR_MSG_STATUS]) & MSGSTATUS_DELMARKED:
            return None
        self._uid_folders[entry_id] = folder_id
        return self._message_row(entry_id, props, folder_id, message_class), MailboxRow(
            **mailbox
        )

    @property
    def items_opened(self) -> int:
        """Distinct items opened so far."""
        return len(self._opened)

    def close(self) -> None:
        """Forget the per-command caches and opened items."""
        self._entry_parts = {}
        self._part_entries = {}
        self._memory_parts = {}
        self._memory_reverse = {}
        self._memory_seq = {}
        self._uid_folders = {}
        self._message_keys = {}
        self._items = {}
        self._last_item = None
        self._opened = set()
        self._recipient_cache = {}
        self._row_classes = {}
