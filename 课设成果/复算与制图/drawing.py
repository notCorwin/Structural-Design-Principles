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


def axial(s, i, x, y, sc, *, wt=0.48, col=INK, ly=None, whole=False, stop=None, start_depth=None):
    """有真实凸度的钢筋纵投影。N3 的空间圆弧在纵剖面上投成一段直线。"""
    if ly is None:
        ly = "rebar" if i <= 2 or i == 7 else "slant"
    if i <= 2:
        r = (d.r1, d.r2)[i - 1]
        top = d.endtop if start_depth is None else start_depth
        left = [(d.xc - r, top, 0), (d.xc - r, d.yc, tan(pi / 8)), (d.xc, d.Y[i - 1], 0)]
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


# 仅右下图签按样纸的 60% 等比绘制，以右下角为基点。
STAMP_SCALE = 0.60


def stamp_x(x):
    return 409 - (409 - x) * STAMP_SCALE


def stamp_y(y):
    return 286 - (286 - y) * STAMP_SCALE


def drafting_form(s):
    """横向 A3 样纸。固定线格和表头共用独立图层，预印纸可关闭该层。"""

    def line(x, y, u, v):
        s.line(x, y, u, v, 0.13, INK, ly="border")

    def label(x, y, name, size=3.5):
        s.text(x, y, name, size, col=INK, ly="border")

    # 纸边细框、内粗框、左上留空栏。
    s.rect(3, 3, 414, 291, 0.13, INK, ly="border")
    s.rect(38, 11, 371, 275, 0.7, INK, ly="border")
    line(38, 24.5, 126, 24.5)
    line(126, 11, 126, 24.5)
    # 左侧登记栏，下半行留待填写。
    for y in (212, 218, 224, 231.5, 237.5, 244.5, 251, 258, 264, 271.5, 278, 286):
        line(3, y, 38, y)
    for y, name in (
        (215, "借（通）用件登记"),
        (221, "描　　　图"),
        (234.5, "描　　　校"),
        (247.75, "旧底图总号"),
        (261, "签　　　字"),
        (274.75, "日　　　期"),
    ):
        label(20.5, y, name)

    def rule(x, y, u, v):
        line(stamp_x(x), stamp_y(y), stamp_x(u), stamp_y(v))

    def caption(x, y, name):
        label(stamp_x(x), stamp_y(y), name, 2.5)

    # 图签上部有四行更改记录；下部的签字和日期格独立。
    rule(155, 223, 409, 223)
    for x in (155, 242, 332):
        rule(x, 223, x, 286)
    for x in (166, 177, 203, 224.5):
        rule(x, 223, x, 253)
    # 更改栏表头留 4.2 mm 行高，容纳 CAD 仿宋的上下笔画。
    for y in (228.75, 234.5, 240.25, 246):
        rule(155, y, 242, y)
    for x, name in (
        (160.5, "标记"),
        (171.5, "处数"),
        (190, "更改文件号"),
        (213.75, "签　字"),
        (233.25, "日　期"),
    ):
        caption(x, 249.5, name)
    for x in (177, 198.5, 220):
        rule(x, 253, x, 286)
    for y in (253, 261.5, 277.5):
        rule(155, y, 332, y)
    rule(155, 269.5, 242, 269.5)
    for y, name in ((257.25, "设　计"), (265.5, "校　对"), (273.5, "审　核"), (281.75, "工　艺")):
        caption(166, y, name)
    for y, name in ((257.25, "标准化"), (265.5, "批　准"), (281.75, "日　期")):
        caption(209.25, y, name)
    # 中栏下部为图样标记、重量、比例及张次；右栏分三格。
    for x in (253.25, 264.5, 276):
        rule(x, 261.5, x, 277.5)
    rule(287.5, 253, 287.5, 286)
    rule(309.5, 253, 309.5, 277.5)
    for x, name in ((264.75, "图　样　标　记"), (298.5, "重　量"), (320.75, "比　例")):
        caption(x, 257.25, name)
    for x, name in ((250, "共"), (279.5, "张"), (295, "第"), (324.5, "张")):
        caption(x, 281.75, name)
    for y in (244.5, 266):
        rule(332, y, 409, y)


def title(s, which):
    drafting_form(s)

    def field(x, y, name, size=3.5):
        s.text(
            stamp_x(x), stamp_y(y), name, size, col=INK, ly="title", limit=42 if x > 332 else None
        )

    field(287, 229, f"{info.school}　{info.department}", 3.5)
    field(287, 238, info.className)
    field(287, 246.5, f"{info.name}　{info.student}")
    field(370.5, 229.6, info.course)
    field(370.5, 238, "钢筋混凝土简支 T 梁")
    field(370.5, 251.5, "主梁配筋图" if which == 1 else "梁端及骨架放样详图", 5)
    field(
        370.5, 261, f"第 {info.group} 组原题    {info.concrete}    {info.main}    {info.tie}", 2.5
    )
    field(370.5, 276, f"S-{which:02d}", 5)
    field(231, 281.75, info.date, 2.5)
    field(320.75, 269.5, "见各图")
    field(264.75, 281.75, "2")
    field(309.75, 281.75, str(which))


