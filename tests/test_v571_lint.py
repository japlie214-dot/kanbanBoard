"""epic v571 T007: the project-charter lint warning names a fix that works from the CLI, without overwriting the charter."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402
import kb_doc_hints  # noqa: E402


class VerifyWarningTests(unittest.TestCase):
    def setUp(self):
        self.board = Path(tempfile.mkdtemp(prefix="kb_v571_t007_")) / "board"
        kb.api_init("demo", "core", self.board)
        self.charter = self.board / "demo" / "project.md"

    def warnings(self):
        return kb_doc_hints.lint_docs(self.board, kb.parse_frontmatter)

    def test_warning_names_the_file_and_the_section(self):
        w = [x for x in self.warnings() if "no verify commands" in x]
        self.assertEqual(len(w), 1, w)
        self.assertIn("## Verify", w[0])
        self.assertIn("project.md", w[0])
        self.assertIn("directly", w[0], "the fix must work from the CLI, not only through MCP")

    def test_warning_does_not_point_at_an_overwrite(self):
        w = [x for x in self.warnings() if "no verify commands" in x]
        self.assertNotIn("kb.py doc", w[0])

    def test_adding_the_section_by_hand_clears_the_warning(self):
        text = self.charter.read_text(encoding="utf-8")
        self.charter.write_text(text + "\n## Verify\n```bash\npython -m pytest -q\n```\n", encoding="utf-8")
        self.assertFalse([x for x in self.warnings() if "no verify commands" in x])


if __name__ == "__main__":
    unittest.main()
