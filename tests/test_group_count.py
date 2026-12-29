"""``--group-by``, ``--count`` and the no-results ``hint`` of ``search``.

Covers the TEST-CATALOG groups UT-GRP-01 to UT-GRP-10 (grouping by one and two
keys, the group order and its limits, counting, the errors, the reads, the
scope hint, the warnings and ``content_notice`` of both options, and their
rejection in ``new``) and DOC-11 (help, READMEs and skill of both options).

The stores are the synthetic Apple Mail fixture, the plugin double and the
Outlook double. Every run uses a temporary home: the real ``~/Library/Mail``
and ``~/.mailquery`` are never read.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import output
from mailquery import search
from mailquery.backends.registry import BackendRegistry
from mailquery.config import load_config
from mailquery_plugins.apple_mail import AppleMailBackend
from mailquery_plugins.outlook import OutlookBackend
from mailquery.search import (
    DEFAULT_ROW_FIELDS,
    GROUP_MAX_GROUPS,
    GROUP_MAX_LIMIT,
)
from tests.fakes import outlook as fk
from tests.fakes.plugin import (
    ACCOUNT_LABEL,
    ACCOUNT_UUID,
    DEFAULT_ROWS,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    PLUGIN_API,
    PluginContext,
    internal_entry_points,
)
from tests.fixtures.make_fixtures import (
    ACCOUNT_ICLOUD,
    DEFAULT_CONFIG,
    MAILBOX_GMAIL_ALL_MAIL,
    MAILBOX_ICLOUD_INBOX,
    MAILBOX_URLS,
    GMAIL_LABEL,
    ICLOUD_LABEL,
    LOCAL_LABEL,
    UID_BODY_SENDER_HEADERS,
    build_store,
    prefixed_uid,
    write_config,
)
from tests.fixtures.plugin_harness import apple_mail_spy_entry, outlook_entry

_ROOT = Path(__file__).resolve().parents[1]
#: Injected local zone of the date-key cases (UTC-4).
_UTC_MINUS_4 = timezone(timedelta(hours=-4))
#: Fixed clock of the plugin rows: their dates are relative values of this.
BASE = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)

TWO_ACCOUNT_CONFIG = f'[scope."apple_mail:{ICLOUD_LABEL}"]\n\n[scope."apple_mail:{GMAIL_LABEL}"]\n'
PLUGIN_CONFIG = f'[scope."{DRIVER}:{ACCOUNT_LABEL}"]\n'


def _no_results(folders: int, accounts: int, *, allow_include_mailbox: bool = False) -> str:
    prefix = f"no messages matched in {folders} folder(s) of {accounts} account(s)"
    if allow_include_mailbox:
        return f"{prefix}; ask the user before searching other folders"
    return f"{prefix} configured in config.toml"


def _warning_codes(warnings) -> list[str]:
    return [str(warning).split(":", 1)[0] for warning in warnings]


def _plugin_registry(plugin: object) -> object:
    return BackendRegistry(
        entry_points=[
            *internal_entry_points(),
            FakeEntryPoint(DRIVER, plugin=plugin),
        ],
    )


def _outlook_spy_entry(backend: object) -> FakeEntryPoint:
    """Entry point that returns the prepared Outlook backend instance."""
    def factory(context: object) -> object:
        return backend

    factory.driver, factory.plugin_api = "outlook", PLUGIN_API
    factory.capabilities = dict(backend.capabilities)
    factory.native_order = backend.capabilities["native_order"]
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("outlook", plugin=factory, version="3.0.0")


def _plugin_cli(home: Path, argv, plugin: object):
    """Run one command with the plugin double injected through the registry."""
    registry = _plugin_registry(plugin)
    stdout, stderr = io.StringIO(), io.StringIO()
    with (
        mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
        contextlib.redirect_stdout(stdout),
        contextlib.redirect_stderr(stderr),
    ):
        code = cli_mod.main(list(argv), home=home)
    raw = stdout.getvalue()
    return code, (json.loads(raw) if raw.strip() else None), stderr.getvalue()


def _row(
    native_id: str,
    *,
    sender: tuple[str, str | None] = ("Plugin", "plugin@example.com"),
    subject: str | None = None,
    received: datetime | None = None,
    **overrides,
) -> dict:
    """One row of the plugin double, relative to the fixed ``BASE`` clock."""
    row = dict(DEFAULT_ROWS[0])
    date = float(received.timestamp()) if received is not None else row["date_received"]
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": subject if subject is not None else f"Plugin {native_id}",
            "sender_name": sender[0],
            "sender_address": sender[1],
            "date_received": date,
            "date_sent": date,
            "has_attachments": False,
        }
    )
    row.update(overrides)
    return row


def _ago(minutes: float) -> datetime:
    return BASE - timedelta(minutes=minutes)


# --------------------------------------------------------------------------- #
# Shared cases
# --------------------------------------------------------------------------- #


class _HomeCase(unittest.TestCase):
    """Temporary home and ``cli.main`` in process (no built-in store)."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.addCleanup(cli_mod.close_logging_handlers)

    def run_cli(self, *argv: str):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, (json.loads(raw) if raw.strip() else None), stderr.getvalue()

    def run_ok(self, *argv: str) -> dict:
        code, payload, stderr = self.run_cli(*argv)
        self.assertEqual(code, 0, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return payload

    def outlook_backend(self, fake: fk.FakeOutlook):
        context = PluginContext(home=self.home, tmp_dir=self.home / "tmp")
        backend = OutlookBackend(
            context, outlook_app=fake, registry=fake.registry,
            security_center=fake.security_center, pywin32=True,
            tmp_root=self.home / "tmp",
        )
        self.addCleanup(backend.close)
        return backend, BackendRegistry(entry_points=[_outlook_spy_entry(backend)])


class _AppleCase(_HomeCase):
    """One synthetic Apple Mail store per test, driven through ``cli.main``."""

    body_samples = False
    extended = False

    def setUp(self) -> None:
        self.addCleanup(cli_mod.close_logging_handlers)
        self.fx = build_store(body_samples=self.body_samples, extended=self.extended)
        self.addCleanup(self.fx.cleanup)
        self.root = self.fx.root
        self.home = self.fx.home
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
        # The full-store cases search every fixture message (including the
        # 2-year-old one), so the 1y default of [commands.search].max_age is disabled.
        write_config(self.home, '[commands.search]\nmax_age = "none"\n\n' + DEFAULT_CONFIG)

    def configure(self, content: str) -> None:
        write_config(self.home, content)

    def run_cli(self, *argv: str):
        stdout, stderr = io.StringIO(), io.StringIO()
        registry = BackendRegistry(entry_points=[apple_mail_spy_entry(self.backend)])
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, (json.loads(raw) if raw.strip() else None), stderr.getvalue()

    def run_error(self, *argv: str, exit_code: int, code: str) -> dict:
        actual, payload, stderr = self.run_cli(*argv)
        self.assertEqual(actual, exit_code, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["code"], code)
        return payload


class _PluginCase(_HomeCase):
    """Temporary home that declares the plugin account, plus a direct engine helper."""

    accounts = None
    mailboxes = None

    def setUp(self) -> None:
        super().setUp()
        write_config(self.home, '[commands.search]\nmax_age = "none"\n\n' + PLUGIN_CONFIG)

    def plugin(self, rows=(), **kwargs) -> FakePluginBackend:
        return FakePluginBackend(
            rows=list(rows),
            accounts=self.accounts,
            mailboxes=self.mailboxes,
            **kwargs,
        )

    def config(self, plugin=None, **search_overrides):
        """Loaded config; a plugin instance provides the registry its scope needs."""
        registry = _plugin_registry(plugin) if plugin is not None else None
        config = load_config(self.home, registry=registry)
        if search_overrides:
            return dataclasses.replace(
                config,
                search=dataclasses.replace(config.search, **search_overrides),
            )
        return config

    def run_core(
        self, plugin, *, group_by=None, count=False, config=None, **filters
    ) -> dict:
        """``search.run_search`` over the plugin double (no CLI)."""
        return search.run_search(
            config if config is not None else self.config(plugin),
            search.Filters(**filters),
            registry=_plugin_registry(plugin),
            group_by=group_by,
            count=count,
        )

    def run_plugin(self, plugin, *argv: str) -> dict:
        code, payload, stderr = _plugin_cli(
            self.home, ["search", "--since", "2020-01-01", *argv], plugin
        )
        self.assertEqual(code, 0, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return payload

    def run_plugin_error(self, *argv: str) -> tuple[int, dict]:
        code, payload, stderr = _plugin_cli(
            self.home, list(argv), self.plugin()
        )
        assert payload is not None
        self.assertIs(payload.get("ok"), False, f"{stderr}")
        return code, payload


# --------------------------------------------------------------------------- #
# UT-GRP-01 — ``--group-by from``
# --------------------------------------------------------------------------- #


class GroupByFromTests(_PluginCase):
    """UT-GRP-01: one group per sender, newest messages first."""

    def _rows(self):
        rows = [
            _row(
                f"banco-{minutes}",
                sender=("Banco", "BANCO@Example.COM"),
                received=_ago(minutes),
            )
            for minutes in range(7)
        ]
        rows += [
            _row("otro-1", sender=("Otro", "otro@example.com"), received=_ago(10)),
            _row("otro-2", sender=("Otro", "otro@example.com"), received=_ago(11)),
        ]
        return rows

    def test_ut_grp_01_01_group_per_sender_with_five_newest(self) -> None:
        """UT-GRP-01.01: sender groups (lowercase) with count and the 5 newest rows, without ``from``."""
        payload = self.run_plugin(
            self.plugin(self._rows()), "--group-by", "from", "--limit", "5"
        )
        self.assertEqual(payload["count"], 9)
        self.assertIs(payload["truncated"], False)
        self.assertIsNone(payload["hint"])
        self.assertEqual(len(payload["groups"]), 2)
        banco = payload["groups"][0]
        self.assertEqual(list(banco), ["from", "count", "messages"])
        self.assertEqual(banco["from"], "banco@example.com")
        self.assertEqual(banco["count"], 7)
        self.assertEqual(len(banco["messages"]), 5)
        self.assertEqual(
            [message["uid"] for message in banco["messages"]],
            [f"{DRIVER}:banco-{minutes}" for minutes in range(5)],
        )
        for message in banco["messages"]:
            self.assertEqual(
                list(message),
                ["uid", "subject", "date_received", "is_read", "has_attachments"],
            )
        other = payload["groups"][1]
        self.assertEqual(other["from"], "otro@example.com")
        self.assertEqual(other["count"], 2)

    def test_ut_grp_01_02_groups_are_ordered_by_their_newest_message(self) -> None:
        """UT-GRP-01.02: the group with the newest message comes first."""
        payload = self.run_plugin(
            self.plugin(
                [
                    _row("late", sender=("A", "a@example.com"), received=_ago(1)),
                    _row("middle", sender=("B", "b@example.com"), received=_ago(5)),
                    _row("early", sender=("C", "c@example.com"), received=_ago(20)),
                ]
            ),
            "--group-by",
            "from",
        )
        self.assertEqual(
            [group["from"] for group in payload["groups"]],
            ["a@example.com", "b@example.com", "c@example.com"],
        )

    def test_ut_grp_01_03_limit_zero_gives_no_messages(self) -> None:
        """UT-GRP-01.03: ``--limit 0`` delivers ``messages: []`` in every group."""
        payload = self.run_plugin(
            self.plugin(self._rows()), "--group-by", "from", "--limit", "0"
        )
        self.assertEqual([group["count"] for group in payload["groups"]], [7, 2])
        for group in payload["groups"]:
            self.assertEqual(group["messages"], [])

    def test_ut_grp_01_04_fields_snippet_is_added_to_group_rows(self) -> None:
        """UT-GRP-01.04: ``--fields snippet`` adds ``snippet`` to the group rows."""
        payload = self.run_plugin(
            self.plugin(self._rows()),
            "--group-by",
            "from",
            "--fields",
            "snippet",
        )
        row = payload["groups"][0]["messages"][0]
        expected = [name for name in DEFAULT_ROW_FIELDS if name != "from"]
        self.assertEqual(list(row), [*expected, "snippet"])
        self.assertEqual(row["snippet"], "Plugin body")

    def test_ut_grp_01_06_default_limit_does_not_apply(self) -> None:
        """UT-GRP-01.06: ``[commands.search].default_limit`` does not change the 5 per group."""
        plugin = self.plugin(
            [
                _row(
                    f"row-{minutes}",
                    sender=("S", "s@example.com"),
                    received=_ago(minutes),
                )
                for minutes in range(7)
            ]
        )
        payload = self.run_core(
            plugin, group_by=("from",), config=self.config(plugin, default_limit=20)
        )
        self.assertEqual(payload["groups"][0]["count"], 7)
        self.assertEqual(len(payload["groups"][0]["messages"]), 5)


class GroupByFromAppleTests(_AppleCase):
    """UT-GRP-01: grouping after deduplication over the synthetic store."""

    def test_ut_grp_01_05_dedupe_happens_before_grouping(self) -> None:
        """UT-GRP-01.05: the Gmail/INBOX duplicate of the synthetic store counts once."""
        self.configure(
            '[commands.search]\nmax_age = "none"\n\n'
            f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["Facturas", "Archivo"]\n\n'
            f'[scope."apple_mail:{GMAIL_LABEL}"]\nmailbox_list = ["All Mail"]\n\n'
            f'[scope."apple_mail:{LOCAL_LABEL}"]\n'
        )
        payload = self.run_ok("search", "--since", "2000-01-01", "--group-by", "from", "--fields", "all")
        self.assertEqual(payload["count"], 12)
        self.assertEqual(
            sum(group["count"] for group in payload["groups"]), payload["count"]
        )
        shared = next(
            group
            for group in payload["groups"]
            if group["from"] == "shared@fixture.example"
        )
        self.assertEqual(shared["count"], 1)
        self.assertEqual(shared["messages"][0]["uid"], prefixed_uid(83143))


# --------------------------------------------------------------------------- #
# UT-GRP-02 — two keys and dates
# --------------------------------------------------------------------------- #


class GroupKeysTests(_PluginCase):
    """UT-GRP-02: two keys, local dates, null keys and the group order."""

    def test_ut_grp_02_01_comma_and_repeated_keys_match(self) -> None:
        """UT-GRP-02.01: ``domain,month`` and ``--group-by domain --group-by month`` match."""
        rows = [
            _row(
                "a",
                sender=("A", "a@a.example"),
                received=datetime(2026, 11, 5, 12, tzinfo=timezone.utc),
            ),
            _row(
                "b",
                sender=("B", "b@a.example"),
                received=datetime(2026, 11, 20, 12, tzinfo=timezone.utc),
            ),
            _row(
                "c",
                sender=("C", "c@b.example"),
                received=datetime(2026, 12, 2, 12, tzinfo=timezone.utc),
            ),
        ]
        with mock.patch.object(output, "LOCAL_ZONE", _UTC_MINUS_4):
            comma = self.run_plugin(
                self.plugin(rows), "--group-by", "domain,month", "--fields", "all"
            )
            repeated = self.run_plugin(
                self.plugin(rows),
                "--group-by",
                "domain",
                "--group-by",
                "month",
                "--fields",
                "all",
            )
        self.assertEqual(comma["groups"], repeated["groups"])
        self.assertEqual(
            list(comma["groups"][0]), ["domain", "month", "count", "messages"]
        )
        self.assertEqual(
            [
                (group["domain"], group["month"], group["count"])
                for group in comma["groups"]
            ],
            [("b.example", "2026-12", 1), ("a.example", "2026-11", 2)],
        )

    def test_ut_grp_02_02_dates_use_the_local_zone(self) -> None:
        """UT-GRP-02.02: a message at 02:00 UTC falls on the previous local day."""
        rows = [
            _row("night", received=datetime(2026, 11, 13, 2, 0, tzinfo=timezone.utc)),
            _row("month", received=datetime(2026, 12, 1, 2, 0, tzinfo=timezone.utc)),
        ]
        with mock.patch.object(output, "LOCAL_ZONE", _UTC_MINUS_4):
            day = self.run_plugin(self.plugin(rows), "--group-by", "day")
            month = self.run_plugin(self.plugin(rows), "--group-by", "month")
        self.assertEqual(
            {group["day"] for group in day["groups"]},
            {"2026-11-12", "2026-11-30"},
        )
        self.assertEqual({group["month"] for group in month["groups"]}, {"2026-11"})

    def test_ut_grp_02_03_iso_week_across_the_year_change(self) -> None:
        """UT-GRP-02.03: 2026-12-31 and 2027-01-01 are 2026-W53; 2027-01-04 is 2027-W01."""
        rows = [
            _row(
                "new-year-eve",
                received=datetime(2026, 12, 31, 12, tzinfo=timezone.utc),
            ),
            _row("new-year", received=datetime(2027, 1, 1, 12, tzinfo=timezone.utc)),
            _row("monday", received=datetime(2027, 1, 4, 12, tzinfo=timezone.utc)),
        ]
        with mock.patch.object(output, "LOCAL_ZONE", _UTC_MINUS_4):
            payload = self.run_plugin(self.plugin(rows), "--group-by", "week")
        self.assertEqual(
            [(group["week"], group["count"]) for group in payload["groups"]],
            [("2027-W01", 1), ("2026-W53", 2)],
        )

    def test_ut_grp_02_04_null_keys_form_the_last_group(self) -> None:
        """UT-GRP-02.04: undated messages and senders without an address form the ``null`` group."""
        rows = [
            _row("dated", sender=("A", "a@example.com"), received=_ago(0)),
            _row(
                "undated",
                sender=("B", "b@example.com"),
                date_received=None,
                date_sent=None,
            ),
            _row("zero", date_received=0, date_sent=0),
            _row("huge", date_received=1e20, date_sent=1e20),
        ]
        # Undated rows carry no date for a --since window, so the grouping runs
        # through the core directly (the CLI date bound is covered elsewhere).
        with mock.patch.object(output, "LOCAL_ZONE", _UTC_MINUS_4):
            day = self.run_core(self.plugin(rows), group_by=("day",))
        self.assertEqual(day["groups"][-1]["day"], None)
        self.assertEqual(day["groups"][-1]["count"], 3)
        self.assertEqual(day["groups"][0]["day"], "2026-11-10")
        senders = self.run_core(
            self.plugin(
                [
                    _row("one", sender=("A", "a@example.com"), received=_ago(0)),
                    _row("two", sender=("B", None), received=_ago(1)),
                ]
            ),
            group_by=("from",),
        )
        self.assertEqual(senders["groups"][-1]["from"], None)

    def test_ut_grp_02_06_ties_sort_by_keys_and_undated_groups_go_last(self) -> None:
        """UT-GRP-02.06: equal newest messages order by keys; a group without dates goes after."""
        payload = self.run_core(
            self.plugin(
                [
                    _row("b", sender=("B", "b@example.com"), received=_ago(0)),
                    _row("a", sender=("A", "a@example.com"), received=_ago(0)),
                    _row(
                        "c",
                        sender=("C", "c@example.com"),
                        date_received=None,
                        date_sent=None,
                    ),
                ]
            ),
            group_by=("from",),
        )
        self.assertEqual(
            [group["from"] for group in payload["groups"]],
            ["a@example.com", "b@example.com", "c@example.com"],
        )

    def test_ut_grp_02_07_address_without_at_has_no_domain(self) -> None:
        """UT-GRP-02.07: an address without ``@`` keeps ``from`` and gives a ``null`` domain."""
        from_payload = self.run_plugin(
            self.plugin([_row("one", sender=("X", "SinArroba"))]), "--group-by", "from"
        )
        self.assertEqual(from_payload["groups"][0]["from"], "sinarroba")
        domain_payload = self.run_plugin(
            self.plugin([_row("one", sender=("X", "SinArroba"))]),
            "--group-by",
            "domain",
        )
        self.assertEqual(domain_payload["groups"][0]["domain"], None)

    def test_ut_grp_02_08_null_month_group_goes_after_the_dated_ones(self) -> None:
        """UT-GRP-02.08: groups with a ``null`` key sort after the others, keys ascending."""
        rows = [
            _row(
                "one",
                sender=("A", "one@example.com"),
                received=datetime(2026, 11, 5, 12, tzinfo=timezone.utc),
            ),
            _row(
                "two",
                sender=("B", "two@example.com"),
                received=datetime(2026, 11, 20, 12, tzinfo=timezone.utc),
            ),
            _row(
                "three",
                sender=("C", "three@aaa.com"),
                received=datetime(2026, 11, 10, 12, tzinfo=timezone.utc),
            ),
            _row(
                "four",
                sender=("D", "four@example.com"),
                date_received=None,
                date_sent=None,
            ),
            _row(
                "five",
                sender=("E", "five@aaa.com"),
                date_received=None,
                date_sent=None,
            ),
        ]
        with mock.patch.object(output, "LOCAL_ZONE", _UTC_MINUS_4):
            payload = self.run_core(self.plugin(rows), group_by=("domain", "month"))
        self.assertEqual(
            [(group["domain"], group["month"]) for group in payload["groups"]],
            [
                ("example.com", "2026-11"),
                ("aaa.com", "2026-11"),
                ("aaa.com", None),
                ("example.com", None),
            ],
        )


class GroupMailboxKeysTests(_AppleCase):
    """UT-GRP-02: ``mailbox`` and ``account`` group keys over the synthetic store."""

    def test_ut_grp_02_05_mailbox_and_account_keys(self) -> None:
        """UT-GRP-02.05: ``mailbox`` gives the label and path string; ``account`` gives the label."""
        mailbox = self.run_ok("search", "--since", "2000-01-01", "--group-by", "mailbox")
        in_cloud = next(
            group
            for group in mailbox["groups"]
            if group["mailbox"] == f"{ICLOUD_LABEL}/INBOX"
        )
        self.assertEqual(in_cloud["count"], 8)
        for group in mailbox["groups"]:
            for message in group["messages"]:
                self.assertNotIn("mailbox", message)
        account = self.run_ok("search", "--since", "2000-01-01", "--group-by", "account")
        self.assertEqual(
            {group["account"] for group in account["groups"]},
            {ICLOUD_LABEL, GMAIL_LABEL},
        )


class GroupAccountUuidTests(_PluginCase):
    """UT-GRP-02: the account label falls back to its uuid."""

    def test_ut_grp_02_05_account_without_label_uses_the_uuid(self) -> None:
        """UT-GRP-02.05: a plugin account without a label groups by its uuid."""
        self.accounts = [
            {"uuid": ACCOUNT_UUID, "label": None, "email": None, "local": False}
        ]
        write_config(
            self.home, f'[commands.search]\nmax_age = "none"\n\n[scope."{DRIVER}:{ACCOUNT_UUID}"]\n'
        )
        payload = self.run_plugin(
            self.plugin([_row("one"), _row("two")]), "--group-by", "account"
        )
        self.assertEqual(payload["groups"][0]["account"], ACCOUNT_UUID)


# --------------------------------------------------------------------------- #
# UT-GRP-03 — errors of ``--group-by`` and ``--limit``
# --------------------------------------------------------------------------- #


class GroupByErrorTests(_HomeCase):
    """UT-GRP-03: ``--group-by`` and ``--limit`` errors before the home exists."""

    def run_error(self, *argv: str) -> dict:
        code, payload, stderr = self.run_cli(*argv)
        self.assertEqual(code, 2, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["code"], "E_USAGE")
        return payload

    def test_ut_grp_03_01_key_errors_are_literal(self) -> None:
        """UT-GRP-03.01: three keys, a repeated key and an unknown key are ``E_USAGE``."""
        cases = {
            "from,domain,month": "--group-by accepts at most two keys",
            "from,from": "duplicate key 'from' in --group-by",
            "sender": "unknown key 'sender' in --group-by",
        }
        for value, message in cases.items():
            with self.subTest(value=value):
                payload = self.run_error("search", "--since", "1y", "--group-by", value)
                self.assertIn(message, payload["errors"][0])
                self.assertEqual(
                    payload["hint"],
                    "valid keys: from, domain, mailbox, account, day, week, month, thread; "
                    "at most two",
                )

    def test_ut_grp_03_02_limit_out_of_range_with_group_by(self) -> None:
        """UT-GRP-03.02: ``--limit 51`` and ``--limit -1`` with ``--group-by`` are ``E_USAGE``."""
        for value in (51, -1):
            with self.subTest(value=value):
                payload = self.run_error(
                    "search", "--since", "1y", "--group-by", "from", "--limit", str(value)
                )
                self.assertIn(
                    f"invalid --limit {value} with --group-by: expected 0 to 50",
                    payload["errors"][0],
                )
                self.assertEqual(
                    payload["hint"],
                    "use --limit between 0 and 50 messages per group",
                )

    def test_ut_grp_03_03_error_happens_before_the_home_and_the_store(self) -> None:
        """UT-GRP-03.03: the errors happen before creating the home and opening the store."""
        unused_home = self.root / "unused-home"
        with (
            mock.patch.object(
                cli_mod, "ensure_app_home", side_effect=AssertionError("home")
            ),
            mock.patch(
                "mailquery_plugins.apple_mail.backend.open_store",
                side_effect=AssertionError("store"),
            ),
        ):
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                code = cli_mod.main(
                    ["search", "--since", "1y", "--group-by", "sender"], home=unused_home
                )
        self.assertEqual(code, 2, stderr.getvalue())
        self.assertFalse(unused_home.exists())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["code"], "E_USAGE")


class GroupByValidLimitTests(_AppleCase):
    """UT-GRP-03: valid ``--limit`` values and the key list format."""

    def test_ut_grp_03_04_limit_fifty_is_valid(self) -> None:
        """UT-GRP-03.04: ``--limit 50`` with ``--group-by`` is valid."""
        payload = self.run_ok("search", "--since", "1y", "--group-by", "from", "--limit", "50")
        self.assertTrue(payload["groups"])
        for group in payload["groups"]:
            self.assertLessEqual(len(group["messages"]), GROUP_MAX_LIMIT)

    def test_ut_grp_03_05_key_list_format(self) -> None:
        """UT-GRP-03.05: empty keys are unknown, names are case-sensitive and spaces are ignored."""
        for value, key in (("", ""), ("from,", ""), ("FROM", "FROM")):
            with self.subTest(value=value):
                payload = self.run_error(
                    "search", "--since", "1y", "--group-by", value, exit_code=2, code="E_USAGE"
                )
                self.assertIn(
                    f"unknown key '{key}' in --group-by",
                    payload["errors"][0],
                )
        spaced = self.run_ok("search", "--since", "1y", "--group-by", "from, month")
        plain = self.run_ok("search", "--since", "1y", "--group-by", "from,month")
        self.assertEqual(spaced["groups"], plain["groups"])


# --------------------------------------------------------------------------- #
# UT-GRP-04 — more than 50 groups
# --------------------------------------------------------------------------- #


class GroupTruncationTests(_PluginCase):
    """UT-GRP-04: at most 50 groups, with the truncated warning and hint."""

    def _senders(self, count: int) -> list[dict]:
        return [
            _row(
                f"row-{index:02d}",
                sender=("Sender", f"sender{index:02d}@example.com"),
                received=_ago(index),
            )
            for index in range(count)
        ]

    def test_ut_grp_04_01_more_than_a_hundred_groups_truncate(self) -> None:
        """UT-GRP-04.01: 103 senders give 100 groups, the truncated warning and the total count."""
        payload = self.run_plugin(
            self.plugin(self._senders(103)), "--group-by", "from"
        )
        self.assertEqual(len(payload["groups"]), GROUP_MAX_GROUPS)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["hint"], "3 more group(s); refine the filters")
        self.assertEqual(
            payload["warnings"],
            ["W_RESULTS_TRUNCATED: 3 more group(s); refine the filters"],
        )
        self.assertEqual(payload["count"], 103)

    def test_ut_grp_04_02_exactly_a_hundred_groups_are_not_truncated(self) -> None:
        """UT-GRP-04.02: 100 senders give 100 groups without the warning."""
        payload = self.run_plugin(
            self.plugin(self._senders(100)), "--group-by", "from"
        )
        self.assertEqual(len(payload["groups"]), 100)
        self.assertIs(payload["truncated"], False)
        self.assertEqual(payload["warnings"], [])

    def test_ut_grp_04_03_a_hundred_one_groups_report_one_more(self) -> None:
        """UT-GRP-04.03: 101 senders report ``1 more group(s)``."""
        payload = self.run_plugin(
            self.plugin(self._senders(101)), "--group-by", "from"
        )
        self.assertEqual(len(payload["groups"]), 100)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["hint"], "1 more group(s); refine the filters")


