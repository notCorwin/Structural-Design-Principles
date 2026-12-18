"""纸面按毫米自左上起算。图解、对比曲线和构造图统一从交付数据取值。"""

from __future__ import annotations

import json
import sys
from math import atan2, cos, sin
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from inspection import COURSE, DATA, DOCS, read

sys.path.insert(0, str(COURSE.parent))
from sheet import FS

ART = Path(__file__).parent / "图件"
D = json.loads((DATA / "工程方案.json").read_text(encoding="utf-8"))
C = json.loads(COURSE.read_text(encoding="utf-8"))
INK = "#172F3B"
DARK = "#154C61"
A = "#007C79"
B = "#B1442B"
AMBER = "#AD7316"
GRAY = "#536D79"
LIGHT = "#EAF2F3"
HAIR = "#B6C9CD"
SOFT = "#DDE8EA"
WHITE = "#FFFFFF"
STEEL = "#184459"
WARM = "#FBEDE4"
GREEN = "#D2EDE8"
GOLD = "#F3D391"


def rows(k):
    return read(next(DATA.glob(f"E{k:02}-*.csv")))


def marks(k):
    return read(DOCS / f"{k}-逐根钢筋.csv")


def tone(c1, c2, f):
    return "#" + "".join(
        f"{round(int(c1[k : k + 2], 16) * (1 - f) + int(c2[k : k + 2], 16) * f):02x}"
        for k in (1, 3, 5)
    )


