"""从同一个钢筋路径生成独立 DXF。四个纸空间为会审图的可编辑图元，模型空间以毫米计。"""

from __future__ import annotations

import json
from math import atan2, degrees, dist
from pathlib import Path

import ezdxf
import numpy as np
import pymupdf as pdf
from ezdxf.enums import TextEntityAlignment
from ezdxf.math import OCS, Vec3

from drafting import (
    AMBER,
    ART,
    DARK,
    FS,
    GRAY,
    GREEN,
    HAIR,
    LIGHT,
    SOFT,
    WHITE,
    A,
    B,
)
from ifc import stable
from inspection import DOCS, read
from plates import BORE, ID, XBAR, E, cb, g, plots

CAD = DOCS / "E-内梁与横隔梁会审图.dxf"
APP = "WCW20_BBS"


def need(v, message):
    if not v:
        raise ValueError(message)


def family(doc, layer, color=7, w=13):
    if layer not in doc.layers:
        doc.layers.add(layer, color=color, lineweight=w)
    return {"layer": layer}


def base_doc():
    doc = ezdxf.new("R2013", setup=True, units=ezdxf.units.MM)
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LWDISPLAY"] = 1
    doc.header["$PSLTSCALE"] = 1
    doc.header["$TILEMODE"] = 0
    doc.appids.add(APP)
    doc.styles.add(
        "WCW_CN", font=Path(FS).name if FS else "simfang.ttf", dxfattribs={"width": 1.0}
    )
    doc.header["$TEXTSTYLE"] = "WCW_CN"
    style = doc.dimstyles.new("WCW_MM")
    for name, v in {
        "dimlfac": 1,
        "dimtxsty": "WCW_CN",
        "dimtxt": 29,
        "dimasz": 16,
        "dimexe": 12,
        "dimexo": 6,
        "dimgap": 6,
        "dimdec": 1,
        "dimzin": 8,
        "dimdsep": ord("."),
        "dimtad": 1,
        "dimtih": 0,
        "dimtoh": 0,
    }.items():
        setattr(style.dxf, name, v)
    doc.layouts.rename("Layout1", ID[0])
    return doc


def annot(doc, p, i):
    ly = doc.layouts.new(p.name) if i else doc.layouts.get(p.name)
    ly.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm", scale=(1, 1))
    ly.dxf_layout.dxf.taborder = i + 1
    for op in p.log:
        kind, name, *args = op

        def at(col, w, name=name):
            line = (
                13
                if w < 0.17
                else 18
                if w < 0.23
                else 25
                if w < 0.31
                else 35
                if w < 0.48
                else 70
            )
            aci = {B: 1, AMBER: 30, A: 3, DARK: 5, GRAY: 8, HAIR: 9}.get(col, 7)
            return family(
                doc, "P-" + name + "-" + str(aci) + "-" + str(line), aci, line
            )

        if kind == "t":
            x, y, v, s, c, align, _bold, ang, stretch, _tech = args
            anchor = {"l": "MIDDLE_LEFT", "c": "MIDDLE_CENTER", "r": "MIDDLE_RIGHT"}[
                align
            ]
            ly.add_text(
                v,
                dxfattribs=dict(
                    at(c, 0.13),
                    style="WCW_CN",
                    height=s,
                    width=stretch * 0.86,
                    rotation=ang,
                ),
            ).set_placement((x, 297 - y), align=getattr(TextEntityAlignment, anchor))
        if kind == "o":
            x, y, r, c, edge, w = args
            if c and c != WHITE:
                h = ly.add_hatch(color=256, dxfattribs=at(c, 0.13))
                h.paths.add_edge_path().add_arc((x, 297 - y), r, 0, 360)
            if edge:
                ly.add_circle((x, 297 - y), r, dxfattribs=at(edge, w))
        if kind == "p":
            points, col, w, fill, dash, close = args
            pts = [(x, 297 - y) for x, y in points]
            if fill and fill not in (WHITE, HAIR, GREEN, LIGHT, SOFT):
                h = ly.add_hatch(color=256, dxfattribs=at(fill, 0.13))
                h.paths.add_polyline_path(pts, is_closed=True)
            if not col:
                continue
            attr = at(col, w)
            if dash:
                tag = "P_DASH_" + ("_".join(str(int(x * 10)) for x in dash))
                if tag not in doc.linetypes:
                    doc.linetypes.add(
                        tag, [sum(dash), *[v * (-1) ** j for j, v in enumerate(dash)]]
                    )
                attr = dict(attr, linetype=tag)
            if len(pts) == 2:
                ly.add_line(*pts, dxfattribs=attr)
            else:
                ly.add_lwpolyline(pts, close=close, dxfattribs=attr)


