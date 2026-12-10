---
id: C175
title: "QA verdict: v554-qa-allow-rule T001 PASS"
kind: qa
author: kb-qa
created_at: "2026-12-10T03:22:26Z"
updated_at: "2026-12-10T03:22:26Z"
tickets:
  - "kanban-system/v554-qa-allow-rule/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v554-qa-allow-rule"
ticket_titles_json: "{\"kanban-system/v554-qa-allow-rule/T001\": \"install_qa_lock adds exact kanban_qa allow rule; release v5.5.4\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T03:22:26Z)
## Ponytail Diff
- scripts/install_qa_lock.py: `CLAUDE_ALLOW_RULES` is a single exact tool name, `mcp__plugin_kanban-board_kanban__kanban_qa`. No wildcard, no other kanban tool. Merge uses `dict.fromkeys([*allow, *CLAUDE_ALLOW_RULES])`, so existing `permissions.allow` entries are kept in order and repeat runs do not duplicate the rule. Non-list `allow` is coerced to `[]`. `deny` sync and `STALE_CLAUDE_DENY_RULES` handling are unchanged. Other top-level settings keys are preserved (`settings` dict is mutated, not rebuilt).
- Version strings: 5.5.3 -> 5.5.4 in .claude-plugin/plugin.json, plugin.json, marketplace.json (metadata.version, plugins[0].version). marketplace `source.ref` is `v5.5.4`, equal to "v" + plugin version. Remaining `5.5.3` hits are historical version tuples in tests (accepted-version lists) and old evidence files, which is expected.
- README: install note only. Accurate about the guard hook and passkey still gating.
- Shape is minimal. No validation or error handling was removed.

## Testing Ladder
- unit: `CLAUDE_ALLOW_RULES` exact-value test; merge-once across two runs with existing allow/deny/model keys preserved; add-when-no-permissions. Pass.
- integration: `install_claude_permissions_deny()` runs against a temp HOME with mocked `Path.home`, writing and re-reading real settings.json. Pass.
- component: n/a: <no UI or hook surface changed in this ticket>
- e2e: n/a: <installer runs only on the user's terminal; the test drives the real function against a real temp settings file>
- `python -m pytest tests -q` -> 153 passed.
- `claude plugin validate .` -> "Validation passed with warnings". The warnings are a LICENSE_MISSING note for the directory profile only, and hooks/mcpServers/skills network host declarations. None were introduced by this diff.

## Positive + Pluto Witness
- Positive: a fresh settings file gets `permissions.allow == ["mcp__plugin_kanban-board_kanban__kanban_qa"]`. An existing `["Bash(git status)"]` allow list becomes `["Bash(git status)", rule]`, and a second run leaves it unchanged.
- Negative: the test asserts the allow list is exactly one entry, so a wildcard such as `mcp__plugin_kanban-board_kanban__*` or any other kanban tool would fail `test_allow_rule_is_exact_kanban_qa_only`.
- Negative: `deny` entries such as `Bash(rm:*)` survive the merge, and the test asserts it.

## Advisory Notes
- The allow rule is a deliberate trade-off: calls to kanban_qa skip auto mode's safety check. The guard hook and server-side passkey remain the gate, as the ticket states. Consider noting the trade-off in the release notes.
- LICENSE_MISSING appears only under `--profile directory`. It is outside this ticket's scope.

Verdict: PASS
