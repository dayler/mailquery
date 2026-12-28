"""Tests for prefixed uids, schema-3 state and platform-backed logging.

Covers UT-UID-04 (every uid requires ``<driver>:``; unprefixed values fail with
``E_USAGE``) and UT-ST-09 (``state.json`` schema 3 with independent per-driver
cursors, ring of 1.000 per driver, preservation of undeclared drivers and
``E_STATE_CORRUPT`` for any other schema), plus private permissions and the
run-id reset of ``logging_setup`` through ``mailquery._platform``. Requirements
RF-112, RF-115, AC-179 and AC-185.
"""

from __future__ import annotations

import errno
import json
import logging
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable
from unittest import mock

from mailquery import _platform, logging_setup, state as state_module, uid as uid_module
from mailquery.errors import MailqueryError
from mailquery.state import (
    MAX_EMITTED_UIDS,
    STATE_SCHEMA,
    AppState,
    Cursor,
    EmittedUid,
    LastRun,
    RunLock,
    StateLoadInfo,
    StateStore,
)

_SOURCE_ROOT = Path(__file__).resolve().parent.parent / "src" / "mailquery"
_UPDATED = "2026-01-01T00:00:00Z"


def _error(action: Callable[[], Any]) -> MailqueryError:
    try:
        action()
    except MailqueryError as exc:
        return exc
    raise AssertionError("expected MailqueryError")


def _entry(date: int, driver: str, native: str, key: int | str | None = None) -> EmittedUid:
    return EmittedUid(
        date_received=date,
        driver=driver,
        native_order_key=native if key is None else key,
        uid=f"{driver}:{native}",
    )


def _valid_cursor(
    date: int = 100,
    driver: str = "apple_mail",
    native: str = "1",
    **overrides: object,
) -> dict:
    body: dict[str, object] = {
        "last_date_received": date,
        "last_uid": f"{driver}:{native}",
        "emitted_uids": [f"{driver}:{native}"],
        "lookback_seconds": 600,
        "updated_at": _UPDATED,
    }
    body.update(overrides)
    return body


def _payload(cursors: dict | None = None, **extra: object) -> dict:
    body: dict[str, object] = {
        "schema": 3,
        "updated_at": _UPDATED,
        "last_run": {"command": "new", "at": _UPDATED},
        "cursors": cursors or {},
    }
    body.update(extra)
    return body


def _write_state(home: Path, payload: object) -> Path:
    home.mkdir(parents=True, exist_ok=True)
    path = home / "state.json"
    text = payload if isinstance(payload, str) else json.dumps(payload)
    path.write_text(text, encoding="utf-8")
    return path


