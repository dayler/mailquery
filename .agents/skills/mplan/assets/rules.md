# Subagent rules — <NAME>

**Limits:** <the project's, or overrides>.

## Branches and worktrees

- Milestone branch: `feature/<NAME>-m<NN>`, created from the tip of its batch branch, never from `<BASE>`.
- Worktree: `.worktrees/m<NN>` (ignored in `.gitignore`, or a path outside the repository when the sandbox permits), one per active milestone, reset to the batch tip and removed immediately after its merge.
- The subagent does not merge, push or open PRs.

## Shared documents

Written only by the orchestrator (or `scribe`); the subagent proposes changes in `work/M<NN>-proposals.md` and never modifies `work/execution-log.jsonl` (or `work/bitacora.jsonl`):

- <master plan, this file, traceability, decisions, log>
- `<SPEC>`
- <other project documents with a single writer>

## Log directory

`<path outside every checkout or ignored by git>`

## Command forms and test loop

- **Single test / group (primary dev & fix loop):** `<tests.one from .agents/mplan.json>`
- **Full suite (final milestone gate only):** `<tests.suite from .agents/mplan.json>` (log at `<log-dir>/m<NN>-suite.log`)
- **Coverage (final gate, if configured):** `<tests.cov from .agents/mplan.json>` (log at `<log-dir>/m<NN>-cov.log`)
- **Diff check:** `git diff --check <batch-branch>...HEAD && git diff --stat <batch-branch>...HEAD`
- **Test loop:** run the milestone's test module or class first via `tests.one` (one shell call), and drop to a single test case only when debugging a failure (fix and re-run only that test up to `test-retries`; never run `suite` to debug a failure). Run `suite` once at the final gate; fix any regression with `tests.one`.

## Tool hygiene

- Pass the worktree through the command's working-directory parameter (`workdir`/`cwd`) or run inside the assigned worktree `cwd`; never prefix every shell command with `cd <path> && ...`.
- Use dedicated read, search, glob and edit tools (`read`, `grep`, `glob`, `edit` or harness equivalents) — in parallel when independent — instead of calling `grep`, `rg`, `sed`, `cat`, `head`, `tail`, `find` or `wc` through the shell.
- Consolidate closing checks (touched source line counts, `git status --short`, `git diff --check`, `git diff --stat`) into a single shell call (`verify` from `.agents/mplan.json`, default `python3 .agents/skills/mplan/scripts/verify-milestone.py`, or one `&&`-chained command). Exceeding ~40 shell calls usually indicates insufficient batching.

## Evidence

Written and committed by the subagent in `evidence/M<NN>.md` (`<= evidence-max-lines`, default 35 lines; indexed in its `<= final-message-lines` final message), with shared-doc proposals in `work/M<NN>-proposals.md`. Follow the compact skeleton in `assets/companions.md` (`Git`, `one`, `cov` or `deferred (<reason>)`, `suite`, `ACs -> tests`, `Goldens`, `Risks / debt / decisions / pending`). Never include `git diff --stat` tables, per-file line-count tables, prose per test method, or repeated standard commands. Verify before closing with `verify-milestone.py --evidence evidence/M<NN>.md --proposals work/M<NN>-proposals.md` (and optionally `--emit-evidence` beforehand to scaffold objective fields).

## Redaction

<what evidence and copied logs never contain>

## Tests

<framework, naming, isolation and platform conventions of the existing suite>
