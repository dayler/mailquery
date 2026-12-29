"""Tests for the MCP server over stdio: protocol, tools, arguments and calls.

Covers UT-MCP-01 to UT-MCP-08 with an in-process server and a substituted tool
runner. The real subprocess runner is exercised with ``subprocess.run``
replaced; the process-level cases (UT-MCP-09 to UT-MCP-12) live in the same
file and require ``mailquery mcp serve``. UT-MCP-13 covers a busy run lock,
in process and with the real server.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import json
import os
import sqlite3
import subprocess
import sys
import shutil
import tempfile
import threading
import time
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from mailquery import __version__, _platform, cli as cli_mod, mcp_server
from mailquery.backends.registry import BackendRegistry
from mailquery.errors import MailqueryError
from mailquery.mcp_server import (
    LATEST_PROTOCOL_VERSION,
    PROTOCOL_VERSIONS,
    SERVER_INSTRUCTIONS,
    TOOL_NAMES,
    SubprocessToolRunner,
    ToolOutcome,
    build_argv,
    serve,
    tool_definitions,
)
from mailquery.plugins import PLUGIN_API
from mailquery.search import MAILBOX_FIELDS, SEARCH_ROW_FIELDS, SHOW_FIELDS
from mailquery_plugins.apple_mail import AppleMailBackend
from tests.fakes.plugin import FakeEntryPoint
from tests.show_helpers import shown_message

_REPO_ROOT = Path(__file__).resolve().parents[1]
_TOOL_NAMES = ("search", "new", "show", "attachment", "mailboxes", "doctor")
_APPLE_MAIL_CONFIG = (
    '[scope."apple_mail:iCloud (fixture@icloud.com)"]\nmailbox_list = ["Facturas", "Archivo"]\n'
    '[scope."apple_mail:Gmail (fixture@gmail.com)"]\n[scope."apple_mail:On My Device"]\n'
)


def _apple_mail_entry(fixture) -> FakeEntryPoint:
    """Entry point of the real Apple Mail plugin over the fixture store, run inline."""
    def factory(context):
        backend = AppleMailBackend(context, mail_root=fixture.mail_root,
                                   accounts_db=fixture.accounts_db)
        backend.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
        return backend
    factory.driver, factory.plugin_api = "apple_mail", PLUGIN_API
    factory.capabilities, factory.native_order = dict(AppleMailBackend.capabilities), "numeric"
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("apple_mail", plugin=factory, version="3.0.0")


class RecordingRunner:
    """Substituted runner that records every argv and returns a fixed outcome."""

    def __init__(self, stdout: str = '{"ok": true}\n', exit_code: int = 0) -> None:
        self.stdout = stdout
        self.exit_code = exit_code
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        return ToolOutcome(self.stdout, self.exit_code, 1)


class SequenceRunner:
    """Runner that returns one prepared outcome per call."""

    def __init__(self, outcomes) -> None:
        self.outcomes = list(outcomes)
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        if self.outcomes:
            return self.outcomes.pop(0)
        return ToolOutcome('{"ok": true}\n', 0, 1)


class OrderedRunner:
    """Runner that records when each call starts and ends."""

    def __init__(self) -> None:
        self.events: list[str] = []

    def run(self, argv):
        self.events.append("start")
        time.sleep(0.01)
        self.events.append("end")
        return ToolOutcome('{"ok": true}\n', 0, 1)


def _session_text(text: str, runner=None):
    """Serve raw protocol text and return the exit code, replies and raw output."""
    stdout = io.StringIO()
    code = serve(io.StringIO(text), stdout, runner=runner or RecordingRunner())
    raw = stdout.getvalue()
    replies = [json.loads(line) for line in raw.splitlines()] if raw else []
    return code, replies, raw


def _session_bytes(data: bytes, runner=None):
    """Serve raw protocol bytes through a strict UTF-8 text stream."""
    stdin = io.TextIOWrapper(
        io.BytesIO(data), encoding="utf-8", errors="strict", newline=""
    )
    stdout = io.StringIO()
    code = serve(stdin, stdout, runner=runner or RecordingRunner())
    raw = stdout.getvalue()
    replies = [json.loads(line) for line in raw.splitlines()] if raw else []
    return code, replies, raw


def _session(messages, runner=None):
    text = "".join(json.dumps(message) + "\n" for message in messages)
    return _session_text(text, runner)


def _request(request_id, method, params=None):
    message = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


def _call(name, arguments=None, request_id=1):
    params = {"name": name}
    if arguments is not None:
        params["arguments"] = arguments
    return _request(request_id, "tools/call", params)


def _tool_text(reply) -> str:
    return reply["result"]["content"][0]["text"]


def _tool_json(reply) -> dict:
    return json.loads(_tool_text(reply))


def _error_payload(tool: str, code: str = "E_USAGE") -> dict:
    return MailqueryError(code, "message", "hint").to_payload(tool)


class _ServerCase(unittest.TestCase):
    def assert_single_line(self, raw: str) -> None:
        self.assertTrue(raw.endswith("\n"), raw)
        self.assertEqual(len(raw.splitlines()), 1, raw)
        self.assertNotIn("\r", raw)


class TransportTests(_ServerCase):
    """UT-MCP-01 — transport and JSON-RPC messages."""

    def test_ut_mcp_01_01_response_is_one_json_object_line(self) -> None:
        """UT-MCP-01.01: one JSON-RPC 2.0 object per line and nothing else on stdout."""
        code, replies, raw = _session([_request(1, "ping")])
        self.assertEqual(code, 0)
        self.assertEqual(replies, [{"jsonrpc": "2.0", "id": 1, "result": {}}])
        self.assert_single_line(raw)

    def test_ut_mcp_01_02_crlf_line_is_handled_like_lf(self) -> None:
        """UT-MCP-01.02: a CRLF-terminated line is handled like an LF one."""
        message = (json.dumps(_request(2, "ping")) + "\r\n").encode("utf-8")
        code, replies, _ = _session_bytes(message)
        self.assertEqual(code, 0)
        self.assertEqual(replies[0]["id"], 2)

    def test_ut_mcp_01_03_parse_error_and_invalid_utf8(self) -> None:
        """UT-MCP-01.03: invalid JSON or invalid UTF-8 ⇒ -32700 with null id."""
        _, replies, _ = _session_text("not json\n")
        self.assertEqual(replies[0]["error"]["code"], -32700)
        self.assertIsNone(replies[0]["id"])
        data = b"\xff\n" + (json.dumps(_request(2, "ping")) + "\n").encode("utf-8")
        code, replies, _ = _session_bytes(data)
        self.assertEqual(code, 0)
        self.assertEqual(len(replies), 2)
        self.assertEqual(replies[0]["error"]["code"], -32700)
        self.assertIsNone(replies[0]["id"])
        self.assertEqual(replies[1]["id"], 2)

    def test_ut_mcp_01_04_request_without_method_and_empty_batch(self) -> None:
        """UT-MCP-01.04: a request without method and an empty array ⇒ -32600."""
        _, replies, _ = _session([{"jsonrpc": "2.0", "id": 3}])
        self.assertEqual(replies[0]["error"]["code"], -32600)
        self.assertEqual(replies[0]["id"], 3)
        _, replies, _ = _session([[]])
        self.assertEqual(replies[0]["error"]["code"], -32600)
        self.assertIsNone(replies[0]["id"])

    def test_ut_mcp_01_05_unknown_method_returns_32601(self) -> None:
        """UT-MCP-01.05: an unknown method ⇒ -32601 with the request id."""
        _, replies, _ = _session([_request(7, "unknown/method")])
        self.assertEqual(replies[0]["error"]["code"], -32601)
        self.assertEqual(replies[0]["id"], 7)

    def test_ut_mcp_01_06_batches_and_their_order(self) -> None:
        """UT-MCP-01.06: batch replies keep the order; notifications-only batches are silent."""
        batch = [_request(1, "ping"), _request(2, "ping")]
        _, replies, raw = _session([batch])
        self._assert_batch(replies, [1, 2])
        _, replies, raw = _session([[{"jsonrpc": "2.0", "method": "notifications/initialized"}]])
        self.assertEqual((replies, raw), ([], ""))
        _, replies, _ = _session([[1]])
        self.assertEqual(replies[0][0]["error"]["code"], -32600)
        self.assertIsNone(replies[0][0]["id"])

    def _assert_batch(self, replies, ids) -> None:
        self.assertIsInstance(replies, list)
        self.assertEqual(len(replies), 1)
        self.assertEqual([reply["id"] for reply in replies[0]], ids)

    def test_ut_mcp_01_07_notifications_get_no_response(self) -> None:
        """UT-MCP-01.07: known and unknown notifications produce no response."""
        messages = [
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "method": "notifications/cancelled"},
            {"jsonrpc": "2.0", "method": "notifications/other"},
        ]
        code, replies, raw = _session(messages)
        self.assertEqual((code, replies, raw), (0, [], ""))

    def test_ut_mcp_01_08_tools_list_before_initialize_matches_after(self) -> None:
        """UT-MCP-01.08: tools/list before initialize returns the same result."""
        _, before, _ = _session([_request(1, "tools/list")])
        _, after, _ = _session([_request(1, "initialize", {}), _request(2, "tools/list")])
        self.assertEqual(before[0]["result"], after[1]["result"])

    def test_ut_mcp_01_09_byte_streams_write_lf_only(self) -> None:
        """UT-MCP-01.09: streams built from bytes write LF without CR on any platform."""
        raw_in = io.BytesIO(
            (json.dumps(_request(1, "ping")) + "\n" + json.dumps(_request(2, "ping")) + "\n").encode()
        )
        stdin = io.TextIOWrapper(raw_in, encoding="utf-8", newline="")
        raw_out = io.BytesIO()
        stdout = io.TextIOWrapper(raw_out, encoding="utf-8", newline="")
        code = serve(stdin, stdout, runner=RecordingRunner())
        stdout.flush()
        self.assertEqual(code, 0)
        data = raw_out.getvalue()
        self.assertNotIn(b"\r", data)
        self.assertTrue(data.endswith(b"\n"))
        self.assertEqual(len(data.splitlines()), 2)


class InitializeTests(_ServerCase):
    """UT-MCP-02 — initialize and ping."""

    def initialize(self, params):
        _, replies, _ = _session([_request(1, "initialize", params)])
        return replies[0]["result"]

    def test_ut_mcp_02_01_server_info_and_capabilities(self) -> None:
        """UT-MCP-02.01: serverInfo and capabilities.tools without listChanged."""
        result = self.initialize({"protocolVersion": "2025-06-18"})
        self.assertEqual(result["serverInfo"], {"name": "mailquery", "version": __version__})
        self.assertEqual(result["capabilities"], {"tools": {}})
        self.assertNotIn("listChanged", result["capabilities"]["tools"])
        self.assertEqual(result["instructions"], SERVER_INSTRUCTIONS)

    def test_ut_mcp_02_02_supported_versions_are_echoed(self) -> None:
        """UT-MCP-02.02: every supported version is echoed back."""
        for version in PROTOCOL_VERSIONS:
            with self.subTest(version=version):
                self.assertEqual(self.initialize({"protocolVersion": version})["protocolVersion"], version)

    def test_ut_mcp_02_03_unsupported_or_missing_version_uses_latest(self) -> None:
        """UT-MCP-02.03: an unsupported or missing version ⇒ the latest supported."""
        for params in ({"protocolVersion": "1999-01-01"}, {}):
            with self.subTest(params=params):
                self.assertEqual(self.initialize(params)["protocolVersion"], LATEST_PROTOCOL_VERSION)

    def test_ut_mcp_02_04_ping_returns_an_empty_result(self) -> None:
        """UT-MCP-02.04: ping returns an empty result object."""
        _, replies, _ = _session([_request(4, "ping")])
        self.assertEqual(replies[0]["result"], {})

    def test_ut_mcp_02_05_tools_are_version_independent(self) -> None:
        """UT-MCP-02.05: tools/list and tools/call content does not depend on the version."""
        results = []
        for version in PROTOCOL_VERSIONS:
            _, replies, _ = _session(
                [
                    _request(1, "initialize", {"protocolVersion": version}),
                    _request(2, "tools/list"),
                    _call("search", {"since": "1w"}, request_id=3),
                ]
            )
            results.append((replies[1]["result"], replies[2]["result"]))
        for other in results[1:]:
            self.assertEqual(other, results[0])


class ToolDefinitionTests(_ServerCase):
    """UT-MCP-03 — tools in tools/list."""

    def setUp(self) -> None:
        self.parser = cli_mod.build_parser()
        self.defs = {tool["name"]: tool for tool in tool_definitions(self.parser)}

    def test_ut_mcp_03_01_exactly_six_tools_in_order(self) -> None:
        """UT-MCP-03.01: exactly the six tools, in the documented order."""
        self.assertEqual(tuple(tool["name"] for tool in tool_definitions(self.parser)), _TOOL_NAMES)
        self.assertNotIn("mcp", self.defs)

    def test_ut_mcp_03_02_descriptions_come_from_the_parser(self) -> None:
        """UT-MCP-03.02: tool and parameter descriptions come from the subparser."""
        subparsers = cli_mod.build_parser()._actions
        choices = next(
            action.choices for action in subparsers if isinstance(action, argparse._SubParsersAction)
        )
        root_log_level = next(action for action in subparsers if action.dest == "log_level")
        for tool, definition in self.defs.items():
            self.assertEqual(definition["description"], choices[tool].description)
            for name, schema in definition["inputSchema"]["properties"].items():
                if name == "log_level":
                    self.assertEqual(schema["description"], root_log_level.help or "")
                    continue
                if name == "uid":
                    continue
                option = f"--{name.replace('_', '-')}"
                action = next(
                    action for action in choices[tool]._actions if option in action.option_strings
                )
                self.assertEqual(schema["description"], action.help or "")
        uid_action = next(
            action for action in choices["show"]._actions if action.dest == "uid"
        )
        self.assertEqual(
            self.defs["show"]["inputSchema"]["properties"]["uid"]["description"],
            uid_action.help or "",
        )

    def test_ut_mcp_03_09_fields_descriptions_list_the_valid_fields(self) -> None:
        """UT-MCP-03.09: the ``fields`` description of each tool lists its command's fields."""
        search_text = ", ".join((*SEARCH_ROW_FIELDS, "all"))
        show_text = ", ".join((*SHOW_FIELDS, "all"))
        for tool, expected in (
            ("search", f"valid fields: {search_text}"),
            ("new", f"valid fields: {search_text}"),
            ("show", f"valid fields: {show_text}"),
            ("mailboxes", ", ".join(MAILBOX_FIELDS)),
        ):
            with self.subTest(tool=tool):
                schema = self.defs[tool]["inputSchema"]["properties"]["fields"]
                self.assertTrue(schema["description"].endswith(expected))
                self.assertEqual(schema["items"], {"type": "string"})

    def test_ut_mcp_03_03_option_names_use_underscores(self) -> None:
        """UT-MCP-03.03: long options become parameters without dashes."""
        properties = self.defs["search"]["inputSchema"]["properties"]
        for name in ("include_mailbox", "has_attachments", "strip_links", "group_by", "from"):
            with self.subTest(name=name):
                self.assertIn(name, properties)

    def test_ut_mcp_03_04_parameter_types(self) -> None:
        """UT-MCP-03.04: flags, integers, enums, arrays and strings keep their types."""
        search = self.defs["search"]["inputSchema"]["properties"]
        self.assertEqual(search["unread"]["type"], "boolean")
        self.assertEqual(search["limit"]["type"], "integer")
        self.assertEqual(self.defs["attachment"]["inputSchema"]["properties"]["index"]["type"], "integer")
        self.assertEqual(search["fields"]["type"], "array")
        self.assertEqual(search["fields"]["items"], {"type": "string"})
        self.assertEqual(
            self.defs["mailboxes"]["inputSchema"]["properties"]["fields"]["type"], "array"
        )
        self.assertEqual(search["log_level"]["enum"], ["error", "warning", "info", "debug"])

    def test_ut_mcp_03_05_log_level_is_optional_everywhere(self) -> None:
        """UT-MCP-03.05: log_level is an optional string with the root enum on every tool."""
        for name, definition in self.defs.items():
            with self.subTest(tool=name):
                schema = definition["inputSchema"]
                self.assertIn("log_level", schema["properties"])
                self.assertNotIn("log_level", schema["required"])
                self.assertEqual(schema["properties"]["log_level"]["type"], "string")
                self.assertEqual(schema["properties"]["log_level"]["enum"], ["error", "warning", "info", "debug"])

    def test_ut_mcp_03_06_excluded_parameters(self) -> None:
        """UT-MCP-03.06: no json for doctor, no show_native_id for show, no help anywhere."""
        self.assertNotIn("json", self.defs["doctor"]["inputSchema"]["properties"])
        self.assertNotIn("show_native_id", self.defs["show"]["inputSchema"]["properties"])
        for definition in self.defs.values():
            self.assertNotIn("help", definition["inputSchema"]["properties"])

    def test_ut_mcp_03_07_required_uid_and_closed_schemas(self) -> None:
        """UT-MCP-03.07: uid is required in show/attachment; no extra properties anywhere."""
        for tool in ("show", "attachment"):
            with self.subTest(tool=tool):
                self.assertEqual(self.defs[tool]["inputSchema"]["required"], ["uid"])
        for definition in self.defs.values():
            self.assertFalse(definition["inputSchema"]["additionalProperties"])

    def test_ut_mcp_03_08_a_new_parser_option_appears_in_its_tool(self) -> None:
        """UT-MCP-03.08: adding an option to a test parser adds the parameter."""
        parser = argparse.ArgumentParser()
        subparsers = parser.add_subparsers(dest="command")
        search = subparsers.add_parser("search", description="Search.")
        search.add_argument("--new-flag", action="store_true", help="A new flag.")
        definitions = tool_definitions(parser)
        self.assertEqual(len(definitions), 1)
        self.assertEqual(
            definitions[0]["inputSchema"]["properties"]["new_flag"],
            {"type": "boolean", "description": "A new flag."},
        )


