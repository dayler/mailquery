#!/usr/bin/env python3
"""Append-only execution log manager for implementation plans.

Stores immutable JSONL events in `<plan-dir>/work/execution-log.jsonl`
(configurable via `--log-file`), supports bounded queries (`relaunches`,
`tail`), and renders a compact table-only Markdown log (`LOG.md` or
`BITACORA.md`) without requiring prior file reads.
"""
import argparse
import datetime
import json
import os
import sys
from typing import Any

VALID_EVENTS = (
    "check",
    "approve",
    "milestone_close",
    "relaunch",
    "batch_close",
    "verify",
    "reconcile",
    "note",
)

DEFAULT_LOG_FILE = os.path.join("work", "execution-log.jsonl")


def resolve_log_path(plan_dir: str, log_file: str | None) -> str:
    rel = log_file or DEFAULT_LOG_FILE
    if os.path.isabs(rel):
        return rel
    return os.path.join(plan_dir, rel)


def read_entries(path: str) -> list[dict[str, Any]]:
    if not os.path.exists(path):
        return []
    entries: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def count_relaunches(entries: list[dict[str, Any]], item: str) -> int:
    return sum(1 for entry in entries if entry.get("event") == "relaunch" and entry.get("item") == item)


def _escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip() or "—"


def _format_evidence_cell(value: str) -> str:
    text = value.strip()
    if not text or text == "—":
        return "—"
    if text.startswith("`") and text.endswith("`"):
        return text
    if "/" in text or text.endswith(".md"):
        return f"`{text}`"
    return text


def detect_lang(output_name: str, explicit_lang: str) -> str:
    if explicit_lang in ("en", "es"):
        return explicit_lang
    base = os.path.basename(output_name).lower()
    if "bitacora" in base:
        return "es"
    return "en"


def cmd_add(args: argparse.Namespace) -> int:
    path = resolve_log_path(args.plan_dir, args.log_file)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    relaunches = args.relaunches
    if relaunches is None and args.event in ("relaunch", "milestone_close"):
        existing = count_relaunches(read_entries(path), args.item)
        relaunches = existing + 1 if args.event == "relaunch" else existing

    record = {
        "ts": args.date or datetime.date.today().isoformat(),
        "event": args.event,
        "item": args.item,
        "transition": args.transition,
        "commit": args.commit,
        "suite": args.suite,
        "cov": args.cov,
        "relaunches": relaunches,
        "telemetry": args.telemetry,
        "evidence": args.evidence,
        "note": args.note,
    }
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    rel_suffix = "" if relaunches is None else f" (relaunches={relaunches})"
    print(f"appended: {record['ts']} | {record['event']} | {record['item']} | {record['transition']}{rel_suffix}")
    return 0


def cmd_relaunches(args: argparse.Namespace) -> int:
    path = resolve_log_path(args.plan_dir, args.log_file)
    count = count_relaunches(read_entries(path), args.item)
    if count >= args.stop_at:
        action = "stop"
    elif count >= args.split_at:
        action = "split"
    else:
        action = "continue"
    print(f"{args.item}: relaunches={count} (split_at={args.split_at}, stop_at={args.stop_at}, action={action})")
    return 0


def cmd_tail(args: argparse.Namespace) -> int:
    path = resolve_log_path(args.plan_dir, args.log_file)
    entries = read_entries(path)
    if not entries:
        print("(empty log)")
        return 0
    for entry in entries[-args.n :]:
        rel = "—" if entry.get("relaunches") is None else str(entry["relaunches"])
        print(
            f"{entry.get('ts', '—')} | {entry.get('event', '—')} | {entry.get('item', '—')} | "
            f"{entry.get('transition', '—')} | commit={entry.get('commit', '—')} | "
            f"suite={entry.get('suite', '—')} | relaunches={rel}"
        )
    return 0


def _render_header(plan_name: str, log_rel: str, lang: str) -> list[str]:
    if lang == "es":
        return [
            f"# Bitácora de ejecución — {plan_name}",
            "",
            (
                f"Generada desde `{log_rel}` (solo eventos cerrados; detalle en "
                "`evidencia/M<NN>.md` y `DECISIONES.md`)."
            ),
            "",
            "**Tabla: Bitácora de ejecución**",
            "",
            "| Fecha | Evento / Ítem | Estado | Commit | Suite / Cov | Relanz. / Telem. | Evidencia | Notas |",
            "|---|---|---|---|---|---|---|---|",
        ]
    return [
        f"# Execution log — {plan_name}",
        "",
        f"Generated from `{log_rel}` (closed events only; details live in `evidence/M<NN>.md` and `DECISIONS.md`).",
        "",
        "**Table: Execution log**",
        "",
        "| Date | Event / Item | Status | Commit | Suite / Cov | Relaunches / Telem. | Evidence | Notes |",
        "|---|---|---|---|---|---|---|---|",
    ]


