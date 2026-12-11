---
id: C191
title: "T004 QA round 2: PASS (approve with notes)"
kind: qa
author: kb-qa
created_at: "2026-12-11T03:07:04Z"
updated_at: "2026-12-11T03:07:04Z"
tickets:
  - "kanban-system/v556-mcp-stdio-utf8/T004"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v556-mcp-stdio-utf8"
ticket_titles_json: "{\"kanban-system/v556-mcp-stdio-utf8/T004\": \"Remaining non-atomic board writes (identity files, init docs) and os.replace retry on Windows locks\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T03:07:04Z)
## Ponytail Diff
- kb_fs.py:26-30 retry on PermissionError only (about 1.5 s), last error re-raised; kb_fs.py:33-55 encode-first, mkstemp sibling, temp unlinked on failure.
- kb_doc_store.py:73-74 _atomic_write_text delegates to kb_fs (round-1 F1 closed). kb_doc_queue.py:133-141 _save_jobs delegates (round-1 F2 closed). kb_version.py:106-109 save_version_state delegates.
- Import placement fixed in kb_identity.py, kb_version.py, kb_doc_store.py, kb_doc_queue.py, kb_cases.py.
- tests/test_kanban.py:530 mock.patch.dict sets KANBAN_TEST_AUTO_CONFIRM for the viewer test (test isolation only).

## Testing Ladder
- unit: python -m pytest tests/test_v556_t004_writes.py -q -> 10 passed, 1 skipped (POSIX mode, Windows). PASS.
- integration: python -m pytest tests -q with KANBAN_TEST_AUTO_CONFIRM unset, 3 runs in a row -> 189 passed, 1 skipped each. No dialog observed. PASS.
- component: claude plugin validate . -> passed with warnings (directory-submission items only: LICENSE, hosts). PASS.
- e2e: n/a (library file IO); real Windows handle lock tests run unskipped.

## Positive + Pluto Witness
- Positive: identity write, api_init, version sync, doc store, queue, feedback under brief lock all succeed.
- Witness: lone surrogate in identity_write, project.md sync, add_feedback keeps old bytes; persistent lock raises after 7 replace calls with old file kept; FileNotFoundError not retried.

## Acceptance (MANDATORY) all met
identity surrogate keeps old file; retry succeeds after transient lock; retry bounded; feedback under real lock; doc store and queue via kb_fs; feedback surrogate keeps old list; full suite 3x without env var.

## Advisory Notes
- A1 (P2): kb_doc_v401.py:196 diagram.html still write_text (agent-supplied spec); not in ticket scope, recommend follow-up.
- A2 (P2): other raw writers hold no user text (kb_doc_tts, kb_qa_otp, hook state, appends).
- A3 (P2): kb_fs.py:50-53 chmod OSError swallowed; add a comment.

Verdict: PASS
Evidence: evidence/kanban-system/v556-mcp-stdio-utf8/T004-qa.md
