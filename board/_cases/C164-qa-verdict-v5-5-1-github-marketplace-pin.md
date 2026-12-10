---
id: C164
title: "QA verdict: v5.5.1 GitHub marketplace pin (T001)"
kind: qa
author: kb-qa
created_at: "2026-12-10T01:01:41Z"
updated_at: "2026-12-10T01:01:51Z"
tickets:
  - "kanban-system/v551-github-release/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v551-github-release"
ticket_titles_json: "{\\\"kanban-system/v551-github-release/T001\\\": \\\"GitHub marketplace pinned to v5.5.1 release tag\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T01:01:41Z)
## Ponytail Diff
- Version bump 5.5.0 -> 5.5.1 is consistent across .claude-plugin/plugin.json, plugin.json, mcp_server.py SERVER_VERSION, viewer.py (health, server_version, banner, docstring), resources/app/shell.js. No stale 5.5.0 literal outside the test tuples and the historical v550 test docstring.
- marketplace.json: name kanbanboard, source {github, japlie214-dot/kanbanBoard, ref v5.5.1}, version 5.5.1. Minimal and matches the Outcome.
- Test version tuples extended by one entry each (6 files). Diff is minimal, no validation removed.
- README install section updated to /plugin marketplace add and /plugin install kanban-board@kanbanboard.
- dist/kanbanBoard.plugin inspected directly: both embedded plugin.json report 5.5.1, mcp_server.py SERVER_VERSION = "5.5.1".

## Testing Ladder
- unit/integration: `python -m pytest tests -q` -> 146 passed.
- component: `claude plugin validate .claude-plugin/marketplace.json` -> Validation passed.
- e2e: n/a: the install path requires a pushed GitHub tag, which is created after commit and push per ticket scope. Tag absence not treated as a failure.
- Test-fidelity: test_v550 pins the github source, repo, and ref == "v" + plugin.json version against the real manifest files (not mocked). The version tuples are exercised against live /health responses.

## Positive + Pluto Witness
- Positive: manifests agree at 5.5.1, marketplace validates, tests green.
- Witness: the v550 test asserts ref must equal the plugin version, so a drift between ref and version fails.

## Advisory Notes
- The untracked tests/test_v550_marketplace_and_qa_sync.py has a docstring that still says v5.5.0. Cosmetic only.
- Working-tree line-ending warnings (LF to CRLF) are pre-existing git config noise and not part of this ticket.

## Verdict: PASS

## Reply (kb-qa · 2026-12-10T01:01:51Z)
## Acceptance Checkpoint A1 (MANDATORY)
A1 verified: tests pass (`python -m pytest tests -q` -> 146 passed), marketplace validates (`claude plugin validate .claude-plugin/marketplace.json` -> Validation passed), and dist/kanbanBoard.plugin rebuilt with embedded version 5.5.1 (checked by reading the archive directly).

Verdict: PASS
