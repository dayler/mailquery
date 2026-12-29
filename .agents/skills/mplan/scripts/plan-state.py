#!/usr/bin/env python3
"""Inspect and update MASTER-PLAN.md status tables deterministically.

Supports bilingual Markdown headers (English and Spanish), arbitrary extra
columns, split milestone IDs (e.g. M14a, M15a-M15e), range expansion in
dependency cells, and single-cell status updates for both the Milestones and
Phases tables.
"""
import argparse
import glob
import json
import os
import re
import sys
from typing import Any

DONE_EMOJIS = {"🟢", "✅"}
IN_PROGRESS_EMOJIS = {"🟡"}
BLOCKED_EMOJIS = {"🔴"}
PENDING_EMOJIS = {"⚪"}

MILESTONE_ID_RE = re.compile(r"\b(M\d+[a-z]?)\b")
RANGE_ALPHA_RE = re.compile(r"\bM(\d+)([a-z])\s*[–-]\s*M?\1([a-z])\b")
RANGE_NUM_RE = re.compile(r"\bM(\d+)\s*[–-]\s*M(\d+)\b")
PHASE_NUM_RE = re.compile(r"^\s*(\d+)\b")

HEADER_ALIASES = {
    "milestone": {"milestone", "hito"},
    "status": {"status", "estado"},
    "depends": {"depends on", "depende de", "dependencies", "dependencias"},
    "wave": {"wave", "oleada"},
    "batch": {"batch", "lote"},
    "phase": {"phase", "fase"},
}


def _split_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells)


def _match_header_key(cell: str) -> str | None:
    norm = cell.strip().lower()
    for key, aliases in HEADER_ALIASES.items():
        if norm in aliases:
            return key
    return None


def _match_table_header(lines: list[str], idx: int, required_keys: set[str]) -> dict[str, int] | None:
    if "|" not in lines[idx] or "|" not in lines[idx + 1]:
        return None
    header_cells = _split_row(lines[idx])
    sep_cells = _split_row(lines[idx + 1])
    if len(header_cells) != len(sep_cells) or not _is_separator_row(sep_cells):
        return None
    col_map: dict[str, int] = {}
    for col_idx, cell in enumerate(header_cells):
        key = _match_header_key(cell)
        if key and key not in col_map:
            col_map[key] = col_idx
    return col_map if required_keys.issubset(col_map.keys()) else None


def find_table(lines: list[str], required_keys: set[str]) -> tuple[dict[str, int], int, int] | None:
    """Return (col_map, data_start_idx, data_end_idx) for the first matching table."""
    total = len(lines)
    for idx in range(total - 1):
        col_map = _match_table_header(lines, idx, required_keys)
        if col_map is None:
            continue
        start = idx + 2
        end = start
        while end < total and "|" in lines[end] and lines[end].strip().startswith("|"):
            end += 1
        return col_map, start, end
    return None


def expand_dependencies(raw: str) -> list[str]:
    text = raw.strip()
    if not text or text in ("—", "-", "none", "ninguna"):
        return []
    found: list[str] = []

    def _expand_alpha(match: re.Match[str]) -> str:
        num, start_ch, end_ch = match.group(1), match.group(2), match.group(3)
        if ord(start_ch) <= ord(end_ch):
            for code in range(ord(start_ch), ord(end_ch) + 1):
                found.append(f"M{num}{chr(code)}")
        return " "

    def _expand_num(match: re.Match[str]) -> str:
        start_n, end_n = int(match.group(1)), int(match.group(2))
        width = len(match.group(1))
        if start_n <= end_n:
            for n in range(start_n, end_n + 1):
                found.append(f"M{n:0{width}d}")
        return " "

    remainder = RANGE_ALPHA_RE.sub(_expand_alpha, text)
    remainder = RANGE_NUM_RE.sub(_expand_num, remainder)
    for token in MILESTONE_ID_RE.findall(remainder):
        found.append(token)

    seen: set[str] = set()
    unique: list[str] = []
    for item in found:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def parse_milestones(lines: list[str]) -> list[dict[str, Any]]:
    found = find_table(lines, {"milestone", "status"})
    if found is None:
        return []
    col_map, start, end = found
    rows: list[dict[str, Any]] = []
    for line_idx in range(start, end):
        cells = _split_row(lines[line_idx])
        m_cell = cells[col_map["milestone"]] if col_map["milestone"] < len(cells) else ""
        match = MILESTONE_ID_RE.search(m_cell)
        if not match:
            continue
        mid = match.group(1)
        status = cells[col_map["status"]] if col_map["status"] < len(cells) else ""
        deps_raw = cells[col_map["depends"]] if "depends" in col_map and col_map["depends"] < len(cells) else ""
        wave_raw = cells[col_map["wave"]] if "wave" in col_map and col_map["wave"] < len(cells) else ""
        batch_raw = cells[col_map["batch"]] if "batch" in col_map and col_map["batch"] < len(cells) else ""
        rows.append({
            "id": mid,
            "line_idx": line_idx,
            "status": status.strip(),
            "depends": expand_dependencies(deps_raw),
            "wave": int(wave_raw) if wave_raw.isdigit() else wave_raw,
            "batch": int(batch_raw) if batch_raw.isdigit() else batch_raw,
        })
    return rows


def _master_plan_path(plan_dir: str) -> str:
    return os.path.join(plan_dir, "MASTER-PLAN.md")


def _update_table_cell(lines: list[str], line_idx: int, col_idx: int, new_value: str) -> str:
    cells = _split_row(lines[line_idx])
    old_value = cells[col_idx]
    cells[col_idx] = new_value
    lines[line_idx] = "| " + " | ".join(cells) + " |"
    return old_value


