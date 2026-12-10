"""DOC-32: consumer documents, helps, scripts and the alpha version stay aligned.

Requisitos: RF-108..RF-111, AC-178.
"""

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import mailquery
from mailquery import cli

ROOT = Path(__file__).resolve().parent.parent
README_EN = ROOT / "README.md"
README_ES = ROOT / "README.es.md"
SKILL_REPO = ROOT / "skills" / "mailquery" / "SKILL.md"
SKILL_EMBEDDED = ROOT / "src" / "mailquery" / "data" / "SKILL.md"
CONFIG_REPO = ROOT / "docs" / "config.example.toml"
CONFIG_EMBEDDED = ROOT / "src" / "mailquery" / "data" / "config.example.toml"
INTERFACES = ROOT / "docs" / "INTERFACES.md"
RECIPES = tuple(sorted((ROOT / "docs" / "recipes").glob("*.md")))
THREAT_MODEL = ROOT / "docs" / "security" / "threat-model.md"
INSTALL_SCRIPTS = (ROOT / "scripts" / "install.sh", ROOT / "scripts" / "install.ps1")

#: Former first-level section names the consumer documents must not use.
LEGACY_SECTIONS = ("[search]", "[new]", "[attachments]", "[content]", "[logging]", "[lock]")
#: Former dotted keys, matched only when they are not part of a `commands.*` path.
LEGACY_KEYS = re.compile(
    r"(?<![\w.])(search|new|content|logging|lock|attachments)\.(max_age|max_scan|"
    r"allow_include_mailbox|default_limit|lookback|enabled|timeout_seconds|"
    r"url_display|json|max_size_mb|retries|level)\b"
)
#: Retired sentences and limits.
OBSOLETE_PHRASES = (
    "pass --until",
    "at most 50 groups",
    "50 grupos",
    "50-group",
    "sin valor por defecto ni clave en config.toml",
    "primer segundo de la página",
    "retrocede hasta antes de ese segundo",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _help(argv: list[str]) -> str:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            cli.main(argv)
        except SystemExit:
            pass
    return _flat(stdout.getvalue() + " " + stderr.getvalue())


def _sections(text: str) -> set[str]:
    roots = set()
    for line in text.splitlines():
        match = re.match(r"^\s*#?\s*\[([^\]]+)\]", line)
        if match:
            roots.add(match.group(1).split(".", 1)[0].strip('"'))
    return roots


class DocsPaginationConfigTests(unittest.TestCase):
    """DOC-32: synchronized documents, current limits and the alpha version."""

    def test_doc_32_01_skill_copies_document_pagination_and_limits(self) -> None:
        """DOC-32.01: both skill copies are identical and document cursors, limits and roots."""
        self.assertEqual(SKILL_REPO.read_bytes(), SKILL_EMBEDDED.read_bytes())
        flat = _flat(_read(SKILL_REPO))
        for needle in (
            "--cursor",
            "next_cursor",
            "--raw-cursor",
            "500",
            "200",
            "100 groups",
            "40000",
            "--max-bytes 32768",
            "[scope]",
            "[commands]",
            "[runtime]",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)

    def test_doc_32_02_config_example_is_synchronized_and_uses_three_roots(self) -> None:
        """DOC-32.02: both config.example.toml copies are identical and use only three roots."""
        self.assertEqual(CONFIG_REPO.read_bytes(), CONFIG_EMBEDDED.read_bytes())
        text = _read(CONFIG_REPO)
        self.assertTrue(_sections(text) <= {"scope", "commands", "runtime"}, _sections(text))
        self.assertIn("# [commands.mcp]", text)
        self.assertRegex(text, r"(?m)^# max_bytes = 40000\b")

    def test_doc_32_03_readmes_document_pagination_limits_and_roots(self) -> None:
        """DOC-32.03: both READMEs document cursors, limits, the MCP cap, roots and config paths."""
        shared = ("--cursor", "next_cursor", "--raw-cursor", "commands.mcp.max_bytes",
                  "[scope]", "[commands]", "[runtime]", "mailquery config set commands.")
        per_language = {
            README_EN: ("500", "200", "100 groups"),
            README_ES: ("500", "200", "100 grupos"),
        }
        for path, extra in per_language.items():
            flat = _flat(_read(path))
            with self.subTest(document=path.name):
                for needle in shared + extra:
                    self.assertIn(needle, flat, f"{path.name} lacks {needle!r}")

    def test_doc_32_04_no_obsolete_texts_remain(self) -> None:
        """DOC-32.04: no consumer document keeps the retired section names, keys or limits."""
        documents = [README_EN, README_ES, SKILL_REPO, INTERFACES, THREAT_MODEL, *RECIPES,
                     *INSTALL_SCRIPTS]
        for path in documents:
            text = _read(path)
            with self.subTest(document=path.name):
                for token in LEGACY_SECTIONS:
                    self.assertNotIn(token, text, f"{path.name} keeps {token}")
                match = LEGACY_KEYS.search(text)
                self.assertIsNone(match, f"{path.name} keeps {match.group(0) if match else ''}")
                flat = _flat(text)
                for phrase in OBSOLETE_PHRASES:
                    self.assertNotIn(phrase, flat, f"{path.name} keeps {phrase!r}")

    def test_doc_32_05_help_texts_reflect_the_new_contract(self) -> None:
        """DOC-32.05: root, search, mcp, mcp serve, init and config helps carry the new contract."""
        expected = {
            ("--help",): ("[runtime.logging]", "[runtime.lock]"),
            ("search", "--help"): (
                "--cursor", "--raw-cursor", "at most 100 groups", "200", "500",
                "[commands.search].max_age", "[commands].url_display",
            ),
            ("mcp", "--help"): (
                "commands.mcp.max_bytes = 40000", "raw_cursor", "next_cursor",
            ),
            ("mcp", "serve", "--help"): (
                "commands.mcp.max_bytes = 40000", "raw_cursor", "next_cursor",
            ),
            ("init", "--help"): (
                "commands.search.max_age", "commands.attachments.enabled",
                "commands.url_display",
            ),
            ("config", "--help"): ("[commands]", "[runtime]", "commands.mcp.max_bytes"),
        }
        for argv, needles in expected.items():
            text = _help(list(argv))
            for needle in needles:
                with self.subTest(argv=argv, needle=needle):
                    self.assertIn(needle, text)

    def test_doc_32_06_version_is_the_new_alpha_and_docs_do_not_repeat_it(self) -> None:
        """DOC-32.06: __version__ is 3.0.0a8, visible on the version line, over MCP and in doctor."""
        self.assertEqual(mailquery.__version__, "3.0.0a8")
        version = _help(["--version"])
        self.assertIn("mailquery 3.0.0a8", version)
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                **os.environ,
                "HOME": tmp,
                "USERPROFILE": tmp,
                "PYTHONPATH": str(ROOT / "src"),
            }
            initialize = json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
            ) + "\n"
            completed = subprocess.run(
                [sys.executable, "-m", "mailquery", "mcp", "serve"],
                input=initialize,
                capture_output=True,
                text=True,
                env=env,
                timeout=60,
                check=False,
            )
            doctors = [
                subprocess.run(
                    [sys.executable, "-m", "mailquery", "doctor", "--json", *extra],
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=60,
                    check=False,
                )
                for extra in ((), ("--failures",))
            ]
        reply = json.loads(completed.stdout.splitlines()[0])
        self.assertEqual(reply["result"]["serverInfo"]["version"], "3.0.0a8")
        for result in doctors:
            payload = json.loads(result.stdout)
            self.assertEqual(payload["version"], "3.0.0a8")
        for path in (README_EN, README_ES, SKILL_REPO, INTERFACES):
            self.assertNotIn("3.0.0a8", _read(path), path.name)
        for path in sorted((ROOT / "docs" / "prd").glob("*.md")):
            self.assertNotIn("3.0.0a8", _read(path), path.name)

    def test_doc_32_07_search_examples_include_since_and_parse(self) -> None:
        """DOC-32.07: every README and skill `mailquery search` example passes --since."""
        documents = (README_EN, README_ES, SKILL_REPO)
        invocation = re.compile(r"mailquery search ")
        for path in documents:
            text = _read(path)
            for match in invocation.finditer(text):
                rest = text[match.end():].split("\n", 1)[0]
                command = rest.split("`", 1)[0] if "`" in rest else rest
                tokens = shlex.split(command, comments=True)
                with self.subTest(document=path.name, example=command.strip()):
                    self.assertTrue(
                        any(token == "--since" or token.startswith("--since=") for token in tokens)
                    )
                    if "--since" in tokens:
                        index = tokens.index("--since")
                        self.assertLess(index + 1, len(tokens))
                        self.assertFalse(tokens[index + 1].startswith("--"))

    def test_doc_32_08_install_scripts_are_syntactically_valid(self) -> None:
        """DOC-32.08: sh -n accepts scripts/install.sh and shellcheck reports no error."""
        completed = subprocess.run(
            ["sh", "-n", str(ROOT / "scripts" / "install.sh")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        shellcheck = shutil.which("shellcheck")
        if shellcheck:
            result = subprocess.run(
                [shellcheck, "-S", "error", str(ROOT / "scripts" / "install.sh")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_doc_32_09_attachment_help_names_configuration_keys(self) -> None:
        """DOC-32.09: `attachment --help` names the keys that gate and bound the command."""
        text = _help(["attachment", "--help"])
        for needle in ("[commands.attachments].enabled", "[commands.attachments]"):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
