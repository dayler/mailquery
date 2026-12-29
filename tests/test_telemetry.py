"""Tests for ``[runtime.telemetry]`` configuration and ``mailquery.telemetry``.

Covers UT-CFG-13 (strict validation, exclusion from ``mailquery config`` and
preservation in config rewrites) and the unit part of UT-LOG-07 (record
schema, per-command metrics, structured errors and warnings, JSONL/CSV
writing, rotation with five backups, format isolation and best-effort writes).
Every test uses a temporary home; the real ``~/.mailquery`` is never touched.
"""

from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import re
import shlex
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import mailquery
from mailquery import cli as cli_mod
from mailquery import telemetry as telemetry_module
from mailquery.config import CONFIG_FILENAME, load_config
from mailquery.config_schema import TelemetryConfig
from mailquery.config_writer import (
    CONFIG_KEYS,
    apply_config_change,
    lookup_config_key,
    render_config_toml,
    validate_config_text,
)
from mailquery.errors import MailqueryError
from mailquery.telemetry import (
    BACKUP_COUNT,
    BYTES_PER_MIB,
    CSV_COLUMNS,
    CSV_FILENAME,
    JSONL_FILENAME,
    record_query,
)

TS_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}(?:[+-]\d{2}:\d{2}|Z)$"
)
RECORD_KEYS = [
    "ts",
    "run_id",
    "version",
    "source",
    "command",
    "args",
    "drivers",
    "duration_ms",
    "response_bytes",
    "response_chars",
    "result",
]
SEARCH_SCAN = {"mode": "metadata", "candidates": 7, "messages_read": 0}


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def _search_payload(**overrides):
    payload = {"count": 3, "truncated": False, "scan": dict(SEARCH_SCAN)}
    payload.update(overrides)
    return payload


