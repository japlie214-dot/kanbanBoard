"""epic v571 T002: a session can point the kanban MCP tools at a chosen board, and every board-tool result names it.

Round 3 and the arbiter's final_fixes (C267 and its ruling): reads are bannered too, because a session's first calls
are reads and reads can write (doc_config, board view=list, overview version nudges). The earlier read table was removed.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402
import mcp_server  # noqa: E402


class BoardRootTests(unittest.TestCase):
    def setUp(self):
        base = Path(tempfile.mkdtemp(prefix="kb_v571_t002_"))
        self.a = base / "A" / "board"
        self.b = base / "B" / "board"
        for board in (self.a, self.b):
            kb.api_init("demo", "core", board)
        self.responses = []

    def call(self, name, args, board, mode="work"):
        self.responses.clear()

        def send(response):  # the real send_tool_result runs, so the board banner is applied
            res = response["result"]
            self.responses.append({"text": res["content"][0]["text"], "is_error": res.get("isError", False)})

        with mock.patch.object(mcp_server, "send_response", side_effect=send):
            mcp_server.handle_tool_call(1, name, args, board, mode=mode)
        self.assertEqual(len(self.responses), 1)
        return self.responses[0]

    def assertBannered(self, r, board):
        if r["text"].startswith("{") or r["text"].startswith("["):
            data = json.loads(r["text"])
            self.assertIsInstance(data, dict)
            self.assertEqual(data.get("board"), str(board))
        else:
            self.assertTrue(r["text"].startswith(f"board: {board}\n"), r["text"][:160])

    # --- where the board comes from ---------------------------------------------------------------------------------

    def test_explicit_board_root_is_used(self):
        self.assertEqual(mcp_server.server_board(str(self.a)), self.a.resolve())

    def test_without_board_root_the_environment_decides(self):
        with mock.patch.dict(os.environ, {"KANBAN_BOARD_ROOT": str(self.b)}):
            self.assertEqual(mcp_server.server_board(None), self.b.resolve())

    def test_write_goes_only_to_the_chosen_board(self):
        before_b = sorted(p.name for p in (self.b / "demo" / "core").glob("T*.md"))
        self.call("kanban_ticket", {"action": "create", "project": "demo", "epic": "core",
                                    "title": "Isolated write"}, self.a)
        after_a = sorted(p.name for p in (self.a / "demo" / "core").glob("T*.md"))
        after_b = sorted(p.name for p in (self.b / "demo" / "core").glob("T*.md"))
        self.assertTrue(after_a, "the ticket should be on board A")
        self.assertEqual(after_b, before_b, "board B must not change")

    # --- every board-tool result names its board ----------------------------------------------------------------------

    def test_write_result_names_the_board_it_touched(self):
        r = self.call("kanban_ticket", {"action": "create", "project": "demo", "epic": "core",
                                        "title": "Banner check"}, self.a)
        self.assertFalse(r["is_error"], r["text"])
        self.assertBannered(r, self.a)

    def test_reads_are_bannered_too(self):
        self.call("kanban_ticket", {"action": "create", "project": "demo", "epic": "core",
                                    "title": "Read check"}, self.a)
        for name, args in (
            ("kanban_ticket", {"action": "show", "ref": "demo/core/T001"}),
            ("kanban_doc", {"action": "read", "project": "demo"}),
            ("kanban_project", {"action": "epic_list", "project": "demo"}),
            ("kanban_case", {"action": "list"}),
            ("kanban_board", {"view": "overview"}),
            ("kanban_board", {"view": "list"}),
            ("kanban_board", {"view": "lint"}),
        ):
            r = self.call(name, args, self.a)
            self.assertFalse(r["is_error"], f"{name} {args}: {r['text'][:160]}")
            self.assertBannered(r, self.a)

    def test_reads_that_write_are_bannered(self):
        """The arbiter's probes: these change the board and must name it."""
        for name, args in (
            ("kanban_project", {"action": "doc_config", "project": "demo", "scope": "project",
                                "config": {"cluster_threshold": 3, "total_threshold": 4}}),
            ("kanban_project", {"action": "doc_config", "project": "demo"}),
            ("kanban_board", {"view": "list", "project": "demo"}),
            ("kanban_board", {"view": "overview"}),
        ):
            r = self.call(name, args, self.a)
            self.assertBannered(r, self.a)

    def test_board_tool_call_names_the_board_even_with_no_arguments(self):
        r = self.call("kanban_board", {}, self.a)
        self.assertBannered(r, self.a)

    def test_inferred_create_is_bannered(self):
        """kanban_ticket without an action but with a title creates a ticket; the banner must still be there."""
        r = self.call("kanban_ticket", {"title": "Inferred create", "project": "demo", "epic": "core"}, self.a)
        self.assertBannered(r, self.a)

    def test_json_result_gets_a_board_key_and_stays_valid_json(self):
        out = mcp_server._with_board_banner(json.dumps({"ok": True}), f"board: {self.a}")
        self.assertEqual(json.loads(out), {"ok": True, "board": str(self.a)})

    def test_non_object_json_result_is_unchanged(self):
        """A JSON list or scalar must still parse, so it is returned as it is."""
        self.assertEqual(mcp_server._with_board_banner("[1, 2]", f"board: {self.a}"), "[1, 2]")
        self.assertEqual(mcp_server._with_board_banner("3", f"board: {self.a}"), "3")

    def test_non_board_tools_get_no_banner(self):
        self.assertFalse(mcp_server.gets_board_banner("kanban_other"))

    # --- existing behaviour kept -------------------------------------------------------------------------------------

    def test_unknown_view_is_an_error_naming_the_allowed_views(self):
        """Intended (T001 Outcome): the view parameter allows six values; anything else is an error."""
        r = self.call("kanban_board", {"view": "bogus"}, self.a)
        self.assertTrue(r["is_error"])
        self.assertIn("unknown view 'bogus'", r["text"])

    def test_empty_view_is_the_default_overview(self):
        """Regression guard for the T001 change: an empty view must stay the default, not an error."""
        r = self.call("kanban_board", {"view": ""}, self.a)
        self.assertFalse(r["is_error"], r["text"])
        self.assertIn("projects", json.loads(r["text"]))


if __name__ == "__main__":
    unittest.main()
