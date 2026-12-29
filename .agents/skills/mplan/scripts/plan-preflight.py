#!/usr/bin/env python3
"""Deterministic pre-wave preflight checker for implementation plans.

Verifies backtick-quoted file paths and explicit Python symbols in milestone
brief entry-point sections against a git ref, computes legacy Python file line
counts via `git show`, and optionally scans configured ID catalogs from
`.agents/mplan.json` for next free IDs.
"""
import argparse
import ast
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
from typing import Any

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

ENTRY_HEADINGS = {
    "code entry points",
    "puntos de entrada en código",
    "puntos de entrada en codigo",
}
BACKTICK_RE = re.compile(r"`([^`]+)`")
TOP_LEVEL_FILES = {"pyproject.toml", "README.md", "README.es.md", "AGENTS.md", "CHANGELOG.md"}
MAX_OUTPUT_LINES = 25


def _load_plan_state():
    path = os.path.join(SCRIPT_DIR, "plan-state.py")
    spec = importlib.util.spec_from_file_location("plan_state_mod", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _run_git(repo_root: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", repo_root, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def _git_show_file(repo_root: str, ref: str, rel_path: str) -> str | None:
    proc = _run_git(repo_root, ["show", f"{ref}:{rel_path}"])
    if proc.returncode != 0:
        return None
    return proc.stdout


def _extract_entry_section(brief_text: str) -> list[str]:
    lines = brief_text.splitlines()
    in_section = False
    collected: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            heading = stripped[3:].strip().lower()
            if in_section:
                break
            if heading in ENTRY_HEADINGS:
                in_section = True
            continue
        if in_section and stripped:
            collected.append(stripped)
    return collected


def _looks_like_path(token: str) -> bool:
    clean = token.split("::", 1)[0].split("#", 1)[0].strip()
    if not clean or " " in clean or "*" in clean:
        return False
    return "/" in clean or clean in TOP_LEVEL_FILES


def _collect_python_symbols(source: str) -> set[str]:
    symbols: set[str] = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return symbols
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.add(node.name)
        elif isinstance(node, ast.ClassDef):
            symbols.add(node.name)
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.add(f"{node.name}.{item.name}")
                    symbols.add(item.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    symbols.add(target.id)
    return symbols


def _extract_explicit_symbols(line: str, path_token: str) -> list[str]:
    symbols: list[str] = []
    if "::" in path_token:
        sym = path_token.split("::", 1)[1].strip()
        if sym:
            symbols.append(sym.rstrip("()"))
    for tok in BACKTICK_RE.findall(line):
        if tok == path_token or _looks_like_path(tok):
            continue
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*(\(\))?", tok):
            symbols.append(tok.rstrip("()"))
    return symbols


def _check_python_entry(
    brief_name: str,
    rel_path: str,
    line: str,
    raw_tok: str,
    content: str,
    scope_limits: dict[str, int],
    legacy_over: dict[str, int],
    warnings: list[str],
) -> tuple[int, int]:
    line_count = len(content.splitlines())
    for prefix, limit in scope_limits.items():
        if rel_path.startswith(prefix) and line_count > limit:
            legacy_over[rel_path] = line_count

    explicit_syms = _extract_explicit_symbols(line, raw_tok)
    if not explicit_syms:
        return 0, 0
    defined = _collect_python_symbols(content)
    ok = 0
    for sym in explicit_syms:
        if sym in defined:
            ok += 1
        else:
            warnings.append(f"{brief_name}: symbol {sym!r} not found in {rel_path}")
    return len(explicit_syms), ok


def _check_brief(
    repo_root: str,
    ref: str,
    brief_path: str,
    scope_limits: dict[str, int],
) -> tuple[int, int, int, int, list[str], list[str], dict[str, int]]:
    with open(brief_path, encoding="utf-8") as fh:
        section = _extract_entry_section(fh.read())

    brief_name = os.path.basename(brief_path)
    files_checked = files_ok = syms_checked = syms_ok = 0
    errors: list[str] = []
    warnings: list[str] = []
    legacy_over: dict[str, int] = {}

    for line in section:
        if not line.startswith(("-", "*")):
            continue
        path_tokens = [t for t in BACKTICK_RE.findall(line) if _looks_like_path(t)]
        if not path_tokens:
            warnings.append(f"{brief_name}: prose entry point skipped ({line[:60]})")
            continue
        for raw_tok in path_tokens:
            rel_path = raw_tok.split("::", 1)[0].split("#", 1)[0].lstrip("./")
            files_checked += 1
            content = _git_show_file(repo_root, ref, rel_path)
            if content is None:
                errors.append(f"{brief_name}: missing file at {ref}: {rel_path}")
                continue
            files_ok += 1
            if rel_path.endswith(".py"):
                sc, so = _check_python_entry(
                    brief_name, rel_path, line, raw_tok, content, scope_limits, legacy_over, warnings,
                )
                syms_checked += sc
                syms_ok += so

    return files_checked, files_ok, syms_checked, syms_ok, errors, warnings, legacy_over


def _collect_md_targets(repo_root: str, paths: list[str]) -> list[str]:
    targets: list[str] = []
    for rel in paths:
        full = os.path.join(repo_root, rel)
        if os.path.isfile(full):
            targets.append(full)
        elif os.path.isdir(full):
            for root, _, files in os.walk(full):
                targets.extend(os.path.join(root, f) for f in files if f.endswith(".md"))
    return targets


def _scan_next_free_ids(repo_root: str, id_catalogs: list[dict[str, Any]]) -> list[str]:
    results: list[str] = []
    for entry in id_catalogs:
        prefix = str(entry.get("prefix") or "")
        paths = entry.get("paths") or []
        if not prefix or not paths:
            continue
        pattern = re.compile(re.escape(prefix) + r"(\d+)\b")
        max_num = 0
        width = 2
        for fpath in _collect_md_targets(repo_root, paths):
            try:
                text = open(fpath, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for match in pattern.findall(text):
                val = int(match)
                if val > max_num:
                    max_num = val
                    width = max(width, len(match))
        if max_num > 0:
            results.append(f"{prefix}{max_num + 1:0{width}d}")
    return results


def _find_brief_files(plan_dir: str, milestone_ids: list[str]) -> list[str]:
    briefs: list[str] = []
    for mid in milestone_ids:
        matches = sorted(glob.glob(os.path.join(plan_dir, f"{mid}-*.md")))
        if matches:
            briefs.append(matches[0])
    return briefs


def _load_config(config_path: str) -> tuple[dict[str, int], list[dict[str, Any]]]:
    if not os.path.isfile(config_path):
        return {}, []
    try:
        with open(config_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return {}, []
    pre = data.get("preflight") or {}
    limits = {str(k): int(v) for k, v in (pre.get("scope_limits") or {}).items()}
    catalogs = pre.get("id_catalogs") if isinstance(pre.get("id_catalogs"), list) else []
    return limits, catalogs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic pre-wave preflight checker.")
    parser.add_argument("--plan-dir", required=True, help="Path to the plan directory.")
    parser.add_argument("--wave", default=None, help="Wave number to check (reads MASTER-PLAN.md).")
    parser.add_argument("--milestones", default=None, help="Comma-separated milestone IDs to check.")
    parser.add_argument("--base", default="HEAD", help="Git ref to inspect files against (default: HEAD).")
    parser.add_argument("--repo-root", default=None, help="Repository root path (auto-detected if omitted).")
    parser.add_argument("--config", default=".agents/mplan.json", help="Path to mplan.json config.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    repo_root = os.path.abspath(args.repo_root or os.getcwd())
    plan_dir = args.plan_dir if os.path.isabs(args.plan_dir) else os.path.join(repo_root, args.plan_dir)
    if not os.path.isdir(plan_dir):
        print(f"error: plan directory not found: {plan_dir}", file=sys.stderr)
        return 2
    if _run_git(repo_root, ["rev-parse", "--verify", f"{args.base}^{{commit}}"]).returncode != 0:
        print(f"error: invalid git ref: {args.base}", file=sys.stderr)
        return 2

    milestone_ids: list[str] = []
    if args.milestones:
        milestone_ids = [m.strip() for m in args.milestones.split(",") if m.strip()]
    else:
        mp_path = os.path.join(plan_dir, "MASTER-PLAN.md")
        if os.path.isfile(mp_path):
            ps = _load_plan_state()
            with open(mp_path, encoding="utf-8") as fh:
                rows = ps.parse_milestones(fh.read().splitlines())
            if args.wave is not None:
                milestone_ids = [r["id"] for r in rows if str(r["wave"]) == str(args.wave)]
            else:
                milestone_ids = [r["id"] for r in rows if r["status"] in ps.PENDING_EMOJIS]

    config_path = args.config if os.path.isabs(args.config) else os.path.join(repo_root, args.config)
    scope_limits, id_catalogs = _load_config(config_path)

    briefs = _find_brief_files(plan_dir, milestone_ids)
    tot_files = ok_files = tot_syms = ok_syms = 0
    errors: list[str] = []
    warnings: list[str] = []
    legacy_over: dict[str, int] = {}

    for brief in briefs:
        fc, fo, sc, so, errs, warns, over = _check_brief(repo_root, args.base, brief, scope_limits)
        tot_files += fc
        ok_files += fo
        tot_syms += sc
        ok_syms += so
        errors.extend(errs)
        warnings.extend(warns)
        legacy_over.update(over)

    next_ids = _scan_next_free_ids(repo_root, id_catalogs) if id_catalogs else []
    status = "FAIL" if errors else ("WARN" if warnings else "PASS")

    payload = {
        "status": status,
        "wave": args.wave,
        "base": args.base,
        "milestones": milestone_ids,
        "briefs_checked": len(briefs),
        "files_checked": tot_files,
        "files_ok": ok_files,
        "symbols_checked": tot_syms,
        "symbols_ok": ok_syms,
        "legacy_over_limit": legacy_over,
        "next_free_ids": next_ids,
        "warnings": warnings,
        "errors": errors,
    }
    if args.as_json:
        print(json.dumps(payload))
        return 1 if errors else 0

    lines = [
        f"preflight: {status} (wave={args.wave or 'auto'}, milestones={','.join(milestone_ids) or 'none'})",
        f"entry_points: {ok_files}/{tot_files} files exist, {ok_syms}/{tot_syms} explicit symbols verified",
    ]
    if legacy_over:
        caps = ", ".join(f"{p}={n}" for p, n in sorted(legacy_over.items()))
        lines.append(f"legacy_over_limit: {caps}")
    if next_ids:
        lines.append(f"next_free_ids: {', '.join(next_ids)}")
    for warn in warnings[:6]:
        lines.append(f"WARN: {warn}")
    if len(warnings) > 6:
        lines.append(f"WARN: ... (+{len(warnings) - 6} more)")
    for err in errors[:6]:
        lines.append(f"FAIL: {err}")
    if len(errors) > 6:
        lines.append(f"FAIL: ... (+{len(errors) - 6} more)")

    print("\n".join(lines[:MAX_OUTPUT_LINES]))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
