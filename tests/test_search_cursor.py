"""Unit tests for the stateless ``search`` cursor (UT-SR-32).

Covers requirement RF-108 and acceptance criteria AC-166 to AC-172: the
``next_cursor``/``hint`` contract, the token schema, the anchor cut, the
``--max-bytes`` pagination and the CLI validation of ``--cursor`` and
``--raw-cursor``.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import cursor as cursor_module
from mailquery import search
from mailquery.config import load_config
from mailquery.errors import MailqueryError
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    DEFAULT_ROWS as PLUGIN_DEFAULT_ROWS,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
)
from tests.fixtures.make_fixtures import prefixed_uid, write_config

_LIMIT_HINT = (
    "pass --cursor with next_cursor to continue, or narrow the filters / raise --limit"
)
_BYTES_HINT = (
    "pass --cursor with next_cursor to continue, or narrow the filters / raise --max-bytes"
)
_SCOPE = f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]'
_CONFIG = f'{_SCOPE}\n[commands.search]\nmax_age = "none"\n'
_MULTI_CONFIG = (
    f'[scope."alpha:{PLUGIN_ACCOUNT_LABEL}"]\n'
    f'[scope."beta:{PLUGIN_ACCOUNT_LABEL}"]\n'
    '[commands.search]\nmax_age = "none"\n'
)
_MAX_AGE_CONFIG = f'{_SCOPE}\n[commands.search]\nmax_age = "1y"\n'
_ENV_HOME = ("HOME", "USERPROFILE")


def _row(
    native_id: str,
    *,
    seconds_ago: float,
    subject: str | None = None,
    dated: bool = True,
    stamp: int | None = None,
    **overrides: object,
) -> dict:
    """One plugin row at ``seconds_ago`` seconds before the current clock."""
    moment = int(time.time()) - int(seconds_ago) if stamp is None else int(stamp)
    row = dict(PLUGIN_DEFAULT_ROWS[0])
    row.update(
        {
            "uid": native_id,
            "native_order_key": native_id,
            "global_message_id": 0,
            "subject": subject or f"Message {native_id}",
            "sender_name": "Plugin",
            "sender_address": f"{native_id}@example.com",
            "date_sent": moment if dated else None,
            "date_received": moment if dated else None,
            "read": 0,
            "flagged": 0,
            "has_attachments": False,
        }
    )
    row.update(overrides)
    return row


class CursorCase(unittest.TestCase):
    """Temporary home, plugin registry and CLI/core helpers."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        write_config(self.home, _CONFIG)
        self.addCleanup(cli_mod._close_logging_handlers)

    def registry(self, plugins: dict) -> cli_mod.BackendRegistry:
        return cli_mod.BackendRegistry(
            platform=sys.platform,
            entry_points=[
                *internal_entry_points(),
                *[FakeEntryPoint(name, plugin=plugin) for name, plugin in plugins.items()],
            ],
        )

    def run_cli(self, argv, plugins: dict):
        registry = self.registry(plugins)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        raw = stdout.getvalue()
        return code, raw, (json.loads(raw) if raw.strip() else None)

    def ok(self, argv, plugins: dict) -> tuple[str, dict]:
        code, raw, payload = self.run_cli(argv, plugins)
        self.assertEqual(code, 0, f"{argv}: {payload}")
        self.assertIs(payload.get("ok"), True)
        return raw, payload

    def error(self, argv, plugins: dict) -> tuple[int, dict]:
        code, _raw, payload = self.run_cli(argv, plugins)
        self.assertIsNotNone(payload)
        self.assertIs(payload.get("ok"), False)
        return code, payload

    def core(self, plugins: dict, filters: search.Filters | None = None, **kwargs):
        config = load_config(self.home, registry=self.registry(plugins))
        return search.run_search(
            None,
            config,
            filters or search.Filters(),
            drivers=dict(plugins),
            native="apple_mail",
            **kwargs,
        )

    @staticmethod
    def token(payload: dict) -> cursor_module.SearchCursor:
        return cursor_module.decode_cursor(payload["next_cursor"], raw=False)


