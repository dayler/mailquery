"""Configuration loading, validation and scope resolution.

Owns the optional ``~/.mailquery/config.toml``: the file readers (strict for
``load_config`` and tolerant for ``load_logging_config``/``load_mcp_config``),
the declaration of observed accounts (``[scope."<driver>:<account>"]``) and the
scope resolution used by the data commands. The schema itself, its dataclasses
and its strict parser live in :mod:`mailquery.config_schema` and are re-exported
here, so callers keep importing them from this module.

The driver prefix is split at the **first** ``:``: a block without one uses the
platform's native driver (``apple_mail`` on macOS, ``outlook`` on Windows). The
prefix is validated against the installed drivers through an injected registry
(``BackendRegistry.is_installed``); this module imports the registry lazily and
never imports a backend implementation. Scope resolution receives the
``MailBackend`` of each driver (``MailBackend``, protocol v1) and only uses its
interface; it never opens the store.
"""

from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from mailquery.config_schema import (  # noqa: F401 - re-exported public API
    APP_HOME_SUBDIRS,
    ATTACHMENTS_KEYS,
    COMMANDS_KEYS,
    CONFIG_FILENAME,
    CONTENT_KEYS,
    DEFAULT_APP_HOME_DIRNAME,
    DEFAULT_ATTACHMENTS_ENABLED,
    DEFAULT_ATTACHMENT_TIMEOUT_SECONDS,
    DEFAULT_LOCK_BACKOFF_FACTOR,
    DEFAULT_LOCK_INITIAL_DELAY_MS,
    DEFAULT_LOCK_RETRIES,
    DEFAULT_LOG_LEVEL,
    DEFAULT_LOOKBACK,
    DEFAULT_MAX_COUNT,
    DEFAULT_MAX_FILE_SIZE_MB,
    DEFAULT_MAX_SIZE_MB,
    DEFAULT_MAX_TOTAL_SIZE_MB,
    DEFAULT_MCP_MAX_BYTES,
    DEFAULT_NEW_LIMIT,
    DEFAULT_SEARCH_ALLOW_INCLUDE_MAILBOX,
    DEFAULT_SEARCH_LIMIT,
    DEFAULT_SEARCH_MAX_AGE,
    DEFAULT_SEARCH_MAX_AGE_SECONDS,
    DEFAULT_SEARCH_MAX_SCAN,
    DEFAULT_URL_DISPLAY,
    LEGACY_KEYS,
    LOCK_KEYS,
    LOG_KEYS,
    LOG_LEVELS,
    MAX_ATTACHMENT_TIMEOUT_SECONDS,
    MAX_LOCK_BACKOFF_FACTOR,
    MAX_LOCK_INITIAL_DELAY_MS,
    MAX_LOCK_RETRIES,
    MAX_MAX_COUNT,
    MAX_MAX_FILE_SIZE_MB,
    MAX_MAX_SIZE_MB,
    MAX_MAX_TOTAL_SIZE_MB,
    MAX_MCP_MAX_BYTES,
    MAX_NEW_LIMIT,
    MAX_SEARCH_LIMIT,
    MAX_SEARCH_MAX_AGE_SECONDS,
    MAX_SEARCH_MAX_SCAN,
    MCP_KEYS,
    MIN_ATTACHMENT_TIMEOUT_SECONDS,
    MIN_LOCK_BACKOFF_FACTOR,
    MIN_LOCK_INITIAL_DELAY_MS,
    MIN_LOCK_RETRIES,
    MIN_MAX_COUNT,
    MIN_MAX_FILE_SIZE_MB,
    MIN_MAX_SIZE_MB,
    MIN_MAX_TOTAL_SIZE_MB,
    MIN_MCP_MAX_BYTES,
    MIN_NEW_LIMIT,
    MIN_SEARCH_LIMIT,
    MIN_SEARCH_MAX_AGE_SECONDS,
    MIN_SEARCH_MAX_SCAN,
    NEW_KEYS,
    ROOT_KEYS,
    RUNTIME_KEYS,
    SEARCH_KEYS,
    URL_DISPLAY_MODES,
    AttachmentsConfig,
    Config,
    ContentConfig,
    LockConfig,
    LoggingConfig,
    McpConfig,
    NewConfig,
    ScopeEntry,
    SearchConfig,
    _parse_config,
    _parse_logging,
    _parse_max_age,
    _parse_mcp,
    parse_duration,
)
from mailquery.errors import MailqueryError, config_error
from mailquery.uid import platform_native_driver

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery.backends.base import AccountRow, MailBackend, MailboxRow
    from mailquery.backends.registry import BackendRegistry

