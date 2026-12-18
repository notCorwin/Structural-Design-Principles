"""专用构件计算。支座用材料参数与几何边界作试算，不假定具体厂牌或现场温度。"""

from __future__ import annotations

import itertools
from math import atan, cos, degrees, log, pi, sin, sqrt

import numpy as np
from scipy.sparse.linalg import LinearOperator, eigsh

import layout as yb
from analysis import (
    ALL,
    CROSS,
    EC,
    ES,
    ETA,
    FCD,
    FCK,
    FS,
    FTD,
    FTK,
    L,
    area,
    crack,
    export_csv,
    flex,
    web_geometry,
)
from grillage import (
    DEAD,
    GR,
    HARDWARE,
    LENGTH,
    PAVE,
    PK,
    QK,
    RC,
    SPAN,
    STEP,
    Mesh,
    Z,
    line,
)


def rigidity(s, m):
    r = min(1, (s["Mcr"] / max(abs(m), 1e-9)) ** 2)
    return 1 / (r / s["B0"] + (1 - r) / s["Bcr"])


def deflect(s, curves):
    # 每个截面采用两片内梁及各刚度工况的上包络。不把最大频遇值和恒载值直接相减。
    n = max(r["i"] for r in curves)
    x = np.linspace(0, L / 2, n + 1)
    a = {
        key: np.array(
            [
                max(0, *[r[key] for r in curves if r["i"] == i]) * 1.03
                for i in range(n + 1)
            ]
        )
        for key in ("G", "Qfreq", "Ms")
    }
    ms = a["G"] + a["Qfreq"]
    B = np.array([rigidity(s, v) for v in ms])

    def f(m, stiff):
        return np.trapezoid(x * m * 1e6 * ETA / stiff, x)

    g = f(a["G"], B)
    q = f(a["Qfreq"], B)
    gf = f(a["G"], s["Bcr"])
    qf = f(a["Qfreq"], s["Bcr"])
    # 取恒定全裂刚度且按独立弯矩上界包络，作为斜率筛查。
    ag = np.trapezoid(a["G"] * 1e6 * ETA / s["Bcr"], x)
    aq = np.trapezoid(a["Qfreq"] * 1e6 * ETA / s["Bcr"], x)
    export_csv(
        "E07-挠度积分",
        [
            {
                "u_mm": x[i],
                "G": a["G"][i],
                "Q": a["Qfreq"][i],
                "Ms": a["Ms"][i],
                "Mupper": ms[i],
                "B": B[i],
                "Bcr": s["Bcr"],
            }
            for i in range(n + 1)
        ],
    )
    return {
        "g": g,
        "q": q,
        "total": g + q,
        "cam": g + 0.5 * q if g + q > L / 1600 else 0.0,
        "fullg": gf,
        "fullq": qf,
        "lim": L / 600,
        "trigger": L / 1600,
        "ag": ag,
        "aq": aq,
        "Bmin": B.min(),
        "Mupper": ms.max(),
        "Mlive": a["Qfreq"].max(),
    }


def modal(b):
    """独立求解简化竖向模态。竖向质量集总于梁线，转角静力凝聚。"""
    m = Mesh(b, 80)
    K, _, _fixed, free, lu = m.system
    weight = np.array([b.g1 + DEAD[3 * j] for j in range(6)])
    # 附属构造质量横向按静力等效力分配，忽略质量偏心的转动惯量。
    M = m.w[:, None] * weight[None, :]
    for i in m.ribs:
        M[i + m.ne, :] += b.point * np.array(
            [0.5, 1, 1, 1, 1, 0.5]
        ) + HARDWARE * np.array([1, 0, 0, 0, 0, 1])
    sqrtm = np.sqrt(M.ravel() / 9.81)
    if not np.all(sqrtm > 0):
        raise ArithmeticError

    def op(v):
        rhs = np.zeros(K.shape[0])
        rhs[::3] = sqrtm * v
        d = np.zeros_like(rhs)
        d[free] = lu.solve(rhs[free])
        return d[::3] * sqrtm

    a = LinearOperator((len(sqrtm), len(sqrtm)), matvec=op, dtype="d")
    lam, u = eigsh(
        a, k=4, which="LM", tol=1e-9, v0=np.sin(np.arange(len(sqrtm)) * 1.873 + 1)
    )
    freq = (0.5 / pi / np.sqrt(lam))[::-1]
    vec = u[:, -1] / sqrtm
    shape = vec.reshape(-1, 6)
    shape /= shape[40 + m.ne, 2]
    export_csv(
        "E08-竖向一阶振型",
        [
            dict(x=x, **{f"G{j + 1}": shape[i, j] for j in range(6)})
            for i, x in enumerate(m.x)
        ],
    )
    return {
        "f": b.frequency,
        "mu": b.raw_impact,
        "fm": freq,
        "mu1": 0.1767 * log(freq[0]) - 0.0157,
        "weight": M.sum(),
        "error": abs(M.sum() - b.weight * 6 * LENGTH),
        "norm": shape[40 + m.ne],
    }


