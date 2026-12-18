"""生成四开米格图、带两个纸空间布局的 A3 施工图和 1∶1 放样模型。
图元坐标以毫米为单位。U、B 是理论折点，T 是进入水平段的实际切点。
"""

from math import pi, sqrt, tan

import design as d
import handplot
import plotguide
from figures import tpoints
from project import (
    BLANK,
    CAD,
    DETAIL,
    HAND,
    MOMENT_SIZE,
    PAPER,
    PLAN,
    PLAN_SIZE,
    ROOT,
    read_data,
)
from sheet import (
    AUX,
    BL,
    FILL,
    FINE,
    INK,
    SUB,
    TA,
    WHITE,
    Sheet,
    attr,
    info,
    paperdoc,
    seq,
)
from spatial import hoop, main, paths

db = read_data()
g = db["g"]
out = ROOT.parent


def num(x, prec=2):
    return "—" if x is None else f"{x:.{prec}f}"


def grid(s, x, y, ws, hs, rows, *, font=2.53, bw=0.32, w=0.15, bank=False, shade=False):
    dy = y
    for j, (ht, row) in enumerate(zip(hs, rows, strict=True)):
        xx = x
        for k, (width, col) in enumerate(zip(ws, row, strict=True)):
            if k:
                s.line(xx, dy, xx, dy + ht, w, SUB, ly="table")
            if shade and j == 0:
                s.rect(xx + 0.09, dy + 0.09, width - 0.18, ht - 0.18, 0, FILL, FILL, ly="table")
            texts = str(col).split("\n")
            for i, t in enumerate(texts):
                s.text(
                    xx + width / 2,
                    dy + ht / 2 + (i - (len(texts) - 1) / 2) * font * 1.16,
                    t,
                    font,
                    "c",
                    BL if shade and j == 0 else INK,
                    j == 0 or bank and j == len(rows) - 1,
                    limit=width - 1.2,
                    ly="table",
                )
            xx += width
        dy += ht
        if j < len(rows) - 1:
            s.line(
                x, dy, xx, dy, 0.25 if j == 0 or j == len(rows) - 2 and bank else w, AUX, ly="table"
            )
    s.rect(x, y, sum(ws), sum(hs), bw, INK, ly="table")
    return dy


def axial(s, i, x, y, sc, *, wt=0.48, col=INK, ly=None, whole=False, stop=None):
    """有真实凸度的钢筋纵投影。N3 的空间圆弧在纵剖面上投成一段直线。"""
    if ly is None:
        ly = "rebar" if i <= 2 or i == 7 else "slant"
    if i <= 2:
        r = (d.r1, d.r2)[i - 1]
        left = [(d.xc - r, d.endtop, 0), (d.xc - r, d.yc, tan(pi / 8)), (d.xc, d.Y[i - 1], 0)]
    elif i == 7:
        left = [(29 - d.a, d.top, 0)]
    else:
        r = d.bends[i - 3]
        pts = [
            (r["Ta"], r["yt"] + r["Ta"] - r["U"], 0),
            (r["Tb"], r["y"] - r["B"] + r["Tb"], tan(pi / 16)),
            (r["T"], r["y"], 0),
        ]
        left = (
            [(0, r["yt"], 0)]
            if i == 3
            else [(r["anchor"], r["yt"], 0), (r["U"] - r["cut"], r["yt"], -tan(pi / 16))]
        ) + pts
    if whole:
        right = [
            (d.L - u, v, left[j - 1][2] if j else 0)
            for j, (u, v, _) in reversed(list(enumerate(left)))
        ]
    else:
        right = [(d.H if stop is None else stop, left[-1][1], 0)]
    s.curve([(x + u / sc, y + v / sc, t) for u, v, t in left + right], wt, col, ly)


