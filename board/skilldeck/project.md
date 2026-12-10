---
version: V0.6.0
version_updated_at: 2026-12-07T03:40:16Z
---

# Skilldeck

Local-first AI agent skill manager, security preflight workbench, and cross-harness sync matrix built as a single statically-linked Rust binary (`skilldeck.exe`) with an embedded React + CodeMirror 6 Webapp.

## Repo Identity
- **Path:** `C:\Projects\skilldeck`
- **Architecture:** 5-crate Cargo workspace (`skilldeck-core`, `skilldeck-lint`, `skilldeck-sync`, `skilldeck-server`, `skilldeck-cli`) + `web/` Vite SPA embedded via `rust-embed`.
- **Verify Commands:**
  - `cargo test --workspace`
  - `npm --prefix web run typecheck`
  - `npm --prefix web run build`
  - `cargo build --release -p skilldeck-cli`

## Key Invariants & Gotchas
- Windows NTFS junctions/symlinks break skill discovery; default `sync_mode = "copy"` uses same-volume sibling staging swap + Win32 transient lock retry (`[5, 32, 33, 110]`).
- Three-way drift reconciliation (`V`, `L`, `T`) blocks silent overwrites on `target_modified` and `conflict`.
- `npm` is used for `web/` (no `pnpm` or `just` required). Commit `web/dist/index.html` stub so `cargo check` / `cargo test` always work offline without Node.
