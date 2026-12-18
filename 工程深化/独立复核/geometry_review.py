"""独立解析逐段轴线、课程图样与弯焊详图。不导入建模和制图模块。"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from itertools import pairwise
from math import acos, dist, pi, sin, sqrt

import ezdxf
import numpy as np
import pymupdf as pdf
from sources import DEC, DES, C, F, data, match, need, obj, only, read

DIA = (None, 32, 25, 22, 32, 32, 32, 28, 8, 6, 6, 12, 8, 22)
OD = {6: 7.0, 8: 9.3, 12: 13.9, 16: 18.4, 22: 25.1, 25: 28.4, 28: 31.6, 32: 35.8}


def vec(a, b):
    return tuple(t - s for s, t in zip(a, b))


def dot(a, b):
    return sum(i * j for i, j in zip(a, b))


def point(t, suffix):
    return tuple(float(t[k + suffix]) for k in "uyz")


def tag(x):
    return 999 if "-H-" in x else int(x.split("-")[1][1:])


def bars(key):
    bbs = read(only(F, key + "-逐根*.csv"))
    spec = {r["id"]: r for r in bbs}
    need(len(spec) == len(bbs) == len({r["guid"] for r in bbs}), key + " 逐根清单重号")
    segments = defaultdict(list)
    saved = {}
    straights = []
    for v in read(only(F, key + "-直线*.csv")):
        ident = v["id"]
        st = point(v, "0")
        end = point(v, "1")
        need(
            int(v["seq"]) == len(segments[ident]) + 1 and saved.get(ident, st) == st,
            (ident, "不连续"),
        )
        saved[ident] = end
        if v["type"] == "LINE":
            mid = None
            length = dist(st, end)
            straights.append((ident, float(spec[ident]["od_mm"]), st, end))
        else:
            need(v["type"] == "ARC", v)
            mid = point(v, "m")
            # 三角形圆周角定理与弦长，不从曲线半径或转角列取值。
            r1, r2 = dist(st, mid), dist(end, mid)
            theta = 2 * acos(-dot(vec(mid, st), vec(mid, end)) / (r1 * r2))
            rad = dist(st, end) / (2 * sin(theta / 2))
            length = rad * theta
            need(
                abs(rad - float(v["r_mm"])) < 0.002
                and abs(theta * 180 / pi - float(v["angle_deg"])) < 0.0001,
                (ident, rad, theta),
            )
        need(
            abs(length - float(v["length_mm"])) < 2e-5, (ident, length, v["length_mm"])
        )
        segments[ident].append((st, mid, end, length))
    need(set(spec) == set(segments), key + " 清单与轴线不对应")
    mass = 0.0
    narc = 0
    total = 0.0
    dev = 0.0
    for a, r in spec.items():
        n = tag(a)
        nom = int(r["d_mm"])
        if key == "C":
            need(nom == DIA[n], a)
        expected = 8 if r["grade"] == "HPB300" else OD[nom]
        need(abs(float(r["od_mm"]) - expected) < 1.0e-7, a)
        part = segments[a]
        need(point(r, "0") == part[0][0] and point(r, "1") == part[-1][2], a)
        le = sum(q[3] for q in part)
        kg = le * nom**2 * pi / 4 * 7.85e-6
        delta = abs(le - float(r["length_mm"]))
        need(delta < 0.00005 and abs(kg - float(r["mass_kg"])) < 1.0e-6, a)
        narc += sum(q[1] is not None for q in part)
        dev = max(dev, delta)
        total += le
        mass += kg
    reference = {
        "C": DEC["g"]["steel"]["total"],
        "E": DES["bill"]["steel"],
        "D": DES["cross"]["mass"],
    }[key]
    model = next(x for x in obj(F / "IFC回读结果.json") if x["key"] == key)
    for key1, value in (
        ("pieces", len(bbs)),
        ("arcs", narc),
        ("lines", len(straights)),
    ):
        match("轴线", key + " " + key1, value, model[key1], tol=0)
    match("轴线", key + " 公称质量", mass, reference, "kg", 1e-4)
    return (
        {
            "bars": len(bbs),
            "arcs": narc,
            "lines": len(straights),
            "mass": mass,
            "length": total / 1000,
            "error": dev,
        },
        segments,
        straights,
    )


def parallel(lines):
    # 以直线对原点的垂足和单位向量生成法平面坐标，投影用开区间相交。
    classes = defaultdict(list)
    zeros = Counter()
    k = 0
    critical = {}
    audit = {}
    for tag0, od, a, b in lines:
        q = vec(a, b)
        n = dist(a, b)
        sign = 1 if next(x for x in q if abs(x) > 1.0e-6) > 0 else -1
        unit = tuple(sign * t / n for t in q)
        u = dot(a, unit)
        v = dot(b, unit)
        closest = tuple(t - u * d for t, d in zip(a, unit))
        classes[tuple(round(x, 8) for x in unit)].append(
            (min(u, v), max(u, v), tag0, od / 2, closest)
        )
    for direction, items in classes.items():
        live = []
        for lo, hi, a, ra, pa in sorted(items):
            live = [p for p in live if p[1] > lo + 1.0e-6]
            for _, stop, b, rb, pb in live:
                if (a == b and a[0] != "C") or a[0] == b[0] == "R":
                    continue
                delta = dist(pa, pb) - ra - rb
                ids = sorted((a, b), key=tag)
                name = "/".join(
                    x[0:1].replace("C", "N").replace("R", "E") + str(tag(x))
                    if "-H-" not in x
                    else "H"
                    for x in ids
                )
                need(delta >= -1.0e-5, ("实体重合", a, b, delta))
                if delta < 1.0e-5:
                    zeros[name] += 1
                    continue
                k += 1
                axis = "uyz"[direction.index(1.0)] if 1.0 in direction else "*"
                label = name + " " + axis
                if delta < critical.get(label, {}).get("gap", 1.0e9):
                    critical[label] = {
                        "pair": label,
                        "rods": ids,
                        "gap": delta,
                        "overlap": min(stop, hi) - lo,
                    }
                if (
                    a[0] == "C"
                    and name in ("N1/N8", "N2/N8")
                    and axis == "y"
                    and ids[1].endswith(("001", "002"))
                ):
                    needle = name + "#" + str(int(ids[1][-3:]))
                    audit[needle] = min(audit.get(needle, 1e9), delta)
                if (
                    a[0] == "C"
                    and name in ("N3/N9", "N4/N9")
                    and axis == "u"
                    and min(pa[1], pb[1]) > 1000
                ):
                    audit[name] = min(audit.get(name, 1e5), delta)
            live.append((lo, hi, a, ra, pa))
    return {
        "nonweld": k,
        "weld": sum(zeros.values()),
        "contacts": dict(zeros),
        "groups": len(critical),
        "worst": min(critical.values(), key=lambda t: t["gap"]),
        "audit": audit,
        "records": critical,
    }


def check_side(parts):
    """从轴线交于支点的直段重建两侧钢筋。按最长直段识别腹板箍平面，排除接头的错层。"""

    def plane(seg):
        return max((x for x in seg if x[1] is None), key=lambda x: x[3])[0][0]

    rings = sorted(plane(seg) for key, seg in parts.items() if tag(key) == 5)
    need(
        len(rings) == 203
        and all(x + y == 18840 for x, y in zip(rings, reversed(rings))),
        "E5 道数与镜像",
    )
    pm = DES["perimeter"]

    def chk(name, a, b):
        match("腹板构造", name, a, b, "mm", 0.00001)

    halves = [(0, 1900), (18840 - 1900, 18840)]
    for i, (u, v) in enumerate(halves, 1):
        x = [z for z in rings if u < z < v]
        zone = [max(z for z in rings if z <= u), *x, min(z for z in rings if z >= v)]
        gap = max(b - a for a, b in pairwise(zone))
        chk(f"支点{i}跨内一倍梁高最大箍距", gap, pm["zone_pitch"])
        need(gap <= 100, "E5 支点加密")
    chk("首档箍距", rings[1] - rings[0], pm["first_pitch"])
    chk("端面保护层", rings[0] + 560 - OD[12] / 2, pm["toe_cover"])
    # 按会审图三个横隔中心和交接面宽度逐面复算，不从孔表插值。
    edges = [u + d for u in (-176, 9428, 19016) for d in (-160, 160)]
    for j, (s, t) in enumerate(zip(edges, pm["joint_offsets"], strict=True), 1):
        sep = min(abs(s - u) for u in rings)
        chk(f"横隔交接面{j}最近箍", sep, t)
        need(sep <= 50, "交接面近箍")
    cross = defaultdict(list)
    for name, seq in parts.items():
        if tag(name) not in (1, 2, 3, 4, 6, 7, 10, 12):
            continue
        for a, m, b, _ in seq:
            if m is None and a[0] <= 0 <= b[0]:
                need(a[1:] == b[1:], name + " 支点处非水平直段")
                cross[tag(name)].append(a[1:])

    def step(pts):
        return max(dist(a, b) for a, b in pairwise(pts))

    def edge(m, q):
        return max(cross[m], key=lambda p: q * p[1])

    for sign, label in ((1, "正侧"), (-1, "负侧")):
        waist = sorted(p for p in cross[6] if p[1] * sign > 0)
        ends = sorted(p for p in cross[7] if p[1] * sign > 0)
        need(
            len(waist) == 11
            and len(ends) == 7
            and max(np.diff([p[0] for p in waist[:-1]])) <= 100,
            "E6、E7 腰筋位置",
        )
        side = [edge(4, sign), *waist, edge(2, sign)]
        corner = [p for p in cross[1] if p[1] * sign == 120]
        need(len(corner) == 5, "外侧主筋")
        ss = max(b - a for a, b in pairwise(sorted(p[0] for p in side + corner)))
        chk(label + "外侧竖向布置", ss, pm["side_pitch"])
        chk(label + "腹板抗扭筋中心距", step(side), pm["web_max"])
        chk(
            label + "腹板受扭筋竖距",
            max(b[0] - a[0] for a, b in pairwise(side)),
            pm["web_projection"],
        )
        need(ss <= 150 and step(side) <= 300, label + "纵筋间距")
        need(
            step(sorted(cross[2] + cross[3])) <= pm["web_max"]
            and step(sorted(cross[4])) <= pm["web_max"],
            "上下角筋",
        )
        slab = max(
            step(sorted(cross[10])),
            step(sorted(cross[12])),
            dist(edge(10, sign), edge(12, sign)),
        )
        chk(label + "翼缘抗扭筋中心距", slab, pm["plate_max"])
    return {"joints": len(edges), "hoops": len(rings), "waist": len(cross[6])}


def steel_review():
    summary = {}
    parts = {}
    lines = {}
    for i in "CED":
        summary[i], parts[i], lines[i] = bars(i)
    summary["side"] = check_side(parts["E"])
    c = parallel(lines["C"])
    g = DEC["A"]["spatial"]["parallel"]
    for out, key in [("nonweld", "cases"), ("weld", "welded"), ("groups", "families")]:
        match("净距", "C " + key, c[out], g[key], tol=0)
    for r in g["rows"]:
        label = r["name"].replace("·", " ").replace("斜", "*")
        match("净距", "C " + label, c["records"][label]["gap"], r["gap"], "mm", 0.0001)
    need(c["worst"]["gap"] > 22, "C 平行余量")
    c.pop("records")
    projected = lines["E"][:]

    def neighbor(p):
        return (p[0], p[1], p[2] + 2100)

    for ident, od, a, b in lines["E"]:
        if 8 <= tag(ident) <= 12:
            projected.append(("R" + ident[1:], od, neighbor(a), neighbor(b)))
    for h in data(19):
        x, y = float(h["u"]), float(h["y"])
        projected.append((h["id"], float(h["dia"]), (x, y, -210), (x, y, 210)))
    e = parallel(projected)
    match("净距", "E 组合对数", e["nonweld"], DES["geo"]["parallel"], tol=0)
    match("净距", "E 非设计贴合", e["weld"], 0, tol=0)
    for row in data(12):
        m, a = row["pair"].split(" ")
        m = "/".join(
            sorted(m.split("/"), key=lambda name: 999 if name == "H" else int(name[1:]))
        )
        label = m + " " + a.replace("斜", "*")
        match(
            "净距",
            "E " + label,
            e["records"][label]["gap"],
            float(row["gap"]),
            "mm",
            1e-4,
        )
    need(e["worst"]["gap"] >= 34, "E 平行余量")
    e.pop("records")
    transverse = parallel(lines["D"])
    match(
        "净距",
        "D 整幅最小",
        transverse["worst"]["gap"],
        DES["cross"]["parallel"][0]["gap"],
        "mm",
        0.0001,
    )
    transverse.pop("records")
    summary["parallel"] = {"C": c, "E": e, "D": transverse}
    return summary, parts


def course_dxf(doc, parts):
    post = doc.modelspace()
    # 采用端点和切点识别折线中与每段对应的整段顶点。
    ns = Counter()
    deviations = []
    chord = []
    all_segments = []
    sag = 0.0
    for block in post.query("POLYLINE"):
        if not block.dxf.layer.startswith("3D-N"):
            continue
        mark, k, od, length = [v.value for v in block.get_xdata("TBEAM")]
        i = int(mark[1:])
        ns[i] += 1
        tag = f"C-N{i:02}-{ns[i]:03d}"
        pts = [(p.x, 1500 - p.z, p.y - 5600) for p in block.points()]
        need(od == (8 if i == 8 else OD[DIA[i]]), tag)
        target = parts["C"][tag]
        deviations.append(abs(sum(seg[3] for seg in target) - length))
        at = 0
        for a, m, b, L in target:
            need(dist(pts[at], a) < 0.00001, (tag, at, a, pts[at]))
            k = at + 1
            if m is not None:
                while k < len(pts) and dist(pts[k], b) > 1e-5:
                    k += 1
                need(k < len(pts) and k - at > 1, (tag, at, b))
                v = np.array(m) - np.array(a)
                u = np.array(b) - np.array(a)
                normal = np.cross(v, u)
                M = np.array([v, u, normal])
                o = np.linalg.solve(M, [dot(v, v) / 2, dot(u, u) / 2, 0])
                R = np.linalg.norm(o)
                delta = np.array(pts[at : k + 1]) - np.array(a)
                deviations.append(np.abs(np.linalg.norm(delta - o, axis=1) - R).max())
                deviations.append(np.abs(delta @ normal).max() / np.linalg.norm(normal))
                sag = max(
                    sag,
                    max(
                        float(R - sqrt(R * R - dist(x, y) ** 2 / 4))
                        for x, y in pairwise(pts[at : k + 1])
                    ),
                )
                length_arc = sum(
                    2 * R * np.arcsin(dist(x, y) / (2 * R))
                    for x, y in pairwise(pts[at : k + 1])
                )
                deviations.append(abs(length_arc - L))
            else:
                need(dist(b, pts[k]) < 1.0e-5, (tag, k, b))
            at = k
        need(at == len(pts) - 1, tag)
        chord.append(length - sum(dist(a, b) for a, b in pairwise(pts)))
        for a, b in pairwise(pts):
            all_segments.append((a[0], a[2], b[0], b[2], od / 2))
    need(sum(ns.values()) == len(parts["C"]), "CAD 钢筋数")
    need(
        min(chord) > -0.00001 and max(chord) < 0.2 and max(deviations) < 0.0001,
        (min(chord), max(chord), max(deviations)),
    )
    welds = read(only(F, "C-焊*.csv"))
    counts = Counter()
    total = 0
    lines = post.query('LINE[layer=="3D-WELD"]')
    for i, (x, row) in enumerate(zip(lines, welds, strict=True)):
        code, pair, faces, *_ = tuple(v.value for v in x.get_xdata("TBEAM"))
        diam = max(DIA[int(z)] for z in re.findall(r"N(\d+)", pair))
        actual = dist(x.dxf.start, x.dxf.end)
        counts[code] += 1
        need(
            faces == 2
            and abs(actual - diam * (2.5 if code in ("S", "V") else 5.0)) < 0.00001,
            (code, pair, actual),
        )
        for pt, j in ((x.dxf.start, "0"), (x.dxf.end, "1")):
            need(
                dist((pt.x, 1500 - pt.z, pt.y - 5600), point(row, j)) < 1.0e-5,
                (i, pt, row),
            )
        total += faces * actual
    return {
        "counts": dict(counts),
        "pieces": sum(ns.values()),
        "n": len(welds),
        "length": total / 1000,
        "maxerr": float(max(deviations)),
        "chord": float(max(chord)),
        "sag": sag,
    }, np.array(all_segments)


def access(doc, w, sag):
    # 把整根钢筋正投影到 u-z 平面，忽略深度截断只会减少净空。
    u, v, x, y, r = w.T
    du = x - u
    dv = y - v
    den = du**2 + dv**2
    gaps = []
    axes = []
    ref = DEC["A"]["spatial"]["probe"]
    for j, t in enumerate(doc.modelspace().query('LINE[layer=="3D-PROBE"]'), 1):
        k, d, res = [p.value for p in t.get_xdata("TBEAM")]
        pos = t.dxf.start.x
        need(
            (k, d, res) == (j, 20, 2.5)
            and t.dxf.start == (pos, 5600, 1500)
            and t.dxf.end == (pos, 5600, 50),
            k,
        )
        ratios = np.clip(((pos - u) * du - v * dv) / np.maximum(den, 1.0e-12), 0, 1)
        gaps.append(
            float((np.hypot(pos - u - ratios * du, v + ratios * dv) - r - d / 2).min())
        )
        axes.append(pos)
    welds = read(only(F, "C-焊*.csv"))
    edge = 1e5
    for q in welds:
        a, b = float(q["z0"]), float(q["z1"])
        need(a * b > 0, q)
        edge = min(edge, min(abs(a), abs(b)) - ref["width"] / 2 - 10)
    least = min(min(gaps), edge)
    need(
        axes == ref["axes"] and min(axes) == axes[0] and axes == sorted(set(axes)),
        "量规定位",
    )
    step = max(b - a for a, b in pairwise(axes))
    match("试插", "候选轴线", len(axes), 212, "条", 0)
    match("试插", "最大步距", step, ref["step"], "mm")
    match("试插", "投影最小值", least, ref["clear"], "mm")
    match("试插", "距左端模", axes[0] + 180, ref["end"][0], "mm")
    match("试插", "距右端模", 19780 - axes[-1], ref["end"][1], "mm")
    need(
        least - sag >= res
        and step <= 1.5 * 80
        and 50 <= axes[0] + 180 <= 100
        and 50 <= 19780 - axes[-1] <= 100,
        "通道约束",
    )
    return {
        "n": len(axes),
        "first": axes[0],
        "last": axes[-1],
        "step": step,
        "gap": least,
        "weld": edge,
        "bound": least - sag,
        "num": len(w),
    }


def paper_lines(page):
    sc = 25.4 / 72
    for path in page.get_drawings():
        if path["type"] not in ("fs", "s"):
            continue
        for t in path["items"]:
            if t[0] == "l":
                pairs = [t[1:3]]
            elif t[0] == "re":
                rect = t[1]
                pairs = pairwise([rect.tl, rect.tr, rect.br, rect.bl, rect.tl])
            else:
                continue
            for a, b in pairs:
                yield a.x * sc, a.y * sc, b.x * sc, b.y * sc, path["width"] * sc


def sheet_lines(layout):
    for t in layout:
        for v in t.virtual_entities() if t.dxftype() == "DIMENSION" else [t]:
            if v.dxftype() not in ("LINE", "LWPOLYLINE", "ARC", "CIRCLE"):
                continue
            w = v.dxf.get("lineweight", -1)
            if w < 0:
                w = layout.doc.layers.get(t.dxf.layer).dxf.lineweight
            if w < 0:
                w = 25
            if t.dxf.layer in ("S-DIAG", "S-BAR", "S-MESH", "S-TIES"):
                need(w == 35, "钢筋线宽")
            for line in v.virtual_entities() if v.dxftype() == "LWPOLYLINE" else [v]:
                if line.dxftype() == "LINE":
                    a, b = line.dxf.start, line.dxf.end
                    yield a.x, a.y, b.x, b.y, w / 100


def paper_gap(seq):
    # 对每条直线取实际方向，遍历起点对，叉积筛选平行。纸面按 mm。
    x, y, a, b, w = np.asarray(list(seq), dtype=float).T
    d = np.hypot(a - x, b - y)
    ok = d > 0.001
    x, y, a, b, w, d = (v[ok] for v in (x, y, a, b, w, d))
    c = (a - x) / d
    s = (b - y) / d
    nearest = np.inf
    count = 0
    for i in range(len(x) - 1):
        j = (
            np.nonzero(np.abs(c[i] * s[i + 1 :] - s[i] * c[i + 1 :]) < 2.0e-5)[0]
            + i
            + 1
        )
        dx = x[j] - x[i]
        dy = y[j] - y[i]
        l = c[i] * dx + s[i] * dy
        h = c[i] * (a[j] - x[i]) + s[i] * (b[j] - y[i])
        cross = np.minimum(d[i], np.maximum(l, h)) - np.maximum(0, np.minimum(l, h))
        z = np.abs((c[i] * (dy + b[j] - y[i]) - s[i] * (dx + a[j] - x[i])) / 2)
        active = (cross > 0.001) & (z > 0.001)
        gap = (z - (w[i] + w[j]) / 2)[active]
        if gap.size:
            count += gap.size
            nearest = min(nearest, float(gap.min()))
    need(
        len(x) > 150 and count > 100 and nearest >= 0.7 - 1.0e-4,
        (len(x), count, nearest),
    )
    return {"n": len(x), "pairs": count, "gap": nearest}


def geometry():
    summary, parts = steel_review()
    doc = ezdxf.readfile(only(C, "04*.dxf"))
    stat, segments = course_dxf(doc, parts)
    summary["dxf"] = stat
    summary["access"] = access(doc, segments, stat["sag"])
    pages = {}
    steel = ezdxf.readfile(only(F, "E-*.dxf"))
    for k in ("S-01", "S-02", "E-01", "E-02", "E-03", "E-04"):
        if k.startswith("S"):
            layout = doc.layouts.get(k + " A3")
            file = only(C, "0" + str(3 + int(k[-1])) + "*.pdf")
        else:
            layout = steel.layouts.get(k)
            file = F.parent / "复算" / "图件" / (k + ".pdf")
        with pdf.open(file) as f:
            screen = paper_gap(paper_lines(f[0]))
            print(layout.name, screen)
        cad = paper_gap(sheet_lines(layout))
        pages[k] = {"pdf": screen, "cad": cad}
    summary["paper"] = pages
    return summary, parts
