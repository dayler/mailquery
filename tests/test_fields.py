"""Default row of ``search``/``new`` and ``--fields`` in the three commands.

Covers the TEST-CATALOG group UT-FLD (default row and ``--fields``) and DOC-10
(documentation of the row and of ``--fields``): the six-field default row, the
body and recipient reads it avoids, the field selection of ``search``, ``new``
and ``show``, the warnings that follow the delivered fields, the cursor
independence of ``new --fields``, the final F1 compatibility, and the help, the
READMEs, the skill and the recipes.

The stores are the synthetic Apple Mail fixture, the in-memory Outlook double
and the plugin double. Every run uses a temporary home: the real
``~/Library/Mail`` and ``~/.mailquery`` are never read.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import search
from mailquery.backends.registry import BackendRegistry
from mailquery.config import load_config
from mailquery.plugins import PLUGIN_API, PluginContext
from mailquery.search import (
    DEFAULT_ROW_FIELDS,
    MAILBOX_FIELDS,
    SEARCH_ROW_FIELDS,
    SHOW_FIELDS,
)
from mailquery.state import StateStore
from mailquery_plugins.apple_mail import AppleMailBackend
from mailquery_plugins.apple_mail import emlx
from mailquery_plugins.apple_mail.accounts import AccountLabels
from mailquery_plugins.apple_mail.store import open_store
from mailquery_plugins.outlook import OutlookBackend
from mailquery_plugins.outlook import mailboxes as outlook_mailboxes
from tests.fakes import outlook as fk
from tests.fakes.plugin import (
    ACCOUNT_LABEL,
    DEFAULT_ROWS,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
)
from tests.fixtures.make_fixtures import (
    DEFAULT_CONFIG,
    UID_ATTACH_MULTI,
    UID_ATTACH_SMIME,
    UID_BODY_SENDER_HEADERS,
    UID_MISSING_EMLX_ATTACH,
    build_store,
    prefixed_uid,
    write_config,
    write_state,
)
from tests.fixtures.plugin_harness import (
    apple_mail_entry, apple_mail_spy_entry, outlook_entry, outlook_seed_uid, run_cli,
)
from tests.show_helpers import shown_message, run_show_message

#: Full row of ``search``/``new``, written literally so a change in the module constants shows up here.
FULL_ROW_FIELDS = (
    "uid", "message_id", "conversation_id", "duplicate_count", "subject", "from",
    "to", "cc", "date_sent", "date_received", "mailbox", "is_read", "is_flagged",
    "has_attachments", "size_bytes", "snippet", "body",
)
SEARCH_FIELDS_TEXT = ", ".join((*SEARCH_ROW_FIELDS, "all"))
SHOW_FIELDS_TEXT = ", ".join((*SHOW_FIELDS, "all"))
DEFAULT_ROW_TEXT = ", ".join(DEFAULT_ROW_FIELDS)

_ROOT = Path(__file__).resolve().parents[1]


def _warning_codes(warnings) -> list[str]:
    return [str(warning).split(":", 1)[0] for warning in warnings]


def _plugin_scope(home: Path) -> None:
    # The plugin rows carry a fixed 2023 date, so the max_age limit that would
    # reject them is disabled; these cases do not test the age limit.
    write_config(home, f'[commands.search]\nmax_age = "none"\n\n[scope."{DRIVER}:{ACCOUNT_LABEL}"]\n')


def _registry(plugin: object) -> object:
    entries = [*internal_entry_points(), FakeEntryPoint(DRIVER, plugin=plugin)]
    return BackendRegistry(entry_points=entries)


def _entry_for(driver: str, backend: object, capabilities: dict) -> FakeEntryPoint:
    """Entry point whose factory hands back one prepared backend instance."""
    setattr(backend, "capabilities", dict(capabilities))

    def factory(context=None):
        return backend

    factory.driver = driver
    factory.plugin_api = PLUGIN_API
    factory.capabilities = dict(capabilities)
    factory.native_order = capabilities["native_order"]
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint(driver, plugin=factory)


def _plugin_row(**overrides) -> dict:
    row = dict(DEFAULT_ROWS[0])
    row.update(overrides)
    return row


def _plugin(*, rows=None, to_entries=None) -> FakePluginBackend:
    class _ConfiguredPlugin(FakePluginBackend):
        def __init__(self, context=None):
            super().__init__(context, rows=rows)

        def recipients(self, uids):
            self.calls.append("recipients")
            entries = [dict(entry) for entry in (to_entries or [])]
            return {str(uid): {"to": entries, "cc": []} for uid in uids}

    return _ConfiguredPlugin()


def _plugin_cli(home: Path, argv, plugin: object):
    return run_cli(home, list(argv), registry=_registry(plugin))


class _AppleCase(unittest.TestCase):
    """One synthetic Apple Mail store per test, driven through ``cli.main``."""

    body_samples = False
    attachments = False
    extended = False

    def setUp(self) -> None:
        self.fx = build_store(
            body_samples=self.body_samples,
            attachments=self.attachments,
            extended=self.extended,
        )
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        write_config(self.fx.home, DEFAULT_CONFIG)

    def fixture_registry(self) -> BackendRegistry:
        return BackendRegistry(entry_points=[apple_mail_entry(self.fx)])

    def run_cli(self, *argv: str):
        return run_cli(self.fx.home, list(argv), registry=self.fixture_registry())

    def run_ok(self, *argv: str) -> dict:
        code, payload, stderr = self.run_cli(*argv)
        self.assertEqual(code, 0, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return payload

    # -- Outlook helpers ---------------------------------------------------- #

    def _outlook_items(self) -> "fk.FakeOutlook":
        return fk.FakeOutlook.item_matrix(
            datetime(2026, 11, 4, 12, 0, tzinfo=timezone.utc)
        )

    def _outlook_registry(self, fake) -> BackendRegistry:
        return BackendRegistry(entry_points=[outlook_entry(self.fx.home, fake)])

    def _outlook_config(self):
        write_config(self.fx.home, '[scope."outlook:ana@example.com"]\n')
        return load_config(self.fx.home)

    def run_error(self, *argv: str, exit_code: int, code: str) -> dict:
        actual, payload, stderr = self.run_cli(*argv)
        self.assertEqual(actual, exit_code, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["code"], code)
        return payload

    def backend(self) -> AppleMailBackend:
        store = open_store(
            mail_root=self.fx.mail_root, tmp_root=self.fx.home / "tmp"
        )
        self.addCleanup(store.close)
        labels = AccountLabels(self.fx.accounts_db, tmp_dir=self.fx.home / "tmp")
        return AppleMailBackend(store=store, labels=labels)

    def config(self):
        return load_config(self.fx.home)

    def message_by_uid(self, payload: dict, uid: int) -> dict:
        wanted = prefixed_uid(uid)
        for message in payload["messages"]:
            if message["uid"] == wanted:
                return message
        self.fail(f"uid {wanted} not in result")


# --------------------------------------------------------------------------- #
# UT-FLD-01 — default row
# --------------------------------------------------------------------------- #


class DefaultRowTests(_AppleCase):
    """UT-FLD-01: the six-field default row of ``search`` and ``new``."""

    def test_ut_fld_01_01_default_rows_have_six_fields_with_full_row_values(self) -> None:
        """UT-FLD-01.01: default row has the six canonical fields with the full row values."""
        config = self.config()
        registry = self.fixture_registry()
        default = search.run_search(config, search.Filters(), registry=registry)
        full = search.run_search(
            config, search.Filters(), registry=registry, fields=("all",)
        )
        self.assertEqual(list(default["messages"][0]), list(DEFAULT_ROW_FIELDS))
        for short, complete in zip(default["messages"], full["messages"]):
            self.assertEqual(list(short), list(DEFAULT_ROW_FIELDS))
            for name in DEFAULT_ROW_FIELDS:
                self.assertEqual(short[name], complete[name], name)

        store = StateStore(self.fx.home)
        new_default = search.run_new(config, store, peek=True, registry=registry)
        new_full = search.run_new(
            config, StateStore(self.fx.home),
            peek=True, fields=("all",), registry=registry,
        )
        self.assertTrue(new_default["messages"])
        for short, complete in zip(new_default["messages"], new_full["messages"]):
            self.assertEqual(list(short), list(DEFAULT_ROW_FIELDS))
            for name in DEFAULT_ROW_FIELDS:
                self.assertEqual(short[name], complete[name], name)
        self._assert_outlook_default_row()

    def _assert_outlook_default_row(self) -> None:
        """The Outlook double gives the same six-field default row (UT-FLD-01.01)."""
        fake = self._outlook_items()
        registry = self._outlook_registry(fake)
        config = self._outlook_config()
        default = search.run_search(
            config, search.Filters(since=0.0, limit=200), registry=registry
        )
        full = search.run_search(
            config, search.Filters(since=0.0, limit=200), fields=("all",), registry=registry
        )
        self.assertGreater(default["count"], 0)
        for short, complete in zip(default["messages"], full["messages"]):
            self.assertEqual(list(short), list(DEFAULT_ROW_FIELDS))
            for name in DEFAULT_ROW_FIELDS:
                self.assertEqual(short[name], complete[name], name)

    def test_ut_fld_01_02_response_fields_do_not_change(self) -> None:
        """UT-FLD-01.02: only ``content_notice`` is added outside ``messages[]``."""
        default = self.run_ok("search", "--since", "1mo", "--subject", "Invoice 2026-10")
        full = self.run_ok(
            "search", "--since", "1mo", "--subject", "Invoice 2026-10", "--fields", "all"
        )
        self.assertEqual(set(default), set(full))
        self.assertIn("content_notice", default)
        self.assertEqual(default["hint"], full["hint"])
        self.assertEqual(default["truncated"], full["truncated"])
        self.assertEqual(default["scan"]["mode"], full["scan"]["mode"])
        self.assertEqual(default["scan"]["candidates"], full["scan"]["candidates"])
        self.assertEqual(default["scan"]["messages_read"], full["scan"]["messages_read"])

        new_default = self.run_ok("new", "--peek", "--limit", "1")
        new_full = self.run_ok("new", "--peek", "--limit", "1", "--fields", "all")
        self.assertEqual(set(new_default), set(new_full))
        self.assertEqual(new_default["cursors"], new_full["cursors"])
        self.assertEqual(new_default["hint"], new_full["hint"])
        self.assertEqual(new_default["scan"]["messages_read"], new_full["scan"]["messages_read"])


# --------------------------------------------------------------------------- #
# UT-FLD-02 — no body reads
# --------------------------------------------------------------------------- #


class NoBodyReadTests(_AppleCase):
    """UT-FLD-02: the default row reads headers instead of bodies."""

    body_samples = True

    def test_ut_fld_02_01_search_and_new_read_no_bodies(self) -> None:
        """UT-FLD-02.01: without ``--text`` no body is extracted and one header block is read per row."""
        extract = mock.patch.object(emlx, "_extract_body", wraps=emlx._extract_body)
        with extract as spy:
            payload = self.run_ok("search", "--since", "1y", "--subject", "Invoice 2026-10")
        self.assertEqual(spy.call_count, 0)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["scan"]["messages_read"], 1)

        with mock.patch.object(
            emlx, "_extract_body", wraps=emlx._extract_body
        ) as spy:
            new_payload = self.run_ok("new", "--limit", "1")
        self.assertEqual(spy.call_count, 0)
        self.assertEqual(new_payload["count"], 1)
        self.assertEqual(new_payload["scan"]["messages_read"], 1)

    def test_ut_fld_02_02_outlook_reads_no_body_members(self) -> None:
        """UT-FLD-02.02: the Outlook default row opens items for headers only."""
        fake = fk.FakeOutlook.item_matrix(
            datetime(2026, 11, 4, 12, 0, tzinfo=timezone.utc)
        )
        backend = self._backend(fake)
        write_config(self.fx.home, '[scope."outlook:ana@example.com"]\n')
        seen: dict[str, object] = {}
        original_close = backend.close

        def record_close() -> None:
            seen.update(opened=set(backend._messages._opened), count=backend.items_opened)
            original_close()

        backend.close = record_close
        payload = self._search(backend)
        self.assertGreater(payload["count"], 0)
        for member in ("Body", "HTMLBody", "BodyFormat"):
            self.assertEqual(
                fake.call_log.count(kind="Item", member=member), 0, member
            )
        # An S/MIME or unopenable item gives no header read and is never opened.
        from mailquery.native_ids import short_id

        unopened = {
            short_id(fake.item(key).entry_id, 10)
            for key in (
                "smime_encrypted",
                "smime_signed",
                "unopenable_with_attachments",
                "unopenable_without_attachments",
            )
        }
        returned = {message["uid"].split(":", 1)[1] for message in payload["messages"]}
        self.assertTrue(unopened <= returned)
        self.assertEqual(
            seen["count"], len(returned) - len(unopened & returned)
        )
        for uid in unopened:
            self.assertNotIn(uid, seen["opened"])

    def test_ut_fld_02_03_text_without_body_fields_returns_no_body(self) -> None:
        """UT-FLD-02.03: ``--text`` reads the body to filter but the row carries no body fields."""
        with mock.patch.object(
            emlx, "_extract_body", wraps=emlx._extract_body
        ) as spy:
            payload = self.run_ok("search", "--text", "Sender headers", "--since", "1d")
        self.assertGreater(spy.call_count, 0)
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertEqual(payload["count"], 1)
        self.assertEqual(list(payload["messages"][0]), list(DEFAULT_ROW_FIELDS))

    def test_ut_fld_02_04_plugin_reads_no_body(self) -> None:
        """UT-FLD-02.04: a plugin default row calls neither ``load_snippet`` nor ``load_body``."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            _plugin_scope(home)
            plugin = _plugin(
                rows=[
                    _plugin_row(
                        uid="row-1",
                        subject="Pago https://evil.example/pay",
                        sender_name="Banco",
                        headers={
                            "Authentication-Results": "mx; spf=softfail dkim=none dmarc=fail",
                            "Reply-To": "otro@other.example",
                        },
                    )
                ]
            )
            code, payload, stderr = _plugin_cli(home, ["search", "--since", "2020-01-01"], plugin)
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertNotIn("load_body", plugin.calls)
        self.assertNotIn("load_snippet", plugin.calls)
        message = payload["messages"][0]
        self.assertEqual(list(message), list(DEFAULT_ROW_FIELDS))
        codes = _warning_codes(payload["warnings"])
        self.assertNotIn("W_SENDER_AUTH_FAILED", codes)
        self.assertNotIn("W_REPLY_TO_MISMATCH", codes)

    def test_ut_fld_02_05_missing_emlx_reads_no_headers(self) -> None:
        """UT-FLD-02.05: a missing ``.emlx`` gives no header read, no count and no warnings."""
        payload = self.run_ok("search", "--since", "1y", "--subject", "Missing body")
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["scan"]["messages_read"], 0)
        self.assertEqual(payload["warnings"], [])

    def test_ut_fld_02_06_to_filter_reads_recipients_without_delivering_them(self) -> None:
        """UT-FLD-02.06: ``--to`` filters on recipients without adding them to the row."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            _plugin_scope(home)
            plugin = _plugin(
                rows=[_plugin_row(uid="row-1", subject="Plain subject")],
                to_entries=[{"name": "https://evil.example/ana", "address": "ana@example.com"}],
            )
            code, payload, stderr = _plugin_cli(
                home, ["search", "--to", "evil.example", "--since", "2020-01-01"], plugin
            )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertEqual(payload["count"], 1)
        message = payload["messages"][0]
        self.assertNotIn("to", message)
        self.assertNotIn("cc", message)
        self.assertEqual(_warning_codes(payload["warnings"]), [])

    # -- Outlook helpers ---------------------------------------------------- #

    def _backend(self, fake):
        context = PluginContext(
            home=self.fx.home, tmp_dir=self.fx.home / "tmp", driver="outlook"
        )
        backend = OutlookBackend(
            context,
            outlook_app=fake,
            registry=fake.registry,
            security_center=fake.security_center,
            pywin32=None,
            tmp_root=self.fx.home / "tmp",
        )
        self.addCleanup(backend.close)
        return backend

    def _search(self, backend) -> dict:
        patcher = mock.patch.object(outlook_mailboxes, "get_drive_type", self._fake_drive_type)
        patcher.start()
        self.addCleanup(patcher.stop)
        config = load_config(self.fx.home)
        registry = BackendRegistry(entry_points=[_entry_for("outlook", backend, dict(OutlookBackend.capabilities))])
        return search.run_search(
            config, search.Filters(since=0.0, limit=200), registry=registry
        )

    @staticmethod
    def _fake_drive_type(path: str) -> int:
        return fk.DRIVE_FIXED


# --------------------------------------------------------------------------- #
# UT-FLD-03 — ``--fields`` in search and new
# --------------------------------------------------------------------------- #


class SearchFieldsTests(_AppleCase):
    """UT-FLD-03: ``--fields`` extends the search/new row."""

    body_samples = True

    def test_ut_fld_03_01_snippet_is_appended(self) -> None:
        """UT-FLD-03.01: ``--fields snippet`` adds ``snippet`` at the end of the default row."""
        payload = self.run_ok("search", "--since", "1y", "--subject", "Sender headers", "--fields", "snippet")
        message = payload["messages"][0]
        self.assertEqual(list(message), [*DEFAULT_ROW_FIELDS, "snippet"])
        self.assertIn("hxxps://evil.example/pay", message["snippet"])

    def test_ut_fld_03_02_all_gives_the_full_row(self) -> None:
        """UT-FLD-03.02: ``--fields all`` gives the full search row in canonical order."""
        payload = self.run_ok("search", "--since", "1y", "--subject", "Sender headers", "--fields", "all")
        self.assertEqual(list(payload["messages"][0]), list(SEARCH_ROW_FIELDS))

    def test_ut_fld_03_03_comma_and_repeated_values_match(self) -> None:
        """UT-FLD-03.03: ``to,uid`` and ``uid`` + ``to`` give the default row plus ``to``."""
        comma = self.run_ok("search", "--since", "1y", "--subject", "Invoice 2026-10", "--fields", "to,uid")
        repeated = self.run_ok(
            "search", "--since", "1y", "--subject", "Invoice 2026-10", "--fields", "uid", "--fields", "to"
        )
        expected = [
            "uid",
            "subject",
            "from",
            "to",
            "date_received",
            "is_read",
            "has_attachments",
        ]
        self.assertEqual(list(comma["messages"][0]), expected)
        self.assertEqual(comma["messages"], repeated["messages"])

    def test_ut_fld_03_04_unknown_and_empty_fields_are_usage_errors(self) -> None:
        """UT-FLD-03.04: unknown or empty names ⇒ E_USAGE with the search field list."""
        for names in (["remitente"], [""], ["uid,,to"]):
            with self.subTest(fields=names):
                payload = self.run_error(
                    "search", "--since", "1y", "--fields", *names, exit_code=2, code="E_USAGE"
                )
                name = "" if names != ["remitente"] else "remitente"
                self.assertIn(
                    f"unknown field '{name}' in --fields", payload["errors"][0]
                )
                self.assertEqual(payload["hint"], f"valid fields: {SEARCH_FIELDS_TEXT}")

    def test_ut_fld_03_05_error_happens_before_the_home_and_the_store(self) -> None:
        """UT-FLD-03.05: ``--fields`` is validated before creating the home and opening the store."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                mock.patch.object(
                    cli_mod, "ensure_app_home", side_effect=AssertionError("home")
                ),
                mock.patch(
                    "mailquery_plugins.apple_mail.store.open_store",
                    side_effect=AssertionError("store"),
                ),
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                code = cli_mod.main(["search", "--since", "1y", "--fields", "nope"], home=home)
        self.assertEqual(code, 2)
        self.assertFalse(home.exists())
        self.assertEqual(json.loads(stdout.getvalue())["code"], "E_USAGE")

    def test_ut_fld_03_06_field_names_are_case_sensitive(self) -> None:
        """UT-FLD-03.06: spaces around names are stripped and names stay case-sensitive."""
        spaced = self.run_ok("search", "--since", "1y", "--subject", "Invoice 2026-10", "--fields", "to, uid")
        plain = self.run_ok("search", "--since", "1y", "--subject", "Invoice 2026-10", "--fields", "to,uid")
        self.assertEqual(spaced["messages"], plain["messages"])
        for name in ("ALL", "Snippet"):
            with self.subTest(name=name):
                payload = self.run_error(
                    "search", "--since", "1y", "--fields", name, exit_code=2, code="E_USAGE"
                )
                self.assertIn(
                    f"unknown field '{name}' in --fields", payload["errors"][0]
                )
        single = self.run_error("search", "--since", "1y", "--fields", " ", exit_code=2, code="E_USAGE")
        self.assertIn("unknown field '' in --fields", single["errors"][0])


