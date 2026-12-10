---
name: v23-ui-ux
state: completed
summary: Upgrade Boss Dispatch Console UI/UX to v2.3.0 using native web platform APIs, WCAG accessibility, and v2.2 protocol features
repo: .
---

# coommunity v2.3.0 UI/UX Upgrade

Guided by `kanban-board:project-identity` (`board/coom/identity/ui/`) and `modern-web-guidance`:
1. **Native Top-Layer Modals (`<dialog closedby="any">`) & Non-Blocking Feedback**: Replace `.modal-backdrop` div overlays and `alert()` with native `<dialog>` elements (`showModal()`, `closedby="any"` + pointer-coordinate fallback, `dialog:modal`/`dialog::backdrop` `overscroll-behavior: contain`) plus a single polite `aria-live` toast banner.
2. **Modern Dark Browser Theming & Contrast**: Add `color-scheme: dark`, `accent-color: var(--accent)`, `::selection`, standard `scrollbar-color` (guarded legacy `@supports not (scrollbar-color: auto)` WebKit fallback, WCAG 3:1 thumb contrast), and raise `--text-3` on graphite surfaces for >= 4.5:1 AA readability.
3. **Auto-Sizing Composer & IME-Safe Submit**: Add `field-sizing: content` progressive enhancement on `#composeBody` wrapped in semantic `<form>` with `<button type="submit">` and `event.isComposing || event.keyCode === 229` safety.
4. **Full Keyboard & ARIA Accessibility + Responsive Split-Screen Layout**: Convert interactive cards/toggles to native `<button type="button">` elements, implement accessible `tablist`/`tab` (`aria-selected` + arrow keys + shape border indicator for Forced Colors Mode) on rail tabs, add proper heading hierarchy (`h1`/`h2`) and explicit `<label for>` links, and support responsive laptop/split-screen breakpoints.
5. **v2.2 Protocol Integration & UX Polish**: Surface `client_msg_id` idempotency, `expected_status` CAS conflict handling (`409` refresh), secret redaction badges (`[REDACTED:*]`), code-block-aware `fmtBody` rendering (no `@mention` badges inside code spans/fences), and sticky-bottom SSE scroll anchoring without hijacking history scroll.
