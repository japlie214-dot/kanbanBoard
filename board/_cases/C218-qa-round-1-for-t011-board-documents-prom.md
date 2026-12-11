---
id: C218
title: "QA round 1 for T011: board documents prompts and lint"
kind: qa
author: kb-qa
created_at: "2026-12-11T08:00:21Z"
updated_at: "2026-12-11T08:00:21Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T011"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T011\": \"Teach agents when to write project.md, epic.md and QA.md\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T08:00:21Z)
## Ponytail Diff
kb_doc_hints.py is small and pure; the reviewer-hint path is wrapped so it cannot change the reject verdict. Hunks in kb.py that belong to T004/T009 were not audited here.

## Testing Ladder
- unit: tests/test_v560_board_docs.py HintUnitTests: PASS
- integration: HintFlowTests via mcp_server.handle_tool_call on a temp board: PASS
- Prove: pytest tests/test_v560_board_docs.py -> 8 passed; pytest tests -> 300 passed, 2 skipped
- component: n/a (no UI). e2e: n/a (in-process MCP handler is the wired boundary)

## Positive + Pluto Witness
- Positive: move to verify adds the Builder note; third test-fidelity rejection adds the Reviewer note; epic_complete adds next_step; lint clears once project.md has a Verify section.
- Pluto: no Builder note on move to build; no Reviewer note on rejections 1-2 or on unstructured; suppressed when Reviewer notes name the category; no next_step on epic_reopen.

## Advisory Notes
F1 to F5 (all P2): clean lint prefix (mcp_server.py:471); lint tests miss the MCP view; verify-heading regex misses "Test commands" / "Running tests" (kb_doc_hints.py:17); lint_docs reads without a guard (kb_doc_hints.py:79, 87); Builder-note hint for a missing QA.md omits content on write (kb_doc_hints.py:26). Reviewer hint costs about 1.3 s per reject on a 300-ticket temp board (mcp_server.py:395).

Verdict: PASS (approve with notes). Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T011-qa.md. QA.md sha256:1ea6f4b72041.
