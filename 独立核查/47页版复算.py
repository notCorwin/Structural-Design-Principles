"""47 页课程版独立抽算，只读，Python 3.10+，无第三方依赖。

在工作目录中运行 python3 -B 独立核查/47页版复算.py。
从原始表格、材料常数与图示配筋出发，交付数据仅作比较。通过表示版本和
选定数值相符，不代表设计条件、规范适用性、施工质量或课程过程已获认可。
"""

import json
import re
from bisect import bisect_left, bisect_right
from hashlib import sha256
from itertools import accumulate, pairwise
from math import hypot, isclose, pi, sqrt
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "万崇文-202401150107-结构设计原理B.zip"
BOOK = ROOT / "课设成果/02 设计计算书.pdf"
DATA = ROOT / "课设成果/复算与制图/校核与坐标.json"
TASK = ROOT / "钢筋混凝土简支T梁主梁设计任务书.md"
BOOK_HASH = "ee5b9bf8478434c13547acc2607d4a9758a898a701b67d9a4beb7fa93984fe4d"
ZIP_HASH = "f3cf449fa2cce7c8645706dadb29597866e4e4df73eee8e404eef4cb8a99cf75"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(name, value, reference, tol=1e-6):
    require(
        isclose(value, reference, rel_tol=2e-10, abs_tol=tol),
        f"{name} 差异，复算 {value}，交付 {reference}",
    )


def files():
    for path, digest in [(BOOK, BOOK_HASH), (BUNDLE, ZIP_HASH)]:
        require(sha256(path.read_bytes()).hexdigest() == digest, f"版本已变，请重核 {path.name}")
    with ZipFile(BUNDLE) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == 51 and z.testzip() is None, "压缩包清单或 CRC 异常")
        for name in names:
            path = (ROOT / name).resolve()
            require(path.is_relative_to(ROOT / "课设成果"), f"发现非课程文件 {name}")
            require(path.read_bytes() == z.read(name), f"与归档不同 {name}")
    print("已锁定 47 页计算书和正式压缩包，包内 51 个文件与目录同名文件逐字节一致。")


def numeric_row(marker, n):
    rows = [line for line in TASK.read_text(encoding="utf-8").splitlines() if line.startswith(marker)]
    require(len(rows) == 1, f"未能唯一识别 {marker}")
    return [
        float(re.search(r"\d+(?:\.\d+)?", item).group()) for item in rows[0].strip("|").split("|")[:n]
    ]


