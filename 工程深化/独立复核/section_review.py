"""由三维轴线和已复核切口表独算 E 抗弯、裂缝、间距、剪扭占用和孔边应力统计。"""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import pairwise
from math import pi, sqrt

import numpy as np
from geometry_review import tag
from scipy.optimize import brentq
from sources import DES, data, match, need


def beam_sections(parts, grid):
    # 从支点间水平段读数，排除外伸弯头及不在主受力组内的钢筋。
    byid = defaultdict(list)
    for key, segments in parts.items():
        for p, mid, q, length in segments:
            if mid is None and p[0] < 9420 < q[0] and p[1:] == q[1:]:
                byid[tag(key)].append(p)
    need(len(byid[1]) == 20 and len(byid[11]) == 11, "钢筋计数")
    effects = {r["name"]: r["design"] for r in grid["control"]}
    sections = {}
    for key, i, d, b, span, ms, ml in [
        ("flex", 1, 32, 1540, 420, "Ms", "Ml"),
        ("neg", 11, 16, 420, 2100, "Msn", "Mln"),
    ]:
        ys = [p[1] if i == 1 else 1900 - p[1] for p in byid[i]]
        h0 = sum(ys) / len(ys)
        area = len(ys) * d * d * pi / 4
        # 平衡受压区。正弯仅取预制板宽，负弯受压宽度取腹板。
        x = 330 * area / (b * 22.4)
        need(0 < x < 280, key)
        cap = 330 * area * (h0 - x / 2) / 1.0e6

        def crack(
            shift, loss, factor, i=i, area=area, h0=h0, d=d, span=span, ms=ms, ml=ml
        ):
            z = h0 - shift
            a = area * (1 - loss)
            ratio = max(0.01, min(0.10, a / (2 * span * (1900 - z))))
            numerator = (effects[ms] + 0.5 * effects[ml]) * 1.0e6 * factor
            return (50 + d) * numerator / (200000 * 0.87 * a * z * (0.36 + 1.7 * ratio))

        for k, v in [("As", area), ("h0", h0), ("x", x), ("Mu", cap)]:
            match(
                "工程截面",
                key + " " + k,
                v,
                DES[key][k],
                {"As": "mm²", "h0": "mm", "x": "mm", "Mu": "kN·m"}[k],
            )
        w = crack(0, 0, 1)
        match("工程裂缝", key, w, DES["crack" if i == 1 else "wneg"]["w"], "mm", 2.0e-7)
        sections[key] = {
            "h0": h0,
            "As": area,
            "x": x,
            "Mu": cap,
            "w": w,
            "margin": cap - effects["Md" if i == 1 else "Mn"],
        }
        if i == 1:
            study = data(17)
            need(len(study) == 60, "裂缝敏感性")
            for j, row in enumerate(study, 1):
                trial = crack(*(float(row[p]) for p in ["shift", "loss", "factor"]))
                match("工程裂缝", f"组合 {j}", trial, float(row["w"]), "mm", 2.0e-7)
            sections[key]["adverse"] = crack(5, 0.02, 1.05)
            sections[key]["extreme"] = crack(10, 0.04, 1.15)
    # 以分块形心法重建正弯开裂中性轴和刚度。
    n = 200000 / 32775
    z = [p[1] for p in byid[1]]

    def stressbalance(c):
        return (
            1540 * 280 * (c - 140)
            + 420 * (c - 280) ** 2 / 2
            - n * 256 * pi * sum(y - c for y in z)
        )

    c = brentq(stressbalance, 280, 1900)
    inertia = (
        1540 * 280 * ((c - 140) ** 2 + 280**2 / 12)
        + 420 * (c - 280) ** 3 / 3
        + n * 256 * pi * sum((y - c) ** 2 for y in z)
    )
    match("工程截面", "E 开裂轴", c, DES["sec"]["xcr"], "mm")
    match(
        "工程截面",
        "E 开裂惯性矩",
        inertia / 1.0e9,
        DES["sec"]["Icr"] / 1.0e9,
        "10⁹ mm⁴",
    )
    return sections, byid, c, inertia


