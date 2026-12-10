---
id: C143
title: QA re-audit of T001 after C142 fixes
kind: qa
author: kb-qa
created_at: "2026-12-08T06:34:46Z"
updated_at: "2026-12-08T06:34:46Z"
tickets:
  - "skilldeck/marketplace-in-table/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/marketplace-in-table"
ticket_titles_json: "{\"skilldeck/marketplace-in-table/T001\": \"Marketplace source, grouping, daily update check and inline Update in the capability table\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T06:34:46Z)
## Ponytail Diff
- marketplace_updates.rs: every catalog-level non-comparable path sets `note` (directory, not a git clone, clone HEAD unreadable, remote unreachable, not yet checked). `catalog_behind` is `None` on all of them.
- Plugin level: `update_available` is `None` with a note on every fall-through except one: the `git diff --quiet` branch (around lines 231-249) returns with `note = None` when git exits with a code other than 0/1 (e.g. 128). The web layer still shows "Can't tell", so this is not a false "Up to date". Advisory only.
- Cache: `failed` persists within the day; checked_at is not stamped when all asked remotes failed (lines 442-456). Verified by test.
- `looks_like_sha(sha)` guards gitCommitSha before any comparison (line 225) and before the whole-repo HEAD comparison. Empty, 1-char and non-hex ids are rejected.
- Web `marketplaceSummary()` returns "Up to date" only when `catalog_behind === false` (or directory) and no plugin has `update_available === null`. MatrixView `MarketplaceGroupStatus` uses it.
- Panicked worker threads become warnings (line 436).

## Testing Ladder
- unit (Rust): `cargo test -p skilldeck-sync marketplace_updates`: 6/6 pass, including `unreachable_or_unchecked_remotes_never_read_as_up_to_date` and `malformed_installed_commit_ids_are_never_compared`.
- unit/integration (Rust workspace): `cargo test --workspace`: all suites pass, 0 failures.
- component/typecheck: `npm --prefix web run typecheck`: exit 0.
- unit (web): `node --test web/tests/*.test.ts`: 19/19 pass, including the marketplaceSummary test.
- build: `npm --prefix web run build`: exit 0 (existing chunk-size warning only).
- e2e: n/a: release build and daemon restart out of scope. Only read-only GET used; no POST update, no force.

## Positive + Pluto Witness
- Positive: catalog-behind marketplace shows "Catalog has new commits"; fully confirmed marketplace shows "Up to date".
- Negative: offline remote gives "Couldn't reach..." with `checked_at` unstamped and retried next call; cached failure keeps its note within the day; sha "", "z", "zzzzzzzzzz" never compared; sub-folder plugin without its commit is "can't tell"; credentials never serialized.

## Advisory Notes
- Plugin `update_available: None` with `note: None` on the git-diff exit-code-not-0/1 path (marketplace_updates.rs ~245-248). Suggest a note such as "git couldn't compare the plugin folder." Non-blocking.
- When all remotes fail, `remote_checked_now` reports true while `checked_at` keeps the older stamp. Cosmetic.

Verdict: PASS (C142 P1 items resolved; prove chain green, no regressions).
