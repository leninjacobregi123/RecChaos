#!/usr/bin/env python3
"""Draw the RecChaos system architecture diagram.

Writes docs/assets/architecture.svg and renders docs/assets/architecture.png
with headless Chrome at 2x, so text stays sharp. Edit the layout in `draw()`
and rerun:

    python scripts/architecture_diagram.py
    python scripts/architecture_diagram.py --palette reference --out-dir /tmp/arch

Visual language: a flat flowchart. Dashed layer boxes carry black name tabs,
nodes are pastel with dark outlines, pills mark start and end, diamonds are
decisions, cylinders are logs. Colour follows docs/brand.md: sky blue is the
working system, red is faults only, ink black is structure.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W, H = 1920, 1200

SANS = "Inter, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'DejaVu Sans Mono', monospace"

PALETTES = {
    # RecChaos brand: black / white / sky blue, red only where something breaks.
    "brand": {
        "ink": "#0A0E17", "text": "#0A0E17", "muted": "#334155", "faint": "#64748B",
        "outline": "#1E293B", "layer": "#64748B", "fault_layer": "#DC2626",
        "tab": "#0A0E17", "tab_text": "#FFFFFF", "tab_path": "#38BDF8",
        "harness": "#F1F5F9", "system": "#E0F2FE", "telemetry": "#F0F9FF",
        "monitor": "#F1F5F9", "score": "#F1F5F9",
        "fault_soft": "#FEE2E2", "fault_hard": "#F87171",
        "healthy": "#E0F2FE", "healthy_text": "#0369A1",
        "report": "#0A0E17", "report_title": "#FFFFFF",
        "report_accent": "#38BDF8", "report_body": "#CBD5E1",
        "main": "#0EA5E9", "flow": "#334155", "fault": "#DC2626",
        "chip_project": "#0A0E17", "chip_fault": "#DC2626",
        "banner": "#0369A1", "banner_text": "#FFFFFF",
        "footer": "#0A0E17", "footer_text": "#FFFFFF", "footer_accent": "#38BDF8",
    },
    # The pastel green / yellow / cyan flowchart palette, for comparison.
    "reference": {
        "ink": "#0A0A0A", "text": "#0A0A0A", "muted": "#1F2937", "faint": "#4B5563",
        "outline": "#262626", "layer": "#525252", "fault_layer": "#525252",
        "tab": "#0A0A0A", "tab_text": "#FFFFFF", "tab_path": "#D4D4D4",
        "harness": "#CCF5CC", "system": "#CCF5CC", "telemetry": "#FFF8C5",
        "monitor": "#FFF8C5", "score": "#FFF8C5",
        "fault_soft": "#FFD9D9", "fault_hard": "#FF7F7F",
        "healthy": "#CCF5CC", "healthy_text": "#14532D",
        "report": "#C4F4F4", "report_title": "#0A0A0A",
        "report_accent": "#0A0A0A", "report_body": "#1F2937",
        "main": "#3F3F46", "flow": "#3F3F46", "fault": "#3F3F46",
        "chip_project": "#0A0A0A", "chip_fault": "#DC2626",
        "banner": "#0070C0", "banner_text": "#FFFFFF",
        "footer": "#0070C0", "footer_text": "#FFFFFF", "footer_accent": "#FFFFFF",
    },
}

# (size, weight, line height) for each text role inside a node.
ROLES = {
    "title": (16, 700, 21),
    "body": (13.5, 400, 17.5),
    "pill": (13.5, 700, 18),
    "dtitle": (18, 700, 25),
    "daccent": (13.5, 600, 18),
    "dbody": (13.5, 400, 18),
}


# --------------------------------------------------------------------------
# Text measurement (Inter / DejaVu Sans Mono via fontconfig + Pillow)
# --------------------------------------------------------------------------
def _fc_file(pattern: str) -> str | None:
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", pattern],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return out or None


@lru_cache(maxsize=None)
def _font(family: str, weight: int):
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    if family == "mono":
        style = "Bold" if weight >= 600 else "Regular"
        path = _fc_file(f"JetBrains Mono:style={style}")
        if not path or "JetBrains" not in path:
            path = _fc_file(f"DejaVu Sans Mono:style={'Bold' if weight >= 600 else 'Book'}")
    else:
        style = {400: "Regular", 500: "Medium", 600: "SemiBold",
                 700: "Bold", 800: "ExtraBold"}[weight]
        path = _fc_file(f"Inter:style={style}")
    if not path:
        return None
    return ImageFont.truetype(path, 100)


def measure(s: str, size: float, weight: int = 400, family: str = "sans",
            spacing: float = 0.0) -> float:
    font = _font(family, weight)
    if font is None:  # rough fallback when Pillow or the font is missing
        k = 0.6 if family == "mono" or weight >= 700 else 0.56
        return len(s) * size * k + spacing * len(s)
    return font.getlength(s) * size / 100 + spacing * len(s)


# --------------------------------------------------------------------------
# Drawing primitives
# --------------------------------------------------------------------------
@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def r(self) -> float:
        return self.x + self.w

    @property
    def b(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2


def f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


class Diagram:
    def __init__(self, pal: dict):
        self.p = pal
        self.layers: dict[str, list[str]] = {k: [] for k in ("base", "edges", "nodes", "labels")}
        self._markers: dict[tuple[str, float], str] = {}

    def add(self, layer: str, s: str) -> None:
        self.layers[layer].append(s)

    # ---- text ------------------------------------------------------------
    def text(self, x, y, s, *, size=12.5, weight=400, color=None, anchor="middle",
             family="sans", spacing=0.0, layer="nodes") -> None:
        fam = MONO if family == "mono" else SANS
        ls = f' letter-spacing="{f(spacing)}"' if spacing else ""
        self.add(layer, f'<text x="{f(x)}" y="{f(y)}" font-family="{fam}" font-size="{f(size)}" '
                        f'font-weight="{weight}" fill="{color or self.p["text"]}" text-anchor="{anchor}" '
                        f'dominant-baseline="central"{ls}>{escape(s)}</text>')

    def rows(self, cx, cy, rows, dark=False, body=None) -> None:
        """Centre a block of lines on (cx, cy). First row is the title."""
        spec = []
        for i, row in enumerate(rows):
            text, role = row if isinstance(row, tuple) else (row, None)
            role = role or (("dtitle" if i == 0 else "dbody") if dark else ("title" if i == 0 else "body"))
            spec.append((text, role))
        total = sum(ROLES[r][2] for _, r in spec)
        y = cy - total / 2
        for text, role in spec:
            size, weight, lh = ROLES[role]
            color = {
                "title": self.p["text"], "body": body or self.p["muted"], "pill": self.p["text"],
                "dtitle": self.p["report_title"], "daccent": self.p["report_accent"],
                "dbody": self.p["report_body"],
            }[role]
            self.text(cx, y + lh / 2, text, size=size, weight=weight, color=color)
            y += lh

    # ---- nodes -----------------------------------------------------------
    def node(self, b: Box, rows, fill, *, shape="rect", dark=False, stroke=None, dy=0.0,
             body=None) -> Box:
        st = stroke or self.p["outline"]
        common = f'fill="{fill}" stroke="{st}" stroke-width="1.4"'
        if shape == "rect":
            self.add("nodes", f'<rect x="{f(b.x)}" y="{f(b.y)}" width="{f(b.w)}" height="{f(b.h)}" rx="9" {common}/>')
        elif shape == "pill":
            self.add("nodes", f'<rect x="{f(b.x)}" y="{f(b.y)}" width="{f(b.w)}" height="{f(b.h)}" rx="{f(b.h / 2)}" {common}/>')
        elif shape == "diamond":
            pts = f"{f(b.cx)},{f(b.y)} {f(b.r)},{f(b.cy)} {f(b.cx)},{f(b.b)} {f(b.x)},{f(b.cy)}"
            self.add("nodes", f'<polygon points="{pts}" {common} stroke-linejoin="round"/>')
        elif shape == "cylinder":
            ry = 11
            rx = b.w / 2
            body = (f"M{f(b.x)},{f(b.y + ry)} A{f(rx)},{ry} 0 0 1 {f(b.r)},{f(b.y + ry)} "
                    f"V{f(b.b - ry)} A{f(rx)},{ry} 0 0 1 {f(b.x)},{f(b.b - ry)} Z")
            self.add("nodes", f'<path d="{body}" {common}/>')
            self.add("nodes", f'<path d="M{f(b.x)},{f(b.y + ry)} A{f(rx)},{ry} 0 0 0 {f(b.r)},{f(b.y + ry)}" '
                              f'fill="none" stroke="{st}" stroke-width="1.4"/>')
            dy += ry / 2
        if rows:
            self.rows(b.cx, b.cy + dy, rows, dark=dark, body=body)
        return b

    def chip(self, cx, cy, label, fill, color="#FFFFFF", size=11.0, layer="labels") -> Box:
        tw = measure(label, size, 700)
        w, h = tw + 16, 21
        self.add(layer, f'<rect x="{f(cx - w / 2)}" y="{f(cy - h / 2)}" width="{f(w)}" height="{h}" '
                        f'rx="{h / 2}" fill="{fill}" stroke="#FFFFFF" stroke-width="1.5"/>')
        self.text(cx, cy, label, size=size, weight=700, color=color, layer=layer)
        return Box(cx - w / 2, cy - h / 2, w, h)

    def layer(self, b: Box, name, path=None, *, stroke=None, tab_size=13.5, dash="8 6") -> None:
        st = stroke or self.p["layer"]
        self.add("base", f'<rect x="{f(b.x)}" y="{f(b.y)}" width="{f(b.w)}" height="{f(b.h)}" '
                         f'fill="none" stroke="{st}" stroke-width="1.6" stroke-dasharray="{dash}"/>')
        self.tab(b.x, b.y - 6, name, path, size=tab_size)

    def tab(self, x, bottom, name, path=None, size=13.5) -> Box:
        pad, h = 12, size + 13
        nw = measure(name, size, 700)
        pw = measure(path, size - 1.5, 400, "mono") if path else 0
        w = pad * 2 + nw + (9 + pw if path else 0)
        y = bottom - h
        self.add("labels", f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="3" fill="{self.p["tab"]}"/>')
        self.text(x + pad, y + h / 2, name, size=size, weight=700, color=self.p["tab_text"],
                  anchor="start", layer="labels")
        if path:
            self.text(x + pad + nw + 9, y + h / 2, path, size=size - 1.5, color=self.p["tab_path"],
                      anchor="start", family="mono", layer="labels")
        return Box(x, y, w, h)

    # ---- edges -----------------------------------------------------------
    def _marker(self, color: str, size: float) -> str:
        key = (color, size)
        if key not in self._markers:
            mid = f"ah{len(self._markers)}"
            self._markers[key] = mid
            self.add("base", f'<defs><marker id="{mid}" markerUnits="userSpaceOnUse" markerWidth="{f(size)}" '
                             f'markerHeight="{f(size * 0.8)}" viewBox="0 0 10 8" refX="0" refY="4" orient="auto">'
                             f'<path d="M0,0 L10,4 L0,8 Z" fill="{color}"/></marker></defs>')
        return self._markers[key]

    def edge(self, pts, kind="flow", *, head=True, label=None, at=None, anchor="middle",
             label_color=None) -> None:
        color = {"main": self.p["main"], "flow": self.p["flow"], "fault": self.p["fault"],
                 "thin": self.p["flow"]}[kind]
        width = {"main": 3.6, "flow": 1.6, "fault": 1.8, "thin": 1.3}[kind]
        hl = {"main": 13, "flow": 10, "fault": 10, "thin": 8}[kind]
        pts = [tuple(map(float, pt)) for pt in pts]
        if head:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            dist = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
            pts[-1] = (x2 - (x2 - x1) / dist * hl, y2 - (y2 - y1) / dist * hl)
        d = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts)
        dash = ' stroke-dasharray="7 5"' if kind == "fault" else ""
        mk = f' marker-end="url(#{self._marker(color, hl)})"' if head else ""
        self.add("edges", f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
                          f'stroke-linejoin="round"{dash}{mk}/>')
        if label:
            self.label(*at, label, anchor=anchor, color=label_color or (self.p["fault"] if kind == "fault" else None))

    def label(self, x, y, s, *, anchor="middle", color=None, size=12.5, weight=600, bg=True) -> None:
        tw = measure(s, size, weight)
        x0 = {"middle": x - tw / 2, "start": x, "end": x - tw}[anchor]
        if bg:
            self.add("labels", f'<rect x="{f(x0 - 5)}" y="{f(y - 9.5)}" width="{f(tw + 10)}" height="19" '
                               f'rx="3" fill="#FFFFFF"/>')
        self.text(x, y, s, size=size, weight=weight, color=color or self.p["muted"],
                  anchor=anchor, layer="labels")

    def dot(self, x, y, color) -> None:
        self.add("labels", f'<circle cx="{f(x)}" cy="{f(y)}" r="3.6" fill="{color}"/>')

    # ---- output ----------------------------------------------------------
    def svg(self) -> str:
        body = "\n".join(s for k in ("base", "edges", "nodes", "labels") for s in self.layers[k])
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
                f'viewBox="0 0 {W} {H}">\n'
                f'<title>RecChaos system architecture</title>\n{body}\n</svg>\n')


def logo(d: Diagram, right: float, top: float) -> None:
    """RecChaos tile (docs/assets/logo.svg) plus wordmark, right-aligned."""
    name_w = measure("RecChaos", 28, 800)
    tag = "RECSYSOPS BENCHMARK"
    tag_w = measure(tag, 11, 700, spacing=1.6)
    text_w = max(name_w, tag_w)
    size = 54
    x = right - text_w - 14 - size
    s = size / 32
    d.add("labels", f'<g transform="translate({f(x)},{f(top)}) scale({f(s)})">'
                    '<rect width="32" height="32" rx="7" fill="#0a0e17"/>'
                    '<path d="M4 18h6l2.5-6 3 11 2.5-7h10" fill="none" stroke="#38bdf8" stroke-width="2.4" '
                    'stroke-linecap="round" stroke-linejoin="round"/>'
                    '<circle cx="24" cy="9" r="3" fill="#dc2626"/></g>')
    tx = x + size + 14
    d.text(tx, top + 19, "RecChaos", size=28, weight=800, color=d.p["ink"], anchor="start", layer="labels")
    d.text(tx + 1, top + 44, tag, size=11, weight=700, color=d.p["faint"], anchor="start",
           spacing=1.6, layer="labels")


# --------------------------------------------------------------------------
# The diagram
# --------------------------------------------------------------------------
def draw(p: dict) -> str:
    d = Diagram(p)
    d.add("base", f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')

    # ---- header ------------------------------------------------------------
    d.text(42, 74, "SYSTEM ARCHITECTURE", size=44, weight=800, color=p["ink"], anchor="start",
           spacing=1.0, layer="labels")
    d.text(44, 114, "RecChaos replays a working recommender day by day, breaks it on purpose, "
                    "and scores which monitors notice.", size=17, color=p["faint"], anchor="start",
           layer="labels")
    logo(d, right=1878, top=40)

    # ---- layers ------------------------------------------------------------
    A = Box(40, 180, 300, 620)     # data & replay (left column)
    C = Box(380, 180, 1500, 240)   # fault injection (top band)
    B = Box(380, 490, 1080, 262)   # recommender (middle band)
    D = Box(380, 812, 1080, 228)   # monitoring (bottom band)
    E = Box(1500, 590, 380, 450)   # scoring (right column)
    K = Box(40, 840, 300, 200)     # key

    d.layer(A, "Data & replay", "replay/")
    d.layer(C, "Fault injection", "faults/", stroke=p["fault_layer"])
    d.layer(B, "Recommender", "recsys/")
    d.layer(D, "Monitoring", "detectors/")
    d.layer(E, "Scoring", "scorer/")
    d.layer(K, "Key")

    # ---- A: data & replay ----------------------------------------------------
    main_y = 590  # the request path runs along this line
    dataset = d.node(Box(70, 212, 240, 72),
                     ["Amazon Reviews 2023", "Video_Games · 5-core", "814,586 interactions"],
                     p["harness"], shape="pill")
    split = d.node(Box(70, 322, 240, 110),
                   ["Time split", "train v0 on data before 2021", "replay 2021–2022 · 730 days",
                    "2023 left out (too sparse)"],
                   p["harness"])
    clock = d.node(Box(70, main_y - 45, 240, 90),
                   ["Day clock", "day d = 1 … 730", "serves that day's users"], p["harness"])
    retrain = d.node(Box(70, 692, 240, 80),
                     ["Nightly retrain", "models + ANN index → v(d+1)"], p["harness"])
    d.edge([(dataset.cx, dataset.b), (split.cx, split.y)])
    d.edge([(split.cx, split.b), (clock.cx, clock.y)], label="start replay",
           at=(clock.cx, (split.b + clock.y) / 2))
    d.edge([(150, clock.b), (150, retrain.y)], label="end of day", at=(142, 663), anchor="end")
    d.edge([(230, retrain.y), (230, clock.b)], label="day d + 1", at=(238, 663), anchor="start")

    # ---- B: recommender ------------------------------------------------------
    nw, gap, top = 225, 40, 535
    xs = [410 + i * (nw + gap) for i in range(4)]
    stage_rows = [
        ["Retrieval", "item-to-item CF · MF / BPR", "YouTube DNN", "two-tower + FAISS"],
        ["Ranking", "YouTube DNN ranker,", "then MMoE multi-task"],
        ["Re-ranking", "MMR / DPP diversity", "plus business rules"],
        ["Serving", "FastAPI · top-K list", "versioned model + index"],
    ]
    stages = [d.node(Box(x, top, nw, 110), rows, p["system"], dy=6)
              for x, rows in zip(xs, stage_rows)]
    for s, proj in zip(stages, ["P1–P4", "P3 · P5", "P6", None]):
        if proj:
            d.chip(s.x + 38, s.y, proj, p["chip_project"])

    d.edge([(clock.r, main_y), (stages[0].x, main_y)], "main", label="requests", at=(360, main_y - 16))
    for a, b in zip(stages, stages[1:]):
        d.edge([(a.r, main_y), (b.x, main_y)], "main")

    bar = d.node(Box(410, 680, 1020, 50), None, p["telemetry"])
    # SVG collapses runs of spaces, so the gap between the two parts is explicit.
    t1, t2 = "Per-stage telemetry", ("candidate counts per source · score distributions · "
                                      "diversity and coverage · index freshness · served lists")
    w1, w2, sep = measure(t1, 14.5, 700), measure(t2, 13.5), 16
    x0 = bar.cx - (w1 + sep + w2) / 2
    d.text(x0, bar.cy, t1, size=14.5, weight=700, anchor="start")
    d.text(x0 + w1 + sep, bar.cy, t2, size=13.5, color=p["muted"], anchor="start")
    for s in stages:
        d.edge([(s.cx, s.b), (s.cx, bar.y)], "thin")

    # ---- C: fault injection --------------------------------------------------
    cy = 296
    plan = d.node(Box(410, 196, 250, 208), None, p["fault_soft"])
    d.text(plan.x + 16, plan.y + 22, "Fault plan", size=15, weight=700, anchor="start")
    d.text(plan.x + 16, plan.y + 42, "10 faults × 3 severities, scheduled", size=12.5,
           color=p["muted"], anchor="start")
    faults = ["stale ANN index", "source dropout", "embedding version mismatch",
              "train / serve feature skew", "stale online features", "calibration drift",
              "re-rank rule failure", "popularity collapse", "cold-start starvation",
              "dropped or duplicated events"]
    for i, name in enumerate(faults):
        y = plan.y + 66 + i * 14.2
        d.text(plan.x + 16, y, f"F{i + 1}", size=11.5, weight=700, color=p["chip_fault"], anchor="start")
        d.text(plan.x + 44, y, name, size=12, color=p["muted"], anchor="start")

    gate = d.node(Box(730, cy - 58, 200, 116), ["Fault window", "covers today?"], p["fault_soft"],
                  shape="diamond")
    inject = d.node(Box(1080, cy - 40, 240, 80), ["Inject fault", "at the planned stage", "and severity"],
                    p["fault_hard"], body=p["text"])
    gt = d.node(Box(1640, cy - 52, 220, 104), ["Ground-truth log", "fault · stage · start", "end · severity"],
                p["fault_soft"], shape="cylinder")
    clean = d.node(Box(gate.cx - 70, 376, 140, 30), [("Clean day", "pill")], p["healthy"], shape="pill")

    d.edge([(plan.r, cy), (gate.x, cy)])
    d.edge([(gate.r, cy), (inject.x, cy)], label="Yes", at=((gate.r + inject.x) / 2, cy))
    d.edge([(gate.cx, gate.b), (gate.cx, clean.y)], label="No", at=(gate.cx + 10, 365), anchor="start")
    d.edge([(inject.r, cy), (gt.x, cy)], "fault", label="writes ground truth", at=((inject.r + gt.x) / 2, cy))

    # Fault bus: one red line from the injector, dropping onto every injection point.
    bus_y, corridor, trunk = 440, 1480, inject.cx
    drop_x = [s.r - 40 for s in stages[:3]]
    funnel_x = 1370
    d.edge([(trunk, inject.b), (trunk, bus_y)], "fault", head=False)
    d.edge([(drop_x[0], bus_y), (corridor, bus_y), (corridor, bar.cy), (bar.r + 22, bar.cy)], "fault")
    for x in drop_x:
        d.edge([(x, bus_y), (x, top - 11)], "fault")
    d.edge([(funnel_x, bus_y), (funnel_x, B.y - 11)], "fault")
    for x in [*drop_x[1:], trunk, funnel_x]:
        d.dot(x, bus_y, p["fault"])
    for x, lab in zip(drop_x, ["F1–F3", "F4–F6", "F7"]):
        d.chip(x, top, lab, p["chip_fault"])
    d.chip(funnel_x, B.y, "F8–F9 · end to end", p["chip_fault"])
    d.chip(bar.r, bar.cy, "F10", p["chip_fault"])

    # ---- D: monitoring -------------------------------------------------------
    fam = Box(410, 860, 550, 162)
    d.add("base", f'<rect x="{f(fam.x)}" y="{f(fam.y)}" width="{f(fam.w)}" height="{f(fam.h)}" fill="none" '
                  f'stroke="{p["layer"]}" stroke-width="1.4" stroke-dasharray="6 5"/>')
    d.tab(fam.x, fam.y - 5, "4 monitor families", size=12)
    dets = [("Statistical monitors", "drift tests on every metric"),
            ("Behavioural tests", "probe queries, expected results"),
            ("LLM judge", "rates sampled served lists"),
            ("Funnel attribution", "names the stage that broke")]
    for i, (t, s) in enumerate(dets):
        col, row = i % 2, i // 2
        d.node(Box(426 + col * 268, 876 + row * 72, 252, 62), [t, s], p["monitor"])
    d.edge([(760, bar.b), (760, fam.y)], label="telemetry", at=(772, 783), anchor="start")

    dcy = 941
    thr = d.node(Box(1005, dcy - 58, 190, 116), ["Anomaly score", "over threshold?"], p["monitor"],
                 shape="diamond")
    alog = d.node(Box(1268, dcy - 42, 170, 84), ["Alert log", "monitor · day · stage"], p["monitor"],
                  shape="cylinder")
    healthy = d.node(Box(thr.cx - 100, 829, 200, 31), [("Healthy · keep watching", "pill")], p["healthy"],
                     shape="pill")
    d.edge([(fam.r, dcy), (thr.x, dcy)])
    d.edge([(thr.r, dcy), (alog.x, dcy)], label="Yes", at=(thr.r + 26, dcy))
    d.edge([(thr.cx, thr.y), (thr.cx, healthy.b)], label="No", at=(thr.cx + 10, 872), anchor="start")

    # ---- E: scoring ----------------------------------------------------------
    report = d.node(Box(1530, 640, 270, 130),
                    ["Benchmark report", ("4 monitor families × 10 faults", "daccent"),
                     "who catches what, how fast,", "and whether they name the stage"],
                    p["report"], dark=True, stroke=p["report"] if p["report"] == p["ink"] else None)
    scorer = d.node(Box(1530, dcy - 55, 270, 110),
                    ["Scorer", "matches alerts to fault windows", "detection rate · time to detect",
                     "diagnosis accuracy · false alarms"], p["score"])
    # The scorer joins two logs: alerts arrive from the left, ground truth from the right.
    d.edge([(alog.r, dcy), (scorer.x, dcy)], label="alerts", at=(1480, dcy))
    d.edge([(1830, gt.cy), (1830, dcy), (scorer.r, dcy)], "fault", label="ground truth", at=(1830, 505))
    d.edge([(report.cx, scorer.y), (report.cx, report.b)], label="results", at=(report.cx + 10, 828),
           anchor="start")

    # ---- key -----------------------------------------------------------------
    kx, ky = K.x + 18, K.y + 30
    d.edge([(kx, ky), (kx + 46, ky)], "main")
    d.label(kx + 60, ky, "request path for one replay day", anchor="start", weight=500, bg=False)
    d.edge([(kx, ky + 32), (kx + 46, ky + 32)], "fault")
    d.label(kx + 60, ky + 32, "fault injection and ground truth", anchor="start", weight=500, bg=False)
    d.edge([(kx, ky + 64), (kx + 46, ky + 64)])
    d.label(kx + 60, ky + 64, "data, telemetry and alerts", anchor="start", weight=500, bg=False)
    d.chip(kx + 23, ky + 98, "P1", p["chip_project"])
    d.label(kx + 60, ky + 98, "paper project the stage rebuilds", anchor="start", weight=500, bg=False)
    d.chip(kx + 23, ky + 130, "F1", p["chip_fault"])
    d.label(kx + 60, ky + 130, "where that fault is injected", anchor="start", weight=500, bg=False)

    # ---- banner and footer -------------------------------------------------
    d.add("labels", f'<rect x="40" y="1068" width="1840" height="54" fill="{p["banner"]}"/>')
    d.text(W / 2, 1095, "Output: a detection matrix showing which monitor catches which silent fault, "
                        "how fast, and whether it names the stage that broke.",
           size=18, weight=700, color=p["banner_text"], layer="labels")
    d.add("labels", f'<rect x="0" y="1148" width="{W}" height="{H - 1148}" fill="{p["footer"]}"/>')
    fy = 1148 + (H - 1148) / 2
    d.text(42, fy, "RecChaos", size=15, weight=800, color=p["footer_text"], anchor="start", layer="labels")
    d.text(42 + measure("RecChaos", 15, 800) + 12, fy,
           "·  v1 target architecture  ·  built in public, one stage at a time",
           size=14, color=p["footer_text"], anchor="start", layer="labels")
    d.text(W - 42, fy, "github.com/leninjacobregi123/RecChaos", size=13.5, color=p["footer_accent"],
           anchor="end", family="mono", layer="labels")
    return d.svg()


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------
def render_png(svg: Path, png: Path, scale: float) -> None:
    chrome = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
                   if shutil.which(c)), None)
    if chrome is None:
        raise SystemExit("No Chrome/Chromium found; the SVG was written but no PNG was rendered.")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={profile}", f"--force-device-scale-factor={scale}",
                        f"--window-size={W},{H}", f"--screenshot={png}", svg.resolve().as_uri()],
                       check=True, capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--palette", choices=sorted(PALETTES), default="brand")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "docs" / "assets")
    ap.add_argument("--name", default="architecture")
    ap.add_argument("--scale", type=float, default=2.0)
    ap.add_argument("--no-png", action="store_true")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    svg = args.out_dir / f"{args.name}.svg"
    svg.write_text(draw(PALETTES[args.palette]), encoding="utf-8")
    print(f"wrote {svg}")
    if not args.no_png:
        png = args.out_dir / f"{args.name}.png"
        render_png(svg, png, args.scale)
        print(f"wrote {png}")


if __name__ == "__main__":
    main()
