"""Unified ``doctor`` report, ``--failures``, plugin sections and diagnosis docs.

Covers UT-DR-01 (``--failures`` with every check passing), UT-DR-02
(``--failures`` with a failing check), UT-DR-03 (``--failures`` in the text
report), UT-DR-04 (``doctor`` without ``--failures``), UT-DR-05 (the
``plugins`` section), UT-DR-06 (a plugin that does not pass ``driver`` or cannot
be opened), UT-DR-07 (an invalid or hung ``doctor_checks()``), UT-DR-08
(``Plugins:`` and ``Result:``), UT-DR-09 (``--failures`` with plugins), UT-DR-11
(uniform ``doctor`` without a native backend: common checks, every declared
plugin in ``plugins[]``, ``W_PLUGIN_UNAVAILABLE`` and no plugin opened without
``[scope]``) and DOC-12 (diagnosis instead of preflight).

The plugins are the plugin double, the real Apple Mail plugin over the synthetic
store and the real Outlook plugin over the fake Object Model. Every run uses a
temporary home: the real ``~/Library/Mail`` and ``~/.mailquery`` are never read.
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mailquery import __version__
from mailquery import cli as cli_mod
from mailquery import cli_doctor as doctor_mod
from mailquery.backends.registry import BackendRegistry
from mailquery.config import ensure_app_home
from mailquery.plugins import PLUGIN_API, PluginError, Reason
from mailquery_plugins.apple_mail import AppleMailBackend
from mailquery_plugins.outlook import OutlookBackend
from tests.fakes import outlook as fk
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    ACCOUNT_UUID as PLUGIN_ACCOUNT_UUID,
    CAPABILITIES as PLUGIN_CAPABILITIES,
    DEFAULT_MAILBOXES as PLUGIN_MAILBOXES,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
    plugin_class,
)
from tests.fixtures.make_fixtures import build_store

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SKILL_FILE = _REPO_ROOT / "skills" / "mailquery" / "SKILL.md"
_README_EN = _REPO_ROOT / "README.md"
_README_ES = _REPO_ROOT / "README.es.md"
_ARCHIVE_MAILBOX = {
    "id": "graph-archive", "account_uuid": PLUGIN_ACCOUNT_UUID, "name": "Archive",
    "path": "Archive", "url": "graph://graph-account/Archive", "is_inbox": False,
    "is_aggregate": False, "total": 0, "unread": 0,
}
_PLUGIN_KEY = f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"
_PLUGIN_CONFIG = f'[scope."{_PLUGIN_KEY}"]\nmailbox_list = ["Archive"]\n'
_COMMON_CHECKS = ["python", "home", "driver", "config", "state", "lock"]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _configured_plugin(**kwargs) -> FakePluginBackend:
    """Plugin double with the fixture account plus an ``Archive`` folder."""
    kwargs.setdefault("mailboxes", [*PLUGIN_MAILBOXES, dict(_ARCHIVE_MAILBOX)])
    return FakePluginBackend(**kwargs)


def _plugin_with_checks(checks, **attributes) -> FakePluginBackend:
    """Plugin double whose ``doctor_checks()`` returns ``checks``."""
    plugin = _configured_plugin(**attributes)
    plugin.doctor_checks = lambda: [dict(check) for check in checks]
    return plugin


def _metadata(target, driver: str, capabilities: dict, native_order: str):
    """Attach the entry-point metadata the registry validates."""
    target.driver = driver
    target.plugin_api = PLUGIN_API
    target.capabilities = dict(capabilities)
    target.native_order = native_order
    target.check_compatibility = staticmethod(lambda: None)
    return target


def _factory(driver: str, *, raises: BaseException | None = None, setup=None):
    """Entry-point target that builds (or fails to build) a plugin double."""
    def target(context=None):
        if raises is not None:
            raise raises
        instance = FakePluginBackend(context, driver=driver)
        if setup is not None:
            setup(instance)
        return instance
    return _metadata(target, driver, PLUGIN_CAPABILITIES, "text")


def _incompatible_plugin(driver: str, plugin_code: str = "E_TEST_OS"):
    """Plugin class whose ``check_compatibility()`` rejects the host."""
    def reject(cls) -> None:
        raise PluginError(
            Reason.OS_INCOMPATIBLE, hint="this plugin requires another operating system",
            detail=f"{driver} is not supported on this host", log_message="unsupported host",
            plugin_code=plugin_code,
        )

    return type("IncompatiblePlugin", (FakePluginBackend,), {
        "driver": driver, "check_compatibility": classmethod(reject),
    })


def _incompatible_entry(driver: str) -> FakeEntryPoint:
    return FakeEntryPoint(driver, plugin=_incompatible_plugin(driver))


class _DoctorCase(unittest.TestCase):
    """In-process ``cli.main`` over a temporary home and injected entry points."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        self.root = Path(tmp.name)
        self.home = self.root / ".mailquery"
        ensure_app_home(self.home)

    def write_config(self, text: str) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "config.toml").write_text(text, encoding="utf-8")

    def run_cli(self, *argv: str, entries=None, home: Path | None = None):
        points = list(internal_entry_points() if entries is None else entries)
        registry = BackendRegistry(entry_points=points)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli_mod.main(list(argv), home=self.home if home is None else home)
        return code, out.getvalue(), err.getvalue()

    def run_json(self, *argv: str, **kwargs) -> tuple[int, dict]:
        code, raw, err = self.run_cli(*argv, **kwargs)
        self.assertEqual(err, "", f"unexpected stderr for {argv}")
        self.assertTrue(raw.strip(), f"no output for {argv}")
        return code, json.loads(raw)

    def run_doctor_json(self, *extra: str, **kwargs) -> dict:
        code, payload = self.run_json("doctor", "--json", *extra, **kwargs)
        self.assertEqual(code, 0, payload)
        self.assertIs(payload["ok"], True)
        return payload

    def run_text(self, *extra: str, **kwargs) -> str:
        code, raw, err = self.run_cli("doctor", *extra, **kwargs)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertFalse(raw.lstrip().startswith("{"), "default doctor output must be text")
        return raw

    @staticmethod
    def by_name(payload: dict) -> dict[str, dict]:
        return {check["name"]: check for check in payload["checks"]}


