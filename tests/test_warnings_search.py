"""Tests for ``W_COSTLY_SCAN`` in every ``search`` variant.

Covers UT-SR-30.01 to UT-SR-30.14 (RF-99, RF-100, AC-140, AC-141, AC-142, AC-144) over the external
plugin double and the Outlook double. Every run uses a temporary home: the real
mailbox and the real ``~/.mailquery`` are never read or written.
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import search
from mailquery.backends.registry import BackendRegistry
from mailquery.config import load_config
from mailquery.plugins import PLUGIN_API
from mailquery.warnings import (
    COSTLY_SCAN_MIN_DURATION_MS,
    COSTLY_SCAN_MIN_READS,
    W_COSTLY_SCAN,
    warning_code,
)
from mailquery_plugins.outlook import OutlookBackend
from tests.fakes import outlook as fk
from tests.fakes.plugin import (
    ACCOUNT_LABEL,
    DEFAULT_ROWS,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
)
from tests.fixtures.make_fixtures import write_config

BASE = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
PLUGIN_CONFIG = f'[scope."{DRIVER}:{ACCOUNT_LABEL}"]\n'
SEARCH_CONFIG = '[commands.search]\nmax_age = "none"\n\n' + PLUGIN_CONFIG
OUTLOOK_CONFIG = (
    '[commands.search]\nmax_age = "none"\n\n'
    '[scope."outlook:ana.perez@example.com"]\n'
)
PLUGIN_UID = f"{DRIVER}:B"


def _row(
    native_id: str,
    *,
    body_text: str = "needle",
    warnings: tuple[str, ...] = (),
    minutes_ago: int = 0,
) -> dict:
    """One plugin row relative to the fixed ``BASE`` clock."""
    date = float(BASE.timestamp()) - minutes_ago * 60
    row = dict(DEFAULT_ROWS[0])
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": f"Message {native_id}",
            "sender_name": "Plugin Sender",
            "sender_address": "plugin@example.com",
            "date_sent": date,
            "date_received": date,
            "has_attachments": False,
            "body_text": body_text,
            "warnings": list(warnings),
        }
    )
    return row


def _rows(count: int, **overrides) -> list[dict]:
    return [
        _row(f"row-{index:03d}", minutes_ago=index, **overrides)
        for index in range(count)
    ]


@contextlib.contextmanager
def _clock(duration_ms: int):
    """Fake ``perf_counter`` where the first call starts and the rest finish."""
    start = 1000.0
    finish = start + duration_ms / 1000.0
    calls = {"count": 0}

    def fake() -> float:
        calls["count"] += 1
        return start if calls["count"] == 1 else finish

    with mock.patch.object(search.time, "perf_counter", side_effect=fake):
        yield


def _costly_warning(scan: dict) -> str:
    seconds = f"{round(scan['duration_ms'] / 1000, 1):.1f}"
    return W_COSTLY_SCAN.format(messages_read=scan["messages_read"], seconds=seconds)


def _codes(warnings) -> list[str]:
    return [warning_code(warning) for warning in warnings]


class _PluginCase(unittest.TestCase):
    """Temporary home that declares the plugin account."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        write_config(self.home, SEARCH_CONFIG)
        self.addCleanup(cli_mod.close_logging_handlers)

    def registry(self, plugin: FakePluginBackend):
        return cli_mod.BackendRegistry(
            entry_points=[
                *internal_entry_points(),
                FakeEntryPoint(DRIVER, plugin=plugin),
            ],
        )

    def config(self, plugin=None):
        registry = self.registry(plugin) if plugin is not None else None
        return load_config(self.home, registry=registry)

    def plugin(self, rows=(), **kwargs) -> FakePluginBackend:
        return FakePluginBackend(rows=list(rows), **kwargs)

    def run_core(
        self,
        plugin: FakePluginBackend,
        *,
        config=None,
        fields=None,
        group_by=None,
        count: bool = False,
        max_bytes: int | None = None,
        **filters,
    ) -> dict:
        return search.run_search(
            self.config(plugin) if config is None else config,
            search.Filters(**filters),
            registry=self.registry(plugin),
            fields=fields,
            group_by=group_by,
            count=count,
            max_bytes=max_bytes,
        )

    def run_cli(self, *argv: str, plugin: FakePluginBackend | None = None):
        stdout, stderr = io.StringIO(), io.StringIO()
        registry = self.registry(plugin) if plugin is not None else None
        patcher = (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry)
            if plugin is not None
            else contextlib.nullcontext()
        )
        with patcher, contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, (json.loads(raw) if raw.strip() else None), stderr.getvalue()


