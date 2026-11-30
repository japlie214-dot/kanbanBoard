---
name: identity
state: active
summary: Living Project Identity subsystem (SOUL, CRAFT, UI Specimen Sheet, Voice & Custom layers) with 5-hook prompt injection, /identity/<project> Web UI, and MCP actions.
repo: .
---

# Project Identity Subsystem (`kanban-system/identity`)

Per-project character, engineering sensibilities, visual design philosophy & CSS/HTML specimens, and editorial voice stored under `board/<project>/identity/`.

## Architecture
- **`kb_identity.py`**: Strict path-confined CRUD (`identity_read`, `identity_write`, `identity_edit`, `identity_delete`), repo resolution (`kb_repo_id`), strict-CSP UI sanitizer (`sanitize_ui_html`, `sanitize_css`), CSS swatch parser, and `kb-doc` SOUL+Voice block builder.
- **`kb_identity_hook.py`**: 5-layer split hook runner (`soul`, `craft`, `voice`, `ui`, `custom`, <= 9,000 chars each) across Claude Code, Codex CLI, and Antigravity (`SessionStart` + `PreInvocation` compaction-drop detection).
- **`resources/v500_identity.{css,js}` & `viewer.py`**: Strict-CSP `/identity/<project>` viewer (`SOUL`, `CRAFT`, `UI`, `Voice`, auto-discovered custom tabs).
- **`skills/project-identity/`**: Boss-guided authoring skill (`SKILL.md`, `AUTHORING.md`).