# UT-DR-01 — --failures with every check passing


class FailuresAllPassTests(_DoctorCase):
    """UT-DR-01: the empty failures payload of a healthy installation."""

    def test_ut_dr_01_01_all_checks_pass(self) -> None:
        """UT-DR-01.01: exact empty payload, key order and exit 0."""
        code, payload = self.run_json("doctor", "--json", "--failures")
        self.assertEqual(code, 0)
        self.assertEqual(
            list(payload),
            [
                "ok", "command", "generated_at", "version",
                "checks", "not_evaluated", "plugins", "warnings",
            ],
        )
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["command"], "doctor")
        self.assertEqual(payload["version"], __version__)
        self.assertIsInstance(payload["generated_at"], str)
        self.assertEqual(payload["checks"], [])
        self.assertEqual(payload["not_evaluated"], [])
        self.assertEqual(payload["plugins"], [])
        self.assertEqual(payload["warnings"], [])

# UT-DR-02 — --failures with a failing check


class FailuresWithFailureTests(_DoctorCase):
    """UT-DR-02: only the failing checks, plus the names that were not evaluated."""

    def test_ut_dr_02_01_driver_failure_skips_doctor_checks(self) -> None:
        """UT-DR-02.01: a bad plugin metadata fails ``driver`` and skips its checks."""
        def fail_if_called() -> list[dict]:
            raise AssertionError("doctor_checks must not be called")

        plugin = plugin_class(plugin_api=2, doctor_checks=staticmethod(fail_if_called))
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(
            "--failures", entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        self.assertEqual([check["name"] for check in payload["checks"]], ["driver"])
        self.assertIn("E_PLUGIN_INCOMPATIBLE", payload["checks"][0]["detail"])
        self.assertEqual(payload["not_evaluated"], [])
        self.assertEqual(len(payload["plugins"]), 1)
        section = payload["plugins"][0]
        self.assertEqual(section["driver"], PLUGIN_DRIVER)
        self.assertEqual([check["name"] for check in section["checks"]], ["plugin"])
        self.assertFalse(section["checks"][0]["ok"])
        self.assertTrue(
            section["checks"][0]["detail"].startswith("E_PLUGIN_INCOMPATIBLE: "),
            section["checks"][0]["detail"],
        )
        self.assertEqual(section["not_evaluated"], ["config"])
        self.assertTrue(
            any(
                warning.startswith("W_PLUGIN_UNAVAILABLE: graph [E_PLUGIN_INCOMPATIBLE]: ")
                for warning in payload["warnings"]
            ),
            payload["warnings"],
        )

    def test_ut_dr_02_02_open_failure_is_a_plugin_check(self) -> None:
        """UT-DR-02.02: a constructor that fails ⇒ ``plugin`` false, ``config`` not evaluated."""
        self.write_config(_PLUGIN_CONFIG)
        entry = FakeEntryPoint(
            PLUGIN_DRIVER, plugin=_factory(PLUGIN_DRIVER, raises=RuntimeError("boom"))
        )
        payload = self.run_doctor_json("--failures", entries=[entry])
        self.assertEqual(payload["checks"], [])
        self.assertEqual(payload["not_evaluated"], [])
        section = payload["plugins"][0]
        self.assertEqual(section["driver"], PLUGIN_DRIVER)
        checks = section["checks"]
        self.assertEqual([check["name"] for check in checks], ["plugin"])
        self.assertFalse(checks[0]["ok"])
        self.assertTrue(checks[0]["detail"].startswith("E_PLUGIN_INCOMPATIBLE: "))
        self.assertIn("failed to start", checks[0]["detail"])
        self.assertEqual(section["not_evaluated"], ["config"])
        self.assertTrue(
            any("W_PLUGIN_UNAVAILABLE: graph [E_PLUGIN_INCOMPATIBLE]:" in w for w in payload["warnings"])
        )

    def test_ut_dr_02_03_concrete_not_evaluated_cause_stays_in_checks(self) -> None:
        """UT-DR-02.03: ``not evaluated: <cause>`` that is not ``<check> failed`` is a failure."""
        plugin = _plugin_with_checks(
            [{"name": "store", "ok": False, "detail": "not evaluated: TCC denied"}]
        )
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(
            "--failures", entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        self.assertEqual(payload["checks"], [])
        section = payload["plugins"][0]
        self.assertEqual(
            section["checks"],
            [{"name": "store", "ok": False, "detail": "not evaluated: TCC denied"}],
        )
        self.assertEqual(section["not_evaluated"], [])
        self.assertEqual(payload["warnings"], [])

    def test_ut_dr_02_04_exit_zero_and_ok_true_in_every_case(self) -> None:
        """UT-DR-02.04: a failing check never changes the exit code nor ``ok``."""
        cases = {
            "driver": [FakeEntryPoint("bad", plugin=plugin_class(driver="bad", plugin_api=2))],
            "open": [FakeEntryPoint("bad", plugin=_factory("bad", raises=RuntimeError("boom")))],
            "checks": [
                FakeEntryPoint(
                    "bad",
                    plugin=_configured_plugin(driver="bad", failures={"doctor_checks": RuntimeError("x")}),
                )
            ],
        }
        self.write_config('[scope."bad:Graph (user@example.com)"]\n')
        for label, entries in cases.items():
            with self.subTest(case=label):
                code, payload = self.run_json("doctor", "--json", "--failures", entries=entries)
                self.assertEqual(code, 0)
                self.assertIs(payload["ok"], True)
        self.write_config("{broken")
        code, payload = self.run_json("doctor", "--json", "--failures")
        self.assertEqual(code, 0)
        self.assertIs(payload["ok"], True)


# UT-DR-03 — --failures in the text report


class FailuresTextTests(_DoctorCase):
    """UT-DR-03: the filtered human report."""

    def test_ut_dr_03_01_all_passed_text(self) -> None:
        """UT-DR-03.01: title, Generated at, Checks: and ``all checks passed``."""
        text = self.run_text("--failures")
        self.assertIn("mailquery doctor - environment and read-only diagnosis", text)
        self.assertIn("Generated at: ", text)
        self.assertIn("Checks:", text)
        self.assertIn("all checks passed", text)
        self.assertNotIn("[ok]", text)
        self.assertNotIn("Plugins:", text)

    def test_ut_dr_03_02_failures_text_shows_rows_and_not_evaluated(self) -> None:
        """UT-DR-03.02: a failing plugin row and its not evaluated line, no passing rows."""
        self.write_config('[scope."bad:Graph (user@example.com)"]\n')
        text = self.run_text(
            "--failures",
            entries=[FakeEntryPoint("bad", plugin=_incompatible_plugin("bad"))],
        )
        flat = " ".join(text.split())
        self.assertIn("[FAIL] plugin", flat)
        self.assertIn("E_PLUGIN_INCOMPATIBLE", flat)
        self.assertIn("not evaluated: config", flat)
        self.assertIn("Plugins:", text)
        self.assertIn("W_PLUGIN_UNAVAILABLE", flat)
        self.assertNotIn("[ok]", text)
        self.assertNotIn("Checks:", text)

    def test_ut_dr_03_03_top_level_failure_text_rows(self) -> None:
        """UT-DR-03.03: a failing top-level check is shown with its code only."""
        (self.home / "state.json").write_text("{broken", encoding="utf-8")
        text = self.run_text("--failures")
        flat = " ".join(text.split())
        self.assertIn("Checks:", text)
        self.assertIn("[FAIL] state", flat)
        self.assertIn("E_STATE_CORRUPT", flat)
        self.assertNotIn("[ok]", text)
        self.assertNotIn("Plugins:", text)


# UT-DR-04 — doctor without --failures


class WithoutFailuresTests(_DoctorCase):
    """UT-DR-04: the full report only gains ``plugins`` and the diagnosis title."""

    def test_ut_dr_04_01_full_json_and_text_keep_the_previous_contract(self) -> None:
        """UT-DR-04.01: six common checks, ``plugins: []`` and the Result line."""
        payload = self.run_doctor_json()
        self.assertEqual(
            list(payload),
            ["ok", "command", "generated_at", "version", "checks", "plugins", "warnings"],
        )
        self.assertEqual(payload["plugins"], [])
        self.assertEqual([check["name"] for check in payload["checks"]], _COMMON_CHECKS)
        self.assertTrue(all(check["ok"] for check in payload["checks"]))
        self.assertNotIn("not_evaluated", payload)
        text = self.run_text()
        self.assertIn("mailquery doctor - environment and read-only diagnosis", text)
        self.assertNotIn("Plugins:", text)
        self.assertIn("Result: 6/6 checks passed", text)


# UT-DR-05 — the plugins section


class PluginSectionTests(_DoctorCase):
    """UT-DR-05: declared plugins, their checks and their own config resolution."""

    def test_ut_dr_05_01_valid_checks_then_the_plugin_config(self) -> None:
        """UT-DR-05.01: the plugin's checks stay unchanged and ``config`` resolves its blocks."""
        plugin = _plugin_with_checks(
            [
                {"name": "profile", "ok": True, "detail": "profile found"},
                {"name": "login", "ok": False, "detail": "login rejected"},
            ]
        )
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        self.assertEqual(len(payload["plugins"]), 1)
        section = payload["plugins"][0]
        self.assertEqual(list(section), ["driver", "checks"])
        self.assertEqual(section["driver"], PLUGIN_DRIVER)
        self.assertEqual(
            section["checks"],
            [
                {"name": "profile", "ok": True, "detail": "profile found"},
                {"name": "login", "ok": False, "detail": "login rejected"},
                {
                    "name": "config",
                    "ok": True,
                    "detail": (
                        f"{_PLUGIN_KEY} → {PLUGIN_ACCOUNT_LABEL} "
                        f"({PLUGIN_ACCOUNT_UUID}): INBOX, Archive"
                    ),
                },
            ],
        )

    def test_ut_dr_05_02_unresolved_block_fails_the_plugin_config(self) -> None:
        """UT-DR-05.02: an unknown account ⇒ ``<key>: <code>: <message> (hint: …)``."""
        plugin = _configured_plugin()
        key = f"{PLUGIN_DRIVER}:No Such Account"
        self.write_config(f'[scope."{key}"]\n')
        payload = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        config = next(
            check
            for check in payload["plugins"][0]["checks"]
            if check["name"] == "config"
        )
        self.assertFalse(config["ok"], config)
        self.assertTrue(config["detail"].startswith(f"{key}: E_CONFIG_ACCOUNT_UNKNOWN: "))
        self.assertIn("(hint: ", config["detail"])
        self.assertEqual(payload["warnings"], [])

    def test_ut_dr_05_03_top_level_checks_do_not_list_plugin_blocks(self) -> None:
        """UT-DR-05.03: top-level checks list the plugin metadata and the block count."""
        base = self.by_name(self.run_doctor_json())
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin())]
        )
        checks = self.by_name(payload)
        self.assertEqual(list(checks), _COMMON_CHECKS)
        for name, check in base.items():
            if name in ("driver", "config"):
                continue
            with self.subTest(check=name):
                self.assertEqual(checks[name], check)
        self.assertIn("graph (api=1;", checks["driver"]["detail"])
        self.assertEqual(
            checks["config"],
            {
                "name": "config",
                "ok": True,
                "detail": "1 account block(s) declared for driver(s): graph",
            },
        )

    def test_ut_dr_05_04_several_plugins_follow_their_first_block(self) -> None:
        """UT-DR-05.04: one section per plugin, in the order of its first block."""
        self.write_config(
            f'[scope."beta:{PLUGIN_ACCOUNT_LABEL}"]\n[scope."alpha:{PLUGIN_ACCOUNT_LABEL}"]\n'
        )
        payload = self.run_doctor_json(
            entries=[
                FakeEntryPoint("alpha", plugin=plugin_class(driver="alpha")),
                FakeEntryPoint("beta", plugin=plugin_class(driver="beta")),
            ]
        )
        self.assertEqual([s["driver"] for s in payload["plugins"]], ["beta", "alpha"])

    def test_ut_dr_05_05_close_failure_does_not_change_the_report(self) -> None:
        """UT-DR-05.05: a raising ``close()`` keeps the report and exits 0."""
        self.write_config(_PLUGIN_CONFIG)
        clean = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin())]
        )
        broken = _configured_plugin()
        broken.close = mock.Mock(side_effect=RuntimeError("close failed"))
        payload = self.run_doctor_json(entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=broken)])
        for key in ("checks", "plugins", "warnings"):
            self.assertEqual(payload[key], clean[key])

