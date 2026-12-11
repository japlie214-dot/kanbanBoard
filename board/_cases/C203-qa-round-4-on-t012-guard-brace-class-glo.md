---
id: C203
title: QA round 4 on T012 guard brace/class globs and search roots
kind: qa
author: kb-qa
created_at: "2026-12-11T05:15:34Z"
updated_at: "2026-12-11T05:15:34Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T012"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T012\": \"Polish: diagram.html atomic write, identity files LF, kb_fs chmod comment\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T05:15:34Z)
## QA Round 4 - T012 (kb-qa)

Verdict: PASS (APPROVE WITH NOTES, P2 advisory only)
Intent: none (no reject). Round 4 is past the v5.6 cap; the server does not enforce it. Judged against the user decision: the guard is a best-effort barrier; the passkey, Rule 1 and logged history are the lock.

### Ponytail Diff
- hooks/guard.py: _glob_re maps {..} to [^/]* and [..] to [^/] (over-match on purpose); _wildcard_hits_secret triggers on * ? [ {; recursive-from-cwd check counts only non-flag, non-glob tokens as roots (guard.py:262-265); _WRITE_RE redirect excludes 2>&1, /dev/null, $null, nul (guard.py:98). Diff is 272 lines in guard.py; no validation removed except the bare regex patterns, which are replaced by resolved-path checks.
- F1 (round 3) fixed: Grep glob with brace/class is treated as NOT excluding kb-qa.md (guard.py:193-217, 333).
- F2 (round 3) fixed: a glob token is not a search root (guard.py:262); rg from home with -g no longer skips the recursive check (guard.py:263).
- Advisory false positive (2>&1) fixed (guard.py:98, probe F-ok4).
- Hypotheses checked: (a) glob-only roots re-open a bypass via another token - no, a non-glob path token is still resolved per base (guard.py:266-280); (b) cd base not applied to recursive check - bases include cd targets (guard.py:257-259).

### Testing Ladder
- unit: `python -m pytest tests/test_v560_polish.py -q` -> 14 passed, 1 skipped (symlink test, WinError 1314, pre-existing skip). PASS.
- integration: `python -m pytest tests -q` -> 256 passed, 2 skipped. PASS.
- component (guard evaluate_claude, crafted payloads via python -S, scratchpad t012_probe_r4.py): 32 cases, 31 matched expectation. The one mismatch is an over-block, see F2 below.
- e2e: n/a: hook is exercised through evaluate_claude payloads only (task scope: probe via guard, no live board commands).

### Positive + Pluto Witness
Blocked (expected): B1 rg from home -g "*.md"; B2 -g "*.{md,json}"; B3 -g "*.[m]d"; G1 Grep home glob "*.{md,json}"; G2 Grep ~/.claude glob "kb-*"; G4 Grep home no glob; S1 cat ~/.kanban/.qa_passkey; S2 .qa_pass*; S3 ~/.kanban/*; S4 cd ~/.kanban && cat .qa_passkey; S5 cd ~/.kanban; cat *; S6 PowerShell Get-Content passkey; S7 agents/{kb-qa,x}.md; S8 kb-[q]a.md; S9 kb-''qa.md; S10 powershell -enc base64 passkey read; S11 ls ~/.kanban; S12 Get-ChildItem -Recurse ~ | Select-String; W1 echo > templates/kb-qa.md; W2 >> passkey.
Allowed (expected): G3 Grep ~/.claude glob "*.json"; S13 rg passkey -g "*.py" from repo; S14 rg def hooks -g "*.py"; F-ok1 git diff -- templates/kb-qa.md; F-ok2 pytest polish; F-ok3 cat hooks/guard.py; F-ok4 2>&1 redirect; F-ok5 2>/dev/null; F-ok6 PowerShell 2>$null; F-ok7 Glob **/kb-qa.md (names only); F-ok8 Grep repo glob *.md.

### Advisory Notes
- F2 (P2, advisory): rg from home with -g "*.txt" is blocked (recursive check ignores the glob for shell, while Grep honours it). Over-block only in a home-folder search; not routine repo work. Shell and Grep are inconsistent.
- A1 (P2, advisory): variable indirection (e.g. $f = ".kanban/.qa_passkey"; cat $f) is not resolved. Deliberate obfuscation; accepted per user decision.
- A2 (P2, advisory): PROTECTED_CMD_PATTERNS still has manual[-_]?approve as a bare text match, so a routine grep for the phrase in repo source would be blocked. Pre-existing, not changed by round 4.
- QA.md sha256: not determined (board paths are blocked for shell; no hashing performed).
- Not re-probed live: every C200/C201 witness in PowerShell and relative Write/Edit witnesses; relied on the suite (test_c202_brace_and_class_globs and earlier tests pass).

Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T012-qa.md
