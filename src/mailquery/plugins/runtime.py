"""Core-side driver call protocol.

Every driver call from the query engine and the CLI goes through this module:
:func:`call_driver` enforces the metadata deadline, maps the closed plugin
``reason`` to a core ``code``/``exit`` pair, sanitizes plugin-owned error text and
rejects invalid return values. :func:`wrap_driver` builds the transparent proxy
that routes the protocol operations of one backend through :func:`call_driver`;
:func:`call_optional_operation` does the same for the optional hooks; and
:class:`AttachmentStreamGuard` bounds the creation and every block of a plugin
attachment stream with the per-attachment budget.

A :class:`~mailquery.plugins.api.PluginError` is mapped by ``reason`` and by
operation context (attachment vs. every other operation); an unmapped plugin
exception or an invalid return is ``E_PLUGIN_FAILED`` (exit 3), never
``E_INTERNAL``. The execution mode of a call is selected by the driver's declared
``Capabilities.execution``: ``"worker_thread"`` (default) runs the call in a
daemon worker thread with a hard deadline; ``"direct"`` runs it in the caller
thread and checks the elapsed time on return. Legacy built-in drivers that do not
declare an execution mode keep running directly in the caller thread.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any, Final, TypeVar

from mailquery import output
from mailquery.backends.base import MessageNotFound
from mailquery.errors import MailqueryError, sanitize_plugin_code
from mailquery.plugins.api import PluginError, Reason
from mailquery.uid import is_valid_native_id

#: Closed ``reason`` -> core ``code`` map shared by every operation.
_BASE_REASON_CODES: Final[dict[str, str]] = {
    "invalid_uid": "E_USAGE",
    "not_found": "E_USAGE",
    "permission": "E_PERMISSION",
    "auth": "E_PERMISSION",
    "busy": "E_CLIENT_BUSY",
    "timeout": "E_CLIENT_TIMEOUT",
    "os_incompatible": "E_PLUGIN_INCOMPATIBLE",
    "client_not_running": "E_CLIENT_NOT_RUNNING",
    "client_unsupported": "E_CLIENT_UNSUPPORTED",
    "dependency_missing": "E_DEPENDENCY_MISSING",
    "store_not_found": "E_STORE_NOT_FOUND",
    "schema_unsupported": "E_SCHEMA_UNSUPPORTED",
}

#: Closed ``reason`` -> core ``code`` map for attachment operations.
_ATTACHMENT_REASON_CODES: Final[dict[str, str]] = {
    **_BASE_REASON_CODES,
    "not_local": "E_ATTACHMENT_UNAVAILABLE",
    "not_downloaded": "E_ATTACHMENT_UNAVAILABLE",
    "unsupported": "E_ATTACHMENT_UNAVAILABLE",
    "network": "E_ATTACHMENT_UNAVAILABLE",
    "corrupt": "E_ATTACHMENT_UNREADABLE",
    "smime": "E_ATTACHMENT_UNREADABLE",
    "unreadable": "E_ATTACHMENT_UNREADABLE",
}

#: Closed ``reason`` -> core ``code`` map for every other operation.
_METADATA_REASON_CODES: Final[dict[str, str]] = {
    **_BASE_REASON_CODES,
    "not_local": "E_PLUGIN_FAILED",
    "not_downloaded": "E_PLUGIN_FAILED",
    "unsupported": "E_PLUGIN_FAILED",
    "network": "E_PLUGIN_FAILED",
    "corrupt": "E_PLUGIN_FAILED",
    "smime": "E_PLUGIN_FAILED",
    "unreadable": "E_PLUGIN_FAILED",
}

#: Core-owned English message templates per reason. The plugin never words it.
#: ``invalid_uid``/``not_found`` have no motive template; the core words
#: their ``E_USAGE`` message itself.
_MESSAGE_TEMPLATES: Final[dict[str, str]] = {
    "invalid_uid": "invalid message id",
    "not_found": "message was not found",
    "not_local": "not available in the local store",
    "not_downloaded": "could not be retrieved from its origin",
    "network": "could not be retrieved from its origin",
    "unsupported": "cannot be recovered by driver '<driver>'",
    "corrupt": "is corrupt or unreadable",
    "unreadable": "is corrupt or unreadable",
    "smime": "is S/MIME protected and cannot be extracted",
    "permission": "cannot be read: permission denied",
    "auth": "cannot be read: permission denied",
    "busy": "is temporarily unavailable",
    "timeout": "did not respond within the timeout",
    "os_incompatible": "driver '<driver>' is not compatible with this system",
    "client_not_running": "the mail client is not running",
    "client_unsupported": "the mail client is not supported by this system",
    "dependency_missing": "a required dependency is missing",
    "store_not_found": "the mail store was not found",
    "schema_unsupported": "the mail store schema is not supported",
}

#: Default hint of an attachment motive when the plugin brings none.
_REASON_HINTS: Final[dict[str, str]] = {
    "not_local": (
        "open the message in the mail client so it downloads the attachment, then retry"
    ),
    "not_downloaded": (
        "open the message in the mail client so it downloads the attachment, then retry"
    ),
    "network": "check the network connection and the plugin configuration, then retry",
    "unsupported": "install or declare a driver that can recover this attachment",
    "smime": "S/MIME attachments cannot be extracted",
    "corrupt": "the attachment is corrupt and cannot be recovered",
    "unreadable": "the attachment cannot be read; open it in the mail client",
}

#: Default actionable hint per core code (English).
_CODE_HINTS: Final[dict[str, str]] = {
    "E_PLUGIN_FAILED": 'run "mailquery doctor" and check the driver entry for details',
    "E_PLUGIN_INCOMPATIBLE": "use a driver compatible with this system",
    "E_CLIENT_NOT_RUNNING": "open the mail client and retry",
    "E_CLIENT_UNSUPPORTED": "use a supported mail client version and retry",
    "E_DEPENDENCY_MISSING": "install the missing dependency and retry",
    "E_STORE_NOT_FOUND": "check the configured mail store path",
    "E_SCHEMA_UNSUPPORTED": "upgrade mailquery or use a supported mail store schema",
    "E_CLIENT_TIMEOUT": (
        'run "mailquery doctor" and check the driver; do not retry in a loop'
    ),
    "E_CLIENT_BUSY": "retry once",
    "E_PERMISSION": "grant the required permissions or review the plugin configuration",
    "E_USAGE": "check the message id and retry",
    "E_ATTACHMENT_UNAVAILABLE": (
        "check the attachment and the driver configuration, then retry"
    ),
    "E_ATTACHMENT_UNREADABLE": "inspect the attachment in the mail client",
}

#: Control characters (C0/C1), format characters and bidi overrides never reach an error.
_STRIP_CONTROLS: Final[re.Pattern[str]] = re.compile(
    "[\x00-\x1f\x7f-\x9f\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2066-\u2069]"
)

_T = TypeVar("_T")

#: Internal execution modes: worker thread, declared direct call, legacy inline call.
_WORKER_THREAD: Final[str] = "worker_thread"
_DIRECT: Final[str] = "direct"
_LEGACY_DIRECT: Final[str] = "legacy_direct"


def _contract() -> Any:
    """Return the contract module, read at call time so tests can patch its constants."""
    import mailquery.plugins.api as api_module

    return api_module


class _DeadlineExceeded(Exception):
    """Internal marker: the daemon worker did not finish before the deadline."""


def sanitize_error_field(value: Any, max_bytes: int) -> str:
    """Sanitize one plugin-owned error field.

    Removes ANSI escapes, C0/C1 controls (newlines and tabs included), format
    characters and bidi overrides, then truncates to ``max_bytes`` UTF-8 bytes
    without splitting a character. Non-string values become ``""`` (the core
    never crashes on an invalid field).
    """
    if not isinstance(value, str) or not value:
        return ""
    try:
        cleaned = output.sanitize_text(value)
    except Exception:  # noqa: BLE001 - a broken plugin string must not crash the core
        return ""
    cleaned = _STRIP_CONTROLS.sub("", cleaned)
    # Scrub lone surrogates: they cannot be encoded (a plugin can hand any str).
    cleaned = cleaned.encode("utf-8", "replace").decode("utf-8")
    encoded = cleaned.encode("utf-8")
    if max_bytes <= 0:
        return ""
    if len(encoded) <= max_bytes:
        return cleaned
    return encoded[:max_bytes].decode("utf-8", "ignore")


def _reason_text(reason: Any) -> str | None:
    """The closed ``reason`` value, or ``None`` when the plugin sent something invalid."""
    if isinstance(reason, Reason):
        return reason.value
    if isinstance(reason, str):
        return reason
    return None


def _code_for_reason(reason: str | None, *, attachments: bool) -> str:
    if reason is None:
        return "E_PLUGIN_FAILED"
    table = _ATTACHMENT_REASON_CODES if attachments else _METADATA_REASON_CODES
    return table.get(reason, "E_PLUGIN_FAILED")


def _message_template(reason: str | None, driver: str) -> str | None:
    if reason is None:
        return None
    template = _MESSAGE_TEMPLATES.get(reason)
    return None if template is None else template.replace("<driver>", driver)


def _default_hint(reason: str | None, code: str, *, attachments: bool) -> str:
    if attachments and reason in _REASON_HINTS:
        return _REASON_HINTS[reason]
    return _CODE_HINTS.get(code, _CODE_HINTS["E_PLUGIN_FAILED"])


def _attach_plugin_code(error: MailqueryError, plugin_code: str | None) -> MailqueryError:
    """Store the sanitized plugin-owned code on a mapped core error."""
    error.plugin_code = plugin_code  # type: ignore[attr-defined]
    return error


def _plugin_failed(
    driver: str,
    *,
    detail: str = "",
    hint: str = "",
    log_message: str = "",
) -> MailqueryError:
    """``E_PLUGIN_FAILED`` for an unmapped failure; the core never trusts plugin text."""
    message = f"driver '{driver}' failed"
    if detail:
        message = f"{message}: {detail}"
    return MailqueryError(
        "E_PLUGIN_FAILED",
        message,
        hint or _CODE_HINTS["E_PLUGIN_FAILED"],
        log_message or f"driver '{driver}' failed",
    )


def _invalid_result(driver: str, operation: str) -> MailqueryError:
    """The plugin returned a value outside the protocol: ``E_PLUGIN_FAILED``."""
    return MailqueryError(
        "E_PLUGIN_FAILED",
        f"driver '{driver}' returned an invalid result for {operation}",
        _CODE_HINTS["E_PLUGIN_FAILED"],
        f"driver '{driver}' returned an invalid {operation} result",
    )


def _timeout_error(driver: str) -> MailqueryError:
    """The driver exceeded the metadata deadline: ``E_CLIENT_TIMEOUT`` (exit 3)."""
    message = _MESSAGE_TEMPLATES["timeout"]
    return MailqueryError(
        "E_CLIENT_TIMEOUT",
        message,
        _CODE_HINTS["E_CLIENT_TIMEOUT"],
        f"driver '{driver}' did not respond within the timeout",
    )


def map_plugin_error(
    exc: PluginError, *, driver: str, attachments: bool
) -> MailqueryError:
    """Translate a plugin :class:`PluginError` to a core-owned error.

    The core owns ``code``/``exit`` and the message template; the plugin only
    contributes its closed ``reason``, its optional validated ``plugin_code`` and
    the sanitized ``hint``/``detail``/``log_message``. An unknown/invalid reason
    is ``E_PLUGIN_FAILED``; the error object never carries a plugin-chosen
    ``code``/``exit``.
    """
    reason = _reason_text(getattr(exc, "reason", None))
    api = _contract()
    detail = sanitize_error_field(getattr(exc, "detail", ""), api.DETAIL_MAX_BYTES)
    plugin_hint = sanitize_error_field(getattr(exc, "hint", ""), api.HINT_MAX_BYTES)
    plugin_log = sanitize_error_field(
        getattr(exc, "log_message", ""), api.LOG_MESSAGE_MAX_BYTES
    )
    plugin_code = sanitize_plugin_code(getattr(exc, "plugin_code", None))
    code = _code_for_reason(reason, attachments=attachments)
    template = _message_template(reason, driver)
    if template is None:
        error = _plugin_failed(
            driver, detail=detail, hint=plugin_hint, log_message=plugin_log
        )
        return _attach_plugin_code(error, plugin_code)
    message = f"{template}: {detail}" if detail else template
    error = MailqueryError(
        code,
        message,
        plugin_hint or _default_hint(reason, code, attachments=attachments),
        # Never log hint/detail: the plugin's sanitized log_message or the template.
        plugin_log or template,
    )
    return _attach_plugin_code(error, plugin_code)


def _run_with_deadline(call: Callable[[], _T], deadline: float) -> _T:
    """Run ``call`` in a daemon thread and wait at most ``deadline`` seconds.

    A plugin thread that does not answer cannot be killed (an accepted
    limitation): it is a daemon, so the process exits anyway, and the
    command fails without partial results. The worker re-raises the plugin's own
    exception in the caller thread.
    """
    outcome: dict[str, Any] = {}
    done = threading.Event()

    def target() -> None:
        try:
            outcome["value"] = call()
        except BaseException as exc:  # noqa: BLE001 - re-raised in the caller thread
            outcome["error"] = exc
            outcome["traceback"] = exc.__traceback__
        finally:
            done.set()

    worker = threading.Thread(
        target=target, name="mailquery-driver-call", daemon=True
    )
    worker.start()
    if not done.wait(max(0.0, float(deadline))):
        raise _DeadlineExceeded
    if "error" in outcome:
        error = outcome["error"]
        raise error.with_traceback(outcome.get("traceback"))
    return outcome["value"]


def _check_elapsed(driver: str, started: float, deadline: float) -> None:
    """Report the timeout of a direct call after it returns.

    A driver whose objects are thread-affine runs in the caller thread, so the
    call cannot be interrupted; the elapsed time is checked when it returns.
    """
    if time.monotonic() - started > deadline:
        raise _timeout_error(driver)


def _legacy_reserved(driver: str) -> bool:
    """Whether ``driver`` is one of the legacy built-in driver names."""
    names = getattr(_contract(), "RESERVED_DRIVER_NAMES", frozenset())
    return driver in names


def _declared_execution(backend: Any) -> str | None:
    """The valid ``execution`` capability declared by ``backend``, or ``None``."""
    try:
        capabilities = getattr(backend, "capabilities", None)
    except Exception:  # noqa: BLE001 - a broken property must not break the wrapper
        return None
    if not isinstance(capabilities, Mapping):
        return None
    value = capabilities.get("execution")
    if value in (_WORKER_THREAD, _DIRECT):
        return str(value)
    return None


def _resolve_mode(
    *,
    driver: str,
    execution: str | None = None,
    internal: bool | None = None,
) -> str:
    """Select the execution mode of one call.

    An explicit ``execution`` wins. The legacy ``internal`` flag selects the
    legacy direct path when true and a worker thread when false. Without either,
    a legacy built-in driver name uses the legacy direct path and any other
    driver runs in a worker thread.
    """
    if execution == _DIRECT:
        return _DIRECT
    if execution == _WORKER_THREAD:
        return _WORKER_THREAD
    if execution is not None:
        return _WORKER_THREAD
    if internal is not None:
        return _LEGACY_DIRECT if internal else _WORKER_THREAD
    return _LEGACY_DIRECT if _legacy_reserved(driver) else _WORKER_THREAD


def _mode_for_backend(
    backend: Any,
    *,
    driver: str,
    execution: str | None = None,
    internal: bool | None = None,
) -> str:
    """Select the execution mode for a call on ``backend``."""
    if execution in (_DIRECT, _WORKER_THREAD):
        return str(execution)
    declared = _declared_execution(backend)
    if declared is not None:
        return declared
    return _resolve_mode(driver=driver, execution=None, internal=internal)


#: Internal text of the attachment stream timeout; the extraction engine words
#: the user-facing message and hint.
_STREAM_DEADLINE_MESSAGE: Final[str] = (
    "the attachment stream did not deliver its next block before the deadline"
)


class AttachmentStreamGuard:
    """Bounds the plugin calls of one attachment stream with its deadline.

    The extraction engine opens the stream through this callable with the
    factory that creates it and the absolute instant (in ``clock`` units) at
    which the attachment budget expires, or ``None`` for no policy. The factory
    call and every ``next()`` run in a daemon worker thread that waits at most
    the remaining budget, so a plugin that is blocked fetching bytes cannot keep
    the command alive past that instant: the guard raises :class:`TimeoutError`,
    which the engine reports as the attachment timeout. Once the budget is
    spent, the next block is never requested from the plugin. A plugin
    ``PluginError`` keeps its ``reason`` for the engine to word the attachment
    error; any other failure of the plugin becomes ``E_PLUGIN_FAILED``, never
    ``E_INTERNAL``. The abandoned worker cannot be stopped (accepted
    limitation) but it is a daemon, so the process can still exit.
    """

    def __init__(
        self,
        driver: str,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._driver = driver
        self._clock = clock

    def __call__(
        self,
        factory: Callable[[], Iterable[bytes]],
        deadline: float | None,
    ) -> Iterator[bytes]:
        """Return the stream produced by ``factory``, bounded by ``deadline``."""
        return self._bounded(factory, deadline)

    def _bounded(
        self,
        factory: Callable[[], Iterable[bytes]],
        deadline: float | None,
    ) -> Iterator[bytes]:
        iterator = iter(self._call(factory, deadline))
        try:
            while True:
                try:
                    chunk = self._call(lambda: next(iterator), deadline)
                except StopIteration:
                    return
                yield chunk
        finally:
            close = getattr(iterator, "close", None)
            if close is not None:
                try:
                    close()
                except Exception:  # a failing close must not mask the deadline
                    pass

    def _call(
        self,
        call: Callable[[], _T],
        deadline: float | None,
    ) -> _T:
        """Wait for one plugin call and map its unexpected failures.

        A :class:`PluginError` keeps its ``reason`` (the engine owns the
        attachment message) and :class:`TimeoutError` marks the spent budget;
        any other plugin failure is the core-owned ``E_PLUGIN_FAILED``.
        """
        try:
            return self._wait(call, deadline)
        except (PluginError, StopIteration, TimeoutError):
            raise
        except Exception as exc:
            raise _plugin_failed(self._driver) from exc

    def _wait(
        self,
        call: Callable[[], _T],
        deadline: float | None,
    ) -> _T:
        """Run ``call`` inline without a policy, or in a worker with the remaining budget."""
        if deadline is None:
            return call()
        remaining = deadline - self._clock()
        if remaining <= 0.0:
            raise TimeoutError(_STREAM_DEADLINE_MESSAGE)
        try:
            return _run_with_deadline(call, remaining)
        except _DeadlineExceeded:
            raise TimeoutError(_STREAM_DEADLINE_MESSAGE) from None


def _valid_mapping(value: Any) -> bool:
    return isinstance(value, Mapping)


def _valid_mapping_rows(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and all(
        isinstance(row, Mapping) for row in value
    )


def _valid_name_list(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and all(
        isinstance(name, str) for name in value
    )


def _valid_native_id(value: Any) -> bool:
    """A native id is a string or an integer other than a boolean."""
    if isinstance(value, bool):
        return False
    return isinstance(value, (str, int))


def _valid_optional_mapping(value: Any) -> bool:
    return value is None or isinstance(value, Mapping)


def _valid_find_message(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return False
    row, mailbox = value
    return isinstance(row, Mapping) and (
        mailbox is None or isinstance(mailbox, Mapping)
    )


def _valid_attachments(value: Any) -> bool:
    if not isinstance(value, (list, tuple)):
        return False
    for entry in value:
        if not isinstance(entry, Mapping):
            return False
        index = entry.get("index")
        if not isinstance(index, int) or isinstance(index, bool):
            return False
        if not isinstance(entry.get("name"), str):
            return False
        size = entry.get("size_bytes")
        if size is not None and (not isinstance(size, int) or isinstance(size, bool)):
            return False
        if not isinstance(entry.get("native_order_key", ""), str):
            return False
        unavailable = entry.get("unavailable_reason")
        if unavailable is not None and not isinstance(unavailable, str):
            return False
    return True


def _valid_body(value: Any) -> bool:
    if not isinstance(value, Mapping):
        return False
    if not all(
        isinstance(value.get(key), bool) for key in ("available", "readable", "partial")
    ):
        return False
    if not isinstance(value.get("headers"), Mapping):
        return False
    if not isinstance(value.get("body_text"), str):
        return False
    if not isinstance(value.get("source"), Mapping):
        return False
    if not isinstance(value.get("warnings"), (list, tuple)):
        return False
    attachments = value.get("attachments")
    if not isinstance(attachments, (list, tuple)):
        return False
    return all(
        isinstance(entry, Mapping) and isinstance(entry.get("name"), str)
        for entry in attachments
    )


#: Return-value validators of the protocol operations. External
#: drivers must return these shapes; invalid data is ``E_PLUGIN_FAILED``.
_RESULT_VALIDATORS: Final[dict[str, Callable[[Any], bool]]] = {
    "accounts": _valid_mapping_rows,
    "mailboxes": _valid_mapping_rows,
    "mailboxes_without_counters": _valid_mapping_rows,
    "resolve_mailbox": _valid_optional_mapping,
    "query": _valid_mapping_rows,
    "membership": _valid_mapping,
    "duplicate_counts": _valid_mapping,
    "recipients": _valid_mapping,
    "attachment_names": _valid_name_list,
    "find_message": _valid_find_message,
    "load_body": _valid_body,
    "load_snippet": _valid_body,
    "parse_native_id": _valid_native_id,
    "attachments": _valid_attachments,
}


def _validate_result(operation: str, value: Any, driver: str) -> None:
    validator = _RESULT_VALIDATORS.get(operation)
    if validator is not None and not validator(value):
        raise _invalid_result(driver, operation)


def _execute(
    operation: str,
    call: Callable[[], _T],
    *,
    driver: str,
    mode: str,
    timeout: float | None,
) -> _T:
    """Run one driver call in the selected execution mode."""
    api = _contract()
    deadline = api.METADATA_TIMEOUT_SECONDS if timeout is None else float(timeout)
    if mode == _LEGACY_DIRECT:
        # Legacy drivers keep their historical inline behavior: no mapping and no
        # result validation, only the elapsed-time check on return.
        started = time.monotonic()
        value = call()
        _check_elapsed(driver, started, deadline)
        return value
    attachments = operation in api.ATTACHMENT_OPERATIONS
    if mode == _DIRECT:
        started = time.monotonic()
        try:
            value = call()
        except MessageNotFound:
            raise
        except PluginError as exc:
            raise map_plugin_error(exc, driver=driver, attachments=attachments) from exc
        except Exception as exc:  # noqa: BLE001 - an unmapped plugin failure is not E_INTERNAL
            raise _plugin_failed(driver) from exc
        _check_elapsed(driver, started, deadline)
        _validate_result(operation, value, driver)
        return value
    try:
        value = _run_with_deadline(call, deadline)
    except _DeadlineExceeded:
        raise _timeout_error(driver) from None
    except MessageNotFound:
        raise
    except PluginError as exc:
        raise map_plugin_error(exc, driver=driver, attachments=attachments) from exc
    except Exception as exc:  # noqa: BLE001 - an unmapped plugin failure is not E_INTERNAL
        raise _plugin_failed(driver) from exc
    _validate_result(operation, value, driver)
    return value


def call_driver(
    operation: str,
    call: Callable[[], _T],
    *,
    driver: str,
    internal: bool | None = None,
    timeout: float | None = None,
    execution: str | None = None,
) -> _T:
    """Single wrapper for every driver operation.

    The ``code``/``exit`` belong to the closed core set: a :class:`PluginError`
    is mapped by ``reason`` and operation context (attachment vs. the rest), an
    unmapped plugin exception or an invalid return is ``E_PLUGIN_FAILED`` (exit
    3). ``execution`` selects ``"worker_thread"`` (daemon worker with hard
    deadline) or ``"direct"`` (caller thread, elapsed time checked on return);
    the legacy ``internal`` flag keeps its historical inline behavior for true
    and runs in a worker thread for false. ``timeout`` defaults to
    :data:`METADATA_TIMEOUT_SECONDS`, read at call time so tests can inject a
    short deadline.
    """
    mode = _resolve_mode(driver=driver, execution=execution, internal=internal)
    return _execute(operation, call, driver=driver, mode=mode, timeout=timeout)


def call_optional_operation(
    operation: str,
    backend: Any,
    *args: Any,
    driver: str,
    internal: bool | None = None,
    timeout: float | None = None,
    execution: str | None = None,
) -> Any:
    """Call one optional driver hook through the driver protocol.

    A driver that does not define ``operation`` receives nothing and the call
    returns ``None``. A driver that defines it runs through the driver call
    protocol, so the call keeps the metadata deadline and maps a plugin failure
    to the plugin error protocol. ``display_native_id`` of an external or
    declared-direct driver must return a valid native id: an invalid value is
    ``E_PLUGIN_FAILED``. The value of ``printed_messages`` is returned to the
    caller, which ignores it.
    """
    hook = getattr(backend, operation, None)
    if not callable(hook):
        return None
    mode = _mode_for_backend(
        backend, driver=driver, execution=execution, internal=internal
    )
    value = _execute(
        operation,
        lambda: hook(*args),
        driver=driver,
        mode=mode,
        timeout=timeout,
    )
    if operation == "display_native_id" and mode != _LEGACY_DIRECT:
        if not is_valid_native_id(value):
            raise _invalid_result(driver, operation)
    return value


class _DriverCallProxy:
    """Transparent proxy routing every protocol operation through the call protocol."""

    __slots__ = ("_backend", "_driver_name", "_mode", "_timeout")

    def __init__(
        self,
        backend: Any,
        *,
        driver: str,
        mode: str,
        timeout: float | None = None,
    ) -> None:
        self._backend = backend
        self._driver_name = driver
        self._mode = mode
        self._timeout = timeout

    @property
    def driver(self) -> str:
        return self._driver_name

    def __getattr__(self, name: str) -> Any:
        backend = object.__getattribute__(self, "_backend")
        value = getattr(backend, name)
        if name not in _contract().METADATA_OPERATIONS or not callable(value):
            return value
        driver = object.__getattribute__(self, "_driver_name")
        mode = object.__getattribute__(self, "_mode")
        timeout = object.__getattribute__(self, "_timeout")
        if name == "attachment_stream" and mode != _LEGACY_DIRECT:
            # Every block of a plugin attachment can block while the plugin
            # fetches it: the extraction engine bounds the stream with the
            # per-attachment deadline through its stream guard, never with the
            # metadata deadline.
            return value

        def wrapped(*args: Any, **kwargs: Any) -> Any:
            return _execute(
                name,
                lambda: value(*args, **kwargs),
                driver=driver,
                mode=mode,
                timeout=timeout,
            )

        return wrapped

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"DriverCallProxy(driver={self._driver_name!r})"


def wrap_driver(
    backend: Any,
    *,
    driver: str | None = None,
    internal: bool | None = None,
    timeout: float | None = None,
    execution: str | None = None,
) -> Any:
    """Wrap a backend so every operation goes through the driver call protocol.

    The query engine wraps the drivers of its pool once; wrapping an already
    wrapped backend is a no-op. The execution mode comes from ``execution`` when
    given, else from the backend's ``Capabilities.execution``, else from the
    legacy ``internal`` flag or the legacy built-in driver names.
    """
    if isinstance(backend, _DriverCallProxy):
        return backend
    name = str(driver if driver is not None else getattr(backend, "driver", "") or "")
    mode = _mode_for_backend(
        backend, driver=name, execution=execution, internal=internal
    )
    return _DriverCallProxy(backend, driver=name, mode=mode, timeout=timeout)


__all__ = [
    "AttachmentStreamGuard",
    "call_driver",
    "call_optional_operation",
    "map_plugin_error",
    "sanitize_error_field",
    "wrap_driver",
]
