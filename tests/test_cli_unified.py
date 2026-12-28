"""Unified CLI contract over plugins: flat errors, version, account filter, lazy loading.

Covers UT-CLI-28 for the flat error envelope with one and several failures
(RF-114, RF-116, AC-183, AC-186), the ``event=start`` line without a backend
field (AC-179), the agnostic ``--version`` (RF-117, AC-188), the required
``<driver>:`` prefix of ``mailboxes --account`` (RF-115, AC-185) and strict lazy
loading of plugins declared in ``config.toml`` (RF-114, AC-189).

Every run uses a temporary home and injected entry points; the real
``~/.mailquery`` and mail stores are never touched.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery.backends.registry import BackendRegistry
from mailquery.plugins import PluginError, Reason
from tests.fakes.plugin import (
    ACCOUNT_LABEL,
    ACCOUNT_UUID,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    plugin_factory,
)

KEY = f"{DRIVER}:{ACCOUNT_LABEL}"
PLUGIN_CONFIG = f'[scope."{KEY}"]\n'
FLAT_KEYS = ["ok", "command", "code", "errors", "hint"]


def _incompatible_plugin(driver: str, plugin_code: str = "E_TEST_OS"):
    """Plugin class whose ``check_compatibility()`` rejects the host."""

    def reject(cls) -> None:
        raise PluginError(
            Reason.OS_INCOMPATIBLE,
            hint="this plugin requires another operating system",
            detail=f"{driver} is not supported on this host",
            log_message="unsupported host",
            plugin_code=plugin_code,
        )

    return type(
        "IncompatiblePlugin",
        (FakePluginBackend,),
        {"driver": driver, "check_compatibility": classmethod(reject)},
    )


def _incompatible_entry(driver: str, plugin_code: str = "E_TEST_OS") -> FakeEntryPoint:
    return FakeEntryPoint(driver, plugin=_incompatible_plugin(driver, plugin_code))


def _unused_entry(driver: str) -> FakeEntryPoint:
    """Entry point whose plugin must never be imported by the commands under test."""
    plugin = type(
        "UnusedPlugin",
        (FakePluginBackend,),
        {"driver": driver},
    )
    return FakeEntryPoint(driver, plugin=plugin, import_error=RuntimeError("imported"))


class _CliCase(unittest.TestCase):
    """In-process ``cli.main`` over a temporary home and injected entry points."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        self.root = Path(tmp.name)
        self.home = self.root / ".mailquery"
        self.home.mkdir()

    def write_config(self, text: str) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "config.toml").write_text(text, encoding="utf-8")

    def run_cli(
        self,
        *argv: str,
        entries: list[FakeEntryPoint] | None = None,
        home: Path | None = None,
    ) -> tuple[int, str, str, list[FakeEntryPoint]]:
        points = list(entries or [])
        registry = BackendRegistry(entry_points=points)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli_mod.main(list(argv), home=self.home if home is None else home)
        return code, out.getvalue(), err.getvalue(), points

    def run_json(self, *argv: str, entries=None, home=None) -> tuple[int, dict, str, list]:
        code, raw, err, points = self.run_cli(*argv, entries=entries, home=home)
        self.assertTrue(raw.strip(), f"no output for {argv}: {err}")
        return code, json.loads(raw), err, points

    def healthy_entries(self) -> list[FakeEntryPoint]:
        return [FakeEntryPoint(DRIVER, plugin=FakePluginBackend)]

    def two_failing_entries(self) -> list[FakeEntryPoint]:
        return [_incompatible_entry("bad_one"), _incompatible_entry("bad_two")]

    def two_failing_config(self) -> str:
        return (
            '[scope."bad_one:Graph (user@example.com)"]\n'
            '[scope."bad_two:Graph (user@example.com)"]\n'
        )


