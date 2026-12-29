"""Outlook plugin and CLI helpers built on the in-memory fake profile."""

from __future__ import annotations

import contextlib
import io
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

import threading
import weakref
from mailquery import cli as cli_mod
from mailquery.backends.registry import BackendRegistry, installed_entry_points
from mailquery.native_ids import PluginNativeIds
from mailquery.plugins import PLUGIN_API, PluginContext
from mailquery_plugins.outlook import OutlookBackend, com_client, com_proxy
from tests.fakes import outlook as fk
from tests.fakes.plugin import FakeEntryPoint
from tests.fixtures.make_fixtures import prefixed_uid


def error_message(payload: dict) -> str:
    """Message text of the first error line of a failure payload."""
    return payload["errors"][0].split("]: ", 1)[-1]


def run_with_backend(home: Path, argv, backend):
    """Run one command rebuilding the backend seams over the core context."""
    seams = overrides_from_backend(backend)
    fake = seams.pop("outlook_app", None)
    registry = registry_for(home, fake, outlook_app=fake, **seams)
    return run_cli(home, list(argv), registry=registry)


def assert_internal(case, action) -> None:
    """Assert that the read-only proxy refused an action as an internal plugin failure."""
    from mailquery.plugins import PluginError

    with case.assertRaises(PluginError) as caught:
        action()
    case.assertEqual(caught.exception.reason, "com_call_failed")
    case.assertTrue(caught.exception.hint.strip())


def uid_text(native_id: str) -> str:
    """Prefixed uid quoted by error messages."""
    return native_id if ":" in native_id else prefixed_uid(native_id, "outlook")


def uid_of_entry(entry_id: str) -> str:
    """Prefixed uid the core emits for an Outlook EntryID."""
    from mailquery.native_ids import short_id

    return prefixed_uid(short_id(entry_id, 10), "outlook")


def toml_key(key: str) -> str:
    return key.replace("\\", "\\\\").replace('"', '\\"')


def scope_toml(*keys: str) -> str:
    return "".join(f'[scope."outlook:{toml_key(key)}"]\n' for key in keys)


def store_excluded(label: str, path: str | None, reason: str) -> str:
    where = f"{label} at {path}" if path else label
    return f"W_STORE_EXCLUDED: {where} is excluded: {reason}"


def matrix_store_warning(excluded) -> str:
    """Grouped W_STORE_EXCLUDED warning of the store matrix profile."""
    from mailquery.warnings import group_warnings

    return group_warnings([
        store_excluded(label, path, reason) for label, path, reason in excluded
    ])[0]


def connection(fake, watchdog=None):
    """Read-only Application proxy over the fake."""
    return com_client.connect(
        outlook_app=fake, registry=fake.registry, pywin32=True, watchdog=watchdog
    )


def context_for(home: Path, **callbacks: Any) -> PluginContext:
    """Plugin context rooted in a temporary application home."""
    return PluginContext(
        home=home,
        tmp_dir=home / "tmp",
        driver="outlook",
        native_ids=PluginNativeIds(home, "outlook"),
        **callbacks,
    )


def outlook_backend(fake, home: Path | None = None, context: PluginContext | None = None, **overrides: Any):
    """OutlookBackend over the fake, isolated in its own temporary home by default."""
    temp = None
    if home is None:
        temp = tempfile.TemporaryDirectory(prefix="mailquery-outlook-")
        home = Path(temp.name) / ".mailquery"
    if context is None:
        context = context_for(home)
    options: dict[str, Any] = {
        "outlook_app": fake,
        "registry": fake.registry,
        "security_center": fake.security_center,
        "pywin32": None,
    }
    options.update(overrides)
    instance = OutlookBackend(context, **options)
    if temp is not None:
        instance._test_tempdir = temp  # type: ignore[attr-defined]
        cleanup = weakref.finalize(instance, temp.cleanup)
        cls_close = type(instance).close
        ref = weakref.ref(instance)

        def _close() -> None:
            try:
                target = ref()
                if target is not None:
                    cls_close(target)
            finally:
                cleanup()

        instance.close = _close  # type: ignore[method-assign]
    return instance


