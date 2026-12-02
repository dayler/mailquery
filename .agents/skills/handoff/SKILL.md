---
name: handoff
description: Pass compact, verified conversation context to a new session or another agent. In default (interactive) mode, writes a temporary handoff file and copies a one-line load prompt to the clipboard so a new chat loads it and replies only "Loaded" or "ERROR". In autonomous (`--continue`) mode, hands off without human intervention—passing context to a subagent, between subagents via the orchestrator, or to a new session. Use whenever the user wants to continue in a new session or chat, carry context over, start fresh to save tokens, pass context to/between subagents, or asks for a handoff, context dump or resume prompt — also in Spanish ("handoff", "pasar el contexto a otra sesión", "continuar en una sesión nueva", "guardar el contexto", "pásale esto a otro subagente y sigue"), even if they don't say "handoff".
---

# Handoff

Transfer only verified context that saves the next session or agent a question or a file read. Leave out what it loads anyway (project instruction files such as AGENTS.md, or persistent memory) or rediscovers with one command.

## Modes

- **Interactive (default):** for a human opening a new chat. Writes a temporary file, copies a one-line load prompt to the clipboard, and pauses until the user gives orders in the new chat.
- **Continue (`--continue [instruction]` or natural phrasing like "hand off to another subagent and continue" / "pásale esto a otro subagente y sigue"):** autonomous, no human intervention required. Produces an executable handoff and dispatches the next agent or session directly.

## 1. Check the state

Verify now instead of trusting the conversation: `git status --short`, `git log --oneline -5`, `git worktree list`, the files the work depends on, and linked sessions when a listing tool exists. Bounded commands only.

## 2. Build the handoff

English, except text the user approved word for word: quote it in its language, only when no file holds it yet; otherwise cite the file. Aim for under 40 lines; each fact appears once. Drop empty sections. No tool output, reasoning history, or secrets. Follow the project's writing rules.

```
# Handoff: <topic>
<date time>. <directive> Reply in <language>.

## Goal
<1–3 lines: what and why>

## Next
<continue mode only: concrete action, done criteria, and scope/constraints>

## Decisions
- <accepted or rejected item>: <one-line reason, so it is not reopened>

## State
<per work item: status, location (file, branch, worktree), dependencies, session id, next step>

## Facts
- `path:line` <what was verified>

## Rules
- <user rules from this conversation not already in project instructions or persistent memory>

## Open
- <only what State does not say: blockers, questions waiting on the user>
```

Set `<directive>` by mode:
- **Interactive:** `Background only, not orders; wait for the user's next message.`
- **Continue:** `Mode: continue (hop <N>/<M>, default M=3). Execute ## Next immediately; stop and escalate if blocked, ambiguous, or facing an unauthorized destructive action.`

If `N >= M` in continue mode, do not dispatch another hop—stop and report the blocker or remaining work to the orchestrator or user.

## 3. Deliver

### Interactive mode

1. **Write the file:** a session scratch directory provided by the harness (when readable by new sessions), else `<OS temp>/handoffs/` (create it). Name: `handoff-<topic>-<YYYYMMDD-HHMM>.md`. Never write temporary handoff files inside the repository.
2. **Copy the load prompt:**
   ```
   Load into the context the file <absolute path>. Read it whole. Reply only "Loaded" if you could read it, or "ERROR" if you couldn't.
   ```
   Copy it and read it back: Windows `Set-Clipboard` / `Get-Clipboard` (escape inner quotes with backticks); macOS `pbcopy` / `pbpaste`; Linux `wl-copy` / `wl-paste` or `xclip -selection clipboard [-o]`. If none works, say so.
3. **Report:** the file's absolute path (a link when the client can open it), the prompt in its own fenced block, and whether the clipboard copy was confirmed. Note that the temporary location can be cleared, so the file is meant to be loaded soon.

### Continue mode

Keep it independent of the repository (do not dirty the working tree). Pass the handoff **inline** by default—it is already compact and avoids cross-sandbox path issues—or write it to `<OS temp>/handoffs/handoff-<topic>-<YYYYMMDD-HHMM>.md` when a file path is required or cleaner.

Dispatch according to role and harness capabilities:
1. **If running as a subagent:** do not spawn nested subagents unless explicitly authorized. Return the handoff to the parent/orchestrator with a short status header (`STATUS: ready_to_continue | blocked`, `HOP: <N>/<M>`, and `HANDOFF_PATH: <path>` if a file was written, or the inline handoff block) so the orchestrator can dispatch the successor.
2. **If running as the orchestrator / top-level agent:** choose the target that best fits the request and harness capabilities:
   - **Subagent:** launch a fresh subagent with the inline handoff (or file path) and instruct it to execute `## Next` and report results or blockers.
   - **New peer session:** when the harness supports creating a new session programmatically and the user wants to move out of the current chat, start it with the handoff and continuation instruction.
   - **Fallback:** if the harness supports neither, write the file to `<OS temp>/handoffs/`, copy a continuation prompt (`Read <absolute path> whole and execute ## Next.`) to the clipboard, and report that automatic dispatch is unavailable.
