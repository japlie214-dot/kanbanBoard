---
id: C189
title: "T004 QA: retry and atomic writes verified, user-text store writes not converted (FAIL)"
kind: qa
author: kb-qa
created_at: "2026-12-11T02:48:32Z"
updated_at: "2026-12-11T02:48:32Z"
tickets:
  - "kanban-system/v556-mcp-stdio-utf8/T004"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v556-mcp-stdio-utf8"
ticket_titles_json: "{\"kanban-system/v556-mcp-stdio-utf8/T004\": \"Remaining non-atomic board writes (identity files, init docs) and os.replace retry on Windows locks\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T02:48:32Z)
## Ponytail Diff
- kb_fs.py:12-21 retry covers PermissionError only (~1.52 s), re-raises last error. kb_fs.py:46-50 keeps target mode or 0644. Temp unlinked on failure.
- kb.py:1165-1183, kb_identity.py:470, kb_version.py:133-139 use kb_fs.atomic_write_text. Minimal.
- Nit: `import kb_fs` placed mid stdlib imports (kb_identity.py:14, kb_version.py:22).

## Testing Ladder
- unit: `pytest tests/test_v556_t004_writes.py -q` -> 7 passed, 1 skipped (POSIX mode test on Windows).
- integration: `pytest tests -q` -> 186 passed, 1 skipped.
- component: `claude plugin validate .` -> passed with warnings.
- Scratch with REPLACE_RETRY_DELAYS=(): real-lock test fails with WinError 5, transient-lock test fails. The Windows lock test depends on the retry. Confirmed.

## Positive + Pluto Witness
- Positive: identity, api_init, version sync write correctly; lock released after 0.15 s succeeds.
- Negative: surrogate in identity_write and version sync keeps old bytes, no .tmp left. Persistent lock raises PermissionError after 7 attempts, old file kept, no .tmp left.

## Findings
- F1 P1: kb_doc_store.py:71-76 `_atomic_write_text` (no retry, no mode) still writes user/agent text: tell.html (289), show.js (297), overrides.css (361), feedback (399). Check "every direct write of user/agent text converted" not met. Fix: delegate to kb_fs.atomic_write_text(path, text, newline="\n") and add a feedback-under-lock regression test.
- F2 P2: kb_doc_queue.py:138-141 job records use a fixed .tmp name, content unverified. Verify and convert if user text.

## Advisory Notes
- Move `import kb_fs` into the local import block (kb_identity.py, kb_version.py).

## Verdict: FAIL
Evidence: evidence/kanban-system/v556-mcp-stdio-utf8/T004-qa.md