# --------------------------------------------------------------------------- #
# UT-GRP-05 — ``--count``
# --------------------------------------------------------------------------- #


class CountTests(_AppleCase):
    """UT-GRP-05: the count-only response and its errors."""

    def test_ut_grp_05_01_response_shape_and_order(self) -> None:
        """UT-GRP-05.01: ``--count`` returns exactly its eight keys, in order, with ``hint: null``."""
        payload = self.run_ok("search", "--since", "2000-01-01", "--count")
        self.assertEqual(
            list(payload),
            [
                "ok",
                "command",
                "generated_at",
                "content_notice",
                "count",
                "hint",
                "warnings",
                "scan",
            ],
        )
        self.assertEqual(payload["count"], 12)
        self.assertIsNone(payload["hint"])

    def test_ut_grp_05_03_zero_results_keep_the_scope_hint(self) -> None:
        """UT-GRP-05.03: zero results give ``count: 0``, the scope hint and exit 0."""
        payload = self.run_ok("search", "--since", "1y", "--subject", "zzz-nothing", "--count")
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["hint"], _no_results(4, 3))

    def test_ut_grp_05_04_count_combination_errors_are_literal(self) -> None:
        """UT-GRP-05.04: ``--count`` rejects ``--fields``, ``--group-by``, ``--limit`` or ``--max-bytes``."""
        for extra in (
            ("--fields", "snippet"),
            ("--group-by", "from"),
            ("--limit", "5"),
            ("--max-bytes", "4096"),
        ):
            with self.subTest(extra=extra):
                payload = self.run_error(
                    "search", "--since", "1y", "--count", *extra, exit_code=2, code="E_USAGE"
                )
                self.assertIn(
                    "--count cannot be combined with --fields, --group-by, --limit or "
                    "--max-bytes",
                    payload["errors"][0],
                )
                self.assertEqual(
                    payload["hint"],
                    "use --count alone, or drop it to list the messages",
                )

    def test_ut_grp_05_05_count_with_text_requires_since(self) -> None:
        """UT-GRP-05.05: ``--count --text`` without ``--since`` is ``E_USAGE`` (the option is mandatory)."""
        self.configure(TWO_ACCOUNT_CONFIG)
        payload = self.run_error(
            "search",
            "--count",
            "--text",
            "invoice",
            exit_code=2,
            code="E_USAGE",
        )
        self.assertIn("--since", payload["errors"][0])


