"""Direct tests for attachment recovery from external plugins (UT-RMT-06).

UT-RMT-06 covers an external plugin using the public plugin services in the
``attachment`` path: the same records as a native driver with ``PluginContext``
and ``Capabilities.execution`` (RF-114, RF-118, AC-181), the direct failure of
``attachment`` with ``plugin_code`` in ``errors[]`` (RF-114, RF-115, RF-116,
AC-183) and the rejection of an unprefixed uid with ``E_USAGE`` (RF-115).
"""

from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any

from mailquery import search_plugins
from mailquery.attachments.engine import AttachmentsEngine
from mailquery.backends.registry import BackendRegistry
from mailquery.config import AttachmentsConfig, load_config
from mailquery.config_schema import Config
from mailquery.errors import (
    MailqueryError,
    build_error_payload,
    exit_code_for,
    format_error_line,
)
from mailquery.plugins import PLUGIN_API, PluginContext, PluginError, Reason
from mailquery.uid import parse_uid

ATTACHMENTS: tuple[tuple[str, bytes], ...] = (
    ("report.pdf", b"%PDF-1.4\nfake report body\n"),
    ("notes.txt", b"plain notes\n"),
)


def attachment_rows(
    attachments: tuple[tuple[str, bytes], ...] = ATTACHMENTS,
) -> list[dict[str, Any]]:
    """Metadata rows of the local native and external attachment doubles."""
    return [
        {
            "index": index,
            "name": name,
            "size_bytes": len(data),
            "native_order_key": str(index),
        }
        for index, (name, data) in enumerate(attachments, start=1)
    ]


def comparable(record: dict[str, Any]) -> dict[str, Any]:
    """Record fields that do not depend on the driver prefix in the cache path."""
    return {key: value for key, value in record.items() if key != "path"}


def published_files(home: Path) -> list[Path]:
    """Regular files under the attachment cache of ``home``."""
    root = home / "attachments"
    if not root.exists():
        return []
    return [path for path in root.rglob("*") if path.is_file()]


class NativeAttachmentBackend:
    """Local native driver double exposing the attachment surface only."""

    def __init__(
        self, attachments: tuple[tuple[str, bytes], ...] = ATTACHMENTS
    ) -> None:
        self.driver = "native"
        self.attachments_data = attachments
        self.parse_calls: list[str] = []
        self.metadata_calls: list[object] = []
        self.stream_calls: list[tuple[object, int]] = []

    def parse_native_id(self, native_id: str) -> str:
        self.parse_calls.append(native_id)
        return native_id

    def attachments(self, uid: object) -> list[dict[str, Any]]:
        self.metadata_calls.append(uid)
        return attachment_rows(self.attachments_data)

    def attachment_stream(self, uid: object, index: int) -> list[bytes]:
        self.stream_calls.append((uid, index))
        return [self.attachments_data[index - 1][1]]


class PluginAttachmentBackend:
    """External plugin double using the public plugin API and context services."""

    plugin_api = PLUGIN_API

    def __init__(self, context: PluginContext, config: dict[str, Any]) -> None:
        self.context = context
        self.driver = str(config["driver"])
        self.capabilities = dict(config["capabilities"])
        self.attachments_data = config["attachments"]
        self.fail_stream = config["fail_stream"]
        self.closed = False
        self.parse_calls: list[str] = []
        self.metadata_calls: list[object] = []
        self.stream_calls: list[tuple[object, int]] = []
        self.parse_threads: list[int] = []
        self.metadata_threads: list[int] = []
        self.stream_threads: list[int] = []
        for code, detail in config["emit"]:
            self.context.emit_warning(code, detail)
        self.context.log_event("attachment_plugin_ready", driver=self.driver)

    def parse_native_id(self, native_id: str) -> str:
        self.parse_threads.append(threading.get_ident())
        self.parse_calls.append(native_id)
        return f"plugin-{native_id}"

    def attachments(self, uid: object) -> list[dict[str, Any]]:
        self.metadata_threads.append(threading.get_ident())
        self.metadata_calls.append(uid)
        return attachment_rows(self.attachments_data)

    def attachment_stream(self, uid: object, index: int) -> list[bytes]:
        self.stream_threads.append(threading.get_ident())
        self.stream_calls.append((uid, index))
        if self.fail_stream is not None:
            raise self.fail_stream
        return [self.attachments_data[index - 1][1]]

    def close(self) -> None:
        self.closed = True


