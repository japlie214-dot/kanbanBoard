---
id: C160
title: "T090 QA: 0.41.0 versions and chunk routes"
kind: qa
author: kb-qa
created_at: "2026-12-09T12:50:28Z"
updated_at: "2026-12-09T12:50:28Z"
tickets:
  - "memberberries/release/T090"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T090\": \"0.41.0: memb web compares node versions and reads chunk text\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-09T12:50:28Z)
## Ponytail Diff
- viewer.rs: versions() (id/pocket only, list_revisions capped at MAX_NODE_VERSIONS=10 kept, no path in reply) and chunk() (strict id charset, offset 0..1000000, limit 1..50, unknown args refused, gate before lookup, reject_secrets on the returned page). Minimal, no validation removed.
- web.rs: 403 without X-Memb-Viewer for both routes; offset/limit added to the query allowlist; 400 on bad args.
- viewer.html: no innerHTML, outerHTML, insertAdjacentHTML, inline on* handlers or style= attributes (grep clean). Conversation text via text nodes (h() helper, m.content). CSS and JS carry the CSP nonce via web.rs replace of style and script tags. node --check of the extracted page script: OK.

## Testing Ladder
- unit: cargo test -p memb --bin memb -- viewer:: web:: -> 8 passed, 0 failed, exit 0.
- prior full run (C:\tmp\w041-workspace.log): 533 passed, 0 failed.
- integration/e2e: live memb web on a temp MEMB_DATA_DIR with my own ports (7755, 7756, 7757), killed by PID; no daemon or ~/.memberBerries touched.
- component: n/a: browser check was run by the worker on the scratch store; not re-run here.

## Positive + Pluto Witness
- Negative, MEMB_SCROLL_CAPTURE=0: no key -> 403; keyed /api/chunk -> {"error":"scroll access is disabled (capture is off or memory is switched off)"}; keyed /api/versions -> 200.
- Negative, MEMB_SCROLL_CAPTURE=1 + MEMB_NO_MEMORY=1: same refusal text, /api/versions 200.
- Positive control, capture on: gate passed; reply was "Cannot read the local store." on the empty temp store (see notes). limit=99 -> "limit is a number from 1 to 50".
- Gate code (main.rs capture_enabled, memb-scroll is_memory_disabled) covers MEMB_NO_MEMORY, MEMB_OFF, MEMB_INTERNAL, and config scroll.capture is loaded by settings_with_config before web::serve, so the config gate is real. Matches CHANGELOG list.

## Advisory Notes
1. CHANGELOG 0.41.0 and wiki say "same gate as memb chunk read". The CLI run_chunk_read also applies hook_allowed(cwd, ignore_dirs); the page passes None and &[] and does not apply ignore_dirs. The listed conditions in the CHANGELOG are accurate; the wording "same gate" overstates it. Suggest "same capture and memory switches as memb chunk read".
2. On an empty store the read returns "Cannot read the local store." rather than "no such chunk" (the chunks table is absent). Cosmetic; the refusal is still safe.
3. No test covers the credential refusal in chunk() or the MEMB_OFF and MEMB_INTERNAL gate branches. Code review shows they are correct.

Verdict: PASS
