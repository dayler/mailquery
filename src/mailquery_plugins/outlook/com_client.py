"""Detection, connection and read-only Windows helpers for classic Outlook.

Client detection runs in this order: pywin32 importable, the
``Outlook.Application\\CurVer`` registry value registered and at least 16.0,
then a running instance obtained with ``GetActiveObject`` only. Outlook is
never launched. The pywin32 cache is confined to ``<tmp_dir>/gen_py``.

The rest of the module provides read-only helpers outside the Outlook object
model: the registry (:class:`WinRegistry`), the drive type
(:func:`get_drive_type`) and the SecurityCenter2 antivirus query
(:class:`WmiSecurityCenter`). Every pywin32, ``winreg`` and ``ctypes`` import
is lazy, so importing this module on any OS never touches them.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from mailquery.plugins import PluginContext, PluginError

from .com_proxy import (
    CO_E_CLASSSTRING,
    MK_E_UNAVAILABLE,
    PROG_ID,
    MIN_MAJOR_VERSION,
    ComCallError,
    ReadOnlyCom,
    Watchdog,
    WATCHDOG,
    call_com,
    client_unsupported,
    dependency_missing,
    outlook_not_running,
)

# Registry roots and the Outlook version value.
HKCR = "HKCR"
HKCU = "HKCU"
HKLM = "HKLM"
CURVER_KEY = r"Outlook.Application\CurVer"

# Outlook Object Model Guard policies. Group Policy values of Outlook 2016+
# (user configuration); the PromptOOM* values apply only with
# AdminSecurityMode = 3 ("use Outlook Security Group Policy").
OOM_POLICY_KEY = r"Software\Policies\Microsoft\Office\16.0\Outlook\Security"
ADMIN_SECURITY_MODE = "AdminSecurityMode"
ADMIN_SECURITY_MODE_GROUP_POLICY = 3
PROMPT_OOM_ADDRESS_INFORMATION = "PromptOOMAddressInformationAccess"
PROMPT_OOM_ADDRESS_BOOK = "PromptOOMAddressBookAccess"
OOM_DENY = 0  # automatically deny
OOM_PROMPT = 1  # prompt user
OOM_APPROVE = 2  # automatically approve (3 = prompt based on computer security)
OOM_SETTING_NAMES = {
    OOM_DENY: "automatically deny",
    OOM_PROMPT: "prompt user",
    OOM_APPROVE: "automatically approve",
}
#: ``AntiVirusProduct.productState`` bit set while real-time protection is on.
ANTIVIRUS_ENABLED_BIT = 0x1000

# GetDriveTypeW results.
DRIVE_UNKNOWN = 0
DRIVE_NO_ROOT_DIR = 1
DRIVE_REMOVABLE = 2
DRIVE_FIXED = 3
DRIVE_REMOTE = 4


def default_gen_path(context: PluginContext | None = None) -> Path:
    """Directory of the pywin32 generated-code cache.

    It lives under the plugin temporary directory when a context is given, else
    under the default application home.
    """
    if context is not None:
        return Path(context.tmp_dir) / "gen_py"
    return Path.home() / ".mailquery" / "tmp" / "gen_py"


def import_pywin32(gen_path: Path) -> Any:
    """Import pywin32 with its cache confined to ``gen_path``; return ``win32com.client``.

    ``win32com.__gen_path__`` (and the ``win32com.gen_py`` package path) are set
    before ``win32com.client`` is imported, so the generated-code cache never
    goes to ``%TEMP%``. Dispatch stays dynamic. Any import failure is a
    dependency-missing plugin error.
    """
    try:
        import win32com
    except ImportError as exc:
        raise dependency_missing() from exc
    target = Path(gen_path)
    target.mkdir(parents=True, exist_ok=True)
    win32com.__gen_path__ = str(target)
    gen_py = sys.modules.get("win32com.gen_py")
    if gen_py is not None and hasattr(gen_py, "__path__"):
        gen_py.__path__ = [str(target)]
    try:
        import pythoncom  # noqa: F401 - initialises COM for this thread
        import pywintypes  # noqa: F401
        import win32com.client
    except ImportError as exc:
        raise dependency_missing() from exc
    return win32com.client


class WinRegistry:
    """Read-only registry access with ``winreg`` (``get_value`` like the fake)."""

    def get_value(self, hive: str, key: str, name: str = "") -> Any:
        try:
            import winreg
        except ImportError as exc:  # not Windows
            raise FileNotFoundError(2, "no Windows registry") from exc
        roots = {
            HKCR: winreg.HKEY_CLASSES_ROOT,
            HKCU: winreg.HKEY_CURRENT_USER,
            HKLM: winreg.HKEY_LOCAL_MACHINE,
        }
        with winreg.OpenKey(roots[hive.upper()], key, 0, winreg.KEY_READ) as handle:
            value, _kind = winreg.QueryValueEx(handle, name)
        return value


def pywin32_gen_path() -> str | None:
    """``win32com.__gen_path__`` if pywin32 is already imported (never imports it)."""
    module = sys.modules.get("win32com")
    value = getattr(module, "__gen_path__", None) if module is not None else None
    return str(value) if value is not None else None


def _policy_dword(registry: Any, name: str) -> int | None:
    try:
        value = registry.get_value(HKCU, OOM_POLICY_KEY, name)
    except OSError:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def oom_policy(registry: Any) -> tuple[str, int] | None:
    """The Outlook security policy that decides programmatic access, or ``None``.

    Read-only. Only with ``AdminSecurityMode = 3`` do the ``PromptOOM*`` values
    apply. ``PromptOOMAddressInformationAccess`` covers what mailquery reads
    (addresses, recipients, bodies, MAPI properties): deny (0) or prompt (1)
    decide, then a deny of ``PromptOOMAddressBookAccess`` (Outlook then denies
    every program), then approve (2). Missing values and 3 ("prompt based on
    computer security") decide nothing.
    """
    if _policy_dword(registry, ADMIN_SECURITY_MODE) != ADMIN_SECURITY_MODE_GROUP_POLICY:
        return None
    information = _policy_dword(registry, PROMPT_OOM_ADDRESS_INFORMATION)
    if information in (OOM_DENY, OOM_PROMPT):
        return PROMPT_OOM_ADDRESS_INFORMATION, int(information)
    if _policy_dword(registry, PROMPT_OOM_ADDRESS_BOOK) == OOM_DENY:
        return PROMPT_OOM_ADDRESS_BOOK, OOM_DENY
    if information == OOM_APPROVE:
        return PROMPT_OOM_ADDRESS_INFORMATION, OOM_APPROVE
    return None


def active_antivirus(products: list[dict[str, Any]]) -> list[str]:
    """Display names of the SecurityCenter2 antivirus products whose protection is on."""
    names = []
    for product in products:
        try:
            state = int(product.get("productState", 0))
        except (TypeError, ValueError):
            continue
        if state & ANTIVIRUS_ENABLED_BIT:
            names.append(str(product.get("displayName") or "unknown"))
    return names


def outlook_major_version(registry: Any) -> int | None:
    """Major version from ``HKCR\\Outlook.Application\\CurVer`` (``None`` if not registered)."""
    try:
        value = registry.get_value(HKCR, CURVER_KEY, "")
    except OSError:
        return None
    if not isinstance(value, str):
        return None
    try:
        return int(value.rsplit(".", 1)[-1])
    except ValueError:
        return None


def check_registration(registry: Any) -> int:
    """Second detection step: registered and >= 16.0, else a client-unsupported error."""
    major = outlook_major_version(registry)
    if major is None:
        raise client_unsupported("classic Outlook is not registered in COM")
    if major < MIN_MAJOR_VERSION:
        raise client_unsupported(
            f"classic Outlook {major}.0 is not supported (16.0 or later is required)"
        )
    return major


def connect(
    *,
    context: PluginContext | None = None,
    outlook_app: Any = None,
    registry: Any = None,
    pywin32: bool | None = None,
    gen_path: Path | None = None,
    watchdog: Watchdog | None = None,
) -> ReadOnlyCom:
    """Detect classic Outlook and return the read-only Application proxy.

    ``outlook_app`` is the connector (``GetActiveObject(prog_id)``); without it,
    pywin32's ``win32com.client`` is imported (cache in ``gen_path``) and used.
    ``pywin32`` fixes the result of the pywin32 check (default: ``True`` with an
    injected connector, else the real import). Never ``Dispatch``/``DispatchEx``
    or ``EnsureDispatch``: Outlook is never launched.
    """
    guard = watchdog if watchdog is not None else WATCHDOG
    if pywin32 is False:
        raise dependency_missing()
    connector = outlook_app
    if connector is None:
        target = Path(gen_path) if gen_path is not None else default_gen_path(context)
        connector = import_pywin32(target)
    check_registration(registry if registry is not None else WinRegistry())
    try:
        application = call_com(guard, lambda: connector.GetActiveObject(PROG_ID))
    except ComCallError as exc:
        if exc.hresult == MK_E_UNAVAILABLE:
            raise outlook_not_running() from exc
        if exc.hresult == CO_E_CLASSSTRING:
            raise client_unsupported("classic Outlook is not registered in COM") from exc
        raise
    if application is None:
        raise outlook_not_running()
    return ReadOnlyCom(application, "Application", guard)


def get_drive_type(root: str) -> int:
    """``GetDriveTypeW`` of a drive root such as ``"Z:\\\\"`` (``DRIVE_REMOTE`` = 4).

    Used to detect network PSTs; a removable disk is local. Outside
    Windows it returns ``DRIVE_UNKNOWN``.
    """
    import ctypes

    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return DRIVE_UNKNOWN
    return int(windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(str(root))))


class WmiSecurityCenter:
    """Read-only WMI query of ``root\\SecurityCenter2`` ``AntiVirusProduct``.

    Same interface as the injected ``security_center`` of the tests:
    :meth:`antivirus_products` returns ``[{"displayName", "productState"}]`` and
    raises ``OSError`` when SecurityCenter2 cannot be queried (e.g. on Windows
    Server). It never talks to Outlook.
    """

    MONIKER = "winmgmts:{impersonationLevel=impersonate}!\\\\.\\root\\SecurityCenter2"
    QUERY = "SELECT displayName, productState FROM AntiVirusProduct"

    def __init__(self, gen_path: Path) -> None:
        self._gen_path = Path(gen_path)

    def antivirus_products(self) -> list[dict[str, Any]]:
        try:
            client = import_pywin32(self._gen_path)
            service = client.GetObject(self.MONIKER)
            products = []
            for product in service.ExecQuery(self.QUERY):
                products.append(
                    {
                        "displayName": str(product.displayName),
                        "productState": int(product.productState),
                    }
                )
            return products
        except PluginError as exc:
            detail = getattr(exc, "detail", "") or str(exc)
            raise OSError(f"SecurityCenter2 unavailable: {detail}") from exc
        except Exception as exc:  # noqa: BLE001 - any COM/WMI failure means "unavailable"
            raise OSError(f"SecurityCenter2 unavailable: {type(exc).__name__}") from exc
