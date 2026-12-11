#!/usr/bin/env python3
"""tests/test_v556_t004_writes.py - remaining atomic writes + os.replace retry (v5.5.8 T004)."""
from __future__ import annotations

import os
import stat
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb
import kb_fs
import kb_doc_queue
import kb_doc_store
import kb_identity
import kb_version

BAD = "bad \udc9d text"


class RemainingWriteSitesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        kb.api_init("demo", "core", self.board)

    def tearDown(self):
        self.tmp.cleanup()

    def test_identity_write_with_surrogate_keeps_old_file(self):
        kb_identity.identity_write(self.board, "demo", rel_path="SOUL.md", content="# SOUL\nOriginal conviction.")
        soul = next(self.board.joinpath("demo").rglob("SOUL.md"))
        before = soul.read_bytes()
        with self.assertRaises(UnicodeEncodeError):
            kb_identity.identity_write(self.board, "demo", rel_path="SOUL.md", content=BAD)
        self.assertEqual(soul.read_bytes(), before)
        self.assertEqual([p.name for p in soul.parent.iterdir() if p.name.endswith(".tmp")], [])

    def test_project_md_version_sync_with_surrogate_keeps_old_file(self):
        pm = self.board / "demo" / "project.md"
        before = pm.read_bytes()
        with self.assertRaises(UnicodeEncodeError):
            kb_version._sync_project_md_version(self.board, "demo", BAD, "2026-12-11T00:00:00Z")
        self.assertEqual(pm.read_bytes(), before)

    def test_init_docs_go_through_atomic_writer(self):
        calls = []
        real = kb_fs.atomic_write_text
        with mock.patch.object(kb_fs, "atomic_write_text", side_effect=lambda p, t, newline=None: (calls.append(Path(p).name), real(p, t, newline))):
            kb.api_init("fresh", "first", self.board)
        self.assertEqual(sorted(calls), ["epic.md", "project.md"])
        self.assertIn("name: fresh", (self.board / "fresh" / "project.md").read_text(encoding="utf-8"))


class ReplaceRetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name) / "T001.md"
        self.target.write_text("old\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _temps(self):
        return [p.name for p in self.target.parent.iterdir() if p.name.endswith(".tmp")]

    def test_transient_lock_is_retried(self):
        real = os.replace
        attempts = {"n": 0}

        def flaky(src, dst):
            attempts["n"] += 1
            if attempts["n"] <= 2:
                raise PermissionError(13, "locked")
            return real(src, dst)

        with mock.patch.object(kb_fs.os, "replace", side_effect=flaky), mock.patch.object(kb_fs.time, "sleep"):
            kb_fs.atomic_write_text(self.target, "new\n", newline="\n")
        self.assertEqual(attempts["n"], 3)
        self.assertEqual(self.target.read_text(encoding="utf-8"), "new\n")
        self.assertEqual(self._temps(), [])

    def test_pluto_persistent_lock_gives_up_and_keeps_old_file(self):
        with mock.patch.object(kb_fs.os, "replace", side_effect=PermissionError(13, "locked")) as rep, \
                mock.patch.object(kb_fs.time, "sleep") as slp:
            with self.assertRaises(PermissionError):
                kb_fs.atomic_write_text(self.target, "new\n", newline="\n")
        self.assertEqual(rep.call_count, len(kb_fs.REPLACE_RETRY_DELAYS) + 1)
        self.assertEqual(slp.call_count, len(kb_fs.REPLACE_RETRY_DELAYS))
        self.assertEqual(self.target.read_text(encoding="utf-8"), "old\n")
        self.assertEqual(self._temps(), [])

    def test_other_errors_are_not_retried(self):
        with mock.patch.object(kb_fs.os, "replace", side_effect=FileNotFoundError(2, "gone")) as rep, \
                mock.patch.object(kb_fs.time, "sleep"):
            with self.assertRaises(FileNotFoundError):
                kb_fs.atomic_write_text(self.target, "new\n")
        self.assertEqual(rep.call_count, 1)

    @unittest.skipUnless(sys.platform == "win32", "real share-mode lock only exists on Windows")
    def test_real_windows_lock_released_mid_retry(self):
        holder = open(self.target, "rb")  # CPython opens without FILE_SHARE_DELETE
        threading.Timer(0.15, holder.close).start()
        start = time.monotonic()
        kb_fs.atomic_write_text(self.target, "new\n", newline="\n")
        self.assertGreater(time.monotonic() - start, 0.05)
        self.assertEqual(self.target.read_text(encoding="utf-8"), "new\n")

    @unittest.skipIf(sys.platform == "win32", "POSIX permission bits")
    def test_posix_mode_preserved_and_new_files_0644(self):
        os.chmod(self.target, 0o640)
        kb_fs.atomic_write_text(self.target, "new\n")
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o640)
        fresh = self.target.parent / "new.md"
        kb_fs.atomic_write_text(fresh, "x\n")
        self.assertEqual(stat.S_IMODE(fresh.stat().st_mode), 0o644)


class DocStoreWriteTests(unittest.TestCase):
    """kb-qa T004 round 1 F1/F2: the doc store and job queue writers carry agent text too."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        kb.api_init("demo", "core", self.board)

    def tearDown(self):
        self.tmp.cleanup()

    @unittest.skipUnless(sys.platform == "win32", "real share-mode lock only exists on Windows")
    def test_feedback_written_while_file_briefly_locked(self):
        kb_doc_store.add_feedback(self.board, "demo", "first note")
        fb = kb_doc_store._feedback_path(self.board, "demo")
        holder = open(fb, "rb")
        threading.Timer(0.15, holder.close).start()
        kb_doc_store.add_feedback(self.board, "demo", "second note")
        texts = [x["text"] for x in kb_doc_store.list_feedback(self.board, "demo")]
        self.assertEqual(texts, ["first note", "second note"])

    def test_feedback_with_surrogate_keeps_old_list(self):
        kb_doc_store.add_feedback(self.board, "demo", "first note")
        fb = kb_doc_store._feedback_path(self.board, "demo")
        before = fb.read_bytes()
        with self.assertRaises(UnicodeEncodeError):
            kb_doc_store.add_feedback(self.board, "demo", BAD)
        self.assertEqual(fb.read_bytes(), before)

    def test_doc_store_and_queue_delegate_to_kb_fs(self):
        calls = []
        real = kb_fs.atomic_write_text
        with mock.patch.object(kb_fs, "atomic_write_text",
                               side_effect=lambda p, t, newline=None: (calls.append(Path(p).name), real(p, t, newline))):
            kb_doc_store.write_overrides_css(self.board, "demo", ".x { color: red; }")
            kb_doc_queue._save_jobs(self.board, [{"id": "j1", "status": "queued", "note": "agent text"}])
        self.assertIn("overrides.css", calls)
        self.assertIn(kb_doc_queue.queue_path(self.board).name, calls)


if __name__ == "__main__":
    unittest.main()
