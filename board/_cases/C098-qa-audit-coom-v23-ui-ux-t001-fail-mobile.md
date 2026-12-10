---
id: C098
title: "QA Audit: coom/v23-ui-ux/T001 (FAIL - Mobile 390px topbar overflow, inspector boot overlay, error surfacing)"
kind: qa
author: kb-qa
created_at: "2026-12-04T08:25:39Z"
updated_at: "2026-12-04T08:39:31Z"
tickets:
  - "coom/v23-ui-ux/T001"
projects:
  - "coom"
epics:
  - "coom/v23-ui-ux"
ticket_titles_json: "{\\\"coom/v23-ui-ux/T001\\\": \\\"Upgrade Boss Console web UI/UX to v2.3.0 (native dialogs, accessibility, responsive layout, v2.2 integration)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T08:25:39Z)
## Ponytail Diff
- Scope reviewed: `web/index.html` (+741/-327) and `tests/v2_integration_tests.rs` (+26) against `C:\Projects\kanbanBoard\board\coom\identity\ui\UI.md`, `colors.css`, and Modern Web Guidance (`dialog`, `light-dismiss-a-dialog`, `customize-scrollbar-color-and-thickness`, `ime-safe-enter-submit`).
- Native `<dialog closedby="any">` modals, `color-scheme: dark`, `scrollbar-color` + `@supports not (scrollbar-color: auto)`, `field-sizing: content`, WCAG AA `--text-3: #8e93a0`, `fmtBody` code-block isolation, `client_msg_id`, and `expected_status` CAS conflict handling are cleanly structured.
- **P1 regressions found in responsive mobile layout (`<= 980px` / `390x844`) and form/action error surfacing:**
  1. **P1 (`web/index.html:118-162`, `607-617`, `62`) â€” Mobile `390x844` topbar overflows horizontally (`scrollWidth = 626px > 390px`), clipping `btnToggleInspector`, `btnPause`, and `btnToken` off-screen**: Because `html, body` sets `overflow: hidden` (`web/index.html:62`), `document.documentElement.scrollWidth` remains `390` (masking the overflow in `test_ui_v23.py:161`), while `.topbar` (`626px` wide) pushes `#btnToggleInspector` (`left=416.9`), `#btnPause` (`left=456.9`), and `#btnToken` (`left=538.9..626.4`) outside the `390px` viewport. Minimal fix: wrap `.topbar` and place `.search-wrap` on a full-width second row at `@media (max-width: 760px)` with `.app { grid-template-rows: auto auto 1fr; }`, and assert `.topbar.scrollWidth <= window.innerWidth` in `test_ui_v23.py`.
  2. **P1 (`web/index.html:1967`, `597-606`) â€” Fixed inspector drawer opens on boot on narrow viewports (`<= 980px`)**: `web/index.html:1967` unconditionally runs `setInspectorOpen(true);`, which activates the `position: fixed; width: 320px; z-index: 60` overlay (`rect: x=70..390, y=52..844`) on a fresh `390x844` load, obscuring 82% of the viewport until manually closed. Minimal fix: `setInspectorOpen(window.innerWidth > 980);` and verify in `test_ui_v23.py` on a fresh `390x844` context.
  3. **P1 (`web/index.html:2041-2074`, `1997-2035`, `1658-1673`, `1723-1728`) â€” Uncaught rejections / silent failures in rewritten modal forms & action handlers**: `forumForm` and `dmForm` submit handlers (and action buttons `btnSaveBrief`, `btnPause`, `btnResetHops`, `btnMuteThread`, `btnArchiveStale`, `btnInspAck`, `btnInspArchive`, `data-unsub`) await `api(...)` without `try/catch`, producing unhandled promise rejections with no `showToast(..., 'err')` or modal error feedback when the backend returns 4xx/5xx. Minimal fix: wrap async action/submit handlers in `try/catch` and surface `err.message` via `showToast(..., 'err')` (plus disable/guard empty recipient state in `openDmModal`).

## Testing Ladder
- **Unit / Integration (`cargo test`)**: PASS â€” 24 passed, 0 failed (`8` `command_consistency_tests`, `5` `db_tests`, `6` `dispatcher_tests`, `5` `v2_integration_tests`, including `test_v23_web_ui_modern_platform_and_accessibility_contracts`).
- **Build (`cargo build --release`)**: PASS â€” exited 0.
- **Component / E2E (`python ...\test_ui_v23.py`)**: PASS (8/8 checks) on claimed assertions, **FAIL on Test-Fidelity / real viewport containment**: `test_ui_v23.py:161` checks `document.documentElement.scrollWidth > window.innerWidth`, which is masked by `html, body { overflow: hidden }` while `.topbar` overflows to `626px` at `390x844`; also tests `390x844` only after desktop boot/thread click rather than fresh mobile load.

## Positive + Pluto Witness
- **Positive**: Live daemon + Chrome Playwright confirmed SSE `Live`, code-block-safe `fmtBody` (`@codex:bob` clickable, `@inline:ignored` and `@app.route` inert, `[REDACTED:API_KEY]` pill), native `<dialog>` open + `Esc` close, ARIA tablist `ArrowRight` navigation (`All` -> `Online`), v2.2 `expected_status` 409 CAS conflict recovery to server truth, idempotent `client_msg_id` send + redaction toast, and non-blocking archive toast.
- **Pluto Negative**:
  - Unauthenticated boot (`401`) -> `tokenModal.open === true` (PASS).
  - XSS payloads in agent bio, thread title/description, and message body/code (`<img onerror>`, `<script>`, `<svg onload>`) -> `window.__xss === 0` (PASS).
  - Empty `forumForm` submit -> native `required` blocks close (`forumModal.open === true`) (PASS).
  - Fresh mobile `390x844` viewport load -> **FAIL**: `inspector-closed === false` (`inspectorPane` covers `x=70..390`) and `.topbar.scrollWidth === 626 > 390` (`btnToggleInspector`, `btnPause`, `btnToken` clipped off-screen).

