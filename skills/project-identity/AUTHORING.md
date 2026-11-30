# Authoring Project Identity Layers

Reference loaded when authoring or evolving `board/<project>/identity/` with Boss. Write from **character, craft, visual philosophy, living specimens, and linguistic patterns** so agents reason from the project's nature rather than memorizing prohibitions.

## Hook Budget (Single Source of Truth)

Each default layer (`SOUL.md`, `CRAFT.md`, `ui/UI.md`, `voice/VOICE.md + glossary.md`) has its own session hook capped at **9,000 characters** (~2,250 tokens). All custom `<custom-layer>/*.md` folders share one **9,000-character** hook ceiling. `kanban_project(action="identity_write" / "identity_edit")` enforces this ceiling automatically; treat it as a hard cap, not a target to fill.

## Layer 1 — `SOUL.md` (Character & Conviction)

Capture *who* the project is so habits follow naturally:

- **Why It Exists:** the concrete frustration or conviction that justifies the project's existence.
- **What It Believes:** 3–5 enduring values the project holds true.
- **Temperament & Relationships:** how the project carries itself in a room, and how it treats its human owner, end users, and collaborating agents.
- **Kindred Spirits:** 2–3 real-world references it feels at home beside, naming *why* each resonates.
- **Habits vs. Soul:** one brief note separating enduring convictions from current habits so future evolution stays faithful without freezing in place.

**Checkable bar:** A stranger reading `SOUL.md` can describe the project's personality and predict how it would react to a brand-new feature idea—with zero rulebook commands.

## Layer 2 — `CRAFT.md` (The Maker's Hand)

Capture *how* the project is built so 50 upgrades still feel made by one hand:

- **Materials It Reaches For:** the stack, runtime, and storage choices—and *why* those materials fit the project's character.
- **Gravitational Pulls:** 3–5 spectrum trade-offs showing where instincts lean when two good ideas collide (e.g., *Self-contained on disk ↔ Hosted service*).
- **Habits Bred by Character:** concrete engineering patterns that naturally emerge from `SOUL.md` (data integrity, boundaries, graceful fallback, testing discipline).
- **Feature-Fit Questions:** 3 open questions any builder asks before adding something new.

**Checkable bar:** Every technical preference ties back to a clear reason rather than arbitrary dogma.

## Layer 3 — `ui/` (Visual Philosophy + Living Interface Specimen)

Pair the *why* (`ui/UI.md`, auto-injected by hook) with the *atoms* (specimen files, fetched on demand via `kanban_project(action="identity", paths=[...])`):

- **`ui/UI.md` (hook-injected):**
  1. **Visual Philosophy:** what the interface should *feel* like in the hand (calm instrument, tactile manual, high-density cockpit, editorial paper, etc.).
  2. **Spatial & Hierarchy Grammar:** how density, whitespace, borders, elevation, and focus guide the eye without clutter.
  3. **Color & Typography Intent:** the semantic role of surfaces, accents, and status hues—plus how type contrast separates navigation, data, and prose.
  4. **Motion & Tactile Posture:** how interactions respond (crisp snap, subtle hover, zero decorative bounce) and how dark/light or TUI palettes behave.
- **Living Specimen Files (rendered on `/identity/<project>` and indexed automatically in the `ui` hook footer):**
  - `ui/colors.css`: semantic CSS custom properties (`--bg`, `--surface`, `--text`, `--accent`, status colors).
  - `ui/typography.css`: font families, sizes, weights, letter-spacing, and line-heights for headers, sub-headers, body, and mono/metadata.
  - `ui/components/<primitive>.html`: one self-contained, strict-CSP HTML fragment per primitive (buttons, badges, text fields, sliders, containers).
  - **TUI projects:** `ui/palette.txt` and `ui/components/<widget>.txt` using plain Unicode/ANSI box drawings.

**Checkable bar:** An agent reading `ui/UI.md` understands how to compose a brand-new screen in the project's visual grammar, and every token/component file renders live on `/identity/<project>` with zero `<script>` tags, zero inline `on*` handlers, and zero external URLs.

## Layer 4 — `voice/` (Philosophy, Register & Patterns)

Define *how* the project speaks through generative linguistic patterns rather than example dumps:

- **`voice/VOICE.md`:**
  1. **Speech Philosophy:** what language is *for* in this project (diagnostic instrument, warm guide, playful narrator, etc.).
  2. **Register & Stance:** interpersonal *Tenor* (peer, mentor, butler, etc.) and placement on the four tone dimensions (*Formality, Humor, Respectfulness, Enthusiasm*).
  3. **Generative Patterns:** repeatable syntactic and lexical habits—sentence order (e.g., *Fact → Constraint → Next Move*), grammatical agency (active vs. passive), verb choice (concrete vs. abstract), and density.
  4. **Tone Modulation:** how the same constant voice shifts across moments (empty states, errors, success, documentation).
- **`voice/glossary.md` (optional):** canonical project nouns with one crisp definition each.

**Checkable bar:** An agent can write a fresh error message, empty state, or doc section in the project's unmistakable voice for a scenario never listed in `VOICE.md`.

## Optional Custom Layers (`<custom-layer>/*.md`)

Use only when a project has a genuinely distinct craft dimension outside the four universal layers (e.g., `protocol/`, `audio/`, `motion/`). Write from philosophy and generative patterns.

## Interactive Mockup (Before Finalizing)

Before persisting final identity files, build a quick **interactive mockup** in the project's native medium—stubbed internals, real interaction—so Boss can test-drive how the expressed layers feel together and explicitly agree before locking them in.
