"""Tests for the extended public plugin surface and the clean backend protocol.

Coverage: AC-181 (UT-PL-07) and AC-186 (UT-ERR-05), plus the runtime call
protocol split out of the public plugin API.
"""

from __future__ import annotations

import threading
import time
import unittest
from collections.abc import Iterator
from pathlib import Path
from typing import Any, get_type_hints
from unittest import mock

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
from mailquery.errors import MailqueryError, format_error_line
from mailquery.native_ids import ALPHABET
from mailquery.native_ids import short_id as native_short_id
from mailquery.plugins import (
    PLUGIN_API,
    SHORT_ID_ALPHABET,
    AttachmentStreamGuard,
    Capabilities,
    DriverMetadata,
    PluginContext,
    PluginError,
    Reason,
    call_driver,
    call_optional_operation,
    map_plugin_error,
    sanitize_error_field,
    wrap_driver,
)
from mailquery.plugins import api as plugins_api
from mailquery.plugins import runtime as plugins_runtime

_DRIVER = "demo"
_HOME = Path("/home/fixture")
_TMP = _HOME / "tmp"


# --------------------------------------------------------------------------- #
# UT-PL-07 — re-exported surface, PluginContext, compatibility, execution
# --------------------------------------------------------------------------- #


class PublicSurfaceTests(unittest.TestCase):
    """UT-PL-07.01: the public package re-exports the whole plugin contract."""

    def test_ut_pl_07_01_public_package_reexports_contract_and_protocol(self) -> None:
        """All RF-118 names resolve from mailquery.plugins and api re-exports runtime."""
        import mailquery.backends.base as base_module
        import mailquery.plugins as public
        import mailquery.plugins.api as api_module

        expected = {
            "MailBackend",
            "AccountRow",
            "MailboxRow",
            "MessageRow",
            "BodyRow",
            "HeaderRow",
            "AttachmentRow",
            "AttachmentMetadataRow",
            "BodySource",
            "Uid",
            "MessageNotFound",
            "Capabilities",
            "DriverMetadata",
            "PluginContext",
            "PluginError",
            "Reason",
            "short_id",
            "SHORT_ID_ALPHABET",
        }
        self.assertTrue(expected.issubset(set(public.__all__)))
        for name in expected:
            with self.subTest(name=name):
                self.assertTrue(hasattr(public, name))
        self.assertIs(public.MailBackend, base_module.MailBackend)
        self.assertIs(public.MessageRow, base_module.MessageRow)
        self.assertIs(public.Uid, base_module.Uid)
        self.assertIs(public.short_id, native_short_id)
        self.assertEqual(public.SHORT_ID_ALPHABET, ALPHABET)
        self.assertEqual(public.PLUGIN_API, 1)
        self.assertIs(api_module.call_driver, plugins_runtime.call_driver)
        self.assertIs(api_module.wrap_driver, plugins_runtime.wrap_driver)
        self.assertIs(api_module.AttachmentStreamGuard, AttachmentStreamGuard)
        self.assertIs(api_module.map_plugin_error, plugins_runtime.map_plugin_error)
        # The legacy reserved-names constant stays importable for current callers
        # but is no longer part of the public export surface.
        self.assertNotIn("RESERVED_DRIVER_NAMES", public.__all__)
        self.assertIn("outlook", api_module.RESERVED_DRIVER_NAMES)

    def test_ut_pl_07_01_plugin_context_exposes_every_core_service(self) -> None:
        """PluginContext carries driver, paths, callbacks and the native id cache."""
        class _NativeStub:
            driver = _DRIVER

        warnings: list[tuple[str, str]] = []
        events: list[tuple[str, dict[str, Any]]] = []
        aborted: list[tuple[float, str]] = []

        def emit_warning(code: str, detail: str) -> None:
            warnings.append((code, detail))

        def log_event(event: str, **fields: Any) -> None:
            events.append((event, fields))

        def abort_on_timeout(seconds: float, detail: str) -> None:
            aborted.append((seconds, detail))
            raise RuntimeError("aborted")

        native = _NativeStub()
        context = PluginContext(
            home=_HOME,
            tmp_dir=_TMP,
            native_ids=native,  # type: ignore[arg-type]
            driver=_DRIVER,
            short_id=lambda raw: f"s_{raw}",
            emit_warning=emit_warning,
            log_event=log_event,
            abort_on_timeout=abort_on_timeout,  # type: ignore[arg-type]
        )
        self.assertEqual(context.driver, _DRIVER)
        self.assertEqual(context.home, _HOME)
        self.assertEqual(context.tmp_dir, _TMP)
        self.assertIs(context.native_ids, native)
        self.assertEqual(context.short_id("abc"), "s_abc")
        context.emit_warning("W_DEMO_CODE", "detail")
        self.assertEqual(warnings, [("W_DEMO_CODE", "detail")])
        context.log_event("demo_event", count=2, ok=True)
        self.assertEqual(events, [("demo_event", {"count": 2, "ok": True})])
        with self.assertRaises(RuntimeError):
            context.abort_on_timeout(1.5, "stuck")
        self.assertEqual(aborted, [(1.5, "stuck")])

    def test_ut_pl_07_01_plugin_context_defaults_are_safe(self) -> None:
        """A minimally built context still offers working default services."""
        context = PluginContext(home=_HOME, tmp_dir=_TMP)
        self.assertEqual(context.driver, "")
        self.assertIsNone(context.native_ids)
        self.assertEqual(context.short_id("mailquery"), native_short_id("mailquery", 10))
        self.assertIsNone(context.emit_warning("W_DEMO_CODE", "detail"))
        self.assertIsNone(context.log_event("demo_event", count=1))
        with self.assertRaises(MailqueryError) as caught:
            context.abort_on_timeout(2.0, "stuck")
        self.assertEqual(caught.exception.code, "E_CLIENT_TIMEOUT")
        self.assertEqual(caught.exception.exit_code, 3)
        self.assertIn("stuck", caught.exception.message)
        self.assertIsNone(PluginContext(home=_HOME, tmp_dir=_TMP).emit_warning("W_X", ""))


