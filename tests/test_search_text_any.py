"""Tests for the disjunctive body filter ``--text-any`` of ``search`` (RF-97).

Covers UT-SR-25.01 to UT-SR-25.13 and AC-129 to AC-132 over the synthetic Apple
Mail fixture, the Outlook double and the external plugin double. Every path is
a fixture path: the real mailbox and the real home are never read.
"""

from __future__ import annotations

import dataclasses
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from mailquery import search
from mailquery.backends.registry import BackendRegistry
from mailquery.config import ScopeEntry, load_config
from mailquery.errors import MailqueryError
from mailquery.plugins import PLUGIN_API, PluginContext
from mailquery_plugins.apple_mail import AppleMailBackend
from mailquery_plugins.outlook import OutlookBackend
from tests.fakes import outlook as fk
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
)
from tests.fixtures.make_fixtures import (
    DEFAULT_CONFIG,
    build_store,
    prefixed_uid,
    write_config,
)
from tests.fixtures.plugin_harness import apple_mail_spy_entry

OUTLOOK_SCOPE = '[scope."outlook:ana.perez@example.com"]\n'


def _outlook_spy_entry(backend: object) -> FakeEntryPoint:
    """Entry point that returns the prepared Outlook backend instance."""
    capabilities = dict(backend.capabilities)

    def factory(context: object) -> object:
        return backend

    factory.driver = "outlook"
    factory.plugin_api = PLUGIN_API
    factory.capabilities = capabilities
    factory.native_order = capabilities["native_order"]
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("outlook", plugin=factory, version="3.0.0")


class _BodyReadCounter:
    """Records the uids whose body a backend loads through one loader method."""

    def __init__(self, backend: object, loader: str = "load_body") -> None:
        self.uids: list[str] = []
        self._original = getattr(backend, loader)
        self._patcher = mock.patch.object(backend, loader, side_effect=self._load)

    def _load(self, row: dict) -> object:
        self.uids.append(str(row["uid"]))
        return self._original(row)

    def __enter__(self) -> "_BodyReadCounter":
        self._patcher.start()
        return self

    def __exit__(self, *_exc: object) -> bool:
        self._patcher.stop()
        return False


