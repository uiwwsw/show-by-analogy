"""Draw a show-by-analogy picture from a short JSON spec. Standard library only.

    python3 render.py docs/analogy/order.json            # writes order.svg + order.md beside it
    python3 render.py docs/analogy/order.json --inline   # ...and prints the chat version to stdout
    python3 render.py --parts building/house             # list part ids

Spec:
  {"topic": "주문 시스템", "date": "2026-12-05", "template": "building/house",
   "state":  {"pillar-3": "broken", "pillar-1": "warn"},          # others stay ok
   "spread": [["pillar-1", "pillar-3"]],                          # cracks between parts
   "tags":   [{"n": 1, "part": "pillar-3", "text": "고장: 순환 의존", "ref": "order.ts:42"}],
   "map":    {"pillar-3": {"target": "`src/order/`", "cause": "...", "todo": "...",
                           "options": [{"say": "엉킨 철근 끊고 우편함 두기", "do": "직접 호출을 이벤트로", "files": "order.ts, payment.ts"}]},
              "pillar-2": {"target": "`src/user/`"}}}

Look: Hairline-like line drawing. White plates, thin grey lines, one dark line
for whatever is wrong. A state is a shape, never a colour.
"""
import argparse
import json
import math
import os
import sys
import unicodedata
from xml.sax.saxutils import escape

U = 22
C30, S30 = math.cos(math.radians(30)), 0.5
LABEL_COL = 170
FONT = "Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"
MONO = "ui-monospace, Consolas, monospace"

PAPER, LINE_C, INK, CREASE = "#FFFFFF", "#A4A4AC", "#232327", "#C9C9CF"
SW, SW_HI = 1.0, 1.5
LINE_W = {"pipe": 3, "road": 6}
STATES = ("ok", "warn", "broken")
WARN_TILT, BROKEN_TILT, SINK = 3, 7, 0.3  # degrees, degrees, share of height lost


class Part:
    def __init__(self, pid, name, meaning, kind, geo, group=None):
        self.pid, self.name, self.meaning, self.kind, self.geo, self.group = pid, name, meaning, kind, geo, group


class Scene:
    def __init__(self, key, title, when):
        self.key, self.title, self.when = key, title, when
        self.parts, self.pts, self.links = [], [], []

    def P(self, x, y, z=0.0, track=True):
        p = ((x - y) * C30 * U, (x + y) * S30 * U - z * U)
        if track:
            self.pts.append(p)
        return p

    def box(self, pid, name, meaning, x, y, z, w, d, h, group=None):
        for q in ((x, y, z), (x + w, y + d, z + h), (x, y + d, z), (x + w, y, z + h), (x, y, z + h)):
            self.P(*q)
        self.parts.append(Part(pid, name, meaning, "box", (x, y, z, w, d, h), group))

    def pyramid(self, pid, name, meaning, x, y, z, w, d, h):
        for q in ((x, y + d, z), (x + w, y, z), (x + w / 2, y + d / 2, z + h)):
            self.P(*q)
        self.parts.append(Part(pid, name, meaning, "pyr", (x, y, z, w, d, h)))

    def panel(self, pid, name, meaning, u0, v0, u1, v1, yface):
        """A flat plate on the near-left face (y = yface) of a solid: one brick of the zoom-in view."""
        for q in ((u0, yface, v0), (u1, yface, v1)):
            self.P(*q)
        self.parts.append(Part(pid, name, meaning, "panel", (u0, v0, u1, v1, yface)))

    def line(self, pid, name, meaning, kind, pts3):
        for q in pts3:
            self.P(*q)
        self.parts.append(Part(pid, name, meaning, "line", (kind, pts3)))

    def bounds(self):
        xs, ys = [p[0] for p in self.pts], [p[1] for p in self.pts]
        pad = 28
        x0, y0 = min(xs) - pad, min(ys) - pad - 20
        w, h = max(xs) - x0 + pad + LABEL_COL, max(ys) - y0 + pad
        return x0, y0, w, h, max(xs) + pad

    def keys(self):
        out = {}
        for p in self.parts:
            out.setdefault(p.group or p.pid, []).append(p)
        return out

    def anchor(self, key):
        """Label point (side of the part) and wobble pivot (middle of its base)."""
        p = self.keys()[key]
        p = p[len(p) // 2]
        P = lambda *a: self.P(*a, track=False)
        if p.kind == "line":
            ps = [P(*q) for q in p.geo[1]]
            m = ps[len(ps) // 2]
            return m, m
        if p.kind == "panel":
            u0, v0, u1, v1, yf = p.geo
            return P(u1, yf, (v0 + v1) / 2), P((u0 + u1) / 2, yf, (v0 + v1) / 2)
        x, y, z, w, d, h = p.geo
        if p.kind == "pyr":
            return P(x + w * 0.85, y + d * 0.6, z + h * 0.35), P(x + w / 2, y + d, z)
        return P(x + w, y + d / 2, z + h / 2), P(x + w / 2, y + d, z)


def fmt(ps):
    return " ".join(f"{a:.1f},{b:.1f}" for a, b in ps)


def box_faces(P, x, y, z, w, d, h):
    return [
        [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)],
        [P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)],
        [P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)],
    ]


