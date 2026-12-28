"""``mailquery init``: guided setup, safe re-execution and closing hints.

Covers the TEST-CATALOG groups UT-CLI-25 (environment checks, account
selection, advanced options, safe writes and plugin tolerance; AC-156, AC-157,
AC-158 and RF-106) and UT-CLI-26 (closing hints and the ``init`` help; AC-159
and AC-160). Every run uses the synthetic Apple Mail fixture, a temporary home
and synthetic stdin/stdout; the real ``~/Library/Mail`` and ``~/.mailquery``
are never read or written, and no test uses the network.
"""

from __future__ import annotations

import contextlib
import io
import os
import stat
import sys
import unittest
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import init_wizard
from mailquery.errors import MailqueryError
from mailquery.plugins import PLUGIN_API, PluginError, Reason
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    CAPABILITIES,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
)
from tests.fixtures.make_fixtures import (
    GMAIL_LABEL,
    ICLOUD_LABEL,
    LOCAL_LABEL,
    build_store,
    write_config,
)
from tests.fixtures.plugin_harness import apple_mail_entry

FORBIDDEN_HELP_TERMS = ("preflight", "standard library only", "solo biblioteca estándar")
ICLOUD_KEY = f"apple_mail:{ICLOUD_LABEL}"
GMAIL_KEY = f"apple_mail:{GMAIL_LABEL}"
LOCAL_KEY = f"apple_mail:{LOCAL_LABEL}"

EXISTING_CONFIG = f"""\
[commands]
url_display = "keep"

[commands.search]
max_age = "6mo"

[commands.attachments]
enabled = true

[commands.mcp]
max_bytes = 60000

[runtime.logging]
level = "debug"

[scope."apple_mail:{ICLOUD_LABEL}"]
mailbox_list = ["Facturas", "Archivo"]
"""


class _TTY(io.StringIO):
    """Synthetic interactive stdin: ``isatty`` is true."""

    def isatty(self) -> bool:
        return True


class _SequenceBackend:
    """Native double whose ``doctor_checks`` follow a fixed sequence."""

    driver = "apple_mail"
    labels_available = True

    def __init__(self, results: list[list[dict]]) -> None:
        self.results = list(results)
        self.calls: list[str] = []

    def doctor_checks(self) -> list[dict]:
        self.calls.append("doctor_checks")
        if len(self.results) > 1:
            return self.results.pop(0)
        return list(self.results[0])

    def accounts(self) -> list[dict]:
        self.calls.append("accounts")
        return [{"uuid": "fake-inbox", "label": ICLOUD_LABEL, "email": None, "local": False}]

    def mailboxes(self) -> list[dict]:
        self.calls.append("mailboxes")
        return [
            {
                "id": "fake-inbox-id",
                "account_uuid": "fake-inbox",
                "name": "INBOX",
                "path": "INBOX",
                "url": "fake://fake-inbox/INBOX",
                "is_inbox": True,
                "is_aggregate": False,
                "total": 1,
                "unread": 0,
            }
        ]

    def close(self) -> None:
        self.calls.append("close")


def _backend_entry(backend: object) -> FakeEntryPoint:
    """Entry point that hands back a native test double on every open."""
    driver = str(getattr(backend, "driver", "apple_mail"))
    if isinstance(backend, type):
        return FakeEntryPoint(driver, plugin=backend)
    capabilities = dict(CAPABILITIES)

    def factory(context: object = None) -> object:
        return backend

    factory.driver = driver
    factory.plugin_api = PLUGIN_API
    factory.capabilities = capabilities
    factory.native_order = capabilities["native_order"]
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint(driver, plugin=factory)


