"""复画主梁配筋图、米格底图及计算书插图。依赖 reportlab、ezdxf。
A3 布局以纸面毫米绘制，模型空间用原尺寸。PDF 使用本机可嵌入的中文 TTF。
"""

from __future__ import annotations

import itertools
import math
import os
from math import cos, hypot, radians, sin
from pathlib import Path
from types import SimpleNamespace

import ezdxf
from ezdxf import units as EU
from ezdxf.enums import TextEntityAlignment as TA
from ezdxf.math import bulge_to_arc
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from project import PLAN_SIZE, ROOT, read_data

info = SimpleNamespace(**read_data()["项目"])
OUT = ROOT.parent
FIG = ROOT / "插图"
FIG.mkdir(exist_ok=True)


def fontpath(env, files):
    for q in [
        os.environ.get(env, ""),
        *(str(Path.home() / "Library" / "Fonts" / f) for f in files),
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]:
        if q and Path(q).is_file():
            return q
    raise RuntimeError("请用 BEAM_FONT、BEAM_BOLD 指定可用中文 TrueType 文件。")


pdfmetrics.registerFont(
    TTFont("m", fontpath("BEAM_FONT", ["HarmonyOS_SansSC_Regular.ttf", "MiSans_0.ttf"]))
)
pdfmetrics.registerFont(
    TTFont("b", fontpath("BEAM_BOLD", ["MiSans Medium.ttf", "HarmonyOS_SansSC_Regular.ttf"]))
)
# 施工图的仿宋字体不随包分发，给 CAD 写入字体文件名。
FS = next(
    (
        v
        for v in (
            os.environ.get("BEAM_FANGSONG"),
            Path.home() / "Library/Fonts/仿宋_GB2312.ttf",
            Path("C:/Windows/Fonts/simfang.ttf"),
            Path("C:/Windows/Fonts/simfang_GB2312.ttf"),
        )
        if v and Path(v).is_file()
    ),
    None,
)
if FS:
    pdfmetrics.registerFont(TTFont("engineering", str(FS)))


def paper_text(t, sz):
    """字高按纸面毫米分档，仿宋汉字按字高系列配长体字宽，数字直立。"""
    size = min((2.5, 3.5, 5.0), key=lambda n: abs(sz - n))
    is_number = all(ord(c) < 128 or c in "×°Φφ±" for c in t)
    f = "m" if is_number else "engineering"
    if not is_number and not FS:
        raise ValueError("A3 图需仿宋字体，请设置 BEAM_FANGSONG 为可嵌入的仿宋 TTF 路径")
    width = 0.94 if is_number else {2.5: 0.72, 3.5: 2.5 / 3.5, 5.0: 0.7}[size]
    return f, size, width, pdfmetrics.stringWidth(t, f, size) * width


def pen(ly, wt):
    """纸空间仅三种线宽。内图框 0.70，钢筋、剖切符号及粗线 0.35，构件轮廓和细线 0.13。"""
    if not wt:
        return 0
    if ly == "border" and wt > 0.4:
        return 0.7
    if ly in ("axis", "hidden", "dim", "conc"):
        return 0.13
    if ly in ("rebar", "slant", "mesh", "stirrup"):
        return 0.35
    if ly in ("section", "text") and wt > 0.3:
        return 0.35
    return 0.35 if wt >= 0.3 else 0.13


