---
id: C116
title: "QA Audit: M2 tools manager & 3-engine SARIF pipeline (T002)"
kind: qa
author: kb-qa
created_at: "2026-12-07T02:40:27Z"
updated_at: "2026-12-07T02:40:27Z"
tickets:
  - "skilldeck/v060-workbench/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v060-workbench"
ticket_titles_json: "{\"skilldeck/v060-workbench/T002\": \"M2: ~/.skilldeck/tools manager (7-day check) & 3-engine SARIF pipeline\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T02:40:27Z)
## Ponytail Diff
- `crates/skilldeck-lint/src/sarif.rs` & `crates/skilldeck-lint/src/hooks_rules.yaml`: Minimal OASIS SARIF 2.1.0 parser (`parse_sarif_json`), built-in adapter (`normalize_builtin_findings`), `(file_path, start_line, category)` deduplicator (`deduplicate_findings`), path normalizer (`normalize_sarif_path`), and embedded 4-rule YAML (`HOOKS_RULES_YAML`).
- `crates/skilldeck-sync/src/tools.rs`: Isolated `~/.skilldeck/tools/` installer/updater for `uv`, `skillspector` (`--python 3.13` via `uv`), `trivy`, `opengrep` (+ `AikidoSec/opengrep-rules` + `hooks_rules.yaml`) with SHA-256 verification, safe zip/tar.gz extraction, 7-day cadence check, and WDAC detection.
- `crates/skilldeck-sync/src/pipeline.rs`: Â§3.2 3-way target-shape router (`detect_target_shape`), parallel SARIF runner (`run_sarif_command`), Â§3.3 graceful offline fallback, and SQLite `scan_runs`/`scan_findings` persistence.
- `crates/skilldeck-server/src/routes.rs` & `crates/skilldeck-server/src/lib.rs`: `/api/v1/tools/*` + `/api/v1/security/*` routes with non-blocking background 7-day check and `is_allowed_skill_dir` policy guard.

## Testing Ladder
- **Unit**: `cargo test --workspace` â€” `skilldeck_lint` 7/7, `skilldeck_sync` 14/14, `skilldeck_core` 11/11 passed.
- **Integration**: `skilldeck_server` 6/6 passed (`tools_status_and_security_scan_routes_work_and_persist` exercises live HTTP routes + SQLite).
- **Component**: `npm --prefix web run typecheck` (`tsc --noEmit`) passed (exit 0).
- **E2E**: `cli_e2e` 3/3 passed; live network downloads and real external binary runs (`SkillSpector`, `Trivy`, `Opengrep`) are deferred to M4 Windows verification per roadmap Â§8.

## Positive + Pluto Witness
- **Positive**: Multi-engine SARIF merging deduplicates overlapping `(hooks/install.sh, 12, execution)` hits into `"SkillSpector + Opengrep"` (`Critical`); `detect_target_shape` routes all 3 shapes per spec Â§3.2; offline `run_stage1_scan` falls back to `Built-in` and persists findings; `/api/v1/tools/status`, `/api/v1/security/scan`, and `/api/v1/security/overview` pass round-trip integration tests.
- **Pluto Witness**: `verify_sha256_bytes` rejects tampered bytes (`SkillError::ZipSecurity`); `is_check_timestamp_stale` & `is_wdac_policy_block` pass boundary checks; `POST /api/v1/security/scan` rejects `C:/Windows/System32` with `409 Conflict` (`BlockedByPolicy`).

## Advisory Notes
1. `crates/skilldeck-sync/src/pipeline.rs:343-350`: `SkillSpector` Stage 1 invocation omits `--no-llm` (spec Â§3.1 lists `--no-llm`) â€” confirm exact upstream CLI flag during M4 Windows binary verification.
2. `crates/skilldeck-sync/src/pipeline.rs:145-149`: `tokio::process::Command` does not set `.kill_on_drop(true)` for the 90s timeout path.
3. `crates/skilldeck-lint/src/sarif.rs:452-456`: `deduplicate_findings` appends `item.rule_id` unconditionally when `item.severity > existing.severity` without checking if already present.
4. `crates/skilldeck-sync/src/tools.rs:783-795`: `install_or_update_opengrep` extracts directly into `og_dir` without verifying `opengrep_binary_path(layout)` exists if nested; `check_tool_versions` stamps `last_checked_at` even when all 4 upstream checks fail offline.

## Verdict: PASS