class CostlyScanThresholdTests(_PluginCase):
    """UT-SR-30.01 to UT-SR-30.05: trigger, format, position and negatives."""

    def test_ut_sr_30_01_plain_text_scan_at_the_reads_threshold(self) -> None:
        """UT-SR-30.01: 150 reads warn; 149 reads below the duration do not."""
        plugin = self.plugin(_rows(COSTLY_SCAN_MIN_READS))
        config = self.config(plugin)
        with _clock(COSTLY_SCAN_MIN_DURATION_MS - 1):
            payload = self.run_core(
                plugin, config=config, text=("needle",), limit=search.SEARCH_MAX_LIMIT
            )
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertEqual(payload["scan"]["messages_read"], COSTLY_SCAN_MIN_READS)
        self.assertEqual(payload["warnings"], [_costly_warning(payload["scan"])])

        below = self.plugin(_rows(COSTLY_SCAN_MIN_READS - 1))
        below_config = self.config(below)
        with _clock(COSTLY_SCAN_MIN_DURATION_MS - 1):
            payload = self.run_core(
                below, config=below_config, text=("needle",), limit=search.SEARCH_MAX_LIMIT
            )
        self.assertEqual(payload["scan"]["messages_read"], COSTLY_SCAN_MIN_READS - 1)
        self.assertNotIn("W_COSTLY_SCAN", _codes(payload["warnings"]))

    def test_ut_sr_30_02_duration_threshold_and_rounding(self) -> None:
        """UT-SR-30.02: 3000 ms warns with one decimal; 2999 ms does not."""
        plugin = self.plugin(_rows(2))
        config = self.config(plugin)
        with _clock(COSTLY_SCAN_MIN_DURATION_MS):
            payload = self.run_core(plugin, config=config, text=("needle",))
        self.assertEqual(payload["scan"]["duration_ms"], COSTLY_SCAN_MIN_DURATION_MS)
        self.assertEqual(
            payload["warnings"],
            [
                "W_COSTLY_SCAN: read 2 bodies in 3.0 s; filter these results or "
                "use show UID instead of rescanning"
            ],
        )

        with _clock(12_884):
            rounded = self.run_core(plugin, config=config, text=("needle",))
        self.assertIn("in 12.9 s", rounded["warnings"][0])

        with _clock(COSTLY_SCAN_MIN_DURATION_MS - 1):
            payload = self.run_core(plugin, config=config, text=("needle",))
        self.assertEqual(payload["scan"]["duration_ms"], COSTLY_SCAN_MIN_DURATION_MS - 1)
        self.assertNotIn("W_COSTLY_SCAN", _codes(payload["warnings"]))

    def test_ut_sr_30_03_grouped_and_count_emit_on_either_threshold(self) -> None:
        """UT-SR-30.03: ``--group-by`` and ``--count`` warn for reads or duration."""
        plugin = self.plugin(_rows(COSTLY_SCAN_MIN_READS))
        config = self.config(plugin)
        grouped = self.run_core(plugin, config=config, text=("needle",), group_by=("from",))
        self.assertEqual(grouped["warnings"][0], _costly_warning(grouped["scan"]))
        counted = self.run_core(plugin, config=config, text=("needle",), count=True)
        self.assertEqual(counted["warnings"], [_costly_warning(counted["scan"])])

        few = self.plugin(_rows(2))
        few_config = self.config(few)
        with _clock(COSTLY_SCAN_MIN_DURATION_MS):
            grouped = self.run_core(
                few, config=few_config, text=("needle",), group_by=("from",)
            )
        self.assertEqual(grouped["warnings"][0], _costly_warning(grouped["scan"]))
        with _clock(COSTLY_SCAN_MIN_DURATION_MS):
            counted = self.run_core(few, config=few_config, text=("needle",), count=True)
        self.assertEqual(counted["warnings"], [_costly_warning(counted["scan"])])

    def test_ut_sr_30_05_metadata_mode_never_warns(self) -> None:
        """UT-SR-30.05: a metadata scan above the duration threshold does not warn."""
        plugin = self.plugin(_rows(2))
        config = self.config(plugin)
        with _clock(COSTLY_SCAN_MIN_DURATION_MS):
            payload = self.run_core(plugin, config=config)
        self.assertEqual(payload["scan"]["mode"], "metadata")
        self.assertEqual(payload["scan"]["duration_ms"], COSTLY_SCAN_MIN_DURATION_MS)
        self.assertNotIn("W_COSTLY_SCAN", _codes(payload["warnings"]))


