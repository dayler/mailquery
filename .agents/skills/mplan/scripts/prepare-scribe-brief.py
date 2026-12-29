#!/usr/bin/env python3
"""Generate a pointer-only batch scribe brief from git and plan artifacts.

Avoids loading proposal or evidence contents into the orchestrator's context by
scanning paths, line counts, git commit ranges, and `.agents/mplan.json`
configuration mechanically.
"""
import argparse
import json
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TEMPLATE = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "assets", "scribe-brief.md"))

FALLBACK_TEMPLATE = """# Scribe brief — Batch <BATCH> (<MILESTONES>)

- **Branch / worktree:** `<BATCH_BRANCH>` (`<WORKTREE>`)
- **Commit range:** `<BASE_SHA>..<HEAD_SHA>` (<COMMIT_COUNT> commits)
- **Rules:** read `AGENTS.md` and `<PLAN_DIR>/<RULES_FILE>`.
- **Proposals to apply (read directly):**
<PROPOSALS_LIST>
- **Evidence files (reference only if needed for IDs):** <EVIDENCE_LIST>
- **Shared docs to sync:** <SHARED_DOCS>
- **Execution log:** run `plan-log.py render --plan-dir <PLAN_DIR> --output <LOG_MD>` (table only; no narrative).
- **Constraints:** do not edit `docs/changes/*` during intermediate batch closes unless reconciling a completed unit.
- **Done:** commit changes on `<BATCH_BRANCH>` and return a compact summary (`<= 60` lines).
"""


