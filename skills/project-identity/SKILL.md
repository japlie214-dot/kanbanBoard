---
name: project-identity
description: Project identity compass for KanbanBoard projects. Use when (1) building UI or cross-project work that needs living specimens or identity lookup, (2) authoring a new project identity with Boss, or (3) evolving an existing identity after Boss flags drift.
---

Living project identity under `board/<project>/identity/` gives a codebase a consistent character across agents without turning taste into a QA gate. Session hooks auto-inject `SOUL.md`, `CRAFT.md`, `ui/UI.md`, `voice/VOICE.md`, and custom `.md` layers at startup and after compaction; Boss holds the compass.

## Branches

Choose the branch matching the current task:

1. **Inhabit** — building features, UI, or copy on a project with an expressed identity.
2. **Author** — iteratively sculpting a new `identity/` with Boss for a project that has none.
3. **Evolve** — iteratively refining `identity/` with Boss after Boss spots drift.

## Branch 1: Inhabit while building

1. Check the auto-injected identity layers already in context (`SOUL`, `CRAFT`, `UI`, `Voice`, custom). If working across a different repo than your session's `cwd`, call `kanban_project(action="identity", project="<project>")`.
2. When the task touches interface markup, styling, or TUI layout, fetch only the relevant living specimens listed in the `UI` hook footer via `kanban_project(action="identity", project="<project>", paths=[...])` before writing code.
3. Build from those convictions, visual grammar, specimens, and linguistic patterns rather than generic defaults.
4. **Done when:** new architecture fits `CRAFT.md` gravitational pulls, every UI change aligns with `ui/UI.md` and reuses or extends `ui/` specimens, and every user-facing string matches `voice/VOICE.md` register and `glossary.md` terms.

## Branch 2: Author a new identity with Boss (Iterative)

1. Read [`AUTHORING.md`](AUTHORING.md) before drafting any layer.
2. Inspect the repo's existing code, UI, CLI output, and docs to surface the character already implicit in Boss's past choices.
3. Collaborate with Boss to choose which layers to express (express only layers the project actually uses) and iterate on each layer's character, craft, visual philosophy, or register until Boss is aligned.
4. Before finalizing anything:
   - **Repeat back the core** of each chosen layer cleanly so Boss verifies the whole identity at a glance.
   - **Build an interactive mockup** in the project's native medium (stubbed internals, real interaction; see [`AUTHORING.md`](AUTHORING.md)) so Boss can test-drive the identity and explicitly agree first.
5. Persist approved files via `kanban_project(action="identity_write", project="<project>", files=[...])` (passing inline `content` or a local `source_path` to upload from disk) and share `/identity/<project>`.
6. **Done when:** Boss has explicitly approved both the layer summary and the interactive mockup, every chosen file is saved via `kanban_project(action="identity_write")`, and `/identity/<project>` renders cleanly.

## Branch 3: Evolve after Boss flags drift (Iterative)

1. Read [`AUTHORING.md`](AUTHORING.md) and call `kanban_project(action="identity", project="<project>")` to inspect the current expressed layers.
2. Trace the drift with Boss to its root layer:
   - Feeling or purpose mismatch → `SOUL.md`.
   - Ecosystem, tooling, or feature-fit mismatch → `CRAFT.md`.
   - Visual philosophy mismatch → `ui/UI.md`; token or primitive mismatch → the exact file in `ui/`.
   - Cadence, stance, or naming mismatch → `voice/VOICE.md` or `voice/glossary.md`.
   - Domain-specific mismatch → the matching `<custom-layer>/*.md`.
3. Iterate with Boss on the revision, repeat back the updated core of each touched layer, and show a quick interactive mockup demonstrating the shift for Boss's explicit agreement before finalizing.
4. Apply surgical updates via `kanban_project(action="identity_edit")`, upload/replace files via `kanban_project(action="identity_write")`, or remove obsolete files via `kanban_project(action="identity_delete")`.
5. **Done when:** Boss has explicitly approved the revised core and interactive mockup, only the owning layer file(s) changed, and `/identity/<project>` renders the update cleanly.
