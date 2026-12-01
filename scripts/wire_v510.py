#!/usr/bin/env python3
"""scripts/wire_v510.py — Idempotently wires KanbanBoard v5.1.0 (First-Class Epics) on top of live v5.0.0 (99d2ecf).

Changes applied:
  1. kb.py:
     - `api_create` accepts optional `epic_summary` and `epic_body`, calling `kb_epic.ensure_epic_ready_for_write(...)`
       before initializing/writing tickets (blocks completed epics; requires concrete outcome on brand-new epics;
       zero banned slugs; zero bloat nudges).
  2. kb_crud.py:
     - `api_rehome` calls `kb_epic.ensure_rehome_epic_allowed(...)` to block rehoming into completed epics
       and guarantee `epic.md` exists in the destination epic.
  3. viewer.py:
     - Serves `/assets/v510_epics.css`, `GET /api/epics?project=<slug>`, and CSRF-protected `POST /api/epic/state`.
     - Bumps version strings `5.0.0 -> 5.1.0`.
  4. resources/board.html:
     - Loads `/assets/v510_epics.css` and `/assets/app/epics_drawer.js`.
  5. resources/app/shell.js:
     - Adds `#v42-epics-top-btn` (`Epics ▾`) in `#v42-board-topbar` synced in `syncTopbar()`, and bumps footer to `v5.1.0`.
  6. mcp_server.py:
     - Extends `kanban_project` enum & dispatch with `epic_list`, `epic_complete`, `epic_reopen` (+ `epic` property).
     - Forwards `epic_summary` & `epic_body` in `kanban_ticket(action="create")` + enriches `kanban_doc` description.
     - Bumps `SERVER_VERSION = "5.1.0"`.
  7. skills/kanban/SKILL.md:
     - Adds concise, positive-framed `# Epics` authoring guidance (`writing-for-agents` compliant).
  8. plugin.json & .claude-plugin/plugin.json:
     - Bumps version `5.0.0 -> 5.1.0`.
"""
from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _insert_import_kb_epic(out: str) -> str:
    if "import kb_epic" in out:
        return out
    if "from __future__ import annotations\n" in out:
        return out.replace(
            "from __future__ import annotations\n",
            "from __future__ import annotations\n\nimport kb_epic\n",
            1,
        )
    if "import kb_version" in out:
        return out.replace("import kb_version", "import kb_version\nimport kb_epic", 1)
    return "import kb_epic\n" + out


def patch_kb(src: str) -> str:
    out = _insert_import_kb_epic(src)

    old_sig = 'def api_create(ref: str, title: str, board: Path, pattern: str = "agile", plan: Optional[str] = None) -> dict:'
    new_sig = (
        'def api_create(ref: str, title: str, board: Path, pattern: str = "agile", '
        'plan: Optional[str] = None, epic_summary: Optional[str] = None, epic_body: Optional[str] = None) -> dict:'
    )
    if old_sig in out:
        out = out.replace(old_sig, new_sig, 1)

    old_init = (
        '    proj_md = board / project / "project.md"\n'
        '    epic_md = board / project / epic / "epic.md"\n'
        '    if not proj_md.exists() or not epic_md.exists():\n'
        '        api_init(project, epic, board)'
    )
    new_init = (
        '    proj_md = board / project / "project.md"\n'
        '    if not proj_md.exists():\n'
        '        api_init(project, None, board)\n'
        '    kb_epic.ensure_epic_ready_for_write(board, project, epic, epic_summary=epic_summary, epic_body=epic_body)'
    )
    if "kb_epic.ensure_epic_ready_for_write" not in out and old_init in out:
        out = out.replace(old_init, new_init, 1)
    return out


def patch_kb_crud(src: str) -> str:
    out = _insert_import_kb_epic(src)

    anchor = "    dst_dir = board / target_proj / target_epic\n    dst_dir.mkdir(parents=True, exist_ok=True)"
    if "kb_epic.ensure_rehome_epic_allowed" not in out and anchor in out:
        out = out.replace(
            anchor,
            "    kb_epic.ensure_rehome_epic_allowed(board, target_proj, target_epic)\n" + anchor,
            1,
        )
    return out


