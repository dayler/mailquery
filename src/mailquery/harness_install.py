"""Read-only installation instructions for MCP clients and agent skills.

The functions here build the human text, the portable prompt and the JSON
payloads that describe how to register the MCP server and how to install the
skill. Nothing in this module writes files, reads the configuration or opens a
mail backend.
"""

from __future__ import annotations

import shutil
import sys

from mailquery import __version__
from mailquery.cli_help import (
    _MCP_INSTALL_EPILOG,
    _SKILL_EPILOG,
    _SKILL_INSTALL_EPILOG,
)
from mailquery.cli_style import TerminalStyle
from mailquery.errors import MailqueryError
from mailquery.output import write_json
from mailquery.resources import read_skill_markdown, skill_resource_path

_MCP_PROMPT = """\
Register the `mailquery` stdio MCP server in your user-level MCP configuration
using the JSON specification returned by `mailquery mcp install --json`.
Do not modify ~/.mailquery/config.toml.
"""

_SKILL_PROMPT = """\
Run `mailquery skill install --print` and save its output as the `mailquery`
skill (`mailquery/SKILL.md`) in your user-level skills directory. Do not modify
~/.mailquery/config.toml.
"""

def mcp_install_prompt() -> str:
    """Return the portable prompt that registers the MCP server in a harness."""
    return _MCP_PROMPT


def skill_install_prompt() -> str:
    """Return the portable prompt that installs the skill in a harness."""
    return _SKILL_PROMPT


def mcp_install_text(*, style: TerminalStyle | None = None) -> str:
    """Return the human instructions printed by ``mcp install`` without ``--json``."""
    fmt = style or TerminalStyle(color=False, unicode=True)
    dash = "\u2014" if fmt.unicode else "-"
    note = "mailquery does not edit third-party client configs; use the prompt below."
    return (
        fmt.banner(f"mailquery MCP server {dash} installation instructions")
        + f"{fmt.dim(note)}\n\n"
        + fmt.prompt_block(_MCP_PROMPT)
        + "\n"
        + f"{fmt.dim('Machine-readable specification and client examples:')}\n"
        + f"  {fmt.command('mailquery mcp install --json')}\n"
    )


def skill_install_text(*, style: TerminalStyle | None = None) -> str:
    """Return the human instructions printed by ``skill install`` without flags."""
    fmt = style or TerminalStyle(color=False, unicode=True)
    dash = "\u2014" if fmt.unicode else "-"
    note = "mailquery does not edit third-party client configs; use the prompt below."
    return (
        fmt.banner(f"mailquery skill {dash} installation instructions")
        + f"{fmt.dim(note)}\n\n"
        + fmt.prompt_block(_SKILL_PROMPT)
        + "\n"
        + f"{fmt.dim('Structured metadata or raw SKILL.md:')}\n"
        + f"  {fmt.command('mailquery skill install --json')}\n"
        + f"  {fmt.command('mailquery skill install --print')}\n"
    )


def mcp_install_payload() -> dict:
    """Return the JSON specification of the MCP server registration."""
    server = {
        "name": "mailquery",
        "transport": "stdio",
        "command": "mailquery",
        "resolved_command": shutil.which("mailquery"),
        "args": ["mcp", "serve"],
    }
    entry = {"command": "mailquery", "args": ["mcp", "serve"]}
    return {
        "ok": True,
        "command": "mcp install",
        "server": server,
        "mcp_servers": {"mailquery": dict(entry)},
        "examples": {
            "claude_code": (
                "claude mcp add --scope user mailquery -- mailquery mcp serve"
            ),
            "generic_json": {"mcpServers": {"mailquery": dict(entry)}},
        },
        "notes": [
            "mailquery never edits third-party client configuration files.",
            "The server is launched on demand and reads JSON-RPC from stdin; "
            "close stdin to stop it.",
            "On macOS the Full Disk Access permission belongs to the app that "
            "launches the server.",
        ],
    }


