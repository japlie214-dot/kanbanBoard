---
id: C153
title: "T087 QA verdict: FAIL (health path scrub leaks; CHANGELOG overclaims)"
kind: qa
author: kb-qa
created_at: "2026-12-08T13:07:05Z"
updated_at: "2026-12-08T13:07:05Z"
tickets:
  - "memberberries/release/T087"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T087\": \"0.39.0: memb web shows evidence (sessions, chunk states) and health (doctor checks without paths)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T13:07:05Z)
## Ponytail Diff
- Shape is minimal and fits the scope: `memb_scroll::evidence_overview` (no text, counts and states only), `viewer::evidence` / `viewer::health` with zero-argument checks, two read-only routes behind the existing access key, two HTML sections built with `h()` and `style.setProperty` only.
- Advisory only: `evidence_overview` deserialises every chunk on each request and has no pagination. Acceptable for this release.

## Testing Ladder
- unit: `cargo test -p memb-scroll evidence_overview` -> 1 passed. `cargo test -p memb --bin memb web` -> 3 passed. `cargo test -p memb --bin memb health_text` -> 1 passed. `cargo test -p memb --test node_rename` -> 3 passed.
- integration: `C:\tmp\w039-workspace.log` -> 51 `test result` lines, 0 with failures, 531 passed. Not re-run, per instruction.
- component: viewer.html browser check on a scratch folder is in the execution log only. Not reproduced by QA.
- e2e: n/a: the real store was not touched.

## Positive + Pluto Witness
- Positive: evidence overview counts, caps and staging move (waiting to staged) are asserted. Web test gets 200 with the key for `/api/evidence` and `/api/health`.
- Witness: 403 without the key and 400 with `?query=x` on both routes are asserted. "private words" never appears in the overview. `scrub_paths` drops the data folder, home folder and drive paths in both slash styles.
- Gap: the scrub witness does not include a drive path that contains a space.

## Findings (P1, reject)
1. `crates/memb/src/viewer.rs` `scrub_paths`: the drive-path branch stops at `' '`, so `C:\Program Files\nodejs\npx.cmd` becomes `<path>Files\nodejs\npx.cmd`. This is the normal output of `crates/memb/src/diag.rs:134` (`{what} \`{program}\` found at {path}`) for any command installed under Program Files. The install folder tail reaches the health reply. UNC paths (`\\server\share`) are also not scrubbed. The test `health_text_never_names_a_path` uses no space and misses this.
2. `CHANGELOG.md` 0.39.0 Health bullet says "Every path is replaced in the text ... so the page never says where anything lives", and `wiki/Inspector.md` says "without any path". Both are false given finding 1. T3 requirement "says nothing false" fails.

Minimal fix: in the drive branch of `scrub_paths`, consume to end of line or to `, ` / `; ` / ` (` boundaries; add an assertion on `found at C:\Program Files\nodejs\npx.cmd` that "Program", "nodejs" and "npx" are absent. Either also state the UNC and space limit in CHANGELOG and Inspector instead of "every path".

## Advisory Notes
- Versions: Cargo.toml and the four packages/ manifests say 0.39.0. Correct.
- Code greps: viewer.html has no innerHTML, outerHTML, insertAdjacentHTML or inline style/handler attributes in the new code. The word "note" appears in .rs/.html only as compatibility aliases, which node_rename allows.
- CHANGELOG still-missing list (real search, curator drill-down, version compare) matches the page.

## Checkpoints
- T1: pass (tests above; full workspace log counted, not rerun).
- T2: FAIL on the scrub gap (finding 1).
- T3: FAIL on the CHANGELOG and Inspector overclaim (finding 2).

Verdict: FAIL
