# Plan implementation

Implement a validated plan as its orchestrator, verify the result with an independent reviewer and finish at the final pull request. The plan's own files (master plan, rules file, briefs) and the project instructions govern how; this file adds what they do not say and wins only on the rules marked "always".

## Parameters

- **Plan:** a plan file or its directory, resolved as in `references/check.md`. `PLAN_DIR`, `SPEC`, `BASE` and `UNIT_BRANCH` are the ones the master plan names.
- **`--merge on|off`:** whether the work ends by merging the final pull request into `BASE`. Default `on`.
- **`--test-retries N`:** fix-and-rerun attempts for one failing test. Default 5.
- **`--review-rounds N`:** re-verifications of the implementation after the first review. Default 2.
- **`--hitl on|off`:** whether to ask the user. Default `on`.

Arguments win over defaults stated in the project instructions, which win over the defaults above.

## Preconditions

Stop and report, changing nothing, unless all hold:

- The master plan's plan verdict is ready and "Unresolved questions" is empty. If the plan was never checked, say so and name `/mplan --check`.
- The master plan records the owner's approval. If it does not, say so and name `/mplan --approve`; never approve it yourself.
- `SPEC` is ready to implement under the project's rules (for example, approved).
- The working tree of `BASE` is clean (`git status --short` empty) and has no unpushed local commits ahead of `origin/<BASE>` (`git rev-list --count origin/<BASE>..<BASE> == 0`). Never carry uncommitted or unrelated local changes (for example under `.agents/`, `.gitignore`, `scripts/` or another `docs/plan/<other>/`) into `UNIT_BRANCH`; separate them on their own branch/PR or stop and ask the owner before continuing.

## Always

- Never commit, merge or push to `main` or `master`, with any flag or instruction in the plan.
- Nothing is pushed before it passes locally.
- No tags and no releases unless the user orders them.
- Every milestone starts in a fresh subagent with no conversation context, even when run serially. If the orchestrator cannot launch one, it stops and asks the owner; never implements inline as a workaround, and never changes the launch protocol without the owner's approval.
- `--merge on` is the merge order: verified verdict + green CI → merge, never ask. Ask only about plan contradictions.
- The PR head carries no `[skip ci]`; every CI wait (on the PR and post-merge on `<BASE>`) runs as a single background call to `ci_watch` from `.agents/mplan.json` (default: `python3 .agents/skills/mplan/scripts/ci-watch-gh.py --sha <sha>`) instead of multiple polling calls (skip if `ci_watch` is `null`).
- Orchestrator: long output to logs (≤ `output-lines` in chat); one blocking wait per external process, no polling; dedicated edit tools (`edit` or harness equivalent), never `sed`; no whole re-reads of files already in context.
- Verify each returned milestone with `verify` from `.agents/mplan.json` (default: `python3 .agents/skills/mplan/scripts/verify-milestone.py`) passing `--worktree <path> --base <batch-branch> [--session <id>] [--suite-log <log>] [--allowed-path <glob> ...]` (and, when `telemetry` is not `null` and not checked via `--session`, run `telemetry` from `.agents/mplan.json`, default `python3 .agents/skills/mplan/scripts/session-telemetry.py --harness auto --recent 10 --fail-on-alert`, with effective limits); over either limit triggers the split rule before any relaunch.
- Full suite via `tests.suite` from `.agents/mplan.json`: once per milestone gate, once per batch close, once pre-merge; regressions use `tests.one`.
- Context continuity: inside `/mplan --implement`, never pause for manual context compaction or handoff; context containment relies on `ci_watch`, `verify`, delegating reconciliation (when `reconcile_brief` is configured), and harness auto-compaction as fallback. Avoid switching the orchestrator's model/provider mid-phase; switch only at wave or phase boundaries to preserve prompt-prefix caching.

## Execution

0. **Rebase plan against `BASE` tip (Phase 0) and pre-wave preflight.** Whenever the current tip of `BASE` differs from the plan's baseline commit, or before launching each wave:
   - Run `python3 .agents/skills/mplan/scripts/plan-preflight.py --plan-dir <PLAN_DIR> --wave <N> --base <batch-or-base-ref>` (using `.agents/mplan.json` for optional `preflight.id_catalogs` and `scope_limits`). It checks `Code entry points` against the ref, computes current legacy file line counts via `git show`, and reports next free catalog IDs when configured — without the orchestrator reading `src/`, `tests/`, or large catalogs directly.
   - Delegate to a single `explorer` subagent for the wave only if `plan-preflight.py` reports moved symbols or `WARN`/`FAIL` items that require semantic analysis; update the affected briefs before launching implementers.