class _OutlookMixedPlugin(FakePluginBackend):
    """Outlook double: one selectable account and two excluded stores."""

    driver = "outlook"
    ACCOUNTS = [
        {
            "uuid": "uuid-primary",
            "label": "Exchange (user@example.com)",
            "email": "user@example.com",
            "local": False,
        },
        {
            "uuid": "uuid-pub",
            "label": "Public Folders (Public Folders - user@example.com)",
            "email": None,
            "local": False,
            "excluded_reason": "public_folders",
        },
        {
            "uuid": "uuid-archive",
            "label": "Exchange shared (Online Archive - user@example.com)",
            "email": None,
            "local": False,
            "excluded_reason": "shared_mailbox",
        },
    ]
    MAILBOXES = [
        {
            "id": "mbx-1",
            "account_uuid": "uuid-primary",
            "name": "INBOX",
            "path": "INBOX",
            "url": "outlook://uuid-primary/INBOX",
            "is_inbox": True,
            "is_aggregate": False,
            "total": 1,
            "unread": 0,
        }
    ]

    def __init__(self, context=None):
        super().__init__(context, accounts=self.ACCOUNTS, mailboxes=self.MAILBOXES)
        if context is not None:
            context.emit_warning(
                "W_STORE_EXCLUDED",
                "Public Folders (Public Folders - user@example.com) is excluded: public_folders",
            )
            context.emit_warning(
                "W_STORE_EXCLUDED",
                "Exchange shared (Online Archive - user@example.com) is excluded: shared_mailbox",
            )


PASSING_CHECKS = [{"name": "store", "ok": True, "detail": "ok"}]
FAILING_CHECKS = [{"name": "store", "ok": False, "detail": "permission denied"}]


class _InitCase(unittest.TestCase):
    """One synthetic Apple Mail store and a temporary application home."""

    def setUp(self) -> None:
        self.addCleanup(cli_mod.close_logging_handlers)
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.home = self.fx.home
        self.config_path = self.home / "config.toml"
        self.env_home = self.fx.root / "env-home"
        self.env_home.mkdir(parents=True, exist_ok=True)

    # -- helpers ------------------------------------------------------------ #

    def _entries(
        self, backend: object | None = None, plugin: object | None = None
    ) -> list[FakeEntryPoint]:
        points = [apple_mail_entry(self.fx) if backend is None else _backend_entry(backend)]
        if plugin is not None:
            points.append(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        return points

    def run_cli(
        self,
        *argv: str,
        backend: object | None = None,
        plugin: object | None = None,
    ) -> tuple[int, str, str]:
        registry = cli_mod.BackendRegistry(entry_points=self._entries(backend, plugin))
        out, err = io.StringIO(), io.StringIO()
        env = {"HOME": str(self.env_home), "USERPROFILE": str(self.env_home)}
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            mock.patch.object(sys, "stdin", io.StringIO("")),
            mock.patch.dict(os.environ, env),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli_mod.main(list(argv), home=self.home)
        return code, out.getvalue(), err.getvalue()

    def run_wizard(
        self,
        argv: list[str],
        stdin_text: str,
        *,
        backend: object | None = None,
        plugin: object | None = None,
    ) -> tuple[int, str]:
        args = cli_mod.build_parser().parse_args(list(argv))
        out = io.StringIO()
        stdin = _TTY(stdin_text)
        registry = cli_mod.BackendRegistry(
            entry_points=self._entries(backend, plugin)
        )
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = init_wizard.run_init(
                args,
                self.home,
                registry=registry,
                compact=False,
                stdin=stdin,
                stdout=out,
            )
        return code, out.getvalue()

    def mode(self, path) -> int:
        return stat.S_IMODE(path.stat().st_mode)

    def backups(self) -> list:
        return sorted(self.home.glob("config.toml.bak-*"))


# --------------------------------------------------------------------------- #
# UT-CLI-25 — guided setup and safe re-execution
# --------------------------------------------------------------------------- #


class FirstRunTests(_InitCase):
    """UT-CLI-25.01 and UT-CLI-25.02: first run and dry run."""

    def test_ut_cli_25_01_first_run_creates_config_without_touching_store(self) -> None:
        """UT-CLI-25.01: --yes --account writes config.toml and verifies."""
        store_before = self.fx.envelope_index.stat().st_mtime_ns
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY
        )
        self.assertEqual((code, stderr), (0, ""))
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ICLOUD_KEY}"]', text)
        self.assertNotIn("mailbox_list", text)
        if sys.platform != "win32":
            self.assertEqual(self.mode(self.config_path), 0o600)
        self.assertEqual(self.fx.envelope_index.stat().st_mtime_ns, store_before)
        self.assertIn("Environment checks passed.", stdout)
        self.assertIn("Verification passed: doctor checks are ok.", stdout)
        self.assertFalse((self.home / "graph.toml").exists())

    def test_ut_cli_25_02_dry_run_prints_content_and_writes_nothing(self) -> None:
        """UT-CLI-25.02: --dry-run shows the full proposed file."""
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY, "--dry-run"
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertFalse(self.config_path.exists())
        self.assertIn(f'[scope."{ICLOUD_KEY}"]', stdout)
        self.assertNotIn("mailbox_list", stdout)
        self.assertNotIn("Created ", stdout)