def cmd_render(args: argparse.Namespace) -> int:
    path = resolve_log_path(args.plan_dir, args.log_file)
    entries = read_entries(path)
    plan_name = os.path.basename(os.path.abspath(args.plan_dir))
    out_path = args.output if os.path.isabs(args.output) else os.path.join(args.plan_dir, args.output)
    lang = detect_lang(out_path, args.lang)
    log_rel = (args.log_file or DEFAULT_LOG_FILE).replace("\\", "/")

    lines = _render_header(plan_name, log_rel, lang)
    for entry in entries:
        item = str(entry.get("item", "—"))
        if entry.get("event") == "relaunch":
            item = f"{item} (relaunch)"
        commit = str(entry.get("commit", "—"))
        commit_cell = f"`{commit}`" if commit and commit != "—" else "—"
        suite_cov = f"{entry.get('suite', '—')} / {entry.get('cov', '—')}"
        rel = "—" if entry.get("relaunches") is None else str(entry["relaunches"])
        rel_tel = f"{rel} / {entry.get('telemetry', '—')}"
        ev_cell = _format_evidence_cell(str(entry.get("evidence", "—")))
        row = [
            _escape_cell(str(entry.get("ts", "—"))),
            _escape_cell(item),
            _escape_cell(str(entry.get("transition", "—"))),
            _escape_cell(commit_cell),
            _escape_cell(suite_cov),
            _escape_cell(rel_tel),
            _escape_cell(ev_cell),
            _escape_cell(str(entry.get("note", "—"))),
        ]
        lines.append("| " + " | ".join(row) + " |")

    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"rendered: {out_path} ({len(entries)} rows, lang={lang})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Append-only execution log manager for implementation plans.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Append one closed event to the JSONL execution log.")
    p_add.add_argument("--plan-dir", required=True, help="Plan directory path.")
    p_add.add_argument("--log-file", default=None, help="JSONL log path relative to plan-dir.")
    p_add.add_argument("--event", required=True, choices=VALID_EVENTS, help="Closed event kind.")
    p_add.add_argument("--item", required=True, help="Milestone, batch, or plan item identifier.")
    p_add.add_argument("--transition", default="—", help="Status transition summary.")
    p_add.add_argument("--commit", default="—", help="Commit hash associated with the event.")
    p_add.add_argument("--suite", default="—", help="Test suite summary.")
    p_add.add_argument("--cov", default="—", help="Coverage summary or deferred reason.")
    p_add.add_argument("--relaunches", type=int, default=None, help="Optional explicit relaunch count.")
    p_add.add_argument("--telemetry", default="—", help="Telemetry summary.")
    p_add.add_argument("--evidence", default="—", help="Evidence or handoff path.")
    p_add.add_argument("--note", default="", help="Concise closing note.")
    p_add.add_argument("--date", default=None, help="ISO date override (YYYY-MM-DD).")
    p_add.set_defaults(func=cmd_add)

    p_rel = sub.add_parser("relaunches", help="Count relaunch events for one milestone.")
    p_rel.add_argument("--plan-dir", required=True, help="Plan directory path.")
    p_rel.add_argument("--log-file", default=None, help="JSONL log path relative to plan-dir.")
    p_rel.add_argument("--item", required=True, help="Milestone identifier.")
    p_rel.add_argument("--split-at", type=int, default=2, help="Relaunch threshold for splitting.")
    p_rel.add_argument("--stop-at", type=int, default=3, help="Relaunch threshold for stopping.")
    p_rel.set_defaults(func=cmd_relaunches)

    p_tail = sub.add_parser("tail", help="Show the last N log entries.")
    p_tail.add_argument("--plan-dir", required=True, help="Plan directory path.")
    p_tail.add_argument("--log-file", default=None, help="JSONL log path relative to plan-dir.")
    p_tail.add_argument("--n", type=int, default=5, help="Number of trailing entries to show.")
    p_tail.set_defaults(func=cmd_tail)

    p_ren = sub.add_parser("render", help="Render table-only Markdown log from the JSONL log.")
    p_ren.add_argument("--plan-dir", required=True, help="Plan directory path.")
    p_ren.add_argument("--log-file", default=None, help="JSONL log path relative to plan-dir.")
    p_ren.add_argument("--output", default="LOG.md", help="Output Markdown filename (e.g. LOG.md or BITACORA.md).")
    p_ren.add_argument("--lang", choices=("auto", "en", "es"), default="auto", help="Rendered table language.")
    p_ren.set_defaults(func=cmd_render)

    return parser


def _configure_stdio() -> None:
    """Reconfigure standard streams to UTF-8 when supported."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
