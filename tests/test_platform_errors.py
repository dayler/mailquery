"""Tests for platform primitives, flat errors and extensible warnings.

Covers UT-OUT-07 (AC-179, AC-186, AC-187).
"""

from __future__ import annotations

import ctypes
import os
import stat
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import mailquery._platform as platform_module
from mailquery.errors import (
    CODE_EXIT,
    _EXIT_ERRORS,
    MailqueryError,
    build_error_payload,
    exit_code_for,
    format_error_line,
    is_valid_plugin_code,
    sanitize_plugin_code,
)
from mailquery.warnings import (
    W_PLUGIN_UNAVAILABLE,
    group_warnings,
    is_valid_warning_code,
    plugin_unavailable_warning,
    warning_code,
)

SOURCE_DIR = Path(__file__).resolve().parent.parent / "src" / "mailquery"


class _FakeStream:
    """Minimal stream exposing the TTY and descriptor hooks queried by the tests."""

    def __init__(self, *, tty: bool = False) -> None:
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty

    def fileno(self) -> int:
        return 1


class _FakeKernel32:
    """Console API double whose returned mode is configurable per test."""

    def __init__(self, *, mode: int = 0, get_ok: bool = True, set_ok: bool = True) -> None:
        self.mode = mode
        self.get_ok = get_ok
        self.set_ok = set_ok
        self.set_modes: list[int] = []

    def GetConsoleMode(self, handle: int, mode_pointer: object) -> bool:
        if not self.get_ok:
            return False
        mode_pointer._obj.value = self.mode  # type: ignore[attr-defined]
        return True

    def SetConsoleMode(self, handle: int, mode: int) -> bool:
        self.set_modes.append(mode)
        return self.set_ok


def _windows_console_supports_ansi(kernel32: _FakeKernel32) -> bool:
    """Call ``console_supports_ansi`` for Windows with a fake console API."""
    fake_msvcrt = types.ModuleType("msvcrt")
    fake_msvcrt.get_osfhandle = lambda fd: 42  # type: ignore[attr-defined]
    fake_windll = types.SimpleNamespace(kernel32=kernel32)
    with mock.patch.dict(sys.modules, {"msvcrt": fake_msvcrt}), mock.patch.object(
        ctypes, "windll", fake_windll, create=True
    ), mock.patch.dict(os.environ, {}, clear=True):
        return platform_module.console_supports_ansi(
            _FakeStream(tty=True), platform="win32"
        )


