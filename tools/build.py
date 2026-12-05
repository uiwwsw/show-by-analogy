"""Build the static files under plugin/. Drawing lives in plugin/skills/show-by-analogy/scripts/render.py.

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
import os
import struct
import sys
sys.dont_write_bytecode = True
import zipfile
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SKILL = os.path.join(ROOT, "plugin", "skills", "show-by-analogy")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
from render import (INK, LINE_C, PAPER, SCENES, SINK, BY_KEY, box_faces, house, map_md, render)  # noqa: E402

def parts_md():
    L = ["# 부위 표 (자동 생성: tools/build.py, 직접 고치지 않음)", "",
         "스펙(`state`, `tags`, `map`)에 쓰는 부위 id와 `spread`에 쓰는 쌍이에요. 좌표는 `scripts/render.py`가 계산해요.", ""]
    for s in SCENES:
        L += [f"## `{s.key}` {s.title}", "", f"언제: {s.when}", "",
              "| id | 그림 | 뜻 |", "|---|---|---|"]
        for k, parts in s.keys().items():
            L.append(f"| `{k}` | {parts[0].name} | {parts[0].meaning} |")
        if s.links:
            L += ["", "spread 쌍: " + ", ".join(f'`["{a}", "{b}"]`' for a, b in s.links)]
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
    ex = os.path.join(SKILL, "examples")
    for f in sorted(os.listdir(ex)):
        if f.endswith(".json"):
            spec = json.load(open(os.path.join(ex, f), encoding="utf-8"))
            sc = BY_KEY[spec["template"]]
            write(os.path.join(ex, f[:-5] + ".svg"), render(sc, spec))
            write(os.path.join(ex, f[:-5] + ".md"), map_md(spec, f[:-5] + ".svg"))
            write(os.path.join(ROOT, "prototype", f[:-5] + "-animated.svg"), render(sc, spec, animate=True))
    icon_png(os.path.join(ROOT, "plugin", ".claude-plugin", "icon.png"))
    with zipfile.ZipFile(os.path.join(ROOT, "show-by-analogy.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(SKILL):
            for f in sorted(fs):
                if "__pycache__" in d or f.endswith(".pyc"):
                    continue
                full = os.path.join(d, f)
                z.write(full, os.path.join("show-by-analogy", os.path.relpath(full, SKILL)))
    print("built")


if __name__ == "__main__":
    main()
