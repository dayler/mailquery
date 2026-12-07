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

from mailquery import config_writer as config_writer_module
from mailquery.config import CONFIG_FILENAME, load_config
from mailquery.config_writer import (
    CONFIG_KEYS,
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

    def test_ut_cfg_09_07_scalar_catalog_parses_and_validates(self) -> None:
        self.assertEqual(parse_scalar_text("logging.level", "debug"), "debug")
        self.assertEqual(parse_scalar_text("logging.max_size_mb", "25"), 25)
        self.assertEqual(parse_scalar_text("logging.json", "TRUE"), True)
        self.assertEqual(parse_scalar_text("attachments.enabled", "false"), False)
        self.assertEqual(parse_scalar_text("lock.backoff_factor", "2.5"), 2.5)
        self.assertEqual(parse_scalar_text("new.lookback", "2h"), "2h")
        self.assertEqual(parse_scalar_text("search.max_age", "none"), "none")
        invalid = (
            ("logging.level", "verbose"),
            ("logging.max_size_mb", "0"),
            ("logging.max_size_mb", "many"),
            ("logging.max_size_mb", True),
            ("logging.json", "maybe"),
            ("attachments.enabled", "maybe"),
            ("lock.backoff_factor", "eleven"),
            ("new.lookback", "2weeks"),
            ("new.lookback", 5),
            ("search.max_age", "2weeks"),
            ("search.default_limit", "0"),
        )
        for key, value in invalid:
            with self.subTest(key=key, value=value):
                with self.assertRaises(MailqueryError) as caught:
                    parse_scalar_text(key, value)
                self.assertEqual(caught.exception.code, "E_CONFIG_INVALID")

    def test_ut_cfg_09_08_renderer_handles_sections_and_escaping(self) -> None:
        doc = {
            "logging": {"level": "debug", "max_size_mb": 25, "json": True},
            "search": {"default_limit": 10, "max_scan": 100, "max_age": "3mo"},
            "new": {"default_limit": 5, "lookback": "5min"},
            "attachments": {
                "enabled": False, "max_file_size_mb": 1, "max_total_size_mb": 2,
                "max_count": 3, "timeout_seconds": 10,
            },
            "content": {"url_display": "keep"},
            "lock": {"retries": 1, "initial_delay_ms": 20, "backoff_factor": 1.5},
            "custom": {"flag": True},
            "scope": {"Gmail (a@b.com)": {"mailbox_list": ["Inbox"]}, "Outlook:user": {}},
            "root_value": 7,
        }

        text = render_config_toml(doc)

        self.assertTrue(text.startswith("root_value = 7\n"))
        self.assertIn("[logging]\nlevel = \"debug\"", text)
        self.assertIn("json = true", text)
        self.assertIn("enabled = false", text)
        self.assertIn("backoff_factor = 1.5", text)
        self.assertIn("[custom]", text)
        self.assertIn('[scope."Gmail (a@b.com)"]', text)
        self.assertIn('[scope."Outlook:user"]', text)
        self.assertLess(text.index("[lock]"), text.index("[scope."))
        self.assertEqual(render_config_toml({}), "\n")
        self.assertIn('["weird.name"]', render_config_toml({"weird.name": {}}))
        self.assertIn('"1" = "x"', render_config_toml({1: "x"}))
        escaped = render_config_toml({"scope": {'weird "name"\\x': {}}})
        self.assertIn('[scope."weird \\"name\\"\\\\x"]', escaped)
        self.assertIn('root = "a\\u0001b"', render_config_toml({"root": "a\x01b"}))
        for bad_doc in (["x"], {"search": {"max_age": object()}}, {"scope": {"acct": 5}}):
            with self.subTest(doc=bad_doc):
                with self.assertRaises(MailqueryError):
                    render_config_toml(bad_doc)
        with self.assertRaises(MailqueryError):
            config_writer_module._render_table([], "search", 3)

    def test_ut_cfg_09_09_load_and_validation_errors(self) -> None:
        self.assertEqual(load_raw_config(self.home), {})
        self.home.mkdir(parents=True, exist_ok=True)
        path = self.home / CONFIG_FILENAME
        path.write_text("[scope\n", encoding="utf-8")
        with self.assertRaises(MailqueryError) as malformed:
            load_raw_config(self.home)
        self.assertEqual(malformed.exception.code, "E_CONFIG_INVALID")
        path.unlink()
        path.mkdir()
        with self.assertRaises(MailqueryError) as unreadable:
            load_raw_config(self.home)
        self.assertEqual(unreadable.exception.code, "E_CONFIG_INVALID")
        path.rmdir()
        with self.assertRaises(MailqueryError):
            validate_config_text(123)
        config = validate_config_text("", home=self.home)
        for key in CONFIG_KEYS:
            self.assertIsNotNone(get_effective_value(config, key))

    def test_ut_cfg_09_10_write_failures_raise_config_invalid(self) -> None:
        self.home.mkdir(parents=True)
        (self.home / CONFIG_FILENAME).mkdir()
        with self.assertRaises(MailqueryError) as unreadable:
            apply_config_change(self.home, _text())
        self.assertEqual(unreadable.exception.code, "E_CONFIG_INVALID")
        (self.home / CONFIG_FILENAME).rmdir()

        blocker = Path(self._tmp.name) / "blocked"
        blocker.write_text("x", encoding="utf-8")
        with self.assertRaises(MailqueryError) as unprepared:
            apply_config_change(blocker / "home", _text())
        self.assertEqual(unprepared.exception.code, "E_CONFIG_INVALID")

        fresh = Path(self._tmp.name) / "fresh"
        with mock.patch.object(
            config_writer_module.tempfile, "mkstemp", side_effect=OSError("nope")
        ):
            with self.assertRaises(MailqueryError):
                apply_config_change(fresh, _text())

        apply_config_change(fresh, _text())
        with mock.patch.object(
            config_writer_module.os, "open", side_effect=OSError("nope")
        ):
            with self.assertRaises(MailqueryError) as no_backup:
                apply_config_change(fresh, _text("3mo"))
        self.assertEqual(no_backup.exception.code, "E_CONFIG_INVALID")

        with mock.patch.object(
            config_writer_module.os, "replace", side_effect=OSError("nope")
        ):
            with self.assertRaises(MailqueryError) as no_replace:
                apply_config_change(fresh, _text("3mo"))
        self.assertEqual(no_replace.exception.code, "E_CONFIG_INVALID")
        self.assertEqual(list(fresh.glob("*.tmp")), [])

    def test_ut_cfg_09_11_apply_config_change_forwards_custom_registry(self) -> None:
        """UT-CFG-09.11: apply_config_change forwards registry to validation."""
        from mailquery.backends.registry import BackendRegistry
        from tests.fakes.plugin import (
            ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
            DRIVER as PLUGIN_DRIVER,
            FakeEntryPoint,
            FakePluginBackend,
            internal_entry_points,
        )

        points = [*internal_entry_points(), FakeEntryPoint(PLUGIN_DRIVER, plugin=FakePluginBackend())]
        registry = BackendRegistry(platform=sys.platform, entry_points=points)
        plugin_home = Path(self._tmp.name) / "plugin-home"
        text = f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]\n'
        result = apply_config_change(plugin_home, text, registry=registry)
        self.assertTrue(result.changed)
        self.assertEqual((plugin_home / CONFIG_FILENAME).read_text(encoding="utf-8"), text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()