---
name: plugin-scaffold
state: completed
summary: deckspec installs as a Claude Code plugin from its own marketplace and passes claude plugin validate --strict
repo: .
---

# plugin-scaffold

**Outcome:** `claude plugin install deckspec --marketplace japlie214-dot/deckspec` works; `claude plugin validate --strict .` passes.

## Contracts
- Repo root = plugin root = marketplace root. Marketplace `deckspec-plugins`, single entry `{name: deckspec, source: "./"}`.
- `plugin.json` `name` = marketplace entry `name` = `deckspec` (permanent).
- `.mcp.json` (v0.2) lives at plugin root. No top-level `bin/`.
- Bump `version` every release.
- NOTICE credits: ykuwai/ppt-mcp (MIT), ItsssssJack/power-design (MIT), heydamir/unslop (CC-BY-4.0, Damir Sokolovsky), likaku/Mck-ppt-design-skill (Apache-2.0), Minto, Galletta.