def transverse(s, x, y, front=True):
    """钢筋向阅图者转折画实心圆点，背向画叉。"""
    if front:
        s.circle(x, y, 0.76, 0, INK, INK, "slant")
    else:
        for k in (-0.83, 0.83):
            s.line(x - 0.83, y - k, x + 0.83, y + k, 0.35, INK, ly="slant")


class BeamViews:
    """S-01 第一角投影。u 自左支座向跨中，y 自梁顶向下，z 向远侧翼缘。"""

    scale = 50
    top = 37.5
    left = 50
    plan_axis = 109
    cuts = ((0, 278, "支座"), (d.H / 2, 328, "四分点"), (d.H, 378, "跨中"))

    def x(self, u):
        return self.left + (u + d.a) / self.scale

    def y(self, depth):
        return self.top + depth / self.scale

    def plan_y(self, z):
        return self.plan_axis - z / self.scale

    @property
    def ratio(self):
        return f"1:{self.scale}"


def elevation(s, v):
    X, Y, sc = v.x, v.y, v.scale
    left, x, right = X(-d.a), X(0), X(d.H)
    y, bot = Y(0), Y(d.h)
    s.view_title(185, 17, "1/2 主梁模板及纵剖面配筋图（箍筋、腹板筋）", v.ratio)
    s.cad_dx(left, right, 27.0, y, f"{d.L0 / 2:g}（全长 {d.L0}，右半跨对称）", scale=sc)
    s.cad_dx(x, right, 31.2, y, f"{d.H:g}（计算跨径 {d.L}）", scale=sc)
    s.cad_dx(left, x, 31.2, y, scale=sc, outside=True, tx=46.5, shared_right=True)
    s.cad_dy(y, bot, 43.8, left, scale=sc)
    s.rect(left, y, right - left, bot - y, 0.13, INK, ly="conc")
    s.line(left, Y(d.edge0), right, Y(d.edge0), 0.13, SUB, ly="conc")
    # 支座外两道与跨中共用箍单独标注。端部两道俯视按 1:10 示于 S-02。
    for u in d.one_ties[2:-1]:
        s.line(X(u), Y(d.top), X(u), Y(d.Y[0]), 0.35, INK, ly="stirrup")
    for ht in d.side_y + d.extra_y:
        end = X(d.endshort) if ht in d.extra_y else right
        s.line(X(27 - d.a), Y(ht), end, Y(ht), 0.35, INK, ly="mesh")
    for i, (u, _, _) in enumerate(v.cuts, 1):
        # 四分点距最近箍筋仅 25 mm，断面位置由轮廓外的成对剖切线确定。
        if u in (0, d.H):
            s.cl(X(u), y - 5, bot + 5.6, 0.13, FINE)
        s.cut_mark(X(u), y, bot, str(i), -1 if u == d.H else 1)
    s.sym_mark(right, y - 1.65, bot + 1.65)
    for pt, xx, dx, tx in [
        ((X(700), Y(d.extra_y[0])), 72, 29, "36N10  Φ6@130  端部"),
        ((X(3425), Y(470)), 126, 18, "181N8  φ8"),
        ((X(5540), Y(d.side_y[2])), 172, 28, "18N9  Φ6@130  通长"),
    ]:
        s.lead(pt, (xx, y - 1.9), xx + dx, tx, 2.5, col=INK)
    s.text(225, y - 2.65, "跨中共用一道箍", 2.5, col=INK)
    s.cad_dx(X(220), X(d.split), 74.1, bot, "26×80=2080", scale=sc)
    s.cad_dx(X(d.split), right, 74.1, bot, "60×125=7500", scale=sc)
    s.cad_dx(left, X(220), 74.1, bot, "400", scale=sc, outside=True, tx=46.3, shared_right=True)
    s.text(42, 77.85, "端部 400 = 31 + 105 + 2×95 + 74，支座外两道箍见 S-02", 2.5, "l", INK)


def deck_bars(full):
    """从同一套放样轴线取得翼板横、纵筋及支点横筋的平面投影。"""
    for no, _, _, pts in paths(2.5, full):
        if no in (11, 12, 13):
            (u, _, z), (end, _, other) = pts
            yield no, u, z, end, other


