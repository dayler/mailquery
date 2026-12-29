"""Prefixed message ``uid`` format: ``"<driver>:<native_id>"``.

The core owns the format: every emitted
uid is an opaque ``str``; the prefix is split at the **first** ``:`` and only the
``<native_id>`` is handed to the driver. The plugin validates its own part with
``parse_native_id``; this module validates syntax and the installed-driver check.

A value without the ``<driver>:`` prefix is rejected with ``E_USAGE``: no driver
is inferred from the platform.

Everything here is pure and side-effect free: it is safe to call before the
application home exists, before ``config.toml`` is read and before the store is
opened.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Final

from mailquery.errors import MailqueryError

DRIVER_NAME_MAX_LENGTH: Final[int] = 64
NATIVE_ID_MAX_LENGTH: Final[int] = 1024

DRIVER_PATTERN: Final[re.Pattern[str]] = re.compile(r"[a-z0-9_]{1,64}")
NATIVE_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9._=-]{1,1024}")

_STABLE_IDENTIFIER_CHARS: Final[int] = 32

_UID_HINT = (
    "run `mailquery search` to find the uid of a message; every uid has the form "
    "'<driver>:<native_id>'"
)


@dataclass(frozen=True, slots=True)
class ParsedUid:
    """A validated uid split into its driver prefix and native id."""

    driver: str
    native_id: str

    @property
    def uid(self) -> str:
        """The canonical ``"<driver>:<native_id>"`` string."""
        return f"{self.driver}:{self.native_id}"


def is_valid_driver(value: object) -> bool:
    """Whether ``value`` is a valid driver name (``[a-z0-9_]{1,64}``)."""
    return isinstance(value, str) and DRIVER_PATTERN.fullmatch(value) is not None


def is_valid_native_id(value: object) -> bool:
    """Whether ``value`` is a valid native id (charset, no leading dot, no ``..``)."""
    if not isinstance(value, str):
        return False
    if NATIVE_ID_PATTERN.fullmatch(value) is None:
        return False
    return not value.startswith(".") and ".." not in value


def split_uid(text: str) -> tuple[str, str]:
    """Split ``text`` at the first ``:``; a value without a prefix is rejected.

    No format validation beyond the presence of the prefix is performed:
    ``split_uid("a:b:c") == ("a", "b:c")`` and the native part is then rejected
    by :func:`parse_uid` because of the ``:``. A value without ``:`` raises
    ``E_USAGE``.
    """
    if not isinstance(text, str):
        raise _invalid_uid(text, "expected a string")
    if ":" not in text:
        raise _invalid_uid(text, "expected '<driver>:<native_id>'")
    driver, native_id = text.split(":", 1)
    return driver, native_id


def format_uid(driver: object, native_id: object) -> str:
    """Return ``"<driver>:<native_id>"`` after validating both components."""
    if not is_valid_driver(driver):
        raise _invalid_uid(
            f"{driver!r}:{native_id!r}",
            f"invalid driver {driver!r}: expected [a-z0-9_]{{1,{DRIVER_NAME_MAX_LENGTH}}}",
        )
    if not is_valid_native_id(native_id):
        raise _invalid_native_id(native_id)
    return f"{driver}:{native_id}"


def parse_uid(
    text: object,
    *,
    is_installed: Callable[[str], bool] | None = None,
) -> ParsedUid:
    """Validate a user-supplied uid and return its driver and native id.

    ``text`` must be a ``"<driver>:<native_id>"`` string; an unprefixed value
    raises ``E_USAGE``. ``is_installed`` is the registry check
    (``E_DRIVER_UNKNOWN``); omit it for pure syntax validation.
    """
    driver, native_id = split_uid(text)
    if not is_valid_driver(driver):
        raise _invalid_uid(
            text,
            f"invalid driver {driver!r}: expected [a-z0-9_]{{1,{DRIVER_NAME_MAX_LENGTH}}}",
        )
    if not is_valid_native_id(native_id):
        raise _invalid_native_id(native_id, text=text)
    if is_installed is not None and not is_installed(driver):
        raise driver_unknown(driver)
    return ParsedUid(driver=driver, native_id=native_id)


def stable_identifier(uid: str) -> str:
    """Stable 32-hex path identifier: first 32 chars of ``SHA-256(uid UTF-8)``.

    The attachment cache uses it when ``<native_id>`` or the cache path exceeds the file-system
    limits; it is deterministic across platforms.
    """
    if not isinstance(uid, str) or not uid:
        raise _invalid_uid(uid, "expected a non-empty uid string")
    import hashlib

    digest = hashlib.sha256(uid.encode("utf-8")).hexdigest()
    return digest[:_STABLE_IDENTIFIER_CHARS]


def driver_unknown(driver: str) -> MailqueryError:
    """``E_DRIVER_UNKNOWN`` (exit 2): the prefix is not an installed driver."""
    return MailqueryError(
        "E_DRIVER_UNKNOWN",
        f"unknown driver {driver!r}",
        "install the driver plugin with `pipx inject mailquery <package>` and declare "
        "its account in ~/.mailquery/config.toml; driver names must match [a-z0-9_]{1,64}",
        "unknown driver",
    )


def _invalid_uid(value: object, reason: str) -> MailqueryError:
    return MailqueryError(
        "E_USAGE",
        f"invalid uid {value!r}: {reason}",
        _UID_HINT,
        "invalid uid",
    )


def _invalid_native_id(value: object, *, text: object | None = None) -> MailqueryError:
    shown = value if text is None else text
    return MailqueryError(
        "E_USAGE",
        f"invalid uid {shown!r}: expected '<driver>:<native_id>' with a native id "
        "matching [A-Za-z0-9._=-]{1,1024} (no leading dot, no '..', no spaces)",
        _UID_HINT,
        "invalid uid",
    )


__all__ = [
    "DRIVER_NAME_MAX_LENGTH",
    "DRIVER_PATTERN",
    "NATIVE_ID_MAX_LENGTH",
    "NATIVE_ID_PATTERN",
    "ParsedUid",
    "driver_unknown",
    "format_uid",
    "is_valid_driver",
    "is_valid_native_id",
    "parse_uid",
    "split_uid",
    "stable_identifier",
]
