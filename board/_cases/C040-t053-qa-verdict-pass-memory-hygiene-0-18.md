---
id: C040
title: "T053 QA verdict: PASS (memory hygiene, 0.18.0)"
kind: qa
author: kb-qa
created_at: "2026-12-01T04:10:16Z"
updated_at: "2026-12-01T04:10:16Z"
tickets:
  - "memberberries/release/T053"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T053\": \"Memory hygiene from Hermes Agent: what-not-to-save guidance in the remember tool and a write-time warning for dumps and oversized notes\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T04:10:16Z)
## Ponytail Diff
Minimal: one pure function (memb_core::hygiene_warnings), three OnceLock regexes, one helper with_warnings. No new dependency, no stored-schema change. Warnings are computed from a borrow and added only to success results when non-empty. Stored input is unchanged. Validation and the credential check are untouched.

## Testing Ladder
- unit: cargo test --workspace --locked --offline EXIT=0, all suites ok, 0 failed (memb-core 8 incl. 5 new).
- integration: stdio test hygiene_warnings_never_block_or_change_what_is_stored passes.
- component: n/a (MCP tool surface covered by stdio tests).
- e2e: python scripts/smoke-packages.py PASS, but on packages already in dist (pre-change). Not verified for new code.

## Positive + Pluto Witness
- Positive: normal note saved without warnings; oversized note saved with large-note warning; 12-line log saved byte-for-byte with raw-dump warning; update with dump warns; TODO list warns; temp path warns.
- Witness: credential-shaped body still rejected, nothing stored; title-only update has no warnings key.
- Real-note false-positive spot check was not run (user data folders excluded by brief).

## Advisory Notes
1. Ticket files list omits Cargo.toml, Cargo.lock, package manifests, wiki/Install.md, wiki/Phase-Coverage.md (version bump only).
2. Heuristic false positives possible: 6+ blockquote lines or "at X (" lines count as dump lines; 3-item checklists trigger the progress warning by design. Thresholds unmeasured.
3. Live hosts (Codex, Antigravity, Cowork) have not seen the new description.
4. evidence/t053-memory-hygiene.md lacks the QA headings; the QA evidence is in the kb-qa scratchpad.
Version 0.18.0 consistent across Cargo.toml, Cargo.lock (9 memb crates), 4 manifests, wiki/Install.md, Phase-Coverage. No 0.17.5 outside history.

Verdict: PASS
