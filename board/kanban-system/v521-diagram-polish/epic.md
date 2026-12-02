---
name: v521-diagram-polish
state: completed
summary: Eliminate trunk-through-pill overlap and align fan-out edge pills in kb_stack_diagram.py.
repo: .
---

# v521-diagram-polish

## Gutter Pill vs Trunk Corridor Invariant
1. **Fan-in / 1-to-1 gutters** (`unique_dsts <= unique_srcs`):
   - Edge pills render on the left (source side) aligned at `cy1`.
   - Vertical orthogonal trunks render in the right corridor (`>= g_left + max_pw + 40`), ordered by ascending `|cy1 - cy2|` so inner rows turn earliest with zero line crossings.
2. **Fan-out gutters** (`unique_dsts > unique_srcs`):
   - Vertical orthogonal trunks render in the left corridor, ordered by descending `|cy1 - cy2|`.
   - Edge pills render on the right (destination side) aligned cleanly at `cy2` (`emits` on row 0 above `asserts 19 IDs` on row 1), eliminating trunk-behind-pill intersections.
