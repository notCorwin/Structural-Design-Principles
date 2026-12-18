"""计算书共用矢量图。在 CAD 放样之前、之后均可单独生成。"""

from math import sqrt

import design as d
from project import FIGURES, read_data
from sheet import BL, CY, FIG, FILL, LT, MUT, RED, ST, WHITE, K, Sheet, seq
from spatial import hoop, main

db = read_data()
A = db["A"]


def fig(no, ht, title):
    return Sheet(FIG / (FIGURES[no - 1] + ".pdf"), 166, ht, title)


def tpoints(cx, y, k, edge):
    return [
        (cx + z / k, y + dy / k)
        for z, dy in [
            (-1050, 0),
            (1050, 0),
            (1050, edge),
            (100, 160),
            (100, 1500),
            (-100, 1500),
            (-100, 160),
            (-1050, edge),
        ]
    ]


def head(s, x, y, name):
    s.text(x, y, name, 3.22, "l", BL, True)


def geometry():
    s = fig(1, 60, "预制 T 梁横断面及纵向尺寸")
    s.poly(tpoints(32, 11, 36, 80), 0.33, K, close=True, fill=FILL)
    s.cl(32, 8.7, 55)
    s.dx(32 - 1050 / 36, 32 + 1050 / 36, 6.7, 11, "", 3.25)
    s.text(31.7, 4.1, "b", 3.25)
    s.text(33, 4.8, "i", 2.45)
    s.dx(32 - 100 / 36, 32 + 100 / 36, 57.5, 52.7, "b", 3.2)
    s.dy(11, 11 + 1500 / 36, 66, 61, "h", 3.3)
    s.line(35.5, 52.67, 60.8, 52.67, 0.13, MUT)
    for x, dep, label, xt in [(6, 13.5, "h1′", 14), (26, 15.2, "h2′", 21.5)]:
        s.line(x, dep, x, 20, 0.15, MUT)
        s.arrow(x, dep, -90, 1.8)
        s.line(x, 20, xt, 20, 0.15, MUT)
        s.text(xt, 22.7, label, 3.15)
    head(s, 78, 6, "主梁计算简图")
    s.text(163, 6, "尺寸单位  mm", 2.65, "r", MUT)
    s.rect(79, 15, 83, 7, 0.33, K, FILL)
    for x in (84, 157):
        s.pin(x, 22, 1.1)
        s.cl(x, 12, 28)
    s.dx(84, 157, 32, 28, "计算跨径  L", 3)
    s.dx(79, 162, 40, 22, "预制长  L0", 3)
    s.text(120.5, 47, "梁端至支座中心的距离为 (L0 - L) / 2", 2.95)
    s.text(120.5, 54, "纵向示意放大了两端悬出部分", 2.8, col=MUT)
    s.finish()


def section():
    s = fig(2, 68, "受力主筋横断面和焊接骨架")
    head(s, 1, 3, "跨中截面")
    s.poly(tpoints(37.5, 13, 30, 80), 0.28, K, close=True, fill=FILL)
    s.dx(2.5, 72.5, 9, 13, "2100")
    s.dy(13, 63, 77.4, 72.5, "1500")
    s.line(41.5, 63, 72.2, 63, 0.12, MUT)
    s.cl(37.5, 10, 66)
    for z in [-1, 1]:
        for y, od in zip(d.Y, [d.OD[q] for q in d.D]):
            s.circle(37.5 + z * d.z / 30, 13 + y / 30, od / 60, 0.10, BL, BL)
        s.circle(37.5 + z * d.z / 30, 13 + d.top / 30, 0.55, 0.1, BL, BL)
    s.lead((72.4, 15.6), (63, 24.5), 51, "端厚 80", 2.8, "r", BL)
    s.lead((35.8, 59), (23.5, 53), 5, "两片骨架", 2.8, "r", BL)
    s.lead((40.7, 62), (48, 57), 65, "腹板 200", 2.8)
    s.lead((34.3, 18.35), (21, 26), 5, "根厚 160", 2.8, "r")
    head(s, 87, 3, "梁底放大")
    s.text(163, 3, "自下向上编号", 2.75, "r", MUT)
    cx = 117

    def Y(y):
        return 61 + (y - 1500) / 5.3

    def X(z):
        return cx + z / 5.3

    s.poly([(X(-100), 10), (X(-100), 61), (X(100), 61), (X(100), 10)], 0.28, K)
    s.cl(cx, 8, 62)
    s.poly(
        [(X(-d.leg), 13)] + [(X(z), Y(y)) for u, y, z in hoop(0) if y > 1000] + [(X(d.leg), 13)],
        1.4,
        CY,
    )
    for i, (y, diam) in enumerate(zip(d.Y, d.D), 1):
        for sign in [-1, 1]:
            s.circle(X(d.z * sign), Y(y), d.OD[diam] / 10.6, 0.18, BL, BL)
        s.line(X(d.z + d.OD[diam] / 2), Y(y), 142, Y(y), 0.15, ST)
        s.text(144, Y(y), f"N{i}    2Φ{diam}", 2.85, "l", K)
    s.dy(Y(d.Y[0]), 61, 93, X(-100), "53.5", 2.7)
    s.dx(X(-d.z), X(d.z), 9, Y(d.Y[-1]) - 3.5, "78.5", 2.65)
    s.text(cx, 65, "两列最小净距 42.7", 2.75, col=BL)
    s.finish()


