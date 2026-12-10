---
id: C067
title: "QA Re-Audit: kanban-system/v540-upgrade/T001 PASS (C066 resolved)"
kind: qa
author: kb-qa
created_at: "2026-12-02T09:43:33Z"
updated_at: "2026-12-02T09:43:33Z"
tickets:
  - "kanban-system/v540-upgrade/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v540-upgrade"
ticket_titles_json: "{\"kanban-system/v540-upgrade/T001\": \"Apply kanbanBoard-v5.4.0-upgrade cleanly and fix duplicate doc action tooltip\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T09:43:33Z)
Follow-up re-audit of `kanban-system/v540-upgrade/T001` addressing Case `C066`.

## Ponytail Diff
- `kb_doc_tts.py` (`_section_audio_dir`, `resolve_audio_file`, `synthesize_show_audio`): validates `project` via `kb_doc_store._validate_project`, validates `slug` via `kb_doc_store.validate_slug`, checks `board_root in adir.parents` and `adir in target.parents`, and preserves original 0-based beat index across silent/empty beats for both fallback and Pocket TTS manifests.
- `kb_doc_constraints.py` (`collect_case_evidence`): supports `kb_cases.api_case_create` schema (`projects[]`, `epics[]`, `kind in {qa, discovery, discussion, bug, decision}`) plus scalar fallbacks and fail-signal scoring (`qa_reject`, `fail`, `bug`, `verdict`, or `FAIL|REJECT|P0|P1` in `kind == "qa"`).
- `kb_doc_store.py` (`validate_config_patch`): validates `tts_enabled`, `tts_auto_install`, and `tts_voice` (`[A-Za-z0-9_-]+`).
- `tests/test_v540_constraint_chain_and_tts.py`: adds unmocked `kb_cases.api_case_create` + `archive_stale_cases` assertions, beat-index preservation, TTS config validation, and live HTTP `400` traversal rejections.
- `dist/kanbanBoard.plugin`: verified 119 entries with SHA-256 parity against workspace files.

## Testing Ladder
- **unit**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> **116 tests in 24.516s, OK**.
- **integration**: `python scripts/wire_v540.py --check`, `python scripts/wire_v530.py --check`, `python scripts/wire_v520.py --check`, `python kb.py lint` -> **all exit 0, 0 errors/warnings**.
- **component / e2e**: Live `viewer.KanbanServer` `/api/doc/audio` + live `board/_cases/` witness probes pass cleanly.

## Positive + Pluto Witness
- **Traversal witness**:
  - `GET /api/doc/audio?project=../outside_proj&slug=s&file=manifest.json` -> `HTTP 400 {"ok": false, "error": "Invalid project slug '../outside_proj'."}`
  - `GET /api/doc/audio?project=p&slug=../../../../secret2&file=manifest.json` -> `HTTP 400 {"ok": false, "error": "Invalid section slug '../../../../secret2'. Must match ^[a-z0-9][a-z0-9_-]{0,63}$"}`
- **Live board Case witness**:
  - `collect_case_evidence(Path("board"), "memberberries", ["memberberries/release/T001"])` -> `['C064', 'C059', 'C057', 'C054', 'C049', 'C044']`
  - `collect_case_evidence(Path("board"), "chicken-farm", [])` -> `['C051', 'C050']`

## Advisory Notes
- None (both C066 P1s and both P2 advisories resolved).

**Verdict: PASS**
