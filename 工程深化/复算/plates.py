"""工程方案 A3 会审图。主体投影按所注比例，详图按各自比例，尺寸来自解析轴线。"""

from __future__ import annotations

from math import cos, pi, sin

import crossbeam as cb
import layout as g
from cages import engineering, ports, slab_stations
from drafting import (
    AMBER,
    DARK,
    GRAY,
    GREEN,
    HAIR,
    INK,
    LIGHT,
    SOFT,
    WHITE,
    A,
    B,
    C,
    D,
    Pen,
)

E = engineering()
XBAR = cb.bars()
BORE = ports()
TITLE = [
    "总体布置及施工阶段",
    "内梁横断面及梁端骨架",
    "湿接缝与穿筋孔定位",
    "横隔梁及端锚接口",
]
ID = ["E-01", "E-02", "E-03", "E-04"]


def barcolor(m):
    if m in ("E1", "D1", "E11"):
        return B
    if m in ("E8", "E5", "D2"):
        return DARK
    if m in ("E2", "E3", "E4", "E13"):
        return AMBER
    return A


class Plate(Pen):
    def __init__(self, j):
        super().__init__(ID[j], 297, 420, title=TITLE[j], paper=True)
        self.layer = "图框"
        self.rect(20, 10, 390, 277, None, INK, 0.7)
        self.line(20, 264, 410, 264, INK, 0.35)
        for x in (177, 271, 336, 375):
            self.line(x, 264, x, 287, INK, 0.25)
        self.line(177, 275.5, 375, 275.5, INK, 0.13)
        self.lab(26, 271.7, "钢筋混凝土简支 T 梁主梁设计", 4.65, INK)
        self.text(
            26,
            281.3,
            "工程比选　｜　20 m 标准跨径 · C50 · HRB400　｜　会审用，禁止据此施工",
            3.35,
            B,
            maxw=145,
        )
        self.text(182, 269.7, "图名", 3.5, GRAY, tech=True)
        self.lab(224, 281.2, TITLE[j], 4.25, DARK, "c")
        self.text(276, 269.7, "设计研究　" + C["项目"]["name"], 3.5, INK, tech=True)
        self.text(276, 281.3, "学号　" + C["项目"]["student"], 3.5, INK, tech=True)
        self.text(340, 269.7, "比例　图示", 3.5, INK, tech=True)
        self.text(340, 281.3, "单位　mm", 3.5, INK, tech=True)
        self.lab(392.5, 275.3, ID[j], 7, DARK, "c")
        self.text(24, 259.3, "纸张 A3　原尺寸打印", 2.9, GRAY, tech=True)
        self.rect(58, 257, 100, 2, None, INK, 0.13)
        for i in range(0, 10, 2):
            self.rect(58 + 10 * i, 257, 10, 2, INK)
        self.text(161, 258.4, "100 mm 校尺", 2.9, GRAY, tech=True)
        self.text(
            405,
            258.2,
            "尺寸优先。轴线长度未计弯曲加工调整、螺纹和施工余量。",
            3.2,
            GRAY,
            "r",
            tech=True,
        )
        self.layer = "注记"

    def small(self, x, y, t, c=INK, align="l", wid=None, s=3.5):
        self.text(x, y, t, s, c, align, tech=True, maxw=wid)

    def title(self, x, y, n, t, sc=""):
        self.rect(x, y - 2.15, 1.1, 4.2, DARK)
        self.lab(x + 2.8, y, n + "　" + t + ("    " + sc if sc else ""), 3.8, DARK)

    def txt(self, x, y, lines, w=81, lead=6.4):
        for i, t in enumerate(lines):
            if not t:
                continue
            if t[0] == "*":
                self.lab(x, y + i * lead, t[1:], 3.45, DARK, "l", w)
            else:
                self.small(
                    x,
                    y + i * lead,
                    t[1:] if t[0] == "!" else t,
                    B if t[0] == "!" else INK,
                    "l",
                    w,
                )

    def axis(self, x, y, X, Y):
        self.layer = "轴线"
        self.line(x, y, X, Y, GRAY, 0.13, (5, 1, 0.7, 1))

    def leader(self, x, y, X, Y, label, c=INK, w=49):
        self.layer = "引出"
        f = 1 if X > x else -1
        end = X - 2 * f
        self.pathline([(x, y), (end, Y), (X, Y)], c, 0.13)
        self.dot(x, y, 0.4, c)
        self.small(X + f * 0.75, Y, label, c, "l" if f == 1 else "r", wid=w)

    def steel(self, pts, col=DARK, w=0.35):
        self.layer = "钢筋"
        self.pathline(pts, col, w)

    def rebar(self, x, y, d, k, mark):
        self.layer = "钢筋"
        self.dot(x, y, d / (2 * k), barcolor(mark), barcolor(mark), 0.1)

    def gridtab(self, x, y, ws, rows, ht=8, sz=3.45, focus=(), left=()):
        self.layer = "表格"
        w = sum(ws)
        for j, row in enumerate(rows):
            yy = y + j * ht
            if j == 0 or j in focus:
                self.rect(x, yy, w, ht, LIGHT if j == 0 else GREEN)
            xx = x
            for k, (a, s) in enumerate(zip(row, ws, strict=True)):
                self.small(
                    xx + (1.4 if k in left else s / 2),
                    yy + ht / 2,
                    str(a),
                    DARK if j == 0 else INK,
                    "l" if k in left else "c",
                    s - 1.3,
                    sz,
                )
                xx += s
            self.line(x, yy, x + w, yy, GRAY, 0.25 if j in (0, 1) else 0.13)
        self.line(x, y + len(rows) * ht, x + w, y + len(rows) * ht, GRAY, 0.25)
        xx = x
        for s in [*ws, 0]:
            self.line(xx, y, xx, y + ht * len(rows), GRAY, 0.13)
            xx += s

    def cable(self, b, tr):
        self.steel((tr(*q) for q in b.path.sample(step=4)), barcolor(b.mark))

    def base(self, x, y, k, wl=770, wr=770, fill=None):
        self.layer = "混凝土"
        pts = [
            (-wl, 0),
            (wr, 0),
            (wr, g.T),
            (g.B / 2, g.T),
            (g.B / 2, g.H),
            (-g.B / 2, g.H),
            (-g.B / 2, g.T),
            (-wl, g.T),
        ]
        self.pathline(
            [(x + z / k, y + h / k) for z, h in pts], INK, 0.13, fill, close=True
        )


