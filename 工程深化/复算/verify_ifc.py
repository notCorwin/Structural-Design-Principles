"""从交付 IFC 和 CSV 反算长度、质量、坐标、关系和实体体积。不导入建模源文件。"""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from math import asin, dist, pi
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom as geo
import ifcopenshell.validate as validator
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "数字交付"


def need(v, label):
    if not v:
        raise ArithmeticError(str(label))


def load_csv(name):
    with (F / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def arc_info(p, m, q):
    # 三边与外接圆定理，使用两个半弧各自的弦长，避免半圆端点病态。
    u, v, w = dist(p, m), dist(q, m), dist(p, q)
    twice = np.linalg.norm(np.cross(np.array(m) - p, np.array(q) - p))
    r = u * v * w / (2 * twice)
    angle = 2 * (asin(min(1, u / 2 / r)) + asin(min(1, v / 2 / r)))
    return r, r * angle


def volume(obj, settings):
    shape = geo.create_shape(settings, obj)
    verts = np.asarray(shape.geometry.verts).reshape(-1, 3)
    faces = np.asarray(shape.geometry.faces).reshape(-1, 3)
    need(len(faces) > 0 and np.isfinite(verts).all(), obj.Tag)
    u, v, w = (verts - verts.mean(axis=0))[faces].transpose(1, 0, 2)
    vol = abs(np.einsum("ij,ij->", u, np.cross(v, w)) / 6)
    return vol


def check(key):
    p = next(F.glob(key + "-*.ifc"))
    m = ifcopenshell.open(str(p))
    need(m.schema_identifier == "IFC4X3_ADD2", m.schema_identifier)
    logger = validator.json_logger()
    validator.validate(m, logger, express_rules=True)
    need(not logger.statements, [str(x)[:250] for x in logger.statements[:3]])
    guids = [e.GlobalId for e in m.by_type("IfcRoot")]
    need(len(set(guids)) == len(guids), "重复 GlobalId")
    units = {(x.UnitType, x.Prefix, x.Name) for x in m.by_type("IfcSIUnit")}
    need(
        {
            ("LENGTHUNIT", "MILLI", "METRE"),
            ("MASSUNIT", "KILO", "GRAM"),
            ("AREAUNIT", "MILLI", "SQUARE_METRE"),
        }
        <= units,
        "工程单位错误",
    )
    bars = m.by_type("IfcReinforcingBar")
    rows = load_csv(key + "-逐根钢筋.csv")
    piece = {r["id"]: r for r in rows}
    paths = defaultdict(list)
    for r in load_csv(key + "-直线与圆弧.csv"):
        paths[r["id"]].append(r)
    need(
        len(rows) == len(bars) == len(piece)
        and set(piece) == {b.Tag for b in bars} == set(paths),
        "缺件或重复",
    )
    h = 1500 if key == "C" else 1900

    def pos(r, c):
        return (float(r["u" + c]), float(r["z" + c]), h - float(r["y" + c]))

    settings = geo.settings()
    settings.set("use-world-coords", True)
    settings.set("mesher-linear-deflection", 0.00012)
    settings.set("mesher-angular-deflection", 0.25)
    dlen = dvol = dmass = dpos = 0.0
    mass = 0
    arcs = lines = 0
    for b in bars:
        tag = b.Tag
        row = piece[tag]
        need(b.GlobalId == row["guid"] and b.SteelGrade == row["grade"], tag)
        solid = b.Representation.Representations[0].Items[0]
        curve = solid.Directrix
        pts = curve.Points.CoordList
        segs = curve.Segments
        need(len(segs) == len(paths[tag]), tag)
        length = 0
        idx = 1
        for s, t in zip(segs, paths[tag]):
            seq = s[0]
            p0, p1 = pts[seq[0] - 1], pts[seq[-1] - 1]
            need(idx == seq[0] and seq[-1] - seq[0] == len(seq) - 1, tag)
            idx = seq[-1]
            dpos = max(dpos, dist(p0, pos(t, "0")), dist(p1, pos(t, "1")))
            if len(seq) == 3:
                mid = pts[seq[1] - 1]
                dpos = max(dpos, dist(mid, pos(t, "m")))
                r, ds = arc_info(p0, mid, p1)
                need(t["type"] == "ARC" and abs(float(t["r_mm"]) - r) < 1e-5, (tag, r))
                arcs += 1
            else:
                need(t["type"] == "LINE" and len(seq) == 2, tag)
                ds = dist(p0, p1)
                lines += 1
            length += ds
            dlen = max(dlen, abs(ds - float(t["length_mm"])))
        need(
            idx == len(pts) and abs(solid.Radius * 2 - float(row["od_mm"])) < 1e-6, tag
        )
        dlen = max(
            dlen, abs(length - b.BarLength), abs(length - float(row["length_mm"]))
        )
        area = pi * b.NominalDiameter**2 / 4
        need(
            abs(b.CrossSectionArea - area) < 1e-7
            and float(row["d_mm"]) == b.NominalDiameter,
            tag,
        )
        mass0 = length * area * 7.85e-6
        mass += mass0
        ps = [r.RelatingPropertyDefinition for r in b.IsDefinedBy]
        qty = next(q for q in ps if q.is_a("IfcElementQuantity"))
        qmass = next(
            q.WeightValue for q in qty.Quantities if q.is_a("IfcQuantityWeight")
        )
        dmass = max(dmass, abs(mass0 - qmass), abs(mass0 - float(row["mass_kg"])))
        v = volume(b, settings)
        theoretical = pi * solid.Radius**2 * length * 1e-9
        dvol = max(dvol, abs(v / theoretical - 1))
    need(dlen < 1e-5 and dmass < 1e-5 and dpos < 1e-5, (dlen, dmass, dpos))
    need(dvol < 0.03, ("实体体积误差", dvol))
    welds = m.by_type("IfcRelConnectsWithRealizingElements")
    hn = m.by_type("IfcRelVoidsElement")
    if key == "C":
        weldids = load_csv("C-焊位与母筋.csv")
        byid = {v.RealizingElements[0].Tag: v for v in welds}
        need(
            len(welds)
            == len(weldids)
            == len(byid)
            == len(m.by_type("IfcFastener"))
            == 212,
            "焊位条数",
        )
        for w in weldids:
            r = byid[w["id"]]
            need(
                r.RelatingElement.Tag == w["first"]
                and r.RelatedElement.Tag == w["second"],
                w["id"],
            )
            ref = (
                r.RealizingElements[0].Representation.Representations[0].Items[0].Points
            )
            need(
                max(dist(t.Coordinates, pos(w, str(n))) for n, t in enumerate(ref))
                < 1e-5,
                w["id"],
            )
        vref = 19.96 * (0.2 * 1.5 + 1.9 * 0.12)
    elif key == "E":
        need(len(hn) == 28 and not welds, "穿筋孔数量")
        out = {w.RelatedOpeningElement.Tag: w for w in hn}
        with (ROOT / "数据" / "E19-穿筋孔表.csv").open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                void = (
                    out[r["id"]]
                    .RelatedOpeningElement.Representation.Representations[0]
                    .Items[0]
                )
                need(
                    dist(
                        void.Position.Location.Coordinates,
                        (float(r["u"]), -210, 1900 - float(r["y"])),
                    )
                    < 1e-5
                    and abs(void.Depth - 420) < 1e-6
                    and abs(void.SweptArea.Radius - 27) < 1e-6,
                    r["id"],
                )
        vref = 19.96 * (0.42 * 1.9 + (1.54 - 0.42) * 0.28) - 28 * pi * 0.027**2 * 0.42
        need(
            abs(volume(m.by_type("IfcSlab")[0], settings) - 19.96 * 0.56 * 0.28) < 1e-7,
            "接缝体积",
        )
    else:
        need(
            len(hn) == 56
            and len(m.by_type("IfcPlate")) == 12
            and len(m.by_type("IfcBeam")) == 15,
            "横隔梁件数",
        )
        vref = 15 * 0.32 * 1.25 * 1.68
        with (ROOT / "数据" / "E19-穿筋孔表.csv").open(encoding="utf-8-sig") as f:
            openings = list(csv.DictReader(f))
        bore = {r["id"]: r for r in openings}
        main = [x for x in rows if x["mark"] == "D1"]
        need(len(main) == len(openings) == 28, "贯通筋数量")
        for r in main:
            o = bore[r["datum"].split()[0]]
            need(
                all(
                    float(r[field + side]) == float(o[field])
                    for side in ("0", "1")
                    for field in ("u", "y")
                )
                and float(r["z0"]) == -4620
                and float(r["z1"]) == 6720,
                r["id"],
            )
        for plate in m.by_type("IfcPlate"):
            num, length = (6, 0.360) if "-2" in plate.Tag else (4, 0.25)
            need(
                len(plate.HasOpenings) == num
                and abs(
                    volume(plate, settings)
                    - (0.280 * length - num * pi * 0.021**2) * 0.095
                )
                < 2e-5,
                plate.Tag,
            )
            for rel in plate.HasOpenings:
                obj = rel.RelatedOpeningElement
                o = bore[obj.Tag[-6:]]
                body = obj.Representation.Representations[0].Items[0]
                a, _, z = body.Position.Location.Coordinates
                need(
                    a == float(o["u"])
                    and z == h - float(o["y"])
                    and body.SweptArea.Radius == 21,
                    obj.Tag,
                )
    vpc = sum(volume(e, settings) for e in m.by_type("IfcBeam"))
    need(abs(vpc - vref) < 1.2e-4, ("梁体实体", vpc, vref))
    return {
        "key": key,
        "schema": m.schema_identifier,
        "express": len(logger.statements),
        "unique": len(guids),
        "pieces": len(bars),
        "lines": lines,
        "arcs": arcs,
        "holes": len(hn),
        "welds": len(welds),
        "mass": mass,
        "length_error": dlen,
        "coord_error": dpos,
        "mass_error": dmass,
        "max_mesh_error": dvol,
        "pc_volume": vpc,
        "pc_ref": vref,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }


def run():
    results = []
    for k in ("C", "E", "D"):
        data = check(k)
        print(data, flush=True)
        results.append(data)
    (F / "IFC回读结果.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return results


def assembly():
    """只读叠合 E、D。逐根检查横隔弦筋与预制孔及两端板的空间对应和净隙。"""
    e, d = (ifcopenshell.open(str(next(F.glob(k + "-*.ifc")))) for k in "ED")
    a, b = (m.by_type("IfcReinforcingBar") for m in (e, d))
    plates = d.by_type("IfcPlate")
    web = e.by_type("IfcBeam")
    deck = e.by_type("IfcSlab")
    cross = d.by_type("IfcBeam")
    tie = [x for x in b if x.Name.startswith("D-D01-")]
    need(
        list(map(len, (a, b, plates, web, deck, cross, tie)))
        == [630, 403, 12, 1, 1, 15, 28],
        "模型范围",
    )
    settings = geo.settings()
    settings.set("use-world-coords", True)
    settings.set("mesher-linear-deflection", 0.0001)
    settings.set("mesher-angular-deflection", 0.28)
    tree = geo.tree(backend="opencascade.trianglebvh")
    actual = set()
    for model in (e, d):
        it = geo.iterator(settings, model, 2, exclude=["IfcOpeningElement"])
        need(it.initialize(), "三角网格生成失败")
        while True:
            shape = it.get()
            need(shape.guid not in actual, "两模型构件重复")
            actual.add(shape.guid)
            tree.add_element(shape)
            if not it.next():
                break
    need(
        actual == {x.GlobalId for x in a + b + plates + web + deck + cross},
        "缺少构件几何",
    )

    def near(x, y, limit):
        return tree.clash_clearance_many(x, y, clearance=limit / 1000, check_all=True)

    for desc, x, y in (
        ("E 筋内部", a, a),
        ("D 筋内部", b, b),
        ("E、D 钢筋", a, b),
        ("横隔钢筋与内梁", b, web + deck),
        ("内梁钢筋与横隔", a, cross),
        ("D1 与端板", tie, plates),
    ):
        conflict = tree.clash_collision_many(x, y, allow_touching=True)
        need(not conflict, (desc, len(conflict)))
        need(not near(x, y, 1.0), desc + " 网格净隙小于 1 mm，检查装配和离散误差")

    def read(pattern):
        with next((ROOT / "数据").glob(pattern)).open(
            encoding="utf-8-sig", newline=""
        ) as f:
            return list(csv.DictReader(f, strict=True))

    holes = read("E19-*.csv")
    rows = read("E25-*.csv")
    bypoint = {(float(v["u"]), float(v["y"])): v for v in holes}
    pguids = {p.Name.split()[0]: p.GlobalId for p in plates}
    need(len(bypoint) == 28 and len(rows) == len(pguids) == 12, "孔和板的坐标")
    # 只从坐标表预测配对，另由 IFC 三角面片找到真实相邻的两组对象。
    expected = [{}, {}]
    for item in load_csv("D-逐根钢筋.csv"):
        if item["mark"] != "D1":
            continue
        x, y = map(float, (item["u0"], item["y0"]))
        point = bypoint[x, y]
        od = float(item["od_mm"])
        key = item["guid"]
        expected[0][frozenset((key, web[0].GlobalId))] = (float(point["dia"]) - od) / 2
        for p in rows:
            if (
                abs(float(p["u"]) - x) < float(p["w"]) / 2
                and abs(float(p["y"]) - y) < float(p["h"]) / 2
            ):
                expected[1][frozenset((key, pguids[p["id"]]))] = (
                    float(p["hole"]) - od
                ) / 2
    for want, group, limit, n, name in zip(
        expected, (web, plates), (12, 6), (28, 56), ("腹板孔", "端板孔"), strict=True
    ):
        samples = near(tie, group, limit)
        found = {
            frozenset((s.a.get_argument(0), s.b.get_argument(0))): s.distance * 1000
            for s in samples
        }
        need(
            len(samples) == len(found) == len(want) == n
            and found.keys() == want.keys(),
            name + " 配对错误",
        )
        error = max(abs(found[k] - want[k]) for k in want)
        need(error < 0.15, name + " 解析、网格净隙不一致")
        print(
            f"{name} {n} 对，最小名义径向余隙 {min(want.values()):.3f} mm，网格 {min(found.values()):.3f} mm，最大差 {error:.3f} mm。"
        )
    print(
        f"两模型叠合 {len(actual)} 个构件，所列六组未发现面片相交。仅核对设计几何，不能替代试装。"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--assembly",
        action="store_true",
        help="只读叠合 E 和 D，复核孔板、穿筋与几何干涉",
    )
    if cli.parse_args().assembly:
        assembly()
    else:
        run()
