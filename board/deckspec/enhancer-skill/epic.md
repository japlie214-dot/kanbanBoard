---
name: enhancer-skill
state: completed
summary: A model-invoked deckspec skill Claude reads after /slides or /pptx to plan the storyline, set the look, and self-review
repo: .
---

# enhancer-skill

**Outcome:** with deckspec installed, a deck request makes Claude load the builder (`/slides` or `/pptx`) then `deckspec`, produce `deck/storyline.md` + `deck/brief.md`, build in the builder imitating a look, and self-review against `tells.md`.

## Contracts
- Written per the `writing-for-agents` skill: front-loaded description, one trigger per branch; steps end on checkable completion criteria; reference disclosed behind pointers; leading words *storyline, action title, look, brief, tells*; positive targets during generation.
- Everything lives under `skills/deckspec/` (portable to claude.ai chat).
- No validators or deterministic gates. Weak output â†’ improve a template.
- `tells.md` is read only at self-review.
- Builder-agnostic; builder specifics only in `references/builders.md`.
- Size bridge: 1px = 0.5pt at 1920px; body â‰¥ 28px / 14pt.
