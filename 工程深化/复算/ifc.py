"""IFC 4.3 ADD2。用解析弧线扫掠外包直径，并以标称截面记录理论质量。
局部右手坐标 X=u，Y=z，Z=h−y。模型独立，无桥址经纬度。焊缝用接触轴线。
"""

from __future__ import annotations

import csv
import json
import uuid
from collections import defaultdict
from math import dist, pi

import ifcopenshell as ifc

import crossbeam as cb
from analysis import DATA, ROOT, area
from cages import COURSE, course, course_modules, engineering, ports

FOLDER = ROOT / "数字交付"
MODELS = {"C": "C-课程主梁.ifc", "E": "E-工程内梁.ifc", "D": "D-横隔梁穿筋组件.ifc"}
TITLES = {
    "C": "课程焊接骨架 · C35",
    "E": "工程内梁比选 · C50",
    "D": "工程横隔梁组件 · G3 局部坐标",
}
PALETTES = {
    "D": ["c54528", "366cb4", "228773"],
    "C": [
        "c94a32",
        "e7732e",
        "ce8d16",
        "088379",
        "18779c",
        "5148a2",
        "9d5385",
        "507e94",
        "687d63",
        "829a46",
        "2d5c8d",
        "557ec8",
        "8b4336",
    ],
    "E": [
        "c75233",
        "e38e21",
        "c08c35",
        "724da0",
        "167c85",
        "587859",
        "8ea337",
        "3173bb",
        "105473",
        "7d5f95",
        "ae4733",
        "298589",
        "c18b26",
    ],
}


def facts(key):
    if key == "C":
        d = json.loads((COURSE / "校核与坐标.json").read_text(encoding="utf-8"))["g"]
        return {
            "key": key,
            "h": d["h"],
            "w": d["bi"],
            "b": d["b"],
            "root": d["root"],
            "edge": d["edge"],
            "a": d["a"],
            "length": d["L0"],
            "span": d["L"],
            "grade": "C35",
        }
    d = json.loads((DATA / "工程方案.json").read_text(encoding="utf-8"))
    return {
        "key": key,
        "h": d["h"],
        "w": d["w"],
        "b": d["b"],
        "root": d["t"],
        "edge": d["t"],
        "a": round(1000 * d["end"]),
        "length": round(1000 * d["length"]),
        "span": round(1000 * d["span"]),
        "grade": "C50",
        "wet": round(d["slab"]["gap"]),
    }


def stable(key, ident):
    return ifc.guid.compress(
        uuid.uuid5(
            uuid.NAMESPACE_URL, "urn:wcw:202401150107:T20:" + key + "/" + ident
        ).hex
    )


def barlist(key):
    return {"C": course, "E": engineering, "D": cb.bars}[key]()


def write_csv(file, rows):
    with (FOLDER / file).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow(
                {k: round(v, 7) if isinstance(v, float) else v for k, v in r.items()}
            )


def welds():
    d, _sp = course_modules()
    out = []
    names = {"V": "竖向短缝", "S": "纵向短缝", "B": "下端长缝", "U": "上端长缝"}
    for i, (kind, pair, s, t) in enumerate(d.seam_paths(), 1):
        u, z, _k = s
        side = 1 if z < 5600 else 2
        end = 1 if u < d.H else 2
        left, right = (int(x[1:]) for x in pair.split("/"))

        def barid(n, end=end, side=side):
            return f"C-N{n:02}-{(end if n == 13 else side):03}"

        out.append(
            {
                "id": f"C-W-{i:03}",
                "code": kind,
                "kind": names[kind],
                "pair": pair,
                "first": barid(left),
                "second": barid(right),
                "u0": s[0],
                "y0": d.h - s[2],
                "z0": s[1] - 5600,
                "u1": t[0],
                "y1": d.h - t[2],
                "z1": t[1] - 5600,
                "length": dist(s, t),
                "faces": 2,
            }
        )
    return out


def profile(config):
    b = config["b"] / 2
    w = config["w"] / 2
    h = config["h"]
    e = config["edge"]
    r = config["root"]
    q = [(-w, h), (-w, h - e)]
    q += [(-b, h - r)]
    return q + [(-b, 0), (b, 0), (b, h - r), (w, h - e), (w, h)]


