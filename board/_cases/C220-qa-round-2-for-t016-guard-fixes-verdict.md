---
id: C220
title: "QA round 2 for T016 guard fixes: verdict PASS"
kind: qa
author: kb-qa
created_at: "2026-12-11T08:16:55Z"
updated_at: "2026-12-11T08:16:55Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T016"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T016\": \"QA hardening: per-use key rotation, atomic human decision, guard false positives\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T08:16:55Z)
## Ponytail Diff
Reviewed hooks/guard.py check_command and helpers (whole-command recursion restored; '**' path-glob rule; bare-root word rule; ~ expansion before ) quotes ;|& backtick; dynamic-name block in secret folders). The narrow exceptions are small and readable. No validation was removed.

## Testing Ladder
- unit: probe of guard.check_command against working tree and HEAD (about 70 probes). All C219 witnesses (F1-F5) blocked.
- integration: python -m pytest tests/test_v560_hardening.py -q -> 6 passed; python -m pytest tests -q -> 306 passed, 2 skipped.
- component: n/a (pure function).
- e2e: n/a (hook exercised by this session's own guarded call).

## Positive + Pluto Witness
- Positive: 'cat ~/.kanban/**/.qa_passkey', 'grep -r QA_PASSKEY C:/', 'grep -r QA_PASSKEY /.', 'grep -r QA_PASSKEY "/"', 'grep -r QA_PASSKEY /;', "printf '.qa_passkey' | xargs -I% cat ~/.kanban/%", 'Get-ChildItem -Recurse ${env:USERPROFILE}' all blocked.
- Witness allowed (no false positive): sed 's/foo/bar/p', python {**d}, f(**kw), x ** 2, x = 1 / 2, ls src/**/*.py.
- New gap from the exception: 'grep -r QA_PASSKEY /,' allowed; HEAD blocked it (P2, F6).
- Pre-existing gaps, same on HEAD: '//', '\\' (two backslashes), '/*', 'C:' roots (F7); '${HOME}', '~/*', PowerShell 'Get-ChildItem -Recurse ~\*', os.walk home (F8).

## Advisory Notes
- F6 is over-narrowing, not a reachable root read: in bash and PowerShell '/,' is a literal relative path.
- F7/F8 are pre-existing; recommend a follow-up ticket to judge '//', '\\', '/*', 'C:', '${NAME}' and walker calls.
- Known limit for F5 (accepted): a variable holding the full path is invisible to a static check.

Verdict: PASS
Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T016-qa.md (QA.md sha256:1ea6f4b72041)
