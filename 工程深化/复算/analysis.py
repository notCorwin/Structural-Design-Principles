"""E 方案的敏感性、截面选型与构件设计。内力 kN、kN·m，截面 mm、MPa。"""

from __future__ import annotations

import csv
import json
from math import pi, sqrt
from pathlib import Path

import numpy as np

from grillage import (
    LENGTH,
    RC,
    SPAN,
    Bridge,
    E,
    Mesh,
    pick,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "数据"
ES = 200000
EC = E / 1e3
FCD = 22.4
FCK = 32.4
FTD = 1.83
FTK = 2.65
FS = 330.0
ETA = 1.425
TOL = 5.0
OD = {
    8: 9.3,
    10: 11.6,
    12: 13.9,
    14: 16.2,
    16: 18.4,
    20: 22.7,
    25: 28.4,
    28: 31.6,
    32: 35.8,
}
import layout as yb

L = yb.L
CROSS = [
    ("基准", {}),
    ("横梁减半", {"cross": 0.5}),
    ("横梁增强", {"cross": 1.5}),
    ("横向软化", {"cross": 0.25, "twist": 0.30}),
    ("纵向开裂", {"beam": 0.45, "twist": 0.2}),
    ("偏强抗扭", {"cross": 0.5, "twist": 1.3}),
    ("杠杆分荷", {"cubic": False}),
    ("同步折减", {"cross": 0.60, "beam": 0.55, "twist": 0.4}),
]
SUPPORTS = [("", 0.0)] + [(f"·E{e:g}", yb.PAD.stiffness(e)) for e in yb.PAD.trial]
ALL = [
    (tag + suffix, dict(kw, spring=k)) for suffix, k in SUPPORTS for tag, kw in CROSS
]
METRICS = {
    "Md": ("M", "uls", 1),
    "Ms": ("M", "ms", 1),
    "Ml": ("M", "ml", 1),
    "Mn": ("M", "uls", -1),
    "Msn": ("M", "ms", -1),
    "Mln": ("M", "ml", -1),
    "V": ("V", "uls", None),
    "T": ("T", "uls", None),
    "R": ("R", "uls", 1),
    "Rmin": ("R", "uls", -1),
}
SAFETY = {
    "Md": 1.03,
    "Ms": 1.03,
    "Ml": 1.03,
    "Mn": 1.05,
    "Msn": 1.05,
    "Mln": 1.05,
    "V": 1.05,
    "T": 1.10,
    "R": 1.05,
    "Rmin": 1.0,
}


def area(d):
    return pi * d**2 / 4


def export_csv(name, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(name + " 无数据")
    DATA.mkdir(exist_ok=True)
    with (DATA / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for r in rows:

            def item(v):
                if isinstance(v, (list, tuple)):
                    return "|".join(f"{x:.6f}" for x in v)
                return round(float(v), 7) if isinstance(v, (float, np.floating)) else v

            writer.writerow({k: item(v) for k, v in r.items()})


def json_out(name, d):
    def conv(v):
        if isinstance(v, np.ndarray):
            return v.tolist()
        if isinstance(v, np.generic):
            return v.item()
        raise TypeError(type(v))

    DATA.mkdir(exist_ok=True)
    (DATA / (name + ".json")).write_text(
        json.dumps(d, ensure_ascii=False, indent=2, default=conv, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )


def summary(a):
    return {
        k: (-1 if k == "Rmin" else 1) * pick(a, mo, field, sg)[field]
        for k, (mo, field, sg) in METRICS.items()
    }


def design_values(s):
    return {
        k: (min if k == "Rmin" else max)(r[k] for r in s) * f for k, f in SAFETY.items()
    }


def survey(b, n=160, grid=0.05, full=True):
    s = []
    trace = []
    curves = []
    allcases = []
    for tag, kw in ALL if full else CROSS:
        m = Mesh(b, n, grid=grid, **kw)
        err = m.check()
        if max(err.values()) > 2e-5:
            raise ArithmeticError(err)
        a = m.study(full)
        for r in a:
            r["case"] = tag
        s.append(
            dict(
                case=tag,
                n=n,
                spring=m.spring,
                cross=m.cross,
                twist=m.twist,
                beam=m.beam,
                cubic=int(m.cubic),
                **err,
                **summary(a),
            )
        )
        trace.extend(pick(a, *p) | {"metric": k} for k, p in METRICS.items())
        allcases += a
        if full:
            for j in (2, 3):
                for i in range(n // 2 + 1):
                    sub = [
                        r for r in a if r["i"] == i and r["j"] == j and r["mode"] != "R"
                    ]

                    def maximum(mo, key="uls", sg=None, sub=sub):
                        return pick(sub, mo, key, sg)[key]

                    curves.append(
                        {
                            "case": tag,
                            "j": j,
                            "i": i,
                            "x": i * SPAN / n,
                            "Md": maximum("M", sg=1),
                            "Mn": -maximum("M", sg=-1),
                            "G": maximum("M", "dead", 1),
                            "Ms": maximum("M", "ms", 1),
                            "Ml": maximum("M", "ml", 1),
                            "Qfreq": max(
                                0.7 * r["car"] + 0.4 * r["walk"]
                                for r in sub
                                if r["mode"][0] == "M" and r["sign"] == 1
                            ),
                            "V": maximum("V"),
                            "T": maximum("T"),
                        }
                    )
    return design_values(s), s, trace, curves, allcases


def convergence(b):
    out = []
    for n, grid in [
        (40, 0.05),
        (80, 0.05),
        (160, 0.05),
        (320, 0.05),
        (320, 0.025),
        (320, 0.0125),
    ]:
        m = Mesh(b, n, grid=grid)
        # 除全梁网格极值外固定相同的输出断面，分别报告离散与采样误差。
        a = m.study(True)
        sub = [r for r in a if r["i"] % (n // 8) == 0]
        out.append(
            dict(
                n=n,
                dz=grid,
                dx=m.dx,
                **m.check(),
                **summary(a),
                **{"fixed_" + k: v for k, v in summary(sub).items()},
            )
        )
    return out


def crack(b, h0, As, de, c, ms, ml, cover_h, plate=False):
    rho = As / (2 * b * cover_h)
    coef = 1 + 0.5 * ml / ms
    sig = ms * 1e6 / (0.87 * As * h0)
    w = (
        coef
        * (1.15 if plate else 1)
        * sig
        / ES
        * (min(50, c) + de)
        / (0.36 + 1.7 * min(0.1, max(0.01, rho)))
    )
    return {"rho": rho, "coef": coef, "sig": sig, "w": w}


def flex(b, h0, As, minw):
    x = FS * As / (FCD * b)
    return {
        "As": As,
        "h0": h0,
        "x": x,
        "Mu": FS * As * (h0 - x / 2) / 1e6,
        "rho": As / (minw * h0),
        "rho_min": max(0.002, 0.45 * FTD / FS),
    }


def props(b, h, t, bf, areas, ys):
    """忽略其他钢筋的换算截面及开裂截面，均从受压边计。"""

    def moments(x):
        return [(b * x**k + (bf - b) * min(t, x) ** k) / k for k in (1, 2, 3)]

    As = sum(areas)
    h0 = sum(a * y for a, y in zip(areas, ys)) / As
    n = ES / EC
    lo, hi = 0, h0
    for _ in range(64):
        x = (lo + hi) / 2
        a, q, i = moments(x)
        if a * x - q > n * As * (h0 - x):
            hi = x
        else:
            lo = x
    z = h0 - (x * q - i) / (x * a - q)
    icr = (
        i - 2 * x * q + x * x * a + n * sum(a * (y - x) ** 2 for a, y in zip(areas, ys))
    )
    ag, qg, ig = moments(h)
    y0 = (qg + (n - 1) * As * h0) / (ag + (n - 1) * As)
    i0 = (
        ig
        + (n - 1) * sum(a * y * y for a, y in zip(areas, ys))
        - (ag + (n - 1) * As) * y0**2
    )
    w = i0 / (h - y0)
    a, q, i = moments(y0)
    s = a * y0 - q
    mcr = 2 * s * FTK / 1e6
    return {
        "xcr": x,
        "Icr": icr,
        "As": As,
        "h0": h0,
        "y0": y0,
        "I0": i0,
        "W": w,
        "S": s,
        "Mcr": mcr,
        "Bcr": EC * icr,
        "B0": 0.95 * EC * i0,
        "yc": x,
        "z": z,
        "steel": max(ys),
        "n": n,
    }


def mainbar(h, d, count):
    return [len(yb.ZMAIN) * area(d)] * count, list(yb.main_y(h, count))


def web_geometry(h, rows):
    # 先排十根腰筋，主筋占用区有四层及以上时另增一根贯通侧筋。
    y1 = yb.side_y()[0]
    y2 = min(yb.main_y(h, rows)) - 91
    num = max(10, int(np.ceil((y2 - y1) / 140)) + 1)
    return {
        "y1": y1,
        "y2": y2,
        "num": num + int(rows >= 4),
        "step": (y2 - y1) / (num - 1),
        "extra": 7,
    }


def torsion(b, h, t, A, h0, V, T, rows, sv=yb.DENSE):
    # 腹板、翼缘分别按 5.5.4、5.5.1，扭矩按 5.5.5 分配。
    Ww = b * b * (3 * h - b) / 6
    bf = min(yb.TRANS, b + 6 * t)
    Wf = t * t * (bf - b) / 2
    W = Ww + Wf
    Tw = T * Ww / W
    Tf = T * Wf / W
    beta = max(0.5, min(1.0, 1.5 / (1 + 0.5 * V * 1e3 * Ww / (Tw * 1e6 * b * h0))))
    bw = 2 * yb.HOOP_Z - OD[yb.HOOP_D]
    hw = h - yb.END_COVER_AXIS - yb.HOOP_Y - OD[yb.HOOP_D]
    side = web_geometry(h, rows)["num"]
    nta = side  # 端部附加网片的抗扭贡献不计
    av = area(yb.HOOP_D)
    Ast = 8 * area(16) + 2 * nta * area(8)
    ze = Ast * sv / (av * 2 * (bw + hw))
    rho = 2 * av / (b * sv)
    P = min(2.5, 100 * A / (b * h0))
    Vi = (
        0.5e-4
        * 1.1
        * (10 - 2 * beta)
        * b
        * h0
        * sqrt((2 + 0.6 * P) * sqrt(50) * rho * FS)
    )
    # 对全部剪扭比的下界再检查一次，剪力取 β=1、扭矩取 β=.5。
    Vu = Vi * 8 / (10 - 2 * beta)
    Tu = (
        0.5 * 0.35 * FTD * Ww + 1.2 * sqrt(min(1.7, ze)) * FS * av * bw * hw / sv
    ) / 1e6
    s0 = V * 1e3 / (b * h0) + T * 1e6 / W
    fu = 0.51 * sqrt(50)
    # 翼缘闭合箍，b 为基本矩形短边。按内皮围合的尺寸，不利用湿接缝增宽。
    bl = 2 * yb.DECK_Z - OD[yb.HOOP_D]
    hl = t - 2 * yb.DECK_Y - OD[yb.HOOP_D]
    al = 2 * 12 * area(16)
    sl = yb.DENSE * 2
    zf = al * sl / (av * 2 * (bl + hl))
    Tfu = (0.35 * FTD * Wf + 1.2 * sqrt(min(1.7, zf)) * FS * av * bl * hl / sl) / 1e6
    return {
        "Ww": Ww,
        "Wf": Wf,
        "bf": bf,
        "W": W,
        "Tw": Tw,
        "Tf": Tf,
        "beta": beta,
        "bw": bw,
        "hw": hw,
        "side": nta,
        "Ast": Ast,
        "ze": ze,
        "rho": rho,
        "P": P,
        "Vi": Vi,
        "Vu": Vu,
        "Tu": Tu,
        "s0": s0,
        "fu": fu,
        "bl": bl,
        "hl": hl,
        "al": al,
        "zf": zf,
        "Tfu": Tfu,
        "rho_f": 2 * av / (t * sl),
        "rho_smin": 0.055 * FCD / FS,
        "rho_lmin": 0.08 * FCD / FS + max(0.002, 0.45 * FTD / FS),
        "rho_w": (Ast + A) / (b * h),
        "rho_l": al / (bf * t),
        "bratio": b / (h - t),
    }


def assess(bridge, actions, d, rows):
    h, b, t, w = (round(v * 1000) for v in (bridge.h, bridge.b, bridge.t, bridge.pc))
    a, y = mainbar(h, d, rows)
    s = props(b, h, t, w, a, y)
    As, h0 = s["As"], s["h0"]
    m = flex(w, h0, As, b)
    c = crack(b, h0, As, d, yb.YBASE - d / 2, actions["Ms"], actions["Ml"], h - h0)
    # 保护层、筋位与材料截面不利组合用于筛选，非统计分位值。
    p = crack(
        b,
        h0 - TOL,
        As * 0.98,
        d,
        yb.YBASE - d / 2 + TOL,
        actions["Ms"] * 1.05,
        actions["Ml"] * 1.05,
        h - h0 + TOL,
    )
    t0 = torsion(b, h, t, As, h0, actions["V"], actions["T"], rows)
    toe = torsion(b, h, t, As, h0, actions["V"], actions["T"], rows, yb.TOE)
    top = flex(b, h - yb.UPPER_Y, 11 * area(16), b)
    mm = web_geometry(h, rows)
    gap = yb.PITCH - OD[d]
    cover = min(
        b / 2 - yb.HOOP_Z - OD[12] / 2,
        yb.END_COVER_AXIS - OD[12] / 2,
        yb.FLANGE_Y - OD[16] / 2,
    )
    volume = bridge.full[0] * LENGTH + 3 * bridge.point / RC
    mass = As * (SPAN + 2 * yb.PROLONG / 1000) * 0.00785
    pcweight = bridge.pre[0] * LENGTH * RC / 9.81
    # 显式设计目标。比较只包括随变量改变的指标，无供应商 EPD 时不输出工程总碳排。
    normal = m["Mu"] / actions["Md"]
    checks = {
        "顶厚": t >= max(140, h / 10),
        "净距": gap >= max(40, 1.25 * d) + 4,
        "保护层": cover >= 45,
        "腹板": t0["bratio"] >= 0.15 and (h - t) / b <= 15,
        "受弯": normal >= 1.15
        and m["x"] < min(0.53 * h0, t)
        and m["rho"] >= m["rho_min"],
        "负弯": top["Mu"] > actions["Mn"] and top["rho"] >= top["rho_min"],
        "裂缝": c["w"] <= 0.16 and p["w"] <= 0.18,
        "剪扭压应力": t0["s0"] <= 0.92 * t0["fu"],
        "抗剪": min(t0["Vu"], toe["Vu"]) >= actions["V"] * 1.10,
        "抗扭": min(t0["Tu"], toe["Tu"]) >= t0["Tw"] * 1.10
        and t0["Tfu"] >= 1.1 * t0["Tf"],
        "配箍": min(t0["rho"], t0["rho_f"]) >= t0["rho_smin"]
        and min(t0["ze"], t0["zf"], toe["ze"]) >= 0.6,
        "纵筋": min(t0["rho_w"], t0["rho_l"]) >= t0["rho_lmin"],
        "腰筋": mm["step"] >= 100 and 2 * mm["num"] * area(8) >= 0.001 * b * h,
        "起吊": pcweight <= 70,
    }
    return {
        "h": h,
        "b": b,
        "d": d,
        "rows": rows,
        "As": As,
        "h0": h0,
        "volume": volume,
        "mass": mass,
        "weight": pcweight,
        "cover": cover,
        "gap": gap,
        "Md": actions["Md"],
        "Mu": m["Mu"],
        "reserve": normal,
        "Ms": actions["Ms"],
        "w": c["w"],
        "w_plus": p["w"],
        "shear": min(t0["Vu"], toe["Vu"]) / actions["V"],
        "stress": t0["s0"] / t0["fu"],
        "zeta": t0["ze"],
        "side": mm["num"],
        "pitch": mm["step"],
        "accepted": all(checks.values()),
        "reasons": "、".join(k for k, v in checks.items() if not v),
    }


def compare():
    out = []
    for h in range(1700, 2201, 50):
        for bw in (400, 420, 440):
            b = Bridge(h / 1000, bw / 1000)
            # 首轮在较粗网格筛选，随后对最终候选全跨加密。
            d, *_ = survey(b, n=80, grid=0.05, full=False)
            for dia in (28, 32):
                for rows in (3, 4, 5):
                    out.append(assess(b, d, dia, rows))
    return out
