"""``.emlx`` path resolution and parsing entry points.

Resolves ``uid -> path`` with an O(1) formula (version uuid + decimal shards),
falls back to a recursive search only when the formula misses, and exposes the
public parsing and attachment entry points over ``emlx_parse``.

Never writes anything and never triggers an attachment download.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from mailquery_plugins.apple_mail.emlx_parse import (
    ATTACHMENT_CHUNK_SIZE,
    AUTHENTICATION_RESULTS_HEADER,
    HEADER_NAMES,
    HEADER_READ_LIMIT,
    REPLY_TO_HEADER,
    W_BODY_UNREADABLE,
    W_EMLX_CORRUPT,
    W_EMLX_MISSING,
    AttachmentReadError,
    EmlxAttachment,
    EmlxAttachments,
    EmlxHeaders,
    EmlxMessage,
    _add_warning,
    _attachment_names,
    _extract_body,
    _extract_headers,
    _header_block,
    _parse_header_block,
    _parse_message,
    _parse_trailer,
    _reply_evidence,
    _sender_headers,
    _smime_kind,
    _split_container,
    _unparsed,
    _unreadable_headers,
    _warning,
    attachment_stream,
    external_attachment_path,
    parse_attachments,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery_plugins.apple_mail.store import EnvelopeStore, Mailbox

#: Suffixes tried by the O(1) formula, in priority order.
_EMLX_SUFFIXES: tuple[str, ...] = (".emlx", ".partial.emlx")

__all__ = [
    "ATTACHMENT_CHUNK_SIZE",
    "AUTHENTICATION_RESULTS_HEADER",
    "AttachmentReadError",
    "EmlxAttachment",
    "EmlxAttachments",
    "EmlxHeaders",
    "EmlxMessage",
    "HEADER_NAMES",
    "HEADER_READ_LIMIT",
    "REPLY_TO_HEADER",
    "W_BODY_UNREADABLE",
    "W_EMLX_CORRUPT",
    "W_EMLX_MISSING",
    "attachment_stream",
    "external_attachment_path",
    "parse_attachments",
    "parse_emlx",
    "parse_emlx_headers",
    "resolve_path",
]


# --------------------------------------------------------------------------- #
# Path resolution
# --------------------------------------------------------------------------- #


def resolve_path(store: "EnvelopeStore", mailbox: "Mailbox", uid: int) -> Path | None:
    """Return the ``.emlx``/``.partial.emlx`` path for ``uid`` or ``None``.

    The primary lookup is the O(1) formula::

        <mailbox_dir>/<version_uuid>/Data/<shards>/Messages/<uid>.emlx

    where ``<shards>`` are the decimal digits of ``uid // 1000`` from the least
    significant to the most significant (so ``uid < 1000`` has no shards). The
    ``.partial.emlx`` variant is tried second.

    A recursive search runs **only** when the formula misses, and the result is
    ``None`` when no file exists. This function never writes anything.
    """
    mailbox_dir = Path(store.mailbox_dir(mailbox))
    version_uuid = _version_uuid(store)
    data_dir = mailbox_dir / version_uuid / "Data" / Path(*_shard_parts(uid))
    for suffix in _EMLX_SUFFIXES:
        candidate = data_dir / "Messages" / f"{uid}{suffix}"
        if candidate.is_file():
            return candidate
    return _search_recursively(mailbox_dir, uid)


def _version_uuid(store: "EnvelopeStore") -> str:
    """Return ``store.version.version_uuid`` (the ``StoreVersion`` attribute).

    This is the only supported location: ``EnvelopeStore`` exposes the
    :class:`mailquery_plugins.apple_mail.store.StoreVersion` passed to its
    constructor as the public ``.version`` attribute.
    """
    return str(store.version.version_uuid)


def _shard_parts(uid: int) -> tuple[str, ...]:
    """Return the decimal shards of ``uid // 1000``, least significant first.

    ``830 -> ()``, ``2714 -> ("2",)``, ``79658 -> ("9", "7")``.
    """
    if uid < 1000:
        return ()
    return tuple(reversed(str(uid // 1000)))


def _search_recursively(mailbox_dir: Path, uid: int) -> Path | None:
    """Recursive fallback used only when the O(1) formula misses."""
    try:
        for suffix in _EMLX_SUFFIXES:
            matches = sorted(
                candidate
                for candidate in mailbox_dir.rglob(f"{uid}{suffix}")
                if candidate.is_file()
            )
            if matches:
                return matches[0]
    except OSError:  # unreadable/absent mailbox directories are simply a miss
        return None
    return None


# --------------------------------------------------------------------------- #
# Public parsing entry points
# --------------------------------------------------------------------------- #


def parse_emlx(path: Path) -> EmlxMessage:
    """Parse an ``.emlx`` file without modifying it.

    The container is ``<length line>`` + ``<length>`` bytes of RFC 5322/MIME
    payload + an optional plist trailer. Corrupt or unreadable files never
    raise: they come back with ``readable=False`` and a warning, recovered as
    far as possible (the MIME block up to the plist trailer, best effort).
    """
    path = Path(path)
    partial = path.name.endswith(".partial.emlx")
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        detail = exc.strerror or str(exc) or exc.__class__.__name__
        return _unparsed(
            path,
            partial,
            (_warning(W_BODY_UNREADABLE, f"cannot read .emlx file ({detail})"),),
            available=False,
        )

    if not data:
        return _unparsed(
            path,
            partial,
            (_warning(W_EMLX_CORRUPT, "empty .emlx file"),),
        )

    warnings: list[str] = []
    payload, trailer, clean = _split_container(data)
    # The trailer is parsed tolerantly: a missing or foreign one is fine.
    _parse_trailer(trailer)
    if not clean:
        _add_warning(
            warnings,
            W_EMLX_CORRUPT,
            "malformed .emlx length line; recovered the MIME block best effort",
        )
    if not payload:
        _add_warning(warnings, W_EMLX_CORRUPT, "no MIME payload found")
        return _unparsed(path, partial, tuple(warnings))

    message = _parse_message(payload)
    if message is None:
        _add_warning(warnings, W_EMLX_CORRUPT, "MIME payload could not be parsed")
        return _unparsed(path, partial, tuple(warnings))

    headers = _extract_headers(message)
    authentication_results, reply_to = _sender_headers(message)
    attachments = _attachment_names(message)

    smime = _smime_kind(message)
    if smime is not None:
        _add_warning(
            warnings,
            W_BODY_UNREADABLE,
            f"S/MIME {smime} content is not supported",
        )
        return EmlxMessage(
            path=path,
            partial=partial,
            headers=headers,
            body_text="",
            body_html=None,
            attachments=attachments,
            available=True,
            readable=False,
            warnings=tuple(warnings),
            authentication_results=authentication_results,
            reply_to=reply_to,
        )

    if not message.keys():
        _add_warning(warnings, W_EMLX_CORRUPT, "MIME payload has no headers")
        return EmlxMessage(
            path=path,
            partial=partial,
            headers=headers,
            body_text="",
            body_html=None,
            attachments=attachments,
            available=True,
            readable=False,
            warnings=tuple(warnings),
            authentication_results=authentication_results,
            reply_to=reply_to,
        )

    body_text, body_html = _extract_body(message)
    return EmlxMessage(
        path=path,
        partial=partial,
        headers=headers,
        body_text=body_text,
        body_html=body_html,
        attachments=attachments,
        available=True,
        readable=True,
        warnings=tuple(warnings),
        authentication_results=authentication_results,
        reply_to=reply_to,
        reply_evidence=_reply_evidence(message),
    )


def parse_emlx_headers(path: Path) -> EmlxHeaders:
    """Read only the header block of an ``.emlx`` file.

    The block starts after the container length line and ends at the first
    empty line; at most :data:`HEADER_READ_LIMIT` bytes are read from the file,
    so a large body is never loaded. Folded header lines are unfolded. This
    never raises: a missing or unreadable file, or a length line that cannot be
    parsed, yields empty headers with ``read=False``.
    """
    path = Path(path)
    try:
        with open(path, "rb") as handle:
            data = handle.read(HEADER_READ_LIMIT)
    except OSError:
        return _unreadable_headers()
    if not data:
        return _unreadable_headers()
    line_end = data.find(b"\n")
    if line_end < 0:
        return _unreadable_headers()
    try:
        declared_length = int(data[:line_end].strip())
    except ValueError:
        return _unreadable_headers()
    if declared_length <= 0:
        return _unreadable_headers()
    message = _parse_header_block(_header_block(data[line_end + 1 :]))
    if message is None:
        return _unreadable_headers()
    authentication_results, reply_to = _sender_headers(message)
    return EmlxHeaders(
        headers=_extract_headers(message),
        authentication_results=authentication_results,
        reply_to=reply_to,
        read=True,
    )
