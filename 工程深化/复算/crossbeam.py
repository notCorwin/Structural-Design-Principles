"""横隔梁穿筋组件 D。三道、每道五格，模型坐标与 G3 主梁一致，原点在 G3 左支点。
贯通筋以直条和可拆锚板占位，未选定产品，不计螺纹、护盖、调平料和端部加强钢筋。
"""

from __future__ import annotations

from collections import Counter
from itertools import combinations, pairwise
from math import atan, degrees, pi, sqrt

import layout as g
from analysis import FCD, OD, area, export_csv
from cages import Bar, Path3, course_modules, hoop, ports
from clearance import parallel

ROWS = [(a + b) / 2 for a, b in zip(g.HOLE_U[::2], g.HOLE_U[1::2])]
GIRDERS = [g.TRANS * (i - 2) for i in range(6)]
LEFT = GIRDERS[0] - g.B / 2
RIGHT = GIRDERS[-1] + g.B / 2
CELL = g.TRANS - g.B
STRIP = round(g.Bridge().diaph_b * 1000)
DEPTH = round(g.Bridge().diaph_h * 1000)
PLATE = {
    "w": 280,
    "h": 250,
    "t": 95,
    "hole": 42,
    "nut": 72,
    "tool": 84,
    "gap": 20,
    "ext": 210,
}
ZONE = 56


