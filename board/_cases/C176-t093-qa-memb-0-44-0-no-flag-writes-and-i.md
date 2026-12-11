---
id: C176
title: "T093 QA: memb 0.44.0 no-flag writes and id-only delete_pocket"
kind: qa
author: kb-qa
created_at: "2026-12-10T04:23:08Z"
updated_at: "2026-12-10T04:23:08Z"
tickets:
  - "memberberries/release/T093"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T093\": \"0.44.0: no confirmed flag, frictionless pockets, memb and pockets skills\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T04:23:08Z)
## Ponytail Diff
- `crates/memb/src/main.rs`: the `confirmed` gate is removed from `custom_write` and `call_inner`; a legacy key is dropped with `args.remove("confirmed")`. `curator_apply` keeps its preview gate (only the flag went). Schemas: `confirmed` removed from properties and required lists; `confirm` helper deleted. Minimal, no validation removed.
- `crates/memb/src/pockets.rs`: `confirmed()` replaced by `drop_legacy_confirmed()`. `delete_pocket` takes `id` only; `confirm_id` and `node_count` optional and still checked when given. With no count, the first store call reports the live count and the retry uses it. Caps, owner gates (`allow_create`, `allow_delete`), built-in refusals and form rules are untouched.
- Skills and package: `packages/cowork/skills/memb/SKILL.md` is a short introduction; `packages/cowork/skills/pockets/SKILL.md` is new and listed in `scripts/package.py` LAYOUTS for `memb.plugin`. Checked against code: tool names, argument names, caps (16 custom pockets, 20,000 nodes, 32 attached forms, 16 pockets in the trash), `PARTIAL` flags (`embed_offline`, `embed_pending`) all match. The word "note" for a node does not appear in either skill (node_rename test passes).
- CLI paths (`pocket_cli.rs`, restore, rollback, proposal apply typed confirmations) still send or require their own confirmations; `pocket_cli.rs` sends `confirmed: true` internally, which is now harmlessly dropped.

## Testing Ladder
- unit: n/a: no unit-level change; covered by integration rungs below.
- integration: `cargo test -p memb --test pocket_tools --test errors --test stdio --test node_rename` exit 0. pocket_tools 9/9, errors 13/13 (2 ignored probes), stdio 12/12, node_rename 3/3.
- component: `cargo clippy --workspace --all-targets -- -D warnings` exit 0.
- e2e: `python -I scripts/package.py --check` ok (marketplace entry 0.43.0, workspace 0.44.0); `python -I -m unittest discover -s scripts -p test_package.py` 10 tests OK.
- Temp stores only. The real store and the running memb.exe processes were not touched: six memb.exe processes existed before and after the runs with the same PIDs. No background process left by QA.

## Positive + Pluto Witness
Positive (passed):
- `unified_graph_writes_ask_for_no_confirmed_flag`: `remember` with no flag in the Memory Pocket succeeds; `update` with no flag succeeds; `update` with legacy `confirmed: true` also succeeds (not refused).
- `an_agent_builds_uses_and_deletes_a_pocket_with_no_flag_and_no_extra_arguments`: create_pocket, remember into a custom pocket, update_pocket with legacy flag, `delete_pocket {id}` only moves it to trash with nodes = 1.
- `the_tool_list_has_eighteen_tools_with_the_right_annotations`: no `confirmed` in required or properties on any tool.
- `curator_proposals_require_preview_and_are_single_use`: apply by id without flag works once; second apply refused.
Negative / witness (refused, nothing changed):
- `delete_pocket {id, confirm_id: "other"}` refused, text names `confirm_id`; pocket still exists afterwards (later delete with matching confirm_id succeeds).
- `delete_pocket {id, node_count: 5}` on a 0-node pocket refused with "holds 0 nodes now"; no change.
- `delete_pocket` on `memory` refused by `BUILTIN_POCKET`; built-in forms refused (`the_memory_pocket_and_the_built_in_forms_cannot_be_changed_by_any_tool`).
- Owner switches (`the_owners_gates_switch_agent_create_and_delete_off`, `update_pocket_switches_a_pocket_off_or_read_only_and_checks_attach_and_detach`) and refusal wording tests pass unchanged.

## Advisory Notes
- `crates/memb/src/main.rs:1961` (MCP initialize `instructions`) still says "Preview the exact operation and ask before every mutation". Tool descriptions for create_pocket, update_pocket, define_form, update_form and delete_form still say "Preview ... to the user first", while `packages/cowork/skills/pockets/SKILL.md` says "No approval step". Not a functional bug (the server does not gate), but the guidance is mixed. Suggest aligning in a follow-up, not a blocker.
- `pocket_cli.rs` keeps `"confirmed": true` in its internal calls: harmless, and it keeps the CLI typed-confirmation behaviour as the scope asked.

## Verdict: PASS
