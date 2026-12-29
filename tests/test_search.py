"""Unit tests for :mod:`mailquery.search` (PRD 9.3, 9.4, 12, 18).

Two layers are covered:

* the pure helpers (``parse_relative_time``, ``wildcard_to_regex``,
  ``matches``) that do not need a store at all;
* the four commands (``search``/``new``/``show``/``mailboxes``) against the
  synthetic Apple Mail fixture, including wildcard/substring semantics,
  relative dates, state filters, dedupe with ``duplicate_count``, pagination
  and truncation, bounded ``--text`` scans, the ``new`` cursor/ring semantics,
  message detail and the mailbox catalog.

Every path is a fixture path: the tests never read ``~/Library/Mail``,
``~/Library/Accounts`` or the real ``~/.mailquery``.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import re
import sqlite3
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import output, search, search_plugins
from mailquery.backends.registry import BackendRegistry
from mailquery.config import (
    Config,
    LoggingConfig,
    NewConfig,
    ScopeEntry,
    SearchConfig,
    load_config,
)
from mailquery.errors import MailqueryError
from mailquery.state import StateStore
from mailquery_plugins.apple_mail import AppleMailBackend, emlx
from mailquery_plugins.apple_mail.accounts import AccountLabels
from mailquery_plugins.apple_mail.store import open_store
from tests.fixtures import make_fixtures
from tests.fixtures.make_fixtures import (
    ACCOUNT_GMAIL,
    ACCOUNT_ICLOUD,
    ACCOUNT_LOCAL,
    DEFAULT_CONFIG,
    GMAIL_LABEL,
    ICLOUD_LABEL,
    LOCAL_LABEL,
    MAILBOX_URLS,
    UID_DATE_FUTURE,
    UID_DATE_HUGE,
    UID_DATE_NULL,
    UID_DATE_ZERO,
    UID_DELETED,
    UID_MISSING_EMLX_ATTACH,
    UID_SMIME_ENCRYPTED,
    UID_SMIME_SIGNED,
    FixturePaths,
    prefixed_uid,
    build_store,
    write_config,
    write_state,
)
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    ACCOUNT_UUID as PLUGIN_ACCOUNT_UUID,
    DEFAULT_MAILBOXES as PLUGIN_MAILBOXES,
    DEFAULT_ROWS as PLUGIN_DEFAULT_ROWS,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    PLUGIN_API,
    internal_entry_points,
)
from tests.mocks import accounts_db_unavailable
from tests.show_helpers import shown_message, run_show_message
from tests.fixtures.plugin_harness import apple_mail_entry, outlook_entry, outlook_seed_uid

ICLOUD_ONLY = f'[scope."apple_mail:{ICLOUD_LABEL}"]\n'

ICLOUD_FACTURAS_ARCHIVO = (
    f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["Facturas", "Archivo"]\n'
)

ICLOUD_WITH_ARCHIVO = f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["Archivo"]\n'

ICLOUD_WITH_FACTURAS = f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["Facturas"]\n'

DEDUPE_CONFIG = (
    ICLOUD_FACTURAS_ARCHIVO
    + "\n"
    + f'[scope."apple_mail:{GMAIL_LABEL}"]\nmailbox_list = ["[Gmail]/All Mail"]\n'
)

DEFAULT_UIDS = [
    prefixed_uid(83170),
    prefixed_uid(83160),
    prefixed_uid(83150),
    prefixed_uid(83143),
    prefixed_uid(83210),
    prefixed_uid(2714),
    prefixed_uid(83220),
    prefixed_uid(83200),
    prefixed_uid(79658),
    prefixed_uid(83180),
    prefixed_uid(830),
    prefixed_uid(83190),
]

MESSAGE_KEYS = {
    "uid",
    "message_id",
    "conversation_id",
    "duplicate_count",
    "subject",
    "from",
    "to",
    "cc",
    "date_sent",
    "date_received",
    "mailbox",
    "is_read",
    "is_flagged",
    "has_attachments",
    "size_bytes",
    "snippet",
    "body",
}


def warning_codes(warnings: list[str]) -> list[str]:
    return [str(warning).split(":", 1)[0] for warning in warnings]


def _apple_spy_entry(spy) -> FakeEntryPoint:
    """Entry point of the fixture Apple Mail backend that receives the command context."""
    def factory(context):
        spy._context = context
        spy._labels_warning_emitted = False
        return spy

    factory.driver, factory.plugin_api = "apple_mail", PLUGIN_API
    factory.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
    factory.native_order = "numeric"
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("apple_mail", plugin=factory, version="3.0.0")


# --------------------------------------------------------------------------- #
# Pure helpers (no store needed)
# --------------------------------------------------------------------------- #


class PureHelpersTest(unittest.TestCase):
    """Wildcard, substring and relative-time helpers."""

    def setUp(self) -> None:
        self.now = datetime(2026, 11, 2, 12, 0, 0)

    def test_parse_relative_time_iso_date_is_local_midnight(self) -> None:
        parsed = search.parse_relative_time("2026-11-01", self.now)
        self.assertEqual(parsed, datetime(2026, 11, 1).timestamp())

    def test_parse_relative_time_iso_datetime_with_offset(self) -> None:
        expected = datetime.fromisoformat("2026-11-01T22:54:03+00:00").timestamp()
        self.assertEqual(
            search.parse_relative_time("2026-11-01T22:54:03Z", self.now), expected
        )
        self.assertEqual(
            search.parse_relative_time("2026-11-01T22:54:03+00:00", self.now),
            expected,
        )

    def test_parse_relative_time_offsets(self) -> None:
        offsets = {
            "30min": 30 * 60,
            "24h": 24 * 60 * 60,
            "7d": 7 * 24 * 60 * 60,
            "1w": 7 * 24 * 60 * 60,
            "2w": 14 * 24 * 60 * 60,
            "1mo": 30 * 24 * 60 * 60,
            "2mo": 60 * 24 * 60 * 60,
            "6mo": 180 * 24 * 60 * 60,
            "1y": 365 * 24 * 60 * 60,
        }
        for value, seconds in offsets.items():
            with self.subTest(value=value):
                self.assertEqual(
                    search.parse_relative_time(value, self.now),
                    self.now.timestamp() - seconds,
                )

    def test_parse_relative_time_today_yesterday_now(self) -> None:
        self.assertEqual(
            search.parse_relative_time("now", self.now), self.now.timestamp()
        )
        self.assertEqual(
            search.parse_relative_time("today", self.now),
            datetime(2026, 11, 2).timestamp(),
        )
        self.assertEqual(
            search.parse_relative_time("yesterday", self.now),
            datetime(2026, 11, 1).timestamp(),
        )

    def test_parse_relative_time_is_case_insensitive(self) -> None:
        self.assertEqual(
            search.parse_relative_time("TODAY", self.now),
            datetime(2026, 11, 2).timestamp(),
        )

    def test_parse_relative_time_rejects_invalid_values(self) -> None:
        for value in ("", "banana", "7", "1.5h", "-3d", "2026-13-01", "1 fortnight"):
            with self.subTest(value=value):
                with self.assertRaises(MailqueryError) as context:
                    search.parse_relative_time(value, self.now)
                self.assertEqual(context.exception.code, "E_BAD_TIME")
                self.assertEqual(context.exception.exit_code, 2)

    def test_wildcard_to_regex_translates_and_escapes(self) -> None:
        self.assertEqual(search.wildcard_to_regex("*factura*"), ".*factura.*")
        self.assertEqual(search.wildcard_to_regex("?nvoice"), ".nvoice")
        self.assertEqual(search.wildcard_to_regex("a.b+c"), r"a\.b\+c")
        self.assertEqual(search.wildcard_to_regex("plain"), "plain")
        self.assertEqual(search.wildcard_to_regex(""), "")

    def test_ut_sr_01_01_substring_without_wildcards(self) -> None:
        """UT-SR-01.01: a value without wildcards is matched as a substring."""
        self.assertTrue(search.matches("invoice", "Invoice 2026-10"))
        self.assertFalse(search.matches("invoice", "Factura septiembre"))
        self.assertTrue(search.matches("", "anything"))

    def test_ut_sr_01_02_star_wildcard_matches_any_sequence(self) -> None:
        """UT-SR-01.02: ``*factura*`` matches any sequence around the word."""
        self.assertTrue(search.matches("*factura*", "La Factura de septiembre"))
        self.assertTrue(search.matches("*2026-10*", "Invoice 2026-10"))
        self.assertFalse(search.matches("*2026-11*", "Invoice 2026-10"))

    def test_ut_sr_01_03_pattern_is_not_anchored(self) -> None:
        """UT-SR-01.03: ``factura*`` matches anywhere in the text (no anchor)."""
        self.assertTrue(search.matches("factura*", "La factura de septiembre"))
        self.assertTrue(search.matches("factura*", "Adjuntamos la factura"))
        self.assertTrue(search.matches("*factura", "factura de septiembre"))

    def test_ut_sr_01_04_question_mark_matches_one_character(self) -> None:
        """UT-SR-01.04: ``?actura`` matches exactly one character."""
        self.assertTrue(search.matches("?actura", "Factura"))
        self.assertTrue(search.matches("f?ctura", "factura"))
        self.assertFalse(search.matches("f?ctura", "fctura"))

    def test_ut_sr_01_05_match_is_case_insensitive(self) -> None:
        """UT-SR-01.05: ``FACTURA`` matches ``factura``."""
        self.assertTrue(search.matches("FACTURA", "la factura"))
        self.assertTrue(search.matches("INVOICE", "invoice 2026-10"))
        self.assertTrue(search.matches("septiembre", "Septiembre"))

    def test_ut_sr_01_06_match_is_accent_insensitive(self) -> None:
        """UT-SR-01.06: ``fáctura`` matches ``factura`` (and the other way round)."""
        self.assertTrue(search.matches("fáctura", "factura"))
        self.assertTrue(search.matches("informacion", "Información mensual"))
        self.assertTrue(search.matches("INFORMACIÓN", "informacion mensual"))

    def test_ut_sr_01_07_regex_characters_are_literals(self) -> None:
        """UT-SR-01.07: ``[``, ``.`` and ``(`` are literal characters."""
        self.assertTrue(search.matches("a.b", "a.b"))
        self.assertFalse(search.matches("a.b", "axb"))
        self.assertTrue(search.matches("invoice (2026)", "invoice (2026)"))
        self.assertFalse(search.matches("invoice (2026)", "invoice 2026"))
        self.assertTrue(search.matches("a[b", "xa[by"))
        self.assertFalse(search.matches("a[b", "ab"))

    def test_filter_terms_follow_the_two_rules_of_the_prd(self) -> None:
        # --subject: terms split on spaces, with or without wildcards (PRD 12.2).
        self.assertEqual(
            search._filter_terms(("invoice 2026",), split=True), ("invoice", "2026")
        )
        self.assertEqual(
            search._filter_terms(("*invoice 2026*",), split=True),
            ("*invoice", "2026*"),
        )
        self.assertEqual(
            search._filter_terms(("  a  b ", "*x*"), split=True), ("a", "b", "*x*")
        )
        # --text/--from/--to/--cc: the whole value is one pattern.
        self.assertEqual(
            search._filter_terms(("invoice 2026",)), ("invoice 2026",)
        )
        self.assertEqual(
            search._filter_terms(("*invoice 2026*", " a  b ")),
            ("*invoice 2026*", "a  b"),
        )
        # Empty values never narrow anything.
        self.assertEqual(search._filter_terms(("", "   ")), ())
        self.assertEqual(search._filter_terms(("", "   "), split=True), ())


# --------------------------------------------------------------------------- #
# Fixture-backed base class
# --------------------------------------------------------------------------- #


class SearchFixtureTest(unittest.TestCase):
    """Base class that opens the synthetic store, labels and config."""

    fx: FixturePaths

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
        self.store = self.backend.store
        self.labels = self.backend.labels
        self.config = load_config(self.fx.home, registry=self.registry())

    def registry(self) -> BackendRegistry:
        return BackendRegistry(entry_points=[_apple_spy_entry(self.backend)])

    def registry_with(self, *entries: FakeEntryPoint) -> BackendRegistry:
        return BackendRegistry(
            entry_points=[_apple_spy_entry(self.backend), *entries]
        )

    # -- helpers ----------------------------------------------------------- #

    def use_config(self, content: str) -> Config:
        write_config(self.fx.home, content)
        self.config = load_config(self.fx.home, registry=self.registry())
        return self.config

    def fresh_state(self) -> StateStore:
        path = self.fx.home / "state.json"
        path.unlink(missing_ok=True)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return StateStore(self.fx.home)

    def seed_state(
        self,
        *,
        age: timedelta = timedelta(hours=2),
        last_uid: int = 1,
        lookback_seconds: int = 600,
        emitted_uids: tuple[int, ...] = (),
        last_date_received: int | None = None,
    ) -> StateStore:
        """Seed a schema-3 cursor for Apple Mail from fixture-native uids."""
        state = self.fresh_state()
        if last_date_received is None:
            last_date_received = int((self.fx.now - age).timestamp())
        write_state(
            self.fx.home,
            {
                "schema": 3,
                "last_run": None,
                "cursors": {
                    "apple_mail": {
                        "last_date_received": last_date_received,
                        "last_uid": prefixed_uid(last_uid),
                        "lookback_seconds": lookback_seconds,
                        "emitted_uids": [prefixed_uid(uid) for uid in emitted_uids],
                    }
                },
            },
        )
        return state

    def use_lookback(self, text: str, seconds: int) -> Config:
        """Replace ``[commands.new].lookback`` of the loaded config (no file involved)."""
        self.config = dataclasses.replace(
            self.config,
            new=dataclasses.replace(
                self.config.new, lookback=text, lookback_seconds=seconds
            ),
        )
        return self.config

    def run_search(self, **filters: object) -> dict:
        # The F1 assertions read the full row; ``--fields all`` asks for it.
        return search.run_search(
            self.config, search.Filters(**filters), registry=self.registry(), fields=("all",)
        )

    def multi_driver_config(self, *, mailbox_list: tuple[str, ...] = ()) -> Config:
        """The loaded config plus the plugin account (no config.toml roundtrip)."""
        scopes = self.config.scopes + (
            ScopeEntry(
                key=f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
                driver=PLUGIN_DRIVER,
                account=PLUGIN_ACCOUNT_LABEL,
                mailbox_list=mailbox_list,
            ),
        )
        return dataclasses.replace(self.config, scopes=scopes)

    def plugin_row(self, native_id: str, *, minutes_ago: float, mailbox_id: str = "graph-inbox"):
        date = int((self.fx.now - timedelta(minutes=minutes_ago)).timestamp())
        return {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": f"Plugin {native_id}",
            "sender_name": "Plugin Sender",
            "sender_address": "plugin@example.com",
            "date_sent": date,
            "date_received": date,
            "mailbox_id": mailbox_id,
            "read": 0,
            "flagged": 0,
            "size": 10,
            "message_id": f"<{native_id}@plugin.example>",
            "has_attachments": False,
        }

    @staticmethod
    def uids(result: dict) -> list[str]:
        return [message["uid"] for message in result["messages"]]

    def message_by_uid(self, result: dict, uid: int) -> dict:
        """Return the message whose emitted prefixed uid matches ``uid``."""
        wanted = prefixed_uid(uid)
        for message in result["messages"]:
            if message["uid"] == wanted:
                return message
        raise AssertionError(f"uid {wanted} not in result: {self.uids(result)}")


class ExtendedSearchFixtureTest(SearchFixtureTest):
    """Same base, over ``build_store(extended=True)`` (only ``setUpClass`` changes)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fx = build_store(extended=True)


# --------------------------------------------------------------------------- #
# search (metadata)
# --------------------------------------------------------------------------- #


class SearchMetadataTest(SearchFixtureTest):
    """Metadata search: scope, filters, ordering, snippets, dedupe, limits."""

    def test_result_shape_and_default_scope(self) -> None:
        result = self.run_search()
        self.assertEqual(
            set(result),
            {"count", "truncated", "hint", "messages", "scan", "warnings"},
        )
        for forbidden in ("ok", "command", "generated_at"):
            self.assertNotIn(forbidden, result)
        self.assertEqual(result["count"], 12)
        self.assertEqual(result["count"], len(result["messages"]))
        self.assertFalse(result["truncated"])
        self.assertIsNone(result["hint"])
        # The returned page includes the missing and the corrupt .emlx message.
        self.assertEqual(
            warning_codes(result["warnings"]),
            ["W_EMLX_MISSING", "W_EMLX_CORRUPT"],
        )
        self.assertEqual(set(result["scan"]), {"mode", "candidates", "messages_read", "duration_ms"})
        self.assertEqual(result["scan"]["mode"], "metadata")
        self.assertEqual(result["scan"]["candidates"], 12)
        self.assertEqual(result["scan"]["messages_read"], 11)
        self.assertIsInstance(result["scan"]["duration_ms"], int)
        self.assertGreaterEqual(result["scan"]["duration_ms"], 0)
        for message in result["messages"]:
            self.assertEqual(set(message), MESSAGE_KEYS)

    def test_total_order_by_date_received_desc_then_rowid_desc(self) -> None:
        result = self.run_search()
        self.assertEqual(self.uids(result), DEFAULT_UIDS)
        received = [message["date_received"] for message in result["messages"]]
        self.assertEqual(received, sorted(received, reverse=True))

    def test_gmail_inbox_membership_via_labels(self) -> None:
        result = self.run_search(subject=("Gmail labelled",))
        self.assertEqual(self.uids(result), [prefixed_uid(83160)])
        message = result["messages"][0]
        self.assertEqual(message["mailbox"], f"{GMAIL_LABEL}/INBOX")
        self.assertTrue(message["body"]["available"])
        self.assertIn("labels table", message["snippet"])

        result = self.run_search(subject=("Gmail unread",))
        self.assertEqual(self.uids(result), [prefixed_uid(83210)])
        self.assertEqual(result["messages"][0]["mailbox"], f"{GMAIL_LABEL}/INBOX")

    def test_subject_substring_and_wildcards(self) -> None:
        cases = {
            ("invoice",): [prefixed_uid(2714)],
            ("INVOICE",): [prefixed_uid(2714)],
            ("*factura*",): [prefixed_uid(79658)],
            ("?nvoice",): [prefixed_uid(2714)],
            ("*2026-10*",): [prefixed_uid(2714)],
            ("zzz-no-match",): [],
        }
        for patterns, expected in cases.items():
            with self.subTest(patterns=patterns):
                self.assertEqual(self.uids(self.run_search(subject=patterns)), expected)

    def test_subject_terms_are_and(self) -> None:
        self.assertEqual(
            self.uids(self.run_search(subject=("invoice 2026",))), [prefixed_uid(2714)]
        )
        self.assertEqual(self.uids(self.run_search(subject=("invoice 2025",))), [])
        # A wildcard value is one pattern, so the phrase is matched literally.
        self.assertEqual(
            self.uids(self.run_search(subject=("*invoice 2026*",))), [prefixed_uid(2714)]
        )
        # Repeating the flag is AND too.
        self.assertEqual(
            self.uids(self.run_search(subject=("invoice", "2026"))), [prefixed_uid(2714)]
        )

    def test_ut_sr_02_01_subject_terms_with_wildcards_are_and(self) -> None:
        """UT-SR-02.01: --subject "*a* *b*" => a AND b, in any order."""
        self.assertEqual(self.uids(self.run_search(subject=("*inv* *2026*",))), [prefixed_uid(2714)])
        self.assertEqual(self.uids(self.run_search(subject=("*2026* *inv*",))), [prefixed_uid(2714)])
        self.assertEqual(self.uids(self.run_search(subject=("*inv* *2025*",))), [])
        self.assertEqual(self.uids(self.run_search(subject=("2026 invoice",))), [prefixed_uid(2714)])

    def test_ut_sr_02_03_from_to_cc_value_is_one_pattern(self) -> None:
        """UT-SR-02.03: --from/--to/--cc "Team Billing" does not match "Billing Team"."""
        # Words in the same order as the display value match as one pattern.
        self.assertEqual(self.uids(self.run_search(from_=("Billing Team",))), [prefixed_uid(2714)])
        self.assertEqual(self.uids(self.run_search(cc=("Finance <finance",))), [prefixed_uid(2714)])
        # Words in another order do not (they used to be split into AND terms).
        self.assertEqual(self.uids(self.run_search(from_=("Team Billing",))), [])
        self.assertEqual(self.uids(self.run_search(to=("User Fixture",))), [])
        self.assertEqual(self.uids(self.run_search(cc=("fixture finance",))), [])

    def test_from_to_cc_filters(self) -> None:
        self.assertEqual(
            self.uids(self.run_search(from_=("billing@fixture.example",))), [prefixed_uid(2714)]
        )
        self.assertEqual(
            self.uids(self.run_search(from_=("Billing Team",))), [prefixed_uid(2714)]
        )
        self.assertEqual(
            self.uids(self.run_search(from_=("*@fixture.example",))), DEFAULT_UIDS
        )
        self.assertEqual(
            self.uids(self.run_search(from_=("*@banco.example",))), []
        )
        self.assertEqual(
            self.uids(self.run_search(to=("me@fixture.example",))), DEFAULT_UIDS
        )
        self.assertEqual(self.uids(self.run_search(cc=("finance",))), [prefixed_uid(2714)])
        self.assertEqual(self.uids(self.run_search(cc=("nobody",))), [])

    def test_relative_since_and_until(self) -> None:
        since_week = self.run_search(since=search.parse_relative_time("7d"))
        self.assertEqual(
            self.uids(since_week),
            [prefixed_uid(83170), prefixed_uid(83160), prefixed_uid(83150), prefixed_uid(83143), prefixed_uid(83210), prefixed_uid(2714), prefixed_uid(83220), prefixed_uid(83200)],
        )
        until_week = self.run_search(until=search.parse_relative_time("7d"))
        self.assertEqual(self.uids(until_week), [prefixed_uid(79658), prefixed_uid(83180), prefixed_uid(830), prefixed_uid(83190)])
        minute_window = self.run_search(since=search.parse_relative_time("45min"))
        self.assertEqual(self.uids(minute_window), [prefixed_uid(83170), prefixed_uid(83160), prefixed_uid(83150)])

    def test_state_filters(self) -> None:
        self.assertEqual(
            self.uids(self.run_search(unread=True)), [prefixed_uid(83150), prefixed_uid(83143), prefixed_uid(83210), prefixed_uid(2714)]
        )
        self.assertEqual(self.uids(self.run_search(flagged=True)), [prefixed_uid(83150)])
        self.assertEqual(
            self.uids(self.run_search(has_attachments=True)),
            [prefixed_uid(83210), prefixed_uid(2714), prefixed_uid(79658)],
        )
        self.assertEqual(
            self.uids(self.run_search(flagged=True, unread=True)), [prefixed_uid(83150)]
        )
        self.assertEqual(
            self.uids(
                self.run_search(
                    unread=True,
                    flagged=True,
                    since=search.parse_relative_time("7d"),
                )
            ),
            [prefixed_uid(83150)],
        )

    def test_combined_filters_are_and(self) -> None:
        result = self.run_search(
            unread=True,
            since=search.parse_relative_time("7d"),
            has_attachments=True,
        )
        self.assertEqual(self.uids(result), [prefixed_uid(83210), prefixed_uid(2714)])

    def test_limit_and_truncated_hint(self) -> None:
        limited = self.run_search(limit=5)
        self.assertEqual(limited["count"], 5)
        self.assertEqual(self.uids(limited), DEFAULT_UIDS[:5])
        self.assertTrue(limited["truncated"])
        self.assertIn("next_cursor", limited["hint"])
        self.assertIn("--cursor", limited["hint"])
        self.assertIn("W_RESULTS_TRUNCATED", warning_codes(limited["warnings"]))
        self.assertIn(
            "7 more messages match", " ".join(limited["warnings"])
        )

        complete = self.run_search(limit=20)
        self.assertFalse(complete["truncated"])
        self.assertIsNone(complete["hint"])
        self.assertNotIn("W_RESULTS_TRUNCATED", warning_codes(complete["warnings"]))

    def test_limit_is_capped_at_200(self) -> None:
        result = self.run_search(limit=500)
        self.assertEqual(result["count"], 12)
        self.assertFalse(result["truncated"])

    def test_snippets_and_body_availability(self) -> None:
        shared = self.message_by_uid(
            self.run_search(subject=("Shared duplicate",)), 83143
        )
        self.assertIn("Duplicate body from the inbox.", shared["snippet"])
        self.assertEqual(
            shared["body"],
            {
                "available": True,
                "readable": True,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )

        partial = self.message_by_uid(
            self.run_search(subject=("Factura septiembre",)), 79658
        )
        self.assertIn("Adjuntamos la factura", partial["snippet"])
        self.assertTrue(partial["body"]["partial"])
        self.assertTrue(partial["body"]["available"])

        html_only = self.message_by_uid(
            self.run_search(subject=("HTML only",)), 83200
        )
        self.assertIn("There is no plain text part", html_only["snippet"])

        missing = self.run_search(subject=("Missing body",))
        missing_message = missing["messages"][0]
        self.assertEqual(missing_message["uid"], prefixed_uid(83170))
        self.assertEqual(missing_message["snippet"], "")
        self.assertFalse(missing_message["body"]["available"])
        self.assertIn("W_EMLX_MISSING", warning_codes(missing["warnings"]))

        corrupt = self.run_search(subject=("Corrupt body",))
        self.assertEqual(corrupt["messages"][0]["uid"], prefixed_uid(83180))
        self.assertEqual(corrupt["messages"][0]["snippet"], "")
        self.assertIn("W_EMLX_CORRUPT", warning_codes(corrupt["warnings"]))

    def test_include_mailbox_adds_folder_and_keeps_inbox_priority(self) -> None:
        result = self.run_search(
            subject=("Shared duplicate",),
            include_mailboxes=("[Gmail]/All Mail",),
        )
        self.assertEqual(self.uids(result), [prefixed_uid(83143)])
        self.assertEqual(result["messages"][0]["duplicate_count"], 2)
        self.assertEqual(result["messages"][0]["mailbox"], f"{ICLOUD_LABEL}/INBOX")

        # With the extra folder in scope only one canonical copy is returned.
        everything = self.run_search(include_mailboxes=("[Gmail]/All Mail",))
        self.assertEqual(everything["count"], 12)
        self.assertEqual(self.uids(everything), DEFAULT_UIDS)

    def test_include_mailbox_accepts_name_path_and_url(self) -> None:
        for reference in ("All Mail", "[Gmail]/All Mail", MAILBOX_URLS[6]):
            with self.subTest(reference=reference):
                result = self.run_search(include_mailboxes=(reference,))
                self.assertEqual(result["count"], 12)
                self.assertEqual(
                    self.message_by_uid(result, 83143)["duplicate_count"], 2
                )

    def test_ut_sr_04_01_unknown_include_mailbox_lists_the_folders_of_declared_accounts(self) -> None:
        """UT-SR-04.01: unknown folder => E_MAILBOX_NOT_FOUND, hint lists all declared accounts' folders."""
        with self.assertRaises(MailqueryError) as context:
            self.run_search(include_mailboxes=("Nope",))
        self.assertEqual(context.exception.code, "E_MAILBOX_NOT_FOUND")
        self.assertEqual(context.exception.exit_code, 2)
        self.assertIn("Nope", context.exception.message)
        hint = context.exception.hint
        # Default config declares the three accounts: their folders are all listed.
        for folder in ("INBOX", "Facturas", "Archivo", "[Gmail]/All Mail", "Recovered Messages"):
            self.assertIn(folder, hint)

        # Only declared accounts are listed.
        self.use_config(ICLOUD_ONLY)
        with self.assertRaises(MailqueryError) as context:
            self.run_search(include_mailboxes=("Nope",))
        self.assertEqual(context.exception.code, "E_MAILBOX_NOT_FOUND")
        self.assertIn("Facturas", context.exception.hint)
        self.assertNotIn("Recovered Messages", context.exception.hint)
        self.assertNotIn("[Gmail]/All Mail", context.exception.hint)

    def test_ut_sr_04_02_include_mailbox_resolves_in_its_own_driver(self) -> None:
        """UT-SR-04.02: --include-mailbox resolves a folder inside its own driver."""
        archive = {
            "id": "graph-archive",
            "account_uuid": PLUGIN_ACCOUNT_UUID,
            "name": "Archive",
            "path": "Archive",
            "url": "graph://graph-account/Archive",
            "is_inbox": False,
            "is_aggregate": False,
            "total": 1,
            "unread": 0,
        }
        plugin = FakePluginBackend(
            rows=[self.plugin_row("P1", minutes_ago=12, mailbox_id="graph-archive")],
            mailboxes=[*PLUGIN_MAILBOXES, archive],
        )
        config = self.multi_driver_config()
        registry = self.registry_with(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        scoped = search.run_search(
            config,
            search.Filters(),
            registry=registry,
        )
        self.assertNotIn(prefixed_uid("P1", PLUGIN_DRIVER), self.uids(scoped))
        included = search.run_search(
            config,
            search.Filters(include_mailboxes=("Archive",)),
            registry=registry,
        )
        self.assertIn(prefixed_uid("P1", PLUGIN_DRIVER), self.uids(included))
        plugin_only = dataclasses.replace(
            config,
            scopes=tuple(
                scope for scope in config.scopes if scope.driver == PLUGIN_DRIVER
            ),
        )
        unknown = search.run_search(
            plugin_only,
            search.Filters(include_mailboxes=("Archive",)),
            registry=registry,
        )
        self.assertIn(prefixed_uid("P1", PLUGIN_DRIVER), self.uids(unknown))

    def test_include_mailbox_outside_declared_accounts(self) -> None:
        self.use_config(ICLOUD_ONLY)
        with self.assertRaises(MailqueryError) as context:
            self.run_search(include_mailboxes=("Recovered Messages",))
        self.assertEqual(context.exception.code, "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertEqual(context.exception.exit_code, 2)

    def test_dedupe_counts_scoped_copies(self) -> None:
        # Default config: only the iCloud INBOX copy of the duplicate is scoped.
        self.assertEqual(
            self.message_by_uid(
                self.run_search(subject=("Shared duplicate",)), 83143
            )["duplicate_count"],
            1,
        )
        # Declaring [Gmail]/All Mail brings the second copy into the scope.
        self.use_config(DEDUPE_CONFIG)
        result = self.run_search(subject=("Shared duplicate",))
        self.assertEqual(self.uids(result), [prefixed_uid(83143)])
        message = result["messages"][0]
        self.assertEqual(message["duplicate_count"], 2)
        self.assertEqual(message["mailbox"], f"{ICLOUD_LABEL}/INBOX")

    def test_no_accounts_returns_empty_with_warning(self) -> None:
        self.use_config("")
        result = self.run_search()
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["messages"], [])
        self.assertFalse(result["truncated"])
        self.assertIsNone(result["hint"])
        self.assertEqual(result["scan"]["candidates"], 0)
        self.assertEqual(warning_codes(result["warnings"]), ["W_NO_ACCOUNTS"])

    def test_unscoped_account_is_not_read(self) -> None:
        self.use_config(ICLOUD_ONLY)
        result = self.run_search()
        self.assertEqual(self.uids(result), [prefixed_uid(83170), prefixed_uid(83150), prefixed_uid(83143), prefixed_uid(2714), prefixed_uid(83220), prefixed_uid(83200), prefixed_uid(830), prefixed_uid(83190)])
        self.assertNotIn(prefixed_uid(83160), self.uids(result))
        self.assertNotIn(prefixed_uid(83210), self.uids(result))

    def test_ut_sr_23_15_apple_mail_fixture_rows_are_excluded(self) -> None:
        """UT-SR-23.15 (AC-117, AC-118): the native Apple Mail rows drop by sender and subject."""
        self.assertEqual(self.uids(self.run_search()), DEFAULT_UIDS)
        without_billing = [uid for uid in DEFAULT_UIDS if uid != prefixed_uid(2714)]
        self.assertEqual(
            self.uids(self.run_search(not_from=("billing@fixture.example",))),
            without_billing,
        )
        self.assertEqual(
            self.uids(self.run_search(not_from=("Billing Team",))), without_billing
        )
        self.assertEqual(
            self.uids(self.run_search(not_subject=("invoice 2026",))), without_billing
        )
        self.assertEqual(
            self.uids(
                self.run_search(
                    from_=("*@fixture.example",), not_subject=("invoice",)
                )
            ),
            without_billing,
        )


# --------------------------------------------------------------------------- #
# search --text
# --------------------------------------------------------------------------- #


class SearchTextTest(SearchFixtureTest):
    """Content scans (RF-15): matching and counters, bounded by the mandatory ``--since``."""

    def test_ut_sr_03_04_text_with_to_filter_runs_and_counts_candidates_after_it(self) -> None:
        """UT-SR-03.04: --text x --to y runs; scan.candidates counts the messages after --to."""
        self.use_config(ICLOUD_ONLY)
        result = self.run_search(
            text=("invoice",), to=("me@fixture.example",), since=search.parse_relative_time("3y")
        )
        self.assertEqual(self.uids(result), [prefixed_uid(2714)])
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(result["scan"]["candidates"], 8)
        nobody = self.run_search(
            text=("invoice",), to=("nobody@fixture.example",), since=search.parse_relative_time("3y")
        )
        self.assertEqual(nobody["count"], 0)
        self.assertEqual(nobody["scan"]["candidates"], 0)

    def test_ut_sr_03_05_candidates_equal_to_max_scan_run(self) -> None:
        """UT-SR-03.05: candidates == max_scan => the scan runs."""
        self.use_config(ICLOUD_ONLY)
        self.config = dataclasses.replace(
            self.config, search=SearchConfig(default_limit=20, max_scan=8)
        )
        result = self.run_search(
            text=("invoice",), to=("me@fixture.example",), since=search.parse_relative_time("3y")
        )
        self.assertEqual(self.uids(result), [prefixed_uid(2714)])
        self.assertEqual(result["scan"]["candidates"], 8)

    def test_ut_sr_03_06_multi_driver_scan_budget_is_the_sum(self) -> None:
        """UT-SR-03.06: multi-driver max_scan compares the summed candidates."""
        config = self.multi_driver_config()
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=12),
                self.plugin_row("P2", minutes_ago=18),
                self.plugin_row("P3", minutes_ago=24),
            ]
        )
        filters = search.Filters(
            text=("invoice",), subject=("*",), since=search.parse_relative_time("7d")
        )
        plugin_only = dataclasses.replace(
            config,
            scopes=tuple(
                scope for scope in config.scopes if scope.driver == PLUGIN_DRIVER
            ),
        )
        native_only = dataclasses.replace(
            config,
            scopes=tuple(
                scope for scope in config.scopes if scope.driver != PLUGIN_DRIVER
            ),
        )
        native = search.run_search(
            native_only, filters, registry=self.registry()
        )
        plugin_registry = self.registry_with(
            FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)
        )
        only_plugin = search.run_search(
            plugin_only,
            filters,
            registry=plugin_registry,
        )
        permissive = dataclasses.replace(
            config,
            search=dataclasses.replace(config.search, max_scan=50000),
        )
        merged = search.run_search(
            permissive, filters, registry=plugin_registry
        )
        self.assertEqual(
            merged["scan"]["candidates"],
            native["scan"]["candidates"] + only_plugin["scan"]["candidates"],
        )
        exact = merged["scan"]["candidates"]
        allowed = dataclasses.replace(
            config, search=dataclasses.replace(config.search, max_scan=exact)
        )
        self.assertEqual(
            search.run_search(
                allowed, filters, registry=plugin_registry
            )["scan"]["candidates"],
            exact,
        )
        too_small = dataclasses.replace(
            config, search=dataclasses.replace(config.search, max_scan=exact - 1)
        )
        with self.assertRaises(MailqueryError) as context:
            search.run_search(
                too_small, filters, registry=plugin_registry
            )
        self.assertEqual(context.exception.code, "E_SCAN_TOO_LARGE")
        self.assertIn(str(exact), context.exception.message)

    def test_text_narrowed_by_since(self) -> None:
        result = self.run_search(
            text=("invoice",), since=search.parse_relative_time("1y")
        )
        self.assertEqual(self.uids(result), [prefixed_uid(2714)])
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(result["scan"]["candidates"], 11)
        self.assertEqual(result["scan"]["messages_read"], 10)
        self.assertIn(
            "Please find the invoice attached.",
            result["messages"][0]["snippet"],
        )
        self.assertNotIn("W_EMLX_MISSING", warning_codes(result["warnings"]))
        self.assertNotIn("W_EMLX_CORRUPT", warning_codes(result["warnings"]))

    def test_text_wildcards_and_phrases(self) -> None:
        self.assertEqual(
            self.uids(
                self.run_search(
                    text=("*invoice attached*",),
                    since=search.parse_relative_time("1y"),
                )
            ),
            [prefixed_uid(2714)],
        )
        self.assertEqual(
            self.uids(
                self.run_search(
                    text=("remember *",), since=search.parse_relative_time("1y")
                )
            ),
            [prefixed_uid(83150)],
        )
        self.assertEqual(
            self.uids(
                self.run_search(
                    text=("invoice attached",), since=search.parse_relative_time("1y")
                )
            ),
            [prefixed_uid(2714)],
        )
        self.assertEqual(
            self.uids(
                self.run_search(
                    text=("invoice missing",), since=search.parse_relative_time("1y")
                )
            ),
            [],
        )

    def test_ut_sr_02_02_text_value_is_one_pattern_not_and_terms(self) -> None:
        """UT-SR-02.02: --text "attached invoice" does not match "invoice attached"."""
        since = search.parse_relative_time("1y")
        self.assertEqual(
            self.uids(self.run_search(text=("invoice attached",), since=since)), [prefixed_uid(2714)]
        )
        self.assertEqual(
            self.uids(self.run_search(text=("attached invoice",), since=since)), []
        )

    def test_text_no_match_is_success(self) -> None:
        result = self.run_search(
            text=("zzz-nothing-here",), since=search.parse_relative_time("7d")
        )
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["messages"], [])
        self.assertFalse(result["truncated"])
        self.assertEqual(
            result["hint"],
            "no messages matched in 4 folder(s) of 3 account(s) configured in config.toml",
        )
        self.assertEqual(result["scan"]["mode"], "text")

    def test_text_narrowed_by_extra_folder(self) -> None:
        self.use_config(ICLOUD_WITH_ARCHIVO)
        result = self.run_search(text=("Ancient message",))
        self.assertEqual(self.uids(result), [prefixed_uid(83190)])
        self.assertEqual(result["scan"]["mode"], "text")
        self.assertEqual(result["scan"]["candidates"], 9)

    def test_text_narrowed_by_from_filter(self) -> None:
        self.use_config(ICLOUD_ONLY)
        result = self.run_search(text=("invoice",), from_=("billing",))
        self.assertEqual(self.uids(result), [prefixed_uid(2714)])
        self.assertEqual(result["scan"]["candidates"], 1)
        self.assertEqual(result["scan"]["messages_read"], 1)

    def test_text_scan_too_large_fails_without_partial_results(self) -> None:
        config = Config(
            home=self.fx.home,
            logging=LoggingConfig(),
            search=SearchConfig(default_limit=20, max_scan=3),
            new=NewConfig(),
            scopes=(
                ScopeEntry(
                    key=f"apple_mail:{ICLOUD_LABEL}", driver="apple_mail",
                    account=ICLOUD_LABEL, mailbox_list=("Facturas", "Archivo"),
                ),
                ScopeEntry(
                    key=f"apple_mail:{GMAIL_LABEL}", driver="apple_mail", account=GMAIL_LABEL
                ),
            ),
        )
        with self.assertRaises(MailqueryError) as context:
            search.run_search(
                config,
                search.Filters(
                    text=("invoice",), since=search.parse_relative_time("1y")
                ),
                registry=self.registry(),
            )
        self.assertEqual(context.exception.code, "E_SCAN_TOO_LARGE")
        self.assertEqual(context.exception.exit_code, 4)
        self.assertIn("11", context.exception.message)
        self.assertIn("3", context.exception.message)