def crack(P, x, y, z, w, d, h, share):
    """A zigzag up the near-left face, climbing `share` of the height."""
    pts, n = [], 6
    for j in range(n + 1):
        pts.append(P(x + w * (0.45 + (0.12 if j % 2 else -0.1)), y + d, z + h * (0.08 + share * j / n)))
    return pts


def draw_part(scene, p, state, ind, chunk=True):
    """SVG lines for one part in one state."""
    P = lambda *a: scene.P(*a, track=False)
    hi = state != "ok"
    stroke, sw = (INK, SW_HI) if hi else (LINE_C, SW)
    out = []
    if p.kind == "line":
        kind, pts3 = p.geo
        ps = [P(*q) for q in pts3]
        dash = {"ok": "", "warn": ' stroke-dasharray="7 4"', "broken": ' stroke-dasharray="16 12"'}[state]
        width = LINE_W[kind]
        out.append(f'{ind}<polyline points="{fmt(ps)}" fill="none" stroke="{stroke if hi else CREASE}" '
                   f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
        return out
    if p.kind == "panel":
        u0, v0, u1, v1, yf = p.geo
        sag = 0.25 if state == "broken" else 0
        quad = [P(u0, yf, v0 - sag), P(u1, yf, v0 - sag), P(u1, yf, v1 - sag), P(u0, yf, v1 - sag)]
        out.append(f'{ind}<g stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" fill="{PAPER}">')
        out.append(f'{ind}  <polygon points="{fmt(quad)}"/>')
        if state != "ok":
            share = 0.5 if state == "warn" else 0.95
            pts = [P(u0 + (u1 - u0) * (0.35 + (0.15 if j % 2 else 0)), yf, v1 - sag - (v1 - v0) * share * j / 5) for j in range(6)]
            dash = ' stroke-dasharray="3 2"' if state == "warn" else ""
            out.append(f'{ind}  <polyline points="{fmt(pts)}" fill="none"{dash}/>')
        out.append(f"{ind}</g>")
        return out
    x, y, z, w, d, h = p.geo
    _, (px, py) = scene.anchor(p.group or p.pid)
    tilt = {"ok": 0, "warn": WARN_TILT, "broken": BROKEN_TILT}[state]
    tr = f' transform="rotate({tilt} {px:.1f} {py:.1f})"' if tilt and p.kind == "box" and h > 1 else ""
    out.append(f'{ind}<g stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" fill="{PAPER}"{tr}>')
    if p.kind == "pyr":
        dz = -0.8 if state == "broken" else 0
        apex = P(x + w / 2 + (0.6 if state == "broken" else 0), y + d / 2, z + h + dz)
        for face in ([P(x, y + d, z), P(x + w, y + d, z), apex], [P(x + w, y, z), P(x + w, y + d, z), apex]):
            out.append(f'{ind}  <polygon points="{fmt(face)}"/>')
        if state != "ok":
            a, b = P(x + w * 0.3, y + d, z), apex
            mid = [(a[0] * (1 - t) + b[0] * t + (4 if i % 2 else -4), a[1] * (1 - t) + b[1] * t)
                   for i, t in enumerate([k / 5 * (1 if state == "broken" else 0.5) for k in range(6)])]
            out.append(f'{ind}  <polyline points="{fmt(mid)}" fill="none"/>')
        out.append(f"{ind}</g>")
        return out
    hh = h * (1 - SINK) if state == "broken" and h > 1 else h
    for face in box_faces(P, x, y, z, w, d, hh):
        out.append(f'{ind}  <polygon points="{fmt(face)}"/>')
    if state != "ok" and hh > 0.8:
        share = 0.45 if state == "warn" else 0.85
        dash = ' stroke-dasharray="3 2"' if state == "warn" else ""
        out.append(f'{ind}  <polyline points="{fmt(crack(P, x, y, z, w, d, hh, share))}" fill="none"{dash}/>')
    out.append(f"{ind}</g>")
    if chunk and state == "broken" and h > 1:
        cw = max(min(w, d) * 0.6, 0.5)
        out.append(f'{ind}<g stroke="{INK}" stroke-width="{SW_HI}" stroke-linejoin="round" fill="{PAPER}">')
        for face in box_faces(P, x + w + 0.25, y + d + 0.1, z, cw, cw * 0.8, cw * 0.6):
            out.append(f'{ind}  <polygon points="{fmt(face)}"/>')
        out.append(f"{ind}</g>")
    return out


def text_w(s, size, mono=False):
    if mono:
        return len(s) * size * 0.62
    return sum(size if unicodedata.east_asian_width(c) in "WF" else size * 0.58 for c in s)


def check_spec(spec, scene):
    if not isinstance(spec, dict):
        raise SystemExit("spec is not a JSON object")
    keys = scene.keys()

    state = spec.get("state", {})
    if not isinstance(state, dict):
        raise SystemExit('"state" not an object')
    wrong = {k: v for k, v in state.items() if v not in STATES}
    if wrong:
        raise SystemExit(f"{scene.key}: unknown states {wrong}; use one of {list(STATES)}")

    tags = spec.get("tags", [])
    if not isinstance(tags, list):
        raise SystemExit('"tags" not a list')
    for i, t in enumerate(tags, 1):
        if not isinstance(t, dict) or "part" not in t or "text" not in t:
            raise SystemExit(f'tag {i} is not an object or has no "part" / no "text"')

    spread = spec.get("spread", [])
    if not isinstance(spread, list) or any(not isinstance(x, list) or len(x) != 2 for x in spread):
        raise SystemExit('"spread" not a list of 2-item lists')
    known = set(scene.links) | {(b, a) for a, b in scene.links}
    bad_spread = {tuple(x) for x in spread} - known
    if bad_spread:
        raise SystemExit(f"{scene.key}: no spread crack for {sorted(bad_spread)}; valid {scene.links}")

    m = spec.get("map", {})
    if not isinstance(m, dict):
        raise SystemExit('"map" not an object')
    for k, v in m.items():
        if not isinstance(v, dict):
            raise SystemExit(f'map entry "{k}" not an object')
        if "name" in v and not isinstance(v["name"], str):
            raise SystemExit(f'map entry "{k}" "name" not a string')
        if "options" in v:
            if not isinstance(v["options"], list) or any(not isinstance(o, dict) for o in v["options"]):
                raise SystemExit(f'map entry "{k}" "options" not a list of objects')

    bad_ids = (set(state) | {t["part"] for t in tags} | set(m)
               | {x for pair in spread for x in pair}) - keys.keys()
    if bad_ids:
        raise SystemExit(f"{scene.key}: unknown part ids {sorted(bad_ids)}; valid {sorted(keys)}")


def render(scene, spec=None, animate=False, inline=False):
    """inline=True: keep only what is visible, width 100%, wobble on (for drawing in the chat)."""
    spec = spec or {}
    check_spec(spec, scene)
    animate = animate or inline
    state = spec.get("state", {})
    keys = scene.keys()

    # Layout labels (tags and captions) to find column width and total height
    x0, y0, w, h, lx = scene.bounds()
    label_col = LABEL_COL
    m = spec.get("map", {})
    tags = spec.get("tags", [])
    tagged_parts = {t["part"] for t in tags}

    items = []
    # 1. Collect tag items
    for t in tags:
        name = m.get(t["part"], {}).get("name", "")
        text = f"{name} · {t['text']}" if name else t["text"]
        items.append({"type": "tag", "part": t["part"], "n": t.get("n"), "text": text, "ref": t.get("ref")})

    # 2. Collect caption items (parts with name and NO tag)
    for pid in keys:
        name = m.get(pid, {}).get("name", "")
        if name and pid not in tagged_parts:
            items.append({"type": "caption", "part": pid, "name": name})

    # 3. Sort by anchor y (stable)
    items.sort(key=lambda item: scene.anchor(item["part"])[0][1])

    # 4. Layout
    layout, last_ly, last_gap = [], -1e9, 0
    for item in items:
        (ax, ay), _ = scene.anchor(item["part"])
        ly = max(ay, last_ly + last_gap)

        if item["type"] == "tag":
            label = (f"{item['n']} " if item['n'] else "") + item['text']
            needed = text_w(label, 12) + 12
            if item.get('ref'):
                needed = max(needed, text_w(item['ref'], 11, mono=True) + 12)
            label_col = max(label_col, needed)
            layout.append((item, ax, ay, ly))
            last_ly, last_gap = ly, 32
        else:
            needed = text_w(item['name'], 11) + 12
            label_col = max(label_col, needed)
            layout.append((item, ax, ay, ly))
            last_ly, last_gap = ly, 20

    w += (label_col - LABEL_COL)
    if layout:
        last_item, _, _, last_ly = layout[-1]
        if last_item["type"] == "tag":
            bottom = (last_ly + 18 if last_item.get("ref") else last_ly + 4) + 10
        else:
            bottom = last_ly + 4 + 10
        if bottom > y0 + h:
            h = bottom - y0

    size = 'width="100%"' if inline else f'width="{w:.0f}" height="{h:.0f}"'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" {size} '
           f'viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}">',
           f'  <rect x="{x0:.0f}" y="{y0:.0f}" width="{w:.0f}" height="{h:.0f}" rx="6" fill="{PAPER}"/>']
    for key, parts in keys.items():
        cur = state.get(key, "ok")
        out.append(f'  <g id="{key}">')
        _, (px, py) = scene.anchor(key)
        for st in STATES:
            hide = "" if st == cur else ' display="none"'
            if inline and hide:
                continue
            out.append(f'    <g id="{key}-{st}"{hide}>')
            body = []
            for i, p in enumerate(parts):
                body += draw_part(scene, p, st, "      ", chunk=i == len(parts) - 1)
            if animate and st == "warn" and st == cur:
                t = WARN_TILT
                body.insert(0, f'      <animateTransform attributeName="transform" type="rotate" '
                               f'values="{-t} {px:.1f} {py:.1f};{t} {px:.1f} {py:.1f};{-t} {px:.1f} {py:.1f}" '
                               f'dur="1.1s" repeatCount="indefinite"/>')
            out += body
            out.append("    </g>")
        out.append("  </g>")

    spread = {tuple(x) for x in spec.get("spread", [])}
    for a, b in scene.links:
        (_, pa), (_, pb) = scene.anchor(a), scene.anchor(b)
        pts, n = [], 8
        for j in range(n + 1):
            t = j / n
            off = 0 if j in (0, n) else (5 if j % 2 else -5)
            pts.append((pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t + off))
        on = (a, b) in spread or (b, a) in spread
        if inline and not on:
            continue
        hide = "" if on else ' display="none"'
        out.append(f'  <polyline id="spread-{a}-{b}" points="{fmt(pts)}" fill="none" stroke="{INK}" '
                   f'stroke-width="1.5" stroke-linejoin="round" stroke-dasharray="6 3"{hide}/>')

    labels_svg = []
    for item, ax, ay, ly in layout:
        if item["type"] == "tag":
            num, text, ref = item["n"], item["text"], item["ref"]
            mark = ([f'    <circle cx="{ax:.1f}" cy="{ay:.1f}" r="8" fill="{INK}"/>',
                     f'    <text x="{ax:.1f}" y="{ay+4:.1f}" text-anchor="middle" font-family="{FONT}" '
                     f'font-size="11" font-weight="600" fill="{PAPER}">{num}</text>'] if num else
                    [f'    <circle cx="{ax:.1f}" cy="{ay:.1f}" r="2.5" fill="{INK}"/>'])
            labels_svg += [
                     f'    <polyline points="{ax:.1f},{ay:.1f} {lx-8:.1f},{ly:.1f} {lx-2:.1f},{ly:.1f}" '
                     f'fill="none" stroke="{INK}" stroke-width="0.8"/>'] + mark + [
                     f'    <text x="{lx:.1f}" y="{ly+4:.1f}" font-family="{FONT}" font-size="12" '
                     f'font-weight="600" fill="{INK}">{(str(num) + " ") if num else ""}{escape(text)}</text>']
            if ref:
                labels_svg.append(f'    <text x="{lx:.1f}" y="{ly+18:.1f}" font-family="{MONO}" font-size="11" '
                                f'fill="#6E6E76">{escape(ref)}</text>')
        else:
            name = item["name"]
            labels_svg += [
                f'    <polyline points="{ax:.1f},{ay:.1f} {lx-8:.1f},{ly:.1f} {lx-2:.1f},{ly:.1f}" fill="none" stroke="{LINE_C}" stroke-width="0.6"/>',
                f'    <circle cx="{ax:.1f}" cy="{ay:.1f}" r="1.8" fill="{LINE_C}"/>',
                f'    <text x="{lx:.1f}" y="{ly+4:.1f}" font-family="{FONT}" font-size="11" fill="#6E6E76">{escape(name)}</text>'
            ]
    out.append('  <g id="tags">' + ("\n" + "\n".join(labels_svg) + "\n  " if labels_svg else "") + "</g>")
    out.append("</svg>\n")
    return "\n".join(out)