#: Built-in drivers: ``[scope]`` accounts of these resolve by label, email or UUID/prefix.
_INTERNAL_DRIVERS = frozenset({"apple_mail", "outlook"})

MIN_UUID_PREFIX = 8

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_UUIDISH_PREFIX_RE = re.compile(r"^[0-9a-fA-F-]{8,}$")

_CONSERVATIVE_LABELS_HINT = (
    "the accounts database (Accounts4.sqlite) could not be read; use the full "
    "account UUID (visible in `mailquery mailboxes`) in config.toml, or grant "
    "Full Disk Access"
)


@dataclass(frozen=True)
class ResolvedScope:
    """A declared account and the mailboxes observed for it (INBOX included)."""

    account_uuid: str
    account_label: str
    account_email: str | None
    mailboxes: tuple["MailboxRow", ...]
    driver: str = ""


# --------------------------------------------------------------------------- #
# Application home
# --------------------------------------------------------------------------- #


def app_home() -> Path:
    """Return ``~/.mailquery`` (fixed product value)."""
    return Path.home() / DEFAULT_APP_HOME_DIRNAME


def ensure_app_home(home: Path) -> None:
    """Create ``home`` and its runtime subdirectories with mode 0700."""
    home_path = Path(home)
    directories = [home_path] + [home_path / name for name in APP_HOME_SUBDIRS]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(directory, 0o700)
        except OSError:  # pragma: no cover - best effort on foreign filesystems
            pass


# --------------------------------------------------------------------------- #
# Loading and tolerant readers
# --------------------------------------------------------------------------- #


def load_config(
    home: Path | None = None, *, registry: "BackendRegistry | None" = None
) -> Config:
    """Load and strictly validate ``config.toml`` (absent file means defaults).

    ``registry`` validates the driver prefix of ``[scope."<driver>:<cuenta>"]``
    blocks (``BackendRegistry.is_installed``); it is created lazily and only when
    a block declares a prefix, so configurations without one keep working
    without touching the registry (tests inject a fake registry).
    """
    home_path = Path(home) if home is not None else app_home()
    path = home_path / CONFIG_FILENAME
    try:
        with path.open("rb") as handle:
            data: Any = tomllib.load(handle)
    except FileNotFoundError:
        return Config(home=home_path)
    except tomllib.TOMLDecodeError as exc:
        raise config_error(
            f"invalid TOML in {path}: {exc}",
            "fix the TOML syntax; quoted keys with spaces, dots or parentheses, "
            'e.g. [scope."iCloud (user@example.com)"]',
            "invalid TOML in config.toml",
        ) from exc
    except OSError as exc:
        raise config_error(
            f"cannot read {path}: {exc.strerror or exc}",
            f"check that {path} is a readable file with mode 0600",
            "cannot read config.toml",
        ) from exc

    if not isinstance(data, dict):  # pragma: no cover - tomllib always returns a dict
        raise config_error("config.toml must contain a TOML table", "check the file syntax")

    return _parse_config(home_path, data, registry)