class UidPrefixTests(unittest.TestCase):
    """UT-UID-04: every uid is ``<driver>:<native_id>`` and unprefixed values fail."""

    def test_ut_uid_04_01_unprefixed_uid_is_rejected_with_e_usage(self) -> None:
        for value in ("83143", "ABC123", "", "plain-value"):
            with self.subTest(value=value):
                error = _error(lambda value=value: uid_module.parse_uid(value))
                self.assertEqual(error.code, "E_USAGE")
                self.assertEqual(error.exit_code, 2)
                self.assertIn("expected '<driver>:<native_id>'", error.message)
                self.assertIn("<driver>:<native_id>", error.hint)
                split_error = _error(lambda value=value: uid_module.split_uid(value))
                self.assertEqual(split_error.code, "E_USAGE")
                self.assertEqual(split_error.exit_code, 2)

    def test_ut_uid_04_02_non_string_uid_is_rejected_with_e_usage(self) -> None:
        for value in (None, 83143, ["apple_mail:1"]):
            with self.subTest(value=value):
                error = _error(lambda value=value: uid_module.parse_uid(value))
                self.assertEqual(error.code, "E_USAGE")
                self.assertIn("expected a string", error.message)
                self.assertEqual(
                    _error(lambda value=value: uid_module.split_uid(value)).code, "E_USAGE"
                )

    def test_ut_uid_04_03_any_valid_prefixed_uid_is_accepted(self) -> None:
        cases = {
            "apple_mail:83143": ("apple_mail", "83143"),
            "outlook:0000ABC": ("outlook", "0000ABC"),
            "graph:msg-1_2.3=4": ("graph", "msg-1_2.3=4"),
            "d1:1": ("d1", "1"),
            "custom_driver:abc": ("custom_driver", "abc"),
            "a" * 64 + ":x": ("a" * 64, "x"),
        }
        for text, (driver, native_id) in cases.items():
            with self.subTest(text=text):
                parsed = uid_module.parse_uid(text)
                self.assertEqual((parsed.driver, parsed.native_id), (driver, native_id))
                self.assertEqual(parsed.uid, text)
                self.assertEqual(uid_module.format_uid(driver, native_id), text)

    def test_ut_uid_04_04_installed_driver_check_raises_e_driver_unknown(self) -> None:
        parsed = uid_module.parse_uid("graph:1", is_installed=lambda name: True)
        self.assertEqual(parsed.uid, "graph:1")
        error = _error(
            lambda: uid_module.parse_uid("graph:1", is_installed=lambda name: False)
        )
        self.assertEqual(error.code, "E_DRIVER_UNKNOWN")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("unknown driver 'graph'", error.message)

    def test_ut_uid_04_05_invalid_driver_or_native_id_is_e_usage(self) -> None:
        invalid = (
            "Graph:1",
            "graph-1:1",
            "_bad?:1",
            ":1",
            "a" * 65 + ":1",
            "graph:",
            "graph:.a",
            "graph:a..b",
            "graph:a b",
            "graph:a:b",
            "graph:" + "1" * 1025,
        )
        for text in invalid:
            with self.subTest(text=text[:20]):
                error = _error(lambda text=text: uid_module.parse_uid(text))
                self.assertEqual(error.code, "E_USAGE")
                self.assertEqual(error.exit_code, 2)

    def test_ut_uid_04_06_helpers_validate_parts_and_drop_native_driver(self) -> None:
        self.assertEqual(uid_module.split_uid("a:b:c"), ("a", "b:c"))
        self.assertTrue(uid_module.is_valid_driver("graph_1"))
        self.assertFalse(uid_module.is_valid_driver("Graph"))
        self.assertFalse(uid_module.is_valid_driver(1))
        self.assertTrue(uid_module.is_valid_native_id("a-b_c.d=e"))
        self.assertFalse(uid_module.is_valid_native_id(1))
        self.assertFalse(uid_module.is_valid_native_id(None))
        self.assertFalse(uid_module.is_valid_native_id("a..b"))
        self.assertFalse(uid_module.is_valid_native_id("a/b"))
        self.assertEqual(uid_module.driver_unknown("graph").code, "E_DRIVER_UNKNOWN")
        self.assertEqual(
            _error(lambda: uid_module.format_uid("Bad", "1")).code, "E_USAGE"
        )
        self.assertEqual(
            _error(lambda: uid_module.format_uid("graph", ".1")).code, "E_USAGE"
        )
        digest = uid_module.stable_identifier("graph:1")
        self.assertEqual(len(digest), 32)
        self.assertEqual(digest, uid_module.stable_identifier("graph:1"))
        self.assertNotEqual(digest, uid_module.stable_identifier("graph:2"))
        self.assertEqual(
            _error(lambda: uid_module.stable_identifier("")).code, "E_USAGE"
        )
        self.assertEqual(
            _error(lambda: uid_module.stable_identifier(None)).code, "E_USAGE"
        )
        self.assertFalse(hasattr(uid_module, "platform_native_driver"))
        self.assertNotIn("platform_native_driver", uid_module.__all__)
        source = (_SOURCE_ROOT / "uid.py").read_text(encoding="utf-8")
        for token in ("apple_mail", "outlook", "native_driver", "sys.platform"):
            self.assertNotIn(token, source)


