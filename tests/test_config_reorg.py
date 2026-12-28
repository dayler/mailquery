"""UT-CFG-11 — configuration core with three roots and ``McpConfig``.

Covers RF-110, RF-111, AC-175 and AC-176: the ``[scope]``/``[commands]``/
``[runtime]`` schema, ``commands.mcp.max_bytes``, the tolerant readers and the
rejection of the former flat sections.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mailquery.backends.registry import BackendRegistry
from mailquery.config import (
    AttachmentsConfig,
    Config,
    LockConfig,
    LoggingConfig,
    McpConfig,
    NewConfig,
    ScopeEntry,
    SearchConfig,
    load_config,
    load_logging_config,
    load_mcp_config,
    resolve_scope,
)
from mailquery.errors import MailqueryError
from tests.fakes.plugin import FakeEntryPoint

ICLOUD_LABEL = "iCloud (fixture@icloud.com)"
REGISTRY = BackendRegistry(
    entry_points=[
        FakeEntryPoint("apple_mail", "mailquery_plugins.apple_mail:AppleMailBackend"),
        FakeEntryPoint("outlook", "mailquery_plugins.outlook:OutlookBackend"),
    ]
)

FULL_THREE_ROOTS = f"""\
[scope."apple_mail:{ICLOUD_LABEL}"]
mailbox_list = ["Invoices"]

[commands]
url_display = "strip"

[commands.search]
default_limit = 25
max_scan = 6000
max_age = "2mo"
allow_include_mailbox = true

[commands.new]
default_limit = 120
lookback = "15min"

[commands.attachments]
enabled = false
max_file_size_mb = 10
max_total_size_mb = 30
max_count = 5
timeout_seconds = 20

[commands.mcp]
max_bytes = 50000

[runtime.logging]
level = "debug"
max_size_mb = 20
json = true

[runtime.lock]
retries = 3
initial_delay_ms = 200
backoff_factor = 1.5
"""

LEGACY_SECTIONS = f"""\
[logging]
level = "debug"
max_size_mb = 14
json = true

[search]
default_limit = 50
max_scan = 10000
max_age = "3mo"
allow_include_mailbox = true

[new]
default_limit = 200
lookback = "15min"

[attachments]
enabled = false
max_file_size_mb = 10
max_total_size_mb = 30
max_count = 5
timeout_seconds = 20

[content]
url_display = "keep"

[lock]
retries = 3
initial_delay_ms = 200
backoff_factor = 1.5

