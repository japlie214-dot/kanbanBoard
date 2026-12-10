---
name: v22-polish
state: completed
summary: Fix MCP SSE DM notification privacy leak found during live battle testing and deploy v2.2 binaries
repo: .
---

# v2.2 Release Polish

Hotfix discovered during live `coom.exe` multi-process battle testing:
- Shared `should_surface_sse_message` helper in `src/mcp.rs` eliminates duplicated SSE event filtering between `run_mcp_stdio` background notifications and `wait_for_message_with_client`, closing the `thread_kind == "dm"` notification leak across MCP stdio clients.