class NonInteractiveTests(_InitCase):
    """UT-CLI-25.03: TTY and non-interactive validation."""

    def test_ut_cli_25_03_without_tty_requires_yes_and_account(self) -> None:
        """UT-CLI-25.03: no TTY and no flags fail with E_USAGE (exit 2)."""
        code, stdout, stderr = self.run_cli("init")
        self.assertEqual(code, 2)
        self.assertIn("E_USAGE", stdout)
        self.assertIn("--yes", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_03_yes_without_account_fails(self) -> None:
        """UT-CLI-25.03: --yes alone fails with E_USAGE (exit 2)."""
        code, stdout, stderr = self.run_cli("init", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("E_USAGE", stdout)
        self.assertFalse(self.config_path.exists())


class EnvironmentCheckTests(_InitCase):
    """UT-CLI-25.04: failed environment checks and interactive retry."""

    def test_ut_cli_25_04_failed_checks_abort_without_writing(self) -> None:
        """UT-CLI-25.04: a failing check in non-interactive mode writes nothing."""
        backend = _SequenceBackend([FAILING_CHECKS])
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY, backend=backend
        )
        self.assertEqual(code, 3)
        self.assertIn("E_PERMISSION", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_04_interactive_retry_continues_after_pass(self) -> None:
        """UT-CLI-25.04: the user retries and the second attempt passes."""
        backend = _SequenceBackend([FAILING_CHECKS, PASSING_CHECKS])
        code, stdout = self.run_wizard(
            ["init", "--account", ICLOUD_KEY],
            "y\ny\n",
            backend=backend,
        )
        self.assertEqual(code, 0)
        self.assertIn("Environment checks failed:", stdout)
        self.assertIn("Environment checks passed.", stdout)
        self.assertTrue(self.config_path.exists())

    def test_ut_cli_25_04_interactive_decline_aborts(self) -> None:
        """UT-CLI-25.04: the user declines the retry and nothing is written."""
        backend = _SequenceBackend([FAILING_CHECKS])
        with self.assertRaises(MailqueryError) as caught:
            self.run_wizard(
                ["init", "--account", ICLOUD_KEY], "n\n", backend=backend
            )
        self.assertEqual(caught.exception.code, "E_PERMISSION")
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_04_failed_verification_is_reported(self) -> None:
        """UT-CLI-25.04: a failing check after the write is reported."""
        backend = _SequenceBackend([PASSING_CHECKS, FAILING_CHECKS])
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY, backend=backend
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("Verification found failing checks:", stdout)
        self.assertTrue(self.config_path.exists())


class ReExecutionTests(_InitCase):
    """UT-CLI-25.05 and UT-CLI-25.07: preservation, diff, no change and backup."""

    def test_ut_cli_25_05_reexecution_preserves_sections_and_shows_diff(self) -> None:
        """UT-CLI-25.05: adds an account and keeps tables, subtables and values."""
        write_config(self.home, EXISTING_CONFIG)
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", GMAIL_KEY
        )
        self.assertEqual((code, stderr), (0, ""))
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn('max_age = "6mo"', text)
        self.assertIn("enabled = true", text)
        self.assertIn('url_display = "keep"', text)
        self.assertIn("[commands.mcp]", text)
        self.assertIn("max_bytes = 60000", text)
        self.assertIn("[runtime.logging]", text)
        self.assertIn('level = "debug"', text)
        self.assertIn('mailbox_list = ["Facturas", "Archivo"]', text)
        self.assertIn(f'[scope."{GMAIL_KEY}"]', text)
        self.assertIn("--- ", stdout)
        self.assertIn("+++ ", stdout)

    def test_ut_cli_25_05_no_changes_keeps_the_file(self) -> None:
        """UT-CLI-25.05: an identical re-execution prints No changes."""
        write_config(self.home, EXISTING_CONFIG)
        first, _, _ = self.run_cli("init", "--yes", "--account", GMAIL_KEY)
        self.assertEqual(first, 0)
        before = self.config_path.read_bytes()
        mtime = self.config_path.stat().st_mtime_ns
        backups = self.backups()
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", GMAIL_KEY
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("No changes.", stdout)
        self.assertNotIn("Verification passed:", stdout)
        self.assertNotIn("Next steps:", stdout)
        self.assertEqual(self.config_path.read_bytes(), before)
        self.assertEqual(self.config_path.stat().st_mtime_ns, mtime)
        self.assertEqual(self.backups(), backups)

    def test_ut_cli_25_05_interactive_selection_preselects_declared(self) -> None:
        """UT-CLI-25.05: the declared account is marked and can be extended."""
        write_config(self.home, EXISTING_CONFIG)
        code, stdout = self.run_wizard(["init"], "1,2,3\ny\n")
        self.assertEqual(code, 0)
        self.assertIn("[*]", stdout)
        text = self.config_path.read_text(encoding="utf-8")
        for key in (ICLOUD_KEY, GMAIL_KEY, LOCAL_KEY):
            self.assertIn(f'[scope."{key}"]', text)
        self.assertIn('mailbox_list = ["Facturas", "Archivo"]', text)

    def test_ut_cli_25_07_reexecution_creates_0600_backup(self) -> None:
        """UT-CLI-25.07: a real change backs up the old file before writing."""
        write_config(self.home, EXISTING_CONFIG)
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", GMAIL_KEY
        )
        self.assertEqual((code, stderr), (0, ""))
        backups = self.backups()
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), EXISTING_CONFIG.encode("utf-8"))
        if sys.platform != "win32":
            self.assertEqual(self.mode(backups[0]), 0o600)
            self.assertEqual(self.mode(self.config_path), 0o600)
            self.assertEqual(self.mode(self.home), 0o700)
        self.assertIn("Backup:", stdout)