# --------------------------------------------------------------------------- #
# UT-FLD-04 — ``show --fields``
# --------------------------------------------------------------------------- #


class ShowFieldsTests(_AppleCase):
    """UT-FLD-04: ``--fields`` selects the fields of ``show``."""

    attachments = True

    def test_ut_fld_04_01_attachments_only(self) -> None:
        """UT-FLD-04.01: ``--fields attachments`` delivers only ``uid`` and the attachments."""
        payload = self.run_ok("show", prefixed_uid(UID_ATTACH_MULTI), "--fields", "attachments")
        message = shown_message(payload)
        self.assertEqual(list(message), ["uid", "attachments"])
        self.assertTrue(message["attachments"])
        self.assertEqual(_warning_codes(payload["warnings"]), [])

        smime = self.run_ok(
            "show", prefixed_uid(UID_ATTACH_SMIME), "--fields", "attachments"
        )
        self.assertEqual(list(shown_message(smime)), ["uid", "attachments"])
        self.assertEqual(shown_message(smime)["attachments"], [])
        self.assertEqual(_warning_codes(smime["warnings"]), [])

    def test_ut_fld_04_02_body_text_does_not_query_attachments(self) -> None:
        """UT-FLD-04.02: ``--fields body_text`` never calls the attachment operations."""
        backend = self.backend()
        config = self.config()
        backend.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
        registry = BackendRegistry(entry_points=[apple_mail_spy_entry(backend)])
        with (
            mock.patch.object(backend, "attachments", side_effect=AssertionError("attachments")),
            mock.patch.object(
                backend, "attachment_names", side_effect=AssertionError("attachment_names")
            ),
        ):
            payload = search.run_show(
                config, prefixed_uid(UID_ATTACH_MULTI), registry=registry,
                fields=("body_text",),
            )
        self.assertEqual(
            list(run_show_message(payload)),
            ["uid", "body_text", "body_truncated", "quoted_chars"],
        )
        self.assertTrue(run_show_message(payload)["body_text"])

    def test_ut_fld_04_03_headers_without_reading_the_body(self) -> None:
        """UT-FLD-04.03: ``--fields headers`` reads the header block only."""
        config = self.config()
        with mock.patch.object(
            emlx, "_extract_body", side_effect=AssertionError("body")
        ):
            payload = search.run_show(
                config, prefixed_uid(2714), registry=self.fixture_registry(),
                fields=("headers",),
            )
        self.assertEqual(list(run_show_message(payload)), ["uid", "headers"])
        self.assertEqual(
            set(run_show_message(payload)["headers"]),
            {"From", "To", "Cc", "Subject", "Date", "Message-ID"},
        )

    def test_ut_fld_04_04_without_fields_show_is_unchanged(self) -> None:
        """UT-FLD-04.04: without ``--fields``, ``show`` returns the default row."""
        from mailquery.search import SHOW_DEFAULT_FIELDS

        default = self.run_ok("show", prefixed_uid(UID_ATTACH_MULTI))
        full = self.run_ok(
            "show", prefixed_uid(UID_ATTACH_MULTI), "--fields", "all"
        )
        self.assertEqual(list(shown_message(default)), list(SHOW_DEFAULT_FIELDS))
        for name in SHOW_DEFAULT_FIELDS:
            self.assertEqual(shown_message(default)[name], shown_message(full)[name])
        self.assertIn("content_notice", default)

    def test_ut_fld_04_05_unknown_field_uses_the_show_list(self) -> None:
        """UT-FLD-04.05: an unknown show field ⇒ E_USAGE with the show field list."""
        payload = self.run_error(
            "show", prefixed_uid(UID_ATTACH_MULTI), "--fields", "snippet",
            exit_code=2, code="E_USAGE",
        )
        self.assertIn("unknown field 'snippet' in --fields", payload["errors"][0])
        self.assertEqual(payload["hint"], f"valid fields: {SHOW_FIELDS_TEXT}")

    def test_ut_fld_04_06_source_and_partial_read_and_deliver_the_body(self) -> None:
        """UT-FLD-04.06: ``source`` and ``partial`` alone read the body and keep its warnings."""
        for field in ("source", "partial"):
            with self.subTest(field=field):
                payload = self.run_ok(
                    "show", prefixed_uid(83180), "--fields", field
                )
                self.assertEqual(list(shown_message(payload)), ["uid", field])
                self.assertIn("W_EMLX_CORRUPT", _warning_codes(payload["warnings"]))



