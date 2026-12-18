"""横隔梁截面接口需求。取支点及跨中横向单元两端，内力含单元等效节点荷载的扣回。
按同一车位形成两端和跨内效应，车道及五轴车辆分别包络。
"""

from __future__ import annotations

import numpy as np

import layout as yb
from analysis import ALL, export_csv
from grillage import (
    CROWD,
    DEAD,
    GR,
    PAVE,
    PK,
    QK,
    RC,
    STEP,
    WALKS,
    E,
    G,
    Mesh,
    Z,
    dofs,
    element,
    rectangle_j,
)
from panelspan import sweep
from rolling import Truck


def trans_influence(m, i, j, end, mode):
    b = m.bridge
    a = i + m.ne
    width = m.w[a]
    it = width * b.t**3 / 12 + b.diaph_b * b.diaph_h**3 / 12
    jt = width * b.t**3 / 6 + rectangle_j(b.diaph_b, b.diaph_h)
    ke = element(STEP, E * it * m.cross, G * jt * m.cross * m.twist)
    idx = np.r_[dofs(a, j), dofs(a, j + 1)][[0, 2, 1, 3, 5, 4]]
    K, _, _, free, lu = m.system
    obs = np.zeros(K.shape[0])
    comp = 3 * end + (1 if mode == "M" else 0)
    obs[idx] = ke[comp]
    disp = np.zeros(K.shape[0])
    disp[free] = lu.solve(obs[free], trans="T")
    return disp.reshape(-1, 18), a, comp


def fixed(j, k, z):
    # 作用在该单元内的竖力等效节点分量，节点点载直接作用在节点上。
    s = (z - Z[j]) / STEP
    f = [
        1 - 3 * s * s + 2 * s**3,
        STEP * s * (1 - s) ** 2,
        0,
        3 * s * s - 2 * s**3,
        STEP * s * s * (s - 1),
        0,
    ][k]
    return np.where((s > 1e-9) & (s < 1 - 1e-9), f, 0.0)


def panel(m, i, j, end, mode, truck):
    g, idx, k = trans_influence(m, i, j, end, mode)
    z, tracks, la, lb = m.lanes
    r = g @ tracks.T
    r[idx] -= (fixed(j, k, z - 0.9) + fixed(j, k, z + 0.9)) / 2
    # 两端内力只求绝对包络。施工自重简支，跨内叠加二期恒载。
    f = STEP / 2 if mode == "V" else STEP**2 / 12 * (1 if end == 0 else -1)

    def quad(l, h):
        x = max(l, Z[j])
        y = min(h, Z[j + 1])
        return (
            0
            if x >= y
            else (y - x)
            / 2
            * sum(
                float(fixed(j, k, (x + y + t * (y - x) / np.sqrt(3)) / 2))
                for t in (-1, 1)
            )
        )

    g2 = m.w @ (g @ DEAD) - m.w[idx] * (
        PAVE * f
        + sum(
            8 * fixed(j, k, s * 4.475)
            + 3 * fixed(j, k, s * 5.45)
            + fixed(j, k, s * 6.25)
            for s in (-1, 1)
        )
    )
    self_weight = (
        m.bridge.diaph_b
        * m.bridge.diaph_h
        * RC
        * (STEP**2 / 8 if mode == "M" else STEP / 2)
    )
    walk = g @ WALKS.T
    walk[idx, :] -= CROWD * np.array([quad(-6.2, -4.7), quad(4.7, 6.2)])
    rows = []
    rolling = truck.both(r)
    for sign in (-1, 1):
        v = np.maximum(0, r * sign)
        per = QK * (m.w @ v) + PK * (1.2 if mode == "V" else 1) * v.max(axis=0)
        ss = per.argmax()
        two = per[la] + per[lb]
        jj = two.argmax()
        car = max(1.2 * per[ss], two[jj])
        qp = m.w @ np.maximum(0, sign * walk).sum(axis=1)
        g0 = self_weight + max(0, sign * g2)
        # 不使用人群伴随折减。
        U = GR * (1.2 * g0 + 1.4 * (car * (1 + m.bridge.impact) + qp))
        veh = rolling[sign]
        vu = GR * (1.2 * g0 + 1.8 * veh["vehicle"] * (1 + m.bridge.impact) + 1.4 * qp)
        rows.append(
            dict(
                i=i,
                j=j + 1,
                end=end,
                mode=mode,
                sign=sign,
                G=g0,
                Q=car,
                P=qp,
                uls=U,
                **veh,
                vuls=vu,
                worst=max(U, vu),
                ms=g0 + 0.7 * car + 0.4 * qp,
                ml=g0 + 0.4 * (car + qp),
            )
        )
    return rows