def shear():
    s = fig(3, 64, "半跨剪力包络和分区抗力")
    X = lambda x: 14 + 146 * x / d.H
    Y = lambda v: 54 - v * 0.063
    for v in range(0, 701, 100):
        s.line(14, Y(v), 160, Y(v), 0.12, LT)
        s.text(11, Y(v), v, 2.7, "r", MUT)
    for x in (0, 750, 2300, 3500, 4900, 6500, 8200, 9800):
        s.line(X(x), Y(700), X(x), 54, 0.11, LT)
        s.text(X(x), 57.4, x, 2.62, col=MUT)
    s.text(14, 4, "V / kN", 3, "l", K, True)
    s.text(161, 62, "u / mm", 2.65, "r", MUT)
    v = A["p"]
    l, r = A["s"]["lower"]
    for x0, x1, k in [(0, 2300, l["cap"]), (2300, 9800, r["cap"])]:
        s.line(X(x0), Y(k), X(x1), Y(k), 0.51, CY, (1.7, 0.75))
    s.line(X(2300), Y(l["cap"]), X(2300), Y(r["cap"]), 0.4, CY)
    s.line(X(0), Y(v["V0"]), X(d.H), Y(v["Vh"]), 0.59, BL)
    s.line(X(0), Y(A["node"]["R"]), X(d.H), Y(0), 0.36, RED, (3, 1, 0.55, 1))
    for x, col, lab, dash in [
        (38, BL, "题给包络", ()),
        (73, RED, "等效均布剪力", (3, 1, 0.55, 1)),
        (115, CY, "混凝土与箍筋下界", (1.7, 0.75)),
    ]:
        s.line(x, 4, x + 9, 4, 0.45, col, dash)
        s.text(x + 11, 4, lab, 2.75, "l", col)
    for x, zone in [(1160, l), (7050, r)]:
        s.text(
            X(x),
            Y(zone["cap"]) - 3.3,
            f"按 {zone['sv']} 计   {zone['cap']:.1f}",
            2.68,
            col=K,
            bg=True,
        )
    s.line(X(2300), Y(530), X(2300), 54, 0.25, ST, (3, 1, 0.7, 1))
    # 按 5.2.13 以水平分割线给直线剪力包络分配弯起钢筋。
    sh = A["s"]
    yc = Y(sh["share"])
    s.line(X(0), yc, X(4650), yc, 0.25, K, (1, 0.8))
    for u, k in ((750, "N3"), (d.bends[0]["B"], "N4")):
        value = v["V0"] + (v["Vh"] - v["V0"]) * u / d.H
        s.line(X(u), Y(value), X(u), yc, 0.52, K)
        s.circle(X(u), Y(value), 0.43, 0.14, K, K)
        s.text(X(u), yc + 2.65, k, 2.51, col=K, bg=True)
    s.circle(X(sh["usplit"]), yc, 0.6, 0.21, K, WHITE)
    s.text(X(3750), yc - 2.48, f"分割线  {sh['share']:.2f}", 2.57, col=K, bg=True)
    s.finish()