def load_logging_config(home: Path) -> LoggingConfig:
    """Read only the log table of ``config.toml``; never raises.

    The table is ``[runtime.logging]``, or the former ``[logging]`` while the
    former layout is still accepted. A missing file, invalid TOML, an unreadable
    file or an invalid table yields the defaults (text, ``info``, 10 MB), so a
    caller that only needs the log settings is not blocked by any other part of
    the file.
    """
    path = Path(home) / CONFIG_FILENAME
    try:
        with path.open("rb") as handle:
            data: Any = tomllib.load(handle)
        if not isinstance(data, dict):  # pragma: no cover - tomllib returns a dict
            return LoggingConfig()
        runtime = data.get("runtime")
        if isinstance(runtime, dict) and "logging" in runtime:
            if "logging" in data:
                return LoggingConfig()
            return _parse_logging(runtime["logging"], "[runtime.logging]")
        return _parse_logging(data.get("logging"))
    except (OSError, tomllib.TOMLDecodeError, MailqueryError):
        return LoggingConfig()


def load_mcp_config(home: Path) -> McpConfig:
    """Read only ``commands.mcp.max_bytes``; never raises.

    The value is read from disk on every call so a change applies without a
    restart. A missing file, invalid TOML or an invalid value yields
    ``McpConfig()`` (40000 bytes), so ``mcp serve`` always starts and the child
    process reports the strict validation error.
    """
    path = Path(home) / CONFIG_FILENAME
    try:
        with path.open("rb") as handle:
            data: Any = tomllib.load(handle)
        if not isinstance(data, dict):  # pragma: no cover - tomllib returns a dict
            return McpConfig()
        commands = data.get("commands")
        if not isinstance(commands, dict):
            return McpConfig()
        return _parse_mcp(commands.get("mcp"))
    except (OSError, tomllib.TOMLDecodeError, MailqueryError):
        return McpConfig()


# --------------------------------------------------------------------------- #
# Scope resolution
# --------------------------------------------------------------------------- #


def listed_mailboxes(
    backend: "MailBackend", account_uuids: Sequence[str] | None = None
) -> list["MailboxRow"]:
    """The backend's folders when only their identity matters (scope, display, hints).

    A backend whose ``total``/``unread`` cost a table scan per folder (Outlook)
    offers ``mailboxes_without_counters()``: the same rows without counting.
    Only the ``mailboxes`` command needs the counters; other backends answer
    with ``mailboxes()``. ``account_uuids`` tells that
    only the folders of those accounts are used: the hook may then list (and
    read) only those (Outlook walks one store's folder tree per account); other
    backends return every folder, as without it.
    """
    without_counters = getattr(backend, "mailboxes_without_counters", None)
    if callable(without_counters):
        if account_uuids is None:
            return list(without_counters())
        return list(without_counters(list(account_uuids)))
    return list(backend.mailboxes())


