"""跨文件追溯测试。只读正式成果，破坏试验只在临时目录进行。"""

import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import rebuild as pkg


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name).resolve()
        cls.blank = pkg.E / "实测与移交/空表"
        cls.digital = pkg.E / "数字交付"
        for folder in (cls.blank, cls.digital, pkg.I, pkg.E / "数据"):
            shutil.copytree(
                pkg.BASE / folder,
                cls.root / folder,
                ignore=shutil.ignore_patterns(
                    "__pycache__", ".DS_Store", "*.dxf", "*.py", "*.typ"
                ),
            )
        (cls.root / pkg.S).mkdir(parents=True)
        name = pkg.S / "校核与坐标.json"
        shutil.copy2(pkg.BASE / name, cls.root / name)

    def test_ok(self):
        with redirect_stdout(StringIO()):
            pkg.crosscheck(self.root)

    def modified(self, name, old, new, reason):
        file = self.root / name
        orig = file.read_bytes()
        data = orig.replace(old.encode(), new.encode(), 1)
        self.assertNotEqual(orig, data)
        try:
            file.write_bytes(data)
            with self.assertRaisesRegex(ValueError, reason):
                pkg.crosscheck(self.root)
        finally:
            file.write_bytes(orig)

    def test_lost_link(self):
        self.modified(self.blank / "穿孔与压浆.csv", "D-D01-008", "D-D01-007", "弦筋")

    def test_duplicate(self):
        self.modified(self.blank / "逐根交接.csv", "C-N01-001", "C-N01-002", "重复")

    def test_mirror(self):
        self.modified(
            self.blank / "孔口重点测区.csv",
            "向跨内下侧,-110.8",
            "向跨内下侧,-143.2",
            "坐标",
        )

    def test_wrong_viewer(self):
        self.modified(
            self.digital / "梁段与钢筋浏览器.html", "D-D01-008", "D-D01-024", "筋号"
        )

    def test_wide(self):
        self.modified(
            self.digital / "梁段与钢筋浏览器.html",
            '"title":"中段","peak":[',
            '"title":"中段","peak":[5.0,',
            "全宽工况分层",
        )

    def test_sha(self):
        self.modified(
            self.digital / "E-工程内梁.ifc", "ISO-10303", "ISO-12345", "模型摘要"
        )

    def test_manifest_paths(self):
        for name in (
            "",
            "../课设成果",
            "工程深化/../资料",
            "/工程深化/a",
            "工程深化/./a",
            "工程深化//a",
            "工程深化/a\\b",
            "工程深化/校验清单.sha256",
            "x:y",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                pkg.entry(name)
        self.assertEqual(
            pkg.entry("工程深化/01 工程比选与构造验证.pdf"),
            pkg.E / "01 工程比选与构造验证.pdf",
        )

    def test_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp).resolve()
            (p / pkg.E).mkdir()
            keep = p / pkg.E / "已有记录.csv"
            keep.write_bytes(b"keep")

            def fault(stage):
                stage.mkdir()
                (stage / "partial").touch()
                raise ValueError("复算失败")

            with (
                patch.object(pkg, "calculate", side_effect=fault),
                patch.object(pkg.shutil, "which", return_value="typst"),
            ):
                for out, zipfile in [
                    (p, None),
                    (p / "new", p / "new/a.zip"),
                    (p / "new", keep),
                    (p / "new", None),
                ]:
                    with self.assertRaises(ValueError):
                        pkg.build(out, zipfile)
                self.assertFalse((p / "new").exists())
                self.assertEqual(keep.read_bytes(), b"keep")
                self.assertEqual(list(p.iterdir()), [p / pkg.E])

    def test_manifest_reject(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp).resolve()
            (p / pkg.E).mkdir()
            file = p / pkg.E / "a"
            file.write_bytes(b"test")
            line = pkg.sha(file) + "  工程深化/a\n"
            manifest = p / pkg.MANIFEST
            manifest.write_text(line * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "重复"):
                pkg.check_files(p)
            manifest.write_text(line, encoding="utf-8")
            file.write_bytes(b"test2")
            with self.assertRaisesRegex(ValueError, "改变"):
                pkg.check_files(p)