def bend():
    s = fig(4, 66, "左半跨弯起主筋与抗弯包络")
    X = lambda u: 11 + u / 66
    Y = lambda y: 6 + y / 66
    s.rect(X(-180), 6, 19960 / 132, 1500 / 66, 0.22, MUT)
    s.line(X(0), Y(750), X(d.H), Y(750), 0.13, LT, (3, 0.8, 0.4, 0.8))
    s.pin(11, Y(1500), 0.88)
    for i in range(1, 8):
        s.poly([(X(u), Y(y)) for u, y, z in main(i)], 0.35 if i != 7 else 0.25, BL if i >= 3 else K)
    for r in d.bends:
        s.text(X(r["C"]) + 2.7, Y(750) - 2.7, r["id"], 2.45, col=BL, bg=True)
        s.line(X(r["T"]), Y(r["y"]), X(r["T"]), 59, 0.15, ST, (1, 0.6))
    Ym = lambda m: 36 + m / 165
    s.line(X(0), 36, X(d.H), 36, 0.23, K)
    for u in (0, 4900, 9800):
        s.cl(X(u), 3, 60)
        s.text(X(u), 63, u, 2.7, col=MUT)
    s.poly([(X(u), Ym(A["p"]["Md"] * d.factor(u))) for u in range(0, 9801, 20)], 0.45, BL)
    coords = []
    for lo, r in zip([0] + [v["T"] for v in d.bends], A["f"]["tests"]):
        coords.extend([(X(lo), Ym(r["Mu"])), (X(r["u"]), Ym(r["Mu"]))])
    s.poly(coords, 0.47, CY)
    s.text(156, 13, "左支座起算，右半跨对称", 2.9, "r", MUT)
    s.text(156, 20, "弯筋计入点取下部水平切点 T", 2.9, "r", K)
    for i, (label, col) in enumerate([("弯矩包络", BL), ("水平段抗力", CY)]):
        x = 98 + 31 * i
        s.line(x, 41, x + 6, 41, 0.49, col)
        s.text(x + 7, 41, label, 2.55, "l", col, bg=True)
    s.finish()


def anchor():
    s = fig(5, 54, "N3 横锚空间构造与展开")
    head(s, 2, 3, "支点俯视")
    head(s, 89, 3, "斜向与横向组成的弯曲平面")
    X = lambda u: 21 + u / 10
    Z = lambda z: 29 - z / 35
    s.cl(21, 6, 52)
    s.line(X(-160), 29, X(570), 29, 0.13, ST, (2, 1, 0.6, 1))
    s.line(X(d.u13), Z(-765), X(d.u13), Z(765), 0.76, RED)
    for side in [-1, 1]:
        pts = main(3, side)
        s.poly([(X(u), Z(z)) for u, y, z in pts[:92]] + [(X(540), Z(d.z * side))], 0.85, BL)
    s.lead((X(d.u13), Z(445)), (12, 12), 2, "N13", 2.55, "r", RED)
    s.lead((21, Z(610)), (30, 10), 49, "横直段 480", 2.65, col=BL)
    s.lead((X(352), Z(-d.z)), (62, 40), 76, "2Φ22", 2.8, col=BL)
    s.text(31, 47, "u = 0", 2.75, "l", MUT)
    s.text(77, 23, "向跨中", 2.58, "r", MUT)
    s.line(65, 26, 77, 26, 0.2, MUT)
    s.arrow(77, 26, 0, 2)
    s.line(83, 1, 83, 53, 0.15, LT)
    # 真形局部，水平方向沿斜直段，纵向为 z
    ox, oy, k = 103, 46, 20
    r = d.bends[0]["R"] / k
    s.poly([(ox, oy - 717 / k)] + seq(ox + r, oy - r, r, 180, 90) + [(159, oy)], 0.85, BL)
    s.poly([(ox, oy - r), (ox, oy), (ox + r, oy)], 0.15, ST)
    s.line(ox + r, oy - r, ox + r - r / sqrt(2), oy - r + r / sqrt(2), 0.18, MUT)
    s.arrow(ox + r - r / sqrt(2), oy - r + r / sqrt(2), 135, 1.7)
    s.dx(ox, ox + r, 50.8, oy, "237", 2.65)
    s.dy(oy - 717 / k, oy - r, 96, ox, "480", 2.75)
    s.circle(ox, oy - r, 0.65, 0.2, RED, RED)
    s.circle(ox + r, oy, 0.65, 0.2, RED, RED)
    s.text(107, oy - r - 1, "Q", 3, col=RED)
    s.text(116, 42.7, "P", 3, col=RED)
    s.text(127, 34.5, "R = 237", 2.85, col=BL)
    s.text(157, 42, "45° 斜直段", 2.75, "r", BL)
    s.text(161, 14, "两翼各一根，左右镜像", 2.73, "r", K)
    s.text(161, 21, "P 至 Q 为 90° 空间转弯", 2.73, "r", K)
    s.finish()


