# memberBerries — Craft

## Materials It Reaches For
- **Rust, one release binary** (`memb.exe`) that is the MCP server, the hook runner, the daemon and the CLI. One thing to install, one thing to trust.
- **redb**, an embedded single-file store: no server, crash-safe, one writer. Each pocket is its own file, so a pocket is deleted by deleting a folder.
- **A local embedding server** shared by every pocket, with keyword search always available as the fallback.
- **Packages per host** (Claude, Codex, Antigravity) that ship the same binary and a thin manifest. Hosts are guests; the store is the home.

## Gravitational Pulls
- **Self-contained on disk ↔ hosted service** → disk. Nothing leaves the machine unless the owner configures a backend that does.
- **Strict at the door ↔ forgiving on read** → strict on write (forms, limits, labels), generous on read. Old data is read as it is; rules apply when it is written again.
- **Add a tool ↔ extend one** → extend. The tool list stays small; a pocket or form is an argument, not a new verb family.
- **Clever ↔ legible** → legible. A fixed sentence beats a smart one; a derived copy kept for old binaries beats a breaking migration.
- **Default friction ↔ default usefulness** → useful by default, with an honest first-run notice and one-command switches off.

## Habits Bred by Character
- **Additive compatibility.** A new binary writes what the old binary can still read (the derived `kind` and `parents` copies); every rename keeps the old name accepted on input. Proven by a rehearsal with a real older binary, both directions.
- **Fixed, private replies.** Errors are classified into fixed sentences; technical detail goes to a capped local log; a privacy test proves no reply carries a path, node text, a query or a secret.
- **Guarded destruction.** Anything that deletes goes through one path-safety layer (no links, no roots, no home folder) and, for agents, a confirmation that echoes what will go. Deleted pockets sit in a trash folder first.
- **The Memory Pocket is not editable.** Built-in forms and the default pocket are compiled in; no tool, CLI or config can change or remove them.
- **Independent audit.** Nothing is done until an auditor who did not write it reproduces the claims against the real binary in a throwaway profile, never against the owner's data or the running daemon.
- **Honest limits.** Evidence names what was not verified.

## Feature-Fit Questions
1. Does it keep the node atomic, with the new thing expressed as a form, an edge or a pocket instead of a new field on the node?
2. Can an older binary still read the store it leaves behind, and can the owner turn it off or delete it with one command?
3. When it fails or degrades, can the reply say exactly what and why in one fixed sentence without leaking anything?