class CountPluginTests(_PluginCase):
    """UT-GRP-05: counting many messages and the scan budget."""

    def test_ut_grp_05_02_count_has_no_limit_and_dedupes(self) -> None:
        """UT-GRP-05.02: 250 messages after deduplication, above the 200 limit."""
        rows = [
            _row(f"row-{index:03d}", received=_ago(index)) for index in range(249)
        ]
        rows += [
            _row("dup-a", received=_ago(300), dedupe_key=900),
            _row("dup-b", received=_ago(301), dedupe_key=900),
        ]
        payload = self.run_plugin(self.plugin(rows), "--count")
        self.assertEqual(payload["count"], 250)
        self.assertGreater(payload["count"], 200)

    def test_ut_grp_05_05_count_over_max_scan_is_scan_too_large(self) -> None:
        """UT-GRP-05.05: ``--count --text`` above ``[commands.search].max_scan`` is ``E_SCAN_TOO_LARGE``."""
        write_config(self.home, "[commands.search]\nmax_scan = 100\n\n" + PLUGIN_CONFIG)
        rows = [_row(f"row-{index:03d}", received=_ago(index)) for index in range(250)]
        code, payload, stderr = _plugin_cli(
            self.home,
            ["search", "--count", "--text", "x", "--since", "1y"],
            self.plugin(rows),
        )
        self.assertEqual(code, 4, f"{payload} {stderr}")
        assert payload is not None
        self.assertEqual(payload["code"], "E_SCAN_TOO_LARGE")


