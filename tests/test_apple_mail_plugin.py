"""Tests for the Apple Mail plugin backend (UT-PL-09, AC-180 and AC-187).

Everything runs against the synthetic store built by
``tests/fixtures/make_fixtures.py``; the real ``~/Library/Mail`` store and the
real ``HOME`` are never touched.
"""

from __future__ import annotations

import ast
import dataclasses
import importlib.util
import plistlib
import sqlite3
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from mailquery.errors import exit_code_for
from mailquery.plugins import PluginContext, PluginError, Reason, call_driver, map_plugin_error
from mailquery.warnings import warning_code

from mailquery_plugins.apple_mail import AppleMailBackend
from mailquery_plugins.apple_mail import accounts as accounts_module
from mailquery_plugins.apple_mail import backend as backend_module
from mailquery_plugins.apple_mail import emlx
from mailquery_plugins.apple_mail import store_query as store_query_module
from tests.fixtures import make_fixtures as fixtures

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"
PLUGIN_DIR = SRC_ROOT / "mailquery_plugins" / "apple_mail"
LEGACY_FILES = (
    SRC_ROOT / "mailquery" / "backends" / "apple_mail.py",
    SRC_ROOT / "mailquery" / "store.py",
    SRC_ROOT / "mailquery" / "emlx.py",
    SRC_ROOT / "mailquery" / "accounts.py",
)
LEGACY_MODULES = (
    "mailquery.backends.apple_mail",
    "mailquery.store",
    "mailquery.emlx",
    "mailquery.accounts",
)
ACCOUNT_ROW_KEYS = {"uuid", "label", "email", "local"}
MAILBOX_ROW_KEYS = {
    "id", "account_uuid", "name", "path", "url",
    "is_inbox", "is_aggregate", "total", "unread",
}


def _context(tmp_dir: Path, events: list[tuple[str, str]] | None = None) -> PluginContext:
    """Plugin context rooted in the fixture with a recording warning sink."""
    sink = events if events is not None else []
    return PluginContext(
        home=tmp_dir.parent,
        tmp_dir=tmp_dir,
        driver="apple_mail",
        emit_warning=lambda code, detail="": sink.append((code, detail)),
    )


def _plugin_backend(
    test: unittest.TestCase,
    fx: fixtures.FixturePaths,
    name: str,
    *,
    mail_root: Path | None = None,
    accounts_db: Path | None = None,
    events: list[tuple[str, str]] | None = None,
) -> tuple[AppleMailBackend, PluginContext]:
    """Backend wired to one fixture, recording warnings and closing on cleanup."""
    tmp_dir = fx.home / f"tmp-{name}"
    context = _context(tmp_dir, events)
    backend = AppleMailBackend(
        context,
        mail_root=fx.mail_root if mail_root is None else mail_root,
        accounts_db=fx.accounts_db if accounts_db is None else accounts_db,
    )
    test.addCleanup(backend.close)
    return backend, context


