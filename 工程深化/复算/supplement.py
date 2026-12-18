"""装配定位敏感性、施工临时稳定需求、服役期调查反算。"""

from dataclasses import replace
from math import dist, hypot, sqrt

import numpy as np

import analysis as a
import layout as g
from grillage import LENGTH, RC, SPAN, E, Mesh
from panelspan import sweep


def offset(b, ref):
    delta = (sum(g.HOLE_U[2:4]) / 2 - g.L / 2) / 1000
    rows = []
    panels = []
    for sign in (-1, 1):
        bx = replace(b, rib_shift=sign * delta)
        for case, opts in a.ALL:
            m = Mesh(bx, 160, grid=0.025, **opts)
            residual = max(m.check().values())
            s = a.summary(m.study(True))
            rows.append(dict(mm=1000 * bx.rib_shift, case=case, error=residual, **s))
            if case == ref["diaphragm"]["control"]["case"]:
                for j in range(3):
                    sec = sweep(m, m.n // 2, j, 20)
                    panels.append(
                        {
                            "mm": 1000 * bx.rib_shift,
                            "case": case,
                            "pair": j + 1,
                            "maxM": max(r["upper"] for r in sec),
                        }
                    )
    a.export_csv("E30-中横隔偏位", rows)
    a.export_csv("E31-中横隔横向偏位效应", panels)
    mx = a.design_values(rows)
    keys = ["Md", "Mn", "V", "R", "T", "Ms", "Ml"]
    return {
        "delta": delta * 1000,
        "n": len(rows),
        "error": max(r["error"] for r in rows),
        "peaks": mx,
        "util": max(mx[k] / a.SAFETY[k] / ref["actions"][k] for k in keys),
        "lower": mx["Rmin"],
        "trans": max(r["maxM"] for r in panels),
        "changes": {k: mx[k] / ref["actions"][k] - 1 for k in keys},
    }


def perimeter(bars):
    def seq(marks, axis, face):
        return sorted({r.path.last[axis] for r in bars if r.mark in marks and face(r)})

    # 按贯通筋处的实际侧面布置计间距。仅用抗扭专用纵筋，主筋 E1 不参加。
    from itertools import pairwise

    flank = []
    for bar in bars:
        if bar.mark not in ("E2", "E4", "E6"):
            continue
        if bar.path.start[2] < 100:
            continue
        flank.append(max((p[1], p[2]) for s in bar.path.segments() for p in s))
    flank.sort()
    side = [p[0] for p in flank]
    # 下部主筋区的侧面竖向间距计及最外列 E1。专用受扭纵筋另按两轴的实际中心距计算。
    vertical = sorted(side + list(g.main_y(g.H, g.NROW)))
    rings = sorted(bar.path.last[0] for bar in bars if bar.mark == "E5")
    half = g.Bridge().diaph_b * 500
    ends = [sum(g.HOLE_U[j : j + 2]) / 2 for j in (0, 2, 4)]
    joint = [
        min(abs(u - center - k * half) for u in rings)
        for center in ends
        for k in (-1, 1)
    ]
    zone = max(
        hi - lo
        for lo, hi in pairwise(rings)
        if any(
            max(lo, start) < min(hi, stop)
            for start, stop in ((0, g.H), (g.L - g.H, g.L))
        )
    )
    web = seq(["E2", "E3"], 2, lambda r: True)
    up = seq(["E10"], 2, lambda r: True)
    low = seq(["E12"], 2, lambda r: True)
    web_max = max(max(dist(p, q) for p, q in pairwise(flank)), max(np.diff(web)))
    plate_max = max(
        max(np.diff(up)),
        max(np.diff(low)),
        hypot(g.LOWER_Y - g.UPPER_Y, up[-1] - low[-1]),
    )
    webs = [r for r in bars if r.mark == "E6" and r.path.start[2] > 0]
    end_bars = [
        r
        for r in bars
        if r.mark == "E7" and r.path.start[2] > 0 and r.path.start[0] < 0
    ]
    face = g.RIB + g.Bridge().diaph_b * 500
    dev = []
    for mark in ("E2", "E3", "E4", "E6", "E10", "E12"):
        r = next(r for r in bars if r.mark == mark)
        need = (25 if mark == "E2" else 30) * r.d
        avail = face - r.path.start[0]
        dev.append(
            {
                "mark": mark,
                "face": face,
                "begin": r.path.start[0],
                "avail": avail,
                "need": need,
                "remain": avail - need,
            }
        )
    return {
        "dev": dev,
        "side": side,
        "web": web,
        "up": up,
        "low": low,
        "web_max": web_max,
        "web_projection": max(np.diff(side)),
        "side_pitch": max(np.diff(vertical)),
        "zone_pitch": zone,
        "joint_offsets": joint,
        "first_pitch": max(rings[1] - rings[0], rings[-1] - rings[-2]),
        "toe_cover": min(rings[0] - g.U0, g.U1 - rings[-1]) - a.OD[g.HOOP_D] / 2,
        "plate_max": plate_max,
        "m": len(webs),
        "me": len(end_bars),
        "main": g.main_y(g.H, g.NROW),
        "waist": 2 * len(webs) * a.area(8) / (g.B * g.H),
        "corner": min(
            abs(r.path.start[0]) / r.d
            for r in bars
            if r.mark in ("E2", "E3", "E4", "E6", "E10", "E12")
        ),
    }


def lateral(b):
    """单梁未形成桥面时的自由体。压力、加速度和偏位只为单位响应或情景，不是吊装许可值。"""
    A, yc, _I = b.pre
    Iy = (b.t * b.pc**3 + (b.h - b.t) * b.b**3) / 12
    y = b.h - yc
    w = A * LENGTH * RC
    yaw = 0.03
    # 端部两道独立临时架。评估一端失效时另一端承担侧力和倾覆矩的需求，未做基础和局部验算。
    height = 1.50
    lever = b.h / 2
    width = (g.PAD.wide - g.PAD.reduce) / 1000
    rows = []
    for pressure in (0.0, 0.25, 0.50, 1.0, 1.5):
        for accel in (0.0, 0.02, 0.05, 0.10, 0.15):
            Fw = pressure * b.h * LENGTH
            Fa = accel * w
            H = Fw + Fa
            moment = Fw * lever + Fa * y + w * yaw
            eq = moment / w
            # 忽略支座摩擦。临时体系承接全部侧力，另按全倾覆矩/锚点高度计需要的力偶。
            base = moment - height * H
            couple = abs(base) / height
            # 两道临时架正常对称分担，分配另加 20%。一个架失效为事故情景。
            single = H + couple
            line = H / LENGTH
            mid = line * (SPAN**2 / 8 - (g.A / 1000) ** 2 / 2)
            stress = mid * b.pc / 2 / Iy / 1000
            # 只为筛查：按简支、全长均布荷载，忽略有利悬臂及约束。
            delta = 5 * line * SPAN**4 * 1000 / (384 * E * Iy)
            rows.append(
                {
                    "p": pressure,
                    "ag": accel,
                    "Fw": Fw,
                    "Fa": Fa,
                    "H": H,
                    "M": moment,
                    "ex": eq * 1000,
                    "kernel": eq * 6 / width,
                    "edge": eq * 2 / width,
                    "brace": 0.6 * single,
                    "one": single,
                    "Mweak": mid,
                    "stress": stress,
                    "delta": delta,
                    "at45": single * sqrt(2),
                }
            )
    a.export_csv("E32-单梁临时约束需求", rows)
    return {
        "width": width * 1000,
        "e0": yaw * 1000,
        "height": height,
        "w": w,
        "y": y,
        "Iy": Iy,
        "limit": width * 1000 / 6,
        "free_a": (width / 6 - yaw) / y,
        "free_p": w * (width / 6 - yaw) / (lever * b.h * LENGTH),
        "ref": next(r for r in rows if r["p"] == 0.5 and r["ag"] == 0.05),
        "worst": max(rows, key=lambda r: r["one"]),
        "n": len(rows),
    }


def exposure(q):
    # 仅用平方根关系换算项目试验需达到的深度斜率，禁止据此推断冻融寿命。
    rows = []
    for cover in (q["cover"], 45, 50):
        for margin in (0, 5, 10):
            for year in (1, 5, 10, 20, 30, 50, 75, 100):
                k = (cover - margin) / sqrt(100)
                rows.append(
                    {
                        "cover": cover,
                        "reserve": margin,
                        "t": year,
                        "k_limit": k,
                        "depth": k * sqrt(year),
                    }
                )
    a.export_csv("E33-碳化前缘反算", rows)
    return [r for r in rows if r["cover"] == q["cover"] and r["reserve"] == 5]


def spacing_comparison(section, bars, cut_rows):
    """用 Caltrans BDP 5.1 (2024) §5.1.4.2.2 的间距式作并行比较。
    同一国内使用工况下比较两种弯拉排布，不进行美国桥梁设计荷载评级。
    """
    from itertools import pairwise

    def service(row):
        return float(row["dead"]) + float(row["qi"]) + float(row["walk"])

    worst = max(
        (v for v in cut_rows if v["mode"].startswith("M") and int(v["sign"]) == 1),
        key=service,
    )
    moment = service(worst) * a.SAFETY["Ms"]
    out = []
    for bar, depth in [("E1", section["steel"]), ("E2", g.YTOE)]:
        zz = sorted(
            v.path.start[2]
            for v in bars
            if v.mark == bar and (bar == "E2" or abs(v.path.start[1] - depth) < 1e-8)
        )
        pitch = max(r - l for l, r in pairwise(zz))
        dc = g.H - depth
        k = 1 + dc / (0.7 * (g.H - dc))
        stress = section["n"] * moment * 1e6 * (depth - section["xcr"]) / section["Icr"]
        # 1 in = 25.4 mm，1 ksi = 6.894757293168... MPa。
        coeff = 700 * 0.75 * 6.894757293168 * 25.4 / k
        lim = coeff / stress - 2 * dc
        stress_limit = min(0.60 * 400, coeff / (pitch + 2 * dc))
        out.append(
            {
                "mark": bar,
                "case": worst["case"],
                "beam": int(worst["j"]),
                "u": float(worst["x"]),
                "g": float(worst["dead"]),
                "car": float(worst["qi"]),
                "walk": float(worst["walk"]),
                "moment": moment,
                "dc": dc,
                "beta": k,
                "sig": stress,
                "allow": lim,
                "pitch": pitch,
                "stress_limit": stress_limit,
                "ratio": stress_limit / stress,
            }
        )
    a.export_csv("E34-受拉层间距对照", out)
    return out


def sharing(d, raw):
    """逐段核对上、下受拉侧和同时分给剪、扭的箍筋份额。
    同一单元取左端右切口与右端左切口的外包值，支座集中力两侧不能混用。端部锚固、孔群受力仍另查。
    """
    from collections import defaultdict
    from itertools import pairwise

    at = defaultdict(lambda: {"v": 0.0, "t": 0.0, "mp": 0.0, "mn": 0.0})
    for item in raw:
        mode = item["mode"][0]
        if mode not in "MVT":
            continue
        code = mode if mode != "M" else "Md" if int(item["sign"]) == 1 else "Mn"
        name = {"V": "v", "T": "t", "Md": "mp", "Mn": "mn"}[code]
        node = at[round(float(item["x"]) * 1e3, 6), item["mode"].endswith("-")]
        node[name] = max(node[name], float(item["uls"]) * a.SAFETY[code])
    out = []
    for l, r in pairwise(sorted({p[0] for p in at})):
        # 端段控制到第一段常规间距的起点。区间跨界时取较大的间距。
        end = l < g.U0 + g.END_COVER_AXIS + g.TOE
        z = d["toe"] if end else d["web"]
        pitch = g.TOE if end else g.DENSE
        env = {
            name: max(at[l, False][name], at[r, True][name]) for name in at[l, False]
        }
        h = 0
        for i, port in enumerate(g.HOLE_U):
            if l <= port + g.HOLE_D / 2 and r >= port - g.HOLE_D / 2:
                h = max(h, len(g.HOLE_MID if i in (2, 3) else g.HOLE_Y))
        for side, key, face in (("下", "flex", "mp"), ("上", "neg", "mn")):
            if not env[face]:
                continue
            top = side == "上"
            x = d[key]
            # 支点外不利用 P 项，腹板按矩形复核。支点内下缘 P 另按锚固长度折减。
            ratio = (
                0
                if l < 0
                else min(
                    1.0,
                    (l + (g.AUX_END if top else g.PROLONG))
                    / (30 * (16 if top else g.DMAIN)),
                )
            )
            P = min(2.5, 100 * x["rho"] * ratio)
            alpha = 0.90 if l < 0 else 1.0 if top else 1.10
            net = 1 - h * g.HOLE_D / x["h0"]
            V = (
                0.5e-4
                * alpha
                * 8
                * g.B
                * x["h0"]
                * sqrt((2 + 0.6 * P) * sqrt(50) * z["rho"] * a.FS)
            )
            # 使用数量折算。先将 T 中的混凝土项按 βt=.5 全额扣除。
            # αt 份钢筋的贡献为 αt × sqrt(min(1.7, ζ/αt)) × K。
            tw = env["t"] * z["Ww"] / z["W"]
            tc = 0.175 * a.FTD * z["Ww"] / 1e6
            K = 1.2 * a.FS * a.area(g.HOOP_D) * z["bw"] * z["hw"] / pitch / 1e6
            b = max(0, (tw - tc) / K)
            ft = max(b * b / z["ze"], b / sqrt(1.7))
            fv = (env["v"] / (V * net)) ** 2
            support = "端外" if r <= 0 else "跨内"
            out.append(
                dict(
                    l=l,
                    r=r,
                    zone=support,
                    side=side,
                    step=pitch,
                    holes=h,
                    alpha=alpha,
                    h0=x["h0"],
                    P=P,
                    **env,
                    vfull=V,
                    net=net,
                    vred=V * net,
                    tw=tw,
                    tc=tc,
                    K=K,
                    zeta=z["ze"],
                    shear=fv,
                    torsion=ft,
                    need=fv + ft,
                    margin=1 - fv - ft,
                )
            )
    a.export_csv("E35-逐段剪扭分配", out)

    def worst(seq):
        return max(seq, key=lambda entry: entry["need"])

    control = [
        worst(x for x in out if x["zone"] == zone and x["side"] == side)
        for zone in ("端外", "跨内")
        for side in ("下", "上")
    ]
    return {
        "count": len(out),
        "max": worst(out),
        "control": control,
        "opening": worst(x for x in out if x["holes"]),
        "edge": worst(x for x in out if x["step"] == g.TOE),
        "reverse": max(x["r"] for x in out if x["side"] == "上"),
    }
