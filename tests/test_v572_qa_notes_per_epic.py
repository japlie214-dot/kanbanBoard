"""v5.7.2: QA.md holds House rules only; Builder and Reviewer notes live in each epic's `## QA notes`."""
import tempfile
import unittest
from pathlib import Path

import kb_qa_rules


class QaNotesPerEpicTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name)
        self._epic("demo", "core", "# Core\n\nSummary.\n\n## QA notes\n- core: keep the cache\n\n## Contracts\nshared\n")
        self._epic("demo", "other", "# Other\n\n## QA notes\n- other: unrelated pattern\n")
        self._epic("demo", "bare", "# Bare\n\nNo notes section here.\n")

    def tearDown(self):
        self.tmp.cleanup()

    def _epic(self, project, epic, text):
        d = self.board / project / epic
        d.mkdir(parents=True, exist_ok=True)
        (d / "epic.md").write_text(text, encoding="utf-8")

    def test_reads_only_the_audited_epic_notes(self):
        res = kb_qa_rules.epic_notes(self.board, "demo", "core")
        self.assertTrue(res["exists"])
        self.assertEqual(res["text"], "- core: keep the cache")
        self.assertNotIn("unrelated", res["text"])
        self.assertNotIn("shared", res["text"])  # the section ends at the next `## ` heading

    def test_other_epic_is_never_returned(self):
        res = kb_qa_rules.epic_notes(self.board, "demo", "other")
        self.assertEqual(res["text"], "- other: unrelated pattern")
        self.assertNotIn("keep the cache", res["text"])

    def test_epic_without_section_or_file_gives_empty_notes(self):
        self.assertEqual(kb_qa_rules.epic_notes(self.board, "demo", "bare")["text"], "")
        self.assertFalse(kb_qa_rules.epic_notes(self.board, "demo", "missing")["exists"])

    def test_template_is_house_rules_only(self):
        self.assertIn("# House rules", kb_qa_rules.TEMPLATE)
        self.assertNotIn("# Builder notes", kb_qa_rules.TEMPLATE)
        self.assertNotIn("# Reviewer notes", kb_qa_rules.TEMPLATE)

    def test_long_notes_are_capped(self):
        big = "- " + "x" * (kb_qa_rules.MAX_INJECT_CHARS + 500)
        self._epic("demo", "big", f"# Big\n\n## QA notes\n{big}\n")
        res = kb_qa_rules.epic_notes(self.board, "demo", "big")
        self.assertTrue(res["truncated"])
        self.assertIn("truncated", res["text"])


if __name__ == "__main__":
    unittest.main()