class ArgumentTests(_ServerCase):
    """UT-MCP-04 — CLI arguments."""

    def test_ut_mcp_04_01_executor_receives_the_full_argv(self) -> None:
        """UT-MCP-04.01: the executor receives the interpreter and -P -m mailquery."""
        runner = RecordingRunner()
        _session([_call("search", {"since": "1w"})], runner)
        self.assertEqual(
            runner.calls[0][:7], [sys.executable, "-P", "-m", "mailquery", "--compact", "search",
                                  "--max-bytes=40000"],
        )

    def test_ut_mcp_04_02_log_level_precedes_the_command(self) -> None:
        """UT-MCP-04.02: log_level goes before the command name."""
        runner = RecordingRunner()
        _session([_call("search", {"log_level": "debug", "since": "1w"})], runner)
        self.assertEqual(
            runner.calls[0][4:],
            ["--compact", "--log-level=debug", "search", "--max-bytes=40000", "--since=1w"],
        )

    def test_ut_mcp_04_03_values_arrays_and_booleans(self) -> None:
        """UT-MCP-04.03: --option=value, one option per array element and flags."""
        self.assertEqual(
            build_argv(
                "search",
                {"since": "1w", "fields": ["a", "b"], "unread": True, "strip_links": False},
            ),
            ["search", "--since=1w", "--unread", "--fields=a", "--fields=b"],
        )

    def test_ut_mcp_04_04_uid_goes_last_after_double_dash(self) -> None:
        """UT-MCP-04.04: uid is the last argument, after --."""
        self.assertEqual(
            build_argv("show", {"uid": ["-weird-uid"]}), ["show", "--", "-weird-uid"]
        )

    def test_ut_mcp_04_05_doctor_always_gets_json(self) -> None:
        """UT-MCP-04.05: doctor always passes --json and adds --failures on request."""
        self.assertEqual(build_argv("doctor", {}), ["doctor", "--json"])
        self.assertEqual(build_argv("doctor", {"failures": True}), ["doctor", "--json", "--failures"])

    def test_ut_mcp_04_06_search_example(self) -> None:
        """UT-MCP-04.06: the documented search call maps to its CLI equivalent."""
        self.assertEqual(
            build_argv("search", {"since": "1w", "unread": True, "fields": ["snippet"]}),
            ["search", "--since=1w", "--unread", "--fields=snippet"],
        )

    def test_ut_mcp_04_07_a_value_starting_with_dash_stays_a_value(self) -> None:
        """UT-MCP-04.07: a subject starting with '-' is passed as --subject=<value>."""
        self.assertEqual(
            build_argv("search", {"since": "2w", "subject": ["-invoice"]}),
            ["search", "--subject=-invoice", "--since=2w"],
        )
        runner = RecordingRunner()
        _session([_call("search", {"since": "2w", "subject": ["-invoice"]})], runner)
        self.assertEqual(runner.calls[0][4:], [
            "--compact", "search", "--max-bytes=40000", "--subject=-invoice", "--since=2w",
        ])

    def test_ut_mcp_04_08_attachment_index_and_uid(self) -> None:
        """UT-MCP-04.08: attachment index becomes --index and uid goes last."""
        self.assertEqual(
            build_argv("attachment", {"index": 2, "uid": "apple_mail:83143"}),
            ["attachment", "--index=2", "--", "apple_mail:83143"],
        )


