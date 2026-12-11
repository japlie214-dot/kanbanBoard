---
id: C199
title: "QA round 4 on T008: reason cap verified, PASS"
kind: qa
author: kb-qa
created_at: "2026-12-11T04:42:26Z"
updated_at: "2026-12-11T04:42:26Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T008"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T008\": \"Board-level QA.md injected into every kb-qa audit\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T04:42:26Z)
## Ponytail Diff
Round-4 change in kb_qa_rules.py only: MAX_REASON 500 (:30), _check_meta refuses longer reasons before any side effect (:112-113), _compact caps reason at 500 with reason_truncated (:177-180) and caps ts/actor/ticket/action/sha fields at 200 (:176). Snippets stay capped (:185-195). Minimal; no validation removed.

## Testing Ladder
- unit: `python -m pytest tests/test_v560_qa_rules.py -q` -> 20 passed.
- integration: `python -m pytest tests -q` -> 242 passed, 1 skipped.
- component: n/a (viewer route covered in unit file).
- e2e: n/a (no live approve; real-module probe on temp boards).

## Positive + Pluto Witness
- Probe t008_field_probe.py: reason 501 and 40,000 refused with no file change; reason 500 accepted.
- Hand-edited 40 KB-field log line: entry fields all bounded (200 / 500 / 1500-char snippets), list 7,960 chars, under 16,384.
- Test tests/test_v560_qa_rules.py:225 test_pluto_overlong_reason_refused_and_capped_in_view passes.
- Field table: every key of a compact entry is bounded; none uncapped.

## Advisory Notes
- F2-F5 (round 3, advisory): not reachable via the API (lock-less module calls, module-level actor check, lock timeout, snippet cut).
- F6 (new, advisory): _compact assumes list-of-dict edits; a hand-edited non-object item would fail kanban_qa start. Only reachable by hand-editing the log.

Board rules: QA.md sha256:1ea6f4b72041 (read only).

Verdict: PASS
