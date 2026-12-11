#!/usr/bin/env python3
"""kb_identity_hook.py — 5-hook split auto-injector for KanbanBoard v5.0.0.

Invoked as:
  python3 kb_identity_hook.py --layer soul|craft|voice|ui|custom [--board <dir>] [--harness auto|cc|codex|agy]

Supports:
  - Claude Code (`SessionStart` matching `startup|compact`) -> `hookSpecificOutput.additionalContext`
  - Codex CLI   (`SessionStart` matching `startup|resume|clear|compact`) -> `hookSpecificOutput.additionalContext`
  - Antigravity (`SessionStart` + `PreInvocation` compaction-drop detector) -> `injectSteps[].systemMessage`

Each default layer (`soul`, `craft`, `voice`, `ui`) gets its own 9,000-char ceiling.
All custom layers share one 9,000-char ceiling under `--layer custom`.
Exits 0 with `{}` silently whenever no project or target layer is expressed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure sibling modules (kb_identity.py) are importable regardless of cwd
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import kb_identity
try:
    import kb_logs
except ImportError:
    kb_logs = None

VALID_LAYERS = ("soul", "craft", "voice", "ui", "custom")
MAX_CHARS = kb_identity.MAX_HOOK_CHARS


def _default_board_dir() -> Path:
    env = os.environ.get("KANBAN_BOARD_DIR") or os.environ.get("KB_BOARD_DIR")
    if env:
        return Path(env)
    try:
        import kb  # type: ignore
        return kb.board_root()
    except Exception:
        return _HERE / "board"


def _detect_harness(payload: Dict[str, Any], forced: str) -> str:
    if forced != "auto":
        return forced
    if "conversationId" in payload or "workspacePaths" in payload or "initialNumSteps" in payload:
        return "agy"
    return "cc"


def _extract_cwd(payload: Dict[str, Any]) -> str:
    if isinstance(payload.get("cwd"), str) and payload["cwd"].strip():
        return payload["cwd"].strip()
    wpaths = payload.get("workspacePaths")
    if isinstance(wpaths, list) and wpaths and isinstance(wpaths[0], str):
        return wpaths[0].strip()
    return os.getcwd()


def _agy_should_inject(payload: Dict[str, Any], layer: str, state_path: Optional[Path] = None) -> bool:
    """In Antigravity, SessionStart has no `initialNumSteps` (always inject).
    In PreInvocation, inject ONCE only when `initialNumSteps` drops (compaction occurred).
    """
    if "initialNumSteps" not in payload:
        return True
    conv_id = str(payload.get("conversationId") or "").strip()
    try:
        steps = int(payload["initialNumSteps"])
    except (TypeError, ValueError):
        return False
    if not conv_id:
        return False

    sp = state_path or (Path(tempfile.gettempdir()) / "kb_identity_agy_steps.json")
    state: Dict[str, int] = {}
    if sp.is_file():
        try:
            loaded = json.loads(sp.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                state = {str(k): int(v) for k, v in loaded.items() if isinstance(v, (int, float))}
        except (OSError, json.JSONDecodeError, ValueError):
            state = {}

    key = f"{conv_id}:{layer}"
    prev = state.get(key)
    state[key] = steps
    # Keep state file bounded
    if len(state) > 256:
        for old_k in list(state.keys())[:-128]:
            state.pop(old_k, None)
    try:
        sp.write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass

    return prev is not None and steps < prev


def _cap_text(text: str, suffix: str = "", limit: int = MAX_CHARS) -> str:
    full = f"{text.rstrip()}{suffix}"
    if len(full) <= limit:
        return full
    note = "\n\n...[truncated to fit 9,000-char hook budget]"
    budget = max(0, limit - len(suffix) - len(note))
    return f"{text[:budget].rstrip()}{note}{suffix}"


def build_layer_text(board: Path, project: str, layer: str) -> Optional[str]:
    """Build the injected markdown payload for a single layer, or None if absent."""
    root = kb_identity.identity_root(board, project)
    if not root.is_dir():
        return None

    if layer == "soul":
        body = kb_identity._read_text_safe(root / "SOUL.md")
        if not body or not body.strip():
            return None
        return _cap_text(f"# Project Identity — SOUL ({project})\n\n{body.strip()}")

    if layer == "craft":
        body = kb_identity._read_text_safe(root / "CRAFT.md")
        if not body or not body.strip():
            return None
        return _cap_text(f"# Project Identity — CRAFT ({project})\n\n{body.strip()}")

    if layer == "voice":
        voice = kb_identity._read_text_safe(root / "voice" / "VOICE.md")
        glossary = kb_identity._read_text_safe(root / "voice" / "glossary.md")
        parts: List[str] = []
        if voice and voice.strip():
            parts.append(voice.strip())
        if glossary and glossary.strip():
            parts.append(f"## Shared Glossary (`voice/glossary.md`)\n\n{glossary.strip()}")
        if not parts:
            return None
        return _cap_text(f"# Project Identity — VOICE ({project})\n\n" + "\n\n".join(parts))

    if layer == "ui":
        ui_dir = root / "ui"
        if not ui_dir.is_dir():
            return None
        ui_md = kb_identity._read_text_safe(ui_dir / "UI.md")
        all_files = [f for f in kb_identity._list_all_files(root) if f.startswith("ui/")]
        specimens = [f for f in all_files if f != "ui/UI.md"]
        if not ui_md and not specimens:
            return None
        body = (ui_md or "(No UI.md philosophy file yet; inspect living specimens below.)").strip()
        if specimens:
            listed = ", ".join(specimens)
            footer = (
                f"\n\n---\n"
                f"**Living UI Specimens (`{project}`):** {listed}\n"
                f"Before editing UI, fetch only the specimens you need via "
                f"`kanban_project(action=\"identity\", project=\"{project}\", paths=[...])` "
                f"or inspect `/identity/{project}`."
            )
        else:
            footer = f"\n\n---\nInspect `/identity/{project}` for visual references."
        return _cap_text(f"# Project Identity — UI ({project})\n\n{body}", suffix=footer)

    if layer == "custom":
        disc = kb_identity.discover_layers(board, project)
        custom_layers = disc.get("custom_layers") or []
        if not custom_layers:
            return None
        blocks: List[str] = []
        all_custom_paths: List[str] = []
        for cl in custom_layers:
            for f in disc["files"]:
                if f.startswith(f"{cl}/") and f.lower().endswith(".md"):
                    all_custom_paths.append(f)
                    txt = kb_identity._read_text_safe(root / Path(*f.split("/")))
                    if txt and txt.strip():
                        blocks.append(f"## {cl} (`{f}`)\n\n{txt.strip()}")
        if not blocks:
            return None
        combined = f"# Project Identity — Custom Layers ({project})\n\n" + "\n\n".join(blocks)
        if len(combined) <= MAX_CHARS:
            return combined
        overflow_footer = (
            f"\n\n---\nCustom layers share a 9,000-char hook budget. "
            f"Fetch full custom files via `kanban_project(action=\"identity\", project=\"{project}\", "
            f"paths={json.dumps(all_custom_paths)})`."
        )
        return _cap_text(combined, suffix=overflow_footer)

    return None


def format_hook_output(harness: str, text: Optional[str], event_name: str = "SessionStart") -> Dict[str, Any]:
    if not text:
        return {}
    if harness == "agy":
        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    return {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": text,
        }
    }


def run_hook(
    layer: str,
    payload: Dict[str, Any],
    board: Optional[Path] = None,
    harness: str = "auto",
    agy_state_path: Optional[Path] = None,
) -> Dict[str, Any]:
    if layer not in VALID_LAYERS:
        return {}
    resolved_harness = _detect_harness(payload, harness)
    if resolved_harness == "agy" and not _agy_should_inject(payload, layer, state_path=agy_state_path):
        return {}

    board_dir = Path(board) if board else _default_board_dir()
    cwd = _extract_cwd(payload)
    project = kb_identity.resolve_project_from_cwd(board_dir, cwd)
    if not project:
        return {}

    text = build_layer_text(board_dir, project, layer)
    event_name = str(payload.get("hook_event_name") or payload.get("hookEventName") or "SessionStart")
    if kb_logs is not None and board_dir.is_dir():
        try:
            kb_logs.emit_event(
                board_dir,
                source="hook",
                event=f"identity.{layer}",
                ok=True,
                project=project,
                summary=f"{resolved_harness} {event_name} {layer}: " + (f"injected {len(text)} chars" if text else "not expressed"),
                detail={"harness": resolved_harness, "event_name": event_name, "chars": len(text or "")},
            )
        except Exception:
            pass
    return format_hook_output(resolved_harness, text, event_name=event_name)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="KanbanBoard v5.0.0 Project Identity hook")
    ap.add_argument("--layer", required=True, choices=VALID_LAYERS)
    ap.add_argument("--board", default=None, help="Path to KanbanBoard board/ directory")
    ap.add_argument("--harness", default="auto", choices=("auto", "cc", "codex", "agy"))
    args = ap.parse_args(argv)

    raw_stdin = ""
    if not sys.stdin.isatty():
        try:
            raw_stdin = sys.stdin.read()
        except OSError:
            raw_stdin = ""
    payload: Dict[str, Any] = {}
    if raw_stdin.strip():
        try:
            parsed = json.loads(raw_stdin)
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = {}

    out = run_hook(
        layer=args.layer,
        payload=payload,
        board=Path(args.board) if args.board else None,
        harness=args.harness,
    )
    # ASCII-only JSON: Windows pipes default to cp1252, which cannot encode arrows etc.
    sys.stdout.write(json.dumps(out) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