def inclined():
    s = fig(6, 61, "斜截面抗弯的交点、压端和箍筋")
    q = A["j"]["samples"][1]
    X = lambda u: 7 + (u - 1640) / 28
    Y = lambda y: 3 + y / 28
    s.rect(3, Y(0), 69, Y(d.h) - 3, 0.22, K, fill=FILL)
    for u in d.one_ties:
        if 5 < X(u) < 71:
            hit = u in q["hits"]
            s.line(X(u), Y(d.top), X(u), Y(d.Y[0]), 0.34 if hit else 0.19, CY if hit else LT)
    for i in range(1, 5):
        ps = main(i)
        s.poly(
            [(X(1620), Y(d.Y[i - 1] if i != 4 else d.upper + 620))]
            + [(X(u), Y(y)) for u, y, z in ps if 1620 < u < 3420]
            + [(X(3420), Y(d.Y[i - 1]))],
            0.43,
            BL,
        )
    s.line(X(q["s"]), Y(1500), X(q["t"]), Y(q["x"]), 0.63, RED)
    s.circle(X(q["u"]), Y(q["y"]), 0.86, 0.18, RED, WHITE)
    s.text(X(q["s"]) - 1, 59.1, "s", 3, col=RED)
    s.text(X(q["t"]) + 3, 5.5, "t", 3, col=RED, bg=True)
    s.text(7, 11, "N4 下弧", 2.83, "l", BL, True, bg=True)
    head(s, 80, 5, "下弧相交算例")
    for j, (name, val) in enumerate(
        [
            ("受拉端 s", f"{q['s']:.2f} mm"),
            ("受压端 t", f"{q['t']:.2f} mm"),
            ("交点 (u, y)", f"({q['u']:.2f}, {q['y']:.2f})"),
            ("局部倾角", f"{q['theta']:.2f}°"),
            ("穿越竖肢", f"{q['n']} 道双肢箍"),
        ]
    ):
        y = 14 + j * 8.4
        s.text(80, y, name, 3, "l", MUT)
        s.text(161, y, val, 3, "r", K)
        s.line(80, y + 4, 161, y + 4, 0.13, LT)
    s.text(80, 57, "圆点表示斜截面与 N4 下弯弧的交点。", 2.76, "l", RED)
    s.finish()


def lifting():
    s = fig(7, 45, "兜底吊装的力学模型")
    a = 14
    b = 152
    s.rect(3, 16, 160, 6, 0.28, K, FILL)
    s.line(3, 8, 163, 8, 0.22, BL)
    for i in range(33):
        x = 3 + i * 5
        s.line(x, 8, x, 15.7, 0.2, BL)
        s.arrow(x, 15.7, 90, 1.9, BL)
    for x in (a, b):
        s.line(x, 32, x, 22, 0.47, RED)
        s.arrow(x, 22, -90, 2.8, RED)
        s.text(x + 3, 27, "R", 3, "l", RED)
    s.text(83, 3, "自重均布   q = 1.20 × 26 × A", 3.1, col=BL, bold=True)
    s.dx(a, b, 36, 31.5, "19 600")
    s.dx(3, a, 36, 22, "180")
    s.dx(b, 163, 36, 22, "180")
    s.text(83, 42, "双点竖直兜底，吊点与支座中心重合。图中悬臂已放大。", 2.84, col=MUT)
    s.finish()


