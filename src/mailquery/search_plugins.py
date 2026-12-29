"""Multi-plugin command opening, partial degradation and body normalization.

The query engine opens only the plugins a ``config.toml`` declares, all through
the backend registry, and gives every plugin a :class:`PluginContext` with a
warning sink and an event logger. In the data commands (``search``, ``new`` and
``mailboxes``) a declared plugin that fails to import, check compatibility or
start is logged, reported as ``W_PLUGIN_UNAVAILABLE`` and left out when at least
one healthy plugin remains; when every declared plugin fails the command fails
with every failure line in deterministic order. The directed commands (``show``
and ``attachment``) fail as soon as any driver of a requested uid fails.

The module also normalizes the body rows every driver returns: raw HTML bodies
are converted to visible text with the hidden-character count and
``W_HTML_NO_TEXT``, quote segments are derived from HTML or carved from plain
text, and ``reply_evidence`` is honored for any plugin. Quote cutting and match
windows use the same rules as the normalized native bodies.
"""

from __future__ import annotations

import contextlib
import dataclasses
import logging
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NoReturn

from mailquery import config as config_module
from mailquery import logging_setup, output
from mailquery.backends.registry import BackendRegistry
from mailquery.errors import MailqueryError, build_error_payload, format_error_line
from mailquery.matches import build_matches
from mailquery.native_ids import PluginNativeIds
from mailquery.plugins import (
    DETAIL_MAX_BYTES,
    PluginContext,
    sanitize_error_field,
    wrap_driver,
)
from mailquery.state import Cursor
from mailquery.uid import driver_unknown
from mailquery.warnings import is_valid_warning_code, plugin_unavailable_warning

#: Warning of an HTML body that yields no visible text.
HTML_NO_TEXT_WARNING = "W_HTML_NO_TEXT: HTML body produced no plain text"

#: Warning template of a first run naming the drivers without a saved cursor.
FIRST_RUN_WARNING_TEMPLATE = (
    "W_FIRST_RUN: first run for {drivers}: emitted the messages received in the last "
    "{lookback} before the newest message"
)

#: Command words that end the global options in a raw argument list.
_COMMAND_WORDS = frozenset({
    "attachment", "config", "doctor", "init", "mailboxes", "mcp", "new", "search",
    "show", "skill",
})


@dataclass(frozen=True)
class DriverFailure:
    """One declared plugin that could not be used, with its error and rendered lines."""

    driver: str
    error: MailqueryError
    code: str
    plugin_code: str | None
    message: str
    line: str
    warning: str


class PluginUnavailableError(MailqueryError):
    """Aggregated failure of one or more plugins that could not be opened.

    ``code``, ``message`` and ``hint`` come from the first failure in
    deterministic order; ``errors`` carries one formatted line per failed driver
    and :meth:`to_payload` renders the flat error envelope with all of them.
    """

    def __init__(self, command: str, failures: Sequence[DriverFailure]) -> None:
        first = failures[0]
        super().__init__(
            first.error.code, first.error.message, first.error.hint, first.error.log_message
        )
        self.command = command
        self.failures = tuple(failures)
        self.errors = [failure.line for failure in failures]
        self.plugin_code = first.plugin_code

    def to_payload(self, command: str) -> dict:
        """Flat error envelope with one line per failed driver."""
        return build_error_payload(command, self.code, self.errors, self.hint)


@dataclass
class DriverSession:
    """Opened healthy drivers of one command and the warnings of the operation.

    ``backends`` maps each healthy driver to its wrapped backend and ``contexts``
    keeps the :class:`PluginContext` of each one. ``warnings`` is the live list
    the session is built with: it starts with the ``W_PLUGIN_UNAVAILABLE``
    warnings of degraded plugins and receives in order every warning a plugin
    emits through ``PluginContext.emit_warning`` while the command runs.
    """

    command: str
    declared: tuple[str, ...]
    backends: dict[str, Any] = field(default_factory=dict)
    contexts: dict[str, PluginContext] = field(default_factory=dict)
    failures: list[DriverFailure] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def close(self) -> None:
        """Close every opened driver and its native id access, never failing."""
        for backend in self.backends.values():
            try:
                backend.close()
            except Exception:  # noqa: BLE001 - closing must never mask a result
                pass
        for context in self.contexts.values():
            _close_context(context)


