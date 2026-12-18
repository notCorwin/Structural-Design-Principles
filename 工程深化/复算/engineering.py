"""E 方案唯一计算入口。输出的表、图、模型与报告引用同一个结果集。"""

from __future__ import annotations

import numpy as np

import analysis as a
import components as cp
import crossbeam
import diaphragm
import endzone
import layout as yb
import mix
import sectional
import supplement
from cages import engineering, ports, slab_stations
from clearance import clearance, probes
from grillage import (
    END,
    GR,
    LENGTH,
    PK,
    QK,
    RC,
    SPAN,
    STEP,
    WIDTH,
    Bridge,
    Mesh,
)


def population(b, bars):
    groups = []
    for i in range(1, 14):
        xs = [bar for bar in bars if bar.mark == "E" + str(i)]
        elem = xs[0]
        if max(x.length for x in xs) - min(x.length for x in xs) > 1e-5:
            raise ValueError(elem.mark)
        groups.append(
            {
                "mark": elem.mark,
                "name": elem.name,
                "d": elem.d,
                "n": len(xs),
                "length": elem.length,
                "lm": sum(x.length for x in xs) / 1000,
                "mass": sum(x.mass for x in xs),
            }
        )
    steel = sum(x.mass for x in bars)
    vpc = b.pre[0] * LENGTH
    wet = b.gap * b.t * LENGTH
    vd = b.point * 3 / RC
    volume = vpc + wet + vd
    bore = sum(bar.length * a.area(bar.d) / 1e9 for bar in ports())
    # 钢材和混凝土计量按投影分开。抗弯、箍筋与腰筋总质量未含现场横隔梁、端锚等。
    wt_pc = sum(x.mass for x in bars if x.mark != "E13")
    density_limit = (RC * 1000 / 9.81 * vpc - wt_pc) / (vpc - wt_pc / 7850)
    return {
        "rows": groups,
        "steel": steel,
        "n": len(bars),
        "vpc": vpc,
        "wet": wet,
        "vd": vd,
        "volume": volume,
        "bore": bore,
        "mpc": wt_pc,
        "density_limit": density_limit,
        "pct": wt_pc / vpc,
        "steel_m2": steel / (LENGTH * STEP),
        "whole_v": b.full[0] * LENGTH * 6 + b.point / RC * 15,
        "whole_wet": 5 * wet,
        "edge": b.pc + b.gap / 2,
    }


def variants(b, s, acts):
    rows = []
    for shift in (-5, 0, 5, 10):
        for loss in (0, 0.02, 0.04):
            for fac in (0.95, 1, 1.05, 1.10, 1.15):
                r = a.crack(
                    b.b * 1000,
                    s["h0"] - shift,
                    s["As"] * (1 - loss),
                    yb.DMAIN,
                    yb.YBASE - yb.DMAIN / 2 + shift,
                    acts["Ms"] * fac,
                    acts["Ml"] * fac,
                    b.h * 1000 - s["h0"] + shift,
                )
                rows.append(dict(shift=shift, loss=loss, factor=fac, **r))
    a.export_csv("E17-裂缝敏感性", rows)
    return max(rows, key=lambda r: r["w"])


def samples(b):
    m = Mesh(b, 160, grid=0.025)
    z, ps, _, _ = m.lanes
    out = []
    for j in (1, 2):
        for i in (0, 40, 75, 80):
            g = m.influence([("M", i, j)])[0]
            scalar = g @ ps.T
            for k in range(len(z)):
                r = scalar[:, k]
                out.append(
                    {
                        "j": j + 1,
                        "x": SPAN * i / 160,
                        "z": z[k],
                        "P": PK * max(0, max(r)),
                        "Q": QK * (m.w @ np.maximum(0, r)),
                        "peakX": m.x[r.argmax()],
                    }
                )
    a.export_csv("E18-车道横向扫描", out)


