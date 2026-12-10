---
id: C036
title: "QA T049: Codex MCP entry and quoted-hook guard"
kind: qa
author: kb-qa
created_at: "2026-12-01T02:26:01Z"
updated_at: "2026-12-01T02:26:01Z"
tickets:
  - "memberberries/release/T049"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T049\": \"Codex package: MCP server command not found, and smoke-packages does not catch a quoted hook command\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T02:26:01Z)
## Ponytail Diff
- .mcp.json: one key added (`cwd: "."`) with a relative `./server/memb.exe`. Minimal.
- smoke-packages.py: `codex_problems` plus a call for memb-codex.zip. Small, no validation dropped.
- Version 0.17.4 consistent across Cargo.toml, Cargo.lock (nine memb entries) and the four manifests. No live 0.17.3 string left.
- Diff stays within ticket scope and the version bump. No credential material in added lines.

## Testing Ladder
- unit: n/a (guard exercised directly, see witness)
- integration: `cargo test -p memb --test hooks`: 9 passed, 0 failed, 2 ignored (pre-existing ignores)
- component: `python scripts/smoke-packages.py`: exit 0, all three packages, agy validate --strict ok
- e2e: n/a for QA; live Codex run is recorded in evidence/t013-hosts.md (not repeated)

## Positive + Pluto Witness
- Positive: shipped Codex .mcp.json passes the guard (no problems); suites pass.
- Negative, on in-memory copies (repo not edited): quoted hook rejected; bare memb.exe rejected; `${PLUGIN_ROOT}` command rejected; missing cwd rejected; cwd `${PLUGIN_ROOT}` rejected; absolute command rejected. Backslash form `.\\server\\memb.exe` with cwd "." accepted.

## Advisory Notes
1. The model-driven search (A1) used an entry with `env` MEMB_DATA_DIR added for the test; the shipped entry has no env. CHANGELOG 0.17.4 should say so explicitly. Not blocking.
2. Hooks.md line 27 says Codex substitutes ${PLUGIN_ROOT} for hooks; T049 finds it does not for MCP. Different surfaces, not a contradiction.
3. Cowork and Antigravity MCP entries untested (CHANGELOG states this).

Verdict: PASS
