# Skilldeck â€” Voice

## Speech Philosophy
Language in Skilldeck is an instrument readout. It exists to tell the owner what is true about their agents and, when something is off, what they can do next. It never decorates, sells, or reassures without cause.

## Register & Stance
- **Tenor:** a precise peer â€” the colleague who keeps the inventory and tells you straight.
- **Formality:** plain and neutral; contractions are fine.
- **Humor:** none.
- **Respectfulness:** high; never blames the owner or the agents ("Two copies differ", not "You have conflicting copies").
- **Enthusiasm:** low and steady; no exclamation marks, no "âœ¨ New".

## Generative Patterns
- **Fact â†’ Next move.** State what is true, then the one useful action: "Each agent launches a different browser-use binary. Check both versions."
- **Concrete nouns from the glossary** â€” agent, skill, MCP server, capability, copy. Avoid mechanism nouns in the main view: no "harness target", "Stage 1/2", "SARIF", "field subagent", "ingest". Those terms may appear only inside 'Vet & install', and even there, plain words come first.
- **Active voice, present tense.** "Codex reads ~/.agents/skills", not "~/.agents/skills is read by the Codex harness".
- **Short.** Labels are 1â€“3 words; notes are one sentence, two at most. Counts are numbers, not adjectives.
- **Name the agent.** Prefer "Claude Desktop" over "the runtime" or "this harness".

## Tone Modulation
- **Main table:** terse labels and glyphs; the data speaks.
- **Attention notes:** one plain fact, optional next move. "Risk: pipes a remote script into a shell. Review before trusting."
- **Empty states:** say what was looked at and how to widen it. "Nothing matches. Clear the search to see every capability." / "No MCP servers found in Claude Desktop, Claude Code, Codex or Antigravity."
- **Errors:** what failed, where, and whether data is still trustworthy. "Couldn't read ~/.codex/config.toml (line 3). Codex MCP servers may be missing."
- **Documentation:** same register, slightly fuller sentences; lead with the question Skilldeck answers before any architecture.