def resolve_scope(
    config: Config,
    backend: "MailBackend",
    excluded: list[dict[str, Any]] | None = None,
    *,
    drivers: "Mapping[str, MailBackend] | None" = None,
    native: str | None = None,
    with_mailboxes: bool = True,
) -> list[ResolvedScope]:
    """Resolve declared accounts and their mailbox list, driver by driver.

    ``backend`` is the platform's native backend and ``native`` its driver name
    (defaults to ``backend.driver``); ``drivers`` maps additional declared driver
    names to their backend instance. Blocks without a prefix resolve against the
    native driver; a prefixed block resolves inside the ``accounts()`` of its
    driver: label, unique email or UUID/prefix for the built-in drivers and
    opaque ``label``/``uuid`` for plugins (no UUID-prefix matching).

    INBOX is always included first; ``mailbox_list`` entries are additive, and
    blocks that resolve to the same ``(driver, account)`` are merged. A key that
    resolves to an excluded store (Outlook account row with an ``excluded``
    entry) is not read and is left out of the result; its
    ``{label, path, reason}`` entry is appended once to ``excluded`` when the
    caller passes a list (for ``W_STORE_EXCLUDED``).

    With ``with_mailboxes=False`` the accounts resolve and every ``mailbox_list``
    entry is still checked with ``resolve_mailbox``, but the declared accounts'
    folders are not listed: each result has ``mailboxes=()`` and an account
    without ``mailbox_list`` entries reads no folder. The folders of an account
    are listed only to word ``E_MAILBOX_NOT_FOUND``. Callers that need only the
    declared account UUIDs (one message by uid) use it.
    Raises E_DRIVER_UNKNOWN (driver backend not available to this call),
    E_CONFIG_ACCOUNT_UNKNOWN, E_ACCOUNT_AMBIGUOUS,
    E_ACCOUNT_LABELS_UNAVAILABLE or E_MAILBOX_NOT_FOUND.
    """
    if not config.scopes:
        return []

    native_driver = native or _backend_driver(backend)
    catalog: dict[str, "MailBackend"] = {}
    if native_driver:
        catalog[native_driver] = backend
    for driver_name, driver_backend in (drivers or {}).items():
        catalog.setdefault(str(driver_name), driver_backend)

    accounts_cache: dict[str, list["AccountRow"]] = {}
    declared_order: list[tuple[str, str]] = []
    declared_refs: dict[tuple[str, str], list[str]] = {}
    for entry in config.scopes:
        driver_name = entry.driver or native_driver
        driver_backend = catalog.get(driver_name)
        if driver_backend is None:
            raise _driver_not_loaded(driver_name, tuple(catalog))
        accounts = accounts_cache.get(driver_name)
        if accounts is None:
            accounts = list(driver_backend.accounts())
            accounts_cache[driver_name] = accounts
        account = _resolve_account(
            entry.account_ref,
            accounts,
            bool(driver_backend.labels_available),
            opaque=not _is_internal_driver(driver_name),
        )
        excluded_store = account.get("excluded")
        if excluded_store is not None:
            if excluded is not None and excluded_store not in excluded:
                excluded.append(excluded_store)
            continue
        account_uuid = account["uuid"]
        key = (driver_name, account_uuid)
        if key not in declared_refs:
            declared_order.append(key)
            declared_refs[key] = []
        merged_refs = declared_refs[key]
        for ref in entry.mailbox_list:
            if ref not in merged_refs:
                merged_refs.append(ref)

    mailboxes_by_driver = (
        _listed_mailboxes_by_driver(catalog, declared_order) if with_mailboxes else {}
    )
    by_driver_accounts = _accounts_by_driver(catalog, declared_order, accounts_cache)
    resolved: list[ResolvedScope] = []
    for driver_name, account_uuid in declared_order:
        driver_backend = catalog[driver_name]
        backend_mailboxes = mailboxes_by_driver.get(driver_name, [])
        account_mailboxes = [
            mailbox for mailbox in backend_mailboxes if mailbox["account_uuid"] == account_uuid
        ]
        chosen: list["MailboxRow"] = []
        seen_ids: set[Any] = set()
        for mailbox in account_mailboxes:
            if mailbox["is_inbox"] and mailbox["id"] not in seen_ids:
                chosen.append(mailbox)
                seen_ids.add(mailbox["id"])
        for ref in declared_refs[(driver_name, account_uuid)]:
            mailbox = _find_mailbox(driver_backend, account_uuid, ref)
            if mailbox is None:
                if not with_mailboxes:
                    account_mailboxes = [
                        row
                        for row in listed_mailboxes(driver_backend, [account_uuid])
                        if row["account_uuid"] == account_uuid
                    ]
                raise _mailbox_not_found(
                    ref,
                    account_uuid,
                    account_mailboxes,
                    by_driver_accounts[driver_name],
                )
            if not with_mailboxes:
                continue
            if mailbox["id"] not in seen_ids:
                chosen.append(mailbox)
                seen_ids.add(mailbox["id"])
        account_label, account_email = _account_identity(
            by_driver_accounts[driver_name], account_uuid
        )
        resolved.append(
            ResolvedScope(
                account_uuid=account_uuid,
                account_label=account_label,
                account_email=account_email,
                mailboxes=tuple(chosen),
                driver=driver_name,
            )
        )
    return resolved


