"""Match localization and context windows for body text.

The helpers here fold text while keeping the source index of every folded
character, turn wildcard patterns into non-greedy regular expressions, locate
the first occurrence of a pattern and count its non-overlapping occurrences,
classify that occurrence as own text or quoted text and build the one-line
context window reported for it. The module also holds the snippet helpers that
:mod:`mailquery.output` re-exports.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only
    from mailquery.output import QuoteSegment

#: Splits a wildcard pattern into its literal chunks and its ``*``/``?`` marks.
_WILDCARD_SPLIT = re.compile(r"([*?])")

#: Characters of context taken before the first match of a pattern.
MATCH_BEFORE = 80

#: Characters of context taken after the first match of a pattern.
MATCH_AFTER = 120

#: Mark that replaces the text left out at either end of a window.
ELLIPSIS = "\u2026"

#: Placeholder that replaces each removed quote.
QUOTED_MARKER_TEMPLATE = "[quoted text omitted: {chars} chars]"

#: A placeholder already present in a text.
_QUOTED_MARKER = re.compile(r"\[quoted text omitted: \d+ chars\]")


def _output():
    """Return the ``output`` module, imported on first use.

    The import is deferred because ``output`` re-exports the snippet helpers
    defined here, so either module can be imported first.
    """
    from mailquery import output

    return output


def fold_with_map(text: str) -> tuple[str, list[int]]:
    """Fold text for accent- and case-insensitive matching.

    Returns the folded text and, for every folded character, the index of the
    character it came from. Each character is decomposed with NFKD, its
    combining marks are dropped and the result is casefolded, so one character
    can expand into several (``ß`` becomes ``ss``) or disappear (a bare
    combining mark). A ``None`` value folds to empty text.
    """
    folded: list[str] = []
    origins: list[int] = []
    for index, character in enumerate("" if text is None else str(text)):
        decomposed = unicodedata.normalize("NFKD", character)
        without_marks = "".join(
            piece for piece in decomposed if not unicodedata.combining(piece)
        )
        for piece in without_marks.casefold():
            folded.append(piece)
            origins.append(index)
    return "".join(folded), origins


def fold_text(text: str) -> str:
    """Return the folded form of ``text``, without its source indexes.

    Text is decomposed with NFKD, combining marks are dropped and the result
    is casefolded; ``None`` folds to empty text.
    """
    decomposed = unicodedata.normalize("NFKD", "" if text is None else str(text))
    without_marks = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return without_marks.casefold()


def wildcard_to_regex(pattern: str) -> str:
    """Translate ``*``/``?`` wildcards into a case-insensitive regex string.

    Everything that is not a wildcard is escaped with :func:`re.escape`, so the
    result can be passed to :func:`re.search` without any further quoting.
    ``*`` matches any sequence, greedily, and ``?`` a single character; a
    pattern without wildcards becomes a plain escaped substring.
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


def match_regex(pattern: str) -> str:
    """Return a non-greedy regex that locates a wildcard pattern in a body.

    Leading and trailing ``*`` are dropped, so a wrapping wildcard centres the
    search on the literal text instead of spanning the body; an internal ``*``
    becomes ``.*?`` and ``?`` becomes ``.``. Everything else is escaped. A
    pattern made only of wildcards gives an empty expression.
    """
    core = ("" if pattern is None else str(pattern)).strip("*")
    pieces: list[str] = []
    for chunk in _WILDCARD_SPLIT.split(core):
        if chunk == "*":
            pieces.append(".*?")
        elif chunk == "?":
            pieces.append(".")
        elif chunk:
            pieces.append(re.escape(chunk))
    return "".join(pieces)


