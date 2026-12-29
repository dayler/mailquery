# Plan — <title>

- **Spec:** `<SPEC>`.
- **Unit branch:** `feature/<NAME>`, created from `<BASE>`.
- **Plan files:** subagent rules in `RULES.md`; traceability in `TRACEABILITY.md`; decisions, risks and owner answers in `DECISIONS.md`; execution log in `LOG.md`; evidence in `evidence/M<NN>.md`; handoff notes and proposals in `work/`.

## Validation

- **Plan verdict:** not validated (date —, reviews run —)
- **Approval:** not approved
- **Implementation verdict:** not verified (date —, reviews run —)

## Unresolved questions

None.

## Legend

⚪ pending · 🟡 in progress · 🟢 done · 🔴 blocked

## Milestones

**Table: Milestones**

| Milestone | Status | Depends on | ACs | Wave | Batch |
|---|---|---|---|---|---|
| [M01 — <title>](M01-<slug>.md) | ⚪ | — | … | 1 | 1 |

## Dependencies and waves

**Figure: Dependency graph**

```mermaid
graph LR
  M01 --> M02
```

- **Wave 1:** <milestones; which run in parallel>.

## File ownership

- **M01:** <files>.
- **Orchestrator (shared documents):** those listed in `RULES.md`.

## Plan phases

**Table: Phases of the master plan**

| Phase | Content | Status |
|---|---|---|
| 0 Preparation | <spec ready to implement, baseline taken, branches created, prior refactors> | ⚪ |
| 1 Implementation | Waves 1 to <n> | ⚪ |
| 2 Integration | Batches closed, single PR, green matrix | ⚪ |
| 3 Closing | <spec status, manual checks, merge per `--merge` flag> | ⚪ |

## Batches and integration

**Table: Integration batches**

| Batch | Milestones | Integration branch | Expected CI runs |
|---|---|---|---|

**Table: Integration budget**

| Scenario | PRs | Matrix runs | Jobs |
|---|---|---|---|
| This plan | 1 | … | … |
| One PR per milestone | … | … | … |

<integration rules: milestone → batch, batch → unit branch, single PR (for single-batch plans and the final batch of multi-batch plans, run independent review, fixes and specification reconciliation when configured in `.agents/mplan.json` locally on `UNIT_BRANCH` before pushing and opening/updating the PR so CI runs stay at 1 per batch + 1 post-merge on `<BASE>`), CI triggers, package version, restrictions>

## Gates

- **Milestone:** …
- **Batch:** …
- **Phase:** …

## Launch protocol

1. **Before launch.** No milestone is launched unless the plan verdict is ready, "Unresolved questions" is empty and the plan is approved. <dependency check, worktree reset to the batch tip, baseline>
2. **Context (launch prompt `<= subagent-prompt-lines`, default 25; base template ~10-15 lines).** Pass pointers and 1-line preflight/handoff deltas only; never paste rules from `AGENTS.md`/`RULES.md` or brief excerpts, and omit handoff lines unless the file exists. Write exceptional extra context (such as a complex split) to a file under `work/` and pass only its path:
   ```text
   Implement milestone M<NN> in worktree `.worktrees/m<NN>` (branch `feature/<NAME>-m<NN>`, base `feature/<NAME>-batch-<B>`).
   Read in order:
   1. `AGENTS.md` (if not already loaded)
   2. `<PLAN_DIR>/RULES.md`
   3. `<PLAN_DIR>/M<NN>-<slug>.md`
   Follow all limits in `RULES.md` (including `evidence-max-lines: 35`).
   Commit `evidence/M<NN>.md` (and `work/M<NN>-proposals.md` if needed), run `verify-milestone.py --evidence evidence/M<NN>.md --proposals work/M<NN>-proposals.md`, and return the compact index (<= 60 lines).
   ```
3. **Deliverables.** <commits, compact evidence (`<= evidence-max-lines`), proposals, handoff note when handing off, compact final message>
4. **Status lights.** Orchestrator updates `MASTER-PLAN.md` via `plan-state.py set-status` / `set-phase` and logs closed events via `plan-log.py add` (committed immediately on the batch branch after each merge).
5. **Milestone closing.** Verify via `verify-milestone.py --evidence --proposals`, merge `--no-ff`, log with `plan-log.py add`, update light with `plan-state.py set-status`, commit tracking files; at batch close run `prepare-scribe-brief.py` and delegate shared-doc sync and `plan-log.py render` to `scribe`.
6. **Defects and gaps.** <return to 🟡; contradictions go back to the orchestrator; owner answers recorded>
