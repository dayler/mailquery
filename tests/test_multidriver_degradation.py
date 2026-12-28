"""Multi-plugin degradation, per-driver cursors and generic body processing.

UT-MD-14 covers an external plugin using the public plugin services and model:
``PluginContext``, ``load_headers()``, ``body_html``/``reply_evidence``,
``AccountRow.excluded_reason``, ``Capabilities.execution`` and ``dedupe_key``,
in ``search``, ``new``, ``show`` and ``mailboxes`` (RF-118, AC-181, AC-187,
AC-188). UT-MD-15 covers partial degradation with ``W_PLUGIN_UNAVAILABLE``,
total failure with every line in ``errors[]``, direct failure in ``show``,
per-driver ``cursors`` in ``new`` and the session warning sink (RF-114, RF-115,
RF-116, AC-182, AC-183, AC-185, AC-187, AC-188).
"""

from __future__ import annotations

import json
import logging
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any

from mailquery import output, search, search_plugins
from mailquery.backends.registry import BackendRegistry
from mailquery.config import load_config
from mailquery.config_schema import Config, ScopeEntry
from mailquery.errors import MailqueryError
from mailquery.logging_setup import close_logging, setup_logging
from mailquery.plugins import PLUGIN_API, PluginError, Reason
from mailquery.state import StateStore

NOW = 1_700_000_000.0
PREV = 1_699_990_000
CAPABILITIES: dict[str, Any] = {
    "network": False,
    "readonly": "structural",
    "body_local": True,
    "attachments": "none",
    "native_order": "text",
    "execution": "worker_thread",
}


def row(
    uid: str,
    date: float,
    *,
    mailbox_id: str = "INBOX",
    subject: str = "Plugin message",
    sender: str = "plugin@example.com",
    dedupe_key: Any = None,
    **extra: Any,
) -> dict[str, Any]:
    """One common-model message row with a valid timestamp and metadata."""
    entry: dict[str, Any] = {
        "uid": uid,
        "subject": subject,
        "sender_name": "Plugin Sender",
        "sender_address": sender,
        "date_sent": date,
        "date_received": date,
        "mailbox_id": mailbox_id,
        "read": 0,
        "flagged": 0,
        "size": 10,
        "message_id": f"<{uid}@example.com>",
        "has_attachments": False,
        "native_order_key": uid,
        "dedupe_key": dedupe_key,
    }
    entry.update(extra)
    return entry


def account_row(
    driver: str, suffix: str = "", *, excluded_reason: str | None = None
) -> dict[str, Any]:
    """One account row of a stub plugin, optionally an excluded store."""
    tag = f"-{suffix}" if suffix else ""
    return {
        "uuid": f"{driver}-account{tag}",
        "label": f"{driver} account{tag}",
        "email": None,
        "local": excluded_reason is None,
        "excluded_reason": excluded_reason,
    }


def mailbox_row(
    driver: str,
    mailbox_id: str = "INBOX",
    *,
    account_suffix: str = "",
    is_inbox: bool = True,
) -> dict[str, Any]:
    """One mailbox row of a stub plugin."""
    tag = f"-{account_suffix}" if account_suffix else ""
    account = f"{driver}-account{tag}"
    return {
        "id": mailbox_id,
        "account_uuid": account,
        "name": mailbox_id,
        "path": mailbox_id,
        "url": f"mailbox://{account}/{mailbox_id}",
        "is_inbox": is_inbox,
        "is_aggregate": False,
        "total": 0,
        "unread": 0,
    }


