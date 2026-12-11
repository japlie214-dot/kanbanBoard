---
id: C177
title: "kb-qa verdict T001: FAIL (P1 inspiration_save input validation and path traversal)"
kind: qa
author: kb-qa
created_at: "2026-12-10T06:05:39Z"
updated_at: "2026-12-10T06:05:39Z"
tickets:
  - "deckspec/search-engine/T001"
projects:
  - "deckspec"
epics:
  - "deckspec/search-engine"
ticket_titles_json: "{\"deckspec/search-engine/T001\": \"MCP server, Inspiration search engine, memb wrapper, web app as MCP client\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T06:05:39Z)
## Ponytail Diff
- git status shows everything untracked (no commit baseline), so the audit ran on the working tree files listed in the ticket.
- server/tools.mjs:226-244 (`saveInspiration`) checks only `owner_confirmed`, the five tag lists, and the slides folder. It does not check `id`, `ground`, `name`, or `summary` at runtime.
- server/tools.mjs:76 declares `id` pattern `^[a-z][a-z0-9-]{1,40}$` and tools.mjs:85 declares `ground` as an enum, but neither is enforced. server/deckspec.mjs:103 passes `params.arguments` straight to `callTool` with no schema validation.
- Hypotheses checked: (1) schema-only validation, confirmed; (2) path traversal through `id`, confirmed at tools.mjs:236 `join(ctx.projectLibrary, "inspirations", a.id)`.

## Testing Ladder
- unit: n/a: <no unit rung in this ticket; the test file is end-to-end>
- integration: `node --test "server/test/*.test.mjs"` -> pass 10, fail 0.
- component: `python -X utf8 scripts/check-library.py` -> 12 inspirations, 0 problems, exit 0.
- e2e: `claude plugin validate --strict .` -> Validation passed. Warnings only: ICON_MISSING and "Hosts not declared" for network.hosts. Non-blocking.
- Repo state after probes: `git status --short` still 13 entries; no repo files were written. Probes used scratchpad folders and MEMB_DATA_DIR pointed at a scratchpad folder.

## Positive + Pluto Witness
Positive (live stdio server, temp project dir):
- inspiration_search occasion-free keyword query returns Ledger as best fit, Town Hall as contrast, plus text ending "Next: inspiration_get an id to study it." structuredContent matches the text counts (total 12, results array).
- inspiration_save with valid tags and owner_confirmed true saves `ok-proof`, text and structuredContent agree.
Negative witnesses (isError true, clean):
- inspiration_get id "nope": lists valid ids.
- owner_confirmed missing: refused.
- off-list occasion "not-a-tag": refused with values list.
- slides_dir missing: refused.
Defects (proven by probe, files written under the temp project folder):
1. server/tools.mjs:236 path traversal. id "../../escaped" returned isError false and wrote `<project>/.deckspec/escaped/{inspiration.json,character.md,slides/s1.png,thumb.png}`, outside `.deckspec/library/inspirations`.
2. id "Bad Id!" accepted and created folder `.deckspec/library/inspirations/Bad Id!`. Violates the declared pattern at tools.mjs:76.
3. ground "neon" accepted and written to inspiration.json (tools.mjs:242). Violates the enum at tools.mjs:85.
4. name and summary are never checked, so empty or missing values pass through to character.md.

## Advisory Notes
- The "a occasion" grammar in the error text (tools.mjs:230) should be "an occasion" for vowels; cosmetic.
- inspiration_save success text (tools.mjs:249) does not name a next step; minor.
- Plugin validate ICON_MISSING and network.hosts warnings are outside this ticket's Prove but worth a follow-up before the directory submission.
- Concise agent text and structuredContent agreement hold for the probed tools.

## Verdict: FAIL
Reject to build (P1). Minimal fix: validate in saveInspiration before any path use. Require `/^[a-z][a-z0-9-]{1,40}$/` for `a.id`, check `a.ground` in `v.ground.values`, require non-empty `name` and `summary`, and resolve the target and confirm it stays inside `join(projectLibrary, "inspirations")`. Add a negative test for "../x", "Bad Id!", and ground "neon" in server/test/server.test.mjs near line 110.
