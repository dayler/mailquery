"""``mailquery init``: guided creation and re-configuration of ``config.toml``.

The wizard runs with no external runtime dependencies. It opens the installed
plugins, checks their environment, lists their selectable accounts, declares the
selected accounts with ``INBOX`` only, previews and writes the file through
:func:`mailquery.config_writer.apply_config_change` and finishes with the
optional next steps. It never reads or writes a ``<driver>.toml`` store and
never lists folders.
"""

from __future__ import annotations

import re
import subprocess
import sys
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

from mailquery import config as config_mod
from mailquery.backends.registry import BackendRegistry
from mailquery.cli_style import TerminalStyle
from mailquery.config import CONFIG_FILENAME, load_config
from mailquery.config_writer import (
    apply_config_change,
    load_raw_config,
    parse_scalar_text,
    render_config_toml,
)
from mailquery.errors import CODE_EXIT, MailqueryError, config_error, usage_error
from mailquery.init_view import render_closing, render_preview, render_summary
from mailquery.plugins import PluginContext
from mailquery.plugins.api import DETAIL_MAX_BYTES
from mailquery.plugins.runtime import sanitize_error_field
from mailquery.uid import driver_unknown, is_valid_driver
from mailquery.warnings import is_valid_warning_code

_INIT_EPILOG = """\
Examples:
  mailquery init
  mailquery init --dry-run
  mailquery init --yes --account "apple_mail:iCloud (you@icloud.com)"
  mailquery init --advanced

Notes:
  Walks through: environment checks over the installed plugins, account
  selection from the healthy plugins, optional advanced options (--advanced,
  interactive only), a preview of config.toml, a safe write and a final
  verification. New accounts are declared with INBOX only; add folders
  later with `mailquery mailboxes --text --account "<driver>:<account>"` and
  `mailquery config add "<driver>:<account>" "<folder path>"`.
  --account requires the <driver>: prefix and is repeatable. --yes needs at
  least one --account and skips the confirmation. --dry-run prints the full
  file or a unified diff and writes nothing. Without a terminal and without
  --yes together with --account, the command fails with E_USAGE.
  The command has no external runtime dependencies, never changes a mail store,
  never touches <driver>.toml and is never exposed as an MCP tool.
"""

#: Advanced keys asked by ``--advanced``, with the prompt shown for each one.
_ADVANCED_KEYS = (
    ("commands.search.max_age", "Maximum message age (for example 1y, 6mo or none)"),
    ("commands.attachments.enabled", "Process attachments (true or false)"),
    ("commands.url_display", "URL display (neutralize, keep or strip)"),
)

#: Code and exit path used when the environment cannot be used.
_ENVIRONMENT_CODE = "E_PERMISSION"
_MACOS_FDA_SETTINGS_URL = (
    "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"
)
_ERROR_CODE_RE = re.compile(r"\bE_[A-Z0-9_]+\b")


@dataclass
class _Target:
    """One selectable account and the driver instance that lists it."""

    driver: str
    instance: Any
    row: dict[str, Any]

    @property
    def uuid(self) -> str:
        return str(self.row.get("uuid") or "")

    @property
    def label(self) -> str:
        return str(self.row.get("label") or self.uuid)


def register_init_parser(
    subparsers: Any, help_formatter: Any, style_parser: Any
) -> None:
    """Register the ``init`` command and its options."""
    parser = subparsers.add_parser(
        "init",
        help="create or update ~/.mailquery/config.toml with a guided setup",
        description="Create or update ~/.mailquery/config.toml with a guided setup.",
        epilog=_INIT_EPILOG,
        formatter_class=help_formatter,
    )
    parser.set_defaults(command="init")
    style_parser(parser, root=False)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the new file or a unified diff without writing",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="non-interactive mode; skips the confirmation and needs --account",
    )
    parser.add_argument(
        "--account",
        action="append",
        default=[],
        metavar="<account>",
        help="account to declare, repeatable (<driver>:<label | email | uuid>)",
    )
    parser.add_argument(
        "--advanced",
        action="store_true",
        help="interactive only: ask for commands.search.max_age, "
        "commands.attachments.enabled and commands.url_display",
    )


