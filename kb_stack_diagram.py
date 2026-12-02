#!/usr/bin/env python3
"""kb_stack_diagram.py — KanbanBoard v5.2.0 Stack Diagram Renderer (Python 3.8+ stdlib).

Inspired by `caru-ini/stack-diagram` (MIT) principles:
  - Light-default graph-paper surface + Dark Graph CSS-variable toggle (`.sd-frame`)
  - White icon tiles preserving brand/file colors; 20+ built-in SVG icons + extension inference
    + optional sanitized `board/_doc_logo_cache/<key>.svg` lookup
  - Dynamic column sizing & 2-line `<tspan>` subtitle wrapping (zero text overflow)
  - Dynamic gutter widths + dedicated non-overlapping orthogonal X-lanes per edge
  - Multi-column jump routing around intermediate groups
  - Vertical edge-label collision separation + connector paths drawn strictly UNDER opaque label pills
    ("no arrows through text")
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_ESC = html.escape

# Clean, recognizable built-in 24x24 SVG icons (never generic dots for common web/dev stacks)
BUILTIN_ICONS: Dict[str, str] = {
    "html": (
        '<path fill="#E34F26" d="M3 2l1.6 18L12 22l7.4-2L21 2H3z"/>'
        '<path fill="#FFF" d="M7.2 7h9.6l-.3 2.4H9.8l.2 2.2h6.3l-.6 6-3.7 1.1-3.7-1.1-.2-2.8h2.3l.1 1.3 1.5.4 1.5-.4.2-2.2H7.8L7.2 7z"/>'
    ),
    "css": (
        '<path fill="#1572B6" d="M3 2l1.6 18L12 22l7.4-2L21 2H3z"/>'
        '<path fill="#FFF" d="M7.2 7h9.6l-.9 10.2-3.9 1.1-3.9-1.1-.2-2.6h2.3l.1 1.2 1.7.5 1.7-.5.2-2.2H8.2l-.2-2.2h6.1l.2-2.1H7.4L7.2 7z"/>'
    ),
    "js": (
        '<rect x="2" y="2" width="20" height="20" rx="3" fill="#F7DF1E"/>'
        '<path fill="#111" d="M10.5 16.4c0 1.4-.8 2.2-2.2 2.2-1 0-1.7-.4-2.1-1.1l1.2-.8c.2.4.5.7.9.7.5 0 .8-.2.8-.9V10h1.4v6.4zm5.9.1c0 1.3-1 2.1-2.6 2.1-1.3 0-2.2-.5-2.7-1.4l1.2-.8c.3.5.8.9 1.5.9.7 0 1.1-.3 1.1-.7 0-.5-.4-.7-1.2-1l-.5-.2c-1.2-.5-1.9-1.1-1.9-2.2 0-1.1.9-2 2.4-2 1 0 1.8.4 2.3 1.2l-1.1.8c-.3-.4-.6-.7-1.2-.7-.5 0-.9.3-.9.7 0 .4.3.6 1.1.9l.5.2c1.4.5 2 1.1 2 2.2z"/>'
    ),
    "node": (
        '<path fill="#339933" d="M12 2l8.7 5v10L12 22l-8.7-5V7L12 2z"/>'
        '<text x="12" y="15" text-anchor="middle" fill="#FFF" font-family="monospace" font-size="8" font-weight="700">JS</text>'
    ),
    "ts": (
        '<rect x="2" y="2" width="20" height="20" rx="3" fill="#3178C6"/>'
        '<text x="12" y="16" text-anchor="middle" fill="#FFF" font-family="sans-serif" font-size="10" font-weight="800">TS</text>'
    ),
    "python": (
        '<path fill="#3776AB" d="M12 2c-3.2 0-3 1.4-3 1.4V5h6v1H6.5S4 5.7 4 9.5 6.2 13 6.2 13H8v-1.8S7.9 9 10.2 9h3.8s2 0 2-2V4.2S16.3 2 12 2zm-1.8 1.3a.8.8 0 1 1 0 1.6.8.8 0 0 1 0-1.6z"/>'
        '<path fill="#FFD43B" d="M12 22c3.2 0 3-1.4 3-1.4V19H9v-1h8.5s2.5.3 2.5-3.5S17.8 11 17.8 11H16v1.8s.1 2.2-2.2 2.2H10s-2 0-2 2v2.8S7.7 22 12 22zm1.8-1.3a.8.8 0 1 1 0-1.6.8.8 0 0 1 0 1.6z"/>'
    ),
    "rust": (
        '<circle cx="12" cy="12" r="9" fill="#CE422B"/>'
        '<text x="12" y="16" text-anchor="middle" fill="#FFF" font-family="monospace" font-size="10" font-weight="800">RS</text>'
    ),
    "go": (
        '<rect x="2" y="5" width="20" height="14" rx="7" fill="#00ADD8"/>'
        '<text x="12" y="15.5" text-anchor="middle" fill="#FFF" font-family="sans-serif" font-size="9.5" font-weight="800">GO</text>'
    ),
    "git": (
        '<path fill="#F05032" d="M21.4 10.9L13.1 2.6a1.5 1.5 0 0 0-2.2 0L9.1 4.4l2.2 2.2a1.8 1.8 0 0 1 2.3 2.3l2.1 2.1a1.8 1.8 0 1 1-1.1 1.1l-2-2v5.2a1.8 1.8 0 1 1-1.5-.1V9.9a1.8 1.8 0 0 1-1-2.4L7.9 5.3 2.6 10.9a1.5 1.5 0 0 0 0 2.2l8.3 8.3a1.5 1.5 0 0 0 2.2 0l8.3-8.3a1.5 1.5 0 0 0 0-2.2z"/>'
    ),
    "db": (
        '<ellipse cx="12" cy="5.5" rx="7.5" ry="3" fill="#0EA5E9"/>'
        '<path fill="#0284C7" d="M4.5 5.5v13c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-13c0 1.7-3.4 3-7.5 3s-7.5-1.3-7.5-3z"/>'
    ),
    "json": (
        '<rect x="3" y="3" width="18" height="18" rx="4" fill="#334155"/>'
        '<text x="12" y="15.5" text-anchor="middle" fill="#38BDF8" font-family="monospace" font-size="10" font-weight="800">{}</text>'
    ),
    "md": (
        '<rect x="2" y="4" width="20" height="16" rx="3" fill="#1E293B"/>'
        '<text x="12" y="15.5" text-anchor="middle" fill="#F8FAFC" font-family="monospace" font-size="9.5" font-weight="800">MD</text>'
    ),
    "shell": (
        '<rect x="2" y="3" width="20" height="18" rx="3" fill="#0F172A"/>'
        '<path stroke="#10B981" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round" d="M6 9l3.5 3L6 15m5.5 0h5"/>'
    ),
    "api": (
        '<rect x="2" y="4" width="20" height="16" rx="4" fill="#6366F1"/>'
        '<text x="12" y="15.5" text-anchor="middle" fill="#FFF" font-family="monospace" font-size="8.5" font-weight="800">API</text>'
    ),
    "test": (
        '<circle cx="12" cy="12" r="9.5" fill="#10B981"/>'
        '<path stroke="#FFF" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round" d="M7.5 12.2l3 3 6-6.2"/>'
    ),
    "bundle": (
        '<path fill="#8B5CF6" d="M12 2.5L20.5 7v10L12 21.5 3.5 17V7L12 2.5z"/>'
        '<path stroke="#FFF" stroke-width="1.6" fill="none" d="M3.5 7L12 11.5 20.5 7M12 11.5v10"/>'
    ),
    "browser": (
        '<rect x="2" y="3" width="20" height="18" rx="3" fill="#3B82F6"/>'
        '<rect x="4" y="8" width="16" height="11" rx="1.5" fill="#FFF"/>'
        '<circle cx="5.5" cy="5.5" r="1" fill="#FFF"/><circle cx="8.5" cy="5.5" r="1" fill="#FFF"/>'
    ),
    "claude": '<circle cx="12" cy="12" r="9.5" fill="#D97757"/><text x="12" y="16" text-anchor="middle" fill="#FFF" font-family="sans-serif" font-size="11" font-weight="800">C</text>',
    "gemini": '<path fill="#4285F4" d="M12 2c1.2 5.4 4.6 8.8 10 10-5.4 1.2-8.8 4.6-10 10-1.2-5.4-4.6-8.8-10-10 5.4-1.2 8.8-4.6 10-10z"/>',
    "codex": '<rect x="2.5" y="2.5" width="19" height="19" rx="5" fill="#10A37F"/><text x="12" y="16" text-anchor="middle" fill="#FFF" font-family="monospace" font-size="10" font-weight="800">CX</text>',
    "default": (
        '<rect x="3" y="3" width="18" height="18" rx="4" fill="#334155"/>'
        '<path stroke="#E2E8F0" stroke-width="1.8" fill="none" stroke-linecap="round" d="M8 9h8M8 12.5h8M8 16h5"/>'
    ),
}

_EXT_ICON_MAP = {
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "css",
    ".js": "js",
    ".mjs": "node",
    ".cjs": "node",
    ".ts": "ts",
    ".tsx": "ts",
    ".py": "python",
    ".rs": "rust",
    ".go": "go",
    ".json": "json",
    ".jsonl": "json",
    ".md": "md",
    ".sh": "shell",
    ".ps1": "shell",
    ".sql": "db",
    ".db": "db",
}


def infer_icon_key(node: Dict[str, Any]) -> str:
    """Resolve icon key from explicit `icon`, filename extension, or label/subtitle keywords."""
    raw = re.sub(r"[^a-z0-9_-]", "", str(node.get("icon") or "").lower())
    if raw in BUILTIN_ICONS and raw != "default":
        return raw
    if raw:
        aliases = {
            "javascript": "js",
            "nodejs": "node",
            "typescript": "ts",
            "html5": "html",
            "css3": "css",
            "postgres": "db",
            "sqlite": "db",
            "database": "db",
            "bash": "shell",
            "cli": "shell",
            "markdown": "md",
        }
        if raw in aliases:
            return aliases[raw]

    label = str(node.get("label") or node.get("title") or node.get("id") or "").strip().lower()
    sub = str(node.get("subtitle") or "").strip().lower()
    for ext, key in _EXT_ICON_MAP.items():
        if label.endswith(ext):
            if "verify" in label or "test" in label:
                return "test"
            if "build" in label or "bundle" in label:
                return "bundle"
            return key

    combined = f"{label} {sub}"
    if any(k in combined for k in ("verify", "smoke gate", "assert", "test")):
        return "test"
    if any(k in combined for k in ("bundle", "bundler", "assembler", "build")):
        return "bundle"
    if any(k in combined for k in ("api", "http", "endpoint", "mcp")):
        return "api"
    if any(k in combined for k in ("db", "sqlite", "postgres", "jsonl", "store")):
        return "db"
    if "python" in combined:
        return "python"
    if "git" in combined:
        return "git"
    return raw or "default"


def _icon_markup(node: Dict[str, Any], board: Optional[Path] = None) -> str:
    key = infer_icon_key(node)
    if board is not None and key:
        cached = Path(board) / "_doc_logo_cache" / f"{key}.svg"
        if cached.is_file():
            try:
                raw = cached.read_text(encoding="utf-8", errors="replace")
                raw = re.sub(r"<\s*(?:script|foreignObject)\b[^>]*>.*?<\s*/\s*(?:script|foreignObject)\s*>", "", raw, flags=re.I | re.S)
                raw = re.sub(r"\son[a-z]+\s*=\s*(['\"]).*?\1", "", raw, flags=re.I | re.S)
                raw = re.sub(r"""\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", "", raw, flags=re.I)
                raw = re.sub(r"(?:javascript|vbscript):", "", raw, flags=re.I)
                m = re.search(r"<svg[^>]*>(.*)</svg>", raw, flags=re.I | re.S)
                if m:
                    return f'<g transform="translate(5,5) scale(0.75)">{m.group(1)}</g>'
            except OSError:
                pass
    inner = BUILTIN_ICONS.get(key, BUILTIN_ICONS["default"])
    return f'<g transform="translate(5,5) scale(0.92)">{inner}</g>'