def bbs(key, bars):
    rows = []
    geom = []
    for b in bars:
        r0 = b.path.start
        r1 = b.path.last
        rows.append(
            {
                "id": b.ident,
                "guid": stable(key, b.ident),
                "mark": b.mark,
                "name": b.name,
                "grade": b.mat,
                "d_mm": b.d,
                "od_mm": b.od,
                "length_mm": b.length,
                "mass_kg": b.mass,
                "datum": b.key,
                "u0": r0[0],
                "y0": r0[1],
                "z0": r0[2],
                "u1": r1[0],
                "y1": r1[1],
                "z1": r1[2],
                "stage": "现浇横隔"
                if key == "D"
                else "现浇接缝"
                if b.mark == "E13"
                else "预制",
                "drawing": {"C": "S-01/S-02", "E": "E-02/E-03", "D": "E-03/E-04"}[key],
            }
        )
        for j, (s, data) in enumerate(b.path.prepared, 1):
            q = s[1] if data else ("", "", "")
            geom.append(
                {
                    "id": b.ident,
                    "seq": j,
                    "type": "ARC" if data else "LINE",
                    "u0": s[0][0],
                    "y0": s[0][1],
                    "z0": s[0][2],
                    "um": q[0],
                    "ym": q[1],
                    "zm": q[2],
                    "u1": s[-1][0],
                    "y1": s[-1][1],
                    "z1": s[-1][2],
                    "r_mm": data[1] if data else "",
                    "angle_deg": data[4] * 180 / pi if data else "",
                    "length_mm": data[1] * data[4] if data else dist(*s),
                }
            )
    write_csv(key + "-逐根钢筋.csv", rows)
    write_csv(key + "-直线与圆弧.csv", geom)
    if key == "C":
        write_csv("C-焊位与母筋.csv", welds())


