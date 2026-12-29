# Repository rules

## Language

**Everything in the repository is written in English.** This covers source code, comments and docstrings, CLI help and any other user-facing text, configuration files and their documentation, example configuration files, `AGENTS.md`, skills, scripts and workflows.

Exceptions:

- **README:** always kept in both English (`README.md`) and Spanish (`README.es.md`). Both files carry the same content; a change to one is applied to the other in the same change.
- **`docs/`:** may be written in Spanish for now.

## Tables and figures

**Every table, image, diagram, chart or other figure carries a title**, in chat answers and in every file or artifact written. The title goes on its own line right above the table or figure: `**Tabla: <title>**` in Spanish documents and `**Table: <title>**` in English ones; a figure that is not a table uses `**Figura: <title>**` or `**Figure: <title>**`. A table or figure that is added or modified gets its title in the same change.

## Source code comments

**Every comment and docstring in the source code describes what the code does. It never justifies the code by citing documents, tickets or any other project artifact, and never points the reader to them.**

A comment states behavior, inputs, outputs, invariants or side effects. It does not explain why a document, a ticket or a decision required the code, and it does not point the reader elsewhere.

Forbidden in comments and docstrings:

- Documents and their parts: PRD, specs, plans, roadmaps, threat models, annexes, interface documents, READMEs; section numbers, rows, points and examples of any of them.
- Requirement and decision IDs: functional and non-functional requirements, acceptance criteria, ADRs, change requests, design decisions.
- Planning and tracking: milestones, phases, contracts, plan decisions, test case IDs.
- Tickets and work items: Jira keys, GitHub/GitLab issue and PR numbers, bug IDs, Slack threads, emails, meeting notes, and links to any tracker or external resource.
- Document or spec versions used as a justification.

Scope: `src/`, `scripts/`, `pyproject.toml`, `.github/workflows/` and any other code that is not an automated test.

**Only exception:** automated tests (`tests/`) may cite requirement IDs from the PRD (`docs/prd/`) and test case IDs defined in `docs/tests/`, for traceability. They never cite plans, milestones or other planning IDs.

Example:

```python
# Bad:  Row 5 of PRD §12.11 (M08, AC-15, JIRA-123): only a driver that can materialize attachments may continue.
# Good: Only a driver that can materialize attachments may continue.
```

## Source code limits

Going forward, every `*.py` file in the scopes below obeys these hard limits (total file lines, including comments, docstrings and blank lines):

**Table: Python source limits**

| Scope | File lines | Approved max | Line length | Nesting |
|---|---|---|---|---|
| `src/` | 800 | 1,050 | 120 chars | 4 levels |
| `tests/` | 1,050 | 2,100 | 120 chars | 4 levels |

- **New code:** must obey all limits; split by responsibility or flatten with early returns and helpers before reaching them.
- **Legacy files over a limit:** must not grow or add new violations; put new code in a new module or extract code so the file does not grow.
- **Nesting:** counts control-flow blocks inside a function (`if`/`for`/`while`/`try`/`with`/`match`).
- **Exceptions & gaming:** only file-line limits may be raised (up to `Approved max`), with explicit per-file owner approval **before** editing. Never self-authorize, defer splitting, strip docstrings/type hints, minify, or pack statements onto one line.

## Plans and permanent documents

Implementation plans, milestones, task lists and their evidence are temporary. They live only in `docs/plan/`, one directory per plan (`docs/plan/<plan-name>/`); plans that are open at the same time share no file. A plan is deleted only after the whole plan has been verified (its work, tests and evidence), a human reviewer has reviewed and approved it, and the change units it implements have been reconciled into the PRD. Until then, its directory stays in the repository: deleting it is an explicit final step, ordered by the owner, never automatic and never a side effect of the implementation finishing.

The PRD lives in `docs/prd/`, one file per section, with `docs/prd/00-indice.md` as its entry point. A change reaches the PRD only through a change unit, one file in `docs/changes/`, written and reconciled as `docs/changes/PROTOCOLO.md` describes. That document also says when a change needs a unit, when it needs a plan and how plans relate to units. A change unit is deleted only on the owner's order, once it is reconciled or withdrawn.

Nothing outside `docs/plan/` cites a plan: not code, not tests, not permanent documents, not READMEs. Permanent documents describe the product as it is. Anything a plan produces that must outlive it is moved, before deletion, into the permanent document that owns it. Historical records are the only other place that may mention past plans, and only as events: a historical record may name a plan but never cite it as a requirement or a justification.

## Plan structure and delegated implementation

This section applies to every agent that writes or executes a plan in `docs/plan/` that delegates implementation to subagents. The protocol file, brief template, briefs, evidence, proposals and handoff notes live in the plan's directory and are deleted with the plan.

