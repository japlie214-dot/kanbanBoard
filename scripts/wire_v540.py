#!/usr/bin/env python3
"""scripts/wire_v540.py — Idempotent v5.4.0 patcher for constraint-chain SHOW, Pocket TTS, and tooltip cleanup."""
from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def patch_kb_doc_store(src: str) -> str:
    out = src
    if '"tts_enabled"' not in out:
        anchor = '"feedback_retention_days": 120,'
        if anchor in out:
            out = out.replace(
                anchor,
                anchor + '\n    "tts_enabled": True,\n    "tts_auto_install": False,\n    "tts_voice": "alba",',
                1,
            )
    if '"tts_voice" in patch' not in out:
        val_anchor = '    if "auto_tell_on_bump" in patch and patch["auto_tell_on_bump"] is not None:\n        clean["auto_tell_on_bump"] = bool(patch["auto_tell_on_bump"])'
        if val_anchor in out:
            repl = (
                val_anchor
                + '\n    for bkey in ("tts_enabled", "tts_auto_install"):\n'
                '        if bkey in patch and patch[bkey] is not None:\n'
                '            clean[bkey] = bool(patch[bkey])\n'
                '    if "tts_voice" in patch and patch["tts_voice"] is not None:\n'
                '        v = str(patch["tts_voice"]).strip()\n'
                '        if not v or len(v) > 40 or not re.fullmatch(r"[A-Za-z0-9_-]+", v):\n'
                '            raise ValueError("Invalid tts_voice")\n'
                '        clean["tts_voice"] = v'
            )
            out = out.replace(val_anchor, repl, 1)
    return out


def patch_kb_doc_runner(src: str) -> str:
    out = src
    if "import kb_doc_constraints" not in out:
        out = out.replace("import kb_doc_store\n", "import kb_doc_constraints\nimport kb_doc_store\nimport kb_doc_tts\n", 1)
    if "constraint_evidence" not in out:
        anchor = "    bundle = kb_doc_v401.build_show_context_v401(board, project, slug)"
        if anchor in out:
            inj = (
                anchor
                + '\n    src_tickets = (\n'
                '        bundle.get("source_tickets")\n'
                '        or (bundle.get("meta") or {}).get("source_tickets")\n'
                '        or [t["ref"] for t in (bundle.get("tickets") or []) if isinstance(t, dict) and t.get("ref")]\n'
                '    )\n'
                '    bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence(board, project, src_tickets)'
            )
            out = out.replace(anchor, inj, 1)
    if "synthesize_show_audio" not in out:
        show_anchor = "        resolved_fb: list[str] = []"
        if show_anchor in out and "def run_show_generate" in out:
            idx = out.find("def run_show_generate")
            pos = out.find(show_anchor, idx)
            if pos != -1:
                synth = (
                    '        sb_beats = (\n'
                    '            (payload.get("storyboard") or {}).get("beats")\n'
                    '            if isinstance(payload.get("storyboard"), dict)\n'
                    '            else None\n'
                    '        ) or kb_doc_tts.extract_beats_from_show_js(show_js)\n'
                    '        tts_res = kb_doc_tts.synthesize_show_audio(\n'
                    '            board, project, slug, sb_beats,\n'
                    '            enabled=bool(cfg.get("tts_enabled", True)),\n'
                    '            auto_install=bool(cfg.get("tts_auto_install", False)),\n'
                    '            voice=str(cfg.get("tts_voice", "alba")),\n'
                    '        )\n'
                )
                out = out[:pos] + synth + out[pos:]
    return out


def patch_viewer(src: str) -> str:
    out = src
    if "import kb_doc_tts" not in out:
        out = out.replace("import kb_version\n", "import kb_doc_tts\nimport kb_version\n", 1)
    out = out.replace('"version": "5.3.0"', '"version": "5.4.0"')
    out = out.replace('server_version = "KanbanViewer/5.3.0"', 'server_version = "KanbanViewer/5.4.0"')
    out = out.replace("Kanban Board Viewer v5.3.0", "Kanban Board Viewer v5.4.0")
    if "media-src 'self';" not in out:
        out = out.replace(
            "img-src 'self' data:; base-uri 'none';",
            "img-src 'self' data:; media-src 'self'; base-uri 'none';",
            1,
        )
    if 'path == "/api/doc/audio"' not in out:
        anchor = '        if path == "/api/doc/overrides.css":'
        if anchor in out:
            route = (
                '        if path == "/api/doc/audio":\n'
                '            proj = (qs.get("project") or [""])[0].strip()\n'
                '            slug = (qs.get("slug") or [""])[0].strip()\n'
                '            fname = (qs.get("file") or ["manifest.json"])[0].strip()\n'
                '            try:\n'
                '                f = kb_doc_tts.resolve_audio_file(self.server.board, proj, slug, fname)\n'
                '                if not f:\n'
                '                    return self._json(404, {"ok": False, "error": "audio asset not found"}, head)\n'
                '                ctype = "application/json; charset=utf-8" if fname.endswith(".json") else "audio/wav"\n'
                '                return self._send(200, f.read_bytes(), ctype, head)\n'
                '            except ValueError as e:\n'
                '                return self._json(400, {"ok": False, "error": str(e)}, head)\n\n'
            )
            out = out.replace(anchor, route + anchor, 1)
    return out


def patch_version_bump(src: str) -> str:
    out = src
    out = out.replace('SERVER_VERSION = "5.3.0"', 'SERVER_VERSION = "5.4.0"')
    out = out.replace('<span class="v42-hide-mini">v5.3.0</span>', '<span class="v42-hide-mini">v5.4.0</span>')
    return out


def patch_plugin_json(src: str) -> str:
    try:
        data = json.loads(src)
    except json.JSONDecodeError:
        return src
    if isinstance(data, dict) and data.get("version") in ("5.2.0", "5.3.0"):
        data["version"] = "5.4.0"
        return json.dumps(data, indent=2) + "\n"
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire KanbanBoard v5.4.0 idempotently onto v5.3.0.")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    targets = [
        (ROOT / "kb_doc_store.py", patch_kb_doc_store),
        (ROOT / "kb_doc_runner.py", patch_kb_doc_runner),
        (ROOT / "viewer.py", patch_viewer),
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
                tofile=str(path.relative_to(ROOT)) + " (v5.4.0)",
            ))
            print(diff[:1400])
        else:
            path.write_text(after, encoding="utf-8")
            print(f"[wired] {path.relative_to(ROOT)}")
    return 1 if (args.check and dirty) else 0


if __name__ == "__main__":
    raise SystemExit(main())
