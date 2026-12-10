---
id: C004
title: "T042 QA verdict: shared embedding service"
kind: qa
author: kb-qa
created_at: "2026-11-27T02:32:54Z"
updated_at: "2026-11-27T02:32:54Z"
tickets:
  - "memberberries/release/T042"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T042\": \"One shared embedding service for all hosts and hooks (one resident model, per-user named pipe)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T02:32:54Z)
Verdict: PASS with advisory notes. Full evidence: scratchpad t042-qa-evidence.md (Process & Checkpoint Audit, Diff Review, Living Architecture, Positive Tests, Negative Discriminator Tests).

Tests: memb-win and memb-embed unit suites pass; embed_service integration test passes. Live with the release binary: cold captured search 17.3 s with output returned; warm 0.80 s; stop and status correct; second instance refused in 365 ms; MEMB_EMBED_SERVICE=0 never starts the pipe.

Advisory: the release binary reports memb 0.13.0 while Cargo.toml is 0.13.1, so rebuild before release. Not verified live: oversize-frame pipe probe (PowerShell connect timed out), and the hook wait when the service runs with an unloaded model (Kick mode deadline 90 s vs hook timeout 10 s).
