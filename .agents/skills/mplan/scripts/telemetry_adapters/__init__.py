"""Telemetry adapter registry for session-telemetry.py."""
from . import claude, codex, dsh

ADAPTERS = {
    "dsh": dsh,
    "claude": claude,
    "codex": codex,
}

__all__ = ["ADAPTERS", "dsh", "claude", "codex"]
