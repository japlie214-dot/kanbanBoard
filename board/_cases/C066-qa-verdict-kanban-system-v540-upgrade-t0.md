---
id: C066
title: "QA Verdict: kanban-system/v540-upgrade/T001 FAIL (2 P1 blockers)"
kind: qa
author: kb-qa
created_at: "2026-12-02T09:33:23Z"
updated_at: "2026-12-02T09:33:23Z"
tickets:
  - "kanban-system/v540-upgrade/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v540-upgrade"
ticket_titles_json: "{\"kanban-system/v540-upgrade/T001\": \"Apply kanbanBoard-v5.4.0-upgrade cleanly and fix duplicate doc action tooltip\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T09:33:23Z)
## Ponytail Diff
- Inspected `git diff -- . ":!board/" ":!dist/"` plus new files `kb_doc_constraints.py`, `kb_doc_tts.py`, `scripts/wire_v540.py`, and `tests/test_v540_constraint_chain_and_tts.py`, and verified `dist/kanbanBoard.plugin` (119 files, `plugin.json` at `5.4.0`).
- Tooltip cleanup (`doc_shared/v530_doc.css`, `doc_shared/shell.js`, `doc_shared/v530_doc_enhancer.js`) cleanly removes `.kb-tip-wrap[data-tip]` while keeping native `title="..."` attributes, and `doc_shared/shell.js:648` forwards `Object.assign({}, meta, { project, slug })` to `mod.mountShow`.
- `doc_shared/cinema-engine.js` implements v2.1 two-phase `BUT Â·` -> `SO Â·` + `b.term` Safe HUD, muted-by-default `Narrate` toggle (`/api/doc/audio` + `speechSynthesis` fallback), preserves all v1+v2 helpers, and has zero `Math.random()`, `Date.now()`, `style=`, or `alert(`.

## Testing Ladder
- **unit**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> 116 tests ran in 18.562s, OK.
- **integration**: `python scripts/wire_v540.py --check` (exit 0), `python scripts/wire_v530.py --check` (exit 0), `python scripts/wire_v520.py --check` (exit 0), `python kb.py lint` (exit 0, 0 errors/warnings).
- **component / e2e (QA live HTTP & board probes)**:
  - Live `viewer.KanbanServer` `/api/doc/audio` probe + live `board/_cases/` `kb_doc_constraints.collect_case_evidence` probe revealed **2 P1 blockers** (details below).

## Positive + Pluto Witness
- **Positive checks passed**: `test_v540_constraint_chain_and_tts.py` (4/4 tests), `C1000 > C999` numeric sort, `T1` vs `T10` prefix boundary, `CSP` contains `media-src 'self'`, `file=../meta.json` rejected with `404`.
- **P1 Failure 1 â€” Path traversal via `project` / `slug` on `/api/doc/audio` (`kb_doc_tts.py:66-67,112-119`, `viewer.py:756-767`)**:
  - `kb_doc_tts.resolve_audio_file` only regex-checks `filename` (`^(?:manifest\.json|beat-\d{2}\.wav)$`) and `adir not in target.parents`, **never validating `project` or `slug`** (unlike `kb_doc_store._validate_project` and `validate_slug`). Even though `viewer.py:766` catches `ValueError` to return `400`, `resolve_audio_file` never raises it.
  - **Pluto Witness reproduction** against live `viewer.KanbanServer`:
    - `GET /api/doc/section?project=../outside_proj&slug=s` -> `404 {"ok": false, "error": "Invalid project slug '../outside_proj'."}`
    - `GET /api/doc/audio?project=../outside_proj&slug=s&file=manifest.json` -> `200 {"leaked": true}`
    - `kb_doc_tts.resolve_audio_file(board, "p", "../../../../secret2", "manifest.json")` -> resolves outside `board` to `.../secret2/audio/manifest.json`.
  - **Minimal fix**: Validate `project` and `slug` with `kb_doc_store._validate_project(project)` and `kb_doc_store.validate_slug(slug)` inside `kb_doc_tts._section_audio_dir` / `resolve_audio_file` (and assert `board.resolve() in target.parents`), raising `ValueError` on traversal/invalid segments, and add unit + HTTP `400` negative tests for `project=../...` and `slug=../../...`.
- **P1 Failure 2 â€” `kb_doc_constraints.collect_case_evidence` schema mismatch & Test-Fidelity (`kb_doc_constraints.py:145,151,155`, `tests/test_v540_constraint_chain_and_tts.py:52-68`)**:
  - Real Cases created by `kb_cases.api_case_create` (`kb_cases.py:158,187-189`) store `projects: ["<project>"]`, `epics: ["<project>/<epic>"]`, and `kind` in `{"qa", "discovery", "discussion", "bug", "decision"}` â€” **not** scalar `project:`, scalar `epic:`, or `kind: qa_reject|fail`.
  - Because `kb_doc_constraints.py:145` checks `fm.get("project") != project`, line `151` checks `fm.get("epic") in epics`, and line `155` checks `kind in ("qa_reject", "fail")`, every real same-project/same-epic Case not directly naming one of `source_tickets` is dropped, and real `kind: bug` / failing `kind: qa` Cases are never boosted.
  - **Witness reproduction on live board (`C:\Projects\kanbanBoard\board`)**:
    - `kb_doc_constraints.collect_case_evidence(Path("board"), "memberberries", ["memberberries/release/T001"])` returns `[]` despite active `memberberries/release` Cases `C004`â€“`C065`.
    - `kb_doc_constraints.collect_case_evidence(Path("board"), "chicken-farm", [])` returns `[]` despite `C050` and `C051`.
  - **Test-Fidelity gap**: `test_01` in `test_v540_constraint_chain_and_tts.py` fabricated synthetic Cases using the guessed scalar `project:`/`epic:`/`kind: qa_reject` shape instead of creating real Cases via `kb_cases.api_case_create`.
  - **Minimal fix**: Support both `projects` list and scalar `project` (`project == fm.get("project") or project in (fm.get("projects") or [])`), both `epics` (`<project>/<epic>`) and scalar `epic`, and boost `kind in ("qa_reject", "fail", "bug")` plus `kind == "qa"` with fail/reject indicators; add a test in `test_v540_constraint_chain_and_tts.py` using real `kb_cases.api_case_create` + `kb_cases.archive_stale_cases`.

## Advisory Notes
- `P2`: `kb_doc_store.validate_config_patch` (`kb_doc_store.py:101-145`) does not yet allow Boss updates to `tts_enabled`, `tts_auto_install`, or `tts_voice` defined in `DEFAULT_DOC_CONFIG`.
- `P2`: `kb_doc_tts.synthesize_show_audio` (`kb_doc_tts.py:147,160`) filters `clean_beats` before enumerating `index`, which could shift `mBeat.index` if an earlier beat had empty `narration`/`so`/`caption`.

**Verdict: FAIL** (2 P1 blockers â€” returning to `build`)
