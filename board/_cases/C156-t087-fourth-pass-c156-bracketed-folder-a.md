---
id: C156
title: "T087 fourth pass C156: bracketed folder at path end still leaks"
kind: qa
author: kb-qa
created_at: "2026-12-08T13:15:37Z"
updated_at: "2026-12-08T13:15:37Z"
tickets:
  - "memberberries/release/T087"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T087\": \"0.39.0: memb web shows evidence (sessions, chunk states) and health (doctor checks without paths)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T13:15:37Z)
## Ponytail Diff
- `crates/memb/src/viewer.rs` `path_ends_at` (lines 114-128) and `scrub_paths` (131-): the 200-character bracket window and the `' ' + '('` rule are as the ticket describes. Diff is minimal; no validation or error handling was cut.

## Testing Ladder
- T1: `cargo test -p memb --bin memb health_text` -> 1 passed. `cargo test -p memb --bin memb web` -> 3 passed. Green.
- T2 and T3 not satisfied (see below).
- Scratch harness: `scrub_paths` and `path_ends_at` copied verbatim from viewer.rs into a standalone rustc build under the session scratchpad (no source edited).

## Positive + Pluto Witness
Realistic doctor sentences (diag.rs:370 and diag.rs:404) with a model dir whose last folder name is bracketed. Output is what `/api/health` returns:
- diag.rs:370 input `MEMB_GEMMA_MODEL_DIR=D:\models\Gemma Model (Quantized Build 2026) lacks tokenizer.json, ...` -> `MEMB_GEMMA_MODEL_DIR=<path> (Quantized Build 2026) lacks tokenizer.json, ...` LEAK
- diag.rs:404 input `... model files present in D:\models\Gemma Model (Quantized Build 2026)` -> `... present in <path> (Quantized Build 2026)` LEAK
- diag.rs:404 input `... Gemma Model (Quantized Build 2026); next` -> `<path> (Quantized Build 2026); next` LEAK
- `C:\Program Files (x86)` at end of text -> `<path> (x86)` LEAK
- Control: `D:\models\Gemma Model (Quantized Build 2026)\onnx\m.bin; next (ok)` -> `<path>; next (ok)` (passes).

Cause: a space followed by `(` ends the path when the closing bracket is not followed by a slash. The same rule ends the path at a `)` not followed by a slash. A bracket group that is the last part of a folder name therefore is not kept. The 200-character window only helps when a slash follows.

## Advisory Notes
- CHANGELOG 0.39.0 health bullet (line 13) states the same end rule, so the docs match the code. The defect is the code/rule, not the wording. Its limits sentence is accurate.

## Verdict: FAIL
P1 -> build. Fix: a path whose last component is a bracket group must keep the group. Options: do not end at `' ' + '('` unless the text after the closing bracket is a word-break pattern the checks print (for example `; ` or `(ok)` style); or treat `(`...`)` immediately after a path with a capital-led folder name as part of the path. Add the four inputs above to `health_text_never_names_a_path`, keep the control assertions, and update CHANGELOG line 13 if the end rule changes.
