"""全宽梁端。分离实心贯通筋、环浆及混凝土，比较相同缺浆量在三处的影响。
坐标、外力和形函数沿用 prism，网格、材料分区和六个刚体约束重新建立。
"""

from __future__ import annotations

import csv
from math import pi, sin

import numpy as np
from prism import LAM, MU, RAD, End, H, displacements, gather, patch_check, sensors
from sources import DES, HERE, need

GRIDS = [
    (125, 24, 20, (0, 15, 70, 125, 150, 180, 195, 210, 395, 580, 770)),
    (
        94,
        19,
        32,
        (0, 9, 15, 22, 52, 112, 150, 172, 180, 188, 200, 210, 350, 490, 630, 770),
    ),
    (
        82,
        16,
        48,
        (
            0,
            6,
            11,
            15,
            19,
            30,
            72,
            119,
            150,
            166,
            176,
            180,
            184,
            193,
            201,
            206,
            210,
            350,
            490,
            630,
            770,
        ),
    ),
]
ES, NU_S = 200000.0, 0.30
SM = ES / (2 * (1 + NU_S))
SL = ES * NU_S / ((1 + NU_S) * (1 - 2 * NU_S))
RADIUS = 16.0
CASES = [
    ("等效九成", "same", 0.9, ()),
    ("环浆完整", "bar", 0.9, ()),
    ("环浆半模", "bar", 0.5, ()),
    ("不计钢芯", "empty", 0.9, ()),
    ("入口空段", "bar", 0.9, (3,)),
    ("出口空段", "bar", 0.9, (4,)),
    ("中部空段", "bar", 0.9, (5,)),
    ("两口空段", "bar", 0.9, (3, 4)),
]


class Solid(End):
    pin_count = 6
    steel_radius = RADIUS
    region_count = 7

    def profile(self):
        return GRIDS[self.level]

    def __post_init__(self):
        super().__post_init__()
        # 两半只共用 z=0 节点。负侧调换底、顶面以保持直棱柱的正定向。
        self.half = len(self.xyz)
        self.mirror = np.arange(self.half, dtype=np.int32)
        self.mirror[self.nxy :] += self.half - self.nxy
        self.xyz = np.vstack(
            [self.xyz, self.xyz[self.nxy :] * np.array([1.0, 1.0, -1.0])]
        )
        self.cells += [
            (sel, self.mirror[conn[:, [3, 4, 5, 0, 1, 2]]], -z1, -z0)
            for sel, conn, z0, z1 in self.cells
        ]
        a, b = self.at(self.end, 0), self.at(self.end, H)
        e = self.at(2200, 0)  # 中面内三点锁定 z 平移与两项转动
        self.fixed = np.array([3 * a, 3 * a + 1, 3 * a + 2, 3 * b, 3 * b + 2, 3 * e + 2])
        self.count *= 2
        self.size = len(self.xyz) * 3
        self.pos = self.map[self.layers.index(210)]
        self.neg = self.mirror[self.pos]
        self.core = self.r < RADIUS
        polygon = self.n * 0.5 * sin(2 * pi / self.n)
        for index in range(8):
            local = self.near == index
            for mask, ref in [
                (self.core, RADIUS**2),
                (self.void & ~self.core, RAD**2 - RADIUS**2),
            ]:
                need(
                    abs(self.area[mask & local].sum() - polygon * ref) < 0.0001,
                    "孔圈分区",
                )
        self.v_ref = (RAD**2 - RADIUS**2) * pi * 30 / 1e6
        self.v_mesh = (RAD**2 - RADIUS**2) * polygon * 30 / 1e6
        volumes = np.zeros(self.region_count)
        for sel, _, z0, z1 in self.cells:
            for k, mask, _, _ in self.blocks(sel, z0, z1):
                volumes[k] += self.area[sel[mask]].sum() * (z1 - z0)
        need(abs(1e-6 * volumes[3:6] - self.v_mesh).max() < 1e-10, "三段缺浆体积")
        need(abs(volumes[1] - volumes[-1]) < 1e-8, "钢芯体积")
        need(
            abs(volumes[2:6].sum() - 8 * 420 * self.v_mesh * 1e6 / 30) < 0.01,
            "环浆总体积",
        )

    def blocks(self, sel, z0, z1):
        # 0 主体 1 同质芯 2 正常环浆 3 入口 4 出口 5 中间 6 独立钢材。
        group = np.where(self.core[sel], 1, np.where(self.void[sel], 2, 0))
        target = (group == 2) & (self.near[sel] == 7)
        if z1 <= -180:
            group[target] = 3
        elif z0 >= 180:
            group[target] = 4
        elif z0 >= -15 and z1 <= 15:
            group[target] = 5
        for k in np.unique(group):
            yield k, group == k, LAM, MU
        if (group == 1).any():
            yield 6, group == 1, SL, SM

    def forces(self, **kw):
        pos = super().forces(**kw).reshape((-1, 3))
        pos[self.mirror] += pos[: self.half] * np.array([1.0, 1.0, -1.0])
        need(
            max(abs(pos.sum(axis=0))) < 1e-3
            and max(abs(np.cross(self.xyz, pos).sum(axis=0))) < 1.0,
            "全宽端力",
        )
        if not kw.get("patch"):
            need(abs(pos[pos[:, 1] < 0, 1].sum() + 1e6) < 1e-4, "全宽反力")
        return pos.ravel()


