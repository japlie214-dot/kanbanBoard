# QA Audit Evidence — `skilldeck/v1-overhaul/T004`

**Title:** M5 Unslop Webapp, Repo Overhaul & E2E Verification
**Verdict:** PASS

## Ponytail Diff
- Audited `web/` (`index.html`, `package.json`, `tsconfig.json`, `vite.config.ts`, `src/styles/tokens.css`, `src/api/client.ts`, `src/api/types.ts`, `src/App.tsx`, `src/components/*`, `src/views/*`), `README.md`, `justfile`, `.gitignore`, and `web/dist/index.html`.
- Legacy `skillfish` Node/TS source and CI files cleanly removed; `web/` implements the 4-view workbench (`MatrixView`, `InspectorView`, `QuarantineView`, `WorkspacesView`), CodeMirror 6 with `yamlFrontmatter({ content: markdown() })`, Unslop `light-dark()` tokens, native `<dialog:modal>` drift/create/profile modals, and `X-Skilldeck-Client: ui` + `Content-Type: application/json` headers on all mutating calls.

## Testing Ladder
- **Typecheck**: `npm --prefix web run typecheck` (`tsc --noEmit`) -> 0 errors.
- **Frontend Build**: `npm --prefix web run build` (`tsc -b && vite build`) -> built cleanly in 4.99s (`dist/index.html` + chunked JS/CSS).
- **Workspace Tests**: `cargo test --workspace` -> 28 passed, 0 failed across all 5 crates (`skilldeck-cli`: 2, `skilldeck-core`: 9, `skilldeck-lint`: 5, `skilldeck-server`: 2, `skilldeck-sync`: 10).
- **Release Binary**: `cargo build --release -p skilldeck-cli` -> built `target/release/skilldeck.exe` in 3m 05s; `skilldeck.exe --version` and `--help` verified.

## Positive + Pluto Witness
- **Positive**: Production Vite bundle compiles cleanly and embeds via `rust-embed`; `skilldeck-server` serves `/` and `/workspaces` and returns 404 on missing `/assets/nonexistent.js`; no `dangerouslySetInnerHTML`, no external CDN fonts/telemetry, and all mutating `api.*` requests send `X-Skilldeck-Client: ui`.
- **Pluto Negative**: `tsconfig.json` enforces `strict`, `noUnusedLocals`, `noUnusedParameters`; `InspectorView` prompts before discarding unsaved edits; `QuarantineView` disables approval until high/critical findings are suppressed or explicitly confirmed.

## Advisory Notes
- `MatrixView.tsx:410`: empty-state `<td colSpan={4 + visibleTargets.length}>` uses 4 even when `scope !== 'project'` (3 fixed columns); harmless in HTML tables, optional polish.
- `App.tsx:176`: `autoScanAdopt` is set `true` on clicking "Adopt local" and not reset after scan completes, so revisiting Workspaces re-runs adopt scan; harmless.