# --------------------------------------------------------------------------- #
# new
# --------------------------------------------------------------------------- #


class NewTest(SearchFixtureTest):
    """Cursor semantics of ``new`` (PRD 11.2, 12.3, 18)."""

    def run_new(self, state: StateStore, **kwargs: object) -> dict:
        kwargs.setdefault("fields", ("all",))
        return search.run_new(self.config, state, registry=self.registry(), **kwargs)

    FIRST_RUN_10MIN = (
        "W_FIRST_RUN: first run for apple_mail: emitted the messages received in the last "
        "10min before the newest message"
    )

    def test_ut_sr_07_01_message_exactly_at_the_window_start_is_included(self) -> None:
        """UT-SR-07.01: a message exactly at D - lookback is included."""
        # 83170 is D (15 min old); 83160 is 20 min old, i.e. exactly D - 300 s.
        self.use_lookback("5min", 300)
        result = self.run_new(self.fresh_state())
        self.assertEqual(self.uids(result), [prefixed_uid(83160), prefixed_uid(83170)])

    def test_ut_sr_07_02_message_one_second_before_the_window_is_excluded(self) -> None:
        """UT-SR-07.02: a message one second before D - lookback is excluded."""
        self.use_lookback("299s", 299)
        result = self.run_new(self.fresh_state())
        self.assertEqual(self.uids(result), [prefixed_uid(83170)])

    def test_ut_sr_07_03_scope_with_a_single_message_emits_it(self) -> None:
        """UT-SR-07.03: a scope with one message emits it."""
        fx = build_store()
        self.addCleanup(fx.cleanup)
        write_config(fx.home, DEFAULT_CONFIG)
        connection = sqlite3.connect(fx.envelope_index)
        try:
            connection.execute("UPDATE messages SET deleted = 1 WHERE ROWID <> 83170")
            connection.commit()
        finally:
            connection.close()
        registry = BackendRegistry(entry_points=[apple_mail_entry(fx)])
        result = search.run_new(
            load_config(fx.home, registry=registry),
            StateStore(fx.home),
            registry=registry,
            fields=("all",),
        )
        self.assertEqual(self.uids(result), [prefixed_uid(83170)])
        self.assertEqual(result["count"], 1)
        self.assertEqual(
            StateStore(fx.home).load().cursors["apple_mail"].last_uid, prefixed_uid(83170)
        )
        self.assertEqual(
            warning_codes(result["warnings"]), ["W_EMLX_MISSING", "W_FIRST_RUN"]
        )

    def test_ut_sr_07_04_limit_smaller_than_the_window_keeps_the_most_recent(self) -> None:
        """UT-SR-07.04: --limit below the window size keeps the newest, ascending."""
        self.use_lookback("1h", 3600)
        full = self.run_new(self.fresh_state(), peek=True)
        self.assertEqual(self.uids(full), [prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83160), prefixed_uid(83170)])
        state = self.fresh_state()
        result = self.run_new(state, limit=2)
        self.assertEqual(self.uids(result), [prefixed_uid(83160), prefixed_uid(83170)])
        self.assertEqual(result["count"], 2)
        self.assertTrue(result["truncated"])
        self.assertIsNotNone(result["hint"])
        self.assertEqual(
            warning_codes(result["warnings"]),
            ["W_RESULTS_TRUNCATED", "W_EMLX_MISSING", "W_FIRST_RUN"],
        )
        self.assertIn("2 more messages", result["warnings"][0])
        persisted = state.load()
        self.assertEqual(persisted.cursors["apple_mail"].last_uid, prefixed_uid(83170))
        self.assertEqual(
            persisted.cursors["apple_mail"].emitted_uids,
            (prefixed_uid(83160), prefixed_uid(83170)),
        )

    def test_ut_sr_07_05_first_run_peek_emits_and_does_not_write_state(self) -> None:
        """UT-SR-07.05: --peek on a first run emits the window and writes no state."""
        state = self.fresh_state()
        result = self.run_new(state, peek=True)
        self.assertEqual(self.uids(result), [prefixed_uid(83160), prefixed_uid(83170)])
        self.assertIsNone(result["cursors"]["apple_mail"]["previous"])
        self.assertIsNone(result["cursors"]["apple_mail"]["current"])
        self.assertFalse((self.fx.home / "state.json").exists())

    def test_ut_sr_07_06_first_run_sets_cursor_and_ring_to_the_emitted(self) -> None:
        """UT-SR-07.06: without --peek the cursor is the last emitted and the ring holds the uids."""
        state = self.fresh_state()
        result = self.run_new(state)
        self.assertEqual(
            set(result),
            {"count", "truncated", "hint", "messages", "scan", "cursors", "warnings"},
        )
        self.assertEqual(self.uids(result), [prefixed_uid(83160), prefixed_uid(83170)])
        self.assertEqual(result["count"], 2)
        self.assertFalse(result["truncated"])
        self.assertIsNone(result["hint"])
        self.assertEqual(result["scan"]["mode"], "metadata")
        self.assertEqual(result["scan"]["candidates"], 2)
        self.assertEqual(result["scan"]["messages_read"], 1)
        self.assertEqual(
            warning_codes(result["warnings"]), ["W_EMLX_MISSING", "W_FIRST_RUN"]
        )
        self.assertEqual(result["warnings"][-1], self.FIRST_RUN_10MIN)
        self.assertIsNone(result["cursors"]["apple_mail"]["previous"])
        self.assertIsNotNone(result["cursors"]["apple_mail"]["current"])
        persisted = state.load()
        self.assertEqual(persisted.cursors["apple_mail"].last_uid, prefixed_uid(83170))
        self.assertEqual(
            persisted.cursors["apple_mail"].emitted_uids,
            (prefixed_uid(83160), prefixed_uid(83170)),
        )
        self.assertEqual(persisted.cursors["apple_mail"].lookback_seconds, 600)
        self.assertGreater(persisted.cursors["apple_mail"].last_date_received, 0)
        self.assertEqual(persisted.last_run.command, "new")

    def test_ut_sr_07_07_declared_accounts_without_messages_emit_nothing_and_write_no_state(self) -> None:
        """UT-SR-07.07: declared accounts without messages: count 0, W_FIRST_RUN, no state."""
        self.use_config(f'[scope."apple_mail:{LOCAL_LABEL}"]\n')
        result = self.run_new(self.fresh_state())
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["messages"], [])
        self.assertEqual(result["warnings"], [self.FIRST_RUN_10MIN])
        self.assertIsNone(result["cursors"]["apple_mail"]["previous"])
        self.assertIsNone(result["cursors"]["apple_mail"]["current"])
        self.assertFalse((self.fx.home / "state.json").exists())

    def test_ut_sr_07_08_without_declared_accounts_warns_no_accounts_then_first_run(self) -> None:
        """UT-SR-07.08: no accounts: W_NO_ACCOUNTS, no state."""
        self.use_config("")
        result = self.run_new(self.fresh_state())
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["cursors"], {})
        self.assertEqual(result["warnings"], [search.NO_ACCOUNTS_WARNING])
        self.assertFalse((self.fx.home / "state.json").exists())

    def test_ut_sr_07_09_first_run_warning_shows_the_lookback_as_written(self) -> None:
        """UT-SR-07.09: lookback = "1h" shows 1h in W_FIRST_RUN."""
        self.use_lookback("1h", 3600)
        result = self.run_new(self.fresh_state(), peek=True)
        self.assertEqual(
            result["warnings"][-1],
            "W_FIRST_RUN: first run for apple_mail: emitted the messages received in the last "
            "1h before the newest message",
        )

    def test_ut_sr_08_01_every_run_uses_the_current_config_lookback(self) -> None:
        """UT-SR-08.01: the config lookback wins over the stored one and is stored."""
        # Cursor 25 min old with a stored lookback of 60 s. 83150 (30 min old) is
        # 5 min before the cursor: only the config lookback (10 min) reaches it.
        state = self.seed_state(age=timedelta(minutes=25), lookback_seconds=60)
        self.assertEqual(state.load().cursors["apple_mail"].lookback_seconds, 60)
        result = self.run_new(state)
        self.assertEqual(self.uids(result), [prefixed_uid(83150), prefixed_uid(83160), prefixed_uid(83170)])
        self.assertEqual(state.load().cursors["apple_mail"].lookback_seconds, 600)

    def test_subsequent_run_emits_lookback_window(self) -> None:
        state = self.seed_state(age=timedelta(hours=2))
        result = self.run_new(state)
        self.assertEqual(self.uids(result), [prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83160), prefixed_uid(83170)])
        self.assertFalse(result["truncated"])
        self.assertIsNone(result["hint"])
        self.assertEqual(result["scan"]["candidates"], 4)
        self.assertEqual(result["scan"]["messages_read"], 3)
        self.assertIn("W_EMLX_MISSING", warning_codes(result["warnings"]))
        self.assertIsNotNone(result["cursors"]["apple_mail"]["previous"])
        self.assertEqual(self.uids(result)[-1], prefixed_uid(83170))

        persisted = state.load()
        self.assertEqual(persisted.cursors["apple_mail"].last_uid, prefixed_uid(83170))
        self.assertEqual(
            set(persisted.cursors["apple_mail"].emitted_uids),
            {prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83160), prefixed_uid(83170)},
        )

    def test_rerun_after_cursor_advance_emits_nothing(self) -> None:
        state = self.seed_state(age=timedelta(hours=2))
        self.assertEqual(self.run_new(state)["count"], 4)
        result = self.run_new(state)
        self.assertEqual(result["count"], 0)
        self.assertEqual(
            result["cursors"]["apple_mail"]["previous"],
            result["cursors"]["apple_mail"]["current"],
        )
        self.assertEqual(warning_codes(result["warnings"]), [])

    def test_limit_advances_cursor_and_next_run_continues(self) -> None:
        state = self.seed_state(age=timedelta(hours=2))
        first = self.run_new(state, limit=2)
        self.assertEqual(self.uids(first), [prefixed_uid(83143), prefixed_uid(83150)])
        self.assertTrue(first["truncated"])
        self.assertIsNotNone(first["hint"])
        self.assertIn("W_RESULTS_TRUNCATED", warning_codes(first["warnings"]))
        self.assertEqual(self.uids(first)[-1], prefixed_uid(83150))
        self.assertEqual(state.load().cursors["apple_mail"].last_uid, prefixed_uid(83150))

        second = self.run_new(state, limit=2)
        self.assertEqual(self.uids(second), [prefixed_uid(83160), prefixed_uid(83170)])
        self.assertFalse(second["truncated"])
        self.assertEqual(self.uids(second)[-1], prefixed_uid(83170))

    def test_peek_does_not_advance_cursor(self) -> None:
        state = self.seed_state(age=timedelta(hours=2))
        peeked = self.run_new(state, peek=True)
        self.assertEqual(self.uids(peeked), [prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83160), prefixed_uid(83170)])
        self.assertEqual(
            peeked["cursors"]["apple_mail"]["previous"],
            peeked["cursors"]["apple_mail"]["current"],
        )
        self.assertEqual(state.load().cursors["apple_mail"].last_uid, prefixed_uid(1))
        # The same messages are still new for the real run.
        self.assertEqual(self.run_new(state)["count"], 4)

    def test_emitted_ring_suppresses_duplicates(self) -> None:
        state = self.seed_state(age=timedelta(hours=2), emitted_uids=(83170,))
        result = self.run_new(state)
        self.assertEqual(self.uids(result), [prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83160)])

    def test_new_scope_only_declared_accounts(self) -> None:
        self.use_config(ICLOUD_ONLY)
        state = self.seed_state(age=timedelta(hours=2))
        result = self.run_new(state)
        self.assertEqual(self.uids(result), [prefixed_uid(83143), prefixed_uid(83150), prefixed_uid(83170)])
        self.assertNotIn(prefixed_uid(83160), self.uids(result))

    def test_new_without_accounts_and_with_a_cursor_only_warns_no_accounts(self) -> None:
        self.use_config("")
        state = self.seed_state()
        result = self.run_new(state)
        self.assertEqual(result["count"], 0)
        self.assertEqual(warning_codes(result["warnings"]), ["W_NO_ACCOUNTS"])

    def test_new_limit_accepts_up_to_500(self) -> None:
        state = self.fresh_state()
        result = self.run_new(state, limit=1000)
        self.assertEqual(self.uids(result), [prefixed_uid(83160), prefixed_uid(83170)])
        self.assertIsNone(result["hint"])


