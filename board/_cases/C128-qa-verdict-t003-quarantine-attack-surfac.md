---
id: C128
title: "QA verdict T003: quarantine attack-surface buckets, CLI marketplace auto-resolve, 0.6.1"
kind: qa
author: kb-qa
created_at: "2026-12-08T02:13:06Z"
updated_at: "2026-12-08T02:13:06Z"
tickets:
  - "skilldeck/v061-quarantine-full-scan/T003"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v061-quarantine-full-scan"
ticket_titles_json: "{\"skilldeck/v061-quarantine-full-scan/T003\": \"Quarantine UI attack-surface buckets, release build & real repo E2E verification\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T02:13:06Z)
## Ponytail Diff
- web/src/views/QuarantineView.tsx: 4 attack-surface buckets, each finding in exactly one bucket (fallback covers unknown or missing attack_surface). Stage 2 pills and new_risks are additive; no Stage 1 row is hidden. Hook order verified (useMemo before the only early return).
- web/src/api/types.ts: additive optional fields only.
- crates/skilldeck-cli/src/main.rs: auto-resolve runs after the DB verdict gate and only when no --marketplace is passed. Traversal guard on quarantine_id present.
- Cargo.toml / web/package.json: 0.6.1.
- Shape is minimal. No validation or error handling removed.

## Testing Ladder
- unit: cargo test --workspace 55/55 pass. node --test web/tests/grouping.test.ts 3/3 pass.
- integration: n/a for re-run. Builder live CLI install recorded in Execution Log (mattpocock-skills@mattpocock exit 0 for claude-code and codex; vercel-labs/agent-browser blocked by REJECT gate, exit 5).
- component: typecheck clean; vite build OK.
- e2e: builder live E2E against both real repos recorded; not re-run per instruction. Release build reports 0.6.1 (not rebuilt).
- Fidelity: the new CLI auto-resolve branch has no unit test (live-E2E only). Advisory, not blocking.

## Positive + Pluto Witness
- Positive: auto-resolved plugin@marketplace install succeeded for mattpocock/skills in both harnesses (Execution Log).
- Witness: REJECT verdict blocks install (exit 5). Unknown quarantine_id returns NotFound from the DB gate before path resolution. Path-separator and ".." quarantine_id are excluded from resolution.

## Advisory Notes
1. resolve_default_marketplace_plugin uses marketplace_plugins.first(). For multi-plugin marketplaces the auto-install silently picks one plugin. Consider requiring --plugin or warning.
2. fallbackAttackSurface (TS) mirrors Rust classify_attack_surface with no pinning test.
3. New CLI auto-resolve branch has no unit test.

Verdict: PASS
