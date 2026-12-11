# kb-qa v5.6 — implementation plan

Epic: `kanban-system/v560-kb-qa-review-loop`. Source of the ideas: Anthropic's Code Review video (youtu.be/ghg9q7ptPtg).

## Vision

kb-qa flags the bugs that would actually hurt, stays quiet about the rest, converges in one or two rounds, and every one of those claims is a number on the board.

Concretely, by the end of 5.6:

1. **No human in the normal loop.** Work goes backlog → build → verify → done with agents only. People set direction and read the metrics; they are not the reviewer of last resort. A person is pulled in only when the automated arbiter itself deadlocks, and that rate is a tracked number we drive toward zero.
2. **No trash gets through.** Automation never lowers the floor: Prove commands pass, P0/P1 findings are fixed or withdrawn on evidence, and the non-negotiables in the kb-qa template cannot be edited away by anyone the ticket's author controls.
3. **Every verdict is data.** A rejection is a list of findings (severity, file:line, category, failure scenario), not a paragraph. The worker answers each finding: fixed, disputed or won't fix.
4. **Each board has one shared QA notebook, `QA.md`.** It lives with the board, not in any project repo. Workers and kb-qa both read and write it: the house standard, plus what builders want reviewers to know (style, intent, deliberate trade-offs). kb-qa gets it automatically on every audit.
5. **Round 2 is not round 1 again.** kb-qa re-checks its earlier findings and reviews only what changed since. Loops end by escalation to a stronger arbiter, not by a person.
6. **We know whether QA got better.** The board reports rounds-to-pass, first-round pass share, withdrawn-finding rate, arbiter rate and human-escalation rate. Releases that make those numbers worse don't ship.

Targets are set from the baseline T002 records before any behaviour change lands. Starting guesses: median rounds-to-pass ≤ 2, withdrawn-finding rate under 10%, human escalation under 2% of tickets.

What does not change: the guard, the rotating passkey, the nonce, and the rule that only `kb-qa` (or the arbiter, T009) certifies.

## The quality floor (what automation may never relax)

These live in `templates/kb-qa.md`, which agents cannot edit, and in server checks. QA.md can add rules and explain intent; it cannot switch these off.

1. Every `## Prove` command runs and passes; its output is in the evidence.
2. No open P0/P1 finding at approve, unless it is `pre_existing` and outside the ticket's scope.
3. Security findings (secrets, injection, auth, path traversal) are always P0/P1, whatever QA.md says.
4. The diff does what `## Outcome` says (intent-drift check), and touches nothing outside `## Scope` without a reason in the ticket.
5. Tests that the diff changed still test the behaviour (no deleted asserts, no skipped tests, no mocks replacing the thing under test).

kb-qa reports a QA.md rule that conflicts with the floor as a finding, category `standards`, instead of following it.

## Release shape

| Release | Contents | Why this order |
|---|---|---|
| 5.6.0 | T002a metrics baseline, T001 findings, T008 QA.md, T003 delta re-review + round cap, T004 outcomes, T009 arbiter | Server-side and deterministic apart from the arbiter's prompt; each is testable without running a model |
| 5.6.x | T002b eval runner, T006 finder/verifier | Need a baseline and a headless runner; judged by the eval, shipped only if it helps |

## T002a — Metrics baseline (first, before any behaviour change)

New module `kb_qa_metrics.py`, read-only over `kb_history.read_history()` for every ticket on the board.

- **Round** = one `verify -> build` or `verify -> done` transition with actor `kb-qa`.
- Per ticket: `rounds_to_pass`, `rejections`, `blocked_by_cap`.
- Board totals: tickets audited, first-round pass share, median and max rounds, reject categories (from findings once T001 lands; `unstructured` before), action rate and withdrawn rate (once T004 lands).
- Exposed as `kanban_board(view="qa_metrics", project=?, since=?)` and viewer `GET /api/qa-metrics` with a small panel on the board page.
- Baseline snapshot written to `evals/qa/baseline.json`; numbers copied into epic.md.

Tests: synthetic history files with 1, 2 and 3 rounds, a ticket with no QA, and a manually approved ticket (human approve is not a kb-qa round).

## T001 — Structured findings

New module `kb_qa_findings.py` with `validate_findings(list) -> list` (raises `ValueError` with the field at fault).

```json
{
  "id": "F1",
  "severity": "P0 | P1 | P2",
  "category": "correctness | security | outcome | test-fidelity | regression | standards",
  "file": "kb.py",
  "line": 1902,
  "summary": "<= 200 chars",
  "failure_scenario": "concrete input -> wrong result",
  "pre_existing": false,
  "group": "optional pattern key; same key = same mistake in several places"
}
```

