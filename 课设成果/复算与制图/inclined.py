"""JTG 3362—2018 式 5.2.14 的两种补充检查。
只计已越过锚固投影筛选点的主筋，整段下界不计箍筋。另列实际穿越竖肢、满足两向平衡的算例。
"""

import itertools
from math import asin, cos, degrees, sqrt

import design as d
from design import As, H, Y, bends, factor, fs, fv, h, require


def check(p, flex):
    # 取所有配筋段受压合力深度的上界。同时计及线性变厚翼板的面积平衡结果。
    X = 0.5 * max(flex["sec"][-1][s] for s in ["x", "trueX"])
    force = [a * fs / 1000 for a in As]
    stations = []
    for j, v in enumerate(bends):
        # 第一排从上切点算起，不利用空间转弯和横直段。其余取自由端在斜直段上的投影。
        proj = 0.0 if not j else (v["tail"] + v["R"]) / sqrt(2)
        left = max(0, p["la"] * v["d"] - proj)
        require(left < v["diag"], "弯起钢筋上端直线投影不足")
        u = v["Ta"] + left / sqrt(2)
        y = v["yt"] + u - v["U"]
        # 当压端 t 至少为 start，任意 0≤s≤t 的直斜线都在 (u,y) 之后切入该排。
        start = max(v["T"], u / (1 - y / h))
        stations.append(
            {
                "id": v["id"],
                "proj": proj,
                "left": left,
                "u": u,
                "y": y,
                "start": start,
                "sat": v["B"] + (v["y"] - X) * (sqrt(2) - 1),
            }
        )
    # 从 (0,h) 至 (T3,0) 的直线给出从支承侧切入 N3 的最早交点。
    first = bends[0]
    u0 = (h - first["yt"]) * first["T"] / (h + first["T"])
    require(first["Ta"] < u0 < first["Tb"], "首排交点超出斜直段")
    straight3 = (u0 - first["Ta"]) * sqrt(2)
    cuts = [0] + [r["start"] for r in stations] + [H]
    require(cuts == sorted(cuts) and max(cuts) == H, "计入区间倒置")

    def arm(j, t):
        a = Y[j] - X
        return a if j < 2 else min(a, (a + t - bends[j - 2]["B"]) / sqrt(2))

    intervals = []
    for k, (lo, hi) in enumerate(itertools.pairwise(cuts), 2):

        def mr(t, k=k):
            return sum(force[j] * arm(j, t) for j in range(k)) / 1000

        # 抗力分段线性，减去抛物线后取端点与全部内驻点。
        xs = sorted({lo, hi} | {r["sat"] for r in stations[: k - 2] if lo < r["sat"] < hi})
        cand = xs[:]
        for l, r in itertools.pairwise(xs):
            slope = (mr(r) - mr(l)) / (r - l)
            t = H - slope * H**2 / (2 * p["Md"])
            if l < t < r:
                cand.append(t)
        t = min(cand, key=lambda t: mr(t) - p["Md"] * factor(t))
        m = p["Md"] * factor(t)
        intervals.append({"k": k, "lo": lo, "hi": hi, "t": t, "mr": mr(t), "m": m, "gap": mr(t) - m})

    def sample(j):
        v = bends[j - 2]
        F = force[j]
        W = fv * d.av / 1000
        # 以 k 排下弧为交点，按给定剪力包络反求局部角度，逐一核定实际穿过的箍筋肢数。
        options = []
        for t in range(int(v["T"] + 50) // 10 * 10, min(int(v["T"]) + 1800, int(H)), 10):
            V = p["V0"] + (p["Vh"] - p["V0"]) * t / H
            for n in range(1, 1 + int(V / W)):
                sn = (V - n * W) / F
                if not 0.12 < sn < 1 / sqrt(2):
                    continue
                theta = asin(sn)
                u = v["T"] - v["R"] * sn
                y = Y[j] - v["R"] * (1 - cos(theta))
                x = (sum(force[:j]) + F * cos(theta)) * 1000 / (p["fcd"] * p["bf"])
                s = t - (t - u) * (h - x) / (y - x)
                if s < (bends[j - 3]["T"] if j > 2 else 0) or not s < u < t:
                    continue
                # 斜截面与箍筋竖肢相交，顶/底钩弧段均不计。剔除近切点敏感算例。
                chords = [(pos, x + (t - pos) * (h - x) / (t - s)) for pos in d.one_ties if s < pos < t]
                hits = [pos for pos, yy in chords if d.top <= yy <= Y[0]]
                if len(hits) != n or any(min(abs(yy - d.top), abs(yy - Y[0])) < 10 for _, yy in chords):
                    continue
                straight = sum(force[l] * (Y[l] - x / 2) for l in range(j)) / 1000
                diagonal = F * ((y - x / 2) * cos(theta) + (t - u) * sn) / 1000
                links = W * sum(t - pos for pos in hits) / 1000
                mr = straight + diagonal + links
                m = p["Md"] * factor(t)
                options.append(
                    {
                        "id": v["id"],
                        "s": s,
                        "t": t,
                        "c": t - s,
                        "u": u,
                        "y": y,
                        "x": x,
                        "theta": degrees(theta),
                        "n": n,
                        "hits": hits,
                        "V": V,
                        "vertical": F * sn + n * W,
                        "straight": straight,
                        "diagonal": diagonal,
                        "links": links,
                        "mr": mr,
                        "m": m,
                        "gap": mr - m,
                    }
                )
        require(options, f"未找到 N{j + 1} 弧上的竖向平衡算例")
        r = min(options, key=lambda r: abs(r["theta"] - 30) + abs(r["c"] - 1050) / 110)
        # 将等厚压区换为斜底实际轮廓。压区面积由水平平衡给定，扣除两个边角后重求合力点。
        edge = flex["effectiveTop"]
        width = p["bf"]
        ratio = (d.bi - d.b) / (d.root - p["edge"])
        target = width * r["x"]
        missing = max(0, target - width * edge)
        depth = 2 * missing / (width + sqrt(width**2 - 2 * ratio * missing))
        x = r["x"] if not missing else edge + depth
        require(x <= d.root, "弧上截面压区超出翼板根部")
        area_cut = ratio * depth**2 / 2
        yc = (width * x**2 / 2 - area_cut * (edge + 2 * depth / 3)) / target
        t = r["t"]
        s = t - (t - r["u"]) * (h - x) / (r["y"] - x)
        hits = [
            pos
            for pos in d.one_ties
            if s < pos < t and d.top <= x + (t - pos) * (h - x) / (t - s) <= Y[0]
        ]
        require(hits == r["hits"], "实腹翼板修正后应重算竖向平衡")
        # 合力点竖向平移，只影响水平分力的力矩。
        mr = r["mr"] - (yc - r["x"] / 2) * p["fcd"] * target / 1e6
        r.update(trueX=x, trueY=yc, trueS=s, trueMr=mr)
        return r

    return {
        "X": X,
        "firstHit": u0,
        "straight3": straight3,
        "stations": stations,
        "intervals": intervals,
        "forces": force,
        "W": fv * d.av / 1000,
        "margin": min(row["gap"] for row in intervals),
        "samples": [sample(i) for i in range(2, 6)],
    }
