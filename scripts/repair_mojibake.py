#!/usr/bin/env python3
"""repair_mojibake.py - Undo cp1252 mojibake in board files written before v5.5.6.

Before 5.5.6 the MCP server decoded its UTF-8 stdin as cp1252 on Windows, so
"—" (bytes E2 80 94) was stored as "â€”". This script finds runs
that are exactly such a mis-decoded UTF-8 sequence (a lead byte C2-F4 followed by
the right number of continuation bytes 80-BF, each read back through cp1252)
and restores the original character. It repeats until stable, so text that
was mangled twice is fixed too.

Ordinary text is left alone: a real accented letter is followed by ASCII, not by
continuation-byte characters, so it never matches.

Dry run by default. --apply rewrites changed files atomically and first copies
each one into a backup folder.
"""
from __future__ import annotations

import argparse
import datetime
import shutil
import sys
from pathlib import Path
from typing import Iterator, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_fs

TEXT_SUFFIXES = {".md", ".jsonl", ".json", ".css", ".html", ".txt", ".js"}
DEFAULT_SKIP_DIRS = {"_logs", "_doc_home"}
MAX_PASSES = 3


def _char_to_byte() -> dict[str, int]:
    table: dict[str, int] = {}
    for b in range(256):
        try:
            ch = bytes([b]).decode("cp1252")
        except UnicodeDecodeError:
            ch = chr(b)  # bytes cp1252 leaves undefined (81 8D 8F 90 9D) were passed through as C1 chars
        table[ch] = b
    return table


CHAR_TO_BYTE = _char_to_byte()


def _seq_len(lead: int) -> int:
    if 0xC2 <= lead <= 0xDF:
        return 2
    if 0xE0 <= lead <= 0xEF:
        return 3
    if 0xF0 <= lead <= 0xF4:
        return 4
    return 0


def _candidate(text: str, i: int) -> Optional[tuple[int, str, int]]:
    """(length, decoded char, lead byte) if text[i:] starts a mis-decoded UTF-8 sequence."""
    lead = CHAR_TO_BYTE.get(text[i])
    need = _seq_len(lead) if lead is not None else 0
    if not need or i + need > len(text):
        return None
    raw = [lead]
    for ch in text[i + 1:i + need]:
        b = CHAR_TO_BYTE.get(ch)
        if b is None or not 0x80 <= b <= 0xBF:
            return None
        raw.append(b)
    try:
        return need, bytes(raw).decode("utf-8"), lead
    except UnicodeDecodeError:
        return None


# Leads whose mis-decoded sequences real text practically never produces:
#   C2/C3 -> "A-circumflex"/"A-tilde" + symbol: Latin-1 symbols and accented letters
#   E2    -> "a-circumflex" + 2 marks: dashes, quotes, arrows, check marks, symbols
#   F0    -> "eth" + 3 marks: emoji
# Every other lead (C4-DF, E0-EF except E2, F1-F4) is also what an ordinary accented
# letter followed by cp1252 punctuation looks like (e.g. "CAFE-acute" + ellipsis,
# c-cedilla + curly quotes, even back to back), so it is only counted as uncertain
# unless --aggressive is given.
SAFE_LEADS = {0xC2, 0xC3, 0xE2, 0xF0}


def repair_once(text: str, aggressive: bool = False) -> tuple[str, int, int]:
    """One left-to-right pass. Returns (text, sequences repaired, uncertain sequences left)."""
    n = len(text)
    spans: list[tuple[int, int, str, int]] = []  # start, length, decoded, lead
    i = 0
    while i < n:
        c = _candidate(text, i)
        if c:
            spans.append((i, c[0], c[1], c[2]))
            i += c[0]
        else:
            i += 1

    keep: list[tuple[int, int, str]] = []
    uncertain = 0
    for start, length, decoded, lead in spans:
        if lead in SAFE_LEADS or aggressive:
            keep.append((start, length, decoded))
        else:
            uncertain += 1

    out: list[str] = []
    pos = 0
    for start, length, decoded in keep:
        out.append(text[pos:start])
        out.append(decoded)
        pos = start + length
    out.append(text[pos:])
    return "".join(out), len(keep), uncertain


