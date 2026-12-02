"""Pure filter and matching helpers shared by the ``search`` command.

Every helper here is free of driver and store state: it works only with the
values of :class:`mailquery.search.Filters`, the text of a message and the
flags that force reading message content. ``mailquery.search`` imports and
re-exports them, so the public names stay available from that module.
"""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING, Iterable, Sequence

from mailquery import output
from mailquery.errors import MailqueryError

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery.search import Filters

_WILDCARD_SPLIT = re.compile(r"([*?])")


def _fold(text: str) -> str:
    """Normalize text for accent- and case-insensitive matching."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return without_marks.casefold()


def wildcard_to_regex(pattern: str) -> str:
    """Translate ``*``/``?`` wildcards into a case-insensitive regex string.

    Everything that is not a wildcard is escaped with :func:`re.escape`, so the
    result can be fed to :func:`re.search` (with ``re.IGNORECASE``) without any
    further quoting. Without wildcards the result is a plain escaped substring.
    """
    pieces: list[str] = []
    for chunk in _WILDCARD_SPLIT.split("" if pattern is None else str(pattern)):
        if chunk == "*":
            pieces.append(".*")
        elif chunk == "?":
            pieces.append(".")
        elif chunk:
            pieces.append(re.escape(chunk))
    return "".join(pieces)


def matches(pattern: str, text: str) -> bool:
    """Case-insensitive wildcard/substring match against untrusted text.

    ``*`` matches any sequence and ``?`` any single character; a pattern
    without wildcards is a plain substring. Both sides lose terminal escapes and
    invisible characters before matching and are Unicode-normalized (NFKD,
    combining marks removed, casefolded), so accented and unaccented spellings
    of the same word match each other and an invisible character no longer
    hides a match.
    """
    if pattern is None:
        return True
    raw_pattern = output.sanitize_text(str(pattern))
    if not raw_pattern:
        return True
    expression = wildcard_to_regex(_fold(raw_pattern))
    haystack = output.sanitize_text("" if text is None else str(text))
    return re.search(expression, _fold(haystack), re.IGNORECASE) is not None


def _filter_terms(values: Iterable[str], *, split: bool = False) -> tuple[str, ...]:
    """Turn filter values into comparable terms.

    Every value loses terminal escapes and invisible characters before it is
    used as a pattern, so a value copied from the output matches the message
    whose raw text carries those characters, and an empty value contributes
    no term. With ``split`` (``--subject`` and ``--not-subject``) each value
    is split on whitespace into AND terms, with or without wildcards. Without
    it (``--text``, ``--text-any``, ``--from``, ``--to``, ``--cc`` and
    ``--not-from``) the whole value is one pattern. Whether repeated values are
    ANDed or ORed is decided by the caller.
    """
    terms: list[str] = []
    for value in values or ():
        if value is None:
            continue
        text = output.sanitize_text(str(value)).strip()
        if not text:
            continue
        if split:
            terms.extend(part for part in text.split() if part)
        else:
            terms.append(text)
    return tuple(terms)


def _matches_all_terms(terms: Sequence[str], text: str) -> bool:
    return all(matches(term, text) for term in terms)


def _matches_any_term(terms: Sequence[str], text: str) -> bool:
    return any(matches(term, text) for term in terms)


def _not_subject_groups(values: Iterable[str]) -> tuple[tuple[str, ...], ...]:
    """AND terms of every ``--not-subject`` value, each value kept apart.

    A repeated value adds its own group, so a row is dropped when it matches
    every term of any group. A value without terms contributes no group.
    """
    groups: list[tuple[str, ...]] = []
    for value in values or ():
        terms = _filter_terms((value,), split=True)
        if terms:
            groups.append(terms)
    return tuple(groups)


def _content_flags(filters: "Filters", opens_recipients: bool) -> tuple[str, ...]:
    """Flags that force reading message content: ``--text``, ``--text-any``, and
    ``--to``/``--cc`` where the recipients are read from each item."""
    flags: list[str] = []
    if _filter_terms(filters.text):
        flags.append("--text")
    if _filter_terms(filters.text_any):
        flags.append("--text-any")
    if opens_recipients:
        if _filter_terms(filters.to):
            flags.append("--to")
        if _filter_terms(filters.cc):
            flags.append("--cc")
    return tuple(flags)


def _flag_names(flags: Sequence[str]) -> str:
    if len(flags) == 1:
        return flags[0]
    return ", ".join(flags[:-1]) + " and " + flags[-1]


def _scan_too_large(
    content_flags: Sequence[str], candidates: int, max_scan: int, opens_recipients: bool
) -> MailqueryError:
    """``E_SCAN_TOO_LARGE`` naming every active content flag; the hint lists only
    the filters that narrow."""
    if opens_recipients:
        hint = (
            "narrow the query with --since, --until, --from or --subject, or "
            "raise [search].max_scan (maximum 50000)"
        )
    else:
        hint = (
            "narrow the query with --since, --until, --from, --to, --cc or "
            "--subject, or raise [search].max_scan (maximum 50000)"
        )
    return MailqueryError(
        "E_SCAN_TOO_LARGE",
        f"{_flag_names(content_flags)} would read {candidates} messages, above the "
        f"configured maximum of {max_scan}",
        hint,
    )