def assertions(d):
    s = d["sec"]
    p = d["actions"]
    t = d["web"]
    e = d["toe"]
    f = d["flex"]
    f2 = d["neg"]
    v = d["slab"]
    g = d["geo"]
    k = d["bearing"]
    c = d["node"]
    r = d["diaphragm"]
    l = d["lift"]
    q = d["C50"]
    results = []

    def ok(label, val, limit, rel="≥"):
        sat = val >= limit - 1e-8 if rel == "≥" else val <= limit + 1e-8
        results.append(
            {
                "item": label,
                "value": float(val),
                "relation": rel,
                "limit": float(limit),
                "result": "符合" if sat else "需调整",
            }
        )

    def small(label, val, limit):
        ok(label, val, limit, "≤")

    for x in d["sharing"]["control"]:
        small(x["zone"] + x["side"] + "缘受拉逐段剪扭配箍份额之和", x["need"], 1.0)
    for layer in d["spacing_ref"]:
        small(layer["mark"] + " 对照式间距 mm", layer["pitch"], layer["allow"])
        small(
            layer["mark"] + " 对照式钢筋应力 MPa", layer["sig"], layer["stress_limit"]
        )
    small("梁格平衡与镜像残差", d["numerr"], 2e-5)
    small("质量模型与恒载求和 kN", d["modal"]["error"], 1e-7)
    small("冲击系数复核", d["modal"]["mu1"], d["mu"])
    small("一阶频率相对差", abs(d["modal"]["fm"][0] / d["modal"]["f"] - 1), 0.05)
    small("温差自平衡残差", max(d["thermal"]["eqN"], d["thermal"]["eqM"]), 1e-7)
    for code, sec, demand in [("正弯", f, p["Md"]), ("负弯", f2, p["Mn"])]:
        ok(code + "抗力 kN·m", sec["Mu"], demand)
        ok(code + "最小配筋率", sec["rho"], sec["rho_min"])
        small(code + "相对受压区", sec["x"] / sec["h0"], 0.53)
    small("正弯压区限于预制板内 mm", f["x"], d["t"])
    ok("正弯承载储备倍数", f["Mu"] / p["Md"], 1.15)
    small("主梁正弯裂缝 mm", d["crack"]["w"], 0.16)
    small("主梁负弯裂缝 mm", d["wneg"]["w"], 0.16)
    small("联合不利工况裂缝 mm", d["choice"]["w_plus"], 0.18)
    small("全裂刚度活载长期挠度 mm", d["deflect"]["fullq"], d["deflect"]["lim"])
    small("剪扭组合截面应力 MPa", t["s0"], t["fu"])
    ok("腹板宽高比", t["bratio"], 0.15)
    for name, item in [("常规", t), ("端外", e)]:
        ok(name + "腹板抗剪 kN", item["Vu"], p["V"])
        ok(name + "腹板抗扭 kN·m", item["Tu"], item["Tw"])
        ok(name + "腹板箍筋率", item["rho"], item["rho_smin"])
        ok(name + "腹板配筋强度比", item["ze"], 0.6)
        ok(name + "腹板纵筋率", item["rho_w"], item["rho_lmin"])
    ok("翼缘抗扭 kN·m", t["Tfu"], t["Tf"])
    ok("翼缘配筋强度比下限", t["zf"] * 0.5, 0.6)
    ok("翼缘纵筋率", t["rho_l"], t["rho_lmin"])
    ok("翼缘配箍率", t["rho_f"], t["rho_smin"])
    ok("穿孔折减腹板抗剪筛查 kN", min(t["Vu"], e["Vu"]) * r["net"], p["V"])
    small(
        "起吊混凝土最大压应力 MPa",
        max(max(t["cp"], t["cn"]) for t in l["cases"]),
        l["tc"],
    )
    small(
        "起吊钢筋最大拉应力 MPa",
        max(max(t["sp"], t["sn"]) for t in l["cases"]),
        l["ts"],
    )
    small("起吊剪应力与箍筋 MPa", max(t["tau"] for t in l["cases"]), l["tie"])
    small("成桥前湿重与施工荷载抗弯 kN·m", l["wetMd"], f["Mu"])
    small("成桥前湿重混凝土 MPa", l["wetSc"], l["tc"])
    small("成桥前湿重钢筋 MPa", l["wetSs"], l["ts"])
    ok("端部拉杆抗力 kN", c["rt"], c["tension"])
    ok("端部压杆抗力 kN", c["cs"], c["strut"])
    small("局部节点最大利用率", c["worst"], 1.0)
    ok("斜压角 °", c["theta"], 25)
    ok("端面网水平配筋率", c["ph"], 0.003)
    ok("端面网竖向配筋率", c["pv"], 0.003)
    small("拉杆平均粘结需求筛查 MPa", c["bond"], c["bond_ref"])
    small("主筋锚固需求比筛查", d["anchor"]["ratio"], 1.0)
    ok("全部梁线竖向基本组合最小反力 kN", k["edge"], 0.0)
    small("支座标准组合平均压应力自设门槛 MPa", k["pmax"], 9.0)
    ok("橡胶层剪切所需厚度 mm", k["te"], k["required"])
    small("橡胶层受压稳定厚度 mm", k["te"], k["stability"])
    ok("低反力压缩量与转角 mm", k["small"], k["opening"])
    small("高反力压缩量 mm", k["large"], k["maxpress"])
    small("加劲钢板所需厚度 mm", max(2, k["plate"]), 3.0)
    ok("支座抗滑下界 kN", k["fr"], k["slip2"])
    ok("伸长后两端净空试算 mm", k["clear"], 5.0)
    ok("板正弯 kN·m/m", v["plus"]["Mu"], 0.5 * v["md"])
    ok("板负弯 kN·m/m", v["minus"]["Mu"], 0.7 * v["md"])
    ok("板抗剪 kN/m", v["vu"], v["vd"])
    ok("内区板抗冲切 kN", v["pu"], v["pd"])
    small("板裂缝 mm", max(v["wp"]["w"], v["wn"]["w"]), 0.16)
    ok("接缝直段交错长度 mm", v["straight"], v["min_overlap"])
    ok("接缝宽度 mm", v["gap"], 300.0)
    ok("接缝穿芯钢筋 mm²", v["core"], 4 * a.area(12))
    small("U 筋最大交错间距 mm", max(np.diff(slab_stations()[0])), 100.0)
    small("任一侧横筋最大间距 mm", max(np.diff(slab_stations()[0][::2])), 200.0)
    small("内插复核差", v["err"], 0.05)
    small("穿孔组合碰撞数", len(g["clashes"]), 0)
    ok("含孔模板平行直段 mm", g["para"][0]["gap"], 2 * q["D"] + 2)
    hh = next(x["gap"] for x in g["para"] if x["pair"] == "H/H z")
    ok(
        "相邻孔模直径与孔位联合不利净距 mm",
        hh - (r["hmax"] - yb.HOLE_D) - 2 * r["displacement"],
        2 * q["D"],
    )
    ok(
        "最紧相邻工具同时偏位后余隙 mm",
        min(x["tool_gap"] for x in d["cross"]["groups"]) - 2 * r["displacement"],
        6,
    )
    ok(
        "最紧孔模对一般钢筋偏位后非接触 mm",
        min(x["lower"] for x in g["pairs"] if "/H" in x["pair"] and x["pair"] != "H/H")
        - r["displacement"]
        - (r["hmax"] - yb.HOLE_D) / 2,
        2,
    )
    ok("主筋净距 mm", d["choice"]["gap"], 44)
    ok("钢筋之间最小净空保守值 mm", g["pairs"][0]["lower"], 1.8)
    ok("箍筋回头最小净空 mm", min(x["lower"] for x in g["selfcheck"]), 2.0)
    ok("成桥保护层设计值 mm", g["cover"], 45.0)
    ok("批次截面与配筋一致 mm²", s["As"], a.area(32) * 20)
    ok("湿接缝试棒最小净余量 mm", d["probe"][-1]["clear"], 5.0)
    small("每区流动距离几何上限 m", q["far"], q["distance"])
    small("总胶凝材料 kg/m³", q["binder"], q["binder_max"])
    ok("自密实胶凝材料 kg/m³", q["binder"], q["binder_min"])
    small("水胶比", q["wb"], q["wb_max"])
    ok("设计用水 kg/m³", q["water"], q["water_min"])
    small("单位用水上限 kg/m³", q["water"], q["water_max"])
    small("浆体（不计气相）%", q["paste"], q["paste_max"])
    ok("矿渣掺量下限", q["slag"], q["slag_min"])
    small("矿渣掺量上限", q["slag"], q["slag_max"])
    ok("偏差后主筋与腰筋名义净距 mm", g["para"][0]["gap"] - 2, 2 * q["D"])
    small("钢筋计入后试配密度筛查 kg/m³", q["rho"], d["bill"]["density_limit"])
    ii = d["inclined"]
    st = d["sectional"]
    cb = d["cross"]
    zc = d["endFE"]
    ok("受压端最大剪力由完整双肢箍平衡 kN", ii["Vn"], p["V"])
    ok("全区段斜截面抗弯正弯矩下界 kN·m", ii["full"], 0)
    ok("全区段斜截面抗弯负弯矩下界 kN·m", ii["top"], 0)
    ok("斜截面直锚折减敏感性最小余量 kN·m", ii["threat"]["margin"], 0)
    small(
        "分层极限平衡与抗弯公式之差 kN·m", abs(st["ultimate"]["mu"] - f["Mu"]), 1.0e-6
    )
    small("接缝激活重置误差", st["locked"], 1.0e-6)
    small("分阶段平衡残差", st["err"], 1.0e-6)
    small("横隔梁最大中心距 mm", max(np.diff(cb["centres"])), 10000)
    for sec, part in zip(r["sections"], cb["groups"], strict=True):
        mode = sec["kind"] + "横隔梁"
        ok(mode + "正截面储备倍数", sec["sec"]["Mu"] / sec["md"], 1.15)
        ok(mode + "抗剪储备倍数", min(sec["vlim"], sec["vcs"]) / sec["vd"], 1.15)
        small(mode + "裂缝宽度 mm", sec["wk"]["w"], 0.16)
        ok(mode + "贯通筋储备倍数", sec["force"] / part["tie"], 1.20)
        ok(mode + "钢板投影承压 kN", part["nominal"], sec["force"])
        ok(mode + "锚板扩散投影 mm", part["cone"], part["far"])
        ok(mode + "装配工具净空 mm", part["tool_gap"], 4)
        ok(
            mode + "单边两块端板自重余量 kN",
            2 - 2 * part["plate_mass"] * 9.81 / 1e3,
            0.5,
        )
        ok(mode + "弦筋与压杆夹角 °", part["angle"], 25)
    ok("横隔梁假定 200 mm 压杆宽度筛查 mm", 200, cb["need"])
    ok("横隔梁受拉弦水平网", cb["sh"], 0.003)
    ok("横隔梁竖向网", cb["sw"], 0.003)
    ok("横隔梁外皮保护层 mm", cb["cover"], 45)
    ok("横隔梁回头及异筋间最小净隙 mm", min(x["lower"] for x in cb["checks"]), 1.8)
    ok("横隔梁平行净距 mm", cb["parallel"][0]["gap"], 2 * q["D"] + 2)

    small("局部孔群离散模型平衡残差", zc["err"], 1.0e-7)
    small("孔周 95% 分位网格差", zc["mesh_change"], 0.10)
    small("孔周 95% 分位边界远移差", zc["end_change"], 0.10)
    small(
        "平面首吊孔周弹性拉应力预警筛选 MPa",
        max(x["t"] for x in zc["cases"][:3]),
        a.FTK,
    )
    small("仅平面半模填孔初筛 MPa，三维预警见复核卷 §7", zc["cases"][4]["t"], a.FTK)
    ok(
        "最外列孔缘至主筋端纵向投影 mm",
        next(x for x in d["hole_choice"] if x["adopted"])["face"],
        3 * yb.DMAIN,
    )
    pm = d["perimeter"]
    small("抗扭周边纵筋最大中心距 mm", max(pm["web_max"], pm["plate_max"]), 300)
    small("腹板侧面纵筋最大竖距（主筋区计外列 E1）mm", pm["side_pitch"], 150)
    small("支点向跨内一倍梁高范围内箍筋最大间距 mm", pm["zone_pitch"], 100)
    small("三道横隔梁各交接面就近箍筋最大轴距 mm", max(pm["joint_offsets"]), 50)
    ok("端面首道箍筋外包净厚 mm", pm["toe_cover"], 45)
    ok("腹板纵向构造筋率", pm["waist"], 0.001)
    ok("端节点钢筋数量", pm["me"], 7)
    ok("专用抗扭纵筋自内缘起锚固余长 mm", min(x["remain"] for x in pm["dev"]), 0)
    ok(
        "腹板抗扭直筋自内缘起长度 mm",
        min(x["avail"] for x in pm["dev"] if x["mark"] in ("E3", "E4")),
        480,
    )
    ok(
        "上下排主筋间含角筋的平行净距 mm",
        min(
            x["gap"]
            for x in g["para"]
            if x["pair"].split(" ")[0] in ("E1/E1", "E1/E2", "E1/E3", "E2/E3", "E3/E3")
        ),
        44,
    )
    off = d["offset"]
    small("横隔梁偏位计算平衡残差", off["error"], 2e-5)
    small("横隔梁偏位效应与设计包络比", off["util"], 1)
    ok("横隔梁偏位后最小内梁反力 kN", off["lower"], 0)
    small("横隔梁偏位后控制工况弯矩 kN·m", off["trans"], r["md"])
    if not d["choice"]["accepted"]:
        raise ValueError(d["choice"])
    a.export_csv("E20-计算判据", results)
    if any(x["result"] != "符合" for x in results):
        raise ArithmeticError([x for x in results if x["result"] != "符合"])
    return len(results)


