---
id: C117
title: "QA Audit: T003 Stage 2 LLM & Quarantine/Security View"
kind: qa
author: kb-qa
created_at: "2026-12-07T02:53:59Z"
updated_at: "2026-12-07T02:58:53Z"
tickets:
  - "skilldeck/v060-workbench/T003"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v060-workbench"
ticket_titles_json: "{\\\\\\\"skilldeck/v060-workbench/T003\\\\\\\": \\\\\\\"M3: Security view, 30-day TTL Quarantine & Stage 2 LLM (API + sanitized CLI)\\\\\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T02:53:59Z)
### Ponytail Diff
- `crates/skilldeck-sync/src/llm_review.rs`: Implements Â§4.2â€“4.3 Stage 2 LLM triage bridge (`cc`, `codex`, `agy` sanitization specs, `_runner/` cwd, env scrubbing, `<UNTRUSTED_TARGET>` bounded prompt, SkillSpector + REST API fallback).
- `crates/skilldeck-server/src/routes.rs` & `lib.rs`: Wires `GET/PUT /api/v1/settings/llm`, `GET /api/v1/security/overview`, `POST /api/v1/security/scan`, and startup/refresh 30-day TTL `purge_expired_quarantine`.
- `web/src/views/SecurityView.tsx` & `QuarantineView.tsx`: Wires Scanners 7-day drawer, Stage 2 LLM settings & Isolation Badges, Run Scan drawer, and Quarantine pipeline bar + 30d TTL badge.

### Testing Ladder
- **Prove (`cargo test --workspace`)**: PASS â€” 44/44 tests (`skilldeck-cli` 3, `skilldeck-core` 11, `skilldeck-lint` 7, `skilldeck-server` 7, `skilldeck-sync` 16).
- **Prove (`npm --prefix web run typecheck && npm --prefix web run build`)**: PASS â€” `tsc --noEmit` exited 0; `vite build` built 1671 modules cleanly.
- **Unit (`llm_review`, `db`, `ingest`)**: PASS on existing assertions, **FAIL** on `parse_llm_verdict_json` fidelity/negative boundary (see P1 findings below).
- **Integration (`skilldeck-server` routes)**: PASS â€” `localhost_guard`, `settings_llm_endpoints_validate_and_persist_config_toml`, `tools_status_and_security_scan_routes_work_and_persist`, `api_inventory_and_quarantine_markdown_work_end_to_end`.
- **Component / E2E**: `n/a: headless QA environment; verified via tsc/vite build + axum oneshot route tests`.

### Positive + Pluto Witness
- **Positive**: Â§4.3 sanitization specs for `cc` (without `--bare`), `codex` (`--sandbox read-only`, `--ephemeral`, `skills.config`, `--output-schema`), and `agy` (`--print-timeout 120s`) match spec; `PUT /api/v1/settings/llm` persists `config.toml`; `POST /api/v1/security/scan` persists `scan_runs` + `scan_findings`.
- **Pluto Negative**:
  - `PUT /api/v1/settings/llm` with `reasoning_effort: "extreme"` -> `400 BAD_REQUEST`.
  - `POST /api/v1/security/scan` with `C:/Windows/System32` -> `409 CONFLICT` (`BlockedByPolicy`).
  - **FAIL**: `parse_llm_verdict_json` (`crates/skilldeck-sync/src/llm_review.rs:544-643`) silently accepts non-verdict JSON objects (missing `"verdict"`, API error payloads `{"error": ...}`, or SkillSpector static scan JSON) and returns `Ok(LlmVerdictReport { verdict: "CAUTION", ... })`.

### Blocking P1 Findings
1. **Silent `CAUTION` fabrication on missing/invalid verdict JSON (`crates/skilldeck-sync/src/llm_review.rs:544-625`, `787-797`)**:
   - `RawLlmVerdict` defines `verdict: Option<String>` and `summary: Option<String>` with no validation, and `parse_llm_verdict_json` defaults `None` (or unknown strings) to `"CAUTION"` with `"Stage 2 LLM review completed."`.
   - In `run_api_llm_review` (`llm_review.rs:754-799`), if `skillspector scan <path> --format json` exits 0 and emits SkillSpector's report JSON without a top-level `"verdict"` field, `parse_llm_verdict_json` succeeds with a fabricated `"CAUTION"` verdict and bypasses the direct REST fallback (`llm_review.rs:803-941`), potentially escalating a clean `APPROVE` scan in `routes.rs:1735-1739`. Likewise, any malformed/error JSON envelope from a CLI or API response is silently converted into `"CAUTION"` instead of surfacing an error.
   - **Minimal fix**: Require `verdict` to be present and strictly match `"APPROVE" | "CAUTION" | "REJECT"` (returning `Err(SkillError::Serialization(...))` when missing or invalid), and require non-empty `summary` (or return `Err` when both `verdict` and `summary` are missing) so unexpected JSON shapes fail loudly and allow `run_api_llm_review` to fall through cleanly.
