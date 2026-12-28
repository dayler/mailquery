"""Plugin entry points and CLI runner for tests over synthetic stores."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from unittest import mock

from mailquery import cli as cli_mod
from mailquery.native_ids import PluginNativeIds
from mailquery.plugins import PLUGIN_API
from mailquery_plugins.apple_mail import AppleMailBackend
from mailquery_plugins.outlook import OutlookBackend
from tests.fakes.plugin import FakeEntryPoint


def apple_mail_entry(fixture) -> FakeEntryPoint:
    """Entry point of the real Apple Mail plugin over the fixture store, run inline."""

    def factory(context):
        backend = AppleMailBackend(
            context, mail_root=fixture.mail_root, accounts_db=fixture.accounts_db
        )
        backend.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
        return backend

    factory.driver, factory.plugin_api = "apple_mail", PLUGIN_API
    factory.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
    factory.native_order = "numeric"
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("apple_mail", plugin=factory, version="3.0.0")


def apple_mail_spy_entry(spy) -> FakeEntryPoint:
    """Declared apple_mail entry whose factory hands back a spy instance."""

    def factory(context):
        return spy

    factory.driver, factory.plugin_api = "apple_mail", PLUGIN_API
    factory.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
    factory.native_order = "numeric"
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("apple_mail", plugin=factory, version="3.0.0")


def outlook_entry(home: Path, fake) -> FakeEntryPoint:
    """Entry point of the real Outlook plugin over the in-memory fake."""

    def factory(context):
        return OutlookBackend(
            context,
            outlook_app=fake,
            registry=fake.registry,
            security_center=fake.security_center,
            pywin32=True,
            tmp_root=home / "tmp",
        )

    factory.driver, factory.plugin_api = "outlook", PLUGIN_API
    factory.capabilities = dict(OutlookBackend.capabilities)
    factory.native_order = "text"
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("outlook", plugin=factory, version="3.0.0")


def outlook_seed_uid(home: Path, fake, key: str) -> str:
    """Assign and register the uid part of a fake Outlook item, returning ``outlook:<part>``."""
    ids = PluginNativeIds(home, "outlook")
    try:
        entry_id = fake.item(key).entry_id
        part = ids.assign([entry_id])[entry_id]
        ids.register([entry_id])
        return f"outlook:{part}"
    finally:
        ids.close()


def run_cli(
    home: Path, argv: list[str], *, parse_json: bool = True, registry=None
) -> tuple[int, dict | None, str]:
    """Run ``cli.main`` with an optional registry, capturing stdout and stderr."""
    stdout, stderr = io.StringIO(), io.StringIO()
    patch = (
        mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry)
        if registry is not None
        else contextlib.nullcontext()
    )
    with patch, contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = cli_mod.main(argv, home=home)
    raw = stdout.getvalue()
    payload = json.loads(raw) if (parse_json and raw.strip()) else None
    return code, payload, stderr.getvalue()
