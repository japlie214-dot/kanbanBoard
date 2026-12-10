---
id: C161
title: "QA verdict T001: FAIL (test-fidelity P1 x2)"
kind: qa
author: kb-qa
created_at: "2026-12-10T00:48:12Z"
updated_at: "2026-12-10T00:48:12Z"
tickets:
  - "kanban-system/v550-marketplace/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v550-marketplace"
ticket_titles_json: "{\"kanban-system/v550-marketplace/T001\": \"Marketplace compatibility, plugin-cache passkey injection, Edit-only deny rules\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T00:48:12Z)
## Ponytail Diff
- Diff is small and scoped: kb_qa_otp.py (+45), hooks/guard.py (+8/-2), hooks/hooks.json (+5), install_qa_lock.py (Write rules dropped, stale list stripped), package.py, marketplace.json, README, command frontmatter. Minimal shape; no validation removed.
- Scope note (advisory): package.py also drops `.mcp.json` from CORE_FILES. The file is already deleted in the working tree (pre-existing `D` in git status) and is not listed in the ticket Scope. Consistent, but undocumented.

## Testing Ladder
- Prove 1: `python -m pytest tests/test_v550_marketplace_and_qa_sync.py tests/test_v27_qa_otp.py tests/test_qa_lock.py tests/test_v26_crud_and_guard.py -q` -> 43 passed.
- Prove 2: `claude plugin validate .` -> Validation passed with warnings (LICENSE_MISSING for directory profile; advisory, not a local-install blocker).
- unit: n/a (covered by the pytest run above).
- integration: n/a: guard and SessionStart not driven through a live Claude Code session in this audit.
- component: n/a: the --sync path was not run unmocked (guard blocks agent shells from kb_qa_otp, so no bypass attempted).
- e2e: n/a: no captured hook payload available.

## Positive + Pluto Witness
- Positive: plugin-cache glob targets and `main(["--sync"])` tests pass; `kanban-board:kb-qa` accepted by guard in test.
- Negative: lookalikes ("other-plugin:kb-qa", "kb-qa-evil", "kanban-board:kb-qa2", "") blocked; malformed stored key rejected; `--sync` with bad args returns 2; shell forging commands blocked.

## Test-Fidelity Failures (P1)
1. Golden fixture: `tests/test_v550_marketplace_and_qa_sync.py:75` and the `GuardTests` block hand-write the hook payload `agent_type` string `"kanban-board:kb-qa"`. Guard parses this Claude Code schema value (`hooks/guard.py:19`, `:88`). No captured real hook payload or unmocked smoke run pins it. The namespaced value is an unverified assumption. Fix: capture a real PreToolUse payload from a plugin-namespaced kb-qa subagent run and commit it as a fixture under tests/fixtures/, then assert guard against that file.
2. Surface errors: `kb_qa_otp.py:179-180` swallows the exception and writes only `type(exc).__name__`, dropping the root-cause message. A SessionStart sync failure then gives no diagnosis. Fix: write `{type(exc).__name__}: {exc}` to stderr (keep returning 0 so the hook never breaks startup), and add a test that forces an exception and asserts the message appears.

## Advisory Notes
- `claude plugin validate` LICENSE_MISSING: add LICENSE or `license` in plugin.json before any directory submission.
- Document the `.mcp.json` removal from package.py in the ticket scope.

Verdict: FAIL
