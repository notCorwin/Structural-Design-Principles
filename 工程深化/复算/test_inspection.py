"""验收逻辑破坏性试验只生成内存副本和临时文件。"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import inspection as qa


class QA(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.file = self.folder / "临时点检.csv"
        self.proof = self.folder / "证据" / "测试.txt"
        self.proof.parent.mkdir()
        self.proof.write_text("仅供单元测试，非检测结果", encoding="utf-8")
        self.rows = list(qa.criteria("E").values())

    def runrows(self):
        qa.write(self.file, qa.HEAD, self.rows, force=True)
        before = qa.filehash(self.file)
        results = qa.examine(self.file, "E")
        self.assertEqual(qa.filehash(self.file), before)
        return {r["编号"]: r for r in results}

    def mock(self, r, v):
        r.update(
            实测=v,
            构件号="虚拟件",
            批号="测试",
            记录人="试甲",
            复核人="试乙",
            时间="2020-04-06T08:05+08:00",
            证据相对路径="证据/测试.txt",
        )

    def test_blank(self):
        for k in "CE":
            out = qa.examine(qa.BLANK / f"{k}-首件点检.csv", k)
            self.assertTrue(len(out) > 100)
            self.assertTrue(all(r["状态"] == "待检" for r in out))

    def test_detailing(self):
        ref = {r["编号"]: r for r in self.rows}
        self.assertEqual(len(ref), 261)
        seq = [ref[f"E-L-{i:02d}"] for i in range(1, 7)]
        for row, v in zip(seq, ("98", "44", "100", "283.28", "1", "1"), strict=True):
            self.mock(row, v)
        approved = self.runrows()
        self.assertTrue(all(approved[r["编号"]]["状态"] == "数值在限内" for r in seq))
        for row, v in zip(
            seq, ("128", "50.00000001", "200", "300.00001", "0", "0"), strict=True
        ):
            self.mock(row, v)
        blocked = self.runrows()
        self.assertTrue(all(blocked[r["编号"]]["状态"] == "超限" for r in seq))

    def test_lengths(self):
        rows = qa.criteria("C").values()
        welds = qa.read(qa.DOCS / "C-焊位与母筋.csv")
        self.assertEqual(
            sum(int(w["faces"]) for w in welds),
            sum(r["编号"].startswith("C-W-") for r in rows),
        )
        self.assertEqual(
            sum(float(w["length"]) * int(w["faces"]) for w in welds),
            sum(float(r["下限"]) for r in rows if r["编号"].startswith("C-W-")),
        )

    def test_passing_mock(self):
        for r in self.rows:
            v = (
                (float(r["下限"]) + float(r["上限"])) / 2
                if r["下限"] and r["上限"]
                else r["下限"] or r["上限"]
            )
            self.mock(r, str(v))
        result = self.runrows()
        self.assertTrue(
            all(
                r["状态"] == "数值在限内" and r["证据SHA256"] == qa.filehash(self.proof)
                for r in result.values()
            )
        )

    def test_open_and_closed_boundaries(self):
        v = [r for r in self.rows if "T500" in r["检查内容"]]
        for r, x in zip(v, ("0", "1.99999999999999999999999", "2"), strict=True):
            self.mock(r, x)
        p = [r for r in self.rows if r["编号"].endswith("-R") and r["阶段"] == "穿孔"]
        for r, x in zip(p[:3], ("0", "2", "2.00000000000000000000001"), strict=True):
            self.mock(r, x)
        res = self.runrows()
        self.assertEqual(
            [res[r["编号"]]["状态"] for r in v + p[:3]],
            ["超限", "数值在限内", "超限", "数值在限内", "数值在限内", "超限"],
        )

    def test_bad_numeric(self):
        for r, x in zip(self.rows, ("=1", "1e0", "nan", "+inf", "<1", "", "1,0")):
            self.mock(r, x)
        self.assertTrue(
            all(v["状态"] == "记录不完整" for v in list(self.runrows().values())[:7])
        )

    def test_evidence(self):
        r = self.rows
        for x in r[:8]:
            self.mock(x, "1")
        r[0]["记录人"] = "试乙"
        r[1]["时间"] = "2024-01-01"
        r[2]["证据相对路径"] = "测试.txt"
        r[3]["证据相对路径"] = "证据/../临时点检.csv"
        r[4]["时间"] = "2099-01-01T00:00Z"
        r[5]["证据相对路径"] = "证据/空.txt"
        (self.proof.parent / "空.txt").touch()
        r[6]["批号"] = "待补"
        r[7]["证据相对路径"] = "证据/转出.txt"
        (self.proof.parent / "转出.txt").symlink_to(self.file)
        self.assertTrue(
            all(
                v["状态"] in ("记录不完整", "超限")
                for v in list(self.runrows().values())[:8]
            )
        )

    def test_mixed(self):
        for r in self.rows[:2]:
            self.mock(r, "1")
        self.rows[1]["构件号"] = "不同梁"
        with self.assertRaisesRegex(ValueError, "同一构件"):
            self.runrows()

    def test_tamper(self):
        self.rows[0]["下限"] = "0"
        with self.assertRaisesRegex(ValueError, "非录入"):
            self.runrows()

    def test_duplicates(self):
        a = self.rows.pop()
        with self.assertRaisesRegex(ValueError, "缺项"):
            self.runrows()
        self.rows.extend([a, a])
        with self.assertRaisesRegex(ValueError, "重复"):
            self.runrows()

    def test_no_overwrite(self):
        t = self.folder / "C-首件点检.csv"
        rows = qa.read(qa.BLANK / t.name)
        rows[0]["实测"] = "0"
        qa.write(t, qa.HEAD, rows)
        with self.assertRaisesRegex(ValueError, "已有录入"):
            qa.templates(self.folder)
        with self.assertRaises(FileExistsError):
            qa.write(t, qa.HEAD, [])
        self.assertEqual(qa.read(t)[0]["实测"], "0")
