"""Direct unit tests for the config, init and mailboxes text surfaces (UT-CFG-12).

The tests exercise ``config_cli``, ``init_wizard`` and ``mailboxes_text``
without building or running the full CLI. They cover the mandatory driver
prefix in account arguments, the warning sink handed to plugins and the plain
text mailboxes view without excluded stores.
"""

from __future__ import annotations

import contextlib
import inspect
import io
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from typing import Any

from mailquery import config_cli, init_wizard, mailboxes_text
from mailquery.backends.registry import BackendRegistry
from mailquery.errors import MailqueryError
from mailquery.plugins import PLUGIN_API, PluginContext, PluginError, Reason
from tests.fakes.plugin import (
    CAPABILITIES,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
)

ACCOUNT_LABEL = "Graph (user@example.com)"
ACCOUNT_KEY = f"{DRIVER}:{ACCOUNT_LABEL}"


class _WarningPlugin(FakePluginBackend):
    """Fake plugin with configurable warnings and doctor checks."""

    emitted: tuple[tuple[str, str], ...] = ()
    doctor_rows: list[dict[str, Any]] | None = None

    def accounts(self) -> list[dict[str, Any]]:
        for code, detail in self.emitted:
            if self.context is not None:
                self.context.emit_warning(code, detail)
        return super().accounts()

    def doctor_checks(self) -> list[dict[str, Any]]:
        if self.doctor_rows is not None:
            return [dict(row) for row in self.doctor_rows]
        return super().doctor_checks()


class _IncompatiblePlugin(FakePluginBackend):
    """Fake plugin whose compatibility check rejects the current host."""

    driver = DRIVER

    @classmethod
    def check_compatibility(cls) -> None:
        raise PluginError(Reason.OS_INCOMPATIBLE, plugin_code="E_TEST_OS")


def _plugin(
    driver: str = DRIVER,
    *,
    accounts: list[dict[str, Any]] | None = None,
    warnings: tuple[tuple[str, str], ...] = (),
    doctor_checks: list[dict[str, Any]] | None = None,
) -> Any:
    """Entry-point target that builds a fresh fake plugin on every open."""

    def factory(context: PluginContext | None = None) -> FakePluginBackend:
        plugin = _WarningPlugin(context, driver=driver, accounts=accounts)
        plugin.emitted = warnings
        plugin.doctor_rows = doctor_checks
        return plugin

    factory.driver = driver
    factory.plugin_api = PLUGIN_API
    factory.capabilities = dict(CAPABILITIES)
    factory.native_order = CAPABILITIES["native_order"]
    factory.check_compatibility = staticmethod(lambda: None)
    return factory


def _registry(*entries: tuple[str, Any]) -> BackendRegistry:
    points = [FakeEntryPoint(name, plugin=plugin) for name, plugin in entries]
    return BackendRegistry(entry_points=points)


def _config_args(command: str, **overrides: Any) -> Namespace:
    values: dict[str, Any] = {
        "config_command": command,
        "account": "",
        "folders": [],
        "dry_run": False,
        "json": False,
        "key": "",
        "value": "",
    }
    values.update(overrides)
    return Namespace(**values)


