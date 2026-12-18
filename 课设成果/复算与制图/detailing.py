"""直段共投影、焊接排除、制造与试插检查。坐标 (u,y,z)，单位 mm。
用解析切点定义直段，不给弦段设长度阈值。轴线曲段及交叉点的实体检查在 spatial.py。
"""

from collections import defaultdict
from itertools import combinations
from math import dist

import design as d
from spatial import paths, dot, sub


def straights(bars=None):
    """每个弯的两端取精确切点。用 1° 序列的拓扑区分直段与曲段。"""
    for i, key, od, pts in bars if bars is not None else paths(1.0, True):
        if i <= 2:
            half, starts = 92, [0]
        elif i == 3:
            half, starts = 138, [0, 91]
        elif i <= 6:
            half, starts = 93, [0, 46]
        elif i == 8:
            half, starts = 228, [0, 136]
        else:
            half, starts = 1, []
        d.require(len(pts) == 2 * half, f"N{i} 轴线拓扑改变，请复核切点")
        cuts = [*starts, half - 1, *(2 * half - 2 - k for k in reversed(starts))]
        for j in cuts:
            yield i, key, od, pts[j], pts[j + 1]


def parallel(lines=None):
    """所有方向归一化。仅相贴且有构造依据的指定同片母筋可作一体。"""
    groups = defaultdict(list)
    for i, key, od, a, b in straights() if lines is None else lines:
        direction = sub(b, a)
        length = dist(a, b)
        d.require(length > 1e-7, "直段长度为零")
        sign = 1 if next(x for x in direction if abs(x) > 1e-8) > 0 else -1
        n = tuple(sign * x / length for x in direction)
        lo, hi = sorted((dot(a, n), dot(b, n)))
        offset = tuple(t - dot(a, n) * v for t, v in zip(a, n))
        groups[tuple(round(x, 9) for x in n)].append((i, key, od, lo, hi, offset))
    lowest = {}
    counts = defaultdict(int)
    checked = 0
    bonded = 0
    contacts = defaultdict(int)
    for direction, segs in groups.items():
        axis = {(1, 0, 0): "u", (0, 1, 0): "y", (0, 0, 1): "z"}.get(direction, "斜")
        for (i, k, a, l, r, p), (j, t, b, x, y, q) in combinations(segs, 2):
            lo, hi = max(l, x), min(r, y)
            if hi - lo <= 1e-7:
                continue
            span = dist(p, q)
            gap = span - (a + b) / 2
            pair = tuple(sorted((i, j)))
            name = f"N{pair[0]}/N{pair[1]}·{axis}"
            weld = (
                (
                    axis == "u"
                    and (
                        pair
                        in {
                            (1, 2),
                            (2, 3),
                            (3, 4),
                            (4, 5),
                            (5, 6),
                            (4, 7),
                            (5, 7),
                            (6, 7),
                        }
                    )
                    and k == t
                )
                or (axis == "y" and pair == (1, 2) and k == t)
                or (axis == "z" and pair == (3, 13))
            )
            if weld and abs(gap) < 1e-6:
                bonded += 1
                contacts[name] += 1
                continue
            checked += 1
            counts[name] += 1
            if name not in lowest or gap < lowest[name]["gap"] - 1e-7:
                lowest[name] = dict(
                    name=name,
                    k=k,
                    t=t,
                    axis=axis,
                    lo=lo,
                    hi=hi,
                    p=p,
                    q=q,
                    center=span,
                    deduction=(a + b) / 2,
                    gap=gap,
                )
    rows = sorted(lowest.values(), key=lambda x: (round(x["gap"], 6), x["name"]))
    d.require(bool(rows), "未发现平行直段")
    for row in rows:
        row["count"] = counts[row["name"]]
    return dict(
        cases=checked,
        welded=bonded,
        contacts=dict(contacts),
        lines=sum(map(len, groups.values())),
        families=len(rows),
        gap=rows[0]["gap"],
        rows=rows,
    )


def checks(spatial, at_least, at_most):
    target = d.trial_mix()
    at_least("试配胶凝材料用量", target["binder"], target["binder_min"], "kg/m³")
    at_most("试配胶凝材料上限", target["binder"], target["binder_max"], "kg/m³")
    at_most("试配水胶比", target["water"] / target["binder"], target["wb_max"], "")
    at_most(
        "试配磨细矿渣质量分数",
        target["slag_mass"] / target["binder"],
        target["slag_max"],
        "",
    )
    at_most("试配硫化物及硫酸盐按 SO₃ 计", target["sulphate"], 4, "%")
    at_most("试配游离氯离子", target["cl"], 0.10, "%")
    at_most("试配总碱量", target["alkali"], 3, "kg/m³")
    at_least("试配抗冻耐久性指数", target["df"], 60, "%")
    par = parallel()
    spatial["parallel"] = par
    # 直段按实测外包轮廓直接验收，端部另设轴距与肋高合计 2 mm 的设计扣减。
    at_least("平行非贴焊直段最小净距", par["gap"], 2 * target["D"])
    at_least("平行直段扣除 2 mm 综合损失", par["gap"] - 2, 2 * target["D"])
    at_least("焊后中缝扣除 2 mm 综合损失", spatial["probe"]["width"] - 2, 40)
    at_least("底、侧及端面外层净厚扣 1.5 mm", spatial["minCover"] - 1.5, 25)
    at_least(
        "各受保护钢筋净厚扣 1 mm 后超公称径",
        min(
            t["c"] - r["d"] - 1 for t, r in zip(spatial["covers"], d.schedule()["rows"])
        ),
        0,
    )
    at_least(
        "端弯按外包径核内径余量",
        min(2 * r - d.OD[dd] - 5 * dd for r, dd in zip((d.r1, d.r2), d.D)),
        0,
    )
    at_least(
        "中弯按外包径核内径余量",
        min(2 * v["R"] - v["od"] - 20 * v["d"] for v in d.bends),
        0,
    )
    at_least("端弯切点越过支点", -d.xc, 0, strict=True)
    at_least("架立筋端头越过首箍中心", d.one_ties[0] + d.a - 29, 0, strict=True)
    at_least("首箍外皮端距", d.one_ties[0] + d.a - d.dt / 2, 25)
    at_least("端肢贴焊下缘距端弧切点", d.yc - max(d.end_seams) - 40, 0, strict=True)
    at_least("端肢贴焊上缘距架立筋", min(d.end_seams) - 40 - d.endtop, 0, strict=True)
    at_most("端区表面网最大纵向步距", max(d.sv0, d.sv1), 300)
    pr = spatial["probe"]
    at_least("首末试插点距端面下限", min(pr["end"]), 50)
    at_most("首末试插点距端面上限", max(pr["end"]), 100)
    at_least("全梁试插含焊缝单侧预留", pr["clear"], 4)
    at_most("试插步距（试验有效半径目标 80）", pr["step"], 1.5 * 80)
    # 作为组合控制的复核值，不能代替实测净距和足尺量规。
    spatial["limits"] = dict(
        aggregate=target["D"],
        loss=2,
        sideLoss=1.5,
        radius=80,
        maxSize=min(d.edge0 / 4, 0.75 * (par["gap"] - 2), (par["gap"] - 2) / 2, 75),
        bendMin=min(2 * r - d.OD[dd] - 5 * dd for r, dd in zip((d.r1, d.r2), d.D)),
    )
