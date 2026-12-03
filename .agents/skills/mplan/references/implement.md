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
- The working tree of `BASE` is clean and up to date with its remote.

## Always

- Never commit, merge or push to `main` or `master`, with any flag or instruction in the plan.
- Nothing is pushed before it passes locally.
- No tags and no releases unless the user orders them.
- Every milestone starts in a fresh subagent with no conversation context, even when run serially. If the orchestrator cannot launch one, it stops and asks the owner; never implements inline as a workaround, and never changes the launch protocol without the owner's approval.
- `--merge on` is the merge order: verified verdict + green CI → merge, never ask. Ask only about plan contradictions.
- The PR head carries no `[skip ci]`; every CI wait (on the PR and post-merge on `<BASE>`) runs as a single background call to `python3 scripts/watch-ci.py --sha <sha>` instead of multiple `gh run list`/`watch`/`rerun` calls.
- Orchestrator: long output to logs (≤ `output-lines` in chat); one blocking wait per external process, no polling; dedicated edit tools (`edit` or harness equivalent), never `sed`; no whole re-reads of files already in context.
- Verify each returned milestone with `python3 scripts/verify-milestone.py --worktree <path> --base <batch-branch> [--session <id>] [--suite-log <log>]` (and `scripts/session-telemetry.py --recent 10 --fail-on-alert` with effective limits when not checked via `--session`); over either limit triggers the split rule before any relaunch.
- Full suite via `scripts/run-test.py suite`: once per milestone gate, once per batch close, once pre-merge; regressions use `run-test.py one`.
- Context continuity: inside `/mplan --implement`, never pause for `/compact` or `handoff`; context containment relies on `scripts/watch-ci.py`, `scripts/verify-milestone.py`, delegating `prd-reconciler`, and harness auto-compaction as fallback.

## Execution

1. **Follow the plan.** Run the phases, waves and batches in the order the master plan gives, with its launch protocol, branch names, gates, evidence and status-light rules. Keep the milestone table, traceability, execution log and `SPEC` tracking sections in step with the work.
2. **Parallelize with worktrees.** Milestones of the same wave with disjoint write scopes run at the same time, one subagent and one git worktree each (in `.worktrees/m<NN>`, ignored by `.gitignore`, or outside the repository when the sandbox permits), passing the worktree directly as the subagent's working directory (`cwd` or harness equivalent). Milestones with overlapping files run in sequence.
3. **Test loop (each milestone, locally).** Run the milestone's unit tests and automated test cases one at a time. When one fails, fix it and re-run only that test, up to `test-retries` times, then go on to the next test; a failure never triggers a run of the whole suite. A test still failing after `test-retries` attempts is recorded with its output, the milestone goes 🔴 and the remaining tests still run. The full suite runs once, at the milestone gate, after every test of the milestone passes alone; a regression it shows is fixed with the same loop on the failing test.
4. **Integrate.** Verify each returned milestone with `scripts/verify-milestone.py` before merging it into the batch branch, then remove its worktree and merged branch immediately (`git worktree remove` and `git worktree prune`); then merge batch into `UNIT_BRANCH`, and maintain the single pull request from `UNIT_BRANCH` to `BASE`, as the plan's batch protocol says. Push only what passed its local gate. Use the CLI of the project's host (`gh`, `glab` or equivalent).
5. **Blocked work.** A milestone that cannot be finished is marked 🔴 with the reason; milestones that depend on it are not launched; the rest continue. Contradictions or gaps in the plan are questions: with `--hitl on` ask the user and record the answer in the decisions file; with `--hitl off` write them to "Unresolved questions" and treat the affected milestones as blocked.

## Verification

If any milestone ended 🔴, skip the review: the implementation verdict is blocked. Otherwise, when every milestone is 🟢 and the pull request is open, and before any merge:

1. Run the review loop of `references/check.md` (review, triage, fix, questions, re-verify while blocking issues remain, up to `review-rounds`), with `assets/impl-reviewer-brief.md`, its placeholders filled in, as the reviewer's brief. Fixes here may change code, tests and documents on `UNIT_BRANCH`, each one through the test loop above and pushed to the same pull request.
2. Record the implementation verdict, with its date and the reviews run, in the "Validation" section of the master plan and in the execution log: **verified** when the last review has no accepted blocking issue left unfixed and no question is unresolved; **blocked** otherwise.

## Finish

- **Verdict verified:** when the project requires reconciling `<SPEC>` into the PRD, delegate that reconciliation on `<UNIT_BRANCH>` to a fresh subagent using `assets/prd-reconciler-brief.md` (instead of editing `docs/prd/` inline). On return, check its telemetry and diff, update the shared plan files (`MASTER-PLAN.md` and execution log), run the final `suite` gate, push, and wait for the PR CI matrix with `python3 scripts/watch-ci.py --sha <pr-head-sha>`. Then, with `--merge on`, merge the pull request into `BASE` and confirm `BASE` is green with `python3 scripts/watch-ci.py --sha <merge-sha> --branch <BASE>`; with `--merge off`, leave the pull request open and report its URL.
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
