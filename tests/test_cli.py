"""Tests for ``mailquery.cli``: argparse contract, JSON output and exit codes.

The command functions of ``search.py`` and the store/accounts/state modules are
replaced by fakes so the CLI contract can be verified while those modules are
still being implemented in parallel. ``doctor`` is exercised end-to-end because
its contract is "never raises, always exit 0".
"""

from __future__ import annotations

import io
import shutil
import json
import logging
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import errors
from mailquery.backends import apple_mail as apple_mail_mod
from mailquery.backends.base import MessageNotFound
from mailquery.backends.apple_mail import AppleMailBackend
from mailquery.backends.registry import BackendRegistry, package_version
from mailquery.attachments import attachment_path, sanitize_name
from mailquery.attachments.paths import message_dir
from mailquery.errors import MailqueryError
from mailquery.output import CONTENT_NOTICE
from mailquery.plugins import EXTRACTION_TIMEOUT_SECONDS, PluginError, Reason
from mailquery.search import Filters

from tests.fakes.attachment_backend import (
    ACCOUNT_LABEL as ATTACHMENT_LABEL,
    DEFAULT_ATTACHMENTS as ATTACHMENT_DEFAULT_ROWS,
    NATIVE_UID as ATTACHMENT_NATIVE_UID,
    PLUGIN_DRIVER as ATTACHMENT_PLUGIN_DRIVER,
    FakeAttachmentBackend,
)
from tests.fakes.plugin import (
    DRIVER as PLUGIN_DRIVER,
    VERSION as PLUGIN_VERSION,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
    plugin_class,
)
from tests.fixtures.make_fixtures import (
    DEFAULT_CONFIG,
    GMAIL_LABEL,
    ICLOUD_LABEL,
    PREFIXED_CONFIG,
    build_store,
    prefixed_uid,
    write_config,
    write_state,
)
from tests.mocks import accounts_db_unavailable
from tests.show_helpers import shown_message

_DEFAULT = object()
FORBIDDEN_FLAGS = (
    "--format",
    "--config",
    "--home",
    "--quiet",
    "--verbose",
    "--no-color",
    "--timeout",
    "--backend",
)


class _FakeBackend:
    """Minimal stand-in for a ``MailBackend``: only what ``cli`` itself touches."""

    driver = "apple_mail"
    plugin_api = 1
    capabilities = {
        "network": False,
        "readonly": "structural",
        "body_local": True,
        "attachments": "local",
        "native_order": "numeric",
    }

    def __init__(self) -> None:
        self.closed = False

    @staticmethod
    def parse_native_id(native_id: str) -> int:
        """Apple Mail native ids are integers (pure, offline)."""
        if not native_id.lstrip("-").isdigit():
            raise MailqueryError(
                "E_USAGE", f"invalid uid part {native_id!r}: expected an integer"
            )
        return int(native_id)

    def describe(self) -> dict:
        return {}

    def close(self) -> None:
        self.closed = True


def _close_log_handlers() -> None:
    """Release the log file so Windows can delete the temp dir."""
    logger = logging.getLogger("mailquery")
    for handler in list(logger.handlers):
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)
            handler.close()


class _FakeLock:
    def __init__(self, home: Path, retry=None, *, sleep=None) -> None:
        self.home = home
        self.retry = retry
        self.sleep = sleep
        self.acquired = False
        self.released = False

    def acquire(self) -> None:
        self.acquired = True

    def release(self) -> None:
        self.released = True

    def __enter__(self) -> "_FakeLock":
        self.acquire()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


class _BusyLock(_FakeLock):
    def acquire(self) -> None:
        raise MailqueryError(
            "E_LOCKED",
            "another mailquery run holds the lock",
            "retry after the other run finishes (exit 5 is retryable)",
        )


class _CliTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)

    def run_cli(
        self,
        argv,
        *,
        home=_DEFAULT,
        mail_root=_DEFAULT,
        accounts_db=_DEFAULT,
        backend=None,
    ):
        if home is _DEFAULT:
            home = self.fx.home
        if mail_root is _DEFAULT:
            mail_root = self.fx.mail_root
        if accounts_db is _DEFAULT:
            accounts_db = self.fx.accounts_db
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli_mod.main(
                argv,
                home=home,
                mail_root=mail_root,
                accounts_db=accounts_db,
                backend=backend,
            )
        return code, stdout.getvalue(), stderr.getvalue()

    def json_object(self, stdout: str) -> dict:
        self.assertTrue(stdout.endswith("}\n"), f"expected one JSON object + LF: {stdout!r}")
        parsed = json.loads(stdout)
        self.assertEqual(
            stdout,
            json.dumps(parsed, ensure_ascii=False, indent=2) + "\n",
            "JSON object must be formatted (2-space indent)",
        )
        return parsed

    def assert_error(
        self,
        code: int,
        command_result,
        expected_error: str,
        expected_command: str | None = None,
    ) -> dict:
        exit_code, stdout, stderr = command_result
        self.assertEqual(exit_code, code)
        payload = self.json_object(stdout)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["code"], expected_error)
        self.assertNotIn("generated_at", payload)
        if expected_command is not None:
            self.assertEqual(payload["command"], expected_command)
        self.assertIn(expected_error, stderr)
        return payload

    def success_payload(self, payload: dict | None = None) -> dict:
        if payload is None:
            payload = {
                "messages": [],
                "truncated": False,
                "hint": None,
                "scan": {
                    "mode": "metadata",
                    "candidates": 0,
                    "messages_read": 0,
                    "duration_ms": 1,
                },
                "warnings": [],
            }
        return payload


# --------------------------------------------------------------------------- #
# Help and usage errors
# --------------------------------------------------------------------------- #


_ATTACHMENT_HELP_EXPECTED = "\n".join(
    (
        "usage: mailquery attachment [-h] (--index N | --all) [--force] <uid>",
        "",
        "Recover local attachments of one message into ~/.mailquery/attachments/.",
        "",
        "Positional arguments:",
        "  <uid>          message uid (as returned by search, new or show, e.g. apple_mail:83143;",
        "                 the legacy unprefixed uid is accepted for the native driver)",
        "",
        "Options:",
        "  -h, --help     show this help message and exit",
        "  --index N      1-based attachment index to recover (as shown by `mailquery show <uid>`)",
        "  --all          recover all attachments of the message; if any is blocked the whole message fails",
        "  --force        re-extract from the driver and overwrite existing cached files",
        "",
        "Examples:",
        "  mailquery show apple_mail:83143",
        "  mailquery attachment apple_mail:83143 --index 1",
        "  mailquery attachment apple_mail:83143 --all",
        "",
        "Notes:",
        "  - If any attachment of the message matches a dangerous filename pattern, a blocked",
        "    extension or executable content, the whole message is blocked: the command fails",
        "    with E_ATTACHMENT_BLOCKED (exit 4) and no file is written (both --index and --all).",
        "  - Attachments that cannot be recovered fail with E_ATTACHMENT_UNAVAILABLE (exit 3);",
        "    corrupt or S/MIME attachments fail with E_ATTACHMENT_UNREADABLE (exit 3).",
        "  - Files are saved with mode 0600 under",
        "    ~/.mailquery/attachments/<driver>/<native_id>/<index:02d>_<sanitized_name>.",
    )
) + "\n"

#: Every subcommand of the six-command CLI.
ALL_COMMANDS = ("doctor", "mailboxes", "search", "new", "show", "attachment", "mcp")


class HelpContractTests(_CliTestCase):
    HELP_MAX_WIDTH = 100

    def assert_human_readable(self, stdout: str) -> None:
        self.assertFalse(stdout.lstrip().startswith("{"), "help must be plain text")
        self.assertNotIn("\x1b[", stdout, "help must not use ANSI colors")
        for line in stdout.splitlines():
            self.assertLessEqual(
                len(line), self.HELP_MAX_WIDTH, f"help line is too long: {line!r}"
            )

    def help_text(self, command: str | None) -> str:
        argv = ["--help"] if command is None else [*command.split(), "--help"]
        code, stdout, stderr = self.run_cli(argv)
        self.assertEqual((code, stderr), (0, ""))
        return stdout

    def test_ut_atc_09_01_root_help_lists_six_commands_and_exit_line(self) -> None:
        """UT-ATC-09.01: root --help lists the seven commands and the PRD §12.7 exit line."""
        unused_home = self.fx.root / "unused-home"
        code, stdout, stderr = self.run_cli(["--help"], home=unused_home)
        self.assertEqual(code, 0)
        self.assertIn("usage: mailquery", stdout)
        self.assertIn("Apple Mail", stdout)
        self.assertIn("Outlook", stdout)
        for section in (
            "Commands:",
            "Global options:",
            "Examples:",
            "Configuration:",
            "Output:",
            "Exit codes:",
        ):
            self.assertIn(section, stdout)
        for command in ALL_COMMANDS:
            self.assertIn(command, stdout)
        self.assertIn("--log-level LEVEL", stdout)
        self.assertIn("mailquery search --since 1w", stdout)
        self.assertIn("mailquery show 83143", stdout)
        self.assertIn("mailquery attachment", stdout)
        flat = " ".join(stdout.split())
        self.assertIn(
            "Exit codes: 0 ok | 2 usage or config error | 3 environment error "
            "| 4 rejected query or blocked attachments | 5 busy or transient error "
            "| 6 mail client not running",
            flat,
        )
        self.assertIn("UTF-8", stdout)
        self.assert_human_readable(stdout)
        self.assertEqual(stderr, "")
        self.assertFalse(unused_home.exists(), "--help must not touch the filesystem")

    def test_ut_log_06_03_root_help_names_both_log_files(self) -> None:
        """UT-LOG-06.03: the root help names mailquery.log and mailquery.jsonl."""
        stdout = self.help_text(None)
        self.assertIn("mailquery.log", stdout)
        self.assertIn("mailquery.jsonl", stdout)
        self.assertIn("[runtime.logging].json", stdout)
        self.assert_human_readable(stdout)

    def test_ut_atc_09_02_attachment_help_matches_the_prd(self) -> None:
        """UT-ATC-09.02: ``attachment --help`` is the literal text of PRD §12.7."""
        stdout = self.help_text("attachment")
        self.assertEqual(stdout, _ATTACHMENT_HELP_EXPECTED)
        self.assert_human_readable(stdout)

    def test_ut_atc_09_03_every_help_and_example_parses(self) -> None:
        """UT-ATC-09.03: the 7 help invocations parse; every example of every help parses."""
        import re
        import shlex

        expected_flags = {
            "doctor": ("--json",),
            "mailboxes": ("--fields",),
            "search": (
                "--subject",
                "--text",
                "--from",
                "--to",
                "--cc",
                "--since",
                "--until",
                "--unread",
                "--flagged",
                "--has-attachments",
                "--include-mailbox",
                "--limit",
            ),
            "new": ("--peek", "--limit"),
            "show": ("uid",),
            "attachment": ("--index", "--all", "--force", "<uid>"),
            "mcp": ("serve",),
        }
        parser = cli_mod.build_parser()
        seen = 0
        for command in (None, *ALL_COMMANDS):
            with self.subTest(command=command):
                argv = ["--help"] if command is None else [*command.split(), "--help"]
                stdout = io.StringIO()
                with (
                    redirect_stdout(stdout),
                    redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit) as raised,
                ):
                    parser.parse_args(argv)
                self.assertEqual(raised.exception.code, 0)
                text = stdout.getvalue()
                self.assertIn("Examples:", text)
                if command is None:
                    self.assertIn("Global options:", text)
                else:
                    self.assertIn(f"usage: mailquery {command}", text)
                    self.assertIn("Options:", text)
                    self.assertIn("Notes:", text)
                    for flag in expected_flags[command]:
                        self.assertIn(flag, text)
                self.assert_human_readable(text)
                in_examples = False
                for line in text.splitlines():
                    if line.rstrip() == "Examples:":
                        in_examples = True
                        continue
                    if not in_examples:
                        continue
                    if not line.strip():
                        in_examples = False
                        continue
                    example = re.split(r"\s{2,}", line.strip())[0]
                    parsed = parser.parse_args(shlex.split(example)[1:])
                    self.assertIn(parsed.command, ALL_COMMANDS)
                    seen += 1
        self.assertGreaterEqual(seen, 15)

    def test_ut_atc_09_04_help_has_no_retired_wording(self) -> None:
        """UT-ATC-09.04: help has no retired wording, integer-uid promise or external writes."""
        new_help = " ".join(self.help_text("new").split())
        for fragment in (
            "first run",
            "W_FIRST_RUN",
            "[commands.new].lookback",
            "newest message",
            "oldest first",
            "--limit",
            "--peek",
        ):
            self.assertIn(fragment, new_help)
        search_help = " ".join(self.help_text("search").split())
        for fragment in (
            "--subject: words separated by spaces are AND",
            "--text, --text-any, --from, --to and --cc: the whole value is one pattern",
            "Repeating a positive filter is AND too, except --text-any",
            "--not-from excludes messages whose sender name or address matches the value",
            "--not-subject excludes messages whose subject matches every term of the value",
            "Repeating an exclusion drops a message that matches any of its values.",
            "--since is mandatory",
            "[commands.search].max_age",
            "E_TIME_OUT_OF_RANGE",
            "E_SCAN_TOO_LARGE",
            "does not narrow",
            "--to and --cc narrow on macOS but not on Windows",
        ):
            self.assertIn(fragment, search_help)
        self.assertNotIn("E_UNBOUNDED_SCAN", search_help)
        for command in (None, *ALL_COMMANDS):
            with self.subTest(command=command):
                text = self.help_text(command)
                flat = " ".join(text.split())
                for retired in (
                    "five commands",
                    "cinco comandos",
                    "5 commands",
                    "integer uid",
                    "uid (integer)",
                    "baseline",
                ):
                    self.assertNotIn(retired, flat.lower())
                self.assertNotIn("--out", text)
                if "attachments/" in text:
                    self.assertIn("~/.mailquery/attachments/", text)
        examples = {
            "doctor": "mailquery doctor --json",
            "mailboxes": "mailquery mailboxes",
            "search": 'mailquery search --text "*invoice*" --since 1mo',
            "new": "mailquery new --peek",
            "show": "mailquery show 83143",
            "attachment": "mailquery attachment apple_mail:83143 --index 1",
            "mcp": "mailquery mcp serve",
        }
        for command, example in examples.items():
            with self.subTest(command=command):
                self.assertIn(example, self.help_text(command))

    def test_ut_atc_09_05_attachment_without_uid_is_usage(self) -> None:
        """UT-ATC-09.05: ``attachment`` without ``<uid>`` is E_USAGE, exit 2."""
        payload = self.assert_error(
            2, self.run_cli(["attachment", "--index", "1"]), "E_USAGE", "attachment"
        )
        self.assertIn("uid", payload["error"]["message"].lower())

    def test_ut_cli_14_01_root_help_lists_mcp_and_the_mcp_output_line(self) -> None:
        """UT-CLI-14.01: the root help lists mcp and says it speaks MCP on stdout."""
        _, stdout, _ = self.run_cli(["--help"])
        self.assertRegex(stdout, r"(?m)^  mcp\s+serve the read commands as MCP tools over stdio")
        flat = " ".join(stdout.split())
        self.assertIn("mcp serve", flat)
        self.assertIn("MCP protocol", flat)
        self.assertIn("only non-JSON output", flat)

    def test_ut_cli_14_02_mcp_without_subcommand_is_usage(self) -> None:
        """UT-CLI-14.02: mailquery mcp is E_USAGE with command mcp."""
        payload = self.assert_error(2, self.run_cli(["mcp"]), "E_USAGE", "mcp")
        self.assertIn("subcommand", payload["error"]["message"])

    def test_ut_cli_14_03_mcp_serve_with_extra_argument_is_usage(self) -> None:
        """UT-CLI-14.03: mailquery mcp serve extra is E_USAGE with command mcp."""
        self.assert_error(2, self.run_cli(["mcp", "serve", "extra"]), "E_USAGE", "mcp")

    def test_ut_cli_14_04_mcp_helps_show_registration(self) -> None:
        """UT-CLI-14.04: mcp and mcp serve helps show the registration command and mcpServers."""
        for command in ("mcp", "mcp serve"):
            with self.subTest(command=command):
                text = self.help_text(command)
                self.assertIn(
                    "claude mcp add --scope user mailquery -- mailquery mcp serve", text
                )
                self.assertIn("mcpServers", text)
                self.assertIn("Examples:", text)
                self.assertIn("Options:", text)
                self.assertIn("Notes:", text)
                self.assert_human_readable(text)

    def test_ut_cli_14_05_log_level_before_mcp_serve_is_accepted(self) -> None:
        """UT-CLI-14.05: --log-level before mcp serve is accepted."""
        args = cli_mod.build_parser().parse_args(["--log-level", "debug", "mcp", "serve"])
        self.assertEqual((args.command, args.mcp_command, args.log_level), ("mcp", "serve", "debug"))

    def test_ut_cli_14_06_main_serves_mcp_in_process(self) -> None:
        """UT-CLI-14.06: cli.main with mcp serve answers initialize and returns 0 at EOF."""
        message = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
        )
        stdin = io.StringIO(message + "\n")
        stdout = io.StringIO()
        with (
            mock.patch.object(sys, "stdin", stdin),
            redirect_stdout(stdout),
            redirect_stderr(io.StringIO()),
        ):
            code = cli_mod.main(["mcp", "serve"], home=self.fx.home)
        self.assertEqual(code, 0)
        reply = json.loads(stdout.getvalue())
        self.assertEqual(reply["result"]["serverInfo"]["name"], "mailquery")

    def test_help_has_no_undeclared_flags(self) -> None:
        _, stdout, _ = self.run_cli(["--help"])
        for flag in FORBIDDEN_FLAGS:
            self.assertNotIn(flag, stdout)

    def test_help_survives_broken_config(self) -> None:
        write_config(self.fx.home, "this is = = not toml\n")
        code, stdout, stderr = self.run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("usage: mailquery", stdout)
        self.assertEqual(stderr, "")

    def test_unknown_flag_returns_usage_json(self) -> None:
        payload = self.assert_error(
            2,
            self.run_cli(["search", "--since", "1y", "--format", "json"]),
            "E_USAGE",
            "search",
        )
        self.assertIn("--format", payload["error"]["message"])
        self.assertTrue(payload["error"]["hint"])

    def test_missing_command_returns_usage_json(self) -> None:
        self.assert_error(2, self.run_cli([]), "E_USAGE")

    def test_ut_cli_04_01_all_forbidden_flags_are_rejected(self) -> None:
        """UT-CLI-04.01: each nonexistent option is E_USAGE, exit 2."""
        for flag in FORBIDDEN_FLAGS:
            with self.subTest(flag=flag):
                exit_code, stdout, stderr = self.run_cli(["search", flag, "value"])
                self.assertEqual(exit_code, 2)
                payload = self.json_object(stdout)
                self.assertEqual(payload["error"]["code"], "E_USAGE")
                self.assertIn("E_USAGE", stderr)

    def test_invalid_log_level_returns_usage_json(self) -> None:
        payload = self.assert_error(
            2,
            self.run_cli(["--log-level", "loud", "search"]),
            "E_USAGE",
        )
        self.assertIn("invalid choice", payload["error"]["message"])


# --------------------------------------------------------------------------- #
# Limit validation (fails before touching the store)
# --------------------------------------------------------------------------- #


class LimitValidationTests(_CliTestCase):
    def test_search_limit_out_of_range(self) -> None:
        for value in ("0", "501", "-3"):
            with self.subTest(value=value):
                payload = self.assert_error(
                    2,
                    self.run_cli(["search", "--since", "1y", "--limit", value]),
                    "E_USAGE",
                    "search",
                )
                self.assertRegex(payload["error"]["message"], r"--limit.*\(max 500\)")
                self.assertIn("1..500", payload["error"]["hint"])

    def test_new_limit_out_of_range(self) -> None:
        payload = self.assert_error(
            2,
            self.run_cli(["new", "--limit", "501"]),
            "E_USAGE",
            "new",
        )
        self.assertIn("1..500", payload["error"]["hint"])

    def test_empty_include_mailbox_is_usage_error(self) -> None:
        self.assert_error(
            2,
            self.run_cli(["search", "--since", "1y", "--include-mailbox", ","]),
            "E_USAGE",
            "search",
        )


# --------------------------------------------------------------------------- #
# Config errors
# --------------------------------------------------------------------------- #


class ConfigErrorTests(_CliTestCase):
    def test_broken_config_returns_json_config_error(self) -> None:
        write_config(self.fx.home, "verbose = true\n")
        payload = self.assert_error(
            2,
            self.run_cli(["mailboxes"]),
            "E_CONFIG_INVALID",
            "mailboxes",
        )
        self.assertIn("verbose", payload["error"]["message"])
        self.assertTrue(payload["error"]["hint"])

    def test_command_not_executed_with_broken_config(self) -> None:
        write_config(self.fx.home, "[runtime.logging]\nlevel = \"loud\"\n")
        with mock.patch.object(cli_mod, "_execute") as execute:
            exit_code, stdout, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 2)
        execute.assert_not_called()
        self.assertEqual(self.json_object(stdout)["error"]["code"], "E_CONFIG_INVALID")


# --------------------------------------------------------------------------- #
# Success rendering
# --------------------------------------------------------------------------- #


class SuccessContractTests(_CliTestCase):
    def test_search_success_json(self) -> None:
        payload = {
            "count": 1,
            "truncated": False,
            "hint": None,
            "messages": [{"uid": 83143}],
            "scan": {"mode": "metadata", "candidates": 1, "messages_read": 1, "duration_ms": 2},
            "warnings": [],
        }
        with mock.patch.object(cli_mod, "_execute", return_value=payload):
            exit_code, stdout, stderr = self.run_cli(["search", "--since", "1y", "--subject", "invoice"])
        self.assertEqual(exit_code, 0)
        rendered = self.json_object(stdout)
        self.assertTrue(rendered["ok"])
        self.assertEqual(rendered["command"], "search")
        self.assertIsInstance(rendered["generated_at"], str)
        self.assertEqual(rendered["count"], 1)
        self.assertEqual(rendered["messages"], [{"uid": 83143}])
        self.assertEqual(rendered["warnings"], [])
        self.assertIsNone(rendered["hint"])
        self.assertEqual(stderr, "")

    def test_count_is_derived_when_missing(self) -> None:
        payload = {
            "messages": [{"uid": 1}, {"uid": 2}],
            "truncated": True,
            "hint": "narrow the query with --since",
            "warnings": [],
        }
        with mock.patch.object(cli_mod, "_execute", return_value=payload):
            exit_code, stdout, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 0)
        rendered = self.json_object(stdout)
        self.assertEqual(rendered["count"], 2)
        self.assertEqual(rendered["hint"], "narrow the query with --since")
        self.assertTrue(rendered["truncated"])

    def test_reserved_keys_from_payload_cannot_override_the_envelope(self) -> None:
        payload = {
            "ok": False,
            "command": "evil",
            "generated_at": "1999-01-01T00:00:00+00:00",
            "messages": [],
            "warnings": [],
        }
        with mock.patch.object(cli_mod, "_execute", return_value=payload):
            exit_code, stdout, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 0)
        rendered = self.json_object(stdout)
        self.assertTrue(rendered["ok"])
        self.assertEqual(rendered["command"], "search")
        self.assertNotEqual(rendered["generated_at"], "1999-01-01T00:00:00+00:00")

    def test_output_is_one_compact_json_object(self) -> None:
        payload = self.success_payload()
        with mock.patch.object(cli_mod, "_execute", return_value=payload):
            exit_code, stdout, stderr = self.run_cli(["mailboxes"])
        self.assertEqual(exit_code, 0)
        parsed = json.loads(stdout)
        self.assertEqual(
            stdout,
            json.dumps(parsed, ensure_ascii=False, indent=2) + "\n",
        )
        self.assertGreater(stdout.count("\n"), 1)
        self.assertFalse(stdout.endswith("\n\n"))
        self.assertEqual(stderr, "")

    def test_warnings_are_preserved(self) -> None:
        payload = {
            "accounts": [],
            "mailboxes": [],
            "warnings": ["W_NO_ACCOUNTS: no accounts declared in config.toml"],
        }
        with mock.patch.object(cli_mod, "_execute", return_value=payload):
            exit_code, stdout, _ = self.run_cli(["mailboxes"])
        self.assertEqual(exit_code, 0)
        rendered = self.json_object(stdout)
        self.assertEqual(rendered["warnings"], ["W_NO_ACCOUNTS: no accounts declared in config.toml"])

    def test_ut_log_03_04_debug_log_goes_to_file_not_stdout_with_end_event(self) -> None:
        """UT-LOG-03.04: event=end with exit_code and counts; the log never reaches stdout."""
        payload = self.success_payload()
        with mock.patch.object(cli_mod, "_execute", return_value=payload):
            exit_code, stdout, stderr = self.run_cli(["--log-level", "debug", "search", "--since", "1y"])
        self.assertEqual(exit_code, 0)
        self.json_object(stdout)
        self.assertNotIn("event=start", stdout)
        self.assertNotIn("event=start", stderr)
        log_path = self.fx.home / "logs" / "mailquery.log"
        self.assertTrue(log_path.is_file())
        log_text = log_path.read_text(encoding="utf-8")
        self.assertIn("event=start command=search", log_text)
        self.assertIn("event=end command=search exit_code=0 count=0 truncated=False", log_text)


