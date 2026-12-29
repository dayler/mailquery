"""Atomic writer and in-memory validator for ``~/.mailquery/config.toml``.

The module renders a configuration document to deterministic TOML, validates
the resulting text in memory and writes it while keeping a timestamped backup
and ``0600`` permissions. Writes go through a temporary file in the same
directory and an atomic replacement. Only ``config.toml`` and its ``.bak-*``
copies are read or written: plugin stores such as ``<driver>.toml`` are never
touched.
"""

from __future__ import annotations

import difflib
import os
import tempfile
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from mailquery import config as _config
from mailquery._platform import chmod_private_dir, chmod_private_file, fchmod_private
from mailquery.config import CONFIG_FILENAME, Config
from mailquery.errors import config_error

_BOOL_TRUE = ("true", "yes", "1", "on")
_BOOL_FALSE = ("false", "no", "0", "off")
_SECTION_ORDER = (
    "commands", "runtime", "logging", "search", "new", "attachments", "content", "lock",
)
_SCOPE_SECTION = "scope"
_COMMAND_TABLES = ("search", "new", "attachments", "mcp")
_RUNTIME_TABLES = ("logging", "lock", "telemetry")
_TABLE_CHILDREN = {"commands": _COMMAND_TABLES, "runtime": _RUNTIME_TABLES}
_BODY_KEYS = {
    "commands": ("url_display",),
    "commands.search": _config.SEARCH_KEYS,
    "commands.new": _config.NEW_KEYS,
    "commands.attachments": _config.ATTACHMENTS_KEYS,
    "commands.mcp": _config.MCP_KEYS,
    "runtime": (),
    "runtime.logging": _config.LOG_KEYS,
    "runtime.lock": _config.LOCK_KEYS,
    "runtime.telemetry": _config.TELEMETRY_KEYS,
    "logging": _config.LOG_KEYS,
    "search": _config.SEARCH_KEYS,
    "new": _config.NEW_KEYS,
    "attachments": _config.ATTACHMENTS_KEYS,
    "content": _config.CONTENT_KEYS,
    "lock": _config.LOCK_KEYS,
}


def _invalid(message: str, hint: str, log: str = "invalid configuration"):
    return config_error(message, hint, log)


@dataclass(frozen=True)
class ConfigKey:
    """One scalar configuration key accepted by ``get``/``set``.

    ``root`` is the top-level table (``commands`` or ``runtime``), ``table`` the
    subtable that holds the key (empty for a direct scalar) and ``name`` the key
    inside it. ``kind`` selects the parser; ``minimum``, ``maximum`` and
    ``choices`` bound the accepted values; ``default`` applies when the key is
    absent.
    """

    root: str
    table: str
    name: str
    kind: str
    default: Any
    minimum: Any = None
    maximum: Any = None
    choices: tuple[str, ...] = ()

    @property
    def parts(self) -> tuple[str, ...]:
        return (self.root, self.table, self.name) if self.table else (self.root, self.name)

    @property
    def dotted(self) -> str:
        return ".".join(self.parts)

    @property
    def config_attr(self) -> str:
        """Validated-config attribute that stores the key."""
        if self.root == "commands":
            return self.table or "content"
        return self.table


def _key(root, table, name, kind, default, minimum=None, maximum=None, choices=()):
    return ConfigKey(root, table, name, kind, default, minimum, maximum, choices)