def _failure(driver: str, error: MailqueryError) -> DriverFailure:
    """Structured failure of one plugin with its error line and warning line."""
    plugin_code = getattr(error, "plugin_code", None)
    return DriverFailure(
        driver=driver,
        error=error,
        code=error.code,
        plugin_code=plugin_code,
        message=error.message,
        line=format_error_line(driver, error.code, error.message, plugin_code),
        warning=plugin_unavailable_warning(driver, error.code, error.message, plugin_code),
    )


def _log_unavailable(command: str, failure: DriverFailure) -> None:
    """Record one degraded plugin in the log without message content or paths."""
    try:
        logger = logging_setup.get_logger("mailquery.search_plugins")
        logging_setup.log_event(
            logger,
            logging.ERROR,
            (
                ("command", command),
                ("driver", failure.driver),
                ("code", failure.code),
                ("message", failure.error.log_message or failure.code),
            ),
            text="event=plugin_unavailable",
        )
    except Exception:  # noqa: BLE001 - logging a failure never breaks a command
        return


def _append_warning(session: DriverSession, code: str, detail: str = "") -> None:
    """Append one warning emitted through a plugin context, sanitized."""
    code_text = output.sanitize_text(str(code)).strip()
    if not is_valid_warning_code(code_text):
        return
    detail_text = " ".join(output.sanitize_text(str(detail or "")).split())
    session.warnings.append(f"{code_text}: {detail_text}" if detail_text else code_text)


def _plugin_log_event(event: str, **fields: Any) -> None:
    """Forward a plugin's structured event to the core logger, best effort."""
    try:
        logger = logging_setup.get_logger("mailquery.plugin")
        items = tuple((str(key), value) for key, value in fields.items())
        logging_setup.log_event(logger, logging.INFO, items, text=str(event))
    except Exception:  # noqa: BLE001 - diagnostic logging never breaks a command
        return


def _compact_requested() -> bool:
    """Whether the process arguments request the single-line JSON output."""
    argv = list(sys.argv[1:])
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    for token in argv:
        if token == "--compact":
            return True
        if token in _COMMAND_WORDS:
            return False
    return False


def _log_timeout(command: str, error: MailqueryError) -> None:
    """Record a timeout error with its sanitized log text."""
    try:
        logger = logging_setup.get_logger("mailquery.cli")
        logging_setup.log_event(
            logger,
            logging.ERROR,
            (
                ("command", command),
                ("code", error.code),
                ("message", error.log_message or error.code),
            ),
            text="event=error",
        )
    except Exception:  # noqa: BLE001 - logging never blocks the abort
        return


def _abort_on_timeout(command: str, seconds: float, detail: str = "") -> NoReturn:
    """Report ``E_CLIENT_TIMEOUT``, flush every output and end the process with exit 3."""
    text = sanitize_error_field(detail, DETAIL_MAX_BYTES)
    message = "did not respond within the timeout"
    if text:
        message = f"{message}: {text}"
    error = MailqueryError(
        "E_CLIENT_TIMEOUT",
        message,
        'run "mailquery doctor" and check the driver; do not retry in a loop',
        f"driver call did not respond within {float(seconds):g} s",
    )
    payload = error.to_payload(command)
    output.write_json(payload, _compact_requested())
    for line in payload["errors"]:
        sys.stderr.write(f"mailquery: {line}\n")
    if payload.get("hint"):
        sys.stderr.write(f"mailquery: hint: {payload['hint']}\n")
    sys.stderr.flush()
    _log_timeout(command, error)
    for stream in (sys.stdout, sys.stderr, *logging.getLogger("mailquery").handlers):
        with contextlib.suppress(Exception):
            stream.flush()
    os._exit(error.exit_code)


