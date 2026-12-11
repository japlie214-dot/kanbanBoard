#!/usr/bin/env python3
"""kb_identity.py — KanbanBoard v5.0.0 Project Identity engine (Python 3.8+ stdlib).

Manages optional, living per-project identity under `board/<project>/identity/`:
  - Layer 1: SOUL.md           (character, convictions, temperament)
  - Layer 2: CRAFT.md          (material sensibilities, gravitational pulls)
  - Layer 3: ui/               (UI.md visual philosophy + colors.css, typography.css, components/*)
  - Layer 4: voice/            (VOICE.md register & generative patterns + optional glossary.md)
  - Custom:  <custom-layer>/   (optional project-defined folders sharing the custom hook budget)
"""
from __future__ import annotations

import fnmatch
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import kb_fs

try:
    import kb_repo_id  # type: ignore
except ImportError:
    kb_repo_id = None  # type: ignore

MAX_HOOK_CHARS = 9000
MAX_SOURCE_FILE_BYTES = 256 * 1024  # 256 KB safety cap for source_path uploads

_PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_RESERVED_TOP_DIRS = {"ui", "voice"}

# Strict-CSP HTML sanitizer patterns for ui/components/*.html
_DANGEROUS_TAG_BLOCK_RE = re.compile(
    r"<\s*(script|iframe|object|embed|applet|meta|base|link|form)\b[^>]*>.*?<\s*/\s*\1\s*>",
    re.I | re.S,
)
_DANGEROUS_SINGLE_TAG_RE = re.compile(
    r"<\s*/?\s*(script|iframe|object|embed|applet|meta|base|link)\b[^>]*>",
    re.I,
)
_EVENT_ATTR_RE = re.compile(
    r"""\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""",
    re.I,
)
_JS_URI_ATTR_RE = re.compile(
    r"""(\s+(?:href|src|action|formaction|xlink:href)\s*=\s*["']?)\s*(?:javascript|vbscript|data\s*:\s*text/html):[^"'\s>]*""",
    re.I,
)
_EXT_URL_ATTR_RE = re.compile(
    r"""\s+(?:src|href|poster|background)\s*=\s*(?:"https?://[^"]*"|'https?://[^']*'|https?://[^\s>]+)""",
    re.I,
)
_CSS_IMPORT_OR_EXT_RE = re.compile(
    r"""@import\b[^;]*;|url\(\s*["']?https?://[^)]*\)""",
    re.I,
)
_CSS_VAR_RE = re.compile(
    r"(--[A-Za-z0-9_-]+)\s*:\s*(#[0-9A-Fa-f]{3,8}|rgba?\([^)]+\)|hsla?\([^)]+\))\s*;"
)


def validate_project_name(project: str) -> str:
    if not isinstance(project, str) or not _PROJECT_RE.match(project) or ".." in project:
        raise ValueError(f"Invalid project name: {project!r}")
    return project


def identity_root(board: Path, project: str) -> Path:
    clean = validate_project_name(project)
    return Path(board).resolve() / clean / "identity"


def resolve_identity_path(board: Path, project: str, rel_path: str) -> Tuple[Path, str]:
    """Validate and confine `rel_path` strictly inside `board/<project>/identity/`."""
    if not isinstance(rel_path, str) or not rel_path.strip():
        raise ValueError("rel_path must be a non-empty relative path.")
    norm = rel_path.replace("\\", "/").strip()
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        raise ValueError(f"Absolute paths are not allowed: {rel_path!r}")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        raise ValueError(f"Path traversal rejected: {rel_path!r}")
    clean_rel = "/".join(parts)

    root = identity_root(board, project)
    target = (root / Path(*parts)).resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Path escapes identity root: {rel_path!r}") from exc
    return target, clean_rel


def sanitize_ui_html(raw: str) -> str:
    """Strip scripts, event handlers, dangerous tags, and external URLs for strict CSP."""
    if not isinstance(raw, str):
        return ""
    out = _DANGEROUS_TAG_BLOCK_RE.sub("", raw)
    out = _DANGEROUS_SINGLE_TAG_RE.sub("", out)
    out = _EVENT_ATTR_RE.sub("", out)
    out = _JS_URI_ATTR_RE.sub(r"\1#", out)
    out = _EXT_URL_ATTR_RE.sub("", out)
    out = _CSS_IMPORT_OR_EXT_RE.sub("", out)
    return out


def sanitize_css(raw: str) -> str:
    """Strip external @import and remote url(http...) from CSS tokens."""
    if not isinstance(raw, str):
        return ""
    return _CSS_IMPORT_OR_EXT_RE.sub("", raw)