def plates():
    out = []
    for i, c in enumerate(ROWS):
        ys = g.HOLE_MID if i == 1 else g.HOLE_Y
        groups = ys[: len(ys) // 2], ys[len(ys) // 2 :]
        for j, group in enumerate(groups):
            y0, y1 = group[0], group[-1]
            plate = dict(PLATE, h=360 if i == 1 else PLATE["h"], holes=2 * len(group))
            for label, z, sign in [("负", LEFT, -1), ("正", RIGHT, 1)]:
                out.append(
                    dict(
                        id=f"D-P-{i + 1}{j + 1}" + ("L" if sign < 0 else "R"),
                        u=c,
                        y=(y0 + y1) / 2,
                        z=z + sign * (PLATE["gap"] + PLATE["t"] / 2),
                        side=label,
                        row=i + 1,
                        pair=j + 1,
                        **plate,
                    )
                )
    return out


def mapped(p, fn):
    q = Path3(fn(*p.start))
    q.parts = [tuple(fn(*v) for v in seg) for seg in p.parts]
    return q


def bars():
    out = []
    count = Counter()

    def add(i, name, d, key, p):
        count[i] += 1
        out.append(
            Bar(f"D-D{i:02d}-{count[i]:03d}", f"D{i}", name, d, OD[d], "HRB400", key, p)
        )

    for hole in ports():
        u, y, _ = hole.path.start
        L = PLATE["ext"]
        add(
            1,
            "贯通弦筋",
            g.DMAIN,
            hole.ident + f" u={u:g} y={y:g}",
            Path3((u, y, LEFT - L)).line((u, y, RIGHT + L)),
        )
    for i, c in enumerate(ROWS):
        for j, gx in enumerate(GIRDERS[:-1]):
            base = f"横隔梁{i + 1} G{j + 1}—G{j + 2}"
            start = gx + g.B / 2
            for k in range(17):
                z = start + 48 + 99 * k
                p = hoop(z - 8, 98, g.T + 52, g.T + DEPTH - 52, (-1) ** k)
                add(
                    2,
                    "竖向封闭箍",
                    12,
                    base + f" z={z:g}",
                    mapped(p, lambda x, h, w, c=c: (c + w, h, x)),
                )
            for k in range(8):
                y = 639 + 66 * k
                p = hoop(y - 9, 80, start + 60, start + CELL - 60, (-1) ** k, step=18)
                add(
                    3,
                    "水平封闭箍",
                    12,
                    base + f" y={y}",
                    mapped(p, lambda x, h, w, c=c: (c + w, x, h)),
                )
    return out


def conflicts(eps=0.005):
    # 端横隔与中横隔分别检查首格，包括封闭箍自身。
    _, sp = course_modules()
    allbars = bars()
    gaps = []
    para = []
    for i in range(2):
        local = [
            r
            for r in allbars
            if (r.mark == "D1" and abs(r.path.start[0] - ROWS[i]) < 100)
            or r.key.startswith(f"横隔梁{i + 1} G1—G2")
        ]
        near, tab = local_check(local, eps, sp)
        gaps.extend(dict(kind="中" if i else "端", **x) for x in near)
        para.extend(dict(kind="中" if i else "端", **x) for x in tab)
    return gaps, sorted(para, key=lambda r: r["gap"])


def local_check(local, eps, sp):
    trees = [sp.Tree(b.path.sample(eps=eps)) for b in local]
    gap = {}
    checks = []
    for i, j in combinations(range(len(local)), 2):
        a, b = local[i], local[j]
        key = "/".join(sorted((a.mark, b.mark)))
        d = sqrt(trees[i].closest(trees[j])) - (a.od + b.od) / 2 - 2 * eps
        if d < gap.get(key, {}).get("lower", 1e6):
            gap[key] = {"pair": key, "a": a.ident, "b": b.ident, "lower": d}
    for a in (next(x for x in local if x.mark == "D2"), local[-1]):
        sub = [mapped(a.path, lambda u, y, z: (u, y, z)) for _ in a.path.parts]
        for p, seg in zip(sub, a.path.segments(), strict=True):
            p.start = seg[0]
            p.parts = [seg[1:]]
        items = [sp.Tree(p.sample(eps=eps)) for p in sub]
        near = []
        for i, j in combinations(range(len(items)), 2):
            if sum(p.length for p in sub[i + 1 : j]) < 2 * a.od:
                continue
            near.append(sqrt(items[i].closest(items[j])) - a.od - 2 * eps)
        checks.append(
            {"pair": a.mark + " 回头", "a": a.ident, "b": a.ident, "lower": min(near)}
        )
    return list(gap.values()) + checks, parallel(local)


def summary(result):
    checks, para = conflicts()
    allbars = bars()
    rows = []
    for i in range(1, 4):
        items = [x for x in allbars if x.mark == f"D{i}"]
        if max(v.length for v in items) - min(v.length for v in items) > 1e-6:
            raise ValueError("长度分组有误")
        rows.append(
            {
                "mark": items[0].mark,
                "name": items[0].name,
                "d": items[0].d,
                "n": len(items),
                "length": items[0].length,
                "mass": sum(v.mass for v in items),
            }
        )
    export_csv("E24-横隔梁组件净空", checks)
    export_csv("E25-横隔梁端板占位", plates())

    # 各弦筋按全强度反算端锚要求，孔口及灌浆不计钢筋抗拔贡献。
    def group(r):
        mid = r["kind"] == "中"
        p = next(x for x in plates() if (x["row"] == 2) == mid)
        ys = r["ys"]
        n = r["n"]
        gross = p["w"] * p["h"]
        net = gross - n * pi * ZONE**2 / 4
        rho = (gross - n * pi * p["hole"] ** 2 / 4) * p["t"] * 7.85e-6
        x0 = (g.HOLE_U[1] - g.HOLE_U[0]) / 2
        dy = min(b - a for a, b in pairwise(ys))
        reach = min(ys[n // 2 - 1] - ys[0], ys[-1] - ys[n // 2]) / 2
        far = ((p["w"] / 2 - x0) ** 2 + (p["h"] / 2 - reach) ** 2) ** 0.5
        q = r["force"] * 1e3 / net
        eq = 0.9 * FCD * net / 1000
        ss = 3 * q * 100**2 / p["t"] ** 2
        ring = pi / 4 * (p["nut"] ** 2 - p["hole"] ** 2)
        head = result["tie"] * 1000 / ring
        torque = result["tie"] * 1000 / (pi * p["nut"] * p["t"])
        zbar = r["zbar"]
        arm = CELL / 2
        angle = atan(zbar / arm)
        diag = r["vd"] * sqrt(1 + (arm / zbar) ** 2)
        tie = r["md"] * 1000 / zbar
        return {
            "kind": r["kind"],
            "gross": gross,
            "net": net,
            "q": q,
            "nominal": eq,
            "far": far,
            "cone": p["nut"] / 2 + p["t"],
            "plate_mass": rho,
            "stress": ss,
            "head": head,
            "shear": torque,
            "zbar": zbar,
            "angle": degrees(angle),
            "diag": diag,
            "tie": tie,
            "need": diag * 1000 / (0.60 * 1.3 * FCD * STRIP),
            "tool_gap": min(2 * x0, dy) - p["tool"],
            "num": 4 if mid else 8,
        }

    groups = [group(r) for r in result["sections"]]
    mass = sum(x["plate_mass"] * x["num"] for x in groups)
    return dict(
        width=STRIP,
        depth=DEPTH,
        cell=CELL,
        rows=rows,
        mass=sum(r["mass"] for r in rows),
        n=len(allbars),
        checks=checks,
        parallel=para,
        cover=min(STRIP / 2 - 98 - OD[12] / 2, 52 - OD[12] / 2),
        centres=ROWS,
        plate=PLATE,
        num=len(plates()),
        sw=2 * area(12) / (99 * STRIP),
        sh=16 * area(12) / (STRIP * DEPTH),
        groups=groups,
        plates=plates(),
        plate_total=mass,
        grout=result["grout"] * len(GIRDERS),
        dry_mass=sum(r["mass"] for r in rows) + mass,
        **{k: v for k, v in groups[1].items() if k not in ("num", "kind")},
    )