def top_view(s, v):
    X, Y, sc = v.x, v.plan_y, v.scale
    left, right = X(-d.a), X(d.H)
    top, bottom = Y(d.bi / 2), Y(-d.bi / 2)
    s.view_title((left + right) / 2, 77.85, "1/2 主梁俯视图（翼板配筋）", v.ratio)
    s.rect(left, top, right - left, bottom - top, 0.13, INK, ly="conc")
    # N12 的最内两根与腹板两边在俯视图中重合。密集的 N13 与 N3 在 S-02 放大。
    for no, u, z, end, other in deck_bars(False):
        if no != 13:
            s.line(X(u), Y(z), X(end), Y(other), 0.35, INK, ly="mesh")
    s.line(left - 2, Y(0), right + 2, Y(0), 0.13, FINE, (4, 1, 0.7, 1), "axis")
    for i, (u, _, _) in enumerate(v.cuts, 1):
        # 与跨中、四分点重合的横筋画实线，轴线在轮廓外延长。
        if u in d.wing_x:
            s.cl(X(u), top - 4.8, top, col=FINE)
            s.cl(X(u), bottom, bottom + 4.8, col=FINE)
        else:
            s.cl(X(u), top - 4.8, bottom + 4.8, col=FINE)
        s.cut_mark(X(u), top, bottom, str(i), -1 if u == d.H else 1)
    s.sym_mark(right, top - 1.65, bottom + 1.65)
    s.cad_dy(top, bottom, 43.8, left, scale=sc)
    for (u, _, _), (end, _, _) in zip(v.cuts, v.cuts[1:]):
        s.cad_dx(X(u), X(end), 136.8, bottom, scale=sc)
    s.lead((X(1200), Y(760)), (83, 86.3), 114, "197N11  Φ12", col=INK)
    s.lead((X(6750), Y(850)), (198, 86.3), 228, "14N12  Φ8", col=INK)
    s.text(42, 140.6, "N11 端距 94+186+110+90，余 @100。N3 横锚和 N13 详 S-02。", 2.5, "l", INK)
    s.text(249, 140.6, "内侧两根 N12 与腹板边线重合", 2.5, "r", INK)


def main_detail(s, v):
    # 独立的 1:25 放大详图。断口设在最后一排下切点以后，不参与主视图投影。
    left = v.left
    sc = 25
    x = left + d.a / sc
    y = 147.5
    bot = y + d.h / sc
    ca, cb = 4450, 9550
    cut1 = x + ca / sc
    right = v.x(d.H)
    cut2 = right - (d.H - cb) / sc
    s.view_title((left + right) / 2, 140.6, "1/2 主受力钢筋及弯起位置放大图（中段断开）", "1:25")
    s.cad_dy(y, bot, 43.8, left, scale=sc)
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
    s.text(232, y + 11, "2N7  Φ28   N4～N6 上直段贴焊于 N7", 2.5, "r", INK)
    s.text(232, y + 17, "N3～N6 斜直段与水平线成 45°，弯曲内径 20d+12", 2.5, "r", INK)
    s.text(232, y + 23, f"断开 u={ca}～{cb}", 2.5, "r", INK)
    s.text(63, y + 42, "B 为理论下折点", 2.5, "l", INK)
    s.text(63, y + 48, "N1～N7 均为整根", 2.5, "l", INK)
    s.text(63, y + 54, "N3 示近侧，远侧投影重合", 2.5, "l", INK)
    u0 = 0
    for u in [r["B"] for r in d.bends]:
        s.cad_dx(X(u0), X(u), bot + 6, bot, scale=sc, dec=2)
        u0 = u
    # 断开段的实际尺寸用 CAD 线性系数换算，字面与几何测量等价。
    s.cad_dx(X(u0), right, bot + 6, bot, scale=(d.H - u0) / (right - X(u0)), dec=1)
    s.cad_dx(x, right, bot + 10.5, bot + 6, scale=d.H / (right - x))


def sections(s, a, v):
    sc = v.scale
    # 横断面和纵剖面共用 Y。平面图中顺桥向朝右，横断面中远侧翼缘朝右。
    Y = v.y
    top, bot = Y(0), Y(d.h)
    s.text(328, 23.7, "翼板横筋见俯视图，圈内配筋见同号局部图。", 2.5, col=INK)
    for k, (u, cx, title_) in enumerate(v.cuts):
        X = lambda z, cx=cx: cx + z / sc
        s.view_title(cx, 17, title_, v.ratio, section=str(k + 1))
        s.poly(tpoints(cx, top, sc, d.edge0), 0.13, INK, "conc", True)
        s.cl(cx, top - 1.5, bot + 1.6, 0.13, FINE)
        s.cad_dx(X(-d.bi / 2), X(d.bi / 2), 31.2, top, scale=sc)
        if k == 0:
            s.cad_dy(top, bot, 253, X(-d.bi / 2), scale=sc, side=1, tx=255)
            s.line(253, bot, X(-d.b / 2), bot, 0.13, SUB, ly="dim")
        elif k == 2:
            s.cad_dy(
                top, Y(d.edge0), 404, X(d.bi / 2), scale=sc, ty=top + 6, tx=404, rot=0, outside=True
            )
            s.line(X(-d.b / 2), Y(d.root), 359, Y(d.root), 0.13, SUB, ly="dim")
            s.cad_dy(
                top,
                Y(d.root),
                362,
                X(-d.b / 2),
                scale=sc,
                ty=top + 7.3,
                tx=362,
                rot=0,
                outside=True,
                ext=False,
            )
        # 1:50 断面仅示切到的纵筋；密集的梁底主筋与箍肢按 1:10 另示。
        for sign in (-1, 1):
            s.circle(X(sign * d.z), Y(d.top), 0.40, 0, INK, INK, "rebar")
            for dep in d.side_y + (d.extra_y if k == 0 else []):
                if dep < 1240:
                    s.circle(X(sign * d.zs(6)), Y(dep), 0.28, 0, INK, INK, "mesh")
            for z0 in a["det"]["zs"]:
                s.circle(X(sign * z0), Y(d.ydeck), 0.32, 0, INK, INK, "mesh")
        s.lead((X(430), Y(d.ydeck)), (cx + 13, 47), cx + 22, "N12", col=INK)
        s.lead((X(-d.z), Y(d.top)), (cx - 8, 52), cx - 20, "N7 Φ28", 2.5, "r", INK)
        s.lead(
            (X(d.zs(6)), Y(710)),
            (cx + 8, 55),
            cx + 22,
            "N9、N10" if k == 0 else "N9 Φ6",
            col=INK,
        )
        rad = 4.0
        s.circle(cx, Y(1370), rad, 0.13, INK, ly="barref")
        s.lead((cx - rad, Y(1370)), (cx - 11, 63.8), cx - 23, f"局部 {k + 1}", 2.5, "r", INK)
        s.cad_dx(X(-d.b / 2), X(d.b / 2), 72.5, bot, scale=sc, outside=True, tx=cx + 8.8, ty=70.9)
        bottom_detail(s, k, cx, u)


