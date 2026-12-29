"""Tests for ``--matches`` in ``search`` (RF-98, AC-134 to AC-139).

Covers UT-SR-27 (the ``matches`` contract over the synthetic Apple Mail
fixture, the Outlook double and the external plugin double), UT-SR-28 (URL
display, hidden content, link signals over quoted text, row order, grouping and
``--max-bytes``) and UT-SR-29 (usage errors and help).

Every path is a fixture path: the real mailbox, the real accounts database and
the real home are never read.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import matches as matches_mod
from mailquery import search
from mailquery import search_plugins
from mailquery.backends.registry import BackendRegistry
from mailquery.config import ScopeEntry, load_config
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
from tests.fixtures import make_fixtures
from tests.fixtures.make_fixtures import (
    DEFAULT_CONFIG,
    UID_BODY_STYLE_HIDDEN,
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

#: A reply whose quoted block carries a URL, used for the quoted-text cases.
REPLY_WITH_URL = (
    '<div>Yes.</div><div id="divRplyFwdMsg"><b>From:</b> A<br>'
    '<b>Sent:</b> today<br>visit https://evil.example/pay<br>old conversation</div>'
)

#: The quoted block of the reply without a URL.
REPLY_WITHOUT_URL = (
    '<div>Yes.</div><div id="divRplyFwdMsg"><b>From:</b> A<br>'
    "<b>Sent:</b> today<br><b>To:</b> B<br>old conversation</div>"
)


class _BodyReadCounter:
    """Records the messages whose body a backend reads through ``load_body``."""

    def __init__(self, backend: object) -> None:
        self.uids: list[str] = []
        self._original = backend.load_body
        self._patcher = mock.patch.object(backend, "load_body", side_effect=self._load)

    def _load(self, row: dict) -> object:
        self.uids.append(str(row["uid"]))
        return self._original(row)

    def __enter__(self) -> "_BodyReadCounter":
        self._patcher.start()
        return self

    def __exit__(self, *_exc: object) -> bool:
        self._patcher.stop()
        return False


class _MatchesCase(unittest.TestCase):
    """``search`` with ``--matches`` over the synthetic Apple Mail fixture."""

    def setUp(self) -> None:
        self.fx = build_store(body_samples=True)
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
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

    @staticmethod
    def plugin_registry(plugin: FakePluginBackend) -> BackendRegistry:
        return BackendRegistry(
            entry_points=[FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)]
        )

    @property
    def since(self) -> float:
        return search.parse_relative_time("1y")

    def run_search(
        self,
        patterns: tuple[str, ...] = (),
        *,
        group_by: tuple[str, ...] | None = None,
        include_matches: bool = True,
        fields: tuple[str, ...] | None = ("all",),
        keep_quoted: bool = False,
        url_mode: str = "neutralize",
        max_bytes: int | None = None,
        **filters: object,
    ) -> dict:
        """Run ``search`` over the fixture with the given body patterns."""
        return search.run_search(
            self.config,
            search.Filters(since=self.since, text=tuple(patterns), **filters),
            registry=self.registry(),
            fields=fields,
            group_by=group_by,
            keep_quoted=keep_quoted,
            url_mode=url_mode,
            include_matches=include_matches,
            max_bytes=max_bytes,
        )

    def run_cli(self, argv: list[str], home: Path | None = None) -> tuple:
        """Run ``cli.main`` over the fixture store and decode its JSON output."""
        registry = self.registry()
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(
                list(argv),
                home=self.fx.home if home is None else home,
            )
        raw = stdout.getvalue()
        if not raw.strip() or not raw.lstrip().startswith("{"):
            return code, None, stderr.getvalue()
        return code, json.loads(raw), stderr.getvalue()

    def help_text(self, argv: list[str]) -> tuple[int, str]:
        """Run a ``--help`` argv and return its exit code and plain-text output."""
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_mod.main(list(argv))
        return code, stdout.getvalue() + stderr.getvalue()

    def rewrite_body(
        self,
        uid: int,
        *,
        html: str | None = None,
        reply: bool = True,
    ) -> None:
        """Rewrite one fixture message with another body and reply evidence."""
        message = self.fx.message(uid)
        headers = message.extra_headers
        if reply:
            headers = headers + (("In-Reply-To", "<parent@fixture.example>"),)
        message = dataclasses.replace(
            message, html=html, body=None, extra_headers=headers
        )
        make_fixtures._write_emlx_files(self.fx.mail_root, message, self.fx.now)

    @staticmethod
    def uids(payload: dict) -> list[str]:
        return [message["uid"] for message in payload["messages"]]

    @staticmethod
    def message(payload: dict, uid: str) -> dict:
        for message in payload["messages"]:
            if message["uid"] == uid:
                return message
        raise AssertionError(f"uid {uid} is not in the delivered messages")

    @staticmethod
    def codes(warnings: list[str]) -> list[str]:
        return [warning.split(":", 1)[0] for warning in warnings]


class MatchesContractTests(_MatchesCase):
    """UT-SR-27.01, UT-SR-27.02 and UT-SR-27.06 (AC-134, AC-135)."""

    def test_ut_sr_27_01_delivers_the_matches_key_last(self) -> None:
        """UT-SR-27.01 (AC-134): the object keys, the row position and the values."""
        payload = self.run_search(("invoice",), fields=("snippet",))
        message = self.message(payload, prefixed_uid(2714))
        self.assertEqual(list(message)[-1], "matches")
        self.assertEqual(
            list(message), [*search.search_row_fields(("snippet",)), "matches"]
        )
        (entry,) = message["matches"]
        self.assertEqual(list(entry), ["pattern", "in", "text", "hits"])
        self.assertEqual(entry["pattern"], "invoice")
        self.assertEqual(entry["in"], "body")
        self.assertEqual(entry["hits"], 1)
        self.assertIn("invoice", entry["text"])
        code, payload, stderr = self.run_cli(
            ["search", "--since", "1y", "--text", "invoice", "--matches"]
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        (row,) = payload["messages"]
        self.assertEqual(list(row), [*search.DEFAULT_ROW_FIELDS, "matches"])
        code, payload, stderr = self.run_cli(
            [
                "search",
                "--since",
                "1y",
                "--text",
                "invoice",
                "--matches",
                "--fields",
                "snippet",
            ]
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        (row,) = payload["messages"]
        self.assertEqual(
            list(row), [*search.search_row_fields(("snippet",)), "matches"]
        )

    def test_ut_sr_27_02_outlook_rows_carry_matches(self) -> None:
        """UT-SR-27.02 (AC-134): the Outlook double delivers the same contract."""
        fake = fk.FakeOutlook.default()
        temporary = tempfile.TemporaryDirectory(prefix="mailquery-matches-outlook-")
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
        payload = search.run_search(
            load_config(home, registry=registry),
            search.Filters(since=search.parse_relative_time("1y"), text=("factura",)),
            registry=registry,
            fields=("all",),
            include_matches=True,
        )
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertGreaterEqual(len(payload["messages"]), 1)
        for message in payload["messages"]:
            self.assertEqual(list(message)[-1], "matches")
            (entry,) = message["matches"]
            self.assertEqual(entry["pattern"], "factura")
            self.assertEqual(entry["in"], "body")
            self.assertGreaterEqual(entry["hits"], 1)

    def test_ut_sr_27_06_without_the_flag_the_key_is_absent(self) -> None:
        """UT-SR-27.06 (AC-134): without ``--matches`` no row carries ``matches``."""
        payload = self.run_search(("factura",), include_matches=False)
        self.assertGreaterEqual(len(payload["messages"]), 1)
        for message in payload["messages"]:
            self.assertNotIn("matches", message)
        grouped = self.run_search(
            ("factura",), include_matches=False, group_by=("from",)
        )
        for group in grouped["groups"]:
            for message in group["messages"]:
                self.assertNotIn("matches", message)


class MatchesPatternTests(_MatchesCase):
    """UT-SR-27.03, UT-SR-27.04 and UT-SR-27.07 (AC-134, AC-135)."""

    def test_ut_sr_27_03_plugin_rows_carry_matches(self) -> None:
        """UT-SR-27.03 (AC-134): an external driver body gives the same objects."""
        plugin = FakePluginBackend(
            rows=[
                _plugin_row(self.fx.now, "P1", minutes_ago=5, body_text="Login code."),
                _plugin_row(
                    self.fx.now, "P2", minutes_ago=10, body_text="Factura de octubre."
                ),
            ]
        )
        scope = ScopeEntry(
            key=f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
            driver=PLUGIN_DRIVER,
            account=PLUGIN_ACCOUNT_LABEL,
        )
        config = dataclasses.replace(self.config, scopes=(scope,))
        payload = search.run_search(
            config,
            search.Filters(since=search.parse_relative_time("7d"), text=("factura",)),
            registry=self.plugin_registry(plugin),
            fields=("all",),
            include_matches=True,
        )
        self.assertEqual(self.uids(payload), [f"{PLUGIN_DRIVER}:P2"])
        (message,) = payload["messages"]
        (entry,) = message["matches"]
        self.assertEqual(entry["pattern"], "factura")
        self.assertEqual(entry["hits"], 1)
        self.assertIn("Factura de octubre.", entry["text"])

    def test_ut_sr_27_04_effective_patterns_keep_their_order(self) -> None:
        """UT-SR-27.04 (AC-134): empty values are dropped, the rest keeps its order."""
        dropped = self.run_search(("", "\u200b", "factura"), limit=50)
        for message in dropped["messages"]:
            patterns = [entry["pattern"] for entry in message["matches"]]
            self.assertEqual(patterns, ["factura"])
        code, payload, stderr = self.run_cli(
            [
                "search",
                "--since",
                "1y",
                "--text",
                "",
                "--text",
                "\u200b",
                "--text",
                "factura",
                "--matches",
            ]
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertGreaterEqual(len(payload["messages"]), 1)
        for message in payload["messages"]:
            self.assertEqual(
                [entry["pattern"] for entry in message["matches"]], ["factura"]
            )
        ordered = self.run_search(("septiembre", "factura"), limit=50)
        message = self.message(ordered, prefixed_uid(79658))
        self.assertEqual(
            [entry["pattern"] for entry in message["matches"]],
            ["septiembre", "factura"],
        )
        for entry in message["matches"]:
            self.assertEqual(entry["hits"], 1)
            self.assertIn(entry["pattern"], entry["text"])

    def test_ut_sr_27_07_wildcards_and_unicode_folding(self) -> None:
        """UT-SR-27.07 (AC-135): non-greedy wildcards and the NFKD mapping."""
        wrapped = self.run_search(("*factura*",), limit=50)
        message = self.message(wrapped, prefixed_uid(79658))
        self.assertEqual(message["matches"][0]["hits"], 1)
        self.assertLess(len(message["matches"][0]["text"]), 200)
        internal = self.run_search(("factura*septiembre",), limit=50)
        message = self.message(internal, prefixed_uid(79658))
        self.assertEqual(message["matches"][0]["hits"], 1)
        self.assertIn("factura de septiembre", message["matches"][0]["text"])
        accented = self.run_search(("f\u00e1ctura",), limit=50)
        message = self.message(accented, prefixed_uid(79658))
        self.assertEqual(message["matches"][0]["pattern"], "f\u00e1ctura")
        self.assertEqual(message["matches"][0]["hits"], 1)
        plugin = FakePluginBackend(
            rows=[
                _plugin_row(
                    self.fx.now,
                    "P1",
                    minutes_ago=5,
                    body_text="Stra\u00dfe und \ufb01nal invoice",
                )
            ]
        )
        scope = ScopeEntry(
            key=f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
            driver=PLUGIN_DRIVER,
            account=PLUGIN_ACCOUNT_LABEL,
        )
        config = dataclasses.replace(self.config, scopes=(scope,))
        folded = search.run_search(
            config,
            search.Filters(
                since=search.parse_relative_time("7d"), text=("strasse", "final")
            ),
            registry=self.plugin_registry(plugin),
            fields=("all",),
            include_matches=True,
        )
        (message,) = folded["messages"]
        self.assertEqual(
            [entry["hits"] for entry in message["matches"]], [1, 1]
        )
        self.assertEqual(
            [entry["pattern"] for entry in message["matches"]], ["strasse", "final"]
        )


class MatchesQuoteTests(_MatchesCase):
    """UT-SR-27.05 and UT-SR-27.08 (AC-134, AC-136)."""

    def test_ut_sr_27_05_reads_each_candidate_once_and_only_delivered_rows(self) -> None:
        """UT-SR-27.05 (AC-134): no extra read and no window for rows the limit drops."""
        plain = self.run_search(("factura",), include_matches=False, limit=50)
        counter = _BodyReadCounter(self.backend)
        with counter:
            with_matches = self.run_search(("factura",), limit=50)
        self.assertEqual(
            with_matches["scan"]["messages_read"], plain["scan"]["messages_read"]
        )
        self.assertEqual(len(counter.uids), len(set(counter.uids)))
        limited = None
        with mock.patch.object(
            search_plugins, "build_matches", wraps=matches_mod.build_matches
        ) as builder:
            limited = self.run_search(("factura",), limit=1)
        self.assertEqual(limited["count"], 1)
        self.assertEqual(builder.call_count, 1)

    def test_ut_sr_27_08_reports_body_quoted_and_forwarded_matches(self) -> None:
        """UT-SR-27.08 (AC-136): ``in`` matches the removed quotes, keep-quoted or not."""
        self.rewrite_body(2714, html=REPLY_WITHOUT_URL)
        quoted = self.run_search(("old conversation",), limit=50)
        entry = self.message(quoted, prefixed_uid(2714))["matches"][0]
        self.assertEqual(entry["in"], "quoted")
        self.assertEqual(entry["hits"], 1)
        own = self.run_search(("Yes",), limit=50)
        entry = self.message(own, prefixed_uid(2714))["matches"][0]
        self.assertEqual(entry["in"], "body")
        kept = self.run_search(("old conversation", "Yes"), limit=50, keep_quoted=True)
        plain = self.run_search(("old conversation", "Yes"), limit=50)
        self.assertEqual(
            self.message(kept, prefixed_uid(2714))["matches"],
            self.message(plain, prefixed_uid(2714))["matches"],
        )
        plugin = FakePluginBackend(
            rows=[
                _plugin_row(
                    self.fx.now,
                    "P1",
                    minutes_ago=5,
                    subject="FW: progress report",
                    body_text="My reply.\n> old conversation\n",
                )
            ]
        )
        scope = ScopeEntry(
            key=f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
            driver=PLUGIN_DRIVER,
            account=PLUGIN_ACCOUNT_LABEL,
        )
        config = dataclasses.replace(self.config, scopes=(scope,))
        forwarded = search.run_search(
            config,
            search.Filters(
                since=search.parse_relative_time("7d"),
                text=("old conversation",),
            ),
            registry=self.plugin_registry(plugin),
            fields=("all",),
            include_matches=True,
        )
        (message,) = forwarded["messages"]
        self.assertEqual(message["matches"][0]["in"], "body")
        self.assertEqual(message["matches"][0]["hits"], 1)


class MatchesContentTests(_MatchesCase):
    """UT-SR-28.01, UT-SR-28.02 and UT-SR-28.03 (AC-137)."""

    def test_ut_sr_28_01_urls_of_the_window_follow_the_display_mode(self) -> None:
        """UT-SR-28.01 (AC-137): A4 applies to ``matches[].text`` and keeps URLs whole."""
        body = "A message with sender headers. Revisa https://evil.example/pay."
        rendered = {}
        for mode in ("neutralize", "keep", "strip"):
            payload = self.run_search(
                ("evil.example",),
                limit=50,
                url_mode=mode,
                subject=("Sender headers",),
            )
            rendered[mode] = self.message(
                payload, prefixed_uid(83304)
            )["matches"][0]["text"]
        self.assertEqual(rendered["neutralize"], body.replace("https", "hxxps"))
        self.assertEqual(rendered["keep"], body)
        self.assertEqual(
            rendered["strip"], "A message with sender headers. Revisa [link omitted]"
        )
        self.assertNotIn("evil.example", rendered["strip"])
        write_config(self.fx.home, DEFAULT_CONFIG + '\n[commands]\nurl_display = "keep"\n')
        argv = [
            "search",
            "--since",
            "1y",
            "--text",
            "evil.example",
            "--matches",
            "--subject",
            "Sender headers",
        ]
        code, payload, stderr = self.run_cli(argv)
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        (message,) = payload["messages"]
        self.assertEqual(message["matches"][0]["text"], body)
        code, payload, stderr = self.run_cli([*argv, "--strip-links"])
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        (message,) = payload["messages"]
        self.assertEqual(message["matches"][0]["text"], rendered["strip"])

    def test_ut_sr_28_02_hidden_content_is_delivered_and_warned(self) -> None:
        """UT-SR-28.02 (AC-137): ``--matches`` counts as body delivery for W_HIDDEN_CONTENT."""
        payload = self.run_search(
            ("Factura",), limit=50, fields=None, subject=("Sheet hidden text",)
        )
        (message,) = payload["messages"]
        self.assertEqual(message["uid"], prefixed_uid(UID_BODY_STYLE_HIDDEN))
        self.assertIn("matches", message)
        self.assertNotIn("snippet", message)
        self.assertIn("W_HIDDEN_CONTENT", self.codes(payload["warnings"]))
        plain = self.run_search(
            ("Factura",), limit=50, fields=None, subject=("Sheet hidden text",),
            include_matches=False,
        )
        self.assertNotIn("W_HIDDEN_CONTENT", self.codes(plain["warnings"]))

    def test_ut_sr_28_03_quoted_urls_emit_link_signals(self) -> None:
        """UT-SR-28.03 (AC-137): raw windows of quoted text feed the A5 counts."""
        self.rewrite_body(2714, html=REPLY_WITH_URL)
        for keep_quoted in (False, True):
            with self.subTest(keep_quoted=keep_quoted):
                payload = self.run_search(
                    ("evil.example",),
                    limit=50,
                    fields=None,
                    keep_quoted=keep_quoted,
                )
                message = self.message(payload, prefixed_uid(2714))
                self.assertEqual(message["matches"][0]["in"], "quoted")
                self.assertIn("W_EXTERNAL_LINKS", self.codes(payload["warnings"]))
        plain = self.run_search(
            ("evil.example",), limit=50, fields=None, include_matches=False
        )
        self.assertNotIn("W_EXTERNAL_LINKS", self.codes(plain["warnings"]))


class MatchesOutputTests(_MatchesCase):
    """UT-SR-28.04, UT-SR-28.05 and UT-SR-28.06 (AC-138, AC-139)."""

    def test_ut_sr_28_04_rows_keep_their_order(self) -> None:
        """UT-SR-28.04 (AC-139): ``matches`` changes no delivered row and no order."""
        plain = self.run_search(("factura",), include_matches=False, limit=50)
        with_matches = self.run_search(("factura",), limit=50)
        self.assertEqual(self.uids(with_matches), self.uids(plain))
        self.assertEqual(with_matches["count"], plain["count"])

    def test_ut_sr_28_05_grouped_rows_carry_matches(self) -> None:
        """UT-SR-28.05 (AC-139): ``groups[].messages[].matches`` with ``--group-by``."""
        payload = self.run_search(("factura",), group_by=("from",), limit=50)
        self.assertGreaterEqual(len(payload["groups"]), 1)
        seen = 0
        for group in payload["groups"]:
            for message in group["messages"]:
                self.assertEqual(list(message)[-1], "matches")
                self.assertIsInstance(message["matches"], list)
                seen += 1
        self.assertGreaterEqual(seen, 1)

    def test_ut_sr_28_06_max_bytes_counts_the_matches(self) -> None:
        """UT-SR-28.06 (AC-139): the budget shrinks with the match objects."""
        plugin = FakePluginBackend(
            rows=[
                _plugin_row(
                    self.fx.now,
                    f"B{index:02d}",
                    minutes_ago=10 + index,
                    body_text="Factura " + "contexto " * 40,
                )
                for index in range(12)
            ]
        )
        scope = ScopeEntry(
            key=f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
            driver=PLUGIN_DRIVER,
            account=PLUGIN_ACCOUNT_LABEL,
        )
        config = dataclasses.replace(self.config, scopes=(scope,))
        options = dict(
            registry=self.plugin_registry(plugin),
            fields=("all",),
            max_bytes=4096,
        )
        filters = search.Filters(
            since=search.parse_relative_time("7d"), text=("factura",), limit=50
        )
        plain = search.run_search(config, filters, include_matches=False, **options)
        with_matches = search.run_search(
            config, filters, include_matches=True, **options
        )
        self.assertTrue(plain["truncated"])
        self.assertTrue(with_matches["truncated"])
        self.assertLess(with_matches["count"], plain["count"])
        self.assertLessEqual(
            len(json.dumps(with_matches, ensure_ascii=False).encode("utf-8")), 4096
        )
        for message in with_matches["messages"]:
            self.assertEqual(list(message)[-1], "matches")
            self.assertEqual(len(message["matches"]), 1)


class MatchesUsageTests(_MatchesCase):
    """UT-SR-29.01 to UT-SR-29.05 (AC-134, AC-138)."""

    def assert_usage_error(self, argv: list[str], home: Path) -> dict:
        """Run one argv, require ``E_USAGE`` (exit 2) and return the error payload."""
        code, payload, stderr = self.run_cli(argv, home=home)
        self.assertEqual(code, 2, f"{argv}: {payload} {stderr}")
        assert payload is not None
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["code"], "E_USAGE")
        return payload

    def test_ut_sr_29_01_matches_requires_a_usage_error_before_the_home(self) -> None:
        """UT-SR-29.01 (AC-138): ``--matches`` without ``--text`` fails before the home."""
        home = self.fx.root / "unused-home"
        self.assert_usage_error(["search", "--since", "1w", "--matches"], home)
        self.assertFalse(home.exists())

    def test_ut_sr_29_02_empty_and_invisible_text_values_count_as_absent(self) -> None:
        """UT-SR-29.02 (AC-138): empty and A2-only values give ``E_USAGE``."""
        home = self.fx.root / "unused-home-2"
        for value in ("", "\u200b", "   "):
            with self.subTest(value=value):
                self.assert_usage_error(
                    ["search", "--since", "1w", "--text", value, "--matches"], home
                )
        self.assertFalse(home.exists())

    def test_ut_sr_29_03_matches_with_count_is_a_usage_error(self) -> None:
        """UT-SR-29.03 (AC-138): ``--matches --count`` is rejected in its own branch."""
        home = self.fx.root / "unused-home-3"
        payload = self.assert_usage_error(
            ["search", "--since", "1w", "--text", "factura", "--matches", "--count"],
            home,
        )
        self.assertIn("--matches", payload["errors"][0])
        self.assertIn("--count", payload["errors"][0])
        self.assertFalse(home.exists())

    def test_ut_sr_29_04_only_search_accepts_matches(self) -> None:
        """UT-SR-29.04 (AC-138): other commands reject ``--matches`` with ``E_USAGE``."""
        home = self.fx.root / "unused-home-4"
        self.assert_usage_error(["new", "--matches"], home)
        self.assert_usage_error(["show", prefixed_uid(2714), "--matches"], home)
        self.assert_usage_error(
            ["attachment", prefixed_uid(2714), "--index", "1", "--matches"], home
        )
        self.assert_usage_error(["mailboxes", "--matches"], home)
        self.assert_usage_error(["doctor", "--matches"], home)
        self.assertFalse(home.exists())

    def test_ut_sr_29_05_matches_is_not_a_fields_value(self) -> None:
        """UT-SR-29.05 (AC-138): ``--fields match|matches`` is ``E_USAGE``."""
        home = self.fx.root / "unused-home-5"
        for value in ("match", "matches"):
            with self.subTest(value=value):
                self.assert_usage_error(
                    ["search", "--since", "1y", "--text", "factura", "--fields", value],
                    home,
                )
        self.assertFalse(home.exists())


class MatchesHelpTests(_MatchesCase):
    """UT-SR-29.06 and UT-SR-29.07 (AC-139)."""

    HELP_TEXT = (
        "include a context snippet and hit count for each --text match "
        "(requires --text; not valid with --count)"
    )

    def test_ut_sr_29_06_fields_all_does_not_include_matches(self) -> None:
        """UT-SR-29.06 (AC-139): ``--fields all`` keeps ``matches`` out without the flag."""
        code, payload, stderr = self.run_cli(
            ["search", "--since", "1y", "--fields", "all"]
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        self.assertGreaterEqual(len(payload["messages"]), 1)
        for message in payload["messages"]:
            self.assertNotIn("matches", message)
        code, payload, stderr = self.run_cli(
            [
                "search",
                "--since",
                "1y",
                "--fields",
                "all",
                "--text",
                "factura",
                "--matches",
            ]
        )
        self.assertEqual(code, 0, f"{payload} {stderr}")
        assert payload is not None
        for message in payload["messages"]:
            self.assertEqual(list(message)[-1], "matches")

    def test_ut_sr_29_07_search_help_documents_matches(self) -> None:
        """UT-SR-29.07 (AC-139): ``search --help`` carries the flag, its literal and an example."""
        code, raw = self.help_text(["search", "--help"])
        self.assertEqual(code, 0)
        text = " ".join(raw.split())
        self.assertIn("--matches", text)
        self.assertIn(self.HELP_TEXT, text)
        self.assertIn("--text", text)
        self.assertIn("show per row", text)


def _plugin_row(
    now: object,
    native_id: str,
    *,
    minutes_ago: float,
    body_text: str,
    subject: str | None = None,
    **extra: object,
) -> dict:
    """One ``query`` row of the plugin double with a body and a fixed date."""
    date = int((now - timedelta(minutes=minutes_ago)).timestamp())
    row = {
        "uid": native_id,
        "native_order_key": native_id,
        "global_message_id": 0,
        "subject": subject or f"Plugin {native_id}",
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
