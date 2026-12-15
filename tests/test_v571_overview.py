"""epic v571 T001: kanban_board overview is paged by project, and unknown views are errors."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402
import mcp_server  # noqa: E402


class OverviewPagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kb_v571_"))
        self.board = self.tmp / "board"
        for i in range(30):
            kb.api_init(f"proj{i:02d}", "core", self.board)
        self.responses = []

    def call(self, args, mode="work"):
        self.responses.clear()

        def send(req_id, text, is_error=False, extra_result=None):
            self.responses.append({"text": text, "is_error": is_error})

        with mock.patch.object(mcp_server, "send_tool_result", side_effect=send):
            mcp_server.handle_tool_call(1, "kanban_board", args, self.board, mode=mode)
        self.assertEqual(len(self.responses), 1)
        return self.responses[0]

    def test_default_overview_is_one_page_of_25(self):
        r = self.call({})
        self.assertFalse(r["is_error"])
        data = json.loads(r["text"])
        self.assertEqual(len(data["projects"]), 25)
        self.assertEqual(data["pagination"]["total_items"], 30)
        self.assertEqual(data["pagination"]["total_pages"], 2)
        self.assertTrue(data["pagination"]["has_next"])
        self.assertEqual(data["pagination"]["next_page"], 2)

    def test_page_two_has_the_rest_and_no_repeats(self):
        first = [p["slug"] for p in json.loads(self.call({})["text"])["projects"]]
        r = self.call({"view": "overview", "page": 2})
        data = json.loads(r["text"])
        second = [p["slug"] for p in data["projects"]]
        self.assertEqual(len(second), 5)
        self.assertFalse(set(first) & set(second))
        self.assertFalse(data["pagination"]["has_next"])
        self.assertIsNone(data["pagination"]["next_page"])

    def test_page_size_is_capped_at_100_and_zero_means_default(self):
        data = json.loads(self.call({"page_size": 500})["text"])
        self.assertEqual(len(data["projects"]), 30)
        self.assertEqual(data["pagination"]["page_size"], 100)
        data = json.loads(self.call({"page_size": 0})["text"])  # 0 is "not given", as in the list view
        self.assertEqual(data["pagination"]["page_size"], 25)

    def test_out_of_range_page_is_clamped_to_last_page(self):
        data = json.loads(self.call({"page": 99})["text"])
        self.assertEqual(data["pagination"]["page"], 2)
        self.assertEqual(len(data["projects"]), 5)

    def test_unknown_view_is_an_error_naming_the_allowed_views(self):
        r = self.call({"view": "ok"})
        self.assertTrue(r["is_error"])
        self.assertIn("unknown view 'ok'", r["text"])
        self.assertIn("overview", r["text"])
        self.assertIn("qa_metrics", r["text"])

    def test_list_view_unchanged(self):
        r = self.call({"view": "list"})
        self.assertFalse(r["is_error"])
        self.assertIn("items", json.loads(r["text"]))

    def test_qa_mode_overview_still_paged(self):
        data = json.loads(self.call({}, mode="qa")["text"])
        self.assertEqual(len(data["projects"]), 25)


if __name__ == "__main__":
    unittest.main()