def bottom_detail(s, k, cx, u):
    s.view_title(cx, 76.4, "梁底局部 " + str(k + 1), "1:10")
    y = 82.6
    X = lambda z: cx + z / 10
    Y = lambda de: y + (de - 1240) / 10
    s.poly([(X(-100), y), (X(-100), Y(1500)), (X(100), Y(1500)), (X(100), y)], 0.13, INK, "conc")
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
        s.cad_dx(X(li), X(ri), 112.95, Y(1500), scale=10, dec=2 if abs(li - ri) < 70 else 1)
    if k == 0:
        s.cad_dy(Y(d.Y[0]), Y(1500), cx + 14.7, cx + 10, scale=10, dec=1, side=1)
        s.lead((X(-d.zs(6)), Y(1295)), (cx - 16, 89.9), cx - 23, "N10", 2.5, "r", INK)
        s.lead((X(-d.leg), Y(1410)), (cx - 16, 96.6), cx - 23, "N8", 2.5, "r", INK)
    elif k == 1:
        s.cad_dy(Y(d.Y[-1]), Y(d.Y[0]), cx - 15, cx - 10, scale=10, dec=1)
        s.lead((X(d.leg), Y(1340)), (cx + 16, 93.6), cx + 23, "N8", 2.5, col=INK)
    else:
        for j, dep in enumerate(d.Y):
            s.line(X(d.z) + 0.87, Y(dep), cx + 13, Y(dep), 0.13, SUB, ly="dim")
            s.text(cx + 13.6, Y(dep), f"2N{j + 1} Φ{d.D[j]}", 2.5, "l", INK)
    s.text(cx, 116.6, ("2Φ32 + 2Φ25" if k == 0 else "8Φ32 + 2Φ25 + 2Φ22"), 2.5, col=INK)