_KEY_SPECS = (
    _key("commands", "", "url_display", "str", _config.DEFAULT_URL_DISPLAY,
         choices=_config.URL_DISPLAY_MODES),
    _key("commands", "search", "default_limit", "int", _config.DEFAULT_SEARCH_LIMIT,
         _config.MIN_SEARCH_LIMIT, _config.MAX_SEARCH_LIMIT),
    _key("commands", "search", "max_scan", "int", _config.DEFAULT_SEARCH_MAX_SCAN,
         _config.MIN_SEARCH_MAX_SCAN, _config.MAX_SEARCH_MAX_SCAN),
    _key("commands", "search", "max_age", "max_age", _config.DEFAULT_SEARCH_MAX_AGE),
    _key("commands", "search", "allow_include_mailbox", "bool",
         _config.DEFAULT_SEARCH_ALLOW_INCLUDE_MAILBOX),
    _key("commands", "new", "default_limit", "int", _config.DEFAULT_NEW_LIMIT,
         _config.MIN_NEW_LIMIT, _config.MAX_NEW_LIMIT),
    _key("commands", "new", "lookback", "duration", _config.DEFAULT_LOOKBACK),
    _key("commands", "attachments", "enabled", "bool",
         _config.DEFAULT_ATTACHMENTS_ENABLED),
    _key("commands", "attachments", "max_file_size_mb", "int",
         _config.DEFAULT_MAX_FILE_SIZE_MB, _config.MIN_MAX_FILE_SIZE_MB,
         _config.MAX_MAX_FILE_SIZE_MB),
    _key("commands", "attachments", "max_total_size_mb", "int",
         _config.DEFAULT_MAX_TOTAL_SIZE_MB, _config.MIN_MAX_TOTAL_SIZE_MB,
         _config.MAX_MAX_TOTAL_SIZE_MB),
    _key("commands", "attachments", "max_count", "int", _config.DEFAULT_MAX_COUNT,
         _config.MIN_MAX_COUNT, _config.MAX_MAX_COUNT),
    _key("commands", "attachments", "timeout_seconds", "int",
         _config.DEFAULT_ATTACHMENT_TIMEOUT_SECONDS,
         _config.MIN_ATTACHMENT_TIMEOUT_SECONDS, _config.MAX_ATTACHMENT_TIMEOUT_SECONDS),
    _key("commands", "mcp", "max_bytes", "int", _config.DEFAULT_MCP_MAX_BYTES,
         _config.MIN_MCP_MAX_BYTES, _config.MAX_MCP_MAX_BYTES),
    _key("runtime", "logging", "level", "str", _config.DEFAULT_LOG_LEVEL,
         choices=_config.LOG_LEVELS),
    _key("runtime", "logging", "max_size_mb", "int", _config.DEFAULT_MAX_SIZE_MB,
         _config.MIN_MAX_SIZE_MB, _config.MAX_MAX_SIZE_MB),
    _key("runtime", "logging", "json", "bool", False),
    _key("runtime", "lock", "retries", "int", _config.DEFAULT_LOCK_RETRIES,
         _config.MIN_LOCK_RETRIES, _config.MAX_LOCK_RETRIES),
    _key("runtime", "lock", "initial_delay_ms", "int",
         _config.DEFAULT_LOCK_INITIAL_DELAY_MS, _config.MIN_LOCK_INITIAL_DELAY_MS,
         _config.MAX_LOCK_INITIAL_DELAY_MS),
    _key("runtime", "lock", "backoff_factor", "float",
         _config.DEFAULT_LOCK_BACKOFF_FACTOR, _config.MIN_LOCK_BACKOFF_FACTOR,
         _config.MAX_LOCK_BACKOFF_FACTOR),
)

#: Scalar keys accepted by ``get``/``set``, keyed by their dotted path.
CONFIG_KEYS: dict[str, ConfigKey] = {spec.dotted: spec for spec in _KEY_SPECS}


def _legacy_path(spec: ConfigKey) -> str | None:
    """Two-segment path the key used before the three-root layout, if any."""
    if spec.root == "runtime":
        return f"{spec.table}.{spec.name}"
    if spec.table in ("search", "new", "attachments"):
        return f"{spec.table}.{spec.name}"
    if not spec.table:
        return f"content.{spec.name}"
    return None


_LEGACY_KEY_PATHS = {
    path: spec.dotted for spec in _KEY_SPECS if (path := _legacy_path(spec)) is not None
}


def _exact_key(key: Any) -> ConfigKey | None:
    try:
        return CONFIG_KEYS[key]
    except (KeyError, TypeError):
        return None


def _legacy_target(key: Any) -> str | None:
    if not isinstance(key, str):
        return None
    return _LEGACY_KEY_PATHS.get(key)


def _resolve_config_key(key: Any, *, allow_legacy: bool) -> ConfigKey:
    spec = _exact_key(key)
    if spec is not None:
        return spec
    target = _legacy_target(key)
    if target is not None:
        if allow_legacy:
            return CONFIG_KEYS[target]
        raise _invalid(
            f"configuration key {key!r} uses the former layout",
            f"use {target} instead",
            "configuration key moved",
        )
    valid = ", ".join(sorted(CONFIG_KEYS))
    raise _invalid(
        f"unknown configuration key: {key!r}",
        f"use one of the documented keys: {valid}",
        "unknown configuration key",
    )


def lookup_config_key(key: str) -> ConfigKey:
    """Return the catalog entry for ``key`` or raise ``E_CONFIG_INVALID``.

    A two-segment key from the former layout raises with a hint that names its
    current dotted path.
    """
    return _resolve_config_key(key, allow_legacy=False)


