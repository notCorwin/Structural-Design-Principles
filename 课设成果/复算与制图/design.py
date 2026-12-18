"""单片预制内梁。单位 mm、MPa、kN、kN·m。引入图上定位参数，不录入计算结果。"""

import itertools
from math import pi, sqrt, tan

from project import assignment, select


def require(condition, message):
    if not condition:
        raise ValueError(message)


def area(d):
    return pi * d * d / 4


source = assignment()
info, section_row, load_row = select(source)
std = int(section_row[0])
L0, L = [round(float(v) * 1000) for v in section_row[1:3]]
h, bi, b, edge0, root = map(int, section_row[3:])
H = L / 2
a = (L0 - L) / 2
G0, P, Qi, Q, V0, Vh = map(float, load_row[2:8])
require(
    (std, L0, L, h, bi, b, edge0, root) == (20, 19960, 19600, 1500, 2100, 200, 80, 160),
    "截面已变化，需重新布置骨架及图幅",
)
require(
    G0 > 0 and P > 0 and Qi > Q > 0 and V0 > Vh > 0,
    "请核对恒载、人群、汽车冲击及支点/跨中剪力",
)
hr, hp = info["main"], info["tie"]
fs, fv, Es = 330.0, 250.0, 200000.0
dyn, gs, density = 1.2, 26.0, 7850.0
xi_b = 0.53
material = {
    "fck": 23.4,
    "ftk": 2.20,
    "fcd": 16.1,
    "ftd": 1.52,
    "E": 31500.0,
    "eta": 1.6,
    "la": 33,
    "hook": 28,
}
# GB 1499.2—2024 表3 内径加两侧横肋公称高度。外径用于几何，受力和质量用公称截面。
OD = {
    6: 7.0,
    8: 9.3,
    10: 11.6,
    12: 13.9,
    14: 16.2,
    16: 18.4,
    20: 22.7,
    22: 25.1,
    25: 28.4,
    28: 31.6,
    32: 35.8,
}
# N1～N6 自下而上，每排左右各一根。N3 是第一排主弯筋，在支座中心面向两翼横锚。
D = [32, 25, 22, 32, 32, 32]
z = 39.25
a1 = 53.5
d7 = 28
top = 86.0
upper = top + (OD[d7] + OD[D[3]]) / 2


def ordinates(ds):
    y = [h - a1]
    for p, q in itertools.pairwise(ds):
        y.append(y[-1] - (OD[p] + OD[q]) / 2)
    return y


Y = ordinates(D)
As = [2 * area(d) for d in D]
# N1、N2 同心 90°末端。端面在 u=-180，靠端方向为负。
xc = -1.5
r2 = 77.5
r1 = r2 + Y[0] - Y[1]
yc = Y[1] - r2
endtop = top + OD[d7] / 2
# N8 双肢 U 箍。从支座向跨中 2300 以内加密，首道净保护层 27。
# 支座外两箍的 105 间距给两竖肢让位。支座起至变箍处最大间距 95。
dt = 8
stR = 22.75
leg = z + stR
hooklen = 48.0
yaw = 16
one_ties = [-149, -44, 51, 146, *range(220, 2301, 80), *range(2425, 9801, 125)]
ties = one_ties + [L - u for u in one_ties[-2::-1]]
# 奇数道（自左端起）偏转正 z 侧钩，偶数道偏转负 z 侧钩。两种做法互为镜像。
turns = {u: (1 if j % 2 == 0 else -1) for j, u in enumerate(ties)}
split = 2300
sv0, sv1, sv2 = (
    max(v - u for u, v in itertools.pairwise(one_ties) if lo < v <= hi)
    for lo, hi in [(-a, 0), (0, split), (split, H)]
)
av = 2 * area(dt)
# N9 通长腰筋；N10 端部错半格填入，端段超出变箍点 500。
side_y = [190 + 130 * i for i in range(9)]
extra_y = [255 + 130 * i for i in range(9)]
endshort = split + 500


def zs(d):
    return leg + dt / 2 + OD[d] / 2


# N11横、N12纵；N13在支点与N3横直段贴焊。横筋避开N3、N13。
y3 = 41.0
ydeck = y3 + (OD[22] + OD[8]) / 2
# 横筋轴线在分布筋之上，外皮相切。
ytie = ydeck - (OD[12] + OD[8]) / 2
z13 = 765
u13 = -OD[22]
wing_x = [-86, 100, 210, *range(300, 19301, 100), L - 210, L - 100, L + 86]
wing_z = [100, 290, 430, 560, 700, 850, 920]
# 上部切线理论折点，当第一排由斜线转向翼板横向时，角度为90°，其余为45°。
U = [0, 1000, 1970, 2920]
tails = [480, 680, 680, 680]


