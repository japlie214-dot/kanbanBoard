---
id: C159
title: "T088 re-audit after C158: T3 docs fixed, PASS"
kind: qa
author: kb-qa
created_at: "2026-12-08T14:25:05Z"
updated_at: "2026-12-08T14:25:05Z"
tickets:
  - "memberberries/release/T088"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T088\": \"0.40.0: memb web runs memb search and drills into curator runs and proposals\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T14:25:05Z)
## Ponytail Diff
Changes since C158 are limited to CHANGELOG.md, README.md and wiki/Install.md. No code changed. The three texts all state that the release asset download and `claude plugin update` are not verified until a release is published, and they are consistent with the code.

## Testing Ladder
- unit: test_package.py, 10 tests OK
- unit: `cargo test -p memb --test node_rename`, 3 passed (no `note` in the checked docs)
- integration: `python -I scripts/package.py --check`, marketplace.json ok (0.40.0)
- integration: `claude plugin validate .`, passed
- prior log (not re-run): workspace 532 passed, 0 failed
- component/e2e: n/a: T1 throwaway-profile install recorded earlier; no real profile touched

## Positive + Pluto Witness
Positive: all commands above pass. Witness: test_package.py negative cases (wrong tag, edited version, bad sha, sha not the built zip, non-archive source) refused.

## Checkpoints
T1 stands. T2 stands. T3 fixed.

## Advisory Notes
Long CHANGELOG bullet (style only).

## Verdict: PASS