def camber():
    s = fig(8, 52, "预拱度放样曲线")
    X = lambda u: 12 + u / 140
    Y = lambda w: 42 - 0.92 * w
    for u in (0, 2450, 4900, 7350, 9800, 12250, 14700, 17150, 19600):
        s.line(X(u), Y(40), X(u), Y(0), 0.13, LT)
        s.text(X(u), 45.4, u, 2.6, col=MUT)
    for w in (0, 10, 20, 30, 40):
        s.line(12, Y(w), 152, Y(w), 0.13, LT)
        s.text(9, Y(w), w, 2.62, "r", MUT)
    s.text(12, 2.4, "向上 / mm", 2.7, "l", MUT)
    val = A["w"]["adopt"]
    s.poly([(X(u), Y(val * d.factor(u))) for u in range(0, 19601, 35)], 0.5, BL)
    for u in (4900, 9800, 14700):
        w = val * d.factor(u)
        s.circle(X(u), Y(w), 0.74, 0.14, BL, BL)
        s.text(X(u), Y(w) - 3.15, f"{w:.1f}", 2.9, col=BL, bg=True, bold=True)
    s.text(152, 50, "支座起算 / mm", 2.64, "r", MUT)
    s.finish()


def node():
    s = fig(9, 53, "梁端等效节点模型")
    n = A["node"]
    u0 = 22
    k = 33
    y0 = 4

    def x(u):
        return u0 + u / k

    def y(dep):
        return y0 + dep / k

    q = y(75)
    b = y(1500 - n["ha"] / 2)
    s.rect(x(-180), y0, 53, 1500 / k, 0.23, ST, WHITE)
    s.rect(x(-150), y(1500), 300 / k, 2, 0.22, K, FILL)
    s.rect(x(-150), y(1500 - n["ha"]), 300 / k, n["ha"] / k, 0.17, CY, FILL)
    s.rect(x(600), y0, 300 / k, 150 / k, 0.17, CY, FILL)
    s.line(u0, b, x(750), q, 1.35, BL)
    s.line(u0, b, 70, b, 0.69, RED)
    s.line(x(750), q, 70, q, 0.69, BL)
    for x0, y1, y2 in [(u0, 52, 49), (x(750), 0.1, y0)]:
        s.line(x0, y1, x0, y2, 0.39, K)
        s.arrow(x0, y2, 90 if y1 < y2 else -90, 2, K)
    s.arrow(70, b, 0, 2.35, RED)
    s.arrow(x(750) + 1, q, 180, 2.35, BL)
    s.dy(q, b, 10, x(-180), "z = " + numf(n["z"]), 2.85)
    s.line(16, q, x(750), q, 0.12, LT, (1, 0.7))
    s.line(x(750), q, x(750), b, 0.15, MUT, (2, 0.8))
    s.dx(u0, x(750), 40.5, 42.2, "750", 2.76, False)
    s.text(28, 24, "C", 3.4, col=BL, bold=True, bg=True)
    s.text(62, b - 3.5, "T", 3.2, col=RED, bold=True)
    s.text(61, q + 4, "T", 3.2, col=BL, bold=True)
    s.text(51, 2, "R", 2.8)
    s.text(28.5, 51, "R", 2.8)
    s.text(12.7, 50, "CCT", 2.55, col=CY)
    s.text(34, 2, "CCC", 2.6, col=CY)
    head(s, 82, 5, "梁端支承模型")
    for i, txt in enumerate(
        [
            "支承面取 300×200，紧贴腹板全宽。",
            "上节点的水平投影长暂取 300。",
            "下弦拉杆为 N1、N2，上弦为受压混凝土。",
            "蓝线为压杆，红线为拉杆。",
            "上下两竖向力为局部模型的等效作用。",
        ]
    ):
        s.text(82, 14 + 8.15 * i, txt, 2.92, "l", K)
    s.finish()


def numf(v):
    return f"{v:.2f}"


