"""Unit tests for the multi-driver engine (UT-MD-01..07; PRD §6.5, §11.2).

Two layers are covered:

* the command functions (``search.run_search``/``run_new``/``run_show``/
  ``run_mailboxes``) with the synthetic Apple Mail fixture plus the API 1 plugin
  double as a second driver: merge and total order, global cursor, limits,
  mailboxes composition and ``show`` dispatch;
* the CLI with an injected :class:`BackendRegistry` (the registry seam):
  declared-driver loading, fail-fast, closing and the ``event=start`` log.

Every path is temporary (fixture store, fake home): the tests never read the
real mail client or ``~/.mailquery``.
"""

from __future__ import annotations

import io
import json
import logging
import sqlite3
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import timedelta
from unittest import mock

from mailquery import cli as cli_mod
from mailquery import search
from mailquery.search import DEFAULT_ROW_FIELDS
from mailquery.backends.registry import BackendRegistry
from mailquery.config import load_config
from mailquery.errors import MailqueryError
from mailquery.plugins import PluginError, Reason
from mailquery.state import StateStore
from mailquery_plugins.apple_mail import AppleMailBackend
from tests.fakes.plugin import (
    ACCOUNT_LABEL as PLUGIN_ACCOUNT_LABEL,
    ACCOUNT_UUID as PLUGIN_ACCOUNT_UUID,
    CAPABILITIES as PLUGIN_CAPABILITIES,
    DEFAULT_ATTACHMENTS as PLUGIN_ATTACHMENTS,
    DRIVER as PLUGIN_DRIVER,
    FakeEntryPoint,
    FakePluginBackend,
    plugin_class,
    plugin_factory,
)
from tests.fixtures.make_fixtures import (
    ACCOUNT_GMAIL,
    ACCOUNT_ICLOUD,
    ACCOUNT_LOCAL,
    DEFAULT_CONFIG,
    GMAIL_LABEL,
    ICLOUD_LABEL,
    build_store,
    prefixed_uid,
    write_config,
    write_state,
)
from tests.fixtures.plugin_harness import apple_mail_spy_entry
from tests.show_helpers import shown_message, run_show_message

PLUGIN_ACCOUNT_BLOCK = f'[scope."{PLUGIN_DRIVER}:{PLUGIN_ACCOUNT_LABEL}"]'

#: Default fixture config plus one plugin account: apple_mail + graph.
MULTI_CONFIG = f"{DEFAULT_CONFIG}\n{PLUGIN_ACCOUNT_BLOCK}\n"

#: Only the plugin declares an account: the native driver stays out of scope.
PLUGIN_ONLY_CONFIG = f"{PLUGIN_ACCOUNT_BLOCK}\n"

#: Only the Apple Mail driver.
ICLOUD_ONLY_CONFIG = f'[scope."apple_mail:{ICLOUD_LABEL}"]\n'

#: Two Apple Mail accounts with the shared duplicate plus the plugin.
DEDUPE_MULTI_CONFIG = (
    f'[scope."apple_mail:{ICLOUD_LABEL}"]\nmailbox_list = ["Facturas", "Archivo"]\n\n'
    f'[scope."apple_mail:{GMAIL_LABEL}"]\nmailbox_list = ["[Gmail]/All Mail"]\n\n'
    f"{PLUGIN_ACCOUNT_BLOCK}\n"
)

#: Default ``search`` order of the Apple Mail fixture (search_default.json).
APPLE_SEARCH_ORDER = [
    prefixed_uid(83170),
    prefixed_uid(83160),
    prefixed_uid(83150),
    prefixed_uid(83143),
    prefixed_uid(83210),
    prefixed_uid(2714),
    prefixed_uid(83220),
    prefixed_uid(83200),
    prefixed_uid(79658),
    prefixed_uid(83180),
    prefixed_uid(830),
    prefixed_uid(83190),
]


def _close_log_handlers() -> None:
    """Release the log file ``cli.main`` leaves open (Windows cannot delete it)."""
    logger = logging.getLogger("mailquery")
    for handler in list(logger.handlers):
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)
            handler.close()


def capturing_factory(**instance_kwargs):
    """``plugin_factory`` that records every instance the core builds (close test)."""
    base = plugin_factory(**instance_kwargs)
    created: list[FakePluginBackend] = []

    def wrapper(context=None):
        instance = base(context)
        created.append(instance)
        return instance

    wrapper.driver = base.driver
    wrapper.plugin_api = base.plugin_api
    wrapper.capabilities = base.capabilities
    wrapper.native_order = base.native_order
    wrapper.check_compatibility = base.check_compatibility
    return wrapper, created


class MultiDriverCase(unittest.TestCase):
    """One temporary Apple Mail fixture plus the plugin double per test."""

    def registry_for(self, *entries: FakeEntryPoint) -> BackendRegistry:
        """Registry with the fixture Apple Mail entry and the given plugin entries."""
        return BackendRegistry(entry_points=[apple_mail_spy_entry(self.backend), *entries])

    def setUp(self) -> None:
        self.fx = build_store()
        self.addCleanup(self.fx.cleanup)
        self.addCleanup(_close_log_handlers)
        self.backend = AppleMailBackend(
            None, mail_root=self.fx.mail_root, accounts_db=self.fx.accounts_db,
            tmp_root=self.fx.home / "tmp",
        )
        self.backend.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
        self.addCleanup(AppleMailBackend.close, self.backend)
        self.backend.close = lambda: None
        self.registry = self.registry_for(
            FakeEntryPoint(PLUGIN_DRIVER, plugin=FakePluginBackend)
        )
        self.use_config(MULTI_CONFIG)

    # -- fixture helpers ---------------------------------------------------- #

    def use_config(self, content: str):
        write_config(self.fx.home, content)
        self.config = load_config(self.fx.home, registry=self.registry)
        return self.config

    def timestamp(self, *, minutes_ago: float = 0, seconds_ago: float = 0) -> int:
        moment = self.fx.now - timedelta(minutes=minutes_ago, seconds=seconds_ago)
        return int(moment.timestamp())

    def plugin_row(
        self,
        native_id: str,
        *,
        minutes_ago: float,
        native_order_key: str | None = None,
        **extra,
    ):
        date = self.timestamp(minutes_ago=minutes_ago)
        row = {
            "uid": native_id,
            "native_order_key": native_id if native_order_key is None else native_order_key,
            "global_message_id": 0,
            "subject": f"Plugin {native_id}",
            "sender_name": "Plugin Sender",
            "sender_address": "plugin@example.com",
            "date_sent": date,
            "date_received": date,
            "mailbox_id": "graph-inbox",
            "read": 0,
            "flagged": 0,
            "size": 10,
            "message_id": f"<{native_id}@plugin.example>",
            "has_attachments": False,
        }
        row.update(extra)
        return row

    def fresh_state(self) -> StateStore:
        path = self.fx.home / "state.json"
        path.unlink(missing_ok=True)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return StateStore(self.fx.home)

    def read_state(self) -> dict:
        return json.loads((self.fx.home / "state.json").read_text(encoding="utf-8"))

    def seed_cursor(
        self, *, minutes_ago: float = 60, last_uid: str | None = None,
        emitted_uids: tuple[str, ...] = (), cursors: dict | None = None,
    ) -> StateStore:
        if cursors is None:
            cursor_uid = last_uid or prefixed_uid(83143)
            driver = cursor_uid.split(":", 1)[0]
            cursors = {driver: self._cursor(minutes_ago, cursor_uid, emitted_uids)}
        payload = {
            "schema": 3, "updated_at": "2023-11-14T00:00:00+00:00",
            "last_run": None, "cursors": cursors,
        }
        write_state(self.fx.home, payload)
        return StateStore(self.fx.home)

    def _cursor(self, minutes_ago: float, last_uid: str, emitted: tuple[str, ...] = ()) -> dict:
        """One schema-3 cursor entry dated ``minutes_ago`` before the fixture clock."""
        return {
            "last_date_received": self.timestamp(minutes_ago=minutes_ago),
            "last_uid": last_uid, "emitted_uids": list(emitted),
            "lookback_seconds": 600, "updated_at": "2023-11-14T00:00:00+00:00",
        }

    # -- command helpers ---------------------------------------------------- #

    def run_search(self, plugin: FakePluginBackend, **filters):
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        return search.run_search(
            self.config, search.Filters(**filters), registry=registry, fields=("all",),
        )

    def run_new(
        self, plugin: FakePluginBackend | None = None, *, state_store: StateStore | None = None,
        peek: bool = False, limit: int | None = None, drivers: dict | None = None,
    ):
        store = state_store if state_store is not None else self.fresh_state()
        mapping = (
            {PLUGIN_DRIVER: plugin}
            if drivers is None and plugin is not None
            else (drivers or {})
        )
        entries = [FakeEntryPoint(driver, plugin=instance) for driver, instance in mapping.items()]
        return search.run_new(
            self.config,
            store,
            peek=peek,
            limit=limit,
            registry=self.registry_for(*entries),
            clock=lambda: self.fx.now.timestamp(),
            fields=("all",),
        )

    def run_mailboxes(self, plugin: FakePluginBackend, fields=None):
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        return search.run_mailboxes(self.config, registry=registry, fields=fields)

    def run_cli(self, *argv: str, registry: BackendRegistry | None = None):
        registry = registry or self.registry
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli_mod, "BackendRegistry", lambda *a, **k: registry),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = cli_mod.main(list(argv), home=self.fx.home)
        raw = stdout.getvalue()
        payload = json.loads(raw) if raw.strip() else None
        return code, payload, stderr.getvalue()

    def run_cli_ok(self, *argv: str, **kwargs) -> dict:
        code, payload, stderr = self.run_cli(*argv, **kwargs)
        self.assertEqual(code, 0, f"{argv} failed: {payload} {stderr}")
        assert payload is not None
        self.assertTrue(payload.get("ok"), payload)
        return payload

    def run_cli_error(self, *argv: str, **kwargs):
        code, payload, stderr = self.run_cli(*argv, **kwargs)
        self.assertIsNotNone(payload)
        assert payload is not None
        self.assertFalse(payload.get("ok"), payload)
        self.assertNotIn("messages", payload)
        self.assertNotIn("accounts", payload)
        return code, payload, stderr

    def log_text(self) -> str:
        return (self.fx.home / "logs" / "mailquery.log").read_text(encoding="utf-8")

    def start_lines(self) -> list[str]:
        return [line for line in self.log_text().splitlines() if "event=start" in line]

    @staticmethod
    def uids(payload: dict) -> list[str]:
        return [message["uid"] for message in payload["messages"]]


