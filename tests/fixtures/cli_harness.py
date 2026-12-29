"""Temporary-home CLI harness with an injected, fixture-backed backend registry."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from mailquery import cli as cli_mod
from mailquery.backends.registry import BackendRegistry
from mailquery.plugins import PLUGIN_API
from tests.fakes.plugin import FakeEntryPoint
from tests.fixtures.make_fixtures import build_store
from tests.fixtures.plugin_harness import apple_mail_entry

_DEFAULT = object()


def error_message(payload: dict) -> str:
    """User-facing message of the first flat error line of ``payload``."""
    line = str(payload["errors"][0])
    return line.split("]: ", 1)[1] if "]: " in line else line


def spy_entry(driver: str, spy, *, version: str = "3.0.0") -> FakeEntryPoint:
    """Entry point whose factory hands back ``spy`` as the driver ``driver``."""
    capabilities = dict(getattr(spy, "capabilities", {}) or {})

    def factory(context):
        return spy

    factory.driver = driver
    factory.plugin_api = PLUGIN_API
    factory.capabilities = capabilities
    factory.native_order = str(
        capabilities.get("native_order", getattr(spy, "native_order", "text"))
    )
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint(driver, plugin=factory, version=version)


def apple_mail_entry_at(fixture, *, mail_root=None, accounts_db=None) -> FakeEntryPoint:
    """Apple Mail entry over the fixture store, optionally with other database paths."""
    paths = SimpleNamespace(
        mail_root=fixture.mail_root if mail_root is None else mail_root,
        accounts_db=fixture.accounts_db if accounts_db is None else accounts_db,
    )
    return apple_mail_entry(paths)


def fixture_registry(fixture, *entries) -> BackendRegistry:
    """Registry with the fixture-backed Apple Mail entry plus ``entries``."""
    return BackendRegistry(entry_points=[apple_mail_entry(fixture), *entries])


class CliTestCase(unittest.TestCase):
    """In-process ``cli.main`` over the synthetic store and an injected registry."""

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(cli_mod.close_logging_handlers)

    def run_cli(
        self,
        argv,
        *,
        home=_DEFAULT,
        entries=None,
        registry: BackendRegistry | None = None,
    ):
        if home is _DEFAULT:
            home = self.fx.home
        if registry is None:
            points = [apple_mail_entry(self.fx)] if entries is None else list(entries)
            registry = BackendRegistry(entry_points=points)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_mod.main(argv, home=home)
        return code, stdout.getvalue(), stderr.getvalue()

    def json_object(self, stdout: str) -> dict:
        self.assertTrue(stdout.endswith("}\n"), f"expected one JSON object + LF: {stdout!r}")
        parsed = json.loads(stdout)
        self.assertEqual(
            stdout,
            json.dumps(parsed, ensure_ascii=False, indent=2) + "\n",
            "JSON object must be formatted (2-space indent)",
        )
        return parsed

    def assert_error(
        self,
        code: int,
        command_result,
        expected_error: str,
        expected_command: str | None = None,
    ) -> dict:
        exit_code, stdout, stderr = command_result
        self.assertEqual(exit_code, code)
        payload = self.json_object(stdout)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], expected_error)
        self.assertNotIn("generated_at", payload)
        if expected_command is not None:
            self.assertEqual(payload["command"], expected_command)
        self.assertIn(expected_error, stderr)
        return payload

    def success_payload(self, payload: dict | None = None) -> dict:
        if payload is None:
            payload = {
                "messages": [],
                "truncated": False,
                "hint": None,
                "scan": {
                    "mode": "metadata",
                    "candidates": 0,
                    "messages_read": 0,
                    "duration_ms": 1,
                },
                "warnings": [],
            }
        return payload


__all__ = [
    "CliTestCase",
    "apple_mail_entry_at",
    "error_message",
    "fixture_registry",
    "spy_entry",
]