class ResultTests(_ServerCase):
    """UT-MCP-05 — result of a call."""

    def test_ut_mcp_05_01_success_text_and_is_error_false(self) -> None:
        """UT-MCP-05.01: exit 0 ⇒ one text block without the final newline, isError false."""
        raw = '{"ok": true, "command": "search"}\n'
        _, replies, _ = _session([_call("search", {"since": "1w"})], RecordingRunner(raw, 0))
        result = replies[0]["result"]
        self.assertEqual(result["content"], [{"type": "text", "text": raw[:-1]}])
        self.assertFalse(result["isError"])

    def test_ut_mcp_05_02_error_exit_keeps_the_text_and_sets_is_error(self) -> None:
        """UT-MCP-05.02: a non-zero exit keeps the child text and sets isError."""
        raw = '{"ok": false, "command": "search", "code": "E_USAGE"}\n'
        _, replies, _ = _session([_call("search", {"since": "1w"})], RecordingRunner(raw, 2))
        result = replies[0]["result"]
        self.assertEqual(result["content"][0]["text"], raw[:-1])
        self.assertTrue(result["isError"])

    def test_ut_mcp_05_03_invalid_child_output_is_internal(self) -> None:
        """UT-MCP-05.03: empty, non-JSON, two objects or an array ⇒ E_INTERNAL."""
        for raw in ("", "not json\n", '{"a": 1}\n{"b": 2}\n', "[1]\n"):
            with self.subTest(raw=raw):
                _, replies, _ = _session([_call("search", {"since": "1w"})], RecordingRunner(raw, 0))
                payload = _tool_json(replies[0])
                self.assertEqual(payload["code"], "E_INTERNAL")
                self.assertEqual(payload["errors"], ["core [E_INTERNAL]: the command did not write a JSON object"])
                self.assertEqual(payload["hint"], "run `mailquery doctor` and check the mailquery log")
                self.assertEqual(payload["command"], "search")
                self.assertTrue(replies[0]["result"]["isError"])

    def test_ut_mcp_05_04_launch_failure_is_internal(self) -> None:
        """UT-MCP-05.04: a child that cannot be launched ⇒ E_INTERNAL and event=call."""
        class FailingRunner:
            def run(self, argv):
                raise OSError("cannot launch")

        with self.assertLogs("mailquery.mcp", level="INFO") as captured:
            _, replies, _ = _session([_call("search", {"since": "1w"})], FailingRunner())
        self.assertEqual(_tool_json(replies[0])["code"], "E_INTERNAL")
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertTrue(any("event=call tool=search" in line for line in captured.output))

    def test_ut_mcp_05_05_next_call_succeeds_after_internal(self) -> None:
        """UT-MCP-05.05: after an E_INTERNAL the next call is served normally."""
        runner = SequenceRunner(
            [ToolOutcome("not json\n", 0, 1), ToolOutcome('{"ok": true}\n', 0, 1)]
        )
        _, replies, _ = _session(
            [_call("search", {"since": "1w"}, 1), _call("search", {"since": "1w"}, 2)], runner
        )
        self.assertEqual(_tool_json(replies[0])["code"], "E_INTERNAL")
        self.assertFalse(replies[1]["result"]["isError"])

    def test_ut_mcp_05_06_internal_json_has_the_cli_format(self) -> None:
        """UT-MCP-05.06: the E_INTERNAL JSON keeps the CLI keys, order and format."""
        _, replies, _ = _session([_call("attachment", {"uid": "apple_mail:1"})], RecordingRunner("", 0))
        text = _tool_text(replies[0])
        expected = json.dumps(
            MailqueryError("E_INTERNAL", "the command did not write a JSON object",
                           "run `mailquery doctor` and check the mailquery log").to_payload("attachment"),
            ensure_ascii=False, separators=(",", ":"),
        )
        self.assertEqual(text, expected)
        self.assertEqual(list(json.loads(text)), ["ok", "command", "code", "errors", "hint"])

    def test_ut_mcp_05_07_real_runner_launches_without_shell(self) -> None:
        """UT-MCP-05.07: subprocess.run gets no shell, empty stdin, captured stdout and discarded stderr."""
        completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="{}\n", stderr=None)
        with mock.patch.object(subprocess, "run", return_value=completed) as run:
            outcome = SubprocessToolRunner().run(["mailquery", "search"])
        self.assertEqual(outcome.stdout, "{}\n")
        kwargs = run.call_args.kwargs
        self.assertNotIn("shell", kwargs)
        self.assertIs(kwargs["stdin"], subprocess.PIPE)
        self.assertNotIn("input", kwargs)
        self.assertIs(kwargs["stdout"], subprocess.PIPE)
        self.assertIs(kwargs["stderr"], subprocess.DEVNULL)
        self.assertEqual(kwargs["cwd"], os.getcwd())
        self.assertEqual(kwargs["env"], {**os.environ, "MAILQUERY_CALLER": "mcp"})
        self.assertEqual(outcome.exit_code, 0)


class ValidationTests(_ServerCase):
    """UT-MCP-06 — validation before the child process."""

    def test_ut_mcp_06_01_unknown_parameter_is_usage_without_a_child(self) -> None:
        """UT-MCP-06.01: an unknown parameter ⇒ E_USAGE naming it, without a child."""
        runner = RecordingRunner()
        _, replies, _ = _session([_call("search", {"bogus": 1})], runner)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertEqual(payload["command"], "search")
        self.assertIn("bogus", payload["hint"])
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertEqual(runner.calls, [])

    def test_ut_mcp_06_02_wrong_types_are_usage(self) -> None:
        """UT-MCP-06.02: integer, boolean and array values with the wrong JSON type."""
        cases = (
            ("search", {"since": "1w", "limit": "3"}),
            ("search", {"since": "1w", "unread": "true"}),
            ("search", {"since": "1w", "fields": [1]}),
        )
        for tool, arguments in cases:
            with self.subTest(arguments=arguments):
                runner = RecordingRunner()
                _, replies, _ = _session([_call(tool, arguments)], runner)
                payload = _tool_json(replies[0])
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertTrue(payload["hint"])
                self.assertEqual(runner.calls, [])

    def test_ut_mcp_06_03_missing_uid_is_usage(self) -> None:
        """UT-MCP-06.03: show or attachment without uid ⇒ E_USAGE."""
        for tool in ("show", "attachment"):
            with self.subTest(tool=tool):
                runner = RecordingRunner()
                _, replies, _ = _session([_call(tool, {})], runner)
                payload = _tool_json(replies[0])
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertIn("uid", payload["hint"])
                self.assertEqual(runner.calls, [])

    def test_ut_mcp_06_04_show_native_id_is_rejected(self) -> None:
        """UT-MCP-06.04: show with show_native_id ⇒ E_USAGE without a child."""
        runner = RecordingRunner()
        _, replies, _ = _session(
            [_call("show", {"uid": ["apple_mail:1"], "show_native_id": True})], runner
        )
        self.assertEqual(_tool_json(replies[0])["code"], "E_USAGE")
        self.assertEqual(runner.calls, [])

    def test_ut_mcp_06_05_nul_character_is_rejected(self) -> None:
        """UT-MCP-06.05: a value with NUL ⇒ E_USAGE without a child."""
        runner = RecordingRunner()
        _, replies, _ = _session([_call("search", {"since": "1w\x00"})], runner)
        self.assertEqual(_tool_json(replies[0])["code"], "E_USAGE")
        self.assertEqual(runner.calls, [])

    def test_ut_mcp_06_06_argv_over_the_platform_limit_is_rejected(self) -> None:
        """UT-MCP-06.06: an argv above the platform limit ⇒ E_USAGE without a child."""
        limit = _platform.command_line_limit()
        cases = (("search", {"since": "x" * (limit + 1_000_000)}),
                 ("show", {"uid": ["u" * (limit + 1_000_000)]}))
        for tool, arguments in cases:
            with self.subTest(tool=tool):
                runner = RecordingRunner()
                _, replies, _ = _session([_call(tool, arguments)], runner)
                payload = _tool_json(replies[0])
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertIn("uid" if tool == "show" else "since", payload["hint"])
                self.assertEqual(runner.calls, [])

    def test_ut_mcp_06_07_unknown_tool_is_32602(self) -> None:
        """UT-MCP-06.07: tools/call with an unknown tool ⇒ JSON-RPC -32602."""
        _, replies, _ = _session([_call("not-a-tool", {})])
        self.assertEqual(replies[0]["error"]["code"], -32602)

    def test_ut_mcp_06_08_usage_json_has_the_cli_format(self) -> None:
        """UT-MCP-06.08: the E_USAGE JSON keeps the CLI keys, order and format."""
        _, replies, _ = _session([_call("search", {"bogus": 1})])
        text = _tool_text(replies[0])
        parsed = json.loads(text)
        self.assertEqual(list(parsed), ["ok", "command", "code", "errors", "hint"])
        self.assertEqual(parsed["errors"], ["core [E_USAGE]: unknown parameter 'bogus'"])
        self.assertEqual(
            text, json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))
        )


class OrderingTests(_ServerCase):
    """UT-MCP-07 — serial calls and shutdown."""

    def test_ut_mcp_07_01_calls_are_serial_in_order(self) -> None:
        """UT-MCP-07.01: two calls are answered in order and the second starts after the first ends."""
        runner = OrderedRunner()
        _, replies, _ = _session(
            [_call("search", {"since": "1w"}, 1), _call("search", {"since": "1w"}, 2)], runner
        )
        self.assertEqual([reply["id"] for reply in replies], [1, 2])
        self.assertEqual(runner.events, ["start", "end", "start", "end"])

    def test_ut_mcp_07_02_ping_and_tools_list_wait_for_the_call(self) -> None:
        """UT-MCP-07.02: ping and tools/list written during a call answer after it."""
        started = threading.Event()
        release = threading.Event()

        class BlockingRunner:
            def run(self, argv):
                started.set()
                release.wait(5)
                return ToolOutcome('{"ok": true}\n', 0, 1)

        class StagedStdin:
            def __init__(self) -> None:
                self.stage = 0

            def readline(self):
                if self.stage == 0:
                    self.stage = 1
                    return json.dumps(_call("search", {"since": "1w"}, 1)) + "\n"
                if self.stage == 1:
                    self.stage = 2
                    started.wait(5)
                    return json.dumps(_request(2, "ping")) + "\n"
                if self.stage == 2:
                    self.stage = 3
                    return json.dumps(_request(3, "tools/list")) + "\n"
                return ""

        stdout = io.StringIO()
        result: dict = {}

        def run() -> None:
            result["code"] = serve(StagedStdin(), stdout, runner=BlockingRunner())

        thread = threading.Thread(target=run)
        thread.start()
        started.wait(5)
        self.assertEqual(stdout.getvalue(), "")
        release.set()
        thread.join(5)
        self.assertFalse(thread.is_alive())
        replies = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual([reply["id"] for reply in replies], [1, 2, 3])
        self.assertEqual(result["code"], 0)

    def test_ut_mcp_07_03_eof_with_a_call_in_progress(self) -> None:
        """UT-MCP-07.03: EOF with a call in progress answers it and serve returns 0."""
        code, replies, _ = _session([_call("search", {"since": "1w"})])
        self.assertEqual(code, 0)
        self.assertEqual(len(replies), 1)

    def test_ut_mcp_07_04_nothing_is_written_to_stderr(self) -> None:
        """UT-MCP-07.04: the session writes nothing to stderr."""
        stderr = io.StringIO()
        with mock.patch.object(sys, "stderr", stderr):
            _session([_call("search", {"since": "1w"}), _request(2, "ping")])
        self.assertEqual(stderr.getvalue(), "")


