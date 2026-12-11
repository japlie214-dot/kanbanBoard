#!/usr/bin/env python3
"""tests/test_v556_repair_mojibake.py - mojibake repair: positive + Pluto negative cases."""
from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import repair_mojibake as rm


def mangle(text: str) -> str:
    """What the pre-5.5.6 server stored: UTF-8 bytes read back through cp1252."""
    return text.encode("utf-8").decode("cp1252", errors="strict")


ORIGINALS = [
    "Fact — Constraint → Next Move",
    "Café crème à la carte",
    "emoji \U0001F600 and \u00a9 \u00bd",
    "price €5 … ‘quoted’",
    "check ✓ warn ⚠ cross ✗",
]

LEGIT = [
    "Café crème, naïve Æsir Øresund",
    "中文 and © 2026, µs, ½ cup",
    "plain ascii -> arrows => fine",
    "Ã alone, â alone, Â then space",
    # kb-qa witnesses (T003 round 1): accented letter + cp1252 punctuation looks like a 3-byte sequence
    "ç“”",
    "café…“",
    "é©©",
    "Noë—»",
    "è  ",
    "«à’’» and ï—— end",
    # kb-qa witnesses (T005 round 2): the same shapes back to back
    "\u00e8\u201c\u201d\u00e8\u201c\u201d",
    "\u00e7\u201c\u201d" * 3,
    "\u00ef\u00ab\u00bb\u00ef\u00ab\u00bb",
    "\u00e9\u00a9\u00a9\u00e9\u00a9\u00a9",
    "CAF\u00c9\u2026 NO\u00cb\u201d",
]


class RepairTextTests(unittest.TestCase):
    def test_single_mangling_is_reversed(self):
        for s in ORIGINALS:
            m = mangle(s)
            self.assertNotEqual(m, s)
            fixed, n = rm.repair(m)
            self.assertEqual(fixed, s, m)
            self.assertGreater(n, 0)

    def test_double_mangling_is_reversed(self):
        # Only text whose first mangling re-encodes to cp1252-decodable bytes can be mangled twice.
        s = "Caf\u00e9 cr\u00e8me \u00e0 la carte"
        fixed, _ = rm.repair(mangle(mangle(s)))
        self.assertEqual(fixed, s)

    def test_pluto_legit_text_untouched(self):
        for s in LEGIT:
            fixed, n = rm.repair(s)
            self.assertEqual(fixed, s)
            self.assertEqual(n, 0)

    def test_mixed_line_fixes_only_the_mojibake(self):
        line = "Café ok, " + mangle("—") + " fixed, 中 kept"
        fixed, n = rm.repair(line)
        self.assertEqual(fixed, "Café ok, — fixed, 中 kept")
        self.assertEqual(n, 1)

    def test_cjk_mojibake_is_uncertain_by_default_and_fixed_when_aggressive(self):
        # Mangled CJK is indistinguishable from accented letter + punctuation, so the default leaves it.
        m = "x " + mangle("\u4e2d\u6587") + " y"
        self.assertEqual(rm.repair(m), (m, 0))
        self.assertEqual(rm.count_uncertain(m), 2)
        self.assertEqual(rm.repair(m, aggressive=True)[0], "x \u4e2d\u6587 y")

    def test_idempotent(self):
        once, _ = rm.repair(mangle(ORIGINALS[0]))
        twice, n = rm.repair(once)
        self.assertEqual(once, twice)
        self.assertEqual(n, 0)


class RepairBoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.board = base / "board"
        (self.board / "proj" / "core").mkdir(parents=True)
        (self.board / "_logs").mkdir()
        self.ticket = self.board / "proj" / "core" / "T001.md"
        self.ticket.write_bytes(("---\ntitle: x\n---\n" + mangle("A — B") + "\r\nline2\r\n").encode("utf-8"))
        self.clean = self.board / "proj" / "core" / "T002.md"
        self.clean.write_bytes("Café — fine\n".encode("utf-8"))
        self.log = self.board / "_logs" / "x.jsonl"
        self.log.write_bytes(mangle("—").encode("utf-8"))
        self.backup = base / "backup"

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_writes_nothing(self):
        before = {p: p.read_bytes() for p in self.board.rglob("*") if p.is_file()}
        res = rm.run(self.board, apply=False, backup_dir=None, include=set(), out=io.StringIO())
        self.assertEqual(res["total"], 1)
        self.assertEqual([f["file"] for f in res["files"]], ["proj/core/T001.md"])
        self.assertEqual({p: p.read_bytes() for p in self.board.rglob("*") if p.is_file()}, before)

    def test_apply_repairs_keeps_line_endings_and_backs_up(self):
        original = self.ticket.read_bytes()
        rm.run(self.board, apply=True, backup_dir=self.backup, include=set(), out=io.StringIO())
        self.assertEqual(self.ticket.read_bytes(), ("---\ntitle: x\n---\nA — B\r\nline2\r\n").encode("utf-8"))
        self.assertEqual((self.backup / "proj" / "core" / "T001.md").read_bytes(), original)
        self.assertEqual(self.clean.read_bytes(), "Café — fine\n".encode("utf-8"))
        self.assertFalse((self.backup / "proj" / "core" / "T002.md").exists())
        # _logs is skipped unless included
        self.assertEqual(self.log.read_bytes(), mangle("—").encode("utf-8"))
        again = rm.run(self.board, apply=True, backup_dir=self.backup, include=set(), out=io.StringIO())
        self.assertEqual(again["total"], 0)

    def test_uncertain_sequences_reported_not_rewritten(self):
        cjk = self.board / "proj" / "core" / "T003.md"
        cjk.write_bytes(("x " + mangle("\u4e2d\u6587") + " y\n").encode("utf-8"))
        before = cjk.read_bytes()
        buf = io.StringIO()
        res = rm.run(self.board, apply=True, backup_dir=self.backup, include=set(), out=buf)
        self.assertEqual(cjk.read_bytes(), before)
        self.assertEqual(res["uncertain"], [{"file": "proj/core/T003.md", "uncertain": 2}])
        self.assertIn("Left alone: 2 uncertain", buf.getvalue())
        rm.run(self.board, apply=True, backup_dir=self.backup, include=set(), out=io.StringIO(), aggressive=True)
        self.assertEqual(cjk.read_text(encoding="utf-8"), "x \u4e2d\u6587 y\n")

    def test_include_logs(self):
        res = rm.run(self.board, apply=False, backup_dir=None, include={"_logs"}, out=io.StringIO())
        self.assertIn("_logs/x.jsonl", [f["file"] for f in res["files"]])

    def test_cli_dry_run(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "repair_mojibake.py"), "--board", str(self.board)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Dry run: nothing written", proc.stdout)
        self.assertEqual(self.ticket.read_bytes().count(mangle("—").encode("utf-8")), 1)

    def test_cli_missing_board(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "repair_mojibake.py"), "--board", str(Path(self.tmp.name) / "nope")],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
