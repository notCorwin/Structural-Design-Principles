"""报告矢量插图。E04、E28 等数据直接驱动曲线和三角网格。"""

from __future__ import annotations

import itertools
import math
from collections import defaultdict

import layout as cfg
from cages import engineering
from drafting import (
    AMBER,
    DARK,
    GRAY,
    GREEN,
    HAIR,
    INK,
    LIGHT,
    SOFT,
    WARM,
    WHITE,
    A,
    B,
    D,
    Pen,
    rows,
    tone,
)


def cover():
    # 斜轴测，一个梁端剖开。按浇筑层次绘制，保留真实筋位和近端两列孔。
    p = Pen("F01-梁端轴测", 106)

    def xyz(u, y, z):
        return 58 + 0.0188 * u + 0.033 * z, 64 + 0.017 * y - 0.009 * u + 0.012 * z

    def poly(verts, fill=None, c=DARK, w=0.16):
        p.pathline([xyz(*v) for v in verts], c, w, fill, close=True)

    def wire(verts, c, w=0.17):
        p.pathline([xyz(*v) for v in verts], c, w)

    def body(l, r):
        t, b, h = cfg.T, cfg.B // 2, cfg.H
        R = cfg.PC // 2
        pts = [(-R, 0), (-R, t), (-b, t), (-b, h), (b, h), (b, t), (R, t), (R, 0)]
        poly([(l, y, z) for z, y in pts], LIGHT, GRAY)
        for i, j, col in ((4, 5, "#C4D8DC"), (6, 7, "#C9DDE1"), (0, 7, "#E2EBEC")):
            a, d = pts[i]
            e, f = pts[j]
            poly([(l, d, a), (r, d, a), (r, f, e), (l, f, e)], col, DARK, 0.18)
        for x in (l + 450, l + 900, l + 1350, l + 1800):
            if x >= r:
                break
            wire([(x, 0, -R), (x, 0, R), (x, t, R)], "#A7BFC3", 0.12)
        for z in (-b, b):
            wire([(l, t, z), (l, h, z)], DARK, 0.19)

    body(630, 3330)
    for u in (650, 1200, 1750, 2300, 2850):
        wire([(u, 0, 770), (u, 0, 1130)], "#8EBAB8", 0.14)
    poly(
        [(630, 0, 770), (3330, 0, 770), (3330, 0, 1150), (630, 0, 1150)], GREEN, A, 0.18
    )
    poly(
        [(630, 0, 1150), (3330, 0, 1150), (3330, cfg.T, 1150), (630, cfg.T, 1150)],
        "#ABD8D3",
        A,
        0.17,
    )
    bars = engineering()
    styles = {
        "E1": (B, 0.57),
        "E2": (AMBER, 0.34),
        "E3": (AMBER, 0.32),
        "E4": (AMBER, 0.32),
        "E5": (DARK, 0.23),
        "E6": (A, 0.18),
        "E7": (DARK, 0.18),
        "E8": (A, 0.29),
        "E9": (DARK, 0.21),
        "E10": (B, 0.29),
        "E11": (AMBER, 0.27),
        "E12": (DARK, 0.27),
        "E13": (A, 0.29),
    }

    def show(bar):
        pts = bar.path.sample(8)
        c, w = styles[bar.mark]
        for v, q in itertools.pairwise(pts):
            if min(v[0], q[0]) >= 630:
                continue
            if max(v[0], q[0]) > 630:
                t = (630 - v[0]) / (q[0] - v[0])
                end = tuple(x + t * (y - x) for x, y in zip(v, q))
                if v[0] < 630:
                    q = end
                else:
                    v = end
            wire([v, q], c, w)

    for mark in (
        "E6",
        "E7",
        "E4",
        "E3",
        "E2",
        "E1",
        "E5",
        "E12",
        "E11",
        "E10",
        "E13",
        "E8",
        "E9",
    ):
        for bar in bars:
            if bar.mark == mark:
                show(bar)
    for col in cfg.HOLE_U[:2]:
        for y in cfg.HOLE_Y:
            v = xyz(col, y, 280)
            wire([(col, y, -340), (col, y, 280)], "#9E5D28", 0.82)
            p.dot(*v, 0.61, "#F3C480", B, 0.13)
    p.pathline([(4, 20), (24, 20), xyz(-282, 55, -440)], GRAY, 0.19)
    p.dot(*xyz(-282, 55, -440), 0.59, A)
    p.lab(4, 15, "01    交错 U 筋", 3.1, A)
    p.pathline([(161, 77), (128, 77), xyz(1700, 250, 1150)], GRAY, 0.19)
    p.dot(*xyz(1700, 250, 1150), 0.57, A)
    p.lab(161, 72.5, "02    后浇连接带", 3.1, A, "r")
    p.pathline(
        [(161, 98), (77, 98), xyz(cfg.HOLE_U[1], cfg.HOLE_Y[-1], 280)], GRAY, 0.19
    )
    p.dot(*xyz(cfg.HOLE_U[1], cfg.HOLE_Y[-1], 280), 0.55, B)
    p.lab(161, 93.5, "03    横隔梁贯通弦筋", 3.1, B, "r")
    p.finish()


