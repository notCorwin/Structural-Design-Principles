"""M-01 及手绘辅助。横向从支座量，弯矩从零线量，钢筋纵坐标从梁顶量。
所有量距先以纸面毫米求得。仅在输出手绘表时取近似，不将近似值传回计算或制图。
"""

import json
from itertools import pairwise
from math import atan2, cos, degrees, floor, hypot, sin

import design as d
from project import MOMENT, MOMENT_SIZE, PLOT, ROOT, RULERS, STEPS
from sheet import BL, DK, MUT, ST, WHITE, K, Sheet, info

ORIGIN = 30
TOP = 30
ZERO = 120
SCALE = 25
UNIT_M = 20
SPAN = d.H / SCALE
QUARTER = SPAN / 2
PRIMARY = (*range(0, 391, 40), SPAN)
EXTRA = (*range(20, 391, 40), QUARTER)
# 不同形状、线宽与实虚均能在单色打印时辨认。
GUIDE = "#82939A"
LOWER = "#27655F"
HAIR = "#B0BEC5"
MIST = "#EAF2F5"
DASH = (3.1, 1.25)


def mm(x):
    return f"{x:.1f}".removesuffix(".0")


def cm(x):
    """纸面毫米转厘米，手绘定位读至 0.01 cm。"""
    return f"{x / 10:.2f}".rstrip("0").rstrip(".")


def grid_offset(distance):
    """返回就近的厘米线序号和余量（mm）。向右或向下为正。"""
    line = floor(distance / 10 + 0.5)
    return line, round(distance - line * 10, 1)


def nearest_line(distance, *, horizontal=False):
    line, delta = grid_offset(distance)
    if not delta:
        return str(line)
    arrows = "←→" if horizontal else "↑↓"
    return f"{line} {arrows[int(delta > 0)]} {mm(abs(delta))}"


def at(x, peak):
    return peak * d.factor(x * SCALE)


def X(u):
    return ORIGIN + u / SCALE


def Y(m):
    return ZERO + m / UNIT_M


def mark(s, kind, x, y, size=1, *, beam=False):
    """C 空心圆、B 实心方点、T 短竖线。三者用同一符号上下对位。"""
    if kind == "C":
        s.circle(x, y, 0.95 * size, 0.32, DK, WHITE)
    elif kind == "B":
        r = 0.76 * size
        s.rect(x - r, y - r, 2 * r, 2 * r, 0.16, DK, DK)
    elif kind == "T":
        # 上图相邻底筋最小中心距仅 1.07 mm。切点记号朝梁内，不跨入下一排。
        if beam:
            s.line(x, y - 1.65, x, y + 0.22, 0.35, LOWER)
        else:
            s.line(x, y - 1.1 * size, x, y + 1.1 * size, 0.44, LOWER)
    elif kind == "U":
        s.line(x - 1.0 * size, y, x + 1.0 * size, y, 0.19, K)
        s.line(x, y - 1.0 * size, x, y + 1.0 * size, 0.19, K)
    else:
        raise ValueError(kind)


