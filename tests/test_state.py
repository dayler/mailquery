"""Tests for :mod:`mailquery.state` (PRD 11.2, 18, 21.3; PRD §11.2).

Covers the atomic schema-3 ``state.json`` lifecycle (defaults, per-driver
cursors, 0600 mode, corruption), the schema-3 cursor validation and driver
preservation (UT-ST-02, UT-ST-07), the ``new`` cursor and emitted-uid ring
semantics with prefixed uids, the non-blocking run lock and its retries.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mailquery import state as state_module
from mailquery.config import LockConfig
from mailquery.errors import MailqueryError
from mailquery.state import (
    MAX_EMITTED_UIDS,
    STATE_SCHEMA,
    AppState,
    Cursor,
    EmittedUid,
    LastRun,
    RunLock,
    StateStore,
)

_PREFIXED = "apple_mail:83143"
_HEX = "00000000D70DBCF61C2A4B6E9A51E0C3B2A49F1007000000"


def _store(home: Path) -> StateStore:
    return StateStore(home)


def _apple(date: int, native: int) -> EmittedUid:
    return EmittedUid(
        date_received=date,
        driver="apple_mail",
        native_order_key=native,
        uid=f"apple_mail:{native}",
    )


def _outlook(date: int, native: str) -> EmittedUid:
    return EmittedUid(
        date_received=date,
        driver="outlook",
        native_order_key=native,
        uid=f"outlook:{native}",
    )


class StateStoreTest(unittest.TestCase):
    """Atomic persistence and corruption handling."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-state-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.store = _store(self.home)

    def test_path_is_state_json_under_home(self) -> None:
        self.assertEqual(self.store.path, self.home / "state.json")
        self.assertEqual(self.store.home, self.home)

    def test_missing_file_returns_defaults_without_creating_anything(self) -> None:
        state = self.store.load()
        self.assertEqual(state, AppState())
        self.assertEqual(state.schema, STATE_SCHEMA)
        self.assertEqual(STATE_SCHEMA, 3)
        self.assertEqual(state.updated_at, "")
        self.assertIsNone(state.last_run)
        self.assertEqual(state.cursors, {})
        self.assertFalse(self.home.exists())
        self.assertFalse(self.store.load_info.exists)
        self.assertIsNone(self.store.load_info.persisted_schema)

    def test_roundtrip_preserves_every_field(self) -> None:
        updated = "2026-11-02T02:15:00-04:00"
        state = AppState(
            schema=STATE_SCHEMA,
            updated_at=updated,
            last_run=LastRun(command="new", at=updated),
            cursors={
                "apple_mail": Cursor(
                    last_date_received=1793573649,
                    last_uid="apple_mail:83143",
                    lookback_seconds=900,
                    emitted_uids=("apple_mail:83135", "apple_mail:83138", "apple_mail:83143"),
                    updated_at=updated,
                )
            },
        )
        self.store.save(state)
        self.assertEqual(self.store.load(), state)

        payload = json.loads(self.store.path.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema"], 3)
        self.assertEqual(payload["cursors"]["apple_mail"]["last_uid"], "apple_mail:83143")
        self.assertEqual(
            payload["cursors"]["apple_mail"]["emitted_uids"],
            ["apple_mail:83135", "apple_mail:83138", "apple_mail:83143"],
        )
        self.assertEqual(self.store.load_info.persisted_schema, 3)

    def test_state_file_is_0600_and_home_is_0700(self) -> None:
        self.store.save(AppState())
        self.assertTrue(self.store.path.is_file())
        if os.name == "posix":
            self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.home.stat().st_mode & 0o777, 0o700)

    def test_creating_state_in_nested_missing_home(self) -> None:
        nested = Path(self._tmp.name) / "a" / "b" / "home"
        _store(nested).save(AppState())
        self.assertTrue((nested / "state.json").is_file())

    def test_save_overwrites_previous_content(self) -> None:
        self.store.save(AppState(updated_at="first"))
        self.store.save(AppState(updated_at="second"))
        self.assertEqual(self.store.load().updated_at, "second")

    def assert_failed_save_keeps_previous_cursor(
        self, phase: str, code: int, expected: str, exit_code: int
    ) -> None:
        previous = AppState(
            updated_at="previous",
            cursors={
                "apple_mail": Cursor(
                    last_date_received=1793573649,
                    last_uid="apple_mail:83143",
                    lookback_seconds=600,
                    emitted_uids=("apple_mail:83143",),
                )
            },
        )
        self.store.save(previous)
        error = OSError(code, os.strerror(code))
        targets = {
            "mkstemp": "mailquery.state.tempfile.mkstemp",
            "write": "mailquery.state.os.fsync",
            "replace": "mailquery.state.os.replace",
        }
        with mock.patch(targets[phase], side_effect=error):
            with self.assertRaises(MailqueryError) as caught:
                self.store.save(AppState(updated_at="next"))
        self.assertEqual(caught.exception.code, expected)
        self.assertEqual(caught.exception.exit_code, exit_code)
        self.assertTrue(caught.exception.hint)
        self.assertEqual(self.store.load(), previous)
        self.assertEqual(sorted(self.home.glob(".state-*.tmp")), [])

    def test_ut_st_05_01_disk_full_is_internal_error_and_keeps_the_cursor(self) -> None:
        """UT-ST-05.01: ENOSPC while writing => E_INTERNAL (exit 1), previous cursor intact."""
        import errno

        for phase in ("mkstemp", "write", "replace"):
            with self.subTest(phase=phase):
                self.assert_failed_save_keeps_previous_cursor(
                    phase, errno.ENOSPC, "E_INTERNAL", 1
                )

    def test_ut_st_05_02_access_denied_is_permission_error_and_keeps_the_cursor(self) -> None:
        """UT-ST-05.02: EACCES/EPERM while writing => E_PERMISSION, previous cursor intact."""
        import errno

        for phase in ("mkstemp", "write", "replace"):
            for code in (errno.EACCES, errno.EPERM):
                with self.subTest(phase=phase, errno=code):
                    self.assert_failed_save_keeps_previous_cursor(
                        phase, code, "E_PERMISSION", 3
                    )

    def test_other_write_errors_keep_their_current_code(self) -> None:
        """Errors other than ENOSPC/EACCES/EPERM are not remapped."""
        import errno

        self.store.save(AppState(updated_at="previous"))
        with mock.patch(
            "mailquery.state.tempfile.mkstemp", side_effect=OSError(errno.EIO, "I/O error")
        ):
            with self.assertRaises(MailqueryError) as caught:
                self.store.save(AppState(updated_at="next"))
        self.assertEqual(caught.exception.code, "E_PERMISSION")
        with mock.patch("mailquery.state.os.fsync", side_effect=OSError(errno.EIO, "I/O error")):
            with self.assertRaises(OSError) as raw:
                self.store.save(AppState(updated_at="next"))
        self.assertNotIsInstance(raw.exception, MailqueryError)
        self.assertEqual(self.store.load().updated_at, "previous")

    def test_corrupt_json_raises_state_corrupt(self) -> None:
        self.home.mkdir(parents=True)
        self.store.path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(MailqueryError) as caught:
            self.store.load()
        error = caught.exception
        self.assertEqual(error.code, "E_STATE_CORRUPT")
        self.assertEqual(error.exit_code, 3)
        self.assertIn("rename", error.hint.lower())

    def test_corrupt_utf8_raises_state_corrupt(self) -> None:
        self.home.mkdir(parents=True)
        self.store.path.write_bytes(b"\xff\xfe\x00state")
        with self.assertRaises(MailqueryError) as caught:
            self.store.load()
        self.assertEqual(caught.exception.code, "E_STATE_CORRUPT")

    def test_non_object_json_raises_state_corrupt(self) -> None:
        self.home.mkdir(parents=True)
        self.store.path.write_text("[1, 2, 3]", encoding="utf-8")
        with self.assertRaises(MailqueryError) as caught:
            self.store.load()
        self.assertEqual(caught.exception.code, "E_STATE_CORRUPT")

    def test_schema_3_is_valid(self) -> None:
        self.home.mkdir(parents=True)
        self.store.path.write_text(
            json.dumps(
                {
                    "schema": 3,
                    "cursors": {
                        "apple_mail": {
                            "last_date_received": 100,
                            "last_uid": _PREFIXED,
                            "lookback_seconds": 600,
                            "emitted_uids": [_PREFIXED],
                        }
                    },
                }
            ),
            encoding="utf-8",
        )
        state = self.store.load()
        self.assertEqual(state.schema, 3)
        cursor = state.cursors["apple_mail"]
        self.assertEqual(cursor.last_uid, _PREFIXED)
        self.assertEqual(cursor.emitted_uids, (_PREFIXED,))
        self.assertEqual(self.store.load_info.persisted_schema, 3)

    def test_malformed_known_fields_raise_state_corrupt(self) -> None:
        bad_payloads = (
            {"schema": 3, "cursors": []},
            {"schema": 3, "cursors": {"apple_mail": []}},
            {"schema": 3, "cursors": {"apple_mail": {"last_date_received": "x"}}},
            {
                "schema": 3,
                "cursors": {
                    "apple_mail": {
                        "last_date_received": 1,
                        "last_uid": _PREFIXED,
                        "lookback_seconds": 0,
                    }
                },
            },
            {
                "schema": 3,
                "cursors": {"apple_mail": {"last_date_received": 1, "last_uid": "83143"}},
            },
            {"schema": 3, "last_run": {"command": "new"}},
            {"schema": 3, "last_run": "new"},
            {"schema": 3, "updated_at": 42},
            {"schema": 3, "cursors": {"Bad-Key": {"last_date_received": 1, "last_uid": _PREFIXED}}},
        )
        self.home.mkdir(parents=True, exist_ok=True)
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                self.store.path.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaises(MailqueryError) as caught:
                    self.store.load()
                self.assertEqual(caught.exception.code, "E_STATE_CORRUPT")

    def _load_payload(self, payload: dict) -> AppState:
        self.home.mkdir(parents=True, exist_ok=True)
        self.store.path.write_text(json.dumps(payload), encoding="utf-8")
        return self.store.load()

    def _assert_state_corrupt(self, payload: dict) -> MailqueryError:
        self.home.mkdir(parents=True, exist_ok=True)
        self.store.path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(MailqueryError) as caught:
            self.store.load()
        self.assertEqual(caught.exception.code, "E_STATE_CORRUPT")
        self.assertEqual(caught.exception.exit_code, 3)
        return caught.exception

    def test_ut_st_02_01_empty_cursor_object_is_corrupt(self) -> None:
        """UT-ST-02.01: a driver cursor that is not an object is E_STATE_CORRUPT."""
        error = self._assert_state_corrupt(
            {"schema": 3, "cursors": {"apple_mail": "not-an-object"}}
        )
        self.assertIn("cursors.apple_mail", error.message)

    def test_ut_st_02_02_negative_last_date_received_is_corrupt(self) -> None:
        """UT-ST-02.02: a negative ``last_date_received`` is E_STATE_CORRUPT."""
        error = self._assert_state_corrupt(
            {
                "schema": 3,
                "cursors": {
                    "apple_mail": {
                        "last_date_received": -1,
                        "last_uid": _PREFIXED,
                    }
                },
            }
        )
        self.assertIn("last_date_received", error.message)

    def test_ut_st_02_06_null_cursor_means_no_cursor(self) -> None:
        """UT-ST-02.06: absent or ``null`` ``cursors`` means no stored cursor."""
        self.assertEqual(self._load_payload({"schema": 3}).cursors, {})
        self.assertEqual(self._load_payload({"schema": 3, "cursors": None}).cursors, {})

    def test_ut_st_04_01_hint_says_the_next_run_is_a_first_run_that_emits_the_window(self) -> None:
        """UT-ST-04.01: the hint renames the file; the next run is a first run that emits the window."""
        self.home.mkdir(parents=True)
        self.store.path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(MailqueryError) as caught:
            self.store.load()
        hint = caught.exception.hint.lower()
        self.assertIn("rename", hint)
        self.assertIn("first run", hint)
        self.assertIn("emits the messages of the lookback window", hint)
        self.assertNotIn("baseline", hint)
        self.assertNotIn("emits nothing", hint)

    def test_unknown_keys_are_ignored(self) -> None:
        self.home.mkdir(parents=True)
        payload = {
            "schema": 3,
            "server": "future-field",
            "cursors": {
                "apple_mail": {
                    "last_date_received": 10,
                    "last_uid": _PREFIXED,
                    "future": True,
                }
            },
        }
        self.store.path.write_text(json.dumps(payload), encoding="utf-8")
        state = self.store.load()
        self.assertEqual(
            state.cursors["apple_mail"],
            Cursor(last_date_received=10, last_uid=_PREFIXED),
        )

    def test_state_never_contains_pii(self) -> None:
        self.store.save(self.store.record_new(AppState(), [_apple(1793573649, 83143)], 600))
        raw = self.store.path.read_text(encoding="utf-8")
        payload = json.loads(raw)
        self.assertEqual(
            set(payload),
            {"schema", "updated_at", "last_run", "cursors"},
        )
        self.assertNotIn("@", raw)

    def test_permission_error_reading_state_is_e_permission(self) -> None:
        with mock.patch.object(
            Path, "read_text", side_effect=PermissionError(1, "Operation not permitted")
        ):
            with self.assertRaises(MailqueryError) as caught:
                self.store.load()
        self.assertEqual(caught.exception.code, "E_PERMISSION")
        self.assertEqual(caught.exception.exit_code, 3)

    def test_failed_write_keeps_previous_state_and_no_temp_file(self) -> None:
        original = AppState(
            updated_at="original",
            cursors={
                "apple_mail": Cursor(last_date_received=100, last_uid="apple_mail:1")
            },
        )
        self.store.save(original)
        original_text = self.store.path.read_text(encoding="utf-8")

        replacement = AppState(updated_at="replacement")
        with mock.patch(
            "mailquery.state.os.replace",
            side_effect=OSError(5, "Input/output error"),
        ):
            with self.assertRaises(OSError):
                self.store.save(replacement)

        self.assertEqual(self.store.path.read_text(encoding="utf-8"), original_text)
        self.assertEqual(self.store.load(), original)
        leftovers = [p.name for p in self.home.iterdir() if p.name.startswith(".state-")]
        self.assertEqual(leftovers, [])


