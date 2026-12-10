---
id: C087
title: "QA Verdict: PASS for v544 unconstrained SHOW and camera verifier"
kind: qa
author: kb-qa
created_at: "2026-12-04T01:24:15Z"
updated_at: "2026-12-04T01:24:15Z"
tickets:
  - "kanban-system/v544-unconstrained-show/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v544-unconstrained-show"
ticket_titles_json: "{\"kanban-system/v544-unconstrained-show/T001\": \"Unconstrain kb-doc SHOW prompts from forced metaphors and beat quotas\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T01:24:15Z)
## Ponytail Diff
- `doc_prompts/SHOW-GUIDE.md` (1-15): Stripped 4-beat quotas and fixed steampunk/gear analogies; retained 480x270 DPR=2 Canvas 2D contract, `{ x: 240, y: 135, zoom: 1 }` neutral `withCamera` center, `t`+`liveT`, `drawSafeHud`, synced `"that's ..."` / `"those are ..."` callouts, scalar `boilOffset`, `easeSpring`, `createRNG`, CSP rules.
- `doc_shared/cinema-engine.js` (777-793): `drawSafeHud` drops `BEAT X/Y Â· ` prefix and omits blank label badge.
- `kb_doc_runner.py` (717-790, 949-995, 1040): Stage 1 `build_show_director_prompt` (strips `existing_show_js`, keeps `"that's <concept>"` inside `narration`), Stage 2 `build_show_animator_prompt` (`{ x: 240, y: 135, zoom: 1 }` + non-stacked `"that's ..."` callouts), 2-stage wiring in `run_show_generate` (`executor is None`), and `{ x: 240, y: 135, zoom: 1 }` repair hint.
- `kb_doc_v401.py` (120-125): `build_show_context_v401` triggers `fresh_synthesis` on `open_fb` or `gap == 0`.
- `kb_doc_show_verify.py` (37-64, 79-125, 198-207, 236-268): Full 2D affine matrix tracking (`curMat`, `mulMat`, `txPt`, `matStack`), `withCamera` origin-displacement guard, and transformed `fillText` clipping check.
- `tests/test_v530`, `test_v540`, `test_v542`: Updated guide/prompt checks and added `test_05_verifier_catches_camera_zero_origin_displacement_and_prompts_stage_contract`.

## Testing Ladder
- **unit**: `KANBAN_TEST_AUTO_CONFIRM=1` unittest discover -> 132 tests in 83.422s, OK.
- **integration**: `kb.py lint` (0 errors, 0 warnings), `package.py` (124 files, 411,065 bytes, exit 0), `wire_v520..v541 --check` (all exit 0).
- **component**: Node ESM `drawSafeHud` test verified `'Kitchen Prep'` without `'BEAT '` prefix and empty-label omission.
- **e2e**: `verify_show_js(..., strict=True)` against real `doc_shared/cinema-engine.js` in Node ESM + real `KanbanServer` HTTP routes in `test_v530`/`test_v540`.

## Positive + Pluto Witness
- **Positive**: `{ x: 240, y: 135, zoom: 1 }` passed strict verifier; `gap == 0` returned `fresh_current_state`; Stage 1/2 prompts enforce `"that's <concept>"` in narration (no `"spotlight"` JSON field) and `{ x: 240, y: 135, zoom: 1 }`.
- **Pluto Negative**: `{ x: 0, y: 0, zoom: 1 }` failed strict verifier (0 in-view vs 96 off-screen + clipped text); transformed off-canvas `fillText` failed with `Off-canvas clipped text`; `boil.y` NaN and frozen renders failed.

## Advisory Notes
- `kb_doc_show_verify.py:251` (`P2`): `render` state passes `withCamera: realEngine.withCamera` instead of `engineProxy.withCamera` (destructuring `{ withCamera }` from state would bypass `camOffsetHits`).
- `kb_doc_runner.py:950` (`P2`): 2-stage flow runs only when `executor is None`.

Evidence: `evidence/kanban-system/v544-unconstrained-show/T001-qa.md`

## Verdict: PASS
