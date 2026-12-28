"""Outlook stores and folders: classification, accounts and mailbox rows.

Each store of the profile is classified from store-level properties only:
candidate delivery stores and local PSTs become accounts; public folders,
shared mailboxes, online archives, network data files, unsupported account
types and unreadable stores are excluded, reported with ``excluded_reason``
on their account row and with a session ``W_STORE_EXCLUDED`` warning when the
profile is classified. The inbox and the hidden sync folders are found by
function, never by name. Excluded stores are never read below store level.
"""

from __future__ import annotations

import uuid as uuid_module
from dataclasses import dataclass
from typing import Any, Callable, Sequence
from urllib.parse import quote, unquote

from mailquery.plugins import AccountRow, MailboxRow, PluginContext

from .com_client import DRIVE_REMOTE, get_drive_type
from .com_proxy import (
    MAPI_E_NOT_FOUND,
    PR_CONTENT_COUNT,
    PR_CONTENT_UNREAD,
    PR_FOLDER_TYPE,
    PR_MESSAGE_FLAGS,
    PR_MSG_STATUS,
    PR_RECORD_KEY,
    ComCallError,
    ReadOnlyCom,
)
from .messages import (
    COUNTER_COLUMNS,
    COUNTER_EXCEPTIONS_FILTER,
    DELETION_CANDIDATES_FILTER,
    MSGFLAG_READ,
    OL_MAIL_ITEM,
    OL_USER_ITEMS,
    SEARCHABLE_CLASS_FILTER,
    as_int,
    entry_key,
    get_property,
    searchable_row,
    table_rows,
    text,
)

# OlAccountType
OL_EXCHANGE = 0
OL_IMAP = 1
OL_POP3 = 2
OL_HTTP = 3
OL_EAS = 4
OL_OTHER_ACCOUNT = 5
#: Label prefix of each account type; unknown types are "Other".
ACCOUNT_KINDS = {
    OL_EXCHANGE: "Exchange",
    OL_IMAP: "IMAP",
    OL_POP3: "POP3",
    OL_HTTP: "HTTP",
    OL_EAS: "EAS",
    OL_OTHER_ACCOUNT: "Other",
}
#: Account types whose delivery store is a local data file (candidates unless on the network).
FILE_ACCOUNT_TYPES = frozenset({OL_IMAP, OL_POP3, OL_EAS})


# OlExchangeStoreType
OL_EXCHANGE_MAILBOX = 1  # delegate / shared mailbox
OL_EXCHANGE_PUBLIC_FOLDER = 2
OL_NOT_EXCHANGE = 3

UNKNOWN_LABEL = "unknown"

# OlDefaultFolders: the inbox and the hidden sync folders, found by function.
OL_FOLDER_INBOX = 6
OL_FOLDER_CONFLICTS = 19
OL_FOLDER_SYNC_ISSUES = 20
OL_FOLDER_LOCAL_FAILURES = 21
OL_FOLDER_SERVER_FAILURES = 22
HIDDEN_DEFAULT_FOLDERS = (
    OL_FOLDER_CONFLICTS,
    OL_FOLDER_SYNC_ISSUES,
    OL_FOLDER_LOCAL_FAILURES,
    OL_FOLDER_SERVER_FAILURES,
)
#: Deepest chain of folders followed from a message's folder up to its store's top level.
MAX_FOLDER_DEPTH = 64
FOLDER_SEARCH = 2  # PR_FOLDER_TYPE of a search folder

INBOX = "INBOX"
URL_SCHEME = "outlook://"


@dataclass
class StoreInfo:
    """One store of the profile, classified as candidate or excluded (store-level data only).

    ``reason`` is ``None`` for a candidate, else the exclusion reason.
    ``uuid`` is ``None`` only for an ``unavailable`` store (its ``PR_RECORD_KEY``
    could not be read). ``store`` is the proxy of a candidate store (``None``
    for an excluded one: nothing below store level is ever read from it).
    """

    position: int
    label: str
    path: str | None
    reason: str | None = None
    uuid: str | None = None
    record_key: bytes | None = None
    email: str | None = None
    kind: str | None = None
    local: bool = False
    store: ReadOnlyCom | None = None
    store_id: str | None = None


