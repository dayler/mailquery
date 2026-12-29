"""End-to-end grouping of repeated warnings through the CLI and MCP server.

Covers UT-OUT-06.01..06.10: the grouped ``warnings[]`` of ``search`` (with
``--limit`` and ``--max-bytes``), ``new``, ``show``, ``attachment`` and
``mailboxes``, plus ``--compact`` parity. Covers UT-MCP-23.01..23.02: the
``warnings[]`` served by ``mailquery mcp serve`` matches the standard CLI.
The data comes from the plugin double and the synthetic attachment backend,
so no real store is read.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import time
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import mcp_server, search
from mailquery.backends.registry import BackendRegistry
from mailquery.plugins import PLUGIN_API
from tests.fakes.attachment_backend import FakeAttachmentBackend
from tests.fakes.plugin import (
    ACCOUNT_LABEL,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
)
from tests.fixtures import active_content_samples as samples
from tests.fixtures.make_fixtures import write_config

#: Scope of the plugin double: only its account is declared.
PLUGIN_CONFIG = (
    '[commands.search]\nmax_age = "none"\n\n'
    f'[scope."{DRIVER}:{ACCOUNT_LABEL}"]\n'
)

#: Excluded stores of the double, with and without a path, in output order.
EXCLUDED_STORES = [
    {"label": "Exchange shared (Soporte)", "path": None, "reason": "shared_mailbox"},
    {
        "label": "PST (Archivo 2019)",
        "path": r"C:\Backup\archivo.pst",
        "reason": "local_file",
    },
]

#: Config declaring the two excluded stores as their own scopes.
EXCLUDED_CONFIG = (
    '[commands.search]\nmax_age = "none"\n\n'
    f'[scope."{DRIVER}:Exchange shared (Soporte)"]\n\n'
    f'[scope."{DRIVER}:PST (Archivo 2019)"]\n'
)

#: Account rows of the double: both are excluded stores.
EXCLUDED_ACCOUNTS = [
    {
        "uuid": "excluded-shared",
        "label": "Exchange shared (Soporte)",
        "email": None,
        "local": False,
        "excluded_reason": "shared_mailbox",
    },
    {
        "uuid": "excluded-pst",
        "label": "PST (Archivo 2019)",
        "email": None,
        "local": False,
        "excluded_reason": "local_file",
    },
]

NO_ACCOUNTS_WARNING = (
    "W_NO_ACCOUNTS: no accounts are declared in config.toml; nothing is observed"
)

EXCLUDED_WARNING = (
    "W_STORE_EXCLUDED (2): Exchange shared (Soporte) is excluded: shared_mailbox, "
    r"PST (Archivo 2019) at C:\Backup\archivo.pst is excluded: local_file"
)

#: Accepted ``--max-bytes`` value used by the byte-cap cases.
MAX_BYTES = 4096

#: Body shared by the rows that must repeat the sender-auth warning.
BODY = "needle " * 60


def _warning_rows(count: int, *, minutes_ago: float = 10.0, sender: str | None = None):
    """Rows with a body, a text match and a repeated sender-auth failure."""
    rows = []
    for index in range(count):
        extra = {} if sender is None else {"sender_address": sender}
        rows.append(
            _row(
                f"row-{index:02d}",
                minutes_ago=minutes_ago + index * 0.1,
                authentication_results="spf=fail",
                body_text=BODY,
                **extra,
            )
        )
    return rows


def _sender_rows(*, groups: int = 5, per_group: int = 2) -> list[dict]:
    """Rows of several senders, each row with the repeated sender-auth failure."""
    return [
        _row(
            f"s{group}-{index}",
            minutes_ago=10 + group + index * 0.1,
            authentication_results="spf=fail",
            body_text=BODY,
            sender_address=f"sender{group}@example.com",
        )
        for group in range(groups)
        for index in range(per_group)
    ]


def _warning_code(warning: str) -> str:
    """``W_*`` code at the head of a warning, without its count or detail."""
    return warning.split(":", 1)[0].split(" (", 1)[0]


def _grouped(warnings: list[str], code: str) -> tuple[int, list[str]]:
    """Count and item uids of the single grouped entry of ``code``."""
    entries = [warning for warning in warnings if warning.startswith(f"{code} (")]
    if len(entries) != 1:
        raise AssertionError(f"{code} grouped entries: {entries!r}")
    head, separator, items = entries[0].partition("): ")
    if not separator:
        raise AssertionError(entries[0])
    count = int(head[len(code) + 2 :])
    return count, [item.split(" ", 1)[0] for item in items.split(", ")]


class _SearchTime:
    """``search.time`` proxy whose ``perf_counter`` reports a fixed duration."""

    def __init__(self, clock) -> None:
        self.perf_counter = clock

    def __getattr__(self, name):
        return getattr(time, name)


@contextlib.contextmanager
def _scan_duration(milliseconds: int):
    """Make one ``search`` run report a text scan of that duration."""
    start = 1000.0
    finish = start + milliseconds / 1000.0
    calls = {"count": 0}

    def clock() -> float:
        calls["count"] += 1
        return start if calls["count"] == 1 else finish

    with mock.patch.object(search, "time", _SearchTime(clock)):
        yield


class _InProcessRunner:
    """Tool runner that runs the server's CLI arguments over the plugin double."""

    def __init__(self, registry, home: Path) -> None:
        self.registry = registry
        self.home = home

    def run(self, argv):
        args = list(argv)
        if args[:4] == [sys.executable, "-P", "-m", "mailquery"]:
            args = args[4:]
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: self.registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(args, home=self.home)
        return mcp_server.ToolOutcome(stdout.getvalue(), code, 0)