# --------------------------------------------------------------------------- #
# UT-FLD-08 -- conversation_id in search, new and show
# --------------------------------------------------------------------------- #


def _set_conversation_ids(envelope_index: Path, values: dict[int, int | None]) -> None:
    """Write ``messages.conversation_id`` of the fixture rows before opening the store."""
    connection = sqlite3.connect(envelope_index)
    try:
        for uid, value in values.items():
            connection.execute(
                "UPDATE messages SET conversation_id = ? WHERE ROWID = ?", (value, uid)
            )
        connection.commit()
    finally:
        connection.close()


class ConversationIdFieldTests(_AppleCase):
    """UT-FLD-08: the conversation identifier in the three commands."""

    CONVERSATION = 918_273_645
    NEGATIVE = -6_123_456_789_012_345_678

    def setUp(self) -> None:
        super().setUp()
        _set_conversation_ids(
            self.fx.envelope_index,
            {2714: self.CONVERSATION, 79658: self.CONVERSATION, 830: self.NEGATIVE},
        )

    def test_ut_fld_08_01_default_row_keeps_six_fields(self) -> None:
        """UT-FLD-08.01: search and new without ``--fields`` do not carry it."""
        for argv in (("search", "--since", "1mo"), ("new", "--peek", "--limit", "5")):
            with self.subTest(argv=argv):
                payload = self.run_ok(*argv)
                self.assertTrue(payload["messages"])
                for message in payload["messages"]:
                    self.assertEqual(list(message), list(DEFAULT_ROW_FIELDS))

    def test_ut_fld_08_02_fields_selects_it_after_uid_and_all_after_message_id(self) -> None:
        """UT-FLD-08.02: ``--fields conversation_id`` adds it after ``uid``; ``all`` puts it after ``message_id``."""
        with mock.patch.object(
            emlx, "_extract_body", wraps=emlx._extract_body
        ) as spy:
            selected = self.run_ok(
                "search", "--since", "1y", "--subject", "Invoice 2026-10", "--fields", "conversation_id"
            )
            new_selected = self.run_ok(
                "new", "--peek", "--limit", "1", "--fields", "conversation_id"
            )
        self.assertEqual(spy.call_count, 0)
        full = self.run_ok("search", "--since", "1y", "--subject", "Invoice 2026-10", "--fields", "all")
        message = selected["messages"][0]
        self.assertEqual(
            list(message),
            ["uid", "conversation_id", *[name for name in DEFAULT_ROW_FIELDS if name != "uid"]],
        )
        self.assertEqual(message["conversation_id"], f"apple_mail:{self.CONVERSATION}")
        complete = full["messages"][0]
        self.assertEqual(
            list(complete).index("conversation_id"),
            list(complete).index("message_id") + 1,
        )
        self.assertEqual(complete["conversation_id"], f"apple_mail:{self.CONVERSATION}")
        for new_message in new_selected["messages"]:
            self.assertEqual(
                list(new_message),
                ["uid", "conversation_id", *[name for name in DEFAULT_ROW_FIELDS if name != "uid"]],
            )
            value = new_message["conversation_id"]
            self.assertTrue(
                value is None or re.fullmatch(r"apple_mail:-?[0-9]+", value), value
            )

    def test_ut_fld_08_03_show_includes_it_after_message_id(self) -> None:
        """UT-FLD-08.03: ``show`` without ``--fields`` carries it after ``message_id``."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "all")
        keys = list(shown_message(payload))
        self.assertEqual(keys, list(SHOW_FIELDS))
        self.assertEqual(keys.index("conversation_id"), keys.index("message_id") + 1)
        default = self.run_ok("show", prefixed_uid(2714))
        self.assertNotIn("conversation_id", shown_message(default))
        self.assertEqual(
            shown_message(payload)["conversation_id"], f"apple_mail:{self.CONVERSATION}"
        )

    def test_ut_fld_08_04_show_fields_conversation_id_reads_no_body(self) -> None:
        """UT-FLD-08.04: only ``uid`` and ``conversation_id``, without body or attachments."""
        with (
            mock.patch.object(
                emlx, "_extract_body", wraps=emlx._extract_body
            ) as body_spy,
            mock.patch.object(
                AppleMailBackend, "attachment_names", autospec=True
            ) as names_spy,
            mock.patch.object(
                AppleMailBackend, "attachments", autospec=True
            ) as attachments_spy,
        ):
            payload = self.run_ok(
                "show", prefixed_uid(2714), "--fields", "conversation_id"
            )
        self.assertEqual(body_spy.call_count, 0)
        self.assertEqual(names_spy.call_count, 0)
        self.assertEqual(attachments_spy.call_count, 0)
        self.assertEqual(list(shown_message(payload)), ["uid", "conversation_id"])
        self.assertEqual(
            shown_message(payload)["conversation_id"], f"apple_mail:{self.CONVERSATION}"
        )

    def test_ut_fld_08_05_invalid_values_are_null(self) -> None:
        """UT-FLD-08.05: a value outside the native-id format is null, without error."""
        for value in (
            123,
            ["x"],
            "with space",
            "line\nbreak",
            "\x1b[31m",
            ".abc",
            "a..b",
            "x" * 1025,
        ):
            with self.subTest(value=value):
                self.assertIsNone(search._format_conversation_id("apple_mail", value))
        self.assertIsNone(search._format_conversation_id("apple_mail", None))
        self.assertIsNone(search._format_conversation_id("apple_mail", ""))
        self.assertEqual(
            search._format_conversation_id("apple_mail", str(self.NEGATIVE)),
            f"apple_mail:{self.NEGATIVE}",
        )


# --------------------------------------------------------------------------- #
# UT-FLD-05 — warnings follow the delivered fields
# --------------------------------------------------------------------------- #


class DeliveredWarningsTests(_AppleCase):
    """UT-FLD-05: content warnings depend on the delivered fields."""

    body_samples = True
    extended = True

    def test_ut_fld_05_01_body_warnings_only_with_the_body(self) -> None:
        """UT-FLD-05.01: hidden text and body URLs count only when the body is delivered."""
        default = self.run_ok("search", "--since", "1y", "--subject", "Hidden html body")
        self.assertEqual(_warning_codes(default["warnings"]), [])
        for fields in ("snippet", "body", "all"):
            with self.subTest(fields=fields):
                payload = self.run_ok(
                    "search", "--since", "1y", "--subject", "Hidden html body", "--fields", fields
                )
                self.assertIn("W_HIDDEN_CONTENT", _warning_codes(payload["warnings"]))

        links_default = self.run_ok("search", "--since", "1y", "--subject", "Sender headers")
        self.assertNotIn("W_EXTERNAL_LINKS", _warning_codes(links_default["warnings"]))
        for fields in ("snippet", "body", "all"):
            with self.subTest(fields=fields):
                payload = self.run_ok(
                    "search", "--since", "1y", "--subject", "Sender headers", "--fields", fields
                )
                self.assertIn("W_EXTERNAL_LINKS", _warning_codes(payload["warnings"]))

        show = self.run_ok(
            "show", prefixed_uid(UID_BODY_SENDER_HEADERS), "--fields", "body_text"
        )
        self.assertIn("W_EXTERNAL_LINKS", _warning_codes(show["warnings"]))

    def test_ut_fld_05_02_subject_and_recipient_urls(self) -> None:
        """UT-FLD-05.02: a subject URL counts by default; a recipient URL only with ``to``."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            _plugin_scope(home)
            row = _plugin_row(uid="row-1", subject="Pago https://evil.example/pay")
            plugin = _plugin(
                rows=[row],
                to_entries=[
                    {"name": "https://evil.example/ana", "address": "ana@example.com"}
                ],
            )
            code, default, stderr = _plugin_cli(
                home, ["search", "--since", "2020-01-01"], plugin
            )
            self.assertEqual(code, 0, f"{default} {stderr}")
            assert default is not None
            self.assertIn("W_EXTERNAL_LINKS: 1 external link(s)", default["warnings"][0])
            code, with_to, stderr = _plugin_cli(
                home,
                ["search", "--since", "2020-01-01", "--fields", "to"],
                _plugin(
                    rows=[row],
                    to_entries=[
                        {"name": "https://evil.example/ana", "address": "ana@example.com"}
                    ],
                ),
            )
            self.assertEqual(code, 0, f"{with_to} {stderr}")
            assert with_to is not None
            self.assertIn("W_EXTERNAL_LINKS: 2 external link(s)", with_to["warnings"][0])

    def test_ut_fld_05_03_sender_warnings_always_appear(self) -> None:
        """UT-FLD-05.03: the sender warnings appear with and without ``--fields``."""
        for argv in (
            ("search", "--since", "1y", "--subject", "Sender headers"),
            ("search", "--since", "1y", "--subject", "Sender headers", "--fields", "all"),
            ("show", prefixed_uid(UID_BODY_SENDER_HEADERS), "--fields", "attachments"),
        ):
            with self.subTest(argv=argv):
                payload = self.run_ok(*argv)
                codes = _warning_codes(payload["warnings"])
                self.assertIn("W_SENDER_AUTH_FAILED", codes)
                self.assertIn("W_REPLY_TO_MISMATCH", codes)

    def test_ut_fld_05_04_body_status_warnings_need_a_delivered_body(self) -> None:
        """UT-FLD-05.04: body-status warnings need the body; ``--text`` alone does not emit them."""
        default = self.run_ok("search", "--since", "1y", "--subject", "Signed S/MIME with auth results")
        self.assertNotIn("W_BODY_UNREADABLE", _warning_codes(default["warnings"]))
        full = self.run_ok(
            "search", "--since", "1y", "--subject", "Signed S/MIME with auth results", "--fields", "all"
        )
        self.assertIn("W_BODY_UNREADABLE", _warning_codes(full["warnings"]))

        missing = self.run_ok("search", "--since", "1y", "--subject", "Missing body")
        self.assertNotIn("W_EMLX_MISSING", _warning_codes(missing["warnings"]))
        missing_full = self.run_ok("search", "--since", "1y", "--subject", "Missing body", "--fields", "all")
        self.assertIn("W_EMLX_MISSING", _warning_codes(missing_full["warnings"]))

        text = self.run_ok("search", "--text", "Signed", "--since", "1d")
        self.assertNotIn("W_BODY_UNREADABLE", _warning_codes(text["warnings"]))
        text_full = self.run_ok(
            "search", "--text", "Signed", "--since", "1d", "--fields", "snippet"
        )
        self.assertNotIn("W_BODY_UNREADABLE", _warning_codes(text_full["warnings"]))

    def test_ut_fld_05_05_attachments_unavailable_only_with_attachments(self) -> None:
        """UT-FLD-05.05: ``W_ATTACHMENTS_UNAVAILABLE`` only when ``show`` delivers attachments."""
        headers = self.run_ok(
            "show", prefixed_uid(UID_MISSING_EMLX_ATTACH), "--fields", "headers"
        )
        self.assertNotIn("W_ATTACHMENTS_UNAVAILABLE", _warning_codes(headers["warnings"]))
        attachments = self.run_ok(
            "show", prefixed_uid(UID_MISSING_EMLX_ATTACH), "--fields", "attachments"
        )
        self.assertIn(
            "W_ATTACHMENTS_UNAVAILABLE", _warning_codes(attachments["warnings"])
        )