def exchange_identities(session: ReadOnlyCom) -> list[tuple[str, str]]:
    """``(user EntryID, account address)`` of each Exchange account of the profile.

    The user EntryID comes from ``Account.CurrentUser`` and the address from
    ``Account.SmtpAddress``. Only accounts of type Exchange, with a non-empty
    address and a non-empty user EntryID, are returned; an account whose
    properties fail with a COM error is skipped.
    """
    found: list[tuple[str, str]] = []
    accounts = session.Accounts
    for position in range(1, accounts.Count + 1):
        try:
            account = accounts.Item(position)
            if account.AccountType != OL_EXCHANGE:
                continue
            smtp = text(account.SmtpAddress)
            if not smtp:
                continue
            entry_id = entry_key(account.CurrentUser.EntryID)
        except ComCallError:
            continue
        if entry_id:
            found.append((entry_id, smtp))
    return found


def encode_segment(name: str) -> str:
    """A folder name as a ``path`` segment: ``%`` becomes ``%25``, then ``/`` becomes ``%2F``."""
    return name.replace("%", "%25").replace("/", "%2F")


def folder_url(account_uuid: str, names: Sequence[str]) -> str:
    """``outlook://<uuid>/<path>`` with each decoded segment percent-encoded (RFC 3986, UTF-8)."""
    return URL_SCHEME + account_uuid + "/" + "/".join(quote(name, safe="") for name in names)


def is_network_path(path: str) -> bool:
    """UNC path or a drive letter whose ``GetDriveTypeW`` is ``DRIVE_REMOTE``."""
    if path.startswith("\\\\"):
        return True
    if len(path) >= 2 and path[1] == ":":
        return get_drive_type(path[:2] + "\\") == DRIVE_REMOTE
    return False


def _delivery_accounts(session: ReadOnlyCom) -> dict[str, tuple[int, str]]:
    """``StoreID`` of each account's delivery store -> ``(AccountType, SmtpAddress)``.

    Candidates are identified through ``Account.DeliveryStore`` and not through
    ``ExchangeStoreType`` (a second account's mailbox has type 4).
    An account whose delivery store cannot be read is skipped: that store is
    classified ``unavailable`` on its own. With two accounts delivering to the
    same store, the first one names it.
    """
    found: dict[str, tuple[int, str]] = {}
    accounts = session.Accounts
    for position in range(1, accounts.Count + 1):
        try:
            account = accounts.Item(position)
            delivery = account.DeliveryStore
            store_id = delivery.StoreID if delivery is not None else None
            if not store_id:
                continue
            account_type = account.AccountType
            smtp = account.SmtpAddress or ""
        except ComCallError:
            continue
        found.setdefault(store_id, (account_type, smtp))
    return found


def _classify_store(
    stores: ReadOnlyCom, position: int, delivery: dict[str, tuple[int, str]]
) -> StoreInfo:
    """Classify ``Stores.Item(position)`` reading only store-level properties.

    Any COM error (or a malformed ``PR_RECORD_KEY``) makes the store
    ``unavailable``, labelled with its ``DisplayName`` and ``FilePath`` if they
    were read before the failure; it never blocks the other stores.
    """
    name: str | None = None
    path: str | None = None
    try:
        store = stores.Item(position)
        name = store.DisplayName or None
        file_path = store.FilePath or ""
        path = file_path or None
        store_id = store.StoreID
        store_type = store.ExchangeStoreType
        record_key = bytes(store.PropertyAccessor.GetProperty(PR_RECORD_KEY))
        info = StoreInfo(
            position=position,
            label=name or UNKNOWN_LABEL,
            path=None,
            uuid=str(uuid_module.UUID(bytes=record_key)).upper(),
            record_key=record_key,
        )
        account = delivery.get(store_id) if store_id else None
        if account is not None:
            _classify_delivery_store(info, store, account, file_path)
        else:
            _classify_other_store(info, name or "", store_type, file_path)
    except (ComCallError, TypeError, ValueError):
        return StoreInfo(
            position=position, label=name or UNKNOWN_LABEL, path=path, reason="unavailable"
        )
    if info.reason is None:
        info.store = store
        info.store_id = store_id
    return info