# UT-DR-06 — a plugin that does not pass driver or cannot be opened


class PluginDriverFailureTests(_DoctorCase):
    """UT-DR-06: a plugin that never runs is reported with a failing plugin check."""

    def test_ut_dr_06_01_driver_failure_skips_doctor_checks(self) -> None:
        """UT-DR-06.01: incompatible metadata ⇒ plugin false and config not evaluated."""
        def fail_if_called() -> list[dict]:
            raise AssertionError("doctor_checks must not be called")

        plugin = plugin_class(plugin_api=2, doctor_checks=staticmethod(fail_if_called))
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        section = payload["plugins"][0]
        self.assertEqual(section["driver"], PLUGIN_DRIVER)
        self.assertEqual(
            [check["name"] for check in section["checks"]],
            ["plugin", "config"],
        )
        self.assertFalse(section["checks"][0]["ok"])
        self.assertIn("E_PLUGIN_INCOMPATIBLE", section["checks"][0]["detail"])
        self.assertEqual(
            section["checks"][1],
            {"name": "config", "ok": False, "detail": "not evaluated: driver failed"},
        )
        self.assertIn("E_PLUGIN_INCOMPATIBLE", self.by_name(payload)["driver"]["detail"])
        self.assertTrue(
            any("W_PLUGIN_UNAVAILABLE" in warning for warning in payload["warnings"])
        )

    def test_ut_dr_06_02_open_failure_is_a_plugin_check(self) -> None:
        """UT-DR-06.02: a constructor that fails ⇒ ``plugin`` false, then ``config``."""
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(
            entries=[
                FakeEntryPoint(
                    PLUGIN_DRIVER, plugin=_factory(PLUGIN_DRIVER, raises=RuntimeError("boom"))
                )
            ]
        )
        checks = payload["plugins"][0]["checks"]
        self.assertEqual([check["name"] for check in checks], ["plugin", "config"])
        self.assertFalse(checks[0]["ok"])
        self.assertTrue(checks[0]["detail"].startswith("E_PLUGIN_INCOMPATIBLE: "))
        self.assertIn("failed to start", checks[0]["detail"])
        self.assertEqual(checks[1]["detail"], "not evaluated: plugin failed")
        self.assertIs(payload["ok"], True)