def overview():
    p = Pen("F02-体系", 70)

    def x(z):
        return 83 + z * 12.25

    def w(d):
        return d * 12.25

    a = 28
    p.flag(2, 2.6, "全幅 12.60 m　｜　按单幅同向两车道试算")
    p.tag(111, 2.6, DARK, "预制内梁")
    p.tag(140, 2.6, A, "后浇带")
    for lo, hi, label in (
        (-6.3, -4.25, "2.05"),
        (-4.25, 4.25, "行车道 8.50"),
        (4.25, 6.3, "2.05"),
    ):
        p.dim(x(lo), x(hi), 12.5, a - 1.5, label, s=2.75)
    for left, right in ((-6.3, -6.2), (6.2, 6.3), (-4.7, -4.25), (4.25, 4.7)):
        p.rect(x(left), a - 8, w(right - left), 8, GRAY)
    for t in (-6.2, 4.7):
        p.rect(x(t), a - 2, w(1.5), 2, HAIR)
        p.text(x(t + 0.75), a - 5.2, "步道", 2.75, GRAY, "c")
    p.rect(x(-6.3), a - 1.22, w(12.6), 1.22, "#A4B3BC")
    r = max((t for t in D["trace"] if t["metric"] == "Md"), key=lambda t: t["uls"])
    for i, z in enumerate(r["z"]):
        p.rect(x(z - 1), a - 6.6, w(2), 2.1, WARM, B, 0.25)
        p.text(x(z), a - 9, "车道 " + str(i + 1), 2.8, B, "c")
        for q in (-0.9, 0.9):
            p.arrow(x(z + q), a - 5.2, x(z + q), a - 1.4, B, 0.38, 1.3)
    for j in range(6):
        mid = (j - 2.5) * 2.1
        left = mid - (1.05 if j == 0 else 0.77)
        right = mid + (1.05 if j == 5 else 0.77)
        color = DARK if j in (1, 2) else GRAY
        p.pathline(
            [
                (x(z), a + w(y))
                for z, y in [
                    (left, 0),
                    (right, 0),
                    (right, 0.28),
                    (mid + 0.21, 0.28),
                    (mid + 0.21, 1.9),
                    (mid - 0.21, 1.9),
                    (mid - 0.21, 0.28),
                    (left, 0.28),
                ]
            ],
            color,
            0.25,
            SOFT if j not in (1, 2) else "#9DC6D2",
            close=True,
        )
        if j < 5:
            p.rect(x(right), a, w(0.56), w(0.28), GREEN, A, 0.24)
        p.line(x(mid), a + 1.6, x(mid), a + 26, GRAY, 0.15, (2, 0.7, 0.2, 0.7))
        p.lab(x(mid), a + 29, "G" + str(j + 1), 3.2, color, "c")
    p.dim(x(-5.25), x(5.25), 67, 60, "5 × 2.10 = 10.50 m", s=2.9)
    p.finish()


def screening():
    p = Pen("F03-选型", 65)
    p.flag(1, 3, "材料量与裂缝控制")
    p.tag(76, 3, GRAY, "初筛未入围")
    p.tag(107, 3, A, "入围")
    p.tag(134, 3, B, "选用截面")
    points = rows(1)
    p.text(1, 10, "裂缝宽度 / mm", 2.75, GRAY)
    vmax = max(float(r["w"]) for r in points)
    vmin = min(float(r["w"]) for r in points)
    lo = math.floor(vmin * 20) / 20
    hi = math.ceil(vmax * 20) / 20
    t = math.floor(min(float(r["volume"]) for r in points))
    u = math.ceil(max(float(r["volume"]) for r in points))
    pt = p.axes(
        (13, 15, 147, 39),
        range(t, u + 1, 1),
        [i / 20 for i in range(round(lo * 20), round(hi * 20) + 1)],
    )
    p.line(*pt(t, 0.16), *pt(u, 0.16), A, 0.22, (2, 1))
    for r in sorted(points, key=lambda r: r["accepted"]):
        ok = r["accepted"] == "True"
        p.dot(
            *pt(float(r["volume"]), float(r["w"])),
            0.87 if ok else 0.59,
            A if ok else "#9AAEB6",
            WHITE,
            0.09,
        )
    q = D["options"][0]
    x, y = pt(q["volume"], q["w"])
    p.dot(x, y, 1.15, B, WHITE, 0.2)
    p.line(x, y - 1.4, x + 4.3, y - 8.7, B, 0.3)
    p.rect(x + 3, y - 13, 33, 4.8, WHITE)
    p.lab(x + 4, y - 10.6, f"{q['h']} × {q['b']} mm", 2.9, B)
    p.text(161, 62, "内梁等效混凝土毛量 / m³", 2.8, GRAY, "r")
    p.finish()


