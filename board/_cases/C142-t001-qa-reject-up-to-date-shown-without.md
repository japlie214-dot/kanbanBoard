---
id: C142
title: "T001 QA: REJECT - 'Up to date' shown without evidence"
kind: qa
author: kb-qa
created_at: "2026-12-08T06:26:02Z"
updated_at: "2026-12-08T06:26:02Z"
tickets:
  - "skilldeck/marketplace-in-table/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/marketplace-in-table"
ticket_titles_json: "{\"skilldeck/marketplace-in-table/T001\": \"Marketplace source, grouping, daily update check and inline Update in the capability table\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T06:26:02Z)
## Ponytail Diff
- marketplace_updates.rs (686 lines) and the route are small and readable. Remote calls are gated by `stale` (line 299-304). The `ls_remote_head` guard against a leading `-` plus `--` is correct (line 135-139). GIT_TERMINAL_PROMPT=0 and a 15s kill timeout are present (line 103, 24, 113-121). redact_url is applied to every source_url except directory sources.
- Hypotheses checked: (a) remote asked more than once a day: no, the 23h and 24h tests cover it. (b) credentials leak: no, the test at line 643 covers it. (c) the backend ever claims update_available without evidence: no.

## Testing Ladder
- unit: `cargo test -p skilldeck-sync marketplace_updates` 4/4 ok.
- integration: `cargo test --workspace` all green (69 total across crates).
- component: `npm --prefix web run typecheck` ok; `node --test web/tests/*.test.ts` 18/18 ok.
- e2e: `npm --prefix web run build` ok (EXIT=0). Live GET /api/v1/marketplaces/updates (no force) read-only: returns 5 marketplaces. POST and force were not called.
- Test-Fidelity: no golden fixture for real `known_marketplaces.json` or `installed_plugins.json` (tests use hand-written JSON). The surface-errors check fails (see below).

## Findings (P1, REJECT)
1. **Honesty: "Up to date" with no evidence.** MatrixView.tsx, MarketplaceGroupStatus: `text = pending ? ... : status.catalog_behind ? 'Catalog has new commits' : (status.note ?? 'Up to date')`. Backend leaves `catalog_behind` null and `note` null in these cases:
   - marketplace_updates.rs:362-368: the cached path (`cached_heads.get(name)` is None) hits `_ => {}`. This happens for any marketplace added after the last remote check within 24h.
   - marketplace_updates.rs:250-254 and 256: a sub-folder plugin with update_available null has its note on the plugin only, not on the marketplace.
   Both show "Up to date" in the Marketplace group header. The `plugin update_available === null` case is also not counted as pending. Fix: in the backend, set a note when `catalog_behind` is None and a clone exists ("Remote not checked yet; use Check now"). In the UI, show "Can't tell" when any plugin has update_available null, and show "Up to date" only when `catalog_behind === false` and every plugin is false.
2. **A failed remote check is stamped as a success.** marketplace_updates.rs:404-415 writes `checked_at = now` even when every ls-remote failed, and `heads` omits the failed names. The 24h gate then suppresses a retry. On the next call the "Couldn't reach the catalog's remote." note disappears (line 366 runs only when `stale`), and the UI falls into finding 1. The toolbar says "Marketplaces checked 0h ago" for a check that failed. Fix: keep the previous `checked_at` for names whose remote failed, or store failures and carry the note.
3. **Malformed gitCommitSha gives a false "Up to date".** marketplace_updates.rs:215 does not check `looks_like_sha(sha)`. At line 243, `head.starts_with(sha)` is true for an empty or 1-char sha when HEAD begins with that character, so `update_available = Some(false)` with no evidence. Fix: require `looks_like_sha(sha)` before lines 215 and 243.

## Advisory Notes (P2)
- SkillActionMenu.tsx: the plugin line reads "Up to date with <mp>" when `update_available === false`, even when the same marketplace has `catalog_behind: true`. Wording only; consider "Current with the local catalog".
- marketplace_updates.rs:393 `filter_map(|h| h.join().ok())`: a panicked worker drops its marketplace silently. Surface a warning instead.
- No test covers the cached-path null, the failed-fetch-then-cached path, or an empty sha. Add them with findings 1-3.
- Prove chain: all green, but the chain does not exercise the UI's text decision.

Verdict: FAIL (REJECT to build). Fix findings 1-3, add their tests, then re-run the Prove chain.
