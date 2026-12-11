---
id: C184
title: "QA verdict T002: metrics baseline (PASS)"
kind: qa
author: kb-qa
created_at: "2026-12-11T01:45:14Z"
updated_at: "2026-12-11T01:45:14Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T002"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T002\": \"QA eval from past rejects + metrics baseline\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T01:45:14Z)
## Verdict: PASS

**Prove:** `pytest tests/test_v560_qa_metrics.py -q` 7 passed; `pytest tests -q` 161 passed.

**Ponytail Diff:** `kb_qa_metrics.py` is read-only and reuses `kb.api_list`, `kb.parse_frontmatter`, `kb_history.read_history`. Round = kb-qa verdict from verify (`kb_qa_metrics.py:27-37`). Manual approval since-window matches the real approval time (`kb.py:2063`). MCP branch (`mcp_server.py:435-440`) and viewer route (`viewer.py:630-637`) return 400/is_error on bad `since`. `package.py` ships the module and the dist contains it.

**Testing Ladder:** unit PASS, integration PASS (CLI subprocess on real history), component PASS (MCP handler plus live HTTP viewer), e2e n/a (board panel deferred). Live board sanity: 155 tickets audited, no exceptions.

**Positive + Pluto Witness:** positive histogram `{1:1, 3:1}`, max 3. Negative: `since=not-a-date` raises ValueError, MCP is_error, HTTP 400. Boundary: worker pull-back from verify is not a round. Empty board returns None shares.

**Advisory Notes:** median float cosmetic (`2.0`); unparseable history ts counted in-window (`kb_qa_metrics.py:45`); plan T002a's `blocked_by_cap` and `evals/qa/baseline.json` not generated (not in this ticket's A1). Evidence: `evidence/kanban-system/v560-kb-qa-review-loop/T002-qa.md`.