def _imported_module_names(path: Path) -> list[str]:
    """Absolute module names imported by one plugin source file."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            names.append(node.module or "")
    return names


class AppleMailPluginContractTests(unittest.TestCase):
    """UT-PL-09.01: compatibility, capabilities and plugin surface contract."""

    def test_ut_pl_09_01_non_macos_compatibility_raises_os_incompatible(self) -> None:
        """UT-PL-09.01: check_compatibility rejects non-macOS with the plugin code."""
        for platform in ("linux", "win32", "freebsd"):
            with self.subTest(platform=platform):
                with mock.patch.object(backend_module, "sys", SimpleNamespace(platform=platform)):
                    with self.assertRaises(PluginError) as caught:
                        AppleMailBackend.check_compatibility()
                exc = caught.exception
                self.assertEqual(exc.reason, Reason.OS_INCOMPATIBLE)
                self.assertEqual(exc.plugin_code, "E_APPLE_MAIL_UNSUPPORTED_OS")
                self.assertTrue(exc.hint)
                mapped = map_plugin_error(exc, driver="apple_mail", attachments=False)
                self.assertEqual(mapped.code, "E_PLUGIN_INCOMPATIBLE")
                self.assertEqual(exit_code_for(mapped.code), 3)

    def test_ut_pl_09_01_macos_compatibility_accepts_darwin(self) -> None:
        """UT-PL-09.01: check_compatibility returns None on macOS."""
        with mock.patch.object(backend_module, "sys", SimpleNamespace(platform="darwin")):
            self.assertIsNone(AppleMailBackend.check_compatibility())

    def test_ut_pl_09_01_capabilities_declare_worker_thread_execution(self) -> None:
        """RF-118: capabilities declare execution=worker_thread and the readonly policy."""
        self.assertEqual(AppleMailBackend.driver, "apple_mail")
        self.assertEqual(AppleMailBackend.plugin_api, 1)
        backend = AppleMailBackend()
        self.assertEqual(
            backend.capabilities,
            {
                "network": False,
                "readonly": "structural",
                "body_local": True,
                "attachments": "local",
                "native_order": "numeric",
                "execution": "worker_thread",
                "accepts_uuid_prefix": True,
            },
        )

    def test_apple_mail_package_reexports_backend(self) -> None:
        """The apple_mail package exports AppleMailBackend for entry-point loading."""
        import mailquery_plugins.apple_mail as package

        self.assertIs(package.AppleMailBackend, backend_module.AppleMailBackend)

    def test_apple_mail_plugin_import_boundary_is_strict(self) -> None:
        """AC-180: apple_mail imports only stdlib, siblings and mailquery.plugins."""
        violations: list[str] = []
        for path in sorted(PLUGIN_DIR.rglob("*.py")):
            for name in _imported_module_names(path):
                root = name.split(".")[0]
                allowed_core = name == "mailquery.plugins" or name.startswith("mailquery.plugins.")
                if root == "mailquery" and not allowed_core:
                    violations.append(f"{path.name}: {name}")
                elif root not in ("mailquery_plugins", "mailquery") and root not in sys.stdlib_module_names:
                    violations.append(f"{path.name}: {name}")
        self.assertEqual(violations, [])

    def test_apple_mail_legacy_modules_are_removed(self) -> None:
        """The four legacy Apple Mail modules no longer exist nor import."""
        for path in LEGACY_FILES:
            with self.subTest(path=path.name):
                self.assertFalse(path.exists(), f"legacy module still present: {path}")
        for module_name in LEGACY_MODULES:
            with self.subTest(module=module_name):
                self.assertIsNone(importlib.util.find_spec(module_name))

    def test_apple_mail_legacy_plugin_surface_is_retired(self) -> None:
        """RF-118: labels_available, excluded_stores, parse_uid and the old code are gone."""
        for attribute in ("labels_available", "excluded_stores", "parse_uid"):
            with self.subTest(attribute=attribute):
                self.assertFalse(hasattr(AppleMailBackend, attribute))
        self.assertTrue(callable(getattr(AppleMailBackend, "parse_native_id", None)))
        self.assertFalse(hasattr(accounts_module, "E_ACCOUNT_LABELS_UNAVAILABLE"))
        self.assertFalse(hasattr(backend_module, "E_ACCOUNT_LABELS_UNAVAILABLE"))


class AppleMailAccountLabelsTests(unittest.TestCase):
    """UT-PL-09.02: W_ACCOUNT_LABELS_UNAVAILABLE goes through PluginContext.emit_warning."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fx = fixtures.build_store()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.fx.cleanup()

    def test_ut_pl_09_02_unavailable_labels_emit_warning_via_context(self) -> None:
        """UT-PL-09.02: missing Accounts4.sqlite emits the warning once and falls back to UUIDs."""
        events: list[tuple[str, str]] = []
        missing = self.fx.root / "no-accounts" / "Accounts4.sqlite"
        backend, _ = _plugin_backend(
            self, self.fx, "labels-unavailable", accounts_db=missing, events=events
        )
        rows = backend.accounts()
        self.assertEqual([code for code, _ in events], [accounts_module.W_ACCOUNT_LABELS_UNAVAILABLE])
        code, detail = events[0]
        self.assertTrue(detail)
        self.assertIn("not found", detail)
        self.assertEqual(warning_code(f"{code}: {detail}"), "W_ACCOUNT_LABELS_UNAVAILABLE")
        # Repeated reads of the accounts do not emit the session warning again.
        self.assertEqual(backend.accounts(), rows)
        self.assertEqual(len(events), 1)
        self.assertEqual(
            {row["uuid"] for row in rows},
            {fixtures.ACCOUNT_ICLOUD, fixtures.ACCOUNT_GMAIL, fixtures.ACCOUNT_LOCAL},
        )
        for row in rows:
            self.assertEqual(set(row), ACCOUNT_ROW_KEYS)
            self.assertEqual(row["label"], row["uuid"])
            self.assertIsNone(row["email"])
        local_by_uuid = {row["uuid"]: row["local"] for row in rows}
        self.assertFalse(local_by_uuid[fixtures.ACCOUNT_ICLOUD])
        self.assertFalse(local_by_uuid[fixtures.ACCOUNT_GMAIL])
        self.assertTrue(local_by_uuid[fixtures.ACCOUNT_LOCAL])
        self.assertFalse(hasattr(backend, "labels_available"))

    def test_ut_pl_09_02_available_labels_emit_no_warning(self) -> None:
        """UT-PL-09.02: a readable Accounts4.sqlite emits no warning and labels the rows."""
        events: list[tuple[str, str]] = []
        backend, _ = _plugin_backend(self, self.fx, "labels-available", events=events)
        rows = backend.accounts()
        self.assertEqual(events, [])
        by_uuid = {row["uuid"]: row for row in rows}
        self.assertEqual(by_uuid[fixtures.ACCOUNT_ICLOUD]["label"], fixtures.ICLOUD_LABEL)
        self.assertEqual(by_uuid[fixtures.ACCOUNT_GMAIL]["label"], fixtures.GMAIL_LABEL)
        self.assertEqual(by_uuid[fixtures.ACCOUNT_LOCAL]["label"], fixtures.LOCAL_LABEL)
        for row in rows:
            self.assertEqual(set(row), ACCOUNT_ROW_KEYS)
            self.assertNotIn("store_index", row)
            self.assertNotIn("labelled", row)