def demands(b):
    data = []
    infield = []
    for name, opt in ALL:
        if not opt.get("cubic", True):
            continue
        m = Mesh(b, 160, grid=0.025, **opt)
        truck = Truck(m)
        for i in m.ribs[:2]:
            for j in range(3):
                for row in sweep(m, i, j, 20, truck):
                    infield.append(dict(case=name, **row))
                for end in (0, 1):
                    for mode in "MV":
                        for row in panel(m, i, j, end, mode, truck):
                            data.append(dict(case=name, **row))
    export_csv("E16-横隔梁接口内力", data)
    export_csv("E26-横隔梁逐格包络", infield)
    return (
        infield,
        data,
        [
            max(
                (r for r in data if r["mode"] == mode and r["i"] == i),
                key=lambda r: r["worst"],
            )
            for i in m.ribs[:2]
            for mode in "MV"
        ],
    )


def design(b, h_main):
    from math import pi, sqrt

    from analysis import FS, area, crack, flex
    from cages import ports

    infield, data, p = demands(b)
    end_m = max(x["uls"] for x in data if x["mode"] == "M")
    end_v = max(x["worst"] for x in data if x["mode"] == "V")
    # 把任意截面的弯矩分为端弯矩线性插值与简支梁荷载效应。
    # 2.10 m 跨内最多两个轮迹，单轮占车道一半，另两轮最小间隔 1.30 m。
    lever = max(1.2 * STEP / 8, (2 * STEP - 1.3) ** 2 / (16 * STEP))
    from grillage import SPAN

    dx = SPAN / 160
    add = lever * (PK + QK * dx)
    gd = dx * (PAVE * STEP**2 / 8 + 12 * STEP / 4)
    pd = dx * CROWD * STEP**2 / 8
    mu = GR * (1.2 * gd + 1.4 * (add * (1 + b.impact) + pd))
    # 保留初筛的车道错位上界。同位按车辆与车道独立计算，不相加。
    cap = 1.07 * (end_m + mu)
    xpeak = max(infield, key=lambda r: r["upper"])
    idx = next(opts for tag, opts in ALL if tag == xpeak["case"])
    convergence = []
    for n, dz, div in ((160, 0.025, 20), (160, 0.0125, 40), (320, 0.0125, 40)):
        m = Mesh(b, n, grid=dz, **idx)
        a = sweep(m, n // 2 if xpeak["i"] > 0 else m.ribs[0], xpeak["j"] - 1, div)
        v = max(1.07 * r["upper"] for r in a)
        convergence.append(
            {
                "n": n,
                "dz": dz,
                "div": div,
                "md": v,
                "vehicle": 1.07 * max(r["vehicle_U"] for r in a),
                "lane": 1.07 * max(r["U"] for r in a),
            }
        )
    end_m_all = max(r["worst"] for r in data if r["mode"] == "M")
    md = max(1.07 * xpeak["upper"], max(v["md"] for v in convergence), 1.07 * end_m_all)
    vd = 1.07 * end_v
    # 频遇值和准永久值另求极值。取全工况独立上界。
    ms = 1.07 * max(r["up_s"] for r in infield)
    ml = 1.07 * max(r["up_l"] for r in infield)
    holes = ports()

    # 两端和跨中分开取包络，横隔梁视为板底以下矩形。不计湿接缝或板内钢筋。
    def evaluate(kind, ys, goal):
        up, lo = ys[: len(ys) // 2], ys[len(ys) // 2 :]
        bw = b.diaph_b * 1e3
        h = b.diaph_h * 1e3
        ca = sum(up) / len(up) - b.t * 1000
        cb = h + b.t * 1e3 - sum(lo) / len(lo)
        a = max(ca, cb)
        h0 = h - a
        As = len(ys) * area(32)
        res = flex(bw, h0, As, bw)
        part = [r for r in infield if (r["i"] > 0) == goal]
        end = [r for r in data if (r["i"] > 0) == goal]
        m = max(
            1.07 * max(x["upper"] for x in part),
            1.07 * max(x["worst"] for x in end if x["mode"] == "M"),
        )
        if goal:
            m = max(m, max(x["md"] for x in convergence))
        v = 1.07 * max(x["worst"] for x in end if x["mode"] == "V")
        qs = 1.07 * max(x["up_s"] for x in part)
        ql = 1.07 * max(x["up_l"] for x in part)
        wk = crack(bw, h0, As, 32, 50, qs, ql, a)
        rho = 2 * area(12) / (100 * bw)
        vcs = (
            0.45e-3
            * bw
            * h0
            * sqrt((2 + 0.6 * min(2.5, 100 * res["rho"])) * sqrt(50) * rho * FS)
        )
        vlim = 0.51e-3 * sqrt(50) * bw * h0
        return {
            "kind": kind,
            "md": m,
            "vd": v,
            "ms": qs,
            "ml": ql,
            "ys": ys,
            "ca": ca,
            "cb": cb,
            "h0": h0,
            "sec": res,
            "wk": wk,
            "rho": rho,
            "vcs": vcs,
            "vlim": vlim,
            "n": len(ys),
            "force": As * FS / 1e3,
            "zbar": h - ca - cb,
            "net": 1 - len(ys) * yb.HOLE_D / h_main,
        }

    outer = evaluate("端", yb.HOLE_Y, False)
    mid = evaluate("中", yb.HOLE_MID, True)
    if abs(mid["md"] - md) > 1e-7 or abs(mid["vd"] - vd) > 1e-7:
        raise ValueError("横隔控制断面改变")
    # 设计要求而非供应商认证。灌浆后受力，孔外留足进、出浆条件。
    return {
        "rows": p,
        "md": md,
        "vd": vd,
        "old": cap,
        "end_m_all": 1.07 * end_m_all,
        "control": xpeak,
        "conv": convergence,
        "evaluated": len(infield),
        "lane": 1.07 * max(r["U"] + r["du"] for r in infield),
        "truck": 1.07 * max(r["vehicle_U"] + r["vehicle_du"] for r in infield),
        "vlane": 1.07 * max(r["uls"] for r in data if r["mode"] == "V"),
        "vtruck": 1.07 * max(r["vuls"] for r in data if r["mode"] == "V"),
        "mg": end_m,
        "vg": end_v,
        "lever": lever,
        "gd": gd,
        "pd": pd,
        "add": add,
        "mu": mu,
        "sections": [outer, mid],
        "ms": ms,
        "ml": ml,
        "wk": mid["wk"],
        "ca": mid["ca"],
        "cb": mid["cb"],
        "h0": mid["h0"],
        "sec": mid["sec"],
        "rho": mid["rho"],
        "vcs": mid["vcs"],
        "vlim": mid["vlim"],
        "hmin": yb.HOPEN,
        "hmax": yb.HMAX,
        "dmax": yb.BAR_MAX,
        "port_pitch": yb.PORT_STEP,
        "minAnnulus": (yb.HOPEN - yb.BAR_MAX) / 2 - yb.AXIS_ERROR,
        "proof": yb.PASS,
        "displacement": yb.AXIS_ERROR,
        "net": mid["net"],
        "force": mid["force"],
        "tie": FS * area(32) / 1000,
        "grout": len(holes)
        * pi
        * (yb.HOLE_D**2 - yb.DMAIN**2)
        / 4
        * (b.b * 1000)
        / 1e6,
    }