class NextCursorContractTests(CursorCase):
    """UT-SR-32.01/02/03: ``next_cursor`` presence, order and exclusions."""

    def _rows(self, count: int = 12) -> list[dict]:
        return [
            _row(f"m{index:02d}", seconds_ago=60 * (count - index))
            for index in range(count)
        ]

    def test_ut_sr_32_01_next_cursor_follows_truncated_and_precedes_hint(self) -> None:
        """UT-SR-32.01 (AC-166): placement, format, hint and omission of next_cursor."""
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=self._rows())}
        argv = ["search", "--since", "7d", "--limit", "3"]
        seen: list[str] = []
        for _page in range(6):
            _raw, payload = self.ok(argv, plugins)
            seen.extend(str(message["uid"]) for message in payload["messages"])
            if not payload["truncated"]:
                self.assertNotIn("next_cursor", payload)
                self.assertIsNone(payload["hint"])
                break
            token = payload["next_cursor"]
            self.assertTrue(token.startswith("mqc1_"))
            self.assertNotIn("=", token)
            keys = list(payload)
            self.assertLess(keys.index("truncated"), keys.index("next_cursor"))
            self.assertLess(keys.index("next_cursor"), keys.index("hint"))
            self.assertEqual(payload["hint"], _LIMIT_HINT)
            self.assertNotIn(token, payload["hint"])
            argv = ["search", "--since", "7d", "--limit", "3", "--cursor", token]
        self.assertEqual(len(seen), 12)
        self.assertEqual(len(set(seen)), 12)

        _raw, empty = self.ok(["search", "--since", "7d", "--subject", "zzz"], plugins)
        self.assertEqual(empty["count"], 0)
        self.assertIs(empty["truncated"], False)
        self.assertNotIn("next_cursor", empty)

    def test_ut_sr_32_02_later_cursor_page_without_rows_has_null_hint(self) -> None:
        """UT-SR-32.02 (AC-166): a later cursor page with count 0 omits cursor and hint."""
        plugin = FakePluginBackend(rows=self._rows(6))
        plugins = {PLUGIN_DRIVER: plugin}
        _raw, first = self.ok(["search", "--since", "7d", "--limit", "2"], plugins)
        self.assertIs(first["truncated"], True)
        token = first["next_cursor"]
        plugin.rows = []
        _raw, page = self.ok(
            ["search", "--since", "7d", "--limit", "2", "--cursor", token], plugins
        )
        self.assertEqual(page["count"], 0)
        self.assertIs(page["truncated"], False)
        self.assertNotIn("next_cursor", page)
        self.assertIsNone(page["hint"])

    def test_ut_sr_32_03_count_and_group_reject_the_cursor(self) -> None:
        """UT-SR-32.03 (AC-166): --count/--group-by never combine with a cursor."""
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=self._rows(6))}
        _raw, first = self.ok(["search", "--since", "7d", "--limit", "2"], plugins)
        token = first["next_cursor"]
        for extra in (["--count"], ["--group-by", "from"]):
            code, payload = self.error(
                ["search", "--since", "7d", *extra, "--cursor", token], plugins
            )
            self.assertEqual(code, 2)
            self.assertEqual(payload["error"]["code"], "E_USAGE")
            code, payload = self.error(
                ["search", "--since", "7d", *extra, "--raw-cursor"], plugins
            )
            self.assertEqual(code, 2)
            self.assertEqual(payload["error"]["code"], "E_USAGE")
        _raw, counted = self.ok(["search", "--since", "7d", "--count"], plugins)
        self.assertNotIn("next_cursor", counted)
        rows = [_row(f"g{index:03d}", seconds_ago=60 + index) for index in range(101)]
        grouped_plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=rows)}
        _raw, grouped = self.ok(
            ["search", "--since", "7d", "--group-by", "from"], grouped_plugins
        )
        self.assertIs(grouped["truncated"], True)
        self.assertNotIn("next_cursor", grouped)


