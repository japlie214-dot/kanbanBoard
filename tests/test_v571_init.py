"""epic v571 T006: kb init writes no fake epic summary, and the repo field is the workspace root or absent."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402


def meta_of(path: Path) -> dict:
    meta, _ = kb.parse_frontmatter(path.read_text(encoding="utf-8"))
    return meta


class InitTests(unittest.TestCase):
    def setUp(self):
        self.board = Path(tempfile.mkdtemp(prefix="kb_v571_t006_")) / "board"

    def test_epic_summary_says_it_is_not_written_yet(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("KANBAN_WORKSPACE_ROOT", None)
            kb.api_init("demo", "core", self.board)
        meta = meta_of(self.board / "demo" / "core" / "epic.md")
        self.assertIn("not written yet", str(meta.get("summary")))
        self.assertNotIn("Milestone for", str(meta.get("summary")))

    def test_repo_is_the_workspace_root_when_known(self):
        workspace = Path(tempfile.mkdtemp(prefix="kb_v571_ws_"))
        with mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(workspace)}):
            kb.api_init("demo", "core", self.board)
        expected = workspace.resolve().as_posix()
        self.assertEqual(str(meta_of(self.board / "demo" / "project.md").get("repo")), expected)
        self.assertEqual(str(meta_of(self.board / "demo" / "core" / "epic.md").get("repo")), expected)

    def test_repo_is_absent_when_no_workspace_is_known(self):
        """Absent, not '.': readers that default to '.' see the same value as before, with no false claim."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("KANBAN_WORKSPACE_ROOT", None)
            kb.api_init("demo", "core", self.board)
        self.assertNotIn("repo", meta_of(self.board / "demo" / "project.md"))
        self.assertNotIn("repo", meta_of(self.board / "demo" / "core" / "epic.md"))


class PlaceholderEpicTests(unittest.TestCase):
    """C274 F1: the new epic placeholder must be recognised as a placeholder, not as a real outcome."""

    def test_new_placeholder_is_a_placeholder(self):
        import kb_epic
        self.assertTrue(kb_epic.is_placeholder_summary("core", "(not written yet: one-line epic outcome)"))
        self.assertTrue(kb_epic.is_placeholder_summary("core", "Milestone for core"))
        self.assertFalse(kb_epic.is_placeholder_summary("core", "Ship the QA loop safely"))

    def test_placeholder_epic_is_enriched_on_write(self):
        import kb_epic
        board = Path(tempfile.mkdtemp(prefix="kb_v571_t006b_")) / "board"
        kb.api_init("demo", "core", board)
        epic_md = board / "demo" / "core" / "epic.md"
        before = meta_of(epic_md).get("summary")
        self.assertIn("not written yet", str(before))
        kb_epic.ensure_epic_ready_for_write(board, "demo", "core", epic_summary="Ship the QA loop safely")
        self.assertNotIn("not written yet", epic_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
