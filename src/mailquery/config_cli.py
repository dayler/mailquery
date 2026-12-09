"""``mailquery config``: inspect and edit ``~/.mailquery/config.toml``.

The command exposes ``path``, ``list``, ``get``, ``set``, ``add`` and
``remove``. Reads validate the file with the regular loader; writes render the
document deterministically, validate the resulting text in memory and go
through :func:`mailquery.config_writer.apply_config_change`, which keeps a
timestamped backup and replaces the file atomically. Nothing here reads or
writes a ``<driver>.toml`` store.
"""

from __future__ import annotations

import sys
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterator, Sequence

from mailquery import config as config_mod
from mailquery.backends import get_backend
from mailquery.backends.registry import BackendRegistry
from mailquery.config import CONFIG_FILENAME, listed_mailboxes, load_config
from mailquery.config_writer import (
    CONFIG_KEYS,
    apply_config_change,
    get_effective_value,
    load_raw_config,
    lookup_config_key,
    parse_scalar_text,
    render_config_toml,
)
from mailquery.errors import MailqueryError, config_error, usage_error
from mailquery.native_ids import PluginNativeIds
from mailquery.output import build_success_envelope, now_iso, write_json
from mailquery.plugins import PluginContext
from mailquery.uid import driver_unknown, is_valid_driver, platform_native_driver

_BUILTIN_DRIVERS = frozenset({"apple_mail", "outlook"})

_CONFIG_EPILOG = """\
Examples:
  mailquery config path
  mailquery config list --json
  mailquery config get commands.search.max_age
  mailquery config set runtime.logging.level debug

Notes:
  Inspects and edits ~/.mailquery/config.toml without touching the driver
  stores (<driver>.toml). Documented keys use the [commands] and [runtime]
  roots, e.g. commands.url_display, commands.mcp.max_bytes or
  runtime.logging.level. Writes create a timestamped backup, use an atomic
  replacement and keep mode 0600. Unknown or former two-segment keys and
  out-of-range values fail with E_CONFIG_INVALID (exit 2); removing an
  undeclared account or folder fails with E_USAGE (exit 2).
"""

_PATH_EPILOG = """\
Examples:
  mailquery config path

Notes:
  Prints the absolute path of ~/.mailquery/config.toml and whether the file
  exists. Reads nothing else and writes no file.
"""

_LIST_EPILOG = """\
Examples:
  mailquery config list
  mailquery config list --json
  mailquery --compact config list --json

Notes:
  Lists the accounts declared in [scope] with their mailbox_list and the
  effective value of the 19 documented options, marking the ones that still
  use the default. Takes no run lock and writes no file.
"""

_GET_EPILOG = """\
Examples:
  mailquery config get commands.search.max_age
  mailquery config get commands.mcp.max_bytes --json

Notes:
  Prints the effective value of one documented key, using the default when the
  file omits it. A former two-segment key such as search.max_age fails with
  E_CONFIG_INVALID (exit 2) and a hint that names the current dotted path.
  An unknown key fails the same way. Writes no file.
"""

_SET_EPILOG = """\
Examples:
  mailquery config set commands.search.max_age 3mo
  mailquery config set commands.url_display keep
  mailquery config set runtime.logging.level debug --dry-run

Notes:
  Validates the key, type and range before writing; an invalid value or a
  former two-segment key fails with E_CONFIG_INVALID (exit 2) and leaves the
  file unchanged. --dry-run prints the new content or a unified diff and
  writes nothing. A real write creates config.toml.bak-<timestamp> (0600) and
  replaces the file atomically. When the value is already set, prints
  No changes. and keeps the file.
"""

_ADD_EPILOG = """\
Examples:
  mailquery config add "iCloud (you@icloud.com)"
  mailquery config add "iCloud (you@icloud.com)" Facturas Archivo
  mailquery config add "apple_mail:you@icloud.com" --dry-run

Notes:
  Declares [scope."<account>"] for an existing account. Without folders the
  block observes INBOX; repeating it prints No changes. With folders, each
  one is resolved and added to mailbox_list without case-insensitive
  duplicates. An unknown account or folder fails (exit 2) without writing.
  Never touches <driver>.toml.
"""