def envel():
    arr = rows(4)
    p = Pen("F04-弯剪扭", 87)
    p.flag(1, 3, "正弯矩上包络 / kN·m")
    for x, c, t in ((73, DARK, "基本"), (100, A, "频遇"), (127, AMBER, "准永久")):
        p.tag(x, 3, c, t)

    def env(key):
        ys = defaultdict(list)
        for r in arr:
            ys[int(r["i"])].append(float(r[key]) * D["factors"][key])
        return [(i * D["span"] / 160, max(a)) for i, a in sorted(ys.items())]

    xt = [0, 2.355, 4.71, 7.065, 9.42]
    pt = p.axes((12, 9, 148, 30), xt, [0, 1250, 2500, 3750, 5000])
    p.pathline(
        [pt(0, 0)] + [pt(x, y) for x, y in env("Md")] + [pt(9.42, 0)],
        None,
        0,
        LIGHT,
        close=True,
    )
    for k, c in (("Md", DARK), ("Ms", A), ("Ml", AMBER)):
        pts = [pt(x, y) for x, y in env(k)]
        p.pathline(pts, c, 0.54)
        q = max(env(k), key=lambda r: r[1])
        p.dot(*pt(*q), 0.8, c, WHITE)
    for x, k, name, marks in (
        (0, "V", "剪力绝对值 / kN", [0, 350, 700, 1050, 1400]),
        (84, "T", "扭矩绝对值 / kN·m", [0, 40, 80, 120, 160]),
    ):
        p.flag(x + 1, 49, name)
        pt = p.axes((x + 12, 55, 64, 22), [0, 2.355, 4.71, 7.065, 9.42], marks)
        p.pathline([pt(a, b) for a, b in env(k)], B if k == "T" else DARK, 0.52)
    p.text(164, 85, "距支点 u / m", 2.65, GRAY, "r")
    p.finish()


def lateral_chart():
    p = Pen("F05-车道扫查", 55)
    p.flag(1, 3, "基准模型　跨中单车道弯矩贡献 / kN·m")
    for x, c, n in ((110, DARK, 2), (136, A, 3)):
        p.tag(x, 3, c, "G" + str(n))
    data = [r for r in rows(18) if abs(float(r["x"]) - D["span"] / 2) < 1e-4]
    high = math.ceil(max(float(r["P"]) + float(r["Q"]) for r in data) / 100)
    pt = p.axes(
        (11, 10, 148, 33),
        [-2.85, -2.1, -1.05, 0, 1.05, 2.1, 2.85],
        [100 * i for i in range(high + 1)],
    )
    for n, c in ((2, DARK), (3, A)):
        arr = [
            (float(r["z"]), float(r["P"]) + float(r["Q"]))
            for r in data
            if int(r["j"]) == n
        ]
        p.pathline([pt(x, y) for x, y in arr], c, 0.58)
        q = max(arr, key=lambda r: r[1])
        p.dot(*pt(*q), 0.81, c, WHITE)
    p.text(159, 52, "车道中心距桥轴 / m", 2.75, GRAY, "r")
    p.finish()


