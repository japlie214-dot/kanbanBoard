"""epic v571 T004: gate refusals quote the offending text and name a fix that works from the CLI."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402

GOOD_PLAN = """- [ ] A1 [START] Write the parser
- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Tests for the parser
"""


class GateMessageTests(unittest.TestCase):
    def setUp(self):
        self.board = Path(tempfile.mkdtemp(prefix="kb_v571_t004_")) / "board"
        kb.api_init("demo", "core", self.board)
        kb.api_create("demo/core/T001", "Gate messages", self.board)

    def ticket_file(self) -> Path:
        return self.board / "demo" / "core" / "T001.md"

    def test_placeholder_prove_quotes_the_line(self):
        kb.api_ticket_edit("demo/core/T001", board=self.board, outcome="Outcome text here.",
                           scope="Change the parser only.", plan=GOOD_PLAN)
        # The scaffold's Prove section still holds the template line.
        with self.assertRaises(ValueError) as ctx:
            kb.api_move("demo/core/T001", "build", "start", self.board, agent_id="t")
        msg = str(ctx.exception)
        self.assertIn("Prove", msg)
        self.assertIn("unedited placeholder text", msg)
        self.assertIn("replace it with your own text", msg)
        self.assertIn("Replace this with the commands", msg, "the message should quote the placeholder line")

    def test_placeholder_scope_quotes_the_line(self):
        kb.api_ticket_edit("demo/core/T001", board=self.board, outcome="Outcome text here.",
                           plan=GOOD_PLAN, prove="```bash\npython -m pytest -q\n```")
        with self.assertRaises(ValueError) as ctx:
            kb.api_move("demo/core/T001", "build", "start", self.board, agent_id="t")
        msg = str(ctx.exception)
        self.assertIn("Scope", msg)
        self.assertIn("list the files you actually change", msg)

    def test_non_ascii_ticket_text_gives_an_ascii_message(self):
        """C272: the quoted ticket line is escaped, so the refusal prints on any code page (house rule: ASCII output)."""
        kb.api_ticket_edit("demo/core/T001", board=self.board, outcome="Outcome text here.",
                           plan=GOOD_PLAN, prove="```bash\npython -m pytest -q\n```",
                           scope="Caf\u00e9 r\u00e9sum\u00e9 module: src/... ")
        with self.assertRaises(ValueError) as ctx:
            kb.api_move("demo/core/T001", "build", "start", self.board, agent_id="t")
        msg = str(ctx.exception)
        self.assertIn("Scope", msg)
        self.assertTrue(msg.isascii(), msg)

    def test_missing_proof_names_the_cli_fix(self):
        """A node checked off without a proof is refused, and the message gives the kb.py update command."""
        kb.api_ticket_edit("demo/core/T001", board=self.board, outcome="Outcome text here.",
                           scope="Change the parser only.", plan=GOOD_PLAN,
                           prove="```bash\npython -m pytest -q\n```")
        kb.api_move("demo/core/T001", "build", "start", self.board, agent_id="t")
        text = self.ticket_file().read_text(encoding="utf-8")
        # Check the nodes off by hand, without writing a proof: the state the gate must refuse.
        self.ticket_file().write_text(text.replace("- [ ] A1", "- [x] A1").replace("- [ ] A2", "- [x] A2"),
                                      encoding="utf-8")
        workspace = Path(tempfile.mkdtemp(prefix="kb_v571_t004_ws_"))
        import subprocess
        subprocess.run(["git", "init", "-q"], cwd=workspace, check=True)
        (workspace / "x.py").write_text("x = 1\n", encoding="utf-8")
        with self.assertRaises(ValueError) as ctx:
            kb.api_move("demo/core/T001", "verify", "ready", self.board, workspace=str(workspace))
        msg = str(ctx.exception)
        self.assertIn("Missing execution proof", msg)
        self.assertIn("kb.py update <ticket-ref> --check A1 --proof A1=", msg)


if __name__ == "__main__":
    unittest.main()