# --------------------------------------------------------------------------- #
# UT-MD-01 — declared-driver loading and fail-fast (AC-04)
# --------------------------------------------------------------------------- #


class DriverLifecycleTest(MultiDriverCase):
    def test_ut_md_01_01_only_declared_drivers_are_loaded(self) -> None:
        """UT-MD-01.01: only drivers declared in [scope] (plus the native) are loaded."""
        graph_entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_factory())
        other_entry = FakeEntryPoint("other", plugin=plugin_class(driver="other"))
        registry = self.registry_for(graph_entry, other_entry)
        payload = self.run_cli_ok("mailboxes", registry=registry)
        self.assertEqual(payload["command"], "mailboxes")
        self.assertEqual(graph_entry.load_calls, 1, "the declared plugin is loaded")
        self.assertEqual(other_entry.load_calls, 0, "the undeclared plugin is not imported")
        start = self.start_lines()
        self.assertEqual(len(start), 1)
        self.assertRegex(start[0], r"event=start command=mailboxes drivers=apple_mail,graph$")
        self.assertNotIn("other", start[0])

    def test_ut_md_01_02_declared_driver_that_does_not_load_fails_without_partial_results(self) -> None:
        """UT-MD-01.02: an unimportable declared plugin fails with E_PLUGIN_INCOMPATIBLE."""
        self.use_config(PLUGIN_ONLY_CONFIG)
        broken = FakeEntryPoint(
            PLUGIN_DRIVER, import_error=ImportError("No module named 'missing_dep'")
        )
        registry = self.registry_for(broken)
        code, payload, stderr = self.run_cli_error("mailboxes", registry=registry)
        self.assertEqual(code, 3)
        self.assertEqual(payload["code"], "E_PLUGIN_INCOMPATIBLE")
        self.assertEqual(set(payload), {"ok", "command", "code", "errors", "hint"})
        self.assertTrue(stderr.strip())

    def test_ut_md_01_03_runtime_driver_failure_fails_without_partial_messages(self) -> None:
        """UT-MD-01.03: a driver that fails mid-merge fails the command, no messages[]."""
        failing = plugin_factory(
            failures={
                "query": MailqueryError(
                    "E_PLUGIN_FAILED", "plugin query failed", "retry the command"
                )
            }
        )
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=failing))
        code, payload, _ = self.run_cli_error("search", "--since", "1y", registry=registry)
        self.assertEqual(code, 3)
        self.assertEqual(payload["code"], "E_PLUGIN_FAILED")
        self.assertNotIn("messages", payload)

    def test_ut_md_01_04_every_open_driver_is_closed_even_on_failure(self) -> None:
        """UT-MD-01.04: all opened drivers are closed (best effort) when the command fails."""
        failing, created = capturing_factory(
            failures={
                "query": MailqueryError(
                    "E_PLUGIN_FAILED", "plugin query failed", "retry the command"
                )
            }
        )
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=failing))
        with mock.patch.object(self.backend, "close", wraps=self.backend.close) as close_mock:
            code, _payload, _ = self.run_cli(
                "search", "--since", "1y", registry=registry
            )
        self.assertEqual(code, 3)
        self.assertTrue(close_mock.called, "the native driver is closed")
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed, "the plugin driver is closed")


# --------------------------------------------------------------------------- #
# UT-MD-02 — merge and total order (AC-04, PRD §11.3)
# --------------------------------------------------------------------------- #


