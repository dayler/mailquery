"""Usage validation of the CLI options that runs before the home exists.

Each helper checks one group of options that argparse cannot decide on its own
and returns the values the command needs. An invalid combination raises
``E_USAGE`` before the config is read and before any store, mail client or
driver is opened.
"""

from __future__ import annotations

import argparse

from typing import Any, Sequence

from mailquery.errors import MailqueryError
from mailquery.search import (
    GROUP_KEYS,
    GROUP_MAX_KEYS,
    GROUP_MAX_LIMIT,
    SEARCH_MAX_LIMIT_BODY,
    SEARCH_MAX_LIMIT_METADATA,
)
from mailquery.search_filters import _filter_terms

#: Grouping keys of ``search --group-by``, in the order its error hint lists them.
_SEARCH_GROUP_KEYS_TEXT = ", ".join(GROUP_KEYS)


def _flat_limit_max(args: argparse.Namespace) -> int:
    """Effective maximum of ``search --limit``: 500 metadata, 200 with a body scan.

    A body scan happens when ``--text`` or ``--text-any`` carries at least one
    effective term, or when ``--fields`` selects ``snippet``, ``body`` or
    ``all``.
    """
    fields = getattr(args, "fields_selection", None) or ()
    if "snippet" in fields or "body" in fields or "all" in fields:
        return SEARCH_MAX_LIMIT_BODY
    terms = _filter_terms(getattr(args, "text", None) or ())
    any_terms = _filter_terms(getattr(args, "text_any", None) or ())
    return SEARCH_MAX_LIMIT_BODY if terms or any_terms else SEARCH_MAX_LIMIT_METADATA


def _grouping_selection(
    args: argparse.Namespace,
) -> tuple[tuple[str, ...], bool]:
    """Validate ``--group-by``, ``--count`` and their ``--limit`` range.

    Returns the grouping keys in the requested order, without duplicates, and
    whether the command only counts messages. Every ``--group-by`` value is
    split on commas, the spaces around each key are stripped and the keys are
    compared case-sensitively. An unknown or empty key, a repeated key, more
    than two keys, ``--count`` combined with another output option and a
    ``--limit`` outside 0 to 50 with ``--group-by`` are ``E_USAGE``. Without
    ``--group-by``, ``--limit`` accepts 1 to 500 when the run reads only
    metadata and 1 to 200 when it scans the body.
    """
    keys: list[str] = []
    for value in getattr(args, "group_by", None) or ():
        for item in str(value).split(","):
            key = item.strip()
            if key not in GROUP_KEYS:
                raise MailqueryError(
                    "E_USAGE",
                    f"unknown key '{key}' in --group-by",
                    f"valid keys: {_SEARCH_GROUP_KEYS_TEXT}; at most two",
                    "invalid --group-by value",
                )
            if key in keys:
                raise MailqueryError(
                    "E_USAGE",
                    f"duplicate key '{key}' in --group-by",
                    f"valid keys: {_SEARCH_GROUP_KEYS_TEXT}; at most two",
                    "invalid --group-by value",
                )
            keys.append(key)
    if len(keys) > GROUP_MAX_KEYS:
        raise MailqueryError(
            "E_USAGE",
            "--group-by accepts at most two keys",
            f"valid keys: {_SEARCH_GROUP_KEYS_TEXT}; at most two",
            "invalid --group-by value",
        )
    only_count = bool(getattr(args, "count", False))
    limit = getattr(args, "limit", None)
    max_bytes = getattr(args, "max_bytes", None)
    if only_count and (
        getattr(args, "fields", None) is not None
        or keys
        or limit is not None
        or max_bytes is not None
    ):
        raise MailqueryError(
            "E_USAGE",
            "--count cannot be combined with --fields, --group-by, --limit or "
            "--max-bytes",
            "use --count alone, or drop it to list the messages",
            "invalid --count combination",
        )
    if keys and limit is not None and not 0 <= int(limit) <= GROUP_MAX_LIMIT:
        raise MailqueryError(
            "E_USAGE",
            f"invalid --limit {int(limit)} with --group-by: expected 0 to 50",
            "use --limit between 0 and 50 messages per group",
            "invalid --limit value",
        )
    if not keys and limit is not None:
        maximum = _flat_limit_max(args)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= maximum:
            raise MailqueryError(
                "E_USAGE",
                f"invalid --limit value: {limit!r} (max {maximum})",
                f"valid range: 1..{maximum}",
                "invalid --limit value",
            )
    return tuple(keys), only_count


def _matches_selection(args: argparse.Namespace) -> bool:
    """Validate ``--matches`` and return whether it is active.

    ``--matches`` requires at least one effective ``--text`` pattern and cannot
    be combined with ``--count``; either violation is ``E_USAGE``.
    """
    if not bool(getattr(args, "matches", False)):
        return False
    if bool(getattr(args, "count", False)):
        raise MailqueryError(
            "E_USAGE",
            "--matches cannot be combined with --count",
            "use --matches alone, or drop --count to list the messages",
            "invalid --matches combination",
        )
    if not _filter_terms(getattr(args, "text", None) or ()):
        raise MailqueryError(
            "E_USAGE",
            "--matches requires at least one --text pattern",
            "add a non-empty --text value, or drop --matches",
            "invalid --matches combination",
        )
    return True


def _parse_include_mailboxes(values: Sequence[str] | None) -> tuple[str, ...]:
    """Split ``--include-mailbox`` values on commas, rejecting empty lists."""
    refs = [
        part.strip()
        for raw in values or ()
        if isinstance(raw, str)
        for part in raw.split(",")
        if part.strip()
    ]
    if values and not refs:
        raise MailqueryError(
            "E_USAGE",
            "--include-mailbox requires at least one mailbox",
            "pass a mailbox name, path or URL, e.g. --include-mailbox Invoices",
        )
    return tuple(refs)


def enforce_include_mailbox_allowed(args: argparse.Namespace, config: Any) -> None:
    """Reject ``--include-mailbox`` before opening any driver when disabled in config."""
    values = getattr(args, "include_mailbox", None)
    if not values:
        return
    _parse_include_mailboxes(values)
    if not getattr(config.search, "allow_include_mailbox", False):
        raise MailqueryError(
            "E_INCLUDE_MAILBOX_DISABLED",
            "--include-mailbox is disabled by [commands.search].allow_include_mailbox",
            "set [commands.search].allow_include_mailbox = true in ~/.mailquery/config.toml "
            "(e.g. mailquery config set commands.search.allow_include_mailbox true) or add "
            "the folder to mailbox_list",
        )
