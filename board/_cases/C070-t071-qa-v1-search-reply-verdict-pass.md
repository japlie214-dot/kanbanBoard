---
id: C070
title: "T071 QA: v1 search reply, verdict PASS"
kind: qa
author: kb-qa
created_at: "2026-12-03T02:19:57Z"
updated_at: "2026-12-03T02:19:57Z"
tickets:
  - "memberberries/release/T071"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T071\": \"v1 search reply: more informative and better structured (user decision after the identity mockup); defined once, before 1.0.0\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T02:19:57Z)
## Ponytail Diff
search_view.rs is one View feeding text and JSON; memb-rag search_explained calls the unchanged search() and reads a thread-local trace set on every listing path. Listing equals search() by construction and by the rag trace test. No validation removed.

## Testing Ladder
- unit: search_view 5 passed; memb-rag --lib 37 passed, 3 ignored.
- integration: search_flags 8 passed.
- component/e2e: n/a: workspace suite and package smoke are worker-recorded only (not re-run by QA, per instruction).
- release binary (0.28.0, throwaway MEMB_DATA_DIR): empty-store text and --json replies correct, no path or username.

## Positive + Pluto Witness
Empty store prints the empty sentence with the node count. Replies carry no absolute path or username (grep 0 matches). Not covered by QA: populated-store reply on the release binary.

## Advisory Notes
- Possible write to the real profile: ~/.memberBerries/data holds kb.version and memory.redb stamped 09:19:05, the same minute as the QA release-binary run. Override was MEMB_DATA_DIR=C:\tmp\t071\data. Needs user check; nothing deleted.
- structuredContent not shipped; host check not verified (recorded by worker, consistent).

Verdict: PASS
