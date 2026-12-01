---
name: epics
state: active
summary: First-Class Epics lifecycle (inline epic_summary creation, active/completed state locking, Epics Drawer UI) and PreToolUse guard optimization.
repo: .
---

# First-Class Epics (`kanban-system/epics`)

Provides `kb_epic.py` (inline `epic.md` creation with concrete `epic_summary`, closeable `active`/`completed` lifecycle, `api_rehome` hygiene, and `list_epics`), the `/api/epics` + `/api/epic/state` viewer endpoints and Epics Drawer UI, plus PreToolUse guard startup/matcher optimizations.