class MergeOrderTest(MultiDriverCase):
    def test_ut_md_02_01_search_merges_two_drivers_in_total_order(self) -> None:
        """UT-MD-02.01: search order is (date_received DESC, driver ASC, key DESC)."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=12),
                self.plugin_row("P2", minutes_ago=25),
            ]
        )
        payload = self.run_search(plugin)
        expected = [
            prefixed_uid("P1", PLUGIN_DRIVER),
            prefixed_uid(83170),
            prefixed_uid(83160),
            prefixed_uid("P2", PLUGIN_DRIVER),
            *APPLE_SEARCH_ORDER[2:],
        ]
        self.assertEqual(self.uids(payload), expected)
        self.assertEqual(payload["count"], 14)
        self.assertIs(payload["truncated"], False)

    def test_ut_md_02_02_new_merges_ascending_and_advances_the_cursor(self) -> None:
        """UT-MD-02.02: new is ascending; the cursor advances with the last emitted."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=16),
                self.plugin_row("P2", minutes_ago=18),
            ]
        )
        payload = self.run_new(plugin)
        self.assertEqual(
            self.uids(payload),
            [
                prefixed_uid(83160),
                prefixed_uid("P2", PLUGIN_DRIVER),
                prefixed_uid("P1", PLUGIN_DRIVER),
                prefixed_uid(83170),
            ],
        )
        state = self.read_state()
        self.assertEqual(
            state["cursors"]["apple_mail"]["last_uid"], prefixed_uid(83170)
        )
        emitted = {
            uid
            for cursor in state["cursors"].values()
            for uid in cursor["emitted_uids"]
        }
        self.assertEqual(
            emitted,
            {
                prefixed_uid(83160),
                prefixed_uid("P1", PLUGIN_DRIVER),
                prefixed_uid("P2", PLUGIN_DRIVER),
                prefixed_uid(83170),
            },
        )

    def test_ut_md_02_03_same_message_id_in_two_drivers_is_two_results(self) -> None:
        """UT-MD-02.03: no cross-driver dedupe; duplicate_count is per driver."""
        self.use_config(DEDUPE_MULTI_CONFIG)
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row(
                    "P1", minutes_ago=59, message_id="<duplicate-4@fixture.example>"
                )
            ]
        )
        payload = self.run_search(plugin)
        shared = [
            message
            for message in payload["messages"]
            if message["message_id"] == "<duplicate-4@fixture.example>"
        ]
        self.assertEqual(len(shared), 2, "one result per driver")
        by_uid = {message["uid"]: message for message in shared}
        self.assertEqual(by_uid[prefixed_uid(83143)]["duplicate_count"], 2)
        self.assertEqual(
            by_uid[prefixed_uid("P1", PLUGIN_DRIVER)]["duplicate_count"], 1
        )

    def test_ut_md_02_04_duplicate_inside_a_driver_keeps_the_canonical_copy(self) -> None:
        """UT-MD-02.04: in-driver dedupe keeps INBOX and counts the copies."""
        self.use_config(DEDUPE_MULTI_CONFIG)
        plugin = FakePluginBackend(rows=[self.plugin_row("P1", minutes_ago=12)])
        payload = self.run_search(plugin)
        canonical = {
            message["uid"]: message for message in payload["messages"]
        }[prefixed_uid(83143)]
        self.assertEqual(canonical["duplicate_count"], 2)
        self.assertEqual(canonical["mailbox"], f"{ICLOUD_LABEL}/INBOX")
        self.assertNotIn(prefixed_uid(83142), self.uids(payload))

    def test_ut_md_02_05_native_order_key_is_compared_by_capability(self) -> None:
        """UT-MD-02.05: numeric keys compare as ints, text keys as text."""
        self.use_config(PLUGIN_ONLY_CONFIG)
        cases = (
            ("numeric", ["9", "10"], ["10", "9"]),
            ("text", ["9", "10"], ["9", "10"]),
        )
        for capability, keys, expected in cases:
            with self.subTest(native_order=capability):
                capabilities = dict(PLUGIN_CAPABILITIES, native_order=capability)
                plugin = FakePluginBackend(
                    rows=[
                        self.plugin_row(key, minutes_ago=5, native_order_key=key)
                        for key in keys
                    ],
                    capabilities=capabilities,
                )
                result = search.run_search(
                    self.config,
                    search.Filters(),
                    registry=self.registry_for(
                        FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)
                    ),
                )
                self.assertEqual(
                    self.uids(result),
                    [prefixed_uid(key, PLUGIN_DRIVER) for key in expected],
                )

    def test_ut_md_02_06_same_date_is_decided_by_driver_ascending(self) -> None:
        """UT-MD-02.06: at the same date the driver name decides (ASC in both orders)."""
        plugin = FakePluginBackend(rows=[self.plugin_row("P1", minutes_ago=15)])
        payload = self.run_search(plugin)
        uids = self.uids(payload)
        first = uids.index(prefixed_uid(83170))
        self.assertEqual(
            uids[first : first + 2],
            [prefixed_uid(83170), prefixed_uid("P1", PLUGIN_DRIVER)],
            "apple_mail sorts before graph at the same date",
        )


# --------------------------------------------------------------------------- #
# UT-MD-03 — mailboxes composition (AC-04, PRD §11.3)
# --------------------------------------------------------------------------- #


class MailboxesMergeTest(MultiDriverCase):
    def test_ut_md_03_01_lists_are_concatenated_in_scope_block_order(self) -> None:
        """UT-MD-03.01: accounts and their folders follow the [scope] block order."""
        self.use_config(
            f"{PLUGIN_ACCOUNT_BLOCK}\n\n[scope.\"apple_mail:{ICLOUD_LABEL}\"]\n"
        )
        plugin = FakePluginBackend()
        payload = self.run_mailboxes(plugin)
        self.assertEqual(
            [account["uuid"] for account in payload["accounts"][:2]],
            [PLUGIN_ACCOUNT_UUID, ACCOUNT_ICLOUD],
        )
        self.assertEqual(
            payload["accounts"][0]["mailboxes"][0]["path"], "INBOX"
        )
        self.assertEqual(
            [account["uuid"] for account in payload["accounts"]],
            [PLUGIN_ACCOUNT_UUID, ACCOUNT_ICLOUD, ACCOUNT_GMAIL, ACCOUNT_LOCAL],
        )
        self.assertTrue(
            all(account["declared"] for account in payload["accounts"][:2])
        )
        self.assertNotIn("excluded_stores", payload)

    def test_ut_md_03_02_plugin_accounts_are_opaque_and_have_no_excluded_stores(self) -> None:
        """UT-MD-03.02: plugin label/uuid are opaque and excluded_stores is omitted."""
        self.use_config(
            f"{PLUGIN_ACCOUNT_BLOCK}\n\n[scope.\"apple_mail:{ICLOUD_LABEL}\"]\n"
        )
        plugin = FakePluginBackend()
        payload = self.run_mailboxes(plugin)
        account = payload["accounts"][0]
        self.assertEqual(account["uuid"], PLUGIN_ACCOUNT_UUID)
        self.assertEqual(account["label"], PLUGIN_ACCOUNT_LABEL)
        self.assertIsNone(account["email"])
        self.assertIs(account["declared"], True)
        self.assertEqual(
            [folder["path"] for folder in account["mailboxes"]], ["INBOX"]
        )
        self.assertNotIn("excluded_stores", payload)

    def test_ut_md_03_03_undeclared_driver_contributes_nothing(self) -> None:
        """UT-MD-03.03: the native driver is not consulted when only the plugin is declared."""
        self.use_config(PLUGIN_ONLY_CONFIG)
        plugin = FakePluginBackend()
        payload = self.run_mailboxes(plugin)
        self.assertEqual(
            [account["uuid"] for account in payload["accounts"]],
            [PLUGIN_ACCOUNT_UUID],
        )
        self.assertNotIn(ACCOUNT_ICLOUD, [account["uuid"] for account in payload["accounts"]])


# --------------------------------------------------------------------------- #
# UT-MD-04 — global cursor and lookback (AC-04, PRD §11.2)
# --------------------------------------------------------------------------- #


