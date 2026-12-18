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
GUIDE = "#778994"
LOWER = "#27655F"
HAIR = "#B0BEC5"
MIST = "#EAF2F5"
DASH = (3.1, 1.25)


def mm(x):
    return f"{x:.1f}".removesuffix(".0")


def half(x):
    """仅供米格纸读数，按最近半格取值。"""
    return mm(floor(x * 2 + 0.5) / 2)


def at(x, peak):
    return peak * d.factor(x * SCALE)


def practical(x, peak):
    return half(at(x, peak) / UNIT_M)


def X(u):
    return ORIGIN + u / SCALE


def Y(m):
    return ZERO + m / UNIT_M


def mark(s, kind, x, y, size=1):
    """C 空心圆、B 实心方点、T 短竖线。三者用同一符号上下对位。"""
    if kind == "C":
        s.circle(x, y, 0.95 * size, 0.32, DK, WHITE)
    elif kind == "B":
        r = 0.76 * size
        s.rect(x - r, y - r, 2 * r, 2 * r, 0.16, DK, DK)
    elif kind == "T":
        s.line(x, y - 1.1 * size, x, y + 1.1 * size, 0.44, LOWER)
    elif kind == "U":
        s.line(x - 1.0 * size, y, x + 1.0 * size, y, 0.19, K)
        s.line(x, y - 1.0 * size, x, y + 1.0 * size, 0.19, K)
    else:
        raise ValueError(kind)


def beam_picture(s, axial):
    bottom = TOP + d.h / SCALE
    centre = (TOP + bottom) / 2
    s.text(ORIGIN, 20.1, "左支座中心", 3.65, bold=True, bg=True)
    s.text(X(d.H), 20.1, "跨中", 3.65, bold=True, bg=True)
    s.text(260, 21, "弯起钢筋布置     1∶25     右半跨对称", 4.2, bold=True, bg=True)
    s.rect(X(-d.a), TOP, (d.H + d.a) / SCALE, d.h / SCALE, 0.3, K)
    s.line(X(-d.a), centre, X(d.H), centre, 0.18, MUT, (5, 1, 0.7, 1))
    for u in [0, d.H]:
        s.cl(X(u), TOP - 5.5, bottom + 3)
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
        axial(s, i, ORIGIN, TOP, SCALE, wt=0.50 if i != 7 else 0.34, col=DK if i != 7 else ST)
    s.text(313, TOP + 10.8, f"N7    2Φ{d.d7}    架立筋", 3.55, col=K, bg=True)
    s.line(295, TOP + 10.8, 287, TOP + 10.8, 0.2, K)
    s.line(287, TOP + 10.8, 281, TOP + d.top / SCALE, 0.2, K)
    s.text(
        315, TOP + 39.5, f"N1    2Φ{d.D[0]}       N2    2Φ{d.D[1]}     通长", 3.65, col=DK, bg=True
    )
    s.text(315, TOP + 46.5, "两片焊接骨架，底筋自下而上编号", 3.32, col=MUT, bg=True)
    for r in d.bends:
        i = r["i"]
        yu, yb = TOP + r["yt"] / SCALE, TOP + r["y"] / SCALE
        xu, xc, xb, xt = [X(r[k]) for k in "UCBT"]
        if i == 3:
            s.line(xu + 1, yu - 0.45, xu + 5, 25, 0.17, MUT)
            s.text(xu + 6, 25, "U3", 3.05, "l", K, True, bg=True)
        else:
            s.line(xu, 27, xu, yu - 0.9, 0.17, MUT)
            s.text(xu, 24.4, f"U{i}", 3.05, col=K, bold=True, bg=True)
        mark(s, "U", xu, yu)
        s.text(xu + 17.2, yu + 12, f"N{i}   2Φ{r['d']}", 3.3, col=DK, bold=True, angle=-45, bg=True)
        mark(s, "C", xc, centre)
        s.text(xc - 2.4, centre + 4.0, f"C{i}", 3.18, "r", DK, True, bg=True)
        mark(s, "B", xb, yb, 0.86)
        mark(s, "T", xt, yb, 0.93)
        s.text(xb - 0.94, bottom + 3.5, f"B{i}", 3.05, "r", DK, True, bg=True)
        s.text(xt + 0.94, bottom + 3.5, f"T{i}", 3.05, "l", LOWER, True, bg=True)
    last = 0
    for u in [r["B"] for r in d.bends] + [d.H]:
        s.dx(X(last), X(u), 100, 95, f"{u - last:.2f}", 3.15)
        last = u
    s.dx(ORIGIN, X(d.H), 107, 100, "9800", 3.48)


