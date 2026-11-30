---
id: C023
title: "T010 QA Verdict: Favicon and SVG Logo on /identity and /doc"
kind: qa
author: kb-qa
created_at: "2026-11-30T04:12:35Z"
updated_at: "2026-11-30T04:12:35Z"
tickets:
  - "kanban-system/ui/T010"
projects:
  - "kanban-system"
epics:
  - "kanban-system/ui"
ticket_titles_json: "{\"kanban-system/ui/T010\": \"Add KanbanBoard favicon and SVG brand logo to /identity/<project> and /doc/<project> pages\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T04:12:35Z)
## Ponytail Diff
Reviewed raw `git diff` across `viewer.py`, `scripts/wire_v500.py`, `resources/v500_identity.css`, `doc_shared/starter-template.html`, `doc_shared/shell.js`, `doc_shared/base.css`, `tests/test_v402_defaults_and_ui.py`, and `tests/test_v500_identity_and_hooks.py`:
- `/identity/<project>` in `viewer.py:744` matches `scripts/wire_v500.py:34-51` (`IDENTITY_SHELL_HTML`) byte-for-byte, adds `<link rel="icon" type="image/svg+xml" href="/favicon.svg"/>` and `<img src="/assets/logo.svg" .../>` inside `<a class="v5-mark" href="/">`.
- `/doc/<project>` (`doc_shared/starter-template.html:8`, `doc_shared/shell.js:195,206`) adds `/favicon.svg` and renders `.kb-doc-brand` (`href="/"`) with `/assets/logo.svg` in both empty (`!sections.length`) and populated states, escaping `project` via `esc(project)` and containing zero `style=` attributes.
- `resources/v500_identity.css:66-71` and `doc_shared/base.css:73-85` style `.v5-logo-img` and `.kb-doc-brand`/`.kb-doc-logo` cleanly with strict CSP compliance.

## Testing Ladder
- `unit`: PASS â€” `python -m unittest tests.test_v402_defaults_and_ui -v` (3/3 passed in 0.647s)
- `integration`: PASS â€” `python -m unittest tests.test_v500_identity_and_hooks -v` (6/6 passed in 3.995s)
- `component`: PASS â€” `python C:\Projects\kanbanBoard\scripts\wire_v500.py --check` (6/6 `[ok]`), `python C:\Projects\kanbanBoard\scripts\pre_commit_verify_done.py` (`verify-done: OK`)
- `e2e`: n/a (verified via ephemeral `KanbanServer` HTTP route/header/CSP checks; headless browser DOM rendering not invoked)

## Positive + Pluto Witness
- Positive (ephemeral `KanbanServer`): `/favicon.svg` and `/assets/logo.svg` return `200 image/svg+xml`; `/identity/kanban-system` and `/doc/kanban-system` return `200` with strict `Content-Security-Policy` (`default-src 'none'; style-src 'self'; script-src 'self'; ...`) and zero `style=` attributes; `/doc-shared/shell.js` contains 2 `.kb-doc-brand` (`href="/"`) + `/assets/logo.svg` blocks and zero `style=`.
- Pluto Negative: `/doc/..%2Fescape` -> `400`, `/doc/` -> `404`, `/api/identity?project=..%2Fescape` -> `400`, `/assets/nonexistent.svg` -> `404`.

## Advisory Notes
- None blocking.

**Verdict: PASS**
