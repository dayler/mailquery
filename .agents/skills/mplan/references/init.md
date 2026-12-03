# Plan initialization (`--init`)

Configure `.agents/mplan.json` and, when needed, the project's bounded test runner and reconciliation brief so `mplan` works cleanly with this repository's language, test framework, CI provider, and documentation workflow.

`--init` runs explicitly via `/mplan --init [--hitl on|off]` and **automatically** on the first operational `/mplan` command (`<spec>`, `--check`, `--approve`, `--implement`) whenever `.agents/mplan.json` does not exist. `/mplan --help` and `-h` never trigger `--init`.

## Procedure

1. **Auto-detect repository defaults (read-only).**
   - Integration branch (`base_branch`): check `AGENTS.md` or git branches (`develop` if present, otherwise default branch such as `main`).
   - Language and test stack: inspect project manifests (`pyproject.toml`, `package.json`, `pom.xml`, `build.gradle`, `go.mod`, `Cargo.toml`, CI workflows) and existing test scripts (`scripts/run-test.*`).
   - Code limits: check `AGENTS.md` for repository line/length/nesting limits that map to `verify-milestone.py` flags (`--scope-limit`, `--max-line-length`, `--max-nesting`).
   - CI provider: check `.github/workflows/` (default: `ci-watch-gh.py`), `.gitlab-ci.yml` (custom `ci_watch`), or none (`null`).
   - Permanent specification docs: check whether the repository keeps living requirements/PRD docs (e.g. `docs/prd/`, `docs/specs/`, `docs/changes/`).

2. **Short confirmation questionnaire (skip if `--hitl off`).**
   Ask one concise batch of questions (2–4 items) to confirm:
   - `base_branch` and test commands (`one`, `suite`, optional `cov`).
   - Whether to generate a bounded test-runner wrapper script (recommended if the raw test command prints unbounded output or parallel worktrees need a lock).
   - Whether the project reconciles completed specifications into permanent documentation (`reconcile_brief`).
   - If `reconcile_brief` is desired and none exists yet, ask 2–3 focused questions (or invoke `/grill-me` if available and the documentation protocol is complex) to capture: target docs, protocol doc, final spec status, and structural validation commands.

3. **Generate project files.**
   - **Test runner wrapper (if needed):** create a small script in the project (e.g. `scripts/run-test.py` or `scripts/run-test.sh`) tailored to the repository's language and test tool, implementing the 3-mode contract:
     - `one <target>` — runs one test/class/module with bounded output (≤ 60 lines).
     - `suite <log-path>` — redirects full suite output to `<log-path>` and prints only `exit=<code>`, `log=<path>`, summary line, and failing test lines.
     - `cov <log-path> --include=<paths>` *(optional)* — runs coverage to `<log-path>` and prints bounded report.
     Validate the wrapper by running one real test before keeping it.
   - **Reconciliation brief (only if enabled):** copy `assets/reconciler-brief.md` to the project path chosen (e.g. `docs/assets/reconciler-brief.md`) and fill in its placeholders (`<TARGET_DOCS>`, `<PROTOCOL_DOC>`, `<RELATED_OPEN_SPECS>`, `<STATUS_VALUE>`, `<STRUCTURAL_GATES>`). If reconciliation is not needed, omit `reconcile_brief`.
   - **`.agents/mplan.json`:** write only the minimal keys needed for this repository (keep defaults out unless customized; see `README.md`).

4. **Verify and report.**
   - Validate `.agents/mplan.json` is valid JSON and every referenced script/brief path exists.
   - Report the created/updated files and, when `--init` was triggered automatically by another `/mplan` command, proceed directly to that command.