def residual():
    p = Pen("F06-裂缝敏感性", 62)
    p.flag(1, 3, "作用、有效钢筋面积和筋位同时改变")
    for x, c, label in [(83, DARK, "原筋位"), (110, A, "组合Ⅰ"), (139, B, "组合Ⅱ")]:
        p.tag(x, 3, c, label)
    data = rows(17)
    pt = p.axes(
        (13, 11, 146, 39),
        [95, 100, 105, 110, 115],
        [0.14, 0.15, 0.16, 0.17, 0.18, 0.19, 0.2, 0.21],
    )
    for v in (0.16, 0.18, 0.2):
        p.line(*pt(95, v), *pt(115, v), GRAY, 0.2, (2, 1))
    for shift, loss, c in [(0, 0, DARK), (5, 0.02, A), (10, 0.04, B)]:
        values = [
            (float(r["factor"]) * 100, float(r["w"]))
            for r in data
            if int(r["shift"]) == shift and float(r["loss"]) == loss
        ]
        p.pathline([pt(x, y) for x, y in values], c, 0.5)
        for x, y in values:
            p.dot(*pt(x, y), 0.8, c, WHITE)
    p.text(1, 59, "左轴为计算裂缝宽度 / mm", 2.75, GRAY)
    p.text(160, 59, "频遇和准永久弯矩同倍率 / %", 2.75, GRAY, "r")
    p.finish()


def movement():
    p = Pen("F07-模态与曲率", 53)
    p.flag(1, 3, "一阶竖向振型")
    p.flag(85, 3, "半跨等效刚度 / 10¹⁵ N·mm²")
    pt = p.axes(
        (11, 11, 65, 28),
        [0, 4.71, 9.42, 14.13, 18.84],
        [0, 0.5, 1, 1.5],
        xs=(-0.56, 19.4),
        ys=(-0.2, 1.5),
    )
    for n, c in ((1, AMBER), (2, A), (3, DARK)):
        p.pathline([pt(float(r["x"]), float(r[f"G{n}"])) for r in rows(8)], c, 0.42)
        p.tag(6 + (n - 1) * 23, 49, c, f"G{n}")
    pt = p.axes((94, 11, 65, 28), [0, 2.355, 4.71, 7.065, 9.42], [0, 5, 10, 15])
    for k, c in (("B", A), ("Bcr", B)):
        p.pathline(
            [pt(float(r["u_mm"]) / 1000, float(r[k]) / 1e15) for r in rows(7)], c, 0.52
        )
    p.tag(91, 49, A, "变刚度")
    p.tag(126, 49, B, "全裂下界")
    p.finish()


def thermal():
    p = Pen("F08-温度与分层", 69)
    cases = D["thermal"]
    for x, heading in (
        (0, "梯度 / ℃"),
        (52, "自平衡应力 / MPa"),
        (109, "钢筋应力 / MPa"),
    ):
        p.flag(x + 1, 3, heading)
    for x, marks, graphs in (
        (0, [-8, 0, 8, 16], [[14, 5.5, 2.2, 0, 0], [-7, -2.75, -1.1, 0, 0]]),
        (54, [-3, -2, -1, 0, 1, 2], [cases["sp"], cases["sn"]]),
        (108, [-40, 0, 40, 80, 120, 160], []),
    ):
        pt = p.axes((x + 11, 10, 38 if x == 0 else 41, 42), marks, [], ys=(0, 1900))

        def pt2(t, y, pt=pt):
            return (pt(t, y)[0], 62 - pt(t, y)[1])

        for y in [0, 400, 900, 1400, 1900]:
            p.line(*pt2(marks[0], y), *pt2(marks[-1], y), SOFT, 0.18)
            p.text(x + 9, pt2(0, y)[1], str(y), 2.55, GRAY, "r")
        p.line(*pt2(0, 0), *pt2(0, 1900), GRAY, 0.21)
        for line, c in zip(graphs, (B, A)):
            p.pathline([pt2(v, y * 1e3) for v, y in zip(line, cases["ys"])], c, 0.5)
            for v, y in zip(line, cases["ys"]):
                p.dot(*pt2(v, y * 1e3), 0.65, c)
        if not graphs:
            for r in rows(22):
                if r["material"] != "钢筋" or float(r["T"]) != 0:
                    continue
                p.dot(
                    *pt2(float(r["stress"]), float(r["y"])),
                    0.78,
                    B if "-E01-" in r["id"] else DARK,
                )
    p.tag(3, 63, B, "正梯度")
    p.tag(33, 63, A, "反梯度")
    p.text(160, 63, "纵轴为距梁顶 y / mm，右图为无温差频遇值", 2.65, GRAY, "r")
    p.finish()