def root(fun, lo, hi):
    """在已知异号的区间二分。"""
    require(fun(lo) <= 0 <= fun(hi), "求根区间未夹住目标")
    for _ in range(65):
        mid = (lo + hi) / 2
        if fun(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def area(d):
    return pi * d**2 / 4


def run():
    files()
    span, pref, calc, h, width, b, edge, thick = numeric_row("| 20 | 19.96 |", 8)
    group, span2, dead, ped, impact, car, v0, vh = numeric_row("| 2 | 20 |", 8)
    require(group == 2 and span == span2 == 20, "参数行不匹配")
    length, half = 1000 * calc, 500 * calc
    overhang = (pref - calc) * 500
    fcd, ftd, ftk, ec, es, fs, fv = 16.1, 1.52, 2.20, 31500, 200000, 330, 250
    n = es / ec
    md = 1.2 * dead + 1.4 * (impact + 0.75 * ped)
    ms, ml = dead + 0.7 * car + 0.4 * ped, dead + 0.4 * (car + ped)
    hf = (edge + thick) / 2
    gross = b * h + (width - b) * hf
    bw = min(length / 3, width, b + 2 * min((width - b) / 2, 3 * (thick - edge)) + 12 * edge)

    def phi(u):
        return u * (length - u) / half**2

    def v(u):
        return v0 + (vh - v0) * u / half

    def veq(u):
        return 2000 * md * (half - u) / half**2

    # S-01、S-02 中的两片对称骨架。由外包径逐层累加，y 自梁顶向下。
    ds = [32, 25, 22, 32, 32, 32]
    ods = [35.8, 28.4, 25.1, 35.8, 35.8, 35.8]
    ys = [h - 53.5]
    for first, second in pairwise(ods):
        ys.append(ys[-1] - (first + second) / 2)
    areas = [2 * area(d) for d in ds]
    top = [41, 119.7, 119.7, 119.7]
    upper = [0, 1000, 1970, 2920]
    radii = [10.5 * d + 6 for d in ds[2:]]
    bends = [u + y - t for u, y, t in zip(upper, ys[2:], top)]
    cut = [x + r * (sqrt(2) - 1) for x, r in zip(bends, radii)]
    tie = list(accumulate([31 - overhang, 105, 95, 95, 74] + [80] * 26 + [125] * 60))
    compare("跨中箍位置", tie[-1], half)
    sv = 2 * area(8)
    stations = sorted([*bends, *cut, h / 2, tie[3], tie[4], tie[30]])
    split = tie[30]

    def depth(k):
        return sum(a * y for a, y in zip(areas[:k], ys)) / sum(areas[:k])

    def ratio(k):
        return 100 * sum(areas[:k]) / (b * depth(k))

    def moments(x, w, slope):
        """顶面至 x 范围内按实际条带宽度求零、一、二次矩。"""
        if slope:
            end = thick - (thick - edge) * (w - b) / (width - b)
            segments = [
                (0, end, w, 0),
                (end, thick, b + thick * (width - b) / (thick - edge), -(width - b) / (thick - edge)),
                (thick, h, b, 0),
            ]
        else:
            segments = [(0, hf, w, 0), (hf, h, b, 0)]

        def integral(p):
            return sum(
                a * (min(x, r) ** (p + 1) - l ** (p + 1)) / (p + 1)
                + c * (min(x, r) ** (p + 2) - l ** (p + 2)) / (p + 2)
                for l, r, a, c in segments
                if x > l
            )

        return tuple(integral(p) for p in range(3))

    def ultimate(k, slope):
        force = fs * sum(areas[:k])
        x = root(lambda z: fcd * moments(z, bw, slope)[0] - force, 0, h)
        a, q, _ = moments(x, bw, slope)
        return x, force * (depth(k) - q / a) / 1e6

    def cracked(k, w, slope):
        a = n * sum(areas[:k])

        def balance(x):
            ac, qc, _ = moments(x, w, slope)
            return x * ac - qc - a * (depth(k) - x)

        x = root(balance, 0, h)
        ac, qc, ic = moments(x, w, slope)
        inertia = (
            ic - 2 * x * qc + x * x * ac + n * sum(ar * (y - x) ** 2 for ar, y in zip(areas[:k], ys))
        )
        return x, inertia

    def crack(k, u, delta=0):
        d = sum(d * d for d in ds[:k]) / sum(ds[:k])
        ac = sum(areas[:k])
        h0 = depth(k) - delta
        rho = min(0.1, max(0.01, ac / (2 * (h - h0) * b)))
        stress = ms * phi(u) * 1e6 / (0.87 * ac * h0)
        cover = h - ys[0] - ds[0] / 2 + delta
        return (1 + 0.5 * ml / ms) * stress / es * (cover + 1.3 * d) / (0.36 + 1.7 * rho)

    # 交付 JSON 只用作比较对象，不导入原项目代码。
    saved = json.loads(DATA.read_text(encoding="utf-8"))
    ref = saved["A"]
    for key, val in {
        "Md": md,
        "Ms": ms,
        "Ml": ml,
        "A": gross,
        "bf": bw,
        "vol": gross * pref / 1e6,
    }.items():
        compare(key, val, ref["p"][key])
    print(f"弯矩基本、频遇、准永久 {md:.4f} / {ms:.2f} / {ml:.2f} kN·m，有效翼宽 {bw:g} mm")
    guess = h - (25 + 8 + 0.07 * h)
    assumed_x = root(lambda x: fcd * bw * x * (guess - x / 2) - md * 1e6, 0, hf)
    compare("试配面积", fcd * bw * assumed_x / fs, ref["f"]["req"])
    compare("最小配筋百分率", max(0.2, 45 * ftd / fs), ref["f"]["minP"])
    margins, widths, lift_c, lift_s, arms = [], [], [], [], []
    qlift = 1.2 * 26 * gross / 1e6
    for k, u in enumerate(cut + [half], 2):
        section = ref["f"]["sec"][k - 2]
        x, mu = ultimate(k, False)
        xx, mm = ultimate(k, True)
        for key, val in {
            "As": sum(areas[:k]),
            "h0": depth(k),
            "x": x,
            "Mu": mu,
            "trueX": xx,
            "trueMu": mm,
            "P": ratio(k),
        }.items():
            compare(f"{k} 排 {key}", val, section[key])
        margins.append((mu - md * phi(u), u))
        widths.append(crack(k, u))
        moment = qlift * (u * (length - u) - overhang**2) / 2
        for actual in [False, True]:
            xn, inertia = cracked(k, bw, actual)
            lift_c.append(moment * xn / inertia)
            lift_s.append(n * moment * (ys[0] - xn) / inertia)
            arms.append(depth(k) - xn / 3)
    print(f"跨中钢筋 {sum(areas):.4f} mm²，h₀ {depth(6):.3f} mm，抗力 {mu:.4f} / {mm:.4f} kN·m")
    print(f"沿梁正截面最小余量 {min(margins)[0]:.4f} kN·m，位于 u = {min(margins)[1]:.3f} mm 左侧")
    compare("等厚截面分段最小余量", min(margins)[0], min(r["reserve"] for r in ref["f"]["tests"]))
    for i, station in enumerate(cut):
        compare("下切点", station, ref["f"]["tests"][i]["u"])
        capacity = ultimate(i + 2, False)[1]
        if capacity <= md:
            u = root(lambda a, target=capacity: md * phi(a) - target, 0, half)
            compare("抗力与包络交点", u, ref["f"]["sec"][i]["full"])
    vhalf = v(h / 2)
    basic_spacing = (
        0.2e-6 * 1.1**2 * (2 + 0.6 * ratio(2)) * sqrt(35) * sv * fv * b * depth(2) ** 2 / vhalf**2
    )
    for key, value in {
        "cap": 0.51e-3 * sqrt(35) * b * depth(6),
        "lim": 0.5e-3 * ftd * b * depth(6),
        "Vprime": vhalf,
        "allShare": basic_spacing,
        "svmax": basic_spacing / 0.9**2,
    }.items():
        compare("抗剪配筋 " + key, value, ref["s"][key])
    for i, start in enumerate([h / 2, *bends[:3]]):
        demand = max(0, v(start) - 0.90 * vhalf) * sqrt(2) / (0.75e-3 * fs)
        compare("弯起筋需求", demand, ref["s"]["shares"][i]["req"])

    # 与原稿不同，逐个配筋区间反解投影方程，排除截面跳变时产生的伪根。
    def tip(s, shear):
        valid = []
        for k, (lo, hi) in enumerate(pairwise([0, *cut, half]), 2):
            lo = max(lo, s)
            if lo >= hi:
                continue

            def residual(t, k=k):
                if shear(t) <= 0:
                    return t - s - 1.8 * depth(k)
                return t - s - min(600 * md * phi(t) / shear(t), 1.8 * depth(k))

            if residual(lo) <= 0 <= residual(hi):
                x = root(residual, lo, hi)
                if 2 + bisect_right(cut, x) == k:
                    valid.append(x)
        require(len(valid) == 1, f"起点 {s} 不具唯一投影解，所得 {valid}")
        return valid[0]

    def vcs(h0, p, pitch):
        return 0.45e-3 * 1.1 * b * h0 * sqrt((2 + 0.6 * min(p, 2.5)) * sqrt(35) * sv * fv / (b * pitch))

    for kind, shear in [("checks", v), ("paired", veq)]:
        residuals = []
        for s, row in zip(stations, ref["s"][kind], strict=True):
            t = tip(s, shear)
            row_count = 2 + bisect_left(cut, s)
            h0 = depth(2 + bisect_right(cut, t))
            pitch = 95 if kind == "paired" and t <= split else 125
            vc = vcs(h0, ratio(row_count), pitch)
            for key, number in {"s": s, "t": t, "V": shear(t), "margin": vc - shear(t)}.items():
                compare(f"{kind} 起点 {s:g} {key}", number, row[key], 2e-6)
            residuals.append((vc - shear(t), s, t))
            if kind == "checks":
                bent_strength = 0
                for i, r in enumerate(radii):
                    # 斜切面和直段的交点。仅交于弯弧的钢筋不计。
                    h0s = depth(row_count)
                    u = (t * h0s + (t - s) * (upper[i] - top[i])) / (h0s + t - s)
                    entry = upper[i] + (r if i == 0 else r * (sqrt(2) - 1)) / sqrt(2)
                    exit_u = cut[i] - r / sqrt(2)
                    if entry <= u <= exit_u and s <= u <= t:
                        sine = min(1 / sqrt(2), max(0, (cut[i] - t) / r))
                        bent_strength += 0.75e-3 * fs * areas[2 + i] * sine
                compare(f"弯筋抗剪 {s:g}", bent_strength, row["vsb"], 2e-6)
        gap, start, end = min(residuals)
        title = "题给包络、统一 125" if kind == "checks" else "等效均布、分区箍距"
        print(f"{title}，12 个起点不计弯筋最小余量 {gap:.4f} kN，s = {start:g}，t = {end:.3f} mm")

    for i, (u, pitch) in enumerate([(0, 95), (split, 125)]):
        limit = vcs(depth(6), ratio(2), pitch)
        compare("分区抗力", limit, ref["s"]["lower"][i]["cap"])
        print(
            f"区段自 {u:g} mm，抗力下界 {limit:.4f}，题给余量 {limit - v(u):.4f}，"
            f"兼顾均布余量 {limit - max(v(u), veq(u)):.4f} kN"
        )

    # 复现第 22～23 页自定下界，固定计入排数后在每个分段用三分法求最小。
    # 这只检验该模型内部的计算，不判定支座锚固或实桥同工况平衡。
    xbound = max(x, xx) / 2
    active, corners = [0], []
    for i, r in enumerate(radii):
        proj = 0 if i == 0 else (680 + r) / sqrt(2)
        dist = ((r if i == 0 else r * (sqrt(2) - 1)) + 33 * ds[2 + i] - proj) / sqrt(2)
        start = max(cut[i], (upper[i] + dist) / (1 - (top[i] + dist) / h))
        active.append(start)
        corners.append(bends[i] + (ys[2 + i] - xbound) * (sqrt(2) - 1))
    active.append(half)

    def inclined(k, u):
        z = [y - xbound for y in ys]
        for i in range(2, k):
            z[i] = min(z[i], (z[i] + u - bends[i - 2]) / sqrt(2))
        return sum(a * arm * fs for a, arm in zip(areas[:k], z)) / 1e6 - md * phi(u)

    gaps = []
    for k, (lo, hi) in enumerate(pairwise(active), 2):
        edges = [lo] + sorted(c for c in corners if lo < c < hi) + [hi]
        choices = []
        for a, bnd in pairwise(edges):
            choices.extend([a, bnd])
            for _ in range(70):
                m1, m2 = (2 * a + bnd) / 3, (a + 2 * bnd) / 3
                if inclined(k, m1) <= inclined(k, m2):
                    bnd = m2
                else:
                    a = m1
            choices.append((a + bnd) / 2)
        gaps.append(min(inclined(k, t) for t in choices))
        compare(f"斜弯下界 {k} 排", gaps[-1], ref["j"]["intervals"][k - 2]["gap"])
    print(f"补充斜截面抗弯下界最小余量 {min(gaps):.4f} kN·m")

    tau = qlift * half / (b * min(arms))
    for key, val in {
        "q": qlift,
        "mp": qlift * (half**2 - overhang**2) / 2e6,
        "sc": max(lift_c),
        "sb": max(lift_s),
        "tau": tau,
        "tie": sv * 225 / (b * 125),
    }.items():
        compare("吊装 " + key, val, ref["c"][key])
    print(
        f"吊装混凝土压应力、最下排拉应力、主拉应力 {max(lift_c):.4f} / {max(lift_s):.4f} / {tau:.5f} MPa"
    )
    check = {q["name"]: q["value"] for q in ref["checks"]}
    critical = root(lambda delta: crack(6, half, delta) - 0.2, 0, 10)
    compare("裂缝触限", critical, ref["f"]["tol"])
    compare("最大裂缝", max(widths), check["最大裂缝"])
    shifted = max(crack(k, min(half, u + 20), 5) for k, u in enumerate(cut + [half], 2))
    compare("联合偏差", shifted, check["保护层增加 5、切点后移 20 的裂缝"])
    print(f"裂缝最大 {max(widths):.7f}，联合偏差 {shifted:.7f}，跨中整体上移触限 {critical:.4f} mm")

    # 例 9-3 主算，分布钢筋及受压钢筋的刚度不计。
    a, q, i0 = moments(h, width, False)
    y0 = (q + (n - 1) * depth(6) * sum(areas)) / (a + (n - 1) * sum(areas))
    i0 = i0 - 2 * q * y0 + a * y0**2 + (n - 1) * sum(ar * (y - y0) ** 2 for ar, y in zip(areas, ys))
    at, qt, _ = moments(y0, width, False)
    mcr = 2 * (at * y0 - qt) * ftk / 1e6
    _, icr = cracked(6, width, False)
    r = (mcr / ms) ** 2
    stiff = ec / (r / (0.95 * i0) + (1 - r) / icr)
    fl = 1.6 * 5e6 * ms * length**2 / (48 * stiff)
    fq = fl * (1 - dead / ms)
    camber = fl - fq / 2
    for key, val in {
        "y0": y0,
        "I0": i0,
        "Icr": icr,
        "Mcr": mcr,
        "B": stiff,
        "wl": fl,
        "wq": fq,
        "cam": camber,
    }.items():
        compare("挠度 " + key, val, ref["w"][key])
    print(f"长期总挠度 {fl:.4f}，可变作用 {fq:.4f}，计算预拱 {camber:.4f} mm")

    # 沿轴线重新展开，钢筋质量比较未舍入值。
    lengths = [length + 3 + pi * r + 2 * (1336.9 - 101.8) for r in (109.6, 77.5)]
    for i, r in enumerate(radii):
        upper_angle = pi / 2 if i == 0 else pi / 4
        tangent = r if i == 0 else r * (sqrt(2) - 1)
        straight = sqrt(2) * (ys[i + 2] - top[i]) - tangent - r * (sqrt(2) - 1)
        half_end = straight + r * (pi / 4 + upper_angle) + (480 if i == 0 else 680)
        lengths.append(length - 2 * cut[i] + 2 * half_end)
    lengths.extend(
        [
            pref * 1000 - 58,
            2 * (ys[0] - 86) + 78.5 + 2.5 * pi * 22.75 + 2 * 48,
            pref * 1000 - 54,
            overhang - 27 + 2800,
            width - 60,
            pref * 1000 - 60,
            2 * 765,
        ]
    )
    counts = [2] * 7 + [2 * len(tie) - 1, 18, 36, 2 * 3 + 191, 14, 2]
    diameters = ds + [28, 8, 6, 6, 12, 8, 22]
    masses = []
    for i, (l, count, d, row) in enumerate(
        zip(lengths, counts, diameters, saved["g"]["steel"]["rows"], strict=True), 1
    ):
        kg = area(d) * l * count * 7850e-9
        for key, val in {"d": d, "length": l, "num": count, "kg": kg}.items():
            compare(f"N{i} {key}", val, row[key])
        masses.append(kg)
    compare("全梁钢筋", sum(masses), saved["g"]["steel"]["total"])
    print(f"单片梁 {gross * pref / 1e6:.5f} m³，钢筋 {sum(counts)} 根，合计 {sum(masses):.5f} kg")

    # 仅改变标注的单个条件。这些结果不用于替换原设计。
    parallel = hypot(149 - 111.1, 62 - 39.25) - (ods[0] + 8) / 2
    compare("端部平行净距", parallel, check["平行非贴焊直段最小净距"])
    zero_od = 2 * (62 - 39.25 - 4)
    outer_trial = 31 + 0.6 + 2 * (2.4 + 0.8)
    print(f"端部平行净距 {parallel:.4f} mm，扣 2 后对应粒径上限 {(parallel - 2) / 2:.4f} mm")
    print(
        f"交叉位置固定轴线，N1 等效外包径 {zero_od:.2f} mm 时相切，"
        f"{outer_trial:.2f} mm 的包络算例净隙 {(zero_od - outer_trial) / 2:.2f} mm"
    )
    print(
        f"只计 36 根 Φ6，局部腹板与全 T 形分母的纵向配筋率 "
        f"{3600 * area(6) / (b * h):.4f}% / {3600 * area(6) / gross:.4f}%"
    )
    print(f"仅改 γ₀ 为 1.1，M = {md * 1.1:.5f} kN·m，V = {v0 * 1.1:.3f} kN。未据此重做设计。")
    print("以上抽算与本版记录相符。具体条文和适用条件见同目录的合规检查报告。")


if __name__ == "__main__":
    run()
