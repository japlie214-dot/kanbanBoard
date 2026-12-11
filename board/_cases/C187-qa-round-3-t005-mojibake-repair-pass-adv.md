---
id: C187
title: QA round 3 - T005 mojibake repair PASS (advisory notes)
kind: qa
author: kb-qa
created_at: "2026-12-11T02:18:20Z"
updated_at: "2026-12-11T02:18:20Z"
tickets:
  - "kanban-system/v556-mcp-stdio-utf8/T005"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v556-mcp-stdio-utf8"
ticket_titles_json: "{\"kanban-system/v556-mcp-stdio-utf8/T005\": \"Mojibake repair script (round 2: no false positives on accented letter + punctuation)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T02:18:20Z)
## Ponytail Diff
- scripts/repair_mojibake.py: SAFE_LEADS = {C2, C3, E2, F0} are repaired; every other lead is counted as uncertain (repair_once, run()). The adjacency rule is gone. Diff is minimal and matches the round-3 description.
- run() reports "Left alone: N uncertain sequence(s) in M file(s)" with a per-file list and returns res["uncertain"]. Only rewritten with --aggressive.

## Testing Ladder
- unit: `python -m pytest tests/test_v556_repair_mojibake.py -q` -> 12 passed.
- integration: `python -m pytest tests -q` -> 179 passed.
- component: CLI dry run on the real board -> "Would repair 343 sequence(s) in 93 file(s)". Uncertain: 1 sequence in 1 file (_cases/C048-...). Nothing written.
- e2e: n/a: the repair script is a local CLI; the dry run above is the live wired path.

## Positive + Pluto Witness
- Round-1 and round-2 witnesses, and CAF + E-acute + ellipsis: unchanged (repaired=0).
- Back-to-back e-grave/c-cedilla/i-diaeresis/e-acute + punctuation, 2x and 3x: unchanged. This was the round-2 P1; it is fixed.
- Real mojibake on safe leads still repaired: emoji (F0), em dash and curly quote (E2), e-acute (C3).
- Adversarial safe-lead probes: Icelandic eth words, eth + ellipsis + quote, lone E2 pair: unchanged.
- Known limitation: legit A-circumflex/A-tilde + one symbol (pound, copyright, degree) is rewritten. Judged acceptable as rare in real text.

## Advisory Notes
- P2: uncertain report gives file and count but not the sequence or line. Suggest a sample line.
- P2: 344 in 94 files (round 2) became 343 in 93 files (round 3); the output does not explain which file dropped out.
- P2: quoting mojibake in board prose would be rewritten by --apply; backups exist.

## Verdict: PASS
Evidence: evidence/kanban-system/v556-mcp-stdio-utf8/T005-qa.md (round 3, overwrites round 2).