def holes():
    p = Pen("F09-孔周应力", 77)
    tris = rows(28)
    hh = cfg.HOLE_Y[-2:]
    xx = cfg.HOLE_U[:2]
    xc = sum(xx) / 2
    yc = sum(hh) / 2
    colors = [
        "#DDEBEF",
        "#87C7D2",
        "#14A09C",
        "#19757E",
        "#F9CF80",
        "#EC9049",
        "#C54A2E",
        "#712237",
    ]

    def color(v):
        u = max(0, min(len(colors) - 1.001, (v + 0.25) / 4.5 * (len(colors) - 1)))
        return tone(colors[int(u)], colors[int(u) + 1], u - int(u))

    tris = [
        (r, [(float(r[f"u{t}"]), float(r[f"y{t}"])) for t in range(3)])
        for r in tris
        if abs(float(r["y0"]) - yc) < 168
    ]
    for i, label in enumerate(["标准同质", "标准半模", "标准空孔"]):
        x = 27.5 + 55.5 * i
        scale = 0.177

        def point(u, y, scale=scale, x=x):
            return (x + (u - xc) * scale, 32 + (y - yc) * scale)

        p.c.saveState()
        path = p.c.beginPath()
        path.rect(*p.xy(x - 25, 56), 50 * 2.83465, 48 * 2.83465)
        p.c.clipPath(path, stroke=0)
        for r, v in tris:
            col = color(float(r[label]))
            p.pathline([point(*t) for t in v], col, 0.045, col, close=True)
        p.c.restoreState()
        for u in xx:
            for y in hh:
                p.dot(*point(u, y), 27 * scale, WHITE, GRAY, 0.13)
        p.rect(x - 25, 8, 50, 48, None, HAIR, 0.13)
        row = next(r for r in D["endFE"]["cases"] if r["case"] == label)
        p.lab(
            x,
            3,
            ["同刚度填孔", "半刚度填孔", "持续空孔"][i],
            3.3,
            A if i < 2 else B,
            "c",
        )
        p.dot(*point(row["u"], row["y"]), 0.71, INK, WHITE, 0.22)
        p.lab(x, 60.4, f"峰值 {row['t']:.2f} MPa", 3.1, DARK if i < 2 else B, "c")
    for i in range(110):
        x = 32 + i * 0.9
        p.rect(x, 66, 0.92, 2.5, color(i * 4.25 / 110))
    for val in (0, 1, 2, 2.65, 3.5, 4.25):
        x = 32 + 99 * val / 4.25
        p.line(x, 66, x, 70, GRAY, 0.19)
        p.text(x, 73, f"{val:g}", 2.7, INK, "c")
    p.text(1, 67.2, "主拉应力", 2.85, GRAY)
    p.text(163, 67.2, "MPa", 2.8, GRAY, "r")
    p.finish()


def stm():
    p = Pen("F10-支点传力", 67)
    r = D["node"]
    p.flag(55, 3.5, "支点传力")
    p.flag(91, 2.6, "斜压杆与拉杆作用 / kN")

    def X(u):
        return 24 + u * 0.025

    def Y(y):
        return 10 + y * 0.025

    p.rect(X(-560), Y(0), 74, 47.5, "#F3F6F7", GRAY)
    p.line(X(-560), Y(280), X(2400), Y(280), HAIR, 0.21)
    p.line(X(0), 8, X(0), 64, GRAY, 0.13, (2, 0.8, 0.3, 0.8))
    p.rect(X(-170), Y(1900), 8.5, 2.4, GRAY)
    p.rect(X(-170), Y(1900 - r["ha"]), 8.5, r["ha"] * 0.025, "#BFDAD9", A, 0.24)
    p.rect(X(780), Y(0), 8.5, r["hs"] * 0.025, "#BFDAD9", A, 0.24)
    pt = (X(0), Y(D["sec"]["h0"]))
    top = (X(r["run"]), Y(100))
    p.line(*pt, *top, "#94BEC5", 5.2)
    p.arrow(*pt, *top, DARK, 0.42, 2.4)
    p.arrow(X(0), 64, X(0), 58, A, 0.54, 2)
    p.arrow(X(1940), top[1], *top, DARK, 0.5, 2.6)
    p.arrow(*pt, X(1940), pt[1], B, 0.52, 2.6)
    p.lab(X(2090), pt[1], "T", 3, B, "c")
    p.lab(X(2070), top[1], "C", 3, DARK, "c")
    p.lab(17, 62, "R", 3, A)
    p.text(44, 37, f"{r['theta']:.1f}°", 3, DARK)
    p.dim(X(-560), X(0), 6.5, 10, "560", s=2.3)
    p.dim(X(0), X(950), 6.5, 10, "950", s=2.3)
    for j, (v, q, k) in enumerate(
        [
            ("斜压杆", r["strut"], r["cs"]),
            ("下拉杆", r["tension"], r["rt"]),
            ("承压面", r["R"], r["compare"]),
        ]
    ):
        y = 12 + j * 15
        p.lab(91, y, v, 3.1)
        p.text(164, y, f"{q:.0f}  /  {k:.0f}", 3.1, GRAY, "r")
        p.rect(91, y + 3.6, 73, 3.2, SOFT)
        p.rect(91, y + 3.6, 73 * q / k, 3.2, A)
    p.text(91, 60, "深色段为作用值与相应估算抗力之比", 2.75, GRAY)
    p.finish()


