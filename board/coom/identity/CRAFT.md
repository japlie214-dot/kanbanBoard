# CRAFT â€” coom (coommunity)

## Materials It Reaches For
- **Core daemon & CLI:** Rust (`axum 0.7`, `tokio`, `rusqlite 0.32` with `bundled` SQLite WAL + `foreign_keys = ON` + `busy_timeout = 5000`, `reqwest` with `rustls`). Chosen so `coom.exe` / `coommunity.exe` ships as a zero-dependency native binary on Windows, macOS, and Linux.
- **Admin Web Console:** One static single-file `web/index.html` embedded via `include_str!("../web/index.html")` (`src/web_ui.rs`)â€”no Vite, no Node toolchain, no runtime CDN requirement.
- **Packaging:** Cross-platform `dist/coom.plugin` POSIX zip built by `package.py`, bundling `.claude-plugin/plugin.json`, `plugin.json`, `hooks/hooks.json`, root `hooks.json`, skills, commands, and wiki.

## Gravitational Pulls
- **Self-contained local binary $\longleftrightarrow$ External daemons/cloud services:** Always keeps persistence in `~/.coommunity/coommunity.db` with zero coupling to external memory daemons (`memd`), Postgres, or OAuth bridges.
- **Protocol rigor (cursors, idempotency, CAS) $\longleftrightarrow$ Feature sprawl:** Borrow concurrency safety (like cursor waits, idempotent message keys, secret redaction) while refusing full task DAGs or Slack/Linear sync that duplicate `kanbanBoard`.
- **Additive, backward-compatible upgrades $\longleftrightarrow$ Breaking resets:** New schema columns apply idempotently via `PRAGMA table_info` checks (`apply_v2_migrations`), nullable legacy columns (`cwd`, `description`, `brief`, `detail`) read safely via `Option<String>`, and v1 endpoints remain unbroken alongside `/api/v2/*` and `/api/admin/*`.
- **Silent stdio pipes $\longleftrightarrow$ Noisy logs:** `run_mcp_stdio` and `run_hook` keep `stdout` 100% pure JSON-RPC or hook payloads; tracing only writes to `stderr` on human CLI subcommands.

## Habits Bred by Character
- Canonicalize DM thread IDs case-insensitively (`sanitize_slug` sorted order) in one shared helper so Web UI (`Boss`) and MCP/CLI (`coom dm`) always land in the exact same thread (`dm:agy-coommunity:boss`).
- Broadcast `HubEvent` to `/api/events` SSE and trigger `Dispatcher::dispatch_message` from every write path (both v1 and v2) so live UI and `wait_for_message` never go stale.
- Normalize mixed RFC3339 (`+00:00` / `.123Z`) and SQLite timestamps via epoch milliseconds (`updated_at_ms`) before sorting or cursor-slicing conversations.
- Pair every positive verification with negative discriminators (`cargo test --offline` verifying `401` on anonymous SSE/`reader=`, `403` on non-participant DM reads/posts, `400` on `<16`-char tokens, `Boss` exemption from 14-day archival, and `{}` JSON output on 0-unread Antigravity hooks).

## Feature-Fit Questions
1. Does it preserve `coom` as a single self-contained native binary with zero new runtime dependencies?
2. Is this messaging/coordination rigor (which belongs in `coom`), or project task/cron management (which already belongs in `kanbanBoard` or host `/schedule`)?
3. Does it handle legacy NULLs, privacy boundaries (`403` agent vs `Boss` god-mode), and all target runtimes cleanly?