Server changes:

- `mcp_server.py` `kanban_qa` schema gains `findings` (array). Passed to `kb.api_qa_approve` / `kb.api_qa_reject`.
- **Reject** requires at least one finding that is P0 or P1 and not `pre_existing`. Otherwise the call is refused: "nothing here blocks done; approve with notes".
- **Approve** refuses a P0/P1 finding that is not `pre_existing`.
- Storage: ticket frontmatter `qa.rounds[n] = {round, verdict, ts, findings}`; the body gets a `## QA Findings (round n)` table the worker reads; `kb_history.record_transition` gets `qa_round` and `finding_ids`.
- Back-compat for 5.6: a call without `findings` still works and the response says it is deprecated; 5.7 makes it required.
- Evidence audit (`api_qa_approve`): when findings were passed, the report must contain each finding id.

Tests: `tests/test_v560_qa_findings.py` — schema errors per field, P2-only reject refused, P0 approve refused, pre-existing P0 allowed on approve, round counter increments across reject → verify → reject, old call shape still works.

## T008 — Board-level `QA.md` (replaces the REVIEW.md idea)

**Location:** `<board_root>/QA.md`, next to the project folders: `C:\Projects\kanbanBoard\board\QA.md` here, `~/.kanban/board/QA.md` on a machine using the user-level board. One file per board, never in a project repo.

**Format:** Markdown with optional frontmatter for settings the server enforces:

```markdown
---
max_rounds: 3
---
# QA rules for this board
- Anything that drives an external CLI or HTTP API needs a captured real-output fixture.
- ...
```

**Injection (automatic, every audit, every client):** `kb.api_qa_start` reads `QA.md` and returns `qa_rules = {path, sha256, text}` (text capped at 32 KB with a truncation marker). The MCP start response puts it first, under "Board QA rules (QA.md)". kb-qa always calls start first, so Claude Code, Codex and Antigravity all get it with no restart and no agent-file rewrite. Using the start response rather than the agent file keeps the rules fresh mid-session, which the agent file only manages through the passkey sync.

**kb-qa template (`templates/kb-qa.md`) step 1:** apply the QA.md rules; where they conflict with the template, the template's passkey and certification rules win. The evidence report cites `QA.md sha256:<12 chars>`; the audit checks the hash matches the file the server read when QA.md exists.

**Who edits it: every agent, through the same tool as `project.md` and `epic.md`.** Like REVIEW.md in the video, it is a shared notebook: workers record their style, preferences, design logic and deliberate trade-offs so the reviewer stops flagging them; kb-qa records recurring problems so the next builder avoids them.

All three board documents go through `kanban_doc`, so agents learn one tool:

| Call | Document |
|---|---|
| `kanban_doc(action="read", project=P)` | `board/P/project.md` |
| `kanban_doc(action="read", project=P, epic=E)` | `board/P/E/epic.md` |
| `kanban_doc(action="read", name="qa")` (no project) | `board/QA.md` |
| `kanban_doc(action="edit", name="qa", edits=[{old_str,new_str}], ticket=REF, reason=...)` | delta edit to `board/QA.md` |

For `name="qa"`, `project` becomes optional (QA.md is board-level), and writes require `ticket` and `reason`, so every edit is attributed. A new `edit` action (delta `old_str`/`new_str`, like `identity_edit`) is added for all three documents; full-content `write` stays for project.md and epic.md but is refused for QA.md, so one agent cannot silently replace the whole notebook. The guard sends raw Write/Edit on `**/board/QA.md` to `kanban_doc`.

Structure the server keeps:

```markdown
---
max_rounds: 3
---
# House rules            <- standards every ticket must meet
# Builder notes          <- intent, style, trade-offs (by area or project)
# Reviewer notes         <- recurring problems kb-qa has seen
```

**Guarding against self-serving edits, without a person:**

- Every edit is logged in `board/.qa_rules_history.jsonl` with `{ts, actor, ticket, reason, diff}`.
- `kanban_qa start` returns, next to the rules, `edits_since_last_audit` and `edits_by_this_ticket`: every QA.md change made by the ticket under review.
- kb-qa template rule: an edit from this ticket that **removes or weakens** a House rule is a P1 finding (`standards`, "changed the bar to pass"), and the audit uses the rule as it was before the edit. Additions, clarifications and Builder notes are taken at face value, and kb-qa may still disagree with them in a finding.
- Rules that conflict with the quality floor are ignored and reported (see above).
- Metrics count QA.md edits per ticket and how many were judged self-serving.