[scope."apple_mail:{ICLOUD_LABEL}"]
mailbox_list = ["Invoices"]
"""


class ConfigReorgTests(unittest.TestCase):
    """UT-CFG-11 — three-root schema, ``McpConfig`` and the legacy adapter."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"

    def _write(self, content: str) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "config.toml").write_text(content, encoding="utf-8")

    def _load(self, content: str) -> Config:
        self._write(content)
        return load_config(self.home, registry=REGISTRY)

    def _invalid(self, content: str) -> MailqueryError:
        self._write(content)
        with self.assertRaises(MailqueryError) as context:
            load_config(self.home, registry=REGISTRY)
        error = context.exception
        self.assertEqual(error.code, "E_CONFIG_INVALID")
        self.assertEqual(error.exit_code, 2)
        return error

    def test_ut_cfg_11_01_defaults_for_an_empty_or_absent_config(self) -> None:
        """UT-CFG-11.01 (AC-175, AC-176): exact defaults with no file or an empty one."""
        absent = load_config(self.home, registry=REGISTRY)
        self.assertEqual(absent, Config(home=self.home))
        self.assertEqual(absent.mcp, McpConfig())
        self.assertEqual(absent.mcp.max_bytes, 40000)
        self.assertEqual(absent.content.url_display, "neutralize")
        self.assertEqual(absent.lock.backoff_factor, 2.0)
        empty = self._load("# no settings\n")
        self.assertEqual(empty, Config(home=self.home))

    def test_ut_cfg_11_02_full_three_root_table_parses_all_scalars(self) -> None:
        """UT-CFG-11.02 (AC-176): the 19 scalar keys of the three roots parse."""
        config = self._load(FULL_THREE_ROOTS)
        self.assertEqual(
            config.scopes,
            (
                ScopeEntry(
                    key=f"apple_mail:{ICLOUD_LABEL}",
                    mailbox_list=("Invoices",),
                    driver="apple_mail",
                    account=ICLOUD_LABEL,
                ),
            ),
        )
        self.assertEqual(config.content.url_display, "strip")
        self.assertEqual(
            config.search,
            SearchConfig(
                default_limit=25,
                max_scan=6000,
                max_age="2mo",
                max_age_seconds=60 * 86400,
                allow_include_mailbox=True,
            ),
        )
        self.assertEqual(
            config.new, NewConfig(default_limit=120, lookback="15min", lookback_seconds=900)
        )
        self.assertEqual(
            config.attachments,
            AttachmentsConfig(
                enabled=False,
                max_file_size_mb=10,
                max_total_size_mb=30,
                max_count=5,
                timeout_seconds=20,
            ),
        )
        self.assertEqual(config.mcp, McpConfig(max_bytes=50000))
        self.assertEqual(config.logging, LoggingConfig(level="debug", max_size_mb=20, json=True))
        self.assertEqual(
            config.lock, LockConfig(retries=3, initial_delay_ms=200, backoff_factor=1.5)
        )
        self.assertEqual(
            load_logging_config(self.home),
            LoggingConfig(level="debug", max_size_mb=20, json=True),
        )

    def test_ut_cfg_11_03_mcp_max_bytes_bounds_and_invalid_types(self) -> None:
        """UT-CFG-11.03 (AC-175): 4096 and 10000000 are accepted; 4095, its upper,
        a string and a boolean are rejected with E_CONFIG_INVALID (exit 2).
        """
        for value in (4096, 10000000):
            with self.subTest(value=value):
                config = self._load(f"[commands.mcp]\nmax_bytes = {value}\n")
                self.assertEqual(config.mcp.max_bytes, value)
        for literal in ("4095", "10000001", '"4096"', "true"):
            with self.subTest(literal=literal):
                self._invalid(f"[commands.mcp]\nmax_bytes = {literal}\n")

    def test_ut_cfg_11_04_load_mcp_config_reads_every_call_without_raising(self) -> None:
        """UT-CFG-11.04 (AC-175): the reader is per call and falls back to 40000."""
        self.assertEqual(load_mcp_config(self.home).max_bytes, 40000)
        self._write("[commands.mcp]\nmax_bytes = 50000\n")
        self.assertEqual(load_mcp_config(self.home).max_bytes, 50000)
        self._write("[commands.mcp]\nmax_bytes = 60000\n")
        self.assertEqual(load_mcp_config(self.home).max_bytes, 60000)
        self._write("[commands.mcp]\nmax_bytes = 10\n")
        self.assertEqual(load_mcp_config(self.home).max_bytes, 40000)
        self._write("this is = = not toml\n")
        self.assertEqual(load_mcp_config(self.home).max_bytes, 40000)

    def test_ut_cfg_11_05_unknown_subtree_or_key_in_new_roots_is_invalid(self) -> None:
        """UT-CFG-11.05 (AC-176): unknown tables and keys under the new roots fail."""
        cases = (
            "[commands]\nbogus = 1\n",
            "[commands.bogus]\nkey = 1\n",
            "[runtime]\nbogus = 1\n",
            "[runtime.bogus]\nkey = 1\n",
        )
        for content in cases:
            with self.subTest(content=content):
                self._invalid(content)

    def test_ut_cfg_11_06_mixing_a_legacy_section_and_its_replacement_is_invalid(self) -> None:
        """UT-CFG-11.06 (AC-176): a legacy section and its new equivalent collide."""
        cases = (
            "[search]\ndefault_limit = 5\n\n[commands.search]\ndefault_limit = 6\n",
            "[new]\ndefault_limit = 5\n\n[commands.new]\ndefault_limit = 6\n",
            "[attachments]\nenabled = true\n\n[commands.attachments]\nenabled = false\n",
            '[content]\nurl_display = "keep"\n\n[commands]\nurl_display = "strip"\n',
            '[logging]\nlevel = "info"\n\n[runtime.logging]\nlevel = "debug"\n',
            "[lock]\nretries = 1\n\n[runtime.lock]\nretries = 2\n",
        )
        for content in cases:
            with self.subTest(content=content):
                self._invalid(content)

    def test_ut_cfg_11_07_url_display_before_and_after_subtables(self) -> None:
        """UT-CFG-11.07 (AC-176): ``url_display`` parses in both orders; scalars are typed."""
        before = self._load(
            '[commands]\nurl_display = "keep"\n\n[commands.search]\ndefault_limit = 5\n'
        )
        self.assertEqual(before.content.url_display, "keep")
        self.assertEqual(before.search.default_limit, 5)
        after = self._load(
            '[commands.search]\ndefault_limit = 5\n\n[commands]\nurl_display = "strip"\n'
        )
        self.assertEqual(after.content.url_display, "strip")
        self.assertEqual(after.search.default_limit, 5)
        self._invalid('commands = "bad"\n')
        self._invalid('runtime = "bad"\n')
        self._invalid('[commands]\nurl_display = "raw"\n')
        self._invalid("[commands]\nurl_display = 1\n")

    def test_ut_cfg_11_08_legacy_sections_are_no_longer_read(self) -> None:
        """UT-CFG-11.08 (AC-176): a file with the six former sections is rejected."""
        self._invalid(LEGACY_SECTIONS)

    def test_ut_cfg_11_09_legacy_search_section_is_rejected(self) -> None:
        """UT-CFG-11.09 (AC-176): [search] ⇒ E_CONFIG_INVALID with the [commands.search] hint."""
        error = self._invalid("[search]\ndefault_limit = 5\n")
        self.assertEqual(error.hint, "[search] moved to [commands.search]")

    def test_ut_cfg_11_10_legacy_new_section_is_rejected(self) -> None:
        """UT-CFG-11.10 (AC-176): [new] ⇒ E_CONFIG_INVALID with the [commands.new] hint."""
        error = self._invalid("[new]\ndefault_limit = 5\n")
        self.assertEqual(error.hint, "[new] moved to [commands.new]")

    def test_ut_cfg_11_11_legacy_attachments_section_is_rejected(self) -> None:
        """UT-CFG-11.11 (AC-176): [attachments] ⇒ E_CONFIG_INVALID with the new path hint."""
        error = self._invalid("[attachments]\nenabled = true\n")
        self.assertEqual(error.hint, "[attachments] moved to [commands.attachments]")

    def test_ut_cfg_11_12_legacy_content_section_is_rejected(self) -> None:
        """UT-CFG-11.12 (AC-176): [content] ⇒ E_CONFIG_INVALID with the url_display hint."""
        error = self._invalid('[content]\nurl_display = "keep"\n')
        self.assertEqual(error.hint, "[content] moved to [commands].url_display")

    def test_ut_cfg_11_13_legacy_logging_section_is_rejected(self) -> None:
        """UT-CFG-11.13 (AC-176): [logging] ⇒ E_CONFIG_INVALID with the [runtime.logging] hint."""
        error = self._invalid('[logging]\nlevel = "debug"\n')
        self.assertEqual(error.hint, "[logging] moved to [runtime.logging]")

    def test_ut_cfg_11_14_legacy_lock_section_is_rejected(self) -> None:
        """UT-CFG-11.14 (AC-176): [lock] ⇒ E_CONFIG_INVALID with the [runtime.lock] hint."""
        error = self._invalid("[lock]\nretries = 3\n")
        self.assertEqual(error.hint, "[lock] moved to [runtime.lock]")

    def test_ut_cfg_11_15_tolerant_readers_skip_legacy_sections(self) -> None:
        """UT-CFG-11.15 (AC-176): the readers ignore legacy sections and keep their defaults."""
        content = (
            '[logging]\nlevel = "debug"\nmax_size_mb = 14\njson = true\n\n'
            "[search]\ndefault_limit = 5\n\n"
            '[content]\nurl_display = "keep"\n\n'
            "[lock]\nretries = 3\n"
        )
        self._write(content)
        self.assertEqual(load_logging_config(self.home), LoggingConfig())
        self.assertEqual(load_mcp_config(self.home), McpConfig())
        self._invalid(content)