class AdvancedTests(_InitCase):
    """UT-CLI-25.06: --advanced values and invalid input rejection."""

    def test_ut_cli_25_06_advanced_updates_documented_keys(self) -> None:
        """UT-CLI-25.06: the three three-root paths are written and summarized."""
        code, stdout = self.run_wizard(
            ["init", "--account", ICLOUD_KEY, "--advanced"],
            "6mo\nfalse\nkeep\ny\n",
        )
        self.assertEqual(code, 0)
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn("[commands]", text)
        self.assertIn("[commands.search]", text)
        self.assertIn('max_age = "6mo"', text)
        self.assertIn("[commands.attachments]", text)
        self.assertIn("enabled = false", text)
        self.assertIn('url_display = "keep"', text)
        self.assertIn("commands.search.max_age = 6mo", stdout)
        self.assertIn("commands.attachments.enabled = False", stdout)
        self.assertIn("commands.url_display = keep", stdout)

    def test_ut_cli_25_06_advanced_rejects_invalid_value(self) -> None:
        """UT-CLI-25.06: an invalid value fails without writing."""
        with self.assertRaises(MailqueryError) as caught:
            self.run_wizard(
                ["init", "--account", ICLOUD_KEY, "--advanced"],
                "not-a-duration\n",
            )
        self.assertEqual(caught.exception.code, "E_CONFIG_INVALID")
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_06_advanced_empty_answers_keep_defaults(self) -> None:
        """UT-CLI-25.06: empty answers skip every advanced key."""
        code, stdout = self.run_wizard(
            ["init", "--account", ICLOUD_KEY, "--advanced"],
            "\n\n\ny\n",
        )
        self.assertEqual(code, 0)
        text = self.config_path.read_text(encoding="utf-8")
        self.assertNotIn("[commands]", text)
        self.assertNotIn("[commands.search]", text)
        self.assertNotIn("[commands.attachments]", text)
        self.assertNotIn("max_age", text)
        self.assertNotIn("enabled", text)
        self.assertNotIn("url_display", text)


