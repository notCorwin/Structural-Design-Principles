"""四开厘米定位底稿。只给出作图点、圆心和辅助线，留给手绘者连线。"""

import pymupdf
from reportlab.lib.units import mm

import design as d
from handplot import (
    EXTRA,
    GUIDE,
    LOWER,
    ORIGIN,
    PRIMARY,
    QUARTER,
    SCALE,
    SPAN,
    TOP,
    UNIT_M,
    ZERO,
    X,
    Y,
    at,
    calibration,
    cm,
    mark,
    nearest_line,
)
from project import DOTS, MOMENT_SIZE, TILES
from sheet import BL, DK, MUT, WHITE, K, Sheet

AXIS = TOP + d.h / (2 * SCALE)
BOTTOM = TOP + d.h / SCALE
END = X(d.H)
FAINT = (1.2, 1.8)


def baselines(s):
    s.text(13, 11, "M-01    手绘定位底稿", 5.8, "l", DK, True, bg=True)
    s.text(
        90,
        11,
        "每大格 1 cm    从左边数 3 格定支座，从上边数 3、6、9、12 格定横线",
        3.7,
        "l",
        K,
        bg=True,
    )
    s.text(270, 11, "纸面距离用 cm，成图标注用实际里程和弯矩", 3.7, "l", K, bg=True)
    s.text(480, 11, "4 开    50 × 35 cm    100%", 3.8, "r", DK, True, bg=True)
    for y, name in ((TOP, "梁顶"), (AXIS, "梁轴"), (BOTTOM, "梁底"), (ZERO, "零线")):
        s.text(17.5, y, f"{cm(y)}  {name}", 3.35, "r", DK, True, bg=True)
        s.line(ORIGIN if y == ZERO else X(-d.a), y, END, y, 0.25, MUT, (5, 1))
    s.line(X(-d.a), TOP, X(-d.a), BOTTOM, 0.24, MUT, (5, 1))
    for x, label in [(0, "支座"), (QUARTER, "四分点"), (SPAN, "跨中")]:
        s.cl(ORIGIN + x, 24, 300, 0.22, MUT)
        tx = ORIGIN + x - (5 if x == QUARTER else 0)
        s.text(tx, 20, f"{label}   {cm(x)}", 3.8, col=DK, bold=True, bg=True)
    for x in range(0, int(SPAN), 10):
        size = 1.4 if x in PRIMARY else 0.85
        s.line(ORIGIN + x, ZERO - size, ORIGIN + x, ZERO + size, 0.25, K)
        if x % 20 == 0:
            s.text(ORIGIN + x, ZERO - 5, cm(x), 3.5, col=DK, bold=x in PRIMARY, bg=True)
    s.text(END, ZERO - 5, cm(SPAN), 3.5, col=DK, bold=True, bg=True)
    s.text(433, ZERO - 5, "从支座右量 x / cm", 3.6, "l", DK, True, bg=True)
    s.text(ORIGIN - 4, ZERO + 5, "h / cm", 3.35, "r", DK, True, bg=True)
    for n in range(1, 19):
        y = ZERO + 10 * n
        s.line(ORIGIN - 1, y, ORIGIN + 1, y, 0.25, K)
        s.text(ORIGIN - 4, y, n, 3.5, "r", DK, True, bg=True)


def centre(s, x, y):
    s.line(x - 1.25, y, x + 1.25, y, 0.23, LOWER)
    s.line(x, y - 1.25, x, y + 1.25, 0.23, LOWER)
    s.circle(x, y, 0.85, 0.16, LOWER)


def pinpoint(s, x, y):
    s.circle(x, y, 0.32, 0, K, K)