def pitch(byid, c, inertia, moment):
    rows = []
    for j, i in enumerate((1, 2)):
        y = max(pt[1] for pt in byid[i])
        positions = sorted(z for _, v, z in byid[i] if v == y)
        s = max(b - a for a, b in pairwise(positions))
        dc = 1900 - y
        # 全部换成 in、ksi 后计算，再转回公制。
        sigma = (200000 / 32775) * moment * 1e6 * (y - c) / inertia
        beta = 1 + (dc / (0.7 * y))
        allowed = (
            700 * 0.75 / (beta * (sigma / 6.894757293168)) - 2 * dc / 25.4
        ) * 25.4
        for k, v, unit in [
            ("moment", moment, "kN·m"),
            ("sig", sigma, "MPa"),
            ("pitch", s, "mm"),
            ("allow", allowed, "mm"),
        ]:
            match("间距对照", f"E{i} {k}", v, float(data(34)[j][k]), unit, 1.0e-5)
        rows.append(
            {
                "mark": "E" + str(i),
                "s": s,
                "allow": allowed,
                "stress": sigma,
                "M": moment,
            }
        )
    return rows


def allocation(summary, byid, c, inertia):
    # 重建各单元双端包络。将左切口映射至前一单元，避开跨支点取大。
    table = defaultdict(lambda: {"v": 0.0, "t": 0.0, "mp": 0.0, "mn": 0.0})
    service = 0.0
    for row in data(6):
        name = row["mode"][0]
        if name == "R":
            continue
        index = int(row["i"]) - int(row["mode"].endswith("-"))
        if name == "M" and int(row["sign"]) > 0:
            service = max(
                service, sum(float(row[v]) for v in ("g1", "g2", "qi", "walk"))
            )
            col = "mp"
        else:
            col = {"M": "mn", "V": "v", "T": "t"}[name]
        if index < 80:
            box = table[index]
            factor = {"mp": 1.03, "mn": 1.05, "v": 1.05, "t": 1.10}[col]
            box[col] = max(box[col], factor * float(row["uls"]))
    summary["spacing"] = pitch(byid, c, inertia, 1.03 * service)
    records = data(35)
    loc = {-6: -560, -5: -464, -4: -368, -3: -272, -2: -176, -1: -88}
    loc.update({i: i * 117.75 for i in range(81)})
    expected = Counter(float(r["u"]) for r in data(19))
    Ww = 420**2 * (3 * 1900 - 420) / 6
    flange = 1680 * 280**2 / 2
    width = 312 - 13.9
    height = 1900 - 52 - 300 - 13.9
    longitudinal = pi * (64 * sum(len(byid[i]) for i in (2, 3, 4)) + 16 * len(byid[6]))
    need(len(byid[6]) == 22 and sum(len(byid[i]) for i in (2, 3, 4)) == 8, "周边扭筋")
    result = []
    for idx, env in sorted(table.items()):
        l, r = loc[idx], loc[idx + 1]
        space = 128 if l < -380 else 98
        for face, key in [("下", "mp"), ("上", "mn")]:
            if env[key] <= 0.0:
                continue
            rec = records[len(result)]
            need(
                rec["side"] == face and float(rec["l"]) == l and float(rec["r"]) == r,
                ("分段", rec),
            )
            for opt, val in env.items():
                need(abs(val - float(rec[opt])) < 2.0e-6, ("分段包络", opt, val, rec))
            top = key == "mn"
            sections = summary["neg" if top else "flex"]
            a = sections["As"]
            h = sections["h0"]
            ratio = (
                (l + (503 if top else 365)) / (480 if top else 960) if l >= 0 else 0.0
            )
            p = min(2.5, 100 * a * min(1.0, ratio) / (420 * h))
            alpha = 0.90 if l < 0 else (1.0 if top else 1.1)
            single = 36 * pi
            zeta = longitudinal * space / (single * 2 * (width + height))

            def shares(
                diam,
                error,
                space=space,
                l=l,
                r=r,
                h=h,
                p=p,
                env=env,
                alpha=alpha,
                zeta=zeta,
                single=single,
            ):
                hits = max(
                    [
                        k
                        for x, k in expected.items()
                        if l <= x + diam * 0.5 + error and r >= x - diam * 0.5 - error
                    ],
                    default=0,
                )

                def sv(part):
                    a = 2 * part * single
                    return (
                        4.0e-4
                        * alpha
                        * 420
                        * (h - hits * diam)
                        * sqrt((2 + 0.6 * p) * sqrt(50) * a * 330 / (420 * space))
                        - env["v"]
                    )

                def st(part):
                    concrete = 0.175 * 1.83 * Ww
                    steel = (
                        1.2
                        * 330
                        * single
                        * sqrt(min(1.7 * part**2, part * zeta))
                        * width
                        * height
                        / space
                    )
                    return (concrete + steel) / 1.0e6 - env["t"] * Ww / (Ww + flange)

                return (
                    hits,
                    *(brentq(fn, 0.0, 1.0) if fn(0) < 0 else 0 for fn in (sv, st)),
                )

            holes, v, t = shares(54, 0)
            holes2, v2, t2 = shares(55, 2)
            need(holes == int(rec["holes"]) and max(v + t, v2 + t2) < 1.0, "剪扭分配")
            for name, s in [("shear", v), ("torsion", t), ("need", v + t)]:
                match("剪扭", f"{l:g} {face} {name}", s, float(rec[name]), "", 2.0e-7)
            result.append(
                {
                    "l": l,
                    "r": r,
                    "face": face,
                    "holes": holes,
                    "holes2": holes2,
                    "shear": v,
                    "torsion": t,
                    "need": v + t,
                    "adverse": v2 + t2,
                }
            )
    need(len(table) == 86 and len(result) == len(records), "逐段剪扭漏项")
    summary["sharing"] = {
        "rows": len(result),
        "critical": max(result, key=lambda r: r["need"]),
        "adverse": max(result, key=lambda r: r["adverse"]),
        "opening": max([r for r in result if r["holes2"]], key=lambda r: r["adverse"]),
    }