# UT-DR-07 — invalid or hung doctor_checks()


_INVALID_DOCTOR_CHECKS = {
    "not a list": {"name": "profile", "ok": True, "detail": ""},
    "item not a dict": ["profile"],
    "missing detail": [{"name": "profile", "ok": True}],
    "ok not a boolean": [{"name": "profile", "ok": "yes", "detail": ""}],
    "detail not text": [{"name": "profile", "ok": True, "detail": 1}],
    "repeated name": [
        {"name": "profile", "ok": True, "detail": ""},
        {"name": "profile", "ok": True, "detail": ""},
    ],
    "reserved config": [{"name": "config", "ok": True, "detail": ""}],
    "reserved plugin": [{"name": "plugin", "ok": True, "detail": ""}],
    "newline in detail": [{"name": "profile", "ok": True, "detail": "a\nb"}],
    "carriage return in detail": [{"name": "profile", "ok": True, "detail": "a\r"}],
}


class InvalidDoctorChecksTests(_DoctorCase):
    """UT-DR-07: exceptions, invalid returns, timeouts and failing config calls."""

    def setUp(self) -> None:
        super().setUp()
        self.write_config(_PLUGIN_CONFIG)

    def test_ut_dr_07_01_exception_is_a_plugin_failure(self) -> None:
        """UT-DR-07.01: a raising ``doctor_checks()`` ⇒ ``plugin`` false, then ``config``."""
        plugin = _configured_plugin(failures={"doctor_checks": RuntimeError("boom")})
        payload = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        checks = payload["plugins"][0]["checks"]
        self.assertEqual([check["name"] for check in checks], ["plugin", "config"])
        self.assertFalse(checks[0]["ok"])
        self.assertTrue(checks[0]["detail"].startswith("E_PLUGIN_FAILED: "))
        self.assertTrue(checks[1]["ok"], checks[1])
        self.assertEqual(
            doctor_mod._plugin_failure_detail("graph", RuntimeError("boom")),
            "E_PLUGIN_FAILED: RuntimeError: boom",
        )
        self.assertTrue(
            any("W_PLUGIN_UNAVAILABLE: graph [E_PLUGIN_FAILED]:" in w for w in payload["warnings"])
        )

    def test_ut_dr_07_02_invalid_returns_are_plugin_failures(self) -> None:
        """UT-DR-07.02: every invalid shape ⇒ ``plugin`` false with ``E_PLUGIN_FAILED``."""
        for label, value in _INVALID_DOCTOR_CHECKS.items():
            with self.subTest(case=label):
                plugin = _configured_plugin(results={"doctor_checks": value})
                payload = self.run_doctor_json(
                    entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
                )
                checks = payload["plugins"][0]["checks"]
                self.assertEqual(checks[0]["name"], "plugin", checks)
                self.assertFalse(checks[0]["ok"])
                self.assertIn("returned an invalid result for doctor_checks", checks[0]["detail"])
                self.assertEqual(checks[-1]["name"], "config")

    def test_ut_dr_07_03_timeout_is_a_plugin_failure(self) -> None:
        """UT-DR-07.03: an unanswered ``doctor_checks()`` ⇒ the fixed timeout text."""
        plugin = _configured_plugin(delays={"doctor_checks": 0.3})
        with mock.patch("mailquery.plugins.api.METADATA_TIMEOUT_SECONDS", 0.05):
            payload = self.run_doctor_json(
                entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
            )
        plugin_check = payload["plugins"][0]["checks"][0]
        self.assertEqual(plugin_check["name"], "plugin")
        self.assertFalse(plugin_check["ok"])
        self.assertEqual(
            plugin_check["detail"],
            "timeout after 30 s: plugin 'graph' did not respond",
        )
        self.assertEqual(len(payload["checks"]), 6)
        self.assertTrue(all(check["ok"] for check in payload["checks"]))
        self.assertTrue(
            any("W_PLUGIN_UNAVAILABLE: graph [E_CLIENT_TIMEOUT]:" in w for w in payload["warnings"])
        )

    def test_ut_dr_07_04_failing_account_calls_fail_the_plugin_config(self) -> None:
        """UT-DR-07.04: ``accounts()``/``resolve_mailbox()`` errors use the native config format."""
        key = _PLUGIN_KEY
        cases = {
            "accounts exception": _configured_plugin(
                failures={"accounts": RuntimeError("boom")}
            ),
            "resolve exception": _configured_plugin(
                failures={"resolve_mailbox": RuntimeError("boom")}
            ),
        }
        for label, plugin in cases.items():
            with self.subTest(case=label):
                payload = self.run_doctor_json(
                    entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
                )
                config = next(
                    check
                    for check in payload["plugins"][0]["checks"]
                    if check["name"] == "config"
                )
                self.assertFalse(config["ok"], config)
                self.assertTrue(
                    config["detail"].startswith(f"{key}: E_PLUGIN_FAILED: "),
                    config["detail"],
                )
                self.assertIn("(hint: ", config["detail"])
        plugin = _configured_plugin(delays={"accounts": 0.3})
        with mock.patch("mailquery.plugins.api.METADATA_TIMEOUT_SECONDS", 0.05):
            payload = self.run_doctor_json(
                entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
            )
        config = next(
            check
            for check in payload["plugins"][0]["checks"]
            if check["name"] == "config"
        )
        self.assertFalse(config["ok"], config)
        self.assertTrue(
            config["detail"].startswith(f"{key}: E_CLIENT_TIMEOUT: "), config["detail"]
        )
        self.assertIn("(hint: ", config["detail"])

        malformed = _configured_plugin(accounts=[{"unexpected": "row"}])
        payload = self.run_doctor_json(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=malformed)]
        )
        config = next(
            check
            for check in payload["plugins"][0]["checks"]
            if check["name"] == "config"
        )
        self.assertFalse(config["ok"], config)
        self.assertTrue(
            config["detail"].startswith(f"{key}: KeyError: "), config["detail"]
        )

        with mock.patch.object(
            doctor_mod, "wrap_driver", side_effect=RuntimeError("boom")
        ):
            payload = self.run_doctor_json(
                entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin())]
            )
        config = next(
            check
            for check in payload["plugins"][0]["checks"]
            if check["name"] == "config"
        )
        self.assertFalse(config["ok"], config)
        self.assertEqual(config["detail"], "RuntimeError: boom")