class _SearchCase(unittest.TestCase):
    """A search run over the synthetic Apple Mail fixture plus the platform doubles."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fx = build_store()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.fx.cleanup()

    def setUp(self) -> None:
        write_config(self.fx.home, DEFAULT_CONFIG)
        self.backend = AppleMailBackend(
            None,
            mail_root=self.fx.mail_root,
            accounts_db=self.fx.accounts_db,
            tmp_root=self.fx.home / "tmp",
        )
        self.backend.capabilities = {
            **AppleMailBackend.capabilities,
            "execution": "direct",
        }
        self.addCleanup(AppleMailBackend.close, self.backend)
        self.backend.close = lambda: None
        self.config = load_config(self.fx.home, registry=self.registry())

    def registry(self) -> BackendRegistry:
        return BackendRegistry(entry_points=[apple_mail_spy_entry(self.backend)])

    # -- helpers ----------------------------------------------------------- #

    @property
    def since(self) -> float:
        return search.parse_relative_time("1y")

    def filters(self, **values: object) -> search.Filters:
        return search.Filters(since=self.since, **values)

    def run_apple(self, filters: search.Filters, **options: object) -> dict:
        options.setdefault("fields", ("all",))
        return search.run_search(
            self.config, filters, registry=self.registry(), **options
        )

    def search(self, **values: object) -> dict:
        return self.run_apple(self.filters(**values))

    def count(self, **values: object) -> dict:
        return search.run_search(
            self.config,
            self.filters(**values),
            registry=self.registry(),
            count=True,
        )

    def grouped(self, group_by: tuple[str, ...], **values: object) -> dict:
        return search.run_search(
            self.config,
            self.filters(**values),
            registry=self.registry(),
            fields=("all",),
            group_by=group_by,
        )

    def config_with_max_scan(self, max_scan: int) -> "search.Config":
        return dataclasses.replace(
            self.config,
            search=dataclasses.replace(self.config.search, max_scan=max_scan),
        )

    def outlook(self) -> tuple[object, object, object]:
        """Fresh in-memory Outlook double with its own temporary home."""
        fake = fk.FakeOutlook.default()
        temporary = tempfile.TemporaryDirectory(prefix="mailquery-text-any-")
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name)
        write_config(home, OUTLOOK_SCOPE)
        backend = OutlookBackend(
            PluginContext(home=home, tmp_dir=home / "tmp"),
            outlook_app=fake,
            registry=fake.registry,
            security_center=fake.security_center,
            pywin32=True,
            tmp_root=home / "tmp",
        )
        self.addCleanup(backend.close)
        registry = BackendRegistry(entry_points=[_outlook_spy_entry(backend)])
        return backend, load_config(home, registry=registry), registry

    def plugin_config(self) -> "search.Config":
        """The fixture config restricted to a declared external plugin account."""
        scope = ScopeEntry(
            key=f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
            driver=PLUGIN_DRIVER,
            account=PLUGIN_ACCOUNT_LABEL,
        )
        return dataclasses.replace(self.config, scopes=(scope,))

    def plugin_row(self, native_id: str, *, minutes_ago: float, body_text: str, **extra):
        date = int((self.fx.now - timedelta(minutes=minutes_ago)).timestamp())
        row = {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": f"Plugin {native_id}",
            "sender_name": "Plugin Sender",
            "sender_address": "plugin@example.com",
            "date_sent": date,
            "date_received": date,
            "mailbox_id": "graph-inbox",
            "read": 0,
            "flagged": 0,
            "size": 10,
            "message_id": f"<{native_id}@plugin.example>",
            "has_attachments": False,
            "body_text": body_text,
        }
        row.update(extra)
        return row

    def run_plugin(self, plugin: FakePluginBackend, **values: object) -> dict:
        registry = BackendRegistry(
            entry_points=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )
        return search.run_search(
            self.plugin_config(),
            search.Filters(since=search.parse_relative_time("7d"), **values),
            registry=registry,
            fields=("all",),
        )

    @staticmethod
    def uids(result: dict) -> list[str]:
        return [message["uid"] for message in result["messages"]]

    def assert_reads_at_most_once(self, counter: _BodyReadCounter) -> None:
        self.assertEqual(len(counter.uids), len(set(counter.uids)))


class TextAnyMatchingTest(_SearchCase):
    """UT-SR-25.01, UT-SR-25.02, UT-SR-25.05 and UT-SR-25.09 (AC-129, AC-130, AC-131)."""

    def test_ut_sr_25_01_text_any_matches_any_term_in_one_pass(self) -> None:
        """UT-SR-25.01 (AC-129): one or another pattern matches, each candidate read once."""
        counter = _BodyReadCounter(self.backend)
        with counter:
            result = self.search(text_any=("invoice", "attached"))
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertGreater(result["scan"]["candidates"], 0)
        self.assertLessEqual(result["scan"]["messages_read"], result["scan"]["candidates"])
        self.assertEqual(
            set(self.uids(result)), {prefixed_uid(2714), prefixed_uid(83210)}
        )
        self.assert_reads_at_most_once(counter)
        self.assertEqual(len(counter.uids), result["scan"]["candidates"])

    def test_ut_sr_25_02_text_any_matches_exactly_like_text(self) -> None:
        """UT-SR-25.02 (AC-129): substring, wildcards, case/accent folding, invisible
        characters and the visible HTML body match exactly like ``--text``."""
        expected = {
            "invoice": prefixed_uid(2714),
            "*voice*": prefixed_uid(2714),
            "invoic?": prefixed_uid(2714),
            "INVOICE": prefixed_uid(2714),
            "fáctura": prefixed_uid(79658),
            "in\u200bvoice": prefixed_uid(2714),
            "no plain text part": prefixed_uid(83200),
        }
        for pattern, uid in expected.items():
            with self.subTest(pattern=pattern):
                via_text = self.search(text=(pattern,))
                via_any = self.search(text_any=(pattern,))
                self.assertEqual(via_any["scan"]["mode"], "text")
                self.assertEqual(self.uids(via_any), [uid])
                self.assertEqual(self.uids(via_any), self.uids(via_text))

    def test_ut_sr_25_05_text_and_text_any_combine_and_with_or(self) -> None:
        """UT-SR-25.05 (AC-130): every ``--text`` value and at least one ``--text-any``."""
        result = self.search(
            text=("attached",), text_any=("invoice", "factura", "duplicate")
        )
        self.assertEqual(self.uids(result), [prefixed_uid(2714)])
        self.assertEqual(result["scan"]["mode"], "text")
        # Only the text group: the message that has no --text term is dropped.
        only_text = self.search(text=("attached",))
        self.assertIn(prefixed_uid(83210), self.uids(only_text))
        self.assertNotIn(prefixed_uid(83210), self.uids(result))
        # Only the --text-any group: the --text term is still required.
        only_any = self.search(text_any=("invoice", "factura", "duplicate"))
        self.assertIn(prefixed_uid(79658), self.uids(only_any))
        self.assertIn(prefixed_uid(83143), self.uids(only_any))
        self.assertNotIn(prefixed_uid(79658), self.uids(result))
        self.assertNotIn(prefixed_uid(83143), self.uids(result))

    def test_ut_sr_25_09_empty_value_is_ignored_next_to_a_valid_one(self) -> None:
        """UT-SR-25.09 (AC-131): ``--text-any "" --text-any login`` filters by ``login``."""
        result = self.search(text_any=("", "invoice"))
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(self.uids(result), [prefixed_uid(2714)])


class TextAnyPlatformTest(_SearchCase):
    """UT-SR-25.03 and UT-SR-25.04 (AC-129)."""

    def test_ut_sr_25_03_text_any_matches_outlook_in_one_pass(self) -> None:
        """UT-SR-25.03 (AC-129): identical behavior on the Outlook double, one read each."""
        backend, config, registry = self.outlook()
        loader = backend.load_snippet
        with mock.patch.object(backend, "load_snippet", wraps=loader) as load:
            result = search.run_search(
                config,
                search.Filters(text_any=("factura", "informe", "contrato")),
                registry=registry,
                fields=("all",),
            )
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(result["scan"]["candidates"], 3)
        self.assertEqual([m["subject"] for m in result["messages"]], ["Factura octubre 2026"])
        self.assertEqual(load.call_count, result["scan"]["candidates"])
        self.assertLessEqual(result["scan"]["messages_read"], result["scan"]["candidates"])

    def test_ut_sr_25_04_text_any_matches_plugin_in_one_pass(self) -> None:
        """UT-SR-25.04 (AC-129): identical behavior with an external plugin driver."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=5, body_text="Factura de octubre."),
                self.plugin_row("P2", minutes_ago=10, body_text="Login code."),
                self.plugin_row("P3", minutes_ago=15, body_text="Informe semanal."),
            ]
        )
        counter = _BodyReadCounter(plugin)
        with counter:
            result = self.run_plugin(plugin, text_any=("factura", "login"))
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(result["scan"]["candidates"], 3)
        self.assertEqual(
            set(self.uids(result)), {f"{PLUGIN_DRIVER}:P1", f"{PLUGIN_DRIVER}:P2"}
        )
        self.assert_reads_at_most_once(counter)
        self.assertEqual(len(counter.uids), result["scan"]["candidates"])