# --------------------------------------------------------------------------- #
# Error rendering and exit codes
# --------------------------------------------------------------------------- #


class ErrorContractTests(_CliTestCase):
    def test_ut_cli_09_01_error_codes_map_to_documented_exit_codes(self) -> None:
        """UT-CLI-09.01: each of the 32 E_* codes of PRD §12.6 maps to its exit code."""
        cases = (
            ("E_USAGE", 2),
            ("E_CONFIG_INVALID", 2),
            ("E_CONFIG_ACCOUNT_UNKNOWN", 2),
            ("E_ACCOUNT_AMBIGUOUS", 2),
            ("E_ACCOUNT_LABELS_UNAVAILABLE", 2),
            ("E_ACCOUNT_NOT_IN_SCOPE", 2),
            ("E_MAILBOX_NOT_FOUND", 2),
            ("E_BAD_TIME", 2),
            ("E_BAD_FILTER", 2),
            ("E_STORE_NOT_FOUND", 3),
            ("E_SCHEMA_UNSUPPORTED", 3),
            ("E_PERMISSION", 3),
            ("E_STATE_CORRUPT", 3),
            ("E_CLIENT_UNSUPPORTED", 3),
            ("E_DEPENDENCY_MISSING", 3),
            ("E_CLIENT_TIMEOUT", 3),
            ("E_TIME_OUT_OF_RANGE", 4),
            ("E_SCAN_TOO_LARGE", 4), ("E_INCLUDE_MAILBOX_DISABLED", 4),
            ("E_LOCKED", 5),
            ("E_DB_BUSY", 5),
            ("E_CLIENT_BUSY", 5),
            ("E_OUTLOOK_NOT_RUNNING", 6),
            ("E_INTERNAL", 1),
            # PRD §12.6 new codes.
            ("E_DRIVER_UNKNOWN", 2),
            ("E_ATTACHMENTS_DISABLED", 2),
            ("E_PLUGIN_INCOMPATIBLE", 3),
            ("E_PLUGIN_FAILED", 3),
            ("E_ATTACHMENT_UNAVAILABLE", 3),
            ("E_ATTACHMENT_UNREADABLE", 3),
            ("E_ATTACHMENT_BLOCKED", 4),
            ("E_ATTACHMENT_TOO_LARGE", 4),
            ("E_IO", 3),
        )
        self.assertEqual(len(cases), 33)
        # The full catalogue matches the table exactly, not only the sampled codes.
        catalogue = {
            code: exit_code
            for exit_code, codes in errors._EXIT_ERRORS.items()
            for code in codes
        }
        self.assertEqual(catalogue, dict(cases))
        for code, expected_exit in cases:
            with self.subTest(code=code):
                error = MailqueryError(code, f"failure {code}", "do something useful")
                with mock.patch.object(cli_mod, "_execute", side_effect=error):
                    exit_code, stdout, stderr = self.run_cli(["search", "--since", "1y"])
                self.assertEqual(exit_code, expected_exit)
                payload = self.json_object(stdout)
                self.assertFalse(payload["ok"])
                self.assertEqual(payload["command"], "search")
                self.assertEqual(payload["error"]["code"], code)
                self.assertEqual(payload["error"]["message"], f"failure {code}")
                self.assertEqual(payload["error"]["hint"], "do something useful")
                self.assertIn(code, stderr)
                self.assertTrue(stdout.endswith("}\n"))

    def test_unexpected_exception_becomes_internal_error_with_traceback_in_log(self) -> None:
        with mock.patch.object(cli_mod, "_execute", side_effect=RuntimeError("boom")):
            exit_code, stdout, stderr = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 1)
        payload = self.json_object(stdout)
        self.assertEqual(payload["error"]["code"], "E_INTERNAL")
        self.assertIn("RuntimeError", payload["error"]["message"])
        self.assertTrue(payload["error"]["hint"])
        self.assertIn("E_INTERNAL", stderr)
        log_text = (self.fx.home / "logs" / "mailquery.log").read_text(encoding="utf-8")
        self.assertIn("event=internal_error", log_text)
        self.assertIn("Traceback", log_text)

    def test_store_is_closed_when_the_command_fails(self) -> None:
        backend = _FakeBackend()
        with (
            mock.patch.object(cli_mod, "RunLock", _FakeLock),
            mock.patch.object(cli_mod, "get_backend", return_value=backend),
            mock.patch.object(
                cli_mod,
                "run_search",
                side_effect=MailqueryError("E_BAD_FILTER", "bad filter", "fix it"),
            ),
        ):
            exit_code, stdout, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 2)
        self.assertEqual(self.json_object(stdout)["error"]["code"], "E_BAD_FILTER")
        self.assertTrue(backend.closed)

    def test_lock_busy_maps_to_exit_5(self) -> None:
        with mock.patch.object(cli_mod, "RunLock", _BusyLock):
            exit_code, stdout, stderr = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 5)
        self.assertEqual(self.json_object(stdout)["error"]["code"], "E_LOCKED")
        self.assertIn("E_LOCKED", stderr)

    def test_lock_busy_against_a_real_flock_exits_5(self) -> None:
        from mailquery.state import RunLock as RealRunLock

        write_config(self.fx.home, "[runtime.lock]\nretries = 0\n")
        holder = RealRunLock(self.fx.home)
        holder.acquire()
        self.addCleanup(holder.release)
        exit_code, stdout, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 5)
        self.assertEqual(self.json_object(stdout)["error"]["code"], "E_LOCKED")


# --------------------------------------------------------------------------- #
# Dispatch
# --------------------------------------------------------------------------- #


class DispatchTests(_CliTestCase):
    def test_get_backend_receives_test_paths_and_home_tmp(self) -> None:
        backend = _FakeBackend()
        with (
            mock.patch.object(cli_mod, "RunLock", _FakeLock),
            mock.patch.object(cli_mod, "get_backend", return_value=backend) as backend_mock,
            mock.patch.object(
                cli_mod,
                "run_mailboxes",
                return_value={"accounts": [], "mailboxes": [], "warnings": []},
            ),
        ):
            exit_code, stdout, _ = self.run_cli(["mailboxes"])
        self.assertEqual(exit_code, 0)
        backend_mock.assert_called_once_with(
            platform="darwin",
            mail_root=self.fx.mail_root,
            accounts_db=self.fx.accounts_db,
            tmp_root=self.fx.home / "tmp",
        )
        self.assertTrue(backend.closed)
        self.assertTrue(self.json_object(stdout)["ok"])

    def test_search_dispatch_builds_filters(self) -> None:
        write_config(self.fx.home, '[commands.search]\nallow_include_mailbox = true\n\n' + DEFAULT_CONFIG)
        backend, config = _FakeBackend(), cli_mod.load_config(self.fx.home)
        with (
            mock.patch.object(cli_mod, "RunLock", _FakeLock),
            mock.patch.object(cli_mod, "get_backend", return_value=backend),
            mock.patch.object(
                cli_mod,
                "run_search",
                return_value={"messages": [], "truncated": False, "hint": None, "warnings": []},
            ) as run_mock,
        ):
            exit_code, stdout, _ = self.run_cli(
                [
                    "search", "--since", "1y",
                    "--subject",
                    "a",
                    "--subject",
                    "b",
                    "--text",
                    "hello world",
                    "--from",
                    "sender@example.com",
                    "--to",
                    "me@example.com",
                    "--cc",
                    "cc@example.com",
                    "--unread",
                    "--flagged",
                    "--has-attachments",
                    "--include-mailbox",
                    "Facturas,Archivo",
                    "--include-mailbox",
                    "INBOX",
                    "--limit",
                    "5",
                ]
            )
        self.assertEqual(exit_code, 0)
        rendered = self.json_object(stdout)
        self.assertEqual(rendered["count"], 0)
        run_mock.assert_called_once()
        _, call_config, filters = run_mock.call_args.args
        self.assertEqual(call_config.home, config.home)
        self.assertIsInstance(filters, Filters)
        self.assertEqual(filters.subject, ("a", "b"))
        self.assertEqual(filters.text, ("hello world",))
        self.assertEqual(filters.from_, ("sender@example.com",))
        self.assertEqual(filters.to, ("me@example.com",))
        self.assertEqual(filters.cc, ("cc@example.com",))
        self.assertTrue(filters.unread)
        self.assertTrue(filters.flagged)
        self.assertTrue(filters.has_attachments)
        self.assertEqual(filters.include_mailboxes, ("Facturas", "Archivo", "INBOX"))
        self.assertEqual(filters.limit, 5)
        self.assertIsNotNone(filters.since)
        self.assertIsNone(filters.until)

    def test_show_dispatch(self) -> None:
        write_config(self.fx.home, DEFAULT_CONFIG)
        backend = _FakeBackend()
        with (
            mock.patch.object(cli_mod, "RunLock", _FakeLock),
            mock.patch.object(cli_mod, "get_backend", return_value=backend),
            mock.patch.object(
                cli_mod,
                "run_show",
                return_value={
                    "message": {"uid": prefixed_uid(83143)},
                    "warnings": [],
                    "call_warnings": [],
                    "message_warnings": [],
                },
            ) as run_mock,
        ):
            exit_code, stdout, _ = self.run_cli(["show", "83143"])
        self.assertEqual(exit_code, 0)
        run_mock.assert_called_once()
        # run_show(backend, config, uid): it receives the config.
        _, call_config, call_uid = run_mock.call_args.args
        self.assertEqual(call_config.home, self.fx.home)
        self.assertEqual(call_uid, 83143)
        payload = self.json_object(stdout)
        self.assertEqual(shown_message(payload), {"uid": prefixed_uid(83143)})
        self.assertEqual(payload["failed"], [])
        self.assertEqual(payload["not_delivered"], [])

    def test_new_dispatch_peek_and_limit(self) -> None:
        backend = _FakeBackend()
        state_store = object()
        payload = {
            "messages": [],
            "truncated": False,
            "hint": None,
            "cursor": {"previous": None, "current": None},
            "warnings": [],
        }
        with (
            mock.patch.object(cli_mod, "RunLock", _FakeLock),
            mock.patch.object(cli_mod, "get_backend", return_value=backend),
            mock.patch.object(cli_mod, "StateStore", return_value=state_store) as state_mock,
            mock.patch.object(cli_mod, "run_new", return_value=payload) as run_mock,
        ):
            exit_code, stdout, _ = self.run_cli(["new", "--peek", "--limit", "7"])
        self.assertEqual(exit_code, 0)
        state_mock.assert_called_once()
        store_args, _store_kwargs = state_mock.call_args
        self.assertEqual(store_args[0], self.fx.home)
        self.assertTrue(callable(store_args[1]))
        self.assertEqual(run_mock.call_args.args[2], state_store)
        self.assertEqual(
            run_mock.call_args.kwargs,
            {
                "peek": True,
                "limit": 7,
                "url_mode": "neutralize",
                "fields": None,
                "keep_quoted": False,
                "max_bytes": None,
                "compact": False,
                "generated_at": mock.ANY,
            },
        )
        rendered = self.json_object(stdout)
        self.assertEqual(rendered["cursor"], {"previous": None, "current": None})
        self.assertEqual(rendered["count"], 0)


class _InjectedBackend(_FakeBackend):
    """Backend instance passed to ``main(backend=...)`` (the Outlook fake later)."""

    driver = "injected"

    def __init__(self) -> None:
        super().__init__()
        self.parsed: list = []
        self.bound_home: Path | None = None

    def bind_home(self, home: Path) -> None:
        self.bound_home = home

    def parse_native_id(self, native_id: str) -> str:
        self.parsed.append(native_id)
        if not str(native_id).isalnum():
            raise MailqueryError("E_USAGE", f"invalid uid {native_id!r}", "use a hex uid")
        return str(native_id).upper()

    def doctor_checks(self) -> list[dict]:
        return [{"name": "fake_check", "ok": True, "detail": "from the backend"}]


class BackendInjectionTests(_CliTestCase):
    """``main(..., backend=...)``: the CLI obtains, uses and closes the backend."""

    def run_injected(self, argv, backend, **kwargs):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli_mod.main(argv, home=self.fx.home, backend=backend, **kwargs)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_injected_backend_is_used_logged_and_closed(self) -> None:
        backend = _InjectedBackend()
        with (
            mock.patch.object(cli_mod, "get_backend") as get_mock,
            mock.patch.object(
                cli_mod,
                "run_mailboxes",
                return_value={"accounts": [], "mailboxes": [], "warnings": []},
            ) as run_mock,
        ):
            exit_code, stdout, _ = self.run_injected(["mailboxes"], backend)
        self.assertEqual(exit_code, 0)
        get_mock.assert_not_called()
        self.assertIs(run_mock.call_args.args[0], backend)
        self.assertTrue(backend.closed)
        self.assertEqual(backend.bound_home, self.fx.home)
        log_text = (self.fx.home / "logs" / "mailquery.log").read_text(encoding="utf-8")
        self.assertIn("backend=injected", log_text)

    def test_without_injection_the_platform_backend_is_requested(self) -> None:
        backend = _FakeBackend()
        with (
            mock.patch.object(cli_mod, "get_backend", return_value=backend) as get_mock,
            mock.patch.object(
                cli_mod,
                "run_mailboxes",
                return_value={"accounts": [], "mailboxes": [], "warnings": []},
            ),
        ):
            exit_code, _, _ = self.run_cli(
                ["mailboxes"], mail_root=None, accounts_db=None
            )
        self.assertEqual(exit_code, 0)
        get_mock.assert_called_once_with(
            platform=None,
            mail_root=None,
            accounts_db=None,
            tmp_root=self.fx.home / "tmp",
        )
        self.assertTrue(backend.closed)

    def test_injected_backend_is_closed_when_the_command_fails(self) -> None:
        backend = _InjectedBackend()
        with mock.patch.object(
            cli_mod,
            "run_search",
            side_effect=MailqueryError("E_BAD_FILTER", "bad filter", "fix it"),
        ):
            exit_code, stdout, _ = self.run_injected(["search", "--since", "1y"], backend)
        self.assertEqual(exit_code, 2)
        self.assertEqual(self.json_object(stdout)["error"]["code"], "E_BAD_FILTER")
        self.assertTrue(backend.closed)

    def test_show_uid_is_validated_by_the_backend_before_the_home_exists(self) -> None:
        backend = _InjectedBackend()
        with tempfile.TemporaryDirectory() as tmp:
            missing_home = Path(tmp) / "no-home"
            stdout = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(io.StringIO()):
                code = cli_mod.main(
                    ["show", "not-hex"], home=missing_home, backend=backend
                )
            self.assertEqual(code, 2)
            self.assertEqual(self.json_object(stdout.getvalue())["error"]["code"], "E_USAGE")
            self.assertEqual(backend.parsed, ["not-hex"])
            self.assertFalse(missing_home.exists())
            self.assertFalse(backend.closed)  # never obtained, never opened

    def test_show_passes_the_backend_uid_to_run_show(self) -> None:
        write_config(self.fx.home, DEFAULT_CONFIG)
        backend = _InjectedBackend()
        with mock.patch.object(
            cli_mod, "run_show", return_value={"message": {}, "warnings": []}
        ) as run_mock:
            exit_code, _, _ = self.run_injected(["show", "ab12"], backend)
        self.assertEqual(exit_code, 0)
        self.assertEqual(run_mock.call_args.args[2], "AB12")

    def test_doctor_is_common_checks_plus_the_backend_checks(self) -> None:
        backend = _InjectedBackend()
        exit_code, stdout, _ = self.run_injected(["doctor", "--json"], backend)
        self.assertEqual(exit_code, 0)
        names = [check["name"] for check in self.json_object(stdout)["checks"]]
        self.assertEqual(
            names, ["python", "home", "driver", "fake_check", "config", "state", "lock"]
        )
        self.assertTrue(backend.closed)


# --------------------------------------------------------------------------- #
# Logging setup / precedence
# --------------------------------------------------------------------------- #


class LoggingConfigTests(_CliTestCase):
    def test_ut_cli_05_01_log_level_flag_overrides_config(self) -> None:
        """UT-CLI-05.01: --log-level debug overrides [runtime.logging].level."""
        write_config(
            self.fx.home,
            '[runtime.logging]\nlevel = "debug"\nmax_size_mb = 14\n',
        )
        payload = self.success_payload()
        with (
            mock.patch.object(cli_mod, "setup_logging", return_value="run-1") as setup_mock,
            mock.patch.object(cli_mod, "_execute", return_value=payload),
        ):
            exit_code, _, _ = self.run_cli(["search", "--since", "1y"])
            self.assertEqual(exit_code, 0)
            self.assertEqual(
                setup_mock.call_args.args,
                (self.fx.home, "debug", 14, False),
            )
            setup_mock.reset_mock()
            exit_code, _, _ = self.run_cli(["--log-level", "error", "search", "--since", "1y"])
            self.assertEqual(exit_code, 0)
            self.assertEqual(
                setup_mock.call_args.args,
                (self.fx.home, "error", 14, False),
            )

    def test_ut_cli_05_02_log_level_after_the_subcommand_is_a_usage_error(self) -> None:
        """UT-CLI-05.02: --log-level after the subcommand => E_USAGE (global option only)."""
        for argv in (
            ["search", "--since", "1y", "--log-level", "debug"],
            ["mailboxes", "--log-level", "debug"],
            ["new", "--log-level=debug"],
        ):
            with self.subTest(argv=argv):
                self.assert_error(2, self.run_cli(argv), "E_USAGE")
        self.assertFalse((self.fx.home / "logs" / "mailquery.log").exists())

    def test_ut_log_05_01_without_json_the_text_log_is_used_and_jsonl_is_untouched(self) -> None:
        """UT-LOG-05.01: no key or false writes mailquery.log in text and leaves mailquery.jsonl and its rotated files alone."""
        self.addCleanup(_close_log_handlers)
        logs = self.fx.home / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        jsonl = logs / "mailquery.jsonl"
        rotated = logs / "mailquery.jsonl.1"
        for label, config in (("absent", None), ("false", "[runtime.logging]\njson = false\n")):
            with self.subTest(config=label):
                jsonl.write_text("json sentinel\n", encoding="utf-8")
                rotated.write_text("rotated sentinel\n", encoding="utf-8")
                if config is not None:
                    write_config(self.fx.home, config)
                code, _, _ = self.run_cli(["search", "--since", "1y"])
                self.assertEqual(code, 0)
                text = (logs / "mailquery.log").read_text(encoding="utf-8")
                self.assertRegex(
                    text,
                    r"(?m)^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3} INFO  "
                    r"mailquery\.cli run=[0-9a-f]{12} event=start ",
                )
                self.assertEqual(jsonl.read_text(encoding="utf-8"), "json sentinel\n")
                self.assertEqual(
                    rotated.read_text(encoding="utf-8"), "rotated sentinel\n"
                )
                self.assertFalse((logs / "mailquery.jsonl.2").exists())

    def test_ut_log_05_02_with_json_true_only_the_jsonl_changes(self) -> None:
        """UT-LOG-05.02: with true, only mailquery.jsonl is written; an existing mailquery.log does not change."""
        self.addCleanup(_close_log_handlers)
        logs = self.fx.home / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        text_log = logs / "mailquery.log"
        text_log.write_text("text sentinel\n", encoding="utf-8")
        text_rotated = logs / "mailquery.log.1"
        text_rotated.write_text("text rotated sentinel\n", encoding="utf-8")
        write_config(self.fx.home, "[runtime.logging]\njson = true\n")
        code, _, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(code, 0)
        jsonl = logs / "mailquery.jsonl"
        objects = [
            json.loads(line) for line in jsonl.read_text(encoding="utf-8").splitlines()
        ]
        self.assertTrue(objects)
        for obj in objects:
            self.assertIn("ts", obj)
        self.assertEqual(text_log.read_text(encoding="utf-8"), "text sentinel\n")
        self.assertEqual(
            text_rotated.read_text(encoding="utf-8"), "text rotated sentinel\n"
        )
        self.assertFalse((logs / "mailquery.jsonl.1").exists())

    def test_ut_log_06_01_internal_error_hint_names_the_active_log_file(self) -> None:
        """UT-LOG-06.01: the E_INTERNAL hint names mailquery.jsonl with [runtime.logging].json = true and mailquery.log without it."""
        self.addCleanup(_close_log_handlers)
        with mock.patch.object(cli_mod, "_execute", side_effect=RuntimeError("boom")):
            payload = self.assert_error(1, self.run_cli(["search", "--since", "1y"]), "E_INTERNAL")
        hint = payload["error"]["hint"]
        self.assertIn("mailquery.log", hint)
        self.assertNotIn("mailquery.jsonl", hint)
        write_config(self.fx.home, "[runtime.logging]\njson = true\n")
        with mock.patch.object(cli_mod, "_execute", side_effect=RuntimeError("boom")):
            payload = self.assert_error(1, self.run_cli(["search", "--since", "1y"]), "E_INTERNAL")
        hint = payload["error"]["hint"]
        self.assertIn("mailquery.jsonl", hint)
        self.assertNotIn("mailquery.log", hint)

    def test_defaults_when_no_config_and_no_flag(self) -> None:
        payload = self.success_payload()
        with (
            mock.patch.object(cli_mod, "setup_logging", return_value="run-1") as setup_mock,
            mock.patch.object(cli_mod, "_execute", return_value=payload),
        ):
            exit_code, _, _ = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(setup_mock.call_args.args, (self.fx.home, "info", 10, False))

    def test_ut_cfg_05_02_non_boolean_json_is_config_invalid_logged_in_text(self) -> None:
        """UT-CFG-05.02: json = "yes" ⇒ E_CONFIG_INVALID (exit 2), logged in text in mailquery.log."""
        write_config(self.fx.home, '[runtime.logging]\njson = "yes"\n')
        self.assert_error(2, self.run_cli(["search", "--since", "1y"]), "E_CONFIG_INVALID")
        logs = self.fx.home / "logs"
        text = (logs / "mailquery.log").read_text(encoding="utf-8")
        self.assertIn("code=E_CONFIG_INVALID", text)
        self.assertRegex(text, r"(?m)^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3} ERROR ")
        self.assertFalse((logs / "mailquery.jsonl").exists())

    def test_ut_cfg_05_03_json_true_with_another_invalid_key_logs_in_text(self) -> None:
        """UT-CFG-05.03: json = true with another invalid key ⇒ E_CONFIG_INVALID, text log, no jsonl."""
        write_config(self.fx.home, "[runtime.logging]\njson = true\nbogus = 1\n")
        self.assert_error(2, self.run_cli(["search", "--since", "1y"]), "E_CONFIG_INVALID")
        logs = self.fx.home / "logs"
        text = (logs / "mailquery.log").read_text(encoding="utf-8")
        self.assertIn("code=E_CONFIG_INVALID", text)
        self.assertIn("bogus", text)
        self.assertFalse((logs / "mailquery.jsonl").exists())


