# deckspec — Craft

## Materials it reaches for
- **Curated Inspirations as plain files.** Self-contained HTML specimen decks, slide images, a thumbnail, a short note on each one's character, and tags. The library stays plain files anyone can read, add to and review.
- **A real search engine over a controlled vocabulary.** Tags from one fixed list (occasion, how it is seen, audience, density, mood, ground), SQLite FTS5 for keywords, weighted facets for ranking. Deterministic: the same question gets the same answer.
- **One MCP server with two doors.** Claude calls the tools over stdio; people use the same tools through the web app over HTTP on 127.0.0.1. Node built-ins only, no dependencies.
- **memb, wrapped.** When memb is installed, deckspec keeps its own pocket mapping the library, for search by meaning. The agent only ever talks to deckspec.
- **The host's own mechanisms:** plugin manifest, marketplace, `.mcp.json`, and `claude plugin eval` for measurement.

## Gravitational pulls
- **Curation ↔ coverage:** leans hard toward curation. A new sample must be excellent and different from every sample already in the library.
- **Inspiration ↔ specification:** leans all the way to inspiration. Character and reasons, never sizes, coordinates or theme objects.
- **Agent judgment ↔ deterministic checks:** judgment. No validators, scores or gates.
- **Builder-agnostic ↔ builder-tuned:** fully agnostic. deckspec holds no builder specifics.
- **One skill ↔ many skills:** leans toward one. A new skill must have its own trigger worth its context cost.
- **Plain files ↔ running services:** the library is plain files; search is one small local server with no dependencies. A tool call beats making the agent browse files.
- **Tags ↔ open questions:** tags. Every search input is a value from the vocabulary or a keyword, never a free-text interview.

## Habits bred by character
- Every sample is original and fictional: no real brands, no external URLs, no scraped work.
- Every Inspiration has slide images, a thumbnail, a character note and tags from the vocabulary before it ships.
- Recommendations come as a best fit plus a deliberate contrast, each with its thumbnail and the engine's reasons.
- What a person sees in the web app is exactly what Claude gets from the tools.
- A deck's per-slide reasoning lives in its speaker notes, not in side files.
- Skills are written per `writing-for-agents`: front-loaded pointers, steps with checkable completion criteria, positive targets, leading words (*Inspiration*, *library*, *search*, *best fit*, *contrast*).
- Measured with evals against a no-plugin baseline: if the samples don't make decks better, the library changes.

## Feature-fit questions
1. Does this make the library better, or help Claude find and use the right Inspiration?
2. Is it inspiration, or is it a rule in disguise?
3. Does it work the same with `/slides`, `/pptx` or a builder that doesn't exist yet?
4. Can it be answered with a tag, and does the web app show it the same way Claude sees it?
5. Does it earn its context cost?
