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
    is_valid_warning_code,
    warning_code,
)

COSTLY_SCAN_TEXT = (
    "W_COSTLY_SCAN: read {reads} bodies in {seconds} s; "
    "filter these results or use show UID instead of rescanning"
)


class GroupWarningsTests(unittest.TestCase):
    def test_ut_out_05_01_single_occurrences_are_unchanged(self) -> None:
        warnings = [
            "W_SENDER_AUTH_FAILED: spf=fail in driver:a1",
            "W_EXTERNAL_LINKS: 4 external link(s) in driver:b2",
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain in driver:c3",
        ]
        self.assertEqual(group_warnings(warnings), warnings)

    def test_ut_out_05_02_sender_auth_failures_are_grouped(self) -> None:
        warnings = [
            "W_SENDER_AUTH_FAILED: spf=fail in driver:a1",
            "W_EXTERNAL_LINKS: 4 external link(s) in driver:z9",
            "W_SENDER_AUTH_FAILED: dkim=fail in driver:b2",
            "W_SENDER_AUTH_FAILED: dmarc=fail in driver:c3",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_SENDER_AUTH_FAILED (3): driver:a1 (spf=fail), "
                "driver:b2 (dkim=fail), driver:c3 (dmarc=fail)",
                "W_EXTERNAL_LINKS: 4 external link(s) in driver:z9",
            ],
        )

    def test_ut_out_05_03_counted_content_warnings_are_grouped(self) -> None:
        warnings = [
            "W_EXTERNAL_LINKS: 4 external link(s) in driver:a1",
            "W_SCRIPT_LINK: 1 javascript/vbscript/data link(s) in driver:b2",
            "W_LONG_URL: 2 URL(s) longer than 2048 characters in driver:c3",
            "W_NON_ASCII_DOMAIN: 3 domain(s) with non-ASCII characters in driver:d4",
            "W_HIDDEN_CONTENT: 5 hidden character(s) omitted from the body of driver:e5",
            "W_EXTERNAL_LINKS: 2 external link(s) in driver:f6",
            "W_SCRIPT_LINK: 3 javascript/vbscript/data link(s) in driver:g7",
            "W_LONG_URL: 1 URL(s) longer than 2048 characters in driver:h8",
            "W_NON_ASCII_DOMAIN: 1 domain(s) with non-ASCII characters in driver:i9",
            "W_HIDDEN_CONTENT: 2 hidden character(s) omitted from the body of driver:j10",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_EXTERNAL_LINKS (2): driver:a1 (4), driver:f6 (2)",
                "W_SCRIPT_LINK (2): driver:b2 (1), driver:g7 (3)",
                "W_LONG_URL (2): driver:c3 (2), driver:h8 (1)",
                "W_NON_ASCII_DOMAIN (2): driver:d4 (3), driver:i9 (1)",
                "W_HIDDEN_CONTENT (2): driver:e5 (5), driver:j10 (2)",
            ],
        )

    def test_ut_out_05_04_uid_only_warnings_are_grouped(self) -> None:
        warnings = [
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain "
            "in driver:a1",
            "W_HTML_NO_TEXT: HTML body produced no plain text in driver:b2",
            "W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names "
            "cannot be read because the item could not be read in driver:c3",
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain "
            "in driver:f6",
            "W_HTML_NO_TEXT: HTML body produced no plain text in driver:g7",
            "W_ATTACHMENTS_UNAVAILABLE: the message has attachments, but their names "
            "cannot be read because the item could not be read in driver:h8",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_REPLY_TO_MISMATCH (2): driver:a1, driver:f6",
                "W_HTML_NO_TEXT (2): driver:b2, driver:g7",
                "W_ATTACHMENTS_UNAVAILABLE (2): driver:c3, driver:h8",
            ],
        )

    def test_ut_out_05_05_in_uid_body_failures_use_the_text_before_in(self) -> None:
        warnings = [
            "W_BODY_UNREADABLE: S/MIME encrypted content is not supported in driver:a1",
            "W_BODY_UNREADABLE: S/MIME signed content is not supported in driver:b2",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_BODY_UNREADABLE (2): driver:a1 (S/MIME encrypted content is "
                "not supported), driver:b2 (S/MIME signed content is not supported)"
            ],
        )

    def test_ut_out_05_05_for_uid_body_failures_drop_the_uid_fragment(self) -> None:
        warnings = [
            "W_BODY_UNREADABLE: the message for uid driver:a1 cannot be opened",
            "W_BODY_UNREADABLE: the body for uid driver:b2 could not be parsed",
            "W_BODY_UNREADABLE: cannot resolve the body path for uid driver:c3 "
            "(RuntimeError)",
            "W_BODY_UNREADABLE: empty body file in driver:d4",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_BODY_UNREADABLE (4): driver:a1 (the message cannot be opened), "
                "driver:b2 (the body could not be parsed), "
                "driver:c3 (cannot resolve the body path (RuntimeError)), "
                "driver:d4 (empty body file)",
            ],
        )

    def test_ut_out_05_06_grouping_keeps_first_position_and_all_items(self) -> None:
        links = [
            f"W_EXTERNAL_LINKS: {n + 1} external link(s) in driver:u{n}"
            for n in range(25)
        ]
        warnings = [
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain "
            "in driver:first"
        ]
        warnings.append(links[0])
        warnings.append("W_SENDER_AUTH_FAILED: spf=fail in driver:mid")
        warnings.extend(links[1:])
        warnings.append("W_HTML_NO_TEXT: HTML body produced no plain text in driver:last")
        grouped = group_warnings(warnings)
        self.assertEqual(grouped[0], warnings[0])
        self.assertEqual(
            grouped[1],
            "W_EXTERNAL_LINKS (25): "
            + ", ".join(f"driver:u{n} ({n + 1})" for n in range(25)),
        )
        self.assertEqual(grouped[2], "W_SENDER_AUTH_FAILED: spf=fail in driver:mid")
        self.assertEqual(
            grouped[3],
            "W_HTML_NO_TEXT: HTML body produced no plain text in driver:last",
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
            "W_EXTERNAL_LINKS: many links in driver:a1",
            "W_REPLY_TO_MISMATCH: broken",
            "W_BODY_UNREADABLE: broken",
            "W_ATTACHMENT_ACTIVE_CONTENT: broken",
            "W_PLUGIN_UNAVAILABLE: driver [E_PLUGIN_FAILED]: broken",
        ]
        warnings.extend(warnings)
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_SENDER_AUTH_FAILED (2): broken, broken",
                "W_EXTERNAL_LINKS (2): many links in driver:a1, "
                "many links in driver:a1",
                "W_REPLY_TO_MISMATCH (2): broken, broken",
                "W_BODY_UNREADABLE (2): broken, broken",
                "W_ATTACHMENT_ACTIVE_CONTENT (2): broken, broken",
                "W_PLUGIN_UNAVAILABLE (2): driver [E_PLUGIN_FAILED]: broken, "
                "driver [E_PLUGIN_FAILED]: broken",
            ],
        )

    def test_ut_out_05_07_attachment_lookup_skips_unusable_entries(self) -> None:
        warnings = [
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains executable in driver:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains macro in driver:a1",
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
            warning_code("W_EXTERNAL_LINKS: 2 external link(s) in driver:a1"),
            "W_EXTERNAL_LINKS",
        )
        self.assertEqual(
            warning_code("W_EXTERNAL_LINKS (3): driver:a1 (2), driver:b2 (4)"),
            "W_EXTERNAL_LINKS",
        )
        self.assertEqual(warning_code("plain text"), "")
        self.assertEqual(warning_code(None), "")

    def test_ut_out_05_07_warning_code_rejects_malformed_codes(self) -> None:
        self.assertEqual(warning_code("w_lower: detail"), "")
        self.assertEqual(warning_code("W_" + "A" * 63 + ": detail"), "")
        self.assertEqual(warning_code("W_FOO-BAR: detail"), "")
        self.assertEqual(
            warning_code("W_PLUGIN_UNAVAILABLE: driver [E_X]: msg"),
            "W_PLUGIN_UNAVAILABLE",
        )

    def test_ut_out_05_07_is_valid_warning_code_checks_pattern(self) -> None:
        self.assertTrue(is_valid_warning_code("W_A"))
        self.assertTrue(is_valid_warning_code("W_" + "A" * 62))
        self.assertTrue(is_valid_warning_code("W_PLUGIN_UNAVAILABLE"))
        self.assertFalse(is_valid_warning_code("W_"))
        self.assertFalse(is_valid_warning_code("W_" + "A" * 63))
        self.assertFalse(is_valid_warning_code("E_USAGE"))
        self.assertFalse(is_valid_warning_code("w_lower"))
        self.assertFalse(is_valid_warning_code(None))

    def test_ut_out_05_08_active_content_uses_sanitized_names(self) -> None:
        attachments = [
            {"index": 0, "sanitized_name": "invoice.pdf"},
            {"index": 1, "sanitized_name": "photo.jpg"},
        ]
        warnings = [
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains executable in driver:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 1 contains script in driver:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains macro in driver:a1",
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
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 0 contains executable in driver:a1"
        )
        attachments = [{"index": 0, "sanitized_name": "invoice.pdf"}]
        self.assertEqual(group_warnings([warning], attachments=attachments), [warning])

    def test_ut_out_05_08_active_content_falls_back_when_index_is_missing(self) -> None:
        attachments = [{"index": 1, "sanitized_name": "photo.jpg"}]
        warnings = [
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 9 contains executable in driver:a1",
            "W_ATTACHMENT_ACTIVE_CONTENT: attachment 1 contains script in driver:a1",
        ]
        self.assertEqual(
            group_warnings(warnings, attachments=attachments),
            [
                "W_ATTACHMENT_ACTIVE_CONTENT (2): attachment 9 (executable), "
                "photo.jpg (script)"
            ],
        )

    def test_ut_out_05_09_repeated_plugin_codes_group_by_detail(self) -> None:
        warnings = [
            "W_CUSTOM_STORE: Archive at /mail/one.ost is excluded: store is locked",
            "W_CUSTOM_STORE: Old is excluded: permission denied",
            "W_CUSTOM_NOTICE: first note",
            "W_CUSTOM_NOTICE: second note",
        ]
        self.assertEqual(
            group_warnings(warnings),
            [
                "W_CUSTOM_STORE (2): Archive at /mail/one.ost is excluded: "
                "store is locked, Old is excluded: permission denied",
                "W_CUSTOM_NOTICE (2): first note, second note",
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
            message_warnings=["W_EXTERNAL_LINKS: 2 external link(s) in driver:a1"],
        )
        self.assertEqual(
            assembled,
            [
                "W_SCOPE_A: first",
                "W_RESULTS_TRUNCATED: results truncated",
                COSTLY_SCAN_TEXT.format(reads=200, seconds="4.0"),
                "W_EXTERNAL_LINKS: 2 external link(s) in driver:a1",
            ],
        )

    def test_ut_out_05_09_assemble_omits_absent_truncation_and_scan(self) -> None:
        assembled = assemble_search_warnings(
            ["W_SCOPE_A: first"],
            {"mode": "metadata", "messages_read": 999, "duration_ms": 99999},
            message_warnings=[
                "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender "
                "domain in driver:a1"
            ],
        )
        self.assertEqual(
            assembled,
            [
                "W_SCOPE_A: first",
                "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender "
                "domain in driver:a1",
            ],
        )
