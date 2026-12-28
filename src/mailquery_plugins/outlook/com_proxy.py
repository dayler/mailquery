"""Read-only COM proxy, watchdog and error mapping for classic Outlook.

The Outlook plugin modules import pywin32 lazily inside functions, so importing
this module on Linux or macOS never touches it. This module provides:

* The read-only proxy (:class:`ReadOnlyCom`) over an Outlook COM object with the
  explicit member whitelist :data:`READONLY_MEMBERS`.
* The COM watchdog (:class:`Watchdog`): one daemon thread; every COM call made
  through the proxy is bounded by :data:`CALL_TIMEOUT_SECONDS`. Expiry reports
  the timeout and ends the command through the plugin context callback.
* COM error mapping: one retry after 100 ms for transient rejections, then a
  busy error; access denied is a permission error; anything else is
  :class:`ComCallError`, which carries the HRESULT for the caller to classify
  and otherwise becomes a generic plugin failure.
* The MAPI property tags and value helpers shared by the Outlook plugin
  modules.
"""

from __future__ import annotations

import math
import threading
import time
from contextlib import contextmanager
from datetime import date, datetime
from datetime import time as dt_time
from datetime import timezone
from typing import Any, Callable, Iterator

from mailquery.plugins import PluginContext, PluginError, Reason

# --------------------------------------------------------------------------- #
# Constants and seams
# --------------------------------------------------------------------------- #

PROG_ID = "Outlook.Application"
MIN_MAJOR_VERSION = 16

#: Deadline of one COM call, in seconds (patched by tests and run_cli).
CALL_TIMEOUT_SECONDS = 30.0
#: Delay before the single retry of a transient rejection.
RETRY_DELAY_SECONDS = 0.1

# HRESULTs (unsigned).
RPC_E_CALL_REJECTED = 0x80010001
RPC_E_SERVERCALL_RETRYLATER = 0x8001010A
E_ACCESSDENIED = 0x80070005
DISP_E_EXCEPTION = 0x80020009
MK_E_UNAVAILABLE = 0x800401E3
CO_E_CLASSSTRING = 0x800401F3
MAPI_E_NOT_FOUND = 0x8004010F
MAPI_E_INVALID_ENTRYID = 0x80040107
E_FAIL = 0x80004005
DISP_E_UNKNOWNNAME = 0x80020006
TRANSIENT_HRESULTS = frozenset({RPC_E_CALL_REJECTED, RPC_E_SERVERCALL_RETRYLATER})

# IDispatch::Invoke flags (oaidl.h) of the direct calls of the proxy.
DISPATCH_METHOD = 0x1
DISPATCH_PROPERTYGET = 0x2
#: Kinds whose COM class differs per object (MailItem, MeetingItem, ReportItem...):
#: their DISPIDs are looked up per object, not per kind.
PER_OBJECT_DISPID_KINDS = frozenset({"Item"})

#: Detail of the running ``doctor`` check when a COM call times out.
DOCTOR_TIMEOUT_DETAIL = (
    "timeout after 30 s: Outlook did not respond (possible security prompt)"
)

HINT_DEPENDENCY = "pipx reinstall mailquery"
HINT_UNSUPPORTED = (
    "install classic Outlook (version 16.0 or later); the new Outlook is not supported"
)
HINT_NOT_RUNNING = "open classic Outlook with the same user, without elevation, and retry"
HINT_BUSY = "Outlook is busy (an open dialog or a long operation); wait a moment and retry"
HINT_PERMISSION = (
    "Outlook denied programmatic access; check the Outlook security policies "
    "with `mailquery doctor`"
)
HINT_TIMEOUT = (
    "Outlook may be showing a security prompt or a dialog; check the Outlook "
    "window and run `mailquery doctor`"
)

#: Reason value of an unexpected COM failure: it maps to the generic plugin
#: failure (the core never trusts a plugin-owned error code or message).
UNEXPECTED_COM_REASON = "com_call_failed"


def hint_internal() -> str:
    """Hint of an unexpected COM failure, pointing at the active log file."""
    return "run `mailquery doctor` and check the active log file for details"


