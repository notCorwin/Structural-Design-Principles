"""E 梁端三维弹性核验，半宽六节点直棱柱，单位 N、mm、MPa。

左端八孔同轴贯通，翼板悬挑按实体建模。自平衡 Neumann 端力，
仅在对称中面保留三个消除刚体运动的标量约束。独立于平面模型。
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from itertools import pairwise
from math import ceil, pi, sqrt

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix, tril
from scipy.spatial import Delaunay, cKDTree
from sources import DES, HERE, data, need

EC = 32775.0
NU = 0.2
MU = EC / (2 * (1 + NU))
LAM = MU * (2 * NU) / (1 - 2 * NU)
W = 420
H = 1900
T = 280
B = 1540
START = -560.0
RAD = 27.0
HALF_PAD = 180
HOLES = np.array([[float(r["u"]), float(r["y"])] for r in data(19)[:8]])
AREAW = W * (H - T)
AREAF = B * T
Y0 = (AREAW * (H + T) / 2 + AREAF * T / 2) / (AREAW + AREAF)
INERTIA = AREAW * ((H - T) ** 2 / 12 + ((T + H) / 2 - Y0) ** 2) + AREAF * (
    T**2 / 12 + (T / 2 - Y0) ** 2
)
GRIDS = [
    (100, 19, 16, (0, 80, 150, 180, 210, 325, 475, 625, 770)),
    (74, 14, 24, (0, 60, 110, 150, 180, 195, 210, 300, 420, 540, 660, 770)),
    (
        55,
        10,
        36,
        (0, 46, 88, 122, 150, 168, 180, 195, 204, 210, 280, 370, 470, 570, 670, 770),
    ),
    (
        55,
        10,
        56,
        (
            0,
            46,
            88,
            122,
            150,
            168,
            176,
            180,
            184,
            190,
            196,
            202,
            207,
            210,
            280,
            370,
            470,
            570,
            670,
            770,
        ),
    ),
    (
        55,
        10,
        80,
        (
            0,
            46,
            88,
            122,
            150,
            168,
            176,
            180,
            183,
            186,
            189,
            192,
            195,
            198,
            201,
            204,
            207,
            210,
            280,
            370,
            470,
            570,
            670,
            770,
        ),
    ),
]


def line(keys, dx):
    return np.concatenate(
        [np.linspace(l, r, 1 + ceil((r - l) / dx))[:-1] for l, r in pairwise(keys)]
        + [keys[-1:]]
    )


def xygrid(end, h, small, n, steel_radius=0.0):
    x = line([START, -390, -220, -170, -120, 0, 120, 170, 220, 540, 1250, 2200, end], h)
    y = line([0, T, 620, 1110, 1500, 1730, H], h)
    p = np.column_stack((np.tile(x, len(y)), np.repeat(y, len(x))))

    def refine(bnds, step):
        nonlocal p
        for left, right, top, bot in bnds:
            u, v = np.mgrid[left:right:step, top:bot:step]
            extra = np.column_stack((u.flatten(), v.flatten()))
            p = np.vstack([p, extra[cKDTree(p).query(extra)[0] > 0.71 * step]])

    refine(
        [(-440, 180, 300, 730), (-440, 180, 1020, 1580), (-300, 300, 1640, 1880)],
        h * 0.5,
    )
    refine([(-340, 8, 313, 562), (-340, 8, 1180, 1450)], small)
    rad = np.min(np.linalg.norm(p[:, None] - HOLES[None, :], axis=2), axis=1)
    p = p[rad > 44 + 0.45 * small]
    for a in HOLES:
        p = np.vstack((p, a))
        for r, sub in (
            [
                (8, n // 3),
                (steel_radius, n),
                (20, n),
                (24, n),
                (RAD, n),
                (29.5, n),
                (33, n),
                (37, n),
                (43, n),
            ]
            if steel_radius
            else [
                (11, n // 4),
                (17, n // 2),
                (21, n // 2),
                (24.5, n),
                (RAD, n),
                (29, n),
                (32, n),
                (36, n),
                (43, n),
            ]
            if n > 60
            else [
                (12, n // 3),
                (19, n // 2),
                (23, n),
                (RAD, n),
                (30, n),
                (35, n),
                (43, n),
            ]
            if n > 40
            else [(14, n // 2), (RAD, n), (35, n), (43, n)]
        ):
            t = np.arange(sub) * 2 * pi / sub
            p = np.vstack([p, a + r * np.column_stack([np.cos(t), np.sin(t)])])
    p = np.unique(p.round(8), axis=0)
    tri = []
    for idx in [np.where(p[:, 1] <= T)[0], np.where(p[:, 1] >= T)[0]]:
        tri.extend(idx[Delaunay(p[idx]).simplices])
    tri = np.array(tri)
    area = np.linalg.det(p[tri][:, 1:] - p[tri][:, :1]) / 2
    need(
        area.min() > 0.01 and abs(area.sum() - H * (end - START)) < 0.01, "三维划分面积"
    )
    return p, tri, area


@dataclass
class End:
    level: int
    end: int = 3800

    pin_count = 3
    steel_radius = 0.0

    def profile(self):
        return GRIDS[self.level]

    def __post_init__(self):
        h, small, n, layers = self.profile()
        self.h = h
        self.n = n
        p, t, area = xygrid(self.end, h, small, n, self.steel_radius)
        self.layers = layers
        self.nxy = len(p)
        self.nt = len(t)
        self.p = p
        self.t = t
        self.area = area
        self.c = p[t].mean(axis=1)
        dist = np.linalg.norm(self.c[:, None, :] - HOLES, axis=2)
        self.r = np.min(dist, axis=1)
        self.near = dist.argmin(axis=1)
        self.void = self.r < RAD
        target = 8 * n / 2 * RAD**2 * np.sin(2 * pi / n)
        need(abs(area[self.void].sum() - target) < 0.01, "孔投影面积")
        # 验证每个孔的多边形边均由孔内外各一枚三角形共用。
        edge = np.sort(
            np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1
        )
        boundary, count = np.unique(edge, axis=0, return_counts=True)
        edge1 = boundary[count == 1]
        frontier = p[edge1].mean(axis=1)
        need(
            count.max() == 2
            and np.all(
                (frontier[:, 0] == START)
                | (frontier[:, 0] == self.end)
                | (frontier[:, 1] == 0)
                | (frontier[:, 1] == H)
            ),
            "三角网格未连续",
        )
        cells = []
        mesh = []
        xyz = []
        idx = 0
        for z in layers:
            keep = np.where(p[:, 1] <= (H if z <= 210 else T))[0]
            nodes = np.full(len(p), -1, dtype=np.int32)
            nodes[keep] = np.arange(idx, idx + len(keep))
            idx += len(keep)
            mesh.append(nodes)
            xyz.append(np.column_stack([p[keep], np.ones(len(keep)) * z]))
        self.xyz = np.vstack(xyz)
        self.map = mesh
        self.cells = []
        for k, (z0, z1) in enumerate(pairwise(layers)):
            sel = np.where(self.c[:, 1] <= (H if z1 <= 210 else T))[0]
            conn = np.column_stack([mesh[k][t[sel]], mesh[k + 1][t[sel]]])
            need(conn.min() >= 0, "翼板交界未连接")
            self.cells.append((sel, conn, z0, z1))
            cells.append(len(sel))
        self.count = sum(cells)
        self.size = 3 * len(self.xyz)
        self.fixed = np.r_[
            3 * np.arange(self.nxy) + 2,
            3 * self.at(self.end, 0),
            3 * self.at(self.end, 0) + 1,
            3 * self.at(self.end, H),
        ]
        self.grad = np.linalg.inv(
            np.concatenate([np.ones((len(t), 3, 1)), p[t]], axis=2)
        )[:, 1:, :].transpose(0, 2, 1)
        vol = sum(area[s].sum() * (z1 - z0) for s, _, z0, z1 in self.cells)
        need(abs(vol - (AREAW + AREAF) * (self.end - START) / 2) < 0.1, "半宽体积")

    def at(self, u, y):
        (idx,) = np.flatnonzero((self.p[:, 0] == u) & (self.p[:, 1] == y))
        return idx

    def element(self, sel, height, lam=LAM, mu=MU):
        # ∫ N_i,a N_j,b dV 的平面内项、跨厚项和耦合项均精确积分。
        d = self.grad[sel]
        ar = self.area[sel]
        u = np.arange(6) % 3
        sign = np.repeat([-1, 1], 3)
        G = np.zeros((len(d), 6, 3, 6, 3))
        g = d[:, u, :]
        tensor = np.einsum("kia,kjb->kiajb", g, g)
        m = np.where(sign[:, None] == sign, 1 / 3, 1 / 6) * height
        G[:, :, :2, :, :2] = tensor * m[None, :, None, :, None]
        G[:, :, 2, :, 2] = (
            np.outer(sign, sign) * np.where(u[:, None] == u, 1 / 6, 1 / 12) / height
        )
        G[:, :, :2, :, 2] = g[:, :, :, None] * sign / 6
        G[:, :, 2, :, :2] = G[:, :, :2, :, 2].transpose(0, 3, 1, 2)
        K = lam * G + mu * G.transpose(0, 1, 4, 3, 2)
        trace = G.trace(axis1=2, axis2=4)
        for j in range(3):
            K[:, :, j, :, j] += mu * trace
        return K.reshape((-1, 18, 18)) * ar[:, None, None]

    region_count = 4

    def blocks(self, sel, z0, z1):
        # 实体、内芯和外 30 mm 封口带共用网格，按材料域分开装配。
        shell = 2 if z0 >= 180 else 1
        loc = np.where(self.void[sel], shell, 0)
        loc[(loc == 2) & (self.near[sel] == 7)] = 3
        for num in [0, shell, 3]:
            yield num, loc == num, LAM, MU

    def matrices(self):
        regions = [csc_matrix((self.size, self.size)) for _ in range(self.region_count)]
        i, j = np.tril_indices(18)
        for sel, conn, z0, z1 in self.cells:
            for num, mask, lam, mu in self.blocks(sel, z0, z1):
                if not np.any(mask):
                    continue
                elem = self.element(sel[mask], z1 - z0, lam, mu)
                ind = (
                    3 * conn[mask][:, :, None] + np.arange(3, dtype=np.int32)
                ).reshape((-1, 18))
                l = ind[:, i].flatten()
                r = ind[:, j].flatten()
                half = coo_matrix(
                    (elem[:, i, j].flatten(), (np.maximum(l, r), np.minimum(l, r))),
                    shape=regions[0].shape,
                ).tocsc()
                regions[num] += half + tril(half, -1).T
        return regions

    def forces(self, offset=0, pressure=180, patch=False):
        # 端面切应力按 Q(y) 分配，正应力使载荷对支承斑中心自平衡。
        f = np.zeros_like(self.xyz)
        unit = 1.0e6
        a = 1 / sqrt(3)
        for k, (z0, z1) in enumerate(pairwise(self.layers)):
            for x in [START, self.end] if patch else [self.end]:
                right = np.flatnonzero((self.p[:, 0] == x) & (self.map[k + 1] >= 0))
                for i, j in pairwise(right):
                    y0, y1 = self.p[[i, j], 1]
                    for t in ((1 - a) / 2, (1 + a) / 2):
                        y = (1 - t) * y0 + t * y1
                        if patch:
                            load = np.array([1 if x > 0 else -1, 0, 0.0])
                        else:
                            ycut = min(T, y)
                            flow = W * y * (Y0 - y / 2) + (B - W) * ycut * (
                                Y0 - ycut / 2
                            )
                            load = (
                                unit
                                / INERTIA
                                * np.array(
                                    [
                                        (self.end - offset) * (y - Y0),
                                        flow / (B if y < T else W),
                                        0.0,
                                    ]
                                )
                            )
                        net = load * (z1 - z0) * (y1 - y0) / 4
                        for layer in (k, k + 1):
                            f[self.map[layer][i]] += (1 - t) * net
                            f[self.map[layer][j]] += t * net
            if patch or z1 > pressure:
                continue
            down = np.flatnonzero(
                (self.p[:, 1] == H) & (abs(self.p[:, 0] - offset) <= 170)
            )
            for i, j in pairwise(down):
                a0, b0 = self.p[[i, j], 0]
                for layer in (k, k + 1):
                    f[self.map[layer][[i, j]], 1] -= (
                        unit / (2 * pressure * 340) * (b0 - a0) * (z1 - z0) / 4
                    )
        # 验证纵、竖向合力及绕 z 轴的力矩；横向对称约束承担其余反力矩。
        err = max(
            abs(f.sum(axis=0)).max() / unit,
            abs(self.xyz[:, 0] @ f[:, 1] - self.xyz[:, 1] @ f[:, 0])
            / (unit * self.end),
        )
        need(
            err < 1e-9 and (patch or abs(f[f[:, 1] < 0, 1].sum() + unit / 2) < 0.001),
            ("端力", err),
        )
        return f.ravel()


def factor(K, free, F):
    # 对称正定，按下三角输入 CHOLMOD。
    from cvxopt import cholmod, matrix, spmatrix

    a = tril(K[free][:, free], format="coo")
    A = spmatrix(a.data, a.row.astype(np.int64), a.col.astype(np.int64), size=a.shape)
    vec = matrix(F[free, :])
    cholmod.linsolve(A, vec)
    sol = np.zeros(F.shape)
    sol[free, :] = np.asarray(vec)
    return sol


def displacements(body, K, f):
    valid = K.diagonal() > 0
    valid[body.fixed] = False
    free = valid.nonzero()[0]
    sol = factor(K, free, f)
    work = np.sum(sol * f, axis=0)
    internal = K @ sol
    # 由于对称面可产生非零横向反力，平衡只查面内及无约束自由度。
    err = np.linalg.norm((internal - f)[free, :], axis=0) / np.linalg.norm(
        f[free, :], axis=0
    )
    fix = abs((internal - f)[body.fixed[-body.pin_count :], :]).max() / 1e6
    energy = abs(np.sum(sol * internal, axis=0) / work - 1)
    worst = float(max(max(err), fix, max(energy)))
    need(worst < 1e-6 and min(work) > 0, ("三维求解残差", worst))
    return sol.reshape((-1, 3, f.shape[1])), worst


def patch_check(b, regions):
    sol = b.xyz.copy()
    sol[:, 0] -= b.end
    sol[:, 1:] *= -NU
    sol /= EC
    f = b.forces(patch=True)
    residual = sum(K @ sol.ravel() for K in regions) - f
    ratio = float(np.linalg.norm(residual) / np.linalg.norm(f))
    need(ratio < 1.0e-8, ("常应变场", ratio))
    return ratio


def gather(b, sol):
    # 在各单元形心恢复六个应力分量，孔内填料不混入原混凝土应力统计。
    tensor = []
    pt = []
    near = []
    weights = []
    rad = []
    for sel, conn, z0, z1 in b.cells:
        choose = (~b.void[sel]) & (b.r[sel] < 90)
        if not np.any(choose):
            continue
        ids = sel[choose]
        dis = sol[conn[choose]]
        # ∂u/∂x,∂u/∂y 取两面的平均值，∂u/∂z 取两面三节点均值之差。
        k = np.einsum("kiab,kij->kbaj", 0.5 * (dis[:, :3] + dis[:, 3:]), b.grad[ids])
        dz = (dis[:, 3:].mean(axis=1) - dis[:, :3].mean(axis=1)) / (z1 - z0)
        grad = np.concatenate([k, dz.transpose(0, 2, 1)[:, :, :, None]], axis=3)
        sig = MU * (grad + grad.swapaxes(-2, -1)) + LAM * np.trace(
            grad, axis1=2, axis2=3
        )[:, :, None, None] * np.eye(3)
        tensor.append(sig)
        pt.append(np.column_stack([b.c[ids], np.full(len(ids), 0.5 * (z0 + z1))]))
        near.append(b.near[ids] + 1)
        weights.append(b.area[ids] * (z1 - z0))
        rad.append(b.r[ids])
    fields = np.concatenate(tensor)
    zones = np.column_stack(
        (
            np.vstack(pt),
            np.concatenate(near),
            np.concatenate(weights),
            np.concatenate(rad),
        )
    )
    need(len(zones) == len(fields), "结果分区")
    return fields, zones


def estimate(s, z):
    major = np.linalg.eigvalsh(s)[:, 2]
    x, y, depth, idx, wt, _rad = z.T
    inode = major.argmax()
    out = {
        "peak": float(major[inode]),
        "hole": int(idx[inode]),
        "x": float(x[inode]),
        "y": float(y[inode]),
        "z": float(depth[inode]),
    }

    def percentile(ok):
        ix = np.argsort(major[ok])
        weights = wt[ok][ix]
        return float(
            major[ok][ix[np.searchsorted(weights.cumsum(), 0.95 * weights.sum())]]
        )

    vals = [percentile(idx == i) for i in range(1, 9)]
    out.update(
        q95=max(vals),
        qhole=1 + int(np.argmax(vals)),
        face95=percentile((idx == 8) & (depth > 180)),
        middle95=percentile((idx == 8) & (depth < 90)),
        face=float(max(major[(idx == 8) & (depth > 180)])),
        middle=float(max(major[(idx == 8) & (depth < 90)])),
    )
    return out, major


def sensors(body, sol, index=None):
    # D-H-08 外表面两个 70 mm 虚拟标距与下缘 42 mm 短弦。
    # 读取 z=210 面的插值位移，返回每 MN 增量下的长度增量（μm）。
    tri = body.p[body.t]
    if index is None:
        index = body.map[body.layers.index(210)]

    def readout(du, dy, coord):
        target = HOLES[7] + (du, dy)
        mask = np.where(
            (tri.min(axis=1) <= target + 1e-8).all(axis=1)
            & (tri.max(axis=1) >= target - 1e-8).all(axis=1)
            & ~body.void
        )[0]
        for i in mask:
            weights = np.linalg.solve(
                np.vstack((tri[i].T, np.ones(3))), np.r_[target, 1]
            )
            if min(weights) > -1e-8:
                return float(weights @ sol[index[body.t[i]], coord])
        raise ValueError("传感器参考坐标未落入混凝土")

    return {
        "horizontal": 1000 * (readout(35, 0, 0) - readout(-35, 0, 0)),
        "vertical": 1000 * (readout(0, 35, 1) - readout(0, -35, 1)),
        "chord": 1000 * (readout(21, 28, 0) - readout(-21, 28, 0)),
    }


def scan(level, end=3800, retain=False):
    b = End(level, end)
    regions = b.matrices()
    patch = patch_check(b, regions)
    loads = np.column_stack([b.forces(v) for v in [0, -50, 50]] + [b.forces(0, 150)])
    disp, error = displacements(b, regions[0], loads)
    s, z = gather(b, disp)
    # 主梁二期作用锁定前保留自重产生的空孔应力。标准值增量在填孔后加载。
    w = DES["endFE"]
    first = DES["lift"]["rig"] / 1000
    g = (
        19.96 / 2 * 27 * (W * (H - T) + 2100 * T) / 1.0e6
        + 1.5 * 27 * 0.32 * 1.25 * 1.68
    ) / 1000
    r = DES["bearing"]["rk"] / 1000
    need(
        max(abs(first - w["r0"]), abs(g - w["rb"]), abs(r - w["rs"])) < 1.0e-6,
        "阶段反力",
    )
    gauges = {"标准空孔": sensors(b, disp[:, :, 0])}

    def fill(name, core, shell, single=None):
        nonlocal error
        q, e = displacements(
            b,
            regions[0]
            + core * regions[1]
            + shell * regions[2]
            + (shell if single is None else single) * regions[3],
            loads[:, [0, 3]],
        )
        error = max(error, e)
        gauges[name] = sensors(b, q[:, :, 0])
        if name == "标准半模":
            gauges["承宽300"] = sensors(b, q[:, :, 1])
        return gather(b, q)[0]

    half = fill("标准半模", 0.5, 0.5)
    solid = fill("标准同质", 1, 1)
    defect = fill("孔口空30", 0.5, 0)
    cases = {
        "首吊-50": first * s[:, 1],
        "首吊+0": first * s[:, 0],
        "首吊+50": first * s[:, 2],
        "标准同质": g * s[:, 0] + (r - g) * solid[:, 0],
        "标准半模": g * s[:, 0] + (r - g) * half[:, 0],
        "标准空孔": r * s[:, 0],
        "孔口空30": g * s[:, 0] + (r - g) * defect[:, 0],
        "承宽300": g * s[:, 3] + (r - g) * half[:, 1],
    }
    if level >= 2:
        proof = fill("九成模", 0.90, 0.90)
        cases["九成模"] = g * s[:, 0] + (r - g) * proof[:, 0]
        cases["九成加荷"] = g * s[:, 0] + (r * 1.05 - g) * proof[:, 0]
    if retain:
        fourth = fill("四分之一模", 0.25, 0.25)
        local = fill("八号局部", 0.50, 0.50, 0.0)
        cases["八号局部"] = g * s[:, 0] + (r - g) * local[:, 0]
        missing = fill("九成局部", 0.90, 0.90, 0.0)
        cases["九成局部"] = g * s[:, 0] + (r - g) * missing[:, 0]
        cases["四分之一模"] = g * s[:, 0] + (r - g) * fourth[:, 0]
    result = []
    values = {}
    for name, stress in cases.items():
        out, peaks = estimate(stress, z)
        values[name] = peaks
        for key in ("horizontal", "vertical", "chord"):
            out[key] = gauges.get(name, {}).get(key)
        result.append(
            dict(
                level=level,
                end=end,
                nodes=len(b.xyz),
                cells=b.count,
                dofs=b.size,
                patch=patch,
                error=error,
                case=name,
                **out,
            )
        )
    ring = []
    if retain:
        # 第 8 孔最内层混凝土，取与洞边有一条公共边的三角形。
        tags = []
        for idx, conn, z0, z1 in b.cells:
            choose = (~b.void[idx]) & (b.r[idx] < 90)
            local = b.p[b.t[idx[choose]]]
            mask = (abs(np.linalg.norm(local - HOLES[7], axis=2) - RAD) < 1e-5).sum(
                axis=1
            ) == 2
            tags.extend((k, z0, z1) for k in mask)
        need(len(tags) == len(z), "孔缘对照")
        for i, (keep, lo, hi) in enumerate(tags):
            if not keep:
                continue
            px, py, zmid, _j, weight, rad = z[i]
            theta = np.degrees(np.arctan2(py - HOLES[7, 1], px - HOLES[7, 0])) % 360
            ring.append(
                dict(
                    u=float(px),
                    y=float(py),
                    z=float(zmid),
                    z0=lo,
                    z1=hi,
                    angle=float(theta),
                    radius=float(rad),
                    volume=float(weight),
                    **{k: float(v[i]) for k, v in values.items()},
                )
            )
        ring.sort(key=lambda x: (x["z"], x["angle"]))
        need(len(ring) == b.n * b.layers.index(210), "孔边单元不全")
    return result, ring


def summarize(records, ring):
    refs = {(int(q["level"]), q["end"], q["case"]): q for q in records}
    fine = [q for q in records if q["level"] == 4]
    need(
        len(fine) == 13 and len(records) == len(refs) == 57 and len(ring) == 1360,
        "局部工况或孔缘场缺失",
    )

    def change(i, j, field):
        return max(
            abs(a[field] / refs[(*j, k)][field] - 1)
            for (l, e, k), a in refs.items()
            if (l, e) == i and (*j, k) in refs
        )

    need(all(t["hole"] == 8 for t in records), "孔周控制部位已变")
    row = {t["case"]: t for t in fine}
    need(
        row["九成加荷"]["peak"] < 2.65 and row["九成局部"]["peak"] > 2.65,
        "需重新评估孔周控制条件",
    )
    need(
        row["九成模"]["peak"] < row["标准半模"]["peak"] < row["标准空孔"]["peak"],
        "刚度筛查",
    )
    checks = [
        {
            "level": g[0],
            "end": g[1],
            "quantity": field,
            "delta": change(g, other, field),
        }
        for g, other in [
            ((0, 3800), (1, 3800)),
            ((1, 3800), (2, 3800)),
            ((2, 3800), (3, 3800)),
            ((3, 3800), (4, 3800)),
            ((1, 5700), (1, 3800)),
        ]
        for field in ("peak", "q95")
    ]
    critical = max(ring, key=lambda q: q["八号局部"])
    return {
        "assumed": 0.9,
        "benchmark": 2.65,
        "mesh": checks,
        "levels": [refs[(i, 3800, "标准半模")] for i in range(5)],
        "error": max(x["error"] for x in records),
        "patch": max(x["patch"] for x in records),
        "test": fine,
        "hot": critical,
        "ns": len(ring),
        "cases": len(records),
        "controls": 8,
        "qchange": change((3, 3800), (4, 3800), "q95"),
        "pchange": change((3, 3800), (4, 3800), "peak"),
        "qremote": change((1, 5700), (1, 3800), "q95"),
        "premote": change((1, 5700), (1, 3800), "peak"),
    }


def prism_review():
    records = []
    for i, x in [(0, 3800), (1, 3800), (1, 5700), (2, 3800), (3, 3800), (4, 3800)]:
        res, ring = scan(i, x, retain=i == 4)
        records.extend(res)
        print(
            f"三维端块，实际长度 {x + 560} mm，网格 {i + 1}，棱柱 {res[0]['cells']} 个。",
            flush=True,
        )
    return summarize(records, ring), records, ring


def generate():
    summary, logs, trace = prism_review()
    for name, records in [
        ("P01-三维端区工况.csv", logs),
        ("P02-八号孔缘测点.csv", trace),
    ]:
        with (HERE / name).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(records[0]))
            w.writeheader()
            w.writerows(records)
    (HERE / "端区空间复核.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print("端区空间模型完成。", summary["cases"], "工况。")


if __name__ == "__main__":
    generate()
