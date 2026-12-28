"""Tests for the ``matches`` parameter of the MCP server (UT-MCP-22).

Covers RF-98, RF-85 and AC-139. The tool schema and the argument translation
are derived from the CLI parser; the tool calls run the CLI over the synthetic
Apple Mail fixture, and the usage error is also checked through the real
subprocess runner with a temporary HOME.

No test reads the real mailbox, the real accounts database or the real home.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery.backends.registry import BackendRegistry
from mailquery.errors import MailqueryError
from mailquery.mcp_server import (
    SubprocessToolRunner,
    ToolOutcome,
    build_argv,
    serve,
    tool_definitions,
)
from mailquery.plugins import PLUGIN_API
from mailquery_plugins.apple_mail import AppleMailBackend
from tests.fakes.plugin import FakeEntryPoint
from tests.fixtures.make_fixtures import build_store, write_config

_REPO_ROOT = Path(__file__).resolve().parents[1]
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

#: Help text of ``--matches`` in ``search --help``, also its MCP description.
_MATCHES_HELP = (
    "include a context snippet and hit count for each --text match "
    "(requires --text; not valid with --count)"
)

_SEARCH_ARGUMENTS = {"since": "2mo", "text": ["admin.webcasts.com"], "matches": True}
_SEARCH_ARGV = ["search", "--text=admin.webcasts.com", "--matches", "--since=2mo"]

_OTHER_TOOLS = ("new", "show", "attachment", "mailboxes", "doctor")


class RecordingRunner:
    """Substituted runner that records every argv and returns a fixed outcome."""

    def __init__(self, stdout: str = '{"ok": true}\n', exit_code: int = 0) -> None:
        self.stdout = stdout
        self.exit_code = exit_code
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        return ToolOutcome(self.stdout, self.exit_code, 1)


class FixtureCliRunner:
    """Runner that executes ``cli.main`` in process over the fixture store."""

    def __init__(self, fixture) -> None:
        self.fixture = fixture
        self.calls: list[list[str]] = []

    def run(self, argv):
        self.calls.append(list(argv))
        stdout = io.StringIO()
        registry = BackendRegistry(entry_points=[_apple_mail_entry(self.fixture)])
        with mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry), \
                mock.patch.object(sys, "stdout", stdout), mock.patch.object(sys, "stderr", io.StringIO()):
            code = cli_mod.main(list(argv[4:]), home=self.fixture.home)
        return ToolOutcome(stdout.getvalue(), code, 0)


def _call(name: str, arguments: dict | None = None, request_id: int = 1) -> dict:
    params: dict = {"name": name}
    if arguments is not None:
        params["arguments"] = arguments
    return {"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": params}


def _session(messages: list[dict], runner) -> tuple[int, list[dict], str]:
    """Serve one protocol session in process and decode its replies."""
    text = "".join(json.dumps(message) + "\n" for message in messages)
    stdout = io.StringIO()
    code = serve(io.StringIO(text), stdout, runner=runner)
    raw = stdout.getvalue()
    replies = [json.loads(line) for line in raw.splitlines()] if raw else []
    return code, replies, raw


def _tool_text(reply: dict) -> str:
    return reply["result"]["content"][0]["text"]


def _tool_json(reply: dict) -> dict:
    return json.loads(_tool_text(reply))


def _run_help(argv: list[str]) -> tuple[int, str]:
    """Run a ``--help`` argv through ``cli.main`` and return its combined output."""
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            code = cli_mod.main(list(argv))
        except SystemExit as exc:  # argparse exits on --help
            code = int(exc.code or 0)
    return code, stdout.getvalue() + stderr.getvalue()


class _SessionCase(unittest.TestCase):
    """Helpers shared by the in-process server cases."""

    def assert_single_line(self, raw: str) -> None:
        self.assertTrue(raw.endswith("\n"), raw)
        self.assertEqual(len(raw.splitlines()), 1, raw)
        self.assertNotIn("\r", raw)


class MatchesSchemaTests(_SessionCase):
    """UT-MCP-22.01 — ``matches`` in ``tools/list``."""

    def setUp(self) -> None:
        self.definitions = {
            tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())
        }

    def test_ut_mcp_22_01_tools_list_exposes_matches_only_in_search(self) -> None:
        """UT-MCP-22.01 (AC-139): optional boolean in ``search``, absent elsewhere."""
        search = self.definitions["search"]["inputSchema"]
        self.assertEqual(
            search["properties"]["matches"],
            {"type": "boolean", "description": _MATCHES_HELP},
        )
        self.assertNotIn("matches", search["required"])
        for tool in _OTHER_TOOLS:
            with self.subTest(tool=tool):
                properties = self.definitions[tool]["inputSchema"]["properties"]
                self.assertNotIn("matches", properties)
        code, help_text = _run_help(["search", "--help"])
        self.assertEqual(code, 0)
        normalized = " ".join(help_text.split())
        self.assertIn(_MATCHES_HELP, normalized)
        self.assertIn("--matches", normalized)


class MatchesArgumentTests(_SessionCase):
    """UT-MCP-22.02 to UT-MCP-22.04 — argument translation and type checks."""

    def test_ut_mcp_22_02_matches_true_becomes_the_cli_flag(self) -> None:
        """UT-MCP-22.02 (AC-139): a true ``matches`` adds ``--matches`` to the argv."""
        self.assertEqual(build_argv("search", dict(_SEARCH_ARGUMENTS)), _SEARCH_ARGV)
        self.assertEqual(
            sorted(build_argv("search", dict(_SEARCH_ARGUMENTS))),
            sorted(["search", "--since=2mo", "--text=admin.webcasts.com", "--matches"]),
        )
        runner = RecordingRunner()
        _, replies, raw = _session([_call("search", dict(_SEARCH_ARGUMENTS))], runner)
        self.assert_single_line(raw)
        self.assertEqual(
            runner.calls,
            [
                [
                    sys.executable,
                    "-P",
                    "-m",
                    "mailquery",
                    "--compact",
                    "search",
                    "--max-bytes=40000",
                    *_SEARCH_ARGV[1:],
                ]
            ],
        )
        self.assertIs(replies[0]["result"]["isError"], False)

    def test_ut_mcp_22_03_matches_false_omits_the_cli_flag(self) -> None:
        """UT-MCP-22.03 (AC-139): a false ``matches`` leaves the flag out."""
        without_key = build_argv(
            "search", {"since": "2mo", "text": ["admin.webcasts.com"]}
        )
        with_false = build_argv(
            "search",
            {"since": "2mo", "text": ["admin.webcasts.com"], "matches": False},
        )
        self.assertEqual(with_false, without_key)
        self.assertNotIn("--matches", with_false)
        self.assertEqual(
            with_false, ["search", "--text=admin.webcasts.com", "--since=2mo"]
        )

    def test_ut_mcp_22_04_wrong_type_and_unknown_tool_are_usage_errors(self) -> None:
        """UT-MCP-22.04 (AC-139): a non-boolean or a non-search tool is ``E_USAGE``."""
        with self.assertRaises(MailqueryError) as caught:
            build_argv("search", {"since": "2mo", "text": ["foo"], "matches": "yes"})
        self.assertEqual(caught.exception.code, "E_USAGE")
        self.assertIn("matches", caught.exception.message)
        for tool in ("new", "show"):
            with self.subTest(tool=tool):
                with self.assertRaises(MailqueryError) as caught:
                    build_argv(tool, {"matches": True})
                self.assertEqual(caught.exception.code, "E_USAGE")
                self.assertEqual(
                    caught.exception.message, "unknown parameter 'matches'"
                )
                runner = RecordingRunner()
                _, replies, raw = _session(
                    [_call(tool, {"matches": True})], runner
                )
                self.assert_single_line(raw)
                self.assertEqual(runner.calls, [])
                self.assertIs(replies[0]["result"]["isError"], True)
                self.assertEqual(_tool_json(replies[0])["code"], "E_USAGE")


class MatchesCallTests(_SessionCase):
    """UT-MCP-22.05 — ``tools/call`` against the fixture store and the CLI."""

    def setUp(self) -> None:
        self.fx = build_store(body_samples=True)
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)

    def test_ut_mcp_22_05_calls_deliver_matches_in_the_compact_payload(self) -> None:
        """UT-MCP-22.05 (AC-139): ``matches: true`` plus ``text`` returns ``matches[]``."""
        arguments = {"since": "1y", "text": ["invoice"], "matches": True}
        runner = FixtureCliRunner(self.fx)
        _, replies, raw = _session([_call("search", arguments)], runner)
        self.assert_single_line(raw)
        self.assertIs(replies[0]["result"]["isError"], False, _tool_text(replies[0]))
        text = _tool_text(replies[0])
        self.assertNotIn("\n", text)
        payload = json.loads(text)
        self.assertGreaterEqual(len(payload["messages"]), 1)
        for message in payload["messages"]:
            with self.subTest(uid=message["uid"]):
                self.assertEqual(list(message)[-1], "matches")
                (entry,) = message["matches"]
                self.assertEqual(list(entry), ["pattern", "in", "text", "hits"])
                self.assertEqual(entry["pattern"], "invoice")
                self.assertIn(entry["in"], ("body", "quoted"))
                self.assertGreaterEqual(entry["hits"], 1)
                self.assertIn("invoice", entry["text"].lower())
        self.assertEqual(
            runner.calls,
            [
                [
                    sys.executable,
                    "-P",
                    "-m",
                    "mailquery",
                    "--compact",
                    "search",
                    "--max-bytes=40000",
                    *build_argv("search", arguments)[1:],
                ]
            ],
        )

    def test_ut_mcp_22_05_matches_without_text_is_a_usage_error(self) -> None:
        """UT-MCP-22.05 (AC-139): ``matches: true`` without ``text`` gives ``E_USAGE``."""
        runner = FixtureCliRunner(self.fx)
        _, replies, raw = _session(
            [_call("search", {"since": "1w", "matches": True})], runner
        )
        self.assert_single_line(raw)
        self.assertIs(replies[0]["result"]["isError"], True)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertIn("--text", payload["errors"][0])
        with tempfile.TemporaryDirectory(prefix="mailquery-mcp-matches-") as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = {
                "HOME": str(home),
                "USERPROFILE": str(home),
                "PYTHONPATH": str(_REPO_ROOT / "src"),
            }
            with mock.patch.dict(os.environ, env):
                _, replies, raw = _session(
                    [_call("search", {"since": "1w", "matches": True})],
                    SubprocessToolRunner(),
                )
        self.assert_single_line(raw)
        self.assertIs(replies[0]["result"]["isError"], True)
        payload = _tool_json(replies[0])
        self.assertEqual(payload["code"], "E_USAGE")
        self.assertIn("--matches", payload["errors"][0])
        self.assertIn("--text", payload["errors"][0])


if __name__ == "__main__":
    unittest.main()