def solve():
    b = Bridge()
    candidates = a.compare()
    a.export_csv("E01-候选初筛", candidates)
    valid = [v for v in candidates if v["accepted"]]
    chosen = min(valid, key=lambda v: (v["volume"], v["mass"]))
    if (chosen["h"], chosen["b"], chosen["d"], chosen["rows"]) != (
        b.h * 1e3,
        b.b * 1e3,
        yb.DMAIN,
        yb.NROW,
    ):
        raise ValueError("几何选型改变，须同步复核构造")
    print("初筛", len(candidates), "入围", len(valid), flush=True)
    acts, sensitivity, trace, curves, raw = a.survey(b, n=160, grid=0.025)
    a.export_csv("E02-刚度工况", sensitivity)
    a.export_csv("E03-控制车位", trace)
    a.export_csv("E04-半跨包络", curves)
    conv = a.convergence(b)
    a.export_csv("E05-网格收敛", conv)
    # 轴向对称的全断面结果供外部程序验证。
    for v in raw:
        for k in ("z", "xp"):
            v[k] = "|".join(f"{x:.6f}" for x in v[k])
    a.export_csv("E06-逐切口效应", raw)
    numerr = max(
        abs(v[k]) for v in sensitivity + conv for k in v if k.startswith("err_")
    )
    choice = a.assess(b, acts, yb.DMAIN, yb.NROW)
    h, bw, t, w = choice["h"], choice["b"], round(1000 * b.t), round(1000 * b.pc)
    dia = choice["d"]
    n = choice["rows"]
    bars = engineering()
    bill = population(b, bars)
    As = choice["As"]
    h0 = choice["h0"]
    s = a.props(bw, h, t, w, *a.mainbar(h, dia, n))
    neg = a.props(bw, h, 0, bw, [11 * a.area(16)], [h - yb.UPPER_Y])
    flex = a.flex(w, h0, As, bw)
    top = a.flex(bw, neg["h0"], neg["As"], bw)
    crack = a.crack(bw, h0, As, dia, yb.YBASE - dia / 2, acts["Ms"], acts["Ml"], h - h0)
    wneg = a.crack(
        yb.TRANS,
        h - yb.UPPER_Y,
        top["As"],
        16,
        yb.UPPER_Y - 8,
        acts["Msn"],
        acts["Mln"],
        yb.UPPER_Y,
    )
    web = a.torsion(bw, h, t, As, h0, acts["V"], acts["T"], n)
    toe = a.torsion(bw, h, t, As, h0, acts["V"], acts["T"], n, yb.TOE)
    df = cp.deflect(s, curves)
    th = cp.thermal(b)
    dr = cp.drying(b)
    brg = cp.bearings(b, dr, th, df)
    geom = clearance()
    probe = probes(bars)
    slab = cp.deck(b)
    samples(b)
    diaframe = diaphragm.design(b, h0)
    a.export_csv(
        "E19-穿筋孔表",
        [
            {
                "id": k.ident,
                "u": k.path.start[0],
                "y": k.path.start[1],
                "dia": k.d,
                "len": k.length,
            }
            for k in ports()
        ],
    )
    modal = cp.modal(b)
    better = {
        "mode": "E",
        "h": h,
        "b": bw,
        "t": t,
        "w": w,
        "span": SPAN,
        "length": LENGTH,
        "end": END,
        "spacing": STEP,
        "width": WIDTH,
        "rc": RC,
        "dead": b.g1,
        "point": b.point,
        "mu": b.impact,
        "pk": PK,
        "qk": QK,
        "gamma": GR,
        "pre": b.pre,
        "full": b.full,
        "mass": b.weight,
        "modal": modal,
        "numerr": numerr,
        "options": valid,
        "attempted": len(candidates),
        "sens": sensitivity,
        "conv": conv,
        "trace": trace,
        "actions": acts,
        "choice": choice,
        "sec": s,
        "flex": flex,
        "neg": top,
        "negprop": neg,
        "crack": crack,
        "wneg": wneg,
        "web": web,
        "toe": toe,
        "anchor": cp.anchor(b, flex["Mu"], curves),
        "deflect": df,
        "lift": cp.lift(b, s, neg),
        "bearing": brg,
        "node": cp.end_node(b, acts, s, n, brg),
        "thermal": th,
        "drying": dr,
        "slab": slab,
        "geo": geom,
        "probe": probe,
        "diaphragm": diaframe,
        "fatigue": cp.fatigue(b, s),
        "bill": bill,
        "C50": mix.design(b),
        "extremes": variants(b, s, acts),
        "factors": a.SAFETY,
    }
    better["sectional"] = sectional.staged(b, acts, bars, dr)
    better["inclined"] = sectional.inclined(acts, curves, flex, top)
    better["cross"] = crossbeam.summary(diaframe)
    better["endFE"] = endzone.evaluate(b, better["lift"], brg, acts["R"])
    better["hole_choice"] = endzone.compare(b, better["lift"], brg)
    better["perimeter"] = supplement.perimeter(bars)
    better["offset"] = supplement.offset(b, better)
    better["lateral"] = supplement.lateral(b)
    better["exposure"] = supplement.exposure(better["C50"])
    better["spacing_ref"] = supplement.spacing_comparison(s, bars, raw)
    better["sharing"] = supplement.sharing(better, raw)
    better["nchecks"] = assertions(better)
    a.json_out("工程方案", better)
    print(
        "工程校核",
        better["nchecks"],
        "通过，含孔模的空间对比",
        geom["checked"],
        "组。",
        flush=True,
    )
    return better


if __name__ == "__main__":
    solve()
