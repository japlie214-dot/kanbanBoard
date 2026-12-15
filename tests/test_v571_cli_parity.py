"""epic v571 T003: kb.py update and kb.py edit reach the same ticket writes as the MCP tools."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb  # noqa: E402

PLAN = """- [ ] A1 [START] Write the parser
- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Tests for the parser
"""


def run_kb(board: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "KANBAN_BOARD_ROOT": str(board)}
    return subprocess.run([sys.executable, str(ROOT / "kb.py"), "--board", str(board), *args],
                          capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(ROOT))


class CliParityTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="kb_v571_t003_"))
        self.cli = self.base / "cli" / "board"
        self.mcp = self.base / "mcp" / "board"
        for board in (self.cli, self.mcp):
            kb.api_init("demo", "core", board)
            kb.api_create("demo/core/T001", "Parity", board)
            kb.api_ticket_edit("demo/core/T001", board=board, outcome="Outcome text here.",
                               scope="Change the mod.py module only, add one test.",
                               prove="```bash\npython -m pytest -q\n```", plan=PLAN)

    def ticket_text(self, board: Path) -> str:
        return (board / "demo" / "core" / "T001.md").read_text(encoding="utf-8")

    # --- edit ---------------------------------------------------------------------------------------------------------

    def test_edit_writes_the_outcome(self):
        r = run_kb(self.cli, "edit", "demo/core/T001", "--outcome", "New outcome from the CLI.")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("New outcome from the CLI.", self.ticket_text(self.cli))

    def test_edit_reads_long_text_from_a_file_inside_the_board(self):
        f = self.cli / "plan.md"
        f.write_text(PLAN.replace("A1", "P1").replace("A2", "P2"), encoding="utf-8")
        r = run_kb(self.cli, "edit", "demo/core/T001", "--plan", f"@{f}")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [ ] P1", self.ticket_text(self.cli))

    def test_edit_refuses_a_file_outside_the_board_and_the_directory(self):
        """F1 (QA round 1): @path cannot pull an arbitrary local file into a ticket; the ticket stays unchanged."""
        outside = self.base / "outside" / "secret.txt"
        outside.parent.mkdir()
        outside.write_text("MARKER-OUTSIDE-SECRET", encoding="utf-8")
        before = self.ticket_text(self.cli)
        r = run_kb(self.cli, "edit", "demo/core/T001", "--outcome", f"@{outside}")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("refusing to read", r.stderr)
        self.assertEqual(self.ticket_text(self.cli), before)
        self.assertNotIn("MARKER-OUTSIDE-SECRET", self.ticket_text(self.cli))

    def test_edit_refuses_dot_prefixed_board_internals(self):
        """C270 F4: a nonce-shaped file under the board root is board internals and cannot be copied into a ticket."""
        nonce_dir = self.cli / ".qa_nonces"
        nonce_dir.mkdir(parents=True, exist_ok=True)
        nonce = nonce_dir / "demo_core_T001.nonce"
        nonce.write_text("NONCE-SECRET-VALUE", encoding="utf-8")
        before = self.ticket_text(self.cli)
        r = run_kb(self.cli, "edit", "demo/core/T001", "--outcome", f"@{nonce}")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("dot-prefixed", r.stderr)
        self.assertEqual(self.ticket_text(self.cli), before)
        self.assertNotIn("NONCE-SECRET-VALUE", self.ticket_text(self.cli))

    def test_edit_refuses_a_bare_at_and_a_directory_cleanly(self):
        """F2 (QA round 1): a bare @ or a directory is a clean refusal, not a traceback."""
        for value in ("@", f"@{self.cli}"):
            before = self.ticket_text(self.cli)
            r = run_kb(self.cli, "edit", "demo/core/T001", "--outcome", value)
            self.assertEqual(r.returncode, 2, (value, r.stdout, r.stderr))
            self.assertNotIn("Traceback", r.stderr)
            self.assertEqual(self.ticket_text(self.cli), before)

    def test_edit_without_a_field_is_refused(self):
        r = run_kb(self.cli, "edit", "demo/core/T001")
        self.assertEqual(r.returncode, 2)
        self.assertIn("at least one", r.stderr)

    # --- update -------------------------------------------------------------------------------------------------------

    def test_update_checks_a_node_with_proof_and_matches_the_mcp_write(self):
        r = run_kb(self.cli, "update", "demo/core/T001", "--check", "A1",
                   "--proof", "A1=python -m pytest -q -> 3 passed")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = self.ticket_text(self.cli)
        self.assertRegex(text, r"- \[x\] A1")
        self.assertIn("python -m pytest -q -> 3 passed", text)

        # The same change through the MCP write path must produce the same plan and log lines about A1.
        kb.api_checkpoint("demo/core/T001", checked_nodes=["A1"], board=self.mcp,
                          node_proofs={"A1": "python -m pytest -q -> 3 passed"})

        def a1_lines(t):  # every line about A1, timestamps removed, so drift in any of them fails
            return [re.sub(r"\[\d{4}-\d\d-\d\d \d\d:\d\d UTC\]", "", ln).strip()
                    for ln in t.splitlines() if re.search(r"\bA1\b", ln)]
        self.assertTrue(a1_lines(self.ticket_text(self.cli)))
        self.assertEqual(a1_lines(self.ticket_text(self.cli)), a1_lines(self.ticket_text(self.mcp)))

    def test_cli_checkoff_then_verify_gate_passes(self):
        """A4: a ticket checked off from the CLI reaches verify through the same gates as the MCP path."""
        repo = self.base / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / "mod.py").write_text("x = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"],
                       cwd=repo, check=True)
        (repo / "mod.py").write_text("x = 2\n", encoding="utf-8")  # the uncommitted change

        kb.api_move("demo/core/T001", "build", "start", self.cli, agent_id="t")
        proofs = ["--proof", "A1=edited mod.py", "--proof", "A2=pytest -> 1 passed"]
        r = run_kb(self.cli, "update", "demo/core/T001", "--check", "A1", "--check", "A2", *proofs,
                   "--files", "mod.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        kb.api_move("demo/core/T001", "verify", "ready", self.cli, workspace=str(repo))
        self.assertIn("status: verify", self.ticket_text(self.cli))

    def test_update_rejects_a_malformed_proof(self):
        r = run_kb(self.cli, "update", "demo/core/T001", "--check", "A1", "--proof", "A1 without equals")
        self.assertEqual(r.returncode, 2)
        self.assertIn("NODE=TEXT", r.stderr)

    def test_update_declares_files(self):
        r = run_kb(self.cli, "update", "demo/core/T001", "--files", "app/a.py, tests/test_a.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("app/a.py", self.ticket_text(self.cli))


if __name__ == "__main__":
    unittest.main()