# ---------------------------------------------------------------- worlds

def house():
    s = Scene("building/house", "단독주택", "한 덩어리 앱 (모놀리스)")
    s.box("foundation", "기초", "런타임·프레임워크·DB", 0, 0, 0, 10, 10, 0.6)
    s.line("pipe", "배관", "데이터 흐름·큐", "pipe", [(10.4, 2, 0), (10.4, 2, 6.0), (11.6, 2, 6.8)])
    for i, x in enumerate((0.8, 4.6, 8.4), 1):
        s.box(f"pillar-{i}", f"기둥 {i}", "핵심 모듈 (왼쪽부터 계층 순)", x, 8.4, 0.6, 0.8, 0.8, 5)
    s.box("door", "출입문", "외부 API·인증", 2.3, 9.4, 0.6, 1.6, 0.25, 2.8)
    s.box("floor", "층 바닥", "공유 계층 (공통 유틸, 전역 상태)", 0, 0, 5.6, 10, 10, 0.6)
    s.pyramid("roof", "지붕", "UI·진입점", -0.5, -0.5, 6.2, 11, 11, 3.6)
    s.links = [("pillar-1", "pillar-2"), ("pillar-2", "pillar-3"), ("pillar-1", "pillar-3"), ("door", "pillar-1")]
    return s