def shapes(s, v):
    x, right, sc = v.x(0), v.x(d.H), v.scale
    s.view_title(85, 222.1, "1/2 受力钢筋大样图", v.ratio)
    s.cl(right, 246, 284.9)
    s.sym_mark(right, 246, 284.2)
    data = g["steel"]["rows"]
    # 各排保持与纵剖面相同的水平坐标，不用示意线代替圆角。
    for j, r in enumerate(reversed(d.bends)):
        y = 225.0 + j * 5.9
        axial(s, r["i"], x, y, sc)
        end = x + r["U"] / sc
        low = x + r["B"] / sc
        yp = y + r["yt"] / sc
        bot = y + r["y"] / sc
        xx = (end + low) / 2
        s.text(xx + 1.56, (yp + bot) / 2 - 1.56, num(r["diag"], 1), 2.36, col=INK, angle=-45)
        if r["i"] != 3:
            s.text(x + (r["anchor"] + 340) / sc, yp - 2.0, "680", 2.32, col=INK)
        else:
            transverse(s, x, yp)
            s.circle(x + r["Ta"] / sc, yp + r["Ta"] / sc, 0.64, 0.13, INK, WHITE, "barref")
            s.text(x + 2.05, yp - 1.7, "横锚 480", 2.26, "l", INK)
        s.text(
            right - 3,
            bot - 2.25,
            f"2{r['id']}   Φ{r['d']}    R{r['R']:.0f}    中段 {r['midL']:.1f}    L={r['length']:.1f}",
            2.61,
            "r",
            INK,
        )
    s.text(41.5, 229.6, "斜段标直线净长，R 为轴线半径。", 2.5, "l", INK)
    s.text(41.5, 234.3, "中段为两下切点之间的全长。", 2.5, "l", INK)
    s.circle(42.5, 239, 0.64, 0.13, INK, WHITE, "barref")
    s.text(44.6, 239, "P 见 S-02", 2.5, "l", INK)
    for i, y in [(2, 247.65), (1, 253.65)]:
        r = data[i - 1]
        R = (d.r1, d.r2)[i - 1]
        bot = y + d.Y[i - 1] / sc
        # N1、N2 端竖段投影仅相隔 0.642 mm。N1 省画上段，保留真圆弧和轴位。
        start = 277.6
        axial(s, i, x, y, sc, start_depth=(start - y) * sc if i == 1 else None)
        if i == 1:
            end_x = v.x(d.xc - R)
            for cut in (start, start + 1.5):
                s.line(end_x - 1, cut + 0.65, end_x + 1, cut - 0.65, 0.13, INK, ly="dim")
        s.text(
            right - 3,
            bot - 2.35,
            f"2N{i}   Φ{r['d']}    R{R:g}    中段 {d.L - 2 * d.xc:g}    两端上弯 90°    L={r['length']:.1f}",
            2.56,
            "r",
            INK,
        )
    s.cad_dy(
        247.65 + d.endtop / sc,
        247.65 + d.yc / sc,
        43.8,
        v.x(d.xc - d.r2),
        scale=sc,
        dec=1,
    )
    s.text(58, 273.3, "N1、N2 端竖肢相互侧焊，端头与 N7 绑扎定位。", 2.5, "l", INK)
    s.text(58, 279.9, "N1 竖直段上部省画，N1、N2 端弯详 S-02。", 2.5, "l", INK)
    # 横锚方向小样，近、远两根在立面上投影重合。
    for y, label, front in [(242.9, "近侧", True), (247.2, "远侧", False)]:
        transverse(s, 42.5, y, front)
        s.text(44.6, y, label, 2.5, "l", INK)
    s.view_title(193, 222.1, "直筋下料示意（每根全长）")
    notes = [
        "两侧各 1 根",
        "每侧 9 根，y=190 起",
        "每端每侧 9 根，y=255 起",
        "横向，y=46.6",
        "每翼 7 根，y=58.2",
        "支点外移 25.1",
    ]
    for j, (no, lab) in enumerate(zip([7, 9, 10, 11, 12, 13], notes)):
        r = data[no - 1]
        x0 = 132 + 61 * (j // 3)
        yy = 229.4 + j % 3 * 5.65
        s.text(x0, yy, f"{r['num']}N{no}  Φ{r['d']}", 2.5, "l", INK)
        s.line(x0 + 16, yy + 1.7, x0 + 30, yy + 1.7, 0.35, INK, ly="rebar")
        s.text(x0 + 23, yy - 0.55, num(r["length"], 0), 2.5, col=INK)
        s.text(x0 + 32, yy, lab, 2.5, "l", INK)
    # 双肢箍筋按真形另画，不与细长的支点竖肢重叠。
    x0, y0 = 369.5, 213.3
    s.poly([(x0 + z / 50, y0 + (y - 63.25) / 50) for u, y, z in hoop(0, 3)], 0.35, INK, "stirrup")
    s.cad_dy(y0, y0 + (1469.25 - 63.25) / 50, 364, x0 - 1.24, scale=50, dec=1)
    s.cad_dx(x0 - 1.24, x0 + 1.24, y0 + 30.4, y0 + 28.12, scale=50, outside=True, tx=x0 + 6.0)
    s.view_title(389, 214.1, "N8 箍筋大样", "1:50")
    for j, t in enumerate(
        [
            "181N8  φ8  双肢 U 箍",
            f"L={data[7]['length']:.1f}    R22.75",
            "两钩 135°，尾直段 48",
            "转钩 16°，逐道换侧",
            "钩头投影详 S-02",
        ]
    ):
        s.text(377, 221.4 + 4.25 * j, t, 2.5, "l", INK)


def drawing_notes(s, x, y, width, spacing, notes):
    s.text(x, y, "注", 3.5, "l", INK, True)
    for i, note in enumerate(notes):
        s.text(x + 6, y + spacing * i, f"{i + 1}.  {note}", 2.5, "l", INK, limit=width)


def schedule(s, a):
    p = a["p"]
    c = g["steel"]
    s.view_title(330, 121.0, "一片主梁钢筋明细表")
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
    y = grid(s, 254, 127, [11, 22, 19, 11, 10, 20, 20, 20, 19], [8] + [5] * 13, rows, font=2.39)
    y = grid(
        s,
        254,
        y,
        [26, 23, 24, 22, 32, 25],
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
        254,
        y + 3.6,
        f"混凝土  {p['grade']}    {p['vol']:.5f} 立方米 / 片     钢筋按轴线展开，以未取整量汇总，不含损耗。",
        2.29,
        "l",
        INK,
        limit=152,
    )
    drawing_notes(
        s,
        254,
        215.4,
        99,
        5.45,
        [
            f"图示尺寸除注明外均用 mm。安全等级{p['name']}，设计使用年限 100 年，Ⅱ-C 冻融环境。",
            "工厂预制，粗集料采用 5～10 mm 单粒级。密筋处先试拼、试浇。",
            "保护层厚度不小于 25，且不小于钢筋公称直径。两列主筋净距 42.7。N10 伸至支座内侧 2800，与 N9 错开 65。",
            "骨架侧面采用双面焊，弯折处每面焊长 5d，纵向短缝每面 2.5d。异径时 d 取较大值，焊位详 S-02。",
            f"以支点连线为基准向上设二次抛物线预拱，跨中 {a['w']['adopt']:.1f}，四分点 {a['w']['quarter']:.1f}。兜底吊点对准两支座。",
            "端部与跨中设横隔梁，间距 9800。横向连接、桥面局部受力及支座另行设计。",
        ],
    )


def plan(dest, a, ly):
    s = Sheet(
        dest / PLAN,
        *PLAN_SIZE,
        "S-01" + "  主梁配筋图  " + "第 2 组原题",
        layout=ly,
        actual_size=True,
    )
    title(s, 1)
    views = BeamViews()
    elevation(s, views)
    top_view(s, views)
    sections(s, a, views)
    main_detail(s, views)
    shapes(s, views)
    schedule(s, a)
    s.finish()


def detail_n3(s):
    s.view_title(99, 29.5, "N3 横锚俯视图（正 z 侧）", "1:10")
    # 左端局部俯视。正 z 向上，N3 沿翼板横向伸展，平面投影为椭圆弧。
    x = 66.5
    X = lambda u: x + u / 10
    Y = lambda z: 118 - z / 10
    s.line(X(-180), 38, X(-180), 120, 0.25, INK, ly="conc")
    s.cl(x, 38, 121)
    s.line(46.5, 118, 157.5, 118, 0.13, SUB, (4, 1, 0.7, 1), "axis")
    for z in (100, 290, 430, 560, 700):
        s.line(X(-150), Y(z), 157.5, Y(z), 0.25, INK, ly="mesh")
    for u in [v for v in d.wing_x if v <= 900]:
        y0 = 38
        for xl, xr, yt, yb in [
            (76.5, 102.5, 41.4, 45.2),
            (81.5, 109.5, 52, 56),
            (87.5, 131.5, 69, 73),
            (123.5, 155.5, 79, 83),
            (93.5, 144.5, 96, 100),
        ]:
            if xl - 1 <= X(u) <= xr + 1:
                s.line(X(u), y0, X(u), yt, 0.25, INK, ly="mesh")
                y0 = yb
        if u == -86:
            s.line(X(u), y0, X(u), 112.0, 0.35, INK, ly="mesh")
            y0 = 116.0
        s.line(X(u), y0, X(u), 118, 0.35, INK, ly="mesh")
    s.line(X(d.u13), Y(765), X(d.u13), 118, 0.35, INK, ly="mesh")
    pts = [(X(u), Y(z)) for u, y, z in main(3, 1, 1)[:92]] + [(157.5, Y(d.z))]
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
    s.cad_dx(X(-180), x, 125, 119, scale=10)
    s.cad_dx(x, X(900), 125, 119, "u 正向   100+110+90+6×100=900", scale=10)
    # 两个竖肢与 N1、N2 的竖向轴线实投影。
    for u, z0, r0, ly in [
        (-149, d.leg, 0.40, "stirrup"),
        (-44, d.leg, 0.40, "stirrup"),
        (d.xc - d.r1, d.z, 1.13, "rebar"),
        (d.xc - d.r2, d.z, 0.91, "rebar"),
    ]:
        s.circle(X(u), Y(z0), r0, 0, INK, INK, ly)
    s.lead((X(-149), Y(d.leg)), (50.5, 104.5), 56.5, "N8", 2.5, col=INK)
    s.cad_dy(Y(756.25), Y(276.25), 43, 48.5, scale=10)
    s.cad_dy(Y(276.25), Y(0), 43, 48.5, scale=10, dec=2)
    s.text(60.5, 35.8, "支座中心 u=0", 2.5, col=INK)
    s.text(116.5, 35.8, "N11  Φ12  端部变距，余 @100", 2.5, col=INK)
    s.lead((X(-25.1), Y(756.25)), (76.5, 45.2), 102.5, "N13  Φ22  通横向", col=INK)
    s.lead((x, Y(570)), (81.5, 56), 109.5, "N3  Φ22  向外横锚", col=INK)
    s.lead((X(d.u13 / 2), Y(370)), (87.5, 73), 131.5, "N3 与 N13 上下各焊 110", col=INK)
    s.lead((107.5, Y(290)), (123.5, 83), 155.5, "N12  纵向分布筋", col=INK)
    # 引线落在实际椭圆弧。取 z=83 的轴线点。
    s.lead(
        (X((237 - sqrt(237**2 - (276.25 - 83) ** 2)) / sqrt(2)), Y(83)),
        (93.5, 100),
        144.5,
        "弯弧在平面上的投影为椭圆弧",
        col=INK,
    )
    for j, txt in enumerate(
        [
            "N8 靠近梁端的五道箍筋位于 u=-149、-44、51、146、220。",
            "N3 与 N13 的焊缝范围为 |z|=310～420。",
            "N11 首根位于 u=-86，等距段为 u=300～19300。",
        ]
    ):
        s.text(43, 130 + j * 4.7, txt, 2.5, "l", INK)
    # 真形的两个互相垂直的坐标方向为 (1,1,0)/√2 和 (0,0,1)。
    s.view_title(222.5, 16, "N3 上弯真形（斜向与横向）", "1:10")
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
            "N3 下弯位于纵竖平面，两端横锚伸向同侧翼板。",
            "N3 仅在横直段与 N13 双面贴焊，弧段不得施焊。",
            "上弧长 372.28，下弧长 186.14，斜直段净长 1569.28。",
        ]
    ):
        s.text(165, 115 + j * 5.6, txt, 2.5, "l", INK)