class FlatErrorEnvelopeTests(unittest.TestCase):
    """Verify the flat failure envelope, line grammar and generalized codes."""

    def test_ut_out_07_01_single_failure_uses_flat_envelope(self) -> None:
        error = MailqueryError(
            "E_CLIENT_NOT_RUNNING", "client is closed", "open the client"
        )
        payload = error.to_payload("search")
        self.assertEqual(list(payload), ["ok", "command", "code", "errors", "hint"])
        self.assertEqual(
            payload,
            {
                "ok": False,
                "command": "search",
                "code": "E_CLIENT_NOT_RUNNING",
                "errors": ["core [E_CLIENT_NOT_RUNNING]: client is closed"],
                "hint": "open the client",
            },
        )
        self.assertNotIn("error", payload)
        self.assertNotIn("failures", payload)

    def test_ut_out_07_01_missing_and_empty_hint_become_null(self) -> None:
        self.assertIsNone(MailqueryError("E_USAGE", "bad argument").to_payload("-")["hint"])
        explicit_none = MailqueryError("E_USAGE", "bad argument", None)
        self.assertIsNone(explicit_none.to_payload("search")["hint"])
        empty = MailqueryError("E_USAGE", "bad argument", "")
        self.assertIsNone(empty.to_payload("search")["hint"])

    def test_ut_out_07_01_message_and_hint_are_sanitized(self) -> None:
        error = MailqueryError(
            "E_USAGE", "first line\nsecond line\x1b[31m", "retry\x1b[0m now"
        )
        payload = error.to_payload("search")
        self.assertEqual(payload["errors"], ["core [E_USAGE]: first line second line"])
        self.assertEqual(payload["hint"], "retry now")

    def test_ut_out_07_02_error_line_grammar_core_and_plugin(self) -> None:
        self.assertEqual(
            format_error_line("core", "E_PLUGIN_FAILED", "plugin crashed"),
            "core [E_PLUGIN_FAILED]: plugin crashed",
        )
        self.assertEqual(
            format_error_line("demo_driver", "E_PLUGIN_FAILED", "plugin crashed"),
            "demo_driver [E_PLUGIN_FAILED]: plugin crashed",
        )
        self.assertEqual(
            format_error_line(
                "demo_driver",
                "E_CLIENT_NOT_RUNNING",
                "client is closed",
                "E_DEMO_CLIENT_UNAVAILABLE",
            ),
            "demo_driver [E_CLIENT_NOT_RUNNING|E_DEMO_CLIENT_UNAVAILABLE]: "
            "client is closed",
        )
        self.assertEqual(
            format_error_line("core", "E_PLUGIN_FAILED", "plugin crashed", "E_DEMO"),
            "core [E_PLUGIN_FAILED]: plugin crashed",
        )

    def test_ut_out_07_02_error_line_drops_invalid_plugin_codes(self) -> None:
        invalid_codes = (None, "", "lowercase", "E_BAD-CODE", "A" * 65, "E_BAD CODE", 7)
        for plugin_code in invalid_codes:
            with self.subTest(plugin_code=plugin_code):
                self.assertEqual(
                    format_error_line(
                        "demo_driver", "E_PLUGIN_FAILED", "failed", plugin_code
                    ),
                    "demo_driver [E_PLUGIN_FAILED]: failed",
                )

    def test_ut_out_07_02_error_line_sanitizes_to_one_line(self) -> None:
        line = format_error_line(
            "demo_driver",
            "E_PLUGIN_FAILED",
            "line one\nline two\x1b[31m\x07",
            "E_DEMO",
        )
        self.assertEqual(
            line, "demo_driver [E_PLUGIN_FAILED|E_DEMO]: line one line two"
        )
        self.assertNotIn("\n", line)

    def test_ut_out_07_03_build_error_payload_with_many_failures(self) -> None:
        errors = [
            format_error_line("core", "E_CONFIG_INVALID", "invalid configuration"),
            format_error_line(
                "demo_a", "E_CLIENT_NOT_RUNNING", "client closed", "E_A_DOWN"
            ),
            format_error_line(
                "demo_b", "E_PLUGIN_INCOMPATIBLE", "unsupported system", "E_B_OS"
            ),
        ]
        payload = build_error_payload(
            "search",
            "E_CLIENT_NOT_RUNNING",
            errors,
            "Start the client or inspect declared plugins.",
        )
        self.assertEqual(list(payload), ["ok", "command", "code", "errors", "hint"])
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], "E_CLIENT_NOT_RUNNING")
        self.assertEqual(payload["errors"], errors)
        self.assertEqual(
            payload["hint"], "Start the client or inspect declared plugins."
        )

    def test_ut_out_07_03_build_error_payload_deduplicates_and_validates(self) -> None:
        base = format_error_line("core", "E_USAGE", "bad value")
        payload = build_error_payload("search", "E_USAGE", [base, base, "", "  "], "  ")
        self.assertEqual(payload["errors"], [base])
        self.assertIsNone(payload["hint"])
        with self.assertRaises(ValueError):
            build_error_payload("search", "E_USAGE", [])
        with self.assertRaises(ValueError):
            build_error_payload("search", "E_USAGE", ["", "  "])

    def test_ut_out_07_03_build_error_payload_normalizes_unknown_code(self) -> None:
        payload = build_error_payload(
            "search", "E_NOT_A_CORE_CODE", ["core [E_USAGE]: x"], None
        )
        self.assertEqual(payload["code"], "E_INTERNAL")

    def test_ut_out_07_04_generalized_codes_map_to_expected_exits(self) -> None:
        self.assertEqual(_EXIT_ERRORS[6], ("E_CLIENT_NOT_RUNNING",))
        self.assertEqual(exit_code_for("E_CLIENT_NOT_RUNNING"), 6)
        self.assertEqual(CODE_EXIT["E_CLIENT_NOT_RUNNING"], 6)
        self.assertEqual(exit_code_for("E_CLIENT_BUSY"), 5)
        self.assertEqual(CODE_EXIT["E_CLIENT_BUSY"], 5)
        self.assertEqual(exit_code_for("E_LOCKED"), 5)
        self.assertEqual(exit_code_for("E_UNKNOWN_CODE"), 1)
        self.assertEqual(MailqueryError("E_CLIENT_NOT_RUNNING", "closed").exit_code, 6)
        self.assertEqual(MailqueryError("E_CLIENT_BUSY", "busy").exit_code, 5)

    def test_ut_out_07_04_removed_codes_are_absent(self) -> None:
        removed = (
            "E_OUTLOOK_NOT_RUNNING",
            "E_DB_BUSY",
            "E_ACCOUNT_LABELS_UNAVAILABLE",
        )
        for code in removed:
            with self.subTest(code=code):
                self.assertNotIn(code, CODE_EXIT)
                self.assertEqual(exit_code_for(code), 1)
                self.assertEqual(MailqueryError(code, "legacy").code, "E_INTERNAL")
                for codes in _EXIT_ERRORS.values():
                    self.assertNotIn(code, codes)

    def test_ut_out_07_04_plugin_code_validation_helpers(self) -> None:
        self.assertTrue(is_valid_plugin_code("E_DEMO_CODE_1"))
        self.assertTrue(is_valid_plugin_code("A" * 64))
        self.assertFalse(is_valid_plugin_code("E_BAD-CODE"))
        self.assertFalse(is_valid_plugin_code("e_lower"))
        self.assertFalse(is_valid_plugin_code("A" * 65))
        self.assertFalse(is_valid_plugin_code(""))
        self.assertFalse(is_valid_plugin_code(None))
        self.assertEqual(sanitize_plugin_code("E_OK"), "E_OK")
        self.assertIsNone(sanitize_plugin_code("bad code"))