# UT-DR-08 — text and Result:


class PluginTextTests(_DoctorCase):
    """UT-DR-08: the Plugins: section and the Result line."""

    def _plugin(self) -> FakePluginBackend:
        return _plugin_with_checks(
            [
                {"name": "profile", "ok": True, "detail": "profile found"},
                {"name": "login", "ok": False, "detail": "login rejected"},
            ]
        )

    def test_ut_dr_08_01_text_shows_plugins_and_their_rows(self) -> None:
        """UT-DR-08.01: ``Plugins:``, the driver and its rows in the Checks: format."""
        self.write_config(_PLUGIN_CONFIG)
        text = self.run_text(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=self._plugin())]
        )
        self.assertIn("Plugins:", text)
        self.assertIn(f"  {PLUGIN_DRIVER}", text)
        self.assertIn("[FAIL] login", text)
        self.assertIn("[ok]", text)
        self.assertIn("INBOX, Archive", text)
        for line in text.splitlines():
            self.assertLessEqual(len(line), 100, f"doctor line too long: {line!r}")

    def test_ut_dr_08_02_result_counts_plugin_checks(self) -> None:
        """UT-DR-08.02: ``Result:`` adds the plugin checks to the top-level ones."""
        self.write_config(_PLUGIN_CONFIG)
        text = self.run_text(
            entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=self._plugin())]
        )
        self.assertIn("Result: 8/9 checks passed (1 failed)", text)