class _FakeBackend:
    """Minimal backend double for scope resolution."""

    driver = "apple_mail"
    capabilities = {
        "network": False,
        "readonly": "structural",
        "body_local": True,
        "attachments": "local",
        "native_order": "text",
    }

    def __init__(self, accounts: list[dict]) -> None:
        self._accounts = accounts

    def accounts(self) -> list[dict]:
        return [dict(row) for row in self._accounts]

    def mailboxes(self) -> list[dict]:
        return []

    def resolve_mailbox(self, account_uuid: str, ref: str) -> None:
        return None


class PluginConfigTests(unittest.TestCase):
    """UT-PL-11 — prefijo obligatorio y ``AccountRow.excluded_reason`` (RF-115, RF-118, AC-185)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"

    def _load_error(self, content: str) -> MailqueryError:
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "config.toml").write_text(content, encoding="utf-8")
        with self.assertRaises(MailqueryError) as context:
            load_config(self.home, registry=REGISTRY)
        return context.exception

    @staticmethod
    def _config(account_key: str) -> Config:
        return Config(
            home=Path("unused"),
            scopes=(
                ScopeEntry(
                    key=f"apple_mail:{account_key}",
                    driver="apple_mail",
                    account=account_key,
                ),
            ),
        )

    def test_ut_pl_11_01_unprefixed_scope_block_is_invalid(self) -> None:
        """UT-PL-11.01 (RF-115, AC-185): a block without <driver>: fails with E_CONFIG_INVALID."""
        error = self._load_error('[scope."iCloud (fixture@icloud.com)"]\n')
        self.assertEqual(error.code, "E_CONFIG_INVALID")
        self.assertEqual(error.exit_code, 2)
        self.assertIn("<driver>:<cuenta>", error.hint)

    def test_ut_pl_11_02_prefixed_scope_block_parses_driver_and_account(self) -> None:
        """UT-PL-11.02 (RF-115, AC-185): a prefixed block keeps its driver and account."""
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "config.toml").write_text(
            f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["Invoices"]\n',
            encoding="utf-8",
        )
        entry = load_config(self.home, registry=REGISTRY).scopes[0]
        self.assertEqual(entry.driver, "apple_mail")
        self.assertEqual(entry.account, ICLOUD_LABEL)
        self.assertEqual(entry.account_ref, ICLOUD_LABEL)

    def test_ut_pl_11_03_declared_excluded_account_is_omitted(self) -> None:
        """UT-PL-11.03 (RF-118, AC-185): excluded_reason omits the account, not E_CONFIG_ACCOUNT_UNKNOWN."""
        excluded_key = "Exchange shared (Soporte)"
        backend = _FakeBackend(
            [
                {
                    "uuid": "shared-1",
                    "label": excluded_key,
                    "email": None,
                    "local": False,
                    "excluded_reason": "shared_mailbox",
                },
                {"uuid": "user-1", "label": "Ana", "email": "ana@example.com", "local": False},
            ]
        )
        excluded: list[dict] = []
        resolved = resolve_scope(
            self._config(excluded_key), backend, excluded=excluded, with_mailboxes=False
        )
        self.assertEqual(resolved, [])
        self.assertEqual(excluded, [])
        with self.assertRaises(MailqueryError) as caught:
            resolve_scope(self._config("Nobody"), backend, with_mailboxes=False)
        self.assertEqual(caught.exception.code, "E_CONFIG_ACCOUNT_UNKNOWN")
        self.assertNotIn(excluded_key, caught.exception.hint)

    def test_ut_pl_11_04_label_resolution_without_labels_is_unknown(self) -> None:
        """UT-PL-11.04 (RF-118, AC-185): an unreadable label is unknown; the UUID still resolves."""
        account_uuid = "11111111-2222-3333-4444-555555555555"
        backend = _FakeBackend(
            [{"uuid": account_uuid, "label": account_uuid, "email": None, "local": False}]
        )
        resolved = resolve_scope(self._config(account_uuid), backend, with_mailboxes=False)
        self.assertEqual([scope.account_uuid for scope in resolved], [account_uuid])
        with self.assertRaises(MailqueryError) as caught:
            resolve_scope(self._config(ICLOUD_LABEL), backend, with_mailboxes=False)
        self.assertEqual(caught.exception.code, "E_CONFIG_ACCOUNT_UNKNOWN")


if __name__ == "__main__":
    unittest.main()
