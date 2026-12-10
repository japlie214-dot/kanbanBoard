---
id: C050
title: "QA Audit: chicken-farm/simulation/T001 PASS"
kind: qa
author: kb-qa
created_at: "2026-12-01T08:04:05Z"
updated_at: "2026-12-01T08:04:05Z"
tickets:
  - "chicken-farm/simulation/T001"
projects:
  - "chicken-farm"
epics:
  - "chicken-farm/simulation"
ticket_titles_json: "{\"chicken-farm/simulation/T001\": \"Add automated smoke checks for Henhouse seeded PRNG and daily flock simulation\"}"
attachments:
  - "_cases/attachments/C050/T001-qa.md"
---
## Initial Post (kb-qa · 2026-12-01T08:04:05Z)
## Ponytail Diff
- `git -C C:\Projects\chicken-farm status -s`: `?? verify.mjs` (`git diff` empty).
- `verify.mjs` (77 lines, zero deps) verifies 19 required DOM IDs across `app.html` and `farm.html`, bundle markers in `farm.html`, and isolated `node:vm` determinism for `game.js` (`qa-seed-1`) across `newGame` and `next-day`.
- Cross-realm snapshot normalization (`const clone = (v) => JSON.parse(JSON.stringify(v));` at `verify.mjs:69`) prevents `node:assert/strict` prototype mismatch failures across VM realms.

## Testing Ladder
- **unit**: `node --check C:\Projects\chicken-farm\game.js` (exit 0); `node --check C:\Projects\chicken-farm\build.mjs` (exit 0)
- **integration / component**: `node C:\Projects\chicken-farm\verify.mjs` (exit 0: `chicken-farm verify.mjs: OK (bundle markers + seeded PRNG determinism passed)`) + QA witness check (exit 0)
- **e2e**: `n/a: static client-side HTML/JS bundle with no live server; DOM/canvas contract verified against real app.html/farm.html and unmocked game.js VM execution.`

## Positive + Pluto Witness
- **Positive**: Identical seeds (`qa-seed-1`) match across `newGame` and `next-day`; `farm.html` matches `game.js` source.
- **Cross-realm negative fix**: Raw `assert.deepEqual` across two `vm.createContext()` realms fails (`ERR_ASSERTION`) on `Object.prototype` mismatch; `JSON.parse(JSON.stringify(...))` normalization resolves it cleanly.
- **Pluto negative**: Different seeds (`qa-seed-1` vs `different-seed`) diverge; `REMOTE_ACTIONS.newGame({ seed: 123 })` and `{ seed: "x".repeat(41) }` reject with `"seed" must be text of at most 40 characters`; disabled `collect`/`sell` clicks are no-ops.

## Advisory Notes
- `P2`: `verify.mjs` only asserts positive matching-seed determinism; adding diverging-seed and invalid-seed negative assertions directly in `verify.mjs` is optional future polish.

**Verdict: PASS**

### Attachments
- `_cases/attachments/C050/T001-qa.md`
