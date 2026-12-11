"""kb_fs.py - Crash-safe board file writes.

`Path.write_text` truncates the target before encoding, so an encode error
(for example a lone surrogate from a mis-decoded stdin) leaves an empty
ticket. `atomic_write_text` encodes first, writes a sibling temp file, then
swaps it in with `os.replace`; on any failure the old file is untouched.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional


def atomic_write_text(path: Path, text: str, newline: Optional[str] = None) -> None:
    """Write UTF-8 text atomically. `newline` follows `Path.write_text` (None = os.linesep)."""
    path = Path(path)
    if newline is None:
        newline = os.linesep
    if newline != "\n":
        text = text.replace("\n", newline)
    data = text.encode("utf-8")  # raises before anything on disk changes
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