def thermal(b):
    # D60 图 4.3.12：正梯度由三折线给出，反温差乘 −0.5。
    a, yc, i = b.full

    def T(y):
        return np.interp(y, [0, 0.1, 0.4, b.h], [14, 5.5, 0, 0])

    def w(y):
        return STEP if y < b.t else b.b

    ys = sorted({0, 0.1, b.t, 0.4, b.h})
    vals = []
    for l, r in itertools.pairwise(ys):
        for f in (-1, 1):
            y = (r + l + f * (r - l) / sqrt(3)) / 2
            vals.append([w(y) * (r - l) / 2, y, T(y)])
    da, yy, tt = np.array(vals).T
    mean = da @ tt / a
    grad = (da * (yy - yc)) @ tt / i
    k = grad * 1e-5

    def stress(y):
        return EC * 1e-5 * (mean + grad * (y - yc) - T(y))

    stresses = [stress(y) for y in ys]
    # 正号为拉力。线性热应变分量自由伸长与转动，剩余为自平衡应力。
    return {
        "ys": ys,
        "sp": stresses,
        "sn": [-0.5 * s for s in stresses],
        "mean": mean,
        "grad": grad,
        "k": k,
        "rot": abs(k) * SPAN / 2,
        "camber": abs(k) * SPAN**2 / 8 * 1e3,
        "eqN": abs(da @ stress(yy)) * 1e3,
        "eqM": abs((da * (yy - yc)) @ stress(yy)) * 1e3,
        "tension": max(max(stresses), -0.5 * min(stresses)),
    }


def wheel_envelope(l, bw, what, step=0.001):
    """车轮在横向板带平移，按轮迹进入板内的实际长度分段。
    两车最近轮迹间距1.3 m，同车1.8 m。相邻第3个轮迹距首轮至少3.1 m。
    本截面 a_max < 1.4 m，纵向相邻后轴分布宽度没有重叠。
    """
    normal = max(0.4 + l / 3, 2 * l / 3)
    support = 0.4 + bw
    if normal >= 1.4 or l + 0.8 >= 3.1:
        raise ValueError("需叠加更多轮迹")
    found = []
    for tag, d, scale in [("单车道", 1.8, 1.2), ("相邻车道", 1.3, 1.0)]:
        center = np.arange(-d - 0.4, l + 0.4 + step * 0.5, step)
        z = np.stack([center, center + d])
        lo = np.clip(z - 0.4, 0, l)
        hi = np.clip(z + 0.4, 0, l)
        a = np.minimum(normal, support + 2 * np.maximum(0, np.minimum(z, l - z)))
        q = scale * 70 / (0.8 * a)
        reaction = np.sum(q * (hi - lo) * (1 - (hi + lo) / (2 * l)), axis=0)
        if what == "V":
            f = reaction
            x = np.zeros_like(f)
        else:
            # 截面剪力为零处即最大正弯矩。搜索覆盖全部截面，不限制峰值正好在跨中。
            left = np.zeros_like(reaction)
            right = left + l
            for _ in range(32):
                x = (left + right) / 2
                v = reaction - (
                    q * (np.maximum(x - lo, 0) - np.maximum(x - hi, 0))
                ).sum(axis=0)
                left = np.where(v > 0, x, left)
                right = np.where(v <= 0, x, right)
            f = reaction * x - 0.5 * (
                q * (np.maximum(x - lo, 0) ** 2 - np.maximum(x - hi, 0) ** 2)
            ).sum(axis=0)
        k = int(f.argmax())
        found.append(
            {
                "tag": tag,
                "kind": what,
                "l": l,
                "scale": scale,
                "d": d,
                "z1": z[0, k],
                "z2": z[1, k],
                "a1": a[0, k],
                "a2": a[1, k],
                "x": x[k],
                "v": f[k],
            }
        )
    return found


