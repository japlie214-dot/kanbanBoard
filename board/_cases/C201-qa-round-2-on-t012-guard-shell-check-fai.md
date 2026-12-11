---
id: C201
title: "QA round 2 on T012: guard shell check - FAIL (P1 x4)"
kind: qa
author: kb-qa
created_at: "2026-12-11T05:01:56Z"
updated_at: "2026-12-11T05:01:56Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T012"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T012\": \"Polish: diagram.html atomic write, identity files LF, kb_fs chmod comment\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T05:01:56Z)
## Ponytail Diff
- hooks/guard.py: _command_variants (line 109), check_command (156), wildcard guard (144-153), Grep/Glob branch (211-226). Shape is reasonable; the gaps are in what the checks look at, not in the normalization.
- Hypotheses: directory-level reads of the agents folder (H1), depth/non-qa wildcards (H2), name-only board check (H3), routine commands blocked by raw name patterns (H4), *-qa.md wildcards blocked (H5). H1, H2, H4, H5 confirmed.

## Testing Ladder
- unit: pytest tests/test_v560_polish.py -q -> 11 passed, 1 skipped (symlink, WinError 1314)
- integration: pytest tests -q -> 253 passed, 2 skipped
- component: guard.evaluate_claude with crafted payloads via python -S (34 cases, no real board or secret read): 14 bypass probes, 5 positive controls, 7 routine-work probes
- e2e: n/a (installed hook; 5.6 matcher verified statically only)

## Positive + Pluto Witness
- Positive: all C200 witnesses blocked in PowerShell and Bash; relative Write/Edit to board/QA.md blocked.
- Pluto: 14 everyday commands allowed in both shells (test passes).
- Negative (findings):
  - F1 (P1) grep -r QA_PASSKEY ~/.claude/agents, rg QA_PASSKEY ~/.claude, Select-String on ~/.claude/agents, Get-ChildItem ~/.claude/agents | Get-Content, Grep path=agents: all ALLOW. Returns kb-qa.md content (passkey holder). Guard: hooks/guard.py:211-226 and 156-181.
  - F2 (P1) cat ~/.claude/*/*.md, find ~/.claude -name '*.md' -exec cat, Get-ChildItem ~/.claude -Recurse -Filter *.md | Get-Content: ALLOW. Wildcard check (hooks/guard.py:144-153) only sees the last segment.
  - F3 (P2, low) 8.3 name KANBAN~1 and relative board/QA.md from a clone with another folder name: ALLOW. Board check is name-based.
  - F4 (P1, false positive) git diff -- templates/kb-qa.md, grep -rn 'kb-qa.md' docs, grep -n '\.qa_passkey' hooks/guard.py: BLOCK. Raw patterns at hooks/guard.py:49 and 52.
  - F5 (P1, false positive) cat evidence/.../*-qa.md, ls *-qa.md, Grep glob *qa*, git log -- '*qa*': BLOCK. Qa-name clause at hooks/guard.py:151 applies to kb-qa.md too.
  - F6 (P2) symlink test still skipped here; code reading of kb_qa_rounds.snapshot is correct.

## Advisory Notes
- templates/kb-qa.md is readable via Read (not confirmed to hold passkey text; not read).
- Live hook blocked one Bash call naming kb-qa.md during this audit; not retried.
- Fix list with minimal patches is in evidence/kanban-system/v560-kb-qa-review-loop/T012-qa.md.

Verdict: FAIL