def complex_():
    s = Scene("building/complex", "아파트 단지", "여러 서비스로 쪼갠 구조 (마이크로서비스)")
    s.box("foundation", "공용 부지", "공용 인프라·공유 DB", 0, 0, 0, 16, 13, 0.5)
    s.line("net-1", "도로 1", "1동↔2동 호출", "road",
           [(2.7, 4.4, 0.5), (2.7, 9.4, 0.5), (8.3, 9.4, 0.5), (8.3, 7.9, 0.5)])
    s.line("net-2", "도로 2", "2동↔3동 호출", "road",
           [(10.0, 6.2, 0.5), (13.5, 6.2, 0.5), (13.5, 8.0, 0.5)])
    s.box("svc-1", "1동", "핵심 서비스", 1, 1, 0.5, 3.4, 3.4, 7)
    s.box("svc-2", "2동", "서비스 2", 6.6, 4.5, 0.5, 3.4, 3.4, 5.2)
    s.box("svc-3", "3동", "서비스 3", 11.8, 8, 0.5, 3.4, 3.4, 3.6)
    s.box("door", "정문", "게이트웨이·외부 진입", 1.5, 12.3, 0.5, 2.4, 0.4, 1.8)
    s.links = [("svc-1", "svc-2"), ("svc-2", "svc-3"), ("svc-1", "svc-3"), ("door", "svc-1")]
    return s


