---
id: C154
title: "T087 re-audit after C153: scrub still leaks Program Files (x86)"
kind: qa
author: kb-qa
created_at: "2026-12-08T13:09:43Z"
updated_at: "2026-12-08T13:09:43Z"
tickets:
  - "memberberries/release/T087"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T087\": \"0.39.0: memb web shows evidence (sessions, chunk states) and health (doctor checks without paths)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T13:09:43Z)
## Ponytail Diff
- scrub_paths and path_ends_at (crates/memb/src/viewer.rs:114-180) read as C153 described: a path runs to `;`, `)`, quote, backtick, line end, comma+space, or space+`(`. Drive, UNC and marker tails handled.
- Hypothesis checked: a folder name containing ` (` ends the path early. Confirmed. `path_ends_at` returns true at the space before `(`, so the tail leaks.

## Testing Ladder
- unit: `cargo test -p memb --bin memb health_text` -> 1 passed (health_text_never_names_a_path).
- component/integration: `cargo test -p memb --bin memb web` -> 3 passed (403/400/no path on /api/health and /api/evidence).
- Earlier: `cargo test -p memb --bin memb` 106 passed; node_rename 3 passed (from T1 record).
- e2e: n/a: the fix is a pure text function, covered by the unit test.
- Not re-run: the full workspace (per instruction; log C:\tmp\w039-workspace.log predates the C153 fix).

## Positive + Pluto Witness
- Positive: Program Files (no paren), UNC, `D:\My Tools\bin`, `(ok)` and `done` survive as the test asserts.
- Witness (P1, reproduced with a scratch copy of scrub_paths, same code):
  - input: `npx `npx` found at C:\Program Files (x86)\nodejs\npx.cmd`
  - output: `npx `npx` found at <path> (x86)\nodejs\npx.cmd`
  - leaks `(x86)`, `nodejs`, `npx.cmd`. Same for the shim sentence at diag.rs:129 (`shim ({path})`).
  - memb prints these paths: diag.rs:134 (`found at {path}`) and diag.rs:129 both print PATH-resolved paths, and `Program Files (x86)` is a standard location.
- Documented claim: CHANGELOG 0.39.0 Health bullet says "a folder name with a space in it (`Program Files`) go whole" and "Every Windows path in the text is replaced". Both are false for this shape.
- Not a documented limit: the relative, Unix-style and unknown shapes are the only documented limits.

## Advisory Notes
- Fix candidate: do not end a drive path at ` (` when the text inside the parentheses is part of the folder (for example, end only at `(` followed by a non-path word, or treat `Program Files (x86)` as a known name), then add `Program Files (x86)` to health_text_never_names_a_path. Either fix the code and the CHANGELOG line or narrow the claim.
- Other doctor sentences checked (diag.rs 129, 134, 216, 221, 497, 550): they end in `)`, `;`, end of line, or a marker. Only the ` (` rule leaks.

## Verdict: FAIL
Reason: P1, a proven leak in a path memb prints, plus a CHANGELOG/wiki overclaim. Return to in-progress for the fix and a test. Checkpoints: T1 pass (health_text, web green); T2 partial (test lacks the (x86) shape); T3 fail (CHANGELOG 0.39.0 Health bullet overclaims).