class StateV3SchemaTests(unittest.TestCase):
    """UT-ST-09: schema 3, per-driver cursors and rejection of other schemas."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-state-v3-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.store = StateStore(self.home)

    def test_ut_st_09_01_missing_state_returns_defaults(self) -> None:
        self.assertEqual(self.store.path, self.home / "state.json")
        self.assertEqual(self.store.home, self.home)
        state = self.store.load()
        self.assertEqual(state, AppState())
        self.assertEqual(state.schema, STATE_SCHEMA)
        self.assertEqual(STATE_SCHEMA, 3)
        self.assertEqual(state.cursors, {})
        self.assertIsNone(state.last_run)
        self.assertEqual(state.updated_at, "")
        self.assertFalse(self.home.exists())
        self.assertEqual(self.store.load_info, StateLoadInfo())
        self.assertFalse(self.store.load_info.exists)
        self.assertIsNone(self.store.load_info.persisted_schema)

    def test_ut_st_09_02_save_and_load_schema_3_cursors(self) -> None:
        state = AppState(
            updated_at="2026-11-02T02:15:00-04:00",
            last_run=LastRun(command="new", at="2026-11-02T02:15:00-04:00"),
            cursors={
                "apple_mail": Cursor(
                    last_date_received=1793573649,
                    last_uid="apple_mail:83143",
                    lookback_seconds=900,
                    emitted_uids=("apple_mail:83135", "apple_mail:83143"),
                    updated_at="2026-11-02T02:15:00-04:00",
                ),
                "outlook": Cursor(
                    last_date_received=1793573600,
                    last_uid="outlook:ABC",
                    emitted_uids=("outlook:ABC",),
                    updated_at="2026-11-02T02:10:00-04:00",
                ),
            },
        )
        self.store.save(state)
        self.assertEqual(self.store.load(), state)
        payload = json.loads(self.store.path.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema"], 3)
        self.assertEqual(payload["updated_at"], state.updated_at)
        self.assertEqual(payload["last_run"], {"command": "new", "at": state.updated_at})
        self.assertEqual(sorted(payload["cursors"]), ["apple_mail", "outlook"])
        self.assertEqual(
            payload["cursors"]["apple_mail"],
            {
                "last_date_received": 1793573649,
                "last_uid": "apple_mail:83143",
                "emitted_uids": ["apple_mail:83135", "apple_mail:83143"],
                "lookback_seconds": 900,
                "updated_at": "2026-11-02T02:15:00-04:00",
            },
        )
        self.assertTrue(self.store.load_info.exists)
        self.assertEqual(self.store.load_info.persisted_schema, 3)

    def test_ut_st_09_03_undeclared_driver_cursors_are_preserved(self) -> None:
        removed = _valid_cursor(
            date=50, driver="removed_driver", native="42", lookback_seconds=120
        )
        kept = _valid_cursor(date=100, driver="apple_mail", native="1")
        _write_state(self.home, _payload({"removed_driver": removed, "apple_mail": kept}))
        state = self.store.load()
        self.assertEqual(
            state.cursors["removed_driver"],
            Cursor(
                last_date_received=50,
                last_uid="removed_driver:42",
                lookback_seconds=120,
                emitted_uids=("removed_driver:42",),
                updated_at=_UPDATED,
            ),
        )
        self.store.save(state)
        self.assertEqual(self.store.load(), state)

    def test_ut_st_09_04_record_new_advances_only_healthy_drivers(self) -> None:
        state = AppState(
            cursors={
                "apple_mail": Cursor(100, "apple_mail:1", 600, ("apple_mail:1",), "t0"),
                "outlook": Cursor(50, "outlook:ABC", 300, ("outlook:ABC",), "t0"),
            }
        )
        entries = [
            _entry(120, "apple_mail", "3", key=3),
            _entry(110, "apple_mail", "2", key=2),
        ]
        new_state = self.store.record_new(state, entries, 900, drivers=["apple_mail"])
        self.assertEqual(sorted(new_state.cursors), ["apple_mail", "outlook"])
        self.assertEqual(new_state.cursors["outlook"], state.cursors["outlook"])
        apple = new_state.cursors["apple_mail"]
        self.assertEqual(apple.last_date_received, 120)
        self.assertEqual(apple.last_uid, "apple_mail:3")
        self.assertEqual(apple.lookback_seconds, 900)
        self.assertEqual(
            apple.emitted_uids, ("apple_mail:1", "apple_mail:2", "apple_mail:3")
        )
        self.assertEqual(apple.updated_at, new_state.updated_at)
        self.assertEqual(new_state.updated_at, new_state.last_run.at)
        self.assertEqual(new_state.last_run.command, "new")
        self.assertNotEqual(new_state.updated_at, "")
        self.assertEqual(state.cursors["apple_mail"].last_uid, "apple_mail:1")

    def test_ut_st_09_05_healthy_driver_without_emissions_keeps_watermark(self) -> None:
        state = AppState(
            cursors={"apple_mail": Cursor(100, "apple_mail:1", 600, ("apple_mail:1",), "t0")}
        )
        new_state = self.store.record_new(
            state, [], 1200, drivers=["apple_mail", "outlook"]
        )
        apple = new_state.cursors["apple_mail"]
        self.assertEqual((apple.last_date_received, apple.last_uid), (100, "apple_mail:1"))
        self.assertEqual(apple.emitted_uids, ("apple_mail:1",))
        self.assertEqual(apple.lookback_seconds, 1200)
        self.assertNotEqual(apple.updated_at, "t0")
        self.assertNotIn("outlook", new_state.cursors)

    def test_ut_st_09_06_record_new_groups_by_driver_and_sorts_entries(self) -> None:
        entries = [
            _entry(200, "outlook", "B", key="B"),
            _entry(150, "apple_mail", "2", key=2),
            _entry(200, "apple_mail", "1", key=1),
            _entry(200, "apple_mail", "3", key=3),
        ]
        state = self.store.record_new(AppState(), entries, 600, command="peek")
        self.assertEqual(sorted(state.cursors), ["apple_mail", "outlook"])
        apple = state.cursors["apple_mail"]
        self.assertEqual(apple.last_uid, "apple_mail:3")
        self.assertEqual(
            apple.emitted_uids, ("apple_mail:2", "apple_mail:1", "apple_mail:3")
        )
        outlook = state.cursors["outlook"]
        self.assertEqual(outlook.last_uid, "outlook:B")
        self.assertEqual(outlook.emitted_uids, ("outlook:B",))
        self.assertEqual(state.last_run.command, "peek")

    def test_ut_st_09_07_record_new_with_drivers_outside_the_emitted_set(self) -> None:
        entries = [_entry(10, "outlook", "X", key="X")]
        state = self.store.record_new(AppState(), entries, 600, drivers=["apple_mail"])
        self.assertEqual(sorted(state.cursors), ["outlook"])
        self.assertEqual(state.cursors["outlook"].last_uid, "outlook:X")

    def test_ut_st_09_08_cursor_only_moves_forward(self) -> None:
        state = AppState(
            cursors={"apple_mail": Cursor(200, "apple_mail:5", 600, ("apple_mail:5",), "t0")}
        )
        older = self.store.record_new(
            state, [_entry(100, "apple_mail", "1", key=1)], 600, drivers=["apple_mail"]
        )
        cursor = older.cursors["apple_mail"]
        self.assertEqual((cursor.last_date_received, cursor.last_uid), (200, "apple_mail:5"))
        self.assertEqual(cursor.emitted_uids, ("apple_mail:5", "apple_mail:1"))
        same_date = self.store.record_new(
            state, [_entry(200, "apple_mail", "6", key=6)], 600, drivers=["apple_mail"]
        )
        self.assertEqual(same_date.cursors["apple_mail"].last_uid, "apple_mail:6")
        same_uid = self.store.record_new(
            state, [_entry(200, "apple_mail", "5", key=5)], 600, drivers=["apple_mail"]
        )
        cursor = same_uid.cursors["apple_mail"]
        self.assertEqual((cursor.last_date_received, cursor.last_uid), (200, "apple_mail:5"))
        self.assertEqual(cursor.emitted_uids, ("apple_mail:5",))

    def test_ut_st_09_09_ring_keeps_last_1000_per_driver(self) -> None:
        entries = [
            _entry(1000 + index, "apple_mail", str(index), key=index)
            for index in range(MAX_EMITTED_UIDS + 5)
        ]
        entries.append(_entry(500, "outlook", "X", key="X"))
        state = self.store.record_new(AppState(), entries, 600)
        apple = state.cursors["apple_mail"]
        self.assertEqual(len(apple.emitted_uids), MAX_EMITTED_UIDS)
        self.assertEqual(apple.emitted_uids[0], "apple_mail:5")
        self.assertEqual(apple.emitted_uids[-1], f"apple_mail:{MAX_EMITTED_UIDS + 4}")
        self.assertEqual(apple.last_uid, f"apple_mail:{MAX_EMITTED_UIDS + 4}")
        self.assertEqual(state.cursors["outlook"].emitted_uids, ("outlook:X",))

    def test_ut_st_09_10_load_trims_ring_to_last_1000(self) -> None:
        ring = [f"apple_mail:{index}" for index in range(MAX_EMITTED_UIDS + 2)]
        payload = _payload(
            {
                "apple_mail": _valid_cursor(
                    date=5, driver="apple_mail", native="0", emitted_uids=ring
                )
            }
        )
        _write_state(self.home, payload)
        cursor = self.store.load().cursors["apple_mail"]
        self.assertEqual(len(cursor.emitted_uids), MAX_EMITTED_UIDS)
        self.assertEqual(cursor.emitted_uids[0], "apple_mail:2")
        self.assertEqual(cursor.emitted_uids[-1], f"apple_mail:{MAX_EMITTED_UIDS + 1}")

    def test_ut_st_09_11_any_schema_other_than_3_is_e_state_corrupt(self) -> None:
        cases = {
            "schema 1": {"schema": 1, "cursor": None},
            "schema 2": {"schema": 2, "cursor": None, "emitted_uids": []},
            "schema 4": {"schema": 4},
            "schema true": {"schema": True},
            "schema string": {"schema": "3"},
            "schema missing": {"cursors": {}},
        }
        for label, payload in cases.items():
            with self.subTest(label=label):
                _write_state(self.home, payload)
                error = _error(self.store.load)
                self.assertEqual(error.code, "E_STATE_CORRUPT")
                self.assertEqual(error.exit_code, 3)
                self.assertIn("rename or delete ~/.mailquery/state.json", error.hint)
                self.assertIn("schema", error.message)

    def test_ut_st_09_12_optional_and_unknown_keys_take_defaults(self) -> None:
        _write_state(
            self.home,
            {"schema": 3, "unknown": {"x": 1}, "updated_at": None, "last_run": None},
        )
        state = self.store.load()
        self.assertEqual(state.updated_at, "")
        self.assertIsNone(state.last_run)
        self.assertEqual(state.cursors, {})
        _write_state(self.home, {"schema": 3, "cursors": None})
        self.assertEqual(self.store.load(), AppState())
        _write_state(
            self.home,
            {
                "schema": 3,
                "cursors": {
                    "apple_mail": {"last_date_received": 10, "last_uid": "apple_mail:1"}
                },
            },
        )
        self.assertEqual(
            self.store.load().cursors["apple_mail"], Cursor(10, "apple_mail:1", 600, (), "")
        )
        _write_state(
            self.home,
            {
                "schema": 3,
                "cursors": {
                    "apple_mail": {
                        "last_date_received": 10,
                        "last_uid": "apple_mail:1",
                        "updated_at": None,
                        "emitted_uids": None,
                    }
                },
            },
        )
        self.assertEqual(self.store.load().cursors["apple_mail"].updated_at, "")

    def test_ut_st_09_13_corrupt_state_shapes_fail_loudly(self) -> None:
        cases = [
            ("not object", "[]"),
            ("invalid json", "{"),
            ("updated_at", {"schema": 3, "updated_at": 5}),
            ("last_run type", {"schema": 3, "last_run": 5}),
            ("last_run fields", {"schema": 3, "last_run": {"command": "new"}}),
            ("cursors type", {"schema": 3, "cursors": []}),
            ("cursor key", {"schema": 3, "cursors": {"Bad-Driver": _valid_cursor()}}),
            ("cursor empty key", {"schema": 3, "cursors": {"": _valid_cursor()}}),
            ("cursor entry", {"schema": 3, "cursors": {"apple_mail": 5}}),
            (
                "cursor date",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_date_received="x")}},
            ),
            (
                "cursor date bool",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_date_received=True)}},
            ),
            (
                "cursor date negative",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_date_received=-1)}},
            ),
            (
                "cursor lookback",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(lookback_seconds=0)}},
            ),
            (
                "cursor lookback bool",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(lookback_seconds=True)}},
            ),
            (
                "cursor updated_at",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(updated_at=5)}},
            ),
            (
                "cursor uid",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_uid=83143)}},
            ),
            (
                "cursor uid unprefixed",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_uid="83143")}},
            ),
            (
                "cursor uid invalid",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_uid="apple_mail:.x")}},
            ),
            (
                "cursor uid driver",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(last_uid="outlook:1")}},
            ),
            (
                "ring type",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(emitted_uids="x")}},
            ),
            (
                "ring item type",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(emitted_uids=[1])}},
            ),
            (
                "ring item empty",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(emitted_uids=[""])}},
            ),
            (
                "ring item driver",
                {"schema": 3, "cursors": {"apple_mail": _valid_cursor(emitted_uids=["outlook:1"])}},
            ),
            (
                "cursor missing uid",
                {"schema": 3, "cursors": {"apple_mail": {"last_date_received": 1}}},
            ),
        ]
        for label, payload in cases:
            with self.subTest(label=label):
                _write_state(self.home, payload)
                error = _error(self.store.load)
                self.assertEqual(error.code, "E_STATE_CORRUPT")
                self.assertEqual(error.exit_code, 3)
                self.assertIn("state.json is corrupt", error.message)

    def test_ut_st_09_14_cursor_keys_must_be_driver_names(self) -> None:
        for key in (1, "Bad"):
            with self.subTest(key=key):
                error = _error(lambda key=key: state_module._cursors_from_payload({key: {}}))
                self.assertEqual(error.code, "E_STATE_CORRUPT")
                self.assertIn("not a valid driver name", error.message)

    def test_ut_st_09_15_unreadable_state_maps_to_documented_errors(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "state.json").write_bytes(b"\xff\xfe")
        error = _error(self.store.load)
        self.assertEqual(error.code, "E_STATE_CORRUPT")
        self.assertIn("not valid UTF-8", error.message)
        with mock.patch.object(Path, "read_text", side_effect=PermissionError("denied")):
            error = _error(self.store.load)
        self.assertEqual(error.code, "E_PERMISSION")
        self.assertEqual(error.exit_code, 3)
        self.assertIn("cannot read state file", error.message)
        with mock.patch.object(Path, "read_text", side_effect=OSError(5, "io error")):
            error = _error(self.store.load)
        self.assertEqual(error.code, "E_STATE_CORRUPT")
        self.assertIn("cannot read", error.message)

    def test_ut_st_09_16_save_failures_map_errors_and_keep_previous_state(self) -> None:
        self.store.save(AppState(cursors={"apple_mail": Cursor(1, "apple_mail:1")}))
        previous = self.store.load()
        cases = [
            (errno.ENOSPC, "E_INTERNAL", 1),
            (errno.EACCES, "E_PERMISSION", 3),
            (errno.EPERM, "E_PERMISSION", 3),
        ]
        for number, code, exit_code in cases:
            with self.subTest(fsync=number):
                with mock.patch.object(
                    state_module.os, "fsync", side_effect=OSError(number, "boom")
                ):
                    error = _error(lambda: self.store.save(AppState()))
                self.assertEqual(error.code, code)
                self.assertEqual(error.exit_code, exit_code)
                self.assertEqual(self.store.load(), previous)
        with mock.patch.object(state_module.os, "fsync", side_effect=OSError(errno.EIO, "x")):
            with self.assertRaises(OSError):
                self.store.save(AppState())
        self.assertEqual(self.store.load(), previous)
        self.assertEqual([p.name for p in self.home.iterdir()], ["state.json"])

    def test_ut_st_09_17_replace_and_temp_directory_failures(self) -> None:
        self.store.save(AppState())
        previous = self.store.load()
        for number, code in ((errno.ENOSPC, "E_INTERNAL"), (errno.EACCES, "E_PERMISSION")):
            with self.subTest(replace=number):
                with mock.patch.object(
                    state_module.os, "replace", side_effect=OSError(number, "boom")
                ):
                    error = _error(lambda: self.store.save(AppState()))
                self.assertEqual(error.code, code)
                self.assertEqual(self.store.load(), previous)
        with mock.patch.object(state_module.os, "replace", side_effect=OSError(errno.EIO, "x")):
            with self.assertRaises(OSError):
                self.store.save(AppState())
        with mock.patch.object(
            state_module.tempfile, "mkstemp", side_effect=OSError(errno.ENOSPC, "full")
        ):
            self.assertEqual(_error(lambda: self.store.save(AppState())).code, "E_INTERNAL")
        with mock.patch.object(
            state_module.tempfile, "mkstemp", side_effect=OSError(errno.EACCES, "denied")
        ):
            error = _error(lambda: self.store.save(AppState()))
        self.assertEqual(error.code, "E_PERMISSION")
        self.assertIn("cannot create a temporary state file", error.message)
        with mock.patch.object(
            state_module.os, "fsync", side_effect=KeyboardInterrupt()
        ):
            with self.assertRaises(KeyboardInterrupt):
                self.store.save(AppState())
        self.assertEqual(self.store.load(), previous)
        self.assertEqual([p.name for p in self.home.iterdir()], ["state.json"])

    def test_ut_st_09_18_home_creation_failure_is_e_permission(self) -> None:
        with mock.patch.object(Path, "mkdir", side_effect=PermissionError("denied")):
            error = _error(lambda: self.store.save(AppState()))
        self.assertEqual(error.code, "E_PERMISSION")
        self.assertIn("cannot create the application home", error.message)

    def test_ut_st_09_19_save_uses_platform_permissions(self) -> None:
        with (
            mock.patch.object(
                _platform, "chmod_private_dir", wraps=_platform.chmod_private_dir
            ) as dir_mock,
            mock.patch.object(
                _platform, "chmod_private_file", wraps=_platform.chmod_private_file
            ) as file_mock,
        ):
            self.store.save(AppState())
        self.assertTrue(dir_mock.called)
        self.assertTrue(file_mock.called)
        if _platform.supports_posix_permissions():
            self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.home.stat().st_mode & 0o777, 0o700)


class StateLockTests(unittest.TestCase):
    """Run lock: acquire/release, retries, error mapping and platform delegation."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-lock-v3-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"

    def test_state_lock_01_acquire_release_and_modes(self) -> None:
        lock = RunLock(self.home)
        self.assertEqual(lock.path, self.home / "locks" / "mailquery.lock")
        lock.acquire()
        self.addCleanup(lock.release)
        self.assertTrue(lock.path.is_file())
        if _platform.supports_posix_permissions():
            self.assertEqual(lock.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(lock.path.parent.stat().st_mode & 0o777, 0o700)
        lock.acquire()
        lock.release()
        lock.release()
        with RunLock(self.home) as again:
            self.assertIsNotNone(again._fd)

    def test_state_lock_02_second_lock_raises_e_locked(self) -> None:
        holder = RunLock(self.home)
        holder.acquire()
        self.addCleanup(holder.release)
        waiter = RunLock(self.home)
        error = _error(waiter.acquire)
        self.assertEqual(error.code, "E_LOCKED")
        self.assertEqual(error.exit_code, 5)
        self.assertIn("wait for the running invocation to finish", error.hint)
        holder.release()
        waiter.acquire()
        waiter.release()

    def test_state_lock_03_context_manager_releases_on_exception(self) -> None:
        with self.assertRaises(RuntimeError):
            with RunLock(self.home):
                raise RuntimeError("boom")
        with RunLock(self.home):
            pass

    def test_state_lock_04_retry_pauses_cap_and_hint(self) -> None:
        holder = RunLock(self.home)
        holder.acquire()
        self.addCleanup(holder.release)
        pauses: list[int] = []
        config = SimpleNamespace(initial_delay_ms=4000, backoff_factor=2, retries=2)
        waiter = RunLock(
            self.home, config, sleep=lambda seconds: pauses.append(round(seconds * 1000))
        )
        error = _error(waiter.acquire)
        self.assertEqual(error.code, "E_LOCKED")
        self.assertEqual(pauses, [4000, 5000])
        self.assertIn("still held after 2 retries", error.hint)
        self.assertIn(str(waiter.path), error.hint)

    def test_state_lock_05_retry_succeeds_after_holder_releases(self) -> None:
        holder = RunLock(self.home)
        holder.acquire()

        def release_during_pause(seconds: float) -> None:
            pauses.append(round(seconds * 1000))
            holder.release()

        pauses: list[int] = []
        config = SimpleNamespace(initial_delay_ms=100, backoff_factor=1.5, retries=3)
        waiter = RunLock(self.home, config, sleep=release_during_pause)
        waiter.acquire()
        self.assertEqual(pauses, [100])
        waiter.release()
        free_pauses: list[float] = []
        free = RunLock(
            self.home,
            SimpleNamespace(initial_delay_ms=100, backoff_factor=2, retries=2),
            sleep=free_pauses.append,
        )
        free.acquire()
        free.release()
        self.assertEqual(free_pauses, [])

    def test_state_lock_06_interrupted_sleep_closes_descriptor(self) -> None:
        holder = RunLock(self.home)
        holder.acquire()
        self.addCleanup(holder.release)

        def interrupted(_seconds: float) -> None:
            raise KeyboardInterrupt()

        waiter = RunLock(
            self.home,
            SimpleNamespace(initial_delay_ms=10, backoff_factor=1, retries=1),
            sleep=interrupted,
        )
        with self.assertRaises(KeyboardInterrupt):
            waiter.acquire()
        self.assertIsNone(waiter._fd)
        holder.release()
        waiter.acquire()
        waiter.release()

    def test_state_lock_07_open_failure_is_e_permission(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "locks").write_text("not a directory", encoding="utf-8")
        error = _error(RunLock(self.home).acquire)
        self.assertEqual(error.code, "E_PERMISSION")
        self.assertEqual(error.exit_code, 3)
        self.assertIn("cannot open the run lock", error.message)

    def test_state_lock_08_delegates_to_platform_primitives(self) -> None:
        with (
            mock.patch.object(
                _platform, "lock_fd", wraps=_platform.lock_fd
            ) as lock_mock,
            mock.patch.object(
                _platform, "unlock_fd", wraps=_platform.unlock_fd
            ) as unlock_mock,
        ):
            with RunLock(self.home):
                self.assertEqual(lock_mock.call_count, 1)
            self.assertEqual(unlock_mock.call_count, 1)


class LoggingPlatformTests(unittest.TestCase):
    """Private logging permissions via ``_platform`` and clean run-id reset."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-log-v3-")
        self.addCleanup(tmp.cleanup)
        self.addCleanup(logging_setup.close_logging)
        self.home = Path(tmp.name) / "home"
        self.logs = self.home / "logs"

    def _last_json(self, filename: str = "mailquery.jsonl") -> dict:
        lines = (self.logs / filename).read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1])

    def test_logging_01_setup_permissions_use_platform_primitives(self) -> None:
        platform = logging_setup._platform
        with mock.patch.object(
            platform, "chmod_private_file", wraps=platform.chmod_private_file
        ) as file_mock:
            run_id = logging_setup.setup_logging(self.home, "info")
            logging_setup.get_logger("mailquery.test").info("hello")
        self.assertTrue(file_mock.called)
        self.assertEqual(logging_setup.active_log_filename(), "mailquery.log")
        self.assertNotEqual(run_id, "-")
        self.assertEqual(logging_setup.current_run_id(), run_id)
        self.assertTrue((self.logs / "mailquery.log").is_file())
        self.assertIn("hello", (self.logs / "mailquery.log").read_text(encoding="utf-8"))
        if _platform.supports_posix_permissions():
            self.assertEqual(self.logs.stat().st_mode & 0o777, 0o700)
            self.assertEqual((self.logs / "mailquery.log").stat().st_mode & 0o777, 0o600)

    def test_logging_02_close_resets_run_id_and_reopens_cleanly(self) -> None:
        with mock.patch.object(
            logging_setup._platform,
            "chmod_private_dir",
            wraps=logging_setup._platform.chmod_private_dir,
        ) as dir_mock:
            first = logging_setup.setup_logging(self.home, "debug")
        self.assertTrue(dir_mock.called)
        logger = logging.getLogger("mailquery")
        self.assertTrue(logger.handlers)
        logging_setup.close_logging()
        self.assertEqual(logging_setup.current_run_id(), "-")
        self.assertEqual(logger.handlers, [])
        second = logging_setup.setup_logging(self.home, "info")
        self.assertNotEqual(first, second)
        self.assertNotEqual(second, "-")
        self.assertEqual(logging_setup.current_run_id(), second)

    def test_logging_03_close_ignores_handler_close_errors(self) -> None:
        class _BrokenHandler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                return

            def close(self) -> None:
                raise OSError("cannot close")

        logger = logging.getLogger("mailquery")
        logger.addHandler(_BrokenHandler())
        logging_setup.close_logging()
        self.assertEqual(logger.handlers, [])

    def test_logging_04_server_logging_text_and_permissions(self) -> None:
        with mock.patch.object(
            logging_setup._platform,
            "chmod_private_dir",
            wraps=logging_setup._platform.chmod_private_dir,
        ) as dir_mock:
            run_id = logging_setup.setup_server_logging(self.home, "info")
            logging_setup.log_event(
                logging_setup.get_logger("mailquery.server"),
                logging.INFO,
                (("command", "new"),),
                text="started",
            )
        self.assertTrue(dir_mock.called)
        self.assertEqual(run_id, logging_setup.current_run_id())
        text = (self.logs / "mailquery.log").read_text(encoding="utf-8")
        self.assertIn("started command=new", text)
        self.assertIn(f"run={run_id}", text)
        if _platform.supports_posix_permissions():
            self.assertEqual((self.logs / "mailquery.log").stat().st_mode & 0o777, 0o600)
        with mock.patch.object(
            logging_setup, "_PrivateRotatingFileHandler", side_effect=OSError("disk")
        ):
            logging_setup.get_logger("mailquery.server").info("dropped")
        self.assertNotIn("dropped", (self.logs / "mailquery.log").read_text(encoding="utf-8"))

    def test_logging_05_server_logging_json_selects_jsonl(self) -> None:
        logging_setup.setup_server_logging(self.home, "info", json=True)
        logging_setup.log_event(
            logging_setup.get_logger("mailquery.server"),
            logging.INFO,
            (("command", "new"),),
            text="started",
        )
        self.assertEqual(logging_setup.active_log_filename(), "mailquery.jsonl")
        payload = self._last_json()
        self.assertEqual(payload["fields"], {"command": "new"})
        self.assertEqual(payload["text"], "started")
        if _platform.supports_posix_permissions():
            self.assertEqual((self.logs / "mailquery.jsonl").stat().st_mode & 0o777, 0o600)

    def test_logging_06_json_fields_use_their_json_types(self) -> None:
        logging_setup.setup_logging(self.home, "unknown-level", json=True)
        logger = logging_setup.get_logger("mailquery.json")
        logging_setup.log_event(
            logger,
            logging.INFO,
            (
                ("flag", "true"),
                ("off", "FALSE"),
                ("empty", "-"),
                ("count", "42"),
                ("number", 7),
                ("bool", True),
                ("none", None),
                ("message", None),
            ),
            text="free text",
        )
        payload = self._last_json()
        self.assertEqual(
            payload["fields"],
            {
                "flag": True,
                "off": False,
                "empty": None,
                "count": 42,
                "number": 7,
                "bool": True,
                "none": None,
                "message": "",
            },
        )
        self.assertEqual(payload["text"], "free text")
        self.assertEqual(payload["level"], "INFO")
        self.assertEqual(payload["logger"], "mailquery.json")
        self.assertIn("run", payload)
        logging_setup.log_event(logger, logging.INFO, (("message", "hello"),), text="msg")
        self.assertEqual(self._last_json()["fields"]["message"], "hello")

    def test_logging_07_key_value_text_joins_fields(self) -> None:
        logging_setup.setup_logging(self.home, "info", json=True)
        logger = logging_setup.get_logger("mailquery.kv")
        logging_setup.log_event(logger, logging.INFO, (("extra", 1),), text="pair=value")
        payload = self._last_json()
        self.assertEqual(payload["fields"], {"pair": "value", "extra": 1})
        self.assertNotIn("text", payload)

    def test_logging_08_plain_logger_and_plain_records(self) -> None:
        logging_setup.setup_logging(self.home, "info", json=True)
        logging_setup.log_event(
            logging.getLogger("mailquery.raw"),
            logging.INFO,
            (("plain", "yes"),),
            text="raw event",
        )
        payload = self._last_json()
        self.assertEqual(payload["fields"], {"plain": "yes"})
        self.assertEqual(payload["text"], "raw event")
        self.assertEqual(payload["run"], logging_setup.current_run_id())
        logging_setup.log_event(
            logging.LoggerAdapter(logging.getLogger("mailquery"), None),
            logging.INFO,
            (("empty_extra", "1"),),
            text="adapter",
        )
        self.assertEqual(self._last_json()["fields"], {"empty_extra": 1})
        logging.getLogger("mailquery.plain").warning("plain record")
        payload = self._last_json()
        self.assertEqual(payload["text"], "plain record")
        self.assertEqual(payload["fields"], {})
        self.assertEqual(payload["level"], "WARNING")

    def test_logging_09_json_formatter_tracebacks_and_exc_info(self) -> None:
        logging_setup.setup_logging(self.home, "debug", json=True)
        logger = logging_setup.get_logger("mailquery.tb")
        logging_setup.log_event(
            logger, logging.ERROR, (), text="failed", traceback="Traceback: boom"
        )
        self.assertEqual(self._last_json()["traceback"], "Traceback: boom")
        logging_setup.log_event(logger, logging.ERROR, (), traceback="Only traceback")
        payload = self._last_json()
        self.assertEqual(payload["traceback"], "Only traceback")
        self.assertNotIn("text", payload)
        try:
            raise ValueError("caught")
        except ValueError:
            logging_setup.log_event(
                logger, logging.ERROR, (), text="with exc", exc_info=True
            )
        payload = self._last_json()
        self.assertIn("ValueError: caught", payload["traceback"])
        self.assertEqual(payload["text"], "with exc")
        try:
            raise ValueError("ignored")
        except ValueError:
            logging_setup.log_event(
                logger,
                logging.ERROR,
                (),
                text="event traceback wins",
                traceback="event tb",
                exc_info=True,
            )
        self.assertEqual(self._last_json()["traceback"], "event tb")

    def test_logging_10_no_direct_platform_checks_in_touched_modules(self) -> None:
        for name in ("state.py", "logging_setup.py", "uid.py"):
            source = (_SOURCE_ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("sys.platform", source, name)
            self.assertNotIn("platform.system", source, name)


if __name__ == "__main__":
    unittest.main()