class ImportTests(_ServerCase):
    """UT-MCP-08 — dependencies and imports."""

    def test_ut_mcp_08_01_only_stdlib_and_mailquery_imports(self) -> None:
        """UT-MCP-08.01: mcp_server.py imports only standard-library modules and mailquery."""
        tree = ast.parse((_REPO_ROOT / "src" / "mailquery" / "mcp_server.py").read_text(encoding="utf-8"))
        roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                roots.add(node.module.split(".")[0])
        stdlib = set(sys.stdlib_module_names)
        for root in roots:
            with self.subTest(module=root):
                self.assertTrue(root in stdlib or root == "mailquery", root)

    def test_ut_mcp_08_02_dependencies_do_not_change(self) -> None:
        """UT-MCP-08.02: [project].dependencies is exactly the baseline list."""
        with (_REPO_ROOT / "pyproject.toml").open("rb") as handle:
            data = tomllib.load(handle)
        self.assertEqual(
            data["project"]["dependencies"],
            ["css-inline~=0.23.1", 'pywin32; sys_platform == "win32"'],
        )

    def test_ut_mcp_08_03_import_and_definitions_load_no_entry_points(self) -> None:
        """UT-MCP-08.03: importing and generating tools does not load plugins or drivers."""
        import importlib

        from mailquery import mcp_server

        def fail(*args, **kwargs):
            raise AssertionError("entry points must not be read")

        with mock.patch("importlib.metadata.entry_points", side_effect=fail):
            module = importlib.reload(mcp_server)
            definitions = module.tool_definitions(cli_mod.build_parser())
        self.assertEqual([tool["name"] for tool in definitions], list(_TOOL_NAMES))


# --------------------------------------------------------------------------- #
# UT-MCP-14 -- conversation_id and thread in the MCP server
# --------------------------------------------------------------------------- #


class ConversationToolsTests(_ServerCase):
    """UT-MCP-14: ``tools/list`` describes the field and the key; ``tools/call`` returns them."""

    HEX = 918_273_645

    def setUp(self) -> None:
        from tests.fixtures.make_fixtures import build_store, write_config

        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(_close_mailquery_log_handlers)
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)
        connection = sqlite3.connect(self.fx.envelope_index)
        try:
            for uid in (2714, 79658):
                connection.execute(
                    "UPDATE messages SET conversation_id = ? WHERE ROWID = ?",
                    (self.HEX, uid),
                )
            connection.commit()
        finally:
            connection.close()
        self.runner = _FixtureCliRunner(self.fx)

    def call(self, name: str, arguments: dict) -> dict:
        _, replies, _ = _session([_call(name, arguments)], self.runner)
        return _tool_json(replies[0])

    def test_ut_mcp_14_01_tools_list_describes_the_field_and_the_key(self) -> None:
        """UT-MCP-14.01: ``fields`` lists conversation_id after message_id and ``group_by`` thread."""
        defs = {
            tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())
        }
        search_text = ", ".join((*SEARCH_ROW_FIELDS, "all"))
        show_text = ", ".join((*SHOW_FIELDS, "all"))
        for tool, expected in (("search", search_text), ("new", search_text), ("show", show_text)):
            with self.subTest(tool=tool):
                description = defs[tool]["inputSchema"]["properties"]["fields"]["description"]
                self.assertIn(expected, description)
                self.assertIn("message_id, conversation_id", description)
        group_by = defs["search"]["inputSchema"]["properties"]["group_by"]["description"]
        self.assertIn(
            "from, domain, mailbox, account, day, week, month, thread", group_by
        )

    def test_ut_mcp_14_02_tools_call_returns_the_field_and_the_groups(self) -> None:
        """UT-MCP-14.02: calls with the field and with the thread key return the value."""
        searched = self.call("search", {"fields": ["conversation_id"], "since": "1y"})
        self.assertTrue(searched["ok"], searched)
        values = {
            message["conversation_id"]
            for message in searched["messages"]
            if message.get("conversation_id") is not None
        }
        self.assertEqual(values, {f"apple_mail:{self.HEX}"})
        grouped = self.call(
            "search", {"group_by": ["thread"], "fields": ["conversation_id"], "since": "1y"}
        )
        self.assertTrue(grouped["ok"], grouped)
        threads = {group["thread"] for group in grouped["groups"]}
        self.assertIn(f"apple_mail:{self.HEX}", threads)
        for group in grouped["groups"]:
            for message in group["messages"]:
                self.assertNotIn("conversation_id", message)
        shown = self.call(
            "show", {"uid": ["apple_mail:2714"], "fields": ["conversation_id"]}
        )
        self.assertTrue(shown["ok"], shown)
        self.assertEqual(shown_message(shown)["conversation_id"], f"apple_mail:{self.HEX}")
        self.assertEqual(list(shown_message(shown)), ["uid", "conversation_id"])


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()


# --------------------------------------------------------------------------- #
# UT-MCP-09 to UT-MCP-12 — the real server and child processes
# --------------------------------------------------------------------------- #

_SERVER_SCRIPT = [sys.executable, "-B", "-P", "-m", "mailquery"]


def _process_env(home: Path, extra: dict | None = None) -> dict:
    env = dict(os.environ)
    env["HOME"] = env["USERPROFILE"] = str(home)
    env["PYTHONPATH"] = str(_REPO_ROOT / "src")
    env.pop("PYTHONWARNINGS", None)
    if extra:
        env.update(extra)
    return env


def _write_config(home: Path, text: str) -> None:
    app_home = home / ".mailquery"
    app_home.mkdir(parents=True, exist_ok=True)
    (app_home / "config.toml").write_text(text, encoding="utf-8")


