"""在隔离目录模拟改题、手误及发布失败。运行 python3 -m unittest -v test_auto。"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import rebuild
from project import DATA, ROOT, SNAPSHOT, SOURCES, assignment, select


class Recalculation(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.src = self.root / "课设成果" / ROOT.name
        self.src.mkdir(parents=True)
        for name in SOURCES:
            shutil.copy2(ROOT/name, self.src/name)
        self.data = self.src / DATA
        self.source = assignment()
        _, self.geometry, self.loads = select(self.source)
        self.write_input()

    def write_input(self):
        (self.src/SNAPSHOT).write_text(json.dumps(self.source, ensure_ascii=False), encoding="utf-8")

    def execute(self, *args, expect_error=None):
        result = subprocess.run([sys.executable, "-B", "-O", *args], cwd=self.src,
                                capture_output=True, text=True, timeout=30)
        if expect_error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(expect_error, result.stderr)

    def calculate(self):
        self.write_input()
        self.execute("beam.py")
        self.execute("verify.py","--numbers")
        return json.loads(self.data.read_text(encoding="utf-8"))

    def test_fresh_start_and_changed_load(self):
        before = self.calculate()
        self.data.unlink()
        self.loads[2] = str(float(self.loads[2])-1)
        after = self.calculate()
        a,b = [r["题设与组合"] for r in (before,after)]
        self.assertAlmostEqual(a["Md"]-b["Md"], a["g0"]*a["gammaG"])
        self.assertAlmostEqual(a["Ms"]-b["Ms"], 1)
        self.assertLess(after["自动验算"]["crack"]["value"], before["自动验算"]["crack"]["value"])
        self.assertLess(after["挠度"]["wl"],before["挠度"]["wl"])

    def test_projection_back_calculation(self):
        db = self.calculate()
        controls = db["斜截面"]
        trace = next(r["trace"] for r in controls if r["label"] == "h/2")
        self.assertEqual(len(trace), 11)
        self.assertAlmostEqual(trace[0]["C"], 1656.213082, places=5)
        self.assertAlmostEqual(trace[0]["back"], 527.986918, places=5)
        self.assertAlmostEqual(trace[1]["t"], 2406.213082, places=5)
        self.assertEqual([round(r["h0"], 1) for r in trace], [1418.4]*4 + [1402.6]*7)
        self.assertLess(trace[-3]["m"], 3)
        self.assertGreater(trace[-2]["m"], 3)
        # 达到剪跨比上限时，投影已不变，但仍需用新上端回代一次。
        self.assertEqual(trace[-2]["C"], trace[-1]["C"])
        self.assertAlmostEqual(trace[-2]["back"], 748.51672, places=5)
        self.assertAlmostEqual(trace[-1]["C"], 2524.68)
        for r in controls:
            self.assertAlmostEqual(r["trace"][-1]["back"], r["s"])

    def test_projection_and_stirrup_changes(self):
        # 回归工况覆盖投影方程慢收敛、截断系数切换和变箍分界移动。
        self.loads[2:8] = ["1052.83","139.25","963.47","808.60","489.25","131.81"]
        lower = self.calculate()
        self.assertLess(lower["斜截面"][0]["m"],lower["计算系数"]["m_cap"])
        self.assertTrue(lower["斜截面"][0]["trace"][-1]["bisected"])
        self.loads[6] = "556.25"
        higher = self.calculate()
        self.assertGreater(higher["抗剪设计"]["uchange"],lower["抗剪设计"]["uchange"])
        self.assertGreater(len(higher["箍筋站位"]),len(lower["箍筋站位"]))
        self.assertGreater(higher["数量"]["总kg"],lower["数量"]["总kg"])

    def test_lift_overhang_and_top_layers(self):
        base = self.calculate()
        neg = base["起吊负弯矩"]
        self.assertAlmostEqual(neg["M"], -1.317888)
        self.assertAlmostEqual(neg["sc"], .0364537094)
        self.assertAlmostEqual(neg["ss"], .9998091344)  # N9
        self.assertAlmostEqual(neg["sb"], 1.0214705304)  # N13，同曲率
        self.assertEqual(base["自动验算"]["steel"]["value"], base["起吊正弯矩"][-1]["sb"])
        # 仅改变吊点至梁端的距离，截面参数不变，弯矩和应力按悬臂长度平方变化。
        self.execute("-c", "import design; design.layout.lift=500.; import beam; beam.save()")
        self.execute("verify.py", "--numbers")
        changed = json.loads(self.data.read_text(encoding="utf-8"))["起吊负弯矩"]
        for key in ("x", "I", "z9", "h13"):
            self.assertEqual(changed[key], neg[key])
        for key in ("M", "sc", "ss", "sb"):
            self.assertAlmostEqual(changed[key] / neg[key], (500/400)**2)

    def test_optional_and_out_of_range_positions(self):
        for first in (None, 1000000):
            with self.subTest(first=first):
                self.execute("-c", "import design; design.layout.lower_targets="
                             f"({first},None,None,None); design.layout.aux_upper=None; "
                             "import beam; beam.save()")
                self.execute("verify.py","--numbers")
                db=json.loads(self.data.read_text(encoding="utf-8"))
                for row in db["弯点范围"]:
                    self.assertLessEqual(row["lower"],row["station"])
                    self.assertLessEqual(row["station"],row["upper"])
                self.assertTrue(db["自动验算"]["nominal"]["ok"])

    def test_end_clearance_and_crack_control(self):
        db = self.calculate()
        main = next(r for r in db["弯筋"] if r["id"] == "N3")
        self.assertEqual(main["low"], 1740)
        self.assertAlmostEqual(main["start"], 49.02121266)
        self.assertAlmostEqual(db["自动验算"]["end_gap"]["value"], 5.01060418)
        for key in ("crack", "nominal"):
            self.assertEqual(db["控制值"][key]["u"], main["tang"])
        # 原位置使上弯弧与端头的外径包络重叠。按整步调整后，最近点仍在圆弧上。
        self.execute("-c", "import design; design.layout.lower_targets="
                     "(1720, *design.layout.lower_targets[1:]); import beam; beam.save()")
        self.execute("verify.py", "--numbers")
        changed = json.loads(self.data.read_text(encoding="utf-8"))
        limit = changed["弯点范围"][0]
        self.assertGreater(limit["lower"], 1720)
        self.assertEqual(limit["station"], 1730)
        self.assertAlmostEqual(changed["自动验算"]["end_gap"]["value"], .34329053)

    def test_no_room_for_end_preserves_results(self):
        self.calculate()
        before = self.data.read_bytes()
        # 延长上直段，令避让所需的下折点越过裂缝控制上界。
        self.execute("-c", "import design; design.rule.top_leg=13; import beam; beam.save()",
                     expect_error="N3 与 N7 梁端外径包络无法避让")
        self.assertEqual(before, self.data.read_bytes())

    def test_tampered_or_stale_numbers(self):
        result = self.calculate()
        result["钢筋"][0]["kg"] += 1
        self.data.write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
        self.execute("verify.py","--numbers",expect_error="计算程序或结果已变化")
        self.calculate()
        self.source["person"]["姓名"] += "甲"
        self.write_input()
        self.execute("verify.py","--numbers",expect_error="题设快照已变化")

    def test_invalid_design_preserves_results(self):
        self.calculate()
        before = self.data.read_bytes()
        self.loads[2] = str(float(self.loads[2])*10)
        self.write_input()
        self.execute("beam.py",expect_error="没有兼顾")
        self.assertEqual(before,self.data.read_bytes())

    def test_publish_rollback(self):
        target = self.src.parent
        stage = self.root/"temporary"
        stage.mkdir()
        archive = self.root/"old.zip"
        package = self.root/"new.zip"
        archive.write_bytes(b"original package")
        package.write_bytes(b"new package")
        (target/"one").write_bytes(b"original document")
        files = {name:stage/name for name in ("one","two")}
        for file in files.values():
            file.write_bytes(b"new document")
        with patch.object(rebuild,"release_files",return_value=files), \
             patch.object(rebuild,"check_archive",side_effect=ValueError("模拟发布后核对失败")), \
             self.assertRaisesRegex(ValueError,"模拟发布"):
            rebuild.publish(stage,package,target,archive)
        self.assertEqual(archive.read_bytes(),b"original package")
        self.assertEqual((target/"one").read_bytes(),b"original document")
        self.assertFalse((target/"two").exists())


if __name__ == "__main__":
    unittest.main()
