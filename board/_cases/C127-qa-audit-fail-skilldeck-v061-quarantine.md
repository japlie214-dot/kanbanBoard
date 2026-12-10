---
id: C127
title: "QA Audit FAIL: skilldeck/v061-quarantine-full-scan/T002 (3 P1 defects)"
kind: qa
author: kb-qa
created_at: "2026-12-07T09:33:55Z"
updated_at: "2026-12-07T09:38:15Z"
tickets:
  - "skilldeck/v061-quarantine-full-scan/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v061-quarantine-full-scan"
ticket_titles_json: "{\\\"skilldeck/v061-quarantine-full-scan/T002\\\": \\\"Stage 1 buckets, Marketplace.json CLI resolution & Stage 2 roaming field subagents\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T09:33:55Z)
## Ponytail Diff
Reviewed `git diff` across all 9 T002 files (`crates/skilldeck-lint/src/{lib.rs,sarif.rs,scanner.rs}`, `crates/skilldeck-sync/src/{lib.rs,pipeline.rs,marketplace.rs,llm_review.rs}`, `crates/skilldeck-server/src/{routes.rs,lib.rs}`), plus callers in `crates/skilldeck-core/src/paths.rs` and `crates/skilldeck-sync/src/ingest.rs`.

**3 P1 defects identified in the diff:**
1. **`crates/skilldeck-lint/src/sarif.rs:40-42` (`classify_attack_surface`)**: Checks `category == "secret_leak" || category == "misconfiguration"`, but `canonical_category_alias` (`crates/skilldeck-lint/src/sarif.rs:355-380`) emits `"secret"` and `"misconfig"`. Consequently, secret findings in code/scripts/config files (e.g., `scripts/deploy.py` with `category = "secret"`) miss `deps_secrets` and fall through to `"code"`, and infra misconfigs miss `deps_secrets`.
   - **Minimal fix**: Match `category == "secret" || category == "secret_leak"`, and route `"misconfig" | "misconfiguration"` to `deps_secrets` after checking `config_hooks` (so hook/manifest findings stay in `config_hooks`). Add unit tests for `"secret"` on a script path and `"misconfig"` on `docker-compose.yml` vs `hooks/hooks.json`.
2. **`crates/skilldeck-sync/src/llm_review.rs:22-61` (`VERDICT_SCHEMA_JSON`)**: Sets `"additionalProperties": false` with 7 keys in `"properties"` (having added `finding_annotations` and `new_risks`), but `"required"` still lists only 5 keys (`["verdict", "summary", "confirmed_risks", "likely_false_positives", "missed_risks"]`). OpenAI / `codex exec --output-schema` strict structured-output validation rejects schemas where `"additionalProperties": false` is set and any property key is missing from `"required"`.
   - **Minimal fix**: Add `"finding_annotations"` and `"new_risks"` to the top-level `"required"` array in `VERDICT_SCHEMA_JSON` (`build_bounded_review_prompt` already requests both fields, and `RawLlmVerdict` retains `#[serde(default)]` for API backwards compatibility). Add a unit test asserting every `additionalProperties: false` object in `VERDICT_SCHEMA_JSON` requires all of its `properties`.
