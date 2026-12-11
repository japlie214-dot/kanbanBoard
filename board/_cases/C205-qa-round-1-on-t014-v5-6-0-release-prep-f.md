---
id: C205
title: QA round 1 on T014 - v5.6.0 release prep - FAIL (F1 personal data)
kind: qa
author: kb-qa
created_at: "2026-12-11T05:23:44Z"
updated_at: "2026-12-11T05:23:44Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T014"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T014\": \"Release v5.6.0: guard covers PowerShell, QA.md notebook, structured QA rounds\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T05:23:44Z)
## QA verdict: FAIL (round 1)

Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T014-qa.md

### Ponytail Diff
- All shipped version strings are 5.6.0 (plugin.json, marketplace.json x2 + ref, mcp_server.py SERVER_VERSION, viewer.py 4 places, shell.js). Test tuples extended in 6 files.
- hooks/hooks.json matcher includes PowerShell|Grep|Glob.
- dist/kanbanBoard.plugin matches the current tree byte-for-byte (CRLF normalised) for the touched modules, including kb_qa_findings.py, kb_qa_rounds.py, kb_qa_rules.py.
- Release notes spot-checked against code (guard, QA.md, round cap, sha256): match.
- Metrics table matches kb_qa_metrics.py output and evals/qa/baseline.json.

### Testing Ladder
- unit/integration: python -m pytest tests -q -> 256 passed, 2 skipped. PASS
- claude plugin validate . -> passed with warnings (pre-existing). PASS
- component/e2e: n/a (release prep, no new UI or install path).

### Positive + Pluto Witness
- Positive: version, dist, metrics checks pass.
- Witness: templates/kb-qa.md holds only the __QA_PASSKEY__ placeholder. No passkey literal in the working tree or git history. No secret or nonce file in git status.
- Witness: the PreToolUse guard blocked two QA shell commands; behaviour correct.

### Advisory Notes
- git LF/CRLF warnings on many files; consider .gitattributes before tagging.
- Untracked board/_cases and board/QA.md were scanned for passkey and personal paths only.

### Findings
- F1 [P1, privacy, REJECT]: Windows user-profile name appears in absolute paths in files the commit will include: board/_logs/2026-12-11.jsonl lines 54, 117, 237 and evidence/kanban-system/v560-kb-qa-review-loop/T008-qa.md line 32. Fix: replace the profile prefix with a placeholder in those lines, or keep the log delta out of the commit. Re-run QA after the fix.

Verdict: FAIL
