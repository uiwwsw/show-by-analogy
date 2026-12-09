import unittest
import sys
import os
import json
import xml.etree.ElementTree as ET
import glob

# Add scripts dir to path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "plugin-renderer/skills/show-by-analogy/scripts"))

import render as r

sys.path.insert(0, os.path.join(ROOT, "tools"))
import build as b

LITE = os.path.join(ROOT, "plugin")
LITE_SKILL = os.path.join(LITE, "skills", "show-by-analogy")

class TestRender(unittest.TestCase):
    def test_scenes_render_no_spec(self):
        for scene in r.SCENES:
            svg = r.render(scene)
            ET.fromstring(svg)

    def test_examples_render(self):
        examples = glob.glob(os.path.join(ROOT, "plugin-renderer/skills/show-by-analogy/examples/*.json"))
        for f in examples:
            with open(f, encoding="utf-8") as jf:
                spec = json.load(jf)
            scene = r.BY_KEY[spec["template"]]

            # Normal render
            svg = r.render(scene, spec)
            ET.fromstring(svg)

            # Inline render
            svg_inline = r.render(scene, spec, inline=True)
            ET.fromstring(svg_inline)
            self.assertNotIn('display="none"', svg_inline)

    def test_committed_files_match(self):
        examples = glob.glob(os.path.join(ROOT, "plugin-renderer/skills/show-by-analogy/examples/*.json"))
        for f in examples:
            with open(f, encoding="utf-8") as jf:
                spec = json.load(jf)
            scene = r.BY_KEY[spec["template"]]
            base = os.path.splitext(f)[0]

            svg_path = base + ".svg"
            md_path = base + ".md"

            with open(svg_path, encoding="utf-8") as sf:
                self.assertEqual(sf.read(), r.render(scene, spec))

            with open(md_path, encoding="utf-8") as mf:
                self.assertEqual(mf.read(), r.map_md(spec, os.path.basename(base) + ".svg"))

    def test_templates_match(self):
        for scene in r.SCENES:
            svg_path = os.path.join(ROOT, f"plugin-renderer/skills/show-by-analogy/templates/{scene.key}.svg")
            with open(svg_path, encoding="utf-8") as f:
                self.assertEqual(f.read(), r.render(scene))

    def test_validation_errors(self):
        scene = r.BY_KEY["building/house"]

        # Unknown part id
        with self.assertRaises(SystemExit) as cm:
            r.render(scene, {"template": "building/house", "state": {"unknown": "broken"}})
        self.assertTrue(len(str(cm.exception)) > 0)

        # Unknown state
        with self.assertRaises(SystemExit) as cm:
            r.render(scene, {"template": "building/house", "state": {"pillar-1": "invalid"}})
        self.assertTrue(len(str(cm.exception)) > 0)

        # Tag without "part"
        with self.assertRaises(SystemExit) as cm:
            r.render(scene, {"template": "building/house", "tags": [{"text": "no part"}]})
        self.assertTrue(len(str(cm.exception)) > 0)

        # Bad spread pair
        with self.assertRaises(SystemExit) as cm:
            r.render(scene, {"template": "building/house", "spread": [["pillar-1", "foundation"]]})
        self.assertTrue(len(str(cm.exception)) > 0)

    def test_main_missing_file(self):
        with self.assertRaises(SystemExit) as cm:
            r.main(["non_existent.json"])
        self.assertIn("spec not found", str(cm.exception))

    def test_dynamic_sizing(self):
        scene = r.BY_KEY["building/house"]

        # Label width
        spec_short = {
            "template": "building/house",
            "tags": [{"part": "pillar-1", "text": "short"}]
        }
        spec_long = {
            "template": "building/house",
            "tags": [{"part": "pillar-1", "text": "이것은 아주 긴 한국어 텍스트입니다. 가로 폭이 늘어나야 합니다."}]
        }

        def get_vb_w(svg):
            root = ET.fromstring(svg)
            return float(root.attrib["viewBox"].split()[2])

        self.assertGreater(get_vb_w(r.render(scene, spec_long)), get_vb_w(r.render(scene, spec_short)))

        # ViewBox height growth
        spec_1 = {
            "template": "building/house",
            "tags": [{"part": "pillar-1", "text": "one"}]
        }
        # building/house parts: foundation, pipe, pillar-1, pillar-2, pillar-3, door, floor, roof
        spec_8 = {
            "template": "building/house",
            "tags": [
                {"part": "foundation", "text": "1"},
                {"part": "pipe", "text": "2"},
                {"part": "pillar-1", "text": "3"},
                {"part": "pillar-2", "text": "4"},
                {"part": "pillar-3", "text": "5"},
                {"part": "door", "text": "6"},
                {"part": "floor", "text": "7"},
                {"part": "roof", "text": "8"}
            ]
        }

        def get_vb_y_h(svg):
            root = ET.fromstring(svg)
            vb = [float(x) for x in root.attrib["viewBox"].split()]
            return vb[1], vb[3]

        y0, h1 = get_vb_y_h(r.render(scene, spec_1))
        _, h8 = get_vb_y_h(r.render(scene, spec_8))
        self.assertGreater(h8, h1)

        # Check all labels within viewBox
        svg8 = r.render(scene, spec_8)
        root = ET.fromstring(svg8)
        namespace = {'svg': 'http://www.w3.org/2000/svg'}
        texts = root.findall(".//svg:text", namespace)
        for t in texts:
            y = float(t.attrib["y"])
            self.assertLess(y, y0 + h8)

    def test_map_md_formatting(self):
        spec = {
            "template": "building/house",
            "state": {"pillar-1": "broken", "pillar-2": "warn"},
            "map": {
                "pillar-1": {
                    "target": "target|with|pipe\nand newline",
                    "options": [
                        {"say": "say A", "do": "do A"},
                        {"say": "say B", "do": "do B"}
                    ]
                },
                "pillar-2": {
                    "target": "target 2",
                    "options": [
                        {"say": "say C", "do": "do C"}
                    ]
                }
            }
        }
        md = r.map_md(spec, "test.svg")

        # Escape pipe and newline
        self.assertIn("target\\|with\\|pipe and newline", md)

        # Options restart at A
        # pillar-1 options: A, B
        # pillar-2 options: A
        self.assertIn("| `pillar-1` | A |", md)
        self.assertIn("| `pillar-1` | B |", md)
        self.assertIn("| `pillar-2` | A |", md)

    def test_rect_background(self):
        scene = r.BY_KEY["building/house"]
        for spec in [None, {"template": "building/house"}]:
            for inline in [False, True]:
                svg = r.render(scene, spec, inline=inline)
                root = ET.fromstring(svg)
                rect = root.find("{http://www.w3.org/2000/svg}rect")
                self.assertIsNotNone(rect)
                self.assertEqual(rect.attrib["fill"], "#FFFFFF")
                self.assertEqual(rect.attrib["rx"], "6")

                vb = [float(x) for x in root.attrib["viewBox"].split()]
                self.assertEqual(float(rect.attrib["x"]), vb[0])
                self.assertEqual(float(rect.attrib["y"]), vb[1])
                self.assertEqual(float(rect.attrib["width"]), vb[2])
                self.assertEqual(float(rect.attrib["height"]), vb[3])

    def test_name_captions_and_tag_prefixes(self):
        scene = r.BY_KEY["building/house"]

        # 1. Caption for untagged part with name
        spec = {
            "template": "building/house",
            "map": {"pillar-1": {"name": "회원"}}
        }
        svg = r.render(scene, spec)
        self.assertIn(">회원</text>", svg)
        self.assertIn('font-size="11"', svg)

        # 2. Name prefix for tagged part
        spec = {
            "template": "building/house",
            "map": {"pillar-1": {"name": "회원"}},
            "tags": [{"part": "pillar-1", "text": "상태 확인"}]
        }
        svg = r.render(scene, spec)
        self.assertIn(">회원 · 상태 확인</text>", svg)
        self.assertIn('font-size="12"', svg)

    def test_eight_captions_layout(self):
        scene = r.BY_KEY["building/house"]
        parts = ["foundation", "pipe", "pillar-1", "pillar-2", "pillar-3", "door", "floor", "roof"]
        spec = {
            "template": "building/house",
            "map": {p: {"name": f"Name {p}"} for p in parts}
        }
        svg = r.render(scene, spec)
        root = ET.fromstring(svg)
        vb = [float(x) for x in root.attrib["viewBox"].split()]
        y0, h = vb[1], vb[3]

        namespace = {'svg': 'http://www.w3.org/2000/svg'}
        texts = root.findall(".//svg:text", namespace)

        # All 8 names present
        self.assertEqual(len(texts), 8)

        ys = []
        for t in texts:
            y = float(t.attrib["y"])
            # Inside viewBox
            self.assertGreaterEqual(y, y0)
            self.assertLessEqual(y, y0 + h)
            ys.append(y)

        # No two captions share the same y
        self.assertEqual(len(set(ys)), 8)

    def test_name_validation(self):
        scene = r.BY_KEY["building/house"]
        with self.assertRaises(SystemExit) as cm:
            r.render(scene, {"template": "building/house", "map": {"pillar-1": {"name": 123}}})
        self.assertIn('map entry "pillar-1" "name" not a string', str(cm.exception))

    def test_map_md_names(self):
        spec = {
            "template": "building/house",
            "state": {"pillar-1": "broken"},
            "map": {
                "pillar-1": {"name": "주문", "target": "src/order"},
                "pillar-2": {"name": "회원", "target": "src/user"}
            }
        }
        md = r.map_md(spec, "test.svg")

        # Problem part
        self.assertIn("`pillar-1` 기둥 1 (주문)", md)
        # Healthy part
        self.assertIn("`pillar-2` 기둥 2 (회원) = src/user", md)



