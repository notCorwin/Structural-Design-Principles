"""基于放样轴线校验三维净空。坐标 (u,y,z) 分别向跨中、向下、向右翼。
按轴线段的解析最短距离，圆弧以不超过1度圆心角的弦逼近。切头按端平面处理。
"""

from itertools import combinations, pairwise
from math import ceil, cos, hypot, pi, radians, sin, sqrt

import design as d


def arc(beg, end, fn, step=1.0):
    n = ceil(abs(end - beg) / step)
    return [fn(radians(beg + (end - beg) * j / n)) for j in range(n + 1)]


def main(i, side=1, step=1.0, full=False):
    z = side * d.z
    if i < 3:
        r = [d.r1, d.r2][i - 1]
        left = [(d.xc - r, d.endtop, z)] + arc(
            180, 90, lambda t: (d.xc + r * cos(t), d.yc + r * sin(t), z), step
        )
    elif i == 7:
        left = [(29 - d.a, d.top, z)]
    else:
        k = d.bends[i - 3]
        r, y, yt = k["R"], k["y"], k["yt"]
        if i == 3:
            # 在斜向单位矢量与横桥向单位矢量张成的平面中作90°圆弧。
            left = [(0, yt, side * k["anchor"])] + arc(
                90,
                0,
                lambda t: (
                    r * (1 - sin(t)) / sqrt(2),
                    yt + r * (1 - sin(t)) / sqrt(2),
                    z + side * r * (1 - cos(t)),
                ),
                step,
            )
        else:
            left = [(k["anchor"], yt, z)] + arc(
                -90, -45, lambda t: (k["U"] - k["cut"] + r * cos(t), yt + r + r * sin(t), z), step
            )
        left += arc(135, 90, lambda t: (k["T"] + r * cos(t), y - r + r * sin(t), z), step)
    return left + (
        [(d.L - u, y, z) for u, y, z in reversed(left)] if full else [(d.H, *left[-1][1:])]
    )


def hoop(u, step=1.0):
    # 按左端起的箍筋顺序交替。断面图若不恰好过箍筋，投影到最近的一道。
    turn = d.turns[u] if u in d.turns else d.turns[min(d.ties, key=lambda v: abs(v - u))]
    R = d.stR

    def arm(side):
        a = radians(d.yaw if side == turn else 0)

        def point(t, ell=0):
            w = R * (1 - cos(t)) + ell * sin(t)
            return (
                u + (1 if u <= d.H else -1) * w * sin(a),
                d.top - R * sin(t) - ell * cos(t),
                side * (d.leg - w * cos(a)),
            )

        return (
            [point(3 * pi / 4, d.hooklen)]
            + arc(135, 0, point, step)
            + arc(0, 90, lambda t: (u, d.Y[0] + R * sin(t), side * (d.z + R * cos(t))), step)
        )

    return arm(-1) + arm(1)[::-1]


def paths(step=1.0, full=False):
    # 逐根生成，返回编号、索引、外径、轴线，可直接交给 CAD 的 POLYLINE3D。
    extent = d.L + d.a - 30 if full else d.H
    for i in range(1, 8):
        for s in [-1, 1]:
            yield i, s, d.OD[(d.D + [d.d7])[i - 1]], main(i, s, step, full)
    for u in d.ties if full else d.one_ties:
        yield 8, u, d.dt, hoop(u, step)
    for s in [-1, 1]:
        for y in d.side_y:
            yield (
                9,
                s * y,
                d.OD[6],
                [(u, y, s * d.zs(6)) for u in [27 - d.a, extent + (3 if full else 0)]],
            )
        for y in d.extra_y:
            pts = [(u, y, s * d.zs(6)) for u in [27 - d.a, d.endshort]]
            yield 10, s * y, d.OD[6], pts
            if full:
                yield 10, s * (y + d.h), d.OD[6], [(d.L - u, y, z) for u, y, z in pts]
        for z in d.wing_z:
            yield 12, s * z, d.OD[8], [(u, d.ydeck, s * z) for u in [30 - d.a, extent]]
    for u in d.wing_x:
        if full or u <= d.H:
            yield 11, u, d.OD[12], [(u, d.ytie, s * (d.bi / 2 - 30)) for s in [-1, 1]]
    for u in [d.u13, d.L - d.u13] if full else [d.u13]:
        yield 13, u, d.OD[22], [(u, d.y3, s * d.z13) for s in [-1, 1]]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def seg2(p, q, r, s):
    # 两有限线段距离平方。先解无约束二次式，再检查边界。
    u, v, w = sub(q, p), sub(s, r), sub(p, r)
    a, b, c, e, f = dot(u, u), dot(u, v), dot(v, v), dot(u, w), dot(v, w)
    det = a * c - b * b
    x = 0 if det <= 1.0e-12 * a * c else min(1.0, max(0.0, (b * f - c * e) / det))
    y = (b * x + f) / c
    if y < 0:
        y, x = 0.0, min(1.0, max(0.0, -e / a))
    if y > 1:
        y, x = 1.0, min(1.0, max(0.0, (b - e) / a))
    dv = [w[j] + x * u[j] - y * v[j] for j in range(3)]
    return dot(dv, dv)


