"""DOC-29 (AC-145): the consumer documents describe ``W_COSTLY_SCAN`` and the
grouped warning format."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = "skills/mailquery/SKILL.md"


def _read(name: str) -> str:
    """Text of a repository document."""
    return (ROOT / name).read_text(encoding="utf-8")


def _flat(text: str) -> str:
    """Text with every run of whitespace collapsed to one space."""
    return " ".join(text.split())


class WarningsDocumentationTests(unittest.TestCase):
    """DOC-29: ``W_COSTLY_SCAN`` and the grouped warning format in the documents."""

    READMES = ("README.md", "README.es.md")

    #: Facts both READMEs state in their own language.
    SHARED = (
        "`W_COSTLY_SCAN`",
        "`scan.mode`",
        '"text"',
        "**150**",
        "**3000 ms**",
        "--group-by",
        "--count",
        "--max-bytes",
        "W_CODE (<N>):",
        "`W_ATTACHMENT_ACTIVE_CONTENT`",
        "`W_STORE_EXCLUDED`",
        "`sanitized_name`",
    )

    #: Facts and wording that only the English README carries.
    ENGLISH = (
        "there is no configuration key",
        "no cooldown",
        "reads or writes no state in `~/.mailquery`",
        "W_RESULTS_TRUNCATED",
        "filter these results or use show UID instead of rescanning",
        "collapses into a single line",
        "at least **150**",
        "at least **3000 ms**",
    )

    #: Facts and wording that only the Spanish README carries.
    SPANISH = (
        "no hay clave de configuración",
        "no hay cooldown",
        "no lee ni escribe estado en `~/.mailquery`",
        "W_RESULTS_TRUNCATED",
        "filter these results or use show UID instead of rescanning",
        "se colapsa en una sola línea",
        "al menos **150**",
        "al menos **3000 ms**",
    )

    #: Claims that every repeated message still emits its own warning entry, or
    #: that ``--count`` emits only scope warnings.
    FORBIDDEN = (
        re.compile(r"only\s+scope\s+warnings", re.IGNORECASE),
        re.compile(r"solo\s+los\s+warnings\s+de\s+alcance", re.IGNORECASE),
        re.compile(
            r"one\s+(?:entry|warning)\s+per\s+delivered\s+attachment", re.IGNORECASE
        ),
        re.compile(r"una\s+entrada\s+por\s+(?:cada\s+)?adjunto", re.IGNORECASE),
        re.compile(
            r"each\s+message\s+always\s+(?:emits|adds|carries)\s+"
            r"(?:its\s+own\s+)?(?:separate\s+)?(?:warning|entry)",
            re.IGNORECASE,
        ),
        re.compile(
            r"cada\s+mensaje\s+siempre\s+(?:emite|añade|lleva)\s+"
            r"(?:su\s+propia\s+)?(?:entrada|warning)",
            re.IGNORECASE,
        ),
    )

    def _assert_forbidden_absent(self, name: str, text: str) -> None:
        """No obsolete per-item claim survives in ``text``."""
        flat = _flat(text)
        for pattern in self.FORBIDDEN:
            match = pattern.search(flat)
            self.assertIsNone(match, f"{name}: {match.group(0) if match else ''}")

    def test_doc_29_01_english_readme_documents_costly_scan_and_grouping(self) -> None:
        """DOC-29.01: README.md documents W_COSTLY_SCAN (thresholds 150 and
        3000 ms, plain search, --group-by and --count, no state or
        configuration) and the grouped format W_CODE (<N>): for N >= 2,
        including W_ATTACHMENT_ACTIVE_CONTENT and W_STORE_EXCLUDED, without
        claiming a separate entry per repeated message."""
        text = _read("README.md")
        flat = _flat(text)
        for needle in self.SHARED + self.ENGLISH:
            self.assertIn(needle, flat, f"README.md lacks {needle!r}")
        self._assert_forbidden_absent("README.md", text)

    def test_doc_29_02_spanish_readme_matches_the_english_one(self) -> None:
        """DOC-29.02: README.es.md documents the same content in Spanish and
        keeps parity with README.md on the warning codes and the grouped
        format."""
        english = _flat(_read("README.md"))
        spanish = _flat(_read("README.es.md"))
        for needle in self.SHARED + self.SPANISH:
            self.assertIn(needle, spanish, f"README.es.md lacks {needle!r}")
        for needle in self.ENGLISH:
            self.assertIn(needle, english, f"README.md lacks {needle!r}")
        for token in ("W_COSTLY_SCAN", "W_CODE (<N>):", "W_STORE_EXCLUDED"):
            self.assertEqual(
                english.count(token),
                spanish.count(token),
                f"README parity broken for {token!r}",
            )
        self._assert_forbidden_absent("README.es.md", _read("README.es.md"))

    def test_doc_29_03_skill_documents_costly_scan_and_grouping(self) -> None:
        """DOC-29.03: the skill documents W_COSTLY_SCAN (filter the received
        results or use show) and the grouped format W_CODE (<N>):."""
        text = _read(SKILL)
        flat = _flat(text)
        for needle in (
            "`W_COSTLY_SCAN`",
            "`scan.mode`",
            "150",
            "3000",
            "--group-by",
            "--count",
            "W_CODE (<N>):",
            "`W_ATTACHMENT_ACTIVE_CONTENT`",
            "`W_STORE_EXCLUDED`",
            "filter the results already received or use `show UID`",
        ):
            self.assertIn(needle, flat, f"{SKILL} lacks {needle!r}")
        self._assert_forbidden_absent(SKILL, text)


if __name__ == "__main__":
    unittest.main()