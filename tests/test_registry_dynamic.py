"""Dynamic entry-point registry, migrated attachment paths and CLI styling (UT-PL-08)."""

from __future__ import annotations

import ast
import io
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import mailquery
from mailquery import _platform
from mailquery import cli_style as cli_style_module
from mailquery.attachments import paths as paths_module
from mailquery.attachments.sanitize import MAX_SANITIZED_BYTES
from mailquery.backends import registry as registry_module
from mailquery.backends.registry import (
    BackendRegistry,
    RawDriver,
    installed_entry_points,
    package_version,
)
from mailquery.cli_style import TerminalStyle, supports_color
from mailquery.errors import MailqueryError
from mailquery.plugins import PLUGIN_API, PluginContext, PluginError, Reason
from mailquery.uid import stable_identifier
from tests.fakes.plugin import (
    CAPABILITIES,
    DRIVER,
    VERSION,
    FakeEntryPoint,
    FakePluginBackend,
    plugin_class,
)

HOME = Path(tempfile.gettempdir()) / "mailquery-m04-home"
CONTEXT = PluginContext(home=HOME, tmp_dir=HOME / "tmp")


def _noop_check(cls: Any) -> None:
    return None


def _compatible_plugin(**attributes: Any) -> type[FakePluginBackend]:
    """Plugin class with a no-op compatibility hook and overridable metadata."""
    attributes.setdefault("check_compatibility", classmethod(_noop_check))
    return plugin_class(**attributes)


def _entry(name: str = DRIVER, plugin: Any = None, **kwargs: Any) -> FakeEntryPoint:
    """Entry point target with valid metadata for ``name`` unless told otherwise."""
    target = _compatible_plugin(driver=name) if plugin is None else plugin
    return FakeEntryPoint(name, plugin=target, **kwargs)


def _recording_plugin(
    events: list[str],
    *,
    check_error: BaseException | None = None,
    init_error: BaseException | None = None,
) -> type[FakePluginBackend]:
    """Plugin class recording whether the hook ran before the constructor."""

    class RecordingPlugin(FakePluginBackend):
        @classmethod
        def check_compatibility(cls) -> None:
            events.append("check")
            if check_error is not None:
                raise check_error

        def __init__(
            self, context: PluginContext | None = None, **kwargs: Any
        ) -> None:
            events.append("init")
            if init_error is not None:
                raise init_error
            super().__init__(context)

    return RecordingPlugin