def beam_points(s):
    # 两端弯共圆心，右端短线取实际钢筋中心高度。各圆弧不经过理论折点。
    centre(s, X(d.xc), TOP + d.yc / SCALE)
    for radius in (d.r1, d.r2):
        pinpoint(s, X(d.xc - radius), TOP + d.endtop / SCALE)
        pinpoint(s, X(d.xc - radius), TOP + d.yc / SCALE)
        pinpoint(s, X(d.xc), TOP + (d.yc + radius) / SCALE)
    pinpoint(s, X(29 - d.a), TOP + d.top / SCALE)
    for depth in [d.top, *d.Y]:
        y = TOP + depth / SCALE
        s.line(END - 3, y, END, y, 0.25, DK)
    for r in d.bends:
        i = r["i"]
        u, c, b, t = (X(r[k]) for k in "UCBT")
        top, bottom = (TOP + r[k] / SCALE for k in ("yt", "y"))
        radius = r["R"] / SCALE
        if i != 3:
            start = X(r["U"] - r["cut"])
            centre(s, start, top + radius)
            pinpoint(s, X(r["anchor"]), top)
            pinpoint(s, start, top)
            pinpoint(s, X(r["Ta"]), top + (r["Ta"] - r["U"]) / SCALE)
        centre(s, t, bottom - radius)
        pinpoint(s, X(r["Tb"]), bottom - (r["B"] - r["Tb"]) / SCALE)
        mark(s, "U", u, top)
        mark(s, "C", c, AXIS)
        mark(s, "B", b, bottom, 0.64)
        mark(s, "T", t, bottom, beam=True)
        s.text(u + (5 if i == 3 else 0), 26, f"U{i}", 3.4, col=K, bold=True, bg=True)
        cue = nearest_line(c - ORIGIN, horizontal=True)
        s.text(c - 2, AXIS + 4.5, f"C{i}    {cue}", 3.5, "r", DK, True, bg=True)
        s.text(b - 1, BOTTOM + 4, f"B{i}", 3.4, "r", DK, True, bg=True)
        s.text(t + 1, BOTTOM + 4, f"T{i}", 3.4, "l", LOWER, True, bg=True)

    # 位置表避开所有实画钢筋，便于直接对照厘米线。
    columns = (275, 295, 315, 335, 355, 375, 400)
    s.text(335, 20, "U、C、B、T 从支座向右量（cm）", 3.6, col=DK, bold=True, bg=True)
    names = ("弯筋", "U", "C", "B", "T", "U 距顶", "B、T 距顶")
    for x, name in zip(columns, names, strict=True):
        s.text(x, 39, name, 3.5, col=MUT, bold=True, bg=True)
    for y, r in zip((46, 53, 67, 74), d.bends, strict=True):
        cells = [r["id"], *[cm(r[k] / SCALE) for k in ("U", "C", "B", "T", "yt", "y")]]
        for x, v in zip(columns, cells, strict=True):
            s.text(x, y, v, 3.55, col=DK, bold=True, bg=True)
    s.text(433, TOP, "钢筋距梁顶 / cm", 3.7, "l", DK, True, bg=True)
    for i, depth in enumerate([*d.Y, d.top]):
        y = BOTTOM - 5 - i * 7.5
        s.text(433, y, f"N{i + 1}", 3.5, "l", K, bg=True)
        s.text(457, y, cm(depth / SCALE), 3.5, "r", DK, True, bg=True)
    centre(s, 38, 104)
    s.text(
        42,
        104,
        "圆心     N1、N2 同心    R = 0.44、0.31 cm",
        3.4,
        "l",
        LOWER,
        True,
        bg=True,
    )
    s.text(126, 104, "N3 下弧    R = 0.95 cm", 3.4, "l", LOWER, True, bg=True)
    s.text(270, 104, "N4～N6 上下弧    R = 1.37 cm", 3.4, "l", LOWER, True, bg=True)
    s.text(350, 104, "过 C 作 45° 斜线，沿切点接圆弧", 3.4, "l", K, bg=True)


