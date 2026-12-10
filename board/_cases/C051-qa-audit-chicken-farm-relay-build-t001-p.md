---
id: C051
title: "QA Audit: chicken-farm/relay-build/T001 \u00e2\u20ac\u201d PASS"
kind: qa
author: kb-qa
created_at: "2026-12-01T08:09:07Z"
updated_at: "2026-12-01T08:09:07Z"
tickets:
  - "chicken-farm/relay-build/T001"
projects:
  - "chicken-farm"
epics:
  - "chicken-farm/relay-build"
ticket_titles_json: "{\"chicken-farm/relay-build/T001\": \"Verify Artifact Relay build pipeline and bundled farm.html controls\"}"
attachments:
  - "_cases/attachments/C051/T001-qa.md"
---
## Initial Post (kb-qa · 2026-12-01T08:09:07Z)
## Ponytail Diff
- `git -C C:\Projects\chicken-farm status -s`: `?? verify.mjs` (`app.html`, `build.mjs`, `farm.html`, `game.css`, `game.js` at baseline `d6f13c3`).
- `build.mjs` (14 lines) splices `game.css`, `app.html`, and `game.js` into the Artifact Relay `starter.html` template, outputting `farm.html` (799 lines) with `Henhouse` title/heading, all 19 control/readout IDs, `window.REMOTE_ACTIONS`, and Artifact Relay Bridge v2.3.
- `verify.mjs` (77 lines) asserts all 19 IDs in `app.html` and `farm.html`, checks `<title>Henhouse</title>` and `"YOUR APP LOGIC: Henhouse"` in `farm.html`, and validates seeded `newGame` + `next-day` determinism in `node:vm`.

## Testing Ladder
- **Unit (`verify.mjs` / `vm`):** PASS (`node C:\Projects\chicken-farm\verify.mjs` exited 0: `chicken-farm verify.mjs: OK (bundle markers + seeded PRNG determinism passed)`).
- **Syntax:** PASS (`node --check C:\Projects\chicken-farm\build.mjs` and `node --check C:\Projects\chicken-farm\game.js` exited 0).
- **Integration (bundle markers & DOM IDs):** PASS (all 19 required DOM IDs present in `app.html` and `farm.html`; `YOUR APP LOGIC: Henhouse` and `Henhouse` title present in `farm.html`).
- **Component / E2E:** `n/a: live browser and Artifact Relay db/user host capabilities are unavailable in local CLI; game.js DOM/canvas bindings tested in node:vm and bridge wiring verified statically`.

## Positive + Pluto Witness
- **Positive:** Identical seeds (`qa-seed-1`) produce identical initial and post-`next-day` snapshots across two isolated `vm` harnesses.
- **Pluto Witness:** `REMOTE_ACTIONS.newGame({ seed: 123 })` and 41-char seed reject cleanly with `"seed" must be text of at most 40 characters`; `buy-fence` deducts 60 -> 0 coins (`fence: true`), and subsequent `buy-fence`, `buy-hen`, and `collect` clicks are safe no-ops when unaffordable/built/empty.

## Advisory Notes
1. `build.mjs:10` / `farm.html:135-136`: Duplicate `</section>` tag emitted after `app.html` (non-blocking in HTML5 parsers).
2. `build.mjs:3`: Hardcoded local user path for `KIT` `starter.html`.
3. `verify.mjs:10-15`: Marker verification uses string checks rather than DOM parsing or executing the script extracted from `farm.html`.

**Verdict: PASS**

### Attachments
- `_cases/attachments/C051/T001-qa.md`