# --------------------------------------------------------------------------- #
# doctor
# --------------------------------------------------------------------------- #


class DoctorTests(_CliTestCase):
    def _doctor(self, **kwargs) -> dict:
        exit_code, stdout, stderr = self.run_cli(["doctor", "--json"], **kwargs)
        self.assertEqual(exit_code, 0, "doctor must always exit 0")
        self.assertEqual(stderr, "")
        payload = self.json_object(stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["command"], "doctor")
        self.assertIn("generated_at", payload)
        self.assertIsInstance(payload["checks"], list)
        return payload

    def test_doctor_default_output_is_human_readable(self) -> None:
        exit_code, stdout, stderr = self.run_cli(["doctor"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        self.assertFalse(
            stdout.lstrip().startswith("{"), "default doctor output must be text"
        )
        self.assertIn("mailquery doctor - environment and read-only diagnosis", stdout)
        self.assertIn("Checks:", stdout)
        self.assertIn("[ok]", stdout)
        self.assertIn("Result: 11/11 checks passed", stdout)
        self.assertIn("Notes:", stdout)
        self.assertIn("mailquery doctor --json", stdout)
        self.assertNotIn('"checks"', stdout)
        for line in stdout.splitlines():
            self.assertLessEqual(len(line), 100, f"doctor line too long: {line!r}")

    def test_doctor_human_report_shows_failures(self) -> None:
        exit_code, stdout, stderr = self.run_cli(
            ["doctor"], mail_root=self.fx.root / "missing-mail"
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        self.assertIn("[FAIL]", stdout)
        self.assertIn("Result: ", stdout)
        self.assertIn("failed)", stdout)
        self.assertIn("E_STORE_NOT_FOUND", stdout)
        self.assertNotIn('"checks"', stdout)

    def test_doctor_validates_account_resolution(self) -> None:
        write_config(self.fx.home, '[scope."No Such Account"]\n')
        payload = self._doctor()
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertFalse(config["ok"])
        self.assertIn("E_CONFIG_ACCOUNT_UNKNOWN", config["detail"])

    def test_doctor_validates_mailbox_resolution(self) -> None:
        content = f'[scope."{ICLOUD_LABEL}"]\nmailbox_list = ["No Such Folder"]\n'
        write_config(self.fx.home, content)
        payload = self._doctor()
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertFalse(config["ok"])
        self.assertIn("E_MAILBOX_NOT_FOUND", config["detail"])

    def test_doctor_distinguishes_missing_and_empty_config(self) -> None:
        payload = self._doctor()
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertTrue(config["ok"])
        self.assertIn("no config.toml (optional)", config["detail"])

        write_config(self.fx.home, "# template only\n")
        payload = self._doctor()
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertTrue(config["ok"])
        self.assertIn("exists but declares no [scope.*] blocks", config["detail"])

    def test_doctor_lists_available_accounts_when_none_declared(self) -> None:
        payload = self._doctor()
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertTrue(config["ok"])
        self.assertIn("0 account block(s) declared", config["detail"])
        self.assertIn("available: iCloud (fixture@icloud.com)", config["detail"])
        self.assertIn("Gmail (fixture@gmail.com)", config["detail"])

        write_config(self.fx.home, '# template\n[scope."No Such Account"]\n')
        payload = self._doctor()
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertFalse(config["ok"])
        self.assertIn("E_CONFIG_ACCOUNT_UNKNOWN", config["detail"])

    def test_doctor_reports_all_required_checks(self) -> None:
        payload = self._doctor()
        names = [check["name"] for check in payload["checks"]]
        self.assertEqual(
            names,
            [
                "python",
                "home",
                "driver",
                "store",
                "envelope_index",
                "schema",
                "readonly_strategy",
                "accounts_db",
                "config",
                "state",
                "lock",
            ],
        )
        for check in payload["checks"]:
            self.assertEqual(set(check), {"name", "ok", "detail"})
            self.assertIsInstance(check["ok"], bool)
            self.assertIsInstance(check["detail"], str)
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertTrue(by_name["python"]["ok"])
        self.assertTrue(by_name["home"]["ok"])
        self.assertTrue(by_name["config"]["ok"])

    def test_ut_cli_10_01_broken_store_marks_dependants_not_evaluated(self) -> None:
        """UT-CLI-10.01: store fails => envelope_index/schema/readonly_strategy/config not evaluated."""
        write_config(self.fx.home)
        payload = self._doctor(mail_root=self.fx.root / "missing-mail")
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["store"]["ok"])
        self.assertIn("E_STORE_NOT_FOUND", by_name["store"]["detail"])
        self.assertFalse(by_name["envelope_index"]["ok"])
        self.assertEqual(by_name["envelope_index"]["detail"], "not evaluated: store failed")
        for name in ("schema", "readonly_strategy"):
            self.assertFalse(by_name[name]["ok"])
            self.assertEqual(by_name[name]["detail"], "not evaluated: envelope_index failed")
        self.assertFalse(by_name["config"]["ok"])
        self.assertEqual(by_name["config"]["detail"], "not evaluated: schema failed")
        for name in ("python", "home", "accounts_db", "state", "lock"):
            self.assertTrue(by_name[name]["ok"], by_name[name])
            self.assertFalse(by_name[name]["detail"].startswith("not evaluated"))

    def test_ut_cli_10_02_broken_store_without_blocks_config_is_ok_and_unknown(self) -> None:
        """UT-CLI-10.02: store fails, no blocks => config ok=true, accounts unknown (schema failed)."""
        payload = self._doctor(mail_root=self.fx.root / "missing-mail")
        config = next(check for check in payload["checks"] if check["name"] == "config")
        self.assertTrue(config["ok"])
        self.assertIn(
            "0 account block(s) declared; available accounts: unknown (schema failed)",
            config["detail"],
        )

    def test_ut_cli_10_03_envelope_index_failure_blocks_schema_and_strategy(self) -> None:
        """UT-CLI-10.03: envelope_index fails with store ok => schema/readonly_strategy not evaluated."""
        error = MailqueryError("E_PERMISSION", "Envelope Index is not readable", "grant access")
        with mock.patch.object(apple_mail_mod, "probe_envelope_index", side_effect=error):
            payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertTrue(by_name["store"]["ok"])
        self.assertFalse(by_name["envelope_index"]["ok"])
        self.assertIn("E_PERMISSION", by_name["envelope_index"]["detail"])
        for name in ("schema", "readonly_strategy"):
            self.assertFalse(by_name[name]["ok"])
            self.assertEqual(by_name[name]["detail"], "not evaluated: envelope_index failed")

    def test_ut_cli_10_04_schema_failure_blocks_resolution_but_not_syntax(self) -> None:
        """UT-CLI-10.04: schema fails => block resolution not evaluated; invalid syntax still reported."""
        write_config(self.fx.home)
        with mock.patch.object(apple_mail_mod, "open_store", side_effect=RuntimeError("kaboom")):
            payload = self._doctor()
            by_name = {check["name"]: check for check in payload["checks"]}
            self.assertTrue(by_name["envelope_index"]["ok"])
            self.assertFalse(by_name["schema"]["ok"])
            self.assertFalse(by_name["config"]["ok"])
            self.assertEqual(by_name["config"]["detail"], "not evaluated: schema failed")

            write_config(self.fx.home, "unknown_key = 1\n")
            payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["config"]["ok"])
        self.assertIn("E_CONFIG_INVALID", by_name["config"]["detail"])

    def test_ut_cli_10_05_no_blocks_and_accounts_db_down_reports_unavailable(self) -> None:
        """UT-CLI-10.05: no blocks, dependency ok, accounts_db down => Accounts4.sqlite unavailable."""
        payload = self._doctor(accounts_db=self.fx.root / "missing-accounts.sqlite")
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertTrue(by_name["schema"]["ok"])
        self.assertFalse(by_name["accounts_db"]["ok"])
        self.assertTrue(by_name["config"]["ok"])
        self.assertIn(
            "available accounts: unknown (Accounts4.sqlite unavailable)",
            by_name["config"]["detail"],
        )

    def test_ut_cli_11_01_state_without_cursor_explains_first_run(self) -> None:
        """UT-CLI-11.01: lookback = "15min" and no state.json => the section 12.8 detail."""
        write_config(self.fx.home, '[commands.new]\nlookback = "15min"\n')
        payload = self._doctor()
        state = next(check for check in payload["checks"] if check["name"] == "state")
        self.assertTrue(state["ok"])
        self.assertEqual(
            state["detail"],
            "no state yet; the next new run is a first run and emits the messages "
            "received in the last 15min before the newest message",
        )

    def test_ut_cli_11_02_state_with_cursor_reports_it(self) -> None:
        """UT-CLI-11.02: with a cursor => cursor last_date_received=<n> last_uid=<n>."""
        write_state(
            self.fx.home,
            {
                "schema": 1,
                "updated_at": "",
                "last_run": None,
                "cursor": {
                    "last_date_received": 1700000000,
                    "last_uid": 42,
                    "lookback_seconds": 600,
                },
                "emitted_uids": [],
            },
        )
        payload = self._doctor()
        state = next(check for check in payload["checks"] if check["name"] == "state")
        self.assertTrue(state["ok"])
        self.assertEqual(
            state["detail"],
            "schema: 1 (migration pending); cursor last_date_received=1700000000 "
            "last_uid=apple_mail:42",
        )

    def test_ut_st_06_06_doctor_reports_migration_pending_then_schema_2(self) -> None:
        """UT-ST-06.06: ``doctor`` reports ``schema: 1 (migration pending)`` until it is persisted."""
        write_config(self.fx.home, DEFAULT_CONFIG)
        write_state(
            self.fx.home,
            {
                "schema": 1,
                "updated_at": "",
                "last_run": None,
                "cursor": {
                    "last_date_received": 1700000000,
                    "last_uid": 42,
                    "lookback_seconds": 600,
                },
                "emitted_uids": [42],
            },
        )
        payload = self._doctor()
        state = next(check for check in payload["checks"] if check["name"] == "state")
        self.assertTrue(state["ok"])
        self.assertEqual(
            state["detail"],
            "schema: 1 (migration pending); cursor last_date_received=1700000000 "
            "last_uid=apple_mail:42",
        )

        exit_code, _stdout, stderr = self.run_cli(["new"])
        self.assertEqual(exit_code, 0, stderr)
        payload = self._doctor()
        state = next(check for check in payload["checks"] if check["name"] == "state")
        self.assertTrue(state["ok"])
        self.assertTrue(state["detail"].startswith("schema: 2; cursor last_date_received="))
        self.assertTrue(state["detail"].endswith("last_uid=apple_mail:83170"))

    def test_ut_st_06_07_doctor_reports_pruned_ring_and_invalid_cursor_driver(self) -> None:
        """UT-ST-06.07: ``doctor`` reports the ring pruning and the uninstalled cursor driver."""
        write_config(self.fx.home, DEFAULT_CONFIG)
        write_state(
            self.fx.home,
            {
                "schema": 2,
                "updated_at": "",
                "last_run": None,
                "cursor": {
                    "last_date_received": 1700000000,
                    "last_uid": "apple_mail:1",
                    "lookback_seconds": 600,
                },
                "emitted_uids": ["graph:1", "graph:2"],
            },
        )
        payload = self._doctor()
        state = next(check for check in payload["checks"] if check["name"] == "state")
        self.assertTrue(state["ok"])
        self.assertIn(
            "pruned 2 emitted uid(s) of uninstalled drivers: graph", state["detail"]
        )

        # A cursor of an uninstalled driver is E_STATE_CORRUPT (DP-03 lifecycle).
        write_state(
            self.fx.home,
            {
                "schema": 2,
                "updated_at": "",
                "last_run": None,
                "cursor": {
                    "last_date_received": 1700000000,
                    "last_uid": "graph:1",
                    "lookback_seconds": 600,
                },
                "emitted_uids": [],
            },
        )
        payload = self._doctor()
        state = next(check for check in payload["checks"] if check["name"] == "state")
        self.assertFalse(state["ok"])
        self.assertIn("E_STATE_CORRUPT", state["detail"])
        self.assertIn("graph", state["detail"])

    def test_ut_cli_12_01_envelope_index_with_shm_opens_live_ro(self) -> None:
        """UT-CLI-12.01: -shm present => the live database is opened; strategy live_ro."""
        fx = build_store(extended=True)
        self.addCleanup(fx.cleanup)
        payload = self._doctor(home=fx.home, mail_root=fx.mail_root, accounts_db=fx.accounts_db)
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertTrue(by_name["envelope_index"]["ok"], by_name["envelope_index"])
        self.assertTrue(by_name["readonly_strategy"]["ok"])
        self.assertTrue(by_name["readonly_strategy"]["detail"].startswith("live_ro:"))

    def test_ut_cli_12_02_unreadable_envelope_index_fails(self) -> None:
        """UT-CLI-12.02: base unreadable (permission, mocked on every OS) => ok=false."""
        # File modes/ACLs are not reliable across OSes and users: make the
        # open of the base itself fail with a permission error, on every OS.
        with mock.patch("mailquery.store.shutil.copy2", side_effect=PermissionError("denied")):
            payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["envelope_index"]["ok"])
        self.assertIn("E_PERMISSION", by_name["envelope_index"]["detail"])
        self.assertFalse(by_name["schema"]["ok"])

    def test_doctor_tolerates_unexpected_store_errors(self) -> None:
        with (
            mock.patch.object(apple_mail_mod, "detect_version", side_effect=RuntimeError("kaboom")),
            mock.patch.object(apple_mail_mod, "open_store", side_effect=RuntimeError("kaboom")),
        ):
            payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["store"]["ok"])
        self.assertIn("RuntimeError", by_name["store"]["detail"])
        self.assertFalse(by_name["schema"]["ok"])

    def test_doctor_envelope_index_preserves_detection_error(self) -> None:
        error = MailqueryError(
            "E_PERMISSION",
            "cannot read ~/Library/Mail/PersistenceInfo.plist: permission denied",
            "grant Full Disk Access to the application running mailquery",
        )
        with (
            mock.patch.object(apple_mail_mod, "detect_version", side_effect=error),
            mock.patch.object(apple_mail_mod, "open_store", side_effect=error),
        ):
            payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        # The cause stays in the first failing check; dependants are not evaluated.
        self.assertIn("E_PERMISSION", by_name["store"]["detail"])
        self.assertFalse(by_name["envelope_index"]["ok"])
        self.assertEqual(by_name["envelope_index"]["detail"], "not evaluated: store failed")

    def test_doctor_without_blocks_lists_every_account_label(self) -> None:
        # Labels of accounts that have no folders in the store are still listed.
        from tests.test_config import MISSING_LABEL, _fake_labels

        backend = AppleMailBackend(
            mail_root=self.fx.mail_root,
            labels=_fake_labels(),
            tmp_root=self.fx.home / "tmp",
        )
        exit_code, stdout, _ = self._run_with_backend(["doctor", "--json"], backend)
        self.assertEqual(exit_code, 0)
        config = next(c for c in json.loads(stdout)["checks"] if c["name"] == "config")
        self.assertTrue(config["ok"])
        self.assertIn("available:", config["detail"])
        self.assertIn(MISSING_LABEL, config["detail"])

    def _run_with_backend(self, argv, backend):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli_mod.main(argv, home=self.fx.home, backend=backend)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_doctor_reports_invalid_config_but_exits_zero(self) -> None:
        write_config(self.fx.home, "unknown_key = 1\n")
        payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["config"]["ok"])
        self.assertIn("E_CONFIG_INVALID", by_name["config"]["detail"])

    def test_doctor_tolerates_a_broken_home(self) -> None:
        broken_home = self.fx.root / "broken-home"
        broken_home.write_text("not a directory", encoding="utf-8")
        payload = self._doctor(home=broken_home)
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["home"]["ok"])
        if sys.platform != "win32":
            # On Windows reading "<file>/config.toml" is "not found", so the
            # config check legitimately passes there.
            self.assertFalse(by_name["config"]["ok"])

    def _home_check(self, home: Path) -> dict:
        backend = AppleMailBackend(
            mail_root=self.fx.mail_root,
            accounts_db=self.fx.accounts_db,
            tmp_root=home / "tmp",
        )
        self.addCleanup(backend.close)
        checks = cli_mod._collect_doctor_checks(home, backend)
        return next(check for check in checks if check["name"] == "home")

    def test_ut_cli_13_01_home_with_mode_0755_fails(self) -> None:
        """UT-CLI-13.01: POSIX home 0755 => home ok=false (Windows: writable => ok)."""
        home = self.fx.root / "home-0755"
        home.mkdir()
        if sys.platform != "win32":
            home.chmod(0o755)
        # Skip the self-repairing chmod so the doctor sees the real mode.
        with mock.patch.object(cli_mod, "ensure_app_home"):
            for name in cli_mod.APP_HOME_SUBDIRS:
                (home / name).mkdir(mode=0o700, exist_ok=True)
            check = self._home_check(home)
        if sys.platform != "win32":
            self.assertFalse(check["ok"])
            self.assertIn("mode=0o755", check["detail"])
        else:
            self.assertTrue(check["ok"], check["detail"])

    def test_ut_cli_13_02_win32_probe_file_permission_error_fails(self) -> None:
        """UT-CLI-13.02: win32 patched, probe file creation raises PermissionError => ok=false."""
        home = self.fx.root / "home-win32"
        with (
            mock.patch.object(sys, "platform", "win32"),
            mock.patch.object(Path, "write_bytes", side_effect=PermissionError("denied")),
        ):
            check = self._home_check(home)
        self.assertFalse(check["ok"])
        self.assertIn("not writable", check["detail"])

    def test_doctor_reports_lock_contention_but_exits_zero(self) -> None:
        from mailquery.state import RunLock as RealRunLock

        holder = RealRunLock(self.fx.home)
        holder.acquire()
        self.addCleanup(holder.release)
        payload = self._doctor()
        by_name = {check["name"]: check for check in payload["checks"]}
        self.assertFalse(by_name["lock"]["ok"])
        self.assertIn("another", by_name["lock"]["detail"])


# --------------------------------------------------------------------------- #
# UT-DRV-05 — doctor `driver` check (AC-02, AC-18, PRD §12.8)
# --------------------------------------------------------------------------- #

MACOS_DRIVER_ORDER = [
    "python", "home", "driver", "store", "envelope_index", "schema",
    "readonly_strategy", "accounts_db", "config", "state", "lock",
]
WINDOWS_DRIVER_ORDER = [
    "python", "home", "driver", "pywin32", "outlook", "stores",
    "readonly_strategy", "object_model_guard", "config", "state", "lock",
]


