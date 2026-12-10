---
version: V0.4.0
version_updated_at: 2026-12-10T02:40:38Z
---

# deckspec

**Repo:** `C:\Projects\deckspec` -> `https://github.com/japlie214-dot/deckspec` (repo root = plugin root = marketplace root)
**Spec:** `docs/deckspec_spec.md` (v0.4). Original draft: `docs/deckspec_spec.v0.1-draft.md`.

## Identity
deckspec is a Claude plugin that **enhances whichever deck builder Claude is using** (`/slides` or `/pptx`). Claude reads the builder skill first, then deckspec. deckspec never builds slides: it supplies the argument (storyline kit), the look (5 looks with sample decks, layout patterns, brief) and self-review (tells), and from v0.2 polishes `.pptx` files via a bundled `ykuwai/ppt-mcp`.

Philosophy: *trust the agent, invest in templates.* No validators, scorers or deterministic gates. Weak output -> improve a template or example, never add a rule. Skills are written per the global `writing-for-agents` skill.

## Verify commands
- `claude plugin validate --strict .` (repo root): manifest, marketplace entry, paths
- `claude plugin eval .`: behavioral evals with a no-plugin baseline (costs model calls; run deliberately)
- `powershell -File scripts/render-thumbs.ps1 [-Full -OutDir <dir>]`: regenerate thumbs / review renders (headless Edge/Chrome)
- Deck hygiene: `grep -cE '<script|https?://|font-size:\s*1?[0-9]px' skills/deckspec/looks/*/sample-deck.html` -> 0 each

## Feature index (epics)
| Epic | Release | Outcome |
| :-- | :-- | :-- |
| `plugin-scaffold` | V0.1.0 | Installable plugin + marketplace that validates strictly |
| `enhancer-skill` | V0.1.0 | `deckspec` skill + storyline kit + design references, read after /slides or /pptx |
| `design-samples` | V0.1.0 | 5 original looks: sample decks, style sheets, thumbs, index |
| `evals` | V0.1.0 | `claude plugin eval` suite (4 cases) |
| `pptx-polish` | V0.2.0 | Bundled ppt-mcp, polish skill, slide-critic agent, doctor |
| `directory-listing` | V0.3.0 | Submitted to Anthropic's plugin directory (needs icon) |

## Gotchas
- `.mcp.json` lives at plugin root, never in `.claude-plugin/`.
- Never write state under `${CLAUDE_PLUGIN_ROOT}` (replaced on update); use `${CLAUDE_PLUGIN_DATA}`.
- No top-level `bin/` (claude.ai/Cowork refuse the plugin).
- 1920px slide = 960pt PPTX (LAYOUT_WIDE) -> 1px = 0.5pt. Body >= 28px (14pt), small text >= 24px (12pt; /slides allows nothing smaller).
- /slides defaults to topic titles and /pptx to 36-44pt titles: the brief's "deckspec asks for" block overrides both for action titles at 26-30pt.
- tells.md is read only at self-review (naming banned patterns earlier primes them).
- Font stacks pair Office fonts with metric-compatible web fonts (Calibri/Carlito, Cambria/Caladea, Arial/Arimo, Courier New/Cousine).
- Marketplace entry `name` must equal `plugin.json` `name`. Bump `version` every release.
- Headless Edge: a fresh --user-data-dir per screenshot, or the second launch hangs.
- `uv` is not installed on the dev machine yet (needed for v0.2 ppt-mcp via uvx).
- Identity drafts live in `.identity-draft/` (gitignored) until Boss approves.
