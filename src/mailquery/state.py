"""Persistent per-driver cursor state and run lock.

State lives in ``~/.mailquery/state.json`` only, schema 3: a ``cursors`` object
keyed by driver name, each entry holding the ``new`` watermark
``(last_date_received, last_uid)``, the ring of the last 1.000 emitted uids of
that driver, the lookback and the last update time. Uids are opaque prefixed
strings ``"<driver>:<native_id>"``. Entries of drivers that are not declared or
not installed are kept intact. Any other schema is rejected with
``E_STATE_CORRUPT``. Writes are atomic (temporary + fsync + ``os.replace``) with
mode 0600, and the file never contains subjects, bodies or addresses.
"""

from __future__ import annotations

import errno
import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Sequence

from mailquery import _platform, uid as uid_module
from mailquery.errors import MailqueryError
from mailquery.output import now_iso

if TYPE_CHECKING:
    from mailquery.config import LockConfig

MAX_EMITTED_UIDS = 1000
STATE_SCHEMA = 3
"""Current ``state.json`` schema."""

STATE_FILENAME = "state.json"
LOCK_DIRNAME = "locks"
LOCK_FILENAME = "mailquery.lock"
LOCK_PAUSE_CAP_MS = 5000
"""Longest pause between two attempts to take the run lock, in milliseconds."""
DEFAULT_LOOKBACK_SECONDS = 600

_RENAME_HINT = (
    "rename or delete ~/.mailquery/state.json (for example rename it to "
    "state.json.bak): the next 'mailquery new' is a first run that emits the "
    "messages of the lookback window"
)


@dataclass(frozen=True)
class Cursor:
    """Independent ``new`` cursor of one driver.

    ``last_date_received`` and ``last_uid`` are the watermark, ``emitted_uids``
    is the ring of the last 1.000 uids the driver emitted and ``updated_at`` is
    the time of the last advance.
    """

    last_date_received: int
    last_uid: str
    lookback_seconds: int = DEFAULT_LOOKBACK_SECONDS
    emitted_uids: tuple[str, ...] = ()
    updated_at: str = ""


@dataclass(frozen=True)
class LastRun:
    command: str
    at: str


@dataclass(frozen=True)
class AppState:
    """In-memory view of ``state.json`` (always schema 3 after :meth:`StateStore.load`)."""

    schema: int = STATE_SCHEMA
    updated_at: str = ""
    last_run: LastRun | None = None
    cursors: dict[str, Cursor] = field(default_factory=dict)


@dataclass(frozen=True)
class EmittedUid:
    """One uid a ``new`` run emits, with the keys of the total order.

    ``native_order_key`` is the backend row's key already typed by the core: an
    ``int`` for a ``numeric`` driver and a ``str`` for a ``text`` driver.
    ``driver`` is part of the sort key so a driver cursor advances with
    ``(date_received, driver, native_order_key)`` and never compares the uid as
    text.
    """

    date_received: int
    driver: str
    native_order_key: int | str
    uid: str


@dataclass(frozen=True)
class StateLoadInfo:
    """What :meth:`StateStore.load` found on disk (for the ``state`` check of ``doctor``)."""

    exists: bool = False
    persisted_schema: int | None = None