def triangles():
    # 仅查原始三角形的几何、峰值与面积加权分位。此步不重新求解局部场。
    mesh = data(28)
    cases = [r for r in data(27) if int(r["dx"]) == 16]
    centres = np.array([[float(x["u"]), float(x["y"])] for x in data(19)[:8]])
    pts = np.array(
        [[float(r[k + j]) for j in "012" for k in ("u", "y")] for r in mesh]
    ).reshape(-1, 3, 2)
    areas = np.abs(np.linalg.det(pts[:, 1:] - pts[:, :1])) * 0.5
    pos = pts.mean(axis=1)
    dist = np.linalg.norm(pos[:, None, :] - centres, axis=2)
    nearest = dist.argmin(axis=1)
    sel = dist.min(axis=1) < 90
    need(
        areas.min() > 0 and len({q["id"] for q in mesh}) == len(mesh),
        "孔边网格退化或重号",
    )
    results = []
    for case in cases:
        name = case["case"]
        stress = np.array([float(q[name]) for q in mesh])
        worst = np.argmax(np.where(sel, stress, -np.inf))
        match("孔周应力", name + " 峰值", stress[worst], float(case["t"]), "MPa")
        match("孔周应力", name + " 孔号", nearest[worst] + 1, int(case["hole"]), tol=0)
        quantiles = []
        for j in range(8):
            mask = sel & (nearest == j)
            values = stress[mask]
            weights = areas[mask]
            idx = np.argsort(values)[::-1]
            q = values[
                idx[
                    np.searchsorted(
                        np.cumsum(weights[idx]), weights.sum() * 0.05, side="right"
                    )
                ]
            ]
            match(
                "孔周应力",
                name + f" Q{j + 1:02}",
                q,
                float(case[f"Q{j + 1:02}"]),
                "MPa",
                0.00001,
            )
            quantiles.append(float(q))
        results.append(
            {
                "case": name,
                "peak": float(stress[worst]),
                "u": float(pos[worst, 0]),
                "y": float(pos[worst, 1]),
                "hole": int(nearest[worst] + 1),
                "q95": max(quantiles),
            }
        )
    return {"n": len(mesh), "chosen": int(sel.sum()), "cases": results}


def sections(parts, grid):
    summary, byid, c, inertia = beam_sections(parts, grid)
    allocation(summary, byid, c, inertia)
    summary["holes"] = triangles()
    return summary
