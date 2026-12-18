"""E 内梁跨中独立截面路径与斜截面下界。应力 MPa，截面尺寸 mm，拉为正。
按实际纵筋位置作分层平截面重算。浇筑接缝时新材料以此刻变形为零应力参考。
"""

from __future__ import annotations

from math import ceil

import numpy as np
from scipy.optimize import brentq

import layout as g
from analysis import EC, ES, FCD, FS, SAFETY, area, export_csv
from cages import web_stations
from grillage import SPAN


def axial(bars, u):
    """只计穿过切口且方向与梁长平行的直段。钢筋和同一截面混凝土按净面积求和。"""
    layers = []
    for b in bars:
        for s in b.path.segments():
            if len(s) != 2:
                continue
            (x, y, z), (a, h, w) = s
            if abs(h - y) + abs(w - z) < 1.0e-6 and min(x, a) <= u < max(x, a):
                layers.append((b.ident, b.mark, y, area(b.d), b.mark == "E13"))
    return layers


def ultimate(layers, bf):
    """按 JTG 3362 §5.1.4～5，求实际层位的应力并截断至 ±fsd。仅计主筋。"""
    hist = [(y, a) for _, mark, y, a, _ in layers if mark == "E1"]

    def s(x, y):
        return min(FS, max(-FS, 0.0033 * ES * (0.80 * y / x - 1)))

    def residual(x):
        return sum(s(x, y) * a for y, a in hist) - bf * x * FCD

    x = brentq(residual, 1, g.T)
    sig = [s(x, y) for y, a in hist]
    mu = sum(s(x, y) * a * (y - x / 2) for y, a in hist) / 1e6
    return {
        "n": len(hist),
        "x": x,
        "neutral": x / 0.8,
        "mu": mu,
        "minsig": min(sig),
        "err": abs(residual(x) / 1000),
    }


def service(layers, target, tcase=0.0, phi=0.0, delta=0.0, birth=None, profile=False):
    """两未知量为梁高一半处应变和每米转角。混凝土受拉退出，受压用割线近似。
    只在混凝土有效区域积分，温度折点和受拉、受压分界均作分段点。
    """
    mid = g.H / 2

    def psi(y):
        return np.array([1.0, (y - mid) * 0.001])

    def temp(y):
        return 1.0e-5 * tcase * np.interp(y, [0, 100, 400, g.H], [14.0, 5.5, 0.0, 0.0])

    ec = EC / (1 + phi)
    active = layers if birth is not None else [r for r in layers if not r[-1]]
    steel = [
        (ident, mark, y, area0, post, psi(y), temp(y))
        for ident, mark, y, area0, post in active
    ]
    cells = [
        (0, 100, g.PC, False),
        (100, g.T, g.PC, False),
        (g.T, 400, g.B, False),
        (400, g.H, g.B, False),
    ]
    if birth is not None:
        cells.extend([(0, 100, g.TRANS - g.PC, True), (100, g.T, g.TRANS - g.PC, True)])

    def state(ep):
        r = np.array([0.0, -target])
        K = np.zeros((2, 2))
        sr = []
        cc = []
        for a, b, w, post in cells:
            ref = ep - birth if post else ep
            ea = ref @ psi(a) - temp(a) + (delta if post else 0)
            eb = ref @ psi(b) - temp(b) + (delta if post else 0)
            cc.extend([(a, min(0, ea) * ec, post), (b, min(0, eb) * ec, post)])
            if min(ea, eb) >= 0:
                continue
            if ea * eb < 0:
                mark = a + (b - a) * (-ea) / (eb - ea)
                if ea > 0:
                    a = mark
                else:
                    b = mark
            for q in (-1, 1):
                y = (a + b + q * (b - a) / 3**0.5) / 2
                p = psi(y)
                c = w * (b - a) * ec / 2000
                ec0 = ref @ p - temp(y) + (delta if post else 0)
                r += p * c * ec0
                K += np.outer(p, p) * c
        for ident, mark, y, A, post, p, Te in steel:
            es = (ep - birth if post else ep) @ p - Te
            e = es + (delta if post else 0)
            ss = ES * es
            r += p * A * (ss - ec * min(0, e)) / 1000
            K += np.outer(p, p) * A * (ES - (ec if e < 0 else 0)) / 1000
            sr.append((ident, mark, y, ss))
        return r, K, sr, cc

    ep = np.array([0.0, 0.00025])
    for it in range(32):
        r, k, sr, cc = state(ep)
        if max(abs(r)) < 1e-7:
            break
        step = np.linalg.solve(k, r)
        ep -= step
    else:
        raise ArithmeticError(("截面迭代未收敛", r))
    res = {
        "M": target,
        "T": tcase,
        "phi": phi,
        "delta_ue": delta * 1e6,
        "emid_ue": ep[0] * 1e6,
        "kpm": ep[1],
        "sc": -min(s[1] for s in cc),
        "s1": max(s[3] for s in sr if s[1] == "E1"),
        "s2": max(s[3] for s in sr if s[1] in ("E2", "E3")),
        "smax": max(s[3] for s in sr),
        "smin": min(s[3] for s in sr),
        "errN": abs(r[0]),
        "errM": abs(r[1]),
        "iters": it + 1,
    }
    if profile:
        return ep, res, sr, cc
    return ep, res


