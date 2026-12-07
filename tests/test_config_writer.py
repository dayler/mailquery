"""Tests for the atomic configuration writer.

Covers UT-CFG-09: first creation, modification with a timestamped backup,
no-op writes, dry-run previews, in-memory validation and plugin-store
isolation (AC-155, RF-105). Every test uses a temporary home; the real
``~/.mailquery`` is never read or written.
"""

from __future__ import annotations

import os
import re
import stat
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from mailquery.config import CONFIG_FILENAME, load_config
from mailquery.config_writer import (
    apply_config_change,
    get_effective_value,
    load_raw_config,
    lookup_config_key,
    parse_scalar_text,
    render_config_toml,
    validate_config_text,
)
from mailquery.errors import MailqueryError

ACCOUNT = "iCloud (fixture@example.com)"
SCOPE_DOC = {"scope": {ACCOUNT: {"mailbox_list": ["Inbox", "Archive"]}}}
POSIX = sys.platform != "win32"
BACKUP_RE = re.compile(r"^config\.toml\.bak-(\d{14})$")


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def _text(max_age: str = "1y") -> str:
    return render_config_toml({"search": {"max_age": max_age}, **SCOPE_DOC})


class ConfigWriterTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        patcher = mock.patch.dict(
            os.environ, {"HOME": self._tmp.name, "USERPROFILE": self._tmp.name}
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_ut_cfg_09_01_first_creation_creates_home_and_file(self) -> None:
        text = _text()
        self.assertIn(f'[scope."{ACCOUNT}"]', text)
        self.assertIn('mailbox_list = ["Inbox", "Archive"]', text)

        result = apply_config_change(self.home, text)

        self.assertTrue(result.changed)
        self.assertIsNone(result.backup_path)
        config_path = self.home / CONFIG_FILENAME
        self.assertEqual(config_path.read_bytes(), text.encode("utf-8"))
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])
        if POSIX:
            self.assertEqual(_mode(self.home), 0o700)
            self.assertEqual(_mode(config_path), 0o600)
        config = load_config(self.home)
        self.assertEqual(config.scopes[0].mailbox_list, ("Inbox", "Archive"))

    def test_ut_cfg_09_02_modification_creates_backup_and_replaces(self) -> None:
        first = _text("1y")
        apply_config_change(self.home, first)
        config_path = self.home / CONFIG_FILENAME

        result = apply_config_change(self.home, _text("3mo"))

        self.assertTrue(result.changed)
        self.assertIsNotNone(result.backup_path)
        backup = result.backup_path
        self.assertEqual(backup.read_bytes(), first.encode("utf-8"))
        self.assertEqual(config_path.read_bytes(), _text("3mo").encode("utf-8"))
        match = BACKUP_RE.match(backup.name)
        self.assertIsNotNone(match)
        datetime.strptime(match.group(1), "%Y%m%d%H%M%S")
        if POSIX:
            self.assertEqual(_mode(backup), 0o600)
            self.assertEqual(_mode(config_path), 0o600)

    def test_ut_cfg_09_03_identical_content_is_no_change(self) -> None:
        text = _text()
        apply_config_change(self.home, text)
        config_path = self.home / CONFIG_FILENAME
        before = config_path.stat().st_mtime_ns

        result = apply_config_change(self.home, text)

        self.assertFalse(result.changed)
        self.assertIsNone(result.preview)
        self.assertIsNone(result.backup_path)
        self.assertEqual(config_path.stat().st_mtime_ns, before)
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])
        self.assertEqual(load_raw_config(self.home), {"search": {"max_age": "1y"}, **SCOPE_DOC})

    def test_ut_cfg_09_04_dry_run_previews_without_writing(self) -> None:
        text = _text()

        created = apply_config_change(self.home, text, dry_run=True)

        self.assertTrue(created.changed)
        self.assertEqual(created.preview, text)
        self.assertFalse(self.home.exists())

        apply_config_change(self.home, text)
        config_path = self.home / CONFIG_FILENAME
        before = config_path.read_bytes()

        preview = apply_config_change(self.home, _text("3mo"), dry_run=True)

        self.assertTrue(preview.changed)
        self.assertIsNone(preview.backup_path)
        self.assertIn("---", preview.preview)
        self.assertIn("+++", preview.preview)
        self.assertIn('-max_age = "1y"', preview.preview)
        self.assertIn('+max_age = "3mo"', preview.preview)
        self.assertEqual(config_path.read_bytes(), before)
        self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])

    def test_ut_cfg_09_05_invalid_text_fails_before_disk_touch(self) -> None:
        text = _text()
        apply_config_change(self.home, text)
        config_path = self.home / CONFIG_FILENAME
        before = config_path.read_bytes()
        invalid_documents = (
            '[search]\nmax_scan = "many"\n',
            "[search]\ndefault_limit = 999\n",
            "[search]\nmax_age = ",
        )
        for candidate in invalid_documents:
            with self.subTest(candidate=candidate):
                with self.assertRaises(MailqueryError) as caught:
                    apply_config_change(self.home, candidate)
                self.assertEqual(caught.exception.code, "E_CONFIG_INVALID")
                self.assertEqual(config_path.read_bytes(), before)
                self.assertEqual(list(self.home.glob("config.toml.bak-*")), [])

        with self.assertRaises(MailqueryError):
            validate_config_text("[search]\nmax_age = ")
        with self.assertRaises(MailqueryError):
            lookup_config_key("search.unknown")
        with self.assertRaises(MailqueryError):
            parse_scalar_text("search.default_limit", "0")
        self.assertEqual(parse_scalar_text("search.max_age", "3mo"), "3mo")
        config = validate_config_text(text)
        self.assertEqual(get_effective_value(config, "search.max_age"), "1y")

    def test_ut_cfg_09_06_plugin_store_is_never_read_or_written(self) -> None:
        self.home.mkdir(parents=True)
        plugin = self.home / "gmail.toml"
        plugin_bytes = b'# plugin credentials\n[gmail]\nuser = "fixture@example.com"\n'
        plugin.write_bytes(plugin_bytes)
        accessed: list[str] = []
        real_read_bytes = Path.read_bytes

        def recording(path: Path) -> bytes:
            accessed.append(str(path))
            return real_read_bytes(path)

        with mock.patch.object(Path, "read_bytes", recording):
            result = apply_config_change(self.home, _text())

        self.assertTrue(result.changed)
        self.assertEqual(plugin.read_bytes(), plugin_bytes)
        self.assertNotIn(str(plugin), accessed)

        apply_config_change(self.home, _text("3mo"))
        self.assertEqual(plugin.read_bytes(), plugin_bytes)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()