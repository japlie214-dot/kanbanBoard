---
id: C076
title: "QA Verdict PASS: kanban-system/v543-cutaway-show-sync/T001 (cutaway helpers + audio beat-hold sync)"
kind: qa
author: kb-qa
created_at: "2026-12-03T05:25:48Z"
updated_at: "2026-12-03T05:25:48Z"
tickets:
  - "kanban-system/v543-cutaway-show-sync/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v543-cutaway-show-sync"
ticket_titles_json: "{\"kanban-system/v543-cutaway-show-sync/T001\": \"Sync beat progression to audio/speech end and teach cutaway physical embodiment formula in SHOW\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T05:25:48Z)
### Ponytail Diff
- `doc_shared/cinema-engine.js`: Added `drawGear`, `drawScaleBeam`, `drawTank`, `drawChannel` mechanical helpers, continuous `liveTime` (`liveT`) clock, audio-video beat-hold gating (`speechBusy`, `speechGen`, `manifestLoaded`, `dt` clamped `[0, 0.05]`), `stopSpeech()` on seek/restart/key-reset, and `isSpeechBusy()`/`isNarrating()`.
- `doc_prompts/SHOW-GUIDE.md` & `kb_doc_runner.py`: Updated SHOW authoring guide and `build_show_prompt` to Physical Cutaway Formula (mute-first storytelling, ban wireframe telemetry panels, `>= 26px` vertical clearance, 8â€“12 word narration).
- `kb_doc_show_verify.py`: Exposed `liveT`, `drawGear`, `drawScaleBeam`, `drawTank`, and `drawChannel` in Node Canvas Proxy harness.
- `tests/test_v542_show_engine_and_verifier.py`: Added `test_04_mechanical_cutaway_helpers_and_audio_beat_sync` covering mechanical helpers, audio hold/release, and `now < lastNow` negative-`dt` Pluto trap.

### Testing Ladder
- **Unit**: `python -m unittest -v tests/test_v542_show_engine_and_verifier.py` -> 4/4 passed (`0.922s`).
- **Integration**: `KANBAN_TEST_AUTO_CONFIRM=1 python -m unittest discover -s tests -p "test_*.py"` -> 128/128 passed (`19.648s`); `python kb.py lint` -> 0 errors, 0 warnings; `scripts/wire_v520.py`..`wire_v541.py --check` -> exit 0; `package.py` -> built `dist/kanbanBoard.plugin` (123 files, 401,872 bytes).
- **Component**: Static CSP/safety check on `doc_shared/cinema-engine.js` -> 0 `Math.random()`, 0 `Date.now()`, 0 `eval`/`new Function`, 0 `style=` attributes, `innerHTML` only cleared with `""`.
- **E2E**: Inspected Edge screenshots (`simulation/f1.png`, `simulation/f3.png`, `glossary/f2.png`, `relay-build/f3.png`) confirming cutaway mechanical visuals without wireframe telemetry cards.

### Positive + Pluto Witness
- Positive: `test_04` verifies `heldT` stays in `[2.85, 2.95]` while `heldLiveT > 3.5` during speech hold, then advances past `3.0` on `audio.onended()`.
- Pluto Negative:
  - `rafCb(fakeNow - 15)` (`now < lastNow`): `firstTickT >= 0.0` (clamped `dt >= 0`).
  - Independent Node probe: `NaN`/`Infinity`/empty inputs to mechanical helpers produced `nanOps = 0`.
  - Independent Node probe: rejected `Audio.play()` promise releases `isSpeechBusy() === false` via `playRes.catch(finishSpeech)`.

### Advisory Notes
- `doc_shared/cinema-engine.js:730`: `drawChannel` does not validate `Number.isFinite` on individual `points` coordinates (still caught by `kb_doc_show_verify.py` NaN check).
- `kb_doc_runner.py:551`: JSON example snippet still shows `render(ctx, { t })` vs `render(ctx, { t, liveT })` at line 544.
- Generated `chicken-farm` SHOW screenshots show minor cosmetic overlap (`glossary/f2.png` `Need 45c` pill near `SO` caption; `simulation/f3.png` `30c` coin touching pan line) in generated art only.

### Verdict: PASS