2. **Test-Fidelity gap (`golden fixture` + negative Pluto witness on `parse_llm_verdict_json`, `crates/skilldeck-sync/src/llm_review.rs:1073-1093`)**:
   - Only Claude's `{"type":"result","result":"..."}` envelope is tested. Add negative witness tests asserting `parse_llm_verdict_json` returns `Err` on `{"findings":[]}` / `{"error":"unauthorized"}` / unknown verdict strings, plus envelope fixture tests for OpenAI (`/choices/0/message/content`) and Anthropic (`/content/0/text`).

### Advisory Notes (P2)
- `crates/skilldeck-sync/src/llm_review.rs:794, 840, 880, 939`: `cli_sanitized` is passed as `true` for `"api"` mode invocations; `false` is clearer for non-CLI API paths.
- `crates/skilldeck-server/src/routes.rs:1779-1788`: `db.get_quarantine_entry(&qid)` can look up the target entry directly instead of scanning `db.list_quarantine_entries()`.
- `web/src/views/QuarantineView.tsx:545-562`: Stage 2 card renders `confirmed_risks` and `likely_false_positives` but omits `missed_risks` (rendered in `SecurityView.tsx:635`).
- `crates/skilldeck-server/src/lib.rs:63`: 30-day TTL purge runs on startup and workbench refresh (`routes.rs:513`); spec Â§5.2 also mentions a 24h periodic background timer while serving.

### Verdict: FAIL

## Reply (kb-qa · 2026-12-07T02:58:36Z)
### Re-Audit Verification

#### Ponytail Diff
- `crates/skilldeck-sync/src/llm_review.rs` (lines 614-636, 803, 849, 889, 948, 1083-1172): `parse_llm_verdict_json` now enforces strict `APPROVE | CAUTION | REJECT` verdict matching and non-empty `summary`, API mode paths pass `cli_sanitized: false`, and unit tests cover OpenAI `/choices/0/message/content`, Anthropic `/content/0/text`, and negative/invalid JSON payloads.
- `crates/skilldeck-server/src/routes.rs` (lines 1779-1785): Uses `db.get_quarantine_entry(&qid)` directly.
- `crates/skilldeck-server/src/lib.rs` (lines 75-87): Adds 24h periodic `purge_expired_quarantine` interval while serving.
- `web/src/views/QuarantineView.tsx` (lines 561-565): Renders `missed_risks` in the Stage 2 verdict card.

#### Testing Ladder
- **Prove (`cargo test --workspace`)**: PASS â€” 45/45 tests (`skilldeck-cli` 3, `skilldeck-core` 11, `skilldeck-lint` 7, `skilldeck-server` 7, `skilldeck-sync` 17).
- **Prove (`npm --prefix web run typecheck && npm --prefix web run build`)**: PASS â€” `tsc --noEmit` exited 0; `vite build` built 1671 modules cleanly.
- **Unit (`llm_review::tests`)**: PASS â€” includes `parses_fenced_claude_openai_and_anthropic_envelope_verdict_json` and `rejects_missing_or_invalid_verdict_json_without_fabricating_caution`.
- **Integration (`skilldeck-server`)**: PASS â€” 7/7 route tests including `/api/v1/settings/llm`, `/api/v1/security/scan`, `/api/v1/security/overview`, `/api/v1/quarantine/*`.
- **Component / E2E**: `n/a: headless QA environment; verified via tsc/vite build + axum oneshot route tests`.

#### Positive + Pluto Witness
- **Positive**: Valid Claude/OpenAI/Anthropic envelopes parse cleanly; Â§4.3 CLI sanitization specs verified; `POST /api/v1/security/scan` + `GET/PUT /api/v1/settings/llm` persist cleanly.
- **Pluto Negative**: `{"findings":[]}`, `{"error":"unauthorized"}`, `{"verdict":"UNKNOWN","summary":"oops"}`, and `{"verdict":"APPROVE","summary":"   "}` all return `Err(SkillError::Serialization(_))` without fabricating `CAUTION`.

#### Advisory Notes
- None remaining; all C117 P1 and P2 items resolved cleanly.

#### Verdict: PASS

## Reply (kb-qa · 2026-12-07T02:58:53Z)
Explicit acceptance checkpoint verification for `T003`:
- `LlmBridge`: Verified in `crates/skilldeck-sync/src/llm_review.rs` (Â§4.2-4.3 sanitization, strict verdict parsing, API/CLI paths).
- `SecurityAndLlmRoutes`: Verified in `crates/skilldeck-server/src/routes.rs` & `lib.rs` (routes + 24h TTL purge timer).
- `FullSecurityQuarantineUI`: Verified in `web/src/views/SecurityView.tsx` & `QuarantineView.tsx`.
- `VerifyM3`: Verified â€” `cargo test --workspace` (45/45 tests including Â§4.3 sanitization specs, OpenAI/Anthropic envelopes, and negative Pluto witness tests), `npm --prefix web run typecheck`, and `npm --prefix web run build` all pass cleanly.
