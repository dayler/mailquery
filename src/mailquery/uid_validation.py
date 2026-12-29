"""Early validation and typing of the native part of a prefixed uid.

The driver's pure ``parse_native_id`` runs before the application home exists,
before ``config.toml`` is read and before any store is opened.
"""

from __future__ import annotations

from typing import Any

from mailquery import uid as uid_module
from mailquery.errors import MailqueryError, sanitize_plugin_code

_USAGE_HINT = (
    "run `mailquery search` to find the uid of a message; every uid has the form "
    "'<driver>:<native_id>'"
)
_PLUGIN_FAILED_HINT = 'run "mailquery doctor" and check the driver entry for details'
_INVALID_LOG = "invalid uid part"
_HINT_MAX_BYTES = 300
_DETAIL_MAX_BYTES = 200
_UNSET: Any = object()


def declared_drivers_for(home: Any, registry: Any) -> frozenset[str]:
    """Drivers the configuration declares, for lazy uid validation.

    Reads ``config.toml`` without creating the home. An unreadable or invalid
    configuration yields an empty set so no plugin is loaded: the command
    reports the configuration error through its normal path.
    """
    from pathlib import Path

    from mailquery.config import app_home, declared_drivers, load_config

    try:
        home_path = Path(home) if home is not None else app_home()
        config = load_config(home_path, registry=registry)
    except (MailqueryError, OSError, RuntimeError):
        return frozenset()
    return frozenset(declared_drivers(config))


def show_target(uid: Any, driver: str | None) -> tuple[str, str]:
    """Driver and native id of a ``show`` uid, bare or already prefixed."""
    text = str(uid)
    if ":" in text:
        parsed = uid_module.parse_uid(text)
        return parsed.driver, parsed.native_id
    target = str(driver or "")
    if not target:
        parsed = uid_module.parse_uid(text)
        return parsed.driver, parsed.native_id
    return target, text


def parse_command_uid(
    raw: Any, registry: Any, *, declared: Any = None, home: Any = _UNSET
) -> tuple[str, Any]:
    """Validate a prefixed command uid before the home exists.

    Returns the driver and the native part as typed by the driver's
    ``parse_native_id``. A format error is ``E_USAGE``, an uninstalled driver
    ``E_DRIVER_UNKNOWN``; an ``invalid_uid``/``not_found`` reason of the driver
    is ``E_USAGE`` and any other failure is ``E_PLUGIN_FAILED``.

    When ``declared`` is given and the driver is not in it, the native part is
    returned unchanged without loading the driver: the caller reports the
    out-of-scope driver before any plugin is imported. ``home`` resolves the
    declared drivers from ``config.toml`` when ``declared`` is omitted.
    """
    if declared is None and home is not _UNSET:
        declared = declared_drivers_for(home, registry)
    parsed = uid_module.parse_uid(raw, is_installed=registry.is_installed)
    native_id = validate_native_part(
        registry, parsed.driver, parsed.native_id, declared=declared
    )
    return parsed.driver, native_id


def validate_native_part(
    registry: Any, driver: str, native_id: str, *, declared: Any = None
) -> Any:
    """Validate and type the native part with the loaded driver's static parser.

    The parser is read from the loaded entry point without opening the driver,
    so no home, configuration, store or cache is created. An entry point that
    exposes no parser passes the native part through unchanged.

    When ``declared`` is given and the driver is not in it, the driver is not
    loaded and the native part passes through unchanged.
    """
    if declared is not None and driver not in declared:
        return native_id
    loaded = registry.load(driver)
    parser = getattr(loaded, "parse_native_id", None)
    if not callable(parser):
        return native_id
    try:
        return parser(native_id)
    except MailqueryError:
        raise
    except Exception as exc:  # noqa: BLE001 - mapped to the core error protocol
        raise _native_error(exc, driver, native_id) from exc


def _native_error(exc: Exception, driver: str, native_id: str) -> MailqueryError:
    """Map a parser failure to the core error code and wording."""
    reason = getattr(exc, "reason", None)
    value = getattr(reason, "value", reason)
    detail = _field(getattr(exc, "detail", ""), _DETAIL_MAX_BYTES)
    hint = _field(getattr(exc, "hint", ""), _HINT_MAX_BYTES)
    if value in ("invalid_uid", "not_found"):
        message = f"invalid uid part {native_id!r}"
        if detail:
            message = f"{message}: {detail}"
        error = MailqueryError(
            "E_USAGE", message, hint or _USAGE_HINT, _INVALID_LOG
        )
    else:
        message = f"driver '{driver}' failed"
        if detail:
            message = f"{message}: {detail}"
        error = MailqueryError(
            "E_PLUGIN_FAILED",
            message,
            hint or _PLUGIN_FAILED_HINT,
            f"driver '{driver}' failed to validate the uid part",
        )
    plugin_code = sanitize_plugin_code(getattr(exc, "plugin_code", None))
    if plugin_code is not None:
        error.plugin_code = plugin_code  # type: ignore[attr-defined]
    return error


def _field(value: Any, max_bytes: int) -> str:
    """Sanitize one plugin error field and bound it to ``max_bytes`` UTF-8 bytes."""
    from mailquery.output import sanitize_text

    if not isinstance(value, str) or not value:
        return ""
    try:
        cleaned = sanitize_text(value)
    except Exception:  # noqa: BLE001 - a broken plugin string must not crash the core
        return ""
    cleaned = cleaned.replace("\n", " ").replace("\t", " ").strip()
    encoded = cleaned.encode("utf-8", "replace")
    if len(encoded) <= max_bytes:
        return cleaned
    return encoded[:max_bytes].decode("utf-8", "ignore")