class PluginTests(_InitCase):
    """UT-CLI-25.08: failed and healthy plugins."""

    def test_ut_cli_25_08_failed_plugin_shows_hint_and_continues(self) -> None:
        """UT-CLI-25.08: a failing accounts() is skipped with its hint."""
        plugin = FakePluginBackend(
            failures={
                "accounts": PluginError(
                    Reason.AUTH, hint="configure the graph credentials"
                )
            }
        )
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY, plugin=plugin
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn(f"Skipping plugin {PLUGIN_DRIVER}", stdout)
        self.assertIn("configure the graph credentials", stdout)
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ICLOUD_KEY}"]', text)
        self.assertNotIn(f"{PLUGIN_DRIVER}:", text)
        self.assertFalse((self.home / f"{PLUGIN_DRIVER}.toml").exists())

    def test_ut_cli_25_08_healthy_plugin_account_is_declared(self) -> None:
        """UT-CLI-25.08: a healthy plugin account can be selected."""
        plugin = FakePluginBackend()
        code, stdout = self.run_wizard(
            ["init", "--account", f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"],
            "y\n",
            plugin=plugin,
        )
        self.assertEqual(code, 0)
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn(f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]', text)
        self.assertNotIn("mailbox_list", text)

    def test_ut_cli_25_08_failed_plugin_without_hint_is_skipped(self) -> None:
        """UT-CLI-25.08: a failure without a hint still skips just that plugin."""
        plugin = FakePluginBackend(
            failures={"accounts": PluginError(Reason.NETWORK)}
        )
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY, plugin=plugin
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn(f"Skipping plugin {PLUGIN_DRIVER}", stdout)
        self.assertNotIn("Hint:", stdout)
        self.assertTrue(self.config_path.exists())

    def test_ut_cli_25_08_selecting_failed_plugin_account_fails(self) -> None:
        """UT-CLI-25.08: selecting an unavailable plugin account fails (exit 2)."""
        plugin = FakePluginBackend(
            failures={"accounts": PluginError(Reason.AUTH, hint="fix auth")}
        )
        code, stdout, stderr = self.run_cli(
            "init",
            "--yes",
            "--account",
            f"{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}",
            plugin=plugin,
        )
        self.assertEqual(code, 2)
        self.assertIn("E_CONFIG_ACCOUNT_UNKNOWN", stdout)
        self.assertFalse(self.config_path.exists())


class MissingInboxTests(_InitCase):
    """UT-CLI-25.09: selected account without INBOX."""

    def test_ut_cli_25_09_account_without_inbox_gets_folder_hint(self) -> None:
        """UT-CLI-25.09: the warning names the mailboxes and config commands."""
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", LOCAL_KEY
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("has no INBOX folder", stdout)
        self.assertIn('mailquery mailboxes --text --account "', stdout)
        self.assertIn('mailquery config add "', stdout)
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn(f'[scope."{LOCAL_KEY}"]', text)


class _BrokenMailboxesBackend(_SequenceBackend):
    """Native double whose folder listing fails."""

    def mailboxes(self) -> list[dict]:
        raise RuntimeError("folder listing is not available")


class _EmptyBackend(_SequenceBackend):
    """Native double that discovers no accounts."""

    def accounts(self) -> list[dict]:
        return []


class SelectionTests(_InitCase):
    """UT-CLI-25.03 and UT-CLI-25.05: selection, confirmation and account errors."""

    def test_ut_cli_25_03_interactive_empty_selection_fails(self) -> None:
        """UT-CLI-25.03: an empty interactive selection fails with E_USAGE."""
        with self.assertRaises(MailqueryError) as caught:
            self.run_wizard(["init"], "\n")
        self.assertEqual(caught.exception.code, "E_USAGE")
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_05_interactive_invalid_selection_fails(self) -> None:
        """UT-CLI-25.05: a non-numeric or out-of-range number is rejected."""
        for answer in ("x\n", "99\n"):
            with self.subTest(answer=answer):
                with self.assertRaises(MailqueryError) as caught:
                    self.run_wizard(["init"], answer)
                self.assertEqual(caught.exception.code, "E_USAGE")

    def test_ut_cli_25_05_confirmation_declined_writes_nothing(self) -> None:
        """UT-CLI-25.05: answering no leaves the disk untouched."""
        code, stdout = self.run_wizard(
            ["init", "--account", ICLOUD_KEY], "n\n"
        )
        self.assertEqual(code, 0)
        self.assertIn("Aborted; nothing was written.", stdout)
        self.assertNotIn("Verification passed:", stdout)
        self.assertNotIn("Next steps:", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_05_unknown_account_fails(self) -> None:
        """UT-CLI-25.05: an unknown --account fails with exit 2."""
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", "apple_mail:nobody@example.com"
        )
        self.assertEqual(code, 2)
        self.assertIn("E_CONFIG_ACCOUNT_UNKNOWN", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_03_no_discovered_accounts_fails(self) -> None:
        """UT-CLI-25.03: no discovered accounts is a usage error."""
        code, stdout, stderr = self.run_cli(
            "init",
            "--yes",
            "--account",
            ICLOUD_KEY,
            backend=_EmptyBackend([PASSING_CHECKS]),
        )
        self.assertEqual(code, 2)
        self.assertIn("E_USAGE", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_05_folder_listing_failure_does_not_block_write(self) -> None:
        """UT-CLI-25.05: an unknown folder set does not block the write."""
        backend = _BrokenMailboxesBackend([PASSING_CHECKS])
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY, backend=backend
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertNotIn("has no INBOX folder", stdout)
        self.assertTrue(self.config_path.exists())


# --------------------------------------------------------------------------- #
# UT-CLI-26 — closing hints and help
# --------------------------------------------------------------------------- #


class ClosingTests(_InitCase):
    """UT-CLI-26.01: folders, MCP and skill next steps."""

    def test_ut_cli_26_01_closing_blocks_include_commands_and_prompts(self) -> None:
        """UT-CLI-26.01: each optional block pairs its command with its prompt."""
        code, stdout, stderr = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("Next steps:", stdout)
        self.assertIn('mailquery mailboxes --text --account "', stdout)
        self.assertIn('mailquery config add "', stdout)
        mcp_command = stdout.index("mailquery mcp install")
        mcp_prompt = stdout.index("Register the `mailquery` stdio MCP server")
        skill_command = stdout.index("mailquery skill install")
        skill_prompt = stdout.index("Run `mailquery skill install --print`")
        self.assertLess(mcp_command, mcp_prompt)
        self.assertLess(mcp_prompt, skill_command)
        self.assertLess(skill_command, skill_prompt)


class HelpTests(_InitCase):
    """UT-CLI-26.02: the init help follows the plain sectioned format."""

    def test_ut_cli_26_02_init_help_is_plain_and_sectioned(self) -> None:
        """UT-CLI-26.02: exit 0, Options/Examples/Notes and no forbidden terms."""
        code, stdout, stderr = self.run_cli("init", "--help")
        self.assertEqual((code, stderr), (0, ""))
        for section in ("Options:", "Examples:", "Notes:"):
            self.assertIn(section, stdout)
        self.assertNotIn("\x1b[", stdout)
        for term in FORBIDDEN_HELP_TERMS:
            self.assertNotIn(term, stdout.casefold())
        self.assertIn("no external runtime dependencies", stdout)
        self.assertIn("commands.search.max_age", stdout)
        self.assertIn("commands.attachments.enabled", stdout)
        self.assertIn("commands.url_display", stdout)
        for line in stdout.splitlines():
            self.assertLessEqual(len(line), 100, f"line is too long: {line!r}")

    def test_ut_cli_25_04_client_not_running_maps_exit_6(self) -> None:
        """UT-CLI-25.04: E_CLIENT_NOT_RUNNING detail keeps exit 6 (RF-106)."""
        checks = [{"name": "outlook", "ok": False, "detail": "E_CLIENT_NOT_RUNNING: closed"}]
        code, stdout, _ = self.run_cli(
            "init", "--yes", "--account", ICLOUD_KEY,
            backend=_SequenceBackend([checks]),
        )
        self.assertEqual(code, 6)
        self.assertIn("E_CLIENT_NOT_RUNNING", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_04_macos_option_opens_system_settings(self) -> None:
        """UT-CLI-25.04: on macOS, typing o opens System Settings and retries."""
        backend = _SequenceBackend([FAILING_CHECKS, PASSING_CHECKS])
        with mock.patch.object(init_wizard.sys, "platform", "darwin"), mock.patch.object(
            init_wizard.subprocess, "run"
        ) as run_mock:
            code, stdout = self.run_wizard(
                ["init", "--account", ICLOUD_KEY],
                "o\n\ny\n",
                backend=backend,
            )
        self.assertEqual(code, 0)
        self.assertIn("o to open System Settings", stdout)
        run_mock.assert_called_once()
        cmd = run_mock.call_args.args[0]
        self.assertEqual(cmd[0], "open")
        self.assertIn("x-apple.systempreferences:", cmd[1])
        self.assertTrue(self.config_path.exists())

    def test_ut_cli_25_05_unknown_driver_prefix_fails_with_driver_unknown(self) -> None:
        """UT-CLI-25.05: an unknown <driver>: prefix fails with E_DRIVER_UNKNOWN."""
        code, stdout, _ = self.run_cli("init", "--yes", "--account", "unknown_drv:foo")
        self.assertEqual(code, 2)
        self.assertIn("E_DRIVER_UNKNOWN", stdout)
        self.assertFalse(self.config_path.exists())

    def test_ut_cli_25_05_excluded_stores_are_not_selectable(self) -> None:
        """UT-CLI-25.05: excluded stores are skipped and reported through warnings (RF-106)."""
        code, stdout = self.run_wizard(["init"], "1\ny\n", backend=_OutlookMixedPlugin)
        self.assertEqual(code, 0)
        self.assertIn("W_STORE_EXCLUDED", stdout)
        self.assertIn("public_folders", stdout)
        self.assertIn("shared_mailbox", stdout)
        self.assertNotIn("Excluded stores", stdout)
        self.assertIn("1. Exchange (user@example.com) (outlook)", stdout)
        self.assertNotIn("  [ ] 2.", stdout)
        text = self.config_path.read_text(encoding="utf-8")
        self.assertIn('[scope."outlook:Exchange (user@example.com)"]', text)
        self.assertNotIn("Public Folders", text)
        self.assertNotIn("Online Archive", text)


if __name__ == "__main__":
    unittest.main()