class FlatErrorEnvelopeTests(_CliCase):
    """UT-CLI-28: flat error envelope for one and several failures."""

    def test_ut_cli_28_01_single_usage_failure_flat_envelope(self) -> None:
        """UT-CLI-28.01 P: one failure ⇒ flat root keys, core line, hint and exit 2."""
        code, raw, err, _ = self.run_cli(
            "search", "--since", "1w", "--fields", "nope", entries=self.healthy_entries()
        )
        self.assertEqual(code, 2)
        payload = json.loads(raw)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertIs(payload["ok"], False)
        self.assertEqual(payload["command"], "search")
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertEqual(len(payload["errors"]), 1)
        self.assertRegex(payload["errors"][0], r"^core \[E_USAGE\]: .+")
        self.assertIsInstance(payload["hint"], str)
        self.assertNotIn("error", payload)
        self.assertIn(payload["errors"][0], err)
        self.assertIn(payload["hint"], err)

    def test_ut_cli_28_02_config_error_is_flat_single_failure(self) -> None:
        """UT-CLI-28.02 N: a broken config.toml gives one core line and exit 2."""
        self.write_config("[scope\n")
        code, payload, _, _ = self.run_json(
            "search", "--since", "1w", entries=self.healthy_entries()
        )
        self.assertEqual(code, 2)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertEqual(payload["code"], "E_CONFIG_INVALID")
        self.assertRegex(payload["errors"][0], r"^core \[E_CONFIG_INVALID\]: ")
        self.assertIsNotNone(payload["hint"])

    def test_ut_cli_28_03_all_plugins_fail_lists_every_error(self) -> None:
        """UT-CLI-28.03 N: search, new and mailboxes list both failure lines."""
        self.write_config(self.two_failing_config())
        entries = self.two_failing_entries()
        cases = {
            "search": ("search", "--since", "1w"),
            "new": ("new",),
            "mailboxes": ("mailboxes",),
        }
        for command, argv in cases.items():
            with self.subTest(command=command):
                code, payload, err, _ = self.run_json(*argv, entries=entries)
                self.assertNotEqual(code, 0)
                self.assertEqual(code, 3)
                self.assertEqual(list(payload), FLAT_KEYS)
                self.assertEqual(payload["command"], command)
                self.assertEqual(payload["code"], "E_PLUGIN_INCOMPATIBLE")
                self.assertEqual(len(payload["errors"]), 2)
                self.assertRegex(
                    payload["errors"][0],
                    r"^bad_one \[E_PLUGIN_INCOMPATIBLE\|E_TEST_OS\]: .+",
                )
                self.assertRegex(
                    payload["errors"][1],
                    r"^bad_two \[E_PLUGIN_INCOMPATIBLE\|E_TEST_OS\]: .+",
                )
                self.assertTrue(payload["hint"])
                for line in payload["errors"]:
                    self.assertIn(line, err)

    def test_ut_cli_28_04_show_and_attachment_aggregate_driver_failures(self) -> None:
        """UT-CLI-28.04 N: show aggregates every failed driver; attachment one line."""
        self.write_config(self.two_failing_config())
        entries = self.two_failing_entries()
        code, payload, _, _ = self.run_json(
            "show", "bad_one:1", "bad_two:2", entries=entries
        )
        self.assertEqual(code, 3)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertEqual(payload["command"], "show")
        self.assertEqual(payload["code"], "E_PLUGIN_INCOMPATIBLE")
        self.assertEqual(len(payload["errors"]), 2)
        self.assertRegex(payload["errors"][0], r"^bad_one \[E_PLUGIN_INCOMPATIBLE\|")
        self.assertRegex(payload["errors"][1], r"^bad_two \[E_PLUGIN_INCOMPATIBLE\|")
        code, payload, _, _ = self.run_json(
            "attachment", "bad_one:1", "--index", "1", entries=entries
        )
        self.assertEqual(code, 3)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertEqual(payload["command"], "attachment")
        self.assertEqual(payload["code"], "E_PLUGIN_INCOMPATIBLE")
        self.assertEqual(len(payload["errors"]), 1)
        self.assertRegex(
            payload["errors"][0], r"^bad_one \[E_PLUGIN_INCOMPATIBLE\|E_TEST_OS\]: .+"
        )

    def test_ut_cli_28_05_partial_degradation_warns_and_succeeds(self) -> None:
        """UT-CLI-28.05 N: one healthy plugin and one failed ⇒ exit 0 plus warning."""
        config = (
            PLUGIN_CONFIG
            + '[scope."bad_one:Graph (user@example.com)"]\n'
        )
        self.write_config(config)
        entries = [FakeEntryPoint(DRIVER, plugin=FakePluginBackend), _incompatible_entry("bad_one")]
        code, payload, _, _ = self.run_json("mailboxes", entries=entries)
        self.assertEqual(code, 0)
        self.assertIs(payload["ok"], True)
        self.assertEqual([account["uuid"] for account in payload["accounts"]], [ACCOUNT_UUID])
        self.assertTrue(
            any(
                warning.startswith(
                    "W_PLUGIN_UNAVAILABLE: bad_one [E_PLUGIN_INCOMPATIBLE|E_TEST_OS]: "
                )
                for warning in payload["warnings"]
            ),
            payload["warnings"],
        )

    def test_ut_cli_28_06_show_failed_entries_keep_their_format(self) -> None:
        """UT-CLI-28.06 N: ``failed[]`` inside an ``ok: true`` show keeps its element keys."""
        self.write_config(PLUGIN_CONFIG)
        entries = self.healthy_entries()
        code, payload, _, _ = self.run_json(
            "show",
            "graph:B",
            "graph:missing",
            "--fields",
            "uid,subject",
            entries=entries,
        )
        self.assertEqual(code, 0, payload)
        self.assertIs(payload["ok"], True)
        self.assertEqual(len(payload["messages"]), 1)
        self.assertEqual(len(payload["failed"]), 1)
        failure = payload["failed"][0]
        self.assertEqual(list(failure), ["uid", "code", "message", "hint"])
        self.assertEqual(failure["uid"], "graph:missing")
        self.assertEqual(failure["code"], "E_USAGE")
        self.assertIn("was not found", failure["message"])