class WarningCatalogTests(unittest.TestCase):
    """Verify plugin warning construction, validation and generic grouping."""

    def test_ut_out_07_05_plugin_unavailable_warning_without_plugin_code(self) -> None:
        self.assertEqual(W_PLUGIN_UNAVAILABLE, "W_PLUGIN_UNAVAILABLE")
        warning = plugin_unavailable_warning(
            "demo_driver", "E_CLIENT_NOT_RUNNING", "client is not running"
        )
        self.assertEqual(
            warning,
            "W_PLUGIN_UNAVAILABLE: demo_driver [E_CLIENT_NOT_RUNNING]: "
            "client is not running",
        )
        self.assertEqual(warning_code(warning), "W_PLUGIN_UNAVAILABLE")

    def test_ut_out_07_05_plugin_unavailable_warning_with_plugin_code(self) -> None:
        warning = plugin_unavailable_warning(
            "demo_driver",
            "E_CLIENT_NOT_RUNNING",
            "client is not running",
            "E_DEMO_COM_UNAVAILABLE",
        )
        self.assertEqual(
            warning,
            "W_PLUGIN_UNAVAILABLE: demo_driver "
            "[E_CLIENT_NOT_RUNNING|E_DEMO_COM_UNAVAILABLE]: client is not running",
        )

    def test_ut_out_07_05_plugin_unavailable_warning_sanitizes_and_drops_code(
        self,
    ) -> None:
        warning = plugin_unavailable_warning(
            "demo_driver",
            "E_PLUGIN_INCOMPATIBLE",
            "requires another OS\nline two\x1b[31m",
            "bad code",
        )
        self.assertEqual(
            warning,
            "W_PLUGIN_UNAVAILABLE: demo_driver [E_PLUGIN_INCOMPATIBLE]: "
            "requires another OS line two",
        )
        self.assertNotIn("\n", warning)

    def test_ut_out_07_06_plugin_warning_codes_group_generically(self) -> None:
        warnings = [
            "W_EMLX_CORRUPT: empty body file in demo:a1",
            "W_EMLX_CORRUPT: payload could not be parsed in demo:a2",
            "W_ACCOUNT_LABELS_UNAVAILABLE: labels cannot be read in demo:a1",
            "W_ACCOUNT_LABELS_UNAVAILABLE: labels cannot be read in demo:a2",
            "W_BODY_NOT_LOCAL: only headers are stored locally for demo:a1",
            "W_BODY_NOT_LOCAL: only headers are stored locally for demo:a2",
            "W_STORE_EXCLUDED: Archive at /mail/one is excluded: locked",
            "W_STORE_EXCLUDED: Old is excluded: denial",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_EMLX_CORRUPT (2): empty body file in demo:a1, "
                "payload could not be parsed in demo:a2",
                "W_ACCOUNT_LABELS_UNAVAILABLE (2): labels cannot be read in "
                "demo:a1, labels cannot be read in demo:a2",
                "W_BODY_NOT_LOCAL (2): only headers are stored locally for "
                "demo:a1, only headers are stored locally for demo:a2",
                "W_STORE_EXCLUDED (2): Archive at /mail/one is excluded: locked, "
                "Old is excluded: denial",
            ],
        )

    def test_ut_out_07_06_repeated_plugin_unavailable_warnings_group_by_detail(
        self,
    ) -> None:
        warnings = [
            plugin_unavailable_warning(
                "demo_a", "E_PLUGIN_INCOMPATIBLE", "requires another OS", "E_A_OS"
            ),
            plugin_unavailable_warning(
                "demo_b", "E_CLIENT_NOT_RUNNING", "client closed"
            ),
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_PLUGIN_UNAVAILABLE (2): "
                "demo_a [E_PLUGIN_INCOMPATIBLE|E_A_OS]: requires another OS, "
                "demo_b [E_CLIENT_NOT_RUNNING]: client closed"
            ],
        )

    def test_ut_out_07_07_warning_code_and_validation(self) -> None:
        self.assertTrue(is_valid_warning_code("W_CUSTOM_CODE_1"))
        self.assertTrue(is_valid_warning_code("W_" + "A" * 62))
        self.assertFalse(is_valid_warning_code("W_" + "A" * 63))
        self.assertFalse(is_valid_warning_code("W_"))
        self.assertFalse(is_valid_warning_code("W_lower"))
        self.assertFalse(is_valid_warning_code("E_USAGE"))
        self.assertFalse(is_valid_warning_code(None))
        self.assertEqual(
            warning_code("W_CUSTOM_CODE_1 (3): a, b, c"), "W_CUSTOM_CODE_1"
        )
        self.assertEqual(warning_code("W_" + "A" * 63 + ": detail"), "")