def _is_internal_driver(driver: str) -> bool:
    """Whether the driver is one of the built-in adapters."""
    return driver in _INTERNAL_DRIVERS


def _backend_driver(backend: "MailBackend") -> str:
    """Driver name of a backend instance (protocol v1 ``driver``; tolerant of doubles)."""
    driver = getattr(backend, "driver", None)
    return str(driver) if driver else ""


def _driver_not_loaded(driver: str, available: Sequence[str]) -> MailqueryError:
    """``E_DRIVER_UNKNOWN``: the caller has no backend for a declared driver."""
    names = ", ".join(sorted(available)) if available else "none"
    return MailqueryError(
        "E_DRIVER_UNKNOWN",
        f"unknown driver {driver!r}",
        f"load the driver before resolving its accounts; drivers available to this "
        f"call: {names}; install the plugin with `pipx inject mailquery <package>`",
        "unknown driver",
    )


def _listed_mailboxes_by_driver(
    catalog: "Mapping[str, MailBackend]",
    declared_order: Sequence[tuple[str, str]],
) -> dict[str, list["MailboxRow"]]:
    """One ``listed_mailboxes`` call per driver with the declared accounts only."""
    uuids_by_driver: dict[str, list[str]] = {}
    for driver_name, account_uuid in declared_order:
        uuids_by_driver.setdefault(driver_name, []).append(account_uuid)
    listed: dict[str, list["MailboxRow"]] = {}
    for driver_name, account_uuids in uuids_by_driver.items():
        listed[driver_name] = listed_mailboxes(catalog[driver_name], account_uuids)
    return listed


def _accounts_by_driver(
    catalog: "Mapping[str, MailBackend]",
    declared_order: Sequence[tuple[str, str]],
    accounts_cache: dict[str, list["AccountRow"]],
) -> dict[str, dict[str, "AccountRow"]]:
    """``{driver: {account_uuid: row}}`` for the declared accounts."""
    by_driver: dict[str, dict[str, "AccountRow"]] = {}
    for driver_name, _account_uuid in declared_order:
        rows = accounts_cache.get(driver_name)
        if rows is None:
            rows = list(catalog[driver_name].accounts())
            accounts_cache[driver_name] = rows
        by_driver[driver_name] = {account["uuid"]: account for account in rows}
    return by_driver


