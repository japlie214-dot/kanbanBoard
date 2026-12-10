---
id: C069
title: "T069 QA verdict: partial and degraded flags on search replies"
kind: qa
author: kb-qa
created_at: "2026-12-02T09:58:22Z"
updated_at: "2026-12-02T09:58:22Z"
tickets:
  - "memberberries/release/T069"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T069\": \"Honest search replies: partial and degraded[] flags on every search reply (embed_offline, edges_capped, claims_capped, embed_pending), generalising the T060 keyword-only notice (before 1.0.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T09:58:22Z)
## Process & Checkpoint Audit
- kanban_qa start succeeded; ticket in verify; spec, ## Prove, Execution Log E1 to E5 and A1 read.
- Execution Log matches evidence/t069-partial-degraded.md (T1 checkpoint, command table, not-verified list).
- A1 acceptance: prior auditor's full workspace run (status_is_not_ready skipped, run alone passed) recorded in evidence. Full workspace suite not re-run, per scope.

## Diff Review
- memb-rag lib.rs: Signals fixed fields and NAMES order [embed_offline, embed_pending, edges_capped, claims_capped]; partial() is the OR of the four (lines 13-43).
- Thread-local reset on entry and taken on exit in search_report (lines 73-78): no flag leak between searches. Background builds run on their own thread.
- Flags raised: embed_offline lib.rs:66-69; embed_pending lib.rs:818; edges_capped and claims_capped at lib.rs:1030-31 and 1164-65.
- main.rs search_reply (1547-1549) always emits partial and degraded; notice only for embed_offline.
- No store or table change; memb-store adds read-only expand_one_hop_capped. evidence/t071-* untouched.

## Living Architecture
- wiki/Memory.md flag table (lines 48-57) matches code names, order and notice rule. Tool description (main.rs:2075) names all four flags.
- Caps quoted in wiki (8 edge slots, 4 claims per fact) not re-derived; advisory.

## Positive Tests
- cargo test -p memb --test search_flags --locked --offline (CARGO_TARGET_DIR=C:\tmp\t069\target, MEMB_* cleared): 6 passed, 0 failed. Covers clean reply, embed_offline with notice, embed_pending, edges_capped, claims_capped, CLI envelope, tool description.

## Negative Discriminator Tests
- Fits-so-no-flag cases for edges_capped and claims_capped; unreachable backend raises embed_offline only.
- Prior auditor unit runs (not redone): memb-rag --lib 36 passed, 3 ignored; memb-store --lib 39 passed, 1 ignored.

## T1 checkpoint
- E1 in evidence file lists where each flag is raised and the decisions; consistent with code.

## A1
- Prior auditor's record (full workspace with status_is_not_ready skipped, passed alone, release build 0.27.0, package.py, smoke-packages.py PASS) in evidence. Not re-run.

## Test-Fidelity
- Mock-Fidelity: stdio tests use the existing loopback fake embed server (as in T060), not captured real EmbeddingGemma output. Stated as a limitation in evidence; advisory since flags are reply-only and the seam is the real binary.
- Real Wiring: search_flags drives the real memb binary over stdio and CLI.
- Surface errors: search_report propagates errors via nodes?; no swallowed errors introduced.
- Resource hygiene: temp data folders; daemon, task and ~/.memberBerries untouched.

## Advisory Notes
- Older-binary compatibility rests on diff touching no write path; no rehearsal against a real 0.26.0 binary.
- embed_pending after a backend-less first MCP run is untested separately.

## Positive + Pluto Witness
- Positive: clean search and each flag on its witness path.
- Negative: each flag absent when its condition does not hold (fits-so-no-flag cases).

## Command to result
| Command | Result |
|---|---|
| cargo test -p memb --test search_flags --locked --offline | 6 passed, 0 failed |
| Evidence and wiki flag table vs code names | match |
| Prior auditor: memb-rag --lib / memb-store --lib | 36 passed 3 ignored / 39 passed 1 ignored |

Verdict: PASS
