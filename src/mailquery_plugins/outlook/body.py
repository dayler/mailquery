"""Outlook message bodies and transport headers.

``load_body`` reads one item in this order and never downloads anything:
S/MIME (from the remembered message class) is reported without opening the
item; a missing or unopenable item gets a ``W_BODY_UNREADABLE`` warning; a
header-only item gets ``W_BODY_NOT_LOCAL``; an HTML item returns its raw
``body_html`` and an empty ``body_text`` so the core applies the common HTML
conversion, hidden-content warning and quote splitting; any other format
returns its plain text. It also reports the transport headers (missing for
internal mail), the visible attachment names of ``show``, and whether the
item carries reply evidence.

``load_headers`` reads only the transport headers, without touching the body
or the attachments, and never raises. ``load_snippet`` is the body read for
``search`` and ``new`` without attachment names.
"""

from __future__ import annotations

import re
from typing import Any

from mailquery.plugins import BodyRow, HeaderRow, MessageRow

from .attachments import visible_attachment_names
from .com_proxy import (
    PR_CONVERSATION_INDEX,
    PR_IN_REPLY_TO_ID,
    PR_INTERNET_REFERENCES,
    PR_TRANSPORT_MESSAGE_HEADERS,
    ComCallError,
    ReadOnlyCom,
)
from .messages import (
    ITEM_UNOPENABLE_HRESULTS,
    OL_FORMAT_HTML,
    OL_HEADER_ONLY,
    UNOPENABLE,
    MessagesService,
    get_property,
    is_smime_class,
    text,
)

#: Headers of ``show``, read from the transport headers when present.
SHOW_HEADER_NAMES = ("From", "To", "Cc", "Subject", "Date", "Message-ID")
#: Sender headers whose first occurrence carries the sender signals.
AUTHENTICATION_RESULTS_HEADER = "Authentication-Results"
REPLY_TO_HEADER = "Reply-To"
#: Length, in bytes, of the conversation index of a message that starts a thread.
CONVERSATION_INDEX_HEADER_BYTES = 22
#: Warnings of ``load_body`` and ``show``.
SMIME_ENCRYPTED_WARNING = "W_BODY_UNREADABLE: S/MIME encrypted content is not supported"
SMIME_SIGNED_WARNING = "W_BODY_UNREADABLE: S/MIME signed content is not supported"

#: A folded header line: CRLF or LF followed by a space or a tab.
_FOLDED_LINE = re.compile(r"\r?\n(?=[ \t])")


def _body_parts(item: ReadOnlyCom) -> tuple[str, str | None]:
    """Plain body text and raw HTML body of an item.

    The item's ``BodyFormat`` selects the body: an HTML item returns its raw
    ``HTMLBody`` (unprocessed) with an empty plain text, so the core applies the
    common HTML conversion, hidden-content warning and quote splitting. Any
    other value, ``None`` and a failed COM read of ``BodyFormat`` or
    ``HTMLBody`` fall back to the plain ``Body``, stripped; a failed read of
    ``Body`` too gives an empty plain body.
    """
    try:
        body_format = item.BodyFormat
    except AttributeError:
        body_format = None
    except ComCallError:
        body_format = None
    if body_format == OL_FORMAT_HTML:
        try:
            html = text(item.HTMLBody)
        except (AttributeError, ComCallError):
            pass
        else:
            return "", html
    try:
        return text(item.Body).strip(), None
    except (AttributeError, ComCallError):
        return "", ""


def _reply_evidence(item: ReadOnlyCom) -> bool:
    """Whether the item says it answers an earlier message.

    Any ``PR_IN_REPLY_TO_ID`` or ``PR_INTERNET_REFERENCES`` value counts, and so
    does a conversation index longer than the 22-byte header of a thread root.
    """
    accessor = item.PropertyAccessor
    for schema in (PR_IN_REPLY_TO_ID, PR_INTERNET_REFERENCES):
        if text(get_property(accessor, schema)).strip():
            return True
    return _conversation_index_bytes(
        get_property(accessor, PR_CONVERSATION_INDEX)
    ) > CONVERSATION_INDEX_HEADER_BYTES


