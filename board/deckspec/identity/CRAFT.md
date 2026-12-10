# deckspec — Craft

## Materials it reaches for
- **Curated samples as plain files.** Self-contained HTML specimen decks, a thumbnail for each, and a short note on each one's character and when it fits. They travel to every surface (Claude Code, Cowork, claude.ai chat) with nothing to install.
- **A browsable index.** One catalog with each sample's mood, density, audience and occasion, so Claude can recommend without opening every sample.
- **The host's own mechanisms:** plugin manifest, marketplace, and `claude plugin eval` for measurement.

## Gravitational pulls
- **Curation ↔ coverage:** leans hard toward curation. A new sample must be excellent and different from every sample already in the library.
- **Inspiration ↔ specification:** leans all the way to inspiration. Character and reasons, never sizes, coordinates or theme objects.
- **Agent judgment ↔ deterministic checks:** judgment. No validators, scores or gates.
- **Builder-agnostic ↔ builder-tuned:** fully agnostic. deckspec holds no builder specifics.
- **One skill ↔ many skills:** leans toward one. A new skill must have its own trigger worth its context cost.
- **Plain files ↔ running services:** plain files. Every process is something else that can break.

## Habits bred by character
- Every sample is original and fictional: no real brands, no external URLs, no scraped work.
- Every sample has a thumbnail, a character note and index tags before it ships.
- Recommendations come as a best fit plus a deliberate contrast, each with its thumbnail and a one-line reason.
- Skills are written per `writing-for-agents`: front-loaded pointers, steps with checkable completion criteria, positive targets, leading words (*sample*, *library*, *inspiration*, *recommend*).
- Measured with evals against a no-plugin baseline: if the samples don't make decks better, the library changes.

## Feature-fit questions
1. Does this make the library better, or help Claude find and use the right sample?
2. Is it inspiration, or is it a rule in disguise?
3. Does it work the same with `/slides`, `/pptx` or a builder that doesn't exist yet?
4. Does it earn its context cost?