# --------------------------------------------------------------------------- #
# UT-GRP-06 — ``new`` without grouping or counting
# --------------------------------------------------------------------------- #


class NewRejectionTests(_HomeCase):
    """UT-GRP-06: ``new`` rejects both options and leaves ``state.json`` alone."""

    def test_ut_grp_06_01_new_rejects_group_by_and_count(self) -> None:
        """UT-GRP-06.01: ``new --group-by`` and ``new --count`` are ``E_USAGE`` without touching the state."""
        for argv in (("new", "--group-by", "from"), ("new", "--count")):
            with self.subTest(argv=argv):
                code, payload, stderr = self.run_cli(*argv)
                self.assertEqual(code, 2, f"{payload} {stderr}")
                assert payload is not None
                self.assertIs(payload.get("ok"), False)
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertFalse((self.home / "state.json").exists())

        state = self.home / "state.json"
        state.write_text('{"schema": 2}', encoding="utf-8")
        code, payload, _stderr = self.run_cli("new", "--count")
        self.assertEqual(code, 2)
        assert payload is not None
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertEqual(state.read_text(encoding="utf-8"), '{"schema": 2}')


# --------------------------------------------------------------------------- #
# UT-GRP-07 — reads
# --------------------------------------------------------------------------- #


class GroupReadTests(_AppleCase):
    """UT-GRP-07: grouping reads no bodies and only the emitted headers."""

    def test_ut_grp_07_01_group_by_reads_no_bodies(self) -> None:
        """UT-GRP-07.01: without ``--text`` no body is extracted; only emitted rows read headers."""
        with mock.patch.object(
            self.backend, "load_body", wraps=self.backend.load_body
        ) as spy:
            payload = self.run_ok("search", "--since", "2000-01-01", "--group-by", "from", "--limit", "1")
        self.assertEqual(spy.call_count, 0)
        self.assertEqual(payload["count"], 12)
        self.assertEqual(len(payload["groups"]), 12)
        plain = self.run_ok("search", "--since", "2000-01-01")
        self.assertGreater(payload["scan"]["messages_read"], 0)
        self.assertEqual(
            payload["scan"]["messages_read"], plain["scan"]["messages_read"]
        )

        with mock.patch.object(
            self.backend, "load_body", wraps=self.backend.load_body
        ) as spy:
            empty = self.run_ok("search", "--since", "1y", "--group-by", "account", "--limit", "0")
        self.assertEqual(spy.call_count, 0)
        self.assertTrue(empty["groups"])
        self.assertEqual(empty["scan"]["messages_read"], 0)

    def test_ut_grp_07_03_text_filters_before_grouping(self) -> None:
        """UT-GRP-07.03: ``--text`` reads the body and the groups keep only matching messages."""
        with mock.patch.object(
            self.backend, "load_body", wraps=self.backend.load_body
        ) as spy:
            payload = self.run_ok(
                "search",
                "--text",
                "invoice",
                "--since",
                "1y",
                "--group-by",
                "from",
            )
        self.assertGreater(spy.call_count, 0)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(len(payload["groups"]), 1)
        group = payload["groups"][0]
        self.assertEqual(group["from"], "billing@fixture.example")
        self.assertEqual(len(group["messages"]), 1)
        self.assertNotIn("snippet", group["messages"][0])