_REMOVE_EPILOG = """\
Examples:
  mailquery config remove "iCloud (you@icloud.com)" Facturas
  mailquery config remove "iCloud (you@icloud.com)"
  mailquery config remove "iCloud (you@icloud.com)" Archivo --dry-run

Notes:
  With folders, removes them from mailbox_list and drops the key when the
  list becomes empty, keeping the account. Without folders, removes the
  whole [scope."<account>"] block. An undeclared account or folder fails with
  E_USAGE (exit 2) and leaves the file unchanged. --dry-run writes nothing.
"""


def _subcommand(
    subparsers: Any,
    name: str,
    summary: str,
    epilog: str,
    help_formatter: Any,
    style_parser: Any,
) -> Any:
    parser = subparsers.add_parser(
        name,
        help=summary,
        description=f"{summary[0].upper()}{summary[1:]}.",
        epilog=epilog,
        formatter_class=help_formatter,
    )
    parser.set_defaults(command="config", config_command=name)
    style_parser(parser, root=False)
    return parser


def register_config_parser(
    subparsers: Any, help_formatter: Any, style_parser: Any
) -> None:
    """Register the ``config`` command and its six subcommands."""
    parser = subparsers.add_parser(
        "config",
        help="inspect and edit ~/.mailquery/config.toml",
        description="Inspect and edit ~/.mailquery/config.toml.",
        epilog=_CONFIG_EPILOG,
        formatter_class=help_formatter,
    )
    parser.set_defaults(command="config")
    style_parser(parser, root=False)
    commands = parser.add_subparsers(
        dest="config_command", metavar="<subcommand>", required=True
    )

    _subcommand(
        commands, "path", "print the path of config.toml and whether it exists",
        _PATH_EPILOG, help_formatter, style_parser,
    )

    list_parser = _subcommand(
        commands, "list", "show declared accounts and effective options",
        _LIST_EPILOG, help_formatter, style_parser,
    )
    list_parser.add_argument(
        "--json", action="store_true", help="print one JSON object instead of text"
    )

    get_parser = _subcommand(
        commands, "get", "print the effective value of one documented key",
        _GET_EPILOG, help_formatter, style_parser,
    )
    get_parser.add_argument(
        "key", metavar="<key>", help="documented key, e.g. commands.search.max_age"
    )
    get_parser.add_argument(
        "--json", action="store_true", help="print one JSON object instead of text"
    )

    set_parser = _subcommand(
        commands, "set", "update one documented scalar key",
        _SET_EPILOG, help_formatter, style_parser,
    )
    set_parser.add_argument(
        "key", metavar="<key>", help="documented key, e.g. commands.mcp.max_bytes"
    )
    set_parser.add_argument("value", metavar="<value>", help="new value")
    _add_dry_run(set_parser)

    add_parser = _subcommand(
        commands, "add", "declare an account and add folders",
        _ADD_EPILOG, help_formatter, style_parser,
    )
    _add_account_arguments(add_parser)

    remove_parser = _subcommand(
        commands, "remove", "remove an account or some of its folders",
        _REMOVE_EPILOG, help_formatter, style_parser,
    )
    _add_account_arguments(remove_parser)


def _add_dry_run(parser: Any) -> None:
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the new content or a unified diff without writing",
    )


def _add_account_arguments(parser: Any) -> None:
    parser.add_argument(
        "account", metavar="<account>", help="label, email or UUID of a declarable account"
    )
    parser.add_argument(
        "folders", metavar="<folder>", nargs="*",
        help="folders to add or remove; omitted, operates on the whole account block",
    )
    _add_dry_run(parser)


def run_config(
    args: Any,
    home_path: Path,
    *,
    mail_root: Path | None,
    accounts_db: Path | None,
    backend: Any,
    registry: BackendRegistry | None,
    compact: bool,
) -> int:
    """Run one ``mailquery config`` subcommand and return its exit code."""
    try:
        return _dispatch(
            args,
            Path(home_path),
            mail_root=mail_root,
            accounts_db=accounts_db,
            backend=backend,
            registry=registry or BackendRegistry(),
            compact=compact,
        )
    except MailqueryError:
        raise
    except Exception as exc:  # noqa: BLE001 - the CLI must never raise
        raise MailqueryError(
            "E_INTERNAL",
            f"unexpected internal error: {type(exc).__name__}",
            "run `mailquery doctor` and check the technical log",
        ) from exc