def bend(i):
    d = D[i - 1]
    R = 10.5 * d + 6
    yt = y3 if i == 3 else upper
    y = Y[i - 1]
    u = U[i - 3]
    B = u + y - yt
    cut = R * tan(pi / 8)
    ctop = R if i == 3 else cut
    leglen = tails[i - 3]
    top_arc = R * pi / (2 if i == 3 else 4)
    bottom_arc = R * pi / 4
    diag = (y - yt) * sqrt(2) - cut - ctop
    T = B + cut
    length = L - 2 * T + 2 * (bottom_arc + diag + top_arc + leglen)
    return {
        "i": i,
        "id": f"N{i}",
        "d": d,
        "od": OD[d],
        "R": R,
        "y": y,
        "yt": yt,
        "U": u,
        "B": B,
        "T": T,
        "C": u + h / 2 - yt,
        "topCut": ctop,
        "cut": cut,
        "Ta": u + ctop / sqrt(2),
        "Tb": B - cut / sqrt(2),
        "tail": leglen,
        "anchor": z + R + leglen if i == 3 else u - cut - leglen,
        "diag": diag,
        "topArc": top_arc,
        "botArc": bottom_arc,
        "midL": L - 2 * T,
        "length": length,
    }


bends = [bend(i) for i in range(3, 7)]


def layers(u):
    return 2 + sum(u >= r["T"] for r in bends)


def factor(u):
    return u * (L - u) / H**2


def schedule():
    rows = []

    def add(name, d, n, ell, tier=hr):
        no = len(rows) + 1
        lm = n * ell / 1000
        kgm = area(d) * density * 1e-6
        rows.append(
            {
                "i": no,
                "id": "N" + str(no),
                "name": name,
                "d": d,
                "num": n,
                "length": ell,
                "lm": lm,
                "unit": kgm,
                "kg": kgm * lm,
                "mat": tier,
            }
        )

    for d, r in zip(D[:2], [r1, r2]):
        add("通长主筋", d, 2, L - 2 * xc + pi * r + 2 * (yc - endtop))
    for r in bends:
        add("横锚弯起筋" if r["i"] == 3 else "弯起主筋", r["d"], 2, r["length"])
    add("架立筋", d7, 2, L0 - 2 * 29)
    add(
        "双肢箍筋",
        dt,
        len(ties),
        2 * (Y[0] - top) + 2 * z + 2.5 * pi * stR + 2 * hooklen,
        hp,
    )
    add("腹板通长筋", 6, len(side_y) * 2, L0 - 2 * 27)
    add("端部加密筋", 6, len(extra_y) * 4, a - 27 + endshort)
    add("翼板横筋", 12, len(wing_x), bi - 2 * 30)
    add("翼板纵筋", 8, len(wing_z) * 2, L0 - 2 * 30)
    add("支点横筋", 22, 2, z13 * 2)
    by = {k: sum(r["kg"] for r in rows if r["mat"] == k) for k in (hr, hp)}
    sizes = []
    for m, d in sorted({(r["mat"], r["d"]) for r in rows}, reverse=True):
        sub = [r for r in rows if (r["mat"], r["d"]) == (m, d)]
        sizes.append(
            {
                "mat": m,
                "d": d,
                "unit": sub[0]["unit"],
                "lm": sum(r["lm"] for r in sub),
                "kg": sum(r["kg"] for r in sub),
            }
        )
    return {"rows": rows, "by": by, "total": sum(by.values()), "sizes": sizes}


end_seams = [340, 740, 1140]  # 仅 N1/N2 相切竖直段，每面 80


def seam_layout():
    """两骨架、两端均对称。每个数值代表相贴直线的中心，两面各施焊一次。"""
    stitch = []
    pitch = 7 * sv2
    for i, start in enumerate((487.5, 1737.5, 3112.5, 4112.5, 4862.5)):
        width = 2.5 * max(D[i : i + 2])
        centers = [start + j * pitch for j in range(12) if start + j * pitch < H]
        stitch.append(
            {
                "id": f"N{i + 1}/N{i + 2}",
                "height": Y[i] - OD[D[i]] / 2,
                "len": width,
                "centers": centers,
                "midgap": 2 * (H - centers[-1]),
            }
        )
    starts = [xc, *[v["T"] + 2 * r["len"] for v, r in zip(bends, stitch[1:])]]
    half = [(i, v["T"], starts[i]) for i, v in enumerate(bends, 1)]
    for i, r in enumerate(stitch):
        require(
            r["centers"][0] - r["len"] / 2 > starts[i], "短缝须落在弯曲和长焊缝之外"
        )
        for center in r["centers"]:
            x, y = center - r["len"] / 2, center + r["len"] / 2
            if x > split:
                require(
                    min(abs(center - v) for v in one_ties) >= (r["len"] + dt) / 2,
                    "一般区短缝须错开箍筋投影",
                )
            half.append((i, x, y))
    gap = min(max(x - b, a - y) for i, x, y in half for j, a, b in half if j == i + 1)
    require(gap > 0, "相邻受力钢筋的侧缝需要错开")
    short = (
        sum(len(t["centers"]) * t["len"] for t in stitch) + len(end_seams) * 2.5 * D[0]
    )
    low = sum(2 * r["len"] for r in stitch[1:])
    high = sum(5 * v["d"] for v in bends)
    return {
        "short": stitch,
        "pitch": pitch,
        "gap": gap,
        "endCenters": end_seams,
        "shortCount": 4 * (len(end_seams) + sum(len(r["centers"]) for r in stitch)),
        "longCount": 8 * len(bends),
        "shortMetres": 8 * short / 1000,
        "totalMetres": 8 * (short + low + high) / 1000,
    }