**Limits**

Rules reference these names. The plan's protocol file may override any of them in one block at its start; briefs may not.

**Table: Limits of delegated implementation**

| Limit | Default | Meaning |
|---|---|---|
| `whole-read-lines` | 300 | Longest file, in lines, read whole |
| `range-lines` | 200 | Longest range, in lines, read in one call |
| `output-lines` | 60 | Lines of long command output that enter the conversation |
| `final-message-lines` | 60 | Lines of any subagent's final message (including support roles such as `test-runner`, `explorer`, `scribe` and reviewers); no raw logs or full files |
| `tool-call-budget` | 100 | Tool calls of a subagent session, every call included, before it hands off |
| `peak-context-tokens` | 150000 | Peak prompt context tokens of a subagent session before the orchestrator splits its remaining work |
| `relaunch-split` | 2 | Relaunches of a milestone before its remaining work is split or its brief revised; a split part only gets a revised brief |
| `relaunch-stop` | 3 | Relaunches of a milestone or split part before relaunching it stops |
| `evidence-max-lines` | 35 | Maximum lines of a milestone evidence file (`evidence/M<NN>.md` / `evidencia/M<NN>.md`) |
| `subagent-prompt-lines` | 25 | Maximum lines of a subagent launch prompt (base ~10-15 lines; pointers and 1-line deltas only; extra context goes to a file in `work/`) |
| `orchestrator-compactions-per-batch` | 3 | Alert threshold for root-session compactions within one batch (measured via `session-telemetry.py --orchestrator-health --cursor`) |
| `orchestrator-reads-per-wave` | 8 | Alert threshold for direct `read` calls by the orchestrator within one wave (measured via `session-telemetry.py --orchestrator-health --cursor`) |

**Plan documents**

