"""Apply states and labels to a template. Coordinates are never chosen by hand.

    python apply.py spec.json out.svg

spec.json:
{
  "template": "building/house",            # templates/<world>/<archetype>.svg
  "danger": ["pillar-2"],                  # red part
  "wip":    ["roof"],                      # yellow dashed part (unfinished)
  "crack":  ["pillar-2"],                  # structural defect mark
  "smoke":  ["svc-1"],                     # performance / overload
  "tags": [ {"part": "pillar-2", "text": "(순환 의존)",
             "ref": "src/order.ts:42", "href": "src/order.ts#L42"} ]
}
Every id must exist in the template, or the script stops with the list of valid ids.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "templates")
q = lambda t: f"{{{NS}}}{t}"


def parts(root):
    """id -> list of elements (a grouped part like 'stairs' maps to all steps)."""
    out = {}
    for el in root.iter():
        if "data-ax" not in el.attrib:
            continue
        key = el.get("data-group") or el.get("id")
        out.setdefault(key, []).append(el)
    return out


def add_cls(el, c):
    el.set("class", (el.get("class", "") + " " + c).strip())


def anchor(els, key="ax"):
    el = els[len(els) // 2]
    return float(el.get("data-ax")), float(el.get("data-ay"))


def top(els):
    x, y = els[-1].get("data-top").split(",")
    return float(x), float(y)


def main(spec_path, out_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    tree = ET.parse(os.path.join(TPL, spec["template"] + ".svg"))
    root = tree.getroot()
    P = parts(root)
    used = set()
    for k in ("danger", "wip", "crack", "smoke"):
        used.update(spec.get(k, []))
    used.update(t["part"] for t in spec.get("tags", []))
    bad = sorted(used - P.keys())
    if bad:
        sys.exit(f"unknown part id(s): {bad}\nvalid: {sorted(P)}")

    for k in ("danger", "wip"):
        for pid in spec.get(k, []):
            for el in P[pid]:
                add_cls(el, k)

    fx = root.find(q("g") + "[@id='fx']")
    for pid in spec.get("crack", []):
        x, y = anchor(P[pid])
        d = f"M{x-6:.1f},{y-22:.1f} l7,9 l-6,7 l8,10 l-5,8 l6,9"
        ET.SubElement(fx, q("path"), {"class": "crack", "d": d})
    for pid in spec.get("smoke", []):
        x, y = top(P[pid])
        for dx, dy, r in ((0, -10, 9), (10, -24, 12), (22, -40, 8)):
            ET.SubElement(fx, q("circle"), {"class": "smoke", "cx": f"{x+dx:.1f}",
                                            "cy": f"{y+dy:.1f}", "r": str(r)})

    tags = root.find(q("g") + "[@id='tags']")
    lx = float(root.get("data-label-x"))
    items = sorted(spec.get("tags", []), key=lambda t: anchor(P[t["part"]])[1])
    last = -1e9
    for t in items:
        ax, ay = anchor(P[t["part"]])
        ly = max(ay, last + 32)  # stack labels without overlap
        last = ly
        ET.SubElement(tags, q("circle"), {"class": "dot", "cx": f"{ax:.1f}", "cy": f"{ay:.1f}", "r": "3"})
        ET.SubElement(tags, q("polyline"), {"class": "lead",
                      "points": f"{ax:.1f},{ay:.1f} {lx-8:.1f},{ly:.1f} {lx-2:.1f},{ly:.1f}"})
        txt = ET.SubElement(tags, q("text"), {"class": "tag", "x": f"{lx:.1f}", "y": f"{ly+4:.1f}"})
        txt.text = t["text"]
        if t.get("ref"):
            parent = tags
            if t.get("href"):
                parent = ET.SubElement(tags, q("a"), {"href": t["href"]})
            r = ET.SubElement(parent, q("text"), {"class": "ref", "x": f"{lx:.1f}", "y": f"{ly+18:.1f}"})
            r.text = t["ref"]

    tree.write(out_path, encoding="utf-8", xml_declaration=False)
    print("wrote", out_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
