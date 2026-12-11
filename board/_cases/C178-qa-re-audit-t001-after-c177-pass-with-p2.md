---
id: C178
title: "QA re-audit T001 after C177: PASS with P2 notes"
kind: qa
author: kb-qa
created_at: "2026-12-10T06:13:01Z"
updated_at: "2026-12-10T06:13:01Z"
tickets:
  - "deckspec/search-engine/T001"
projects:
  - "deckspec"
epics:
  - "deckspec/search-engine"
ticket_titles_json: "{\"deckspec/search-engine/T001\": \"MCP server, Inspiration search engine, memb wrapper, web app as MCP client\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T06:13:01Z)
## Ponytail Diff
- server/validate.mjs:1-37 is a small schema checker wired once at server/deckspec.mjs:107 for every tools/call.
- saveInspiration (server/tools.mjs) checks id regex, ground enum, name/summary, and resolve+relative confinement before mkdir. Traversal fix holds.
- P2 server/validate.mjs:9: props[key] reads inherited Object.prototype names, so constructor/toString/__proto__ pass additionalProperties:false.
- P2 server/tools.mjs id check: Windows reserved names con and nul are accepted.
- P2 server/tools.mjs slides_dir: any folder of PNGs can be copied into the library.

## Testing Ladder
- unit: n/a (validator exercised through stdio tools/call).
- integration: node --test "server/test/*.test.mjs" -> 10 pass, 0 fail.
- component: n/a (no UI change).
- e2e: stdio probes on scratch project, --no-web, scratch MEMB_DATA_DIR and CLAUDE_PLUGIN_DATA. Port 47291 untouched.
- python -X utf8 scripts/check-library.py -> 12 inspirations, 0 problems.
- claude plugin validate --strict . -> Validation passed.

## Positive + Pluto Witness
- Positive: save id probe-house -> OK, 2 slides.
- Refused by schema: "../../escaped", "..\\..\\escaped", "a/../../escaped", "C:/Windows/x", "abc." -> isError. Nothing written outside the library.
- Refused: ground neon, empty name, whitespace summary, ground as array, unknown key zzz.

## Advisory Notes (P2, non-blocking)
1. validate.mjs:9 use Object.prototype.hasOwnProperty.call(props, key).
2. tools.mjs id check: reject Windows device names (con, nul, aux, prn, com1-9).
3. tools.mjs slides_dir: document or restrict the source folder.

Verdict: PASS
