"""独立读取 P03—P05。检查对称变换、分区体积、沿深度结果和盲测统计设计。"""

from __future__ import annotations

from collections import Counter
from math import isfinite, pi, sin

from scipy.special import betainc, betaincinv
from sources import DES, HERE, data, match, need, only, read


def plans():
    rows = read(only(HERE, "P05-*.csv"))
    out = []
    for j, t in enumerate(rows):
        n = int(t["n"])
        miss = int(t["miss"])
        need(miss == j and int(t["total"]) == n * 4, "样本数")
        a = float(t["alpha"])
        rate = float(t["min_rate"])
        test = float(t["ref_rate"])
        need(a == 0.05 / 4 and rate == 0.9 and test == 0.98, "研究参数改变")
        p = betainc(n - miss, miss + 1, test)
        ref = {
            "tail": betainc(n - miss, miss + 1, rate),
            "prev": betainc(n - miss - 1, miss + 1, rate),
            "lower": betaincinv(n - miss, miss + 1, a),
            "power": p,
            "family": max(0.0, 1 - 4 * (1 - p)),
        }
        need(ref["tail"] <= a < ref["prev"] and ref["lower"] >= rate, "盲样下限")
        for k, x in ref.items():
            match("盲测样本量", f"{n} 件 {k}", float(x), float(t[k]), tol=5e-12)
        out.append(
            {
                **{k: float(v) for k, v in t.items()},
                "n": n,
                "miss": miss,
                "total": n * 4,
            }
        )
    need(len(out) == 6, "盲测方案")
    return out


def numeric(csvname):
    return [
        {k: v if k in ("core", "case") else float(v) for k, v in row.items()}
        for row in read(only(HERE, csvname))
    ]


def review():
    slots = plans()
    records = numeric("P03-*.csv")
    depth = numeric("P04-*.csv")
    names = [
        "等效九成",
        "环浆完整",
        "环浆半模",
        "不计钢芯",
        "入口空段",
        "出口空段",
        "中部空段",
        "两口空段",
    ]
    index = {(int(q["level"]), q["case"]): q for q in records}
    need(
        len(records) == len(index) == 24
        and Counter(r["case"] for r in records) == Counter(dict.fromkeys(names, 3)),
        "分材工况",
    )
    hole = data(19)[7]
    need(hole["id"] == "D-H-08", "重点孔号")
    diameter = float(hole["dia"])
    thickness = float(hole["len"])
    u0, y0 = (float(hole[k]) for k in ("u", "y"))
    loss = pi * (diameter**2 - 32**2) / 4 * 30 / 1e6
    lengths = 0
    for level in range(1, 4):
        profiles = {}
        for name in names:
            label = f"{level} {name}"
            item = index[level, name]
            need(
                item["error"] < 1e-7
                and item["patch"] < 1e-9
                and item["dof"] == 3 * item["nodes"],
                label,
            )
            need(
                item["peak"] >= item["q95"] > 0 and abs(item["z"]) < thickness / 2,
                label,
            )
            n = item["sides"]
            width = loss * (2 if name == "两口空段" else int("空段" in name))
            match("全宽分材", label + " 环浆缺量", item["loss_l"], width, "L", 1e-10)
            match(
                "全宽分材",
                label + " 多边形扣量",
                item["loss_mesh_l"],
                width * sin(2 * pi / n) * n / (2 * pi),
                "L",
                1e-10,
            )
            line = sorted(
                [p for p in depth if p["level"] == level and p["case"] == name],
                key=lambda p: p["z"],
            )
            lengths += len(line)
            need(len({r["z"] for r in line}) == len(line) >= 12, "深度点")
            z = -thickness / 2
            for row in line:
                z0 = row["z"]
                r = ((row["u"] - u0) ** 2 + (row["y"] - y0) ** 2) ** 0.5
                need(
                    26.7 < r < 37.01
                    and z0 > z
                    and isfinite(row["peak"])
                    and item["peak"] + 1e-7 >= row["peak"] >= row["q95"],
                    ("深度", row),
                )
                z = 2 * z0 - z
            match("全宽分材", label + " 逐层总厚", z + thickness / 2, thickness, "mm")
            profiles[name] = line
        for name in names:
            other = {"入口空段": "出口空段", "出口空段": "入口空段"}.get(name, name)
            if name == "出口空段":
                continue
            pairs = list(zip(profiles[name], reversed(profiles[other]), strict=True))
            for key in ("z", "peak", "q95"):
                gap = max(
                    abs(x[key] - (1 if key != "z" else -1) * y[key]) for x, y in pairs
                )
                match(
                    "单侧镜像",
                    f"{level} {name} {key}",
                    gap,
                    0.0,
                    "mm" if key == "z" else "MPa",
                    tol=1e-6,
                )
            for key in ("horizontal", "vertical", "chord"):
                match(
                    "单侧镜像",
                    f"{level} {name} {key}",
                    index[level, name]["in_" + key],
                    index[level, other]["out_" + key],
                    "μm/MN",
                    1e-6,
                )
    need(len(depth) == lengths, "深度剖面多行")
    rx = DES["endFE"]["rs"] - DES["endFE"]["rb"]
    latest = {k: index[3, k] for k in names}
    change = {
        key: max(abs(index[2, k][key] / latest[k][key] - 1) for k in names)
        for key in ("peak", "q95", "in_vertical", "out_vertical")
    }
    for name, item in latest.items():
        for face in ("in", "out"):
            item[face + "_delta"] = rx * abs(
                item[face + "_vertical"] - latest["环浆完整"][face + "_vertical"]
            )
    need(
        latest["中部空段"]["in_delta"] < 0.01 * latest["入口空段"]["in_delta"],
        "孔口标距的可辨识性有变化",
    )
    return {
        "cases": len(records),
        "slices": lengths,
        "levels": 3,
        "mesh": [index[j, "环浆完整"] for j in range(1, 4)],
        "details": latest,
        "mid_peaks": [index[k, "中部空段"]["peak"] for k in range(1, 4)],
        "change": change,
        "loss": loss,
        "plans": slots,
        "increment": rx,
        "patch": max(r["patch"] for r in records),
        "error": max(r["error"] for r in records),
    }
