---
name: postmortem
description: "Run an execution post-mortem over DSH session telemetry (calls, input/cache/output tokens, peak context, models, wall time, frequency, tool payload breakdown, root causes and mechanical action plan). STRICTLY manual: invoke ONLY when the user explicitly requests `/postmortem` or asks for a session/execution post-mortem; never run automatically after a plan or session."
---

# postmortem: execution telemetry analysis

Run ONLY on explicit user request (`/postmortem [session-id-or-prefix] [--recent N] [--save]`). Never run automatically, never invoke from `mplan`, and never write repository files unless `--save` (or explicit save request) is given.

## Procedure

1. **Collect telemetry.** Run `python3 scripts/session-telemetry.py --tree --json [--parent <id> | --recent <N>]` against the workspace session bucket (default `~/.dsh/sessions/--Users-dayler-dev-github-mailquery--`, or the active workspace bucket). Check scheduled tasks (`schedule_list`) to classify frequency (`one-off` vs `recurring/scheduled/looping`).
2. **Inspect outliers.** For any session exceeding limits (`calls > 100` or `peak > 150k`), measure tool-call distribution, tool-result payload sizes, repeated file reads, full-suite launches and blocking waits directly from its `session.v4.jsonl.zstd` archive. Never guess.
3. **Report in the user's language**, with titled tables (`**Tabla:**` / `**Table:**`):
   - **Run summary:** plan/run name, root + subagent count, delegation depth, model(s), frequency, wall time vs active time, total LLM calls, prompt total (input + cache read + cache write), output tokens, peak context.
   - **Per-session breakdown:** every root and subagent with calls, input, cache read, output, peak, duration, model and limit verdict (`ok` / `ALERT`).
   - **Root causes:** quantified token/time leaks (context replication ratio, oversized tool outputs, repeated reads, full-suite loops, rework, unnecessary waits/prompts).
   - **Action plan:** concrete mechanical fixes (profile config, scripts, template bounds) — avoid adding prose rules where a mechanism fits.
4. **Optional archive (`--save` only).** When requested, save the report to `docs/archive/<YYYY-MM-DD>-postmortem-<slug>.md` (naming past plans only as historical events, never as requirements) and link it from `docs/archive/README.md`.