class GlobalCursorTest(MultiDriverCase):
    def test_ut_md_04_01_every_driver_uses_the_same_watermark(self) -> None:
        """UT-MD-04.01: each driver is queried with its own last_date and lookback."""
        state_store = self.seed_cursor(
            cursors={
                "apple_mail": self._cursor(60, prefixed_uid(83143)),
                PLUGIN_DRIVER: self._cursor(60, prefixed_uid("P0", PLUGIN_DRIVER)),
            }
        )
        expected_since = self.timestamp(minutes_ago=70)
        plugin = FakePluginBackend(rows=[self.plugin_row("P1", minutes_ago=30)])
        with mock.patch.object(
            self.backend, "query", wraps=self.backend.query
        ) as native_query:
            self.run_new(plugin, state_store=state_store)
        native_since = [
            call.kwargs["since"] for call in native_query.call_args_list if "since" in call.kwargs
        ]
        self.assertEqual(native_since, [expected_since])
        plugin_since = [query["kwargs"].get("since") for query in plugin.queries]
        self.assertEqual(plugin_since[-1], expected_since)

    def test_ut_md_04_02_first_run_window_is_computed_over_the_merged_set(self) -> None:
        """UT-MD-04.02: the first-run window and the ring are merged and prefixed."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=16),
                self.plugin_row("P2", minutes_ago=18),
            ]
        )
        payload = self.run_new(plugin)
        self.assertEqual(payload["count"], 4)
        state = self.read_state()
        ring = [
            uid for cursor in state["cursors"].values() for uid in cursor["emitted_uids"]
        ]
        self.assertEqual(len(ring), 4)
        self.assertTrue(all(":" in uid for uid in ring))
        self.assertEqual(state["cursors"]["apple_mail"]["lookback_seconds"], 600)

    def test_ut_md_04_03_cursor_of_an_installed_but_undeclared_driver_is_kept(self) -> None:
        """UT-MD-04.03: installed-but-undeclared last_uid keeps the cursor and uses the date."""
        self.use_config(ICLOUD_ONLY_CONFIG)
        state_store = self.seed_cursor(
            minutes_ago=10,
            last_uid=prefixed_uid("P9", PLUGIN_DRIVER),
            emitted_uids=(prefixed_uid("P9", PLUGIN_DRIVER),),
        )
        payload = self.run_new(state_store=state_store)
        self.assertEqual(list(payload["cursors"]), ["apple_mail"])
        state = self.read_state()
        self.assertEqual(
            state["cursors"][PLUGIN_DRIVER]["last_uid"],
            prefixed_uid("P9", PLUGIN_DRIVER),
        )
        self.assertEqual(
            state["cursors"][PLUGIN_DRIVER]["last_date_received"],
            self.timestamp(minutes_ago=10),
        )

    def test_ut_md_04_04_ring_uids_of_undeclared_drivers_survive(self) -> None:
        """UT-MD-04.04: foreign ring uids stay in the ring and do not break new."""
        self.use_config(ICLOUD_ONLY_CONFIG)
        foreign = {
            "outlook": "outlook:ABC123",
            PLUGIN_DRIVER: prefixed_uid("P7", PLUGIN_DRIVER),
        }
        cursors = {
            driver: self._cursor(5, uid, (uid,)) for driver, uid in foreign.items()
        }
        state_store = self.seed_cursor(cursors=cursors)
        payload = self.run_new(state_store=state_store)
        state = self.read_state()
        for driver, uid in foreign.items():
            self.assertIn(uid, state["cursors"][driver]["emitted_uids"])
        for message in payload["messages"]:
            driver = message["uid"].split(":", 1)[0]
            self.assertIn(message["uid"], state["cursors"][driver]["emitted_uids"])


# --------------------------------------------------------------------------- #
# UT-MD-05 — limits and scan (AC-04, PRD §12.5)
# --------------------------------------------------------------------------- #


class LimitsMergeTest(MultiDriverCase):
    def test_ut_md_05_01_limit_is_applied_after_the_merge(self) -> None:
        """UT-MD-05.01: --limit is applied to the merged list; truncated/hint follow."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=12),
                self.plugin_row("P2", minutes_ago=25),
            ]
        )
        payload = self.run_search(plugin, limit=5)
        self.assertEqual(payload["count"], 5)
        self.assertEqual(
            self.uids(payload),
            [
                prefixed_uid("P1", PLUGIN_DRIVER),
                prefixed_uid(83170),
                prefixed_uid(83160),
                prefixed_uid("P2", PLUGIN_DRIVER),
                prefixed_uid(83150),
            ],
        )
        self.assertIs(payload["truncated"], True)
        self.assertIsNotNone(payload["hint"])
        self.assertIn("W_RESULTS_TRUNCATED", " ".join(payload["warnings"]))

    def test_ut_md_05_02_scan_counters_are_summed_per_driver(self) -> None:
        """UT-MD-05.02: scan.candidates and scan.messages_read add every driver."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=12, body_text="body one"),
                self.plugin_row("P2", minutes_ago=25, body_text="body two"),
            ]
        )
        multi = self.run_search(plugin)

        self.use_config(DEFAULT_CONFIG)
        native = search.run_search(
            self.config, search.Filters(), registry=self.registry_for(), fields=("all",)
        )
        self.use_config(PLUGIN_ONLY_CONFIG)
        only_plugin = search.run_search(
            self.config,
            search.Filters(),
            registry=self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)),
            fields=("all",),
        )
        self.assertEqual(
            multi["scan"]["candidates"],
            native["scan"]["candidates"] + only_plugin["scan"]["candidates"],
        )
        self.assertEqual(
            multi["scan"]["messages_read"],
            native["scan"]["messages_read"] + only_plugin["scan"]["messages_read"],
        )

    def test_ut_md_05_03_limit_above_the_total_is_not_truncated(self) -> None:
        """UT-MD-05.03: a limit above the merged total sets neither truncated nor hint."""
        plugin = FakePluginBackend(rows=[self.plugin_row("P1", minutes_ago=12)])
        payload = self.run_search(plugin, limit=200)
        self.assertIs(payload["truncated"], False)
        self.assertIsNone(payload["hint"])
        self.assertEqual(payload["count"], len(payload["messages"]))


# --------------------------------------------------------------------------- #
# UT-MD-06 — multi-driver log (AC-19, PRD §14)
# --------------------------------------------------------------------------- #


class MultiDriverLogTest(MultiDriverCase):
    def test_ut_md_06_01_start_logs_declared_drivers(self) -> None:
        """UT-MD-06.01: event=start names drivers=<declared list>."""
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_factory())
        registry = self.registry_for(entry)
        self.run_cli_ok("mailboxes", registry=registry)
        start = self.start_lines()
        self.assertEqual(len(start), 1)
        self.assertRegex(
            start[0],
            r"event=start command=mailboxes drivers=apple_mail,graph$",
        )

    def test_ut_md_06_02_log_has_no_uids_accounts_paths_or_terms(self) -> None:
        """UT-MD-06.02: the log never records uids, accounts, paths, subjects or terms."""
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_factory())
        registry = self.registry_for(entry)
        self.run_cli_ok("search", "--since", "1y", "--subject", "Invoice", registry=registry)
        log = self.log_text()
        forbidden = (
            "83170",
            "Invoice",
            "invoice-2026-10",
            str(self.fx.root),
            PLUGIN_ACCOUNT_UUID,
            PLUGIN_ACCOUNT_LABEL,
            "plugin@example.com",
        )
        for token in forbidden:
            self.assertNotIn(token, log)

    def test_ut_md_06_03_one_declared_driver_logs_that_driver(self) -> None:
        """UT-MD-06.03: with only a plugin declared, drivers= names only that driver."""
        self.use_config(PLUGIN_ONLY_CONFIG)
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_factory())
        registry = self.registry_for(entry)
        payload = self.run_cli_ok("mailboxes", registry=registry)
        self.assertEqual(
            [account["uuid"] for account in payload["accounts"]],
            [PLUGIN_ACCOUNT_UUID],
        )
        start = self.start_lines()
        self.assertRegex(
            start[-1],
            r"event=start command=mailboxes drivers=graph$",
        )


# --------------------------------------------------------------------------- #
# UT-MD-07 — show with a declared external driver (AC-05, AC-07)
# --------------------------------------------------------------------------- #


class ShowPluginTest(MultiDriverCase):
    def show_plugin(
        self,
        *,
        rows=None,
        capabilities=None,
        attachments=None,
        accounts=None,
        mailboxes=None,
    ):
        factory = plugin_factory(
            rows=rows,
            capabilities=capabilities,
            attachments=attachments,
            accounts=accounts,
            mailboxes=mailboxes,
        )
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=factory)
        return entry, self.registry_for(entry)

    def test_ut_md_07_01_show_loads_the_declared_plugin(self) -> None:
        """UT-MD-07.01: show <plugin>:<id> returns prefixed uid, body and attachments."""
        rows = [
            self.plugin_row("P1", minutes_ago=12, body_text="Remote body text"),
        ]
        _entry, registry = self.show_plugin(rows=rows)
        payload = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P1", "--fields", "all", registry=registry
        )
        message = shown_message(payload)
        self.assertEqual(message["uid"], prefixed_uid("P1", PLUGIN_DRIVER))
        self.assertEqual(message["body_text"], "Remote body text")
        self.assertIs(message["readable"], True)
        self.assertEqual(
            message["attachments"],
            [
                {"index": entry["index"], "name": entry["name"], "cached_path": None}
                for entry in PLUGIN_ATTACHMENTS
            ],
        )
        self.assertEqual(message["mailbox"], f"{PLUGIN_ACCOUNT_LABEL}/INBOX")

    def test_ut_md_07_02_body_local_false_warnings_are_preserved(self) -> None:
        """UT-MD-07.02: a non-local plugin body applies W_BODY_NOT_LOCAL/W_BODY_UNREADABLE."""
        cases = ("W_BODY_NOT_LOCAL", "W_BODY_UNREADABLE")
        for warning in cases:
            with self.subTest(warning=warning):
                rows = [
                    self.plugin_row(
                        "P1",
                        minutes_ago=12,
                        readable=False,
                        available=False,
                        warnings=[f"{warning}: the body is not available"],
                    )
                ]
                _entry, registry = self.show_plugin(rows=rows)
                payload = self.run_cli_ok(
                    "show", f"{PLUGIN_DRIVER}:P1", "--fields", "all", registry=registry
                )
                message = shown_message(payload)
                self.assertIs(message["readable"], False)
                self.assertTrue(
                    any(item.startswith(warning) for item in payload["warnings"])
                )
                self.assertEqual(len(message["attachments"]), len(PLUGIN_ATTACHMENTS))

    def test_ut_md_07_03_undeclared_plugin_is_not_loaded(self) -> None:
        """UT-MD-07.03: show of an installed-but-undeclared driver is E_ACCOUNT_NOT_IN_SCOPE."""
        self.use_config(ICLOUD_ONLY_CONFIG)
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin_factory())
        registry = self.registry_for(entry)
        code, payload, _ = self.run_cli_error(
            "show", f"{PLUGIN_DRIVER}:P1", registry=registry
        )
        self.assertEqual(code, 2)
        self.assertEqual(payload["code"], "E_ACCOUNT_NOT_IN_SCOPE")
        self.assertEqual(entry.load_calls, 0, "the plugin must not be imported")

    def test_ut_md_07_04_attachments_none_returns_no_attachments(self) -> None:
        """UT-MD-07.04: attachments='none' returns [] without calling the operation."""
        capabilities = dict(
            network=False,
            readonly="promise",
            body_local=True,
            attachments="none",
            native_order="text",
        )
        factory, created = capturing_factory(
            rows=[self.plugin_row("P1", minutes_ago=12)], capabilities=capabilities
        )
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=factory)
        payload = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P1", registry=self.registry_for(entry)
        )
        self.assertEqual(shown_message(payload)["attachments"], [])
        self.assertEqual(len(created), 1)
        self.assertNotIn("attachments", created[0].calls)

    def test_ut_md_07_05_remote_attachments_only_report_names_and_write_nothing(self) -> None:
        """UT-MD-07.05: remote attachments only report names; show writes and downloads nothing."""
        _entry, registry = self.show_plugin(
            rows=[self.plugin_row("P1", minutes_ago=12)]
        )
        payload = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P1", "--fields", "all", registry=registry
        )
        names = [entry["name"] for entry in shown_message(payload)["attachments"]]
        self.assertEqual(names, [entry["name"] for entry in PLUGIN_ATTACHMENTS])
        self.assertTrue(
            all(entry["cached_path"] is None for entry in shown_message(payload)["attachments"])
        )
        self.assertFalse((self.fx.home / "attachments").exists(), "show writes no cache")

    def test_ut_md_07_06_plugin_native_order_key_orders_search(self) -> None:
        """UT-MD-07.06: the plugin native_order_key (text) orders its search results."""
        self.use_config(PLUGIN_ONLY_CONFIG)
        rows = [
            self.plugin_row("P1", minutes_ago=5, native_order_key="A"),
            self.plugin_row("P2", minutes_ago=5, native_order_key="B"),
        ]
        plugin = FakePluginBackend(rows=rows)
        payload = search.run_search(
            self.config,
            search.Filters(),
            registry=self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)),
            fields=("all",),
        )
        self.assertEqual(
            self.uids(payload),
            [
                prefixed_uid("P2", PLUGIN_DRIVER),
                prefixed_uid("P1", PLUGIN_DRIVER),
            ],
        )


# --------------------------------------------------------------------------- #
# Runtime plugin errors and metadata timeout (UT-ERR-03.04, UT-ERR-04.05)
# --------------------------------------------------------------------------- #


class PluginRuntimeErrorTest(MultiDriverCase):
    """Fail-fast behavior of a mapped plugin error and of the metadata deadline."""

    def test_ut_err_03_04_mapped_plugin_error_has_no_partial_results_and_closes_drivers(
        self,
    ) -> None:
        """UT-ERR-03.04: a mapped plugin failure fails the command and closes every driver."""
        failing, created = capturing_factory(
            failures={"query": PluginError(Reason.BUSY, hint="the plugin is busy")}
        )
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=failing))
        with mock.patch.object(
            self.backend, "close", wraps=self.backend.close
        ) as close_mock:
            code, payload, _stderr = self.run_cli_error(
                "search", "--since", "1y", registry=registry
            )
        self.assertEqual(code, 5)
        assert payload is not None
        self.assertEqual(payload["code"], "E_CLIENT_BUSY")
        self.assertNotIn("messages", payload)
        self.assertNotIn("count", payload)
        self.assertTrue(close_mock.called, "the native driver is closed")
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed, "the plugin driver is closed")

    def test_ut_err_04_05_timeout_during_merge_fails_without_messages_and_closes(
        self,
    ) -> None:
        """UT-ERR-04.05: a merge timeout is E_CLIENT_TIMEOUT, no messages[], drivers closed."""
        slow, created = capturing_factory(delays={"query": 2.0})
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=slow))
        with (
            mock.patch("mailquery.plugins.api.METADATA_TIMEOUT_SECONDS", 0.2),
            mock.patch.object(
                self.backend, "close", wraps=self.backend.close
            ) as close_mock,
        ):
            code, payload, _stderr = self.run_cli_error(
                "search", "--since", "1y", registry=registry
            )
        self.assertEqual(code, 3)
        assert payload is not None
        self.assertEqual(payload["code"], "E_CLIENT_TIMEOUT")
        self.assertNotIn("messages", payload)
        self.assertTrue(close_mock.called, "the native driver is closed")
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed, "the plugin driver is closed")



# --------------------------------------------------------------------------- #
# UT-MD-08 -- conversation_id and --group-by thread with plugins
# --------------------------------------------------------------------------- #


class ConversationThreadPluginTest(MultiDriverCase):
    """UT-MD-08: the optional field and the thread key over the plugin double."""

    CONVERSATION = "999"

    def message_of(self, payload: dict, native_id: str) -> dict:
        wanted = prefixed_uid(native_id, PLUGIN_DRIVER)
        return next(
            message for message in payload["messages"] if message["uid"] == wanted
        )

    def test_ut_md_08_01_plugin_conversation_id_in_the_three_commands(self) -> None:
        """UT-MD-08.01: the plugin id shows in ``--fields`` and in ``show``."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row(
                    "P1", minutes_ago=5, conversation_id=self.CONVERSATION, body_text="Cuerpo"
                )
            ]
        )
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        filters = search.Filters(since=0.0, limit=200)
        default = search.run_search(self.config, filters, registry=registry)
        self.assertEqual(list(self.message_of(default, "P1")), list(DEFAULT_ROW_FIELDS))
        selected = search.run_search(
            self.config,
            filters,
            registry=registry,
            fields=("conversation_id",),
        )
        message = self.message_of(selected, "P1")
        self.assertEqual(list(message)[:2], ["uid", "conversation_id"])
        self.assertEqual(
            message["conversation_id"], f"{PLUGIN_DRIVER}:{self.CONVERSATION}"
        )
        complete = self.message_of(
            search.run_search(
                self.config,
                filters,
                registry=registry,
                fields=("all",),
            ),
            "P1",
        )
        self.assertEqual(
            list(complete).index("conversation_id"),
            list(complete).index("message_id") + 1,
        )
        new_payload = search.run_new(
            self.config,
            self.fresh_state(),
            peek=True,
            limit=10,
            clock=lambda: self.fx.now.timestamp(),
            registry=registry,
            fields=("conversation_id",),
        )
        self.assertEqual(
            self.message_of(new_payload, "P1")["conversation_id"],
            f"{PLUGIN_DRIVER}:{self.CONVERSATION}",
        )
        shown = search.run_show(
            self.config,
            "P1",
            driver=PLUGIN_DRIVER,
            registry=registry,
            fields=("all",),
        )
        keys = list(run_show_message(shown))
        self.assertEqual(keys.index("conversation_id"), keys.index("message_id") + 1)
        before = len(plugin.calls)
        selected_show = search.run_show(
            self.config,
            "P1",
            driver=PLUGIN_DRIVER,
            registry=registry,
            fields=("conversation_id",),
        )
        self.assertEqual(list(run_show_message(selected_show)), ["uid", "conversation_id"])
        self.assertEqual(
            run_show_message(selected_show)["conversation_id"],
            f"{PLUGIN_DRIVER}:{self.CONVERSATION}",
        )
        after = plugin.calls[before:]
        self.assertIn("find_message", after)
        self.assertNotIn("load_body", after)
        self.assertNotIn("attachments", after)

    def test_ut_md_08_02_invalid_values_are_null_in_one_group(self) -> None:
        """UT-MD-08.02: missing, empty or malformed values are null without error or warning."""
        rows = [
            self.plugin_row("none-value", minutes_ago=10, conversation_id=None),
            self.plugin_row("empty-value", minutes_ago=9, conversation_id=""),
            self.plugin_row("not-a-string", minutes_ago=8, conversation_id=123),
            self.plugin_row("with-space", minutes_ago=7, conversation_id="a b"),
            self.plugin_row("with-newline", minutes_ago=6, conversation_id="a\nb"),
            self.plugin_row("with-escape", minutes_ago=5, conversation_id="\x1b[31m"),
            self.plugin_row("leading-dot", minutes_ago=4, conversation_id=".abc"),
            self.plugin_row("double-dot", minutes_ago=3, conversation_id="a..b"),
            self.plugin_row("too-long", minutes_ago=2, conversation_id="x" * 1025),
            self.plugin_row("no-key", minutes_ago=1),
        ]
        plugin = FakePluginBackend(rows=rows)
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        plain = search.run_search(
            self.config,
            search.Filters(since=0.0, limit=200),
            registry=registry,
            fields=("conversation_id",),
        )
        self.assertEqual(plain["warnings"], [])
        plugin_uids = {prefixed_uid(row["uid"], PLUGIN_DRIVER) for row in rows}
        plain_rows = {
            message["uid"]: message
            for message in plain["messages"]
            if message["uid"] in plugin_uids
        }
        self.assertEqual(set(plain_rows), plugin_uids)
        for uid, message in plain_rows.items():
            with self.subTest(uid=uid):
                self.assertIsNone(message["conversation_id"])
        payload = search.run_search(
            self.config,
            search.Filters(since=0.0, limit=200),
            registry=registry,
            fields=("conversation_id",),
            group_by=("thread",),
        )
        self.assertEqual(payload["warnings"], [])
        self.assertEqual(len(payload["groups"]), 1)
        self.assertIs(payload["groups"][0]["thread"], None)
        uids = {message["uid"] for message in payload["groups"][0]["messages"]}
        for row in rows:
            self.assertIn(prefixed_uid(row["uid"], PLUGIN_DRIVER), uids)
        for message in payload["groups"][0]["messages"]:
            self.assertNotIn("conversation_id", message)

    def test_ut_md_08_03_same_native_id_is_two_groups(self) -> None:
        """UT-MD-08.03: the driver prefix keeps two drivers' equal ids apart."""
        fx = build_store()
        self.addCleanup(fx.cleanup)
        connection = sqlite3.connect(fx.envelope_index)
        try:
            connection.execute(
                "UPDATE messages SET conversation_id = ? WHERE ROWID = 2714",
                (int(self.CONVERSATION),),
            )
            connection.commit()
        finally:
            connection.close()
        backend = AppleMailBackend(
            None,
            mail_root=fx.mail_root,
            accounts_db=fx.accounts_db,
            tmp_root=fx.home / "tmp",
        )
        backend.capabilities = {**AppleMailBackend.capabilities, "execution": "direct"}
        self.addCleanup(AppleMailBackend.close, backend)
        plugin = FakePluginBackend(
            rows=[self.plugin_row("P1", minutes_ago=5, conversation_id=self.CONVERSATION)]
        )
        registry = BackendRegistry(
            entry_points=[
                apple_mail_spy_entry(backend),
                FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin),
            ]
        )
        payload = search.run_search(
            self.config,
            search.Filters(since=0.0, limit=200),
            registry=registry,
            group_by=("thread",),
        )
        threads = [group["thread"] for group in payload["groups"]]
        self.assertIn(f"apple_mail:{self.CONVERSATION}", threads)
        self.assertIn(f"{PLUGIN_DRIVER}:{self.CONVERSATION}", threads)
        self.assertEqual(len(threads), len(set(threads)))

    def test_ut_md_08_04_limit_and_group_cap(self) -> None:
        """UT-MD-08.04: ``--limit`` and the 100-group cap apply, and the field is omitted."""
        rows = [
            self.plugin_row(f"T{index}", minutes_ago=index, conversation_id=str(1000 + index))
            for index in range(101)
        ]
        rows.append(self.plugin_row("same-thread-2", minutes_ago=1, conversation_id=rows[0]["conversation_id"]))
        plugin = FakePluginBackend(rows=rows)
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin))
        payload = search.run_search(
            self.config,
            search.Filters(since=0.0, limit=1),
            registry=registry,
            fields=("all",),
            group_by=("thread",),
        )
        self.assertTrue(payload["truncated"])
        self.assertEqual(len(payload["groups"]), 100)
        self.assertIn("W_RESULTS_TRUNCATED", [w.split(":", 1)[0] for w in payload["warnings"]])
        for group in payload["groups"]:
            self.assertEqual(len(group["messages"]), 1)
            self.assertNotIn("conversation_id", group["messages"][0])


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()


