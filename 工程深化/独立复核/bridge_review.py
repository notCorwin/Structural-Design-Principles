"""E 方案独立梁格校算。按能量对曲率、扭转率作数值积分。不导入设计求解器。

按每个荷载基向量正向求位移，再以三次多项式的导数恢复每个内力。
移动荷载按两条轮迹投影。双车道最大值用左侧前缀最大值求取。
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from itertools import pairwise
from math import ceil, log, pi, sqrt, tanh

import numpy as np
from scipy.linalg import cho_solve_banded, cholesky_banded
from sources import DES, data, match, need

EL = 32.775e6
GL = 0.4 * EL
L = 18.84
AH = 0.56
P = 2.1
X0 = np.array([-0.56, -0.464, -0.368, -0.272, -0.176, -0.088])
X = np.r_[X0, np.linspace(0, L, 161), L - X0[::-1]]
DZ = np.arange(6) * P - 5.25
N = len(X)
NL = len(X0)
Q = 18 * N
W = np.zeros(N)
W[:-1] += np.diff(X) / 2
W[1:] += np.diff(X) / 2
SUPPORT = np.array([18 * i + 3 * j for i in (NL, NL + 160) for j in range(6)])
# 每个横断面六个单位竖力和六个单位横向弯矩
BASIS = np.flatnonzero(np.arange(Q) % 3 != 1)
A1, A2 = 2.10 * 0.28, 0.42 * 1.62
YL = (A1 * 0.14 + A2 * 1.09) / (A1 + A2)
IL = A1 * ((YL - 0.14) ** 2 + 0.28**2 / 12) + A2 * ((YL - 1.09) ** 2 + 1.62**2 / 12)
RIB = 0.32 * 1.25 * 1.68 * 27
GD = (A1 + A2) * 27
WT = GD + 2.1 * 2.4 + 4 + (5 * RIB + 4) / 2 / 19.96
FREQ = pi / (2 * L**2) * sqrt(EL * IL * 9.81 / WT)
DYN = ceil(100 * (0.1767 * log(FREQ) - 0.0157)) / 100
PK = 260 + 2 * L
QK = 10.5
KINDS = ("Md", "Ms", "Ml", "Mn", "Msn", "Mln", "V", "T", "R", "Rmin")
MULT = (1.03, 1.03, 1.03, 1.05, 1.05, 1.05, 1.05, 1.10, 1.05, 1.0)


@lru_cache(None)
def jrect(a, b):
    # Saint-Venant 矩形精确解，奇次级数保留 150 项。
    return a * b**3 / 3 - 64 * b**4 / pi**5 * sum(
        tanh(n * pi * a / (2 * b)) / n**5 for n in range(1, 300, 2)
    )


@lru_cache(None)
def integrate(d):
    # 在左端建立局部坐标 0..d，求端部位移与转角到四个多项式系数的线性变换。
    U = np.linalg.inv(
        [[1, 0, 0, 0], [0, 1, 0, 0], [1, d, d * d, d**3], [0, 1, 2 * d, 3 * d * d]]
    )
    curve = np.zeros((4, 4))
    for xi in (0.5 - 0.5 / sqrt(3), 0.5 + 0.5 / sqrt(3)):
        dd = np.array([0, 0, 2, 6 * d * xi]) @ U
        curve += d / 2 * np.outer(dd, dd)
    rot = np.array([-1 / d, 1 / d])
    bend = np.array([0, 1, 3, 4])
    twist = np.array([2, 5])
    km = np.zeros((6, 6))
    kt = km.copy()
    km[np.ix_(bend, bend)] = curve
    kt[np.ix_(twist, twist)] = np.outer(rot, rot) * d
    return km, kt


def direct(c):
    # 下三角对称带状存储，竖向约束仅清除行列和 RHS，非零弹簧保留支座自由度。
    half = 20
    K = np.zeros((half + 1, Q))
    spring = float(c["spring"])
    EI = IL * EL * float(c["beam"])
    GJ = (jrect(1.62, 0.42) + P * 0.28**3 / 6) * GL * float(c["twist"])
    u, v = np.tril_indices(6)

    def put(ids, local):
        lo = ids[u]
        hi = ids[v]
        K[abs(lo - hi), np.minimum(lo, hi)] += local[u, v]

    for i, s in enumerate(W):
        rib = i in (4, 86, N - 5)
        it = (s * 0.28**3 + (0.32 * 1.25**3 if rib else 0)) / 12
        jt = s * 0.28**3 / 6 + (jrect(1.25, 0.32) if rib else 0)
        kt = (
            it * EL * integrate(P)[0] + jt * GL * float(c["twist"]) * integrate(P)[1]
        ) * float(c["cross"])
        for j in range(5):
            put(18 * i + 3 * j + np.array([0, 2, 1, 3, 5, 4]), kt)
        if i == N - 1:
            continue
        bm, tm = integrate(round(X[i + 1] - X[i], 10))
        kl = bm * EI + tm * GJ
        for j in range(6):
            put(18 * i + 3 * j + np.array([0, 1, 2, 18, 19, 20]), kl)
    # 两个支点的原始平衡方程。
    pos = np.arange(-half, half + 1)
    where = SUPPORT[:, None] + pos
    weights = K[abs(pos)[None, :], np.minimum(where, SUPPORT[:, None])]
    if not spring:
        K[abs(pos)[None, :], np.minimum(where, SUPPORT[:, None])] = 0.0
        K[0, SUPPORT] = 1.0
    else:
        K[0, SUPPORT] += spring
    chol = cholesky_banded(K, lower=True)
    rhs = np.zeros((Q, len(BASIS)), order="F")
    rhs[BASIS, np.arange(len(BASIS))] = 1.0
    if not spring:
        rhs[SUPPORT, :] = 0.0
    sol = cho_solve_banded((chol, True), rhs, overwrite_b=True)
    reactions = np.zeros((12, len(BASIS)))
    for j in range(12):
        reactions[j, :] = (BASIS == SUPPORT[j]).astype(float) - weights[j] @ sol[
            where[j], :
        ]
    eq = np.max(abs(reactions.sum(axis=0) - (BASIS % 3 == 0)))
    eq = max(
        eq,
        np.max(abs(reactions[6:].sum(axis=0) - (BASIS % 3 == 0) * X[BASIS // 18] / L)),
    )
    if spring:
        eq = max(eq, np.max(abs(spring * sol[SUPPORT] - reactions)))
    need(eq < 2.0e-5, ("整体平衡", eq))
    sol = sol.reshape(N, 6, 3, -1)
    error = 0.0

    def responses():
        nonlocal error
        for j in (1, 2):
            yield ("R", 0, j + 1), reactions[j]
            for i in range(NL + 81):
                for left in [False, True] if i else [False]:
                    k = i - int(left)
                    d = X[k + 1] - X[k]
                    w, p, t = sol[k, j]
                    w1, p1, t1 = sol[k + 1, j]
                    # w(u) = w + p u + B u² + A u³，恢复切口场量。
                    a = (p + p1 - 2 * (w1 - w) / d) / d**2
                    b = (3 * (w1 - w) / d - 2 * p - p1) / d
                    val = (
                        -EI * (2 * b + (6 * d * a if left else 0)),
                        -6 * EI * a,
                        GJ * (t1 - t) / d,
                    )
                    for name, out in zip("MVT", val):
                        yield (name + ("-" if left else ""), i - NL, j + 1), out

    ids, resp = zip(*responses())
    return ids, np.stack(resp).reshape(len(ids), N, 12), float(eq)


def transverse(z, cubic=True):
    r = np.zeros(12)
    j = int(np.searchsorted(DZ, z, side="right") - 1)
    if j < 0 or j >= 5:
        k = 0 if j < 0 else 5
        r[2 * k] = 1
        r[2 * k + 1] = z - DZ[k]
    elif cubic:
        x = z - DZ[j]
        U = np.linalg.inv(
            [[1, 0, 0, 0], [0, 1, 0, 0], [1, P, P**2, P**3], [0, 1, 2 * P, 3 * P**2]]
        )
        r[2 * j : 2 * j + 4] = np.array([1, x, x * x, x**3]) @ U
    else:
        r[2 * j] = (DZ[j + 1] - z) / P
        r[2 * j + 2] = 1 - r[2 * j]
    need(
        abs(sum(r[::2]) - 1) < 1.0e-11
        and abs(r[::2] @ DZ + sum(r[1::2]) - z) < 1.0e-11,
        "横向传力",
    )
    return r


def patch(a, b):
    # 三点辛普森，逐个横向单元积分。
    return sum(
        (transverse(x) + 4 * transverse((x + y) / 2) + transverse(y)) * ((y - x) / 6)
        for x, y in pairwise([a, *[z for z in DZ if a < z < b], b])
    )


PAVING = 2.4 * patch(-6.3, 6.3) + sum(
    8 * transverse(t * 4.475) + 3 * transverse(t * 5.45) + transverse(t * 6.25)
    for t in (-1, 1)
)
WALK = np.column_stack([patch(-6.2, -4.7), patch(4.7, 6.2)]) * 3.45
TRACKS = np.arange(-114, 115) / 40
LANES = {
    kind: np.column_stack(
        [0.5 * (transverse(z - 0.9, kind) + transverse(z + 0.9, kind)) for z in TRACKS]
    )
    for kind in [True, False]
}


def first_stage(key):
    mode, i, _j = key
    x = X[i + NL]
    force = GD * 19.96 / 2 + 1.5 * RIB
    if mode == "R":
        return force
    if mode[0] == "T":
        return 0.0
    # 按截面左侧的均布荷载和横隔分配重累加。右支点不在半跨校核区。
    items = [(-0.176, -RIB), (0, force), (L / 2, -RIB)]
    if mode[0] == "M":
        return sum(max(0.0, x - a) * q for a, q in items) - GD * (x + 0.56) ** 2 / 2
    return sum(
        q for a, q in items if x - a > (1.0e-7 if mode.endswith("-") else -1.0e-7)
    ) - GD * (x + 0.56)


def vehicles(ids, resp, case, records):
    lanes = LANES[bool(int(case["cubic"]))]
    for start in range(0, len(ids), 20):
        m = resp[start : start + 20]
        keys = ids[start : start + 20]
        live = m @ lanes
        walk = m @ WALK
        second = (m @ PAVING) @ W
        first = np.asarray([first_stage(key) for key in keys])
        factor = (
            PK
            * np.asarray([1.2 if mode[0] in "VR" else 1.0 for mode, i, j in keys])[
                :, None
            ]
        )
        for sign in (1, -1):
            lane = np.maximum(sign * live, 0)
            q = QK * (W @ lane)
            p = factor * lane.max(axis=1)
            crowd = np.maximum(sign * walk, 0).sum(axis=2) @ W
            value = p + q
            one = 1.2 * value.max(axis=1)
            # 两车道相距 124 个网格或以上，前缀最优避免逐对比较。
            two = (np.maximum.accumulate(value[:, :-124], axis=1) + value[:, 124:]).max(
                axis=1
            )
            optimum = np.maximum(one, two)
            for i, key in enumerate(keys):
                rec = records[(*key, sign)]
                idx = [round(float(t) * 40) + 114 for t in rec["z"].split("|")]
                xx = [float(t) for t in rec["xp"].split("|")]
                need(
                    len(idx) == len(xx)
                    and 1 <= len(idx) <= 2
                    and min(idx) >= 0
                    and max(idx) <= 228
                    and (len(idx) == 1 or idx[1] - idx[0] >= 124),
                    "车道间距",
                )
                zfactor = 1.2 if len(idx) == 1 else 1.0
                point = 0.0
                for j, xp in zip(idx, xx):
                    u = int(np.argmin(abs(X - xp)))
                    need(abs(X[u] - xp) < 1.0e-6, "车位不在网格上")
                    point += zfactor * factor[i, 0] * lane[i, u, j]
                udl = zfactor * q[i, idx].sum()
                g0 = sign * first[i]
                g1 = sign * second[i]
                person = crowd[i]
                car = optimum[i]
                imp = car * (1 + DYN)
                # 展开汽车和人群分别主导的两种组合。
                uls = 1.1 * (
                    g0
                    + g1
                    + 0.2 * (max(g0, 0) + max(g1, 0))
                    + 1.4 * max(imp + 0.75 * person, person + 0.75 * imp)
                )
                yield (
                    (*key, sign),
                    {
                        "g1": g0,
                        "g2": g1,
                        "dead": g0 + g1,
                        "car": car,
                        "one": one[i],
                        "two": two[i],
                        "udl": udl,
                        "point": point,
                        "walk": person,
                        "qi": imp,
                        "uls": uls,
                        "ms": g0 + g1 + 0.7 * car + 0.4 * person,
                        "ml": g0 + g1 + 0.4 * (car + person),
                    },
                )


def leading(rows):
    sel = {}
    for metric in KINDS:
        sign = (
            1
            if metric in ("Md", "Ms", "Ml", "R")
            else -1
            if metric in ("Mn", "Msn", "Mln", "Rmin")
            else None
        )
        field = (
            "ms"
            if metric.startswith("Ms")
            else "ml"
            if metric.startswith("Ml")
            else "uls"
        )
        a = max(
            v[field]
            for k, v in rows.items()
            if k[0][0] == metric[0] and (sign is None or k[-1] == sign)
        )
        sel[metric] = (-a if metric == "Rmin" else a, field)
    return sel


def record_id(r):
    return (r["mode"], int(r["i"]), int(r["j"]), int(r["sign"]))


def run_case(case, lines, best):
    ids, r, bal = direct(case)
    records = {record_id(row): row for row in lines}
    need(len(records) == 2 * len(ids) == len(lines), "切口表缺漏")
    err = defaultdict(float)
    result = {}
    for key, v in vehicles(ids, r, case, records):
        old = records[key]
        need(abs(float(old["x"]) - X[key[1] + NL]) < 1.0e-6, "切口位置")
        for name, n in v.items():
            err[name] = max(err[name], abs(float(n) - float(old[name])))
        err["position"] = max(
            err["position"], abs(float(v["point"] + v["udl"] - v["car"]))
        )
        result[key] = v
    need(max(err.values()) < 0.0002, (case["case"], dict(err)))
    check = leading(result)
    for m, (v, key) in check.items():
        who = best[case["case"], m]
        ref = records[record_id(who)]
        need(all(who[k] == ref[k] for k in ref), f"{m} 车位与逐切口数据不一致")
        unit = "kN" if m[0] in "VR" else "kN·m"
        match("梁格", case["case"] + " " + m, v, float(case[m]), unit, 0.0002)
        match(
            "控制车位",
            case["case"] + " " + m,
            abs(v),
            abs(result[record_id(who)][key]),
            unit,
            0.0002,
        )
    return {
        "case": case["case"],
        "eq": bal,
        "error": err,
        "count": len(result),
        "values": {k: float(v[0]) for k, v in check.items()},
    }


def grillage():
    group = defaultdict(list)
    for row in data(6):
        group[row["case"]].append(row)
    best = {(q["case"], q["metric"]): q for q in data(3)}
    spec = data(2)
    need(len(spec) == len(group) == 32 and len(best) == 320, "工况计数")
    for k, v in [
        ("mu", DYN),
        ("mass", WT),
        ("pk", PK),
        ("qk", QK),
        ("point", RIB),
        ("dead", GD),
    ]:
        match("参数", k, v, DES[k])
    cases = []
    for j, c in enumerate(spec, 1):
        tag = c["case"]
        if "·E" in tag:
            mod = float(tag.split("·E")[-1])
            elastic = 340 * 360 / (68 / mod + 68 / 2000)
            match("支座", tag, elastic, float(c["spring"]), "kN/m")
        t = run_case(c, group.pop(tag), best)
        cases.append(t)
        if j % 8 == 0:
            print(
                f"正算复核 {j} / {len(spec)}，最大差 {max(t['error'].values()):.2g}",
                flush=True,
            )
    control = []
    for key, coef in zip(KINDS, MULT):
        c = (min if key == "Rmin" else max)(cases, key=lambda t: t["values"][key])
        value = c["values"][key]
        match(
            "设计作用",
            key,
            value * coef,
            DES["actions"][key],
            "kN" if key[0] in "VR" else "kN·m",
            0.0002,
        )
        row = best[c["case"], key]
        control.append(
            {
                "name": key,
                "case": c["case"],
                "j": int(row["j"]),
                "mode": row["mode"],
                "sign": int(row["sign"]),
                "x": float(row["x"]),
                "z": row["z"],
                "xp": row["xp"],
                "raw": value,
                "factor": coef,
                "design": value * coef,
                "delta": abs(value * coef - DES["actions"][key]),
            }
        )
    return {
        "ncases": len(cases),
        "cuts": sum(t["count"] for t in cases),
        "frequency": FREQ,
        "dyn": DYN,
        "residual": max(c["eq"] for c in cases),
        "control": control,
        "errors": {k: max(c["error"][k] for c in cases) for k in cases[0]["error"]},
        "cases": cases,
    }
