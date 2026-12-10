---
name: v1-overhaul
state: completed
summary: Overhaul C:/Projects/skilldeck into a single-binary Rust + React/CodeMirror 6 Skilldeck V1 workbench
repo: .
---

# Skilldeck V1 Overhaul

Overhaul `C:\Projects\skilldeck` from the legacy `skillfish` Node CLI into a single-binary Rust workspace (`skilldeck-core`, `skilldeck-lint`, `skilldeck-sync`, `skilldeck-server`, `skilldeck-cli`) with an embedded Vite + React + TypeScript + Tailwind v4 + CodeMirror 6 local workbench (`web/`).

## Shared Contracts
- **Specs**: Adapted from `skilldeck_spec_part1` through `skilldeck_spec_part6`.
- **Toolchain**: Cargo (`edition = "2024"`, `rustc 1.98+`), `npm` for `web/` (replacing `pnpm` in spec; `justfile` + Cargo/npm scripts).
- **Vault root**: `%USERPROFILE%\.skilldeck\` (or `SKILLDECK_HOME` absolute override).
- **Safety invariants**: Same-volume sibling staging swap + Win32 retry `[5, 32, 33, 110]`; 3-way drift state machine blocks silent overwrites; hardened git clone (`core.symlinks=false`, disabled hooks/LFS); Zip-Slip & decompression-bomb guards; 3-layer `localhost_guard` (`Host`, `Origin`/`Sec-Fetch-Site`, `X-Skilldeck-Client: ui`).