def _minutes_ago(minutes: float) -> float:
    """A received date that many minutes before the current instant."""
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).timestamp()


def _row(native_id: str, *, minutes_ago: float, **extra: object) -> dict:
    """One plugin row with the fields the common model needs."""
    date = _minutes_ago(minutes_ago)
    row = {
        "uid": native_id,
        "native_order_key": native_id,
        "global_message_id": 0,
        "subject": f"Plugin {native_id}",
        "sender_name": "Plugin Sender",
        "sender_address": "sender@example.com",
        "date_sent": date,
        "date_received": date,
        "mailbox_id": "graph-inbox",
        "read": 0,
        "flagged": 0,
        "size": 10,
        "message_id": f"<{native_id}@plugin.example>",
        "has_attachments": False,
    }
    row.update(extra)
    return row


def _plugin_class(*, rows=(), excluded=(), accounts=None):
    """Plugin double with the rows, excluded stores and body headers of the case.

    ``load_body`` adds the sender headers and the hidden-character count the
    core reads from the normalized body row.
    """
    entries = [dict(entry) for entry in excluded]

    class _ConfiguredWarningPlugin(FakePluginBackend):
        def __init__(self, context=None):
            super().__init__(
                context,
                rows=[dict(row) for row in rows],
                accounts=None if accounts is None else [dict(entry) for entry in accounts],
            )
            if self.context is not None:
                for entry in entries:
                    where = (
                        f"{entry['label']} at {entry['path']}"
                        if entry.get("path")
                        else entry["label"]
                    )
                    self.context.emit_warning(
                        "W_STORE_EXCLUDED", f"{where} is excluded: {entry['reason']}"
                    )

        def load_body(self, row):
            loaded = super().load_body(row)
            loaded["authentication_results"] = row.get("authentication_results")
            loaded["reply_to"] = row.get("reply_to")
            loaded["hidden_chars"] = int(row.get("hidden_chars") or 0)
            return loaded

    _ConfiguredWarningPlugin.__module__ = __name__
    return _ConfiguredWarningPlugin


def _registry(plugin_class) -> BackendRegistry:
    """Registry with the built-in entry points plus the plugin double."""
    return BackendRegistry(
        entry_points=[
            *internal_entry_points(),
            FakeEntryPoint(DRIVER, plugin=plugin_class),
        ],
    )