def matches(pattern: str, text: str) -> bool:
    """Case-insensitive wildcard/substring match against untrusted text.

    ``*`` matches any sequence and ``?`` any single character; a pattern
    without wildcards is a plain substring. Both sides lose terminal escapes
    and invisible characters before matching and are Unicode-normalized (NFKD,
    combining marks removed, casefolded), so accented and unaccented spellings
    match each other and an invisible character no longer hides a match. A
    missing or empty pattern matches everything.
    """
    if pattern is None:
        return True
    raw_pattern = _output().sanitize_text(str(pattern))
    if not raw_pattern:
        return True
    expression = wildcard_to_regex(fold_text(raw_pattern))
    haystack = _output().sanitize_text("" if text is None else str(text))
    return re.search(expression, fold_text(haystack), re.IGNORECASE) is not None


def quoted_marker(chars: int) -> str:
    """The placeholder of a removed quote of ``chars`` characters."""
    return QUOTED_MARKER_TEMPLATE.format(chars=chars)


def _marker_safe_cut(text: str, limit: int) -> int:
    """Offset where ``text`` can be cut without splitting a placeholder."""
    for match in _QUOTED_MARKER.finditer(text):
        if match.start() < limit < match.end():
            return match.start()
    return limit


def truncate_body(text: str, max_chars: int) -> tuple[str, bool]:
    """Cut a body to ``max_chars`` characters without splitting a placeholder.

    Returns the cut text and whether it was cut. A placeholder that straddles
    the limit is left out as a whole, so the result never ends inside one.
    """
    if len(text) <= max_chars:
        return text, False
    return text[: _marker_safe_cut(text, max_chars)], True


def make_snippet(body_text: str, max_chars: int | None = None) -> str:
    """Return a single-line preview of a body, at most ``max_chars`` long.

    The truncation mark counts towards the limit and a quoted-text placeholder
    is never split: when the limit falls inside one, the preview ends just
    before it. Without a limit the product snippet length applies.
    """
    output = _output()
    limit = output.SNIPPET_CHARS if max_chars is None else max_chars
    text = output.sanitize_text(body_text)
    text = output._MULTI_SPACE.sub(" ", text)
    text = " ".join(line.strip() for line in text.split("\n"))
    text = text.strip()
    if len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    return text[: _marker_safe_cut(text, limit - 1)].rstrip() + ELLIPSIS


def body_snippet(body_text: str, url_mode: str) -> str:
    """One-line snippet of the body text, after rendering its URLs in ``url_mode``."""
    output = _output()
    rendered = output.render_urls(body_text, url_mode) if body_text else ""
    return make_snippet(rendered)


def stripped_body(
    subject: str,
    body: Any,
    *,
    keep_quoted: bool,
    internal: bool,
) -> tuple[str, int]:
    """Body text of one message without its quoted text, and the characters removed.

    ``body`` is a loaded body with ``readable``, ``text``, ``quote_segments``
    and ``reply_evidence``. A native driver reports the segments and the reply
    evidence it found while converting its body; for any other driver the quote
    marks are read from the plain text of the body and only the subject can
    prove a reply.
    """
    output = _output()
    if not body.readable:
        return "", 0
    if internal and body.quote_segments:
        segments = body.quote_segments
        evidence = body.reply_evidence
    else:
        segments = output.plain_text_quotes(body.text)
        evidence = False
    stripped = output.strip_quoted_text(
        segments,
        reply_evidence=evidence,
        subject=subject,
        keep_quoted=keep_quoted,
    )
    return stripped.text, stripped.quoted_chars


def _single_line(text: str) -> str:
    """Collapse newlines and runs of spaces into single spaces and trim."""
    collapsed = _output()._MULTI_SPACE.sub(" ", text)
    return " ".join(line.strip() for line in collapsed.split("\n")).strip()


def _source_index(origins: Sequence[int], index: int, length: int) -> int:
    """Source index of a folded position, or the text length past the end."""
    if 0 <= index < len(origins):
        return origins[index]
    return max(0, min(index, length))