class _ProcessCase(unittest.TestCase):
    """One temporary HOME per case and helpers for real server subprocesses."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-mcp-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()

    def start(self, *, args=(), env=None, cwd=None):
        proc = subprocess.Popen(
            [*_SERVER_SCRIPT, *args, "mcp", "serve"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env or _process_env(self.home),
            cwd=str(cwd or _REPO_ROOT),
        )
        self.addCleanup(self._terminate, proc)
        return proc

    def _terminate(self, proc) -> None:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            try:
                if stream is not None and not stream.closed:
                    stream.close()
            except OSError:
                pass

    def request(self, proc, request_id, method, params=None) -> dict:
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        proc.stdin.write(json.dumps(message) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        self.assertTrue(line, "the server closed stdout")
        return json.loads(line)

    def call(self, proc, tool, arguments=None, request_id=1) -> dict:
        return self.request(
            proc, request_id, "tools/call", {"name": tool, "arguments": arguments or {}}
        )

    def tool_payload(self, reply) -> dict:
        return json.loads(reply["result"]["content"][0]["text"])

    def stop(self, proc) -> tuple[int, str]:
        proc.stdin.close()
        code = proc.wait(timeout=120)
        return code, proc.stderr.read()

    def run_cli(self, *argv, env=None, cwd=None):
        return subprocess.run(
            [*_SERVER_SCRIPT, *argv],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env or _process_env(self.home),
            cwd=str(cwd or _REPO_ROOT),
            timeout=120,
        )


class RealServerTests(_ProcessCase):
    """UT-MCP-09 — the real server process."""

    def test_ut_mcp_09_01_starts_without_config(self) -> None:
        """UT-MCP-09.01: without config.toml the server answers initialize and tools/list."""
        proc = self.start()
        initialized = self.request(proc, 1, "initialize", {})
        self.assertEqual(initialized["result"]["serverInfo"]["name"], "mailquery")
        tools = self.request(proc, 2, "tools/list")
        self.assertEqual(len(tools["result"]["tools"]), 6)
        self.assertEqual(self.stop(proc)[0], 0)

    def test_ut_mcp_09_02_invalid_config_is_fixed_without_restart(self) -> None:
        """UT-MCP-09.02: an invalid config is reported and fixed without restarting."""
        _write_config(self.home, "broken = = toml\n")
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        self.assertEqual(len(self.request(proc, 2, "tools/list")["result"]["tools"]), 6)
        reply = self.call(proc, "search", {"since": "1w"}, 3)
        self.assertTrue(reply["result"]["isError"])
        self.assertEqual(self.tool_payload(reply)["code"], "E_CONFIG_INVALID")
        _write_config(self.home, "")
        reply = self.call(proc, "search", {"since": "1w"}, 4)
        self.assertNotEqual(self.tool_payload(reply).get("code"), "E_CONFIG_INVALID")
        self.assertEqual(self.stop(proc)[0], 0)

    def test_ut_mcp_09_03_real_executor_matches_the_cli(self) -> None:
        """UT-MCP-09.03: search --since=bogus matches the CLI, also with a local json.py."""
        cwd = self.root / "cwd"
        cwd.mkdir()
        (cwd / "json.py").write_text("raise RuntimeError('shadow json')\n", encoding="utf-8")
        direct = self.run_cli("search", "--since=bogus", cwd=cwd)
        self.assertNotEqual(direct.returncode, 0, direct.stderr)
        expected = json.loads(direct.stdout)
        expected.pop("generated_at", None)
        proc = self.start(cwd=cwd)
        self.request(proc, 1, "initialize", {})
        reply = self.call(proc, "search", {"since": "bogus"}, 2)
        self.assertTrue(reply["result"]["isError"])
        observed = self.tool_payload(reply)
        observed.pop("generated_at", None)
        self.assertEqual(observed, expected)
        self.assertEqual(self.stop(proc)[0], 0)

    def test_ut_mcp_09_04_closing_stdin_with_a_call_in_progress(self) -> None:
        """UT-MCP-09.04: closing stdin during a call answers it and exits 0 with empty stderr."""
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        proc.stdin.write(
            json.dumps(_call("search", {"since": "1w"}, 2)) + "\n"
        )
        proc.stdin.flush()
        proc.stdin.close()
        reply = json.loads(proc.stdout.readline())
        self.assertEqual(reply["id"], 2)
        code = proc.wait(timeout=120)
        self.assertEqual(code, 0)
        self.assertEqual(proc.stderr.read(), "")

    def test_ut_mcp_09_05_stdout_lines_end_in_lf(self) -> None:
        """UT-MCP-09.05: every stdout line ends in LF without CR."""
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        self.request(proc, 2, "tools/list")
        self.call(proc, "search", {"since": "bogus"}, 3)
        self.stop(proc)
        # The child sessions were consumed line by line; a raw run checks the bytes.
        raw = subprocess.run(
            [*_SERVER_SCRIPT, "mcp", "serve"],
            input=json.dumps(_request(1, "ping")) + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=_process_env(self.home),
            cwd=str(_REPO_ROOT),
        )
        self.assertEqual(raw.returncode, 0)
        self.assertNotIn("\r", raw.stdout)
        for line in raw.stdout.splitlines(keepends=True):
            self.assertTrue(line.endswith("\n"))

    def test_ut_mcp_09_06_cross_option_validation_happens_in_the_child(self) -> None:
        """UT-MCP-09.06: attachment with index and all returns the CLI E_USAGE."""
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        reply = self.call(proc, "attachment", {"uid": "apple_mail:1", "index": 1, "all": True}, 2)
        self.assertTrue(reply["result"]["isError"])
        observed = self.tool_payload(reply)
        self.assertEqual(observed["code"], "E_USAGE")
        direct = self.run_cli("attachment", "apple_mail:1", "--index", "1", "--all")
        expected = json.loads(direct.stdout)
        self.assertEqual(observed, expected)
        self.assertEqual(self.stop(proc)[0], 0)

    def test_ut_mcp_09_07_two_servers_share_the_same_home(self) -> None:
        """UT-MCP-09.07: two servers on the same HOME answer independently."""
        first = self.start()
        second = self.start()
        for index, proc in enumerate((first, second), start=1):
            with self.subTest(server=index):
                self.assertEqual(
                    self.request(proc, 1, "initialize", {})["result"]["serverInfo"]["name"],
                    "mailquery",
                )
                self.assertEqual(len(self.request(proc, 2, "tools/list")["result"]["tools"]), 6)
        self.assertEqual(self.stop(first)[0], 0)
        self.assertEqual(self.stop(second)[0], 0)


class FailingPluginTests(_ProcessCase):
    """UT-MCP-10 — a plugin that cannot be loaded does not break the server."""

    def test_ut_mcp_10_01_server_starts_with_a_broken_plugin_installed(self) -> None:
        """UT-MCP-10.01: a failing plugin still leaves initialize and tools/list working."""
        plugin_root = self.root / "plugin"
        plugin_root.mkdir()
        (plugin_root / "mq_broken_plugin.py").write_text(
            "raise ImportError('broken plugin')\n", encoding="utf-8"
        )
        dist_info = plugin_root / "graph-0.1.0.dist-info"
        dist_info.mkdir()
        (dist_info / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: graph\nVersion: 0.1.0\n", encoding="utf-8"
        )
        (dist_info / "entry_points.txt").write_text(
            "[mailquery.backends]\ngraph = mq_broken_plugin:Broken\n", encoding="utf-8"
        )
        env = _process_env(self.home)
        env["PYTHONPATH"] = os.pathsep.join([str(_REPO_ROOT / "src"), str(plugin_root)])
        proc = self.start(env=env)
        self.assertEqual(self.request(proc, 1, "initialize", {})["result"]["serverInfo"]["name"], "mailquery")
        self.assertEqual(len(self.request(proc, 2, "tools/list")["result"]["tools"]), 6)
        self.assertEqual(self.stop(proc)[0], 0)


class ServerLogTests(_ProcessCase):
    """UT-MCP-11 — the server log."""

    def log_text(self, name: str = "mailquery.log") -> str:
        path = self.home / ".mailquery" / "logs" / name
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def test_ut_mcp_11_01_start_call_and_end_lines(self) -> None:
        """UT-MCP-11.01: start, one call line per call and end are logged."""
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        self.call(proc, "search", {"since": "bogus"}, 2)
        self.assertEqual(self.stop(proc)[0], 0)
        text = self.log_text()
        self.assertIn("event=start command=mcp", text)
        self.assertRegex(text, r"event=call tool=search exit_code=\d+ duration_ms=\d+")
        self.assertIn("event=end command=mcp", text)

    def test_ut_mcp_11_02_parameter_values_are_not_logged(self) -> None:
        """UT-MCP-11.02: the server log never contains a parameter value."""
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        self.call(proc, "search", {"since": "1w", "subject": ["SECRET-SMOKE-VALUE"]}, 2)
        self.stop(proc)
        self.assertNotIn("SECRET-SMOKE-VALUE", self.log_text())

    def test_ut_mcp_11_03_the_log_file_is_not_open_between_events(self) -> None:
        """UT-MCP-11.03: the active log can be renamed between two events."""
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        log = self.home / ".mailquery" / "logs" / "mailquery.log"
        moved = log.with_name("mailquery.log.moved")
        log.rename(moved)
        self.request(proc, 2, "tools/list")
        self.assertEqual(self.stop(proc)[0], 0)
        self.assertTrue(moved.is_file())
        self.assertIn("event=end command=mcp", self.log_text())

    def test_ut_mcp_11_04_level_json_and_the_config_snapshot(self) -> None:
        """UT-MCP-11.04: --log-level, JSON output and the config read once at start."""
        _write_config(self.home, '[runtime.logging]\njson = true\n')
        proc = self.start(args=("--log-level", "debug"))
        self.request(proc, 1, "initialize", {})
        _write_config(self.home, '[runtime.logging]\njson = false\n')
        self.call(proc, "search", {"since": "bogus"}, 2)
        self.assertEqual(self.stop(proc)[0], 0)
        jsonl = self.log_text("mailquery.jsonl")
        self.assertIn('"event": "start"', jsonl)
        self.assertIn('"event": "end"', jsonl)
        text_log = self.log_text()
        self.assertNotIn("event=start command=mcp", text_log)
        events = [
            json.loads(line)["fields"]["event"]
            for line in jsonl.splitlines()
            if "event" in json.loads(line)["fields"]
        ]
        self.assertIn("start", events)
        self.assertIn("call", events)
        self.assertIn("end", events)

    def test_ut_mcp_11_05_a_log_write_failure_does_not_break_the_server(self) -> None:
        """UT-MCP-11.05: a log failure is silent and the server keeps answering."""
        app_home = self.home / ".mailquery"
        app_home.mkdir()
        (app_home / "logs").write_text("not a directory", encoding="utf-8")
        proc = self.start()
        self.assertEqual(self.request(proc, 1, "initialize", {})["id"], 1)
        self.assertEqual(len(self.request(proc, 2, "tools/list")["result"]["tools"]), 6)
        code, stderr = self.stop(proc)
        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")


class RotationTests(_ProcessCase):
    """UT-MCP-12 — rotation with the server running."""

    def _preload(self, path: Path, payload: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

    def test_ut_mcp_12_01_text_rotation(self) -> None:
        """UT-MCP-12.01: text rotation leaves event=call in the new active file."""
        _write_config(self.home, "[runtime.logging]\nmax_size_mb = 1\n")
        log = self.home / ".mailquery" / "logs" / "mailquery.log"
        self._preload(log, b"x" * (1024 * 1024 - 64))
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        self.call(proc, "search", {"since": "bogus"}, 2)
        self.assertEqual(self.stop(proc)[0], 0)
        self.assertTrue((log.parent / "mailquery.log.1").is_file())
        self.assertIn("event=call tool=search", log.read_text(encoding="utf-8"))

    def test_ut_mcp_12_02_json_rotation(self) -> None:
        """UT-MCP-12.02: JSON rotation leaves event=call in the new active file."""
        _write_config(self.home, "[runtime.logging]\nmax_size_mb = 1\njson = true\n")
        log = self.home / ".mailquery" / "logs" / "mailquery.jsonl"
        pad = "x" * (1024 * 1024 - 80)
        self._preload(log, (json.dumps({"pad": pad}) + "\n").encode("utf-8"))
        proc = self.start()
        self.request(proc, 1, "initialize", {})
        self.call(proc, "search", {"since": "bogus"}, 2)
        self.assertEqual(self.stop(proc)[0], 0)
        self.assertTrue((log.parent / "mailquery.jsonl.1").is_file())
        payloads = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(payload.get("fields", {}).get("event") == "call" for payload in payloads))


# --------------------------------------------------------------------------- #
# UT-MCP-13 — busy run lock in an MCP call (RF-89, AC-79, AC-80)
# --------------------------------------------------------------------------- #

# Takes the run lock of ``argv[1]``, prints ``locked`` and keeps it ``argv[2]`` seconds.
_LOCK_HOLDER = r"""
import sys
import time
from pathlib import Path
from mailquery.state import RunLock