class StateStore:
    """Load/save ``state.json`` atomically.

    ``load`` is tolerant with missing keys (they take defaults) and
    with unknown keys (they are ignored), but it is strict about the file being
    a JSON object with ``schema: 3``, about the shape of ``cursors`` and about
    the types of the known fields: a damaged state must fail loudly with
    ``E_STATE_CORRUPT`` instead of silently re-baselining and re-emitting a
    window of mail.

    Every driver entry is validated on its own: its ``last_uid`` and its ring
    entries must be prefixed uids of that driver. Entries of drivers that are
    not declared or not installed are kept intact.
    """

    def __init__(self, home: Path) -> None:
        self._home = Path(home)
        self._load_info = StateLoadInfo()

    @property
    def home(self) -> Path:
        return self._home

    @property
    def path(self) -> Path:
        return self._home / STATE_FILENAME

    @property
    def load_info(self) -> StateLoadInfo:
        """Result metadata of the last :meth:`load` (``exists``/schema)."""
        return self._load_info

    def load(self) -> AppState:
        """Load state; raises E_STATE_CORRUPT when the file is unreadable."""
        path = self.path
        try:
            raw = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            self._load_info = StateLoadInfo()
            return AppState()
        except (UnicodeDecodeError, UnicodeError) as exc:
            raise _corrupt(f"the file is not valid UTF-8 ({exc})") from exc
        except PermissionError as exc:
            raise MailqueryError(
                "E_PERMISSION",
                f"cannot read state file: {path}",
                "check that ~/.mailquery is readable by the current user "
                "(it must be mode 0700 and owned by the invoking account)",
                "cannot read the state file",
            ) from exc
        except OSError as exc:
            raise _corrupt(f"cannot read {path} ({exc.strerror or exc})") from exc

        try:
            payload = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise _corrupt(f"invalid JSON ({exc})") from exc

        if not isinstance(payload, dict):
            raise _corrupt("the top-level value must be a JSON object")
        state, info = _state_from_payload(payload)
        self._load_info = info
        return state

    def save(self, state: AppState) -> None:
        """Atomically persist ``state`` as schema-3 ``0600`` JSON."""
        path = self.path
        directory = path.parent
        try:
            directory.mkdir(parents=True, exist_ok=True)
            _platform.chmod_private_dir(directory)
        except OSError as exc:
            raise MailqueryError(
                "E_PERMISSION",
                f"cannot create the application home: {directory}",
                "check the permissions of the parent directory",
                "cannot create the application home",
            ) from exc

        data = json.dumps(_state_to_payload(state), ensure_ascii=False, indent=2) + "\n"
        tmp_path = self._write_temp(directory, data)
        try:
            os.replace(tmp_path, path)
        except OSError as exc:
            _unlink_quietly(tmp_path)
            mapped = _write_error(exc, directory)
            if mapped is None:
                raise
            raise mapped from exc
        _fsync_dir(directory)

    @staticmethod
    def _write_temp(directory: Path, data: str) -> Path:
        """Write ``data`` to a 0600 temporary file in ``directory`` and fsync it."""
        try:
            fd, tmp_name = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=directory)
        except OSError as exc:
            if exc.errno == errno.ENOSPC:
                raise _write_error(exc, directory) from exc
            raise MailqueryError(
                "E_PERMISSION",
                f"cannot create a temporary state file in {directory}",
                "check that ~/.mailquery is writable by the current user",
                "cannot create a temporary state file",
            ) from exc
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            _platform.chmod_private_file(tmp_path)
        except OSError as exc:
            _unlink_quietly(tmp_path)
            mapped = _write_error(exc, directory)
            if mapped is None:
                raise
            raise mapped from exc
        except BaseException:
            _unlink_quietly(tmp_path)
            raise
        return tmp_path

    def record_new(
        self,
        state: AppState,
        emitted: Sequence[EmittedUid],
        lookback_seconds: int,
        command: str = "new",
        *,
        drivers: Sequence[str] | None = None,
    ) -> AppState:
        """Advance the cursors of the healthy drivers, returning the new state.

        ``emitted`` holds the uids this run emits, each with its
        ``(date_received, driver, native_order_key)`` total-order key.
        ``drivers`` names the healthy drivers of the run even when they emit
        nothing; it defaults to the drivers present in ``emitted``. Each such
        driver advances its own cursor and appends its emitted uids to its ring
        in total order (newest last), capped at 1.000 entries; cursors of any
        other driver are preserved untouched. A cursor only ever moves forward
        (a rebuild of a mail index may change uids but never the dates);
        ``lookback_seconds`` is the lookback of the current config and is the
        one stored in every touched cursor.

        This method does **not** persist the new state: the caller
        (``search.run_new``) saves it only when the run is not ``--peek``, so a
        peek can never advance the cursor.
        """
        entries = list(emitted)
        healthy = list(
            dict.fromkeys(
                drivers if drivers is not None else (entry.driver for entry in entries)
            )
        )
        by_driver: dict[str, list[EmittedUid]] = {driver: [] for driver in healthy}
        for entry in entries:
            by_driver.setdefault(entry.driver, []).append(entry)
        timestamp = now_iso()
        lookback = int(lookback_seconds)
        cursors = dict(state.cursors)
        for driver in sorted(by_driver):
            cursor = _advance_cursor(
                cursors.get(driver), by_driver[driver], lookback, timestamp
            )
            if cursor is not None:
                cursors[driver] = cursor
        return AppState(
            schema=STATE_SCHEMA,
            updated_at=timestamp,
            last_run=LastRun(command=command, at=timestamp),
            cursors=cursors,
        )


