---
name: kanban
description: "Central Kanban workflow. Load when creating, claiming, updating, retiring, rehoming, or verifying tickets, or posting QA/discovery Cases."
---
# Kanban

1. **Orient**: read `project.md` (repo identity, verify commands, feature index, gotchas) and `epic.md` (shared contracts).
2. **Plan**: create a ticket with concrete outcome, scope, and runnable `## Prove` command. Keep steps flat unless a real fork or parallel lane exists (for branching syntax, read `DAG-SYNTAX.md`).
3. **Build**: claim `build`, write **Ponytail** minimal code (preserve validation, error handling, security), and prove positive + **Pluto** negative cases at the matching test rung (`unit`, `integration`, `component`, `e2e`). Prefer no new test over a mock-only test.
4. **Verify**: move to `verify`, link discoveries or proof in a **Case** (`kanban_case`) when useful, and spawn `kb-qa` (keep default model). A ticket kb-qa parked as `blocked` with `arbiter_required: true` (round cap reached) goes to `kb-qa-arbiter` instead; do not unblock it yourself to retry kb-qa. After a kb-qa rejection, answer every blocking finding before moving back to verify: `kanban_update(finding_outcomes={"F1": {"outcome": "fixed"}, "F2": {"outcome": "disputed", "note": "why, with evidence"}})` (`wont_fix` also needs a note). Dispute only with evidence; a finding disputed again after kb-qa upheld it goes to the arbiter. After an arbiter `final_fixes` decision, fix exactly the listed findings, then verify again. `human_required: true` means a person decides.
5. **Maintain**: retire obsolete tickets (`retire`; moves to `backlog`, auto-purges after 120d) and move cross-epic work with `rehome`.

## Writing a ticket (combined from in-your-own-words, reframe, sharpen)

Do these before filling in any ticket field. They are guidance for the author; kb does not check them.

1. **Restate it (in-your-own-words).** In 2–3 plain sentences, write the goal and the problem as you understand them. If the requester cannot confirm that restatement, ask before building; do not build from a guess.
2. **Name the problem (reframe).** Give the one expert term that names the problem and put it in the ticket's Outcome. If the description could be more than one problem, list the two or three candidates, each with the sign that tells it apart from the others; pick the likeliest and say why. If a neighbouring field solved the same shape of problem under another name, record that term too. Cut any term you cannot confirm is used that way.
3. **Sharpen the task (sharpen).** Make the task deeper, not bigger. Ask: what would a top practitioner do here that the ticket does not ask for? What is the rawest input they would start from? Which methods and tools? What outside check, other than the author or the builder, shows the result is right? That last answer becomes the `## Prove` command. Where an experiment can settle a choice, have the builder prototype it and recommend an option from the result. Leave product or preference choices to the human, listed under open questions.

## Trying the board on a throwaway copy (v571 T002)

The MCP tools use the board their server was started with, not one set per call. To practise or review on a scratch board, start a separate server on that board (`python mcp_server.py --board-root <scratch>/board`, or the equivalent in a project-level MCP config) and leave the live server alone. Every kanban board-tool result names the board it used (`board: <path>`, or a `board` key in JSON results), reads included, so check it before you write. Never point the live server at a scratch board by changing environment variables mid-session: the running server does not read them again.

## Reading the board and the viewer (v571 T008)

Board files are read through the kanban tools (`kanban_board` view=list or overview, `kanban_ticket` action=show, `kanban_doc` action=read), not through shell commands on `board/`: the shell guard blocks that on purpose and the tool results name the board they used. The viewer's approval endpoint is for people, and the guard blocks shell calls to it. To check whether the viewer is running, look at the port (`Get-NetTCPConnection` or `netstat`) instead of calling it.

## Board documents
Three files carry what tickets cannot. Read them before planning; write them at these moments (the tools also remind you).

| File | What goes in | Who writes | When | Tool |
|---|---|---|---|---|
| `project.md` | What the repo is, verify commands (`## Verify`), feature index, gotchas | Worker | Project init; when an epic completes; when a gotcha costs a QA round | `kanban_doc(action="edit", project=...)` |
| `epic.md` | One feature's outcome, shared contracts, scope edges | Worker | Epic creation (`epic_summary`/`epic_body`); when a contract changes; before `epic_complete` | `kanban_doc(action="edit", project=..., epic=...)` |
| `QA.md` | Board House rules, Builder notes, Reviewer notes, `max_rounds` | Worker and kb-qa | Builder note: on move to verify, for a deliberate trade-off. Reviewer note: when kb-qa sees the same problem again | `kanban_doc(action="edit", name="qa", ticket=..., reason=..., edits=[...])` |

Never weaken a House rule to pass your own ticket: kb-qa sees every QA.md edit and treats that as a P1 finding.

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
