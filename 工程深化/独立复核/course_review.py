"""独算 C。由第 2 组原始行、各钢筋切点及材料常数起算，最后与交付值逐项比较。

斜翼缘的截面积积分和挠度原函数沿用先前独立复核的思路。剪力投影在各排
有效高度区间内独立求根。每条抗弯下界用标量极小化和端点比较求控制值。
"""

from __future__ import annotations

import re
from itertools import pairwise
from math import log, pi, sqrt

from geometry_review import DIA
from scipy.optimize import brentq, minimize_scalar
from sources import DEC, ROOT, SPEC, match, need


def input_line():
    original = ROOT / "钢筋混凝土简支T梁主梁设计任务书.md"
    text = SPEC["task"]
    if original.exists():
        need(original.read_text(encoding="utf-8").strip() == text.strip(), "原表变动")
    rows = [
        [y.strip() for y in t.strip("|").split("|")]
        for t in text.splitlines()
        if t.startswith("|")
    ]
    (effect,) = [q for q in rows if q[0] == "2" and len(q) == 10]
    (section,) = [q for q in rows if q[0] == effect[1] and len(q) == 8]
    need(
        list(map(float, section)) == [20, 19.96, 19.6, 1500, 2100, 200, 80, 160],
        "第 2 组截面",
    )
    return (float(re.search(r"\d+\.\d+", v)[0]) for v in effect[2:8])


G, P, QI, Q, V0, VH = input_line()
MD = 1.2 * G + 1.4 * (QI + 0.75 * P)
MS = G + 0.7 * Q + 0.4 * P
ML = G + 0.4 * (Q + P)
H, h, b, be = 9800, 1500, 200, min(2100, 19600 / 3, 200 + 12 * 120)
ec, es, fsd, fcd = 31500, 200000, 330, 16.1
n = es / ec
A = DEC["A"]


def phi(u):
    return u * (2 * H - u) / (H * H)


def moments(width, x, slope):
    # 宽度由腹板和两块挑臂组成。每段用二点高斯积分，三次及以下精确。
    b1 = width - b
    tip = 160 - b1 / 1900 * 80
    bounds = sorted({0, x, *[v for v in ([tip, 160] if slope else [120]) if v < x]})
    sums = [0.0, 0.0, 0.0]
    for u, v in pairwise(bounds):
        center = (u + v) / 2
        r = (v - u) / 2
        for t in [center - r / sqrt(3), center + r / sqrt(3)]:
            w = (
                b + max(0, min(b1, (160 - t) * 1900 / 80))
                if slope
                else width
                if t < 120
                else b
            )
            for i in range(3):
                sums[i] += r * w * t**i
    return sums


def crack_section(width, steel, slope):
    area, sy, iy = steel

    def neutral(x):
        a, s, _ = moments(width, x, slope)
        return x * a - s - n * (sy - x * area)

    x = brentq(neutral, 0, h)
    a, s, i = moments(width, x, slope)
    return x, i - 2 * x * s + a * x * x + n * (iy - 2 * x * sy + area * x * x)


def rigidity(width, steel, slope):
    a, s, i = [j + (n - 1) * k for j, k in zip(moments(width, h, slope), steel)]
    y0 = s / a
    b0 = 0.95 * ec * (i - s * y0)
    au, su, _ = moments(width, y0, slope)
    mcr = 2 * (au * y0 - su) * 2.20 / 1e6
    bcr = ec * crack_section(width, steel, slope)[1]
    return b0, bcr, mcr


def paths(parts):
    y = {}
    T = {}
    B = {}
    up = {}
    left = {}
    for i in range(1, 7):
        paths = [parts[f"C-N{i:02}-{j:03}"] for j in (1, 2)]
        for (s, m, t, _), (p, o, q, _) in zip(*paths, strict=True):
            need(
                s[:2] == p[:2] and t[:2] == q[:2] and s[2] == -p[2] and t[2] == -q[2], i
            )
        (center,) = [s for s, m, t, _ in paths[0] if m is None and s[0] < H < t[0]]
        need(center[2] == -39.25, i)
        y[i] = center[1]
        if i < 3:
            continue
        T[i] = center[0]
        first, _, last, _ = paths[0][2]
        need(abs((last[1] - first[1]) - (last[0] - first[0])) < 1.0e-6, i)
        B[i] = first[0] + y[i] - first[1]
        # 按曲线实际弦长和 45 度转角重建上端投影。N3 横锚不计。
        _a, _, _, length = paths[0][1]
        r = length * 4 / pi
        end_length = 0 if i == 3 else (r + paths[0][0][3]) / sqrt(2)
        left[i] = max(0, 33 * DIA[i] - end_length)
        u = first[0] + left[i] / sqrt(2)
        v = first[1] + left[i] / sqrt(2)
        need(u < last[0], i)
        up[i] = max(T[i], u / (1 - v / h))
        for key, value in [
            ("start", up[i]),
            ("u", u),
            ("left", left[i]),
            ("proj", end_length),
        ]:
            match(
                "斜截面",
                f"N{i} {key}",
                value,
                A["j"]["stations"][i - 3][key],
                "mm",
                2e-5,
            )
    return y, T, B, up


