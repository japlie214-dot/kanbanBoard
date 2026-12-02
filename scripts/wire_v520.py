#!/usr/bin/env python3
"""scripts/wire_v520.py — Idempotently wires KanbanBoard v5.2.0 on top of live v5.1.0 (`bb62cdc`).

Changes applied:
  1. kb_cases.py:
     - Fixes C999 -> C1000 lexicographical sort bug in `api_case_list` (sorts by integer ID).
     - Fixes `_find_case_file` prefix-glob collision (`C100` vs `C1000-*.md`) using exact `-` delimiter in active and `_archive` dirs.
  2. kb_doc_export.py:
     - Renames cover kicker `Technical Reference Documentation (TELL Export)` -> `DOCUMENTATION`.
     - Replaces predefined KanbanBoard subtitle with `Technical specification and architecture reference — Release <strong>{ver}</strong>.`.
     - Removes `Source tickets: ...` from exported PDF `.doc-meta-strip`.
  3. resources/app/shell.js & resources/board.html:
     - Replaces plain `KB` brand box with `<img src="/assets/logo.svg" ... />` in main sidebar.
     - Loads `/assets/v520_logs.css` and ensures `/favicon.svg` is linked in `board.html`.
     - Bumps sidebar footer `v5.1.0 -> v5.2.0`.
  4. viewer.py:
     - Serves `/assets/v520_logs.css`, `/assets/logo.svg`, `/favicon.svg`, `GET /api/logs`, and SSE `GET /api/logs/stream`.
     - Bumps version strings `5.1.0 -> 5.2.0`.
  5. mcp_server.py & kb_identity_hook.py:
     - Wires `kb_logs` into `kanban_board(view="logs")` (enum + dispatch) and hook invocations; bumps `SERVER_VERSION = "5.2.0"`.
  6. plugin.json & .claude-plugin/plugin.json:
     - Bumps version `5.1.0 -> 5.2.0`.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def patch_kb_cases(src: str) -> str:
    out = src
    if "def _case_num_key(" not in out:
        helper = (
            "\ndef _case_num_key(path: Path) -> int:\n"
            '    m = re.match(r"^C(\\d+)", path.stem)\n'
            "    return int(m.group(1)) if m else 0\n\n"
        )
        anchor = "def _next_case_id("
        if anchor in out:
            out = out.replace(anchor, helper + anchor, 1)

    out = out.replace(
        'sorted(cdir.glob("C*.md"), reverse=True)',
        'sorted(cdir.glob("C*.md"), key=_case_num_key, reverse=True)',
    )
    out = out.replace(
        'sorted(cdir.glob(f"{cid}*.md"))',
        'sorted(list(cdir.glob(f"{cid}-*.md")) + ([cdir / f"{cid}.md"] if (cdir / f"{cid}.md").is_file() else []))',
    )
    out = out.replace(
        'sorted(arch.glob(f"*/{cid}*.md"))',
        'sorted(list(arch.glob(f"*/{cid}-*.md")) + list(arch.glob(f"*/{cid}.md")))',
    )
    return out


def patch_kb_doc_export(src: str) -> str:
    out = src
    out = out.replace(
        "Technical Reference Documentation (TELL Export)",
        "DOCUMENTATION",
    )
    out = out.replace(
        "TECHNICAL REFERENCE DOCUMENTATION (TELL EXPORT)",
        "DOCUMENTATION",
    )
    out = out.replace(
        "Formal engineering specification generated from KanbanBoard living documentation at release <strong>{_esc(ver)}</strong>.",
        "Technical specification and architecture reference — Release <strong>{_esc(ver)}</strong>.",
    )
    out = out.replace(
        '&nbsp;·&nbsp; Source tickets: {_esc(tickets)}',
        '',
    )
    out = re.sub(
        r'\s*&nbsp;·&nbsp;\s*Source tickets:\s*\{[^}]+\}',
        '',
        out,
    )
    return out


def patch_shell_js(src: str) -> str:
    out = src
    out = out.replace('<span class="v42-hide-mini">v5.1.0</span>', '<span class="v42-hide-mini">v5.2.0</span>')
    out = out.replace(
        '<div class="v42-brand-mark v42-hide-mini">KB</div>',
        '<img src="/assets/logo.svg" alt="KanbanBoard" class="v52-brand-logo" width="28" height="28" />',
    )
    return out


def patch_board_html(src: str) -> str:
    out = src
    if "/assets/v520_logs.css" not in out:
        for anchor in (
            '<link rel="stylesheet" href="/assets/v510_epics.css" />',
            '<link rel="stylesheet" href="/assets/v510_epics.css">',
            '<link rel="stylesheet" href="/assets/v402_app.css" />',
            '<link rel="stylesheet" href="/assets/v402_app.css">',
        ):
            if anchor in out:
                out = out.replace(
                    anchor,
                    anchor + '\n  <link rel="stylesheet" href="/assets/v520_logs.css" />',
                    1,
                )
                break
    if 'href="/favicon.svg"' not in out and "</head>" in out:
        out = out.replace(
            "</head>",
            '  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />\n</head>',
            1,
        )
    return out


def patch_viewer(src: str) -> str:
    out = src
    out = out.replace('"version": "5.1.0"', '"version": "5.2.0"')
    out = out.replace('server_version = "KanbanViewer/5.1.0"', 'server_version = "KanbanViewer/5.2.0"')
    out = out.replace("Kanban Board Viewer v5.1.0", "Kanban Board Viewer v5.2.0")

    if "import kb_logs" not in out:
        if "import kb_history" in out:
            out = out.replace("import kb_history", "import kb_history\nimport kb_logs", 1)
        elif "import kb_epic" in out:
            out = out.replace("import kb_epic", "import kb_epic\nimport kb_logs", 1)
        elif "import kb_identity" in out:
            out = out.replace("import kb_identity", "import kb_identity\nimport kb_logs", 1)
        else:
            out = "import kb_logs\n" + out

    get_anchor = 'if path == "/api/identity":'
    if 'path == "/api/logs"' not in out and get_anchor in out:
        routes = (
            'if path == "/assets/v520_logs.css":\n'
            '            return self._serve_file(REPO_ROOT / "resources" / "v520_logs.css", "text/css; charset=utf-8", head)\n\n'
            '        if path in ("/assets/logo.svg", "/favicon.svg"):\n'
            '            return self._serve_file(REPO_ROOT / "assets" / "logo.svg", "image/svg+xml; charset=utf-8", head)\n\n'
            '        if path == "/api/logs":\n'
            '            res = kb_logs.query_logs(\n'
            '                self.server.board,\n'
            '                level=(qs.get("level") or [""])[0],\n'
            '                source=(qs.get("source") or [""])[0],\n'
            '                project=(qs.get("project") or [""])[0],\n'
            '                ref=(qs.get("ref") or [""])[0],\n'
            '                trace_id=(qs.get("trace_id") or [""])[0],\n'
            '                q=(qs.get("q") or [""])[0],\n'
            '                limit=int((qs.get("limit") or ["100"])[0] or 100),\n'
            '                after_seq=int((qs.get("after_seq") or ["0"])[0] or 0),\n'
            '            )\n'
            '            return self._json(200, res, head)\n\n'
            '        if path == "/api/logs/stream":\n'
            '            return self._logs_stream(qs, head)\n\n'
            '        ' + get_anchor
        )
        out = out.replace(get_anchor, routes, 1)

    if "def _logs_stream(" not in out and "def _events(self, head: bool):" in out:
        stream_fn = (
            "    def _logs_stream(self, qs, head: bool):\n"
            "        if head:\n"
            '            return self._send(200, b"", "text/event-stream; charset=utf-8", True)\n'
            "        self.send_response(200)\n"
            '        self.send_header("Content-Type", "text/event-stream; charset=utf-8")\n'
            '        self.send_header("Cache-Control", "no-store")\n'
            '        self.send_header("X-Content-Type-Options", "nosniff")\n'
            '        self.send_header("Connection", "keep-alive")\n'
            "        self.end_headers()\n"
            '        cursor = int((qs.get("after_seq") or ["0"])[0] or 0)\n'
            "        try:\n"
            "            while not self.server.closing.is_set():\n"
            "                batch = kb_logs.query_logs(self.server.board, after_seq=cursor, limit=50)\n"
            '                evs = batch.get("events") or []\n'
            "                if evs:\n"
            "                    for ev in evs:\n"
            '                        cursor = max(cursor, int(ev.get("seq") or 0))\n'
            '                        line = f"data: {json.dumps(ev, ensure_ascii=False)}\\n\\n".encode("utf-8")\n'
            "                        self.wfile.write(line)\n"
            "                else:\n"
            '                    self.wfile.write(b": keepalive\\n\\n")\n'
            "                self.wfile.flush()\n"
            "                if self.server.closing.wait(1.0):\n"
            "                    break\n"
            "        except (BrokenPipeError, ConnectionResetError, OSError):\n"
            "            return\n\n"
        )
        out = out.replace("    def _events(self, head: bool):", stream_fn + "    def _events(self, head: bool):", 1)

    return out


def patch_mcp_server(src: str) -> str:
    out = src
    out = out.replace('SERVER_VERSION = "5.1.0"', 'SERVER_VERSION = "5.2.0"')
    if "import kb_logs" not in out:
        if "import kb_epic" in out:
            out = out.replace("import kb_epic", "import kb_epic\nimport kb_logs", 1)
        elif "import kb_identity" in out:
            out = out.replace("import kb_identity", "import kb_identity\nimport kb_logs", 1)
        else:
            out = "import kb_logs\n" + out

    out = out.replace(
        '"enum": ["overview", "init", "list", "lint"]',
        '"enum": ["overview", "init", "list", "lint", "logs"]',
    )

    if 'elif view == "logs":' not in out and '            else:\n                # Default: overview' in out:
        out = out.replace(
            '            else:\n                # Default: overview',
            '            elif view == "logs":\n'
            '                res = _handle_kanban_board_logs(board, args)\n'
            '                send_tool_result(req_id, json.dumps(res, indent=2))\n'
            '            else:\n                # Default: overview',
            1,
        )

    if "def _handle_kanban_board_logs(" not in out:
        helper = (
            "\ndef _handle_kanban_board_logs(board: Path, args: dict) -> dict:\n"
            '    """Return LLM-friendly wide-event logs for `kanban_board(view=\'logs\')`."""\n'
            "    res = kb_logs.query_logs(\n"
            "        board,\n"
            '        level=str(args.get("level") or ""),\n'
            '        source=str(args.get("source") or ""),\n'
            '        project=str(args.get("project") or ""),\n'
            '        ref=str(args.get("ref") or ""),\n'
            '        trace_id=str(args.get("trace_id") or ""),\n'
            '        q=str(args.get("q") or ""),\n'
            '        limit=int(args.get("limit") or args.get("page_size") or 30),\n'
            "    )\n"
            '    res["llm_digest"] = kb_logs.format_llm_digest(res.get("events") or [])\n'
            "    return res\n"
        )
        out = out.rstrip() + "\n" + helper
    return out


def patch_identity_hook(src: str) -> str:
    out = src
    if "import kb_logs" not in out and "import kb_identity" in out:
        out = out.replace(
            "import kb_identity",
            "import kb_identity\ntry:\n    import kb_logs\nexcept ImportError:\n    kb_logs = None",
            1,
        )
    anchor = "    return format_hook_output(resolved_harness, text, event_name=event_name)"
    if "kb_logs.emit_event(" not in out and anchor in out:
        emit_code = (
            "    if kb_logs is not None and board_dir.is_dir():\n"
            "        try:\n"
            "            kb_logs.emit_event(\n"
            "                board_dir,\n"
            '                source="hook",\n'
            '                event=f"identity.{layer}",\n'
            "                ok=True,\n"
            "                project=project,\n"
            '                summary=f"{resolved_harness} {event_name} {layer}: " + (f"injected {len(text)} chars" if text else "not expressed"),\n'
            '                detail={"harness": resolved_harness, "event_name": event_name, "chars": len(text or "")},\n'
            "            )\n"
            "        except Exception:\n"
            "            pass\n"
            + anchor
        )
        out = out.replace(anchor, emit_code, 1)
    return out


def patch_plugin_json(src: str) -> str:
    try:
        data = json.loads(src)
    except json.JSONDecodeError:
        return src
    if isinstance(data, dict) and data.get("version") in ("4.0.2", "5.0.0", "5.0.1", "5.1.0"):
        data["version"] = "5.2.0"
        return json.dumps(data, indent=2) + "\n"
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire KanbanBoard v5.2.0 idempotently onto v5.1.0 (bb62cdc).")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    targets = [
        (ROOT / "kb_cases.py", patch_kb_cases),
        (ROOT / "kb_doc_export.py", patch_kb_doc_export),
        (ROOT / "resources" / "app" / "shell.js", patch_shell_js),
        (ROOT / "resources" / "board.html", patch_board_html),
        (ROOT / "viewer.py", patch_viewer),
        (ROOT / "mcp_server.py", patch_mcp_server),
        (ROOT / "kb_identity_hook.py", patch_identity_hook),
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
                tofile=str(path.relative_to(ROOT)) + " (v5.2.0)",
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
