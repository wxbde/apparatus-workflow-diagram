"""Experimental apparatus / process flowchart / technical roadmap diagram library.

Turns a structured `spec` into an editable SVG (text as <text>), an embedded-font
PDF, a high-DPI PNG, a glyph map linking every node and edge back to its source,
and a real-evidence validation layer.

The single source of truth is a `spec` dict (see SKILL.md Step 1). Three figure
kinds are supported, chosen by `figure_type`:

  * "apparatus"  — equipment / instrument / component / material nodes,
                   connect / flow / split / merge / recycle / waste relations,
                   laid out left-to-right along the material path.
  * "flowchart"  — numbered step nodes, sequence / branch / loop relations,
                   laid out top-to-bottom with step numbers.
  * "roadmap"    — stage / milestone / method / target / input-output nodes,
                   dependency / sequence relations, stages left-to-right.
  * "chart"      — bar / line / scatter from tabular source data (reused).

Every glyph carries a `source` (file + quote) or an explicit inferred marker.
"""

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.patches import (Rectangle, FancyBboxPatch, Ellipse, Circle,
                                RegularPolygon, FancyArrowPatch, Polygon)  # noqa: E402

__version__ = "0.10.0"

# --------------------------------------------------------------------------- #
# Semantic tables
# --------------------------------------------------------------------------- #

# entity kind -> shape + fill + stroke + italic + legend gloss
ENTITY_TYPES: Dict[str, Dict[str, Any]] = {
    "equipment":   {"shape": "rounded_rect", "fill": "#eaf2fb", "stroke": "#2c5f8a",
                    "italic": False, "gloss": "equipment / unit"},
    "instrument":  {"shape": "rect",         "fill": "#eafaf1", "stroke": "#1e8449",
                    "italic": False, "gloss": "instrument"},
    "component":   {"shape": "circle",       "fill": "#fef9e7", "stroke": "#b7950b",
                    "italic": False, "gloss": "component / port"},
    "material":    {"shape": "ellipse",      "fill": "#fdeaea", "stroke": "#b03a2e",
                    "italic": False, "gloss": "material"},
    "waste":       {"shape": "ellipse",      "fill": "#f2f3f4", "stroke": "#5d6d7e",
                    "italic": False, "gloss": "waste / effluent"},
    "energy":      {"shape": "ellipse",      "fill": "#fef9e7", "stroke": "#b7950b",
                    "italic": False, "gloss": "energy / heat"},
    "stage":       {"shape": "rounded_rect", "fill": "#f5eef8", "stroke": "#6c3483",
                    "italic": False, "gloss": "stage"},
    "milestone":   {"shape": "diamond",      "fill": "#fdf2e9", "stroke": "#a04000",
                    "italic": False, "gloss": "milestone"},
    "method":      {"shape": "rect",         "fill": "#eafaf1", "stroke": "#117864",
                    "italic": False, "gloss": "method"},
    "target":      {"shape": "ellipse",      "fill": "#fdeaea", "stroke": "#b03a2e",
                    "italic": False, "gloss": "target / outcome"},
    "input":       {"shape": "parallelogram", "fill": "#fef9e7", "stroke": "#b7950b",
                    "italic": False, "gloss": "input"},
    "output":      {"shape": "parallelogram", "fill": "#fef9e7", "stroke": "#b7950b",
                    "italic": False, "gloss": "output"},
    "decision":    {"shape": "diamond",      "fill": "#fdf2e9", "stroke": "#a04000",
                    "italic": False, "gloss": "decision"},
    "step":        {"shape": "rounded_rect", "fill": "#eaf2fb", "stroke": "#2c5f8a",
                    "italic": False, "gloss": "step"},
}

# relation kind -> endpoint + linestyle + gloss (endpoint: arrow/tbar/none)
RELATION_TYPES: Dict[str, Dict[str, str]] = {
    "connect":    {"endpoint": "none",  "linestyle": "solid",  "gloss": "connects"},
    "flow":       {"endpoint": "arrow", "linestyle": "solid",  "gloss": "flows to"},
    "split":      {"endpoint": "arrow", "linestyle": "solid",  "gloss": "splits"},
    "merge":      {"endpoint": "arrow", "linestyle": "solid",  "gloss": "merges"},
    "recycle":    {"endpoint": "arrow", "linestyle": "dashed", "gloss": "recycles"},
    "waste_out":  {"endpoint": "arrow", "linestyle": "solid",  "gloss": "discharges"},
    "sequence":   {"endpoint": "arrow", "linestyle": "solid",  "gloss": "then"},
    "branch":     {"endpoint": "arrow", "linestyle": "solid",  "gloss": "branches"},
    "loop":       {"endpoint": "arrow", "linestyle": "dashed", "gloss": "loops back"},
    "dependency": {"endpoint": "arrow", "linestyle": "dashed", "gloss": "depends on"},
    "signal":     {"endpoint": "arrow", "linestyle": "dotted", "gloss": "signals"},
    "unknown":    {"endpoint": "arrow", "linestyle": "dashed", "gloss": "uncertain"},
}

# group field name per figure kind (compartments-like grouping)
GROUP_KEY = {"apparatus": "zones", "flowchart": "phases", "roadmap": "stages"}

PLACEHOLDER_TOKENS = ("lorem", "placeholder", "xxx", "???", "待填", "todo", "fixme")


# --------------------------------------------------------------------------- #
# Fonts, style, helpers
# --------------------------------------------------------------------------- #

def find_cjk_font() -> Optional[str]:
    candidates = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
                  "Source Han Sans CN", "WenQuanYi Micro Hei", "Arial Unicode MS"]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            return name
    for f in fm.fontManager.ttflist:
        if any(k in f.name for k in ("CJK", "Hei", "Song", "YaHei")):
            return f.name
    return None