- A plan never tells a subagent to read the master plan or a whole specification, catalog or interface document.
- Master plan: only milestones (each with the change unit it completes, if any), dependencies, file ownership and the launch protocol. Traceability, owner answers, decisions, risks and the execution log go in separate files.
- Protocol file: one file with every subagent rule not in `AGENTS.md` (branches and worktrees, evidence checklist, redaction, per-shell command and log redirection forms, the plan's log directory, the list of shared documents, limit overrides).
- Brief: one per milestone or split part, built from the plan's template, with only what that work needs: objective; write scope (exact files, or directories and globs for new tests and fixtures; always the evidence, proposal and handoff files; never a shared document); specification, catalog and interface ranges (heading plus line range at the baseline commit); next free test IDs; code entry points (file and function); baseline commit with known failures and skips; applicable decisions and owner answers; gate commands; log directory.
- The protocol file and briefs are concise: no background, history, examples or text already in `AGENTS.md`; a brief also omits what the protocol file or the specification says.
- Before the first implementation milestone, the orchestrator runs an infrastructure probe: it lists the authorized subagent models and launches one trivial child that returns a fixed token, confirming routes, depth and parallelism.
- The launch protocol hands each subagent its brief and the protocol file. The subagent reads `AGENTS.md` (unless the harness already loaded it), the protocol file and its brief whole, regardless of length, then the ranges the brief cites; anything else under the reading rule.

**Reading and output (every agent bound by this section)**

- A file of up to `whole-read-lines` lines may be read whole; when its length is unknown, the first read is a range. Longer files are located by search and read in ranges of at most `range-lines`; further consecutive ranges are read only while the task needs the rest of the same section or function. Searches are bounded by path, glob or result count.
- Potentially long command output (test suites, coverage, builds, full diffs, unbounded shell searches) goes to a log in the plan's log directory (for a subagent, the one in its brief), which is outside every checkout or ignored by git. At most `output-lines` lines enter the conversation: for tests, the summary line and one line per failing test (with more failures than fit, their count and the first ones); otherwise, the last lines. Details are read from the log in ranges. A gate passes when its exit code is zero or when its summary lists no failure other than the known failures and skips recorded in the brief; gate results come from the exit code or the summary line, never from truncated output. Short output, such as a single test case, `git status` or `git diff --stat`, enters directly; runs of more than one test module are never verbose (`-v`) in the conversation.
- Logs are scratch: the agent copies into the evidence file what the evidence needs.

**Subagent**

- To hand off, the subagent finishes the current edit, writes a short handoff note (done, pending, next command, open failures), commits everything (work-in-progress commits with failing tests are allowed on the feature branch) and returns.
- When it needs to write outside its write scope, it hands off and names the file and the required change in its final message. Changes to a shared document are proposals, never out-of-scope returns.
- It commits its evidence and its proposals for shared documents on its feature branch.
- After about `tool-call-budget` tool calls it starts no new work and hands off. The budget does not apply when only the final gate run and the evidence remain; a failing final gate is handed off.
- Its final message is an index of at most `final-message-lines` lines: proposed status, tool calls used, commit range and count, suite counts, coverage of touched modules, and the paths of its evidence, proposal and handoff files; a field that does not apply yet is stated as "not run". A blocking contradiction is summarized; its details and anything that does not fit go to the evidence file. The message never pastes those files.

**Orchestrator**

- The orchestrator coordinates only: it delegates, monitors, triages and evaluates results. It does not implement code or tests (`src/`, `scripts/`, `tests/`), does not run test or coverage suites directly, and does not read plan log files directly.
- **Orchestrator read discipline:** the orchestrator does not read `src/`, `scripts/`, `tests/`, `evidence/*.md` (`evidencia/*.md`), `work/*-proposals.md`, `work/*-findings.md`, large test/spec catalogs (`TEST-CATALOG.md`, `acceptance-matrix.md`), or the full execution log (`LOG.md` / `BITACORA.md`); it operates on each subagent's compact final message (`<= final-message-lines`) and bounded script outputs (`plan-preflight.py`, `plan-state.py`, `plan-log.py`, `verify-milestone.py`, `prepare-scribe-brief.py`). It never reads duplicate copies of the same plan document across multiple worktrees, and never manually summarizes `work/*-proposals.md` into long `scribe` briefs.
- **Append-only execution log and commit cadence:** the orchestrator (never a milestone subagent) appends closed events (`check`, `approve`, `milestone_close`, `relaunch`, `batch_close`, `verify`, `reconcile`) to `<plan-dir>/work/execution-log.jsonl` (or configured `--log-file`) via `plan-log.py add` and updates status lights via `plan-state.py set-status` on the batch branch / `UNIT_BRANCH`, committing those tracking updates immediately after each milestone merge so the working tree stays clean before the next `--no-ff` merge. Never record in-progress states or narrative sections in `LOG.md` / `BITACORA.md`; regenerate the table-only Markdown view with `plan-log.py render` at batch close.
- **Launch prompt hygiene:** keep subagent launch prompts within `subagent-prompt-lines` (default 25; standard template ~10-15 lines) with pointers and 1-line preflight/handoff deltas only; never paste rules from `AGENTS.md` or the protocol file, brief excerpts, or paragraphs, and omit handoff paths unless the file exists. Any exceptional extra context (such as a complex split) goes to a file under `work/` referenced by path.
- **Compact return control:** every subagent launched by the orchestrator — including support roles (`test-runner`, `explorer`, `scribe`, reviewers) — must return a compact final message of at most `final-message-lines` (default 60) lines, never pasting raw logs or full files; details stay in the log or evidence file on disk.
- The orchestrator is the sole logical owner of shared documents (master plan, execution log, traceability, proposals and doc reconciliation). It may make only punctual edits (at most 15 lines, such as status lights); any larger shared-document update is delegated to one serialized `scribe` subagent at a time, batched per wave or batch close rather than per milestone, to avoid cold-start overhead and concurrent writes.
- Avoid micro-delegation: batch pre-wave checks into one `explorer` per wave, and reserve `test-runner` for batch-close/pre-merge suites, `verify` runs and long failure-log diagnosis — do not spawn `test-runner` to re-run a milestone gate that the implementer already passed green.
- It checks each returned subagent with `.agents/skills/mplan/scripts/session-telemetry.py --harness auto --recent 10 --fail-on-alert --call-limit <tool-call-budget> --context-limit <peak-context-tokens>` (or the `telemetry` command configured in `.agents/mplan.json`), injecting the effective limits from this table or the plan protocol override; a child above either limit triggers the split rule even when it reports success.
- After an out-of-scope return it widens the scope, delegates a targeted subagent or chooses an alternative, and records the resolution in the brief; it never relaunches with a brief that does not reflect it.
- It relaunches in the same worktree and branch with the current brief plus the handoff note. Every launched subagent relocates stale line ranges by heading or function search. Split parts run one after another in that worktree.
- It counts every relaunch, whatever its cause, and records it in the execution log (via `scribe` or a punctual edit). After `relaunch-split` relaunches of a milestone it splits the remaining work or revises the brief. A split part's first launch is not a relaunch, its relaunches count only toward that part, and it is never split again. After `relaunch-stop` relaunches of a milestone or split part, or after a budget handoff with no change outside its handoff note, it stops relaunching that milestone or part, marks it blocked with the reason and reports it to the owner. Parts that depend on a blocked milestone or part are marked blocked with the same reason and reported; they are not launched. Remaining parts that do not depend on it continue.
