---
id: C075
title: "QA verdict: kanban-system/v542-show-overhaul/T001 PASS (HiDPI CinemaEngine + SHOW verifier)"
kind: qa
author: kb-qa
created_at: "2026-12-03T04:32:10Z"
updated_at: "2026-12-03T04:32:10Z"
tickets:
  - "kanban-system/v542-show-overhaul/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v542-show-overhaul"
ticket_titles_json: "{\"kanban-system/v542-show-overhaul/T001\": \"Overhaul CinemaEngine HiDPI rendering, forgiving APIs, custom Canvas 2D prompt guidance, and pre-save JS verifier gate\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T04:32:10Z)
## Ponytail Diff
- `doc_shared/base.css`: Removed `image-rendering: pixelated;` and `image-rendering: crisp-edges;` from `.cinema-canvas`.
- `doc_shared/cinema-engine.js`: Upgraded to `DPR = 2` (`960x540` backing store with logical `480x270` transforms & high-quality smoothing), added `easeSpring(u)` + backward-compatible `springMove(0, 1, progress)`, hardened forgiving helpers (`drawBrassTag`, `drawPipe`, `drawSparks`, `drawKeyPiece`, `drawHudCapsule`, `drawBadge`, `drawCurvedArrow`, `drawCoin`, `drawPadlock`, `drawDial`), widened `drawSafeHud` beat badge cap (`bw <= 308`), and preserved strict CSP compliance.
- `doc_prompts/SHOW-GUIDE.md` & `kb_doc_runner.py`: Unlocked native Canvas 2D custom illustration inside `x in [34..446], y in [38..224]`, documented exact `CinemaEngine` API signatures (`boilOffset` scalar, `easeSpring`), and wired `kb_doc_show_verify.verify_show_js` + 1-shot auto-repair + hard fatal gate into `run_show_generate`.
- `kb_doc_show_verify.py`: Added Node ESM + real `cinema-engine.js` + Canvas `Proxy` gate trapping syntax/CSP/runtime errors, `NaN`/`Infinity` draw args, off-canvas text clipping, and static renders.
- `package.py`, `dist/kanbanBoard.plugin` (`123` files), and `tests/test_v542_show_engine_and_verifier.py`: Bundled and verified.

## Testing Ladder
- **Unit (`unit`)**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 127 tests in 22.265s`, `OK`.
- **Integration (`integration`)**: `wire_v520.py --check`, `wire_v530.py --check`, `wire_v540.py --check`, `wire_v541.py --check` all exited `0`; `python kb.py lint` -> `{"errors": [], "warnings": []}`; `dist/kanbanBoard.plugin` verified for exact `123`-file manifest and SHA-256 parity against `package.collect_all_files()`; direct Node ESM test of `doc_shared/cinema-engine.js` verified `DPR=2`, `960x540`, `setTransform=[2,0,0,2,0,0]`, `easeSpring`, `springMove(0,1,0.5)`, `hudBeatWidth=308`, and all drawing helpers.
- **Component (`component`)**: n/a â€” Canvas rendering primitives and DOM mount controls exercised via Node ESM harness + `kb_doc_show_verify`.
- **E2E (`e2e`)**: `test_03_runner_repairs_broken_show_and_blocks_persistent_nan` + strict `verify_show_js` verification of all 3 live `board/chicken-farm/doc/sections/{glossary,relay-build,simulation}/show.js` modules (`ok: True, fatal: [], warnings: []`).

## Positive + Pluto Witness
- Positive: `GOOD_CUSTOM_SHOW` and all 3 regenerated `chicken-farm` SHOW modules passed `verify_show_js(..., strict=True)` cleanly; `run_show_generate` 1-shot repair recovered from NaN attempt 1.
- Pluto Negative Witnesses: `boil.y` caught both statically (including historical snapshot `board/chicken-farm/doc/.snapshots/simulation/20261203T042239Z/show.js`) and dynamically via renamed variable `b.y` triggering `NaN/Infinity draw args detected: fillRect(arg[0]=NaN)`; clipped `fillText("CLIPPED_TEXT", 560, 120)` and frozen renders caught under `strict=True`; `Math.random()`, `Date.now()`, and `style=` fatally blocked; persistent `NaN` blocked `run_show_generate` without overwriting valid saved `show_js`.

## Advisory Notes
- `kb_doc_runner.py:663` (`P2`): `strict_verify = executor is None` skips warning-level checks when a custom `executor` is injected (preserving mock test compatibility) while still enforcing all fatal checks.
- `doc_shared/cinema-engine.js:190` (`P2`): `drawHudCapsule` v1 vs v2 detection uses `(arguments.length >= 5 || beatIdx > totalBeats)`; passing 5th `opts` arg avoids ambiguity when `x <= y`.

## Verdict: PASS