def run_init(
    args: Any,
    home_path: Path,
    *,
    registry: BackendRegistry | None,
    compact: bool,
    stdin: Any = None,
    stdout: Any = None,
) -> int:
    """Run the ``mailquery init`` wizard and return the process exit code."""
    del compact  # init writes text, never JSON
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    accounts = [str(value) for value in (getattr(args, "account", None) or [])]
    yes = bool(getattr(args, "yes", False))
    dry_run = bool(getattr(args, "dry_run", False))
    advanced = bool(getattr(args, "advanced", False))
    interactive = _isatty(stdin)
    if yes and not accounts:
        raise usage_error(
            "--yes requires at least one --account",
            'add --account "<driver>:<account>", for example '
            '`mailquery init --yes --account "<driver>:<account>"`',
        )
    if not interactive and not (yes and accounts):
        raise usage_error(
            "non-interactive use requires --yes and at least one --account",
            'run `mailquery init --yes --account "<driver>:<account>"` from a script or '
            "run it in a terminal",
        )
    registry = registry or BackendRegistry()
    for raw in accounts:
        _split_account(raw, registry)
    style = TerminalStyle.for_stream(stdout)
    warnings: list[str] = []
    opened: list[tuple[str, Any]] = []
    try:
        dash = "\u2014" if style.unicode else "-"
        _write(stdout, style.banner(f"mailquery init {dash} Guided setup"))
        _write(stdout, style.step(1, 4, "Environment"))
        opened = _open_plugins(registry, home_path, stdout, style, warnings)
        _flush_warnings(warnings, stdout, style)
        healthy = _run_environment_checks(opened, interactive, stdin, stdout, style)
        _write(stdout, style.step(2, 4, "Accounts"))
        targets = _collect_targets(healthy, stdout, style)
        _flush_warnings(warnings, stdout, style)
        if not targets:
            raise usage_error(
                "no accounts were found",
                "run `mailquery doctor` and declare an account with --account",
            )
        config = load_config(home_path, registry=registry)
        if accounts:
            selections = _resolve_selection(accounts, targets, registry)
        else:
            preselected = _declared_selection(config, targets)
            selections = _ask_selection(targets, preselected, stdin, stdout, style)
        if not selections:
            raise usage_error(
                "no accounts selected",
                "select at least one account or pass --account",
            )
        before = load_raw_config(home_path)
        doc, keys = _document_with_selection(before, selections, config)
        if advanced and interactive:
            _apply_advanced(doc, stdin, stdout, style)
        _warn_missing_inbox(selections, keys, stdout, style)
        _write(stdout, style.step(3, 4, "Review & save"))
        wrote = _commit(
            home_path,
            before,
            doc,
            keys,
            dry_run,
            yes,
            interactive,
            stdin,
            stdout,
            style,
            registry=registry,
        )
        if not wrote:
            return 0
        _verify(healthy, stdout, style)
        _flush_warnings(warnings, stdout, style)
        _closing(stdout, keys, style)
        return 0
    finally:
        _close_instances(opened)


# --------------------------------------------------------------------------- #
# Environment checks
# --------------------------------------------------------------------------- #


def _environment_error_code(failed: Sequence[dict[str, Any]]) -> str:
    """Choose the documented exit error code matching the failed checks."""
    found: list[str] = []
    for check in failed:
        code = check.get("code")
        if isinstance(code, str) and code in CODE_EXIT:
            found.append(code)
            continue
        detail = str(check.get("detail") or "")
        for token in _ERROR_CODE_RE.findall(detail):
            if token in CODE_EXIT:
                found.append(token)
    return found[0] if found else _ENVIRONMENT_CODE


def _open_macos_fda_settings(stdout: Any) -> None:
    """Open macOS System Settings to the Full Disk Access pane."""
    try:
        subprocess.run(["open", _MACOS_FDA_SETTINGS_URL], check=False)
    except OSError as exc:
        _write(stdout, f"Could not open System Settings: {exc}\n")


def _abort_environment(code: str) -> MailqueryError:
    return MailqueryError(
        code,
        "the environment is not usable, so config.toml was not written",
        "fix the reported checks, run `mailquery doctor` and try again",
        "environment checks failed",
    )