class Model:
    def __init__(self, key):
        self.key = key
        self.conf = facts(key)
        self.f = ifc.file(schema="IFC4X3_ADD2")
        self.en = self.f.create_entity
        self.f.header.file_name.name = MODELS[key]
        self.f.header.file_name.time_stamp = "2026-12-18T01:22:00+08:00"
        self.f.header.file_name.author = ("202401150107",)
        self.f.header.file_name.organization = ("Transport Engineering | Design Study",)
        self.f.header.file_description.description = (
            "Bridge girder and reinforcement",
            "Educational design review only",
        )
        self.ez = self.direction((0, 0, 1))
        self.ex = self.direction((1, 0, 0))
        self.ey = self.direction((0, 1, 0))
        self.base = self.axis((0, 0, 0), self.ez, self.ex)
        self.context = self.en(
            "IfcGeometricRepresentationContext",
            ContextType="Model",
            CoordinateSpaceDimension=3,
            Precision=1e-6,
            WorldCoordinateSystem=self.base,
        )
        units = []
        for typ, prefix, name in [
            ("LENGTHUNIT", "MILLI", "METRE"),
            ("AREAUNIT", "MILLI", "SQUARE_METRE"),
            ("VOLUMEUNIT", None, "CUBIC_METRE"),
            ("PLANEANGLEUNIT", None, "RADIAN"),
            ("MASSUNIT", "KILO", "GRAM"),
        ]:
            units.append(self.en("IfcSIUnit", UnitType=typ, Prefix=prefix, Name=name))
        self.project = self.root(
            "IfcProject",
            "PROJECT",
            Name=TITLES[key],
            RepresentationContexts=[self.context],
            UnitsInContext=self.en("IfcUnitAssignment", Units=units),
            Phase="方案复核 · 不作施工签发",
        )
        self.site = self.root(
            "IfcSite",
            "SITE",
            Name="局部坐标 · 左支点原点",
            CompositionType="ELEMENT",
            ObjectPlacement=self.pl(),
        )
        self.bridge = self.root(
            "IfcBridge",
            "BRIDGE",
            Name="20 m 简支 T 梁",
            ObjectPlacement=self.pl(self.site),
            PredefinedType="GIRDER",
            CompositionType="ELEMENT",
        )
        self.part = self.root(
            "IfcBridgePart",
            "SPAN",
            Name="上部结构 · 横隔梁" if key == "D" else "上部结构 · 内梁",
            ObjectPlacement=self.pl(self.bridge),
            PredefinedType="SUPERSTRUCTURE",
            CompositionType="PARTIAL",
            UsageType="VERTICAL",
        )
        for i, (p, c) in enumerate(
            [
                (self.project, self.site),
                (self.site, self.bridge),
                (self.bridge, self.part),
            ]
        ):
            self.root(
                "IfcRelAggregates",
                "LINK" + str(i),
                RelatingObject=p,
                RelatedObjects=[c],
            )
        self.items = {}
        self.mats = defaultdict(list)
        self.cache = {}

    def p(self, xyz):
        return self.en("IfcCartesianPoint", Coordinates=tuple(map(float, xyz)))

    def direction(self, xyz):
        return self.en("IfcDirection", DirectionRatios=tuple(map(float, xyz)))

    def axis(self, xyz, a, b):
        return self.en(
            "IfcAxis2Placement3D", Location=self.p(xyz), Axis=a, RefDirection=b
        )

    def pl(self, parent=None):
        return self.en(
            "IfcLocalPlacement",
            PlacementRelTo=parent.ObjectPlacement if parent else None,
            RelativePlacement=self.base,
        )

    def root(self, cls, ident, **kw):
        return self.en(cls, GlobalId=stable(self.key, ident), **kw)

    def shape(self, item, typ="AdvancedSweptSolid", kind="Body"):
        rep = self.en(
            "IfcShapeRepresentation",
            ContextOfItems=self.context,
            RepresentationIdentifier=kind,
            RepresentationType=typ,
            Items=[item],
        )
        return self.en("IfcProductDefinitionShape", Representations=[rep])

    def xyz(self, v):
        return (float(v[0]), float(v[2]), float(self.conf["h"] - v[1]))

    def style(self, body, code, alpha=0.0):
        if code not in self.cache:
            rgb = [int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)]
            color = self.en("IfcColourRgb", None, *rgb)
            surface = self.en(
                "IfcSurfaceStyleShading", SurfaceColour=color, Transparency=float(alpha)
            )
            self.cache[code] = self.en(
                "IfcSurfaceStyle", Name=code, Side="BOTH", Styles=[surface]
            )
        self.en("IfcStyledItem", Item=body, Styles=[self.cache[code]])

    def properties(self, obj, values, name="WCW_Trace"):
        pp = []
        for k, v in values.items():
            typ = "IfcReal" if isinstance(v, (float, int)) else "IfcLabel"
            n = self.en(typ, float(v) if typ == "IfcReal" else str(v))
            pp.append(self.en("IfcPropertySingleValue", Name=k, NominalValue=n))
        pset = self.root(
            "IfcPropertySet", "SET" + obj.GlobalId, Name=name, HasProperties=pp
        )
        self.root(
            "IfcRelDefinesByProperties",
            "PROP" + obj.GlobalId,
            RelatedObjects=[obj],
            RelatingPropertyDefinition=pset,
        )

    def transverse(self):
        def shape(u, y, z, width, depth, length, ident, name, plate=False):
            sec = self.en(
                "IfcRectangleProfileDef",
                ProfileType="AREA",
                XDim=float(width),
                YDim=float(depth),
            )
            pos = self.axis(self.xyz((u, y, z)), self.ey, self.ex)
            solid = self.en(
                "IfcExtrudedAreaSolid",
                SweptArea=sec,
                Position=pos,
                ExtrudedDirection=self.ez,
                Depth=float(length),
            )
            self.style(solid, "986c3a" if plate else "94aab5", 0.2 if plate else 0.85)
            obj = self.root(
                "IfcPlate" if plate else "IfcBeam",
                ident,
                Name=name,
                Tag=ident,
                PredefinedType="USERDEFINED" if plate else "BEAM",
                ObjectType="端板试算占位" if plate else None,
                ObjectPlacement=self.pl(self.part),
                Representation=self.shape(solid, "SweptSolid"),
            )
            self.items[ident] = obj
            self.mats["钢板待定" if plate else self.conf["grade"]].append(obj)
            self.properties(
                obj,
                {
                    "Source": "E-04",
                    "Use": "贯通筋与内梁孔位协调，产品及端部详设待定"
                    if plate
                    else "横隔梁净格，腹板已剔除",
                },
            )
            return obj

        for i, u in enumerate(cb.ROWS, 1):
            for j, line in enumerate(cb.GIRDERS[:-1], 1):
                tag = f"D-C-{i}{j}"
                shape(
                    u,
                    cb.g.T + cb.DEPTH / 2,
                    line + cb.g.B / 2,
                    cb.STRIP,
                    cb.DEPTH,
                    cb.CELL,
                    tag,
                    tag + " 横隔梁净格",
                )
        holes = ports()
        for p in cb.plates():
            z = p["z"] - p["t"] / 2
            ident = p["id"]
            obj = shape(
                p["u"],
                p["y"],
                z,
                p["w"],
                p["h"],
                p["t"],
                ident,
                ident + " 端板试算",
                plate=True,
            )
            for hole in holes:
                u, y, _ = hole.path.start
                if abs(u - p["u"]) > p["w"] / 2 or abs(y - p["y"]) > p["h"] / 2:
                    continue
                pos = self.axis(self.xyz((u, y, z)), self.ey, self.ex)
                key = ident + "-" + hole.ident
                sec = self.en(
                    "IfcCircleProfileDef",
                    ProfileType="AREA",
                    Radius=float(p["hole"] / 2),
                )
                solid = self.en(
                    "IfcExtrudedAreaSolid",
                    SweptArea=sec,
                    Position=pos,
                    ExtrudedDirection=self.ez,
                    Depth=float(p["t"]),
                )
                void = self.root(
                    "IfcOpeningElement",
                    key,
                    Name=key,
                    Tag=key,
                    PredefinedType="OPENING",
                    ObjectPlacement=self.pl(obj),
                    Representation=self.shape(solid, "SweptSolid"),
                )
                self.root(
                    "IfcRelVoidsElement",
                    "VOID" + key,
                    RelatingBuildingElement=obj,
                    RelatedOpeningElement=void,
                )

    def concrete(self):
        if self.key == "D":
            return self.transverse()
        q = self.conf
        lines = profile(q)
        self.concrete_item(self.key + "-PC", "IfcBeam", "T_BEAM", lines, "预制主梁")
        if self.key == "E":
            s = q["w"] / 2
            w = q["wet"]
            h = q["h"]
            self.concrete_item(
                "E-JOINT",
                "IfcSlab",
                "USERDEFINED",
                [(s, h), (s, h - q["root"]), (s + w, h - q["root"]), (s + w, h)],
                "右侧整道湿接缝",
            )
            for port in ports():
                pos = self.axis(self.xyz(port.path.start), self.ey, self.ex)
                profile0 = self.en(
                    "IfcCircleProfileDef", ProfileType="AREA", Radius=port.d / 2
                )
                solid = self.en(
                    "IfcExtrudedAreaSolid",
                    SweptArea=profile0,
                    Position=pos,
                    ExtrudedDirection=self.ez,
                    Depth=port.length,
                )
                obj = self.root(
                    "IfcOpeningElement",
                    port.ident,
                    Name=port.ident,
                    Tag=port.ident,
                    PredefinedType="OPENING",
                    ObjectPlacement=self.pl(self.items["E-PC"]),
                    Representation=self.shape(solid, "SweptSolid"),
                )
                self.root(
                    "IfcRelVoidsElement",
                    "VOID" + port.ident,
                    RelatingBuildingElement=self.items["E-PC"],
                    RelatedOpeningElement=obj,
                )

    def concrete_item(self, ident, cls, pre, lines, name):
        pts = [self.p(pt) for pt in lines]
        poly = self.en("IfcPolyline", Points=pts + [pts[0]])
        pr = self.en(
            "IfcArbitraryClosedProfileDef", ProfileType="AREA", OuterCurve=poly
        )
        pos = self.axis((-self.conf["a"], 0, 0), self.ex, self.ey)
        solid = self.en(
            "IfcExtrudedAreaSolid",
            SweptArea=pr,
            Position=pos,
            ExtrudedDirection=self.ez,
            Depth=float(self.conf["length"]),
        )
        self.style(solid, "94aab5" if cls == "IfcBeam" else "9cb888", 0.84)
        obj = self.root(
            cls,
            ident,
            Name=name,
            Tag=ident,
            PredefinedType=pre,
            ObjectType="Wet joint" if cls == "IfcSlab" else None,
            ObjectPlacement=self.pl(self.part),
            Representation=self.shape(solid, "SweptSolid"),
        )
        self.items[ident] = obj
        self.mats[self.conf["grade"]].append(obj)
        self.properties(
            obj,
            {
                "Scope": TITLES[self.key],
                "Use": "课程设计与构造校核，非施工签发",
                "Origin": "X=u, Y=z, Z=h-y [mm]",
                "Concrete": self.conf["grade"],
            },
        )

    def bar(self, b):
        pts = [self.xyz(b.path.start)]
        idx = []
        for seg in b.path.parts:
            start = len(pts)
            pts.extend(self.xyz(p) for p in seg)
            idx.append(
                self.en(
                    "IfcLineIndex" if len(seg) == 1 else "IfcArcIndex",
                    tuple(range(start, len(pts) + 1)),
                )
            )
        cloud = self.en("IfcCartesianPointList3D", CoordList=pts)
        path = self.en(
            "IfcIndexedPolyCurve", Points=cloud, Segments=idx, SelfIntersect=False
        )
        solid = self.en("IfcSweptDiskSolid", Directrix=path, Radius=b.od / 2)
        self.style(solid, PALETTES[self.key][int(b.mark[1:]) - 1])
        pre = (
            "LIGATURE"
            if b.mark in ("E5", "E9", "N8", "D2", "D3")
            else (
                "MAIN"
                if b.mark
                in ("D1", "E1", "E8", "E11", "N1", "N2", "N3", "N4", "N5", "N6", "N11")
                else "NOTDEFINED"
            )
        )
        obj = self.root(
            "IfcReinforcingBar",
            b.ident,
            Name=b.ident + " " + b.name,
            Tag=b.ident,
            PredefinedType=pre,
            ObjectPlacement=self.pl(self.part),
            Representation=self.shape(solid),
            SteelGrade=b.mat,
            NominalDiameter=float(b.d),
            CrossSectionArea=area(b.d),
            BarLength=float(b.length),
            BarSurface="PLAIN" if b.mat == "HPB300" else "TEXTURED",
        )
        self.properties(
            obj,
            {
                "PieceId": b.ident,
                "Mark": b.mark,
                "BarUse": b.name,
                "Datum": b.key,
                "NominalDiameter_mm": b.d,
                "Envelope_mm": b.od,
                "NominalMass_kg": b.mass,
                "Stock": "按中心线理论展开，弯曲调整与定尺由工艺复核",
                "Source": {"C": "S-01 / S-02", "E": "E-02 / E-03", "D": "E-03 / E-04"}[
                    self.key
                ],
            },
        )
        q = [
            self.en("IfcQuantityLength", Name="Length", LengthValue=float(b.length)),
            self.en("IfcQuantityWeight", Name="Weight", WeightValue=float(b.mass)),
        ]
        qty = self.root(
            "IfcElementQuantity",
            "Q" + b.ident,
            Name="WCW_Nominal",
            MethodOfMeasurement="Nominal area × analytical length × 7850 kg/m3",
            Quantities=q,
        )
        self.root(
            "IfcRelDefinesByProperties",
            "QR" + b.ident,
            RelatedObjects=[obj],
            RelatingPropertyDefinition=qty,
        )
        self.items[b.ident] = obj
        self.mats[b.mat].append(obj)

    def weld(self, row):
        tag = row["id"]
        pts = [self.p(self.xyz([row[k + str(j)] for k in "uyz"])) for j in (0, 1)]
        path = self.en("IfcPolyline", Points=pts)
        f = self.root(
            "IfcFastener",
            tag,
            Name=tag + " " + row["kind"],
            Tag=tag,
            PredefinedType="WELD",
            ObjectPlacement=self.pl(self.part),
            Representation=self.shape(path, "Curve3D", "Axis"),
        )
        self.items[tag] = f
        self.root(
            "IfcRelConnectsWithRealizingElements",
            "JOIN" + tag,
            RelatingElement=self.items[row["first"]],
            RelatedElement=self.items[row["second"]],
            RealizingElements=[f],
            ConnectionType="双面焊 · 接触线",
        )
        self.properties(
            f,
            {
                "First": row["first"],
                "Second": row["second"],
                "ContactLine_mm": row["length"],
                "Faces": 2,
                "Status": "焊位线，未模拟焊肉",
            },
        )

    def finish(self):
        for k, items in self.mats.items():
            mat = self.en(
                "IfcMaterial",
                Name=k,
                Category="concrete" if k.startswith("C") else "steel",
            )
            self.root(
                "IfcRelAssociatesMaterial",
                "MAT" + k,
                RelatedObjects=items,
                RelatingMaterial=mat,
            )
        self.root(
            "IfcRelContainedInSpatialStructure",
            "CONT",
            RelatedElements=list(self.items.values()),
            RelatingStructure=self.part,
        )
        self.f.write(str(FOLDER / MODELS[self.key]))


def build(key):
    FOLDER.mkdir(exist_ok=True)
    bars = barlist(key)
    bbs(key, bars)
    model = Model(key)
    model.concrete()
    for b in bars:
        model.bar(b)
    if key == "C":
        for r in welds():
            model.weld(r)
    model.finish()
    print(MODELS[key], len(bars), "根，", sum(b.mass for b in bars), "kg", flush=True)


if __name__ == "__main__":
    for key in MODELS:
        build(key)
