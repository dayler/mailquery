"""Tests for the read-only ``mcp install`` and ``skill install`` commands.

The commands print instructions, metadata or the raw skill document and never
write to disk, take the run lock, read the configuration or open a mail
backend.
"""

from __future__ import annotations

import io
import json
import shutil
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from mailquery import __version__
from mailquery import cli as cli_mod
from mailquery.harness_install import (
    mcp_install_prompt,
    mcp_install_text,
    skill_install_prompt,
    skill_install_text,
)
from mailquery.mcp_server import TOOL_NAMES, tool_definitions

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SKILL_FILE = _REPO_ROOT / "skills" / "mailquery" / "SKILL.md"

_HEAVY_RULE = "\u2550" * 64
_LIGHT_RULE = "\u2500" * 64
_PROMPT_RULE = (
    "\u2500" * 3 + " Prompt (copy & paste into your AI agent) " + "\u2500" * 19
)

_MCP_EXPECTED_TEXT = (
    "mailquery MCP server \u2014 installation instructions\n"
    f"{_HEAVY_RULE}\n"
    "mailquery does not edit third-party client configs; use the prompt below.\n"
    "\n"
    f"{_PROMPT_RULE}\n"
    "Register the `mailquery` stdio MCP server in your user-level MCP configuration\n"
    "using the JSON specification returned by `mailquery mcp install --json`.\n"
    "Do not modify ~/.mailquery/config.toml.\n"
    f"{_LIGHT_RULE}\n"
    "\n"
    "Machine-readable specification and client examples:\n"
    "  mailquery mcp install --json\n"
)

_SKILL_EXPECTED_TEXT = (
    "mailquery skill \u2014 installation instructions\n"
    f"{_HEAVY_RULE}\n"
    "mailquery does not edit third-party client configs; use the prompt below.\n"
    "\n"
    f"{_PROMPT_RULE}\n"
    "Run `mailquery skill install --print` and save its output as the `mailquery`\n"
    "skill (`mailquery/SKILL.md`) in your user-level skills directory. Do not modify\n"
    "~/.mailquery/config.toml.\n"
    f"{_LIGHT_RULE}\n"
    "\n"
    "Structured metadata or raw SKILL.md:\n"
    "  mailquery skill install --json\n"
    "  mailquery skill install --print\n"
)


class _HarnessInstallTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = Path(self.tmp) / "home"

    def run_cli(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli_mod.main(argv, home=self.home)
        return code, stdout.getvalue(), stderr.getvalue()

    def json_object(self, stdout: str) -> dict:
        self.assertTrue(stdout.endswith("}\n"), f"expected one JSON object: {stdout!r}")
        payload = json.loads(stdout)
        self.assertEqual(
            stdout,
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            "JSON object must use the standard 2-space formatting",
        )
        return payload

    def assert_human_readable(self, stdout: str) -> None:
        self.assertFalse(stdout.lstrip().startswith("{"), "expected plain text")
        self.assertNotIn("\x1b[", stdout, "help must not use ANSI colors")
        for line in stdout.splitlines():
            self.assertLessEqual(len(line), 100, f"line is too long: {line!r}")


class McpInstallTests(_HarnessInstallTestCase):
    """UT-CLI-23 (AC-147, RF-102): ``mailquery mcp install``."""

    def test_ut_cli_23_01_mcp_install_default_text(self) -> None:
        """UT-CLI-23.01: default text is exact and nothing is written."""
        code, stdout, stderr = self.run_cli(["mcp", "install"])
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(stdout, _MCP_EXPECTED_TEXT)
        self.assertEqual(stdout, mcp_install_text())
        self.assertIn(mcp_install_prompt(), stdout)
        self.assertFalse(self.home.exists())
        self.assertEqual(sorted(Path(self.tmp).iterdir()), [])

    def test_ut_cli_23_02_mcp_install_json_and_compact(self) -> None:
        """UT-CLI-23.02: JSON payload, compact form and the unresolved-command edge."""
        code, stdout, stderr = self.run_cli(["mcp", "install", "--json"])
        self.assertEqual((code, stderr), (0, ""))
        payload = self.json_object(stdout)
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["command"], "mcp install")
        self.assertEqual(
            payload["server"],
            {
                "name": "mailquery",
                "transport": "stdio",
                "command": "mailquery",
                "resolved_command": shutil.which("mailquery"),
                "args": ["mcp", "serve"],
            },
        )
        self.assertEqual(
            payload["mcp_servers"],
            {"mailquery": {"command": "mailquery", "args": ["mcp", "serve"]}},
        )
        self.assertEqual(
            payload["examples"]["claude_code"],
            "claude mcp add --scope user mailquery -- mailquery mcp serve",
        )
        self.assertIn("generic_json", payload["examples"])
        self.assertTrue(payload["notes"])
        self.assertFalse(self.home.exists())

        compact_code, compact_stdout, _ = self.run_cli(
            ["--compact", "mcp", "install", "--json"]
        )
        self.assertEqual(compact_code, 0)
        self.assertTrue(compact_stdout.endswith("\n"))
        self.assertEqual(compact_stdout.count("\n"), 1)
        self.assertEqual(json.loads(compact_stdout), payload)

        with mock.patch(
            "mailquery.harness_install.shutil.which", return_value=None
        ):
            code, stdout, _ = self.run_cli(["mcp", "install", "--json"])
        self.assertEqual(code, 0)
        self.assertIsNone(json.loads(stdout)["server"]["resolved_command"])

    def test_ut_cli_23_03_mcp_install_missing_home(self) -> None:
        """UT-CLI-23.03: a missing home is neither created nor touched."""
        self.assertFalse(self.home.exists())
        code, stdout, stderr = self.run_cli(["mcp", "install"])
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("installation instructions", stdout)
        self.assertFalse(self.home.exists())