class ByteCutCursorTests(CursorCase):
    """UT-SR-32.04/11: row-by-row cuts and cursor pagination over ``--max-bytes``."""

    def test_ut_sr_32_04_max_bytes_cuts_row_by_row_and_keeps_a_full_row(self) -> None:
        """UT-SR-32.04 (AC-167): row-by-row cut, hints, oversized first row and fast path."""
        rows = [
            _row(f"m{index:02d}", seconds_ago=60 * (8 - index), subject="Facturación " + "ñ" * 500)
            for index in range(6)
        ]
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=rows)}
        raw, page = self.ok(["search", "--since", "7d", "--max-bytes", "4096"], plugins)
        self.assertIs(page["truncated"], True)
        self.assertGreaterEqual(page["count"], 1)
        self.assertLess(page["count"], 6)
        self.assertLessEqual(len(raw.encode("utf-8")), 4096)
        self.assertEqual(page["hint"], _BYTES_HINT)
        self.assertIn("next_cursor", page)

        _raw, full = self.ok(["search", "--since", "7d", "--max-bytes", "10000000"], plugins)
        self.assertIs(full["truncated"], False)
        self.assertNotIn("next_cursor", full)
        self.assertIsNone(full["hint"])
        self.assertEqual(full["count"], 6)

        huge = [
            _row("big", seconds_ago=60, subject="Huge " + "x" * 6000),
            _row("small", seconds_ago=120, subject="Small"),
        ]
        huge_plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=huge)}
        raw, single = self.ok(
            ["search", "--since", "7d", "--max-bytes", "4096"], huge_plugins
        )
        self.assertEqual(single["count"], 1)
        self.assertGreater(len(raw.encode("utf-8")), 4096)
        self.assertIs(single["truncated"], True)
        self.assertIn("next_cursor", single)

    def test_ut_sr_32_11_max_bytes_cursor_pages_cover_every_row(self) -> None:
        """UT-SR-32.11 (AC-171): --max-bytes with --cursor reaches every row once."""
        rows = [
            _row(f"m{index:02d}", seconds_ago=60 * (10 - index), subject="Contrato 📧 " + "á" * 400)
            for index in range(10)
        ]
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=rows)}
        argv = ["search", "--since", "7d", "--max-bytes", "4096"]
        seen: list[str] = []
        for _page in range(20):
            raw, payload = self.ok(argv, plugins)
            self.assertLessEqual(len(raw.encode("utf-8")), 4096)
            seen.extend(str(message["uid"]) for message in payload["messages"])
            if not payload["truncated"]:
                break
            argv = [
                "search", "--since", "7d", "--max-bytes", "4096",
                "--cursor", payload["next_cursor"],
            ]
        self.assertEqual(len(seen), 10)
        self.assertEqual(len(set(seen)), 10)


