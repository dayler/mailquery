Skeletons of the master plan's companion files and of the evidence file. Each block below is one file.

---

# Traceability — <NAME>

**Table: AC → milestone → tests → status**

| AC | Part | Milestone | Tests | Status |
|---|---|---|---|---|
| … | … | M01 | … | ⚪ |

---

# Decisions, risks and owner answers — <NAME>

## Open decisions

- **D-01 (<blocks phase n | does not block>).** <what is undecided, why, what it holds back>

## Applied decisions

- **D-02.** <decision taken while planning and its reason>

## Risks

- **R-01. <name>.** <risk>. Mitigation: <mitigation>.

## Owner answers

<date, question, answer; or "None yet.">

---

# Execution log — <NAME>

Generated from `work/execution-log.jsonl` via `plan-log.py render` (closed events only; details live in `evidence/M<NN>.md` and `DECISIONS.md`). Never edit manually or add narrative sections below the table.

**Table: Execution log**

| Date | Event / Item | Status | Commit | Suite / Cov | Relaunches / Telem. | Evidence | Notes |
|---|---|---|---|---|---|---|---|

---

# Evidence — M<NN>

Compact evidence file (`<= evidence-max-lines`, default 35 lines). Written and committed by the subagent on its milestone branch; verified mechanically by `verify-milestone.py --evidence`. Never include `git diff --stat` tables, per-file line-count tables, prose per test method, line-by-line uncovered coverage tables, or repeated standard commands.

- **Git:** `<milestone-branch>` | base `<base-sha>`
- **one:** <N> tests OK (<duration>) — `<test modules>`
- **cov:** <X>% total (`<mod1>` <Y>%, `<mod2>` <Z>%) | or `deferred (<reason>)`
- **suite:** <summary line or "not run (reserved to M<NN>; baseline ...)">
- **ACs -> tests:**
  - AC-<N>: `<ID range>` (`<test module>`)
- **Goldens:** none
- **Risks / debt / decisions / pending:** none