def get_effective_value(config: Config, key: str) -> Any:
    """Return the effective value of ``key`` from a validated ``Config``."""
    spec = lookup_config_key(key)
    return getattr(getattr(config, spec.config_attr), spec.name)


def parse_scalar_text(key: str, text: str) -> Any:
    """Parse a textual value for ``key`` and validate its type and range.

    Returns the typed value and raises ``E_CONFIG_INVALID`` for an unknown
    key, an unparsable value or one outside the documented range. A
    two-segment key from the former layout resolves to its current path.
    """
    spec = _resolve_config_key(key, allow_legacy=True)
    raw = text.strip() if isinstance(text, str) else text
    if spec.kind == "bool":
        lowered = str(raw).strip().lower()
        if lowered in _BOOL_TRUE:
            return True
        if lowered in _BOOL_FALSE:
            return False
        raise _invalid(f"{spec.dotted} must be a boolean: {text!r}", "use true or false")
    if spec.kind in ("int", "float"):
        value = _coerce_number(spec, raw, text)
        _check_range(spec, value)
        return value
    if spec.kind == "str":
        if not isinstance(raw, str) or raw not in spec.choices:
            choices = ", ".join(spec.choices)
            raise _invalid(
                f"{spec.dotted} must be one of {choices} (got {text!r})",
                f"use one of: {choices}",
            )
        return raw
    if spec.kind == "duration":
        text, _ = _coerce_text(
            spec, raw, _config.parse_duration, "has an invalid duration",
            'use a number followed by "min", "h" or "d" (valid range 1min..1d)',
        )
        return text
    if spec.kind == "max_age":
        text, _ = _coerce_text(
            spec, raw, _config._parse_max_age, "has an invalid value",
            'use "none" or "<N><unit>" with unit d, w, mo or y (1d..100y)',
        )
        return text
    raise _invalid(
        f"unsupported configuration kind for {spec.dotted}: {spec.kind}",
        "report this internal catalog error",
    )


def _coerce_number(spec: ConfigKey, raw: Any, original: Any) -> Any:
    if isinstance(raw, bool):
        raise _type_error(spec, original)
    try:
        return int(raw) if spec.kind == "int" else float(raw)
    except (TypeError, ValueError):
        raise _type_error(spec, original) from None


def _type_error(spec: ConfigKey, original: Any):
    return _invalid(f"{spec.dotted} has an invalid type: {original!r}", f"use a {spec.kind} value")


def _check_range(spec: ConfigKey, value: Any) -> None:
    if not spec.minimum <= value <= spec.maximum:
        raise _invalid(
            f"{spec.dotted} out of range: {value}",
            f"valid range: {spec.minimum}..{spec.maximum}",
        )


def _coerce_text(spec: ConfigKey, raw: Any, parser, message: str, hint: str):
    if not isinstance(raw, str):
        raise _type_error(spec, raw)
    try:
        parsed = parser(raw)
    except Exception as exc:  # the parser raises E_CONFIG_INVALID with its own hint
        raise _invalid(f"{spec.dotted} {message}: {raw!r}", hint) from exc
    return raw.strip(), parsed


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

_STRING_ESCAPES = {
    "\\": "\\\\", '"': '\\"', "\b": "\\b", "\t": "\\t",
    "\n": "\\n", "\f": "\\f", "\r": "\\r",
}


def _toml_string(value: str) -> str:
    parts = ['"']
    for char in value:
        escape = _STRING_ESCAPES.get(char)
        if escape is not None:
            parts.append(escape)
        elif ord(char) < 0x20 or ord(char) == 0x7F:
            parts.append(f"\\u{ord(char):04X}")
        else:
            parts.append(char)
    parts.append('"')
    return "".join(parts)


def _toml_key(key: Any) -> str:
    if isinstance(key, str) and key and all(char.isalnum() or char in "_-" for char in key):
        return key
    return _toml_string(str(key))