def rollover():
    p = Pen("F11-临时横联", 68)
    r = D["lateral"]
    p.flag(1, 3, "单梁搁置时的侧向平衡")
    p.flag(82, 3, "合力偏心 / mm")

    def X(z):
        return 35 + z * 0.023

    def Y(y):
        return 10 + y * 0.023

    p.pathline(
        [
            (X(z), Y(y))
            for z, y in [
                (-770, 0),
                (770, 0),
                (770, 280),
                (210, 280),
                (210, 1900),
                (-210, 1900),
                (-210, 280),
                (-770, 280),
            ]
        ],
        GRAY,
        0.24,
        LIGHT,
        close=True,
    )
    p.rect(X(-180), Y(1900), 360 * 0.023, 2.4, GRAY)
    p.line(X(-1240), Y(1900) + 2.6, X(1240), Y(1900) + 2.6, DARK, 0.43)
    for s in (1, -1):
        p.line(X(s * 210), Y(400), X(s * 1120), Y(1900) + 2.5, A, 0.82)
        p.dot(X(s * 210), Y(400), 1.05, A)
        p.dot(X(s * 1120), Y(1900) + 2.5, 1.05, A)
    p.arrow(X(0), Y(250), X(0), Y(1250), B, 0.43, 2.4)
    p.dot(X(0), Y(1900 - r["y"] * 1000), 1, B)
    for k in range(3):
        p.arrow(6, Y(660 + k * 290), 14, Y(660 + k * 290), DARK, 0.34, 1.8)
    p.text(2, 21, "侧风", 2.8, GRAY)
    p.arrow(X(0), Y(1900 - r["y"] * 1000), X(1200), Y(1900 - r["y"] * 1000), B, 0.4, 2)
    p.text(54, 22, "惯性力", 2.8, B)
    p.text(35, 62, "横撑示意，支点及节点另设计", 2.8, GRAY, "c")
    pts = rows(32)
    pt = p.axes((93, 11, 65, 39), [0, 2, 5, 10, 15], [0, 60, 120, 180, 240, 300])
    for v in (60, 180):
        p.line(*pt(0, v), *pt(15, v), GRAY, 0.21, (2, 1))
    for i, (s, c) in enumerate([(0.0, DARK), (0.5, A), (1.5, B)]):
        a = [
            pt(float(t["ag"]) * 100, float(t["ex"])) for t in pts if float(t["p"]) == s
        ]
        p.pathline(a, c, 0.47)
        for x, y in a:
            p.dot(x, y, 0.67, c)
        p.tag(81 + i * 28, 63, c, f"{s:g} kPa")
    p.text(158, 57, "横向加速度 / % g", 2.65, GRAY, "r")
    p.finish()


def lineforce():
    p = Pen("F12-横隔弯矩", 61)
    p.flag(1, 3, "横隔梁各切口的弯矩包络 / kN·m")
    p.tag(101, 3, DARK, "端横隔梁")
    p.tag(135, 3, B, "中横隔梁")
    pt = p.axes(
        (13, 11, 146, 38),
        [0, 0.35, 0.7, 1.05, 1.4, 1.75, 2.1],
        [0, 200, 400, 600, 800, 1000],
    )
    table = rows(26)
    for mid, col in ((False, DARK), (True, B)):
        curve = defaultdict(list)
        for r in table:
            if (int(r["i"]) > 0) != mid:
                continue
            s = float(r["x"])
            w = max(float(r["U"]), float(r["vehicle_U"])) * 1.07
            curve[s].append(w)
            curve[round(2.1 - s, 6)].append(w)
        a = [pt(x, max(curve[x])) for x in sorted(curve)]
        p.pathline(a, col, 0.52)
        for j, (x, y) in enumerate(a):
            if j % 2 == 0:
                p.dot(x, y, 0.69, col, WHITE, 0.15)
    p.text(1, 58, "同一荷位计算后，取各格及反向的绝对值包络", 2.65, GRAY)
    p.text(161, 58, "距本格左侧梁轴 / m", 2.65, GRAY, "r")
    p.finish()


