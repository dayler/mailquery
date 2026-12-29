"""Plugin backend for classic Outlook on Windows over a read-only COM proxy.

``OutlookBackend`` implements the backend contract. It creates the COM watchdog
and the auxiliary services (mailboxes, messages, body and attachments), checks
host compatibility (Windows and pywin32) and delegates every operation to the
service modules. ``doctor_checks`` inspects the pywin32 dependency, the Outlook
connection, the profile stores, the read-only proxy strategy and the object
model guard policy. Nothing is opened until the first operation that needs
Outlook.
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any

from mailquery.plugins import (
    PLUGIN_API,
    AccountRow,
    AttachmentMetadataRow,
    BodyRow,
    Capabilities,
    HeaderRow,
    MailBackend,
    MailboxRow,
    MessageRow,
    PluginContext,
    PluginError,
    Reason,
    Uid,
)

from . import attachments, body, com_client, com_proxy, mailboxes, messages

#: Driver identifier of the Outlook plugin.
DRIVER_NAME = "outlook"
#: Name of the read-only COM proxy strategy reported by ``describe`` and ``doctor``.
STRATEGY = "com_readonly"
#: Backend checks of ``doctor``, in report order.
DOCTOR_CHECKS = ("pywin32", "outlook", "stores", "readonly_strategy", "object_model_guard")
#: Checks that need Outlook, in evaluation order.
DOCTOR_COM_CHECKS = ("outlook", "readonly_strategy", "stores")
#: Direct dependency of each check; the others are independent.
DOCTOR_DEPENDENCIES = {"outlook": "pywin32", "readonly_strategy": "outlook", "stores": "outlook"}

_UNSUPPORTED_OS_HINT = "outlook requires Windows with classic Outlook 2016 or later"


def _has_pywin32() -> bool:
    """Whether ``win32com`` is importable by this interpreter."""
    try:
        return importlib.util.find_spec("win32com") is not None
    except (ImportError, ValueError):
        return False


def _not_evaluated(name: str, dependency: str) -> dict[str, Any]:
    return {"name": name, "ok": False, "detail": f"not evaluated: {dependency} failed"}


def _plugin_error_text(exc: PluginError) -> str:
    """``CODE: message (hint: ...)``: the doctor detail of a detection error."""
    code = exc.plugin_code or (
        exc.reason.value if isinstance(exc.reason, Reason) else str(exc.reason)
    )
    message = exc.detail or str(exc) or code
    text = f"{code}: {message}"
    return f"{text} (hint: {exc.hint})" if exc.hint else text


def _exception_text(exc: Exception) -> str:
    """Short ``Type: message`` text for an unexpected diagnosis failure."""
    text = str(exc)
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


class OutlookBackend(MailBackend):
    """Classic Outlook through the read-only COM proxy; nothing opens until first use.

    ``context`` carries the core services (home, temporary directory, native id
    cache, warning sink, event logger and timeout abort). ``outlook_app``,
    ``registry``, ``security_center``, ``pywin32`` and ``watchdog`` are the test
    seams; ``tmp_root`` or ``gen_path`` confines the pywin32 generated-code
    cache. The services share the lazy Application proxy.
    """

    driver = DRIVER_NAME
    plugin_api = PLUGIN_API
    capabilities: Capabilities = {
        "network": False,
        "readonly": "structural",
        "body_local": True,
        "attachments": "local",
        "native_order": "text",
        "execution": "direct",
        "accepts_uuid_prefix": True,
    }
    #: Hint for a uid whose message is no longer present.
    not_found_hint = messages.NOT_FOUND_HINT
    #: Evaluating ``--to``/``--cc`` opens every candidate item on Windows.
    recipients_open_items = True
    #: Validate the native part of a prefixed uid without opening Outlook.
    parse_native_id = staticmethod(messages.parse_native_id)

    def __init__(
        self,
        context: PluginContext,
        *,
        outlook_app: Any = None,
        registry: Any = None,
        security_center: Any = None,
        pywin32: bool | None = None,
        gen_path: Path | None = None,
        tmp_root: Path | None = None,
        watchdog: com_proxy.Watchdog | None = None,
    ) -> None:
        self._context = context
        self._outlook_app = outlook_app
        self._registry = registry
        self._security_center = security_center
        self._pywin32 = pywin32
        self._gen_path_override = Path(gen_path) if gen_path is not None else None
        self._tmp_root = Path(tmp_root) if tmp_root is not None else None
        self._watchdog = watchdog if watchdog is not None else com_proxy.Watchdog(context=context)
        self._application: com_proxy.ReadOnlyCom | None = None
        self._mailboxes = mailboxes.MailboxesService(context, self._app)
        self._messages = messages.MessagesService(context, self._app, self._mailboxes)
        self._body = body.BodyService(self._messages)
        self._attachments = attachments.AttachmentsService(context, self._messages)
        #: ``doctor`` progress: finished checks by name and the running one.
        self._doctor_done: dict[str, dict[str, Any]] = {}
        self._doctor_running: str | None = None

    @classmethod
    def check_compatibility(cls) -> None:
        """Require a Windows host with pywin32 importable."""
        if sys.platform != "win32":
            raise PluginError(
                Reason.OS_INCOMPATIBLE,
                hint=_UNSUPPORTED_OS_HINT,
                detail="classic Outlook is available only on Windows",
                log_message="outlook requires Windows",
                plugin_code="E_OUTLOOK_UNSUPPORTED_OS",
            )
        if not _has_pywin32():
            raise com_proxy.dependency_missing()

    # -- connection ---------------------------------------------------------- #

    def _gen_path(self) -> Path:
        """Directory of the pywin32 generated-code cache."""
        if self._gen_path_override is not None:
            return self._gen_path_override
        if self._tmp_root is not None:
            return self._tmp_root / "gen_py"
        return com_client.default_gen_path(self._context)

    def bind_command(self, command: str) -> None:
        """Name the running command for the COM watchdog."""
        self._watchdog.command = command

    def _app(self) -> com_proxy.ReadOnlyCom:
        """The read-only Application proxy; detection runs on first use."""
        if self._application is None:
            self._application = com_client.connect(
                context=self._context,
                outlook_app=self._outlook_app,
                registry=self._registry,
                pywin32=self._pywin32,
                gen_path=self._gen_path(),
                watchdog=self._watchdog,
            )
        return self._application

    def describe(self) -> dict[str, Any]:
        """Version and strategy for the connection log line (connects to Outlook)."""
        return {
            "backend": DRIVER_NAME,
            "version": self._app().Version,
            "strategy": STRATEGY,
            "schema_ok": True,
        }

    # -- profile and folders -------------------------------------------------- #

    def accounts(self) -> list[AccountRow]:
        """Every store of the profile as an account row, in profile order."""
        return self._mailboxes.accounts()

    def mailboxes(self) -> list[MailboxRow]:
        """Mail folders of the candidate stores with their searchable counters."""
        return self._mailboxes.mailboxes()

    def mailboxes_without_counters(
        self, account_uuids: Sequence[str] | None = None
    ) -> list[MailboxRow]:
        """Folders without counting; only those of ``account_uuids`` when given."""
        return self._mailboxes.mailboxes_without_counters(account_uuids)

    def resolve_mailbox(self, account_uuid: str, ref: str) -> MailboxRow | None:
        """Folder for ``ref`` (name, path, URL or ``INBOX``) or ``None``."""
        return self._mailboxes.resolve_mailbox(account_uuid, ref)

    # -- messages ------------------------------------------------------------- #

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
        """Metadata rows of the requested folders, read from the folder tables."""
        return self._messages.query(
            mailbox_ids,
            since=since,
            until=until,
            unread=unread,
            flagged=flagged,
            has_attachments=has_attachments,
            order=order,
        )

    def membership(self, uids: Sequence[Uid]) -> dict[Uid, set[Any]]:
        """Folders each uid belongs to."""
        return self._messages.membership(uids)

    def duplicate_counts(self, mailbox_ids: Sequence[Any]) -> dict[Any, int]:
        """Copies per global message key."""
        return self._messages.duplicate_counts(mailbox_ids)

    def recipients(self, uids: Sequence[Uid]) -> dict[Uid, Any]:
        """Recipients (to/cc) per uid."""
        return self._messages.recipients(uids)

    def find_message(self, uid: Uid) -> tuple[MessageRow, MailboxRow | None] | None:
        """Message row and its folder, or ``None`` for an excluded store or absent item."""
        return self._messages.find_message(uid)

    def printed_messages(self, native_ids: Sequence[str]) -> None:
        """Register in the cache the messages whose uid parts the response prints."""
        self._messages.printed_messages(native_ids)

    def display_native_id(self, native_id: str) -> str:
        """Native form (the EntryID) of a uid part printed by this driver."""
        return self._messages.display_native_id(native_id)

    @property
    def items_opened(self) -> int:
        """Distinct items opened so far."""
        return self._messages.items_opened

    # -- bodies --------------------------------------------------------------- #

    def load_body(self, row: MessageRow) -> BodyRow:
        """Body, headers and attachment names of one item (never downloads)."""
        return self._body.load_body(row)

    def load_snippet(self, row: MessageRow) -> BodyRow:
        """Body and sender headers for ``search``/``new``, without attachment names."""
        return self._body.load_snippet(row)

    def load_headers(self, row: MessageRow) -> HeaderRow:
        """Transport sender headers of one item without reading its body."""
        return self._body.load_headers(row)

    # -- attachments ---------------------------------------------------------- #

    def attachment_names(self, uid: Uid) -> list[str]:
        """Names of the visible attachments of one message."""
        return self._attachments.attachment_names(uid)

    def attachments(self, uid: Uid) -> list[AttachmentMetadataRow]:
        """Ordered local attachment metadata of one message."""
        return self._attachments.attachments(uid)

    def attachment_stream(self, uid: Uid, index: int) -> Iterator[bytes]:
        """Decoded bytes of the attachment ``index`` (1-based) of one message."""
        return self._attachments.attachment_stream(uid, index)

    def unreadable_attachments(self, row: MessageRow) -> tuple[list[str], str | None]:
        """Attachment names of an item whose body could not be read."""
        return self._attachments.unreadable_attachments(row)

    # -- doctor --------------------------------------------------------------- #

    def doctor_checks(self) -> list[dict[str, Any]]:
        """``pywin32``, ``outlook``, ``stores``, ``readonly_strategy``, ``object_model_guard``.

        Checks that never call Outlook run first (``pywin32``, ``object_model_guard``),
        then the COM checks in evaluation order; a check whose direct dependency
        failed is ``not evaluated: <dependency> failed``. Outlook is never launched.
        """
        self._doctor_done = {}
        self._doctor_running = None
        self._doctor_step("pywin32", self._check_pywin32)
        self._doctor_step("object_model_guard", self._check_object_model_guard)
        for name in DOCTOR_COM_CHECKS:
            failed = self._doctor_failed_dependency(name)
            if failed is not None:
                self._doctor_done[name] = _not_evaluated(name, failed)
            else:
                self._doctor_step(name, getattr(self, f"_check_{name}"))
        return [self._doctor_done[name] for name in DOCTOR_CHECKS]

    def bind_doctor_timeout(
        self, finish: Callable[[list[dict[str, Any]] | None, str], None]
    ) -> None:
        """COM timeout in ``doctor``: the watchdog calls ``finish`` with the partial report."""
        self._watchdog.doctor_handler = lambda _seconds: finish(
            self._doctor_interrupted(), com_proxy.DOCTOR_TIMEOUT_DETAIL
        )

    def _doctor_step(self, name: str, check: Callable[[], tuple[bool, str]]) -> None:
        self._doctor_running = name
        try:
            ok, detail = check()
        except PluginError as exc:
            ok, detail = False, _plugin_error_text(exc)
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            ok, detail = False, _exception_text(exc)
        finally:
            self._doctor_running = None
        self._doctor_done[name] = {"name": name, "ok": bool(ok), "detail": str(detail)}

    def _doctor_failed_dependency(self, name: str) -> str | None:
        dependency = DOCTOR_DEPENDENCIES.get(name)
        if dependency is None:
            return None
        done = self._doctor_done.get(dependency)
        return None if done is not None and done["ok"] else dependency

    def _doctor_interrupted(self) -> list[dict[str, Any]] | None:
        """The backend checks after a timeout in the running one, or ``None``."""
        running = self._doctor_running
        if running is None:
            return None
        done = dict(self._doctor_done)
        done[running] = {
            "name": running,
            "ok": False,
            "detail": com_proxy.DOCTOR_TIMEOUT_DETAIL,
        }
        for name in ("pywin32", "object_model_guard") + DOCTOR_COM_CHECKS:
            if name not in done:
                dependency = DOCTOR_DEPENDENCIES.get(name) or running
                done[name] = _not_evaluated(name, dependency)
        return [done[name] for name in DOCTOR_CHECKS]

    def _check_pywin32(self) -> tuple[bool, str]:
        """pywin32 importable by this interpreter (fixed by the ``pywin32`` seam)."""
        if self._pywin32 is False:
            raise com_proxy.dependency_missing()
        if self._pywin32 is None and self._outlook_app is None:
            com_client.import_pywin32(self._gen_path())
        return True, "win32com importable"

    def _check_outlook(self) -> tuple[bool, str]:
        """Registered, >= 16.0, running and reachable; only ``GetActiveObject``."""
        version = self._app().Version
        return True, f"classic Outlook {version} running (attached with GetActiveObject)"

    def _check_readonly_strategy(self) -> tuple[bool, str]:
        """``com_readonly`` without any COM call: proxy, no launch, confined pywin32 cache."""
        gen_path = self._gen_path()
        if not isinstance(self._application, com_proxy.ReadOnlyCom):
            return False, f"{STRATEGY}: the Outlook connection is not behind the read-only proxy"
        if self._outlook_app is None:
            current = com_client.pywin32_gen_path()
            if current is None or Path(current) != gen_path:
                return False, f"{STRATEGY}: the pywin32 cache is not confined to {gen_path}"
        return True, (
            f"{STRATEGY}: read-only whitelist proxy active, attached with GetActiveObject "
            f"(Outlook is never launched), pywin32 cache confined to {gen_path}"
        )

    def _check_stores(self) -> tuple[bool, str]:
        """Candidate stores (label and type) and excluded ones (label, path, reason)."""
        stores = self._mailboxes.profile()
        candidates = [f"{info.label} [{info.kind}]" for info in stores if info.reason is None]
        excluded = [
            (f"{info.label} at {info.path}" if info.path else info.label) + f" [{info.reason}]"
            for info in stores
            if info.reason is not None
        ]
        return True, (
            f"{len(candidates)} candidate(s): {', '.join(candidates) or 'none'}; "
            f"{len(excluded)} excluded: {', '.join(excluded) or 'none'}"
        )

    def _check_object_model_guard(self) -> tuple[bool, str]:
        """A deciding Object Model Guard policy, else an active antivirus (SecurityCenter2)."""
        registry = self._registry if self._registry is not None else com_client.WinRegistry()
        policy = com_client.oom_policy(registry)
        if policy is not None:
            name, value = policy
            setting = com_client.OOM_SETTING_NAMES[value]
            if value == com_client.OOM_APPROVE:
                return True, f"Outlook security policy {name}={value} ({setting})"
            effect = (
                "programmatic access is refused"
                if value == com_client.OOM_DENY
                else "Outlook always shows a security prompt to programmatic access"
            )
            return False, f"Outlook security policy {name}={value} ({setting}): {effect}"
        center = self._security_center
        if center is None:
            center = com_client.WmiSecurityCenter(self._gen_path())
        try:
            products = center.antivirus_products()
        except OSError:
            return False, "not evaluated: SecurityCenter2 unavailable"
        active = com_client.active_antivirus(products)
        if active:
            names = ", ".join(active)
            return True, f"no Outlook security policy decides; active antivirus: {names}"
        return False, (
            "no Outlook security policy decides and no active antivirus: Outlook shows a "
            "security prompt to programmatic access"
        )

    # -- lifecycle ------------------------------------------------------------ #

    def close(self) -> None:
        """Drop COM references, close the native id cache and remove staging sessions."""
        self._mailboxes.close()
        self._messages.close()
        self._attachments.close()
        access = self._context.native_ids
        if access is not None:
            access.close()
        self._application = None
        self._doctor_done = {}
        self._doctor_running = None