class AnchorCutTests(CursorCase):
    """UT-SR-32.05/06/07/08/09/10: the anchor cut over ``seen``."""

    def test_ut_sr_32_05_same_second_burst_pages_with_bounded_seen(self) -> None:
        """UT-SR-32.05 (AC-168): 12 rows in one second page without loss or repeats."""
        stamp = int(time.time()) - 100
        rows = [_row(f"m{index:02d}", seconds_ago=0, stamp=stamp) for index in range(12)]
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=rows)}
        argv = ["search", "--since", "7d", "--limit", "3"]
        seen: list[str] = []
        pages = 0
        for _page in range(10):
            _raw, payload = self.ok(argv, plugins)
            pages += 1
            seen.extend(str(message["uid"]) for message in payload["messages"])
            if not payload["truncated"]:
                break
            token = payload["next_cursor"]
            self.assertLessEqual(len(self.token(payload).seen), cursor_module.MAX_SEEN)
            argv = ["search", "--since", "7d", "--limit", "3", "--cursor", token]
        self.assertEqual(pages, 4)
        self.assertEqual(sorted(seen), sorted(prefixed_uid(f"m{i:02d}", PLUGIN_DRIVER) for i in range(12)))
        self.assertEqual(len(seen), len(set(seen)))

    def test_ut_sr_32_06_partial_anchor_loss_resumes_from_the_previous_uid(self) -> None:
        """UT-SR-32.06 (AC-169): deleting seen[-1] resumes from seen[-2]."""
        stamp = int(time.time()) - 100
        plugin = FakePluginBackend(
            rows=[_row(f"m{index:02d}", seconds_ago=0, stamp=stamp) for index in range(6)]
        )
        plugins = {PLUGIN_DRIVER: plugin}
        _raw, first = self.ok(["search", "--since", "7d", "--limit", "2"], plugins)
        delivered = [str(message["uid"]) for message in first["messages"]]
        token = self.token(first)
        self.assertEqual(token.seen[-1], delivered[-1])
        removed = delivered[-1].split(":", 1)[1]
        plugin.rows = [row for row in plugin.rows if row["uid"] != removed]
        _raw, second = self.ok(
            ["search", "--since", "7d", "--limit", "10", "--cursor", first["next_cursor"]],
            plugins,
        )
        resumed = [str(message["uid"]) for message in second["messages"]]
        self.assertEqual(
            [uid.split(":", 1)[1] for uid in resumed], ["m03", "m02", "m01", "m00"]
        )
        self.assertNotIn(delivered[-1], resumed)

    def test_ut_sr_32_07_empty_anchor_second_continues_with_older_rows(self) -> None:
        """UT-SR-32.07 (AC-169): an emptied anchor second continues in the older rows."""
        rows = [
            _row("a", seconds_ago=100),
            _row("b", seconds_ago=100),
            _row("c", seconds_ago=200),
            _row("d", seconds_ago=300),
            _row("e", seconds_ago=400),
        ]
        plugin = FakePluginBackend(rows=rows)
        plugins = {PLUGIN_DRIVER: plugin}
        _raw, first = self.ok(["search", "--since", "7d", "--limit", "2"], plugins)
        first_uids = {str(message["uid"]) for message in first["messages"]}
        plugin.rows = [row for row in plugin.rows if prefixed_uid(row["uid"], PLUGIN_DRIVER) not in first_uids]
        _raw, second = self.ok(
            ["search", "--since", "7d", "--limit", "10", "--cursor", first["next_cursor"]],
            plugins,
        )
        resumed = {str(message["uid"]) for message in second["messages"]}
        self.assertEqual(resumed, {prefixed_uid(uid, PLUGIN_DRIVER) for uid in ("c", "d", "e")})
        self.assertIs(second["truncated"], False)

    def test_ut_sr_32_08_total_anchor_loss_reports_usage_error(self) -> None:
        """UT-SR-32.08 (AC-170): a non-empty anchor second without a seen uid fails."""
        stamp = int(time.time()) - 100
        plugin = FakePluginBackend(
            rows=[_row(f"m{index:02d}", seconds_ago=0, stamp=stamp) for index in range(4)]
        )
        plugins = {PLUGIN_DRIVER: plugin}
        _raw, first = self.ok(["search", "--since", "7d", "--limit", "2"], plugins)
        plugin.rows = [
            _row("x", seconds_ago=0, stamp=stamp),
            _row("y", seconds_ago=0, stamp=stamp),
        ]
        code, payload = self.error(
            ["search", "--since", "7d", "--limit", "2", "--cursor", first["next_cursor"]],
            plugins,
        )
        self.assertEqual(code, 2)
        self.assertEqual(payload["error"]["code"], "E_USAGE")

    def test_ut_sr_32_09_null_dates_burst_pages_in_multiple_pages(self) -> None:
        """UT-SR-32.09 (AC-171): more than five rows without a date paginate once each."""
        rows = [
            _row(f"n{index:02d}", seconds_ago=0, dated=False, subject=f"Null {index}")
            for index in range(12)
        ]
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=rows)}
        filters = search.Filters(limit=3)
        seen: list[str] = []
        cursor_token = None
        for _page in range(10):
            payload = self.core(plugins, filters, cursor_token=cursor_token)
            if cursor_token is not None and payload["count"] == 0:
                break
            seen.extend(str(message["uid"]) for message in payload["messages"])
            if not payload["truncated"]:
                break
            token = payload["next_cursor"]
            self.assertLessEqual(len(self.token(payload).seen), cursor_module.MAX_SEEN)
            cursor_token = token
        self.assertEqual(len(seen), 12)
        self.assertEqual(len(set(seen)), 12)

    def test_ut_sr_32_10_multi_driver_tie_keeps_the_total_order(self) -> None:
        """UT-SR-32.10 (AC-171): rows of two drivers in one second page in order."""
        write_config(self.home, _MULTI_CONFIG)
        stamp = int(time.time()) - 100
        alpha = FakePluginBackend(
            driver="alpha",
            rows=[_row(f"a{index}", seconds_ago=0, stamp=stamp) for index in range(3)],
        )
        beta = FakePluginBackend(
            driver="beta",
            rows=[_row(f"b{index}", seconds_ago=0, stamp=stamp) for index in range(3)],
        )
        plugins = {"alpha": alpha, "beta": beta}
        filters = search.Filters(limit=2)
        expected = [
            "alpha:a2", "alpha:a1", "alpha:a0",
            "beta:b2", "beta:b1", "beta:b0",
        ]
        seen: list[str] = []
        cursor_token = None
        for _page in range(10):
            payload = self.core(plugins, filters, cursor_token=cursor_token)
            if cursor_token is not None and payload["count"] == 0:
                break
            seen.extend(str(message["uid"]) for message in payload["messages"])
            if not payload["truncated"]:
                break
            cursor_token = payload["next_cursor"]
        self.assertEqual([uid.split(":", 1)[1] for uid in seen], [uid.split(":", 1)[1] for uid in expected])
        self.assertEqual(seen, expected)