K = "#141F29"
DK = "#0B1722"
BL = "#104D73"
CY = "#086972"
RED = "#9F402D"
MUT = "#526877"
ST = "#637786"
LT = "#9EAFB7"
FILL = "#EBF1F3"
WHITE = "#FFFFFF"
# S-01 施工图采用纯工程黑白墨色，靠国标线宽分级体现主次层次。
INK = "#000000"
AUX = "#1A1A1A"
SUB = "#333333"
FINE = "#4D4D4D"
LAYER = {
    "border": ("S-FRAME", 7, "Continuous", 70),
    "title": ("S-TITLE", 7, "Continuous", 13),
    "conc": ("S-CONC", 7, "Continuous", 13),
    "hidden": ("S-HIDDEN", 8, "DASHED2", 13),
    "axis": ("S-AXIS", 8, "CENTER2", 13),
    "rebar": ("S-BAR", 2, "Continuous", 35),
    "slant": ("S-DIAG", 6, "Continuous", 35),
    "stirrup": ("S-TIES", 4, "Continuous", 35),
    "mesh": ("S-MESH", 3, "Continuous", 35),
    "section": ("S-SECT", 7, "Continuous", 35),
    "dim": ("S-DIMS", 3, "Continuous", 13),
    "text": ("S-TEXT", 7, "Continuous", 13),
    "barref": ("S-REF", 5, "Continuous", 13),
    "table": ("S-TABLE", 7, "Continuous", 13),
    "line": ("S-CONC", 7, "Continuous", 13),
}
PAPER_DASH = {
    (4, 1, 0.7, 1): "TB-CENTER",
    (3, 0.8, 0.6, 0.8): "TB-CENTER-S",
    (2, 1): "TB-HIDDEN",
    (1, 0.5): "TB-HIDDEN-S",
    (0.72, 0.55): "TB-GUIDE",
}
WIDTHS = [
    0,
    5,
    9,
    13,
    15,
    18,
    20,
    25,
    30,
    35,
    40,
    50,
    53,
    60,
    70,
    80,
    90,
    100,
    106,
    120,
    140,
    158,
    200,
    211,
]


def attr(layer, wt, lt=None, ltscale=None):
    name, _, _, _ = LAYER[layer]
    d = {"layer": name, "lineweight": min(WIDTHS, key=lambda v: abs(wt * 100 - v))}
    if lt:
        d["linetype"] = lt
    if ltscale is not None:
        d["ltscale"] = ltscale
    return d


def paperdoc():
    doc = ezdxf.new("R2013", setup=True, units=EU.MM)
    # 纸空间线型用实长毫米，使中心线、隐线和短投影线印出后均能分辨。
    for key, pattern in PAPER_DASH.items():
        doc.linetypes.add(
            pattern, [sum(key), *(v if i % 2 == 0 else -v for i, v in enumerate(key))]
        )
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LWDISPLAY"] = 1
    doc.header["$PDMODE"] = 0
    doc.header["$LTSCALE"] = 1.0
    doc.header["$PSLTSCALE"] = 1
    doc.header["$TILEMODE"] = 0
    doc.styles.new(
        "CHINESE", dxfattribs={"font": Path(FS).name if FS else "simfang.ttf", "width": 0.5}
    )
    doc.styles.new("DIGITS", dxfattribs={"font": "Arial.ttf", "width": 0.69})
    doc.header["$TEXTSTYLE"] = "CHINESE"
    # 自定义毫米标注样式（dimlfac=1.0），避免 EZDXF 默认 100 倍换算导致模型标注失真。
    ds = doc.dimstyles.new("TBEAM_MM")
    ds.dxf.dimlfac = 1.0
    ds.dxf.dimtxsty = "CHINESE"
    ds.dxf.dimtxt = 2.5
    ds.dxf.dimasz = 1.5
    ds.dxf.dimexe = 1.0
    ds.dxf.dimexo = 0.7
    ds.dxf.dimgap = 0.55
    ds.dxf.dimdec = 1
    ds.dxf.dimzin = 8
    ds.dxf.dimdsep = ord(".")
    ds.dxf.dimtad = 1
    ds.dxf.dimtih = 0
    ds.dxf.dimtoh = 0
    ds.dxf.dimclrd = 256
    ds.dxf.dimclre = 256
    ds.dxf.dimclrt = 256
    doc.dimstyles.get("EZDXF").dxf.dimlfac = 1.0
    doc.dimstyles.get("EZDXF").dxf.dimdsep = ord(".")
    doc.dimstyles.get("EZDXF").dxf.dimtxsty = "CHINESE"
    seen = set()
    for name, col, ltype, lw in LAYER.values():
        if name not in seen:
            seen.add(name)
            doc.layers.add(name, color=col, linetype=ltype, lineweight=lw)
    doc.layouts.rename("Layout1", "S-01 A3")
    ly = doc.layouts.get("S-01 A3")
    ly.page_setup(size=PLAN_SIZE, margins=(0, 0, 0, 0), units="mm", scale=(1, 1), name="ISO_A3")
    ly.dxf_layout.dxf.taborder = 1
    for vp in ly.query("VIEWPORT"):
        vp.dxf.layer = "DEFPOINTS"
    return doc, ly