def detail_hoop(s):
    cx = 346
    k = 4.0
    X = lambda z: cx + z / k
    Y = lambda y: 22 + y / k
    s.view_title(cx, 16, "N8 箍钩横断面投影（奇数道）", "1:4")
    for t in [-1, 1]:
        s.poly(
            [(X(100 * t), Y(190)), (X(100 * t), Y(160)), (X(210 * t), Y(160 - 110 * 80 / 950))],
            0.13,
            INK,
            "conc",
        )
    s.line(X(-210), Y(0), X(210), Y(0), 0.13, INK, ly="conc")
    s.cl(cx, 21.4, 68)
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
            f"弯曲内径 37.5，竖肢轴线 |z|={d.leg:g}。单钩偏转 {d.yaw}° 使两钩尾错开。",
            "从左端起编号，偶数道改由 -z 侧钩向跨中偏转。",
            "跨中第 91 道向 +u 转钩。底部圆角包 N1。",
            "上、下圆弧极值 y=63.25、1469.25，竖肢直长 1360.5。",
            f"N9、N10 绑在箍肢外侧，|z|={d.zs(6):g}，避开 N4～N6 斜段。",
        ]
    ):
        s.text(291, 103.8 + j * 5.6, txt, 2.5, "l", INK, limit=113)