# --------------------------------------------------------------------------- #
# UT-MD-09 — full uid in the warnings of a plugin message (AC-91)
# --------------------------------------------------------------------------- #


class PluginWarningUidTest(ShowPluginTest):
    def body_warning_show(self, warning: str) -> list[str]:
        rows = [self.plugin_row("P1", minutes_ago=12, warnings=[warning])]
        _entry, registry = self.show_plugin(rows=rows)
        payload = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P1", "--fields", "all", registry=registry
        )
        return payload["warnings"]

    def body_warning_search(self, warning: str) -> list[str]:
        rows = [self.plugin_row("P1", minutes_ago=12, warnings=[warning])]
        _entry, registry = self.show_plugin(rows=rows)
        payload = self.run_cli_ok(
            "search", "--since", "1y", "--fields", "snippet", registry=registry
        )
        return payload["warnings"]

    def test_ut_md_09_01_a_warning_without_uid_ends_in_the_full_uid(self) -> None:
        """UT-MD-09.01: a plugin body warning without uid ends in `` in <driver>:<native>``."""
        warning = "W_BODY_UNREADABLE: the plugin body is not readable"
        expected = f"{warning} in {PLUGIN_DRIVER}:P1"
        self.assertIn(expected, self.body_warning_show(warning))
        self.assertIn(expected, self.body_warning_search(warning))

    def test_ut_md_09_02_a_warning_with_the_native_id_names_the_prefixed_uid(self) -> None:
        """UT-MD-09.02: ``for uid <native>`` becomes ``for uid <driver>:<native>``."""
        warning = "W_EMLX_MISSING: no .emlx file for uid P1"
        for warnings in (self.body_warning_show(warning), self.body_warning_search(warning)):
            self.assertTrue([w for w in warnings if w.startswith("W_EMLX_MISSING") and f"{PLUGIN_DRIVER}:P1" in w])

    def test_ut_md_09_03_a_warning_that_already_names_the_full_uid_does_not_change(self) -> None:
        """UT-MD-09.03: a plugin warning naming ``<driver>:<native>`` is delivered unchanged."""
        warning = f"W_BODY_UNREADABLE: the body of {PLUGIN_DRIVER}:P1 is not readable"
        self.assertIn(warning, self.body_warning_show(warning))
        self.assertIn(warning, self.body_warning_search(warning))