def _resolve_account(
    key: str,
    accounts: Sequence["AccountRow"],
    labels_available: bool,
    *,
    opaque: bool = False,
) -> "AccountRow":
    """Resolve one config key: label -> unique email -> UUID/prefix.

    ``opaque=True`` is the plugin form: ``label``/``uuid`` are opaque and
    stable identifiers matched exactly (the ``uuid`` prefix of at least 8
    characters is an internal-backend form only). Returns the matched account
    row; it may be an excluded store (Outlook row with ``excluded``),
    which the caller reports instead of reading.
    """
    key_folded = key.casefold()
    # UUID matching uses the accounts that have folders; label and email
    # matching and the "known accounts" lists use every label entry. An
    # unreadable excluded store has no uuid and resolves by label only.
    in_store = [
        account
        for account in accounts
        if account.get("store_index", 0) is not None and account["uuid"]
    ]
    in_store.sort(key=lambda account: account.get("store_index", 0) or 0)
    account_uuids = [account["uuid"] for account in in_store]
    by_uuid: dict[str, "AccountRow"] = {}
    for account in in_store:
        by_uuid.setdefault(account["uuid"], account)
    entries: list["AccountRow"] = (
        [account for account in accounts if account.get("labelled", True)]
        if labels_available
        else []
    )

    label_matches = [
        entry for entry in entries if entry["label"] and entry["label"].casefold() == key_folded
    ]
    email_matches: list["AccountRow"] = []
    if not label_matches:
        email_matches = [
            entry
            for entry in entries
            if entry["email"] and entry["email"].casefold() == key_folded
        ]

    candidates = label_matches or email_matches
    if len(candidates) > 1:
        raise _ambiguous_account(key, [(entry["label"], entry["uuid"]) for entry in candidates])
    if candidates:
        account = candidates[0]
        if account.get("excluded") is not None or account["uuid"] in account_uuids:
            return account
        raise _unknown_account(key, entries)

    if opaque:
        # Plugin identifiers are opaque and stable; match the uuid exactly.
        for account in entries:
            if account["uuid"] and account["uuid"].casefold() == key_folded:
                return account
        raise _unknown_account(key, entries)

    if _UUID_RE.match(key):
        for account_uuid in account_uuids:
            if account_uuid.casefold() == key_folded:
                return by_uuid[account_uuid]

    if len(key) >= MIN_UUID_PREFIX:
        prefixed = [
            account_uuid
            for account_uuid in account_uuids
            if account_uuid.casefold().startswith(key_folded)
        ]
        if len(prefixed) == 1:
            return by_uuid[prefixed[0]]
        if len(prefixed) > 1:
            labels = {account["uuid"]: account["label"] for account in accounts}
            raise _ambiguous_account(
                key,
                [(labels[uuid] if labels_available else None, uuid) for uuid in prefixed],
            )

    if not labels_available:
        # A UUID (full or prefix-like) is resolvable without account labels,
        # so a miss means the account is unknown, not unresolvable.
        if _UUID_RE.match(key) or _UUIDISH_PREFIX_RE.match(key):
            raise _unknown_account(key, entries)
        raise MailqueryError(
            "E_ACCOUNT_LABELS_UNAVAILABLE",
            f"cannot resolve account {key!r}: account labels are unavailable",
            _CONSERVATIVE_LABELS_HINT,
            "cannot resolve an account: account labels are unavailable",
        )
    raise _unknown_account(key, entries)


def _ambiguous_account(
    key: str,
    candidates: Sequence[tuple[str | None, str]],
) -> MailqueryError:
    pairs = ", ".join(_format_account(label, uuid) for label, uuid in candidates)
    return MailqueryError(
        "E_ACCOUNT_AMBIGUOUS",
        f"account reference {key!r} matches more than one account",
        f"use a more specific identifier; matching accounts: {pairs}",
        "an account reference matches more than one account",
    )


def _unknown_account(key: str, entries: Sequence["AccountRow"]) -> MailqueryError:
    # Excluded stores (Outlook) are never offered as accounts to declare.
    entries = [entry for entry in entries if entry.get("excluded") is None]
    if entries:
        known = ", ".join(_format_account(entry["label"], entry["uuid"]) for entry in entries)
        hint = f"declare an existing account; known accounts: {known}"
    else:
        hint = (
            "declare an existing account with its label, unique email or UUID; "
            "remove the [scope.*] block and run `mailquery mailboxes` to list accounts"
        )
    return MailqueryError(
        "E_CONFIG_ACCOUNT_UNKNOWN",
        f"unknown account in config.toml: {key!r}",
        hint,
        "unknown account in config.toml",
    )


def _format_account(label: str | None, account_uuid: str | None) -> str:
    if account_uuid is None:  # an unreadable excluded store (Outlook)
        return label or ""
    if label and label != account_uuid:
        return f"{label} ({account_uuid})"
    return account_uuid


def _account_identity(
    accounts: dict[str, "AccountRow"], account_uuid: str
) -> tuple[str, str | None]:
    """``(label, email)`` of an account; the UUID stands in for a missing label."""
    entry = accounts.get(account_uuid)
    if entry is None:
        return account_uuid, None
    return (entry["label"] or account_uuid), entry["email"]


def _find_mailbox(
    backend: "MailBackend", account_uuid: str, ref: str
) -> "MailboxRow | None":
    # INBOX is always the account inbox, an exact path or URL beats a
    # name match and the first name match wins; all of that lives in the backend.
    mailbox = backend.resolve_mailbox(account_uuid, ref)
    if mailbox is not None and mailbox["account_uuid"] == account_uuid:
        return mailbox
    return None


