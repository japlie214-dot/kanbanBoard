# Skilldeck — Craft

## Materials It Reaches For
- **One local Rust binary** (`skilldeck.exe`) with the web UI embedded. A monitor of your own machine should be a single self-contained tool: no hosted service, no account, no background installer.
- **Localhost-only Axum server** behind a strict localhost guard. What Skilldeck reads (configs, paths, launch commands) is private; it never leaves the machine.
- **React + TypeScript + Tailwind** for one dense, fast table and a drawer. CodeMirror only where a file is actually read.
- **SQLite** for cache and user annotations (groups, scan history) — never as the source of truth for what an agent can do. Truth is re-derived from disk.
- **External scanners** (SkillSpector, Trivy, Opengrep) are optional, isolated under `~/.skilldeck/tools/`, and degrade gracefully when absent.

## Gravitational Pulls
- **Read ↔ Write** — leans hard toward read. Writing to an agent's config is a last resort, explicit, and delegated to that agent's own CLI.
- **Derived ↔ Stored** — leans toward derived. Scan disk each refresh; cache only to make the first paint instant (stale-while-revalidate).
- **One table ↔ Many pages** — leans toward one table. A new fact becomes a column, a dot, or a drawer detail before it becomes a screen.
- **Show ↔ Hide secrets** — fails closed. Env and header values never leave the scanner; URL credentials and secret-looking args are redacted; when a value can't be parsed safely, it is hidden.
- **Guess ↔ Admit** — leans toward admitting. Unknown or unparseable sources become a plain warning, not a fabricated value.

## Habits Bred by Character
- **Map evidence onto agents.** Every discovered item (skill folder, plugin, MCP registration, extension) resolves to the set of agents that can actually use it, via each target's `harnesses` and `also_reads_targets`.
- **One row per capability identity.** Merge copies of the same skill or MCP server across agents into one row; surface disagreement ("copies differ", different binaries) instead of duplicating rows.
- **Pure scanners with injectable roots.** Discovery functions take explicit roots (`McpRoots`, `PluginRoots`) so tests use temp dirs and never touch the real home.
- **Negative tests for privacy.** Any scanner that reads config serializes its whole result in a test and asserts no secret survives. Redaction rules carry a witness table so a fix for one case can't regress another.
- **Graceful degradation.** A missing tool, unreadable file, or bad JSON becomes a warning and an empty cell — never a crash, never a blank page.
- **Verify in the real app.** UI changes are checked against the running daemon (screenshot), not just typecheck.

## Feature-Fit Questions
1. Does this help answer "what can each of my agents do right now?" — or does it serve a mechanism?
2. Could it be a column, a dot, or a drawer detail instead of a new page or panel?
3. Would it require writing to an agent's config? If so, can the agent's own CLI do it, explicitly, on a button press? Updating something already installed belongs next to it in the table (marketplace Update); installing something new belongs in 'Vet & install'.
4. Does it cost a network call? Then cache it and ask at most once a day unless the owner says "Check now".