def _doctor_failures(
    instances: Sequence[tuple[str, Any]],
) -> tuple[list[tuple[str, Any]], list[tuple[str, dict[str, Any]]]]:
    """Split the opened plugins into those whose checks pass and those that fail."""
    passing: list[tuple[str, Any]] = []
    failed: list[tuple[str, dict[str, Any]]] = []
    for driver, instance in instances:
        try:
            checks = list(instance.doctor_checks())
        except Exception as exc:  # noqa: BLE001 - one failing check must not abort init
            checks = [{"name": "driver", "ok": False, "detail": f"cannot run checks: {exc}"}]
        broken = [check for check in checks if not check.get("ok")]
        if broken:
            failed.extend((driver, check) for check in broken)
        else:
            passing.append((driver, instance))
    return passing, failed


def _run_environment_checks(
    instances: Sequence[tuple[str, Any]],
    interactive: bool,
    stdin: Any,
    stdout: Any,
    style: TerminalStyle,
) -> list[tuple[str, Any]]:
    """Check every opened plugin, retrying in interactive mode until one passes."""
    if not instances:
        _write(stdout, f"  {style.fail('Environment checks failed:')}\n")
        _write(stdout, "    driver: no installed driver plugin is usable\n")
        raise _abort_environment(_ENVIRONMENT_CODE)
    while True:
        passing, failed = _doctor_failures(instances)
        if not failed:
            _write(stdout, f"  {style.ok('Environment checks passed.')}\n")
            return passing
        _write(stdout, f"  {style.fail('Environment checks failed:')}\n")
        for driver, check in failed:
            _write(stdout, f"    {driver}: {check.get('name')}: {check.get('detail')}\n")
        if passing:
            _write(
                stdout,
                f"  {style.warn(f'Continuing with {len(passing)} healthy plugin(s).')}\n",
            )
            return passing
        if sys.platform == "darwin":
            _write(
                stdout,
                "  Grant Full Disk Access in System Settings > Privacy & Security "
                "> Full Disk Access.\n",
            )
        elif sys.platform == "win32":
            _write(stdout, "  Open Outlook and allow access when it asks.\n")
        code = _environment_error_code([check for _, check in failed])
        if not interactive:
            raise _abort_environment(code)
        prompt = (
            "  Retry after fixing it? [Y/n/o to open System Settings] "
            if sys.platform == "darwin"
            else "  Retry after fixing it? [Y/n] "
        )
        answer = _ask(stdin, stdout, prompt)
        if answer is None or answer.strip().lower() in ("n", "no"):
            raise _abort_environment(code)
        if sys.platform == "darwin" and answer.strip().lower() in ("o", "open"):
            _open_macos_fda_settings(stdout)
            follow_up = _ask(
                stdin, stdout, "  Press Enter to retry, or type n to abort [Y/n] "
            )
            if follow_up is None or follow_up.strip().lower() in ("n", "no"):
                raise _abort_environment(code)


# --------------------------------------------------------------------------- #
# Account discovery and selection
# --------------------------------------------------------------------------- #


def _warning_sink(warnings: list[str]) -> Callable[[str, str], None]:
    """Append one sanitized ``"<code>: <detail>"`` warning emitted by a plugin."""

    def emit(code: str, detail: str = "") -> None:
        if not is_valid_warning_code(code):
            return
        text = sanitize_error_field(detail, DETAIL_MAX_BYTES)
        warnings.append(f"{code}: {text}" if text else f"{code}:")

    return emit


def _flush_warnings(warnings: list[str], stdout: Any, style: TerminalStyle) -> None:
    """Print collected plugin warnings one per line and clear the list."""
    for warning in warnings:
        _write(stdout, f"  {style.dim(warning)}\n")
    warnings.clear()


def _open_plugins(
    registry: BackendRegistry,
    home_path: Path,
    stdout: Any,
    style: TerminalStyle,
    warnings: list[str],
) -> list[tuple[str, Any]]:
    """Open every installed plugin; a failed one is reported and skipped."""
    opened: list[tuple[str, Any]] = []
    for driver in sorted(registry.installed()):
        context = PluginContext(
            home=home_path,
            tmp_dir=home_path / "tmp",
            driver=driver,
            emit_warning=_warning_sink(warnings),
        )
        try:
            instance = registry.open(driver, context=context)
        except Exception as exc:  # noqa: BLE001 - one bad plugin must not abort init
            _report_plugin_failure(stdout, driver, exc, style)
            continue
        opened.append((driver, instance))
    return opened


