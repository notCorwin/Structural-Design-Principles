"""梁端孔群应力敏感性。分片常应变三角形，平面应力，力 N、距离 mm。
上缘按预制板宽，下缘按腹板宽。圆孔逐一剖分，灌浆后以等效弹模扰动。
本解用于选择首件量测位置。开裂、粘结滑移、三维局压须另行专项复核。
"""

from __future__ import annotations

import itertools
from math import ceil, pi

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay

import layout as g
from analysis import EC, export_csv

HOLES = np.array([(x, y) for x in g.HOLE_U[:2] for y in g.HOLE_Y], dtype=float)
R = g.HOLE_D / 2
NU = 0.20
MAT = (
    EC
    / (1 - NU**2)
    * np.array([[1.0, NU, 0.0], [NU, 1.0, 0.0], [0.0, 0.0, (1 - NU) / 2]])
)
SPREAD = (g.PAD.long - g.PAD.reduce) / 2


def series(parts, dx):
    return np.unique(
        np.concatenate(
            [
                np.linspace(a, b, ceil((b - a) / dx) + 1)
                for a, b in itertools.pairwise(parts)
            ]
        )
    )


def grid(dx, n, end, centres=HOLES):
    """板、腹分开三角化，共用交界节点。全孔和空孔采用完全相同的边界网格。"""
    xs = series(
        [
            g.U0,
            -SPREAD - 50,
            -SPREAD,
            -SPREAD + 50,
            0,
            SPREAD - 50,
            SPREAD,
            SPREAD + 50,
            450,
            950,
            g.H,
            end,
        ],
        dx,
    )
    ys = series([0, g.T, 600, 1150, 1510, g.H], dx)
    p = np.stack(np.meshgrid(xs, ys), axis=-1).reshape(-1, 2)
    # 孔周细化。避开板底边，用共节点传递板肋间牵引。
    fine = dx / 3

    def add(q, min_gap):
        from scipy.spatial import cKDTree

        nonlocal p
        q = q[cKDTree(p).query(q)[0] > min_gap]
        p = np.vstack((p, q))

    for a, b in ((g.T + fine, 625), (1130, 1530)):
        q = np.stack(
            np.meshgrid(
                np.arange(
                    max(g.U0 + fine, min(centres[:, 0]) - 170),
                    max(centres[:, 0]) + 170,
                    fine,
                ),
                np.arange(a, b, fine),
            ),
            axis=-1,
        ).reshape(-1, 2)
        add(q, 0.72 * fine)
    r = np.min(np.linalg.norm(p[:, None, :] - centres[None, :, :], axis=2), axis=1)
    p = p[r > 43 + fine * 0.4]
    for c in centres:
        p = np.vstack([p, c])
        for rad, k in ((11, n // 3), (19, n // 2), (R, n), (35, n), (43, n)):
            t = np.arange(k) * 2 * pi / k
            p = np.vstack([p, c + rad * np.stack([np.cos(t), np.sin(t)], axis=1)])
    p = np.unique(np.round(p, 8), axis=0)
    tris = []
    for indices in (np.flatnonzero(p[:, 1] <= g.T), np.flatnonzero(p[:, 1] >= g.T)):
        loc = Delaunay(p[indices])
        tris.extend(indices[loc.simplices])
    tri = np.array(tris)
    pts = p[tri]
    a, b, c = pts.transpose(1, 0, 2)
    twice = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (
        b[:, 1] - a[:, 1]
    )
    if twice.min() < 1.0e-8:
        raise ValueError("网格有退化或负面积单元")
    xy = pts.mean(axis=1)
    r = np.linalg.norm(xy[:, None, :] - centres[None, :, :], axis=2)
    near = r.argmin(axis=1)
    dist = r.min(axis=1)
    hole = dist < R
    area = twice / 2
    if abs(area[hole].sum() - len(centres) * R * R * n * np.sin(2 * pi / n) / 2) > 0.01:
        raise ValueError("孔边界丢失")
    if abs(area.sum() - (end - g.U0) * g.H) > 0.01:
        raise ValueError("网格面积不闭合")
    return p, tri, area, xy, hole, near, dist


def tractions(p, end, offset):
    # 左端支座施加 1 MN 向上反力，右侧 Saint-Venant 边界施加自平衡的剪力和弯矩。
    P = 1.0e6
    f = np.zeros_like(p)
    base = np.flatnonzero((p[:, 1] == g.H) & (abs(p[:, 0] - offset) <= SPREAD + 1.0e-6))
    for i, j in itertools.pairwise(base):
        f[[i, j], 1] -= (p[j, 0] - p[i, 0]) / (4 * SPREAD) * P
    face = np.flatnonzero(p[:, 0] == end)
    from grillage import Bridge

    _, y0, I = Bridge().pre
    y0 *= 1000
    I *= 1.0e12
    for i, j in itertools.pairwise(face):
        a, b = p[i, 1], p[j, 1]
        for t in ((1 - 1 / np.sqrt(3)) / 2, (1 + 1 / np.sqrt(3)) / 2):
            y = a + (b - a) * t
            w = g.PC if y < g.T else g.B
            q = g.B * y * (y0 - y / 2) + (g.PC - g.B) * min(y, g.T) * (
                y0 - min(y, g.T) / 2
            )
            force = P / I * (b - a) / 2 * np.array([(end - offset) * w * (y - y0), q])
            f[i] += (1 - t) * force
            f[j] += t * force
    errf = max(abs(f.sum(axis=0))) / P
    errm = abs(p[:, 0] @ f[:, 1] - p[:, 1] @ f[:, 0]) / (P * end)
    if max(errf, errm) > 1.0e-9:
        raise ArithmeticError(("边界不平衡", errf, errm))
    return f.ravel()


def solve(grid, fill, offsets=(0,)):
    p, tri, area, c, void, _near, _dist = grid
    t = np.where(c[:, 1] < g.T, g.PC, g.B)
    co = np.where(void, fill, 1.0)
    a = p[tri]
    delta = np.roll(a, -1, axis=1) - np.roll(a, 1, axis=1)
    B = np.zeros((len(tri), 3, 6))
    B[:, 0, ::2] = B[:, 2, 1::2] = delta[:, :, 1] / (2 * area[:, None])
    B[:, 1, 1::2] = B[:, 2, ::2] = -delta[:, :, 0] / (2 * area[:, None])
    k = (B.transpose(0, 2, 1) @ MAT @ B) * (co * area * t)[:, None, None]
    dof = (2 * tri[:, :, None] + np.array([0, 1])).reshape(-1, 6)
    K = coo_matrix(
        (k.ravel(), (np.repeat(dof, 6, axis=1).ravel(), np.tile(dof, 6).ravel())),
        shape=(p.size, p.size),
    ).tocsc()
    right = np.flatnonzero(p[:, 0] == max(p[:, 0]))
    fixed = [2 * right[0], 2 * right[0] + 1, 2 * right[-1]]
    free = np.setdiff1d(np.flatnonzero(K.diagonal() > 0), fixed)
    f = np.column_stack([tractions(p, p[:, 0].max(), off) for off in offsets])
    u = np.zeros_like(f)
    u[free] = spsolve(K[free, :][:, free], f[free]).reshape((len(free), -1))
    res = max(np.abs(K @ u - f).max(), 0) / 1.0e6
    st = (MAT @ B @ u[dof]) * co[:, None, None]
    work = (f * u).sum(axis=0) / 2
    return {off: (st[:, :, i], work[i], res) for i, off in enumerate(offsets)}


def principal(s):
    mid = (s[:, 0] + s[:, 1]) / 2
    dev = np.hypot((s[:, 0] - s[:, 1]) / 2, s[:, 2])
    return mid + dev, mid - dev


def quantile(x, w, q):
    idx = np.argsort(x)
    return x[idx[np.searchsorted(np.cumsum(w[idx]), w.sum() * q)]]


def summary(mesh, stress):
    _p, _t, area, pos, void, near, d = mesh
    a, b = principal(stress)
    mask = (~void) & (d < 90)
    if not mask.any():
        raise ArithmeticError("缺孔周单元")
    j = np.where(mask, a, -np.inf).argmax()
    # 实体混凝土上距孔心 90 mm 内的峰值与按面积加权的 95% 分位。
    q = [
        quantile(a[mask & (near == k)], area[mask & (near == k)], 0.95)
        for k in range(len(HOLES))
    ]
    return dict(
        t=float(a[j]),
        c=-b[mask].min(),
        u=pos[j, 0],
        y=pos[j, 1],
        hole=int(near[j]) + 1,
        q95=max(q),
        control=int(np.argmax(q)) + 1,
        **{f"Q{j + 1:02}": x for j, x in enumerate(q)},
    )


def evaluate(b, lift, br, uls, resolve=True):
    rows = []
    record = None
    # 支座横向对称，首吊偏位 ±50 对比。支承反力换为 MN。
    rb = b.steel_stages(0)[2] / 1000
    rs = br["rk"] / 1000
    r0 = lift["rig"] / 1000
    for dx, n, end in [
        (60, 16, 3800),
        (40, 24, 3800),
        (24, 40, 3800),
        (40, 24, 5700),
        (16, 56, 3800),
    ]:
        mesh = grid(dx, n, end)
        free = solve(mesh, 0.0, (-50, 0, 50))
        half = solve(mesh, 0.5)
        full = solve(mesh, 1.0)
        s0, w0, e0 = free[0]
        fields = []
        for off in (-50, 0, 50):
            s, w, err = free[off]
            fields.append((f"首吊{off:+}", s * r0, err, w))
        for tag, val in [("同质", full), ("半模", half), ("空孔", free)]:
            s, w, err = val[0]
            fields.append(("标准" + tag, s0 * rb + s * (rs - rb), max(e0, err), w))
        # 全反力净孔应力量级。只作局部复核输入，不直接与材料强度作放行判定。
        fields.append(("设计空孔", s0 * uls / 1000, e0, w0))
        for case, st, err, w in fields:
            r = dict(
                case=case,
                dx=dx,
                sides=n,
                end=end,
                nodes=len(mesh[0]),
                triangles=len(mesh[1]),
                error=err,
                energy=w,
                **summary(mesh, st),
            )
            rows.append(r)
        if dx == 16:
            record = (mesh, fields)
    export_csv("E27-穿孔区平面应力", rows)
    fine = [r for r in rows if r["dx"] == 16]
    stages = ["首吊+0", "标准同质", "标准半模", "标准空孔", "设计空孔"]

    def sensitive(end, dx):
        def take(x, label):
            return next(
                r
                for r in rows
                if r["end"] == x[0] and r["dx"] == x[1] and r["case"] == label
            )["q95"]

        return max(abs(take((end, dx), s) / take((3800, 40), s) - 1) for s in stages)

    if resolve:
        mesh, fields = record
        p, t, _area, _q, hole, _near, d = mesh
        idx = (~hole) & (d < 200)
        # 孔边局部单元在表中保留三角形真坐标，图件从该表绘制。
        soc = [principal(st)[0] for _, st, _, _ in fields]
        out = []
        for eid in np.flatnonzero(idx):
            rec = {"id": int(eid) + 1}
            for j, node in enumerate(t[eid]):
                rec[f"u{j}"], rec[f"y{j}"] = p[node]
            rec.update({r[0]: s[eid] for r, s in zip(fields, soc)})
            out.append(rec)
        export_csv("E28-孔周三角形", out)
    return {
        "cases": fine,
        "err": max(r["error"] for r in rows),
        "r0": r0,
        "rb": rb,
        "rs": rs,
        "mesh_change": sensitive(3800, 16),
        "end_change": sensitive(5700, 40),
        "worst": max(fine[:3], key=lambda r: r["q95"]),
        "n": len(rows),
    }


def compare(b, lift, br):
    """固定传入的反力上限，只改变孔位来分离几何效应。较小网格跨列对比。"""
    rows = []
    r0 = lift["rig"] / 1000
    rb = b.steel_stages(0)[2] / 1000
    rs = br["rk"] / 1000
    for x in (-323, -225, -127, -29):
        centre = x + g.DENSE / 2
        holes = np.array(
            [(a, y) for a in (x, x + g.DENSE) for y in g.HOLE_Y], dtype=float
        )
        mesh = grid(24, 40, 3800, holes)
        void = solve(mesh, 0.0, (-50, 0, 50))
        half = solve(mesh, 0.5)
        solid = solve(mesh, 1.0)
        w = void[0][0]
        values = [
            summary(mesh, s)
            for s in [
                *[void[o][0] * r0 for o in (-50, 0, 50)],
                w * rb + solid[0][0] * (rs - rb),
                w * rb + half[0][0] * (rs - rb),
                w * rs,
            ]
        ]
        rows.append(
            {
                "start": x,
                "end": x + g.DENSE,
                "centre": centre,
                "face": g.PROLONG + x - R,
                "lifting": max(r["t"] for r in values[:3]),
                "solid": values[-3]["t"],
                "half": values[-2]["t"],
                "open": values[-1]["t"],
                "q95": values[-2]["q95"],
                "adopted": (centre == g.RIB),
            }
        )
    export_csv("E29-孔位比选", rows)
    return rows