def _context(home: Path, driver: str, session: DriverSession) -> PluginContext:
    """Build the plugin context of one driver with its warning sink and logger."""
    command = session.command
    return PluginContext(
        home=home,
        tmp_dir=home / "tmp" / f"plugin-{driver}",
        native_ids=PluginNativeIds(home, driver),
        driver=driver,
        emit_warning=lambda code, detail="": _append_warning(session, code, detail),
        log_event=_plugin_log_event,
        abort_on_timeout=lambda seconds, detail="": _abort_on_timeout(
            command, seconds, detail
        ),
    )


def _close_context(context: PluginContext) -> None:
    """Close the native id access of one context, never failing."""
    access = context.native_ids
    if access is None:
        return
    try:
        access.close()
    except Exception:  # noqa: BLE001 - closing must never mask a result
        pass


def _bind_command(backend: Any, command: str) -> None:
    """Tell a driver which command runs when it exposes a ``bind_command`` hook."""
    bind = getattr(backend, "bind_command", None)
    if not callable(bind):
        return
    try:
        bind(command)
    except Exception:  # noqa: BLE001 - binding the command is best effort
        return


def _open(
    config: Any,
    registry: BackendRegistry | None,
    command: str,
    *,
    only: Sequence[str] | None,
    degrade: bool,
    home: Path | None,
) -> DriverSession:
    """Open the requested declared drivers and apply the failure policy."""
    registry = registry if registry is not None else BackendRegistry()
    base_home = Path(home) if home is not None else Path(config.home)
    session = DriverSession(
        command=command, declared=config_module.declared_drivers(config)
    )
    if only is None:
        names = session.declared
        if not names:
            return session
    else:
        names = tuple(dict.fromkeys(str(name) for name in only))
    for name in names:
        if only is not None:
            if not registry.is_installed(name):
                session.close()
                raise driver_unknown(name)
            if not config_module.driver_in_scope(config, name):
                session.close()
                config_module.require_driver_in_scope(config, name)
        context = _context(base_home, name, session)
        try:
            backend = registry.open(name, context=context)
        except MailqueryError as exc:
            _close_context(context)
            if exc.code == "E_DRIVER_UNKNOWN":
                session.close()
                raise
            failure = _failure(name, exc)
            _log_unavailable(command, failure)
            session.failures.append(failure)
            continue
        wrapped = wrap_driver(backend, driver=name)
        _bind_command(wrapped, command)
        session.backends[name] = wrapped
        session.contexts[name] = context
    if session.failures:
        if not degrade or not session.backends:
            failures = list(session.failures)
            session.close()
            raise PluginUnavailableError(command, failures)
        session.warnings[0:0] = [failure.warning for failure in session.failures]
    return session


def open_for_command(
    config: Any,
    registry: BackendRegistry | None,
    command: str,
    *,
    home: Path | None = None,
) -> DriverSession:
    """Open the declared plugins of a data command with partial degradation.

    ``search``, ``new`` and ``mailboxes`` continue with the healthy plugins when
    at least one remains, emitting their ``W_PLUGIN_UNAVAILABLE`` warnings; all
    failed raises :class:`PluginUnavailableError`. A configuration without
    ``[scope]`` blocks opens no plugin. An uninstalled driver is always
    ``E_DRIVER_UNKNOWN``.
    """
    return _open(config, registry, command, only=None, degrade=True, home=home)


def open_for_uids(
    config: Any,
    registry: BackendRegistry | None,
    drivers: Sequence[str],
    *,
    command: str = "show",
    home: Path | None = None,
) -> DriverSession:
    """Open the drivers of the requested uids for a directed command.

    Drivers are opened in the requested order after checking they are installed
    and declared; any failure raises :class:`PluginUnavailableError` listing every
    failed driver, and an undeclared driver raises ``E_ACCOUNT_NOT_IN_SCOPE``
    without loading it.
    """
    return _open(config, registry, command, only=drivers, degrade=False, home=home)


