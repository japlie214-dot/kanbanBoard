---
id: C125
title: "T081 QA verdict: reject (P1 conversation text in run log)"
kind: qa
author: kb-qa
created_at: "2026-12-07T07:51:35Z"
updated_at: "2026-12-07T07:55:45Z"
tickets:
  - "memberberries/release/T081"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T081\\\": \\\"Curator as a subagent: memb mcp --curator (0.34.0)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T07:51:35Z)
## Ponytail Diff
- curate.rs run_agentic / run_text / resolve_after and curator_mcp.rs propose/defer/withdraw/serve reviewed in the raw diff. Minimal; no validation cut. The chain hands only unsettled packets to the text models (`text_packets = pass.unsettled`), and `judged` records only settled and text-judged hashes.
- Auth: serve() refuses without MEMB_INTERNAL=1, a valid run id, a spec file whose token matches, and an unexpired deadline. Deadline is checked per tools/call (spec expires = start + 600 s + 120 s). No tool-call limit. Cap 16 is enforced on live (non-withdrawn) proposals in the server.
- Refusals name the field or rule (parse_proposal, check_graph, defer reasons, after_proposals index).

## Testing Ladder
- cargo test -p memb --test curator_server: 4 passed, 1 ignored (real model, not run).
- cargo test -p memb --test curate: 8 passed, 5 ignored (real models, not run).
- cargo test -p memb-curator: 37 passed.
- cargo test -p memb --test node_rename: 3 passed.
- cargo clippy --workspace --all-targets --locked -- -D warnings: clean.
- Not run (by instruction or cost): workspace test; real-model tests; opencode_tools.py; agy_deny_probe.py. Probe defect claim comes from the ticket, not re-run.
- Test-fidelity: stub-agent tests drive the real server over stdio; the opencode tool list comes from the ticket's real probe record only (not re-run). Refusal and chain behavior covered by unit tests.

## Positive + Pluto Witness
- Positive: withdrawn proposals are excluded from proposals and cited (Outcome::read, agentic.rs ~line 232-236); curator_server test checks proposals and cited empty after withdraw. Withdraw cascade via `after` is covered. Ordered apply via resolve_after refuses with "apply proposal N first".
- Witness (defect): curator_mcp.rs defer() (~line 656) puts the agent's `remark` (up to 200 chars, written from conversation content) into the event extras. event_line writes every extra key, and curate.rs run_agentic renames the events file into logs/curator-runs/<run>.jsonl. curator_server.rs line ~608 asserts run.events() contains "scratch value", so the test pins the leak. This contradicts ticket check (6) and wiki/Operations.md ("logs\curator-runs ... no conversation text") and the CHANGELOG call-log claim.

## Advisory Notes
- P2: the run token is SipHash output from RandomState with incremented keys plus time and pid (curate.rs random_token), not an OS CSPRNG. The spec file (curator-run/<run>.json) holds the token in plaintext for the run window, so a same-user process with a shell could start `memb mcp --curator` by hand for up to about 12 minutes and queue up to 16 proposals (nothing applied). Fix: getrandom-based token, and avoid storing the token on disk (or restrict the file).
- P3: no sweep of stale curator-run files after a crash (spec with token and events remain). Expired specs are refused, but they accumulate. Sweep at run start.
- Advisory: `finish` marks every packet settled, including packets the agent never opened, and their hashes are recorded as judged for the TTL. This follows the tool text but drops evidence unseen. A packet also counts as settled when any one of its chunks is cited.
- Docs versions match 0.34.0 across Cargo.toml and four manifests. config.rs deny_unknown_fields supports the "older memb refuses the key" claim. protocol is validated to agentic or text.

Verdict: FAIL (reject to build). Defect: P1 remark leak into logs/curator-runs. Minimal fix: drop `remark` from the defer event extras (store its length only) or redact it; update the tool text, Operations, and the test assertion at curator_server.rs ~608.

## Reply (kb-qa · 2026-12-07T07:55:45Z)
## Re-audit of T081 after C125 rework

Verdict: PASS (approve, notes only).

Ponytail Diff: the rework is small. The remark is kept only in the run log (curator_mcp.rs defer, ~line 656), with MEMB_NO_CALL_TRANSCRIPTS=1 keeping only its length. The token now comes from web::page_nonce (BCryptGenRandom, USE_SYSTEM_PREFERRED_RNG, 128 bits) via random_token() -> Result. sweep_stale_runs removes curator-run files older than a day, called before each agentic run.

Testing Ladder (temp MEMB_DATA_DIR, no real-model calls, no workspace test):
- curator_server: 5 passed, 1 ignored (real model, not run). Includes the new a_defer_remark_is_kept_in_the_run_log_only_as_its_length_when_transcripts_are_off.
- curate: 8 passed, 5 ignored (real models, not run).
- memb-curator: 37 passed.
- node_rename: 3 passed.
- clippy --workspace --all-targets --locked -D warnings: clean.

Positive + Pluto Witness: the remark is written to the run log only with transcripts on, as documented in CHANGELOG 0.34.0 and wiki/Operations (the log holds the agent's own words, up to 200 chars). The env var passes through the opencode config (backend.rs ~line 141). The new test covers the length-only case. Withdrawn proposals still excluded from proposals and cited (unchanged).

Advisory Notes:
- The spec file still holds the run token in plaintext for the run window. A same-user process with a shell could already open the ledger directly, so this adds no capability beyond the owner's own. Accepted.
- finish marks unopened packets settled: accepted as designed and documented.
- The remark exception to "no conversation text" is documented, not removed. Owner decision; accepted.