def _dispatch(
    args: Any,
    home_path: Path,
    *,
    mail_root: Path | None,
    accounts_db: Path | None,
    backend: Any,
    registry: BackendRegistry,
    compact: bool,
) -> int:
    path = home_path / CONFIG_FILENAME
    command = str(getattr(args, "config_command", ""))
    if command == "path":
        exists = path.exists()
        sys.stdout.write(f"{path}\n{'exists' if exists else 'does not exist'}\n")
        return 0
    if command == "list":
        return _run_list(args, home_path, path, registry, compact)
    if command == "get":
        return _run_get(args, home_path, registry, compact)
    if command == "set":
        return _run_set(args, home_path, path, registry=registry)
    if command == "add":
        return _run_add(
            args, home_path, path,
            mail_root=mail_root, accounts_db=accounts_db,
            backend=backend, registry=registry,
        )
    if command == "remove":
        return _run_remove(args, home_path, path, registry=registry)
    raise usage_error(
        "missing config subcommand", 'run "mailquery config --help" to list the subcommands'
    )


def _write_payload(payload: dict[str, Any], compact: bool) -> None:
    envelope = build_success_envelope("config", payload, generated_at=now_iso())
    write_json(envelope, compact)


def _format_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _run_list(
    args: Any,
    home_path: Path,
    path: Path,
    registry: BackendRegistry,
    compact: bool,
) -> int:
    config = load_config(home_path, registry=registry)
    accounts = [
        {
            "key": entry.key,
            "driver": entry.driver or platform_native_driver(),
            "mailbox_list": list(entry.mailbox_list),
        }
        for entry in config.scopes
    ]
    options = []
    for key, spec in CONFIG_KEYS.items():
        value = get_effective_value(config, key)
        options.append({"key": key, "value": value, "default": spec.default, "is_default": value == spec.default})
    payload = {
        "path": str(path),
        "exists": path.exists(),
        "accounts": accounts,
        "options": options,
    }
    if bool(getattr(args, "json", False)):
        _write_payload(payload, compact)
        return 0
    _print_list_text(payload)
    return 0


def _print_list_text(payload: dict[str, Any]) -> None:
    status = "exists" if payload["exists"] else "does not exist"
    lines = [f"Configuration: {payload['path']} ({status})", "", "Accounts:"]
    if payload["accounts"]:
        for account in payload["accounts"]:
            refs = ", ".join(account["mailbox_list"]) or "(none)"
            lines.append(f"  {account['key']}")
            lines.append(f"    mailbox_list: {refs}")
    else:
        lines.append("  (none)")
    lines.extend(["", "Options:"])
    for option in payload["options"]:
        marker = "default" if option["is_default"] else "set"
        lines.append(f"  {option['key']} = {_format_value(option['value'])} ({marker})")
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def _run_get(
    args: Any,
    home_path: Path,
    registry: BackendRegistry,
    compact: bool,
) -> int:
    config = load_config(home_path, registry=registry)
    value = get_effective_value(config, str(args.key))
    if bool(getattr(args, "json", False)):
        _write_payload({"key": str(args.key), "value": value}, compact)
        return 0
    sys.stdout.write(f"{args.key} = {_format_value(value)}\n")
    sys.stdout.flush()
    return 0


def _run_set(
    args: Any, home_path: Path, path: Path, *, registry: BackendRegistry
) -> int:
    spec = lookup_config_key(str(args.key))
    value = parse_scalar_text(str(args.key), str(args.value))
    before = load_raw_config(home_path)
    doc = deepcopy(before)
    _set_document_key(doc, spec, value)
    return _commit(home_path, path, before, doc, dry_run=bool(args.dry_run), registry=registry)


def _set_document_key(doc: dict[str, Any], spec: Any, value: Any) -> None:
    table = _ensure_table(doc, spec.root)
    if spec.table:
        table = _ensure_table(table, spec.table, parent=spec.root)
    table[spec.name] = value


def _ensure_table(
    container: dict[str, Any], name: str, *, parent: str | None = None
) -> dict[str, Any]:
    display = f"{parent}.{name}" if parent else name
    table = container.get(name)
    if table is None:
        table = {}
        container[name] = table
    if not isinstance(table, dict):
        raise config_error(
            f"[{display}] must be a TOML table",
            "fix the section before setting its keys",
        )
    return table


