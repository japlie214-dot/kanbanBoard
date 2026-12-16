"""v5.7.1: a new ticket's Prove starts from the project's Verify commands, and a leftover scaffold line is refused."""
import tempfile
import unittest
from pathlib import Path

import kb
import kb_doc_hints


PROJECT_WITH_VERIFY = """---
project: demo
---
# Demo

## Verify
```bash
python -m pytest tests -q
```
"""


class ProveFromVerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _project(self, text):
        kb.api_init("demo", "core", self.board)
        (self.board / "demo" / "project.md").write_text(text, encoding="utf-8")

    def _prove(self, ref):
        body = (self.board / "demo" / "core" / f"{ref}.md").read_text(encoding="utf-8")
        start = body.index("## Prove")
        end = body.find("\n## ", start + 1)
        return body[start:end if end != -1 else None]

    def test_verify_block_reads_the_fenced_commands(self):
        self.assertEqual(kb_doc_hints.verify_block(PROJECT_WITH_VERIFY), "python -m pytest tests -q")
        self.assertIsNone(kb_doc_hints.verify_block("# Demo\n\nNo verify here.\n"))

    def test_new_ticket_prove_is_filled_from_verify(self):
        self._project(PROJECT_WITH_VERIFY)
        kb.api_create("demo/core/T001", "Filled", self.board)
        prove = self._prove("T001")
        self.assertIn("python -m pytest tests -q", prove)
        self.assertEqual(kb.check_required_sections((self.board / "demo" / "core" / "T001.md").read_text(encoding="utf-8"), {"Prove"}), [])

    def test_without_verify_the_scaffold_placeholder_is_still_refused(self):
        self._project("# Demo\n\nNo verify section.\n")
        kb.api_create("demo/core/T002", "Placeholder", self.board)
        body = (self.board / "demo" / "core" / "T002.md").read_text(encoding="utf-8")
        self.assertTrue(kb.check_required_sections(body, {"Prove"}))

    def test_leftover_comment_line_is_refused_even_after_the_intro_is_edited(self):
        body = (
            "## Prove\n"
            "```bash\n"
            "python -m pytest tests -q\n"
            "# the project's verify command goes here\n"
            "```\n"
            "Expected: the commands pass.\n"
        )
        problems = kb.check_required_sections("## Outcome\nSomething real here.\n\n" + body, {"Prove"})
        self.assertTrue(any(p.startswith("Prove") for p in problems), problems)

    def test_editing_prove_removes_the_whole_scaffold_block(self):
        """Regression (T010 / e2e stray line): a Prove edit must replace the scaffold's trailing fence and comment too."""
        self._project("# Demo\n\nNo verify section.\n")
        kb.api_create("demo/core/T003", "Edited", self.board)
        kb.api_ticket_edit("demo/core/T003", board=self.board, outcome="Outcome text here.",
                           prove="```bash\npython -m pytest -q\n```")
        prove = self._prove("T003")
        self.assertNotIn("goes here", prove)
        self.assertNotIn("add the commands", prove)
        self.assertNotIn("Expected:", prove)

    def test_clean_prove_passes(self):
        body = "## Prove\n```bash\npython -m pytest tests -q\n```\nExpected: the commands pass.\n"
        self.assertEqual(kb.check_required_sections("## Outcome\nSomething real here.\n\n" + body, {"Prove"}), [])


if __name__ == "__main__":
    unittest.main()
