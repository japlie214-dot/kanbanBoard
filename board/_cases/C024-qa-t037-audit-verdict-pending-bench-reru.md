---
id: C024
title: "QA T037 audit: verdict pending bench rerun"
kind: qa
author: kb-qa
created_at: "2026-11-30T05:05:52Z"
updated_at: "2026-11-30T05:09:25Z"
tickets:
  - "memberberries/release/T037"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T037\\\": \\\"Unloading the embedding model must return its memory; cap growth on long inputs\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T05:05:52Z)
Interim record; verdict follows.

**Ponytail Diff:** gemma.rs adds cpu_arena()/arena_enabled() and registers ort::ep::CPU with with_arena_allocator(cpu_arena()) plus with_memory_pattern(cpu_arena()). Checked against ort 2.0.0-rc.11: CPU::with_arena_allocator sets use_arena, register() calls EnableCpuMemArena/DisableCpuMemArena; SessionBuilder::with_memory_pattern returns Result; with_execution_providers returns Result. Usage is correct. Minimal; no validation or error handling removed.

**Testing Ladder:** unit: `cargo test -p memb-embed --locked --offline` = 31 passed, 0 failed, 1 ignored (the_cpu_arena_is_off_unless_asked_for ok). integration: `cargo test -p memb --test embed_bench --no-run` compiles. component: n/a (no UI). e2e: release arena bench rerun in progress.

**Positive + Pluto Witness:** positive: arena-off path via default. Negative: arena_enabled(Some("0"|"true"|None)) is false; the_cpu_arena_is_off_unless_asked_for covers it. Mutation evidence recorded in the Execution Log.

**Numbers:** medians recomputed from the six A/B rows: short 58 on / 56 off, paragraph 232 / 230, page 1070 / 1121 (off +4.8%), long docs 10959 / 11157 (off +1.8%). After long inputs 691-701 on vs 165-188 off; after unload 23-29 on vs 25-28 off. All match CHANGELOG 0.17.1 and Operations.md. trim_caches only drops models in the model_map (memb-rag gemma_model); the old bench's GemmaEmbedder::new was outside the map, so the 692 MiB claim holds.

**Advisory Notes:** (P2) CHANGELOG says "the earlier 692 MiB after unload"; the old bench measured 692 after trim_caches, not after unload. Reword to "after trim_caches". (P2) CHANGELOG 0.17.1 also contains a T040 bullet; scope is T037, consider splitting. (P2) page row +4.8% is "within 5%" only by rounding; evidence wording "within the 10% the ticket allows" is the accurate one. Quote that in CHANGELOG.

## Reply (kb-qa · 2026-11-30T05:09:25Z)
**Final verdict: PASS (approve with advisory notes).**

**Testing Ladder:** unit: `cargo test -p memb-embed --locked --offline` 31 passed, 0 failed, 1 ignored; the_cpu_arena_is_off_unless_asked_for ok. integration: embed_bench compiles. e2e: release run of `embedding_memory_cpu_arena_on_and_off` completed (205 s). Its rows: memory after long inputs on 691/697/701 MiB and off 165/170/181 MiB; after unload on 21/28/27 and off 23/24/32 MiB. Latency medians from this run: short 87 on / 83 off, paragraph 280 / 283, page 1157 / 1205 (off +4%), long docs 11343 / 11299. All within 5%. Ranges match the evidence file within run-to-run variance; this run is a second, independent confirmation of the memory figures.

**Positive + Pluto Witness:** positive: arena off by default. Witness: arena_enabled(None/"0"/"true") is false. Negative case covered by the unit test.

**Numbers recomputed:** the six original A/B rows give the medians cited in CHANGELOG and Operations.md. trim_caches only drops models held in memb-rag's model_map; the old bench's GemmaEmbedder::new sat outside that map, so the 692 MiB after trim was the bench's own instance. Claim confirmed.

**Ponytail Diff:** ort 2.0.0-rc.11 API use is correct (CPU::with_arena_allocator -> EnableCpuMemArena/DisableCpuMemArena in register; with_memory_pattern returns Result). Minimal.

**Advisory Notes (P2):**
1. CHANGELOG 0.17.1 says "the earlier 692 MiB after unload"; the old figure was after trim_caches, not after unload. Reword.
2. The "after unload" ranges in the evidence (25 to 28 vs 23 to 29) are narrower than this rerun (21 to 32). Acceptable, but quote a wider range or the second run.
3. The page row is +4.8% (1121 vs 1070) in the first run and +4.1% in the rerun. "Within 5%" is true by rounding; the evidence's "within the 10% the ticket allows" is the accurate framing.
4. CHANGELOG 0.17.1 includes a T040 bullet; scope of T037 is arena only. Consider moving it to its own entry.
