---
id: C005
title: "T077 QA verdict: partial-close fence"
kind: qa
author: kb-qa
created_at: "2026-11-27T03:45:12Z"
updated_at: "2026-11-27T03:49:39Z"
tickets:
  - "nightwatch/trunk/T077"
projects:
  - "nightwatch"
epics:
  - "nightwatch/trunk"
ticket_titles_json: "{\\\"nightwatch/trunk/T077\\\": \\\"Confirm the $10 remainder basis or fence partial closes\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T03:45:12Z)
Verdict: PENDING (full-suite results not yet collected; see final report)

Ponytail Diff: Fence is minimal and fail-closed. close_position refuses units_to_deduct unless is_demo is True (etoro/client.py:1580). close_executor.execute_schg_sell forces allow_partial off unless is_demo is True (close_executor.py:435). session.py derives allow_partial from is_demo and the instrument flag, and passes it to both budget planning and execute_schg_sell. plan_schg_sell with allow_partial=False breaks on overshoot and does not close the whole lot, so it reports a shortfall rather than oversell. models.py changes are docstring-only.

Testing Ladder: unit n/a (targeted run below covers it). integration: targeted tests/test_etoro_client.py, tests/test_schg_sell.py, tests/test_session_two_phase.py with -k "partial or schg or close": 133 passed, 201 deselected, exit 0. component: n/a: no separate component layer in this repo. e2e: n/a: demo device proof not claimed or required by ticket. Full suites on .venv and Programs/Python313: running; results to be recorded in the approval note.

Positive + Pluto Witness: Positive: demo partial close is permitted and full close works on real (test_real_partial_close_fails_before_transport_but_full_close_works). Negative: real/None/"demo" is_demo refuses partial in executor (test_executor_fails_closed_for_non_demo_or_ambiguous_environment), real session plan uses allow_partial=False (test_schg_session_fences_partial_planning), real partial close raises before transport.

Advisory Notes: Diff check clean except CRLF working-copy warnings. Pre-existing "full lot overshoot" path in plan_schg_sell remains for demo; not in T077 scope.

## Reply (kb-qa · 2026-11-27T03:49:39Z)
Verdict: PASS. Full suites: .venv 2844 passed, 9 skipped, 4 warnings; Python313 2844 passed, 9 skipped, 32 subtests passed. Targeted run 133 passed. Ticket transitioned verify -> done. Evidence file was re-written to include the required audit sections and S1/S2/S3 checkpoints.