# 绘图输入坐标原点位于纸张左上，各线宽单位为纸面 mm。
class Sheet:
    def __init__(self, file, w, h, title, layout=None, *, actual_size=False):
        self.w, self.h, self.file, self.lo = w, h, file, layout
        self.pdf = canvas.Canvas(
            str(file),
            pagesize=(w * mm, h * mm),
            pageCompression=1,
            invariant=1,
            pdfVersion=(1, 6) if actual_size else None,
        )
        if actual_size:
            self.pdf.setViewerPreference("PrintScaling", "None")
        self.pdf.setTitle(title)
        self.pdf.setAuthor(f"{info.name} · {info.student}")
        self.pdf.scale(mm, mm)
        self.pdf.setLineCap(0 if layout is not None else 1)
        self.pdf.setLineJoin(1)
        self.labels = []

    def xy(self, p):
        return (p[0], self.h - p[1])

    def line(self, x1, y1, x2, y2, wt=0.2, col=K, dash=(), ly="line", lt=None, ltscale=None):
        if self.lo is not None:
            wt = pen(ly, wt)
        if hypot(x2 - x1, y2 - y1) < 0.001:
            return
        p = self.pdf
        p.setStrokeColor(HexColor(col))
        p.setLineWidth(wt)
        p.setDash(dash)
        p.line(x1, self.h - y1, x2, self.h - y2)
        if self.lo is not None:
            if lt:
                self.lo.add_line(
                    self.xy((x1, y1)), self.xy((x2, y2)), dxfattribs=attr(ly, wt, lt, ltscale)
                )
            elif dash:
                ltype = PAPER_DASH[tuple(dash)]
                self.lo.add_line(
                    self.xy((x1, y1)), self.xy((x2, y2)), dxfattribs=attr(ly, wt, ltype, 1)
                )
            else:
                self.lo.add_line(
                    self.xy((x1, y1)), self.xy((x2, y2)), dxfattribs=attr(ly, wt, "Continuous")
                )

    def poly(self, pts, wt=0.2, col=K, ly="line", close=False, fill=None, dxf_fill=True):
        if self.lo is not None:
            wt = pen(ly, wt)
        if len(pts) < 2:
            return
        p = self.pdf
        path = p.beginPath()
        path.moveTo(*self.xy(pts[0]))
        for pt in pts[1:]:
            path.lineTo(*self.xy(pt))
        if close:
            path.close()
        p.setLineWidth(max(0.01, wt))
        p.setStrokeColor(HexColor(col))
        p.setDash([])
        if fill:
            p.setFillColor(HexColor(fill))
        p.drawPath(path, stroke=int(wt > 0), fill=int(bool(fill)))
        if self.lo is not None:
            if wt:
                self.lo.add_lwpolyline(
                    [self.xy(v) for v in pts], close=close, dxfattribs=attr(ly, wt)
                )
            if dxf_fill and fill and fill not in (FILL, WHITE):
                ha = self.lo.add_hatch(color=256, dxfattribs=attr(ly, 0.13))
                ha.paths.add_polyline_path([self.xy(v) for v in pts], is_closed=True)

    def curve(self, points, wt, col, ly):
        """纸面坐标向下，凸度按 CAD 的向上坐标系给出。两种输出共用切点。"""
        if self.lo is not None:
            wt = pen(ly, wt)
        vertices = [(x, self.h - y, q) for x, y, q in points]
        p = self.pdf
        path = p.beginPath()
        path.moveTo(*vertices[0][:2])
        for (x, y, q), (xx, yy, _) in itertools.pairwise(vertices):
            if not q:
                path.lineTo(xx, yy)
                continue
            (cx, cy), a0, a1, r = bulge_to_arc((x, y), (xx, yy), q)
            # ezdxf 总按逆时针返回起终角，顺时针弯弧从 a1 出发。
            path.arcTo(
                cx - r,
                cy - r,
                cx + r,
                cy + r,
                math.degrees(a0 if q > 0 else a1),
                math.degrees(4 * math.atan(q)),
            )
        p.setLineWidth(wt)
        p.setStrokeColor(HexColor(col))
        p.setDash([])
        p.drawPath(path, stroke=1, fill=0)
        if self.lo is not None:
            self.lo.add_lwpolyline(vertices, format="xyb", dxfattribs=attr(ly, wt))

    def rect(self, x, y, w, h, wt=0.2, col=K, fill=None, ly="line"):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], wt, col, ly, True, fill)

    def circle(self, x, y, r, wt=0.2, col=K, fill=None, ly="line", dxf_fill=True):
        if self.lo is not None:
            wt = pen(ly, wt)
        p = self.pdf
        p.setLineWidth(max(0.01, wt))
        p.setDash([])
        p.setStrokeColor(HexColor(col))
        if fill:
            p.setFillColor(HexColor(fill))
        p.circle(x, self.h - y, r, stroke=int(wt > 0), fill=int(bool(fill)))
        if self.lo is not None:
            if wt:
                self.lo.add_circle(self.xy((x, y)), r, dxfattribs=attr(ly, wt))
            if dxf_fill and fill and fill not in (WHITE, FILL):
                ha = self.lo.add_hatch(color=256, dxfattribs=attr(ly, 0.13))
                ha.paths.add_edge_path().add_arc(self.xy((x, y)), r, 0, 360)

    def text(
        self,
        x,
        y,
        t,
        sz=2.8,
        align="c",
        col=K,
        bold=False,
        angle=0,
        bg=False,
        limit=None,
        ly="text",
        dxf=True,
    ):
        t = str(t)
        if self.lo is not None:
            f, sz, stretch, w = paper_text(t, sz)
            if limit and w > limit:
                stretch *= limit / w
                w = limit
        else:
            f = "b" if bold else "m"
            stretch = 1.0
            w = pdfmetrics.stringWidth(t, f, sz)
            if limit and w > limit:
                sz *= limit / w
                w = limit
        for ch in t:
            if ord(ch) not in pdfmetrics.getFont(f).face.charWidths and not ch.isspace():
                raise ValueError("缺字 " + ch + " " + t)
        shift = {"l": 0, "c": -0.5, "r": -1}[align] * w
        p = self.pdf
        p.saveState()
        p.translate(*self.xy((x, y)))
        p.rotate(angle)
        if bg:
            p.setFillColor(HexColor(WHITE if bg is True else bg))
            p.rect(shift - 0.45, -0.58 * sz, w + 0.9, 1.13 * sz, stroke=0, fill=1)
        p.setFillColor(HexColor(col))
        if self.lo is None:
            p.setFont(f, sz)
            p.drawString(shift, -0.355 * sz, t)
        else:
            p.translate(shift, 0)
            p.scale(stretch, 1.10 if f == "engineering" else 1.16)
            p.setFont(f, sz)
            if f == "engineering":
                # 少量加粗以便工程小字经黑白打印后笔锋仍清晰。
                p.setStrokeColor(HexColor(col))
                p.setLineWidth(0.053 if sz > 3 else 0.035)
                p.setDash([])
                p.drawString(0, -0.35 * sz, t, mode=2)
            else:
                p.drawString(0, -0.361 * sz, t)
        p.restoreState()
        self.labels.append((x, y, t, sz, shift, w, angle))
        if dxf and self.lo is not None:
            v = self.lo.add_text(
                t,
                height=sz,
                rotation=angle,
                dxfattribs={
                    **attr(ly, 0.13),
                    "style": "CHINESE" if f == "engineering" else "DIGITS",
                    "width": stretch * (0.68 if f == "engineering" else 0.73),
                },
            )
            v.set_placement(
                self.xy((x, y)),
                align={"l": TA.MIDDLE_LEFT, "c": TA.MIDDLE_CENTER, "r": TA.MIDDLE_RIGHT}[align],
            )
        return w

    def finish(self):
        self.pdf.showPage()
        self.pdf.save()
        for x, y, s, sz, l, w, a0 in self.labels:
            if not (0 <= x <= self.w and 0 <= y <= self.h):
                raise ValueError((s, x, y))
        print(self.file.name, len(self.labels), "labels")

    def arrow(self, x, y, angle=0, size=1.8, col=MUT, dxf=True):
        ca = cos(radians(angle))
        sa = sin(radians(angle))
        pts = [
            (x, y),
            (x - size * (ca - 0.16 * sa), y - size * (sa + 0.16 * ca)),
            (x - size * (ca + 0.16 * sa), y - size * (sa - 0.16 * ca)),
        ]
        p = self.pdf
        path = p.beginPath()
        path.moveTo(*self.xy(pts[0]))
        for pt in pts[1:]:
            path.lineTo(*self.xy(pt))
        path.close()
        p.setLineWidth(0.13 if self.lo is not None else 0.06)
        p.setStrokeColor(HexColor(col))
        p.setFillColor(HexColor(col))
        p.setDash([])
        p.drawPath(path, stroke=1, fill=1)
        if dxf and self.lo is not None:
            self.lo.add_solid(
                [self.xy(pts[0]), self.xy(pts[1]), self.xy(pts[2]), self.xy(pts[2])],
                dxfattribs=attr("dim", 0.13),
            )

    def dx(self, x1, x2, y, ref, txt, sz=2.65, ext=True, inside=True):
        if ext:
            for pos in [x1, x2]:
                sign = 1 if y > ref else -1
                self.line(pos, ref + sign * 0.7, pos, y + sign * 1.1, 0.13, MUT, ly="dim")
        self.line(x1, y, x2, y, 0.16, MUT, ly="dim")
        size = min(2.25, (x2 - x1) * 0.2)
        for x, ang in [(x1, 180), (x2, 0)]:
            self.arrow(x, y, ang, size)
        if txt:
            self.text(
                (x1 + x2) / 2,
                y - (sz * 0.67 + 0.16) if inside else y,
                txt,
                sz,
                col=K,
                bg=not inside,
                ly="dim",
            )

    def dy(self, y1, y2, x, ref, txt, sz=2.6, side=-1):
        sign = 1 if x > ref else -1
        for y in [y1, y2]:
            self.line(ref + sign * 0.65, y, x + sign * 1.1, y, 0.13, MUT, ly="dim")
        self.line(x, y1, x, y2, 0.16, MUT, ly="dim")
        for y, ang in [(y1, -90), (y2, 90)]:
            self.arrow(x, y, ang, min(2.2, 0.2 * (y2 - y1)))
        self.text(x + side * (sz * 0.72 + 0.15), (y1 + y2) / 2, txt, sz, col=K, angle=90, ly="dim")

    def cad_dx(
        self,
        x1,
        x2,
        y,
        ref,
        txt=None,
        *,
        scale=1.0,
        sz=2.25,
        ext=True,
        outside=False,
        tx=None,
        ty=None,
        dec=0,
        col=AUX,
        k=1.0,
        shared_right=False,
    ):
        """工程黑白水平尺寸标注：PDF 绘矢量尺寸，DXF 写关联 DIMENSION 实体。"""
        sz = 2.5
        span = abs(x2 - x1)
        if x1 > x2:
            x1, x2 = x2, x1
        p = self.pdf
        if ext:
            sign = 1 if y > ref else -1
            for pos in (x1, x2):
                p.setStrokeColor(HexColor(SUB))
                p.setLineWidth(0.13 * min(1.3, k))
                p.setDash([])
                p.line(pos, self.h - (ref + sign * 0.65 * k), pos, self.h - (y + sign * 1.1 * k))
        p.setStrokeColor(HexColor(SUB))
        p.setLineWidth(0.13)
        p.setDash([])
        if outside or span < 4.2 * k:
            p.line(x1 - 2.2 * k, self.h - y, x2 + 2.2 * k, self.h - y)
            self.arrow(x1, y, 0, 1.45 * k, SUB, dxf=False)
            if not shared_right:
                self.arrow(x2, y, 180, 1.45 * k, SUB, dxf=False)
        else:
            p.line(x1, self.h - y, x2, self.h - y)
            asz = min(1.8 * k, span * 0.22)
            self.arrow(x1, y, 180, asz, SUB, dxf=False)
            self.arrow(x2, y, 0, asz, SUB, dxf=False)
        label_txt = f"{span * scale:.{dec}f}" if txt is None else str(txt)
        lx = (x1 + x2) / 2 if tx is None else tx
        ly_pos = (y - (sz * 0.66 + 0.22 * k)) if ty is None else ty
        self.text(lx, ly_pos, label_txt, sz, "c", col, ly="dim", dxf=False)
        if self.lo is not None:
            ov = {
                "dimlfac": float(scale),
                "dimtxt": 2.5,
                "dimasz": min(1.65 * k, max(1.0 * k, span * 0.22)) if not outside else 1.35 * k,
                "dimexe": 1.0 * k,
                "dimexo": 0.65 * k,
                "dimgap": 0.48 * k,
                "dimdec": dec,
                "dimzin": 8,
                "dimdsep": ord("."),
                "dimtad": 1,
                "dimtih": 0,
                "dimtoh": 0,
            }
            kw = {
                "base": self.xy(((x1 + x2) / 2, y)),
                "p1": self.xy((x1, ref)),
                "p2": self.xy((x2, ref)),
                "dimstyle": "TBEAM_MM",
                "override": ov,
                "dxfattribs": attr("dim", 0.13),
            }
            if txt is not None:
                kw["text"] = str(txt)
            if tx is not None or ty is not None:
                kw["location"] = self.xy((lx, ly_pos))
            self.lo.add_linear_dim(**kw).render()

    def cad_dy(
        self,
        y1,
        y2,
        x,
        ref,
        txt=None,
        *,
        scale=1.0,
        sz=2.25,
        side=-1,
        ext=True,
        outside=False,
        tx=None,
        ty=None,
        dec=0,
        col=AUX,
        rot=90,
        k=1.0,
    ):
        """工程黑白竖向尺寸标注：PDF 绘矢量尺寸，DXF 写关联 DIMENSION 实体。"""
        if y1 > y2:
            y1, y2 = y2, y1
        sz = 2.5
        span = abs(y2 - y1)
        p = self.pdf
        if ext:
            sign = 1 if x > ref else -1
            for pos in (y1, y2):
                p.setStrokeColor(HexColor(SUB))
                p.setLineWidth(0.13 * min(1.3, k))
                p.setDash([])
                p.line(ref + sign * 0.65 * k, self.h - pos, x + sign * 1.1 * k, self.h - pos)
        p.setStrokeColor(HexColor(SUB))
        p.setLineWidth(0.13)
        p.setDash([])
        if outside or span < 4.2 * k:
            p.line(x, self.h - (y1 - 2.0 * k), x, self.h - (y2 + 2.0 * k))
            self.arrow(x, y1, 90, 1.4 * k, SUB, dxf=False)
            self.arrow(x, y2, -90, 1.4 * k, SUB, dxf=False)
        else:
            p.line(x, self.h - y1, x, self.h - y2)
            asz = min(1.8 * k, span * 0.22)
            self.arrow(x, y1, -90, asz, SUB, dxf=False)
            self.arrow(x, y2, 90, asz, SUB, dxf=False)
        label_txt = f"{span * scale:.{dec}f}" if txt is None else str(txt)
        lx = (x + side * (sz * 0.72 + 0.22 * k)) if tx is None else tx
        ly_pos = (y1 + y2) / 2 if ty is None else ty
        self.text(lx, ly_pos, label_txt, sz, "c", col, angle=rot, ly="dim", dxf=False)
        if self.lo is not None:
            ov = {
                "dimlfac": float(scale),
                "dimtxt": 2.5,
                "dimasz": min(1.65 * k, max(1.0 * k, span * 0.22)) if not outside else 1.3 * k,
                "dimexe": 1.0 * k,
                "dimexo": 0.65 * k,
                "dimgap": 0.48 * k,
                "dimdec": dec,
                "dimzin": 8,
                "dimdsep": ord("."),
                "dimtad": 1,
                "dimtih": 0,
                "dimtoh": 0,
            }
            kw = {
                "base": self.xy((x, (y1 + y2) / 2)),
                "p1": self.xy((ref, y1)),
                "p2": self.xy((ref, y2)),
                "angle": 90,
                "dimstyle": "TBEAM_MM",
                "override": ov,
                "dxfattribs": attr("dim", 0.13),
            }
            if txt is not None:
                kw["text"] = str(txt)
            if tx is not None or ty is not None:
                kw["location"] = self.xy((lx, ly_pos))
            self.lo.add_linear_dim(**kw).render()

    def lead(self, pt, elbow, x, txt, sz=2.5, align="l", col=K, dot=False, k=1.0):
        ex, ey = elbow
        px, py = pt
        self.poly([pt, elbow, (x, ey)], 0.15 * min(1.3, k), col, "dim", dxf_fill=False)
        if dot:
            self.circle(px, py, 0.35 * k, 0.06, col, col, "dim")
        else:
            self.arrow(px, py, math.degrees(math.atan2(py - ey, px - ex)), 1.45 * k, col)
        if align == "l":
            tx = min(ex, x) + 0.7 * k
        elif align == "r":
            tx = max(ex, x) - 0.7 * k
        else:
            tx = (ex + x) / 2
        self.text(tx, ey - 1.9, txt, 2.5, align, col=col, ly="text")

    def heading(self, x, y, num, t, sc=""):
        self.text(x, y, num, 3.05, "l", BL, True)
        width = self.text(x + 7.5, y, t, 3.28, "l", DK, True)
        if sc:
            self.text(x + 7.5 + width + 3, y, sc, 2.52, "l", MUT)

    def view_title(self, xc, y, title, scale_txt="", section=None):
        """图名上置。成对断面号之间用 6 mm 细线，双下划线净距 1.41 mm。"""
        tw = paper_text(title, 3.5)[-1]
        sw = paper_text(scale_txt, 2.5)[-1] if scale_txt else 0
        sep = 2.5 if scale_txt else 0
        lead = 14.5 if section else 0
        a = xc - (lead + tw + sw + sep) / 2
        if section:
            self.text(a + 1, y, section, 3.5, col=INK, ly="section")
            self.line(a + 3, y, a + 9, y, 0.13, INK, ly="dim")
            self.text(a + 11, y, section, 3.5, col=INK, ly="section")
        self.text(a + lead, y, title, 3.5, "l", INK, True, ly="text")
        if scale_txt:
            self.text(a + lead + tw + sep, y + 0.22, scale_txt, 2.5, "l", INK, ly="text")
        for dy, wt in ((2.6, 0.5), (4.25, 0.13)):
            self.line(a, y + dy, a + lead + tw, y + dy, wt, INK, ly="text")

    def sym_mark(self, x, y_top, y_bot, k=1.0):
        """GB/T 50001 对称符号：在对称轴上下两端绘平行短细线。"""
        for yy in (y_top, y_bot):
            for dy in (-0.6 * k, 0.6 * k):
                self.line(
                    x - 1.8 * k, yy + dy, x + 1.8 * k, yy + dy, 0.15 * min(1.3, k), AUX, ly="axis"
                )

    def cut_mark(self, x, y_top, y_bot, lbl, direction=1, *, bot_clear=0.0):
        """断面位置在上下缘外用一对粗短线和数字标识。"""
        for y1, y2 in (
            (y_top - 4.4, y_top - 0.8),
            (y_bot + 0.8 + bot_clear, y_bot + 4.4 + bot_clear),
        ):
            self.line(x, y1, x, y2, 0.5, INK, ly="section")
            self.text(
                x + (2.2 if direction > 0 else 3.45) * direction,
                (y1 + y2) / 2,
                lbl,
                2.5,
                col=INK,
                ly="section",
            )

    def pin(self, x, y, s=1.0, col=K):
        self.poly(
            [(x, y), (x - 2.2 * s, y + 2.9 * s), (x + 2.2 * s, y + 2.9 * s)],
            0.22,
            col,
            "dim",
            True,
            WHITE,
            dxf_fill=False,
        )
        self.line(x - 2.8 * s, y + 4.0 * s, x + 2.8 * s, y + 4.0 * s, 0.18, col, ly="dim")
        for j in [-2, -0.5, 1, 2.5]:
            self.line(x + j * s, y + 4.0 * s, x + (j - 0.85) * s, y + 4.95 * s, 0.13, col, ly="dim")

    def cl(self, x, y1, y2, wt=0.14, col=MUT):
        self.line(x, y1, x, y2, wt, col, (4, 1, 0.7, 1), "axis")

    def zigzag(self, x, y1, y2, col=K):
        ym = (y1 + y2) / 2
        self.poly(
            [
                (x, y1),
                (x, ym - 2.2),
                (x + 1.1, ym - 0.85),
                (x - 1.1, ym + 0.85),
                (x, ym + 2.2),
                (x, y2),
            ],
            0.20,
            col,
            "dim",
            dxf_fill=False,
        )


def seq(cx, cy, r, a0, a1, m=24):
    return [
        (
            cx + r * cos(radians(a0 + (a1 - a0) * j / m)),
            cy + r * sin(radians(a0 + (a1 - a0) * j / m)),
        )
        for j in range(m + 1)
    ]