def joint():
    p = Pen("F13-闭合接缝", 52)
    X = lambda z: 83 + (z - 1050) * 0.113

    def Y(y):
        return 12 + y * 0.113

    for l, u, c in ((390, 770, LIGHT), (770, 1330, GREEN), (1330, 1710, LIGHT)):
        p.rect(X(l), Y(0), X(u) - X(l), Y(280) - Y(0), c, GRAY, 0.17)
    for d, col in ((1, A), (-1, B)):
        zi = 1197 if d == 1 else 903
        root = 405 if d == 1 else 1695
        pts = [(X(root), Y(55)), (X(zi), Y(55))]
        for t in range(-90, 91, 3):
            a = math.radians(t)
            pts.append((X(zi + d * 85 * math.cos(a)), Y(140 + 85 * math.sin(a))))
        pts.append((X(root), Y(225)))
        # 分两侧错位微移仅用于看清相邻截面的投影。
        p.pathline([(x, y + d * 0.67) for x, y in pts], col, 0.92)
    for z in (850, 980, 1120, 1250):
        for y in (110, 170):
            p.dot(X(z), Y(y), 0.96, DARK)
    p.dim(X(770), X(1330), 7, 12, "560")
    p.dim(X(903), X(1197), 34, 37, "294", s=2.75)
    p.dim(Y(0), Y(280), 4, 8, "280", True, s=2.7)
    p.lab(19, 27.6, "E8", 3.3, A)
    p.lab(146, 27.6, "邻梁 E8", 3.3, B, "c")
    p.text(83, 48, "E13  两层各 4Φ16　｜　彩色环筋位于相邻纵向断面", 2.85, GRAY, "c")
    p.finish()


def limits():
    p = Pen("F14-孔距与环隙", 39)
    r = D["diaphragm"]
    pitch = r["port_pitch"]
    a = r["displacement"]
    b = r["hmax"]
    w = r["hmin"]
    p.flag(1, 3, "相邻孔的净距　/　孔径取上限")
    p.flag(92, 3, "单孔的环隙　/　孔径取下限")
    x = 15
    y = 21.5
    k = 0.315
    for j in (0, 1):
        m = x + (pitch * j) * k
        n = m + a * (1 - 2 * j) * k
        p.dot(n, y, b * k / 2, LIGHT, A, 0.29)
        p.line(m, y - 10.8, m, y + 10.8, GRAY, 0.14, (1, 0.6))
        p.line(n - 6, y, n + 6, y, HAIR, 0.14)
        p.dot(n, y, 0.53, DARK)
    lo = x + (b / 2 + a) * k
    hi = x + (pitch - b / 2 - a) * k
    p.arrow(lo, y, hi, y, B, 0.24, 2, True)
    p.lab((lo + hi) / 2, y - 3, f"{pitch - b - 2 * a:.0f}", 3.2, B, "c")
    p.text(54, 13.8, f"净孔 Φ{b}", 2.95, DARK)
    p.text(54, 21.6, f"孔心各内移 {a}", 2.95, DARK)
    p.text(54, 29.4, f"理论中心距 {pitch}", 2.95, DARK)
    p.line(85, 2, 85, 37, HAIR, 0.16)
    x = 109
    y = 22
    k = 0.525
    p.dot(x, y, w * k / 2, GREEN, A, 0.27)
    p.dot(x + a * k, y, r["dmax"] * k / 2, DARK)
    p.text(x + a * k, y, "Φ36", 3.05, WHITE, "c", bold=True)
    p.arrow(x + (a + r["dmax"] / 2) * k, y, x + w * k / 2, y, B, 0.35, 1, True)
    p.line(x + w * k / 2 + 0.8, y, 129, y, B, 0.18)
    p.lab(131, 22, f"最窄 {r['minAnnulus']:.1f} mm", 3.2, B)
    p.text(131, 14, f"净孔 Φ{w}", 2.9, DARK)
    p.text(131, 30, "按直筋在理论轴上", 2.85, GRAY)
    p.finish()