The viewer shows QA.md and its edit log at `/qa-rules`.

**Seed content:** move the kanbanBoard-specific checks out of `templates/kb-qa.md` into this board's QA.md House rules; the template keeps the quality floor and the general procedure.

Tests: QA.md present / absent / oversized / bad frontmatter; hash in start response; `kanban_doc` edit on QA.md logs actor and ticket, full write refused; raw Write/Edit redirected; `edits_by_this_ticket` populated; `max_rounds` read from frontmatter.

## T011 — Teaching agents the three board documents

| File | What goes in | Who writes | When | Tool |
|---|---|---|---|---|
| `project.md` | What the repo is, verify commands, feature index, gotchas | Worker | Project init; when an epic completes; when a gotcha costs a round | `kanban_doc(name="project")` |
| `epic.md` | One feature's outcome, shared contracts, scope edges, plan | Worker | Epic creation (`epic_summary`/`epic_body`); when a contract changes | `kanban_doc(epic=...)` |
| `QA.md` | Board House rules, Builder notes, Reviewer notes | Worker and kb-qa | Builder: on move to verify, for deliberate choices. kb-qa: when a problem repeats | `kanban_doc(action="edit", name="qa", ticket=..., reason=...)` |

What exists today: the `kanban` skill tells agents to read `project.md` and `epic.md` and to set `epic_summary` on creation; `kanban_doc` writes both. Nothing says when to update `project.md`, and QA.md does not exist yet.

**One skill, not three.** Skills load when their description matches the task. These three files are written at moments inside the same workflow, so three separate skills would each need their own trigger and would often not be loaded when it matters. The `kanban` skill gets one short "Board documents" section with the table above.

**Prompts at the moment of writing, which work even when the skill was never loaded:**

- `kanban_move` to `verify`: the response ends with "Deliberate trade-off or style choice in this change? Add a Builder note: `kanban_doc(action="edit", name="qa", ...)`".
- `kanban_qa` reject, when the same category has been rejected 3+ times in the project: the response asks kb-qa to add a Reviewer note.
- `kanban_project(action="epic_complete")`: the response asks for the `project.md` feature index and gotchas to be updated.
- Read side needs no teaching: `kanban_qa start` injects QA.md, and the ticket-create response already points at `project.md` and `epic.md`.

**Lint:** `kanban_board(view="lint")` warns on a `project.md` without verify commands and an `epic.md` still holding only its one-line summary after the epic completes.

## T003 — Delta re-review, pattern sweep, round cap

**Round snapshot.** On every move to `verify`, `api_move` stores `qa.rounds[n].file_hashes = {path: sha256}` for the ticket's `files` (working-tree content, so it works with uncommitted changes, which is how tickets reach verify).