def beam_picture(s, axial):
    bottom = TOP + d.h / SCALE
    centre = (TOP + bottom) / 2
    for u, name in ((0, "左支座中心"), (d.H / 2, "四分点"), (d.H, "跨中")):
        s.text(X(u), 20.5, name, 3.8, bold=True, bg=True)
        s.cl(X(u), TOP - 5.5, bottom + 3)
    s.text(316, 20.5, "弯起钢筋布置     1∶25     右半跨对称", 4.3, bold=True, bg=True)
    s.rect(X(-d.a), TOP, (d.H + d.a) / SCALE, d.h / SCALE, 0.3, K)
    s.line(X(-d.a), centre, X(d.H), centre, 0.18, MUT, (5, 1, 0.7, 1))
    s.pin(ORIGIN, bottom, 1.15)
    s.dy(TOP, bottom, 16, X(-d.a), "1500", 3.5)
    # 钢筋用实际弧线。细虚线通过上下理论折点，保留三角板的作图依据。
    for r in d.bends:
        yu, yb = TOP + r["yt"] / SCALE, TOP + r["y"] / SCALE
        if r["i"] != 3:
            s.line(X(r["U"] - r["cut"]), yu, X(r["U"]), yu, 0.17, MUT, (1.1, 0.75))
            s.line(
                X(r["U"]), yu, X(r["Ta"]), yu + (r["Ta"] - r["U"]) / SCALE, 0.17, MUT, (1.1, 0.75)
            )
        s.line(X(r["Tb"]), yb - (r["B"] - r["Tb"]) / SCALE, X(r["B"]), yb, 0.18, MUT, (1.1, 0.75))
        s.line(X(r["B"]), yb, X(r["T"]), yb, 0.18, MUT, (1.1, 0.75))
    for i in range(1, 8):
        axial(s, i, ORIGIN, TOP, SCALE, wt=0.35 if i != 7 else 0.28, col=DK if i != 7 else MUT)
    s.text(316, TOP + 13, f"N7    2Φ{d.d7}    架立筋", 3.8, col=K, bg=True)
    s.poly([(296, TOP + 13), (288, TOP + 13), (281, TOP + d.top / SCALE)], 0.2, K)
    s.text(316, TOP + 38, f"N1    2Φ{d.D[0]}       N2    2Φ{d.D[1]}     通长", 3.8, col=DK, bg=True)
    s.text(316, TOP + 45.5, "底筋自下而上为 N1～N6，弯起角 45°", 3.55, col=K, bg=True)
    for r in d.bends:
        i = r["i"]
        yu, yb = TOP + r["yt"] / SCALE, TOP + r["y"] / SCALE
        xu, xc, xb, xt = [X(r[k]) for k in "UCBT"]
        if i == 3:
            s.line(xu + 1, yu - 0.45, xu + 5, 25, 0.17, MUT)
            s.text(xu + 6, 25, "U3", 3.45, "l", K, True, bg=True)
        else:
            s.line(xu, 27, xu, yu - 0.9, 0.17, MUT)
            s.text(xu, 24.4, f"U{i}", 3.45, col=K, bold=True, bg=True)
        mark(s, "U", xu, yu)
        # 四排均水平书写，引线端点取同号 45° 直段，手绘时可沿同一条格线排字。
        s.line(xc - 10, centre - 10, xc + 9, centre - 10, 0.18, K)
        s.text(xc, centre - 14, f"N{i}   2Φ{r['d']}", 3.6, col=DK, bold=True, bg=True)
        mark(s, "C", xc, centre)
        s.text(xc - 2.4, centre + 4.5, f"C{i}", 3.5, "r", DK, True, bg=True)
        mark(s, "B", xb, yb, 0.68)
        mark(s, "T", xt, yb, beam=True)
        s.text(xb - 1.1, bottom + 3.6, f"B{i}", 3.45, "r", DK, True, bg=True)
        s.line(xt, bottom + 0.6, xt, bottom + 4.2, 0.21, LOWER)
        s.text(xt + 1.1, bottom + 3.6, f"T{i}", 3.45, "l", LOWER, True, bg=True)
    last = 0
    for u in [r["B"] for r in d.bends] + [d.H]:
        s.dx(X(last), X(u), 100, 95.5, "")
        s.text(X((last + u) / 2), 97.3, f"{u - last:.2f}", 3.5, col=DK, bg=True)
        last = u
    s.dx(ORIGIN, X(d.H), 110, 100, "")
    s.text(X(d.H / 2), 106.4, f"{d.H:g}", 3.6, col=DK, bg=True)


def lower_axes(s, levels, peak):
    x0, end = ORIGIN, X(d.H)
    s.text(x0, 115, f"正弯矩向下     每厘米 {10 * UNIT_M} kN·m", 3.6, "l", K, True, bg=True)
    s.text(end, 115, f"里程 u 自左支座向右     每厘米 {10 * SCALE} mm", 3.6, "r", K, True, bg=True)
    s.line(x0, ZERO, end + 6, ZERO, 0.35, DK)
    s.arrow(end + 6, ZERO, 0, 2.8, DK)
    s.line(x0, ZERO, x0, 309, 0.33, DK)
    s.arrow(x0, 309, 90, 2.8, DK)
    s.text(10.2, ZERO, "M / (kN·m)", 3.25, "l", K, True, bg=True)
    s.text(end + 9, ZERO + 5, "u / mm", 3.35, "l", K, bg=True)
    for x in PRIMARY:
        s.line(x0 + x, ZERO - 1.3, x0 + x, ZERO + 1.3, 0.28, DK)
        s.text(x0 + x - (4 if not x else 0), ZERO + 5, f"{x * SCALE:.0f}", 3.5, bg=True)
    for x in range(10, int(SPAN), 10):
        if x not in PRIMARY:
            size = 0.95 if x % 20 == 0 else 0.6
            s.line(x0 + x, ZERO - size, x0 + x, ZERO + size, 0.22, DK)
    s.line(x0 + QUARTER, ZERO - 2.6, x0 + QUARTER, ZERO + 8, 0.20, ST, (3, 0.9, 0.5, 0.9))
    s.text(x0 + QUARTER - 1.7, ZERO - 5, "L/4    4900", 3.5, "r", BL, True, bg=True)
    for m in range(200, 3800, 200):
        s.line(x0 - 1.1, Y(m), x0 + 1.1, Y(m), 0.26, DK)
        s.text(x0 - 3.3, Y(m), m, 3.35, "r", K, bg=True)
    for x in (QUARTER, SPAN):
        s.cl(x0 + x, ZERO + 8, Y(levels[-1]["Mu"]), 0.18, ST)
    for i, r in enumerate(levels):
        y = Y(r["Mu"])
        lo = X(d.bends[i]["T"]) if i < len(d.bends) else end
        s.line(lo, y, 431, y, 0.19, ST, (4.4, 1.5))
        s.text(435, y, f"{r['Mu']:.2f}", 4, "l", DK, True, bg=True)
        s.text(458, y, f"N1～N{r['k']}    {2 * r['k']} 根", 3.5, "l", DK, bg=True)
    # 需求与第五排抗力接近，通过折线引出需求值，保留两条真实标高。
    tag_y = Y(peak) - 5.5 if min(abs(Y(peak) - Y(t["Mu"])) for t in levels) < 6 else Y(peak)
    s.poly([(end, Y(peak)), (425, Y(peak)), (431, tag_y), (434, tag_y)], 0.35, BL)
    s.text(435, tag_y, f"{peak:.2f}    跨中弯矩", 3.62, "l", BL, True, bg=True)


