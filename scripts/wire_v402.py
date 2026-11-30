#!/usr/bin/env python3
"""scripts/wire_v402.py — Idempotently wires KanbanBoard v4.0.2 on top of v4.0.1.

Changes applied:
  1. kb_version.py: lowers DEFAULT_CLUSTER_THRESHOLD from 7 -> 5.
  2. kb_doc_store.py: updates cluster_threshold default 7 -> 5, timeout_seconds default 150 -> 600 (10 min),
     and widens timeout_seconds validation upper bound 900 -> 1800.
  3. viewer.py:
     - Serves /assets/v402_app.css, /assets/app/*.js, and GET /doc/<project> (validated new-tab Living Docs).
     - Adds ValueError -> 400 handling on project-scoped GET routes (/api/version/history, /api/doc/manifest, /api/doc/export/*).
     - Adds CSRF-protected POST /api/case/reply using keyword args (case_id, author, body, board).
     - Bumps version banner to 4.0.2.
  4. resources/board.html: loads /assets/v402_app.css and modular /assets/app/*.js (replacing v4_nav.{css,js}).
  5. Bumps plugin.json and .claude-plugin/plugin.json to 4.0.2.
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODULAR_APP_SCRIPTS = (
    "  <script src=\"/assets/app/state.js\" defer></script>\n"
    "  <script src=\"/assets/app/highlight.js\" defer></script>\n"
    "  <script src=\"/assets/app/sidebar.js\" defer></script>\n"
    "  <script src=\"/assets/app/versions_drawer.js\" defer></script>\n"
    "  <script src=\"/assets/app/cases_view.js\" defer></script>\n"
    "  <script src=\"/assets/app/config_view.js\" defer></script>\n"
    "  <script src=\"/assets/app/shell.js\" defer></script>"
)


def patch_kb_version(src: str) -> str:
    return re.sub(
        r"^DEFAULT_CLUSTER_THRESHOLD\s*=\s*\d+",
        "DEFAULT_CLUSTER_THRESHOLD = 5",
        src,
        count=1,
        flags=re.M,
    )


def patch_kb_doc_store(src: str) -> str:
    out = src
    out = re.sub(r'"cluster_threshold":\s*\d+', '"cluster_threshold": 5', out, count=1)
    out = re.sub(r'"timeout_seconds":\s*\d+', '"timeout_seconds": 600', out, count=1)
    out = out.replace('"timeout_seconds": (30, 900)', '"timeout_seconds": (30, 1800)')
    return out


def patch_viewer(src: str) -> str:
    out = src
    out = out.replace('"version": "4.0.1"', '"version": "4.0.2"')
    out = out.replace('"version": "4.0.0"', '"version": "4.0.2"')
    out = out.replace('"KanbanViewer/4.0.1"', '"KanbanViewer/4.0.2"')
    out = out.replace('"KanbanViewer/4.0"', '"KanbanViewer/4.0.2"')
    out = out.replace("Kanban Board Viewer v4.0.1 running", "Kanban Board Viewer v4.0.2 running")

    if 'path == "/assets/v402_app.css"' not in out and 'if path == "/api/ticket":' in out:
        routes = (
            'if path == "/assets/v402_app.css":\n'
            '            return self._serve_file(REPO_ROOT / "resources" / "v402_app.css", "text/css; charset=utf-8", head)\n\n'
            '        if path.startswith("/assets/app/"):\n'
            '            fname = path[len("/assets/app/"):].strip("/")\n'
            '            app_root = (REPO_ROOT / "resources" / "app").resolve()\n'
            '            app_file = (app_root / fname).resolve()\n'
            '            if not fname.endswith(".js") or app_root not in app_file.parents or not app_file.is_file():\n'
            '                return self._json(404, {"ok": False, "error": "app module not found"}, head)\n'
            '            return self._send(200, app_file.read_bytes(), "application/javascript; charset=utf-8", head)\n\n'
            '        if path.startswith("/doc/"):\n'
            '            raw_proj = unquote(path[len("/doc/"):].strip("/"))\n'
            '            tpl = REPO_ROOT / "doc_shared" / "starter-template.html"\n'
            '            if not raw_proj or not tpl.is_file():\n'
            '                return self._json(404, {"ok": False, "error": "doc template or project missing"}, head)\n'
            '            try:\n'
            '                proj = kb_doc_store._validate_project(raw_proj)\n'
            '            except ValueError as e:\n'
            '                return self._json(400, {"ok": False, "error": str(e)}, head)\n'
            '            safe_proj = html_lib.escape(proj, quote=True)\n'
            '            page = tpl.read_text(encoding="utf-8").replace("__PROJECT__", safe_proj).replace("__CSRF_TOKEN__", self.server.csrf_token)\n'
            '            return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", head)\n\n'
            '        if path == "/api/ticket":'
        )
        out = out.replace('if path == "/api/ticket":', routes, 1)

    # Add ValueError -> 400 guards on project-scoped GET routes (closes T012 P2 advisory)
    old_vh = (
        '        if path == "/api/version/history":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            cfg = kb_doc_store.load_effective_config(self.server.board, proj)\n'
        '            return self._json(200, kb_version.get_version_history(self.server.board, proj, config=cfg), head)'
    )
    new_vh = (
        '        if path == "/api/version/history":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            try:\n'
        '                cfg = kb_doc_store.load_effective_config(self.server.board, proj)\n'
        '                return self._json(200, kb_version.get_version_history(self.server.board, proj, config=cfg), head)\n'
        '            except ValueError as e:\n'
        '                return self._json(400, {"ok": False, "error": str(e)}, head)'
    )
    if old_vh in out:
        out = out.replace(old_vh, new_vh, 1)

    old_exp = (
        '        if path == "/api/doc/export/html":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            html_doc = kb_doc_export.build_offline_html(self.server.board, proj)\n'
        '            return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)\n\n'
        '        if path == "/api/doc/export/print-html":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            html_doc = kb_doc_export.build_formal_tell_print_html(self.server.board, proj, inline_css=False)\n'
        '            return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)\n\n'
        '        if path == "/api/doc/export/pdf":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            res = kb_doc_export.export_tell_pdf(self.server.board, proj)\n'
        '            if res.get("ok"):\n'
        '                return self._send(200, Path(res["pdf_path"]).read_bytes(), "application/pdf", head)\n'
        '            html_doc = kb_doc_export.build_formal_tell_print_html(self.server.board, proj, inline_css=False)\n'
        '            return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)\n\n'
        '        if path == "/api/doc/manifest":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            return self._json(200, kb_doc_store.load_manifest(self.server.board, proj), head)'
    )
    new_exp = (
        '        if path == "/api/doc/export/html":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            try:\n'
        '                html_doc = kb_doc_export.build_offline_html(self.server.board, proj)\n'
        '                return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)\n'
        '            except ValueError as e:\n'
        '                return self._json(400, {"ok": False, "error": str(e)}, head)\n\n'
        '        if path == "/api/doc/export/print-html":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            try:\n'
        '                html_doc = kb_doc_export.build_formal_tell_print_html(self.server.board, proj, inline_css=False)\n'
        '                return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)\n'
        '            except ValueError as e:\n'
        '                return self._json(400, {"ok": False, "error": str(e)}, head)\n\n'
        '        if path == "/api/doc/export/pdf":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            try:\n'
        '                res = kb_doc_export.export_tell_pdf(self.server.board, proj)\n'
        '                if res.get("ok"):\n'
        '                    return self._send(200, Path(res["pdf_path"]).read_bytes(), "application/pdf", head)\n'
        '                html_doc = kb_doc_export.build_formal_tell_print_html(self.server.board, proj, inline_css=False)\n'
        '                return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)\n'
        '            except ValueError as e:\n'
        '                return self._json(400, {"ok": False, "error": str(e)}, head)\n\n'
        '        if path == "/api/doc/manifest":\n'
        '            proj = (qs.get("project") or [""])[0].strip()\n'
        '            if not proj:\n'
        '                return self._json(400, {"ok": False, "error": "missing project"}, head)\n'
        '            try:\n'
        '                return self._json(200, kb_doc_store.load_manifest(self.server.board, proj), head)\n'
        '            except ValueError as e:\n'
        '                return self._json(400, {"ok": False, "error": str(e)}, head)'
    )
    if old_exp in out:
        out = out.replace(old_exp, new_exp, 1)

    if '"/api/case/reply"' not in out and '"/api/doc/queue/retry"):' in out:
        out = out.replace(
            '"/api/doc/queue/retry"):',
            '"/api/doc/queue/retry", "/api/case/reply"):',
            1,
        )
    if 'path == "/api/case/reply"' not in out and 'if path == "/api/doc/show/generate":' in out:
        reply_route = (
            'if path == "/api/case/reply":\n'
            '                    cid = str(payload.get("id") or "").strip()\n'
            '                    author = str(payload.get("author") or "Boss").strip()\n'
            '                    text = str(payload.get("body") or "").strip()\n'
            '                    res = kb_cases.api_case_reply(case_id=cid, author=author, body=text, board=self.server.board)\n'
            '                    return self._json(200, res, False)\n'
            '                if path == "/api/doc/show/generate":'
        )
        out = out.replace('if path == "/api/doc/show/generate":', reply_route, 1)
    return out


def patch_board_html(src: str) -> str:
    out = src
    # Remove superseded v4_nav.* includes cleanly in favor of v402_app.css + modular /assets/app/*.js
    out = out.replace('  <link rel="stylesheet" href="/doc-shared/base.css" />\n', "")
    out = out.replace('  <link rel="stylesheet" href="/assets/v4_nav.css" />\n', "")
    out = out.replace('  <script src="/doc-shared/cinema-engine.js" defer></script>\n', "")
    out = out.replace('  <script src="/doc-shared/shell.js" defer></script>\n', "")
    out = out.replace('  <script src="/assets/v4_nav.js" defer></script>\n', "")

    if "/assets/v402_app.css" not in out and '<link rel="stylesheet" href="/assets/board.css" />' in out:
        out = out.replace(
            '<link rel="stylesheet" href="/assets/board.css" />',
            '<link rel="stylesheet" href="/assets/board.css" />\n  <link rel="stylesheet" href="/assets/v402_app.css" />',
            1,
        )
    if "/assets/app/shell.js" not in out and '<script src="/assets/board.js" defer></script>' in out:
        out = out.replace(
            '<script src="/assets/board.js" defer></script>',
            '<script src="/assets/board.js" defer></script>\n' + MODULAR_APP_SCRIPTS,
            1,
        )
    return out


def patch_manifest(src: str) -> str:
    return re.sub(r'"version"\s*:\s*"4\.0\.\d+"', '"version": "4.0.2"', src, count=1)


def show_diff(path: Path, old: str, new: str) -> str:
    return "".join(
        difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=f"a/{path.relative_to(ROOT)}",
            tofile=f"b/{path.relative_to(ROOT)}",
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Wire KanbanBoard v4.0.2 upgrades")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    targets = [
        (ROOT / "kb_version.py", patch_kb_version),
        (ROOT / "kb_doc_store.py", patch_kb_doc_store),
        (ROOT / "viewer.py", patch_viewer),
        (ROOT / "resources" / "board.html", patch_board_html),
        (ROOT / ".claude-plugin" / "plugin.json", patch_manifest),
        (ROOT / "plugin.json", patch_manifest),
    ]
    for path, fn in targets:
        if not path.is_file():
            print(f"[SKIP] {path.relative_to(ROOT)} not found", file=sys.stderr)
            continue
        old = path.read_text(encoding="utf-8")
        new = fn(old)
        if old == new:
            print(f"[OK] {path.relative_to(ROOT)} already up to date.")
            continue
        print(show_diff(path, old, new))
        if args.apply:
            path.write_text(new, encoding="utf-8", newline="\n")
            print(f"[APPLIED] {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
