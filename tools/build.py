"""Build the generated files. Drawing lives in plugin-renderer/skills/show-by-analogy/scripts/render.py.

    python tools/build.py            # add --icon to redraw the listing icon

Writes, in the renderer edition (plugin-renderer/, the source of truth):
  skills/show-by-analogy/templates/<world>/<shape>.svg   every part drawn in three states
  skills/show-by-analogy/references/parts.md             part ids and meanings
  skills/show-by-analogy/examples/<name>.svg, .md        from examples/<name>.json
  .claude-plugin/icon.png                                512px listing icon (only when missing, or with --icon)

and from it:
  plugin/                         the directory edition: the same skill without scripts/, for plugin
                                  directories that take no scripts. Passages marked
                                  <!-- edition:NAME -->...<!-- /edition --> in the renderer edition's
                                  Markdown are swapped for the block NAME of tools/directory-edition.md,
                                  and parts.md gains the coordinates needed to place labels by hand.
  prototype/<name>-animated.svg   the examples with the wobble switched on (local preview)
  show-by-analogy.zip             the renderer edition's skill, for uploading as a standalone skill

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
import re
import shutil
import struct
import sys
sys.dont_write_bytecode = True
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = os.path.join(ROOT, "plugin-renderer")
LITE = os.path.join(ROOT, "plugin")
SKILL = os.path.join(FULL, "skills", "show-by-analogy")
BLOCKS = os.path.join(ROOT, "tools", "directory-edition.md")
# What a plugin directory takes from an unverified publisher, plus the SVG templates.
ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg"}
sys.path.insert(0, os.path.join(SKILL, "scripts"))
from render import (INK, LINE_C, PAPER, SCENES, SINK, BY_KEY, box_faces, house, map_md, render)  # noqa: E402

def parts_md(lite=False):
    """lite=True: the directory edition's table, with the coordinates for placing labels by hand."""
    if lite:
        L = ["# 부위 표", "",
             "스펙(`state`, `tags`, `map`)에 쓰는 부위 id와 `spread`에 쓰는 쌍, 라벨을 그릴 때 쓰는 좌표예요.", ""]
    else:
        L = ["# 부위 표 (자동 생성: tools/build.py, 직접 고치지 않음)", "",
             "스펙(`state`, `tags`, `map`)에 쓰는 부위 id와 `spread`에 쓰는 쌍이에요. 좌표는 `scripts/render.py`가 계산해요.", ""]
    for s in SCENES:
        L += [f"## `{s.key}` {s.title}", "", f"언제: {s.when}", ""]
        if lite:
            x0, y0, w, h, lx = s.bounds()
            L += [f"그림 틀(viewBox): `{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}` · 라벨 칸 x: `{lx:.1f}`", "",
                  "| id | 그림 | 뜻 | 라벨 점 |", "|---|---|---|---|"]
        else:
            L += ["| id | 그림 | 뜻 |", "|---|---|---|"]
        for k, parts in s.keys().items():
            row = f"| `{k}` | {parts[0].name} | {parts[0].meaning} |"
            if lite:
                ax, ay = s.anchor(k)[0]
                row += f" `{ax:.1f}, {ay:.1f}` |"
            L.append(row)
        if s.links:
            L += ["", "spread 쌍: " + ", ".join(f'`["{a}", "{b}"]`' for a, b in s.links)]
        L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------- directory edition (no scripts)

EDITION = re.compile(r"<!-- edition:([\w-]+) -->\n?(.*?)\n?<!-- /edition -->", re.S)


def read_blocks(text):
    """tools/directory-edition.md: a `<!-- block:NAME -->` line starts a block that runs to the next one."""
    blocks, name = {}, None
    for line in text.split("\n"):
        m = re.fullmatch(r"<!-- block:([\w-]+) -->", line.strip())
        if m:
            name = m.group(1)
            blocks[name] = []
        elif name is not None:
            blocks[name].append(line)
    return {k: "\n".join(v).strip("\n") for k, v in blocks.items()}


def to_lite(text, blocks, path):
    """Swap every marked passage for its directory-edition block."""
    def swap(m):
        if m.group(1) not in blocks:
            raise SystemExit(f"{path}: no block {m.group(1)} in tools/directory-edition.md")
        return blocks[m.group(1)]
    out = EDITION.sub(swap, text)
    for word in ("render.py", "scripts/"):
        if word in out:
            raise SystemExit(f"{path}: directory edition still mentions the renderer script ({word})")
    return out


def lite_files():
    """Every file of the directory edition as {path under plugin/: bytes}, built from the renderer edition."""
    with open(BLOCKS, encoding="utf-8") as f:
        blocks = read_blocks(f.read())
    out = {}
    meta = os.path.join(FULL, ".claude-plugin")
    for f in sorted(os.listdir(meta)):
        if not f.startswith("."):
            with open(os.path.join(meta, f), "rb") as fh:
                out[".claude-plugin/" + f] = fh.read()
    for d, dirs, fs in os.walk(SKILL):
        dirs[:] = sorted(x for x in dirs if x not in ("scripts", "__pycache__"))
        for f in sorted(fs):
            if f.startswith("."):
                continue
            full = os.path.join(d, f)
            rel = os.path.relpath(full, SKILL).replace(os.sep, "/")
            if rel == "references/parts.md":
                data = parts_md(lite=True).encode("utf-8")
            elif f.endswith(".md"):
                with open(full, encoding="utf-8") as fh:
                    data = to_lite(fh.read(), blocks, rel).encode("utf-8")
            else:
                with open(full, "rb") as fh:
                    data = fh.read()
            out["skills/show-by-analogy/" + rel] = data
    for rel in out:
        if os.path.splitext(rel)[1].lower() not in ALLOWED:
            raise SystemExit(f"plugin/{rel}: a plugin directory does not take this file type")
    return out


def build_lite():
    files = lite_files()
    if os.path.isdir(LITE):
        shutil.rmtree(LITE)
    for rel, data in files.items():
        path = os.path.join(LITE, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)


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
    # The PNG bytes depend on the zlib at hand although the picture does not, so it is not redrawn every run.
    icon = os.path.join(FULL, ".claude-plugin", "icon.png")
    if "--icon" in sys.argv or not os.path.exists(icon):
        icon_png(icon)
    build_lite()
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
