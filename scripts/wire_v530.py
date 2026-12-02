#!/usr/bin/env python3
"""scripts/wire_v530.py — Idempotently wires KanbanBoard v5.3.0 on top of live v5.2.0 (`fcde0d3`).

Changes applied:
  1. kb_doc_store.py:
     - Adds `target: str = "tell"` (`"tell" | "show"`) to `add_feedback` and `list_feedback`
       (legacy untargeted feedback defaults to `"tell"`).
     - Merges newly shipped `source_tickets` with existing `meta["source_tickets"]` in `upsert_section`.
  2. kb_doc_runner.py & kb_doc_v401.py:
     - `build_tell_prompt` feeds only open `target="tell"` feedback.
     - `build_show_context_v401` feeds only open `target="show"` feedback.
  3. viewer.py:
     - Serves `/doc_shared/v530_doc.css` and `/doc_shared/v530_doc_enhancer.js` (alongside `/doc-shared/*`).
     - Forwards `target` on `POST /api/doc/feedback`.
     - Documents `Cache-Control: no-store` via bust query on `GET /api/doc/show.js`.
     - Bumps version strings `5.2.0 -> 5.3.0`.
  4. doc_shared/starter-template.html:
     - Links `/doc-shared/v530_doc.css` and `/doc-shared/v530_doc_enhancer.js`.
  5. mcp_server.py, resources/app/shell.js, plugin.json, .claude-plugin/plugin.json:
     - Bumps version `5.2.0 -> 5.3.0`.
"""
from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def patch_kb_doc_store(src: str) -> str:
    out = src
    old_st = 'meta["source_tickets"] = list(dict.fromkeys(str(t) for t in source_tickets))'
    new_st = 'meta["source_tickets"] = list(dict.fromkeys(list(meta.get("source_tickets") or []) + [str(t) for t in source_tickets]))'
    if old_st in out:
        out = out.replace(old_st, new_st, 1)

    old_lf = 'def list_feedback(board: Path, project: str, status: Optional[str] = None) -> list[dict[str, Any]]:'
    new_lf = 'def list_feedback(board: Path, project: str, status: Optional[str] = None, target: Optional[str] = None) -> list[dict[str, Any]]:'
    if old_lf in out:
        out = out.replace(old_lf, new_lf, 1)

    if 'if target:' not in out and 'if t_norm ' not in out and 'def list_feedback(' in out:
        idx = out.find("def list_feedback(")
        ret_idx = out.find("    return ", idx)
        if ret_idx != -1:
            line_end = out.find("\n", ret_idx)
            var = out[ret_idx:line_end].replace("    return ", "").strip()
            filt = (
                "    if target:\n"
                "        t_norm = str(target).strip().lower()\n"
                f"        {var} = [it for it in {var} if str(it.get('target') or 'tell').lower() == t_norm]\n"
            )
            out = out[:ret_idx] + filt + out[ret_idx:]

    if 'def add_feedback(' in out and 'target: str = "tell"' not in out:
        out = out.replace(
            'author: str = "Boss",',
            'author: str = "Boss",\n    target: str = "tell",',
            1,
        )
    if '"target":' not in out and '"status": "open",' in out:
        out = out.replace(
            '"status": "open",',
            '"status": "open",\n        "target": (str(target or "tell").strip().lower() if str(target or "tell").strip().lower() in ("tell", "show") else "tell"),',
            1,
        )
    return out


def patch_kb_doc_runner(src: str) -> str:
    out = src
    out = out.replace(
        'open_fb = kb_doc_store.list_feedback(board, project, status="open")',
        'open_fb = kb_doc_store.list_feedback(board, project, status="open", target="tell")',
        1,
    )
    out = out.replace(
        'for fb in kb_doc_store.list_feedback(board, project, status="open")',
        'for fb in kb_doc_store.list_feedback(board, project, status="open", target="show")',
        1,
    )
    return out