def general():
    p = Plate(0)
    p.title(26, 17, "1", "内梁立面及横隔梁定位", "1∶75")
    k = 75
    x0 = 36
    y = 49

    def X(u):
        return x0 + (u + g.A) / k

    def Y(h):
        return y + h / k

    a, b = X(g.U0), X(g.U1)
    p.layer = "混凝土"
    p.rect(a, y, b - a, g.H / k, "#F6F9F9", INK, 0.13)
    p.rect(a, y, b - a, g.T / k, SOFT, INK, 0.13)
    for i, c in enumerate(cb.ROWS):
        xx = X(c)
        w = cb.STRIP / k
        p.rect(xx - w / 2, Y(g.T), w, cb.DEPTH / k, GREEN, A, 0.18)
        p.axis(xx, y - 1, xx, Y(g.H) + 2)
        p.small(xx, 43.7, "H" + str(i + 1), DARK, "c", s=3)
        for t in BORE:
            u, v, _ = t.path.start
            if abs(u - c) < 110:
                p.dot(X(u), Y(v), 0.36, WHITE, DARK, 0.13)
    for u in (0, g.L):
        xx = X(u)
        p.rect(xx - 175 / k, Y(g.H), 350 / k, 1.36, GRAY)
        p.axis(xx, y - 1, xx, Y(g.T) - 1)
        p.axis(xx, Y(g.T + cb.DEPTH) + 1, xx, Y(g.H) + 5)
        p.pathline(
            [(xx, 77), (xx - 2.2, 80.2), (xx + 2.2, 80.2)], INK, 0.13, None, close=True
        )
    p.layer = "尺寸"
    p.dim(a, b, 27, y, g.FULL, s=3.5)
    p.dim(a, X(0), 36, y, g.A, s=3.15, place=a - 5)
    p.dim(X(0), X(g.L), 36, y, g.L, s=3.5)
    p.dim(X(g.L), b, 36, y, g.A, s=3.15, place=b + 5)
    p.dim(y, Y(g.H), a - 7, a, "1900", True, s=3.4)
    p.dim(X(cb.ROWS[0]), X(cb.ROWS[1]), 88, 78, "9604", s=3.3)
    p.dim(X(cb.ROWS[1]), X(cb.ROWS[2]), 88, 78, "9588", s=3.3)
    p.small(
        169,
        94,
        "支点为纵向原点。端横隔中心向梁端偏 176，中横隔中心向右偏 8。",
        GRAY,
        "c",
        s=3.3,
    )
    p.title(26, 103, "2", "成桥标准横断面", "1∶50")
    k = 50
    Y = lambda h: 135 + h / k
    X = lambda z: 170 + z / k
    p.dim(X(-6300), X(6300), 112, 132, "12600", s=3.5)
    for l, r, t in [
        (-6300, -4250, "2050"),
        (-4250, 4250, "8500"),
        (4250, 6300, "2050"),
    ]:
        p.dim(X(l), X(r), 121, 133, t, s=3.45)
    for j in range(6):
        mid = (j - 2.5) * g.TRANS
        xx = X(mid)
        p.base(xx, Y(0), k, 1050 if j == 0 else 770, 1050 if j == 5 else 770, "#F8FAFB")
        if j < 5:
            p.rect(X(mid + 770), Y(0), 560 / k, g.T / k, GREEN, A, 0.15)
            p.rect(X(mid + 210), Y(g.T), cb.CELL / k, cb.DEPTH / k, LIGHT, GRAY, 0.13)
        p.rect(xx - 185 / k, Y(g.H), 370 / k, 1.65, GRAY)
        p.axis(xx, Y(-200), xx, Y(g.H) + 3)
        p.lab(xx, 180, "G" + str(j + 1), 3.4, INK, "c")
    p.rect(X(-6300), Y(-100), 12600 / k, 100 / k, HAIR, GRAY, 0.13)
    for s in (-1, 1):
        p.rect(X(4475 * s - 225), Y(-440), 450 / k, 340 / k, SOFT, GRAY, 0.13)
        p.rect(X(6250 * s - 50), Y(-400), 100 / k, 300 / k, DARK)
        p.small(X(s * 5450), 128.5, "人行道", GRAY, "c")
    p.dim(X(-5250), X(5250), 188, 183, "5 × 2100 = 10500", s=3.45)
    for l, r in [(-6300, -5250), (5250, 6300)]:
        p.dim(X(l), X(r), 188, 183, "1050", s=3.4)
    p.dim(Y(0), Y(g.H), 35, 44, "1900", True, s=3.4)
    p.title(26, 197, "3", "阶段控制与实测基准")
    p.gridtab(
        26,
        203,
        [31, 111, 113, 29],
        [
            ["阶段", "计算或放样条件", "转序前确认", "索引"],
            [
                "预制",
                "内梁 1540 翼宽，预留通孔及交错 U 筋",
                "骨架定位、孔模通规、养护记录及同条件强度与弹模",
                "E-02",
            ],
            [
                "架设",
                f"支点距端 560，单端吊具竖力试算 {D['lift']['rig']:.1f} kN",
                "双向横撑和防滑经签认，确认第一片梁独立稳定后摘钩",
                "E32",
            ],
            [
                "横联",
                "端、中、端三道，闭合箍先定位，弦筋后穿入",
                "端锚、孔道压浆及密实度确认，接缝芯筋和界面复验",
                "E-04",
            ],
            [
                "成桥",
                f"结构预拱跨中向上 {D['deflect']['cam']:.1f}，两端按支点连线归零",
                "成桥支承反力与实测标高复核，归档原始测量基线",
                "E07",
            ],
        ],
        ht=9.15,
        left=(1, 2),
    )
    p.line(315, 14, 315, 252, HAIR, 0.24)
    p.title(321, 17, "4", "制图基准与构造边界")
    p.txt(
        321,
        27,
        [
            "*4.1　坐标",
            "直线正交。u 自左支点向右，y 自梁顶",
            "向下，z 以本梁腹板中心为零向 G6。",
            "全幅坐标以桥轴为零，G3 为 −1050。",
            "三维模型 X = u，Y = z，Z = 1900 − y。",
            "",
            "*4.2　工程条件",
            "设计使用年限 100 年，按一级公路单幅",
            "同向两车道，公路Ⅰ级，安全等级一级。",
            "主梁 C50，HRB400。无盐微冻 Ⅱ-C。",
            "附属设施为荷载占位，未定型。",
            "",
            "*4.3　制造分界",
            "内梁 4 片，预制翼宽 1540。边梁 2 片，",
            "暂按翼宽 1820 计重，需另作偏载设计。",
            "湿接缝 5 道，宽 560，全高 280。",
            "板下横隔梁净格 15 个，320 × 1250。",
            "先成横向稳定体系，后拆临时措施。",
            "",
            "*4.4　支承与检修",
            "试算支座 350 × 370，短边沿梁向，",
            "全桥 12 个。水平调平，端面距缝中 20。",
            "支座型号、温区、垫石、限位和顶升位",
            "须经实桥复核，不得据本图采购或顶升。",
            "",
            "*4.5　布料及验收",
            "五区双线供料试浇，保持孔口排气。",
            "梁端、主筋区及接缝先做足尺样段。",
            "灌浆后逐列观测和复验，封护留测点。",
            "",
            "*4.6　专项复核",
            "桥址与荷载、抗震抗风、排水防水、",
            "吊运和支承、端锚与孔群、负弯及疲劳",
            "均须结合实桥和试验更新。",
            "!本套只用于内梁方案比选与工艺评审。",
        ],
        w=84,
        lead=6.5,
    )
    return p.finish()