def hint_readonly() -> str:
    """Hint of a member the read-only proxy blocks."""
    return (
        "this is a mailquery bug: the read-only proxy blocked an Outlook member; "
        "report it with the active log file"
    )


# --------------------------------------------------------------------------- #
# Read-only whitelist
# --------------------------------------------------------------------------- #

#: ``{kind: {member: returned kind or None}}``. A member whose entry names a kind
#: returns a proxy of that kind; ``None`` is a scalar returned as is. Exact-case
#: match; anything else, every assignment and every ``_``/dunder name fails
#: before reaching COM. Collections are read with ``Count`` and ``Item(i)`` only.
#: The address book (``AddressEntry``, ``GetExchangeUser``...) is never
#: whitelisted.
READONLY_MEMBERS: dict[str, dict[str, str | None]] = {
    "Application": {"Version": None, "Session": "NameSpace"},
    "NameSpace": {
        "Stores": "Stores",
        "Accounts": "Accounts",
        "GetItemFromID": "Item",
        "CompareEntryIDs": None,
    },
    "Stores": {"Count": None, "Item": "Store"},
    "Store": {
        "DisplayName": None,
        "ExchangeStoreType": None,
        "IsCachedExchange": None,
        "FilePath": None,
        "StoreID": None,
        "PropertyAccessor": "PropertyAccessor",
        "GetRootFolder": "Folder",
        "GetDefaultFolder": "Folder",
    },
    "Accounts": {"Count": None, "Item": "Account"},
    "Account": {
        "AccountType": None,
        "SmtpAddress": None,
        "DeliveryStore": "Store",
        "CurrentUser": "Recipient",
    },
    "Folders": {"Count": None, "Item": "Folder"},
    "Folder": {
        "Name": None,
        "EntryID": None,
        "DefaultItemType": None,
        "Folders": "Folders",
        "Parent": "Folder",  # read only below the store root: the root's parent is the namespace
        "PropertyAccessor": "PropertyAccessor",
        "GetTable": "Table",
    },
    "Table": {
        "Columns": "Columns",
        "EndOfTable": None,
        "GetNextRow": "Row",
        "GetRowCount": None,
        "GetArray": None,  # rows as a list of value tuples (bulk read of the in-memory view)
    },
    "Columns": {"Add": "Column"},  # in-memory table view only; Folders.Add stays forbidden
    "Column": {},
    "Row": {"GetValues": None},
    "PropertyAccessor": {"GetProperty": None},
    "Item": {
        "MessageClass": None,
        "EntryID": None,
        "Parent": "Folder",
        "DownloadState": None,
        "BodyFormat": None,
        "Body": None,
        "HTMLBody": None,
        "Attachments": "Attachments",
        "Recipients": "Recipients",
        "PropertyAccessor": "PropertyAccessor",
    },
    "Attachments": {"Count": None, "Item": "Attachment"},
    "Attachment": {
        "FileName": None,
        "DisplayName": None,
        "PropertyAccessor": "PropertyAccessor",
        # COM exception for attachments: ``SaveAsFile`` is the only writing operation
        # the read-only proxy allows, used for an already-downloaded local attachment.
        "Size": None,
        "Type": None,
        "SaveAsFile": None,
    },
    "Recipients": {"Count": None, "Item": "Recipient"},
    "Recipient": {
        "Name": None,
        "Type": None,
        "EntryID": None,
        "PropertyAccessor": "PropertyAccessor",
    },
}

#: Whitelisted members that are methods (invoked); the others are properties.
READONLY_METHODS = frozenset(
    {
        "GetItemFromID",
        "Item",
        "GetRootFolder",
        "GetDefaultFolder",
        "GetTable",
        "GetNextRow",
        "GetRowCount",
        "GetArray",
        "Add",
        "GetValues",
        "GetProperty",
        "SaveAsFile",
        "CompareEntryIDs",
    }
)

#: Values returned unwrapped by scalar members (pywintypes datetimes are datetimes).
_SCALAR_TYPES = (
    str, bytes, bytearray, memoryview, bool, int, float, complex, datetime, date, dt_time,
    type(None),
)

