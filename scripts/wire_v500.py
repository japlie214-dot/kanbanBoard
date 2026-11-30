#!/usr/bin/env python3
"""scripts/wire_v500.py — Idempotently wires KanbanBoard v5.0.0 on top of live v4.0.2 (commit 3cc1ce1).

Matches exact live `main` anchors:
  1. viewer.py:
     - Serves /assets/v500_identity.css, /assets/v500_identity.js,
       GET /identity/<project> (strict-CSP shell), and GET /api/identity?project=<name>
       using live `self._serve_file`, `self._send`, `self._json(status, data, head)`, `self.server.board`.
     - Bumps version strings 4.0.2 -> 5.0.0.
  2. resources/app/shell.js:
     - Adds `#v42-nav-identity` in the sidebar beside `#v42-nav-docs` and `#v42-identity-top-btn`
       in the topbar beside `#v42-docs-top-btn`, synced in `syncTopbar()`.
     - Bumps sidebar footer `v4.0.2` -> `v5.0.0`.
  3. mcp_server.py:
     - Extends `kanban_project` TOOLS enum & properties with `identity`, `identity_write`,
       `identity_edit`, `identity_delete` (zero new top-level MCP tools).
     - Wires handler dispatch inside `elif name == "kanban_project":`.
     - Bumps `SERVER_VERSION = "5.0.0"`.
  4. kb_doc_runner.py:
     - Injects `kb_identity.build_kb_doc_identity_block(board, project)` into TELL/SHOW prompts.
  5. plugin.json & .claude-plugin/plugin.json:
     - Bumps version to `5.0.0`.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

IDENTITY_SHELL_HTML = (
    '<!DOCTYPE html><html lang="en" data-theme="dark"><head>'
    '<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>'
    '<title>Project Identity — KanbanBoard</title>'
    '<link rel="stylesheet" href="/assets/v500_identity.css"/>'
    '</head><body>'
    '<header class="v5-topbar">'
    '<div class="v5-brand"><a class="v5-mark" href="/" title="Back to Board">K</a>'
    '<div class="v5-crumb">board / <strong id="v5-crumb-proj">project</strong> / identity</div></div>'
    '<nav class="v5-tabs" id="v5-tabs" role="tablist"></nav>'
    '<button type="button" id="v5-btn-theme" class="v5-pill">◐ Dark / Light</button>'
    '</header>'
    '<main class="v5-wrap" id="v5-main"></main>'
    '<div id="v5-toast" class="v5-toast v5-hidden"></div>'
    '<script src="/assets/v500_identity.js" defer></script>'
    '</body></html>'
)


def patch_viewer(src: str) -> str:
    out = src
    out = out.replace('"version": "4.0.2"', '"version": "5.0.0"')
    out = out.replace('server_version = "KanbanViewer/4.0.2"', 'server_version = "KanbanViewer/5.0.0"')
    out = out.replace("Kanban Board Viewer v4.0.2", "Kanban Board Viewer v5.0.0")

    if "import kb_identity" not in out:
        if "import kb_version" in out:
            out = out.replace("import kb_version", "import kb_version\nimport kb_identity", 1)
        else:
            out = "import kb_identity\n" + out

    if 'path == "/assets/v500_identity.css"' not in out:
        anchor = 'if path == "/api/ticket":'
        if anchor in out:
            routes = (
                'if path == "/assets/v500_identity.css":\n'
                '            return self._serve_file(REPO_ROOT / "resources" / "v500_identity.css", "text/css; charset=utf-8", head)\n\n'
                '        if path == "/assets/v500_identity.js":\n'
                '            return self._serve_file(REPO_ROOT / "resources" / "v500_identity.js", "application/javascript; charset=utf-8", head)\n\n'
                '        if path.startswith("/identity/"):\n'
                '            return self._send(200, ' + repr(IDENTITY_SHELL_HTML) + '.encode("utf-8"), "text/html; charset=utf-8", head)\n\n'
                '        if path == "/api/identity":\n'
                '            proj = (qs.get("project") or [""])[0].strip()\n'
                '            try:\n'
                '                return self._json(200, kb_identity.identity_web_payload(self.server.board, proj), head)\n'
                '            except ValueError as e:\n'
                '                return self._json(400, {"ok": False, "error": str(e)}, head)\n\n'
                '        ' + anchor
            )
            out = out.replace(anchor, routes, 1)
    return out


def patch_shell_js(src: str) -> str:
    out = src
    out = out.replace('<span class="v42-hide-mini">v4.0.2</span>', '<span class="v42-hide-mini">v5.0.0</span>')

    # 1. syncTopbar() references
    a1 = 'const navDocs = document.getElementById("v42-nav-docs");'
    if 'const idBtn = document.getElementById("v42-identity-top-btn");' not in out and a1 in out:
        out = out.replace(
            a1,
            a1
            + '\n    const idBtn = document.getElementById("v42-identity-top-btn");'
            + '\n    const navId = document.getElementById("v42-nav-identity");',
            1,
        )

    a2 = 'if (navDocs) navDocs.setAttribute("href", docHref);'
    if 'if (navId) navId.setAttribute("href", idHref);' not in out and a2 in out:
        out = out.replace(
            a2,
            a2
            + '\n    const idHref = docSlug ? `/identity/${encodeURIComponent(docSlug)}` : "#";'
            + '\n    if (navId) navId.setAttribute("href", idHref);',
            1,
        )

    a3 = 'if (docsBtn) docsBtn.classList.add("v42-hidden");'
    if 'if (idBtn) idBtn.classList.add("v42-hidden");' not in out and a3 in out:
        out = out.replace(
            a3,
            a3 + '\n      if (idBtn) idBtn.classList.add("v42-hidden");',
            1,
        )

    a4 = (
        '      if (docsBtn) {\n'
        '        docsBtn.setAttribute("href", docHref);\n'
        '        docsBtn.classList.remove("v42-hidden");\n'
        '      }'
    )
    if 'if (idBtn) {\n        idBtn.setAttribute("href", idHref);' not in out and a4 in out:
        out = out.replace(
            a4,
            a4
            + '\n      if (idBtn) {\n'
            + '        idBtn.setAttribute("href", idHref);\n'
            + '        idBtn.classList.remove("v42-hidden");\n'
            + '      }',
            1,
        )

    # 2. Sidebar nav link beside Docs ↗
    sb_anchor = '<a id="v42-nav-docs" class="v42-nav-btn" href="#" target="_blank" rel="noopener"><span>☰</span><span class="v42-hide-mini">Docs ↗</span></a>'
    if 'id="v42-nav-identity"' not in out and sb_anchor in out:
        out = out.replace(
            sb_anchor,
            sb_anchor
            + '\n        <a id="v42-nav-identity" class="v42-nav-btn" href="#" target="_blank" rel="noopener"><span>◈</span><span class="v42-hide-mini">Identity ↗</span></a>',
            1,
        )

    # 3. Topbar pill button beside Docs ↗
    tb_anchor = '<a id="v42-docs-top-btn" class="v42-pill v42-hidden" href="#" target="_blank" rel="noopener">Docs ↗</a>'
    if 'id="v42-identity-top-btn"' not in out and tb_anchor in out:
        out = out.replace(
            tb_anchor,
            tb_anchor
            + '\n      <a id="v42-identity-top-btn" class="v42-pill v42-hidden" href="#" target="_blank" rel="noopener">Identity ↗</a>',
            1,
        )

    # 4. Prevent opening a blank tab if clicked before projects finish loading
    nav_docs_click = (
        '    sidebar.querySelector("#v42-nav-docs").addEventListener("click", (e) => {\n'
        '      if (e.currentTarget.getAttribute("href") === "#") e.preventDefault();\n'
        '    });'
    )
    if 'id="v42-nav-identity"' in out and 'sidebar.querySelector("#v42-nav-identity").addEventListener' not in out and nav_docs_click in out:
        out = out.replace(
            nav_docs_click,
            nav_docs_click
            + '\n    sidebar.querySelector("#v42-nav-identity").addEventListener("click", (e) => {\n'
            + '      if (e.currentTarget.getAttribute("href") === "#") e.preventDefault();\n'
            + '    });',
            1,
        )

    return out


def patch_mcp_server(src: str) -> str:
    out = src
    out = out.replace('SERVER_VERSION = "4.0.2"', 'SERVER_VERSION = "5.0.0"')

    if "import kb_identity" not in out:
        if "import kb_version" in out:
            out = out.replace("import kb_version", "import kb_version\nimport kb_identity", 1)
        else:
            out = "import kb_identity\n" + out

    # 1. Extend kanban_project TOOLS enum & schema properties
    old_enum = '"enum": ["version_history", "bump_version", "doc_config"],'
    new_enum = '"enum": ["version_history", "bump_version", "doc_config", "identity", "identity_write", "identity_edit", "identity_delete"],'
    if old_enum in out:
        out = out.replace(old_enum, new_enum, 1)

    cfg_prop = '"config": {"type": "object", "description": "Optional Boss config fields to update for action=\'doc_config\'"}'
    if '"edits":' not in out and cfg_prop in out:
        extra_props = (
            cfg_prop + ",\n"
            '                "paths": {"type": "array", "items": {"type": "string"}, "description": "Optional relative paths/globs (e.g. [\'ui/colors.css\', \'ui/components/*\']) for action=\'identity\' or \'identity_delete\'"},\n'
            '                "files": {"type": "array", "items": {"type": "object"}, "description": "Batch of {rel_path, content | source_path} entries for action=\'identity_write\'"},\n'
            '                "rel_path": {"type": "string", "description": "Single relative path under identity/ for identity_write, identity_edit, or identity_delete"},\n'
            '                "content": {"type": "string", "description": "Inline UTF-8 content for single-file identity_write"},\n'
            '                "source_path": {"type": "string", "description": "Local regular UTF-8 file path (<= 256 KB) to upload for single-file identity_write"},\n'
            '                "edits": {"type": "array", "items": {"type": "object"}, "description": "Delta replacements [{old_str, new_str}] for action=\'identity_edit\'"}'
        )
        out = out.replace(cfg_prop, extra_props, 1)

    # 2. Wire dispatch inside kanban_project handler
    old_else = (
        '            else:\n'
        '                send_tool_result(req_id, f"Unknown kanban_project action: {action}. Must be \'version_history\', \'bump_version\', or \'doc_config\'.", is_error=True)'
    )
    if 'elif action == "identity":' not in out and old_else in out:
        dispatch = (
            '            elif action == "identity":\n'
            '                if not proj:\n'
            '                    send_tool_result(req_id, "Error: \'project\' is required for action=\'identity\'.", is_error=True)\n'
            '                    return\n'
            '                res = kb_identity.identity_read(board, proj, paths=args.get("paths"))\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            elif action == "identity_write":\n'
            '                if not proj:\n'
            '                    send_tool_result(req_id, "Error: \'project\' is required for action=\'identity_write\'.", is_error=True)\n'
            '                    return\n'
            '                res = kb_identity.identity_write(\n'
            '                    board, proj,\n'
            '                    files=args.get("files"),\n'
            '                    rel_path=args.get("rel_path"),\n'
            '                    content=args.get("content"),\n'
            '                    source_path=args.get("source_path"),\n'
            '                )\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            elif action == "identity_edit":\n'
            '                if not proj:\n'
            '                    send_tool_result(req_id, "Error: \'project\' is required for action=\'identity_edit\'.", is_error=True)\n'
            '                    return\n'
            '                res = kb_identity.identity_edit(\n'
            '                    board, proj, str(args.get("rel_path") or ""), args.get("edits") or []\n'
            '                )\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            elif action == "identity_delete":\n'
            '                if not proj:\n'
            '                    send_tool_result(req_id, "Error: \'project\' is required for action=\'identity_delete\'.", is_error=True)\n'
            '                    return\n'
            '                res = kb_identity.identity_delete(\n'
            '                    board, proj, rel_path=args.get("rel_path"), paths=args.get("paths")\n'
            '                )\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            else:\n'
            '                send_tool_result(req_id, f"Unknown kanban_project action: {action}. Must be \'version_history\', \'bump_version\', \'doc_config\', \'identity\', \'identity_write\', \'identity_edit\', or \'identity_delete\'.", is_error=True)'
        )
        out = out.replace(old_else, dispatch, 1)

    return out


def patch_kb_doc_runner(src: str) -> str:
    out = src
    if "import kb_identity" not in out:
        if "import kb_version" in out:
            out = out.replace("import kb_version", "import kb_version\nimport kb_identity", 1)
        else:
            out = "import kb_identity\n" + out

    marker = "# [v5.0.0] inject optional project SOUL + VOICE identity context"
    if marker not in out and "def build_tell_prompt(" in out:
        pattern = re.compile(r"(def build_tell_prompt\([^\)]*\)[^\n]*:\n)", re.M)
        m = pattern.search(out)
        if m:
            helper = (
                "\ndef _append_identity_context(board: Path, project: str, prompt: str) -> str:\n"
                f"    {marker}\n"
                "    block = kb_identity.build_kb_doc_identity_block(board, project)\n"
                "    return f\"{prompt}\\n\\n{block}\" if block else prompt\n\n"
            )
            out = out[: m.start()] + helper + out[m.start() :]

    if "return _append_identity_context(board, project," not in out:
        old_ctx_ret = '        f"CONTEXT_BUNDLE:\\n{json.dumps(bundle, indent=2, ensure_ascii=False)}\\n"\n    )'
        new_ctx_ret = (
            '        f"CONTEXT_BUNDLE:\\n{json.dumps(bundle, indent=2, ensure_ascii=False)}\\n"\n'
            '    )'
        )
        # Wrap both build_tell_prompt and build_show_prompt return expressions cleanly
        for fn_hdr in (
            '    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "tell")\n    header = f"{guide}\\n\\n---\\n\\n" if guide else ""\n    return (\n',
            '    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "show")\n    header = f"{guide}\\n\\n---\\n\\n" if guide else ""\n    return (\n',
        ):
            if fn_hdr in out:
                wrapped_hdr = fn_hdr.replace("    return (\n", "    return _append_identity_context(\n        board,\n        project,\n")
                out = out.replace(fn_hdr, wrapped_hdr, 1)
                idx = out.find(wrapped_hdr)
                if idx != -1:
                    end_idx = out.find(old_ctx_ret, idx)
                    if end_idx != -1:
                        out = out[:end_idx] + new_ctx_ret.rstrip(")") + '    ,\n    )' + out[end_idx + len(old_ctx_ret):]
    return out


def patch_plugin_json(src: str) -> str:
    try:
        data = json.loads(src)
    except json.JSONDecodeError:
        return src
    if isinstance(data, dict) and "version" in data:
        data["version"] = "5.0.0"
        return json.dumps(data, indent=2) + "\n"
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire KanbanBoard v5.0.0 idempotently onto v4.0.2 (3cc1ce1).")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    targets = [
        (ROOT / "viewer.py", patch_viewer),
        (ROOT / "resources" / "app" / "shell.js", patch_shell_js),
        (ROOT / "mcp_server.py", patch_mcp_server),
        (ROOT / "kb_doc_runner.py", patch_kb_doc_runner),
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
                tofile=str(path.relative_to(ROOT)) + " (v5.0.0)",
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