class Schema3ValidationTest(unittest.TestCase):
    """UT-ST-07: schema-3 cursor validation and driver preservation (PRD §11.2)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-state-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.home.mkdir(parents=True)
        self.store = _store(self.home)

    def _write(self, payload: dict) -> None:
        self.store.path.write_text(json.dumps(payload), encoding="utf-8")

    def _assert_corrupt(self, payload: dict) -> MailqueryError:
        self._write(payload)
        with self.assertRaises(MailqueryError) as caught:
            self.store.load()
        self.assertEqual(caught.exception.code, "E_STATE_CORRUPT")
        self.assertEqual(caught.exception.exit_code, 3)
        return caught.exception

    def test_ut_st_07_01_cursor_uid_shape_and_length_are_corrupt(self) -> None:
        """UT-ST-07.01: a non-prefixed, foreign, malformed or > 1024 ``last_uid`` => E_STATE_CORRUPT."""
        invalid = (
            83143,
            "83143",
            "",
            "Apple_Mail:1",
            "apple_mail:",
            "apple_mail:a/b",
            "apple_mail:.hidden",
            "apple_mail:a..b",
            "apple_mail:" + "1" * 1025,
            "outlook:" + "A" * 1025,
            "outlook:ABC",
            None,
            [],
        )
        for value in invalid:
            with self.subTest(value=str(value)[:40]):
                error = self._assert_corrupt(
                    {
                        "schema": 3,
                        "cursors": {
                            "apple_mail": {
                                "last_date_received": 100,
                                "last_uid": value,
                            }
                        },
                    }
                )
                self.assertIn("cursors.apple_mail", error.message)
                self.assertIn("last_uid", error.message)

    def test_ut_st_07_02_ring_item_shape_is_corrupt(self) -> None:
        """UT-ST-07.02: a malformed, foreign or wrong-type ``emitted_uids`` item => E_STATE_CORRUPT."""
        invalid = (83143, "83143", "", "apple_mail:a b", "outlook:" + "a" * 1025, True, None)
        for value in invalid:
            with self.subTest(value=str(value)[:40]):
                error = self._assert_corrupt(
                    {
                        "schema": 3,
                        "cursors": {
                            "apple_mail": {
                                "last_date_received": 100,
                                "last_uid": _PREFIXED,
                                "emitted_uids": [_PREFIXED, value],
                            }
                        },
                    }
                )
                self.assertIn("cursors.apple_mail.emitted_uids", error.message)

    def test_ut_st_07_03_uninstalled_driver_cursor_and_ring_are_preserved(self) -> None:
        """UT-ST-07.03: cursors and rings of drivers not installed are kept intact, never pruned."""
        graph = f"graph:{_HEX[:16]}"
        payload = {
            "schema": 3,
            "cursors": {
                "apple_mail": {
                    "last_date_received": 100,
                    "last_uid": "apple_mail:1",
                    "lookback_seconds": 600,
                    "emitted_uids": ["apple_mail:1"],
                },
                "graph": {
                    "last_date_received": 50,
                    "last_uid": graph,
                    "lookback_seconds": 300,
                    "emitted_uids": [graph, "graph:2"],
                },
            },
        }
        self._write(payload)
        state = self.store.load()
        self.assertEqual(set(state.cursors), {"apple_mail", "graph"})
        self.assertEqual(state.cursors["graph"].last_uid, graph)
        self.assertEqual(state.cursors["graph"].last_date_received, 50)
        self.assertEqual(state.cursors["graph"].emitted_uids, (graph, "graph:2"))
        self.assertEqual(state.cursors["apple_mail"].emitted_uids, ("apple_mail:1",))
        self.assertEqual(self.store.load_info.persisted_schema, 3)

    def test_ut_st_07_04_schema_absent_bool_or_not_3_is_corrupt(self) -> None:
        """UT-ST-07.04: a missing, boolean or non-3 ``schema`` => E_STATE_CORRUPT."""
        payloads = (
            {},
            {"cursors": {}},
            {"schema": True},
            {"schema": False},
            {"schema": 0},
            {"schema": 1},
            {"schema": 2},
            {"schema": 4},
            {"schema": "3"},
            {"schema": None},
            {"schema": 3.0},
        )
        for payload in payloads:
            with self.subTest(payload=payload):
                error = self._assert_corrupt(payload)
                self.assertIn("rename", error.hint.lower())

    def test_ut_st_07_05_ring_longer_than_max_is_trimmed_on_load(self) -> None:
        """UT-ST-07.05: a ring above 1.000 uids is trimmed to its last 1.000 entries."""
        uids = [f"apple_mail:{index}" for index in range(1, MAX_EMITTED_UIDS + 6)]
        self._write(
            {
                "schema": 3,
                "cursors": {
                    "apple_mail": {
                        "last_date_received": 100,
                        "last_uid": uids[-1],
                        "emitted_uids": uids,
                    }
                },
            }
        )
        state = self.store.load()
        self.assertEqual(state.cursors["apple_mail"].emitted_uids, tuple(uids[-MAX_EMITTED_UIDS:]))


class RecordNewTest(unittest.TestCase):
    """Cursor advancement, ring cap and ordering semantics (PRD §11.3)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-state-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.store = _store(self.home)

    def test_record_new_does_not_persist_by_itself(self) -> None:
        # The caller (search.run_new) owns persistence so --peek can skip it.
        new_state = self.store.record_new(AppState(), [_apple(100, 10)], 600)
        self.assertFalse(self.store.path.exists())
        self.store.save(new_state)
        self.assertEqual(self.store.load(), new_state)

    def test_first_record_advances_cursor_and_ring(self) -> None:
        new_state = self.store.record_new(
            AppState(), [_apple(100, 10), _apple(200, 20)], 600
        )
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(cursor.last_date_received, 200)
        self.assertEqual(cursor.last_uid, "apple_mail:20")
        self.assertEqual(cursor.lookback_seconds, 600)
        self.assertEqual(cursor.emitted_uids, ("apple_mail:10", "apple_mail:20"))
        self.assertTrue(cursor.updated_at)
        self.assertEqual(new_state.last_run.command, "new")
        self.assertTrue(new_state.last_run.at)
        self.assertTrue(new_state.updated_at)
        self.assertEqual(new_state.schema, STATE_SCHEMA)
        self.store.save(new_state)
        self.assertEqual(self.store.load(), new_state)

    def test_ring_is_chronological_even_for_descending_input(self) -> None:
        new_state = self.store.record_new(
            AppState(), [_apple(300, 30), _apple(100, 10), _apple(200, 20)], 600
        )
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(
            cursor.emitted_uids,
            ("apple_mail:10", "apple_mail:20", "apple_mail:30"),
        )
        self.assertEqual(cursor.last_uid, "apple_mail:30")

    def test_ring_uses_native_order_key_not_uid_text(self) -> None:
        # "apple_mail:10" sorts before "apple_mail:2" as text; numeric order is 2 then 10.
        new_state = self.store.record_new(
            AppState(),
            [_apple(500, 10), _apple(500, 2)],
            600,
        )
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(cursor.emitted_uids, ("apple_mail:2", "apple_mail:10"))
        self.assertEqual(cursor.last_uid, "apple_mail:10")

    def test_ring_orders_same_date_by_driver_then_native_key(self) -> None:
        # Total order at the same date: driver ASC, then the driver's native key ASC.
        new_state = self.store.record_new(
            AppState(),
            [_outlook(500, "B"), _apple(500, 5), _outlook(500, "A")],
            600,
        )
        self.assertEqual(new_state.cursors["apple_mail"].emitted_uids, ("apple_mail:5",))
        self.assertEqual(
            new_state.cursors["outlook"].emitted_uids,
            ("outlook:A", "outlook:B"),
        )

    def test_record_new_without_emitted_keeps_missing_cursor(self) -> None:
        new_state = self.store.record_new(AppState(), [], 600)
        self.assertEqual(new_state.cursors, {})
        self.assertEqual(new_state.last_run.command, "new")

    def test_record_new_without_emitted_preserves_existing_cursor(self) -> None:
        state = AppState(
            cursors={
                "apple_mail": Cursor(
                    last_date_received=500,
                    last_uid="apple_mail:900",
                    lookback_seconds=300,
                    emitted_uids=("apple_mail:900",),
                )
            }
        )
        new_state = self.store.record_new(state, [], 300, drivers=["apple_mail"])
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(cursor.last_date_received, 500)
        self.assertEqual(cursor.last_uid, "apple_mail:900")
        self.assertEqual(cursor.lookback_seconds, 300)
        self.assertEqual(cursor.emitted_uids, ("apple_mail:900",))

    def test_cursor_never_regresses(self) -> None:
        state = AppState(
            cursors={
                "apple_mail": Cursor(
                    last_date_received=500, last_uid="apple_mail:900", lookback_seconds=900
                )
            }
        )
        new_state = self.store.record_new(state, [_apple(100, 5)], 900)
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(cursor.last_date_received, 500)
        self.assertEqual(cursor.last_uid, "apple_mail:900")
        self.assertEqual(cursor.emitted_uids, ("apple_mail:5",))

    def test_cursor_advances_on_newer_date_and_stores_the_given_lookback(self) -> None:
        # The lookback comes from the current config, not from the state.
        state = AppState(
            cursors={
                "apple_mail": Cursor(
                    last_date_received=500, last_uid="apple_mail:900", lookback_seconds=900
                )
            }
        )
        new_state = self.store.record_new(state, [_apple(600, 5)], 300)
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(cursor.last_date_received, 600)
        self.assertEqual(cursor.last_uid, "apple_mail:5")
        self.assertEqual(cursor.lookback_seconds, 300)

    def test_cursor_advances_on_same_date_with_a_different_uid(self) -> None:
        state = AppState(
            cursors={
                "apple_mail": Cursor(last_date_received=500, last_uid="apple_mail:900")
            }
        )
        new_state = self.store.record_new(state, [_apple(500, 950)], 600)
        cursor = new_state.cursors["apple_mail"]
        self.assertEqual(cursor.last_date_received, 500)
        self.assertEqual(cursor.last_uid, "apple_mail:950")

    def test_custom_command_is_recorded(self) -> None:
        new_state = self.store.record_new(AppState(), [], 600, command="doctor")
        self.assertEqual(new_state.last_run.command, "doctor")

    def test_ring_caps_at_max_and_drops_oldest(self) -> None:
        state = AppState(
            cursors={
                "apple_mail": Cursor(
                    last_date_received=1,
                    last_uid="apple_mail:0",
                    lookback_seconds=600,
                    emitted_uids=tuple(
                        f"apple_mail:{index}" for index in range(MAX_EMITTED_UIDS)
                    ),
                )
            }
        )
        new_state = self.store.record_new(state, [_apple(9999, 9999)], 600)
        ring = new_state.cursors["apple_mail"].emitted_uids
        self.assertEqual(len(ring), MAX_EMITTED_UIDS)
        self.assertNotIn("apple_mail:0", ring)
        self.assertIn(f"apple_mail:{MAX_EMITTED_UIDS - 1}", ring)
        self.assertEqual(ring[-1], "apple_mail:9999")

    def test_ring_does_not_duplicate_an_emitted_uid(self) -> None:
        state = AppState(
            cursors={
                "apple_mail": Cursor(
                    last_date_received=1,
                    last_uid="apple_mail:1",
                    emitted_uids=("apple_mail:1", "apple_mail:2", "apple_mail:3"),
                )
            }
        )
        new_state = self.store.record_new(state, [_apple(400, 2)], 600)
        self.assertEqual(
            new_state.cursors["apple_mail"].emitted_uids,
            ("apple_mail:1", "apple_mail:3", "apple_mail:2"),
        )

    def test_uninstalled_driver_cursor_is_preserved_by_record_new(self) -> None:
        graph = Cursor(last_date_received=50, last_uid="graph:1", lookback_seconds=300)
        state = AppState(cursors={"graph": graph})
        new_state = self.store.record_new(state, [_apple(600, 5)], 600)
        self.assertEqual(new_state.cursors["graph"], graph)
        self.assertEqual(new_state.cursors["apple_mail"].last_uid, "apple_mail:5")


