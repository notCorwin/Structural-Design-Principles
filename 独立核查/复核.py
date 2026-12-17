"""只读核查第 2 组已交付版本。只从课程原表、DXF 和 PDF 读取，不调用原计算程序。

用法见同目录核查报告。默认在终端列出结果，不覆盖提交文件。
程序成功运行只表示复算完成，净距不足等发现仍须查看输出。
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from itertools import combinations, pairwise
from math import dist, hypot, pi, sqrt
from pathlib import Path
from zipfile import ZipFile

import ezdxf
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "课设成果"
CAD = next(ART.glob("04*.dxf"))
SHEET = next(ART.glob("04*.pdf"))
BOOK = next(ART.glob("02*.pdf"))
ARCHIVE = ROOT / "万崇文-202401150107-结构设计原理B.zip"


def version():
    for path in (ARCHIVE, BOOK, SHEET, CAD):
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    with ZipFile(ARCHIVE) as pkg:
        files = [n for n in pkg.namelist() if not n.endswith("/")]
        mismatch = [
            n for n in files if not (ROOT / n).is_file() or (ROOT / n).read_bytes() != pkg.read(n)
        ]
        print("压缩包文件", len(files), "与工作区不一致的文件", mismatch)


def task():
    rows = (ROOT / "钢筋混凝土简支T梁主梁设计任务书.md").read_text(encoding="utf-8").splitlines()
    row = next(s for s in rows if s.startswith("| 2 | 20 |"))
    geometry = next(s for s in rows if s.startswith("| 20 | 19.96 |"))
    dims = [float(x) for x in geometry.strip("|").split("|")]
    assert dims == [20, 19.96, 19.60, 1500, 2100, 200, 80, 160], "本程序仅适用于报告所列截面"
    return tuple(float(re.search(r"\d+\.\d+", x)[0]) for x in row.split("|")[3:9])


G, P, QI, Q, V0, VH = task()
MD = 1.2 * G + 1.4 * (QI + 0.75 * P)
MS, ML = G + 0.7 * Q + 0.4 * P, G + 0.4 * (Q + P)
H, h, b, be = 9800, 1500, 200, 1640
ec, es, fsd, fcd = 31500, 200000, 330, 16.1
n = es / ec
dia = dict(enumerate([32, 28, 22, 32, 32, 32, 28, 8, 6, 8, 12, 8, 22], 1))
od = {6: 7.0, 8: 9.3, 12: 13.9, 22: 25.1, 28: 31.6, 32: 35.8}


def axes(doc):
    """(u,y,z) 坐标。只取沿三坐标轴的直线段，弧段折线及空间斜线不作平行段。"""
    segments = defaultdict(list)
    lengths, counts = Counter(), Counter()
    depth, tangent = {}, {}
    for ent in doc.modelspace().query("POLYLINE"):
        if not ent.dxf.layer.startswith("3D-N"):
            continue
        name, key, outer, length = (v.value for v in ent.get_xdata("TBEAM"))
        i = int(name[1:])
        assert outer == (8 if i == 8 else od[dia[i]])
        counts[i] += 1
        lengths[i] += length / 1000
        points = [(p.x, h - p.z, p.y - 5600) for p in ent.points()]
        chord = sum(dist(a, c) for a, c in pairwise(points))
        # 用各直段和弧段的弦长总和交叉核对 DXF 标注的轴线展开长。
        assert -1e-5 <= length - chord < 0.1
        for a, c in pairwise(points):
            delta = [k for k in range(3) if abs(a[k] - c[k]) > 1e-6]
            if len(delta) != 1:
                continue
            k = delta[0]
            lo, hi = sorted((a[k], c[k]))
            perp = tuple(a[j] for j in range(3) if j != k)
            segments[k].append((i, key, outer, lo, hi, perp))
            if k == 0 and i <= 6 and lo < H < hi:
                depth[i], tangent[i] = a[1], lo
    mass = {i: length * pi * dia[i] ** 2 / 4 * 7850e-6 for i, length in lengths.items()}
    print("N1～N13 根数", *(counts[i] for i in range(1, 14)), "共", sum(counts.values()))
    print(
        f"kg  HRB400 {sum(mass.values()) - mass[8]:.3f}  HPB300 {mass[8]:.3f}  合计 {sum(mass.values()):.3f}"
    )
    assert len(depth) == 6
    return segments, depth, tangent


def clearances(segments):
    print("\n净距筛查  只列平行重叠、外缘有间隙且小于 20 mm 的直段。焊接相贴及交叉点不计。")
    pairs = defaultdict(list)
    for k, lines in segments.items():
        for (i, _, di, li, ri, a), (j, _, dj, lj, rj, c) in combinations(lines, 2):
            lo, hi = max(li, lj), min(ri, rj)
            gap = dist(a, c) - (di + dj) / 2
            if hi > lo and 1e-6 < gap < 20 - 1e-6:
                nom = dist(a, c) - (dia[i] + dia[j]) / 2
                pairs[k, i, j, round(gap, 6), round(nom, 6)].append((lo, hi, a, c))
    for (k, i, j, gap, nom), matches in sorted(pairs.items()):
        lo, hi, a, c = min(matches, key=lambda x: sum(x[2] + x[3]))
        xy = ("y,z", "u,z", "u,y")[k]
        a, c = tuple(round(v, 3) for v in a), tuple(round(v, 3) for v in c)
        print(
            f"N{i}/N{j}  {len(matches)} 处  外包 {gap:.3f}  公称 {nom:.3f}  "
            f"{'uyz'[k]}={lo:.3f}～{hi:.3f}  代表点 ({xy}) {a} 和 {c}"
        )


def detail(doc):
    model = doc.modelspace()
    welds = Counter()
    total = 0
    for line in model.query('LINE[layer=="3D-WELD"]'):
        group, bars, faces, *_ = (v.value for v in line.get_xdata("TBEAM"))
        d = max(dia[int(t)] for t in re.findall(r"N(\d+)", bars))
        length = line.dxf.start.distance(line.dxf.end)
        assert faces == 2 and abs(length - (2.5 if group == "S" else 5) * d) < 1e-5
        total += faces * length
        welds[group] += 1
    print(f"\n双面侧焊 {dict(welds)}  总长 {total / 1000:.3f} m")
    axes_u = sorted(e.dxf.start.x for e in model.query('LINE[layer=="3D-PROBE"]'))
    print(
        f"试插线 {len(axes_u)}  最大步距 {max(v - u for u, v in pairwise(axes_u)):.1f}"
        f"  左、右距端 {axes_u[0] + 180:.1f}、{2 * H + 180 - axes_u[-1]:.1f} mm"
    )
    # 中线 z=0。仅用前两道箍筋偏钩尾直段和第一根翼板横筋作必要条件。
    # 斜线投影在 u 轴上排除的半区间长为两半径之和除以夹角余弦。
    shadows = []
    for e in model.query('POLYLINE[layer=="3D-N08" | layer=="3D-N11"]'):
        name, key, outer, _ = (v.value for v in e.get_xdata("TBEAM"))
        if float(key) > -100:
            continue
        for a, c in pairwise(e.points()):
            za, zc = a.y - 5600, c.y - 5600
            du, dz = c.x - a.x, zc - za
            if za * zc >= 0 or (name == "N8" and abs(du) < 1e-6):
                continue
            u0 = a.x - du * za / dz
            cos_a = abs(dz) / hypot(du, dz)
            radius_sum = 10 + outer / 2
            # 核实最不利垂足仍在线段中，排除无限延长线造成的假遮挡。
            assert min(abs(za), abs(zc)) >= radius_sum * abs(du) / hypot(du, dz)
            shadows.append((u0, cos_a, outer / 2, name))
    first, cross, second = sorted(shadows)
    for u0, ca, r, name in (first, cross, second):
        print(f"{name} 对直径 20 的中线竖棒排除 u = {u0 - (10 + r) / ca:.3f} ～ {u0 + (10 + r) / ca:.3f}")
    ux, _, rx, _ = cross
    upper = max((ca * (abs(ux - u0) - rx) - r) / (1 + ca) for u0, ca, r, _ in (first, second))
    assert first[0] <= -130 and abs(second[0] + 80) < 0.1
    print(f"距端 50～100，沿 z=0 竖插的直径上界 {2 * upper:.4f} mm，未留余隙")


def drawing(doc):
    """分别量取布局和成品 PDF 的实际线宽及线位，不使用出图脚本。"""
    tab = doc.layouts.get("S-01 A3")
    ties = [e for e in tab if e.dxf.layer == "S-TIES"]
    print(
        "\nS-01 箍筋对象（图元，纸面线宽 mm）",
        Counter((e.dxftype(), e.dxf.lineweight / 100) for e in ties),
    )
    with pymupdf.open(SHEET) as paper:
        page = paper[0]
        paths = [
            (tuple(round(x * 25.4 / 72, 3) for x in q["rect"]), round(q["width"] * 25.4 / 72, 3))
            for q in page.get_drawings()
            if q["width"]
        ]

    def pick(x, y):
        return next(
            (rect, w)
            for rect, w in paths
            if hypot(rect[0] - x, rect[1] - y) < 0.01 and rect[3] - rect[1] > 20
        )

    end, we = pick(43, 36)
    first, wt = pick(43.6, 37.64)
    third, w3 = pick(46.2, 37.64)
    axis, wa = pick(46.6, 31)
    edge, wc = pick(356, 25.3)
    hoop, wh = pick(375.77, 26.49)
    print(f"PDF 梁端线 {we}，首箍线 {wt}，净距 {first[0] - end[0] - (we + wt) / 2:.3f} mm")
    print(f"PDF 第三箍 {w3}，支座轴线 {wa}，净距 {axis[0] - third[0] - (w3 + wa) / 2:.3f} mm")
    print(f"PDF 跨中轮廓 {wc}，N8 线宽 {wh}，梁底净距 {edge[3] - hoop[3] - (wc + wh) / 2:.3f} mm")


def phi(u):
    return u * (2 * H - u) / H**2


def moments(width, x, slope):
    """实际或等厚截面从梁顶到 x 的面积、一阶和二阶矩。按分段线性宽度精确积分。"""
    tip = 160 - (width - b) * 80 / 1900
    pieces = [(0, h, b, 0)]
    if slope:
        pieces += [(0, tip, width - b, 0), (tip, 160, 160 * 1900 / 80, -1900 / 80)]
    else:
        pieces.append((0, 120, width - b, 0))

    def part(t, A, B, j):
        return A * t ** (j + 1) / (j + 1) + B * t ** (j + 2) / (j + 2)

    return tuple(
        sum(part(min(x, end), A, B, j) - part(start, A, B, j) for start, end, A, B in pieces if x > start)
        for j in range(3)
    )


def solve(f, lo=0, hi=h):
    assert f(lo) <= 0 <= f(hi)
    for _ in range(64):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def cracked(width, steel, slope):
    area, sy, iy = steel

    def balance(x):
        A, S, _ = moments(width, x, slope)
        return A * x - S - n * (sy - area * x)

    x = solve(balance)
    A, S, I = moments(width, x, slope)
    return x, I - 2 * x * S + A * x * x + n * (iy - 2 * x * sy + area * x * x)


def stiffness(width, steel, slope):
    A, S, I = [u + (n - 1) * v for u, v in zip(moments(width, h, slope), steel)]
    y0 = S / A
    B0 = 0.95 * ec * (I - S * y0)
    Au, Su, _ = moments(width, y0, slope)
    mcr = 2 * (Au * y0 - Su) * 2.20 / 1e6
    Bcr = ec * cracked(width, steel, slope)[1]
    return B0, Bcr, mcr


def deflection(steel, cuts):
    B0, Bcr, mcr = stiffness(2100, steel[6], False)

    def inv(r):
        return r / B0 + (1 - r) / Bcr

    force = 1.6e6 * 5 * (2 * H) ** 2 / 48 * inv((mcr / MS) ** 2)
    print(
        f"\n跨中等刚度 B={1 / inv((mcr / MS) ** 2):.6g}  Mcr={mcr:.3f}  总挠度 {force * MS:.4f}  可变 {force * (MS - G):.4f}  预拱 {force * (G + MS) / 2:.4f}"
    )
    # 与原书的辛普森求积不同，直接积分 u*phi 和 u/phi。开裂前后在 Mcr 处分段。
    from math import log

    def u_phi(u):
        return 2 * u**3 / (3 * H) - u**4 / (4 * H**2)

    def u_div_phi(u):
        return -(H**2) * log(1 - u / (2 * H))

    for width in (2100, be):
        total = full = 0
        for k, (left, right) in enumerate(pairwise(cuts), 2):
            B0, Bcr, mcr = stiffness(width, steel[k], True)
            c = min(right, max(left, H * (1 - sqrt(1 - mcr / MS))))
            total += (u_phi(c) - u_phi(left)) / B0 + (u_phi(right) - u_phi(c)) / Bcr
            total += (1 / B0 - 1 / Bcr) * (mcr / MS) ** 2 * (u_div_phi(right) - u_div_phi(c))
            full += (u_phi(right) - u_phi(left)) / Bcr
        print(
            f"斜底宽 {width}  总挠度 {1.6e6 * MS * total:.4f}  可变 {1.6e6 * (MS - G) * total:.4f}"
            f"  全开裂可变 {1.6e6 * (MS - G) * full:.4f}"
        )


def shear(tan, h0, rho, folds):
    def vd(t):
        return V0 + (VH - V0) * t / H

    def veq(t):
        return 2000 * MD / H * (1 - t / H)

    def vcs(height, percent, pitch):
        return (
            0.00045
            * 1.10
            * b
            * height
            * sqrt((2 + 0.6 * min(percent, 2.5)) * sqrt(35) * 2 * pi * 4**2 * 250 / (b * pitch))
        )

    def projection(s, v):
        def kh(t):
            return h0[2 + sum(t >= tan[j] for j in range(3, 7))]

        def residual(t):
            return t - s - 0.6 * min(3 * kh(t), 1000 * MD * phi(t) / v(t))

        # 在 h0 不连续处分段，避免把跳变误判为零点。
        cuts = [s] + [tan[j] for j in range(3, 7) if s < tan[j] < s + 2700] + [s + 2700]
        for a, c in pairwise(cuts):
            if residual(a) <= 0 <= residual(c - 1e-7):
                t = solve(residual, a, c - 1e-7)
                assert abs(residual(t)) < 1e-6
                return t - s, v(t), vcs(kh(t), rho[2 + sum(s > tan[j] for j in range(3, 7))], 125) - v(t)
        raise ValueError(s)

    print("\n起点    投影 c    剪力    仅混凝土与箍筋余量（课程包络配对）")
    for s in sorted([750, 2300, *folds.values(), *(tan[i] for i in folds)]):
        print("{:8.2f} {:8.2f} {:8.2f} {:8.2f}".format(s, *projection(s, vd)))
    print("等效均布另算，s=750，上表后三列", "{:.2f} {:.2f} {:.2f}".format(*projection(750, veq)))
    for s, pitch in [(0, 80), (2300, 125)]:
        resistance = vcs(min(h0.values()), min(rho.values()), pitch)
        print(
            f"分区起点 {s}  抗力下界 {resistance:.3f}  课程余量 {resistance - vd(s):.3f}"
            f"  兼顾均布余量 {resistance - max(vd(s), veq(s)):.3f}"
        )


def bending(y, tan):
    print("\n组合 M* / Ms / Ml", f"{MD:.4f} {MS:.3f} {ML:.3f}")
    area = {i: pi * dia[i] ** 2 / 2 for i in y}
    steel = {
        k: tuple(sum(area[i] * y[i] ** j for i in range(1, k + 1)) for j in range(3)) for k in range(2, 7)
    }
    h0 = {k: sy / A for k, (A, sy, _) in steel.items()}
    rho = {k: 100 * steel[k][0] / (b * h0[k]) for k in steel}
    cuts = [0, *(tan[i] for i in range(3, 7)), H]
    folds = {i: tan[i] - 10.5 * dia[i] * (sqrt(2) - 1) for i in range(3, 7)}
    Ac = moments(2100, h, True)[0]
    q = 26 * Ac * 1.2 / 1e6
    print(f"混凝土 {Ac * 19.96 / 1e6:.5f} m³  起吊跨中 M {q * (9.8**2 - 0.18**2) / 2:.4f}")
    print("排数   As     h0     x    Mu(等厚)   Mu(斜底)   等厚余量   Wcr     最大压应力  最下排拉应力")
    zmin = h
    for k, u in enumerate(cuts[1:], 2):
        A, sy, _ = steel[k]
        x = A * fsd / (be * fcd)
        assert x < 120
        mr = A * fsd * (h0[k] - x / 2) / 1e6
        xs = solve(lambda w, As=A: moments(be, w, True)[0] * fcd - As * fsd)
        mrs = (fsd * sy - fcd * moments(be, xs, True)[1]) / 1e6
        de = sum(dia[i] ** 2 for i in range(1, k + 1)) / sum(dia[i] for i in range(1, k + 1))
        rte = max(0.01, min(0.10, A / (2 * b * (h - h0[k]))))
        sig = MS * phi(u) * 1e6 / (0.87 * sy)
        wcr = (1 + 0.5 * ML / MS) * sig / es * (h - y[1] - dia[1] / 2 + 1.3 * de) / (0.36 + 1.7 * rte)
        Mt = q * (u * (2 * H - u) - 180**2) / 2
        cr = [cracked(be, steel[k], slope) for slope in (False, True)]
        zmin = min(zmin, *(h0[k] - a / 3 for a, _ in cr))
        sc = max(Mt * a / I for a, I in cr)
        ss = max(Mt * n * (y[1] - a) / I for a, I in cr)
        print(
            f"{k} {A:9.3f} {h0[k]:8.3f} {x:7.3f} {mr:9.3f} {mrs:9.3f}"
            f" {mr - MD * phi(u):9.3f} {wcr:9.6f} {sc:8.4f} {ss:9.4f}"
        )
    print(
        f"施工主拉上界 {q * H / (b * zmin):.5f}  按箍距 125 可承担 {2 * pi * 4**2 * 225 / (125 * b):.5f} MPa"
    )
    # 按书中锚固筛选条件逐段求下界，用各直线控制段的端点和驻点验算。
    X = max(x, xs) / 2
    start, cross = {}, {}
    for i, top in zip(range(3, 7), (0, 1000, 1970, 2920)):
        r = 10.5 * dia[i]
        p = 0 if i == 3 else (680 + r) / sqrt(2)
        ua = top + (r if i == 3 else r * (sqrt(2) - 1)) / sqrt(2) + (33 * dia[i] - p) / sqrt(2)
        ya = ua - top + (41 if i == 3 else 115.7)
        start[i] = max(tan[i], ua / (1 - ya / h))
        cross[i] = folds[i] + (y[i] - X) * (sqrt(2) - 1)
    minimum = float("inf")
    for lo, hi in pairwise(sorted({0, H, *start.values(), *cross.values()})):
        active = [i for i in y if i <= 2 or lo >= start[i]]

        def resistance(t, rows=active):
            return (
                fsd
                / 1e6
                * sum(
                    area[i] * (y[i] - X if i <= 2 else min(y[i] - X, (y[i] - X + t - folds[i]) / sqrt(2)))
                    for i in rows
                )
            )

        gradient = (resistance(hi) - resistance(lo)) / (hi - lo)
        u = min(hi, max(lo, H - gradient * H**2 / (2 * MD)))
        minimum = min(minimum, resistance(u) - MD * phi(u))
    print(f"按书中模型斜截面抗弯下界最小余量 {minimum:.3f} kN·m")
    shear(tan, h0, rho, folds)
    deflection(steel, cuts)


if __name__ == "__main__":
    version()
    document = ezdxf.readfile(CAD)
    segments, y, tan = axes(document)
    clearances(segments)
    detail(document)
    drawing(document)
    bending(y, tan)