def mixed_use():
    s = Scene("building/mixed-use", "상가주택", "프론트엔드와 백엔드가 나뉜 구조")
    s.box("foundation", "기초", "런타임·DB", 0, 0, 0, 11, 9, 0.5)
    s.line("pipe", "배관", "데이터 흐름", "pipe", [(11.4, 1.5, 0), (11.4, 1.5, 6.4), (12.4, 1.5, 7.0)])
    s.box("shop", "1층 상가", "프론트엔드", 0.5, 0.5, 0.5, 8.5, 7.5, 3)
    s.box("awning", "차양", "(장식, 대응 개념 없음)", 0.5, 8.0, 2.7, 8.5, 1.0, 0.25)
    s.box("door", "출입문", "사용자 진입", 3.6, 8.0, 0.5, 1.8, 0.2, 2.1)
    for i in range(6):
        s.box(f"stairs-{i}", "계단", "프론트↔백 API", 9.2, 6.6 - i, 0.5, 1.4, 1.0, 0.6 * (i + 1), group="stairs")
    s.box("floor", "층 바닥", "공유 타입·API 계약", 0.3, 0.3, 3.5, 8.9, 7.9, 0.4)
    s.box("office", "2층 사무실", "백엔드", 1, 1, 3.9, 7.5, 6.5, 3.0)
    s.box("roof", "옥상", "배포·호스팅", 0.8, 0.8, 6.9, 7.9, 6.9, 0.3)
    s.links = [("door", "stairs"), ("shop", "office"), ("stairs", "office")]
    return s


