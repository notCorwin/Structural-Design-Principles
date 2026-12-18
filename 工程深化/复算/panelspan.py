"""横隔梁的同一荷位受力包络。内点影响面从两端角力与局部简支影响线合成。
在每一对子段边界施加同一个车位，端力内插中不另叠加其他车位的峰值。
"""

from __future__ import annotations

import itertools

import numpy as np

from grillage import CROWD, DEAD, GR, PAVE, PK, QK, RC, STEP, WALKS, Z


def interp(j, x, z):
    s = z - Z[j]
    return np.maximum(0, np.minimum(s, x) - s * x / STEP)


def support(j, x, z):
    """二项合并后是本横向格内分段三次型集中荷载的固端修正。"""
    s = (z - Z[j]) / STEP
    p = x / STEP
    return np.where(
        (s >= 0) & (s <= 1),
        interp(j, x, z) - STEP * s * (1 - s) * ((1 - p) * (1 - s) + p * s),
        0.0,
    )


def sweep(mesh, i, j, n=20, truck=None):
    from diaphragm import trans_influence
    from rolling import Truck

    if truck is None:
        truck = Truck(mesh)
    left, idx, _ = trans_influence(mesh, i, j, 0, "M")
    right, _, _ = trans_influence(mesh, i, j, 1, "M")
    z, tracks, a, b = mesh.lanes
    r0 = left @ tracks.T
    r1 = -right @ tracks.T
    h0 = left @ WALKS.T
    h1 = -right @ WALKS.T
    d0 = mesh.w @ (left @ DEAD)
    d1 = -mesh.w @ (right @ DEAD)
    t = mesh.w[idx]
    self_w = mesh.bridge.diaph_b * mesh.bridge.diaph_h * RC
    # 对任意相邻采样断面，同号端矩的包络加子段内简支矩给出该段上界。
    # 子段内最多一个轮迹。为涵盖与结点重合的情形，分配系数取 1.20。
    delta = STEP / n
    if delta >= 1.30:
        raise ValueError("横截面网格过疏")
    gpad = (self_w + t * PAVE) * delta**2 / 8 + t * 12 * delta / 4
    ppad = t * CROWD * delta**2 / 8
    qpad = 0.6 * (PK + QK * t) * delta / 4
    extra = GR * (1.2 * gpad + 1.4 * ((1 + mesh.bridge.impact) * qpad + ppad))
    rows = []
    for k in range(n + 1):
        p = k / n
        x = p * STEP

        def quad(lo, hi, x=x):
            u = max(lo, Z[j])
            v = min(hi, Z[j + 1])
            m = Z[j] + x
            if u >= v:
                return 0
            # 将积分区间在观测点切开，两点 Gauss 对每一侧三次式精确。
            cuts = [u] + ([m] if u < m < v else []) + [v]
            return sum(
                (bb - aa)
                / 2
                * sum(
                    float(support(j, x, (aa + bb + q * (bb - aa) / np.sqrt(3)) / 2))
                    for q in (-1, 1)
                )
                for aa, bb in itertools.pairwise(cuts)
            )

        panel = quad(Z[j], Z[j + 1])
        g2 = (
            d0 * (1 - p)
            + d1 * p
            + t
            * (
                PAVE * panel
                + sum(
                    8 * support(j, x, v * 4.475)
                    + 3 * support(j, x, v * 5.45)
                    + support(j, x, v * 6.25)
                    for v in (-1, 1)
                )
            )
        )
        g1 = self_w * x * (STEP - x) / 2
        walks = (1 - p) * h0 + p * h1
        walks[idx] += CROWD * np.array([quad(-6.2, -4.7), quad(4.7, 6.2)])
        r = (1 - p) * r0 + p * r1
        r[idx] += 0.5 * (support(j, x, z - 0.9) + support(j, x, z + 0.9))
        truck_values = truck.both(r)
        for sign in (1, -1):
            plus = np.maximum(0, r * sign)
            pts = plus.max(axis=0) * PK
            udl = QK * (mesh.w @ plus)
            per = pts + udl
            pair = per[a] + per[b]
            best = int(pair.argmax())
            one = int(per.argmax())
            ids = [one] if 1.2 * per[one] > pair[best] else [int(a[best]), int(b[best])]
            car = max(1.2 * per[one], pair[best])
            qp = mesh.w @ np.maximum(0, walks * sign).sum(axis=1)
            # 分别取不利项，不以有利自重抵消负弯矩。
            dead = max(0, sign * g2) + max(0, sign * g1)
            U = GR * (1.2 * dead + 1.4 * ((1 + mesh.bridge.impact) * car + qp))
            truck_case = truck_values[sign]
            truck_load = truck_case["vehicle"]
            extra_v = GR * (
                1.2 * gpad
                + 1.8 * (1 + mesh.bridge.impact) * 0.6 * 140 * delta / 4
                + 1.4 * ppad
            )
            vehicle_u = GR * (
                1.2 * dead + 1.8 * (1 + mesh.bridge.impact) * truck_load + 1.4 * qp
            )
            ms = dead + 0.7 * max(car, truck_load) + 0.4 * qp
            ml = dead + 0.4 * (max(car, truck_load) + qp)
            rows.append(
                dict(
                    i=i,
                    j=j + 1,
                    sign=sign,
                    x=x,
                    z="|".join(f"{z[c]:.4f}" for c in ids),
                    xp="|".join(f"{mesh.x[np.argmax(plus[:, c])]:.6f}" for c in ids),
                    G=dead,
                    car=car,
                    walk=qp,
                    U=U,
                    du=extra,
                    **truck_case,
                    vehicle_U=vehicle_u,
                    vehicle_du=extra_v,
                    upper=max(U + extra, vehicle_u + extra_v),
                    ms=ms,
                    ml=ml,
                    up_s=ms + gpad + 0.7 * qpad + 0.4 * ppad,
                    up_l=ml + gpad + 0.4 * (qpad + ppad),
                )
            )
    return rows
