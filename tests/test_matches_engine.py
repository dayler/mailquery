"""Tests for ``mailquery.matches``: match localization and context windows.

Covers UT-SR-26 (match context engine, RF-98, AC-135, AC-136, AC-137):
wildcards and non-greedy matching, NFKD/``casefold`` index mapping, ``hits``,
the one-line context window, ``in: "body" | "quoted"`` aligned with
``strip_quoted_text``, URL display modes and window edges, and the snippet
helpers that ``output`` re-exports.
"""

from __future__ import annotations

import unittest

from mailquery import matches, output


class MatchEngineTests(unittest.TestCase):
    """UT-SR-26: match objects, windows and quote classification."""

    def build(self, patterns, body, **options):
        """Build the matches of ``body`` with the given options."""
        options.setdefault("subject", "")
        options.setdefault("reply_evidence", False)
        segments = options.pop("segments", None)
        return matches.build_matches(patterns, body, segments, **options)

    def test_ut_sr_26_01_simple_match_has_exact_key_order(self) -> None:
        """UT-SR-26.01: a simple match and the key order of its object."""
        body = "Please log\u200bin now"
        entries, windows = self.build(("log\u200bin",), body)
        self.assertEqual(len(entries), 1)
        self.assertEqual(list(entries[0]), ["pattern", "in", "text", "hits"])
        self.assertEqual(entries[0]["pattern"], "login")
        self.assertEqual(entries[0]["in"], "body")
        self.assertEqual(entries[0]["text"], "Please login now")
        self.assertEqual(entries[0]["hits"], 1)
        self.assertEqual(windows, ["Please login now"])

    def test_ut_sr_26_02_wrapping_wildcards_center_the_window(self) -> None:
        """UT-SR-26.02: ``*...*`` centres the window on the match, not the line."""
        body = (
            "filler " * 20
            + "Administrative portal: https://admin.webcasts.com/admin/ Username: asalazar"
            + " tail" * 30
        )
        entries, _ = self.build(("*admin.webcasts.com*",), body)
        text = entries[0]["text"]
        self.assertEqual(entries[0]["hits"], 1)
        self.assertIn("portal: hxxps://admin.webcasts.com/admin/", text)
        self.assertTrue(text.startswith(matches.ELLIPSIS))
        self.assertLess(len(text), 260)
        self.assertLess(abs(text.index("admin.webcasts.com") - 75), 8)

    def test_ut_sr_26_03_internal_wildcards_are_non_greedy(self) -> None:
        """UT-SR-26.03: internal ``*`` and ``?`` and the exact non-overlapping hits."""
        self.assertEqual(matches.wildcard_to_regex("portal*webcasts"), "portal.*webcasts")
        self.assertEqual(matches.match_regex("portal*webcasts"), "portal.*?webcasts")
        self.assertEqual(matches.match_regex("a?b"), "a.b")
        body = "portal one webcasts, portal two webcasts"
        entries, _ = self.build(("portal*webcasts",), body)
        self.assertEqual(entries[0]["hits"], 2)
        self.assertEqual(entries[0]["text"], body)
        single, _ = self.build(("portal?webcasts",), "portalXwebcasts")
        self.assertEqual(single[0]["hits"], 1)
        self.assertEqual(single[0]["text"], "portalXwebcasts")

    def test_ut_sr_26_04_folded_indexes_map_back_to_the_original_text(self) -> None:
        """UT-SR-26.04: accents, combining marks and NFKD/casefold expansions."""
        body = "Antes: Cafe\u0301 y Straße, luego ﬁnal."
        entries, windows = self.build(("café", "strasse", "final"), body)
        self.assertEqual([entry["pattern"] for entry in entries], ["café", "strasse", "final"])
        self.assertEqual([entry["hits"] for entry in entries], [1, 1, 1])
        self.assertIn("Cafe\u0301", entries[0]["text"])
        self.assertIn("Straße", entries[1]["text"])
        self.assertIn("ﬁnal", entries[2]["text"])
        self.assertEqual(windows, [body, body, body])

    def test_ut_sr_26_05_window_is_one_line_with_ellipsis_only_when_cut(self) -> None:
        """UT-SR-26.05: ~80/~120 window, one line, word bounds, marked ends."""
        body = "A" * 70 + " " + "B" * 70 + " NEEDLE " + "tail " * 30
        text = self.build(("NEEDLE",), body)[0][0]["text"]
        self.assertTrue(text.startswith(matches.ELLIPSIS + "B"))
        self.assertTrue(text.endswith(matches.ELLIPSIS))
        self.assertNotIn("\n", text)
        position = text.index("NEEDLE")
        self.assertLessEqual(position - 1, matches.MATCH_BEFORE)
        self.assertLessEqual(len(text) - position - len("NEEDLE") - 1, matches.MATCH_AFTER)
        short = self.build(("match",), "short match here")[0][0]["text"]
        self.assertEqual(short, "short match here")
        head = self.build(("match",), "match " + "tail " * 40)[0][0]["text"]
        self.assertTrue(head.startswith("match"))
        self.assertTrue(head.endswith(matches.ELLIPSIS))
        tail = self.build(("match",), "word " * 30 + "match")[0][0]["text"]
        self.assertTrue(tail.startswith(matches.ELLIPSIS))
        self.assertTrue(tail.endswith("match"))

    def test_ut_sr_26_06_several_patterns_keep_their_order_and_window(self) -> None:
        """UT-SR-26.06: every pattern keeps its place, window and hit count."""
        body = "first alpha " + "x " * 100 + "middle beta " + "y " * 100 + "end alpha"
        entries, _ = self.build(("beta", "alpha"), body)
        self.assertEqual([entry["pattern"] for entry in entries], ["beta", "alpha"])
        self.assertEqual(entries[0]["hits"], 1)
        self.assertEqual(entries[1]["hits"], 2)
        self.assertIn("middle beta", entries[0]["text"])
        self.assertIn("first alpha", entries[1]["text"])
        self.assertNotEqual(entries[0]["text"], entries[1]["text"])

    def test_ut_sr_26_07_wildcard_only_pattern_is_deterministic(self) -> None:
        """UT-SR-26.07: ``*`` and ``**`` give one hit at the start without looping."""
        entries, _ = self.build(("*", "**"), "only body")
        self.assertEqual(len(entries), 2)
        for entry in entries:
            self.assertEqual(entry["hits"], 1)
            self.assertEqual(entry["in"], "body")
            self.assertEqual(entry["text"], "only body")

    def test_ut_sr_26_08_invisible_characters_in_text_and_pattern(self) -> None:
        """UT-SR-26.08: A2 removes invisible characters before locating a match."""
        body = "log\u200bin now \x1b[31mred\x1b[0m"
        entries, _ = self.build(("lo\u200bgin",), body)
        self.assertEqual(entries[0]["pattern"], "login")
        self.assertEqual(entries[0]["hits"], 1)
        self.assertEqual(entries[0]["text"], "login now red")
        escaped, _ = self.build(("\x1b[31mlogin\x1b[0m",), body)
        self.assertEqual(escaped[0]["pattern"], "login")
        self.assertEqual(escaped[0]["text"], "login now red")

    def test_ut_sr_26_09_match_inside_an_omitted_quote_is_quoted(self) -> None:
        """UT-SR-26.09: the first match in quoted history classifies as quoted."""
        body = "My answer.\n> quoted portal text"
        segments = output.plain_text_quotes(body)
        entries, _ = self.build(
            ("portal",), body, segments=segments, reply_evidence=True, subject="RE: hello"
        )
        self.assertEqual(entries[0]["in"], "quoted")
        self.assertEqual(entries[0]["hits"], 1)
        self.assertIn("quoted portal text", entries[0]["text"])

    def test_ut_sr_26_10_first_match_in_own_text_is_body(self) -> None:
        """UT-SR-26.10: own text wins even when the pattern repeats in a quote."""
        body = "portal access here\n> portal again"
        segments = output.plain_text_quotes(body)
        entries, _ = self.build(("portal",), body, segments=segments, reply_evidence=True)
        self.assertEqual(entries[0]["in"], "body")
        self.assertEqual(entries[0]["hits"], 2)
        self.assertTrue(entries[0]["text"].startswith("portal access here"))

    def test_ut_sr_26_11_forwarded_message_keeps_its_body(self) -> None:
        """UT-SR-26.11: forward prefixes and forward marks keep the whole body."""
        body = "Here you go.\n> quoted portal"
        by_prefix, _ = self.build(
            ("portal",),
            body,
            segments=output.plain_text_quotes(body),
            reply_evidence=True,
            subject="FW: portal news",
        )
        self.assertEqual(by_prefix[0]["in"], "body")
        self.assertIn("quoted portal", by_prefix[0]["text"])
        marked = (
            output.QuoteSegment("---------- Forwarded message ---------\n", "own", True),
            output.QuoteSegment("quoted portal text", "wrap"),
        )
        by_mark, _ = self.build(
            ("portal",),
            "---------- Forwarded message ---------\nquoted portal text",
            segments=marked,
            reply_evidence=True,
        )
        self.assertEqual(by_mark[0]["in"], "body")

    def test_ut_sr_26_12_external_plain_text_body_is_read_with_plain_quotes(self) -> None:
        """UT-SR-26.12: an external driver body derives its plain-text segments."""
        body = "Report body portal\n> quoted portal line"
        entries, _ = self.build(
            ("portal",), body, internal=False, reply_evidence=True, subject="RE: report"
        )
        self.assertEqual(entries[0]["in"], "body")
        self.assertEqual(entries[0]["hits"], 2)
        quoted_only, _ = self.build(
            ("portal",), "ok\n> portal quoted", internal=False, reply_evidence=True
        )
        self.assertEqual(quoted_only[0]["in"], "quoted")

    def test_ut_sr_26_13_url_modes_apply_to_the_window_and_raw_is_returned(self) -> None:
        """UT-SR-26.13: the URL mode renders ``text``; raw windows stay untouched."""
        body = "See https://admin.webcasts.com/admin/ now"
        neutralized, windows = self.build(("webcasts",), body)
        self.assertIn("hxxps://admin.webcasts.com/admin/", neutralized[0]["text"])
        self.assertIn("https://admin.webcasts.com/admin/", windows[0])
        self.assertNotIn("hxxp", windows[0])
        kept, _ = self.build(("webcasts",), body, url_mode="keep")
        self.assertIn("https://admin.webcasts.com/admin/", kept[0]["text"])
        stripped, _ = self.build(("webcasts",), body, url_mode="strip")
        self.assertIn(output.URL_OMITTED, stripped[0]["text"])
        self.assertNotIn("https://", stripped[0]["text"])

    def test_ut_sr_26_14_url_is_not_split_at_the_window_edges(self) -> None:
        """UT-SR-26.14: a URL crossed by the left or right bound stays whole."""
        url = "https://example.com/" + "p" * 100
        left = self.build(("NEEDLE",), url + " NEEDLE", url_mode="keep")[0][0]["text"]
        self.assertIn(url, left)
        self.assertFalse(left.startswith(matches.ELLIPSIS))
        right = self.build(("NEEDLE",), "NEEDLE " + url, url_mode="keep")[0][0]["text"]
        self.assertTrue(right.endswith(url))
        self.assertFalse(right.endswith(matches.ELLIPSIS))

    def test_ut_sr_26_15_snippet_helpers_keep_their_behavior(self) -> None:
        """UT-SR-26.15: the extracted snippet helpers behave as before."""
        segments = (
            output.QuoteSegment("uno ", "own"),
            output.QuoteSegment("cita", "wrap"),
            output.QuoteSegment(" fin", "own"),
        )
        stripped = output.strip_quoted_text(segments, reply_evidence=False, subject="")
        self.assertEqual(stripped.text, "uno [quoted text omitted: 4 chars] fin")
        self.assertEqual(stripped.quoted_chars, 4)
        self.assertIs(output.make_snippet, matches.make_snippet)
        self.assertIs(output.truncate_body, matches.truncate_body)
        self.assertIs(output.quoted_marker, matches.quoted_marker)
        self.assertEqual(output.quoted_marker(30), "[quoted text omitted: 30 chars]")
        self.assertEqual(output.make_snippet("hello\x00 wo\x07rld"), "hello world")
        long_body = "a" * 19_990 + output.quoted_marker(30) + "tail"
        cut, truncated = output.truncate_body(long_body, 20_000)
        self.assertTrue(truncated)
        self.assertEqual(cut, "a" * 19_990)
        snippet = output.make_snippet("x" * 195 + " " + output.quoted_marker(30))
        self.assertLessEqual(len(snippet), 200)
        self.assertTrue(snippet.endswith("\u2026"))
        self.assertNotIn("quoted", snippet)
