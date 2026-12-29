"""Tests for the Outlook backend plugin as a plugin (UT-PL-10).

Covers ``check_compatibility()`` on a non-Windows host and on Windows without
``pywin32``, the declared capabilities (``execution == "direct"``),
``W_STORE_EXCLUDED`` emitted through ``PluginContext.emit_warning``,
``AccountRow.excluded_reason``, the ``CLIENT_NOT_RUNNING`` /
``E_OUTLOOK_COM_UNAVAILABLE`` mapping and the COM watchdog abort through
``PluginContext.abort_on_timeout`` (RF-113, RF-116, RF-118, AC-180, AC-187).
Pure Python over the fake Outlook Object Model: runs on any OS without pywin32
or a mail client.
"""

from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from mailquery.plugins import PLUGIN_API, PluginContext, PluginError, Reason
from mailquery.warnings import group_warnings, warning_code
from mailquery_plugins.outlook import OutlookBackend
from mailquery_plugins.outlook import backend as backend_module
from mailquery_plugins.outlook import com_proxy
from tests.fakes import outlook as fk


class _OutlookPluginCase(unittest.TestCase):
    """Temporary home, plugin context and backend builder over the fake profile."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / ".mailquery"
        self.tmp_dir = self.home / "tmp"

    def context(self, **callbacks: Any) -> PluginContext:
        """A plugin context with paths inside the temporary home."""
        return PluginContext(home=self.home, tmp_dir=self.tmp_dir, **callbacks)

    def backend(
        self,
        fake: fk.FakeOutlook,
        context: PluginContext | None = None,
        **overrides: Any,
    ) -> OutlookBackend:
        """The production OutlookBackend over the fake, with injected seams."""
        context = context if context is not None else self.context()
        kwargs: dict[str, Any] = {
            "outlook_app": fake,
            "registry": fake.registry,
            "security_center": fake.security_center,
            "pywin32": True,
        }
        kwargs.update(overrides)
        instance = OutlookBackend(context, **kwargs)
        self.addCleanup(instance.close)
        return instance


class OutlookPluginContractTests(_OutlookPluginCase):
    """UT-PL-10: compatibility, capabilities, warnings, errors and watchdog."""

    def test_ut_pl_10_01_check_compatibility_rejects_non_windows(self) -> None:
        """UT-PL-10.01: a non-Windows host is OS_INCOMPATIBLE with its own code."""
        with mock.patch.object(backend_module.sys, "platform", "linux"), mock.patch.object(
            backend_module, "_has_pywin32", return_value=True
        ):
            with self.assertRaises(PluginError) as caught:
                OutlookBackend.check_compatibility()
        error = caught.exception
        self.assertEqual(error.reason, Reason.OS_INCOMPATIBLE)
        self.assertEqual(error.plugin_code, "E_OUTLOOK_UNSUPPORTED_OS")
        self.assertIn("Windows", error.detail)
        self.assertIn("Windows", error.hint)
        self.assertTrue(error.log_message)

    def test_ut_pl_10_02_check_compatibility_rejects_windows_without_pywin32(self) -> None:
        """UT-PL-10.02: Windows without pywin32 is DEPENDENCY_MISSING with its own code."""
        with mock.patch.object(backend_module.sys, "platform", "win32"), mock.patch.object(
            backend_module, "_has_pywin32", return_value=False
        ):
            with self.assertRaises(PluginError) as caught:
                OutlookBackend.check_compatibility()
        error = caught.exception
        self.assertEqual(error.reason, Reason.DEPENDENCY_MISSING)
        self.assertEqual(error.plugin_code, "E_OUTLOOK_PYWIN32_MISSING")
        self.assertTrue(error.detail)
        self.assertTrue(error.hint)
        # Control: Windows with pywin32 importable is compatible.
        with mock.patch.object(backend_module.sys, "platform", "win32"), mock.patch.object(
            backend_module, "_has_pywin32", return_value=True
        ):
            self.assertIsNone(OutlookBackend.check_compatibility())

    def test_ut_pl_10_03_capabilities_declare_direct_execution(self) -> None:
        """UT-PL-10.03: the plugin declares every capability with execution="direct"."""
        self.assertEqual(OutlookBackend.driver, "outlook")
        self.assertEqual(OutlookBackend.plugin_api, PLUGIN_API)
        self.assertEqual(
            dict(OutlookBackend.capabilities),
            {
                "network": False,
                "readonly": "structural",
                "body_local": True,
                "attachments": "local",
                "native_order": "text",
                "execution": "direct",
                "accepts_uuid_prefix": True,
            },
        )
        fake = fk.FakeOutlook.default()
        instance = self.backend(fake)
        self.assertEqual(instance.capabilities["execution"], "direct")
        self.assertEqual(instance.native_order, "text")
        # The constructor takes the plugin context as its only positional argument.
        bare = OutlookBackend(self.context())
        self.addCleanup(bare.close)
        self.assertEqual(bare.driver, "outlook")
        # Retired protocol members are absent from the new backend.
        for name in ("labels_available", "excluded_stores", "parse_uid"):
            self.assertFalse(hasattr(instance, name), name)

    def test_ut_pl_10_04_store_excluded_warning_reaches_operation_warnings(self) -> None:
        """UT-PL-10.04: W_STORE_EXCLUDED is emitted via emit_warning and reaches warnings."""
        fake = fk.FakeOutlook()
        fake.add_exchange_account("exchange", "ana@example.com")
        fake.add_shared_mailbox("shared", "Soporte")
        fake.add_pst("pst_remote", "Archivo 2019", "\\\\nas01\\backup\\archivo2019.pst")
        operation_warnings: list[str] = []

        def sink(code: str, detail: str = "") -> None:
            operation_warnings.append(f"{code}: {detail}")

        context = self.context(emit_warning=sink)
        backend = self.backend(fake, context)
        rows = backend.accounts()
        boxes = backend.mailboxes()
        # Both operations share the classified profile, so each store warns once.
        self.assertEqual(
            operation_warnings,
            [
                "W_STORE_EXCLUDED: Exchange shared (Soporte) is excluded: shared_mailbox",
                "W_STORE_EXCLUDED: PST (Archivo 2019) at \\\\nas01\\backup\\archivo2019.pst "
                "is excluded: network_path",
            ],
        )
        self.assertEqual(warning_code(operation_warnings[0]), "W_STORE_EXCLUDED")
        self.assertEqual(
            group_warnings(operation_warnings),
            [
                "W_STORE_EXCLUDED (2): Exchange shared (Soporte) is excluded: shared_mailbox, "
                "PST (Archivo 2019) at \\\\nas01\\backup\\archivo2019.pst is excluded: network_path"
            ],
        )
        self.assertTrue(any(row["is_inbox"] for row in boxes))
        self.assertTrue(any("excluded_reason" in row for row in rows))
        self.assertEqual(fake.mutations.total, 0)

    def test_ut_pl_10_05_account_row_carries_excluded_reason(self) -> None:
        """UT-PL-10.05: an excluded account row carries AccountRow.excluded_reason."""
        fake = fk.FakeOutlook()
        fake.add_exchange_account("exchange", "ana@example.com")
        fake.add_pst("pst_remote", "Archivo 2019", "\\\\nas01\\backup\\archivo2019.pst")
        fake.add_unavailable_store("anonymous")
        backend = self.backend(fake)
        rows = backend.accounts()
        by_label = {str(row["label"]): row for row in rows}
        candidate = by_label["Exchange (ana@example.com)"]
        self.assertNotIn("excluded_reason", candidate)
        self.assertFalse(candidate["local"])
        remote_pst = by_label["PST (Archivo 2019)"]
        self.assertEqual(remote_pst["excluded_reason"], "network_path")
        self.assertTrue(remote_pst["local"])
        unavailable = by_label["unknown"]
        self.assertEqual(unavailable["excluded_reason"], "unavailable")
        self.assertIsNone(unavailable["uuid"])
        for row in rows:
            self.assertNotIn("excluded", row)
        # The candidate store still lists its folders; excluded stores list none.
        folders = backend.mailboxes_without_counters(
            [str(candidate["uuid"])]
        )
        self.assertTrue(folders)
        self.assertTrue(all(folder["account_uuid"] == candidate["uuid"] for folder in folders))

    def test_ut_pl_10_06_not_running_raises_client_not_running_plugin_code(self) -> None:
        """UT-PL-10.06: Outlook not running is CLIENT_NOT_RUNNING + E_OUTLOOK_COM_UNAVAILABLE."""
        fake = fk.FakeOutlook(running=False)
        backend = self.backend(fake)
        with self.assertRaises(PluginError) as caught:
            backend.accounts()
        error = caught.exception
        self.assertEqual(error.reason, Reason.CLIENT_NOT_RUNNING)
        self.assertEqual(error.plugin_code, "E_OUTLOOK_COM_UNAVAILABLE")
        self.assertIn("classic Outlook is not running", error.detail)
        self.assertTrue(error.hint)
        self.assertEqual(fake.mutations.total, 0)
        calls = [(entry.kind, entry.member) for entry in fake.call_log]
        self.assertEqual(calls, [("Connector", "GetActiveObject")])

    def test_ut_pl_10_07_watchdog_aborts_through_context(self) -> None:
        """UT-PL-10.07: the COM watchdog calls the context abort_on_timeout when time expires."""
        recorded: list[tuple[float, str]] = []
        fired = threading.Event()

        def abort(seconds: float, detail: str = "") -> None:
            recorded.append((seconds, detail))
            fired.set()

        context = self.context(abort_on_timeout=abort)
        fake = fk.FakeOutlook()
        fake.hang_next(kind="Application", member="Version", timeout=0.25)
        with mock.patch.object(com_proxy, "CALL_TIMEOUT_SECONDS", 0.05):
            backend = self.backend(fake, context)
            described = backend.describe()
        self.assertTrue(fired.wait(1.0))
        self.assertEqual(len(recorded), 1)
        seconds, detail = recorded[0]
        self.assertAlmostEqual(seconds, 0.05)
        self.assertEqual(detail, com_proxy.timeout_detail(0.05))
        self.assertEqual(described["backend"], "outlook")
        self.assertEqual(described["strategy"], "com_readonly")
        self.assertEqual(fake.mutations.total, 0)


if __name__ == "__main__":
    unittest.main()
