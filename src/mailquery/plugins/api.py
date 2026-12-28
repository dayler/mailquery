"""Public plugin API 1.

This package is the only mailquery surface an external backend plugin needs: the
``PLUGIN_API`` version, the closed ``Reason`` enum, :class:`PluginError` (the
plugin brings ``reason``/``hint``/``detail``/``log_message``/``plugin_code``; the
core owns ``code``/``exit``), :class:`PluginContext` with the services the core
hands to every plugin, and the capability/driver-metadata types the registry
validates.

The **core-side** error protocol lives in :mod:`mailquery.plugins.runtime` and is
re-exported here and by :mod:`mailquery.plugins`: :func:`call_driver` (single
wrapper: deadline, ``reason``→``code``/``exit`` mapping, sanitization,
invalid-return detection), :func:`wrap_driver` (the transparent proxy the query
engine uses), :func:`call_optional_operation` and
:class:`AttachmentStreamGuard`. The ``code``/``exit`` always belong to the closed
core set; a plugin only supplies a closed ``reason``, an optional validated
``plugin_code`` and sanitized ``hint``/``detail``/``log_message``. An unmapped
plugin failure is ``E_PLUGIN_FAILED`` (exit 3), never ``E_INTERNAL``; a core
failure stays ``E_INTERNAL`` (exit 1). Whether a call runs in a daemon worker
thread or directly in the caller thread is selected by the driver's declared
``Capabilities.execution`` (default ``"worker_thread"``).

An external plugin must import only this package from mailquery. It must not
import the backends, the store or any other internal module. The backend
protocol itself (operations and exact signatures) is defined by ``MailBackend``
in ``mailquery.backends.base`` and re-exported by :mod:`mailquery.plugins`.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Final, Literal, NoReturn, NotRequired, TypedDict

from mailquery.errors import MailqueryError, sanitize_plugin_code
from mailquery.native_ids import ALPHABET, DEFAULT_SHORT_ID_LENGTH, PluginNativeIds
from mailquery.native_ids import short_id as _native_short_id

#: Version of the plugin contract; closed for the 3.x line.
PLUGIN_API: Final[int] = 1

#: ``importlib.metadata`` entry point group every backend registers in.
ENTRY_POINT_GROUP: Final[str] = "mailquery.backends"

#: Driver names are file-system and log safe: ``<driver>.toml``, ``logs/<driver>.log``.
DRIVER_NAME_PATTERN: Final[re.Pattern[str]] = re.compile(r"[a-z0-9_]{1,64}")
DRIVER_NAME_MAX_LENGTH: Final[int] = 64

#: Legacy built-in driver names kept for modules that still identify them by name.
#: Execution policy is declared through ``Capabilities.execution``; this set is
#: only a compatibility alias and fallback for legacy drivers that declare none.
RESERVED_DRIVER_NAMES: Final[frozenset[str]] = frozenset({"apple_mail", "outlook"})

#: Alphabet of the short-id encoding.
SHORT_ID_ALPHABET: Final[str] = ALPHABET

#: Capability keys every plugin must declare; closed set.
CAPABILITY_KEYS: Final[tuple[str, ...]] = (
    "network",
    "readonly",
    "body_local",
    "attachments",
    "native_order",
)

READONLY_MODES: Final[frozenset[str]] = frozenset({"structural", "promise"})
ATTACHMENTS_MODES: Final[frozenset[str]] = frozenset({"local", "remote", "none"})
NATIVE_ORDERS: Final[frozenset[str]] = frozenset({"numeric", "text"})
EXECUTION_MODES: Final[frozenset[str]] = frozenset({"worker_thread", "direct"})

#: Metadata deadline per driver operation. Read on every call so a test
#: can inject a short deadline with ``mock.patch`` and never wait 30 s.
METADATA_TIMEOUT_SECONDS: Final[float] = 30.0

#: Documented default of the per-attachment extraction budget. The effective
#: value is ``[commands.attachments].timeout_seconds`` in the configuration.
EXTRACTION_TIMEOUT_SECONDS: Final[float] = 60.0

#: UTF-8 byte limits of the plugin-owned error fields.
HINT_MAX_BYTES: Final[int] = 300
DETAIL_MAX_BYTES: Final[int] = 200
LOG_MESSAGE_MAX_BYTES: Final[int] = 200

#: Every driver operation that crosses the core/plugin boundary (protocol v1).
METADATA_OPERATIONS: Final[frozenset[str]] = frozenset(
    {
        "accounts",
        "mailboxes",
        "mailboxes_without_counters",
        "resolve_mailbox",
        "query",
        "membership",
        "duplicate_counts",
        "recipients",
        "attachment_names",
        "find_message",
        "load_body",
        "load_snippet",
        "load_headers",
        "parse_native_id",
        "attachments",
        "attachment_stream",
        "unreadable_attachments",
    }
)

#: Operations whose ``reason`` uses the attachment mapping context.
ATTACHMENT_OPERATIONS: Final[frozenset[str]] = frozenset(
    {"attachment_names", "attachments", "attachment_stream", "unreadable_attachments"}
)

#: Optional driver hooks: the core calls each one only when the driver defines
#: it. They are not part of :data:`METADATA_OPERATIONS` and do not change
#: ``PLUGIN_API``: a driver without them behaves exactly as before.
OPTIONAL_OPERATIONS: Final[frozenset[str]] = frozenset(
    {"display_native_id", "printed_messages"}
)

ReadOnlyMode = Literal["structural", "promise"]
AttachmentsMode = Literal["local", "remote", "none"]
NativeOrder = Literal["numeric", "text"]
ExecutionMode = Literal["worker_thread", "direct"]


class Reason(str, Enum):
    """Closed ``reason`` enum of the plugin error protocol."""

    INVALID_UID = "invalid_uid"
    NOT_FOUND = "not_found"
    NOT_LOCAL = "not_local"
    NOT_DOWNLOADED = "not_downloaded"
    UNSUPPORTED = "unsupported"
    CORRUPT = "corrupt"
    SMIME = "smime"
    UNREADABLE = "unreadable"
    NETWORK = "network"
    PERMISSION = "permission"
    AUTH = "auth"
    BUSY = "busy"
    TIMEOUT = "timeout"
    OS_INCOMPATIBLE = "os_incompatible"
    CLIENT_NOT_RUNNING = "client_not_running"
    CLIENT_UNSUPPORTED = "client_unsupported"
    DEPENDENCY_MISSING = "dependency_missing"
    STORE_NOT_FOUND = "store_not_found"
    SCHEMA_UNSUPPORTED = "schema_unsupported"


class Capabilities(TypedDict):
    """Capability map every driver declares."""

    network: bool
    readonly: ReadOnlyMode
    body_local: bool
    attachments: AttachmentsMode
    native_order: NativeOrder
    #: Execution policy of the driver calls: ``worker_thread`` (default) or ``direct``.
    execution: NotRequired[ExecutionMode]


class DriverMetadata(TypedDict):
    """Metadata of one installed driver, resolved without opening the mail client."""

    driver: str
    plugin_api: int
    version: str
    capabilities: Capabilities
    internal: NotRequired[bool]


def _default_short_id(raw_id: str) -> str:
    """Return the ten-character short id of ``raw_id``."""
    return _native_short_id(str(raw_id), DEFAULT_SHORT_ID_LENGTH)


def _default_emit_warning(code: str, detail: str = "") -> None:
    """Drop a warning emitted by a plugin when the caller offers no sink."""
    return None


def _default_log_event(event: str, **fields: Any) -> None:
    """Drop a structured event emitted by a plugin when the caller offers no logger."""
    return None


def _default_abort_on_timeout(seconds: float, detail: str = "") -> NoReturn:
    """Raise ``E_CLIENT_TIMEOUT`` for a call that cannot be interrupted."""
    from mailquery.plugins.runtime import sanitize_error_field

    text = sanitize_error_field(detail, DETAIL_MAX_BYTES)
    message = "did not respond within the timeout"
    if text:
        message = f"{message}: {text}"
    hint = 'run "mailquery doctor" and check the driver; do not retry in a loop'
    raise MailqueryError(
        "E_CLIENT_TIMEOUT",
        message,
        hint,
        f"driver call did not respond within {float(seconds):g} s",
    )


@dataclass(frozen=True, slots=True)
class PluginContext:
    """What the core hands to a plugin when it is instantiated.

    Every plugin receives the same services regardless of platform: its driver
    name, the application home directory, its own temporary directory, the
    short-id calculation, the driver-scoped native id cache, an
    operation/session warning sink, a structured event logger and an abort helper
    for calls that cannot be interrupted. ``native_ids`` is ``None`` when the
    caller does not offer the cache (for example, a diagnostic check). Callbacks
    default to no-ops, and ``abort_on_timeout`` defaults to raising
    ``E_CLIENT_TIMEOUT``, so a context built without optional services still
    works.
    """

    home: Path
    tmp_dir: Path
    native_ids: PluginNativeIds | None = None
    driver: str = ""
    short_id: Callable[[str], str] = _default_short_id
    emit_warning: Callable[[str, str], None] = _default_emit_warning
    log_event: Callable[..., None] = _default_log_event
    abort_on_timeout: Callable[[float, str], NoReturn] = _default_abort_on_timeout


class PluginError(Exception):
    """Failure raised by a plugin: ``reason`` is closed, ``code``/``exit`` are the core's.

    ``plugin_code`` is an optional plugin-owned code matching
    ``[A-Z0-9_]{1,64}``; an invalid value is discarded. ``hint`` (English, ≤ 300
    bytes), ``detail`` (≤ 200 bytes) and ``log_message`` (≤ 200 bytes) must not
    contain PII, uids, paths or accounts; the core sanitizes them and never lets
    the plugin choose the error ``code``/``exit``.
    """

    def __init__(
        self,
        reason: Reason | str,
        hint: str = "",
        detail: str = "",
        log_message: str = "",
        plugin_code: str | None = None,
    ) -> None:
        self.reason: Reason | str = _normalize_reason(reason)
        self.hint = hint
        self.detail = detail
        self.log_message = log_message
        self.plugin_code: str | None = sanitize_plugin_code(plugin_code)
        text = detail or hint or _reason_value(self.reason)
        super().__init__(text)

    def __str__(self) -> str:  # pragma: no cover - trivial formatting
        return _reason_value(self.reason)


def _normalize_reason(reason: Reason | str) -> Reason | str:
    """Enum member when possible; an unknown value is kept for the core to map to a failure."""
    if isinstance(reason, Reason):
        return reason
    try:
        return Reason(reason)
    except ValueError:
        return reason


def _reason_value(reason: Reason | str) -> str:
    return reason.value if isinstance(reason, Reason) else str(reason)


from mailquery.plugins.runtime import (  # noqa: E402
    AttachmentStreamGuard,
    call_driver,
    call_optional_operation,
    map_plugin_error,
    sanitize_error_field,
    wrap_driver,
)

__all__ = [
    "ATTACHMENT_OPERATIONS",
    "ATTACHMENTS_MODES",
    "AttachmentStreamGuard",
    "CAPABILITY_KEYS",
    "Capabilities",
    "DETAIL_MAX_BYTES",
    "DRIVER_NAME_MAX_LENGTH",
    "DRIVER_NAME_PATTERN",
    "DriverMetadata",
    "ENTRY_POINT_GROUP",
    "EXECUTION_MODES",
    "EXTRACTION_TIMEOUT_SECONDS",
    "ExecutionMode",
    "HINT_MAX_BYTES",
    "LOG_MESSAGE_MAX_BYTES",
    "METADATA_OPERATIONS",
    "METADATA_TIMEOUT_SECONDS",
    "NATIVE_ORDERS",
    "NativeOrder",
    "OPTIONAL_OPERATIONS",
    "PLUGIN_API",
    "PluginContext",
    "PluginError",
    "READONLY_MODES",
    "Reason",
    "SHORT_ID_ALPHABET",
    "AttachmentsMode",
    "ReadOnlyMode",
    "call_driver",
    "call_optional_operation",
    "map_plugin_error",
    "sanitize_error_field",
    "wrap_driver",
]