class RunLockTest(unittest.TestCase):
    """Non-blocking flock behaviour (PRD 21.3)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-lock-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"

    def test_ut_st_01_01_lock_path_and_modes(self) -> None:
        """UT-ST-01.01: Lock file is created under locks/; POSIX modes are 0600/0700."""
        self.assertEqual(RunLock(self.home).path, self.home / "locks" / "mailquery.lock")
        lock = RunLock(self.home)
        lock.acquire()
        try:
            self.assertTrue(lock.path.is_file())
            if os.name == "posix":
                self.assertEqual(lock.path.stat().st_mode & 0o777, 0o600)
                self.assertEqual(lock.path.parent.stat().st_mode & 0o777, 0o700)
        finally:
            lock.release()

    def test_ut_st_01_02_second_acquisition_raises_e_locked(self) -> None:
        """UT-ST-01.02: A second acquisition fails with E_LOCKED (exit 5) and a hint."""
        first = RunLock(self.home)
        first.acquire()
        self.addCleanup(first.release)
        second = RunLock(self.home)
        with self.assertRaises(MailqueryError) as caught:
            second.acquire()
        self.assertEqual(caught.exception.code, "E_LOCKED")
        self.assertEqual(caught.exception.exit_code, 5)
        self.assertTrue(caught.exception.hint)

    def test_ut_st_01_03_lock_can_be_taken_again_after_release(self) -> None:
        """UT-ST-01.03: The lock can be acquired again after release."""
        first = RunLock(self.home)
        first.acquire()
        first.release()
        second = RunLock(self.home)
        second.acquire()
        second.release()

    def test_ut_st_01_04_context_manager_releases_on_exit(self) -> None:
        """UT-ST-01.04: Leaving the context manager releases the lock."""
        with RunLock(self.home):
            pass
        with RunLock(self.home):
            pass

    def test_ut_st_01_05_context_manager_releases_on_exception(self) -> None:
        """UT-ST-01.05: An exception inside the context manager still releases the lock."""
        with self.assertRaises(RuntimeError):
            with RunLock(self.home):
                raise RuntimeError("boom")
        with RunLock(self.home):
            pass

    def test_ut_st_01_06_acquire_is_idempotent_per_instance(self) -> None:
        """UT-ST-01.06: Acquiring twice on one instance is a no-op."""
        lock = RunLock(self.home)
        lock.acquire()
        lock.acquire()
        lock.release()
        lock.release()

    def test_ut_st_01_07_release_without_acquire_is_safe(self) -> None:
        """UT-ST-01.07: Releasing a lock that was never acquired is safe."""
        RunLock(self.home).release()


_LOCKED_MESSAGE = "another mailquery run is already in progress"
_EXHAUSTED_HINT = (
    "still held after {retries} retries: {path}; retry later "
    "([runtime.lock] in ~/.mailquery/config.toml sets the retries)"
)
_NO_RETRY_HINT = (
    "wait for the running invocation to finish and retry "
    "(the harness should only retry exit code 5)"
)


class RunLockRetryTest(unittest.TestCase):
    """UT-ST-08: retries of a held run lock with recorded pauses (RF-89, AC-79).

    The held lock is another ``RunLock`` on the same directory; ``sleep`` is
    replaced by a recorder, so no test really sleeps.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mailquery-lock-retry-")
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.pauses_ms: list[int] = []

    def _sleep(self, seconds: float) -> None:
        self.pauses_ms.append(round(seconds * 1000))

    def _hold(self) -> RunLock:
        holder = RunLock(self.home)
        holder.acquire()
        self.addCleanup(holder.release)
        return holder

    def _count_attempts(self) -> mock.MagicMock:
        patcher = mock.patch.object(state_module, "_lock_fd", wraps=state_module._lock_fd)
        attempts = patcher.start()
        self.addCleanup(patcher.stop)
        return attempts

    def _exhaust(self, config: LockConfig) -> tuple[RunLock, MailqueryError, int]:
        self._hold()
        attempts = self._count_attempts()
        waiter = RunLock(self.home, config, sleep=self._sleep)
        with self.assertRaises(MailqueryError) as caught:
            waiter.acquire()
        return waiter, caught.exception, attempts.call_count

    def test_ut_st_08_01_free_lock_is_taken_at_once(self) -> None:
        """UT-ST-08.01: A free lock is taken on the first attempt without sleeping."""
        attempts = self._count_attempts()
        lock = RunLock(self.home, LockConfig(), sleep=self._sleep)
        lock.acquire()
        self.addCleanup(lock.release)
        self.assertEqual(attempts.call_count, 1)
        self.assertEqual(self.pauses_ms, [])

    def test_ut_st_08_02_default_config_retries_five_times_then_e_locked(self) -> None:
        """UT-ST-08.02: Defaults give six attempts, doubling pauses and the exhausted hint."""
        waiter, error, attempts = self._exhaust(LockConfig())
        self.assertEqual(attempts, 6)
        self.assertEqual(self.pauses_ms, [150, 300, 600, 1200, 2400])
        self.assertEqual(error.code, "E_LOCKED")
        self.assertEqual(error.exit_code, 5)
        self.assertEqual(error.message, _LOCKED_MESSAGE)
        self.assertEqual(error.hint, _EXHAUSTED_HINT.format(retries=5, path=waiter.path))

    def test_ut_st_08_03_pauses_are_capped_at_5000_ms(self) -> None:
        """UT-ST-08.03: 1000 ms growing by 3 gives 1000, 3000 and the 5000 ms cap."""
        _, error, attempts = self._exhaust(
            LockConfig(retries=3, initial_delay_ms=1000, backoff_factor=3)
        )
        self.assertEqual(attempts, 4)
        self.assertEqual(self.pauses_ms, [1000, 3000, 5000])
        self.assertEqual(error.code, "E_LOCKED")

    def test_ut_st_08_04_decimal_backoff_factor(self) -> None:
        """UT-ST-08.04: 100 ms growing by 1.5 gives 100, 150 and 225 ms."""
        waiter, error, attempts = self._exhaust(
            LockConfig(retries=3, initial_delay_ms=100, backoff_factor=1.5)
        )
        self.assertEqual(attempts, 4)
        self.assertEqual(self.pauses_ms, [100, 150, 225])
        self.assertEqual(error.hint, _EXHAUSTED_HINT.format(retries=3, path=waiter.path))

    def test_ut_st_08_05_zero_retries_or_no_retry_make_a_single_attempt(self) -> None:
        """UT-ST-08.05: retries = 0 and a lock without retry try once, without pausing."""
        self._hold()
        attempts = self._count_attempts()
        for label, waiter in (
            ("retries = 0", RunLock(self.home, LockConfig(retries=0), sleep=self._sleep)),
            ("no retry", RunLock(self.home, sleep=self._sleep)),
        ):
            with self.subTest(label):
                attempts.reset_mock()
                with self.assertRaises(MailqueryError) as caught:
                    waiter.acquire()
                self.assertEqual(attempts.call_count, 1)
                self.assertEqual(self.pauses_ms, [])
                self.assertEqual(caught.exception.code, "E_LOCKED")
                self.assertEqual(caught.exception.exit_code, 5)
                self.assertEqual(caught.exception.message, _LOCKED_MESSAGE)
                self.assertEqual(caught.exception.hint, _NO_RETRY_HINT)

    def test_ut_st_08_06_lock_released_during_second_pause_is_taken_next(self) -> None:
        """UT-ST-08.06: A lock freed during the second pause is taken on the next attempt."""
        holder = self._hold()
        attempts = self._count_attempts()

        def sleep(seconds: float) -> None:
            self._sleep(seconds)
            if len(self.pauses_ms) == 2:
                holder.release()

        lock = RunLock(self.home, LockConfig(), sleep=sleep)
        lock.acquire()
        self.addCleanup(lock.release)
        self.assertEqual(attempts.call_count, 3)
        self.assertEqual(self.pauses_ms, [150, 300])

    def test_ut_st_08_07_unopenable_lock_file_is_permission_error_without_pause(self) -> None:
        """UT-ST-08.07: A lock file that cannot be opened gives E_PERMISSION at once."""
        RunLock(self.home).path.mkdir(parents=True)
        lock = RunLock(self.home, LockConfig(), sleep=self._sleep)
        with self.assertRaises(MailqueryError) as caught:
            lock.acquire()
        self.assertEqual(caught.exception.code, "E_PERMISSION")
        self.assertEqual(self.pauses_ms, [])

    def test_ut_st_08_08_interrupted_pause_leaves_the_lock_free(self) -> None:
        """UT-ST-08.08: An interrupted pause propagates, closes the descriptor and holds nothing."""
        holder = self._hold()
        opened: list[int] = []
        real_open = os.open

        def recording_open(*args: object, **kwargs: object) -> int:
            fd = real_open(*args, **kwargs)
            opened.append(fd)
            return fd

        def interrupt(seconds: float) -> None:
            raise KeyboardInterrupt

        lock = RunLock(self.home, LockConfig(), sleep=interrupt)
        with mock.patch.object(state_module.os, "open", side_effect=recording_open):
            with self.assertRaises(KeyboardInterrupt):
                lock.acquire()
        self.assertEqual(len(opened), 1)
        with self.assertRaises(OSError):
            os.fstat(opened[0])
        holder.release()
        other = RunLock(self.home)
        other.acquire()
        other.release()

    def test_ut_st_08_09_pauses_are_truncated_to_whole_milliseconds(self) -> None:
        """UT-ST-08.09: 10 ms growing by 1.25 gives 10, 12 and 15 ms (truncated)."""
        _, error, attempts = self._exhaust(
            LockConfig(retries=3, initial_delay_ms=10, backoff_factor=1.25)
        )
        self.assertEqual(attempts, 4)
        self.assertEqual(self.pauses_ms, [10, 12, 15])
        self.assertEqual(error.code, "E_LOCKED")


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