class TelemetryConfigTests(unittest.TestCase):
    """UT-CFG-13: ``[runtime.telemetry]`` schema, CLI exclusion and preservation."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.home = self.root / "home"
        patcher = mock.patch.dict(
            os.environ, {"HOME": self._tmp.name, "USERPROFILE": self._tmp.name}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(cli_mod.close_logging_handlers)

    def _load_error(self, text: str) -> str:
        with self.assertRaises(MailqueryError) as context:
            validate_config_text(text, home=self.home)
        return context.exception.code

    def _write_config(self, text: str) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / CONFIG_FILENAME).write_text(text, encoding="utf-8")

    def _run_cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        env = {"HOME": str(self.root / "env-home"), "USERPROFILE": str(self.root / "env-home")}
        with (
            mock.patch.dict(os.environ, env),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        return code, out.getvalue(), err.getvalue()

    def test_ut_cfg_13_01_absent_section_yields_defaults(self) -> None:
        self.home.mkdir(parents=True)
        config = load_config(self.home)
        self.assertEqual(config.telemetry, TelemetryConfig(False, "jsonl", 10))
        config = validate_config_text("", home=self.home)
        self.assertEqual(config.telemetry, TelemetryConfig(False, "jsonl", 10))

    def test_ut_cfg_13_02_valid_section_parses(self) -> None:
        text = (
            "[runtime.telemetry]\n"
            'enabled = true\n'
            'format = "csv"\n'
            "max_size_mb = 64\n"
        )
        self.assertEqual(
            validate_config_text(text, home=self.home).telemetry,
            TelemetryConfig(True, "csv", 64),
        )
        self._write_config("[runtime.telemetry]\nenabled = true\n")
        self.assertEqual(
            load_config(self.home).telemetry, TelemetryConfig(True, "jsonl", 10)
        )
        self._write_config("[runtime.telemetry]\nformat = \"jsonl\"\nmax_size_mb = 1\n")
        self.assertEqual(
            load_config(self.home).telemetry, TelemetryConfig(False, "jsonl", 1)
        )
        self._write_config("[runtime.telemetry]\nmax_size_mb = 1024\n")
        self.assertEqual(
            load_config(self.home).telemetry, TelemetryConfig(False, "jsonl", 1024)
        )

    def test_ut_cfg_13_03_unknown_keys_are_rejected(self) -> None:
        self.assertEqual(
            self._load_error('[runtime.telemetry]\npath = "x"\n'),
            "E_CONFIG_INVALID",
        )
        self.assertEqual(
            self._load_error("[runtime]\ntelemetry = 1\n"), "E_CONFIG_INVALID"
        )

    def test_ut_cfg_13_04_invalid_values_are_rejected(self) -> None:
        invalid = [
            "[runtime.telemetry]\nenabled = 1\n",
            '[runtime.telemetry]\nenabled = "true"\n',
            '[runtime.telemetry]\nformat = "tsv"\n',
            "[runtime.telemetry]\nformat = 1\n",
            "[runtime.telemetry]\nmax_size_mb = true\n",
            "[runtime.telemetry]\nmax_size_mb = 0\n",
            "[runtime.telemetry]\nmax_size_mb = 1025\n",
            '[runtime.telemetry]\nmax_size_mb = "10"\n',
            "[runtime.telemetry]\nmax_size_mb = 1.5\n",
        ]
        for text in invalid:
            with self.subTest(text=text):
                self.assertEqual(self._load_error(text), "E_CONFIG_INVALID")

    def test_ut_cfg_13_05_config_cli_excludes_telemetry(self) -> None:
        code, stdout, stderr = self._run_cli("config", "list", "--json")
        self.assertEqual(code, 0, f"{stdout} {stderr}")
        payload = json.loads(stdout)
        keys = [option["key"] for option in payload["options"]]
        self.assertEqual(len(keys), 19)
        self.assertFalse(any("telemetry" in key for key in keys))
        self.assertFalse(any(key.startswith("runtime.telemetry") for key in CONFIG_KEYS))
        with self.assertRaises(MailqueryError) as context:
            lookup_config_key("runtime.telemetry.enabled")
        self.assertEqual(context.exception.code, "E_CONFIG_INVALID")

        code, stdout, stderr = self._run_cli(
            "config", "get", "runtime.telemetry.enabled"
        )
        self.assertEqual(code, 2, f"{stdout} {stderr}")
        self.assertEqual(json.loads(stdout)["code"], "E_CONFIG_INVALID")

        code, stdout, stderr = self._run_cli(
            "config", "set", "runtime.telemetry.enabled", "true"
        )
        self.assertEqual(code, 2, f"{stdout} {stderr}")
        self.assertEqual(json.loads(stdout)["code"], "E_CONFIG_INVALID")
        self.assertFalse((self.home / CONFIG_FILENAME).exists())

    def test_ut_cfg_13_06_writer_preserves_telemetry_on_rewrites(self) -> None:
        document = {
            "commands": {"search": {"default_limit": 30}},
            "runtime": {"telemetry": {"max_size_mb": 42, "enabled": True, "format": "csv"}},
        }
        text = render_config_toml(document)
        self.assertIn("[runtime.telemetry]", text)
        self.assertLess(text.index("enabled = true"), text.index('format = "csv"'))
        self.assertLess(text.index('format = "csv"'), text.index("max_size_mb = 42"))
        self.assertEqual(
            validate_config_text(text, home=self.home).telemetry,
            TelemetryConfig(True, "csv", 42),
        )
        apply_config_change(self.home, text)
        raw = json.loads(json.dumps(document))
        raw["commands"]["search"]["default_limit"] = 40
        raw["runtime"]["logging"] = {"level": "debug"}
        rewritten = render_config_toml(raw)
        apply_config_change(self.home, rewritten)
        stored = (self.home / CONFIG_FILENAME).read_text(encoding="utf-8")
        self.assertIn("[runtime.telemetry]", stored)
        self.assertIn("enabled = true", stored)
        self.assertIn('format = "csv"', stored)
        self.assertIn("max_size_mb = 42", stored)
        self.assertEqual(
            load_config(self.home).telemetry, TelemetryConfig(True, "csv", 42)
        )
        self.assertEqual(load_config(self.home).search.default_limit, 40)

        invalid = (
            "[commands.search]\ndefault_limit = 50\n"
            '[runtime.telemetry]\nformat = "xml"\n'
        )
        with self.assertRaises(MailqueryError) as context:
            apply_config_change(self.home, invalid)
        self.assertEqual(context.exception.code, "E_CONFIG_INVALID")
        self.assertIn("max_size_mb = 42", (self.home / CONFIG_FILENAME).read_text(encoding="utf-8"))


class _TelemetryCase(unittest.TestCase):
    """Temporary application home with a clean ``MAILQUERY_CALLER``."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.home = self.root / "home"
        self.logs = self.home / "logs"
        patcher = mock.patch.dict(
            os.environ, {"HOME": self._tmp.name, "USERPROFILE": self._tmp.name}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("MAILQUERY_CALLER", None)

    def _record(self, **overrides):
        options = {
            "home": self.home,
            "command": "search",
            "args": ["search", "--since", "7d"],
            "drivers": ["driver_one"],
            "duration_ms": 25,
            "stdout_text": '{"ok":true}\n',
            "exit_code": 0,
            "code": "OK",
            "errors": (),
            "warnings": (),
            "payload": _search_payload(),
            "telemetry": TelemetryConfig(True, "jsonl", 10),
        }
        options.update(overrides)
        record_query(**options)

    def _records(self, name: str = JSONL_FILENAME):
        path = self.logs / name
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
        ]