def fields(body, K, rhs):
    u, residual = displacements(body, K, rhs)
    stress, points = gather(body, u)
    return u[:, :, 0], stress[:, 0], points, residual


def assess(sig, pts):
    major = np.linalg.eigvalsh(sig)[:, 2]
    x, y, z, id_, wt, rad = pts.T
    k = major.argmax()

    def q(mask):
        order = np.argsort(major[mask])
        v = wt[mask][order]
        return float(major[mask][order[np.searchsorted(v.cumsum(), 0.95 * v.sum())]])

    ring = (id_ == 8) & (rad < 37)
    result = {
        "peak": float(major[k]),
        "hole": int(id_[k]),
        "u": float(x[k]),
        "y": float(y[k]),
        "z": float(z[k]),
        "q95": max(q(id_ == i) for i in range(1, 9)),
        "inlet": q(ring & (z < -180)),
        "centre": q(ring & (abs(z) < 15)),
        "outlet": q(ring & (z > 180)),
    }
    # 8 号孔外第一圈混凝土，逐层取最大主拉应力，保留其位置。
    trace = []
    for side in sorted(set(z[ring])):
        ids = np.flatnonzero(ring & (z == side))
        m = ids[major[ids].argmax()]
        trace.append(
            {
                "z": float(side),
                "u": float(x[m]),
                "y": float(y[m]),
                "peak": float(major[m]),
                "q95": q(ring & (z == side)),
            }
        )
    return result, trace


def compute(i):
    b = Solid(i)
    print("全宽网格", i + 1, len(b.xyz), "个节点，", b.count, "个棱柱", flush=True)
    matrices = b.matrices()
    patch = patch_check(b, matrices[:-1])
    rhs = b.forces()[:, None]
    empty, first, points, initial = fields(b, matrices[0], rhs)
    rb, rs = DES["endFE"]["rb"], DES["endFE"]["rs"]
    need(abs(empty[b.pos, 0] - empty[b.neg, 0]).max() < 1e-7, "空孔对称性")
    records = []
    slices = []
    for code, core, ratio, missing in CASES:
        K = matrices[0].copy()
        if core == "bar":
            K += matrices[-1]
        elif core == "same":
            K += ratio * matrices[1]
        for k in (2, 3, 4, 5):
            if k not in missing:
                K += ratio * matrices[k]
        displacement, delta, z, err = fields(b, K, rhs)
        del K
        need(np.array_equal(points, z), "空间单元")
        stress = rb * first + (rs - rb) * delta
        result, trace = assess(stress, points)
        for label, indices in [("in", b.neg), ("out", b.pos)]:
            for name, x in sensors(b, displacement, index=indices).items():
                result[label + "_" + name] = x
        if len(missing) != 1 or missing == (5,):
            need(
                max(
                    abs(result["in_" + k] - result["out_" + k])
                    for k in ("vertical", "chord", "horizontal")
                )
                < 1e-6,
                "对称测点",
            )
        records.append(
            dict(
                level=i + 1,
                case=code,
                core=core,
                grout=ratio,
                loss_l=b.v_ref * len(missing),
                loss_mesh_l=b.v_mesh * len(missing),
                nodes=len(b.xyz),
                elements=b.count,
                dof=b.size,
                sides=b.n,
                patch=patch,
                error=max(initial, err),
                **result,
            )
        )
        slices.extend(dict(level=i + 1, case=code, **v) for v in trace)
        print(
            code,
            round(result["peak"], 5),
            round(result["q95"], 5),
            round(result["in_vertical"], 5),
            round(result["out_vertical"], 5),
            flush=True,
        )
    return records, slices


def save(records, profile):
    files = [("P03-全宽分材工况.csv", records), ("P04-八号孔沿深度.csv", profile)]
    for name, rows in files:
        with (HERE / name).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def run():
    records = []
    profile = []
    for i in range(len(GRIDS)):
        states, lines = compute(i)
        records += states
        profile += lines
    save(records, profile)


if __name__ == "__main__":
    run()