class DriverDoctorTests(_CliTestCase):
    """UT-DRV-05 — the ``driver`` check of ``doctor`` (AC-02, AC-18)."""

    def _registry(self, *entry_points) -> BackendRegistry:
        return BackendRegistry(
            platform=sys.platform,
            entry_points=[*internal_entry_points(), *entry_points],
        )

    def _run_doctor(self, registry: BackendRegistry, *, argv=("doctor", "--json"), **kwargs):
        with mock.patch.object(cli_mod, "BackendRegistry", lambda: registry):
            return self.run_cli(list(argv), **kwargs)

    def _doctor(self, registry: BackendRegistry | None = None, **kwargs) -> dict:
        registry = registry if registry is not None else self._registry()
        exit_code, stdout, stderr = self._run_doctor(registry, **kwargs)
        self.assertEqual(exit_code, 0, "doctor must always exit 0")
        self.assertEqual(stderr, "")
        return self.json_object(stdout)

    @staticmethod
    def _by_name(payload: dict) -> dict[str, dict]:
        return {check["name"]: check for check in payload["checks"]}

    @staticmethod
    def _windows_ordered() -> list[str]:
        """``_DoctorRun.ordered()`` with the Windows backend checks (platform-independent)."""
        run = cli_mod._DoctorRun(Path(tempfile.gettempdir()))
        for name in ("python", "home", "driver"):
            run.record(name, True, "detail")
        run.backend_checks = [
            {"name": name, "ok": True, "detail": "detail"}
            for name in ("pywin32", "outlook", "stores", "readonly_strategy", "object_model_guard")
        ]
        for name in ("config", "state", "lock"):
            run.record(name, True, "detail")
        return [check["name"] for check in run.ordered()]

    def _native_detail(self, version: str | None = None) -> str:
        version = package_version() if version is None else version
        return (
            f"apple_mail (api=1; pkg {version}; network=false; readonly=structural; "
            "body_local=true; attachments=local; native_order=numeric)"
        )

    def test_ut_drv_05_01_check_order_is_macos_and_windows_with_driver_after_home(self) -> None:
        """UT-DRV-05.01: `driver` sits after `home` in the macOS and Windows orders."""
        payload = self._doctor()
        self.assertEqual([check["name"] for check in payload["checks"]], MACOS_DRIVER_ORDER)
        self.assertEqual(self._windows_ordered(), WINDOWS_DRIVER_ORDER)

    def test_ut_drv_05_02_detail_lists_api_package_and_capabilities(self) -> None:
        """UT-DRV-05.02: the detail has api, pkg, network, readonly, body_local, attachments, native_order."""
        payload = self._doctor()
        driver = self._by_name(payload)["driver"]
        self.assertTrue(driver["ok"], driver)
        self.assertEqual(driver["detail"], self._native_detail() + "; no declared drivers")
        for token in (
            "api=1",
            "pkg ",
            "network=false",
            "readonly=structural",
            "body_local=true",
            "attachments=local",
            "native_order=numeric",
        ):
            self.assertIn(token, driver["detail"])

        # A prefixed native block keeps the native entry and drops the suffix.
        write_config(self.fx.home, PREFIXED_CONFIG)
        driver = self._by_name(self._doctor())["driver"]
        self.assertTrue(driver["ok"], driver)
        self.assertEqual(driver["detail"], self._native_detail())
        self.assertNotIn("no declared drivers", driver["detail"])

    def test_ut_drv_05_03_incompatible_declared_driver_fails_and_blocks_config(self) -> None:
        """UT-DRV-05.03: an incompatible declared driver ⇒ ok=false with reason/hint; config not evaluated."""
        registry = self._registry(
            FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_class(plugin_api=2))
        )
        write_config(self.fx.home, f'[scope."{PLUGIN_DRIVER}:work"]\n')
        payload = self._doctor(registry)
        checks = self._by_name(payload)
        driver = checks["driver"]
        self.assertFalse(driver["ok"])
        self.assertIn("E_PLUGIN_INCOMPATIBLE", driver["detail"])
        self.assertIn("expected 1, found 2", driver["detail"])
        self.assertIn("(hint: ", driver["detail"])
        self.assertFalse(checks["config"]["ok"])
        self.assertEqual(checks["config"]["detail"], "not evaluated: driver failed")

    def test_ut_drv_05_04_invalid_config_validates_only_the_native_driver(self) -> None:
        """UT-DRV-05.04: invalid config.toml ⇒ native only plus `declared drivers: unknown (config failed)`."""
        write_config(self.fx.home, "unknown_key = 1\n")
        payload = self._doctor()
        checks = self._by_name(payload)
        self.assertTrue(checks["driver"]["ok"], checks["driver"])
        self.assertEqual(
            checks["driver"]["detail"],
            self._native_detail() + "; declared drivers: unknown (config failed)",
        )
        self.assertFalse(checks["config"]["ok"])
        self.assertIn("E_CONFIG_INVALID", checks["config"]["detail"])

    def test_ut_drv_05_05_no_config_or_no_blocks_lists_no_declared_drivers(self) -> None:
        """UT-DRV-05.05: no config.toml or no blocks ⇒ native + `no declared drivers`."""
        expected = self._native_detail() + "; no declared drivers"
        self.assertEqual(self._by_name(self._doctor())["driver"]["detail"], expected)
        write_config(self.fx.home, "# template only\n")
        self.assertEqual(self._by_name(self._doctor())["driver"]["detail"], expected)

    def test_ut_drv_05_06_several_drivers_are_all_listed(self) -> None:
        """UT-DRV-05.06: native + plugin are listed; a failing one fails the check."""
        write_config(
            self.fx.home,
            f'[scope."{PLUGIN_DRIVER}:work"]\n\n[scope."{ICLOUD_LABEL}"]\n',
        )
        registry = self._registry(FakeEntryPoint(PLUGIN_DRIVER, plugin=FakePluginBackend()))
        checks = self._by_name(self._doctor(registry))
        self.assertTrue(checks["driver"]["ok"], checks["driver"])
        self.assertEqual(
            checks["driver"]["detail"],
            self._native_detail()
            + f"; {PLUGIN_DRIVER} (api=1; pkg {PLUGIN_VERSION}; network=true; "
            "readonly=promise; body_local=false; attachments=remote; native_order=text)",
        )
        self.assertTrue(checks["config"]["ok"], checks["config"])

        broken = self._registry(
            FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_class(plugin_api=2))
        )
        checks = self._by_name(self._doctor(broken))
        self.assertFalse(checks["driver"]["ok"])
        self.assertIn("apple_mail (api=1;", checks["driver"]["detail"])
        self.assertIn("E_PLUGIN_INCOMPATIBLE", checks["driver"]["detail"])
        self.assertEqual(checks["config"]["detail"], "not evaluated: driver failed")

    def test_ut_drv_05_07_driver_failure_wins_over_the_backend_dependency(self) -> None:
        """UT-DRV-05.07: driver and schema fail together ⇒ config reports `not evaluated: driver failed`."""
        write_config(self.fx.home, f'[scope."{PLUGIN_DRIVER}:work"]\n')
        registry = self._registry(
            FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_class(plugin_api=2))
        )
        with mock.patch.object(apple_mail_mod, "open_store", side_effect=RuntimeError("kaboom")):
            payload = self._doctor(registry)
        checks = self._by_name(payload)
        self.assertFalse(checks["driver"]["ok"])
        self.assertFalse(checks["schema"]["ok"])
        self.assertFalse(checks["config"]["ok"])
        self.assertEqual(checks["config"]["detail"], "not evaluated: driver failed")

    def test_ut_drv_05_08_driver_is_third_in_both_platform_orders(self) -> None:
        """UT-DRV-05.08: `driver` is exactly at position 3 on macOS and on Windows."""
        payload = self._doctor()
        names = [check["name"] for check in payload["checks"]]
        self.assertEqual(names.index("driver"), 2)
        self.assertEqual(MACOS_DRIVER_ORDER.index("driver"), 2)
        self.assertEqual(WINDOWS_DRIVER_ORDER.index("driver"), 2)
        self.assertEqual(self._windows_ordered().index("driver"), 2)


# --------------------------------------------------------------------------- #
# End-to-end contract against the synthetic fixture store
# --------------------------------------------------------------------------- #


class EndToEndContractTests(_CliTestCase):
    """Runs the real command functions against the synthetic fixture store."""

    def _require_store(self) -> None:
        from mailquery.store import open_store

        store = open_store(self.fx.mail_root, tmp_root=self.fx.root / "tmp")
        try:
            store.close()
        except Exception:  # noqa: BLE001 - best effort cleanup
            pass

    def _require_time_parser(self) -> None:
        from mailquery.search import parse_relative_time

        parse_relative_time("7d")

    def test_no_declared_accounts_returns_warning_and_zero(self) -> None:
        self._require_store()
        exit_code, stdout, stderr = self.run_cli(["search", "--since", "1y"])
        self.assertEqual(exit_code, 0)
        payload = self.json_object(stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["messages"], [])
        self.assertTrue(
            any(warning.startswith("W_NO_ACCOUNTS") for warning in payload["warnings"]),
            payload["warnings"],
        )
        self.assertEqual(stderr, "")

        exit_code, stdout, _ = self.run_cli(["mailboxes"])
        self.assertEqual(exit_code, 0)
        payload = self.json_object(stdout)
        self.assertTrue(
            any(warning.startswith("W_NO_ACCOUNTS") for warning in payload["warnings"]),
            payload["warnings"],
        )

    def test_text_scan_over_max_scan_exits_4(self) -> None:
        self._require_store()
        self._insert_candidate_rows(130)
        write_config(
            self.fx.home,
            f'[commands.search]\nmax_scan = 100\n\n[scope."{ICLOUD_LABEL}"]\n',
        )
        payload = self.assert_error(
            4,
            self.run_cli(["search", "--since", "1y", "--text", "invoice"]),
            "E_SCAN_TOO_LARGE",
            "search",
        )
        self.assertIn("--since", payload["error"]["hint"])

    def _insert_candidate_rows(self, count: int) -> None:
        """Add ``count`` recent INBOX rows to the fixture (enough to exceed max_scan)."""
        import sqlite3

        from tests.fixtures.make_fixtures import MAILBOX_ICLOUD_INBOX

        connection = sqlite3.connect(self.fx.envelope_index)
        try:
            subject_id = connection.execute(
                "INSERT INTO subjects (subject) VALUES ('Bulk candidate')"
            ).lastrowid
            sender_id = connection.execute(
                "INSERT INTO addresses (address, comment) VALUES "
                "('bulk@fixture.example', 'Bulk')"
            ).lastrowid
            base = int(self.fx.now.timestamp())
            for index in range(count):
                uid = 90_000 + index
                global_id = 50_000 + index
                message_id = 300_000 + index
                received = base - index
                connection.execute(
                    "INSERT INTO message_global_data (ROWID, message_id, "
                    "message_id_header) VALUES (?, ?, NULL)",
                    (global_id, message_id),
                )
                connection.execute(
                    "INSERT INTO messages (ROWID, message_id, global_message_id, "
                    "sender, subject, date_sent, date_received, mailbox, flags, "
                    "read, flagged, deleted, size) VALUES (?, ?, ?, ?, ?, ?, ?, ?, "
                    "0, 0, 0, 0, 512)",
                    (
                        uid,
                        message_id,
                        global_id,
                        sender_id,
                        subject_id,
                        received - 30,
                        received,
                        MAILBOX_ICLOUD_INBOX,
                    ),
                )
            connection.commit()
        finally:
            connection.close()

    def test_text_scan_bounded_by_configured_folder_succeeds(self) -> None:
        self._require_store()
        write_config(self.fx.home, DEFAULT_CONFIG)
        exit_code, stdout, _ = self.run_cli(["search", "--since", "1y", "--text", "invoice"])
        self.assertEqual(exit_code, 0)
        payload = self.json_object(stdout)
        self.assertTrue(payload["ok"])
        self.assertGreaterEqual(payload["count"], 1)
        self.assertIn(
            prefixed_uid(2714), [message["uid"] for message in payload["messages"]]
        )

    def test_invalid_since_is_a_bad_time_error(self) -> None:
        self._require_time_parser()
        payload = self.assert_error(
            2,
            self.run_cli(["search", "--since", "nonsense"]),
            "E_BAD_TIME",
            "search",
        )
        self.assertIn("ISO 8601", payload["error"]["hint"])

    def test_show_returns_the_message_payload(self) -> None:
        self._require_store()
        write_config(self.fx.home, DEFAULT_CONFIG)
        exit_code, stdout, stderr = self.run_cli(["show", "83143", "--fields", "all"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        payload = self.json_object(stdout)
        self.assertTrue(payload["ok"])
        message = shown_message(payload)
        self.assertEqual(message["uid"], prefixed_uid(83143))
        self.assertIn("headers", message)
        self.assertIn("source", message)
        self.assertIn("emlx_path", message["source"])

    def test_unknown_uid_show_is_a_usage_error(self) -> None:
        self._require_store()
        write_config(self.fx.home, DEFAULT_CONFIG)
        self.assert_error(2, self.run_cli(["show", "123"]), "E_USAGE", "show")


if __name__ == "__main__":
    unittest.main()


# --------------------------------------------------------------------------- #
# UTF-8 and LF on stdout/stderr (RF-30, PRD 20), through a real pipe
# --------------------------------------------------------------------------- #

_REPO_ROOT = Path(__file__).resolve().parent.parent

# Runs ``cli.main`` inside the subprocess pointed at the synthetic store; the
# modes that need non-ASCII output replace ``_execute`` (the store is ASCII-only).
_LAUNCHER = r"""
import sys
from pathlib import Path
from unittest import mock
from mailquery import cli
from mailquery.errors import MailqueryError

mode, root = sys.argv[1], Path(sys.argv[2])
kwargs = dict(home=root / "home", mail_root=root / "Mail",
              accounts_db=root / "Library" / "Accounts" / "Accounts4.sqlite")
argv = sys.argv[3:]
if mode == "ok":
    payload = {"messages": [{"subject": "Año á \U0001f600"}], "warnings": []}
    with mock.patch.object(cli, "_execute", return_value=payload):
        code = cli.main(argv, **kwargs)
elif mode == "error":
    error = MailqueryError("E_USAGE", "carpeta ñandú \U0001f600", "pista á")
    with mock.patch.object(cli, "_execute", side_effect=error):
        code = cli.main(argv, **kwargs)
else:
    code = cli.main(argv, **kwargs)
sys.exit(code)
"""

_SUBJECT = "Año á \U0001f600"
_ERROR_MESSAGE = "carpeta ñandú \U0001f600"


class PipeEncodingTests(unittest.TestCase):
    """Subprocess with pipes, cp1252 and ``PYTHONUTF8=0`` (isolated home)."""

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)

    def run_launcher(self, mode: str, *argv: str) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env["HOME"] = env["USERPROFILE"] = str(self.fx.home)
        env["PYTHONPATH"] = os.pathsep.join([str(_REPO_ROOT / "src"), str(_REPO_ROOT)])
        env["PYTHONUTF8"] = "0"
        env["PYTHONIOENCODING"] = "cp1252"
        return subprocess.run(
            [sys.executable, "-B", "-c", _LAUNCHER, mode, str(self.fx.root), *argv],
            capture_output=True,
            env=env,
            cwd=str(_REPO_ROOT),
            timeout=120,
        )

    def test_ut_cli_08_01_non_ascii_json_is_utf8_bytes_on_stdout(self) -> None:
        """UT-CLI-08.01: JSON with non-ASCII text is written as UTF-8 bytes."""
        result = self.run_launcher("ok", "search", "--since", "1y")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(_SUBJECT.encode("utf-8"), result.stdout)
        payload = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(payload["messages"][0]["subject"], _SUBJECT)

    def test_ut_cli_08_02_error_json_and_stderr_summary_are_utf8(self) -> None:
        """UT-CLI-08.02: error JSON on stdout and the stderr summary are UTF-8."""
        result = self.run_launcher("error", "search", "--since", "1y")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(_ERROR_MESSAGE.encode("utf-8"), result.stdout)
        self.assertIn(
            f"mailquery: E_USAGE: {_ERROR_MESSAGE}\n".encode("utf-8"), result.stderr
        )
        self.assertIn("mailquery: hint: pista á\n".encode("utf-8"), result.stderr)

    def test_ut_cli_08_03_no_crlf_in_stdout_or_stderr(self) -> None:
        """UT-CLI-08.03: no CR LF in stdout or stderr (data, errors, help, doctor)."""
        runs = (
            ("ok", "search", "--since", "1y"),
            ("error", "search", "--since", "1y"),
            ("plain", "--help"),
            ("plain", "search", "--help"),
            ("plain", "doctor"),
            ("plain", "doctor", "--json"),
            ("plain", "--version"),
            ("plain", "-v"),
        )
        for run in runs:
            with self.subTest(run=run):
                result = self.run_launcher(*run)
                self.assertTrue(result.stdout, result.stderr)
                self.assertNotIn(b"\r", result.stdout)
                self.assertNotIn(b"\r", result.stderr)


# --------------------------------------------------------------------------- #
# UT-CLI-15 — run lock retry in the commands (RF-89, AC-79, AC-80)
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

_LOCK_HELP_TEXT = (
    "Lock: a busy run lock is retried 5 times, pausing 150 ms and doubling each "
    "time ([runtime.lock] in config.toml)"
)
_LOCKED_MESSAGE = "another mailquery run is already in progress"
_NO_RETRY_HINT = (
    "wait for the running invocation to finish and retry "
    "(the harness should only retry exit code 5)"
)
_DATA_COMMANDS = (
    ("search", "--since", "1y",),
    ("new",),
    ("show", "83143"),
    ("attachment", "83143", "--all"),
    ("mailboxes",),
)


def _subprocess_env(home: Path) -> dict:
    """Environment of a child process that imports this checkout, with an isolated HOME."""
    env = dict(os.environ)
    env["HOME"] = env["USERPROFILE"] = str(home)
    env["PYTHONPATH"] = os.pathsep.join([str(_REPO_ROOT / "src"), str(_REPO_ROOT)])
    env.pop("PYTHONWARNINGS", None)
    return env


def _normalized(payload: dict) -> dict:
    """``payload`` without the fields that change between two runs."""
    payload = dict(payload)
    payload.pop("generated_at", None)
    if isinstance(payload.get("scan"), dict):
        payload["scan"] = {
            key: value for key, value in payload["scan"].items() if key != "duration_ms"
        }
    return payload


class LockRetryCommandTests(_CliTestCase):
    """UT-CLI-15 — the data commands retry a busy run lock; ``doctor`` does not."""

    def lock_path(self) -> Path:
        return self.fx.home / "locks" / "mailquery.lock"

    def hold_lock(self, seconds: float) -> float:
        """Hold the run lock from another process; return the ``perf_counter`` time it confirmed."""
        proc = subprocess.Popen(
            [sys.executable, "-B", "-c", _LOCK_HOLDER, str(self.fx.home), str(seconds)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=_subprocess_env(self.fx.home),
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
    def _stop_holder(proc: subprocess.Popen) -> None:
        if proc.poll() is None:
            proc.kill()
        proc.communicate(timeout=60)

    def launch(self, *argv: str) -> subprocess.CompletedProcess:
        """Run ``cli.main`` in a child process over the fixture store."""
        return subprocess.run(
            [sys.executable, "-B", "-c", _LAUNCHER, "plain", str(self.fx.root), *argv],
            capture_output=True,
            env=_subprocess_env(self.fx.home),
            cwd=str(_REPO_ROOT),
            timeout=120,
        )

    def recording_lock(self):
        """A real ``RunLock`` factory that records each ``retry`` and every pause."""
        from mailquery.state import RunLock as RealRunLock

        record: dict[str, list] = {"retries": [], "sleeps": []}

        def sleep(seconds: float) -> None:
            record["sleeps"].append(seconds)
            time.sleep(seconds)

        def factory(home, retry=None, **_kwargs):
            record["retries"].append(retry)
            return RealRunLock(home, retry, sleep=sleep)

        return factory, record

    def test_ut_cli_15_01_search_waits_for_a_lock_held_two_seconds(self) -> None:
        """UT-CLI-15.01: lock held 2 s, no [runtime.lock]: search exits 0 with the unwaited output."""
        write_config(self.fx.home, DEFAULT_CONFIG)
        baseline = self.launch("search", "--since", "1y")
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        expected = json.loads(baseline.stdout.decode("utf-8"))
        self.assertGreater(expected["count"], 0)

        confirmed = self.hold_lock(2)
        result = self.launch("search", "--since", "1y")
        elapsed = time.perf_counter() - confirmed

        self.assertEqual(result.returncode, 0, result.stderr)
        observed = json.loads(result.stdout.decode("utf-8"))
        self.assertIn("generated_at", observed)
        self.assertEqual(_normalized(observed), _normalized(expected))
        self.assertGreaterEqual(elapsed, 1.5, "search finished before the lock was released")
        self.assertLess(elapsed, 2 + 4.65 + 20, f"search took {elapsed:.3f} s")

    def test_ut_cli_15_02_exhausted_retries_give_e_locked(self) -> None:
        """UT-CLI-15.02: retries=2, 100 ms, lock held: E_LOCKED after 100 and 200 ms, with the hint."""
        write_config(self.fx.home, "[runtime.lock]\nretries = 2\ninitial_delay_ms = 100\n")
        self.hold_lock(60)
        factory, record = self.recording_lock()
        started = time.perf_counter()
        with mock.patch.object(cli_mod, "RunLock", factory):
            result = self.run_cli(["search", "--since", "1y"])
        elapsed = time.perf_counter() - started

        payload = self.assert_error(5, result, "E_LOCKED", "search")
        self.assertEqual(payload["error"]["message"], _LOCKED_MESSAGE)
        self.assertEqual(
            payload["error"]["hint"],
            f"still held after 2 retries: {self.lock_path()}; retry later "
            "([runtime.lock] in ~/.mailquery/config.toml sets the retries)",
        )
        self.assertEqual(record["sleeps"], [0.1, 0.2])
        self.assertLess(elapsed, 10.0, f"E_LOCKED after {elapsed:.3f} s")

    def test_ut_cli_15_03_zero_retries_fail_at_once(self) -> None:
        """UT-CLI-15.03: retries=0 and the lock held: E_LOCKED without pausing, no-retry hint."""
        write_config(self.fx.home, "[runtime.lock]\nretries = 0\n")
        self.hold_lock(60)
        factory, record = self.recording_lock()
        started = time.perf_counter()
        with mock.patch.object(cli_mod, "RunLock", factory):
            result = self.run_cli(["search", "--since", "1y"])
        elapsed = time.perf_counter() - started

        payload = self.assert_error(5, result, "E_LOCKED", "search")
        self.assertEqual(payload["error"]["message"], _LOCKED_MESSAGE)
        self.assertEqual(payload["error"]["hint"], _NO_RETRY_HINT)
        self.assertEqual(record["sleeps"], [])
        self.assertLess(elapsed, 5.0, f"E_LOCKED after {elapsed:.3f} s")

    def test_ut_cli_15_04_data_commands_build_the_lock_with_config_lock(self) -> None:
        """UT-CLI-15.04: search, new, show, attachment and mailboxes pass config.lock."""
        from mailquery.config import LockConfig

        write_config(
            self.fx.home,
            DEFAULT_CONFIG
            + "\n[runtime.lock]\nretries = 3\ninitial_delay_ms = 20\nbackoff_factor = 1.5\n",
        )
        expected = LockConfig(retries=3, initial_delay_ms=20, backoff_factor=1.5)
        for argv in _DATA_COMMANDS:
            with self.subTest(command=argv[0]):
                built: list[_FakeLock] = []

                class _RecordingBusyLock(_BusyLock):
                    def __init__(self, *args, **kwargs) -> None:
                        super().__init__(*args, **kwargs)
                        built.append(self)

                with mock.patch.object(cli_mod, "RunLock", _RecordingBusyLock):
                    result = self.run_cli(list(argv))
                self.assert_error(5, result, "E_LOCKED", argv[0])
                self.assertEqual(len(built), 1)
                self.assertEqual(built[0].home, self.fx.home)
                self.assertEqual(built[0].retry, expected)

    def test_ut_cli_15_05_invalid_lock_config_fails_before_the_lock(self) -> None:
        """UT-CLI-15.05: retries=11 gives E_CONFIG_INVALID with the range, lock untouched."""
        write_config(self.fx.home, DEFAULT_CONFIG + "\n[runtime.lock]\nretries = 11\n")
        for argv in _DATA_COMMANDS:
            with self.subTest(command=argv[0]):
                lock_mock = mock.MagicMock()
                with mock.patch.object(cli_mod, "RunLock", lock_mock):
                    result = self.run_cli(list(argv))
                payload = self.assert_error(2, result, "E_CONFIG_INVALID", argv[0])
                self.assertIn("0..10", payload["error"]["hint"])
                lock_mock.assert_not_called()

    def test_ut_cli_15_06_doctor_lock_check_never_pauses(self) -> None:
        """UT-CLI-15.06: doctor reports the held lock at once with any [runtime.lock], even invalid."""
        self.hold_lock(120)
        configs = (
            ("no [runtime.lock]", None),
            ("maximum pauses", "[runtime.lock]\nretries = 10\ninitial_delay_ms = 5000\nbackoff_factor = 10\n"),
            ("retries = 11", "[runtime.lock]\nretries = 11\n"),
        )
        for label, text in configs:
            with self.subTest(config=label):
                if text is None:
                    (self.fx.home / "config.toml").unlink(missing_ok=True)
                else:
                    write_config(self.fx.home, text)
                factory, record = self.recording_lock()
                started = time.perf_counter()
                with mock.patch.object(cli_mod, "RunLock", factory):
                    exit_code, stdout, stderr = self.run_cli(["doctor", "--json"])
                elapsed = time.perf_counter() - started
                self.assertEqual((exit_code, stderr), (0, ""))
                checks = {check["name"]: check for check in self.json_object(stdout)["checks"]}
                self.assertFalse(checks["lock"]["ok"])
                self.assertEqual(
                    checks["lock"]["detail"],
                    f"held by another mailquery process: {self.lock_path()}",
                )
                self.assertEqual(record["retries"], [None])
                self.assertEqual(record["sleeps"], [])
                self.assertLess(elapsed, 10.0, f"doctor took {elapsed:.3f} s")
                if label == "retries = 11":
                    self.assertFalse(checks["config"]["ok"])
                    self.assertIn("E_CONFIG_INVALID", checks["config"]["detail"])
                    self.assertIn("[runtime.lock].retries", checks["config"]["detail"])

    def test_ut_cli_15_07_root_help_has_the_lock_line(self) -> None:
        """UT-CLI-15.07: the root help shows the Lock: line right after Configuration:."""
        code, stdout, stderr = self.run_cli(["--help"])
        self.assertEqual((code, stderr), (0, ""))
        lines = stdout.splitlines()
        starts = [i for i, line in enumerate(lines) if line.startswith("Configuration:")]
        self.assertEqual(len(starts), 1, stdout)
        block = [lines[starts[0] + 1]]
        self.assertTrue(block[0].startswith("Lock: "), stdout)
        for line in lines[starts[0] + 2 :]:
            if not line.startswith(" "):
                break
            block.append(line)
        self.assertEqual(" ".join(" ".join(block).split()), _LOCK_HELP_TEXT)
        for line in block:
            self.assertLessEqual(len(line), HelpContractTests.HELP_MAX_WIDTH, line)

    def test_ut_cli_15_08_two_concurrent_new_runs_split_the_messages(self) -> None:
        """UT-CLI-15.08: two new runs at once both exit 0; each new message appears once."""
        write_config(self.fx.home, DEFAULT_CONFIG)
        code, stdout, _ = self.run_cli(["new", "--peek"])
        _close_log_handlers()
        self.assertEqual(code, 0)
        expected = [message["uid"] for message in json.loads(stdout)["messages"]]
        self.assertTrue(expected, "the fixture must have new messages")

        results: list = [None, None]
        durations = [0.0, 0.0]

        def run(index: int) -> None:
            started = time.perf_counter()
            results[index] = self.launch("new")
            durations[index] = time.perf_counter() - started

        threads = [threading.Thread(target=run, args=(index,)) for index in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=180)

        emitted: list[list[str]] = []
        for result in results:
            self.assertIsNotNone(result)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout.decode("utf-8"))
            emitted.append([message["uid"] for message in payload["messages"]])
        self.assertEqual(sorted(emitted[0] + emitted[1]), sorted(expected))
        self.assertFalse(set(emitted[0]) & set(emitted[1]), emitted)
        for duration in durations:
            self.assertLess(duration, 2 + 4.65 + 20, f"new took {duration:.3f} s")

    def test_ut_cli_15_09_unopenable_lock_file_is_e_permission_at_once(self) -> None:
        """UT-CLI-15.09: a lock file that cannot be opened gives E_PERMISSION without pausing."""
        self.lock_path().mkdir(parents=True)
        factory, record = self.recording_lock()
        started = time.perf_counter()
        with mock.patch.object(cli_mod, "RunLock", factory):
            result = self.run_cli(["search", "--since", "1y"])
        elapsed = time.perf_counter() - started
        self.assert_error(3, result, "E_PERMISSION", "search")
        self.assertEqual(record["sleeps"], [])
        self.assertLess(elapsed, 5.0, f"E_PERMISSION after {elapsed:.3f} s")


# --------------------------------------------------------------------------- #
# ``attachment`` command and ``show.attachments`` (UT-ATC-01..10)
# --------------------------------------------------------------------------- #

from mailquery import search as search_module  # noqa: E402

_ATTACHMENT_PLUGIN_LABEL = "Fake attachments"
_ATTACHMENT_CAPABILITIES: dict = {
    "network": True,
    "readonly": "promise",
    "body_local": False,
    "attachments": "local",
    "native_order": "text",
}
_ATTACHMENT_PLUGIN_UID = "abc123"


def _attachment_scope(
    *,
    driver: str = "apple_mail",
    account: str = ATTACHMENT_LABEL,
    extra: str = "",
) -> str:
    """A config with the ``[scope]`` block the attachment double resolves against."""
    return f"{extra}[scope.\"{driver}:{account}\"]\n"


_ATTACHMENT_CONFIG = _attachment_scope()
_DISABLED_CONFIG = _attachment_scope(extra="[commands.attachments]\nenabled = false\n")


class AttachmentTestBase(_CliTestCase):
    """Shared helpers for the attachment command and ``show.attachments`` cases."""

    def setUp(self) -> None:
        super().setUp()
        self.addCleanup(cli_mod._close_logging_handlers)

    def attachment_backend(self, **kwargs):
        return FakeAttachmentBackend(**kwargs)

    def run_attachment(self, argv, backend=None, *, config=_ATTACHMENT_CONFIG):
        if config is not None:
            write_config(self.fx.home, config)
        backend = backend if backend is not None else self.attachment_backend()
        return self.run_cli(argv, backend=backend)

    def show_payload(self, backend=None, *, config_text=None, native_uid=None):
        write_config(self.fx.home, config_text or _ATTACHMENT_CONFIG)
        config = cli_mod.load_config(self.fx.home, registry=BackendRegistry())
        backend = backend if backend is not None else self.attachment_backend()
        uid = backend.native_uid if native_uid is None else native_uid
        result = search_module.run_show(backend, config, uid, driver=backend.driver)
        return {
            "messages": [result["message"]],
            "failed": [],
            "not_delivered": [],
            "warnings": result["warnings"],
        }

    def cache_file(self, name, index, *, uid=None):
        uid = uid or f"apple_mail:{ATTACHMENT_NATIVE_UID}"
        path = attachment_path(self.fx.home, uid, sanitize_name(name, index))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"cached bytes")
        return path

    def plugin_backend(self, **kwargs):
        kwargs.setdefault("driver", ATTACHMENT_PLUGIN_DRIVER)
        kwargs.setdefault("native_uid", _ATTACHMENT_PLUGIN_UID)
        kwargs.setdefault("account_label", _ATTACHMENT_PLUGIN_LABEL)
        kwargs.setdefault("capabilities", _ATTACHMENT_CAPABILITIES)
        return FakeAttachmentBackend(**kwargs)

    def plugin_registry(self, backend):
        entry = FakeEntryPoint(ATTACHMENT_PLUGIN_DRIVER, plugin=backend)
        registry = BackendRegistry(
            platform=sys.platform,
            entry_points=[*internal_entry_points(), entry],
        )
        return entry, registry

    def run_plugin(self, argv, backend, *, config=None):
        entry, registry = self.plugin_registry(backend)
        if config is not None:
            write_config(self.fx.home, config)
        with mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry):
            result = self.run_cli(argv)
        return entry, result

    def log_text(self) -> str:
        return (self.fx.home / "logs" / "mailquery.log").read_text(encoding="utf-8")