def detail_end(s):
    s.view_title(98, 148.2, "N1、N2 端弯立面（中段断开）", "1:5")
    x = 84
    X = lambda u: x + u / 5

    def Y(y):
        return 155 + y / 5 if y <= 240 else 236 + (y - d.h) / 5

    # 断开重复段，留出 4.5 mm 空档。切口水平，端面竖直。
    for y in (155, 236):
        s.line(X(-180), y, X(320), y, 0.25, INK, ly="conc")
    for y in (196, 200.5):
        s.poly(
            [(46.5, y), (92, y), (93.5, y - 1.1), (95, y + 1.1), (96.5, y), (149.5, y)],
            0.13,
            INK,
            "dim",
        )
    for y1, y2 in ((155, 196), (200.5, 236)):
        s.line(X(-180), y1, X(-180), y2, 0.25, INK, ly="conc")
        s.zigzag(X(320), y1, y2, INK)
        s.cl(x, y1 - (2 if y1 == 155 else 0), y2 + (8 if y2 == 236 else 0), 0.13, SUB)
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
        s.line(x0, Y(d.endtop), x0, 196, 0.35, INK, ly="rebar")
        s.curve(
            [
                (x0, 200.5, 0),
                (x0, Y(d.yc), tan(pi / 8)),
                (X(d.xc), Y(d.Y[i - 1]), 0),
                (X(320), Y(d.Y[i - 1]), 0),
            ],
            0.35,
            INK,
            "rebar",
        )
    s.cad_dy(155, Y(d.top), 43.5, 48, scale=5)
    s.cad_dy(Y(d.Y[0]), 236, 152, 148, scale=5, dec=1, side=-1)
    s.cad_dx(X(-180), x, 243, 236, scale=5)
    s.cad_dx(X(-111.1), x, 187.5, 183.5, scale=5, dec=1)
    s.cad_dx(X(-79), x, 193.1, 190, scale=5)
    s.lead((X(150), Y(d.top)), (123, 165), 143, "N7  Φ28", col=INK)
    s.lead((X(-79), Y(d.endtop)), (92, 182), 139, f"端头 y={d.endtop:g}，与 N7 绑扎定位", col=INK)
    s.lead((X(d.xc - d.r2), Y(1325)), (92, 205), 129, "N2   R77.5", col=INK)
    s.lead((X(d.xc - 0.8 * d.r1), Y(d.yc + 0.6 * d.r1)), (92, 214), 129, "N1   R109.6", col=INK)
    s.lead((X(d.xc), Y(d.Y[0])), (95, 232.5), 139, "水平段切点 u=-1.5", col=INK)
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
    s.view_title(284, 137, "1/2 主筋弯折控制坐标（单位 mm）")
    grid(s, 164, 144, [15, 16, 19, 24, 23, 25, 25, 23, 44, 27], [6.7] * 5, rows, font=2.68)
    s.text(
        164,
        181.6,
        "U、B 取相邻直线延长线交点，C 对应 y=750。斜段起讫按 u 递增列出。N3 的 U 指纵剖面上端投影，按真形图弯制。",
        2.53,
        "l",
        INK,
    )
    s.view_title(215, 189, "骨架焊位（每面净长）")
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
    grid(s, 164, 196, [21, 30, 30, 21], [6.3] * 5, weld, font=2.37)
    s.text(164, 231.1, "N4～N6 上弯直段贴焊于 N7。", 2.41, "l", INK)
    s.text(
        164,
        237.1,
        "短缝中心 u 首点自下而上 487.5、1737.5、3112.5、4112.5、4862.5。",
        2.41,
        "l",
        INK,
    )
    s.text(
        164,
        243.1,
        "各排短缝中心间距 875，排至跨中。焊位见 3D-WELD 图层。",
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
    grid(s, 270, 196, [24, 41, 70], [6.26] * 8, rows, font=2.34)


def detail(path, ly):
    s = Sheet(path, *PLAN_SIZE, "S-02  梁端及骨架放样详图", layout=ly, actual_size=True)
    title(s, 2)
    detail_n3(s)
    detail_hoop(s)
    detail_end(s)
    detail_tables(s)
    for coords in [
        (42, 143.5, 158, 143.5),
        (163, 131.5, 405, 131.5),
        (161, 15, 161, 245),
        (284.5, 15, 284.5, 128),
        (42, 248.2, 253, 248.2),
    ]:
        s.line(*coords, 0.13, SUB, ly="table")
    drawing_notes(
        s,
        154,
        254,
        93,
        6.8,
        [
            "尺寸单位为 mm。右端对称点取 19600-u。y 自梁顶向下量，z 自腹板中心横量。",
            "整根定尺。先试拼和焊接检验，自下而上双面分层对称跳焊，再装箍绑扎。",
            "N1、N2 端肢在 y=340、740、1140 处贴焊，轴位 u=-93.2，双面各 80。",
            "u=460、1340、1740、2220 处短焊缝与箍肢投影重叠。左表所列范围以接触线为中心。",
            "实测焊缝、肋高及轴位，平行净距目标 ≥20.3。",
        ],
    )
    s.view_title(96, 253.3, "焊缝试拼范围（单位 mm）")
    grid(
        s,
        42,
        260,
        [27, 27, 23, 31],
        [4.7] * 5,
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
    """左支点为纵向零点。立面下置正投影平面，右列断面，上方为三维放样。"""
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
        d.H, 2970, "S-01 主梁配筋图与 S-02 放样详图均在布局内    上方为三维放样，下方为俯视图", 77
    )
    x0, x1 = -d.a, d.L + d.a
    stations = (0, d.H / 2, d.H, d.L - d.H / 2, d.L)
    m.add_lwpolyline(
        [(x0, 0), (x1, 0), (x1, d.h), (x0, d.h)],
        close=True,
        dxfattribs=attr("conc", 0.35),
    )
    line_(x0, d.h - p["edge"], x1, d.h - p["edge"])
    line_(x0, d.h - d.root, x1, d.h - d.root, "hidden", 0.16)
    for pos in stations:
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
    # 平面与立面共用梁端、支座、四分点和跨中坐标。1:1 模型可展开显示端部横锚。
    plan_axis = -2500
    far, near = plan_axis + d.bi / 2, plan_axis - d.bi / 2
    text_(d.H, far + 375, "主梁俯视图    翼板 N11、N12 及支点 N3、N13    1:1", 80)
    m.add_lwpolyline(
        [(x0, far), (x1, far), (x1, near), (x0, near)],
        close=True,
        dxfattribs=attr("conc", 0.35),
    )
    line_(x0 - 150, plan_axis, x1 + 150, plan_axis, "axis", 0.15)
    for pos in stations:
        line_(pos, near - 150, pos, far + 150, "axis", 0.15)
    for l, r in zip(stations, stations[1:]):
        dimx(l, near, r, near - 310)
    doc.layers.add("S-PLAN-N3", color=6, lineweight=35)
    for no, u, z, end, other in deck_bars(True):
        line_(u, plan_axis + z, end, plan_axis + other, "mesh" if no != 13 else "slant", 0.35)
    for sign in (-1, 1):
        m.add_lwpolyline(
            [(u, plan_axis + z) for u, _, z in main(3, sign, 2.5, True)],
            dxfattribs={"layer": "S-PLAN-N3", "lineweight": 35},
        )
    # 大样整体下移，所有钢筋的实际纵向坐标保持不变。
    for i in range(1, 8):
        y = near - 690 - (i - 1) * 2000
        r = g["steel"]["rows"][i - 1]
        axial(ModelCurve(y), i, 0, 0, 1, wt=0.55, whole=True)
        text_(
            9800,
            y - (d.Y[i - 1] if i <= 6 else d.top) + 172,
            f"2N{i}   Φ{r['d']}    L={r['length']:.2f}",
            81,
        )
    for k, (u, _, label) in enumerate(BeamViews.cuts, 1):
        x = 22400 + (k - 1) * 3000
        m.add_lwpolyline(
            [(w, -v) for w, v in tpoints(x, -d.h, 1, p["edge"])],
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
        text_(x, -310, f"{k}-{k} {label}", 82)
        dimx(x - d.bi / 2, d.h, x + d.bi / 2, 1770)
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
    for x in (x0, x1):
        m.add_polyline3d(
            [(x, z, -v) for z, v in shape], close=True, dxfattribs={"layer": "3D-FORM"}
        )
    for z, v in shape:
        m.add_line((x0, z, -v), (x1, z, -v), dxfattribs={"layer": "3D-FORM"})
    text_(
        9800, 7280, "三维放样    X=u，Y=5600+z，Z=1500-y    分层 3D-N01 至 3D-N13    可逐根选择", 92
    )
    text_(9800, 6950, "3D-WELD 标明双面焊接触线，R 段按 2.5° 离散，精确下料见 S-01、S-02", 70)
    m.dxf_layout.dxf.extmin = (-620, -17100, 0)
    m.dxf_layout.dxf.extmax = (30000, 7700, 1500)
    doc.set_modelspace_vport(height=27000, center=(14600, -4700))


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