def _run_add(
    args: Any,
    home_path: Path,
    path: Path,
    *,
    mail_root: Path | None,
    accounts_db: Path | None,
    backend: Any,
    registry: BackendRegistry,
) -> int:
    account_arg = str(args.account)
    prefix, ref = _split_account(account_arg, registry)
    native = _native_driver(backend, _platform_override(mail_root, accounts_db))
    driver = prefix or native
    with _open_driver(
        driver, native=native, home_path=home_path,
        mail_root=mail_root, accounts_db=accounts_db, backend=backend, registry=registry,
    ) as instance:
        accounts = list(instance.accounts())
        opaque = driver not in _BUILTIN_DRIVERS
        account = config_mod._resolve_account(
            ref, accounts, bool(instance.labels_available), opaque=opaque
        )
        excluded = account.get("excluded")
        if excluded:
            reason = str(excluded.get("reason") or "excluded")
            raise config_error(
                f"account {account_arg!r} is an excluded store ({reason})",
                'run "mailquery mailboxes --text" to see selectable accounts',
            )
        account_uuid = str(account["uuid"])
        folders = [str(folder) for folder in args.folders]
        for folder in folders:
            _validate_folder(instance, account_uuid, folder)
        before = load_raw_config(home_path)
        doc = deepcopy(before)
        scope = doc.get("scope")
        if scope is None:
            scope = {}
            doc["scope"] = scope
        if not isinstance(scope, dict):
            raise config_error("[scope] must be a TOML table", "fix the scope section")
        key = _find_scope_key(
            scope, account_arg, driver, account_uuid, accounts,
            bool(instance.labels_available), native,
        )
        if key is None:
            key = account_arg
            scope[key] = {}
        block = scope[key]
        if not isinstance(block, dict):
            raise config_error(
                f'[scope."{key}"] must be a TOML table', "declare the account as its own block"
            )
        if folders:
            block["mailbox_list"] = _merged_refs(block.get("mailbox_list"), folders)
    return _commit(home_path, path, before, doc, dry_run=bool(args.dry_run), registry=registry)


def _run_remove(
    args: Any, home_path: Path, path: Path, *, registry: BackendRegistry
) -> int:
    account_arg = str(args.account)
    before = load_raw_config(home_path)
    scope = before.get("scope")
    if not isinstance(scope, dict) or account_arg not in scope:
        raise usage_error(
            f"account {account_arg!r} is not declared in config.toml",
            "declare it first with `mailquery config add <account>`",
            "account not declared in config.toml",
        )
    doc = deepcopy(before)
    scope = doc["scope"]
    block = scope[account_arg]
    if not args.folders:
        del scope[account_arg]
        if not scope:
            doc.pop("scope", None)
    else:
        if not isinstance(block, dict):
            raise config_error(
                f'[scope."{account_arg}"] must be a TOML table',
                "declare the account as its own block",
            )
        block["mailbox_list"] = _removed_refs(
            block.get("mailbox_list"), [str(folder) for folder in args.folders], account_arg
        )
        if not block["mailbox_list"]:
            del block["mailbox_list"]
    return _commit(home_path, path, before, doc, dry_run=bool(args.dry_run), registry=registry)


def _commit(
    home_path: Path,
    path: Path,
    before: dict[str, Any],
    doc: dict[str, Any],
    *,
    dry_run: bool,
    registry: BackendRegistry,
) -> int:
    if doc == before:
        sys.stdout.write("No changes.\n")
        sys.stdout.flush()
        return 0
    result = apply_config_change(
        home_path, render_config_toml(doc), dry_run=dry_run, registry=registry
    )
    if not result.changed:
        sys.stdout.write("No changes.\n")
    elif result.preview is not None:
        sys.stdout.write(result.preview if result.preview.endswith("\n") else result.preview + "\n")
    else:
        sys.stdout.write(f"Updated {path}\n")
        if result.backup_path is not None:
            sys.stdout.write(f"Backup: {result.backup_path}\n")
    sys.stdout.flush()
    return 0


def _split_account(account: str, registry: BackendRegistry) -> tuple[str | None, str]:
    if ":" not in account:
        return None, account
    prefix, ref = account.split(":", 1)
    if not is_valid_driver(prefix) or not registry.is_installed(prefix):
        raise driver_unknown(prefix)
    if not ref.strip():
        raise config_error(
            "empty account identifier",
            'declare the account after the driver prefix, e.g. "apple_mail:you@icloud.com"',
        )
    return prefix, ref


def _native_driver(backend: Any, platform: str | None = None) -> str:
    driver = str(getattr(backend, "driver", "") or "")
    return driver or platform_native_driver(platform)


