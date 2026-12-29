"""Tests for the automatic byte cap of the MCP server (UT-MCP-27, UT-CLI-27).

The injection cases use the in-process server and a substituted or fixture
runner; the pagination and configuration cases run the CLI over the synthetic
fixture store. No test reads the real mailbox or the real home.
"""

from __future__ import annotations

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
from mailquery.mcp_server import (
    SERVER_INSTRUCTIONS,
    ToolOutcome,
    serve,
    tool_definitions,
)
from mailquery.plugins import PLUGIN_API
from mailquery_plugins.apple_mail import AppleMailBackend
from tests.fakes.plugin import FakeEntryPoint
from tests.fixtures.make_fixtures import build_store, write_config

DEFAULT_MAX_BYTES = 40000
_PAGINATION_MAX_BYTES = 4096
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


class _RewritingRunner(RecordingRunner):
    """Runner that rewrites the configured byte cap after every call."""

    def __init__(self, path: Path, next_value: int) -> None:
        super().__init__()
        self.path = path
        self.next_value = next_value

    def run(self, argv):
        outcome = super().run(argv)
        self.path.write_text(
            f"[commands.mcp]\nmax_bytes = {self.next_value}\n", encoding="utf-8"
        )
        return outcome


def _call(name, arguments=None, request_id=1):
    params = {"name": name}
    if arguments is not None:
        params["arguments"] = arguments
    return {"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": params}


def _session(messages, runner):
    text = "".join(json.dumps(message) + "\n" for message in messages)
    stdout = io.StringIO()
    code = serve(io.StringIO(text), stdout, runner=runner)
    raw = stdout.getvalue()
    replies = [json.loads(line) for line in raw.splitlines()] if raw else []
    return code, replies, raw


def _tool_text(reply):
    return reply["result"]["content"][0]["text"]


def _tool_json(reply):
    return json.loads(_tool_text(reply))