def parse_colors_css(css_text: str) -> List[Dict[str, str]]:
    """Extract unique CSS custom property color swatches from `ui/colors.css`."""
    seen = set()
    swatches: List[Dict[str, str]] = []
    for m in _CSS_VAR_RE.finditer(css_text or ""):
        token, value = m.group(1), m.group(2).strip()
        if token in seen:
            continue
        seen.add(token)
        label = token.lstrip("-").replace("-", " ").title()
        swatches.append({"token": token, "name": label, "value": value})
    return swatches


def _read_text_safe(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _git_root_commit(cwd: Path) -> Optional[str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), "rev-list", "--max-parents=0", "HEAD"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if lines:
                return lines[0]
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None


def resolve_project_from_cwd(board: Path, cwd: str) -> Optional[str]:
    """Resolve KanbanBoard project slug from an agent working directory.

    1. Prefer native `kb_repo_id.match_project_by_repo(cwd, board)` (matches `project.md`
       frontmatter `repo_root_commit`, `repo_remote`, `repo_paths`).
    2. Fallback: match Git root-commit against `board/.registry.json` or `board/<proj>/.project.json`.
    3. Fallback: match `Path(cwd).name` against an existing `board/<proj>/` directory.
    """
    board_path = Path(board).resolve()
    if not board_path.is_dir() or not cwd:
        return None
    cwd_path = Path(cwd)
    if not cwd_path.exists():
        return None

    if kb_repo_id is not None and hasattr(kb_repo_id, "match_project_by_repo"):
        try:
            matched = kb_repo_id.match_project_by_repo(cwd_path, board_path)
            if isinstance(matched, str) and matched.strip() and (board_path / matched).is_dir():
                return matched.strip()
        except Exception:
            pass

    root_commit = _git_root_commit(cwd_path)
    if root_commit:
        reg_file = board_path / ".registry.json"
        if reg_file.is_file():
            try:
                reg = json.loads(reg_file.read_text(encoding="utf-8"))
                if isinstance(reg, dict):
                    if root_commit in reg and isinstance(reg[root_commit], str):
                        cand = reg[root_commit]
                        if (board_path / cand).is_dir():
                            return cand
                    for proj, meta in reg.items():
                        if isinstance(meta, dict) and meta.get("root_commit") == root_commit:
                            if (board_path / proj).is_dir():
                                return proj
            except (OSError, json.JSONDecodeError):
                pass

        for child in sorted(board_path.iterdir()):
            if not child.is_dir() or child.name.startswith((".", "_")):
                continue
            for meta_name in (".project.json", "project.json", ".meta.json"):
                mf = child / meta_name
                if mf.is_file():
                    try:
                        meta = json.loads(mf.read_text(encoding="utf-8"))
                        if isinstance(meta, dict) and meta.get("root_commit") == root_commit:
                            return child.name
                    except (OSError, json.JSONDecodeError):
                        pass

    folder_name = cwd_path.resolve().name
    if _PROJECT_RE.match(folder_name) and (board_path / folder_name).is_dir():
        return folder_name
    return None


def _list_all_files(root: Path) -> List[str]:
    if not root.is_dir():
        return []
    out: List[str] = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            try:
                rel = p.relative_to(root).as_posix()
            except ValueError:
                continue
            out.append(rel)
    return out


def discover_layers(board: Path, project: str) -> Dict[str, Any]:
    root = identity_root(board, project)
    if not root.is_dir():
        return {"expressed": False, "layers": [], "custom_layers": [], "files": []}

    files = _list_all_files(root)
    layers: List[str] = []
    if (root / "SOUL.md").is_file():
        layers.append("soul")
    if (root / "CRAFT.md").is_file():
        layers.append("craft")
    if (root / "ui").is_dir() and any(f.startswith("ui/") for f in files):
        layers.append("ui")
    if (root / "voice").is_dir() and any(f.startswith("voice/") for f in files):
        layers.append("voice")

    custom_layers: List[str] = []
    for child in sorted(root.iterdir()):
        if child.is_dir() and child.name not in _RESERVED_TOP_DIRS and not child.name.startswith("."):
            if any(f.startswith(f"{child.name}/") for f in files):
                custom_layers.append(child.name)
                layers.append(child.name)

    return {
        "expressed": bool(layers),
        "layers": layers,
        "custom_layers": custom_layers,
        "files": files,
    }


def _layer_bucket_for_rel_path(clean_rel: str) -> Optional[str]:
    if not clean_rel.lower().endswith(".md"):
        return None
    if clean_rel == "SOUL.md":
        return "soul"
    if clean_rel == "CRAFT.md":
        return "craft"
    if clean_rel in ("voice/VOICE.md", "voice/glossary.md") or clean_rel.startswith("voice/"):
        return "voice"
    if clean_rel == "ui/UI.md":
        return "ui"
    if "/" in clean_rel:
        top = clean_rel.split("/", 1)[0]
        if top not in _RESERVED_TOP_DIRS:
            return "custom"
    return "custom"


def _compute_bucket_chars(
    board: Path,
    project: str,
    bucket: str,
    staged_overrides: Dict[str, Optional[str]],
) -> int:
    root = identity_root(board, project)
    existing: Dict[str, str] = {}
    for rel in _list_all_files(root):
        if _layer_bucket_for_rel_path(rel) == bucket:
            txt = _read_text_safe(root / Path(*rel.split("/")))
            if txt is not None:
                existing[rel] = txt
    for rel, content in staged_overrides.items():
        if _layer_bucket_for_rel_path(rel) == bucket:
            if content is None:
                existing.pop(rel, None)
            else:
                existing[rel] = content
    parts = [existing[k] for k in sorted(existing.keys())]
    if not parts:
        return 0
    return sum(len(p) for p in parts) + max(0, len(parts) - 1) * 40


def _load_source_path(source_path: str) -> str:
    if not isinstance(source_path, str) or not source_path.strip():
        raise ValueError("source_path must be a non-empty file path.")
    sp = Path(source_path).expanduser()
    if not sp.exists() or not sp.is_file():
        raise ValueError(f"source_path is not an existing regular file: {source_path!r}")
    size = sp.stat().st_size
    if size > MAX_SOURCE_FILE_BYTES:
        raise ValueError(
            f"source_path exceeds {MAX_SOURCE_FILE_BYTES} bytes ({size} bytes): {source_path!r}"
        )
    try:
        return sp.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"source_path must be valid UTF-8 text: {source_path!r}") from exc


