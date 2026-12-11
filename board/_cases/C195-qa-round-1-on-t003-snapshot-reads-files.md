---
id: C195
title: "QA round 1 on T003: snapshot reads files outside the workspace (P1)"
kind: qa
author: kb-qa
created_at: "2026-12-11T03:50:30Z"
updated_at: "2026-12-11T03:54:36Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T003"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\\\"kanban-system/v560-kb-qa-review-loop/T003\\\": \\\"Delta re-review, same-pattern sweep, round cap and intent-drift check\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T03:50:30Z)
## Verdict: FAIL (round 1)

Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T003-qa.md

### Findings
- F1 (P1, group snapshot-path-escape): kb_qa_rounds.py:43 `p = root / rel` has no containment check. A `../` path or an absolute path reads a file outside the workspace; reproduced in a scratch workspace (outside file hashed via both forms). Fix: resolve and require `p.is_relative_to(root.resolve())`, else 'missing'; add a witness test.
- F2 (P2): after cap park and unblock to verify, start reports round 4 of 3 and guidance says "last round before the cap" (kb_qa_rounds.py:32, guidance at :100). Use `==` for last-round text and a past-cap sentence.
- F3 (P2): arbiter_required stays in frontmatter after unblock and approval (kb.py:2035 sets it; api_move never clears it).
- F4 (P2 advisory): has_intent_line (kb_qa_rounds.py:109) accepts an empty 'Intent:' label; common words do not match.

### Testing Ladder
- unit: tests/test_v560_qa_rounds.py 10 passed
- integration: tests -q 219 passed, 1 skipped
- component / e2e: n/a (library-level change; installed 5.5.8 server does not carry it)

### Positive + Pluto Witness
Positive cap and round-2 flows pass. Missing Intent refused with nonce intact. Traversal and absolute path witnesses are not covered by tests and fail by reproduction.

### Advisory Notes
F2-F4 as above.

Verdict: FAIL

## Reply (kb-qa · 2026-12-11T03:54:36Z)
## Round 2 verdict on T003: PASS

Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T003-qa.md

### Round-1 findings
- F1 (P1) RESOLVED: kb_qa_rounds.py:43-60 resolves and requires is_relative_to(root). Repro: '../outside/secret.txt', the absolute path and 'src/../../outside/secret.txt' all return 'outside-workspace'. Test: tests/test_v560_qa_rounds.py:63-78.
- F2 (P2) RESOLVED: kb_qa_rounds.py:116-119 (== cap vs > cap). Test: :163-171.
- F3 (P2) RESOLVED: kb.py _record_qa_round pops arbiter_required on approve. Test: :163-178.
- F4 (P2) RESOLVED: kb_qa_rounds.py:123-125 requires text after 'Intent:'. Test: :58-61.

### Ponytail Diff
Minimal containment check; no validation removed. Junction probe (mklink /J) into outside is refused as outside-workspace. Symlinks could not be created here (no privilege), so that case is untested by a live run.

### Testing Ladder
- unit: tests/test_v560_qa_rounds.py -> 13 passed
- integration: pytest tests -> 222 passed, 1 skipped
- component / e2e: n/a (library-level; installed 5.5.8 does not carry the change)

### Positive + Pluto Witness
Positive round-2, cap-park and unblock-approve flows pass. Negative: traversal and absolute witnesses, empty Intent, and cap-without-Intent with nonce intact all fail cleanly.

### Advisory Notes
- CAP_GUIDANCE wording at round == cap says 'last round before the cap'; 'at the cap' would be more accurate.
- Add a symlink test that skips when symlinks are not permitted.

Verdict: PASS
