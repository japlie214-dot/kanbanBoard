---
id: C035
title: "T027 QA verdict: Codex hook quoting fix (0.17.3)"
kind: qa
author: kb-qa
created_at: "2026-12-01T02:09:32Z"
updated_at: "2026-12-01T02:09:32Z"
tickets:
  - "memberberries/release/T027"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T027\": \"Codex live hook smoke after the usage quota resets\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T02:09:32Z)
## Ponytail Diff
- 12 files; hooks.json changes only the two `command` values (quotes removed around `${PLUGIN_ROOT}/server/memb.exe`). No other logic changed.
- Version 0.17.2 to 0.17.3 consistent across Cargo.toml, Cargo.lock (9 member lines), the four manifests in scripts/bump-version.py, and the wiki version references. No stray 0.17.2 outside history.
- CHANGELOG 0.17.3 entry matches the evidence. Minimal shape, no scope drift.

## Testing Ladder
- unit: n/a: version-only Rust change, no logic touched.
- integration: `cargo test -p memb --test hooks`: 9 passed, 0 failed, 2 ignored helpers.
- component: `python scripts/smoke-packages.py`: PASS (hook files, agy validate --strict, three binaries share memory over stdio).
- e2e: live Codex transcript in evidence/t013-hosts.md reviewed, not re-run (quota, user approval). Consistent with the claims.

## Positive + Pluto Witness
- Positive: unquoted command completes; one prompt and reply stores a scroll with 2 messages (per transcript).
- Witness: quoted command fails with exit 1 (per transcript); MEMB_NO_MEMORY=1 stores none; hooks.rs kill-switch and silent no-op tests pass.
- Gap: the smoke hook check does not detect the quoting regression (it passes the old command too), so the fix rests on the live transcript.

## Advisory Notes
1. CHANGELOG "never ran on Windows" is broader than the single-run evidence; suggest "did not run on Codex 0.156.0 on Windows".
2. Evidence shows the hooks/list line only pre-fix (0.17.2 path); optional post-fix line.
3. Optional follow-up: have smoke-packages.py reject a hook command that starts with a quote.

Secrets scan of evidence, wiki and CHANGELOG diff: no credential or auth material.

Verdict: PASS