def deck(b):
    # 桥面按跨内一般区段单向板，轮载已包含单车道系数。荷载不利处按下限配筋。
    ls = STEP - b.b
    lm = min(STEP, ls + b.t)
    h0 = b.t * 1000 - yb.FLANGE_Y
    g = RC * b.t + PAVE
    mom = wheel_envelope(lm, b.t, "M")
    shear = wheel_envelope(ls, b.t, "V")
    fine = wheel_envelope(lm, b.t, "M", 0.0005) + wheel_envelope(ls, b.t, "V", 0.0005)
    err = max(abs(f["v"] - r["v"]) for f, r in zip(fine, mom + shear))
    q = max(r["v"] for r in fine[:2]) * 1.02
    v = max(r["v"] for r in fine[2:]) * 1.02
    mg = g * lm**2 / 8
    vg = g * ls / 2
    md = GR * (1.2 * mg + 1.8 * 1.3 * q)
    vd = GR * (1.2 * vg + 1.8 * 1.3 * v)
    # 一侧伸出 U 筋 @196；腹板上双向交替伸出，横筋共 @98。
    az = area(16) * 1000 / (2 * yb.DENSE)
    plus = flex(1000, h0, az, 1000)
    minus = flex(1000, h0, 2 * az, 1000)
    wp = crack(
        1000,
        h0,
        az,
        16,
        yb.FLANGE_Y - 8,
        0.5 * (mg + 0.7 * q),
        0.5 * (mg + 0.4 * q),
        yb.FLANGE_Y,
        True,
    )
    wn = crack(
        1000,
        h0,
        2 * az,
        16,
        yb.FLANGE_Y - 8,
        0.7 * (mg + 0.7 * q),
        0.7 * (mg + 0.4 * q),
        yb.FLANGE_Y,
        True,
    )
    Vu = 1.25 * 0.5e-3 * FTD * 1000 * h0
    # 内区单轮抗冲切，故意不用铺装扩散扩大有效周长。
    um = 2 * (200 + 600 + 2 * h0)
    pu = 0.7 * FTD * um * h0 / 1000
    pd = GR * (1.8 * 1.3 * 70 * 1.2 + 1.2 * g * (0.2 + h0 / 1000) * (0.6 + h0 / 1000))
    # U 筋搭接核心。中线伸至距对面预制边 48。
    r = b.t * 500 - yb.FLANGE_Y
    gap = b.gap * 1000
    reach = gap - yb.TIP_ALLOWANCE
    lap = 2 * reach - gap
    straight = lap - 2 * r
    # 湿接缝单侧界面，承载不取混凝土黏结的简化剪摩擦需求。
    # 仅反算所需系数，留给界面试件，不能以此宣称承载力。
    mu_needed = vd * 1000 / (2 * az * FS)
    return {
        "lm": lm,
        "ls": ls,
        "g": g,
        "mg": mg,
        "vg": vg,
        "q": q,
        "v": v,
        "md": md,
        "vd": vd,
        "plus": plus,
        "minus": minus,
        "wp": wp,
        "wn": wn,
        "vu": Vu,
        "pd": pd,
        "pu": pu,
        "um": um,
        "gap": gap,
        "r": r,
        "reach": reach,
        "lap": lap,
        "straight": straight,
        "min_overlap": max(240, 3 * r),
        "coarse": mom + shear,
        "fine": fine,
        "err": err,
        "mu_needed": mu_needed,
        "stress": vd / (b.t * 1000),
        "anch": 2 * b.pc * 500 - 50,
        "rebar": az,
        "core": 8 * area(16),
        "h0": h0,
    }