def patch_kb_doc_v401(src: str) -> str:
    return src.replace(
        'for fb in kb_doc_store.list_feedback(board, project, status="open")',
        'for fb in kb_doc_store.list_feedback(board, project, status="open", target="show")',
        1,
    )


def patch_viewer(src: str) -> str:
    out = src
    out = out.replace('"version": "5.2.0"', '"version": "5.3.0"')
    out = out.replace('server_version = "KanbanViewer/5.2.0"', 'server_version = "KanbanViewer/5.3.0"')
    out = out.replace("Kanban Board Viewer v5.2.0", "Kanban Board Viewer v5.3.0")

    get_anchor = 'if path == "/api/identity":'
    if 'path == "/doc_shared/v530_doc.css"' not in out and get_anchor in out:
        routes = (
            'if path == "/doc_shared/v530_doc.css":\n'
            '            return self._serve_file(REPO_ROOT / "doc_shared" / "v530_doc.css", "text/css; charset=utf-8", head)\n\n'
            '        if path == "/doc_shared/v530_doc_enhancer.js":\n'
            '            return self._serve_file(REPO_ROOT / "doc_shared" / "v530_doc_enhancer.js", "application/javascript; charset=utf-8", head)\n\n'
            '        ' + get_anchor
        )
        out = out.replace(get_anchor, routes, 1)

    fb_anchor = 'author=str(payload.get("author") or "Boss"),'
    if fb_anchor in out and 'target=str(payload.get("target")' not in out:
        out = out.replace(
            fb_anchor,
            fb_anchor + '\n                        target=str(payload.get("target") or "tell"),',
            1,
        )

    if 'path == "/api/doc/show.js"' in out and "Cache-Control: no-store" not in out:
        idx = out.find('path == "/api/doc/show.js"')
        send_idx = out.find("self._send(200,", idx)
        if send_idx != -1 and send_idx - idx < 600:
            out = out[:send_idx] + "# [v5.3.0] Cache-Control: no-store via bust query\n                " + out[send_idx:]
    return out


def patch_starter_template(src: str) -> str:
    out = src
    if "v530_doc.css" not in out and "</head>" in out:
        out = out.replace(
            "</head>",
            '  <link rel="stylesheet" href="/doc-shared/v530_doc.css" />\n</head>',
            1,
        )
    if "v530_doc_enhancer.js" not in out and "</body>" in out:
        out = out.replace(
            "</body>",
            '  <script src="/doc-shared/v530_doc_enhancer.js" defer></script>\n</body>',
            1,
        )
    return out


def patch_version_bump(src: str) -> str:
    out = src
    out = out.replace('SERVER_VERSION = "5.2.0"', 'SERVER_VERSION = "5.3.0"')
    out = out.replace('<span class="v42-hide-mini">v5.2.0</span>', '<span class="v42-hide-mini">v5.3.0</span>')
    return out


def patch_plugin_json(src: str) -> str:
    try:
        data = json.loads(src)
    except json.JSONDecodeError:
        return src
    if isinstance(data, dict) and data.get("version") in ("5.0.0", "5.1.0", "5.2.0", "5.2.1"):
        data["version"] = "5.3.0"
        return json.dumps(data, indent=2) + "\n"
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire KanbanBoard v5.3.0 idempotently onto v5.2.0.")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    targets = [
        (ROOT / "kb_doc_store.py", patch_kb_doc_store),
        (ROOT / "kb_doc_runner.py", patch_kb_doc_runner),
        (ROOT / "kb_doc_v401.py", patch_kb_doc_v401),
        (ROOT / "viewer.py", patch_viewer),
        (ROOT / "doc_shared" / "starter-template.html", patch_starter_template),
        (ROOT / "mcp_server.py", patch_version_bump),
        (ROOT / "resources" / "app" / "shell.js", patch_version_bump),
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
                tofile=str(path.relative_to(ROOT)) + " (v5.3.0)",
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
