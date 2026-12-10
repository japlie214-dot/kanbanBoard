---
id: C043
title: "T056 QA verdict: FAIL (uninstall safety defects)"
kind: qa
author: kb-qa
created_at: "2026-12-01T05:37:52Z"
updated_at: "2026-12-01T05:37:52Z"
tickets:
  - "memberberries/release/T056"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T056\": \"memb setup and memb config: guided first-run setup and validated settings without hand-editing config.toml or environment variables\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T05:37:52Z)
## Ponytail Diff
setup.rs (1054 lines) reads well and reuses Config::parse for validation. Hooks use data_root() and never run the first-run bootstrap. Daemon unit tests use daemon_enabled=false, and no test reaches real agy or codex.

## Testing Ladder
- unit and integration: tests/setup.rs and setup.rs unit tests pass in the background cargo run (18 suites ok at last check; completion not observed).
- component: scripts/smoke-packages.py PASS.
- e2e: not run (the ignored task test would register a real Task Scheduler entry).

## Positive + Pluto Witness
- Positive: config set and unset keep comments; first-run notice prints once; migrate refuses to overwrite.
- Witness P1 (env var): a user-chosen MEMB_DATA_DIR outside memb folders is listed for removal by `uninstall` (dry run, temp profile).
- Witness P2 (junction): with a junction at data pointing to a temp victim folder and a kept secrets folder under it, `uninstall --yes` run from home\bin deleted victim\other.txt. The kept secrets file survived. Cause: setup.rs ~line 881 uses p.is_dir() and follows junctions.
- Witness P3 (empty LOCALAPPDATA): with LOCALAPPDATA empty, `uninstall --yes` from a temp cwd deleted cwd\memberBerries (a relative path).

## Advisory Notes
- wiki/Phase-Coverage.md:17 still says curation is off unless daemon_enabled is set.
- CHANGELOG 0.21.0 first-run line has a typo: `%USERPROFILE%\.memberBerriesin` should be `\.memberBerries\bin`.
- CHANGELOG says MEMB_DATA_DIR is removed only when it points into memb's folders; the code also removes it when it equals the resolved root (P1).
- Uninstall does not stop an embed-service started from a host plugin folder.

## Verdict: FAIL
Reject to build: (1) junction traversal in the deferred uninstall branch deletes files outside the memb folder; (2) empty or relative USERPROFILE or LOCALAPPDATA deletes a cwd-relative folder; (3) MEMB_DATA_DIR is removed even when it is a user folder outside memb's folders, and MEMB_SCROLL_CAPTURE=1 is removed although memb never sets it. Acceptance A1 (fresh temp profile run plus uninstall) was not re-run. Evidence: the scratchpad file t056_qa_final.md.