class RegistryDiscoveryTests(unittest.TestCase):
    """UT-PL-08: entry-point discovery and metadata listing without imports."""

    def test_ut_pl_08_discovery_queries_backend_entry_point_group(self) -> None:
        calls: list[str] = []
        entries = [FakeEntryPoint(DRIVER, plugin=FakePluginBackend)]

        def entry_points(*, group: str) -> list[FakeEntryPoint]:
            calls.append(group)
            return entries

        with mock.patch("importlib.metadata.entry_points", side_effect=entry_points):
            registry = BackendRegistry()
            self.assertEqual(registry.installed(), [DRIVER])
        self.assertEqual(calls, ["mailquery.backends"])

    def test_ut_pl_08_discovery_has_no_static_builtin_fallback(self) -> None:
        registry = BackendRegistry(entry_points=[])
        self.assertEqual(registry.installed(), [])
        self.assertEqual(registry.versions(), [])
        self.assertFalse(registry.is_installed("apple_mail"))
        with self.assertRaises(MailqueryError) as raised:
            registry.info("apple_mail")
        error = raised.exception
        self.assertEqual(error.code, "E_DRIVER_UNKNOWN")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("installed drivers: none", error.hint)
        self.assertIsNone(getattr(error, "plugin_code", "missing"))

    def test_ut_pl_08_listing_is_alphabetical_without_imports_or_os_filter(self) -> None:
        points = [
            FakeEntryPoint("zebra", plugin=FakePluginBackend),
            FakeEntryPoint("outlook", plugin=FakePluginBackend),
            FakeEntryPoint("apple_mail", plugin=FakePluginBackend),
            FakeEntryPoint("graph", plugin=FakePluginBackend),
        ]
        registry = BackendRegistry(entry_points=points)
        expected_names = ["apple_mail", "graph", "outlook", "zebra"]
        expected_versions = [(name, VERSION) for name in expected_names]
        self.assertEqual(registry.installed(), expected_names)
        self.assertEqual(registry.versions(), expected_versions)
        self.assertEqual([point.load_calls for point in points], [0, 0, 0, 0])

    def test_ut_pl_08_versions_do_not_depend_on_operating_system(self) -> None:
        points = [
            FakeEntryPoint("apple_mail", plugin=FakePluginBackend),
            FakeEntryPoint("outlook", plugin=FakePluginBackend),
        ]
        registry = BackendRegistry(entry_points=points)
        for windows in (False, True):
            with self.subTest(windows=windows):
                with mock.patch("mailquery._platform.is_windows", return_value=windows):
                    names = [name for name, _ in registry.versions()]
                self.assertEqual(names, ["apple_mail", "outlook"])

    def test_ut_pl_08_entry_point_seam_handles_metadata_errors(self) -> None:
        points = (FakeEntryPoint("alpha", plugin=FakePluginBackend),)
        with mock.patch("importlib.metadata.entry_points", return_value=points):
            self.assertEqual(installed_entry_points(), points)
        with mock.patch(
            "importlib.metadata.entry_points", side_effect=RuntimeError("broken")
        ):
            self.assertEqual(installed_entry_points(), ())

    def test_ut_pl_08_package_version_uses_metadata_or_dunder_version(self) -> None:
        with mock.patch("importlib.metadata.version", return_value="3.1.4"):
            self.assertEqual(package_version(), "3.1.4")
        with mock.patch(
            "importlib.metadata.version", side_effect=RuntimeError("no metadata")
        ):
            self.assertEqual(package_version(), mailquery.__version__)

    def test_ut_pl_08_entry_point_versions_use_metadata_with_fallback(self) -> None:
        class Dist:
            version = "2.5.0"

        class RaisingDist:
            @property
            def version(self) -> str:
                raise RuntimeError("broken distribution")

        class EmptyDist:
            version: str | None = None

        class MetadataEntryPoint:
            value = "tests.fakes.plugin:FakePluginBackend"

            def __init__(self, name: str, dist: Any) -> None:
                self.name = name
                self.dist = dist

        class BareEntryPoint:
            value = "tests.fakes.plugin:FakePluginBackend"

            def __init__(self, name: str) -> None:
                self.name = name

        points = [
            FakeEntryPoint("direct", plugin=FakePluginBackend, version="1.2.3"),
            MetadataEntryPoint("dist_plugin", Dist()),
            MetadataEntryPoint("fallback_plugin", RaisingDist()),
            MetadataEntryPoint("empty_dist_plugin", EmptyDist()),
            BareEntryPoint("bare_plugin"),
        ]
        with mock.patch.object(registry_module, "package_version", return_value="9.9.9"):
            registry = BackendRegistry(entry_points=points)
            versions = dict(registry.versions())
        self.assertEqual(versions["direct"], "1.2.3")
        self.assertEqual(versions["dist_plugin"], "2.5.0")
        self.assertEqual(versions["fallback_plugin"], "9.9.9")
        self.assertEqual(versions["empty_dist_plugin"], "9.9.9")
        self.assertEqual(versions["bare_plugin"], "9.9.9")

    def test_ut_pl_08_versions_deduplicate_repeated_driver_names(self) -> None:
        points = [
            FakeEntryPoint("graph", plugin=FakePluginBackend, version="0.1.0"),
            FakeEntryPoint("graph", plugin=FakePluginBackend, version="0.2.0"),
        ]
        registry = BackendRegistry(entry_points=points)
        self.assertEqual(registry.installed(), ["graph"])
        self.assertEqual(registry.versions(), [("graph", "0.1.0")])
        self.assertEqual(len(registry.entries()), 2)

    def test_ut_pl_08_entries_are_cached_raw_drivers(self) -> None:
        point = FakeEntryPoint(DRIVER, plugin=FakePluginBackend)
        registry = BackendRegistry(entry_points=[point])
        first = registry.entries()
        second = registry.entries()
        self.assertEqual(first, second)
        self.assertIsInstance(first[0], RawDriver)
        self.assertEqual(first[0].name, DRIVER)
        self.assertEqual(first[0].version, VERSION)
        self.assertIs(first[0].entry_point, point)
        self.assertEqual(point.load_calls, 0)

    def test_ut_pl_08_declared_returns_metadata_in_requested_order(self) -> None:
        registry = BackendRegistry(
            entry_points=[
                _entry("alpha"),
                _entry("beta"),
            ]
        )
        metadata = registry.declared(["beta", "alpha"])
        self.assertEqual([item["driver"] for item in metadata], ["beta", "alpha"])
        self.assertEqual(metadata[0]["plugin_api"], PLUGIN_API)
        self.assertEqual(metadata[1]["capabilities"], CAPABILITIES)

    def test_ut_pl_08_loading_is_lazy_per_driver(self) -> None:
        plugin = _compatible_plugin()
        first = FakeEntryPoint(DRIVER, plugin=plugin)
        second = _entry("other")
        registry = BackendRegistry(entry_points=[first, second])
        metadata = registry.info(DRIVER)
        self.assertEqual(metadata["driver"], DRIVER)
        self.assertEqual(first.load_calls, 1)
        self.assertEqual(second.load_calls, 0)
        registry.info(DRIVER)
        self.assertEqual(first.load_calls, 1)
        self.assertIs(registry.load(DRIVER), plugin)