class NewDatesTest(ExtendedSearchFixtureTest):
    """Null, zero, unrepresentable and future dates in ``new`` (PRD 12.3, 17).

    The clock is injected: "now" is the moment the fixture was built, so the
    ``now + 30 days`` message (90163) is in the future.
    """

    INVALID_UIDS = (UID_DATE_NULL, UID_DATE_ZERO, UID_DATE_HUGE)

    def run_new(self, state: StateStore, now: float | None = None, **kwargs: object) -> dict:
        moment = self.fx.now.timestamp() if now is None else now
        kwargs.setdefault("fields", ("all",))
        return search.run_new(
            self.config,
            state,
            registry=self.registry(),
            clock=lambda: moment,
            **kwargs,
        )

    @property
    def future_ts(self) -> int:
        return int((self.fx.now - self.fx.message(UID_DATE_FUTURE).age).timestamp())

    def assert_cursor_is_real_newest(self, result: dict) -> None:
        current = result["cursors"]["apple_mail"]["current"]
        self.assertEqual(self.uids(result)[-1], prefixed_uid(83170))
        self.assertLessEqual(
            datetime.fromisoformat(current).timestamp(), self.fx.now.timestamp()
        )

    def test_ut_sr_09_01_null_date_does_not_enter_the_first_run(self) -> None:
        """UT-SR-09.01: a NULL date_received is not emitted on a first run."""
        result = self.run_new(self.fresh_state())
        self.assertNotIn(UID_DATE_NULL, self.uids(result))
        self.assertEqual(self.uids(result), [prefixed_uid(83160), prefixed_uid(83170)])
        self.assert_cursor_is_real_newest(result)

    def test_ut_sr_09_02_zero_date_does_not_enter_the_first_run(self) -> None:
        """UT-SR-09.02: date_received 0 is not emitted on a first run."""
        result = self.run_new(self.fresh_state())
        self.assertNotIn(UID_DATE_ZERO, self.uids(result))
        self.assert_cursor_is_real_newest(result)

    def test_ut_sr_09_03_unrepresentable_date_does_not_enter_the_first_run(self) -> None:
        """UT-SR-09.03: date_received 1e20 is not emitted and is not "the newest"."""
        result = self.run_new(self.fresh_state())
        self.assertNotIn(UID_DATE_HUGE, self.uids(result))
        self.assert_cursor_is_real_newest(result)

    def test_ut_sr_09_04_invalid_dates_do_not_enter_later_runs_nor_move_the_cursor(self) -> None:
        """UT-SR-09.04: in later runs they are not emitted and do not move the cursor."""
        # A cursor at epoch 1 makes every message of the scope a candidate.
        state = self.seed_state(last_date_received=1)
        result = self.run_new(state)
        emitted = self.uids(result)
        for uid in self.INVALID_UIDS + (UID_DATE_FUTURE,):
            self.assertNotIn(uid, emitted)
        self.assertIn(prefixed_uid(83170), emitted)
        self.assert_cursor_is_real_newest(result)
        self.assertEqual(state.load().cursors["apple_mail"].last_uid, prefixed_uid(83170))

    def test_ut_sr_09_05_search_shows_invalid_dates_as_null_without_aborting(self) -> None:
        """UT-SR-09.05: search lists them with date_received null."""
        result = self.run_search(limit=200)
        for uid in self.INVALID_UIDS:
            message = self.message_by_uid(result, uid)
            self.assertIsNone(message["date_received"])
            self.assertIsNone(message["date_sent"])
        self.assertIsNotNone(
            self.message_by_uid(result, 83170)["date_received"]
        )

    def test_ut_sr_10_01_future_message_does_not_enter_the_first_run(self) -> None:
        """UT-SR-10.01: a future message is not emitted nor "the newest" on a first run."""
        result = self.run_new(self.fresh_state())
        self.assertNotIn(UID_DATE_FUTURE, self.uids(result))
        self.assert_cursor_is_real_newest(result)
        self.assertLess(
            datetime.fromisoformat(result["cursors"]["apple_mail"]["current"]).timestamp(),
            self.future_ts,
        )

    def test_ut_sr_10_02_future_message_does_not_enter_later_runs_nor_move_the_cursor(self) -> None:
        """UT-SR-10.02: in later runs it is not emitted and does not move the cursor."""
        state = self.seed_state(age=timedelta(hours=2))
        result = self.run_new(state)
        self.assertNotIn(UID_DATE_FUTURE, self.uids(result))
        self.assert_cursor_is_real_newest(result)
        self.assertLess(
            state.load().cursors["apple_mail"].last_date_received, self.future_ts
        )

    def test_ut_sr_10_03_message_enters_once_it_is_no_longer_in_the_future(self) -> None:
        """UT-SR-10.03: when it stops being future it is emitted in that run."""
        state = self.fresh_state()
        first = self.run_new(state)
        self.assertNotIn(UID_DATE_FUTURE, self.uids(first))
        later = self.fx.now.timestamp() + 31 * 24 * 3600
        second = self.run_new(state, now=later)
        self.assertEqual(self.uids(second), [prefixed_uid(UID_DATE_FUTURE)])
        self.assertEqual(self.uids(second)[-1], prefixed_uid(UID_DATE_FUTURE))
        self.assertEqual(
            state.load().cursors["apple_mail"].last_date_received, self.future_ts
        )

    def test_ut_sr_10_04_date_equal_to_the_run_time_enters(self) -> None:
        """UT-SR-10.04: a message whose date equals the run time is emitted."""
        result = self.run_new(self.fresh_state(), now=float(self.future_ts))
        self.assertEqual(self.uids(result), [prefixed_uid(UID_DATE_FUTURE)])
        # One second earlier it is still in the future.
        early = self.run_new(self.fresh_state(), now=float(self.future_ts - 1))
        self.assertNotIn(UID_DATE_FUTURE, self.uids(early))

    def test_ut_sr_10_05_search_and_show_display_the_future_date(self) -> None:
        """UT-SR-10.05: search and show display a future message with its date."""
        expected = output.iso_timestamp(self.future_ts)
        self.assertIsNotNone(expected)
        listed = self.message_by_uid(self.run_search(limit=200), UID_DATE_FUTURE)
        self.assertEqual(listed["date_received"], expected)
        shown = search.run_show(self.config, prefixed_uid(UID_DATE_FUTURE), registry=self.registry())
        self.assertEqual(run_show_message(shown)["date_received"], expected)


# --------------------------------------------------------------------------- #
# show
# --------------------------------------------------------------------------- #