# --------------------------------------------------------------------------- #
# UT-MD-10 — show with uids of several drivers (RF-90)
# --------------------------------------------------------------------------- #


class ShowManyDriversTest(ShowPluginTest):
    """UT-MD-10: one ``show`` call with uids of Apple Mail and of a plugin."""

    def mixed(self, *, failures=None, rows=None):
        rows = rows or [self.plugin_row("P1", minutes_ago=12), self.plugin_row("P2", minutes_ago=13)]
        factory = plugin_factory(rows=rows, failures=failures)
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=factory)
        return entry, self.registry_for(entry)

    def test_ut_md_10_01_uids_of_two_drivers_keep_the_order(self) -> None:
        """UT-MD-10.01: alternate uids keep the order and each driver opens once."""
        entry, registry = self.mixed()
        payload = self.run_cli_ok(
            "show",
            prefixed_uid(2714),
            f"{PLUGIN_DRIVER}:P1",
            prefixed_uid(83143),
            f"{PLUGIN_DRIVER}:P2",
            registry=registry,
        )
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [
                prefixed_uid(2714),
                f"{PLUGIN_DRIVER}:P1",
                prefixed_uid(83143),
                f"{PLUGIN_DRIVER}:P2",
            ],
        )
        self.assertEqual(payload["failed"], [])
        self.assertEqual(payload["not_delivered"], [])
        self.assertEqual(entry.load_calls, 1)

    def test_ut_md_10_02_plugin_rejections_are_per_uid(self) -> None:
        """UT-MD-10.02: ``invalid_uid`` and ``not_found`` of the plugin are per-uid failures."""
        rows = [
            self.plugin_row("P1", minutes_ago=12),
            self.plugin_row("P2", minutes_ago=13),
        ]
        factory = plugin_factory(rows=rows)
        entry = FakeEntryPoint(PLUGIN_DRIVER, plugin=factory)
        registry = self.registry_for(entry)
        payload = self.run_cli_ok(
            "show",
            prefixed_uid(2714),
            f"{PLUGIN_DRIVER}:P1",
            f"{PLUGIN_DRIVER}:P2",
            registry=registry,
        )
        self.assertEqual(len(payload["messages"]), 3)
        missing = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P9", prefixed_uid(2714), registry=registry
        )
        self.assertEqual(len(missing["messages"]), 1)
        self.assertEqual(len(missing["failed"]), 1)
        failure = missing["failed"][0]
        self.assertEqual(failure["uid"], f"{PLUGIN_DRIVER}:P9")
        self.assertEqual(failure["code"], "E_USAGE")
        self.assertIn("not found", failure["message"])

    def test_ut_md_10_03_a_plugin_that_does_not_load_fails_the_call(self) -> None:
        """UT-MD-10.03: a plugin that cannot be imported fails the whole call."""
        broken = FakeEntryPoint(PLUGIN_DRIVER, import_error=RuntimeError("boom"))
        registry = self.registry_for(broken)
        code, payload, stderr = self.run_cli(
            "show", prefixed_uid(2714), f"{PLUGIN_DRIVER}:P1", registry=registry
        )
        self.assertNotEqual(code, 0, stderr)
        assert payload is not None
        self.assertNotIn("messages", payload)
        self.assertIn(payload["code"], {"E_PLUGIN_FAILED", "E_PLUGIN_INCOMPATIBLE"})

    def test_ut_md_10_04_a_plugin_without_scope_fails_alone(self) -> None:
        """UT-MD-10.04: an installed plugin with no ``[scope]`` block is not loaded."""
        self.use_config(ICLOUD_ONLY_CONFIG)
        entry, registry = self.mixed()
        payload = self.run_cli_ok(
            "show", prefixed_uid(2714), f"{PLUGIN_DRIVER}:P1", registry=registry
        )
        self.assertEqual(len(payload["messages"]), 1)
        self.assertEqual([f["code"] for f in payload["failed"]], ["E_ACCOUNT_NOT_IN_SCOPE"])
        self.assertEqual(entry.load_calls, 0)

    def test_ut_md_10_05_a_plugin_failure_aborts_the_call(self) -> None:
        """UT-MD-10.05: an ``E_PLUGIN_FAILED`` while reading a uid aborts the call."""
        entry, registry = self.mixed(
            failures={"load_body": PluginError(Reason.BUSY, "the plugin failed")}
        )
        code, payload, stderr = self.run_cli(
            "show",
            f"{PLUGIN_DRIVER}:P1",
            prefixed_uid(2714),
            registry=registry,
        )
        self.assertNotEqual(code, 0, stderr)
        assert payload is not None
        self.assertNotIn("messages", payload)
        self.assertNotIn("warnings", payload)
        self.assertEqual(payload["code"], "E_CLIENT_BUSY")


