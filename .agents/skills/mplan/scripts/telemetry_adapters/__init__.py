"""Telemetry adapter registry for session-telemetry.py."""
from . import claude, codex, dsh, qwen

ADAPTERS = {
    "qwen": qwen,
    "dsh": dsh,
    "claude": claude,
    "codex": codex,
}

__all__ = ["ADAPTERS", "qwen", "dsh", "claude", "codex"]