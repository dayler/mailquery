"""Limits of ``search --limit`` and of the groups of ``search --group-by``.

Covers UT-SR-31 (500 rows on a metadata-only search, 200 when the body is
scanned) and UT-GRP-14 (100 groups per response). Every run uses a temporary
home and the plugin double; no real mail store is read.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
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


def _row(
    native_id: str,
    *,
    sender: str = "plugin@example.com",
    subject: str | None = None,
    received: datetime | None = None,
    **overrides,
) -> dict:
    """One row of the plugin double, dated relative to ``BASE``."""
    row = dict(DEFAULT_ROWS[0])
    date = float(received.timestamp()) if received is not None else row["date_received"]
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": subject if subject is not None else f"Plugin {native_id}",
            "sender_name": "Plugin",
            "sender_address": sender,
            "date_received": date,
            "date_sent": date,
            "has_attachments": False,
        }
    )
    row.update(overrides)
    return row


def _registry(plugin: object) -> object:
    return cli_mod.BackendRegistry(
        platform=sys.platform,
        entry_points=[
            *internal_entry_points(),
            FakeEntryPoint(DRIVER, plugin=plugin),
        ],
    )


class _Case(unittest.TestCase):
    """Temporary app home that declares the plugin account."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "app"
        self.home.mkdir()
        self.addCleanup(cli_mod._close_logging_handlers)
        write_config(self.home, '[commands.search]\nmax_age = "none"\n\n' + PLUGIN_CONFIG)

    def plugin(self, rows=()) -> FakePluginBackend:
        return FakePluginBackend(rows=list(rows))

    def _run(self, plugin: object, argv, home: Path | None = None):
        registry = _registry(plugin)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(
                ["search", "--since", "2020-01-01", *argv], home=home or self.home
            )
        raw = stdout.getvalue()
        return code, (json.loads(raw) if raw.strip() else None), stderr.getvalue()

    def run_ok(self, plugin: object, *argv: str) -> dict:
        code, payload, stderr = self._run(plugin, list(argv))
        self.assertEqual(code, 0, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), True)
        return payload

    def run_usage_error(self, plugin: object, *argv: str) -> dict:
        code, payload, stderr = self._run(plugin, list(argv))
        self.assertEqual(code, 2, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["error"]["code"], "E_USAGE")
        return payload

    def metadata_rows(self, count: int) -> list[dict]:
        return [
            _row(f"M{index:04d}", received=BASE - timedelta(seconds=index))
            for index in range(count)
        ]

    def sender_rows(self, count: int, *, subject_size: int = 10) -> list[dict]:
        return [
            _row(
                f"S{index:03d}",
                sender=f"sender{index:03d}@example.com",
                subject=f"Group {index} " + "g" * subject_size,
                received=BASE - timedelta(minutes=index),
            )
            for index in range(count)
        ]


