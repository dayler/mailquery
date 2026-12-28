"""Public plugin API of mailquery (API 1).

An external backend plugin imports only this package from the core::

    from mailquery.plugins import PluginContext, PluginError, Reason

The backend protocol (operations and exact signatures), the common-model row
types and :class:`MailBackend` are re-exported here from
``mailquery.backends.base``; the contract values, errors, capability/metadata
types and :class:`PluginContext` come from ``mailquery.plugins.api``; and the
core-side error protocol (``call_driver``/``wrap_driver``, used by the core, not
by plugins) comes from ``mailquery.plugins.runtime``. It also re-exports
:func:`mailquery.native_ids.short_id`, the short-id calculation a driver may use
for its own native ids, and ``SHORT_ID_ALPHABET``.
"""

from __future__ import annotations

from mailquery.native_ids import short_id
from mailquery.plugins.api import (
    ATTACHMENT_OPERATIONS,
    ATTACHMENTS_MODES,
    CAPABILITY_KEYS,
    DETAIL_MAX_BYTES,
    DRIVER_NAME_MAX_LENGTH,
    DRIVER_NAME_PATTERN,
    ENTRY_POINT_GROUP,
    EXECUTION_MODES,
    EXTRACTION_TIMEOUT_SECONDS,
    HINT_MAX_BYTES,
    LOG_MESSAGE_MAX_BYTES,
    METADATA_OPERATIONS,
    METADATA_TIMEOUT_SECONDS,
    NATIVE_ORDERS,
    OPTIONAL_OPERATIONS,
    PLUGIN_API,
    READONLY_MODES,
    RESERVED_DRIVER_NAMES,
    SHORT_ID_ALPHABET,
    AttachmentsMode,
    Capabilities,
    DriverMetadata,
    ExecutionMode,
    NativeOrder,
    PluginContext,
    PluginError,
    ReadOnlyMode,
    Reason,
)
from mailquery.plugins.runtime import (
    AttachmentStreamGuard,
    call_driver,
    call_optional_operation,
    map_plugin_error,
    sanitize_error_field,
    wrap_driver,
)
from mailquery.backends.base import (
    AccountRow,
    AttachmentMetadataRow,
    AttachmentRow,
    BodyRow,
    BodySource,
    HeaderRow,
    MailBackend,
    MailboxRow,
    MessageNotFound,
    MessageRow,
    Uid,
)

__all__ = [
    "ATTACHMENT_OPERATIONS",
    "ATTACHMENTS_MODES",
    "AccountRow",
    "AttachmentMetadataRow",
    "AttachmentRow",
    "AttachmentStreamGuard",
    "AttachmentsMode",
    "BodyRow",
    "BodySource",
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
    "HeaderRow",
    "LOG_MESSAGE_MAX_BYTES",
    "METADATA_OPERATIONS",
    "METADATA_TIMEOUT_SECONDS",
    "MailBackend",
    "MailboxRow",
    "MessageNotFound",
    "MessageRow",
    "NATIVE_ORDERS",
    "NativeOrder",
    "OPTIONAL_OPERATIONS",
    "PLUGIN_API",
    "PluginContext",
    "PluginError",
    "READONLY_MODES",
    "Reason",
    "ReadOnlyMode",
    "SHORT_ID_ALPHABET",
    "Uid",
    "call_driver",
    "call_optional_operation",
    "map_plugin_error",
    "sanitize_error_field",
    "short_id",
    "wrap_driver",
]
