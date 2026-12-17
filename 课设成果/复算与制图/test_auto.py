"""第 2 组原题回归试验。所有破坏性场景仅操作内存副本或临时目录。"""

from __future__ import annotations

import json
import shutil
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from math import hypot, isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import beam
import project as pr
import rebuild
import spatial
import verify


class NumericalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pr.read_data()

    def test_published_numbers(self):
        with redirect_stdout(StringIO()):
            verify.numbers(self.data)

    def test_curve_template(self):
        """旋转可改变曲线板方向，缩印、漏点或局部错位均应被检出。"""

        def h(x):
            return self.data["A"]["p"]["Md"] / 20 * x * (784 - x) / 392**2

        for a, b in [(0, 220), (180, 392)]:
            dx, dy = b - a, h(b) - h(a)
            length = hypot(dx, dy)
            points = []
            for i in range(4 * (b - a) + 1):
                u = i / 4
                v = h(a + u) - h(a)
                points.append((5 + (u * dx + v * dy) / length, 9 + (v * dx - u * dy) / length))
            restored = verify.check_curve(points, a, b)
            self.assertAlmostEqual(restored[196][0], 196)
            self.assertAlmostEqual(restored[196][1], h(196))
            offset = points.copy()
            offset[80] = (points[80][0], points[80][1] + 0.1)
            for invalid in [
                offset,
                points[:12] + points[13:],
                [(x * 0.99, y * 0.99) for x, y in points],
            ]:
                with self.assertRaises(ValueError):
                    verify.check_curve(invalid, a, b)

    def test_handplot_steps(self):
        """只校核发布的离线文件，不依赖浏览器或制图包。"""
        verify.check_steps(pr.ROOT.parent, self.data)
        html = (pr.ROOT.parent / pr.STEPS).read_text(encoding="utf-8")
        raw = html.split('type="application/json">')[1].split("</script>")[0]
        with TemporaryDirectory() as name:
            folder = Path(name)
            (folder / pr.ROOT.name).mkdir()
            (folder / pr.STEPS).parent.mkdir()
            shutil.copy2(pr.ROOT / "分步画法.html.in", folder / pr.ROOT.name)
            for key, attr in [("points", "h"), ("levels", "cross"), ("bends", "T")]:
                bad = json.loads(raw)
                bad[key][0][attr] += 0.1
                (folder / pr.STEPS).write_text(html.replace(raw, json.dumps(bad)), encoding="utf-8")
                with self.subTest(key=key), self.assertRaises(ValueError):
                    verify.check_steps(folder, self.data)

    def test_group_2(self):
        for attr, v in [
            ("砼等级", "C30"),
            ("参数序号", "3"),
            ("主筋等级", "HRB500"),
            ("设计使用年限", "50"),
            ("结构重要性等级", "一级"),
            ("环境类别", "I"),
        ]:
            with self.subTest(attr=attr):
                src = deepcopy(self.data["原始资料"])
                src["person"][attr if attr != "主筋等级" else "钢筋级别"] = v
                with self.assertRaises(ValueError):
                    pr.select(src)

    def test_duplicated_or_dropped_row(self):
        for change in ["duplicate", "drop"]:
            src = deepcopy(self.data["原始资料"])
            if change == "duplicate":
                src["groups"].append(src["groups"][1])
            else:
                del src["groups"][1]
            with self.assertRaises(ValueError):
                pr.select(src)

    def test_assignment_partial_files(self):
        with TemporaryDirectory() as name:
            folder = Path(name)
            (folder / pr.TASK).write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                pr.assignment(folder)

    def test_json_and_snapshot_edits(self):
        with TemporaryDirectory() as name:
            folder = Path(name)
            for item in (*pr.SOURCES, pr.SNAPSHOT, pr.DATA):
                shutil.copy2(pr.ROOT / item, folder / item)
            pr.read_data(folder)
            for item in (pr.DATA, pr.SNAPSHOT, "beam.py"):
                path = folder / item
                old = path.read_bytes()
                if item.endswith(".json"):
                    payload = json.loads(old)
                    if item == pr.DATA:
                        payload["A"]["f"]["sec"][0]["Mu"] += 0.001
                    else:
                        payload["groups"][1][2] = "1199.25"
                    path.write_text(json.dumps(payload), encoding="utf-8")
                else:
                    path.write_bytes(old + b"\n")
                with self.assertRaises(ValueError):
                    pr.read_data(folder)
                path.write_bytes(old)

    def test_independent_detects_edited_results(self):
        mutations = [
            ("A", "p", "Md"),
            ("A", "s", "checks", 0, "vsb"),
            ("A", "s", "checks", 0, "hits", 0, "u"),
            ("A", "s", "checks", 0, "trace", 0, "res"),
            ("A", "j", "samples", 1, "n"),
            ("A", "j", "samples", 2, "mr"),
            ("A", "j", "samples", -1, "trueX"),
            ("A", "j", "samples", -1, "trueMr"),
            ("A", "j", "straight3"),
            ("A", "j", "intervals", 1, "gap"),
            ("A", "node", "C"),
            ("A", "c", "rows", 4, "real", "Icr"),
            ("A", "c", "neg", "x"),
            ("A", "f", "widths", 4, "w"),
            ("A", "w", "B"),
            ("A", "w", "cases", 0, "parts", 2, "inc"),
            ("A", "w", "table", 3, "v"),
            ("g", "steel", "rows", 2, "length"),
            ("g", "steel", "total"),
            ("g", "ties", 4),
            ("g", "turns", 9),
            ("g", "seams", "totalMetres"),
            ("g", "seams", "short", 1, "centers", 2),
            ("g", "seams", "short", 2, "height"),
            ("g", "seams", "gap"),
            ("g", "bends", 0, "T"),
            ("g", "bends", 3, "U"),
            ("g", "wingX", 4),
            ("g", "u13"),
            ("g", "ytie"),
            ("g", "waist", 2),
            ("A", "det", "zs", 3),
            ("A", "det", "deck", "supportGap"),
            ("A", "det", "deck", "arcFoot"),
            ("A", "det", "deck", "arcGap"),
            ("A", "det", "deck", "count"),
            ("A", "det", "deck", "rho"),
            ("A", "spatial", "probe", "axes", 3),
            ("A", "spatial", "probe", "step"),
            ("A", "spatial", "probe", "clear"),
            ("A", "spatial", "probe", "minRadius"),
            ("A", "spatial", "minCover"),
            ("A", "spatial", "hookGap"),
            ("A", "spatial", "pairs", "N8-N8", 0),
            ("A", "spatial", "covers", 10, "c"),
            ("A", "spatial", "weld", "net"),
            ("A", "spatial", "weld", "groups", "横锚长缝", "gap"),
            ("A", "spatial", "weld", "mutual"),
            ("A", "spatial", "upper", "u"),
            ("A", "spatial", "upper", "gap"),
        ]
        for path in mutations:
            with self.subTest(path=path):
                data = deepcopy(self.data)
                target = data
                for key in path[:-1]:
                    target = target[key]
                k = path[-1]
                target[k] = target[k] * 1.01 + 0.2
                with self.assertRaises(ValueError), redirect_stdout(StringIO()):
                    verify.numbers(data)

    def test_design_inputs(self):
        for key, value in [("gamma", 1.1), ("grade", "C30"), ("edge", 81), ("name", "三级")]:
            copy = deepcopy(self.data)
            copy["A"]["p"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify.numbers(copy)

    def test_checklist_integrity(self):
        for change in ("drop", "duplicate", "fraction", "equality", "direction", "unit"):
            with self.subTest(change=change):
                data = deepcopy(self.data)
                rows = data["A"]["checks"]
                support = next(r for r in rows if r["name"] == "支点通过根数")
                hook = next(r for r in rows if r["name"] == "箍钩内径余量")
                if change == "drop":
                    rows.pop()
                elif change == "duplicate":
                    rows[-1] = deepcopy(rows[0])
                elif change == "fraction":
                    support["limit"] = 2.4
                elif change == "equality":
                    hook["value"] = hook["limit"]
                elif change == "direction":
                    hook["op"] = "≥"
                else:
                    support["unit"] = "mm"
                with self.assertRaises(ValueError), redirect_stdout(StringIO()):
                    verify.numbers(data)

    def test_anchorage_and_flange(self):
        a = self.data["A"]
        j = a["j"]
        self.assertEqual(j["stations"][0]["proj"], 0.0)
        self.assertAlmostEqual(j["straight3"], 779.841057, 5)
        for r in j["samples"][:-1]:
            self.assertAlmostEqual(r["mr"], r["trueMr"])
        r = j["samples"][-1]
        self.assertGreater(r["trueX"], r["x"])
        self.assertLess(r["trueMr"], r["mr"])
        self.assertGreater(r["trueMr"], r["m"])

    def test_strip_edges(self):
        # 只在越过左端钢筋后减少，右端新增钢筋应同时计入。
        self.assertEqual(beam.strip_count([0, 1000], 0, 1000), 1)
        self.assertEqual(beam.strip_count([0, 1000], 0, 1001), 1)
        self.assertEqual(beam.strip_count([0, 1000.01], 0, 1001), 0)
        self.assertEqual(beam.strip_count([0, 500, 999, 1499], 0, 1500), 2)
        with self.assertRaises(ValueError):
            beam.strip_count([1, 1], 0, 1500)

    def test_support_mesh_and_strip(self):
        x = beam.d.wing_x
        self.assertEqual(beam.strip_count(x, -180, 19780), 9)
        with patch.object(beam.d, "wing_x", [u for u in x if u != 100]):
            det = beam.details(beam.loads())
        self.assertEqual(det["cross"], 300)
        self.assertEqual(det["deck"]["count"], 8)
        with patch.object(beam.d, "u13", -62):
            det = beam.details(beam.loads())
        self.assertLess(det["deck"]["supportGap"], 30)

    def test_probe_does_not_pass_through_new_bar(self):
        probe = spatial.probe_access()
        self.assertEqual(probe["axes"][:4], [-56, 31, 121, 180])
        self.assertEqual(probe["axes"][-1], 19656)
        self.assertEqual(probe["axes"][104:106], [9750, 9860])
        self.assertAlmostEqual(probe["clear"], 3.05)
        with patch.object(beam.d, "wing_x", sorted([*beam.d.wing_x, 121])):
            other = spatial.probe_access()
            self.assertNotIn(121, other["axes"])
            self.assertLess(len(other["axes"]), len(probe["axes"]))
        with patch.object(beam.d, "z", 30), self.assertRaises(ValueError):
            spatial.probe_access()

    def test_crack_unrounded(self):
        w = self.data["A"]["f"]["trial"][1]["w"]
        self.assertEqual(round(w, 2), 0.2)
        self.assertGreater(w, 0.2)
        self.assertFalse(self.data["A"]["f"]["trial"][1]["ok"])

    def test_midspan_projection_limit(self):
        self.assertIsNone(beam.meet(2855, 2854.4665))
        self.assertEqual(beam.meet(2854.4665, 2854.4665), 9800)
        for row in self.data["A"]["s"]["checks"]:
            self.assertAlmostEqual(row["C"], 1.8 * row["h0"])

    def test_heel_and_change(self):
        starts = [r["s"] for r in self.data["A"]["s"]["checks"]]
        self.assertEqual(len(starts), 10)
        self.assertIn(750, starts)
        self.assertIn(2300, starts)
        v = self.data["A"]["s"]["checks"][0]
        self.assertTrue(0 < v["vsb"] < v["graphic"])
        self.assertAlmostEqual(v["vsb"], 46.0138972, 6)

    def test_mirror_length(self):
        for i in range(1, 8):
            for s in (-1, 1):
                pts = spatial.main(i, s, 0.5, True)
                for (x, y, z), (X, Y, Z) in zip(pts, reversed(pts)):
                    self.assertTrue(
                        all(isclose(a, b, abs_tol=1.0e-8) for a, b in [(x + X, 19600), (y, Y), (z, Z)])
                    )

    def test_alternating_hooks(self):
        from math import radians, sin, sqrt

        shifted = (22.5 + (22.5 + 48) / sqrt(2)) * sin(radians(18))
        for j, u in enumerate(verify.ties, 1):
            bar = spatial.hoop(u, 2.5)
            fixed, tilt = (bar[0], bar[-1]) if j % 2 else (bar[-1], bar[0])
            self.assertAlmostEqual(fixed[0], u)
            self.assertAlmostEqual(tilt[0], u + (1 if j <= 92 else -1) * shifted)
            self.assertAlmostEqual(tilt[1], fixed[1])
        self.assertEqual(verify.ties[91], 9800)

    def test_seam_lines(self):
        from design import seam_paths

        axes = list(seam_paths())
        wanted = verify.weld_axes(self.data["g"])
        self.assertEqual(len(axes), 200)
        for (k, s, p, q), (kind, pair, u, v) in zip(sorted(axes), sorted(wanted), strict=True):
            self.assertEqual((kind, pair), (k, s))
            for a, b in zip((*p, *q), (*u, *v), strict=True):
                self.assertAlmostEqual(a, b)

    def test_segment_distance_in_3d(self):
        for pair, gap in [
            (((1, 1, 1), (1, -1, 1)), 1),
            (((1, 1, 1), (1, -1, -1)), 0),
            (((3, 0, 0), (4, 0, 0)), 1),
            (((-2, 2, 0), (3, 2, 0)), 4),
            (((4, 2, 1), (4, 4, 0)), 9),
        ]:
            self.assertAlmostEqual(spatial.seg2((0, 0, 0), (2, 0, 0), *pair), gap)
            self.assertAlmostEqual(spatial.seg2(*pair, (0, 0, 0), (2, 0, 0)), gap)

    def test_segment_against_weld_box(self):
        box = [(-2, 2), (-3, 3), (-4, 4)]
        for p, q, answer in [
            ((-5, 0, 0), (5, 0, 0), 0),
            ((-5, 3, 4), (5, 3, 4), 0),
            ((-5, 4, 6), (5, 4, 6), 5),
            ((-6, -3, 0), (-4, -5, 0), 8),
            ((5, 6, 8), (5, 6, 8), 34),
            ((2.5, -1, 1), (3.5, 1, 1), 0.25),
        ]:
            self.assertAlmostEqual(spatial.segment_box2(p, q, box), answer)
            self.assertAlmostEqual(spatial.segment_box2(q, p, box), answer)

    def test_weld_obstruction(self):
        # 将一道箍肢朝骨架内移 1 mm，三个方向的交叠会被检出。
        box = [(447.5, 527.5), (1416.1, 1444.1), (-57, -21)]
        for z, expected in ((-61.5, 0.5), (-60.5, -0.5)):
            tree = spatial.Tree([(460, 82, z), (460, 1448, z)])
            self.assertAlmostEqual(spatial.tree_box2(tree, box, 1e6) ** 0.5 - 4, expected)

    def test_publish_rolls_back(self):
        with TemporaryDirectory() as name:
            parent = Path(name)
            stage = parent / "stage"
            target = parent / "published"
            stage.mkdir()
            target.mkdir()
            (target / pr.GUIDE).write_bytes(b"kept")
            (stage / pr.GUIDE).write_bytes(b"candidate")
            fake = parent / "fake.zip"
            fake.write_bytes(b"test")
            # 模拟发布后最后一步校验失败。
            with (
                patch.object(rebuild, "release_files", return_value={"test": stage / pr.GUIDE}),
                patch.object(rebuild, "check_archive", side_effect=ValueError("test")),
                self.assertRaises(ValueError),
            ):
                rebuild.publish(stage, fake, target, parent / "new.zip")
            self.assertEqual((target / pr.GUIDE).read_bytes(), b"kept")
            self.assertFalse((parent / "new.zip").exists())

    def test_alternate_output_never_overwrites(self):
        with (
            patch.object(rebuild.sys, "argv", ["rebuild.py", "--out", str(pr.ROOT.parent)]),
            patch("shutil.which", return_value="typst"),
            patch("sys.stderr", StringIO()),
            self.assertRaises(SystemExit),
        ):
            rebuild.main()


if __name__ == "__main__":
    unittest.main()
