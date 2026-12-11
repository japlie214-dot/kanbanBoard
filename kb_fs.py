"""kb_fs.py - Crash-safe board file writes.

`Path.write_text` truncates the target before encoding, so an encode error
(for example a lone surrogate from a mis-decoded stdin) leaves an empty
ticket. `atomic_write_text` encodes first, writes a sibling temp file, then
swaps it in with `os.replace` (retried briefly while Windows holds a lock);
on any failure the old file is untouched.
"""
from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path
from typing import Optional

# On Windows os.replace fails with PermissionError while another process (the
# viewer, a hook, an editor) has the target open without FILE_SHARE_DELETE.
# Those locks are brief, so retry with backoff for about 1.5 s before giving up.
REPLACE_RETRY_DELAYS = (0.02, 0.05, 0.1, 0.2, 0.4, 0.75)


def _replace_with_retry(src: str, dst: Path) -> None:
    for delay in REPLACE_RETRY_DELAYS:
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            time.sleep(delay)
    os.replace(src, dst)  # last attempt; its PermissionError reaches the caller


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
        # mkstemp creates 0600; keep the target's mode, or a normal 0644 for new files (POSIX).
        try:
            os.chmod(tmp, path.stat().st_mode & 0o7777 if path.exists() else 0o644)
        except OSError:
            pass  # best effort: some filesystems (FAT, network shares, Windows ACLs) refuse chmod; the write itself is what matters
        _replace_with_retry(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