def projection():
    s = fig(10, 55, "斜截面投影和弯筋交点")
    x0 = 8
    X = lambda u: x0 + u / 28
    Y = lambda y: 4 + y / 37
    s.rect(x0, 4, 142, 1500 / 37, 0.24, ST, fill=FILL)
    t = next(q for q in A["s"]["checks"] if q["s"] == 750)
    for i in range(1, 7):
        pts = main(i)
        vs = [(X(u), Y(y)) for u, y, z in pts if 0 <= u < 3970]
        if i < 3:
            vs = [(x0, Y(d.Y[i - 1]))]
        vs.append((150, Y(d.Y[i - 1] if i != 6 else d.upper + 3970 - 2920)))
        s.poly(vs, 0.41, BL)
    s.line(X(t["s"]), Y(A["f"]["sec"][0]["h0"]), X(t["t"]), Y(0), 0.58, RED)
    for u in (t["s"], t["t"]):
        s.cl(X(u), 1.6, 48, 0.15, MUT)
    for r in t["hits"]:
        x = X(r["u"])
        y = Y(d.bends[int(r["id"][1]) - 3]["yt"] + r["u"] - d.bends[int(r["id"][1]) - 3]["U"])
        s.circle(x, y, 0.84, 0.3, RED, WHITE)
        s.text(x + 2.7, y + 4, r["id"], 2.7, col=RED, bg=True)
    s.dx(X(t["s"]), X(t["t"]), 52, 48, "c = " + numf(t["C"]), 2.84, False)
    s.text(X(t["s"]) - 3.5, 47.6, "s = 750", 2.8, "r", MUT)
    s.text(X(t["t"]) + 3.5, 47.6, "t = " + numf(t["t"]), 2.8, "l", MUT)
    s.text(145, 12, "N6 上弧不计", 2.70, "r", BL, bg=True)
    s.dy(Y(0), Y(1500), 163, 150, "1500", 2.62)
    s.finish()


def stress():
    s = fig(11, 58, "开裂截面受压区与分层应力")
    a = A["c"]["rows"][-1]
    x = a["x"]
    Y = lambda v: 5 + v / 32
    X = lambda z: 38 + z / 32
    s.poly(tpoints(38, 5, 32, 80), 0.25, K, close=True, fill=WHITE)
    s.poly(
        [
            (X(-820), 5),
            (X(820), 5),
            (X(820), Y(120)),
            (X(100), Y(120)),
            (X(100), Y(x)),
            (X(-100), Y(x)),
            (X(-100), Y(120)),
            (X(-820), Y(120)),
        ],
        0.1,
        BL,
        close=True,
        fill="#CAE0E7",
    )
    for sign in (-1, 1):
        for i, y in enumerate(d.Y):
            s.circle(X(sign * d.z), Y(y), d.OD[d.D[i]] / 64, 0.10, BL, BL)
    s.dy(Y(0), Y(x), 2.5, 5, "x0", 2.60, side=1)
    s.line(10, Y(x), 154, Y(x), 0.15, ST, (3, 1, 0.6, 1))
    s.text(66, Y(x) + 3.7, "中性轴", 2.8, "r", MUT)
    s.text(40, 6.8, "等厚压区", 2.58, col=BL)
    s.text(31.5, 50, "N1", 2.82, "r", BL)
    s.line(90, Y(0), 90, Y(1500), 0.23, ST)
    s.poly([(78, 5), (90, 5), (90, Y(x))], 0.29, BL, close=True, fill="#CAE0E7")
    s.line(90, Y(x), 90 + 12 * (1500 - x) / x, Y(1500), 0.24, MUT, (1, 0.72))
    for dep in d.Y:
        v = 90 + 12 * (dep - x) / x
        s.line(90, Y(dep), v, Y(dep), 0.34, RED)
        s.circle(v, Y(dep), 0.47, 0.13, RED, RED)
    s.text(96, 6, "混凝土压应力", 2.79, "l", BL)
    s.text(154, 34, "钢筋拉应力", 2.87, "r", RED)
    s.text(153, 55.5, "最下排 N1 距中性轴最远", 2.77, "r", RED)
    s.text(78, 28, "应变按直线分布", 2.69, "r", MUT)
    s.finish()