def _wrap_text(text: str, max_chars: int, max_lines: int = 2) -> List[str]:
    s = str(text or "").strip()
    if not s:
        return []
    if len(s) <= max_chars:
        return [s]
    words = s.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur = f"{cur} {w}"
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines - 1:
                break
    consumed_words = sum(len(ln.split()) for ln in lines)
    rem_words = words[consumed_words:]
    if rem_words:
        last = " ".join(rem_words)
        if len(last) > max_chars:
            last = last[: max(1, max_chars - 1)].rstrip() + "…"
        lines.append(last)
    elif cur and len(lines) < max_lines:
        lines.append(cur)
    return lines[:max_lines]


def _palette(theme: str) -> Dict[str, str]:
    t = str(theme or "css").lower()
    if t == "dark":
        return {
            "bg": "#0D1117",
            "grid_dot": "#21262D",
            "grp_bg": "#131924",
            "grp_border": "#334155",
            "grp_title": "#94A3B8",
            "node_bg": "#161B26",
            "node_border": "#3B4A62",
            "node_title": "#F8FAFC",
            "node_sub": "#94A3B8",
            "edge_col": "#2DD4BF",
            "pill_bg": "#3B280D",
            "pill_border": "#F59E0B",
            "pill_text": "#FDE68A",
        }
    if t == "light":
        return {
            "bg": "#F8FAFC",
            "grid_dot": "#CBD5E1",
            "grp_bg": "#F1F5F9",
            "grp_border": "#1E293B",
            "grp_title": "#1E293B",
            "node_bg": "#FFFFFF",
            "node_border": "#334155",
            "node_title": "#0F172A",
            "node_sub": "#475569",
            "edge_col": "#0F766E",
            "pill_bg": "#FEF3C7",
            "pill_border": "#D97706",
            "pill_text": "#92400E",
        }
    # Theme-aware CSS variables (defaults match crisp light-mode graph paper)
    return {
        "bg": "var(--sd-bg, #F8FAFC)",
        "grid_dot": "#CBD5E1",
        "grp_bg": "var(--sd-group-bg, #F1F5F9)",
        "grp_border": "var(--sd-group-stroke, #1E293B)",
        "grp_title": "var(--sd-lbl-harness, #1E293B)",
        "node_bg": "var(--sd-node-bg, #FFFFFF)",
        "node_border": "var(--sd-node-stroke, #334155)",
        "node_title": "var(--sd-title, #0F172A)",
        "node_sub": "var(--sd-sub, #475569)",
        "edge_col": "var(--sd-edge-teal, #0F766E)",
        "pill_bg": "var(--sd-pill-amb-bg, #FEF3C7)",
        "pill_border": "var(--sd-pill-amb-bd, #D97706)",
        "pill_text": "var(--sd-pill-amb-fg, #92400E)",
    }


