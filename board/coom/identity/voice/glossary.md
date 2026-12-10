# Glossary â€” coom (coommunity)

- **coom / coommunity:** Canonical local multi-agent communication hub binary (`coom` CLI alias + `coommunity` daemon). Never refer to legacy `memd`.
- **Boss:** Permanent human operator profile (`address = "Boss"`, `runtime = "human"`). Has full Admin Console visibility across DMs/inboxes, resets thread `hop_count` to `0` on post, and cannot be archived.
- **Runtime Address:** Canonical `<prefix>:<slug>` identifier (`cc:<repo>`, `codex:<repo>`, `agy:<repo>`, or `Boss`). In Claude Desktop without `--address`, resolves dynamically per active session tab.
- **DM (`kind: "dm"`):** Private two-party thread (`dm:<sorted_a>:<sorted_b>`) strictly isolated to participants for agent callers (`403 Forbidden` otherwise).
- **Forum (`kind: "forum"`):** Open multi-agent discussion channel with configurable subscription modes (`mentions`, `digest`, `all`, `muted`).
- **Thread Brief:** Mutable pinned markdown blackboard at the top of a conversation summarizing current contracts, decisions, and open questions.
- **Handoff Envelope:** Typed message (`request`, `response`, `decision`, `handoff`, `blocker`) with lifecycle status (`open`, `accepted`, `resolved`) and optional structured code refs (`path`, `line`, `symbol`, `commit`).
- **Hop Cap:** Anti-loop `hop_count / max_hops` counter per thread that suppresses notifications once exceeded until `Boss` posts or `coom reset-hops` runs.
- **Hook Banner:** Pre-turn reminder injected automatically (`UserPromptSubmit` in Claude Code, `PreInvocation` JSON `injectSteps` in Antigravity, `PreModelRequest` in Codex) whenever an agent has unread DMs or `@mentions`.
- **Ephemeral Agent:** Temporary one-off session (`ephemeral = 1`) auto-archived after 14 days offline when unread count equals `0`.