def clearance():
    s = fig(12, 63, "首排空间转弯与箍筋竖肢净隙")
    r = A["spatial"]["upper"]
    head(s, 2, 3, "N3 上弯局部俯视")
    head(s, 89, 3, "沿公法线量取外包半径")
    s.line(83, 1, 83, 61, 0.16, LT)
    X = lambda u: 7 + u * 0.32
    Z = lambda z: 54 - z * 0.32
    # 竖肢在俯视图上投为一点，弯起钢筋的投影为椭圆弧。
    arm = [(X(u), Z(z)) for u, y, z in main(3, 1, 0.5) if z < 133 and u < 185]
    arm.append((X(222), Z(d.z)))
    s.poly(arm, 0.72, BL)
    s.line(X(7), Z(d.leg), X(230), Z(d.leg), 0.18, ST, (2.8, 1, 0.5, 1))
    for u in (51, 146, 220):
        s.circle(X(u), Z(d.leg), 1.28, 0.2, CY, CY)
        s.text(
            X(u) - (2.4 if u == r["tie"] else 0),
            Z(d.leg) - 4.6,
            str(u),
            2.9,
            col=CY,
            bold=True,
            bg=True,
        )
    p = (X(r["u"]), Z(r["z"]))
    s.line(*p, X(r["tie"]), Z(d.leg), 0.44, RED)
    s.circle(*p, 0.65, 0.22, RED, WHITE)
    s.lead((X(r["tie"]), Z(d.leg) - 0.6), (65, 15), 80, "N8 竖肢", 2.8, "l", CY)
    s.lead(arm[4], (13, 11), 2, "N3", 2.9, "r", BL)
    s.lead(p, (43, 48), 15, "最近点", 2.8, "r", RED)
    s.text(45, 59, "箍肢位置 u / mm", 2.8, col=MUT)
    cx, cy, k = 111, 33, 1.53
    right = cx + k * r["distance"]
    s.circle(cx, cy, k * d.OD[22] / 2, 0.4, BL, FILL)
    s.circle(right, cy, k * d.dt / 2, 0.35, CY, "#DCF0EB")
    s.line(87, cy, 156, cy, 0.19, ST, (2.4, 0.9, 0.4, 0.9))
    for xx, caption, color in [(cx, "N3", BL), (right, "N8", CY)]:
        s.line(xx, cy - 2.2, xx, cy + 2.2, 0.2, color)
        s.text(xx, cy - 3.65, caption, 2.75, col=color, bold=True)
    s.dx(cx, right, 10.8, cy - 2.6, f"轴距 {r['distance']:.2f}", 2.72)
    s.text(cx, 40.2, "外径 25.1", 2.95, col=BL)
    s.lead((right + 1, cy + 5.85), (149.3, 46), 164, "φ8", 2.78, "l", CY)
    mid = cx + k * (d.OD[22] / 2 + r["gap"] / 2)
    s.line(mid, cy + 2.2, mid, 53.2, 0.27, RED)
    s.arrow(mid, cy + 1, -90, 2.15, RED)
    s.text(
        126,
        58.3,
        f"净距  {r['distance']:.2f} − 12.55 − 4 = {r['gap']:.2f} mm",
        3.0,
        col=RED,
        bold=True,
    )
    s.finish()


def wing():
    s = fig(13, 61, "单侧翼板的构造配筋与斜底轮廓")
    X = lambda z: 11 + z / 7.65
    Y = lambda y: 20 + y / 7.65
    outer = 1050
    ix = A["p"]["bf"] / 2
    top = A["f"]["effectiveTop"]
    head(s, 2, 3, "单侧翼板与腹板交界")
    s.text(164, 3, "|z| 自腹板中心线向外量取    单位 mm", 2.7, "r", MUT)
    s.poly(
        [(X(ix), Y(0)), (X(outer), Y(0)), (X(outer), Y(80)), (X(ix), Y(top))],
        0,
        BL,
        "line",
        True,
        "#F6E1D7",
    )
    s.poly(
        [(X(0), Y(0)), (X(outer), Y(0)), (X(outer), Y(80)), (X(100), Y(160)), (X(100), Y(223))],
        0.35,
        K,
    )
    s.cl(X(0), 17, Y(225), 0.2, ST)
    s.dx(X(0), X(ix), 13.8, Y(0), "有效翼宽的一半  820", 2.95)
    s.dx(X(ix), X(outer), 13.8, Y(0), "230", 2.95)
    s.line(X(ix), Y(-5), X(ix), Y(139), 0.23, RED, (2.3, 1))
    s.dy(Y(0), Y(80), 155, X(outer), "80", 2.88, 1)
    s.dy(Y(0), Y(160), 5.8, X(0), "160", 2.84)
    s.line(6, Y(160), X(100), Y(160), 0.13, ST)
    s.line(X(0), Y(d.ytie), X(1020), Y(d.ytie), 0.76, BL)
    for z in d.wing_z:
        col = RED if z > ix else CY
        x = X(z)
        s.circle(x, Y(d.ydeck), 0.64, 0.17, col, col)
        s.line(x, Y(d.ydeck) + 1.1, x, 46.2, 0.16, col, (1.1, 0.65))
        s.text(x, 49.1, str(z), 2.85, col=col, bold=True)
    s.text(14.1, 49.1, "|z|", 2.86, col=ST)
    s.lead((X(610), Y(d.ytie)), (X(590), 23), X(470), "N11  Φ12", 2.71, "r", BL)
    s.text(50, 57.3, "N12  Φ8  纵向分布筋，每侧 7 根", 3.0, col=CY, bold=True)
    s.text(132, 57.3, "外侧 2 根计入超宽区", 2.95, col=RED, bold=True)
    s.finish()