def lower_axes(s, levels, peak):
    x0, end = ORIGIN, X(d.H)
    s.text(x0, 113.6, "正弯矩向下     1 mm = 20 kN·m", 3.52, "l", K, True, bg=True)
    s.text(end, 113.6, "水平 1∶25     u 从左支座中心量起", 3.45, "r", K, True, bg=True)
    s.line(x0, ZERO, end + 6, ZERO, 0.35, DK)
    s.arrow(end + 6, ZERO, 0, 2.8, DK)
    s.line(x0, ZERO, x0, 309, 0.33, DK)
    s.arrow(x0, 309, 90, 2.8, DK)
    s.text(10.2, ZERO, "M / (kN·m)", 3.25, "l", K, True, bg=True)
    s.text(end + 5, ZERO + 5, "u / mm", 3.13, "l", K, bg=True)
    for x in PRIMARY:
        s.line(x0 + x, ZERO - 1.3, x0 + x, ZERO + 1.3, 0.28, DK)
        s.text(x0 + x - (4 if not x else 0), ZERO + 5, f"{x * SCALE:.0f}", 3.2, bg=True)
    for x in EXTRA[:-1]:
        s.line(x0 + x, ZERO - 0.86, x0 + x, ZERO + 0.86, 0.21, DK)
    s.line(x0 + QUARTER, ZERO - 2.6, x0 + QUARTER, ZERO + 8, 0.20, ST, (3, 0.9, 0.5, 0.9))
    s.text(x0 + QUARTER - 1.7, ZERO - 4.6, "L/4    4900", 3.22, "r", BL, True, bg=True)
    for m in range(200, 3800, 200):
        s.line(x0 - 1.1, Y(m), x0 + 1.1, Y(m), 0.26, DK)
        s.text(x0 - 3.3, Y(m), m, 3.12, "r", K, bg=True)
    for x in (QUARTER, SPAN):
        s.cl(x0 + x, ZERO + 8, Y(levels[-1]["Mu"]), 0.18, ST)
    for i, r in enumerate(levels):
        y = Y(r["Mu"])
        lo = X(d.bends[i]["T"]) if i < len(d.bends) else end
        s.line(lo, y, 431, y, 0.19, ST, (4.4, 1.5))
        s.text(435, y, f"{r['Mu']:.2f}", 3.72, "l", DK, True, bg=True)
        s.text(458, y, f"N1～N{r['k']}    {2 * r['k']} 根", 3.32, "l", DK, bg=True)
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
        s.text(t + 1.7, lo + 3.7, f"T{j + 3}", 3.05, "l", LOWER, True, bg=True)
    s.poly(poly + [(X(d.H), Y(levels[-1]["Mu"]))], 0.64, DK)
    for k, (x, y) in enumerate(poly[2:]):
        c = k % 2 == 0
        letter = "C" if c else "B"
        mark(s, letter, x, y)
        s.text(
            x - 1.8, y + (-3.9 if c else 3.9), letter + str(k // 2 + 3), 3.3, "r", DK, True, bg=True
        )
    x = X(3900)
    t = d.bends[-1]
    y = Y(
        levels[3]["Mu"] + (levels[4]["Mu"] - levels[3]["Mu"]) * (3900 - t["C"]) / (t["B"] - t["C"])
    )
    s.text(105, 286, "抵抗弯矩图", 4.35, col=DK, bold=True, bg=True)
    s.line(119, 286, x, y, 0.24, DK)
    s.arrow(x, y, degrees(atan2(y - 286, x - 119)), 3.1, DK)


def envelope(s, levels, peak):
    s.poly([(X(u), Y(peak * d.factor(u))) for u in range(0, int(d.H) + 1, 10)], 0.64, BL)
    for x in PRIMARY:
        s.circle(ORIGIN + x, Y(at(x, peak)), 0.70 if x != SPAN else 0.96, 0.12, BL, BL)
    for j, r in enumerate(levels):
        full = r["full"]
        if full is None:
            continue
        xx, yy = X(full), Y(r["Mu"])
        s.circle(xx, yy, 1.15, 0.32, BL, WHITE)
        s.text(xx + 2.4, yy - 4.3, f"{chr(97 + j)}    {full:.2f}", 3.47, "l", BL, True, bg=True)
    x, y = ORIGIN + QUARTER, Y(0.75 * peak)
    s.circle(x, y, 1.03, 0.34, BL, WHITE)
    s.text(x + 3.2, y - 4.2, f"L/4    {0.75 * peak:.2f}", 3.55, "l", BL, True, bg=True)
    x, y = X(7450), Y(d.factor(7450) * peak)
    s.text(307, 166, "设计弯矩包络图", 4.4, col=BL, bold=True, bg=True)
    s.text(307, 175, f"M(u) = {peak:.4f} [1 − (1 − u/9800)²]", 3.86, col=BL, bg=True)
    s.line(307, 179, x, y, 0.24, BL)
    s.arrow(x, y, degrees(atan2(y - 179, x - 307)), 3.1, BL)


def key_and_notes(s):
    s.text(435, 25, "弯起点与投影", 3.95, "l", DK, True, bg=True)
    for i, (tag, title) in enumerate(
        [("U", "上折点"), ("C", "梁轴交点"), ("B", "理论下折点"), ("T", "下部水平切点")]
    ):
        y = 35 + i * 8
        mark(s, tag, 437, y)
        s.text(442, y, f"{tag}    {title}", 3.3, "l", DK, bg=True)
    for i, (lab, col, dash, width) in enumerate(
        [
            ("抵抗弯矩", DK, (), 0.64),
            ("弯矩包络", BL, (), 0.64),
            ("水平段抗力下界", LOWER, DASH, 0.36),
        ]
    ):
        y = 75 + 8 * i
        s.line(435, y, 448, y, width, col, dash)
        if i == 1:
            s.circle(441.5, y, 0.7, 0.12, BL, BL)
        s.text(452, y, lab, 3.18, "l", K, bg=True)
    s.text(435, 113.6, "弯矩 / kN·m", 3.65, "l", DK, True, bg=True)
    s.text(435, 133, "水平细虚线为抗力延长线", 3.05, "l", MUT, bg=True)
    s.text(435, 141, "交点旁标注里程 u（mm）", 3.05, "l", MUT, bg=True)
    # 只保留图上解释所需的关系。各排的数字推导在计算书中列出。
    s.text(30, 318, "不需要点", 3.9, "l", DK, True, bg=True)
    s.text(53, 318, "N3 对应 a     N4 对应 b     N5 对应 c", 3.65, "l", K, bg=True)
    s.text(30, 328, "充分利用点", 3.9, "l", DK, True, bg=True)
    s.text(53, 328, "N3 对应 b     N4 对应 c", 3.65, "l", K, bg=True)
    s.text(180, 318, "每排由 C 斜连至 B，排间用水平实线相接。", 3.6, "l", DK, bg=True)
    s.text(180, 328, "虚线阶梯仅计已进入下部水平段的主筋，在 T 处换级。", 3.6, "l", DK, bg=True)
    s.text(438, 318, "校尺    100 mm", 3.42, col=K, bg=True)
    s.line(388, 328, 488, 328, 0.36, DK)
    for i in range(11):
        s.line(388 + 10 * i, 328, 388 + 10 * i, 328 - (3 if i % 5 == 0 else 1.55), 0.27, DK)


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
    s.text(x + 29.5, 46.9, "392", 3.08, col=BL, bold=True)
    for j, t in enumerate(["30   梁顶", "60   梁轴", "90   梁底", "120  零线"]):
        s.text(82, 32 + j * 6, t, 3.08, "l", BL, j == 3)
    for j, t in enumerate(
        [
            "横放四开米格纸，支座中心线距网格左边 30。",
            "梁端向左伸 7.2。向右量 196 到四分点，392 到跨中。",
            "上图的深度从梁顶量，下图的弯矩从零线向下量。",
            "上下图的 x 都从支座量起。每次回到同一条基线。",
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
            "将前三档向右轻轻延长。交点按 x 定位，旁边标里程 u。",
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
    heading(s, 24.2, "01", "画基准线", "左图数字从网格上边量起。纸面量距用 mm，1 小格为 1 mm。")
    frame_example(s)
    heading(
        s,
        59.5,
        "02",
        "画弯起钢筋",
        "过 C 向右下作 45° 斜线，反向延长至 U。B 为下折点，T 为下弧切点。",
    )
    rows = [["编号", "U 右移", "U 距顶", "C 右移", "B 右移", "T 右移", "B、T 距顶", "下弧半径"]]
    for b in d.bends:
        rows.append([b["id"], *[mm(b[t] / SCALE) for t in ("U", "yt", "C", "B", "T", "y", "R")]])
    table(s, 12, 64.4, [16, 22, 22, 23, 23, 23, 32, 25], rows, (3, 4, 5), ht=6.1)
    s.text(
        12,
        98.7,
        f"C 在梁轴上，距梁顶 30。N1、N2 距顶 {mm(d.Y[0] / SCALE)}、{mm(d.Y[1] / SCALE)}，端弯半径 {mm(d.r1 / SCALE)}、{mm(d.r2 / SCALE)}。N7 距顶 {mm(d.top / SCALE)}。",
        3.22,
        "l",
        K,
    )
    s.text(
        12,
        103.7,
        f"N3 上端在支座处横弯。N4～N6 的上弧半径均为 {mm(d.bends[1]['R'] / SCALE)}，从 U 向左退 {mm(d.bends[1]['cut'] / SCALE)} 到切点，再向左画 {mm(d.bends[1]['tail'] / SCALE)}。",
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
        "先取左表 11 点，右表供加密和校对。连成光滑曲线，至跨中切线水平。",
    )
    for j, xs in enumerate((PRIMARY, sorted(EXTRA))):
        rows = [["右移 x", "下量 h", "估读 h", "里程 u", "弯矩 M"]]
        for x in xs:
            rows.append(
                [
                    mm(x),
                    f"{at(x, peak) / UNIT_M:.2f}",
                    practical(x, peak),
                    mm(x * SCALE),
                    f"{at(x, peak):.2f}",
                ]
            )
        table(s, 12 + 95 * j, 118.7, [15, 18, 17, 17, 24], rows, (0, 1), ht=5.67)
    s.text(
        12,
        191.4,
        "x = u/25，h = M/20。估读值按半格取近似，跨中附近按下量 h 连顺。图上标注实际弯矩 M（kN·m）。",
        3.23,
        "l",
        K,
        limit=186,
    )
    heading(
        s, 201, "04", "画抵抗弯矩", "第 1 档保留 N1、N2。每往下一档多计一排。只在 T 处让虚线换级。"
    )
    rows = [
        [
            "保留钢筋",
            "抗力 M",
            "下量 h",
            "估读 h",
            "实线水平段",
            "起点 x",
            "终点 x",
            "交点 x",
            "标注 u",
        ]
    ]
    for i, r in enumerate(levels):
        x0 = d.bends[i - 1]["B"] / SCALE if i else 0
        x1 = d.bends[i]["C"] / SCALE if i < 4 else SPAN
        start = f"B{i + 2}" if i else "支座"
        end = f"C{i + 3}" if i < 4 else "跨中"
        cross = f"{chr(97 + i)}   {mm(r['full'] / SCALE)}" if r["full"] is not None else "—"
        rows.append(
            [
                f"N1～N{i + 2}",
                f"{r['Mu']:.2f}",
                f"{r['Mu'] / UNIT_M:.2f}",
                half(r["Mu"] / UNIT_M),
                start + " → " + end,
                mm(x0),
                mm(x1),
                cross,
                f"{r['full']:.2f}" if r["full"] is not None else "—",
            ]
        )
    table(s, 12, 206, [21, 21, 18, 17, 28, 17, 17, 23, 24], rows, (2,), ht=6.35)
    join_example(s, levels)
    s.line(12, 284, 198, 284, 0.22, ST)
    s.text(
        12,
        289,
        f"自检    四分点 x = 196，h ≈ {0.75 * peak / UNIT_M:.2f}。跨中 x = 392，h ≈ {peak / UNIT_M:.2f}。",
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
    tick(s, left + QUARTER, top, 1, "196   四分点", colour=BL)
    tick(s, left + QUARTER, bottom, -1, "196")
    s.text(18, 45.5, "横尺", 4.4, "l", DK, True)
    s.text(35, 45.5, "将 0 和 U3 对准左支座中心。上边取 U 和交点，下边取 C、B、T。", 3.35, "l", K)
    s.text(269, 45.5, "从 196 再向右量 196 到跨中", 3.32, "r", BL, True)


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
            mm(x),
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
    s.text(201, 97.7, "x / mm", 3.1, "r", MUT)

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
        tick(s, px, py, 1, str(x), colour=colour, deep=x == 196)
    s.text((first[0] + last[0]) / 2, y + 22.2, title, 4.22, col=DK, bold=True)
    s.text((first[0] + last[0]) / 2, y + 29.5, note, 3.32, col=K)


def rulers(dest, a):
    peak = a["p"]["Md"]
    s = Sheet(dest / RULERS, 297, 210, "M-01  纸尺与曲线板   1∶1", actual_size=True)
    s.text(11, 11.4, "米格图纸尺与曲线板", 5.68, "l", DK, True)
    s.text(72, 11.9, "M-01    纸面 1∶1    " + info.name, 3.38, "l", BL, True)
    s.text(173, 11.4, "横向 100 mm", 3.16, "r", K)
    s.line(178, 12, 278, 12, 0.25, DK)
    for i in range(11):
        x = 178 + i * 10
        s.line(x, 12, x, 12 - (2.9 if i % 5 == 0 else 1.5), 0.26, DK)
    s.line(285, 49, 285, 149, 0.25, DK)
    for i in range(11):
        y = 49 + i * 10
        s.line(285, y, 285 - (2.9 if i % 5 == 0 else 1.5), y, 0.26, DK)
    s.text(279.7, 99, "纵向 100 mm", 3.03, col=K, angle=90)
    s.text(
        11,
        20.8,
        "A4 横向，按实际大小 100% 打印。裁前用直尺量横、纵校尺，两边都应是 100 mm。沿外轮廓的线心裁下五件，保留字和刻线。",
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
        "包络曲线板    前段    0 至 220",
        "先落点，再旋转纸尺。将 0、80、196 对准相应的包络点，沿弧边画至 196。",
    )
    pattern(
        s,
        peak,
        180,
        392,
        152,
        [180, 196, 220, 240, 280, 320, 360, 392],
        "包络曲线板    后段    180 至 392",
        "对准 196、280、392。用 180 和 220 核对接缝，从 196 平顺接至跨中。",
    )
    s.text(
        11,
        197.6,
        "曲线板上的数字是距支座的水平距离 x（mm）。两段在 x = 180～220 重合，196 是四分点。标记朝纸尺内侧，铅笔沿外缘轻画。",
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
        "points": [
            {"x": x, "h": at(x, peak) / UNIT_M, "main": x in PRIMARY}
            for x in sorted(PRIMARY + EXTRA)
        ],
    }
    template = (ROOT / "分步画法.html.in").read_text(encoding="utf-8")
    d.require(template.count("__M01_DATA__") == 1, "分步画法缺少数据位置")
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (dest / STEPS).write_text(template.replace("__M01_DATA__", payload), encoding="utf-8")