def elevation():
    p = Plate(1)
    p.title(26, 17, "1", "内梁横断面　相邻箍位合投影", "1∶10")
    x = 111
    y = 40
    k = 10

    def Z(z):
        return x + z / k

    def Y(v):
        return y + v / k

    p.base(x, y, k, fill="#F7FAFA")
    p.axis(x, 33, x, Y(g.H) + 4)
    p.dim(Z(-770), Z(770), 27, y, "1540", s=3.5)
    p.dim(y, Y(g.T), 28, Z(-770), "280", True, s=3.5)
    p.dim(Y(0), Y(g.H), 196, Z(770), "1900", True, s=3.5)
    p.dim(Z(-210), Z(210), 240, Y(g.H), "420", s=3.5)
    p.layer = "钢筋"
    for mark in ["E5", "E9"]:
        p.cable(next(b for b in E if b.mark == mark), lambda u, h, z: (Z(z), Y(h)))
    for h in (55, 225):
        p.steel([(Z(-752), Y(h)), (Z(752), Y(h))], DARK)
    for r in E:
        if r.mark in ("E5", "E8", "E9", "E13"):
            continue
        u, h, z = r.path.start
        if r.mark == "E2":
            h = g.YTOE
        if r.mark == "E7" and u > 0:
            continue
        p.rebar(Z(z), Y(h), r.d, k, r.mark)
    for label, z, color in [("E10", -686, A), ("E11", -366, B), ("E9", 718, A)]:
        xx = Z(z)
        p.leader(xx, Y(105), xx + 8, 34, label, color, w=13)
    p.leader(Z(-540), Y(175), 49, 75, "E12", A, w=18)
    p.leader(Z(600), Y(225), 178, 75, "E8", DARK, w=12)
    p.leader(Z(-130), Y(324), 83, 83, "E4　4Φ16", AMBER)
    p.leader(Z(-142.5), Y(520), 83, 96, "E6　每侧 10Φ8 @100", A)
    p.leader(Z(-140), Y(670), 83, 108, "E7　两端每侧 7Φ12", A)
    p.leader(Z(-156), Y(840), 83, 125, "E5　Φ12 闭合箍", DARK)
    p.leader(Z(-142.5), Y(1543), 83, 193, "E6　每侧另 1Φ8", A)
    p.leader(Z(-120), Y(1675), 83, 210, "E1　5 层，每层 4Φ32", B)
    p.leader(Z(-130), Y(g.YTOE), 83, 225, "E2　外角 2Φ16", AMBER)
    p.leader(Z(44), Y(g.YTOE), 139, 227, "E3　内侧 2Φ16", AMBER)
    p.txt(
        28,
        139,
        [
            "*主筋 E1 中心",
            "z = ±40、±120",
            "y 自梁顶起",
            "1411、1491、1595、1675、1755",
            "主筋区横纵净距均不小于 44。",
        ],
        w=58,
        lead=7.3,
    )
    p.txt(
        138,
        84,
        [
            "*E5　轴线",
            "z = ±156，y = 300～1848。",
            "两肢，端钩 135°，尾长 72。",
            "",
            "*E6、E7　轴线",
            "E6　z = ±142.5",
            "y = 420～1320 @100",
            "另设 y = 1543 贯通筋。",
            "E7　z = ±140",
            "y = 570～1170 @100",
            "仅梁端设，跨中取消。",
            "",
            "*E2、E3、E4　轴线",
            "外角 z = ±130，内侧 ±44。",
            "下缘 y = 1826，上缘 324。",
            "E2 上弯后与上缘角筋扎牢。",
            "",
            "*板内纵筋",
            "E10 与 E11 间隔排列。",
            "E10、E12 分别为上下抗扭筋，",
            "E11 承担负弯。定位见 E-03。",
        ],
        w=52,
        lead=6.32,
    )
    p.small(
        28,
        248,
        "E7 在本图仅示左端附加网。示意合投影的不同箍筋按各自纵向坐标安装。",
        GRAY,
        wid=164,
    )
    p.line(200, 14, 200, 252, HAIR, 0.22)
    p.title(205, 17, "2", "左端骨架侧面", "1∶10")
    x0 = 214

    def X(u):
        return x0 + (u + g.A) / k

    right = X(515)
    p.rect(x0, y, right - x0, g.H / k, "#F7FAFA", INK, 0.13)
    p.line(x0, Y(g.T), right, Y(g.T), GRAY, 0.13)
    p.rect(X(-175), Y(1900), 35, 3, HAIR, GRAY, 0.13)
    p.axis(X(0), 36, X(0), 237)
    p.dim(x0, X(0), 28, y, "560", s=3.45)
    p.dim(X(-365), X(0), 35, y, "365", s=3.45)
    p.small(X(0) + 3, 33.5, "支点轴", GRAY)
    for b in E:
        u, h, z = b.path.start
        if b.mark == "E2" and z < 0:
            pts = b.path.sample(step=3)
            pts = [(X(a), Y(b)) for a, b, c in pts if a <= 0] + [(right, Y(g.YTOE))]
            p.steel(pts, AMBER)
        if b.mark in ("E1", "E4", "E6", "E7", "E10", "E12") and u < 0 and z < 0:
            if b.mark == "E1" and z != -120:
                continue
            if b.mark == "E4" and z != -130:
                continue
            if b.mark in ("E10", "E12") and z not in (-686, -654):
                continue
            p.steel([(X(u), Y(h)), (right, Y(h))], barcolor(b.mark))
        if b.mark == "E5" and u < 490:
            xx = X(b.path.last[0])
            p.steel([(xx, Y(300)), (xx, Y(1848))], DARK)
        if b.mark == "E8" and u < 490:
            for t in (55, 225):
                p.rebar(X(u), Y(t), b.d, k, b.mark)
    for c in BORE:
        u, h, _ = c.path.start
        if u >= 0:
            continue
        p.dot(X(u), Y(h), g.HOLE_D / (2 * k), WHITE, B, 0.25)
    p.dim(y, Y(g.H), 208, x0, "1900", True, s=3.35)
    p.leader(X(-225), Y(g.HOLE_Y[1]), 225.8, 95, "8孔", B, w=13)
    p.leader(X(-430), Y(1000), 224.5, 149, "E2", AMBER, w=7)
    p.dim(X(-430), X(0), 240, 233, "430", s=3.3)
    p.dim(X(-508), X(-380), 246, 239, "128", s=3.15)
    p.dim(X(-380), X(404), 246, 239, "8 × 98 = 784", s=3.15)
    p.line(325.5, 14, 325.5, 252, HAIR, 0.22)
    p.title(330, 17, "3", "一片内梁与右侧整缝")
    tab = [["编号", "直径", "根数", "长 / 根", "kg"]]
    for r in D["bill"]["rows"]:
        tab.append(
            [r["mark"], r["d"], r["n"], f"{r['length']:.1f}", f"{r['mass']:.1f}"]
        )
    p.gridtab(330, 24, [14, 12, 12, 21, 17], tab, ht=7.24, sz=3.32, focus=(1, 13))
    p.txt(
        330,
        132,
        [
            f"*合计　{D['bill']['n']} 根，{D['bill']['steel']:.1f} kg",
            "单长按轴线展开。E13 仅计右侧整缝。",
            "不含 D 组件、锚板、绑丝及预埋件。",
            "",
            "*3.1　支点以外",
            "E1 伸出 365。E2 平弯投影至 430，",
            "R80，上伸至 y = 344.5，绑连 E4。",
            "E3、E4、E10～E13 伸出 503。",
            "E6 伸出 360，E7 从 −360 至 2650。",
            "",
            "*3.2　E5 纵向定位",
            "左半 u = −508，−380～9420 @98。",
            "右半镜像，跨中只计一道。两端首档",
            "128，其余 98，全梁 203 道。",
            "",
            "*3.3　安装",
            "主筋不设接头，核对长材和运输。",
            "端钩左右交错，反弧错层及弯模试拼。",
            "局部预留孔与密筋净隙见 E-03。",
        ],
        76,
        6.29,
    )
    return p.finish()