def entry_for(home: Path, fake=None, **overrides: Any) -> FakeEntryPoint:
    """Entry point that rebuilds the Outlook backend over the core's context."""
    options: dict[str, Any] = {}
    if fake is not None:
        options = {
            "outlook_app": fake,
            "registry": fake.registry,
            "security_center": fake.security_center,
            "pywin32": True,
            "tmp_root": home / "tmp",
        }
    options.update(overrides)

    def factory(context):
        return OutlookBackend(context, **options)

    factory.driver, factory.plugin_api = "outlook", PLUGIN_API
    factory.capabilities = dict(OutlookBackend.capabilities)
    factory.native_order = "text"
    factory.check_compatibility = staticmethod(lambda: None)
    return FakeEntryPoint("outlook", plugin=factory, version="3.0.0")


def registry_for(home: Path, fake=None, **overrides: Any) -> BackendRegistry:
    """Backend registry with the Outlook fake plus any installed plugin entry points."""
    entries = [entry_for(home, fake, **overrides)]
    entries.extend(
        entry for entry in installed_entry_points()
        if getattr(entry, "name", "") != "outlook"
    )
    return BackendRegistry(entry_points=entries)


def overrides_from_backend(backend) -> dict[str, Any]:
    """Seams of an already built backend, to rebuild it around the core context."""
    return {
        "outlook_app": backend._outlook_app,
        "registry": backend._registry,
        "security_center": backend._security_center,
        "pywin32": backend._pywin32,
        "gen_path": backend._gen_path_override,
        "tmp_root": backend._tmp_root,
    }


def run_cli(
    home: Path,
    argv: list[str],
    fake=None,
    *,
    registry: BackendRegistry | None = None,
) -> tuple[int, str, str]:
    """Run ``cli.main`` against a temporary home with the Outlook registry injected."""
    active = registry if registry is not None else registry_for(home, fake)
    stdout, stderr = io.StringIO(), io.StringIO()
    with (
        mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: active),
        contextlib.redirect_stdout(stdout),
        contextlib.redirect_stderr(stderr),
    ):
        code = cli_mod.main(list(argv), home=home)
    return code, stdout.getvalue(), stderr.getvalue()


def connect_fake(fake):
    return fake.GetActiveObject("Outlook.Application")


def stores_of_fake(fake) -> dict[str, object]:
    stores = connect_fake(fake).Session.Stores
    return {spec.key: stores.Item(index + 1) for index, spec in enumerate(fake.stores)}


def walk_folders(folder, depth: int = 0):
    out = []
    children = folder.Folders
    for index in range(1, children.Count + 1):
        child = children.Item(index)
        out.append((depth, child))
        out.extend(walk_folders(child, depth + 1))
    return out


def symlinks_available(directory: Path) -> bool:
    import os

    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as probe:
        link = Path(probe) / "link"
        try:
            os.symlink(Path(probe) / "target", link)
        except (OSError, NotImplementedError):
            return False
    return True


class RecordingWatchdog:
    """Factory of a watchdog whose expiry is recorded instead of ending the process."""

    def __init__(self, seconds: float) -> None:
        self.expired: list[float] = []
        self.event = threading.Event()
        self.watchdog = com_proxy.Watchdog(timeout=seconds, on_expire=self._record)

    def _record(self, _watchdog, seconds: float) -> None:
        self.expired.append(seconds)
        self.event.set()


def write_plugin_distribution(root: Path) -> Path:
    plugins = root / "plugins"
    dist_info = plugins / "graph-0.1.0.dist-info"
    dist_info.mkdir(parents=True)
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: graph\nVersion: 0.1.0\n", encoding="utf-8"
    )
    (dist_info / "entry_points.txt").write_text(
        "[mailquery.backends]\ngraph = tests.fakes.plugin:FakePluginBackend\n",
        encoding="utf-8",
    )
    return plugins


def tree_snapshot(directories):
    found = []
    for directory in directories:
        if directory.is_dir():
            for path in directory.rglob("*"):
                if path.is_file():
                    stat = path.stat()
                    found.append((str(path), stat.st_size, stat.st_mtime_ns))
    return sorted(found)