def _find_scope_key(
    scope: dict[str, Any],
    account: str,
    driver: str,
    account_uuid: str,
    accounts: Sequence[Any],
    labels_available: bool,
    native: str,
) -> str | None:
    if account in scope:
        return account
    opaque = driver not in _BUILTIN_DRIVERS
    for key in scope:
        key_driver, key_ref = _split_scope_key(key, native)
        if key_driver != driver:
            continue
        try:
            row = config_mod._resolve_account(
                key_ref, accounts, labels_available, opaque=opaque
            )
        except MailqueryError:
            continue
        if str(row["uuid"]) == account_uuid:
            return key
    return None


def _split_scope_key(key: str, native: str) -> tuple[str, str]:
    if ":" in key:
        prefix, ref = key.split(":", 1)
        if is_valid_driver(prefix):
            return prefix, ref
    return native, key


def _validate_folder(instance: Any, account_uuid: str, ref: str) -> None:
    if instance.resolve_mailbox(account_uuid, ref) is not None:
        return
    rows = listed_mailboxes(instance, [account_uuid])
    names = sorted({str(row["name"]) for row in rows if row["account_uuid"] == account_uuid})
    hint = "use a folder shown by `mailquery mailboxes --fields name,url`"
    if names:
        hint = f"{hint}: {', '.join(names)}"
    raise MailqueryError(
        "E_MAILBOX_NOT_FOUND",
        f"unknown mailbox {ref!r} for account {account_uuid}",
        hint,
        "unknown mailbox for the account",
    )


def _merged_refs(existing: Any, folders: Sequence[str]) -> list[str]:
    refs = list(existing) if isinstance(existing, list) else []
    seen = {str(ref).casefold() for ref in refs}
    for folder in folders:
        folded = folder.casefold()
        if folded not in seen:
            refs.append(folder)
            seen.add(folded)
    return refs


def _removed_refs(existing: Any, folders: Sequence[str], account: str) -> list[str]:
    if not isinstance(existing, list):
        raise usage_error(
            f"account {account!r} has no mailbox_list to remove folders from",
            "run `mailquery config list` to see the declared folders",
            "account has no mailbox_list",
        )
    remaining = [str(ref) for ref in existing]
    for folder in _dedupe(folders):
        index = next(
            (position for position, ref in enumerate(remaining) if ref.casefold() == folder.casefold()),
            None,
        )
        if index is None:
            raise usage_error(
                f"mailbox {folder!r} is not declared for account {account!r}",
                "run `mailquery config list` to see the declared folders",
                "mailbox not declared for the account",
            )
        remaining.pop(index)
    return remaining


def _dedupe(values: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for value in values:
        folded = value.casefold()
        if folded not in seen:
            seen.add(folded)
            unique.append(value)
    return unique


def _platform_override(mail_root: Path | None, accounts_db: Path | None) -> str | None:
    return "darwin" if (mail_root is not None or accounts_db is not None) else None


@contextmanager
def _open_driver(
    driver: str,
    *,
    native: str,
    home_path: Path,
    mail_root: Path | None,
    accounts_db: Path | None,
    backend: Any,
    registry: BackendRegistry,
) -> Iterator[Any]:
    if driver == native:
        instance = backend
        if instance is None:
            instance = get_backend(
                platform=_platform_override(mail_root, accounts_db),
                mail_root=mail_root,
                accounts_db=accounts_db,
                tmp_root=home_path / "tmp",
            )
        _bind(instance, "command", "config")
        _bind(instance, "home", home_path)
        try:
            yield instance
        finally:
            _close(instance)
        return
    context = PluginContext(
        home=home_path,
        tmp_dir=home_path / "tmp",
        native_ids=PluginNativeIds(home_path, driver),
    )
    opened: dict[str, Any] = {}
    try:
        opened = registry.open_drivers([driver], context=context)
        yield opened[driver]
    finally:
        for instance in opened.values():
            _close(instance)
        _close_native_ids(context)


def _bind(instance: Any, kind: str, value: Any) -> None:
    binder = getattr(instance, f"bind_{kind}", None)
    if callable(binder):
        binder(value)


def _close(instance: Any) -> None:
    closer = getattr(instance, "close", None)
    if callable(closer):
        try:
            closer()
        except Exception:  # noqa: BLE001 - closing must not mask the result
            pass


def _close_native_ids(context: PluginContext) -> None:
    access = context.native_ids
    if access is None:
        return
    try:
        access.close()
    except Exception:  # noqa: BLE001 - closing must not mask the result
        pass
