"""Human-readable rendering and account filtering of the ``mailboxes`` payload.

The default ``mailboxes`` output stays JSON; this module adds the grouped plain
text view and resolves one ``--account`` reference against the driver that owns
it, using the same label, email and UUID rules as a ``[scope]`` key.
"""

from __future__ import annotations

from typing import Any, Mapping

from mailquery.config import _resolve_account, accepts_uuid_prefix
from mailquery.errors import MailqueryError, usage_error
from mailquery.uid import driver_unknown, is_valid_driver

MAILBOXES_EPILOG = """\
Examples:
  mailquery mailboxes
  mailquery mailboxes --fields name,url
  mailquery mailboxes --fields total,unread
  mailquery mailboxes --account "apple_mail:iCloud (you@icloud.com)"
  mailquery mailboxes --text --account "outlook:you@example.com"

Notes:
  Each account lists its folders once, and a folder is included when its account
  is declared in ~/.mailquery/config.toml and the folder is INBOX or listed in
  mailbox_list. Every folder shows its path and whether it is included; name, url,
  total and unread are added only when requested with --fields. Counters are
  calculated from the mail store only with --fields total or unread, because the
  mail client's own counters are not reliable.
  --account filters the JSON and the text view to one account; it requires the
  <driver>: prefix and accepts the label, a unique email, a full UUID or a
  prefix of at least eight characters. --text prints a grouped view instead of
  JSON, with a * on every folder included in the current scope.
"""


def filter_mailboxes_payload(
    payload: dict,
    account_ref: str,
    *,
    opened: Mapping[str, Any],
    registry: Any,
) -> dict:
    """Keep only the account addressed by ``account_ref`` in ``payload``.

    ``account_ref`` is ``<driver>:<label | email | uuid | prefix>``; the driver
    is split at the first ``:`` and the prefix is required. The account resolves
    by label, then unique email, then full UUID or a unique prefix of at least
    eight characters. Raises ``E_USAGE`` when the prefix is missing,
    ``E_DRIVER_UNKNOWN`` when the driver is invalid, not installed or not
    opened for this call,
    ``E_CONFIG_ACCOUNT_UNKNOWN`` when no account matches and
    ``E_ACCOUNT_AMBIGUOUS`` when more than one does.
    """
    driver, reference = _split_account_ref(account_ref)
    backend = _driver_backend(driver, opened=opened, registry=registry)
    account = _resolve_account(
        reference,
        list(backend.accounts()),
        opaque=not accepts_uuid_prefix(backend),
    )
    uuid = str(account.get("uuid") or "")
    filtered = dict(payload)
    filtered["accounts"] = [
        entry
        for entry in payload.get("accounts") or ()
        if str(entry.get("uuid") or "") == uuid
    ]
    return filtered


def render_mailboxes_text(payload: dict) -> str:
    """Render grouped plain text: one block per account.

    Every account shows its visible identifier and whether it is declared, then
    each folder path with ``*`` when the folder is included in the scope.
    """
    lines: list[str] = []
    for index, account in enumerate(payload.get("accounts") or ()):
        if index:
            lines.append("")
        identifier = str(account.get("label") or account.get("uuid") or "")
        state = "declared" if account.get("declared") else "not declared"
        lines.append(f"{identifier} ({state})")
        for folder in account.get("mailboxes") or ():
            marker = "*" if folder.get("included") else " "
            lines.append(f"  {marker} {folder.get('path', '')}")
    return "\n".join(lines)


def _split_account_ref(account_ref: str) -> tuple[str, str]:
    """Split ``<driver>:<account>`` at the first ``:`` and validate the driver."""
    if ":" not in account_ref:
        raise usage_error(
            f"account {account_ref!r} is missing the <driver>: prefix",
            'write the account as <driver>:<cuenta>',
            "account argument without a driver prefix",
        )
    driver, _, reference = account_ref.partition(":")
    if not is_valid_driver(driver):
        raise driver_unknown(driver)
    if not reference.strip():
        raise usage_error(
            "empty account identifier",
            "declare the account after the driver prefix as <driver>:<cuenta>",
        )
    return driver, reference


def _driver_backend(
    driver: str, *, opened: Mapping[str, Any], registry: Any
) -> Any:
    """Backend opened for ``driver``; an invalid or unopened driver is ``E_DRIVER_UNKNOWN``."""
    if not driver:
        raise driver_unknown(driver)
    if registry is not None and not registry.is_installed(driver):
        raise driver_unknown(driver)
    backend = opened.get(driver)
    if backend is None:
        available = ", ".join(sorted(opened)) or "none"
        raise MailqueryError(
            "E_DRIVER_UNKNOWN",
            f"driver {driver!r} is not loaded for this call",
            "declare an account of that driver in ~/.mailquery/config.toml; "
            f"drivers loaded: {available}",
            "driver not loaded",
        )
    return backend