def resistance_points(s, levels):
    s.text(433, 150, "抗力下量 h / cm", 3.65, "l", DK, True, bg=True)
    s.text(433, 160, "就近厘米线", 3.5, "l", MUT, bg=True)
    rows = [Y(v["Mu"]) for v in levels]
    # B5 的投影和交点 b 相距不足 0.3 mm，交点应叠画在辅助线之上。
    for j, r in enumerate(d.bends):
        c, b = X(r["C"]), X(r["B"])
        s.line(c, AXIS, c, rows[j], 0.15, GUIDE, FAINT)
        s.line(b, TOP + r["y"] / SCALE, b, rows[j + 1], 0.15, GUIDE, FAINT)
    for i, (y, level) in enumerate(zip(rows, levels, strict=True)):
        s.line(ORIGIN, y, END, y, 0.18, GUIDE, FAINT)
        s.text(433, y, f"{level['k']} 排", 3.4, "l", K, bg=True)
        s.text(451, y, cm(y - ZERO), 3.7, col=DK, bold=True, bg=True)
        s.text(473, y, nearest_line(y - ZERO), 3.55, col=LOWER, bold=True, bg=True)
        if level["full"] is not None:
            x = X(level["full"])
            s.circle(x, y, 1.25, 0.3, BL, WHITE)
            s.text(
                x + 2,
                y - 5,
                f"{'abc'[i]}   x = {cm(x - ORIGIN)}",
                3.4,
                "l",
                BL,
                True,
                bg=True,
            )
    pinpoint(s, ORIGIN, rows[0])
    pinpoint(s, END, rows[-1])
    for j, r in enumerate(d.bends):
        c, b, t = (X(r[k]) for k in "CBT")
        lo, hi = rows[j : j + 2]
        mark(s, "C", c, lo)
        mark(s, "B", b, hi)
        mark(s, "T", t, lo)
        pinpoint(s, t, hi)
        s.text(c - 1.6, lo - 4, f"C{j + 3}", 3.5, "r", DK, True, bg=True)
        s.text(b - 1.6, hi + 4, f"B{j + 3}", 3.5, "r", DK, True, bg=True)
        s.text(
            t + 1.5,
            lo + (7.5 if j == 0 else 4),
            f"T{j + 3}",
            3.5,
            "l",
            LOWER,
            True,
            bg=True,
        )


def envelope_points(s, peak):
    # 20 个点正落在厘米竖线上。四分点和跨中分别偏离最近竖线 4、2 mm。
    for x in sorted(PRIMARY + EXTRA):
        h = at(x, peak) / UNIT_M
        xx, y = ORIGIN + x, ZERO + h
        main = x in PRIMARY
        base = ZERO + 10 * round(h / 10)
        s.line(xx, base, xx, y, 0.27, BL)
        if abs(base - y) > 1.5:
            s.line(xx - 0.85, base, xx + 0.85, base, 0.2, BL)
        s.circle(xx, y, 0.82 if main else 0.67, 0.28, BL, BL if main else WHITE)
        if x == QUARTER:
            s.text(xx - 4, y - 11, f"四分点   {cm(h)}", 3.55, "r", BL, True, bg=True)
            s.line(xx - 3, y - 9, xx - 0.35, y - 1.2, 0.20, BL)
        elif main and x:
            # 两排 A4 拼缝在 y=165、185，标注与落点均须完整保留。
            gap = {80: 10, 120: 5}.get(x, 7)
            s.text(xx, y - gap, cm(h), 3.55, col=BL, bold=True, bg=True)
    s.text(226, 127, "19.6", 3.5, col=BL, bold=True, bg=True)
    s.circle(272, 140, 0.82, 0.28, BL, BL)
    s.text(
        276,
        140,
        "包络主点    每隔 4 大格落点，末段 3.2 格",
        3.6,
        "l",
        BL,
        True,
        bg=True,
    )
    s.circle(272, 150, 0.67, 0.28, BL, WHITE)
    s.text(276, 150, "加密点    主点旁的数为从零线下量的 h（cm）", 3.6, "l", BL, bg=True)
    s.text(
        270,
        160,
        "四分点在 20 格左侧 4 mm，跨中在 39 格右侧 2 mm。",
        3.55,
        "l",
        K,
        bg=True,
    )


