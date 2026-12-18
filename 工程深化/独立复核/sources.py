"""独立校对的只读输入。此目录不导入两套计算、建模或制图程序。"""

from __future__ import annotations

import csv
import hashlib
import json
from math import isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parent
ROOT = E.parent
C = ROOT / "课设成果"
S = C / "复算与制图"
F = E / "数字交付"
D = E / "数据"


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def obj(path):
    return json.loads(path.read_text(encoding="utf-8"))


def only(folder, pattern):
    (f,) = folder.glob(pattern)
    return f


def data(j):
    return read(only(D, f"E{j:02}-*.csv"))


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def need(test, what):
    if not test:
        raise ValueError(str(what))


DEC = obj(S / "校核与坐标.json")
SPEC = obj(S / "题设快照.json")
DES = obj(D / "工程方案.json")
L = []


def match(group, what, found, target, unit="", tol=1.0e-6):
    if not all(isfinite(i) for i in (found, target)) or abs(found - target) > tol:
        raise ArithmeticError((group, what, found, target, tol))
    L.append(
        {
            "组别": group,
            "核对项目": what,
            "单位": unit,
            "复核值": float(found),
            "对照值": float(target),
            "绝对差": abs(float(found - target)),
            "允许计算差": tol,
        }
    )
    return found