class SkillInstallTests(_HarnessInstallTestCase):
    """UT-CLI-23 (AC-148, AC-149, RF-103): ``mailquery skill install``."""

    def test_ut_cli_23_04_skill_install_default_text(self) -> None:
        """UT-CLI-23.04: default text is exact, names --print and writes nothing."""
        code, stdout, stderr = self.run_cli(["skill", "install"])
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(stdout, _SKILL_EXPECTED_TEXT)
        self.assertEqual(stdout, skill_install_text())
        self.assertIn(skill_install_prompt(), stdout)
        self.assertIn("mailquery skill install --print", stdout)
        self.assertFalse(self.home.exists())
        self.assertEqual(sorted(Path(self.tmp).iterdir()), [])

    def test_ut_cli_23_05_skill_install_json_and_compact(self) -> None:
        """UT-CLI-23.05: JSON metadata and its compact form."""
        code, stdout, stderr = self.run_cli(["skill", "install", "--json"])
        self.assertEqual((code, stderr), (0, ""))
        payload = self.json_object(stdout)
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["command"], "skill install")
        self.assertEqual(payload["skill"]["name"], "mailquery")
        self.assertEqual(payload["skill"]["version"], __version__)
        self.assertEqual(payload["skill"]["filename"], "SKILL.md")
        self.assertTrue(payload["skill"]["source_path"])
        self.assertEqual(
            payload["skill"]["print_command"], "mailquery skill install --print"
        )
        self.assertTrue(payload["common_targets"])
        self.assertTrue(payload["notes"])
        self.assertFalse(self.home.exists())

        compact_code, compact_stdout, _ = self.run_cli(
            ["--compact", "skill", "install", "--json"]
        )
        self.assertEqual(compact_code, 0)
        self.assertEqual(compact_stdout.count("\n"), 1)
        self.assertEqual(json.loads(compact_stdout), payload)

    def test_ut_cli_23_06_skill_install_print_is_the_raw_document(self) -> None:
        """UT-CLI-23.06: --print writes the embedded SKILL.md byte for byte."""
        code, stdout, stderr = self.run_cli(["skill", "install", "--print"])
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(stdout.encode("utf-8"), _SKILL_FILE.read_bytes())
        self.assertFalse(stdout.startswith("mailquery skill"))
        self.assertFalse(self.home.exists())

    def test_ut_cli_23_07_skill_install_json_and_print_conflict(self) -> None:
        """UT-CLI-23.07: --json and --print together fail with E_USAGE."""
        code, stdout, stderr = self.run_cli(
            ["skill", "install", "--json", "--print"]
        )
        self.assertEqual(code, 2)
        payload = self.json_object(stdout)
        self.assertFalse(payload["ok"])
        self.assertEqual((payload["command"], payload["code"]), ("skill", "E_USAGE"))
        self.assertEqual(payload["errors"], ["core [E_USAGE]: --json and --print are mutually exclusive"])
        self.assertIn("E_USAGE", stderr)
        self.assertFalse(self.home.exists())


class HelpAndMcpSurfaceTests(_HarnessInstallTestCase):
    """UT-MCP-24 (AC-150): helps follow the format and serve keeps six tools."""

    def test_ut_mcp_24_01_install_helps(self) -> None:
        """UT-MCP-24.01: the four helps are plain, sectioned and narrow."""
        for command in ("mcp", "mcp install", "skill", "skill install"):
            with self.subTest(command=command):
                code, stdout, stderr = self.run_cli(
                    [*command.split(), "--help"]
                )
                self.assertEqual((code, stderr), (0, ""))
                for section in ("Options:", "Examples:", "Notes:"):
                    self.assertIn(section, stdout)
                self.assert_human_readable(stdout)
        self.assertFalse(self.home.exists())

    def test_ut_mcp_24_02_serve_exposes_six_tools(self) -> None:
        """UT-MCP-24.02: tools/list keeps the six read tools and no install entry."""
        definitions = tool_definitions(cli_mod.build_parser())
        names = tuple(tool["name"] for tool in definitions)
        self.assertEqual(names, TOOL_NAMES)
        self.assertEqual(
            names, ("search", "new", "show", "attachment", "mailboxes", "doctor")
        )
        self.assertNotIn("mcp install", names)
        self.assertNotIn("skill install", names)

    def test_ut_mcp_24_03_mcp_install_help_compact_example_runs(self) -> None:
        """UT-MCP-24.03: mcp install --help uses global --compact before subcommand."""
        _, help_out, _ = self.run_cli(["mcp", "install", "--help"])
        self.assertNotIn("mcp install --json --compact", help_out)
        self.assertIn("--compact mcp install --json", help_out)
        code, stdout, stderr = self.run_cli(["--compact", "mcp", "install", "--json"])
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(stdout.count("\n"), 1)
        self.assertTrue(json.loads(stdout)["ok"])


if __name__ == "__main__":
    unittest.main()