class AppleMailBackendDataTests(unittest.TestCase):
    """UT-PL-09.03/04 and the common-model data surface of AppleMailBackend."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fx = fixtures.build_store(extended=True, body_samples=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.fx.cleanup()

    def backend(self, name: str) -> AppleMailBackend:
        backend, _ = _plugin_backend(self, self.fx, name, events=[])
        return backend

    def row(self, backend: AppleMailBackend, uid: int) -> dict:
        found = backend.find_message(uid)
        self.assertIsNotNone(found, f"uid {uid} was not found")
        row, _mailbox = found
        return row

    def test_ut_pl_09_03_body_source_location_is_the_emlx_path(self) -> None:
        """UT-PL-09.03: BodySource.location carries the .emlx path, not emlx_path."""
        backend = self.backend("location")
        uid = fixtures.UID_BODY_HTML_PLAIN
        row = self.row(backend, uid)
        body = backend.load_body(row)
        mailbox = backend.store.mailbox(row["mailbox_id"])
        expected = emlx.resolve_path(backend.store, mailbox, uid)
        self.assertIsNotNone(expected)
        self.assertEqual(body["source"], {"location": str(expected), "partial": False})
        self.assertNotIn("emlx_path", body["source"])
        self.assertEqual(Path(body["source"]["location"]).resolve(), Path(expected).resolve())
        self.assertTrue(body["available"])
        self.assertTrue(body["readable"])
        self.assertFalse(body["partial"])
        self.assertIn("<p>Factura adjunta.</p>", body["body_html"])
        self.assertEqual(body["body_text"], "")
        self.assertFalse(body["reply_evidence"])

    def test_ut_pl_09_03_missing_emlx_has_none_location_and_full_uid_warning(self) -> None:
        """UT-PL-09.03: a message without a resolvable .emlx yields location=None."""
        backend = self.backend("missing")
        uid = fixtures.UID_MISSING_EMLX_ATTACH
        row = self.row(backend, uid)
        self.assertIsNone(backend.load_headers(row))
        body = backend.load_body(row)
        self.assertEqual(body["source"], {"location": None, "partial": False})
        self.assertFalse(body["available"])
        self.assertFalse(body["readable"])
        self.assertIsNone(body["body_html"])
        self.assertEqual(body["body_text"], "")
        self.assertIn(f"W_EMLX_MISSING: no .emlx file for uid apple_mail:{uid}", body["warnings"])
        self.assertNotIn("emlx_path", body)

    def test_ut_pl_09_03_load_headers_reads_sender_headers_without_the_body(self) -> None:
        """RF-118: load_headers returns HeaderRow and read=False when unreadable."""
        backend = self.backend("headers")
        uid = fixtures.UID_BODY_SENDER_HEADERS
        row = self.row(backend, uid)
        headers = backend.load_headers(row)
        self.assertIsNotNone(headers)
        assert headers is not None
        self.assertTrue(headers["read"])
        self.assertEqual(
            headers["authentication_results"],
            "mx.first.example; spf=pass; dkim=none; dmarc=fail header.from=example",
        )
        self.assertEqual(headers["reply_to"], "Soporte <soporte@other.example>")
        self.assertEqual(set(headers["headers"]), set(emlx.HEADER_NAMES))
        self.assertEqual(headers["headers"]["Subject"], "Sender headers")
        with mock.patch("builtins.open", side_effect=OSError("denied")):
            unreadable = backend.load_headers(row)
        self.assertIsNotNone(unreadable)
        assert unreadable is not None
        self.assertFalse(unreadable["read"])
        self.assertIsNone(unreadable["authentication_results"])
        self.assertIsNone(unreadable["reply_to"])
        self.assertTrue(all(value == "" for value in unreadable["headers"].values()))

    def test_ut_pl_09_04_dedupe_key_transports_global_message_id(self) -> None:
        """UT-PL-09.04: MessageRow.dedupe_key carries the global_message_id."""
        backend = self.backend("dedupe")
        rows = backend.query([fixtures.MAILBOX_ICLOUD_INBOX])
        by_uid = {int(row["uid"]): row for row in rows}
        html_row = by_uid[fixtures.UID_BODY_HTML_PLAIN]
        self.assertEqual(html_row["dedupe_key"], 201)
        self.assertNotIn("global_message_id", html_row)
        self.assertEqual(html_row["native_order_key"], str(fixtures.UID_BODY_HTML_PLAIN))
        dup_folder = self.row(backend, fixtures.UID_DUP_FOLDER)
        dup_aggregate = self.row(backend, fixtures.UID_DUP_AGGREGATE)
        self.assertEqual(dup_folder["dedupe_key"], 150)
        self.assertEqual(dup_aggregate["dedupe_key"], 150)
        counts = backend.duplicate_counts(
            [fixtures.MAILBOX_ICLOUD_FACTURAS, fixtures.MAILBOX_GMAIL_ALL_MAIL]
        )
        self.assertEqual(counts.get(150), 2)

    def test_apple_mail_body_html_and_reply_evidence_transfer(self) -> None:
        """RF-118: plain body_html=None and reply_evidence=True on In-Reply-To."""
        fx = fixtures.build_store(body_samples=True)
        self.addCleanup(fx.cleanup)
        message = dataclasses.replace(
            fx.message(fixtures.UID_BODY_SENDER_HEADERS),
            extra_headers=(("In-Reply-To", "<parent@fixture.example>"),),
        )
        fixtures._write_emlx_files(fx.mail_root, message, fx.now)
        backend, _ = _plugin_backend(self, fx, "reply-evidence", events=[])
        row = self.row(backend, fixtures.UID_BODY_SENDER_HEADERS)
        body = backend.load_body(row)
        self.assertTrue(body["reply_evidence"])
        self.assertIsNone(body["body_html"])
        self.assertIn("A message with sender headers.", body["body_text"])
        self.assertEqual(body["headers"]["Subject"], "Sender headers")
        self.assertNotIn("quote_segments", body)

    def test_apple_mail_common_model_rows_and_queries(self) -> None:
        """Common model: accounts, mailboxes, filters, recipients, membership and labels."""
        backend = self.backend("model")
        accounts = backend.accounts()
        self.assertEqual(
            {row["uuid"] for row in accounts},
            {fixtures.ACCOUNT_ICLOUD, fixtures.ACCOUNT_GMAIL, fixtures.ACCOUNT_LOCAL},
        )
        self.assertTrue(all(set(row) == ACCOUNT_ROW_KEYS for row in accounts))
        mailboxes = backend.mailboxes()
        self.assertEqual(len(mailboxes), 11)
        self.assertTrue(all(set(row) == MAILBOX_ROW_KEYS for row in mailboxes))
        inbox = backend.resolve_mailbox(fixtures.ACCOUNT_ICLOUD, "INBOX")
        self.assertIsNotNone(inbox)
        without = backend.mailboxes_without_counters([fixtures.ACCOUNT_GMAIL])
        self.assertTrue(without)
        self.assertTrue(all(row["account_uuid"] == fixtures.ACCOUNT_GMAIL for row in without))
        self.assertTrue(all(row["total"] is None and row["unread"] is None for row in without))
        unread_rows = backend.query([fixtures.MAILBOX_ICLOUD_INBOX], unread=True)
        self.assertTrue(unread_rows)
        self.assertTrue(all(row["read"] == 0 for row in unread_rows))
        flagged_rows = backend.query([fixtures.MAILBOX_ICLOUD_INBOX], flagged=True)
        self.assertEqual([row["uid"] for row in flagged_rows], [83150])
        recipients = backend.recipients([2714])
        self.assertIn(2714, recipients)
        self.assertTrue(
            any(entry["address"] == "finance@fixture.example" for entry in recipients[2714]["cc"])
        )
        self.assertEqual(backend.membership([83160]), {83160: {fixtures.MAILBOX_GMAIL_INBOX}})
        found = backend.find_message(830)
        self.assertIsNotNone(found)
        found_row, mailbox = found
        self.assertEqual(found_row["uid"], 830)
        self.assertEqual(mailbox["name"], "INBOX")

    def test_apple_mail_describe_and_doctor_checks(self) -> None:
        """describe() and doctor_checks() report the plugin store and labels state."""
        backend = self.backend("doctor")
        described = backend.describe()
        self.assertEqual(described["backend"], "apple_mail")
        self.assertEqual(described["version"], fixtures.VERSION)
        self.assertEqual(described["mail_root"], str(self.fx.mail_root))
        self.assertEqual(described["strategy"], "live_ro")
        self.assertTrue(described["schema_ok"])
        checks = backend.doctor_checks()
        self.assertEqual(
            [check["name"] for check in checks],
            ["store", "envelope_index", "schema", "readonly_strategy", "accounts_db"],
        )
        self.assertTrue(all(check["ok"] for check in checks))
        missing = self.fx.root / "no-accounts-doctor" / "Accounts4.sqlite"
        degraded, _ = _plugin_backend(self, self.fx, "doctor-missing", accounts_db=missing, events=[])
        by_name = {check["name"]: check for check in degraded.doctor_checks()}
        self.assertTrue(by_name["store"]["ok"])
        self.assertFalse(by_name["accounts_db"]["ok"])

    def test_apple_mail_context_tmp_dir_is_used_by_the_store(self) -> None:
        """PluginContext.tmp_dir is the temporary root of the store copy."""
        fx = fixtures.build_store()
        self.addCleanup(fx.cleanup)
        backend, context = _plugin_backend(self, fx, "context-tmp", events=[])
        self.assertEqual(backend.store.strategy, "copy_ro")
        self.assertIsNotNone(backend.store.tmp_dir)
        self.assertTrue(Path(backend.store.tmp_dir).is_relative_to(context.tmp_dir))

    def test_apple_mail_parse_native_id_validates_integers(self) -> None:
        """parse_native_id validates the native uid and raises Reason.INVALID_UID."""
        self.assertEqual(AppleMailBackend.parse_native_id("83143"), 83143)
        self.assertEqual(AppleMailBackend.parse_native_id("+5"), 5)
        self.assertEqual(AppleMailBackend.parse_native_id("-1"), -1)
        for raw in ("", "abc", "12a", "1.5", " 12"):
            with self.subTest(raw=raw):
                with self.assertRaises(PluginError) as caught:
                    AppleMailBackend.parse_native_id(raw)
                self.assertEqual(caught.exception.reason, Reason.INVALID_UID)
                mapped = map_plugin_error(caught.exception, driver="apple_mail", attachments=False)
                self.assertEqual(mapped.code, "E_USAGE")


class AppleMailAttachmentTests(unittest.TestCase):
    """API 1: attachment metadata, streams and S/MIME errors of AppleMailBackend."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fx = fixtures.build_store(attachments=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.fx.cleanup()

    def test_apple_mail_load_body_and_attachment_metadata(self) -> None:
        """load_body names, attachments() rows, attachment streams and S/MIME errors."""
        backend, _ = _plugin_backend(self, self.fx, "attachments", events=[])
        uid = fixtures.UID_ATTACH_MULTI
        found = backend.find_message(uid)
        self.assertIsNotNone(found)
        row, _mailbox = found
        body = backend.load_body(row)
        self.assertEqual(
            [entry["name"] for entry in body["attachments"]],
            ["factura.pdf", "Factura Octubre 2026.pdf", "factura.pdf"],
        )
        metadata = backend.attachments(uid)
        self.assertEqual([entry["index"] for entry in metadata], [1, 2, 3])
        self.assertEqual([entry["native_order_key"] for entry in metadata], ["1", "2", "3"])
        self.assertEqual(
            set(metadata[0]),
            {"index", "name", "size_bytes", "native_order_key", "unavailable_reason"},
        )
        self.assertTrue(all(entry["unavailable_reason"] is None for entry in metadata))
        self.assertEqual(
            backend.attachment_names(uid),
            ["factura.pdf", "Factura Octubre 2026.pdf", "factura.pdf"],
        )
        first = next(iter(backend.attachment_stream(uid, 1)))
        self.assertIsInstance(first, bytes)
        self.assertTrue(first)
        smime_uid = fixtures.UID_ATTACH_SMIME
        with self.assertRaises(PluginError) as caught:
            backend.attachments(smime_uid)
        self.assertEqual(caught.exception.reason, Reason.SMIME)
        mapped = map_plugin_error(caught.exception, driver="apple_mail", attachments=True)
        self.assertEqual(mapped.code, "E_ATTACHMENT_UNREADABLE")
        with self.assertRaises(emlx.AttachmentReadError) as missing:
            next(iter(backend.attachment_stream(999999, 1)))
        self.assertEqual(missing.exception.reason, "not_local")


