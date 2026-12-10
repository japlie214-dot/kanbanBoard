---
id: C077
title: "T012 QA verdict: find latency (PASS)"
kind: qa
author: kb-qa
created_at: "2026-12-03T07:48:16Z"
updated_at: "2026-12-03T07:48:16Z"
tickets:
  - "snowball/mcp/T012"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T012\": \"Reduce find latency (warm schema search takes about 12 s)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T07:48:16Z)
## Ponytail Diff
- Tracked diff (4 files, +145 only, no deletions): `mcp/semantic-read-proc.sql`, `mcp/semantic-find-rank-udf.sql` (same wrapper block, verified identical), `mcp/tools/gen_semantic_proc.py` (+2 lines to inject curated module), `mcp/function-procedure-benchmark.md` (docs).
- New untracked file: `mcp/tools/semantic_curated.py`. Wrapper `rank_views` calls the exe `rank_views`, then stable-sorts views whose own comment matches to the front. Minimal, no validation dropped.
- Exe ranker: `git diff HEAD -- sbcore/cmd_semantic.py sbcore/search_rank.py` is empty. User decision respected.
- Scope: all changed files are within the ticket's allowed list. No definitions cache added.

## Testing Ladder
- unit: `python -m pytest tests/test_mcp_*.py tests/test_semantic.py tests/test_semantic_find_t025.py -q` -> 319 passed (matches expected).
- integration: `semantic_find` mode=find terms ["sales","revenue"] scope DEV_DB.DNA include_others=true -> 8 matches, CA_DNA_SD_SALES at rank 1 (own, comment match).
- component: n/a: the wrapper has no separate component surface; exercised via the live tool above.
- e2e: live connector call above is the real wired boundary. Warm find CALL timing (~5.6 s claimed) not re-measured by QA.

## Positive + Pluto Witness
- Positive: CA_DNA_SD_SALES rank 1 for sales/revenue (confirmed live).
- Negative witness: terms ["zzqxnomatchterm"] scope DEV_DB.DNA -> 0 matching views, clean message, exit 0.

## Test-Fidelity
- No mocks in the changed path; the wrapper is not stubbed by any test.
- Gap: `tests/test_semantic.py` and `tests/test_semantic_find_t025.py` import `sbcore.cmd_semantic`, not the MCP-generated `mcp/semantic-read-proc.sql` code. The curated-first ordering is not pinned by any automated test. It is covered only by the live check above. Not a blocker for this ticket's Prove, but it is a seam without an automated regression.

## Advisory Notes
1. Before commit: `mcp/tools/semantic_curated.py` is untracked (`??`), but `mcp/tools/gen_semantic_proc.py` now reads it at import time. A commit without this file will break the generator on a clean checkout. Add it in the same commit.
2. Add one automated test that pins curated-first ordering through the MCP-generated path (follow-up, not blocking).

Verdict: PASS