class PluginQuotedBodyTests(MultiDriverCase):
    """UT-MD-11: quoted text in a plugin driver (``plugin_api = 1``)."""

    BODY = "Nueva nota.\n-----Original Message-----\nDe: Ana\nAsunto: Contrato\nHola.\n"

    def messages(self, plugin: FakePluginBackend) -> list[dict]:
        return self.run_search(plugin)["messages"]

    def test_ut_md_11_01_reply_subject_cuts_the_plugin_body(self) -> None:
        """UT-MD-11.01: a reply subject cuts the plugin body and reports the count."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row(
                    "P1",
                    minutes_ago=5,
                    subject="RE: Contrato",
                    body_text=self.BODY,
                )
            ]
        )
        messages = self.messages(plugin)
        message = messages[0]
        self.assertEqual(
            message["snippet"], "Nueva nota. [quoted text omitted: 57 chars]"
        )
        self.assertEqual(message["body"]["quoted_chars"], 57)
        kept = search.run_search(
            self.config,
            search.Filters(),
            registry=self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)),
            fields=("all",),
            keep_quoted=True,
        )
        self.assertIn("-----Original Message-----", kept["messages"][0]["snippet"])
        self.assertEqual(kept["messages"][0]["body"]["quoted_chars"], 0)

    def test_ut_md_11_02_subject_without_reply_prefix_keeps_the_body(self) -> None:
        """UT-MD-11.02: a plugin body without a reply prefix stays complete."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row(
                    "P1",
                    minutes_ago=5,
                    subject="Contrato",
                    body_text=self.BODY,
                    quote_segments=("ignored",),
                    reply_evidence=True,
                )
            ]
        )
        message = self.messages(plugin)[0]
        self.assertEqual(message["body"]["quoted_chars"], 0)
        self.assertIn("Original Message", message["snippet"])

# --------------------------------------------------------------------------- #
# UT-MD-12 -- mailbox as a string with plugins (RF-92, AC-106, AC-107)
# --------------------------------------------------------------------------- #