lock = RunLock(Path(sys.argv[1]))
lock.acquire()
print("locked", flush=True)
time.sleep(float(sys.argv[2]))
lock.release()
"""


class _FixtureCliRunner:
    """Runner that counts the calls and runs ``cli.main`` in process over the fixture store."""

    def __init__(self, fixture) -> None:
        self.fixture = fixture
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        stdout = io.StringIO()
        started = time.perf_counter()
        registry = BackendRegistry(entry_points=[_apple_mail_entry(self.fixture)])
        with mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry), \
                mock.patch.object(sys, "stdout", stdout), mock.patch.object(sys, "stderr", io.StringIO()):
            code = cli_mod.main(list(argv[4:]), home=self.fixture.home)
        return ToolOutcome(stdout.getvalue(), code, int((time.perf_counter() - started) * 1000))


def _close_mailquery_log_handlers() -> None:
    """Release the log files of in-process runs so the temporary directory can be removed."""
    import logging

    logger = logging.getLogger("mailquery")
    for handler in list(logger.handlers):
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)
            handler.close()


def _without_run_fields(payload: dict) -> dict:
    """``payload`` without the fields that change between two runs."""
    payload = dict(payload)
    payload.pop("generated_at", None)
    if isinstance(payload.get("scan"), dict):
        payload["scan"] = {
            key: value for key, value in payload["scan"].items() if key != "duration_ms"
        }
    return payload


class LockBusyCallTests(_ServerCase):
    """UT-MCP-13.01 — a call waits for the lock exactly as its command does."""

    def setUp(self) -> None:
        from tests.fixtures.make_fixtures import build_store, write_config

        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(_close_mailquery_log_handlers)
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)

    def hold_lock(self, seconds: float) -> float:
        """Hold the run lock from another process; return the ``perf_counter`` time it confirmed."""
        env = dict(os.environ)
        env["HOME"] = env["USERPROFILE"] = str(self.fx.home)
        env["PYTHONPATH"] = str(_REPO_ROOT / "src")
        env.pop("PYTHONWARNINGS", None)
        proc = subprocess.Popen(
            [sys.executable, "-B", "-c", _LOCK_HOLDER, str(self.fx.home), str(seconds)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            cwd=str(_REPO_ROOT),
        )
        self.addCleanup(self._stop_holder, proc)
        line = proc.stdout.readline()
        confirmed = time.perf_counter()
        if line.strip() != "locked":
            proc.wait(timeout=60)
            self.fail(f"the lock holder did not take the lock: {proc.stderr.read()}")
        return confirmed

    @staticmethod
    def _stop_holder(proc) -> None:
        if proc.poll() is None:
            proc.kill()
        proc.communicate(timeout=60)

    def test_ut_mcp_13_01_call_waits_for_a_lock_held_two_seconds(self) -> None:
        """UT-MCP-13.01: lock held 2 s, no [runtime.lock]: search returns the CLI result, one run."""
        direct = _FixtureCliRunner(self.fx).run(
            [sys.executable, "-P", "-m", "mailquery", "search", "--since=1w"]
        )
        self.assertEqual(direct.exit_code, 0, direct.stdout)
        expected = json.loads(direct.stdout)

        runner = _FixtureCliRunner(self.fx)
        confirmed = self.hold_lock(2)
        code, replies, _ = _session(
            [_request(1, "initialize", {}), _call("search", {"since": "1w"}, 2)], runner
        )
        elapsed = time.perf_counter() - confirmed

        self.assertEqual(code, 0)
        reply = replies[-1]
        self.assertEqual(reply["id"], 2)
        self.assertFalse(reply["result"]["isError"])
        observed = _tool_json(reply)
        self.assertEqual(_without_run_fields(observed), _without_run_fields(expected))
        self.assertEqual(len(runner.calls), 1)
        self.assertEqual(runner.calls[0][4:], ["--compact", "search", "--max-bytes=40000", "--since=1w"])
        self.assertGreaterEqual(elapsed, 1.5, "the call finished before the lock was released")
        self.assertLess(elapsed, 2 + 4.65 + 20, f"the call took {elapsed:.3f} s")


class LockConfigServerTests(_ProcessCase):
    """UT-MCP-13.02 — the real server starts with an invalid [runtime.lock]."""

    def test_ut_mcp_13_02_invalid_lock_config_reaches_each_call(self) -> None:
        """UT-MCP-13.02: retries=11: mcp serve starts and search gives E_CONFIG_INVALID."""
        _write_config(self.home, "[runtime.lock]\nretries = 11\n")
        proc = self.start()
        initialized = self.request(proc, 1, "initialize", {})
        self.assertEqual(initialized["result"]["serverInfo"]["name"], "mailquery")
        self.assertEqual(len(self.request(proc, 2, "tools/list")["result"]["tools"]), 6)
        reply = self.call(proc, "search", {"since": "1w"}, 3)
        self.assertTrue(reply["result"]["isError"])
        payload = self.tool_payload(reply)
        self.assertEqual(payload["code"], "E_CONFIG_INVALID")
        self.assertIn("0..10", payload["hint"])
        self.assertEqual(self.stop(proc)[0], 0)


class ShowUidArrayTests(_ServerCase):
    """UT-MCP-15: the ``uid`` of ``show`` is an array of strings."""

    def test_ut_mcp_15_01_tools_list_has_the_array_and_the_string(self) -> None:
        """UT-MCP-15.01: ``show`` takes an array of strings and ``attachment`` a string."""
        defs = {tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())}
        show_schema = defs["show"]["inputSchema"]
        uid = show_schema["properties"]["uid"]
        self.assertEqual(uid["type"], "array")
        self.assertEqual(uid["items"], {"type": "string"})
        self.assertIn("uid", show_schema["required"])
        self.assertNotIn("minItems", uid)
        self.assertNotIn("maxItems", uid)
        attachment = defs["attachment"]["inputSchema"]["properties"]["uid"]
        self.assertEqual(attachment["type"], "string")
        self.assertIn("uid", defs["attachment"]["inputSchema"]["required"])
        self.assertEqual(defs["show"]["description"], "Show one or more messages by uid.")

    def test_ut_mcp_15_02_argv_puts_every_uid_behind_the_separator(self) -> None:
        """UT-MCP-15.02: two uids reach the child behind ``--``, in order."""
        self.assertEqual(
            build_argv("show", {"uid": ["A", "B"], "fields": ["subject", "body_text"]}),
            ["show", "--fields=subject", "--fields=body_text", "--", "A", "B"],
        )

    def test_ut_mcp_15_03_missing_or_empty_uid_is_usage_without_a_child(self) -> None:
        """UT-MCP-15.03: ``show`` without ``uid`` or with ``[]`` is E_USAGE without a child."""
        for arguments in ({}, {"uid": []}):
            with self.subTest(arguments=arguments):
                runner = RecordingRunner()
                _, replies, _ = _session([_call("show", arguments)], runner)
                payload = _tool_json(replies[0])
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertEqual(payload["command"], "show")
                self.assertIn("uid", payload["hint"])
                self.assertIs(replies[0]["result"]["isError"], True)
                self.assertEqual(runner.calls, [])

    def test_ut_mcp_15_04_a_wrong_type_is_usage_without_a_child(self) -> None:
        """UT-MCP-15.04: a string for ``show`` and an array for ``attachment`` are type errors."""
        for tool, arguments in (("show", {"uid": "A"}), ("attachment", {"uid": ["A"]})):
            with self.subTest(tool=tool):
                runner = RecordingRunner()
                _, replies, _ = _session([_call(tool, arguments)], runner)
                payload = _tool_json(replies[0])
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertIn("uid", payload["hint"])
                self.assertEqual(runner.calls, [])

    def test_ut_mcp_15_05_a_dash_element_reaches_the_child(self) -> None:
        """UT-MCP-15.05: an element that starts with ``-`` arrives behind ``--``."""
        self.assertEqual(build_argv("show", {"uid": ["-x"]}), ["show", "--", "-x"])

    def test_ut_mcp_15_06_an_element_with_nul_is_usage(self) -> None:
        """UT-MCP-15.06: an element with NUL is E_USAGE without a child."""
        runner = RecordingRunner()
        _, replies, _ = _session([_call("show", {"uid": ["a\u0000b"]})], runner)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertEqual(runner.calls, [])

    def test_ut_mcp_15_07_the_real_executor_returns_the_cli_error(self) -> None:
        """UT-MCP-15.07: 51 uids give the CLI error JSON as an ``isError`` result."""
        argv = build_argv("show", {"uid": ["apple_mail:1"] * 51})
        self.assertEqual(argv[-1], "apple_mail:1")
        self.assertEqual(len([item for item in argv if item == "apple_mail:1"]), 51)
        with tempfile.TemporaryDirectory(prefix="mailquery-mcp-") as tmp:
            home = Path(tmp) / "home"
            home.mkdir(parents=True)
            (home / "config.toml").write_text(
                '[scope."apple_mail:nobody@example.com"]\n', encoding="utf-8"
            )
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                mock.patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home)}),
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                code = cli_mod.main(argv, home=home)
        self.assertEqual(code, 2, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["errors"], ["core [E_USAGE]: show accepts at most 50 uids, got 51"])
        self.assertEqual(payload["hint"], "split the uids into several calls")
        self.assertFalse((home / "logs").exists())


class KeepQuotedParameterTests(_ServerCase):
    """UT-MCP-16: the ``keep_quoted`` parameter of the three body tools."""

    HELP = (
        "deliver the body with the text quoted from earlier messages; by default "
        "each quote is replaced by [quoted text omitted: N chars]"
    )

    def setUp(self) -> None:
        self.parser = cli_mod.build_parser()
        self.defs = {tool["name"]: tool for tool in tool_definitions(self.parser)}

    def test_ut_mcp_16_01_definition_of_the_parameter(self) -> None:
        """UT-MCP-16.01: the three tools declare a boolean ``keep_quoted`` with the CLI help."""
        for tool in ("search", "new", "show"):
            with self.subTest(tool=tool):
                schema = self.defs[tool]["inputSchema"]["properties"]["keep_quoted"]
                self.assertEqual(schema["type"], "boolean")
                self.assertEqual(schema["description"], self.HELP)
                self.assertNotIn("keep_quoted", self.defs[tool]["inputSchema"]["required"])
        for tool in ("attachment", "mailboxes", "doctor"):
            with self.subTest(tool=tool):
                self.assertNotIn(
                    "keep_quoted", self.defs[tool]["inputSchema"]["properties"]
                )

    def test_ut_mcp_16_02_true_passes_the_flag_and_absent_does_not(self) -> None:
        """UT-MCP-16.02: only ``true`` reaches the child process as ``--keep-quoted``."""
        self.assertEqual(
            build_argv("show", {"uid": ["apple_mail:83143"], "keep_quoted": True}),
            ["show", "--keep-quoted", "--", "apple_mail:83143"],
        )
        self.assertEqual(
            build_argv("show", {"uid": ["apple_mail:83143"], "keep_quoted": False}),
            ["show", "--", "apple_mail:83143"],
        )
        self.assertEqual(
            build_argv("search", {"since": "1w", "keep_quoted": True}),
            ["search", "--since=1w", "--keep-quoted"],
        )
        self.assertEqual(build_argv("new", {}), ["new"])

    def test_ut_mcp_16_03_a_string_is_a_usage_error(self) -> None:
        """UT-MCP-16.03: ``keep_quoted`` as a string is rejected before any child process."""
        runner = RecordingRunner()
        _, replies, _ = _session([_call("search", {"since": "1w", "keep_quoted": "yes"})], runner)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertEqual(runner.calls, [])

# --------------------------------------------------------------------------- #
# UT-MCP-17 -- compact JSON output in the MCP server (RF-85, RF-86, RF-93, AC-109)
# --------------------------------------------------------------------------- #


class CompactOutputTests(_ServerCase):
    """UT-MCP-17: the server compacts its own errors and always passes ``--compact``."""

    TOOLS = ("search", "new", "show", "attachment", "mailboxes", "doctor")

    def setUp(self) -> None:
        from tests.fixtures.make_fixtures import build_store, write_config

        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(_close_mailquery_log_handlers)
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)

    def compact_object(self, text: str) -> dict:
        """Parse ``text`` and check that it is the compact serialization of the object."""
        self.assertNotIn("\n", text, f"expected one line: {text!r}")
        parsed = json.loads(text)
        self.assertEqual(
            text, json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))
        )
        return parsed

    def test_ut_mcp_17_01_compact_is_not_a_tool_parameter(self) -> None:
        """UT-MCP-17.01: ``compact`` is a root option, hidden and rejected as a parameter."""
        parser = mcp_server._default_parser()
        root_dests = {action.dest for action in parser._actions}
        self.assertIn("compact", root_dests, "the CLI root parser defines --compact")
        for tool in self.TOOLS:
            subparser = mcp_server._subparsers(parser)[tool]
            with self.subTest(tool=tool):
                dests = {action.dest for action in subparser._actions}
                self.assertNotIn("compact", dests, "no subcommand declares --compact")

        _, replies, _ = _session([_request(1, "tools/list")])
        tools = replies[0]["result"]["tools"]
        self.assertEqual([tool["name"] for tool in tools], list(self.TOOLS))
        for tool in tools:
            with self.subTest(schema=tool["name"]):
                self.assertNotIn("compact", tool["inputSchema"]["properties"])
                self.assertNotIn("compact", tool["inputSchema"].get("required", []))

        runner = RecordingRunner()
        _, replies, _ = _session([_call("search", {"compact": True})], runner)
        result = replies[0]["result"]
        self.assertIs(result["isError"], True)
        payload = self.compact_object(_tool_text(replies[0]))
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertEqual(payload["command"], "search")
        self.assertEqual(runner.calls, [])

    def test_ut_mcp_17_02_every_call_passes_compact_and_keeps_the_output(self) -> None:
        """UT-MCP-17.02: ``--compact`` goes first and the child output is delivered as is."""
        payload = '{"ok":true,"command":"search"}\n'
        runner = RecordingRunner(payload, 0)
        _, replies, _ = _session(
            [
                _call("search", {"since": "1w"}),
                _call("search", {"log_level": "debug", "since": "1w"}, 2),
            ],
            runner,
        )
        self.assertEqual(runner.calls[0][4:], ["--compact", "search", "--max-bytes=40000", "--since=1w"])
        self.assertEqual(
            runner.calls[1][4:],
            ["--compact", "--log-level=debug", "search", "--max-bytes=40000", "--since=1w"],
        )
        for reply in replies:
            self.assertIs(reply["result"]["isError"], False)
            self.assertEqual(_tool_text(reply), '{"ok":true,"command":"search"}')

    def test_ut_mcp_17_03_the_fixture_executor_delivers_compact_json(self) -> None:
        """UT-MCP-17.03: the six tools return one compact line through the in-process CLI."""
        calls = {
            "search": {"since": "1w"},
            "new": {"peek": True},
            "show": {"uid": ["apple_mail:2714"]},
            "attachment": {"uid": "apple_mail:2714", "index": 1},
            "mailboxes": {},
            "doctor": {},
        }
        for tool, arguments in calls.items():
            with self.subTest(tool=tool):
                runner = _FixtureCliRunner(self.fx)
                _, replies, _ = _session([_call(tool, arguments)], runner)
                text = _tool_text(replies[0])
                self.compact_object(text)
                self.assertEqual(len(runner.calls), 1)
                self.assertEqual(runner.calls[0][4], "--compact")

        runner = _FixtureCliRunner(self.fx)
        _, replies, _ = _session([_call("search", {"since": "bogus"})], runner)
        result = replies[0]["result"]
        self.assertIs(result["isError"], True)
        payload = self.compact_object(_tool_text(replies[0]))
        self.assertEqual(payload["code"], "E_BAD_TIME")
        expected = io.StringIO()
        with mock.patch.object(sys, "stdout", expected), mock.patch.object(
            sys, "stderr", io.StringIO()
        ):
            cli_mod.main(["--compact", "search", "--since=bogus"], home=self.fx.home)
        self.assertEqual(_tool_text(replies[0]), expected.getvalue()[:-1])

    def test_ut_mcp_17_05_the_real_subprocess_runner_delivers_compact_json(self) -> None:
        """UT-MCP-17.05: a real ``mailquery`` child returns one compact line, no re-serializing."""
        home = Path(tempfile.mkdtemp(prefix="mailquery-mcp-real-"))
        self.addCleanup(shutil.rmtree, home, True)
        env = dict(os.environ)
        env["HOME"] = str(home)
        env["USERPROFILE"] = str(home)
        env["PYTHONPATH"] = str(_REPO_ROOT / "src")
        argv = [
            sys.executable,
            "-P",
            "-m",
            "mailquery",
            "--compact",
            *mcp_server.build_argv("doctor", {}),
        ]
        with mock.patch.dict(os.environ, env, clear=False):
            _, replies, _ = _session(
                [_call("doctor", {})], mcp_server.SubprocessToolRunner()
            )
            direct = subprocess.run(
                argv,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=False,
            )
        self.assertEqual(direct.returncode, 0, direct.stderr)
        result = replies[0]["result"]
        self.assertIs(result["isError"], False, _tool_text(replies[0]))
        text = _tool_text(replies[0])
        self.assertFalse(text.endswith("\n"), "the trailing LF of the child is removed")
        self.compact_object(text)
        child = json.loads(direct.stdout)
        self.assertEqual(
            direct.stdout,
            json.dumps(child, ensure_ascii=False, separators=(",", ":")) + "\n",
            "the child writes one compact line, not indented JSON",
        )
        served = json.loads(text)
        for payload in (served, child):
            payload.pop("generated_at", None)
        self.assertEqual(served, child, "the served object is the child object")

    def test_ut_mcp_17_04_server_errors_are_compact(self) -> None:
        """UT-MCP-17.04: the server's own ``E_USAGE`` and ``E_INTERNAL`` are one line."""
        _, replies, _ = _session([_call("search", {"bogus": 1})])
        usage = replies[0]["result"]
        self.assertIs(usage["isError"], True)
        usage_payload = self.compact_object(_tool_text(replies[0]))
        self.assertEqual(usage_payload["code"], "E_USAGE")
        self.assertEqual(list(usage_payload), ["ok", "command", "code", "errors", "hint"])

        _, replies, _ = _session([_call("search", {"since": "1w"})], RecordingRunner("not json", 0))
        internal = replies[0]["result"]
        self.assertIs(internal["isError"], True)
        internal_payload = self.compact_object(_tool_text(replies[0]))
        self.assertEqual(internal_payload["code"], "E_INTERNAL")

    def test_ut_mcp_17_06_attachment_uid_errors_are_compact(self) -> None:
        """UT-MCP-17.06 (AC-108, AC-109): the attachment uid errors are one compact line."""
        cases = (("not-a-uid", "E_USAGE"), ("unknown_driver:1", "E_DRIVER_UNKNOWN"))
        for uid, expected in cases:
            with self.subTest(uid=uid):
                runner = _FixtureCliRunner(self.fx)
                _, replies, _ = _session(
                    [_call("attachment", {"uid": uid, "index": 1})], runner
                )
                result = replies[0]["result"]
                self.assertIs(result["isError"], True)
                payload = self.compact_object(_tool_text(replies[0]))
                self.assertEqual(payload["command"], "attachment")
                self.assertEqual(payload["code"], expected)


