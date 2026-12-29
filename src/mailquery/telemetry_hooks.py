"""Lazy hooks that record local query telemetry for CLI commands and doctor.

Every helper returns early while telemetry is disabled. Only an enabled command
imports the telemetry module, measures the serialized output and writes a
record, so disabled runs pay no cost and never create telemetry files.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


class _Command:
    """State of one command collected until its telemetry record is written."""

    def __init__(
        self,
        config: Any,
        home: Path,
        command: str,
        argv: Sequence[str],
        args: Any,
    ) -> None:
        self.config = config
        self.home = home
        self.command = command
        self.argv = argv
        self.args = args
        self.started = time.perf_counter()
        self.warnings: Sequence[Any] = ()


def start(
    config: Any,
    home: Path,
    command: str,
    argv: Sequence[str] = (),
    args: Any = None,
) -> _Command | None:
    """Track one CLI command when its telemetry is enabled, else ``None``."""
    if not config.telemetry.enabled:
        return None
    return _Command(config, home, command, argv, args)


def doctor_start(config: Any, home: Path, argv: Sequence[str] = ()) -> _Command | None:
    """Track one doctor run when its loaded config enables telemetry."""
    if config is None or not config.telemetry.enabled:
        return None
    return _Command(config, home, "doctor", argv, None)


def watch(context: _Command | None, session: Any) -> Any:
    """Link the session's live warnings list to the track and return the session."""
    if context is not None:
        context.warnings = session.warnings
    return session


def success(
    context: _Command | None,
    payload: Mapping[str, Any],
    stdout_text: str,
    warnings: Sequence[Any],
    duration_ms: int,
) -> int:
    """Record a successful command and return exit code 0."""
    if context is None:
        return 0
    _write(
        context,
        payload=payload,
        stdout_text=stdout_text,
        exit_code=0,
        code="OK",
        errors=(),
        warnings=warnings or (),
        duration_ms=duration_ms,
    )
    return 0


def failure(
    context: _Command | None,
    payload: Mapping[str, Any],
    stdout_text: str,
    error: Any,
) -> int:
    """Record a failed command and return the exit code of its error payload."""
    from mailquery.errors import exit_code_for

    code = str(payload.get("code", "E_INTERNAL"))
    exit_code = exit_code_for(code)
    if context is None:
        return exit_code
    warnings = list(context.warnings)
    for item in getattr(error, "failures", None) or ():
        warning = getattr(item, "warning", "")
        if warning:
            warnings.append(str(warning))
    _write(
        context,
        payload=payload,
        stdout_text=stdout_text,
        exit_code=exit_code,
        code=code,
        errors=payload.get("errors") or (),
        warnings=warnings,
        duration_ms=_elapsed(context),
    )
    return exit_code


def doctor_finish(context: _Command | None, run: Any, stdout_text: str) -> None:
    """Record a finished doctor run when its config loaded and telemetry is enabled."""
    config = getattr(run, "config", None)
    if context is None or config is None or not config.telemetry.enabled:
        return
    _write(
        context,
        payload={
            "checks": list(run.checks.values()),
            "plugins": list(run.plugins),
        },
        stdout_text=stdout_text,
        exit_code=0,
        code="OK",
        errors=(),
        warnings=list(run.warnings),
        duration_ms=_elapsed(context),
        home=run.home_path,
        config=config,
    )


def _elapsed(context: _Command) -> int:
    return int((time.perf_counter() - context.started) * 1000)


def _command_drivers(context: _Command) -> Sequence[str]:
    if context.command == "show":
        entries = getattr(context.args, "show_uids", ()) or ()
        return [str(entry["driver"]) for entry in entries if entry.get("driver")]
    if context.command == "attachment":
        driver = str(getattr(context.args, "uid_driver", "") or "")
        return (driver,) if driver else ()
    from mailquery.config import declared_drivers

    return declared_drivers(context.config)


def _write(
    context: _Command,
    *,
    payload: Mapping[str, Any],
    stdout_text: str,
    exit_code: int,
    code: str,
    errors: Sequence[Any],
    warnings: Sequence[Any],
    duration_ms: int,
    home: Path | None = None,
    config: Any = None,
) -> None:
    from mailquery.telemetry import record_query

    active = context.config if config is None else config
    record_query(
        home=context.home if home is None else home,
        command=context.command,
        args=context.argv,
        drivers=_command_drivers(context),
        duration_ms=duration_ms,
        stdout_text=stdout_text,
        exit_code=exit_code,
        code=code,
        errors=errors,
        warnings=warnings,
        payload=payload,
        telemetry=active.telemetry,
    )