class JsonlRecordTests(_TelemetryCase):
    """UT-LOG-07 unit: JSONL record shape, extraction and per-command metrics."""

    def test_ut_log_07_01_record_shape_and_exact_keys(self) -> None:
        stdout_text = '{"body":"a\u00f1b"}\n'
        self._record(
            args=["--compact", "search", "say \"hi\""],
            drivers=["driver_one", "driver_two", "driver_one"],
            duration_ms=17,
            stdout_text=stdout_text,
        )
        path = self.logs / JSONL_FILENAME
        self.assertTrue(path.exists())
        if os.name == "posix":
            self.assertEqual(_mode(self.logs), 0o700)
            self.assertEqual(_mode(path), 0o600)
        records = self._records()
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(list(record.keys()), RECORD_KEYS)
        self.assertRegex(record["ts"], TS_RE)
        self.assertEqual(record["run_id"], "-")
        self.assertEqual(record["version"], mailquery.__version__)
        self.assertEqual(record["source"], "cli")
        self.assertEqual(record["command"], "search")
        self.assertEqual(record["args"], ["--compact", "search", 'say "hi"'])
        self.assertEqual(record["drivers"], ["driver_one", "driver_two"])
        self.assertEqual(record["duration_ms"], 17)
        self.assertEqual(record["response_bytes"], len(stdout_text.encode("utf-8")))
        self.assertEqual(record["response_chars"], len(stdout_text))
        self.assertEqual(record["response_chars"], len(stdout_text.encode("utf-8")) - 1)
        result = record["result"]
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["code"], "OK")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["count"], 3)
        self.assertIs(result["truncated"], False)
        self.assertEqual(result["scan"], SEARCH_SCAN)
        for forbidden in ("ok", "backend", "parsed_args"):
            self.assertNotIn(forbidden, record)
            self.assertNotIn(forbidden, result)

    def test_ut_log_07_02_run_id_comes_from_logging_setup(self) -> None:
        with mock.patch.object(telemetry_module, "current_run_id", return_value="abc123def456"):
            self._record()
        self.assertEqual(self._records()[0]["run_id"], "abc123def456")

    def test_ut_log_07_03_source_is_derived_from_mailquery_caller(self) -> None:
        with mock.patch.dict(os.environ, {"MAILQUERY_CALLER": "mcp"}):
            self._record()
        with mock.patch.dict(os.environ, {"MAILQUERY_CALLER": "MCP"}):
            self._record()
        self._record()
        sources = [record["source"] for record in self._records()]
        self.assertEqual(sources, ["mcp", "cli", "cli"])

    def test_ut_log_07_04_search_count_only_omits_truncated(self) -> None:
        self._record(payload={"count": 9, "scan": dict(SEARCH_SCAN)})
        result = self._records()[0]["result"]
        self.assertEqual(result["count"], 9)
        self.assertNotIn("truncated", result)
        self.assertEqual(result["scan"], SEARCH_SCAN)

    def test_ut_log_07_05_new_metrics(self) -> None:
        self._record(command="new", payload={"count": 4, "truncated": True})
        result = self._records()[0]["result"]
        self.assertEqual(result["count"], 4)
        self.assertIs(result["truncated"], True)
        self.assertNotIn("scan", result)

    def test_ut_log_07_06_show_metrics_add_optional_counts(self) -> None:
        self._record(
            command="show",
            payload={"messages": [{"uid": "a"}, {"uid": "b"}], "failed": [], "not_delivered": []},
        )
        self._record(
            command="show",
            payload={
                "messages": [{"uid": "a"}],
                "failed": [{"uid": "b"}],
                "not_delivered": ["c", "d"],
            },
        )
        first, second = (record["result"] for record in self._records())
        self.assertEqual(first["count"], 2)
        self.assertNotIn("failed_count", first)
        self.assertNotIn("not_delivered_count", first)
        self.assertEqual(second["count"], 1)
        self.assertEqual(second["failed_count"], 1)
        self.assertEqual(second["not_delivered_count"], 2)

    def test_ut_log_07_07_attachment_metrics(self) -> None:
        payload = {
            "count": 2,
            "attachments": [
                {"index": 1, "cached": True, "size_bytes": 10},
                {"index": 2, "cached": False, "size_bytes": 5},
            ],
        }
        self._record(command="attachment", payload=payload)
        result = self._records()[0]["result"]
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["cached_count"], 1)
        self.assertEqual(result["attachments_bytes"], 15)

    def test_ut_log_07_08_mailboxes_metrics(self) -> None:
        self._record(command="mailboxes", payload={"accounts": [{}, {}]})
        self.assertEqual(self._records()[0]["result"]["count"], 2)

    def test_ut_log_07_09_doctor_metrics_count_failed_checks(self) -> None:
        payload = {
            "checks": [{"ok": True}, {"ok": False}],
            "plugins": [
                {"driver": "driver_one", "checks": [{"ok": False}, {"ok": True}]},
                {"driver": "driver_two", "checks": [{"ok": False}]},
            ],
        }
        self._record(command="doctor", payload=payload)
        self.assertEqual(self._records()[0]["result"]["failed_checks"], 3)

    def test_ut_log_07_10_error_result_extracts_structured_codes(self) -> None:
        self._record(
            command="show",
            exit_code=4,
            code="E_TIME_OUT_OF_RANGE",
            errors=[
                "core [E_TIME_OUT_OF_RANGE]: out of range",
                "driver_one [E_PLUGIN_FAILED|E_PLUGIN_CODE]: failed",
                "driver_two [E_IO]: unreadable",
            ],
            payload=_search_payload(),
        )
        result = self._records()[0]["result"]
        self.assertEqual(result["exit_code"], 4)
        self.assertEqual(result["code"], "E_TIME_OUT_OF_RANGE")
        self.assertEqual(
            result["errors"],
            [
                "core:E_TIME_OUT_OF_RANGE",
                "driver_one:E_PLUGIN_FAILED|E_PLUGIN_CODE",
                "driver_two:E_IO",
            ],
        )
        self.assertNotIn("count", result)
        self.assertNotIn("scan", result)

    def test_ut_log_07_11_error_code_and_lines_fall_back_to_payload(self) -> None:
        self._record(
            exit_code=5,
            code="OK",
            payload={"code": "E_LOCKED", "errors": ["core [E_LOCKED]: locked"]},
        )
        result = self._records()[0]["result"]
        self.assertEqual(result["code"], "E_LOCKED")
        self.assertEqual(result["errors"], ["core:E_LOCKED"])

    def test_ut_log_07_12_error_inputs_accept_objects_and_structured_forms(self) -> None:
        plugin_error = SimpleNamespace(
            code="E_PLUGIN_FAILED", source="driver_one", plugin_code="E_EXTRA"
        )
        self._record(
            exit_code=1,
            code="E_INTERNAL",
            errors=[
                MailqueryError("E_LOCKED", "locked"),
                plugin_error,
                "driver_two:E_IO|E_EXTRA",
                "E_BAD_FILTER",
                "",
            ],
        )
        self.assertEqual(
            self._records()[0]["result"]["errors"],
            [
                "core:E_LOCKED",
                "driver_one:E_PLUGIN_FAILED|E_EXTRA",
                "driver_two:E_IO|E_EXTRA",
                "core:E_BAD_FILTER",
            ],
        )

    def test_ut_log_07_13_warnings_are_extracted_and_deduplicated(self) -> None:
        self._record(
            warnings=[
                "W_PLUGIN_UNAVAILABLE: driver_one [E_PLUGIN_INCOMPATIBLE|E_OS]: incompatible",
                "W_COSTLY_SCAN: read 150 bodies in 3.2 s; filter these results",
                "W_PLUGIN_UNAVAILABLE: driver_two [E_PLUGIN_FAILED]: failed",
                "W_COSTLY_SCAN: read 160 bodies in 3.5 s; filter these results",
                "W_SCOPE_EXPANDED: searched extra mailbox(es) outside config.toml: A",
                "W_PLUGIN_UNAVAILABLE: driver_one [E_PLUGIN_INCOMPATIBLE|E_OS]: incompatible",
                "W_COSTLY_SCAN (2): read 150 bodies in 3.2 s, read 160 bodies in 3.5 s",
                "a warning without a code",
            ]
        )
        result = self._records()[0]["result"]
        self.assertEqual(
            result["warnings"],
            [
                "W_PLUGIN_UNAVAILABLE:driver_one:E_PLUGIN_INCOMPATIBLE|E_OS",
                "W_COSTLY_SCAN",
                "W_PLUGIN_UNAVAILABLE:driver_two:E_PLUGIN_FAILED",
                "W_SCOPE_EXPANDED",
            ],
        )

    def test_ut_log_07_14_degraded_plugin_warnings_are_not_lost(self) -> None:
        self._record(
            warnings=[
                "W_PLUGIN_UNAVAILABLE: driver_one [E_PLUGIN_FAILED]: first",
                "W_PLUGIN_UNAVAILABLE: driver_two [E_PLUGIN_INCOMPATIBLE]: second",
                "W_PLUGIN_UNAVAILABLE: driver_three [E_PLUGIN_FAILED|E_CODE]: third",
            ]
        )
        self.assertEqual(
            self._records()[0]["result"]["warnings"],
            [
                "W_PLUGIN_UNAVAILABLE:driver_one:E_PLUGIN_FAILED",
                "W_PLUGIN_UNAVAILABLE:driver_two:E_PLUGIN_INCOMPATIBLE",
                "W_PLUGIN_UNAVAILABLE:driver_three:E_PLUGIN_FAILED|E_CODE",
            ],
        )

    def test_ut_log_07_15_malformed_warning_falls_back_to_its_code(self) -> None:
        self._record(
            warnings=[
                "W_PLUGIN_UNAVAILABLE: no bracket here",
                "W_PLUGIN_UNAVAILABLE: driver_one []: empty bracket",
                42,
            ]
        )
        self.assertEqual(
            self._records()[0]["result"]["warnings"],
            ["W_PLUGIN_UNAVAILABLE"],
        )

    def test_ut_log_07_16_unknown_command_and_missing_scan_have_no_metrics(self) -> None:
        self._record(command="other", payload={"count": 1})
        self.assertEqual(self._records()[0]["result"]["exit_code"], 0)
        self.assertNotIn("count", self._records()[0]["result"])
        self._record(command="search", payload={"count": 2})
        self.assertEqual(self._records()[1]["result"]["scan"]["mode"], "")

    def test_ut_log_07_17_empty_drivers_and_non_sequence_metrics_are_safe(self) -> None:
        self._record(drivers=["", "driver_one", "driver_one"], payload={"count": "bad"})
        record = self._records()[0]
        self.assertEqual(record["drivers"], ["driver_one"])
        self.assertEqual(record["result"]["count"], 0)

    def test_ut_log_07_18_fallbacks_handle_unexpected_payload_shapes(self) -> None:
        self._record(exit_code=1, code="OK", payload={"code": "bad"})
        self._record(
            exit_code=1,
            code="E_INTERNAL",
            errors=[SimpleNamespace()],
        )
        self._record(command="mailboxes", payload={"count": 5})
        self._record(command="doctor", payload={"checks": "bad", "plugins": {}})
        self._record(payload=_search_payload(count=True))
        records = self._records()
        self.assertEqual(records[0]["result"]["code"], "E_INTERNAL")
        self.assertEqual(records[0]["result"]["errors"], [])
        self.assertEqual(records[1]["result"]["errors"], [])
        self.assertEqual(records[2]["result"]["count"], 5)
        self.assertEqual(records[3]["result"]["failed_checks"], 0)
        self.assertEqual(records[4]["result"]["count"], 0)