def weld_pad(pair, kind=None):
    """试拼外包自接触线向两侧各留的几何尺寸，顺序为 u、y、z。"""
    if kind == "V":
        return (14.0, 0.0, 18.0)
    return (11.0, 14.0, 0.0) if pair == "N3/N13" else (0.0, 14.0, 18.0)


def seam_paths():
    """CAD 的接触定位线。每处两面施焊，线数按接触处计，不模拟焊脚。"""
    lay = seam_layout()
    for side in (-1, 1):
        for right in (False, True):

            def point(x, y, offset=z, side=side, right=right):
                return (L - x if right else x, 5600 + side * offset, h - y)

            for cy in end_seams:
                tx = xc - r1 + OD[D[0]] / 2
                yield "V", "N1/N2", point(tx, cy - 40), point(tx, cy + 40)
            for i, r in enumerate(lay["short"]):
                y = r["height"]
                half = r["len"] / 2
                for u in r["centers"]:
                    yield "S", r["id"], point(u - half, y), point(u + half, y)
                if i:
                    t = bends[i - 1]["T"]
                    yield "B", r["id"], point(t, y), point(t + 4 * half, y)
            for v in bends:
                if v["i"] == 3:
                    x = u13 / 2
                    yield "U", "N3/N13", point(x, y3, 310), point(x, y3, 420)
                else:
                    u = v["U"] - v["cut"]
                    y = top + OD[d7] / 2
                    yield "U", v["id"] + "/N7", point(u - 5 * v["d"], y), point(u, y)


def trial_mix():
    """课程梁试配起点和首件目标。用水为净用水量，全部试验记录另填。"""
    binder, slag, wb = 375, 0.25, 0.38
    return dict(
        binder=binder,
        binder_min=300,
        binder_max=400,
        wb=wb,
        wb_max=0.40,
        slag=slag,
        slag_max=0.40,
        slag_mass=binder * slag,
        cement=binder * (1 - slag),
        water=binder * wb,
        paste=35,
        air_min=5,
        air_max=8,
        df=70,
        cl=0.06,
        sulphate=3.5,
        alkali=1.8,
        temp=28,
        cure=14,
        D=10,
        cycle=300,
        sieve=[[2.36, 100, 100], [4.75, 95, 100], [9.50, 0, 0], [16.0, 0, 0]],
    )


def common():
    return {
        "L0": L0,
        "mix": trial_mix(),
        "L": L,
        "H": H,
        "h": h,
        "bi": bi,
        "b": b,
        "root": root,
        "edge": edge0,
        "std": std,
        "a": a,
        "G": G0,
        "Q": Q,
        "Qi": Qi,
        "P": P,
        "V0": V0,
        "Vh": Vh,
        "D": D,
        "OD": [OD[d] for d in D],
        "z": z,
        "Y": Y,
        "a1": a1,
        "As": As,
        "top": top,
        "upper": upper,
        "xc": xc,
        "yc": yc,
        "r1": r1,
        "r2": r2,
        "endtop": endtop,
        "dt": dt,
        "R": stR,
        "leg": leg,
        "hook": hooklen,
        "yaw": yaw,
        "ties": ties,
        "turns": [turns[u] for u in ties],
        "sv0": sv0,
        "sv1": sv1,
        "sv2": sv2,
        "split": split,
        "av": av,
        "waist": side_y,
        "extra": extra_y,
        "side6": zs(6),
        "sideExtra": zs(6),
        "endshort": endshort,
        "wingX": wing_x,
        "ytie": ytie,
        "ydeck": ydeck,
        "z13": z13,
        "u13": u13,
        "bends": bends,
        "fs": fs,
        "fv": fv,
        "Es": Es,
        "gs": gs,
        "dyn": dyn,
        "density": density,
        "steel": schedule(),
        "seams": seam_layout(),
        "gap": 2 * z - max(OD[d] for d in D),
        "bottomCover": a1 - stR - dt / 2,
        "waistCover": b / 2 - zs(6) - OD[6] / 2,
        "endCover": a + xc - r1 - OD[D[0]] / 2,
        "deckCover": y3 - OD[22] / 2,
        "sideArea": 2 * len(side_y) * area(6),
        "denseArea": 2 * (len(side_y) * area(6) + len(extra_y) * area(6)),
    }