class AttachmentShowTests(AttachmentTestBase):
    """UT-ATC-01 — ``show.attachments`` (AC-07)."""

    SHOW_UID = "apple_mail:83143"

    def test_ut_atc_01_01_three_attachments_have_stable_indexes(self) -> None:
        """UT-ATC-01.01: three attachments ⇒ index 1..N and original names, cached_path null."""
        backend = self.attachment_backend()
        result = self.show_payload(backend)
        self.assertEqual(
            shown_message(result)["attachments"],
            [
                {"index": 1, "name": "factura.pdf", "cached_path": None},
                {"index": 2, "name": "Factura Octubre 2026.pdf", "cached_path": None},
                {"index": 3, "name": "recibo.pdf", "cached_path": None},
            ],
        )

    def test_ut_atc_01_02_cached_path_of_a_regular_cached_file(self) -> None:
        """UT-ATC-01.02: an existing regular cache file ⇒ absolute cached_path; otherwise null."""
        backend = self.attachment_backend()
        cached = self.cache_file("Factura Octubre 2026.pdf", 2)
        attachments = shown_message(self.show_payload(backend))["attachments"]
        self.assertEqual(attachments[1]["cached_path"], str(cached))
        self.assertTrue(os.path.isabs(attachments[1]["cached_path"]))
        self.assertIsNone(attachments[0]["cached_path"])
        self.assertIsNone(attachments[2]["cached_path"])

    def test_ut_atc_01_03_unsafe_name_never_exposes_cached_path(self) -> None:
        """UT-ATC-01.03: a blocked (unsafe) name ⇒ cached_path null even if a file exists."""
        backend = self.attachment_backend(
            attachments=[
                {
                    "index": 1,
                    "name": "../invoice.pdf",
                    "size_bytes": 4,
                    "native_order_key": "1",
                    "unavailable_reason": None,
                }
            ]
        )
        # A file exists at the deterministic cache path of the unsafe name.
        path = self.cache_file("../invoice.pdf", 1)
        self.assertTrue(path.is_file())
        attachments = shown_message(self.show_payload(backend))["attachments"]
        self.assertEqual(
            attachments,
            [{"index": 1, "name": "../invoice.pdf", "cached_path": None}],
        )

    def test_ut_atc_01_04_show_never_writes(self) -> None:
        """UT-ATC-01.04: show creates no cache, staging or state.json (2.0.1 side effects only)."""
        before = set(self.fx.home.rglob("*")) if self.fx.home.exists() else set()
        self.show_payload(self.attachment_backend())
        after = set(self.fx.home.rglob("*")) if self.fx.home.exists() else set()
        created = {path.relative_to(self.fx.home).as_posix() for path in after - before}
        for relative in created:
            self.assertTrue(
                relative == "config.toml"
                or relative.startswith("logs/")
                or relative.startswith("locks/"),
                f"show wrote an unexpected path: {relative}",
            )
        self.assertFalse((self.fx.home / "attachments").exists())
        self.assertFalse((self.fx.home / "state.json").exists())
        self.assertFalse((self.fx.home / "tmp").exists())

    def test_ut_atc_01_05_driver_with_attachments_none_returns_empty(self) -> None:
        """UT-ATC-01.05: a driver with ``attachments: "none"`` ⇒ ``[]``."""
        capabilities = {"network": False, "readonly": "structural", "body_local": True,
                        "attachments": "none", "native_order": "numeric"}
        backend = self.attachment_backend(capabilities=capabilities)
        self.assertEqual(shown_message(self.show_payload(backend))["attachments"], [])

    def test_ut_atc_01_06_smime_returns_empty_and_keeps_the_body_warning(self) -> None:
        """UT-ATC-01.06: S/MIME ⇒ [] without W_ATTACHMENTS_UNAVAILABLE, keeping W_BODY_*."""
        backend = self.attachment_backend(
            attachments_error=MailqueryError(
                "E_ATTACHMENT_UNREADABLE",
                "attachments of message apple_mail:83143 are S/MIME protected",
            ),
            body_readable=False,
            body_warnings=[
                "W_BODY_UNREADABLE: S/MIME encrypted content is not supported"
            ],
        )
        result = self.show_payload(backend)
        self.assertEqual(shown_message(result)["attachments"], [])
        self.assertEqual(
            result["warnings"],
            [
                "W_BODY_UNREADABLE: S/MIME encrypted content is not supported"
                " in apple_mail:83143"
            ],
        )

    def test_ut_atc_01_07_show_and_attachment_share_indexes(self) -> None:
        """UT-ATC-01.07: the ``index`` of show matches attachment for the same message."""
        backend = self.attachment_backend()
        shown = shown_message(self.show_payload(backend))["attachments"]
        code, stdout, _ = self.run_attachment(
            ["attachment", self.SHOW_UID, "--all"], backend
        )
        self.assertEqual(code, 0)
        saved = self.json_object(stdout)["attachments"]
        self.assertEqual(
            [entry["index"] for entry in shown],
            [entry["index"] for entry in saved],
        )
        self.assertEqual(
            [entry["name"] for entry in shown],
            [entry["original_name"] for entry in saved],
        )

    def test_ut_atc_01_08_attachments_enabled_false_does_not_affect_show(self) -> None:
        """UT-ATC-01.08: ``[commands.attachments].enabled = false`` does not affect show."""
        backend = self.attachment_backend()
        result = self.show_payload(backend, config_text=_DISABLED_CONFIG)
        self.assertEqual(len(shown_message(result)["attachments"]), 3)

    def test_ut_atc_01_09_non_regular_cache_files_are_not_cache(self) -> None:
        """UT-ATC-01.09: symlink/directory in the cache ⇒ cached_path null (regular files only)."""
        backend = self.attachment_backend()
        directory = attachment_path(
            self.fx.home,
            self.SHOW_UID,
            sanitize_name("factura.pdf", 1),
        )
        directory.mkdir(parents=True, exist_ok=True)
        attachments = shown_message(self.show_payload(backend))["attachments"]
        self.assertIsNone(attachments[0]["cached_path"])
        if os.name != "nt":
            target = self.cache_file("cache-target.bin", 9)
            symlink = attachment_path(
                self.fx.home,
                self.SHOW_UID,
                sanitize_name("Factura Octubre 2026.pdf", 2),
            )
            symlink.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(target, symlink)
            attachments = shown_message(self.show_payload(backend))["attachments"]
            self.assertIsNone(attachments[1]["cached_path"])

    def test_ut_atc_01_10_show_does_not_inspect_content(self) -> None:
        """UT-ATC-01.10: an MZ attachment with a regular cache file still exposes cached_path."""
        backend = self.attachment_backend(
            attachments=[
                {
                    "index": 1,
                    "name": "presupuesto.pdf",
                    "size_bytes": 2,
                    "native_order_key": "1",
                    "unavailable_reason": None,
                }
            ]
        )
        path = attachment_path(
            self.fx.home, self.SHOW_UID, sanitize_name("presupuesto.pdf", 1)
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"MZ")
        attachments = shown_message(self.show_payload(backend))["attachments"]
        self.assertEqual(attachments[0]["cached_path"], str(path))


class AttachmentArgumentTests(AttachmentTestBase):
    """UT-ATC-02 — arguments, uid and early precedence (AC-08)."""

    UID = "apple_mail:83143"

    def test_ut_atc_02_01_exactly_one_mode_is_required(self) -> None:
        """UT-ATC-02.01: no mode or both ⇒ E_USAGE with the PRD §12.11 literal text."""
        for argv in (
            ["attachment", self.UID],
            ["attachment", self.UID, "--index", "1", "--all"],
        ):
            with self.subTest(argv=argv):
                payload = self.assert_error(
                    2, self.run_attachment(argv), "E_USAGE", "attachment"
                )
                self.assertEqual(
                    payload["error"]["message"],
                    "attachment requires exactly one of --index or --all",
                )

    def test_ut_atc_02_02_invalid_index_values(self) -> None:
        """UT-ATC-02.02: ``--index`` 0/-1/abc/1.5 ⇒ the PRD §12.11 literal error."""
        for value in ("0", "-1", "abc", "1.5"):
            with self.subTest(value=value):
                payload = self.assert_error(
                    2,
                    self.run_attachment(
                        ["attachment", self.UID, "--index", value]
                    ),
                    "E_USAGE",
                    "attachment",
                )
                self.assertEqual(
                    payload["error"]["message"],
                    f"invalid --index {value}: expected a positive integer (1 or greater)",
                )

    def test_ut_atc_02_03_uid_syntax_and_driver_are_validated_before_home(self) -> None:
        """UT-ATC-02.03: malformed uid/driver are rejected before the home, config or store."""
        with tempfile.TemporaryDirectory(prefix="mailquery-att-") as tmp:
            missing_home = Path(tmp) / "home"
            for argv, expected in (
                (["attachment", "abc", "--index", "1"], "E_USAGE"),
                (["attachment", "nope:x", "--index", "1"], "E_DRIVER_UNKNOWN"),
                (["show", "abc"], "E_USAGE"),
                (["show", "nope:x"], "E_DRIVER_UNKNOWN"),
            ):
                with self.subTest(argv=argv):
                    backend = self.attachment_backend()
                    payload = self.assert_error(
                        2,
                        self.run_cli(argv, home=missing_home, backend=backend),
                        expected,
                        argv[0],
                    )
                    self.assertFalse(missing_home.exists(), "the home must not be created")
                    self.assertEqual(backend.calls, [])
                    self.assertFalse((missing_home / "attachments").exists())

    def test_ut_atc_02_04_config_errors(self) -> None:
        """UT-ATC-02.04: invalid config ⇒ E_CONFIG_INVALID; unknown ``[scope]`` driver ⇒ E_DRIVER_UNKNOWN."""
        backend = self.attachment_backend()
        payload = self.assert_error(
            2,
            self.run_attachment(
                ["attachment", self.UID, "--index", "1"],
                backend,
                config="[commands.search]\nnot_a_key = 1\n",
            ),
            "E_CONFIG_INVALID",
            "attachment",
        )
        self.assertTrue(payload["error"]["hint"])
        payload = self.assert_error(
            2,
            self.run_attachment(
                ["attachment", self.UID, "--index", "1"],
                backend,
                config='[scope."nope:someone@example.com"]\n',
            ),
            "E_DRIVER_UNKNOWN",
            "attachment",
        )
        self.assertIn("nope", payload["error"]["message"])

    def test_ut_atc_02_05_enabled_false_is_rejected_before_the_store(self) -> None:
        """UT-ATC-02.05: ``enabled = false`` ⇒ E_ATTACHMENTS_DISABLED (exit 2) before the store."""
        backend = self.attachment_backend()
        payload = self.assert_error(
            2,
            self.run_attachment(
                ["attachment", self.UID, "--index", "1"], backend, config=_DISABLED_CONFIG
            ),
            "E_ATTACHMENTS_DISABLED",
            "attachment",
        )
        self.assertIn("[commands.attachments].enabled", payload["error"]["hint"])
        self.assertNotIn("find_message", backend.calls)
        # show is not affected.
        with mock.patch.object(
            cli_mod,
            "run_show",
            return_value={
                "message": {"uid": prefixed_uid(83143)},
                "warnings": [],
                "call_warnings": [],
                "message_warnings": [],
            },
        ) as show_mock:
            code, stdout, _ = self.run_attachment(
                ["show", "83143"], backend, config=_DISABLED_CONFIG
            )
        self.assertEqual(code, 0)
        self.assertTrue(self.json_object(stdout)["ok"])
        show_mock.assert_called_once()

    def test_ut_atc_02_06_installed_driver_not_declared(self) -> None:
        """UT-ATC-02.06: an installed driver not declared ⇒ E_ACCOUNT_NOT_IN_SCOPE without loading it."""
        backend = self.plugin_backend()
        entry, _registry = self.plugin_registry(backend)
        config = _ATTACHMENT_CONFIG  # declares apple_mail only; graph stays out of scope
        payload = self.assert_error(
            2,
            self.run_plugin(
                ["attachment", f"{ATTACHMENT_PLUGIN_DRIVER}:{_ATTACHMENT_PLUGIN_UID}",
                 "--index", "1"],
                backend,
                config=config,
            )[1],
            "E_ACCOUNT_NOT_IN_SCOPE",
            "attachment",
        )
        self.assertIn("config.toml", payload["error"]["hint"])
        self.assertEqual(entry.load_calls, 0, "the undeclared driver must not be loaded")
        self.assertEqual(backend.calls, [])

    def test_ut_atc_02_07_attachments_none_is_rejected_before_the_store(self) -> None:
        """UT-ATC-02.07: ``attachments: "none"`` ⇒ E_ATTACHMENT_UNAVAILABLE (unsupported) pre-store."""
        capabilities = {"network": False, "readonly": "structural", "body_local": True,
                        "attachments": "none", "native_order": "numeric"}
        backend = self.attachment_backend(capabilities=capabilities)
        payload = self.assert_error(
            3,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_ATTACHMENT_UNAVAILABLE",
            "attachment",
        )
        self.assertIn("unsupported", payload["error"]["hint"].lower() + payload["error"]["message"].lower())
        self.assertNotIn("find_message", backend.calls)
        self.assertNotIn("attachments", backend.calls)

    def test_ut_atc_02_08_legacy_unprefixed_uid_is_accepted(self) -> None:
        """UT-ATC-02.08: a legacy unprefixed uid resolves with the native driver and is emitted prefixed."""
        backend = self.attachment_backend()
        code, stdout, _ = self.run_attachment(
            ["attachment", str(ATTACHMENT_NATIVE_UID), "--index", "1"], backend
        )
        self.assertEqual(code, 0)
        payload = self.json_object(stdout)
        self.assertEqual(payload["uid"], f"apple_mail:{ATTACHMENT_NATIVE_UID}")
        # The Windows form: a short id with the outlook driver.
        outlook_caps = {"network": False, "readonly": "structural", "body_local": True,
                        "attachments": "local", "native_order": "text"}
        outlook_backend = self.attachment_backend(
            driver="outlook",
            capabilities=outlook_caps,
            native_uid="k3f9q2m7xa",
            account_label="PST (Fake)",
        )
        code, stdout, _ = self.run_attachment(
            ["attachment", "k3f9q2m7xa", "--index", "1"],
            outlook_backend,
            config=_attachment_scope(driver="outlook", account="PST (Fake)"),
        )
        self.assertEqual(code, 0)
        self.assertEqual(
            self.json_object(stdout)["uid"], "outlook:k3f9q2m7xa"
        )

    def test_ut_atc_02_09_adjacent_row_precedence(self) -> None:
        """UT-ATC-02.09: PRD §12.11 row order is respected on its adjacent-row boundaries."""
        # Row 10 (index range) before row 11 (name blocking).
        backend = self.attachment_backend(
            attachments=[
                {"index": 1, "name": "CON.fdp.exe", "size_bytes": 2,
                 "native_order_key": "1", "unavailable_reason": None},
            ]
        )
        payload = self.assert_error(
            2,
            self.run_attachment(["attachment", self.UID, "--index", "9"], backend),
            "E_USAGE",
            "attachment",
        )
        self.assertIn("out of range", payload["error"]["message"])
        # Row 4 (enabled) before row 5 (capabilities).
        capabilities = {"network": False, "readonly": "structural", "body_local": True,
                        "attachments": "none", "native_order": "numeric"}
        backend = self.attachment_backend(capabilities=capabilities)
        self.assert_error(
            2,
            self.run_attachment(
                ["attachment", self.UID, "--index", "1"], backend, config=_DISABLED_CONFIG
            ),
            "E_ATTACHMENTS_DISABLED",
            "attachment",
        )
        # Row 8 (S/MIME) before row 10 (index range).
        backend = self.attachment_backend(
            attachments_error=MailqueryError(
                "E_ATTACHMENT_UNREADABLE", "message is S/MIME protected"
            )
        )
        self.assert_error(
            3,
            self.run_attachment(["attachment", self.UID, "--index", "9"], backend),
            "E_ATTACHMENT_UNREADABLE",
            "attachment",
        )
        # Row 2 (installed driver) before row 4 (enabled).
        self.assert_error(
            2,
            self.run_attachment(
                ["attachment", "nope:x", "--index", "1"],
                self.attachment_backend(),
                config=_DISABLED_CONFIG,
            ),
            "E_DRIVER_UNKNOWN",
            "attachment",
        )