class CsvRecordTests(_TelemetryCase):
    """UT-LOG-07 unit: CSV header, RFC 4180 row, isolation and header on zero bytes."""

    def test_ut_log_07_20_csv_header_and_row_round_trip(self) -> None:
        stdout_text = '{"body":"a\u00f1, b"}\n'
        args = ["search", "--since", "7d", 'say "hi", ok']
        self._record(
            args=args,
            drivers=["driver_one", "driver_two"],
            duration_ms=31,
            stdout_text=stdout_text,
            telemetry=TelemetryConfig(True, "csv", 10),
        )
        path = self.logs / CSV_FILENAME
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(",".join(CSV_COLUMNS) + "\n"))
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("\n"))
        if os.name == "posix":
            self.assertEqual(_mode(path), 0o600)
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(rows[0], list(CSV_COLUMNS))
        self.assertEqual(len(rows), 2)
        row = rows[1]
        self.assertEqual(len(row), 11)
        self.assertRegex(row[0], TS_RE)
        self.assertEqual(row[1], "-")
        self.assertEqual(row[2], mailquery.__version__)
        self.assertEqual(row[3], "cli")
        self.assertEqual(row[4], "search")
        self.assertEqual(row[5], shlex.join(args))
        self.assertEqual(row[6], "driver_one,driver_two")
        self.assertEqual(row[7], "31")
        self.assertEqual(row[8], str(len(stdout_text.encode("utf-8"))))
        self.assertEqual(row[9], str(len(stdout_text)))
        result = json.loads(row[10])
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["code"], "OK")
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["scan"], SEARCH_SCAN)
        self.assertEqual(row[10], json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        self.assertNotIn(", ", row[10])

    def test_ut_log_07_21_header_is_written_for_empty_file(self) -> None:
        self.logs.mkdir(parents=True)
        path = self.logs / CSV_FILENAME
        path.write_text("", encoding="utf-8")
        self._record(telemetry=TelemetryConfig(True, "csv", 10))
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], ",".join(CSV_COLUMNS))

    def test_ut_log_07_22_formats_do_not_touch_each_other(self) -> None:
        self._record()
        self.assertFalse((self.logs / CSV_FILENAME).exists())
        csv_path = self.logs / CSV_FILENAME
        self._record(telemetry=TelemetryConfig(True, "csv", 10))
        csv_content = csv_path.read_bytes()
        self.assertEqual(len(self._records(JSONL_FILENAME)), 1)
        self._record(args=["search", "--since", "2w"])
        self.assertEqual(csv_path.read_bytes(), csv_content)
        self.assertEqual(len(self._records(JSONL_FILENAME)), 2)
        fresh = self.root / "csv-only"
        record_query(
            home=fresh,
            command="new",
            args=["new"],
            drivers=["driver_one"],
            duration_ms=1,
            stdout_text="{}\n",
            payload={"count": 0, "truncated": False},
            telemetry=TelemetryConfig(True, "csv", 10),
        )
        self.assertFalse((fresh / "logs" / JSONL_FILENAME).exists())
        self.assertTrue((fresh / "logs" / CSV_FILENAME).exists())

    def test_ut_log_07_23_header_is_repeated_after_rotation(self) -> None:
        with mock.patch.object(telemetry_module, "BYTES_PER_MIB", 100):
            for index in range(3):
                self._record(
                    args=["search", f"event{index}"],
                    telemetry=TelemetryConfig(True, "csv", 1),
                )
        header = ",".join(CSV_COLUMNS) + "\n"
        active = (self.logs / CSV_FILENAME).read_text(encoding="utf-8")
        backup_one = (self.logs / f"{CSV_FILENAME}.1").read_text(encoding="utf-8")
        backup_two = (self.logs / f"{CSV_FILENAME}.2").read_text(encoding="utf-8")
        for text in (active, backup_one, backup_two):
            self.assertTrue(text.startswith(header))
            self.assertTrue(text.endswith("\n"))
        self.assertNotIn("event0", active)
        self.assertIn("event2", active)
        self.assertIn("event1", backup_one)
        self.assertIn("event0", backup_two)