def render_stack_diagram_svg(
    spec: Dict[str, Any],
    board: Optional[Path] = None,
    theme: str = "css",
) -> str:
    """Render a clean, orthogonal, collision-free SVG architecture diagram."""
    if not isinstance(spec, dict):
        raise ValueError("stack_diagram spec must be a JSON object.")
    groups: List[Dict[str, Any]] = list(spec.get("groups") or [])
    edges: List[Dict[str, Any]] = list(spec.get("edges") or [])
    if not groups:
        raise ValueError("stack_diagram spec must contain at least one group.")

    pal = _palette(theme)

    # 1. Dynamic column width & per-node height (zero subtitle overflow)
    pad_x = 24
    pad_y = 26
    head_h = 36
    node_gap = 14
    col_widths: List[int] = []
    node_meta: Dict[str, Dict[str, Any]] = {}
    group_node_heights: List[List[int]] = []

    for g_idx, g in enumerate(groups):
        nodes = list(g.get("nodes") or [])
        g_title_w = len(str(g.get("label") or "")) * 7 + 36
        max_w = max(250, g_title_w)
        for n in nodes:
            title_txt = str(n.get("label") or n.get("title") or n.get("id") or "")
            lbl_w = len(title_txt) * 8 + 78
            sub_len = len(str(n.get("subtitle") or ""))
            sub_w = min(310, int(sub_len * 6.0) + 78)
            max_w = max(max_w, min(320, lbl_w), sub_w)
        col_widths.append(max_w)

        avail_sub_chars = max(22, int((max_w - 28 - 64) / 6.0))
        heights: List[int] = []
        for n_idx, n in enumerate(nodes):
            sub_lines = _wrap_text(str(n.get("subtitle") or ""), avail_sub_chars, max_lines=2)
            nh = 74 if len(sub_lines) >= 2 else 62
            heights.append(nh)
            nid = str(n.get("id") or n.get("label") or n.get("title") or f"n{g_idx}_{n_idx}")
            node_meta[nid] = {"sub_lines": sub_lines, "h": nh, "g": g_idx}
        group_node_heights.append(heights)

    # 2. Compute dynamic gutter widths separating pill zone and trunk corridor cleanly
    num_groups = len(groups)
    gutter_widths: List[int] = [132] * max(0, num_groups - 1)
    edges_per_gutter: Dict[int, List[int]] = {i: [] for i in range(max(0, num_groups - 1))}
    gutter_max_pill: Dict[int, int] = {i: 0 for i in range(max(0, num_groups - 1))}

    for e_idx, e in enumerate(edges):
        src = node_meta.get(str(e.get("from") or ""))
        dst = node_meta.get(str(e.get("to") or ""))
        if not src or not dst:
            continue
        sg, dg = src["g"], dst["g"]
        if abs(dg - sg) == 1:
            g_slot = min(sg, dg)
            if g_slot in edges_per_gutter:
                edges_per_gutter[g_slot].append(e_idx)
                lbl = str(e.get("label") or "").strip()
                pw = max(62, int(len(lbl) * 6.8 + 20)) if lbl else 0
                gutter_max_pill[g_slot] = max(gutter_max_pill[g_slot], pw)

    for g_slot, e_idxs in edges_per_gutter.items():
        trunk_w = max(28, len(e_idxs) * 14 + 18)
        pill_zone = (gutter_max_pill[g_slot] + 32) if gutter_max_pill[g_slot] else 0
        gutter_widths[g_slot] = max(132, pill_zone + trunk_w + 20)

    # Compute column X positions & uniform group height
    col_x: List[int] = []
    cur_x = pad_x
    for i in range(num_groups):
        col_x.append(cur_x)
        cur_x += col_widths[i] + (gutter_widths[i] if i < len(gutter_widths) else 0)
    total_w = cur_x + pad_x

    max_group_content_h = 160
    for heights in group_node_heights:
        ch = head_h + sum(heights) + max(0, len(heights) - 1) * node_gap + 24
        max_group_content_h = max(max_group_content_h, ch)

    # Reserve bottom corridor if any edge jumps across >= 2 columns
    has_long_jump = any(
        (node_meta.get(str(e.get("from") or "")) and node_meta.get(str(e.get("to") or ""))
         and abs(node_meta[str(e.get("from"))]["g"] - node_meta[str(e.get("to"))]["g"]) > 1)
        for e in edges
    )
    extra_bottom = 44 if has_long_jump else 0
    total_h = pad_y * 2 + max_group_content_h + extra_bottom

    # 3. Position every node and build SVG layers (groups -> nodes -> edge paths -> edge label pills)
    group_svg: List[str] = []
    node_svg: List[str] = []
    pos: Dict[str, Tuple[int, int, int, int, int]] = {}

    for g_idx, g in enumerate(groups):
        gx = col_x[g_idx]
        cw = col_widths[g_idx]
        gtone = str(g.get("tone") or "default").lower()
        g_stroke = "var(--sd-group-sandbox, #6D28D9)" if (theme == "css" and gtone == "sandbox") else pal["grp_border"]
        g_title_fill = (
            "var(--sd-lbl-sandbox, #5B21B6)" if (theme == "css" and gtone == "sandbox")
            else ("var(--sd-lbl-core, #0F766E)" if (theme == "css" and gtone == "core") else pal["grp_title"])
        )
        g_dash = ' stroke-dasharray="6 4"' if gtone == "sandbox" else ""
        group_svg.append(
            f'<rect x="{gx}" y="{pad_y}" width="{cw}" height="{max_group_content_h}" '
            f'rx="14" fill="{pal["grp_bg"]}" stroke="{g_stroke}" stroke-width="1.5"{g_dash} />'
        )
        group_svg.append(
            f'<text x="{gx + 16}" y="{pad_y + 23}" fill="{g_title_fill}" '
            f'font-family="monospace" font-size="11" font-weight="700" letter-spacing="0.06em">'
            f'{_ESC(str(g.get("label") or f"GROUP {g_idx + 1}").upper())}</text>'
        )

        ny = pad_y + head_h
        nw = cw - 28
        nx = gx + 14
        for n_idx, n in enumerate(list(g.get("nodes") or [])):
            nid = str(n.get("id") or n.get("label") or n.get("title") or f"n{g_idx}_{n_idx}")
            nm = node_meta[nid]
            nh = nm["h"]
            pos[nid] = (nx, ny, nw, nh, g_idx)

            node_svg.append(
                f'<rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="11" '
                f'fill="{pal["node_bg"]}" stroke="{pal["node_border"]}" stroke-width="1.3" />'
            )
            tile_y = ny + (nh - 34) // 2
            node_svg.append(
                f'<rect x="{nx + 12}" y="{tile_y}" width="34" height="34" rx="8" '
                f'fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1" />'
            )
            node_svg.append(f'<g transform="translate({nx + 12},{tile_y})">{_icon_markup(n, board)}</g>')

            title_y = ny + (24 if len(nm["sub_lines"]) >= 2 else 27)
            node_title = str(n.get("label") or n.get("title") or nid)
            node_svg.append(
                f'<text x="{nx + 58}" y="{title_y}" fill="{pal["node_title"]}" '
                f'font-family="sans-serif" font-size="13" font-weight="700">{_ESC(node_title)}</text>'
            )
            if nm["sub_lines"]:
                tspans = []
                for li, line_txt in enumerate(nm["sub_lines"]):
                    dy = "0" if li == 0 else "13"
                    tspans.append(f'<tspan x="{nx + 58}" dy="{dy}">{_ESC(line_txt)}</tspan>')
                node_svg.append(
                    f'<text x="{nx + 58}" y="{title_y + 16}" fill="{pal["node_sub"]}" '
                    f'font-family="monospace" font-size="9.5">{"".join(tspans)}</text>'
                )

            ny += nh + node_gap

    # 4. Route edges cleanly with separated pill zones, non-crossing X-lanes & vertical pill collision avoidance
    path_svg: List[str] = []
    pill_items: List[Dict[str, Any]] = []
    gutter_plan: Dict[int, Dict[str, Any]] = {}
    for g_slot, e_idxs in edges_per_gutter.items():
        srcs = {str(edges[i].get("from") or "") for i in e_idxs}
        dsts = {str(edges[i].get("to") or "") for i in e_idxs}
        fan_out = len(dsts) > len(srcs)

        def _span_key(ei: int) -> Tuple[int, int]:
            sp = pos[str(edges[ei].get("from") or "")]
            dp = pos[str(edges[ei].get("to") or "")]
            dy = abs((sp[1] + sp[3] // 2) - (dp[1] + dp[3] // 2))
            return (-dy if fan_out else dy, ei)

        ordered = sorted(e_idxs, key=_span_key)
        gutter_plan[g_slot] = {
            "fan_out": fan_out,
            "lane_of": {ei: rank for rank, ei in enumerate(ordered)},
            "count": max(1, len(ordered)),
            "max_pw": gutter_max_pill[g_slot],
        }

    for e_idx, e in enumerate(edges):
        s_pos = pos.get(str(e.get("from") or ""))
        d_pos = pos.get(str(e.get("to") or ""))
        if not s_pos or not d_pos:
            continue
        sx, sy, sw, sh, sg = s_pos
        dx, dy, dw, dh, dg = d_pos
        cy1 = sy + sh // 2
        cy2 = dy + dh // 2
        dashed = ' stroke-dasharray="5,4"' if e.get("dashed") or e.get("style") == "dashed" else ""
        lbl = str(e.get("label") or "").strip()

        if sg == dg:
            mid_x = sx - 16 - ((e_idx % 3) * 8)
            d_attr = f"M {sx} {cy1} H {mid_x} V {cy2} H {dx - 4}"
            lbl_x, lbl_y = mid_x, (cy1 + cy2) // 2
        elif abs(dg - sg) == 1:
            g_slot = min(sg, dg)
            g_left = col_x[g_slot] + col_widths[g_slot]
            g_right = col_x[g_slot + 1]
            plan = gutter_plan[g_slot]
            fan_out = plan["fan_out"]
            lane_count = plan["count"]
            lane_idx = plan["lane_of"].get(e_idx, 0)
            max_pw = plan["max_pw"]
            pill_zone = (max_pw + 26) if max_pw else 0

            if fan_out:
                t_left = g_left + 14
                t_right = max(t_left + 12, g_right - pill_zone - 14)
                lbl_x = g_right - 14 - (max_pw // 2 if max_pw else 0)
                lbl_y = cy2 if (lane_count > 1 or abs(cy1 - cy2) > 28) else (cy1 + cy2) // 2
            else:
                t_left = min(g_right - 26, g_left + pill_zone + 14)
                t_right = max(t_left + 12, g_right - 14)
                lbl_x = g_left + 14 + (max_pw // 2 if max_pw else 0)
                lbl_y = cy1 if (lane_count > 1 or abs(cy1 - cy2) > 28) else (cy1 + cy2) // 2

            mid_x = t_left + (
                (t_right - t_left) // 2 if lane_count == 1 else int(lane_idx * (t_right - t_left) / (lane_count - 1))
            )

            if dg > sg:
                x1, x2 = sx + sw, dx - 5
            else:
                x1, x2 = sx, dx + dw + 5
            d_attr = f"M {x1} {cy1} H {mid_x} V {cy2} H {x2}"
        else:
            corridor_y = pad_y + max_group_content_h + 18 + (e_idx % 2) * 14
            x1 = sx + sw if dg > sg else sx
            x2 = dx - 5 if dg > sg else dx + dw + 5
            exit_x = x1 + (18 if dg > sg else -18)
            enter_x = x2 + (-18 if dg > sg else 18)
            d_attr = f"M {x1} {cy1} H {exit_x} V {corridor_y} H {enter_x} V {cy2} H {x2}"
            lbl_x, lbl_y = (exit_x + enter_x) // 2, corridor_y

        path_svg.append(
            f'<path d="{d_attr}" fill="none" stroke="{pal["edge_col"]}" stroke-width="1.9"{dashed} marker-end="url(#kb-arrow)" />'
        )
        if lbl:
            pw = max(62, len(lbl) * 6.8 + 20)
            pill_items.append({"lbl": lbl, "cx": lbl_x, "cy": lbl_y, "w": int(pw), "h": 20})

    # Resolve any overlapping label pills vertically (guaranteed non-overlapping)
    pill_items.sort(key=lambda p: (p["cx"] // 40, p["cy"]))
    placed: List[Dict[str, Any]] = []
    for p in pill_items:
        for _ in range(12):
            hit = False
            for o in placed:
                if abs(p["cx"] - o["cx"]) < (p["w"] + o["w"]) / 2 + 6 and abs(p["cy"] - o["cy"]) < 24:
                    p["cy"] = o["cy"] + 25
                    hit = True
                    break
            if not hit:
                break
        placed.append(p)

    pill_svg: List[str] = []
    for p in placed:
        px = int(p["cx"] - p["w"] / 2)
        py = int(p["cy"] - p["h"] / 2)
        pill_svg.append(
            f'<g class="kb-edge-pill">'
            f'<rect x="{px}" y="{py}" width="{p["w"]}" height="{p["h"]}" rx="5" '
            f'fill="{pal["pill_bg"]}" stroke="{pal["pill_border"]}" stroke-width="1.1" />'
            f'<text x="{p["cx"]}" y="{py + 13.5}" text-anchor="middle" fill="{pal["pill_text"]}" '
            f'font-family="monospace" font-size="10.5" font-weight="600">{_ESC(p["lbl"])}</text>'
            f'</g>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" '
        f'width="100%" class="sd-svg kb-stack-svg" role="img" aria-label="{_ESC(str(spec.get("title") or "Architecture Stack Diagram"))}">'
        f'<defs>'
        f'<pattern id="kb-grid" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.5" cy="1.5" r="0.9" fill="{pal["grid_dot"]}" opacity="0.55" />'
        f'</pattern>'
        f'<marker id="kb-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
        f'<path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="{pal["edge_col"]}" />'
        f'</marker>'
        f'</defs>'
        f'<rect width="{total_w}" height="{total_h}" fill="{pal["bg"]}" />'
        f'<rect width="{total_w}" height="{total_h}" fill="url(#kb-grid)" />'
        + "".join(group_svg)
        + "".join(node_svg)
        + "".join(path_svg)
        + "".join(pill_svg)
        + "</svg>"
    )


def render_stack_diagram_fragment(spec: Dict[str, Any], board: Optional[Path] = None) -> str:
    """Wrap the orthogonal SVG in a strict-CSP light-default interactive `.sd-frame`."""
    title = _ESC(str(spec.get("title") or "Architecture Stack Diagram"))
    svg = render_stack_diagram_svg(spec, board=board, theme="css")
    return (
        '<div class="sd-frame" data-sd-theme="light">\n'
        '  <div class="sd-toolbar">\n'
        f'    <span>stack-diagram &middot; {title}</span>\n'
        '    <button type="button" class="hw-btn sd-theme-toggle">Dark Graph</button>\n'
        '  </div>\n'
        f'{svg}\n'
        '</div>\n'
    )


def render_stack_diagram_card(spec: Dict[str, Any], board: Optional[Path] = None) -> str:
    """Alias for `render_stack_diagram_fragment` preserving v5.2.0 API callers."""
    return render_stack_diagram_fragment(spec, board=board)
