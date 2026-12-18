"""独立计算、文件回读及交付包一致性检查。--numbers 只用 Python 标准库。

不调用主计算引擎。用多边形截面积分、单位荷载闭式积分及独立下料式交叉核对。
本工具检查第 2 组指定图样的一致性，不能评定未提供的现场工况或替代工程审查。
"""

from __future__ import annotations

import argparse
import json
import math as m
import sys
from collections import Counter, defaultdict
from itertools import groupby, pairwise
from pathlib import Path
from unicodedata import normalize

import papercheck
from project import (
    BLANK,
    BOOK,
    CAD,
    DETAIL,
    DOTS,
    FIGURES,
    GUIDE,
    INSERT,
    MOMENT,
    PAPER,
    PLAN,
    PLOT,
    ROOT,
    RULERS,
    SCORE,
    STEPS,
    TILES,
    check_archive,
    read_data,
    release_files,
)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def near(got, expected, label, tol=2e-7, rel=1e-10):
    if (
        not m.isfinite(got)
        or not m.isfinite(expected)
        or not m.isclose(got, expected, abs_tol=tol, rel_tol=rel)
    ):
        raise ValueError(f"{label}，文件中为 {got}，独立复算为 {expected}")


def fields(row, tag, **values):
    for k, v in values.items():
        near(row[k], v, tag + " " + k)


L, H = 19600, 9800


def phi(u):
    return 1 - ((H - u) / H) ** 2


# 与钢筋大样一致的图示标注值；不调用 design.ordinates 与 design.schedule。
bars = (32, 25, 22, 32, 32, 32)
ds = bars + (28, 8, 6, 6, 12, 8, 22)
od = (35.8, 28.4, 25.1, 35.8, 35.8, 35.8, 31.6, 8.0, 7.0, 7.0, 13.9, 9.3, 25.1)
areas = [m.pi * d**2 / 2 for d in bars]
Y = (1446.5, 1414.4, 1387.65, 1357.2, 1321.4, 1285.6)
U = (0, 1000, 1970, 2920)
yt = (41, 119.7, 119.7, 119.7)
B = [u + y - t for u, y, t in zip(U, Y[2:], yt)]
C = [u + 750 - t for u, t in zip(U, yt)]
radius = (237, 342, 342, 342)
trim = [r * (m.sqrt(2) - 1) for r in radius]
T = [x + y for x, y in zip(B, trim)]
ends = T + [H]
ties = [-149, -44, 51, 146, *range(220, 2301, 80), *range(2425, H + 1, 125)]
ties = ties + [L - u for u in reversed(ties[:-1])]
Arow = [sum(areas[:k]) for k in range(2, 7)]
weighted = [a * y for a, y in zip(areas, Y)]
h0 = [sum(weighted[: i + 2]) / a for i, a in enumerate(Arow)]
ratio = [a / (2 * y) for a, y in zip(Arow, h0)]
av = 32 * m.pi
n = 200000 / 31500
M, G, Ms, Ml = 2854.4665, 1132.83, 1754.55, 1511.97


def shear(t):
    return 489.25 - (489.25 - 131.81) * t / H


def weld_axes(g):
    """自相邻钢筋中心线与外包径反求焊缝接触位置，按实际两端及两片骨架逐处复核。"""
    layout = g["seams"]
    fields(
        layout,
        "焊缝汇总",
        pitch=875,
        shortCount=180,
        longCount=32,
        shortMetres=27.40,
        totalMetres=36.96,
    )
    check(len(layout["short"]) == 5, "相邻排侧焊未齐")
    segments = []
    obstructions = []
    for i, (row, start, count) in enumerate(
        zip(layout["short"], [487.5, 1737.5, 3112.5, 4112.5, 4862.5], [11, 10, 8, 7, 6])
    ):
        y = Y[i + 1] + od[i + 1] / 2
        size = 2.5 * max(bars[i], bars[i + 1])
        name = f"N{i + 1}/N{i + 2}"
        centers = [start + 875 * j for j in range(count)]
        check(row["id"] == name and row["centers"] == centers, name + " 短缝中心")
        fields(row, name, height=y, len=size, midgap=L - 2 * centers[-1])
        near(Y[i] - y, od[i] / 2, name + " 双筋相贴")
        left = T[i - 1] + 2 * size if i else -1.5
        if i:
            segments.append(("B", name, (T[i - 1], y, 39.25), (left, y, 39.25)))
        for x in centers:
            lo, hi = x - size / 2, x + size / 2
            check(left < lo < hi < H, name + " 短缝位于直段")
            segments.append(("S", name, (lo, y, 39.25), (hi, y, 39.25)))
            obstructions.extend([s for s in ties if lo - 4 <= s <= hi + 4])
    check(sorted(obstructions) == [460, 1340, 1740, 2220], "短缝与箍筋的投影位置")
    gaps = [
        max(a[0] - d[0], c[0] - b[0])
        for _, pair, a, b in segments
        for _, other, c, d in segments
        if pair.split("/")[1] == other.split("/")[0]
    ]
    near(layout["gap"], min(gaps), "相邻侧缝错开量")
    check(min(gaps) > 0, "相邻侧缝重合")
    segments.append(("U", "N3/N13", (-12.55, 41, 310), (-12.55, 41, 420)))
    for i in range(1, 4):
        end = U[i] - trim[i]
        segments.append(
            (
                "U",
                f"N{i + 3}/N7",
                (end - 5 * bars[i + 2], 101.8, 39.25),
                (end, 101.8, 39.25),
            )
        )
    check(layout["endCenters"] == [340, 740, 1140], "端肢短缝位置")
    for cy in [340, 740, 1140]:
        segments.append(
            ("V", "N1/N2", (-93.2, cy - 40, 39.25), (-93.2, cy + 40, 39.25))
        )
    result = []
    for kind, pair, p, q in segments:
        for sign in (1, -1):
            for right in (False, True):
                points = [
                    (L - u if right else u, 5600 + sign * z, 1500 - y)
                    for u, y, z in (p, q)
                ]
                result.append((kind, pair, *points))
    near(
        2 * sum(m.dist(p, q) for _, _, p, q in result) / 1000,
        layout["totalMetres"],
        "双面净焊长",
    )
    return result


def steel(g):
    weld_axes(g)
    # 用折线各段的理论长度减去每个倒圆处的切线，再加弧长。
    lengths = [L + 3 + 2 * (1336.9 - 101.8) + m.pi * r for r in [109.6, 77.5]]
    for i in range(4):
        a = radius[i]
        e = 2 * a * m.tan(m.pi / 8) - a * m.pi / 4
        f = 2 * a - a * m.pi / 2 if i == 0 else e
        free = 480 if i == 0 else 680
        theoretical = 480 + 237 if i == 0 else 680 + 342 * (m.sqrt(2) - 1)
        shape = L - 2 * B[i] + 2 * (m.sqrt(2) * (B[i] - U[i]) + theoretical - e - f)
        lengths.append(shape)
        fields(
            g["bends"][i],
            f"N{i + 3} 弯点",
            U=U[i],
            B=B[i],
            C=C[i],
            T=T[i],
            R=a,
            Ta=U[i] + (a if i == 0 else trim[i]) / m.sqrt(2),
            Tb=B[i] - trim[i] / m.sqrt(2),
            tail=free,
            length=shape,
        )
    lengths.extend(
        (
            19902,
            2 * (1446.5 - 86) + 78.5 + 96 + 450 * m.pi * 22.75 / 180,
            19906,
            2953,
            2040,
            19900,
            1530,
        )
    )
    count = [2] * 7 + [181, 18, 36, 197, 14, 2]
    check(g["ties"] == ties and len(ties) == 181, "全梁箍筋里程不符")
    check(g["turns"] == [1, -1] * 90 + [1] and g["yaw"] == 16, "相邻道偏钩应交替")
    check(
        g["wingX"] == [-86, 100, 210, *range(300, 19301, 100), 19390, 19500, 19686],
        "翼板横筋漏排或支座处重复",
    )
    check(g["D"] == list(bars) and g["OD"] == list(od[:6]), "钢筋直径与指定试配不一致")
    for y, other in zip(Y, g["Y"]):
        near(other, y, "主筋轴线位置")
    table = g["steel"]
    check(len(table["rows"]) == 13 and sum(count) == 462, "钢筋编号或总根数不符")
    totals = Counter()
    sizes = Counter()
    for j, (row, d, l, c) in enumerate(zip(table["rows"], ds, lengths, count), 1):
        label = f"N{j}"
        kind = "HPB300" if j == 8 else "HRB400"
        check(row["id"] == label and row["mat"] == kind, label + " 钢种或编号")
        unit = m.pi / 4 * (d / 1000) ** 2 * 7850
        mass = c * l / 1000 * unit
        fields(
            row,
            label + " 下料",
            d=d,
            num=c,
            length=l,
            lm=c * l / 1000,
            unit=unit,
            kg=mass,
        )
        totals[kind] += mass
        sizes[kind, d] += mass
    for label, value in totals.items():
        near(table["by"][label], value, label + " 质量")
    near(table["total"], sum(totals.values()), "钢筋总重")
    check(len(sizes) == len(table["sizes"]), "直径汇总缺项")
    for line in table["sizes"]:
        near(line["kg"], sizes[line["mat"], line["d"]], "直径汇总")


def polygon_moments(w, sloping, depth):
    """用闭合轮廓的有向边界积分求 A、S、I。以顶边为矩轴，可截到任意深度。"""
    e = 160 - (w - 200) * 80 / 1900 if sloping else 120.0
    r = 160 if sloping else 120.0
    shape = [
        (-w / 2, 0),
        (w / 2, 0),
        (w / 2, e),
        (100, r),
        (100, 1500),
        (-100, 1500),
        (-100, r),
        (-w / 2, e),
    ]
    clipped = []
    for (a, b), (c, d) in pairwise(shape + [shape[0]]):
        if b <= depth:
            clipped.append((a, b))
        if (b <= depth) != (d <= depth):
            clipped.append((a + (c - a) * (depth - b) / (d - b), depth))
    A = S = I = 0
    for (a, b), (c, d) in pairwise(clipped + [clipped[0]]):
        cross = a * d - c * b
        A += cross / 2
        S += cross * (b + d) / 6
        I += cross * (b * b + b * d + d * d) / 12
    return A, S, I


def props(width, sloped, index):
    # 用牛顿法解开裂截面矩平衡，直接与边界积分的未开裂截面组合。
    a, v = Arow[index], h0[index]
    x = 300.0
    for _ in range(12):
        q, s, I = polygon_moments(width, sloped, x)
        x -= (q * x - s - n * a * (v - x)) / (q + n * a)
    q, s, I = polygon_moments(width, sloped, x)
    near(q * x - s, n * a * (v - x), "换算截面静矩平衡")
    icr = (
        I
        - 2 * s * x
        + q * x * x
        + n * sum(w * (y - x) ** 2 for w, y in zip(areas[: index + 2], Y))
    )
    A, S, I = polygon_moments(width, sloped, 1500)
    At = A + (n - 1) * a
    y = (S + (n - 1) * a * v) / At
    I0 = (
        I
        - 2 * y * S
        + A * y * y
        + (n - 1) * sum(w * (yi - y) ** 2 for w, yi in zip(areas[: index + 2], Y))
    )
    # 从下缘一侧的换算截面算面积矩，与主程序的上侧不同。
    S0 = 100 * (1500 - y) ** 2 + (n - 1) * a * (v - y)
    W0 = I0 / (1500 - y)
    return {
        "x": x,
        "Icr": icr,
        "Bcr": 31500 * icr,
        "I0": I0,
        "B0": 29925 * I0,
        "y0": y,
        "A0": At,
        "S0": S0,
        "W0": W0,
        "gamma": 2 * S0 / W0,
        "Mcr": 4.4e-6 * S0,
    }


def width(i, u, up=0.0, outside=False):
    a = Arow[i]
    y = h0[i] - up
    rho = min(0.1, max(0.01, a / (400 * (1500 - y))))
    de = 2 * a / m.pi / sum(bars[: i + 2])
    cover = (35.6 if outside else 37.5) + up
    ss = Ms * phi(u) * 1e6 / (0.87 * a * y)
    w = (
        (Ms + 0.5 * Ml)
        * phi(u)
        / (0.87 * a * y)
        * 5
        * (cover + 1.3 * de)
        / (0.36 + 1.7 * rho)
    )
    return w, ss, de


def flexure(q):
    f = q["f"]
    near(f["effectiveTop"], 160 - 80 * 1440 / 1900, "实际翼板边缘厚度")
    x = (
        2
        * M
        * 1e6
        / (16.1 * 1640)
        / (1362 + m.sqrt(1362**2 - 2 * M * 1e6 / (16.1 * 1640)))
    )
    fields(
        f, "跨中初选", req=M * 1e6 / (330 * (1362 - x / 2)), x=x, minP=45 * 1.52 / 330
    )
    check([t["ok"] for t in f["trial"]] == [False, False, True, True], "主筋试配判据")
    for i in range(5):
        tag = f"计入 {i + 2} 排"
        ar, v = Arow[i], h0[i]
        x = 330 * ar / (16.1 * 1640)
        mu = 16.1 * 1640 * x * (v - x / 2) * 1e-6
        real = x
        for _ in range(10):
            ca, cs, _ = polygon_moments(1640, True, real)
            real += (330 * ar / 16.1 - ca) / min(1640, 200 + 1900 * (160 - real) / 80)
        true = 16.1 * (ca * v - cs) * 1e-6
        s = f["sec"][i]
        fields(
            s,
            tag,
            As=ar,
            h0=v,
            x=x,
            Mu=mu,
            xi=x / v,
            P=ratio[i],
            trueX=real,
            trueMu=true,
        )
        u = ends[i]
        test = f["tests"][i]
        fields(
            test,
            tag,
            u=u,
            M=M * phi(u),
            reserve=mu - M * phi(u),
            trueReserve=true - M * phi(u),
        )
        check(
            min(true, mu) > M * phi(u) and real < 0.53 * Y[i + 1], tag + " 正截面承载力"
        )
        if mu <= M:
            near(phi(s["full"]) * M, mu, tag + " 水平线交点")
        else:
            check(s["full"] is None, tag + " 不存在交点")
        if i < 4:
            if test["uf"] is not None:
                near(test["uf"], f["sec"][i + 1]["full"], tag + " 充分利用点")
                near(test["clear"], test["uf"] - u - h0[i + 1] / 2, tag + " 弯点余距")
            if test["un"] is not None:
                near(test["un"], s["full"], tag + " 不需要点")
                check(C[i] < test["un"], tag + " 与梁轴交点过晚")
            near(phi(test["wa"]) * width(i, H)[0], 0.2, tag + " 裂缝控制点")
        w, ss, de = width(i, u)
        fields(
            f["widths"][i],
            tag,
            w=w,
            ss=ss,
            de=de,
            rib=width(i, u, outside=True)[0],
            plus5=width(i, min(H, u + 20), 5)[0],
            move=width(i, min(H, u + 20), 2)[0],
        )
        check(w < 0.2, tag + " 名义裂缝超限")
    near(
        max(width(i, min(u + 20, H), f["tol"])[0] for i, u in enumerate(ends)),
        0.20,
        "裂缝偏差反解",
    )
    near(polygon_moments(2100, True, 1500)[0], q["p"]["A"], "混凝土轮廓面积")


def vcon(y, p, pitch):
    return (
        1.1
        * 0.45
        * 0.2
        * y
        * m.sqrt(m.sqrt(35) * (2 + 0.6 * min(p, 2.5)) * av * 250 / (200 * pitch))
    )