def _write_error(exc: OSError, directory: Path) -> MailqueryError | None:
    """Map a failed state write: ENOSPC is internal, EACCES/EPERM a permission error.

    Returns ``None`` for any other I/O error, which keeps its current handling.
    The previous ``state.json`` is never touched by a failed write.
    """
    if exc.errno == errno.ENOSPC:
        return MailqueryError(
            "E_INTERNAL",
            f"no space left on the device to write the state file in {directory}",
            "free disk space and retry; the previous cursor was not changed",
            "no space left on the device to write the state file",
        )
    if exc.errno in (errno.EACCES, errno.EPERM):
        return MailqueryError(
            "E_PERMISSION",
            f"cannot write the state file in {directory}: {exc.strerror or exc}",
            "check that ~/.mailquery is writable by the current user",
            "cannot write the state file",
        )
    return None


def _lock_fd(fd: int) -> None:
    """Make one non-blocking attempt at the exclusive lock on ``fd``; raise ``OSError`` if held.

    It never waits: ``RunLock.acquire`` repeats it between pauses.
    """
    _platform.lock_fd(fd)


def _unlock_fd(fd: int) -> None:
    """Release the exclusive lock held on ``fd``."""
    _platform.unlock_fd(fd)


class RunLock:
    """Exclusive run lock under ``~/.mailquery/locks``, retried with growing pauses.

    Every invocation takes the lock before touching the store so two harness
    calls cannot overlap. The non-blocking exclusive lock is taken through the
    platform primitives, so a held lock is reported the same way on every
    supported operating system.

    ``retry`` sets how a held lock is retried: ``retries`` attempts after the
    first one, with a pause of ``initial_delay_ms * backoff_factor ** (n - 1)``
    milliseconds before retry ``n``, truncated to an integer and capped at
    ``LOCK_PAUSE_CAP_MS``. Without ``retry`` a single attempt is made. Pauses
    call ``sleep`` with seconds.
    """

    def __init__(
        self,
        home: Path,
        retry: LockConfig | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._home = Path(home)
        self._retry = retry
        self._sleep = sleep
        self._fd: int | None = None

    @property
    def path(self) -> Path:
        return self._home / LOCK_DIRNAME / LOCK_FILENAME

    def acquire(self) -> None:
        """Take the lock, retrying while it is held; no-op when already held by this instance.

        Raises ``E_PERMISSION`` at once when the lock file cannot be created or
        opened, and ``E_LOCKED`` (exit 5) when the last attempt fails, with a
        hint that names the retries and the lock path when there were retries.
        An exception raised by ``sleep`` (``KeyboardInterrupt`` included)
        closes the descriptor and propagates with the lock not taken.
        """
        if self._fd is not None:
            return
        fd = self._open_fd()
        try:
            failure = self._try_lock(fd)
            for pause_ms in self._pauses_ms():
                if failure is None:
                    break
                self._sleep(pause_ms / 1000)
                failure = self._try_lock(fd)
        except BaseException:
            os.close(fd)
            raise
        if failure is not None:
            os.close(fd)
            raise self._locked_error() from failure
        self._fd = fd

    def _pauses_ms(self) -> list[int]:
        """Pause before each retry, in whole milliseconds; empty without ``retry``.

        The growth factor is taken as the exact decimal it was written as, so
        truncation never lowers an exact product to the previous integer.
        """
        if self._retry is None:
            return []
        initial = self._retry.initial_delay_ms
        factor = Fraction(str(self._retry.backoff_factor))
        return [
            min(LOCK_PAUSE_CAP_MS, int(initial * factor**n))
            for n in range(self._retry.retries)
        ]

    def _locked_error(self) -> MailqueryError:
        """``E_LOCKED`` for a lock still held after the last attempt."""
        retries = self._retry.retries if self._retry is not None else 0
        if retries:
            hint = (
                f"still held after {retries} retries: {self.path}; retry later "
                "([runtime.lock] in ~/.mailquery/config.toml sets the retries)"
            )
        else:
            hint = (
                "wait for the running invocation to finish and retry "
                "(the harness should only retry exit code 5)"
            )
        return MailqueryError(
            "E_LOCKED", "another mailquery run is already in progress", hint
        )

    def _open_fd(self) -> int:
        """Create and open the lock file (0600 in a 0700 directory); raise E_PERMISSION."""
        path = self.path
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            _platform.chmod_private_dir(path.parent)
            fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        except OSError as exc:
            raise MailqueryError(
                "E_PERMISSION",
                f"cannot open the run lock: {path}",
                "check that ~/.mailquery is writable by the current user",
                "cannot open the run lock",
            ) from exc
        _platform.chmod_private_file(path)
        return fd

    @staticmethod
    def _try_lock(fd: int) -> OSError | None:
        """Make one non-blocking attempt on ``fd``; return the error when the lock is held."""
        try:
            _lock_fd(fd)
        except OSError as exc:
            return exc
        return None

    def release(self) -> None:
        fd = self._fd
        if fd is None:
            return
        self._fd = None
        try:
            _unlock_fd(fd)
        finally:
            os.close(fd)

    def __enter__(self) -> "RunLock":
        self.acquire()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


# --------------------------------------------------------------------------- #
# Serialization helpers
# --------------------------------------------------------------------------- #


def _state_to_payload(state: AppState) -> dict:
    """Render ``AppState`` as the stable schema-3 ``state.json`` object (no PII)."""
    return {
        "schema": STATE_SCHEMA,
        "updated_at": state.updated_at,
        "last_run": (
            None
            if state.last_run is None
            else {"command": state.last_run.command, "at": state.last_run.at}
        ),
        "cursors": {
            driver: {
                "last_date_received": cursor.last_date_received,
                "last_uid": cursor.last_uid,
                "emitted_uids": list(cursor.emitted_uids),
                "lookback_seconds": cursor.lookback_seconds,
                "updated_at": cursor.updated_at,
            }
            for driver, cursor in sorted(state.cursors.items())
        },
    }


def _state_from_payload(payload: dict) -> tuple[AppState, StateLoadInfo]:
    """Build ``(AppState, StateLoadInfo)`` from raw JSON, raising E_STATE_CORRUPT."""
    schema = _schema_from_payload(payload)

    updated_at = payload.get("updated_at", "")
    if updated_at is None:
        updated_at = ""
    if not isinstance(updated_at, str):
        raise _corrupt("'updated_at' must be a string")

    last_run = _last_run_from_payload(payload.get("last_run"))
    cursors = _cursors_from_payload(payload.get("cursors", {}))

    state = AppState(
        schema=STATE_SCHEMA,
        updated_at=updated_at,
        last_run=last_run,
        cursors=cursors,
    )
    info = StateLoadInfo(exists=True, persisted_schema=schema)
    return state, info


def _schema_from_payload(payload: dict) -> int:
    """Required ``schema`` key: only 3 is accepted; anything else is corrupt."""
    if "schema" not in payload:
        raise _corrupt("'schema' is required (expected 3)")
    schema = payload["schema"]
    if isinstance(schema, bool) or not isinstance(schema, int) or schema != STATE_SCHEMA:
        raise _corrupt(f"unsupported schema {schema!r} (expected {STATE_SCHEMA})")
    return schema


def _last_run_from_payload(value: object) -> LastRun | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise _corrupt("'last_run' must be an object")
    command = value.get("command")
    at = value.get("at")
    if not isinstance(command, str) or not isinstance(at, str):
        raise _corrupt("'last_run' must contain string 'command' and 'at'")
    return LastRun(command=command, at=at)


def _cursors_from_payload(value: object) -> dict[str, Cursor]:
    """Validate the per-driver ``cursors`` object, keyed by driver name."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise _corrupt("'cursors' must be an object keyed by driver name")
    cursors: dict[str, Cursor] = {}
    for driver, raw in value.items():
        if not isinstance(driver, str) or not uid_module.is_valid_driver(driver):
            raise _corrupt(f"'cursors' key {driver!r} is not a valid driver name")
        cursors[driver] = _cursor_from_payload(raw, driver)
    return cursors


def _cursor_from_payload(value: object, driver: str) -> Cursor:
    """Validate one per-driver cursor entry."""
    field_prefix = f"'cursors.{driver}'"
    if not isinstance(value, dict):
        raise _corrupt(f"{field_prefix} must be an object")
    date = value.get("last_date_received")
    lookback = value.get("lookback_seconds", DEFAULT_LOOKBACK_SECONDS)
    if not _is_int(date) or not _is_int(lookback):
        raise _corrupt(
            f"{field_prefix} must hold integer 'last_date_received' and 'lookback_seconds'"
        )
    if date < 0:
        raise _corrupt(f"{field_prefix}.last_date_received must not be negative")
    if lookback < 1:
        raise _corrupt(f"{field_prefix}.lookback_seconds must be positive")
    last_uid = _state_uid(
        value.get("last_uid"), f"{field_prefix}.last_uid", driver=driver
    )
    updated_at = value.get("updated_at", "")
    if updated_at is None:
        updated_at = ""
    if not isinstance(updated_at, str):
        raise _corrupt(f"{field_prefix}.updated_at must be a string")
    ring = _ring_from_payload(value.get("emitted_uids", []), driver=driver)
    return Cursor(
        last_date_received=date,
        last_uid=last_uid.uid,
        lookback_seconds=lookback,
        emitted_uids=ring,
        updated_at=updated_at,
    )


def _ring_from_payload(value: object, *, driver: str) -> tuple[str, ...]:
    """Validate the ring of one driver and keep its last 1.000 uids."""
    if value is None:
        return ()
    if not isinstance(value, list):
        raise _corrupt(
            f"'cursors.{driver}.emitted_uids' must be a list of prefixed uids"
        )
    uids = tuple(
        _state_uid(
            item, f"'cursors.{driver}.emitted_uids[{index}]'", driver=driver
        ).uid
        for index, item in enumerate(value)
    )
    return uids[-MAX_EMITTED_UIDS:]


def _state_uid(value: object, field: str, *, driver: str) -> uid_module.ParsedUid:
    """Validate one prefixed ``state.json`` uid and its driver prefix."""
    if not isinstance(value, str) or not value:
        raise _corrupt(f"{field} must be a prefixed uid string '<driver>:<native_id>'")
    try:
        parsed = uid_module.parse_uid(value)
    except MailqueryError as exc:
        raise _corrupt(f"{field} is not a valid prefixed uid ({exc.message})") from exc
    if parsed.driver != driver:
        raise _corrupt(f"{field} must start with '{driver}:'")
    return parsed


def _advance_cursor(
    previous: Cursor | None,
    entries: Sequence[EmittedUid],
    lookback: int,
    timestamp: str,
) -> Cursor | None:
    """Return the cursor of one driver after a run; ``None`` without a watermark."""
    if previous is not None:
        date, last_uid = previous.last_date_received, previous.last_uid
        ring = previous.emitted_uids
    else:
        if not entries:
            return None
        date, last_uid, ring = 0, "", ()
    if entries:
        newest = max(entries, key=_emitted_order_key)
        if previous is None or _advances(newest, previous):
            date, last_uid = newest.date_received, newest.uid
    return Cursor(
        last_date_received=date,
        last_uid=last_uid,
        lookback_seconds=lookback,
        emitted_uids=_advance_ring(ring, entries),
        updated_at=timestamp,
    )


def _advance_ring(
    current: Sequence[str],
    entries: Sequence[EmittedUid],
) -> tuple[str, ...]:
    """Append emitted uids in total order, caps the ring at 1.000."""
    ring = list(current)
    for entry in sorted(entries, key=_emitted_order_key):
        if entry.uid in ring:
            ring.remove(entry.uid)
        ring.append(entry.uid)
    if len(ring) > MAX_EMITTED_UIDS:
        ring = ring[-MAX_EMITTED_UIDS:]
    return tuple(ring)


def _emitted_order_key(entry: EmittedUid) -> tuple[int, str, int | str]:
    """Total order key of one emitted uid."""
    return (entry.date_received, entry.driver, entry.native_order_key)


def _advances(newest: EmittedUid, previous: Cursor) -> bool:
    """Whether the cursor may advance to ``newest`` (it only ever moves forward).

    Dates are the watermark; at the same date the cursor advances when the uid
    changes (the emitted uids of one run are already in total order, so the
    candidate is the newest of that run). The uid is never compared as text.
    """
    if newest.date_received > previous.last_date_received:
        return True
    if newest.date_received < previous.last_date_received:
        return False
    return newest.uid != previous.last_uid


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _corrupt(detail: str) -> MailqueryError:
    return MailqueryError(
        "E_STATE_CORRUPT",
        f"state.json is corrupt: {detail}",
        _RENAME_HINT,
        "state.json is corrupt",
    )


def _unlink_quietly(path: Path) -> None:
    try:
        path.unlink()
    except OSError:  # pragma: no cover - the temporary file may already be gone
        pass


def _fsync_dir(directory: Path) -> None:
    """Best-effort fsync of the directory so the rename survives a crash."""
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:  # pragma: no cover - platform dependent
        return
    try:
        os.fsync(fd)
    except OSError:  # pragma: no cover - not supported everywhere
        pass
    finally:
        os.close(fd)
