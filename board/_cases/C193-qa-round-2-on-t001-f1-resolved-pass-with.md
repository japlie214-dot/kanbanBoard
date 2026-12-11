---
id: C193
title: "QA round 2 on T001: F1 resolved, PASS with advisory notes"
kind: qa
author: kb-qa
created_at: "2026-12-11T03:34:42Z"
updated_at: "2026-12-11T03:34:42Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T001\": \"Structured QA findings in kanban_qa approve/reject\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T03:34:42Z)
## Ponytail Diff
- Raw git diff of kb.py, kb_history.py, kb_qa_metrics.py, mcp_server.py, tests/test_v560_qa_metrics.py, plus new kb_qa_findings.py and tests/test_v560_qa_findings.py. Minimal (114 insertions, 24 deletions tracked); no validation, error handling, or nonce/passkey check removed.
- Round 1 F1 resolved: kb.py:1350-1352 ignores owner 'kb-qa' unless caller_is_qa; kb_qa_findings.is_qa_verdict used by next_round and kb_qa_metrics.qa_rounds.
- Legacy reject check: api_qa_reject always prefixes "[QA REJECTED] ". Real history: 67 kb-qa verify -> build entries, all prefixed; 0 kb-qa verify -> blocked. No real verdict missed.

## Testing Ladder
- unit: pytest tests/test_v560_qa_findings.py -q -> 14 passed
- integration: pytest tests -q -> 203 passed, 1 skipped
- component: n/a (no UI)
- e2e: n/a (installed 5.5.8 server; MCP path covered by test_mcp_passes_findings_and_reports_round)
- dry metrics (read-only kb_qa_metrics.py): 223 rounds, 66 rejections, tickets_audited 161. Raw history 225/67; gap is non-live ticket kanban-system/identity/T014 (excluded by design, F4).

## Positive + Pluto Witness
- Positive: reject -> verify -> approve gives qa_round 1 then 2 (test_reject_then_approve_records_rounds_and_findings).
- Negative: worker verify -> blocked not a round (test_worker_blocking_from_verify_is_not_a_qa_round); P2-only reject refused with nonce intact; blocking approve refused; legacy kb-qa verify -> blocked without marker not a verdict; seeded mislabel in test_v560_qa_metrics not counted.

## Advisory Notes
- F2 (P2): kb.py near 1369 swallows history write errors in api_move; a verdict can vanish and round numbers can repeat. Surface the error.
- F3 (P2): agent_id is worker-supplied (mcp_server.py:561,582); a worker can forge the legacy '[QA REJECTED]' marker by passing agent_id 'kb-qa'. Metrics integrity only; gating unaffected.
- F4 (P2): metrics exclude non-live tickets (T014); document scope.
- F5 (P2): kb.py near 2056 unchecks acceptance outside board_lock (pre-existing).
- None of F2-F5 is blocking.

Full evidence: evidence/kanban-system/v560-kb-qa-review-loop/T001-qa.md

Verdict: PASS
