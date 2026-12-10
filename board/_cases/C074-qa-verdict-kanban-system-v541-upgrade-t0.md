---
id: C074
title: "QA verdict: kanban-system/v541-upgrade/T001 PASS (v5.4.1 merge + hardening)"
kind: qa
author: kb-qa
created_at: "2026-12-03T03:33:52Z"
updated_at: "2026-12-03T03:33:52Z"
tickets:
  - "kanban-system/v541-upgrade/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v541-upgrade"
ticket_titles_json: "{\"kanban-system/v541-upgrade/T001\": \"Apply kanbanBoard-v5.4.1-upgrade cleanly with v5.4.0 Case/path-safety hardening preserved\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T03:33:52Z)
## Ponytail Diff
- `kb_doc_constraints.py`: Cleanly merges v5.4.0 hardening (`_parse_frontmatter` inline+block YAML lists, integer `C1000>C999` sort, exact `_ticket_matches` for `T1` vs `T10`, `projects[]`/`epics[]`/`kind` schema matching, archived/cross-project Case isolation) with v5.4.1 5-tier Zero-Case Constraint Mining (`cases` -> `preempted` -> `pluto_tests` -> `tell_decisions` -> `tickets_only`/`inferred`), confined repo test file mining via `_is_confined_to`, `_clip` payload truncation, and `extract_tell_decisions`.
- `kb_doc_runner.py`: Passes `constraint_evidence` in `build_tell_prompt` and `tell_html=bundle.get("tell_html") or ""` in `build_show_prompt`.
- `doc_prompts/SHOW-GUIDE.md`, `doc_prompts/TELL-GUIDE.md`, `skills/kanban/SKILL.md`: Updated cleanly while preserving v5.3.0/v5.4.0 guide contracts plus v5.4.1 markers.
- `scripts/wire_v541.py`, version bumps `5.4.0 -> 5.4.1` (`viewer.py`, `mcp_server.py`, `resources/app/shell.js`, `plugin.json`, `.claude-plugin/plugin.json`), `package.py`, `dist/kanbanBoard.plugin` (`121` files, `387,181` bytes), `tests/test_v541_preempted_constraints.py`, and test version tuples (`test_v401*`, `v402*`, `v500*`, `v520*`, `v530*`, `v540*`) all verified.

## Testing Ladder
- **Unit (`unit`)**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 124 tests in 20.852s`, `OK`.
- **Integration (`integration`)**: `wire_v520.py --check`, `wire_v530.py --check`, `wire_v540.py --check`, `wire_v541.py --check` all exited `0`; `python kb.py lint` returned `{"errors": [], "warnings": []}`; `dist/kanbanBoard.plugin` verified for exact 121-file list and SHA-256 parity against `package.collect_all_files()`; live `collect_case_evidence(Path("board"), "kanban-system", ["kanban-system/v540-upgrade/T001"])` returned `['C066', 'C067', 'C056', 'C027', 'C019', 'C017']`.
- **Component (`component`)**: n/a â€” covered by unit and viewer HTTP integration tests.
- **E2E (`e2e`)**: `test_runner_tell_and_show_prompts_include_zero_case_tiers` and live HTTP `/health` + `/api/doc/*` checks in `test_v520`/`test_v530`/`test_v540` passed.

## Positive + Pluto Witness
- Positive: 5-tier priority (`preempted`, `pluto_tests`, `tell_decisions`, `cases`), `TELL`/`SHOW` prompt integration, and `wire_v541` idempotency passed.
- Pluto Negative Witnesses: `_is_confined_to` rejected sibling-prefix `repo_evil/tests/test_evil.py` (`False`) and `../` traversal paths yielded 0 leaked tests; `T1` vs `T10` matched only `Exact T1`; `collect_case_evidence` returned `['C1000', 'C999']` while excluding `status: archived`, `_cases/_archived/`, and cross-project `projects: [projB]`; corrupt/missing inputs degraded to `inferred`; oversized payloads clipped to `<= 240` chars.

## Advisory Notes
- `kb_doc_constraints.py:386` (P2): `case_files = sorted(cdir.glob("C*.md"), key=lambda p: (_case_sort_num(p.stem), p.stem), reverse=True)` passes full `p.stem` (e.g., `C1000-slug`) to `_case_sort_num` (which matches `^[Cc](\d+)$`), returning `-1` for slugged filenames; final ranking on line 430 still sorts accurately by `_case_sort_num(cid)` across all scanned files, so runtime results are unaffected. Using `p.stem.split("-", 1)[0]` on line 386 would align the pre-sort with line 408.

## Verdict: PASS