def _classify_delivery_store(
    info: StoreInfo, store: ReadOnlyCom, account: tuple[int, str], file_path: str
) -> None:
    """Delivery store of an account: labelled ``<type> (<smtp>)``."""
    account_type, smtp = account
    kind = ACCOUNT_KINDS.get(account_type, ACCOUNT_KINDS[OL_OTHER_ACCOUNT])
    info.label = f"{kind} ({smtp})"
    info.email = smtp or None
    info.kind = kind
    if account_type == OL_EXCHANGE:
        if not store.IsCachedExchange:
            info.reason = "online_mode"
    elif account_type in FILE_ACCOUNT_TYPES:
        # A POP3 account's PST is labelled as the account, never `PST (...)`.
        info.path = file_path or None
        if file_path and is_network_path(file_path):
            info.reason = "network_path"
    else:
        info.path = file_path or None
        info.reason = "unsupported_account_type"


def _classify_other_store(info: StoreInfo, name: str, store_type: int, file_path: str) -> None:
    """A store that is no account's delivery store: PST or excluded Exchange store."""
    if store_type == OL_EXCHANGE_PUBLIC_FOLDER:
        info.label = f"Public Folders ({name})"
        info.reason = "public_folders"
    elif store_type == OL_EXCHANGE_MAILBOX:
        info.label = f"Exchange shared ({name})"
        info.reason = "shared_mailbox"
    elif store_type == OL_NOT_EXCHANGE and file_path:
        info.label = f"PST ({name})"
        info.kind = "PST"
        info.local = True
        info.path = file_path
        if is_network_path(file_path):
            info.reason = "network_path"
    else:
        # Another Exchange store without a local copy (online archive, Microsoft
        # 365 group), or a store with no data file: its own display name.
        info.label = name or UNKNOWN_LABEL
        info.reason = "online_mode"


def _default_folder_id(store: ReadOnlyCom, folder_type: int) -> str | None:
    """``EntryID`` of a default folder of the store, ``None`` when it does not exist."""
    try:
        folder = store.GetDefaultFolder(folder_type)
        return (folder.EntryID or None) if folder is not None else None
    except ComCallError:
        return None


def _store_marks(store: ReadOnlyCom) -> tuple[str | None, set[str]]:
    """``(inbox EntryID or None, EntryIDs of the sync folders)`` of one store."""
    inbox_id = _default_folder_id(store, OL_FOLDER_INBOX)
    hidden = {
        entry_id
        for entry_id in (_default_folder_id(store, kind) for kind in HIDDEN_DEFAULT_FOLDERS)
        if entry_id is not None
    }
    return inbox_id, hidden


def _listed_row(
    account_uuid: str, entry_id: str, names: Sequence[str], is_inbox: bool
) -> MailboxRow:
    """Listed folder row from its EntryID and its decoded path segments."""
    return MailboxRow(
        id=entry_id,
        account_uuid=account_uuid,
        name=encode_segment(names[-1]),
        path="/".join(encode_segment(name) for name in names),
        url=folder_url(account_uuid, list(names)),
        is_inbox=is_inbox,
        is_aggregate=False,
        total=None,  # type: ignore[typeddict-item]  # counted by mailboxes()
        unread=None,  # type: ignore[typeddict-item]
    )


