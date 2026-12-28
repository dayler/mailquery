"""Pure runtime portability primitives for the operating system.

This module is the only place of the core that reads the current platform to
decide how Python runtime facilities behave: non-blocking file locks, private
file and directory permissions, path length limits, command line length limits,
console ANSI support and child process window flags. It contains no mail
client or plugin knowledge.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

#: Mode of files that hold private runtime data.
PRIVATE_FILE_MODE: Final[int] = 0o600
#: Mode of directories that hold private runtime data.
PRIVATE_DIR_MODE: Final[int] = 0o700
#: Conservative full-path budget on Windows, in UTF-8 bytes.
WINDOWS_PATH_BUDGET_BYTES: Final[int] = 240
#: Per-component limit on Windows, in UTF-8 bytes.
WINDOWS_COMPONENT_MAX_BYTES: Final[int] = 255
#: Per-component path limit when ``pathconf`` is unavailable.
POSIX_COMPONENT_MAX_FALLBACK: Final[int] = 255
#: Full-path limit when ``pathconf`` is unavailable.
POSIX_PATH_MAX_FALLBACK: Final[int] = 4096
#: Maximum command line length on Windows, in characters.
WINDOWS_COMMAND_LINE_MAX: Final[int] = 32_767
#: Conservative argument byte limit when ``SC_ARG_MAX`` is unavailable.
DEFAULT_ARG_MAX: Final[int] = 131_072
#: Console flag that enables ANSI virtual terminal processing on Windows.
_WINDOWS_VT_FLAG: Final[int] = 0x0004


def is_windows(platform: str | None = None) -> bool:
    """Return True when the current or given platform name targets Windows."""
    current = sys.platform if platform is None else platform
    return current == "win32"


def supports_posix_permissions(platform: str | None = None) -> bool:
    """Return True when file and directory permission modes are supported."""
    return not is_windows(platform)


def chmod_private_file(
    path: str | os.PathLike[str], *, platform: str | None = None
) -> None:
    """Apply mode 0600 to ``path`` where POSIX permissions are supported.

    Do nothing on Windows and ignore errors from filesystems that cannot store
    the mode.
    """
    if not supports_posix_permissions(platform):
        return
    try:
        os.chmod(path, PRIVATE_FILE_MODE)
    except OSError:
        pass


def chmod_private_dir(
    path: str | os.PathLike[str], *, platform: str | None = None
) -> None:
    """Apply mode 0700 to ``path`` where POSIX permissions are supported.

    Do nothing on Windows and ignore errors from filesystems that cannot store
    the mode.
    """
    if not supports_posix_permissions(platform):
        return
    try:
        os.chmod(path, PRIVATE_DIR_MODE)
    except OSError:
        pass


def fchmod_private(fd: int, *, platform: str | None = None) -> None:
    """Apply mode 0600 to an open descriptor where POSIX permissions are supported.

    Do nothing on Windows and ignore errors from descriptors whose mode cannot
    be changed.
    """
    if not supports_posix_permissions(platform):
        return
    try:
        os.fchmod(fd, PRIVATE_FILE_MODE)
    except OSError:
        pass


def lock_fd(fd: int, *, platform: str | None = None) -> None:
    """Make one non-blocking exclusive-lock attempt on ``fd``.

    Raise ``OSError`` when the lock is already held; the call never waits.
    """
    if is_windows(platform):
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        return
    import fcntl

    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def unlock_fd(fd: int, *, platform: str | None = None) -> None:
    """Release the exclusive lock held on ``fd``."""
    if is_windows(platform):
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        return
    import fcntl

    fcntl.flock(fd, fcntl.LOCK_UN)


def path_limits(
    home: str | os.PathLike[str], *, platform: str | None = None
) -> tuple[int, int]:
    """Return ``(component_max_bytes, path_max_bytes)`` for paths under ``home``.

    On Windows the conservative 240-byte full-path budget and the 255-byte
    component limit apply. Elsewhere the limits of the filesystem that contains
    the nearest existing ancestor of ``home`` are queried, with conservative
    fallbacks.
    """
    if is_windows(platform):
        return WINDOWS_COMPONENT_MAX_BYTES, WINDOWS_PATH_BUDGET_BYTES
    anchor = _existing_ancestor(Path(home))
    component_max = _pathconf(anchor, "PC_NAME_MAX", POSIX_COMPONENT_MAX_FALLBACK)
    path_max = _pathconf(anchor, "PC_PATH_MAX", POSIX_PATH_MAX_FALLBACK)
    return component_max, path_max


def _existing_ancestor(path: Path) -> str:
    candidate = path
    while True:
        try:
            if candidate.exists():
                return str(candidate)
        except OSError:
            pass
        parent = candidate.parent
        if parent == candidate:
            return str(candidate)
        candidate = parent


def _pathconf(anchor: str, name: str, fallback: int) -> int:
    try:
        return int(os.pathconf(anchor, name))
    except (AttributeError, OSError, ValueError):
        return fallback


def command_line_limit(platform: str | None = None) -> int:
    """Return the maximum command line length for the platform.

    On Windows the limit is measured in characters; on POSIX it is the argument
    byte budget reported by ``SC_ARG_MAX``, or a conservative default when that
    value is unavailable.
    """
    if is_windows(platform):
        return WINDOWS_COMMAND_LINE_MAX
    return _arg_max()


def _arg_max() -> int:
    try:
        return int(os.sysconf("SC_ARG_MAX"))
    except (AttributeError, OSError, ValueError):
        return DEFAULT_ARG_MAX


def command_line_length(
    command: Sequence[str],
    *,
    platform: str | None = None,
    env: Mapping[str, str] | None = None,
) -> int:
    """Return the length ``command`` uses against :func:`command_line_limit`.

    On Windows it is the character length of the command line rendered with
    ``subprocess.list2cmdline``. On POSIX it is the UTF-8 byte length of the
    arguments plus the environment block (keys and values), each with its
    terminator.
    """
    if is_windows(platform):
        return len(subprocess.list2cmdline([str(argument) for argument in command]))
    total = sum(len(str(argument).encode("utf-8")) + 1 for argument in command)
    environment = os.environ if env is None else env
    for key, value in environment.items():
        total += len(str(key).encode("utf-8")) + len(str(value).encode("utf-8")) + 2
    return total


def command_line_fits(
    command: Sequence[str],
    *,
    platform: str | None = None,
    env: Mapping[str, str] | None = None,
) -> bool:
    """Return True when ``command`` fits within the platform command line limit."""
    length = command_line_length(command, platform=platform, env=env)
    return length <= command_line_limit(platform)


def stream_isatty(stream: Any) -> bool:
    """Return True when ``stream`` reports itself as an interactive terminal."""
    isatty = getattr(stream, "isatty", None)
    try:
        return bool(isatty()) if callable(isatty) else False
    except (OSError, ValueError):
        return False


def console_supports_ansi(stream: Any, *, platform: str | None = None) -> bool:
    """Return True when the console behind ``stream`` accepts ANSI styling.

    Non-Windows consoles support ANSI styling. On Windows an existing
    ``WT_SESSION`` or ``ANSICON`` environment variable counts as support;
    otherwise virtual terminal processing is enabled on the console handle.
    The caller decides whether ``stream`` is interactive.
    """
    if not is_windows(platform):
        return True
    if os.environ.get("WT_SESSION") or os.environ.get("ANSICON"):
        return True
    return _enable_windows_virtual_terminal(stream)


def _enable_windows_virtual_terminal(stream: Any) -> bool:
    """Enable virtual terminal processing on a Windows console handle."""
    try:
        import ctypes
        import msvcrt

        handle = msvcrt.get_osfhandle(stream.fileno())
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        if mode.value & _WINDOWS_VT_FLAG:
            return True
        return bool(kernel32.SetConsoleMode(handle, mode.value | _WINDOWS_VT_FLAG))
    except (AttributeError, ImportError, OSError, ValueError):
        return False


def subprocess_window_kwargs(*, platform: str | None = None) -> dict[str, Any]:
    """Return the ``subprocess`` keyword arguments that hide console windows.

    On Windows the child is started with ``CREATE_NO_WINDOW`` when the flag is
    available; elsewhere the mapping is empty.
    """
    if not is_windows(platform):
        return {}
    return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