class CountReadTests(_AppleCase):
    """UT-GRP-07: ``--count`` reads neither bodies nor headers."""

    def test_ut_grp_07_02_count_reads_no_bodies_or_headers(self) -> None:
        """UT-GRP-07.02: ``--count`` reads nothing; the Outlook double opens no item."""
        with mock.patch.object(
            self.backend, "load_body", side_effect=AssertionError("body")
        ):
            payload = self.run_ok("search", "--since", "2000-01-01", "--count")
        self.assertEqual(payload["count"], 12)
        self.assertEqual(payload["scan"]["messages_read"], 0)

        fake = fk.FakeOutlook.item_matrix(
            datetime(2026, 11, 4, 12, 0, tzinfo=timezone.utc)
        )
        backend, registry = self.outlook_backend(fake)
        write_config(self.home, '[scope."outlook:ana@example.com"]\n')
        payload = search.run_search(
            load_config(self.home, registry=registry), search.Filters(), registry=registry, count=True
        )
        self.assertGreater(payload["count"], 0)
        self.assertEqual(payload["scan"]["messages_read"], 0)
        self.assertEqual(backend.items_opened, 0)
        for member in ("Body", "HTMLBody", "BodyFormat"):
            self.assertEqual(
                fake.call_log.count(kind="Item", member=member), 0, member
            )


# --------------------------------------------------------------------------- #
# UT-GRP-08 — the no-results hint
# --------------------------------------------------------------------------- #


class NoResultsHintTests(_AppleCase):
    """UT-GRP-08: the scope hint of a ``search`` without results."""

    def test_ut_grp_08_01_apple_mail_counts_folders_and_accounts(self) -> None:
        """UT-GRP-08.01: two accounts with only INBOX give ``2 folder(s) of 2 account(s)``."""
        self.configure(TWO_ACCOUNT_CONFIG)
        payload = self.run_ok("search", "--since", "1y", "--subject", "zzz-nothing")
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["hint"], _no_results(2, 2))

    def test_ut_grp_08_01_outlook_counts_folders_and_accounts(self) -> None:
        """UT-GRP-08.01: the Outlook double gives the same hint for two accounts."""
        fake = fk.FakeOutlook()
        fake.add_exchange_account("exchange", "ana@example.com")
        fake.add_imap_account("imap", "bea@example.com")
        backend, registry = self.outlook_backend(fake)
        write_config(
            self.home, '[scope."outlook:ana@example.com"]\n[scope."outlook:bea@example.com"]\n'
        )
        payload = search.run_search(
            load_config(self.home, registry=registry), search.Filters(), registry=registry
        )
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["hint"], _no_results(2, 2))

    def test_ut_grp_08_02_counts_inbox_mailbox_list_and_include(self) -> None:
        """UT-GRP-08.02: INBOX, ``mailbox_list`` and ``--include-mailbox`` count; also grouped and counted."""
        cfg = f'[commands.search]\nallow_include_mailbox = true\n\n[scope."apple_mail:{ICLOUD_LABEL}"]\n'
        self.configure(f'{cfg}mailbox_list = ["Facturas"]\n')
        expected = _no_results(3, 1, allow_include_mailbox=True)
        for extra in ((), ("--group-by", "from"), ("--count",)):
            with self.subTest(extra=extra):
                payload = self.run_ok(
                    "search", "--since", "1y",
                    "--subject",
                    "zzz-nothing",
                    "--include-mailbox",
                    "Archivo",
                    *extra,
                )
                self.assertEqual(payload["count"], 0)
                self.assertEqual(payload["hint"], expected)

        # A declared account without any folder is still a read account, with 0 folders.
        backend, registry = self.outlook_backend(fk.FakeOutlook.store_matrix())
        write_config(self.home, '[scope."outlook:PST (Notas)"]\n')
        payload = search.run_search(
            load_config(self.home, registry=registry), search.Filters(subject=("zzz",)), registry=registry
        )
        self.assertEqual(payload["hint"], _no_results(0, 1))

    def test_ut_grp_08_03_excluded_store_is_not_counted(self) -> None:
        """UT-GRP-08.03: a declared excluded store is not counted in accounts or folders."""
        fake = fk.FakeOutlook.default()
        registry = BackendRegistry(entry_points=[outlook_entry(self.home, fake)])
        write_config(
            self.home,
            '[scope."outlook:Exchange (ana.perez@example.com)"]\n'
            '[scope."outlook:Exchange shared (Soporte)"]\n',
        )
        payload = search.run_search(
            load_config(self.home, registry=registry), search.Filters(subject=("zzz",)), registry=registry
        )
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["hint"], _no_results(1, 1))
        self.assertIn("W_STORE_EXCLUDED", " ".join(payload["warnings"]))

    def test_ut_grp_08_04_no_accounts_read_has_no_hint(self) -> None:
        """UT-GRP-08.04: with no account read the hint is ``null`` and ``W_NO_ACCOUNTS`` appears."""
        self.configure("")
        payload = self.run_ok("search", "--since", "1y", "--subject", "zzz-nothing")
        self.assertEqual(payload["count"], 0)
        self.assertIsNone(payload["hint"])
        self.assertIn("W_NO_ACCOUNTS", " ".join(payload["warnings"]))

        fake = fk.FakeOutlook.default()
        backend, registry = self.outlook_backend(fake)
        write_config(self.home, '[scope."outlook:Exchange shared (Soporte)"]\n')
        payload = search.run_search(
            load_config(self.home, registry=registry), search.Filters(), registry=registry
        )
        self.assertIsNone(payload["hint"])
        self.assertIn("W_NO_ACCOUNTS", " ".join(payload["warnings"]))

    def test_ut_grp_08_05_results_keep_the_hint_null_and_new_is_unchanged(self) -> None:
        """UT-GRP-08.05: with results ``hint`` stays ``null``; ``new`` without mail is ``null`` too."""
        payload = self.run_ok("search", "--since", "1mo")
        self.assertTrue(payload["messages"])
        self.assertIsNone(payload["hint"])
        self.run_ok("new")
        empty = self.run_ok("new")
        self.assertEqual(empty["count"], 0)
        self.assertIsNone(empty["hint"])

    def test_ut_grp_08_07_each_folder_counts_once_per_account(self) -> None:
        """UT-GRP-08.07: INBOX and a folder repeated in ``mailbox_list``/``--include-mailbox`` count once."""
        self.configure(
            f'[commands.search]\nallow_include_mailbox = true\n\n'
            f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["INBOX", "Facturas"]\n'
        )
        payload = self.run_ok(
            "search", "--since", "1y", "--subject", "zzz-nothing", "--include-mailbox", "Facturas"
        )
        self.assertEqual(payload["hint"], _no_results(2, 1, allow_include_mailbox=True))


class NoResultsHintPluginTests(_PluginCase):
    """UT-GRP-08: the hint over the plugin double."""

    def _two_accounts(self) -> None:
        self.accounts = [
            {"uuid": "graph-a", "label": "Graph A", "email": None, "local": False},
            {"uuid": "graph-b", "label": "Graph B", "email": None, "local": False},
        ]
        self.mailboxes = [
            {
                "id": "a-inbox", "account_uuid": "graph-a",
                "name": "INBOX", "path": "INBOX",
                "url": "graph://graph-a/INBOX", "is_inbox": True,
                "is_aggregate": False, "total": 0, "unread": 0,
            },
            {
                "id": "b-inbox",
                "account_uuid": "graph-b",
                "name": "INBOX",
                "path": "INBOX",
                "url": "graph://graph-b/INBOX",
                "is_inbox": True,
                "is_aggregate": False,
                "total": 0,
                "unread": 0,
            },
        ]
        write_config(
            self.home,
            '[commands.search]\nmax_age = "none"\n\n[scope."graph:Graph A"]\n[scope."graph:Graph B"]\n',
        )

    def test_ut_grp_08_01_plugin_counts_folders_and_accounts(self) -> None:
        """UT-GRP-08.01: a plugin with two accounts gives the same hint."""
        self._two_accounts()
        payload = self.run_plugin(self.plugin(), "--subject", "zzz-nothing")
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["hint"], _no_results(2, 2))

    def test_ut_grp_08_06_hint_has_no_names_and_adds_no_driver_calls(self) -> None:
        """UT-GRP-08.06: the hint has no names and computing it adds no plugin call."""
        plain_plugin = self.plugin()
        plain = self.run_plugin(plain_plugin, "--subject", "zzz-nothing")
        counted_plugin = self.plugin()
        counted = self.run_plugin(counted_plugin, "--subject", "zzz-nothing", "--count")
        self.assertEqual(plain["hint"], counted["hint"])
        self.assertEqual(plain_plugin.calls, counted_plugin.calls)
        for name in ("INBOX", ACCOUNT_LABEL, "graph", "example.com"):
            self.assertNotIn(name, plain["hint"])