class SearchMetadataLimitTests(_Case):
    """UT-SR-31: 500 rows on a metadata-only search, 200 when the body is read."""

    def test_ut_sr_31_01_metadata_limit_of_500_rows(self) -> None:
        """UT-SR-31.01: a metadata-only search delivers up to 500 rows."""
        payload = self.run_ok(self.plugin(self.metadata_rows(505)), "--limit", "500")
        self.assertEqual(len(payload["messages"]), 500)
        self.assertIs(payload["truncated"], True)

    def test_ut_sr_31_02_metadata_limit_501_is_rejected_before_the_home(self) -> None:
        """UT-SR-31.02: a metadata-only ``--limit 501`` fails before the home exists."""
        fresh = self.root / "fresh"
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_mod.main(
                ["search", "--since", "1y", "--limit", "501"], home=fresh
            )
        self.assertEqual(code, 2, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["error"]["code"], "E_USAGE")
        self.assertIn("(max 500)", payload["error"]["message"])
        self.assertIn("1..500", payload["error"]["hint"])
        self.assertFalse(fresh.exists())

    def test_ut_sr_31_03_text_limit_of_200(self) -> None:
        """UT-SR-31.03: ``--text`` accepts 200 and rejects 201 naming 200."""
        rows = [_row("T1", body_text="foo body"), _row("T2", body_text="foo again")]
        plugin = self.plugin(rows)
        payload = self.run_ok(plugin, "--text", "foo", "--limit", "200")
        self.assertGreaterEqual(len(payload["messages"]), 1)
        error = self.run_usage_error(plugin, "--text", "foo", "--limit", "201")
        self.assertIn("(max 200)", error["error"]["message"])
        self.assertIn("1..200", error["error"]["hint"])

    def test_ut_sr_31_04_text_any_limit_201_is_rejected(self) -> None:
        """UT-SR-31.04: ``--text-any`` rejects 201 naming 200."""
        error = self.run_usage_error(
            self.plugin(), "--text-any", "a,b", "--limit", "201"
        )
        self.assertIn("(max 200)", error["error"]["message"])
        self.assertIn("1..200", error["error"]["hint"])

    def test_ut_sr_31_05_body_fields_limit_of_200(self) -> None:
        """UT-SR-31.05: ``snippet``, ``body`` and ``all`` accept 200 and reject 201."""
        rows = [_row("F1", body_text="body text")]
        for field in ("snippet", "body", "all"):
            with self.subTest(field=field):
                payload = self.run_ok(
                    self.plugin(rows), "--fields", field, "--limit", "200"
                )
                self.assertEqual(len(payload["messages"]), 1)
                error = self.run_usage_error(
                    self.plugin(rows), "--fields", field, "--limit", "201"
                )
                self.assertIn("(max 200)", error["error"]["message"])
                self.assertIn("1..200", error["error"]["hint"])

    def test_ut_sr_31_06_invisible_text_keeps_the_metadata_limit(self) -> None:
        """UT-SR-31.06: empty or invisible patterns accept ``--limit 500``."""
        for flag, value in (
            ("--text", ""),
            ("--text-any", "   "),
            ("--text", "\u200b"),
        ):
            with self.subTest(flag=flag, value=repr(value)):
                payload = self.run_ok(
                    self.plugin(self.metadata_rows(1)), flag, value, "--limit", "500"
                )
                self.assertIs(payload.get("ok"), True)

    def test_ut_sr_31_07_default_limit_201_is_a_config_error(self) -> None:
        """UT-SR-31.07: ``commands.search.default_limit = 201`` keeps the 1..200 range."""
        write_config(
            self.home, "[commands.search]\ndefault_limit = 201\n\n" + PLUGIN_CONFIG
        )
        code, payload, stderr = self._run(self.plugin(self.metadata_rows(1)), [])
        self.assertEqual(code, 2, stderr)
        assert payload is not None
        self.assertEqual(payload["error"]["code"], "E_CONFIG_INVALID")
        self.assertIn("1..200", payload["error"]["hint"])


class SearchGroupLimitTests(_Case):
    """UT-GRP-14: at most 100 groups per response."""

    def test_ut_grp_14_01_a_hundred_groups_are_delivered(self) -> None:
        """UT-GRP-14.01: 100 distinct groups are all delivered without truncation."""
        payload = self.run_ok(
            self.plugin(self.sender_rows(100)), "--group-by", "from"
        )
        self.assertEqual(len(payload["groups"]), 100)
        self.assertIs(payload["truncated"], False)

    def test_ut_grp_14_02_a_hundred_one_groups_truncate(self) -> None:
        """UT-GRP-14.02: 101 groups deliver 100 with the truncated warning."""
        payload = self.run_ok(
            self.plugin(self.sender_rows(101)), "--group-by", "from"
        )
        self.assertEqual(len(payload["groups"]), 100)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["hint"], "1 more group(s); refine the filters")
        self.assertEqual(
            payload["warnings"],
            ["W_RESULTS_TRUNCATED: 1 more group(s); refine the filters"],
        )

    def test_ut_grp_14_03_per_group_limit_range(self) -> None:
        """UT-GRP-14.03: ``--limit 50`` per group is accepted and 51 is rejected."""
        plugin = self.plugin(self.sender_rows(2))
        payload = self.run_ok(plugin, "--group-by", "from", "--limit", "50")
        self.assertEqual(len(payload["groups"]), 2)
        error = self.run_usage_error(
            plugin, "--group-by", "from", "--limit", "51"
        )
        self.assertIn("expected 0 to 50", error["error"]["message"])

    def test_ut_grp_14_04_max_bytes_counts_every_omitted_group(self) -> None:
        """UT-GRP-14.04: the byte warning counts the groups above the cap too."""
        rows = self.sender_rows(101, subject_size=400)
        payload = self.run_ok(
            self.plugin(rows), "--group-by", "from", "--max-bytes", "4096"
        )
        delivered = len(payload["groups"])
        self.assertLess(delivered, 100)
        self.assertIn(
            f"W_RESULTS_TRUNCATED: {101 - delivered} more group(s) omitted by --max-bytes",
            payload["warnings"],
        )


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
