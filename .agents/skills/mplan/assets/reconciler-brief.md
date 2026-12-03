Reconcile the implemented specification into the repository's permanent documentation on `<UNIT_BRANCH>` in the main checkout. Follow the repository instructions and `<PROTOCOL_DOC>`.

- Plan directory: `<PLAN_DIR>`
- Specification: `<SPEC>`
- Implementation branch: `<UNIT_BRANCH>` (base: `<BASE>`)

## Write scope

- Allowed: `<TARGET_DOCS>`, `<SPEC>`, and `<RELATED_OPEN_SPECS>` (only when a referenced anchor or ID changes because of this reconciliation).
- Forbidden: `MASTER-PLAN.md`, execution logs, and any other shared plan document. Return the summary in your final message so the orchestrator updates them.
- Never push or merge.

## Procedure

1. Read `<SPEC>` (reconciliation table and consumer documents) and the relevant sections of `<PROTOCOL_DOC>` under the reading limits (`whole-read-lines` / `range-lines`).
2. Check for ID or anchor collisions in `<RELATED_OPEN_SPECS>` using dedicated search tools (`grep` or harness equivalent, never shell `grep`).
3. Apply every reconciliation entry to `<TARGET_DOCS>` with dedicated file-edit tools (`edit` or harness equivalent), update `<SPEC>` to `<STATUS_VALUE>`, and repair any affected anchors in related open specifications.
4. Run every structural gate and fix failures until all pass:
   - `<STRUCTURAL_GATES>`
5. If you hit a blocking contradiction or an unresolvable gate failure, do not commit: restore a clean working tree (`git checkout -- .`) and report the blocker to the orchestrator.
6. Otherwise verify `git diff --check` and create one clean commit on `<UNIT_BRANCH>`.

## Output

Your final message (at most 40 lines), and nothing else:

- Commit SHA (or `blocked` if no commit was made).

**Table: Reconciliation summary**

| Item | File | Status |
|---|---|---|

- Anchors updated in related open specifications (or `none`).
- Summary lines from structural gates.
- Any blocking contradiction (or `none`).
