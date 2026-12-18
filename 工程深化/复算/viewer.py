"""把两套轴线、母筋关系和内力截面索引嵌入无网络依赖的离线查看页。"""

import csv
import json
from pathlib import Path

from ifc import (
    COURSE,
    DATA,
    FOLDER,
    PALETTES,
    barlist,
    facts,
    ports,
    profile,
    welds,
)


def data(key):
    config = facts(key)
    shapes = []
    by = {}
    bars = []
    marks = {}

    def add(ident, mark, points, od, datum, length, mass=None, mat=None):
        u, y, z = points[0]
        p = tuple(
            (round(x - u, 3), round(a - y, 3), round(b - z, 3)) for x, a, b in points
        )
        if p not in by:
            by[p] = len(shapes)
            shapes.append(p)
        bars.append(
            [
                ident,
                mark,
                by[p],
                round(u, 4),
                round(y, 4),
                round(z, 4),
                round(od, 3),
                datum,
                round(float(length), 3),
                mass,
                mat,
            ]
        )

    steel = 0
    for b in barlist(key):
        add(
            b.ident,
            b.mark,
            b.path.sample(7.5),
            b.od,
            b.key,
            b.length,
            round(b.mass, 4),
            b.mat,
        )
        steel += b.mass
        if b.mark not in marks:
            marks[b.mark] = [b.name, b.d, 0, "#" + PALETTES[key][int(b.mark[1:]) - 1]]
        marks[b.mark][2] += 1
    total = len(bars)
    if key == "C":
        d = json.loads((COURSE / "校核与坐标.json").read_text())["A"]
        wr = welds()
        for r in wr:
            add(
                r["id"],
                "W",
                [[r[x + i] for x in "uyz"] for i in "01"],
                6,
                r["first"] + " × " + r["second"],
                r["length"],
            )
        marks["W"] = ["接触焊位", 0, len(wr), "#e73348"]
        sec = [(r["u"], d["f"]["sec"][i]["Mu"]) for i, r in enumerate(d["f"]["tests"])]
        moment = [
            round(d["p"]["Md"] * 4 * (i / 160) * (1 - i / 160), 4) for i in range(161)
        ]
        crack = max(r["w"] for r in d["f"]["widths"])
    else:
        d = json.loads((DATA / "工程方案.json").read_text())
        for r in ports():
            add(r.ident, "H", r.path.sample(5), r.d, r.key, r.length)
        marks["H"] = ["穿筋孔", int(ports()[0].d), len(ports()), "#e08b13"]
        for b in barlist("D"):
            add(
                b.ident,
                b.mark,
                b.path.sample(7.5),
                b.od,
                b.key,
                b.length,
                round(b.mass, 4),
                b.mat,
            )
            if b.mark not in marks:
                marks[b.mark] = [
                    b.name,
                    b.d,
                    0,
                    "#" + PALETTES["D"][int(b.mark[1:]) - 1],
                ]
            marks[b.mark][2] += 1
        config["cross"] = d["cross"]["centres"]
        config["halfRib"] = d["cross"]["width"] / 2
        config["cases"] = len(d["sens"])
        config["dcnt"] = d["cross"]["n"]
        config["dmass"] = d["cross"]["mass"]
        sec = [[config["span"] / 2, d["flex"]["Mu"]]]
        with (DATA / "E04-半跨包络.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        half = [
            round(
                max(0, *[float(r["Md"]) for r in rows if int(r["i"]) == i])
                * d["factors"]["Md"],
                4,
            )
            for i in range(81)
        ]
        moment = half + half[-2::-1]
        crack = d["crack"]["w"]
    return {
        **config,
        "profile": [[config["h"] - y, z] for z, y in profile(config)],
        "shapes": shapes,
        "bars": bars,
        "marks": marks,
        "n": total,
        "steel": round(float(steel), 2),
        "moment": moment,
        "res": sec,
        "crack": round(crack, 4),
    }