class NoResultsHintOutlookTests(_AppleCase):
    """UT-GRP-08: the hint over the Outlook double."""

    def test_ut_grp_08_06_hint_adds_no_com_call(self) -> None:
        """UT-GRP-08.06: a plain search and a counted one make the same COM calls."""
        fake = fk.FakeOutlook.default()
        write_config(self.home, '[scope."outlook:ana.perez@example.com"]\n')
        plain_backend, plain_registry = self.outlook_backend(fake)
        config = load_config(self.home, registry=plain_registry)
        fake.call_log.clear()
        plain = search.run_search(
            config, search.Filters(subject=("zzz",)), registry=plain_registry
        )
        plain_calls = [
            (entry.kind, entry.member, entry.action) for entry in fake.call_log
        ]
        counted_backend, counted_registry = self.outlook_backend(fake)
        fake.call_log.clear()
        counted = search.run_search(
            config, search.Filters(subject=("zzz",)), registry=counted_registry, count=True
        )
        counted_calls = [
            (entry.kind, entry.member, entry.action) for entry in fake.call_log
        ]
        self.assertEqual(plain["hint"], counted["hint"])
        self.assertEqual(plain_calls, counted_calls)


# --------------------------------------------------------------------------- #
# UT-GRP-09 — warnings with ``--count`` and ``--group-by``
# --------------------------------------------------------------------------- #


class GroupWarningTests(_AppleCase):
    """UT-GRP-09: only scope warnings with ``--count``; delivered-field warnings in groups."""

    body_samples = True

    def test_ut_grp_09_01_count_keeps_only_scope_warnings(self) -> None:
        """UT-GRP-09.01: ``--count`` emits no content or sender warning."""
        payload = self.run_ok("search", "--since", "1y", "--subject", "Sender headers", "--count")
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["warnings"], [])

    def test_ut_grp_09_02_group_by_keeps_sender_warnings_and_delivered_body_warnings(
        self,
    ) -> None:
        """UT-GRP-09.02: sender warnings always; the body URLs only with ``--fields snippet``."""
        grouped = self.run_ok(
            "search", "--since", "1y", "--subject", "Sender headers", "--group-by", "from"
        )
        codes = _warning_codes(grouped["warnings"])
        self.assertIn("W_SENDER_AUTH_FAILED", codes)
        self.assertIn("W_REPLY_TO_MISMATCH", codes)
        self.assertNotIn("W_EXTERNAL_LINKS", codes)

        full = self.run_ok(
            "search", "--since", "1y",
            "--subject",
            "Sender headers",
            "--group-by",
            "from",
            "--fields",
            "snippet",
        )
        codes = _warning_codes(full["warnings"])
        self.assertIn("W_SENDER_AUTH_FAILED", codes)
        self.assertIn("W_EXTERNAL_LINKS", codes)
        self.assertEqual(
            full["groups"][0]["messages"][0]["uid"],
            prefixed_uid(UID_BODY_SENDER_HEADERS),
        )


class GroupWarningPluginTests(_PluginCase):
    """UT-GRP-09: the plugin double adds no content warning with ``--count``."""

    def test_ut_grp_09_01_count_keeps_only_scope_warnings(self) -> None:
        """UT-GRP-09.01: a plugin message with URLs and failed authentication counts without warnings."""
        plugin = self.plugin(
            [
                _row(
                    "one",
                    subject="Pago https://evil.example/pay",
                    headers={
                        "Authentication-Results": "mx; spf=softfail dkim=none dmarc=fail",
                        "Reply-To": "otro@other.example",
                    },
                )
            ]
        )
        payload = self.run_plugin(plugin, "--count")
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["warnings"], [])


# --------------------------------------------------------------------------- #
# UT-GRP-10 — ``content_notice`` with any option
# --------------------------------------------------------------------------- #


class ContentNoticeTests(_AppleCase):
    """UT-GRP-10: the fixed notice follows ``generated_at`` with both options."""

    def test_ut_grp_10_01_content_notice_after_generated_at(self) -> None:
        """UT-GRP-10.01: ``search --count`` and ``search --group-by`` carry ``content_notice``."""
        for argv in (("search", "--since", "2000-01-01", "--count"), ("search", "--since", "1y", "--group-by", "from")):
            with self.subTest(argv=argv):
                payload = self.run_ok(*argv)
                self.assertEqual(
                    list(payload)[:4],
                    ["ok", "command", "generated_at", "content_notice"],
                )
                self.assertEqual(payload["content_notice"], output.CONTENT_NOTICE)


# --------------------------------------------------------------------------- #
# UT-GRP-11 -- group by conversation (``--group-by thread``)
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


def _add_messages(envelope_index: Path, specs: list[tuple[int, int, int, int]]) -> None:
    """Insert ``(uid, mailbox, received, conversation_id)`` rows without an ``.emlx`` file."""
    connection = sqlite3.connect(envelope_index)
    try:
        subject_id = int(
            connection.execute("SELECT ROWID FROM subjects LIMIT 1").fetchone()[0]
        )
        sender_id = int(
            connection.execute("SELECT ROWID FROM addresses LIMIT 1").fetchone()[0]
        )
        for uid, mailbox, received, conversation in specs:
            connection.execute(
                """
                INSERT INTO messages (
                    ROWID, message_id, global_message_id, sender, subject, date_sent,
                    date_received, mailbox, flags, read, flagged, deleted, size,
                    conversation_id
                ) VALUES (?, 0, 0, ?, ?, ?, ?, ?, 0, 0, 0, 0, 512, ?)
                """,
                (uid, sender_id, subject_id, received, received, mailbox, conversation),
            )
        connection.commit()
    finally:
        connection.close()


def _add_sent_mailbox(envelope_index: Path, mailbox_id: int) -> None:
    """Add a ``Sent`` folder of the iCloud account to the fixture store."""
    connection = sqlite3.connect(envelope_index)
    try:
        connection.execute(
            "INSERT INTO mailboxes (ROWID, url) VALUES (?, ?)",
            (mailbox_id, f"imap://{ACCOUNT_ICLOUD}/Sent"),
        )
        connection.commit()
    finally:
        connection.close()


