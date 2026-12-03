# `mplan` — Portable Implementation Planning & Execution Skill

`mplan` is a harness-agnostic, repository-portable skill for planning, validating, approving, and executing implementation plans using isolated git worktrees, independent reviewers, and bounded verification gates.

## Quick start

Run `/mplan --init` (or any operational `/mplan` command on a repository without `.agents/mplan.json` — `--init` runs automatically; `/mplan --help` never triggers it).

## Configuration: `.agents/mplan.json`

`.agents/mplan.json` holds only what varies per repository. Any omitted key uses the skill's built-in defaults.

### Minimal example (standard repository)

```json
{
  "base_branch": "main",
  "tests": {
    "one": "pytest -q {target}",
    "suite": "pytest -q"
  }
}
```

### Full example (custom runner, code limits, and PRD reconciliation)

```json
{
  "base_branch": "develop",
  "tests": {
    "one": "python3 scripts/run-test.py one {target}",
    "suite": "python3 scripts/run-test.py suite {log}",
    "cov": "python3 scripts/run-test.py cov {log} --include={paths}"
  },
  "verify": "python3 .agents/skills/mplan/scripts/verify-milestone.py --scope-limit src/=800 --scope-limit scripts/=800 --scope-limit tests/=1050 --max-line-length 120 --max-nesting 4",
  "ci_watch": "python3 .agents/skills/mplan/scripts/ci-watch-gh.py --sha {sha}",
  "telemetry": "python3 .agents/skills/mplan/scripts/session-telemetry.py --harness auto",
  "reconcile_brief": "docs/assets/reconciler-brief.md"
}
```

**Table: `.agents/mplan.json` keys and defaults**

| Key | Default when omitted | Purpose |
|---|---|---|
| `base_branch` | `AGENTS.md` or repo default branch | Target integration branch for `UNIT_BRANCH` and PRs. |
| `plan_dir` | `docs/plan` | Directory where temporary plan directories live. |
| `tests.one` | Project's native single-test command | Runs one test module, class, or case (bounded output). |
| `tests.suite` | Project's native full-suite command | Runs the full suite to `{log}` with bounded summary output. |
| `tests.cov` | *(optional)* | Runs coverage to `{log}` for touched `{paths}`. |
| `verify` | `python3 .agents/skills/mplan/scripts/verify-milestone.py` | Single-command milestone gate. Pass optional `--scope-limit`, `--max-line-length`, `--max-nesting`, and `--telemetry-cmd` inline. |
| `ci_watch` | `python3 .agents/skills/mplan/scripts/ci-watch-gh.py --sha {sha}` | Watches PR/branch CI. Override for other hosts (e.g. GitLab `glab`) or set `null` if no CI. |
| `telemetry` | `python3 .agents/skills/mplan/scripts/session-telemetry.py --harness auto` | Checks session call/context limits. Override with a custom script or set `null` to disable. |
| `reconcile_brief` | *(omitted — disabled)* | Path to the project's post-verification reconciliation brief. Ignored when omitted or `null`. |

## Bundled scripts and dependencies

All bundled scripts live in `.agents/skills/mplan/scripts/` and use only the Python standard library (`Python >= 3.10`):

- **`ci-watch-gh.py`:** discovers and watches GitHub Actions runs, auto-reruns recoverable cancelled jobs, and prints bounded failure logs. **Dependencies:** `Python >= 3.10`, `git`, and an authenticated `gh` CLI on `PATH`.
- **`verify-milestone.py`:** checks clean working tree, commits, `git diff --check`, `git diff --stat`, optional `--allowed-path` globs, optional `--suite-log`, optional Python source limits (`--scope-limit PREFIX=INT`, `--max-line-length INT`, `--max-nesting INT`), and optional `--session` telemetry. **Dependencies:** `Python >= 3.10`, `git`.
- **`session-telemetry.py`:** facade over `telemetry_adapters/` (`dsh`, `claude`, `codex`, `qwen`) with `--harness auto|dsh|claude|codex|qwen|none`, tree rendering, aggregated `lead`/`subagents`/`total` summaries, and limit alerts. **Dependencies:** `Python >= 3.10`, `git` (plus `zstd` CLI only when reading DSH archives).

## Writing a `reconciler-brief.md`

Some repositories maintain living specification documents (such as a PRD, architecture index, or API contract) that must be updated once a change unit is implemented and verified.

1. Start from the generic template at `.agents/skills/mplan/assets/reconciler-brief.md` (or let `/mplan --init` generate it interactively).
2. Save the project-specific copy inside your repository (for example `docs/assets/reconciler-brief.md`).
3. Replace all placeholders:
   - `<TARGET_DOCS>`: files the reconciler may edit (e.g. `docs/prd/*.md`).
   - `<PROTOCOL_DOC>`: document defining how changes are reconciled.
   - `<RELATED_OPEN_SPECS>`: other open specs whose anchors might need updating.
   - `<STATUS_VALUE>`: final status written back into `<SPEC>` (e.g. `reconciled`).
   - `<STRUCTURAL_GATES>`: commands verifying doc/index consistency before committing.
4. Register the file path under `"reconcile_brief"` in `.agents/mplan.json`. If your repository does not reconcile specs into living docs, leave `"reconcile_brief"` unset.

## Extending telemetry for a new harness

You have two ways to integrate a new agent harness:

### Option 1 — Add an adapter to `scripts/telemetry_adapters/`

Create `.agents/skills/mplan/scripts/telemetry_adapters/<name>.py` implementing three functions and register it in `telemetry_adapters/__init__.py`:

1. `default_bucket(repo_root: str) -> str | None`: returns the local session directory for `repo_root` (respecting `AGENT_TELEMETRY_BUCKET` if set).
2. `list_sessions(paths: list[str], recent: int | None, repo_root: str | None = None) -> list[tuple[str, float]]`: returns `(session_path, mtime)` pairs sorted newest-first, truncated to `recent`.
3. `summarize(session_path: str) -> dict | None`: returns a normalized session dict with keys `id`, `session`, `parent`, `origin`, `depth`, `calls`, `turns`, `prompt_tokens`, `input_tokens`, `cache_read_tokens`, `cache_write_tokens`, `output_tokens`, `peak_context`, `models`, `top_tools`, `first_ts`, `last_ts`, `duration_s` (or `None` if empty).

### Option 2 — Plug in a standalone script via `.agents/mplan.json`

Set `"telemetry": "python3 path/to/my-telemetry.py"` in `.agents/mplan.json`. The script must accept:

- `--session <id-or-label>`, `--call-limit <int>`, `--context-limit <int>`, `--recent <int>`, `--json`, `--fail-on-alert`

and print a single JSON object on `stdout`:

```json
{
  "harness": "my-harness",
  "skipped": false,
  "call_limit": 100,
  "context_limit": 150000,
  "sessions": [
    {
      "id": "abc123",
      "session": "M01",
      "parent": null,
      "calls": 42,
      "input_tokens": 50000,
      "cache_read_tokens": 400000,
      "cache_write_tokens": 0,
      "output_tokens": 12000,
      "prompt_tokens": 450000,
      "peak_context": 95000,
      "first_ts": 1700000000000,
      "last_ts": 1700000120000,
      "flag": "ok"
    }
  ],
  "summary": { "lead": {}, "subagents": {}, "total": {} }
}
```

If local telemetry is unavailable, exit `0` with `{"skipped": true, "reason": "...", "sessions": []}` so `verify-milestone.py` reports `telemetry_status: skipped` cleanly.