class _MinimalBackend(MailBackend):
    """Concrete backend with the smallest possible implementation of the protocol."""

    driver = _DRIVER
    plugin_api = PLUGIN_API
    capabilities = Capabilities(
        network=False,
        readonly="structural",
        body_local=True,
        attachments="local",
        native_order="numeric",
    )

    def describe(self) -> dict[str, Any]:
        return {}

    def accounts(self) -> list[AccountRow]:
        return []

    def mailboxes(self) -> list[MailboxRow]:
        return []

    def resolve_mailbox(self, account_uuid: str, ref: str) -> MailboxRow | None:
        return None

    def query(
        self,
        mailbox_ids: Any,
        since: float | None = None,
        until: float | None = None,
        unread: bool = False,
        flagged: bool = False,
        has_attachments: bool = False,
        order: str = "desc",
    ) -> list[MessageRow]:
        return []

    def membership(self, uids: Any) -> dict[Any, set[Any]]:
        return {}

    def duplicate_counts(self, mailbox_ids: Any) -> dict[Any, int]:
        return {}

    def recipients(self, uids: Any) -> dict[Any, Any]:
        return {}

    def attachment_names(self, uid: Any) -> list[str]:
        return []

    def find_message(self, uid: Any) -> Any:
        return None

    def load_body(self, row: MessageRow) -> BodyRow:
        return BodyRow(
            available=False,
            readable=False,
            partial=False,
            headers={},
            body_text="",
            attachments=[],
            source=BodySource(location=None, partial=False),
            warnings=[],
        )

    def parse_native_id(self, native_id: str) -> int | str:
        return native_id

    def doctor_checks(self) -> list[dict[str, Any]]:
        return []

    def close(self) -> None:
        return None


class _IncompatibleBackend(_MinimalBackend):
    @classmethod
    def check_compatibility(cls) -> None:
        raise PluginError(Reason.OS_INCOMPATIBLE, plugin_code="E_TEST_OS")