# --------------------------------------------------------------------------- #
# UT-MCP-18 — ``max_bytes`` parameter in the MCP server
# --------------------------------------------------------------------------- #

_MAX_BYTES_HELP = (
    "maximum UTF-8 byte size of the JSON response (4096 to 10000000); cuts at "
    "a complete item and indicates how to continue"
)
_M03_SCOPE = '[scope."graph:Graph (user@example.com)"]\n'
_M03_SINCE = "2026-11-01"
_M03_MAX_BYTES = 4096
_M03_TOTAL_ROWS = 40
_M03_PLUGIN_SOURCE = """\
from datetime import datetime, timezone

from tests.fakes.plugin import DEFAULT_ROWS, plugin_factory

_BASE = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc).timestamp()
_ROWS = []
for _index in range(40):
    _row = dict(DEFAULT_ROWS[0])
    _row.update({
        "uid": "m%02d" % _index,
        "native_order_key": "m%02d" % _index,
        "global_message_id": _index,
        "subject": "Facturación 📧 contrato %d " % _index + "ñ" * 20,
        "date_received": _BASE + 60.0 * (39 - _index),
        "date_sent": _BASE + 60.0 * (39 - _index),
    })
    _ROWS.append(_row)
FACTORY = plugin_factory(rows=_ROWS)
"""