class StubBackend:
    """External plugin double that exposes the API 1 data operations."""

    plugin_api = PLUGIN_API

    def __init__(self, context: Any, config: dict[str, Any]) -> None:
        self.context = context
        self.driver = str(config["driver"])
        self.capabilities = dict(config["capabilities"])
        self.native_order = str(self.capabilities.get("native_order", "text"))
        self.rows = [dict(entry) for entry in config["rows"]]
        self.account_rows = [dict(entry) for entry in config["accounts"]]
        self.mailbox_rows = [dict(entry) for entry in config["mailboxes"]]
        self.bodies = config["bodies"]
        self.headers = config["headers"]
        self.closed = False
        self.calls: list[str] = []
        self.query_threads: list[int] = []
        self.body_calls = 0
        self.snippet_calls = 0
        self.header_calls = 0
        self.bound: list[str] = []
        for code, detail in config["emit"]:
            self.context.emit_warning(code, detail)

    # -- metadata and catalogs ---------------------------------------------- #

    def accounts(self) -> list[dict[str, Any]]:
        self.calls.append("accounts")
        return [dict(entry) for entry in self.account_rows]

    def mailboxes(self) -> list[dict[str, Any]]:
        self.calls.append("mailboxes")
        return [dict(entry) for entry in self.mailbox_rows]

    def resolve_mailbox(self, account_uuid: str, ref: str) -> dict[str, Any] | None:
        needle = str(ref).strip().casefold()
        for entry in self.mailbox_rows:
            if str(entry["account_uuid"]) != str(account_uuid):
                continue
            names = (str(entry["name"]), str(entry["path"]), str(entry["url"]))
            if needle in {value.casefold() for value in names}:
                return dict(entry)
        return None

    # -- data operations ----------------------------------------------------- #

    def query(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append("query")
        self.query_threads.append(threading.get_ident())
        rows = [dict(entry) for entry in self.rows]
        mailbox_ids = args[0] if args else kwargs.get("mailbox_ids")
        if mailbox_ids is not None:
            allowed = set(mailbox_ids)
            rows = [entry for entry in rows if entry.get("mailbox_id") in allowed]
        since = kwargs.get("since")
        if since is not None:
            rows = [
                entry for entry in rows if float(entry.get("date_received") or 0) >= float(since)
            ]
        until = kwargs.get("until")
        if until is not None:
            rows = [
                entry for entry in rows if float(entry.get("date_received") or 0) < float(until)
            ]
        order = str(kwargs.get("order", "desc"))
        rows.sort(
            key=lambda entry: (
                float(entry.get("date_received") or 0),
                str(entry.get("native_order_key") or ""),
            ),
            reverse=order == "desc",
        )
        return rows

    def membership(self, uids: list[str]) -> dict[str, set[Any]]:
        return {str(uid): set() for uid in uids}

    def duplicate_counts(self, mailbox_ids: list[Any]) -> dict[Any, int]:
        allowed = set(mailbox_ids)
        counts: dict[Any, int] = {}
        for entry in self.rows:
            key = entry.get("dedupe_key")
            if entry.get("mailbox_id") not in allowed or key in (None, ""):
                continue
            counts[key] = counts.get(key, 0) + 1
        return counts

    def recipients(self, uids: list[str]) -> dict[str, Any]:
        return {str(uid): {"to": [], "cc": []} for uid in uids}

    def attachment_names(self, uid: str) -> list[str]:
        return []

    def attachments(self, uid: str) -> list[dict[str, Any]]:
        return []

    def find_message(self, uid: str) -> tuple[dict[str, Any], dict[str, Any] | None] | None:
        for entry in self.rows:
            if str(entry.get("uid")) != str(uid):
                continue
            mailbox = next(
                (
                    dict(candidate)
                    for candidate in self.mailbox_rows
                    if candidate["id"] == entry.get("mailbox_id")
                ),
                None,
            )
            return dict(entry), mailbox
        return None

    def body_row(self, entry: dict[str, Any]) -> dict[str, Any]:
        if callable(self.bodies):
            spec = dict(self.bodies(entry) or {})
        else:
            spec = dict(self.bodies.get(str(entry["uid"]), {}) or {})
        body: dict[str, Any] = {
            "available": True,
            "readable": True,
            "partial": False,
            "headers": {},
            "body_text": f"Body of {entry['uid']}",
            "body_html": None,
            "attachments": [],
            "source": {
                "location": f"store://{self.driver}/{entry['uid']}",
                "partial": False,
            },
            "warnings": [],
        }
        body.update(spec)
        body["source"] = dict(body["source"] or {})
        body["warnings"] = list(body["warnings"] or [])
        return body

    def load_snippet(self, entry: dict[str, Any]) -> dict[str, Any]:
        self.snippet_calls += 1
        return self.body_row(entry)

    def load_body(self, entry: dict[str, Any]) -> dict[str, Any]:
        self.body_calls += 1
        return self.body_row(entry)

    def load_headers(self, entry: dict[str, Any]) -> dict[str, Any] | None:
        self.header_calls += 1
        if self.headers is None:
            return None
        if callable(self.headers):
            return self.headers(entry)
        return dict(self.headers)

    def close(self) -> None:
        self.closed = True

    @staticmethod
    def parse_native_id(native_id: str) -> str:
        return native_id


class NoHeadersStub(StubBackend):
    """Stub without the optional ``load_headers`` hook."""

    load_headers = None  # type: ignore[assignment]


class BindStub(StubBackend):
    """Stub whose optional ``bind_command`` hook records the command name."""

    def bind_command(self, command: str) -> None:
        self.bound.append(command)


class EntryPoint:
    """Minimal ``importlib.metadata`` entry-point look-alike."""

    group = "mailquery.backends"

    def __init__(
        self,
        name: str,
        plugin: Any = None,
        *,
        import_error: BaseException | None = None,
    ) -> None:
        self.name = name
        self.value = f"tests.stub:{name}"
        self.version = "1.0"
        self.plugin = plugin
        self.import_error = import_error
        self.load_calls = 0

    def load(self) -> Any:
        self.load_calls += 1
        if self.import_error is not None:
            raise self.import_error
        return self.plugin


def make_entry(
    driver: str,
    *,
    rows: tuple[dict[str, Any], ...] = (),
    accounts: tuple[dict[str, Any], ...] | None = None,
    mailboxes: tuple[dict[str, Any], ...] | None = None,
    bodies: Any = None,
    headers: Any = None,
    compat: Any = None,
    emit: tuple[tuple[str, str], ...] = (),
    capabilities: dict[str, Any] | None = None,
    bind: bool = False,
    headers_hook: bool = True,
    import_error: BaseException | None = None,
) -> tuple[EntryPoint, list[StubBackend]]:
    """Entry point plus the instances of one configurable external plugin."""
    account_tuple = accounts if accounts is not None else (account_row(driver),)
    mailbox_tuple = mailboxes if mailboxes is not None else (mailbox_row(driver),)
    caps = dict(CAPABILITIES if capabilities is None else capabilities)
    config = {
        "driver": driver,
        "rows": list(rows),
        "accounts": list(account_tuple),
        "mailboxes": list(mailbox_tuple),
        "bodies": {} if bodies is None else bodies,
        "headers": headers,
        "emit": tuple(emit),
        "capabilities": caps,
    }
    instances: list[StubBackend] = []

    def factory(context: Any) -> StubBackend:
        if bind:
            cls: type[StubBackend] = BindStub
        elif not headers_hook:
            cls = NoHeadersStub
        else:
            cls = StubBackend
        instance = cls(context, config)
        instances.append(instance)
        return instance

    factory.driver = driver  # type: ignore[attr-defined]
    factory.plugin_api = PLUGIN_API  # type: ignore[attr-defined]
    factory.capabilities = caps  # type: ignore[attr-defined]
    factory.native_order = caps.get("native_order", "text")  # type: ignore[attr-defined]
    if compat is None:
        factory.check_compatibility = staticmethod(lambda: None)  # type: ignore[attr-defined]
    else:
        factory.check_compatibility = staticmethod(compat)  # type: ignore[attr-defined]
    if import_error is not None:
        return EntryPoint(driver, None, import_error=import_error), instances
    return EntryPoint(driver, factory), instances


def incompatible(reason: Reason = Reason.OS_INCOMPATIBLE, plugin_code: str = "E_TEST_OS") -> Any:
    """Compatibility hook that always rejects the current platform."""

    def check() -> None:
        raise PluginError(
            reason,
            hint="requires a supported platform",
            detail="needs a newer OS",
            log_message="platform unsupported",
            plugin_code=plugin_code,
        )

    return check


class MultiPluginCase(unittest.TestCase):
    """Temporary home, config and plugin registry shared by the tests."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name)
        self.entries: list[EntryPoint] = []
        self.instances: dict[str, list[StubBackend]] = {}
        self.addCleanup(close_logging)
        setup_logging(self.home)

    def install(
        self,
        driver: str,
        *,
        rows: tuple[dict[str, Any], ...] = (),
        **options: Any,
    ) -> EntryPoint:
        entry, instances = make_entry(driver, rows=rows, **options)
        self.entries.append(entry)
        self.instances[driver] = instances
        return entry

    def registry(self) -> BackendRegistry:
        return BackendRegistry(entry_points=list(self.entries))

    def write_config(self, *scope_keys: str) -> None:
        blocks = [f'[scope."{key}"]' for key in scope_keys]
        (self.home / "config.toml").write_text("\n".join(blocks) + "\n", encoding="utf-8")

    def config(self, *scope_keys: str) -> Config:
        self.write_config(*scope_keys)
        return load_config(self.home, registry=self.registry())

    def write_state(self, cursors: dict[str, Any]) -> Path:
        payload = {
            "schema": 3,
            "updated_at": "2023-11-14T00:00:00+00:00",
            "last_run": None,
            "cursors": cursors,
        }
        path = self.home / "state.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def load_state(self) -> dict[str, Any]:
        return json.loads((self.home / "state.json").read_text(encoding="utf-8"))

    def search(
        self,
        config: Config,
        *,
        fields: tuple[str, ...] | None = None,
        include_matches: bool = False,
        keep_quoted: bool = False,
        limit: int | None = None,
        **filters: Any,
    ) -> dict[str, Any]:
        parsed = search.Filters(limit=limit, **filters)
        return search.run_search(
            config,
            parsed,
            registry=self.registry(),
            fields=fields,
            include_matches=include_matches,
            keep_quoted=keep_quoted,
        )

    def show(self, config: Config, uid: str, **kwargs: Any) -> dict[str, Any]:
        return search.run_show(config, uid, registry=self.registry(), **kwargs)

    def new(self, config: Config, **kwargs: Any) -> dict[str, Any]:
        kwargs.setdefault("clock", lambda: NOW)
        return search.run_new(config, StateStore(self.home), registry=self.registry(), **kwargs)


class ExternalPluginParityTests(MultiPluginCase):
    """UT-MD-14: an external plugin receives the same core services and rules."""

    # -- .01 context services and execution policy --------------------------- #

    def test_ut_md_14_01_context_services_and_direct_execution(self) -> None:
        """UT-MD-14.01: PluginContext services and Capabilities.execution are honored."""
        alpha = self.install(
            "alpha",
            rows=(row("m1", NOW - 60),),
            capabilities=dict(CAPABILITIES, execution="direct"),
        )
        beta = self.install("beta", rows=(row("n1", NOW - 30),))
        config = self.config("alpha:alpha account", "beta:beta account")
        result = self.search(config)
        self.assertEqual([message["uid"] for message in result["messages"]], ["beta:n1", "alpha:m1"])
        alpha_instance = self.instances["alpha"][-1]
        beta_instance = self.instances["beta"][-1]
        context = alpha_instance.context
        self.assertEqual((context.driver, context.home), ("alpha", self.home))
        self.assertEqual(context.tmp_dir, self.home / "tmp" / "plugin-alpha")
        self.assertEqual(context.short_id("raw-message-id"), context.short_id("raw-message-id"))
        self.assertNotEqual(context.short_id("raw-message-id"), context.short_id("other"))
        for service in (context.native_ids, context.emit_warning, context.log_event):
            self.assertIsNotNone(service)
        self.assertTrue(callable(context.abort_on_timeout))
        main = threading.get_ident()
        self.assertTrue(alpha_instance.query_threads)
        self.assertTrue(all(ident == main for ident in alpha_instance.query_threads))
        self.assertTrue(beta_instance.query_threads)
        self.assertTrue(all(ident != main for ident in beta_instance.query_threads))
        self.assertTrue(all(inst.closed for inst in self.instances["alpha"]))
        self.assertTrue(all(inst.closed for inst in self.instances["beta"]))

    # -- .02 load_headers for any driver -------------------------------------- #

    def test_ut_md_14_02_load_headers_delivers_headers_and_sender_warnings(self) -> None:
        """UT-MD-14.02: load_headers() feeds show.headers and the sender warnings."""
        headers = {
            "headers": {
                "From": "Plugin Sender <plugin@example.com>",
                "To": "User <user@example.com>",
                "Cc": "",
                "Subject": "Plugin message",
                "Date": "Tue, 14 Nov 2023 22:13:20 +0000",
                "Message-ID": "<m1@example.com>",
            },
            "authentication_results": "mx.example; spf=fail dkim=pass",
            "reply_to": "other@elsewhere.example",
            "read": True,
        }
        self.install(
            "alpha",
            rows=(row("m1", NOW - 60),),
            headers=headers,
        )
        config = self.config("alpha:alpha account")
        result = self.search(config)
        warnings = result["warnings"]
        self.assertIn(
            "W_SENDER_AUTH_FAILED: spf=fail dkim=pass in alpha:m1",
            warnings,
        )
        self.assertIn(
            "W_REPLY_TO_MISMATCH: reply-to domain differs from the sender domain in alpha:m1",
            warnings,
        )
        shown = self.show(config, "alpha:m1", fields=("headers",))
        message = shown["message"]
        self.assertEqual(message["headers"]["From"], "Plugin Sender <plugin@example.com>")
        self.assertEqual(message["headers"]["To"], "User <user@example.com>")
        self.assertEqual(message["headers"]["Cc"], "")
        instances = self.instances["alpha"]
        self.assertEqual(sum(instance.header_calls for instance in instances), 2)
        self.assertEqual(sum(instance.body_calls for instance in instances), 0)
        self.assertIn(
            "W_SENDER_AUTH_FAILED: spf=fail dkim=pass in alpha:m1", shown["warnings"]
        )

    def test_ut_md_14_02_headers_hook_absent_yields_no_sender_headers(self) -> None:
        """UT-MD-14.02: a plugin without load_headers() yields no sender warnings."""
        self.install("alpha", rows=(row("m1", NOW - 60),), headers_hook=False)
        config = self.config("alpha:alpha account")
        result = self.search(config)
        self.assertEqual(result["warnings"], [])
        instance = self.instances["alpha"][-1]
        self.assertEqual(instance.header_calls, 0)
        self.assertEqual(instance.body_calls, 0)

    # -- .03 generic HTML body normalization ---------------------------------- #

    def test_ut_md_14_03_body_html_converts_to_text_with_hidden_characters(self) -> None:
        """UT-MD-14.03: readable body_html yields text, hidden_chars and W_HIDDEN_CONTENT."""
        self.install(
            "alpha",
            rows=(
                row("m1", NOW - 60, subject="Visible"),
                row("m2", NOW - 30, subject="Hidden only"),
            ),
            bodies={
                "m1": {
                    "body_html": '<p>Hello <span style="display:none">secret</span>world</p>',
                    "body_text": "",
                },
                "m2": {
                    "body_html": '<span style="display:none">secret only</span>',
                    "body_text": "",
                },
            },
        )
        config = self.config("alpha:alpha account")
        shown = self.show(config, "alpha:m1", fields=("body_text", "source"))
        message = shown["message"]
        self.assertEqual(message["body_text"], "Hello world")
        self.assertEqual(message["source"], {"location": "store://alpha/m1", "partial": False})
        self.assertIn("W_HIDDEN_CONTENT: 6 hidden character(s) omitted from the body of alpha:m1",
                      shown["warnings"])
        hidden = self.show(config, "alpha:m2", fields=("body_text", "readable"))
        codes = [warning.split(":", 1)[0] for warning in hidden["warnings"]]
        self.assertIn("W_HTML_NO_TEXT", codes)
        self.assertIn("W_HIDDEN_CONTENT", codes)
        self.assertEqual(hidden["message"]["body_text"], "")
        found = self.search(config, subject=("Hidden only",), fields=("snippet", "body"))
        self.assertEqual(found["count"], 1)
        self.assertEqual(found["messages"][0]["snippet"], "")
        found_codes = [warning.split(":", 1)[0] for warning in found["warnings"]]
        self.assertIn("W_HTML_NO_TEXT", found_codes)
        self.assertIn("W_HIDDEN_CONTENT", found_codes)

    def test_ut_md_14_03_body_html_quotes_are_cut_for_any_plugin(self) -> None:
        """UT-MD-14.03: HTML quote segments from any plugin are removed like native ones."""
        html = (
            "<div>Reply text</div>"
            '<div class="gmail_quote"><div>old quoted</div></div>'
        )
        self.install(
            "alpha",
            rows=(row("m1", NOW - 60, subject="Re: Hello"),),
            bodies={"m1": {"body_html": html, "body_text": ""}},
        )
        config = self.config("alpha:alpha account")
        shown = self.show(config, "alpha:m1", fields=("body_text",))
        self.assertEqual(shown["message"]["quoted_chars"], 10)
        self.assertTrue(shown["message"]["body_text"].startswith("Reply text"))
        self.assertNotIn("old quoted", shown["message"]["body_text"])
        kept = self.show(config, "alpha:m1", fields=("body_text",), keep_quoted=True)
        self.assertEqual(kept["message"]["quoted_chars"], 0)
        self.assertIn("old quoted", kept["message"]["body_text"])

    # -- .04 reply_evidence and RF-91 quote cutting --------------------------- #

    def test_ut_md_14_04_reply_evidence_cuts_quotes_and_keep_quoted_keeps_them(self) -> None:
        """UT-MD-14.04: reply_evidence cuts quoted plain text for an external plugin."""
        quoted = "Thanks, see you.\n\n> quoted line from previous\n> second quoted line"
        self.install(
            "alpha",
            rows=(row("m1", NOW - 60, subject="Hello"),),
            bodies={"m1": {"body_text": quoted, "reply_evidence": True}},
        )
        config = self.config("alpha:alpha account")
        shown = self.show(config, "alpha:m1", fields=("body_text",))
        self.assertEqual(shown["message"]["quoted_chars"], 48)
        self.assertNotIn("quoted line from previous", shown["message"]["body_text"])
        kept = self.show(config, "alpha:m1", fields=("body_text",), keep_quoted=True)
        self.assertEqual(kept["message"]["quoted_chars"], 0)
        self.assertIn("quoted line from previous", kept["message"]["body_text"])
        found = self.search(config, text=("Thanks",), include_matches=True, fields=("snippet",))
        self.assertEqual(found["count"], 1)
        self.assertIn("matches", found["messages"][0])
        self.assertTrue(found["messages"][0]["matches"])
        self.assertEqual(found["scan"]["messages_read"], 1)

    # -- .05 excluded_reason and dedupe_key ----------------------------------- #

    def test_ut_md_14_05_excluded_reason_account_is_omitted_with_plugin_warning(self) -> None:
        """UT-MD-14.05: an account with excluded_reason is skipped and its warning reaches the sink."""
        accounts = (
            account_row("alpha"),
            account_row("alpha", "excluded", excluded_reason="store is read-only"),
        )
        mailboxes = (
            mailbox_row("alpha"),
            mailbox_row("alpha", "Excluded", account_suffix="excluded", is_inbox=False),
        )
        self.install(
            "alpha",
            rows=(row("m1", NOW - 60),),
            accounts=accounts,
            mailboxes=mailboxes,
            emit=(("W_STORE_EXCLUDED", "alpha account-excluded is excluded: read-only"),),
        )
        config = self.config("alpha:alpha account", "alpha:alpha account-excluded")
        result = self.search(config)
        self.assertEqual([message["uid"] for message in result["messages"]], ["alpha:m1"])
        self.assertIn(
            "W_STORE_EXCLUDED: alpha account-excluded is excluded: read-only",
            result["warnings"],
        )
        listed = search.run_mailboxes(config, registry=self.registry())
        self.assertEqual(
            sorted(account["uuid"] for account in listed["accounts"]),
            ["alpha-account", "alpha-account-excluded"],
        )
        self.assertNotIn("excluded_stores", listed)
        self.assertEqual(set(listed), {"accounts", "warnings"})

    def test_ut_md_14_05_dedupe_key_collapses_copies_and_missing_key_stays_unique(self) -> None:
        """UT-MD-14.05: equal dedupe_key collapses with duplicate_count; no key stays unique."""
        mailboxes = (
            mailbox_row("alpha"),
            mailbox_row("alpha", "Archive", is_inbox=False),
        )
        self.install(
            "alpha",
            rows=(
                row("m1", NOW - 60, mailbox_id="INBOX", dedupe_key="<same@example.com>"),
                row("m2", NOW - 50, mailbox_id="Archive", dedupe_key="<same@example.com>"),
                row("m3", NOW - 40, dedupe_key=None),
                row("m4", NOW - 30, dedupe_key=""),
            ),
            mailboxes=mailboxes,
        )
        (self.home / "config.toml").write_text(
            '[scope."alpha:alpha account"]\nmailbox_list = ["Archive"]\n',
            encoding="utf-8",
        )
        config = load_config(self.home, registry=self.registry())
        result = self.search(config, fields=("duplicate_count",), limit=10)
        self.assertEqual(result["count"], 3)
        by_uid = {message["uid"]: message for message in result["messages"]}
        kept = "alpha:m1"
        self.assertIn(kept, by_uid)
        self.assertNotIn("alpha:m2", by_uid)
        self.assertEqual(by_uid[kept]["duplicate_count"], 2)
        self.assertEqual(by_uid["alpha:m3"]["duplicate_count"], 1)
        self.assertEqual(by_uid["alpha:m4"]["duplicate_count"], 1)

    # -- .07 bind_command, capabilities and mailboxes without excluded_stores -- #

    def test_ut_md_14_07_bind_command_hook_and_mailboxes_shape(self) -> None:
        """UT-MD-14.07: bind_command receives each command; mailboxes has no excluded_stores."""
        self.install("alpha", rows=(row("m1", NOW - 60),), bind=True)
        config = self.config("alpha:alpha account")
        self.search(config)
        listed = search.run_mailboxes(config, registry=self.registry(), fields=("total",))
        self.assertEqual(set(listed), {"accounts", "warnings"})
        self.assertNotIn("excluded_stores", listed)
        folder = listed["accounts"][0]["mailboxes"][0]
        self.assertEqual((folder["path"], folder["included"], folder["total"]), ("INBOX", True, 0))
        self.assertEqual(self.instances["alpha"][-1].bound, ["mailboxes"])

    def test_ut_md_14_07_session_warnings_are_sanitized_and_grouped_generically(self) -> None:
        """UT-MD-14.07: emit_warning reaches warnings sanitized; plugin codes group generically."""
        self.install(
            "alpha",
            rows=(row("m1", NOW - 60), row("m2", NOW - 30)),
            emit=(
                ("W_MY_SESSION", "ready\x1b[31m now"),
                ("not_a_warning_code", "ignored"),
                ("W_MY_EMPTY", ""),
            ),
            bodies={
                "m1": {"warnings": ["W_PLUGIN_BODY: first"]},
                "m2": {"warnings": ["W_PLUGIN_BODY: second"]},
            },
        )
        config = self.config("alpha:alpha account")
        result = self.search(config, fields=("snippet",))
        self.assertIn("W_MY_SESSION: ready now", result["warnings"])
        self.assertIn("W_MY_EMPTY", result["warnings"])
        self.assertNotIn("not_a_warning_code: ignored", result["warnings"])
        envelope = output.build_success_envelope("search", result, generated_at="2023-11-14T00:00:00Z")
        self.assertIn(
            "W_PLUGIN_BODY (2): second in alpha:m2, first in alpha:m1",
            envelope["warnings"],
        )


class DegradationTests(MultiPluginCase):
    """UT-MD-15: partial degradation, total failure, cursors and warning sinks."""

    # -- .01 partial degradation in search, new and mailboxes ----------------- #

    def test_ut_md_15_01_search_continues_with_healthy_plugin_and_logs_failure(self) -> None:
        """UT-MD-15.01: an incompatible plugin is skipped with W_PLUGIN_UNAVAILABLE and logged."""
        self.install("alpha", rows=(row("m1", NOW - 60),))
        bad = self.install("bad", compat=incompatible())
        broken = self.install("broken", import_error=ImportError("missing dependency"))
        self.install("zeta", rows=(row("z1", NOW - 30),))
        config = self.config(
            "alpha:alpha account",
            "bad:bad account",
            "broken:broken account",
            "zeta:zeta account",
        )
        result = self.search(config)
        self.assertEqual(
            [message["uid"] for message in result["messages"]],
            ["zeta:z1", "alpha:m1"],
        )
        self.assertTrue(result["warnings"][0].startswith("W_PLUGIN_UNAVAILABLE: bad ["))
        self.assertIn("E_PLUGIN_INCOMPATIBLE|E_TEST_OS", result["warnings"][0])
        self.assertIn("needs a newer OS", result["warnings"][0])
        self.assertTrue(
            result["warnings"][1].startswith("W_PLUGIN_UNAVAILABLE: broken [E_PLUGIN_INCOMPATIBLE]:")
        )
        self.assertNotIn("|", result["warnings"][1])
        self.assertEqual(bad.load_calls, 1)
        self.assertEqual(broken.load_calls, 1)
        envelope = output.build_success_envelope("search", result)
        self.assertTrue(envelope["ok"])
        self.assertNotIn("errors", envelope)
        logs = " ".join(
            path.read_text(encoding="utf-8") for path in (self.home / "logs").glob("mailquery.log")
        )
        self.assertIn("event=plugin_unavailable", logs)
        self.assertIn("driver=bad", logs)
        self.assertIn("code=E_PLUGIN_INCOMPATIBLE", logs)
        self.assertIn("platform unsupported", logs)
        self.assertNotIn("Plugin message", logs)
        self.assertNotIn("plugin@example.com", logs)

    def test_ut_md_15_01_same_degradation_in_new_and_mailboxes(self) -> None:
        """UT-MD-15.01: search, new and mailboxes share the partial-degradation policy."""
        self.install("alpha", rows=(row("m1", NOW - 60),))
        self.install("bad", compat=incompatible())
        config = self.config("alpha:alpha account", "bad:bad account")
        new_result = self.new(config)
        self.assertEqual([message["uid"] for message in new_result["messages"]], ["alpha:m1"])
        self.assertTrue(new_result["warnings"][0].startswith("W_PLUGIN_UNAVAILABLE: bad ["))
        listed = search.run_mailboxes(config, registry=self.registry())
        self.assertEqual(
            [account["uuid"] for account in listed["accounts"]], ["alpha-account"]
        )
        self.assertTrue(listed["warnings"][0].startswith("W_PLUGIN_UNAVAILABLE: bad ["))
        logs = (self.home / "logs" / "mailquery.log").read_text(encoding="utf-8")
        self.assertIn("command=new", logs)
        self.assertIn("command=mailboxes", logs)
        self.assertGreaterEqual(logs.count("event=plugin_unavailable"), 2)

    # -- .02 total failure and direct show failure ---------------------------- #

    def test_ut_md_15_02_all_plugins_failing_raises_aggregated_error_in_order(self) -> None:
        """UT-MD-15.02: when every plugin fails, all failure lines are aggregated deterministically."""
        self.install("bad_one", compat=incompatible(plugin_code="E_FIRST"))
        self.install("bad_two", import_error=ImportError("no module"))
        config = self.config("bad_one:bad_one account", "bad_two:bad_two account")
        for command in ("search", "new", "mailboxes"):
            with self.subTest(command=command):
                with self.assertRaises(search_plugins.PluginUnavailableError) as caught:
                    if command == "search":
                        self.search(config)
                    elif command == "new":
                        self.new(config)
                    else:
                        search.run_mailboxes(config, registry=self.registry())
                error = caught.exception
                self.assertEqual(error.code, "E_PLUGIN_INCOMPATIBLE")
                self.assertEqual(len(error.errors), 2)
                self.assertTrue(error.errors[0].startswith("bad_one [E_PLUGIN_INCOMPATIBLE|E_FIRST]:"))
                self.assertTrue(error.errors[1].startswith("bad_two [E_PLUGIN_INCOMPATIBLE]:"))
                self.assertNotIn("|", error.errors[1])
                payload = error.to_payload(command)
                self.assertEqual(set(payload), {"ok", "command", "code", "errors", "hint"})
                self.assertFalse(payload["ok"])
                self.assertEqual(payload["command"], command)
                self.assertEqual(payload["code"], "E_PLUGIN_INCOMPATIBLE")
                self.assertEqual(payload["errors"], error.errors)
                self.assertTrue(payload["hint"])

    def test_ut_md_15_02_show_fails_directly_for_a_failed_driver(self) -> None:
        """UT-MD-15.02: show of a uid whose driver fails raises with every failed driver line."""
        self.install("alpha", rows=(row("m1", NOW - 60),))
        bad = self.install("bad", compat=incompatible(plugin_code="E_SHOW"))
        config = self.config("alpha:alpha account", "bad:bad account")
        with self.assertRaises(search_plugins.PluginUnavailableError) as caught:
            self.show(config, "bad:m1")
        error = caught.exception
        self.assertEqual(error.command, "show")
        self.assertEqual(error.code, "E_PLUGIN_INCOMPATIBLE")
        self.assertEqual(len(error.errors), 1)
        self.assertTrue(error.errors[0].startswith("bad [E_PLUGIN_INCOMPATIBLE|E_SHOW]:"))
        session_error = None
        try:
            search_plugins.open_for_uids(
                config, self.registry(), ("bad",), command="show", home=self.home
            )
        except search_plugins.PluginUnavailableError as exc:  # pragma: no cover - asserted below
            session_error = exc
        self.assertIsNotNone(session_error)
        self.assertEqual(bad.load_calls, 2)
        healthy = self.show(config, "alpha:m1")
        self.assertEqual(healthy["message"]["uid"], "alpha:m1")

    def test_ut_md_15_02_multiple_failed_drivers_in_directed_open_are_all_listed(self) -> None:
        """UT-MD-15.02: open_for_uids aggregates every failed driver of the requested uids."""
        self.install("bad_one", compat=incompatible(plugin_code="E_ONE"))
        self.install("bad_two", compat=incompatible(plugin_code="E_TWO"))
        config = self.config("bad_one:bad_one account", "bad_two:bad_two account")
        with self.assertRaises(search_plugins.PluginUnavailableError) as caught:
            search_plugins.open_for_uids(
                config,
                self.registry(),
                ("bad_two", "bad_one"),
                command="attachment",
                home=self.home,
            )
        self.assertEqual(
            [line.split(" ", 1)[0] for line in caught.exception.errors],
            ["bad_two", "bad_one"],
        )
        self.assertTrue(caught.exception.errors[0].startswith("bad_two [E_PLUGIN_INCOMPATIBLE|E_TWO]:"))
        self.assertTrue(caught.exception.errors[1].startswith("bad_one [E_PLUGIN_INCOMPATIBLE|E_ONE]:"))

    def test_ut_md_15_02_show_rejects_undeclared_and_uninstalled_drivers_without_loading(self) -> None:
        """UT-MD-15.02: undeclared drivers are E_ACCOUNT_NOT_IN_SCOPE; unknown ones E_DRIVER_UNKNOWN."""
        alpha = self.install("alpha", rows=(row("m1", NOW - 60),))
        other = self.install("other", rows=(row("o1", NOW - 60),))
        config = self.config("alpha:alpha account")
        with self.assertRaises(MailqueryError) as undeclared:
            self.show(config, "other:o1")
        self.assertEqual(undeclared.exception.code, "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertEqual(other.load_calls, 0)
        with self.assertRaises(MailqueryError) as uninstalled:
            self.show(config, "ghost:m1")
        self.assertEqual(uninstalled.exception.code, "E_DRIVER_UNKNOWN")
        self.assertEqual(alpha.load_calls, 0)
        manual = Config(
            home=self.home,
            scopes=(ScopeEntry(key="ghost:ghost account", driver="ghost", account="ghost account"),),
        )
        with self.assertRaises(MailqueryError) as in_scope:
            search.run_mailboxes(manual, registry=self.registry())
        self.assertEqual(in_scope.exception.code, "E_DRIVER_UNKNOWN")

    # -- .03 per-driver cursors and partial first run ------------------------- #

    def test_ut_md_15_03_new_advances_only_healthy_cursors_and_names_first_run_drivers(self) -> None:
        """UT-MD-15.03: new emits per-driver cursors, preserves failed cursors and W_FIRST_RUN partial."""
        self.install(
            "alpha",
            rows=(
                row("m0", PREV - 100),
                row("m1", PREV + 100),
                row("m2", PREV - 5_000),
            ),
        )
        beta_date = PREV + 200
        self.install(
            "beta",
            rows=(
                row("b1", beta_date),
                row("b2", beta_date - 900),
            ),
        )
        self.install("bad", compat=incompatible())
        config = self.config(
            "alpha:alpha account", "beta:beta account", "bad:bad account"
        )
        self.write_state(
            {
                "alpha": {
                    "last_date_received": PREV,
                    "last_uid": "alpha:m0",
                    "emitted_uids": ["alpha:m0"],
                    "lookback_seconds": 600,
                    "updated_at": "2023-11-14T00:00:00+00:00",
                },
                "bad": {
                    "last_date_received": PREV - 50,
                    "last_uid": "bad:b0",
                    "emitted_uids": ["bad:b0"],
                    "lookback_seconds": 600,
                    "updated_at": "2023-11-14T00:00:00+00:00",
                },
            }
        )
        result = self.new(config)
        self.assertEqual(
            [message["uid"] for message in result["messages"]],
            ["alpha:m1", "beta:b1"],
        )
        self.assertEqual(list(result["cursors"]), ["alpha", "beta"])
        self.assertEqual(result["cursors"]["alpha"]["previous"], output.iso_timestamp(PREV))
        self.assertEqual(
            result["cursors"]["alpha"]["current"], output.iso_timestamp(PREV + 100)
        )
        self.assertIsNone(result["cursors"]["beta"]["previous"])
        self.assertEqual(
            result["cursors"]["beta"]["current"], output.iso_timestamp(beta_date)
        )
        self.assertTrue(result["warnings"][0].startswith("W_PLUGIN_UNAVAILABLE: bad ["))
        last = result["warnings"][-1]
        self.assertTrue(last.startswith("W_FIRST_RUN: first run for beta:"))
        self.assertNotIn("alpha", last)
        self.assertIn("last 10min", last)
        state = self.load_state()
        self.assertEqual(set(state["cursors"]), {"alpha", "beta", "bad"})
        self.assertEqual(state["cursors"]["alpha"]["last_date_received"], PREV + 100)
        self.assertIn("alpha:m1", state["cursors"]["alpha"]["emitted_uids"])
        self.assertEqual(state["cursors"]["beta"]["last_date_received"], beta_date)
        self.assertEqual(state["cursors"]["bad"]["last_date_received"], PREV - 50)
        self.assertEqual(state["cursors"]["bad"]["emitted_uids"], ["bad:b0"])

    def test_ut_md_15_03_first_run_names_every_driver_and_peek_does_not_save(self) -> None:
        """UT-MD-15.03: W_FIRST_RUN names all first-run drivers; --peek never advances or saves."""
        self.install(
            "alpha",
            rows=(row("a1", NOW - 100), row("a2", NOW - 900)),
        )
        self.install("beta", rows=(row("b1", NOW - 50),))
        config = self.config("alpha:alpha account", "beta:beta account")
        peeked = self.new(config, peek=True)
        self.assertEqual(peeked["count"], 2)
        self.assertEqual(
            peeked["cursors"],
            {
                "alpha": {"previous": None, "current": None},
                "beta": {"previous": None, "current": None},
            },
        )
        warning = peeked["warnings"][-1]
        self.assertTrue(warning.startswith("W_FIRST_RUN: first run for alpha, beta:"))
        self.assertFalse((self.home / "state.json").exists())
        first = self.new(config)
        self.assertEqual(first["count"], 2)
        self.assertTrue(first["warnings"][-1].startswith("W_FIRST_RUN: first run for alpha, beta:"))
        self.assertTrue((self.home / "state.json").exists())
        second = self.new(config)
        self.assertEqual(second["messages"], [])
        self.assertEqual(list(second["cursors"]), ["alpha", "beta"])
        for driver in ("alpha", "beta"):
            self.assertIsNotNone(second["cursors"][driver]["previous"])
            self.assertEqual(
                second["cursors"][driver]["current"],
                second["cursors"][driver]["previous"],
            )
        self.assertFalse(any("W_FIRST_RUN" in w for w in second["warnings"]))

    def test_ut_md_15_03_first_run_without_messages_reports_null_cursors_and_first_run(self) -> None:
        """UT-MD-15.03: a first run that emits nothing reports null cursors and W_FIRST_RUN."""
        self.install("alpha")
        config = self.config("alpha:alpha account")
        result = self.new(config)
        self.assertEqual(result["messages"], [])
        self.assertEqual(result["cursors"], {"alpha": {"previous": None, "current": None}})
        self.assertTrue(result["warnings"][-1].startswith("W_FIRST_RUN: first run for alpha:"))
        self.assertFalse((self.home / "state.json").exists())

    def test_ut_md_15_03_excluded_only_scope_warns_no_accounts_and_keeps_state(self) -> None:
        """UT-MD-15.03: with no readable declared account new warns W_NO_ACCOUNTS and emits no cursors."""
        accounts = (
            account_row("alpha"),
            account_row("alpha", "excluded", excluded_reason="not local"),
        )
        self.install(
            "alpha",
            rows=(row("m1", NOW - 60),),
            accounts=accounts,
            emit=(("W_STORE_EXCLUDED", "alpha account-excluded is excluded: not local"),),
        )
        config = self.config("alpha:alpha account-excluded")
        result = self.new(config)
        self.assertEqual(result["messages"], [])
        self.assertEqual(result["cursors"], {})
        self.assertEqual(result["warnings"][0], search.NO_ACCOUNTS_WARNING)
        self.assertIn(
            "W_STORE_EXCLUDED: alpha account-excluded is excluded: not local",
            result["warnings"],
        )
        self.assertFalse((self.home / "state.json").exists())

    # -- .04 mailboxes without scopes opens no plugin ------------------------- #

    def test_ut_md_15_04_mailboxes_without_scopes_opens_no_plugin(self) -> None:
        """UT-MD-15.04: mailboxes without [scope] returns accounts [] and W_NO_ACCOUNTS unopened."""
        alpha = self.install("alpha", rows=(row("m1", NOW - 60),))
        (self.home / "config.toml").write_text("", encoding="utf-8")
        config = load_config(self.home, registry=self.registry())
        result = search.run_mailboxes(config, registry=self.registry())
        self.assertEqual(set(result), {"accounts", "warnings"})
        self.assertEqual(result["accounts"], [])
        self.assertEqual(result["warnings"], [search.NO_ACCOUNTS_WARNING])
        self.assertEqual(alpha.load_calls, 0)
        found = self.search(config)
        self.assertEqual(found["count"], 0)
        self.assertEqual(found["warnings"], [search.NO_ACCOUNTS_WARNING])
        self.assertEqual(alpha.load_calls, 0)