class AppleMailStoreErrorTests(unittest.TestCase):
    """UT-PL-09.05: store failures stay PluginError with a reason and plugin_code."""

    def setUp(self) -> None:
        self.fx = fixtures.build_store()
        self.addCleanup(self.fx.cleanup)

    def backend(self, *, mail_root: Path | None = None, name: str = "errors") -> AppleMailBackend:
        tmp = self.fx.home / f"tmp-{name}-{self._testMethodName}"
        backend = AppleMailBackend(
            _context(tmp),
            mail_root=self.fx.mail_root if mail_root is None else mail_root,
            accounts_db=self.fx.accounts_db,
        )
        self.addCleanup(backend.close)
        return backend

    def assert_store_error(
        self, caught: unittest.case._AssertRaisesContext, reason: Reason, plugin_code: str,
        core_code: str, exit_code: int,
    ) -> None:
        """The backend raised the plugin error and the core maps it to ``core_code``."""
        exc = caught.exception
        self.assertEqual(exc.reason, reason)
        self.assertEqual(exc.plugin_code, plugin_code)
        mapped = map_plugin_error(exc, driver="apple_mail", attachments=False)
        self.assertEqual(mapped.code, core_code)
        self.assertEqual(exit_code_for(mapped.code), exit_code)

    def test_ut_pl_09_05_busy_raises_plugin_error_with_plugin_code(self) -> None:
        """UT-PL-09.05: a locked store raises Reason.BUSY, mapped to E_CLIENT_BUSY."""
        backend = self.backend(name="busy")
        locked = sqlite3.OperationalError("database is locked")
        with mock.patch.object(
            store_query_module, "_connect_readonly", side_effect=locked
        ), mock.patch.object(store_query_module.time, "sleep"):
            with self.assertRaises(PluginError) as caught:
                backend.describe()
        self.assert_store_error(caught, Reason.BUSY, "E_APPLE_MAIL_STORE_BUSY", "E_CLIENT_BUSY", 5)

    def test_ut_pl_09_05_store_not_found_raises_plugin_error_with_plugin_code(self) -> None:
        """UT-PL-09.05: a missing store raises Reason.STORE_NOT_FOUND."""
        backend = self.backend(mail_root=self.fx.root / "missing-store", name="missing")
        with self.assertRaises(PluginError) as caught:
            backend.describe()
        self.assert_store_error(
            caught, Reason.STORE_NOT_FOUND, "E_APPLE_MAIL_STORE_NOT_FOUND", "E_STORE_NOT_FOUND", 3
        )

    def test_ut_pl_09_05_schema_unsupported_raises_plugin_error_with_plugin_code(self) -> None:
        """UT-PL-09.05: an unsupported store version raises Reason.SCHEMA_UNSUPPORTED."""
        payload = {
            "LastUsedVersionDirectoryName": "V8",
            "VersionDirectoryIdentifiers": {"V8": fixtures.VERSION_UUID},
        }
        (self.fx.mail_root / "PersistenceInfo.plist").write_bytes(plistlib.dumps(payload))
        backend = self.backend(name="schema")
        with self.assertRaises(PluginError) as caught:
            backend.describe()
        self.assert_store_error(
            caught, Reason.SCHEMA_UNSUPPORTED, "E_APPLE_MAIL_SCHEMA_UNSUPPORTED",
            "E_SCHEMA_UNSUPPORTED", 3,
        )

    def test_ut_pl_09_05_permission_raises_plugin_error_with_plugin_code(self) -> None:
        """UT-PL-09.05: a denied store raises Reason.PERMISSION."""
        from tests.mocks import tcc_denied

        backend = self.backend(name="permission")
        with tcc_denied():
            with self.assertRaises(PluginError) as caught:
                backend.describe()
        self.assert_store_error(
            caught, Reason.PERMISSION, "E_APPLE_MAIL_STORE_PERMISSION", "E_PERMISSION", 3
        )


