#!/usr/bin/env python3
"""tests/test_v556_mcp_stdio_utf8.py - MCP stdio must be UTF-8 whatever the console codepage (v5.5.6)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb

TEXT = "Fact — Constraint → Next 中文 é"


def _run_server(board: Path, requests: list[dict], encoding: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING=encoding)
    env.pop("PYTHONUTF8", None)
    payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in requests).encode("utf-8")
    return subprocess.run(
        [sys.executable, str(ROOT / "mcp_server.py"), "--board-root", str(board)],
        input=payload, capture_output=True, env=env, timeout=60,
    )


class McpStdioUtf8Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        kb.api_init("demo", "core", self.board)

    def tearDown(self):
        self.tmp.cleanup()

    def _write_and_read(self, encoding: str):
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "kanban_doc", "arguments": {"action": "write", "project": "demo", "name": "notes", "content": TEXT}}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                "name": "kanban_doc", "arguments": {"action": "read", "project": "demo", "name": "notes"}}},
        ]
        proc = _run_server(self.board, reqs, encoding)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        lines = [json.loads(l) for l in proc.stdout.decode("utf-8").splitlines() if l.strip()]
        return lines

    def test_non_ascii_arguments_round_trip_under_cp1252(self):
        lines = self._write_and_read("cp1252")
        stored = (self.board / "demo" / "notes.md").read_text(encoding="utf-8")
        self.assertIn(TEXT, stored)
        self.assertNotIn("â€", stored)  # the classic cp1252 mojibake of U+2014
        read_back = lines[1]["result"]["content"][0]["text"]
        self.assertIn(TEXT, read_back)

    def test_utf8_console_still_works(self):
        self._write_and_read("utf-8")
        self.assertIn(TEXT, (self.board / "demo" / "notes.md").read_text(encoding="utf-8"))

    def test_pluto_invalid_utf8_line_is_a_parse_error_not_a_crash(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        env.pop("PYTHONUTF8", None)
        bad = b'{"jsonrpc":"2.0","id":9,"method":"ping","x":"\xff\xfe"}\n'
        good = json.dumps({"jsonrpc": "2.0", "id": 10, "method": "ping"}).encode("ascii") + b"\n"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "mcp_server.py"), "--board-root", str(self.board)],
            input=bad + good, capture_output=True, env=env, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        ids = [json.loads(l).get("id") for l in proc.stdout.decode("utf-8").splitlines() if l.strip()]
        self.assertIn(10, ids)  # the server kept serving after the bad line


class AtomicWriteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        kb.api_init("demo", "core", self.board)
        kb.api_create("demo/core/T001", "Keep me", self.board)
        self.ticket = self.board / "demo" / "core" / "T001.md"

    def tearDown(self):
        self.tmp.cleanup()

    def test_encode_failure_leaves_old_file_and_no_temp(self):
        import kb_fs
        before = self.ticket.read_bytes()
        with self.assertRaises(UnicodeEncodeError):
            kb_fs.atomic_write_text(self.ticket, "bad \udc9d text")
        self.assertEqual(self.ticket.read_bytes(), before)
        self.assertEqual([p.name for p in self.ticket.parent.iterdir() if p.name.endswith(".tmp")], [])

    def test_mcp_update_with_surrogate_keeps_ticket(self):
        """The 5.5.5 failure: a surrogate in an update truncated the ticket to empty."""
        import mcp_server
        before = self.ticket.read_text(encoding="utf-8")
        sent = []
        orig = mcp_server.send_tool_result
        mcp_server.send_tool_result = lambda req_id, text, is_error=False, extra_result=None: sent.append((text, is_error))
        try:
            mcp_server.handle_tool_call(1, "kanban_update", {"ref": "demo/core/T001", "notes": "proof \udc9d"}, self.board)
        finally:
            mcp_server.send_tool_result = orig
        self.assertTrue(sent and sent[-1][1])  # reported as an error
        self.assertEqual(self.ticket.read_text(encoding="utf-8"), before)
        self.assertIn("Keep me", before)

    def test_write_keeps_platform_newlines(self):
        import kb_fs
        target = Path(self.tmp.name) / "x.md"
        kb_fs.atomic_write_text(target, "a\nb\n", newline="\n")
        self.assertEqual(target.read_bytes(), b"a\nb\n")
        kb_fs.atomic_write_text(target, "a\nb\n")
        self.assertEqual(target.read_bytes(), ("a" + os.linesep + "b" + os.linesep).encode())


if __name__ == "__main__":
    unittest.main()
