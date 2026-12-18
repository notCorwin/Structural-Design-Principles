"""E 方案的三维净空与制造评审数据。直段判平行用解析切点，弧段限弦高。"""

from collections import Counter, defaultdict
from itertools import combinations
from math import dist, sqrt

from analysis import L, export_csv
from cages import Bar, course_modules, engineering, ports


def lines(bars):
    by = defaultdict(list)
    for bar in bars:
        for seg in bar.path.segments():
            if len(seg) != 2:
                continue
            p, q = seg
            n = [(y - x) / dist(p, q) for x, y in zip(p, q)]
            if next(z for z in n if abs(z) > 1e-8) < 0:
                n = [-z for z in n]
            a, b = [sum(v * w for v, w in zip(t, n)) for t in (p, q)]
            perp = [x - a * y for x, y in zip(p, n)]
            by[tuple(round(x, 9) for x in n)].append((bar, perp, min(a, b), max(a, b)))
    return by


def paired(x, y):
    return not (x.ident[0] == y.ident[0] == "R")


def parallel(bars):
    result = {}
    count = Counter()
    for n, group in lines(bars).items():
        for (a, p, lo, hi), (b, q, m, k) in combinations(group, 2):
            if not paired(a, b) or a.ident == b.ident:
                continue
            overlap = min(hi, k) - max(lo, m)
            if overlap < 1e-7:
                continue
            key = (
                "/".join(sorted((a.mark, b.mark)))
                + " "
                + {(1, 0, 0): "u", (0, 1, 0): "y", (0, 0, 1): "z"}.get(n, "斜")
            )
            gap = dist(p, q) - (a.od + b.od) / 2
            count[key] += 1
            if key not in result or result[key]["gap"] > gap:
                result[key] = {
                    "pair": key,
                    "a": a.ident,
                    "b": b.ident,
                    "gap": gap,
                    "overlap": overlap,
                }
    return sorted(
        [{**v, "num": count[k]} for k, v in result.items()], key=lambda r: r["gap"]
    )


def clearance(eps=0.005, output=True):
    _, sp = course_modules()
    bars = engineering()
    extra = [
        Bar(
            "R" + b.ident[1:],
            b.mark,
            b.name,
            b.d,
            b.od,
            b.mat,
            b.key,
            b.path.translated(dz=2100),
        )
        for b in bars
        if b.mark in ("E8", "E9", "E10", "E11", "E12")
    ]
    bars.extend(extra)
    bars.extend(ports())
    para = parallel(bars)
    paths = [b.path.sample(eps=eps) for b in bars]
    trees = [sp.Tree(p) for p in paths]
    result = {}
    tested = 0
    near = 0
    clashes = []
    for i, j in combinations(range(len(bars)), 2):
        a, b = bars[i], bars[j]
        if not paired(a, b):
            continue
        tested += 1
        key = "/".join(sorted((a.mark, b.mark)))
        radii = (a.od + b.od) / 2
        ta, tb = trees[i], trees[j]
        tol = result.get(key, {}).get("gap", 100) + radii
        limit = max(tol, 0.22 + radii)
        if ta.gap2(tb) > limit**2:
            continue
        near += 1
        v = sqrt(ta.closest(tb, limit**2 + 1e-8)) - radii
        if v < tol - radii - 1e-9:
            result[key] = {
                "pair": key,
                "a": a.ident,
                "b": b.ident,
                "gap": v,
                "lower": v - 2 * eps,
            }
        if v <= 2 * eps:
            clashes.append((a.ident, b.ident, v))
    pairs = sorted(result.values(), key=lambda r: r["gap"])
    # 同一闭合箍末端与对边按解析拓扑另验，忽略相邻且连续的弯曲部位。
    selfcheck = []
    for mark in ("E5", "E9"):
        a = next(b for b in bars if b.mark == mark)
        path = a.path
        import cages

        parts = []
        for s in path.segments():
            t = cages.Path3(s[0])
            t.parts = [s[1:]]
            parts.append((t.length, sp.Tree(t.sample(eps=eps))))
        best = float("inf")
        for i, j in combinations(range(len(parts)), 2):
            if sum(parts[l][0] for l in range(i + 1, j)) < 2 * a.od:
                continue
            v = sqrt(parts[i][1].closest(parts[j][1])) - a.od
            best = min(v, best)
        selfcheck.append({"mark": mark, "best": best, "lower": best - 2 * eps})

    # 预制梁侧面在接缝处是施工缝，故只按浇筑后的成桥外轮廓计算最小保护层。
    def cover(p, bar):
        u, y, z = p
        dx = min(u + 560, L + 560 - u)
        if y <= 280:
            normal = min(
                y,
                dist((y, max(abs(z), 210)), (280, max(abs(z), 210)))
                if abs(z) > 210
                else dist((y, abs(z)), (280, 210)),
            )
        else:
            normal = min(210 - abs(z), 1900 - y)
        return min(normal, dx) - bar.od / 2

    covers = {}
    for a, pts in zip(bars, paths):
        if a.ident[0] in "RD":
            continue
        v = min(cover(p, a) for p in pts)
        if v < covers.get(a.mark, {}).get("c", 999.0):
            covers[a.mark] = {"mark": a.mark, "c": v, "id": a.ident}
    if output:
        export_csv("E12-平行直段", para)
        export_csv("E13-三维近邻", pairs)
        export_csv("E14-成桥保护层", list(covers.values()))
    return {
        "n": len(bars) - len(extra) - len(ports()),
        "holes": len(ports()),
        "extra": len(extra),
        "eps": eps,
        "pairs": pairs,
        "clashes": clashes,
        "para": para,
        "checked": tested,
        "near": near,
        "selfcheck": selfcheck,
        "covers": covers,
        "cover": min(r["c"] for r in covers.values()),
        "parallel": sum(r["num"] for r in para),
    }