def dots(dest, a, grid):
    s = Sheet(dest / DOTS, *MOMENT_SIZE, "M-01  厘米定位底稿", actual_size=True)
    grid(s, cm_only=True)
    baselines(s)
    resistance_points(s, a["f"]["sec"])
    beam_points(s)
    envelope_points(s, a["p"]["Md"])
    s.text(30, 315, "读数", 4, "l", DK, True, bg=True)
    s.text(
        45,
        315,
        "C3 的 3 ← 1.6 表示从支座向右数 3 大格，再向左退 1.6 mm。",
        3.6,
        "l",
        K,
        bg=True,
    )
    s.text(
        45,
        325,
        "抗力的 8 ↑ 2.4 表示从零线向下数 8 大格，再向上退 2.4 mm。",
        3.6,
        "l",
        K,
        bg=True,
    )
    s.text(270, 315, "实线", 4, "l", DK, True, bg=True)
    s.text(285, 315, "支座落至首档，水平至 C，斜连同号 B。", 3.6, "l", K, bg=True)
    s.text(270, 325, "虚线", 4, "l", LOWER, True, bg=True)
    s.text(285, 325, "从 C 水平至 T，竖直下落一档。", 3.6, "l", K, bg=True)
    calibration(s)
    s.finish()


def tiles(dest):
    """四页各裁 26.5 × 18.5 cm。接缝放在半格处，避免切过厘米线上的控制点。"""
    path = dest / TILES
    s = Sheet(path, 297, 210, "M-01  厘米定位底稿    A4 拼印", actual_size=True)
    left, top, width, height = 16, 12.5, 265, 185
    for i, title in enumerate(("左上", "右上", "左下", "右下")):
        if i:
            s.pdf.showPage()
            s.pdf.scale(mm, mm)
        s.text(21, 7.3, f"M-01    {i + 1} / 4    {title}", 3.8, "l", DK, True)
        s.text(
            275,
            7.3,
            "沿四角裁成 26.5 × 18.5 cm，左右重叠 3 大格，上下重叠 2 大格。",
            3.4,
            "r",
            K,
        )
        for x, dx in ((left, -1), (left + width, 1)):
            for y, dy in ((top, -1), (top + height, 1)):
                s.line(x + dx, y, x + 5 * dx, y, 0.18, K)
                s.line(x, y + dy, x, y + 5 * dy, 0.18, K)
        s.text(
            21,
            202.5,
            "A4 横向    实际大小 100%    拼好后宽 50 cm、高 35 cm",
            3.25,
            "l",
            MUT,
        )
        s.text(170, 202.5, "10 cm", 3.3, "r", K)
        s.line(175, 203, 275, 203, 0.25, DK)
        s.line(288, 55, 288, 155, 0.25, DK)
        s.text(288, 50, "10 cm", 3.3, "l", K, angle=90)
        for n in range(11):
            k = 2.5 if n % 5 == 0 else 1.4
            s.line(175 + n * 10, 203, 175 + n * 10, 203 - k, 0.23, DK)
            s.line(288, 55 + n * 10, 288 - k, 55 + n * 10, 0.23, DK)
    s.finish()

    def rect(x, y):
        return pymupdf.Rect(x, y, x + width, y + height) * mm

    with pymupdf.open(dest / DOTS) as source, pymupdf.open(path) as pages:
        for i, page in enumerate(pages):
            clip = rect((i % 2) * (MOMENT_SIZE[0] - width), (i // 2) * (MOMENT_SIZE[1] - height))
            page.show_pdf_page(rect(left, top), source, 0, clip=clip)
        content = pages.tobytes(garbage=4, deflate=True, no_new_id=True)
    path.write_bytes(content)