3. **`crates/skilldeck-sync/src/llm_review.rs:438-448` (`build_roaming_cli_invocation_spec`) + `crates/skilldeck-server/src/routes.rs:868-874,1694`**: `is_allowed_skill_dir` returns `std::fs::canonicalize(candidate)` for quarantine directories, which on Windows carries a `\\?\` verbatim prefix (e.g. `\\?\C:\Users\...`). `post_security_scan` passes that canonicalized path to `run_stage2_llm_review`, and `build_roaming_cli_invocation_spec` emits `--allowedTools Read(//?/C:/.../**),Glob(//?/C:/.../**),Grep(//?/C:/.../**)` plus verbatim `cwd`, breaking Claude Code Windows path/glob matching under `--permission-mode dontAsk`.
   - **Minimal fix**: Strip `\\?\` (and convert `\\?\UNC\` -> `//`) when deriving `effective_cwd` and `--allowedTools` patterns in `build_roaming_cli_invocation_spec`, and add a unit test passing `Path::new(r"\\?\C:\vault\quarantine\q1\src")` verifying `--allowedTools` emits `Read(C:/vault/quarantine/q1/src/**)` without `//?/`.

## Testing Ladder
- **Unit (`cargo test --workspace`)**: PASS (`55/55`: `cli_e2e` 5, `skilldeck_core` 12, `skilldeck_lint` 8, `skilldeck_server` 8, `skilldeck_sync` 22). Missing coverage for `"secret"`/`"misconfig"` bucket routing, `VERDICT_SCHEMA_JSON` strict required-keys invariant, and Windows `\\?\` canonical path input to roaming `cc`.
- **Integration (`skilldeck_server` router tests + `cli_e2e`)**: PASS (8/8 server, 5/5 cli_e2e).
- **Component (`web/`)**: `n/a: backend/Rust-only ticket scope`.
- **E2E (`codex exec --output-schema` / live `claude -p` roaming)**: `n/a: live LLM CLIs not invoked in offline workspace suite (gap caught via schema/path contract inspection)`.
- **Clippy (`cargo clippy --workspace --all-targets`)**: Exited 0 with 4 pre-existing warnings (`db.rs`, `tools.rs`, `server/src/lib.rs`); 0 new warnings in T002 files.

## Positive + Pluto Witness
- **Positive**: `marketplace.rs` dual-step `claude-code` & `codex` install commands, `agy` `plugin.json` gating, `scanner.rs` vendor exclusion + nested `SKILL.md`, `pipeline.rs` SkillSpector nested routing, and `routes.rs` `resolve_quarantine_content_dir` + `default_plugin` all verified cleanly.
- **Pluto Witness**:
  1. `classify_attack_surface("scripts/deploy.py", "secret")` -> returns `"code"` instead of `"deps_secrets"` (`sarif.rs:40-42` vs `361`).
  2. `VERDICT_SCHEMA_JSON` -> missing `"finding_annotations"`, `"new_risks"` in `"required"` under `"additionalProperties": false` (`llm_review.rs:24-26`).
  3. `build_roaming_cli_invocation_spec("cc", ..., Some(Path::new(r"\\?\C:\q\src")), ...)` -> emits `Read(//?/C:/q/src/**)` (`llm_review.rs:439`).

## Advisory Notes
- `P2`: `llm_review.rs:475-523` (`codex` roaming) sets `cwd: effective_cwd` without explicitly passing `-C <src>` per spec Â§4.3; adding `-C` explicitly would match the documented command line verbatim.
- `P2`: `marketplace.rs:301` (`is_repo_or_url_target`) returns `false` for `git@host:owner/repo.git` SSH URLs (contains `@`, no `://`).
- `P2`: `routes.rs:1762-1766` (pre-existing v0.6.0 logic) preserves Stage 1 findings immutably, but allows Stage 2 `APPROVE` to override Stage 1 `CAUTION` (only `REJECT` is pinned).

**Verdict: FAIL** (3 `P1` defects -> return to `build`).

## Reply (kb-qa · 2026-12-07T09:38:15Z)
## Re-Audit Verdict: PASS

Verified all 3 P1 fixes and P2 improvements in `git diff` and ran `cargo test --workspace` (`55/55` passed) and `cargo clippy -p skilldeck-lint -p skilldeck-sync -p skilldeck-server --all-targets` (0 new warnings).

- **P1-1 (`sarif.rs`)**: Confirmed `classify_attack_surface` routes `"secret" | "secret_leak"` to `deps_secrets`, checks `config_hooks` prior to `"misconfig" | "misconfiguration"`, and unit tests verify `scripts/deploy.py` (`secret` -> `deps_secrets`), `docker-compose.yml` (`misconfig` -> `deps_secrets`), and `hooks/hooks.json` (`misconfig` -> `config_hooks`).
- **P1-2 (`llm_review.rs`)**: Confirmed `VERDICT_SCHEMA_JSON` requires all 7 properties under `additionalProperties: false`, verified by recursive `assert_strict_schema` test.
- **P1-3 + P2 (`llm_review.rs`, `marketplace.rs`)**: Confirmed `strip_win32_verbatim` removes `\\?\` / `\\?\UNC\` for `cc` `cwd` + `--allowedTools` and `codex` `cwd` + explicit `-C <src>`; `is_repo_or_url_target` handles `git@host:...` SSH URLs.

**Verdict: PASS** â€” certifying `skilldeck/v061-quarantine-full-scan/T002` to `done`.
