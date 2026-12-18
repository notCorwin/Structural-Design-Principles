"""盲判程序的临时虚拟件，不会生成或填写项目记录。"""

import math
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import blind as trial


class Trial(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "测试"
        pdf = self.root.parent / "测试.pdf"
        pdf.write_bytes(b"%PDF-dummy-test")
        with redirect_stdout(StringIO()):
            trial.plan(self.root, pdf, 0)
        self.sha = trial.filehash(self.root / trial.PROTOCOL)
        self.plan, self.design = trial.proof(self.root)

    def fill(self, path, change=None):
        rows = trial.getrows(self.root / path, trial.COLUMNS)
        raw = self.root / path
        which = "甲" if path == trial.CALL else "乙"
        f = raw.parent / "证据/测试.txt"
        f.write_text("虚拟测试数据" + which, encoding="utf-8")
        for r in rows:
            key = r["盲号"]
            r.update(
                独立试件号="test-" + key,
                判定=self.plan[key],
                记录人="测" + which,
                复核人="核" + which,
                时间="2021-01-0"
                + ("1" if path == trial.CALL else "2")
                + "T12:00:00+08:00",
                证据相对路径="证据/测试.txt",
            )
        if change:
            change(rows)
        trial.write(raw, trial.COLUMNS, rows, force=True)

    def sign(self, change=None):
        self.fill(trial.CALL, change)
        with redirect_stdout(StringIO()):
            trial.freeze(self.root, self.sha)
        self.lock = trial.filehash(self.root / trial.LOCK)

    def result(self):
        return trial.score(self.root, self.sha, self.lock)

    def test_design(self):
        for opt in trial.options():
            n, d = opt["n"], opt["miss"]
            self.assertTrue(opt["prev"] > opt["alpha"] >= opt["tail"])
            self.assertTrue(trial.lower(n, d) >= trial.MIN_RATE > trial.lower(n, d + 1))
            self.assertAlmostEqual(math.exp(math.log(trial.ERR) / n), trial.lower(n, 0))
        self.assertEqual(trial.lower(42, 42), 0)
        self.assertEqual(self.design["n"], 42)

    def test_hidden(self):
        for name in (trial.CALL, trial.TRUTH):
            rows = trial.getrows(self.root / name, trial.COLUMNS)
            self.assertEqual(set(self.plan), {r["盲号"] for r in rows})
            self.assertTrue(
                all(all(not v for k, v in row.items() if k != "盲号") for row in rows)
            )
        with self.assertRaises(ValueError):
            trial.freeze(self.root, self.sha)
        self.assertFalse((self.root / trial.LOCK).exists())

    def test_all_correct(self):
        self.sign()
        self.fill(trial.TRUTH)
        r = self.result()
        self.assertTrue(r["仅就所列样本统计达标"])
        self.assertEqual([k["错误或未判明"] for k in r["混淆矩阵"]], [0] * 4)

    def test_unread(self):
        self.sign(lambda rows: rows[0].update(判定="未判明"))
        self.fill(trial.TRUTH)
        r = self.result()
        self.assertFalse(r["仅就所列样本统计达标"])
        self.assertEqual(sum(k["预测数"]["未判明"] for k in r["混淆矩阵"]), 1)

    def test_double_entry(self):
        with self.assertRaisesRegex(ValueError, "漏号"):
            self.sign(lambda r: r.append(r[0]))

    def test_reused_piece(self):
        with self.assertRaisesRegex(ValueError, "独立判断"):
            self.sign(lambda r: r[0].update(独立试件号=r[1]["独立试件号"]))

    def test_original_file(self):
        self.sign()
        self.fill(trial.TRUTH)
        (self.root / trial.CALL).parent.joinpath("证据/测试.txt").write_bytes(b"edit")
        with self.assertRaisesRegex(ValueError, "改变"):
            self.result()

    def test_blind_changes(self):
        self.sign()
        self.fill(trial.TRUTH)
        self.fill(trial.CALL, lambda r: r[0].update(判定="未判明"))
        with self.assertRaisesRegex(ValueError, "改变"):
            self.result()

    def test_identical_reviewer(self):
        self.sign()
        self.fill(trial.TRUTH, lambda r: r[0].update(复核人="测甲"))
        with self.assertRaisesRegex(ValueError, "角色重合"):
            self.result()

    def test_wrong_truth(self):
        self.sign()
        self.fill(trial.TRUTH, lambda r: r[0].update(判定="未判明"))
        with self.assertRaisesRegex(ValueError, "真值"):
            self.result()

    def test_unblinded(self):
        self.sign()
        self.fill(trial.TRUTH, lambda r: r[0].update(时间="2020-07-15T00:00+08:00"))
        with self.assertRaisesRegex(ValueError, "时间"):
            self.result()

    def test_old_locked(self):
        self.sign()
        self.fill(trial.TRUTH)
        with self.assertRaises(FileExistsError):
            trial.freeze(self.root, self.sha)
        with self.assertRaisesRegex(ValueError, "外存摘要"):
            trial.score(self.root, self.sha, "a" * 64)
        (self.root / trial.PLAN).write_bytes(b"%PDF-changed")
        with self.assertRaisesRegex(ValueError, "方案"):
            self.result()
