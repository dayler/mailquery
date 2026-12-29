"""Tests for the CLI ``--text-any`` option and the MCP ``text_any`` parameter (AC-133).

Covers UT-MCP-21.01 to UT-MCP-21.05: usage rejection on the other subcommands,
the MCP tool schema and help text, the CLI argv translation, the parity between
an MCP call and the CLI, and the generated help and server instructions. Every
search runs over the synthetic fixture; the real mailbox is never read.
"""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import mcp_server
from mailquery.backends.registry import BackendRegistry
from mailquery.mcp_server import (
    SERVER_INSTRUCTIONS,
    TOOL_NAMES,
    ToolOutcome,
    build_argv,
    serve,
)
from mailquery.plugins import PLUGIN_API
from mailquery_plugins.apple_mail import AppleMailBackend
from tests.fakes.plugin import FakeEntryPoint
from tests.fixtures.make_fixtures import (
    build_store,
    prefixed_uid,
    write_config,
)

#: Literal help text and example of the disjunctive body filter.
TEXT_ANY_HELP = (
    "body text filter (OR): substring or wildcards; the whole value is one "
    "pattern; repeatable (matches any value); use for synonyms in one call "
    "instead of running separate searches"
)
COMBINED_EXAMPLE = (
    'mailquery search --since 2mo --text "*example.com*" --text-any password '
    "--text-any contrase"
)
#: Native id of the fixture message whose body has "invoice" and "attached".
MATCHING_UID = prefixed_uid(2714)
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


class _RecordingRunner:
    """Substituted runner that records every argv and returns a fixed outcome."""

    def __init__(self, stdout: str = '{"ok": true}\n', exit_code: int = 0) -> None:
        self.stdout = stdout
        self.exit_code = exit_code
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        return ToolOutcome(self.stdout, self.exit_code, 1)


def _serve(messages, runner):
    """Serve one batch of protocol messages and return the exit code and replies."""
    payload = "".join(json.dumps(message) + "\n" for message in messages)
    stdout = io.StringIO()
    code = serve(io.StringIO(payload), stdout, runner=runner)
    raw = stdout.getvalue()
    return code, [json.loads(line) for line in raw.splitlines()] if raw else []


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


def _tool_json(reply) -> dict:
    """Return the JSON object of a tool result."""
    return json.loads(reply["result"]["content"][0]["text"])


class _CliCase(unittest.TestCase):
    """Base case with the synthetic fixture and an in-process CLI entry point."""

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)

    def run_cli(self, argv):
        """Run ``cli.main`` against the fixture and return code, stdout, stderr."""
        stdout, stderr = io.StringIO(), io.StringIO()
        registry = BackendRegistry(entry_points=[_apple_mail_entry(self.fx)])
        with mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli_mod.main(argv, home=self.fx.home)
        return code, stdout.getvalue(), stderr.getvalue()


class _InProcessCliRunner:
    """Runner that executes one MCP tool call through ``cli.main`` in process."""

    def __init__(self, case: _CliCase) -> None:
        self.case = case
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        # The server passes [python, -P, -m, mailquery, --compact, *arguments].
        code, stdout, _stderr = self.case.run_cli(list(argv[4:]))
        return ToolOutcome(stdout, code, 1)


class UsageRejectionTests(_CliCase):
    """UT-MCP-21.01 — ``--text-any`` only exists in ``search``."""

    def test_ut_mcp_21_01_other_subcommands_reject_text_any(self) -> None:
        """UT-MCP-21.01 (AC-133): the other subcommands give E_USAGE, exit 2."""
        cases = (
            ("new", ["new", "--text-any", "x"]),
            ("show", ["show", "--text-any", "x", "apple_mail:1"]),
            ("attachment", ["attachment", "apple_mail:1", "--all", "--text-any", "x"]),
            ("mailboxes", ["mailboxes", "--text-any", "x"]),
            ("doctor", ["doctor", "--text-any", "x"]),
        )
        for command, argv in cases:
            with self.subTest(command=command):
                code, stdout, stderr = self.run_cli(argv)
                self.assertEqual(code, 2)
                payload = json.loads(stdout)
                self.assertFalse(payload["ok"])
                self.assertEqual(payload["code"], "E_USAGE")
                self.assertIn("E_USAGE", stderr)
                self.assertIn("--text-any", payload["errors"][0])


class ToolSchemaTests(unittest.TestCase):
    """UT-MCP-21.02 — the MCP schema exposes ``text_any`` only in ``search``."""

    def test_ut_mcp_21_02_search_exposes_text_any_only(self) -> None:
        """UT-MCP-21.02 (AC-133): schema, help text and rejection in ``tools/call``."""
        _code, replies = _serve([_request(1, "tools/list")], _RecordingRunner())
        tools = {tool["name"]: tool for tool in replies[0]["result"]["tools"]}
        properties = tools["search"]["inputSchema"]["properties"]
        self.assertEqual(
            properties["text_any"],
            {
                "type": "array",
                "description": TEXT_ANY_HELP,
                "items": {"type": "string"},
            },
        )
        self.assertIn("--text-any", properties["text"]["description"])
        self.assertNotIn("text_any", tools["search"]["inputSchema"]["required"])
        for name in TOOL_NAMES:
            if name == "search":
                continue
            with self.subTest(tool=name):
                self.assertNotIn(
                    "text_any", tools[name]["inputSchema"]["properties"]
                )
        runner = _RecordingRunner()
        _code, replies = _serve(
            [_call("new", {"text_any": ["x"]})], runner
        )
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertIn("text_any", payload["hint"])
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertEqual(runner.calls, [])