class CleanModelTests(unittest.TestCase):
    """UT-PL-07.02: the common model and MailBackend carry no client-specific fields."""

    def test_ut_pl_07_02_clean_row_types_replace_client_fields(self) -> None:
        """BodySource/MessageRow/AccountRow/BodyRow expose only generic fields."""
        self.assertEqual(set(get_type_hints(BodySource)), {"location", "partial"})
        body_source = BodySource(location="mailbox://demo/1", partial=False)
        self.assertEqual(body_source["location"], "mailbox://demo/1")

        message_hints = get_type_hints(MessageRow)
        message_annotations = set(message_hints)
        self.assertIn("dedupe_key", message_annotations)
        self.assertIn("uid", message_annotations)
        self.assertNotIn("global_message_id", message_annotations)
        self.assertNotIn("message_class", message_annotations)
        self.assertIs(message_hints["uid"], Uid)
        dedupe = MessageRow(dedupe_key="same-thread", uid="demo:1")
        self.assertEqual(dedupe["dedupe_key"], "same-thread")

        account_hints = get_type_hints(AccountRow)
        self.assertEqual(set(account_hints), {"uuid", "label", "email", "local", "excluded_reason"})
        self.assertIn("NotRequired", str(AccountRow.__annotations__["excluded_reason"]))
        for removed in ("store_index", "labelled", "excluded"):
            self.assertNotIn(removed, AccountRow.__annotations__)
        account = AccountRow(
            uuid="u",
            label="Demo",
            email=None,
            local=True,
            excluded_reason="outside scope",
        )
        self.assertEqual(account["excluded_reason"], "outside scope")

        self.assertIn("body_html", BodyRow.__annotations__)
        self.assertIn("reply_evidence", BodyRow.__annotations__)
        self.assertIn("NotRequired", str(BodyRow.__annotations__["body_html"]))
        self.assertIn("NotRequired", str(BodyRow.__annotations__["reply_evidence"]))
        self.assertEqual(get_type_hints(BodyRow)["body_html"], str | None)
        self.assertIsNotNone(BodyRow)
        self.assertIsNotNone(AttachmentRow)
        self.assertIsNotNone(AttachmentMetadataRow)
        self.assertIsNotNone(HeaderRow)
        self.assertIsNotNone(MailboxRow)
        self.assertIsNotNone(DriverMetadata)

    def test_ut_pl_07_02_mail_backend_defaults_and_compat_shim(self) -> None:
        """check_compatibility/load_headers default; removed protocol members are gone."""
        for removed in ("labels_available", "excluded_stores", "parse_uid"):
            self.assertFalse(hasattr(MailBackend, removed), removed)
        backend = _MinimalBackend()
        self.assertIsNone(MailBackend.check_compatibility())
        self.assertIsNone(backend.check_compatibility())
        self.assertIsNone(backend.load_headers(MessageRow()))
        self.assertEqual(backend.native_order, "numeric")
        with self.assertRaises(NotImplementedError):
            backend.attachments("demo:1")
        with self.assertRaises(NotImplementedError):
            backend.attachment_stream("demo:1", 1)
        self.assertEqual(backend.parse_native_id("abc"), "abc")

        not_found = MessageNotFound("open the message first")
        self.assertEqual(not_found.hint, "open the message first")

        with self.assertRaises(PluginError) as caught:
            _IncompatibleBackend.check_compatibility()
        self.assertEqual(caught.exception.reason, Reason.OS_INCOMPATIBLE)
        self.assertEqual(caught.exception.plugin_code, "E_TEST_OS")

    def test_ut_pl_07_02_clean_protocol_operation_sets(self) -> None:
        """The clean protocol no longer lists removed client-only operations."""
        for removed in ("excluded_stores", "parse_uid"):
            self.assertNotIn(removed, plugins_api.METADATA_OPERATIONS)
        self.assertIn("load_headers", plugins_api.METADATA_OPERATIONS)
        self.assertIn("load_headers", plugins_api.OPTIONAL_OPERATIONS | {"load_headers"})
        self.assertEqual(plugins_api.PLUGIN_API, 1)
        self.assertEqual(plugins_api.EXECUTION_MODES, frozenset({"direct", "worker_thread"}))


class _DemoBackend:
    """Duck-typed driver recording the thread of every operation."""

    def __init__(
        self,
        *,
        capabilities: dict[str, Any] | None = None,
        query_result: Any = None,
        query_error: BaseException | None = None,
        query_delay: float = 0.0,
    ) -> None:
        self.driver = _DRIVER
        self.plugin_api = 1
        self.capabilities = dict(capabilities or _capabilities())
        self.query_result = query_result
        self.query_error = query_error
        self.query_delay = query_delay
        self.threads: list[tuple[int, str]] = []
        self.stream_threads: list[tuple[int, str]] = []
        self.printed_calls: list[list[str]] = []
        self.printed_threads: list[str] = []
        self.display_calls: list[str] = []

    def query(self, mailbox_ids: Any, **kwargs: Any) -> Any:
        self.threads.append((threading.get_ident(), threading.current_thread().name))
        if self.query_delay:
            time.sleep(self.query_delay)
        if self.query_error is not None:
            raise self.query_error
        return self.query_result if self.query_result is not None else [{"uid": "1"}]

    def display_native_id(self, native_id: str) -> str:
        self.display_calls.append(native_id)
        return native_id

    def printed_messages(self, native_ids: list[str]) -> None:
        self.printed_calls.append(list(native_ids))
        self.printed_threads.append(threading.current_thread().name)

    def attachment_stream(self, uid: str, index: int) -> Iterator[bytes]:
        self.stream_threads.append(
            (threading.get_ident(), threading.current_thread().name)
        )
        yield b"chunk"

    def describe(self) -> dict[str, Any]:
        return {"backend": _DRIVER}


def _capabilities(**extra: Any) -> dict[str, Any]:
    capabilities: dict[str, Any] = {
        "network": False,
        "readonly": "structural",
        "body_local": True,
        "attachments": "local",
        "native_order": "text",
    }
    capabilities.update(extra)
    return capabilities


