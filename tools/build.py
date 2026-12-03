"""Build everything under plugin/ from one place. Not shipped with the plugin.

    python tools/build.py

Writes:
  plugin/skills/show-by-analogy/templates/<world>/<shape>.svg   plain SVG (inline attributes only)
  plugin/skills/show-by-analogy/references/parts.md             part ids, meanings, label/smoke points
  plugin/skills/show-by-analogy/examples/<name>.svg             from examples/<name>.json
  plugin/.claude-plugin/icon.png                                 512px listing icon

The directory only accepts SVGs that just draw: no <style>, script, link, title
metadata or data-* attributes. So every colour is an inline attribute and states
are applied by swapping hex values inside a part's <g>.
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

PAL = {
    "base":   {"t": "#EEEAE2", "l": "#D9D3C7", "r": "#C4BDAF", "stroke": "#4A4A4A"},
    "accent": {"t": "#DCE6F0", "l": "#B9CCE0", "r": "#9DB6D0", "stroke": "#4A4A4A"},
    "danger": {"t": "#F6C9C5", "l": "#EBA39D", "r": "#DC8178", "stroke": "#B3261E"},
    "wip":    {"t": "#F8E7B0", "l": "#EFD58A", "r": "#E2C266", "stroke": "#4A4A4A"},
}
LINE = {"pipe": ("#5B84B1", 5), "road": ("#9AA0A6", 9)}
RED, GREY = "#B3261E", "#666666"


class Part:
    def __init__(self, pid, name, meaning, faces, anchor, top, kind="box", pal="base",
                 line=None, group=None):
        self.pid, self.name, self.meaning = pid, name, meaning
        self.faces, self.anchor, self.top = faces, anchor, top
        self.kind, self.pal, self.line, self.group = kind, pal, line, group


class Scene:
    def __init__(self, key, title, when):
        self.key, self.title, self.when = key, title, when
        self.parts, self.pts = [], []

    def P(self, x, y, z=0.0):
        p = ((x - y) * C30 * U, (x + y) * S30 * U - z * U)
        self.pts.append(p)
        return p

    def box(self, pid, name, meaning, x, y, z, w, d, h, pal="base", group=None):
        P = self.P
        faces = [
            ("t", [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)]),
            ("l", [P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)]),
            ("r", [P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)]),
        ]
        self.parts.append(Part(pid, name, meaning, faces, P(x + w, y + d / 2, z + h / 2),
                               P(x + w / 2, y + d / 2, z + h), pal=pal, group=group))

    def pyramid(self, pid, name, meaning, x, y, z, w, d, h):
        P = self.P
        apex = P(x + w / 2, y + d / 2, z + h)
        faces = [("l", [P(x, y + d, z), P(x + w, y + d, z), apex]),
                 ("r", [P(x + w, y, z), P(x + w, y + d, z), apex])]
        self.parts.append(Part(pid, name, meaning, faces,
                               P(x + w * 0.85, y + d * 0.6, z + h * 0.35), apex))

    def line(self, pid, name, meaning, kind, pts3):
        ps = [self.P(*p) for p in pts3]
        mid = ps[len(ps) // 2]
        self.parts.append(Part(pid, name, meaning, None, mid, mid, kind="line", line=(kind, ps)))

    # -- geometry helpers
    def bounds(self):
        xs, ys = [p[0] for p in self.pts], [p[1] for p in self.pts]
        pad = 24
        x0, y0 = min(xs) - pad, min(ys) - pad - 40
        w, h = max(xs) - x0 + pad + LABEL_COL, max(ys) - y0 + pad
        return x0, y0, w, h, max(xs) + pad

    def anchors(self):
        """Grouped parts (stairs) share one anchor: the middle step."""
        out = {}
        for p in self.parts:
            out.setdefault(p.group or p.pid, []).append(p)
        return {k: (v[len(v) // 2].anchor, v[-1].top, v[0]) for k, v in out.items()}


def fmt(ps):
    return " ".join(f"{a:.1f},{b:.1f}" for a, b in ps)


def render(scene, spec=None):
    spec = spec or {}
    danger, wip = set(spec.get("danger", [])), set(spec.get("wip", []))
    x0, y0, w, h, lx = scene.bounds()
    A = scene.anchors()
    bad = (danger | wip | set(spec.get("crack", [])) | set(spec.get("smoke", []))
           | {t["part"] for t in spec.get("tags", [])}) - A.keys()
    if bad:
        raise SystemExit(f"{scene.key}: unknown part ids {sorted(bad)}; valid {sorted(A)}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
           f'viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}">']
    open_group = None
    for p in scene.parts:
        key = p.group or p.pid
        state = "danger" if key in danger else "wip" if key in wip else None
        if p.kind == "line":
            kind, ps = p.line
            color, width = LINE[kind]
            if state == "danger":
                color = "#DC8178"
            elif state == "wip":
                color = "#E2C266"
            dash = ' stroke-dasharray="6 4"' if state == "wip" else ""
            out.append(f'  <polyline id="{p.pid}" points="{fmt(ps)}" fill="none" stroke="{color}" '
                       f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
            continue
        pal = PAL[state or p.pal]
        sw = "2" if state == "danger" else "1.25"
        dash = ' stroke-dasharray="5 3"' if state == "wip" else ""
        if p.group and open_group != p.group:
            out.append(f'  <g id="{p.group}">')
            open_group = p.group
        elif not p.group and open_group:
            out.append("  </g>")
            open_group = None
        ind = "    " if p.group else "  "
        out.append(f'{ind}<g id="{p.pid}" stroke="{pal["stroke"]}" stroke-width="{sw}" '
                   f'stroke-linejoin="round"{dash}>')
        for face, ps in p.faces:
            out.append(f'{ind}  <polygon points="{fmt(ps)}" fill="{pal[face]}"/>')
        out.append(f"{ind}</g>")
    if open_group:
        out.append("  </g>")

    fx = []
    for pid in spec.get("crack", []):
        (ax, ay), _, _ = A[pid]
        fx.append(f'    <path d="M{ax-6:.1f},{ay-22:.1f} l7,9 l-6,7 l8,10 l-5,8 l6,9" fill="none" '
                  f'stroke="{RED}" stroke-width="2" stroke-linecap="round"/>')
    for pid in spec.get("smoke", []):
        _, (tx, ty), _ = A[pid]
        for dx, dy, r in ((0, -10, 9), (10, -24, 12), (22, -40, 8)):
            fx.append(f'    <circle cx="{tx+dx:.1f}" cy="{ty+dy:.1f}" r="{r}" fill="#8E8E8E" fill-opacity="0.55"/>')
    out.append('  <g id="fx">' + ("\n" + "\n".join(fx) + "\n  " if fx else "") + "</g>")

    tags, last = [], -1e9
    for t in sorted(spec.get("tags", []), key=lambda t: A[t["part"]][0][1]):
        (ax, ay), _, _ = A[t["part"]]
        ly = max(ay, last + 32)
        last = ly
        tags += [f'    <circle cx="{ax:.1f}" cy="{ay:.1f}" r="3" fill="{RED}"/>',
                 f'    <polyline points="{ax:.1f},{ay:.1f} {lx-8:.1f},{ly:.1f} {lx-2:.1f},{ly:.1f}" '
                 f'fill="none" stroke="{RED}" stroke-width="1"/>',
                 f'    <text x="{lx:.1f}" y="{ly+4:.1f}" font-family="{FONT}" font-size="12" '
                 f'font-weight="600" fill="{RED}">{t["text"]}</text>']
        if t.get("ref"):
            tags.append(f'    <text x="{lx:.1f}" y="{ly+18:.1f}" font-family="{MONO}" font-size="11" '
                        f'fill="{GREY}">{t["ref"]}</text>')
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
    s.box("door", "출입문", "외부 API·인증", 2.3, 9.4, 0.6, 1.6, 0.25, 2.8, pal="accent")
    s.box("floor", "층 바닥", "공유 계층 (공통 유틸, 전역 상태)", 0, 0, 5.6, 10, 10, 0.6)
    s.pyramid("roof", "지붕", "UI·진입점", -0.5, -0.5, 6.2, 11, 11, 3.6)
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
    s.box("door", "정문", "게이트웨이·외부 진입", 1.5, 12.3, 0.5, 2.4, 0.4, 1.8, pal="accent")
    return s


def mixed_use():
    s = Scene("building/mixed-use", "상가주택", "프론트엔드와 백엔드가 나뉜 구조")
    s.box("foundation", "기초", "런타임·DB", 0, 0, 0, 11, 9, 0.5)
    s.line("pipe", "배관", "데이터 흐름", "pipe", [(11.4, 1.5, 0), (11.4, 1.5, 6.4), (12.4, 1.5, 7.0)])
    s.box("shop", "1층 상가", "프론트엔드", 0.5, 0.5, 0.5, 8.5, 7.5, 3)
    s.box("awning", "차양", "(장식, 대응 개념 없음)", 0.5, 8.0, 2.7, 8.5, 1.0, 0.25, pal="accent")
    s.box("door", "출입문", "사용자 진입", 3.6, 8.0, 0.5, 1.8, 0.2, 2.1, pal="accent")
    for i in range(6):
        s.box(f"stairs-{i}", "계단", "프론트↔백 API", 9.2, 6.6 - i, 0.5, 1.4, 1.0, 0.6 * (i + 1),
              group="stairs")
    s.box("floor", "층 바닥", "공유 타입·API 계약", 0.3, 0.3, 3.5, 8.9, 7.9, 0.4)
    s.box("office", "2층 사무실", "백엔드", 1, 1, 3.9, 7.5, 6.5, 3.0)
    s.box("roof", "옥상", "배포·호스팅", 0.8, 0.8, 6.9, 7.9, 6.9, 0.3)
    return s


SCENES = [house(), complex_(), mixed_use()]


def parts_md():
    L = ["# 부위 표 (자동 생성: tools/build.py, 직접 고치지 않음)", "",
         "좌표는 템플릿 SVG 좌표계 기준이에요. `라벨 점`은 라벨 점·지시선이 시작하는 곳, "
         "`연기 점`은 연기 첫 원의 기준점이에요. `라벨 칸 x`는 라벨 글자를 놓는 세로줄이에요.", ""]
    for s in SCENES:
        *_, lx = s.bounds()
        L += [f"## `{s.key}` {s.title}", "", f"언제: {s.when} · 라벨 칸 x = **{lx:.0f}**", "",
              "| id | 그림 | 뜻 | 라벨 점 | 연기 점 |", "|---|---|---|---|---|"]
        for k, ((ax, ay), (tx, ty), p) in s.anchors().items():
            L.append(f"| `{k}` | {p.name} | {p.meaning} | {ax:.1f}, {ay:.1f} | {tx:.1f}, {ty:.1f} |")
        L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------- icon

def icon_png(path, size=512):
    s = house()
    polys = []
    for p in s.parts:
        if p.kind == "line":
            continue
        pal = PAL["danger" if p.pid == "pillar-2" else p.pal]
        for face, ps in p.faces:
            polys.append((ps, pal[face]))
    xs = [x for ps, _ in polys for x, _ in ps]
    ys = [y for ps, _ in polys for _, y in ps]
    sc = (size * 0.78) / max(max(xs) - min(xs), max(ys) - min(ys))
    ox = size / 2 - (min(xs) + max(xs)) / 2 * sc
    oy = size / 2 - (min(ys) + max(ys)) / 2 * sc
    bg = (0xF4, 0xF1, 0xEA)
    px = [[bg] * size for _ in range(size)]
    hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    for ps, col in polys:
        q = [(x * sc + ox, y * sc + oy) for x, y in ps]
        c = hexrgb(col)
        y_lo, y_hi = int(min(y for _, y in q)), int(max(y for _, y in q)) + 1
        for yy in range(max(0, y_lo), min(size, y_hi)):
            cy = yy + 0.5
            xs_ = []
            for i in range(len(q)):
                (x1, y1), (x2, y2) = q[i], q[(i + 1) % len(q)]
                if (y1 <= cy < y2) or (y2 <= cy < y1):
                    xs_.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
            xs_.sort()
            for a, b in zip(xs_[::2], xs_[1::2]):
                for xx in range(max(0, int(a + 0.5)), min(size, int(b + 0.5))):
                    px[yy][xx] = c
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
            write(os.path.join(ex, f[:-5] + ".svg"), render(by_key[spec["template"]], spec))
    icon_png(os.path.join(ROOT, "plugin", ".claude-plugin", "icon.png"))
    print("built")


if __name__ == "__main__":
    main()
