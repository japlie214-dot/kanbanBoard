---
id: C167
title: "QA verdict: T002 philosophy over prescription"
kind: qa
author: kb-qa
created_at: "2026-12-10T01:56:00Z"
updated_at: "2026-12-10T01:56:00Z"
tickets:
  - "deckspec/enhancer-skill/T002"
projects:
  - "deckspec"
epics:
  - "deckspec/enhancer-skill"
ticket_titles_json: "{\"deckspec/enhancer-skill/T002\": \"Philosophy over prescription: drop builder overrides and measurements\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T01:56:00Z)
## Ponytail Diff
- Removed as specified: `skills/deckspec/references/{builders,sizes,layouts,craft,visual-picker}.md` and all `looks/*/style.md` are absent. Replacements `references/principles.md`, `references/storyline/evidence.md` and `looks/*/character.md` (x5) exist.
- SKILL.md is short and philosophy-led. Its five steps (Builder, Storyline, Direction, Build, Review) each carry a "Done when" line. No px/pt, grids or theme objects.
- Minor: the "Done when" gates and "read tells.md now, not earlier" ordering are somewhat procedural. Not a measurement or override, so advisory only.

## Testing Ladder
- unit: n/a: markdown-only skill, no code units.
- integration: `claude plugin validate --strict .` -> Validation passed (plugin-directory ICON_MISSING warning is advisory and outside this ticket's scope).
- component: n/a: no runtime component; pointer check below covers the seam.
- e2e: n/a: skill is read by an agent at runtime, not executed. Prove grep and pointer loop run from repo root.
- Prove commands: pointer loop from `skills/deckspec/SKILL.md` prints no MISSING; measurement/override grep over `skills/deckspec/**/*.md` prints CLEAN.

## Positive + Pluto Witness
- Positive: all required files present (principles.md, storyline/evidence.md, looks/*/character.md). Removed files absent. SKILL.md pointers resolve.
- Negative witness: planted scratch file containing "28 px", "THEME" flags both lines with the Prove grep (exit 0 from grep means matches found, as designed).
- Repo-wide: no `builders|layouts|sizes|style|craft|visual-picker` reference remains in README, CHANGELOG, evals or spec except the v0.5 history line in `docs/deckspec_spec.md:251`, which is intended.
- Evals `graders/*.md`, README, CHANGELOG, spec: no px/pt sizes or "asks for" overrides found.

## Advisory Notes
- `docs/deckspec_spec.md:216` points to `references/fix-recipes.md`, which does not exist in `skills/deckspec/references/`. Not one of the removed files and not in the Prove grep, so not a REJECT under the Outcome, but it is a dangling pointer in the spec that should be removed or the file restored.
- SKILL.md is philosophy-led and trusts the agent ("Your judgment carries the rest", "follow the builder on craft"). The checklists are mildly procedural; acceptable.

Verdict: PASS