class TestDirectoryEdition(unittest.TestCase):
    """plugin/ is the script-free edition that tools/build.py derives from plugin-renderer/."""

    def disk(self):
        out = {}
        for d, _, fs in os.walk(LITE):
            for f in fs:
                full = os.path.join(d, f)
                with open(full, "rb") as fh:
                    out[os.path.relpath(full, LITE).replace(os.sep, "/")] = fh.read()
        return out

    def read(self, rel):
        with open(os.path.join(LITE_SKILL, rel), encoding="utf-8") as f:
            return f.read()

    def test_lite_up_to_date(self):
        want, have = b.lite_files(), self.disk()
        self.assertEqual(sorted(want), sorted(have))
        for rel in want:
            self.assertEqual(want[rel], have[rel], rel + " is stale: run python3 tools/build.py")

    def test_lite_has_no_scripts(self):
        for rel, data in self.disk().items():
            self.assertIn(os.path.splitext(rel)[1].lower(), b.ALLOWED, rel)
            self.assertFalse(rel.endswith(".py"), rel)
            if rel.endswith(".md"):
                text = data.decode("utf-8")
                for word in ("render.py", "scripts/", "<!-- edition", "<!-- /edition"):
                    self.assertNotIn(word, text, rel)

    def test_to_lite(self):
        self.assertEqual(b.to_lite("a\n<!-- edition:x -->\nold\n<!-- /edition -->\nb\n", {"x": "new"}, "t.md"), "a\nnew\nb\n")
        self.assertEqual(b.to_lite("p <!-- edition:x -->old<!-- /edition --> q", {"x": "new"}, "t.md"), "p new q")
        self.assertEqual(b.to_lite("<!-- edition:x -->o<!-- /edition -->", {"x": "a\\|b"}, "t.md"), "a\\|b")
        with self.assertRaises(SystemExit):
            b.to_lite("<!-- edition:y -->old<!-- /edition -->", {"x": "new"}, "t.md")
        with self.assertRaises(SystemExit):
            b.to_lite("run render.py", {}, "t.md")

    def test_read_blocks(self):
        blocks = b.read_blocks("<!-- block:a -->\n\none\ntwo\n\n<!-- block:b-2 -->\nthree\n")
        self.assertEqual(blocks, {"a": "one\ntwo", "b-2": "three"})

    # The two tests below follow section 3 of the directory edition's SKILL.md literally, reading the
    # numbers from its parts.md and the markup from its own code blocks, and compare with the renderer.

    def coords(self, template):
        """Label points and label column x of one template, read from the directory edition's parts.md."""
        import re
        section = self.read("references/parts.md").split(f"## `{template}`")[1].split("\n## ")[0]
        lx = float(re.search(r"라벨 칸 x: `([-\d.]+)`", section).group(1))
        points = {m.group(1): (float(m.group(2)), float(m.group(3)))
                  for m in re.finditer(r"^\| `([\w-]+)` \|.*\| `([-\d.]+), ([-\d.]+)` \|$", section, re.M)}
        return lx, points

    def test_switching_states_by_hand_matches_renderer(self):
        examples = glob.glob(os.path.join(LITE_SKILL, "examples", "*.json"))
        self.assertTrue(examples)
        for f in examples:
            with open(f, encoding="utf-8") as jf:
                spec = json.load(jf)
            scene = r.BY_KEY[spec["template"]]
            svg = self.read(f"templates/{spec['template']}.svg")
            for part, st in spec.get("state", {}).items():                      # step 2
                self.assertIn(f'<g id="{part}-ok">', svg)
                self.assertIn(f'<g id="{part}-{st}" display="none">', svg)
                svg = svg.replace(f'<g id="{part}-ok">', f'<g id="{part}-ok" display="none">')
                svg = svg.replace(f'<g id="{part}-{st}" display="none">', f'<g id="{part}-{st}">')
            for a, c in spec.get("spread", []):                                 # step 3
                pid = f"spread-{a}-{c}" if f'id="spread-{a}-{c}"' in svg else f"spread-{c}-{a}"
                line = next(x for x in svg.split("\n") if f'id="{pid}"' in x)
                self.assertTrue(line.endswith(' display="none"/>'), line)
                svg = svg.replace(line, line[:-len(' display="none"/>')] + "/>")
            plain = {"template": spec["template"], "state": spec.get("state", {}), "spread": spec.get("spread", [])}
            self.assertEqual(svg, r.render(scene, plain), os.path.basename(f))

    def test_label_snippets_match_renderer(self):
        import re
        with open(os.path.join(LITE_SKILL, "examples", "house.json"), encoding="utf-8") as jf:
            spec = json.load(jf)
        tag_snip, name_snip = [[x.strip() for x in block.strip().split("\n")]
                               for block in re.findall(r"```svg\n(.*?)```", self.read("SKILL.md"), re.S)]
        self.assertEqual((len(tag_snip), len(name_snip)), (5, 3))
        lx, points = self.coords(spec["template"])
        tagged = {t["part"]: t for t in spec["tags"]}
        names = {k: v["name"] for k, v in spec["map"].items() if v.get("name")}
        items = [("tag", t["part"]) for t in spec["tags"]] + [("name", k) for k in names if k not in tagged]
        items.sort(key=lambda it: points[it[1]][1])
        self.assertTrue(any(kind == "name" for kind, _ in items))

        def fill(line, ax, ay, ly, words):
            for token, value in (("LX-8", lx - 8), ("LX-2", lx - 2), ("AY+4", ay + 4), ("LY+18", ly + 18), ("LY+4", ly + 4),
                                 ("AX", ax), ("AY", ay), ("LX", lx), ("LY", ly)):
                line = line.replace(token, f"{value:.1f}")
            for token, value in words:
                line = line.replace(f">{token}<", f">{value}<")
            return line

        got, ly, gap = [], None, 0
        for kind, part in items:
            ax, ay = points[part]
            ly = ay if ly is None else max(ay, ly + gap)
            if kind == "tag":
                t = tagged[part]
                label = f"{t['n']} " + (f"{names[part]} · " if part in names else "") + t["text"]
                words = (("N 이름 · 상태: 원인", label), ("N", t["n"]), ("근거", t.get("ref", "")))
                got += [fill(x, ax, ay, ly, words) for x in (tag_snip if t.get("ref") else tag_snip[:-1])]
                gap = 32
            else:
                got += [fill(x, ax, ay, ly, (("이름", names[part]),)) for x in name_snip]
                gap = 20
        drawn = r.render(r.BY_KEY[spec["template"]], spec)
        want = [x.strip() for x in re.search(r'<g id="tags">\n(.*?)\n  </g>', drawn, re.S).group(1).split("\n")]
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
