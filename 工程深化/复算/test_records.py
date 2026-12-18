"""全部使用临时目录中的模拟记录，不写入实测目录。"""

from __future__ import annotations

from decimal import Decimal, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import handover as ho
import inspection as qa
import ports_check as ports


class TestRecords(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proof = self.root / "证据" / "模拟.txt"
        self.proof.parent.mkdir()
        self.proof.write_text("自动测试用。非证书，非实测。", encoding="utf-8")
        self.sample = {
            "记录人": "测试甲",
            "复核人": "测试乙",
            "时间": "2020-03-05T19:05:00+08:00",
            "证据相对路径": "证据/模拟.txt",
        }

    def make(self, rows):
        f = self.root / "test.csv"
        qa.write(f, list(rows[0]), rows, force=True)
        return f

    def holes(self):
        fixed, fields = ho.grout_schedule()
        for r in fixed:
            r.update(dict.fromkeys(fields, "1"))
            r.update(
                入口实测u=r["理论u"],
                入口实测y=r["理论y"],
                出口实测u=r["理论u"],
                出口实测y=r["理论y"],
                净内径="53",
                最大内径="55",
                钢筋外径="36",
                通规直径="46",
                入浆L="0.85",
                回收L="0.20",
                管留L="0.05",
                返工号="",
                备注="",
                实物号="模拟" + r["梁线"],
                记录人=self.sample["记录人"],
                复核人=self.sample["复核人"],
                测量时间=self.sample["时间"],
                证据=self.sample["证据相对路径"],
            )
        return fixed

    def load(self, rows):
        path = self.make(rows)
        before = qa.filehash(path)
        report = ports.inspect(path)
        self.assertEqual(qa.filehash(path), before)
        return report

    def test_empty(self):
        x = ports.inspect(qa.BLANK / "穿孔与压浆.csv")
        self.assertEqual(len(x), 168)
        self.assertTrue(all(r["状态"] == "待检" and r["孔列"] == "整列暂停" for r in x))
        self.assertEqual(sum(r["测区"] == "下缘重点" for r in x), 12)
        v = qa.read(qa.BLANK / "孔口重点测区.csv")
        self.assertEqual(len(v), 72)
        self.assertEqual({q["孔号"] for q in v}, {"D-H-08", "D-H-24"})
        self.assertTrue(all(not q["实测值"] for q in v))

    def test_all_columns(self):
        x = self.load(self.holes())
        self.assertTrue(
            all(
                r["孔列"] == "六片记录齐备"
                and r["状态"] == "待人工复核"
                and r["净留浆L"] == "0.60000"
                for r in x
            )
        )
        self.assertEqual(min(float(r["直孔间最小净距mm"]) for r in x), 41)
        self.assertTrue(all(r["证据SHA256"] == qa.filehash(self.proof) for r in x))

    def test_radial_limit(self):
        rows = self.holes()
        a = rows[7]
        a["入口实测u"] = "-125"
        self.assertEqual(self.load(rows)[7]["最小环隙mm"], "6.50000")
        a["入口实测y"] = "1360.0000000000000000001"
        x = self.load(rows)
        self.assertIn("偏位", x[7]["原因"])
        self.assertEqual(sum(r["孔列"] == "整列暂停" for r in x), 6)

    def test_condition_mouth(self):
        for field in [
            "入口密实",
            "出口密实",
            "中段密实",
            "刚度与粘结复核",
            "异常处置闭合",
            "端部出浆",
            "实穿复核",
        ]:
            rows = self.holes()
            rows[23][field] = "0"
            v = self.load(rows)
            self.assertIn(field, v[23]["原因"])
            self.assertEqual(
                [r["孔号"] for r in v if r["孔列"] == "整列暂停"], ["D-H-24"] * 6
            )

    def test_bad_geometry(self):
        x = self.holes()
        x[0]["最大内径"] = "52.9"
        x[1]["通规直径"] = "55"
        x[2]["净内径"] = "NaN"
        x[3]["钢筋外径"] = "35.1"
        x[4]["入浆L"] = "0.20"
        x[5]["稳压秒"] = "0"
        x[6]["稳压MPa"] = "1e0"
        x[7]["出浆"] = "0"
        with self.assertRaises(ValueError):
            self.load(x)
        x[7].pop("出浆")
        v = self.load(x)
        self.assertIn("内径", v[0]["原因"])
        self.assertIn("通规", v[1]["原因"])
        self.assertIn("无效", v[2]["原因"])
        self.assertIn("统一", v[31]["原因"])
        self.assertIn("体积", v[4]["原因"])
        self.assertIn("稳压", v[5]["原因"])
        self.assertIn("无效", v[6]["原因"])

    def test_axis_pair(self):
        x = self.holes()
        x[0]["入口实测u"] = "-227"
        x[0]["出口实测u"] = "-223"
        x[1]["入口实测u"] = "-223"
        x[1]["出口实测u"] = "-227"
        v = self.load(x)
        # 由中段而非任一端控制。
        self.assertEqual(v[0]["直孔间最小净距mm"], "41.00000")
        self.assertEqual(v[0]["邻孔号"], "D-H-02")
        x[0]["入口实测y"] = "410"
        x[0]["出口实测y"] = "410"
        self.assertIn("成对", self.load(x)[1]["原因"])

    def test_skew_holes(self):
        rows = self.holes()
        for q in rows[:2]:
            q["入口实测y"] = str(float(q["理论y"]) - 2)
            q["出口实测y"] = str(float(q["理论y"]) + 2)
        a, b = self.load(rows)[:2]
        self.assertEqual(a["同深最小净距mm"], "41.00000")
        expected = 96 * 420 / (420**2 + 4**2) ** 0.5 - 55
        self.assertAlmostEqual(float(a["直孔间最小净距mm"]), expected, places=5)
        self.assertEqual(a["本孔入深mm"], b["邻孔入深mm"])
        self.assertGreater(float(a["本孔入深mm"]), float(a["邻孔入深mm"]))
        self.assertEqual(a["理论轴通规余量mm"], "1.50000")
        self.assertEqual(a["径偏余量mm"], "0.00000")
        rows[0]["通规直径"] = "50"
        q = self.load(rows)
        self.assertIn("复核通规实际轨迹", q[0]["原因"])
        self.assertEqual(sum(r["孔列"] == "整列暂停" for r in q), 6)

    def test_interior_and_endpoints(self):
        seq = lambda a: [tuple(map(Decimal, p)) for p in a]
        a = seq([(-4, 0), (4, 0)])
        b = seq([(0, 5), (0, -3)])
        # 两轴互为斜线。核对最短向量同时垂直于两个方向，端点投影不控制。
        gap, t, s, same = ports.nearest_axes(a, b, 420)
        self.assertTrue(0 < t < 420 and 0 < s < 420 and gap < same)
        du = -4 + 8 * t / 420
        dy = -5 + 8 * s / 420
        self.assertAlmostEqual(8 * du + 420 * (t - s), 0, places=16)
        self.assertAlmostEqual(-8 * dy + 420 * (t - s), 0, places=16)
        for x, y in [(seq([(0, 0), (0, 0)]), seq([(3, 4), (6, 8)])), (a, b)]:
            ref = ports.nearest_axes(x, y, 420)
            rev = ports.nearest_axes(x[::-1], y[::-1], 420)
            self.assertAlmostEqual(ref[0], rev[0], places=16)
            self.assertAlmostEqual(ref[1], 420 - rev[1], places=16)
            self.assertAlmostEqual(ref[2], 420 - rev[2], places=16)
        with self.assertRaisesRegex(ValueError, "厚度"):
            ports.nearest_axes(a, b, 0)

    def test_bounded_least_squares(self):
        """固定种子对照两个有限段的三维距离，含平行、近平行和两端控制。"""
        try:
            import numpy as np
            from scipy.optimize import lsq_linear
        except ImportError:
            self.skipTest("独立有界最小二乘对照需要 SciPy")
        rng = np.random.default_rng(900172)
        count = [0, 0, 0]

        def axis(base, shift):
            return [tuple(Decimal(str(x)) for x in v) for v in (base, base + shift)]

        h = 420
        for j in range(2400):
            p = rng.uniform(-1000, 1000, 2)
            q = p + rng.uniform(-200, 200, 2)
            scale = 4 if j % 4 else 250
            da, db = rng.uniform(-scale, scale, (2, 2))
            if j % 11 == 0:
                db = da
            if j % 23 == 0:
                db = da + 1e-11
            if j % 29 == 0:
                da = db = np.zeros(2)
            a, b = axis(p, da), axis(q, db)
            with localcontext() as ctx:
                ctx.prec = 120
                got, t, v, same = ports.nearest_axes(a, b, h)
                self.assertTrue(0 <= t <= h and 0 <= v <= h)
                self.assertLess(got - same, Decimal("1e-85"))
                self.assertLess(
                    abs(ports.nearest_axes(b, a, h)[0] - got), Decimal("1e-85")
                )
            count[int(t in (0, h)) + int(v in (0, h))] += 1
            matrix = np.array([[*da, h], [*-db, -h]]).T
            fit = lsq_linear(
                matrix, np.r_[q - p, 0], bounds=(0, 1), tol=1e-14, method="bvls"
            )
            self.assertTrue(fit.success)
            self.assertLess(abs(float(np.linalg.norm(fit.fun)) - float(got)), 1e-7, j)
        self.assertTrue(all(count))

    def test_mixed_id(self):
        q = self.holes()
        q[0]["实物号"] = q[28]["实物号"]
        self.assertTrue(all(r["孔列"] == "整列暂停" for r in self.load(q)))
        q = self.holes()
        q[9]["理论孔径"] = "48"
        with self.assertRaisesRegex(ValueError, "基准"):
            self.load(q)
        q = self.holes()
        q[-1] = q[0].copy()
        with self.assertRaisesRegex(ValueError, "重号"):
            self.load(q)

    def test_qa_min_max(self):
        e = [dict(x, **dict.fromkeys(qa.INPUT, "")) for x in qa.criteria("E").values()]
        nums = []
        for row in e:
            if row["编号"] in ("E-H-08-D", "E-H-08-W") or row["对象及位置"] == "预制":
                nums.append(row["编号"])
                v = (
                    ("55" if "最小" in row["检查内容"] else "53")
                    if "穿孔" == row["阶段"]
                    else ("4" if "最小" in row["检查内容"] else "3")
                )
                row.update(实测=v, 构件号="模拟件", 批号="模拟批", **self.sample)
        self.assertEqual(len(nums), 4)
        result = qa.examine(self.make(e), "E")
        self.assertTrue(
            all("最小值大于" in r["说明"] for r in result if r["编号"] in nums)
        )

    def test_templates_never_clobber(self):
        d = self.root / "blank"
        qa.templates(d)
        with patch.object(ho, "BLANK", d):
            ho.templates()
            ho.templates()
            f = d / "材料询价与碳因子.csv"
            f.write_bytes(f.read_bytes() + b" ")
            before = qa.filehash(f)
            with self.assertRaisesRegex(ValueError, "已有录入"):
                ho.templates()
            self.assertEqual(qa.filehash(f), before)
        p = d / "C-首件点检.csv"
        p.write_bytes(b"")
        with self.assertRaises(ValueError):
            qa.templates(d)
        self.assertEqual(p.read_bytes(), b"")

    def price(self):
        entries = ho.stock()
        for r in entries:
            r.update(dict.fromkeys(ho.PRICE, ""))
            r.update(
                供方及工厂="测试",
                声明号="模拟声明",
                PCR与版本="模拟",
                签发日="2019-10-02",
                到期日="2099-01-01",
                含税到场单价元="12.125",
                下单数量=r["模型量"],
                **{"A1-A3因子": "333.25"},
                **self.sample,
            )
        return entries

    def test_price(self):
        q = self.price()
        records = ho.totals(self.make(q))
        self.assertEqual(len(records), 10)
        for row, v in zip(q, records, strict=True):
            self.assertEqual(Decimal(v["模型差量"]), 0)
            self.assertEqual(
                Decimal(v["材料到场元"]), Decimal(row["模型量"]) * Decimal("12.125")
            )
            self.assertEqual(
                Decimal(v["产品阶段kgCO2e"]), Decimal(row["模型量"]) * Decimal("333.25")
            )
            self.assertEqual(v["证据SHA256"], qa.filehash(self.proof))

    def test_price_missing(self):
        for k, v in [
            ("到期日", "2020-01-01"),
            ("边界", "A4"),
            ("PCR与版本", ""),
            ("复核人", "测试甲"),
            ("供方及工厂", "=1"),
            ("A1-A3因子", "-5"),
            ("下单数量", "nan"),
            ("声明单位", "kg"),
            ("证据相对路径", "模拟.txt"),
        ]:
            q = self.price()
            q[1][k] = v
            with self.assertRaises(ValueError):
                ho.totals(self.make(q))
        with self.assertRaises(ValueError):
            ho.totals(qa.BLANK / "材料询价与碳因子.csv")
