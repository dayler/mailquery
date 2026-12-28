"""Backend protocol v1 and common-model row types.

Rows are plain ``dict`` values typed with ``TypedDict``. :class:`MailBackend` is
the contract every driver implements: ``driver``, ``plugin_api`` and
``capabilities`` metadata, the native part of the uid and its order key, and the
attachment metadata/stream operations. The contract uid is the opaque prefixed
``str`` of :mod:`mailquery.uid`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any, NotRequired, Sequence, TypedDict

from mailquery.output import QuoteSegment

if TYPE_CHECKING:
    from mailquery.plugins import Capabilities

#: Contract uid: an opaque ``"<driver>:<native_id>"`` string.
Uid = str


class ExcludedStoreError(LookupError):
    """``find_message``: the uid belongs to a store outside the declared scope.

    ``entry`` is a mapping ``{label, path, reason}`` that identifies the store;
    the core reports it as ``E_ACCOUNT_NOT_IN_SCOPE`` with the reason.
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
    #: Why the core must omit this declared account instead of failing on it.
    excluded_reason: NotRequired[str | None]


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
    """Message metadata row of the common model.

    Every listing row carries ``native_order_key``: a string the
    core compares as an integer when the driver capability ``native_order`` is
    ``numeric`` and as text when it is ``text``.
    """

    uid: Uid
    native_order_key: str
    dedupe_key: str | int | None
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
    """Where the body came from.

    ``location`` is the driver's locator of the source (a path, URL or message
    identifier) or ``None`` when the driver has none; ``partial`` is true when
    only part of the body could be read.
    """

    location: str | None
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
    #: Raw HTML body (several HTML parts already joined), or ``None``.
    body_html: NotRequired[str | None]


class HeaderRow(TypedDict):
    """Result of the optional ``load_headers`` hook of a driver.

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

    @classmethod
    def check_compatibility(cls) -> None:
        """Raise :class:`~mailquery.plugins.PluginError` when the driver cannot run.

        The default does nothing: a driver with no platform or dependency
        requirements is compatible everywhere.
        """
        return None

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
        """Declared capability map with ``execution`` (``worker_thread`` by default)."""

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

    @abstractmethod
    def mailboxes(self) -> Sequence[MailboxRow]:
        """Folders ``{id, account_uuid, name, path, url, is_inbox, is_aggregate, total, unread}``.

        Counters are searchable items, without deleted ones.
        """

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
    def membership(self, uids: Sequence[Uid]) -> dict[Uid, set[Any]]:
        """Folders each uid belongs to (for dedupe and the result ``mailbox``)."""

    @abstractmethod
    def duplicate_counts(self, mailbox_ids: Sequence[Any]) -> dict[Any, int]:
        """Copies per global message key (for ``duplicate_count``)."""

    @abstractmethod
    def recipients(self, uids: Sequence[Uid]) -> dict[Uid, Any]:
        """Recipients (to/cc) per uid."""

    @abstractmethod
    def attachment_names(self, uid: Uid) -> list[str]:
        """Attachment names of one message."""

    @abstractmethod
    def find_message(
        self, uid: Uid
    ) -> tuple[MessageRow, MailboxRow | None] | None:
        """Message row and its folder, or ``None``; the core checks the account is declared.

        Raises :class:`ExcludedStoreError` when the uid identifies an excluded store.
        """

    @abstractmethod
    def load_body(self, row: MessageRow) -> BodyRow:
        """``{available, readable, partial, headers, body_text, attachments, source, warnings}``.

        Never triggers downloads; S/MIME yields ``readable=False`` without reading content.
        """

    def load_headers(self, row: MessageRow) -> HeaderRow | None:
        """Optional: sender headers of one message without reading its body.

        Returns ``None`` when the driver does not implement the hook; a driver
        that implements it returns the header values and whether the header
        block could be read.
        """
        return None

    @abstractmethod
    def parse_native_id(self, native_id: str) -> int | str:
        """Validate the native part of a prefixed uid and return the native uid.

        Pure and offline: it never opens the client or the store, so the core can
        validate a uid before creating the home or reading the config.
        """

    def attachments(self, uid: Uid) -> list[AttachmentMetadataRow]:
        """Ordered attachment metadata of one message.

        Implemented by the built-in adapters; plugins must provide it (API 1).
        """
        raise NotImplementedError("the driver does not implement attachment metadata")

    def attachment_stream(self, uid: Uid, index: int) -> Iterator[bytes]:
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