def endblock():
    p = Path(__file__).resolve().parents[1] / "独立复核"
    facts = json.loads((p / "端区空间复核.json").read_text(encoding="utf-8"))
    with (p / "P02-八号孔缘测点.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    z = sorted({float(t["z"]) for t in rows}, reverse=True)
    slices = []
    for layer in z:
        band = sorted(
            [r for r in rows if float(r["z"]) == layer], key=lambda r: float(r["angle"])
        )
        if len(band) != 80 or any(
            int(float(r["angle"]) / 4.5) != j for j, r in enumerate(band)
        ):
            raise ValueError("孔缘分度")
        slices.append(band)
    cases = {
        "九成模": "填实 · k = 0.90",
        "九成局部": "8 号孔口脱空 · k = 0.90",
        "标准同质": "同质填实 · k = 1.00",
        "标准半模": "填实 · k = 0.50",
        "四分之一模": "填实 · k = 0.25",
        "八号局部": "8 号孔口脱空 · k = 0.50",
        "孔口空30": "全部八孔口脱空 · k = 0.50",
        "标准空孔": "全部空孔",
        "九成加荷": "标准反力加 5% · k = 0.90",
        "承宽300": "承压宽度 300 · k = 0.50",
        "首吊-50": "首吊 · 偏 −50 mm",
        "首吊+0": "首吊 · 无偏位",
        "首吊+50": "首吊 · 偏 +50 mm",
    }
    tag = ["peak", "q95", "face95", "z"]
    allcases = []
    for code, title in cases.items():
        rec = next(x for x in facts["test"] if x["case"] == code)
        mat = [[round(float(r[code]), 5) for r in line] for line in slices]
        if abs(max(map(max, mat)) - rec["peak"]) > 0.00001:
            raise ValueError(code)
        allcases.append(
            dict(
                label=title, code=code, values=mat, **{k: round(rec[k], 6) for k in tag}
            )
        )
    return {
        "fields": allcases,
        "ref": facts["benchmark"],
        "bounds": [210 - float(q[0]["z1"]) for q in slices] + [210],
        "angles": [round(float(r["angle"]), 2) for r in slices[0]],
    }


def axial():
    p = Path(__file__).resolve().parents[1] / "独立复核"
    q = json.loads((p / "复核数据.json").read_text(encoding="utf-8"))["full"]
    with (p / "P04-八号孔沿深度.csv").open(encoding="utf-8-sig") as f:
        z = [r for r in csv.DictReader(f) if int(r["level"]) == q["levels"]]
    axis = sorted({float(r["z"]) for r in z})
    groups = []
    for case, title in [
        ("环浆完整", "填实"),
        ("入口空段", "入口"),
        ("中部空段", "中段"),
        ("出口空段", "出口"),
        ("两口空段", "两口"),
    ]:
        row = q["details"][case]
        line = {float(r["z"]): float(r["peak"]) for r in z if r["case"] == case}
        values = [round(line[t], 6) for t in axis]
        if abs(row["peak"] - max(values)) > 1e-6:
            raise ValueError("分层值 " + case)
        groups.append(
            {
                "name": case,
                "title": title,
                "peak": values,
                "loss": row["loss_l"] * 1000,
                "left": row["in_delta"],
                "right": row["out_delta"],
                "q": row["q95"],
            }
        )
    return {"z": axis, "groups": groups, "force": q["increment"] * 1000}


def run():
    content = json.dumps(
        {**{k: data(k) for k in "CE"}, "local": endblock(), "axial": axial()},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")
    html = (
        Path(__file__)
        .with_name("viewer.html.in")
        .read_text(encoding="utf-8")
        .replace("%%DATA%%", content)
    )
    (FOLDER / "梁段与钢筋浏览器.html").write_text(html, encoding="utf-8")
    print("离线查看页", len(html), "字符")


if __name__ == "__main__":
    run()