class MaxBytesParameterTests(_ProcessCase):
    """UT-MCP-18: schema, validation and the real server of ``max_bytes``."""

    TOOLS = ("search", "new", "show")
    WITHOUT = ("mailboxes", "attachment", "doctor")

    def plugin_root(self) -> Path:
        root = self.root / "plugin"
        root.mkdir()
        (root / "mq_m03_plugin.py").write_text(_M03_PLUGIN_SOURCE, encoding="utf-8")
        dist_info = root / "m03plugin-0.1.0.dist-info"
        dist_info.mkdir()
        (dist_info / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: m03plugin\nVersion: 0.1.0\n", encoding="utf-8"
        )
        (dist_info / "entry_points.txt").write_text(
            "[mailquery.backends]\ngraph = mq_m03_plugin:FACTORY\n", encoding="utf-8"
        )
        return root

    def plugin_env(self) -> dict:
        root = self.plugin_root()
        env = _process_env(self.home)
        env["PYTHONPATH"] = os.pathsep.join(
            [str(_REPO_ROOT / "src"), str(_REPO_ROOT), str(root)]
        )
        return env

    def test_ut_mcp_18_01_definition_of_the_parameter(self) -> None:
        """UT-MCP-18.01: integer ``max_bytes`` with the CLI help only in search, new and show."""
        definitions = {
            tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())
        }
        for tool in self.TOOLS:
            with self.subTest(tool=tool):
                properties = definitions[tool]["inputSchema"]["properties"]
                self.assertEqual(properties["max_bytes"]["type"], "integer")
                self.assertEqual(properties["max_bytes"]["description"], _MAX_BYTES_HELP)
                self.assertNotIn("max_bytes", definitions[tool]["inputSchema"]["required"])
        for tool in self.WITHOUT:
            with self.subTest(tool=tool):
                self.assertNotIn(
                    "max_bytes", definitions[tool]["inputSchema"]["properties"]
                )

    def test_ut_mcp_18_02_non_integer_values_are_usage_without_a_child(self) -> None:
        """UT-MCP-18.02: a string, a boolean or a float ⇒ compact ``E_USAGE``, no child."""
        for tool in self.TOOLS:
            for value in ("4096", True, 4096.5):
                with self.subTest(tool=tool, value=value):
                    runner = RecordingRunner()
                    arguments = (
                        {"since": "1w", "max_bytes": value}
                        if tool == "search"
                        else {"max_bytes": value}
                    )
                    _, replies, raw = _session([_call(tool, arguments)], runner)
                    self.assertEqual(runner.calls, [])
                    result = replies[0]["result"]
                    self.assertIs(result["isError"], True)
                    self.assertEqual(len(raw.splitlines()), 1)
                    self.assertTrue(raw.endswith("\n"))
                    text = _tool_text(replies[0])
                    self.assertNotIn("\n", text)
                    payload = json.loads(text)
                    self.assertEqual(payload["code"], "E_USAGE")
                    self.assertEqual(
                        text,
                        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                    )
                    self.assertIn("max_bytes", payload["hint"])

    def test_ut_mcp_18_03_the_real_server_caps_the_compact_text(self) -> None:
        """UT-MCP-18.03: a real ``tools/call`` returns ``≤ N − 1`` bytes and rows ``≥`` the CLI."""
        env = self.plugin_env()
        _write_config(self.home, _M03_SCOPE)
        indented = self.run_cli(
            "search",
            "--since",
            _M03_SINCE,
            "--max-bytes",
            str(_M03_MAX_BYTES),
            env=env,
        )
        self.assertEqual(indented.returncode, 0, indented.stderr)
        self.assertLessEqual(len(indented.stdout.encode("utf-8")), _M03_MAX_BYTES)
        indented_payload = json.loads(indented.stdout)
        self.assertIs(indented_payload["ok"], True)
        self.assertIs(indented_payload["truncated"], True)
        self.assertGreaterEqual(indented_payload["count"], 1)

        proc = self.start(env=env)
        self.assertEqual(self.request(proc, 1, "initialize", {})["id"], 1)
        reply = self.call(
            proc,
            "search",
            {"since": _M03_SINCE, "max_bytes": _M03_MAX_BYTES},
            2,
        )
        self.assertIs(reply["result"]["isError"], False, _tool_text(reply))
        text = _tool_text(reply)
        self.assertNotIn("\n", text)
        self.assertLessEqual(len(text.encode("utf-8")), _M03_MAX_BYTES - 1)
        payload = json.loads(text)
        self.assertEqual(
            text, json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        )
        self.assertIs(payload["ok"], True)
        self.assertIs(payload["truncated"], True)
        self.assertEqual(payload["count"], len(payload["messages"]))
        self.assertGreaterEqual(payload["count"], indented_payload["count"])
        self.assertIn("Facturación 📧", payload["messages"][0]["subject"])
        self.assertEqual(
            payload["warnings"],
            [
                "W_RESULTS_TRUNCATED: "
                f"{_M03_TOTAL_ROWS - payload['count']} more message(s) "
                "omitted by --max-bytes"
            ],
        )
        self.assertEqual(self.stop(proc)[0], 0)


_NOT_FROM_HELP = (
    "exclude messages whose sender name or address matches: substring or "
    "wildcards; the whole value is one pattern; repeatable (a message matching "
    "any value is excluded)"
)
_NOT_SUBJECT_HELP = (
    "exclude messages whose subject matches: substring or wildcards * and ?; "
    "words separated by spaces are AND; repeatable (a message matching any value "
    "is excluded)"
)
_EXCLUSION_ARGUMENTS = {"since": "2w", "not_from": ["jira"], "not_subject": ["weekly report"]}
_EXCLUSION_ARGV = ["search", "--not-subject=weekly report", "--not-from=jira", "--since=2w"]


class ExclusionParameterTests(_ServerCase):
    """UT-MCP-19 — ``not_from`` and ``not_subject`` in the MCP server."""

    def setUp(self) -> None:
        self.definitions = {
            tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())
        }

    def test_ut_mcp_19_01_search_exposes_the_exclusion_parameters(self) -> None:
        """UT-MCP-19.01: search has optional ``array`` of ``string`` exclusions with the CLI help."""
        schema = self.definitions["search"]["inputSchema"]
        self.assertEqual(
            schema["properties"]["not_from"],
            {"type": "array", "items": {"type": "string"}, "description": _NOT_FROM_HELP},
        )
        self.assertEqual(
            schema["properties"]["not_subject"],
            {
                "type": "array",
                "items": {"type": "string"},
                "description": _NOT_SUBJECT_HELP,
            },
        )
        self.assertNotIn("not_from", schema["required"])
        self.assertNotIn("not_subject", schema["required"])

    def test_ut_mcp_19_02_only_search_has_the_exclusion_parameters(self) -> None:
        """UT-MCP-19.02: ``new`` and the other tools reject the exclusions with E_USAGE."""
        for tool in ("new", "show", "attachment", "mailboxes", "doctor"):
            for name in ("not_from", "not_subject"):
                with self.subTest(tool=tool, parameter=name):
                    properties = self.definitions[tool]["inputSchema"]["properties"]
                    self.assertNotIn(name, properties)
        # Positive control: ``search`` exposes both parameters.
        search_properties = self.definitions["search"]["inputSchema"]["properties"]
        self.assertIn("not_from", search_properties)
        self.assertIn("not_subject", search_properties)
        for name in ("not_from", "not_subject"):
            with self.subTest(parameter=name):
                runner = RecordingRunner()
                _, replies, _ = _session([_call("new", {name: ["jira"]})], runner)
                self.assertEqual(runner.calls, [])
                self.assertIs(replies[0]["result"]["isError"], True)
                payload = json.loads(_tool_text(replies[0]))
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertEqual(payload["errors"][0], f"core [E_USAGE]: unknown parameter {name!r}")

    def test_ut_mcp_19_03_calls_become_the_equivalent_cli_options(self) -> None:
        """UT-MCP-19.03: search calls with exclusions become the CLI options; a wrong type is E_USAGE."""
        self.assertEqual(build_argv("search", dict(_EXCLUSION_ARGUMENTS)), _EXCLUSION_ARGV)
        self.assertEqual(
            build_argv("search", {"since": "2w", "not_from": ["jira", "*hubspot*"]}),
            ["search", "--not-from=jira", "--not-from=*hubspot*", "--since=2w"],
        )
        runner = RecordingRunner()
        _, replies, _ = _session([_call("search", dict(_EXCLUSION_ARGUMENTS))], runner)
        self.assertEqual(len(runner.calls), 1)
        expected = ["--compact", "search", "--max-bytes=40000", *_EXCLUSION_ARGV[1:]]
        self.assertEqual(runner.calls[0][4:], expected)
        self.assertIs(replies[0]["result"]["isError"], False)
        for value in ("jira", 1, ["jira", 1]):
            with self.subTest(value=value):
                runner = RecordingRunner()
                _, replies, _ = _session([_call("search", {"since": "2w", "not_from": value})], runner)
                self.assertEqual(runner.calls, [])
                self.assertIs(replies[0]["result"]["isError"], True)
                payload = json.loads(_tool_text(replies[0]))
                self.assertEqual(payload["code"], "E_USAGE")


class RequiredSinceTests(_ServerCase):
    """UT-MCP-20: ``since`` is mandatory in the MCP ``search`` tool (AC-127)."""

    def setUp(self) -> None:
        from tests.fixtures.make_fixtures import build_store, write_config

        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(_close_mailquery_log_handlers)
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)
        self.runner = _FixtureCliRunner(self.fx)

    def test_ut_mcp_20_01_since_is_required_in_the_search_schema(self) -> None:
        """UT-MCP-20.01 (AC-127): tools/list marks ``since`` as a required string, with no bypass."""
        definitions = {
            tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())
        }
        search = definitions["search"]["inputSchema"]
        self.assertEqual(search["required"], ["since"])
        self.assertEqual(search["properties"]["since"]["type"], "string")
        for tool, definition in definitions.items():
            with self.subTest(tool=tool):
                properties = definition["inputSchema"]["properties"]
                self.assertNotIn("max_age", properties)
                self.assertFalse(
                    any(name.startswith("max_age") for name in properties)
                )
        for tool in ("new", "show", "attachment", "mailboxes", "doctor"):
            with self.subTest(tool=tool):
                self.assertNotIn("since", definitions[tool]["inputSchema"]["required"])

    def test_ut_mcp_20_02_missing_since_is_usage_without_a_child(self) -> None:
        """UT-MCP-20.02 (AC-127): a search call without ``since`` is compact E_USAGE, no child."""
        runner = RecordingRunner()
        _, replies, raw = _session([_call("search", {})], runner)
        self.assert_single_line(raw)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertEqual(payload["errors"], ["core [E_USAGE]: the since parameter is required"])
        self.assertIn("since", payload["hint"])
        self.assertIs(replies[0]["result"]["isError"], True)
        self.assertEqual(runner.calls, [])

    def test_ut_mcp_20_03_a_since_older_than_max_age_is_out_of_range(self) -> None:
        """UT-MCP-20.03 (AC-127): a ``since`` older than [commands.search].max_age is E_TIME_OUT_OF_RANGE."""
        _, replies, raw = _session([_call("search", {"since": "2000-01-01"})], self.runner)
        self.assert_single_line(raw)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_TIME_OUT_OF_RANGE")
        self.assertIs(replies[0]["result"]["isError"], True)
        self.assertEqual(
            self.runner.calls,
            [[sys.executable, "-P", "-m", "mailquery", "--compact", "search",
              "--max-bytes=40000", "--since=2000-01-01"]],
        )

    def test_ut_mcp_20_04_search_with_since_works_and_others_do_not_require_it(self) -> None:
        """UT-MCP-20.04 (AC-127): search with ``since`` succeeds; new, mailboxes and doctor need none."""
        self.assertEqual(build_argv("new", {}), ["new"])
        self.assertEqual(build_argv("mailboxes", {}), ["mailboxes"])
        self.assertEqual(build_argv("doctor", {}), ["doctor", "--json"])
        _, replies, _ = _session(
            [
                _call("search", {"since": "2w"}),
                _call("new", {"peek": True}, 2),
                _call("mailboxes", {}, 3),
                _call("doctor", {}, 4),
            ],
            self.runner,
        )
        self.assertEqual(len(self.runner.calls), 4)
        self.assertEqual(self.runner.calls[0][4:], ["--compact", "search", "--max-bytes=40000", "--since=2w"])
        for reply in replies:
            with self.subTest(tool=reply["id"]):
                self.assertFalse(reply["result"]["isError"], _tool_text(reply))
