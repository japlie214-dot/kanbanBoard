# Monitoring roadmap â€” 2026-12-03

## Direction
The dashboard is a read-only monitor. Maximize useful visibility of recorded, authorized evidence without dashboard-originated broker, phone, trading, or administrative commands. Distinguish recorded data from live observations, preserve freshness and provenance, and show missing, partial, stale or unverified evidence honestly. Do not expose secrets or unreviewed sensitive data.

## Priority
1. Establish and verify the read-only boundary end to end, including Worker credential scope, not just buttons and Pages routes. Preserve other authorized command channels where possible; do not deploy or rotate credentials without approval. T083's former dashboard-control objective is superseded; historical evidence remains historical.
2. Continue T082 paired engine evidence, allowlisted export and dashboard rendering for strategy rules and 12 preflight gates, including thresholds, outcomes, source timestamps and failure states. The budget override and gate monitoring are locally tested slices, not full acceptance.
3. Complete T081 independent verification under the read-only direction. Expand coverage and retained history only with explicit privacy, size, and authorization safeguards; no claim that a stored snapshot is live broker state.
4. Complete T085 offline retry and diagnostics verification and then safe, explicitly approved Z10 validation. No test orders; no device replacement until staged inputs, signing, runtime provisioning and non-transmitting test harness are verified. T076 remains blocked on release and real credential readiness. T086 remains blocked pending authorized reconciliation.

## Current state
Local Pages changes remove demo-control writes and retain receipt reads; local tests passed, but they are not deployed. The shared Worker read token still authorizes command/refresh endpoints; Pages restrictions alone are not end-to-end read-only. Credential-free staging now permits only exact reviewed source filenames with matching per-file hashes; it does not approve source content or establish build readiness. Existing deployed services and device behavior are unchanged.
