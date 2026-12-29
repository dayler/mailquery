"""Backend registry: entry-point discovery, contract validation and lazy loading.

The registry is the only place that knows how drivers are discovered:

* it discovers the ``mailquery.backends`` entry point group with
  :mod:`importlib.metadata`; there is no static fallback and no
  operating-system filter;
* it lists drivers and their versions from distribution metadata **without
  importing** plugin modules (``--version`` must not import plugins);
* it validates ``driver``, ``plugin_api`` and the capability map (including the
  optional ``execution`` mode) of each driver and detects duplicate names;
  violations are ``E_PLUGIN_INCOMPATIBLE`` (exit 3) and an unknown driver is
  ``E_DRIVER_UNKNOWN`` (exit 2);
* it imports a driver's module only when that one driver is loaded (lazy load):
  the core loads only drivers declared in ``config.toml`` or referenced by a uid;
* before instantiating a driver it invokes ``check_compatibility()`` and maps a
  plugin failure to a structured core error carrying ``code``, ``plugin_code``,
  ``message`` and ``hint``.

The module imports only the standard library and the ``mailquery`` package:
it never imports a backend implementation, the store or the CLI.
"""

from __future__ import annotations

import importlib.metadata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

import mailquery
from mailquery.errors import MailqueryError
from mailquery.plugins import (
    ATTACHMENTS_MODES,
    CAPABILITY_KEYS,
    DRIVER_NAME_PATTERN,
    ENTRY_POINT_GROUP,
    EXECUTION_MODES,
    NATIVE_ORDERS,
    PLUGIN_API,
    READONLY_MODES,
    Capabilities,
    DriverMetadata,
    ExecutionMode,
    PluginContext,
    PluginError,
    map_plugin_error,
)


@dataclass(frozen=True)
class RawDriver:
    """One discovered driver before validation: name, target and distribution metadata."""

    name: str
    value: str
    version: str
    entry_point: Any


def package_version() -> str:
    """Version of the installed ``mailquery`` distribution, or ``__version__`` in development."""
    try:
        return importlib.metadata.version("mailquery")
    except Exception:  # noqa: BLE001 - missing/broken distribution metadata falls back
        return mailquery.__version__


def installed_entry_points() -> tuple[Any, ...]:
    """Entry points of :data:`ENTRY_POINT_GROUP`; empty when metadata is unavailable.

    Module-level seam: tests inject the group here so no ``pip install`` is needed.
    """
    try:
        return tuple(importlib.metadata.entry_points(group=ENTRY_POINT_GROUP))
    except Exception:  # noqa: BLE001 - a broken distribution list must not break --version
        return ()


def _entry_point_version(entry_point: Any) -> str:
    """Distribution version of an entry point, without importing its module."""
    version = getattr(entry_point, "version", None)
    if isinstance(version, str) and version:
        return version
    distribution = getattr(entry_point, "dist", None)
    if distribution is not None:
        try:
            version = distribution.version
        except Exception:  # noqa: BLE001 - a hand-made EntryPoint has no distribution
            version = None
        if isinstance(version, str) and version:
            return version
    return package_version()


def _structured(error: MailqueryError, plugin_code: str | None = None) -> MailqueryError:
    """Attach the optional plugin-owned code so callers can format failure lines."""
    error.plugin_code = plugin_code  # type: ignore[attr-defined]
    return error


def _driver_unknown(driver: str, installed: Sequence[str]) -> MailqueryError:
    names = ", ".join(installed) if installed else "none"
    return _structured(
        MailqueryError(
            "E_DRIVER_UNKNOWN",
            f"unknown driver {driver!r}",
            f"installed drivers: {names}; install the plugin with "
            "`pipx inject mailquery <package>`; driver names must match [a-z0-9_]{1,64}",
            "unknown driver",
        )
    )


def _plugin_incompatible(message: str, hint: str) -> MailqueryError:
    return _structured(
        MailqueryError(
            "E_PLUGIN_INCOMPATIBLE",
            message,
            hint,
            "incompatible plugin",
        )
    )


