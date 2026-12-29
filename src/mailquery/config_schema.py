"""Configuration schema for ``~/.mailquery/config.toml``.

Defines the three domain roots of the file (``[scope]``, ``[commands]`` and
``[runtime]``), their closed schemas and value ranges, the configuration
dataclasses, and the strict parser that turns a decoded TOML document into a
:class:`Config`. A document that declares one of the former flat sections
(``[search]``, ``[new]``, ``[attachments]``, ``[content]``, ``[logging]`` or
``[lock]``) is rejected with a hint that names its new location.

The parser never opens an account store: it validates every ``[scope]`` key and
delegates driver checks to an injected registry.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Sequence

from mailquery.errors import MailqueryError, config_error
from mailquery.uid import driver_unknown, is_valid_driver

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery.backends.registry import BackendRegistry

LOG_LEVELS = ("error", "warning", "info", "debug")

CONFIG_FILENAME = "config.toml"
APP_HOME_SUBDIRS = ("logs", "locks", "tmp")
DEFAULT_APP_HOME_DIRNAME = ".mailquery"

DEFAULT_LOG_LEVEL = "info"
DEFAULT_MAX_SIZE_MB = 10
MIN_MAX_SIZE_MB = 1
MAX_MAX_SIZE_MB = 1024
LOG_KEYS = ("level", "max_size_mb", "json")

DEFAULT_SEARCH_LIMIT = 20
DEFAULT_SEARCH_MAX_SCAN = 5000
DEFAULT_SEARCH_MAX_AGE = "1y"
DEFAULT_SEARCH_MAX_AGE_SECONDS = 365 * 86400
DEFAULT_SEARCH_ALLOW_INCLUDE_MAILBOX = False
MIN_SEARCH_LIMIT = 1
MAX_SEARCH_LIMIT = 200
MIN_SEARCH_MAX_SCAN = 100
MAX_SEARCH_MAX_SCAN = 50000
MIN_SEARCH_MAX_AGE_SECONDS = 86400  # 1 day
MAX_SEARCH_MAX_AGE_SECONDS = 100 * 365 * 86400  # 100 years
SEARCH_KEYS = ("default_limit", "max_scan", "max_age", "allow_include_mailbox")

DEFAULT_NEW_LIMIT = 100
DEFAULT_LOOKBACK = "10min"
MIN_NEW_LIMIT = 1
MAX_NEW_LIMIT = 500
NEW_KEYS = ("default_limit", "lookback")

DEFAULT_ATTACHMENTS_ENABLED = True
DEFAULT_MAX_FILE_SIZE_MB = 100
DEFAULT_MAX_TOTAL_SIZE_MB = 200
DEFAULT_MAX_COUNT = 50
MIN_MAX_FILE_SIZE_MB = 1
MAX_MAX_FILE_SIZE_MB = 500
MIN_MAX_TOTAL_SIZE_MB = 1
MAX_MAX_TOTAL_SIZE_MB = 1024
MIN_MAX_COUNT = 1
MAX_MAX_COUNT = 500
DEFAULT_ATTACHMENT_TIMEOUT_SECONDS = 60
MIN_ATTACHMENT_TIMEOUT_SECONDS = 10
MAX_ATTACHMENT_TIMEOUT_SECONDS = 600
ATTACHMENTS_KEYS = (
    "enabled",
    "max_file_size_mb",
    "max_total_size_mb",
    "max_count",
    "timeout_seconds",
)

DEFAULT_URL_DISPLAY = "neutralize"
URL_DISPLAY_MODES = ("neutralize", "keep", "strip")
CONTENT_KEYS = ("url_display",)

DEFAULT_LOCK_RETRIES = 5
MIN_LOCK_RETRIES = 0
MAX_LOCK_RETRIES = 10
DEFAULT_LOCK_INITIAL_DELAY_MS = 150
MIN_LOCK_INITIAL_DELAY_MS = 10
MAX_LOCK_INITIAL_DELAY_MS = 5000
DEFAULT_LOCK_BACKOFF_FACTOR = 2.0
MIN_LOCK_BACKOFF_FACTOR = 1
MAX_LOCK_BACKOFF_FACTOR = 10
LOCK_KEYS = ("retries", "initial_delay_ms", "backoff_factor")

DEFAULT_MCP_MAX_BYTES = 40000
MIN_MCP_MAX_BYTES = 4096
MAX_MCP_MAX_BYTES = 10_000_000
MCP_KEYS = ("max_bytes",)

MIN_LOOKBACK_SECONDS = 60  # 1 min
MAX_LOOKBACK_SECONDS = 86400  # 1 day

COMMANDS_KEYS = ("url_display", "search", "new", "attachments", "mcp")
RUNTIME_KEYS = ("logging", "lock", "telemetry")
TELEMETRY_KEYS = ("enabled", "format", "max_size_mb")
TELEMETRY_FORMATS = ("jsonl", "csv")
ROOT_KEYS = ("scope", "commands", "runtime")
LEGACY_KEYS = ("logging", "search", "new", "attachments", "content", "lock")
LEGACY_REPLACEMENTS = {
    "logging": "[runtime.logging]",
    "search": "[commands.search]",
    "new": "[commands.new]",
    "attachments": "[commands.attachments]",
    "content": "[commands].url_display",
    "lock": "[runtime.lock]",
}

_DURATION_RE = re.compile(r"^(\d+)(min|h|d)$")
_UNIT_SECONDS = {"min": 60, "h": 3600, "d": 86400}
_MAX_AGE_RE = re.compile(r"^(\d+)(d|w|mo|y)$", re.IGNORECASE)
_MAX_AGE_UNIT_SECONDS = {"d": 86400, "w": 7 * 86400, "mo": 30 * 86400, "y": 365 * 86400}


@dataclass(frozen=True)
class LoggingConfig:
    level: str = DEFAULT_LOG_LEVEL
    max_size_mb: int = DEFAULT_MAX_SIZE_MB
    json: bool = False


@dataclass(frozen=True)
class SearchConfig:
    default_limit: int = DEFAULT_SEARCH_LIMIT
    max_scan: int = DEFAULT_SEARCH_MAX_SCAN
    max_age: str = DEFAULT_SEARCH_MAX_AGE
    max_age_seconds: int | None = DEFAULT_SEARCH_MAX_AGE_SECONDS
    allow_include_mailbox: bool = DEFAULT_SEARCH_ALLOW_INCLUDE_MAILBOX


@dataclass(frozen=True)
class NewConfig:
    default_limit: int = DEFAULT_NEW_LIMIT
    lookback: str = DEFAULT_LOOKBACK
    lookback_seconds: int = 600


@dataclass(frozen=True)
class AttachmentsConfig:
    """``[commands.attachments]``: defaults, limits and the ``enabled`` switch."""

    enabled: bool = DEFAULT_ATTACHMENTS_ENABLED
    max_file_size_mb: int = DEFAULT_MAX_FILE_SIZE_MB
    max_total_size_mb: int = DEFAULT_MAX_TOTAL_SIZE_MB
    max_count: int = DEFAULT_MAX_COUNT
    timeout_seconds: int = DEFAULT_ATTACHMENT_TIMEOUT_SECONDS


@dataclass(frozen=True)
class ContentConfig:
    """How untrusted content is presented in the output."""

    url_display: str = DEFAULT_URL_DISPLAY


@dataclass(frozen=True)
class LockConfig:
    """``[runtime.lock]``: retries, first pause and growth factor of the run lock."""

    retries: int = DEFAULT_LOCK_RETRIES
    initial_delay_ms: int = DEFAULT_LOCK_INITIAL_DELAY_MS
    backoff_factor: float = DEFAULT_LOCK_BACKOFF_FACTOR


@dataclass(frozen=True)
class TelemetryConfig:
    """``[runtime.telemetry]``: opt-in local query logging settings."""

    enabled: bool = False
    format: str = "jsonl"
    max_size_mb: int = DEFAULT_MAX_SIZE_MB


@dataclass(frozen=True)
class McpConfig:
    """``[commands.mcp]``: byte cap applied by ``mcp serve`` when a call omits it."""

    max_bytes: int = DEFAULT_MCP_MAX_BYTES


@dataclass(frozen=True)
class ScopeEntry:
    """One ``[scope."<driver>:<cuenta>"]`` block exactly as written by the user.

    ``driver`` is the mandatory explicit prefix and ``account`` the reference
    inside that driver; ``key`` keeps the raw key for messages. ``account_ref``
    returns the account reference, so callers do not re-split the key.
    """

    key: str
    mailbox_list: tuple[str, ...] = ()
    driver: str = ""
    account: str = ""

    @property
    def account_ref(self) -> str:
        """Account reference within the driver (the key itself when no account was split)."""
        return self.account or self.key


@dataclass(frozen=True)
class Config:
    home: Path
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    new: NewConfig = field(default_factory=NewConfig)
    attachments: AttachmentsConfig = field(default_factory=AttachmentsConfig)
    content: ContentConfig = field(default_factory=ContentConfig)
    lock: LockConfig = field(default_factory=LockConfig)
    telemetry: TelemetryConfig = field(default_factory=TelemetryConfig)
    mcp: McpConfig = field(default_factory=McpConfig)
    scopes: tuple[ScopeEntry, ...] = ()

    @property
    def has_scopes(self) -> bool:
        return bool(self.scopes)


# --------------------------------------------------------------------------- #
# Strict parsing
# --------------------------------------------------------------------------- #


def parse_duration(value: str) -> int:
    """Parse a duration such as ``10min``/``2h``/``1d`` into seconds.

    Raises :class:`MailqueryError` (E_CONFIG_INVALID) for invalid values.
    """
    invalid = config_error(
        f"invalid duration: {value!r}",
        'use a number followed by a unit: "min", "h" or "d" '
        '(valid range 1min..1d, e.g. "10min", "2h", "1d")',
    )
    if not isinstance(value, str):
        raise invalid
    match = _DURATION_RE.match(value.strip())
    if match is None:
        raise invalid
    amount = int(match.group(1))
    seconds = amount * _UNIT_SECONDS[match.group(2)]
    if not MIN_LOOKBACK_SECONDS <= seconds <= MAX_LOOKBACK_SECONDS:
        raise config_error(
            f"duration out of range: {value!r}",
            'valid range: 1min..1d (e.g. "10min", "2h", "1d")',
        )
    return seconds


def _default_registry() -> "BackendRegistry":
    """A ``BackendRegistry`` over the installed entry points, imported lazily."""
    from mailquery.backends.registry import BackendRegistry

    return BackendRegistry()


def _parse_config(
    home: Path, data: dict[str, Any], registry: "BackendRegistry | None" = None
) -> Config:
    _reject_legacy_sections(data)
    for key in data:
        if key not in ROOT_KEYS:
            raise _unknown_top_level(key, data[key])

    commands = _parse_commands(data.get("commands"))
    runtime = _parse_runtime(data.get("runtime"))
    return Config(
        home=home,
        logging=_parse_logging(runtime.get("logging"), "[runtime.logging]"),
        search=_parse_search(commands.get("search"), "[commands.search]"),
        new=_parse_new(commands.get("new"), "[commands.new]"),
        attachments=_parse_attachments(commands.get("attachments"), "[commands.attachments]"),
        content=_parse_content_domain(commands),
        lock=_parse_lock(runtime.get("lock"), "[runtime.lock]"),
        telemetry=_parse_telemetry(runtime.get("telemetry"), "[runtime.telemetry]"),
        mcp=_parse_mcp(commands.get("mcp")),
        scopes=_parse_scopes(data.get("scope"), registry),
    )


def _parse_commands(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    table = _as_table(value, "[commands]")
    for key in table:
        if key not in COMMANDS_KEYS:
            raise _unknown_key("[commands]", COMMANDS_KEYS, key)
    return table


def _parse_runtime(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    table = _as_table(value, "[runtime]")
    for key in table:
        if key not in RUNTIME_KEYS:
            raise _unknown_key("[runtime]", RUNTIME_KEYS, key)
    return table


def _reject_legacy_sections(data: dict[str, Any]) -> None:
    """Reject each former flat top-level section with a hint to its new location."""
    for key in LEGACY_KEYS:
        if key in data:
            raise _legacy_section(key)


def _legacy_section(key: str) -> MailqueryError:
    return config_error(
        f"legacy top-level section [{key}] is not supported",
        f"[{key}] moved to {LEGACY_REPLACEMENTS[key]}",
    )


def _parse_content_domain(commands: dict[str, Any]) -> ContentConfig:
    """``url_display`` lives in ``[commands]``."""
    if "url_display" not in commands:
        return ContentConfig()
    return ContentConfig(
        url_display=_parse_url_display(commands["url_display"], "[commands].url_display")
    )


def _unknown_top_level(key: str, value: Any) -> MailqueryError:
    if isinstance(value, dict):
        return config_error(
            f"unknown top-level section [{key}]",
            'account blocks must be declared as [scope."<account-id>"]; only '
            "[scope.*], [commands] and [runtime] are allowed",
            "unknown top-level section in config.toml",
        )
    return config_error(
        f"unknown top-level key {key!r}",
        "only [scope.*], [commands] and [runtime] are allowed; place former "
        "sections such as [logging] under their new root; see docs/config.example.toml",
        "unknown top-level key in config.toml",
    )


def _as_table(value: Any, display: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise config_error(
            f"{display} must be a TOML table",
            f"write it as a table, e.g. {display} with its keys indented below",
        )
    return value


def _unknown_key(display: str, allowed: Sequence[str], key: str) -> MailqueryError:
    allowed_text = ", ".join(allowed) if allowed else "none"
    return config_error(
        f"unknown key {display}.{key}",
        f"remove it; allowed keys in this table: {allowed_text}",
    )


def _parse_int(
    table: dict[str, Any],
    *,
    display: str,
    key: str,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise config_error(
            f"{display}.{key} must be an integer",
            f"set {key} to an integer between {minimum} and {maximum}",
        )
    if not minimum <= value <= maximum:
        raise config_error(
            f"{display}.{key} out of range: {value}",
            f"valid range: {minimum}..{maximum}",
        )
    return value


def _parse_number(
    table: dict[str, Any],
    *,
    display: str,
    key: str,
    default: float,
    minimum: int,
    maximum: int,
) -> float:
    """Read an integer or decimal value within ``minimum..maximum`` as a float."""
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise config_error(
            f"{display}.{key} must be a number",
            f"set {key} to a number between {minimum} and {maximum}",
        )
    if not minimum <= value <= maximum:
        raise config_error(
            f"{display}.{key} out of range: {value}",
            f"valid range: {minimum}..{maximum}",
        )
    return float(value)


def _parse_logging(value: Any, display: str = "[runtime.logging]") -> LoggingConfig:
    if value is None:
        return LoggingConfig()
    table = _as_table(value, display)
    for key in table:
        if key == "retention_days":
            raise config_error(
                f"unknown key {display}.retention_days",
                "retention_days was replaced by max_size_mb",
            )
        if key not in LOG_KEYS:
            raise _unknown_key(display, LOG_KEYS, key)
    level = table.get("level", DEFAULT_LOG_LEVEL)
    if not isinstance(level, str) or level not in LOG_LEVELS:
        raise config_error(
            f"invalid {display}.level: {level!r}",
            f"valid values: {', '.join(LOG_LEVELS)}",
        )
    max_size_mb = _parse_int(
        table,
        display=display,
        key="max_size_mb",
        default=DEFAULT_MAX_SIZE_MB,
        minimum=MIN_MAX_SIZE_MB,
        maximum=MAX_MAX_SIZE_MB,
    )
    json_log = table.get("json", False)
    if not isinstance(json_log, bool):
        raise config_error(
            f"{display}.json must be a boolean: {json_log!r}",
            "use true or false",
        )
    return LoggingConfig(level=level, max_size_mb=max_size_mb, json=json_log)


def _parse_max_age(value: Any, display: str = "[commands.search].max_age") -> tuple[str, int | None]:
    """Validate a ``max_age`` value into its ``(text, seconds)`` pair.

    Accepts ``"none"`` (case-insensitive; the seconds are ``None``, meaning no
    upper bound) and durations ``<N>(d|w|mo|y)`` (case-insensitive, ``N >= 1``,
    with ``w = 7d``, ``mo = 30d`` and ``y = 365d``) within 1 day and 100 years.
    Any other type, format, unit or out-of-range value raises E_CONFIG_INVALID
    with the valid format and range in the hint.
    """
    if not isinstance(value, str):
        raise config_error(
            f"{display} must be a string",
            'set max_age to "none" or a duration 1d..100y (e.g. "3mo")',
        )
    stripped = value.strip()
    if stripped.lower() == "none":
        return stripped, None
    match = _MAX_AGE_RE.match(stripped)
    if match is None:
        raise config_error(
            f"invalid {display}: {value!r}",
            'use "none" or "<N><unit>" with unit d, w, mo or y '
            '(valid range 1d..100y, e.g. "3mo")',
        )
    seconds = int(match.group(1)) * _MAX_AGE_UNIT_SECONDS[match.group(2).lower()]
    if not MIN_SEARCH_MAX_AGE_SECONDS <= seconds <= MAX_SEARCH_MAX_AGE_SECONDS:
        raise config_error(
            f"{display} out of range: {value!r}",
            'valid range: 1d..100y (e.g. "3mo")',
        )
    return stripped, seconds


def _parse_search(value: Any, display: str = "[commands.search]") -> SearchConfig:
    if value is None:
        return SearchConfig()
    table = _as_table(value, display)
    for key in table:
        if key not in SEARCH_KEYS:
            raise _unknown_key(display, SEARCH_KEYS, key)
    default_limit = _parse_int(
        table, display=display, key="default_limit",
        default=DEFAULT_SEARCH_LIMIT, minimum=MIN_SEARCH_LIMIT, maximum=MAX_SEARCH_LIMIT,
    )
    max_scan = _parse_int(
        table, display=display, key="max_scan",
        default=DEFAULT_SEARCH_MAX_SCAN, minimum=MIN_SEARCH_MAX_SCAN, maximum=MAX_SEARCH_MAX_SCAN,
    )
    max_age, max_age_seconds = _parse_max_age(
        table.get("max_age", DEFAULT_SEARCH_MAX_AGE), f"{display}.max_age"
    )
    allow_include = table.get("allow_include_mailbox", DEFAULT_SEARCH_ALLOW_INCLUDE_MAILBOX)
    if not isinstance(allow_include, bool):
        raise config_error(
            f"{display}.allow_include_mailbox must be a boolean: {allow_include!r}",
            "use true or false",
        )
    return SearchConfig(
        default_limit=default_limit, max_scan=max_scan,
        max_age=max_age, max_age_seconds=max_age_seconds,
        allow_include_mailbox=allow_include,
    )


def _parse_new(value: Any, display: str = "[commands.new]") -> NewConfig:
    if value is None:
        return NewConfig()
    table = _as_table(value, display)
    for key in table:
        if key not in NEW_KEYS:
            raise _unknown_key(display, NEW_KEYS, key)
    default_limit = _parse_int(
        table,
        display=display,
        key="default_limit",
        default=DEFAULT_NEW_LIMIT,
        minimum=MIN_NEW_LIMIT,
        maximum=MAX_NEW_LIMIT,
    )
    lookback = table.get("lookback", DEFAULT_LOOKBACK)
    if not isinstance(lookback, str):
        raise config_error(
            f"{display}.lookback must be a duration string",
            'e.g. lookback = "10min" (valid range 1min..1d)',
        )
    lookback_seconds = parse_duration(lookback)
    return NewConfig(
        default_limit=default_limit,
        lookback=lookback,
        lookback_seconds=lookback_seconds,
    )


def _parse_attachments(value: Any, display: str = "[commands.attachments]") -> AttachmentsConfig:
    """``attachments``: closed schema, defaults and accepted ranges."""
    if value is None:
        return AttachmentsConfig()
    table = _as_table(value, display)
    for key in table:
        if key not in ATTACHMENTS_KEYS:
            raise _unknown_key(display, ATTACHMENTS_KEYS, key)
    enabled = table.get("enabled", DEFAULT_ATTACHMENTS_ENABLED)
    if not isinstance(enabled, bool):
        raise config_error(
            f"{display}.enabled must be a boolean: {enabled!r}",
            "use true or false",
        )
    max_file_size_mb = _parse_int(
        table,
        display=display,
        key="max_file_size_mb",
        default=DEFAULT_MAX_FILE_SIZE_MB,
        minimum=MIN_MAX_FILE_SIZE_MB,
        maximum=MAX_MAX_FILE_SIZE_MB,
    )
    max_total_size_mb = _parse_int(
        table,
        display=display,
        key="max_total_size_mb",
        default=DEFAULT_MAX_TOTAL_SIZE_MB,
        minimum=MIN_MAX_TOTAL_SIZE_MB,
        maximum=MAX_MAX_TOTAL_SIZE_MB,
    )
    max_count = _parse_int(
        table,
        display=display,
        key="max_count",
        default=DEFAULT_MAX_COUNT,
        minimum=MIN_MAX_COUNT,
        maximum=MAX_MAX_COUNT,
    )
    if max_total_size_mb < max_file_size_mb:
        raise config_error(
            f"{display}.max_total_size_mb "
            f"({max_total_size_mb}) must be >= max_file_size_mb ({max_file_size_mb})",
            "raise max_total_size_mb or lower max_file_size_mb so the total limit is "
            "at least the per-file limit (defaults: 100 and 200)",
        )
    timeout_seconds = _parse_int(
        table,
        display=display,
        key="timeout_seconds",
        default=DEFAULT_ATTACHMENT_TIMEOUT_SECONDS,
        minimum=MIN_ATTACHMENT_TIMEOUT_SECONDS,
        maximum=MAX_ATTACHMENT_TIMEOUT_SECONDS,
    )
    return AttachmentsConfig(
        enabled=enabled,
        max_file_size_mb=max_file_size_mb,
        max_total_size_mb=max_total_size_mb,
        max_count=max_count,
        timeout_seconds=timeout_seconds,
    )


def _parse_url_display(value: Any, display: str = "[commands].url_display") -> str:
    if not isinstance(value, str) or value not in URL_DISPLAY_MODES:
        raise config_error(
            f"{display} must be one of "
            f"{', '.join(URL_DISPLAY_MODES)} (got {value!r})",
            f'set {display} = "neutralize", "keep" or "strip" in '
            "~/.mailquery/config.toml",
            f"invalid {display} in config.toml",
        )
    return value


def _parse_lock(value: Any, display: str = "[runtime.lock]") -> LockConfig:
    """``lock``: closed schema; each missing key takes its default."""
    if value is None:
        return LockConfig()
    table = _as_table(value, display)
    for key in table:
        if key not in LOCK_KEYS:
            raise _unknown_key(display, LOCK_KEYS, key)
    retries = _parse_int(
        table,
        display=display,
        key="retries",
        default=DEFAULT_LOCK_RETRIES,
        minimum=MIN_LOCK_RETRIES,
        maximum=MAX_LOCK_RETRIES,
    )
    initial_delay_ms = _parse_int(
        table,
        display=display,
        key="initial_delay_ms",
        default=DEFAULT_LOCK_INITIAL_DELAY_MS,
        minimum=MIN_LOCK_INITIAL_DELAY_MS,
        maximum=MAX_LOCK_INITIAL_DELAY_MS,
    )
    backoff_factor = _parse_number(
        table,
        display=display,
        key="backoff_factor",
        default=DEFAULT_LOCK_BACKOFF_FACTOR,
        minimum=MIN_LOCK_BACKOFF_FACTOR,
        maximum=MAX_LOCK_BACKOFF_FACTOR,
    )
    return LockConfig(
        retries=retries,
        initial_delay_ms=initial_delay_ms,
        backoff_factor=backoff_factor,
    )


def _parse_mcp(value: Any) -> McpConfig:
    """``commands.mcp``: closed schema and the byte cap range."""
    if value is None:
        return McpConfig()
    table = _as_table(value, "[commands.mcp]")
    for key in table:
        if key not in MCP_KEYS:
            raise _unknown_key("[commands.mcp]", MCP_KEYS, key)
    max_bytes = _parse_int(
        table,
        display="[commands.mcp]",
        key="max_bytes",
        default=DEFAULT_MCP_MAX_BYTES,
        minimum=MIN_MCP_MAX_BYTES,
        maximum=MAX_MCP_MAX_BYTES,
    )
    return McpConfig(max_bytes=max_bytes)


def _parse_telemetry(value: Any, display: str = "[runtime.telemetry]") -> TelemetryConfig:
    """``telemetry``: closed schema, defaults and accepted ranges."""
    if value is None:
        return TelemetryConfig()
    table = _as_table(value, display)
    for key in table:
        if key not in TELEMETRY_KEYS:
            raise _unknown_key(display, TELEMETRY_KEYS, key)
    enabled = table.get("enabled", False)
    if not isinstance(enabled, bool):
        raise config_error(
            f"{display}.enabled must be a boolean: {enabled!r}",
            "use true or false",
        )
    fmt = table.get("format", "jsonl")
    if not isinstance(fmt, str) or fmt not in TELEMETRY_FORMATS:
        raise config_error(
            f"invalid {display}.format: {fmt!r}",
            f"valid values: {', '.join(TELEMETRY_FORMATS)}",
        )
    max_size_mb = _parse_int(
        table, display=display, key="max_size_mb",
        default=DEFAULT_MAX_SIZE_MB, minimum=MIN_MAX_SIZE_MB, maximum=MAX_MAX_SIZE_MB,
    )
    return TelemetryConfig(enabled=enabled, format=fmt, max_size_mb=max_size_mb)


def _parse_scopes(
    value: Any, registry: "BackendRegistry | None" = None
) -> tuple[ScopeEntry, ...]:
    """``[scope."<driver>:<cuenta>"]``: every key names its driver prefix."""
    if value is None:
        return ()
    table = _as_table(value, "scope")
    entries: list[ScopeEntry] = []
    catalog: "BackendRegistry | None" = registry
    for account_key, block in table.items():
        display = f'[scope."{account_key}"]'
        if not isinstance(account_key, str) or not account_key.strip():
            raise config_error(
                "empty account identifier in [scope]",
                'use a label, a unique email or a UUID, e.g. [scope."iCloud (user@example.com)"]',
                "invalid account block in config.toml",
            )
        # The key is split at the FIRST ':' into driver and account; the prefix
        # is mandatory and validated against the installed drivers.
        if ":" not in account_key:
            raise config_error(
                f"missing driver prefix in {display}",
                'write the account key as <driver>:<cuenta>, e.g. [scope."<driver>:<cuenta>"]',
                "account block without a driver prefix in config.toml",
            )
        prefix, account = account_key.split(":", 1)
        if not is_valid_driver(prefix):
            raise driver_unknown(prefix)
        if not account.strip():
            raise config_error(
                f"empty account identifier in {display}",
                'declare the account after the driver prefix, e.g. '
                '[scope."<driver>:<cuenta>"]',
                "invalid account block in config.toml",
            )
        if catalog is None:
            catalog = _default_registry()
        if not catalog.is_installed(prefix):
            raise driver_unknown(prefix)
        driver = prefix
        if not isinstance(block, dict):
            raise config_error(
                f"{display} must be a TOML table",
                'declare each account as its own table, e.g. [scope."iCloud (user@example.com)"]',
                "invalid account block in config.toml",
            )
        for inner_key in block:
            if inner_key != "mailbox_list":
                raise config_error(
                    f"unknown key {display}.{inner_key}",
                    'the only allowed key inside an account block is "mailbox_list"',
                    "unknown key in an account block of config.toml",
                )
        raw_refs = block.get("mailbox_list", [])
        if not isinstance(raw_refs, list):
            raise config_error(
                f"{display}.mailbox_list must be an array of strings",
                'write it as a TOML array, e.g. mailbox_list = ["Invoices", "Archive"]',
                "invalid mailbox_list in config.toml",
            )
        refs: list[str] = []
        for index, ref in enumerate(raw_refs):
            if not isinstance(ref, str):
                raise config_error(
                    f"{display}.mailbox_list[{index}] must be a string",
                    "each mailbox reference must be a string (name, path or URL)",
                    "invalid mailbox_list in config.toml",
                )
            if not ref.strip():
                raise config_error(
                    f"{display}.mailbox_list[{index}] must not be empty",
                    "use a mailbox name, path or URL as shown by `mailquery mailboxes`",
                    "invalid mailbox_list in config.toml",
                )
            refs.append(ref)
        entries.append(
            ScopeEntry(
                key=account_key,
                mailbox_list=tuple(refs),
                driver=driver,
                account=account,
            )
        )
    return tuple(entries)