def config_for_drivers(config: Any, drivers: Any) -> Any:
    """Copy of ``config`` keeping only the ``[scope]`` blocks of ``drivers``."""
    names = set(drivers)
    scopes = tuple(entry for entry in config.scopes if entry.driver in names)
    if len(scopes) == len(config.scopes):
        return config
    return dataclasses.replace(config, scopes=scopes)


@dataclass(frozen=True)
class LoadedBody:
    """Body of one message after core normalization.

    ``headers`` and ``attachments`` are filled by the full ``load_body``;
    the body-only loader leaves them empty. ``hidden_chars`` counts the text
    omitted from an HTML body, ``quote_segments`` splits the visible text by its
    quote marks and ``reply_evidence`` records whether the driver found reply
    evidence. ``warnings`` belongs to this message.
    """

    text: str
    available: bool
    readable: bool
    partial: bool
    headers: dict
    attachments: tuple
    source: dict
    warnings: tuple[str, ...]
    hidden_chars: int = 0
    authentication_results: str | None = None
    reply_to: str | None = None
    quote_segments: tuple = ()
    reply_evidence: bool = False


#: Body of a message whose body was not read: no text, no headers, no warnings.
EMPTY_BODY = LoadedBody(
    text="",
    available=False,
    readable=False,
    partial=False,
    headers={},
    attachments=(),
    source={},
    warnings=(),
)


def body_from_row(loaded: Mapping[str, Any]) -> LoadedBody:
    """Normalize one body row returned by any driver.

    A readable ``body_html`` is converted to visible text with the common HTML
    rules; an HTML body without visible text adds ``W_HTML_NO_TEXT``. Without
    HTML the plain text, hidden count, quote segments and reply evidence of the
    row are kept.
    """
    warnings = [str(warning) for warning in (loaded.get("warnings") or ())]
    text = str(loaded.get("body_text") or "")
    hidden = int(loaded.get("hidden_chars") or 0)
    segments = tuple(loaded.get("quote_segments") or ())
    html = loaded.get("body_html")
    if loaded.get("readable") and isinstance(html, str) and html:
        converted = output.html_body_to_text(html)
        text = converted.text
        hidden = converted.hidden_chars
        segments = converted.segments
        if not text.strip():
            warnings.append(HTML_NO_TEXT_WARNING)
    return LoadedBody(
        text=text,
        available=bool(loaded.get("available")),
        readable=bool(loaded.get("readable")),
        partial=bool(loaded.get("partial")),
        headers=dict(loaded.get("headers") or {}),
        attachments=tuple(loaded.get("attachments") or ()),
        source=dict(loaded.get("source") or {}),
        warnings=tuple(warnings),
        hidden_chars=hidden,
        authentication_results=loaded.get("authentication_results"),
        reply_to=loaded.get("reply_to"),
        quote_segments=segments,
        reply_evidence=bool(loaded.get("reply_evidence")),
    )


def body_loader(backend: Any) -> Callable[[dict], Mapping[str, Any]]:
    """``load_body``, or the backend's body-only ``load_snippet`` when it has one."""
    loader = getattr(backend, "load_snippet", None)
    return loader if callable(loader) else backend.load_body


def load_body(backend: Any, row: dict, *, with_details: bool = False) -> LoadedBody:
    """Read and normalize the body of one message."""
    loader = backend.load_body if with_details else body_loader(backend)
    return body_from_row(loader(row))


def cached_body(row: dict) -> LoadedBody:
    """Body of a row already read by the ``--text`` scan, without new warnings."""
    partial = bool(row.get("_body_partial", False))
    return LoadedBody(
        text=str(row.get("_body_text") or ""),
        available=True,
        readable=True,
        partial=partial,
        headers={},
        attachments=(),
        source={"location": None, "partial": partial},
        warnings=(),
        hidden_chars=int(row.get("_body_hidden_chars") or 0),
        authentication_results=row.get("_body_authentication_results"),
        reply_to=row.get("_body_reply_to"),
        quote_segments=tuple(row.get("_body_quote_segments") or ()),
        reply_evidence=bool(row.get("_body_reply_evidence")),
    )