# --------------------------------------------------------------------------- #
# MAPI property tags
# --------------------------------------------------------------------------- #

PROPTAG = "http://schemas.microsoft.com/mapi/proptag/0x"
PR_RECORD_KEY = PROPTAG + "0FF90102"
PR_FOLDER_TYPE = PROPTAG + "36010003"
PR_MESSAGE_FLAGS = PROPTAG + "0E070003"
PR_MSG_STATUS = PROPTAG + "0E170003"
# Item properties.
PR_LONGTERM_ENTRYID_FROM_TABLE = PROPTAG + "66700102"
PR_MESSAGE_DELIVERY_TIME = PROPTAG + "0E060040"
PR_CLIENT_SUBMIT_TIME = PROPTAG + "00390040"
PR_SUBJECT = PROPTAG + "0037001F"
PR_SENDER_NAME = PROPTAG + "0C1A001F"
PR_SENDER_SMTP_ADDRESS = PROPTAG + "5D01001F"
PR_SENDER_EMAIL_ADDRESS = PROPTAG + "0C1F001F"
PR_SENDER_ADDRTYPE = PROPTAG + "0C1E001F"
PR_SENDER_ENTRYID = PROPTAG + "0C190102"
PR_FLAG_STATUS = PROPTAG + "10900003"
PR_MESSAGE_SIZE = PROPTAG + "0E080003"
PR_INTERNET_MESSAGE_ID = PROPTAG + "1035001F"
PR_CONVERSATION_ID = PROPTAG + "30130102"
PR_HASATTACH = PROPTAG + "0E1B000B"
PID_LID_SMART_NO_ATTACH = (
    "http://schemas.microsoft.com/mapi/id/{00062008-0000-0000-C000-000000000046}/8514000B"
)
PR_SMTP_ADDRESS = PROPTAG + "39FE001F"
PR_ADDRTYPE = PROPTAG + "3002001F"
PR_EMAIL_ADDRESS = PROPTAG + "3003001F"
PR_ATTACHMENT_HIDDEN = PROPTAG + "7FFE000B"
PR_TRANSPORT_MESSAGE_HEADERS = PROPTAG + "007D001F"
PR_IN_REPLY_TO_ID = PROPTAG + "1042001F"
PR_INTERNET_REFERENCES = PROPTAG + "1039001F"
PR_CONVERSATION_INDEX = PROPTAG + "00710102"
PR_CONTENT_COUNT = PROPTAG + "36020003"
PR_CONTENT_UNREAD = PROPTAG + "36030003"
PR_MESSAGE_CLASS = PROPTAG + "001A001F"

# --------------------------------------------------------------------------- #
# MAPI value helpers
# --------------------------------------------------------------------------- #


def text(value: Any) -> str:
    """``value`` when it is a string, else the empty string."""
    return value if isinstance(value, str) else ""


def hex_value(value: Any) -> str:
    """Binary property as uppercase hex (``""`` when missing)."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex().upper()
    return ""


def as_int(value: Any) -> int:
    """``value`` when it is an int, else ``0``."""
    return value if isinstance(value, int) else 0


def entry_key(value: Any) -> str:
    """Normalised EntryID: binary as uppercase hex, text trimmed and uppercased."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex().upper()
    return text(value).strip().upper()


def smtp_address(smtp: Any, email: Any, addrtype: Any) -> str:
    """The SMTP address an item carries; never an Exchange DN.

    ``PR_*_SMTP_ADDRESS`` first; else ``PR_*_EMAIL_ADDRESS`` only when the
    address type is ``SMTP``; else ``""``.
    """
    if text(smtp):
        return smtp
    if text(addrtype).upper() == "SMTP" and text(email):
        return email
    return ""


def get_property(accessor: ReadOnlyCom, schema: str) -> Any:
    """``PropertyAccessor.GetProperty``; a missing property is ``None``."""
    try:
        return accessor.GetProperty(schema)
    except ComCallError as exc:
        if exc.hresult == MAPI_E_NOT_FOUND:
            return None
        raise