# UT-DR-09 — --failures with plugins


class FailuresWithPluginsTests(_DoctorCase):
    """UT-DR-09: plugin sections are filtered like the top-level checks."""

    def test_ut_dr_09_01_only_failing_plugins_are_listed(self) -> None:
        """UT-DR-09.01: a failing plugin and a not evaluated one stay; a healthy one goes."""
        failing = plugin_class(
            driver="alpha",
            doctor_checks=lambda self: [
                {"name": "login", "ok": False, "detail": "login rejected"}
            ],
        )
        healthy = plugin_class(
            driver="beta",
            doctor_checks=lambda self: [
                {"name": "login", "ok": True, "detail": "login fine"}
            ],
        )
        unopenable = _factory("gamma", raises=RuntimeError("boom"))
        config = (
            f'[scope."alpha:{PLUGIN_ACCOUNT_LABEL}"]\n'
            f'[scope."beta:{PLUGIN_ACCOUNT_LABEL}"]\n'
            f'[scope."gamma:{PLUGIN_ACCOUNT_LABEL}"]\n'
        )
        self.write_config(config)
        entries = [
            FakeEntryPoint("alpha", plugin=failing),
            FakeEntryPoint("beta", plugin=healthy),
            FakeEntryPoint("gamma", plugin=unopenable),
        ]
        payload = self.run_doctor_json("--failures", entries=entries)
        self.assertEqual(payload["checks"], [])
        self.assertEqual(payload["not_evaluated"], [])
        self.assertEqual(
            [section["driver"] for section in payload["plugins"]],
            ["alpha", "gamma"],
        )
        text = self.run_text("--failures", entries=entries)
        flat = " ".join(text.split())
        self.assertIn("Plugins:", text)
        self.assertIn("[FAIL] login", flat)
        self.assertIn("not evaluated: config", flat)
        alpha, gamma = payload["plugins"]
        self.assertEqual(
            alpha["checks"],
            [{"name": "login", "ok": False, "detail": "login rejected"}],
        )
        self.assertEqual(alpha["not_evaluated"], [])
        self.assertEqual([check["name"] for check in gamma["checks"]], ["plugin"])
        self.assertFalse(gamma["checks"][0]["ok"])
        self.assertEqual(gamma["not_evaluated"], ["config"])
        self.assertTrue(
            any("W_PLUGIN_UNAVAILABLE: gamma" in warning for warning in payload["warnings"])
        )

    def test_ut_dr_09_02_only_the_plugin_fails(self) -> None:
        """UT-DR-09.02: a failing plugin hides Checks: in text and empties checks/not_evaluated."""
        plugin = _plugin_with_checks(
            [{"name": "login", "ok": False, "detail": "login rejected"}]
        )
        self.write_config(_PLUGIN_CONFIG)
        entries = [FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        text = self.run_text("--failures", entries=entries)
        self.assertIn("Plugins:", text)
        self.assertNotIn("Checks:", text)
        self.assertNotIn("[ok]", text)
        payload = self.run_doctor_json("--failures", entries=entries)
        self.assertEqual(payload["checks"], [])
        self.assertEqual(payload["not_evaluated"], [])
        self.assertEqual([section["driver"] for section in payload["plugins"]], ["graph"])
        self.assertEqual(
            payload["plugins"][0]["checks"],
            [{"name": "login", "ok": False, "detail": "login rejected"}],
        )
        self.assertEqual(payload["plugins"][0]["not_evaluated"], [])

    def test_ut_dr_09_03_nothing_fails_with_a_plugin(self) -> None:
        """UT-DR-09.03: a healthy plugin leaves ``plugins: []`` and ``all checks passed``."""
        self.write_config(_PLUGIN_CONFIG)
        entries = [FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin())]
        text = self.run_text("--failures", entries=entries)
        self.assertIn("all checks passed", text)
        self.assertNotIn("Plugins:", text)
        payload = self.run_doctor_json("--failures", entries=entries)
        self.assertEqual(payload["checks"], [])
        self.assertEqual(payload["not_evaluated"], [])
        self.assertEqual(payload["plugins"], [])

# UT-DR-11 — unified doctor: common checks, every declared plugin, warnings