def _collect_targets(
    instances: Sequence[tuple[str, Any]],
    stdout: Any,
    style: TerminalStyle,
) -> list[_Target]:
    """List the selectable accounts of every plugin, skipping failed and excluded ones."""
    targets: list[_Target] = []
    for driver, instance in instances:
        try:
            rows = list(instance.accounts())
        except Exception as exc:  # noqa: BLE001 - one bad plugin must not abort init
            _report_plugin_failure(stdout, driver, exc, style)
            continue
        for row in rows:
            if row.get("excluded_reason") is not None:
                continue
            targets.append(_Target(driver, instance, dict(row)))
    return targets


def _report_plugin_failure(
    stdout: Any, driver: str, exc: Exception, style: TerminalStyle
) -> None:
    """Show a failed plugin's hint and keep going with the other drivers."""
    detail = str(getattr(exc, "detail", "") or "") or str(exc)
    _write(stdout, f"  {style.warn(f'Skipping plugin {driver}: {detail}')}\n")
    hint = str(getattr(exc, "hint", "") or "")
    if hint:
        _write(stdout, f"    Hint: {hint}\n")


def _declared_selection(
    config: Any, targets: Sequence[_Target]
) -> list[tuple[_Target, str]]:
    """Targets already declared in ``[scope]``, in declaration order."""
    selected: list[tuple[_Target, str]] = []
    for entry in config.scopes:
        target = _match_target(entry.driver, entry.account_ref, targets)
        if target is not None:
            selected = _append_unique(selected, (target, entry.account_ref))
    return selected


def _resolve_selection(
    accounts: Sequence[str],
    targets: Sequence[_Target],
    registry: BackendRegistry,
) -> list[tuple[_Target, str]]:
    """Resolve every ``--account`` value against the discovered accounts."""
    selected: list[tuple[_Target, str]] = []
    for raw in accounts:
        driver, ref = _split_account(str(raw), registry)
        pool = [target for target in targets if target.driver == driver]
        if not pool:
            raise MailqueryError(
                "E_CONFIG_ACCOUNT_UNKNOWN",
                f"account {ref!r} is not available from driver {driver!r}",
                "run `mailquery doctor`; a failed plugin is reported with its hint",
                "unknown account",
            )
        row = config_mod._resolve_account(
            ref,
            [target.row for target in pool],
            opaque=not config_mod.accepts_uuid_prefix(pool[0].instance),
        )
        uuid = str(row.get("uuid") or "")
        target = next(target for target in pool if target.uuid == uuid)
        selected = _append_unique(selected, (target, ref))
    return selected


def _match_target(
    driver: str, ref: str, targets: Sequence[_Target]
) -> _Target | None:
    pool = [target for target in targets if target.driver == driver]
    if not pool:
        return None
    try:
        row = config_mod._resolve_account(
            ref,
            [target.row for target in pool],
            opaque=not config_mod.accepts_uuid_prefix(pool[0].instance),
        )
    except MailqueryError:
        return None
    uuid = str(row.get("uuid") or "")
    return next((target for target in pool if target.uuid == uuid), None)


def _ask_selection(
    targets: Sequence[_Target],
    preselected: Sequence[tuple[_Target, str]],
    stdin: Any,
    stdout: Any,
    style: TerminalStyle,
) -> list[tuple[_Target, str]]:
    """Show the accounts and read a comma-separated list of numbers."""
    preselected_uuids = {target.uuid for target, _ in preselected}
    _write(stdout, "  Accounts found:\n")
    for index, target in enumerate(targets, 1):
        is_marked = target.uuid in preselected_uuids
        box = style.success("[*]") if is_marked else style.dim("[ ]")
        kind = style.dim(f"({target.driver})")
        _write(stdout, f"    {box} {index}. {target.label} {kind}\n")
    answer = _ask(
        stdin,
        stdout,
        "\n  Select accounts by number (comma-separated, empty keeps the current "
        "selection): ",
    )
    if answer is None or not answer.strip():
        return list(preselected)
    selected: list[tuple[_Target, str]] = []
    for part in answer.replace(",", " ").split():
        try:
            number = int(part)
        except ValueError:
            raise usage_error(
                f"invalid account selection: {part!r}",
                "type the numbers shown before the accounts, comma-separated",
            ) from None
        if not 1 <= number <= len(targets):
            raise usage_error(
                f"account selection out of range: {number}",
                "type a number between 1 and the number of listed accounts",
            )
        target = targets[number - 1]
        selected = _append_unique(selected, (target, target.label))
    return selected