def inclined(y, area, starts, fold, x):
    pts = [0, *starts.values(), H]
    rows = []
    for k, (l, r) in enumerate(pairwise(pts), 2):

        def gap(t, k=k):
            sm = 0.0
            for i in range(1, k + 1):
                z = y[i] - x
                if i > 2:
                    z = min(z, (z + t - fold[i]) / sqrt(2))
                sm += fsd * area[i] * z / 1e6
            return sm - MD * phi(t)

        interior = minimize_scalar(
            gap, method="bounded", bounds=(l, r), options={"xatol": 1e-8}
        )
        need(interior.success, k)
        v, u = min((gap(t), t) for t in (l, r, interior.x))
        match(
            "斜截面",
            f"{k}排抗弯最小余量",
            v,
            A["j"]["intervals"][k - 2]["gap"],
            "kN·m",
            0.0001,
        )
        rows.append({"k": k, "t": u, "gap": v})
    return min(rows, key=lambda row: row["gap"])


def shear(T, B, eff, rho):
    def vd(t):
        return V0 + (VH - V0) * t / H

    def vu(t):
        return 2000 * MD / H * (1 - t / H)

    def cap(height, percent, pitch):
        stirrup = 2 * pi * 4**2 / (b * pitch)
        return (
            0.00045
            * 1.10
            * b
            * height
            * sqrt((2 + 0.6 * min(2.5, percent)) * sqrt(35) * stirrup * 250)
        )

    starts = sorted((146, 220, h / 2, *T.values(), *B.values(), 2300))

    def cut(s, force, pair):
        valid = []
        for k, (a, d) in enumerate(pairwise([0, *T.values(), H]), 2):
            l, r = max(a, s), min(d, s + 1.8 * eff[k] + 0.001)
            if l >= r:
                continue

            def residual(t, k=k):
                return t - s - 0.6 * min(3 * eff[k], 1000 * MD * phi(t) / force(t))

            if residual(l) <= 0 <= residual(r):
                t = brentq(residual, l, r)
                r0 = rho[2 + sum(s > u for u in T.values())]
                valid.append(
                    (t, force(t), cap(eff[k], r0, 95 if pair and t <= 2300 else 125))
                )
        need(len(valid) == 1, (s, valid))
        return valid[0]

    result = []
    for j, s in enumerate(starts):
        for key, force, flag in [("checks", vd, False), ("paired", vu, True)]:
            target = A["s"][key][j]
            t, v, vcs = cut(s, force, flag)
            for k, val, unit in [
                ("s", s, "mm"),
                ("t", t, "mm"),
                ("V", v, "kN"),
                ("cap" if flag else "vcs", vcs, "kN"),
            ]:
                match("抗剪", f"{key} {j + 1} {k}", val, target[k], unit, 2e-5)
            need(vcs > v, "仅混凝土与箍筋不足")
            result.append(
                {
                    "s": s,
                    "pair": flag,
                    "c": t - s,
                    "V": v,
                    "vcs": vcs,
                    "margin": vcs - v,
                }
            )
    bounds = []
    for j, (s, sv) in enumerate([(0, 95), (2300, 125)]):
        base = cap(min(eff.values()), min(rho.values()), sv)
        match("抗剪", f"分区 {j + 1} 下界", base, A["s"]["lower"][j]["cap"], "kN", 1e-5)
        bounds.append(
            {
                "s": s,
                "sv": sv,
                "cap": base,
                "margin": base - vd(s),
                "joint": base - max(vd(s), vu(s)),
            }
        )
    return {
        "bounds": bounds,
        "pairing": [p for p in result if p["s"] == 750],
        "cases": len(result),
        "worst": min(p["margin"] for p in result),
    }


def deflect(steel, cuts):
    b0, bcr, mcr = rigidity(2100, steel[6], False)
    part = (mcr / MS) ** 2
    force = 1.6e6 * 5 * (2 * H) ** 2 / 48 * (part / b0 + (1 - part) / bcr)
    wl = force * MS
    wq = force * (MS - G)
    cam = force * (G + MS) / 2
    for key, x in [
        ("wl", wl),
        ("wq", wq),
        ("cam", cam),
        ("adopt", round(cam, 1)),
        ("quarter", 0.75 * round(cam, 1)),
    ]:
        match("挠度", key, x, A["w"][key], "mm")

    def f(u):
        return 2 * u**3 / (3 * H) - u**4 / (4 * H * H)

    def g(u):
        return -(H**2) * log(1 - u / (2 * H))

    extra = []
    for ix, width in enumerate((2100, be)):
        total = full = 0
        for k, (a, d) in enumerate(pairwise(cuts), 2):
            b0, bcr, mcr = rigidity(width, steel[k], True)
            mid = min(d, max(a, H * (1 - sqrt(1 - mcr / MS))))
            total += (f(mid) - f(a)) / b0 + (f(d) - f(mid)) / bcr
            total += (1 / b0 - 1 / bcr) * (mcr / MS) ** 2 * (g(d) - g(mid))
            full += (f(d) - f(a)) / bcr
        one = {
            "wl": 1.6e6 * MS * total,
            "wq": 1.6e6 * (MS - G) * total,
            "full": 1.6e6 * (MS - G) * full,
        }
        for name, val in one.items():
            match(
                "挠度",
                f"斜底 {width} {name}",
                val,
                A["w"]["cases"][ix][name],
                "mm",
                1.0e-4,
            )
        extra.append(one)
    return {"wq": wq, "wl": wl, "cam": cam, "extra": extra}