class OtherCommandTests(_PluginCase):
    """UT-SR-30.06: no other command emits ``W_COSTLY_SCAN``."""

    def test_ut_sr_30_06_other_commands_never_emit(self) -> None:
        """UT-SR-30.06: new, show, attachment, mailboxes and doctor stay silent."""
        plugin = self.plugin([_row("B")])
        commands = (
            ("new",),
            ("show", PLUGIN_UID),
            ("attachment", PLUGIN_UID, "--index", "1"),
            ("mailboxes",),
            ("doctor", "--json"),
        )
        for argv in commands:
            with self.subTest(argv=argv):
                _code, payload, stderr = self.run_cli(*argv, plugin=plugin)
                raw = json.dumps(payload) if payload is not None else stderr
                self.assertNotIn("W_COSTLY_SCAN", raw)


class _OutlookCase(unittest.TestCase):
    """Temporary home with an Outlook scope; every backend closes after the test."""

    extra_scope = ""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()
        write_config(self.home, OUTLOOK_CONFIG + self.extra_scope)
        self.addCleanup(cli_mod.close_logging_handlers)

    def outlook_entry(self, fake: fk.FakeOutlook) -> FakeEntryPoint:
        """Entry point of the real Outlook plugin over the in-memory fake."""
        created: list[OutlookBackend] = []

        def factory(context):
            backend = OutlookBackend(
                context,
                outlook_app=fake,
                registry=fake.registry,
                security_center=fake.security_center,
                pywin32=True,
                tmp_root=self.home / "tmp",
            )
            created.append(backend)
            return backend

        factory.driver, factory.plugin_api = "outlook", PLUGIN_API
        factory.capabilities = dict(OutlookBackend.capabilities)
        factory.native_order = "text"
        factory.check_compatibility = staticmethod(lambda: None)
        self.addCleanup(lambda: [backend.close() for backend in created])
        return FakeEntryPoint("outlook", plugin=factory, version="3.0.0")

    def run_search(
        self, fake: fk.FakeOutlook, *, fields=None, max_bytes=None, **filters
    ) -> dict:
        registry = BackendRegistry(entry_points=[self.outlook_entry(fake)])
        return search.run_search(
            load_config(self.home, registry=registry),
            search.Filters(**filters),
            registry=registry,
            fields=fields,
            max_bytes=max_bytes,
        )

    def add_messages(self, fake: fk.FakeOutlook, count: int) -> fk.FakeOutlook:
        inbox = fake.store("exchange").inbox
        assert inbox is not None
        for index in range(count):
            inbox.add_message(
                f"m{index:03d}",
                subject=f"Message {index}",
                sender=("Sender", "sender@example.com"),
                body="needle",
            )
        return fake


class WarningOrderTests(_OutlookCase):
    """UT-SR-30.04: scope, truncation, costly scan and body warnings, in order."""

    extra_scope = '[scope."outlook:Exchange shared (Soporte)"]\n'

    def test_ut_sr_30_04_warning_order(self) -> None:
        """UT-SR-30.04: the costly scan follows scope and truncation; omitted rows warn nothing."""
        fake = self.add_messages(fk.FakeOutlook.default(), COSTLY_SCAN_MIN_READS)
        plain = self.run_search(
            fake, text=("needle",), fields=("snippet",), limit=1
        )
        self.assertEqual(len(plain["messages"]), 1)
        self.assertEqual(
            _codes(plain["warnings"]),
            ["W_STORE_EXCLUDED", "W_RESULTS_TRUNCATED", "W_COSTLY_SCAN"],
        )

        cut = self.run_search(
            fake, text=("needle",), fields=("snippet",), max_bytes=700
        )
        self.assertTrue(cut["truncated"])
        self.assertEqual(
            _codes(cut["warnings"]),
            ["W_STORE_EXCLUDED", "W_RESULTS_TRUNCATED", "W_COSTLY_SCAN"],
        )