def resistance(s, levels):
    # 从左向右。水平段末端 C 连下一档起点 B。T 只控制虚线阶梯。
    poly = [(ORIGIN, ZERO), (ORIGIN, Y(levels[0]["Mu"]))]
    for j, r in enumerate(d.bends):
        lo, hi = Y(levels[j]["Mu"]), Y(levels[j + 1]["Mu"])
        c, b, t = [X(r[k]) for k in "CBT"]
        poly.extend([(c, lo), (b, hi)])
        s.line(c, lo, t, lo, 0.36, LOWER, DASH)
        s.line(t, lo, t, hi, 0.36, LOWER, DASH)
        mark(s, "T", t, lo)
        s.text(t + 1.7, lo + 4.5, f"T{j + 3}", 3.45, "l", LOWER, True, bg=True)
    s.poly(poly + [(X(d.H), Y(levels[-1]["Mu"]))], 0.64, DK)
    for k, (x, y) in enumerate(poly[2:]):
        c = k % 2 == 0
        letter = "C" if c else "B"
        mark(s, letter, x, y)
        s.text(
            x - 1.8, y + (-4.5 if c else 4.5), letter + str(k // 2 + 3), 3.6, "r", DK, True, bg=True
        )
    x = X(3900)
    t = d.bends[-1]
    y = Y(
        levels[3]["Mu"] + (levels[4]["Mu"] - levels[3]["Mu"]) * (3900 - t["C"]) / (t["B"] - t["C"])
    )
    s.text(130, 290, "抵抗弯矩图", 4.5, col=DK, bold=True, bg=True)
    s.line(145, 290, x, y, 0.24, DK)
    s.arrow(x, y, degrees(atan2(y - 290, x - 145)), 3.1, DK)


def envelope(s, levels, peak):
    s.poly([(X(u), Y(peak * d.factor(u))) for u in range(0, int(d.H) + 1, 10)], 0.50, BL)
    for x in PRIMARY:
        s.circle(ORIGIN + x, Y(at(x, peak)), 0.70 if x != SPAN else 0.96, 0.12, BL, BL)
    for j, r in enumerate(levels):
        full = r["full"]
        if full is None:
            continue
        xx, yy = X(full), Y(r["Mu"])
        s.circle(xx, yy, 1.15, 0.32, BL, WHITE)
        s.text(xx + 2.4, yy - 5, f"{chr(97 + j)}    {full:.2f}", 3.6, "l", BL, True, bg=True)
    x, y = ORIGIN + QUARTER, Y(0.75 * peak)
    s.circle(x, y, 1.03, 0.34, BL, WHITE)
    # 四分点和 c 高差仅 5.16 mm，分置投影线两侧。
    s.text(x - 4, y - 14, f"L/4    {0.75 * peak:.2f}", 3.6, "r", BL, True, bg=True)
    s.line(x - 3, y - 12, x - 0.4, y - 1.3, 0.22, BL)
    x, y = X(7000), Y(d.factor(7000) * peak)
    s.text(330, 210, "设计弯矩包络图", 4.5, col=BL, bold=True, bg=True)
    s.text(330, 220, f"M(u) = {peak:.4f} [1 − (1 − u/9800)²]", 3.9, col=BL, bg=True)
    s.line(330, 224, x, y, 0.24, BL)
    s.arrow(x, y, degrees(atan2(y - 224, x - 330)), 3.1, BL)


def calibration(s):
    """横、纵各跨十个完整厘米格，沿刻线中心量取。"""
    s.text(430, 320, "10 cm", 3.6, col=K, bg=True)
    s.line(380, 330, 480, 330, 0.35, DK)
    s.text(485, 150, "10 cm", 3.6, col=K, angle=90, bg=True)
    s.line(490, 100, 490, 200, 0.35, DK)
    for i in range(11):
        length = 3 if i % 5 == 0 else 1.6
        s.line(380 + 10 * i, 330, 380 + 10 * i, 330 - length, 0.27, DK)
        s.line(490, 100 + 10 * i, 490 - length, 100 + 10 * i, 0.27, DK)


def key_and_notes(s):
    s.text(435, 20.5, "弯起点与投影", 4, "l", DK, True, bg=True)
    for i, (tag, title) in enumerate(
        [("U", "上折点"), ("C", "梁轴交点"), ("B", "理论下折点"), ("T", "下部水平切点")]
    ):
        y = 30 + i * 10
        mark(s, tag, 437, y)
        s.text(442, y, f"{tag}    {title}", 3.55, "l", DK, bg=True)
    for i, (lab, col, dash, width) in enumerate(
        [
            ("抵抗弯矩", DK, (), 0.64),
            ("弯矩包络", BL, (), 0.50),
            ("水平段抗力下界", LOWER, DASH, 0.36),
            ("抗力延长线", ST, (4.4, 1.5), 0.19),
        ]
    ):
        y = 70 + 10 * i
        s.line(435, y, 448, y, width, col, dash)
        if i == 1:
            s.circle(441.5, y, 0.7, 0.12, BL, BL)
        s.text(452, y, lab, 3.5, "l", K, bg=True)
    s.text(435, 115, "弯矩 / kN·m", 3.8, "l", DK, True, bg=True)
    s.text(435, 140, "a、b、c 旁为里程 u（mm）", 3.4, "l", K, bg=True)
    # 只保留图上解释所需的关系。各排的数字推导在计算书中列出。
    s.text(30, 320, "不需要点", 3.9, "l", DK, True, bg=True)
    s.text(55, 320, "N3 对应 a     N4 对应 b     N5 对应 c", 3.65, "l", K, bg=True)
    s.text(30, 330, "充分利用点", 3.9, "l", DK, True, bg=True)
    s.text(55, 330, "N3 对应 b     N4 对应 c", 3.65, "l", K, bg=True)
    s.text(180, 320, "实线由 C 斜连同号 B，排间水平连接。", 3.65, "l", DK, bg=True)
    s.text(180, 330, "虚线阶梯在 T 处换级，只计下部水平筋。", 3.65, "l", DK, bg=True)
    calibration(s)


def moment(dest, a, grid, axial):
    f, p = a["f"], a["p"]
    s = Sheet(
        dest / MOMENT, *MOMENT_SIZE, "M-01   弯起钢筋布置、弯矩包络图与抵抗弯矩图", actual_size=True
    )
    grid(s)
    s.text(14, 11, "弯矩包络图与抵抗弯矩图", 5.95, "l", DK, True, bg=True)
    s.text(100, 11.3, "钢筋混凝土简支 T 梁    左半跨", 4.02, "l", K, True, bg=True)
    s.text(
        207,
        11.3,
        f"第 2 组原题    {p['name']}    {p['grade']}    翼端 {p['edge']}",
        3.46,
        "l",
        K,
        bg=True,
    )
    s.text(328, 11.3, f"{info.name}     {info.student}     {info.className}", 3.36, "l", K, bg=True)
    s.text(487, 11.3, "M-01", 4.2, "r", DK, True, bg=True)
    # 先画辅助线，不以投影线遮挡数字。T 在上、下图用短记号对应。
    for j, r in enumerate(d.bends):
        for tag, top, level in (("C", TOP + 30, j), ("B", TOP + r["y"] / SCALE, j + 1)):
            x = X(r[tag])
            s.line(x, top, x, Y(f["sec"][level]["Mu"]), 0.16, GUIDE, (2.1, 1.34))
    beam_picture(s, axial)
    lower_axes(s, f["sec"], p["Md"])
    resistance(s, f["sec"])
    envelope(s, f["sec"], p["Md"])
    key_and_notes(s)
    s.finish()


def heading(s, y, index, title, note):
    s.text(12, y, index, 3.64, "l", LOWER, True)
    s.text(20.2, y, title, 4.25, "l", DK, True)
    s.text(198, y + 0.15, note, 3.07, "r", MUT, limit=130)


def table(s, x, y, widths, rows, highlight=(), ht=6.2):
    """将需要直接用尺量取的一对数值放在一起。单色下加粗，并加深表底线。"""
    w = sum(widths)
    s.rect(x, y, w, ht, 0, MIST, MIST)
    for j, row in enumerate(rows):
        left = x
        for i, (col, txt) in enumerate(zip(widths, row, strict=True)):
            if j and i in highlight:
                tone, bold, sz = BL, True, 3.48
            elif j:
                tone, bold, sz = K, False, 3.22
            else:
                tone, bold, sz = DK, True, 3.1
            s.text(left + col / 2, y + ht * (j + 0.5), txt, sz, "c", tone, bold, limit=col - 1.3)
            left += col
        thick = j == len(rows) - 1 or j == 0
        line_y = y + (j + 1) * ht
        s.line(x, line_y, x + w, line_y, 0.23 if thick else 0.125, ST if thick else HAIR)


def frame_example(s):
    x = 20
    s.line(x, 30, x, 53, 0.17, MUT, (1.8, 0.65))
    s.rect(x - 2, 32, 61, 12, 0.31, DK)
    s.line(x - 2, 38, x + 59, 38, 0.18, ST, (2, 0.8, 0.4, 0.8))
    s.pin(x, 44, 0.79)
    s.line(x, 50, x + 59, 50, 0.38, BL)
    s.line(x + 59, 30, x + 59, 51, 0.16, MUT, (1.8, 0.65))
    s.text(x + 1.6, 35, "支座", 2.9, "l", DK)
    s.text(x + 58, 35, "跨中", 2.9, "r", DK)
    s.text(x + 29.5, 46.9, f"{cm(SPAN)} cm", 3.08, col=BL, bold=True)
    for j, t in enumerate(["3   梁顶", "6   梁轴", "9   梁底", "12  零线"]):
        s.text(82, 32 + j * 6, t, 3.08, "l", BL, j == 3)
    for j, t in enumerate(
        [
            "从网格左边向右数 3 大格画支座线，梁端向左伸 0.72 cm。",
            "从支座向右量 19.6 cm 到四分点，39.2 cm 到跨中。",
            "每大格横向代表 250 mm，竖向代表弯矩 200 kN·m。",
            "x 从支座量。上图从梁顶下量，下图从零线下量。",
        ]
    ):
        s.text(105, 32 + j * 6, t, 3.27, "l", K, j == 3, limit=92.8)


def join_example(s, levels):
    # N3 第一档至第二档，示意图仍按主图的水平、竖向量距。
    b = d.bends[0]
    x, y = 17, 257.5
    c = x + b["C"] / SCALE
    bottom = x + b["B"] / SCALE
    t = x + b["T"] / SCALE
    h = y + (levels[1]["Mu"] - levels[0]["Mu"]) / UNIT_M
    s.line(c, y, t, y, 0.34, LOWER, DASH)
    s.line(t, y, t, h, 0.34, LOWER, DASH)
    s.poly([(x, y), (c, y), (bottom, h), (80, h)], 0.54, DK)
    mark(s, "C", c, y)
    mark(s, "B", bottom, h)
    mark(s, "T", t, y)
    s.text(c, y - 3.3, "C3", 3.14, col=DK, bold=True)
    s.text(t, y - 3.3, "T3", 3.14, col=LOWER, bold=True)
    s.text(bottom, h + 3.5, "B3", 3.14, col=DK, bold=True)
    s.text(x + 1, y + 4, "N1～N2", 3.02, "l", MUT)
    s.text(bottom - 3.8, h - 0.2, "N1～N3", 3.02, "r", MUT)
    for j, line in enumerate(
        [
            "从左支座零点竖直向下，先落在第一条抗力线上。",
            "实线画到 C，再斜连同号的 B。由 B 水平画至下一个 C。",
            "虚线从 C 水平画到同号的 T，再竖直向下，落在下一档。",
            "前三档延长至包络。交点按 x 定位，旁边标里程 u。",
            "末档画至跨中。补上钢筋编号、图名、比例、尺寸和单位。",
        ]
    ):
        s.text(86, 254.5 + 5.65 * j, line, 3.26, "l", K, j == 1, limit=112)


def locator(dest, a):
    peak = a["p"]["Md"]
    levels = a["f"]["sec"]
    s = Sheet(dest / PLOT, 210, 297, "M-01  米格图手绘定位表", actual_size=True)
    s.text(12, 12, "米格图手绘定位表", 6, "l", DK, True)
    s.text(198, 12.35, f"M-01    第 2 组    {info.name}    {info.student}", 3.4, "r", BL, True)
    s.line(12, 18, 198, 18, 0.39, BL)
    heading(s, 24.2, "01", "画基准线", "1 大格 = 1 cm。左图的 3、6、9、12 从网格上边数起。")
    frame_example(s)
    heading(
        s,
        59.5,
        "02",
        "画弯起钢筋",
        "表内单位为 cm。依次定 U、C、B，过 C 作 45° 斜线，在 T 处接水平段。",
    )
    rows = [["编号", "U 右移", "U 距顶", "C 右移", "B 右移", "T 右移", "B、T 距顶", "下弧半径"]]
    for b in d.bends:
        rows.append([b["id"], *[cm(b[t] / SCALE) for t in ("U", "yt", "C", "B", "T", "y", "R")]])
    table(s, 12, 64.4, [16, 22, 22, 23, 23, 23, 32, 25], rows, (3, 4, 5), ht=6.1)
    s.text(
        12,
        98.7,
        f"C 在梁轴上。N1、N2 距顶 {cm(d.Y[0] / SCALE)}、{cm(d.Y[1] / SCALE)} cm，同心端弯半径 {cm(d.r1 / SCALE)}、{cm(d.r2 / SCALE)} cm。N7 距顶 {cm(d.top / SCALE)} cm。",
        3.22,
        "l",
        K,
    )
    s.text(
        12,
        103.7,
        f"N3 上端在支座处横弯。N4～N6 上弧半径 {cm(d.bends[1]['R'] / SCALE)} cm，从 U 向左退 {cm(d.bends[1]['cut'] / SCALE)} cm 到切点，再向左画 {cm(d.bends[1]['tail'] / SCALE)} cm。",
        3.22,
        "l",
        K,
    )
    bounds = [0, *[b["B"] for b in d.bends], d.H]
    chain = "  +  ".join(f"{hi - lo:.2f}" for lo, hi in pairwise(bounds))
    s.text(
        12,
        108.7,
        f"梁下尺寸自支座起按 B 分段标注（mm）    {chain}  =  {d.H:.0f}。",
        3.19,
        "l",
        K,
        limit=186,
    )
    heading(
        s,
        114,
        "03",
        "画弯矩包络",
        "左表主点每隔 4 大格取一点，最后一段 3.2 格。右表供加密，跨中切线水平。",
    )
    for j, xs in enumerate((PRIMARY, sorted(EXTRA))):
        rows = [["x / cm", "h / cm", "就近厘米线", "u / mm", "M / (kN·m)"]]
        for x in xs:
            rows.append(
                [
                    cm(x),
                    f"{at(x, peak) / UNIT_M / 10:.3f}",
                    nearest_line(at(x, peak) / UNIT_M),
                    mm(x * SCALE),
                    f"{at(x, peak):.2f}",
                ]
            )
        table(s, 12 + 95 * j, 118.7, [13, 17, 23, 16, 22], rows, (0, 2), ht=5.67)
    s.text(
        12,
        191.4,
        "读法    3 ↑ 2.4 表示从零线向下数 3 大格，再向上退 2.4 mm。↓ 表示向下补量。成图标实际弯矩 M。",
        3.23,
        "l",
        K,
        limit=186,
    )
    heading(
        s,
        201,
        "04",
        "画抵抗弯矩",
        "横向 x = u / 250，竖向 h = M / 200，均为 cm。每往下一档多计一排。",
    )
    rows = [
        [
            "保留钢筋",
            "M / (kN·m)",
            "h / cm",
            "就近厘米线",
            "实线水平段",
            "起点 x",
            "终点 x",
            "交点 x",
            "u / mm",
        ]
    ]
    for i, r in enumerate(levels):
        x0 = d.bends[i - 1]["B"] / SCALE if i else 0
        x1 = d.bends[i]["C"] / SCALE if i < 4 else SPAN
        start = f"B{i + 2}" if i else "支座"
        end = f"C{i + 3}" if i < 4 else "跨中"
        cross = f"{chr(97 + i)}   {cm(r['full'] / SCALE)}" if r["full"] is not None else "—"
        rows.append(
            [
                f"N1～N{i + 2}",
                f"{r['Mu']:.2f}",
                f"{r['Mu'] / UNIT_M / 10:.3f}",
                nearest_line(r["Mu"] / UNIT_M),
                start + " → " + end,
                cm(x0),
                cm(x1),
                cross,
                f"{r['full']:.2f}" if r["full"] is not None else "—",
            ]
        )
    table(s, 12, 206, [20, 21, 17, 24, 26, 16, 16, 23, 23], rows, (2, 3), ht=6.35)
    join_example(s, levels)
    s.line(12, 284, 198, 284, 0.22, ST)
    s.text(
        12,
        289,
        f"自检（cm）    四分点 x = {cm(QUARTER)}，h ≈ {cm(0.75 * peak / UNIT_M)}。跨中 x = {cm(SPAN)}，h ≈ {cm(peak / UNIT_M)}。",
        3.12,
        "l",
        BL,
        True,
    )
    s.text(198, 289, "1∶25    正弯矩向下", 3.1, "r", MUT)
    s.finish()


def ruled_box(s, x1, y1, x2, y2):
    s.rect(x1, y1, x2 - x1, y2 - y1, 0.17, ST)


def tick(s, x, y, side, tag, *, adjust=0, colour=DK, deep=False):
    """第一段恒与纸边正交；紧邻的文字沿折线错开，刻口留在精确位置。"""
    reach = 4.35 if deep else 2.7
    s.line(x, y, x, y + side * 1.7, 0.25, colour)
    s.line(x, y + side * 1.7, x + adjust, y + side * reach, 0.17, colour)
    s.text(x + adjust, y + side * (reach + 2.4), tag, 3.03, col=colour, bold=True)


def x_scale(s, levels):
    left, top, bottom = 24, 28, 63
    ruled_box(s, 11, top, 276, bottom)
    # 上边只放 U 和水平延长线的交点，下边放向下投影的位置，避开 a 和 C5。
    for i, r in enumerate(d.bends):
        tick(s, left + r["U"] / SCALE, top, 1, f"U{i + 3}", colour=BL)
        for letter, nudge in (("C", 0), ("B", -1.8), ("T", 1.8)):
            tick(
                s,
                left + r[letter] / SCALE,
                bottom,
                -1,
                f"{letter}{i + 3}",
                adjust=nudge,
                colour=LOWER if letter == "T" else DK,
            )
        full = levels[i]["full"]
        if full is not None:
            tick(s, left + full / SCALE, top, 1, chr(97 + i), colour=LOWER)
    tick(s, left, bottom, -1, "0")
    tick(s, left + QUARTER, top, 1, "19.6   四分点", colour=BL)
    tick(s, left + QUARTER, bottom, -1, cm(QUARTER))
    s.text(18, 45.5, "横尺", 4.4, "l", DK, True)
    s.text(35, 45.5, "将 0 和 U3 对准左支座中心。上边取 U 和交点，下边取 C、B、T。", 3.35, "l", K)
    s.text(269, 45.5, "从四分点再向右量 19.6 cm 到跨中", 3.32, "r", BL, True)


def drop_scale(s, levels, peak):
    top, bottom = 69, 103
    left = 21
    ruled_box(s, 11, top, 207, bottom)
    tick(s, left, top, 1, "0")
    for i, r in enumerate(levels):
        tick(
            s,
            left + r["Mu"] / UNIT_M,
            top,
            1,
            f"{i + 2}排",
            colour=BL,
            adjust=3 if i == 3 else 1.6 if i == 2 else 0,
        )
    tick(s, left + 0.75 * peak / UNIT_M, top, 1, "L/4", colour=LOWER, adjust=-1.6)
    tick(s, left + peak / UNIT_M, top, 1, "跨中", colour=LOWER, adjust=-2.8)
    # 近跨中点的下量值差不到 1 mm。出头先垂直，再用扇形引线分开标数。
    for x, shift in zip(PRIMARY, [0, 0, 0, 0, 0, -1, -2, -2, -1.5, 3.5, 11.7], strict=True):
        tick(
            s,
            left + at(x, peak) / UNIT_M,
            bottom,
            -1,
            cm(x),
            adjust=shift,
            colour=BL,
            deep=x >= 280,
        )
    s.text(18, 85.6, "弯矩竖尺", 4.02, "l", DK, True)
    s.text(
        41,
        85.6,
        "顺时针转 90°，0 对准零线。转好后，右侧按排数取抗力，左侧按 x 取包络高度。",
        3.23,
        "l",
        K,
        limit=158,
    )
    s.text(201, 97.7, "x / cm", 3.1, "r", MUT)

    # 梁高尺另裁。两条相邻底筋的图上间距只有约 1.1～1.4 mm。
    start = 213.5
    ruled_box(s, 210, top, 276, bottom)
    tick(s, start, top, 1, "顶")
    tick(s, start + d.top / SCALE, top, 1, "N7", adjust=3, colour=BL, deep=True)
    tick(s, start + 30, top, 1, "梁轴")
    tick(s, start + 60, top, 1, "底")
    tick(s, start, bottom, -1, "0")
    for i in range(6):
        x = start + d.Y[i] / SCALE
        target = 271.1 - 6.9 * i
        s.line(x, bottom, x, bottom - 1.5, 0.24, BL)
        s.line(x, bottom - 1.5, target, bottom - 9.8, 0.17, BL)
        s.text(target, bottom - 12.0, f"N{i + 1}", 2.9, col=BL, bold=True)
    s.text(215, 83.9, "梁高竖尺", 3.64, "l", DK, True)
    s.text(271, 83.9, "转竖后 0 对梁顶", 3.1, "r", K)


def curve_map(x0, x1, y0, peak):
    """仅施加平移和旋转，使弦水平。保留正交毫米尺寸，不能单独压缩纵坐标。"""
    h0 = at(x0, peak) / UNIT_M
    rise = at(x1, peak) / UNIT_M - h0
    angle = atan2(rise, x1 - x0)
    c, r = cos(angle), sin(angle)
    origin = 143.5 - ((x1 - x0) * c + rise * r) / 2

    def map_point(x):
        dx, dy = x - x0, at(x, peak) / UNIT_M - h0
        return origin + dx * c + dy * r, y0 - dx * r + dy * c

    return map_point


def pattern(s, peak, start, end, y, labels, title, note):
    """可裁的抛物线靠尺。每 0.25 mm 取一点；工作边外各接约 4 mm 的切向引出线。"""
    transform = curve_map(start, end, y, peak)
    samples = [transform(i / 4) for i in range(start * 4, end * 4 + 1)]
    first, last = samples[0], samples[-1]
    cut = y + 35
    for idx, sign in [(0, 1), (-1, -1)]:
        x0, y0 = samples[idx]
        x1, y1 = samples[idx + sign]
        xe, ye = x0 - 16 * (x1 - x0), y0 - 16 * (y1 - y0)
        s.line(x0, y0, xe, ye, 0.19, DK)
        s.line(xe, ye, xe, cut, 0.16, ST)
        if idx == 0:
            left = xe
        else:
            right = xe
    s.line(left, cut, right, cut, 0.16, ST)
    s.poly(samples, 0.23, DK)
    for x in labels:
        px, py = transform(x)
        colour = LOWER if x in (180, 196, 220) else BL
        tick(s, px, py, 1, cm(x), colour=colour, deep=x == QUARTER)
    s.text((first[0] + last[0]) / 2, y + 22.2, title, 4.22, col=DK, bold=True)
    s.text((first[0] + last[0]) / 2, y + 29.5, note, 3.32, col=K)


def rulers(dest, a):
    peak = a["p"]["Md"]
    s = Sheet(dest / RULERS, 297, 210, "M-01  纸尺与曲线板   1∶1", actual_size=True)
    s.text(11, 11.4, "米格图纸尺与曲线板", 5.68, "l", DK, True)
    s.text(72, 11.9, "M-01    纸面 1∶1    " + info.name, 3.38, "l", BL, True)
    s.text(173, 11.4, "横向 10 cm", 3.16, "r", K)
    s.line(178, 12, 278, 12, 0.25, DK)
    for i in range(11):
        x = 178 + i * 10
        s.line(x, 12, x, 12 - (2.9 if i % 5 == 0 else 1.5), 0.26, DK)
    s.line(285, 49, 285, 149, 0.25, DK)
    for i in range(11):
        y = 49 + i * 10
        s.line(285, y, 285 - (2.9 if i % 5 == 0 else 1.5), y, 0.26, DK)
    s.text(279.7, 99, "纵向 10 cm", 3.03, col=K, angle=90)
    s.text(
        11,
        20.8,
        "A4 横向，按实际大小 100% 打印。横、纵校尺都应长 10 cm。沿外轮廓线中心裁下五件，保留字和刻线。每大格为 1 cm。",
        3.54,
        "l",
        K,
        limit=268,
    )
    x_scale(s, a["f"]["sec"])
    drop_scale(s, a["f"]["sec"], peak)
    pattern(
        s,
        peak,
        0,
        220,
        110,
        [0, 40, 80, 120, 160, 180, 196, 220],
        "包络曲线板    前段    0 至 22 cm",
        "先落点，再旋转纸尺。将 0、8、19.6 对准相应的包络点，沿弧边画至 19.6。",
    )
    pattern(
        s,
        peak,
        180,
        392,
        152,
        [180, 196, 220, 240, 280, 320, 360, 392],
        "包络曲线板    后段    18 至 39.2 cm",
        "对准 19.6、28、39.2。用 18 和 22 核对接缝，从 19.6 平顺接至跨中。",
    )
    s.text(
        11,
        197.6,
        "曲线板标水平距离 x（cm）。两段在 18～22 cm 重合。四分点在第 20 条厘米线左侧 4 mm，跨中在第 39 条厘米线右侧 2 mm。",
        3.46,
        "l",
        K,
        limit=273,
    )
    s.finish()


class BarPaths:
    """共用正式图轴线。将有向凸度转换为 SVG 的圆弧参数，坐标系向下。"""

    def __init__(self):
        self.paths = []

    def curve(self, points, wt, col, ly):
        parts = [f"M{points[0][0]:.6f} {points[0][1]:.6f}"]
        for (x, y, b), (u, v, _) in pairwise(points):
            if b:
                r = hypot(u - x, v - y) * (1 + b**2) / (4 * abs(b))
                parts.append(f"A{r:.6f} {r:.6f} 0 0 {int(b < 0)} {u:.6f} {v:.6f}")
            else:
                parts.append(f"L{u:.6f} {v:.6f}")
        self.paths.append(" ".join(parts))


def steps(dest, a, axial):
    peak = a["p"]["Md"]
    bars = BarPaths()
    for i in range(1, 8):
        axial(bars, i, 0, TOP - ZERO, SCALE)
    points = []
    for x in sorted(PRIMARY + EXTRA):
        h = at(x, peak) / UNIT_M
        line, offset = grid_offset(h)
        points.append({"x": x, "h": h, "line": line, "offset": offset, "main": x in PRIMARY})
    data = {
        "peak": peak,
        "bars": bars.paths,
        "bends": [{k: v[k] / SCALE for k in ("U", "C", "B", "T", "yt", "y")} for v in d.bends],
        "levels": [
            {
                "mu": r["Mu"],
                "h": r["Mu"] / UNIT_M,
                "cross": r["full"] / SCALE if r["full"] is not None else None,
            }
            for r in a["f"]["sec"]
        ],
        "points": points,
    }
    template = (ROOT / "分步画法.html.in").read_text(encoding="utf-8")
    d.require(template.count("__M01_DATA__") == 1, "分步画法缺少数据位置")
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (dest / STEPS).write_text(template.replace("__M01_DATA__", payload), encoding="utf-8")