def recipient_address(accessor: ReadOnlyCom) -> str:
    """SMTP address of a recipient from its own properties (no address book)."""
    smtp = get_property(accessor, PR_SMTP_ADDRESS)
    if text(smtp):
        return smtp
    addrtype = get_property(accessor, PR_ADDRTYPE)
    if text(addrtype).upper() != "SMTP":
        return ""
    return smtp_address(None, get_property(accessor, PR_EMAIL_ADDRESS), addrtype)


def utc_epoch(value: Any) -> int | None:
    """Unix seconds of a MAPI time property, whose wall clock is UTC."""
    if not isinstance(value, datetime):
        return None
    try:
        return math.floor(value.replace(tzinfo=timezone.utc).timestamp())
    except (OverflowError, OSError, ValueError):
        return None


def order_key(row: MessageRow) -> tuple[bool, int, str]:
    """``(date_received, native_order_key)``; a row without date sorts first, like SQL ``NULL``."""
    received = row["date_received"]
    return received is not None, int(received or 0), str(row["native_order_key"])


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #


class ComCallError(PluginError):
    """A COM failure the proxy does not map itself: it carries the HRESULT.

    The caller catches the expected ones (missing property, item not found,
    unavailable store) by ``hresult``; anything uncaught is reported as a
    generic plugin failure with the plugin-owned COM code.
    """

    def __init__(self, hresult: int | None) -> None:
        self.hresult = hresult
        text = f"0x{hresult:08X}" if hresult is not None else "unknown"
        message = f"unexpected Outlook COM error (HRESULT {text})"
        super().__init__(
            UNEXPECTED_COM_REASON,
            hint=hint_internal(),
            detail=message,
            log_message=message,
            plugin_code="E_OUTLOOK_COM_UNAVAILABLE",
        )


def dependency_missing() -> PluginError:
    """A required pywin32 dependency cannot be imported."""
    return PluginError(
        Reason.DEPENDENCY_MISSING,
        hint=HINT_DEPENDENCY,
        detail="pywin32 cannot be imported",
        log_message="pywin32 cannot be imported",
        plugin_code="E_OUTLOOK_PYWIN32_MISSING",
    )


def client_unsupported(message: str) -> PluginError:
    """Classic Outlook is not registered or is older than the minimum version."""
    return PluginError(
        Reason.CLIENT_UNSUPPORTED,
        hint=HINT_UNSUPPORTED,
        detail=message,
        log_message=message,
    )


def outlook_not_running() -> PluginError:
    """No classic Outlook instance is available for attachment."""
    return PluginError(
        Reason.CLIENT_NOT_RUNNING,
        hint=HINT_NOT_RUNNING,
        detail="classic Outlook is not running (mailquery never launches it)",
        log_message="classic Outlook is not running",
        plugin_code="E_OUTLOOK_COM_UNAVAILABLE",
    )


def client_busy() -> PluginError:
    """A transient COM rejection persisted after the single retry."""
    return PluginError(
        Reason.BUSY,
        hint=HINT_BUSY,
        detail="Outlook rejected the call because it is busy",
        log_message="Outlook rejected the call because it is busy",
    )


def permission_denied() -> PluginError:
    """Outlook denied programmatic access to its object model."""
    return PluginError(
        Reason.PERMISSION,
        hint=HINT_PERMISSION,
        detail="Outlook denied access to its object model",
        log_message="Outlook denied access to its object model",
    )


def client_timeout(seconds: float) -> PluginError:
    """Outlook did not answer a COM call within the deadline."""
    return PluginError(
        Reason.TIMEOUT,
        hint=HINT_TIMEOUT,
        detail=f"Outlook did not respond within {seconds:g} s (possible security prompt)",
        log_message="Outlook did not respond within the timeout",
    )


def timeout_detail(seconds: float) -> str:
    """Detail reported through the abort callback when a COM call expires."""
    return f"Outlook did not respond within {seconds:g} s (possible security prompt)"


def readonly_violation(kind: str, name: str, reason: str) -> PluginError:
    """A member the proxy refuses (raised before reaching COM)."""
    detail = f"read-only proxy refused {kind}.{name}: {reason}"
    return PluginError(
        UNEXPECTED_COM_REASON,
        hint=hint_readonly(),
        detail=detail,
        log_message=detail,
    )