def millimetre_grid(S, *, cm_only=False):
    # 淡暖色底格与铅笔线拉开明度。除 1、5、10 mm 分格，每隔 50 mm 加深一档。
    # 网格从纸边起算。两端边线均计入，500 × 350 格需要 501 条竖线和 351 条横线。
    for j in range(0, max(S.w, S.h) + 1, 10 if cm_only else 1):
        if j % 50 == 0:
            wt, col = 0.21, "#CD9C87"
        elif j % 10 == 0:
            wt, col = 0.16, "#DEBAA7"
        elif j % 5 == 0:
            wt, col = 0.09, "#EFDFD6"
        else:
            wt, col = 0.065, "#F7EEE8"
        if j <= S.w:
            S.line(j, 0, j, S.h, wt, col)
        if j <= S.h:
            S.line(0, j, S.w, j, wt, col)
    # 边尺按厘米计数。原点在网格左上角，支座和零线另有各自的局部坐标。
    ink = "#995D47"
    S.text(4.3, 3.9, "0 cm", 2.85, col=ink, bold=True)
    for j in range(10, S.w, 10):
        S.line(j, 0, j, 1.95 if j % 50 == 0 else 1, 0.24, ink)
        if j % 50 == 0:
            S.text(j, 4.1, j // 10, 3, col=ink, bold=True)
    for j in range(10, S.h, 10):
        S.line(0, j, 1.95 if j % 50 == 0 else 1, j, 0.24, ink)
        if j % 50 == 0:
            S.text(4.1, j, j // 10, 3, col=ink, bold=True)
    S.text(S.w - 1.6, 4.1, f"{S.w // 10} cm", 3, "r", ink, True)
    S.text(4.1, S.h - 1.6, f"{S.h // 10} cm", 3, "l", ink, True, angle=90)


def writing_sheets(dest, a):
    """M-01 使用同一套设计参数。用纸为空白的打印练习稿。"""
    (dest / HAND).mkdir(parents=True, exist_ok=True)
    s = Sheet(dest / BLANK, *MOMENT_SIZE, "空白米格纸  500 × 350 mm", actual_size=True)
    millimetre_grid(s)
    s.finish()

    s = Sheet(dest / PAPER, 210, 297, "课程设计用纸  A4", actual_size=True)
    for j, glyph in enumerate("课程设计用纸"):
        s.text(51 + j * 15, 16.8, glyph, 9.3, col="#383838", bold=True)
    s.line(18, 27, 198, 27, 0.36, "#404040")
    s.line(155, 27, 155, 279, 0.23, "#696969")
    s.text(157.6, 31.7, "教师批阅", 4.25, "l", "#515151")
    for i in range(1, 24):
        s.line(18, 27 + i * 10.9, 154.5, 27 + i * 10.9, 0.127, "#BCBCBC", (0.6, 0.94))
    s.finish()

    handplot.locator(dest, a)
    handplot.rulers(dest, a)
    plotguide.dots(dest, a, millimetre_grid)
    plotguide.tiles(dest)
    handplot.steps(dest, a, axial)


def graph(dest, a):
    handplot.moment(dest, a, millimetre_grid, axial)


def title(s, which, a=None):
    """GB 50162—92 表 2.1.1，图 2.2.2 b。签字均保留空白。"""
    s.rect(30, 10, 380, 277, 0.7, INK, ly="border")
    s.rect(310, 252, 100, 35, 0.7, INK, ly="border")
    s.line(374, 252, 374, 287, 0.25, INK, ly="border")
    s.line(390, 252, 390, 287, 0.25, INK, ly="border")
    for y in (259, 266, 273):
        s.line(374, y, 410, y, 0.25, INK, ly="border")
    s.line(310, 280, 410, 280, 0.25, INK, ly="border")
    for x in (322, 342, 354):
        s.line(x, 280, x, 287, 0.25, INK, ly="border")
    s.text(342, 255.8, info.school + "　" + info.department, 3.5, col=INK)
    s.text(342, 261.4, "钢筋混凝土简支 T 梁 · 结构设计原理课程设计 B", 2.5, col=INK)
    s.text(342, 268, ("主梁配筋图" if which == 1 else "梁端及骨架放样详图"), 5, col=INK)
    s.text(342, 274, info.name + "    " + info.student + "    道桥渡 2401 班", 2.5, col=INK)
    s.text(342, 277.9, "第 2 组原题    C35    HRB400    HPB300", 2.5, col=INK)
    for j, t in enumerate(("职责", "设计", "校核", "指导")):
        s.text(382, 255.5 + 7 * j, t, 2.5, col=INK)
    s.text(400, 255.5, "签字", 2.5, col=INK)
    for x, t in (
        (316, "图号"),
        (332, "S-0" + str(which)),
        (348, "比例"),
        (364, "见各图"),
        (382, "日期"),
        (400, info.date),
    ):
        s.text(x, 283.5, t, 2.5, col=INK)


def transverse(s, x, y, front=True):
    """钢筋向阅图者转折画实心圆点，背向画叉。"""
    if front:
        s.circle(x, y, 0.76, 0, INK, INK, "slant")
    else:
        for k in (-0.83, 0.83):
            s.line(x - 0.83, y - k, x + 0.83, y + k, 0.35, INK, ly="slant")


def sides(s, a):
    # 第一幅连续表示全半跨并作纵向尺寸定位，骨架放在第二幅。
    left = 43
    x = left + 3.6
    X = lambda u: x + u / 50
    right = X(d.H)
    y = 36
    bot = y + 30
    s.view_title(140, 14, "1/2 主梁模板及纵剖面配筋图（箍筋、腹板筋）", "1:50")
    for pos in (0, d.H):
        s.cl(X(pos), 31, bot + 5.6, 0.13, FINE)
    s.cad_dx(left, right, 23, y, "9980（全长 19960，右半跨对称）", scale=50)
    s.cad_dx(x, right, 28, y, "9800（计算跨径 19600）", scale=50)
    s.cad_dx(left, x, 28, y, "180", scale=50, outside=True, tx=39.5, shared_right=True)
    s.cad_dy(y, bot, 36.8, left, scale=50)
    s.rect(left, y, right - left, 30, 0.13, INK, ly="conc")
    s.line(left, y + a["p"]["edge"] / 50, right, y + a["p"]["edge"] / 50, 0.13, SUB, ly="conc")
    # 支座外两道与跨中共用箍单独标注。端部两道俯视按 1:10 示于 S-02。
    for u in d.one_ties[2:-1]:
        s.line(X(u), y + d.top / 50, X(u), y + d.Y[0] / 50, 0.35, INK, ly="stirrup")
    for ht in d.side_y + d.extra_y:
        extra = ht in d.extra_y
        s.line(
            X(-153),
            y + ht / 50,
            X(d.endshort) if extra else right,
            y + ht / 50,
            0.35,
            INK,
            ly="mesh",
        )
    s.sym_mark(right, y - 1.65, bot + 1.65)
    for u, m in [(0, 1), (4900, 2), (9800, 3)]:
        s.cut_mark(X(u), y, bot, str(m), 1 if m < 3 else -1, bot_clear=0)
    for pt, xx, dx, tx in [
        ((X(700), y + 255 / 50), 65, 29, "36N10  Φ6@130  端部"),
        ((X(3425), y + 9.4), 119, 18, "181N8  φ8"),
        ((X(5540), y + 450 / 50), 165, 28, "18N9  Φ6@130  通长"),
    ]:
        s.lead(pt, (xx, 33.7), xx + dx, tx, 2.5, col=INK)
    s.text(218, 32.6, "跨中共用一道箍", 2.5, col=INK)
    s.cad_dx(X(220), X(2300), 73, bot, "26×80=2080", scale=50)
    s.cad_dx(X(2300), right, 73, bot, "60×125=7500", scale=50)
    s.cad_dx(left, X(220), 73, bot, "400", scale=50, outside=True, tx=39.3, shared_right=True)
    # 第二幅前留出独立端部尺寸链。第一与第二道另见放大。
    s.text(34, 77.2, "端部 400 = 31 + 105 + 2×95 + 74，支座外两道箍见 S-02", 2.5, "l", INK)
    # 第二幅 1:25。从最后一排下切点以里才断开，余段为六排通长钢筋。
    sc = 25
    x = left + d.a / sc
    y = 84
    bot = y + 60
    ca, cb = 4450, 9550
    cut1 = x + ca / sc
    cut2 = cut1 + 4.5
    right = cut2 + (d.H - cb) / sc
    s.view_title(163, 77.3, "1/2 主受力钢筋及弯起位置（中段断开）", "1:25")
    s.cad_dy(y, bot, 36.8, left, scale=sc)
    X = lambda u: x + u / sc
    for xl, xr in ((left, cut1), (cut2, right)):
        for yy in (y, bot):
            s.line(xl, yy, xr, yy, 0.13, INK, ly="conc")
        s.line(xl, y + 30, xr, y + 30, 0.13, SUB, (4, 1, 0.7, 1), "axis")
        s.line(xl, y + 6.4, xr, y + 6.4, 0.13, FINE, (2, 1), "hidden")
    s.line(left, y, left, bot, 0.13, INK, ly="conc")
    for xx in (cut1, cut2):
        s.zigzag(xx, y, bot, INK)
    for xx in (x, right):
        s.cl(xx, y - 1, bot + 1.7)
    s.sym_mark(right, y - 1.65, bot + 1.65)
    s.pin(x, bot, 0.84, INK)
    for i in range(1, 8):
        axial(s, i, x, y, sc, wt=0.35, stop=ca)
        yy = y + (d.Y[i - 1] if i < 7 else d.top) / sc
        s.line(cut2, yy, right, yy, 0.35, INK, ly="slant" if 3 <= i <= 6 else "rebar")
    transverse(s, x, y + d.y3 / sc)
    for r in d.bends:
        mid = r["U"] + 565
        s.text(
            X(mid) + 1.7,
            y + (r["yt"] + 565) / sc - 1.7,
            f"2{r['id']} Φ{r['d']}",
            2.5,
            col=INK,
            angle=-45,
        )
        xx = X(r["B"])
        s.line(xx, y + r["y"] / sc, xx, bot + 0.8, 0.13, SUB, (0.72, 0.55), "dim")
    s.text(225, 95, "2N7  Φ28   N4～N6 上直段贴焊于 N7", 2.5, "r", INK)
    s.text(225, 100.4, "2N1、2N2 通至梁端，转角 90°", 2.5, "r", INK)
    s.text(225, 105.8, "N3～N6 斜段倾角 45°", 2.5, "r", INK)
    s.text(225, 111, "断开 u=4450～9550", 2.5, "r", INK)
    s.text(56, 123, "B 为理论下折点", 2.5, "l", INK)
    s.text(56, 128, "支座中心", 2.5, "l", INK)
    s.text(56, 133, "N1、N2 端弯见 S-02", 2.5, "l", INK)
    s.text(56, 138, "N3 示近侧，远侧投影重合", 2.5, "l", INK)
    u0 = 0
    for u in [r["B"] for r in d.bends]:
        s.cad_dx(X(u0), X(u), 150, bot, scale=sc, dec=2)
        u0 = u
    # 断开段的实际尺寸用 CAD 线性系数换算，字面与几何测量等价。
    s.cad_dx(X(u0), right, 150, bot, scale=(d.H - u0) / (right - X(u0)), dec=1)
    s.cad_dx(x, right, 155, 150, scale=d.H / (right - x))


def sections(s, a):
    # 上排剖面按 1:40 画模板、腰筋和翼板。圈内主筋及箍底单列 1:10。
    e = a["p"]["edge"]
    for k, (cx, u, title_) in enumerate(
        zip([272, 326, 380], [0, 4900, 9800], ["支座", "四分点", "跨中"])
    ):
        s.view_title(cx, 14, title_, "1:40", section=str(k + 1))
        y = 24.5
        Y = lambda dep, y=y: y + dep / 40
        X = lambda z, cx=cx: cx + z / 40
        s.poly(tpoints(cx, y, 40, e), 0.13, INK, "conc", True)
        s.cl(cx, y - 1.4, Y(1500) + 1.6, 0.13, FINE)
        s.cad_dx(X(-1050), X(1050), 22, y, scale=40)
        if k == 0:
            s.cad_dy(y, Y(1500), 244.5, X(-1050), scale=40, tx=246.7)
            s.line(244.5, Y(1500), X(-100), Y(1500), 0.13, SUB, ly="dim")
        elif k == 2:
            s.cad_dy(y, Y(e), 407.9, X(1050), scale=40, ty=y + 6.4, tx=406.9, rot=0, outside=True)
            s.line(X(-100), Y(160), 357, Y(160), 0.13, SUB, ly="dim")
            s.cad_dy(
                y,
                Y(160),
                361,
                X(-100),
                scale=40,
                ty=y + 8.6,
                tx=361,
                rot=0,
                outside=True,
                ext=False,
            )
        for zz in (-1, 1):
            # 按实际交点画 N7、N8 竖肢、腰筋和翼板纵筋，局部钩形见 S-02。
            s.circle(X(zz * d.z), Y(d.top), 0.42, 0, INK, INK, "rebar")
            s.line(X(zz * d.leg), Y(d.top), X(zz * d.leg), Y(1240), 0.35, INK, ly="stirrup")
            for dep in d.side_y + (d.extra_y if k == 0 else []):
                if dep < 1240:
                    s.circle(X(zz * d.zs(6)), Y(dep), 0.31, 0, INK, INK, "mesh")
            for z0 in a["det"]["zs"]:
                s.circle(X(zz * z0), Y(d.ydeck), 0.34, 0, INK, INK, "mesh")
            if k == 0:
                s.line(X(zz * 276.25), Y(d.y3), X(zz * 756.25), Y(d.y3), 0.35, INK, ly="slant")
        if k != 0:
            s.line(X(-1020), Y(d.ytie), X(1020), Y(d.ytie), 0.35, INK, ly="mesh")
        if k == 0:
            s.lead((X(385), Y(d.y3)), (cx + 12, 35), cx + 22, "N3 横锚", col=INK)
            s.lead((X(-d.zs(6)), Y(580)), (cx - 9, 42), cx - 22, "N9、N10", 2.5, "r", INK)
            s.lead((X(d.leg), Y(930)), (cx + 9, 51), cx + 22, "N8 竖肢", col=INK)
        elif k == 1:
            s.lead((X(-d.z), Y(d.top)), (cx - 9, 35), cx - 22, "N7 Φ28", 2.5, "r", INK)
            s.lead((X(d.leg), Y(710)), (cx + 11, 43), cx + 23, "N8 双肢", col=INK)
            s.lead((X(-d.zs(6)), Y(970)), (cx - 10, 51), cx - 23, "N9 Φ6", 2.5, "r", INK)
        else:
            s.lead((X(290), Y(d.ydeck)), (cx + 12, 35.5), cx + 22, "N11、N12", col=INK)
            s.lead((X(-d.zs(6)), Y(710)), (cx - 10, 43), cx - 23, "N9 Φ6", 2.5, "r", INK)
            s.lead((X(d.leg), Y(930)), (cx + 10, 51), cx + 23, "N8 竖肢", col=INK)
        s.circle(cx, Y(1370), 4.18, 0.13, INK, ly="barref")
        s.lead((cx - 4.18, Y(1370)), (cx - 9, 58.85), cx - 22, "梁底放大", 2.5, "r", INK)
        s.cad_dx(X(-100), X(100), 64.8, Y(1500), scale=40, outside=True, tx=cx + 8.8, ty=63)
        s.view_title(cx, 68.7, "梁底局部 " + str(k + 1), "1:10")
        y = 75
        X = lambda z, cx=cx: cx + z / 10
        Y = lambda de, y=y: y + (de - 1240) / 10
        s.poly(
            [(X(-100), y), (X(-100), Y(1500)), (X(100), Y(1500)), (X(100), y)], 0.13, INK, "conc"
        )
        s.poly(
            [
                (X(-100), y),
                (cx - 2, y),
                (cx - 0.65, y - 1.1),
                (cx + 0.65, y + 1.1),
                (cx + 2, y),
                (X(100), y),
            ],
            0.13,
            INK,
            "dim",
        )
        s.poly(
            [(X(-d.leg), y)]
            + [(X(z), Y(de)) for w, de, z in hoop(u, 3) if de >= 1240]
            + [(X(d.leg), y)],
            0.35,
            INK,
            "stirrup",
        )
        for zz in (-1, 1):
            for depth in d.Y[: d.layers(u)]:
                s.circle(X(zz * d.z), Y(depth), 0.87, 0, INK, INK, "rebar")
            if k == 0:
                s.circle(X(zz * d.zs(6)), Y(d.extra_y[-1]), 0.39, 0, INK, INK, "mesh")
        for li, ri in [(-100, -d.z), (-d.z, d.z), (d.z, 100)]:
            s.cad_dx(X(li), X(ri), 105.35, Y(1500), scale=10, dec=2 if abs(li - ri) < 70 else 1)
        if k == 0:
            s.cad_dy(Y(d.Y[0]), Y(1500), cx + 14.7, cx + 10, scale=10, dec=1, side=1)
            s.lead((X(-d.zs(6)), Y(1295)), (cx - 16, 82.3), cx - 23, "N10", 2.5, "r", INK)
            s.lead((X(-d.leg), Y(1410)), (cx - 16, 89), cx - 23, "N8", 2.5, "r", INK)
        elif k == 1:
            s.cad_dy(Y(d.Y[-1]), Y(d.Y[0]), cx - 15, cx - 10, scale=10, dec=1)
            s.lead((X(d.leg), Y(1340)), (cx + 16, 86), cx + 23, "N8", 2.5, col=INK)
        else:
            for j, dep in enumerate(d.Y):
                s.line(X(d.z) + 0.87, Y(dep), cx + 13, Y(dep), 0.13, SUB, ly="dim")
                s.text(cx + 13.6, Y(dep), f"2N{j + 1} Φ{d.D[j]}", 2.5, "l", INK)
        s.text(cx, 109.1, ("2Φ32 + 2Φ25" if k == 0 else "8Φ32 + 2Φ25 + 2Φ22"), 2.5, col=INK)
    s.text(
        326,
        113.3,
        "圈内钢筋详梁底放大图。圆点示钢筋轴位，投影含相邻箍筋及翼板横筋，钩形详 S-02。",
        2.5,
        col=INK,
    )


def shapes(s, a):
    x = 46.6
    right = x + d.H / 50
    s.view_title(140, 159, "1/2 钢筋大样图（左右对称，直筋示意另列）", "1:50")
    s.cl(right, 166, 248)
    s.sym_mark(right, 166, 247)
    data = g["steel"]["rows"]
    # 各排保持与纵剖面相同的水平坐标，不用示意线代替圆角。
    for j, r in enumerate(reversed(d.bends)):
        y = 166 + j * 13.7
        axial(s, r["i"], x, y, 50)
        end = x + r["U"] / 50
        low = x + r["B"] / 50
        yp = y + r["yt"] / 50
        bot = y + r["y"] / 50
        xx = (end + low) / 2
        s.text(xx + 1.56, (yp + bot) / 2 - 1.56, num(r["diag"], 1), 2.36, col=INK, angle=-45)
        s.text(xx - 1.57, (yp + bot) / 2 + 1.57, "45°", 2.36, col=INK, angle=-45)
        if r["i"] != 3:
            s.text(x + (r["anchor"] + 340) / 50, yp - 2.0, "680", 2.32, col=INK)
        else:
            transverse(s, x, yp)
            s.circle(x + r["Ta"] / 50, yp + r["Ta"] / 50, 0.64, 0.13, INK, WHITE, "barref")
            s.text(x + 3.15, yp - 1.96, "近侧横向 480", 2.26, "l", INK)
        s.text(
            right - 3,
            bot - 2.25,
            f"2{r['id']}   Φ{r['d']}    R{r['R']:.0f}    中段 {r['midL']:.1f}    L={r['length']:.1f}",
            2.61,
            "r",
            INK,
        )
    s.text(34, 168, "主筋轴线尺寸", 3.5, "l", INK, True)
    for i, t in enumerate(
        [
            "斜段标直线净长，R 为轴线半径。",
            "N3 空心圈为切点 P，详 S-02。",
            "中段为两下切点之间的全长。",
            "梁端详 S-02。",
        ]
    ):
        s.text(34, 173 + 4.6 * i, t, 2.5, "l", INK)
    s.text(236, 169, "N3～N6 中间弯折内径 20d+12", 2.48, "r", INK)
    s.text(236, 174, "N1～N7 均为整根，按计算展开长订料", 2.42, "r", INK)
    for i, y in [(2, 216.3), (1, 224.2)]:
        r = data[i - 1]
        R = (d.r1, d.r2)[i - 1]
        bot = y + d.Y[i - 1] / 50
        offset = -3 if i == 1 else 0
        axial(s, i, x + offset, y, 50)
        if offset:
            s.cl(right + offset, 250.3, 255.1)
            s.sym_mark(right + offset, 250.6, 255)
        s.text(
            right - 3 + offset,
            bot - 2.35,
            f"2N{i}   Φ{r['d']}    R{R:g}    中段 {d.L - 2 * d.xc:g}    两端上弯 90°    L={r['length']:.1f}",
            2.56,
            "r",
            INK,
        )
    s.cad_dy(
        216.3 + d.endtop / 50,
        216.3 + d.yc / 50,
        36.8,
        x + (d.xc - d.r2) / 50,
        scale=50,
        sz=2.32,
        dec=1,
    )
    s.text(84, 237, "N1、N2 端竖直段均为 1235.1", 2.38, "l", INK)
    s.text(84, 241.5, "切头抵 N7 下缘绑牢，见 S-02", 2.38, "l", INK)
    s.text(52, 241.5, "两列均过支点上弯", 2.38, "l", INK)
    # 用第二支小样单独表示远侧横臂。近、远两根的立面投影重合。
    u = 35.5
    v = 196.5
    transverse(s, u, v, True)
    transverse(s, u, 201.5, False)
    s.text(u + 2, v, "N3 近侧朝外", 2.5, "l", INK)
    s.text(u + 2, 201.5, "N3 远侧背向", 2.5, "l", INK)
    s.line(34, 256, 235, 256, 0.13, INK, ly="table")
    s.view_title(137, 259.6, "直筋下料示意（每根全长）")
    notes = [
        "架立，两侧各 1 根",
        "腹板每侧 9 根，y=190 起，@130",
        "每端每侧 9 根，y=255 起，@130",
        "横向，y=46.6，端距 94+186+110+90，余 @100",
        "纵向，y=58.2，每翼 7 根，详 S-02",
        "横向，每端 1 根，支点外移 25.1",
    ]
    for j, (no, lab) in enumerate(zip([7, 9, 10, 11, 12, 13], notes)):
        r = data[no - 1]
        x = 34 + 106 * (j // 3)
        yy = 267.9 + j % 3 * 6.65
        s.text(x, yy, f"{r['num']}N{no}  Φ{r['d']}", 2.5, "l", INK)
        s.line(x + 19, yy + 1.7, x + 39, yy + 1.7, 0.35, INK, ly="rebar")
        s.text(x + 29, yy - 0.55, num(r["length"], 0), 2.5, col=INK)
        s.text(x + 42, yy, lab, 2.5, "l", INK)
    # 双肢箍筋按真形另画，不与细长的支点竖肢重叠。
    x0, y0 = 255, 254.4
    s.poly([(x0 + z / 50, y0 + (y - 63.25) / 50) for u, y, z in hoop(0, 3)], 0.35, INK, "stirrup")
    s.cad_dy(y0, y0 + (1469.25 - 63.25) / 50, 249.5, x0 - 1.24, scale=50, dec=1)
    s.cad_dx(x0 - 1.24, x0 + 1.24, y0 + 30.4, y0 + 28.12, scale=50, outside=True, tx=x0 + 7.8)
    s.view_title(282, 255.2, "N8 箍筋大样", "1:50")
    for j, t in enumerate(
        [
            "181N8  φ8  双肢 U 箍",
            f"L={data[7]['length']:.1f}    R22.75",
            "两钩 135°，尾直段 48",
            "转钩 16°，逐道换侧",
            "钩头投影详 S-02",
        ]
    ):
        s.text(267, 263 + 4.8 * j, t, 2.5, "l", INK)


def schedule(s, a):
    p = a["p"]
    c = g["steel"]
    s.view_title(327, 118.4, "一片主梁钢筋明细表")
    rows = [
        [
            "编号",
            "部位",
            "级别",
            "直径\nmm",
            "根数",
            "单长\nm",
            "总长\nm",
            "单位重\nkg/m",
            "质量\nkg",
        ]
    ]
    for r in c["rows"]:
        rows.append(
            [
                r["id"],
                r["name"],
                r["mat"],
                r["d"],
                r["num"],
                num(r["length"] / 1000, 4),
                num(r["lm"], 3),
                num(r["unit"], 4),
                num(r["kg"]),
            ]
        )
    y = grid(s, 247, 124.7, [12, 24, 20, 12, 11, 21, 21, 20, 19], [8] + [5] * 13, rows, font=2.39)
    y = grid(
        s,
        247,
        y,
        [30, 24, 25, 21, 34, 26],
        [6.3],
        [
            [
                "HRB400 / kg",
                num(c["by"]["HRB400"]),
                "HPB300 / kg",
                num(c["by"]["HPB300"]),
                "钢筋合计 / kg",
                num(c["total"]),
            ]
        ],
        font=2.47,
    )
    s.text(
        247,
        y + 3.6,
        f"混凝土  {p['grade']}    {p['vol']:.5f} 立方米 / 片     钢筋按轴线展开，单长显示至 0.1 mm，以未取整量汇总，不含损耗。",
        2.29,
        "l",
        INK,
        limit=160,
    )
    s.text(247, 212.2, "注", 3.5, "l", INK, True)
    t = [
        f"1.  第 2 组。安全等级{p['name']}，设计使用年限 100 年，Ⅱ-C 冻融。图示尺寸除注明外均用 mm。",
        "2.  工厂预制。梁高 1500，腹板 200，翼板根厚 160、端厚 80。粗集料 5～10 单粒级，密筋处试拼试浇。",
        "3.  Φ 为 HRB400，φ 为 HPB300。外层最小保护层按 25 控制且各筋不小于公称直径，骨架列间净距 42.7。",
        "4.  N8 自端面 31 起，端外两道 u=-149、-44，跨中一道共用。N10 至支座内侧 2800，与 N9 错开 65。",
        "5.  骨架侧面双面焊，弯处每面 5d，纵向短缝每面 2.5d，异径取大。弯折、焊位、翼板及箍钩详 S-02。",
        f"6.  以支点连线为基准向上设二次抛物线预拱，跨中 {a['w']['adopt']:.1f}，四分点 {a['w']['quarter']:.1f}。兜底吊点对准两支座。",
        "7.  端部与跨中设横隔梁，间距 9800。横向连接、桥面局部受力及支座另行设计，材料表只计主梁本体。",
    ]
    for i, row in enumerate(t):
        s.text(253, 213 + 5.55 * i, row, 2.5, "l", INK, limit=154)


def plan(dest, a, ly):
    s = Sheet(
        dest / PLAN,
        *PLAN_SIZE,
        "S-01" + "  主梁配筋图  " + "第 2 组原题",
        layout=ly,
        actual_size=True,
    )
    title(s, 1, a)
    sides(s, a)
    sections(s, a)
    shapes(s, a)
    schedule(s, a)
    s.finish()


def detail_n3(s):
    s.view_title(94, 14, "N3 横锚俯视图（正 z 侧）", "1:10")
    # 左端局部俯视。正 z 向上，N3 沿翼板横向伸展，平面投影为椭圆弧。
    x = 60
    X = lambda u: x + u / 10
    Y = lambda z: 103 - z / 10
    s.line(X(-180), 23, X(-180), 105, 0.25, INK, ly="conc")
    s.cl(x, 23, 106)
    s.line(40, 103, 151, 103, 0.13, SUB, (4, 1, 0.7, 1), "axis")
    for z in (100, 290, 430, 560, 700):
        s.line(X(-150), Y(z), 151, Y(z), 0.25, INK, ly="mesh")
    for u in [v for v in d.wing_x if v <= 900]:
        y0 = 23
        for xl, xr, yt, yb in [
            (70, 96, 26.4, 30.2),
            (75, 103, 37.0, 41),
            (81, 125, 54, 58),
            (117, 149, 64, 68),
            (87, 138, 81, 85),
        ]:
            if xl - 1 <= X(u) <= xr + 1:
                s.line(X(u), y0, X(u), yt, 0.25, INK, ly="mesh")
                y0 = yb
        if u == -86:
            s.line(X(u), y0, X(u), 97.0, 0.35, INK, ly="mesh")
            y0 = 101.0
        s.line(X(u), y0, X(u), 103, 0.35, INK, ly="mesh")
    s.line(X(d.u13), Y(765), X(d.u13), 103, 0.35, INK, ly="mesh")
    pts = [(X(u), Y(z)) for u, y, z in main(3, 1, 1)[:92]] + [(151, Y(d.z))]
    s.poly(pts, 0.35, INK, "slant")
    s.line(X(d.u13 / 2), Y(420), X(d.u13 / 2), Y(310), 0.35, INK, ly="slant")
    for u, z, label in [(0, 276.25, "Q"), (d.bends[0]["Ta"], d.z, "P")]:
        s.circle(X(u), Y(z), 0.78, 0.13, INK, WHITE, "barref")
        s.text(
            X(u) + (3 if label == "Q" else 0),
            Y(z) + (2.4 if label == "Q" else -2.8),
            label,
            2.5,
            col=INK,
        )
    s.cad_dx(X(-180), x, 110, 104, scale=10)
    s.cad_dx(x, X(900), 110, 104, "u 正向   100+110+90+6×100=900", scale=10)
    # 两个竖肢与 N1、N2 的竖向轴线实投影。
    for u, z0, r0, ly in [
        (-149, d.leg, 0.40, "stirrup"),
        (-44, d.leg, 0.40, "stirrup"),
        (d.xc - d.r1, d.z, 1.13, "rebar"),
        (d.xc - d.r2, d.z, 0.91, "rebar"),
    ]:
        s.circle(X(u), Y(z0), r0, 0, INK, INK, ly)
    s.lead((X(-149), Y(d.leg)), (44, 89.5), 50, "N8", 2.5, col=INK)
    s.cad_dy(Y(756.25), Y(276.25), 36.5, 42, scale=10)
    s.cad_dy(Y(276.25), Y(0), 36.5, 42, scale=10, dec=2)
    s.text(54, 20.8, "支座中心 u=0", 2.5, col=INK)
    s.text(110, 20.8, "N11  Φ12  端部变距，余 @100", 2.5, col=INK)
    s.lead((X(-25.1), Y(756.25)), (70, 30.2), 96, "N13  Φ22  通横向", col=INK)
    s.lead((x, Y(570)), (75, 41), 103, "N3  Φ22  向外横锚", col=INK)
    s.lead((X(d.u13 / 2), Y(370)), (81, 58), 125, "N3 与 N13 每面焊长 110", col=INK)
    s.lead((101, Y(290)), (117, 68), 149, "N12  纵向分布筋", col=INK)
    # 引线落在实际椭圆弧。取 z=83 的轴线点。
    s.lead(
        (X((237 - sqrt(237**2 - (276.25 - 83) ** 2)) / sqrt(2)), Y(83)),
        (87, 85),
        138,
        "弯弧在平面上的投影为椭圆弧",
        col=INK,
    )
    for j, txt in enumerate(
        [
            "N8 前两道 u=-149、-44，首排端内 u=51、146、220，竖肢 |z|=62。",
            "N3、N13 的 y 均为 41。上下两面各焊 110，范围 |z|=310～420。",
            "N11 位于 u=-86、100、210、300，继以 190×100 至 19300，右端镜像。",
        ]
    ):
        s.text(35, 115 + j * 5.6, txt, 2.5, "l", INK)
    # 真形的两个互相垂直的坐标方向为 (1,1,0)/√2 和 (0,0,1)。
    s.view_title(221, 14, "N3 上弯真形（斜向与横向）", "1:10")
    xo, yo = 183, 99
    r = 23.7
    Y = lambda z: yo - (z - d.z) / 10
    s.curve(
        [(xo, Y(756.25), 0), (xo, Y(276.25), tan(pi / 8)), (xo + r, yo, 0), (276, yo, 0)],
        0.35,
        INK,
        "slant",
    )
    s.line(xo, Y(276.25), xo, yo, 0.13, FINE, (2, 1), "hidden")
    s.line(xo, yo, xo + r, yo, 0.13, FINE, (2, 1), "hidden")
    s.line(xo, Y(276.25), xo + r + 4, Y(276.25), 0.13, SUB, (3, 0.8, 0.6, 0.8), "axis")
    s.line(xo + r, Y(276.25) - 4, xo + r, yo, 0.13, SUB, (3, 0.8, 0.6, 0.8), "axis")
    s.cad_dy(Y(756.25), Y(276.25), 173, xo, scale=10)
    s.cad_dy(Y(276.25), yo, 173, xo, scale=10)
    s.cad_dy(Y(756.25), yo, 166, xo, scale=10)
    s.cad_dx(xo, xo + r, 106, yo, scale=10)
    s.lead((xo + r - r / sqrt(2), yo - r + r / sqrt(2)), (216, 65.97), 244, "R237    90°", col=INK)
    s.text(186, Y(276.25) - 3.4, "Q", 2.5, col=INK)
    s.text(xo + r + 3.4, yo - 3, "P", 2.5, col=INK)
    s.text(xo + 2.5, yo + 2.6, "O", 2.5, col=INK)
    s.text(248, 95.8, "沿 45° 斜直段，下接 R237", 2.5, col=INK)
    s.text(190, 27.9, "N3 横锚放样坐标（u，y，z）", 3.5, "l", INK)
    for j, t in enumerate(
        [
            "O  (0, 41, 39.25)    理论交点",
            "P  (167.58, 208.58, 39.25)    斜直段切点",
            "Q  (0, 41, 276.25)    横直段切点",
            "端点  (0, 41, 756.25)",
        ]
    ):
        s.text(190, 35 + 6.2 * j, t, 2.5, "l", INK)
    for j, txt in enumerate(
        [
            "斜直段在纵剖面上为 45°，上弯转入横桥向，下弯在纵竖平面。",
            "同一根 N3 两端均朝同侧翼板，外伸 480，空间弯折处不得施焊。",
            "上弧长 372.28，下弧长 186.14，斜直段净长 1569.28。",
        ]
    ):
        s.text(162, 115 + j * 5.6, txt, 2.5, "l", INK)


def detail_hoop(s):
    cx = 346
    k = 4.0
    X = lambda z: cx + z / k
    Y = lambda y: 22 + y / k
    s.view_title(cx, 14, "N8 箍钩横断面投影（奇数道）", "1:4")
    for t in [-1, 1]:
        s.poly(
            [(X(100 * t), Y(190)), (X(100 * t), Y(160)), (X(210 * t), Y(160 - 110 * 80 / 950))],
            0.13,
            INK,
            "conc",
        )
    s.line(X(-210), Y(0), X(210), Y(0), 0.13, INK, ly="conc")
    s.cl(cx, 20, 68)
    for v in (-1, 1):
        s.circle(X(d.z * v), Y(d.top), 15.8 / k, 0, INK, INK, "rebar")
        s.circle(X(100 * v), Y(58.2), 4.65 / k, 0, INK, INK, "mesh")
        s.circle(X(d.zs(6) * v), Y(190), 3.5 / k, 0, INK, INK, "mesh")
    s.line(X(-210), Y(d.ytie), X(210), Y(d.ytie), 0.35, INK, ly="mesh")
    arm = [(u - 51, y, z) for u, y, z in hoop(51, 1)]
    for v, path in [(-1, arm), (1, list(reversed(arm)))]:
        s.poly(
            [(X(z), Y(y)) for _, y, z in path[:137]] + [(X(v * d.leg), Y(191))],
            0.35,
            INK,
            "stirrup",
        )
    s.lead((X(-d.z), Y(d.top)), (318, 45), 295, "N7  Φ28", 2.5, "r", INK)
    s.lead((X(-d.zs(6)), Y(190)), (311, 66.3), 295, "N9  Φ6", 2.5, "r", INK)
    s.lead((X(100), Y(58.2)), (379, 29.7), 402, "N12  Φ8", col=INK)
    s.lead((X(arm[0][2]), Y(arm[0][1])), (373, 52), 403, "两钩 135°，尾直 48", col=INK)
    s.cad_dx(X(-d.leg), X(d.leg), 72.3, Y(191), scale=4)
    s.text(300, 69.4, "-z", 2.5, col=INK)
    s.text(398, 69.4, "+z", 2.5, col=INK)
    s.view_title(cx, 77, "N8 钩头俯视（奇数道）", "1:4")
    Y = lambda u: 88 + u / k
    for zz in [-1, 1]:
        s.line(X(zz * d.z), 84, X(zz * d.z), 99, 0.35, INK, ly="rebar")
        s.circle(X(zz * d.leg), 88, 1, 0, INK, INK, "stirrup")
    s.line(X(-90), 88, X(92), 88, 0.13, SUB, (4, 1, 0.7, 1), "axis")
    for path in (arm, list(reversed(arm))):
        s.poly([(X(z), Y(u)) for u, _, z in path[:137]], 0.35, INK, "stirrup")
    s.poly(seq(X(d.leg), 88, 11, 180, 164), 0.13, SUB, "dim")
    s.text(345, 96.8, "16°", 2.5, col=INK)
    s.text(378, 86, "向跨中", 2.5, "l", INK)
    s.line(375, 84, 375, 96, 0.13, AUX, ly="dim")
    s.arrow(375, 96, 90, 2, INK)
    s.text(310, 86.1, "-z 钩", 2.5, col=INK)
    s.text(366, 85.1, "+z 钩", 2.5, col=INK)
    for j, txt in enumerate(
        [
            "中心线 R22.75，弯曲内径 37.5。两竖肢轴线 |z|=62。",
            "从左端起，奇数道 +z 钩向跨中转 16°，偶数道换 -z 钩。",
            "跨中第 91 道向 +u 转钩。上包 N7，底部圆角包 N1。",
            "上、下圆弧极值 y=63.25、1469.25，竖肢直长 1360.5。",
            "侧筋绑于竖肢外侧，N9、N10 均为 |z|=69.5。",
        ]
    ):
        s.text(291, 103.8 + j * 5.6, txt, 2.5, "l", INK, limit=113)


def detail_end(s):
    s.view_title(90, 137, "N1、N2 端弯立面（中段断开）", "1:5")
    x = 77
    X = lambda u: x + u / 5

    def Y(y):
        return 145 + y / 5 if y <= 240 else 236 + (y - d.h) / 5

    # 断开重复段，留出 4.5 mm 空档。切口水平，端面竖直。
    for y in (145, 236):
        s.line(X(-180), y, X(320), y, 0.25, INK, ly="conc")
    for y in (191, 195.5):
        s.poly(
            [(39.5, y), (92, y), (93.5, y - 1.1), (95, y + 1.1), (96.5, y), (142.5, y)],
            0.13,
            INK,
            "dim",
        )
    for y1, y2 in ((145, 191), (195.5, 236)):
        s.line(X(-180), y1, X(-180), y2, 0.25, INK, ly="conc")
        s.zigzag(X(320), y1, y2, INK)
        s.cl(x, y1 - (2 if y1 == 145 else 0), y2 + (8 if y2 == 236 else 0), 0.13, SUB)
    s.line(X(-151), Y(d.top), X(320), Y(d.top), 0.35, INK, ly="rebar")
    # 虚示 N7 的实际外缘和端筋的平切面。
    for dep in (70.2, 101.8):
        s.line(X(-151), Y(dep), X(14), Y(dep), 0.13, FINE, (1, 0.5), "hidden")
    for xx, rr in [(-111.1, 17.9), (-79, 14.2)]:
        s.poly(
            [
                (X(xx - rr), Y(140)),
                (X(xx - rr), Y(d.endtop)),
                (X(xx + rr), Y(d.endtop)),
                (X(xx + rr), Y(140)),
            ],
            0.13,
            SUB,
            "hidden",
        )
    for i, r in enumerate([d.r1, d.r2], 1):
        x0 = X(d.xc - r)
        s.line(x0, Y(d.endtop), x0, 191, 0.35, INK, ly="rebar")
        s.curve(
            [
                (x0, 195.5, 0),
                (x0, Y(d.yc), tan(pi / 8)),
                (X(d.xc), Y(d.Y[i - 1]), 0),
                (X(320), Y(d.Y[i - 1]), 0),
            ],
            0.35,
            INK,
            "rebar",
        )
    s.cad_dy(145, Y(d.top), 36.5, 41, scale=5)
    s.cad_dy(Y(d.Y[0]), 236, 145, 141, scale=5, dec=1, side=-1)
    s.cad_dx(X(-180), x, 243, 236, scale=5)
    s.cad_dx(X(-111.1), x, 178.5, 173.5, scale=5, dec=1)
    s.cad_dx(X(-79), x, 186, 183, scale=5)
    s.lead((X(150), Y(d.top)), (116, 155), 136, "N7  Φ28", col=INK)
    s.lead((X(-79), Y(d.endtop)), (85, 172), 132, "齐顶 y=101.8，端头绑牢", col=INK)
    s.lead((X(d.xc - d.r2), Y(1325)), (85, 202), 122, "N2   R77.5", col=INK)
    s.lead((X(d.xc - 0.8 * d.r1), Y(d.yc + 0.6 * d.r1)), (85, 211), 122, "N1   R109.6", col=INK)
    s.lead((X(d.xc), Y(d.Y[0])), (88, 232.5), 132, "水平段切点 u=-1.5", col=INK)
    s.text(115, 241.8, "向跨中  u", 2.5, col=INK)
    s.line(90, 241.8, 104, 241.8, 0.13, INK, ly="axis")
    s.arrow(104, 241.8, 0, 2, INK)


def detail_tables(s):
    rows = [
        [
            "钢筋",
            "轴线 R",
            "上折 U",
            "梁轴交点 C",
            "下折 B",
            "斜段起点 u",
            "斜段终点 u",
            "下切 T",
            "上直段位置",
            "中段长",
        ]
    ]
    for i, v in enumerate(d.bends):
        rows.append(
            [v["id"], int(v["R"])]
            + [num(v[k]) for k in ("U", "C", "B", "Ta", "Tb", "T")]
            + [
                (
                    "|z|=276.25～756.25"
                    if i == 0
                    else f"u={v['anchor']:.2f}～{v['U'] - v['cut']:.2f}"
                ),
                num(v["midL"]),
            ]
        )
    s.view_title(279, 137, "1/2 主筋弯折控制坐标（单位 mm）")
    grid(s, 153, 144, [17, 18, 20, 24, 24, 26, 26, 24, 45, 27], [6.7] * 5, rows, font=2.68)
    s.text(
        153,
        181.6,
        "U、B 取相邻直线延长线交点，C 对应 y=750。斜段起讫按 u 递增列出。N3 的 U 指纵剖面上端投影，按真形图弯制。",
        2.53,
        "l",
        INK,
    )
    s.view_title(208, 189, "骨架焊位（每面净长）")
    weld = [["相邻钢筋", "下弯直段 u", "上弯直段", "长度 下 / 上"]]
    for r in d.bends:
        t = r["T"]
        l = 125 if r["i"] == 3 else 160
        a = r["U"] - r["cut"]
        weld.append(
            [
                r["id"] + " / N" + str(r["i"] - 1),
                f"{t:.1f}～{t + l:.1f}",
                "N13  见俯视" if r["i"] == 3 else f"{a - 160:.1f}～{a:.1f}",
                f"{l} / " + ("110" if r["i"] == 3 else "160"),
            ]
        )
    grid(s, 153, 196, [23, 33, 33, 23], [6.3] * 5, weld, font=2.37)
    s.text(153, 231.1, "下弯贴相邻下排，上弯 N4～N6 贴 N7。两端对称。", 2.41, "l", INK)
    s.text(
        153,
        237.1,
        "短缝中心 u 首点自下而上 487.5、1737.5、3112.5、4112.5、4862.5。",
        2.41,
        "l",
        INK,
    )
    s.text(
        153,
        243.1,
        "各排按 875 至半跨，每面 2.5d。先焊后装箍，详见计算书及 3D-WELD。",
        2.41,
        "l",
        INK,
    )
    s.view_title(338, 189, "骨架与翼板放样表")
    rows = [
        ["编号", "沿梁或断面位置", "定位尺寸 / mm"],
        ["N1～N6", "自底向上轴距梁底", "53.50 / 85.60 / 112.35 / 142.80 / 178.60 / 214.40"],
        ["N7、N4～N6", "架立筋、上直段", "|z|=39.25     y=86 / 119.7"],
        ["N8", "半跨定位，u 起于 -149", "105 + 2×95 + 74 + 26×80 + 60×125"],
        ["N9、N10", "腹板两侧，每侧计", "9Φ6@130 通长，每端另插 9Φ6@130"],
        ["N11、N12", "从顶面向下 y", "横筋 46.60，纵筋 58.20"],
        ["N12", "每侧 |z| 由内向外", "100 / 290 / 430 / 560 / 700 / 850 / 920"],
        ["N13", "每个支座 1 根", "u = -25.1 / 19625.1，y = 41，|z| ≤ 765"],
    ]
    grid(s, 270, 196, [25, 42, 70], [6.26] * 8, rows, font=2.34)


def detail(path, ly):
    s = Sheet(path, *PLAN_SIZE, "S-02  梁端及骨架放样详图", layout=ly, actual_size=True)
    title(s, 2)
    detail_n3(s)
    detail_hoop(s)
    detail_end(s)
    detail_tables(s)
    for y in (131.5, 249.5):
        s.line(34, y, 406, y, 0.13, SUB, ly="border")
    for x in (155.5, 284.5):
        s.line(x, 14, x, 128, 0.13, SUB, ly="border")
    s.line(149.5, 135.5, 149.5, 246, 0.13, SUB, ly="border")
    s.text(34, 255, "注", 3.5, "l", INK, True)
    for i, txt in enumerate(
        [
            "1.  尺寸均为毫米，详 S-01。左支点 u=0，左端面 u=-180，右端取 19600-u。",
            "2.  y 自顶向下，z 自腹板中心横量。两片骨架 |z|=39.25。N3 转向两翼与 N13 贴焊。",
            "3.  整根定尺。先试拼和焊接检验，自下而上双面分层对称跳焊，再装箍绑扎。",
            "4.  N1、N2 端肢各在 y=340、740、1140 贴焊，轴位 u=-93.2，双面各 80。",
            "5.  u=460、1340、1740、2220 处短焊缝与箍肢重叠。右表按接触线居中，供试拼。",
            "6.  接触线外包与 N8 最近 0.75。实测焊缝、肋高及轴位，平行净距目标 ≥20.3。",
        ]
    ):
        s.text(40, 255 + 5.55 * i, txt, 2.5, "l", INK, limit=150)
    s.view_title(249, 254.5, "焊缝试拼范围（单位 mm）")
    grid(
        s,
        194,
        261.5,
        [27, 27, 23, 31],
        [4.6] * 5,
        [
            ["部位", "横断尺寸", "接触线数", "最近钢筋及净隙"],
            ["端肢短缝", "36×28 (z,u)", "12", "N9     8.75"],
            ["纵向短缝", "36×28 (z,y)", "168", "N8     0.75"],
            ["纵向长缝", "36×28 (z,y)", "28", "N8     0.75"],
            ["N3 / N13", "22×28 (u,y)", "4", "N12     5.85"],
        ],
        font=2.5,
    )
    s.finish()


def model(doc, a):
    """模型以左支点为纵向 0；主立面、实体放样轴线和可量取的平面大样分区摆放。"""
    p = a["p"]
    m = doc.modelspace()

    def text_(x, y, label, size=62):
        m.add_text(
            label, height=size, dxfattribs={**attr("text", 0.18), "style": "CHINESE"}
        ).set_placement((x, y), align=TA.MIDDLE_CENTER)

    def line_(x, y, X, Y, ly="conc", lw=0.28):
        m.add_line((x, y), (X, Y), dxfattribs=attr(ly, lw, ltscale=22))

    def dimx(x, y, X, base, *, value=None):
        over = {
            "dimtxt": 65,
            "dimasz": 48,
            "dimdsep": ord("."),
            "dimdec": 2,
            "dimexe": 27,
            "dimexo": 20,
            "dimgap": 14,
            "dimlfac": 1.0,
        }
        obj = m.add_linear_dim(
            base=((x + X) / 2, base),
            p1=(x, y),
            p2=(X, y),
            text="<>" if value is None else value,
            dimstyle="TBEAM_MM",
            override=over,
            dxfattribs=attr("dim", 0.15),
        )
        obj.render()

    class ModelCurve:
        def __init__(self, y):
            self.y = y

        def curve(self, pts, wt, col, ly):
            m.add_lwpolyline(
                [(u, self.y - v, q) for u, v, q in pts], format="xyb", dxfattribs=attr(ly, wt)
            )

    text_(
        9800,
        3270,
        "钢筋混凝土简支 T 梁    " + "第 2 组原题" + "    " + str(p["grade"]) + "    1:1    单位 mm",
        113,
    )
    text_(
        9800, 2970, "S-01 主梁配筋图与 S-02 放样详图均在布局内     轴线三维模型位于本立面上方", 77
    )
    m.add_lwpolyline(
        [(-180, 0), (19780, 0), (19780, 1500), (-180, 1500)],
        close=True,
        dxfattribs=attr("conc", 0.35),
    )
    line_(-180, 1500 - p["edge"], 19780, 1500 - p["edge"])
    line_(-180, 1340, 19780, 1340, "hidden", 0.16)
    for pos in (0, 4900, 9800, 14700, 19600):
        line_(pos, -320, pos, 1750, "axis", 0.15)
    for y in d.side_y:
        line_(-153, d.h - y, 19753, d.h - y, "mesh", 0.16)
    for ht in d.extra_y:
        line_(-153, d.h - ht, d.endshort, d.h - ht, "mesh", 0.16)
        line_(19600 - d.endshort, d.h - ht, 19753, d.h - ht, "mesh", 0.16)
    for u in d.ties:
        line_(u, 30.75, u, 1436.75, "stirrup", 0.16)
    for u in d.wing_x:
        m.add_circle((u, 1500 - d.ytie), d.OD[12] / 2, dxfattribs=attr("mesh", 0.17))
    for i in range(1, 8):
        axial(ModelCurve(1500), i, 0, 0, 1, wt=0.48, whole=True)
    dimx(-180, 1500, 19780, 2310)
    dimx(0, 1500, 19600, 2020)
    for l, r, label in [
        (-180, 220, "31+105+2×95+74=400"),
        (220, 2300, "26×80=2080"),
        (2300, 17300, "120×125=15000"),
        (17300, 19380, "26×80=2080"),
        (19380, 19780, "400"),
    ]:
        dimx(l, 0, r, -350 if r - l > 400 else -570, value=label)
    # 同区绘轴线加工大样，每根主筋为具有圆弧凸度的可编辑 LWPOLYLINE。
    for i in range(1, 8):
        y = -960 - (i - 1) * 2000
        r = g["steel"]["rows"][i - 1]
        axial(ModelCurve(y), i, 0, 0, 1, wt=0.55, whole=True)
        text_(
            9800,
            y - (d.Y[i - 1] if i <= 6 else d.top) + 172,
            f"2N{i}   Φ{r['d']}    L={r['length']:.2f}",
            81,
        )
    for x, u, st in [
        (22400, 0, "1-1 支座"),
        (25400, 4900, "2-2 四分点"),
        (28400, 9800, "3-3 跨中"),
    ]:
        m.add_lwpolyline(
            [(w, -v) for w, v in tpoints(x, -1500, 1, p["edge"])],
            close=True,
            dxfattribs=attr("conc", 0.35),
        )
        for si in [-1, 1]:
            for i in list(range(d.layers(u))) + [6]:
                m.add_circle(
                    (x + d.z * si, d.h - (d.Y[i] if i < 6 else d.top)),
                    d.OD[(d.D + [28])[i]] / 2,
                    dxfattribs=attr("rebar", 0.35),
                )
            for y in d.side_y + (d.extra_y if u == 0 else []):
                dia = 6
                m.add_circle(
                    (x + d.zs(dia) * si, 1500 - y), d.OD[dia] / 2, dxfattribs=attr("mesh", 0.2)
                )
            for z in a["det"]["zs"]:
                m.add_circle(
                    (x + si * z, 1500 - d.ydeck), d.OD[8] / 2, dxfattribs=attr("mesh", 0.2)
                )
            if u == 0:
                line_(x + si * 276.25, 1459, x + si * 756.25, 1459, "slant", 0.55)
        m.add_lwpolyline(
            [(x + z, d.h - y) for _, y, z in hoop(u, 2)], dxfattribs=attr("stirrup", 0.3)
        )
        line_(x - 1020, 1500 - d.ytie, x + 1020, 1500 - d.ytie, "mesh", 0.28)
        text_(x, -310, st, 82)
        dimx(x - 1050, 1500, x + 1050, 1770)
    # 三维放样。单位换算 X=u, Y=5600+z, Z=1500-y。每一实际钢筋一条 POLYLINE3D。
    doc.appids.add("TBEAM")
    for no in range(1, 14):
        doc.layers.add(
            f"3D-N{no:02d}",
            color=[1, 2, 4, 6, 3, 5, 140, 8, 73, 80, 34, 42, 11][no - 1],
            lineweight=25,
        )
    doc.layers.add("3D-FORM", color=9, lineweight=15)
    doc.layers.add("3D-WELD", color=30, lineweight=50)
    # 量规是试拼工具，独立于钢筋和焊缝，初始隐藏且不出图。
    gauges = doc.layers.add("3D-PROBE", color=4, lineweight=15)
    gauges.dxf.plot = 0
    gauges.off()
    access = a["spatial"]["probe"]
    for index, x in enumerate(access["axes"], 1):
        axis = m.add_line(
            (x, 5600, d.h), (x, 5600, d.h - access["depth"]), dxfattribs={"layer": "3D-PROBE"}
        )
        axis.set_xdata(
            "TBEAM", [(1070, index), (1040, access["diameter"]), (1040, access["allowance"])]
        )
    for kind, pair, a0, b0 in d.seam_paths():
        seam = m.add_line(a0, b0, dxfattribs={"layer": "3D-WELD"})
        seam.set_xdata(
            "TBEAM",
            [(1000, kind), (1000, pair), (1040, 2.0), *((1040, v) for v in d.weld_pad(pair, kind))],
        )
    for i, key, od, pts in paths(2.5, True):
        entity = m.add_polyline3d(
            [(u, 5600 + z, 1500 - y) for u, y, z in pts], dxfattribs={"layer": f"3D-N{i:02d}"}
        )
        entity.set_xdata(
            "TBEAM",
            [
                (1000, "N" + str(i)),
                (1000, str(key)),
                (1040, od),
                (1040, g["steel"]["rows"][i - 1]["length"]),
            ],
        )
    shape = tpoints(5600, -1500, 1, p["edge"])
    for x in [-180, 19780]:
        m.add_polyline3d(
            [(x, z, -v) for z, v in shape], close=True, dxfattribs={"layer": "3D-FORM"}
        )
    for z, v in shape:
        m.add_line((-180, z, -v), (19780, z, -v), dxfattribs={"layer": "3D-FORM"})
    text_(
        9800, 7280, "三维放样    X=u，Y=5600+z，Z=1500-y    分层 3D-N01 至 3D-N13    可逐根选择", 92
    )
    text_(9800, 6950, "3D-WELD 标明双面焊接触线，R 段按 2.5° 离散，精确下料见 S-01、S-02", 70)
    m.dxf_layout.dxf.extmin = (-620, -14100, 0)
    m.dxf_layout.dxf.extmax = (30000, 7700, 1500)
    doc.set_modelspace_vport(height=23700, center=(14600, -3100))


def publish(dest, a):
    dest.mkdir(parents=True, exist_ok=True)
    graph(dest, a)
    writing_sheets(dest, a)
    doc, ly = paperdoc()
    plan(dest, a, ly)
    sheet = doc.layouts.new("S-02 A3")
    sheet.page_setup(size=PLAN_SIZE, margins=(0, 0, 0, 0), units="mm", scale=(1, 1), name="ISO_A3")
    for vp in sheet.query("VIEWPORT"):
        vp.dxf.layer = "DEFPOINTS"
    detail(dest / DETAIL, sheet)
    model(doc, a)
    doc.layouts.set_active_layout("S-01 A3")
    doc.header["$TILEMODE"] = 0
    doc.saveas(dest / CAD)


def all_drawings(folder=out):
    import figures

    figures.build()
    publish(folder, db["A"])


if __name__ == "__main__":
    all_drawings()