class ArgvAndParityTests(_CliCase):
    """UT-MCP-21.03 — ``build_argv`` translation and ``tools/call`` parity."""

    def test_ut_mcp_21_03_build_argv_and_call_match_the_cli(self) -> None:
        """UT-MCP-21.03 (AC-133): repeated values become repeated flags."""
        self.assertEqual(
            build_argv(
                "search",
                {
                    "since": "2mo",
                    "text": ["admin.webcasts.com"],
                    "text_any": ["password", "contrase"],
                },
            ),
            [
                "search",
                "--text=admin.webcasts.com",
                "--text-any=password",
                "--text-any=contrase",
                "--since=2mo",
            ],
        )
        arguments = {
            "since": "2mo",
            "text": ["attached"],
            "text_any": ["invoice", "factura"],
        }
        runner = _InProcessCliRunner(self)
        _code, replies = _serve([_call("search", arguments)], runner)
        self.assertFalse(replies[0]["result"]["isError"])
        payload = _tool_json(replies[0])
        cli_code, cli_stdout, cli_stderr = self.run_cli(
            [
                "--compact",
                "search",
                "--since=2mo",
                "--text=attached",
                "--text-any=invoice",
                "--text-any=factura",
            ]
        )
        self.assertEqual((cli_code, cli_stderr), (0, ""))
        cli_payload = json.loads(cli_stdout)
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertEqual(cli_payload["scan"]["mode"], "text")
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [MATCHING_UID],
        )
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [message["uid"] for message in cli_payload["messages"]],
        )
        for bad in ("password", ["password", 1]):
            with self.subTest(value=bad):
                runner = _RecordingRunner()
                _code, replies = _serve(
                    [_call("search", {"since": "1w", "text_any": bad})], runner
                )
                self.assertEqual(_tool_json(replies[0])["code"], "E_USAGE")
                self.assertEqual(runner.calls, [])


class EndToEndTests(_CliCase):
    """UT-MCP-21.04 — a real in-process CLI run of the combined filters."""

    def test_ut_mcp_21_04_cli_combined_search_one_pass(self) -> None:
        """UT-MCP-21.04 (AC-133): one scan, OR inside ``--text-any`` and AND with ``--text``."""
        argv = [
            "search",
            "--since",
            "2mo",
            "--text",
            "attached",
            "--text-any",
            "invoice",
            "--text-any",
            "factura",
        ]
        code, stdout, stderr = self.run_cli(argv)
        self.assertEqual((code, stderr), (0, ""))
        payload = json.loads(stdout)
        self.assertEqual(payload["scan"]["mode"], "text")
        self.assertGreater(payload["scan"]["candidates"], 0)
        self.assertLessEqual(payload["scan"]["messages_read"], payload["scan"]["candidates"])
        self.assertEqual([message["uid"] for message in payload["messages"]], [MATCHING_UID])
        code, stdout, stderr = self.run_cli([*argv, "--count"])
        self.assertEqual((code, stderr), (0, ""))
        counted = json.loads(stdout)
        self.assertEqual(counted["scan"]["mode"], "text")
        self.assertEqual(counted["count"], 1)


class HelpAndInstructionsTests(_CliCase):
    """UT-MCP-21.05 — the help and the server instructions document ``text_any``."""

    def test_ut_mcp_21_05_help_and_instructions_document_text_any(self) -> None:
        """UT-MCP-21.05 (AC-133): literal help, combined example, anti-bloat notes."""
        code, stdout, stderr = self.run_cli(["search", "--help"])
        self.assertEqual((code, stderr), (0, ""))
        flat = " ".join(stdout.split())
        self.assertIn(TEXT_ANY_HELP, flat)
        self.assertIn(COMBINED_EXAMPLE, flat)
        for fragment in (
            "group synonyms or variants in one call",
            "Keep --limit small in exploratory searches",
            "use --count or --group-by to size the result first",
            "call show once only a few candidates are left",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, flat)
        for line in stdout.splitlines():
            self.assertLessEqual(len(line), 100, f"help line is too long: {line!r}")
        _code, replies = _serve(
            [
                _request(
                    1,
                    "initialize",
                    {"protocolVersion": mcp_server.LATEST_PROTOCOL_VERSION},
                )
            ],
            _RecordingRunner(),
        )
        instructions = replies[0]["result"]["instructions"]
        self.assertEqual(instructions, SERVER_INSTRUCTIONS)
        for fragment in (
            "text_any",
            "synonyms or spelling variants",
            "one call",
            "`limit`",
            "`count`",
            "`group_by`",
            "`show`",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, instructions)