def wet_and_bore():
    p = Plate(2)
    p.title(26, 17, "1", "湿接缝横断面　相邻两站 E8 投影", "1∶5")

    def Z(z):
        return 143 + (z - 1050) / 5

    def Y(y):
        return 34 + y / 5

    for l, r, col in [(530, 770, LIGHT), (770, 1330, GREEN), (1330, 1570, LIGHT)]:
        p.rect(Z(l), Y(0), Z(r) - Z(l), 56, col, GRAY, 0.13)
    for z in (770, 1330):
        p.line(Z(z), Y(0), Z(z), Y(280), A, 0.25, (1.8, 1))
    p.dim(Z(770), Z(1330), 27, Y(0), "560", s=3.5)
    p.dim(Y(0), Y(280), 31, Z(530), "280", True, s=3.5)
    p.axis(Z(1050), 32, Z(1050), 58)
    p.axis(Z(1050), 67, Z(1050), 93)
    # 两站投影，保留真实中线，用不同虚线表达异站的重合横筋。
    for flag in (1, -1):
        z = 1050 + 147 * flag
        root = 530 if flag > 0 else 1570
        vert = (
            [(Z(root), Y(55))]
            + [
                (Z(z + 85 * flag * cos(t * pi / 180)), Y(140 + 85 * sin(t * pi / 180)))
                for t in range(-90, 91, 3)
            ]
            + [(Z(root), Y(225))]
        )
        p.layer = "钢筋"
        p.pathline(
            vert, DARK if flag > 0 else B, 0.35, None, None if flag > 0 else (3, 1)
        )
    for b in E:
        if b.mark not in ("E10", "E11", "E12", "E13"):
            continue
        _, y, z = b.path.start
        for zz in (z, z + 2100):
            if 530 <= zz <= 1570:
                p.rebar(Z(zz), Y(y), b.d, 5, b.mark)
    p.dim(Z(903), Z(1197), 65, 69, "直段交错 294", s=3.2)
    p.dim(Z(818), Z(1282), 99, 91, "投影搭接 464", s=3.4)
    p.leader(Z(1282), Y(140), 203, 62, "R85　正侧 E8", DARK, 45)
    p.leader(Z(818), Y(140), 83, 63, "R85　邻梁 E8", B, 45)
    p.leader(Z(1120), Y(110), 174, 51, "E13", AMBER, 22)
    p.small(54, 38, "本梁", DARK)
    p.small(221, 38, "邻梁", B)
    p.small(
        143,
        106,
        "界面按凿毛、清洗、湿润并消除积水的顺序验收。禁止割断、现场热弯或强行纠偏。",
        GRAY,
        "c",
        wid=216,
    )
    p.line(252, 14, 252, 110, HAIR, 0.22)
    p.title(258, 17, "2", "交错布置　俯视", "1∶10")
    x0 = 261
    Y2 = lambda z: 60 + (z - 1050) / 10

    def X2(u):
        return x0 + (u + 560) / 10

    p.rect(x0, Y2(718), 137, Y2(1382) - Y2(718), LIGHT, GRAY, 0.13)
    p.rect(x0, Y2(770), 137, 56, GREEN, GRAY, 0.13)
    arr = slab_stations()[0]
    for z in (850, 980, 1120, 1250):
        p.steel([(X2(-503), Y2(z)), (x0 + 137, Y2(z))], AMBER)
    for i, u in enumerate(arr):
        if u > 790:
            break
        arrz = (718, 1282) if i % 2 == 0 else (1382, 818)
        p.steel([(X2(u), Y2(z)) for z in arrz], DARK if i % 2 == 0 else B)
        p.dot(X2(u), Y2(arrz[1]), 0.53, DARK if i % 2 == 0 else B)
    p.dim(X2(-380), X2(600), 24.7, 27, "10 × 98 = 980", s=3.1)
    for l, r in ((-282, -86), (110, 306)):
        p.dim(X2(l), X2(r), 99.5, 93, "196", s=3.05)
    p.small(
        329,
        106,
        "橙线为两层芯筋合投影。各片同一 u 站同向伸出，下一站反向。",
        GRAY,
        "c",
        wid=142,
    )
    p.line(24, 111, 406, 111, HAIR, 0.24)
    p.title(26, 119, "3", "板内钢筋轴线与弯模")
    p.txt(
        26,
        130,
        [
            "*3.1　横筋 E8 与 E9",
            "E8　Φ16，双肢 y = 55、225，弧心 y = 140。",
            "向正侧时 z 从 −720 至 1197，弧顶至 1282。",
            "首站 −448 向正侧。中间 −380～19220 @98，",
            "末站 19288。共 203 站，端两档各 68。",
            "E9　闭合箍 Φ12，轴线 z = ±718，y = 86、194。",
            "定位 −497，−331～9273 @196，9371。",
            "前 51 站以 u = 9420 镜像补右半，共 103 站。",
            "*3.2　板内纵筋 E10～E13",
            "顶排 y = 105，z = −686、−610～610 @61、686，",
            "按 E10 起，E10、E11 依次交错，共 23 根。",
            "底排 E12　y = 175，z = ±654 及 −540～540 @120。",
            "E13　y = 110、170，各排 z = 850、980、1120、1250。",
            "*3.3　箍筋形状",
            "E5、E9 均为轴线 R37.5，双 135°，尾长 72、60。",
            "反弧纵向错层 16，E5 投影弦 237，E9 投影弦 240。",
            "E9 的 u 为名义中心，主面后退 8，回头前进 8。",
            "E5 的 u 为主面，端钩交错。精确三点弧见轴线表。",
        ],
        w=117,
        lead=6.8,
    )
    p.line(149, 115, 149, 252, HAIR, 0.22)
    p.title(155, 119, "4", "腹板穿筋孔　同一梁端与跨中分区", "1∶10")
    for i, (tag, ys) in enumerate((("H1、H3", g.HOLE_Y), ("H2", g.HOLE_MID))):
        x = 177 + i * 47
        y = 126
        p.rect(x - 16, y, 32, 125, LIGHT, INK, 0.13)
        p.small(x, 129, tag, DARK, "c", s=2.8)
        p.axis(x, y + 6, x, 239)
        for z in (-4.9, 4.9):
            p.axis(x + z, y + 4, x + z, 246)
            for depth in ys:
                yy = y + (depth - g.T) / 10
                p.dot(x + z, yy, 2.7, WHITE, B, 0.22)
                p.line(x + z - 2, yy, x + z + 2, yy, GRAY, 0.13)
        p.dim(x - 4.9, x + 4.9, 246, 243, "98", s=3)
    p.title(250, 119, "5", "穿孔定位表　每片 28 孔")
    box = [
        ["位置", "孔号", "两列 u", "各列 y"],
        *[
            [
                f"H{i + 1}",
                number,
                "、".join(
                    str(v).replace("-", "−") for v in g.HOLE_U[i * 2 : i * 2 + 2]
                ),
                "、".join(map(str, g.HOLE_MID if i == 1 else g.HOLE_Y)),
            ]
            for i, number in enumerate(("01～08", "09～20", "21～28"))
        ],
    ]
    p.gridtab(250, 127, [18, 24, 35, 78], box, ht=9, left=(3,), focus=(2,))
    p.txt(
        250,
        171,
        [
            "*5.1　放样与通孔",
            "每列先按 u、后按 y 递增编号，孔号前缀 D-H-。表内 y 均自梁顶向下量。",
            "孔模直径 54，沿 z 贯穿腹板 420。两口径向偏差均控制在 2 以内。",
            "实测净径 53～55，整列 Φ46 硬通规，D1 实测外包不大于 36。",
            f"弦内竖距 {g.PORT_STEP}，六片就位后同网复测。计安装偏差，成对孔模净距不小于 32。",
            "*5.2　检验顺序",
            "定位板复核 → 通规 → 试穿 → 端锚试装 → 压浆与密实检验 → 横隔成形。",
            "净环隙按最不利值 6.5 试配。压力、持时及检验带由专项试验确定。",
            "每孔核对留浆，分查两口及中段密实度。08、24 孔加查孔底及斜下缘。",
            "!封闭前逐一核对端板安装空间、排气路径和保护层。未验收孔列暂停转序。",
            "*5.3　接缝施工",
            "预制梁与整体连接混凝土龄期差不得超过三个月。试穿芯筋后复查界面。",
        ],
        w=155,
        lead=6.55,
    )
    return p.finish()