def is_com_error(exc: BaseException) -> bool:
    """``pywintypes.com_error`` or the fake's ``com_error`` (duck typing by class name)."""
    return any(cls.__name__ == "com_error" for cls in type(exc).__mro__)


def hresult_of(exc: BaseException) -> int | None:
    """Unsigned HRESULT of a COM error; ``DISP_E_EXCEPTION`` is unwrapped to ``excepinfo[5]``.

    pywin32 reports HRESULTs as signed 32-bit ints with
    ``args == (hresult, strerror, excepinfo, argerror)``; the fake does the same.
    """
    value = getattr(exc, "hresult", None)
    if not isinstance(value, int) or isinstance(value, bool):
        args = getattr(exc, "args", ())
        value = (
            args[0] if args and isinstance(args[0], int) and not isinstance(args[0], bool) else None
        )
    if value is None:
        return None
    value &= 0xFFFFFFFF
    info = getattr(exc, "excepinfo", None)
    if info is None:
        args = getattr(exc, "args", ())
        info = args[2] if len(args) > 2 else None
    if (
        value == DISP_E_EXCEPTION
        and info
        and len(info) > 5
        and isinstance(info[5], int)
        and info[5]
    ):
        value = info[5] & 0xFFFFFFFF
    return value


def map_com_error(exc: BaseException) -> PluginError:
    """Final mapping of a COM error, after any retry."""
    code = hresult_of(exc)
    if code in TRANSIENT_HRESULTS:
        return client_busy()
    if code == E_ACCESSDENIED:
        return permission_denied()
    return ComCallError(code)


# --------------------------------------------------------------------------- #
# Watchdog
# --------------------------------------------------------------------------- #

ExpireHandler = Callable[["Watchdog", float], None]


class Watchdog:
    """One daemon thread bounding every COM call.

    The proxy arms a deadline of :data:`CALL_TIMEOUT_SECONDS` (or ``timeout``)
    when a COM call starts and disarms it when the call returns, so Python time
    between calls never counts. When a deadline expires, ``on_expire(self,
    seconds)`` runs in the watchdog thread; the default handler
    (:func:`default_on_expire`) calls the plugin context ``abort_on_timeout``
    callback, which reports the timeout and ends the command.

    ``command`` is the running command (set by the backend's ``bind_command``);
    ``doctor_handler`` is the doctor-mode hook: when ``command`` is
    ``"doctor"`` and it is set, the default handler calls
    ``doctor_handler(seconds)`` instead, which must complete the report and end
    the process with exit 0.
    """

    def __init__(
        self,
        *,
        timeout: float | None = None,
        on_expire: ExpireHandler | None = None,
        context: PluginContext | None = None,
    ) -> None:
        self._timeout = timeout
        self._on_expire = on_expire
        self._context = context
        self._cond = threading.Condition()
        self._deadline: float | None = None
        self._armed_seconds = 0.0
        self._thread: threading.Thread | None = None
        self.command: str | None = None
        self.doctor_handler: Callable[[float], None] | None = None

    @property
    def context(self) -> PluginContext | None:
        """Plugin context whose callbacks report a timeout and log failures."""
        return self._context

    @property
    def seconds(self) -> float:
        """Deadline of the next call (read at arm time, so the module seam can be patched)."""
        return float(self._timeout if self._timeout is not None else CALL_TIMEOUT_SECONDS)

    @property
    def armed(self) -> bool:
        with self._cond:
            return self._deadline is not None

    @property
    def doctor_mode(self) -> bool:
        return self.command == "doctor"

    def arm(self) -> None:
        with self._cond:
            seconds = self.seconds
            self._armed_seconds = seconds
            self._deadline = time.monotonic() + seconds
            if self._thread is None:
                self._thread = threading.Thread(
                    target=self._run, name="mailquery-com-watchdog", daemon=True
                )
                self._thread.start()
            self._cond.notify_all()

    def disarm(self) -> None:
        with self._cond:
            self._deadline = None
            self._cond.notify_all()

    @contextmanager
    def guard(self) -> Iterator[None]:
        """Arm for the duration of one COM call."""
        self.arm()
        try:
            yield
        finally:
            self.disarm()

    def _run(self) -> None:
        while True:
            with self._cond:
                while True:
                    if self._deadline is None:
                        self._cond.wait()
                        continue
                    remaining = self._deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    self._cond.wait(remaining)
                self._deadline = None
                seconds = self._armed_seconds
            handler = self._on_expire or default_on_expire
            try:
                handler(self, seconds)
            except Exception:  # noqa: BLE001 - the watchdog thread must survive
                self._log_watchdog_error()

    def _log_watchdog_error(self) -> None:
        context = self._context
        if context is None:
            return
        try:
            context.log_event("watchdog_error", exc_info=True)
        except Exception:  # noqa: BLE001 - logging never kills the watchdog thread
            pass