def _is_mail_folder(folder: ReadOnlyCom) -> bool:
    """A mail folder (``DefaultItemType`` olMailItem) that is not a search folder."""
    if folder.DefaultItemType != OL_MAIL_ITEM:
        return False
    try:
        folder_type = folder.PropertyAccessor.GetProperty(PR_FOLDER_TYPE)
    except ComCallError as exc:
        if exc.hresult == MAPI_E_NOT_FOUND:
            return True  # no folder type: a generic folder
        raise
    return folder_type != FOLDER_SEARCH


def _walk_store(
    account_uuid: str,
    store: ReadOnlyCom,
    rows: list[MailboxRow],
    objects: dict[str, ReadOnlyCom],
) -> None:
    """Append the listed folders of one candidate store, depth-first from its root.

    The inbox and the sync folders are identified by function
    (``GetDefaultFolder``), never by name, so it works in any language; the
    sync folders and their whole subtrees are skipped without being read.
    """
    inbox_id, hidden = _store_marks(store)
    _walk_folder(account_uuid, store.GetRootFolder(), [], inbox_id, hidden, rows, objects)


def _walk_folder(
    account_uuid: str,
    folder: ReadOnlyCom,
    names: list[str],
    inbox_id: str | None,
    hidden: set[str],
    rows: list[MailboxRow],
    objects: dict[str, ReadOnlyCom],
) -> None:
    """Depth-first in enumeration order; ``names`` are the decoded segments of ``folder``."""
    children = folder.Folders
    for position in range(1, children.Count + 1):
        child = children.Item(position)
        entry_id = child.EntryID
        if entry_id in hidden:
            continue
        is_inbox = inbox_id is not None and entry_id == inbox_id
        child_names = [*names, INBOX if is_inbox else (child.Name or "")]
        if _is_mail_folder(child):
            rows.append(_listed_row(account_uuid, entry_id, child_names, is_inbox))
            objects[entry_id] = child
        _walk_folder(account_uuid, child, child_names, inbox_id, hidden, rows, objects)


def _locate_folder(
    account_uuid: str,
    store: ReadOnlyCom,
    folder: ReadOnlyCom,
    folder_id: str,
) -> tuple[bool, MailboxRow | None]:
    """Listed row of one folder of ``store``, read from the folder up to the store's top level.

    ``(True, row)`` is the row the store walk lists for ``folder``;
    ``(True, None)`` means the walk does not list it (the root, a folder inside
    a sync folder, a folder that is not a mail folder or a search folder).
    ``(False, None)`` means the chain of parents did not reach a top-level
    folder of the store within :data:`MAX_FOLDER_DEPTH` folders; the caller then
    walks the store. Only the folder, its ancestors, the store's top-level
    folders and its inbox and sync default folders are read, and the root's
    parent never is.
    """
    root = store.GetRootFolder()
    root_id = root.EntryID
    if folder_id == root_id:
        return True, None
    top = root.Folders
    top_ids = {top.Item(position).EntryID for position in range(1, top.Count + 1)}
    inbox_id, hidden = _store_marks(store)
    names: list[str] = []
    current, entry_id = folder, folder_id
    for _depth in range(MAX_FOLDER_DEPTH):
        if entry_id in hidden:
            return True, None
        is_inbox = inbox_id is not None and entry_id == inbox_id
        names.append(INBOX if is_inbox else (current.Name or ""))
        if entry_id in top_ids:
            break
        current = current.Parent
        entry_id = current.EntryID
        if entry_id == root_id:
            return False, None
    else:
        return False, None
    names.reverse()
    if not _is_mail_folder(folder):
        return True, None
    return True, _listed_row(
        account_uuid, folder_id, names, inbox_id is not None and folder_id == inbox_id
    )