def _split_account(raw: str, registry: BackendRegistry) -> tuple[str, str]:
    if ":" not in raw:
        raise usage_error(
            f"account {raw!r} is missing the <driver>: prefix",
            'write the account as <driver>:<cuenta>',
            "account argument without a driver prefix",
        )
    prefix, ref = raw.split(":", 1)
    if not is_valid_driver(prefix) or not registry.is_installed(prefix):
        raise driver_unknown(prefix)
    if not ref.strip():
        raise usage_error(
            "empty account identifier",
            "declare the account after the driver prefix as <driver>:<cuenta>",
        )
    return prefix, ref


def _append_unique(
    selected: list[tuple[_Target, str]], item: tuple[_Target, str]
) -> list[tuple[_Target, str]]:
    if any(target.uuid == item[0].uuid and target.driver == item[0].driver for target, _ in selected):
        return selected
    return [*selected, item]


# --------------------------------------------------------------------------- #
# Document, advanced options and write
# --------------------------------------------------------------------------- #


def _document_with_selection(
    before: dict[str, Any],
    selections: Sequence[tuple[_Target, str]],
    config: Any,
) -> tuple[dict[str, Any], list[str]]:
    """Preserve the existing document and add the selected accounts."""
    doc = deepcopy(before)
    scope = doc.get("scope")
    if scope is None:
        scope = {}
    if not isinstance(scope, dict):
        raise config_error(
            "[scope] must be a TOML table",
            "fix the scope section before running init",
        )
    keys: list[str] = []
    for target, ref in selections:
        key = _existing_key(config, target) or _new_key(target, ref)
        if key not in scope:
            scope[key] = {}
        keys.append(key)
    if scope:
        doc["scope"] = scope
    return doc, keys


def _existing_key(config: Any, target: _Target) -> str | None:
    for entry in config.scopes:
        if entry.driver != target.driver:
            continue
        match = _match_target(entry.driver, entry.account_ref, [target])
        if match is not None and match.uuid == target.uuid:
            return entry.key
    return None


def _new_key(target: _Target, ref: str) -> str:
    return f"{target.driver}:{ref}"


def _apply_advanced(
    doc: dict[str, Any], stdin: Any, stdout: Any, style: TerminalStyle
) -> None:
    """Ask once per advanced key; an empty answer keeps the current value."""
    _write(stdout, f"\n  {style.bold('Advanced options:')}\n")
    for key, label in _ADVANCED_KEYS:
        rejected: MailqueryError | None = None
        while True:
            answer = _ask(
                stdin, stdout, f"  {label} (empty keeps the current value): "
            )
            if answer is None:
                if rejected is not None:
                    raise rejected
                break
            if not answer.strip():
                break
            try:
                value = parse_scalar_text(key, answer)
            except MailqueryError as exc:
                rejected = exc
                _write(stdout, f"  {style.warn(f'Invalid value: {exc.message}. {exc.hint}')}\n")
                continue
            _store_advanced(doc, key, value)
            break


def _store_advanced(doc: dict[str, Any], key: str, value: Any) -> None:
    """Store ``value`` at the dotted ``key`` path, creating missing tables."""
    parts = key.split(".")
    table = doc
    for depth, part in enumerate(parts[:-1], 1):
        child = table.get(part)
        if child is None:
            child = {}
            table[part] = child
        elif not isinstance(child, dict):
            path = ".".join(parts[:depth])
            raise config_error(
                f"[{path}] must be a TOML table",
                f"fix the [{path}] section before running init",
            )
        table = child
    table[parts[-1]] = value


def _warn_missing_inbox(
    selections: Sequence[tuple[_Target, str]],
    keys: Sequence[str],
    stdout: Any,
    style: TerminalStyle,
) -> None:
    """Point accounts without INBOX to the folder commands."""
    for (target, _), key in zip(selections, keys):
        if _has_inbox(target):
            continue
        mailboxes_cmd = f'mailquery mailboxes --text --account "{key}"'
        add_cmd = f'mailquery config add "{key}" "<folder path>"'
        _write(
            stdout,
            f'\n  {style.warn(f"Warning: account {key!r} has no INBOX folder.")}\n'
            "    Add at least one folder with:\n"
            f"      {style.command(mailboxes_cmd)}\n"
            f"      {style.command(add_cmd)}\n",
        )


