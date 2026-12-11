---
id: C180
title: "T095 QA: 0.46.0 search form and where"
kind: qa
author: kb-qa
created_at: "2026-12-10T08:27:21Z"
updated_at: "2026-12-10T08:27:21Z"
tickets:
  - "memberberries/release/T095"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T095\": \"0.46.0: search filters by form and property values\"}"
attachments:
  - "_cases/attachments/C180/T095_qa_evidence.md"
---
## Initial Post (kb-qa · 2026-12-10T08:27:21Z)
## Ponytail Diff
Raw diff read first. Filter applied to lexical and vector candidates before the top-10 truncation in both fuse_edges and fuse_with_params. Unfiltered path unchanged (empty filter calls search_explained). Argument rules in search_filter match the stated limits. Minimal, no store change, validation kept. Advisory: the filter closure is duplicated across the two paths, and the thread-local FILTER is not cleared on panic.

## Testing Ladder
- unit: n/a (Filter and search_filter covered only via integration)
- integration: PASS, search_can_be_limited_by_form_and_by_property_values 1 passed
- component: n/a (no boundary beyond MCP and CLI surfaces)
- e2e: PASS, cargo test --workspace --no-fail-fast, 24 result blocks, 0 failed, no FAILED or panicked
- CLI smoke: bad --where, bad --form, extra positional, --where without value all exit 2 with usage

## Positive + Pluto Witness
Positive: unfiltered lists all three; where status=rejected lists only fencing; form decision plus where status=accepted lists watering and ladder.
Negative: where {} refused; list value refused; form "Not A Form" refused; extra argument refused; form claim gives 0 nodes match.
Not witnessed by test: 9 properties, key over 64 bytes, text over 256 bytes (code only).

## Advisory Notes
1. CLI passes --form knowledge through unmapped; the tool maps it to fact. Align or document.
2. Add a drop guard for FILTER.
3. Share the filter pass helper.
4. Add witnesses for the remaining refusal bounds.

## Verdict: PASS

### Attachments
- `_cases/attachments/C180/T095_qa_evidence.md`
