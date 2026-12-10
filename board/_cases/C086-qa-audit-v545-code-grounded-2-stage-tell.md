---
id: C086
title: "QA Audit: v545 code-grounded 2-stage TELL architecture (PASS)"
kind: qa
author: kb-qa
created_at: "2026-12-04T01:24:05Z"
updated_at: "2026-12-04T01:24:05Z"
tickets:
  - "kanban-system/v545-tell-architecture/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v545-tell-architecture"
ticket_titles_json: "{\"kanban-system/v545-tell-architecture/T001\": \"Upgrade kb-doc TELL with code-grounded 2-stage architecture and deep technical authoring\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T01:24:05Z)
## Ponytail Diff
- `kb_doc_constraints.py`: Added confined repo root resolution (`_resolve_project_repo_root`), secret/traversal/binary/large-bundle (>28KB) guards (`_safe_read_confined_source`), `collect_repo_source_context`, and `extract_source_files_for_paths`.
- `kb_doc_runner.py`: Added `_collect_tell_bundle` (with `existing_sections` `tell_html[:6000]` and `repo_context`), `build_tell_architect_prompt` (Stage 1), `build_tell_section_prompt` (Stage 2), enriched `build_tell_prompt`, and atomic 2-stage `run_tell_update` (`two_stage` defaults to `executor is None`).
- `doc_prompts/TELL-GUIDE.md`: Rewritten for subsystem sectioning, code-grounded reference contracts, and sanitized HTML hygiene while preserving `<!-- v5.4.1:why-built-this-way -->`.
- `package.py` & `tests/test_v545_tell_architecture.py`: Registered new test file in `CORE_FILES` and added 3 positive + Pluto negative tests.

## Testing Ladder
- **Unit (`tests/test_v545_tell_architecture.py`)**: `Ran 3 tests in 0.379s - OK`
- **Integration (Full suite + lint + package + wire check + live chicken-farm repo scan)**:
  - `$env:KANBAN_TEST_AUTO_CONFIRM='1'; python -m unittest discover -s C:\Projects\kanbanBoard\tests -p "test_*.py"` -> `Ran 132 tests in 82.650s - OK`
  - `python C:\Projects\kanbanBoard\kb.py lint` -> `{"errors": [], "warnings": []}` (exit `0`)
  - `python C:\Projects\kanbanBoard\package.py` -> `Collected 124 files to bundle.` -> `Built: kanbanBoard.plugin (411,065 bytes)` (exit `0`)
  - `python scripts/wire_v541.py --check` -> exit `0`
- **Component / E2E**: `n/a: CLI/prompt orchestration and store atomicity verified against temp boards, real kb_doc_store/kb_doc_v401 persistence, and unmocked C:/Projects/chicken-farm source collection.`

## Positive + Pluto Witness
- **Positive**: `collect_repo_source_context` against `C:/Projects/chicken-farm` returns all 5 source files (`app.html`, `build.mjs`, `game.css`, `game.js`, `verify.mjs`) and omits `farm.html` (62529B) and `preview.html` (57726B) as `large_artifact_omitted`; `run_tell_update(..., two_stage=True)` splits `relay-build` into `build-pipeline` + `verification-harness` and snapshots/deletes `relay-build`.
- **Pluto Negative**: Secret files (`sub/.env`, `secrets.json`, `cert.pem`), path escapes (`sub/../../outside.py`, `/etc/passwd`, `C:\Windows\win.ini`), and `>28KB` HTML bundles (`28001` bytes vs `28000` bytes threshold) are omitted from `source_files`; Stage 2 empty `tell_html` failure leaves existing `manifest.json` and `sections/` completely unmutated.

## Advisory Notes
- `P2` in `kb_doc_constraints.py:228,589,644,714`: `lstrip("./")` strips all leading `.` and `/` characters instead of just the `"./"` prefix. `_is_confined_to` still prevents any escape or `.env*` leak, so there is no security failure, but `removeprefix("./")` would strictly reject `"../outside.py"` as `(None, None)` even if a same-named `outside.py` exists inside `repo_root`.

Verdict: PASS