def skill_install_payload() -> dict:
    """Return the JSON metadata of the embedded skill."""
    return {
        "ok": True,
        "command": "skill install",
        "skill": {
            "name": "mailquery",
            "version": __version__,
            "filename": "SKILL.md",
            "source_path": skill_resource_path(),
            "print_command": "mailquery skill install --print",
        },
        "common_targets": [
            "~/.claude/skills/mailquery/SKILL.md",
            "~/.codex/skills/mailquery/SKILL.md",
            "~/.agents/skills/mailquery/SKILL.md",
        ],
        "notes": [
            "mailquery never edits third-party skill directories or "
            "configuration files.",
            "The skill is read-only and is not exposed as a tool of "
            "`mailquery mcp serve`.",
        ],
    }


def run_mcp_install(args, *, compact: bool) -> int:
    """Print the MCP registration instructions and return the exit code."""
    if bool(getattr(args, "json", False)):
        write_json(mcp_install_payload(), compact=compact)
    else:
        style = TerminalStyle.for_stream(sys.stdout)
        sys.stdout.write(mcp_install_text(style=style))
        sys.stdout.flush()
    return 0


def run_skill_install(args, *, compact: bool) -> int:
    """Print the skill instructions, metadata or raw document and return the code."""
    json_output = bool(getattr(args, "json", False))
    print_raw = bool(getattr(args, "print_skill", False))
    if json_output and print_raw:
        raise MailqueryError(
            "E_USAGE",
            "--json and --print are mutually exclusive",
            'run "mailquery skill install --help" to see the available options',
        )
    if print_raw:
        sys.stdout.write(read_skill_markdown())
        sys.stdout.flush()
        return 0
    if json_output:
        write_json(skill_install_payload(), compact=compact)
    else:
        style = TerminalStyle.for_stream(sys.stdout)
        sys.stdout.write(skill_install_text(style=style))
        sys.stdout.flush()
    return 0


def register_mcp_install_and_skill_parsers(
    mcp_subparsers,
    subparsers,
    help_formatter,
    style_parser,
) -> None:
    """Register ``mcp install``, ``skill`` and ``skill install`` in the parser tree."""
    install_parser = mcp_subparsers.add_parser(
        "install",
        help="print instructions and JSON metadata to register the MCP server",
        description="Print instructions and the JSON specification to register the\n"
        "read commands as MCP tools in any harness; no files are written.",
        epilog=_MCP_INSTALL_EPILOG,
        formatter_class=help_formatter,
    )
    install_parser.set_defaults(command="mcp", mcp_command="install")
    style_parser(install_parser, root=False)
    install_parser.add_argument(
        "--json",
        action="store_true",
        help="print the machine-readable specification instead of the instructions",
    )

    skill_parser = subparsers.add_parser(
        "skill",
        help="print instructions to install the mailquery skill (install)",
        description="Print instructions to install the mailquery skill in any harness.",
        epilog=_SKILL_EPILOG,
        formatter_class=help_formatter,
    )
    skill_parser.set_defaults(command="skill")
    style_parser(skill_parser, root=False)
    skill_subparsers = skill_parser.add_subparsers(
        dest="skill_command", metavar="<subcommand>", required=True
    )
    skill_install_parser = skill_subparsers.add_parser(
        "install",
        help="print instructions, JSON metadata or the raw SKILL.md",
        description="Print instructions and metadata to install the mailquery\n"
        "skill, or the raw embedded SKILL.md with --print; no files are written.",
        epilog=_SKILL_INSTALL_EPILOG,
        formatter_class=help_formatter,
    )
    skill_install_parser.set_defaults(command="skill", skill_command="install")
    style_parser(skill_install_parser, root=False)
    skill_install_parser.add_argument(
        "--json",
        action="store_true",
        help="print the machine-readable metadata instead of the instructions",
    )
    skill_install_parser.add_argument(
        "--print",
        action="store_true",
        dest="print_skill",
        help="print the embedded SKILL.md exactly as stored",
    )