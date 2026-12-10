"""Tests for ``[commands.search].allow_include_mailbox``, ``E_INCLUDE_MAILBOX_DISABLED``,
``W_SCOPE_EXPANDED`` and the skill/MCP/hint guardrails (RF-107, AC-162..AC-165).
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import config as config_mod
from mailquery import mcp_server
from mailquery.errors import MailqueryError
from tests.fixtures.make_fixtures import (
    DEFAULT_CONFIG,
    GMAIL_LABEL,
    ICLOUD_LABEL,
    build_store,
    write_config,
)

ROOT = Path(__file__).resolve().parents[1]


class _FailingBackend:
    """Backend double that fails if opened during pre-client validation."""

    driver = "fake_mail"
    labels_available = True

    def __init__(self) -> None:
        self.calls: list[str] = []

    def accounts(self):
        self.calls.append("accounts")
        raise AssertionError("backend.accounts() must not be called")

    def mailboxes(self):
        self.calls.append("mailboxes")
        raise AssertionError("backend.mailboxes() must not be called")

    def query(self, *args, **kwargs):
        self.calls.append("query")
        raise AssertionError("backend.query() must not be called")


def _run_cli(
    home: Path, argv: list[str], *, parse_json: bool = True, **kwargs
) -> tuple[int, dict | None, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = cli_mod.main(argv, home=home, **kwargs)
    raw = stdout.getvalue()
    payload = json.loads(raw) if (parse_json and raw.strip()) else None
    return code, payload, stderr.getvalue()


class AllowIncludeMailboxConfigTests(unittest.TestCase):
    """AC-162: ``[commands.search].allow_include_mailbox`` parsing and ``mailquery config``."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.addCleanup(cli_mod._close_logging_handlers)

    def test_ut_pol_01_default_is_false_without_file_section_or_key(self) -> None:
        """UT-POL-01 (AC-162): missing file, [commands.search], or key defaults to False."""
        self.assertFalse(config_mod.load_config(self.home).search.allow_include_mailbox)
        write_config(self.home, f'[scope."{ICLOUD_LABEL}"]\n')
        self.assertFalse(config_mod.load_config(self.home).search.allow_include_mailbox)
        write_config(self.home, '[commands.search]\nmax_age = "1y"\n')
        self.assertFalse(config_mod.load_config(self.home).search.allow_include_mailbox)

    def test_ut_pol_02_accepts_booleans_and_rejects_non_booleans(self) -> None:
        """UT-POL-02 (AC-162): valid booleans load; strings, ints and lists fail."""
        for value in (True, False):
            literal = "true" if value else "false"
            write_config(self.home, f"[commands.search]\nallow_include_mailbox = {literal}\n")
            cfg = config_mod.load_config(self.home)
            self.assertIs(cfg.search.allow_include_mailbox, value)
        for bad in ('"true"', '"false"', "1", "0", "[]"):
            with self.subTest(bad=bad):
                write_config(self.home, f"[commands.search]\nallow_include_mailbox = {bad}\n")
                with self.assertRaises(MailqueryError) as raised:
                    config_mod.load_config(self.home)
                self.assertEqual(raised.exception.code, "E_CONFIG_INVALID")
                self.assertEqual(raised.exception.exit_code, 2)

    def test_ut_pol_03_mailquery_config_get_list_set_and_dry_run(self) -> None:
        """UT-POL-03 (AC-162): ``mailquery config`` inspects and sets the key."""
        write_config(self.home, f'[scope."{ICLOUD_LABEL}"]\n')
        code, payload, _ = _run_cli(
            self.home, ["config", "get", "commands.search.allow_include_mailbox", "--json"]
        )
        self.assertEqual(code, 0)
        assert payload is not None
        self.assertIs(payload["value"], False)

        code, listed, _ = _run_cli(self.home, ["config", "list", "--json"])
        self.assertEqual(code, 0)
        assert listed is not None
        opts = {item["key"]: item for item in listed["options"]}
        self.assertIn("commands.search.allow_include_mailbox", opts)
        self.assertIs(opts["commands.search.allow_include_mailbox"]["value"], False)
        self.assertIs(opts["commands.search.allow_include_mailbox"]["default"], False)

        before = (self.home / "config.toml").read_text(encoding="utf-8")
        dry_code, _, _ = _run_cli(
            self.home,
            ["config", "set", "commands.search.allow_include_mailbox", "true", "--dry-run"],
            parse_json=False,
        )
        self.assertEqual(dry_code, 0)
        self.assertEqual((self.home / "config.toml").read_text(encoding="utf-8"), before)

        for value, expected in (("true", True), ("false", False)):
            set_code, _, _ = _run_cli(
                self.home,
                ["config", "set", "commands.search.allow_include_mailbox", value],
                parse_json=False,
            )
            self.assertEqual(set_code, 0)
            self.assertIs(
                config_mod.load_config(self.home).search.allow_include_mailbox, expected
            )

        bad_code, bad_payload, _ = _run_cli(
            self.home,
            ["config", "set", "commands.search.allow_include_mailbox", "maybe"],
            parse_json=False,
        )
        self.assertEqual(bad_code, 2)
        self.assertIsNone(bad_payload)