def repair(text: str, aggressive: bool = False) -> tuple[str, int]:
    """Repair until stable. Returns (text, sequences repaired)."""
    total = 0
    for _ in range(MAX_PASSES):
        text, fixed, _ = repair_once(text, aggressive)
        total += fixed
        if not fixed:
            break
    return text, total


def count_uncertain(text: str) -> int:
    """Sequences left alone by the safe default (only meaningful after repair())."""
    return repair_once(text)[2]


def iter_files(board: Path, include: set[str]) -> Iterator[Path]:
    skip = DEFAULT_SKIP_DIRS - include
    for p in sorted(board.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        rel = p.relative_to(board).parts
        if rel and rel[0] in skip:
            continue
        yield p


def _sample(before: str, after: str, width: int = 50) -> str:
    i = next((k for k, (a, b) in enumerate(zip(before, after)) if a != b), 0)
    start = max(0, i - 15)
    return (before[start:start + width].replace("\n", " ")
            + "  ->  " + after[start:start + width].replace("\n", " "))


def run(board: Path, apply: bool, backup_dir: Optional[Path], include: set[str], out=sys.stdout,
        aggressive: bool = False) -> dict:
    changed: list[dict] = []
    uncertain: list[dict] = []
    for p in iter_files(board, include):
        try:
            with open(p, encoding="utf-8", newline="") as f:  # keep CRLF/LF exactly as stored
                before = f.read()
        except (UnicodeDecodeError, OSError) as e:
            out.write(f"skip  {p.relative_to(board).as_posix()}: {type(e).__name__}\n")
            continue
        after, fixed = repair(before, aggressive)
        rel = p.relative_to(board).as_posix()
        left = 0 if aggressive else count_uncertain(after)
        if left:
            uncertain.append({"file": rel, "uncertain": left})
        if not fixed:
            continue
        changed.append({"file": rel, "fixed": fixed})
        out.write(f"{fixed:4d}  {rel}\n      {_sample(before, after)}\n")
        if apply:
            dest = backup_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            kb_fs.atomic_write_text(p, after, newline="\n")  # no translation: endings were read raw
    total = sum(c["fixed"] for c in changed)
    verb = "Repaired" if apply else "Would repair"
    out.write(f"\n{verb} {total} sequence(s) in {len(changed)} file(s).")
    if apply and changed:
        out.write(f" Backups: {backup_dir}")
    elif not apply and changed:
        out.write(" Dry run: nothing written. Re-run with --apply.")
    out.write("\n")
    if uncertain:
        n_unc = sum(u["uncertain"] for u in uncertain)
        out.write(f"Left alone: {n_unc} uncertain sequence(s) in {len(uncertain)} file(s) that may be real text "
                  "(accented letter + punctuation). Review them; --aggressive repairs them too.\n")
        for u in uncertain:
            out.write(f"  ?{u['uncertain']:3d}  {u['file']}\n")
    return {"files": changed, "total": total, "applied": apply, "backup_dir": str(backup_dir) if apply else None,
            "uncertain": uncertain}


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Undo cp1252 mojibake in Kanban board files (dry run by default)")
    ap.add_argument("--board", default=None, help="Board directory (default: kb.board_root())")
    ap.add_argument("--apply", action="store_true", help="Rewrite changed files (backups first)")
    ap.add_argument("--backup-dir", default=None,
                    help="Where to copy originals (default: ~/.kanban/mojibake-backup/<timestamp>)")
    ap.add_argument("--include", action="append", default=[], choices=sorted(DEFAULT_SKIP_DIRS),
                    help="Also scan a folder skipped by default")
    ap.add_argument("--aggressive", action="store_true",
                    help="Also repair uncertain sequences (CJK, Greek, Cyrillic...); can rewrite real accented text")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8")  # samples contain non-ASCII; Windows pipes default to cp1252
    if args.board:
        board = Path(args.board).resolve()
    else:
        import kb
        board = kb.board_root()
    if not board.is_dir():
        sys.stderr.write(f"Board not found: {board}\n")
        return 2
    backup = None
    if args.apply:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = Path(args.backup_dir) if args.backup_dir else Path.home() / ".kanban" / "mojibake-backup" / stamp
    run(board, args.apply, backup, set(args.include), aggressive=args.aggressive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