class AppleMailWorkerThreadStoreTests(unittest.TestCase):
    """UT-PL-12: the plugin store is safe across worker threads and echoes uid keys."""

    def setUp(self) -> None:
        self.fx = fixtures.build_store()
        self.addCleanup(self.fx.cleanup)

    def test_ut_pl_12_worker_thread_calls_share_the_store_connection(self) -> None:
        """UT-PL-12: mailboxes and query run in worker threads over one plugin store."""
        backend, _ = _plugin_backend(self, self.fx, "worker")
        mailboxes = call_driver(
            "mailboxes", backend.mailboxes, driver="apple_mail", execution="worker_thread"
        )
        inbox = next(row for row in mailboxes if row["is_inbox"])
        rows = call_driver(
            "query",
            lambda: backend.query([inbox["id"]]),
            driver="apple_mail",
            execution="worker_thread",
        )
        self.assertTrue(rows)
        self.assertTrue(all(row["mailbox_id"] == inbox["id"] for row in rows))

    def test_ut_pl_12_recipients_echo_the_requested_uid_representation(self) -> None:
        """UT-PL-12: recipients echo int and str uid keys with the same buckets."""
        backend, _ = _plugin_backend(self, self.fx, "recipients")
        as_int = backend.recipients([2714])
        as_str = backend.recipients(["2714"])
        self.assertEqual(set(as_int), {2714})
        self.assertEqual(set(as_str), {"2714"})
        self.assertEqual(as_int[2714], as_str["2714"])
        self.assertEqual(as_int[2714]["to"][0]["address"], "me@fixture.example")
        self.assertEqual(as_int[2714]["cc"][0]["address"], "finance@fixture.example")

    def test_ut_pl_12_parse_native_id_returns_an_int_accepted_by_the_core(self) -> None:
        """UT-PL-12: parse_native_id returns an int and crosses the result validator."""
        native = call_driver(
            "parse_native_id",
            lambda: AppleMailBackend.parse_native_id("2714"),
            driver="apple_mail",
            execution="worker_thread",
        )
        self.assertEqual(native, 2714)
        self.assertIsInstance(native, int)


