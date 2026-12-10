---
id: C103
title: "QA Audit: T004 M5 Unslop Webapp, Repo Overhaul & E2E Verification"
kind: qa
author: kb-qa
created_at: "2026-12-05T04:41:46Z"
updated_at: "2026-12-05T04:41:46Z"
tickets:
  - "skilldeck/v1-overhaul/T004"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v1-overhaul"
ticket_titles_json: "{\"skilldeck/v1-overhaul/T004\": \"M5 Unslop Webapp, Repo Overhaul & E2E Verification\"}"
attachments:
  - "_cases/attachments/C103/qa-evidence-T004.md"
---
## Initial Post (kb-qa · 2026-12-05T04:41:46Z)
## Ponytail Diff
- Audited `web/` (`index.html`, `package.json`, `tsconfig.json`, `vite.config.ts`, `src/styles/tokens.css`, `src/api/client.ts`, `src/api/types.ts`, `src/App.tsx`, `src/components/*`, `src/views/*`), `README.md`, `justfile`, `.gitignore`, and `web/dist/index.html`.
- Legacy `skillfish` files cleanly removed; Vite + React 19 + TypeScript + Tailwind v4 + CodeMirror 6 workbench matches Unslop design tokens, native `<dialog:modal>` containment, and `X-Skilldeck-Client: ui` header contract.

## Testing Ladder
- **Typecheck**: `npm --prefix web run typecheck` (`tsc --noEmit`) -> 0 errors.
- **Build**: `npm --prefix web run build` (`tsc -b && vite build`) -> built cleanly in 4.99s.
- **Workspace Tests**: `cargo test --workspace` -> 28 passed, 0 failed.
- **Release Build**: `cargo build --release -p skilldeck-cli` -> built `target/release/skilldeck.exe` in 3m 05s.

## Positive + Pluto Witness
- **Positive**: Production bundle embeds into `skilldeck-server` via `rust-embed`; `skilldeck.exe --version` and `--help` execute cleanly; all 4 workbench views (`MatrixView`, `InspectorView`, `QuarantineView`, `WorkspacesView`) wire to `/api/v1/*`.
- **Pluto Negative**: `tsconfig.json` `strict`/`noUnusedLocals`/`noUnusedParameters` pass; `QuarantineView` disables approval for unsuppressed high/critical findings until suppressed or explicitly checked; `InspectorView` confirms before discarding unsaved edits.

## Advisory Notes
- `MatrixView.tsx:410`: empty-state `<td colSpan={4 + visibleTargets.length}>` uses 4 when `scope !== 'project'` (3 fixed columns); harmless in HTML tables.
- `App.tsx:176`: `autoScanAdopt` stays `true` after clicking "Adopt local", re-running adopt scan when returning to Workspaces; harmless.

**Verdict: PASS**

### Attachments
- `_cases/attachments/C103/qa-evidence-T004.md`