def patch_viewer(src: str) -> str:
    out = src
    out = out.replace('"version": "5.0.0"', '"version": "5.1.0"')
    out = out.replace('server_version = "KanbanViewer/5.0.0"', 'server_version = "KanbanViewer/5.1.0"')
    out = out.replace("Kanban Board Viewer v5.0.0", "Kanban Board Viewer v5.1.0")

    if "import kb_epic" not in out:
        if "import kb_identity" in out:
            out = out.replace("import kb_identity", "import kb_identity\nimport kb_epic", 1)
        else:
            out = "import kb_epic\n" + out

    # GET /assets/v510_epics.css & GET /api/epics
    get_anchor = 'if path == "/api/identity":'
    if 'path == "/api/epics"' not in out and get_anchor in out:
        routes = (
            'if path == "/assets/v510_epics.css":\n'
            '            return self._serve_file(REPO_ROOT / "resources" / "v510_epics.css", "text/css; charset=utf-8", head)\n\n'
            '        if path == "/api/epics":\n'
            '            proj = (qs.get("project") or [""])[0].strip()\n'
            '            try:\n'
            '                return self._json(200, kb_epic.list_epics(self.server.board, proj), head)\n'
            '            except ValueError as e:\n'
            '                return self._json(400, {"ok": False, "error": str(e)}, head)\n\n'
            '        ' + get_anchor
        )
        out = out.replace(get_anchor, routes, 1)

    # POST /api/epic/state (CSRF-protected, right beside POST /api/case/reply)
    whitelist_anchor = '"/api/case/reply"):'
    if '"/api/epic/state"' not in out and whitelist_anchor in out:
        out = out.replace(whitelist_anchor, '"/api/case/reply", "/api/epic/state"):', 1)

    post_anchor = 'if path == "/api/case/reply":'
    if 'path == "/api/epic/state"' not in out and post_anchor in out:
        idx = out.index(post_anchor)
        line_start = out.rfind("\n", 0, idx) + 1
        indent = out[line_start:idx]
        post_route = (
            f'{indent}if path == "/api/epic/state":\n'
            f'{indent}    proj = str(payload.get("project") or "").strip()\n'
            f'{indent}    ep = str(payload.get("epic") or "").strip()\n'
            f'{indent}    st = str(payload.get("state") or "").strip()\n'
            f'{indent}    try:\n'
            f'{indent}        res = kb_epic.set_epic_state(self.server.board, proj, ep, st)\n'
            f'{indent}        self.server.cache.invalidate()\n'
            f'{indent}        return self._json(200, res, False)\n'
            f'{indent}    except (ValueError, FileNotFoundError) as e:\n'
            f'{indent}        return self._json(400, {{"ok": False, "error": str(e)}}, False)\n\n'
        )
        out = out[:line_start] + post_route + out[line_start:]

    return out


def patch_board_html(src: str) -> str:
    out = src
    css_anchor = '<link rel="stylesheet" href="/assets/v402_app.css">'
    if "/assets/v510_epics.css" not in out:
        if css_anchor in out:
            out = out.replace(
                css_anchor,
                css_anchor + '\n  <link rel="stylesheet" href="/assets/v510_epics.css">',
                1,
            )
        elif '<link rel="stylesheet" href="/assets/v402_app.css" />' in out:
            out = out.replace(
                '<link rel="stylesheet" href="/assets/v402_app.css" />',
                '<link rel="stylesheet" href="/assets/v402_app.css" />\n  <link rel="stylesheet" href="/assets/v510_epics.css" />',
                1,
            )

    js_anchor = '<script defer src="/assets/app/versions_drawer.js"></script>'
    if "/assets/app/epics_drawer.js" not in out:
        if js_anchor in out:
            out = out.replace(
                js_anchor,
                js_anchor + '\n  <script defer src="/assets/app/epics_drawer.js"></script>',
                1,
            )
        elif '<script src="/assets/app/versions_drawer.js" defer></script>' in out:
            out = out.replace(
                '<script src="/assets/app/versions_drawer.js" defer></script>',
                '<script src="/assets/app/versions_drawer.js" defer></script>\n  <script src="/assets/app/epics_drawer.js" defer></script>',
                1,
            )
    return out


