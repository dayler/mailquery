"""Stdlib-only terminal styling helpers for human-facing CLI commands.

Formatting degrades gracefully: ANSI colors are enabled only when stdout is a
TTY and ``NO_COLOR`` is unset, and Unicode box/status glyphs fall back to
ASCII when the stream encoding cannot represent them.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Any

_RESET = "\x1b[0m"
_BOLD = "\x1b[1m"
_DIM = "\x1b[2m"
_RED = "\x1b[31m"
_GREEN = "\x1b[32m"
_YELLOW = "\x1b[33m"
_CYAN = "\x1b[36m"
_BOLD_CYAN = "\x1b[1;36m"

_UNICODE_PROBE = "═─✓✗!•·→"
_DEFAULT_RULE_WIDTH = 64


def _stream_isatty(stream: Any) -> bool:
    isatty = getattr(stream, "isatty", None)
    try:
        return bool(isatty()) if callable(isatty) else False
    except (OSError, ValueError):
        return False


def _enable_windows_vt(stream: Any) -> bool:
    """Enable virtual terminal processing on Windows consoles when available."""
    if os.environ.get("WT_SESSION") or os.environ.get("ANSICON"):
        return True
    try:
        import ctypes
        import msvcrt

        handle = msvcrt.get_osfhandle(stream.fileno())
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        vt_flag = 0x0004
        if mode.value & vt_flag:
            return True
        return bool(kernel32.SetConsoleMode(handle, mode.value | vt_flag))
    except (AttributeError, ImportError, OSError, ValueError):
        return False


def supports_color(stream: Any) -> bool:
    """Return True when ANSI styling should be emitted to ``stream``."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM", "").strip().lower() == "dumb":
        return False
    if not _stream_isatty(stream):
        return False
    if sys.platform == "win32":
        return _enable_windows_vt(stream)
    return True


def supports_unicode(stream: Any) -> bool:
    """Return True when ``stream`` can encode Unicode status and rule glyphs."""
    encoding = getattr(stream, "encoding", None)
    if not encoding:
        return True
    try:
        _UNICODE_PROBE.encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


@dataclass(frozen=True)
class TerminalStyle:
    """Immutable formatter bound to color and glyph capabilities."""

    color: bool = False
    unicode: bool = True

    @classmethod
    def for_stream(
        cls,
        stream: Any,
        *,
        color: bool | None = None,
        unicode: bool | None = None,
    ) -> TerminalStyle:
        """Build a style matched to ``stream``'s TTY and encoding support."""
        return cls(
            color=supports_color(stream) if color is None else color,
            unicode=supports_unicode(stream) if unicode is None else unicode,
        )

    @property
    def check_mark(self) -> str:
        return "✓" if self.unicode else "[ok]"

    @property
    def cross_mark(self) -> str:
        return "✗" if self.unicode else "[x]"

    @property
    def warn_mark(self) -> str:
        return "!" if self.unicode else "[!]"

    @property
    def bullet(self) -> str:
        return "•" if self.unicode else "-"

    @property
    def dot(self) -> str:
        return "·" if self.unicode else "-"

    @property
    def arrow(self) -> str:
        return "→" if self.unicode else "->"

    @property
    def rule_char(self) -> str:
        return "─" if self.unicode else "-"

    @property
    def heavy_rule_char(self) -> str:
        return "═" if self.unicode else "="

    def _wrap(self, code: str, text: str) -> str:
        if not self.color or not text:
            return text
        return f"{code}{text}{_RESET}"

    def bold(self, text: str) -> str:
        return self._wrap(_BOLD, text)

    def dim(self, text: str) -> str:
        return self._wrap(_DIM, text)

    def heading(self, text: str) -> str:
        return self._wrap(_BOLD_CYAN, text)

    def command(self, text: str) -> str:
        return self._wrap(_CYAN, text)

    def success(self, text: str) -> str:
        return self._wrap(_GREEN, text)

    def warning(self, text: str) -> str:
        return self._wrap(_YELLOW, text)

    def error(self, text: str) -> str:
        return self._wrap(_RED, text)

    def rule(self, width: int = _DEFAULT_RULE_WIDTH, *, heavy: bool = False) -> str:
        char = self.heavy_rule_char if heavy else self.rule_char
        return self.dim(char * width)

    def labeled_rule(self, label: str, width: int = _DEFAULT_RULE_WIDTH) -> str:
        """Render a horizontal rule containing a short header label."""
        prefix = f"{self.rule_char * 3} {label} "
        tail = max(3, width - len(prefix))
        return self.dim(prefix + (self.rule_char * tail))

    def banner(self, title: str, width: int = _DEFAULT_RULE_WIDTH) -> str:
        """Render a top-level title followed by a heavy rule."""
        return f"{self.bold(title)}\n{self.rule(width, heavy=True)}\n"

    def step(self, number: int, total: int, title: str) -> str:
        """Render a numbered section header."""
        return f"\n{self.heading(f'Step {number}/{total} {self.dot} {title}')}\n"

    def ok(self, text: str) -> str:
        return f"{self.success(self.check_mark)} {text}"

    def fail(self, text: str) -> str:
        return f"{self.error(self.cross_mark)} {text}"

    def warn(self, text: str) -> str:
        return f"{self.warning(self.warn_mark)} {text}"

    def prompt_block(
        self,
        prompt_text: str,
        *,
        label: str = "Prompt (copy & paste into your AI agent)",
        indent: str = "",
        width: int = _DEFAULT_RULE_WIDTH,
    ) -> str:
        """Frame a copy-paste prompt with top and bottom horizontal rules only."""
        lines = prompt_text.rstrip("\n").splitlines()
        body = "\n".join(f"{indent}{line}" for line in lines)
        top = f"{indent}{self.labeled_rule(label, width=width)}"
        bottom = f"{indent}{self.rule(width=width)}"
        return f"{top}\n{body}\n{bottom}\n"