def xyz(p):
    u, y, z = p
    return Vec3(u, z, g.H - y)


def steel(doc):
    m = doc.modelspace()
    for bar in E + XBAR:
        a = family(
            doc,
            "M-" + bar.mark,
            {"E1": 1, "D1": 1, "E5": 5, "D2": 5, "E8": 3, "D3": 3}.get(bar.mark, 7),
            35,
        )
        for i, (seg, arc) in enumerate(bar.path.prepared, 1):
            if arc:
                center, r, lx, ly, turn = arc
                n = np.cross(lx, ly)
                normal = Vec3(n[0], n[2], -n[1]).normalize()
                o = OCS(normal)
                ctr = o.from_wcs(xyz(center))
                v = o.from_wcs(xyz(seg[0])) - ctr
                ang = degrees(atan2(v.y, v.x))
                obj = m.add_arc(
                    ctr,
                    r,
                    ang,
                    ang + degrees(turn),
                    dxfattribs=dict(a, extrusion=normal),
                )
            else:
                obj = m.add_line(xyz(seg[0]), xyz(seg[1]), dxfattribs=a)
            obj.set_xdata(
                APP,
                [
                    (1000, bar.ident),
                    (1070, i),
                    (1000, stable(bar.ident[0], bar.ident)),
                    (1040, float(bar.d)),
                    (1040, float(bar.od)),
                ],
            )

    def prism(section, a, b, layer, fn):
        attrs = family(doc, layer, 8, 13)
        for k, v in enumerate(section):
            for t in (a, b):
                m.add_line(fn(v, t), fn(section[k - 1], t), dxfattribs=attrs)
            m.add_line(fn(v, a), fn(v, b), dxfattribs=attrs)

    prism(
        [
            (-770, 0),
            (770, 0),
            (770, 280),
            (210, 280),
            (210, 1900),
            (-210, 1900),
            (-210, 280),
            (-770, 280),
        ],
        g.U0,
        g.U1,
        "M-PC",
        lambda v, u: xyz((u, v[1], v[0])),
    )
    prism(
        [(770, 0), (1330, 0), (1330, 280), (770, 280)],
        g.U0,
        g.U1,
        "M-JOINT",
        lambda v, u: xyz((u, v[1], v[0])),
    )
    for c in cb.ROWS:
        for k in cb.GIRDERS[:-1]:
            prism(
                [(c - 160, 280), (c + 160, 280), (c + 160, 1530), (c - 160, 1530)],
                k + 210,
                k + 1890,
                "M-DIAPH",
                lambda v, z: xyz((v[0], v[1], z)),
            )
    for q in cb.plates():
        dx = q["w"] / 2
        dy = q["h"] / 2
        prism(
            [
                (q["u"] + i, q["y"] + j)
                for i, j in ((-dx, -dy), (dx, -dy), (dx, dy), (-dx, dy))
            ],
            q["z"] - q["t"] / 2,
            q["z"] + q["t"] / 2,
            "M-PLATE",
            lambda v, z: xyz((v[0], v[1], z)),
        )
    normal = (0, 1, 0)
    for hole in BORE:
        a = family(doc, "M-BORE", 30, 18)
        m.add_line(xyz(hole.path.start), xyz(hole.path.last), dxfattribs=a)
        for pt in (hole.path.start, hole.path.last):
            m.add_circle(
                OCS(normal).from_wcs(xyz(pt)),
                hole.d / 2,
                dxfattribs=dict(a, extrusion=normal),
            )