class PluginMailboxStringTests(MultiDriverCase):
    """UT-MD-12: the plugin driver reports ``"<label>/<path>"`` like the native one."""

    def _plugin_messages(self, payload: dict) -> list[dict]:
        rows = [
            message
            for message in payload["messages"]
            if str(message["uid"]).startswith(f"{PLUGIN_DRIVER}:")
        ]
        self.assertTrue(rows)
        return rows

    def test_ut_md_12_01_the_mailbox_is_the_label_and_path_string(self) -> None:
        """UT-MD-12.01: ``--fields mailbox``, ``--fields all``, ``new``, ``show`` and the key."""
        expected = f"{PLUGIN_ACCOUNT_LABEL}/INBOX"
        factory = plugin_factory(rows=[self.plugin_row("P1", minutes_ago=12)])
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=factory))

        searched = self.run_cli_ok(
            "search", "--since", "1y", "--fields", "mailbox", registry=registry
        )
        for message in self._plugin_messages(searched):
            self.assertEqual(message["mailbox"], expected)

        full = self.run_cli_ok(
            "search", "--since", "1y", "--fields", "all", registry=registry
        )
        for message in self._plugin_messages(full):
            self.assertIsInstance(message["mailbox"], str)
            self.assertEqual(message["mailbox"], expected)

        new = self.run_cli_ok("new", "--peek", "--fields", "mailbox", registry=registry)
        for message in self._plugin_messages(new):
            self.assertEqual(message["mailbox"], expected)

        shown = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P1", "--fields", "mailbox", registry=registry
        )
        self.assertEqual(shown["messages"][0]["mailbox"], expected)
        shown_all = self.run_cli_ok(
            "show", f"{PLUGIN_DRIVER}:P1", "--fields", "all", registry=registry
        )
        self.assertEqual(shown_all["messages"][0]["mailbox"], expected)

        grouped = self.run_cli_ok(
            "search",
            "--since",
            "1y",
            "--group-by",
            "mailbox",
            "--limit",
            "5",
            registry=registry,
        )
        values = {group["mailbox"] for group in grouped["groups"]}
        self.assertIn(expected, values)
        for value in values:
            self.assertIsInstance(value, str)
        for group in grouped["groups"]:
            for message in group["messages"]:
                self.assertNotIn("mailbox", message)


# --------------------------------------------------------------------------- #
# UT-MD-13 — search exclusions with plugins (RF-95, AC-117)
# --------------------------------------------------------------------------- #


class PluginExclusionTests(MultiDriverCase):
    """UT-MD-13: the core applies ``--not-from``/``--not-subject`` to plugin rows."""

    _EXCLUSIONS = {
        "since": 0.0,
        "not_from": ("billing@fixture.example", "jira@plugin.example"),
        "not_subject": ("weekly report",),
    }

    def run_excluded(self, plugin: FakePluginBackend, **options) -> dict:
        """``run_search`` over the plugin rows with the two exclusions."""
        filters = search.Filters(**self._EXCLUSIONS, limit=options.pop("limit", None))
        return search.run_search(
            self.config,
            filters,
            registry=self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=plugin)),
            fields=("all",),
            **options,
        )

    def plugin_rows(self) -> list[dict]:
        """Four plugin rows: one dropped by sender, one by subject, two kept."""
        return [
            self.plugin_row(
                "J1", minutes_ago=1, sender_name="Jira Bot",
                sender_address="jira@plugin.example", subject="Alert",
            ),
            self.plugin_row(
                "S1", minutes_ago=2, sender_name="Soporte Técnico",
                sender_address="soporte@plugin.example", subject="Weekly report",
            ),
            self.plugin_row(
                "S2", minutes_ago=3, sender_name="Soporte Técnico",
                sender_address="soporte@plugin.example", subject="Weekly summary",
            ),
            self.plugin_row(
                "K1", minutes_ago=4, sender_name="Example Team",
                sender_address="team@example.com", subject="Invoice ready",
            ),
        ]

    def test_ut_md_13_01_plugin_rows_are_filtered_by_the_core(self) -> None:
        """UT-MD-13.01 (AC-117): plugin rows drop with no new capability on the driver."""
        self.use_config(PLUGIN_ONLY_CONFIG)
        factory, created = capturing_factory(rows=self.plugin_rows())
        registry = self.registry_for(FakeEntryPoint(PLUGIN_DRIVER, plugin=factory))
        payload = self.run_cli_ok(
            "search", "--since", "1y",
            "--not-from",
            "jira@plugin.example",
            "--not-subject",
            "weekly report",
            registry=registry,
        )
        self.assertEqual(
            [message["uid"] for message in payload["messages"]],
            [prefixed_uid("S2", PLUGIN_DRIVER), prefixed_uid("K1", PLUGIN_DRIVER)],
        )
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["scan"]["mode"], "metadata")
        self.assertEqual(payload["scan"]["candidates"], 2)
        self.assertEqual(payload["scan"]["messages_read"], 0)
        plugin = created[0]
        self.assertEqual(plugin.plugin_api, 1)
        self.assertNotIn("not_from", plugin.capabilities)
        self.assertNotIn("not_subject", plugin.capabilities)
        query_kwargs = plugin.queries[0]["kwargs"]
        self.assertIsInstance(query_kwargs["since"], float)
        self.assertEqual(
            {
                key: value
                for key, value in query_kwargs.items()
                if key != "since"
            },
            {
                "until": None,
                "unread": False,
                "flagged": False,
                "has_attachments": False,
                "order": "desc",
            },
        )

    def test_ut_md_13_02_exclusions_apply_to_both_drivers_before_merge(self) -> None:
        """UT-MD-13.02 (AC-117): count, --group-by and --limit see only kept rows."""
        plugin = FakePluginBackend(
            rows=[
                self.plugin_row("P1", minutes_ago=10, subject="Weekly report"),
                self.plugin_row(
                    "P2", minutes_ago=40, sender_address="jira@plugin.example",
                    subject="Release notes",
                ),
                self.plugin_row(
                    "P3", minutes_ago=25, sender_address="team@plugin.example",
                    subject="Invoice",
                ),
            ]
        )
        expected = [
            prefixed_uid(83170),
            prefixed_uid(83160),
            prefixed_uid("P3", PLUGIN_DRIVER),
            prefixed_uid(83150),
            prefixed_uid(83143),
            prefixed_uid(83210),
            prefixed_uid(83220),
            prefixed_uid(83200),
            prefixed_uid(79658),
            prefixed_uid(83180),
            prefixed_uid(830),
            prefixed_uid(83190),
        ]
        payload = self.run_excluded(plugin, limit=200)
        self.assertEqual(self.uids(payload), expected)
        self.assertEqual(payload["count"], 12)
        self.assertEqual(payload["scan"]["candidates"], 12)
        counted = self.run_excluded(plugin, count=True)
        self.assertEqual(counted["count"], 12)
        self.assertNotIn("messages", counted)
        grouped = self.run_excluded(plugin, limit=200, group_by=("from",))
        counts = {group["from"]: group["count"] for group in grouped["groups"]}
        self.assertEqual(grouped["count"], 12)
        self.assertEqual(sum(counts.values()), 12)
        self.assertNotIn("billing@fixture.example", counts)
        self.assertNotIn("jira@plugin.example", counts)
        self.assertEqual(counts["team@plugin.example"], 1)
        limited = self.run_excluded(plugin, limit=3)
        self.assertEqual(
            self.uids(limited),
            [
                prefixed_uid(83170),
                prefixed_uid(83160),
                prefixed_uid("P3", PLUGIN_DRIVER),
            ],
        )
        self.assertIs(limited["truncated"], True)
        self.assertEqual(
            [warning for warning in limited["warnings"]
             if warning.startswith("W_RESULTS_TRUNCATED:")],
            [
                "W_RESULTS_TRUNCATED: 9 more messages match; refine the filters or "
                "raise --limit"
            ],
        )