1. **Follow the plan.** Run the phases, waves and batches in the order the master plan gives, with its launch protocol, branch names, gates, evidence and status-light rules. Keep the milestone table, traceability, execution log and `SPEC` tracking sections in step with the work.
2. **Parallelize with worktrees.** Milestones of the same wave with disjoint write scopes run at the same time, one subagent and one git worktree each (in `.worktrees/m<NN>`, ignored by `.gitignore`, or outside the repository when the sandbox permits), passing the worktree directly as the subagent's working directory (`cwd` or harness equivalent). Milestones with overlapping files run in sequence.
3. **Test loop (each milestone, locally).** Run the milestone's test module or class first via `tests.one` from `.agents/mplan.json` (one shell call), and drop to a single test case only when debugging a failure. When one fails, fix it and re-run only that test, up to `test-retries` times, then continue; a failure never triggers a run of the whole suite. A test still failing after `test-retries` attempts is recorded with its output, the milestone goes 🔴 and the remaining tests still run. The full suite runs once, at the milestone gate, after the milestone tests pass; a regression it shows is fixed with the same loop on the failing test.
4. **Integrate.** Before merging a returned milestone into the batch branch, verify it with `verify` from `.agents/mplan.json` (passing `--allowed-path` for its `Write scope`, `--evidence <evidence-path>`, `--evidence-max-lines <limit>`, and `--proposals <proposals-path>`), without reading the evidence or proposals files directly. Merge with `--no-ff`, remove its worktree and merged branch immediately (`git worktree remove` and `git worktree prune`), then record the closed event with `plan-log.py add` and update the milestone light with `plan-state.py set-status` on the batch branch and commit those tracking updates immediately so the batch branch stays clean before the next merge. When closing a batch: sync the Phases table with `plan-state.py set-phase`, generate the pointer-only `scribe` brief with `prepare-scribe-brief.py` (which delegates shared-doc reconciliation and `plan-log.py render` to `scribe`), merge the batch into `UNIT_BRANCH`, and run `session-telemetry.py --harness auto --orchestrator-health --cursor <PLAN_DIR>/work/telemetry-cursor.json` to audit root-session health. For intermediate batches of multi-batch plans, push and open/update the single pull request from `UNIT_BRANCH` to `BASE` after the local gate passes; for single-batch plans and the final batch of multi-batch plans, keep changes local on `UNIT_BRANCH` and run `Verification` and `Finish` reconciliation (when configured) before pushing and opening/updating the PR.
5. **Blocked work.** A milestone that cannot be finished is marked 🔴 with the reason; milestones that depend on it are not launched; the rest continue. Contradictions or gaps in the plan are questions: with `--hitl on` ask the user and record the answer in the decisions file; with `--hitl off` write them to "Unresolved questions" and treat the affected milestones as blocked.

## Verification

If any milestone ended 🔴, skip the review: the implementation verdict is blocked. Otherwise, when every milestone is 🟢 on `<UNIT_BRANCH>` (compared against `<BASE>`, before pushing the final batch or opening/updating the final PR) and before any merge:

1. Run the review loop of `references/check.md` (review, triage, fix, questions, re-verify while blocking issues remain, up to `review-rounds`), with `assets/impl-reviewer-brief.md`, its placeholders filled in, as the reviewer's brief.
   - **Two-pass split for large diffs:** check `git diff --shortstat <BASE>...HEAD`. If the diff exceeds **800 touched lines or 12 files** (or modifies both `src/`/`tests/` and documentation/`docs/plan/`), launch two parallel reviewers with `<REVIEW_SCOPE>` set to `Pass A` (code, tests, and ACs) and `Pass B` (documentation, plan state, and hygiene — no `suite` run), then consolidate and renumber their issues (`I-01…`) before triage. Below the threshold, run a single `full` reviewer.
   - **Reviewer telemetry policy:** if a reviewer exceeded `call-limit` or `peak-context-tokens` but returned a complete verdict, record the overrun in the execution log and decisions file without relaunching it (the split rule applies only when work remains incomplete).
   - Fixes here may change code, tests and documents on `UNIT_BRANCH`, each one through the test loop above.
2. Record the implementation verdict, with its date and the reviews run, in the "Validation" section of the master plan and in the execution log: **verified** when the last review has no accepted blocking issue left unfixed and no question is unresolved; **blocked** otherwise.

## Finish

- **Verdict verified:** when `reconcile_brief` is configured in `.agents/mplan.json` (non-null), delegate reconciliation on `<UNIT_BRANCH>` to a fresh subagent using that brief file (instead of editing permanent specification docs inline), then check its telemetry and diff and update the shared plan files (`MASTER-PLAN.md` and execution log); if `reconcile_brief` is omitted or `null`, skip reconciliation. Next, run the **pre-PR cumulative scope gate**: verify `git diff --name-only <BASE>...HEAD` contains only files in the union of milestone `Write scope`s, shared plan documents, test catalogs, and reconciled permanent docs (any file outside that union blocks the push until reverted or explicitly recorded). Run the final `suite` gate, push `<UNIT_BRANCH>`, open or update the single pull request to `<BASE>`, and wait for the PR CI matrix with `ci_watch` from `.agents/mplan.json` (unless `ci_watch` is `null`). Then, with `--merge on`, merge the pull request into `BASE` and confirm `BASE` is green with `ci_watch` (`--sha <merge-sha> --branch <BASE>`); with `--merge off`, leave the pull request open and report its URL.
- **Verdict blocked:** no closing steps and no merge, with any value of `--merge`. Leave the pull request open, if one exists, and report its URL.
- **Cleanup.** No merged branch stays behind, locally or on the remote: delete milestone and batch branches once merged, and `UNIT_BRANCH` once its pull request is merged. Remove every worktree and prune. Check with `git branch --merged` and its remote equivalent. Unmerged branches are kept and listed in the report.

## Report

Shown in the chat when the work ends or stops:

- Implementation verdict, reviews run and the limit.
- Milestones with their final status; batches integrated; pull request URL and state; CI runs used versus the plan's budget.
- Tests that needed fixes, with attempts used; tests still failing, with their output.
- Issues fixed, rejected and still open, blocking first; questions answered and unresolved.
- Branches and worktrees removed; branches kept and why.
- Tree telemetry (calls, peak context, tokens) against the limits.
- What was not done.