class Tree:
    """分层包围盒。所有线段均进入搜索，远离的子树整棵排除。"""

    __slots__ = ("box", "left", "n", "pts", "right")

    def __init__(self, pts):
        self.n = len(pts)
        self.box = [(min(col), max(col)) for col in zip(*pts)]
        if self.n <= 4:
            self.pts = pts
        else:
            k = self.n // 2
            self.left = Tree(pts[: k + 1])
            self.right = Tree(pts[k:])

    def gap2(self, other):
        result = 0.0
        for (a, b), (c, e) in zip(self.box, other.box):
            if a > e:
                result += (a - e) ** 2
            elif c > b:
                result += (c - b) ** 2
        return result

    def closest(self, other, best=1e15):
        if self.gap2(other) >= best:
            return best
        if self.n <= 4 and other.n <= 4:
            for p, q in pairwise(self.pts):
                for r, s in pairwise(other.pts):
                    best = min(best, seg2(p, q, r, s))
            return best
        if self.n < other.n:
            return other.closest(self, best)
        x, y = self.left, self.right
        if x.gap2(other) > y.gap2(other):
            x, y = y, x
        return y.closest(other, x.closest(other, best))


def conc_dist(y, z, edge):
    """T 形外轮廓到点的最短距离；横向较窄的凹角也必须检查。"""
    z = abs(z)
    if y >= d.root:
        return min(d.h - y, d.b / 2 - z)
    x0 = d.b / 2
    dy = edge - d.root
    dx = d.bi / 2 - x0
    t = max(0, min(1, ((z - x0) * dx + (y - d.root) * dy) / (dx**2 + dy**2)))
    bottom = hypot(z - x0 - t * dx, y - d.root - t * dy)
    if z > x0 and y > d.root + dy * (z - x0) / dx:
        return -bottom
    return min(y, bottom, d.bi / 2 - z)


def upper_gap():
    """按真实空间圆弧核对 N3 与 u=146 的竖箍肢。投影相切条件给出最短公法线。"""
    r = d.bends[0]["R"]
    u8 = min(d.one_ties, key=lambda x: abs(x - r / sqrt(2)))
    lo, hi = 0, pi / 2
    for _ in range(60):
        angle = (lo + hi) / 2
        u = r * (1 - sin(angle)) / sqrt(2)
        z = d.z + r * (1 - cos(angle))
        # 距离平方对圆心角的一阶导数，省略正因子 2R。
        if (z - d.leg) * sin(angle) - (u - u8) * cos(angle) / sqrt(2) > 0:
            hi = angle
        else:
            lo = angle
    y = d.y3 + u
    d.require(d.top < y < d.Y[0], "N3 公法线未落在箍筋竖肢上")
    axis = hypot(u - u8, z - d.leg)
    return {
        "theta": angle * 180 / pi,
        "u": u,
        "y": y,
        "z": z,
        "tie": u8,
        "distance": axis,
        "gap": axis - (d.dt + d.OD[22]) / 2,
    }


def box_gap2(a, b):
    return sum(max(l - e, c - r, 0.0) ** 2 for (l, r), (c, e) in zip(a, b))


