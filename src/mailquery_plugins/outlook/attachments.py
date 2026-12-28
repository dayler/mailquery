"""Outlook attachments: local metadata, availability and byte streaming.

Attachment metadata is read from local item properties only: nothing is
downloaded and no network is used. A by-value attachment is local; a
by-reference attachment is not stored in the message (``not_downloaded``); a
web reference, embedded message or OLE object is not a recoverable file
(``unsupported``). S/MIME items and messages whose attachments cannot be listed
without downloading raise a message-level unreadable error.

Outlook has no local byte stream: the attachment is a COM object of an already
downloaded item. The single writing operation of the read-only proxy
(``Attachment.SaveAsFile``) copies it to an opaque ``0600`` file inside a
private ``0700`` session directory under the plugin temporary directory; the
stream validates that the materialized path is a regular file inside the
session, yields the bytes in chunks and always removes the file and the session.
It never resolves a reference and never downloads.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterator

from mailquery.plugins import (
    AttachmentMetadataRow,
    MessageRow,
    PluginContext,
    PluginError,
    Reason,
    Uid,
)

from .com_proxy import (
    MAPI_E_NOT_FOUND,
    PR_ATTACHMENT_HIDDEN,
    PR_HASATTACH,
    ComCallError,
    ReadOnlyCom,
)
from .messages import (
    ITEM_NOT_FOUND_HRESULTS,
    OL_HEADER_ONLY,
    OL_FULL_ITEM,
    REPEAT_SEARCH_HINT,
    UNOPENABLE,
    MessagesService,
    get_property,
    is_smime_class,
    text,
)

# OlAttachmentType: a by-value attachment is a copy of the file stored in the item;
# the other values are references, embedded messages or OLE objects.
OL_BY_VALUE = 1
OL_BY_REFERENCE = 4
OL_EMBEDDED_ITEM = 5
OL_OLE = 6

#: Staging directory under the plugin temporary directory.
STAGING_DIR_NAME = "staging"
#: Bytes per chunk yielded by ``attachment_stream``.
_ATTACHMENT_CHUNK_BYTES = 64 * 1024
#: Templates of the attachment protocol errors of this driver.
_ATTACHMENT_SMIME_HINT = "S/MIME attachments cannot be extracted"
_DOWNLOAD_HINT = (
    "open the message in Outlook so it downloads the attachment, then retry"
)
_STAGING_HINT = "check the free space and permissions of the mailquery temporary directory"
_ATTACHMENT_UNREADABLE_LOG = "the attachment is S/MIME or unreadable"
#: Warning of ``show`` when a message has attachments that cannot be listed.
ATTACHMENTS_UNAVAILABLE_WARNING = (
    "W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names cannot "
    "be read because the item could not be read"
)


def _attachment_unreadable(
    reason: Reason, detail: str, hint: str
) -> PluginError:
    """Message-level or per-attachment unreadable error with its closed reason."""
    return PluginError(
        reason,
        hint=hint,
        detail=detail,
        log_message=_ATTACHMENT_UNREADABLE_LOG,
    )


def _attachment_unavailable(reason: str, detail: str, hint: str) -> PluginError:
    """``unavailable`` error of one attachment reason."""
    return PluginError(
        Reason(reason),
        hint=hint,
        detail=detail,
        log_message=f"the attachment is unavailable: {reason}",
    )


def attachment_signal(item: ReadOnlyCom) -> bool:
    """Whether the item reports attachments (``PR_HASATTACH``; no content is read)."""
    return get_property(item.PropertyAccessor, PR_HASATTACH) is True


def visible_attachments(item: ReadOnlyCom) -> list[Any]:
    """Attachment objects of the message in order, without the hidden ones.

    The OOM index is only used to enumerate the collection: the reported
    ``index`` is the 1-based position of the visible list (shared by ``show``
    and ``attachment``), as the core contract requires.
    """
    attachments = item.Attachments
    visible: list[Any] = []
    for position in range(1, int(attachments.Count) + 1):
        attachment = attachments.Item(position)
        if get_property(attachment.PropertyAccessor, PR_ATTACHMENT_HIDDEN) is True:
            continue
        visible.append(attachment)
    return visible


def visible_attachment_names(item: ReadOnlyCom) -> list[str]:
    """``FileName`` (else ``DisplayName``) of each attachment not marked hidden."""
    names: list[str] = []
    attachments = item.Attachments
    for position in range(1, attachments.Count + 1):
        attachment = attachments.Item(position)
        if get_property(attachment.PropertyAccessor, PR_ATTACHMENT_HIDDEN) is True:
            continue
        name = text(attachment.FileName) or text(attachment.DisplayName)
        if name:
            names.append(name)
    return names


def attachment_unavailable_reason(attachment: Any) -> str | None:
    """Local availability of one attachment from its ``OlAttachmentType``.

    A by-value attachment is a copy of the file stored in the item (local). The
    other types are not content of the message: a by-reference attachment points
    to a file outside the store and would have to be fetched from its origin
    (``not_downloaded``); an embedded message or an OLE object is not a
    recoverable file (``unsupported``). When the type cannot be read without
    downloading, the safest reason is ``not_downloaded``.
    """
    try:
        attachment_type = int(attachment.Type)
    except ComCallError:
        return "not_downloaded"
    if attachment_type == OL_BY_VALUE:
        return None
    if attachment_type == OL_BY_REFERENCE:
        return "not_downloaded"
    return "unsupported"


def attachment_size(attachment: Any) -> int | None:
    """Expected size of a local attachment from its ``Size`` property, or ``None``.

    ``Attachment.Size`` (``PR_ATTACH_SIZE``) includes the MAPI property overhead,
    so it is an upper-bound estimate of the decoded bytes, never their exact
    count. The core only uses it for the limits checked before extraction; cache
    hits are verified against the per-message manifest.
    """
    try:
        size = int(attachment.Size)
    except (ComCallError, TypeError, ValueError):
        return None
    return size if size >= 0 else None


def create_staging_file(session: Path) -> Path:
    """Opaque ``0600`` file inside the driver's private staging session."""
    try:
        descriptor, name = tempfile.mkstemp(
            prefix="attachment-", suffix=".bin", dir=session
        )
    except PermissionError as exc:
        raise PluginError(
            Reason.PERMISSION,
            hint=_STAGING_HINT,
            detail="cannot create the attachment staging file",
            log_message="cannot create the attachment staging file",
        ) from exc
    except OSError as exc:
        raise PluginError(
            Reason.UNREADABLE,
            hint=_STAGING_HINT,
            detail=f"cannot create the attachment staging file ({exc.strerror or exc})",
            log_message="cannot create the attachment staging file",
        ) from exc
    os.close(descriptor)
    path = Path(name)
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError as exc:  # pragma: no cover - best effort on foreign filesystems
            raise PluginError(
                Reason.PERMISSION,
                hint=_STAGING_HINT,
                detail="cannot protect the attachment staging file",
                log_message="cannot protect the attachment staging file",
            ) from exc
    return path