def oblique(q):
    s = q["s"]
    share = 0.90 * shear(750)
    sv = (
        2e-7
        * 1.1**2
        * (2 + 0.6 * ratio[0])
        * m.sqrt(35)
        * av
        * 250
        * 200
        * h0[0] ** 2
        / share**2
    )
    fields(
        s,
        "抗剪配筋",
        share=share,
        Vprime=shear(750),
        svmax=sv,
        allShare=0.81 * sv,
        cap=0.102 * m.sqrt(35) * h0[4],
        lim=0.152 * h0[4],
    )
    for r, u, a in zip(s["shares"], [750, *B], areas[2:]):
        v = max(shear(u) - share, 0)
        fields(
            r,
            "分配剪力",
            s=u,
            Vs=v,
            req=v * m.sqrt(2) / 0.2475,
            have=a,
            cap=0.2475 * a / m.sqrt(2),
        )
    lower = []
    for r, u, pitch in zip(s["lower"], [0, 2300], [95, 125]):
        v = vcon(h0[4], ratio[0], pitch)
        fields(r, "抗剪下界", start=u, cap=v, V=shear(u), margin=v - shear(u))
        lower.append(v - max(shear(u), 2 * M * 1000 * (H - u) / H**2))
    near(s["strong"], min(e["margin"] for e in s["lower"]), "抗剪余量")
    near(q["node"]["margin"], min(lower), "等效荷载工况")
    expected = sorted([146, 220, 750, 2300, *B, *T])
    check(len(s["checks"]) == len(expected), "抗剪起点缺项")
    check(len(s["paired"]) == len(expected), "同工况截面数量")
    for u, alt in zip(expected, s["paired"]):
        # 另用区间二分，不调用正算中的二次方程。
        lo, hi = u, min(H - 0.01, u + 2650)
        for _ in range(70):
            t = (lo + hi) / 2
            depth = h0[sum(t >= v for v in T)]
            c = min(1.8 * depth, 0.3 * t * (2 * H - t) / (H - t))
            if t - u < c:
                lo = t
            else:
                hi = t
        load = 8 * M * 1e6 / L**2
        force = load * (H - t) / 1000
        moment = load * t * (L - t) / 2e6
        space = 95 if t <= 2300 else 125
        cap = vcon(depth, ratio[sum(u > x + 1e-6 for x in T)], space)
        fields(
            alt,
            "等效均布对应内力",
            s=u,
            c=c,
            t=t,
            h0=depth,
            M=moment,
            V=force,
            sv=space,
            cap=cap,
            margin=cap - force,
            m=moment * 1000 / (force * depth),
            res=0,
        )
    for u, r in zip(expected, s["checks"]):
        tag = r["name"]
        t = r["t"]
        i = sum(u > x + 1e-6 for x in T)
        y = h0[sum(t > x for x in T)]
        vc = vcon(y, ratio[i], 125)
        # 由配箍分段独立判断。十二个起点均在 146 及其后，前两段不越过 2300。
        local_step = 80 if t <= 2300 else 125
        local_vc = vcon(y, ratio[i], local_step)
        mv = M * phi(t) * 1e3 / (shear(t) * y)
        near(t - u, 0.6 * min(3, mv) * y, tag + " 水平投影回代")
        hits = []
        vs = 0.0
        for j in range(4):
            # 两直线端点的高差异号才相交。
            left = U[j] + (radius[j] if j == 0 else trim[j]) / m.sqrt(2)
            right = B[j] - trim[j] / m.sqrt(2)

            def residual(x, i=i, j=j, t=t, u=u):
                return h0[i] * (t - x) / (t - u) - (yt[j] + x - U[j])

            if residual(max(left, u)) * residual(min(right, t)) < 0 and min(
                right, t
            ) > max(left, u):
                row = r["hits"][len(hits)]
                near(residual(row["u"]), 0, "抗剪交点 " + tag)
                hits.append(f"N{j + 3}")
                sine = 1 / m.sqrt(2) if t < right else max(0, (T[j] - t) / radius[j])
                vs += areas[j + 2] * 0.2475 * sine
                near(m.sin(m.radians(row["angle"])), sine, "剪压端处的切线角")
        check([e["id"] for e in r["hits"]] == hits, tag + " 穿越钢筋")
        fields(
            r,
            tag,
            s=u,
            h0=y,
            C=t - u,
            m=mv,
            M=M * phi(t),
            V=shear(t),
            vcs=vc,
            vsb=vs,
            vu=vc + vs,
            margin=vc - shear(t),
            svLocal=local_step,
            vcsLocal=local_vc,
            marginLocal=local_vc - shear(t),
        )
        for step in r["trace"]:
            near(
                step["res"],
                step["t"] - u - min(1.8 * step["h0"], 600 * step["M"] / step["V"]),
                tag + " 投影迭代",
            )
    for method, field, start in (("uniformIndex", "margin", 146), ("localIndex", "marginLocal", 750)):
        critical = min(s["checks"], key=lambda row: row[field])
        check(critical[field] > 0 and critical["s"] == start, method + " 抗剪控制起点或余量异常")
        check(s[method] == s["checks"].index(critical), method + " 抗剪控制行错误")


def equilibrium(q):
    j = q["j"]
    F = [0.33 * a for a in areas]
    xj = j["X"]
    check(len(j["samples"]) == 4 and len(j["intervals"]) == 5, "斜截面抗弯缺项")
    for i, r in enumerate(j["samples"]):
        sn = m.sin(m.radians(r["theta"]))
        cs = m.cos(m.radians(r["theta"]))
        s, t, x = r["s"], r["t"], r["x"]
        tag = r["id"] + " 斜切"
        idx = i + 2
        near(
            (T[i] - r["u"]) ** 2 + (r["y"] - Y[idx] + radius[i]) ** 2,
            radius[i] ** 2,
            tag + " 圆弧交点",
        )
        near((t - r["u"]) * (1500 - x), (r["y"] - x) * (t - s), tag + " 斜线共点")
        hits = [
            u
            for u in ties
            if s < u < t and 86 <= 1500 - (1500 - x) * (u - s) / (t - s) <= 1446.5
        ]
        check(hits == r["hits"] and r["n"] == len(hits), tag + " 箍筋位置")
        near(sum(F[:idx]) + F[idx] * cs, 16.1 * 1640 * x / 1000, tag + " 水平平衡")
        near(F[idx] * sn + len(hits) * av * 0.25, shear(t), tag + " 竖向平衡")
        # 先对上缘取矩，再平移到压区中心。
        m0 = sum(f * y for f, y in zip(F[:idx], Y)) + F[idx] * (
            cs * r["y"] + sn * (t - r["u"])
        )
        m0 += sum((t - u) * av * 0.25 for u in hits)
        mr = (m0 - x * x * 16.1 * 1640 / 2000) / 1000
        fields(r, tag, mr=mr, m=M * phi(t), gap=mr - M * phi(t), V=shear(t))
        depth = r["trueX"]
        a, sy, _ = polygon_moments(1640, True, depth)
        near(a * 16.1 / 1000, sum(F[:idx]) + F[idx] * cs, tag + " 实际斜底水平平衡")
        st = r["trueS"]
        near(
            (t - r["u"]) * (1500 - depth),
            (r["y"] - depth) * (t - st),
            tag + " 实际斜底切线",
        )
        hits2 = [
            u
            for u in ties
            if st < u < t
            and 86 <= 1500 - (1500 - depth) * (u - st) / (t - st) <= 1446.5
        ]
        check(hits2 == hits, tag + " 斜底修正前后穿越竖肢一致")
        fields(r, tag, trueY=sy / a, trueMr=(m0 - 16.1 * sy / 1000) / 1000)
    u0 = j["firstHit"]
    near((u0 + yt[0]) / 1500 + u0 / T[0], 1, "首排斜直段与最早斜截面交点")
    near(j["straight3"], m.hypot(u0, u0) - radius[0], "首排斜直锚长")
    check(j["straight3"] > bars[2] * 33, "首排可用斜直段锚长")
    # 区段的几何筛选从端部锚固投影重新求得，另以 ≤1 mm 间隔全段复查。
    cuts = [0.0]
    for i, r in enumerate(j["stations"]):
        p = 0 if i == 0 else 1022 / m.sqrt(2)
        yy = yt[i] + ((237 if i == 0 else trim[i]) + 33 * bars[i + 2] - p) / m.sqrt(2)
        u = U[i] + yy - yt[i]
        start = max(T[i], 1500 * u / (1500 - yy))
        fields(r, "弯筋计入位置", start=start, u=u, y=yy)
        cuts.append(start)
    cuts.append(H)
    for i, (lo, hi) in enumerate(pairwise(cuts)):

        def moment(t, i=i):
            mu = 0
            for k in range(i + 2):
                arm = Y[k] - xj
                if k >= 2:
                    # 以弯起直段上折点对受压合力点作投影。
                    arm = min(arm, (t - U[k - 2] + yt[k - 2] - xj) / m.sqrt(2))
                mu += F[k] * arm
            return mu / 1000

        row = j["intervals"][i]
        t = row["t"]
        fields(row, "斜截面连续下界", lo=lo, hi=hi, mr=moment(t), m=M * phi(t))
        count = m.ceil(hi - lo)
        pts = (lo + (hi - lo) * index / count for index in range(count + 1))
        minimum = min(moment(v) - M * phi(v) for v in pts)
        near(row["gap"], minimum, "斜截面下界与连续采样比较", tol=0.0001)
    governing = min(j["intervals"], key=lambda row: row["gap"])
    near(governing["t"], T[1], "斜截面抗弯控制位置")
    near(j["margin"], governing["mr"] - governing["m"], "斜截面抗弯最小余量")
    node = q["node"]
    z = h0[0] - 75
    R = M * 2e3 / H
    fields(node, "端部力流", R=R, z=z, T=750 * R / z, C=R * m.hypot(750, z) / z)
    near(node["C"] ** 2, node["T"] ** 2 + R * R, "压杆合力")
    for i, row in enumerate(node["interfaces"]):
        fields(
            row,
            "节点界面 " + row["name"],
            stress=5 * row["force"] / row["width"],
            limit=(0.75 if i < 3 else 0.85) * 1.3 * 16.1,
        )
        check(row["stress"] < row["limit"], "节点压应力超限")


def lifting(q):
    c = q["c"]
    load = 26 * 1.2 * 0.528
    R = load * 19.96 / 2

    # 从左端自由体平衡求矩，保留端部悬臂。
    def moment(u):
        return R * u / 1000 - 0.5 * load * ((u + 180) / 1000) ** 2

    fields(
        c,
        "吊点及跨内内力",
        q=load,
        R=R,
        mn=moment(0),
        mp=moment(H),
        V=R - load * 0.18,
        pad=R / 60,
    )
    z = []
    pressures = []
    tension = []
    for i, u in enumerate(ends):
        for sloping in [False, True]:
            row = c["rows"][i]
            if sloping:
                row = row["real"]
            v = props(1640, sloping, i)
            fields(row, "吊装换算截面", **v)
            x, I = v["x"], v["Icr"]
            slope = moment(u) * 1e6 / I
            pressures.append(slope * x)
            z.append(h0[i] - x / 3)
            for y, sig in zip(Y[: i + 2], row["sig"]):
                near(sig, n * slope * (y - x), "吊装钢筋应力")
                tension.append(sig)
            fields(
                row,
                "施工应力",
                M=moment(u),
                sc=slope * x,
                sb=n * slope * (1446.5 - x),
                ss=n * slope * (h0[i] - x),
            )
    neg = c["neg"]
    a7 = n * m.pi * 28**2 / 2
    x = (-a7 + m.sqrt(a7**2 + 400 * 1414 * a7)) / 200
    I = 200 * x**3 / 3 + a7 * (1414 - x) ** 2
    slope = abs(moment(0)) * 1e6 / I
    fields(
        neg,
        "反弯截面",
        x=x,
        Icr=I,
        sc=slope * x,
        sb=slope * n * (1414 - x),
        deck=slope * n * (1500 - 58.2 - x),
    )
    z.append(1414 - x / 3)
    tau = (R - load * 0.18) * 5 / min(z)
    fields(
        c,
        "施工阶段",
        zmin=min(z),
        sc=max(pressures),
        sb=max(tension),
        tau=tau,
        threshold=0.55,
        trigger=H - 0.55 * 200 * min(z) / load,
        tie=av * 225 / 25000,
    )
    check(0.55 < tau < c["tie"] and tau < 2.20, "施工箍筋触发或限值判断错误")


def deflection(q):
    w = q["w"]
    b = props(2100, False, 4)
    fields(w, "全宽等厚刚度", **b)
    r = (b["Mcr"] / Ms) ** 2
    EI = b["B0"] * b["Bcr"] / (b["B0"] + r * (b["Bcr"] - b["B0"]))
    load = 8 * Ms * 1e6 / L**2
    fs = 5 * load * L**4 / (384 * EI) * 1.60
    extra = fs * (1 - G / Ms)
    fields(
        w,
        "等效刚度及变形",
        B=EI,
        r=r,
        wl=fs,
        wq=extra,
        wg=fs - extra,
        cam=fs - 0.5 * extra,
        limit=L / 600,
        threshold=L / 1600,
        adopt=round(fs - 0.5 * extra, 1),
        quarter=round(0.75 * round(fs - 0.5 * extra, 1), 1),
    )
    for row in w["table"]:
        near(row["v"], round(fs - 0.5 * extra, 1) * phi(row["u"]), "预拱放样")

    # 未开裂段积分是多项式。开裂段另有 u/phi(u) 项，可直接用对数原函数核对数值积分。
    def primitive(u):
        return (u**3 / H) * (2 / 3 - u / (4 * H))

    for mode, width in zip(w["cases"], [2100, 1640]):
        total = full = 0
        for i, u in enumerate(ends):
            lo = [0, *T][i]
            prop = props(width, True, i)
            mcr = prop["Mcr"]
            b0, bc = prop["B0"], prop["Bcr"]
            cut = min(u, max(lo, H * (1 - m.sqrt(max(0.0, 1 - mcr / Ms)))))
            coeff = Ms * 1.6e6
            filled = coeff * (primitive(u) - primitive(lo)) / bc
            uncracked = primitive(cut) - primitive(lo)
            change = H**2 * (mcr / Ms) ** 2 * m.log((L - cut) / (L - u))
            inc = filled + coeff * (1 / b0 - 1 / bc) * (change + uncracked)
            row = mode["parts"][i]
            fields(row, "分区刚度", Mcr=mcr, B0=b0, Bcr=bc, lo=lo, hi=u)
            near(row["inc"], inc, "挠度闭式积分")
            near(row["bound"], filled, "全开裂分段积分")
            total += inc
            full += filled
        fields(
            mode,
            "变刚度积分",
            width=width,
            wl=total,
            wq=total * (1 - G / Ms),
            cam=total * (1 + G / Ms) / 2,
            full=full * (1 - G / Ms),
        )