def staged(b, acts, bars, sh):
    layers = axial(bars, g.L / 2)
    g1 = b.steel_stages(SPAN / 2)[0]
    e0, before = service(layers, g1)
    _, test = service(layers, g1, birth=e0)
    locked = max(abs(test[k] - before[k]) for k in ("emid_ue", "sc", "s1"))
    fact = sh["ref"]["phi"]
    # E10 参照工况中成桥后预估剩余收缩应变，用正负两侧测试龄差敏感性。
    ds = sh["ref"]["remain"]
    vals = []
    profile = []
    for name, fac, phi in [
        ("频遇", acts["Ms"], 0.0),
        ("准永久", acts["Ml"], 0.0),
        ("长期敏感性", acts["Ml"], fact),
    ]:
        for t in (0, 1, -0.5):
            for d in (0.0, ds, -ds):
                _, r, sr, cc = service(layers, fac, t, phi, d, e0, True)
                vals.append(dict(case=name, **r))
                if abs(d) < 1.0e-9 and name == "频遇":
                    for ident, mark, y, ss in sr:
                        profile.append(
                            {
                                "T": t,
                                "material": "钢筋",
                                "id": ident,
                                "y": y,
                                "stress": ss,
                            }
                        )
                    for y, stress, post in cc:
                        profile.append(
                            {
                                "T": t,
                                "material": "湿接缝" if post else "预制梁",
                                "id": "",
                                "y": y,
                                "stress": stress,
                            }
                        )
    export_csv("E21-分阶段截面", vals)
    export_csv("E22-频遇分层应力", profile)
    return {
        "ultimate": ultimate(layers, g.PC),
        "count": len(layers),
        "before": before,
        "locked": locked,
        "n": len(vals),
        "base": vals[0],
        "minc": max(vals, key=lambda v: v["sc"]),
        "maxs": max(vals, key=lambda v: v["smax"]),
        "long": vals[18],
        "min_t": min(v["s1"] for v in vals),
        "max_t": max(v["s1"] for v in vals),
        "err": max(max(v["errN"], v["errM"]) for v in vals),
        "delta": ds * 1e6,
    }


def inclined(acts, curves, flex, neg):
    """直筋通长，不用弯起筋抵抗。箍筋平衡跨距取最远的下一个完整双肢箍。
    保守舍去箍筋弯矩。直锚不足 30d 区的比例折减只作附加敏感性，不代替端节点验算。
    """
    ties = [u for u in web_stations() if u >= 0]
    resist = 2 * area(g.HOOP_D) * FS / 1000
    count = ceil(acts["V"] / resist)
    longest = max([ties[count - 1]] + [y - x for x, y in zip(ties, ties[count:])])
    by = {}
    for c in curves:
        i = c["i"]
        if i not in by or c["Md"] > by[i]["Md"]:
            by[i] = c
    step = by[1]["x"] * 1e3
    anchors = 30 * g.DMAIN
    rows = []
    for j in range(max(by) + 1):
        foot = j * step
        hit = [t for t in ties if t >= foot + 1.0e-7]
        end = hit[count - 1]
        # 起点按区间左界计可用长度，压端按右界加全局跨距。向上取整覆盖包络网格。
        hi = min(max(by), ceil((foot + step + longest) / step))
        md = max(by[x]["Md"] for x in range(j, hi + 1)) * SAFETY["Md"]
        factor = min(1, (g.PROLONG + foot) / anchors)
        lb = flex["Mu"] * factor
        rows.append(
            {
                "u": foot,
                "N": count,
                "projection": end - foot,
                "end": end,
                "check": step * hi,
                "md": md,
                "mu": flex["Mu"],
                "base": flex["Mu"] - md,
                "ratio": factor,
                "trial": lb,
                "margin": lb - md,
            }
        )
    export_csv("E23-斜截面抗弯下界", rows)
    return {
        "resist": resist,
        "n": count,
        "Vprev": (count - 1) * resist,
        "Vn": count * resist,
        "cmax": longest,
        "full": flex["Mu"] - acts["Md"],
        "top": neg["Mu"] - acts["Mn"],
        "threat": min(rows, key=lambda r: r["margin"]),
        "N": len(rows),
    }