def apply_style(style: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    base = {
        "font": {"family": "sans-serif", "size": 10},
        "entity": {"width": 200, "height": 56, "rx": 10},
        "line": {"width": 2.0},
        "figure": {"dpi": 300, "transparent": False},
        "legend": {"show": True},
        "save": {"svg_fonttype": "none", "pdf_fonttype": 42},
    }
    if not style:
        return base
    for k, v in style.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            base[k].update(v)
        else:
            base[k] = v
    return base


MAX_NODE_W = 460.0
LINE_H = 50.0  # vertical space per wrapped line at fs=10 (=1.2× font height, scales with fs)


def _text_width(label: Any, fs: int) -> float:
    """Measured text width in data units. CJK glyphs are full-width (≈1 em);
    ASCII averages ≈0.57 em. em = fontsize points × (300/72) data units."""
    em = fs * (300.0 / 72.0)
    total = 0.0
    for ch in str(label):
        total += em if ord(ch) > 0x2E80 else 0.57 * em
    return total


def _label_lines(label: Any, fs: int, max_w: float = MAX_NODE_W):
    """Wrap a label into lines that each fit within max_w (width-based).
    An explicit newline is preserved as a hard line break."""
    label = str(label)
    avail = max_w - 30.0
    out: List[str] = []
    for segment in label.split("\n"):
        if _text_width(segment, fs) <= avail:
            out.append(segment)
            continue
        words = segment.split()
        lines, cur = [], ""
        for w in words:
            candidate = (cur + " " + w) if cur else w
            if _text_width(candidate, fs) <= avail:
                cur = candidate
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        out.extend(lines or [segment])
    return out or [label]


def _label_metrics(label: Any, fs: int, left_margin: float = 0.0) -> Tuple[float, float]:
    """(node width, node height) that fits the (possibly wrapped) label.
    `left_margin` reserves width for a left badge (flowchart step number)."""
    label = str(label)
    avail = MAX_NODE_W - left_margin
    lines = _label_lines(label, fs, max_w=avail)
    w = min(MAX_NODE_W, max(60.0, _text_width(label, fs) + 30.0 + left_margin))
    line_h = LINE_H * (fs / 10.0)
    h = max(56.0, len(lines) * line_h + 16.0)
    return w, h


def _shape_patch(shape: str, x: float, y: float, ew: float, eh: float,
                 fill: str, stroke: str, rx: float):
    if shape == "circle":
        return Circle((x + ew / 2, y + eh / 2), min(ew, eh) / 2,
                      fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
    if shape == "ellipse":
        return Ellipse((x + ew / 2, y + eh / 2), ew, eh,
                       fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
    if shape == "diamond":
        pts = [(x + ew / 2, y), (x + ew, y + eh / 2),
               (x + ew / 2, y + eh), (x, y + eh / 2)]
        return Polygon(pts, closed=True, facecolor=fill, edgecolor=stroke,
                       lw=1.5, zorder=3)
    if shape == "parallelogram":
        skew = min(ew, eh) * 0.45
        pts = [(x + skew, y), (x + ew, y), (x + ew - skew, y + eh), (x, y + eh)]
        return Polygon(pts, closed=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
    if shape in ("rounded_rect", "step"):
        return FancyBboxPatch((x, y), ew, eh, boxstyle=f"round,pad=0,rounding_size={rx}",
                              fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
    return Rectangle((x, y), ew, eh, fill=True, facecolor=fill, edgecolor=stroke,
                     lw=1.5, zorder=3)


# --------------------------------------------------------------------------- #
# Layout
# --------------------------------------------------------------------------- #

def layout(spec: Dict[str, Any]) -> Tuple[Dict[str, Tuple[float, float]], Dict[str, Dict[str, float]], Dict[str, float], Dict[str, float]]:
    """Return (positions, group_boxes, widths, heights). Groups run left->right;
    members stack vertically inside each group. Explicit x/y always wins."""
    style = apply_style(spec.get("style"))
    ew, eh = style["entity"]["width"], style["entity"]["height"]
    fs = style["font"]["size"]
    entities = spec.get("entities") or []
    ftype = spec.get("figure_type", "apparatus")
    gkey = GROUP_KEY.get(ftype, "zones")
    groups = spec.get(gkey) or []
    if not groups:
        groups = sorted({e.get("group", "main") for e in entities}) or ["main"]

    # per-entity width/height: box must fit its (wrapped) label
    widths: Dict[str, float] = {}
    heights: Dict[str, float] = {}
    for e in entities:
        is_step = ftype == "flowchart" and e.get("type") == "step"
        margin = 36.0 if is_step else 0.0
        w, h = _label_metrics(e.get("label", e["id"]), fs, left_margin=margin)
        widths[e["id"]] = max(ew, w)
        heights[e["id"]] = max(eh, h)

    pos: Dict[str, Tuple[float, float]] = {}
    boxes: Dict[str, Dict[str, float]] = {}
    gap_y = 30
    x = 70
    explicit = lambda e: isinstance(e.get("x"), (int, float)) and isinstance(e.get("y"), (int, float))
    # first pass: group boxes and node positions, top-aligned
    for g in groups:
        members = [e for e in entities if e.get("group", "main") == g]
        n = max(1, len(members))
        bw = max([widths.get(e["id"], ew) for e in members] or [ew]) + 80
        bh = sum(heights.get(e["id"], eh) for e in members) + (n - 1) * gap_y + 60
        boxes[g] = {"x": x, "y": 70, "w": bw, "h": bh, "_members": [e["id"] for e in members]}
        y_cursor = 70 + 40
        for e in members:
            w = widths[e["id"]]
            h = heights[e["id"]]
            if explicit(e):
                pos[e["id"]] = (float(e["x"]), float(e["y"]))
            else:
                pos[e["id"]] = (x + (bw - w) / 2, y_cursor)
            y_cursor += h + gap_y
        x += bw + 60
    # second pass: vertically centre each group around the tallest group so a
    # short group's nodes sit near the middle of its neighbours (shorter edges,
    # fewer diagonal crossings)
    if boxes:
        max_h = max(b["h"] for b in boxes.values())
        for g, b in boxes.items():
            shift = (max_h - b["h"]) / 2
            b["y"] = 70 + shift
            for eid in b.get("_members", []):
                e = next((e for e in entities if e["id"] == eid), None)
                if e and not explicit(e):
                    px, py = pos[eid]
                    pos[eid] = (px, py + shift)
            b.pop("_members", None)
    return pos, boxes, widths, heights


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

_GLYPHS: List[Dict[str, Any]] = []


def _reset_glyphs() -> None:
    _GLYPHS.clear()


def _set_rc(style: Dict[str, Any]) -> None:
    cjk = find_cjk_font()
    if cjk:
        plt.rcParams["font.sans-serif"] = [cjk, "DejaVu Sans"]
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["svg.fonttype"] = style["save"]["svg_fonttype"]
    plt.rcParams["pdf.fonttype"] = style["save"]["pdf_fonttype"]
    plt.rcParams["svg.hashsalt"] = "apparatus-diagram"


def _edge(x1, y1, x2, y2, offset: float) -> Tuple[float, float]:
    dx, dy = x2 - x1, y2 - y1
    L = float(np.hypot(dx, dy)) or 1.0
    return x2 - dx / L * offset, y2 - dy / L * offset


def _node_radius(w: float, h: float, dx: float, dy: float) -> float:
    """Distance from a w×h rectangle's centre to its boundary along (dx,dy)."""
    a, b = w / 2.0, h / 2.0
    denom = float(np.hypot(b * dx, a * dy))
    if denom == 0:
        return 0.0
    return (a * b) / denom


def render_figure(spec: Dict[str, Any], out_dir: str, base_name: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Render apparatus / flowchart / roadmap; return (svg_path, glyphs)."""
    _reset_glyphs()
    style = apply_style(spec.get("style"))
    _set_rc(style)
    fs = style["font"]["size"]
    ew, eh = style["entity"]["width"], style["entity"]["height"]
    rx = style["entity"]["rx"]
    dpi = style["figure"]["dpi"]
    ftype = spec.get("figure_type", "apparatus")

    pos, boxes, widths, heights = layout(spec)
    entities = spec.get("entities") or []
    relations = spec.get("relations") or []
    ebyid = {e["id"]: e for e in entities}

    right = max((b["x"] + b["w"] for b in boxes.values()), default=760)
    bottom = max((b["y"] + b["h"] for b in boxes.values()), default=500)
    legend_col = 300 if (relations or entities) else 0
    width = right + 60 + legend_col
    height = bottom + 140

    fig, ax = plt.subplots(figsize=(width / dpi, height / dpi), dpi=dpi)
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_aspect("equal")
    ax.axis("off")

    # group boxes
    for g, b in boxes.items():
        ax.add_patch(Rectangle((b["x"], b["y"]), b["w"], b["h"], fill=False,
                               edgecolor="#95a5a6", lw=1, ls=(0, (5, 4)), zorder=0))
        ax.text(b["x"] + 8, b["y"] + 16, g, fontsize=fs - 1, color="#566573",
                ha="left", va="center")

    # relations first (under nodes)
    for i, r in enumerate(relations):
        frm, to = r.get("from"), r.get("to")
        if frm not in pos or to not in pos:
            continue
        c1, c2 = pos[frm], pos[to]
        rt = RELATION_TYPES.get(r.get("type", "unknown"), RELATION_TYPES["unknown"])
        direction = r.get("direction", "forward")
        if direction == "backward":
            c1, c2 = c2, c1
        color = r.get("color", "#333333")
        lw = style["line"]["width"]
        ls = ":" if rt["linestyle"] == "dashed" else ("-." if rt["linestyle"] == "dotted" else "-")
        if r.get("evidence") in ("uncertain", "inferred"):
            ls = ":"
        endpoint = rt["endpoint"]

        # node centers (per-entity size) and edge endpoints on node boundaries
        h1 = heights.get(frm, eh)
        h2 = heights.get(to, eh)
        n1 = (pos[frm][0] + widths.get(frm, ew) / 2, pos[frm][1] + h1 / 2)
        n2 = (pos[to][0] + widths.get(to, ew) / 2, pos[to][1] + h2 / 2)
        dx, dy = n2[0] - n1[0], n2[1] - n1[1]
        L = float(np.hypot(dx, dy)) or 1.0
        ux, uy = dx / L, dy / L
        r1 = _node_radius(widths.get(frm, ew), h1, dx, dy)
        r2 = _node_radius(widths.get(to, ew), h2, dx, dy)
        pad = 12.0 if endpoint != "none" else 4.0
        ex1, ey1 = n1[0] + ux * (r1 + 4), n1[1] + uy * (r1 + 4)
        ex2, ey2 = n2[0] - ux * (r2 + pad), n2[1] - uy * (r2 + pad)

        if endpoint == "arrow":
            arrowstyle = "<|-|>" if direction == "bidirectional" else "-|>"
            ax.add_patch(FancyArrowPatch((ex1, ey1), (ex2, ey2), arrowstyle=arrowstyle,
                                         mutation_scale=15, color=color, lw=lw, ls=ls, zorder=1))
        else:  # none (plain connection)
            ax.plot([ex1, ex2], [ey1, ey2], color=color, lw=lw, ls=ls, zorder=1)

        _GLYPHS.append({"glyph_id": r.get("id", f"r{i}"), "kind": "relation",
                        "from": frm, "to": to, "type": r.get("type"),
                        "direction": direction, "evidence": r.get("evidence"),
                        "source": dict(r.get("source") or {}) or {"inferred": True},
                        "encoding": {"endpoint": endpoint, "linestyle": rt["linestyle"]}})

    # entities
    for i, e in enumerate(entities):
        x, y = pos[e["id"]]
        w = widths.get(e["id"], ew)
        h = heights.get(e["id"], eh)
        t = ENTITY_TYPES.get(e.get("type", "equipment"), ENTITY_TYPES["equipment"])
        shape = e.get("shape") or t["shape"]
        fill = e.get("color") or t["fill"]
        stroke = t["stroke"]
        ax.add_patch(_shape_patch(shape, x, y, w, h, fill, stroke, rx))
        italic = "italic" if t.get("italic") else "normal"
        is_step = ftype == "flowchart" and e.get("type") == "step"
        wrap_w = MAX_NODE_W - 36 if is_step else MAX_NODE_W
        lines = _label_lines(e.get("label", e["id"]), fs, max_w=wrap_w)
        line_h = LINE_H * (fs / 10.0)
        cy0 = y + h / 2 - (len(lines) - 1) * line_h / 2
        if is_step:
            # numbered step: badge on the left edge, text left-aligned after it
            num = str(e.get("step_number") or (i + 1))
            bx, by = x + 16, y + h / 2
            ax.add_patch(Circle((bx, by), 11, fill=True, facecolor="#2c3e50",
                                edgecolor="none", zorder=5))
            ax.text(bx, by, num, fontsize=fs - 1, color="white",
                    ha="center", va="center", zorder=6)
            text_x, text_ha = x + 36, "left"
        else:
            text_x, text_ha = x + w / 2, "center"
        for j, ln in enumerate(lines):
            ax.text(text_x, cy0 + j * line_h, ln, fontsize=fs,
                    style=italic, ha=text_ha, va="center", zorder=4)
        _GLYPHS.append({"glyph_id": e["id"], "kind": "entity", "type": e.get("type"),
                        "label": e.get("label", e["id"]), "group": e.get("group", "main"),
                        "source": dict(e.get("source") or {}) or {"inferred": True},
                        "encoding": {"shape": shape, "fill": fill}})

    if style["legend"].get("show", True) and (relations or entities):
        _draw_legend(ax, relations, entities, right + 60, fs, spec.get("legend", {}))

    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    fig.savefig(svg_path, format="svg")
    fig.savefig(os.path.join(out_dir, f"{base_name}.pdf"), format="pdf")
    fig.savefig(os.path.join(out_dir, f"{base_name}.png"), dpi=dpi)
    plt.close(fig)
    _inject_svg_layers(svg_path, base_name,
                       {"groups": len(boxes), "entities": len(entities),
                        "relations": len(relations)})
    return svg_path, _GLYPHS


def _inject_svg_layers(svg_path: str, base_name: str, counts: Dict[str, int]) -> None:
    """Annotate the SVG with a layer manifest so reviewers can see the figure's
    layers (groups / entities / relations) and the authoritative layered source."""
    with open(svg_path, encoding="utf-8") as fh:
        svg = fh.read()
    manifest = (f"<!-- figure-layers: groups={counts.get('groups', 0)} "
                f"entities={counts.get('entities', 0)} relations={counts.get('relations', 0)}; "
                f"layered source: {base_name}_spec.json (edit a label/shape/edge and re-run) -->")
    if "<metadata" in svg:
        svg = svg.replace("<metadata", manifest + "\n<metadata", 1)
    else:
        svg = svg.replace("<svg", "<svg\n" + manifest, 1)
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(svg)


def _draw_legend(ax, relations, entities, x0: float, fs: int, cfg: Dict[str, Any]) -> None:
    cfg = cfg or {}
    used_rels = {}
    for r in relations:
        t = r.get("type", "unknown")
        used_rels.setdefault(t, RELATION_TYPES.get(t, RELATION_TYPES["unknown"])["gloss"])
    used_ent = {}
    for e in entities:
        t = e.get("type", "equipment")
        used_ent.setdefault(t, ENTITY_TYPES.get(t, ENTITY_TYPES["equipment"])["gloss"])
    y = 30
    ax.text(x0, y, "Legend", fontsize=fs, fontweight="bold", color="#333333")
    y += 52
    for t, gloss in sorted(used_rels.items()):
        rt = RELATION_TYPES.get(t, RELATION_TYPES["unknown"])
        ls = ":" if rt["linestyle"] == "dashed" else ("-." if rt["linestyle"] == "dotted" else "-")
        if rt["endpoint"] == "arrow":
            a = FancyArrowPatch((x0, y), (x0 + 46, y), arrowstyle="-|>", mutation_scale=12,
                                color="#333333", lw=1.5, ls=ls)
        else:
            a = FancyArrowPatch((x0, y), (x0 + 46, y), arrowstyle="-", color="#333333", lw=1.5, ls=ls)
        ax.add_patch(a)
        ax.text(x0 + 56, y, gloss, fontsize=fs - 3, color="#333333", va="center")
        y += 44
    y += 8
    ax.text(x0, y, "Node shapes", fontsize=fs - 1, fontweight="bold", color="#333333")
    y += 40
    for t, gloss in sorted(used_ent.items()):
        info = ENTITY_TYPES.get(t, ENTITY_TYPES["equipment"])
        shape = info["shape"]
        if shape == "circle":
            ax.add_patch(Circle((x0 + 9, y), 7.5, fill=True, facecolor=info["fill"],
                                edgecolor=info["stroke"], lw=1.2))
        elif shape == "ellipse":
            ax.add_patch(Ellipse((x0 + 9, y), 22, 14, fill=True, facecolor=info["fill"],
                                 edgecolor=info["stroke"], lw=1.2))
        elif shape == "diamond":
            ax.add_patch(RegularPolygon((x0 + 9, y), 4, radius=9, orientation=np.pi / 4,
                                        fill=True, facecolor=info["fill"],
                                        edgecolor=info["stroke"], lw=1.2))
        elif shape == "parallelogram":
            ax.add_patch(Polygon([(x0, y + 7), (x0 + 5, y - 7), (x0 + 18, y - 7), (x0 + 13, y + 7)],
                                 closed=True, facecolor=info["fill"], edgecolor=info["stroke"], lw=1.2))
        elif shape in ("rounded_rect", "step"):
            ax.add_patch(FancyBboxPatch((x0, y - 7), 18, 14, boxstyle="round,pad=0,rounding_size=4",
                                        fill=True, facecolor=info["fill"], edgecolor=info["stroke"], lw=1.2))
        else:
            ax.add_patch(Rectangle((x0, y - 7), 18, 14, fill=True, facecolor=info["fill"],
                                   edgecolor=info["stroke"], lw=1.2))
        ax.text(x0 + 24, y, gloss, fontsize=fs - 4, color="#333333", va="center")
        y += 36


# --------------------------------------------------------------------------- #
# Chart support (reused)
# --------------------------------------------------------------------------- #

def _inline_table(data: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """Turn an inline data spec (rows/values) into a list of row dicts."""
    rows = data.get("rows")
    values = data.get("values")
    if rows is None and values is not None:
        rows = values
    if rows is None:
        return None
    if isinstance(rows, dict):
        # {"col": [v1, v2, ...]} form: broadcast to rows
        cols = {k: (v if isinstance(v, list) else [v]) for k, v in rows.items()}
        n = max((len(v) for v in cols.values()), default=0)
        return [dict(zip(cols.keys(), (v[i] if i < len(v) else None for v in cols.values())))
                for i in range(n)]
    if not isinstance(rows, list) or not rows:
        return []
    if all(isinstance(r, dict) for r in rows):
        return [dict(r) for r in rows]
    # list-of-lists: first row is the header if it looks like strings
    if all(isinstance(r, (list, tuple)) for r in rows):
        headers = [str(h) for h in rows[0]]
        return [dict(zip(headers, [v for v in r])) for r in rows[1:]]
    return []


def _get_table(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Read the chart data from an inline spec or a file."""
    if isinstance(data, dict) and ("rows" in data or "values" in data):
        return _inline_table(data) or []
    path = data.get("path") if isinstance(data, dict) else data
    if not path:
        raise ValueError("chart data needs a path or inline rows/values")
    return load_table(path, data.get("sheet") if isinstance(data, dict) else None)


def _num(v: Any) -> Optional[float]:
    """Coerce a cell to float, returning None for null/empty/non-numeric."""
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_table(path: str, sheet: Optional[str] = None) -> List[Dict[str, Any]]:
    import csv
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        data = json.load(open(path, encoding="utf-8"))
        return data if isinstance(data, list) else data.get("rows", [])
    if ext in (".xlsx", ".xlsm", ".xls"):
        try:
            import openpyxl  # type: ignore
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            ws = wb[sheet] if sheet else wb.worksheets[0]
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                return []
            headers = [str(h) if h is not None else "" for h in rows[0]]
            return [dict(zip(headers, [v for v in r])) for r in rows[1:]]
        except ImportError:
            try:
                import pandas as pd  # type: ignore
                df = pd.read_excel(path, sheet_name=sheet or 0)
                return df.to_dict("records")
            except ImportError:
                raise RuntimeError("reading .xlsx needs openpyxl or pandas; transcribe to CSV first")
    delim = "\t" if ext in (".tsv", ".txt") else ","
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [dict(r) for r in csv.DictReader(fh, delimiter=delim)]


def render_bar_chart(spec: Dict[str, Any], out_dir: str, base_name: str) -> Tuple[str, List[Dict[str, Any]], List[float]]:
    _reset_glyphs()
    _set_rc(apply_style(spec.get("style")))
    table = _get_table(spec.get("data") or {})
    data_ref = spec["data"].get("path") if isinstance(spec.get("data"), dict) else None
    xcol = spec.get("x", {}).get("column")
    ycol = spec.get("y", {}).get("column")
    if not xcol or not ycol:
        raise ValueError("bar chart spec needs x.column and y.column")
    if table:
        keys = set(table[0].keys())
        missing = [c for c in (xcol, ycol) if c not in keys]
        if missing:
            raise ValueError(f"chart column(s) not in data: {missing}; available: {sorted(keys)}")
    labels = [str(r.get(xcol, "")) for r in table]
    raw_values = [_num(r.get(ycol)) for r in table]
    values = [v if v is not None else float("nan") for v in raw_values]
    err = spec.get("error") or {}
    errcol = err.get("column")
    errors = [_num(r.get(errcol)) for r in table] if errcol else None

    fig, ax = plt.subplots(figsize=tuple(spec.get("figsize", [4.5, 3.2])))
    bars = ax.bar(labels, values, yerr=errors, capsize=4, color="#4477aa",
                  error_kw={"elinewidth": 1.4})
    ax.set_xlabel((spec.get("x") or {}).get("label", xcol))
    ylabel = (spec.get("y") or {}).get("label", ycol)
    if (spec.get("y") or {}).get("unit"):
        ylabel += f" ({spec['y']['unit']})"
    ax.set_ylabel(ylabel)
    ax.set_title(spec.get("title", ""))
    fig.tight_layout()

    glyphs = [{"glyph_id": f"bar_{i}", "kind": "bar", "series": str(r.get(xcol, "")),
               "source": {"file": data_ref or "inline", "column": ycol, "row": i,
                          "value": raw_values[i], "error": errors[i] if errors else None,
                          "error_kind": err.get("kind") if errors else None},
               "encoding": {"x": str(r.get(xcol, "")), "height": values[i]}}
              for i, r in enumerate(table)]

    sig_specs = spec.get("significance") or []
    if sig_specs:
        bar_x = {str(lbl): float(b.get_x()) + float(b.get_width()) / 2 for lbl, b in zip(labels, bars)}
        top = max(values + (errors or [0]))
        # bracket spacing scales with the data range, so small values don't push
        # the brackets far above the bars (and don't blow up the y-axis)
        step = max(top * 0.15, 0.3)
        bracket_h = max(step * 0.4, 0.15)
        for i, s in enumerate(sig_specs):
            between = s.get("between") or s.get("pair") or []
            if len(between) == 2 and str(between[0]) in bar_x and str(between[1]) in bar_x:
                x1, x2 = bar_x[str(between[0])], bar_x[str(between[1])]
                y0 = top + step * (i + 1)
                ax.plot([x1, x1, x2, x2], [y0, y0 + bracket_h, y0 + bracket_h, y0],
                        color="#333333", lw=1.2)
                ax.text((x1 + x2) / 2, y0 + bracket_h, s.get("label", "*"),
                        ha="center", va="bottom", fontsize=10)
                src = dict(s.get("source") or {})
                if s.get("p") is not None:
                    src.setdefault("p", s.get("p"))
                glyphs.append({"glyph_id": f"sig_{i}", "kind": "significance",
                               "series": f"{between[0]} vs {between[1]}",
                               "source": src, "p": s.get("p"),
                               "encoding": {"between": between, "label": s.get("label", "*")}})
    bar_heights = [float(b.get_height()) for b in bars]
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    fig.savefig(svg_path, format="svg")
    fig.savefig(os.path.join(out_dir, f"{base_name}.pdf"), format="pdf")
    fig.savefig(os.path.join(out_dir, f"{base_name}.png"), dpi=300)
    plt.close(fig)
    _inject_svg_layers(svg_path, base_name,
                       {"bars": len(bars),
                        "significance": sum(1 for g in glyphs if g.get("kind") == "significance")})
    return svg_path, glyphs, bar_heights


def render_line_chart(spec: Dict[str, Any], out_dir: str, base_name: str) -> Tuple[str, List[Dict[str, Any]], Optional[List[float]]]:
    _reset_glyphs()
    _set_rc(apply_style(spec.get("style")))
    table = _get_table(spec.get("data") or {})
    data_ref = spec["data"].get("path") if isinstance(spec.get("data"), dict) else None
    xcol = spec.get("x", {}).get("column")
    ycol = spec.get("y", {}).get("column")
    if not xcol or not ycol:
        raise ValueError("line chart spec needs x.column and y.column")
    if table:
        keys = set(table[0].keys())
        missing = [c for c in (xcol, ycol) if c not in keys]
        if missing:
            raise ValueError(f"chart column(s) not in data: {missing}; available: {sorted(keys)}")
    x_raw = [r.get(xcol, "") for r in table]
    try:
        xs = [float(x or 0) for x in x_raw]
        categorical = False
    except (TypeError, ValueError):
        xs = [float(i) for i in range(len(x_raw))]
        categorical = True
    raw_ys = [_num(r.get(ycol)) for r in table]
    ys = [y if y is not None else float("nan") for y in raw_ys]
    err = spec.get("error") or {}
    errcol = err.get("column")
    yerr = [_num(r.get(errcol)) for r in table] if errcol else None

    is_scatter = (spec.get("chart_type") or "").lower() == "scatter"
    fig, ax = plt.subplots(figsize=tuple(spec.get("figsize", [4.5, 3.2])))
    ax.errorbar(xs, ys, yerr=yerr, marker="o", linestyle="none" if is_scatter else "-",
                capsize=3, color="#4477aa", markersize=5, linewidth=1.6)
    if categorical:
        ax.set_xticks(xs)
        ax.set_xticklabels([str(x) for x in x_raw])
    ax.set_xlabel((spec.get("x") or {}).get("label", xcol))
    ylabel = (spec.get("y") or {}).get("label", ycol)
    if (spec.get("y") or {}).get("unit"):
        ylabel += f" ({spec['y']['unit']})"
    ax.set_ylabel(ylabel)
    ax.set_title(spec.get("title", ""))
    fig.tight_layout()

    glyphs = [{"glyph_id": f"point_{i}", "kind": "point", "series": str(x_raw[i]),
               "source": {"file": data_ref or "inline", "column": ycol, "row": i,
                          "x": x_raw[i], "x_pos": xs[i], "value": raw_ys[i],
                          "error": yerr[i] if yerr else None,
                          "error_kind": err.get("kind") if yerr else None},
               "encoding": {"x": xs[i], "y": ys[i]}}
              for i in range(len(table))]
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    fig.savefig(svg_path, format="svg")
    fig.savefig(os.path.join(out_dir, f"{base_name}.pdf"), format="pdf")
    fig.savefig(os.path.join(out_dir, f"{base_name}.png"), dpi=300)
    plt.close(fig)
    _inject_svg_layers(svg_path, base_name, {"points": len(table)})
    return svg_path, glyphs, None


# --------------------------------------------------------------------------- #
# Validation (real evidence)
# --------------------------------------------------------------------------- #

def verify_rendered_outputs(out_dir: str, base_name: str) -> List[Dict[str, str]]:
    checks: List[Dict[str, str]] = []

    def check(name, ok, detail):
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    png_path = os.path.join(out_dir, f"{base_name}.png")
    if not os.path.exists(png_path):
        check("png_exists", False, "PNG missing")
    else:
        check("png_exists", True, f"{os.path.getsize(png_path)} bytes")
        try:
            arr = plt.imread(png_path)
            rgb = arr[..., :3] if arr.ndim >= 3 else arr
            frac = float((rgb.max(axis=-1) < 0.95).mean())
            check("png_not_blank", frac > 0.005, f"non-white pixel fraction {frac:.4f}")
        except Exception as exc:
            check("png_not_blank", False, f"cannot read PNG: {exc}")

    pdf_path = os.path.join(out_dir, f"{base_name}.pdf")
    check("pdf_exists", os.path.exists(pdf_path), "PDF present" if os.path.exists(pdf_path) else "PDF missing")
    if os.path.exists(pdf_path):
        with open(pdf_path, "rb") as fh:
            pdf_bytes = fh.read()
        # a blank matplotlib page is ~1.2 KB with no font resource; a real
        # figure is much larger and references an embedded font (/F<number>).
        has_font = bool(re.search(rb"/F\d+", pdf_bytes)) or (b"TJ" in pdf_bytes) or (b"Tj" in pdf_bytes)
        check("pdf_non_trivial", len(pdf_bytes) > 2000 and has_font,
              f"PDF {len(pdf_bytes)} bytes, font-reference {'present' if has_font else 'MISSING'}")

    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    check("svg_exists", os.path.exists(svg_path), "SVG present" if os.path.exists(svg_path) else "SVG missing")
    if os.path.exists(svg_path):
        with open(svg_path, encoding="utf-8") as fh:
            svg = fh.read()
        check("svg_has_text", svg.count("<text") > 0, f"{svg.count('<text')} <text> elements")
    return checks


def validate_figure(spec: Dict[str, Any], glyphs: List[Dict[str, Any]], svg_path: str) -> List[Dict[str, str]]:
    checks: List[Dict[str, str]] = []

    def check(name, ok, detail, status=None):
        st = status or ("pass" if ok else "fail")
        checks.append({"name": name, "status": st, "detail": detail})

    entities = spec.get("entities") or []
    relations = spec.get("relations") or []
    eids = {e["id"] for e in entities}

    check("entities_present", len(entities) > 0, f"{len(entities)} entities")
    bad_ent = [e.get("id") for e in entities if e.get("type") not in ENTITY_TYPES]
    check("entity_types_valid", not bad_ent, f"invalid entity types: {bad_ent or 'none'}")
    check("relations_present", len(relations) > 0, f"{len(relations)} relations")
    bad_rel = [r.get("id", i) for i, r in enumerate(relations) if r.get("type") not in RELATION_TYPES]
    check("relation_types_valid", not bad_rel, f"invalid relation types: {bad_rel or 'none'}")

    # diversity guard: every node the same kind / every edge the same kind
    if len(entities) >= 3 and len({e.get("type") for e in entities}) == 1:
        check("entity_types_distinguished", False,
              f"all {len(entities)} entities are one type; confirm equipment/material/stage/step are not collapsed",
              status="warn")
    if len(relations) >= 3 and len({r.get("type") for r in relations}) == 1:
        check("relation_types_distinguished", False,
              f"all {len(relations)} relations are one kind; confirm connect/flow/sequence/dependency are not collapsed",
              status="warn")

    no_dir = [r.get("id", i) for i, r in enumerate(relations) if not r.get("direction")]
    check("relations_have_direction", not no_dir, f"relations missing direction: {no_dir or 'none'}")
    dangling = [r.get("id", i) for i, r in enumerate(relations)
                if r.get("from") not in eids or r.get("to") not in eids]
    check("relations_resolve_entities", not dangling, f"dangling endpoints: {dangling or 'none'}")
    no_src_e = [e["id"] for e in entities if not (e.get("source") or e.get("inferred"))]
    check("entities_have_source", not no_src_e, f"entities without source: {no_src_e or 'none'}")
    no_src_r = [r.get("id", i) for i, r in enumerate(relations) if not (r.get("source") or r.get("inferred"))]
    check("relations_have_source", not no_src_r, f"relations without source: {no_src_r or 'none'}")

    # arrow endpoint matches relation type (from glyph encoding)
    for g in glyphs:
        if g.get("kind") == "relation":
            rt = RELATION_TYPES.get(g.get("type"), RELATION_TYPES["unknown"])
            enc = g.get("encoding", {})
            if enc.get("endpoint") != rt["endpoint"] or enc.get("linestyle") != rt["linestyle"]:
                check("arrow_matches_relation", False,
                      f"relation {g['glyph_id']} ({g.get('type')}) encoding mismatch")
                break
    else:
        check("arrow_matches_relation", True, "relation endpoints/linestyles match their types")

    # every entity appears as a rendered glyph, and glyphs carry source
    n_ent_glyph = sum(1 for g in glyphs if g.get("kind") == "entity")
    check("glyphs_match_entities", n_ent_glyph == len(entities),
          f"{n_ent_glyph} entity glyphs vs {len(entities)} entities")
    no_src_g = [g.get("glyph_id") for g in glyphs if g.get("kind") in ("entity", "relation")
                and not (g.get("source"))]
    check("glyphs_have_source", not no_src_g, f"glyphs without source: {no_src_g or 'none'}")

    # every entity's label is actually drawn in the SVG (not an empty box)
    with open(svg_path, encoding="utf-8") as fh:
        svg_content = fh.read()
    missing_labels = []
    for e in entities:
        label = str(e.get("label", e["id"])).strip()
        token = label.split()[0][:8] if label.split() else label[:8]
        if token and token not in svg_content:
            missing_labels.append(e["id"])
    check("entity_labels_in_svg", not missing_labels,
          f"entity labels not drawn in SVG: {missing_labels or 'none'}")

    # placeholder text guard
    texts = [str(spec.get("title") or "")]
    texts += [str(e.get("label", "")) for e in entities]
    bad = [t for t in texts if any(tok in t.lower() for tok in PLACEHOLDER_TOKENS)]
    check("no_placeholder_labels", not bad, f"placeholders: {bad or 'none'}")

    # legend presence
    legend_on = (spec.get("legend") or {}).get("show", True)
    if legend_on and (entities or relations):
        svg = open(svg_path, encoding="utf-8").read()
        check("legend_present", ">Legend<" in svg,
              "legend block drawn" if ">Legend<" in svg else "legend missing from SVG")

    # data encoding: a custom color/size or an explicit encoding overrides the
    # type's default visual, so it encodes a value and needs a legend mapping.
    coded = [e["id"] for e in entities
             if e.get("color") or e.get("encoding") or e.get("size") or e.get("width")]
    coded_edges = [r.get("id") for r in relations
                   if r.get("color") or r.get("width")]
    legend_de = (spec.get("legend") or {}).get("data_encoding") or []
    if coded or coded_edges:
        check("data_encoding_declared", bool(legend_de),
              f"color/size-coded entities {coded} or edges {coded_edges} need legend.data_encoding")
    elif legend_de:
        check("data_encoding_declared", True, "data-encoding legend declared (no coded element)")

    # flowchart: step numbering present when steps exist
    steps = [e for e in entities if e.get("type") == "step"]
    if steps and spec.get("figure_type") == "flowchart":
        check("steps_numbered", all(e.get("step_number") for e in steps),
              f"{sum(1 for e in steps if e.get('step_number'))}/{len(steps)} steps numbered")
    return checks


def validate_chart(spec: Dict[str, Any], glyphs: List[Dict[str, Any]],
                   bar_heights: Optional[List[float]] = None) -> List[Dict[str, str]]:
    checks: List[Dict[str, str]] = []

    def check(name, ok, detail):
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    data_glyphs = [g for g in glyphs if g.get("kind") in ("bar", "point")]
    n_val = sum(1 for g in data_glyphs if isinstance(g.get("source", {}).get("value"), (int, float)))
    check("glyphs_have_source_value", n_val == len(data_glyphs) and n_val > 0,
          f"{n_val}/{len(data_glyphs)} data glyphs carry a numeric source value")
    n_null = sum(1 for g in data_glyphs if g.get("source", {}).get("value") is None)
    check("no_null_glyphs", n_null == 0, f"{n_null} data glyphs have a null value")

    if bar_heights:
        src_vals = [float(g["source"]["value"]) for g in glyphs
                    if isinstance(g.get("source", {}).get("value"), (int, float))]
        ok = (len(bar_heights) == len(src_vals)
              and all(abs(a - b) <= 1e-6 * max(1.0, abs(b)) for a, b in zip(bar_heights, src_vals)))
        check("bar_heights_match_source", ok,
              f"rendered {len(bar_heights)} bar heights vs {len(src_vals)} source values: "
              f"{'MATCH' if ok else 'MISMATCH'}")

    sig_glyphs = [g for g in glyphs if g.get("kind") == "significance"]
    if sig_glyphs:
        n_sig_src = sum(1 for g in sig_glyphs if g.get("source"))
        check("significance_has_source", n_sig_src == len(sig_glyphs),
              f"{n_sig_src}/{len(sig_glyphs)} significance marks carry a source")

    y = spec.get("y") or {}
    if y.get("unit"):
        check("y_unit_or_declared", True, f"y unit: {y.get('unit')}")
    elif y.get("dimensionless"):
        check("y_unit_or_declared", True, "y dimensionless (explicitly declared)")
    else:
        check("y_unit_or_declared", False, "y unit missing (confirm dimensionless vs omitted)")

    if spec.get("error"):
        ek = (spec.get("error") or {}).get("kind")
        check("error_kind_recorded", bool(ek),
              f"error kind: {ek or 'MISSING (error column declared but kind not stated)'}")

    texts = [str(spec.get("title") or "")]
    texts += [str((spec.get("x") or {}).get("label") or ""), str((spec.get("y") or {}).get("label") or "")]
    bad = [t for t in texts if any(tok in t.lower() for tok in PLACEHOLDER_TOKENS)]
    check("no_placeholder_labels", not bad, f"placeholders: {bad or 'none'}")
    return checks


def run_selfcheck(spec: Dict[str, Any], glyphs: List[Dict[str, Any]],
                  svg_path: str, out_dir: str, base_name: str) -> List[Dict[str, str]]:
    return validate_figure(spec, glyphs, svg_path) + verify_rendered_outputs(out_dir, base_name)


def apply_rubric(rubric: List[Dict[str, Any]], checks: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """Fill a self-check rubric's machine-checkable points from real check
    results. Points with `judgement` stay `review` for the LLM to settle."""
    status_by_name = {c["name"]: c["status"] for c in checks}
    out = []
    for p in rubric:
        p = dict(p)
        mc = p.get("machine_check", "")
        if mc and not p.get("judgement"):
            names = [n.strip() for n in mc.split(",") if n.strip()]
            statuses = [status_by_name.get(n) for n in names]
            if not statuses or any(s is None for s in statuses):
                p["verdict"] = "n/a"
            elif all(s in ("pass", "warn") for s in statuses):
                p["verdict"] = "pass"
            else:
                p["verdict"] = "fail"
            p["evidence"] = "; ".join(f"{n}={status_by_name.get(n)}" for n in names)
        else:
            p.setdefault("verdict", "review")
        out.append(p)
    return out


def load_rubric(path: str) -> List[Dict[str, Any]]:
    """Load a rubric from JSON: a bare list, {"rubric": [...]}, or {"points": [...]}."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("rubric", "points"):
            if isinstance(data.get(key), list):
                return data[key]
    return []


def write_result(result: Dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)


def write_glyph_map(glyphs: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(glyphs, fh, ensure_ascii=False, indent=2)