class RotationTests(_TelemetryCase):
    """UT-LOG-07 unit: rotation threshold, five backups and empty-file guard."""

    def test_ut_log_07_30_constants_match_the_contract(self) -> None:
        self.assertEqual(BYTES_PER_MIB, 1_048_576)
        self.assertEqual(BACKUP_COUNT, 5)
        self.assertEqual(len(CSV_COLUMNS), 11)

    def test_ut_log_07_31_rotation_keeps_five_backups(self) -> None:
        with mock.patch.object(telemetry_module, "BYTES_PER_MIB", 50):
            for index in range(7):
                self._record(
                    args=["search", f"event{index}"],
                    telemetry=TelemetryConfig(True, "jsonl", 1),
                )
        names = sorted(path.name for path in self.logs.iterdir())
        self.assertEqual(
            names,
            [
                JSONL_FILENAME,
                f"{JSONL_FILENAME}.1",
                f"{JSONL_FILENAME}.2",
                f"{JSONL_FILENAME}.3",
                f"{JSONL_FILENAME}.4",
                f"{JSONL_FILENAME}.5",
            ],
        )
        active = self._records()[0]["args"][1]
        self.assertEqual(active, "event6")
        for index in range(1, 6):
            record = self._records(f"{JSONL_FILENAME}.{index}")[0]
            self.assertEqual(record["args"][1], f"event{6 - index}")

    def test_ut_log_07_32_threshold_is_strictly_greater_than_limit(self) -> None:
        self._record(telemetry=TelemetryConfig(True, "jsonl", 1))
        first_path = self.logs / JSONL_FILENAME
        first = first_path.read_text(encoding="utf-8")
        line_length = len(first.encode("utf-8"))

        with mock.patch.object(telemetry_module, "BYTES_PER_MIB", 2 * line_length):
            self._record(telemetry=TelemetryConfig(True, "jsonl", 1))
        self.assertFalse((self.logs / f"{JSONL_FILENAME}.1").exists())
        self.assertEqual(len(self._records()), 2)

        second_home = self.root / "second"
        base = {
            "home": second_home,
            "command": "search",
            "args": ["search", "--since", "7d"],
            "drivers": ["driver_one"],
            "duration_ms": 25,
            "stdout_text": '{"ok":true}\n',
            "payload": _search_payload(),
            "telemetry": TelemetryConfig(True, "jsonl", 1),
        }
        record_query(**base)
        second_path = second_home / "logs" / JSONL_FILENAME
        body_length = len(second_path.read_text(encoding="utf-8").encode("utf-8"))
        with mock.patch.object(telemetry_module, "BYTES_PER_MIB", 2 * body_length - 1):
            record_query(**base)
        self.assertTrue((second_home / "logs" / f"{JSONL_FILENAME}.1").exists())
        self.assertEqual(
            len((second_path).read_text(encoding="utf-8").splitlines()), 1
        )

    def test_ut_log_07_33_empty_file_is_not_rotated(self) -> None:
        self.logs.mkdir(parents=True)
        path = self.logs / JSONL_FILENAME
        path.write_text("", encoding="utf-8")
        with mock.patch.object(telemetry_module, "BYTES_PER_MIB", 1):
            self._record(telemetry=TelemetryConfig(True, "jsonl", 1))
        self.assertFalse((self.logs / f"{JSONL_FILENAME}.1").exists())
        self.assertEqual(len(self._records()), 1)


