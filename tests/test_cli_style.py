"""Tests for stdlib terminal styling and init/install visual formatting."""

from __future__ import annotations

import io
import os
import unittest
from pathlib import Path
from unittest import mock

from mailquery.cli_style import TerminalStyle, supports_color, supports_unicode

try:
    from mailquery.harness_install import mcp_install_text, skill_install_text
    from mailquery.init_view import render_closing, render_preview, render_summary
except ImportError:  # the install and view helpers depend on the configuration module
    mcp_install_text = skill_install_text = render_closing = render_preview = render_summary = None


class _FakeStream(io.StringIO):
    """StringIO with configurable TTY flag and encoding."""

    def __init__(self, *, tty: bool = False, encoding: str | None = "utf-8") -> None:
        super().__init__()
        self._tty = tty
        self._encoding = encoding

    def isatty(self) -> bool:
        return self._tty

    @property
    def encoding(self) -> str | None:
        return self._encoding


class TerminalStyleTests(unittest.TestCase):
    """Verify TTY color detection, NO_COLOR, ASCII fallback and prompt framing."""

    def test_supports_color_respects_tty_and_env(self) -> None:
        plain = _FakeStream(tty=False)
        tty = _FakeStream(tty=True)
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("mailquery._platform.is_windows", return_value=False):
                self.assertFalse(supports_color(plain))
                self.assertTrue(supports_color(tty))
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}, clear=True):
            with mock.patch("mailquery._platform.is_windows", return_value=False):
                self.assertFalse(supports_color(tty))
        with mock.patch.dict(os.environ, {"TERM": "dumb"}, clear=True):
            with mock.patch("mailquery._platform.is_windows", return_value=False):
                self.assertFalse(supports_color(tty))

    def test_supports_unicode_falls_back_on_cp1252(self) -> None:
        self.assertTrue(supports_unicode(_FakeStream(encoding="utf-8")))
        self.assertTrue(supports_unicode(_FakeStream(encoding=None)))
        self.assertFalse(supports_unicode(_FakeStream(encoding="cp1252")))

    def test_ascii_fallback_replaces_glyphs(self) -> None:
        style = TerminalStyle(color=False, unicode=False)
        self.assertEqual(style.ok("done"), "[ok] done")
        self.assertEqual(style.fail("bad"), "[x] bad")
        self.assertEqual(style.warn("careful"), "[!] careful")
        self.assertIn("===", style.banner("Title"))
        self.assertIn("--- Prompt ---", style.labeled_rule("Prompt", width=30))

    def test_prompt_block_has_no_side_borders_and_colors_only_when_enabled(self) -> None:
        plain = TerminalStyle(color=False, unicode=True)
        colored = TerminalStyle(color=True, unicode=True)
        block_plain = plain.prompt_block("Line one\nLine two\n", indent="  ", width=48)
        block_colored = colored.prompt_block("Line one\nLine two\n", indent="  ", width=48)
        self.assertNotIn("\x1b[", block_plain)
        self.assertIn("\x1b[", block_colored)
        for line in block_plain.splitlines():
            self.assertNotIn("│", line)
        self.assertIn("  Line one\n  Line two\n", block_plain)


@unittest.skipIf(render_summary is None, "configuration importers are unavailable")
class InitAndInstallViewTests(unittest.TestCase):
    """Verify summary, diff highlighting, multi-account next steps and install text."""

    def test_render_summary_lists_accounts_folders_and_advanced_options(self) -> None:
        style = TerminalStyle(color=False, unicode=True)
        doc = {
            "scope": {
                "Work (a@example.com)": {},
                "Personal (b@example.com)": {"mailbox_list": ["Receipts", "Archive"]},
            },
            "search": {"max_age": "6mo"},
        }
        text = render_summary(
            Path("/nonexistent/config.toml"),
            before={},
            doc=doc,
            keys=["Work (a@example.com)", "Personal (b@example.com)"],
            advanced_keys=[("search.max_age", "Maximum message age")],
            style=style,
        )
        self.assertIn("(new file)", text)
        self.assertIn("Work (a@example.com)  → INBOX only", text)
        self.assertIn("Personal (b@example.com)  → INBOX + 2 folder(s)", text)
        self.assertIn("search.max_age = 6mo", text)

    def test_render_preview_colors_diff_lines_on_update(self) -> None:
        style = TerminalStyle(color=True, unicode=True)
        diff = "--- a\n+++ b\n-old\n+new\n"
        out = render_preview(diff, is_update=True, style=style)
        self.assertIn("Changes to config.toml:", out)
        self.assertIn("\x1b[31m-old\x1b[0m", out)
        self.assertIn("\x1b[32m+new\x1b[0m", out)

    def test_render_closing_multi_account_shows_only_first_example_with_note(self) -> None:
        style = TerminalStyle(color=False, unicode=True)
        out = render_closing(["Account One", "Account Two"], style)
        self.assertIn("Example using your first account", out)
        self.assertIn("repeat with any other configured account", out)
        self.assertIn('mailquery mailboxes --text --account "Account One"', out)
        self.assertNotIn("Account Two", out)

    def test_install_texts_support_ansi_and_ascii_fallback(self) -> None:
        ansi = TerminalStyle(color=True, unicode=True)
        ascii_plain = TerminalStyle(color=False, unicode=False)
        self.assertIn("\x1b[", mcp_install_text(style=ansi))
        self.assertIn("\x1b[", skill_install_text(style=ansi))
        self.assertNotIn("\u2014", mcp_install_text(style=ascii_plain))
        self.assertNotIn("\u2014", skill_install_text(style=ascii_plain))