class PlatformPrimitivesTests(unittest.TestCase):
    """Verify the runtime portability primitives of ``mailquery._platform``."""

    def test_ut_out_07_08_platform_queries(self) -> None:
        self.assertTrue(platform_module.is_windows("win32"))
        self.assertFalse(platform_module.is_windows("darwin"))
        self.assertFalse(platform_module.is_windows("linux"))
        self.assertEqual(platform_module.is_windows(), sys.platform == "win32")
        self.assertTrue(platform_module.supports_posix_permissions("darwin"))
        self.assertFalse(platform_module.supports_posix_permissions("win32"))
        self.assertEqual(
            platform_module.supports_posix_permissions(), sys.platform != "win32"
        )

    def test_ut_out_07_08_path_limits(self) -> None:
        self.assertEqual(
            platform_module.path_limits("/anywhere", platform="win32"), (255, 240)
        )
        with tempfile.TemporaryDirectory() as tmp:
            component, path_max = platform_module.path_limits(tmp, platform="linux")
            self.assertGreater(component, 0)
            self.assertGreater(path_max, component)
            host_component, host_path_max = platform_module.path_limits(tmp)
            if sys.platform == "win32":
                self.assertEqual((host_component, host_path_max), (255, 240))
            else:
                self.assertGreater(host_component, 0)
                self.assertGreater(host_path_max, host_component)
        missing = Path("/nonexistent-mailquery-anchor/sub/dir")
        component, path_max = platform_module.path_limits(missing, platform="darwin")
        self.assertGreater(component, 0)
        self.assertGreater(path_max, component)

    def test_ut_out_07_08_path_limits_fallbacks_when_pathconf_unavailable(self) -> None:
        with mock.patch.object(
            platform_module.os,
            "pathconf",
            side_effect=OSError("not supported"),
            create=True,
        ):
            self.assertEqual(
                platform_module.path_limits("/tmp", platform="linux"),
                (
                    platform_module.POSIX_COMPONENT_MAX_FALLBACK,
                    platform_module.POSIX_PATH_MAX_FALLBACK,
                ),
            )

    def test_ut_out_07_09_private_permissions_apply_on_posix(self) -> None:
        if os.name == "nt":
            self.skipTest("POSIX permission bits are not available on Windows")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "private-dir"
            directory.mkdir()
            file_path = directory / "secret.bin"
            file_path.write_bytes(b"x")
            platform_module.chmod_private_dir(directory)
            platform_module.chmod_private_file(file_path)
            self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(file_path.stat().st_mode), 0o600)
            fd = os.open(file_path, os.O_RDWR)
            try:
                os.fchmod(fd, 0o644)
                platform_module.fchmod_private(fd)
                self.assertEqual(stat.S_IMODE(os.fstat(fd).st_mode), 0o600)
            finally:
                os.close(fd)

    def test_ut_out_07_09_private_permissions_skip_on_windows_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            file_path = Path(tmp) / "file.txt"
            file_path.write_bytes(b"x")
            before = stat.S_IMODE(file_path.stat().st_mode)
            platform_module.chmod_private_file(file_path, platform="win32")
            platform_module.chmod_private_dir(tmp, platform="win32")
            platform_module.fchmod_private(0, platform="win32")
            self.assertEqual(stat.S_IMODE(file_path.stat().st_mode), before)
        platform_module.chmod_private_file("/nonexistent-mailquery/file")
        platform_module.chmod_private_dir("/nonexistent-mailquery/dir")
        platform_module.fchmod_private(-1)

    def test_ut_out_07_10_lock_fd_blocks_a_second_holder_on_posix(self) -> None:
        if os.name == "nt":
            self.skipTest("POSIX flock semantics are not available on Windows")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.lock"
            first = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
            second = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
            try:
                platform_module.lock_fd(first)
                with self.assertRaises(OSError):
                    platform_module.lock_fd(second)
                platform_module.unlock_fd(first)
                platform_module.lock_fd(second)
                platform_module.unlock_fd(second)
            finally:
                os.close(first)
                os.close(second)

    def test_ut_out_07_10_lock_fd_uses_msvcrt_on_windows(self) -> None:
        calls: list[tuple[int, int, int]] = []
        fake_msvcrt = types.ModuleType("msvcrt")
        fake_msvcrt.LK_NBLCK = 2  # type: ignore[attr-defined]
        fake_msvcrt.LK_UNLCK = 0  # type: ignore[attr-defined]
        fake_msvcrt.locking = (  # type: ignore[attr-defined]
            lambda fd, mode, count: calls.append((fd, mode, count))
        )
        with tempfile.TemporaryFile() as handle:
            fd = handle.fileno()
            with mock.patch.dict(sys.modules, {"msvcrt": fake_msvcrt}):
                platform_module.lock_fd(fd, platform="win32")
                platform_module.unlock_fd(fd, platform="win32")
        self.assertEqual(calls, [(fd, 2, 1), (fd, 0, 1)])

    def test_ut_out_07_11_command_line_limits(self) -> None:
        self.assertEqual(platform_module.command_line_limit("win32"), 32_767)
        self.assertGreater(platform_module.command_line_limit(), 0)
        command = ["mailquery", "show", "driver:1"]
        env = {"A": "b"}
        expected = sum(len(part.encode("utf-8")) + 1 for part in command)
        expected += len(b"A") + len(b"b") + 2
        self.assertEqual(
            platform_module.command_line_length(command, platform="linux", env=env),
            expected,
        )
        self.assertEqual(
            platform_module.command_line_length(command, platform="win32"),
            len(platform_module.subprocess.list2cmdline(command)),
        )
        self.assertTrue(
            platform_module.command_line_fits(command, platform="linux", env=env)
        )
        self.assertTrue(platform_module.command_line_fits(["x"], platform="win32"))
        self.assertFalse(
            platform_module.command_line_fits(["x" * 40_000], platform="win32")
        )
        oversized = ["x" * (platform_module.command_line_limit("darwin") + 1)]
        self.assertFalse(
            platform_module.command_line_fits(oversized, platform="darwin", env={})
        )
        with mock.patch.object(
            platform_module.os,
            "sysconf",
            side_effect=OSError("unavailable"),
            create=True,
        ):
            self.assertEqual(
                platform_module.command_line_limit("linux"),
                platform_module.DEFAULT_ARG_MAX,
            )

    def test_ut_out_07_12_console_ansi_support_non_windows(self) -> None:
        stream = _FakeStream(tty=True)
        self.assertTrue(platform_module.console_supports_ansi(stream, platform="darwin"))
        self.assertTrue(platform_module.console_supports_ansi(stream, platform="linux"))

    def test_ut_out_07_12_console_ansi_support_windows_environment(self) -> None:
        stream = _FakeStream(tty=True)
        with mock.patch.dict(os.environ, {"WT_SESSION": "1"}, clear=True):
            self.assertTrue(
                platform_module.console_supports_ansi(stream, platform="win32")
            )
        with mock.patch.dict(os.environ, {"ANSICON": "1"}, clear=True):
            self.assertTrue(
                platform_module.console_supports_ansi(stream, platform="win32")
            )

    def test_ut_out_07_12_console_ansi_support_windows_console(self) -> None:
        enabled = _FakeKernel32(mode=0, set_ok=True)
        self.assertTrue(_windows_console_supports_ansi(enabled))
        self.assertEqual(enabled.set_modes, [0x0004])
        already_on = _FakeKernel32(mode=0x0004)
        self.assertTrue(_windows_console_supports_ansi(already_on))
        self.assertEqual(already_on.set_modes, [])
        no_mode = _FakeKernel32(get_ok=False)
        self.assertFalse(_windows_console_supports_ansi(no_mode))
        refused = _FakeKernel32(mode=0, set_ok=False)
        self.assertFalse(_windows_console_supports_ansi(refused))

    def test_ut_out_07_12_console_ansi_support_falls_back_when_unavailable(self) -> None:
        stream = _FakeStream(tty=True)
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(
                platform_module.console_supports_ansi(stream, platform="win32")
            )

    def test_ut_out_07_13_subprocess_window_kwargs(self) -> None:
        self.assertEqual(
            platform_module.subprocess_window_kwargs(platform="linux"), {}
        )
        self.assertEqual(
            platform_module.subprocess_window_kwargs(platform="darwin"), {}
        )
        windows = platform_module.subprocess_window_kwargs(platform="win32")
        self.assertEqual(
            windows,
            {
                "creationflags": getattr(
                    platform_module.subprocess, "CREATE_NO_WINDOW", 0
                )
            },
        )
        with mock.patch.object(
            platform_module.subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True
        ):
            self.assertEqual(
                platform_module.subprocess_window_kwargs(platform="win32"),
                {"creationflags": 0x08000000},
            )

    def test_platform_primitives_win32_and_posix_branches_under_simulated_hosts(
        self,
    ) -> None:
        command = ["mailquery", "show", "driver:1"]
        env = {"A": "b"}
        posix_expected = (
            sum(len(part.encode("utf-8")) + 1 for part in command)
            + len(b"A")
            + len(b"b")
            + 2
        )
        win32_expected = len(platform_module.subprocess.list2cmdline(command))

        with mock.patch.object(platform_module.sys, "platform", "win32"):
            self.assertEqual(platform_module.path_limits("/tmp"), (255, 240))
            self.assertEqual(platform_module.command_line_limit(), 32_767)
            self.assertEqual(
                platform_module.command_line_length(command, env=env), win32_expected
            )
            self.assertIn("creationflags", platform_module.subprocess_window_kwargs())
            with mock.patch.object(
                platform_module.os,
                "pathconf",
                side_effect=AttributeError("no pathconf"),
                create=True,
            ):
                self.assertEqual(
                    platform_module.path_limits("/tmp", platform="linux"),
                    (
                        platform_module.POSIX_COMPONENT_MAX_FALLBACK,
                        platform_module.POSIX_PATH_MAX_FALLBACK,
                    ),
                )
            with mock.patch.object(
                platform_module.os,
                "sysconf",
                side_effect=AttributeError("no sysconf"),
                create=True,
            ):
                self.assertEqual(
                    platform_module.command_line_limit("darwin"),
                    platform_module.DEFAULT_ARG_MAX,
                )

        with mock.patch.object(platform_module.sys, "platform", "linux"):
            component, path_max = platform_module.path_limits("/tmp")
            self.assertGreater(component, 0)
            self.assertGreater(path_max, component)
            self.assertEqual(
                platform_module.command_line_length(command, env=env), posix_expected
            )
            self.assertEqual(platform_module.subprocess_window_kwargs(), {})

    def test_ut_out_07_13_stream_isatty(self) -> None:
        class _BrokenStream:
            def isatty(self) -> bool:
                raise OSError("closed")

        class _PlainStream:
            pass

        self.assertTrue(platform_module.stream_isatty(_FakeStream(tty=True)))
        self.assertFalse(platform_module.stream_isatty(_FakeStream(tty=False)))
        self.assertFalse(platform_module.stream_isatty(_BrokenStream()))
        self.assertFalse(platform_module.stream_isatty(_PlainStream()))
        self.assertFalse(platform_module.stream_isatty(None))


class CoreAgnosticSourceTests(unittest.TestCase):
    """Verify the touched core modules carry no mail client references."""

    def test_ut_out_07_14_touched_modules_have_no_client_references(self) -> None:
        forbidden = (
            "apple_mail",
            "outlook",
            "mailquery_plugins",
            "w_emlx",
            "w_body_not_local",
            "w_store_excluded",
            "e_db_busy",
            "e_account_labels_unavailable",
        )
        for name in ("_platform.py", "errors.py", "warnings.py"):
            text = (SOURCE_DIR / name).read_text(encoding="utf-8").lower()
            for token in forbidden:
                with self.subTest(module=name, token=token):
                    self.assertNotIn(token, text)


if __name__ == "__main__":
    unittest.main()