class AttachmentValidationTests(AttachmentTestBase):
    """UT-ATC-03 — validations with the store open (AC-08)."""

    UID = "apple_mail:83143"

    def test_ut_atc_03_01_missing_message_is_usage(self) -> None:
        """UT-ATC-03.01: a missing/deleted/hidden message ⇒ E_USAGE "was not found"."""
        backend = self.attachment_backend(missing=True)
        payload = self.assert_error(
            2,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_USAGE",
            "attachment",
        )
        self.assertEqual(
            payload["error"]["message"], f"message uid {self.UID} was not found"
        )
        self.assertIn("mailquery search", payload["error"]["hint"])
        self.assertIn("find_message", backend.calls)
        # show keeps its own message for the same condition.
        payload = self.assert_error(
            2,
            self.run_attachment(["show", str(ATTACHMENT_NATIVE_UID)], backend),
            "E_USAGE",
            "show",
        )
        self.assertIn("was not found", payload["error"]["message"])
        # A legacy integer uid (UT-CLI-07.03, absorbed): 0 is an integer that is
        # simply not found; it is not an invalid uid.
        payload = self.assert_error(
            2, self.run_attachment(["show", "0"], backend), "E_USAGE", "show"
        )
        self.assertIn("was not found", payload["error"]["message"])
        self.assertNotIn("invalid uid", payload["error"]["message"])

    def test_ut_atc_03_02_message_without_attachments_is_usage(self) -> None:
        """UT-ATC-03.02: no attachments (no S/MIME signal) ⇒ E_USAGE "has no attachments"."""
        backend = self.attachment_backend(attachments=[])
        payload = self.assert_error(
            2,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_USAGE",
            "attachment",
        )
        self.assertEqual(
            payload["error"]["message"], f"message {self.UID} has no attachments"
        )

    def test_ut_atc_03_03_smime_before_the_empty_list_check(self) -> None:
        """UT-ATC-03.03: an S/MIME/unreadable signal wins over "0 attachments" (exit 3)."""
        for error in (
            MailqueryError("E_ATTACHMENT_UNREADABLE", "message is S/MIME protected"),
        ):
            with self.subTest(error=error.message):
                backend = self.attachment_backend(
                    attachments=[], attachments_error=error
                )
                payload = self.assert_error(
                    3,
                    self.run_attachment(
                        ["attachment", self.UID, "--index", "1"], backend
                    ),
                    "E_ATTACHMENT_UNREADABLE",
                    "attachment",
                )
                self.assertNotIn("has no attachments", payload["error"]["message"])

    def test_ut_atc_03_04_index_out_of_range_text(self) -> None:
        """UT-ATC-03.04: ``--index N > M`` ⇒ the PRD §12.5 example G message and hint."""
        backend = self.attachment_backend()
        payload = self.assert_error(
            2,
            self.run_attachment(["attachment", self.UID, "--index", "9"], backend),
            "E_USAGE",
            "attachment",
        )
        self.assertEqual(
            payload["error"]["message"],
            f"attachment index 9 is out of range: message {self.UID} has "
            "3 attachment(s) (valid: 1..3)",
        )
        self.assertEqual(
            payload["error"]["hint"],
            f"run `mailquery show {self.UID}` to list the attachment indexes",
        )

    def test_ut_atc_03_05_valid_index_and_all_recover_the_attachments(self) -> None:
        """UT-ATC-03.05: a valid ``--index`` and ``--all`` recover the requested attachments."""
        backend = self.attachment_backend()
        code, stdout, _ = self.run_attachment(
            ["attachment", self.UID, "--index", "2"], backend
        )
        self.assertEqual(code, 0)
        payload = self.json_object(stdout)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["attachments"][0]["index"], 2)
        self.assertTrue(os.path.isfile(payload["attachments"][0]["path"]))
        code, stdout, _ = self.run_attachment(
            ["attachment", self.UID, "--all"], backend
        )
        self.assertEqual(code, 0)
        payload = self.json_object(stdout)
        self.assertEqual([entry["index"] for entry in payload["attachments"]], [1, 2, 3])
        for entry in payload["attachments"]:
            self.assertTrue(os.path.isfile(entry["path"]))

    def test_ut_atc_03_06_all_reports_the_first_failure_in_index_order(self) -> None:
        """UT-ATC-03.06: ``--all`` reports the first failure by index and returns no partials."""
        backend = self.attachment_backend(
            stream_errors={
                1: PluginError(Reason.NOT_LOCAL, "not local"),
                2: PluginError(Reason.CORRUPT, "corrupt"),
            }
        )
        payload = self.assert_error(
            3,
            self.run_attachment(["attachment", self.UID, "--all"], backend),
            "E_ATTACHMENT_UNAVAILABLE",
            "attachment",
        )
        self.assertIn("attachment 1", payload["error"]["message"])
        self.assertNotIn("attachment 2", payload["error"]["message"])
        self.assertFalse((self.fx.home / "attachments").exists())

    def test_ut_atc_03_07_unrequested_attachments_are_not_evaluated(self) -> None:
        """UT-ATC-03.07: ``--index`` does not inspect unrequested attachments."""
        backend = self.attachment_backend(
            stream_errors={1: PluginError(Reason.NOT_LOCAL, "not local")}
        )
        code, stdout, _ = self.run_attachment(
            ["attachment", self.UID, "--index", "2"], backend
        )
        self.assertEqual(code, 0)
        self.assertTrue(self.json_object(stdout)["ok"])
        self.assertEqual(set(backend.stream_calls), {2})


class _MessageNotFoundBackend(FakeAttachmentBackend):
    """Attachment double whose ``find_message`` reports a driver-known miss."""

    def __init__(self, hint: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self.hint = hint

    def find_message(self, uid):
        self.calls.append("find_message")
        raise MessageNotFound(self.hint)


class MessageNotFoundHintTests(AttachmentTestBase):
    """The not-found hint of a driver keeps the command's not-found error."""

    HINT = "run `mailquery search` again: the message may have moved"

    def test_driver_not_found_hint_reaches_show_and_attachment(self) -> None:
        write_config(self.fx.home, _ATTACHMENT_CONFIG)
        commands = (
            (["show", str(ATTACHMENT_NATIVE_UID)], "show"),
            (
                ["attachment", f"apple_mail:{ATTACHMENT_NATIVE_UID}", "--index", "1"],
                "attachment",
            ),
        )
        for argv, command in commands:
            with self.subTest(command=command):
                plain = self.assert_error(
                    2,
                    self.run_attachment(argv, FakeAttachmentBackend(missing=True)),
                    "E_USAGE",
                    command,
                )
                hinted = self.assert_error(
                    2,
                    self.run_attachment(argv, _MessageNotFoundBackend(self.HINT)),
                    "E_USAGE",
                    command,
                )
                self.assertEqual(hinted["error"]["message"], plain["error"]["message"])
                self.assertEqual(hinted["error"]["hint"], self.HINT)
                self.assertNotEqual(plain["error"]["hint"], self.HINT)


class AttachmentJsonCacheTests(AttachmentTestBase):
    """UT-ATC-04 — JSON, cache and ``--force`` through the CLI (AC-12)."""

    UID = "apple_mail:83143"

    def test_ut_atc_04_01_exact_json_contract(self) -> None:
        """UT-ATC-04.01: the PRD §12.11 JSON shape with an absolute output_dir and eight fields."""
        backend = self.attachment_backend()
        code, stdout, _ = self.run_attachment(
            ["attachment", self.UID, "--index", "2"], backend
        )
        self.assertEqual(code, 0)
        payload = self.json_object(stdout)
        self.assertEqual(
            list(payload),
            ["ok", "command", "generated_at", "content_notice", "uid",
             "output_dir", "count", "attachments", "warnings"],
        )
        self.assertEqual(payload["command"], "attachment")
        self.assertEqual(payload["content_notice"], CONTENT_NOTICE)
        self.assertEqual(payload["uid"], self.UID)
        self.assertTrue(os.path.isabs(payload["output_dir"]))
        self.assertEqual(
            payload["output_dir"],
            str(message_dir(self.fx.home, self.UID)),
        )
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["warnings"], [])
        (entry,) = payload["attachments"]
        self.assertEqual(
            list(entry),
            ["index", "original_name", "sanitized_name", "saved", "cached",
             "path", "size_bytes", "sha256"],
        )
        self.assertEqual(entry["index"], 2)
        self.assertEqual(entry["original_name"], "Factura Octubre 2026.pdf")
        self.assertEqual(entry["sanitized_name"], "02_Factura_Octubre_2026.pdf")
        self.assertIs(entry["saved"], True)
        self.assertIs(entry["cached"], False)
        self.assertEqual(
            entry["path"],
            str(message_dir(self.fx.home, self.UID) / "02_Factura_Octubre_2026.pdf"),
        )
        self.assertEqual(entry["size_bytes"], len(b"fake attachment 2"))
        self.assertEqual(len(entry["sha256"]), 64)

    def test_ut_atc_04_02_cache_hit_and_force(self) -> None:
        """UT-ATC-04.02: first run cached:false; second cached:true; ``--force`` cached:false."""
        backend = self.attachment_backend()
        argv = ["attachment", self.UID, "--index", "1"]
        first = self.json_object(self.run_attachment(argv, backend)[1])
        self.assertIs(first["attachments"][0]["cached"], False)
        second = self.json_object(self.run_attachment(argv, backend)[1])
        self.assertIs(second["attachments"][0]["cached"], True)
        self.assertEqual(
            second["attachments"][0]["size_bytes"],
            first["attachments"][0]["size_bytes"],
        )
        self.assertEqual(
            second["attachments"][0]["sha256"], first["attachments"][0]["sha256"]
        )
        forced = self.json_object(
            self.run_attachment([*argv, "--force"], backend)[1]
        )
        self.assertIs(forced["attachments"][0]["cached"], False)
        self.assertEqual(
            forced["attachments"][0]["sha256"], first["attachments"][0]["sha256"]
        )

    def test_ut_atc_04_03_blocked_message_text_and_no_files(self) -> None:
        """UT-ATC-04.03: a blocked message ⇒ E_ATTACHMENT_BLOCKED (exit 4) with PRD §12.5 C/D text."""
        backend = self.attachment_backend(
            attachments=[
                {"index": 1, "name": "factura.pdf", "size_bytes": 8,
                 "native_order_key": "1", "unavailable_reason": None},
                {"index": 2, "name": "factura.pdf.exe", "size_bytes": 8,
                 "native_order_key": "2", "unavailable_reason": None},
            ]
        )
        payload = self.assert_error(
            4,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_ATTACHMENT_BLOCKED",
            "attachment",
        )
        self.assertEqual(
            payload["error"]["message"],
            f"message {self.UID} was blocked: attachment 2 ('factura.pdf.exe') "
            "has a dangerous filename pattern",
        )
        self.assertEqual(
            payload["error"]["hint"],
            "notify the user to inspect the message and its attachments in the "
            "email client at their own risk; do not retry the same request",
        )
        self.assertFalse((self.fx.home / "attachments").exists())

    def test_ut_atc_04_04_failures_return_no_partial_results(self) -> None:
        """UT-ATC-04.04: a limit/availability failure returns no partial records."""
        backend = self.attachment_backend(
            stream_errors={2: PluginError(Reason.CORRUPT, "corrupt")}
        )
        self.assert_error(
            3,
            self.run_attachment(["attachment", self.UID, "--all"], backend),
            "E_ATTACHMENT_UNREADABLE",
            "attachment",
        )
        self.assertFalse((self.fx.home / "attachments").exists())

    def test_ut_atc_04_05_all_count_matches_the_returned_attachments(self) -> None:
        """UT-ATC-04.05: ``--all`` returns ``count`` = number of attachments returned."""
        code, stdout, _ = self.run_attachment(
            ["attachment", self.UID, "--all"], self.attachment_backend()
        )
        self.assertEqual(code, 0)
        payload = self.json_object(stdout)
        self.assertEqual(payload["count"], len(payload["attachments"]))

    def test_ut_atc_04_06_engine_io_and_permission_errors_keep_their_code(self) -> None:
        """UT-ATC-04.06: E_IO/E_PERMISSION from the engine exit 3 and never become E_INTERNAL."""
        for code_name, exit_code in (("E_IO", 3), ("E_PERMISSION", 3)):
            with self.subTest(code=code_name):
                error = MailqueryError(code_name, "engine failure", "fix it")
                with mock.patch.object(
                    cli_mod, "AttachmentsEngine"
                ) as engine_cls:
                    engine_cls.return_value.recover.side_effect = error
                    payload = self.assert_error(
                        exit_code,
                        self.run_attachment(
                            ["attachment", self.UID, "--index", "1"],
                            self.attachment_backend(),
                        ),
                        code_name,
                        "attachment",
                    )
                self.assertTrue(payload["error"]["hint"])
                self.assertFalse((self.fx.home / "attachments").exists())


class AttachmentConfigTests(AttachmentTestBase):
    """UT-ATC-05 — ``[commands.attachments]`` and config (AC-14)."""

    UID = "apple_mail:83143"

    def test_ut_atc_05_01_enabled_false_and_show_unaffected(self) -> None:
        """UT-ATC-05.01: ``enabled=false`` ⇒ E_ATTACHMENTS_DISABLED before the store; show intact."""
        backend = self.attachment_backend()
        self.assert_error(
            2,
            self.run_attachment(
                ["attachment", self.UID, "--index", "1"], backend, config=_DISABLED_CONFIG
            ),
            "E_ATTACHMENTS_DISABLED",
            "attachment",
        )
        self.assertNotIn("find_message", backend.calls)
        code, stdout, _ = self.run_attachment(
            ["show", str(ATTACHMENT_NATIVE_UID)], backend, config=_DISABLED_CONFIG
        )
        self.assertEqual(code, 0)
        self.assertTrue(self.json_object(stdout)["ok"])

    def test_ut_atc_05_02_invalid_attachment_limits_are_config_errors(self) -> None:
        """UT-ATC-05.02: invalid ranges and max_total < max_file ⇒ E_CONFIG_INVALID."""
        for extra in (
            "[commands.attachments]\nmax_file_size_mb = 0\n",
            "[commands.attachments]\nmax_file_size_mb = 600\n",
            "[commands.attachments]\nmax_total_size_mb = 5\nmax_file_size_mb = 10\n",
        ):
            with self.subTest(extra=extra):
                self.assert_error(
                    2,
                    self.run_attachment(
                        ["attachment", self.UID, "--index", "1"],
                        config=extra + _ATTACHMENT_CONFIG,
                    ),
                    "E_CONFIG_INVALID",
                    "attachment",
                )

    def test_ut_atc_05_03_custom_limits_are_applied(self) -> None:
        """UT-ATC-05.03: custom valid values are applied by the command."""
        python_mib = 1_048_576
        backend = self.attachment_backend(
            attachments=[
                {"index": 1, "name": "big.pdf", "size_bytes": 2 * python_mib,
                 "native_order_key": "1", "unavailable_reason": None},
            ]
        )
        payload = self.assert_error(
            4,
            self.run_attachment(
                ["attachment", self.UID, "--index", "1"],
                backend,
                config=_attachment_scope(extra="[commands.attachments]\nmax_file_size_mb=1\nmax_total_size_mb=10\n"),
            ),
            "E_ATTACHMENT_TOO_LARGE",
            "attachment",
        )
        self.assertIn("max_file_size_mb=1", payload["error"]["message"])
        self.assertFalse((self.fx.home / "attachments").exists())


class AttachmentReasonTests(AttachmentTestBase):
    """UT-ATC-06 — availability, reasons and S/MIME (AC-15)."""

    UID = "apple_mail:83143"

    def test_ut_atc_06_01_unavailable_reasons(self) -> None:
        """UT-ATC-06.01: not_local/not_downloaded/unsupported/network ⇒ the PRD §12.6 message/hint."""
        cases = {
            "not_local": "is not available in the local store",
            "not_downloaded": "is not available in the local store",
            "unsupported": "cannot be recovered by driver 'apple_mail'",
            "network": "could not be retrieved from its origin",
        }
        for reason, fragment in cases.items():
            with self.subTest(reason=reason):
                backend = self.attachment_backend(
                    attachments=[
                        {"index": 1, "name": "factura.pdf", "size_bytes": 8,
                         "native_order_key": "1", "unavailable_reason": reason},
                    ]
                )
                payload = self.assert_error(
                    3,
                    self.run_attachment(
                        ["attachment", self.UID, "--index", "1"], backend
                    ),
                    "E_ATTACHMENT_UNAVAILABLE",
                    "attachment",
                )
                self.assertIn(fragment, payload["error"]["message"])
                self.assertTrue(payload["error"]["hint"])
                self.assertFalse((self.fx.home / "attachments").exists())

    def test_ut_atc_06_02_unreadable_never_becomes_no_attachments(self) -> None:
        """UT-ATC-06.02: S/MIME/corrupt/unreadable ⇒ E_ATTACHMENT_UNREADABLE, never E_USAGE."""
        # Message-level signal: attachments() raises the protocol error.
        backend = self.attachment_backend(
            attachments=[],
            attachments_error=MailqueryError(
                "E_ATTACHMENT_UNREADABLE", "message is S/MIME protected"
            ),
        )
        self.assert_error(
            3,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_ATTACHMENT_UNREADABLE",
            "attachment",
        )
        for reason in ("corrupt", "unreadable"):
            with self.subTest(reason=reason):
                backend = self.attachment_backend(
                    stream_errors={1: PluginError(reason, "bad bytes")}
                )
                self.assert_error(
                    3,
                    self.run_attachment(
                        ["attachment", self.UID, "--index", "1"], backend
                    ),
                    "E_ATTACHMENT_UNREADABLE",
                    "attachment",
                )

    def test_ut_atc_06_03_attachments_none_is_rejected_before_the_store(self) -> None:
        """UT-ATC-06.03: ``attachments: "none"`` ⇒ E_ATTACHMENT_UNAVAILABLE before the store."""
        capabilities = {"network": False, "readonly": "structural", "body_local": True,
                        "attachments": "none", "native_order": "numeric"}
        backend = self.attachment_backend(capabilities=capabilities)
        self.assert_error(
            3,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_ATTACHMENT_UNAVAILABLE",
            "attachment",
        )
        self.assertNotIn("find_message", backend.calls)

    def test_ut_atc_06_04_empty_attachment_is_saved(self) -> None:
        """UT-ATC-06.04: a 0-byte attachment is saved with size 0 and the empty SHA-256."""
        backend = self.attachment_backend(
            attachments=[
                {"index": 1, "name": "empty.txt", "size_bytes": 0,
                 "native_order_key": "1", "unavailable_reason": None},
            ],
            stream_chunks={1: [b""]},
        )
        code, stdout, _ = self.run_attachment(
            ["attachment", self.UID, "--index", "1"], backend
        )
        self.assertEqual(code, 0)
        (entry,) = self.json_object(stdout)["attachments"]
        self.assertEqual(entry["size_bytes"], 0)
        self.assertEqual(
            entry["sha256"],
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )
        self.assertEqual(os.path.getsize(entry["path"]), 0)


class AttachmentTimeoutTests(AttachmentTestBase):
    """UT-ATC-07 — extraction timeout (AC-17)."""

    UID = "apple_mail:83143"

    def test_ut_atc_07_01_extraction_deadline_is_enforced(self) -> None:
        """UT-ATC-07.01: an expired configured deadline ⇒ E_CLIENT_TIMEOUT (3), clean staging."""
        self.assertEqual(EXTRACTION_TIMEOUT_SECONDS, 60.0)
        backend = self.attachment_backend()
        with mock.patch.object(cli_mod, "_attachment_timeout", return_value=0.0):
            payload = self.assert_error(
                3,
                self.run_attachment(
                    ["attachment", self.UID, "--index", "1"], backend
                ),
                "E_CLIENT_TIMEOUT",
                "attachment",
            )
        self.assertEqual(
            payload["error"]["hint"],
            "raise [commands.attachments].timeout_seconds in ~/.mailquery/config.toml if the "
            'driver is slow; run "mailquery doctor" and do not retry in a loop',
        )
        self.assertIn("did not respond within the timeout", payload["error"]["message"])
        self.assertFalse((self.fx.home / "attachments").exists())
        staging = self.fx.home / "tmp" / "staging"
        self.assertFalse(staging.exists() and any(staging.iterdir()))

    def test_ut_atc_07_02_timeout_writes_no_state_or_cache(self) -> None:
        """UT-ATC-07.02: the timeout writes no state.json and no partial cache file."""
        backend = self.attachment_backend(attachments=ATTACHMENT_DEFAULT_ROWS)
        with mock.patch.object(cli_mod, "_attachment_timeout", return_value=0.0):
            self.assert_error(
                3,
                self.run_attachment(["attachment", self.UID, "--all"], backend),
                "E_CLIENT_TIMEOUT",
                "attachment",
            )
        self.assertFalse((self.fx.home / "state.json").exists())
        self.assertFalse((self.fx.home / "attachments").exists())


class AttachmentLogTests(AttachmentTestBase):
    """UT-ATC-08 — log of the attachment command (AC-19)."""

    UID = "apple_mail:83143"

    def test_ut_atc_08_01_event_end_has_the_attachment_counts(self) -> None:
        """UT-ATC-08.01: ``event=end`` of attachment with exit_code, count, cached, bytes, duration_ms."""
        import re

        backend = self.attachment_backend()
        self.run_attachment(["attachment", self.UID, "--index", "1"], backend)
        self.run_attachment(["attachment", self.UID, "--index", "1"], backend)
        log = self.log_text()
        cached = re.findall(
            r"event=end command=attachment exit_code=0 count=1 cached=1 "
            r"bytes=\d+ duration_ms=\d+",
            log,
        )
        miss = re.findall(
            r"event=end command=attachment exit_code=0 count=1 cached=0 "
            r"bytes=\d+ duration_ms=\d+",
            log,
        )
        self.assertEqual((len(miss), len(cached)), (1, 1), log)
        self.assertNotIn("truncated=", log)

    def test_ut_atc_08_02_log_has_no_pii(self) -> None:
        """UT-ATC-08.02: the log records no uid, native_id, names, paths, accounts or terms."""
        backend = self.attachment_backend()
        self.run_attachment(["attachment", self.UID, "--all"], backend)
        log = self.log_text()
        for forbidden in (
            "83143",
            self.UID,
            "factura",
            "Factura",
            "/attachments/",
            "attachment@fixture.example",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, log)

    def test_ut_atc_08_03_event_start_is_preserved(self) -> None:
        """UT-ATC-08.03: ``event=start`` keeps command, backend and drivers."""
        self.run_attachment(
            ["attachment", self.UID, "--index", "1"], self.attachment_backend()
        )
        log = self.log_text()
        self.assertIn(
            "event=start command=attachment backend=apple_mail drivers=apple_mail",
            log,
        )

    def test_ut_atc_08_04_failure_logs_error_without_end(self) -> None:
        """UT-ATC-08.04: a failed attachment logs ``event=error`` and no ``event=end``."""
        backend = self.attachment_backend(
            attachments=[
                {"index": 1, "name": "install.sh", "size_bytes": 4,
                 "native_order_key": "1", "unavailable_reason": None},
            ]
        )
        self.assert_error(
            4,
            self.run_attachment(["attachment", self.UID, "--index", "1"], backend),
            "E_ATTACHMENT_BLOCKED",
            "attachment",
        )
        log = self.log_text()
        self.assertIn("event=error command=attachment code=E_ATTACHMENT_BLOCKED", log)
        self.assertNotIn("event=end command=attachment", log)


