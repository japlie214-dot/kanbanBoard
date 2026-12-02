---
id: C058
title: "T001 QA Verdict PASS: Separate edge trunks and align fan-in/fan-out pills"
kind: qa
author: kb-qa
created_at: "2026-12-02T01:45:01Z"
updated_at: "2026-12-02T01:45:01Z"
tickets:
  - "kanban-system/v521-diagram-polish/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v521-diagram-polish"
ticket_titles_json: "{\"kanban-system/v521-diagram-polish/T001\": \"Separate edge trunks and align fan-in/fan-out pills cleanly in kb_stack_diagram.py\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T01:45:01Z)
## Ponytail Diff
- `kb_stack_diagram.py`: `edges_per_gutter` now tracks only adjacent-column edges (`abs(dg - sg) == 1`) with per-gutter `gutter_max_pill` and separated `pill_zone + trunk_w + 20` width budgeting. Section 4 computes `gutter_plan` (`fan_out = len(dsts) > len(srcs)`) so fan-out gutters place trunks on the left (`-dy` span ordering) and pills on the destination/right side (`cy2`), while fan-in/1-to-1 gutters place pills on the source/left side (`cy1`) and trunks on the right (`+dy` span ordering). Existing `ValueError` validation and vertical pill collision fallback remain intact.
- `tests/test_v520_logs_diagram_export_and_cases.py`: Added strict bounding-box non-intersection check across every vertical edge trunk (`y1 != y2`) vs every `kb-edge-pill` rect, plus `emits` above `asserts 19 IDs` assertion.
- `board/kanban-system/v521-diagram-polish/epic.md`: Documents the fan-in/1-to-1 vs fan-out gutter invariant.
- `dist/kanbanBoard.plugin`: Rebuilt cleanly (`111 files`, `349,968 bytes`).

## Testing Ladder
- **Unit**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 109 tests in 74.479s` (`OK`).
- **Integration**: `python C:\Projects\kanbanBoard\package.py` -> exit 0 (`111 files`, `349,968 bytes`); `python -c "import kb; print('LINT:', kb.api_lint(kb.board_root()))"` -> `LINT: {'errors': [], 'warnings': []}`.
- **Component**: Direct unmocked calls to `kb_stack_diagram.render_stack_diagram_svg` and `render_stack_diagram_fragment` verified SVG structure and geometry.
- **E2E**: `n/a` (Edge visual E2E recorded by builder; QA verified live SVG geometry + full 109-test suite including live HTTP/SSE tests).
- **Test-Fidelity**: `golden fixture` n/a (pure stdlib SVG renderer); `e2e seam` real renderer invoked directly; `surface errors` `ValueError` raised cleanly on invalid/empty specs; `live resource hygiene` clean teardown across all 109 tests.

## Positive + Pluto Witness
- **Positive**: `test_02` passes with `emits` above `asserts 19 IDs` and zero trunk-through-pill intersections; direct QA probe confirmed 3-way fan-out pill ordering (`e1`, `e2`, `e3`) without intersections and unlabeled 2-to-1 fan-in rendering without pills.
- **Pluto Negative**: `render_stack_diagram_svg` raises `ValueError` on `[]`, `None`, and `{"title": "Empty", "groups": []}`.

## Advisory Notes
- None blocking (P2): In mixed N-to-M gutters where `len(dsts) <= len(srcs)` and multiple edges share a source node, vertical collision separation (`kb_stack_diagram.py:518-531`) prevents pill overlap cleanly.

Verdict: PASS