class _HomeCase(unittest.TestCase):
    """A temporary home without ``config.toml`` and the HOME variables pointing to it."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-mcp-max-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        patcher = mock.patch.dict(
            os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_mcp_config(self, value) -> None:
        target = self.home / ".mailquery"
        target.mkdir(parents=True, exist_ok=True)
        (target / "config.toml").write_text(
            f"[commands.mcp]\nmax_bytes = {value}\n", encoding="utf-8"
        )


class _FixtureCase(unittest.TestCase):
    """A synthetic store for the child and a separate HOME for the server configuration."""

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)
        tmp = tempfile.TemporaryDirectory(prefix="mailquery-mcp-max-home-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        patcher = mock.patch.dict(
            os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.runner = FixtureCliRunner(self.fx)

    def write_mcp_config(self, value) -> None:
        target = self.home / ".mailquery"
        target.mkdir(parents=True, exist_ok=True)
        (target / "config.toml").write_text(
            f"[commands.mcp]\nmax_bytes = {value}\n", encoding="utf-8"
        )


class DefaultInjectionTests(_HomeCase):
    """UT-MCP-27.01, .04 and .05 — value precedence and per-call reload."""

    def test_ut_mcp_27_01_missing_max_bytes_gets_the_default_cap(self) -> None:
        """UT-MCP-27.01 (AC-175): search, new and show get --max-bytes=40000 after the tool."""
        runner = RecordingRunner()
        _session(
            [
                _call("search", {"since": "1w"}, 1),
                _call("new", {}, 2),
                _call("show", {"uid": ["-weird-uid"]}, 3),
                _call("search", {"log_level": "debug", "since": "1w"}, 4),
            ],
            runner,
        )
        self.assertEqual(
            runner.calls[0][4:],
            ["--compact", "search", "--max-bytes=40000", "--since=1w"],
        )
        self.assertEqual(
            runner.calls[1][4:], ["--compact", "new", "--max-bytes=40000"]
        )
        self.assertEqual(
            runner.calls[2][4:],
            ["--compact", "show", "--max-bytes=40000", "--", "-weird-uid"],
        )
        self.assertEqual(
            runner.calls[3][4:],
            [
                "--compact",
                "--log-level=debug",
                "search",
                "--max-bytes=40000",
                "--since=1w",
            ],
        )

    def test_ut_mcp_27_04_configured_cap_reloads_on_every_call(self) -> None:
        """UT-MCP-27.04 (AC-175): commands.mcp.max_bytes applies and a later edit applies next."""
        self.write_mcp_config(24576)
        runner = _RewritingRunner(self.home / ".mailquery" / "config.toml", 32768)
        _session(
            [
                _call("search", {"since": "1w"}, 1),
                _call("search", {"since": "1w"}, 2),
            ],
            runner,
        )
        self.assertEqual(
            runner.calls[0][4:],
            ["--compact", "search", "--max-bytes=24576", "--since=1w"],
        )
        self.assertEqual(
            runner.calls[1][4:],
            ["--compact", "search", "--max-bytes=32768", "--since=1w"],
        )

    def test_ut_mcp_27_05_explicit_max_bytes_wins_over_the_configuration(self) -> None:
        """UT-MCP-27.05 (AC-175): a call-level max_bytes prevails over commands.mcp.max_bytes."""
        self.write_mcp_config(24576)
        runner = RecordingRunner()
        _session([_call("search", {"since": "1w", "max_bytes": 12000})], runner)
        self.assertEqual(
            runner.calls[0][4:],
            ["--compact", "search", "--since=1w", "--max-bytes=12000"],
        )


class CountAndErrorTests(_FixtureCase):
    """UT-MCP-27.02, .03 and .06 — count exclusion and configuration errors."""

    def test_ut_mcp_27_02_count_without_max_bytes_skips_the_cap(self) -> None:
        """UT-MCP-27.02 (AC-175): count: true without max_bytes runs with no injected cap."""
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)
        _, replies, _ = _session(
            [_call("search", {"since": "1w", "count": True})], self.runner
        )
        self.assertFalse(replies[0]["result"]["isError"], _tool_text(replies[0]))
        self.assertEqual(
            self.runner.calls[0][4:],
            ["--compact", "search", "--since=1w", "--count"],
        )
        payload = _tool_json(replies[0])
        self.assertTrue(payload["ok"])
        self.assertNotIn("code", payload)

    def test_ut_mcp_27_03_count_with_explicit_max_bytes_returns_usage(self) -> None:
        """UT-MCP-27.03 (AC-175): count: true plus max_bytes is forwarded and gives E_USAGE."""
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)
        _, replies, _ = _session(
            [_call("search", {"since": "1w", "count": True, "max_bytes": 10000})],
            self.runner,
        )
        self.assertEqual(
            self.runner.calls[0][4:],
            ["--compact", "search", "--since=1w", "--max-bytes=10000", "--count"],
        )
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertEqual(_tool_json(replies[0])["code"], "E_USAGE")

    def test_ut_mcp_27_06_server_starts_and_the_child_reports_the_config_error(self) -> None:
        """UT-MCP-27.06 (AC-175): a missing or invalid cap never blocks the server."""
        cases = ((None, None), ('[commands.mcp]\nmax_bytes = "bad"\n', "E_CONFIG_INVALID"))
        for content, error_code in cases:
            with self.subTest(content=content):
                if content is None:
                    (self.fx.home / "config.toml").unlink(missing_ok=True)
                else:
                    write_config(self.fx.home, content)
                code, replies, _ = _session(
                    [
                        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                        _call("search", {"since": "1y"}, 3),
                    ],
                    self.runner,
                )
                self.assertEqual(code, 0)
                self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "mailquery")
                self.assertEqual(len(replies[1]["result"]["tools"]), 6)
                if error_code is None:
                    self.assertFalse(replies[2]["result"]["isError"], _tool_text(replies[2]))
                else:
                    self.assertEqual(_tool_json(replies[2])["code"], error_code)


class PaginationTests(_FixtureCase):
    """UT-MCP-27.07 — cursor pagination under the automatic cap."""

    def test_ut_mcp_27_07_cursor_pagination_respects_the_automatic_cap(self) -> None:
        """UT-MCP-27.07 (AC-175): next_cursor pages stay under the cap without duplicates."""
        write_config(self.fx.home, _APPLE_MAIL_CONFIG)
        self.write_mcp_config(_PAGINATION_MAX_BYTES)
        uids: list[str] = []
        cursor = None
        pages = 0
        while True:
            arguments = {"since": "200d", "fields": ["all"]}
            if cursor is not None:
                arguments["cursor"] = cursor
            _, replies, _ = _session([_call("search", arguments)], self.runner)
            self.assertFalse(replies[0]["result"]["isError"], _tool_text(replies[0]))
            text = _tool_text(replies[0])
            payload = json.loads(text)
            pages += 1
            uids.extend(message["uid"] for message in payload["messages"])
            if not payload["truncated"]:
                self.assertNotIn("next_cursor", payload)
                break
            self.assertLessEqual(len(text.encode("utf-8")), _PAGINATION_MAX_BYTES - 1)
            self.assertIsInstance(payload["next_cursor"], str)
            cursor = payload["next_cursor"]
        self.assertGreater(pages, 1)
        self.assertEqual(len(uids), len(set(uids)))
        expected = self._direct_count()
        self.assertEqual(len(uids), expected)

    def _direct_count(self) -> int:
        argv = [sys.executable, "-P", "-m", "mailquery", "--compact",
                "search", "--since=200d", "--fields=all", "--limit=200"]
        return json.loads(self.runner.run(argv).stdout)["count"]


class SchemaAndInstructionsTests(unittest.TestCase):
    """UT-MCP-27.08 and .09 — exposed schema and server instructions."""

    def test_ut_mcp_27_08_search_schema_exposes_cursor_and_hides_raw_cursor(self) -> None:
        """UT-MCP-27.08 (AC-172): cursor is a visible string and raw_cursor is hidden."""
        definitions = {
            tool["name"]: tool for tool in tool_definitions(cli_mod.build_parser())
        }
        search = definitions["search"]["inputSchema"]
        self.assertEqual(search["properties"]["cursor"]["type"], "string")
        self.assertNotIn("cursor", search["required"])
        self.assertNotIn("raw_cursor", search["properties"])
        for tool, definition in definitions.items():
            with self.subTest(tool=tool):
                self.assertNotIn("raw_cursor", definition["inputSchema"]["properties"])

    def test_ut_mcp_27_09_server_instructions_document_pagination_and_cap(self) -> None:
        """UT-MCP-27.09 (AC-175): the instructions document cursor, the cap and the count rule."""
        for fragment in (
            "cursor",
            "next_cursor",
            "commands.mcp.max_bytes",
            str(DEFAULT_MAX_BYTES),
            "count: true",
            "[commands.search].allow_include_mailbox",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, SERVER_INSTRUCTIONS)


class DirectCliTests(unittest.TestCase):
    """UT-CLI-27.01 — no automatic cap in the direct CLI."""

    def test_ut_cli_27_01_direct_cli_has_no_automatic_byte_cap(self) -> None:
        """UT-CLI-27.01 (AC-175): search, new and show keep max_bytes unset without the option."""
        parser = cli_mod.build_parser()
        for argv in (["search", "--since=1w"], ["new"], ["show", "--", "apple_mail:2714"]):
            with self.subTest(argv=argv):
                self.assertIsNone(parser.parse_args(argv).max_bytes)


if __name__ == "__main__":
    unittest.main()