class BestEffortTests(_TelemetryCase):
    """UT-LOG-07 unit: I/O and rotation errors are swallowed."""

    def test_ut_log_07_40_write_error_is_ignored(self) -> None:
        with mock.patch.object(
            telemetry_module.os, "open", side_effect=OSError("denied")
        ):
            self._record()
        self.assertFalse((self.logs / JSONL_FILENAME).exists())

    def test_ut_log_07_41_rotation_error_is_ignored(self) -> None:
        self._record()
        path = self.logs / JSONL_FILENAME
        before = path.read_bytes()
        with (
            mock.patch.object(telemetry_module, "BYTES_PER_MIB", 1),
            mock.patch.object(
                telemetry_module.os, "replace", side_effect=OSError("denied")
            ),
        ):
            self._record()
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.logs / f"{JSONL_FILENAME}.1").exists())

    def test_ut_log_07_42_unusable_home_is_ignored(self) -> None:
        self.home.mkdir(parents=True)
        (self.home / "logs").write_text("not a directory", encoding="utf-8")
        self._record(telemetry=TelemetryConfig(True, "csv", 10))
        self.assertTrue((self.home / "logs").is_file())
        self.assertFalse((self.home / "logs" / CSV_FILENAME).exists())

    def test_ut_log_07_43_invalid_format_falls_back_to_jsonl(self) -> None:
        self._record(telemetry=TelemetryConfig(True, "other", 10))
        self.assertTrue((self.logs / JSONL_FILENAME).exists())
        self.assertFalse((self.logs / CSV_FILENAME).exists())

    def test_ut_log_07_44_size_error_treats_file_as_empty(self) -> None:
        self.logs.mkdir(parents=True)
        path = self.logs / JSONL_FILENAME
        path.write_text("", encoding="utf-8")
        with (
            mock.patch.object(Path, "exists", return_value=True),
            mock.patch.object(Path, "stat", side_effect=OSError("denied")),
            mock.patch.object(Path, "mkdir", return_value=None),
        ):
            self._record()
        self.assertEqual(len(self._records()), 1)


if __name__ == "__main__":
    unittest.main()