class RegistryValidationTests(unittest.TestCase):
    """UT-PL-08: driver, plugin_api and capability validation including execution."""

    def test_ut_pl_08_unknown_driver_lists_installed_names(self) -> None:
        registry = BackendRegistry(entry_points=[_entry()])
        with self.assertRaises(MailqueryError) as raised:
            registry.info("missing")
        error = raised.exception
        self.assertEqual(error.code, "E_DRIVER_UNKNOWN")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("installed drivers: graph", error.hint)
        self.assertIsNone(getattr(error, "plugin_code", "missing"))

    def test_ut_pl_08_invalid_driver_name_rejected(self) -> None:
        point = FakeEntryPoint("Apple_Mail", plugin=FakePluginBackend)
        registry = BackendRegistry(entry_points=[point])
        with self.assertRaises(MailqueryError) as raised:
            registry.info("Apple_Mail")
        self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertIn("invalid driver name", raised.exception.message)

    def test_ut_pl_08_duplicate_driver_entry_points_rejected(self) -> None:
        registry = BackendRegistry(entry_points=[_entry(), _entry()])
        with self.assertRaises(MailqueryError) as raised:
            registry.info(DRIVER)
        self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertIn("duplicate driver", raised.exception.message)

    def test_ut_pl_08_declared_driver_must_match_entry_point(self) -> None:
        registry = BackendRegistry(
            entry_points=[FakeEntryPoint(DRIVER, plugin=_compatible_plugin(driver="other"))]
        )
        with self.assertRaises(MailqueryError) as raised:
            registry.info(DRIVER)
        self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertIn("declares driver='other'", raised.exception.message)

    def test_ut_pl_08_plugin_api_must_be_integer_one(self) -> None:
        cases = [("missing", None), ("boolean", True), ("wrong", 2)]
        for label, value in cases:
            with self.subTest(case=label):
                plugin = _compatible_plugin(plugin_api=value)
                registry = BackendRegistry(
                    entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)]
                )
                with self.assertRaises(MailqueryError) as raised:
                    registry.info(DRIVER)
                self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
                self.assertIn("plugin_api", raised.exception.message)

    def test_ut_pl_08_capability_map_shape_validated(self) -> None:
        missing_key = {key: value for key, value in CAPABILITIES.items() if key != "network"}
        cases = [
            ("not-mapping", None, "declares no capability map"),
            ("missing-key", missing_key, "missing capability 'network'"),
            ("unknown-key", {**CAPABILITIES, "colour": True}, "unknown capability 'colour'"),
        ]
        for label, capabilities, expected in cases:
            with self.subTest(case=label):
                plugin = _compatible_plugin(capabilities=capabilities)
                registry = BackendRegistry(
                    entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)]
                )
                with self.assertRaises(MailqueryError) as raised:
                    registry.info(DRIVER)
                self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
                self.assertIn(expected, raised.exception.message)

    def test_ut_pl_08_capability_values_validated(self) -> None:
        cases = [
            ("network", {**CAPABILITIES, "network": "yes"}, "network"),
            ("body-local", {**CAPABILITIES, "body_local": "no"}, "body_local"),
            ("readonly", {**CAPABILITIES, "readonly": "yes"}, "readonly"),
            ("attachments", {**CAPABILITIES, "attachments": "zip"}, "attachments"),
            ("native-order", {**CAPABILITIES, "native_order": "alpha"}, "native_order"),
            ("execution", {**CAPABILITIES, "execution": "inline"}, "execution"),
        ]
        for label, capabilities, expected in cases:
            with self.subTest(case=label):
                plugin = _compatible_plugin(capabilities=capabilities)
                registry = BackendRegistry(
                    entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)]
                )
                with self.assertRaises(MailqueryError) as raised:
                    registry.info(DRIVER)
                self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
                self.assertIn(expected, raised.exception.message)

    def test_ut_pl_08_capability_combinations_validated(self) -> None:
        cases = [
            (
                "remote-without-network",
                {**CAPABILITIES, "network": False, "attachments": "remote"},
                "attachments='remote' without network=true",
            ),
            (
                "body-local-false-without-network",
                {
                    **CAPABILITIES,
                    "network": False,
                    "body_local": False,
                    "attachments": "local",
                },
                "body_local=false without network=true",
            ),
        ]
        for label, capabilities, expected in cases:
            with self.subTest(case=label):
                plugin = _compatible_plugin(capabilities=capabilities)
                registry = BackendRegistry(
                    entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)]
                )
                with self.assertRaises(MailqueryError) as raised:
                    registry.info(DRIVER)
                self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
                self.assertIn(expected, raised.exception.message)

    def test_ut_pl_08_execution_capability_is_validated_and_reported(self) -> None:
        for mode in ("worker_thread", "direct"):
            with self.subTest(mode=mode):
                capabilities = {**CAPABILITIES, "execution": mode}
                plugin = _compatible_plugin(capabilities=capabilities)
                registry = BackendRegistry(
                    entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)]
                )
                metadata = registry.info(DRIVER)
                self.assertEqual(metadata["capabilities"], capabilities)
                self.assertEqual(metadata["capabilities"]["execution"], mode)

    def test_ut_pl_08_absent_execution_capability_is_omitted(self) -> None:
        plugin = _compatible_plugin()
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        metadata = registry.info(DRIVER)
        self.assertEqual(metadata["capabilities"], CAPABILITIES)
        self.assertNotIn("execution", metadata["capabilities"])


