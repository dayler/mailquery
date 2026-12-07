"""Read static resources embedded in the installed package."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

DATA_PACKAGE = "mailquery.data"
CONFIG_EXAMPLE_NAME = "config.example.toml"
SKILL_NAME = "SKILL.md"
_PACKAGE_REFERENCE = f"package:{DATA_PACKAGE}/{SKILL_NAME}"


def _read(name: str) -> str:
    """Return the UTF-8 text of the resource ``name`` inside the data package."""
    return resources.files(DATA_PACKAGE).joinpath(name).read_text(encoding="utf-8")


def read_config_example() -> str:
    """Return the embedded example configuration as UTF-8 text."""
    return _read(CONFIG_EXAMPLE_NAME)


def read_skill_markdown() -> str:
    """Return the embedded harness skill document as UTF-8 text."""
    return _read(SKILL_NAME)


def skill_resource_path() -> str:
    """Return the filesystem path of the embedded skill document.

    When the package is loaded from an archive rather than a directory, the
    resource has no filesystem path and a ``package:`` reference is returned.
    """
    path = resources.files(DATA_PACKAGE).joinpath(SKILL_NAME)
    if isinstance(path, Path):
        return str(path)
    return _PACKAGE_REFERENCE