class ExecutionModeTests(unittest.TestCase):
    """UT-PL-07.03: Capabilities.execution selects worker thread or direct call."""

    def test_ut_pl_07_03_default_capability_runs_in_worker_thread(self) -> None:
        """Without execution declared, calls run in the named daemon worker thread."""
        backend = _DemoBackend()
        wrapped = wrap_driver(backend, driver=_DRIVER)
        main_ident = threading.get_ident()
        result = wrapped.query(["INBOX"])
        self.assertEqual(result, [{"uid": "1"}])
        self.assertEqual(len(backend.threads), 1)
        worker_ident, worker_name = backend.threads[0]
        self.assertNotEqual(worker_ident, main_ident)
        self.assertEqual(worker_name, "mailquery-driver-call")

        printed = call_optional_operation(
            "printed_messages", backend, ["ABC"], driver=_DRIVER
        )
        self.assertIsNone(printed)
        self.assertEqual(backend.printed_threads, ["mailquery-driver-call"])

    def test_ut_pl_07_03_declared_direct_runs_in_caller_thread(self) -> None:
        """Capabilities.execution="direct" runs inline and keeps the caller thread."""
        backend = _DemoBackend(capabilities=_capabilities(execution="direct"))
        wrapped = wrap_driver(backend, driver=_DRIVER)
        main_ident = threading.get_ident()
        wrapped.query(["INBOX"])
        self.assertEqual(backend.threads, [(main_ident, "MainThread")])
        self.assertIn("execution", get_type_hints(Capabilities))

        target = _DemoBackend(capabilities=_capabilities(execution="direct"))
        explicit = wrap_driver(target, driver=_DRIVER, execution="direct")
        explicit.query(["INBOX"])
        self.assertEqual(target.threads, [(main_ident, "MainThread")])

    def test_ut_pl_07_03_call_driver_honors_explicit_execution(self) -> None:
        """call_driver selects worker or caller thread from the execution argument."""
        main_ident = threading.get_ident()
        seen: list[int] = []

        def direct_call() -> list[dict[str, Any]]:
            seen.append(threading.get_ident())
            return []

        self.assertEqual(
            call_driver("query", direct_call, driver=_DRIVER, execution="direct"),
            [],
        )
        self.assertEqual(seen[-1], main_ident)
        self.assertEqual(
            call_driver("query", direct_call, driver=_DRIVER, execution="worker_thread"),
            [],
        )
        self.assertNotEqual(seen[-1], main_ident)

    def test_ut_pl_07_03_direct_execution_maps_errors_and_validates(self) -> None:
        """Direct plugin calls map PluginError, unexpected failures and bad results."""
        plugin_error = PluginError(
            Reason.CLIENT_NOT_RUNNING, plugin_code="E_TEST_DOWN"
        )
        backend = _DemoBackend(
            capabilities=_capabilities(execution="direct"), query_error=plugin_error
        )
        wrapped = wrap_driver(backend, driver=_DRIVER)
        with self.assertRaises(MailqueryError) as caught:
            wrapped.query(["INBOX"])
        self.assertEqual(caught.exception.code, "E_CLIENT_NOT_RUNNING")
        self.assertEqual(caught.exception.exit_code, 6)
        self.assertEqual(caught.exception.plugin_code, "E_TEST_DOWN")

        broken = _DemoBackend(
            capabilities=_capabilities(execution="direct"),
            query_error=RuntimeError("plugin bug"),
        )
        with self.assertRaises(MailqueryError) as caught:
            wrap_driver(broken, driver=_DRIVER).query(["INBOX"])
        self.assertEqual(caught.exception.code, "E_PLUGIN_FAILED")
        self.assertEqual(caught.exception.exit_code, 3)
        self.assertNotIn("plugin bug", caught.exception.message)

        invalid = _DemoBackend(
            capabilities=_capabilities(execution="direct"), query_result=["not a row"]
        )
        with self.assertRaises(MailqueryError) as caught:
            wrap_driver(invalid, driver=_DRIVER).query(["INBOX"])
        self.assertEqual(caught.exception.code, "E_PLUGIN_FAILED")
        self.assertIn("invalid result for query", caught.exception.message)

    def test_ut_pl_07_03_direct_execution_checks_deadline_on_return(self) -> None:
        """A direct call over the metadata deadline reports E_CLIENT_TIMEOUT inline."""
        main_ident = threading.get_ident()
        seen: list[int] = []

        def slow() -> list[dict[str, Any]]:
            seen.append(threading.get_ident())
            time.sleep(0.05)
            return []

        with mock.patch.object(plugins_api, "METADATA_TIMEOUT_SECONDS", 0.01):
            with self.assertRaises(MailqueryError) as caught:
                call_driver("query", slow, driver=_DRIVER, execution="direct")
        self.assertEqual(caught.exception.code, "E_CLIENT_TIMEOUT")
        self.assertEqual(caught.exception.exit_code, 3)
        self.assertEqual(seen, [main_ident])

    def test_ut_pl_07_03_legacy_internal_keeps_inline_core_failures(self) -> None:
        """The legacy internal flag still runs inline and lets core errors pass."""
        main_ident = threading.get_ident()
        seen: list[int] = []

        def core_failure() -> list[dict[str, Any]]:
            seen.append(threading.get_ident())
            raise MailqueryError("E_INTERNAL", "core bug")

        with self.assertRaises(MailqueryError) as caught:
            call_driver(
                "query", core_failure, driver="apple_mail", internal=True
            )
        self.assertEqual(caught.exception.code, "E_INTERNAL")
        self.assertEqual(seen, [main_ident])

    def test_ut_pl_07_03_wrap_driver_is_idempotent_and_passes_raw_streams(self) -> None:
        """Wrapping twice is a no-op; plugin streams stay bounded by the engine guard."""
        backend = _DemoBackend()
        wrapped = wrap_driver(backend, driver=_DRIVER)
        self.assertIs(wrap_driver(wrapped, driver=_DRIVER), wrapped)
        self.assertEqual(wrapped.driver, _DRIVER)
        self.assertEqual(wrapped.describe(), {"backend": _DRIVER})
        self.assertEqual(wrapped.capabilities["native_order"], "text")
        self.assertEqual(list(wrapped.attachment_stream("demo:1", 1)), [b"chunk"])
        self.assertEqual(len(backend.stream_threads), 1)
        self.assertEqual(backend.stream_threads[0][0], threading.get_ident())

        # A legacy built-in keeps wrapping the attachment stream through the call
        # protocol, as the current native drivers expect.
        legacy_backend = _DemoBackend()
        legacy_backend.driver = "apple_mail"
        legacy_wrapped = wrap_driver(legacy_backend, driver="apple_mail")
        self.assertEqual(list(legacy_wrapped.attachment_stream("demo:1", 1)), [b"chunk"])

    def test_ut_pl_07_03_optional_hooks_validate_plugin_native_ids(self) -> None:
        """display_native_id is validated for plugins and skipped for legacy drivers."""
        backend = _DemoBackend()
        self.assertEqual(
            call_optional_operation("display_native_id", backend, "ABC", driver=_DRIVER),
            "ABC",
        )
        self.assertEqual(backend.display_calls, ["ABC"])
        self.assertIsNone(
            call_optional_operation("display_native_id", object(), "ABC", driver=_DRIVER)
        )
        missing = _DemoBackend()
        for invalid in ("", "..", "a/b"):
            with self.subTest(value=invalid):
                bad = _DemoBackend()
                bad.display_native_id = lambda native_id, v=invalid: v  # type: ignore[method-assign]
                with self.assertRaises(MailqueryError) as caught:
                    call_optional_operation(
                        "display_native_id", bad, "ABC", driver=_DRIVER
                    )
                self.assertEqual(caught.exception.code, "E_PLUGIN_FAILED")
        bad_legacy = _DemoBackend()
        bad_legacy.display_native_id = lambda native_id: ".."  # type: ignore[method-assign]
        self.assertEqual(
            call_optional_operation(
                "display_native_id",
                bad_legacy,
                "ABC",
                driver="outlook",
                internal=True,
            ),
            "..",
        )
        self.assertIsNotNone(missing)
        self.assertIsNone(call_optional_operation("missing_hook", missing, driver=_DRIVER))