class TextAnyInteractionTest(_SearchCase):
    """UT-SR-25.06 and UT-SR-25.07 (AC-130)."""

    def test_ut_sr_25_06_text_any_precedes_count_group_and_dedupe(self) -> None:
        """UT-SR-25.06 (AC-130): filtered before dedupe, ``--count`` and ``--group-by``."""
        deduped = self.search(text_any=("duplicate",))
        self.assertEqual(self.uids(deduped), [prefixed_uid(83143)])
        counted = self.count(text_any=("duplicate",))
        self.assertEqual(counted["count"], 1)
        self.assertEqual(counted["scan"]["mode"], "text")
        grouped = self.grouped(("from",), text_any=("duplicate",))
        self.assertEqual(len(grouped["groups"]), 1)
        group = grouped["groups"][0]
        self.assertEqual(group["from"], "shared@fixture.example")
        self.assertEqual(group["count"], 1)
        self.assertEqual([m["uid"] for m in group["messages"]], [prefixed_uid(83143)])

    def test_ut_sr_25_07_text_any_precedes_limit_and_max_bytes(self) -> None:
        """UT-SR-25.07 (AC-130): ``--limit``/``--max-bytes`` cut the filtered set and the
        cached body avoids reading a candidate twice to render ``snippet``/``body``."""
        counter = _BodyReadCounter(self.backend)
        with counter:
            limited = self.run_apple(
                self.filters(text_any=("invoice", "factura", "duplicate"), limit=1)
            )
        self.assertEqual(limited["count"], 1)
        self.assertTrue(limited["truncated"])
        self.assert_reads_at_most_once(counter)
        self.assertEqual(len(counter.uids), limited["scan"]["candidates"])

        counter = _BodyReadCounter(self.backend)
        with counter:
            cut = self.run_apple(
                self.filters(text_any=("invoice", "attached")), max_bytes=1500
            )
        self.assertEqual(cut["count"], 1)
        self.assertTrue(cut["truncated"])
        self.assertEqual(self.uids(cut), [prefixed_uid(83210)])
        self.assert_reads_at_most_once(counter)
        self.assertEqual(len(counter.uids), cut["scan"]["candidates"])


