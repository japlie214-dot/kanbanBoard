---
id: C202
title: "QA round 3 on T012: guard Grep brace/class globs and glob-token recursive bypass"
kind: qa
author: kb-qa
created_at: "2026-12-11T05:10:53Z"
updated_at: "2026-12-11T05:10:53Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T012"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T012\": \"Polish: diagram.html atomic write, identity files LF, kb_fs chmod comment\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T05:10:53Z)
## QA round 3 verdict: FAIL (P1, build)

Intent: NO. The diff does not yet do what ## Outcome says: Grep/Glob and shell reads of the QA secret folder are still reachable.
QA.md sha256:1ea6f4b72041

### Ponytail Diff
- hooks/guard.py (410 lines), hooks/hooks.json matcher, tests/test_v560_polish.py reviewed raw. Design is reasonable; gaps are in glob handling.

### Testing Ladder
- unit: pytest tests/test_v560_polish.py -> 13 passed, 1 skipped (snapshot symlink, WinError 1314).
- integration: pytest tests -> 255 passed, 2 skipped.
- component: crafted payloads via guard.evaluate_claude (no real secret or board files touched).
- e2e: n/a (needs live host).

### Findings
- F1 (P1): guard.py:318 glob_excludes uses a literal regex, so brace/class globs count as excluding kb-qa.md. ALLOW Grep path=~/.claude glob "*.{md,json}" pattern QA_PASSKEY; ALLOW glob "*.[mj]*". Fix: expand braces / treat [ ] as possibly matching.
- F2 (P1): guard.py:248 skips the home-rooted recursive check when any token looks like a path, and glob tokens count. ALLOW (cwd=home) `rg QA_PASSKEY -g "*.md"` and `rg -n QA_PASSKEY -g "*.{md,json}"`. Control: `rg QA_PASSKEY` from home is BLOCKED. Fix: ignore wildcard tokens when deciding an explicit root exists.
- F3 (P2, advisory): other clone folder name: `cat board/QA.md` and `echo x > board/T001.md` allowed from C:/Projects/kanban-board. Accepted as P2; KANBAN_BOARD_ROOT is the cover.
- F4 (P2, advisory): no guard-level symlink test here.
- F5 (P2, advisory): runtime-built paths (chr, getattr) are outside a text check, as the docstring says.

### Positive + Pluto Witness
- C200/C201 witnesses blocked in Bash and PowerShell; C201 false-positive list allowed; relative Write/Edit/Read blocked; B4 grep -rn, git diff -- templates/kb-qa.md, pytest -rA all allowed.
- Advisory P2: `cat templates/kb-qa.md 2>&1` blocked because the 2>&1 matches the write regex.

### Advisory Notes
F3, F4, F5 and the 2>&1 false positive. Non-blocking.

Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T012-qa.md
Verdict: FAIL