class VersionTests(_CliCase):
    """UT-CLI-28: agnostic ``--version`` without a backend field or OS filter."""

    def test_ut_cli_28_07_version_lists_all_drivers_without_importing(self) -> None:
        """UT-CLI-28.07 P: alphabetical metadata list, no import, no ``backend``."""
        entries = [
            FakeEntryPoint("zeta", plugin=FakePluginBackend, version="9.9.9", import_error=RuntimeError("no")),
            FakeEntryPoint("apple_mail", plugin=FakePluginBackend, version="3.0.0", import_error=RuntimeError("no")),
            FakeEntryPoint("outlook", plugin=FakePluginBackend, version="2.1.0", import_error=RuntimeError("no")),
            FakeEntryPoint("alpha", plugin=FakePluginBackend, version="1.2.3", import_error=RuntimeError("no")),
        ]
        code, raw, err, points = self.run_cli("--version", entries=entries)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertNotIn("backend", raw)
        pattern = (
            r"^mailquery \S+ \(Python \d+\.\d+\.\d+; [^;]+; "
            r"drivers: alpha 1\.2\.3, apple_mail 3\.0\.0, outlook 2\.1\.0, zeta 9\.9\.9\)\n$"
        )
        self.assertRegex(raw, pattern)
        self.assertTrue(raw.strip().endswith(")"))
        self.assertEqual([point.load_calls for point in points], [0, 0, 0, 0])

    def test_ut_cli_28_08_version_does_not_filter_drivers_by_os(self) -> None:
        """UT-CLI-28.08 P: the same drivers are listed on any reported platform."""
        entries = [
            FakeEntryPoint("apple_mail", plugin=FakePluginBackend, version="3.0.0"),
            FakeEntryPoint("outlook", plugin=FakePluginBackend, version="2.1.0"),
        ]
        lists = []
        for system in ("Windows", "Darwin", "Linux"):
            with mock.patch("platform.system", return_value=system):
                code, raw, _, _ = self.run_cli("--version", entries=entries)
            self.assertEqual(code, 0)
            match = re.search(r"drivers: (.+)\)\n$", raw)
            self.assertIsNotNone(match, raw)
            lists.append(match.group(1))
        self.assertEqual(lists, ["apple_mail 3.0.0, outlook 2.1.0"] * 3)


class StartEventTests(_CliCase):
    """UT-CLI-28: ``event=start`` names command and drivers only (AC-179)."""

    def test_ut_cli_28_09_start_event_has_no_backend_field(self) -> None:
        """UT-CLI-28.09 P: search, new and mailboxes log no ``backend=`` field."""
        self.write_config(PLUGIN_CONFIG)
        entries = self.healthy_entries()
        commands = {
            "search": ("search", "--since", "1w"),
            "new": ("new",),
            "mailboxes": ("mailboxes",),
        }
        for command, argv in commands.items():
            with self.subTest(command=command):
                code, _, _, _ = self.run_cli(*argv, entries=entries)
                self.assertEqual(code, 0)
                log_text = (self.home / "logs" / "mailquery.log").read_text(encoding="utf-8")
                self.assertIn(f"event=start command={command} drivers={DRIVER}", log_text)
                self.assertNotIn("backend=", log_text)


