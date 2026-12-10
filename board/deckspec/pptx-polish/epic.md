---
name: pptx-polish
state: active
summary: deckspec bundles ppt-mcp and polishes any .pptx in live PowerPoint from real slide renders
repo: .
---

# pptx-polish (V0.2.0)

- `.mcp.json` at plugin root: `uvx ppt-mcp@<exact>` with PPT_TOOL_MODE=catalog, PPT_AUTO_DISMISS_DIALOG=false, PPT_FOLLOW_EDITS=off.
- `polish-pptx` skill (model-invoked), `slide-critic` agent (read-only), `doctor` skill (user-invoked).
- Backup before first edit; undo entry per batch; never reword action titles without asking.
- Works on Windows 11 + macOS with PowerPoint and uv. uv not yet installed on dev box.