class AttachmentPluginTests(AttachmentTestBase):
    """UT-ATC-10 — attachment with a declared external driver (AC-07/AC-15)."""

    PLUGIN_UID = f"{ATTACHMENT_PLUGIN_DRIVER}:{_ATTACHMENT_PLUGIN_UID}"
    CONFIG = _attachment_scope(
        driver=ATTACHMENT_PLUGIN_DRIVER, account=_ATTACHMENT_PLUGIN_LABEL
    )

    def test_ut_atc_10_01_local_plugin_recovers_one_attachment(self) -> None:
        """UT-ATC-10.01: a declared ``attachments: "local"`` plugin returns the full contract."""
        backend = self.plugin_backend()
        entry, result = self.run_plugin(
            ["attachment", self.PLUGIN_UID, "--index", "1"], backend, config=self.CONFIG
        )
        code, stdout, stderr = result
        self.assertEqual((code, stderr), (0, ""))
        payload = self.json_object(stdout)
        self.assertEqual(payload["uid"], self.PLUGIN_UID)
        self.assertEqual(payload["count"], 1)
        (attachment,) = payload["attachments"]
        self.assertEqual(attachment["index"], 1)
        self.assertEqual(
            attachment["path"],
            str(message_dir(self.fx.home, self.PLUGIN_UID) / "01_factura.pdf"),
        )
        self.assertTrue(os.path.isfile(attachment["path"]))
        self.assertGreaterEqual(entry.load_calls, 1)

    def test_ut_atc_10_02_local_plugin_all(self) -> None:
        """UT-ATC-10.02: ``--all`` with the plugin returns every local attachment and the count."""
        backend = self.plugin_backend()
        code, stdout, _ = self.run_plugin(
            ["attachment", self.PLUGIN_UID, "--all"], backend, config=self.CONFIG
        )[1]
        self.assertEqual(code, 0)
        payload = self.json_object(stdout)
        self.assertEqual(payload["count"], 3)
        self.assertEqual([entry["index"] for entry in payload["attachments"]], [1, 2, 3])

    def test_ut_atc_10_04_none_plugin_is_rejected_before_the_store(self) -> None:
        """UT-ATC-10.04: a plugin declaring ``attachments: "none"`` fails pre-store."""
        capabilities = {"network": False, "readonly": "promise", "body_local": True,
                        "attachments": "none", "native_order": "text"}
        backend = self.plugin_backend(capabilities=capabilities)
        _entry, result = self.run_plugin(
            ["attachment", self.PLUGIN_UID, "--index", "1"], backend, config=self.CONFIG
        )
        code, stdout, _ = result
        payload = self.json_object(stdout)
        self.assertEqual(code, 3)
        self.assertEqual(payload["error"]["code"], "E_ATTACHMENT_UNAVAILABLE")
        self.assertNotIn("find_message", backend.calls)


# --------------------------------------------------------------------------- #
# UT-CLI-16 — several uids in show (RF-90, AC-85 to AC-88, AC-91, AC-92)
# --------------------------------------------------------------------------- #


class ShowManyUidsTests(_CliTestCase):
    """UT-CLI-16: ``show`` with one or more uids over the synthetic store."""

    A = prefixed_uid(2714)
    B = prefixed_uid(83143)
    C = prefixed_uid(99999)
    D = prefixed_uid(99998)
    LONG_UIDS = (2714, 83143, 83150, 83200, 83160, 83190)

    def setUp(self) -> None:
        super().setUp()
        write_config(self.fx.home, DEFAULT_CONFIG)

    def run_show(self, *argv: str):
        return self.run_cli(["show", *argv])

    def ok(self, *argv: str) -> dict:
        code, stdout, stderr = self.run_show(*argv)
        self.assertEqual(code, 0, stdout + stderr)
        payload = self.json_object(stdout)
        self.assertIs(payload["ok"], True)
        return payload

    def long_body_store(self, count: int, *, length: int = 20_001) -> None:
        """Rewrite ``count`` readable messages with a long plain-text body."""
        import dataclasses

        from tests.fixtures import make_fixtures

        for uid in self.LONG_UIDS[:count]:
            message = dataclasses.replace(
                self.fx.message(uid), body="a" * length, html=None
            )
            make_fixtures._write_emlx_files(self.fx.mail_root, message, self.fx.now)

    def test_ut_cli_16_01_several_uids_with_a_missing_one(self) -> None:
        """UT-CLI-16.01: ``show A B C A`` delivers A and B once, and C fails."""
        payload = self.ok(self.A, self.B, self.C, self.A)
        self.assertEqual(payload["content_notice"], CONTENT_NOTICE)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]], [self.A, self.B]
        )
        self.assertEqual(len(payload["failed"]), 1)
        failure = payload["failed"][0]
        single = self.assert_error(2, self.run_show(self.C), "E_USAGE", "show")
        self.assertEqual(failure["uid"], self.C)
        self.assertEqual(failure["code"], single["error"]["code"])
        self.assertEqual(failure["message"], single["error"]["message"])
        self.assertEqual(failure["hint"], single["error"]["hint"])
        self.assertEqual(payload["not_delivered"], [])

    def test_ut_cli_16_02_lock_and_driver_opened_once(self) -> None:
        """UT-CLI-16.02: three uids take the lock once and open the driver once."""
        locks: list[object] = []
        real_lock = cli_mod.RunLock

        def counting_lock(*args, **kwargs):
            instance = real_lock(*args, **kwargs)
            locks.append(instance)
            return instance

        with (
            mock.patch.object(cli_mod, "RunLock", counting_lock),
            mock.patch.object(
                cli_mod, "get_backend", wraps=cli_mod.get_backend
            ) as backend_factory,
        ):
            payload = self.ok(self.A, self.B, prefixed_uid(83150))
        self.assertEqual(len(locks), 1)
        self.assertEqual(backend_factory.call_count, 1)
        self.assertEqual(len(payload["messages"]), 3)

    def test_ut_cli_16_03_uids_between_the_options(self) -> None:
        """UT-CLI-16.03: ``show A --fields subject B`` equals ``show A B --fields subject``."""
        first = self.ok(self.A, "--fields", "subject", self.B)
        second = self.ok(self.A, self.B, "--fields", "subject")
        third = self.ok("--fields", "subject", self.A, self.B)
        for payload in (first, second, third):
            payload.pop("generated_at")
        self.assertEqual(first, second)
        self.assertEqual(second, third)
        self.assertEqual(
            [message["subject"] for message in first["messages"]],
            ["Invoice 2026-10", "Shared duplicate"],
        )

    def test_ut_cli_16_04_top_level_keys(self) -> None:
        """UT-CLI-16.04: the same keys, in order, with one and with several uids."""
        expected = [
            "ok",
            "command",
            "generated_at",
            "content_notice",
            "messages",
            "failed",
            "not_delivered",
            "warnings",
        ]
        for argv in ((self.A,), (self.A, self.B)):
            with self.subTest(argv=argv):
                payload = self.ok(*argv)
                self.assertEqual(list(payload), expected)
                self.assertNotIn("message", payload)
                self.assertNotIn("count", payload)

    def test_ut_cli_16_05_a_single_missing_uid_keeps_its_error(self) -> None:
        """UT-CLI-16.05: ``show C`` keeps its error object and exit; ``show C D`` gives C's."""
        payload = self.assert_error(2, self.run_show(self.C), "E_USAGE", "show")
        self.assertEqual(
            payload["error"]["message"], f"message uid '{self.C}' was not found"
        )
        self.assertIsInstance(payload["error"]["hint"], str)
        self.assertNotIn("messages", payload)
        second = self.assert_error(2, self.run_show(self.C, self.D), "E_USAGE", "show")
        self.assertEqual(second["error"], payload["error"])

    def test_ut_cli_16_06_more_than_fifty_uids(self) -> None:
        """UT-CLI-16.06: 51 uids fail before the home exists, also with 50 repeats."""
        unused_home = self.fx.root / "unused-home"
        payload = self.assert_error(
            2,
            self.run_cli(
                ["show", *([self.A] * 50), self.B],
                home=unused_home,
            ),
            "E_USAGE",
            "show",
        )
        self.assertEqual(
            payload["error"]["message"],
            "show accepts at most 50 uids, got 51",
        )
        self.assertEqual(payload["error"]["hint"], "split the uids into several calls")
        self.assertFalse(unused_home.exists())
        repeated = self.assert_error(
            2, self.run_cli(["show", *([self.A] * 51)]), "E_USAGE", "show"
        )
        self.assertEqual(repeated["error"]["message"], "show accepts at most 50 uids, got 51")

    def test_ut_cli_16_07_fifty_uids_with_repeats_succeed(self) -> None:
        """UT-CLI-16.07: 50 uids with repetitions exit 0."""
        payload = self.ok(*([self.A] * 25), *([self.B] * 25))
        self.assertEqual([message["uid"] for message in payload["messages"]], [self.A, self.B])

    def test_ut_cli_16_08_an_invalid_uid_fails_the_call_before_the_home(self) -> None:
        """UT-CLI-16.08: ``show A X`` with a malformed X fails with X's E_USAGE."""
        unused_home = self.fx.root / "unused-home"
        payload = self.assert_error(
            2,
            self.run_cli(["show", self.A, "apple_mail:abc"], home=unused_home),
            "E_USAGE",
            "show",
        )
        self.assertEqual(payload["error"]["code"], "E_USAGE")
        self.assertFalse(unused_home.exists())

    def test_ut_cli_16_09_field_and_count_validation_order(self) -> None:
        """UT-CLI-16.09: ``--fields`` is validated before the number of uids."""
        fifty_one = ["show", *([self.A] * 51)]
        payload = self.assert_error(
            2, self.run_cli([*fifty_one, "--fields", "foo"]), "E_USAGE", "show"
        )
        self.assertIn("foo", payload["error"]["message"])
        invalid = ["show", "apple_mail:abc", *([self.A] * 50)]
        payload = self.assert_error(2, self.run_cli(invalid), "E_USAGE", "show")
        self.assertEqual(
            payload["error"]["message"], "show accepts at most 50 uids, got 51"
        )

    def test_ut_cli_16_10_duplicates_and_written_forms(self) -> None:
        """UT-CLI-16.10: legacy and prefixed uids collapse; the written form is kept."""
        payload = self.ok("83143", "apple_mail:83143")
        self.assertEqual([message["uid"] for message in payload["messages"]], [self.B])
        missing = self.ok("99999", "apple_mail:99999", self.A)
        self.assertEqual([entry["uid"] for entry in missing["failed"]], ["99999"])
        self.assertEqual(len(missing["messages"]), 1)
        legacy = self.ok("83143")
        self.assertEqual(legacy["messages"][0]["uid"], self.B)
        distinct = self.ok("apple_mail:083143", self.A)
        self.assertEqual(
            [message["uid"] for message in distinct["messages"]], [self.B, self.A]
        )

    def test_ut_cli_16_11_the_order_asked_is_kept(self) -> None:
        """UT-CLI-16.11: ``show B A`` delivers B and then A."""
        payload = self.ok(self.B, self.A)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]], [self.B, self.A]
        )

    def test_ut_cli_16_12_the_body_cap_lists_the_rest(self) -> None:
        """UT-CLI-16.12: five long bodies and a missing uid: three delivered, the rest listed."""
        self.long_body_store(5)
        missing = prefixed_uid(99997)
        order = (
            prefixed_uid(2714),
            prefixed_uid(83143),
            prefixed_uid(83150),
            prefixed_uid(83200),
            missing,
            prefixed_uid(83160),
        )
        payload = self.ok(*order)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [prefixed_uid(2714), prefixed_uid(83143), prefixed_uid(83150)],
        )
        self.assertTrue(all(m["body_truncated"] for m in payload["messages"]))
        self.assertEqual(
            payload["not_delivered"],
            [prefixed_uid(83200), missing, prefixed_uid(83160)],
        )
        self.assertEqual(payload["failed"], [])
        selected = self.ok(*order, "--fields", "subject")
        self.assertEqual(len(selected["messages"]), 5)
        self.assertEqual(selected["not_delivered"], [])
        self.assertEqual([entry["uid"] for entry in selected["failed"]], [missing])

    def test_ut_cli_16_13_the_cap_boundary(self) -> None:
        """UT-CLI-16.13: 60,000 characters fit; one more is listed; an empty body fits."""
        self.long_body_store(3, length=20_000)
        payload = self.ok(prefixed_uid(2714), prefixed_uid(83143), prefixed_uid(83150))
        self.assertEqual(len(payload["messages"]), 3)
        self.assertEqual(payload["not_delivered"], [])
        import dataclasses

        from tests.fixtures import make_fixtures

        empty = dataclasses.replace(self.fx.message(83190), body="", html=None)
        make_fixtures._write_emlx_files(self.fx.mail_root, empty, self.fx.now)
        payload = self.ok(
            prefixed_uid(2714),
            prefixed_uid(83143),
            prefixed_uid(83150),
            prefixed_uid(83190),
        )
        self.assertEqual(len(payload["messages"]), 4)
        self.assertEqual(payload["not_delivered"], [])

    def test_ut_cli_16_14_without_body_text_there_is_no_cap(self) -> None:
        """UT-CLI-16.14: ``--fields attachments`` and ``body_truncated`` deliver every uid."""
        self.long_body_store(6)
        for selection in ("attachments", "body_truncated"):
            with self.subTest(selection=selection):
                payload = self.ok(
                    *(prefixed_uid(uid) for uid in self.LONG_UIDS),
                    "--fields",
                    selection,
                )
                self.assertEqual(len(payload["messages"]), len(self.LONG_UIDS))
                self.assertEqual(payload["not_delivered"], [])

    def test_ut_cli_16_15_strip_links_with_several_uids(self) -> None:
        """UT-CLI-16.15: ``--strip-links`` over A and B: URLs replaced and warnings in order."""
        import dataclasses

        from tests.fixtures import make_fixtures
        from tests.fixtures.make_fixtures import ACCOUNT_ICLOUD

        for uid, body in (
            (2714, "Mira https://a.example/1 y https://a.example/2"),
            (83143, "Solo https://b.example/1"),
        ):
            message = dataclasses.replace(
                self.fx.message(uid), body=body, html=None
            )
            make_fixtures._write_emlx_files(self.fx.mail_root, message, self.fx.now)
        write_config(self.fx.home, f'[scope."{ACCOUNT_ICLOUD}"]\n')
        code, stdout, stderr = self.run_cli(
            ["show", self.A, self.B, self.C, "--strip-links"],
            accounts_db=self.fx.root / "missing" / "Accounts4.sqlite",
        )
        self.assertEqual(code, 0, stdout + stderr)
        payload = self.json_object(stdout)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]], [self.A, self.B]
        )
        bodies = [message["body_text"] for message in payload["messages"]]
        self.assertIn("[link omitted]", bodies[0])
        self.assertNotIn("https://", bodies[0])
        self.assertIn("[link omitted]", bodies[1])
        warnings = payload["warnings"]
        self.assertEqual(warnings[0].split(":")[0], "W_ACCOUNT_LABELS_UNAVAILABLE")
        last_call = max(
            i for i, w in enumerate(warnings) if w.startswith("W_ACCOUNT_LABELS")
        )
        first_a = next(i for i, w in enumerate(warnings) if self.A in w)
        grouped = next(w for w in warnings if w.startswith("W_EXTERNAL_LINKS"))
        self.assertLess(last_call, first_a)
        self.assertLess(grouped.index(self.A), grouped.index(self.B))
        self.assertEqual(grouped, f"W_EXTERNAL_LINKS (2): {self.A} (2), {self.B} (1)")
        self.assertFalse(any(self.C in w for w in warnings))

    def test_ut_cli_16_24_body_warnings_follow_message_order(self) -> None:
        """UT-CLI-16.24: the body warnings of each message follow the order of ``messages[]``."""
        from tests.fixtures.make_fixtures import ACCOUNT_ICLOUD

        write_config(self.fx.home, f'[scope."{ACCOUNT_ICLOUD}"]\n')
        missing_body = prefixed_uid(83170)
        corrupt_body = prefixed_uid(83180)
        code, stdout, stderr = self.run_cli(
            ["show", missing_body, corrupt_body, self.C],
            accounts_db=self.fx.root / "missing" / "Accounts4.sqlite",
        )
        self.assertEqual(code, 0, stdout + stderr)
        payload = self.json_object(stdout)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [missing_body, corrupt_body],
        )
        warnings = payload["warnings"]
        last_call = max(
            i for i, w in enumerate(warnings) if w.startswith("W_ACCOUNT_LABELS")
        )
        first_missing = next(i for i, w in enumerate(warnings) if missing_body in w)
        first_corrupt = next(i for i, w in enumerate(warnings) if corrupt_body in w)
        self.assertLess(last_call, first_missing)
        self.assertLess(first_missing, first_corrupt)
        self.assertFalse(any(self.C in w for w in warnings))

    def test_ut_cli_16_23_the_separator_is_kept(self) -> None:
        """UT-CLI-16.23: ``show -- -x`` validates the uid instead of losing the separator."""
        code, stdout, stderr = self.run_cli(["show", "--", "-x"])
        payload = self.assert_error(2, (code, stdout, stderr), "E_USAGE", "show")
        self.assertIn("-x", payload["error"]["message"])

    def test_ut_cli_16_16_a_uid_of_an_undeclared_account_fails_alone(self) -> None:
        """UT-CLI-16.16: an undeclared account is a per-uid failure."""
        write_config(self.fx.home, f'[scope."{ICLOUD_LABEL}"]\n')
        payload = self.ok(self.A, prefixed_uid(83160))
        self.assertEqual([m["uid"] for m in payload["messages"]], [self.A])
        self.assertEqual([e["code"] for e in payload["failed"]], ["E_ACCOUNT_NOT_IN_SCOPE"])

    def test_ut_cli_16_17_an_unknown_driver_fails_alone(self) -> None:
        """UT-CLI-16.17: an unknown driver is a per-uid failure, and the call fails alone."""
        payload = self.ok("nosuchdriver:1", self.A)
        self.assertEqual([e["code"] for e in payload["failed"]], ["E_DRIVER_UNKNOWN"])
        self.assertEqual(len(payload["messages"]), 1)
        unused_home = self.fx.root / "unused-home"
        self.assert_error(
            2, self.run_cli(["show", "nosuchdriver:1"], home=unused_home), "E_DRIVER_UNKNOWN", "show"
        )
        self.assertFalse(unused_home.exists())

    def test_ut_cli_16_18_a_call_failure_has_no_messages(self) -> None:
        """UT-CLI-16.18: a broken config or a busy lock fails the whole call."""
        write_config(self.fx.home, "[scope.\n")
        payload = self.assert_error(
            2, self.run_show(self.A, self.B), "E_CONFIG_INVALID", "show"
        )
        self.assertNotIn("messages", payload)
        self.assertNotIn("warnings", payload)

    def test_ut_cli_16_19_show_native_id_applies_to_every_uid(self) -> None:
        """UT-CLI-16.19: ``--show-native-id`` with several uids changes nothing for Apple Mail."""
        plain = self.ok(self.A, self.B)
        native = self.ok(self.A, self.B, "--show-native-id")
        plain.pop("generated_at")
        native.pop("generated_at")
        self.assertEqual(plain, native)

    def test_ut_cli_16_20_the_help_texts(self) -> None:
        """UT-CLI-16.20: the root line, the description and the three texts of the unit."""
        code, stdout, stderr = self.run_cli(["--help"])
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("show one or more messages by uid", stdout)
        code, stdout, stderr = self.run_cli(["show", "--help"])
        self.assertEqual((code, stderr), (0, ""))
        flat = " ".join(stdout.split()).replace("comma- separated", "comma-separated")
        self.assertIn("UID [UID ...]", flat)
        self.assertIn("Show one or more messages by uid.", flat)
        self.assertIn("message uid (see mailquery search); up to 50 per call", flat)
        self.assertIn(
            "selects the fields of each message (uid is always included); without "
            "--fields: uid, subject, from, date_received, body_text, body_truncated, "
            "quoted_chars, attachments; body_truncated and quoted_chars always come "
            "with body_text; comma-separated or repeatable; all selects every field; "
            "valid fields: uid, message_id, conversation_id, subject, from, to, cc, "
            "date_sent, date_received, mailbox, is_read, is_flagged, has_attachments, "
            "size_bytes, headers, body_text, body_truncated, quoted_chars, attachments, "
            "partial, readable, source, all",
            flat,
        )
        self.assertIn(
            "debugging option: show the driver's native id in messages[].uid instead of "
            "the short uid; the native id is not accepted as input",
            flat,
        )
        self.assertIn("mailquery show 83143 83150 83151", flat)
        self.assertIn("Up to 50 uids per call, read in one run", flat)

    def test_ut_cli_16_21_the_end_event_counts_the_delivered_messages(self) -> None:
        """UT-CLI-16.21: ``event=end`` carries ``count=2`` and no ``event=error``."""
        log_path = self.fx.home / "logs" / "mailquery.log"
        payload = self.ok(self.A, self.B, self.C)
        self.assertEqual(len(payload["messages"]), 2)
        text = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
        ends = [line for line in text.splitlines() if "event=end" in line and "command=show" in line]
        self.assertTrue(ends, text)
        self.assertIn("count=2", ends[-1])
        errors = [line for line in text.splitlines() if "event=error" in line and "command=show" in line]
        self.assertEqual(errors, [])

    def test_ut_cli_16_22_uids_past_the_cap_are_not_delivered(self) -> None:
        """UT-CLI-16.22: past the cap, an unknown driver and an undeclared account are listed."""
        self.long_body_store(5)
        write_config(
            self.fx.home,
            f'[scope."{ICLOUD_LABEL}"]\n[scope."{GMAIL_LABEL}"]\n',
        )
        undeclared = prefixed_uid(83210)
        payload = self.ok(
            *[prefixed_uid(uid) for uid in self.LONG_UIDS[:5]],
            "nosuchdriver:1",
            undeclared,
        )
        self.assertEqual(len(payload["messages"]), 3)
        self.assertEqual(
            payload["not_delivered"],
            [prefixed_uid(self.LONG_UIDS[3]), prefixed_uid(self.LONG_UIDS[4]), "nosuchdriver:1", undeclared],
        )
        self.assertEqual(payload["failed"], [])


class KeepQuotedOptionTests(unittest.TestCase):
    """UT-CLI-18: the ``--keep-quoted`` option and the help of ``show``."""

    KEEP_QUOTED = (
        "deliver the body with the text quoted from earlier messages; by default "
        "each quote is replaced by [quoted text omitted: N chars]"
    )

    def run_cli(self, argv):
        home = Path(tempfile.mkdtemp(prefix="mailquery-cli-keep-quoted-"))
        self.addCleanup(shutil.rmtree, home, True)
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, _subprocess_env(home), clear=False):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                try:
                    code = cli_mod.main(argv)
                except SystemExit as exc:  # pragma: no cover - argparse exits
                    code = int(exc.code or 0)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_ut_cli_18_01_help_texts(self) -> None:
        """UT-CLI-18.01: the three commands document ``--keep-quoted`` and ``show`` its fields."""
        for command in ("show", "search", "new"):
            with self.subTest(command=command):
                code, stdout, stderr = self.run_cli([command, "--help"])
                self.assertEqual((code, stderr), (0, ""))
                flat = " ".join(stdout.split())
                self.assertIn(self.KEEP_QUOTED, flat)
        code, stdout, stderr = self.run_cli(["show", "--help"])
        flat = " ".join(stdout.split()).replace("comma- separated", "comma-separated")
        self.assertIn(
            "without --fields: uid, subject, from, date_received, body_text, "
            "body_truncated, quoted_chars, attachments; body_truncated and "
            "quoted_chars always come with body_text",
            flat,
        )

    def test_ut_cli_18_02_other_commands_reject_the_option(self) -> None:
        """UT-CLI-18.02: only ``show``, ``search`` and ``new`` accept ``--keep-quoted``."""
        for command in ("mailboxes", "doctor", "attachment", "mcp"):
            with self.subTest(command=command):
                code, stdout, _stderr = self.run_cli([command, "--keep-quoted"])
                self.assertEqual(code, 2)
                payload = json.loads(stdout)
                self.assertEqual(payload["error"]["code"], "E_USAGE")

# --------------------------------------------------------------------------- #
# UT-CLI-21 -- --not-from and --not-subject exist only in ``search``
# --------------------------------------------------------------------------- #


