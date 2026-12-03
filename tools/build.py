"""Build everything under plugin/ from one place. Not shipped with the plugin.

    python tools/build.py

Writes:
  plugin/skills/show-by-analogy/templates/<world>/<shape>.svg   every part drawn in three states
  plugin/skills/show-by-analogy/references/parts.md             part ids, meanings, label points, wobble pivots
  plugin/skills/show-by-analogy/examples/<name>.svg             from examples/<name>.json
  prototype/<name>-animated.svg                                  the same, with the wobble switched on (local preview)
  plugin/.claude-plugin/icon.png                                 512px listing icon

Look: Hairline-like line drawing. White plates, thin grey lines, and one dark
line for whatever is wrong. A state is never a colour: a part at risk leans and
shows a hairline crack (and wobbles when animated); a broken part sinks, tilts,
cracks through and drops a chunk.

Each part in a template is
  <g id="pillar-2">
    <g id="pillar-2-ok">...</g>
    <g id="pillar-2-warn" display="none">...</g>
    <g id="pillar-2-broken" display="none">...</g>
  </g>
so choosing a state is flipping two display attributes. The directory only
accepts SVGs that just draw, so templates hold no <style>, animation or data-*.
"""
import json
import math
import os
import struct
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SKILL = os.path.join(ROOT, "plugin", "skills", "show-by-analogy")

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


def render(scene, spec=None, animate=False):
    spec = spec or {}
    state = spec.get("state", {})
    keys = scene.keys()
    bad = (set(state) | {t["part"] for t in spec.get("tags", [])}) - keys.keys()
    if bad:
        raise SystemExit(f"{scene.key}: unknown part ids {sorted(bad)}; valid {sorted(keys)}")
    x0, y0, w, h, lx = scene.bounds()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
           f'viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}">']
    for key, parts in keys.items():
        cur = state.get(key, "ok")
        out.append(f'  <g id="{key}">')
        _, (px, py) = scene.anchor(key)
        for st in STATES:
            hide = "" if st == cur else ' display="none"'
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
        hide = "" if on else ' display="none"'
        out.append(f'  <polyline id="spread-{a}-{b}" points="{fmt(pts)}" fill="none" stroke="{INK}" '
                   f'stroke-width="1.5" stroke-linejoin="round" stroke-dasharray="6 3"{hide}/>')

    tags, last = [], -1e9
    for t in sorted(spec.get("tags", []), key=lambda t: scene.anchor(t["part"])[0][1]):
        (ax, ay), _ = scene.anchor(t["part"])
        ly = max(ay, last + 32)
        last = ly
        num = t.get("n")
        mark = ([f'    <circle cx="{ax:.1f}" cy="{ay:.1f}" r="8" fill="{INK}"/>',
                 f'    <text x="{ax:.1f}" y="{ay+4:.1f}" text-anchor="middle" font-family="{FONT}" '
                 f'font-size="11" font-weight="600" fill="{PAPER}">{num}</text>'] if num else
                [f'    <circle cx="{ax:.1f}" cy="{ay:.1f}" r="2.5" fill="{INK}"/>'])
        tags += [
                 f'    <polyline points="{ax:.1f},{ay:.1f} {lx-8:.1f},{ly:.1f} {lx-2:.1f},{ly:.1f}" '
                 f'fill="none" stroke="{INK}" stroke-width="0.8"/>'] + mark + [
                 f'    <text x="{lx:.1f}" y="{ly+4:.1f}" font-family="{FONT}" font-size="12" '
                 f'font-weight="600" fill="{INK}">{(str(num) + " ") if num else ""}{t["text"]}</text>']
        if t.get("ref"):
            tags.append(f'    <text x="{lx:.1f}" y="{ly+18:.1f}" font-family="{MONO}" font-size="11" '
                        f'fill="#6E6E76">{t["ref"]}</text>')
    out.append('  <g id="tags">' + ("\n" + "\n".join(tags) + "\n  " if tags else "") + "</g>")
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


