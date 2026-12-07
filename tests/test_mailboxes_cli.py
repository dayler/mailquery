"""Readable ``mailboxes --text``, the ``--account`` filter and the MCP exclusion.

Covers the TEST-CATALOG groups UT-MBX-06 (readable view and account filter,
AC-152 and RF-104) and UT-MCP-25 (the ``mailboxes`` tool hides ``text`` and
exposes ``account``, AC-161 and RF-104). Every run uses the synthetic Apple Mail
fixture and a temporary home; the plugin double supplies excluded stores and the
ambiguous reference. The real ``~/Library/Mail`` and ``~/.mailquery`` are never
read.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import mcp_server
from mailquery.errors import MailqueryError
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    internal_entry_points,
)
from tests.fixtures.make_fixtures import (
    ACCOUNT_GMAIL,
    ACCOUNT_ICLOUD,
    ACCOUNT_LOCAL,
    DEFAULT_CONFIG,
    GMAIL_LABEL,
    ICLOUD_LABEL,
    build_store,
    write_config,
)


class _MailboxesCase(unittest.TestCase):
    """One synthetic Apple Mail store per test, with a temporary home."""

    def setUp(self) -> None:
        self.addCleanup(cli_mod._close_logging_handlers)
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.home = self.fx.home
        write_config(self.home, DEFAULT_CONFIG)

    def _run(self, *argv: str, plugin: FakePluginBackend | None = None):
        patch = contextlib.nullcontext()
        if plugin is not None:
            registry = cli_mod.BackendRegistry(
                platform=sys.platform,
                entry_points=[
                    *internal_entry_points(),
                    FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin),
                ],
            )
            patch = mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry)
        out, err = io.StringIO(), io.StringIO()
        with patch, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli_mod.main(
                list(argv),
                home=self.home,
                mail_root=self.fx.mail_root,
                accounts_db=self.fx.accounts_db,
            )
        return code, out.getvalue(), err.getvalue()

    def run_json(self, *argv: str, plugin: FakePluginBackend | None = None) -> dict:
        code, stdout, stderr = self._run(*argv, plugin=plugin)
        self.assertEqual(code, 0, f"{argv}: {stdout} {stderr}")
        payload = json.loads(stdout)
        self.assertIs(payload.get("ok"), True)
        return payload

    def run_error(
        self, *argv: str, exit_code: int, code: str, plugin: FakePluginBackend | None = None
    ) -> dict:
        actual, stdout, stderr = self._run(*argv, plugin=plugin)
        self.assertEqual(actual, exit_code, f"{argv}: {stdout} {stderr}")
        payload = json.loads(stdout)
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload["error"]["code"], code)
        return payload

    def run_text(self, *argv: str, plugin: FakePluginBackend | None = None) -> str:
        code, stdout, stderr = self._run(*argv, plugin=plugin)
        self.assertEqual(code, 0, f"{argv}: {stdout} {stderr}")
        self.assertFalse(stdout.lstrip().startswith("{"), stdout)
        return stdout

    def account_uuids(self, payload: dict) -> list[str]:
        return [account["uuid"] for account in payload["accounts"]]


# --------------------------------------------------------------------------- #
# UT-MBX-06 — readable view and the --account filter
# --------------------------------------------------------------------------- #


class AccountFilterJsonTests(_MailboxesCase):
    """UT-MBX-06.01/02: the filter keeps the JSON contract and resolves every form."""

    def test_ut_mbx_06_01_account_filters_json_and_keeps_the_contract(self) -> None:
        """UT-MBX-06.01: ``--account`` keeps the envelope and only the matching account."""
        full = self.run_json("mailboxes")
        filtered = self.run_json("mailboxes", "--account", ICLOUD_LABEL)
        self.assertEqual(list(filtered), list(full))
        self.assertEqual(
            list(filtered["accounts"][0]),
            ["uuid", "label", "email", "declared", "mailboxes"],
        )
        self.assertEqual(self.account_uuids(filtered), [ACCOUNT_ICLOUD])
        self.assertEqual(len(full["accounts"]), 3)

    def test_ut_mbx_06_02_account_resolves_label_email_uuid_and_driver(self) -> None:
        """UT-MBX-06.02: label (case-insensitive), email, UUID, prefix and driver form."""
        cases = (
            ("icloud (fixture@icloud.com)", ACCOUNT_ICLOUD),
            ("fixture@gmail.com", ACCOUNT_GMAIL),
            ("BBBBBBBB", ACCOUNT_GMAIL),
            (ACCOUNT_LOCAL, ACCOUNT_LOCAL),
            ("apple_mail:fixture@icloud.com", ACCOUNT_ICLOUD),
        )
        for reference, expected in cases:
            with self.subTest(reference=reference):
                payload = self.run_json("mailboxes", "--account", reference)
                self.assertEqual(self.account_uuids(payload), [expected])


class TextViewTests(_MailboxesCase):
    """UT-MBX-06.03/04/05: grouped plain text, its filter and the excluded block."""

    def test_ut_mbx_06_03_text_is_grouped_english_with_paths_and_markers(self) -> None:
        """UT-MBX-06.03: groups by account, prints exact paths and marks included folders."""
        text = self.run_text("mailboxes", "--text")
        self.assertIn(f"{ICLOUD_LABEL} (declared)", text)
        self.assertIn(f"{GMAIL_LABEL} (declared)", text)
        self.assertIn("On My Device (declared)", text)
        self.assertLess(text.index(ICLOUD_LABEL), text.index(GMAIL_LABEL))
        self.assertLess(text.index(GMAIL_LABEL), text.index("On My Device"))
        self.assertIn("  * INBOX\n", text)
        self.assertIn("  * Facturas\n", text)
        self.assertIn("  * Archivo\n", text)
        self.assertIn("    [Gmail]/All Mail\n", text)
        self.assertIn("    Recovered Messages\n", text)

    def test_ut_mbx_06_04_text_with_account_shows_only_that_account(self) -> None:
        """UT-MBX-06.04: ``--text --account`` filters the readable view."""
        text = self.run_text("mailboxes", "--text", "--account", GMAIL_LABEL)
        self.assertIn(GMAIL_LABEL, text)
        self.assertNotIn(ICLOUD_LABEL, text)
        self.assertNotIn("On My Device", text)

    def test_ut_mbx_06_05_text_ends_with_the_excluded_stores_block(self) -> None:
        """UT-MBX-06.05: excluded stores close the text with their reason."""
        write_config(self.home, f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]\n')
        plugin = FakePluginBackend(
            results={
                "excluded_stores": [
                    {"label": "Remote mailbox", "path": None, "reason": "online_mode"}
                ]
            }
        )
        text = self.run_text("mailboxes", "--text", plugin=plugin)
        self.assertIn("Excluded stores:", text)
        self.assertIn("Remote mailbox: online_mode", text)
        self.assertTrue(text.rstrip().endswith("Remote mailbox: online_mode"))


class FilterErrorTests(_MailboxesCase):
    """UT-MBX-06.06: unknown, ambiguous and unknown-driver references exit 2."""

    def test_ut_mbx_06_06_unknown_account_ambiguous_and_unknown_driver(self) -> None:
        """UT-MBX-06.06: ``E_CONFIG_ACCOUNT_UNKNOWN``/``E_ACCOUNT_AMBIGUOUS``/``E_DRIVER_UNKNOWN``."""
        self.run_error(
            "mailboxes", "--account", "No Such Account", exit_code=2,
            code="E_CONFIG_ACCOUNT_UNKNOWN",
        )
        self.run_error(
            "mailboxes", "--account", "unknown_driver:Work", exit_code=2,
            code="E_DRIVER_UNKNOWN",
        )
        write_config(self.home, f'[scope."{PLUGIN_DRIVER}:Alpha"]\n')
        plugin = FakePluginBackend(
            accounts=[
                {"uuid": "g-a", "label": "Alpha", "email": "shared@example.com", "local": False},
                {"uuid": "g-b", "label": "Beta", "email": "shared@example.com", "local": False},
            ]
        )
        self.run_error(
            "mailboxes", "--account", f"{PLUGIN_DRIVER}:shared@example.com", exit_code=2,
            code="E_ACCOUNT_AMBIGUOUS", plugin=plugin,
        )


# --------------------------------------------------------------------------- #
# UT-MCP-25 — the mailboxes tool hides text and exposes account
# --------------------------------------------------------------------------- #


class McpMailboxesSchemaTests(unittest.TestCase):
    """UT-MCP-25: ``text`` is never a tool parameter while ``account`` is."""

    def definitions(self) -> dict[str, dict]:
        parser = cli_mod.build_parser()
        return {definition["name"]: definition for definition in mcp_server.tool_definitions(parser)}

    def test_ut_mcp_25_01_schema_hides_text_and_exposes_account(self) -> None:
        """UT-MCP-25.01: the ``mailboxes`` schema has ``account`` and not ``text``."""
        properties = self.definitions()["mailboxes"]["inputSchema"]["properties"]
        self.assertIn("account", properties)
        self.assertNotIn("text", properties)

    def test_ut_mcp_25_02_build_argv_exposes_account_and_rejects_text(self) -> None:
        """UT-MCP-25.02: ``account`` becomes its CLI option; ``text`` is ``E_USAGE``."""
        self.assertEqual(
            mcp_server.build_argv("mailboxes", {"account": "Work"}),
            ["mailboxes", "--account=Work"],
        )
        with self.assertRaises(MailqueryError) as caught:
            mcp_server.build_argv("mailboxes", {"text": True})
        self.assertEqual(caught.exception.code, "E_USAGE")


if __name__ == "__main__":
    unittest.main()