def _toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        rendered = repr(value)
        return rendered if "." in rendered or "e" in rendered.lower() else f"{rendered}.0"
    if isinstance(value, str):
        return _toml_string(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    raise _invalid(
        f"cannot render a TOML value of type {type(value).__name__}: {value!r}",
        "use strings, booleans, numbers or arrays",
    )


def _render_body(
    lines: list[str], order_key: str, table: Mapping[str, Any], *, scalars_only: bool = False
) -> None:
    canonical = _BODY_KEYS.get(order_key, ())
    ordered = [name for name in canonical if name in table]
    ordered.extend(name for name in table if name not in ordered)
    for name in ordered:
        value = table[name]
        if scalars_only and isinstance(value, Mapping):
            continue
        lines.append(f"{_toml_key(name)} = {_toml_value(value)}")


def _table_header(parts: tuple[str, ...]) -> str:
    return ".".join(_toml_key(part) for part in parts)


def _nested_children(root: str, table: Mapping[str, Any]) -> list[str]:
    children: list[str] = []
    for name in _TABLE_CHILDREN.get(root, ()):
        if name not in table:
            continue
        if not isinstance(table[name], Mapping):
            raise _invalid(
                f"[{root}.{name}] must be a TOML table",
                "declare its keys below the table header",
            )
        children.append(name)
    children.extend(
        name for name, value in table.items()
        if isinstance(value, Mapping) and name not in children
    )
    return children


def _render_table(
    lines: list[str], parts: tuple[str, ...], table: Any, *, scoped: bool = False
) -> None:
    if not isinstance(table, Mapping):
        raise _invalid(
            f"[{_table_header(parts)}] must be a TOML table",
            "define its keys below the section header",
        )
    if scoped:
        for account, block in table.items():
            if not isinstance(block, Mapping):
                raise _invalid(
                    f"[{_table_header((*parts, account))}] must be a table",
                    "declare each account as its own table",
                )
            lines.append(f"[{_table_header((*parts, account))}]")
            _render_body(lines, "", block)
            lines.append("")
        return
    lines.append(f"[{_table_header(parts)}]")
    root = parts[0]
    if len(parts) == 1 and root in _TABLE_CHILDREN:
        _render_body(lines, root, table, scalars_only=True)
        for child in _nested_children(root, table):
            _render_table(lines, (*parts, child), table[child])
    else:
        _render_body(lines, ".".join(parts) if len(parts) > 1 else parts[0], table)
    lines.append("")


def render_config_toml(doc: Mapping[str, Any]) -> str:
    """Render a configuration document to deterministic TOML text.

    Scalar root keys come first, then the known sections in a fixed order,
    with ``[scope."<account>"]`` blocks last. Inside ``[commands]`` and
    ``[runtime]`` the direct scalar keys come before their subtables, so the
    document is valid TOML. Section keys follow the catalog order; account and
    mailbox names are quoted and escaped.
    """
    if not isinstance(doc, Mapping):
        raise _invalid(
            "configuration document must be a table", "pass a mapping of sections to values"
        )
    lines: list[str] = []
    for key, value in doc.items():
        if not isinstance(value, Mapping):
            lines.append(f"{_toml_key(key)} = {_toml_value(value)}")
    if lines:
        lines.append("")
    tables = [name for name in _SECTION_ORDER if name in doc]
    tables.extend(
        name for name, value in doc.items()
        if isinstance(value, Mapping) and name not in tables
    )
    if _SCOPE_SECTION in tables:
        tables.remove(_SCOPE_SECTION)
        tables.append(_SCOPE_SECTION)
    for name in tables:
        _render_table(lines, (name,), doc[name], scoped=(name == _SCOPE_SECTION))
    text = "\n".join(lines).rstrip("\n")
    return f"{text}\n" if text else "\n"


# --------------------------------------------------------------------------- #
# Loading and validation
# --------------------------------------------------------------------------- #


def load_raw_config(home: Path) -> dict[str, Any]:
    """Return ``config.toml`` as a mapping; a missing file yields ``{}``.

    Invalid TOML or an unreadable file raises ``E_CONFIG_INVALID``; no other
    file under ``home`` is opened.
    """
    path = Path(home) / CONFIG_FILENAME
    try:
        with path.open("rb") as handle:
            data: Any = tomllib.load(handle)
    except FileNotFoundError:
        return {}
    except tomllib.TOMLDecodeError as exc:
        raise _invalid(
            f"invalid TOML in {path}: {exc}",
            "fix the TOML syntax; quote keys with spaces, dots or parentheses, "
            'e.g. [scope."iCloud (user@example.com)"]',
            "invalid TOML in config.toml",
        ) from exc
    except OSError as exc:
        raise _invalid(
            f"cannot read {path}: {exc.strerror or exc}",
            f"check that {path} is a readable file with mode 0600",
            "cannot read config.toml",
        ) from exc
    if not isinstance(data, dict):
        raise _invalid("config.toml must contain a TOML table", "check the file syntax")
    return data


def validate_config_text(
    text: str, *, home: Path | None = None, registry: Any = None
) -> Config:
    """Parse and validate configuration text in memory.

    The text goes through the same strict rules as the loader and any error
    raises ``E_CONFIG_INVALID``; nothing is read from or written to disk.
    """
    if not isinstance(text, str):
        raise _invalid(
            "configuration text must be a string", "render the document before validating it"
        )
    try:
        data: Any = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise _invalid(f"invalid TOML: {exc}", "fix the TOML syntax before writing") from exc
    if not isinstance(data, dict):
        raise _invalid("configuration text must be a TOML table", "check the document syntax")
    target_home = Path(home) if home is not None else _config.app_home()
    return _config._parse_config(target_home, data, registry)


# --------------------------------------------------------------------------- #
# Atomic writing
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class WriteResult:
    """Outcome of :func:`apply_config_change`.

    ``changed`` is ``False`` for identical bytes or an empty dry run;
    ``preview`` carries the dry-run text or diff and ``backup_path`` the
    created copy, if any.
    """

    changed: bool
    preview: str | None = None
    backup_path: Path | None = None


def apply_config_change(
    home: Path,
    new_text: str,
    *,
    dry_run: bool = False,
    registry: Any | None = None,
) -> WriteResult:
    """Validate ``new_text`` and write it atomically when it changes the file.

    Validation runs in memory before any filesystem access. Identical bytes
    return ``changed=False`` without a backup or an ``mtime`` update. A dry run
    returns the full text (new file) or a unified diff (existing file) and
    stops. Otherwise the home directory is ensured with mode ``0700``, the
    previous content is copied to a timestamped backup with mode ``0600`` and
    the new text is written through a temporary file and ``os.replace``.
    """
    home_path = Path(home)
    path = home_path / CONFIG_FILENAME
    validate_config_text(new_text, home=home_path, registry=registry)
    current = _read_existing(path)
    new_bytes = new_text.encode("utf-8")
    if current is not None and current == new_bytes:
        return WriteResult(changed=False)
    if dry_run:
        preview = new_text if current is None else _unified_diff(path, current, new_text)
        return WriteResult(changed=True, preview=preview)
    _ensure_home(home_path)
    backup_path = _write_backup(path, current) if current is not None else None
    _atomic_write(path, new_bytes)
    return WriteResult(changed=True, backup_path=backup_path)


def _read_existing(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise _invalid(
            f"cannot read {path}: {exc.strerror or exc}",
            "check that the file is readable and is not a directory",
            "cannot read config.toml",
        ) from exc


def _unified_diff(path: Path, current: bytes, new_text: str) -> str:
    old_text = current.decode("utf-8", errors="replace")
    return "".join(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"{path} (current)",
            tofile=f"{path} (new)",
            lineterm="\n",
        )
    )


def _ensure_home(home: Path) -> None:
    try:
        home.mkdir(parents=True, exist_ok=True)
        chmod_private_dir(home)
    except OSError as exc:
        raise _invalid(
            f"cannot prepare {home}: {exc.strerror or exc}",
            "check the directory permissions",
            "cannot prepare configuration directory",
        ) from exc


def _write_backup(path: Path, data: bytes) -> Path:
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    backup = path.with_name(f"{path.name}.bak-{stamp}")
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0)
        descriptor = os.open(backup, flags, 0o600)
        try:
            fchmod_private(descriptor)
            os.write(descriptor, data)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError as exc:
        raise _invalid(
            f"cannot create backup {backup}: {exc.strerror or exc}",
            "check the free space and permissions of the directory",
            "cannot create configuration backup",
        ) from exc
    return backup


def _atomic_write(path: Path, data: bytes) -> None:
    home = path.parent
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(home))
    except OSError as exc:
        raise _invalid(
            f"cannot create a temporary file in {home}: {exc.strerror or exc}",
            "check the free space and permissions of the directory",
            "cannot write config.toml",
        ) from exc
    temporary_path = Path(temporary)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        chmod_private_file(temporary_path)
        os.replace(temporary_path, path)
    except OSError as exc:
        try:
            temporary_path.unlink()
        except OSError:
            pass
        raise _invalid(
            f"cannot write {path}: {exc.strerror or exc}",
            "check the free space and permissions of the directory",
            "cannot write config.toml",
        ) from exc
