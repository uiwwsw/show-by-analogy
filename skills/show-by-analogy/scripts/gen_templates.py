"""Generate world templates from shared isometric primitives.

All templates share one style (references/style.md). Run from anywhere:
    python gen_templates.py
Writes ../templates/<world>/<archetype>.svg. Do not hand-edit the outputs.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "templates")

U = 22  # px per unit
C30, S30 = math.cos(math.radians(30)), 0.5
LABEL_COL = 170  # px reserved on the right for labels

STYLE = """
  <style>
    .t{fill:#EEEAE2}.l{fill:#D9D3C7}.r{fill:#C4BDAF}
    .part polygon,.fx-anchor{stroke:#4A4A4A;stroke-width:1.25;stroke-linejoin:round}
    .accent .t{fill:#DCE6F0}.accent .l{fill:#B9CCE0}.accent .r{fill:#9DB6D0}
    .danger .t{fill:#F6C9C5}.danger .l{fill:#EBA39D}.danger .r{fill:#DC8178}
    .danger polygon{stroke:#B3261E;stroke-width:2}
    .wip .t{fill:#F8E7B0}.wip .l{fill:#EFD58A}.wip .r{fill:#E2C266}
    .wip polygon{stroke-dasharray:5 3}
    .road{fill:none;stroke:#9AA0A6;stroke-width:9;stroke-linecap:round;stroke-linejoin:round}
    .road.danger{stroke:#DC8178}.road.wip{stroke:#E2C266;stroke-dasharray:6 4}
    .pipe{fill:none;stroke:#5B84B1;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}
    .pipe.danger{stroke:#B3261E}.pipe.wip{stroke:#E2C266;stroke-dasharray:6 4}
    .crack{fill:none;stroke:#B3261E;stroke-width:2;stroke-linecap:round}
    .smoke{fill:#8E8E8E;opacity:.55}
    .tag{font:600 12px sans-serif;fill:#B3261E}
    .ref{font:11px ui-monospace,monospace;fill:#666}
    .lead{stroke:#B3261E;stroke-width:1;fill:none}
    .dot{fill:#B3261E}
  </style>"""


class Scene:
    def __init__(self, title):
        self.title = title
        self.items = []
        self.pts = []

    def P(self, x, y, z=0.0):
        p = ((x - y) * C30 * U, (x + y) * S30 * U - z * U)
        self.pts.append(p)
        return p

    @staticmethod
    def fmt(ps):
        return " ".join(f"{a:.1f},{b:.1f}" for a, b in ps)

    def _part(self, pid, name, faces, anchor, top, extra_cls=""):
        ax, ay = anchor
        body = "".join(f'<polygon class="{c}" points="{self.fmt(ps)}"/>' for c, ps in faces)
        cls = f"part {extra_cls}".strip()
        self.items.append(
            f'  <g id="{pid}" class="{cls}" data-ax="{ax:.1f}" data-ay="{ay:.1f}" '
            f'data-top="{top[0]:.1f},{top[1]:.1f}"><title>{name}</title>{body}</g>'
        )

    def box(self, pid, name, x, y, z, w, d, h, cls=""):
        P = self.P
        top = [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)]
        left = [P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)]
        right = [P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)]
        anchor = P(x + w, y + d / 2, z + h / 2)
        self._part(pid, name, [("t", top), ("l", left), ("r", right)], anchor,
                   P(x + w / 2, y + d / 2, z + h), cls)

    def pyramid(self, pid, name, x, y, z, w, d, h):
        P = self.P
        apex = P(x + w / 2, y + d / 2, z + h)
        left = [P(x, y + d, z), P(x + w, y + d, z), apex]
        right = [P(x + w, y, z), P(x + w, y + d, z), apex]
        self._part(pid, name, [("l", left), ("r", right)],
                   P(x + w * 0.85, y + d * 0.6, z + h * 0.35), apex)

    def line(self, pid, name, cls, pts3):
        ps = [self.P(*p) for p in pts3]
        mid = ps[len(ps) // 2]
        self.items.append(
            f'  <polyline id="{pid}" class="{cls}" data-ax="{mid[0]:.1f}" data-ay="{mid[1]:.1f}" '
            f'data-top="{mid[0]:.1f},{mid[1]:.1f}" points="{self.fmt(ps)}"><title>{name}</title></polyline>'
        )

    def svg(self):
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        pad = 24
        x0, y0 = min(xs) - pad, min(ys) - pad - 40  # headroom for smoke
        w = max(xs) - x0 + pad + LABEL_COL
        h = max(ys) - y0 + pad
        label_x = max(xs) + pad
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}" '
            f'data-label-x="{label_x:.0f}" role="img" aria-label="{self.title}">\n'
            f"  <title>{self.title}</title>{STYLE}\n"
            + "\n".join(self.items)
            + '\n  <g id="fx"></g>\n  <g id="tags"></g>\n</svg>\n'
        )


def house():
    """Monolith: one pavilion. Pillars = core modules."""
    s = Scene("단독주택 (모놀리스)")
    s.box("foundation", "기초", 0, 0, 0, 10, 10, 0.6)
    s.line("pipe", "배관", "pipe", [(10.4, 2, 0), (10.4, 2, 6.0), (11.6, 2, 6.8)])
    for i, x in enumerate((0.8, 4.6, 8.4), 1):
        s.box(f"pillar-{i}", f"기둥 {i}", x, 8.4, 0.6, 0.8, 0.8, 5)
    s.box("door", "출입문", 2.3, 9.4, 0.6, 1.6, 0.25, 2.8, "accent")
    s.box("floor", "층 바닥", 0, 0, 5.6, 10, 10, 0.6)
    s.pyramid("roof", "지붕", -0.5, -0.5, 6.2, 11, 11, 3.6)
    return s


def complex_():
    """Microservices: several towers on shared ground, connected by roads."""
    s = Scene("아파트 단지 (마이크로서비스)")
    s.box("foundation", "공용 부지", 0, 0, 0, 16, 13, 0.5)
    s.line("net-1", "도로 1", "road", [(2.7, 4.4, 0.5), (2.7, 9.4, 0.5), (8.3, 9.4, 0.5), (8.3, 7.9, 0.5)])
    s.line("net-2", "도로 2", "road", [(10.0, 6.2, 0.5), (13.5, 6.2, 0.5), (13.5, 8.0, 0.5)])
    s.box("svc-1", "1동", 1, 1, 0.5, 3.4, 3.4, 7)
    s.box("svc-2", "2동", 6.6, 4.5, 0.5, 3.4, 3.4, 5.2)
    s.box("svc-3", "3동", 11.8, 8, 0.5, 3.4, 3.4, 3.6)
    s.box("door", "정문", 1.5, 12.3, 0.5, 2.4, 0.4, 1.8, "accent")
    return s


def mixed_use():
    """Frontend/backend split: shop downstairs, office upstairs, stairs between."""
    s = Scene("상가주택 (프론트·백 분리)")
    s.box("foundation", "기초", 0, 0, 0, 11, 9, 0.5)
    s.line("pipe", "배관", "pipe", [(11.4, 1.5, 0), (11.4, 1.5, 6.4), (12.4, 1.5, 7.0)])
    s.box("shop", "1층 상가", 0.5, 0.5, 0.5, 8.5, 7.5, 3)
    s.box("awning", "차양", 0.5, 8.0, 2.7, 8.5, 1.0, 0.25, "accent")
    s.box("door", "출입문", 3.6, 8.0, 0.5, 1.8, 0.2, 2.1, "accent")
    for i in range(6):  # external stair on the right
        s.box(f"stairs-step-{i}", "계단", 9.2, 6.6 - i * 1.0, 0.5, 1.4, 1.0, 0.6 * (i + 1),
              "stairs")
    s.box("floor", "층 바닥", 0.3, 0.3, 3.5, 8.9, 7.9, 0.4)
    s.box("office", "2층 사무실", 1, 1, 3.9, 7.5, 6.5, 3.0)
    s.box("roof", "옥상", 0.8, 0.8, 6.9, 7.9, 6.9, 0.3)
    return s


def main():
    d = os.path.join(OUT, "building")
    os.makedirs(d, exist_ok=True)
    for name, fn in (("house", house), ("complex", complex_), ("mixed-use", mixed_use)):
        svg = fn().svg()
        if name == "mixed-use":  # group stair steps so the whole stair is one part
            svg = svg.replace('class="part stairs"', 'class="part stairs" data-group="stairs"')
        with open(os.path.join(d, f"{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print("wrote", name)


if __name__ == "__main__":
    main()