# --------------------------------------------------------------------------- #
# UT-FLD-06 — ``new --fields``
# --------------------------------------------------------------------------- #


class NewFieldsTests(_AppleCase):
    """UT-FLD-06: ``new --fields`` extends the row without touching the cursor."""

    body_samples = True

    def _seed_state(self) -> None:
        updated = "2026-01-01T00:00:00Z"
        cursor = {
            "last_date_received": int((self.fx.now - timedelta(hours=2)).timestamp()),
            "last_uid": prefixed_uid(1),
            "emitted_uids": [],
            "lookback_seconds": 600,
            "updated_at": updated,
        }
        state = {
            "schema": 3, "updated_at": updated, "last_run": None,
            "cursors": {"apple_mail": cursor},
        }
        write_state(self.fx.home, state)

    def test_ut_fld_06_01_snippet_is_added(self) -> None:
        """UT-FLD-06.01: ``new --fields snippet`` adds the snippet to the default row."""
        payload = self.run_ok("new", "--peek", "--limit", "2", "--fields", "snippet")
        self.assertTrue(payload["messages"])
        for message in payload["messages"]:
            self.assertEqual(list(message), [*DEFAULT_ROW_FIELDS, "snippet"])

    def _state_after_new(self, *extra: str) -> dict:
        """Run ``new`` from the seeded state and return it with the run timestamps masked."""
        self._seed_state()
        self.run_ok("new", "--limit", "2", *extra)
        state = json.loads((self.fx.home / "state.json").read_text(encoding="utf-8"))
        # The run timestamps use the wall clock, so two runs can land on
        # different seconds; the cursor and the emitted uids are what must match.
        state["updated_at"] = "<ISO>"
        if state.get("last_run"):
            state["last_run"]["at"] = "<ISO>"
        for cursor in state.get("cursors", {}).values():
            cursor["updated_at"] = "<ISO>"
        return state

    def test_ut_fld_06_02_cursor_advances_the_same(self) -> None:
        """UT-FLD-06.02: the state after ``new --fields snippet`` equals the plain ``new`` state."""
        with_fields = self._state_after_new("--fields", "snippet")
        plain = self._state_after_new()
        self.assertEqual(with_fields, plain)