class DeliveredBodyWarningsTests(_PluginCase):
    """UT-SR-30.11 to UT-SR-30.13: scan body warnings follow the delivered rows."""

    def plugin_with_warnings(
        self, count: int = 4, body_text: str = "needle"
    ) -> FakePluginBackend:
        return self.plugin(
            [
                _row(
                    f"row-{index:03d}",
                    body_text=body_text,
                    minutes_ago=index,
                    warnings=("W_BODY_UNREADABLE: body is not readable",),
                )
                for index in range(count)
            ]
        )

    def body_warnings(self, payload: dict) -> list[str]:
        return [
            warning
            for warning in payload["warnings"]
            if warning_code(warning) == "W_BODY_UNREADABLE"
        ]

    def assert_only_delivered(
        self, payload: dict, delivered: list[str], total: int = 4
    ) -> None:
        warnings = self.body_warnings(payload)
        self.assertEqual(len(warnings), 1)
        delivered_text = " ".join(delivered)
        for uid in delivered:
            self.assertIn(uid, warnings[0])
        for index in range(total):
            if f"row-{index:03d}" not in delivered_text:
                self.assertNotIn(f"row-{index:03d}", warnings[0])

    def test_ut_sr_30_11_limit_and_group_by_warn_only_for_delivered_rows(self) -> None:
        """UT-SR-30.11: ``--limit`` and ``--group-by`` drop the omitted rows' warnings."""
        plugin = self.plugin_with_warnings()
        code, plain, stderr = self.run_cli(
            "search", "--since", "2000-01-01", "--text", "needle",
            "--fields", "body", "--limit", "1", plugin=plugin,
        )
        self.assertEqual(code, 0, f"{plain} {stderr}")
        assert plain is not None
        self.assertEqual(len(plain["messages"]), 1)
        self.assert_only_delivered(plain, [plain["messages"][0]["uid"]])
        self.assertNotIn("W_BODY_UNREADABLE (", self.body_warnings(plain)[0])

        code, limited, stderr = self.run_cli(
            "search", "--since", "2000-01-01", "--text", "needle",
            "--fields", "body", "--limit", "2", plugin=plugin,
        )
        self.assertEqual(code, 0, f"{limited} {stderr}")
        assert limited is not None
        delivered = [message["uid"] for message in limited["messages"]]
        self.assertEqual(len(delivered), 2)
        self.assert_only_delivered(limited, delivered)
        self.assertIn("W_BODY_UNREADABLE (2)", self.body_warnings(limited)[0])

        code, grouped, stderr = self.run_cli(
            "search", "--since", "2000-01-01", "--text", "needle",
            "--fields", "body", "--group-by", "from", "--limit", "1", plugin=plugin,
        )
        self.assertEqual(code, 0, f"{grouped} {stderr}")
        assert grouped is not None
        group_rows = [message for group in grouped["groups"] for message in group["messages"]]
        self.assertEqual(len(group_rows), 1)
        self.assert_only_delivered(grouped, [group_rows[0]["uid"]])

    def test_ut_sr_30_12_max_bytes_warns_only_for_the_cut_payload(self) -> None:
        """UT-SR-30.12: the ``--max-bytes`` cut counts only the delivered rows."""
        plugin = self.plugin_with_warnings(count=20)
        code, payload, stderr = self.run_cli(
            "search", "--since", "2000-01-01", "--text", "needle",
            "--fields", "body", "--limit", "20", "--max-bytes", "4096", plugin=plugin,
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertTrue(payload["truncated"])
        delivered = [message["uid"] for message in payload["messages"]]
        self.assertTrue(0 < len(delivered) < 20)
        self.assert_only_delivered(payload, delivered, total=20)
        self.assertIn(f"W_BODY_UNREADABLE ({len(delivered)})", self.body_warnings(payload)[0])

    def test_ut_sr_30_13_group_by_max_bytes_warns_only_for_delivered_rows(self) -> None:
        """UT-SR-30.13: a grouped ``--max-bytes`` cut counts only the delivered rows."""
        rows = []
        for index in range(20):
            row = _row(
                f"row-{index:03d}",
                minutes_ago=index,
                warnings=("W_BODY_UNREADABLE: body is not readable",),
            )
            row["sender_address"] = f"sender{index % 2}@example.com"
            rows.append(row)
        plugin = self.plugin(rows)
        code, payload, stderr = self.run_cli(
            "search", "--since", "2000-01-01", "--text", "needle",
            "--fields", "body", "--group-by", "from",
            "--max-bytes", "4096", plugin=plugin,
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertTrue(payload["truncated"])
        delivered = [
            message["uid"]
            for group in payload["groups"]
            for message in group["messages"]
        ]
        self.assertTrue(0 < len(delivered) < 20)
        self.assert_only_delivered(payload, delivered, total=20)
        self.assertIn(
            f"W_BODY_UNREADABLE ({len(delivered)})", self.body_warnings(payload)[0]
        )

    def test_ut_sr_30_14_full_page_includes_every_delivered_body_warning(self) -> None:
        """UT-SR-30.14: a full page keeps the body warnings of all delivered rows."""
        plugin = self.plugin_with_warnings()
        code, payload, stderr = self.run_cli(
            "search", "--since", "2000-01-01", "--text", "needle",
            "--fields", "body", "--limit", "10", plugin=plugin,
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertFalse(payload["truncated"])
        delivered = [message["uid"] for message in payload["messages"]]
        self.assertEqual(len(delivered), 4)
        self.assert_only_delivered(payload, delivered)
        self.assertIn("W_BODY_UNREADABLE (4)", self.body_warnings(payload)[0])


class OutlookParityTests(_OutlookCase):
    """UT-SR-30.07: the Outlook double emits the same warning."""

    def test_ut_sr_30_07_outlook_text_scan_above_threshold(self) -> None:
        """UT-SR-30.07: a text scan over the Outlook double emits the warning."""
        fake = fk.FakeOutlook()
        fake.add_exchange_account("exchange", "ana.perez@example.com")
        payload = self.run_search(
            self.add_messages(fake, COSTLY_SCAN_MIN_READS),
            text=("needle",),
            limit=search.SEARCH_MAX_LIMIT,
        )
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertGreaterEqual(payload["scan"]["messages_read"], COSTLY_SCAN_MIN_READS)
        self.assertEqual(payload["warnings"], [_costly_warning(payload["scan"])])


class PluginParityTests(_PluginCase):
    """UT-SR-30.08: the plugin double emits the same warning."""

    def test_ut_sr_30_08_plugin_text_scan_above_threshold(self) -> None:
        """UT-SR-30.08: a text scan over the plugin double emits the warning."""
        plugin = self.plugin(_rows(COSTLY_SCAN_MIN_READS))
        config = self.config(plugin)
        payload = self.run_core(
            plugin, config=config, text=("needle",), limit=search.SEARCH_MAX_LIMIT
        )
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertEqual(payload["scan"]["messages_read"], COSTLY_SCAN_MIN_READS)
        self.assertEqual(payload["warnings"], [_costly_warning(payload["scan"])])


class NoCooldownTests(_PluginCase):
    """UT-SR-30.09: consecutive runs warn and leave no state behind."""

    def _state_snapshot(self) -> dict[str, bytes]:
        base = self.home / ".mailquery"
        if not base.exists():
            return {}
        return {
            path.relative_to(base).as_posix(): path.read_bytes()
            for path in base.rglob("*")
            if path.is_file() and ("state" in path.name or "history" in path.name)
        }

    def test_ut_sr_30_09_consecutive_runs_warn_without_state(self) -> None:
        """UT-SR-30.09: two runs warn both times and touch no state or history."""
        plugin = self.plugin(_rows(COSTLY_SCAN_MIN_READS))
        before = self._state_snapshot()
        for _run in range(2):
            code, payload, stderr = self.run_cli(
                "search", "--since", "2000-01-01", "--text", "needle", plugin=plugin
            )
            self.assertEqual(code, 0, f"{payload} {stderr}")
            assert payload is not None
            self.assertIn("W_COSTLY_SCAN", _codes(payload["warnings"]))
        self.assertEqual(self._state_snapshot(), before)
        self.assertFalse((self.home / ".mailquery" / "state.json").exists())


class ConfigKeyTests(unittest.TestCase):
    """UT-SR-30.10: ``[search.hints]`` is rejected as an unknown table."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()
        write_config(self.home, "[search.hints]\n")
        self.addCleanup(cli_mod.close_logging_handlers)

    def test_ut_sr_30_10_search_hints_table_is_rejected(self) -> None:
        """UT-SR-30.10: the unknown table fails with ``E_CONFIG_INVALID`` and exit 2."""
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_mod.main(
                ["search", "--since", "1y", "--text", "foo"], home=self.home
            )
        self.assertEqual(code, 2)
        payload = json.loads(stdout.getvalue())
        self.assertIs(payload["ok"], False)
        self.assertEqual(payload["code"], "E_CONFIG_INVALID")
