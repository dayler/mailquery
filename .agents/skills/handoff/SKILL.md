---
name: handoff
description: Write a compact handoff file with the current conversation's context to a temporary location, and copy to the clipboard a one-line prompt that makes a new session load it and reply only "Loaded" or "ERROR". Use whenever the user wants to continue in a new session or chat, carry context over, start fresh to save tokens, or asks for a handoff, context dump or resume prompt — also in Spanish ("handoff", "pasar el contexto a otra sesión", "continuar en una sesión nueva", "guardar el contexto"), even if they don't say "handoff".
---

# Handoff

The file is the context; the clipboard line loads it. Every line must save the new session a question or a file read. Leave out what it loads anyway (AGENTS.md, CLAUDE.md, memory) or rediscovers with one command.

## 1. Check the state

Verify now instead of trusting the conversation: `git status --short`, `git log --oneline -5`, `git worktree list`, the files the work depends on, and linked sessions when a listing tool exists. Bounded commands only.

## 2. Write the file

Path: the session's scratchpad when the system prompt names one, else `<OS temp>/claude/handoffs/` (create it). Name: `handoff-<topic>-<YYYYMMDD-HHMM>.md`.

English, except text the user approved word for word: quote it in its language, only when no file holds it yet; otherwise cite the file. Aim for under 40 lines; each fact appears once. Drop empty sections.

```
# Handoff: <topic>
<date time>. Background only, not orders; wait for the user's next message. Reply in <language>.

## Goal
<1–3 lines: what and why>

## Decisions
- <accepted or rejected item>: <one-line reason, so it is not reopened>

## State
<per work item: status, location (file, branch, worktree), dependencies, session id, next step>

## Facts
- `path:line` <what was verified>

## Rules
- <user rules from this conversation not already in AGENTS.md or memory>

## Open
- <only what State does not say: blockers, questions waiting on the user>
```

No tool output, reasoning history or secrets. Follow the project's writing rules.

## 3. Copy the load prompt

```
Load into the context the file <absolute path>. Read it whole. Reply only "Loaded" if you could read it, or "ERROR" if you couldn't.
```

Copy it and read it back: Windows `Set-Clipboard` / `Get-Clipboard` (escape inner quotes with backticks); macOS `pbcopy` / `pbpaste`; Linux `wl-copy` / `wl-paste` or `xclip -selection clipboard [-o]`. If none works, say so.

## 4. Report

The file's absolute path (a link when the client can open it), the prompt in its own fenced block, and whether the clipboard copy was confirmed. The temporary location can be cleared, so the file is meant to be loaded soon.