def probes(bars=None, diameter=25, mm=3, write=True):
    """逐段投影钢筋轴线，取全高投影的保守半径，仅作量规检查，不据此判定自密实混凝土成型效果。"""
    import numpy as np

    if bars is None:
        bars = engineering()
    extra = [
        Bar(
            "R" + b.ident[1:],
            b.mark,
            b.name,
            b.d,
            b.od,
            b.mat,
            b.key,
            b.path.translated(dz=2100),
        )
        for b in bars
        if b.mark == "E8"
    ]
    lines = []
    summary = []
    for z in (-86, 86, 1050):
        seam = z == 1050
        radius = 17.5 if seam else diameter / 2
        # 竖向通道与钢筋的距离不小于钢筋在 u-z 平面投影至试插点的距离。弯段向外再扩 0.01。
        xs = np.arange(-560, 19401, dtype=float)
        limit = np.minimum(xs + 560, 19400 - xs)
        for bar in bars + extra + ports():
            if not seam and bar.mark == "E13":
                continue
            if seam and bar.mark not in ("E8", "E13"):
                continue
            p = np.array(bar.path.sample(eps=0.01))
            rad = bar.od / 2 + 0.01
            lo = np.minimum(p[1:, 2], p[:-1, 2])
            hi = np.maximum(p[1:, 2], p[:-1, 2])
            relevant = (lo <= z + rad + 45) & (hi >= z - rad - 45)
            # 包围盒只用于排除，曲线外包按弦高向外扩大。
            for (u1, _, z1), (u2, _, z2) in zip(p[:-1][relevant], p[1:][relevant]):
                start = min(u1, u2)
                end = max(u1, u2)
                a = max(0, int(start + 560 - 75))
                e = min(len(xs), int(end + 560 + 77))
                du = u2 - u1
                dz = z2 - z1
                t = np.clip(
                    ((xs[a:e] - u1) * du + (z - z1) * dz) / max(du**2 + dz**2, 1e-14),
                    0,
                    1,
                )
                d0 = np.hypot(xs[a:e] - u1 - t * du, z - z1 - t * dz) - rad
                limit[a:e] = np.minimum(limit[a:e], d0)
        idx = np.nonzero(
            (limit >= radius + (mm if not seam else 5)) & (xs >= -510) & (xs <= 19350)
        )[0]
        chosen = []
        for ar in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
            if not len(ar):
                continue
            x = ar[limit[ar] >= limit[ar].max() - 1e-6]
            i = x[len(x) // 2]
            chosen.append(xs[i])
            lines.append(
                {
                    "id": f"P{z:+}-{len(chosen):03}",
                    "u": xs[i],
                    "z": z,
                    "diameter": radius * 2,
                    "depth": 230 if seam else 1850,
                    "clear": limit[i] - radius,
                }
            )
        if len(chosen) < 2:
            raise ArithmeticError("试插位置过少")
        pitch = max(np.diff(chosen))
        summary.append(
            {
                "z": z,
                "diameter": 2 * radius,
                "n": len(chosen),
                "amin": chosen[0] + 560,
                "amax": 19400 - chosen[-1],
                "gap": pitch,
                "clear": min(r["clear"] for r in lines if r["z"] == z),
                "max_edge": max(chosen[0] + 560, 19400 - chosen[-1]),
            }
        )
    if write:
        export_csv("E15-几何探棒通道", lines)
    return summary
