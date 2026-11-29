"""Backend protocol v1 and common-model row types.

``search.py`` and ``config.py`` depend only on :class:`MailBackend`. Rows are
plain ``dict`` values typed with ``TypedDict``; the message-row keys are the
ones ``search.py`` uses today.

:class:`MailBackend` is the contract every driver implements: ``driver``,
``plugin_api`` and ``capabilities`` metadata, the native part of the uid and its
order key, and the attachment metadata/stream operations. The contract uid is the
opaque prefixed ``str`` of :mod:`mailquery.uid`; the built-in adapters still
exchange the legacy native uid (``int`` for Apple Mail, upper-case hex ``str`` for
Outlook), so the transitional :data:`LegacyUid` alias keeps their values and
signatures honest.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any, NotRequired, Sequence, TypedDict

from mailquery.output import QuoteSegment
from mailquery.plugins import Capabilities

#: Contract uid: an opaque ``"<driver>:<native_id>"`` string.
Uid = str

#: Transitional alias for the native uid the built-in adapters still exchange.
LegacyUid = int | str


class ExcludedStoreError(LookupError):
    """``find_message``: the uid belongs to an excluded store.

    ``entry`` is that store's ``excluded_stores()`` entry ``{label, path, reason}``;
    the core reports it as ``E_ACCOUNT_NOT_IN_SCOPE`` with the reason. Only a
    backend that excludes stores (Outlook) raises it.
    """

    def __init__(self, entry: dict[str, Any]) -> None:
        super().__init__(entry.get("reason"))
        self.entry = entry


class MessageNotFound(LookupError):
    """``find_message``: the driver knows the message does not exist.

    ``hint`` is the actionable text the command shows with its not-found error;
    the core keeps the ``E_USAGE`` code, the message and the uid format. A plugin
    that raises it is reported as ``E_PLUGIN_FAILED``.
    """

    def __init__(self, hint: str = "") -> None:
        super().__init__(hint)
        self.hint = hint


class AccountRow(TypedDict):
    """Candidate account: one row of ``accounts()``."""

    uuid: str
    label: str
    email: str | None
    local: bool
    # Optional extras of backends whose label source differs from their store
    # (Apple Mail): position among the accounts that have folders (``None`` when
    # the account has none) and whether a label entry exists for it.
    store_index: NotRequired[int | None]
    labelled: NotRequired[bool]
    # Outlook only: the row is an excluded store, not a candidate; the value is
    # its ``excluded_stores()`` entry ``{label, path, reason}``. ``[scope]`` keys
    # resolve against these rows too, so a declared account that is excluded is
    # reported instead of being unknown. ``uuid`` is ``None`` when the
    # store could not be read (reason ``unavailable``).
    excluded: NotRequired[dict[str, Any]]


class MailboxRow(TypedDict):
    """Mailbox/folder: one row of ``mailboxes()``; ``id`` is never exposed in JSON."""

    id: Any
    account_uuid: str
    name: str
    path: str
    url: str
    is_inbox: bool
    is_aggregate: bool
    total: int
    unread: int


class MessageRow(TypedDict, total=False):
    """Message metadata row, with the keys currently produced for ``search.py``.

    Every listing row carries ``native_order_key``: a string the
    core compares as an integer when the driver capability ``native_order`` is
    ``numeric`` and as text when it is ``text``.
    """

    uid: LegacyUid
    native_order_key: str
    global_message_id: int
    subject: str
    sender_name: str
    sender_address: str
    date_sent: float | None
    date_received: float | None
    mailbox_id: Any
    read: int
    flagged: int
    size: int
    message_id: str
    #: Optional conversation identifier of the driver, without its prefix
    #: (``None`` when the driver has none).
    conversation_id: str | None
    has_attachments: bool
    # Outlook only: the item's MessageClass, so that ``load_body`` knows an
    # S/MIME item without opening it.
    message_class: str


class AttachmentRow(TypedDict):
    """Attachment entry of a body."""

    name: str


class AttachmentMetadataRow(TypedDict):
    """Ordered attachment metadata a driver returns for one message.

    ``index`` is the 1-based, stable position shared by ``show`` and
    ``attachment``; ``size_bytes`` is the expected size when the driver knows it
    (``None`` otherwise); ``native_order_key`` orders attachments within the
    message; ``unavailable_reason`` is ``not_local``, ``not_downloaded``,
    ``unsupported`` or ``network`` when the attachment cannot be recovered
    (``None`` when it is available).
    """

    index: int
    name: str
    size_bytes: int | None
    native_order_key: str
    unavailable_reason: str | None


class BodySource(TypedDict):
    """Where the body came from (Outlook: ``partial=False``, ``emlx_path=None``)."""

    emlx_path: str | None
    partial: bool


class BodyRow(TypedDict):
    """Result of ``load_body``.

    Most keys are required; the trailing ones are optional. A driver that reads
    the HTML body reports the characters its hidden elements omitted, and a
    driver that reads the sender headers reports the first
    ``Authentication-Results`` and ``Reply-To``. A native driver also reports
    the quote segments of the converted body and whether it found reply
    evidence. A plugin provides none of the optional keys and the core reads
    them with ``.get``.
    """

    available: bool
    readable: bool
    partial: bool
    headers: dict[str, str]
    body_text: str
    attachments: list[AttachmentRow]
    source: BodySource
    warnings: list[str]
    hidden_chars: NotRequired[int]
    authentication_results: NotRequired[str | None]
    reply_to: NotRequired[str | None]
    quote_segments: NotRequired[tuple[QuoteSegment, ...]]
    reply_evidence: NotRequired[bool]


class HeaderRow(TypedDict):
    """Result of the optional ``load_headers`` hook of the built-in adapters.

    ``headers`` carries the six header values ``show`` emits (empty strings when
    the message has none), ``authentication_results`` is the unfolded value of
    the first ``Authentication-Results`` header and ``reply_to`` the unfolded
    ``Reply-To``; both are ``None`` when the header is absent. ``read`` is
    ``False`` when the header block could not be read (missing file, S/MIME or
    a failed COM read), so the core can tell "no headers" from "not read".
    """

    headers: dict[str, str]
    authentication_results: str | None
    reply_to: str | None
    read: bool


class MailBackend(ABC):
    """Backend protocol v1: operations and metadata every driver implements."""

    #: Contract metadata. Built-in adapters override them with class attributes.
    @property
    @abstractmethod
    def driver(self) -> str:
        """Driver identifier: ``"apple_mail"``, ``"outlook"`` or the plugin's name."""

    @property
    @abstractmethod
    def plugin_api(self) -> int:
        """Plugin API version implemented by the driver; always ``1``."""

    @property
    @abstractmethod
    def capabilities(self) -> Capabilities:
        """Declared capability map ``{network, readonly, body_local, attachments, native_order}``."""

    @property
    def native_order(self) -> str:
        """Native ordering mode of the driver: ``numeric`` or ``text``."""
        return str(self.capabilities["native_order"])

    @abstractmethod
    def describe(self) -> dict[str, Any]:
        """Version data for logs and ``doctor``."""

    @abstractmethod
    def accounts(self) -> list[AccountRow]:
        """Candidate accounts ``{uuid, label, email, local}``; base of ``[scope]`` resolution."""

    @property
    @abstractmethod
    def labels_available(self) -> bool:
        """Whether account labels are available (always ``True`` on Outlook)."""

    @abstractmethod
    def mailboxes(self) -> Sequence[MailboxRow]:
        """Folders ``{id, account_uuid, name, path, url, is_inbox, is_aggregate, total, unread}``.

        Counters are searchable items, without deleted ones.
        """

    @abstractmethod
    def excluded_stores(self) -> list[dict[str, Any]]:
        """Excluded stores ``[{label, path, reason}]``; always ``[]`` on Apple Mail."""

    @abstractmethod
    def resolve_mailbox(self, account_uuid: str, ref: str) -> MailboxRow | None:
        """Folder for ``ref`` (name, path, URL or ``INBOX`` alias, case-insensitive) or ``None``."""

    @abstractmethod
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
        """Metadata rows of the common model; each row carries ``native_order_key``."""

    @abstractmethod
    def membership(self, uids: Sequence[LegacyUid]) -> dict[LegacyUid, set[Any]]:
        """Folders each uid belongs to (for dedupe and the result ``mailbox``)."""

    @abstractmethod
    def duplicate_counts(self, mailbox_ids: Sequence[Any]) -> dict[Any, int]:
        """Copies per global message key (for ``duplicate_count``)."""

    @abstractmethod
    def recipients(self, uids: Sequence[LegacyUid]) -> dict[LegacyUid, Any]:
        """Recipients (to/cc) per uid."""

    @abstractmethod
    def attachment_names(self, uid: LegacyUid) -> list[str]:
        """Attachment names of one message."""

    @abstractmethod
    def find_message(
        self, uid: LegacyUid
    ) -> tuple[MessageRow, MailboxRow | None] | None:
        """Message row and its folder, or ``None``; the core checks the account is declared.

        Raises :class:`ExcludedStoreError` when the uid identifies an excluded store.
        """

    @abstractmethod
    def load_body(self, row: MessageRow) -> BodyRow:
        """``{available, readable, partial, headers, body_text, attachments, source, warnings}``.

        Never triggers downloads; S/MIME yields ``readable=False`` without reading content.
        """

    @abstractmethod
    def parse_uid(self, text: Any) -> LegacyUid:
        """Legacy backend uid from user text (int on Apple Mail, upper-case hex on Outlook).

        Transitional (the core parses the prefixed uid with
        :mod:`mailquery.uid`); raises ``E_USAGE`` on invalid input.
        """

    @abstractmethod
    def parse_native_id(self, native_id: str) -> LegacyUid:
        """Validate the native part of a prefixed uid and return the legacy uid.

        Pure and offline: it never opens the client or the store, so the core can
        validate a uid before creating the home or reading the config.
        """

    def attachments(self, uid: LegacyUid) -> list[AttachmentMetadataRow]:
        """Ordered attachment metadata of one message.

        Implemented by the built-in adapters; plugins must provide it (API 1).
        """
        raise NotImplementedError("the driver does not implement attachment metadata")

    def attachment_stream(self, uid: LegacyUid, index: int) -> Iterator[bytes]:
        """Decoded bytes of the attachment ``index`` (1-based) of one message.

        Implemented by the built-in adapters; plugins must provide it (API 1).
        The core never lets the driver write to the attachment cache.
        """
        raise NotImplementedError("the driver does not implement attachment streams")

    @abstractmethod
    def doctor_checks(self) -> list[dict[str, Any]]:
        """Backend environment checks for ``doctor`` (common ones are added by ``cli.py``)."""

    @abstractmethod
    def close(self) -> None:
        """Release the SQLite connection or COM references."""
