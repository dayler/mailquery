"""mailquery - read-only CLI access to local mail clients.

The package never writes to a mail store: client access is provided by plugins
registered through the ``mailquery.backends`` entry point group, and every read
goes through their read-only drivers. All state, logs, locks and temporaries
live under ``~/.mailquery``.
"""

from __future__ import annotations

__version__ = "3.0.0a9"

__all__ = ["__version__"]
