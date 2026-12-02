Reconcile the implemented change unit into the PRD on `<UNIT_BRANCH>` in the main checkout. Follow the repository instructions and `docs/changes/PROTOCOLO.md`.

- Plan directory: `<PLAN_DIR>`
- Specification (change unit): `<SPEC>`
- Implementation branch: `<UNIT_BRANCH>` (base: `<BASE>`)

## Write scope

- Allowed: `docs/prd/*.md`, `<SPEC>`, and other open change units in `docs/changes/*.md` only when a referenced anchor changes because of this reconciliation.
- Forbidden: `MASTER-PLAN.md`, execution logs, and any other shared plan document. Return the summary in your final message so the orchestrator updates them.
- Never push or merge.

## Procedure

1. Read `<SPEC>` (reconciliation table `RC-*` and consumer documents) and the relevant sections of `docs/changes/PROTOCOLO.md` under the reading limits (`whole-read-lines` / `range-lines`).
2. Check for ID or anchor collisions in other open units under `docs/changes/*.md` using dedicated search tools (`grep` or harness equivalent, never shell `grep`).
3. Apply each `RC-*` row in `docs/prd/*.md` with dedicated file-edit tools (`edit` or harness equivalent), update `<SPEC>` to `conciliado` as `docs/changes/PROTOCOLO.md` prescribes, and repair any affected anchors in other open units.
4. Run both structural gates and fix any failure until both pass:
   - `python3 scripts/run-test.py one discover -s tests -t . -k doc_14`
   - `python3 scripts/run-test.py one discover -s tests -t . -k doc_15`
5. If you hit a blocking contradiction or an unresolvable gate failure, do not commit: restore a clean working tree (`git checkout -- .`) and report the blocker to the orchestrator.
6. Otherwise verify `git diff --check` and create one clean commit on `<UNIT_BRANCH>`.

## Output

Your final message (at most 40 lines), and nothing else:

- Commit SHA (or `blocked` if no commit was made).

**Table: Reconciliation summary**

| RC | File | Status |
|---|---|---|

- Anchors updated in other open units (or `none`).
- Summary lines from `doc_14` and `doc_15`.
- Any blocking contradiction (or `none`).