class EntryPoint:
    """Minimal ``importlib.metadata`` entry-point look-alike."""

    group = "mailquery.backends"

    def __init__(
        self,
        name: str,
        plugin: Any = None,
        *,
        import_error: BaseException | None = None,
    ) -> None:
        self.name = name
        self.value = f"tests.external:{name}"
        self.version = "1.0"
        self.plugin = plugin
        self.import_error = import_error
        self.load_calls = 0

    def load(self) -> Any:
        self.load_calls += 1
        if self.import_error is not None:
            raise self.import_error
        return self.plugin


def make_plugin(
    driver: str,
    *,
    execution: str = "direct",
    compat_error: PluginError | None = None,
    start_error: PluginError | None = None,
    fail_stream: MailqueryError | None = None,
    emit: tuple[tuple[str, str], ...] = (),
) -> tuple[EntryPoint, list[PluginAttachmentBackend], list[str]]:
    """Entry point, instances and compatibility calls of one external plugin."""
    capabilities: dict[str, Any] = {
        "network": False,
        "readonly": "structural",
        "body_local": True,
        "attachments": "local",
        "native_order": "text",
        "execution": execution,
    }
    config = {
        "driver": driver,
        "attachments": ATTACHMENTS,
        "capabilities": capabilities,
        "fail_stream": fail_stream,
        "emit": emit,
    }
    instances: list[PluginAttachmentBackend] = []
    checks: list[str] = []

    def check() -> None:
        checks.append(driver)
        if compat_error is not None:
            raise compat_error

    def factory(context: Any) -> PluginAttachmentBackend:
        if start_error is not None:
            raise start_error
        instance = PluginAttachmentBackend(context, config)
        instances.append(instance)
        return instance

    factory.driver = driver  # type: ignore[attr-defined]
    factory.plugin_api = PLUGIN_API  # type: ignore[attr-defined]
    factory.capabilities = capabilities  # type: ignore[attr-defined]
    factory.native_order = capabilities["native_order"]  # type: ignore[attr-defined]
    factory.check_compatibility = staticmethod(check)  # type: ignore[attr-defined]
    return EntryPoint(driver, factory), instances, checks