def segment_box2(p, q, box):
    """线段至长方体的最小距离平方。按穿过六个面所在平面的参数分段求二次式极小值。"""
    v = sub(q, p)
    cuts = {0.0, 1.0}
    for x, delta, bounds in zip(p, v, box):
        if delta:
            cuts.update((z - x) / delta for z in bounds if 0 < (z - x) / delta < 1)
    points = sorted(cuts)
    best = float("inf")
    for lo, hi in pairwise(points):
        aa = bb = cc = 0.0
        for x, delta, (l, r) in zip(p, v, box):
            test = x + (lo + hi) / 2 * delta
            if l <= test <= r:
                continue
            residual = x - (l if test < l else r)
            aa += delta**2
            bb += residual * delta
            cc += residual**2
        t = min(hi, max(lo, -bb / aa)) if aa else lo
        best = min(best, (aa * t + 2 * bb) * t + cc)
    return max(0, best)


def tree_box2(tree, box, limit):
    if box_gap2(tree.box, box) >= limit:
        return limit
    if tree.n <= 4:
        return min(limit, *(segment_box2(p, q, box) for p, q in pairwise(tree.pts)))
    return tree_box2(tree.right, box, tree_box2(tree.left, box, limit))


def weld_space(step=0.5):
    """按图示接触线划出试拼量规的允许外包范围，与除本对母筋外的每根钢筋核对。"""
    bars = [(i, key, od / 2, Tree(path)) for i, key, od, path in paths(step, True)]
    groups = {}
    boxes = []
    for where, pair, a, b in d.seam_paths():
        uv = (a[0], d.h - a[2], a[1] - 5600)
        end = (b[0], d.h - b[2], b[1] - 5600)
        # 纵向接触槽沿 y、z 留边，横向接触槽沿 u、y 留边。
        trans = pair == "N3/N13"
        pad = d.weld_pad(pair, where)
        box = [(min(x, y) - v, max(x, y) + v) for x, y, v in zip(uv, end, pad)]
        boxes.append(box)
        parents = {int(n[1:]) for n in pair.split("/")}
        gap = float("inf")
        if trans:
            keyname = "横锚长缝"
        else:
            keyname = {"V": "端肢短缝", "S": "主筋短缝", "B": "下弯长缝", "U": "上弯长缝"}[where]
        tag = None
        for i, key, r, tree in bars:
            if i in parents and (i == 13 or key * uv[2] > 0):
                continue
            limit = (r + gap) ** 2
            if box_gap2(tree.box, box) >= limit:
                continue
            dist = sqrt(tree_box2(tree, box, limit)) - r
            if dist < gap:
                gap, tag = dist, (pair, uv, end, i, key)
        group = groups.setdefault(keyname, {"n": 0, "gap": float("inf")})
        group["n"] += 1
        if gap < group["gap"]:
            group.update(gap=gap, at=tag)
    cover = min(
        min(u + d.a, d.L + d.a - u, conc_dist(y, z, d.edge0))
        for box in boxes
        for u in box[0]
        for y in box[1]
        for z in box[2]
    )
    mutual = sqrt(min(box_gap2(a, b) for a, b in combinations(boxes, 2)))
    # 对圆弧弦化的单边距离误差统一向不利方向扣除。控制点实际落在直线段。
    sag = max(r["R"] for r in d.bends) * (1 - cos(radians(step / 2)))
    return {
        "groups": groups,
        "minCover": cover,
        "mutual": mutual,
        "sag": sag,
        "net": min(r["gap"] for r in groups.values()) - sag,
    }