def deck_and_access(g, q):
    from bisect import bisect_left

    det = q["det"]
    # 毫米整数网格上穷举。横筋轴线和分布筋轴线均在整数网格上，故任意平移的
    # 半开米带 [t,t+1000) 等价于取左端为 ceil(t) 的米带，不重计相邻米带的边界。
    zz = [100, 290, 430, 560, 700, 850, 920]
    check(det["zs"] == zz, "N12 横向位置不符")
    fields(g, "翼板轴线", ytie=46.6, ydeck=58.2, u13=-25.1, z13=765)
    check(
        g["waist"] == list(range(190, 1231, 130))
        and g["extra"] == list(range(255, 1296, 130)),
        "腹板通长及端区腰筋坐标",
    )

    fields(g, "腰筋布置", sideArea=162 * m.pi, endshort=2800, waistCover=27)

    def fewest(points, first, last):
        return min(
            bisect_left(points, x + 1000) - bisect_left(points, x)
            for x in range(first, last - 999)
        )

    counts = (
        fewest(g["wingX"], -180, L + 180),
        fewest(sorted(zz + [-z for z in zz]), -1050, 1050),
    )
    check(counts == (9, 6), "完整米带钢筋根数不符")
    rho = 100 * (1000 / 186) * 36 * m.pi / (1000 * 113.4)
    fields(
        det["deck"],
        "翼板网和腰筋",
        count=counts[0],
        distCount=counts[1],
        area=1000 / 186 * 36 * m.pi,
        rho=rho,
        crossMin=90,
        longMin=70,
        supportMin=60.9,
        crossGap=76.1,
        longGap=60.7,
        supportGap=41.4,
        sideMax=130,
        denseMax=65,
        insideGap=(54.5 - 39.25) - (7 + 35.8) / 2,
    )
    for group, val in [
        ("N11-N11", 76.1),
        ("N3-N11", 94.4 / m.sqrt(2) - 19.5),
        ("N11-N13", m.hypot(60.9, 5.6) - 19.5),
        ("N12-N12", 60.7),
        ("N11-N12", 0),
        ("N12-N13", 0),
    ]:
        near(q["spatial"]["pairs"][group][0], val, "翼板空间距离 " + group)
    # 先按 u 方向把不能容纳试插量规的整毫米位置标出，再逐段查找可用区。
    # 与生成程序的连续区间排序、求交和取整相互独立。
    probe = q["spatial"]["probe"]
    fields(probe, "试插规格", diameter=20, allowance=2.5, width=42.5, depth=1450)
    offset = (22.75 + 70.75 / m.sqrt(2)) * m.sin(m.radians(16))
    blocked = set()
    ranges = []

    def reserve(first, last):
        ranges.append((first, last))
        blocked.update(range(m.floor(first - 12.5) + 1, m.ceil(last + 12.5)))

    for u in ties:
        reserve(u - 4 - (offset if u > H else 0), u + 4 + (offset if u <= H else 0))
    for u in g["wingX"]:
        reserve(u - 6.95, u + 6.95)
    for u in (-25.1, L + 25.1):
        reserve(u - 12.55, u + 12.55)
    slots = []
    for x in range(-130, L + 131):
        if x not in blocked:
            if x - 1 in blocked or x == -130:
                slots.append([x, x])
            else:
                slots[-1][1] = x
    axes = probe["axes"]
    check(len(axes) == len(slots) == 212, "试插通道缺漏")
    clear = 21.25 - 10
    for u, (lo, hi) in zip(axes, slots):
        check(u == int(u) and lo <= u <= hi, "试插位置占用钢筋投影")
        left = min(u - x for _, x in ranges if x < u)
        right = min(x - u for x, _ in ranges if x > u)
        check(abs(left - right) <= 1 + 1e-8, "试插量规未居中")
        clear = min(clear, left - 10, right - 10)
    max_pitch = max(v - u for u, v in pairwise(axes))
    check(
        probe["end"] == [axes[0] + 180, L + 180 - axes[-1]] == [71, 71], "端部试插位置"
    )
    fields(probe, "试插尺寸", step=max_pitch, clear=clear, minRadius=max_pitch / 1.5)
    near(clear, 4.05, "量规单侧预留")
    check(max_pitch == 113, "最大试插间距")
    return [
        ("腹板通长腰筋间距", 130, 200, "≤", "mm"),
        ("端部腰筋合成间距（上限核对）", 65, 150, "≤", "mm"),
        ("翼板横筋公称直径", 12, 10, "≥", "mm"),
        ("翼板分布筋公称直径", 8, 8, "≥", "mm"),
        ("翼板横筋间净距（加严）", 76.1, 40, "≥", "mm"),
        ("翼板横筋至支点横筋投影净距（加严）", 41.4, 40, "≥", "mm"),
        ("翼板分布筋间净距（自定控制）", 60.7, 40, "≥", "mm"),
        ("N3 上弧至 N11 净距（加严）", 94.4 / m.sqrt(2) - 19.5, 40, "≥", "mm"),
        ("翼根负弯矩侧构造配筋百分率", rho, 45 * 1.52 / 330, "≥", "%"),
        ("翼板任一米带内通长横筋", 9, 1000 / 186, "≥", "根"),
        ("翼板任一米带内纵向分布筋", 6, 5, "≥", "根"),
        ("焊缝外包计入后两片间通道", 42.5, 40, "≥", "mm"),
        ("试插量规径向预留（自定控制）", clear, 2.5, "≥", "mm"),
    ]