class MocksModuleTests(unittest.TestCase):
    """tests.mocks points its Apple Mail patches at the plugin modules."""

    def test_mocks_required_columns_come_from_plugin_store(self) -> None:
        """REQUIRED_COLUMNS is imported from mailquery_plugins.apple_mail.store."""
        from mailquery_plugins.apple_mail import store as store_module
        from tests import mocks

        self.assertIs(mocks.REQUIRED_COLUMNS, store_module.REQUIRED_COLUMNS)

    def test_mocks_source_targets_plugin_accounts_without_cli_patch(self) -> None:
        """The accounts patch targets the plugin module; the legacy cli patch is gone."""
        source = (REPO_ROOT / "tests" / "mocks" / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"mailquery_plugins.apple_mail.accounts.default_accounts_db_path"', source)
        self.assertNotIn('"mailquery.accounts.', source)
        self.assertNotIn('"mailquery.cli.default_accounts_db_path"', source)

    def test_mocks_accounts_patch_target_is_patchable(self) -> None:
        """The plugin accounts path can be patched by the mock helper."""
        missing = Path("/nonexistent/Accounts4.sqlite")
        with mock.patch(
            "mailquery_plugins.apple_mail.accounts.default_accounts_db_path",
            return_value=missing,
        ):
            labels = accounts_module.AccountLabels(tmp_dir=None)
        self.assertEqual(labels.db_path, missing)

    def test_mocks_drop_required_table_rejects_unknown_tables(self) -> None:
        """drop_required_table validates names against the plugin REQUIRED_COLUMNS."""
        from tests import mocks

        with self.assertRaises(ValueError):
            mocks.drop_required_table(Path("/nonexistent/Envelope Index"), "not_a_required_table")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
