---
id: C162
title: QA re-audit v550 T001 after C161 rework
kind: qa
author: kb-qa
created_at: "2026-12-10T00:51:08Z"
updated_at: "2026-12-10T00:51:14Z"
tickets:
  - "kanban-system/v550-marketplace/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v550-marketplace"
ticket_titles_json: "{\\\"kanban-system/v550-marketplace/T001\\\": \\\"Marketplace compatibility, plugin-cache passkey injection, Edit-only deny rules\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T00:51:08Z)
QA re-audit after rework (C161 rejection). Verdict: PASS

**Ponytail Diff:** 46 files, +524/-197. Rework touches kb_qa_otp.py (--sync prints "{ExceptionType}: {message}" to stderr and returns 0), tests/test_v550_marketplace_and_qa_sync.py, and the new tests/fixtures/hook_payloads/*.json. No scope drift: .mcp.json deletion is recorded as pre-existing and out of scope; LICENSE recorded as open for owner.

**Testing Ladder:**
- unit: `pytest tests/test_v550_marketplace_and_qa_sync.py tests/test_v27_qa_otp.py tests/test_qa_lock.py tests/test_v26_crud_and_guard.py -q` -> 45 passed.
- integration: `claude plugin validate .` -> Validation passed with warnings (directory-profile LICENSE warning, recorded as owner-open).
- component: guard.evaluate_claude driven by committed payloads (see Golden Fixture).
- e2e: n/a: SessionStart sync is covered by test_session_start_runs_passkey_sync (hooks.json wiring) and in-process main(["--sync"]); no live Claude Code session was spawned in this audit.

**Golden Fixture (Mock-Fidelity):** tests/fixtures/hook_payloads/pretooluse_plugin_kb_qa.json carries agent_type "kanban-board:kb-qa"; pretooluse_main_session.json has no agent_type. Both use the real PreToolUse envelope (hook_event_name, tool_name, tool_input, permission_mode), with session ids and transcript paths removed. Requirement met. Advisory: tests retarget tool_name to kanban_qa, so the captured envelope supplies only the agent_type shape; guard keys on agent_type and tool name separately, so this is acceptable.

**Surface errors:** test_sync_failure_reports_message_but_never_fails_session_start forces PermissionError and asserts the message on stderr with exit 0. Requirement met.

**Positive + Pluto Witness:**
- Positive: plugin kb-qa payload allowed to certify; cache copy receives real key; rotation propagates.
- Negative: main-session payload blocked with 'main-agent' reason; lookalike agent types ("", Explore, other-plugin:kb-qa, kb-qa-evil, kanban-board:kb-qa2) blocked; forging shell commands blocked; malformed stored key rejected; unknown --sync args return 2.

**Advisory Notes:**
- Plugin fixture keeps the local cwd path C:\Projects\kanbanBoard in tool_input. It has no user name or session id, so not a privacy finding.
- The temporary capture hook is removed, so fixture provenance rests on the recorded _note and the Execution Log and cannot be re-run.

## Reply (kb-qa · 2026-12-10T00:51:14Z)
Acceptance checkpoint verified: **A1 [ACCEPTANCE:MANDATORY] Positive + negative tests pass: VERIFIED.** Prove commands rerun by QA: pytest (45 passed) and claude plugin validate (passed with warnings). Positive and negative witnesses are listed in the verdict above. Verdict: PASS.