class CursorValidationTests(CursorCase):
    """UT-SR-32.12/13/14: token validation, anchoring and ``--raw-cursor``."""

    def _rows(self, count: int = 6) -> list[dict]:
        return [
            _row(f"m{index:02d}", seconds_ago=60 * (count - index))
            for index in range(count)
        ]

    def test_ut_sr_32_12_malformed_tokens_and_query_hash_are_rejected(self) -> None:
        """UT-SR-32.12 (AC-172): schema, version, bools, raw form and query mismatch."""
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=self._rows())}
        valid = json.loads(
            cursor_module.encode_cursor(
                date_received=100, seen=("graph:m00",), query_hash="0123456789ab",
                since=None, raw=True,
            )
        )
        cases = [
            ["--cursor", "not-a-token"],
            ["--raw-cursor", "--cursor", json.dumps(dict(valid, v=2))],
            ["--raw-cursor", "--cursor", json.dumps(dict(valid, v=True))],
            ["--raw-cursor", "--cursor", json.dumps(dict(valid, d=True))],
            ["--raw-cursor", "--cursor", json.dumps(dict(valid, s=True))],
            ["--raw-cursor", "--cursor", json.dumps(dict(valid, seen=[]))],
            ["--raw-cursor", "--cursor", json.dumps(dict(valid, extra=1))],
            ["--cursor", json.dumps(valid)],
        ]
        for extra in cases:
            code, payload = self.error(["search", "--since", "7d", *extra], plugins)
            self.assertEqual(code, 2, extra)
            self.assertEqual(payload["error"]["code"], "E_USAGE", extra)

        _raw, first = self.ok(["search", "--since", "7d", "--subject", "Message", "--limit", "2"], plugins)
        code, payload = self.error(
            ["search", "--since", "7d", "--subject", "other", "--limit", "2",
             "--cursor", first["next_cursor"]],
            plugins,
        )
        self.assertEqual(code, 2)
        self.assertEqual(payload["error"]["code"], "E_USAGE")

        hashes = set()
        variants = [
            ["search", "--since", "7d", "--limit", "2"],
            ["search", "--since", "7d", "--limit", "2", "--fields", "subject"],
            ["--compact", "search", "--since", "7d", "--limit", "2"],
            ["search", "--since", "7d", "--limit", "2", "--max-bytes", "10000000"],
        ]
        for argv in variants:
            _raw, payload = self.ok(argv, plugins)
            hashes.add(self.token(payload).query_hash)
        self.assertEqual(len(hashes), 1)

    def test_ut_sr_32_13_since_anchor_max_age_and_raw_round_trip(self) -> None:
        """UT-SR-32.13 (AC-172): since anchoring, max_age and --raw-cursor round trip."""
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=self._rows())}
        since = float(int(time.time()) - 3600)
        first = self.core(plugins, search.Filters(since=since, limit=2), max_bytes=10000000)
        token = first["next_cursor"]
        decoded = cursor_module.decode_cursor(token, raw=False)
        self.assertEqual(decoded.since, int(since))
        later = self.core(
            plugins,
            search.Filters(since=since + 120, limit=2),
            cursor_token=token,
            max_bytes=10000000,
        )
        self.assertEqual(later["count"], 2)
        self.assertEqual(plugins[PLUGIN_DRIVER].queries[-1]["kwargs"]["since"], int(since))

        stale = cursor_module.SearchCursor(
            version=1, date_received=None, seen=("graph:m00",),
            query_hash=decoded.query_hash, since=int(time.time()) - 100_000,
        )
        with self.assertRaises(MailqueryError) as raised:
            cursor_module.validate_cursor_since_max_age(
                stale, 3600, time.time(), "1h"
            )
        self.assertEqual(raised.exception.code, "E_TIME_OUT_OF_RANGE")
        self.assertEqual(raised.exception.exit_code, 4)
        cursor_module.validate_cursor_since_max_age(decoded, 4000, time.time(), "1h")

        _raw, page = self.ok(["search", "--since", "7d", "--limit", "2", "--raw-cursor"], plugins)
        self.assertTrue(page["next_cursor"].startswith("{"))
        json.loads(page["next_cursor"])
        _raw, second = self.ok(
            ["search", "--since", "7d", "--limit", "2", "--raw-cursor",
             "--cursor", page["next_cursor"]],
            plugins,
        )
        self.assertEqual(second["count"], 2)
        self.assertNotIn(
            [m["uid"] for m in page["messages"]][0],
            [m["uid"] for m in second["messages"]],
        )

    def test_ut_sr_32_14_stale_cursor_since_exits_4_through_the_cli(self) -> None:
        """UT-SR-32.14 (AC-172): a cursor anchor older than max_age fails from the CLI."""
        plugins = {PLUGIN_DRIVER: FakePluginBackend(rows=self._rows())}
        env = {name: str(self.home) for name in _ENV_HOME}
        with mock.patch.dict(os.environ, env):
            _raw, first = self.ok(["search", "--since", "7d", "--limit", "2"], plugins)
        fresh = self.token(first)
        stale = cursor_module.encode_cursor(
            date_received=fresh.date_received,
            seen=fresh.seen,
            query_hash=fresh.query_hash,
            since=int(time.time()) - 730 * 24 * 3600,
        )
        write_config(self.home, _MAX_AGE_CONFIG)
        with mock.patch.dict(os.environ, env):
            code, payload = self.error(
                ["search", "--since", "7d", "--cursor", stale], plugins
            )
        self.assertEqual(code, 4)
        self.assertEqual(payload["error"]["code"], "E_TIME_OUT_OF_RANGE")


class MaxBytesBuildTests(CursorCase):
    """UT-SR-32.15: the ``--max-bytes`` cut builds a logarithmic number of payloads."""

    def test_ut_sr_32_15_byte_cut_builds_a_logarithmic_number_of_payloads(self) -> None:
        """UT-SR-32.15 (AC-167): at most ceil(log2(n - 1)) + 2 builds for n rows."""
        page = [
            {"uid": f"graph:m{index:04d}", "subject": "b" * 200}
            for index in range(400)
        ]
        build_calls = 0

        def build(candidate: int) -> dict:
            nonlocal build_calls
            build_calls += 1
            return {"count": candidate, "truncated": True, "messages": page[:candidate]}

        generated_at = "2026-01-01T00:00:00+00:00"
        max_bytes = search._envelope_size(
            "search", build(50), compact=False, generated_at=generated_at
        )
        build_calls = 0
        length = search._max_bytes_length(
            len(page),
            build,
            command="search",
            compact=False,
            generated_at=generated_at,
            max_bytes=max_bytes,
        )
        self.assertGreaterEqual(length, 1)
        self.assertLess(length, len(page))
        self.assertLessEqual(build_calls, math.ceil(math.log2(len(page) - 1)) + 2)