def materialize(attachment: Any, path: Path, session: Path) -> None:
    """``Attachment.SaveAsFile`` into ``path`` and the staging path validation.

    The only writing operation of the read-only COM proxy. A COM failure that
    meant "not in the local store" is an unavailable ``not_downloaded`` error;
    any other failure is a corrupt/unreadable error. The materialized path must
    be a regular file inside the staging session: a symlink, a directory or a
    path outside the session is an unavailable ``unsupported`` error, before the
    bytes are read.
    """
    try:
        attachment.SaveAsFile(str(path))
    except ComCallError as exc:
        if exc.hresult in ITEM_NOT_FOUND_HRESULTS or exc.hresult == MAPI_E_NOT_FOUND:
            raise _attachment_unavailable(
                "not_downloaded",
                "the attachment is not available in the local store",
                _DOWNLOAD_HINT,
            ) from exc
        raise _attachment_unreadable(
            Reason.CORRUPT,
            "",
            "the attachment is corrupt and cannot be recovered",
        ) from exc
    try:
        materialized = path.is_file() and not path.is_symlink()
        inside = path.resolve().parent == session.resolve()
    except OSError:  # pragma: no cover - defensive, the path was just created
        materialized, inside = False, False
    if not materialized or not inside:
        raise _attachment_unavailable(
            "unsupported",
            "the attachment cannot be recovered from the local store",
            "restart Outlook and retry; run `mailquery doctor` if it persists",
        )


