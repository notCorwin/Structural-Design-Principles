"""复核发布数据。默认只读。--write 在重建目录保存复核数据及逐项表。"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from math import isfinite

import numpy as np
from bridge_review import grillage
from course_review import course
from full_review import review as wide_review
from geometry_review import geometry
from section_review import sections
from sources import DEC, DES, HERE, F, L, data, match, need, obj, only, read, sha

OUT = HERE / "复核数据.json"
CHECK = HERE / "逐项复核.csv"


def check_3d():
    # 棱柱求解可单独重跑。此处独立重读其 57 组结果，检查收敛、异常分支和孔缘坐标。
    records = read(HERE / "P01-三维端区工况.csv")
    sample = read(HERE / "P02-八号孔缘测点.csv")
    q = obj(HERE / "端区空间复核.json")
    need(
        len(records) == q["cases"] == 57 and len(sample) == q["ns"] == 1360,
        "棱柱数据漏列",
    )
    keys = {(int(r["level"]), int(r["end"]), r["case"]): r for r in records}
    need(len(keys) == len(records), "工况重号")
    for (_, _, case), r in keys.items():
        need(
            float(r["error"]) < 1.0e-6
            and float(r["patch"]) < 1.0e-8
            and int(r["hole"]) == 8
            and all(isfinite(float(v)) for k, v in r.items() if k != "case" and v),
            case,
        )
    change = {
        name: max(
            abs(float(r[name]) / float(keys[(4, 3800, case)][name]) - 1)
            for (lev, end, case), r in keys.items()
            if lev == 3
        )
        for name in ("peak", "q95")
    }
    for name, x in change.items():
        match("空间收敛", name, x, q["pchange" if name == "peak" else "qchange"])
        need(x < 0.05, ("网格敏感", x))
    for name in [r["case"] for r in q["test"]]:
        case = keys[(4, 3800, name)]
        peak = max(float(s[name]) for s in sample)
        match("八号孔缘", name, peak, float(case["peak"]), "MPa", 0.0001)
    geom = np.array(
        [
            [float(r[x]) for r in sample]
            for x in ("u", "y", "z", "angle", "radius", "volume")
        ]
    )
    u, y, z, a, r, v = geom
    need(
        max(abs(r - np.hypot(u + 127, y - 1360))) < 1e-5
        and min(r) > 26.9
        and max(r) < 29.0,
        "孔缘半径",
    )
    need(
        min(v) > 0 and len(np.unique(z)) == 17 and max(a) < 360 and min(a) >= 0,
        "孔带测深与方位",
    )
    need(all(n == 80 for n in Counter(z).values()), "孔缘角分度")
    return q


def run():
    L.clear()
    for k in obj(F / "IFC回读结果.json"):
        need(
            sha(only(F, k["key"] + "-*.ifc")) == k["sha256"] and k["express"] == 0,
            "IFC 已改变，先重新检查三套 IFC",
        )
    rows = data(20)
    need(
        len(rows) == DES["nchecks"] and all(r["result"] == "符合" for r in rows),
        "E20 与成果数据不一致",
    )
    geom, parts = geometry()
    c = course(parts["C"])
    grid = grillage()
    section = sections(parts["E"], grid)
    solid = check_3d()
    wide = wide_review()
    tests = Counter(ln["组别"] for ln in L)
    need(len({(ln["组别"], ln["核对项目"]) for ln in L}) == len(L), "复核编号重复")
    print(
        f"独立复核 {len(L)} 项，{len(tests)} 组。梁格逐切口 {grid['cuts']} 行，半宽 {solid['cases']} 组，全宽 {wide['cases']} 组。"
    )
    return {
        "full": wide,
        "geometry": geom,
        "course": c,
        "grid": grid,
        "section": section,
        "tests": tests,
        "total": len(L),
        "nc": len(DEC["A"]["checks"]),
        "ne": len(rows),
    }


def compare(a, b, key=""):
    if isinstance(a, dict):
        need(a.keys() == b.keys(), key + " 字段变化")
        for k, v in a.items():
            compare(v, b[k], key + "/" + k)
    elif isinstance(a, list):
        need(len(a) == len(b), key + " 缺行")
        for i, (v, w) in enumerate(zip(a, b, strict=True)):
            compare(v, w, key + f"/{i}")
    elif isinstance(a, (int, float)) and not isinstance(a, bool):
        need(isfinite(a) and isfinite(b) and abs(a - b) < 2e-4, (key, a, b))
    else:
        need(a == b, (key, a, b))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = run()
    if args.write:
        out = json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
            default=lambda t: t.item(),
        )
        OUT.write_text(out + "\n", encoding="utf-8")
        with CHECK.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(L[0]))
            writer.writeheader()
            writer.writerows(L)
    else:
        expected = obj(OUT)
        compare(result, expected)
        lines = read(CHECK)
        need(len(L) == len(lines), "复核表行数改变")
        for row, entry in zip(L, lines, strict=True):
            for k, v in row.items():
                if isinstance(v, str):
                    need(v == entry[k], k)
                else:
                    compare(v, float(entry[k]), k)


if __name__ == "__main__":
    main()
