---
id: C219
title: "QA round 1 for T016: guard per-segment split regresses recursive secret-folder checks"
kind: qa
author: kb-qa
created_at: "2026-12-11T08:08:12Z"
updated_at: "2026-12-11T08:08:12Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T016"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T016\": \"QA hardening: per-use key rotation, atomic human decision, guard false positives\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T08:08:12Z)
## Ponytail Diff
- kb.py api_move: pop_meta/set_meta applied in the same locked write (kb.py:1430-1433). api_human_decide uses them (kb.py:2706-2720). Correct. Not reachable from kanban_move (mcp_server.py:612-624) or the CLI.
- hooks/guard.py check_shell: recursion and path tokens now per segment split on && || ; | newline (hooks/guard.py:262-267). This is the regression.

## Testing Ladder
- unit: pytest tests/test_v560_hardening.py -> 6 passed.
- full: pytest tests -q -> 306 passed, 2 skipped.
- e2e/integration: n/a (pure guard function, probed through guard.evaluate_claude and check_command).
- component: n/a.
- probe vs HEAD: 5 bypasses of the recursive secret-folder check that HEAD blocked (F1-F3): echo ~ | xargs grep -r; echo ~ | xargs find; printf dir | xargs grep -r; 'C:\Users\x' | Get-ChildItem -Recurse; grep -r X "x;y" ~ and a PowerShell backtick-newline before ~. Two further pre-existing bypasses (F4 $(echo ~), F5 placeholder path) are recorded as pre_existing.

## Positive + Pluto Witness
- Positive: sed-with-slash and Python ** / division examples pass (sed+grep -r, python -c print(1/2)).
- Witness still blocked: grep -r on home, rg on the secret dir, cd ~ ; rg, find /, direct secret file read.
- Witness now passing that must block: see F1-F3.
- Acceptance A1 (MANDATORY, real recursive reads still blocked): NOT MET.

## Advisory Notes
- Backslash-newline witness blocked only incidentally (lone backslash token resolves to root).
- Passkey rotation stays deferred to the user.

Verdict: FAIL
QA.md sha256:1ea6f4b72041
Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T016-qa.md