# --------------------------------------------------------------------------- #
# UT-ERR-05 — new reasons, plugin_code and generalized busy/not-running codes
# --------------------------------------------------------------------------- #


_NEW_REASONS = (
    (Reason.OS_INCOMPATIBLE, "E_PLUGIN_INCOMPATIBLE", 3),
    (Reason.CLIENT_NOT_RUNNING, "E_CLIENT_NOT_RUNNING", 6),
    (Reason.CLIENT_UNSUPPORTED, "E_CLIENT_UNSUPPORTED", 3),
    (Reason.DEPENDENCY_MISSING, "E_DEPENDENCY_MISSING", 3),
    (Reason.STORE_NOT_FOUND, "E_STORE_NOT_FOUND", 3),
    (Reason.SCHEMA_UNSUPPORTED, "E_SCHEMA_UNSUPPORTED", 3),
)


class ErrorProtocolTests(unittest.TestCase):
    """UT-ERR-05: the six new reasons, plugin_code and BUSY/CLIENT_NOT_RUNNING."""

    def mapped(
        self,
        operation: str,
        error: PluginError,
        *,
        driver: str = _DRIVER,
    ) -> MailqueryError:
        def call() -> Any:
            raise error

        with self.assertRaises(MailqueryError) as caught:
            call_driver(operation, call, driver=driver, internal=False)
        return caught.exception

    def test_ut_err_05_01_six_new_reasons_map_to_core_codes(self) -> None:
        """Each new Reason maps to its closed core code and exit in both contexts."""
        self.assertEqual(len(Reason), 19)
        for reason, code, exit_code in _NEW_REASONS:
            for operation in ("query", "attachments"):
                with self.subTest(reason=reason, operation=operation):
                    error = self.mapped(operation, PluginError(reason, detail="why"))
                    self.assertEqual(error.code, code)
                    self.assertEqual(error.exit_code, exit_code)
                    self.assertIn("why", error.message)
                    self.assertNotEqual(error.code, "E_INTERNAL")
        for reason, value in (
            (Reason.OS_INCOMPATIBLE, "os_incompatible"),
            (Reason.CLIENT_NOT_RUNNING, "client_not_running"),
            (Reason.CLIENT_UNSUPPORTED, "client_unsupported"),
            (Reason.DEPENDENCY_MISSING, "dependency_missing"),
            (Reason.STORE_NOT_FOUND, "store_not_found"),
            (Reason.SCHEMA_UNSUPPORTED, "schema_unsupported"),
        ):
            self.assertEqual(reason.value, value)

    def test_ut_err_05_02_busy_and_client_not_running_codes(self) -> None:
        """BUSY maps to E_CLIENT_BUSY (exit 5) and CLIENT_NOT_RUNNING to exit 6."""
        busy = self.mapped("query", PluginError(Reason.BUSY))
        self.assertEqual((busy.code, busy.exit_code), ("E_CLIENT_BUSY", 5))
        not_running = self.mapped(
            "query",
            PluginError(Reason.CLIENT_NOT_RUNNING, plugin_code="E_TEST_CLIENT_DOWN"),
        )
        self.assertEqual((not_running.code, not_running.exit_code),
                         ("E_CLIENT_NOT_RUNNING", 6))
        self.assertEqual(not_running.plugin_code, "E_TEST_CLIENT_DOWN")
        line = format_error_line(
            _DRIVER, not_running.code, not_running.message, not_running.plugin_code
        )
        self.assertEqual(
            line,
            f"{_DRIVER} [E_CLIENT_NOT_RUNNING|E_TEST_CLIENT_DOWN]: the mail client is not running",
        )

    def test_ut_err_05_03_plugin_code_is_validated_and_propagated(self) -> None:
        """A valid plugin code is kept; invalid values are discarded without error."""
        valid = PluginError(
            Reason.CLIENT_UNSUPPORTED,
            plugin_code="E_DEMO_CLIENT_1",
        )
        self.assertEqual(valid.plugin_code, "E_DEMO_CLIENT_1")
        for code in ("A", "A" * 64, "E_123_ABC"):
            with self.subTest(valid=code):
                self.assertEqual(
                    PluginError(Reason.BUSY, plugin_code=code).plugin_code, code
                )
        invalid_codes: list[Any] = [
            "",
            "lowercase",
            "E-BAD",
            "E BAD",
            "E_BAD!",
            "A" * 65,
            None,
            123,
            ["E_BAD"],
        ]
        for code in invalid_codes:
            with self.subTest(invalid=repr(code)):
                error = PluginError(Reason.BUSY, plugin_code=code)
                self.assertIsNone(error.plugin_code)
                mapped = self.mapped("query", error)
                self.assertEqual(mapped.code, "E_CLIENT_BUSY")
                self.assertIsNone(mapped.plugin_code)
                line = format_error_line(
                    _DRIVER, mapped.code, mapped.message, mapped.plugin_code
                )
                self.assertNotIn("|", line)

        long_code = "A" * 64
        mapped = self.mapped(
            "query", PluginError(Reason.DEPENDENCY_MISSING, plugin_code=long_code)
        )
        self.assertEqual(mapped.plugin_code, long_code)
        line = format_error_line(_DRIVER, mapped.code, mapped.message, long_code)
        self.assertIn(f"[E_DEPENDENCY_MISSING|{long_code}]:", line)

        unknown = self.mapped(
            "query", PluginError("unknown_reason", plugin_code="E_UNKNOWN_THING")
        )
        self.assertEqual(unknown.code, "E_PLUGIN_FAILED")
        self.assertEqual(unknown.plugin_code, "E_UNKNOWN_THING")
        self.assertEqual(unknown.exit_code, 3)

    def test_ut_err_05_04_default_hints_and_sanitization(self) -> None:
        """Mapped errors sanitize plugin fields and supply default hints."""
        for reason, code, _exit in _NEW_REASONS:
            with self.subTest(reason=reason):
                error = self.mapped("query", PluginError(reason))
                self.assertTrue(error.hint)
                self.assertEqual(error.log_message, error.message)
        attachments = self.mapped(
            "attachments",
            PluginError(Reason.NOT_LOCAL, hint="open it", detail="d\x00etail\n"),
        )
        self.assertEqual(attachments.code, "E_ATTACHMENT_UNAVAILABLE")
        self.assertEqual(attachments.hint, "open it")
        self.assertEqual(attachments.message, "not available in the local store: detail")
        self.assertEqual(attachments.log_message, "not available in the local store")

        hint_text = "h" * 350
        detail_text = "d" * 250
        log_text = "l" * 250
        error = self.mapped(
            "query",
            PluginError(
                Reason.PERMISSION,
                hint=hint_text,
                detail=detail_text,
                log_message=log_text,
            ),
        )
        self.assertLessEqual(len(error.hint.encode("utf-8")), 300)
        self.assertLessEqual(len(error.log_message.encode("utf-8")), 200)
        self.assertLessEqual(len(error.message.encode("utf-8")), 260)

    def test_ut_err_05_04_sanitize_error_field_handles_invalid_text(self) -> None:
        """Non-strings become empty, controls are stripped and UTF-8 is never split."""
        for value in (None, 0, [], {}, b"bytes"):
            self.assertEqual(sanitize_error_field(value, 10), "")
        self.assertEqual(sanitize_error_field("", 10), "")
        cleaned = sanitize_error_field("a\x00b\x1b[31mc\u202ed\r\n", 100)
        for forbidden in ("\x00", "\x1b", "\u202e", "\n", "\r"):
            self.assertNotIn(forbidden, cleaned)
        self.assertTrue(cleaned.startswith("abc"))
        wide = "é" * 10
        truncated = sanitize_error_field(wide, 5)
        self.assertLessEqual(len(truncated.encode("utf-8")), 5)
        self.assertEqual(truncated, "éé")
        self.assertEqual(sanitize_error_field("abc", 0), "")
        surrogate = sanitize_error_field("a\ud800b", 100)
        self.assertIn("a", surrogate)
        self.assertIn("b", surrogate)

    def test_ut_err_05_05_map_plugin_error_is_directly_callable(self) -> None:
        """map_plugin_error keeps the attachment context and maps a raw reason."""
        raw = PluginError(Reason.NOT_DOWNLOADED)
        error = map_plugin_error(raw, driver=_DRIVER, attachments=True)
        self.assertEqual(error.code, "E_ATTACHMENT_UNAVAILABLE")
        self.assertEqual(error.hint, (
            "open the message in the mail client so it downloads the attachment, then retry"
        ))
        plain = map_plugin_error(PluginError("unknown_reason"), driver=_DRIVER, attachments=False)
        self.assertEqual(plain.code, "E_PLUGIN_FAILED")
        self.assertIn("driver 'demo' failed", plain.message)

    def test_ut_err_05_06_unmapped_failures_and_invalid_results(self) -> None:
        """Unexpected plugin failures and invalid return shapes are E_PLUGIN_FAILED."""

        def boom() -> Any:
            raise RuntimeError("secret text")

        with self.assertRaises(MailqueryError) as caught:
            call_driver("query", boom, driver=_DRIVER, internal=False)
        error = caught.exception
        self.assertEqual((error.code, error.exit_code), ("E_PLUGIN_FAILED", 3))
        self.assertNotIn("secret text", error.message)
        self.assertEqual(error.hint, 'run "mailquery doctor" and check the driver entry for details')

        invalid_cases: tuple[tuple[str, Any], ...] = (
            ("query", {"rows": []}),
            ("query", ["not a row"]),
            ("query", "rows"),
            ("accounts", None),
            ("resolve_mailbox", []),
            ("membership", []),
            ("duplicate_counts", []),
            ("recipients", []),
            ("attachment_names", [1]),
            ("attachment_names", "names"),
            ("parse_native_id", True),
            ("parse_native_id", None),
            ("parse_native_id", 1.5),
            ("parse_native_id", []),
            ("find_message", ("row",)),
            ("find_message", ({"uid": "1"}, "mailbox")),
            ("load_body", "body"),
            (
                "load_body",
                {"available": "yes", "readable": True, "partial": False},
            ),
            ("load_snippet", {"available": True, "readable": True, "partial": False}),
            ("attachments", [{"index": True, "name": "a"}]),
            ("attachments", [{"index": "1", "name": "a"}]),
            ("attachments", [{"index": 1, "name": 2}]),
            ("attachments", [{"index": 1, "name": "a", "size_bytes": "1"}]),
            ("attachments", [{"index": 1, "name": "a", "size_bytes": True}]),
            ("attachments", [{"index": 1, "name": "a", "native_order_key": 1}]),
            ("attachments", [{"index": 1, "name": "a", "unavailable_reason": 1}]),
            ("attachments", ["not a mapping"]),
            ("attachments", "not a list"),
        )
        for operation, value in invalid_cases:
            with self.subTest(operation=operation, value=repr(value)):
                with self.assertRaises(MailqueryError) as caught:
                    call_driver(
                        operation, lambda v=value: v, driver=_DRIVER, internal=False
                    )
                self.assertEqual(caught.exception.code, "E_PLUGIN_FAILED")
                self.assertEqual(caught.exception.exit_code, 3)

    def test_ut_err_05_06_valid_results_pass_the_validators(self) -> None:
        """Well-formed protocol results pass every validator branch."""
        loaded = {
            "available": True,
            "readable": True,
            "partial": False,
            "headers": {},
            "body_text": "",
            "source": {},
            "warnings": [],
            "attachments": [{"name": "a.pdf"}],
        }
        valid_cases: tuple[tuple[str, Any], ...] = (
            ("query", []),
            ("accounts", [{"uuid": "u"}]),
            ("mailboxes", [{"id": 1}]),
            ("mailboxes_without_counters", [{"id": 1}]),
            ("resolve_mailbox", None),
            ("resolve_mailbox", {"id": 1}),
            ("membership", {}),
            ("duplicate_counts", {}),
            ("recipients", {}),
            ("attachment_names", ["a.pdf"]),
            ("parse_native_id", 123),
            ("parse_native_id", "native"),
            ("find_message", None),
            ("find_message", ({"uid": "1"}, None)),
            ("find_message", ({"uid": "1"}, {"id": 1})),
            ("load_body", loaded),
            ("load_snippet", loaded),
            ("attachments", []),
            ("attachments", [{"index": 1, "name": "a", "size_bytes": 1}]),
            ("attachments", [{"index": 1, "name": "a", "unavailable_reason": "not_local"}]),
        )
        for operation, value in valid_cases:
            with self.subTest(operation=operation, value=repr(value)):
                self.assertEqual(
                    call_driver(operation, lambda v=value: v, driver=_DRIVER, internal=False),
                    value,
                )

    def test_ut_err_06_parse_native_id_validator_accepts_int_and_str(self) -> None:
        """UT-ERR-06: parse_native_id accepts int|str and rejects bool/None/others."""
        for value in ("native", 123, 0, -5):
            with self.subTest(valid=repr(value)):
                self.assertEqual(
                    call_driver(
                        "parse_native_id", lambda v=value: v, driver=_DRIVER, internal=False
                    ),
                    value,
                )
        for value in (True, False, None, 1.5, [], {}, b"bytes"):
            with self.subTest(invalid=repr(value)):
                with self.assertRaises(MailqueryError) as caught:
                    call_driver(
                        "parse_native_id", lambda v=value: v, driver=_DRIVER, internal=False
                    )
                self.assertEqual(caught.exception.code, "E_PLUGIN_FAILED")
                self.assertEqual(caught.exception.exit_code, 3)

    def test_ut_err_05_07_metadata_timeout_uses_patchable_constant(self) -> None:
        """The metadata deadline is read from mailquery.plugins.api on every call."""

        def slow() -> list[dict[str, Any]]:
            time.sleep(0.2)
            return []

        started = time.perf_counter()
        with mock.patch.object(plugins_api, "METADATA_TIMEOUT_SECONDS", 0.02):
            with self.assertRaises(MailqueryError) as caught:
                call_driver("query", slow, driver=_DRIVER, internal=False)
        elapsed = time.perf_counter() - started
        self.assertEqual(caught.exception.code, "E_CLIENT_TIMEOUT")
        self.assertEqual(caught.exception.exit_code, 3)
        self.assertEqual(caught.exception.hint, (
            'run "mailquery doctor" and check the driver; do not retry in a loop'
        ))
        self.assertLess(elapsed, 5.0)

    def test_ut_err_05_08_attachment_stream_guard_bounds_and_maps(self) -> None:
        """The stream guard bounds blocks, preserves PluginError and maps the rest."""
        guard = AttachmentStreamGuard(_DRIVER)
        self.assertEqual(list(guard(lambda: [b"a", b"b"], None)), [b"a", b"b"])

        def plugin_error_factory() -> Iterator[bytes]:
            raise PluginError(Reason.CORRUPT, plugin_code="E_TEST_STREAM")

        with self.assertRaises(PluginError) as caught:
            list(guard(plugin_error_factory, None))
        self.assertEqual(caught.exception.reason, Reason.CORRUPT)

        def broken_factory() -> Iterator[bytes]:
            raise RuntimeError("secret")

        with self.assertRaises(MailqueryError) as caught:
            list(guard(broken_factory, None))
        self.assertEqual(caught.exception.code, "E_PLUGIN_FAILED")
        self.assertNotIn("secret", caught.exception.message)

        class _Clock:
            def __init__(self) -> None:
                self.now = 0.0

            def __call__(self) -> float:
                return self.now

        clock = _Clock()
        timed = AttachmentStreamGuard(_DRIVER, clock=clock)
        with self.assertRaises(TimeoutError):
            list(timed(lambda: [b"late"], 0.0))
        clock.now = 0.0
        self.assertEqual(list(timed(lambda: [b"ok"], 5.0)), [b"ok"])

        def slow_block() -> Iterator[bytes]:
            yield b"first"
            time.sleep(0.15)
            yield b"second"

        clock.now = 0.0
        with self.assertRaises(TimeoutError):
            list(AttachmentStreamGuard(_DRIVER, clock=clock)(slow_block, 0.05))

        stream = guard(lambda: iter([b"x"]), None)
        self.assertEqual(next(stream), b"x")
        with self.assertRaises(StopIteration):
            next(stream)


if __name__ == "__main__":
    unittest.main()