class BackendRegistry:
    """Discovery, validation and lazy loading of the installed backend drivers."""

    def __init__(
        self,
        *,
        entry_points: Iterable[Any] | None = None,
    ) -> None:
        self._provided_entry_points: tuple[Any, ...] | None = (
            None if entry_points is None else tuple(entry_points)
        )
        self._raw: list[RawDriver] | None = None
        self._loaded: dict[str, Any] = {}

    # -- discovery (never imports a driver) --------------------------------- #

    def entries(self) -> list[RawDriver]:
        """All raw entries discovered in the entry-point group."""
        if self._raw is not None:
            return list(self._raw)
        raw: list[RawDriver] = []
        for entry_point in self._entry_point_objects():
            name = str(getattr(entry_point, "name", ""))
            value = str(getattr(entry_point, "value", ""))
            raw.append(
                RawDriver(
                    name=name,
                    value=value,
                    version=_entry_point_version(entry_point),
                    entry_point=entry_point,
                )
            )
        self._raw = raw
        return list(raw)

    def installed(self) -> list[str]:
        """Sorted driver names of the group (metadata only; no validation, no imports)."""
        return sorted({entry.name for entry in self.entries()})

    def is_installed(self, driver: str) -> bool:
        """Whether ``driver`` is present in the group (no import)."""
        return any(entry.name == driver for entry in self.entries())

    def versions(self) -> list[tuple[str, str]]:
        """``(driver, version)`` pairs for ``--version``: alphabetical, metadata only."""
        versions: dict[str, str] = {}
        for entry in self.entries():
            versions.setdefault(entry.name, entry.version)
        return sorted(versions.items())

    # -- validation and loading --------------------------------------------- #

    def declared(self, drivers: Iterable[str]) -> list[DriverMetadata]:
        """Validated metadata of the given drivers, in the requested order."""
        return [self.info(driver) for driver in drivers]

    def info(self, driver: str) -> DriverMetadata:
        """Validated metadata of one driver; loads only that plugin module, once."""
        candidates = [entry for entry in self.entries() if entry.name == driver]
        if not candidates:
            raise _driver_unknown(driver, self.installed())
        self._validate_driver_name(driver)
        if len(candidates) > 1:
            raise _plugin_incompatible(
                f"duplicate driver {driver!r}: {len(candidates)} entry points declare it",
                "each driver name must be unique; uninstall the duplicated plugin",
            )
        entry = candidates[0]
        plugin = self._load_raw(entry)
        return self._plugin_metadata(entry, plugin)

    def load(self, driver: str) -> Any:
        """Import the driver object (class or factory) of one driver only."""
        self.info(driver)
        return self._loaded[driver]

    def open(self, driver: str, *, context: PluginContext | None = None) -> Any:
        """Load, validate and instantiate one declared driver.

        The entry point target is a class or a factory and must expose
        ``check_compatibility()``, which runs before instantiation. A
        :class:`~mailquery.plugins.PluginError` raised while importing, checking
        compatibility or starting is mapped to a structured core error carrying
        ``code``, ``plugin_code``, ``message`` and ``hint``. An entry point that
        already returns a backend instance is used as is; a constructor failure
        is ``E_PLUGIN_INCOMPATIBLE`` (exit 3): the driver was declared but could
        not start, and the command must fail without partial results.
        """
        loaded = self.load(driver)
        self._check_compatibility(driver, loaded)
        if not isinstance(loaded, type) and hasattr(loaded, "query"):
            return loaded
        try:
            if context is not None:
                return loaded(context)
            return loaded()
        except PluginError as exc:
            raise map_plugin_error(exc, driver=driver, attachments=False) from exc
        except MailqueryError:
            raise
        except Exception as exc:  # noqa: BLE001 - the driver could not start
            raise _plugin_incompatible(
                f"driver {driver!r} failed to start: {type(exc).__name__}",
                "reinstall or upgrade the plugin and run `mailquery doctor`",
            ) from exc

    def open_drivers(
        self,
        drivers: Iterable[str],
        *,
        context: PluginContext | None = None,
    ) -> dict[str, Any]:
        """Load and instantiate the given declared drivers, in the requested order."""
        opened: dict[str, Any] = {}
        for driver in drivers:
            name = str(driver)
            opened[name] = self.open(name, context=context)
        return opened

    # -- internals ---------------------------------------------------------- #

    def _entry_point_objects(self) -> tuple[Any, ...]:
        if self._provided_entry_points is not None:
            return self._provided_entry_points
        return installed_entry_points()

    @staticmethod
    def _validate_driver_name(driver: str) -> None:
        if DRIVER_NAME_PATTERN.fullmatch(driver) is None:
            raise _plugin_incompatible(
                f"invalid driver name {driver!r}: expected [a-z0-9_]{{1,64}}",
                "driver must match [a-z0-9_]{1,64}; it also names <driver>.toml, "
                "logs/<driver>.log and tmp/plugin-<driver>/",
            )

    def _load_raw(self, entry: RawDriver) -> Any:
        if entry.name in self._loaded:
            return self._loaded[entry.name]
        try:
            loaded = entry.entry_point.load()
        except PluginError as exc:
            raise map_plugin_error(exc, driver=entry.name, attachments=False) from exc
        except MailqueryError:
            raise
        except ImportError as exc:
            raise _plugin_incompatible(
                f"driver {entry.name!r} cannot be imported: {exc}",
                "a dependency of the plugin is missing; reinstall or upgrade the plugin",
            ) from exc
        except Exception as exc:  # noqa: BLE001 - any import-time failure is a plugin failure
            raise _plugin_incompatible(
                f"driver {entry.name!r} failed to import: {type(exc).__name__}: {exc}",
                "reinstall or upgrade the plugin and run `mailquery doctor`",
            ) from exc
        self._loaded[entry.name] = loaded
        return loaded

    def _check_compatibility(self, driver: str, loaded: Any) -> None:
        """Invoke the driver compatibility hook before instantiation."""
        check = getattr(loaded, "check_compatibility", None)
        if not callable(check):
            raise _plugin_incompatible(
                f"driver {driver!r} does not implement check_compatibility()",
                "implement @classmethod check_compatibility(cls) and declare plugin_api = 1",
            )
        try:
            check()
        except PluginError as exc:
            raise map_plugin_error(exc, driver=driver, attachments=False) from exc
        except MailqueryError:
            raise
        except Exception as exc:  # noqa: BLE001 - the hook must not break the registry
            raise _plugin_incompatible(
                f"driver {driver!r} failed compatibility check: {type(exc).__name__}",
                "reinstall or upgrade the plugin and run `mailquery doctor`",
            ) from exc

    def _plugin_metadata(self, entry: RawDriver, plugin: Any) -> DriverMetadata:
        declared_driver = getattr(plugin, "driver", None)
        if declared_driver != entry.name:
            raise _plugin_incompatible(
                f"driver {entry.name!r} declares driver={declared_driver!r}",
                f"the entry point name and the declared driver must both be {entry.name!r}",
            )
        plugin_api = getattr(plugin, "plugin_api", None)
        if not (isinstance(plugin_api, int) and not isinstance(plugin_api, bool)):
            raise _plugin_incompatible(
                f"driver {entry.name!r} declares no valid plugin_api ({plugin_api!r})",
                f"expected 1, found {plugin_api!r}; update or reinstall the plugin",
            )
        if plugin_api != PLUGIN_API:
            raise _plugin_incompatible(
                f"driver {entry.name!r} declares plugin_api={plugin_api!r}; "
                f"this mailquery implements plugin_api={PLUGIN_API}",
                f"expected 1, found {plugin_api!r}; update or reinstall the plugin",
            )
        capabilities = _validated_capabilities(entry.name, getattr(plugin, "capabilities", None))
        return DriverMetadata(
            driver=entry.name,
            plugin_api=PLUGIN_API,
            version=entry.version,
            capabilities=capabilities,
        )