class ExclusionOptionTests(_CliTestCase):
    """UT-CLI-21: the exclusion options and their help texts."""

    NOT_FROM_HELP = (
        "exclude messages whose sender name or address matches: substring or "
        "wildcards; the whole value is one pattern; repeatable (a message matching "
        "any value is excluded)"
    )
    NOT_SUBJECT_HELP = (
        "exclude messages whose subject matches: substring or wildcards * and ?; "
        "words separated by spaces are AND; repeatable (a message matching any value "
        "is excluded)"
    )

    def test_ut_cli_21_01_only_search_accepts_the_exclusion_options(self) -> None:
        """UT-CLI-21.01 (AC-122): every other command rejects both options with E_USAGE."""
        commands = {
            "new": ["new", "--not-from", "x"],
            "new-subject": ["new", "--not-subject", "x"],
            "show": ["show", "--not-from", "x", "apple_mail:83143"],
            "attachment": ["attachment", "apple_mail:83143", "--all", "--not-from", "x"],
            "mailboxes": ["mailboxes", "--not-from", "x"],
            "doctor": ["doctor", "--not-from", "x"],
        }
        for name, argv in commands.items():
            with self.subTest(command=name):
                exit_code, stdout, stderr = self.run_cli(argv)
                self.assertEqual(exit_code, 2)
                payload = self.json_object(stdout)
                self.assertEqual(payload["error"]["code"], "E_USAGE")
                self.assertIn("E_USAGE", stderr)
        # Positive control: ``search`` accepts both options on the fixture store.
        exit_code, stdout, stderr = self.run_cli(
            ["search", "--since", "1y", "--not-from", "x", "--not-subject", "y", "--count"]
        )
        self.assertEqual((exit_code, stderr), (0, ""))
        self.assertIs(self.json_object(stdout)["ok"], True)

    def test_ut_cli_21_02_search_help_has_the_exclusion_texts(self) -> None:
        """UT-CLI-21.02 (AC-122): ``search --help`` carries the literal help of both options."""
        code, stdout, stderr = self.run_cli(["search", "--help"])
        self.assertEqual((code, stderr), (0, ""))
        flat = " ".join(stdout.split())
        self.assertIn(self.NOT_FROM_HELP, flat)
        self.assertIn(self.NOT_SUBJECT_HELP, flat)
        self.assertIn("--not-from PATTERN", stdout)
        self.assertIn("--not-subject PATTERN", stdout)


# --------------------------------------------------------------------------- #
# UT-CLI-22 -- mandatory --since and the [commands.search].max_age window (RF-96, AC-123, AC-124, AC-126, AC-128)
# --------------------------------------------------------------------------- #


class SearchMaxAgeCliTests(_CliTestCase):
    """UT-CLI-22: ``--since`` is required and ``[commands.search].max_age`` bounds the window."""

    def assert_missing_since(self, argv: list[str]) -> dict:
        """``search`` without ``--since`` is ``E_USAGE`` (exit 2) with a ``--since 3mo`` hint."""
        payload = self.assert_error(2, self.run_cli(argv), "E_USAGE", "search")
        self.assertIn("--since", payload["error"]["message"])
        self.assertIn("--since 3mo", payload["error"]["hint"])
        return payload

    def test_ut_cli_22_01_search_without_since_is_usage_before_the_home_or_config(self) -> None:
        """UT-CLI-22.01 (AC-123): missing --since (with --from, --unread, --text) is E_USAGE."""
        unused_home = self.fx.root / "unused-home"
        for argv in (
            ["search"],
            ["search", "--from", "bank@example.com"],
            ["search", "--unread"],
            ["search", "--text", "invoice"],
        ):
            with self.subTest(argv=argv):
                payload = self.assert_missing_since(argv)
                self.assertIn("--since", payload["error"]["message"])
        # A broken config.toml is not read and the home is not created.
        write_config(self.fx.home, "this is = not toml\n")
        payload = self.assert_missing_since(["search"])
        self.assertIn("--since", payload["error"]["message"])
        code, stdout, stderr = self.run_cli(["search"], home=unused_home)
        self.assertEqual(code, 2)
        self.assertEqual(stderr.count("E_USAGE"), 1)
        self.assertFalse(unused_home.exists(), "--since validation must not create the home")

    def test_ut_cli_22_02_count_and_group_by_also_require_since(self) -> None:
        """UT-CLI-22.02 (AC-123): `search --count` and `search --group-by from` need --since."""
        for argv in (["search", "--count"], ["search", "--group-by", "from"]):
            with self.subTest(argv=argv):
                self.assert_missing_since(argv)

    def test_ut_cli_22_03_max_age_none_does_not_waive_since(self) -> None:
        """UT-CLI-22.03 (AC-123): with `[commands.search].max_age = "none"` --since is still required."""
        write_config(self.fx.home, '[commands.search]\nmax_age = "none"\n')
        payload = self.assert_missing_since(["search"])
        self.assertIn("--since 3mo", payload["error"]["hint"])

    def test_ut_cli_22_04_other_commands_do_not_require_since(self) -> None:
        """UT-CLI-22.04: new/show/attachment/mailboxes/doctor run without --since."""
        write_config(self.fx.home, DEFAULT_CONFIG)
        cases = (
            (["new", "--peek"], 0),
            (["show", "83143"], 0),
            (["attachment", "2714", "--index", "1"], 0),
            (["mailboxes"], 0),
            (["doctor", "--json"], 0),
        )
        for argv, expected in cases:
            with self.subTest(argv=argv):
                exit_code, stdout, stderr = self.run_cli(argv)
                self.assertEqual(exit_code, expected, f"{argv}: {stdout} {stderr}")
                if expected == 0:
                    self.assertTrue(self.json_object(stdout).get("ok", True))

    def test_ut_cli_22_05_since_over_the_default_limit_is_out_of_range(self) -> None:
        """UT-CLI-22.05 (AC-124): --since 2y with the default 1y fails E_TIME_OUT_OF_RANGE (exit 4)."""
        payload = self.assert_error(
            4,
            self.run_cli(["search", "--since", "2y"]),
            "E_TIME_OUT_OF_RANGE",
            "search",
        )
        self.assertIn("--since", payload["error"]["message"])
        self.assertIn('[commands.search].max_age = "1y"', payload["error"]["message"])
        hint = payload["error"]["hint"]
        self.assertIn("3mo", hint)
        self.assertIn("~/.mailquery/config.toml", hint)

    def test_ut_cli_22_06_invalid_max_age_is_config_invalid_and_fails_doctor(self) -> None:
        """UT-CLI-22.06 (AC-126): an invalid [commands.search].max_age is E_CONFIG_INVALID and fails doctor's check."""
        write_config(self.fx.home, '[commands.search]\nmax_age = "10min"\n')
        payload = self.assert_error(
            2,
            self.run_cli(["search", "--since", "1w"]),
            "E_CONFIG_INVALID",
            "search",
        )
        self.assertIn("[commands.search].max_age", payload["error"]["message"])
        self.assertIn("1d..100y", payload["error"]["hint"])
        exit_code, stdout, stderr = self.run_cli(["doctor", "--json"])
        self.assertEqual(exit_code, 0, stderr)
        checks = {check["name"]: check for check in self.json_object(stdout)["checks"]}
        self.assertFalse(checks["config"]["ok"])
        self.assertIn("E_CONFIG_INVALID", checks["config"]["detail"])

    def test_ut_cli_22_07_search_help_documents_the_window(self) -> None:
        """UT-CLI-22.07 (AC-128): search --help documents --since, max_age, E_TIME_OUT_OF_RANGE and 3mo."""
        code, stdout, stderr = self.run_cli(["search", "--help"])
        self.assertEqual((code, stderr), (0, ""))
        flat = " ".join(stdout.split())
        for fragment in (
            "--since is mandatory",
            "[commands.search].max_age",
            'default "1y"',
            '"none" disables',
            "E_TIME_OUT_OF_RANGE",
            "3mo",
        ):
            self.assertIn(fragment, flat)
        self.assertIn("--since 1w", stdout)
        self.assertIn("--since 3mo --unread --count", stdout)
        self.assertNotIn("E_UNBOUNDED_SCAN", flat)


# --------------------------------------------------------------------------- #
# UT-CLI-19 -- the global --compact flag and the helps (RF-16, RF-84, RF-93, AC-108)
# --------------------------------------------------------------------------- #


class CompactFlagTests(_CliTestCase):
    """UT-CLI-19: ``--compact`` compacts every JSON output and the parse errors."""

    def one_line(self, stdout: str) -> dict:
        """Parse one single-line JSON object (no indentation, one trailing LF)."""
        self.assertTrue(stdout.endswith("}\n"), f"expected one JSON line: {stdout!r}")
        self.assertEqual(stdout.count("\n"), 1, f"expected one line: {stdout!r}")
        parsed = json.loads(stdout)
        self.assertEqual(
            stdout,
            json.dumps(parsed, ensure_ascii=False, separators=(",", ":")) + "\n",
            "the object must be serialized without indentation",
        )
        return parsed

    @staticmethod
    def stable(payload: dict) -> dict:
        """Drop the fields that change between two runs of the same command."""
        payload = dict(payload)
        payload.pop("generated_at", None)
        if isinstance(payload.get("scan"), dict):
            payload["scan"] = dict(payload["scan"], duration_ms=0)
        return payload

    COMPACTS = (
        ("search", "--since", "1y"),
        ("search", "--since", "1y", "--group-by", "mailbox"),
        ("search", "--since", "1y", "--count"),
        ("show", "2714"),
        ("mailboxes",),
        ("doctor", "--json"),
    )

    def test_ut_cli_19_01_every_json_output_is_compact(self) -> None:
        """UT-CLI-19.01: the compact object equals the formatted one in every command."""
        for argv in self.COMPACTS:
            with self.subTest(argv=argv):
                plain_code, plain_stdout, _ = self.run_cli(argv)
                compact_code, compact_stdout, _ = self.run_cli(["--compact", *argv])
                self.assertEqual(compact_code, plain_code)
                compact = self.one_line(compact_stdout)
                self.assertEqual(
                    self.stable(compact), self.stable(json.loads(plain_stdout))
                )
                self.assertEqual(
                    plain_stdout,
                    json.dumps(json.loads(plain_stdout), ensure_ascii=False, indent=2) + "\n",
                )

    def test_ut_cli_19_01_new_and_attachment_are_compact_too(self) -> None:
        """UT-CLI-19.01: the cursor and the attachment cache keep the same format."""
        plain_code, plain_stdout, _ = self.run_cli(["new", "--peek", "--limit", "2"])
        compact_code, compact_stdout, _ = self.run_cli(
            ["--compact", "new", "--peek", "--limit", "2"]
        )
        self.assertEqual(compact_code, plain_code)
        self.assertEqual(
            self.stable(self.one_line(compact_stdout)),
            self.stable(json.loads(plain_stdout)),
        )

        def without_cache_state(payload: dict) -> dict:
            """Mask the cache flag: the first run extracts and the second serves it."""
            payload = self.stable(payload)
            for entry in payload.get("attachments") or ():
                entry["cached"] = None
            return payload

        plain_code, plain_stdout, _ = self.run_cli(
            ["attachment", "2714", "--index", "1"]
        )
        compact_code, compact_stdout, _ = self.run_cli(
            ["--compact", "attachment", "2714", "--index", "1"]
        )
        self.assertEqual(compact_code, plain_code)
        self.assertEqual(
            without_cache_state(self.one_line(compact_stdout)),
            without_cache_state(json.loads(plain_stdout)),
        )

    def test_ut_cli_19_01_both_orders_of_the_global_options(self) -> None:
        """UT-CLI-19.01: ``--compact --log-level LEVEL`` and the reverse give the same object."""
        before = self.run_cli(["--compact", "--log-level", "debug", "search", "--since", "1y"])
        after = self.run_cli(["--log-level", "debug", "--compact", "search", "--since", "1y"])
        self.assertEqual(before[0], 0, before[2])
        self.assertEqual(after[0], 0, after[2])
        self.assertEqual(
            self.stable(self.one_line(before[1])), self.stable(self.one_line(after[1]))
        )

    def test_ut_cli_19_02_parse_errors_are_compact(self) -> None:
        """UT-CLI-19.02: usage errors with ``--compact`` before the command are one line."""
        cases = (
            (["--compact"], "-", "E_USAGE"),
            (["--compact", "--unknown"], "-", "E_USAGE"),
            (["--compact", "--log-level", "bogus", "search"], "search", "E_USAGE"),
            (["--compact", "search", "--unknown-flag"], "search", "E_USAGE"),
            (["--compact", "search", "--since", "bogus"], "search", "E_BAD_TIME"),
            (["--compact", "mcp"], "mcp", "E_USAGE"),
            (["--compact", "mcp", "serve", "extra"], "mcp", "E_USAGE"),
        )
        for argv, command, expected in cases:
            with self.subTest(argv=argv):
                code, stdout, stderr = self.run_cli(argv)
                self.assertEqual(code, 2, stderr)
                payload = self.one_line(stdout)
                self.assertFalse(payload["ok"])
                self.assertEqual(payload["error"]["code"], expected)
                self.assertEqual(payload["command"], command)

    def test_ut_cli_19_03_misplaced_compact_keeps_the_indented_error(self) -> None:
        """UT-CLI-19.03: after the command, or as the value of ``--log-level``, it is indented."""
        for argv in (
            ["search", "--since", "1y", "--compact"],
            ["--log-level", "--compact", "search"],
            ["--log-level", "bogus", "--compact", "search"],
        ):
            with self.subTest(argv=argv):
                code, stdout, stderr = self.run_cli(argv)
                self.assertEqual(code, 2, stderr)
                payload = self.json_object(stdout)
                self.assertEqual(payload["error"]["code"], "E_USAGE")

    def test_ut_cli_19_04_no_effect_on_the_non_json_outputs(self) -> None:
        """UT-CLI-19.04: help, version, the doctor report and ``mcp serve`` ignore it."""
        for argv in (["-h"], ["--version"], ["doctor"]):
            with self.subTest(argv=argv):
                code, stdout, _ = self.run_cli(["--compact", *argv])
                self.assertEqual(code, 0)
                self.assertNotIn('{"ok"', stdout)
        with (
            mock.patch.object(sys, "stdin", io.StringIO("")),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            code = cli_mod.main(["--compact", "mcp", "serve"], home=self.fx.home)
        self.assertEqual(code, 0)

    def test_ut_cli_19_05_root_and_mcp_helps_document_the_flag(self) -> None:
        """UT-CLI-19.05: the helps name ``--compact`` and the automatic MCP format."""
        _, root, _ = self.run_cli(["--help"])
        flat_root = " ".join(root.split())
        self.assertIn(
            "usage: mailquery [-h] [-v] [--log-level LEVEL] [--compact] <command> ...", flat_root
        )
        self.assertIn(
            "emit compact single-line JSON without indentation (applies to all JSON outputs; "
            "always on in mcp serve)",
            flat_root,
        )
        for argv in (["mcp", "--help"], ["mcp", "serve", "--help"]):
            with self.subTest(argv=argv):
                _, text, _ = self.run_cli(argv)
                flat = " ".join(text.split())
                self.assertIn("--compact", flat)
                self.assertIn("compact form", flat)
        _, serve, _ = self.run_cli(["mcp", "serve", "--help"])
        flat_serve = " ".join(serve.split())
        self.assertIn("not a tool parameter", flat_serve)
        self.assertIn("one line, no indentation", flat_serve)

    def test_ut_cli_19_06_attachment_uid_errors_are_compact(self) -> None:
        """UT-CLI-19.06 (AC-108, AC-109): ``--compact`` also formats the attachment uid errors."""
        cases = (
            ("not-a-uid", "E_USAGE"),
            ("unknown_driver:1", "E_DRIVER_UNKNOWN"),
        )
        for uid, expected in cases:
            with self.subTest(uid=uid, compact=True):
                code, stdout, stderr = self.run_cli(
                    ["--compact", "attachment", "--index", "1", uid]
                )
                self.assertEqual(code, 2, stderr)
                payload = self.one_line(stdout)
                self.assertIs(payload["ok"], False)
                self.assertEqual(payload["command"], "attachment")
                self.assertEqual(payload["error"]["code"], expected)
                self.assertIn(expected, stderr)
            with self.subTest(uid=uid, compact=False):
                code, stdout, stderr = self.run_cli(
                    ["attachment", "--index", "1", uid]
                )
                self.assertEqual(code, 2, stderr)
                payload = self.json_object(stdout)
                self.assertIs(payload["ok"], False)
                self.assertEqual(payload["error"]["code"], expected)


# --------------------------------------------------------------------------- #
# UT-CLI-20 — ``--max-bytes``: range, validation order and help
# --------------------------------------------------------------------------- #


_MAX_BYTES_HELP = (
    "maximum UTF-8 byte size of the JSON response (4096 to 10000000); cuts at a "
    "complete item and indicates how to continue"
)


class MaxBytesValidationTests(_CliTestCase):
    def run_absent_home(self, argv, *, backend=None):
        """Run with a home that does not exist yet, so pre-validation is visible."""
        missing = self.fx.root / "absent-home"
        self.assertFalse(missing.exists())
        code, stdout, stderr = self.run_cli(
            argv, home=missing, backend=backend
        )
        return code, stdout, stderr, missing

    def error_payload(self, stdout: str) -> dict:
        parsed = json.loads(stdout)
        self.assertIs(parsed.get("ok"), False)
        return parsed

    def test_ut_cli_20_01_range_errors_are_early_and_literal(self) -> None:
        """UT-CLI-20.01: out-of-range values are ``E_USAGE`` before the home exists."""
        for command in ("search", "new"):
            for value in ("4095", "10000001", "0", "-1"):
                with self.subTest(command=command, value=value):
                    argv = (
                        ["search", "--since", "1y", "--max-bytes", value]
                        if command == "search"
                        else [command, "--max-bytes", value]
                    )
                    code, stdout, _stderr, missing = self.run_absent_home(argv)
                    self.assertEqual(code, 2, stdout)
                    payload = self.error_payload(stdout)
                    self.assertEqual(payload["error"]["code"], "E_USAGE")
                    self.assertEqual(
                        payload["error"]["message"],
                        f"invalid --max-bytes {value}: expected 4096 to 10000000",
                    )
                    self.assertEqual(
                        payload["error"]["hint"],
                        "use --max-bytes between 4096 and 10000000 bytes",
                    )
                    self.assertFalse(missing.exists())
        for value in ("4095", "10000001", "0", "-1"):
            with self.subTest(command="show", value=value):
                code, stdout, _stderr, missing = self.run_absent_home(
                    ["show", "--max-bytes", value, "apple_mail:83143"]
                )
                self.assertEqual(code, 2, stdout)
                self.assertEqual(
                    self.error_payload(stdout)["error"]["code"], "E_USAGE"
                )
                self.assertFalse(missing.exists())
        with self.subTest(value="abc"):
            for command in ("search", "new"):
                code, stdout, _stderr = self.run_cli([command, "--max-bytes", "abc"])
                self.assertEqual(code, 2, stdout)
                payload = self.error_payload(stdout)
                self.assertEqual(payload["error"]["code"], "E_USAGE")
                self.assertIn("--max-bytes", payload["error"]["message"])
        code, stdout, _stderr, missing = self.run_absent_home(
            ["search", "--since", "1y", "--count", "--max-bytes", "4096"]
        )
        self.assertEqual(code, 2, stdout)
        payload = self.error_payload(stdout)
        self.assertEqual(
            payload["error"]["message"],
            "--count cannot be combined with --fields, --group-by, --limit or "
            "--max-bytes",
        )
        self.assertEqual(
            payload["error"]["hint"],
            "use --count alone, or drop it to list the messages",
        )
        self.assertFalse(missing.exists())

    def test_ut_cli_20_01_inclusive_bounds_pass_the_pre_validation(self) -> None:
        """UT-CLI-20.01: 4096 and 10000000 are accepted and the command runs."""
        code, stdout, stderr = self.run_cli(["search", "--since", "1y", "--max-bytes", "4096"])
        self.assertEqual(code, 0, f"{stdout} {stderr}")
        self.assertIs(self.json_object(stdout)["ok"], True)
        code, stdout, stderr = self.run_cli(["new", "--max-bytes", "10000000"])
        self.assertEqual(code, 0, f"{stdout} {stderr}")

    def test_ut_cli_20_02_validation_order_stops_at_the_first_error(self) -> None:
        """UT-CLI-20.02: the pre-validation order of RF-94 is followed."""
        cases = (
            (
                ["search", "--since", "1y", "--count", "--max-bytes", "100"],
                "--count cannot be combined",
            ),
            (
                ["show", "--fields", "bogus", "--max-bytes", "100", "A"],
                "--fields",
            ),
            (
                ["show", "--max-bytes", "100", "bad_uid"],
                "invalid --max-bytes 100",
            ),
            (
                ["search", "--since", "1y", "--group-by", "from", "--limit", "99", "--max-bytes", "100"],
                "--limit 99 with --group-by",
            ),
        )
        for argv, expected in cases:
            with self.subTest(argv=argv):
                code, stdout, _stderr, missing = self.run_absent_home(argv)
                self.assertEqual(code, 2, stdout)
                payload = self.error_payload(stdout)
                self.assertEqual(payload["error"]["code"], "E_USAGE")
                self.assertIn(expected, payload["error"]["message"])
                self.assertFalse(missing.exists())

    def test_ut_cli_20_03_other_commands_reject_the_option(self) -> None:
        """UT-CLI-20.03: ``mailboxes``, ``attachment`` and ``doctor`` reject it."""
        for argv in (
            ["mailboxes", "--max-bytes", "4096"],
            ["attachment", "apple_mail:83143", "--all", "--max-bytes", "4096"],
            ["doctor", "--max-bytes", "4096"],
        ):
            with self.subTest(argv=argv):
                code, stdout, stderr = self.run_cli(argv)
                self.assertEqual(code, 2, f"{stdout} {stderr}")
                self.assertIn("--max-bytes", stderr)

    def test_ut_cli_20_05_option_between_uids_keeps_the_uid_order(self) -> None:
        """UT-CLI-20.05: ``--max-bytes`` between uids consumes its value and keeps the order."""
        write_config(self.fx.home, DEFAULT_CONFIG)
        first = prefixed_uid(2714)
        second = prefixed_uid(83143)
        code, stdout, stderr = self.run_cli(
            ["show", first, "--max-bytes", "10000000", "--fields", "headers", second]
        )
        self.assertEqual(code, 0, stdout + stderr)
        payload = self.json_object(stdout)
        self.assertEqual(
            [message["uid"] for message in payload["messages"]], [first, second]
        )
        self.assertEqual(payload["failed"], [])
        self.assertEqual(payload["not_delivered"], [])

    def test_ut_cli_20_04_help_shows_the_literal_text(self) -> None:
        """UT-CLI-20.04: the three help texts carry the option text."""
        expected = " ".join(_MAX_BYTES_HELP.split())
        for command in ("search", "new", "show"):
            with self.subTest(command=command):
                code, stdout, _stderr = self.run_cli([command, "--help"])
                self.assertEqual(code, 0, stdout)
                help_text = " ".join(stdout.split())
                self.assertIn(expected, help_text)
                self.assertIn("--max-bytes N", help_text)
        _code, search_help, _stderr = self.run_cli(["search", "--help"])
        self.assertNotIn(
            "it cannot be combined with --fields, --group-by or --limit",
            " ".join(search_help.split()),
        )