class MailboxesAccountTests(_CliCase):
    """UT-CLI-28: ``mailboxes --account`` requires ``<driver>:``."""

    def test_ut_cli_28_10_account_without_driver_prefix_is_usage_error(self) -> None:
        """UT-CLI-28.10 N: missing prefix ⇒ E_USAGE exit 2 with a ``<driver>:`` hint."""
        self.write_config(PLUGIN_CONFIG)
        code, payload, _, _ = self.run_json(
            "mailboxes", "--account", ACCOUNT_LABEL, entries=self.healthy_entries()
        )
        self.assertEqual(code, 2)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertEqual(payload["command"], "mailboxes")
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertRegex(payload["errors"][0], r"^core \[E_USAGE\]: ")
        self.assertIn("<driver>:", payload["hint"])

    def test_ut_cli_28_11_account_with_prefix_filters_one_account(self) -> None:
        """UT-CLI-28.11 P: ``<driver>:<label>`` selects that account and drops excluded_stores."""
        self.write_config(PLUGIN_CONFIG)
        other_account = {
            "uuid": "graph-other",
            "label": "Other (other@example.com)",
            "email": None,
            "local": False,
        }
        other_mailbox = {
            "id": "graph-other-inbox",
            "account_uuid": "graph-other",
            "name": "INBOX",
            "path": "INBOX",
            "url": "graph://graph-other/INBOX",
            "is_inbox": True,
            "is_aggregate": False,
            "total": 1,
            "unread": 0,
        }
        entries = [
            FakeEntryPoint(
                DRIVER,
                plugin=plugin_factory(
                    accounts=[*_default_accounts(), other_account],
                    mailboxes=[*_default_mailboxes(), other_mailbox],
                ),
            )
        ]
        code, payload, _, _ = self.run_json(
            "mailboxes", "--account", KEY, entries=entries
        )
        self.assertEqual(code, 0, payload)
        self.assertIs(payload["ok"], True)
        self.assertEqual([account["uuid"] for account in payload["accounts"]], [ACCOUNT_UUID])
        self.assertNotIn("excluded_stores", payload)

    def test_ut_cli_28_12_mailboxes_without_scope_opens_no_plugin(self) -> None:
        """UT-CLI-28.12 P: no ``[scope]`` ⇒ accounts empty, W_NO_ACCOUNTS, no plugin opened."""
        entries = [_unused_entry("ghost"), _unused_entry("phantom")]
        code, payload, _, points = self.run_json("mailboxes", entries=entries)
        self.assertEqual(code, 0)
        self.assertEqual(payload["accounts"], [])
        self.assertTrue(any(w.startswith("W_NO_ACCOUNTS") for w in payload["warnings"]))
        self.assertNotIn("excluded_stores", payload)
        self.assertEqual([point.load_calls for point in points], [0, 0])


class LazyLoadingTests(_CliCase):
    """UT-CLI-28: only plugins declared in ``config.toml`` are imported (AC-189)."""

    def test_ut_cli_28_13_declared_only_is_loaded_in_every_command(self) -> None:
        """UT-CLI-28.13 P: undeclared plugins are never imported by any command."""
        self.write_config(PLUGIN_CONFIG)
        declared = FakeEntryPoint(DRIVER, plugin=FakePluginBackend)
        unused = _unused_entry("ghost")
        entries = [declared, unused]
        commands = [
            ("search", "--since", "1w"),
            ("new",),
            ("mailboxes",),
            ("doctor", "--json"),
            ("show", "graph:B", "--fields", "uid,subject"),
        ]
        for argv in commands:
            with self.subTest(command=argv[0]):
                code, raw, err, _ = self.run_cli(*argv, entries=entries)
                self.assertEqual(code, 0, f"{argv}: {err}")
                self.assertTrue(raw.strip())
        self.assertGreater(declared.load_calls, 0)
        self.assertEqual(unused.load_calls, 0)

    def test_ut_cli_28_14_undeclared_driver_is_rejected_without_loading(self) -> None:
        """UT-CLI-28.14 N: show and attachment reject an undeclared driver without import."""
        self.write_config(PLUGIN_CONFIG)
        entries = [FakeEntryPoint(DRIVER, plugin=FakePluginBackend), _unused_entry("ghost")]
        code, payload, _, _ = self.run_json(
            "show", "ghost:1", entries=entries
        )
        self.assertEqual(code, 2)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertEqual(payload["code"], "E_ACCOUNT_NOT_IN_SCOPE")
        code, payload, _, _ = self.run_json(
            "attachment", "ghost:1", "--index", "1", entries=entries
        )
        self.assertEqual(code, 2)
        self.assertEqual(list(payload), FLAT_KEYS)
        self.assertEqual(payload["code"], "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertEqual(entries[1].load_calls, 0)

    def test_ut_cli_28_15_doctor_without_scope_opens_no_plugin(self) -> None:
        """UT-CLI-28.15 P: ``doctor`` without ``[scope]`` opens no plugin and lists none."""
        entries = [_unused_entry("ghost"), _unused_entry("phantom")]
        code, payload, _, points = self.run_json(
            "doctor", "--json", entries=entries
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["plugins"], [])
        self.assertEqual(
            [check["name"] for check in payload["checks"]],
            ["python", "home", "driver", "config", "state", "lock"],
        )
        self.assertEqual([point.load_calls for point in points], [0, 0])


def _default_accounts() -> list[dict]:
    from tests.fakes.plugin import DEFAULT_ACCOUNTS

    return [dict(entry) for entry in DEFAULT_ACCOUNTS]


def _default_mailboxes() -> list[dict]:
    from tests.fakes.plugin import DEFAULT_MAILBOXES

    return [dict(entry) for entry in DEFAULT_MAILBOXES]


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
