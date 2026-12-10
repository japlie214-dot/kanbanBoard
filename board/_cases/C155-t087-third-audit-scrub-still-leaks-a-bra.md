---
id: C155
title: "T087 third audit: scrub still leaks a bracketed folder name"
kind: qa
author: kb-qa
created_at: "2026-12-08T13:13:21Z"
updated_at: "2026-12-08T13:13:21Z"
tickets:
  - "memberberries/release/T087"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T087\": \"0.39.0: memb web shows evidence (sessions, chunk states) and health (doctor checks without paths)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T13:13:21Z)
## Ponytail Diff
- Diff reviewed: crates/memb/src/viewer.rs path_ends_at and scrub_paths (lines 114-176). The C154 fix is in place: `)` does not end a path when a slash follows, and a space before `(` does not end it when a `)` within 14 characters is followed by a slash.
- Hypothesis: the 14-character window (viewer.rs:124 `i + 2..i + 16`) is the remaining gap. A folder name whose closing `)` is further away is treated as a real end of path, and its tail is printed.

## Testing Ladder
- unit: `cargo test -p memb --bin memb health_text` -> health_text_never_names_a_path ok.
- unit/component: `cargo test -p memb --bin memb web` -> 3 passed.
- full memb bin: `cargo test -p memb --bin memb` -> 106 passed, 0 failed.
- Probe (scratch copy of the scrub functions, source not edited): the output lines were
  - `MEMB_GEMMA_MODEL_DIR=<path> (Quantized Build 2026)\onnx lacks tokenizer.json`
  - `found at <path> (ok)` and `installed in <path>; memb uses it` (fine)
- The first probe line is a leak. The MEMB_GEMMA_MODEL_DIR sentence is built at crates/memb/src/diag.rs:370 with `dir.display()` from a user-set environment variable, and it reaches health through scrub_paths.
- e2e: n/a (no live memb web run this pass).

## Positive + Pluto Witness
- Positive: Program Files (x86), Tools (old), UNC and drive paths are scrubbed whole, and "(ok)" and "done" survive. Confirmed by the test and probe.
- Witness: a bracketed folder name with its `)` more than 14 characters after `(` leaks `(Quantized Build 2026)\onnx`. This is a real, reachable doctor sentence, not a documented limit.

## Advisory Notes
- CHANGELOG 0.39.0 health bullet says a space before `(` "that is not part of a folder name" ends the path. The code ends it at a 14-character window instead, so the CHANGELOG does not match the code for long bracket names. Either widen the rule or state the 14-character limit.
- Checkpoints: T1 (tests) still green. T2 (negative and scrub tests) still green but incomplete for this shape. T3 (CHANGELOG) does not match the code yet.

## Verdict: FAIL
P1 (REJECT -> build): the health scrub still prints part of a user-set path (diag.rs:370 sentence), which the T087 Outcome and the test-fidelity "no path in any reply" rule forbid. Minimal fix: have path_ends_at keep a path going while a `(`...`)` group continues a slash path at any distance (remove the 14-character cap), add the probe line as an assertion in health_text_never_names_a_path, and align the CHANGELOG health bullet with the code.