def probe_access():
    """只做几何试插。用完整包络向 u 轴投影，横向不穿过中线带的钢筋按 z 控制。"""
    diameter, allowance, depth = 20, 2.5, d.h - 50
    radius = diameter / 2
    half = radius + allowance
    # 钢筋及试拼焊缝。N3 横锚及上弧始终位于 |z| >= 39.25 的半空间。
    web = d.z - max(d.OD[k] for k in d.D + [d.d7]) / 2
    longitudinal = min(
        min(abs(start[1] - 5600), abs(end[1] - 5600)) - d.weld_pad(pair, kind)[2]
        for kind, pair, start, end in d.seam_paths()
    )
    lateral = min(web, longitudinal, d.zs(6) - d.OD[6] / 2, min(d.wing_z) - d.OD[8] / 2)
    d.require(lateral >= half, "两片骨架间无法试插")
    # 整个钩头的最远纵向投影落在直尾端，跨中一箍偏向 +u，右半跨偏向 -u。
    offset = (d.stR + (d.stR + d.hooklen) / sqrt(2)) * sin(radians(d.yaw))
    obstacles = []
    for x in d.ties:
        end = x + (offset if x <= d.H else -offset)
        obstacles.append((min(x, end) - d.dt / 2, max(x, end) + d.dt / 2))
    obstacles += [(u - d.OD[12] / 2, u + d.OD[12] / 2) for u in d.wing_x]
    obstacles += [(u - d.OD[22] / 2, u + d.OD[22] / 2) for u in (d.u13, d.L - d.u13)]
    # 梁端 50 mm 范围不设候选位置。保守取整到毫米，复核取整后的单侧余量。
    prev = -d.a
    axes = []
    clearance = lateral - radius
    for lo, hi in sorted(obstacles) + [(d.L + d.a, d.L + d.a)]:
        u = round((prev + lo) / 2)
        available = min(u - prev, lo - u)
        if available >= half and 50 <= min(u + d.a, d.L + d.a - u):
            axes.append(u)
            clearance = min(clearance, available - radius)
        prev = max(prev, hi)
    d.require(len(axes) >= 2, "没有足够试插位置")
    step = max(q - p for p, q in pairwise(axes))
    return {
        "diameter": diameter,
        "allowance": allowance,
        "depth": depth,
        "axes": axes,
        "width": 2 * lateral,
        "clear": clearance,
        "step": step,
        "minRadius": step / 1.5,
        "end": [axes[0] + d.a, d.L + d.a - axes[-1]],
    }


def survey(edge, step=1.0):
    items = []
    cover = {}
    for i, key, od, pts in paths(step):
        # 模拟平截端面的 α=90° 接触，不能把接头外推一个半球。
        if i in [1, 2]:
            pts[0] = (pts[0][0], pts[0][1] + od / 2, pts[0][2])
        items.append((i, key, od / 2, Tree(pts)))
        c = min(conc_dist(y, z, edge) - od / 2 for u, y, z in pts)
        front = min(p[0] for p in pts) + d.a - (0 if i in [7, 9, 10, 12] else od / 2)
        if i == 11:
            c = min(
                d.bi / 2 - abs(pts[0][2]),
                d.ytie - od / 2,
                d.h - d.ytie - od / 2,
                # 平切头下缘至翼板斜底的法线，不用竖向距离代替净保护层。
                conc_dist(d.ytie + od / 2, pts[0][2], edge),
            )
        cover[i] = min(cover.get(i, 1e9), front, c)
    pairs = {}
    for (i, key, r, x), (j, other, s, y) in combinations(items, 2):
        pair = f"N{min(i, j)}-N{max(i, j)}"
        limit = pairs[pair][0] + r + s if pair in pairs else 1e5
        if x.gap2(y) >= limit**2:
            continue
        gap = sqrt(x.closest(y, limit**2)) - r - s
        if pair not in pairs or gap < pairs[pair][0]:
            pairs[pair] = (gap, key, other)
    # 单道箍筋的两个自由钩头不能互穿。
    hook = hoop(0, step)
    n = ceil(135 / step) + 2
    hook_gap = sqrt(Tree(hook[:n]).closest(Tree(hook[-n:]))) - d.dt
    c3 = min(conc_dist(y, z, edge) - d.OD[22] / 2 for u, y, z in main(3, 1, 0.1)[1:902])
    return {
        "covers": [{"i": i, "c": cover[i]} for i in sorted(cover)],
        "pairs": pairs,
        "minGap": min(row[0] for row in pairs.values()),
        "hookGap": hook_gap,
        "upper": upper_gap(),
        "c3": c3,
        "weld": weld_space(step),
        "probe": probe_access(),
        "count": len(items),
        "minCover": min(cover.values()),
    }


if __name__ == "__main__":
    result = survey(80)
    print(result["covers"], result["hookGap"], result["c3"])
    print(
        {
            p: tuple(round(x, 3) for x in row)
            for p, row in result["pairs"].items()
            if row[0] < 3 or p.startswith("N3-")
        }
    )