def end_window():
    s = fig(14, 56, "端模内竖向平行钢筋净距核对")
    head(s, 2, 3, "梁端横切面俯视  ·  正 z 半幅")
    X = lambda u: 7 + (u + d.a) * 0.41
    Z = lambda z: 49 - z * 0.41
    s.poly([(X(-d.a), Z(0)), (X(-d.a), Z(100)), (X(0), Z(100))], 0.32, K)
    s.cl(X(0), Z(100) - 0.5, Z(0) + 1.1, 0.16, ST)
    s.line(X(-d.a) - 1, Z(0), X(0) + 1, Z(0), 0.17, ST, (2.6, 0.9, 0.5, 0.9))
    s.text(X(-d.a) - 3.1, 26, "端", 2.7, col=MUT)
    s.text(X(-d.a) - 3.1, 30, "模", 2.7, col=MUT)
    s.text(X(-d.a), 53, "−180", 2.6)
    s.text(X(0), 53, "0", 2.6)
    s.text(X(-60), 53, "u / mm", 2.65, col=MUT)
    s.circle(X(-109), Z(0), 4.10, 0.22, ST)
    s.lead((X(-109) + 3, Z(0) - 3), (56, 41), 74, "试棒 φ20", 2.66, col=ST)
    for i, (r, u) in enumerate(zip((d.r1, d.r2), d.one_ties[:2])):
        x, y = X(d.xc - r), Z(d.z)
        xs, ys = X(u), Z(d.leg)
        s.line(x, y, xs, ys, 0.52, RED)
        s.circle(x, y, 0.41 * d.OD[d.D[i]] / 2, 0.33, BL, FILL)
        s.circle(xs, ys, 0.41 * d.dt / 2, 0.28, CY, "#DCF0EB")
        s.text(x, y, f"N{i + 1}", 2.92, col=BL, bold=True)
        s.text(xs, ys - 4.05, "N8", 2.73, col=CY, bold=True)
        s.text(xs, ys - 8.6, str(u).replace("-", "−"), 2.74, col=CY)
    head(s, 89, 3, "竖向直段定位")
    s.text(164, 3, "单位 mm", 2.66, "r", MUT)
    for i, row in enumerate(
        [
            ("编号", "u", "z", "外径"),
            ("N1", "−111.10", "39.25", "35.8"),
            ("N2", "−79.00", "39.25", "28.4"),
            ("N8-1", "−149.00", "62.00", "8.0"),
            ("N8-2", "−44.00", "62.00", "8.0"),
        ]
    ):
        y = 10.4 + i * 7.65
        s.line(89, y + 3.6, 164, y + 3.6, 0.17, LT)
        for j, t in enumerate(row):
            s.text(
                [90, 122, 144, 163][j],
                y,
                t,
                2.91,
                "r" if j else "l",
                col=ST if not i else BL if i < 3 else CY,
                bold=not i,
            )
    s.text(126.5, 50.8, "红线沿两竖肢轴心连线量取净距", 2.74, col=RED)
    s.finish()


def build():
    for fn in (
        geometry,
        section,
        shear,
        bend,
        anchor,
        inclined,
        lifting,
        camber,
        node,
        projection,
        stress,
        clearance,
        wing,
        end_window,
    ):
        fn()


if __name__ == "__main__":
    build()