class AttachmentPluginCase(unittest.TestCase):
    """Temporary home, config and plugin registry shared by the tests."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-attachment-plugin-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name)
        self.entries: list[EntryPoint] = []
        self.instances: dict[str, list[PluginAttachmentBackend]] = {}
        self.check_calls: dict[str, list[str]] = {}

    def install(self, driver: str, **options: Any) -> EntryPoint:
        entry, instances, checks = make_plugin(driver, **options)
        self.entries.append(entry)
        self.instances[driver] = instances
        self.check_calls[driver] = checks
        return entry

    def registry(self) -> BackendRegistry:
        return BackendRegistry(entry_points=list(self.entries))

    def config(
        self, *scope_keys: str, registry: BackendRegistry | None = None
    ) -> Config:
        blocks = [f'[scope."{key}"]' for key in scope_keys]
        (self.home / "config.toml").write_text(
            "\n".join(blocks) + "\n", encoding="utf-8"
        )
        active = self.registry() if registry is None else registry
        return load_config(self.home, registry=active)

    def open_session(
        self,
        config: Config,
        registry: BackendRegistry,
        *drivers: str,
    ) -> search_plugins.DriverSession:
        return search_plugins.open_for_uids(
            config, registry, drivers, command="attachment", home=self.home
        )


class AttachmentPluginTests(AttachmentPluginCase):
    """UT-RMT-06: external plugin attachment recovery and direct failures."""

    def test_ut_rmt_06_01_external_plugin_attachment_parity(self) -> None:
        """UT-RMT-06.01 P: external plugin and native driver produce the same records."""
        entry = self.install(
            "ext", execution="direct", emit=(("W_TEST_ATTACHMENT", "note"),)
        )
        registry = self.registry()
        config = self.config("ext:ext account", registry=registry)
        session = self.open_session(config, registry, "ext")
        plugin = self.instances["ext"][0]
        self.assertIsInstance(plugin.context, PluginContext)
        context = plugin.context
        self.assertEqual((context.driver, context.home), ("ext", self.home))
        self.assertEqual(context.tmp_dir, self.home / "tmp" / "plugin-ext")
        self.assertEqual(context.short_id("raw-id"), context.short_id("raw-id"))
        self.assertNotEqual(context.short_id("raw-id"), context.short_id("other"))
        for service in (context.native_ids, context.emit_warning, context.log_event):
            self.assertIsNotNone(service)
        self.assertTrue(callable(context.abort_on_timeout))
        self.assertEqual(session.warnings, ["W_TEST_ATTACHMENT: note"])
        main = threading.get_ident()
        external_records = AttachmentsEngine(
            self.home, AttachmentsConfig(), session.backends["ext"]
        ).recover("ext:m1", None)
        native = NativeAttachmentBackend()
        native_records = AttachmentsEngine(
            self.home, AttachmentsConfig(), native
        ).recover("native:m1", None)
        self.assertEqual(len(external_records), len(native_records))
        for external, expected in zip(external_records, native_records):
            self.assertEqual(comparable(external), comparable(expected))
            self.assertEqual(
                Path(external["path"]).name, Path(expected["path"]).name
            )
            self.assertTrue(Path(external["path"]).is_file())
            self.assertEqual(
                Path(external["path"]).read_bytes(),
                Path(expected["path"]).read_bytes(),
            )
        self.assertEqual(plugin.parse_calls, ["m1"])
        self.assertEqual(plugin.metadata_calls, ["plugin-m1"])
        self.assertTrue(plugin.stream_calls)
        self.assertTrue(all(uid == "plugin-m1" for uid, _ in plugin.stream_calls))
        self.assertEqual(sorted({index for _, index in plugin.stream_calls}), [1, 2])
        self.assertTrue(plugin.parse_threads)
        self.assertTrue(all(ident == main for ident in plugin.parse_threads))
        self.assertTrue(all(ident == main for ident in plugin.metadata_threads))
        self.assertTrue(all(ident == main for ident in plugin.stream_threads))
        self.assertEqual(self.check_calls["ext"], ["ext"])
        self.assertEqual(entry.load_calls, 1)
        session.close()
        self.assertTrue(plugin.closed)

    def test_ut_rmt_06_02_worker_thread_execution_and_cached_parity(self) -> None:
        """UT-RMT-06.02 P: worker_thread execution is honored and cache hits match native."""
        self.install("ext", execution="worker_thread")
        registry = self.registry()
        config = self.config("ext:ext account", registry=registry)
        session = self.open_session(config, registry, "ext")
        plugin = self.instances["ext"][0]
        main = threading.get_ident()
        engine = AttachmentsEngine(
            self.home, AttachmentsConfig(), session.backends["ext"]
        )
        first = engine.recover("ext:m1", [1])
        self.assertTrue(plugin.parse_threads)
        self.assertTrue(all(ident != main for ident in plugin.parse_threads))
        self.assertTrue(all(ident != main for ident in plugin.metadata_threads))
        streams_after_first = list(plugin.stream_calls)
        second = engine.recover("ext:m1", [1])
        native = NativeAttachmentBackend()
        native_engine = AttachmentsEngine(self.home, AttachmentsConfig(), native)
        native_first = native_engine.recover("native:m1", [1])
        native_second = native_engine.recover("native:m1", [1])
        self.assertEqual(comparable(first[0]), comparable(native_first[0]))
        self.assertEqual(comparable(second[0]), comparable(native_second[0]))
        self.assertFalse(first[0]["cached"])
        self.assertTrue(second[0]["cached"])
        self.assertTrue(native_second[0]["cached"])
        self.assertEqual(plugin.stream_calls, streams_after_first)
        self.assertEqual(
            Path(second[0]["path"]).read_bytes(),
            Path(native_second[0]["path"]).read_bytes(),
        )
        session.close()
        self.assertTrue(plugin.closed)

    def test_ut_rmt_06_03_unprefixed_uid_is_usage_error(self) -> None:
        """UT-RMT-06.03 N: a uid without the driver prefix fails with E_USAGE."""
        native = NativeAttachmentBackend()
        engine = AttachmentsEngine(self.home, AttachmentsConfig(), native)
        with self.assertRaises(MailqueryError) as caught:
            engine.recover("m1", [1])
        error = caught.exception
        self.assertEqual(error.code, "E_USAGE")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("<driver>:<native_id>", error.hint)
        self.assertEqual(native.parse_calls, [])
        self.assertEqual(native.metadata_calls, [])
        self.assertEqual(native.stream_calls, [])
        self.assertFalse((self.home / "attachments").exists())
        self.assertFalse((self.home / "tmp").exists())
        with self.assertRaises(MailqueryError) as direct:
            parse_uid("m1")
        self.assertEqual(direct.exception.code, "E_USAGE")

    def test_ut_rmt_06_04_incompatible_plugin_fails_attachment_directly(self) -> None:
        """UT-RMT-06.04 N: an incompatible driver makes attachment fail with its plugin_code."""
        bad = self.install(
            "bad",
            compat_error=PluginError(
                Reason.OS_INCOMPATIBLE,
                hint="requires a supported platform",
                detail="needs a newer OS",
                log_message="platform unsupported",
                plugin_code="E_TEST_OS",
            ),
        )
        healthy = self.install("healthy")
        registry = self.registry()
        config = self.config(
            "bad:bad account",
            "healthy:healthy account",
            registry=registry,
        )
        with self.assertRaises(search_plugins.PluginUnavailableError) as caught:
            self.open_session(config, registry, "bad")
        error = caught.exception
        self.assertEqual(error.command, "attachment")
        self.assertEqual(error.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertNotEqual(error.exit_code, 0)
        self.assertEqual(error.plugin_code, "E_TEST_OS")
        payload = error.to_payload("attachment")
        self.assertEqual(set(payload), {"ok", "command", "code", "errors", "hint"})
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["command"], "attachment")
        self.assertEqual(payload["code"], "E_PLUGIN_INCOMPATIBLE")
        self.assertNotEqual(exit_code_for(payload["code"]), 0)
        self.assertEqual(len(payload["errors"]), 1)
        self.assertTrue(
            payload["errors"][0].startswith("bad [E_PLUGIN_INCOMPATIBLE|E_TEST_OS]:")
        )
        self.assertTrue(payload["hint"])
        self.assertEqual(self.instances["bad"], [])
        self.assertEqual(self.check_calls["bad"], ["bad"])
        self.assertEqual(bad.load_calls, 1)
        self.assertEqual(healthy.load_calls, 0)
        self.assertEqual(self.instances["healthy"], [])

    def test_ut_rmt_06_05_unavailable_plugin_lists_every_failed_driver(self) -> None:
        """UT-RMT-06.05 N: attachment lists every failed driver and their plugin_code."""
        self.install(
            "down",
            start_error=PluginError(
                Reason.CLIENT_NOT_RUNNING,
                hint="open the mail client and retry",
                detail="client not running",
                log_message="client not running",
                plugin_code="E_TEST_NOT_RUNNING",
            ),
        )
        self.install(
            "bad",
            compat_error=PluginError(
                Reason.OS_INCOMPATIBLE,
                hint="requires a supported platform",
                detail="needs a newer OS",
                log_message="platform unsupported",
                plugin_code="E_TEST_OS",
            ),
        )
        registry = self.registry()
        config = self.config(
            "down:down account",
            "bad:bad account",
            registry=registry,
        )
        with self.assertRaises(search_plugins.PluginUnavailableError) as caught:
            self.open_session(config, registry, "down", "bad")
        error = caught.exception
        self.assertEqual(error.command, "attachment")
        self.assertEqual(error.code, "E_CLIENT_NOT_RUNNING")
        self.assertEqual(error.exit_code, 6)
        self.assertEqual(error.plugin_code, "E_TEST_NOT_RUNNING")
        self.assertEqual(len(error.errors), 2)
        self.assertTrue(
            error.errors[0].startswith("down [E_CLIENT_NOT_RUNNING|E_TEST_NOT_RUNNING]:")
        )
        self.assertTrue(
            error.errors[1].startswith("bad [E_PLUGIN_INCOMPATIBLE|E_TEST_OS]:")
        )
        payload = error.to_payload("attachment")
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["command"], "attachment")
        self.assertEqual(payload["code"], "E_CLIENT_NOT_RUNNING")
        self.assertNotEqual(exit_code_for(payload["code"]), 0)
        self.assertEqual(payload["errors"], error.errors)
        self.assertEqual(self.instances["down"], [])
        self.assertEqual(self.instances["bad"], [])
        self.assertEqual(self.check_calls["down"], ["down"])
        self.assertEqual(self.check_calls["bad"], ["bad"])

    def test_ut_rmt_06_06_engine_propagates_plugin_code_and_error_payload(self) -> None:
        """UT-RMT-06.06 N: the engine passes a mapped driver error with its plugin_code intact."""
        stream_error = MailqueryError(
            "E_ATTACHMENT_UNAVAILABLE",
            "attachment 1 ('report.pdf') of message ext:m1 could not be retrieved "
            "from its origin",
            "check the network connection and the plugin configuration, then retry",
            "attachment is unavailable",
        )
        stream_error.plugin_code = "E_TEST_STREAM"
        self.install("ext", execution="direct", fail_stream=stream_error)
        registry = self.registry()
        config = self.config("ext:ext account", registry=registry)
        session = self.open_session(config, registry, "ext")
        engine = AttachmentsEngine(
            self.home, AttachmentsConfig(), session.backends["ext"]
        )
        with self.assertRaises(MailqueryError) as caught:
            engine.recover("ext:m1", [1])
        error = caught.exception
        self.assertIs(error, stream_error)
        self.assertEqual(error.code, "E_ATTACHMENT_UNAVAILABLE")
        self.assertEqual(error.exit_code, 3)
        self.assertEqual(error.plugin_code, "E_TEST_STREAM")
        core_payload = error.to_payload("attachment")
        self.assertFalse(core_payload["ok"])
        self.assertEqual(core_payload["command"], "attachment")
        self.assertEqual(core_payload["code"], "E_ATTACHMENT_UNAVAILABLE")
        self.assertNotEqual(exit_code_for(core_payload["code"]), 0)
        line = format_error_line("ext", error.code, error.message, error.plugin_code)
        payload = build_error_payload("attachment", error.code, [line], error.hint)
        self.assertEqual(set(payload), {"ok", "command", "code", "errors", "hint"})
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["errors"], [line])
        self.assertTrue(
            line.startswith("ext [E_ATTACHMENT_UNAVAILABLE|E_TEST_STREAM]:")
        )
        self.assertEqual(published_files(self.home), [])
        session.close()
        self.assertTrue(self.instances["ext"][0].closed)


if __name__ == "__main__":  # pragma: no cover - unittest entry point
    unittest.main()