def _valid_folders(account_mailboxes: Sequence["MailboxRow"]) -> str:
    valid = sorted({mailbox["path"] or mailbox["name"] for mailbox in account_mailboxes})
    return ", ".join(valid) if valid else "(no folders)"


def declared_drivers(config: Config, *, native: str | None = None) -> tuple[str, ...]:
    """Drivers a ``[scope]`` config declares, in evaluation order.

    A block without a prefix declares the platform's native driver
    (``native``, ``apple_mail`` when omitted), listed first; the explicit
    ``<driver>:`` prefixes follow in declaration order, without duplicates.
    """
    native_driver = platform_native_driver() if native is None else native
    explicit: list[str] = []
    uses_native = False
    for entry in config.scopes:
        if entry.driver is None:
            uses_native = True
        elif entry.driver not in explicit:
            explicit.append(entry.driver)
    if uses_native and native_driver:
        return (native_driver, *(name for name in explicit if name != native_driver))
    return tuple(explicit)


def driver_in_scope(config: Config, driver: str, *, native: str | None = None) -> bool:
    """Whether ``driver`` appears in a ``[scope]`` block (dispatch check)."""
    return bool(driver) and driver in declared_drivers(config, native=native)


def require_driver_in_scope(
    config: Config, driver: str, *, native: str | None = None
) -> None:
    """``E_ACCOUNT_NOT_IN_SCOPE`` (exit 2) for an installed but undeclared driver.

    ``show``/``attachment`` call it with the driver of the uid prefix before
    loading it: the hint tells the user to declare an account.
    """
    if driver_in_scope(config, driver, native=native):
        return
    raise MailqueryError(
        "E_ACCOUNT_NOT_IN_SCOPE",
        f"driver {driver!r} is installed but no [scope] block declares it",
        f'declare an account for the driver in ~/.mailquery/config.toml, e.g. '
        f'[scope."{driver}:<account>"]; the driver stays out of scope until then',
        "driver out of scope",
    )


def include_mailbox_not_found(
    ref: str,
    account_uuids: Sequence[str],
    backend: "MailBackend",
) -> MailqueryError:
    """``E_MAILBOX_NOT_FOUND`` for an ``--include-mailbox`` reference.

    The hint lists the folders of every declared account.
    """
    accounts = {account["uuid"]: account for account in backend.accounts()}
    backend_mailboxes = listed_mailboxes(backend)
    parts: list[str] = []
    for account_uuid in account_uuids:
        account_mailboxes = [
            mailbox for mailbox in backend_mailboxes if mailbox["account_uuid"] == account_uuid
        ]
        label = _account_identity(accounts, account_uuid)[0]
        parts.append(f"{_format_account(label, account_uuid)}: {_valid_folders(account_mailboxes)}")
    valid_text = "; ".join(parts) if parts else "(no declared accounts)"
    return MailqueryError(
        "E_MAILBOX_NOT_FOUND",
        f"mailbox {ref!r} was not found in the declared accounts",
        f"valid folders: {valid_text}; run `mailquery mailboxes` to list names, paths and URLs",
        "an included mailbox was not found in the declared accounts",
    )


def _mailbox_not_found(
    ref: str,
    account_uuid: str,
    account_mailboxes: Sequence["MailboxRow"],
    accounts: dict[str, "AccountRow"],
) -> MailqueryError:
    account_label, _ = _account_identity(accounts, account_uuid)
    valid_text = _valid_folders(account_mailboxes)
    return MailqueryError(
        "E_MAILBOX_NOT_FOUND",
        f"mailbox {ref!r} not found in account {_format_account(account_label, account_uuid)}",
        f"valid folders: {valid_text}; run `mailquery mailboxes` to list names, paths and URLs",
        "mailbox not found in an account",
    )