def window_bounds(
    text: str, start: int, end: int, urls: Sequence[tuple[int, int]]
) -> tuple[int, int]:
    """Offsets of the raw window around a match.

    The window starts up to ``MATCH_BEFORE`` characters before the match and
    ends up to ``MATCH_AFTER`` after it. A bound that falls inside a URL moves
    to the nearer URL edge, so the URL stays whole, and the other bounds move
    to the nearest space when one exists, so the window starts and ends at a
    word boundary.
    """
    left = max(0, start - MATCH_BEFORE)
    right = min(len(text), end + MATCH_AFTER)
    for url_start, url_end in urls:
        if url_start < left < url_end:
            left = url_start
        if url_start < right < url_end:
            right = url_end
    if left > 0:
        space = text.find(" ", left, start)
        if space != -1:
            left = space
    if right < len(text):
        space = text.rfind(" ", end, right)
        if space != -1:
            right = space
    return left, right


def context_window(text: str, start: int, end: int) -> str:
    """Return the one-line window around one match of ``text``.

    The window is collapsed to a single line and marked with ``ELLIPSIS`` at
    each end where text was left out; a URL crossed by a bound is kept whole.
    """
    urls = [(match.start, match.end) for match in _output().find_urls(text)]
    left, right = window_bounds(text, start, end, urls)
    window = _single_line(text[left:right])
    prefix = ELLIPSIS if left > 0 else ""
    suffix = ELLIPSIS if right < len(text) else ""
    return prefix + window + suffix


def _match_kind(start: int, regions: Sequence[tuple[int, int]]) -> str:
    """Whether a match starting at ``start`` falls inside an omitted quote."""
    for region_start, region_end in regions:
        if region_start <= start < region_end:
            return "quoted"
    return "body"


def _one_match(
    pattern: Any,
    body: str,
    folded_body: str,
    origins: Sequence[int],
    quote_regions: Sequence[tuple[int, int]],
    url_mode: str,
) -> tuple[dict, str] | None:
    """Build the match object of one pattern and its raw window, or ``None``.

    ``None`` means the pattern is empty after sanitizing or does not occur in
    the body; a pattern made only of wildcards matches at the start with one
    occurrence.
    """
    output = _output()
    if pattern is None:
        return None
    pattern_text = output.sanitize_text(str(pattern))
    if not pattern_text:
        return None
    expression = match_regex(fold_text(pattern_text))
    if not expression:
        start = end = 0
        hits = 1
    else:
        found = re.search(expression, folded_body)
        if found is None:
            return None
        start = _source_index(origins, found.start(), len(body))
        last = _source_index(origins, found.end() - 1, len(body))
        end = min(len(body), last + 1)
        hits = sum(1 for _ in re.finditer(expression, folded_body))
    window = context_window(body, start, end)
    entry = {
        "pattern": pattern_text,
        "in": _match_kind(start, quote_regions),
        "text": output.render_urls(window, url_mode),
        "hits": max(1, hits),
    }
    return entry, window


def build_matches(
    patterns: Sequence[str],
    full_text: str,
    quote_segments: Sequence["QuoteSegment"] | None,
    *,
    reply_evidence: bool,
    subject: str,
    url_mode: str = "neutralize",
    internal: bool = True,
) -> tuple[list[dict], list[str]]:
    """Build the match objects of a delivered row and their raw windows.

    ``full_text`` is the body as it was read and ``quote_segments`` splits it
    by its quote marks; ``internal`` says the body comes from the normalized
    text of a native driver, while an external driver body is plain text and
    its segments are read from it.

    Every pattern gives one object with ``pattern``, ``in``, ``text`` and
    ``hits``, in that order, plus the window before URL rendering, which the
    caller counts link signals over. An empty pattern and one that does not
    occur in the body give no object.
    """
    output = _output()
    raw = "" if full_text is None else str(full_text)
    segments = tuple(quote_segments or ())
    if not internal or not segments:
        segments = output.plain_text_quotes(output.sanitize_text(raw))
    body, quote_regions = output.quoted_spans(
        segments, reply_evidence=reply_evidence, subject=subject
    )
    folded_body, origins = fold_with_map(body)
    objects: list[dict] = []
    windows: list[str] = []
    for pattern in patterns or ():
        item = _one_match(pattern, body, folded_body, origins, quote_regions, url_mode)
        if item is None:
            continue
        entry, window = item
        objects.append(entry)
        windows.append(window)
    return objects, windows
