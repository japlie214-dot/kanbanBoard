---
name: v560-kb-qa-review-loop
state: active
summary: kb-qa 5.6: measured review loop with structured findings, outcome tracking, delta re-review, finder/verifier split and per-repo REVIEW.md, tuned against an eval built from past QA rejects.
repo: .
---

# kb-qa v5.6 â€” measured review loop

Source: Anthropic video "Code Review" (youtu.be/ghg9q7ptPtg), lessons from the Claude Code Review team.

## Lessons -> kb-qa gaps
| Video lesson | kb-qa today | v5.6 change |
|---|---|---|
| Eval built from past bugs that caused incidents; count catches | No eval; QA quality unmeasured | T002 eval from past P0/P1 rejects |
| Track what authors did with each finding (fixed / wrong / didn't matter) | Reject note is free text; outcomes lost | T001 structured findings, T004 outcomes |
| Count rounds to pass; review-fix loops ran up to 50 rounds with intent drift | Every round re-audits the whole diff; no round cap | T003 delta re-review, round cap, drift check |
| After a bug is found, hunt for more of the same across the PR | Not instructed | T003 same-pattern sweep |
| Finders (lenses) + verifiers; keep a finding only if verifiers agree; label nit / pre-existing | One Haiku pass decides everything | T006 finder/verifier split |
| Repo-specific rules in REVIEW.md, not in the base reviewer | Repo rules mixed into the kb-qa template | T005 REVIEW.md per project |
| Focus on bugs that break things, security, PR not doing what it says, team standards; rank by severity | P0/P1/P2 gate exists | Keep; add pre_existing flag |
| Tune one change at a time; keep only what improves the numbers | Releases unmeasured | T007 baseline + gated release |

## Order
T001 findings schema -> T002 eval + metrics baseline -> T003 delta re-review -> T004 outcomes -> T005 REVIEW.md -> T006 finder/verifier -> T007 tune + release 5.6.0.
Each of T003-T006 lands only if T002's numbers do not regress (catch rate, false-flag rate, rounds-to-pass).

## Constraints
- Guard, passkey and nonce model unchanged: only `kb-qa` certifies.
- Claude Code subagents cannot spawn subagents (verify before T006), so a finder/verifier split must be orchestrated from the main session or the /kanban-qa skill.
- Cost: finder fan-out only for diffs above a size threshold; small diffs keep the single pass.
