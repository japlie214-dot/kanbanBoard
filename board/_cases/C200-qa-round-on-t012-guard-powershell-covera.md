---
id: C200
title: "QA round on T012: guard PowerShell coverage bypassed (FAIL)"
kind: qa
author: kb-qa
created_at: "2026-12-11T04:49:40Z"
updated_at: "2026-12-11T04:49:40Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T012"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T012\": \"Polish: diagram.html atomic write, identity files LF, kb_fs chmod comment\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T04:49:40Z)
## Ponytail Diff
- guard.py: SHELL_TOOLS shares check_command; Grep/Glob check secret names only; Write/Edit QA.md message. Hooks matcher adds PowerShell|Grep|Glob. Polish edits reviewed, no defects.

## Testing Ladder
- unit: tests/test_v560_polish.py -> 8 passed, 1 skipped (symlink test skipped, WinError 1314, not verified here)
- integration: pytest tests -> 250 passed, 2 skipped
- component: guard.evaluate_claude with crafted payloads (no real board or secret file touched)
- e2e: n/a (installed hook is 5.5.8)

## Positive + Pluto Witness
- Positive: literal absolute board path, $env:USERPROFILE board path, agents/kb-qa.md by name, Grep/Glob on .qa_passkey, Write to absolute board QA.md -> all BLOCK.
- Pluto: git status, pytest, normal Grep/Glob -> ALLOW.
- Witnesses that pass through: relative `board\QA.md` (PowerShell and Bash), `Get-Content ('kanban'+'Board')+...`, backtick escapes, `.qa_pass?ey` wildcard, `Select-String -Path ~\.claude\agents\*` (reads passkey file), `-EncodedCommand`, Edit relative `board/QA.md`, Read `board/QA.md`.

## Findings
- F1 (P1) hooks/guard.py:88-97 raw regex, no PowerShell normalization or relative path resolution.
- F2 (P1) guard.py:91-95 wildcard and -EncodedCommand reach agents/kb-qa.md (passkey) through a shell.
- F3 (P1) guard.py:117-120 Edit/Write relative board/QA.md not protected.
- F4 (P2, pre-existing) guard.py:33-36 Read/Grep of board/ not blocked; docstring says it is.
- F5 (P2) tests cover only literal forms.
- F6 (P2) symlink containment test skipped here; unverified.

## Advisory Notes
- Rule 1 (agent_type kb-qa) and the server passkey limit F2 impact but do not excuse a passkey reachable from a shell.

## Verdict: FAIL
Reject to build. Minimal fix: normalize shell commands (backtick, quote concat, $env:, ~, relative paths against cwd, base64 -EncodedCommand decode), block wildcard/agents paths, resolve Write/Edit paths before protected-path match, add tests for each witness. Full detail in evidence/kanban-system/v560-kb-qa-review-loop/T012-qa.md.