def _unlink_quietly(path: Path) -> None:
    """Remove the staging file; a failure to clean up never masks the result."""
    try:
        path.unlink()
    except OSError:  # pragma: no cover - the file may already be gone
        pass


class AttachmentsService:
    """Attachment names, metadata and byte streams of one Outlook backend instance."""

    def __init__(self, context: PluginContext, messages: MessagesService) -> None:
        self._context = context
        self._messages = messages
        #: Attachment staging sessions of this instance, removed on ``close`` too.
        self._attachment_sessions: set[Path] = set()

    def attachment_names(self, uid: Uid) -> list[str]:
        """Names of the visible attachments of one item (hidden ones are never listed).

        Nothing is read from an S/MIME item or a header-only one (its content is
        not local), nor from one that cannot be found or opened: ``[]``.
        """
        item = self._open_item(str(uid))
        if item is None or item is UNOPENABLE:
            return []
        if is_smime_class(item.MessageClass) or item.DownloadState == OL_HEADER_ONLY:
            return []
        return visible_attachment_names(item)

    def attachments(self, uid: Uid) -> list[AttachmentMetadataRow]:
        """Ordered attachment metadata of one message.

        Only local properties of the item are read (``Attachments``,
        ``FileName``/``DisplayName``, ``Size`` and ``Type``): nothing is
        downloaded and no network is used. ``index`` is the 1-based order of the
        visible attachments (hidden ones are never listed) and is shared by
        ``show`` and ``attachment``; ``native_order_key`` is the index as
        upper-case hex text.

        Availability follows the attachment type: a by-value copy is local; a
        by-reference attachment is not stored in the message and would have to
        be fetched from its origin (``not_downloaded``); a web reference,
        embedded message or OLE object is not a recoverable file
        (``unsupported``). ``size_bytes`` is ``None`` when it is not local.

        A message-level signal is raised as an unreadable error: S/MIME, an
        unopenable item, or a not fully downloaded item that reports
        attachments (its names cannot be read without downloading).
        """
        item = self._attachment_item(uid)
        if is_smime_class(item.MessageClass):
            raise _attachment_unreadable(
                Reason.SMIME, "", _ATTACHMENT_SMIME_HINT
            )
        if item.DownloadState != OL_FULL_ITEM:
            if attachment_signal(item):
                raise _attachment_unreadable(
                    Reason.UNREADABLE,
                    "the attachments are not available in the local store and "
                    "cannot be listed without downloading the message",
                    _DOWNLOAD_HINT,
                )
            return []
        rows: list[AttachmentMetadataRow] = []
        for index, attachment in enumerate(visible_attachments(item), start=1):
            name = text(attachment.FileName) or text(attachment.DisplayName)
            reason = attachment_unavailable_reason(attachment)
            rows.append(
                AttachmentMetadataRow(
                    index=index,
                    name=name,
                    size_bytes=None if reason is not None else attachment_size(attachment),
                    native_order_key=f"{index:04X}",
                    unavailable_reason=reason,
                )
            )
        return rows

    def attachment_stream(self, uid: Uid, index: int) -> Iterator[bytes]:
        """Decoded bytes of attachment ``index`` of one message.

        Outlook has no local byte stream: the attachment is a COM object of an
        already-downloaded item. The single writing operation of the read-only
        proxy (``Attachment.SaveAsFile``) copies it to an opaque ``0600`` file
        inside a private ``0700`` session directory under the plugin temporary
        directory; this method validates that the materialized path is a regular
        file inside the session, yields the bytes in chunks and always removes
        the file and the session (also on errors, ``GeneratorExit`` and
        timeouts). It never resolves a reference and never downloads:
        unavailable attachments are refused before touching COM.
        """
        item = self._attachment_item(uid)
        if is_smime_class(item.MessageClass):
            raise _attachment_unreadable(
                Reason.SMIME, "", _ATTACHMENT_SMIME_HINT
            )
        if item.DownloadState != OL_FULL_ITEM:
            raise _attachment_unavailable(
                "not_downloaded",
                "the attachment is not available in the local store",
                _DOWNLOAD_HINT,
            )
        visible = visible_attachments(item)
        position = int(index)
        if not 1 <= position <= len(visible):
            raise PluginError(
                Reason.NOT_FOUND,
                hint="run `mailquery show` to list the attachment indexes",
                detail=f"attachment index {position} is out of range",
                log_message="attachment index out of range",
            )
        attachment = visible[position - 1]
        reason = attachment_unavailable_reason(attachment)
        if reason is not None:
            not_downloaded = reason == "not_downloaded"
            raise _attachment_unavailable(
                reason,
                "the attachment is not available in the local store"
                if not_downloaded
                else "the attachment cannot be recovered from the local store",
                _DOWNLOAD_HINT
                if not_downloaded
                else "the attachment type cannot be materialized from the local store",
            )
        session = self._attachment_staging()
        path: Path | None = None
        try:
            path = create_staging_file(session)
            materialize(attachment, path, session)
            with path.open("rb") as handle:
                while True:
                    chunk = handle.read(_ATTACHMENT_CHUNK_BYTES)
                    if not chunk:
                        break
                    yield chunk
        finally:
            if path is not None:
                _unlink_quietly(path)
            shutil.rmtree(session, ignore_errors=True)
            self._attachment_sessions.discard(session)

    def unreadable_attachments(self, row: MessageRow) -> tuple[list[str], str | None]:
        """``show`` attachments of an item whose body could not be read.

        Names cannot be read without the item: ``[]``, with
        ``W_ATTACHMENTS_UNAVAILABLE`` only when ``has_attachments`` is true and
        the item is not S/MIME (whose technical ``smime.p7m`` is no real
        attachment). No COM call is made.
        """
        if row.get("has_attachments") and not is_smime_class(
            self._messages.message_class_of(row)
        ):
            return [], ATTACHMENTS_UNAVAILABLE_WARNING
        return [], None

    def _open_item(self, uid: Uid) -> Any:
        """Opened item for the attachment operations, or ``None``/``UNOPENABLE``."""
        entry_id = self._messages.entry_id(str(uid))
        info = self._messages.store_of(entry_id, candidate=True)
        if info is None:
            return None
        return self._messages.open_candidate(entry_id, info)

    def _attachment_item(self, uid: Uid) -> Any:
        """Opened item for the attachment operations; protocol errors when unusable."""
        entry_id = self._messages.entry_id(str(uid))
        info = self._messages.store_of(entry_id, candidate=True)
        if info is None:
            raise PluginError(
                Reason.NOT_FOUND,
                hint="run `mailquery search` to find the uid",
                log_message="the message was not found",
            )
        item = self._messages.open_candidate(entry_id, info)
        if item is None:
            raise PluginError(
                Reason.NOT_FOUND,
                hint=REPEAT_SEARCH_HINT,
                log_message="the message was not found",
            )
        if item is UNOPENABLE:
            raise _attachment_unreadable(
                Reason.UNREADABLE,
                "the message cannot be read",
                "open the message in Outlook and retry; run `mailquery doctor` if it persists",
            )
        return item

    def _attachment_staging(self) -> Path:
        """Private ``0700`` session directory under the plugin temporary directory."""
        root = Path(self._context.tmp_dir) / STAGING_DIR_NAME
        try:
            root.mkdir(parents=True, exist_ok=True)
            if os.name != "nt":
                os.chmod(root, 0o700)
            # Remove only this driver's own sessions left by a crashed/hung run.
            for leftover in root.glob("outlook-*"):
                if leftover.is_dir() and not leftover.is_symlink():
                    shutil.rmtree(leftover, ignore_errors=True)
            session = Path(tempfile.mkdtemp(prefix="outlook-", dir=root))
            self._attachment_sessions.add(session)
            return session
        except PermissionError as exc:
            raise PluginError(
                Reason.PERMISSION,
                hint=_STAGING_HINT,
                detail="cannot create the attachment staging directory",
                log_message="cannot create the attachment staging directory",
            ) from exc
        except OSError as exc:
            raise PluginError(
                Reason.UNREADABLE,
                hint=_STAGING_HINT,
                detail=(
                    f"cannot create the attachment staging directory ({exc.strerror or exc})"
                ),
                log_message="cannot create the attachment staging directory",
            ) from exc

    def close(self) -> None:
        """Remove every attachment staging session this instance created."""
        for session in list(self._attachment_sessions):
            shutil.rmtree(session, ignore_errors=True)
        self._attachment_sessions.clear()