def numbers(data):
    g, q = data["g"], data["A"]
    check(set(data) == {"g", "A", "原始资料", "项目"}, "包内存在其他设计或缺少原题")
    info = data["项目"]
    check(
        [
            info[k]
            for k in (
                "name",
                "student",
                "department",
                "className",
                "group",
                "grade",
                "life",
                "concrete",
                "main",
                "tie",
                "env",
            )
        ]
        == [
            "万崇文",
            "202401150107",
            "交通学院",
            "道路桥梁与渡河工程 2401 班",
            2,
            "二级",
            100,
            "C35",
            "HRB400",
            "HPB300",
            "Ⅱ",
        ],
        "个人信息或指定参数已变",
    )
    fields(
        g,
        "第 2 组原始数据",
        L0=19960,
        L=L,
        H=H,
        h=1500,
        b=200,
        bi=2100,
        a=180,
        edge=80,
        root=160,
        G=G,
        P=139.25,
        Qi=963.47,
        Q=808.60,
        V0=489.25,
        Vh=131.81,
    )
    fields(
        q["p"],
        "设计取值",
        V0=489.25,
        Vh=131.81,
        gamma=1.0,
        gammaL=1.0,
        fcd=16.1,
        ftd=1.52,
        E=31500,
        fck=23.4,
        ftk=2.20,
        fcu=35,
        hf=120,
        bf=1640,
        edge=80,
        vol=10.53888,
        Md=G * 1.2 + g["P"] * 1.05 + g["Qi"] * 1.4,
        Ms=G + 0.4 * g["P"] + 0.7 * g["Q"],
        Ml=G + 0.4 * (g["P"] + g["Q"]),
    )
    check(q["p"]["grade"] == "C35" and q["p"]["name"] == "二级", "采用的材料或等级有误")
    by_name = {row["name"]: row for row in q["checks"]}
    mix = g["mix"]
    fields(
        mix,
        "试配起点",
        binder=375,
        wb=0.38,
        slag=0.25,
        wb_max=0.4,
        D=10,
        binder_min=300,
        binder_max=400,
        slag_max=0.40,
        df=70,
        cl=0.06,
        alkali=1.8,
        sulphate=3.5,
        cycle=300,
        temp=28,
        cure=14,
    )
    near(mix["cement"] + mix["slag_mass"], mix["binder"], "胶凝材料质量平衡")
    near(mix["binder"] * mix["slag"], mix["slag_mass"], "矿渣质量平衡")
    near(mix["binder"] * mix["wb"], mix["water"], "净用水平衡")
    check(
        mix["sieve"] == [[2.36, 100, 100], [4.75, 95, 100], [9.5, 0, 0], [16, 0, 0]],
        "单粒级控制筛余",
    )
    trial = {name: row for name, row in by_name.items() if name.startswith("试配")}
    check(
        len(trial) == 8 and len(by_name) == len(q["checks"]) == 100 + len(trial),
        "数值判据缺项或重名",
    )
    for name, row in by_name.items():
        v, limit = row["value"], row["limit"]
        passed = {"≥": v >= limit - 1e-9, "≤": v <= limit + 1e-9, ">": v > limit}
        check(
            m.isfinite(v) and m.isfinite(limit) and passed.get(row["op"]) and row["ok"],
            "限值判断 " + name,
        )
    par = q["spatial"]["parallel"]
    fields(
        par,
        "空间平行筛查",
        cases=152806,
        welded=30,
        lines=1226,
        families=80,
        gap=m.hypot(149 - 111.1, 22.75) - 21.9,
    )
    check(
        len(par["rows"]) == par["families"]
        and sum(x["count"] for x in par["rows"]) == par["cases"],
        "平行筋分组或数量有误",
    )
    check(
        sum(par["contacts"].values()) == 30 and par["contacts"]["N1/N2·y"] == 4,
        "贴焊段清单",
    )
    test_gaps = {
        "N1/N8·y": m.hypot(37.9, 22.75) - 21.9,
        "N2/N8·y": m.hypot(35, 22.75) - 18.2,
        "N6/N9·u": m.hypot(55.6, 30.25) - 21.4,
        "N4/N9·u": m.hypot(70.3, 30.25) - 21.4,
        "N3/N9·u": m.hypot(157.65, 30.25) - 16.05,
    }
    for item in par["rows"]:
        name = item["name"]
        near(item["center"], m.dist(item["p"], item["q"]), name + " 平行轴距")
        near(item["gap"], item["center"] - item["deduction"], name + " 净距")
        check(item["hi"] > item["lo"] and item["gap"] >= 22, name + " 重叠或净距无效")
        if name in test_gaps:
            near(item["gap"], test_gaps.pop(name), name + " 独立复测")
    check(not test_gaps, "控制平行组合缺项")
    fields(
        q["spatial"]["limits"],
        "粗集料筛选",
        loss=2,
        aggregate=10,
        maxSize=(par["gap"] - 2) / 2,
    )
    fields(
        g,
        "分段箍距",
        sv0=105,
        sv1=95,
        sv2=125,
        split=2300,
        leg=62,
        a1=53.5,
        r1=109.6,
        r2=77.5,
        xc=-1.5,
        yc=1336.9,
    )
    fields(
        q["node"],
        "端部表面网",
        pV=100 * av / (200 * 105),
        pH=100 * 36 * 9 * m.pi / (200 * 1500),
    )
    weld = q["spatial"]["weld"]
    # 纵向试拼外包 36×28，横向 22×28。按真实直线段和矩形边界独立复算控制净隙。
    # 偏钩绕一侧竖肢转 16°。尾直段上的两点用各自水平投影 p、q 参数化。
    # 同道轴距平方为 (q sinθ)²+(p-q)²+(124-p-q cosθ)²，对 p、q 分别求偏导。
    cosine, sine = m.cos(m.radians(16)), m.sin(m.radians(16))
    diff = 1 - cosine
    p = 124 * (2 + diff * cosine) / (4 - diff**2)
    v = 124 - p
    low = 22.75 * (1 + 1 / m.sqrt(2))
    end = low + 48 / m.sqrt(2)
    check(low < v < p < end, "N8 最近点须在两尾直段内")
    inside = m.hypot(v * sine, p - v, 124 - p - v * cosine) - 8
    # 74 mm 档是偏钩尾端与下一箍同侧平钩的垂足。其余档按两端都向内偏的下界核对。
    check(low < end * (1 + cosine) / 2 < end, "N8 相邻箍垂足范围")
    between = m.hypot(74 - end * sine, end * diff / m.sqrt(2)) - 8
    check(min(80 - end * sine, 125 - 2 * end * sine) - 8 > between, "N8 间隔控制段")
    near(q["spatial"]["hookGap"], inside, "N8 同道偏钩净距")
    near(q["spatial"]["pairs"]["N8-N8"][0], between, "N8 异道偏钩净距")
    leg_gap = 62 - 4 - 39.25 - 18
    cross_gap = m.hypot(430 - 420, 58.2 - 41 - 14) - od[11] / 2
    weld_gap = Y[0] - od[0] / 2 - (Y[2] - od[2] / 2) - 28
    weld_cover = 41 - 14
    sag = 342 * (1 - m.cos(m.pi / 720))
    expected_gauges = {
        "端肢短缝": (12, 69.5 - 3.5 - 39.25 - 18, 9),
        "主筋短缝": (168, leg_gap, 8),
        "下弯长缝": (16, leg_gap, 8),
        "上弯长缝": (12, leg_gap, 8),
        "横锚长缝": (4, cross_gap, 12),
    }
    check(set(weld["groups"]) == set(expected_gauges), "焊位试拼分类缺失")
    for tag, (count, gap, nearest) in expected_gauges.items():
        row = weld["groups"][tag]
        fields(row, tag, n=count, gap=gap)
        check(row["at"][3] == nearest, tag + " 控制钢筋不符")
    fields(
        weld,
        "焊位净空",
        net=leg_gap - sag,
        sag=sag,
        mutual=weld_gap,
        minCover=weld_cover,
    )
    near(
        q["spatial"]["covers"][10]["c"],
        (80 + 30 * 80 / 950 - 46.6 - od[10] / 2) / m.hypot(1, 80 / 950),
        "N11 平切尾端至斜底净厚",
    )
    for name, value, limit, op, unit in [
        ("斜截面抗剪余量（统一箍距）", min(r["vcs"] - r["V"] for r in q["s"]["checks"]), 0, "≥", "kN"),
        ("斜截面抗弯下界", q["j"]["margin"], 0, "≥", "kN·m"),
        ("焊位试拼外包至非母筋净隙下界", leg_gap - sag, 0, ">", "mm"),
        ("焊位试拼外包至混凝土表面净厚", weld_cover, 25, "≥", "mm"),
        ("不同焊位试拼外包间净距", weld_gap, 0, ">", "mm"),
        ("支点通过根数", 4, max(2, (2 * len(bars) + 4) // 5), "≥", "根"),
        ("同心端弯轴线半径差", Y[0] - Y[1], (od[0] + od[1]) / 2, "≥", "mm"),
        ("箍钩内径余量", 37.5 - max(bars), 0, ">", "mm"),
        ("两箍钩错开净距", inside, 0, "≥", "mm"),
        ("相邻箍筋偏钩净距", between, 0, ">", "mm"),
        ("同片相邻层侧缝沿梁错开量", g["seams"]["gap"], 0, "≥", "mm"),
        ("平行非贴焊直段最小净距", par["gap"], 20, "≥", "mm"),
        ("平行直段扣除 2 mm 综合损失", par["gap"] - 2, 20, "≥", "mm"),
        ("端区表面网最大纵向步距", 105, 300, "≤", "mm"),
        ("焊后中缝扣除 2 mm 综合损失", 40.5, 40, "≥", "mm"),
        ("首末试插点距端面下限", 71, 50, "≥", "mm"),
        ("首末试插点距端面上限", 71, 100, "≤", "mm"),
        *deck_and_access(g, q),
    ]:
        check(name in by_name, "核查表缺项 " + name)
        row = by_name[name]
        check(row["op"] == op and row["unit"] == unit, "核查表方向或单位 " + name)
        fields(row, name, value=value, limit=limit)
    for test in [steel, flexure, oblique, equilibrium, lifting, deflection]:
        test(g if test == steel else q)
    fields(
        q["det"],
        "翼缘",
        width=230,
        need=0.004 * 230 * (80 + 40 * 230 / 950),
        n=2,
        avail=32 * m.pi,
        wingArea=80 * m.pi,
        spacing=200,
        cross=186,
    )
    fields(
        q["det"]["deck"], "N3 上弧与 N11", arcFoot=52.8, arcGap=94.4 / m.sqrt(2) - 19.5
    )
    near(q["spatial"]["minCover"], 26.75, "几何保护层控制值")
    arc = q["spatial"]["upper"]
    # 用斜向等距坐标表示圆，再检验公法线与圆弧切向垂直。
    u, z = arc["u"], arc["z"]
    near((237 - m.sqrt(2) * u) ** 2 + (276.25 - z) ** 2, 237**2, "上弯真形")
    near(
        (146 - u) * (276.25 - z) / m.sqrt(2) + (z - 62) * (237 - m.sqrt(2) * u),
        0,
        "上弯与箍肢公法线",
        tol=1e-6,
    )
    fields(
        arc,
        "上弯最近点",
        tie=146,
        y=41 + u,
        theta=m.degrees(m.acos((276.25 - z) / 237)),
        distance=m.hypot(u - 146, z - 62),
        gap=m.hypot(u - 146, z - 62) - 16.55,
    )
    # 0.5° 线段逼近误差不超过 R[1 - cos(0.25°)]。
    near(
        arc["gap"],
        q["spatial"]["pairs"]["N3-N8"][0],
        "上弯离散距离",
        tol=237 * (1 - m.cos(m.radians(0.25))) + 1e-7,
    )
    print(
        "独立复算通过。核对组合、分段抗弯、剪压端取角、弯弧平衡、施工应力、裂缝、挠度及钢筋数量。"
    )
    print(len(q["checks"]), "项数值判据满足，材料、等级与截面和第 2 组一致。")


def required(content, terms, tag):
    text = "".join(content.split())
    for term in terms:
        check("".join(str(term).split()) in text, f"{tag} 缺少 {term}")
    for item in (
        "S-01B",
        "S-01A",
        "规范调整方案",
        "短期效应组合",
        "长期效应组合",
        "两案",
        "两方案共用",
        "\ufffd",
    ):
        check(
            item not in text.replace("S-01A3", "S-01"),
            f"{tag} 有旧方案文字或异常字符 {item}",
        )
    return text


def paper_geometry(page):
    """从输出矢量几何量取毫米数，不读取制图程序的坐标常量。"""
    segments, paths, points, boxes = [], {}, [], []
    for obj in page.get_drawings():
        items = obj["items"]

        def pt(p):
            return (p.x * 25.4 / 72, p.y * 25.4 / 72)

        if len(items) == 1 and items[0][0] == "l":
            segments.append((*pt(items[0][1]), *pt(items[0][2])))
        elif len(items) > 5 and all(i[0] == "l" for i in items):
            check(len(items) not in paths, "重复的曲线或抗力折线")
            paths[len(items)] = [pt(items[0][1]), *[pt(i[2]) for i in items]]
        elif items[0][0] == "re" and obj["width"]:
            boxes.append(tuple(a * 25.4 / 72 for a in items[0][1]))
        elif len(items) == 4 and items[0][0] == "c":
            rect = obj["rect"]
            points.append(pt((rect.tl + rect.br) / 2))
    return segments, paths, points, boxes


def has_point(points, target, label):
    check(
        any(m.dist(p, target) < 0.0006 for p in points), f"{label} 缺少或移位 {target}"
    )


def grid(page, data, *, cm_only=False):
    segments, chains, points, boxes = paper_geometry(page)
    rounded = {tuple(round(a, 3) for a in v) for v in segments}
    step = 10 if cm_only else 1
    # 深浅与线宽须同时突出整厘米线，保证单色印刷时也容易数格。
    styles = defaultdict(set)
    for stroke in page.get_drawings():
        x, y, u, v = (round(n * 25.4 / 72, 3) for n in stroke["rect"])
        if x == u and (y, v) == (0, 350):
            pos = x
        elif y == v and (x, u) == (0, 500):
            pos = y
        else:
            continue
        unit = next(n for n in (50, 10, 5, 1) if pos % n == 0)
        styles[unit].add((stroke["width"], sum(stroke["color"])))
    for fine, coarse in [(10, 50)] if cm_only else pairwise((1, 5, 10, 50)):
        check(len(styles[fine]) == len(styles[coarse]) == 1, "米格分级不一致")
        w1, light1 = next(iter(styles[fine]))
        w2, light2 = next(iter(styles[coarse]))
        check(w1 < w2 and light1 > light2, "厘米线须比细分网格更深、更粗")
    for k in range(501):
        check(((k, 0, k, 350) in rounded) == (k % step == 0), f"米格竖线错误 {k}")
    for k in range(351):
        check(((0, k, 500, k) in rounded) == (k % step == 0), f"米格横线错误 {k}")
    for k in range(50, 500, 50):
        value = page.get_textbox(tuple(v * 72 / 25.4 for v in (k - 4, 1, k + 4, 7)))
        check(value.strip() == str(k // 10), f"米格边尺应标厘米 {k // 10}")
    if data is None:
        check(
            not chains and len(segments) == len(page.get_drawings()),
            "空白米格纸应只有网格与边尺",
        )
        return
    has_point(segments, (380, 330, 480, 330), "米格图横向 10 cm 校尺")
    has_point(segments, (490, 100, 490, 200), "米格图纵向 10 cm 校尺")
    if cm_only:
        check(not chains, "厘米底稿须留空供手绘连线")
        check_dots(page, data, segments, points, boxes)
        return
    has_point(segments, (30, 110, 422, 110), "半跨尺寸线")
    for lo, hi in pairwise([0, *B, H]):
        has_point(segments, (30 + lo / 25, 100, 30 + hi / 25, 100), "折点尺寸线")
    has_point(segments, (30, 120, 428, 120), "米格图弯矩零线")
    has_point(segments, (226, 117.4, 226, 128), "米格图四分点刻线")
    has_point(boxes, (22.8, 30, 422, 90), "米格图上部半梁")
    has_point(segments, (22.8, 60, 422, 60), "米格图上部梁轴")
    bottom = sorted(
        (y, w)
        for _, w, (x, y), (u, v) in papercheck.pdf_segments(page)
        if abs(u - 422) < 0.001 and x < 200 and 81 < y < 89 and abs(y - v) < 0.001
    )
    for (y, _), depth in zip(bottom, reversed(Y), strict=True):
        near(y, 30 + depth / 25, "六排底筋标高", tol=0.0005)
    for (a, wa), (b, wb) in pairwise(bottom):
        check(b - a - (wa + wb) / 2 >= 0.7, "米格图底筋墨边净距不足 0.7 mm")

    def point(p, u, moment):
        near(p[0], 30 + u / 25, "米格图横坐标", tol=0.0005)
        near(p[1], 120 + moment / 20, "米格图弯矩坐标", tol=0.0005)

    check(set(chains) == {10, 980}, "没有找到矢量包络及抗力图")
    for i, p in enumerate(chains[980]):
        point(p, i * 10, M * phi(i * 10))
    for x in [*range(0, 392, 40), 196, 392]:
        has_point(points, (30 + x, 120 + M * phi(25 * x) / 20), "包络落点")
    mus = [s["Mu"] for s in data["A"]["f"]["sec"]]
    nodes = [(0, 0), (0, mus[0])]
    squares = [
        ((x + u) / 2, (y + v) / 2)
        for x, y, u, v in boxes
        if abs(x - u) < 2 and abs(y - v) < 2
    ]
    for i in range(4):
        nodes.extend([(C[i], mus[i]), (B[i], mus[i + 1])])
        c, b, t = [30 + u / 25 for u in (C[i], B[i], T[i])]
        y1, y2 = [120 + mu / 20 for mu in mus[i : i + 2]]
        by = 30 + Y[i + 2] / 25
        has_point(points, (c, 60), "钢筋梁轴交点")
        has_point(points, (c, y1), "抵抗折线 C")
        has_point(squares, (b, by), "理论下折点")
        has_point(squares, (b, y2), "抵抗折线 B")
        has_point(segments, (c, 60, c, y1), "上、下图 C 投影")
        has_point(segments, (b, by, b, y2), "上、下图 B 投影")
        has_point(segments, (t, by - 1.65, t, by + 0.22), "上图下切点 T")
        has_point(segments, (c, y1, t, y1), "水平段抗力下界")
        has_point(segments, (t, y1, t, y2), "切点换级")
        has_point(segments, (t, y1, 431, y1), "水平抗力延长线")
        if mus[i] < M:
            x = 392 * (1 - m.sqrt(1 - mus[i] / M))
            has_point(points, (30 + x, y1), "抗力延长线与包络交点")
            required(page.get_text(), [f"{'abc'[i]}{25 * x:.2f}"], "抗力交点里程")
    last = 120 + mus[-1] / 20
    has_point(segments, (422, last, 431, last), "最末档抗力延长线")
    nodes.append((H, mus[-1]))
    for p, (u, val) in zip(chains[10], nodes, strict=True):
        point(p, u, val)


def line_reading(h, *, horizontal=False):
    """按最近厘米线计算微调方向。向上为负，向下为正，单位仍为毫米。"""
    base = m.floor((h + 5) / 10)
    tenths = round(10 * h) - 100 * base
    if not tenths:
        return str(base)
    arrow = ("←" if tenths < 0 else "→") if horizontal else ("↑" if tenths < 0 else "↓")
    return f"{base}{arrow}{abs(tenths) / 10:g}"


def check_dots(page, data, segments, points, boxes):
    """直接回读厘米底稿的纸面坐标，含弯弧圆心及切点。"""
    for y in (30, 60, 90, 120):
        has_point(segments, (30 if y == 120 else 22.8, y, 422, y), "底稿基线")
    for x in (30, 226, 422):
        has_point(segments, (x, 24, x, 300), "底稿控制截面")
    for x in [*range(0, 392, 20), 196, 392]:
        h = M * phi(25 * x) / 20
        has_point(points, (30 + x, 120 + h), "底稿包络点")
    for depth in (*Y, 86):
        y = 30 + depth / 25
        has_point(segments, (419, y, 422, y), "底稿跨中钢筋排位")
    heights = [120 + r["Mu"] / 20 for r in data["A"]["f"]["sec"]]
    for y in heights:
        has_point(segments, (30, y, 422, y), "底稿抗力标高")
        rect = tuple(n * 72 / 25.4 for n in (463, y - 3, 483, y + 3))
        check(
            "".join(page.get_textbox(rect).split()) == line_reading(y - 120),
            "底稿抗力厘米线",
        )
        if y - 120 < M / 20:
            x = 392 * (1 - m.sqrt(1 - 20 * (y - 120) / M))
            has_point(points, (30 + x, y), "底稿包络与抗力交点")
    squares = [((a + c) / 2, (b + d) / 2) for a, b, c, d in boxes]
    has_point(points, (30 - 1.5 / 25, 30 + (Y[1] - 77.5) / 25), "底稿 N1、N2 圆心")
    for i in range(4):
        u, c, b, t = (30 + v[i] / 25 for v in (U, C, B, T))
        ty, by = 30 + yt[i] / 25, 30 + Y[i + 2] / 25
        r, cut = radius[i] / 25, trim[i] / 25
        lo, hi = heights[i : i + 2]
        label = page.get_textbox(tuple(v * 72 / 25.4 for v in (c - 29, 61.5, c, 67.5)))
        check(
            "".join(label.split())
            == f"C{i + 3}" + line_reading(c - 30, horizontal=True),
            "底稿 C 点横向厘米线",
        )
        has_point(segments, (u - 1, ty, u + 1, ty), "底稿上折点 U")
        for y in (60, lo):
            has_point(points, (c, y), "底稿 C")
        for y in (by, hi):
            has_point(squares, (b, y), "底稿 B")
        has_point(segments, (t, by - 1.65, t, by + 0.22), "底稿下切点 T")
        has_point(segments, (t, lo - 1.1, t, lo + 1.1), "底稿阶梯 T")
        has_point(points, (t, hi), "底稿下界换级终点")
        has_point(points, (t, by - r), "底稿下弧圆心")
        delta = cut / m.sqrt(2)
        has_point(points, (b - delta, by - delta), "底稿下弧斜切点")
        if i:
            has_point(points, (u - cut, ty + r), "底稿上弧圆心")
            has_point(points, (u - cut, ty), "底稿上弧平切点")
            has_point(points, (u + delta, ty + delta), "底稿上弧斜切点")


def check_tile(page, index, source):
    """核对所嵌四开原图、A4 裁窗及平移量，保证相邻页搭接 30 和 20 mm。"""
    name = ("左上", "右上", "左下", "右下")[index]
    required(
        page.get_text(), [f"{index + 1}/4{name}", "26.5×18.5cm", "100%"], "底稿拼印"
    )
    forms = page.get_xobjects()
    (wrapper,) = [v for v in forms if v[2] == 0]
    (original,) = [v for v in forms if v[2] == wrapper[0]]
    check(page.parent.xref_stream(original[0]) == source, "拼印底稿与四开底稿不一致")
    frame = tuple(v * 25.4 / 72 for v in wrapper[3])
    check(m.dist(frame, (16, 12.5, 281, 197.5)) < 0.001, "拼印裁窗移位")
    dx, dy = 16 - 235 * (index % 2), 12.5 - 165 * (index // 2)
    segments, *_ = paper_geometry(page)
    has_point(segments, (dx, dy, dx + 500, dy), "拼印横向定位")
    has_point(segments, (dx, dy, dx, dy + 350), "拼印纵向定位")
    has_point(segments, (175, 203, 275, 203), "拼印横向校尺")
    has_point(segments, (288, 55, 288, 155), "拼印纵向校尺")
    for x, a in ((16, -1), (281, 1)):
        for y, b in ((12.5, -1), (197.5, 1)):
            has_point(segments, (x + a, y, x + 5 * a, y), "横裁标")
            has_point(segments, (x, y + b, x, y + 5 * b), "纵裁标")


def check_plot(page, data):
    # 定位表用局部坐标。分别从支座、梁顶和零线量起，读数不能混入页边距。
    scale = 72 / 25.4

    def cells(x, y, widths, height, line, expected):
        y0 = y + line * height
        for width, value in zip(widths, expected, strict=True):
            rect = tuple(n * scale for n in (x, y0, x + width, y0 + height))
            cell = "".join(page.get_textbox(rect).split())
            check(
                cell == value, f"手绘表 ({x:.1f}, {y0:.1f}) 应为 {value}，得到 {cell}"
            )
            x += width

    def cm(v):
        return f"{round(v / 10, 2):g}"

    main = [*range(0, 9800, 1000), 9800]
    extra = sorted([*range(500, 9800, 1000), 4900])
    for col, block in enumerate((main, extra)):
        for i, u in enumerate(block, 1):
            demand = M * phi(u)
            cells(
                12 + 95 * col,
                118.7,
                [13, 17, 23, 16, 22],
                5.67,
                i,
                [
                    f"{u / 250:g}",
                    f"{demand / 200:.3f}",
                    line_reading(demand / 20),
                    str(u),
                    f"{demand:.2f}",
                ],
            )
    for i in range(4):
        xy = [U[i], yt[i], C[i], B[i], T[i], Y[i + 2], radius[i]]
        cells(
            12,
            64.4,
            [16, 22, 22, 23, 23, 23, 32, 25],
            6.1,
            i + 1,
            [f"N{i + 3}", *[cm(v / 25) for v in xy]],
        )
    for i, row in enumerate(data["A"]["f"]["sec"]):
        mu = row["Mu"]
        full = 392 * (1 - m.sqrt(1 - mu / M)) if mu <= M else None
        lo = 0 if i == 0 else B[i - 1] / 25
        hi = C[i] / 25 if i < 4 else 392
        tag = ["支座→C3", "B3→C4", "B4→C5", "B5→C6", "B6→跨中"][i]
        cells(
            12,
            206,
            [20, 21, 17, 24, 26, 16, 16, 23, 23],
            6.35,
            i + 1,
            [
                f"N1～N{i + 2}",
                f"{mu:.2f}",
                f"{mu / 200:.3f}",
                line_reading(mu / 20),
                tag,
                cm(lo),
                cm(hi),
                chr(97 + i) + cm(full) if full else "—",
                f"{25 * full:.2f}" if full else "—",
            ],
        )
    chain = "+".join(f"{b - a:.2f}" for a, b in pairwise([0, *B, H]))
    # 右侧文字说明对应的 N3 小图与正式图同尺度，可直接拿尺核比。
    segments, _, points, boxes = paper_geometry(page)
    lo, hi = (row["Mu"] for row in data["A"]["f"]["sec"][:2])
    level = 257.5 + (hi - lo) / 20
    has_point(points, (17 + C[0] / 25, 257.5), "定位表示例 C3")
    has_point(
        [((x + u) / 2, (y + v) / 2) for x, y, u, v in boxes],
        (17 + B[0] / 25, level),
        "定位表示例 B3",
    )
    tx = 17 + T[0] / 25
    has_point(segments, (tx, 257.5, tx, level), "定位表示例 T3")
    required(
        page.get_text(),
        [f"{chain}=9800", "四分点x=19.6，h≈10.7", "跨中x=39.2，h≈14.27", "实际弯矩"],
        "手绘自检",
    )


def check_curve(strokes, a, b):
    """按纸上弦长、弦向反变换。两端只用于定位，禁止放缩，逐点与原抛物线相比。"""
    x0, y0 = strokes[0]
    x1, y1 = strokes[-1]
    near(y1, y0, "曲线板弦线应水平", tol=0.0004)

    def h(x):
        return M / 20 * (1 - ((392 - x) / 392) ** 2)

    dx, dy = b - a, h(b) - h(a)
    length = m.hypot(dx, dy)
    near(x1 - x0, length, "曲线板旋转后须保持弦长", tol=0.0004)
    check(len(strokes) == (b - a) * 4 + 1, "曲线板采样点缺漏")
    restored = {}
    for j, (x, y) in enumerate(strokes):
        u, v = x - x0, y - y0
        target = a + j / 4
        actual = (a + (u * dx - v * dy) / length, h(a) + (u * dy + v * dx) / length)
        check(
            m.dist(actual, (target, h(target))) < 0.0005,
            "曲线板与弯矩包络不吻合，x = " + str(target),
        )
        restored[target] = actual
    return restored


def check_rulers(page, data):
    segments, paths, _, boxes = paper_geometry(page)
    has_point(segments, (178, 12, 278, 12), "横向校尺")
    has_point(segments, (285, 49, 285, 149), "纵向校尺")
    for i in range(11):
        length = 2.9 if i % 5 == 0 else 1.5
        x, y = 178 + i * 10, 49 + i * 10
        has_point(segments, (x, 12, x, 12 - length), "横向校尺分度")
        has_point(segments, (285, y, 285 - length, y), "纵向校尺分度")
    for border in [(11, 28, 276, 63), (11, 69, 207, 103), (210, 69, 276, 103)]:
        has_point(boxes, border, "直尺裁边")

    # 只检查接触裁边的正交刻口，文字的错开量不影响量尺的真实刻度。
    def notch(x, y, delta):
        has_point(segments, (x, y, x, y + delta), "纸尺刻口")

    mus = [item["Mu"] for item in data["A"]["f"]["sec"]]
    for u in [*U, 4900, *[H * (1 - m.sqrt(1 - mu / M)) for mu in mus[:3]]]:
        notch(24 + u / 25, 28, 1.7)
    for u in [0, 4900, *B, *C, *T]:
        notch(24 + u / 25, 63, -1.7)
    for moment in [0, *mus, M, 0.75 * M]:
        notch(21 + moment / 20, 69, 1.7)
    for u in [*range(0, 9800, 1000), 9800]:
        notch(21 + M * phi(u) / 20, 103, -1.7)
    for h in [0, 86, 750, 1500]:
        notch(213.5 + h / 25, 69, 1.7)
    notch(213.5, 103, -1.7)
    for h in Y:
        notch(213.5 + h / 25, 103, -1.5)
    check(set(paths) == {880, 848}, "两块抛物线靠尺缺漏")
    halves = []
    for start, end, marks in [
        (0, 220, [0, 40, 80, 120, 160, 180, 196, 220]),
        (180, 392, [180, 196, 220, 240, 280, 320, 360, 392]),
    ]:
        chain = paths[(end - start) * 4]
        halves.append(check_curve(chain, start, end))
        for x in marks:
            notch(*chain[(x - start) * 4], 1.7)
    overlap = set(halves[0]) & set(halves[1])
    check(
        len(overlap) == 161
        and all(m.dist(halves[0][x], halves[1][x]) < 0.0006 for x in overlap),
        "曲线板相接处错位",
    )


def check_steps(folder, data):
    """分步图须能离线使用。按纸面读数独立还原坐标，逐排核对钢筋路径。"""
    html = (folder / STEPS).read_text(encoding="utf-8")
    tpl = (folder / ROOT.name / "分步画法.html.in").read_text(encoding="utf-8")
    raw = html.partition('<script id="data" type="application/json">')[2].partition(
        "</script>"
    )[0]
    check(raw and html == tpl.replace("__M01_DATA__", raw), "分步图模板与文件不同步")
    model = json.loads(raw)
    near(model["peak"], M, "分步图跨中弯矩")
    main = {*range(0, 392, 40), 392}
    xs = sorted(main | {*range(20, 392, 40), 196})
    for x, row in zip(xs, model["points"], strict=True):
        fields(row, "分步图包络", x=x, h=M * phi(25 * x) / 20)
        check(
            isinstance(row.get("line"), int) and abs(row.get("offset", m.inf)) <= 5,
            "分步图就近厘米线",
        )
        near(10 * row["line"] + row["offset"], row["h"], "分步图微调量", tol=0.05)
        check(row["main"] is (x in main), "分步图主点与加密点混淆")
    for row, section in zip(model["levels"], data["A"]["f"]["sec"], strict=True):
        mu = section["Mu"]
        fields(row, "分步图水平抗力", mu=mu, h=mu / 20)
        if mu < M:
            near(row["cross"], 392 * (1 - m.sqrt(1 - mu / M)), "分步图交点横距")
        else:
            check(row["cross"] is None, "分步图多余交点")
    check(len(model["bars"]) == 7 and len(model["bends"]) == 4, "分步图钢筋数量")
    for i, depth in enumerate((*Y, 86)):
        bar = model["bars"][i]
        check(
            bar.endswith(f"L392.000000 {depth / 25 - 90:.6f}"),
            f"分步图 N{i + 1} 跨中纵坐标",
        )
    for i, row in enumerate(model["bends"]):
        fields(
            row,
            f"分步图 N{i + 3} 折点",
            U=U[i] / 25,
            C=C[i] / 25,
            B=B[i] / 25,
            T=T[i] / 25,
            yt=yt[i] / 25,
            y=Y[i + 2] / 25,
        )
        r = radius[i] / 25
        tangent = f"A{r:.6f} {r:.6f} 0 0 0 {T[i] / 25:.6f} {Y[i + 2] / 25 - 90:.6f}"
        check(tangent in model["bars"][i + 2], f"分步图 N{i + 3} 下弧切点")


def drawing_cells(data, first, read):
    """同一套独立表格坐标，分别读回 PDF 单元格和 DXF 的 TEXT 实体。"""

    def cells(x, y, widths, height, line, expected):
        y += line * height
        for width, value in zip(widths, expected, strict=True):
            cell = "".join(read(x, y, x + width, y + height).split())
            check(
                cell == "".join(str(value).split()),
                f"图纸 ({x:.1f}, {y:.1f}) 应为 {value}，得到 {cell}",
            )
            x += width

    project = data["项目"]
    title = "主梁配筋图" if first else "梁端及骨架放样详图"
    required(
        read(3, 212, 38, 286),
        ["借（通）用件登记", "描图", "描校", "旧底图总号", "签字", "日期"],
        "左侧登记栏",
    )
    cells(
        256.6,
        262,
        [6.6, 6.6, 15.6, 12.9, 10.5],
        4.2,
        0,
        ["标记", "处数", "更改文件号", "签字", "日期"],
    )
    required(
        read(256.6, 266.2, 295.6, 286),
        ["设计", "校对", "审核", "工艺", "标准化", "批准", "日期"],
        "签字栏",
    )
    required(
        read(308.8, 248.2, 362.8, 266.2),
        [project[k] for k in ("school", "department", "className", "name", "student")],
        "院系与姓名",
    )
    required(
        read(362.8, 248.2, 409, 261.1),
        [project["course"], "钢筋混凝土简支 T 梁"],
        "课程与题名",
    )
    required(
        read(362.8, 261.1, 409, 274),
        [title, "第2组原题", "C35", "HRB400", "HPB300"],
        "图名与材料",
    )
    cells(362.8, 274, [46.2], 12, 0, ["S-01" if first else "S-02"])
    cells(308.8, 266.2, [27.3, 13.2, 13.5], 5.1, 0, ["图样标记", "重量", "比例"])
    cells(295.6, 280.9, [13.2], 5.1, 0, [project["date"]])
    cells(349.3, 271.3, [13.5], 9.6, 0, ["见各图"])
    cells(
        308.8,
        280.9,
        [9, 9.3, 9, 9, 8.7, 9],
        5.1,
        0,
        ["共", "2", "张", "第", "1" if first else "2", "张"],
    )
    for zone in (
        (38, 11, 126, 24.5),
        (256.6, 248.2, 308.8, 262),
        (269.8, 266.2, 282.7, 286),
        (295.6, 266.2, 308.8, 280.9),
        (308.8, 271.3, 349.3, 280.9),
    ):
        check(not read(*zone).strip(), f"图纸预留格 {zone} 应为空白")
    if first:
        required(read(180, 162, 235, 167), ["N3～N6斜直段与水平线成45°"], "S-01 弯起角度")
        required(
            read(56, 271, 120, 276),
            ["N1、N2端竖肢相互侧焊", "端头与N7绑扎定位"],
            "S-01 梁端定位",
        )
        steel = data["g"]["steel"]
        for i, r in enumerate(steel["rows"]):
            cells(
                254,
                135,
                [11, 22, 19, 11, 10, 20, 20, 20, 19],
                5,
                i,
                [
                    "N" + str(i + 1),
                    r["name"],
                    r["mat"],
                    r["d"],
                    r["num"],
                    f"{r['length'] / 1000:.4f}",
                    f"{r['lm']:.3f}",
                    f"{r['unit']:.4f}",
                    f"{r['kg']:.2f}",
                ],
            )
        cells(
            254,
            200,
            [26, 23, 24, 22, 32, 25],
            6.3,
            0,
            [
                "HRB400/kg",
                f"{steel['by']['HRB400']:.2f}",
                "HPB300/kg",
                f"{steel['by']['HPB300']:.2f}",
                "钢筋合计/kg",
                f"{steel['total']:.2f}",
            ],
        )
        return
    required(read(164, 118, 265, 123), ["横直段与N13双面贴焊", "弧段不得施焊"], "S-02 横锚")
    required(read(91, 177, 141, 183), ["端头y=101.8，与N7绑扎定位"], "S-02 端头")
    required(
        read(289, 101, 405, 129),
        ["单钩偏转16°使两钩尾错开", "N9、N10绑在箍肢外侧", "避开N4～N6斜段"],
        "S-02 箍肢与腰筋",
    )
    for i in range(4):
        a = U[i] - trim[i]
        start = U[i] + (radius[i] if i == 0 else trim[i]) / m.sqrt(2)
        stop = B[i] - trim[i] / m.sqrt(2)
        tail = "|z|=276.25～756.25" if i == 0 else f"u={a - 680:.2f}～{a:.2f}"
        cells(
            164,
            144,
            [15, 16, 19, 24, 23, 25, 25, 23, 44, 27],
            6.7,
            1 + i,
            [
                "N" + str(i + 3),
                radius[i],
                *[f"{v:.2f}" for v in (U[i], C[i], B[i], start, stop, T[i])],
                tail,
                f"{L - 2 * T[i]:.2f}",
            ],
        )
        bottom = 5 * max(bars[i + 1 : i + 3])
        top = bars[i + 2] * 5
        cells(
            164,
            196,
            [21, 30, 30, 21],
            6.3,
            i + 1,
            [
                f"N{i + 3}/N{i + 2}",
                f"{T[i]:.1f}～{T[i] + bottom:.1f}",
                "N13见俯视" if i == 0 else f"{a - top:.1f}～{a:.1f}",
                f"{bottom}/{top}",
            ],
        )
    groups = data["A"]["spatial"]["weld"]["groups"]
    for i, (tag, dims, pairs) in enumerate(
        [
            ("端肢短缝", "36×28(z,u)", ["端肢短缝"]),
            ("纵向短缝", "36×28(z,y)", ["主筋短缝"]),
            ("纵向长缝", "36×28(z,y)", ["下弯长缝", "上弯长缝"]),
            ("N3/N13", "22×28(u,y)", ["横锚长缝"]),
        ]
    ):
        closest = min((groups[k] for k in pairs), key=lambda v: v["gap"])
        cells(
            42,
            260,
            [27, 27, 23, 31],
            4.7,
            1 + i,
            [
                tag,
                dims,
                sum(groups[k]["n"] for k in pairs),
                f"N{closest['at'][3]} {closest['gap']:.2f}",
            ],
        )


def projection_geometry(outlines, g, scale):
    """从实际轮廓反求基准。坐标向下，模型为整梁，纸面为半梁，均用毫米。"""
    length = g["L0"] / (1 if scale == 1 else 2) / scale
    width, height = g["bi"] / scale, g["h"] / scale
    web, edge, root = g["b"] / scale, g["edge"] / scale, g["root"] / scale

    def same(a, b):
        return abs(a - b) < 0.001

    def shape(points, expected, name):
        check(
            len(points) == len(expected)
            and all(any(m.dist(p, q) < 0.001 for p in points) for q in expected),
            name + " 的轮廓、位置或比例不符",
        )

    beams, cuts = [], []
    for pts in outlines:
        xs, ys = zip(*pts)
        w = max(xs) - min(xs)
        if len(pts) == 4 and same(w, length):
            beams.append((min(ys), min(xs), pts))
        if len(pts) == 8 and same(w, width):
            cuts.append((min(xs), pts))
    check(len(beams) == 2 and len(cuts) == 3, "须有纵剖面、俯视图和三个同尺度横断面")
    (y, x, front), (p, _, plan) = sorted(beams, key=lambda v: v[0])
    right, bottom = x + length, y + height
    check(p > bottom, "俯视图应在纵剖面下方")
    shape(front, [(a, b) for a in (x, right) for b in (y, bottom)], "纵剖面")
    shape(plan, [(a, b) for a in (x, right) for b in (p, p + width)], "俯视图长对正")
    last = right
    for i, (left, pts) in enumerate(sorted(cuts, key=lambda v: v[0]), 1):
        check(left > last, "横断面应在纵剖面右侧依次排开")
        last = left + width
        center = left + width / 2
        expected = []
        for sign in (-1, 1):
            a, b = center + sign * width / 2, center + sign * web / 2
            expected.extend([(a, y), (a, y + edge), (b, y + root), (b, bottom)])
        shape(pts, expected, f"{i}-{i} 横断面高平齐、宽相等")
    return x, y, p


def sheet_projections(lines, data):
    """在成品上检查外轮廓、上下剖切线和翼板网。同一检查适用于 PDF 和 CAD。"""

    def edge_key(a, b):
        return tuple(sorted(tuple(round(q, 3) for q in pt) for pt in (a, b)))

    g = data["g"]
    groups = defaultdict(set)
    steel = set()
    for tag, w, a, b in lines:
        if abs(w - 0.13) < 0.001:
            groups[tag].update((a, b))
        elif abs(w - 0.35) < 0.001:
            steel.add(edge_key(a, b))
    scale = 50
    left, top, plan = projection_geometry(groups.values(), g, scale)

    def has(a, b, label):
        edge = edge_key(a, b)
        check(edge in steel, f"{label} 缺漏或错位 {edge}")

    def x(u):
        return left + (u + g["a"]) / scale

    # 大样从下向上为 N1～N6。按下弯切点与跨中两端回读完整水平段。
    runs = sorted(
        (
            (y, x0)
            for (x0, y), (x1, y1) in steel
            if y > plan + g["bi"] / scale
            and y == y1
            and x1 == round(x(H), 3)
            and x1 - x0 > H / (2 * scale)
        ),
        reverse=True,
    )
    check(len(runs) == 6, "六排受力钢筋大样应与纵剖面跨中长对正")
    for i, ((_, start), u) in enumerate(zip(runs, [-1.5, -1.5, *T], strict=True), 1):
        near(start, x(u), f"N{i} 大样的水平段起点", tol=0.001)

    for i, u in enumerate((0, H / 2, H), 1):
        for y, depth in ((top, g["h"]), (plan, g["bi"])):
            bottom = y + depth / scale
            has((x(u), y - 4.4), (x(u), y - 0.8), f"断面 {i} 上剖切线")
            has((x(u), bottom + 0.8), (x(u), bottom + 4.4), f"断面 {i} 下剖切线")
    for u in g["wingX"]:
        if u <= H:
            has(
                (x(u), plan + 30 / scale),
                (x(u), plan + (g["bi"] - 30) / scale),
                "N11 横筋",
            )
    for z in data["A"]["det"]["zs"]:
        for sign in (-1, 1):
            y = plan + (g["bi"] / 2 - sign * z) / scale
            has((left + 30 / scale, y), (x(H), y), "N12 纵筋")


def model_projections(model, data):
    """用 1:1 混凝土轮廓与三维轴线独立核对模型里的二维投影。"""
    outlines = [
        [(u, -v) for u, v in ent.get_points("xy")]
        for ent in model.query('LWPOLYLINE[layer=="S-CONC"]')
        if ent.closed
    ]
    g = data["g"]
    left, top, plan = projection_geometry(outlines, g, 1)
    near(left, -g["a"], "立面梁端")
    near(top, -g["h"], "立面梁顶")
    center = -plan - g["bi"] / 2
    for y in (g["h"] / 2, center):
        stations = sorted(
            e.dxf.start.x
            for e in model.query('LINE[layer=="S-AXIS"]')
            if e.dxf.start.x == e.dxf.end.x
            and min(e.dxf.start.y, e.dxf.end.y) < y < max(e.dxf.start.y, e.dxf.end.y)
        )
        check(stations == [j * L / 4 for j in range(5)], "立面、俯视图分点未对正")

    # 用空间放样反投影，避免仅核对图框却漏掉内部钢筋移位。
    def key(points):
        return tuple((round(u, 5), round(z, 5)) for u, z in points)

    actual = Counter()
    for e in model.query('LINE[layer=="S-MESH" | layer=="S-DIAG"]'):
        if abs(e.dxf.start.y - center) <= g["bi"] / 2:
            actual[key((p.x, p.y - center) for p in (e.dxf.start, e.dxf.end))] += 1
    for e in model.query('LWPOLYLINE[layer=="S-PLAN-N3"]'):
        actual[key((u, z - center) for u, z in e.get_points("xy"))] += 1
    expected = Counter(
        key((p.x, p.y - 5600) for p in e.points())
        for e in model.query("POLYLINE")
        if e.dxf.layer in {"3D-N03", "3D-N11", "3D-N12", "3D-N13"}
    )
    check(actual == expected, "俯视图 N3、N11～N13 与三维放样不一致")


# 纸面毫米，从左上角起算。独立核对印刷尺寸，图线不得进入预留格和标题栏。
SHEET_FRAMES = ((3, 3, 417, 294, 0.13), (38, 11, 409, 286, 0.7))


def form_rules(lines):
    """按成品尺寸核对底纸。线段次序和绘制方向不影响结果。"""
    rows = (
        (38, 126, [24.5]),
        (3, 38, [212, 218, 224, 231.5, 237.5, 244.5, 251, 258, 264, 271.5, 278, 286]),
        (256.6, 409, [248.2]),
        (256.6, 308.8, [251.65, 255.1, 258.55, 262, 276.1]),
        (256.6, 362.8, [266.2, 271.3, 280.9]),
        (362.8, 409, [261.1, 274]),
    )
    columns = (
        (11, 24.5, [126]),
        (248.2, 286, [256.6, 308.8, 362.8]),
        (248.2, 266.2, [263.2, 269.8, 285.4, 298.3]),
        (266.2, 286, [269.8, 282.7, 295.6, 336.1]),
        (266.2, 280.9, [349.3]),
        (271.3, 280.9, [315.55, 322.3, 329.2]),
    )
    expected = {(x, y, u, y) for x, u, ys in rows for y in ys}
    expected.update((x, y, x, v) for y, v, xs in columns for x in xs)
    check(
        len(lines) == len(expected) and set(lines) == expected,
        "样纸登记栏、预留栏或标题栏线格不符",
    )


def content_bounds(x, y, u, v):
    check(38 <= x <= u <= 409 and 11 <= y <= v <= 286, "图元超出内框")
    check(x >= 126 or y >= 24.5, "占用左上留空栏")
    check(u <= 256.6 or v <= 248.2, "图元占用右下标题栏")


def drawing_page(page, data, first):
    ratio = 25.4 / 72
    paths = page.get_drawings()

    def coords(path):
        return tuple(round(v * ratio, 3) for v in path["rect"])

    for path, (x, y, u, v, w) in zip(paths[:2], SHEET_FRAMES, strict=True):
        check(
            path["items"][0][0] == "re" and coords(path) == (x, y, u, v),
            "内外图框尺寸不符",
        )
        near(path["width"] * ratio, w, "图框线宽", tol=0.001)
    form_rules([coords(p) for p in paths[2:42]])
    for path in paths[2:42]:
        near(path["width"] * ratio, 0.13, "底纸线格线宽", tol=0.001)
    check(
        {round(v["width"] * ratio, 3) for v in paths if v["width"]}
        == {0.13, 0.35, 0.7},
        "线宽分组错误",
    )
    lines = set()
    for geometry in paths[42:]:
        x0, y0, x1, y1 = coords(geometry)
        content_bounds(x0, y0, x1, y1)
        if geometry["width"] and y0 == y1:
            lines.add((x0, x1, y0, round(geometry["width"] * ratio, 3)))
    pairs = sum(
        1
        for a, b, y, w in lines
        if w == 0.35 and (a, b, round(y + 1.65, 3), 0.13) in lines
    )
    check(pairs == (13 if first else 9), "视图标题双下划线不符")
    # 取带实际横向缩放的字框，避免将长体字最后一字当成全宽字体。
    spans = (
        r
        for b in page.get_text("dict")["blocks"]
        for ln in b.get("lines", ())
        for r in ln["spans"]
    )
    for run in spans:
        x0, y0, x1, y1 = (v * ratio for v in run["bbox"])
        if 3 <= x0 and x1 <= 38 and 212 <= y0 and y1 <= 286:
            continue
        if 256.6 <= x0 and x1 <= 409 and 248.2 <= y0 and y1 <= 286:
            continue
        content_bounds(x0, y0, x1, y1)

    def read(x, y, X, Y):
        return page.get_textbox(tuple(v / ratio for v in (x, y, X, Y)))

    drawing_cells(data, first, read)
    check(papercheck.ink_check(page) > 160, "A3 字身及图线相交检查覆盖不足")
    segments = list(papercheck.pdf_segments(page))
    if first:
        sheet_projections(segments, data)
    print(papercheck.check(segments, "S-01 PDF" if first else "S-02 PDF"))


def drawing_layout(ly, data):
    styles = ly.query("TEXT")
    first = ly.name == "S-01 A3"
    check({v.dxf.style for v in styles} == {"CHINESE", "DIGITS"}, ly.name + " 文字样式")
    check({v.dxf.height for v in styles} == {2.5, 3.5, 5.0}, ly.name + " 文字高度")
    check(
        all(
            all(ord(c) < 128 or c in "×°Φφ±" for c in v.dxf.text)
            for v in styles
            if v.dxf.style == "DIGITS"
        ),
        "西文字体中出现中文符号",
    )
    frame = ly.query('*[layer=="S-FRAME"]')
    boxes = frame.query("LWPOLYLINE")
    check(len(boxes) == 2, "CAD 内外图框缺失")
    for entity, (x, y, X, Y, w) in zip(boxes, SHEET_FRAMES, strict=True):
        corners = {(x, y), (x, Y), (X, y), (X, Y)}
        actual = {(round(u, 4), round(297 - v, 4)) for u, v in entity.get_points("xy")}
        check(
            entity.closed
            and actual == corners
            and entity.dxf.lineweight == round(w * 100),
            ly.name + " 图框线",
        )
    rules = []
    for e in frame.query("LINE"):
        p, q = e.dxf.start, e.dxf.end
        check(e.dxf.lineweight == 13, "CAD 底纸线格线宽")
        rules.append(
            tuple(
                round(t, 3)
                for t in (
                    min(p.x, q.x),
                    297 - max(p.y, q.y),
                    max(p.x, q.x),
                    297 - min(p.y, q.y),
                )
            )
        )
    form_rules(rules)
    check(
        len(frame.query("TEXT")) == 25
        and len(ly.query('TEXT[layer=="S-TITLE"]')) == 12,
        "CAD 固定表头与填写内容须分层",
    )
    for e in styles:
        if e.dxf.layer not in ("S-FRAME", "S-TITLE"):
            x, y = e.dxf.align_point.x, 297 - e.dxf.align_point.y
            content_bounds(x, y, x, y)
    texts = [
        (v.dxf.align_point.x, 297 - v.dxf.align_point.y, v.dxf.text) for v in styles
    ]

    def read(x, y, X, Y):
        return "".join(t for u, v, t in texts if x < u < X and y < v < Y)

    drawing_cells(data, first, read)
    segments = list(papercheck.cad_segments(ly))
    frame_handles = {e.dxf.handle for e in frame}
    for handle, _, (x, y), (u, v) in segments:
        if handle not in frame_handles:
            content_bounds(min(x, u), min(y, v), max(x, u), max(y, v))
    if first:
        sheet_projections(segments, data)
    print(papercheck.check(segments, ly.name))


def aligned_formulas(page):
    """同一公式的三个等号应在同一页、同一列，允许分式和根式撑高行距。"""
    columns = defaultdict(list)
    count = 0
    for mark in sorted(page.search_for("="), key=lambda box: box.y0):
        # 同一横坐标还可能出现行内赋值或另一道公式。
        ys = columns[round(mark.x0, 2)]
        if ys and not 10 < mark.y0 - ys[-1] < 50:
            ys.clear()
        ys.append(mark.y0)
        if len(ys) == 3:
            count += 1
            ys.clear()
    return count


def check_destination(pdf, link, heading):
    """命名目标的纵坐标从 PDF 底部起算，普通链接和书签从顶部起算。"""
    _, title, pg, destination = heading
    check(link.get("page") == pg - 1, "跳转页码错误 " + title)
    point = link["to"]
    y = pdf[pg - 1].rect.height - point.y if "nameddest" in link else point.y
    check(abs(y - destination["to"].y) < 0.1, "跳转位置与书签不符 " + title)


def check_references(pdf, start):
    """从 PDF 回读条文文字和目标页。一个链接可能按中西文字体拆成多个矩形。"""
    ministry = "https://xxgk.mot.gov.cn/"
    samr = "https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno="
    concrete = ministry + "jigou/glj/202006/P020230330561291441977.pdf"
    loads = ministry + "2020/jigou/glj/202006/P020240327350422059754.pdf"
    highway = ministry + "2020/jigou/glj/202006/P020230628577830212881.pdf"
    durability = ministry + "2020/jigou/glj/202006/P020200623699149151377.pdf"
    plain = samr + "47B1573A1FBA680A92EF49BC33BEA59F"
    ribbed = samr + "B54C4769E4CA87CFF4F0E6D00C20AFF8"
    targets = {
        concrete: {
            15: "第3章", 22: "第4.3.3条", 31: "第5.2.1～5.2.3条",
            34: "第5.2.8～5.2.10条", 35: "式5.2.9-2", 36: "第5.2.11～5.2.13条",
            39: "式5.2.13-2", 40: "第5.2.14条", 69: "第6.4.2～6.4.5条",
            72: "第6.5.1、6.5.2条", 73: "第6.5.3～6.5.5条", 78: "第7.2.4条",
            79: "第7.2.5、7.2.6条", 104: "表9.1.1", 105: "表9.1.4",
            106: "表9.1.5", 108: "第9.1.12条", 109: "第9.2.2、9.2.4条",
            112: ["第9.3.3条", "第9.3.4、9.3.6条", "第9.3.7条"],
            113: "第9.3.8～9.3.10条", 114: ["第9.3.11条", "第9.3.12条"],
        },
        loads: {23: "第4.1.5条", 25: "第4.1.6条", 26: "第4.1.10条及表4.2.1"},
        highway: {28: "表6.0.11"},
        durability: {20: "表4.4.2", 41: "表6.3.1"},
    }
    expected = {
        f"{url}#page={number}": [terms] if isinstance(terms, str) else terms
        for url, pages in targets.items()
        for number, terms in pages.items()
    }
    expected[plain] = ["GB1499.1—2024"]
    expected[ribbed] = ["GB1499.2—2024", "表3"]
    actual = defaultdict(str)
    for page in pdf.pages(start, len(pdf) - 1):
        for link in page.get_links():
            if "uri" in link:
                actual[link["uri"]] += page.get_textbox(link["from"])
    check(actual.keys() == expected.keys(), "正文规范链接缺失或页码改变 " + str(actual.keys() ^ expected.keys()))
    for uri, terms in expected.items():
        required(actual[uri], terms, "规范链接 " + uri)
    refs = [link for link in pdf[-1].get_links() if "uri" in link]
    urls = list(dict.fromkeys(link["uri"] for link in sorted(refs, key=lambda l: l["from"].y0)))
    check(urls == [concrete, loads, highway, durability, plain, ribbed], "参考文献来源或顺序不符")
    for i, link in enumerate(refs):
        for other in refs[:i]:
            if other["uri"] != link["uri"]:
                check(not link["from"].intersects(other["from"]), "参考文献的链接区域互相遮挡")


def check_insert(pdf, words):
    """按附件书签划分任务书和指导书，各页独立编号。"""
    toc = pdf.get_toc()
    check(
        len(toc) == 2
        and toc[0] == [1, "《结构设计原理》课程设计 B 任务书", 1]
        and toc[1][:2] == [1, "《结构设计原理》课程设计 B 指导书"]
        and 1 < toc[1][2] <= len(pdf),
        "装订附件的书签或次序有误",
    )
    split = toc[1][2] - 1
    required(
        normalize("NFKC", "".join(words[:split])),
        [
            "课程设计B任务书",
            "图1主梁横断面",
            "跨中弯矩标准值、剪力设计值及材料等级",
            "标准跨径(m)预制场长度(m)计算跨径(m)h(mm)bi(mm)b(mm)h′1(mm)h′2(mm)",
            (
                "跨径(m)恒载弯矩(kN·m)人群弯矩(kN·m)汽车弯矩计冲击(kN·m)"
                "汽车弯矩不计冲击(kN·m)支点剪力(kN)跨中剪力(kN)"
            ),
            "四、考核方式与评分标准",
            "七、参考文献",
        ],
        "任务书",
    )
    required(
        "".join(words[split:]),
        ["课程设计B指导书", "设计步骤", "内容与时间安排", "预拱度"],
        "指导书",
    )


def check_units(body):
    """回读行文中的带量纲数值和表头，统一数学字体的字母。"""
    headers = {
        1: [
            "标准跨径为20m",
            "L0=19960mm",
            "L=19600mm",
            "H=9800mm",
            "h=1500mm",
            "b=200mm",
            "bi=2100mm",
            "h′1=80mm",
            "h′2=160mm",
            "强度标准值(MPa)强度设计值(MPa)弹性模量(MPa)",
            "G=1132.83kN·m",
            "P=139.25kN·m",
            "QI=963.47kN·m",
            "Q=808.60kN·m",
            "V0=489.25kN",
            "VH=131.81kN",
        ],
        2: ["公称直径d(mm)", "外包径D(mm)", "距顶yi(mm)", "每排面积Ai(mm2)"],
        3: ["弯筋U(mm)yt(mm)C(mm)B(mm)T(mm)Vsb(kN)所需面积(mm2)实配面积(mm2)"],
        4: [
            "kAs(mm2)h0(mm)x(mm)Mu,k(kN·m)uk(mm)段末u(mm)M∗(u)(kN·m)",
            "弯筋Δu(mm)s1(mm)h0,i/2(mm)锚固投影(mm)所需33d(mm)",
        ],
        5: ["位置s(mm)c(mm)t(mm)h0(t)(mm)M∗(t)(kN·m)mpV∗(t)(kN)Vcs(kN)"],
        6: [
            "吊点间距L=19.60m,每端悬出a=0.18m,截面面积Ac=0.528m2",
            "ku(mm)M(kN·m)x0(mm)Icr(109mm4)σc(MPa)σs(y1)(MPa)",
        ],
        8: ["规格(mm)", "Ld(m)", "md(kg)"],
    }
    normalized = {i: normalize("NFKC", body[i]) for i in headers}
    for chapter, terms in headers.items():
        required(normalized[chapter], terms, f"第 {chapter} 章单位")
    required(body[6], ["(10⁹mm⁴)"], "施工应力表倍率")
    check("长度用mm" not in body[1], "第 1 章不再统一省略单位")

    # 由半跨箍筋的连续间距独立还原各档及末箍坐标。
    end = ties[0]
    rows = []
    for pitch, group in groupby(b - a for a, b in pairwise(ties) if b <= H):
        count = len(list(group))
        end += pitch * count
        rows.append((pitch, count, end))
    for heading, column in zip(
        ("间距sv(mm)", "档数ni", "末箍ui(mm)"), zip(*rows), strict=True
    ):
        values = "".join(map(str, column)).replace("-", "−")
        required(normalized[3], [heading + values], "半跨箍筋布置表")


def check_book(pdf, words, data):
    """按目录逐章回读。核对成册页码、跳转位置及各表的行列顺序。"""
    a, g = data["A"], data["g"]
    f, s, c, w = a["f"], a["s"], a["c"], a["w"]
    mid = f["sec"][-1]
    bending = min(f["tests"], key=lambda row: row["Mu"] - row["M"])
    shear = min(s["checks"], key=lambda row: row["vcs"] - row["V"])
    local = min(s["checks"], key=lambda row: row["vcsLocal"] - row["V"])
    flex_margin = f"{bending['Mu'] - bending['M']:.2f}kN·m"
    shear_margin = f"{shear['vcs'] - shear['V']:.2f}kN"
    local_margin = f"{local['vcsLocal'] - local['V']:.2f}kN"
    required(
        words[0],
        [
            "课程设计计算书",
            "万崇文",
            "202401150107",
            "交通学院",
            "土木与环境工程学院",
            "道路桥梁与渡河工程2401班",
            "罗颖",
            "标准跨径20m",
            "参数序号2",
        ],
        "封面",
    )
    flat = "".join("".join(words).split())
    check("课程设计B任务书" not in flat and "课程设计B指导书" not in flat, "装订附件混入手写计算书")
    chapters = {
        "设计资料与作用效应组合": [
            "第2组",
            "C35",
            "HRB400",
            "HPB300",
            "100年",
            "Ⅱ类环境",
            "结构重要性等级为二级",
            "结构重要性系数𝛾0=1.0",
            "JTGB01表6.0.11",
            "荷载调整系数𝛾𝐿=1.0",
            "基本组合",
            "频遇组合",
            "准永久组合",
            f"{M:.4f}kN·m",
            f"{Ms:.2f}kN·m",
            f"{Ml:.2f}kN·m",
            "弯矩与剪力包络",
            "中间量按未舍入值计算",
        ],
        "跨中正截面设计与复核": [
            f"{f['req']:.2f}",
            "12Φ28",
            f"{f['trial'][1]['Mu']:.2f}kN·m",
            f"{f['trial'][1]['w']:.4f}",
            "8Φ32、2Φ25、2Φ22",
            "架立筋N7取2Φ28",
            "N7承受吊点负弯矩产生的拉力",
            "单侧偏转16°使钩尾错开",
            "".join(f"{y:.2f}" for y in Y),
            "42.7",
            "26.75",
            f"{mid['As']:.2f}",
            f"{mid['Mu']:.2f}",
            f"{mid['xi']:.5f}",
            f"{f['minP']:.4f}%",
            "底部保护层厚度均满足要求",
            "跨中和支点均满足最小配筋率要求",
        ],
        "腹筋与构造钢筋设计": [
            "图1半跨剪力包络",
            f"{s['cap']:.2f}",
            f"{s['lim']:.2f}",
            f"{s['share']:.2f}",
            f"{s['svmax']:.2f}",
            f"最大实配箍距{g['sv2']}mm",
            "最小配箍率也满足要求",
            "无需另设斜筋",
            f"{len(ties)}道",
            "腹板与翼板构造钢筋",
            "通长腰筋N9取9Φ6",
            f"两侧共{g['sideArea']:.2f}mm²",
            "N109Φ6，与N9错开65mm",
            "腰筋绑在箍肢外侧",
            "横筋N11取197Φ12",
            "纵向分布筋N12取14Φ8",
            f"最大间距分别为{a['det']['cross']}mm、{a['det']['spacing']}mm",
            f"{a['det']['wingArea']:.2f}mm²",
            f"{a['det']['avail']:.2f}mm²",
            f"{a['det']['need']:.2f}mm²",
            "1根Φ22横筋N13，与N3等径，长1530mm",
        ],
        "沿梁正截面与斜截面抗弯复核": [
            "抵抗弯矩图",
            "M-01",
            "不需要点",
            "充分利用点",
            "锚固投影",
            "各排弯起位置均满足要求",
            flex_margin,
            "第5.2.14条",
            "与N13双面贴焊，每面110mm",
            "端头抵N7下缘绑扎定位，不计绑丝传力",
            "锚固验算不计焊缝的附加抗力",
            f"剪压端在{T[1]:.2f}mm的支座侧时控制",
            f"可用斜直长{a['j']['straight3']:.2f}mm>726mm",
            f"抗弯余量下限为{a['j']['margin']:.2f}kN·m",
        ],
        "斜截面抗剪复核": [
            "斜截面水平投影",
            "式5.2.9-2",
            f"{len(s['checks'])}处斜截面",
            f"{shear['t']:.2f}mm",
            shear_margin,
            f"{shear['s']:g}mm、220mm两处取{shear['svLocal']}mm",
            f"均增至{shear['vcsLocal']:.2f}kN",
            f"{local['s']:g}mm处控制",
            local_margin,
        ],
        "施工阶段应力验算": [
            "起吊内力",
            "换算截面",
            "吊点负弯矩",
            f"{c['mp']:.2f}",
            f"最下排钢筋拉应力{c['rows'][-1]['sb']:.2f}",
            f"{c['tau']:.4f}",
            f"{c['tie']:.4f}",
            "起吊正应力由跨中控制",
            "箍筋可承担全部主拉应力",
        ],
        "正常使用极限状态验算": [
            "最大裂缝宽度",
            *(f"{row['w']:.4f}" for row in f["widths"]),
            "0.20mm",
            "等效刚度",
            f"{w['B'] / 1e15:.5f}",
            "挠度与预拱度",
            f"{w['wl']:.3f}",
            f"{w['wg']:.3f}",
            f"{w['wq']:.2f}",
            f"{w['limit']:.2f}",
            f"{w['adopt']:.1f}",
            f"{w['quarter']:.1f}",
            "须设预拱度",
            "两支点预拱度为零",
        ],
        "单片主梁材料用量": [
            "钢筋展开长度",
            "钢筋质量与混凝土体积",
            f"{a['p']['vol']:.5f}",
            "设计总结",
            "参考文献",
            "JTG3362—2018",
            "JTGD60—2015",
            "JTGB01—2014",
            "JTG/T3310—2019",
            "GB1499.1—2024",
            "GB1499.2—2024",
        ],
    }
    toc = pdf.get_toc(simple=False)
    heads = [(title, pg) for level, title, pg, _ in toc if level == 1]
    numbered = heads[1:-2]
    check(
        heads[:1] == [("目录", 2)]
        and [title for title, _ in numbered]
        == [f"{i} {title}" for i, title in enumerate(chapters, 1)]
        and numbered[0][1] == 3
        and heads[-2][0] == "设计总结"
        and heads[-1] == ("参考文献", len(pdf)),
        "计算书章节顺序或起页有误",
    )

    # 章内可以换页。按相邻两章的起页划分，逐章核对计算和表格。
    starts = [pg for _, pg in numbered] + [len(pdf) + 1]
    formulas = (9, 21, 16, 4, 7, 18, 23, 5)
    body = {}
    for i, ((first, after), terms, count) in enumerate(
        zip(pairwise(starts), chapters.values(), formulas, strict=True), 1
    ):
        title = numbered[i - 1][0]
        text = "".join(words[first - 1 : after - 1])
        body[i] = required(text, [title, *terms], title)
        found = sum(aligned_formulas(pdf[p - 1]) for p in range(first, after))
        check(
            found == count,
            f"{title} 三行等号对齐的公式应有 {count} 组，实有 {found} 组",
        )

    check_units(body)
    check("一级公路" not in body[1], "第 1 章引入了额外的公路等级假设")
    # 单独核对设计总结，避免正文的表格或算式掩盖漏写的结论。
    summary = body[8].partition("设计总结")[2].partition("参考文献")[0]
    required(
        summary,
        [
            "跨中配筋由裂缝宽度控制",
            "8Φ32、2Φ25、2Φ22",
            f"{len(ties)}道双肢φ8箍筋",
            f"{bending['name']}下切点支座侧抗弯余量最小，为{flex_margin}",
            f"统一按125mm箍距，最小抗剪余量为{shear_margin}（距支座{shear['s']:g}mm）",
            f"按各投影段最大实配箍距，最小余量为{local_margin}（距支座{local['s']:g}mm）",
            "斜截面抗弯分段复核通过",
            "起吊正应力和主拉应力均满足要求",
            f"最大裂缝宽度{max(row['w'] for row in f['widths']):.4f}mm",
            f"可变作用长期挠度{w['wq']:.2f}mm",
            f"跨中向上预拱{w['adopt']:.1f}mm",
        ],
        "设计总结",
    )

    sections = {}
    numbers = []
    for heading in toc[1:-2]:
        level, title, _, _ = heading
        check(1 <= level <= min(4, len(numbers) + 1), "标题跳级 " + title)
        numbers = (numbers + [0])[:level]
        numbers[-1] += 1
        number = ".".join(map(str, numbers))
        check(title.startswith(number + " "), "标题编号应为 " + number + " " + title)
        sections[number] = heading
    check(any(h[0] == 4 for h in sections.values()), "缺少四级标题")

    index = pdf[1]
    links = sorted(index.get_links(), key=lambda item: item["from"].y0)
    check(len(links) == len(toc) - 1 == 42, "目录与书签条数不符")
    for link, heading in zip(links, toc[1:]):
        _, title, pg, dest = heading
        check_destination(pdf, link, heading)
        required(index.get_textbox(link["from"]), [f"{title}{pg - 2:02d}"], "目录")
        y = dest["to"].y
        target = pdf[pg - 1].get_textbox((0, y, index.rect.width, y + 28))
        required(target, [title], "书签目标")
    for page in pdf.pages(starts[0] - 1):
        for link in page.get_links():
            if "page" in link:
                section = page.get_textbox(link["from"]).strip()
                check(section in sections, "正文引用未知节号 " + section)
                check_destination(pdf, link, sections[section])
    check_references(pdf, starts[0] - 1)

    def values(*items):
        return "".join("—" if x is None else f"{x:.2f}" for x in items)

    for v, share in zip(g["bends"], s["shares"], strict=True):
        row = f"{v['id']}{v['U']}{v['yt']:.1f}" + values(
            v["C"], v["B"], v["T"], share["Vs"], share["req"], share["have"]
        )
        required(body[3], [row], "弯起钢筋表")
    for v, t in zip(f["sec"], f["tests"], strict=True):
        row = str(v["k"]) + values(
            v["As"], v["h0"], v["x"], v["Mu"], v["full"], t["u"], t["M"]
        )
        required(body[4], [row], "各段抗力表")
    for t in f["tests"][:-1]:
        gap = None if t["uf"] is None else t["uf"] - t["u"]
        row = t["name"] + values(t["out"], gap, t["half"], t["horiz"]) + str(t["la"])
        required(body[4], [row], "弯起位置与锚固表")
    for v in s["checks"]:
        row = (
            values(v["s"], v["C"], v["t"], v["h0"], v["M"])
            + f"{v['m']:.3f}{v['P']:.3f}"
            + values(v["V"], v["vcs"])
        )
        required(body[5], [row], "斜截面抗剪表")
    for v in c["rows"]:
        row = (
            str(v["k"])
            + values(v["u"], v["M"], v["x"])
            + f"{v['Icr'] / 1e9:.3f}{v['sc']:.3f}"
            + values(v["sb"])
        )
        required(body[6], [row], "施工应力表")
    return body[8].partition("设计总结")[0]


def pdfs(folder, data):
    import pymupdf

    steel = data["g"]["steel"]
    identity = ["万崇文", "202401150107", "C35"]
    # 图纸检查包含纸面尺寸、中文字形、图框及与放样数据的一致性。
    specs = {
        SCORE: (
            210,
            297,
            1,
            [
                "课程设计评分表",
                "钢筋混凝土简支T梁设计",
                "安全等级二级",
                "标准跨径20m",
                "HPB300箍筋",
                "HRB400主筋",
                "参数序号2",
                "100年",
                "Ⅱ类环境",
                "指导教师评语",
                "教师签名",
            ],
        ),
        BOOK: (210, 297, None, ["设计计算书", "设计总结", "参考文献"]),
        INSERT: (210, 297, None, ["任务书", "指导书"]),
        MOMENT: (
            500,
            350,
            1,
            [
                "第2组原题",
                "二级",
                "翼端80",
                "N12Φ32N22Φ25通长",
                "N72Φ28架立筋",
                "M-01",
                "左支座中心",
                "正弯矩向下",
                "每厘米200kN·m",
                "每厘米250mm",
                "抵抗弯矩图",
                "水平段抗力下界",
                "充分利用点",
                "2854.4665",
            ],
        ),
        PLAN: (
            420,
            297,
            1,
            [
                "交通学院",
                "第2组原题",
                "S-01",
                "二级",
                "Ⅱ-C冻融",
                "主梁模板及纵剖面配筋图",
                "主梁俯视图（翼板配筋）",
                "主受力钢筋及弯起位置放大图",
                "四分点",
                "跨中",
                "支座",
                "钢筋大样图",
                "梁底局部",
                "钢筋明细表",
                "HRB400",
                "HPB300",
                "19960",
                "19600",
                "10.53888",
                "断开u=4450～9550",
                "双面焊",
                "跨中37.6",
                "181N8",
                "9根",
                "Φ6@130",
                "31+105+2×95+74",
                "26×80=2080",
                "四分点28.2",
                "原题",
            ],
        ),
        DETAIL: (
            420,
            297,
            1,
            [
                "第2组原题",
                "S-02",
                "梁端及骨架放样详图",
                "N3横锚俯视图",
                "N3上弯真形",
                "N8箍钩横断面投影",
                "骨架焊位",
                "3D-WELD",
                "4862.5",
                "1737.5",
                "R237",
                "109.6",
                "16°",
                "276.25",
                "340、740、1140",
                "N8钩头俯视",
                "奇数道",
                "偶数道",
                "跨中第91道",
                "试拼范围",
                "N1、N2端弯立面",
                "N13",
                "19625.1",
            ],
        ),
    }
    specs[BLANK] = (500, 350, 1, ["50cm", "35cm"])
    specs[DOTS] = (
        500,
        350,
        1,
        ["手绘定位底稿", "每大格1cm", "四分点", "跨中", "就近厘米线"],
    )
    specs[TILES] = (297, 210, 4, ["左右重叠3大格", "上下重叠2大格"])
    specs[PAPER] = (210, 297, 1, ["课程设计用纸", "教师批阅"])
    specs[PLOT] = (
        210,
        297,
        1,
        [
            "米格图手绘定位表",
            "M-01",
            "万崇文",
            "202401150107",
            "端弯半径0.44、0.31cm",
            "N7距顶0.34cm",
            "上弧半径1.37cm",
            "左退0.57cm",
            "就近厘米线",
        ],
    )
    specs[RULERS] = (
        297,
        210,
        1,
        [
            "米格图纸尺与曲线板",
            "弯矩竖尺",
            "梁高竖尺",
            "前段",
            "后段",
            "横向10cm",
            "纵向10cm",
            "前段0至22cm",
            "后段18至39.2cm",
            "1∶1",
        ],
    )
    with pymupdf.open(folder / DOTS) as dots:
        original = dots[0].read_contents()
        nlabels = len(dots[0].get_texttrace())
    for name, (width, height, count, terms) in specs.items():
        with pymupdf.open(folder / name) as pdf:
            if count is not None:
                check(len(pdf) == count, f"{name} 页数错误，应为 {count} 页")
            check("万崇文" in pdf.metadata["author"], f"{name} 作者字段")
            words = []
            allfonts = set()
            for j, page in enumerate(pdf):
                label = f"{name} 第 {j + 1} 页"
                near(page.rect.width * 25.4 / 72, width, label + " 幅面宽", tol=0.002)
                near(page.rect.height * 25.4 / 72, height, label + " 幅面高", tol=0.002)
                text = page.get_text()
                if name not in (PAPER, BLANK):
                    check(len(text.strip()) > 70, label + " 空页或异常分页")
                words.append(text)
                for ref, typ, *_ in page.get_fonts(full=True):
                    if typ != "n/a":
                        allfonts.add(ref)
                runs = page.get_texttrace()
                for ri, run in enumerate(runs):
                    check(
                        all(gid != 0 and cc != 65533 for cc, gid, *_ in run["chars"]),
                        label + " 缺字",
                    )
                    x0, y0, x1, y1 = run["bbox"]
                    if name == TILES and ri >= len(runs) - nlabels:
                        # 拼印页内嵌整张四开图，PyMuPDF 也会返回裁窗外的不可见文字。
                        clip = pymupdf.Rect(16, 12.5, 281, 197.5) * (72 / 25.4)
                        bbox = pymupdf.Rect(run["bbox"])
                        if not clip.intersects(bbox):
                            continue
                        check(clip.contains(bbox), label + " 拼缝切过文字")
                    check(
                        x0 >= -1
                        and y0 >= -1
                        and x1 <= page.rect.width + 1
                        and y1 <= page.rect.height + 1,
                        label + " 文字越出页面",
                    )
                if name == BOOK and j >= 2:
                    check(text.strip().endswith(f"{j - 1:02d}"), label + " 页脚错位")
                if name == INSERT:
                    check("".join(text.split()).endswith(f"附件{j + 1:02d}"), label + " 附件页脚错位")
                if name in (PLAN, DETAIL):
                    drawing_page(page, data, name == PLAN)
                if name in (MOMENT, BLANK, DOTS):
                    grid(page, None if name == BLANK else data, cm_only=name == DOTS)
                if name == TILES:
                    check_tile(page, j, original)
                if name == PAPER:
                    check(len(page.get_drawings()) == 25, "课程设计用纸栏线数")
                if name == PLOT:
                    check_plot(page, data)
                if name == RULERS:
                    check_rulers(page, data)
            for xref in allfonts:
                check(len(pdf.extract_font(xref)[3]) > 0, name + " 非标准字体未嵌入")
            expected = (
                terms
                if name in (PAPER, BLANK, PLOT, RULERS, DOTS, TILES)
                else identity + terms
            )
            flat = required("".join(words), expected, name)
            if name in [PLAN, DETAIL, MOMENT, PAPER, BLANK, PLOT, RULERS, DOTS, TILES]:
                check(
                    pdf.xref_get_key(
                        pdf.pdf_catalog(), "ViewerPreferences/PrintScaling"
                    )[1]
                    == "/None",
                    name + " 默认缩放未关闭",
                )
                check(
                    "C40" not in flat
                    and "安全等级一级" not in flat
                    and "重要性等级一级" not in flat,
                    name + " 存在改题数据",
                )
            if name == INSERT:
                insert_pages = len(pdf)
                check_insert(pdf, words)
            if name == BOOK:
                book_pages = len(pdf)
                quantities = check_book(pdf, words, data)
            if name in (BOOK, PLAN):
                amounts = [
                    f"{steel['total']:.2f}",
                    f"{steel['by']['HPB300']:.2f}",
                    f"{steel['by']['HRB400']:.2f}",
                ]
                if name == BOOK:
                    sizes = steel["sizes"]
                    amounts.extend(
                        [
                            "".join(
                                ("φ" if v["mat"] == "HPB300" else "Φ") + str(v["d"])
                                for v in sizes
                            ),
                            "".join(f"{v['lm']:.3f}" for v in sizes),
                            "".join(f"{v['kg']:.2f}" for v in sizes),
                        ]
                    )
                    required(quantities, amounts, name + " 规格汇总")
                else:
                    for row in steel["rows"]:
                        amounts.extend(
                            [
                                row["id"],
                                row["name"],
                                f"{row['length'] / 1000:.4f}",
                                f"{row['lm']:.3f}",
                                f"{row['kg']:.2f}",
                            ]
                        )
                    required(flat, amounts, name + " 明细表")
    for tag in FIGURES:
        with pymupdf.open(folder / ROOT.name / "插图" / f"{tag}.pdf") as pdf:
            check(len(pdf) == 1 and len(pdf[0].get_drawings()) > 3, "插图为空 " + tag)
            required(pdf[0].get_text(), [], tag)
    check_steps(folder, data)
    print(
        f"文档回读通过。评分表 1 页、计算书 {book_pages} 页、装订附件 {insert_pages} 页、"
        f"{len(FIGURES)} 份制图素材、"
        "四开米格图、A3 主图及详图、6 份手绘辅助 PDF（含 4 页拼印底稿）和交互分步图。"
    )


def verify_access(doc, data, bars, welds):
    import spatial

    model = doc.modelspace()
    layer = doc.layers.get("3D-PROBE")
    check(layer.is_off() and layer.dxf.plot == 0, "量规图层须默认关闭且不打印")
    rods = model.query('LINE[layer=="3D-PROBE"]')
    probe = data["A"]["spatial"]["probe"]
    expected = dict(enumerate(probe["axes"], 1))
    check(len(rods) == len(expected) == 212, "试插量规坐标缺漏")
    # 各接触线按 TBEAM 外扩，坐标系 (X,Y,Z) -> (u,y,z)。
    boxes = []
    for segment in welds:
        start, end = segment.dxf.start, segment.dxf.end
        pad = [tag.value for tag in segment.get_xdata("TBEAM")][3:]
        p = (start.x, 1500 - start.z, start.y - 5600)
        q = (end.x, 1500 - end.z, end.y - 5600)
        boxes.append([(min(a, b) - r, max(a, b) + r) for a, b, r in zip(p, q, pad)])
    worst = 1e6
    for rod in rods:
        check(rod.has_xdata("TBEAM"), "试插量规未附规格")
        i, diam, allowance = [tag.value for tag in rod.get_xdata("TBEAM")]
        check(
            i in expected and (diam, allowance) == (20, 2.5),
            "试插量规编号重复或规格错误",
        )
        x = expected.pop(i)
        a, b = rod.dxf.start, rod.dxf.end
        check(
            m.dist(a, (x, 5600, 1500)) < 1e-6 and m.dist(b, (x, 5600, 50)) < 1e-6,
            "试插量规偏位或深度不符",
        )
        path = spatial.Tree(
            [(a.x, 1500 - a.z, a.y - 5600), (b.x, 1500 - b.z, b.y - 5600)]
        )
        # 中线距离扣量规和钢筋的半径。当前最小值只作包围盒剪枝。
        for _, _, radius, tree in bars:
            limit = (worst + radius + diam / 2) ** 2
            if path.gap2(tree) < limit:
                worst = min(
                    worst, m.sqrt(path.closest(tree, limit)) - radius - diam / 2
                )
        for box in boxes:
            worst = min(worst, m.sqrt(spatial.box_gap2(path.box, box)) - diam / 2)
    check(not expected, "试插量规编号缺漏")
    check(worst >= probe["clear"] - 1e-6, "CAD 中的量规净隙小于保守投影值")
    return worst


def verify_model(doc, data):
    from itertools import combinations

    import spatial

    model = doc.modelspace()
    check(not model.query("IMAGE INSERT WIPEOUT"), "模型必须能离线编辑")
    check(doc.header["$TILEMODE"] == 0 and doc.units == 4, "默认布局或模型单位错误")
    check(doc.layout_names() == ["Model", "S-01 A3", "S-02 A3"], "布局名称变化")
    check(doc.dimstyles.get("TBEAM_MM").dxf.dimlfac == 1, "标注比例不正确")
    dims = []
    for ly, target in zip(doc.layouts, [14, 40, 14], strict=True):
        values = []
        for entity in ly.query("DIMENSION"):
            check(entity.dxf.dimstyle == "TBEAM_MM", "错误标注样式")
            values.append(
                round(entity.get_measurement() * entity.override().get("dimlfac"), 3)
            )
        dims.append(values)
        check(
            len(values) == target and min(values) > 0, ly.name + " 缺少尺寸或有零尺寸"
        )
        if ly.name != "Model":
            props = ly.dxf_layout.dxf
            check(
                (
                    props.paper_width,
                    props.paper_height,
                    props.plot_paper_units,
                    props.scale_numerator,
                    props.scale_denominator,
                )
                == (420, 297, 1, 1, 1),
                ly.name + " 图幅或打印比例错误",
            )
            styles = ly.query("TEXT")
            text = "".join(e.dxf.text for e in styles)
            required(
                text,
                ["万崇文", "交通学院", "C35", "202401150107", ly.name[:4], "第2组原题"],
                ly.name,
            )
            drawing_layout(ly, data)
            check(not ly.query("IMAGE WIPEOUT"), "不允许外部光栅或遮罩依赖")
    model_projections(model, data)
    check({19600, 19960, 2100, 15000}.issubset(dims[0]), "模型空间实际尺寸")
    check(dims[0].count(4900) == 4 and dims[1].count(4900) == 2, "俯视图分点尺寸")
    check(dims[1].count(2100) == 4, "俯视图与横断面的翼板宽度")
    check(
        {
            9980,
            9800,
            180,
            1500,
            200,
            80,
            160,
            78.5,
            60.75,
            53.5,
            1346.65,
            890.85,
            934.2,
            914.2,
            5714.1,
            1235.1,
            1406,
            124,
            400,
            2080,
            7500,
        }.issubset(dims[1]),
        "主图尺寸比例",
    )
    check(
        {86, 79, 111.1, 180, 480, 237, 717, 276.25, 124, 53.5}.issubset(dims[2]),
        "详图尺寸比例",
    )
    welds = model.query('LINE[layer=="3D-WELD"]')
    references = weld_axes(data["g"])
    check(len(welds) == len(references) == 212, "双面侧焊接触线缺漏")
    for segment in welds:
        check(segment.has_xdata("TBEAM"), "焊位未附编号")
        kind, pair, sides, *pad = [t.value for t in segment.get_xdata("TBEAM")]
        check(sides == 2, "侧焊须双面")
        check(
            pad
            == (
                [14, 0, 18]
                if kind == "V"
                else [11, 14, 0]
                if pair == "N3/N13"
                else [0, 14, 18]
            ),
            pair + " 试拼范围与 S-02 不符",
        )
        match = next(
            (
                j
                for j, (k, v, p, q) in enumerate(references)
                if kind == k
                and pair == v
                and m.dist(p, segment.dxf.start) < 1e-6
                and m.dist(q, segment.dxf.end) < 1e-6
            ),
            None,
        )
        check(match is not None, pair + " 双面焊接触线移位或重复")
        references.pop(match)
    check(not references, "CAD 焊位缺漏")
    rows = data["g"]["steel"]["rows"]
    expected = {
        ("N" + str(i), str(key)): pts for i, key, _, pts in spatial.paths(2.5, True)
    }
    counts = Counter()
    # 从落盘模型读取坐标，逐根核对实际弦长、直径、首尾和转折点。
    trees = []
    for e in model.query("POLYLINE"):
        if e.dxf.layer == "3D-FORM":
            continue
        check(e.is_3d_polyline and e.has_xdata("TBEAM"), "放样实体缺少扩展数据")
        name, key, diam, length = [tag.value for tag in e.get_xdata("TBEAM")]
        i = int(name[1:])
        check((name, key) in expected, name + " 钢筋编号缺失、重复或与布置不符")
        axis = expected.pop((name, key))
        check(e.dxf.layer == f"3D-N{i:02d}", name + " 图层错误")
        near(diam, od[i - 1], name + " 外径")
        near(length, rows[i - 1]["length"], name + " 理论长")
        counts[name] += 1
        pts = [(p.x, 1500 - p.z, p.y - 5600) for p in e.points()]
        check(
            len(pts) == len(axis)
            and max(m.dist(p, q) for p, q in zip(pts, axis)) < 1e-6,
            name + " 三维放样点与轴线冲突",
        )
        if i == 8:
            # 用顶钩弯角与尾长解析反算自由端，独立于生成 POLYLINE 的分段过程。
            pos = float(key)
            bent = 1 if ties.index(pos) % 2 == 0 else -1
            projection = 22.75 + (22.75 + 48) / m.sqrt(2)
            for side, pt in ((-1, pts[0]), (1, pts[-1])):
                yaw = m.radians(16 if side == bent else 0)
                want = (
                    pos + (1 if pos <= H else -1) * projection * m.sin(yaw),
                    86 + (48 - 22.75) / m.sqrt(2),
                    side * (62 - projection * m.cos(yaw)),
                )
                check(m.dist(pt, want) < 1e-6, f"N8 箍筋 {key} 偏转侧或钩尾坐标不符")
        chord = m.fsum(m.dist(p, q) for p, q in pairwise(pts))
        check(-1e-5 <= length - chord <= 0.09, name + " 三维弦长与理论下料长偏差超限")
        if i in [1, 2]:
            # 端面为平切面。外推半球在 N7 处会造成假干涉。
            for index in (0, -1):
                u, y, z = pts[index]
                pts[index] = (u, y + diam / 2, z)
        trees.append((name, key, diam / 2, spatial.Tree(pts)))
    check(
        counts == Counter({r["id"]: r["num"] for r in rows})
        and not expected
        and len(trees) == 462,
        "模型各编号根数错误",
    )
    for (i, k, a, x), (j, h, b, y) in combinations(trees, 2):
        if x.gap2(y) > (a + b) ** 2:
            continue
        # N1、N2 是同心贴合，两多边形间的弦距比两半径差缩小 cos(1.25°)。
        limit = (a + b) * (m.cos(m.radians(1.25)) if {i, j} == {"N1", "N2"} else 1)
        check(x.closest(y) >= (limit - 1e-6) ** 2, f"三维干涉 {i}({k}) / {j}({h})")
    measured = verify_access(doc, data, trees, welds)
    # 模型中有两套纵向大样，N3 空间弯不以纵投影代替展开，另核真实三维长。
    axes = [e for e in model.query("LWPOLYLINE") if e.dxf.layer in {"S-BAR", "S-DIAG"}]
    check(len(axes) == 14, "模型主筋纵向圆弧大样缺漏")
    for r, e in zip(rows[:7] * 2, axes):
        pts = list(e.get_points("xyb"))
        length = 0
        for p, q in pairwise(pts):
            v = p[2]
            length += m.dist(p[:2], q[:2]) * (m.atan(v) * (1 + v * v) / v if v else 1)
        target = (
            r["length"]
            if r["id"] != "N3"
            else r["length"] - 2 * (480 + 237 * (m.pi / 2 - 1))
        )
        near(length, target, "模型纵向投影长 " + r["id"])
    print(
        f"CAD 回读通过。462 根放样轴线、212 处双面焊、{sum(map(len, dims))} 个原生尺寸、"
        "双布局与放样净空均已核对。模型和 S-01 的主视、俯视及三个断面投影一致。"
    )
    print(f"212 处量规轴线已回读，计入焊位外包后的最小单侧净隙为 {measured:.2f} mm。")


def cad(folder, data):
    import ezdxf

    doc = ezdxf.readfile(folder / CAD)
    audit = doc.audit()
    check(not audit.errors and not audit.fixes, "DXF 读回有审计错误或自动修复项")
    verify_model(doc, data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--numbers", action="store_true", help="只核对计算结果，无第三方依赖"
    )
    mode.add_argument("--zip", type=Path, help="同时比较指定压缩包")
    args = p.parse_args()
    data = read_data()
    numbers(data)
    if args.numbers:
        return
    folder = ROOT.parent
    for path in release_files(folder).values():
        check(path.is_file() and path.stat().st_size > 0, f"缺少文件 {path.name}")
    guide_text = required(
        (folder / GUIDE).read_text(encoding="utf-8"),
        [
            BOOK,
            INSERT,
            MOMENT,
            CAD,
            PLAN,
            DETAIL,
            BLANK,
            DOTS,
            TILES,
            PLOT,
            RULERS,
            STEPS,
            PAPER,
            "3、6、9、12",
            "19.6cm",
            "39.2cm",
            "S-01为课程主图",
            "S-02是补充图",
            "N3横向锚固",
            "不计绑丝传力",
            "外包轮廓将重叠6.15mm",
            "统一取125mm箍距，距支座146mm处余量最小，为82.12kN",
            "按各投影段最大实配箍距，距支座750mm处余量最小，为169.88kN",
            "手写",
            "第2组",
            "100%",
            "C35",
            "万崇文",
            "202401150107",
        ],
        "使用说明",
    )
    check("一级公路" not in guide_text, "使用说明中的公路等级假设未移除")
    pdfs(folder, data)
    cad(folder, data)
    if args.zip:
        print("压缩包逐字节验证文件数", check_archive(folder, args.zip))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as e:
        sys.exit(f"核查未通过。{e}")