def pour():
    p = Pen("F15-布料与侧压力", 47)
    m = D["C50"]
    h = D["h"] / 1000
    L = D["length"]
    p.flag(1, 2.9, "预制梁分区布料　/　平面示意")
    p.flag(109, 2.9, "流体侧压力　/　竖向投影")
    l = 2.5
    x = lambda u: l + 99 * u / L
    for i, u in enumerate(m["points"]):
        col = LIGHT if i % 2 else SOFT
        p.rect(x(i * L / 5), 15, 99 / 5, 13.8, col, GRAY, 0.18)
        p.dot(x(u), 21.9, 1.0, A)
        p.text(x(u), 11.3, str(i + 1).zfill(2), 3, DARK, "c")
    p.line(l, 21.9, x(L), 21.9, A, 0.13, (2, 1))
    p.arrow(x(m["points"][3]), 21.9, x(4 * L / 5), 15, B, 0.29, 2.1)
    p.dim(x(0), x(L), 38, 29.5, f"{L:g} m", s=3.15)
    p.text(2, 44, "每区左右对称布料，避免超出经试验验证的流动距离。", 2.84, GRAY)
    p.line(105, 1, 105, 46, HAIR, 0.18)
    p.pathline([(121, 10), (121, 36), (157, 36)], A, 0.24, GREEN, close=True)
    p.line(121, 10, 121, 36, DARK, 0.52)
    for j in range(1, 6):
        v = j / 5
        p.arrow(121 + 36 * v, 10 + 26 * v, 121, 10 + 26 * v, GRAY, 0.2, 1.6)
    p.dim(10, 36, 113, 120, f"{h:.2f} m", True, 2.9)
    p.text(123, 10, "0", 2.7, GRAY)
    p.lab(156, 42, f"{m['peak']:.1f} kPa", 3.3, A, "r")
    p.finish()


def carbonation():
    p = Pen("F16-碳化深度", 53)
    p.flag(1, 2.9, "碳化前缘控制线　/　深度 mm")
    plot = p.axes((10, 11, 89, 34), [0, 20, 40, 60, 80, 100], [0, 10, 20, 30, 40, 50])
    for j, (cover, col) in enumerate(((50, GRAY), (45, A), (40, B))):
        slope = (cover - 5) / 10
        p.pathline(
            [plot(t * t / 100, slope * t / 10) for t in range(101)],
            col,
            0.53 if j == 2 else 0.31,
        )
        p.dot(*plot(100, slope * 10), 0.66, col)
        p.tag(111, 16 + 7 * j, col, f"{cover} mm   ·   k = {slope:.1f}")
    p.text(111, 8, "实测保护层　/　留量 5 mm", 2.82, DARK)
    p.text(111, 39, "年数从暴露起点计", 2.85, GRAY)
    p.text(111, 46, "斜率单位 mm/√年", 2.85, GRAY)
    p.text(102.5, 48.5, "年", 2.65, GRAY)
    p.finish()


def unit_clean():
    p = Pen("F17-截面比较", 46)
    p.flag(1, 3, "C　课程单梁")
    p.flag(84, 3, "E　工程内梁")
    for dx, h, b, hf, edge, w, color in (
        (32, 1500, 200, 160, 80, 2100, GRAY),
        (115, 1900, 420, 280, 280, 1540, A),
    ):

        def xy(x, y, dx=dx):
            return (dx + x * 0.0185, 8.5 + 0.0185 * y)

        if w < 2100:
            for l in (-1050, 770):
                p.rect(*xy(l, 0), 280 * 0.0185, hf * 0.0185, LIGHT, HAIR, 0.18)
        p.pathline(
            [
                xy(s, t)
                for s, t in (
                    (-w / 2, 0),
                    (w / 2, 0),
                    (w / 2, edge),
                    (b / 2, hf),
                    (b / 2, h),
                    (-b / 2, h),
                    (-b / 2, hf),
                    (-w / 2, edge),
                )
            ],
            color,
            0.32,
            SOFT if w == 2100 else GREEN,
            close=True,
        )
        p.dim(
            xy(0, 0)[1], xy(0, h)[1], dx - 24, dx - w * 0.00925 - 1, str(h), True, s=2.6
        )
        p.dim(dx - b * 0.00925, dx + b * 0.00925, 31.5, 29.5, "", s=2.5)
        p.text(dx + 10, 32, str(b), 2.8, DARK)
        p.lab(dx + 23, 16, "C35" if w == 2100 else "C50", 3.6, color)
        p.text(dx + 23, 23, "焊接骨架" if w == 2100 else "闭合箍", 2.9, GRAY)
        p.text(dx + 23, 30, "弯起分排" if w == 2100 else "主筋贯通", 2.9, GRAY)
    p.line(78, 1, 78, 45, HAIR, 0.2)
    p.finish()


def main():
    for f in (
        cover,
        overview,
        screening,
        envel,
        lateral_chart,
        residual,
        movement,
        thermal,
        holes,
        stm,
        rollover,
        lineforce,
        joint,
        limits,
        pour,
        carbonation,
        unit_clean,
    ):
        f()
    print("完成图件 F01—F17")


if __name__ == "__main__":
    main()
