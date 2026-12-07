"""DOC-30 (AC-151): packaging and harness documentation for the install commands."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()