class GroupByThreadTests(_AppleCase):
    """UT-GRP-11: ``--group-by thread`` over the Apple Mail fixture."""

    CONVERSATION = 918_273_645
    OTHER = 42

    def setUp(self) -> None:
        super().setUp()
        _set_conversation_ids(
            self.fx.envelope_index,
            {2714: self.CONVERSATION, 79658: self.CONVERSATION, 830: self.OTHER},
        )

    def thread_group(self, payload: dict, value) -> dict:
        matches = [group for group in payload["groups"] if group["thread"] == value]
        self.assertEqual(len(matches), 1, matches)
        return matches[0]

    def test_ut_grp_11_01_groups_by_conversation_with_order_and_limit(self) -> None:
        """UT-GRP-11.01: scalar value, newest-first order, ``--limit`` and the 0..50 range."""
        payload = self.run_ok("search", "--since", "1y", "--group-by", "thread")
        group = self.thread_group(payload, f"apple_mail:{self.CONVERSATION}")
        self.assertEqual(group["count"], 2)
        self.assertEqual(len(group["messages"]), 2)
        received = [message["date_received"] for message in group["messages"]]
        self.assertEqual(received, sorted(received, reverse=True))
        newest = [max(message["date_received"] for message in g["messages"])
                  for g in payload["groups"] if g["thread"] is not None]
        self.assertEqual(newest, sorted(newest, reverse=True))
        limited = self.run_ok(
            "search", "--since", "1y", "--group-by", "thread", "--limit", "1"
        )
        for limited_group in limited["groups"]:
            self.assertLessEqual(len(limited_group["messages"]), 1)
        empty = self.run_ok(
            "search", "--since", "1y", "--group-by", "thread", "--limit", "0"
        )
        for empty_group in empty["groups"]:
            self.assertEqual(empty_group["messages"], [])

    def test_ut_grp_11_02_two_keys_keep_their_order(self) -> None:
        """UT-GRP-11.02: ``account,thread`` and ``mailbox,thread`` keep the key order."""
        by_account = self.run_ok(
            "search", "--since", "1y", "--group-by", "account,thread"
        )
        self.assertEqual(list(by_account["groups"][0])[:2], ["account", "thread"])
        account_group = self.thread_group(by_account, f"apple_mail:{self.CONVERSATION}")
        self.assertEqual(account_group["count"], 2)
        by_mailbox = self.run_ok(
            "search", "--since", "1y", "--group-by", "mailbox,thread"
        )
        self.assertEqual(list(by_mailbox["groups"][0])[:2], ["mailbox", "thread"])
        paths = [
            group["mailbox"]
            for group in by_mailbox["groups"]
            if group["thread"] == f"apple_mail:{self.CONVERSATION}"
        ]
        self.assertEqual(
            sorted(paths),
            [f"{ICLOUD_LABEL}/Facturas", f"{ICLOUD_LABEL}/INBOX"],
        )

    def test_ut_grp_11_03_messages_without_conversation_form_one_null_group(self) -> None:
        """UT-GRP-11.03: every null conversation is one final ``thread: null`` group."""
        payload = self.run_ok("search", "--since", "1y", "--group-by", "thread")
        null_groups = [group for group in payload["groups"] if group["thread"] is None]
        self.assertEqual(len(null_groups), 1)
        self.assertIs(payload["groups"][-1]["thread"], None)
        self.assertEqual(null_groups[0]["count"], payload["count"] - 3)

    def test_ut_grp_11_04_conversation_id_is_omitted_from_group_rows(self) -> None:
        """UT-GRP-11.04: the grouping field is not repeated, even when ``--fields`` asks for it."""
        for extra in (
            ("--fields", "conversation_id"),
            ("--fields", "all"),
        ):
            with self.subTest(extra=extra):
                payload = self.run_ok(
                    "search", "--since", "1y", "--group-by", "thread", *extra
                )
                for group in payload["groups"]:
                    for message in group["messages"]:
                        self.assertNotIn("conversation_id", message)
                if extra[1] == "all":
                    self.assertIn("message_id", payload["groups"][0]["messages"][0])

    def test_ut_grp_11_05_duplicates_count_once(self) -> None:
        """UT-GRP-11.05: a message duplicated in two folders counts once in its thread."""
        self.configure('[commands.search]\nmax_age = "none"\nallow_include_mailbox = true\n\n' + DEFAULT_CONFIG)
        _set_conversation_ids(self.fx.envelope_index, {83142: 777, 83143: 777})
        all_mail = MAILBOX_URLS[MAILBOX_GMAIL_ALL_MAIL]
        payload = self.run_ok(
            "search", "--since", "1y", "--include-mailbox", all_mail, "--group-by", "thread",
        )
        group = self.thread_group(payload, "apple_mail:777")
        self.assertEqual(group["count"], 1)
        self.assertEqual(len(group["messages"]), 1)

    def test_ut_grp_11_06_more_than_a_hundred_conversations_truncate(self) -> None:
        """UT-GRP-11.06: over 100 conversations give 100 groups, the warning and the hint."""
        now = int(self.fx.now.timestamp())
        _add_messages(
            self.fx.envelope_index,
            [
                (990_000 + index, MAILBOX_ICLOUD_INBOX, now - index * 60, 5000 + index)
                for index in range(101)
            ],
        )
        payload = self.run_ok(
            "search", "--since", "1y", "--group-by", "thread", "--limit", "1"
        )
        self.assertTrue(payload["truncated"])
        self.assertEqual(len(payload["groups"]), GROUP_MAX_GROUPS)
        self.assertIn("W_RESULTS_TRUNCATED", _warning_codes(payload["warnings"]))
        self.assertIn("more group(s); refine the filters", payload["hint"])

    def test_ut_grp_11_07_inbox_and_another_folder_share_the_thread(self) -> None:
        """UT-GRP-11.07: a received and a sent message of one conversation share the group."""
        _add_sent_mailbox(self.fx.envelope_index, 9)
        now = int(self.fx.now.timestamp())
        _add_messages(
            self.fx.envelope_index,
            [
                (990_101, MAILBOX_ICLOUD_INBOX, now - 7200, 991_001),
                (990_102, 9, now - 3600, 991_001),
            ],
        )
        self.configure(f'[commands.search]\nallow_include_mailbox = true\n\n[scope."apple_mail:{ICLOUD_LABEL}"]\n')
        payload = self.run_ok(
            "search", "--since", "1y", "--include-mailbox", "Sent",
            "--group-by", "thread", "--limit", "2",
        )
        group = self.thread_group(payload, "apple_mail:991001")
        self.assertEqual(group["count"], 2)
        self.assertEqual(sorted(str(message["uid"]) for message in group["messages"]),
                         sorted([prefixed_uid(990_101), prefixed_uid(990_102)]))



# --------------------------------------------------------------------------- #
# DOC-11 — documentation of ``--group-by`` and ``--count``
# --------------------------------------------------------------------------- #