def identity_read(
    board: Path,
    project: str,
    paths: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    clean_proj = validate_project_name(project)
    disc = discover_layers(board, clean_proj)
    root = identity_root(board, clean_proj)

    if paths:
        all_files = disc["files"]
        matched: List[str] = []
        missing: List[str] = []
        for pattern in paths:
            norm = str(pattern).replace("\\", "/").strip()
            if any(ch in norm for ch in ("*", "?", "[")):
                if ".." in norm or norm.startswith("/"):
                    raise ValueError(f"Invalid path pattern: {pattern!r}")
                hits = [f for f in all_files if fnmatch.fnmatch(f, norm)]
                if not hits:
                    missing.append(norm)
                for h in hits:
                    if h not in matched:
                        matched.append(h)
            else:
                _, clean_rel = resolve_identity_path(board, clean_proj, norm)
                if clean_rel in all_files:
                    if clean_rel not in matched:
                        matched.append(clean_rel)
                else:
                    missing.append(clean_rel)

        file_contents: Dict[str, str] = {}
        for rel in matched:
            txt = _read_text_safe(root / Path(*rel.split("/")))
            if txt is not None:
                file_contents[rel] = txt
        return {
            "ok": True,
            "project": clean_proj,
            "expressed": disc["expressed"],
            "files": file_contents,
            "missing": missing,
            "url": f"/identity/{clean_proj}",
        }

    if not disc["expressed"]:
        return {
            "ok": True,
            "project": clean_proj,
            "expressed": False,
            "layers": [],
            "custom_layers": [],
            "url": f"/identity/{clean_proj}",
        }

    ui_files = [f for f in disc["files"] if f.startswith("ui/")]
    custom_md: Dict[str, str] = {}
    for cl in disc["custom_layers"]:
        for f in disc["files"]:
            if f.startswith(f"{cl}/") and f.lower().endswith(".md"):
                txt = _read_text_safe(root / Path(*f.split("/")))
                if txt is not None:
                    custom_md[f] = txt

    return {
        "ok": True,
        "project": clean_proj,
        "expressed": True,
        "layers": disc["layers"],
        "custom_layers": disc["custom_layers"],
        "soul_md": _read_text_safe(root / "SOUL.md"),
        "craft_md": _read_text_safe(root / "CRAFT.md"),
        "ui_md": _read_text_safe(root / "ui" / "UI.md"),
        "ui_files": ui_files,
        "voice_md": _read_text_safe(root / "voice" / "VOICE.md"),
        "glossary_md": _read_text_safe(root / "voice" / "glossary.md"),
        "custom_md": custom_md,
        "url": f"/identity/{clean_proj}",
    }


def identity_write(
    board: Path,
    project: str,
    files: Optional[Sequence[Dict[str, Any]]] = None,
    rel_path: Optional[str] = None,
    content: Optional[str] = None,
    source_path: Optional[str] = None,
) -> Dict[str, Any]:
    clean_proj = validate_project_name(project)
    items: List[Dict[str, Any]] = []
    if files is not None:
        if not isinstance(files, (list, tuple)) or not files:
            raise ValueError("files must be a non-empty list of {rel_path, content|source_path}.")
        items = list(files)
    elif rel_path is not None:
        entry: Dict[str, Any] = {"rel_path": rel_path}
        if content is not None:
            entry["content"] = content
        if source_path is not None:
            entry["source_path"] = source_path
        items = [entry]
    else:
        raise ValueError("Provide either files=[...] or rel_path with content/source_path.")

    staged_targets: List[Tuple[Path, str, str]] = []
    staged_overrides: Dict[str, Optional[str]] = {}
    touched_buckets = set()

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Each file entry must be an object.")
        rp = item.get("rel_path")
        has_content = "content" in item and item["content"] is not None
        has_source = "source_path" in item and item["source_path"] is not None
        if has_content == has_source:
            raise ValueError(
                f"Entry {rp!r} must provide exactly one of 'content' or 'source_path'."
            )
        target, clean_rel = resolve_identity_path(board, clean_proj, rp)
        raw_text = str(item["content"]) if has_content else _load_source_path(item["source_path"])

        if clean_rel.startswith("ui/components/") and clean_rel.lower().endswith(".html"):
            final_text = sanitize_ui_html(raw_text)
        elif clean_rel.startswith("ui/") and clean_rel.lower().endswith(".css"):
            final_text = sanitize_css(raw_text)
        else:
            final_text = raw_text

        staged_targets.append((target, clean_rel, final_text))
        staged_overrides[clean_rel] = final_text
        bucket = _layer_bucket_for_rel_path(clean_rel)
        if bucket:
            touched_buckets.add(bucket)

    budgets: Dict[str, Dict[str, int]] = {}
    for bucket in sorted(touched_buckets):
        used = _compute_bucket_chars(board, clean_proj, bucket, staged_overrides)
        if used > MAX_HOOK_CHARS:
            raise ValueError(
                f"Layer '{bucket}' exceeds the {MAX_HOOK_CHARS}-char hook budget "
                f"({used} chars). Trim by {used - MAX_HOOK_CHARS} chars before saving."
            )
        budgets[bucket] = {"used": used, "limit": MAX_HOOK_CHARS, "remaining": MAX_HOOK_CHARS - used}

    saved: List[str] = []
    for target, clean_rel, final_text in staged_targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        kb_fs.atomic_write_text(target, final_text, newline="\n")
        saved.append(clean_rel)

    return {
        "ok": True,
        "project": clean_proj,
        "saved": saved,
        "budgets": budgets,
        "url": f"/identity/{clean_proj}",
    }


def identity_edit(
    board: Path,
    project: str,
    rel_path: str,
    edits: Sequence[Dict[str, str]],
) -> Dict[str, Any]:
    clean_proj = validate_project_name(project)
    if not isinstance(edits, (list, tuple)) or not edits:
        raise ValueError("edits must be a non-empty list of {old_str, new_str}.")
    target, clean_rel = resolve_identity_path(board, clean_proj, rel_path)
    if not target.is_file():
        raise ValueError(f"Identity file does not exist: {clean_rel!r}")

    text = target.read_text(encoding="utf-8")
    for idx, ed in enumerate(edits):
        if not isinstance(ed, dict) or "old_str" not in ed or "new_str" not in ed:
            raise ValueError(f"Edit #{idx} must include 'old_str' and 'new_str'.")
        old_s = str(ed["old_str"])
        new_s = str(ed["new_str"])
        if not old_s:
            raise ValueError(f"Edit #{idx} old_str must not be empty.")
        count = text.count(old_s)
        if count == 0:
            raise ValueError(f"Edit #{idx} old_str not found in {clean_rel!r}.")
        if count > 1:
            raise ValueError(
                f"Edit #{idx} old_str matched {count} times in {clean_rel!r}; provide more surrounding context."
            )
        text = text.replace(old_s, new_s, 1)

    return identity_write(board, clean_proj, rel_path=clean_rel, content=text)


def identity_delete(
    board: Path,
    project: str,
    rel_path: Optional[str] = None,
    paths: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    clean_proj = validate_project_name(project)
    to_del: List[str] = []
    if paths:
        to_del.extend(paths)
    if rel_path:
        to_del.append(rel_path)
    if not to_del:
        raise ValueError("Provide rel_path or paths=[...] to delete.")

    root = identity_root(board, clean_proj)
    deleted: List[str] = []
    for rp in to_del:
        target, clean_rel = resolve_identity_path(board, clean_proj, rp)
        if target.is_file():
            target.unlink()
            deleted.append(clean_rel)
            parent = target.parent
            while parent != root and parent.is_dir():
                try:
                    parent.rmdir()
                except OSError:
                    break
                parent = parent.parent

    return {"ok": True, "project": clean_proj, "deleted": deleted}


def identity_web_payload(board: Path, project: str) -> Dict[str, Any]:
    clean_proj = validate_project_name(project)
    disc = discover_layers(board, clean_proj)
    root = identity_root(board, clean_proj)
    if not disc["expressed"]:
        return {
            "ok": True,
            "project": clean_proj,
            "expressed": False,
            "expressed_layers": [],
            "soul_md": None,
            "craft_md": None,
            "ui": None,
            "voice": None,
            "custom_layers": [],
        }

    ui_obj: Optional[Dict[str, Any]] = None
    if "ui" in disc["layers"]:
        colors_css = sanitize_css(_read_text_safe(root / "ui" / "colors.css") or "")
        typo_css = sanitize_css(_read_text_safe(root / "ui" / "typography.css") or "")
        ui_md = _read_text_safe(root / "ui" / "UI.md")
        comp_dir = root / "ui" / "components"
        components: List[Dict[str, str]] = []
        if comp_dir.is_dir():
            for cf in sorted(comp_dir.iterdir()):
                if not cf.is_file():
                    continue
                txt = _read_text_safe(cf)
                if txt is None:
                    continue
                rel = f"ui/components/{cf.name}"
                kind = "html" if cf.suffix.lower() == ".html" else "text"
                components.append({
                    "name": cf.stem.replace("-", " ").replace("_", " ").title(),
                    "rel_path": rel,
                    "kind": kind,
                    "content": sanitize_ui_html(txt) if kind == "html" else txt,
                })
        ui_obj = {
            "ui_md": ui_md,
            "colors_css": colors_css,
            "colors": parse_colors_css(colors_css),
            "typography_css": typo_css,
            "components": components,
        }

    voice_obj: Optional[Dict[str, Any]] = None
    if "voice" in disc["layers"]:
        voice_obj = {
            "voice_md": _read_text_safe(root / "voice" / "VOICE.md"),
            "glossary_md": _read_text_safe(root / "voice" / "glossary.md"),
        }

    custom_layers_payload: List[Dict[str, Any]] = []
    for cl in disc["custom_layers"]:
        cl_files: List[Dict[str, str]] = []
        for f in disc["files"]:
            if f.startswith(f"{cl}/"):
                txt = _read_text_safe(root / Path(*f.split("/")))
                if txt is not None:
                    cl_files.append({"rel_path": f, "content": txt})
        custom_layers_payload.append({"name": cl, "files": cl_files})

    return {
        "ok": True,
        "project": clean_proj,
        "expressed": True,
        "expressed_layers": disc["layers"],
        "soul_md": _read_text_safe(root / "SOUL.md"),
        "craft_md": _read_text_safe(root / "CRAFT.md"),
        "ui": ui_obj,
        "voice": voice_obj,
        "custom_layers": custom_layers_payload,
    }


def build_kb_doc_identity_block(board: Path, project: str, max_chars: int = 4500) -> str:
    try:
        root = identity_root(board, project)
    except ValueError:
        return ""
    if not root.is_dir():
        return ""
    sections: List[str] = []
    soul = _read_text_safe(root / "SOUL.md")
    voice = _read_text_safe(root / "voice" / "VOICE.md")
    glossary = _read_text_safe(root / "voice" / "glossary.md")
    if soul:
        sections.append(f"### Project SOUL ({project})\n{soul.strip()}")
    if voice:
        sections.append(f"### Project VOICE ({project})\n{voice.strip()}")
    if glossary:
        sections.append(f"### Project Glossary ({project})\n{glossary.strip()}")
    if not sections:
        return ""
    combined = "\n\n".join(sections)
    if len(combined) > max_chars:
        combined = combined[: max_chars - 32].rstrip() + "\n...[identity truncated for doc]"
    return f"## Project Identity Context\n{combined}\n"
