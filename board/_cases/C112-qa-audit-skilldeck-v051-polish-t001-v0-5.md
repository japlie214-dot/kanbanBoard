---
id: C112
title: "QA Audit: skilldeck/v051-polish/T001 (v0.5.1 & line-only group CSS)"
kind: qa
author: kb-qa
created_at: "2026-12-05T11:15:56Z"
updated_at: "2026-12-05T11:15:56Z"
tickets:
  - "skilldeck/v051-polish/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v051-polish"
ticket_titles_json: "{\"skilldeck/v051-polish/T001\": \"Switch group row styling to line-only color accents and bump v0.5.1\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T11:15:56Z)
## Ponytail Diff
Reviewed `git diff` across `Cargo.toml`, `Cargo.lock`, `web/package.json`, `web/src/components/AppShell.tsx`, `web/src/styles/tokens.css`, and `web/dist/index.html`, plus callers in `web/src/views/MatrixView.tsx` and `crates/skilldeck-server/src/routes.rs`.
- `web/src/styles/tokens.css:185-203`: `.grp-colored-band` and `.grp-colored-row` use neutral backgrounds (`--bg-subtle`, `--bg-surface`, `--bg-raised`) with colored line-only accents (`border-left` + `box-shadow: inset 0 -1px 0 color-mix(...)`).
- Version bumped from `0.5.0` to `0.5.1` in `Cargo.toml`, `Cargo.lock`, `web/package.json`, and `web/src/components/AppShell.tsx`.

## Testing Ladder
- **Unit / Integration / E2E (`cargo test --workspace`)**: PASS â€” 35/35 passed (`cli_e2e`: 3, `skilldeck-core`: 10, `skilldeck-lint`: 5, `skilldeck-server`: 5, `skilldeck-sync`: 12).
- **Frontend (`npm --prefix web run typecheck` + `npm --prefix web run build`)**: PASS â€” `tsc --noEmit` and `vite build` (1671 modules) succeeded.
- **Live Daemon (`http://127.0.0.1:3847`)**: PASS â€” `/api/v1/health` reports `version: "0.5.1"`, `db_status: "ok"`; `/assets/index-CvVQrRzJ.css` serves the updated `.grp-colored-band` / `.grp-colored-row` rules.
- **Release Binary Rebuild**: `n/a: live skilldeck.exe daemon locks target/release/skilldeck.exe on Windows; running binary already serves v0.5.1 and index-CvVQrRzJ.css`.

## Positive + Pluto Witness
- **Positive**: `/api/v1/health` returns `version: "0.5.1"`; CSS rules in `tokens.css` and live `index-CvVQrRzJ.css` use neutral backgrounds with colored left/bottom line accents.
- **Pluto Negative**: `GET http://127.0.0.1:3847/api/v1/workbench?scope=bogus` returns HTTP `400`; workspace security/validation tests pass.

## Advisory Notes (P2)
- `workbench_cache_persists_and_validates_scope` (`crates/skilldeck-server/src/lib.rs:416-458`) has a 10s poll timeout that timed out once when run concurrently with `npm run build`, then passed cleanly in 8.52s when run standalone.
- Pre-existing Vite CSS optimizer warning on `:target-current` (`web/src/styles/tokens.css:155`, untouched by this ticket).

## Verdict: PASS