class DocumentationTests(_HomeCase):
    """DOC-11: help, READMEs and skill describe grouping and counting."""

    #: Keys of ``--group-by`` exactly as the help lists them.
    GROUP_KEYS_LITERAL = "from, domain, mailbox, account, day, week, month, thread"

    def test_doc_11_01_search_help_describes_both_options(self) -> None:
        """DOC-11.01: ``search --help`` names every key in the option line and in the ``Notes``."""
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(["search", "--help"])
        raw = stdout.getvalue()
        text = " ".join(raw.split())
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("--group-by", text)
        self.assertIn("--count", text)
        self.assertIn("at most 100 groups", text)
        lines = raw.splitlines()
        start = next(
            index
            for index, line in enumerate(lines)
            if line.strip().startswith("--group-by KEYS")
        )
        option = [lines[start]]
        for line in lines[start + 1:]:
            if not line.startswith(" " * 10):
                break
            option.append(line)
        self.assertIn(self.GROUP_KEYS_LITERAL, " ".join(" ".join(option).split()))
        notes = raw.split("Notes:", 1)[1]
        self.assertIn(self.GROUP_KEYS_LITERAL, " ".join(notes.split()))

    def test_doc_11_02_readmes_document_both_options(self) -> None:
        """DOC-11.02: both READMEs document ``--group-by``, ``--count`` and the no-results hint."""
        english = (_ROOT / "README.md").read_text(encoding="utf-8")
        spanish = (_ROOT / "README.es.md").read_text(encoding="utf-8")
        for text in (english, spanish):
            self.assertIn("--group-by", text)
            self.assertIn("--count", text)
            self.assertIn("domain,month", text)
            self.assertIn("no messages matched in", text)
            self.assertIn("--include-mailbox", text)

    def test_doc_11_03_skill_explains_both_options(self) -> None:
        """DOC-11.03: the skill explains both options and that ``new`` does not accept them."""
        skill = (_ROOT / "skills" / "mailquery" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("--group-by", skill)
        self.assertIn("--count", skill)
        self.assertIn("does not accept", skill)
        self.assertIn("new", skill)


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()


# --------------------------------------------------------------------------- #
# UT-GRP-12 -- grouping by mailbox as a string (RF-70, RF-92, AC-107)
# --------------------------------------------------------------------------- #


class GroupMailboxStringTests(_AppleCase):
    """UT-GRP-12: ``groups[].mailbox`` is ``"<label>/<path>"`` and the rows omit it."""

    def test_ut_grp_12_01_groups_hold_the_string(self) -> None:
        """UT-GRP-12.01: every group carries the string, not the old object."""
        payload = self.run_ok("search", "--since", "2000-01-01", "--group-by", "mailbox")
        values = [group["mailbox"] for group in payload["groups"]]
        self.assertTrue(values)
        for value in values:
            self.assertIsInstance(value, str)
        self.assertIn(f"{ICLOUD_LABEL}/INBOX", values)
        self.assertIn(f"{ICLOUD_LABEL}/Facturas", values)

    def test_ut_grp_12_02_rows_omit_mailbox_and_mailboxes_is_unchanged(self) -> None:
        """UT-GRP-12.02: the rows never repeat the key and ``mailboxes`` keeps its shape."""
        for extra in (("--fields", "mailbox"), ("--fields", "all")):
            with self.subTest(extra=extra):
                payload = self.run_ok("search", "--since", "1y", "--group-by", "mailbox", *extra)
                for group in payload["groups"]:
                    self.assertIsInstance(group["mailbox"], str, extra)
                    for message in group["messages"]:
                        self.assertNotIn("mailbox", message, extra)
        boxes = self.run_ok("mailboxes")
        self.assertTrue(boxes["accounts"])
        for account in boxes["accounts"]:
            self.assertEqual(
                list(account), ["uuid", "label", "email", "declared", "mailboxes"]
            )
            for folder in account["mailboxes"]:
                self.assertEqual(list(folder), ["path", "included"])


class GroupMailboxTieTests(_PluginCase):
    """UT-GRP-12: equal newest dates order the groups by the mailbox string."""

    mailboxes = [
        {
            "id": "tie-inbox", "account_uuid": ACCOUNT_UUID,
            "name": "INBOX", "path": "INBOX",
            "url": "graph://tie/INBOX", "is_inbox": True,
            "is_aggregate": False, "total": 1, "unread": 1,
        },
        {
            "id": "tie-archivo", "account_uuid": ACCOUNT_UUID,
            "name": "Archivo", "path": "Archivo",
            "url": "graph://tie/Archivo", "is_inbox": False,
            "is_aggregate": False, "total": 1, "unread": 1,
        },
    ]

    def test_ut_grp_12_01_ties_ascend_by_the_string(self) -> None:
        """UT-GRP-12.01: two groups with the same newest date come in ascending order."""
        rows = [
            _row("one", received=_ago(10), mailbox_id="tie-inbox"),
            _row("two", received=_ago(10), mailbox_id="tie-archivo"),
        ]
        write_config(
            self.home,
            f'[scope."{DRIVER}:{ACCOUNT_LABEL}"]\nmailbox_list = ["Archivo"]\n',
        )
        payload = self.run_plugin(
            self.plugin(rows), "--group-by", "mailbox", "--since", "1y"
        )
        self.assertEqual(
            [group["mailbox"] for group in payload["groups"]],
            [f"{ACCOUNT_LABEL}/Archivo", f"{ACCOUNT_LABEL}/INBOX"],
        )


class GroupMailboxUnsanitizedTests(_PluginCase):
    """UT-GRP-12: the identifiers keep invisible characters and URLs verbatim."""

    LABEL = "Graph\u200b (http://example.test/user)"
    PATH = "INBOX\u200b/Archivo\u200b"
    NAME = "Archivo\u200b"
    URL = "graph://example.test/INBOX\u200b"

    def test_ut_grp_12_03_identifiers_are_not_sanitized(self) -> None:
        """UT-GRP-12.03: no A2/A4 over the group key nor over the mailboxes folder."""
        accounts = [
            {"uuid": ACCOUNT_UUID, "label": self.LABEL, "email": None, "local": False}
        ]
        mailboxes = [
            {
                "id": "raw-folder", "account_uuid": ACCOUNT_UUID,
                "name": self.NAME, "path": self.PATH,
                "url": self.URL, "is_inbox": True,
                "is_aggregate": False, "total": 1, "unread": 1,
            }
        ]
        rows = [_row("one", received=_ago(10), mailbox_id="raw-folder")]
        plugin = FakePluginBackend(rows=rows, accounts=accounts, mailboxes=mailboxes)
        write_config(self.home, f'[scope."{DRIVER}:{self.LABEL}"]\n')
        grouped = self.run_plugin(
            plugin, "--group-by", "mailbox", "--since", "1y"
        )
        self.assertEqual(grouped["groups"][0]["mailbox"], f"{self.LABEL}/{self.PATH}")
        self.assertEqual(
            [w for w in grouped["warnings"] if w.startswith("W_")],
            [],
        )
        code, boxes, stderr = _plugin_cli(
            self.home, ["mailboxes", "--fields", "name,url"], plugin
        )
        self.assertEqual(code, 0, stderr)
        assert boxes is not None
        folder = boxes["accounts"][0]["mailboxes"][0]
        self.assertEqual(folder["name"], self.NAME)
        self.assertEqual(folder["path"], self.PATH)
        self.assertEqual(folder["url"], self.URL)


# --------------------------------------------------------------------------- #
# UT-GRP-13 — top of bytes with ``--group-by``
# --------------------------------------------------------------------------- #


_GROUP_BYTES_WARNING = (
    "W_RESULTS_TRUNCATED: {n} more group(s) omitted by --max-bytes"
)
_GROUP_BYTES_HINT = (
    "{n} more group(s) omitted by --max-bytes; lower --limit, reduce --fields, "
    "raise --max-bytes or refine the filters"
)


class GroupMaxBytesTests(_PluginCase):
    """UT-GRP-13: ``--group-by from --max-bytes`` cuts whole groups."""

    def _senders(self, count: int, *, subject_size: int = 400, per_sender: int = 2):
        rows = []
        for sender in range(count):
            for index in range(per_sender):
                rows.append(
                    _row(
                        f"s{sender:02d}-{index}",
                        sender=("Banco", f"bank{sender:02d}@example.com"),
                        subject=f"Group {sender} {index} " + "g" * subject_size,
                        received=_ago(sender * 10 + index),
                    )
                )
        return rows

    def _grouped(self, plugin, *argv: str):
        code, payload, stderr = _plugin_cli(
            self.home, ["search", "--since", "2020-01-01", *argv], plugin
        )
        self.assertEqual(code, 0, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return payload

    def test_ut_grp_13_01_groups_are_cut_whole_with_the_group_hint(self) -> None:
        """UT-GRP-13.01: whole groups inside the cap, total count and no ``--until``."""
        plugin = self.plugin(self._senders(6))
        stdout = io.StringIO()
        registry = _plugin_registry(plugin)
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
        ):
            code = cli_mod.main(
                ["search", "--since", "1y", "--group-by", "from", "--max-bytes", "4096"], home=self.home
            )
        raw = stdout.getvalue()
        self.assertEqual(code, 0, raw)
        payload = json.loads(raw)
        self.assertLessEqual(len(raw.encode("utf-8")), 4096)
        self.assertEqual(payload["count"], 12)
        self.assertIs(payload["truncated"], True)
        delivered = len(payload["groups"])
        self.assertGreaterEqual(delivered, 1)
        self.assertLess(delivered, 6)
        self.assertIn(
            _GROUP_BYTES_WARNING.format(n=6 - delivered), payload["warnings"]
        )
        self.assertEqual(payload["hint"], _GROUP_BYTES_HINT.format(n=6 - delivered))
        self.assertNotIn("--until", payload["hint"])
        self.assertTrue(plugin.printed_calls)
        self.assertTrue(plugin.printed_calls[0])
        delivered_uids = [
            str(message["uid"])
            for group in payload["groups"]
            for message in group["messages"]
        ]
        self.assertEqual(
            plugin.printed_calls[0],
            [uid.split(":", 1)[1] for uid in delivered_uids],
        )

    def test_ut_grp_13_02_more_than_a_hundred_groups_count_every_omission(self) -> None:
        """UT-GRP-13.02: ``<n>`` also counts the groups above the cap of 100."""
        plugin = self.plugin(self._senders(103, subject_size=300, per_sender=1))
        payload = self._grouped(
            plugin, "--group-by", "from", "--max-bytes", "4096"
        )
        delivered = len(payload["groups"])
        self.assertLess(delivered, 100)
        self.assertIn(
            _GROUP_BYTES_WARNING.format(n=103 - delivered), payload["warnings"]
        )
        self.assertEqual(payload["count"], 103)

    def test_ut_grp_13_03_no_group_omitted_keeps_the_group_limits(self) -> None:
        """UT-GRP-13.03: no group dropped by bytes keeps ``truncated``/warnings/hint."""
        plugin = self.plugin(self._senders(3, subject_size=10, per_sender=1))
        payload = self._grouped(
            plugin, "--group-by", "from", "--max-bytes", "10000000"
        )
        self.assertIs(payload["truncated"], False)
        self.assertEqual(payload["warnings"], [])
        self.assertIsNone(payload["hint"])
        capped_plugin = self.plugin(self._senders(101, subject_size=10, per_sender=1))
        payload = self._grouped(
            capped_plugin, "--group-by", "from", "--max-bytes", "10000000"
        )
        self.assertEqual(len(payload["groups"]), 100)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["hint"], "1 more group(s); refine the filters")

    def test_ut_grp_13_04_first_group_larger_than_the_cap_is_delivered(self) -> None:
        """UT-GRP-13.04: the first group is delivered complete even above the cap."""
        rows = [
            _row(
                "huge-0",
                sender=("Banco", "huge@example.com"),
                subject="Huge " + "h" * 5000,
                received=_ago(1),
            ),
            _row(
                "small-0",
                sender=("Banco", "small@example.com"),
                subject="Small",
                received=_ago(5),
            ),
        ]
        plugin = self.plugin(rows)
        payload = self._grouped(
            plugin, "--group-by", "from", "--max-bytes", "4096"
        )
        self.assertEqual(len(payload["groups"]), 1)
        self.assertEqual(payload["groups"][0]["from"], "huge@example.com")
        self.assertIs(payload["truncated"], True)
        self.assertIn(
            _GROUP_BYTES_WARNING.format(n=1), payload["warnings"]
        )
