---
id: C094
title: "T074 QA verdict: wording fixes 0.30.2, PASS with advisory notes"
kind: qa
author: kb-qa
created_at: "2026-12-04T06:00:05Z"
updated_at: "2026-12-04T06:00:05Z"
tickets:
  - "memberberries/release/T074"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T074\": \"Wording fixes from the live plugin test: define_form errors, retract values, limit messages, zero-match completeness (0.30.2)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T06:00:05Z)
## Verdict: PASS (P2 advisory notes only)

**Process and checkpoint audit.** Plan ticks A1, B1, T1, T2, T3 are all done, each with a matching proof line. The workspace log (12:48:52) is newer than every file under crates\ and scripts\ (newest source 12:32:21). Summed "test result" lines give 496 passed, 0 failed, 33 ignored, and workspace-test.exit reads exit=0 with 48 programs.

**Ponytail diff.** Every non-doc hunk was read: def.rs (locate_parse_error, shown, check_value, check_object, PARSE_PREFIX, retract text), main.rs (validation_hint, tool descriptions), pockets.rs (form_err, check_text), search_view.rs (test), pocket_tools.rs (test), and the version fields. No persisted key, table name, default, tool name, accepted-input rule or limit changed. The shape walk runs only after serde has already refused the input. Caller text is echoed only through shown() (plain names, else `?`). No path can appear.

**Testing ladder.**
- Unit: cargo fmt --check exit 0. cargo clippy --workspace --all-targets --locked -D warnings exit 0. memb-forms --lib 16 passed. memb limit_sentence_tests 1 passed. search_view an_empty_result 2 passed.
- Integration: pocket_tools 8 passed, including refusals_name_the_key_the_allowed_values_and_the_limit.
- Full workspace, rehearsal, release build, package and smoke: verified from the implementer's logs (not re-run, per instructions).
- e2e: n/a for this change (real-binary refusal test covers the wired boundary).

**Positive + negative witness.** Positive tests above pass. Negative discriminator: on a copy, shown() changed to echo input; a_refusal_of_the_shape_never_echoes_free_text FAILED ("SECRET leaked"). Repository not modified. The six controls in neg-controls.log read ALL CAUGHT (implementer's log).

**Advisory notes (P2).**
- A1: required-key lists in locate_parse_error are hand-maintained and not checked against serde defaults. Affects only the wording of already-refused definitions.
- A2: the stale worktree .claude\worktrees\agent-a4d233d7945fea8f4 still says 0.30.1. It is not in the repository tree; cleanup recommended.
- A3: the allowed-keys sentence order is pinned by a test; future key additions need the test updated.

**Version.** 0.30.2 in Cargo.toml, Cargo.lock (workspace members), the four package manifests and wiki/Phase-Coverage.md. CHANGELOG 0.30.2 entry present.

Full report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t074-qa-report.md