def lift(b, sec, neg):
    # 单梁起运采用兜底横抬梁和两端等效竖向悬吊。预制断面、自重与悬臂同解。
    q = b.pre[0] * RC

    def scenario(a, k, extra=0.0):
        span = LENGTH - 2 * a
        qd = q * k + extra
        mp = qd * (span**2 / 8 - a * a / 2)
        mn = qd * a * a / 2
        V = qd * span / 2
        R = qd * LENGTH / 2

        def stress(m, p):
            return m * 1e6 * p["xcr"] / p["Icr"], m * 1e6 * p["n"] * (
                p["steel"] - p["xcr"]
            ) / p["Icr"]

        cp, sp = stress(mp, sec)
        cn, sn = stress(mn, neg)
        return {
            "a": a,
            "k": k,
            "wd": qd,
            "span": span,
            "mp": mp,
            "mn": mn,
            "V": V,
            "R": R,
            "cp": cp,
            "sp": sp,
            "cn": cn,
            "sn": sn,
            "tau": V * 1000 / (b.b * 1000 * min(sec["z"], neg["z"])),
            "pad": R * 1000 / (350 * 400),
        }

    cases = [
        scenario(a, k)
        for a, k in [
            (0.56, 1),
            (0.56, 1.2),
            (0.51, 1.2),
            (0.61, 1.2),
            (1.2, 1.2),
            (1.5, 1.2),
        ]
    ]
    # 封缝模板、施工活载为方案预留，按2.5kPa叠加横隔梁全重，计1.2G+1.4Q。
    mg = b.steel_stages(SPAN / 2)[0]
    mq = 2.5 * STEP * SPAN**2 / 8
    mp = mg + mq
    r = mp * 1e6 / sec["Icr"]
    sc = sec["xcr"] * r
    ss = sec["n"] * (sec["steel"] - sec["xcr"]) * r
    Rmax = max(v["R"] for v in cases)
    return {
        "cases": cases,
        "q": q,
        "weight": q * LENGTH,
        "Rmax": Rmax,
        "sc": max(v["cp"] for v in cases),
        "ss": max(v["sp"] for v in cases),
        "tc": 0.8 * FCK,
        "ts": 0.75 * 400,
        "tshear": 0.25 * FTK,
        "tie": 2 * area(12) * 0.75 * 400 / (b.b * 1000 * yb.TOE),
        "wetG": mg,
        "wetQ": mq,
        "wetMd": GR * (1.2 * mg + 1.4 * mq),
        "wetSc": sc,
        "wetSs": ss,
        "rig": 1.10 * Rmax,
        "saddle": 1.10 * Rmax * 1000 / (350 * 400),
    }


def fatigue(b, sec):
    """D60 模型 III 单车移动，车距2.0 m，无附加动载。输出截面钢筋应力范围，未套用 S-N。"""
    out = []
    axes = np.array([0, 1.2, 7.2, 8.4])
    for name, kw in (CROSS[0], CROSS[3], CROSS[5]):
        mesh = Mesh(b, 160, **kw)
        centers = np.linspace(-2.75, 2.75, 111)
        ps = np.stack([0.5 * (line(z - 1) + line(z + 1)) for z in centers])
        # 分段线性影响线的峰谷发生在某一轴恰好越过折点时。
        leading = np.unique((mesh.x[:, None] + axes).ravel())
        for j in (1, 2):
            for i in (40, 70, 75, 80):
                g = mesh.influence([("M", i, j)])[0]
                mv = np.zeros((len(leading), 18))
                for ax in axes:
                    for k in range(18):
                        mv[:, k] += 120 * np.interp(
                            leading - ax, mesh.x, g[:, k], left=0, right=0
                        )
                m = mv @ ps.T
                hi = np.maximum(0, m.max(axis=0))
                lo = np.minimum(0, m.min(axis=0))
                r = int((hi - lo).argmax())
                ds = (
                    (hi[r] - lo[r])
                    * 1e6
                    * sec["n"]
                    * (sec["steel"] - sec["xcr"])
                    / sec["Icr"]
                )
                out.append(
                    {
                        "case": name,
                        "j": j + 1,
                        "u": SPAN * i / mesh.n,
                        "z": centers[r],
                        "max": hi[r],
                        "min": lo[r],
                        "range": hi[r] - lo[r],
                        "ds": ds,
                    }
                )
    export_csv("E09-单车应力幅", out)
    return max(out, key=lambda r: r["ds"])


def drying(b):
    """附录 C，龄期用于参数比较。对覆面前后有效周长取两种边界。"""
    rows = []
    for rh in (0.5, 0.65, 0.8, 0.9):
        for width, ar, u in [
            ("预制", b.pre[0], 2 * (b.pc + b.h)),
            ("成桥", b.full[0], STEP + 2 * (b.h - b.t)),
        ]:
            hv = 2 * ar / u * 1000
            fcm = 0.8 * 50 + 8
            eps0 = (160 + 10 * 5 * (9 - fcm / 10)) * 1e-6 * 1.55 * (1 - rh**3)

            def eps(t, eps0=eps0, hv=hv):
                return eps0 * sqrt((t - 7) / (350 * (hv / 100) ** 2 + t - 7))

            for t0 in (28, 60, 90):
                phi0 = (
                    (1 + (1 - rh) / (0.46 * (hv / 100) ** (1 / 3)))
                    * 5.3
                    / sqrt(fcm / 10)
                    / (0.1 + t0**0.2)
                )
                beta = min(1500, 150 * (1 + (1.2 * rh) ** 18) * hv / 100 + 250)

                def creep(t, beta=beta, phi0=phi0, t0=t0):
                    return phi0 * ((t - t0) / (beta + t - t0)) ** 0.3

                for t in (180, 365, 3650, 36525):
                    rows.append(
                        {
                            "rh": rh,
                            "section": width,
                            "h": hv,
                            "day": t,
                            "t0": t0,
                            "phi": creep(t),
                            "eps": eps(t),
                            "remain": eps(t) - eps(t0),
                            "dl": (eps(t) - eps(t0)) * L,
                        }
                    )
    export_csv("E10-收缩徐变", rows)
    return {
        "bound": max(rows, key=lambda r: r["dl"]),
        "ref": next(
            r
            for r in rows
            if r["rh"] == 0.65
            and r["section"] == "成桥"
            and r["t0"] == 28
            and r["day"] == 36525
        ),
        "maxphi": max(r["phi"] for r in rows),
    }