class _InlineCase(unittest.TestCase):
    """Temporary home and direct entry points without ``cli.main``."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-m10-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name)

    def run_config(
        self, args: Namespace, registry: BackendRegistry
    ) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = config_cli.run_config(
                args, self.home, registry=registry, compact=False
            )
        return code, out.getvalue()

    def run_init(
        self, account: list[str], registry: BackendRegistry
    ) -> tuple[int, str]:
        args = Namespace(dry_run=False, yes=True, account=account, advanced=False)
        out = io.StringIO()
        code = init_wizard.run_init(
            args,
            self.home,
            registry=registry,
            compact=False,
            stdin=io.StringIO(""),
            stdout=out,
        )
        return code, out.getvalue()


class PrefixRequirementTests(_InlineCase):
    """UT-CFG-12.01–.03: account arguments require the ``<driver>:`` prefix."""

    def test_ut_cfg_12_01_config_add_requires_driver_prefix(self) -> None:
        """AC-185: ``config add`` without a driver prefix fails with E_USAGE."""
        registry = _registry((DRIVER, _plugin()))
        with self.assertRaises(MailqueryError) as caught:
            self.run_config(
                _config_args("add", account=ACCOUNT_LABEL), registry
            )
        error = caught.exception
        self.assertEqual(error.code, "E_USAGE")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("<driver>:<cuenta>", error.hint)
        self.assertFalse((self.home / "config.toml").exists())

    def test_ut_cfg_12_02_config_remove_requires_driver_prefix(self) -> None:
        """AC-185: ``config remove`` without a driver prefix fails with E_USAGE."""
        registry = _registry((DRIVER, _plugin()))
        with self.assertRaises(MailqueryError) as caught:
            self.run_config(
                _config_args("remove", account=ACCOUNT_LABEL), registry
            )
        error = caught.exception
        self.assertEqual(error.code, "E_USAGE")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("<driver>:<cuenta>", error.hint)

    def test_ut_cfg_12_03_init_account_requires_driver_prefix(self) -> None:
        """AC-185: ``init --yes --account`` without a prefix fails with E_USAGE."""
        registry = _registry((DRIVER, _plugin()))
        with self.assertRaises(MailqueryError) as caught:
            self.run_init([ACCOUNT_LABEL], registry)
        error = caught.exception
        self.assertEqual(error.code, "E_USAGE")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("<driver>:<cuenta>", error.hint)
        self.assertFalse((self.home / "config.toml").exists())


class ConfigCommandTests(_InlineCase):
    """UT-CFG-12.04–.07: prefixed config operations and the warning sink."""

    def test_ut_cfg_12_04_config_add_declares_prefixed_account(self) -> None:
        """RF-115/AC-187: add writes the prefixed key and routes plugin warnings."""
        registry = _registry(
            (
                DRIVER,
                _plugin(
                    warnings=(
                        (
                            "W_STORE_EXCLUDED",
                            "Old store at /mnt/old is excluded: unreadable",
                        ),
                        (
                            "W_ACCOUNT_LABELS_UNAVAILABLE",
                            "labels are unavailable",
                        ),
                    )
                ),
            )
        )
        code, output = self.run_config(
            _config_args(
                "add", account=ACCOUNT_KEY, folders=["INBOX"]
            ),
            registry,
        )
        self.assertEqual(code, 0)
        text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ACCOUNT_KEY}"]', text)
        self.assertIn('mailbox_list = ["INBOX"]', text)
        self.assertIn(
            "W_STORE_EXCLUDED: Old store at /mnt/old is excluded: unreadable",
            output,
        )
        self.assertIn(
            "W_ACCOUNT_LABELS_UNAVAILABLE: labels are unavailable", output
        )
        self.assertEqual(output.count("W_STORE_EXCLUDED"), 1)

    def test_ut_cfg_12_05_config_remove_prefixed_account(self) -> None:
        """AC-185: remove accepts a prefixed key and list reports the driver."""
        config_path = self.home / "config.toml"
        config_path.write_text(f'[scope."{ACCOUNT_KEY}"]\n', encoding="utf-8")
        registry = _registry((DRIVER, _plugin()))
        code, output = self.run_config(
            _config_args("list", json=True), registry
        )
        self.assertEqual(code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["accounts"][0]["driver"], DRIVER)
        self.assertEqual(payload["accounts"][0]["key"], ACCOUNT_KEY)
        code, _output = self.run_config(
            _config_args("remove", account=ACCOUNT_KEY), registry
        )
        self.assertEqual(code, 0)
        self.assertNotIn("[scope", config_path.read_text(encoding="utf-8"))

    def test_ut_cfg_12_06_config_add_rejects_excluded_account(self) -> None:
        """RF-118: an account with ``excluded_reason`` cannot be declared."""
        accounts = [
            {
                "uuid": "",
                "label": "Archive",
                "email": None,
                "local": False,
                "excluded_reason": "hidden",
            }
        ]
        registry = _registry((DRIVER, _plugin(accounts=accounts)))
        with self.assertRaises(MailqueryError) as caught:
            self.run_config(
                _config_args("add", account=f"{DRIVER}:Archive"), registry
            )
        self.assertEqual(caught.exception.code, "E_CONFIG_INVALID")
        self.assertIn("excluded store", caught.exception.message)

    def test_ut_cfg_12_07_warning_sink_sanitizes_detail(self) -> None:
        """AC-187: warning details lose control characters and invalid codes."""
        detail = "Old store\x1b[31m at /x is excluded: bad\nsecond line"
        registry = _registry(
            (
                DRIVER,
                _plugin(
                    warnings=(
                        ("W_STORE_EXCLUDED", detail),
                        ("not_a_code", "ignored"),
                    )
                ),
            )
        )
        code, output = self.run_config(
            _config_args("add", account=ACCOUNT_KEY), registry
        )
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b", output)
        self.assertNotIn("not_a_code", output)
        lines = [
            line
            for line in output.splitlines()
            if line.startswith("W_STORE_EXCLUDED")
        ]
        self.assertEqual(len(lines), 1)
        self.assertIn("second line", lines[0])


class InitWizardTests(_InlineCase):
    """UT-CFG-12.08–.11: plugin-only guided setup and warning sink."""

    def test_ut_cfg_12_08_init_declares_prefixed_account(self) -> None:
        """AC-185/AC-188: init discovers plugins and writes the prefixed key."""
        registry = _registry((DRIVER, _plugin()))
        code, output = self.run_init([ACCOUNT_KEY], registry)
        self.assertEqual(code, 0)
        text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ACCOUNT_KEY}"]', text)
        self.assertIn("Environment checks passed.", output)
        self.assertIn("Verification passed", output)
        code, second = self.run_init([ACCOUNT_KEY], registry)
        self.assertEqual(code, 0)
        self.assertIn("No changes.", second)

    def test_ut_cfg_12_09_init_warns_once_for_excluded_store(self) -> None:
        """AC-187: the plugin warning replaces the excluded-stores block."""
        accounts = [
            {
                "uuid": "graph-account",
                "label": ACCOUNT_LABEL,
                "email": None,
                "local": False,
            },
            {
                "uuid": "",
                "label": "Archive",
                "email": None,
                "local": False,
                "excluded_reason": "hidden",
            },
        ]
        warning = "Archive at /mnt/archive is excluded: hidden"
        registry = _registry(
            (
                DRIVER,
                _plugin(
                    accounts=accounts,
                    warnings=(("W_STORE_EXCLUDED", warning),),
                ),
            )
        )
        code, output = self.run_init([ACCOUNT_KEY], registry)
        self.assertEqual(code, 0)
        self.assertEqual(output.count("W_STORE_EXCLUDED"), 1)
        self.assertIn(f"W_STORE_EXCLUDED: {warning}", output)
        self.assertNotIn("Excluded stores", output)
        text = (self.home / "config.toml").read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ACCOUNT_KEY}"]', text)
        self.assertNotIn("Archive", text)

    def test_ut_cfg_12_10_init_environment_failure_aborts(self) -> None:
        """RF-106: failing environment checks stop init before writing."""
        doctor = [
            {"name": "access", "ok": False, "detail": "permission denied"}
        ]
        registry = _registry((DRIVER, _plugin(doctor_checks=doctor)))
        with self.assertRaises(MailqueryError) as caught:
            self.run_init([ACCOUNT_KEY], registry)
        self.assertEqual(caught.exception.code, "E_PERMISSION")
        self.assertFalse((self.home / "config.toml").exists())

    def test_ut_cfg_12_11_init_skips_incompatible_plugin(self) -> None:
        """RF-114: an incompatible plugin is reported and init aborts cleanly."""
        registry = _registry(
            (DRIVER, _IncompatiblePlugin)
        )
        out = io.StringIO()
        args = Namespace(dry_run=False, yes=True, account=[ACCOUNT_KEY], advanced=False)
        with contextlib.redirect_stdout(out):
            with self.assertRaises(MailqueryError) as caught:
                init_wizard.run_init(
                    args,
                    self.home,
                    registry=registry,
                    compact=False,
                    stdin=io.StringIO(""),
                    stdout=out,
                )
        self.assertEqual(caught.exception.code, "E_PERMISSION")
        self.assertIn("Skipping plugin", out.getvalue())
        self.assertFalse((self.home / "config.toml").exists())


class MailboxesTextTests(unittest.TestCase):
    """UT-CFG-12.12–.14: mailboxes text without excluded stores."""

    def test_ut_cfg_12_12_render_omits_excluded_stores(self) -> None:
        """RF-117/AC-188: ``--text`` renders accounts only, never excluded stores."""
        payload = {
            "accounts": [
                {
                    "label": "Work",
                    "uuid": "u1",
                    "declared": True,
                    "mailboxes": [
                        {"path": "INBOX", "included": True},
                        {"path": "Archive", "included": False},
                    ],
                },
                {
                    "label": "Other",
                    "uuid": "u2",
                    "declared": False,
                    "mailboxes": [{"path": "INBOX", "included": False}],
                },
            ],
            "excluded_stores": [
                {"label": "Old", "path": "/mnt/old", "reason": "hidden"}
            ],
        }
        rendered = mailboxes_text.render_mailboxes_text(payload)
        self.assertNotIn("Excluded stores", rendered)
        self.assertNotIn("Old", rendered)
        self.assertIn("Work (declared)", rendered)
        self.assertIn("Other (not declared)", rendered)
        self.assertIn("* INBOX", rendered)
        self.assertIn("Archive", rendered)
        self.assertEqual(rendered.splitlines()[0], "Work (declared)")
        only_excluded = {
            "accounts": [],
            "excluded_stores": [
                {"label": "Old", "path": "/mnt/old", "reason": "hidden"}
            ],
        }
        self.assertEqual(mailboxes_text.render_mailboxes_text(only_excluded), "")

    def test_ut_cfg_12_13_filter_requires_prefix_and_is_opaque(self) -> None:
        """RF-115: filtering requires ``<driver>:`` and resolves plugin accounts."""
        accounts = [
            {
                "uuid": "graph-account",
                "label": "Graph",
                "email": "user@example.com",
                "local": False,
            },
            {
                "uuid": "other-account",
                "label": "Other",
                "email": "other@example.com",
                "local": False,
            },
        ]
        backend = _WarningPlugin(None, accounts=accounts)
        opened = {DRIVER: backend}
        registry = _registry((DRIVER, _plugin(accounts=accounts)))
        payload = {
            "accounts": [
                {"uuid": "graph-account"},
                {"uuid": "other-account"},
            ]
        }
        with self.assertRaises(MailqueryError) as caught:
            mailboxes_text.filter_mailboxes_payload(
                payload, "Graph", opened=opened, registry=registry
            )
        self.assertEqual(caught.exception.code, "E_USAGE")
        self.assertEqual(caught.exception.exit_code, 2)
        self.assertIn("<driver>:<cuenta>", caught.exception.hint)
        with self.assertRaises(MailqueryError) as caught:
            mailboxes_text.filter_mailboxes_payload(
                payload, "Bad!:Graph", opened=opened, registry=registry
            )
        self.assertEqual(caught.exception.code, "E_DRIVER_UNKNOWN")
        filtered = mailboxes_text.filter_mailboxes_payload(
            payload, f"{DRIVER}:Graph", opened=opened, registry=registry
        )
        self.assertEqual(filtered["accounts"], [{"uuid": "graph-account"}])
        with self.assertRaises(MailqueryError) as caught:
            mailboxes_text.filter_mailboxes_payload(
                payload,
                f"{DRIVER}:graph-ac",
                opened=opened,
                registry=registry,
            )
        self.assertEqual(caught.exception.code, "E_CONFIG_ACCOUNT_UNKNOWN")

    def test_ut_cfg_12_14_filter_requires_opened_driver(self) -> None:
        """RF-114: filtering a driver that was not opened reports E_DRIVER_UNKNOWN."""
        registry = _registry((DRIVER, _plugin()))
        with self.assertRaises(MailqueryError) as caught:
            mailboxes_text.filter_mailboxes_payload(
                {"accounts": []},
                f"{DRIVER}:Graph",
                opened={},
                registry=registry,
            )
        self.assertEqual(caught.exception.code, "E_DRIVER_UNKNOWN")


class RemovedClientHooksTests(unittest.TestCase):
    """UT-CFG-12.15: no client-injection parameters or legacy helpers remain."""

    def test_ut_cfg_12_15_client_injection_hooks_removed(self) -> None:
        """RF-112: config and init take no client injection parameters."""
        for parameters in (
            inspect.signature(config_cli.run_config).parameters,
            inspect.signature(init_wizard.run_init).parameters,
        ):
            for name in ("mail_root", "accounts_db", "backend"):
                self.assertNotIn(name, parameters)
        removed = (
            (config_cli, "_native_driver"),
            (config_cli, "_platform_override"),
            (config_cli, "_BUILTIN_DRIVERS"),
            (config_cli, "_bind"),
            (init_wizard, "_native_driver"),
            (init_wizard, "_platform_override"),
            (init_wizard, "_report_excluded_stores"),
            (init_wizard, "_bind"),
        )
        for module, attribute in removed:
            self.assertFalse(hasattr(module, attribute), attribute)
        config_source = inspect.getsource(config_cli)
        self.assertNotIn("platform_native_driver", config_source)
        self.assertNotIn("get_backend", config_source)
        self.assertNotIn("sys.platform", config_source)
        init_source = inspect.getsource(init_wizard)
        self.assertNotIn("platform_native_driver", init_source)
        self.assertNotIn("get_backend", init_source)
        self.assertNotIn('metadata.get("internal")', init_source)
        environment_source = inspect.getsource(
            init_wizard._run_environment_checks
        )
        self.assertIn("sys.platform", environment_source)
        self.assertNotIn(
            "platform_native_driver", inspect.getsource(mailboxes_text)
        )


if __name__ == "__main__":
    unittest.main()