class ShowTest(SearchFixtureTest):
    """Message detail (``show``)."""

    SHOW_KEYS = [
        "uid",
        "message_id",
        "conversation_id",
        "subject",
        "from",
        "to",
        "cc",
        "date_sent",
        "date_received",
        "mailbox",
        "is_read",
        "is_flagged",
        "has_attachments",
        "size_bytes",
        "headers",
        "body_text",
        "body_truncated",
        "quoted_chars",
        "attachments",
        "partial",
        "readable",
        "source",
    ]

    def show(self, uid: int, fields=None) -> dict:
        return search.run_show(
            self.config, prefixed_uid(uid), registry=self.registry(), fields=fields
        )

    def test_ut_sr_11_01_declared_account_folder_in_scope_returns_the_fields_in_order(self) -> None:
        """UT-SR-11.01: a uid of a declared account in an in-scope folder succeeds."""
        result = self.show(83143)
        self.assertEqual(
            set(result), {"message", "warnings", "call_warnings", "message_warnings"}
        )
        message = run_show_message(result)
        self.assertEqual(list(message), list(search.SHOW_DEFAULT_FIELDS))
        full = run_show_message(self.show(83143, ("all",)))
        message = full
        self.assertEqual(list(message), self.SHOW_KEYS)
        self.assertEqual(message["uid"], prefixed_uid(83143))
        self.assertEqual(message["subject"], "Shared duplicate")
        self.assertEqual(
            message["message_id"], "<duplicate-4@fixture.example>"
        )
        self.assertEqual(message["from"]["name"], "Shared Sender")
        self.assertEqual(
            message["from"]["address"], "shared@fixture.example"
        )
        self.assertEqual(
            message["to"], [{"name": "Fixture User", "address": "me@fixture.example"}]
        )
        self.assertEqual(message["cc"], [])
        self.assertEqual(message["mailbox"], f"{ICLOUD_LABEL}/INBOX")
        self.assertFalse(message["is_read"])
        self.assertFalse(message["is_flagged"])
        self.assertFalse(message["has_attachments"])
        self.assertIn("Duplicate body from the inbox.", message["body_text"])
        self.assertFalse(message["body_truncated"])
        self.assertEqual(message["attachments"], [])
        self.assertFalse(message["partial"])
        self.assertTrue(message["readable"])
        self.assertEqual(
            set(message["headers"]),
            {"From", "To", "Cc", "Subject", "Date", "Message-ID"},
        )
        self.assertIn("Shared Sender", message["headers"]["From"])
        self.assertEqual(
            message["headers"]["Subject"], "Shared duplicate"
        )
        self.assertEqual(
            message["headers"]["Message-ID"], "<duplicate-4@fixture.example>"
        )
        self.assertTrue(message["headers"]["Date"])
        self.assertIsNotNone(message["source"]["location"])
        self.assertTrue(message["source"]["location"].endswith("83143.emlx"))
        self.assertFalse(message["source"]["partial"])
        self.assertEqual(result["warnings"], [])

    def test_show_partial_with_attachment(self) -> None:
        message = run_show_message(self.show(79658, ("all",)))
        self.assertTrue(message["partial"])
        self.assertTrue(message["source"]["partial"])
        self.assertTrue(message["source"]["location"].endswith("79658.partial.emlx"))
        self.assertIn("Adjuntamos la factura", message["body_text"])
        self.assertEqual(
            message["attachments"],
            [{"index": 1, "name": "factura-79658.pdf", "cached_path": None}],
        )
        self.assertTrue(message["has_attachments"])

    def test_show_html_only_body(self) -> None:
        message = run_show_message(self.show(83200, ("all",)))
        self.assertTrue(message["readable"])
        self.assertIn("There is no plain text part", message["body_text"])
        self.assertNotIn("<html", message["body_text"])

    def test_show_missing_emlx(self) -> None:
        result = self.show(83170, ("all",))
        message = run_show_message(result)
        self.assertFalse(message["readable"])
        self.assertEqual(message["body_text"], "")
        self.assertIsNone(message["source"]["location"])
        self.assertIn("W_EMLX_MISSING", warning_codes(result["warnings"]))

    def test_show_corrupt_emlx(self) -> None:
        result = self.show(83180, ("all",))
        message = run_show_message(result)
        self.assertFalse(message["readable"])
        self.assertEqual(message["body_text"], "")
        self.assertIn("W_EMLX_CORRUPT", warning_codes(result["warnings"]))

    def test_ut_sr_11_02_declared_account_folder_outside_mailbox_list_succeeds(self) -> None:
        """UT-SR-11.02: a uid of a declared account outside ``mailbox_list`` succeeds."""
        message = run_show_message(self.show(83160, ("all",)))
        self.assertEqual(message["mailbox"], f"{GMAIL_LABEL}/[Gmail]/All Mail")
        self.assertTrue(message["readable"])

    def test_ut_sr_11_03_without_declared_accounts_is_not_in_scope(self) -> None:
        """UT-SR-11.03: no declared accounts, or an undeclared account: E_ACCOUNT_NOT_IN_SCOPE."""
        self.use_config("")
        with self.assertRaises(MailqueryError) as context:
            self.show(2714)
        self.assertEqual(context.exception.code, "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertEqual(context.exception.exit_code, 2)
        self.assertTrue(context.exception.hint)

        self.use_config(ICLOUD_ONLY)  # 83160 lives in the undeclared Gmail account
        with self.assertRaises(MailqueryError) as context:
            self.show(83160)
        self.assertEqual(context.exception.code, "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertTrue(context.exception.hint)

    def test_ut_sr_11_04_unknown_uid_is_not_found(self) -> None:
        """UT-SR-11.04: a uid that does not exist is E_USAGE "was not found"."""
        for uid in (99999, 12345):  # orphan .emlx (no row) and unknown uid
            with self.subTest(uid=uid):
                with self.assertRaises(MailqueryError) as context:
                    self.show(uid)
                self.assertEqual(context.exception.code, "E_USAGE")
                self.assertEqual(context.exception.exit_code, 2)
                self.assertIn("was not found", context.exception.message)
                self.assertTrue(context.exception.hint)

    def test_ut_sr_11_06_unknown_scope_account_fails_like_search(self) -> None:
        """UT-SR-11.06: an unknown account in ``[scope]`` gives search's error."""
        self.use_config(ICLOUD_ONLY + '\n[scope."apple_mail:Nobody (nobody@fixture.example)"]\n')
        with self.assertRaises(MailqueryError) as from_search:
            self.run_search()
        with self.assertRaises(MailqueryError) as from_show:
            self.show(2714)  # lives in iCloud, not in the unknown account
        self.assertNotEqual(from_show.exception.code, "E_USAGE")
        self.assertEqual(from_show.exception.code, from_search.exception.code)
        self.assertEqual(from_show.exception.exit_code, from_search.exception.exit_code)

    def test_ut_sr_11_07_missing_mailbox_list_folder_fails_like_search(self) -> None:
        """UT-SR-11.07: a ``mailbox_list`` folder that does not exist is E_MAILBOX_NOT_FOUND."""
        self.use_config(f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["NoSuchFolder"]\n')
        with self.assertRaises(MailqueryError) as from_search:
            self.run_search()
        self.assertEqual(from_search.exception.code, "E_MAILBOX_NOT_FOUND")
        with self.assertRaises(MailqueryError) as from_show:
            self.show(2714)  # INBOX message, not in the missing folder
        self.assertEqual(from_show.exception.code, "E_MAILBOX_NOT_FOUND")

    def test_ut_sr_11_08_body_limit_is_20000_characters(self) -> None:
        """UT-SR-11.08: bodies of 20,000 and 20,001 characters: body_truncated false / true."""
        fx = build_store()
        self.addCleanup(fx.cleanup)
        write_config(fx.home, DEFAULT_CONFIG)
        registry = BackendRegistry(entry_points=[apple_mail_entry(fx)])
        config = load_config(fx.home, registry=registry)
        for length, truncated in ((20_000, False), (20_001, True)):
            with self.subTest(length=length):
                message = dataclasses.replace(fx.message(83143), body="a" * length)
                make_fixtures._write_emlx_files(fx.mail_root, message, fx.now)
                result = search.run_show(
                    config, prefixed_uid(83143), registry=registry
                )
                shown = run_show_message(result)
                self.assertEqual(len(shown["body_text"]), 20_000)
                self.assertIs(shown["body_truncated"], truncated)
                self.assertEqual(warning_codes(result["warnings"]), [])


class ShowExtendedTest(ExtendedSearchFixtureTest):
    """``show`` over the extended store (deleted messages)."""

    def test_ut_sr_11_05_deleted_message_is_not_found(self) -> None:
        """UT-SR-11.05: the uid of a deleted message is E_USAGE "was not found"."""
        with self.assertRaises(MailqueryError) as context:
            search.run_show(self.config, prefixed_uid(UID_DELETED), registry=self.registry())
        self.assertEqual(context.exception.code, "E_USAGE")
        self.assertIn("was not found", context.exception.message)


# --------------------------------------------------------------------------- #
# mailboxes
# --------------------------------------------------------------------------- #


class MailboxesTest(SearchFixtureTest):
    """Mailbox catalog grouped by account, with counters and included flags on request."""

    EXPECTED_MAILBOXES = {
        (ACCOUNT_ICLOUD, "INBOX"): (8, 3, True),
        (ACCOUNT_ICLOUD, "Facturas"): (1, 0, True),
        (ACCOUNT_ICLOUD, "Archivo"): (1, 0, True),
        (ACCOUNT_GMAIL, "INBOX"): (2, 1, True),
        (ACCOUNT_GMAIL, "[Gmail]/All Mail"): (3, 1, False),
        (ACCOUNT_GMAIL, "[Gmail]/Important"): (0, 0, False),
        (ACCOUNT_LOCAL, "Recovered Messages"): (0, 0, False),
    }

    def mailboxes(self, fields=None) -> dict:
        return search.run_mailboxes(self.config, registry=self.registry(), fields=fields)

    def folders(self, payload: dict) -> dict:
        return {
            (account["uuid"], entry["path"]): entry
            for account in payload["accounts"]
            for entry in account["mailboxes"]
        }

    def test_result_shape(self) -> None:
        result = self.mailboxes()
        self.assertEqual(
            set(result), {"accounts", "warnings"}
        )
        self.assertEqual(len(result["accounts"]), 3)
        for account in result["accounts"]:
            self.assertEqual(
                list(account), ["uuid", "label", "email", "declared", "mailboxes"]
            )
            self.assertTrue(account["declared"])
            for mailbox in account["mailboxes"]:
                self.assertEqual(list(mailbox), ["path", "included"])
        self.assertEqual(len(self.folders(result)), 7)
        self.assertEqual(result["warnings"], [])

    def test_declared_accounts_and_recalculated_counters(self) -> None:
        result = self.mailboxes(fields=("name", "url", "total", "unread"))
        self.assertEqual(
            [account["uuid"] for account in result["accounts"]],
            [ACCOUNT_ICLOUD, ACCOUNT_GMAIL, ACCOUNT_LOCAL],
        )
        actual = {
            (account["uuid"], entry["path"]): (
                entry["total"],
                entry["unread"],
                entry["included"],
            )
            for account in result["accounts"]
            for entry in account["mailboxes"]
        }
        self.assertEqual(actual, self.EXPECTED_MAILBOXES)
        # The fake counters stored in the fixture must be ignored.
        gmail_inbox = self.folders(result)[(ACCOUNT_GMAIL, "INBOX")]
        self.assertEqual(gmail_inbox["total"], 2)
        self.assertEqual(gmail_inbox["unread"], 1)
        self.assertEqual(gmail_inbox["name"], "INBOX")
        self.assertTrue(gmail_inbox["url"].startswith("imap://"))

    def test_included_flags_follow_config_scope(self) -> None:
        self.use_config(ICLOUD_WITH_FACTURAS)
        result = self.mailboxes()
        included = {
            (account["uuid"], mailbox["path"]): mailbox["included"]
            for account in result["accounts"]
            for mailbox in account["mailboxes"]
        }
        self.assertTrue(included[(ACCOUNT_ICLOUD, "INBOX")])
        self.assertTrue(included[(ACCOUNT_ICLOUD, "Facturas")])
        self.assertFalse(included[(ACCOUNT_ICLOUD, "Archivo")])
        self.assertFalse(included[(ACCOUNT_GMAIL, "INBOX")])
        declared = {
            account["uuid"]: account["declared"]
            for account in result["accounts"]
        }
        self.assertTrue(declared[ACCOUNT_ICLOUD])
        self.assertFalse(declared[ACCOUNT_GMAIL])
        self.assertFalse(declared[ACCOUNT_LOCAL])

    def test_no_accounts_warning(self) -> None:
        self.use_config("")
        result = self.mailboxes()
        self.assertEqual(warning_codes(result["warnings"]), ["W_NO_ACCOUNTS"])
        self.assertTrue(
            all(account["declared"] is False for account in result["accounts"])
        )
        self.assertTrue(
            all(
                mailbox["included"] is False
                for account in result["accounts"]
                for mailbox in account["mailboxes"]
            )
        )

    def test_account_labels_unavailable(self) -> None:
        self.use_config(f'[scope."apple_mail:{ACCOUNT_ICLOUD}"]\n')
        self.backend._labels = AccountLabels(
            self.fx.root / "missing-accounts.sqlite",
            tmp_dir=self.fx.home / "tmp",
        )
        result = self.mailboxes()
        self.assertEqual(
            warning_codes(result["warnings"]),
            ["W_ACCOUNT_LABELS_UNAVAILABLE"],
        )
        for account in result["accounts"]:
            self.assertEqual(account["label"], account["uuid"])
            self.assertIsNone(account["email"])


# --------------------------------------------------------------------------- #
# body in search / new (PRD 12.5)
# --------------------------------------------------------------------------- #


BODY_UNREADABLE_SMIME = "W_BODY_UNREADABLE: S/MIME {kind} content is not supported"


class SearchBodyTest(SearchFixtureTest):
    """``body`` object and body warnings of ``search`` (UT-SR-05)."""

    SHARED = ("Shared duplicate",)  # uid 83143: a normal readable message

    def isolated(self) -> tuple[FixturePaths, object, Config, BackendRegistry]:
        """A private store so a test may rewrite ``.emlx`` files."""
        fx = build_store()
        self.addCleanup(fx.cleanup)
        write_config(fx.home, DEFAULT_CONFIG)
        store = open_store(mail_root=fx.mail_root, tmp_root=fx.home / "tmp")
        self.addCleanup(store.close)
        registry = BackendRegistry(entry_points=[apple_mail_entry(fx)])
        return fx, store, load_config(fx.home, registry=registry), registry

    def search_shared(self) -> dict:
        return self.run_search(subject=self.SHARED)

    def test_ut_sr_05_01_unopenable_emlx_is_unavailable_and_unreadable(self) -> None:
        """UT-SR-05.01: an .emlx that cannot be opened gives false/false/false."""
        denied = PermissionError(1, "Operation not permitted")
        with mock.patch("mailquery_plugins.apple_mail.emlx.parse_emlx", side_effect=denied):
            result = self.search_shared()
        self.assertEqual(
            result["messages"][0]["body"],
            {
                "available": False,
                "readable": False,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertEqual(warning_codes(result["warnings"]), ["W_BODY_UNREADABLE"])

    def test_ut_sr_05_02_unresolvable_path_is_unavailable_and_unreadable(self) -> None:
        """UT-SR-05.02: a path that cannot be resolved gives false/false/false."""
        with mock.patch(
            "mailquery_plugins.apple_mail.emlx.resolve_path", side_effect=RuntimeError("boom")
        ):
            result = self.search_shared()
        self.assertEqual(
            result["messages"][0]["body"],
            {
                "available": False,
                "readable": False,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertEqual(warning_codes(result["warnings"]), ["W_BODY_UNREADABLE"])

    def test_ut_sr_05_03_message_without_mailbox_is_unavailable_and_unreadable(self) -> None:
        """UT-SR-05.03: a message without a folder gives false/false/false."""
        row = {"uid": 83143, "mailbox_id": 0}
        body = search_plugins.load_body(self.backend, row, with_details=True)
        self.assertEqual(search._body_snippet(body.text, "neutralize"), "")
        self.assertEqual(
            search._body_payload(body, body.text, "neutralize"),
            {
                "available": False,
                "readable": False,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertIsNone(body.source["location"])
        self.assertEqual(warning_codes(body.warnings), ["W_BODY_UNREADABLE"])

    def test_ut_sr_05_04_recoverable_corrupt_emlx_is_readable_with_corrupt_warning(self) -> None:
        """UT-SR-05.04: a recoverable corrupt .emlx gives true/true/false + W_EMLX_CORRUPT."""
        fx, store, config, registry = self.isolated()
        message = fx.message(83143)
        target = None
        for mailbox in store.mailboxes:
            target = emlx.resolve_path(store, mailbox, 83143)
            if target is not None:
                break
        self.assertIsNotNone(target)
        target.write_bytes(
            b"this-is-not-a-length\n"
            b"From: Recoverable <recover@fixture.example>\r\n"
            b"Subject: Recovered\r\n"
            b"\r\n"
            b"Recovered body.\r\n"
        )
        result = search.run_search(
            config,
            search.Filters(subject=(message.subject,)),
            registry=registry,
            fields=("all",),
        )
        self.assertEqual(
            result["messages"][0]["body"],
            {
                "available": True,
                "readable": True,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertEqual(warning_codes(result["warnings"]), ["W_EMLX_CORRUPT"])

    def test_ut_sr_05_07_snippet_truncation_boundary_is_200_characters(self) -> None:
        """UT-SR-05.07: bodies of 200 and 201 characters: body.truncated false / true."""
        fx, store, config, registry = self.isolated()
        for length, truncated in ((200, False), (201, True)):
            with self.subTest(length=length):
                message = dataclasses.replace(fx.message(83143), body="a" * length)
                make_fixtures._write_emlx_files(fx.mail_root, message, fx.now)
                result = search.run_search(
                    config,
                    search.Filters(subject=self.SHARED),
                    registry=registry,
                    fields=("all",),
                )
                body = result["messages"][0]["body"]
                self.assertIs(body["truncated"], truncated)
                self.assertTrue(body["available"])
                self.assertTrue(body["readable"])

    def test_ut_sr_05_08_html_without_text_is_readable_with_empty_snippet(self) -> None:
        """UT-SR-05.08: HTML with no text gives true/true, empty snippet, W_HTML_NO_TEXT."""
        fx, store, config, registry = self.isolated()
        message = dataclasses.replace(
            fx.message(83200),
            body=None,
            html="<html><head><style>p{}</style></head><body><p> </p></body></html>",
        )
        make_fixtures._write_emlx_files(fx.mail_root, message, fx.now)
        result = search.run_search(
            config,
            search.Filters(subject=(message.subject,)),
            registry=registry,
            fields=("all",),
        )
        found = [m for m in result["messages"] if m["uid"] == prefixed_uid(83200)]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["snippet"], "")
        self.assertEqual(
            found[0]["body"],
            {
                "available": True,
                "readable": True,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertEqual(warning_codes(result["warnings"]), ["W_HTML_NO_TEXT"])


class SearchBodySmimeTest(ExtendedSearchFixtureTest):
    """S/MIME bodies in ``search`` (UT-SR-05.05, .06) over the extended store."""

    def smime_result(self, uid: int, subject: str) -> tuple[dict, dict]:
        result = self.run_search(subject=(subject,))
        return self.message_by_uid(result, uid), result

    def test_ut_sr_05_05_encrypted_smime_is_available_but_unreadable(self) -> None:
        """UT-SR-05.05: encrypted S/MIME gives true/false/false and only W_BODY_UNREADABLE."""
        message, result = self.smime_result(UID_SMIME_ENCRYPTED, "Encrypted S/MIME")
        self.assertEqual(
            message["body"],
            {
                "available": True,
                "readable": False,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertEqual(
            result["warnings"],
            [
                BODY_UNREADABLE_SMIME.format(kind="encrypted")
                + f" in apple_mail:{UID_SMIME_ENCRYPTED}"
            ],
        )

    def test_ut_sr_05_06_signed_smime_is_available_but_unreadable(self) -> None:
        """UT-SR-05.06: signed S/MIME gives true/false/false and only W_BODY_UNREADABLE."""
        message, result = self.smime_result(UID_SMIME_SIGNED, "Signed S/MIME")
        self.assertEqual(
            message["body"],
            {
                "available": True,
                "readable": False,
                "partial": False,
                "truncated": False,
                "quoted_chars": 0,
            },
        )
        self.assertEqual(
            result["warnings"],
            [
                BODY_UNREADABLE_SMIME.format(kind="signed")
                + f" in apple_mail:{UID_SMIME_SIGNED}"
            ],
        )


class LabelsUnavailableTest(SearchFixtureTest):
    """``W_ACCOUNT_LABELS_UNAVAILABLE`` in data commands (UT-SR-06)."""

    def setUp(self) -> None:
        super().setUp()
        with accounts_db_unavailable() as missing:
            self.backend._labels = AccountLabels(missing, tmp_dir=self.fx.home / "tmp")
        self.backend._labels_warning_emitted = False
        # Labels are unavailable, so the scope is declared by UUID.
        self.use_config(f'[scope."apple_mail:{ACCOUNT_ICLOUD}"]\n')

    def test_ut_sr_06_01_search_warns_that_labels_are_unavailable(self) -> None:
        """UT-SR-06.01: search carries W_ACCOUNT_LABELS_UNAVAILABLE."""
        result = self.run_search(subject=("Shared duplicate",))
        self.assertEqual(self.uids(result), [prefixed_uid(83143)])
        self.assertEqual(warning_codes(result["warnings"]), ["W_ACCOUNT_LABELS_UNAVAILABLE"])

    def test_ut_sr_06_02_show_warns_that_labels_are_unavailable(self) -> None:
        """UT-SR-06.02: show carries W_ACCOUNT_LABELS_UNAVAILABLE."""
        result = search.run_show(
            self.config, prefixed_uid(83143), registry=self.registry()
        )
        self.assertEqual(warning_codes(result["warnings"]), ["W_ACCOUNT_LABELS_UNAVAILABLE"])

    def test_ut_sr_06_03_first_run_of_new_warns_labels_before_first_run(self) -> None:
        """UT-SR-06.03: first new run: labels warning first of the scope ones, W_FIRST_RUN last."""
        result = search.run_new(
            self.config,
            self.fresh_state(),
            registry=self.registry(),
            peek=True,
            fields=("all",),
        )
        codes = warning_codes(result["warnings"])
        self.assertEqual(codes[0], "W_ACCOUNT_LABELS_UNAVAILABLE")
        self.assertEqual(codes[-1], "W_FIRST_RUN")
        self.assertEqual(codes.count("W_ACCOUNT_LABELS_UNAVAILABLE"), 1)


class ShowAttachmentsUnreadableTest(ExtendedSearchFixtureTest):
    """``show`` attachments when the body cannot be read (UT-SR-12)."""

    def show(self, uid: int) -> dict:
        return search.run_show(self.config, prefixed_uid(uid), registry=self.registry())

    def test_ut_sr_12_01_missing_emlx_takes_names_from_the_index_and_warns(self) -> None:
        """UT-SR-12.01: absent .emlx with index attachments: ``{index, name, cached_path}`` + warning."""
        result = self.show(UID_MISSING_EMLX_ATTACH)
        self.assertEqual(
            run_show_message(result)["attachments"],
            [{"index": 1, "name": "ghost.pdf", "cached_path": None}],
        )
        self.assertEqual(
            warning_codes(result["warnings"]),
            ["W_EMLX_MISSING", "W_ATTACHMENTS_UNAVAILABLE"],
        )
        # Encrypted S/MIME is the exception: [] and only the body warning.
        encrypted = self.show(UID_SMIME_ENCRYPTED)
        self.assertEqual(run_show_message(encrypted)["attachments"], [])
        self.assertEqual(
            encrypted["warnings"],
            [
                BODY_UNREADABLE_SMIME.format(kind="encrypted")
                + f" in apple_mail:{UID_SMIME_ENCRYPTED}"
            ],
        )

    def test_ut_sr_12_02_signed_smime_without_index_row_has_no_attachments(self) -> None:
        """UT-SR-12.02: signed S/MIME without an attachments row: [] and no warning."""
        result = self.show(UID_SMIME_SIGNED)
        self.assertEqual(run_show_message(result)["attachments"], [])
        self.assertEqual(
            result["warnings"],
            [
                BODY_UNREADABLE_SMIME.format(kind="signed")
                + f" in apple_mail:{UID_SMIME_SIGNED}"
            ],
        )


class _LockedConnection:
    """Connection proxy whose ``execute`` fails as a locked database does.

    ``failures`` is the number of ``execute`` calls that raise ``database is
    locked`` before the real connection answers (``None`` = always).
    """

    def __init__(self, real: sqlite3.Connection, failures: int | None) -> None:
        self._real = real
        self.failures = failures
        self.attempts = 0

    def execute(self, sql: str, params=()):
        self.attempts += 1
        if self.failures is None or self.failures > 0:
            if self.failures is not None:
                self.failures -= 1
            raise sqlite3.OperationalError("database is locked")
        return self._real.execute(sql, params)

    def __getattr__(self, name: str):
        return getattr(self._real, name)


class DatabaseLockedTest(SearchFixtureTest):
    """UT-SR-13: queries and the folder catalog retry once on a locked database."""

    def lock(self, failures: int | None) -> _LockedConnection:
        self.store.mailboxes  # load the catalog while the database is not locked
        proxy = _LockedConnection(self.store.connection, failures)
        self.store.connection = proxy
        return proxy

    def test_ut_sr_13_01_query_locked_once_succeeds_after_one_retry(self) -> None:
        """UT-SR-13.01: a query locked once succeeds after a retry at 100 ms."""
        proxy = self.lock(1)
        with mock.patch("time.sleep") as sleep:
            result = self.run_search()
        self.assertEqual(self.uids(result), DEFAULT_UIDS)
        sleep.assert_called_once_with(0.1)
        self.assertGreater(proxy.attempts, 1)

    def test_ut_sr_13_02_persistent_lock_is_db_busy_with_hint(self) -> None:
        """UT-SR-13.02: a persistent lock => E_DB_BUSY, exit 5, non-empty hint, one retry."""
        proxy = self.lock(None)
        with mock.patch("time.sleep") as sleep:
            with self.assertRaises(MailqueryError) as context:
                self.run_search()
        self.assertEqual(context.exception.code, "E_CLIENT_BUSY")
        self.assertEqual(context.exception.exit_code, 5)
        self.assertTrue(context.exception.hint)
        sleep.assert_called_once_with(0.1)
        self.assertEqual(proxy.attempts, 2)

    def test_ut_sr_13_03_locked_folder_catalog_is_db_busy(self) -> None:
        """UT-SR-13.03: the folder catalog locked => E_DB_BUSY (after one retry)."""
        proxy = self.lock(None)
        self.store._mailboxes = None
        with mock.patch("time.sleep") as sleep:
            with self.assertRaises(MailqueryError) as context:
                search.run_mailboxes(self.config, registry=self.registry())
        self.assertEqual(context.exception.code, "E_CLIENT_BUSY")
        self.assertEqual(context.exception.exit_code, 5)
        self.assertTrue(context.exception.hint)
        sleep.assert_called_once_with(0.1)
        self.assertEqual(proxy.attempts, 2)


class InboxDefinitionTest(ExtendedSearchFixtureTest):
    """UT-SR-14: INBOX is the top-level ``INBOX`` folder only (PRD A.5.3)."""

    def mailbox(self, rowid: int):
        return self.store.mailbox(rowid)

    def test_ut_sr_14_01_top_level_inbox_in_lowercase_is_inbox(self) -> None:
        """UT-SR-14.01: a top-level ``inbox`` in lowercase is INBOX."""
        from mailquery_plugins.apple_mail.store import _mailbox_from_row

        for url in ("imap://U/inbox", "imap://U/INBOX", "imap://U/Inbox"):
            with self.subTest(url=url):
                row = {"rowid": 1, "url": url}
                self.assertTrue(_mailbox_from_row(row, {}).is_inbox)
        self.assertTrue(self.mailbox(1).is_inbox)

    def test_ut_sr_14_02_nested_inbox_is_a_normal_folder(self) -> None:
        """UT-SR-14.02: ``Proyectos/Inbox`` is not INBOX, neither in is_inbox nor in the scope."""
        self.assertFalse(self.mailbox(20).is_inbox)
        self.assertFalse(self.mailbox(23).is_inbox)
        self.use_config(ICLOUD_ONLY)
        resolved = search._resolved_scope(self.config, {"apple_mail": self.backend})
        self.assertEqual(
            [mailbox["id"] for mailbox in resolved[0].mailboxes], [1]
        )
        result = self.run_search(subject=("Proyectos inbox item",))
        self.assertEqual(self.uids(result), [])


class DuplicatesExtendedTest(ExtendedSearchFixtureTest):
    """UT-SR-15: dedupe with the extended fixture."""

    def test_ut_sr_15_01_normal_folder_wins_over_the_aggregate_mailbox(self) -> None:
        """UT-SR-15.01: duplicate in a normal folder and an aggregate => the normal folder."""
        self.use_config(DEDUPE_CONFIG)
        result = self.run_search(subject=("Aggregate duplicate",))
        self.assertEqual(self.uids(result), [prefixed_uid(make_fixtures.UID_DUP_FOLDER)])
        message = result["messages"][0]
        self.assertEqual(message["duplicate_count"], 2)
        self.assertEqual(message["mailbox"], f"{ICLOUD_LABEL}/Facturas")

    def test_ut_sr_15_02_global_message_id_zero_is_unique(self) -> None:
        """UT-SR-15.02: global_message_id 0 => unique message, duplicate_count 1."""
        result = self.run_search(subject=("Global id zero",))
        self.assertEqual(self.uids(result), [prefixed_uid(make_fixtures.UID_GLOBAL_ZERO)])
        self.assertEqual(result["messages"][0]["duplicate_count"], 1)


class FolderReferenceTest(ExtendedSearchFixtureTest):
    """UT-SR-16: folder reference resolution (PRD 15.3)."""

    def set_catalog(self, mailboxes) -> None:
        mailboxes = tuple(mailboxes)
        self.store._mailboxes = mailboxes
        self.store._by_rowid = {mailbox.rowid: mailbox for mailbox in mailboxes}

    def reorder(self, first: list[int], drop: tuple[int, ...] = ()) -> dict:
        by_rowid = {mailbox.rowid: mailbox for mailbox in self.store.mailboxes}
        rest = [
            mailbox
            for rowid, mailbox in by_rowid.items()
            if rowid not in first and rowid not in drop
        ]
        self.set_catalog([by_rowid[rowid] for rowid in first] + rest)
        return by_rowid

    def test_ut_sr_16_01_inbox_is_always_the_account_inbox(self) -> None:
        """UT-SR-16.01: with ``Proyectos/Inbox`` in the account, INBOX is the account inbox."""
        self.assertEqual(self.store.resolve_mailbox(ACCOUNT_ICLOUD, "INBOX").rowid, 1)
        self.assertEqual(self.store.resolve_mailbox(ACCOUNT_ICLOUD, "inbox").rowid, 1)
        # Even when the nested folder comes first in the catalog.
        self.reorder([20, 23])
        self.assertEqual(self.store.resolve_mailbox(ACCOUNT_ICLOUD, "INBOX").rowid, 1)
        # An account without an inbox does not resolve INBOX to another folder.
        self.assertIsNone(self.store.resolve_mailbox(ACCOUNT_LOCAL, "INBOX"))

    def test_ut_sr_16_02_include_mailbox_is_tried_in_block_order(self) -> None:
        """UT-SR-16.02: INBOX with two declared accounts => the one of the first block."""
        gmail_first = (
            f'[scope."apple_mail:{GMAIL_LABEL}"]\n\n[scope."apple_mail:{ICLOUD_LABEL}"]\n'
        )
        icloud_first = (
            f'[scope."apple_mail:{ICLOUD_LABEL}"]\n\n[scope."apple_mail:{GMAIL_LABEL}"]\n'
        )
        for config, expected in ((gmail_first, 5), (icloud_first, 1)):
            with self.subTest(expected=expected):
                self.use_config(config)
                resolved = search._resolved_scope(self.config, {"apple_mail": self.backend})
                selected = search._resolve_include_mailboxes(
                    {"apple_mail": self.backend}, resolved, ("INBOX",)
                )
                self.assertEqual([mailbox["id"] for mailbox in selected], [expected])

    def test_ut_sr_16_03_exact_path_or_url_beats_a_name_match(self) -> None:
        """UT-SR-16.03: an exact path or URL wins over another folder's name."""
        # Path: "Facturas" is the path of mailbox 2 and the name of 21 and 22.
        by_rowid = self.reorder([21, 22])
        self.assertEqual(
            self.store.resolve_mailbox(ACCOUNT_ICLOUD, "Facturas").rowid, 2
        )
        # URL: a folder whose name equals the URL of another folder comes first.
        target = by_rowid[22]
        decoy = dataclasses.replace(by_rowid[21], rowid=99, name=target.url)
        self.set_catalog([decoy, *self.store.mailboxes])
        self.assertEqual(
            self.store.resolve_mailbox(ACCOUNT_ICLOUD, target.url).rowid, 22
        )

    def test_ut_sr_16_04_same_name_resolves_to_the_first_in_the_catalog(self) -> None:
        """UT-SR-16.04: two folders with the same name in different paths => the first of mailboxes."""
        self.assertEqual(
            self.store.resolve_mailbox(ACCOUNT_ICLOUD, "Facturas").rowid, 2
        )
        # Without the top-level one, "Facturas" is only a name: the catalog order decides.
        self.reorder([21, 22], drop=(2,))
        self.assertEqual(
            self.store.resolve_mailbox(ACCOUNT_ICLOUD, "Facturas").rowid, 21
        )
        self.reorder([22, 21], drop=(2,))
        self.assertEqual(
            self.store.resolve_mailbox(ACCOUNT_ICLOUD, "Facturas").rowid, 22
        )


class CanonicalFieldOrderTest(SearchFixtureTest):
    """UT-SR-17: canonical key order of the assembled message objects."""

    def test_ut_sr_17_01_search_row_keys_follow_the_canonical_order(self) -> None:
        """UT-SR-17.01: every ``search`` row has ``SEARCH_ROW_FIELDS`` keys in order."""
        result = search.run_search(
            self.config, search.Filters(), registry=self.registry(), fields=("all",)
        )
        self.assertEqual(len(result["messages"]), len(DEFAULT_UIDS))
        for message in result["messages"]:
            with self.subTest(uid=message["uid"]):
                self.assertEqual(list(message), list(search.SEARCH_ROW_FIELDS))

    def test_ut_sr_17_02_show_keys_follow_the_canonical_order(self) -> None:
        """UT-SR-17.02: the ``show`` message has ``SHOW_FIELDS`` keys in order."""
        synthetic = run_show_message(
            search.run_show(
                self.config, prefixed_uid(83143), registry=self.registry(), fields=("all",)
            )
        )
        self.assertEqual(list(synthetic), list(search.SHOW_FIELDS))
        self.assertEqual(list(self.outlook_show()), list(search.SHOW_FIELDS))

    def outlook_show(self) -> dict:
        """The ``show`` message over the in-memory Outlook double."""
        from tests.fakes import outlook as fk

        fake = fk.FakeOutlook.default()
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name)
        write_config(home, '[scope."outlook:ana.perez@example.com"]\n')
        registry = BackendRegistry(entry_points=[outlook_entry(home, fake)])
        uid = outlook_seed_uid(home, fake, "normal")
        return run_show_message(
            search.run_show(
                load_config(home, registry=registry),
                uid,
                registry=registry,
                fields=("all",),
            )
        )


def search_attachments_warning() -> str:
    return (
        "W_ATTACHMENTS_UNAVAILABLE: attachment names come from the "
        "envelope index; the message body could not be read"
    )



class MessageWarningUidTest(ExtendedSearchFixtureTest):
    """UT-SR-18: every warning of a message names its full uid."""

    def isolated(self) -> tuple[FixturePaths, object, Config, BackendRegistry]:
        """A private store so a test may rewrite ``.emlx`` files."""
        fx = build_store()
        self.addCleanup(fx.cleanup)
        write_config(fx.home, DEFAULT_CONFIG)
        store = open_store(mail_root=fx.mail_root, tmp_root=fx.home / "tmp")
        self.addCleanup(store.close)
        registry = BackendRegistry(entry_points=[apple_mail_entry(fx)])
        return fx, store, load_config(fx.home, registry=registry), registry

    def show(self, uid: int) -> dict:
        return search.run_show(self.config, prefixed_uid(uid), registry=self.registry())

    def snippet_search(self, subject: str) -> dict:
        return search.run_search(
            self.config,
            search.Filters(subject=(subject,)),
            registry=self.registry(),
            fields=("snippet",),
        )

    def snippet_new(self, age: timedelta = timedelta(days=10)) -> dict:
        state = self.seed_state(age=age)
        return search.run_new(
            self.config, state, registry=self.registry(), fields=("snippet",)
        )

    def test_ut_sr_18_01_show_names_the_full_uid_in_the_smime_warnings(self) -> None:
        """UT-SR-18.01: show quotes the prefixed uid in the two S/MIME body warnings."""
        for uid, kind in (
            (UID_SMIME_ENCRYPTED, "encrypted"),
            (UID_SMIME_SIGNED, "signed"),
        ):
            with self.subTest(kind=kind):
                shown = self.show(uid)
                self.assertEqual(
                    shown["warnings"],
                    [
                        BODY_UNREADABLE_SMIME.format(kind=kind)
                        + f" in apple_mail:{uid}"
                    ],
                )

    def test_ut_sr_18_02_search_and_new_name_the_full_uid_in_the_same_warnings(self) -> None:
        """UT-SR-18.02: search and new deliver the same S/MIME texts as show."""
        for uid, kind, subject in (
            (UID_SMIME_ENCRYPTED, "encrypted", "Encrypted S/MIME"),
            (UID_SMIME_SIGNED, "signed", "Signed S/MIME"),
        ):
            with self.subTest(kind=kind):
                expected = [
                    BODY_UNREADABLE_SMIME.format(kind=kind) + f" in apple_mail:{uid}"
                ]
                found = self.snippet_search(subject)
                self.assertEqual(
                    [w for w in found["warnings"] if f"apple_mail:{uid}" in w], expected
                )
                fresh = self.snippet_new()
                self.assertEqual(
                    [w for w in fresh["warnings"] if f"apple_mail:{uid}" in w], expected
                )

    def test_ut_sr_18_03_html_without_text_names_the_full_uid(self) -> None:
        """UT-SR-18.03: W_HTML_NO_TEXT ends in `` in apple_mail:<uid>`` in the three commands."""
        fx, store, config, registry = self.isolated()
        message = dataclasses.replace(
            fx.message(83200),
            body=None,
            html="<html><head><style>p{}</style></head><body><p> </p></body></html>",
        )
        make_fixtures._write_emlx_files(fx.mail_root, message, fx.now)
        expected = [
            f"W_HTML_NO_TEXT: HTML body produced no plain text in apple_mail:{83200}"
        ]
        shown = search.run_show(
            config, prefixed_uid(83200), registry=registry
        )
        self.assertEqual(
            [w for w in shown["warnings"] if "W_HTML_NO_TEXT" in w], expected
        )
        found = search.run_search(
            config,
            search.Filters(subject=(message.subject,)),
            registry=registry,
            fields=("snippet",),
        )
        self.assertEqual(
            [w for w in found["warnings"] if "W_HTML_NO_TEXT" in w], expected
        )
        state = self.seed_state(age=timedelta(days=10))
        fresh = search.run_new(
            config, state, registry=registry, fields=("snippet",)
        )
        self.assertEqual(
            [w for w in fresh["warnings"] if "W_HTML_NO_TEXT" in w], expected
        )

    def test_ut_sr_18_04_missing_emlx_names_the_full_uid(self) -> None:
        """UT-SR-18.04: W_EMLX_MISSING names ``apple_mail:<uid>`` in the three commands."""
        expected = [
            f"W_EMLX_MISSING: no .emlx file for uid apple_mail:{UID_MISSING_EMLX_ATTACH}"
        ]
        shown = self.show(UID_MISSING_EMLX_ATTACH)
        self.assertEqual([w for w in shown["warnings"] if "W_EMLX_MISSING" in w], expected)
        found = self.snippet_search("Missing emlx with attachment row")
        self.assertEqual([w for w in found["warnings"] if "W_EMLX_MISSING" in w], expected)
        fresh = self.snippet_new(age=timedelta(days=14))
        self.assertEqual(
            [
                w
                for w in fresh["warnings"]
                if f"apple_mail:{UID_MISSING_EMLX_ATTACH}" in w
            ],
            expected,
        )

    def test_ut_sr_18_05_corrupt_emlx_names_the_full_uid_once(self) -> None:
        """UT-SR-18.05: W_EMLX_CORRUPT and W_BODY_UNREADABLE name the full uid once."""
        fx, store, config, registry = self.isolated()
        for uid, payload in (
            (83143, b"this-is-not-a-length\nFrom: a@b.example\r\n\r\nRecovered.\r\n"),
            (83160, b"\x00\x01 not an emlx at all"),
        ):
            with self.subTest(uid=uid):
                target = None
                for mailbox in store.mailboxes:
                    target = emlx.resolve_path(store, mailbox, uid)
                    if target is not None:
                        break
                self.assertIsNotNone(target)
                target.write_bytes(payload)
                shown = search.run_show(
                    config, prefixed_uid(uid), registry=registry
                )
                for warning in shown["warnings"]:
                    self.assertIn(f"apple_mail:{uid}", warning)
                    self.assertNotIn(f"uid {uid} ", warning)
                    self.assertEqual(warning.count(f"apple_mail:{uid}"), 1)

    def test_ut_sr_18_06_attachments_unavailable_ends_in_the_full_uid(self) -> None:
        """UT-SR-18.06: W_ATTACHMENTS_UNAVAILABLE ends in `` in apple_mail:<uid>``."""
        shown = self.show(UID_MISSING_EMLX_ATTACH)
        expected = (
            "W_ATTACHMENTS_UNAVAILABLE: attachment names come from the envelope "
            "index; the message body could not be read"
            f" in apple_mail:{UID_MISSING_EMLX_ATTACH}"
        )
        self.assertIn(expected, shown["warnings"])

    def test_ut_sr_18_07_the_legacy_uid_names_the_prefixed_uid(self) -> None:
        """UT-SR-18.07: ``show <n>`` names ``apple_mail:<n>``, not the bare native id."""
        shown = search.run_show(
            self.config, prefixed_uid(UID_SMIME_SIGNED), registry=self.registry()
        )
        self.assertEqual(
            shown["warnings"],
            [
                BODY_UNREADABLE_SMIME.format(kind="signed")
                + f" in apple_mail:{UID_SMIME_SIGNED}"
            ],
        )

    def test_ut_sr_18_08_a_native_id_that_extends_another_is_not_rewritten(self) -> None:
        """UT-SR-18.08: ``uid 831430`` is not the native id of ``83143``; the uid is appended."""
        warning = (
            "W_BODY_NOT_LOCAL: only the headers of uid 831430 are stored locally; "
            "the body is never downloaded"
        )
        self.assertEqual(
            search._message_warning_uid(warning, "apple_mail:83143", "apple_mail:83143", ("83143",)),
            warning + " in apple_mail:83143",
        )

    def test_ut_sr_18_09_call_warnings_have_no_uid_and_content_warnings_do_not_change(self) -> None:
        """UT-SR-18.09: call warnings carry no uid; content warnings keep their text."""
        fx = build_store(body_samples=True)
        self.addCleanup(fx.cleanup)
        write_config(fx.home, DEFAULT_CONFIG)
        registry = BackendRegistry(entry_points=[apple_mail_entry(fx)])
        config = load_config(fx.home, registry=registry)
        shown = search.run_show(
            config, prefixed_uid(83304), registry=registry, fields=("body_text",)
        )
        content = [w for w in shown["warnings"] if w.startswith("W_EXTERNAL_LINKS")]
        self.assertEqual(
            content, ["W_EXTERNAL_LINKS: 1 external link(s) in apple_mail:83304"]
        )
        write_config(fx.home, f'[scope."apple_mail:{ACCOUNT_ICLOUD}"]\n')
        with accounts_db_unavailable() as missing:
            fixture = types.SimpleNamespace(mail_root=fx.mail_root, accounts_db=missing)
            registry = BackendRegistry(entry_points=[apple_mail_entry(fixture)])
            quiet_config = load_config(fx.home, registry=registry)
            call = search.run_show(
                quiet_config,
                prefixed_uid(83304),
                registry=registry,
                fields=("body_text",),
            )
        for warning in call["warnings"]:
            if warning.startswith("W_ACCOUNT_LABELS_UNAVAILABLE"):
                self.assertNotIn("uid ", warning)
                self.assertNotIn("apple_mail:", warning)

    def test_ut_sr_18_10_a_text_scan_does_not_warn_for_a_non_matching_row(self) -> None:
        """UT-SR-18.10: a body read only to filter --text does not warn for a non-matching row."""
        fx, store, config, registry = self.isolated()
        target = None
        for mailbox in store.mailboxes:
            target = emlx.resolve_path(store, mailbox, 83180)
            if target is not None:
                break
        self.assertIsNotNone(target)
        target.write_bytes(b"\x00 corrupt emlx without length")
        found = search.run_search(
            config,
            search.Filters(text=("no-such-term",)),
            registry=registry,
            fields=("snippet",),
        )
        self.assertEqual(found["messages"], [])
        self.assertNotIn("W_EMLX_CORRUPT", warning_codes(found["warnings"]))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()


class QuotedBodyTests(SearchFixtureTest):
    """UT-SR-20: quoted text removed from ``show``, ``search`` and ``new``."""

    UID = 2714

    def replace_body(
        self,
        uid: int = UID,
        *,
        html: str | None = None,
        body: str | None = None,
        reply: bool = True,
        missing: bool = False,
    ) -> None:
        """Rewrite one fixture message with another body and reply evidence."""
        message = self.fx.message(uid)
        headers = message.extra_headers
        if reply:
            headers = headers + (("In-Reply-To", "<parent@fixture.example>"),)
        message = dataclasses.replace(
            message,
            html=html,
            body=body,
            extra_headers=headers,
            missing_emlx=missing,
        )
        make_fixtures._write_emlx_files(self.fx.mail_root, message, self.fx.now)

    def shown(self, uid: int = UID, **kwargs: object) -> dict:
        payload = search.run_show(
            self.config, prefixed_uid(uid), registry=self.registry(), **kwargs
        )
        return run_show_message(payload)

    REPLY = (
        '<div>Yes.</div><div id="divRplyFwdMsg"><b>From:</b> A<br>'
        "<b>Sent:</b> today<br><b>To:</b> B<br>old conversation</div>"
    )

    def test_ut_sr_20_01_show_removes_the_quoted_text(self) -> None:
        """UT-SR-20.01: a reply delivers its new part and the placeholder count."""
        self.replace_body(html=self.REPLY)
        message = self.shown()
        self.assertEqual(message["body_text"], "Yes. [quoted text omitted: 42 chars]")
        self.assertEqual(message["quoted_chars"], 42)
        self.assertIs(message["body_truncated"], False)
        full = self.shown(keep_quoted=True)
        self.assertEqual(full["quoted_chars"], 0)
        self.assertIn("old conversation", full["body_text"])
        self.assertNotIn("quoted text omitted", full["body_text"])

    def test_ut_sr_20_02_search_and_new_snippets(self) -> None:
        """UT-SR-20.02: the snippet is cut, ``body.quoted_chars`` is reported, the cursor moves."""
        self.replace_body(html=self.REPLY)
        result = self.run_search(limit=10)
        message = self.message_by_uid(result, self.UID)
        self.assertEqual(message["snippet"], "Yes. [quoted text omitted: 42 chars]")
        self.assertEqual(message["body"]["quoted_chars"], 42)
        kept = search.run_search(
            self.config,
            search.Filters(limit=10),
            registry=self.registry(),
            fields=("all",),
            keep_quoted=True,
        )
        message = self.message_by_uid(kept, self.UID)
        self.assertIn("old conversation", message["snippet"])
        self.assertEqual(message["body"]["quoted_chars"], 0)
        store = self.fresh_state()
        first = search.run_new(self.config, store, registry=self.registry(), limit=10)
        second = search.run_new(self.config, store, registry=self.registry(), limit=10)
        self.assertGreaterEqual(len(first["messages"]), 1)
        self.assertEqual(second["messages"], [])
        bought = store.load()
        self.assertIsNotNone(bought.cursors["apple_mail"])
        kept_store = self.fresh_state()
        kept_first = search.run_new(
            self.config, kept_store, registry=self.registry(), limit=10, keep_quoted=True
        )
        kept_second = search.run_new(
            self.config, kept_store, registry=self.registry(), limit=10, keep_quoted=True
        )
        self.assertGreaterEqual(len(kept_first["messages"]), 1)
        self.assertEqual(kept_second["messages"], [])
        kept_cursor = kept_store.load().cursors["apple_mail"]
        bought_cursor = bought.cursors["apple_mail"]
        self.assertEqual(kept_cursor.last_uid, bought_cursor.last_uid)
        self.assertEqual(kept_cursor.last_date_received, bought_cursor.last_date_received)
        self.assertEqual(kept_cursor.emitted_uids, bought_cursor.emitted_uids)
        self.assertEqual(kept_cursor.lookback_seconds, bought_cursor.lookback_seconds)

    def test_ut_sr_20_03_show_body_limits_use_the_cut_text(self) -> None:
        """UT-SR-20.03: four replies with 30,000 quoted characters fit in one response."""
        quoted = "q" * 30_000
        for uid in (2714, 79658, 83150, 83170):
            self.replace_body(
                uid,
                html=(
                    "<div>" + "o" * 100 + "</div><div id=\"divRplyFwdMsg\">"
                    "<b>From:</b> A<br><b>Sent:</b> today<br><b>To:</b> B<br>"
                    + quoted
                    + "</div>"
                )
            )
        uids = (2714, 79658, 83150, 83170)
        cut = [
            search.run_show(
                self.config, prefixed_uid(uid), registry=self.registry()
            )["message"]
            for uid in uids
        ]
        self.assertTrue(all(message["body_truncated"] is False for message in cut))
        self.assertTrue(all(message["quoted_chars"] > 30_000 for message in cut))
        kept = [
            search.run_show(
                self.config, prefixed_uid(uid), registry=self.registry(), keep_quoted=True
            )["message"]
            for uid in uids
        ]
        self.assertEqual(
            [message["body_truncated"] for message in kept], [True, True, True, True]
        )

    def test_ut_sr_20_04_unreadable_body_and_body_without_own_text(self) -> None:
        """UT-SR-20.04: an unreadable body and a body that is only a quote remove nothing."""
        only_quote = '<blockquote type="cite">quoted text</blockquote>'
        self.replace_body(html=only_quote)
        message = self.shown()
        self.assertEqual(message["quoted_chars"], 0)
        self.assertIn("quoted text", message["body_text"])
        self.replace_body(missing=True)
        self.assertEqual(self.shown()["quoted_chars"], 0)

    def test_ut_sr_20_05_body_limit_stops_before_the_placeholder(self) -> None:
        """UT-SR-20.05: the 20,000-character limit never splits a placeholder."""
        self.replace_body(
            html=(
                "<div>" + "o" * 19_990 + "</div><div id=\"divRplyFwdMsg\">"
                "<b>From:</b> A<br><b>Sent:</b> today<br><b>To:</b> B<br>"
                + "q" * 500
                + "</div><div>tail</div>"
            )
        )
        message = self.shown()
        self.assertIs(message["body_truncated"], True)
        self.assertEqual(message["body_text"], "o" * 19_990 + " ")
        self.assertEqual(message["quoted_chars"], 531)

    def test_ut_sr_20_06_reply_evidence_and_forwarding(self) -> None:
        """UT-SR-20.06: a separator needs a reply prefix and a forwarding subject keeps the body."""
        html = (
            "<div>own</div><hr><div><b>From:</b> A<br><b>Sent:</b> today"
            "<br><b>To:</b> B</div><div>quoted tail</div>"
        )
        self.replace_body(html=html, reply=False)
        self.assertEqual(self.shown()["quoted_chars"], 0)
        self.replace_body(html=html)
        self.assertGreater(self.shown()["quoted_chars"], 0)
        self.replace_body(html=self.REPLY)
        self.assertEqual(self.shown()["quoted_chars"], 42)
        self.assertEqual(self.shown(keep_quoted=True)["quoted_chars"], 0)


# --------------------------------------------------------------------------- #
# UT-SR-21 — top of bytes in ``search`` and ``new``
# --------------------------------------------------------------------------- #


_BYTES_CONFIG = f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]\n[commands.search]\nmax_age = "none"\n'
_BYTES_BASE = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
_BYTES_WARNING = "W_RESULTS_TRUNCATED: {n} more message(s) omitted by --max-bytes"
_SEARCH_LIMIT_HINT = (
    "pass --cursor with next_cursor to continue, or narrow the filters / raise --limit"
)
_SEARCH_BYTES_HINT = (
    "pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes"
)
_NEW_BYTES_HINT = (
    "raise --max-bytes, reduce --fields or process the mail across several runs"
)


def _with_since(argv: list[str]) -> list[str]:
    """Add the mandatory ``--since 1y`` to a ``search`` argv that lacks it."""
    argv = list(argv)
    if "search" in argv and "--since" not in argv:
        index = argv.index("search")
        argv[index + 1 : index + 1] = ["--since", "1y"]
    return argv


def _bytes_row(
    native_id: str,
    *,
    seconds_ago: float,
    subject: str,
    sender: tuple[str, str | None] = ("Plugin", "plugin@example.com"),
    warnings: tuple[str, ...] = (),
    dated: bool = True,
    **overrides: object,
) -> dict:
    """One row of the plugin double, relative to the fixed ``_BYTES_BASE`` clock."""
    date = _BYTES_BASE - timedelta(seconds=seconds_ago)
    stamp = float(date.timestamp())
    row = dict(PLUGIN_DEFAULT_ROWS[0])
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": subject,
            "sender_name": sender[0],
            "sender_address": sender[1],
            "date_received": stamp if dated else None,
            "date_sent": stamp if dated else None,
            "has_attachments": False,
            "read": 0,
            "warnings": list(warnings),
        }
    )
    row.update(overrides)
    return row


class MaxBytesSearchTests(unittest.TestCase):
    """UT-SR-21: ``--max-bytes`` in ``search`` and ``new`` over the plugin double."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        write_config(self.home, _BYTES_CONFIG)
        self.addCleanup(cli_mod.close_logging_handlers)

    # -- helpers ----------------------------------------------------------- #

    def _run(self, argv: list[str], plugin: FakePluginBackend):
        argv = _with_since(argv)
        registry = BackendRegistry(
            entry_points=[
                *internal_entry_points(),
                FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin),
            ],
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, raw, (json.loads(raw) if raw.strip() else None)

    def _ok(self, argv: list[str], plugin: FakePluginBackend) -> tuple[str, dict]:
        code, raw, payload = self._run(argv, plugin)
        self.assertEqual(code, 0, f"{argv}: {payload}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return raw, payload

    @staticmethod
    def _size(raw: str) -> int:
        return len(raw.encode("utf-8"))

    def _rows(self, count: int, *, subject: str = "Facturación 📧 contrato número {i}") -> list[dict]:
        return [
            _bytes_row(f"m{index:02d}", seconds_ago=60 * (count - index), subject=subject.format(i=index))
            for index in range(count)
        ]

    def _seed_cursor(self, *, last_uid: str, last_date_received: float) -> None:
        write_state(
            self.home,
            {
                "schema": 3,
                "cursors": {
                    PLUGIN_DRIVER: {
                        "last_date_received": int(last_date_received),
                        "last_uid": prefixed_uid(last_uid, PLUGIN_DRIVER),
                        "lookback_seconds": 600,
                        "emitted_uids": [],
                    }
                },
            },
        )

    def _smallest_n(self, prefix: list[str], count: int, plugin: FakePluginBackend) -> int:
        """Smallest ``--max-bytes`` that delivers at least ``count`` rows."""
        low, high = 4096, 400_000
        while low < high:
            middle = (low + high) // 2
            _raw, payload = self._ok([*prefix, "--max-bytes", str(middle)], plugin)
            if int(payload["count"]) >= count:
                high = middle
            else:
                low = middle + 1
        return low

    # -- cases ------------------------------------------------------------- #

    def test_ut_sr_21_01_search_cuts_multibyte_rows_and_offers_until(self) -> None:
        """UT-SR-21.01: UTF-8 cut with accents and emojis, indented and compact."""
        plugin = FakePluginBackend(rows=self._rows(12, subject="Facturación 📧 número {i} " + "ñ" * 400))
        raw, payload = self._ok(["search", "--since", "1y", "--max-bytes", "4096"], plugin)
        self.assertLessEqual(self._size(raw), 4096)
        self.assertIs(payload["truncated"], True)
        self.assertGreaterEqual(payload["count"], 1)
        self.assertLess(payload["count"], 12)
        self.assertEqual(payload["count"], len(payload["messages"]))
        expected = _BYTES_WARNING.format(n=12 - payload["count"])
        self.assertIn(expected, payload["warnings"])
        self.assertEqual(payload["hint"], _SEARCH_BYTES_HINT)

        compact_raw, compact = self._ok(
            ["--compact", "search", "--since", "1y", "--max-bytes", "4096"], plugin
        )
        self.assertLessEqual(self._size(compact_raw), 4096)
        self.assertGreaterEqual(compact["count"], payload["count"])

        limited_raw, limited = self._ok(
            ["search", "--since", "1y", "--limit", "5", "--max-bytes", "4096"], plugin
        )
        self.assertLessEqual(self._size(limited_raw), 4096)
        self.assertLess(limited["count"], 5)
        self.assertIn(
            _BYTES_WARNING.format(n=12 - limited["count"]), limited["warnings"]
        )

    def test_ut_sr_21_02_until_pages_cover_every_match_once(self) -> None:
        """UT-SR-21.02: chaining the cursor reaches every message once."""
        plugin = FakePluginBackend(rows=self._rows(10, subject="Contrato 📧 {i} " + "á" * 400))
        seen: list[str] = []
        argv = ["search", "--since", "1y", "--max-bytes", "4096"]
        for _page in range(20):
            raw, payload = self._ok(argv, plugin)
            self.assertLessEqual(self._size(raw), 4096)
            seen.extend(str(message["uid"]) for message in payload["messages"])
            if not payload["truncated"]:
                self.assertNotIn("next_cursor", payload)
                break
            argv = [
                "search", "--since", "1y", "--max-bytes", "4096", "--cursor", payload["next_cursor"]
            ]
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(
            sorted(seen), sorted(prefixed_uid(f"m{index:02d}", PLUGIN_DRIVER) for index in range(10))
        )

    def test_ut_sr_21_03_truncation_warning_precedes_row_warnings(self) -> None:
        """UT-SR-21.03: the byte warning goes first and dropped rows emit none."""
        rows = self._rows(8, subject="Mensaje {i} " + "x" * 400)
        for index, row in enumerate(rows):
            row["warnings"] = [f"W_ROW_WARNING: row {index}"]
        plugin = FakePluginBackend(rows=rows)
        _raw, payload = self._ok(
            ["search", "--since", "1y", "--fields", "snippet", "--max-bytes", "4096"], plugin
        )
        self.assertIs(payload["truncated"], True)
        self.assertLess(payload["count"], 8)
        self.assertEqual(
            payload["warnings"][0],
            _BYTES_WARNING.format(n=8 - payload["count"]),
        )
        self.assertTrue(payload["warnings"][1].startswith("W_ROW_WARNING"))
        delivered = [str(message["uid"]) for message in payload["messages"]]
        self.assertEqual(
            plugin.printed_calls[0],
            [uid.split(":", 1)[1] for uid in delivered],
        )
        omitted = [
            row["uid"]
            for row in rows
            if prefixed_uid(row["uid"], PLUGIN_DRIVER) not in delivered
        ]
        self.assertEqual(len(omitted), 8 - payload["count"])
        self.assertTrue(all(uid not in " ".join(payload["warnings"]) for uid in omitted))

    def test_ut_sr_21_04_large_max_bytes_keeps_the_limit_behaviour(self) -> None:
        """UT-SR-21.04: no row dropped by bytes keeps ``truncated``/warnings/hint."""
        plugin = FakePluginBackend(rows=self._rows(12))
        _raw, payload = self._ok(["search", "--since", "1y", "--max-bytes", "10000000"], plugin)
        self.assertIs(payload["truncated"], False)
        self.assertIsNone(payload["hint"])
        self.assertEqual(payload["warnings"], [])

        _raw, limited = self._ok(
            ["search", "--since", "1y", "--limit", "3", "--max-bytes", "10000000"], plugin
        )
        self.assertIs(limited["truncated"], True)
        self.assertEqual(
            limited["warnings"],
            ["W_RESULTS_TRUNCATED: 9 more messages match; refine the filters or raise --limit"],
        )
        self.assertEqual(limited["hint"], _SEARCH_LIMIT_HINT)

    def test_ut_sr_21_05_cut_does_not_retreat_to_the_previous_second(self) -> None:
        """UT-SR-21.05: the byte cut stays row by row and the cursor resumes after it."""
        rows = [
            _bytes_row("a", seconds_ago=60, subject="A " + "a" * 900),
            _bytes_row("b", seconds_ago=120, subject="B " + "b" * 900),
            _bytes_row("c", seconds_ago=180, subject="C " + "c" * 900),
            _bytes_row("d", seconds_ago=180, subject="D " + "d" * 900),
            _bytes_row("e", seconds_ago=180, subject="E " + "e" * 900),
        ]
        plugin = FakePluginBackend(rows=rows)
        needed = self._smallest_n(["search", "--since", "1y"], 2, plugin)
        _raw, first = self._ok(["search", "--max-bytes", str(needed + 1)], plugin)
        self.assertEqual(first["count"], 2)
        second_raw, second = self._ok(
            ["search", "--since", "1y", "--max-bytes", "10000000", "--cursor", first["next_cursor"]],
            plugin,
        )
        self.assertLessEqual(self._size(second_raw), 10000000)
        self.assertEqual(
            sorted(str(message["uid"]) for message in second["messages"]),
            sorted(prefixed_uid(uid, PLUGIN_DRIVER) for uid in ("c", "d", "e")),
        )
        self.assertIs(second["truncated"], False)

    def test_ut_sr_21_06_cut_is_row_by_row_without_the_first_second_block(self) -> None:
        """UT-SR-21.06: a cut inside a second delivers only the rows that fit."""
        rows = [
            _bytes_row("a", seconds_ago=60, subject="A " + "a" * 1500),
            _bytes_row("b", seconds_ago=60, subject="B " + "b" * 1500),
            _bytes_row("c", seconds_ago=60, subject="C " + "c" * 1500),
            _bytes_row("d", seconds_ago=120, subject="D " + "d" * 1500),
            _bytes_row("e", seconds_ago=180, subject="E " + "e" * 1500),
        ]
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["search", "--since", "1y", "--max-bytes", "4096"], plugin)
        expected = [prefixed_uid(uid, PLUGIN_DRIVER) for uid in ("c", "b", "a", "d", "e")]
        self.assertIs(payload["truncated"], True)
        self.assertLess(payload["count"], len(expected))
        self.assertLessEqual(self._size(raw), 4096)
        self.assertEqual(
            [str(message["uid"]) for message in payload["messages"]],
            expected[: payload["count"]],
        )

    def test_ut_sr_21_07_null_dates_cut_row_by_row(self) -> None:
        """UT-SR-21.07: rows without a date are cut row by row and use their hint."""
        rows = [
            _bytes_row(f"n{index}", seconds_ago=0, dated=False, subject=f"Null {index} " + "z" * 900)
            for index in range(4)
        ]
        plugin = FakePluginBackend(rows=rows)
        # Undated rows carry no date for a --since window, so the byte cap runs
        # through ``run_search`` directly (the CLI date bound is covered elsewhere).
        registry = BackendRegistry(
            entry_points=[*internal_entry_points(), FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)],
        )
        config = load_config(self.home, registry=registry)
        payload = search.run_search(
            config, search.Filters(), registry=registry, max_bytes=4096
        )
        size = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        self.assertLessEqual(size, 4096)
        self.assertGreaterEqual(payload["count"], 1)
        self.assertLess(payload["count"], 4)
        self.assertEqual(payload["hint"], _SEARCH_BYTES_HINT)
        self.assertEqual(
            payload["warnings"][0],
            _BYTES_WARNING.format(n=4 - payload["count"]),
        )

    def test_ut_sr_21_08_new_advances_cursor_through_delivered_messages(self) -> None:
        """UT-SR-21.08: a cursor run cuts at the oldest rows and continues later."""
        rows = self._rows(8, subject="Nuevo {i} " + "n" * 200)
        plugin = FakePluginBackend(rows=rows)
        oldest = float(rows[0]["date_received"])
        self._seed_cursor(last_uid="m07", last_date_received=oldest - 10)
        first_raw, first = self._ok(["new", "--max-bytes", "4096"], plugin)
        self.assertLessEqual(self._size(first_raw), 4096)
        self.assertGreaterEqual(first["count"], 1)
        self.assertLess(first["count"], 8)
        delivered = [str(message["uid"]) for message in first["messages"]]
        last_row = rows[first["count"] - 1]
        state = json.loads((self.home / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(
            state["cursors"][PLUGIN_DRIVER]["last_date_received"],
            int(last_row["date_received"]),
        )
        self.assertEqual(
            plugin.printed_calls[-1],
            [row["uid"] for row in rows[: first["count"]]],
        )
        remaining = delivered
        plugin_second = FakePluginBackend(rows=rows)
        for _page in range(10):
            _raw, page = self._ok(["new", "--max-bytes", "4096"], plugin_second)
            remaining.extend(str(message["uid"]) for message in page["messages"])
            if not page["truncated"]:
                break
        self.assertEqual(len(remaining), len(set(remaining)))
        self.assertEqual(len(remaining), 8)

    def test_ut_sr_21_09_first_run_delivers_the_newest_that_fit(self) -> None:
        """UT-SR-21.09: a first run cuts the newest rows and warns before W_FIRST_RUN."""
        rows = self._rows(8, subject="Estreno {i} " + "e" * 900)
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["new", "--max-bytes", "4096"], plugin)
        self.assertLessEqual(self._size(raw), 4096)
        self.assertGreaterEqual(payload["count"], 1)
        self.assertLess(payload["count"], 8)
        stamps = [
            datetime.fromisoformat(str(message["date_received"])).timestamp()
            for message in payload["messages"]
        ]
        self.assertEqual(stamps, sorted(stamps))
        self.assertEqual(
            [str(message["uid"]) for message in payload["messages"]],
            [prefixed_uid(row["uid"], PLUGIN_DRIVER) for row in rows[-payload["count"] :]],
        )
        codes = [warning.split(":", 1)[0] for warning in payload["warnings"]]
        self.assertLess(codes.index("W_RESULTS_TRUNCATED"), codes.index("W_FIRST_RUN"))
        self.assertEqual(payload["hint"], _NEW_BYTES_HINT)

    def test_ut_sr_21_10_new_counts_messages_beyond_the_limit(self) -> None:
        """UT-SR-21.10: ``<n>`` counts every new message not delivered by bytes."""
        rows = self._rows(8, subject="Tope {i} " + "t" * 900)
        plugin = FakePluginBackend(rows=rows)
        _raw, payload = self._ok(
            ["new", "--limit", "3", "--max-bytes", "4096"], plugin
        )
        self.assertLess(payload["count"], 3)
        self.assertIn(_BYTES_WARNING.format(n=8 - payload["count"]), payload["warnings"])

    def test_ut_sr_21_11_new_large_max_bytes_keeps_the_limit_behaviour(self) -> None:
        """UT-SR-21.11: no message dropped by bytes keeps ``truncated``/warnings/hint."""
        plugin = FakePluginBackend(rows=self._rows(8))
        _raw, payload = self._ok(
            ["new", "--limit", "3", "--max-bytes", "10000000"], plugin
        )
        self.assertIs(payload["truncated"], True)
        self.assertIn(
            "W_RESULTS_TRUNCATED: 5 more messages match; refine the filters or raise --limit",
            payload["warnings"],
        )
        self.assertEqual(
            payload["hint"],
            "raise --limit (max 500) or process the mail across several runs",
        )

    def test_ut_sr_21_13_first_run_row_larger_than_the_cap_is_delivered(self) -> None:
        """UT-SR-21.13: a first run delivers its newest row whole when it exceeds the cap."""
        huge = "Estreno grande " + "r" * 6000
        rows = [
            _bytes_row("old", seconds_ago=120, subject="Anterior"),
            _bytes_row("new", seconds_ago=60, subject=huge),
        ]
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["new", "--max-bytes", "4096"], plugin)
        self.assertGreater(self._size(raw), 4096)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(
            [str(message["uid"]) for message in payload["messages"]],
            [prefixed_uid("new", PLUGIN_DRIVER)],
        )
        self.assertEqual(payload["messages"][0]["subject"], huge)
        self.assertIn(
            _BYTES_WARNING.format(n=1), payload["warnings"]
        )
        self.assertEqual(payload["hint"], _NEW_BYTES_HINT)

    def test_ut_sr_21_12_first_row_larger_than_the_cap_is_delivered(self) -> None:
        """UT-SR-21.12: the first row is always delivered complete."""
        huge = "Primera " + "q" * 6000
        rows = [
            _bytes_row("big", seconds_ago=60, subject=huge),
            _bytes_row("small", seconds_ago=120, subject="Segunda"),
        ]
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["search", "--since", "1y", "--max-bytes", "4096"], plugin)
        self.assertEqual(payload["count"], 1)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["messages"][0]["subject"], huge)
        self.assertGreater(self._size(raw), 4096)


# --------------------------------------------------------------------------- #
# UT-SR-23 — exclusion filters (``--not-from``, ``--not-subject``)
# --------------------------------------------------------------------------- #

_EXCLUSION_CONFIG = (
    f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]\n\n[commands.search]\nmax_scan = 100\n'
)


def _exclusion_row(
    native_id: str, *, minutes_ago: int, sender: tuple[str, str], subject: str
) -> dict:
    """One row of the plugin double, dated relative to the real clock."""
    stamp = int(
        (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).timestamp()
    )
    row = dict(PLUGIN_DEFAULT_ROWS[0])
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": subject,
            "sender_name": sender[0],
            "sender_address": sender[1],
            "date_received": stamp,
            "date_sent": stamp,
            "has_attachments": False,
            "read": 0,
            "body_text": "factura adjunta",
        }
    )
    return row


class ExclusionFiltersTest(unittest.TestCase):
    """UT-SR-23: ``--not-from`` and ``--not-subject`` filter ``search`` rows."""

    JIRA = ("JIRA Bot", "jira@example.com")
    HUBSPOT = ("HubSpot", "no-reply@hubspot.com")
    STATUSPAGE = ("StatusPage", "status@statuspage.io")
    SALAZAR = ("Salazar, Ariel", "ariel.salazar@example.com")
    JOSE = ("José Álvarez", "jose@example.com")

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()
        write_config(self.home, _EXCLUSION_CONFIG)
        self.addCleanup(cli_mod.close_logging_handlers)
        self.rows = [
            _exclusion_row(
                "m01", minutes_ago=20, sender=self.JIRA, subject="Weekly report – Sales"
            ),
            _exclusion_row("m02", minutes_ago=25, sender=self.JIRA, subject="Jira outage"),
            _exclusion_row(
                "m03", minutes_ago=30, sender=self.HUBSPOT, subject="Status\u200bpage outage"
            ),
            _exclusion_row(
                "m04",
                minutes_ago=35,
                sender=self.STATUSPAGE,
                subject="Statuspage maintenance",
            ),
            _exclusion_row(
                "m05", minutes_ago=40, sender=self.SALAZAR, subject="Report of the week"
            ),
            _exclusion_row(
                "m06", minutes_ago=45, sender=self.SALAZAR, subject="Weekly summary"
            ),
            _exclusion_row(
                "m07", minutes_ago=50, sender=self.SALAZAR, subject="Quarterly invoices"
            ),
            _exclusion_row(
                "m08", minutes_ago=55, sender=self.JOSE, subject="Factura octubre"
            ),
            _exclusion_row(
                "m09", minutes_ago=60, sender=self.JOSE, subject="Factura noviembre"
            ),
            _exclusion_row(
                "m10", minutes_ago=65, sender=self.JOSE, subject="Factura remanente"
            ),
        ]

    # -- helpers ----------------------------------------------------------- #

    def _run(self, argv: list[str], plugin: FakePluginBackend | None = None):
        argv = _with_since(argv)
        backend = FakePluginBackend(rows=self.rows) if plugin is None else plugin
        registry = BackendRegistry(
            entry_points=[
                *internal_entry_points(),
                FakeEntryPoint(PLUGIN_DRIVER, plugin=backend),
            ],
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, (json.loads(raw) if raw.strip() else None), backend

    def _ok(self, argv: list[str], plugin: FakePluginBackend | None = None):
        code, payload, backend = self._run(argv, plugin)
        self.assertEqual(code, 0, payload)
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return payload, backend

    @staticmethod
    def _uids(payload: dict) -> list[str]:
        return [message["uid"] for message in payload["messages"]]

    @staticmethod
    def _absent(payload: dict, *natives: str) -> list[str]:
        present = {message["uid"] for message in payload["messages"]}
        return [native for native in natives if prefixed_uid(native, PLUGIN_DRIVER) in present]

    # -- cases ------------------------------------------------------------- #

    def test_ut_sr_23_01_not_from_matches_name_and_address(self) -> None:
        """UT-SR-23.01 (AC-117): --not-from matches name or address, case- and accent-insensitive."""
        cases = {
            ("--not-from", "JIRA"): {"m01", "m02"},
            ("--not-from", "*@hubspot.*"): {"m03"},
            ("--not-from", "statuspage.io"): {"m04"},
            ("--not-from", "StatusPage"): {"m04"},
            ("--not-from", "jose alvarez"): {"m08", "m09", "m10"},
            ("--not-from", "*Salazar*"): {"m05", "m06", "m07"},
        }
        for argv, dropped in cases.items():
            with self.subTest(argv=argv):
                payload, _ = self._ok(["search", *argv])
                self.assertEqual(self._absent(payload, *dropped), [])
                self.assertEqual(payload["count"], 10 - len(dropped))

    def test_ut_sr_23_02_not_from_values_are_or_and_commas_do_not_split(self) -> None:
        """UT-SR-23.02 (AC-117): repeated --not-from is OR; a comma stays one pattern."""
        payload, _ = self._ok(
            ["search", "--since", "1y", "--not-from", "JIRA", "--not-from", "jose@example.com"]
        )
        self.assertEqual(
            sorted(self._uids(payload)),
            [
                prefixed_uid(native, PLUGIN_DRIVER)
                for native in ("m03", "m04", "m05", "m06", "m07")
            ],
        )
        payload, _ = self._ok(["search", "--since", "1y", "--not-from", "Salazar, Ariel"])
        self.assertEqual(
            sorted(self._uids(payload)),
            [
                prefixed_uid(native, PLUGIN_DRIVER)
                for native in ("m01", "m02", "m03", "m04", "m08", "m09", "m10")
            ],
        )

    def test_ut_sr_23_03_positive_and_exclusion_filters_combine(self) -> None:
        """UT-SR-23.03 (AC-117): a positive filter keeps its AND, an exclusion still drops."""
        payload, _ = self._ok(["search", "--since", "1y", "--from", "example.com", "--not-from", "jira"])
        self.assertEqual(payload["count"], 6)
        self.assertEqual(self._absent(payload, "m01", "m02"), [])
        payload, _ = self._ok(["search", "--since", "1y", "--from", "jira", "--not-from", "jira"])
        self.assertEqual(payload["count"], 0)
        self.assertEqual(self._uids(payload), [])

    def test_ut_sr_23_04_not_subject_terms_are_and_within_one_value(self) -> None:
        """UT-SR-23.04 (AC-118): --not-subject drops subjects with every term of the value."""
        payload, _ = self._ok(["search", "--since", "1y", "--not-subject", "weekly report"])
        self.assertEqual(payload["count"], 9)
        self.assertEqual(self._absent(payload, "m01"), [])
        kept = {message["subject"] for message in payload["messages"]}
        self.assertIn("Report of the week", kept)
        self.assertIn("Weekly summary", kept)

    def test_ut_sr_23_05_repeated_not_subject_is_or_not_and(self) -> None:
        """UT-SR-23.05 (AC-118): repeated --not-subject values are OR, never flattened into AND."""
        payload, _ = self._ok(
            ["search", "--since", "1y", "--not-subject", "jira*", "--not-subject", "statuspage"]
        )
        self.assertEqual(payload["count"], 7)
        self.assertEqual(self._absent(payload, "m02", "m03", "m04"), [])
        payload, _ = self._ok(
            ["search", "--since", "1y", "--not-subject", "weekly report", "--not-subject", "statuspage"]
        )
        self.assertEqual(payload["count"], 7)
        self.assertEqual(self._absent(payload, "m01", "m03", "m04"), [])
        subjects = {message["subject"] for message in payload["messages"]}
        self.assertIn("Report of the week", subjects)
        self.assertIn("Weekly summary", subjects)

    def test_ut_sr_23_06_invisible_character_in_subject_still_matches(self) -> None:
        """UT-SR-23.06 (AC-118): an invisible character inside the subject does not hide the match."""
        payload, _ = self._ok(["search", "--since", "1y", "--not-subject", "statuspage"])
        self.assertEqual(self._absent(payload, "m03", "m04"), [])
        self.assertEqual(payload["count"], 8)

    def test_ut_sr_23_07_limit_and_count_ignore_excluded_rows(self) -> None:
        """UT-SR-23.07 (AC-119): --limit, the default page and --count work on the six survivors."""
        exclusion = [
            "--not-from",
            "jira",
            "--not-from",
            "*@hubspot.*",
            "--not-from",
            "statuspage",
        ]
        payload, _ = self._ok(["search", "--limit", "3", *exclusion])
        self.assertEqual(payload["count"], 3)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(
            self._uids(payload),
            [prefixed_uid(native, PLUGIN_DRIVER) for native in ("m05", "m06", "m07")],
        )
        payload, _ = self._ok(["search", *exclusion])
        self.assertEqual(payload["count"], 6)
        self.assertEqual(len(payload["messages"]), 6)
        self.assertIs(payload["truncated"], False)
        payload, _ = self._ok(["search", "--count", *exclusion])
        self.assertEqual(payload["count"], 6)
        self.assertNotIn("messages", payload)

    def test_ut_sr_23_08_groups_and_truncation_count_only_survivors(self) -> None:
        """UT-SR-23.08 (AC-119): groups and W_RESULTS_TRUNCATED leave the excluded rows out."""
        exclusion = [
            "--not-from",
            "jira",
            "--not-from",
            "*@hubspot.*",
            "--not-from",
            "statuspage",
        ]
        payload, _ = self._ok(["search", "--group-by", "from", *exclusion])
        self.assertEqual(sum(group["count"] for group in payload["groups"]), 6)
        self.assertEqual(
            sorted(group["from"] for group in payload["groups"]),
            ["ariel.salazar@example.com", "jose@example.com"],
        )
        payload, _ = self._ok(["search", "--limit", "3", *exclusion])
        self.assertIs(payload["truncated"], True)
        self.assertEqual(
            payload["warnings"],
            ["W_RESULTS_TRUNCATED: 3 more messages match; refine the filters or raise --limit"],
        )
        self.assertEqual(payload["hint"], _SEARCH_LIMIT_HINT)

    def test_ut_sr_23_09_max_bytes_cuts_the_surviving_rows(self) -> None:
        """UT-SR-23.09 (AC-119): --max-bytes cuts the rows that were not excluded."""
        rows = [
            dict(row, subject=row["subject"] + " " + "q" * 1500) for row in self.rows
        ]
        payload, _ = self._ok(
            [
                "search", "--since", "1y",
                "--max-bytes",
                "4096",
                "--not-from",
                "jira",
                "--not-from",
                "*@hubspot.*",
                "--not-from",
                "statuspage",
            ],
            plugin=FakePluginBackend(rows=rows),
        )
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(
            payload["warnings"],
            [
                "W_RESULTS_TRUNCATED: 5 more message(s) omitted by --max-bytes"
            ],
        )

    def test_ut_sr_23_10_all_rows_excluded_gives_count_zero_and_hint(self) -> None:
        """UT-SR-23.10 (AC-119): excluding every row returns count 0 with the no-results hint."""
        payload, _ = self._ok(["search", "--since", "1y", "--not-from", "*"])
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["messages"], [])
        self.assertEqual(
            payload["hint"],
            "no messages matched in 1 folder(s) of 1 account(s) configured in config.toml",
        )

    def test_ut_sr_23_12_excluded_rows_are_not_candidates_or_read(self) -> None:
        """UT-SR-23.12 (AC-120): --text never reads a body of an excluded row."""
        payload, backend = self._ok(
            ["search", "--text", "factura", "--since", "2w", "--not-from", "jira"]
        )
        self.assertEqual(payload["count"], 8)
        self.assertEqual(payload["scan"]["candidates"], 8)
        self.assertEqual(payload["scan"]["messages_read"], 8)
        self.assertEqual(backend.calls.count("load_body"), 8)

    def test_ut_sr_23_13_max_scan_bounds_the_surviving_candidates(self) -> None:
        """UT-SR-23.13 (AC-120): max_scan compares the candidates left after the exclusions."""
        rows = [
            _exclusion_row(f"j{index:02d}", minutes_ago=index, sender=self.JIRA, subject="Jira")
            for index in range(40)
        ] + [
            _exclusion_row(f"k{index:02d}", minutes_ago=100 + index, sender=self.JOSE, subject="Factura")
            for index in range(80)
        ]
        big = FakePluginBackend(rows=rows)
        code, payload, _ = self._run(
            ["search", "--text", "factura", "--since", "2w"], plugin=big
        )
        self.assertEqual(code, 4)
        assert payload is not None
        self.assertEqual(payload["code"], "E_SCAN_TOO_LARGE")
        self.assertIn(
            "--text would read 120 messages, above the configured maximum of 100",
            payload["errors"][0],
        )
        big = FakePluginBackend(rows=rows)
        payload, _ = self._ok(
            ["search", "--text", "factura", "--since", "2w", "--not-from", "jira"],
            plugin=big,
        )
        self.assertEqual(payload["scan"]["candidates"], 80)
        self.assertIs(payload["truncated"], True)

    def test_ut_sr_23_14_empty_values_do_not_exclude(self) -> None:
        """UT-SR-23.14 (AC-121): empty and invisible-only values leave the results unchanged."""
        baseline, _ = self._ok(["search", "--since", "1y"])
        expected = self._uids(baseline)
        self.assertEqual(len(expected), 10)
        for argv in (
            ["search", "--since", "1y", "--not-from", ""],
            ["search", "--since", "1y", "--not-subject", "   "],
            ["search", "--since", "1y", "--not-from", "\u200b"],
        ):
            with self.subTest(argv=argv):
                payload, _ = self._ok(argv)
                self.assertEqual(self._uids(payload), expected)
                self.assertEqual(payload["count"], 10)


# --------------------------------------------------------------------------- #
# UT-SR-22 — top of bytes in ``show``
# --------------------------------------------------------------------------- #

_CANDIDATE_CALL_WARNING = "W_ACCOUNT_LABELS_UNAVAILABLE: " + "z" * 500


def _show_entry(written: str, native: str) -> dict:
    """One ``show`` uid entry as ``cli._show_call`` receives it."""
    return {"written": written, "error": None, "driver": PLUGIN_DRIVER, "native": native}




_SHOW_MAX_BYTES_CONFIG = f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]\n'


def _show_bytes_row(
    native_id: str,
    *,
    subject: str,
    body: str,
    warnings: tuple[str, ...] = (),
) -> dict:
    """One row of the plugin double for the ``show`` byte-cap cases."""
    row = dict(PLUGIN_DEFAULT_ROWS[0])
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "subject": subject,
            "body_text": body,
            "warnings": list(warnings),
        }
    )
    return row


class ShowMaxBytesTests(unittest.TestCase):
    """UT-SR-22: ``--max-bytes`` in ``show`` over the plugin double."""

    def test_ut_sr_22_07_a_candidate_call_warning_counts_towards_the_cap(self) -> None:
        """UT-SR-22.07: a call warning added by a candidate makes it overflow the cap."""
        args = types.SimpleNamespace(
            show_uids=[_show_entry("graph:a", "a"), _show_entry("graph:b", "b")],
            fields_selection=None,
            show_native_id=False,
            keep_quoted=False,
            strip_links=False,
        )
        config = types.SimpleNamespace(
            content=types.SimpleNamespace(url_display="neutralize")
        )

        def fake_run_show(config, written, **_kwargs):
            if written == "graph:a":
                return {
                    "message": {"uid": "graph:a", "subject": "A"},
                    "warnings": [],
                    "call_warnings": [],
                    "message_warnings": [],
                }
            return {
                "message": {"uid": "graph:b", "subject": "B"},
                "warnings": [_CANDIDATE_CALL_WARNING],
                "call_warnings": [_CANDIDATE_CALL_WARNING],
                "message_warnings": [],
            }

        with mock.patch.object(cli_mod, "run_show", fake_run_show):
            payload = cli_mod._show_call(
                args,
                config,
                None,
                max_bytes=700,
                compact=False,
                generated_at="2026-11-29T00:00:00-04:00",
            )
        self.assertEqual([message["uid"] for message in payload["messages"]], ["graph:a"])
        self.assertEqual(payload["not_delivered"], ["graph:b"])
        self.assertEqual(payload["warnings"], [])
        size = cli_mod.json_utf8_size(
            cli_mod.build_success_envelope(
                "show",
                payload,
                generated_at="2026-11-29T00:00:00-04:00",
            ),
            compact=False,
        )
        self.assertLessEqual(size, 700)

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        write_config(self.home, _SHOW_MAX_BYTES_CONFIG)
        self.addCleanup(cli_mod.close_logging_handlers)

    # -- helpers ----------------------------------------------------------- #

    def _run(self, argv: list[str], plugin: FakePluginBackend, reads: list[str] | None = None):
        argv = _with_since(argv)
        if reads is not None:
            original = plugin.find_message

            def recording(native: str):
                reads.append(str(native))
                return original(native)

            plugin.find_message = recording
        registry = BackendRegistry(
            entry_points=[
                *internal_entry_points(),
                FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin),
            ],
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, raw, (json.loads(raw) if raw.strip() else None), stderr.getvalue()

    def _ok(self, argv: list[str], plugin: FakePluginBackend, reads: list[str] | None = None):
        code, raw, payload, stderr = self._run(argv, plugin, reads)
        self.assertEqual(code, 0, f"{argv}: {stderr or payload}")
        assert payload is not None
        self.assertIs(payload["ok"], True)
        return raw, payload

    @staticmethod
    def _size(raw: str) -> int:
        return len(raw.encode("utf-8"))

    @staticmethod
    def _messages(count: int) -> list[dict]:
        """Five small messages: the third and the fourth carry a marker warning."""
        markers = {
            0: ("KEPT-MARKER",),
            3: ("OVERFLOW-MARKER",),
            4: ("COMPACT-OVERFLOW-MARKER",),
        }
        return [
            _show_bytes_row(
                f"m{index}",
                subject=f"Subject {index} " + "x" * 200,
                body=f"Body {index} " + "y" * 300,
                warnings=markers.get(index, ()),
            )
            for index in range(count)
        ]

    # -- cases ------------------------------------------------------------- #

    def test_ut_sr_22_01_show_cuts_by_bytes_without_cut_warnings(self) -> None:
        """UT-SR-22.01: indented and compact cuts, and no warning of the overflow uid."""
        uids = [prefixed_uid(f"m{index}", PLUGIN_DRIVER) for index in range(5)]

        plugin = FakePluginBackend(rows=self._messages(5))
        raw, payload = self._ok(["show", "--max-bytes", "4096", *uids], plugin)
        self.assertTrue(raw.endswith("\n"))
        self.assertLessEqual(self._size(raw), 4096)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            ["graph:m0", "graph:m1", "graph:m2"],
        )
        self.assertEqual(payload["not_delivered"], ["graph:m3", "graph:m4"])
        self.assertEqual(payload["warnings"], ["KEPT-MARKER in graph:m0"])
        self.assertNotIn("OVERFLOW-MARKER", " ".join(payload["warnings"]))
        self.assertEqual(
            [message["subject"] for message in payload["messages"]],
            ["Subject 0 " + "x" * 200, "Subject 1 " + "x" * 200, "Subject 2 " + "x" * 200],
        )

        compact_plugin = FakePluginBackend(rows=self._messages(5))
        compact_raw, compact = self._ok(
            ["--compact", "show", "--max-bytes", "4096", *uids], compact_plugin
        )
        self.assertEqual(compact_raw, compact_raw.strip() + "\n")
        self.assertLessEqual(self._size(compact_raw), 4096)
        self.assertEqual(
            [message["uid"] for message in compact["messages"]],
            ["graph:m0", "graph:m1", "graph:m2", "graph:m3"],
        )
        self.assertEqual(compact["not_delivered"], ["graph:m4"])
        self.assertEqual(
            compact["warnings"],
            ["KEPT-MARKER in graph:m0", "OVERFLOW-MARKER in graph:m3"],
        )
        self.assertNotIn("COMPACT-OVERFLOW-MARKER", " ".join(compact["warnings"]))

    def test_ut_sr_22_02_uids_past_the_overflow_are_not_read(self) -> None:
        """UT-SR-22.02: only the overflow uid and the earlier ones reach the backend."""
        uids = [prefixed_uid(f"m{index}", PLUGIN_DRIVER) for index in range(5)]
        reads: list[str] = []
        plugin = FakePluginBackend(rows=self._messages(5))
        raw, payload = self._ok(["show", "--max-bytes", "4096", *uids], plugin, reads)
        self.assertLessEqual(self._size(raw), 4096)
        self.assertEqual(payload["not_delivered"], ["graph:m3", "graph:m4"])
        self.assertEqual(reads, ["m0", "m1", "m2", "m3"])
        self.assertEqual(plugin.calls.count("find_message"), 4)
        self.assertEqual(plugin.calls.count("load_body"), 4)

    def test_ut_sr_22_03_body_cap_and_byte_cap_cut_whichever_comes_first(self) -> None:
        """UT-SR-22.03: the 60.000-character cap with a big N, --max-bytes with a small one."""
        long_uids = [prefixed_uid(f"L{index}", PLUGIN_DRIVER) for index in range(4)]
        long_rows = [
            _show_bytes_row(f"L{index}", subject=f"Long {index}", body="a" * 70_000)
            for index in range(4)
        ]
        long_plugin = FakePluginBackend(rows=long_rows)
        long_raw, long_payload = self._ok(
            ["show", "--max-bytes", "10000000", *long_uids], long_plugin
        )
        self.assertEqual(
            [message["uid"] for message in long_payload["messages"]],
            ["graph:L0", "graph:L1", "graph:L2"],
        )
        self.assertEqual(long_payload["not_delivered"], ["graph:L3"])
        self.assertEqual(
            [len(message["body_text"]) for message in long_payload["messages"]],
            [20000, 20000, 20000],
        )
        self.assertEqual(
            [message["body_truncated"] for message in long_payload["messages"]],
            [True, True, True],
        )
        self.assertEqual(
            sum(len(message["body_text"]) for message in long_payload["messages"]), 60000
        )

        short_uids = [prefixed_uid(f"s{index}", PLUGIN_DRIVER) for index in range(4)]
        short_rows = [
            _show_bytes_row(
                f"s{index}", subject=f"S{index} " + "x" * 200, body="y" * 300
            )
            for index in range(4)
        ]
        short_plugin = FakePluginBackend(rows=short_rows)
        short_raw, short_payload = self._ok(
            ["show", "--max-bytes", "4096", *short_uids], short_plugin
        )
        self.assertLessEqual(self._size(short_raw), 4096)
        self.assertEqual(
            [message["uid"] for message in short_payload["messages"]], ["graph:s0", "graph:s1", "graph:s2"], )
        self.assertEqual(short_payload["not_delivered"], ["graph:s3"])
        self.assertEqual(
            [message["body_text"] for message in short_payload["messages"]], ["y" * 300, "y" * 300, "y" * 300], )

    def test_ut_sr_22_04_headers_without_body_cut_by_max_bytes(self) -> None:
        """UT-SR-22.04: without ``body_text`` in the output only --max-bytes cuts."""
        uids = [prefixed_uid(f"h{index}", PLUGIN_DRIVER) for index in range(5)]
        rows = [_show_bytes_row(
                f"h{index}", subject=f"Header {index} " + "s" * 900, body="ignored body" ) for index in range(5) ]
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["show", "--fields", "headers", "--max-bytes", "4096", *uids], plugin )
        self.assertLessEqual(self._size(raw), 4096)
        self.assertEqual([message["uid"] for message in payload["messages"]], ["graph:h0", "graph:h1", "graph:h2"], )
        self.assertEqual(payload["not_delivered"], ["graph:h3", "graph:h4"])
        for message in payload["messages"]:
            self.assertEqual(list(message), ["uid", "headers"])
        self.assertEqual(plugin.calls.count("load_body"), 0)
        self.assertEqual(plugin.calls.count("find_message"), 4)

    def test_ut_sr_22_05_failed_uid_over_the_cap_is_not_delivered(self) -> None:
        """UT-SR-22.05: a failure that no longer fits moves to ``not_delivered[]``."""
        rows = [_show_bytes_row("m0", subject="Big message", body="q" * 19000),
            _show_bytes_row("m2", subject="Small message", body="w" * 100), ]
        uids = ["graph:m0", "nosuchdriver:1", "graph:m2"]

        reads: list[str] = []
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["show", "--max-bytes", "20000", *uids], plugin, reads)
        self.assertLessEqual(self._size(raw), 20000)
        self.assertEqual([message["uid"] for message in payload["messages"]], ["graph:m0"])
        self.assertEqual(payload["failed"], [])
        self.assertEqual(payload["not_delivered"], ["nosuchdriver:1", "graph:m2"])
        self.assertEqual(reads, ["m0"])

        big_plugin = FakePluginBackend(rows=rows)
        big_raw, big_payload = self._ok(["show", "--max-bytes", "10000000", *uids], big_plugin )
        self.assertEqual([message["uid"] for message in big_payload["messages"]], ["graph:m0", "graph:m2"], )
        self.assertEqual([failure["uid"] for failure in big_payload["failed"]], ["nosuchdriver:1"])
        self.assertEqual(big_payload["failed"][0]["code"], "E_DRIVER_UNKNOWN")
        self.assertEqual(big_payload["not_delivered"], [])
        self.assertLess(self._size(raw), self._size(big_raw))

    def test_ut_sr_22_06_first_readable_message_over_the_cap_is_delivered_whole(self) -> None:
        """UT-SR-22.06: the first readable message after a failure is delivered whole."""
        rows = [_show_bytes_row("m0", subject="Huge first", body="z" * 5000, warnings=("FIRST-MARKER",)
            ), _show_bytes_row("m1", subject="Later", body="y" * 100),
            _show_bytes_row("m2", subject="Later two", body="y" * 100), ]
        uids = ["graph:m9", "graph:m0", "graph:m1", "graph:m2"]
        reads: list[str] = []
        plugin = FakePluginBackend(rows=rows)
        raw, payload = self._ok(["show", "--max-bytes", "4096", *uids], plugin, reads)
        self.assertGreater(self._size(raw), 4096)
        self.assertEqual(len(payload["messages"]), 1)
        message = payload["messages"][0]
        self.assertEqual(message["uid"], "graph:m0")
        self.assertEqual(message["subject"], "Huge first")
        self.assertEqual(message["body_text"], "z" * 5000)
        self.assertIs(message["body_truncated"], False)
        self.assertEqual(payload["warnings"], ["FIRST-MARKER in graph:m0"])
        self.assertEqual([failure["uid"] for failure in payload["failed"]], ["graph:m9"])
        self.assertEqual(payload["failed"][0]["code"], "E_USAGE")
        self.assertEqual(payload["not_delivered"], ["graph:m1", "graph:m2"])
        self.assertEqual(reads, ["m9", "m0", "m1"])
        self.assertEqual(plugin.calls.count("load_body"), 2)


# --------------------------------------------------------------------------- #
# UT-SR-24 — the [commands.search].max_age window over the CLI (RF-96, AC-124, AC-125, AC-128)
# --------------------------------------------------------------------------- #


class SearchMaxAgeTests(unittest.TestCase):
    """CLI ``search`` against the synthetic store: the ``[commands.search].max_age`` window.

    Every run goes through ``cli.main`` with the fixture home and store, so the
    full pre-validation order applies (mandatory ``--since``, ``E_BAD_TIME``,
    then the range check after the config is loaded and before any driver is
    opened). No test touches the real home or real mail stores.
    """

    PLUGIN_SCOPE = f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]\n'

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)

    def run_cli(self, argv: list[str], registry: object | None = None):
        registry = registry or BackendRegistry(entry_points=[apple_mail_entry(self.fx)] )
        stdout, stderr = io.StringIO(), io.StringIO()
        with (mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr), ):
            code = cli_mod.main(list(argv), home=self.fx.home)
        raw = stdout.getvalue()
        return code, (json.loads(raw) if raw.strip() else None), stderr.getvalue()

    def assert_range_error(self, argv: list[str], option: str) -> dict:
        code, payload, stderr = self.run_cli(argv)
        self.assertEqual(code, 4, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertEqual(payload["code"], "E_TIME_OUT_OF_RANGE")
        self.assertIn(option, payload["errors"][0])
        self.assertIn("[commands.search].max_age", payload["errors"][0])
        return payload

    def test_ut_sr_24_01_default_one_year_without_config_toml(self) -> None:
        """UT-SR-24.01 (AC-124): without ``config.toml`` the limit is ``1y``; 3mo and 1y pass."""
        for since in ("3mo", "1y"):
            with self.subTest(since=since):
                code, payload, stderr = self.run_cli(["search", "--since", since, "--count"])
                self.assertEqual(code, 0, f"{payload} {stderr}")

    def test_ut_sr_24_02_default_one_year_rejects_older_since(self) -> None:
        """UT-SR-24.02 (AC-124): --since 366d/2y/2020-01-01 ⇒ E_TIME_OUT_OF_RANGE naming --since."""
        for since in ("366d", "2y", "2020-01-01"):
            with self.subTest(since=since):
                payload = self.assert_range_error(["search", "--since", since], "--since")
                self.assertIn("config.toml", payload["hint"])

    def test_ut_sr_24_03_old_until_is_time_out_of_range(self) -> None:
        """UT-SR-24.03 (AC-124): an --until before now - max_age fails naming --until."""
        for until in ("2020-01-01", "2y"):
            with self.subTest(until=until):
                payload = self.assert_range_error(["search", "--since", "1mo", "--until", until], "--until" )
                self.assertIn("3mo", payload["hint"])

    def test_ut_sr_24_04_time_out_of_range_never_opens_the_driver(self) -> None:
        """UT-SR-24.04 (AC-124): the driver is never opened when the window is out of range."""
        with mock.patch.object(cli_mod, "open_for_command", side_effect=AssertionError("driver opened") ) as open_mock:
            code, payload, _ = self.run_cli(["search", "--since", "2y"])
        self.assertEqual(code, 4)
        assert payload is not None
        self.assertEqual(payload["code"], "E_TIME_OUT_OF_RANGE")
        open_mock.assert_not_called()

    def test_ut_sr_24_05_max_age_three_months(self) -> None:
        """UT-SR-24.05 (AC-125): max_age = "3mo": 90d and 3mo pass; 91d and 4mo fail."""
        write_config(self.fx.home, '[commands.search]\nmax_age = "3mo"\n\n' + DEFAULT_CONFIG)
        for since in ("90d", "3mo"):
            with self.subTest(since=since):
                code, payload, stderr = self.run_cli(["search", "--since", since, "--count"])
                self.assertEqual(code, 0, f"{since}: {payload} {stderr}")
        for since in ("91d", "4mo"):
            with self.subTest(since=since):
                self.assert_range_error(["search", "--since", since], "--since")

    def test_ut_sr_24_06_max_age_none_allows_any_date(self) -> None:
        """UT-SR-24.06 (AC-125): max_age "none"/"NONE" lets --since 10y and 2000-01-01 run."""
        for max_age in ("none", "NONE"):
            for since in ("10y", "2000-01-01"):
                with self.subTest(max_age=max_age, since=since):
                    write_config(self.fx.home, f'[commands.search]\nmax_age = "{max_age}"\n\n' + DEFAULT_CONFIG
                    )
                    code, payload, stderr = self.run_cli(["search", "--since", since, "--count"] )
                    self.assertEqual(code, 0, f"{payload} {stderr}")

    def test_ut_sr_24_07_invalid_since_is_bad_time_before_the_config(self) -> None:
        """UT-SR-24.07 (AC-123): --since foo is E_BAD_TIME (exit 2) before config.toml is read."""
        write_config(self.fx.home, "this is = not toml\n")
        code, payload, _ = self.run_cli(["search", "--since", "foo", "--count"])
        self.assertEqual(code, 2)
        assert payload is not None
        self.assertEqual(payload["code"], "E_BAD_TIME")

    def test_ut_sr_24_08_text_with_since_is_never_unbounded_scan(self) -> None:
        """UT-SR-24.08 (AC-128): --text with --since never emits E_UNBOUNDED_SCAN; max_scan still guards."""
        write_config(self.fx.home, '[commands.search]\nmax_scan = 100\nmax_age = "none"\n\n' + self.PLUGIN_SCOPE
        )

        def recent_row(native_id: str, seconds_ago: float) -> dict:
            stamp = int((datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)).timestamp() )
            row = dict(PLUGIN_DEFAULT_ROWS[0])
            row.update({"uid": native_id, "native_order_key": native_id, "global_message_id": 0,
                    "subject": "Factura", "date_received": stamp, "date_sent": stamp, "has_attachments": False, } )
            return row

        small = FakePluginBackend(rows=[recent_row("m001", 60)])
        registry = BackendRegistry(
            entry_points=[*internal_entry_points(), FakeEntryPoint(PLUGIN_DRIVER, plugin=small)], )
        code, payload, stderr = self.run_cli(["search", "--text", "factura", "--since", "2w"], registry=registry )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertTrue(payload["ok"])

        rows = [recent_row(f"m{index:03d}", 60 + index) for index in range(120)]
        big = FakePluginBackend(rows=rows)
        registry = BackendRegistry(entry_points=[*internal_entry_points(), FakeEntryPoint(PLUGIN_DRIVER, plugin=big)], )
        code, payload, stderr = self.run_cli(["search", "--text", "factura", "--since", "2w"], registry=registry )
        self.assertEqual(code, 4, f"{payload} {stderr}")
        assert payload is not None
        self.assertEqual(payload["code"], "E_SCAN_TOO_LARGE")
