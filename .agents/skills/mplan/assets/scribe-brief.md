# Scribe brief — Batch <BATCH> (<MILESTONES>)

- **Branch / worktree:** `<BATCH_BRANCH>` (`<WORKTREE>`)
- **Commit range:** `<BASE_SHA>..<HEAD_SHA>` (<COMMIT_COUNT> commits)
- **Rules:** read `AGENTS.md` and `<PLAN_DIR>/<RULES_FILE>`.
- **Proposals to apply (read directly):**
<PROPOSALS_LIST>
- **Evidence files (reference only if needed for IDs):** <EVIDENCE_LIST>
- **Shared docs to sync:** <SHARED_DOCS>
- **Execution log:** run `python3 .agents/skills/mplan/scripts/plan-log.py render --plan-dir <PLAN_DIR> --output <LOG_MD>` (table only; never add narrative sections below the table).
- **Constraints:** do not edit `docs/changes/*` during intermediate batch closes unless explicitly reconciling a completed change unit.
- **Done:** commit changes on `<BATCH_BRANCH>` and return a compact summary (`<= 60` lines).
