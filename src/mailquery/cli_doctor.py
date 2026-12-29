"""Environment and read-only diagnosis for the ``doctor`` command.

The report always exits 0 when the diagnosis can run. ``checks[]`` holds only
the common checks of the core (``python``, ``home``, ``driver``, ``config``,
``state``, ``lock``). Every plugin declared in ``config.toml`` is reported
uniformly under ``plugins[]``: its ``doctor_checks()``, its ``config``
resolution and, when it cannot be used, a failing ``plugin`` check and the
``W_PLUGIN_UNAVAILABLE`` warning. A configuration without ``[scope]`` blocks
opens no plugin.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import stat
import sys
import textwrap
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from mailquery import __version__, _platform, telemetry_hooks
from mailquery.backends.registry import BackendRegistry
from mailquery.config import (
    APP_HOME_SUBDIRS,
    DEFAULT_LOG_LEVEL,
    DEFAULT_LOOKBACK,
    DEFAULT_MAX_SIZE_MB,
    Config,
    declared_drivers,
    ensure_app_home,
    load_config,
    resolve_scope,
)
from mailquery.errors import MailqueryError, error_detail
from mailquery.logging_setup import close_logging, get_logger, log_event, setup_logging
from mailquery.native_ids import PluginNativeIds
from mailquery.output import build_success_envelope, now_iso, sanitize_text, write_json
from mailquery.plugins import PluginContext, call_driver, wrap_driver
from mailquery.search_plugins import config_for_drivers
from mailquery.state import RunLock, StateStore
from mailquery.warnings import is_valid_warning_code, plugin_unavailable_warning

#: Check names the core owns in the ``plugins`` section of ``doctor``.
_DOCTOR_PLUGIN_RESERVED_CHECKS = frozenset({"config", "plugin"})
#: ``detail`` of a check skipped because a check it depends on failed.
_NOT_EVALUATED_DETAIL = re.compile(r"^not evaluated: .+ failed$")
#: Top-level checks of the report, in output order.
_COMMON_CHECKS = ("python", "home", "driver", "config", "state", "lock")
#: Lock file name inside ``~/.mailquery/locks``.
_LOCK_FILENAME = "mailquery.lock"


def help_width() -> int:
    """Return a stable help width between 80 and 100 columns."""
    try:
        import shutil  # lazy: pulls bz2/lzma/zstd, only needed for report width

        columns = shutil.get_terminal_size(fallback=(100, 24)).columns
    except OSError:  # pragma: no cover - exotic environments
        columns = 100
    return max(80, min(columns, 100))


def close_logging_handlers() -> None:
    """Close the ``mailquery`` log handlers and clear the run correlation id."""
    close_logging()


def best_effort_logger(
    home_path: Path,
    level: str | None,
    max_size_mb: int = DEFAULT_MAX_SIZE_MB,
    json: bool = False,
) -> Any:
    """Set up the CLI logger without ever failing the command."""
    try:
        ensure_app_home(home_path)
        close_logging_handlers()
        setup_logging(home_path, level or DEFAULT_LOG_LEVEL, max_size_mb, json)
    except Exception:  # noqa: BLE001 - logging is never fatal
        return None
    return get_logger("mailquery.cli")


def _doctor_log_settings(
    home_path: Path, log_level: str | None, registry: BackendRegistry | None = None
) -> tuple[str, int, bool, Config | None]:
    """Resolve doctor logging settings: flag, then config, then defaults."""
    try:
        config = load_config(home_path, registry=registry)
    except Exception:  # noqa: BLE001 - doctor diagnoses broken configs itself
        return log_level or DEFAULT_LOG_LEVEL, DEFAULT_MAX_SIZE_MB, False, None
    return (
        log_level or config.logging.level,
        config.logging.max_size_mb,
        config.logging.json,
        config,
    )


def run_doctor(
    home_path: Path,
    log_level: str | None,
    *,
    registry: BackendRegistry | None = None,
    json_output: bool = False,
    failures: bool = False,
    compact: bool = False,
    argv: Sequence[str] = (),
) -> int:
    """Run ``doctor``, write the report and return the process exit code."""
    level, max_size_mb, json_log, config = _doctor_log_settings(home_path, log_level, registry)
    logger = best_effort_logger(home_path, level, max_size_mb, json_log)
    run = _DoctorRun(home_path)
    telemetry = telemetry_hooks.doctor_start(config, home_path, argv)

    def emit(checks: list[dict]) -> str:
        return _emit_doctor_report(
            checks, list(run.plugins), list(run.warnings), json_output,
            logger, failures=failures, compact=compact,
        )

    run.emit = lambda: emit(run.ordered())
    checks: list[dict] = []
    try:
        active = registry if registry is not None else BackendRegistry()
        checks = _collect_doctor_checks(home_path, run, active)
    except Exception as exc:  # noqa: BLE001 - doctor never raises
        checks = [{"name": "doctor", "ok": False, "detail": error_detail(exc)}]
    stdout_text = emit(checks)
    telemetry_hooks.doctor_finish(telemetry, run, stdout_text)
    return 0


def _emit_doctor_report(
    checks: list[dict],
    plugins: list[dict],
    warnings: list[str],
    json_output: bool,
    logger: Any,
    *,
    failures: bool = False,
    compact: bool = False,
) -> str:
    """Write the doctor payload (JSON or text report), log the end line and return the written text."""
    total_checks, passed_checks = _doctor_totals(checks, plugins)
    if failures:
        kept_checks, not_evaluated = _filter_doctor_checks(checks)
        body = {
            "version": __version__,
            "checks": kept_checks,
            "not_evaluated": not_evaluated,
            "plugins": _filter_doctor_plugins(plugins),
            "warnings": list(warnings),
        }
    else:
        body = {"version": __version__, "checks": checks, "plugins": plugins, "warnings": list(warnings)}
    payload = build_success_envelope("doctor", body)
    if json_output:
        stdout_text = write_json(payload, compact)
    else:
        stdout_text = (
            _render_doctor_report(
                payload,
                failures=failures,
                totals=(passed_checks, total_checks),
            )
            + "\n"
        )
        sys.stdout.write(stdout_text)
        sys.stdout.flush()
    if logger is not None:
        log_event(
            logger,
            logging.INFO,
            (
                ("command", "doctor"),
                ("exit_code", 0),
                ("checks", f"{passed_checks}/{total_checks}"),
            ),
            text="event=end",
        )
    return stdout_text


def _doctor_totals(checks: list[dict], plugins: list[dict]) -> tuple[int, int]:
    """Total and passed checks of the whole report, plugin checks included."""
    every = [*checks, *(
        check for plugin in plugins for check in (plugin.get("checks") or [])
        if isinstance(check, dict)
    )]
    return len(every), sum(1 for check in every if check.get("ok"))


def _filter_doctor_checks(checks: list[dict]) -> tuple[list[dict], list[str]]:
    """Split ``checks`` into the failing ones and the names of the not evaluated."""
    failing: list[dict] = []
    not_evaluated: list[str] = []
    for check in checks:
        if check.get("ok"):
            continue
        detail = str(check.get("detail", ""))
        if _NOT_EVALUATED_DETAIL.match(detail):
            not_evaluated.append(str(check.get("name", "")))
        else:
            failing.append(check)
    return failing, not_evaluated


def _filter_doctor_plugins(plugins: list[dict]) -> list[dict]:
    """Keep the plugins with a failing check or with a check not evaluated."""
    kept: list[dict] = []
    for plugin in plugins:
        failing, not_evaluated = _filter_doctor_checks(plugin.get("checks") or [])
        if not failing and not not_evaluated:
            continue
        kept.append(
            {
                "driver": plugin.get("driver", ""),
                "checks": failing,
                "not_evaluated": not_evaluated,
            }
        )
    return kept


def _render_doctor_report(
    payload: dict,
    *,
    failures: bool = False,
    totals: tuple[int, int] | None = None,
) -> str:
    """Render the doctor payload as a human-readable report in help style."""
    checks = [c for c in payload.get("checks") or [] if isinstance(c, dict)]
    plugins = [p for p in payload.get("plugins") or [] if isinstance(p, dict)]
    warnings = [str(warning) for warning in payload.get("warnings") or []]
    width = help_width()
    every_check = [*checks, *(
        check for plugin in plugins for check in (plugin.get("checks") or [])
        if isinstance(check, dict)
    )]
    name_width = min(
        20, max((len(str(check.get("name", ""))) for check in every_check), default=0)
    )

    lines = [
        "mailquery doctor - environment and read-only diagnosis",
        f"Generated at: {payload.get('generated_at', now_iso())}",
        "",
    ]
    if failures:
        lines.append(
            _render_failure_sections(payload, checks, plugins, name_width=name_width, width=width)
        )
    else:
        lines.append("Checks:")
        lines.extend(_render_check_rows(checks, name_width=name_width, width=width))
        for plugin in plugins:
            rows = _render_check_rows(
                plugin.get("checks") or [], name_width=name_width, width=width, indent="    "
            )
            lines.extend(["", "Plugins:", f"  {plugin.get('driver', '')}", *rows])
    passed, total = totals if totals is not None else (
        sum(1 for check in every_check if check.get("ok")), len(every_check)
    )
    result = f"{passed}/{total} checks passed" + (
        f" ({total - passed} failed)" if total - passed else ""
    )
    lines.extend(["", f"Result: {result}"])
    if warnings:
        lines.extend(["", "Warnings:", *(f"  - {warning}" for warning in warnings)])
    lines.extend(
        [
            "",
            "Notes:",
            "  This report is read-only: mailquery never writes to a mail store.",
            "  mailquery writes only its own logs and temporaries under ~/.mailquery.",
            "  Use `mailquery doctor --json` for the machine-readable payload.",
        ]
    )
    return "\n".join(lines)


def _render_failure_sections(
    payload: dict, checks: list[dict], plugins: list[dict], *, name_width: int, width: int
) -> str:
    """Sections of ``doctor --failures``: only failures and the not evaluated line."""
    sections: list[list[str]] = []
    top_rows = _render_check_rows(checks, name_width=name_width, width=width)
    top_not_evaluated = [str(name) for name in payload.get("not_evaluated") or []]
    if top_not_evaluated:
        top_rows.append(f"not evaluated: {', '.join(top_not_evaluated)}")
    if top_rows:
        sections.append(["Checks:", *top_rows])
    for plugin in plugins:
        rows = _render_check_rows(
            plugin.get("checks") or [], name_width=name_width, width=width, indent="    "
        )
        names = [str(name) for name in plugin.get("not_evaluated") or []]
        if names:
            rows.append(f"    not evaluated: {', '.join(names)}")
        if rows:
            sections.append(["Plugins:", f"  {plugin.get('driver', '')}", *rows])
    if not sections:
        return "Checks:\nall checks passed"
    return "\n\n".join("\n".join(section) for section in sections)


def _render_check_rows(
    checks: list[dict],
    *,
    name_width: int,
    width: int,
    indent: str = "  ",
) -> list[str]:
    """One aligned row per check, wrapping ``detail`` to the report width."""
    rows: list[str] = []
    for check in checks:
        if not isinstance(check, dict):
            continue
        status = "[ok]  " if check.get("ok") else "[FAIL]"
        prefix = f"{indent}{status} {str(check.get('name', '')).ljust(name_width)}  "
        detail = str(check.get("detail", "")).replace("\n", " ").strip()
        wrapped = textwrap.wrap(detail, width=max(20, width - len(prefix))) or [""]
        rows.append(prefix + wrapped[0])
        rows.extend(" " * len(prefix) + extra for extra in wrapped[1:])
    return rows


class _DoctorRun:
    """Progress of one ``doctor`` run, shared with a plugin timeout hook.

    ``checks`` holds the finished common checks by name, ``config`` the parsed
    ``config.toml``, ``driver_ok`` the outcome of the metadata check per
    declared driver, ``plugins`` the plugin sections and ``warnings`` the
    session warnings (``W_PLUGIN_UNAVAILABLE`` of degraded plugins included).
    """

    def __init__(self, home_path: Path) -> None:
        self.home_path = home_path
        self.checks: dict[str, dict] = {}
        self.config: Config | None = None
        self.config_error: Exception | None = None
        self.driver_ok: dict[str, bool] = {}
        self.driver_errors: dict[str, Exception] = {}
        self.plugins: list[dict] = []
        self.warnings: list[str] = []
        self.emit: Callable[[], None] | None = None

    def record(self, name: str, ok: bool, detail: str) -> None:
        self.checks[name] = {"name": name, "ok": bool(ok), "detail": str(detail)}

    def ordered(self) -> list[dict]:
        """The six common checks in report order."""
        return [self.checks[name] for name in _COMMON_CHECKS if name in self.checks]


def _collect_doctor_checks(
    home_path: Path, run: _DoctorRun, registry: BackendRegistry
) -> list[dict]:
    """Evaluate the common checks and every declared plugin section."""
    version_text = ".".join(str(part) for part in sys.version_info[:3])
    run.record("python", sys.version_info >= (3, 11), version_text)

    _record_home_check(run, home_path)

    try:
        run.config = load_config(home_path, registry=registry)
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        run.config_error = exc

    _record_driver_check(run, registry)
    _record_state_check(run, home_path, registry)
    _record_lock_check(run, home_path)
    _record_config_check(run)
    run.plugins = _collect_plugin_sections(run, registry)
    return run.ordered()


def _record_home_check(run: _DoctorRun, home_path: Path) -> None:
    """``home``: existence, private modes and writability of the app home."""
    try:
        ensure_app_home(home_path)
        problems: list[str] = []
        windows = _platform.is_windows()
        for name in (None,) + tuple(APP_HOME_SUBDIRS):
            directory = home_path if name is None else home_path / name
            if not directory.is_dir():
                problems.append(f"missing {directory.name or directory}")
                continue
            if windows:
                continue  # POSIX modes are meaningless on Windows
            mode = stat.S_IMODE(directory.stat().st_mode)
            if mode != 0o700:
                problems.append(f"{directory.name or directory} mode={oct(mode)}")
        if windows and not problems:
            probe = home_path / "tmp" / f".doctor-probe-{os.getpid()}"
            try:
                probe.write_bytes(b"")
                probe.unlink()
            except OSError as exc:
                problems.append(f"not writable: {exc.strerror or exc}")
        if problems:
            run.record("home", False, "; ".join(problems))
        elif windows:
            run.record("home", True, f"{home_path} (writable)")
        else:
            run.record("home", True, f"{home_path} (mode 0700)")
    except OSError as exc:
        run.record("home", False, f"cannot create {home_path}: {exc.strerror or exc}")


def _record_state_check(
    run: _DoctorRun, home_path: Path, registry: BackendRegistry
) -> None:
    """``state``: schema and saved per-driver cursors of ``state.json``."""
    try:
        state_store = StateStore(home_path)
        state = state_store.load()
        info = state_store.load_info
        lookback = run.config.new.lookback if run.config is not None else DEFAULT_LOOKBACK
        if not info.exists:
            run.record(
                "state",
                True,
                "no state yet; the next new run is a first run and emits the messages "
                f"received in the last {lookback} before the newest message",
            )
            return
        detail = f"schema: {info.persisted_schema}"
        if state.cursors:
            entries = ", ".join(
                f"{driver} last_uid={cursor.last_uid}"
                for driver, cursor in sorted(state.cursors.items())
            )
            detail += f"; cursors: {entries}"
        else:
            detail += "; no cursor yet"
        run.record("state", True, detail)
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        run.record("state", False, error_detail(exc))


def _record_lock_check(run: _DoctorRun, home_path: Path) -> None:
    """``lock``: the run lock can be taken and released."""
    lock_path = home_path / "locks" / _LOCK_FILENAME
    try:
        lock = RunLock(home_path)
        lock.acquire()
        try:
            run.record("lock", True, f"available: {lock_path}")
        finally:
            lock.release()
    except MailqueryError as exc:
        if exc.code == "E_LOCKED":
            run.record("lock", False, f"held by another mailquery process: {lock_path}")
        else:
            run.record("lock", False, error_detail(exc))
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        run.record("lock", False, error_detail(exc))


def _format_driver_metadata(metadata: dict[str, Any]) -> str:
    """One ``driver`` detail entry: api, package version and the capability map."""
    capabilities = metadata.get("capabilities") or {}
    return (
        f"{metadata.get('driver')} (api={metadata.get('plugin_api')}; "
        f"pkg {metadata.get('version')}; "
        f"network={_bool_text(capabilities.get('network'))}; "
        f"readonly={capabilities.get('readonly', 'unknown')}; "
        f"body_local={_bool_text(capabilities.get('body_local'))}; "
        f"attachments={capabilities.get('attachments', 'unknown')}; "
        f"native_order={capabilities.get('native_order', 'unknown')})"
    )


def _bool_text(value: Any) -> str:
    """``true``/``false`` for the doctor detail."""
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def _driver_failure_detail(driver: str, exc: Exception) -> str:
    """Failure entry of the ``driver`` check: reason and hint of the error."""
    if isinstance(exc, MailqueryError):
        hint = f" (hint: {exc.hint})" if exc.hint else ""
        return f"{driver}: {exc.code}: {exc.message}{hint}"
    return f"{driver}: {error_detail(exc)}"


def _record_driver_check(run: _DoctorRun, registry: BackendRegistry) -> None:
    """``driver``: every declared driver is installed with a valid API 1 contract."""
    details: list[str] = []
    ok = True
    if run.config_error is not None:
        drivers: tuple[str, ...] = ()
        suffix = "declared drivers: unknown (config failed)"
    else:
        config = run.config if run.config is not None else Config(home=run.home_path)
        drivers = declared_drivers(config)
        suffix = "" if config.has_scopes else "no declared drivers"
    for driver in drivers:
        try:
            metadata = registry.info(driver)
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            ok = False
            run.driver_ok[driver] = False
            run.driver_errors[driver] = exc
            details.append(_driver_failure_detail(driver, exc))
        else:
            run.driver_ok[driver] = True
            details.append(_format_driver_metadata(metadata))
    if suffix:
        details.append(suffix)
    run.record("driver", ok, "; ".join(details) or "no declared drivers")


def _record_config_check(run: _DoctorRun) -> None:
    """``config``: syntax of ``config.toml`` and the declared account blocks."""
    if run.config_error is not None:
        run.record("config", False, error_detail(run.config_error))
        return
    config = run.config if run.config is not None else Config(home=run.home_path)
    config_path = run.home_path / "config.toml"
    if not config.has_scopes:
        if config_path.is_file():
            prefix = "config.toml exists but declares no [scope.*] blocks"
        else:
            prefix = "no config.toml (optional)"
        run.record(
            "config",
            True,
            f"{prefix}; 0 account block(s) declared (commands return W_NO_ACCOUNTS)",
        )
        return
    drivers = declared_drivers(config)
    run.record(
        "config",
        True,
        f"{len(config.scopes)} account block(s) declared for driver(s): "
        + ", ".join(drivers),
    )


def _plugin_context(home_path: Path, driver: str, warnings: list[str]) -> PluginContext:
    """Full plugin context of one doctor section with a recording warning sink."""

    def emit_warning(code: str, detail: str = "") -> None:
        _append_warning(warnings, code, detail)

    return PluginContext(
        home=home_path,
        tmp_dir=home_path / "tmp" / f"plugin-{driver}",
        native_ids=PluginNativeIds(home_path, driver),
        driver=driver,
        emit_warning=emit_warning,
        log_event=_plugin_log_event,
    )


def _append_warning(warnings: list[str], code: str, detail: str = "") -> None:
    """Append one sanitized plugin warning to the report warnings."""
    code_text = sanitize_text(str(code)).strip()
    if not is_valid_warning_code(code_text):
        return
    detail_text = " ".join(sanitize_text(str(detail or "")).split())
    warnings.append(f"{code_text}: {detail_text}" if detail_text else code_text)


def _plugin_log_event(event: str, **fields: Any) -> None:
    """Forward a plugin event to the core logger, best effort."""
    try:
        logger = get_logger("mailquery.plugin")
        items = tuple((str(key), value) for key, value in fields.items())
        log_event(logger, logging.INFO, items, text=str(event))
    except Exception:  # noqa: BLE001 - diagnostic logging never breaks doctor
        return


def _close_plugin(instance: Any, context: PluginContext) -> None:
    """Close a plugin instance and its native id access, never failing."""
    if instance is not None:
        with contextlib.suppress(Exception):
            instance.close()
    access = context.native_ids
    if access is not None:
        with contextlib.suppress(Exception):
            access.close()


def _plugin_failure_checks(
    detail: str, config_detail: str = "not evaluated: plugin failed"
) -> list[dict]:
    """Failing ``plugin`` check plus the ``config`` check it leaves unevaluated."""
    return [
        {"name": "plugin", "ok": False, "detail": detail},
        {"name": "config", "ok": False, "detail": config_detail},
    ]


def _collect_plugin_sections(run: _DoctorRun, registry: BackendRegistry) -> list[dict]:
    """One ``{"driver", "checks"}`` section per plugin declared in ``[scope]``."""
    if run.config is None:
        return []
    sections: list[dict] = []
    for driver in declared_drivers(run.config):
        if run.driver_ok.get(driver, True):
            checks = _plugin_checks(run, driver, registry)
        else:
            failure = run.driver_errors.get(driver)
            checks = _plugin_failure_checks(
                _plugin_failure_detail(driver, failure), "not evaluated: driver failed"
            )
            _append_unavailable(run, driver, failure)
        sections.append({"driver": driver, "checks": checks})
    return sections


def _plugin_checks(
    run: _DoctorRun, driver: str, registry: BackendRegistry
) -> list[dict]:
    """Checks of one declared plugin: its ``doctor_checks()``, then ``config``."""
    checks: list[dict] = []
    context = _plugin_context(run.home_path, driver, run.warnings)
    try:
        instance = registry.open(driver, context=context)
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        checks.extend(_plugin_failure_checks(_plugin_failure_detail(driver, exc)))
        _append_unavailable(run, driver, exc)
        _close_plugin(None, context)
        return checks
    try:
        _bind_plugin_timeout(instance, run, driver, checks)
        bind = getattr(instance, "bind_command", None)
        if callable(bind):
            bind("doctor")
        try:
            returned = call_driver(
                "doctor_checks", lambda: instance.doctor_checks(), driver=driver
            )
        except Exception as exc:  # noqa: BLE001 - diagnostics only
            detail = _plugin_failure_detail(driver, exc)
            checks.append({"name": "plugin", "ok": False, "detail": detail})
            _append_unavailable(run, driver, exc)
        else:
            if _valid_doctor_checks(returned):
                checks.extend(
                    {"name": item["name"], "ok": item["ok"], "detail": item["detail"]}
                    for item in returned
                )
            else:
                message = f"driver '{driver}' returned an invalid result for doctor_checks"
                checks.append(
                    {"name": "plugin", "ok": False, "detail": f"E_PLUGIN_FAILED: {message}"}
                )
                run.warnings.append(
                    plugin_unavailable_warning(driver, "E_PLUGIN_FAILED", message)
                )
        checks.append(_plugin_config_check(run.config, driver, instance))
    finally:
        _close_plugin(instance, context)
    return checks


def _bind_plugin_timeout(
    instance: Any, run: _DoctorRun, driver: str, base_checks: list[dict]
) -> None:
    """Complete the report and exit 0 when a plugin doctor check times out."""
    bind = getattr(instance, "bind_doctor_timeout", None)
    if not callable(bind):
        return

    def finish(plugin_checks: Sequence[Mapping[str, Any]] | None = None, detail: str = "") -> None:
        final = [dict(check) for check in base_checks]
        if plugin_checks is None:
            final.extend(_plugin_failure_checks(detail or "timeout"))
        else:
            final.extend(dict(check) for check in plugin_checks)
            final.append({"name": "config", "ok": False, "detail": "not evaluated: plugin failed"})
        run.plugins.append({"driver": driver, "checks": final})
        run.warnings.append(
            plugin_unavailable_warning(driver, "E_CLIENT_TIMEOUT", "plugin did not respond")
        )
        try:
            if run.emit is not None:
                run.emit()
        finally:
            _flush_and_exit()

    bind(finish)


def _flush_and_exit() -> None:
    """Flush the streams and log handlers, then end the process with code 0."""
    for stream in (sys.stdout, sys.stderr, *logging.getLogger("mailquery").handlers):
        with contextlib.suppress(Exception):
            stream.flush()
    os._exit(0)


def _valid_doctor_checks(value: Any) -> bool:
    """Whether ``doctor_checks()`` returned a list of valid plugin checks."""
    if not isinstance(value, (list, tuple)):
        return False
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, Mapping) or set(item) != {"name", "ok", "detail"}:
            return False
        name, ok, detail = item["name"], item["ok"], item["detail"]
        if not isinstance(name, str) or name in _DOCTOR_PLUGIN_RESERVED_CHECKS:
            return False
        if name in seen or not isinstance(ok, bool):
            return False
        seen.add(name)
        if not isinstance(detail, str) or "\n" in detail or "\r" in detail:
            return False
    return True


def _plugin_failure_detail(driver: str, exc: Exception | None) -> str:
    """One-line detail of a failing plugin check, with its code and hint."""
    if exc is None:
        return "E_PLUGIN_FAILED: plugin failed"
    if isinstance(exc, MailqueryError):
        if exc.code == "E_CLIENT_TIMEOUT":
            return f"timeout after 30 s: plugin '{driver}' did not respond"
        hint = f" (hint: {exc.hint})" if exc.hint else ""
        return f"{exc.code}: {exc.message}{hint}"
    return f"E_PLUGIN_FAILED: {error_detail(exc)}"


def _append_unavailable(run: _DoctorRun, driver: str, exc: Exception | None) -> None:
    """Add the ``W_PLUGIN_UNAVAILABLE`` warning of a failed or incompatible plugin."""
    if isinstance(exc, MailqueryError):
        warning = plugin_unavailable_warning(
            driver, exc.code, exc.message, getattr(exc, "plugin_code", None)
        )
    else:
        message = error_detail(exc) if exc is not None else "plugin failed"
        warning = plugin_unavailable_warning(driver, "E_PLUGIN_FAILED", message)
    run.warnings.append(warning)


def _plugin_config_check(config: Config, driver: str, instance: Any) -> dict:
    """``config`` of one plugin: resolve its ``[scope]`` blocks with its own API."""
    try:
        wrapped = wrap_driver(instance, driver=driver)
        filtered = config_for_drivers(config, (driver,))
        problems: list[str] = []
        lines: list[str] = []
        for entry in filtered.scopes:
            try:
                resolved = resolve_scope(
                    replace(filtered, scopes=(entry,)),
                    None,
                    drivers={driver: wrapped},
                )
            except MailqueryError as exc:
                hint = f" (hint: {exc.hint})" if exc.hint else ""
                problems.append(f"{entry.key}: {exc.code}: {exc.message}{hint}")
                continue
            except Exception as exc:  # noqa: BLE001 - diagnostics only
                problems.append(f"{entry.key}: {error_detail(exc)}")
                continue
            for scope in resolved:
                folders = [m["path"] for m in scope.mailboxes if not m["is_inbox"]]
                lines.append(
                    f"{entry.key} → {scope.account_label} ({scope.account_uuid}): "
                    + ", ".join(["INBOX"] + folders)
                )
        if problems:
            return {"name": "config", "ok": False, "detail": "; ".join(problems)}
        detail = "; ".join(lines) or f"0 account block(s) declared for driver {driver}"
        return {"name": "config", "ok": True, "detail": detail}
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        return {"name": "config", "ok": False, "detail": error_detail(exc)}