class Pen:
    def __init__(self, name, H, W=166, title="", paper=False):
        ART.mkdir(exist_ok=True)
        self.name = name
        self.h = H
        self.w = W
        self.paper = paper
        self.path = ART / (name + ".pdf")
        self.c = canvas.Canvas(
            str(self.path), pagesize=(W * mm, H * mm), invariant=1, pageCompression=1
        )
        self.c.setAuthor(C["项目"]["name"])
        self.c.setTitle(title or name)
        self.c.setLineJoin(1)
        self.c.setLineCap(1)
        self.layer = "画面"
        self.log = []

    def xy(self, x, y):
        return (x * mm, (self.h - y) * mm)

    def pen(self, c, w, fill, dash):
        if c:
            self.c.setLineWidth(w * mm)
            self.c.setStrokeColor(HexColor(c))
            self.c.setDash([a * mm for a in dash] if dash else [])
        if fill:
            self.c.setFillColor(HexColor(fill))

    def pathline(self, points, c=INK, w=0.23, fill=None, dash=None, close=False):
        pts = list(points)
        if not pts:
            return
        self.pen(c, w, fill, dash)
        p = self.c.beginPath()
        p.moveTo(*self.xy(*pts[0]))
        for pt in pts[1:]:
            p.lineTo(*self.xy(*pt))
        if close:
            p.close()
        self.c.drawPath(p, int(bool(c)), int(bool(fill)))
        if self.paper:
            self.log.append(["p", self.layer, pts, c, w, fill, dash, close])

    def line(self, x, y, x2, y2, c=INK, w=0.23, dash=None):
        self.pathline([(x, y), (x2, y2)], c, w, None, dash)

    def rect(self, x, y, dx, dy, fill=None, c=None, w=0.13):
        self.pathline(
            [(x, y), (x + dx, y), (x + dx, y + dy), (x, y + dy)], c, w, fill, close=True
        )

    def dot(self, x, y, r=0.6, c=A, edge=None, w=0.16):
        self.pen(edge, w, c, None)
        self.c.circle(*self.xy(x, y), r * mm, int(bool(edge)), int(bool(c)))
        if self.paper:
            self.log.append(["o", self.layer, x, y, r, c, edge, w])

    def text(
        self, x, y, v, s=3, c=INK, align="l", bold=False, ang=0, maxw=None, tech=False
    ):
        v = str(v)
        font = "b" if bold else "m"
        stretch = 1
        if tech and FS:
            font = "engineering"
            stretch = 0.91
            v = v.replace("−", "-").replace("–", "-")
            bad = [
                t for t in v if ord(t) not in pdfmetrics.getFont(font).face.charWidths
            ]
            if bad:
                raise ValueError((self.name, v, bad))
        if maxw:
            stretch = min(stretch, maxw / (pdfmetrics.stringWidth(v, font, s) or 0.01))
        if stretch < 0.63:
            raise ValueError((self.name, v, stretch))
        dy = 0.34 * s
        if self.paper:
            self.log.append(
                ["t", self.layer, x, y, v, s, c, align, bold, ang, stretch, tech]
            )
        cc = self.c
        cc.saveState()
        cc.translate(*self.xy(x, y))
        cc.rotate(ang)
        cc.scale(stretch, 1)
        cc.setFont(font, s * mm)
        cc.setFillColor(HexColor(c))
        dx = {"c": -0.5, "l": 0, "r": -1}[align] * pdfmetrics.stringWidth(
            v, font, s * mm
        )
        cc.drawString(dx, -dy * mm, v)
        cc.restoreState()

    def lab(self, x, y, v, s=3, c=INK, al="l", w=None):
        self.text(x, y, v, s, c, al, True, maxw=w)

    def arrow(self, x, y, X, Y, c=INK, w=0.22, tip=1.7, double=False):
        self.line(x, y, X, Y, c, w)

        def head(x, y, X, Y):
            ang = atan2(Y - y, X - x)
            self.pathline(
                [
                    (X - tip * cos(ang + 0.24), Y - tip * sin(ang + 0.24)),
                    (X, Y),
                    (X - tip * cos(ang - 0.24), Y - tip * sin(ang - 0.24)),
                ],
                c,
                0.11,
                c,
                close=True,
            )

        head(x, y, X, Y)
        if double:
            head(X, Y, x, y)

    def dim(self, x, X, y, ref, label, vertical=False, s=2.8, c=GRAY, place=None):
        def uv(a, b):
            return (b, a) if vertical else (a, b)

        for a in (x, X):
            self.line(*uv(a, ref), *uv(a, y + (1 if y > ref else -1) * 1.5), c, 0.13)
        if abs(X - x) > 7:
            self.arrow(*uv(x, y), *uv(X, y), c, 0.13, 1.65, True)
        else:
            self.line(*uv(x - 3, y), *uv(X + 3, y), c, 0.13)
            self.arrow(*uv(x - 3, y), *uv(x, y), c, 0.13, 1.5)
            self.arrow(*uv(X + 3, y), *uv(X, y), c, 0.13, 1.5)
        self.text(
            *uv((x + X) / 2 if place is None else place, y - s * 0.73),
            label,
            s,
            c,
            "c",
            ang=90 if vertical else 0,
            tech=self.paper,
        )

    def finish(self):
        self.c.showPage()
        self.c.save()
        return self

    def flag(self, x, y, title, c=DARK):
        self.rect(x, y - 1.5, 1, 3.3, c)
        self.lab(x + 2.6, y, title, 3.25, c)

    def tag(self, x, y, c, label):
        self.line(x, y, x + 6, y, c, 0.7)
        self.text(x + 8, y, label, 2.8, GRAY)

    def axes(self, box, xt, yt, xs=None, ys=None):
        x, y, w, h = box
        xm, xM = xs or (xt[0], xt[-1])
        ym, yM = ys or (yt[0], yt[-1])

        def pt(i, j):
            return (x + w * (i - xm) / (xM - xm), y + h * (yM - j) / (yM - ym))

        for j in yt:
            self.line(*pt(xm, j), *pt(xM, j), HAIR if j == 0 else SOFT, 0.2)
            self.text(x - 1.8, pt(0, j)[1], f"{j:g}", 2.6, GRAY, "r")
        for i in xt:
            xx = pt(i, 0)[0]
            self.line(xx, y + h, xx, y + h + 1, GRAY, 0.2)
            self.text(xx, y + h + 3.3, f"{i:g}", 2.6, GRAY, "c")
        self.line(x, y + h, x + w, y + h, GRAY, 0.18)
        return pt