def bearings(b, sh, th, df):
    rows = []
    for tag, kw in ALL:
        m = Mesh(b, 160, grid=0.025, **kw)
        eff = list(m.effects([("R", 0, j) for j in range(3)]))
        for j in range(3):
            p, q = eff[2 * j : 2 * j + 2]
            rows.append(
                {
                    "case": tag,
                    "j": j + 1,
                    "dead": p["dead"],
                    "car": p["car"],
                    "impact": p["qi"],
                    "walk": p["walk"],
                    "high": p["dead"] + p["qi"] + p["walk"],
                    "low": -q["dead"] - q["qi"] - q["walk"],
                    "uls": p["uls"],
                    "ulslow": -q["uls"],
                    "rhalf": p["dead"] + 0.5 * p["qi"],
                    "half_min": p["dead"] - 0.5 * q["qi"],
                }
            )
    export_csv("E11-支座反力", rows)
    inside = [r for r in rows if r["j"] != 1]
    rk = max(r["high"] for r in inside) * 1.05
    rmin = min(r["low"] for r in inside) * 0.95
    r0 = min(r["dead"] for r in inside) * 0.95
    # 未指定厂家，以试算值反求试验参数范围。数值单位 N、mm、MPa。
    pad = yb.PAD
    la, lb, te = pad.long, pad.wide, pad.te
    ae = pad.ae
    ag = la * lb
    g = pad.shear
    eb = pad.eb
    e = pad.e
    angle = df["ag"] + df["aq"] + th["rot"] + 0.00035
    # 最大斜率与最低标准反力单独取不利值，进一步采用纵向全长伸缩。
    deltaT = 35 * 1e-5 * L
    deltaS = sh["bound"]["dl"]
    lever = b.h * 1000 - b.full[1] * 1000
    deltaA = angle * lever
    du = deltaT + deltaS + deltaA + 2
    dz = (deltaT + deltaS) * abs(Z[0]) / SPAN + 2
    free = np.hypot(du, dz)
    brake = 2 * max(165, 0.1 * (QK * LENGTH + PK))
    fb = 1.25 * brake / 12
    plus = free + fb * 1e3 * te / (g * ag)
    pmax = rk * 1000 / ae
    pmin = rmin * 1000 / ae
    small = pmin * te * (1 / e + 1 / eb)
    large = pmax * te * (1 / e + 1 / eb)
    opening = angle * la / 2
    emax = 1 / (opening / (pmin * te) - 1 / eb)
    emin = 1 / (0.07 / pmax - 1 / eb)
    # 对制动前后统一按最小自重反力作防滑下界，不依赖某一辆车恰好压在本支座。
    rhalf = min(r["half_min"] for r in inside) * 0.95
    fr = 0.30 * min(r0, rhalf)
    slip = 1.4 * g * ag * free / te / 1000
    g_hi = (fr - fb) * 1e3 * te / (1.4 * ag * free)
    g_lo = (
        fb * 1e3 * te / (ag * (te / 1.43 - free)) if te / 1.43 > free else float("inf")
    )
    plate = 1.3 * pmax * (15 + 15) / (0.65 * 235)
    return {
        "rk": rk,
        "rmin": rmin,
        "r0": r0,
        "rhalf": rhalf,
        "edge": min(r["ulslow"] for r in rows),
        "la": la,
        "lb": lb,
        "ae": ae,
        "ag": ag,
        "te": te,
        "eb": eb,
        "e": e,
        "angle": angle,
        "du": du,
        "dz": dz,
        "deltaT": deltaT,
        "deltaS": deltaS,
        "lever": lever,
        "deltaA": deltaA,
        "free": free,
        "brake": brake,
        "fb": fb,
        "plus": plus,
        "pmax": pmax,
        "pmin": pmin,
        "small": small,
        "large": large,
        "opening": opening,
        "emax": emax,
        "emin": emin,
        "fr": fr,
        "slip": slip,
        "slip2": slip + fb,
        "g_hi": g_hi,
        "g_lo": g_lo,
        "plate": plate,
        "required": max(2 * free, 1.43 * plus, la / 10),
        "stability": la / 5,
        "maxpress": 0.07 * te,
        "umin": min(r["ulslow"] for r in inside),
        "travel": 2 * free,
        "clear": 40 - 2 * (deltaT + deltaA + 2),
        "shorts": [r for r in rows if r["case"] == "基准"],
    }


