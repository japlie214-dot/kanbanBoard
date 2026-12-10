---
id: C025
title: "T040 QA verdict: hook latency proof"
kind: qa
author: kb-qa
created_at: "2026-11-30T05:08:25Z"
updated_at: "2026-11-30T05:08:25Z"
tickets:
  - "memberberries/release/T040"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T040\": \"Hooks must not load the in-process embedding model on every prompt (3 to 6 s per load)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T05:08:25Z)
## Ponytail Diff
No product code changed for T040 (git status: only crates/memb/tests/hook_latency.rs and evidence/t040-hook-latency.md are T040 files). Traced the path: hook() sets MEMB_EMBED_SERVICE_START=kick (main.rs:888); configure_embedding_service builds StartMode::Kick (main.rs:1081); gemma_embed (memb-rag lib.rs:144) routes to service_embed when SERVICE is set; call_deadline(Kick)=2 s (lib.rs:86). Kick + NotRunning starts the service and returns lexical at once; Failed sets SERVICE_GAVE_UP so later embeds skip the wait. Shape is minimal and correct.

## Testing Ladder
- unit: n/a: no unit change. cargo test -p memb --locked --offline: all suites pass (44, 5, 7, 5, 1, 9, 7 passed; 0 failed).
- integration: hook_latency (release, --ignored, MEMB_BENCH_GEMMA_DIR set): PASS in 15.1 s. Timings 0.52 / 2.36 / 0.56 / 0.48 s, each injected the ledger note. Against the evidence table 0.23 / 2.25 / 0.37 / 0.39: within normal variation (hook 2 at the 2 s deadline, others under 1 s).
- component: n/a: the hook process is covered by the integration run above.
- e2e: n/a: no UI or external service path in this ticket.
- Leftover check: no memb process running afterwards (Get-Process memb empty); no memb-hooklat temp directory left.

## Positive + Pluto Witness
- Positive: the hook returns the lexical hit with the model installed, under 3.5 s each.
- Witness (test isolation): own MEMB_DATA_DIR under temp_dir with pid suffix; pipe name follows the data directory; StopService Drop runs embed-service stop for that directory and removes it. It does not touch the user's store or the service pipe of LOCALAPPDATA. Env MEMB_EMBED_SERVICE and MEMB_EMBED_DISABLE are removed for the child only.
- Negative witness: the assertion fails above 3.5 s or with no lexical hit. Not mutation-tested here.

## Advisory Notes
1. Platform scope: service_embed and start_service are #[cfg(windows)] (memb-rag lib.rs:93, 147); on non-Windows gemma_embed falls back to the in-process model on every hook. Install.md states Windows x64 is the first and only target, so this is out of scope for T040, but the evidence claim "the hook process never loads the model" holds only on Windows and should say so.
2. Evidence states the in-process path is used with MEMB_EMBED_SERVICE=0. It does not mention the fallback when current_exe() fails (configure returns early, SERVICE unset). Minor, worth one line.
3. CHANGELOG 0.17.1 T040 line matches the evidence: it states the 2.25 s cold case (deadline) and that the claim was fixed by the service since 0.13.0. No overclaim found. The T1 checkpoint in the evidence admits hook 2 pays up to 2 s once.
4. The test measures only one model and one machine (evidence says so).

Verdict: PASS
