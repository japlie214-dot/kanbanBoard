"""epic v571 T005: a new ticket's scaffold has no misleading path, its placeholders are still caught, and the plan tags are documented."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.board = Path(tempfile.mkdtemp(prefix="kb_v571_t005_")) / "board"
        kb.api_init("demo", "core", self.board)
        kb.api_create("demo/core/T001", "Scaffold check", self.board)
        self.body = (self.board / "demo" / "core" / "T001.md").read_text(encoding="utf-8")

    def test_scaffold_has_no_misleading_test_path(self):
        self.assertNotIn("tests/test_feature.py", self.body)

    def test_scaffold_placeholders_are_still_caught(self):
        missing = kb.check_required_sections(self.body, {"Outcome", "Scope", "Prove"})
        joined = " | ".join(missing)
        self.assertIn("Outcome", joined)
        self.assertIn("Prove", joined)
        self.assertIn("Scope", joined)

    def test_legacy_scaffold_prove_is_still_refused(self):
        """C277 F1: the previous scaffold's unedited Prove section must still be refused."""
        legacy = ("## Outcome\nA real outcome written by the worker, long enough to pass.\n\n"
                  "## Scope\n- Allowed files/surfaces:\n  - `mod.py`\n\n"
                  "## Prove\nExact commands and expected output:\n```bash\npytest tests/test_feature.py -v\n```\n")
        missing = kb.check_required_sections(legacy, {"Prove"})
        self.assertTrue(missing, "the unedited legacy Prove must not pass")
        self.assertIn("Prove", " ".join(missing))

    def test_older_scaffold_prove_command_is_still_refused(self):
        """C278 F5: the older scaffold's 'pytest tests/test_feature.py' Prove line must still be refused."""
        older = ("## Outcome\nA real outcome written by the worker, long enough to pass.\n\n"
                 "## Scope\n- Allowed files/surfaces:\n  - `mod.py`\n\n"
                 "## Prove\npytest tests/test_feature.py -v\n")
        self.assertTrue(kb.check_required_sections(older, {"Prove"}))

    def test_placeholder_list_has_no_duplicates(self):
        """C278 F4: each placeholder marker appears once."""
        src = Path(kb.__file__).read_text(encoding="utf-8")
        start = src.index("placeholder_exact_starts = (")
        block = src[start:src.index(")", start)]
        markers = re.findall(r"'([^']+)'", block)
        self.assertEqual(len(markers), len(set(markers)), markers)

    def test_prove_placeholder_points_at_the_verify_section(self):
        self.assertIn("project.md", self.body)
        self.assertIn("Verify", self.body)

    def test_outcome_placeholder_carries_pattern_hints(self):
        self.assertIn("feature", self.body)
        self.assertIn("refactor", self.body)
        self.assertIn("spike", self.body)

    def test_plan_tags_are_documented_including_lane(self):
        doc = (ROOT / "skills" / "kanban" / "DAG-SYNTAX.md").read_text(encoding="utf-8")
        for tag in ("[START]", "[after:", "[when:", "[parallel]", "[ACCEPTANCE:MANDATORY]", "[lane:NAME]"):
            self.assertIn(tag, doc, tag)


if __name__ == "__main__":
    unittest.main()