def end_node(b, actions, sec, rows, brg):
    """支承下节点 CCT、上节点 CCC，腹板内取净承压宽。"""
    h, bw = 1000 * b.h, 1000 * b.b
    R = actions["R"]
    run = h / 2
    hs = 200.0
    z = sec["h0"] - hs / 2
    theta = atan(z / run)
    tension = R * run / z
    strut = R / sin(theta)
    length = brg["la"] - yb.PAD.reduce
    width = brg["lb"] - yb.PAD.reduce
    ha = 2 * (h - sec["h0"])
    w1 = length * sin(theta) + ha * cos(theta)
    w2 = length * sin(theta) + hs * cos(theta)
    eps = tension * 1e3 / (sec["As"] * ES)

    def stress(eps):
        return (
            min(0.85, 1 / (0.8 + 170 * (eps + (eps + 0.002) * (run / z) ** 2)))
            * 1.3
            * FCD
        )

    node1 = 0.75 * 1.3 * FCD
    node2 = 0.85 * 1.3 * FCD
    contacts = []
    for name, cap, d, force in [
        ("下承压面", node1, length, R),
        ("下水平拉杆", node1, ha, tension),
        ("下斜面", node1, w1, strut),
        ("上等效面", node2, length, R),
        ("上水平压杆", node2, hs, tension),
        ("上斜面", node2, w2, strut),
    ]:
        contacts.append(
            {
                "name": name,
                "cap": cap,
                "d": d,
                "force": force,
                "sigma": force * 1000 / (width * d),
            }
        )
    side = web_geometry(h, rows)
    Ah = 2 * (side["num"] * area(8) + side["extra"] * area(12))
    n = 4 * rows
    la = yb.PROLONG - length / 2
    return {
        "R": R,
        "run": run,
        "hs": hs,
        "z": z,
        "theta": degrees(theta),
        "tension": tension,
        "strut": strut,
        "length": length,
        "width": width,
        "w1": w1,
        "w2": w2,
        "ha": ha,
        "eps": eps,
        "fce": stress(eps),
        "fmin": stress(FS / ES),
        "cs": stress(FS / ES) * min(w1, w2) * width / 1000,
        "rt": sec["As"] * FS / 1000,
        "contacts": contacts,
        "worst": max(r["sigma"] / r["cap"] for r in contacts),
        "Ah": Ah,
        "ph": Ah / (bw * h),
        "pv": 2 * area(12) / (bw * yb.TOE),
        "la": la,
        "bond": tension * 1000 / (n * pi * yb.DMAIN * la),
        "bond_ref": FS / (4 * 30),
        "area": width * length,
        "pc": R * 1000 / (width * length),
        "compare": 0.9 * FCD * width * length / 1000,
    }


def anchor(b, mu, curves):
    positive = [r for r in curves if r["Md"] > 0]
    # 验证进入完整 30d 锚固前的弯矩量级。等效锚固需求比是复核指标，非锚固验收方法。
    ls = 30 * yb.DMAIN
    worst = max(
        positive, key=lambda r: 1.03 * r["Md"] / mu * ls / (r["x"] * 1e3 + yb.PROLONG)
    )
    return {
        "ls": ls,
        "full": ls - yb.PROLONG,
        "datum": worst["x"] * 1e3,
        "demand": 1.03 * worst["Md"],
        "length": worst["x"] * 1e3 + yb.PROLONG,
        "ratio": 1.03 * worst["Md"] / mu * ls / (worst["x"] * 1e3 + yb.PROLONG),
        "available": yb.PROLONG - 10 * yb.DMAIN,
    }
