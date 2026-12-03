#!/usr/bin/env python3
"""scripts/wire_v541.py — Idempotently wires KanbanBoard v5.4.1 on top of v5.4.0.

Changes applied:
  1. kb_doc_runner.py:
     - Passes `tell_html` into `kb_doc_constraints.build_constraint_evidence(...)` in `build_show_prompt`.
     - Injects `constraint_evidence` into `build_tell_prompt` so TELL can author
       a grounded `Why Built This Way` (ADR-lite) block even when QA had zero rejection Cases.
  2. doc_prompts/TELL-GUIDE.md:
     - Appends concise `Why Built This Way` (ADR-lite) section rule (2-4 one-line bullets).
  3. skills/kanban/SKILL.md:
     - Appends concise, positive-framed optional 1-line `Constraint:` note guidance on clean ticket completion.
  4. viewer.py, mcp_server.py, resources/app/shell.js, plugin.json, .claude-plugin/plugin.json:
     - Bumps version `5.4.0 -> 5.4.1`.
"""
from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TELL_MARKER = "<!-- v5.4.1:why-built-this-way -->"
TELL_ADDENDUM = f"""
{TELL_MARKER}
## Why Built This Way (ADR-lite, 2–4 Bullets)
When a subsection protects against non-obvious failure modes, include a compact `<h3>Why Built This Way</h3>` bullet list (2–4 one-line bullets):
- Format each bullet as **Naive approach → Failure mode avoided → Chosen safeguard** (1 sentence max).
- Ground bullets in `constraint_evidence` (Cases, agent `Constraint:` notes, Pluto negative tests, or `epic.md`); omit this subsection only for trivial glue code.
"""

SKILL_MARKER = "<!-- v5.4.1:constraint-note -->"
SKILL_ADDENDUM = f"""
{SKILL_MARKER}
## Recording Pre-Empted Constraints (Optional, Clean QA Passes)
When you anticipate a failure mode up front and pass QA cleanly (no Case filed), add a single `Constraint:` line inside `## Prove` or your `done` transition note:
- Format: `Constraint: <naive approach> breaks when <condition> -> <chosen safeguard>`
- Keep it to 1 line per real trade-off; skip for trivial edits. `kb-doc` automatically mines these lines and Pluto negative tests for `TELL` and `SHOW`.
"""


def patch_kb_doc_runner(src: str) -> str:
    out = src
    if "tell_html=bundle.get(" not in out:
        old_live = 'bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence(board, project, src_tickets)'
        new_live = (
            'bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence(\n'
            '        board, project, src_tickets, tell_html=bundle.get("tell_html") or ""\n'
            '    )'
        )
        old_simple = (
            'bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence('
            'board, project, bundle.get("source_tickets") or [])'
        )
        new_simple = (
            'bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence('
            'board, project, bundle.get("source_tickets") or [], '
            'tell_html=bundle.get("tell_html") or "")'
        )
        if old_live in out:
            out = out.replace(old_live, new_live, 1)
        elif old_simple in out:
            out = out.replace(old_simple, new_simple, 1)

    if 'def build_tell_prompt' in out:
        t_idx = out.find('def build_tell_prompt')
        next_def = out.find('\ndef ', t_idx + 10)
        tell_slice = out[t_idx : (next_def if next_def != -1 else len(out))]
        if '"constraint_evidence"' not in tell_slice and 'bundle["constraint_evidence"]' not in tell_slice:
            live_anchor = '        "open_boss_feedback": open_fb,\n    }'
            v401_anchor = 'bundle = kb_doc_v401.build_tell_context_v401(board, project, slug)'
            if live_anchor in tell_slice:
                out = out.replace(
                    live_anchor,
                    '        "open_boss_feedback": open_fb,\n'
                    '        "constraint_evidence": kb_doc_constraints.build_constraint_evidence(board, project, shipped_tickets),\n'
                    '    }',
                    1,
                )
            elif v401_anchor in tell_slice:
                out = out.replace(
                    v401_anchor,
                    v401_anchor
                    + '\n    bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence('
                    + 'board, project, bundle.get("source_tickets") or [])',
                    1,
                )
    return out


def patch_tell_guide(src: str) -> str:
    if TELL_MARKER in src:
        return src
    return src.rstrip() + "\n\n" + TELL_ADDENDUM.lstrip("\n").rstrip()


def patch_kanban_skill(src: str) -> str:
    if SKILL_MARKER in src:
        return src
    return src.rstrip() + "\n\n" + SKILL_ADDENDUM.lstrip("\n").rstrip()


def patch_version_bump(src: str) -> str:
    out = src
    out = out.replace('"version": "5.4.0"', '"version": "5.4.1"')
    out = out.replace('server_version = "KanbanViewer/5.4.0"', 'server_version = "KanbanViewer/5.4.1"')
    out = out.replace("Kanban Board Viewer v5.4.0", "Kanban Board Viewer v5.4.1")
    out = out.replace('SERVER_VERSION = "5.4.0"', 'SERVER_VERSION = "5.4.1"')
    out = out.replace('<span class="v42-hide-mini">v5.4.0</span>', '<span class="v42-hide-mini">v5.4.1</span>')
    return out


def patch_plugin_json(src: str) -> str:
    try:
        data = json.loads(src)
    except json.JSONDecodeError:
        return src
    if isinstance(data, dict) and data.get("version") in ("5.4.0",):
        data["version"] = "5.4.1"
        return json.dumps(data, indent=2) + "\n"
    return src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire KanbanBoard v5.4.1 idempotently onto v5.4.0.")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    targets = [
        (ROOT / "kb_doc_runner.py", patch_kb_doc_runner),
        (ROOT / "doc_prompts" / "TELL-GUIDE.md", patch_tell_guide),
        (ROOT / "skills" / "kanban" / "SKILL.md", patch_kanban_skill),
        (ROOT / "viewer.py", patch_version_bump),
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
                tofile=str(path.relative_to(ROOT)) + " (v5.4.1)",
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