def patch_shell_js(src: str) -> str:
    out = src
    out = out.replace('<span class="v42-hide-mini">v5.0.0</span>', '<span class="v42-hide-mini">v5.1.0</span>')

    a1 = 'const verBtn = document.getElementById("v42-topbar-ver");'
    if 'const epicsBtn = document.getElementById("v42-epics-top-btn");' not in out and a1 in out:
        out = out.replace(a1, a1 + '\n    const epicsBtn = document.getElementById("v42-epics-top-btn");', 1)

    a2 = 'if (verBtn) verBtn.classList.add("v42-hidden");'
    if 'if (epicsBtn) epicsBtn.classList.add("v42-hidden");' not in out and a2 in out:
        out = out.replace(a2, a2 + '\n      if (epicsBtn) epicsBtn.classList.add("v42-hidden");', 1)

    a3_block = 'verBtn.classList.remove("v42-hidden");\n      }'
    a3 = 'verBtn.classList.remove("v42-hidden");'
    if 'if (epicsBtn) epicsBtn.classList.remove("v42-hidden");' not in out:
        if a3_block in out:
            out = out.replace(a3_block, a3_block + '\n      if (epicsBtn) epicsBtn.classList.remove("v42-hidden");', 1)
        elif a3 in out:
            out = out.replace(a3, a3 + '\n        if (epicsBtn) epicsBtn.classList.remove("v42-hidden");', 1)

    tb_anchor = '<button type="button" id="v42-topbar-ver" class="v42-ver-trigger v42-hidden"></button>'
    if 'id="v42-epics-top-btn"' not in out and tb_anchor in out:
        out = out.replace(
            tb_anchor,
            tb_anchor + '\n      <button type="button" id="v42-epics-top-btn" class="v42-pill v42-hidden">Epics ▾</button>',
            1,
        )
    return out


def patch_mcp_server(src: str) -> str:
    out = src
    out = out.replace('SERVER_VERSION = "5.0.0"', 'SERVER_VERSION = "5.1.0"')

    if "import kb_epic" not in out:
        if "import kb_identity" in out:
            out = out.replace("import kb_identity", "import kb_identity\nimport kb_epic", 1)
        else:
            out = "import kb_epic\n" + out

    # 1. Extend kanban_project enum & add epic property
    old_enum = '"enum": ["version_history", "bump_version", "doc_config", "identity", "identity_write", "identity_edit", "identity_delete"],'
    new_enum = '"enum": ["version_history", "bump_version", "doc_config", "identity", "identity_write", "identity_edit", "identity_delete", "epic_list", "epic_complete", "epic_reopen"],'
    if old_enum in out:
        out = out.replace(old_enum, new_enum, 1)

    proj_prop_anchor = (
        '"project": {"type": "string", "description": "Project slug"},\n'
        '                "version": {"type": "string",'
    )
    epic_prop_line = '"epic": {"type": "string", "description": "Epic slug for action=\'epic_complete\' or \'epic_reopen\'"},'
    if epic_prop_line not in out and proj_prop_anchor in out:
        out = out.replace(
            proj_prop_anchor,
            '"project": {"type": "string", "description": "Project slug"},\n'
            f'                {epic_prop_line}\n'
            '                "version": {"type": "string",',
            1,
        )

    # 2. Wire kanban_project epic_list / epic_complete / epic_reopen dispatch
    old_id_del = 'elif action == "identity_delete":'
    if 'elif action == "epic_list":' not in out and old_id_del in out:
        epic_dispatch = (
            'elif action == "epic_list":\n'
            '                if not proj:\n'
            '                    send_tool_result(req_id, "Error: \'project\' is required for action=\'epic_list\'.", is_error=True)\n'
            '                    return\n'
            '                res = kb_epic.list_epics(board, proj)\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            elif action in ("epic_complete", "epic_reopen"):\n'
            '                ep = str(args.get("epic") or "").strip()\n'
            '                if not proj or not ep:\n'
            '                    send_tool_result(req_id, f"Error: \'project\' and \'epic\' are required for action={action!r}.", is_error=True)\n'
            '                    return\n'
            '                target_state = "completed" if action == "epic_complete" else "active"\n'
            '                res = kb_epic.set_epic_state(board, proj, ep, target_state)\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            ' + old_id_del
        )
        out = out.replace(old_id_del, epic_dispatch, 1)

    # 3. Declare epic_summary/epic_body on kanban_ticket schema and forward in action="create"
    ticket_epic_prop = '"epic": {"type": "string", "description": "Epic slug (when creating without explicit ref)"},'
    if '"epic_summary":' not in out and ticket_epic_prop in out:
        out = out.replace(
            ticket_epic_prop,
            ticket_epic_prop
            + '\n                "epic_summary": {"type": "string", "description": "Concrete 1-line epic outcome (>= 12 chars) when creating a ticket in a brand-new epic"},'
            + '\n                "epic_body": {"type": "string", "description": "Optional markdown body/contracts written to new epic.md"},',
            1,
        )

    old_create = "kb.api_create(ref, title, board, pattern=pattern, plan=plan_custom)"
    new_create = (
        'kb.api_create(ref, title, board, pattern=pattern, plan=plan_custom, '
        'epic_summary=args.get("epic_summary"), epic_body=args.get("epic_body"))'
    )
    if old_create in out:
        out = out.replace(old_create, new_create, 1)

    # 4. Enrich kanban_doc description with epic.md authoring cue
    old_doc_desc = "Read, write, or list project/epic architectural documentation and charters."
    new_doc_desc = (
        "Read, write, or list project/epic architectural documentation and charters. "
        "Keep epic.md updated with the epic's outcome, shared contracts, and scope boundaries."
    )
    if new_doc_desc not in out and old_doc_desc in out:
        out = out.replace(old_doc_desc, new_doc_desc, 1)

    return out