class RegistryOpenTests(unittest.TestCase):
    """UT-PL-08: compatibility hook before instantiation and structured errors."""

    def test_ut_pl_08_open_calls_check_compatibility_before_constructor(self) -> None:
        events: list[str] = []
        plugin = _recording_plugin(events)
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        instance = registry.open(DRIVER, context=CONTEXT)
        self.assertIsInstance(instance, plugin)
        self.assertEqual(events, ["check", "init"])

    def test_ut_pl_08_open_passes_context_to_plugin(self) -> None:
        plugin = _compatible_plugin()
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        self.assertIs(registry.open(DRIVER, context=CONTEXT).context, CONTEXT)
        self.assertIsNone(registry.open(DRIVER).context)

    def test_ut_pl_08_open_maps_os_incompatible_with_plugin_code(self) -> None:
        events: list[str] = []
        check_error = PluginError(
            Reason.OS_INCOMPATIBLE,
            hint="use a plugin compatible with this system",
            plugin_code="E_TEST_OS",
        )
        plugin = _recording_plugin(events, check_error=check_error)
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        error = raised.exception
        self.assertEqual(error.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertEqual(error.exit_code, 3)
        self.assertEqual(getattr(error, "plugin_code", None), "E_TEST_OS")
        self.assertEqual(error.message, "driver 'graph' is not compatible with this system")
        self.assertEqual(error.hint, "use a plugin compatible with this system")
        self.assertEqual(events, ["check"])

    def test_ut_pl_08_open_os_incompatible_uses_default_hint_and_detail(self) -> None:
        check_error = PluginError(
            Reason.OS_INCOMPATIBLE, detail="needs macOS", plugin_code="E_TEST_OS"
        )
        plugin = _recording_plugin([], check_error=check_error)
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        error = raised.exception
        self.assertEqual(error.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertEqual(error.hint, "use a driver compatible with this system")
        self.assertIn("driver 'graph' is not compatible with this system: needs macOS", error.message)
        self.assertEqual(getattr(error, "plugin_code", None), "E_TEST_OS")

    def test_ut_pl_08_open_maps_other_plugin_reasons_and_codes(self) -> None:
        check_error = PluginError(
            Reason.DEPENDENCY_MISSING,
            hint="install pywin32",
            plugin_code="E_TEST_DEP",
        )
        plugin = _recording_plugin([], check_error=check_error)
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        error = raised.exception
        self.assertEqual(error.code, "E_DEPENDENCY_MISSING")
        self.assertEqual(error.exit_code, 3)
        self.assertEqual(getattr(error, "plugin_code", None), "E_TEST_DEP")
        self.assertEqual(error.hint, "install pywin32")

    def test_ut_pl_08_open_wraps_unexpected_compatibility_failure(self) -> None:
        plugin = _recording_plugin([], check_error=RuntimeError("boom"))
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertIn("failed compatibility check: RuntimeError", raised.exception.message)

    def test_ut_pl_08_open_requires_compatibility_hook(self) -> None:
        plugin = plugin_class()
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertIn("does not implement check_compatibility()", raised.exception.message)

    def test_ut_pl_08_open_passes_mailquery_error_from_hook_through(self) -> None:
        class HookRaisesCoreError(FakePluginBackend):
            @classmethod
            def check_compatibility(cls) -> None:
                raise MailqueryError("E_PERMISSION", "denied")

        registry = BackendRegistry(
            entry_points=[FakeEntryPoint(DRIVER, plugin=HookRaisesCoreError)]
        )
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        self.assertEqual(raised.exception.code, "E_PERMISSION")

    def test_ut_pl_08_open_maps_plugin_error_from_constructor(self) -> None:
        events: list[str] = []
        init_error = PluginError(
            Reason.STORE_NOT_FOUND,
            hint="check the mail store",
            plugin_code="E_TEST_STORE",
        )
        plugin = _recording_plugin(events, init_error=init_error)
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER, context=CONTEXT)
        error = raised.exception
        self.assertEqual(error.code, "E_STORE_NOT_FOUND")
        self.assertEqual(error.exit_code, 3)
        self.assertEqual(getattr(error, "plugin_code", None), "E_TEST_STORE")
        self.assertIn("the mail store was not found", error.message)
        self.assertEqual(events, ["check", "init"])

    def test_ut_pl_08_open_wraps_constructor_failure(self) -> None:
        plugin = _recording_plugin([], init_error=ValueError("bad init"))
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=plugin)])
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        self.assertEqual(raised.exception.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertIn("failed to start: ValueError", raised.exception.message)

    def test_ut_pl_08_open_passes_mailquery_error_from_constructor_through(self) -> None:
        class ConstructorRaisesCoreError(FakePluginBackend):
            @classmethod
            def check_compatibility(cls) -> None:
                return None

            def __init__(self, context: PluginContext | None = None) -> None:
                raise MailqueryError("E_PERMISSION", "denied")

        registry = BackendRegistry(
            entry_points=[FakeEntryPoint(DRIVER, plugin=ConstructorRaisesCoreError)]
        )
        with self.assertRaises(MailqueryError) as raised:
            registry.open(DRIVER)
        self.assertEqual(raised.exception.code, "E_PERMISSION")

    def test_ut_pl_08_open_returns_existing_instance(self) -> None:
        instance = _compatible_plugin()()
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=instance)])
        self.assertIs(registry.open(DRIVER), instance)

    def test_ut_pl_08_open_supports_plugin_factory(self) -> None:
        contexts: list[PluginContext | None] = []

        def factory(context: PluginContext | None = None) -> FakePluginBackend:
            contexts.append(context)
            return FakePluginBackend(context)

        factory.driver = DRIVER  # type: ignore[attr-defined]
        factory.plugin_api = PLUGIN_API  # type: ignore[attr-defined]
        factory.capabilities = dict(CAPABILITIES)  # type: ignore[attr-defined]
        factory.check_compatibility = lambda: None  # type: ignore[attr-defined]
        registry = BackendRegistry(entry_points=[FakeEntryPoint(DRIVER, plugin=factory)])
        opened = registry.open(DRIVER, context=CONTEXT)
        self.assertEqual(contexts, [CONTEXT])
        self.assertIs(opened.context, CONTEXT)

    def test_ut_pl_08_open_builtin_names_are_regular_plugins(self) -> None:
        for name in ("apple_mail", "outlook"):
            with self.subTest(driver=name):
                plugin = _compatible_plugin(driver=name)
                registry = BackendRegistry(
                    entry_points=[FakeEntryPoint(name, plugin=plugin)]
                )
                metadata = registry.info(name)
                self.assertEqual(metadata["driver"], name)
                self.assertNotIn("internal", metadata)
                self.assertIsInstance(registry.open(name, context=CONTEXT), plugin)

    def test_ut_pl_08_open_drivers_preserves_order_and_context(self) -> None:
        registry = BackendRegistry(entry_points=[_entry("alpha"), _entry("beta")])
        opened = registry.open_drivers(["beta", "alpha"], context=CONTEXT)
        self.assertEqual(list(opened), ["beta", "alpha"])
        self.assertIs(opened["alpha"].context, CONTEXT)
        self.assertIs(opened["beta"].context, CONTEXT)

    def test_ut_pl_08_open_caches_entry_point_load(self) -> None:
        plugin = _compatible_plugin()
        point = FakeEntryPoint(DRIVER, plugin=plugin)
        registry = BackendRegistry(entry_points=[point])
        first = registry.open(DRIVER)
        second = registry.open(DRIVER)
        self.assertIsNot(first, second)
        self.assertEqual(point.load_calls, 1)

    def test_ut_pl_08_load_failures_map_to_structured_errors(self) -> None:
        cases = [
            (
                "import-error",
                ImportError("missing dependency"),
                "E_PLUGIN_INCOMPATIBLE",
                "cannot be imported",
                None,
            ),
            (
                "runtime-error",
                RuntimeError("broken import"),
                "E_PLUGIN_INCOMPATIBLE",
                "failed to import: RuntimeError",
                None,
            ),
            (
                "plugin-error",
                PluginError(
                    Reason.DEPENDENCY_MISSING,
                    plugin_code="E_TEST_IMPORT",
                ),
                "E_DEPENDENCY_MISSING",
                "a required dependency is missing",
                "E_TEST_IMPORT",
            ),
        ]
        for label, error, code, fragment, plugin_code in cases:
            with self.subTest(case=label):
                point = FakeEntryPoint(DRIVER, import_error=error)
                registry = BackendRegistry(entry_points=[point])
                with self.assertRaises(MailqueryError) as raised:
                    registry.info(DRIVER)
                self.assertEqual(raised.exception.code, code)
                self.assertEqual(raised.exception.exit_code, 3)
                self.assertIn(fragment, raised.exception.message)
                self.assertEqual(
                    getattr(raised.exception, "plugin_code", None), plugin_code
                )

    def test_ut_pl_08_load_passes_mailquery_error_through(self) -> None:
        error = MailqueryError("E_PERMISSION", "denied")
        point = FakeEntryPoint(DRIVER, import_error=error)
        registry = BackendRegistry(entry_points=[point])
        with self.assertRaises(MailqueryError) as raised:
            registry.info(DRIVER)
        self.assertEqual(raised.exception.code, "E_PERMISSION")


