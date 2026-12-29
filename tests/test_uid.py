"""UT-UID-01: prefixed uid format, parsing and stable path identifier (AC-05/RF-38).

Pure module tests: ``mailquery.uid`` must validate before any home/config/store
work (PRD §6.5 RF-38, §12.11 row 2, §20 AC-05).
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import timedelta
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import uid as uid_mod
from mailquery.backends.registry import BackendRegistry
from mailquery.errors import MailqueryError
from mailquery.native_ids import PluginNativeIds
from mailquery.output import iso_timestamp
from mailquery.uid import (
    DRIVER_PATTERN,
    NATIVE_ID_PATTERN,
    ParsedUid,
    format_uid,
    is_valid_driver,
    is_valid_native_id,
    parse_uid,
    split_uid,
    stable_identifier,
)
from tests.fixtures.make_fixtures import prefixed_uid
from tests.fixtures.plugin_harness import apple_mail_entry, outlook_entry
from tests.show_helpers import shown_message


def _assert_error(testcase: unittest.TestCase, expected_code: str, call) -> MailqueryError:
    with testcase.assertRaises(MailqueryError) as context:
        call()
    testcase.assertEqual(context.exception.code, expected_code)
    return context.exception


class UidFormatTests(unittest.TestCase):
    def test_ut_uid_01_01_prefixed_uid_splits_driver_and_native_id(self) -> None:
        """UT-UID-01.01: apple_mail:83143 and outlook:ABC123 split at the first colon."""
        apple = parse_uid("apple_mail:83143")
        self.assertIsInstance(apple, ParsedUid)
        self.assertEqual(apple.driver, "apple_mail")
        self.assertEqual(apple.native_id, "83143")
        self.assertEqual(apple.uid, "apple_mail:83143")
        self.assertIsInstance(apple.uid, str)
        outlook = parse_uid("outlook:ABC123")
        self.assertEqual((outlook.driver, outlook.native_id), ("outlook", "ABC123"))
        self.assertEqual(outlook.uid, "outlook:ABC123")
        self.assertEqual(format_uid("apple_mail", "83143"), "apple_mail:83143")
        self.assertEqual(format_uid("outlook", "ABC123"), "outlook:ABC123")

    def test_ut_uid_01_02_native_id_charset_and_first_colon_split(self) -> None:
        """UT-UID-01.02: ``[A-Za-z0-9._=-]``; dot interior ok, leading dot and ``..`` rejected."""
        accepted = [
            "a.b",
            "ABC123",
            "a_b-c=d.e",
            "0",
            "x" * 1024,
        ]
        for value in accepted:
            with self.subTest(value=value):
                self.assertTrue(is_valid_native_id(value), value)
                self.assertIsNotNone(NATIVE_ID_PATTERN.fullmatch(value))
        for value in (".a", "a..b", "a:b", "a/b", "a b", ""):
            with self.subTest(value=value):
                self.assertFalse(is_valid_native_id(value), value)
        # Split at the first ':' only: "a:b:c" hands "b:c" to the plugin, invalid by charset.
        self.assertEqual(split_uid("a:b:c"), ("a", "b:c"))
        self.assertEqual(split_uid("apple_mail:83143"), ("apple_mail", "83143"))
        _assert_error(self, "E_USAGE", lambda: parse_uid("a:b:c"))

    def test_ut_uid_01_03_invalid_driver_is_usage_and_unknown_driver_is_driver_unknown(self) -> None:
        """UT-UID-01.03: bad driver syntax ⇒ E_USAGE; valid but not installed ⇒ E_DRIVER_UNKNOWN."""
        self.assertTrue(is_valid_driver("apple_mail"))
        self.assertIsNotNone(DRIVER_PATTERN.fullmatch("a" * 64))
        for driver in ("", "Apple_Mail", "apple-mail", "a" * 65, "apple mail"):
            with self.subTest(driver=driver):
                _assert_error(self, "E_USAGE", lambda: parse_uid(f"{driver}:1"))
                _assert_error(self, "E_USAGE", lambda: format_uid(driver, "1"))
        error = _assert_error(
            self,
            "E_DRIVER_UNKNOWN",
            lambda: parse_uid("graph:1", is_installed=lambda name: name != "graph"),
        )
        self.assertIn("graph", error.message)
        self.assertEqual(parse_uid("graph:1", is_installed=lambda name: True).driver, "graph")

    def test_ut_uid_01_04_invalid_native_id_is_usage(self) -> None:
        """UT-UID-01.04: ``/``, space, ``:``, >1024, leading dot, ``..`` or empty ⇒ E_USAGE."""
        for native in ("a/b", "a b", "a:b", "x" * 1025, ".a", "a..b", "", "."):
            with self.subTest(native=native):
                _assert_error(self, "E_USAGE", lambda: parse_uid(f"apple_mail:{native}"))

    def test_ut_uid_01_05_unprefixed_uid_is_usage_without_platform_inference(self) -> None:
        """UT-UID-01.05: a bare native id (integer or short id) ⇒ E_USAGE on any platform."""
        for text in ("83143", "k3f9q2m7xa"):
            with self.subTest(text=text):
                _assert_error(self, "E_USAGE", lambda: parse_uid(text))

    def test_ut_uid_01_06_invalid_uid_is_validated_before_home_config_and_store(self) -> None:
        """UT-UID-01.06: no home creation, config read, store open, state or cache write."""
        with tempfile.TemporaryDirectory(prefix="mailquery-uid-") as tmp:
            fake_home = Path(tmp) / ".mailquery"
            stdout = io.StringIO()
            with (
                mock.patch.object(cli_mod, "ensure_app_home", side_effect=AssertionError),
                mock.patch.object(cli_mod, "load_config", side_effect=AssertionError),
                mock.patch.dict(os.environ, {"HOME": tmp, "USERPROFILE": tmp}),
                redirect_stdout(stdout),
                redirect_stderr(io.StringIO()),
            ):
                code = cli_mod.main(["show", "bad uid"], home=fake_home)
            self.assertEqual(code, 2)
            self.assertFalse(fake_home.exists())
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["code"], "E_USAGE")
            _assert_error(
                self, "E_USAGE", lambda: parse_uid("apple_mail:.a")
            )
            self.assertFalse(fake_home.exists())
            self.assertFalse((Path(tmp) / ".mailquery").exists())

    def test_ut_uid_01_07_stable_identifier_is_sha256_prefix(self) -> None:
        """UT-UID-01.07: 32 lowercase hex = first 32 chars of SHA-256(uid UTF-8), deterministic."""
        value = "apple_mail:83143"
        expected = hashlib.sha256(value.encode("utf-8")).hexdigest()[:32]
        self.assertEqual(stable_identifier(value), expected)
        self.assertEqual(len(stable_identifier(value)), 32)
        self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{32}", stable_identifier(value)))
        self.assertEqual(stable_identifier(value), stable_identifier(value))
        self.assertNotEqual(stable_identifier(value), stable_identifier("apple_mail:83144"))
        self.assertEqual(uid_mod.stable_identifier("outlook:ABC123"), stable_identifier("outlook:ABC123"))
        with self.assertRaises(MailqueryError):
            stable_identifier("")


# --------------------------------------------------------------------------- #
# UT-UID-02: prefixed uid in commands (AC-05)
# --------------------------------------------------------------------------- #


def _registry(*entry_points):
    return BackendRegistry(entry_points=list(entry_points))


def _run_cli(argv, *, home, registry=None):
    stdout, stderr = io.StringIO(), io.StringIO()
    patch = (
        mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry)
        if registry is not None
        else contextlib.nullcontext()
    )
    with patch, redirect_stdout(stdout), redirect_stderr(stderr):
        code = cli_mod.main(list(argv), home=home)
    text = stdout.getvalue()
    return code, (json.loads(text) if text else None), stderr.getvalue()


class CommandUidTests(unittest.TestCase):
    """UT-UID-02: commands emit prefixed uids and accept the legacy native uid."""

    def _fixture(self):
        from tests.fixtures.make_fixtures import build_store, write_config

        fx = build_store()
        self.addCleanup(fx.cleanup)
        write_config(fx.home)
        return fx

    def _saved_cursor(self, fx) -> int:
        from tests.fixtures.make_fixtures import write_state

        moment = int((fx.now - timedelta(hours=2)).timestamp())
        write_state(
            fx.home,
            {
                "schema": 3,
                "updated_at": "",
                "last_run": None,
                "cursors": {
                    "apple_mail": {
                        "last_date_received": moment,
                        "last_uid": prefixed_uid(1),
                        "lookback_seconds": 600,
                        "emitted_uids": [],
                        "updated_at": "",
                    }
                },
            },
        )
        return moment

    def test_ut_uid_02_01_commands_emit_prefixed_uids_and_cursor(self) -> None:
        """UT-UID-02.01: search/new/show emit uid strings with the native driver prefix."""
        from tests.fixtures.make_fixtures import prefixed_uid

        fx = self._fixture()
        code, payload, _ = _run_cli(
            ["search", "--since", "1y"], home=fx.home, registry=_registry(apple_mail_entry(fx))
        )
        self.assertEqual(code, 0)
        self.assertTrue(payload["messages"])
        for message in payload["messages"]:
            self.assertIsInstance(message["uid"], str)
            self.assertTrue(message["uid"].startswith("apple_mail:"))
        self.assertIn(prefixed_uid(2714), [m["uid"] for m in payload["messages"]])

        registry = _registry(apple_mail_entry(fx))
        code, payload, _ = _run_cli(["show", prefixed_uid(2714)], home=fx.home, registry=registry)
        self.assertEqual(code, 0)
        self.assertEqual(shown_message(payload)["uid"], prefixed_uid(2714))

        # First run: no previous cursor, current prefixed.
        code, payload, _ = _run_cli(["new"], home=fx.home, registry=registry)
        self.assertEqual(code, 0)
        self.assertIsNone(payload["cursors"]["apple_mail"]["previous"])
        self.assertIsInstance(payload["cursors"]["apple_mail"]["current"], str)
        for message in payload["messages"]:
            self.assertTrue(message["uid"].startswith("apple_mail:"))

        # A saved schema-3 cursor is reported as previous/current timestamps.
        fx2 = self._fixture()
        moment = self._saved_cursor(fx2)
        code, payload, _ = _run_cli(
            ["new", "--peek"], home=fx2.home, registry=_registry(apple_mail_entry(fx2))
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["cursors"]["apple_mail"]["previous"], iso_timestamp(moment))
        self.assertIsInstance(payload["cursors"]["apple_mail"]["current"], str)

    def test_ut_uid_02_02_order_uses_native_order_key(self) -> None:
        """UT-UID-02.02: the total order uses the driver's native_order_key, not the uid text."""
        from mailquery import search

        class _Numeric:
            driver = "apple_mail"
            native_order = "numeric"

        class _Text:
            driver = "outlook"
            native_order = "text"

        rows = [
            {"date_received": 100, "native_order_key": "10", "uid": "apple_mail:2"},
            {"date_received": 100, "native_order_key": "2", "uid": "apple_mail:10"},
        ]
        self.assertEqual(search._native_order_key(_Numeric(), rows[0]), 10)
        self.assertEqual(search._native_order_key(_Text(), rows[0]), "10")
        self.assertEqual(
            [row["native_order_key"] for row in search._ordered(rows, _Numeric(), descending=True)],
            ["10", "2"],
        )
        self.assertEqual(
            [row["native_order_key"] for row in search._ordered(rows, _Text(), descending=True)],
            ["2", "10"],
        )

        # With the real fixture the numeric order is the 2.0.1 order.
        from tests.fixtures.make_fixtures import prefixed_uid

        fx = self._fixture()
        code, payload, _ = _run_cli(
            ["search", "--since", "1y", "--limit", "4"],
            home=fx.home,
            registry=_registry(apple_mail_entry(fx)),
        )
        self.assertEqual(code, 0)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [prefixed_uid(83170), prefixed_uid(83160), prefixed_uid(83150), prefixed_uid(83143)],
        )

    def test_ut_uid_02_03_outlook_native_id_resolves_only_with_the_driver_prefix(self) -> None:
        """UT-UID-02.03: a bare native id ⇒ E_USAGE; ``show outlook:<part>`` returns the uid."""
        fx = self._fixture()
        code, payload, _ = _run_cli(
            ["show", "83143"], home=fx.home, registry=_registry(apple_mail_entry(fx))
        )
        self.assertEqual(code, 2)
        self.assertEqual(payload["code"], "E_USAGE")

        from tests.fakes import outlook as fake_outlook
        from tests.fixtures.make_fixtures import write_config

        fake = fake_outlook.FakeOutlook.default()
        with tempfile.TemporaryDirectory(prefix="mailquery-uid-ol-") as tmp:
            home = Path(tmp) / "home"
            write_config(home, '[scope."outlook:ana.perez@example.com"]\n')
            entry_id = fake.item("normal").entry_id
            cache = PluginNativeIds(home, "outlook")
            try:
                part = cache.assign([entry_id])[entry_id]
                cache.register([entry_id])
            finally:
                cache.close()
            registry = _registry(outlook_entry(home, fake))
            code, payload, _ = _run_cli(["show", part], home=home, registry=registry)
            self.assertEqual(code, 2)
            self.assertEqual(payload["code"], "E_USAGE")
            code, payload, _ = _run_cli(["show", f"outlook:{part}"], home=home, registry=registry)
        self.assertEqual(code, 0)
        self.assertEqual(shown_message(payload)["uid"], prefixed_uid(part, "outlook"))

    def test_ut_uid_02_04_malformed_and_unknown_uid_fail_before_home(self) -> None:
        """UT-UID-02.04: malformed ⇒ E_USAGE; unknown driver ⇒ E_DRIVER_UNKNOWN; no home."""
        with tempfile.TemporaryDirectory(prefix="mailquery-uid-") as tmp:
            missing_home = Path(tmp) / "home"
            registry = _registry()
            for uid in ("apple_mail:a/b", "outlook:" + "A" * 1025, "apple_mail:.hidden"):
                with self.subTest(uid=uid[:30]):
                    code, payload, _ = _run_cli(
                        ["show", uid], home=missing_home, registry=registry
                    )
                    self.assertEqual(code, 2)
                    self.assertEqual(payload["code"], "E_USAGE")
                    self.assertFalse(missing_home.exists())
            code, payload, _ = _run_cli(["show", "graph:1"], home=missing_home, registry=registry)
            self.assertEqual(code, 2)
            self.assertEqual(payload["code"], "E_DRIVER_UNKNOWN")
            self.assertFalse(missing_home.exists())

    def test_ut_uid_02_05_installed_driver_not_declared_is_out_of_scope(self) -> None:
        """UT-UID-02.05: an installed but undeclared driver ⇒ E_ACCOUNT_NOT_IN_SCOPE without importing it."""
        from tests.fakes.plugin import FakeEntryPoint, plugin_class

        fx = self._fixture()
        outlook_ep = FakeEntryPoint("outlook", plugin=plugin_class(driver="outlook"))
        apple_ep = apple_mail_entry(fx)
        registry = _registry(apple_ep, outlook_ep)
        code, payload, _ = _run_cli(["show", "outlook:ABC123"], home=fx.home, registry=registry)
        self.assertEqual(code, 2)
        self.assertEqual(payload["code"], "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertIn("config.toml", payload["hint"])
        self.assertEqual(outlook_ep.load_calls, 0)
        self.assertEqual(apple_ep.load_calls, 0)

    def test_ut_uid_02_06_read_only_commands_do_not_rewrite_state(self) -> None:
        """UT-UID-02.06: search/show/mailboxes/doctor leave a schema-3 state.json untouched."""
        from tests.fixtures.make_fixtures import write_config

        fx = self._fixture()
        write_config(fx.home)
        self._saved_cursor(fx)
        path = fx.home / "state.json"
        before = path.read_bytes()
        registry = _registry(apple_mail_entry(fx))
        commands = (
            ("search", "--since", "1y"),
            ("show", prefixed_uid(2714)),
            ("mailboxes",),
            ("doctor", "--json"),
        )
        for argv in commands:
            with self.subTest(argv=argv):
                code, payload, stderr = _run_cli(argv, home=fx.home, registry=registry)
                self.assertEqual(code, 0, stderr)
                self.assertEqual(path.read_bytes(), before)



# --------------------------------------------------------------------------- #
# UT-UID-03: Apple Mail does not use the native id cache
# --------------------------------------------------------------------------- #


class AppleMailWithoutNativeIdCacheTests(unittest.TestCase):
    """UT-UID-03: with only apple_mail, no native id cache is created."""

    def test_ut_uid_03_01_apple_mail_keeps_its_uid_and_writes_no_cache(self) -> None:
        """UT-UID-03.01: the uid stays apple_mail:<n>; search, new, show and attachment create no cache."""
        import io

        from tests.fixtures.make_fixtures import build_store, prefixed_uid, write_config

        fx = build_store()
        self.addCleanup(fx.cleanup)
        write_config(fx.home)

        def run(argv):
            stdout = io.StringIO()
            registry = _registry(apple_mail_entry(fx))
            with (
                mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
                redirect_stdout(stdout),
                redirect_stderr(io.StringIO()),
            ):
                code = cli_mod.main(list(argv), home=fx.home)
            self.assertEqual(code, 0, stdout.getvalue())
            return json.loads(stdout.getvalue())

        searched = run(["search", "--since", "1y", "--limit", "20", "--fields", "all"])
        self.assertTrue(searched["messages"])
        self.assertEqual(searched["messages"][0]["uid"], prefixed_uid(83170))
        emitted = run(["new", "--peek", "--fields", "all"])
        self.assertTrue(emitted["messages"])
        for message in emitted["messages"]:
            self.assertRegex(message["uid"], r"^apple_mail:[0-9]+$")
        shown = run(["show", prefixed_uid(2714)])
        self.assertEqual(shown_message(shown)["uid"], prefixed_uid(2714))
        extracted = run(["attachment", prefixed_uid(2714), "--index", "1"])
        self.assertEqual(extracted["uid"], prefixed_uid(2714))
        self.assertFalse((fx.home / "db").exists())
        self.assertFalse((fx.home / "db" / "cache.db").exists())


# --------------------------------------------------------------------------- #
# UT-UID-05: the native part is validated before the home exists
# --------------------------------------------------------------------------- #


class NativeUidValidationTests(unittest.TestCase):
    """UT-UID-05: ``parse_native_id`` runs before store or cache creation."""

    @staticmethod
    def _entry(parser):
        from tests.fakes.plugin import FakeEntryPoint, plugin_class

        return FakeEntryPoint(
            "apple_mail",
            plugin=plugin_class(driver="apple_mail", parse_native_id=staticmethod(parser)),
        )

    def _run(self, argv, parser):
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-uid5-")
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name) / ".mailquery"
        home.mkdir(parents=True, exist_ok=True)
        (home / "config.toml").write_text(
            '[scope."apple_mail:work"]\n', encoding="utf-8"
        )
        code, payload, _stderr = _run_cli(argv, home=home, registry=_registry(self._entry(parser)))
        return home, code, payload

    @staticmethod
    def _untouched(home: Path) -> bool:
        """Only the pre-existing ``config.toml`` lives under the home."""
        return sorted(path.name for path in home.iterdir()) == ["config.toml"]

    @staticmethod
    def _message(payload: dict) -> str:
        line = str(payload["errors"][0])
        return line.split("]: ", 1)[1] if "]: " in line else line

    def test_ut_uid_05_01_invalid_native_part_is_usage_before_home(self) -> None:
        """UT-UID-05.01: invalid_uid/not_found reasons ⇒ E_USAGE with the plugin hint, no store."""
        from mailquery.plugins import PluginError, Reason

        cases = (
            (Reason.INVALID_UID, "Apple Mail uids are integers", "expected an integer"),
            (Reason.NOT_FOUND, "run search to find the uid", "message was not found"),
        )
        for reason, hint, detail in cases:
            def reject(native_id, reason=reason, hint=hint, detail=detail):
                raise PluginError(reason, hint=hint, detail=detail)

            for command, extra in (("show", ()), ("attachment", ("--index", "1"))):
                with self.subTest(reason=reason.value, command=command):
                    home, code, payload = self._run(
                        [command, "apple_mail:abc", *extra], reject
                    )
                    self.assertEqual(code, 2)
                    self.assertEqual(payload["code"], "E_USAGE")
                    self.assertEqual(
                        self._message(payload),
                        f"invalid uid part 'abc': {detail}",
                    )
                    self.assertEqual(payload["hint"], hint)
                    self.assertTrue(self._untouched(home))

    def test_ut_uid_05_02_other_parser_failure_is_plugin_failed_before_home(self) -> None:
        """UT-UID-05.02: another parser reason or failure ⇒ E_PLUGIN_FAILED (exit 3), no store."""
        from mailquery.plugins import PluginError, Reason

        def busy(native_id):
            raise PluginError(Reason.BUSY, hint="retry later", detail="busy")

        def crash(native_id):
            raise RuntimeError("boom")

        for parser in (busy, crash):
            with self.subTest(parser=parser.__name__):
                home, code, payload = self._run(["show", "apple_mail:2714"], parser)
                self.assertEqual(code, 3)
                self.assertEqual(payload["code"], "E_PLUGIN_FAILED")
                self.assertTrue(self._untouched(home))



if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
