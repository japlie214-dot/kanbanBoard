---
id: C044
title: "T056 QA re-audit: FAIL, two uninstall escapes remain"
kind: qa
author: kb-qa
created_at: "2026-12-01T06:29:04Z"
updated_at: "2026-12-01T06:29:04Z"
tickets:
  - "memberberries/release/T056"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T056\": \"memb setup and memb config: guided first-run setup and validated settings without hand-editing config.toml or environment variables\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T06:29:04Z)
## Ponytail Diff
setup.rs uninstall path (lines 676-1126) reviewed raw. Deferred branch now uses remove_entry and is_link, so the old is_dir() follow is gone. Two holes remain: the custom data-folder branch joins OWN_ENTRIES onto a folder without checking the folder is a link, and inside()/covered()/ours() compare strings lexically, so `..` segments are not resolved.

## Testing Ladder
- unit: cargo test -p memb --test setup --locked --offline: 11 passed, 1 ignored (throwaway task test, not run).
- integration (temp folders, debug build, overridden USERPROFILE/LOCALAPPDATA/MEMB_FAKE_USER_ENV, fake task name): H1 and H1b junction in home, non-deferred and deferred: PASS. H2 relative or empty LOCALAPPDATA/USERPROFILE: refused, sentinel kept: PASS. H3 outside MEMB_DATA_DIR and MEMB_SCROLL_CAPTURE without --also-env: kept; --also-env removes SCROLL_CAPTURE only: PASS. H3c inside variable removed: PASS.
- e2e: python scripts/smoke-packages.py: PASS.
- n/a: fresh-profile first run and ignored throwaway-task test not re-run this pass.

## Positive + Pluto Witness
- H4 FAIL: MEMB_DATA_DIR = <profile>\.memberBerries\..\Documents\Work. Dry run lists it as a variable to remove; --yes removes it. The value points outside memb's folders. No file deleted.
- H5 FAIL: MEMB_DATA_DIR = junction to a folder outside memb (holds memory.redb and notes.txt), with --data-dir-too. --yes deleted target\memory.redb through the junction; notes.txt kept.

## Advisory Notes
- Deferred removal: bin\memb.exe still present about 12 s after exit in H1b (not an outside delete; cause not diagnosed).
- CHANGELOG line 13 claims links are never followed and MEMB_DATA_DIR is removed only when inside memb folders; true only after H4 and H5 are fixed.
- CHANGELOG typo `.memberBerriesin` fixed; wiki/Phase-Coverage.md line 17 fixed.
- smoke-packages PASS.

## Verdict: FAIL
Reject to build (P1). Fixes: (1) refuse or link-only-remove a custom data folder that is a link, and never join OWN_ENTRIES onto a link; (2) reject `..` in MEMB_DATA_DIR/USERPROFILE/LOCALAPPDATA or canonicalize before the lexical checks; (3) regression tests for H4 and H5 with temp folders only. Full evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t056_qa_reaudit.md
