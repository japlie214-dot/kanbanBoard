---
id: C171
title: "QA verdict: T001 marketplace installability"
kind: qa
author: kb-qa
created_at: "2026-12-10T02:38:08Z"
updated_at: "2026-12-10T02:38:08Z"
tickets:
  - "deckspec/marketplace/T001"
projects:
  - "deckspec"
epics:
  - "deckspec/marketplace"
ticket_titles_json: "{\"deckspec/marketplace/T001\": \"Make the repository installable as a plugin marketplace\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T02:38:08Z)
## Ponytail Diff
Manifest and doc change only. marketplace.json has one entry (`deckspec`, `source: "./"`, 0.4.0). plugin.json is 0.4.0. README install names `deckspec-plugins`. PRIVACY and NOTICE have no ppt-mcp mention. The remaining ppt-mcp references in docs/deckspec_spec.md are accurate "parked" and history notes.

## Testing Ladder
- unit: n/a: no code units.
- integration: PASS. `claude plugin validate --strict .` passed. Isolated CLAUDE_CONFIG_DIR marketplace add and install succeeded, Version 0.4.0.
- component: n/a: no UI.
- e2e: PASS. Prove chain re-run verbatim in fresh temp configs. SKILL.md present in cache. Thumb count 12 in 4 of 5 runs. One run showed 11 that did not reproduce in later runs (advisory).

## Positive + Pluto Witness
- Positive: validate passed; install ok; 0.4.0; SKILL.md; 12 thumbs.
- Negative: copy with `source: "../outside"` fails validation.

## Advisory Notes
- Re-run the thumb count on a clean machine to rule out the single 11 observation.
- ICON_MISSING is a plugin-directory warning only.
- Nothing pushed to GitHub.

Verdict: PASS