class UnifiedDoctorTests(_DoctorCase):
    """UT-DR-11: no native backend section; plugins are evaluated uniformly."""

    def setUp(self) -> None:
        super().setUp()
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)

    def _real_entries(self) -> list[FakeEntryPoint]:
        fx = self.fx
        fake_outlook = fk.SCENARIOS["default"]()

        def apple_factory(context):
            return AppleMailBackend(
                context, mail_root=fx.mail_root, accounts_db=fx.accounts_db
            )
        _metadata(apple_factory, "apple_mail", AppleMailBackend.capabilities, "numeric")

        def outlook_factory(context):
            return OutlookBackend(
                context,
                outlook_app=fake_outlook,
                registry=fake_outlook.registry,
                security_center=fake_outlook.security_center,
                pywin32=True,
            )
        _metadata(outlook_factory, "outlook", OutlookBackend.capabilities, "text")
        return [
            FakeEntryPoint("apple_mail", plugin=apple_factory, version="3.0.0"),
            FakeEntryPoint("outlook", plugin=outlook_factory, version="3.0.0"),
        ]

    def test_ut_dr_11_01_checks_are_only_the_common_core_checks(self) -> None:
        """UT-DR-11.01 P: ``checks[]`` holds only python, home, driver, config, state, lock."""
        entries = [*self._real_entries(), FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin())]
        config = (
            '[scope."apple_mail:iCloud (fixture@icloud.com)"]\n'
            '[scope."outlook:Exchange (ana.perez@example.com)"]\n'
            f'[scope."{_PLUGIN_KEY}"]\n'
        )
        self.write_config(config)
        payload = self.run_doctor_json(entries=entries)
        self.assertEqual([check["name"] for check in payload["checks"]], _COMMON_CHECKS)
        self.assertTrue(all(check["ok"] for check in payload["checks"]))
        for removed in (
            "store", "envelope_index", "schema", "readonly_strategy",
            "accounts_db", "outlook", "pywin32", "stores",
        ):
            self.assertNotIn(removed, [check["name"] for check in payload["checks"]])

    def test_ut_dr_11_02_every_declared_plugin_is_uniform_in_plugins(self) -> None:
        """UT-DR-11.02 P: apple_mail, outlook and an external plugin share the section format."""
        entries = [
            *self._real_entries(),
            FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin()),
        ]
        config = (
            '[scope."apple_mail:iCloud (fixture@icloud.com)"]\n'
            '[scope."outlook:Exchange (ana.perez@example.com)"]\n'
            f'[scope."{_PLUGIN_KEY}"]\n'
        )
        self.write_config(config)
        payload = self.run_doctor_json(entries=entries)
        drivers = [section["driver"] for section in payload["plugins"]]
        self.assertEqual(drivers, ["apple_mail", "outlook", "graph"])
        for section in payload["plugins"]:
            self.assertEqual(list(section), ["driver", "checks"])
            config_check = section["checks"][-1]
            self.assertEqual(config_check["name"], "config")
            self.assertTrue(config_check["ok"], config_check)
            self.assertIn("INBOX", config_check["detail"])
        apple = payload["plugins"][0]["checks"]
        self.assertIn("store", [check["name"] for check in apple])
        outlook = payload["plugins"][1]["checks"]
        self.assertIn("pywin32", [check["name"] for check in outlook])
        self.assertFalse(
            any("W_PLUGIN_UNAVAILABLE" in warning for warning in payload["warnings"])
        )

    def test_ut_dr_11_03_incompatible_plugin_warns_and_stays_in_plugins(self) -> None:
        """UT-DR-11.03 N: failed or incompatible plugin ⇒ ok:false check and W_PLUGIN_UNAVAILABLE."""
        self.write_config(
            f'[scope."bad:{PLUGIN_ACCOUNT_LABEL}"]\n'
            f'[scope."{_PLUGIN_KEY}"]\n'
        )
        entries = [
            _incompatible_entry("bad"),
            FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin()),
        ]
        payload = self.run_doctor_json(entries=entries)
        self.assertEqual([check["name"] for check in payload["checks"]], _COMMON_CHECKS)
        bad, healthy = payload["plugins"]
        self.assertEqual(bad["driver"], "bad")
        self.assertFalse(bad["checks"][0]["ok"])
        self.assertEqual(bad["checks"][0]["name"], "plugin")
        self.assertEqual(
            bad["checks"][1],
            {"name": "config", "ok": False, "detail": "not evaluated: plugin failed"},
        )
        self.assertEqual(healthy["driver"], "graph")
        self.assertTrue(all(check["ok"] for check in healthy["checks"]))
        warning = "W_PLUGIN_UNAVAILABLE: bad [E_PLUGIN_INCOMPATIBLE|E_TEST_OS]: "
        self.assertTrue(
            any(w.startswith(warning) for w in payload["warnings"]),
            payload["warnings"],
        )
        text = self.run_text(entries=entries)
        flat = " ".join(text.split())
        self.assertIn("[FAIL] plugin", flat)
        self.assertIn("W_PLUGIN_UNAVAILABLE: bad", flat)
        self.assertIn("Plugins:", text)

    def test_ut_dr_11_04_without_scope_no_plugin_is_opened(self) -> None:
        """UT-DR-11.04 P: no config.toml or no ``[scope]`` ⇒ ``plugins: []`` with no load."""
        points = [
            FakeEntryPoint("apple_mail", plugin=_factory("apple_mail"), import_error=RuntimeError("no")),
            FakeEntryPoint("outlook", plugin=_factory("outlook"), import_error=RuntimeError("no")),
            _incompatible_entry("bad"),
        ]
        payload = self.run_doctor_json(entries=points)
        self.assertEqual(payload["plugins"], [])
        self.assertEqual([check["name"] for check in payload["checks"]], _COMMON_CHECKS)
        self.assertEqual([point.load_calls for point in points], [0, 0, 0])
        self.write_config('[runtime.logging]\nlevel = "info"\n')
        payload = self.run_doctor_json(entries=points)
        self.assertEqual(payload["plugins"], [])
        self.assertEqual([point.load_calls for point in points], [0, 0, 0])

    def test_ut_dr_11_05_undeclared_plugin_is_not_loaded(self) -> None:
        """UT-DR-11.05 P: doctor loads only declared plugins (AC-189)."""
        self.write_config(_PLUGIN_CONFIG)
        declared = FakeEntryPoint(PLUGIN_DRIVER, plugin=_configured_plugin())
        unused = FakeEntryPoint(
            "unused", plugin=_factory("unused"), import_error=RuntimeError("must not import")
        )
        payload = self.run_doctor_json(entries=[declared, unused])
        self.assertEqual([section["driver"] for section in payload["plugins"]], ["graph"])
        self.assertGreater(declared.load_calls, 0)
        self.assertEqual(unused.load_calls, 0)

    def test_ut_dr_11_06_plugin_context_services_reach_doctor(self) -> None:
        """UT-DR-11.06 P: the plugin gets a full context and its warnings reach the report."""
        seen: dict[str, object] = {}

        def setup(instance) -> None:
            seen["context"] = instance.context
            instance.context.emit_warning("W_TEST_NOTE", "session warning")

        factory = _factory(PLUGIN_DRIVER, setup=setup)
        self.write_config(_PLUGIN_CONFIG)
        payload = self.run_doctor_json(entries=[FakeEntryPoint(PLUGIN_DRIVER, plugin=factory)])
        context = seen["context"]
        self.assertEqual(context.driver, PLUGIN_DRIVER)
        self.assertEqual(context.home, self.home)
        self.assertEqual(context.tmp_dir, self.home / "tmp" / f"plugin-{PLUGIN_DRIVER}")
        self.assertIsNotNone(context.native_ids)
        self.assertTrue(callable(context.short_id))
        self.assertTrue(callable(context.emit_warning))
        self.assertTrue(callable(context.log_event))
        self.assertTrue(callable(context.abort_on_timeout))
        self.assertIn("W_TEST_NOTE: session warning", payload["warnings"])