def parts_md():
    L = ["# 부위 표 (자동 생성: tools/build.py, 직접 고치지 않음)", "",
         "좌표는 템플릿 SVG 좌표계 기준이에요. `라벨 점`은 라벨의 점·지시선이 시작하는 곳, "
         "`흔들 축`은 흔들림 애니메이션의 회전 중심이에요. `라벨 칸 x`는 라벨 글자를 놓는 세로줄이에요.", ""]
    for s in SCENES:
        *_, lx = s.bounds()
        L += [f"## `{s.key}` {s.title}", "", f"언제: {s.when} · 라벨 칸 x = **{lx:.0f}**", "",
              "| id | 그림 | 뜻 | 라벨 점 | 흔들 축 |", "|---|---|---|---|---|"]
        for k, parts in s.keys().items():
            (ax, ay), (px, py) = s.anchor(k)
            L.append(f"| `{k}` | {parts[0].name} | {parts[0].meaning} | {ax:.1f}, {ay:.1f} | {px:.1f}, {py:.1f} |")
        if s.links:
            L += ["", "번짐 금 id: " + ", ".join(f"`spread-{a}-{b}`" for a, b in s.links)]
        L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------- icon

def icon_png(path, size=512):
    """House at rest with pillar 2 broken, rasterised as filled faces with a dark outline band."""
    s = house()
    polys = []
    for p in s.parts:
        if p.kind == "line":
            continue
        x, y, z, w, d, h = p.geo
        broken = p.pid == "pillar-2"
        if p.kind == "pyr":
            apex = s.P(x + w / 2, y + d / 2, z + h, track=False)
            faces = [[s.P(x, y + d, z, False), s.P(x + w, y + d, z, False), apex],
                     [s.P(x + w, y, z, False), s.P(x + w, y + d, z, False), apex]]
        else:
            faces = box_faces(lambda *a: s.P(*a, track=False), x, y, z, w, d, h * (1 - SINK) if broken else h)
        for f in faces:
            polys.append((f, INK if broken else LINE_C))
    xs = [x for f, _ in polys for x, _ in f]
    ys = [y for f, _ in polys for _, y in f]
    sc = (size * 0.74) / max(max(xs) - min(xs), max(ys) - min(ys))
    ox = size / 2 - (min(xs) + max(xs)) / 2 * sc
    oy = size / 2 - (min(ys) + max(ys)) / 2 * sc
    hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    px = [[hexrgb("#F6F6F7")] * size for _ in range(size)]

    def fill(q, col):
        y_lo, y_hi = int(min(y for _, y in q)), int(max(y for _, y in q)) + 1
        for yy in range(max(0, y_lo), min(size, y_hi)):
            cy, xs_ = yy + 0.5, []
            for i in range(len(q)):
                (x1, y1), (x2, y2) = q[i], q[(i + 1) % len(q)]
                if (y1 <= cy < y2) or (y2 <= cy < y1):
                    xs_.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
            xs_.sort()
            for a, b in zip(xs_[::2], xs_[1::2]):
                for xx in range(max(0, int(a + 0.5)), min(size, int(b + 0.5))):
                    px[yy][xx] = col

    for f, col in polys:
        q = [(x * sc + ox, y * sc + oy) for x, y in f]
        cx, cy = sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q)
        fill(q, hexrgb(col))
        inner = [(cx + (x - cx) * 0.86, cy + (y - cy) * 0.86) for x, y in q]
        fill(inner, hexrgb(PAPER))
    raw = b"".join(b"\x00" + bytes(v for p in row for v in p) for row in px)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    open(path, "wb").write(png)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    for s in SCENES:
        write(os.path.join(SKILL, "templates", s.key + ".svg"), render(s))
    write(os.path.join(SKILL, "references", "parts.md"), parts_md())
    by_key = {s.key: s for s in SCENES}
    ex = os.path.join(SKILL, "examples")
    for f in sorted(os.listdir(ex)):
        if f.endswith(".json"):
            spec = json.load(open(os.path.join(ex, f), encoding="utf-8"))
            sc = by_key[spec["template"]]
            write(os.path.join(ex, f[:-5] + ".svg"), render(sc, spec))
            write(os.path.join(ROOT, "prototype", f[:-5] + "-animated.svg"), render(sc, spec, animate=True))
    icon_png(os.path.join(ROOT, "plugin", ".claude-plugin", "icon.png"))
    print("built")


if __name__ == "__main__":
    main()