def module():
    """Zoom-in: one pillar drawn large, its near face laid with six bricks (files or classes)."""
    s = Scene("detail/module", "기둥 확대", "고장 난 부위 하나를 크게: 안쪽 파일·클래스 여섯 개까지")
    s.box("base", "받침", "이 모듈이 기대는 것 (프레임워크, DB 연결)", -1, -1, 0, 7, 5, 0.5)
    s.box("body", "기둥 몸통", "모듈 전체", 0, 0, 0.5, 5, 3, 9)
    k = 0
    for row in range(3):
        for col in range(2):
            k += 1
            u0, v0 = 0.35 + col * 2.35, 0.9 + (2 - row) * 2.95
            s.panel(f"brick-{k}", f"벽돌 {k}", "파일 또는 클래스 하나 (위가 상위 계층)", u0, v0, u0 + 2.0, v0 + 2.55, 3)
    s.links = [(f"brick-{a}", f"brick-{b}") for a in range(1, 7) for b in range(a + 1, 7)]
    return s


SCENES = [house(), complex_(), mixed_use(), module()]
BY_KEY = {s.key: s for s in SCENES}


# ---------------------------------------------------------------- map (analogy ↔ code)

STATE_KO = {"ok": "정상", "warn": "흔들림", "broken": "고장"}


def cell(v):
    return str(v).replace("\n", " ").replace("|", "\\|")