def _conversation_index_bytes(value: Any) -> int:
    """Length in bytes of a conversation index, whatever form it arrives in."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return len(bytes(value))
    if isinstance(value, str):
        try:
            return len(bytes.fromhex(value.strip()))
        except ValueError:
            return 0
    return 0


def _transport_headers(raw: Any) -> tuple[dict[str, str], str | None, str | None]:
    """Headers of ``PR_TRANSPORT_MESSAGE_HEADERS``; ``({}, None, None)`` without it.

    Returns the six values ``show`` emits, the unfolded first
    ``Authentication-Results`` and the unfolded ``Reply-To``. Internal mail has
    no transport headers: ``show`` then synthesizes them from the item's
    properties and recipients and the sender signals are absent.
    """
    value = text(raw)
    if not value.strip():
        return {}, None, None
    from email import policy as email_policy  # lazy: ~15 ms, only needed by show
    from email.parser import HeaderParser

    try:
        parsed = HeaderParser(policy=email_policy.default).parsestr(value)
    except Exception:  # noqa: BLE001 - malformed headers never break show
        return {}, None, None
    headers: dict[str, str] = {}
    for name in SHOW_HEADER_NAMES:
        try:
            item = parsed.get(name)
        except Exception:  # noqa: BLE001 - a malformed header is treated as missing
            item = None
        headers[name] = str(item).strip() if item is not None else ""
    return headers, _first_header(parsed, AUTHENTICATION_RESULTS_HEADER), _first_header(
        parsed, REPLY_TO_HEADER
    )


def _first_header(message: Any, name: str) -> str | None:
    """Unfolded value of the first header called ``name``, or ``None``."""
    try:
        values = message.get_all(name)
    except Exception:  # noqa: BLE001 - malformed headers never break the read
        return None
    if not values:
        return None
    return _unfolded(str(values[0]))


def _unfolded(value: str) -> str | None:
    """One header value without its folded line breaks, or ``None`` when empty."""
    unfolded = _FOLDED_LINE.sub("", value).strip()
    return unfolded or None


def _body(
    available: bool,
    readable: bool,
    headers: dict[str, str],
    body_text: str,
    attachments: list[dict[str, str]],
    warnings: list[str],
    *,
    body_html: str | None = None,
    authentication_results: str | None = None,
    reply_to: str | None = None,
    reply_evidence: bool = False,
) -> BodyRow:
    """A ``load_body`` result: ``partial`` always false and no source location."""
    return {
        "available": available,
        "readable": readable,
        "partial": False,
        "headers": headers,
        "body_text": body_text,
        "attachments": attachments,  # type: ignore[typeddict-item]
        "source": {"location": None, "partial": False},
        "warnings": warnings,
        "body_html": body_html,
        "authentication_results": authentication_results,
        "reply_to": reply_to,
        "reply_evidence": reply_evidence,
    }


def _unread_headers() -> HeaderRow:
    """Header row of an item whose headers are not read."""
    return {
        "headers": {},
        "authentication_results": None,
        "reply_to": None,
        "read": False,
    }


def _unavailable_body(warning: str) -> BodyRow:
    """Header-only, missing or unopenable item: ``false/false/false`` and the reason."""
    return _body(False, False, {}, "", [], [warning])


def _smime_body(message_class: Any) -> BodyRow:
    """S/MIME item: ``true/false/false`` without reading any content."""
    signed = "signed" in text(message_class).casefold()
    return _body(
        True, False, {}, "", [], [SMIME_SIGNED_WARNING if signed else SMIME_ENCRYPTED_WARNING]
    )


def _unopenable_warning(uid: str) -> str:
    return f"W_BODY_UNREADABLE: the Outlook item for uid {uid} cannot be opened"


class BodyService:
    """Body and header reads over one Outlook backend's opened items."""

    def __init__(self, messages: MessagesService) -> None:
        self._messages = messages

    def load_body(self, row: MessageRow) -> BodyRow:
        """Body of one item, in this order (never downloads).

        1. S/MIME (the remembered ``MessageClass``) gives ``available=True``,
           ``readable=False`` and the S/MIME warning, without opening the item.
        2. Item not found or that cannot be opened gives ``W_BODY_UNREADABLE``.
        3. Header-only item (``DownloadState``) gives ``W_BODY_NOT_LOCAL``;
           nothing else of the item is read.
        4. HTML item gives its raw ``body_html`` (the core converts it to text
           and reports ``W_HTML_NO_TEXT`` and hidden characters); other formats
           give their plain ``body_text``.
        5. Names of the visible attachments and the transport headers (missing
           for internal mail: ``{}``, and ``show`` synthesizes them), with the
           first ``Authentication-Results`` and ``Reply-To``.

        ``partial`` and ``source.partial`` are always ``False`` and
        ``source.location`` is ``None``.
        """
        return self._load_body(row, details=True)

    def load_headers(self, row: MessageRow) -> HeaderRow:
        """Read only the transport headers of one item (never downloads).

        An S/MIME item is not opened and gives empty headers with ``read=False``.
        Any other item is opened and only ``PR_TRANSPORT_MESSAGE_HEADERS`` is
        read: the body, the HTML body and the attachments are untouched. A
        failure to open the item or to read the property gives empty headers
        with ``read=False`` and never raises.
        """
        uid = str(row.get("uid") or "")
        if is_smime_class(self._messages.message_class_of(row)):
            return _unread_headers()
        try:
            item = self._messages.open_item(self._messages.entry_id(uid)) if uid else None
            if item is None or item is UNOPENABLE:
                return _unread_headers()
            raw = get_property(item.PropertyAccessor, PR_TRANSPORT_MESSAGE_HEADERS)
        except Exception:  # noqa: BLE001 - a header read never breaks the command
            return _unread_headers()
        headers, authentication_results, reply_to = _transport_headers(raw)
        return {
            "headers": headers,
            "authentication_results": authentication_results,
            "reply_to": reply_to,
            "read": True,
        }

    def load_snippet(self, row: MessageRow) -> BodyRow:
        """Body and sender headers for ``search``/``new``, without attachment names."""
        return self._load_body(row, details=False)

    def _load_body(self, row: MessageRow, *, details: bool) -> BodyRow:
        """:meth:`load_body`; without ``details`` the attachment names are not read."""
        uid = str(row.get("uid") or "")
        entry_id = self._messages.entry_id(uid)
        message_class = self._messages.message_class_of(row) or None
        if is_smime_class(message_class):
            return _smime_body(message_class)
        item = self._messages.open_item(entry_id) if uid else None
        if item is None:
            return _unavailable_body(
                f"W_BODY_UNREADABLE: the Outlook item for uid {self._messages.uid_part(entry_id)} "
                "was not found"
            )
        if item is UNOPENABLE:
            return _unavailable_body(_unopenable_warning(self._messages.uid_part(entry_id)))
        if message_class is None:
            message_class = item.MessageClass
            if is_smime_class(message_class):
                return _smime_body(message_class)
        try:
            if item.DownloadState == OL_HEADER_ONLY:
                return _unavailable_body(
                    f"W_BODY_NOT_LOCAL: only the headers of uid "
                    f"{self._messages.uid_part(entry_id)} are stored locally; "
                    "the body is never downloaded"
                )
            body_text, body_html = _body_parts(item)
            attachments: list[dict[str, str]] = []
            headers, authentication_results, reply_to = _transport_headers(
                get_property(item.PropertyAccessor, PR_TRANSPORT_MESSAGE_HEADERS)
            )
            if details:
                attachments = [{"name": name} for name in visible_attachment_names(item)]
        except ComCallError as exc:
            if exc.hresult in ITEM_UNOPENABLE_HRESULTS:
                return _unavailable_body(_unopenable_warning(self._messages.uid_part(entry_id)))
            raise
        return _body(
            True,
            True,
            headers,
            body_text,
            attachments,
            [],
            body_html=body_html,
            authentication_results=authentication_results,
            reply_to=reply_to,
            reply_evidence=_reply_evidence(item),
        )