class AllowIncludeMailboxEnforcementTests(unittest.TestCase):
    """AC-163..AC-164: pre-client blocking, ``W_SCOPE_EXPANDED`` and hints."""

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod._close_logging_handlers)
        write_config(self.fx.home, DEFAULT_CONFIG)

    def _run_fx(self, argv: list[str]) -> tuple[int, dict | None, str]:
        return _run_cli(
            self.fx.home,
            argv,
            mail_root=self.fx.mail_root,
            accounts_db=self.fx.accounts_db,
        )

    def test_ut_pol_04_blocks_include_mailbox_before_opening_backend(self) -> None:
        """UT-POL-04 (AC-163): exit 4 E_INCLUDE_MAILBOX_DISABLED before driver calls."""
        spy = _FailingBackend()
        for extra in ([], ["--count"], ["--group-by", "thread"]):
            with self.subTest(extra=extra):
                code, payload, _ = _run_cli(
                    self.fx.home,
                    ["search", "--since", "1y", "--include-mailbox", "Archivo", *extra],
                    backend=spy,
                )
                self.assertEqual(code, 4)
                assert payload is not None
                self.assertIs(payload["ok"], False)
                self.assertEqual(payload["error"]["code"], "E_INCLUDE_MAILBOX_DISABLED")
                self.assertIn("allow_include_mailbox", payload["error"]["message"])
                self.assertIn("mailquery config set", payload["error"]["hint"])
                self.assertEqual(spy.calls, [])

    def test_ut_pol_05_empty_include_mailbox_remains_usage_error(self) -> None:
        """UT-POL-05 (AC-163): empty ``--include-mailbox`` stays ``E_USAGE`` (exit 2)."""
        code, payload, _ = self._run_fx(
            ["search", "--since", "1y", "--include-mailbox", ","]
        )
        self.assertEqual(code, 2)
        assert payload is not None
        self.assertEqual(payload["error"]["code"], "E_USAGE")

    def test_ut_pol_06_allowed_extra_folder_emits_w_scope_expanded(self) -> None:
        """UT-POL-06 (AC-164): extra folders emit ``W_SCOPE_EXPANDED``; in-scope ones do not."""
        write_config(
            self.fx.home, "[commands.search]\nallow_include_mailbox = true\n\n" + DEFAULT_CONFIG
        )
        for extra in ([], ["--group-by", "from"], ["--count"]):
            with self.subTest(extra=extra):
                code, payload, stderr = self._run_fx(
                    ["search", "--since", "1y", "--include-mailbox", "[Gmail]/All Mail", *extra]
                )
                self.assertEqual(code, 0, stderr)
                assert payload is not None
                expanded = [
                    w for w in payload["warnings"] if w.startswith("W_SCOPE_EXPANDED:")
                ]
                self.assertEqual(len(expanded), 1)
                self.assertIn(f"{GMAIL_LABEL}/[Gmail]/All Mail", expanded[0])

        for ref in ("INBOX", "Archivo"):
            with self.subTest(in_scope=ref):
                code, in_scope, stderr = self._run_fx(
                    ["search", "--since", "1y", "--include-mailbox", ref]
                )
                self.assertEqual(code, 0, stderr)
                assert in_scope is not None
                self.assertFalse(
                    any(w.startswith("W_SCOPE_EXPANDED:") for w in in_scope["warnings"])
                )

    def test_ut_pol_07_zero_results_hint_never_suggests_adding_include_mailbox(self) -> None:
        """UT-POL-07 (AC-165): zero-results hint stays within config or asks the user."""
        code, disabled_payload, _ = self._run_fx(
            ["search", "--since", "1y", "--subject", "zzz-none"]
        )
        self.assertEqual(code, 0)
        assert disabled_payload is not None
        self.assertEqual(
            disabled_payload["hint"],
            "no messages matched in 4 folder(s) of 3 account(s) configured in config.toml",
        )
        self.assertNotIn("--include-mailbox", disabled_payload["hint"])

        write_config(
            self.fx.home, "[commands.search]\nallow_include_mailbox = true\n\n" + DEFAULT_CONFIG
        )
        code, enabled_payload, _ = self._run_fx(
            ["search", "--since", "1y", "--subject", "zzz-none"]
        )
        self.assertEqual(code, 0)
        assert enabled_payload is not None
        self.assertEqual(
            enabled_payload["hint"],
            "no messages matched in 4 folder(s) of 3 account(s); "
            "ask the user before searching other folders",
        )
        self.assertNotIn("--include-mailbox", enabled_payload["hint"])