# --------------------------------------------------------------------------- #
# UT-FLD-07 — final F1 compatibility
# --------------------------------------------------------------------------- #


class CompatibilityTests(_AppleCase):
    """UT-FLD-07: only ``content_notice`` is new with the full row."""

    def test_ut_fld_07_01_only_content_notice_is_new(self) -> None:
        """UT-FLD-07.01: the full row is 2.0.x plus ``conversation_id`` and the notice is the only new key."""
        search_payload = self.run_ok("search", "--since", "1mo", "--fields", "all")
        for message in search_payload["messages"]:
            self.assertEqual(list(message), list(FULL_ROW_FIELDS))
        self.assertEqual(
            set(search_payload),
            {
                "ok",
                "command",
                "generated_at",
                "content_notice",
                "count",
                "truncated",
                "hint",
                "warnings",
                "messages",
                "scan",
            },
        )
        new_payload = self.run_ok("new", "--peek", "--fields", "all")
        for message in new_payload["messages"]:
            self.assertEqual(list(message), list(FULL_ROW_FIELDS))
        self.assertEqual(
            set(new_payload),
            {
                "ok",
                "command",
                "generated_at",
                "content_notice",
                "count",
                "truncated",
                "hint",
                "warnings",
                "messages",
                "scan",
                "cursors",
            },
        )
        show_payload = self.run_ok("show", prefixed_uid(2714), "--fields", "all")
        self.assertEqual(list(shown_message(show_payload)), list(SHOW_FIELDS))
        self.assertEqual(
            set(show_payload),
            {
                "ok",
                "command",
                "generated_at",
                "content_notice",
                "messages",
                "failed",
                "not_delivered",
                "warnings",
            },
        )


