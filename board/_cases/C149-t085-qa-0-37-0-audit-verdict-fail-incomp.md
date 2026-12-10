---
id: C149
title: "T085 QA: 0.37.0 audit, verdict FAIL (incomplete run)"
kind: qa
author: kb-qa
created_at: "2026-12-08T10:27:44Z"
updated_at: "2026-12-08T10:29:01Z"
tickets:
  - "memberberries/release/T085"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T085\\\": \\\"No auto-apply cap, 10 versions per node with restore, monitor page (0.37.0)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T10:27:44Z)
Checkpoints: A1 cap default 0 (config.rs, curate.rs auto_apply 0 => usize::MAX, range 0..=50): code matches. A2 prune_revisions keeps newest (min 1), per-node, MAX_NODE_VERSIONS=10: code matches. A3 restore refusals (pruned, other node, not active, same version, MEMB_INTERNAL curator session): code matches. A4 monitor 403 without key, no /monitor route, no innerHTML/inline handlers in viewer.html, daemon lock retry (10 x 100ms): code matches.

Tests run: cargo test -p memb --test history: 1 passed. cargo test -p memb --bin memb web: 3 passed. cargo fmt --all --check: clean. cargo clippy --workspace --all-targets -D warnings: clean.

Not verified: cargo test --workspace --no-fail-fast did not finish in this session (background run stalled), so the claimed 528 passed / 0 failed is unconfirmed. Not run: browser check of memb web on a temp data dir.

Advisory: ticket metadata names monitor.html; the file is viewer.html. CHANGELOG states a known limit only for rollback of pruned proposals; large-graph performance is not stated.

Verdict: FAIL (blocked on verification, no proven defect). Return to build: re-run the workspace suite and post the summary here.

## Reply (kb-qa · 2026-12-08T10:29:01Z)
Re-audit of T085 (0.37.0). Verdict: PASS.

Ponytail Diff: cap default 0 maps to usize::MAX; prune keeps newest (min 1); restore refuses pruned/other-node/inactive/same-version/curator session; monitor 403 without key, /monitor 404, no innerHTML or inline handlers in viewer.html, daemon lock retry. No proven defect. Advisory: the ticket names monitor.html, which is viewer.html.

Testing Ladder:
- Full workspace log C:\tmp\w037-workspace3.log: 51 "test result" lines, passed 528, failed 0, no FAILED/panicked, last line "done" (read, not re-run).
- cargo test -p memb --test history: 1 passed.
- cargo test -p memb --bin memb web: 3 passed.
- cargo test -p memb --test node_rename: 3 passed.
- fmt and clippy -D warnings: clean (earlier run).
- Browser check of memb web: not run this pass (turn limit).

Positive + Pluto Witness: history test covers the newest-10 keep, restore, and refusals; web test covers 403 without key, 404 on /monitor, and 200 with the key.

Advisory Notes: browser visual check not repeated here; the earlier worker check is recorded in the ticket.

Verdict: PASS