def default_on_expire(watchdog: Watchdog, seconds: float) -> None:
    """Watchdog expiry outside ``doctor``: abort through the plugin context.

    In ``doctor`` mode with a ``doctor_handler``, that handler completes the
    report and ends the process with exit 0. Otherwise the context
    ``abort_on_timeout`` callback reports ``E_CLIENT_TIMEOUT`` and ends the
    command; without a context the timeout error is raised directly.
    """
    if watchdog.doctor_mode and watchdog.doctor_handler is not None:
        watchdog.doctor_handler(seconds)
        return
    context = watchdog.context
    if context is None:
        raise client_timeout(seconds)
    context.abort_on_timeout(seconds, timeout_detail(seconds))


#: The process-wide watchdog used when the caller passes none (a single daemon thread).
WATCHDOG = Watchdog()


def call_com(watchdog: Watchdog, call: Callable[[], Any]) -> Any:
    """Run one COM call under the watchdog with the retry and the COM error mapping."""
    retried = False
    while True:
        try:
            with watchdog.guard():
                return call()
        except Exception as exc:
            if not is_com_error(exc):
                raise
            if hresult_of(exc) in TRANSIENT_HRESULTS and not retried:
                retried = True
                time.sleep(RETRY_DELAY_SECONDS)
                continue
            raise map_com_error(exc) from exc


# --------------------------------------------------------------------------- #
# Read-only proxy
# --------------------------------------------------------------------------- #


class ReadOnlyCom:
    """Read-only proxy over one Outlook COM object of a given whitelist ``kind``.

    Only the members of ``READONLY_MEMBERS[kind]`` pass, with exact case.
    Properties are read when accessed and methods when called, each one under
    the watchdog and the retry policy; the returned COM objects are proxies
    too. Everything else, every assignment or deletion and every private or
    dunder name fails before the COM object is touched. The only name answered
    by the proxy itself is ``__class__`` (the proxy class), so that
    ``isinstance`` checks keep working. A pywin32 object is called through its
    ``IDispatch`` directly (:func:`_direct_member`); any other target (the
    in-memory fake) through ``getattr``. The whitelist check is the same.
    """

    __slots__ = ("_mq_target", "_mq_kind", "_mq_watchdog", "_mq_dispatch", "_mq_dispids")

    def __init__(self, target: Any, kind: str, watchdog: Watchdog) -> None:
        object.__setattr__(self, "_mq_target", target)
        object.__setattr__(self, "_mq_kind", kind)
        object.__setattr__(self, "_mq_watchdog", watchdog)
        dispatch = _raw_dispatch(target)
        object.__setattr__(self, "_mq_dispatch", dispatch)
        per_object = dispatch is not None and kind in PER_OBJECT_DISPID_KINDS
        object.__setattr__(self, "_mq_dispids", {} if per_object else _KIND_DISPIDS)

    def __getattribute__(self, name: str) -> Any:
        if name == "__class__":
            return ReadOnlyCom
        kind = object.__getattribute__(self, "_mq_kind")
        if name.startswith("_"):
            raise readonly_violation(kind, name, "private and special names are not allowed")
        members = READONLY_MEMBERS.get(kind, {})
        if name not in members:
            raise readonly_violation(kind, name, "not in the read-only whitelist")
        target = object.__getattribute__(self, "_mq_target")
        watchdog = object.__getattribute__(self, "_mq_watchdog")
        dispatch = object.__getattribute__(self, "_mq_dispatch")
        result_kind = members[name]
        if dispatch is not None:
            return _direct_member(
                dispatch, kind, name, object.__getattribute__(self, "_mq_dispids"),
                result_kind, watchdog,
            )
        if name in READONLY_METHODS:

            def method(*args: Any, **kwargs: Any) -> Any:
                value = call_com(watchdog, lambda: getattr(target, name)(*args, **kwargs))
                return _wrap(value, result_kind, watchdog)

            return method
        value = call_com(watchdog, lambda: getattr(target, name))
        return _wrap(value, result_kind, watchdog)

    def __setattr__(self, name: str, value: Any) -> None:
        raise readonly_violation(
            object.__getattribute__(self, "_mq_kind"), name, "assignment"
        )

    def __delattr__(self, name: str) -> None:
        raise readonly_violation(object.__getattribute__(self, "_mq_kind"), name, "deletion")

    def __repr__(self) -> str:
        return f"<ReadOnlyCom {object.__getattribute__(self, '_mq_kind')}>"