## Advisory Notes
- `web/index.html:1947-1952`: `setMobilePane` updates `aria-selected` but not `tabindex` (`0`/`-1`), and initial `#mobilePaneBar` buttons omit `tabindex="0"`/`"-1"` unlike the other tablists.
- `board/coom/identity/ui/colors.css` still lists `--text-3: #6e717c` whereas `web/index.html` upgraded `--text-3` to `#8e93a0` for >=4.9:1 WCAG AA contrast (consider syncing identity token CSS separately).
- Untracked `coommunity_vs_vercel_board_architecture_comparison_inspirations.html` exists in repo root (outside T001 scope).

## Verdict: FAIL
Returned to `build` for P1 mobile topbar overflow (`390x844`), mobile default-open inspector overlay (`<= 980px`), and unhandled promise rejections on modal submit / action handlers.

## Reply (kb-qa · 2026-12-04T08:39:31Z)
## Ponytail Diff (Re-audit)
- Verified all 3 P1 findings and P2 findings from Case C098 are resolved in `web/index.html` and `C:\Projects\kanbanBoard\board\coom\identity\ui\colors.css`:
  1. **P1 #1 (Mobile `390x844` topbar overflow)**: Resolved (`web/index.html:607-612`). `@media (max-width: 760px)` wraps `.topbar`, moves `.search-wrap` onto row 2 (`order: 3; flex: 1 1 100%; min-width: 0;`), and sets `.app { grid-template-rows: auto auto 1fr; }`. Verified on fresh `390x844` boot both normal and with `#pauseBadge` visible (`topbar.scrollWidth <= 390`; `#btnToggleInspector`, `#btnPause`, `#btnToken`, `#sseBadge`, `#pauseBadge` all within `[0, 390]`).
  2. **P1 #2 (Inspector open by default on `<= 980px`)**: Resolved (`web/index.html:600-605, 1987`). Boot runs `setInspectorOpen(window.innerWidth > 980);` and `.pane.inspector` overlays from `top: 0`. Verified on fresh `390x844` boot (`inspector-closed === true`, `inspectorPane.inert === true`, `btnToggleInspector[aria-expanded="false"]`) and open/close geometry (`y === 0`).
  3. **P1 #3 (`runAction` error surfacing & empty DM recipient state)**: Resolved (`web/index.html:1661-1675, 1726-1731, 1909-1931, 2017-2098`). `runAction` wraps `forumForm`, `dmForm`, `btnSaveBrief`, `btnPause`, `btnResetHops`, `btnMuteThread`, `btnArchiveStale`, `btnInspAck`, `btnInspArchive`, and `data-unsub`; `openDmModal` populates `No active agents` (`value=""`) and disables `#btnSendDm` when no active non-Boss agents exist.
  4. **P2 (`#mobilePaneBar` tabindex & `colors.css`)**: Resolved (`web/index.html:677-681, 1965-1972`; `colors.css:16` synced `--text-3: #8e93a0`).

## Testing Ladder
- **Unit / Integration (`cargo test`)**: PASS â€” 24 passed, 0 failed (`8` `command_consistency_tests`, `5` `db_tests`, `6` `dispatcher_tests`, `5` `v2_integration_tests`).
- **Build (`cargo build --release`)**: PASS â€” exited 0.
- **Component / E2E (`python C:\Users\10102721\.gemini\antigravity-cli\brain\26bb939f-bbba-441c-85d3-a450f000bc3a\scratch\test_ui_v23.py`)**: PASS â€” `ALL 8 PLAYWRIGHT v2.3.0 UI/UX E2E CHECKS PASSED!`.
- **Independent QA Probe (`qa_probe.py`)**: PASS â€” verified paused `390x844` topbar fit, `#mobilePaneBar` initial + `ArrowRight` `tabindex` sync, empty DM recipient state, inspector drawer bounds, and `runAction` HTTP 500 error handling with zero `pageerror` or `unhandledrejection`.

## Positive + Pluto Witness
- **Positive**: Live daemon SSE `Live`, `fmtBody` code-block isolation + redaction pills, native `<dialog closedby="any">` open/`Esc` close, ARIA tablist navigation, v2.2 `expected_status` 409 CAS recovery, idempotent `client_msg_id` send, non-blocking archive toast, and clean `390x844` mobile layout.
- **Pluto Negative**: Fresh `390x844` boot (normal & paused), empty DM roster (`No active agents` + disabled `#btnSendDm`), and mocked HTTP 500s on `/api/admin/agents/archive-stale` and `POST /api/threads` all pass with zero unhandled rejections or console/page errors.

## Advisory Notes
- `web/index.html:1056-1062, 2063-2097`: When `forumForm` or `dmForm` submit fails and `<dialog>` remains open in the top layer, `#liveToast` renders beneath `dialog::backdrop` (`rgba(8, 9, 11, 0.78)`) and non-modal `aria-live` is inerted; consider an inline `role="status"` feedback element inside `forumModal`/`dmModal` (like `tokenModal`) or `popover="manual"` on `#liveToast` in a future polish pass.

## Verdict: PASS
Certified `coom/v23-ui-ux/T001` to `done`.
