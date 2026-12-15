"""epic v571 T008: the viewer approval block still fires, and its message names the alternatives. No rule is loosened."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "hooks"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import guard  # noqa: E402

REPO = "C:/Projects/kanbanBoard"


def shell(cmd, tool="Bash"):
    return guard.evaluate_claude({"tool_name": tool, "tool_input": {"command": cmd}, "cwd": REPO})


class ViewerApprovalBlockTests(unittest.TestCase):
    def test_http_call_to_the_approval_endpoint_is_still_blocked(self):
        ok, msg = shell("curl -X POST http://127.0.0.1:7890/api/ticket/manual-approve -d '{}'")
        self.assertFalse(ok)
        self.assertIn("human web viewer approval endpoint", msg)

    def test_manual_approve_named_in_a_shell_command_is_still_blocked(self):
        ok, _ = shell("python -c \"print('manual-approve')\"")
        self.assertFalse(ok)

    def test_block_message_names_the_alternatives(self):
        ok, msg = shell("curl http://localhost:7891/")
        self.assertFalse(ok)
        self.assertIn("Get-NetTCPConnection", msg)
        self.assertIn("a person in the viewer", msg)

    def test_port_check_with_netstat_is_not_blocked_by_this_rule(self):
        """The alternative the message names must not itself be blocked."""
        ok, msg = shell("netstat -ano | findstr LISTENING")
        self.assertTrue(ok, msg)


if __name__ == "__main__":
    unittest.main()