def course(parts):
    y, T, B, start = paths(parts)
    area = {i: pi * DIA[i] ** 2 / 2 for i in y}
    steel = {
        k: tuple(sum(area[i] * y[i] ** j for i in range(1, k + 1)) for j in range(3))
        for k in range(2, 7)
    }
    eff = {k: sy / a for k, (a, sy, _) in steel.items()}
    rho = {k: 100 * steel[k][0] / (b * eff[k]) for k in steel}
    cuts = [0, *T.values(), H]
    ac = moments(2100, h, True)[0]
    q = 26 * 1.2 * ac / 1e6
    match("材料", "C 方量", ac * 19.96 / 1e6, A["p"]["vol"], "m³")
    for name, val in [("Md", MD), ("Ms", MS), ("Ml", ML)]:
        match("组合", name, val, A["p"][name], "kN·m")
    zmin = h
    sc = sb = 0
    sections = []
    for k, u in enumerate(cuts[1:], 2):
        a, sy, _ = steel[k]
        x = a * fsd / (be * fcd)
        need(x < 120, k)
        mr = a * fsd * (eff[k] - x / 2) / 1e6
        xs = brentq(lambda w, a=a: moments(be, w, True)[0] * fcd - a * fsd, 0, 160)
        mrs = (fsd * sy - fcd * moments(be, xs, True)[1]) / 1e6
        de = sum(DIA[i] ** 2 for i in range(1, k + 1)) / sum(DIA[1 : k + 1])

        def crack(shift, k=k, u=u, a=a, de=de):
            height = eff[k] - shift
            r = max(0.01, min(0.10, a / (2 * b * (h - height))))
            sig = MS * phi(min(H, u + 4 * shift)) * 1e6 / (0.87 * a * height)
            return (
                (1 + 0.5 * ML / MS)
                * sig
                / es
                * (h - y[1] - DIA[1] / 2 + shift + 1.3 * de)
                / (0.36 + 1.7 * r)
            )

        mt = q * (u * (2 * H - u) - 180**2) / 2
        for slope in [False, True]:
            xc, ic = crack_section(be, steel[k], slope)
            zmin = min(zmin, eff[k] - xc / 3)
            sc = max(sc, mt * xc / ic)
            sb = max(sb, mt * n * (y[1] - xc) / ic)
        for field, val, unit in [
            ("As", a, "mm²"),
            ("h0", eff[k], "mm"),
            ("x", x, "mm"),
            ("trueX", xs, "mm"),
            ("Mu", mr, "kN·m"),
            ("trueMu", mrs, "kN·m"),
        ]:
            match(
                "抗弯", f"{k}排 {field}", val, A["f"]["sec"][k - 2][field], unit, 1.0e-5
            )
        for name, shift in [("w", 0), ("plus5", 5)]:
            match(
                "裂缝",
                f"{k}排 {name}",
                crack(shift),
                A["f"]["widths"][k - 2][name],
                "mm",
                1e-8,
            )
        margin = mr - MD * phi(u)
        match(
            "抗弯",
            f"{k}排余量",
            margin,
            A["f"]["tests"][k - 2]["reserve"],
            "kN·m",
            1e-5,
        )
        sections.append(
            {
                "k": k,
                "u": u,
                "area": a,
                "h0": eff[k],
                "x": x,
                "mr": mr,
                "mrs": mrs,
                "margin": margin,
                "w": crack(0),
                "adverse": crack(5),
            }
        )
    stage = {
        "mp": q * (9.8**2 - 0.18**2) / 2,
        "R": q * 9.98,
        "tau": q * H / (b * zmin),
        "sc": sc,
        "sb": sb,
        "tie": 2 * pi * 4**2 * 225 / (125 * b),
    }
    for name, val in stage.items():
        match(
            "施工",
            name,
            val,
            A["c"][name],
            {"mp": "kN·m", "R": "kN"}.get(name, "MPa"),
            0.00001,
        )
    return {
        "MD": MD,
        "MS": MS,
        "ML": ML,
        "sections": sections,
        "construction": stage,
        "shear": shear(T, B, eff, rho),
        "inclined": inclined(y, area, start, B, max(x, xs) / 2),
        "deflection": deflect(steel, cuts),
    }