def _count_int(value: Any) -> int | None:
    """A folder counter property: a non-negative ``int``, else ``None``."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _tally_rows(folder: ReadOnlyCom, filter_text: str) -> tuple[int, int, int, int]:
    """``(searchable, searchable unread, other, other unread)`` rows of a folder table."""
    total = unread = skipped = skipped_unread = 0
    for message_class, props in table_rows(folder, filter_text, COUNTER_COLUMNS):
        is_unread = not as_int(props[PR_MESSAGE_FLAGS]) & MSGFLAG_READ
        if searchable_row(message_class, props):
            total += 1
            unread += is_unread
        else:
            skipped += 1
            skipped_unread += is_unread
    return total, unread, skipped, skipped_unread


def _count_searchable(folder: ReadOnlyCom) -> tuple[int, int]:
    """``(total, unread)`` of the searchable items of a folder; no item opened.

    The folder's own counters (``PR_CONTENT_COUNT``/``PR_CONTENT_UNREAD``, one
    read each; equal to the rows of its item table and their unread ones,
    verified on the host) minus the rows that are not searchable. When every
    row has a searchable class (row count of :data:`SEARCHABLE_CLASS_FILTER`),
    only the rows of :data:`DELETION_CANDIDATES_FILTER` are read; otherwise
    those of :data:`COUNTER_EXCEPTIONS_FILTER` (class not searchable, or a
    status that may hold the IMAP deletion mark). Rows read are classified
    exactly in Python. Without readable counters, every row of the table is
    classified. An empty folder reads no table.
    """
    accessor = folder.PropertyAccessor
    count = _count_int(get_property(accessor, PR_CONTENT_COUNT))
    unread = _count_int(get_property(accessor, PR_CONTENT_UNREAD))
    if count is None or unread is None:
        total, unread_total, _skipped, _skipped_unread = _tally_rows(folder, "")
        return total, unread_total
    if count == 0:
        return 0, 0
    searchable_class = folder.GetTable(SEARCHABLE_CLASS_FILTER, OL_USER_ITEMS).GetRowCount()
    if searchable_class == count:
        # Every row has a searchable class: only the IMAP deletion mark can exclude one.
        _total, _unread, skipped, skipped_unread = _tally_rows(folder, DELETION_CANDIDATES_FILTER)
    else:
        _total, _unread, skipped, skipped_unread = _tally_rows(folder, COUNTER_EXCEPTIONS_FILTER)
    return max(count - skipped, 0), max(unread - skipped_unread, 0)


class MailboxesService:
    """Store profile, accounts and folder listing of one Outlook backend instance.

    The profile is classified once per instance on first use and the excluded
    stores are reported as ``W_STORE_EXCLUDED`` session warnings through the
    plugin context at that moment. Folder rows are walked once per store, and
    their counters are read once per folder when ``mailboxes`` is requested.
    """

    def __init__(
        self,
        context: PluginContext,
        app: Callable[[], ReadOnlyCom],
    ) -> None:
        self._context = context
        self._app = app
        self._stores: list[StoreInfo] | None = None
        #: Listed folders of each candidate store walked so far, by store position.
        self._store_folders: dict[int, list[MailboxRow]] = {}
        #: Folder proxy of each listed mailbox, by its ``id`` (the folder ``EntryID``).
        self._folder_objects: dict[str, ReadOnlyCom] = {}
        #: ``(total, unread)`` of each listed mailbox counted so far, by its ``id``.
        self._counters: dict[str, tuple[int, int]] = {}
        #: ``(user EntryID, account address)`` of each readable Exchange account.
        self._exchange_identities: list[tuple[str, str]] | None = None
        #: Address resolved for each normalised sender or recipient EntryID.
        self._exchange_entry_cache: dict[str, str] = {}

    def profile(self) -> list[StoreInfo]:
        """Every store of the profile in ``NameSpace.Stores`` order, classified once."""
        if self._stores is None:
            session = self._app().Session
            delivery = _delivery_accounts(session)
            stores = session.Stores
            self._stores = [
                _classify_store(stores, position, delivery)
                for position in range(1, stores.Count + 1)
            ]
            self._emit_excluded_warnings()
        return self._stores

    def _emit_excluded_warnings(self) -> None:
        """Report each excluded store of the profile as a session warning."""
        for info in self._stores or []:
            if info.reason is None:
                continue
            where = f"{info.label} at {info.path}" if info.path else info.label
            self._context.emit_warning(
                "W_STORE_EXCLUDED", f"{where} is excluded: {info.reason}"
            )

    def store_of(self, entry_id: str, *, candidate: bool) -> StoreInfo | None:
        """Candidate (or excluded) store whose ``PR_RECORD_KEY`` is in the EntryID.

        Only store-level data is compared; an unreadable store has no record key
        and never matches (its uids are "not found").
        """
        try:
            key = bytes.fromhex(entry_id)[4:20]
        except ValueError:
            return None
        if len(key) != 16:
            return None
        for info in self.profile():
            if (info.reason is None) == candidate and info.record_key == key:
                return info
        return None

    def folders(self, account_uuids: Sequence[str] | None = None) -> list[MailboxRow]:
        """Listed folders of the candidate stores (all, or those of ``account_uuids``).

        Each store is walked once per backend, and only when one of its folders
        is needed (excluded stores never). Walking reads no item table:
        ``total``/``unread`` are ``None`` here and only :meth:`mailboxes` counts
        them.
        """
        wanted = (
            None
            if account_uuids is None
            else {str(uuid).casefold() for uuid in account_uuids if uuid}
        )
        rows: list[MailboxRow] = []
        for info in self.profile():
            if info.reason is not None or info.store is None or info.uuid is None:
                continue
            if wanted is None or info.uuid.casefold() in wanted:
                rows.extend(self.walked(info))
        return rows

    def walked(self, info: StoreInfo) -> list[MailboxRow]:
        """Listed folders of one candidate store, walked on first use."""
        rows = self._store_folders.get(info.position)
        if rows is None:
            rows = []
            assert info.store is not None and info.uuid is not None
            _walk_store(info.uuid, info.store, rows, self._folder_objects)
            self._store_folders[info.position] = rows
        return rows

    def listed_folder(
        self, info: StoreInfo, folder: ReadOnlyCom, folder_id: str
    ) -> MailboxRow | None:
        """Listed row of one folder of a candidate store, or ``None`` when it is not listed.

        A store already walked answers from its walk. Otherwise the folder is
        located from its ancestors without walking the store, and the store is
        walked only when that chain does not reach the store's top level.
        """
        walked = self._store_folders.get(info.position)
        if walked is None:
            assert info.store is not None and info.uuid is not None
            located, row = _locate_folder(info.uuid, info.store, folder, folder_id)
            if located:
                if row is not None:
                    self._folder_objects.setdefault(folder_id, folder)
                return row
            walked = self.walked(info)
        listed = {row["id"]: row for row in walked}
        return listed.get(folder_id)

    def folder_object(self, mailbox_id: Any) -> ReadOnlyCom | None:
        """Folder proxy of a listed mailbox ``id``; walks every candidate store if unknown."""
        folder = self._folder_objects.get(mailbox_id)
        if folder is None:
            self.folders()
            folder = self._folder_objects.get(mailbox_id)
        return folder

    @property
    def folder_objects(self) -> dict[str, ReadOnlyCom]:
        """Folder proxy of each listed mailbox, by its ``id``."""
        return self._folder_objects

    def accounts(self) -> list[AccountRow]:
        """Every store of the profile as an account row, in profile order.

        Candidates are ``{uuid, label, email, local}`` (``local``: a PST, which
        belongs to no account). Excluded stores come too, with
        ``excluded_reason`` set, so that a ``[scope]`` key can resolve to them
        and the core can omit them with a warning; an ``unavailable`` one has
        ``uuid: None`` and resolves by label only.
        """
        rows: list[AccountRow] = []
        for info in self.profile():
            row: AccountRow = {
                "uuid": info.uuid,  # type: ignore[typeddict-item]
                "label": info.label,
                "email": info.email,
                "local": info.local,
            }
            if info.reason is not None:
                row["excluded_reason"] = info.reason
            rows.append(row)
        return rows

    def mailboxes(self) -> list[MailboxRow]:
        """Mail folders of the candidate stores: stores in profile order, folders depth-first.

        ``id`` is the folder ``EntryID``; ``total``/``unread`` count the
        searchable items read from the folder table, once per folder and backend.
        """
        rows: list[MailboxRow] = []
        for row in self.folders():
            counters = self._counters.get(row["id"])
            if counters is None:
                counters = _count_searchable(self._folder_objects[row["id"]])
                self._counters[row["id"]] = counters
            rows.append(MailboxRow(**{**row, "total": counters[0], "unread": counters[1]}))
        return rows

    def mailboxes_without_counters(
        self, account_uuids: Sequence[str] | None = None
    ) -> list[MailboxRow]:
        """Folders without counting: ``total``/``unread`` are ``None``.

        Returns only the folders of ``account_uuids`` when given, so callers that
        need nothing else walk only those stores and read no table.
        """
        return [MailboxRow(**row) for row in self.folders(account_uuids)]

    def resolve_mailbox(self, account_uuid: str, ref: str) -> MailboxRow | None:
        """Folder of one account for ``ref``, case-insensitive, or ``None``.

        ``INBOX`` is always the store's inbox (``None`` for a store without
        one); otherwise an exact ``path`` or URL (also percent-decoded) beats a
        ``name``, and among several name matches the first of ``mailboxes()``
        wins. References are compared with the listed (encoded) form.
        """
        needle = str(ref or "").strip()
        if not needle:
            return None
        folded = needle.casefold()
        account = str(account_uuid or "").casefold()
        candidates = [
            row for row in self.folders([account]) if row["account_uuid"].casefold() == account
        ]
        found: MailboxRow | None = None
        if folded == INBOX.casefold():
            found = next((row for row in candidates if row["is_inbox"]), None)
        else:
            found = next(
                (
                    row
                    for row in candidates
                    if folded
                    in (row["path"].casefold(), row["url"].casefold(), unquote(row["url"]).casefold())
                ),
                None,
            ) or next((row for row in candidates if folded == row["name"].casefold()), None)
        return MailboxRow(**found) if found is not None else None

    def entry_address(self, entry_id: Any) -> str:
        """Address of the account whose user has this EntryID; ``""`` when none.

        An empty EntryID has no address and reads no identity. The result is
        remembered per normalised EntryID for the rest of the command, so each
        EntryID is compared at most once with each identity.
        """
        key = entry_key(entry_id)
        if not key:
            return ""
        cached = self._exchange_entry_cache.get(key)
        if cached is not None:
            return cached
        address = ""
        for identity, smtp in self._identities():
            if self._compare_entry_ids(key, identity):
                address = smtp
                break
        self._exchange_entry_cache[key] = address
        return address

    def recipient_entry_address(self, recipient: ReadOnlyCom) -> str:
        """Address of a recipient by its ``EntryID``; ``""`` when it cannot be read."""
        try:
            entry_id = recipient.EntryID
        except ComCallError:
            return ""
        return self.entry_address(entry_id)

    def _identities(self) -> list[tuple[str, str]]:
        """``(user EntryID, address)`` of the Exchange accounts, read once per command.

        Only an Exchange account with an address and a readable user EntryID is
        kept; one that fails is left out without an error or a warning.
        Identities stay in ``Account`` order and the first match decides.
        """
        if self._exchange_identities is None:
            self._exchange_identities = exchange_identities(self._app().Session)
        return self._exchange_identities

    def _compare_entry_ids(self, first: str, second: str) -> bool:
        """``NameSpace.CompareEntryIDs``: a COM failure means no match for that pair."""
        try:
            return bool(self._app().Session.CompareEntryIDs(first, second))
        except ComCallError:
            return False

    def close(self) -> None:
        """Drop the profile, walked folders and folder proxies."""
        self._stores = None
        self._store_folders = {}
        self._folder_objects = {}
        self._counters = {}
        self._exchange_identities = None
        self._exchange_entry_cache = {}
