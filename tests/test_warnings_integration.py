"""End-to-end grouping of repeated warnings through the CLI.

Covers UT-OUT-06.01..06.05: the grouped ``warnings[]`` of ``search`` (with
``--limit``), ``new``, ``show``, ``attachment`` and ``mailboxes`` when a code
appears in two or more delivered elements. The data comes from the plugin
double and from the synthetic attachment backend, so no real store is read.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery.backends.registry import BackendRegistry
from tests.fakes.plugin import (
    ACCOUNT_LABEL,
    DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
)
from tests.fixtures import active_content_samples as samples
from tests.fixtures.make_fixtures import write_config
from tests.test_cli import AttachmentTestBase

#: Scope of the plugin double: only its account is declared.
PLUGIN_CONFIG = (
    '[search]\nmax_age = "none"\n\n'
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
    '[search]\nmax_age = "none"\n\n'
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
        "excluded": EXCLUDED_STORES[0],
    },
    {
        "uuid": "excluded-pst",
        "label": "PST (Archivo 2019)",
        "email": None,
        "local": False,
        "excluded": EXCLUDED_STORES[1],
    },
]

NO_ACCOUNTS_WARNING = (
    "W_NO_ACCOUNTS: no accounts are declared in config.toml; nothing is observed"
)

EXCLUDED_WARNING = (
    "W_STORE_EXCLUDED (2): Exchange shared (Soporte) (shared_mailbox), "
    r"PST (Archivo 2019) at C:\Backup\archivo.pst (local_file)"
)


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

        def excluded_stores(self):
            self.calls.append("excluded_stores")
            return [dict(entry) for entry in entries]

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
        platform=sys.platform,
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
        self.addCleanup(cli_mod._close_logging_handlers)
        self.home = Path(directory.name) / "home"
        write_config(self.home, PLUGIN_CONFIG)

    def run_cli(self, argv, plugin_class):
        registry = _registry(plugin_class)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        payload = json.loads(raw) if raw.strip() else None
        return code, payload, stderr.getvalue()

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
                "W_FIRST_RUN: first run: emitted the messages received in the "
                "last 10min before the newest message",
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


class AttachmentGroupingTests(AttachmentTestBase):
    """UT-OUT-06.04 — grouped active-content warnings in ``attachment`` (AC-143)."""

    UID = "apple_mail:83143"

    def test_ut_out_06_04_attachment_groups_active_content_warnings(self) -> None:
        """UT-OUT-06.04: two active attachments become one grouped warning entry."""
        pdf = samples.pdf_bytes(b"/JavaScript ")
        archive = _zip_bytes([("factura.pdf.exe", b"")])
        backend = self.attachment_backend(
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

    def test_ut_out_06_05_mailboxes_and_search_group_excluded_stores(self) -> None:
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


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()