---
name: kanban
description: "Central Kanban workflow. Load when creating, claiming, updating, retiring, rehoming, or verifying tickets, or posting QA/discovery Cases."
---
# Kanban

1. **Orient**: read `project.md` (repo identity, verify commands, feature index, gotchas) and `epic.md` (shared contracts).
2. **Plan**: create a ticket with concrete outcome, scope, and runnable `## Prove` command. Keep steps flat unless a real fork or parallel lane exists (for branching syntax, read `DAG-SYNTAX.md`).
3. **Build**: claim `build`, write **Ponytail** minimal code (preserve validation, error handling, security), and prove positive + **Pluto** negative cases at the matching test rung (`unit`, `integration`, `component`, `e2e`). Prefer no new test over a mock-only test.
4. **Verify**: move to `verify`, link discoveries or proof in a **Case** (`kanban_case`) when useful, and spawn `kb-qa` (keep default model). A ticket kb-qa parked as `blocked` with `arbiter_required: true` (round cap reached) goes to `kb-qa-arbiter` instead; do not unblock it yourself to retry kb-qa. After an arbiter `final_fixes` decision, fix exactly the listed findings, then verify again. `human_required: true` means a person decides.
5. **Maintain**: retire obsolete tickets (`retire`; moves to `backlog`, auto-purges after 120d) and move cross-epic work with `rehome`.

## Project Versioning (`V0.0.0`, `n - 1` Rule)
- Tickets certified `done` while on `V2.0.0` belong to the next version (`V_next`).
- When `kanban_board` surfaces a `version_nudge` (or after finishing a feature), decide whether to bump via `kanban_project(action="bump_version", project, version="V...")` (any strictly greater SemVer triggers `kb-doc` TELL automatically).
- Inspect past releases and pending clusters via `kanban_project(action="version_history", project)`.

# Epics (`project > epic > ticket`)
- **One feature = one epic:** Name each epic after the concrete feature or initiative it delivers; use a short-lived release-polish epic (e.g., `v510-polish`) for stray 1-off hotfixes.
- **Define the outcome on creation:** Pass a concrete 1-line `epic_summary` (and optional `epic_body` for shared contracts) inline on the first `kanban_ticket(action="create")` call, and keep `epic.md` current via `kanban_doc`.
- **Close when shipped:** Once every ticket in an epic reaches `done`, close it via `kanban_project(action="epic_complete", project, epic)` so completed epics stay crisp records instead of attracting unrelated tickets.

<!-- v5.4.1:constraint-note -->
## Recording Pre-Empted Constraints (Optional, Clean QA Passes)
When you anticipate a failure mode up front and pass QA cleanly (no Case filed), add a single `Constraint:` line inside `## Prove` or your `done` transition note:
- Format: `Constraint: <naive approach> breaks when <condition> -> <chosen safeguard>`
- Keep it to 1 line per real trade-off; skip for trivial edits. `kb-doc` automatically mines these lines and Pluto negative tests for `TELL` and `SHOW`.