class AllowIncludeMailboxMcpAndDocsTests(unittest.TestCase):
    """AC-163, AC-165: MCP server guardrails, schema, help, skill, and READMEs."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        write_config(self.home, DEFAULT_CONFIG)
        self.addCleanup(cli_mod._close_logging_handlers)

    def test_ut_pol_08_mcp_initialize_schema_and_tool_rejection(self) -> None:
        """UT-POL-08 (AC-163, AC-165): MCP instructions, schema, and blocking."""
        definitions = mcp_server.tool_definitions(cli_mod.build_parser())
        search_tool = next(t for t in definitions if t["name"] == "search")
        desc = search_tool["inputSchema"]["properties"]["include_mailbox"]["description"]
        self.assertIn("[commands.search].allow_include_mailbox = true", desc)
        self.assertIn("explicitly requests", desc)

        self.assertIn("allow_include_mailbox", mcp_server.SERVER_INSTRUCTIONS)
        self.assertIn("config.toml", mcp_server.SERVER_INSTRUCTIONS)

        def _fake_runner_argv(argv: list[str]) -> mcp_server.ToolOutcome:
            code, payload, _ = _run_cli(self.home, list(argv[4:]))
            return mcp_server.ToolOutcome(
                stdout=json.dumps(payload), exit_code=code, duration_ms=1
            )

        class _Runner:
            def run(self, argv):
                return _fake_runner_argv(list(argv))

        req = (
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "search",
                        "arguments": {"since": "1y", "include_mailbox": ["Archivo"]},
                    },
                }
            )
            + "\n"
        )
        out = io.StringIO()
        with mock.patch("sys.executable", "python"):
            mcp_server.serve(io.StringIO(req), out, runner=_Runner())
        reply = json.loads(out.getvalue().splitlines()[0])["result"]
        self.assertTrue(reply["isError"])
        body = json.loads(reply["content"][0]["text"])
        self.assertEqual(body["error"]["code"], "E_INCLUDE_MAILBOX_DISABLED")

    def test_ut_pol_09_docs_and_embedded_resources_document_policy(self) -> None:
        """UT-POL-09 (AC-165): SKILL, config.example, READMEs, and help document the policy."""
        skill_repo = (ROOT / "skills" / "mailquery" / "SKILL.md").read_text("utf-8")
        skill_data = (ROOT / "src" / "mailquery" / "data" / "SKILL.md").read_text("utf-8")
        self.assertEqual(skill_repo, skill_data)
        for token in (
            "allow_include_mailbox",
            "E_INCLUDE_MAILBOX_DISABLED",
            "W_SCOPE_EXPANDED",
            "explicit user authorization",
        ):
            self.assertIn(token, skill_repo)
        self.assertNotIn("repeat the search with\n   `--include-mailbox`", skill_repo)

        ex_repo = (ROOT / "docs" / "config.example.toml").read_text("utf-8")
        ex_data = (
            ROOT / "src" / "mailquery" / "data" / "config.example.toml"
        ).read_text("utf-8")
        self.assertEqual(ex_repo, ex_data)
        self.assertIn("allow_include_mailbox = false", ex_repo)

        for name in ("README.md", "README.es.md"):
            text = (ROOT / name).read_text("utf-8")
            for token in (
                "allow_include_mailbox",
                "E_INCLUDE_MAILBOX_DISABLED",
                "W_SCOPE_EXPANDED",
            ):
                self.assertIn(token, text, f"{name} missing {token}")

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), self.assertRaises(SystemExit):
            cli_mod.build_parser().parse_args(["search", "--help"])
        help_text = stdout.getvalue()
        self.assertIn("allow_include_mailbox", help_text)
        self.assertIn("E_INCLUDE_MAILBOX_DISABLED", help_text)
        self.assertIn("W_SCOPE_EXPANDED", help_text)


if __name__ == "__main__":
    unittest.main()