def cmd_status(args: argparse.Namespace) -> int:
    path = _master_plan_path(args.plan_dir)
    if not os.path.isfile(path):
        print(f"error: MASTER-PLAN.md not found in {args.plan_dir}", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    milestones = parse_milestones(lines)
    done_ids = {m["id"] for m in milestones if m["status"] in DONE_EMOJIS}
    in_prog = [m["id"] for m in milestones if m["status"] in IN_PROGRESS_EMOJIS]
    blocked = [m["id"] for m in milestones if m["status"] in BLOCKED_EMOJIS]
    pending = [m for m in milestones if m["status"] in PENDING_EMOJIS]

    unlocked = [m for m in pending if all(dep in done_ids for dep in m["depends"])]
    next_wave = None
    next_wave_ids: list[str] = []
    if unlocked:
        numeric_waves = [m["wave"] for m in unlocked if isinstance(m["wave"], int)]
        if numeric_waves:
            next_wave = min(numeric_waves)
            next_wave_ids = [m["id"] for m in unlocked if m["wave"] == next_wave]
        else:
            next_wave = unlocked[0]["wave"]
            next_wave_ids = [m["id"] for m in unlocked]

    active_batches = sorted({
        m["batch"]
        for m in milestones
        if m["status"] not in DONE_EMOJIS and isinstance(m["batch"], int)
    })
    active_batch = active_batches[0] if active_batches else None

    proposals_glob = sorted(glob.glob(os.path.join(args.plan_dir, "work", "M*-proposals.md")))
    proposals = [os.path.basename(p) for p in proposals_glob]

    payload = {
        "plan_dir": os.path.abspath(args.plan_dir),
        "total": len(milestones),
        "done": len(done_ids),
        "in_progress": in_prog,
        "blocked": blocked,
        "pending": len(pending),
        "active_batch": active_batch,
        "next_wave": next_wave,
        "next_wave_milestones": next_wave_ids,
        "proposals_present": proposals,
    }
    if args.as_json:
        print(json.dumps(payload))
        return 0

    batch_str = active_batch if active_batch is not None else "done"
    wave_str = ", ".join(next_wave_ids) or "none"
    print(f"active_batch: {batch_str} | next_wave: {next_wave} ({wave_str})")
    print(
        f"counts: total={payload['total']} done={payload['done']} "
        f"in_progress={len(in_prog)} pending={payload['pending']} blocked={len(blocked)}"
    )
    if in_prog:
        print(f"in_progress: {', '.join(in_prog)}")
    if blocked:
        print(f"blocked: {', '.join(blocked)}")
    print(f"proposals_present: {', '.join(proposals) if proposals else 'none'}")
    return 0


def cmd_set_status(args: argparse.Namespace) -> int:
    path = _master_plan_path(args.plan_dir)
    if not os.path.isfile(path):
        print(f"error: MASTER-PLAN.md not found in {args.plan_dir}", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    found = find_table(lines, {"milestone", "status"})
    if found is None:
        print("error: milestones table not found in MASTER-PLAN.md", file=sys.stderr)
        return 2
    col_map, _, _ = found
    milestones = parse_milestones(lines)
    target = next((m for m in milestones if m["id"] == args.milestone), None)
    if target is None:
        print(f"error: milestone {args.milestone!r} not found in MASTER-PLAN.md", file=sys.stderr)
        return 1

    old = _update_table_cell(lines, target["line_idx"], col_map["status"], args.status)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"updated MASTER-PLAN.md: {args.milestone} {old} -> {args.status}")
    return 0


def cmd_set_phase(args: argparse.Namespace) -> int:
    path = _master_plan_path(args.plan_dir)
    if not os.path.isfile(path):
        print(f"error: MASTER-PLAN.md not found in {args.plan_dir}", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    found = find_table(lines, {"phase", "status"})
    if found is None:
        print("error: phases table not found in MASTER-PLAN.md", file=sys.stderr)
        return 2
    col_map, start, end = found
    target_idx = None
    for line_idx in range(start, end):
        cells = _split_row(lines[line_idx])
        p_cell = cells[col_map["phase"]] if col_map["phase"] < len(cells) else ""
        match = PHASE_NUM_RE.match(p_cell)
        if match and match.group(1) == str(args.phase):
            target_idx = line_idx
            break

    if target_idx is None:
        print(f"error: phase {args.phase!r} not found in MASTER-PLAN.md", file=sys.stderr)
        return 1

    old = _update_table_cell(lines, target_idx, col_map["status"], args.status)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"updated MASTER-PLAN.md: phase {args.phase} {old} -> {args.status}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect and update MASTER-PLAN.md status tables.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_st = sub.add_parser("status", help="Show compact plan progress and next unlocked wave.")
    p_st.add_argument("plan_dir", help="Path to the plan directory.")
    p_st.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    p_st.set_defaults(func=cmd_status)

    p_ms = sub.add_parser("set-status", help="Update one milestone's status light in MASTER-PLAN.md.")
    p_ms.add_argument("plan_dir", help="Path to the plan directory.")
    p_ms.add_argument("milestone", help="Milestone ID (e.g. M09, M14a).")
    p_ms.add_argument("status", help="New status emoji (e.g. 🟡, 🟢, ✅, 🔴).")
    p_ms.set_defaults(func=cmd_set_status)

    p_ph = sub.add_parser("set-phase", help="Update one phase's status light in MASTER-PLAN.md.")
    p_ph.add_argument("plan_dir", help="Path to the plan directory.")
    p_ph.add_argument("phase", help="Phase number (e.g. 0, 1, 2, 3).")
    p_ph.add_argument("status", help="New status emoji (e.g. 🟡, 🟢, 🔴).")
    p_ph.set_defaults(func=cmd_set_phase)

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