def _zip_bytes(entries: list[tuple[str, bytes]]) -> bytes:
    """Build a ZIP archive in memory."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, payload in entries:
            archive.writestr(name, payload)
    return buffer.getvalue()


class _PluginCase(unittest.TestCase):
    """``cli.main`` over a temporary home whose only declared driver is the double."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory(prefix="mailquery-wi-")
        self.addCleanup(directory.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        self.home = Path(directory.name) / "home"
        write_config(self.home, PLUGIN_CONFIG)

    def run_raw(self, argv, plugin_class):
        registry = _registry(plugin_class)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        return code, stdout.getvalue(), stderr.getvalue()

    def run_cli(self, argv, plugin_class):
        code, raw, stderr = self.run_raw(argv, plugin_class)
        payload = json.loads(raw) if raw.strip() else None
        return code, payload, stderr

    def run_mcp(self, tool, arguments, plugin_class) -> dict:
        runner = _InProcessRunner(_registry(plugin_class), self.home)
        message = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
        stdout = io.StringIO()
        with (
            mock.patch.object(mcp_server, "SubprocessToolRunner", lambda: runner),
            mock.patch.object(sys, "stdin", io.StringIO(json.dumps(message) + "\n")),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            code = cli_mod.main(["mcp", "serve"], home=self.home)
        self.assertEqual(code, 0)
        replies = [json.loads(line) for line in stdout.getvalue().splitlines() if line]
        self.assertEqual(len(replies), 1, replies)
        reply = replies[0]
        self.assertFalse(reply.get("error"), reply)
        self.assertFalse(reply["result"].get("isError"), reply)
        return json.loads(reply["result"]["content"][0]["text"])

    def run_ok(self, argv, plugin_class) -> dict:
        code, payload, stderr = self.run_cli(argv, plugin_class)
        self.assertEqual(code, 0, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True, payload)
        return payload


class SearchGroupingTests(_PluginCase):
    """UT-OUT-06.01 — grouped warnings in ``search`` with ``--limit`` (AC-142)."""

    def test_ut_out_06_01_search_groups_delivered_messages_and_ignores_limit_cuts(self) -> None:
        """UT-OUT-06.01: 3 auth, 2 external and 1 reply-to warning group; cut rows add nothing."""
        rows = [
            _row(
                "row-1",
                minutes_ago=10,
                authentication_results="spf=fail",
                body_text="See https://a.example/one",
            ),
            _row(
                "row-2",
                minutes_ago=11,
                authentication_results="dkim=fail",
                reply_to="help@other.example",
                body_text="https://b.example/one https://b.example/two",
            ),
            _row("row-3", minutes_ago=12, authentication_results="dmarc=fail"),
            _row("row-4", minutes_ago=13, hidden_chars=1),
        ]
        plugin = _plugin_class(rows=rows)

        full = self.run_ok(
            ["search", "--since", "2020-01-01", "--fields", "all", "--limit", "3"],
            plugin,
        )
        self.assertEqual(
            full["warnings"],
            [
                "W_RESULTS_TRUNCATED: 1 more messages match; refine the filters "
                "or raise --limit",
                "W_EXTERNAL_LINKS (2): graph:row-1 (1), graph:row-2 (2)",
                "W_SENDER_AUTH_FAILED (3): graph:row-1 (spf=fail), "
                "graph:row-2 (dkim=fail), graph:row-3 (dmarc=fail)",
                "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender "
                "domain in graph:row-2",
            ],
        )

        limited = self.run_ok(
            ["search", "--since", "2020-01-01", "--fields", "all", "--limit", "2"],
            plugin,
        )
        self.assertEqual(
            limited["warnings"],
            [
                "W_RESULTS_TRUNCATED: 2 more messages match; refine the filters "
                "or raise --limit",
                "W_EXTERNAL_LINKS (2): graph:row-1 (1), graph:row-2 (2)",
                "W_SENDER_AUTH_FAILED (2): graph:row-1 (spf=fail), "
                "graph:row-2 (dkim=fail)",
                "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender "
                "domain in graph:row-2",
            ],
        )
        self.assertEqual(
            [message["uid"] for message in limited["messages"]],
            ["graph:row-1", "graph:row-2"],
        )
        joined = " ".join(limited["warnings"])
        self.assertNotIn("row-3", joined)
        self.assertNotIn("W_HIDDEN_CONTENT", joined)


class NewGroupingTests(_PluginCase):
    """UT-OUT-06.02 — grouped warnings in ``new`` (AC-142)."""

    def test_ut_out_06_02_new_groups_repeated_message_warnings(self) -> None:
        """UT-OUT-06.02: two delivered messages repeat external and auth warnings."""
        rows = [
            _row(
                "row-1",
                minutes_ago=10,
                authentication_results="spf=fail",
                body_text="https://a.example/one",
            ),
            _row(
                "row-2",
                minutes_ago=11,
                authentication_results="dkim=fail",
                body_text="https://b.example/one",
            ),
        ]
        payload = self.run_ok(["new", "--fields", "all"], _plugin_class(rows=rows))

        self.assertEqual(
            payload["warnings"],
            [
                "W_EXTERNAL_LINKS (2): graph:row-2 (1), graph:row-1 (1)",
                "W_SENDER_AUTH_FAILED (2): graph:row-2 (dkim=fail), "
                "graph:row-1 (spf=fail)",
                "W_FIRST_RUN: first run for graph: emitted the messages "
                "received in the last 10min before the newest message",
            ],
        )


class ShowGroupingTests(_PluginCase):
    """UT-OUT-06.03 — grouped warnings in ``show`` with several uids (AC-142)."""

    BODY = "a" * 20_000

    def _rows(self) -> list[dict]:
        return [
            _row(
                "row-1",
                minutes_ago=10,
                body_text=self.BODY,
                warnings=["W_BODY_UNREADABLE: body is unreadable for uid row-1"],
            ),
            _row(
                "row-2",
                minutes_ago=11,
                body_text=self.BODY,
                warnings=["W_BODY_UNREADABLE: body is unreadable in graph:row-2"],
            ),
            _row(
                "row-3",
                minutes_ago=12,
                body_text=self.BODY,
                warnings=["W_EMLX_CORRUPT: the .emlx is corrupt for uid row-3"],
            ),
            _row(
                "row-4",
                minutes_ago=13,
                body_text=self.BODY,
                warnings=["W_BODY_UNREADABLE: body is unreadable for uid row-4"],
            ),
        ]

    def test_ut_out_06_03_show_groups_body_failures_and_skips_cut_messages(self) -> None:
        """UT-OUT-06.03: ``for uid`` and ``in <uid>`` items group; the 60k cut drops row-4."""
        payload = self.run_ok(
            [
                "show",
                "graph:row-1",
                "graph:row-2",
                "graph:row-3",
                "graph:row-4",
            ],
            _plugin_class(rows=self._rows()),
        )

        self.assertEqual(
            payload["warnings"],
            [
                "W_BODY_UNREADABLE (2): graph:row-1 (body is unreadable), "
                "graph:row-2 (body is unreadable)",
                "W_EMLX_CORRUPT: the .emlx is corrupt for uid graph:row-3",
            ],
        )
        self.assertEqual(len(payload["messages"]), 3)
        self.assertEqual(payload["not_delivered"], ["graph:row-4"])
        self.assertNotIn("row-4", " ".join(payload["warnings"]))


class AttachmentGroupingTests(unittest.TestCase):
    """UT-OUT-06.04 — grouped active-content warnings in ``attachment`` (AC-143)."""

    UID = "apple_mail:83143"

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory(prefix="mailquery-wi-att-")
        self.addCleanup(directory.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        self.home = Path(directory.name) / "home"
        self.home.mkdir()
        write_config(
            self.home,
            '[scope."apple_mail:iCloud (attachment@fixture.example)"]\n',
        )

    def run_attachment(self, argv, backend):
        registry = BackendRegistry(
            entry_points=[
                FakeEntryPoint("apple_mail", plugin=self._entry_target(backend))
            ]
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        return code, stdout.getvalue(), stderr.getvalue()

    @staticmethod
    def _entry_target(backend):
        def factory(context=None):
            return backend

        factory.driver = str(getattr(backend, "driver", "apple_mail"))
        factory.plugin_api = PLUGIN_API
        factory.capabilities = dict(getattr(backend, "capabilities", {}))
        factory.check_compatibility = staticmethod(lambda: None)
        return factory

    def json_object(self, stdout: str) -> dict:
        return json.loads(stdout)

    def test_ut_out_06_04_attachment_groups_active_content_warnings(self) -> None:
        """UT-OUT-06.04: two active attachments become one grouped warning entry."""
        pdf = samples.pdf_bytes(b"/JavaScript ")
        archive = _zip_bytes([("factura.pdf.exe", b"")])
        backend = FakeAttachmentBackend(
            attachments=[
                {
                    "index": 1,
                    "name": "factura.pdf",
                    "size_bytes": len(pdf),
                    "native_order_key": "1",
                    "unavailable_reason": None,
                },
                {
                    "index": 2,
                    "name": "docs.zip",
                    "size_bytes": len(archive),
                    "native_order_key": "2",
                    "unavailable_reason": None,
                },
            ],
            stream_chunks={1: [pdf], 2: [archive]},
        )
        code, stdout, stderr = self.run_attachment(
            ["attachment", self.UID, "--all"], backend
        )
        self.assertEqual((code, stderr), (0, ""))

        payload = self.json_object(stdout)
        self.assertEqual(payload["count"], 2)
        self.assertEqual(
            payload["warnings"],
            [
                "W_ATTACHMENT_ACTIVE_CONTENT (2): 01_factura.pdf "
                "(pdf-javascript), 02_docs.zip (archive-executable)"
            ],
        )


class StoreExcludedGroupingTests(_PluginCase):
    """UT-OUT-06.05 — grouped excluded stores in ``mailboxes`` and ``search`` (AC-143)."""

    def test_ut_out_06_05_mailboxes_and_search_group_store_excluded_warnings(self) -> None:
        """UT-OUT-06.05: two excluded stores become one grouped warning entry."""
        write_config(self.home, EXCLUDED_CONFIG)
        plugin = _plugin_class(
            rows=[],
            accounts=EXCLUDED_ACCOUNTS,
            excluded=EXCLUDED_STORES,
        )
        expected = [NO_ACCOUNTS_WARNING, EXCLUDED_WARNING]

        mailboxes = self.run_ok(["mailboxes"], plugin)
        self.assertEqual(mailboxes["warnings"], expected)

        search = self.run_ok(["search", "--since", "2020-01-01"], plugin)
        self.assertEqual(search["warnings"], expected)


class SearchMaxBytesGroupingTests(_PluginCase):
    """UT-OUT-06.06 — ``search --text --max-bytes`` groups only delivered rows."""

    def test_ut_out_06_06_search_max_bytes_keeps_costly_scan_and_delivered_items(self) -> None:
        """UT-OUT-06.06: the cut rows add no item and the grouped size fits the cap."""
        rows = _warning_rows(12)
        argv = [
            "search",
            "--since",
            "2020-01-01",
            "--text",
            "needle",
            "--fields",
            "all",
            "--max-bytes",
            str(MAX_BYTES),
        ]
        with _scan_duration(3000):
            code, raw, stderr = self.run_raw(argv, _plugin_class(rows=rows))
        self.assertEqual(code, 0, stderr)
        payload = json.loads(raw)
        self.assertIs(payload["ok"], True)
        self.assertLessEqual(len(raw.encode("utf-8")), MAX_BYTES)
        self.assertIs(payload["truncated"], True)
        self.assertGreater(payload["count"], 1)

        codes = [_warning_code(warning) for warning in payload["warnings"]]
        self.assertEqual(codes[:2], ["W_RESULTS_TRUNCATED", "W_COSTLY_SCAN"])
        self.assertIn("omitted by --max-bytes", payload["warnings"][0])
        delivered = [message["uid"] for message in payload["messages"]]
        count, item_uids = _grouped(payload["warnings"], "W_SENDER_AUTH_FAILED")
        self.assertEqual(count, len(delivered))
        self.assertEqual(item_uids, delivered)
        joined = " ".join(payload["warnings"])
        for index in range(len(delivered), 12):
            self.assertNotIn(f"graph:row-{index:02d}", joined)


class NewMaxBytesGroupingTests(_PluginCase):
    """UT-OUT-06.07 — ``new --max-bytes`` groups only delivered rows."""

    def test_ut_out_06_07_new_max_bytes_groups_only_delivered(self) -> None:
        """UT-OUT-06.07: the messages omitted by the cap never reach the group."""
        argv = ["new", "--fields", "all", "--max-bytes", str(MAX_BYTES)]
        code, raw, stderr = self.run_raw(argv, _plugin_class(rows=_warning_rows(14)))
        self.assertEqual(code, 0, stderr)
        payload = json.loads(raw)
        self.assertLessEqual(len(raw.encode("utf-8")), MAX_BYTES)
        self.assertIs(payload["truncated"], True)
        self.assertGreater(payload["count"], 1)

        delivered = [message["uid"] for message in payload["messages"]]
        count, item_uids = _grouped(payload["warnings"], "W_SENDER_AUTH_FAILED")
        self.assertEqual(count, len(delivered))
        self.assertEqual(item_uids, delivered)
        self.assertTrue(payload["warnings"][-1].startswith("W_FIRST_RUN"))
        joined = " ".join(payload["warnings"])
        delivered_set = set(delivered)
        for uid in (f"graph:row-{index:02d}" for index in range(14)):
            if uid not in delivered_set:
                self.assertNotIn(uid, joined)


class ShowMaxBytesGroupingTests(_PluginCase):
    """UT-OUT-06.08 — ``show --max-bytes`` groups only delivered messages."""

    def test_ut_out_06_08_show_max_bytes_groups_only_delivered(self) -> None:
        """UT-OUT-06.08: ``not_delivered`` uids add neither items nor warnings."""
        rows = [
            _row(
                f"row-{index}",
                minutes_ago=10 + index,
                body_text="b" * 700,
                warnings=[
                    f"W_BODY_UNREADABLE: body is unreadable in graph:row-{index}"
                ],
            )
            for index in range(6)
        ]
        uids = [f"graph:row-{index}" for index in range(6)]
        argv = ["show", "--max-bytes", str(MAX_BYTES), *uids]
        code, raw, stderr = self.run_raw(argv, _plugin_class(rows=rows))
        self.assertEqual(code, 0, stderr)
        payload = json.loads(raw)
        self.assertLessEqual(len(raw.encode("utf-8")), MAX_BYTES)
        self.assertGreater(len(payload["messages"]), 1)
        self.assertTrue(payload["not_delivered"])

        delivered = [message["uid"] for message in payload["messages"]]
        count, item_uids = _grouped(payload["warnings"], "W_BODY_UNREADABLE")
        self.assertEqual(count, len(delivered))
        self.assertEqual(item_uids, delivered)
        joined = " ".join(payload["warnings"])
        for uid in payload["not_delivered"]:
            self.assertNotIn(uid, joined)


class CompactParityTests(_PluginCase):
    """UT-OUT-06.09 — ``--compact`` parses to the same warnings as the CLI."""

    def test_ut_out_06_09_compact_matches_standard_warnings(self) -> None:
        """UT-OUT-06.09: both forms share ``W_COSTLY_SCAN`` and the grouped codes."""
        plugin = _plugin_class(rows=_warning_rows(3))
        argv = ["search", "--since", "2020-01-01", "--text", "needle", "--fields", "all"]
        with _scan_duration(3000):
            standard = self.run_ok(argv, plugin)
        with _scan_duration(3000):
            code, raw, stderr = self.run_raw(["--compact", *argv], plugin)
        self.assertEqual(code, 0, stderr)
        compact = json.loads(raw)

        self.assertEqual(compact["warnings"], standard["warnings"])
        self.assertEqual(len(raw.strip().splitlines()), 1)
        self.assertIn("W_COSTLY_SCAN", [_warning_code(w) for w in compact["warnings"]])
        count, _item_uids = _grouped(compact["warnings"], "W_SENDER_AUTH_FAILED")
        self.assertEqual(count, 3)


class GroupedMaxBytesSearchTests(_PluginCase):
    """UT-OUT-06.10 — ``--group-by`` with ``--max-bytes`` omits whole groups."""

    def test_ut_out_06_10_group_by_max_bytes_omits_groups_and_items(self) -> None:
        """UT-OUT-06.10: omitted groups add no item and the grouped size fits the cap."""
        argv = [
            "search",
            "--since",
            "2020-01-01",
            "--text",
            "needle",
            "--fields",
            "all",
            "--group-by",
            "from",
            "--max-bytes",
            str(MAX_BYTES),
        ]
        with _scan_duration(3000):
            code, raw, stderr = self.run_raw(argv, _plugin_class(rows=_sender_rows()))
        self.assertEqual(code, 0, stderr)
        payload = json.loads(raw)
        self.assertLessEqual(len(raw.encode("utf-8")), MAX_BYTES)
        self.assertIs(payload["truncated"], True)
        self.assertLess(len(payload["groups"]), 5)

        codes = [_warning_code(warning) for warning in payload["warnings"]]
        self.assertEqual(codes[:2], ["W_RESULTS_TRUNCATED", "W_COSTLY_SCAN"])
        self.assertIn("group(s) omitted by --max-bytes", payload["warnings"][0])
        delivered = [
            message["uid"]
            for group in payload["groups"]
            for message in group["messages"]
        ]
        self.assertGreater(len(delivered), 1)
        count, item_uids = _grouped(payload["warnings"], "W_SENDER_AUTH_FAILED")
        self.assertEqual(count, len(delivered))
        self.assertEqual(item_uids, delivered)
        joined = " ".join(payload["warnings"])
        delivered_set = set(delivered)
        for index in range(5):
            for message_index in range(2):
                uid = f"graph:s{index}-{message_index}"
                if uid not in delivered_set:
                    self.assertNotIn(uid, joined)


class McpSearchParityTests(_PluginCase):
    """UT-MCP-23.01 — the MCP ``search`` warnings match the standard CLI."""

    def test_ut_mcp_23_01_search_warnings_match_cli(self) -> None:
        """UT-MCP-23.01: ``tools/call`` of ``search`` returns the CLI warnings."""
        plugin = _plugin_class(rows=_warning_rows(3))
        argv = ["search", "--since", "2020-01-01", "--text", "needle", "--fields", "all"]
        with _scan_duration(3000):
            standard = self.run_ok(argv, plugin)
        with _scan_duration(3000):
            mcp = self.run_mcp(
                "search",
                {"since": "2020-01-01", "text": ["needle"], "fields": ["all"]},
                plugin,
            )

        self.assertEqual(mcp["warnings"], standard["warnings"])
        self.assertIn("W_COSTLY_SCAN", [_warning_code(w) for w in mcp["warnings"]])
        count, _item_uids = _grouped(mcp["warnings"], "W_SENDER_AUTH_FAILED")
        self.assertEqual(count, 3)


class McpShowParityTests(_PluginCase):
    """UT-MCP-23.02 — the MCP ``show`` warnings match the standard CLI."""

    def test_ut_mcp_23_02_show_warnings_match_cli(self) -> None:
        """UT-MCP-23.02: ``tools/call`` of ``show`` returns the grouped CLI warnings."""
        rows = [
            _row(
                f"row-{index}",
                minutes_ago=10 + index,
                warnings=[
                    f"W_BODY_UNREADABLE: body is unreadable in graph:row-{index}"
                ],
            )
            for index in range(3)
        ]
        plugin = _plugin_class(rows=rows)
        uids = [f"graph:row-{index}" for index in range(3)]
        standard = self.run_ok(["show", *uids], plugin)
        mcp = self.run_mcp("show", {"uid": uids}, plugin)

        self.assertEqual(mcp["warnings"], standard["warnings"])
        count, item_uids = _grouped(mcp["warnings"], "W_BODY_UNREADABLE")
        self.assertEqual(count, 3)
        self.assertEqual(item_uids, uids)


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