def map_md(spec, svg_name):
    """The lookup table for "fix pillar 1": every numbered problem first, then the healthy parts."""
    sc = BY_KEY[spec["template"]]
    state, m = spec.get("state", {}), spec.get("map", {})
    num = {t["part"]: t.get("n") for t in spec.get("tags", [])}
    names = {k: v[0].name for k, v in sc.keys().items()}
    head = " · ".join(x for x in (spec.get("topic"), spec.get("date"), spec["template"]) if x)
    L = [f"# {head}", "", "<!-- 자동 생성: scripts/render.py. 고칠 때는 같은 이름의 .json을 고치고 다시 만든다. -->", "",
         "| 번호 | 부위 | 상태 | 실제 대상 | 원인 | 먼저 할 일 |", "|---|---|---|---|---|---|"]
    rows = sorted((k for k in names if state.get(k, "ok") != "ok" or k in num),
                  key=lambda k: (num.get(k) is None, num.get(k) or 0, k))
    for k in rows:
        e = m.get(k, {})
        name = e.get("name", "")
        n_str = f" ({cell(name)})" if name else ""
        L.append(f"| {num.get(k) or ''} | `{k}` {names[k]}{n_str} | {STATE_KO[state.get(k, 'ok')]} | {cell(e.get('target', ''))} "
                 f"| {cell(e.get('cause', ''))} | {cell(e.get('todo', ''))} |")
    L += ["", f"그림: [{svg_name}]({svg_name})"]
    if spec.get("spread"):
        L[-1] += " · 번짐: " + ", ".join(f"spread-{a}-{b}" for a, b in spec["spread"])

    if any(m.get(k, {}).get("options") for k in rows):
        L += ["", "## 고를 수 있는 공사 (비유 → 실제)", "",
              "| 번호 | 부위 | 고르기 | 공사 (비유) | 실제 작업 | 바뀌는 파일 |", "|---|---|---|---|---|---|"]
        for k in rows:
            opts = m.get(k, {}).get("options", [])
            for i, o in enumerate(opts):
                L.append(f"| {num.get(k) or ''} | `{k}` | {chr(65 + i)} | {cell(o.get('say', ''))} | {cell(o.get('do', ''))} | {cell(o.get('files', ''))} |")

    def ok_label(k):
        name = m[k].get("name", "")
        return f"`{k}` {names[k]}" + (f" ({cell(name)})" if name else "") + f" = {cell(m[k].get('target', ''))}"

    ok = [ok_label(k) for k in names if k in m and k not in rows]
    if ok:
        L += ["", "정상 부위: " + ", ".join(ok)]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Draw an analogy picture from a JSON spec.")
    ap.add_argument("spec", nargs="?", help="spec .json (writes <same name>.svg and .md beside it)")
    ap.add_argument("--inline", action="store_true", help="also print the chat version (visible parts only, width 100%%, wobble on) to stdout")
    ap.add_argument("--parts", metavar="TEMPLATE", help="list part ids and spread cracks of a template, then exit")
    a = ap.parse_args(argv)
    if a.parts:
        sc = BY_KEY.get(a.parts) or sys.exit(f"unknown template {a.parts}; valid {sorted(BY_KEY)}")
        for k, v in sc.keys().items():
            print(f"{k}\t{v[0].name}\t{v[0].meaning}")
        print("spread:", " ".join(f"{x}+{y}" for x, y in sc.links))
        return
    if not a.spec:
        ap.error("spec is required")
    try:
        with open(a.spec, encoding="utf-8") as f:
            spec = json.load(f)
    except FileNotFoundError:
        raise SystemExit(f"spec not found: {a.spec}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{a.spec}: not valid JSON ({e})")

    template_key = spec.get("template") if isinstance(spec, dict) else None
    sc = BY_KEY.get(template_key) or sys.exit(f"unknown template {template_key}; valid {sorted(BY_KEY)}")
    check_spec(spec, sc)
    base = os.path.splitext(a.spec)[0]
    with open(base + ".svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(render(sc, spec))
    with open(base + ".md", "w", encoding="utf-8", newline="\n") as f:
        f.write(map_md(spec, os.path.basename(base) + ".svg"))
    print(f"wrote {base}.svg, {base}.md", file=sys.stderr)
    if a.inline:
        sys.stdout.write(render(sc, spec, inline=True))


if __name__ == "__main__":
    main()