# DOC-12 — diagnosis instead of preflight


def _help_text(argv: list[str]) -> str:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
        code = cli_mod.main(list(argv))
    assert code == 0, f"{argv} exited {code}"
    return stdout.getvalue()


class DiagnosisDocumentationTests(unittest.TestCase):
    """DOC-12: help, skill and READMEs present ``doctor`` as diagnosis."""

    def test_doc_12_01_help_describes_failures_and_diagnosis(self) -> None:
        """DOC-12.01: ``doctor --help`` has ``--failures``; the root help says diagnosis."""
        doctor_help = _help_text(["doctor", "--help"])
        self.assertIn("--failures", doctor_help)
        self.assertIn("mailquery doctor --json --failures", doctor_help)
        root_help = _help_text(["--help"])
        self.assertIn("environment and read-only diagnosis", root_help)
        self.assertNotIn("read-only preflight", root_help)

    def test_doc_12_02_no_preflight_wording(self) -> None:
        """DOC-12.02: no document keeps the preflight rule or preflight wording."""
        documents = {
            "skill": _read(_SKILL_FILE), "README.md": _read(_README_EN),
            "README.es.md": _read(_README_ES),
            "root help": _help_text(["--help"]),
        }
        forbidden = (
            "Preflight once per session", "# 1. preflight", "read-only preflight",
            "before each use", "antes de cada uso",
        )
        for label, text in documents.items():
            for marker in forbidden:
                with self.subTest(document=label, marker=marker):
                    self.assertNotIn(marker, text)
        skill = documents["skill"]
        self.assertNotIn("preflight", skill.casefold())

    def test_doc_12_03_skill_diagnoses_from_errors(self) -> None:
        """DOC-12.03: the skill points to ``doctor --json --failures`` and starts with a search."""
        skill = _read(_SKILL_FILE)
        self.assertIn("mailquery doctor --json --failures", skill)
        self.assertIn("after an exit 3 or 6", skill)
        self.assertIn("mailboxes", skill)
        self.assertIn("config.toml", skill)
        self.assertIn("`search` returns 0", skill)
        code = skill.split("## Examples", 1)[1].split("```bash", 1)[1]
        first = next(line for line in code.splitlines() if line.strip())
        self.assertTrue(first.startswith("mailquery search"), first)

    def test_doc_12_04_readmes_describe_doctor_as_verification_and_diagnosis(self) -> None:
        """DOC-12.04: both READMEs document --failures, plugins and the diagnosis use."""
        for label, path in (("README.md", _README_EN), ("README.es.md", _README_ES)):
            text, lowered = _read(path), _read(path).lower()
            with self.subTest(document=label):
                self.assertIn("### `mailquery doctor [--json] [--failures]`", text)
                self.assertTrue(
                    "after installing" in lowered or "tras instalar" in lowered,
                    "doctor must be documented as verification after install/upgrade",
                )
                self.assertIn("--failures", text)
                self.assertIn("Plugins:", text)
                self.assertIn("plugins[]", text)


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