def _has_inbox(target: _Target) -> bool:
    try:
        rows = list(target.instance.mailboxes())
    except Exception:  # noqa: BLE001 - an unknown folder set is not a write blocker
        return True
    return any(
        str(row.get("account_uuid")) == target.uuid and row.get("is_inbox")
        for row in rows
    )


def _commit(
    home_path: Path,
    before: dict[str, Any],
    doc: dict[str, Any],
    keys: Sequence[str],
    dry_run: bool,
    yes: bool,
    interactive: bool,
    stdin: Any,
    stdout: Any,
    style: TerminalStyle,
    *,
    registry: BackendRegistry,
) -> bool:
    """Preview, confirm and write through the shared safe writer."""
    text = render_config_toml(doc)
    preview = apply_config_change(home_path, text, dry_run=True, registry=registry)
    if not preview.changed:
        _write(stdout, f"  {style.dim('No changes.')}\n")
        return False
    config_path = home_path / CONFIG_FILENAME
    is_update = config_path.exists()
    _write(stdout, render_summary(config_path, before, doc, keys, _ADVANCED_KEYS, style))
    _write(stdout, render_preview(preview.preview or "", is_update, style))
    if dry_run:
        return False
    if interactive and not yes:
        if not _confirm(stdin, stdout, f"\n  Write {config_path}? [y/N] "):
            _write(stdout, f"  {style.dim('Aborted; nothing was written.')}\n")
            return False
    result = apply_config_change(home_path, text, registry=registry)
    action = "Updated" if result.backup_path is not None else "Created"
    _write(stdout, f"\n  {style.ok(f'{action} {config_path}')}\n")
    if result.backup_path is not None:
        _write(stdout, f"  {style.dim(f'Backup: {result.backup_path}')}\n")
    return True


def _verify(
    instances: Sequence[tuple[str, Any]], stdout: Any, style: TerminalStyle
) -> None:
    """Run the doctor checks of the healthy plugins again after the write."""
    failed: list[tuple[str, dict[str, Any]]] = []
    for driver, instance in instances:
        try:
            checks = list(instance.doctor_checks())
        except Exception as exc:  # noqa: BLE001 - verification never masks the write
            _write(stdout, f"  {style.warn(f'Verification skipped for {driver}: {exc}')}\n")
            continue
        for check in checks:
            if not check.get("ok"):
                failed.append((driver, check))
    if failed:
        _write(stdout, f"  {style.fail('Verification found failing checks:')}\n")
        for driver, check in failed:
            _write(stdout, f"    {driver}: {check.get('name')}: {check.get('detail')}\n")
        return
    _write(stdout, f"  {style.ok('Verification passed: doctor checks are ok.')}\n")


def _closing(stdout: Any, keys: Sequence[str], style: TerminalStyle) -> None:
    """Print the folder reminder and the two optional next steps, in English."""
    _write(stdout, render_closing(keys, style))


# --------------------------------------------------------------------------- #
# Shared helpers
# --------------------------------------------------------------------------- #


def _isatty(stream: Any) -> bool:
    isatty = getattr(stream, "isatty", None)
    try:
        return bool(isatty()) if callable(isatty) else False
    except (OSError, ValueError):
        return False


def _ask(stdin: Any, stdout: Any, prompt: str) -> str | None:
    _write(stdout, prompt)
    line = stdin.readline()
    if line == "":
        return None
    return str(line).rstrip("\r\n")


def _confirm(stdin: Any, stdout: Any, prompt: str) -> bool:
    answer = _ask(stdin, stdout, prompt)
    return answer is not None and answer.strip().lower() in ("y", "yes")


def _write(stdout: Any, text: str) -> None:
    stdout.write(text)
    flush = getattr(stdout, "flush", None)
    if callable(flush):
        flush()


def _close(instance: Any) -> None:
    closer = getattr(instance, "close", None)
    if callable(closer):
        try:
            closer()
        except Exception:  # noqa: BLE001 - closing must not mask the result
            pass


def _close_instances(instances: Sequence[tuple[str, Any]]) -> None:
    seen: set[int] = set()
    for _, instance in instances:
        if id(instance) in seen:
            continue
        seen.add(id(instance))
        _close(instance)