def was_read(body: LoadedBody) -> bool:
    """Whether loading the body touched a message (a located source or a read item)."""
    return body.source.get("location") is not None or bool(body.available)


def headers_body(backend: Any, row: dict) -> tuple[LoadedBody, bool]:
    """Sender headers of one message read without its body.

    Uses the optional ``load_headers`` hook of any driver. A driver without the
    hook or whose hook returns no row yields no sender headers. The flag tells
    whether the header block was read.
    """
    hook = getattr(backend, "load_headers", None)
    if not callable(hook):
        return EMPTY_BODY, False
    loaded = hook(row)
    if not isinstance(loaded, Mapping):
        return EMPTY_BODY, False
    body = LoadedBody(
        text="",
        available=False,
        readable=False,
        partial=False,
        headers=dict(loaded.get("headers") or {}),
        attachments=(),
        source={},
        warnings=(),
        authentication_results=loaded.get("authentication_results"),
        reply_to=loaded.get("reply_to"),
    )
    return body, bool(loaded.get("read"))


def strip_body_quotes(
    subject: str, body: LoadedBody, *, keep_quoted: bool = False
) -> tuple[str, int]:
    """Body text without its quoted text and the characters removed.

    Quote segments supplied by the driver (or derived from its HTML) are used
    as they are; without them the quote marks are read from the plain text.
    ``reply_evidence`` proves a reply for any driver.
    """
    if not body.readable:
        return "", 0
    segments = body.quote_segments or output.plain_text_quotes(body.text)
    stripped = output.strip_quoted_text(
        segments,
        reply_evidence=body.reply_evidence,
        subject=subject,
        keep_quoted=keep_quoted,
    )
    return stripped.text, stripped.quoted_chars


def build_body_matches(
    patterns: Sequence[str],
    body: LoadedBody,
    *,
    subject: str,
    url_mode: str = "neutralize",
) -> tuple[list[dict], list[str]]:
    """Match objects of one delivered row and their raw windows.

    The match windows and the quoted/body classification follow the same quote
    segments and reply evidence as :func:`strip_body_quotes`.
    """
    segments = body.quote_segments or output.plain_text_quotes(
        output.sanitize_text(body.text)
    )
    return build_matches(
        patterns,
        body.text,
        segments,
        reply_evidence=body.reply_evidence,
        subject=subject,
        url_mode=url_mode,
        internal=True,
    )


def cursor_entries(
    previous: Mapping[str, Cursor],
    current: Mapping[str, Cursor],
    drivers: Sequence[str],
) -> dict[str, dict[str, str | None]]:
    """Per-driver ``previous``/``current`` cursor timestamps of a ``new`` run."""
    entries: dict[str, dict[str, str | None]] = {}
    for driver in drivers:
        before = previous.get(driver)
        after = current.get(driver)
        entries[driver] = {
            "previous": None
            if before is None
            else output.iso_timestamp(before.last_date_received),
            "current": None
            if after is None
            else output.iso_timestamp(after.last_date_received),
        }
    return entries


def first_run_warning(drivers: Sequence[str], lookback: str) -> str | None:
    """``W_FIRST_RUN`` naming the drivers that have no saved cursor, or ``None``."""
    names = list(dict.fromkeys(str(driver) for driver in drivers))
    if not names:
        return None
    return FIRST_RUN_WARNING_TEMPLATE.format(drivers=", ".join(names), lookback=lookback)


__all__ = [
    "DriverFailure",
    "DriverSession",
    "EMPTY_BODY",
    "FIRST_RUN_WARNING_TEMPLATE",
    "HTML_NO_TEXT_WARNING",
    "LoadedBody",
    "PluginUnavailableError",
    "body_from_row",
    "body_loader",
    "build_body_matches",
    "cached_body",
    "config_for_drivers",
    "cursor_entries",
    "first_run_warning",
    "headers_body",
    "load_body",
    "open_for_command",
    "open_for_uids",
    "strip_body_quotes",
    "was_read",
]
