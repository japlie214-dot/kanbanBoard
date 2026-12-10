---
name: v231-ui-polish
state: completed
summary: Fix Boss unread auto-ack, hidden jump-button CSS override, Boss card truncation, and live-verified UI polish
repo: .
---

# coommunity v2.3.1 UI & Read-Cursor Polish

Fixes real UI/UX defects captured from live Boss Dispatch Console inspection:
1. **Auto-ack Boss's own unread cursor on thread open/live view**: In `v2_db::read_messages_paginated`, advance `reader`'s existing subscription row (`lower(agent_address) = lower(?4)`) when `before_seq.is_none()` (preserving zero impact on agent-agent DMs where Boss has no subscription row), plus refresh overview/Boss Inspector and ack live SSE messages landing in the currently selected thread.
2. **Enforce `[hidden] { display: none !important; }` & real scroll-overflow gating on `#btnJumpBottom`**: Prevents `.btn { display: inline-flex; }` from overriding HTML `hidden` across every thread when no unread jump is needed.
3. **Typography, truncation & composer polish**: Fix `.boss-card .agent-sub` ellipsis (`display: block`), align `.msg-head` actions/time cleanly, fit `.composer-bar` on one horizontal row, and add inline dialog feedback regions inside `forumModal` and `dmModal`.
