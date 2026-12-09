"""Rendering helpers for ``mailquery init`` summaries, previews and next steps."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from mailquery.cli_style import TerminalStyle
from mailquery.harness_install import mcp_install_prompt, skill_install_prompt

_MISSING = object()


def _lookup(doc: dict[str, Any], key: str) -> Any:
    """Return the value at the dotted ``key`` path, or ``_MISSING``."""
    current: Any = doc
    for part in key.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def render_summary(
    config_path: Path,
    before: dict[str, Any],
    doc: dict[str, Any],
    keys: Sequence[str],
    advanced_keys: Sequence[tuple[str, str]],
    style: TerminalStyle,
) -> str:
    """Render a readable summary of the accounts and options being configured."""
    is_update = config_path.exists()
    kind = "update existing" if is_update else "new file"
    lines = [
        f"  {style.bold('Summary of changes:')}",
        f"    Config file: {config_path} {style.dim(f'({kind})')}",
        "    Accounts:",
    ]
    scope = doc.get("scope") if isinstance(doc.get("scope"), dict) else {}
    for key in keys:
        entry = scope.get(key) if isinstance(scope.get(key), dict) else {}
        folders = entry.get("mailbox_list")
        if isinstance(folders, list) and folders:
            detail = f"INBOX + {len(folders)} folder(s)"
        else:
            detail = "INBOX only"
        lines.append(
            f"      {style.bullet} {key}  {style.dim(f'{style.arrow} {detail}')}"
        )
    changed_opts: list[tuple[str, Any]] = []
    for key, _ in advanced_keys:
        value = _lookup(doc, key)
        if value is _MISSING:
            continue
        previous = _lookup(before, key)
        if previous is _MISSING or previous != value:
            changed_opts.append((key, value))
    if changed_opts:
        lines.append("    Options:")
        for key, val in changed_opts:
            lines.append(f"      {style.bullet} {key} = {val}")
    return "\n".join(lines) + "\n"


def render_preview(preview_text: str, is_update: bool, style: TerminalStyle) -> str:
    """Render the labeled TOML preview or unified diff."""
    title = "Changes to config.toml:" if is_update else "Preview of config.toml:"
    lines = [f"\n  {style.bold(title)}"]
    for line in preview_text.rstrip("\n").splitlines():
        if is_update and line.startswith("+") and not line.startswith("+++"):
            styled = style.success(line)
        elif is_update and line.startswith("-") and not line.startswith("---"):
            styled = style.error(line)
        else:
            styled = line
        lines.append(f"    {styled}")
    return "\n".join(lines) + "\n"


def render_closing(keys: Sequence[str], style: TerminalStyle) -> str:
    """Render Step 4 (optional next steps) with copy-pasteable commands and prompts."""
    first = keys[0]
    mailboxes_cmd = f'mailquery mailboxes --text --account "{first}"'
    add_cmd = f'mailquery config add "{first}" "<folder path>"'
    folder_intro = (
        "     By default, only INBOX is enabled. Example using your first account\n"
        "     (repeat with any other configured account as needed):\n"
        if len(keys) > 1
        else "     By default, only INBOX is enabled. List and add folders with:\n"
    )
    return (
        style.step(4, 4, "Next steps:")
        + f"  {style.dim('All steps below are optional.')}\n"
        + f"\n  {style.bold('1. Add more folders')}\n"
        + folder_intro
        + f"       {style.command(mailboxes_cmd)}\n"
        + f"       {style.command(add_cmd)}\n"
        + f"\n  {style.bold('2. Connect an AI agent via MCP')}\n"
        + f"     {style.dim('CLI instructions:')}\n"
        + f"       {style.command('mailquery mcp install')}\n\n"
        + style.prompt_block(mcp_install_prompt(), indent="     ", width=62)
        + f"\n  {style.bold('3. Install the agent skill')}\n"
        + f"     {style.dim('CLI instructions:')}\n"
        + f"       {style.command('mailquery skill install')}\n\n"
        + style.prompt_block(skill_install_prompt(), indent="     ", width=62)
    )
