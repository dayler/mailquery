"""``mailquery config`` subcommands, safe writes and help format.

Covers the TEST-CATALOG group UT-CFG-10 (path, list, get, set, add and remove;
AC-153, AC-154, AC-155 and RF-105) and UT-CLI-24 (the config helps; AC-160).
Every run uses the synthetic Apple Mail fixture and a temporary home; the real
``~/Library/Mail`` and ``~/.mailquery`` are never read or written.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import stat
import unittest
from unittest import mock

from mailquery import cli as cli_mod
from tests.fixtures.make_fixtures import (
    GMAIL_LABEL,
    ICLOUD_LABEL,
    DEFAULT_CONFIG,
    build_store,
    write_config,
)

FORBIDDEN_HELP_TERMS = ("preflight", "standard library only", "solo biblioteca estándar")


class _ConfigCase(unittest.TestCase):
    """One synthetic Apple Mail store and a temporary application home."""

    def setUp(self) -> None:
        self.addCleanup(cli_mod._close_logging_handlers)
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.home = self.fx.home
        self.config_path = self.home / "config.toml"

    def _run(self, *argv: str, backend: object | None = None):
        env = {
            "HOME": str(self.fx.root / "env-home"),
            "USERPROFILE": str(self.fx.root / "env-home"),
        }
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli_mod.main(
                list(argv),
                home=self.home,
                mail_root=self.fx.mail_root,
                accounts_db=self.fx.accounts_db,
                backend=backend,
            )
        return code, out.getvalue(), err.getvalue()

    def run_json(self, *argv: str) -> dict:
        code, stdout, stderr = self._run(*argv)
        self.assertEqual(code, 0, f"{argv}: {stdout} {stderr}")
        payload = json.loads(stdout)
        self.assertIs(payload.get("ok"), True)
        return payload

    def run_error(self, *argv: str, code: str) -> dict:
        actual, stdout, stderr = self._run(*argv)
        self.assertEqual(actual, 2, f"{argv}: {stdout} {stderr}")
        payload = json.loads(stdout)
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["error"]["code"], code)
        return payload

    def run_text(self, *argv: str) -> str:
        code, stdout, stderr = self._run(*argv)
        self.assertEqual(code, 0, f"{argv}: {stdout} {stderr}")
        self.assertFalse(stdout.lstrip().startswith("{"), stdout)
        return stdout

    def options(self, payload: dict) -> dict[str, dict]:
        return {option["key"]: option for option in payload["options"]}


# --------------------------------------------------------------------------- #
# UT-CFG-10 — path, list, get, set, add, remove
# --------------------------------------------------------------------------- #


class PathTests(_ConfigCase):
    """UT-CFG-10.01: the path and whether the file exists."""

    def test_ut_cfg_10_01_path_reports_route_and_existence(self) -> None:
        """UT-CFG-10.01: prints the config path and its presence."""
        write_config(self.home, DEFAULT_CONFIG)
        text = self.run_text("config", "path")
        lines = text.splitlines()
        self.assertEqual(lines[0], str(self.config_path))
        self.assertEqual(lines[1], "exists")
        self.config_path.unlink()
        text = self.run_text("config", "path")
        self.assertEqual(text.splitlines()[1], "does not exist")


class ListTests(_ConfigCase):
    """UT-CFG-10.02: declared accounts and effective options."""

    def test_ut_cfg_10_02_list_text_and_json(self) -> None:
        """UT-CFG-10.02: text, JSON and compact JSON show accounts and defaults."""
        write_config(
            self.home,
            f'[commands.search]\nmax_age = "3mo"\n\n[scope."{ICLOUD_LABEL}"]\n'
            'mailbox_list = ["Facturas"]\n',
        )
        text = self.run_text("config", "list")
        self.assertIn("Accounts:", text)
        self.assertIn("Options:", text)
        self.assertIn(ICLOUD_LABEL, text)
        self.assertIn("mailbox_list: Facturas", text)
        self.assertIn("commands.search.max_age = 3mo (set)", text)
        self.assertIn("commands.attachments.enabled = true (default)", text)

        payload = self.run_json("config", "list", "--json")
        self.assertEqual(payload["accounts"][0]["key"], ICLOUD_LABEL)
        self.assertEqual(payload["accounts"][0]["mailbox_list"], ["Facturas"])
        options = self.options(payload)
        self.assertEqual(len(options), 19)
        self.assertEqual(options["commands.search.max_age"]["value"], "3mo")
        self.assertIs(options["commands.search.max_age"]["is_default"], False)
        self.assertEqual(options["runtime.logging.level"]["value"], "info")
        self.assertIs(options["runtime.logging.level"]["is_default"], True)
        self.assertEqual(options["runtime.lock.retries"]["value"], 5)
        self.assertEqual(options["commands.mcp.max_bytes"]["value"], 40000)

        code, stdout, stderr = self._run("--compact", "config", "list", "--json")
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(len(stdout.splitlines()), 1)

        write_config(self.home, "")
        self.assertIn("  (none)\n", self.run_text("config", "list"))


class GetTests(_ConfigCase):
    """UT-CFG-10.03: effective values as text and JSON."""

    def test_ut_cfg_10_03_get_effective_values(self) -> None:
        """UT-CFG-10.03: documented keys return their effective values."""
        write_config(self.home, DEFAULT_CONFIG)
        cases = {
            "commands.search.max_age": "1y",
            "commands.attachments.enabled": True,
            "commands.url_display": "neutralize",
            "commands.mcp.max_bytes": 40000,
            "runtime.logging.level": "info",
            "runtime.lock.retries": 5,
        }
        for key, expected in cases.items():
            with self.subTest(key=key):
                payload = self.run_json("config", "get", key, "--json")
                self.assertEqual(payload["key"], key)
                self.assertEqual(payload["value"], expected)
        self.assertEqual(
            self.run_text("config", "get", "commands.search.max_age"),
            "commands.search.max_age = 1y\n",
        )


class InvalidKeyTests(_ConfigCase):
    """UT-CFG-10.04: unknown and legacy keys fail without writing."""

    def test_ut_cfg_10_04_unknown_key_get_and_set(self) -> None:
        """UT-CFG-10.04: ``E_CONFIG_INVALID`` exit 2, file unchanged."""
        write_config(self.home, DEFAULT_CONFIG)
        before = self.config_path.read_bytes()
        self.run_error("config", "get", "commands.search.unknown", code="E_CONFIG_INVALID")
        self.run_error("config", "set", "commands.search.unknown", "1", code="E_CONFIG_INVALID")
        self.assertEqual(self.config_path.read_bytes(), before)
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])

    def test_ut_cfg_10_04b_legacy_keys_fail_with_migration_hint(self) -> None:
        """UT-CFG-10.04: former two-segment keys name their current path."""
        write_config(self.home, DEFAULT_CONFIG)
        before = self.config_path.read_bytes()
        cases = {
            "search.max_age": "commands.search.max_age",
            "content.url_display": "commands.url_display",
            "logging.level": "runtime.logging.level",
        }
        for key, target in cases.items():
            with self.subTest(key=key):
                payload = self.run_error("config", "get", key, code="E_CONFIG_INVALID")
                self.assertIn(target, payload["error"]["hint"])
                self.run_error(
                    "config", "set", key, "1", code="E_CONFIG_INVALID"
                )
        self.assertEqual(self.config_path.read_bytes(), before)
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])


class SetTests(_ConfigCase):
    """UT-CFG-10.05: valid writes and rejected types or ranges."""

    def test_ut_cfg_10_05_set_valid_and_invalid(self) -> None:
        """UT-CFG-10.05: valid value is written; invalid type or range exits 2."""
        write_config(self.home, DEFAULT_CONFIG)
        self.run_text("config", "set", "commands.search.max_age", "3mo")
        content = self.config_path.read_text(encoding="utf-8")
        self.assertIn("[commands.search]", content)
        self.assertIn('max_age = "3mo"', content)
        self.assertEqual(
            self.run_text("config", "set", "commands.search.max_age", "3mo"), "No changes.\n"
        )

        self.run_text("config", "set", "commands.mcp.max_bytes", "50000")
        self.assertIn("max_bytes = 50000", self.config_path.read_text(encoding="utf-8"))
        self.run_text("config", "set", "commands.url_display", "keep")
        self.assertIn(
            'url_display = "keep"', self.config_path.read_text(encoding="utf-8")
        )

        before = self.config_path.read_bytes()
        self.run_error(
            "config", "set", "commands.search.default_limit", "0", code="E_CONFIG_INVALID"
        )
        self.run_error(
            "config", "set", "commands.attachments.enabled", "maybe",
            code="E_CONFIG_INVALID",
        )
        self.run_error(
            "config", "set", "commands.attachments.max_file_size_mb", "500",
            code="E_CONFIG_INVALID",
        )
        self.run_error(
            "config", "set", "commands.mcp.max_bytes", "4095", code="E_CONFIG_INVALID"
        )
        self.assertEqual(self.config_path.read_bytes(), before)
        self.assertTrue(list(self.home.glob("config.toml.bak-*")))
        write_config(self.home, "commands.search = 1\n")
        self.run_error(
            "config", "set", "commands.search.max_age", "3mo", code="E_CONFIG_INVALID"
        )


class AddAccountTests(_ConfigCase):
    """UT-CFG-10.06: declare an account without folders."""

    def test_ut_cfg_10_06_add_account_is_idempotent(self) -> None:
        """UT-CFG-10.06: declares the block without ``mailbox_list`` and repeats cleanly."""
        self.run_text("config", "add", ICLOUD_LABEL)
        content = self.config_path.read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ICLOUD_LABEL}"]', content)
        self.assertNotIn("mailbox_list", content)
        self.assertEqual(self.run_text("config", "add", ICLOUD_LABEL), "No changes.\n")
        self.assertEqual(
            self.run_text("config", "add", f"apple_mail:{ICLOUD_LABEL}"), "No changes.\n"
        )
        self.run_error("config", "add", "unknown_driver:Work", code="E_DRIVER_UNKNOWN")
        self.run_error("config", "add", "apple_mail:", code="E_CONFIG_INVALID")
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])
        self.assertFalse((self.home / "apple_mail.toml").exists())

        write_config(self.home, "scope = 1\n")
        self.run_error("config", "add", ICLOUD_LABEL, code="E_CONFIG_INVALID")
        write_config(self.home, f'[scope]\n"{ICLOUD_LABEL}" = 1\n')
        self.run_error("config", "add", ICLOUD_LABEL, code="E_CONFIG_INVALID")


class AddFolderTests(_ConfigCase):
    """UT-CFG-10.07: account and folder validation with case-insensitive dedup."""

    def test_ut_cfg_10_07_add_folders_validates_and_deduplicates(self) -> None:
        """UT-CFG-10.07: valid folders are added once; invalid ones fail."""
        self.run_text("config", "add", ICLOUD_LABEL, "Facturas")
        content = self.config_path.read_text(encoding="utf-8")
        self.assertIn('mailbox_list = ["Facturas"]', content)
        self.assertEqual(self.run_text("config", "add", ICLOUD_LABEL, "facturas"), "No changes.\n")
        self.run_text("config", "add", ICLOUD_LABEL, "Archivo")
        content = self.config_path.read_text(encoding="utf-8")
        self.assertIn('mailbox_list = ["Facturas", "Archivo"]', content)

        before = self.config_path.read_bytes()
        self.run_error("config", "add", ICLOUD_LABEL, "No Such Folder", code="E_MAILBOX_NOT_FOUND")
        self.run_error("config", "add", "No Such Account", code="E_CONFIG_ACCOUNT_UNKNOWN")
        self.assertEqual(self.config_path.read_bytes(), before)

        self.run_text("config", "add", f"apple_mail:{GMAIL_LABEL}", "Important")
        self.assertIn(f'[scope."apple_mail:{GMAIL_LABEL}"]', self.config_path.read_text(encoding="utf-8"))


class RemoveFolderTests(_ConfigCase):
    """UT-CFG-10.08: remove folders and keep the account."""

    def test_ut_cfg_10_08_remove_folders_and_last_key(self) -> None:
        """UT-CFG-10.08: removes a folder; the last one drops ``mailbox_list``."""
        write_config(self.home, DEFAULT_CONFIG)
        self.run_text("config", "remove", ICLOUD_LABEL, "facturas")
        content = self.config_path.read_text(encoding="utf-8")
        self.assertIn('mailbox_list = ["Archivo"]', content)
        self.run_text("config", "remove", ICLOUD_LABEL, "Archivo")
        content = self.config_path.read_text(encoding="utf-8")
        self.assertIn(f'[scope."{ICLOUD_LABEL}"]', content)
        self.assertNotIn("mailbox_list", content)


class RemoveAccountTests(_ConfigCase):
    """UT-CFG-10.09: remove a whole account block."""

    def test_ut_cfg_10_09_remove_account_block(self) -> None:
        """UT-CFG-10.09: the account block disappears."""
        write_config(self.home, DEFAULT_CONFIG)
        self.run_text("config", "remove", GMAIL_LABEL)
        content = self.config_path.read_text(encoding="utf-8")
        self.assertNotIn(GMAIL_LABEL, content)
        self.assertIn(ICLOUD_LABEL, content)

        write_config(self.home, f'[scope."{GMAIL_LABEL}"]\n')
        self.run_text("config", "remove", GMAIL_LABEL)
        self.assertNotIn("scope", self.config_path.read_text(encoding="utf-8"))


class RemoveErrorTests(_ConfigCase):
    """UT-CFG-10.10: undeclared account or folder is ``E_USAGE``."""

    def test_ut_cfg_10_10_remove_undeclared_fails_without_writing(self) -> None:
        """UT-CFG-10.10: exit 2 and the file is untouched."""
        write_config(self.home, DEFAULT_CONFIG)
        before = self.config_path.read_bytes()
        self.run_error("config", "remove", "No Such Account", code="E_USAGE")
        self.run_error("config", "remove", ICLOUD_LABEL, "No Such Folder", code="E_USAGE")
        self.run_error("config", "remove", GMAIL_LABEL, "Anything", code="E_USAGE")
        self.assertEqual(self.config_path.read_bytes(), before)

        write_config(self.home, f'[scope]\n"{GMAIL_LABEL}" = 1\n')
        self.run_error("config", "remove", GMAIL_LABEL, "Anything", code="E_CONFIG_INVALID")


class DryRunAndBackupTests(_ConfigCase):
    """UT-CFG-10.11: dry runs write nothing; real writes back up."""

    def test_ut_cfg_10_11_dry_run_and_backup(self) -> None:
        """UT-CFG-10.11: previews leave the file; a real write creates ``.bak-*``."""
        write_config(self.home, DEFAULT_CONFIG)
        before = self.config_path.read_bytes()
        preview = self.run_text(
            "config", "set", "commands.search.max_age", "3mo", "--dry-run"
        )
        self.assertIn('+max_age = "3mo"', preview)
        self.run_text("config", "add", GMAIL_LABEL, "Important", "--dry-run")
        self.run_text("config", "remove", ICLOUD_LABEL, "Facturas", "--dry-run")
        self.assertEqual(self.config_path.read_bytes(), before)
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])

        self.run_text("config", "set", "commands.search.max_age", "3mo")
        backups = list(self.home.glob("config.toml.bak-*"))
        self.assertEqual(len(backups), 1)
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(backups[0].stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(self.config_path.stat().st_mode), 0o600)
        self.assertFalse((self.home / "apple_mail.toml").exists())
        self.assertEqual(sorted(p.name for p in self.home.glob("*.toml")), ["config.toml"])


# --------------------------------------------------------------------------- #
# UT-CLI-24 — config helps
# --------------------------------------------------------------------------- #


class ConfigHelpTests(_ConfigCase):
    """UT-CLI-24.01: every config help is plain, sectioned and narrow."""

    def test_ut_cli_24_01_config_helps(self) -> None:
        """UT-CLI-24.01: ``config`` and its six subcommands follow §12.7."""
        commands = ["config"] + [f"config {name}" for name in (
            "path", "list", "get", "set", "add", "remove"
        )]
        for command in commands:
            with self.subTest(command=command):
                code, stdout, stderr = self._run(*command.split(), "--help")
                self.assertEqual((code, stderr), (0, ""))
                for section in ("Options:", "Examples:", "Notes:"):
                    self.assertIn(section, stdout)
                self.assertNotIn("\x1b[", stdout)
                for line in stdout.splitlines():
                    self.assertLessEqual(len(line), 100, f"line is too long: {line!r}")
                for term in FORBIDDEN_HELP_TERMS:
                    self.assertNotIn(term, stdout.casefold())
        config_help = self._run("config", "--help")[1]
        for key in (
            "commands.search.max_age", "commands.url_display", "runtime.logging.level"
        ):
            self.assertIn(key, config_help)
        set_help = self._run("config", "set", "--help")[1]
        self.assertIn("commands.mcp.max_bytes", set_help)

    def test_ut_cli_24_02_list_help_compact_example_runs(self) -> None:
        """UT-CLI-24.02: config list --help uses global --compact before subcommand."""
        _, help_out, _ = self._run("config", "list", "--help")
        self.assertNotIn("config list --json --compact", help_out)
        self.assertIn("--compact config list --json", help_out)
        code, stdout, stderr = self._run("--compact", "config", "list", "--json")
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(stdout.count("\n"), 1)

    def test_ut_cfg_10_08_add_rejects_excluded_store(self) -> None:
        """UT-CFG-10.08: config add refuses an excluded Outlook store (RF-105)."""
        class _ExcludedBackend:
            driver = "outlook"
            labels_available = True

            def accounts(self) -> list[dict]:
                return [
                    {
                        "uuid": "uuid-pub",
                        "label": "Public Folders (Public Folders - user@example.com)",
                        "email": None,
                        "local": False,
                        "excluded": {
                            "label": "Public Folders (Public Folders - user@example.com)",
                            "path": None,
                            "reason": "public_folders",
                        },
                    }
                ]

            def close(self) -> None:
                pass

        code, stdout, _ = self._run(
            "config", "add", "Public Folders (Public Folders - user@example.com)",
            backend=_ExcludedBackend(),
        )
        self.assertEqual(code, 2)
        self.assertIn("E_CONFIG_INVALID", stdout)
        self.assertIn("excluded store", stdout)
        self.assertFalse(self.config_path.exists())


if __name__ == "__main__":
    unittest.main()