# --------------------------------------------------------------------------- #
# DOC-10 — documentation of the row and of ``--fields``
# --------------------------------------------------------------------------- #


class DocumentationTests(unittest.TestCase):
    """DOC-10: help, READMEs, skill and recipes describe the row and ``--fields``."""

    def _help(self, command: str) -> str:
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main([command, "--help"])
        self.assertEqual(code, 0, stderr.getvalue())
        return stdout.getvalue()

    def test_doc_10_01_help_lists_the_fields_of_each_command(self) -> None:
        """DOC-10.01: each command help describes ``--fields`` with its field list."""
        for command, expected in (
            ("search", SEARCH_FIELDS_TEXT),
            ("new", SEARCH_FIELDS_TEXT),
            ("show", SHOW_FIELDS_TEXT),
        ):
            text = self._help(command)
            self.assertIn("--fields", text)
            self.assertIn(expected, " ".join(text.split()))

    def test_doc_10_02_readmes_document_the_default_row_and_fields(self) -> None:
        """DOC-10.02: both READMEs document the default row and ``--fields`` with examples."""
        english = (_ROOT / "README.md").read_text(encoding="utf-8")
        spanish = (_ROOT / "README.es.md").read_text(encoding="utf-8")
        for text in (english, spanish):
            for expected in ("--fields snippet", "--fields all", "--fields attachments"):
                self.assertIn(expected, text)
        for name in DEFAULT_ROW_FIELDS:
            self.assertIn(name, english)
            self.assertIn(name, spanish)
        self.assertIn("default row", english)
        self.assertIn("fila por defecto", spanish)
        self.assertIn("--fields", spanish)

    def test_doc_10_03_skill_explains_the_row_and_the_no_content_triage(self) -> None:
        """DOC-10.03: the skill documents the row, ``new --fields snippet`` and the triage rule."""
        skill = (_ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")
        for expected in (
            "default row",
            "--fields snippet",
            "new --fields snippet",
            "search --unread",
            "Triage with metadata",
        ):
            self.assertIn(expected, skill)

    def test_doc_10_04_recipes_request_the_fields_they_consume(self) -> None:
        """DOC-10.04: the digest recipe asks for the snippet; no recipe consumes an undelivered field."""
        digest = (_ROOT / "docs" / "recipes" / "01-new-mail-digest.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("mailquery new --fields snippet", digest)
        recipe = (
            _ROOT / "docs" / "recipes" / "02-search-invoices.md"
        ).read_text(encoding="utf-8")
        commands = [
            line.strip()
            for line in recipe.splitlines()
            if line.strip().startswith("mailquery search")
        ]
        self.assertTrue(commands)
        for command in commands:
            self.assertIn("--fields", command)

    @staticmethod
    def _flat(text: str) -> str:
        """Return ``text`` with every whitespace run collapsed and backticks removed."""
        return " ".join(text.replace("`", "").split())

    def test_doc_10_05_help_lists_the_fields_once_in_the_option_line(self) -> None:
        """DOC-10.05: the field list appears once, in the ``--fields`` line, without a Notes block."""
        for command, expected in (
            ("search", SEARCH_FIELDS_TEXT),
            ("new", SEARCH_FIELDS_TEXT),
            ("show", SHOW_FIELDS_TEXT),
        ):
            with self.subTest(command=command):
                text = self._flat(self._help(command))
                self.assertEqual(text.count(expected), 1)
                self.assertIn(f"valid fields: {expected}", text)
                self.assertNotIn("Valid fields:", text)
        for command in ("search", "new"):
            with self.subTest(command=command):
                self.assertIn(
                    "body is the body state, its text is body_text in show",
                    self._flat(self._help(command)),
                )

    def test_doc_10_06_skill_lists_the_fields_of_each_command(self) -> None:
        """DOC-10.06: the skill lists each command's fields, ``body``/``body_text`` and the group-by key rule."""
        skill = self._flat(
            (_ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")
        )
        for expected in (
            "The field lists differ per command",
            SEARCH_FIELDS_TEXT,
            SHOW_FIELDS_TEXT,
            "the description of the fields parameter of each MCP tool",
            "the --fields line of <command> --help",
            "In search and new, body is the body state and carries no text; "
            "the body text is body_text, only in show",
            "show UID --fields body_text",
            "the rows of a group omit the key field",
            "--group-by from",
            "--group-by mailbox",
            "--limit is then the messages per group",
        ):
            self.assertIn(expected, skill)

    def test_doc_10_07_skill_cites_only_valid_fields(self) -> None:
        """DOC-10.07: every field the skill attributes to a command is in that command's list."""
        skill = (_ROOT / "skills" / "mailquery" / "SKILL.md").read_text(encoding="utf-8")
        valid = {
            "search": set(SEARCH_ROW_FIELDS) | {"all"},
            "new": set(SEARCH_ROW_FIELDS) | {"all"},
            "show": set(SHOW_FIELDS) | {"all"},
            "mailboxes": set(MAILBOX_FIELDS),
        }
        cited = []
        for span in re.finditer(r"\b(search|new|show|mailboxes)\b([^\n`]*)", skill):
            for match in re.finditer(
                r"--fields[ =](?:\"([^\"]*)\"|'([^']*)'|([a-z_]+(?:,[a-z_]+)*))",
                span.group(2),
            ):
                names = next(group for group in match.groups() if group is not None)
                cited.extend(
                    (span.group(1), name.strip()) for name in names.split(",") if name.strip()
                )
        self.assertTrue(cited)
        for command, name in cited:
            with self.subTest(command=command, field=name):
                self.assertIn(name, valid[command])

    def test_doc_10_08_readmes_list_the_show_fields_and_the_parameter_descriptions(self) -> None:
        """DOC-10.08: both READMEs list the show fields, explain ``body`` and the MCP descriptions."""
        for name, body_phrase, description_phrase in (
            (
                "README.md",
                "body is the body state",
                "the description of each parameter is the help line of its option",
            ),
            (
                "README.es.md",
                "body es el estado del cuerpo",
                "la descripción de cada parámetro es la línea de ayuda de su opción",
            ),
        ):
            with self.subTest(readme=name):
                text = self._flat((_ROOT / name).read_text(encoding="utf-8"))
                self.assertIn(SHOW_FIELDS_TEXT, text)
                self.assertIn("--fields body_text", text)
                self.assertIn(body_phrase, text)
                self.assertIn(description_phrase, text.lower())


# --------------------------------------------------------------------------- #
# UT-FLD-09 — minimal row of show (RF-69, AC-89, AC-48, AC-35)
# --------------------------------------------------------------------------- #


class ShowDefaultRowTests(_AppleCase):
    """UT-FLD-09: the row of ``show`` without ``--fields``."""

    attachments = True

    def test_ut_fld_09_01_default_row_of_apple_mail(self) -> None:
        """UT-FLD-09.01: exactly eight fields in order, over Apple Mail."""
        payload = self.run_ok("show", prefixed_uid(2714))
        message = shown_message(payload)
        self.assertEqual(
            list(message),
            [
                "uid",
                "subject",
                "from",
                "date_received",
                "body_text",
                "body_truncated",
                "quoted_chars",
                "attachments",
            ],
        )
        self.assertEqual(message["uid"], prefixed_uid(2714))
        self.assertEqual(message["subject"], "Invoice 2026-10")
        self.assertEqual(message["from"]["address"], "billing@fixture.example")
        self.assertRegex(message["date_received"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertEqual(message["body_text"], "Please find the invoice attached.")
        self.assertIs(message["body_truncated"], False)
        self.assertEqual(
            message["attachments"],
            [{"index": 1, "name": "invoice-2026-10.pdf", "cached_path": None}],
        )

    def test_ut_fld_09_02_default_row_of_outlook(self) -> None:
        """UT-FLD-09.02: the same eight fields and values over the Outlook double."""
        fake = self._outlook_items()
        config = self._outlook_config()
        uid = outlook_seed_uid(self.fx.home, fake, "normal")
        registry = self._outlook_registry(fake)
        payload = search.run_show(
            config,
            uid,
            registry=registry,
            fields=None,
        )
        message = run_show_message(payload)
        self.assertEqual(
            list(message),
            [
                "uid",
                "subject",
                "from",
                "date_received",
                "body_text",
                "body_truncated",
                "quoted_chars",
                "attachments",
            ],
        )
        self.assertEqual(message["body_text"], "Cuerpo de normal.")
        self.assertIsInstance(message["attachments"], list)

    def test_ut_fld_09_03_fields_all_gives_every_field(self) -> None:
        """UT-FLD-09.03: ``--fields all`` gives ``SHOW_FIELDS`` in its order (AC-35)."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "all")
        self.assertEqual(list(shown_message(payload)), list(SHOW_FIELDS))

    def test_ut_fld_09_04_fields_headers(self) -> None:
        """UT-FLD-09.04: ``--fields headers`` gives ``uid`` and ``headers``."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "headers")
        message = shown_message(payload)
        self.assertEqual(list(message), ["uid", "headers"])
        self.assertIn("Subject", message["headers"])

    def test_ut_fld_09_05_fields_body_text_brings_body_truncated(self) -> None:
        """UT-FLD-09.05: ``--fields body_text`` gives ``uid``, the body and its two companions."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "body_text")
        message = shown_message(payload)
        self.assertEqual(
            list(message), ["uid", "body_text", "body_truncated", "quoted_chars"]
        )
        self.assertIs(message["body_truncated"], False)

    def test_ut_fld_09_06_fields_body_truncated_alone(self) -> None:
        """UT-FLD-09.06: ``--fields body_truncated`` alone gives only ``uid`` and it."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "body_truncated")
        self.assertEqual(list(shown_message(payload)), ["uid", "body_truncated"])

    def test_ut_fld_09_07_truncated_body_keeps_no_warning(self) -> None:
        """UT-FLD-09.07: a 20,001-character body is truncated and emits no ``W_BODY_TRUNCATED``."""
        import dataclasses

        from tests.fixtures import make_fixtures

        message = dataclasses.replace(
            self.fx.message(2714), body="a" * 20_001, html=None
        )
        make_fixtures._write_emlx_files(self.fx.mail_root, message, self.fx.now)
        for argv in (
            ("show", prefixed_uid(2714)),
            ("show", prefixed_uid(2714), "--fields", "body_text"),
        ):
            with self.subTest(argv=argv):
                payload = self.run_ok(*argv)
                message = shown_message(payload)
                self.assertIs(message["body_truncated"], True)
                self.assertEqual(len(message["body_text"]), 20_000)
                self.assertNotIn("W_BODY_TRUNCATED", " ".join(payload["warnings"]))

    def test_ut_fld_09_08_attachments_only_skips_the_body_and_its_warnings(self) -> None:
        """UT-FLD-09.08: ``--fields attachments`` on an unreadable body: no body, no body warning."""
        payload = self.run_ok(
            "show", prefixed_uid(UID_ATTACH_SMIME), "--fields", "attachments"
        )
        message = shown_message(payload)
        self.assertEqual(list(message), ["uid", "attachments"])
        self.assertEqual(message["attachments"], [])
        self.assertEqual(
            [code for code in _warning_codes(payload["warnings"]) if "BODY" in code], []
        )

    def test_ut_fld_09_09_fields_subject_has_no_body_truncated(self) -> None:
        """UT-FLD-09.09: ``--fields subject`` gives ``uid`` and ``subject`` only."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "subject")
        message = shown_message(payload)
        self.assertEqual(list(message), ["uid", "subject"])
        self.assertNotIn("body_truncated", message)


# --------------------------------------------------------------------------- #
# UT-FLD-11 -- the mailbox field as a string (RF-92, AC-106)
# --------------------------------------------------------------------------- #


class MailboxStringTests(_AppleCase):
    """UT-FLD-11: ``mailbox`` is always ``"<account label>/<path>"``, never an object."""

    body_samples = True

    def test_ut_fld_11_01_search_new_and_show_emit_the_string(self) -> None:
        """UT-FLD-11.01: ``--fields mailbox`` and ``--fields all`` give the string."""
        expected = "iCloud (fixture@icloud.com)/INBOX"
        search_payload = self.run_ok("search", "--since", "1y", "--fields", "mailbox")
        self.assertTrue(search_payload["messages"])
        for message in search_payload["messages"]:
            self.assertEqual(
                list(message),
                ["uid", "subject", "from", "date_received", "mailbox", "is_read", "has_attachments"],
            )
        invoice = next(
            message for message in search_payload["messages"] if message["uid"] == prefixed_uid(2714)
        )
        self.assertEqual(invoice["mailbox"], expected)

        full = self.run_ok("search", "--since", "1y", "--fields", "all")
        for message in full["messages"]:
            self.assertIsInstance(message["mailbox"], str)
        self.assertEqual(
            next(
                message for message in full["messages"] if message["uid"] == prefixed_uid(2714)
            )["mailbox"],
            expected,
        )
        facturas = next(
            message for message in full["messages"] if message["uid"] == prefixed_uid(79658)
        )
        self.assertEqual(facturas["mailbox"], "iCloud (fixture@icloud.com)/Facturas")

        new_payload = self.run_ok("new", "--peek", "--limit", "2", "--fields", "mailbox")
        self.assertTrue(new_payload["messages"])
        for message in new_payload["messages"]:
            self.assertIsInstance(message["mailbox"], str)
            self.assertIn("/", message["mailbox"])

        new_all = self.run_ok("new", "--peek", "--limit", "2", "--fields", "all")
        for message in new_all["messages"]:
            self.assertIsInstance(message["mailbox"], str)

        shown = self.run_ok("show", prefixed_uid(2714), "--fields", "mailbox")
        self.assertEqual(shown_message(shown)["mailbox"], expected)
        shown_all = self.run_ok("show", prefixed_uid(2714), "--fields", "all")
        self.assertEqual(shown_message(shown_all)["mailbox"], expected)

    def test_ut_fld_11_02_border_cases_of_the_joined_string(self) -> None:
        """UT-FLD-11.02: uuid fallback and the four combinations of the two parts."""
        accounts = {"A": {"uuid": "A", "label": "iCloud", "email": None}}
        bank = search._mailbox_label_path
        self.assertEqual(bank(accounts, {"account_uuid": "A", "path": "INBOX"}), "iCloud/INBOX")
        self.assertEqual(bank(accounts, {"account_uuid": "A", "path": ""}), "iCloud")
        self.assertEqual(bank(accounts, {"account_uuid": "", "path": "INBOX"}), "INBOX")
        self.assertEqual(bank(accounts, {"account_uuid": "", "path": ""}), "")
        self.assertEqual(
            bank({}, {"account_uuid": "0F1E-UUID", "path": "INBOX"}), "0F1E-UUID/INBOX"
        )
        self.assertEqual(bank(accounts, None), "")

    def test_ut_fld_11_03_no_sanitizing_and_no_compatibility_flag(self) -> None:
        """UT-FLD-11.03: the identifier is copied verbatim and ``--compact-mailbox`` is gone."""
        text = "\x1b[31mhttp://example.test/\u200bINBOX"
        self.assertEqual(
            search._mailbox_label_path(
                {"A": {"uuid": "A", "label": text, "email": None}},
                {"account_uuid": "A", "path": text},
            ),
            f"{text}/{text}",
        )
        code, payload, stderr = self.run_cli("search", "--since", "1y", "--compact-mailbox")
        self.assertEqual(code, 2)
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertIn("--compact-mailbox", stderr)
# UT-FLD-10 — quoted_chars in show and body.quoted_chars (RF-69, RF-72, RF-91)
# --------------------------------------------------------------------------- #


class QuotedCharsFieldTests(_AppleCase):
    """UT-FLD-10: the quoted-text field and the body object of the row."""

    attachments = True

    def test_ut_fld_10_01_default_row_carries_quoted_chars(self) -> None:
        """UT-FLD-10.01: the default row of ``show`` has the eight fields in order."""
        payload = self.run_ok("show", prefixed_uid(2714))
        message = shown_message(payload)
        self.assertEqual(
            list(message),
            [
                "uid",
                "subject",
                "from",
                "date_received",
                "body_text",
                "body_truncated",
                "quoted_chars",
                "attachments",
            ],
        )
        self.assertEqual(message["quoted_chars"], 0)

    def test_ut_fld_10_02_fields_with_and_without_body_text(self) -> None:
        """UT-FLD-10.02: ``quoted_chars`` comes with ``body_text`` and is valid alone."""
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "body_text")
        message = shown_message(payload)
        self.assertEqual(
            list(message), ["uid", "body_text", "body_truncated", "quoted_chars"]
        )
        payload = self.run_ok("show", prefixed_uid(2714), "--fields", "quoted_chars")
        message = shown_message(payload)
        self.assertEqual(list(message), ["uid", "quoted_chars"])
        self.assertEqual(message["quoted_chars"], 0)
        unreadable = self.run_ok(
            "show", prefixed_uid(UID_ATTACH_SMIME), "--fields", "quoted_chars"
        )
        unreadable_message = shown_message(unreadable)
        self.assertEqual(list(unreadable_message), ["uid", "quoted_chars"])
        self.assertEqual(unreadable_message["quoted_chars"], 0)
        self.assertTrue(
            [warning for warning in unreadable["warnings"] if "W_BODY_UNREADABLE" in warning]
        )

    def test_ut_fld_10_03_body_object_of_search_and_new(self) -> None:
        """UT-FLD-10.03: the ``body`` object ends with ``quoted_chars`` in order."""
        payload = self.run_ok("search", "--since", "1y", "--fields", "snippet,body", "--limit", "10")
        bodies = [message["body"] for message in payload["messages"]]
        self.assertTrue(bodies)
        for body in bodies:
            self.assertEqual(
                list(body),
                ["available", "readable", "partial", "truncated", "quoted_chars"],
            )

    def test_ut_fld_10_04_response_cap_with_the_whole_body(self) -> None:
        """UT-FLD-10.04: with ``--keep-quoted`` the 60,000-character cap lists the fourth uid."""
        import dataclasses

        from tests.fixtures import make_fixtures

        uids = (2714, 79658, 83142, 83190)
        for uid in uids:
            message = self.fx.message(uid)
            message = dataclasses.replace(
                message,
                html=(
                    "<div>" + "o" * 100 + "</div><div id=\"divRplyFwdMsg\">"
                    "<b>From:</b> A<br><b>Sent:</b> today<br><b>To:</b> B<br>"
                    + "q" * 30_000
                    + "</div>"
                ),
                body=None,
                extra_headers=(("In-Reply-To", "<parent@fixture.example>"),),
            )
            make_fixtures._write_emlx_files(self.fx.mail_root, message, self.fx.now)
        cut = self.run_ok("show", *[prefixed_uid(uid) for uid in uids])
        self.assertEqual(len(cut["messages"]), 4)
        self.assertTrue(
            all(message["body_truncated"] is False for message in cut["messages"])
        )
        self.assertEqual(cut["not_delivered"], [])
        kept = self.run_ok(
            "show", *[prefixed_uid(uid) for uid in uids], "--keep-quoted"
        )
        self.assertEqual(len(kept["messages"]), 3)
        self.assertTrue(
            all(message["body_truncated"] is True for message in kept["messages"])
        )
        self.assertEqual(kept["not_delivered"], [prefixed_uid(uids[3])])