def _run_git(cwd: str, args: list[str]) -> str:
    proc = subprocess.run(["git", "-C", cwd, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        return ""
    return proc.stdout.strip()


def _line_count(path: str) -> int:
    with open(path, encoding="utf-8") as fh:
        return sum(1 for _ in fh)


def _load_shared_docs(config_path: str | None) -> list[str]:
    if not config_path or not os.path.isfile(config_path):
        return ["MASTER-PLAN.md", "TRACEABILITY.md", "DECISIONS.md"]
    try:
        with open(config_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return ["MASTER-PLAN.md", "TRACEABILITY.md", "DECISIONS.md"]
    docs = (data.get("scribe") or {}).get("shared_docs")
    if isinstance(docs, list) and docs:
        return [str(item) for item in docs]
    return ["MASTER-PLAN.md", "TRACEABILITY.md", "DECISIONS.md"]


def _detect_plan_file(plan_dir: str, candidates: tuple[str, ...]) -> str:
    for name in candidates:
        if os.path.isfile(os.path.join(plan_dir, name)):
            return name
    return candidates[0]


def _find_evidence_path(plan_dir: str, milestone: str) -> str | None:
    for folder in ("evidence", "evidencia"):
        rel = os.path.join(folder, f"{milestone}.md")
        if os.path.isfile(os.path.join(plan_dir, rel)):
            return rel.replace("\\", "/")
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a pointer-only batch scribe brief.")
    parser.add_argument("--plan-dir", required=True, help="Plan directory path.")
    parser.add_argument("--batch", required=True, help="Batch identifier (e.g. 3).")
    parser.add_argument("--base", required=True, help="Base ref or commit SHA for the batch commit range.")
    parser.add_argument("--milestones", required=True, help="Comma-separated milestone IDs (e.g. M09,M10,M11,M12).")
    parser.add_argument("--branch", default=None, help="Batch branch name (auto-detected from git if omitted).")
    parser.add_argument("--worktree", default=None, help="Batch worktree path (defaults to current working dir).")
    parser.add_argument("--shared-docs", default=None, help="Comma-separated shared docs to sync.")
    parser.add_argument("--log-md", default=None, help="Rendered execution log filename (auto-detected if omitted).")
    parser.add_argument("--config", default=".agents/mplan.json", help="Path to mplan.json configuration.")
    parser.add_argument("--output", default=None, help="Output brief path relative to plan-dir.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    worktree = os.path.abspath(args.worktree or os.getcwd())
    plan_dir_abs = args.plan_dir if os.path.isabs(args.plan_dir) else os.path.join(worktree, args.plan_dir)
    if not os.path.isdir(plan_dir_abs):
        print(f"error: plan directory not found: {plan_dir_abs}", file=sys.stderr)
        return 2

    plan_dir_rel = os.path.relpath(plan_dir_abs, worktree).replace("\\", "/")
    milestones = [m.strip() for m in args.milestones.split(",") if m.strip()]
    if not milestones:
        print("error: --milestones must list at least one milestone ID", file=sys.stderr)
        return 2

    branch = args.branch or _run_git(worktree, ["rev-parse", "--abbrev-ref", "HEAD"]) or "HEAD"
    head_sha = _run_git(worktree, ["rev-parse", "--short", "HEAD"]) or "HEAD"
    base_sha = _run_git(worktree, ["rev-parse", "--short", args.base]) or args.base
    count_str = _run_git(worktree, ["rev-list", "--count", f"{args.base}..HEAD"]) or "0"

    rules_file = _detect_plan_file(plan_dir_abs, ("REGLAS.md", "RULES.md"))
    log_md = args.log_md or _detect_plan_file(plan_dir_abs, ("BITACORA.md", "LOG.md"))

    proposals_lines: list[str] = []
    evidence_items: list[str] = []
    for mid in milestones:
        prop_abs = os.path.join(plan_dir_abs, "work", f"{mid}-proposals.md")
        if os.path.isfile(prop_abs):
            lines_n = _line_count(prop_abs)
            proposals_lines.append(f"  - `{plan_dir_rel}/work/{mid}-proposals.md` ({lines_n} lines)")
        ev_rel = _find_evidence_path(plan_dir_abs, mid)
        if ev_rel:
            evidence_items.append(f"`{ev_rel}`")

    proposals_block = "\n".join(proposals_lines) if proposals_lines else "  - none"
    evidence_str = ", ".join(evidence_items) if evidence_items else "none"

    config_path = args.config if os.path.isabs(args.config) else os.path.join(worktree, args.config)
    if args.shared_docs:
        shared_docs = [s.strip() for s in args.shared_docs.split(",") if s.strip()]
    else:
        shared_docs = _load_shared_docs(config_path)
    shared_docs_str = ", ".join(f"`{doc}`" for doc in shared_docs)

    template = FALLBACK_TEMPLATE
    if os.path.isfile(DEFAULT_TEMPLATE):
        with open(DEFAULT_TEMPLATE, encoding="utf-8") as fh:
            template = fh.read()

    replacements = {
        "<BATCH>": str(args.batch),
        "<MILESTONES>": ", ".join(milestones),
        "<BATCH_BRANCH>": branch,
        "<WORKTREE>": worktree,
        "<BASE_SHA>": base_sha,
        "<HEAD_SHA>": head_sha,
        "<COMMIT_COUNT>": count_str,
        "<PLAN_DIR>": plan_dir_rel,
        "<RULES_FILE>": rules_file,
        "<PROPOSALS_LIST>": proposals_block,
        "<EVIDENCE_LIST>": evidence_str,
        "<SHARED_DOCS>": shared_docs_str,
        "<LOG_MD>": log_md,
    }
    rendered = template
    for key, val in replacements.items():
        rendered = rendered.replace(key, val)

    out_rel = args.output or os.path.join("work", f"scribe-b{args.batch}-brief.md")
    out_abs = out_rel if os.path.isabs(out_rel) else os.path.join(plan_dir_abs, out_rel)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    with open(out_abs, "w", encoding="utf-8") as fh:
        fh.write(rendered)

    total_lines = len(rendered.splitlines())
    print(f"wrote: {out_abs} ({total_lines} lines, {len(proposals_lines)} proposals linked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
