---
name: v530-upgrade
state: completed
summary: Deliver KanbanBoard v5.3.0 Clean-Room CinemaEngine v2, Physical-Analogy SHOW, Targeted Feedback, and Auto-Reload.
repo: .
---

# KanbanBoard v5.3.0 Architecture

## Delivered Contracts
1. **Targeted Feedback (`tell` vs `show`) & Ticket Provenance Merge**:
   - `kb_doc_store.add_feedback(..., target="tell"|"show")` and `list_feedback(..., target=...)` isolate TELL and SHOW feedback items while defaulting legacy/untargeted items to `tell`.
   - `kb_doc_runner.build_tell_prompt` consumes `target="tell"`, `kb_doc_v401.build_show_context_v401` consumes `target="show"`, and `viewer.py` forwards `target` on `POST /api/doc/feedback`.
   - `kb_doc_store.upsert_section` merges `source_tickets` across versions rather than overwriting prior contributors.
2. **Clean-Room CinemaEngine v2 + Full v1 Compat (`doc_shared/cinema-engine.js`)**:
   - Adds `mount`, `withCamera`, `drawSafeHud`, `drawBackdrop`, `drawVignette`, `drawStarPath`, `drawCapsule`, `drawSocket`, `drawKeyPiece`, `drawPipe`, `drawBrassTag`, `drawSparks`, `boilOffset`, `lerp`, `smoothstep`, overloaded `springMove`/`stagger`, and `destroy()`.
   - Preserves all v1 APIs (`createCinemaStage`, `ditherRect`, `drawCallout`, `drawHudCapsule`, `drawScanlinesAndVignette`, `springTrack`, `.cinema-*` DOM classes) for existing SHOW modules.
3. **Doc UX & Cache-Busted SHOW Auto-Reload (`doc_shared/shell.js`, `v530_doc.css`, `v530_doc_enhancer.js`, `starter-template.html`)**:
   - Moves action buttons (`TELL`, `Generate SHOW`, `Feedback`, `Revert`, `Logs`) into `#v53-bottom-actions` with pure-CSS tooltips (`.kb-tip-wrap`).
   - Suppresses global `.kb-doc-status-banner.wip` while keeping per-section sidebar WIP badges and `.kb-show-wip-stage`.
   - Defaults `#v53-fb-target` to active TELL/SHOW mode, applies targeted feedback via matching generator endpoint, and appends `&bust=<ts>` to `/api/doc/show.js` ES module imports.
4. **Release Versioning & Patchers**:
   - Bumped `viewer.py`, `mcp_server.py`, `resources/app/shell.js`, `plugin.json`, and `.claude-plugin/plugin.json` to `5.3.0`; `wire_v530.py --check` and `wire_v520.py --check` both exit `0`; `package.py` bundles 115 files into `dist/kanbanBoard.plugin`.