class TextAnyEmptyAndBodiesTest(_SearchCase):
    """UT-SR-25.08 and UT-SR-25.10 (AC-131)."""

    def test_ut_sr_25_08_empty_values_keep_metadata_mode_without_reading(self) -> None:
        """UT-SR-25.08 (AC-131): ``""``, spaces and invisible-only values read no body."""
        for value in ("", "   ", "\u200b"):
            with self.subTest(value=value):
                counter = _BodyReadCounter(self.backend)
                with counter:
                    result = search.run_search(
                        self.config,
                        self.filters(text_any=(value,)),
                        registry=self.registry(),
                        count=True,
                    )
                self.assertEqual(result["scan"]["mode"], "metadata")
                self.assertEqual(result["scan"]["messages_read"], 0)
                self.assertEqual(counter.uids, [])

    def test_ut_sr_25_10_unavailable_or_unreadable_bodies_do_not_match(self) -> None:
        """UT-SR-25.10 (AC-131): a body that is not available or readable never matches."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=5, body_text="Login with password."),
                self.plugin_row(
                    "P2", minutes_ago=10, body_text="password hidden", available=False
                ),
                self.plugin_row(
                    "P3", minutes_ago=15, body_text="password encrypted", readable=False
                ),
            ]
        )
        counter = _BodyReadCounter(plugin)
        with counter:
            result = self.run_plugin(plugin, text_any=("password",))
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(self.uids(result), [f"{PLUGIN_DRIVER}:P1"])
        self.assertEqual(result["scan"]["messages_read"], 1)
        self.assert_reads_at_most_once(counter)
        self.assertEqual(len(counter.uids), result["scan"]["candidates"])


class TextAnyScanLimitTest(_SearchCase):
    """UT-SR-25.11, UT-SR-25.12 and UT-SR-25.13 (AC-132)."""

    def test_ut_sr_25_11_max_scan_names_text_any_without_reading_bodies(self) -> None:
        """UT-SR-25.11 (AC-132): only ``--text-any`` above ``max_scan`` names it and reads nothing."""
        counter = _BodyReadCounter(self.backend)
        with counter, self.assertRaises(MailqueryError) as context:
            search.run_search(
                self.config_with_max_scan(3),
                self.filters(text_any=("invoice",)),
                registry=self.registry(),
            )
        error = context.exception
        self.assertEqual(error.code, "E_SCAN_TOO_LARGE")
        self.assertEqual(error.exit_code, 4)
        self.assertIn("--text-any", error.message)
        self.assertEqual(counter.uids, [])

        backend, config, registry = self.outlook()
        small = dataclasses.replace(
            config, search=dataclasses.replace(config.search, max_scan=1)
        )
        with self.assertRaises(MailqueryError) as opened:
            search.run_search(
                small,
                search.Filters(text_any=("factura",), to=("ana",)),
                registry=registry,
            )
        self.assertEqual(opened.exception.exit_code, 4)
        self.assertIn("--text-any", opened.exception.message)
        self.assertIn("--to", opened.exception.message)
        self.assertEqual(backend.items_opened, 0)

    def test_ut_sr_25_12_max_scan_names_every_active_content_flag(self) -> None:
        """UT-SR-25.12 (AC-132): the error names ``--text``, ``--text-any`` and the
        ``--to``/``--cc`` flags that open items, without reading bodies."""
        with self.assertRaises(MailqueryError) as context:
            search.run_search(
                self.config_with_max_scan(3),
                self.filters(text=("invoice",), text_any=("factura",)),
                registry=self.registry(),
            )
        self.assertEqual(context.exception.exit_code, 4)
        self.assertIn("--text", context.exception.message)
        self.assertIn("--text-any", context.exception.message)
        self.assertNotIn("--to", context.exception.message)

        backend, config, registry = self.outlook()
        small = dataclasses.replace(
            config, search=dataclasses.replace(config.search, max_scan=1)
        )
        with self.assertRaises(MailqueryError) as opened:
            search.run_search(
                small,
                search.Filters(
                    text=("factura",),
                    text_any=("factura",),
                    to=("ana",),
                    cc=("ana",),
                ),
                registry=registry,
            )
        error = opened.exception
        self.assertEqual(error.exit_code, 4)
        for flag in ("--text", "--text-any", "--to", "--cc"):
            self.assertIn(flag, error.message)
        self.assertNotIn("--to", error.hint)
        self.assertNotIn("--cc", error.hint)
        self.assertEqual(backend.items_opened, 0)

    def test_ut_sr_25_13_exclusions_do_not_count_against_max_scan(self) -> None:
        """UT-SR-25.13 (AC-132): rows dropped by ``--not-from``/``--not-subject`` are
        not candidates and their bodies are not read."""
        result = search.run_search(
            self.config_with_max_scan(10),
            self.filters(
                text_any=("invoice", "factura"),
                not_from=("billing",),
                not_subject=("Invoice 2026-10",),
            ),
            registry=self.registry(),
            fields=("all",),
        )
        self.assertEqual(result["scan"]["candidates"], 10)
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertNotIn(prefixed_uid(2714), self.uids(result))

        counter = _BodyReadCounter(self.backend)
        with counter:
            search.run_search(
                self.config_with_max_scan(10),
                self.filters(
                    text_any=("invoice", "factura"),
                    not_from=("billing",),
                    not_subject=("Invoice 2026-10",),
                ),
                registry=self.registry(),
                fields=("all",),
            )
        self.assertEqual(len(counter.uids), 10)
        self.assertNotIn("2714", counter.uids)

        with self.assertRaises(MailqueryError) as context:
            search.run_search(
                self.config_with_max_scan(9),
                self.filters(text_any=("invoice",), not_from=("billing",)),
                registry=self.registry(),
            )
        self.assertEqual(context.exception.code, "E_SCAN_TOO_LARGE")
        self.assertIn("10", context.exception.message)
        self.assertIn("9", context.exception.message)


if __name__ == "__main__":
    unittest.main()