def control(doc):
    """带原生标注的放样基准。模型中在三维实体以外单列局部 1:1 正投影。"""
    m = doc.modelspace()
    dim = family(doc, "M-DIMS", 3, 13)
    con = family(doc, "M-SECTION", 7, 13)

    def d(a, b, base, v=False):
        m.add_linear_dim(
            base, a, b, angle=90 if v else 0, dimstyle="WCW_MM", dxfattribs=dim
        ).render()

    def text(x, y, s):
        m.add_text(
            s, dxfattribs=dict(con, height=52, style="WCW_CN", width=0.87)
        ).set_placement((x, y))

    text(
        -560,
        -5260,
        "E　放样基准　｜　1:1　单位 mm　｜　上方为 X=u / Y=z / Z=1900-y 三维中心线",
    )
    for c in (g.U0, 0, *g.HOLE_U, g.L, g.U1):
        m.add_line((c, -6550), (c, -5480), dxfattribs=con)
    for l, r, h in [
        (g.U0, g.U1, -5310),
        (0, g.L, -5390),
        (g.U0, 0, -5390),
        (g.L, g.U1, -5390),
        *[(u, v, -6620) for u, v in zip(g.HOLE_U[::2], g.HOLE_U[1::2])],
    ]:
        d(
            (l, -5440 if h > -6000 else -6550),
            (r, -5440 if h > -6000 else -6550),
            (l, h),
        )
    for x in g.HOLE_U:
        for hole in BORE:
            u, y, z = hole.path.start
            if x == u:
                m.add_circle(
                    (x, -5550 - (y - 380)), 27, dxfattribs=family(doc, "M-INDEX", 30)
                )
    # 纵向图只作 u 轴尺寸索引，不压缩或放大断面投影。
    x0 = 500
    y = -6940
    text(-500, -6710, "E-02　内梁截面及纵筋")
    m.add_lwpolyline(
        [
            (x0 + a, y - b)
            for a, b in [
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
        close=True,
        dxfattribs=con,
    )
    for b in E:
        if b.mark not in ["E1", "E2", "E3", "E4", "E6", "E10", "E11", "E12", "E13"]:
            continue
        u, h, z = b.path.start
        if b.mark == "E2":
            h = g.YTOE
        m.add_circle(
            (x0 + z, y - h),
            b.d / 2,
            dxfattribs=family(
                doc, "M-SECTION-" + b.mark, 1 if b.mark == "E1" else 5, 35
            ),
        )
    d((x0 - 770, y), (x0 + 770, y), (x0, -6810))
    d((x0 - 210, y - 1900), (x0 + 210, y - 1900), (x0, y - 2020))
    d((x0 - 770, y), (x0 - 770, y - 280), (-380, y), True)
    d((x0 - 770, y), (x0 - 210, y - 1900), (-480, y), True)
    for j, ys in enumerate((g.HOLE_Y, g.HOLE_MID)):
        x = 3000 + j * 1540
        text(x - 240, -6710, "H1 / H3　端孔" if not j else "H2　中孔")
        m.add_lwpolyline(
            [
                (x + v, y - h)
                for v, h in [(-160, 280), (160, 280), (160, 1530), (-160, 1530)]
            ],
            close=True,
            dxfattribs=con,
        )
        for dx in (-49, 49):
            for h in ys:
                m.add_circle((x + dx, y - h), 27, dxfattribs=family(doc, "M-INDEX", 30))
        d((x - 160, y - 280), (x + 160, y - 280), (x, y - 140))
        d((x - 49, y - ys[-1]), (x + 49, y - ys[-1]), (x, y - 1680))
        for first, second in zip((280, *ys), (*ys, 1530)):
            d((x + 160, y - first), (x + 160, y - second), (x + 320, y - first), True)
    text(6220, -6710, "D　G1—G6　贯通弦筋")
    xl = 6380
    xr = xl + 11340
    for h in g.HOLE_MID:
        m.add_line(
            (xl, y - h), (xr, y - h), dxfattribs=family(doc, "M-SECTION-D1", 1, 35)
        )
    d((xl, y - 380), (xr, y - 380), (xl, y))
    a = xl + 210
    for j in range(6):
        s = a + j * g.TRANS
        m.add_lwpolyline(
            [(s, y - 280), (s + g.B, y - 280), (s + g.B, y - 1530), (s, y - 1530)],
            close=True,
            dxfattribs=con,
        )
        d((s, y - 1530), (s + g.B, y - 1530), (s, y - 1670))
        if j < 5:
            d((s + g.B, y - 1530), (s + g.TRANS, y - 1530), (s, y - 1670))


def inspect():
    # drafting 先注册课程制图目录，再调用与 S 图共用的线距核验。
    import papercheck as paper

    doc = ezdxf.readfile(CAD)
    need(doc.units == 4 and doc.dxfversion == "AC1027", "图纸单位或版本")
    audit = doc.audit()
    need(not audit.errors and not audit.fixes, "DXF 存在错误或需修复")
    paths = {
        (r["id"], int(r["seq"])): r
        for key in "ED"
        for r in read(DOCS / f"{key}-直线与圆弧.csv")
    }
    bbs = {r["id"]: r for k in "ED" for r in read(DOCS / f"{k}-逐根钢筋.csv")}
    seen = set()
    err = 0
    for obj in doc.modelspace():
        if not obj.has_xdata(APP):
            continue
        ident, index, guid, d, outer = [v.value for v in obj.get_xdata(APP)]
        k = (ident, index)
        r = paths[k]
        need(k not in seen and obj.dxftype() == r["type"], k)
        seen.add(k)
        t = bbs[ident]
        need(
            t["guid"] == guid and d == float(t["d_mm"]) and outer == float(t["od_mm"]),
            k,
        )

        def point(s, r=r):
            return xyz(tuple(float(r[v + s]) for v in "uyz"))

        if obj.dxftype() == "ARC":
            err = max(
                err,
                dist(point("0"), obj.start_point),
                dist(point("1"), obj.end_point),
                abs(obj.dxf.radius - float(r["r_mm"])),
            )
            start = obj.dxf.start_angle
            da = (obj.dxf.end_angle - start) % 360
            err = max(err, dist(point("m"), next(iter(obj.vertices([start + da / 2])))))
        else:
            err = max(
                err, dist(point("0"), obj.dxf.start), dist(point("1"), obj.dxf.end)
            )
    need(seen == set(paths) and err < 1e-5, ("漏段或错位", len(seen), len(paths), err))
    dims = [t.get_measurement() for t in doc.modelspace().query("DIMENSION")]
    need(
        all(
            any(abs(d - v) < 1e-5 for d in dims)
            for v in (11340, 18840, 19960, 98, 420, 1900, 1680)
        ),
        dims,
    )
    counts = {}
    spacing = {}
    for k in ID:
        layout = doc.layouts.get(k)
        counts[k] = len(layout)
        with pdf.open(ART / (k + ".pdf")) as file:
            page = file[0]
            spacing[k] = {
                "dxf": paper.check(paper.cad_segments(layout), k + " DXF"),
                "pdf": paper.check(paper.pdf_segments(page), k + " PDF"),
                "texts": paper.ink_check(page),
            }
        need(
            layout.dxf_layout.dxf.paper_width == 420
            and layout.dxf_layout.dxf.paper_height == 297
            and len(layout) > 200,
            k,
        )
    info = {
        "pages": counts,
        "spacing": spacing,
        "segments": len(seen),
        "pieces": len(bbs),
        "dimensions": len(dims),
        "error_mm": err,
    }
    (DOCS / "DXF回读结果.json").write_text(
        json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(info)


def main():
    doc = base_doc()
    for i, sheet in enumerate(plots()):
        annot(doc, sheet, i)
    steel(doc)
    control(doc)
    doc.set_modelspace_vport(height=18200, center=(9420, -1200))
    doc.saveas(CAD)
    inspect()


if __name__ == "__main__":
    main()
