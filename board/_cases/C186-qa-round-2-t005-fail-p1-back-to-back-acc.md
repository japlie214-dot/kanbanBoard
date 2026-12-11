---
id: C186
title: QA round 2 T005 - FAIL P1 (back-to-back accented-punctuation runs rewritten)
kind: qa
author: kb-qa
created_at: "2026-12-11T02:12:51Z"
updated_at: "2026-12-11T02:12:51Z"
tickets:
  - "kanban-system/v556-mcp-stdio-utf8/T005"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v556-mcp-stdio-utf8"
ticket_titles_json: "{\"kanban-system/v556-mcp-stdio-utf8/T005\": \"Mojibake repair script (round 2: no false positives on accented letter + punctuation)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T02:12:51Z)
## Verdict: FAIL (P1 -> build)

### Ponytail Diff
- scripts/repair_mojibake.py:107-109 touch rule: a 3-byte span with a non-E2 lead is kept when a neighbour span touches it. Two accented letters each followed by two cp1252 punctuation marks, back to back, all touch, so the legit text is rewritten.

### Testing Ladder
- unit: tests/test_v556_repair_mojibake.py -> 11 passed; full suite -> 178 passed.
- integration (CLI dry run on real board): Would repair 344 sequence(s) in 94 file(s). Identical to round 1. No skip lines. Nothing written.
- component / e2e: n/a: repair is a pure text function plus a CLI; covered by the CLI dry run above.

### Positive + Pluto Witness
- FAIL: e-grave + curly quotes twice back to back -> two CJK chars (repaired=2). Same for c-cedilla x3, i-diaeresis guillemets x2, e-acute + copyright x2.
- PASS: the 5 round-1 witnesses (spaced/single forms), e-acute + ellipsis x2, a-grave + em dash x2, e-acute + e-grave + right quote: all unchanged.
- Dry-run totals match round 1 (344 in 94 files).

### Advisory Notes
- Legit A-circumflex + pound or copyright (2-byte) text is rewritten (rare). kb.py signature (lines 262-278) covers ref plus evidence SHA-256 only, so repairing board text does not invalidate QA signatures.

Evidence: evidence/kanban-system/v556-mcp-stdio-utf8/T005-qa.md (ASCII). Verdict: FAIL (P1 -> build).