#: DISPID of each ``(kind, member)`` already looked up (one COM class per kind,
#: except :data:`PER_OBJECT_DISPID_KINDS`). Process-wide: DISPIDs are fixed by the
#: Outlook type library.
_KIND_DISPIDS: dict[Any, int] = {}


def _raw_dispatch(target: Any) -> Any:
    """The ``PyIDispatch`` behind a pywin32 object, or ``None`` (the in-memory fake).

    pywin32's dynamic ``CDispatch`` fetches type information for every new object
    and looks names up through it: several cross-process round trips per
    member. The proxy calls ``IDispatch::Invoke`` directly instead (one round
    trip), with the DISPID looked up once (verified on the host).
    """
    if type(target).__name__ == "PyIDispatch":
        return target
    inner = getattr(target, "_oleobj_", None)
    return inner if type(inner).__name__ == "PyIDispatch" else None


def _direct_member(
    dispatch: Any,
    kind: str,
    name: str,
    dispids: dict[Any, int],
    result_kind: str | None,
    watchdog: Watchdog,
) -> Any:
    """A whitelisted member through ``IDispatch::Invoke`` (property GET or method call).

    An unknown name (``DISP_E_UNKNOWNNAME``) is ``AttributeError``, as pywin32's
    dynamic dispatch reports it (e.g. ``HTMLBody`` of a MeetingItem).
    """
    key = name if dispids is not _KIND_DISPIDS else (kind, name)

    def dispid() -> int:
        found = dispids.get(key)
        if found is None:
            try:
                found = dispatch.GetIDsOfNames(name)
            except Exception as exc:
                if is_com_error(exc) and hresult_of(exc) == DISP_E_UNKNOWNNAME:
                    raise AttributeError(f"{kind}.{name}") from None
                raise
            dispids[key] = found
        return found

    if name in READONLY_METHODS:

        def method(*args: Any) -> Any:
            value = call_com(
                watchdog,
                lambda: dispatch.Invoke(
                    dispid(), 0, DISPATCH_METHOD | DISPATCH_PROPERTYGET, True, *args
                ),
            )
            return _wrap(value, result_kind, watchdog)

        return method
    value = call_com(
        watchdog, lambda: dispatch.Invoke(dispid(), 0, DISPATCH_PROPERTYGET, True)
    )
    return _wrap(value, result_kind, watchdog)


def _wrap(value: Any, kind: str | None, watchdog: Watchdog) -> Any:
    """Proxy a returned COM object; scalars (and tuples of scalars) pass as they are."""
    if kind is not None:
        return None if value is None else ReadOnlyCom(value, kind, watchdog)
    if isinstance(value, (tuple, list)):
        return type(value)(_wrap(item, None, watchdog) for item in value)
    if isinstance(value, _SCALAR_TYPES):
        return value
    # An unexpected object from a scalar member: proxied with no member allowed.
    return ReadOnlyCom(value, "Opaque", watchdog)