def _validated_execution(
    driver: str, capabilities: Mapping[str, Any]
) -> ExecutionMode | None:
    """Validate the optional ``execution`` capability against its closed set."""
    if "execution" not in capabilities:
        return None
    execution = capabilities["execution"]
    if not isinstance(execution, str) or execution not in EXECUTION_MODES:
        raise _plugin_incompatible(
            f"driver {driver!r} declares invalid capability execution={execution!r}",
            "execution must be 'worker_thread' or 'direct'",
        )
    return cast(ExecutionMode, execution)


def _validated_capabilities(driver: str, capabilities: Any) -> Capabilities:
    """Validate the capability map of one driver, including the optional execution mode."""
    hint = (
        "declare network, readonly, body_local, attachments and native_order, "
        "and optionally execution, with the values of the API 1 contract"
    )
    if not isinstance(capabilities, Mapping):
        raise _plugin_incompatible(
            f"driver {driver!r} declares no capability map", hint
        )
    missing = [key for key in CAPABILITY_KEYS if key not in capabilities]
    if missing:
        raise _plugin_incompatible(
            f"driver {driver!r} is missing capability {missing[0]!r}", hint
        )
    allowed = (*CAPABILITY_KEYS, "execution", "accepts_uuid_prefix")
    unknown = [key for key in capabilities if key not in allowed]
    if unknown:
        raise _plugin_incompatible(
            f"driver {driver!r} declares unknown capability {unknown[0]!r}", hint
        )
    network = capabilities["network"]
    body_local = capabilities["body_local"]
    if not isinstance(network, bool):
        raise _plugin_incompatible(
            f"driver {driver!r} declares invalid capability network={network!r}",
            "network must be a boolean",
        )
    if not isinstance(body_local, bool):
        raise _plugin_incompatible(
            f"driver {driver!r} declares invalid capability body_local={body_local!r}",
            "body_local must be a boolean",
        )
    readonly = capabilities["readonly"]
    if not isinstance(readonly, str) or readonly not in READONLY_MODES:
        raise _plugin_incompatible(
            f"driver {driver!r} declares invalid capability readonly={readonly!r}",
            "readonly must be 'structural' or 'promise'",
        )
    attachments = capabilities["attachments"]
    if not isinstance(attachments, str) or attachments not in ATTACHMENTS_MODES:
        raise _plugin_incompatible(
            f"driver {driver!r} declares invalid capability attachments={attachments!r}",
            "attachments must be 'local', 'remote' or 'none'",
        )
    native_order = capabilities["native_order"]
    if not isinstance(native_order, str) or native_order not in NATIVE_ORDERS:
        raise _plugin_incompatible(
            f"driver {driver!r} declares invalid capability native_order={native_order!r}",
            "native_order must be 'numeric' or 'text'",
        )
    if attachments == "remote" and not network:
        raise _plugin_incompatible(
            f"driver {driver!r} declares attachments='remote' without network=true",
            "attachments='remote' requires network=true",
        )
    if body_local is False and not network:
        raise _plugin_incompatible(
            f"driver {driver!r} declares body_local=false without network=true",
            "body_local=false requires network=true",
        )
    execution_mode = _validated_execution(driver, capabilities)
    result = Capabilities(
        network=network,
        readonly=readonly,
        body_local=body_local,
        attachments=attachments,
        native_order=native_order,
    )
    if execution_mode is not None:
        result["execution"] = execution_mode
    if "accepts_uuid_prefix" in capabilities:
        accepts = capabilities["accepts_uuid_prefix"]
        if not isinstance(accepts, bool):
            raise _plugin_incompatible(
                f"driver {driver!r} declares invalid capability accepts_uuid_prefix={accepts!r}",
                "accepts_uuid_prefix must be a boolean",
            )
        result["accepts_uuid_prefix"] = accepts
    return result


__all__ = [
    "BackendRegistry",
    "ENTRY_POINT_GROUP",
    "RawDriver",
    "installed_entry_points",
    "package_version",
]