**Start response for round ≥ 2:** `round`, `previous_findings` (with the worker's outcomes from T004), `changed_since_last_round` (files whose hash changed, plus files newly added to `files`).

**kb-qa procedure for round ≥ 2:** rule on each previous finding first (resolved / still open / withdrawn); then review only `changed_since_last_round`; code untouched since round 1 is out of scope unless a change breaks it. Any new finding in untouched code must be marked `pre_existing` or explained.

**Pattern sweep:** for every P0/P1, kb-qa searches the whole diff for the same mistake and reports all instances under one `group`, so the worker fixes them in one round. Evidence lists `Pattern sweep: <group> — N instances`.

**Round cap:** a rejection on round `max_rounds` (QA.md, default 3) does not return the ticket to `build`. It parks the ticket as `blocked` with `arbiter_required: true` (frontmatter and history) and the note tag `[ROUND CAP r/max]`. The reject note must include an `Intent:` line (does the diff still do what `## Outcome` says?); without it the call is refused before anything changes. Parking as blocked rather than leaving it in verify keeps the ticket visible and avoids stranding it before the arbiter (T009) exists; T009 picks up blocked tickets with `arbiter_required`.

Tests: hashes recorded on verify, changed/new/dropped lists after an edit, cap parks as blocked with arbiter_required, cap honours QA.md `max_rounds`, missing Intent refused.

## T009 — Automated arbiter instead of a human

When the normal loop stalls, a second, stronger reviewer decides. No person unless the arbiter itself deadlocks.

**Triggers** (any one): round cap reached; the same finding disputed twice; worker and kb-qa disagree on intent drift.

**Who:** agent `kb-qa-arbiter`, rendered to `~/.claude/agents/` from `templates/kb-qa-arbiter.md` with the passkey exactly like kb-qa, on a stronger model than kb-qa (kb-qa runs Haiku today; the arbiter runs Opus). The guard allows `kanban_qa` from `kb-qa` and `kb-qa-arbiter` only; the server allows the arbiter actions only when `qa.arbiter_required` is set.

**What it sees:** the Outcome and Scope, the whole finding history with worker outcomes and kb-qa rulings, QA.md and its edits, and the full diff. It re-runs Prove itself.

**What it can decide** (`kanban_qa(action="arbitrate", decision=...)`):

| Decision | Effect |
|---|---|
| `approve` | Open findings it judges wrong are withdrawn with a reason; ticket goes to done. The quality floor still applies. |
| `final_fixes` | A closed list of findings; the worker gets one round to fix exactly those. The next kb-qa audit may only check that list plus regressions in the changed files. |
| `rescope` | The ticket has drifted or is too big. The arbiter writes follow-up tickets for the remainder (via `kanban_ticket create`), trims this ticket's Outcome to what is done and good, then approves that part. |
| `escalate_human` | Only if `final_fixes` already failed once. Ticket goes to `blocked` with the arbiter's summary. |

**Who launches it:** `/kanban-qa` and the kanban skill check `qa.arbiter_required` on verify tickets and start `kb-qa-arbiter` instead of `kb-qa`. Codex and Antigravity get the same rule in their agent definitions.

**Metrics:** arbiter rate, its decision mix, and human-escalation rate; the T007 gate fails if human escalation rises.

Tests: triggers set `arbiter_required`; arbitrate refused without the flag or from `kb-qa`; each decision's state change; `final_fixes` limits the next audit; `escalate_human` refused before a failed `final_fixes` round.

## T004 — Worker outcomes per finding

- `kanban_update` gains `finding_outcomes = {"F1": {"outcome": "fixed|disputed|wont_fix", "note": "..."}}`.
- Gate in `api_move` (verify branch, next to Gates 2–4): every P0/P1 finding from the last round needs an outcome; `wont_fix` on P0/P1 needs a note of at least 20 characters.
- kb-qa rules on every disputed finding next round: `upheld` or `withdrawn`, with evidence. Withdrawn findings are the false-flag signal. A finding disputed a second time goes to the arbiter (T009) instead of another loop.
- Metrics: action rate (fixed share), dispute rate, withdrawn rate, per category.

Tests: gate refuses verify with an unanswered P1; accepts with all answered; withdrawn count reaches metrics.

## T002b — Eval runner (5.6.x)

- `evals/qa/cases/<id>/`: `base/` (fixture repo snapshot), `change.patch`, `ticket.md` (Outcome, Scope, Prove), `expected.json` (`[{file, line_from, line_to, category}]`).
- Seeded from past kb-qa rejections whose Case cites file:line; start with 10 cases, plus 5 clean cases that should pass (false-flag control).
- `scripts/qa_eval.py`: for each case, build a temp git repo and a temp board (`KANBAN_BOARD_ROOT`), put the ticket in verify, run `claude -p --agent kb-qa "Audit <ref> ..."`, read the findings from the temp ticket.
- Score: a catch = same file, overlapping line range ±5, same category. Report recall, false flags per clean case, cost and time per case. Output `evals/qa/results/<date>.json`.

## T006 — Finder/verifier for large diffs (5.6.x)

- Spike first: confirm whether a Claude Code subagent can start its own subagents; if not, the `/kanban-qa` command in the main session orchestrates.
- `kb-qa-find` agent, one per lens (correctness, security, outcome-fit, test-fidelity), read-only, returns findings JSON. It holds no passkey, so it can ship as a normal plugin agent; the guard already refuses `kanban_qa` from any agent type other than `kb-qa`.
- `/kanban-qa`: if the ticket's diff is over 300 changed lines, start the finders in parallel, write their findings to a temp file, then start `kb-qa` with that path. kb-qa keeps a finding only if it can reproduce it or cite the line that proves it, labels nit / pre-existing, then certifies as usual.
- Ships only if the eval shows higher recall with no rise in false flags; cost per ticket is reported either way.

## T007 — Gate and release

- `scripts/qa_gate.py` compares current metrics and the latest eval against `evals/qa/baseline.json`; a worse first-round pass share, rounds-to-pass, withdrawn rate or human-escalation rate fails the gate.
- Each of T001, T003, T004, T008, T009 records its before/after numbers in epic.md. A change that made things worse is reverted before release.
- 5.6.0: version bump everywhere including the marketplace ref, dist rebuilt, release notes list the measured deltas.
