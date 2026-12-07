"""DOC-30, DOC-31 and UT-MCP-26: packaging, harness and operator documentation."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import mailquery
from mailquery import cli as cli_mod
from mailquery import mcp_server
from mailquery.errors import MailqueryError

ROOT = Path(__file__).resolve().parents[1]
README_EN = ROOT / "README.md"
README_ES = ROOT / "README.es.md"
SKILL_FILE = ROOT / "skills" / "mailquery" / "SKILL.md"
SKILLS_README = ROOT / "skills" / "README.md"
INTERFACES = ROOT / "docs" / "INTERFACES.md"

FORBIDDEN_TERMS = (
    re.compile(r"seven commands", re.IGNORECASE),
    re.compile(r"siete comandos", re.IGNORECASE),
    re.compile(r"\bpreflight\b", re.IGNORECASE),
    re.compile(r"standard library\s+only", re.IGNORECASE),
    re.compile(r"solo biblioteca\s+estándar", re.IGNORECASE),
)

CONFIG_RULE = re.compile(
    r"(?i)(?:never|do not|nunca|no)\b[^\n]{0,80}config\.toml"
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class PackagingDocsTest(unittest.TestCase):
    """DOC-30: the consumer documents describe PyPI, MCP and skill installation."""

    def test_doc_30_01_readmes_document_pypi_mcp_skill_and_deprecated_scripts(self) -> None:
        """DOC-30.01 (AC-151): both READMEs document PyPI, mcp install, skill install and deprecated scripts."""
        shared = (
            "pipx install mailquery",
            "uv tool install mailquery",
            "pipx install .",
            "mailquery mcp install",
            "mailquery skill install",
            "mailquery skill install --print",
            "scripts/install.*",
            "skills/install.*",
        )
        for name, text, deprecated in (
            ("README.md", _read(README_EN), "deprecated"),
            ("README.es.md", _read(README_ES), "deprecados"),
        ):
            with self.subTest(document=name):
                for needle in shared:
                    self.assertIn(needle, text, f"{name} lacks {needle!r}")
                self.assertIn(deprecated, text, f"{name} does not mark the scripts deprecated")

    def test_doc_30_02_skill_documents_install_commands_and_the_config_rule(self) -> None:
        """DOC-30.02 (AC-151): the skill and skills/README document both install commands and the config rule."""
        for name, text in (
            ("skills/mailquery/SKILL.md", _read(SKILL_FILE)),
            ("skills/README.md", _read(SKILLS_README)),
        ):
            with self.subTest(document=name):
                self.assertIn("mailquery mcp install", text)
                self.assertIn("mailquery skill install", text)
                self.assertIn("~/.mailquery/config.toml", text)
                self.assertIsNotNone(
                    CONFIG_RULE.search(text),
                    f"{name} lacks the rule against modifying config.toml",
                )

    def test_doc_30_03_interfaces_documents_install_commands_and_non_json_outputs(self) -> None:
        """DOC-30.03 (AC-151): INTERFACES documents both install commands and the non-JSON exceptions."""
        text = _read(INTERFACES)
        for needle in (
            "mcp install",
            "skill install",
            "--json",
            "--print",
            "no-JSON",
            "excepciones no-JSON",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_doc_30_04_no_forbidden_or_retired_command_count(self) -> None:
        """DOC-30.04: consumer documents carry no forbidden terms or retired command count."""
        for name, path in (
            ("README.md", README_EN),
            ("README.es.md", README_ES),
            ("skills/mailquery/SKILL.md", SKILL_FILE),
            ("skills/README.md", SKILLS_README),
            ("docs/INTERFACES.md", INTERFACES),
        ):
            text = _read(path)
            for pattern in FORBIDDEN_TERMS:
                with self.subTest(document=name, pattern=pattern.pattern):
                    match = pattern.search(text)
                    self.assertIsNone(match, match.group(0) if match else "")


def _run_cli(*argv: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ)
        env.update(
            {
                "HOME": home,
                "USERPROFILE": home,
                "PYTHONPATH": str(ROOT / "src"),
            }
        )
        return subprocess.run(
            [sys.executable, "-m", "mailquery", *argv],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )


class OperatorDocsTest(unittest.TestCase):
    """DOC-31 (AC-161): the consumer documents cover init, config and mailboxes --text."""

    def test_doc_31_01_readmes_document_init_config_and_mailboxes_text(self) -> None:
        """DOC-31.01 (AC-161): both READMEs document init, config and mailboxes --text/--account."""
        needles = (
            "mailquery init",
            "mailquery config",
            "mailquery mailboxes --text",
            "--account",
        )
        for name, text in (
            ("README.md", _read(README_EN)),
            ("README.es.md", _read(README_ES)),
        ):
            with self.subTest(document=name):
                for needle in needles:
                    self.assertIn(needle, text, f"{name} lacks {needle!r}")

    def test_doc_31_02_skill_and_interfaces_document_operator_commands(self) -> None:
        """DOC-31.02 (AC-161): SKILL and INTERFACES document init/config; SKILL forbids writes."""
        needles = (
            "mailquery init",
            "mailquery config",
            "mailquery mailboxes --text",
            "--account",
        )
        for name, text in (
            ("skills/mailquery/SKILL.md", _read(SKILL_FILE)),
            ("docs/INTERFACES.md", _read(INTERFACES)),
        ):
            with self.subTest(document=name):
                for needle in needles:
                    self.assertIn(needle, text, f"{name} lacks {needle!r}")
        skill = _read(SKILL_FILE).lower()
        for phrase in (
            "never run `mailquery init`",
            "`set`, `add`, `remove`",
            "never modify `~/.mailquery/config.toml`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, skill)

    def test_doc_31_03_version_is_the_current_alpha_and_cli_reports_it(self) -> None:
        """DOC-31.03 (AC-161): __version__ is the current alpha and --version reports it."""
        version = mailquery.__version__
        self.assertRegex(version, r"^3\.0\.0a\d+$")
        self.assertGreaterEqual(int(version.rsplit("a", 1)[1]), 7)
        result = _run_cli("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            result.stdout.startswith(f"mailquery {version} "),
            result.stdout,
        )


class McpOperatorBoundaryTest(unittest.TestCase):
    """UT-MCP-26 (AC-161, RF-105, RF-106): init/config stay outside the MCP tools."""

    def test_ut_mcp_26_01_tools_list_exposes_only_the_six_read_tools(self) -> None:
        """UT-MCP-26.01 (AC-161): tools/list exposes the six read tools and no text parameter."""
        definitions = mcp_server.tool_definitions(cli_mod.build_parser())
        names = [tool["name"] for tool in definitions]
        self.assertEqual(
            names,
            ["search", "new", "show", "attachment", "mailboxes", "doctor"],
        )
        for forbidden in ("init", "config", "skill", "mcp", "mcp install"):
            with self.subTest(tool=forbidden):
                self.assertNotIn(forbidden, names)
        mailboxes = next(tool for tool in definitions if tool["name"] == "mailboxes")
        self.assertNotIn("text", mailboxes["inputSchema"]["properties"])

    def test_ut_mcp_26_02_build_argv_rejects_operator_commands(self) -> None:
        """UT-MCP-26.02 (AC-161): build_argv rejects init and config with E_USAGE (exit 2)."""
        for tool in ("init", "config"):
            with self.subTest(tool=tool):
                with self.assertRaises(MailqueryError) as raised:
                    mcp_server.build_argv(tool, {})
                self.assertEqual(raised.exception.code, "E_USAGE")
                self.assertEqual(raised.exception.exit_code, 2)


if __name__ == "__main__":
    unittest.main()