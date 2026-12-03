"""Tests for ``mailquery.warnings``: costly scans, ordering and grouping.

Covers UT-OUT-05 (RF-99, RF-100, AC-140, AC-142, AC-143).
"""

from __future__ import annotations

import unittest

from mailquery.warnings import (
    COSTLY_SCAN_MIN_DURATION_MS,
    COSTLY_SCAN_MIN_READS,
    assemble_search_warnings,
    costly_scan_warning,
    group_warnings,
    warning_code,
)

COSTLY_SCAN_TEXT = (
    "W_COSTLY_SCAN: read {reads} bodies in {seconds} s; "
    "filter these results or use show UID instead of rescanning"
)


class GroupWarningsTests(unittest.TestCase):
    def test_ut_out_05_01_single_occurrences_are_unchanged(self) -> None:
        warnings = [
            "W_SENDER_AUTH_FAILED: spf=fail in outlook:a1",
            "W_EXTERNAL_LINKS: 4 external link(s) in outlook:b2",
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain in outlook:c3",
        ]
        self.assertEqual(group_warnings(warnings), warnings)

    def test_ut_out_05_02_sender_auth_failures_are_grouped(self) -> None:
        warnings = [
            "W_SENDER_AUTH_FAILED: spf=fail in outlook:a1",
            "W_EXTERNAL_LINKS: 4 external link(s) in outlook:z9",
            "W_SENDER_AUTH_FAILED: dkim=fail in outlook:b2",
            "W_SENDER_AUTH_FAILED: dmarc=fail in outlook:c3",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_SENDER_AUTH_FAILED (3): outlook:a1 (spf=fail), "
                "outlook:b2 (dkim=fail), outlook:c3 (dmarc=fail)",
                "W_EXTERNAL_LINKS: 4 external link(s) in outlook:z9",
            ],
        )

    def test_ut_out_05_03_counted_content_warnings_are_grouped(self) -> None:
        warnings = [
            "W_EXTERNAL_LINKS: 4 external link(s) in outlook:a1",
            "W_SCRIPT_LINK: 1 javascript/vbscript/data link(s) in outlook:b2",
            "W_LONG_URL: 2 URL(s) longer than 2048 characters in outlook:c3",
            "W_NON_ASCII_DOMAIN: 3 domain(s) with non-ASCII characters in outlook:d4",
            "W_HIDDEN_CONTENT: 5 hidden character(s) omitted from the body of outlook:e5",
            "W_EXTERNAL_LINKS: 2 external link(s) in outlook:f6",
            "W_SCRIPT_LINK: 3 javascript/vbscript/data link(s) in outlook:g7",
            "W_LONG_URL: 1 URL(s) longer than 2048 characters in outlook:h8",
            "W_NON_ASCII_DOMAIN: 1 domain(s) with non-ASCII characters in outlook:i9",
            "W_HIDDEN_CONTENT: 2 hidden character(s) omitted from the body of outlook:j10",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_EXTERNAL_LINKS (2): outlook:a1 (4), outlook:f6 (2)",
                "W_SCRIPT_LINK (2): outlook:b2 (1), outlook:g7 (3)",
                "W_LONG_URL (2): outlook:c3 (2), outlook:h8 (1)",
                "W_NON_ASCII_DOMAIN (2): outlook:d4 (3), outlook:i9 (1)",
                "W_HIDDEN_CONTENT (2): outlook:e5 (5), outlook:j10 (2)",
            ],
        )

    def test_ut_out_05_04_uid_only_warnings_are_grouped(self) -> None:
        warnings = [
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain "
            "in outlook:a1",
            "W_HTML_NO_TEXT: HTML body produced no plain text in outlook:b2",
            "W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names "
            "cannot be read because the item could not be read in outlook:c3",
            "W_BODY_NOT_LOCAL: only the headers of uid outlook:d4 are stored "
            "locally; the body is never downloaded",
            "W_EMLX_MISSING: no .emlx file for uid outlook:e5",
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain "
            "in outlook:f6",
            "W_HTML_NO_TEXT: HTML body produced no plain text in outlook:g7",
            "W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names "
            "cannot be read because the item could not be read in outlook:h8",
            "W_BODY_NOT_LOCAL: only the headers of uid outlook:i9 are stored "
            "locally; the body is never downloaded",
            "W_EMLX_MISSING: no .emlx file for uid outlook:j10",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_REPLY_TO_MISMATCH (2): outlook:a1, outlook:f6",
                "W_HTML_NO_TEXT (2): outlook:b2, outlook:g7",
                "W_ATTACHMENTS_UNAVAILABLE (2): outlook:c3, outlook:h8",
                "W_BODY_NOT_LOCAL (2): outlook:d4, outlook:i9",
                "W_EMLX_MISSING (2): outlook:e5, outlook:j10",
            ],
        )

    def test_ut_out_05_05_in_uid_body_failures_use_the_text_before_in(self) -> None:
        warnings = [
            "W_BODY_UNREADABLE: S/MIME encrypted content is not supported in outlook:a1",
            "W_BODY_UNREADABLE: S/MIME signed content is not supported in outlook:b2",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_BODY_UNREADABLE (2): outlook:a1 (S/MIME encrypted content is "
                "not supported), outlook:b2 (S/MIME signed content is not supported)"
            ],
        )

    def test_ut_out_05_05_for_uid_body_failures_drop_the_uid_fragment(self) -> None:
        warnings = [
            "W_BODY_UNREADABLE: the Outlook item for uid outlook:a1 cannot be opened",
            "W_EMLX_CORRUPT: the .emlx for uid outlook:b2 could not be parsed",
            "W_BODY_UNREADABLE: cannot resolve the .emlx path for uid outlook:c3 "
            "(RuntimeError)",
            "W_EMLX_CORRUPT: empty .emlx file in outlook:d4",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_BODY_UNREADABLE (2): outlook:a1 (the Outlook item cannot be "
                "opened), outlook:c3 (cannot resolve the .emlx path (RuntimeError))",
                "W_EMLX_CORRUPT (2): outlook:b2 (the .emlx could not be parsed), "
                "outlook:d4 (empty .emlx file)",
            ],
        )

    def test_ut_out_05_06_grouping_keeps_first_position_and_all_items(self) -> None:
        links = [
            f"W_EXTERNAL_LINKS: {n + 1} external link(s) in outlook:u{n}"
            for n in range(25)
        ]
        warnings = [
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain "
            "in outlook:first"
        ]
        warnings.append(links[0])
        warnings.append("W_SENDER_AUTH_FAILED: spf=fail in outlook:mid")
        warnings.extend(links[1:])
        warnings.append("W_HTML_NO_TEXT: HTML body produced no plain text in outlook:last")
        grouped = group_warnings(warnings)
        self.assertEqual(grouped[0], warnings[0])
        self.assertEqual(
            grouped[1],
            "W_EXTERNAL_LINKS (25): "
            + ", ".join(f"outlook:u{n} ({n + 1})" for n in range(25)),
        )
        self.assertEqual(grouped[2], "W_SENDER_AUTH_FAILED: spf=fail in outlook:mid")
        self.assertEqual(
            grouped[3],
            "W_HTML_NO_TEXT: HTML body produced no plain text in outlook:last",
        )
        self.assertEqual(len(grouped), 4)

    def test_ut_out_05_07_unknown_codes_group_by_their_detail(self) -> None:
        warnings = [
            "W_UNKNOWN: alpha",
            "W_OTHER_THING: x",
            "W_UNKNOWN: beta",
            "W_OTHER_THING: y",
            "W_UNKNOWN: gamma",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_UNKNOWN (3): alpha, beta, gamma",
                "W_OTHER_THING (2): x, y",
            ],
        )

    def test_ut_out_05_07_malformed_details_fall_back_to_their_detail(self) -> None:
        warnings = [
            "W_SENDER_AUTH_FAILED: broken",
            "W_EXTERNAL_LINKS: many links in outlook:a1",
            "W_REPLY_TO_MISMATCH: broken",
            "W_EMLX_MISSING: broken",
            "W_BODY_UNREADABLE: broken",
            "W_ATTACHMENT_ACTIVE_CONTENT: broken",
            "W_STORE_EXCLUDED: broken",
        ]
        warnings.extend(warnings)
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_SENDER_AUTH_FAILED (2): broken, broken",
                "W_EXTERNAL_LINKS (2): many links in outlook:a1, "
                "many links in outlook:a1",
                "W_REPLY_TO_MISMATCH (2): broken, broken",
                "W_EMLX_MISSING (2): broken, broken",
                "W_BODY_UNREADABLE (2): broken, broken",
                "W_ATTACHMENT_ACTIVE_CONTENT (2): broken, broken",
                "W_STORE_EXCLUDED (2): broken, broken",
            ],
        )

    def test_ut_out_05_07_attachment_lookup_skips_unusable_entries(self) -> None:
        warnings = [
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains executable in outlook:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains macro in outlook:a1",
        ]
        attachments = [
            "not-a-mapping",
            {"index": None, "sanitized_name": "ignored.pdf"},
            {"index": 0, "sanitized_name": "real.pdf"},
        ]
        self.assertEqual(
            group_warnings(warnings, attachments=attachments),
            [
                "W_ATTACHMENT_ACTIVE_CONTENT (2): real.pdf (executable), "
                "real.pdf (macro)"
            ],
        )
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_ATTACHMENT_ACTIVE_CONTENT (2): attachment 0 (executable), "
                "attachment 0 (macro)"
            ],
        )

    def test_ut_out_05_07_warning_code_reads_individual_and_grouped_forms(self) -> None:
        self.assertEqual(
            warning_code("W_EXTERNAL_LINKS: 2 external link(s) in outlook:a1"),
            "W_EXTERNAL_LINKS",
        )
        self.assertEqual(
            warning_code("W_EXTERNAL_LINKS (3): outlook:a1 (2), outlook:b2 (4)"),
            "W_EXTERNAL_LINKS",
        )
        self.assertEqual(warning_code("plain text"), "")
        self.assertEqual(warning_code(None), "")

    def test_ut_out_05_08_active_content_uses_sanitized_names(self) -> None:
        attachments = [
            {"index": 0, "sanitized_name": "invoice.pdf"},
            {"index": 1, "sanitized_name": "photo.jpg"},
        ]
        warnings = [
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains executable in outlook:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 1 contains script in outlook:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains macro in outlook:a1",
        ]
        self.assertEqual(
            group_warnings(warnings, attachments=attachments),
            [
                "W_ATTACHMENT_ACTIVE_CONTENT (3): invoice.pdf (executable), "
                "photo.jpg (script), invoice.pdf (macro)"
            ],
        )

    def test_ut_out_05_08_single_active_content_keeps_the_individual_form(self) -> None:
        warning = (
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains executable in outlook:a1"
        )
        attachments = [{"index": 0, "sanitized_name": "invoice.pdf"}]
        self.assertEqual(group_warnings([warning], attachments=attachments), [warning])

    def test_ut_out_05_08_active_content_falls_back_when_index_is_missing(self) -> None:
        attachments = [{"index": 1, "sanitized_name": "photo.jpg"}]
        warnings = [
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 9 contains executable in outlook:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 1 contains script in outlook:a1",
        ]
        self.assertEqual(
            group_warnings(warnings, attachments=attachments),
            [
                "W_ATTACHMENT_ACTIVE_CONTENT (2): attachment 9 (executable), "
                "photo.jpg (script)"
            ],
        )

    def test_ut_out_05_09_store_exclusions_group_store_and_reason(self) -> None:
        warnings = [
            "W_STORE_EXCLUDED: Archive at /mail/one.ost is excluded: store is locked",
            "W_STORE_EXCLUDED: Old is excluded: permission denied",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_STORE_EXCLUDED (2): Archive at /mail/one.ost (store is locked), "
                "Old (permission denied)"
            ],
        )

    def test_ut_out_05_09_costly_scan_thresholds_and_rounding(self) -> None:
        self.assertEqual(
            (COSTLY_SCAN_MIN_READS, COSTLY_SCAN_MIN_DURATION_MS), (150, 3000)
        )
        self.assertIsNone(
            costly_scan_warning(
                {"mode": "text", "messages_read": 149, "duration_ms": 2999}
            )
        )
        self.assertEqual(
            costly_scan_warning(
                {"mode": "text", "messages_read": 150, "duration_ms": 0}
            ),
            COSTLY_SCAN_TEXT.format(reads=150, seconds="0.0"),
        )
        self.assertIsNone(
            costly_scan_warning(
                {"mode": "text", "messages_read": 0, "duration_ms": 2999}
            )
        )
        self.assertEqual(
            costly_scan_warning(
                {"mode": "text", "messages_read": 0, "duration_ms": 3000}
            ),
            COSTLY_SCAN_TEXT.format(reads=0, seconds="3.0"),
        )
        self.assertEqual(
            costly_scan_warning(
                {"mode": "text", "messages_read": 10, "duration_ms": 12884}
            ),
            COSTLY_SCAN_TEXT.format(reads=10, seconds="12.9"),
        )
        self.assertIsNone(
            costly_scan_warning(
                {"mode": "metadata", "messages_read": 999, "duration_ms": 99999}
            )
        )

    def test_ut_out_05_09_assemble_orders_scope_truncated_scan_and_messages(self) -> None:
        assembled = assemble_search_warnings(
            ["W_SCOPE_A: first"],
            {"mode": "text", "messages_read": 200, "duration_ms": 4000},
            truncated_warning="W_RESULTS_TRUNCATED: results truncated",
            message_warnings=["W_EXTERNAL_LINKS: 2 external link(s) in outlook:a1"],
        )
        self.assertEqual(
            assembled,
            [
                "W_SCOPE_A: first",
                "W_RESULTS_TRUNCATED: results truncated",
                COSTLY_SCAN_TEXT.format(reads=200, seconds="4.0"),
                "W_EXTERNAL_LINKS: 2 external link(s) in outlook:a1",
            ],
        )

    def test_ut_out_05_09_assemble_omits_absent_truncation_and_scan(self) -> None:
        assembled = assemble_search_warnings(
            ["W_SCOPE_A: first"],
            {"mode": "metadata", "messages_read": 999, "duration_ms": 99999},
            message_warnings=[
                "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender "
                "domain in outlook:a1"
            ],
        )
        self.assertEqual(
            assembled,
            [
                "W_SCOPE_A: first",
                "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender "
                "domain in outlook:a1",
            ],
        )