def cross():
    p = Plate(3)
    p.title(26, 17, "1", "贯通弦筋全幅布置　沿桥向看中横隔梁 H2", "1∶40")

    def Z(z):
        return 181.5 + (z - 1050) / 40

    def Y(y):
        return 38 + y / 40

    p.dim(Z(cb.LEFT - 210), Z(cb.RIGHT + 210), 26, 34, "D1　11340", s=3.45)
    for z in cb.GIRDERS:
        p.base(
            Z(z),
            Y(0),
            40,
            1050 if z == cb.GIRDERS[0] else 770,
            1050 if z == cb.GIRDERS[-1] else 770,
            LIGHT,
        )
        p.axis(Z(z), Y(-120), Z(z), Y(1940))
        p.lab(Z(z), 90, "G" + str(cb.GIRDERS.index(z) + 1), 3.2, INK, "c")
        if z < cb.GIRDERS[-1]:
            p.rect(Z(z + 210), Y(280), 1680 / 40, 1250 / 40, None, GRAY, 0.13)
            p.rect(Z(z + 770), Y(0), 560 / 40, 280 / 40, GREEN, A, 0.13)
    for row in cb.plates():
        if row["row"] != 2:
            continue
        p.rect(
            Z(row["z"] - row["t"] / 2),
            Y(row["y"] - row["h"] / 2),
            row["t"] / 40,
            row["h"] / 40,
            AMBER,
        )
    for v in g.HOLE_MID:
        p.steel([(Z(cb.LEFT - 210), Y(v)), (Z(cb.RIGHT + 210), Y(v))], B)
    for j in (0, 1, 2, 3, 4):
        xx = cb.GIRDERS[j] + 210 + 48
        for i in range(17):
            p.steel([(Z(xx + 99 * i), Y(332)), (Z(xx + 99 * i), Y(1478))], DARK)
    p.dim(
        Z(cb.LEFT), Z(cb.RIGHT), 97, 92, "腹板外侧面间距 10920　两端各伸出 210", s=3.5
    )
    p.line(342, 14, 342, 100, HAIR, 0.22)
    p.title(346, 17, "2", "D 组件数量")
    tab = [["号", "径", "根", "长 / 根", "kg"]]
    cd = D["cross"]
    for r in cd["rows"]:
        tab.append(
            [r["mark"], r["d"], r["n"], f"{r['length']:.1f}", f"{r['mass']:.1f}"]
        )
    p.gridtab(346, 24, [8, 7, 10, 17, 17], tab, ht=7.6, sz=3.25, focus=(1,))
    p.txt(
        346,
        60,
        [
            f"三道合计 {cd['n']} 根，{cd['mass']:.1f} kg。",
            f"另有端板 12 块，试算 {cd['plate_total']:.1f} kg。",
            "不含螺母、封锚及局部加强。",
            "D1 按通长直条计，不设中间接头。",
            "先定位 D2、D3，再从桥外穿筋。",
            "预留不少于 12 m 直线作业区。",
        ],
        w=59,
        lead=6.7,
    )
    p.line(24, 102, 406, 102, HAIR, 0.22)
    p.title(26, 109, "3", "中横隔梁单格立面　梁间净段", "1∶10")
    y = 121

    def X(z):
        return 33 + z / 10

    def Y(depth):
        return y + (depth - g.T) / 10

    p.rect(X(0), y, 168, 125, "#F9FBFB", INK, 0.13)
    p.rect(X(-60), y, 6, 125, SOFT, GRAY, 0.13)
    p.rect(X(1680), y, 6, 125, SOFT, GRAY, 0.13)
    for yy in g.HOLE_MID:
        p.steel([(X(-60), Y(yy)), (X(1740), Y(yy))], B)
    for j in range(17):
        xx = 48 + j * 99
        if 54 < X(xx) < 178:
            p.steel([(X(xx), Y(332)), (X(xx), 211)], DARK)
            p.steel([(X(xx), 218), (X(xx), Y(1478))], DARK)
        else:
            p.steel([(X(xx), Y(332)), (X(xx), Y(1478))], DARK)
    for j in range(8):
        yy = 639 + j * 66
        p.steel([(X(60), Y(yy)), (X(1620), Y(yy))], A)
    p.dim(X(0), X(1680), 117, y, "1680 = 48 + 16 × 99 + 48", s=3.3)
    p.dim(Y(280), Y(1530), 215, 207, "1250", True, s=3.35)
    p.rect(54, 211, 124, 7, WHITE)
    p.small(116, 214.5, "D2　每格 17 道 Φ12　　D3　每格 8 道 Φ12 @66", DARK, "c")
    p.small(
        117,
        251,
        "两端 H1、H3 每弦 4Φ32，取消深度 572、1168 两排。其余同 H2。",
        GRAY,
        "c",
    )
    p.line(219, 106, 219, 252, HAIR, 0.22)
    p.title(224, 109, "4", "H2 横截面", "1∶10")
    x = 246

    def X(u):
        return x + u / 10

    p.rect(x - 16, y, 32, 125, "#F9FBFB", INK, 0.13)
    p.axis(x, 118, x, 245.3)
    for yy in g.HOLE_MID:
        for u in (-49, 49):
            p.rebar(X(u), Y(yy), 32, 10, "D1")
    d2 = next(b for b in XBAR if b.mark == "D2")
    p.cable(d2, lambda u, y, z: (X(u - cb.ROWS[0]), Y(y)))
    for j in range(8):
        for u in (-80, 80):
            p.rebar(X(u), Y(639 + j * 66), 12, 10, "D3")
    p.dim(X(-160), X(160), 117, y, "320", s=3.2)
    p.dim(X(-49), X(49), 251, 246, "98", s=3.2)
    p.line(267, 106, 267, 252, HAIR, 0.22)
    p.title(272, 109, "5", "端板及工具占位　仅作试装设计", "1∶5")
    for j, (x0, key) in enumerate(((302, 1), (371, 2))):
        plate = next(z for z in cd["plates"] if z["row"] == key and z["pair"] == 1)
        dy = plate["h"] / 5
        cy = 155
        p.rect(x0 - 28, cy - dy / 2, 56, dy, LIGHT, INK, 0.13)
        for yy in g.HOLE_Y[:2] if key == 1 else g.HOLE_MID[:3]:
            yy = cy + (yy - plate["y"]) / 5
            for xx in (-9.8, 9.8):
                p.dot(x0 + xx, yy, 4.2, WHITE, B, 0.24)
                p.dot(x0 + xx, yy, 7.2, None, AMBER, 0.23)
                p.layer = "工具"
                p.pathline(
                    [
                        (x0 + xx + 8.4 * cos(t * pi / 90), yy + 8.4 * sin(t * pi / 90))
                        for t in range(181)
                    ],
                    GRAY,
                    0.13,
                    None,
                    (1.5, 0.7),
                )
        p.dim(x0 - 28, x0 + 28, cy - dy / 2 - 3, cy - dy / 2, "280", s=2.7)
        p.dim(cy - dy / 2, cy + dy / 2, x0 + 31.5, x0 + 28, plate["h"], True, s=2.75)
        p.small(
            x0,
            195,
            f"{'H1、H3' if j == 0 else 'H2'} 上弦　{plate['holes']} 孔",
            DARK,
            "c",
        )
    p.txt(
        272,
        202,
        [
            "板厚 95，板底找平 20。图示孔径 42，承压外径 72，工具外径 84。",
            "下弦孔中心按 E-03，板中心取该组顶、底排平均值。四角剩余净距须实测。",
            "D2 中心距横隔中面 98，y = 332～1478。D3 中心距中面 80，",
            "y = 639～1101 @66，距两端面 60。D2、D3 轴线弯曲半径均为 37.5，",
            "双钩 135°，尾直 72，接头反弧分别错层 16、18。图内为主面投影。",
            "!单根弦筋全强度传力目标 265.4 kN。钢板、抗劈裂和封锚须另行设计。",
            "!端锚净截面、滑移与疲劳试验，以及整体节点专项审查完成前不得施工。",
        ],
        w=133,
        lead=7.15,
    )
    return p.finish()


def plots():
    return [f() for f in (general, elevation, wet_and_bore, cross)]


if __name__ == "__main__":
    for sheet in plots():
        print(sheet.name, len(sheet.log))