def patch_kanban_skill(src: str) -> str:
    if "# Epics" in src:
        return src
    addition = (
        "\n\n# Epics (`project > epic > ticket`)\n"
        "- **One feature = one epic:** Name each epic after the concrete feature or initiative it delivers; use a short-lived release-polish epic (e.g., `v510-polish`) for stray 1-off hotfixes.\n"
        "- **Define the outcome on creation:** Pass a concrete 1-line `epic_summary` (and optional `epic_body` for shared contracts) inline on the first `kanban_ticket(action=\"create\")` call, and keep `epic.md` current via `kanban_doc`.\n"
        "- **Close when shipped:** Once every ticket in an epic reaches `done`, close it via `kanban_project(action=\"epic_complete\", project, epic)` so completed epics stay crisp records instead of attracting unrelated tickets.\n"
    )
    return src.rstrip() + addition


def patch_plugin_json(src: str) -> str:
    try:
        data = json.loads(src)
    except json.JSONDecodeError:
        return src
    if isinstance(data, dict) and "version" in data:
        data["version"] = "5.1.0"
        return json.dumps(data, indent=2) + "\n"
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire KanbanBoard v5.1.0 idempotently onto v5.0.0 (99d2ecf).")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    targets = [
        (ROOT / "kb.py", patch_kb),
        (ROOT / "kb_crud.py", patch_kb_crud),
        (ROOT / "viewer.py", patch_viewer),
        (ROOT / "resources" / "board.html", patch_board_html),
        (ROOT / "resources" / "app" / "shell.js", patch_shell_js),
        (ROOT / "mcp_server.py", patch_mcp_server),
        (ROOT / "skills" / "kanban" / "SKILL.md", patch_kanban_skill),
        (ROOT / "plugin.json", patch_plugin_json),
        (ROOT / ".claude-plugin" / "plugin.json", patch_plugin_json),
    ]

    dirty = False
    for path, fn in targets:
        if not path.is_file():
            continue
        before = path.read_text(encoding="utf-8")
        after = fn(before)
        if before == after:
            print(f"[ok]    {path.relative_to(ROOT)} (already up to date)")
            continue
        dirty = True
        if args.dry_run or args.check:
            diff = "".join(difflib.unified_diff(
                before.splitlines(keepends=True),
                after.splitlines(keepends=True),
                fromfile=str(path.relative_to(ROOT)),
                tofile=str(path.relative_to(ROOT)) + " (v5.1.0)",
            ))
            print(diff[:1400])
        else:
            path.write_text(after, encoding="utf-8")
            print(f"[wired] {path.relative_to(ROOT)}")

    if args.check and dirty:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
