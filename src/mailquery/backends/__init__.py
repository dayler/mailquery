"""Compatibility shim for legacy backend imports.

Drivers are discovered and loaded through the ``mailquery.backends`` entry
points by :class:`mailquery.backends.registry.BackendRegistry`. Legacy callers
that still import ``get_backend`` or ``backend_class`` from this package get a
``RuntimeError`` when they call them; importing this package touches no
configuration module and no backend implementation.
"""

from __future__ import annotations

from typing import Any


def _selection_removed(name: str) -> Any:
    raise RuntimeError(
        f"mailquery.backends.{name} was removed; select drivers through "
        "BackendRegistry entry-point discovery"
    )


def backend_class(*args: Any, **kwargs: Any) -> Any:
    """Legacy backend-selection helper: raises ``RuntimeError``."""
    return _selection_removed("backend_class")


def get_backend(*args: Any, **kwargs: Any) -> Any:
    """Legacy backend-selection helper: raises ``RuntimeError``."""
    return _selection_removed("get_backend")


__all__ = ["backend_class", "get_backend"]
