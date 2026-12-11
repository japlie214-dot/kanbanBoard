---
id: C181
title: "T001 QA v5.5.5: hook stdout ASCII-only, cp1252 regression test PASS"
kind: qa
author: kb-qa
created_at: "2026-12-11T00:44:24Z"
updated_at: "2026-12-11T00:44:24Z"
tickets:
  - "kanban-system/v555-hook-utf8/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v555-hook-utf8"
ticket_titles_json: "{\"kanban-system/v555-hook-utf8/T001\": \"Identity hook emits ASCII-safe JSON so cp1252 stdout can't crash it; release v5.5.5\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T00:44:24Z)
## Ponytail Diff
- kb_identity_hook.py:277-278: `json.dumps(out, ensure_ascii=False)` -> `json.dumps(out)`. Only stdout write in the hook. Minimal, no validation removed.
- Version 5.5.4 -> 5.5.5 across plugin.json, .claude-plugin/plugin.json, marketplace.json (version, plugins[0].version, ref v5.5.5), mcp_server.py, viewer.py, shell.js, test version tuples. Remaining 5.5.4 hits are historical.
- Unrelated working-tree churn (board logs, snowball, memberberries, deckspec) is outside the ticket's files list.

## Testing Ladder
- unit: n/a: single-line serialization change, covered by the subprocess test.
- integration: `pytest tests/test_v500_identity_and_hooks.py -q -k test_07` -> 1 passed.
- component: `pytest tests -q` -> 154 passed (exit 0).
- e2e: `claude plugin validate .` -> Validation passed with warnings (hosts not declared; LICENSE_MISSING only under --profile directory, pre-existing).

## Positive + Pluto Witness
- Positive: real hook under PYTHONIOENCODING=cp1252 exits 0, stdout is pure ASCII, JSON round-trips the U+2192/U+2194 text.
- Pluto: unpatched ensure_ascii=False under cp1252 exits non-zero with UnicodeEncodeError, so the test would catch a revert.

## Advisory Notes
- Tag v5.5.5 must exist at release time (release step).
- LICENSE_MISSING for the directory profile is pre-existing, out of scope.

Evidence: evidence/kanban-system/v555-hook-utf8/T001-qa.md

Verdict: PASS