class RegistrySourceContractTests(unittest.TestCase):
    """UT-PL-08: registry and shim stay free of client, OS-filter and config imports."""

    def test_ut_pl_08_registry_source_has_no_internal_driver_or_platform_references(self) -> None:
        source = Path(registry_module.__file__).read_text(encoding="utf-8")
        forbidden = (
            "INTERNAL_TARGETS",
            "INTERNAL_CAPABILITIES",
            "_internal_available",
            "RESERVED_DRIVER_NAMES",
            "sys.platform",
            "platform.system",
            "import mailquery.backends",
            "from mailquery.backends",
            "get_backend",
            "backend_class",
        )
        for token in forbidden:
            with self.subTest(token=token):
                self.assertNotIn(token, source)

    def test_ut_pl_08_migrated_platform_modules_do_not_read_sys_platform(self) -> None:
        for module in (paths_module, cli_style_module, registry_module):
            with self.subTest(module=module.__name__):
                source = Path(module.__file__).read_text(encoding="utf-8")
                self.assertNotIn("sys.platform", source)
                self.assertNotIn("platform.system", source)

    def test_ut_pl_08_backends_shim_imports_only_typing_at_module_level(self) -> None:
        import mailquery.backends as backends_package

        tree = ast.parse(Path(backends_package.__file__).read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertEqual(imported, {"__future__", "typing"})

    def test_ut_pl_08_backends_shim_stubs_raise_runtime_error(self) -> None:
        import mailquery.backends as backends_package

        for name in ("backend_class", "get_backend"):
            with self.subTest(name=name):
                with self.assertRaises(RuntimeError) as raised:
                    getattr(backends_package, name)()
                self.assertIn("BackendRegistry", str(raised.exception))


class PathsPlatformTests(unittest.TestCase):
    """UT-PL-08: attachment cache paths delegate platform limits to ``_platform``."""

    def setUp(self) -> None:
        self.home = HOME

    def test_ut_pl_08_paths_platform_limits_delegate_to_platform_module(self) -> None:
        self.assertEqual(paths_module.path_limits(self.home, platform="win32"), (255, 240))
        self.assertEqual(paths_module.path_limits(self.home), _platform.path_limits(self.home))
        self.assertEqual(
            paths_module.path_limits(self.home, platform="linux"),
            _platform.path_limits(self.home, platform="linux"),
        )

    def test_ut_pl_08_paths_cache_root_and_message_dir_layout(self) -> None:
        self.assertEqual(paths_module.cache_root(self.home), self.home / "attachments")
        uid = f"{DRIVER}:msg-1"
        expected = self.home / "attachments" / DRIVER / "msg-1"
        self.assertEqual(paths_module.message_dir(self.home, uid, platform="linux"), expected)
        self.assertEqual(
            paths_module.attachment_path(
                self.home, uid, "01_report.pdf", platform="linux"
            ),
            expected / "01_report.pdf",
        )

    def test_ut_pl_08_paths_message_dir_falls_back_to_stable_identifier(self) -> None:
        long_uid = f"{DRIVER}:{'x' * 300}"
        expected = self.home / "attachments" / DRIVER / stable_identifier(long_uid)
        self.assertEqual(
            paths_module.message_dir(self.home, long_uid, platform="win32"), expected
        )
        deep_home = Path("/tmp") / ("d" * 200)
        short_uid = f"{DRIVER}:1"
        expected_deep = deep_home / "attachments" / DRIVER / stable_identifier(short_uid)
        self.assertEqual(
            paths_module.message_dir(deep_home, short_uid, platform="win32"),
            expected_deep,
        )

    def test_ut_pl_08_paths_attachment_path_validates_sanitized_name(self) -> None:
        uid = f"{DRIVER}:1"
        invalid = ["", "a/b", "a\\b", "a\x00b", "x" * (MAX_SANITIZED_BYTES + 1)]
        for name in invalid:
            with self.subTest(name=repr(name)):
                with self.assertRaises(ValueError):
                    paths_module.attachment_path(self.home, uid, name, platform="linux")
        with self.assertRaises(ValueError):
            paths_module.attachment_path(self.home, uid, None, platform="linux")  # type: ignore[arg-type]
        longest = "x" * MAX_SANITIZED_BYTES
        result = paths_module.attachment_path(self.home, uid, longest, platform="linux")
        self.assertEqual(result.name, longest)

    def test_ut_pl_08_paths_reject_invalid_uid_forms(self) -> None:
        cases = [("", ValueError), (":1", ValueError), (f"{DRIVER}:", ValueError)]
        for uid, expected in cases:
            with self.subTest(uid=uid):
                with self.assertRaises(expected):
                    paths_module.message_dir(self.home, uid, platform="win32")
        with self.assertRaises(ValueError):
            paths_module.message_dir(self.home, None, platform="win32")  # type: ignore[arg-type]
        with self.assertRaises(MailqueryError) as raised:
            paths_module.message_dir(self.home, "unprefixed", platform="win32")
        self.assertEqual(raised.exception.code, "E_USAGE")


class _TtyStream(io.StringIO):
    """StringIO reporting itself as an interactive UTF-8 terminal."""

    @property
    def encoding(self) -> str:
        return "utf-8"

    def isatty(self) -> bool:
        return True


class CliStylePlatformTests(unittest.TestCase):
    """UT-PL-08: CLI styling delegates ANSI support to ``mailquery._platform``."""

    def test_ut_pl_08_cli_style_color_uses_platform_ansi_support(self) -> None:
        stream = _TtyStream()
        with mock.patch.dict(os.environ, {"WT_SESSION": "1"}, clear=True):
            with mock.patch("mailquery._platform.is_windows", return_value=True):
                self.assertTrue(supports_color(stream))
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("mailquery._platform.is_windows", return_value=False):
                self.assertTrue(supports_color(stream))

    def test_ut_pl_08_cli_style_renders_all_styles_and_glyphs(self) -> None:
        plain = TerminalStyle(color=False, unicode=True)
        colored = TerminalStyle(color=True, unicode=True)
        self.assertEqual(plain.bold("Title"), "Title")
        self.assertEqual(plain.bold(""), "")
        self.assertEqual(colored.bold("Title"), "\x1b[1mTitle\x1b[0m")
        self.assertEqual(colored.dim("Title"), "\x1b[2mTitle\x1b[0m")
        self.assertEqual(colored.heading("Title"), "\x1b[1;36mTitle\x1b[0m")
        self.assertEqual(colored.command("Title"), "\x1b[36mTitle\x1b[0m")
        self.assertEqual(colored.success("Title"), "\x1b[32mTitle\x1b[0m")
        self.assertEqual(colored.warning("Title"), "\x1b[33mTitle\x1b[0m")
        self.assertEqual(colored.error("Title"), "\x1b[31mTitle\x1b[0m")
        self.assertEqual(plain.rule(width=3), "───")
        self.assertEqual(plain.rule(width=3, heavy=True), "═══")
        self.assertEqual(plain.step(1, 2, "Setup"), "\nStep 1/2 · Setup\n")
        self.assertEqual(plain.arrow, "→")
        self.assertEqual(plain.bullet, "•")
        self.assertEqual(plain.dot, "·")
        ascii_style = TerminalStyle(color=False, unicode=False)
        self.assertEqual(ascii_style.arrow, "->")
        self.assertEqual(ascii_style.bullet, "-")
        self.assertEqual(ascii_style.dot, "-")
        self.assertEqual(ascii_style.rule_char, "-")
        self.assertEqual(ascii_style.heavy_rule_char, "=")
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("mailquery._platform.is_windows", return_value=False):
                style = TerminalStyle.for_stream(_TtyStream())
        self.assertTrue(style.color)
        self.assertTrue(style.unicode)


if __name__ == "__main__":
    unittest.main()
