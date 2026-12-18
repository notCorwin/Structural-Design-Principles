"""独立复核册的图，使用已发布表。绘图不参与两套数值求解。"""

from __future__ import annotations

import json
from itertools import pairwise
from math import hypot
from pathlib import Path

from drafting import (
    DARK,
    GRAY,
    GREEN,
    HAIR,
    INK,
    LIGHT,
    WARM,
    WHITE,
    A,
    B,
    Pen,
    read,
    tone,
)

I = Path(__file__).resolve().parents[1] / "独立复核"


def load(name):
    return json.loads((I / (name + ".json")).read_text(encoding="utf-8"))


q = load("复核数据")
sp = load("端区空间复核")
st = {row["case"]: row for row in sp["test"]}
data = read(I / "P02-八号孔缘测点.csv")


def colors(t):
    palette = [
        (-1.0, "#314D70"),
        (0.0, "#EDF2F2"),
        (0.7, "#B1DDD6"),
        (1.65, "#137F79"),
        (2.65, "#FFCF6B"),
        (3.3, "#D06836"),
        (4.0, "#87312B"),
    ]
    if t <= -1:
        return palette[0][1]
    for (x, a), (y, b) in pairwise(palette):
        if t <= y:
            return tone(a, b, (t - x) / (y - x))
    return palette[-1][1]


def stressmap():
    p = Pen("G01-两种孔缘状态", 55)
    lo = 13
    wp = 69
    hp = 27
    p.text(0.5, 4, "8 号孔底", 2.65, GRAY)
    for a, field, title in [
        (lo, "九成模", "两口填实"),
        (lo + 80, "九成局部", "两口各空 30 mm"),
    ]:
        p.lab(a, 4, title, 3.35, DARK)
        p.lab(
            a + wp,
            4,
            f"峰值 {st[field]['peak']:.2f} MPa",
            3.2,
            A if field == "九成模" else B,
            "r",
        )
        # 每个洞边三角形取所邻多边形边对应的 4.5° 扇区。
        for r in data:
            angle = float(r["angle"])
            z0 = float(r["z0"])
            z1 = float(r["z1"])
            if z0 < 150 or angle >= 180:
                continue
            j = int(angle / 4.5)
            p.rect(
                a + j * wp / 40,
                9 + hp * (210 - z1) / 60,
                wp / 40 + 0.025,
                hp * (z1 - z0) / 60 + 0.025,
                colors(float(r[field])),
            )
        for angle in [0, 45, 90, 135, 180]:
            x = a + wp * angle / 180
            p.line(x, 36, x, 37, GRAY, 0.17)
            p.text(x, 39.1, "孔底 90°" if angle == 90 else f"{angle}°", 2.55, INK, "c")
        for v in range(0, 61, 30):
            y = 9 + v * hp / 60
            p.text(a - 1.2, y, str(v), 2.6, GRAY, "r")
            if v == 30:
                p.line(a, y, a + wp, y, WHITE, 0.26, [1, 1])
        p.rect(a, 9, wp, hp, None, DARK, 0.14)
    p.text(1.8, 22.5, "孔口深度 / mm", 2.6, GRAY, "c", ang=90)
    y = 45
    p.lab(1.2, y + 1.4, "主拉应力 / MPa", 2.85, DARK)
    for j in range(150):
        p.rect(35 + j * 0.83, y, 0.85, 2.9, colors(-1 + 5 * j / 150))
    for r in [-1, 0, 1, 2, 2.65, 3.3, 4]:
        x = 35 + (r + 1) * 24.9
        p.line(x, y + 3, x, y + 3.9, GRAY, 0.17)
        p.text(x, y + 6.3, f"{r:g}", 2.65, GRAY, "c")
    p.finish()


def narrow():
    p = Pen("G02-梁端的五处调整", 50)
    for base, k in ((1, 0), (86, 1)):
        bars = (
            [(-125.7, 39, 35.8), (-92, 39, 31.6), (-150, 61.5, 8), (-100, 61.5, 8)],
            [(-111.1, 39.25, 35.8), (-79, 39.25, 28.4), (-149, 62, 8), (-44, 62, 8)],
        )[k]
        col = B if not k else A
        p.flag(
            base,
            3,
            "修订前　N2 与第 2 道 N8" if not k else "本版　N2 与第 2 道 N8",
            col,
        )

        def X(t, base=base):
            return base + 1 + (t + 180) * 0.43

        def Y(t):
            return 46 - t * 0.43

        p.rect(X(-180), Y(86), 0.43 * 177, 0.43 * 86, LIGHT)
        p.line(X(-180), Y(86), X(-180), Y(0), DARK, 0.38)
        p.line(X(-180), Y(0), X(-3), Y(0), GRAY, 0.21, [2, 1])
        for j, (u, z, diameter) in enumerate(bars):
            a, b = X(u), Y(z)
            p.dot(
                a,
                b,
                0.43 * diameter / 2,
                GREEN if j < 2 else col,
                DARK if j < 2 else col,
                0.22,
            )
            if j < 2:
                p.text(a, b, f"N{j + 1}", 2.7, DARK, "c")
            else:
                p.text(a, b - 5.4, f"N8 · {j - 1}", 2.45, INK, "c")
        d, z, r = bars[1]
        d2, z2, r2 = bars[3]
        vx, vy = d2 - d, z2 - z
        U = hypot(vx, vy)
        gap = U - (r + r2) / 2
        t = (r / 2 + gap / 2) / U
        x, y = X(d + vx * t), Y(z + vy * t)
        dy = 2 if k else -4
        p.pathline([(x, y), (x + 4, y + dy), (base + 61, y + dy)], col, 0.22)
        p.dot(x, y, 0.52, col)
        p.lab(base + 61.4, y + dy, f"{gap:.2f}", 3, col)
        p.text(X(-180) + 2, 42, "u = −180", 2.55, GRAY)
        p.text(X(-6), 42, "z = 0", 2.55, GRAY, "r")
    p.finish()


def loads():
    p = Pen("G03-控制布载", 51)
    r = q["grid"]["control"][0]

    def X(x):
        return 12 + (x + 0.56) * 5.9

    def Z(z):
        return 25 + 2.93 * z

    p.rect(X(-0.56), Z(-6.3), 19.96 * 5.9, 12.6 * 2.93, LIGHT, DARK, 0.16)
    for u in [0, 18.84]:
        p.line(X(u), Z(-6.3), X(u), Z(6.3), INK, 0.28)
    for j in range(6):
        z = -5.25 + j * 2.10
        p.text(9.2, Z(z), "G" + str(j + 1), 2.75, B if j == 2 else GRAY, "r")
        p.line(
            X(-0.56),
            Z(z),
            X(19.40),
            Z(z),
            B if j == 2 else HAIR,
            0.36 if j == 2 else 0.18,
        )
    for n, edge in enumerate([-4.25, 4.25]):
        p.line(X(-0.56), Z(edge), X(19.4), Z(edge), GRAY, 0.26)
    for i, (z, u) in enumerate(
        zip(map(float, r["z"].split("|")), map(float, r["xp"].split("|")))
    ):
        for y in [z - 0.9, z + 0.9]:
            p.line(X(-0.56), Z(y), X(19.40), Z(y), A, 0.22, [1.5, 0.7])
            p.dot(X(u), Z(y), 0.9, A, WHITE, 0.14)
        p.lab(135, 12.5 + 12 * i, f"车道 {i + 1}", 2.9, A)
        p.text(135, 17.5 + 12 * i, f"z = {z:.3f} m", 2.8, INK)
    p.line(X(r["x"]), 5, X(r["x"]), 44, B, 0.28, [1, 1])
    p.lab(X(r["x"]), 2.25, "控制截面  u = " + str(r["x"]) + " m", 2.95, B, "c")
    p.text(135, 37, "纵向峰值重合", 2.75, GRAY)
    for x in [0, 4.71, 9.42, 14.13, 18.84]:
        p.text(X(x), 47.6, f"{x:g}", 2.6, GRAY, "c")
    p.text(135, 47.6, "u / m", 2.75, GRAY)
    p.finish()


def sensor():
    p = Pen("G04-孔口测量", 63)
    p.flag(0, 3, "左支点附近　/　取半梁近端")
    p.flag(85, 3, "D-H-08　/　试件表面虚拟标距")

    def x(d):
        return 5 + (d + 326) * 0.172

    def y(d):
        return 11 + (d - 1220) * 0.24

    p.rect(x(-300), y(1206), 0.172 * 360, 0.24 * 226, LIGHT)
    for u, n in ((-225, 3), (-127, 7)):
        for j, v in enumerate([1264, 1360]):
            a = x(u)
            h = y(v)
            p.dot(
                a,
                h,
                4.8,
                WARM if j + n == 8 else WHITE,
                B if j + n == 8 else DARK,
                0.27,
            )
            p.lab(a, h, f"{j + n:02}", 3.1, B if j + n == 8 else DARK, "c")
            if j + n == 8:
                p.dot(a, h + 4.9, 0.63, B)
    p.line(x(0), 7.8, x(0), y(1434), GRAY, 0.22, [1, 0.8])
    p.text(x(0) + 1.4, 57.8, "支点", 2.7, GRAY)
    p.arrow(x(-127), 59, x(-27), 59, DARK, 0.24, 1.6)
    p.text(x(-127) - 2, 59, "向跨中", 2.8, DARK, "r")
    p.line(x(-127), y(1360) + 4.9, x(-127) + 5, y(1360) + 8, B, 0.23)
    p.text(x(-127) + 5.7, y(1360) + 8, "孔底", 2.65, B)
    p.text(10, 59, "位置示意", 2.6, GRAY)
    a, b = 117, 32.5

    def U(t):
        return a + 0.553 * t

    def V(t):
        return b + 0.553 * t

    p.dot(a, b, 27 * 0.553, LIGHT, DARK, 0.3)
    for x0, y0, x1, y1, col in [
        (-35, 0, 35, 0, A),
        (0, -35, 0, 35, DARK),
        (-21, 28, 21, 28, B),
    ]:
        p.line(U(x0), V(y0), U(x1), V(y1), col, 0.45)
        for m, n in [(x0, y0), (x1, y1)]:
            p.dot(U(m), V(n), 0.98, col, WHITE, 0.18)
    p.text(141, 13, "竖向 70", 2.9, DARK)
    p.line(119, 13, 139, 13, DARK, 0.18)
    p.text(141, 32.5, "横向 70", 2.9, A)
    p.text(141, 48, "下弦 42", 2.9, B)
    p.line(130.5, 48, 139, 48, B, 0.18)
    p.text(85, 59, "圆心为原点，短弦两端为（±21，28），单位 mm。", 2.65, GRAY)
    p.finish()


def convergence():
    p = Pen("G05-局部收敛", 48)
    infos = sp["levels"]
    for k, x0, title, yl, field in [
        (0, 10, "半刚度填孔峰值 / MPa", [2, 2.2, 2.4, 2.6, 2.8], "peak"),
        (1, 98, "每孔 95% 分位最大值 / MPa", [1.0, 1.1, 1.2, 1.3], "q95"),
    ]:
        p.flag(x0 - 9, 3, title)
        pt = p.axes((x0, 10, 64, 26), [16, 24, 36, 56, 80], yl, xs=(11, 86))
        if not k:
            p.line(*pt(11, 2.65), *pt(86, 2.65), B, 0.22, [1, 0.9])
            p.text(x0 + 1.2, pt(13, 2.65)[1] - 1.65, "预警 2.65", 2.5, B)
        series = [pt(x, q[field]) for x, q in zip((16, 24, 36, 56, 80), infos)]
        col = A if k else DARK
        p.pathline(series, col, 0.52)
        for (x, y), v in zip(series, infos):
            p.dot(x, y, 0.95, col, WHITE, 0.15)
            if (x, y) in [series[0], series[-1]]:
                p.text(
                    x + (1.1 if x == series[0][0] else -1.2),
                    y + (-3.6 if k or x == series[0][0] else 4.1),
                    f"{v[field]:.3f}",
                    2.5,
                    col,
                    "c",
                )
        p.text(x0 + 32, 45, "每孔边界分段数", 2.75, GRAY, "c")
    p.finish()


def full_width():
    rows = read(I / "P04-八号孔沿深度.csv")
    p = Pen("G06-沿孔深度", 50)

    def X(z):
        return 13 + 144 * (z + 210) / 420

    def Y(v):
        return 41 - (v - 1.7) * 31 / 2.15

    p.lab(0.8, 3.6, "主拉峰值 / MPa", 3, DARK)
    colors = {"环浆完整": DARK, "入口空段": B, "中部空段": A, "出口空段": "#805079"}
    for x, (name, col) in zip([49, 80, 111, 142], colors.items(), strict=True):
        p.line(x - 5.7, 3.6, x - 0.7, 3.6, col, 0.65)
        p.text(x + 1, 3.6, name, 2.83, col)
    for z in [-210, -15, 180]:
        p.rect(X(z), 8.9, X(z + 30) - X(z), 32.1, WARM)
    for v in (1.8, 2.2, 2.65, 3, 3.4, 3.8):
        r = v == 2.65
        col = B if r else GRAY
        p.text(11.3, Y(v), str(v), 2.72, col, "r", bold=r)
        p.line(
            X(-210),
            Y(v),
            X(210),
            Y(v),
            B if r else HAIR,
            0.22 if r else 0.145,
            [1, 0.85] if r else None,
        )
    p.text(X(66), Y(2.65) - 2.45, "2.65 预警参照", 2.6, B, "c")
    for z in [-210, -140, -70, 0, 70, 140, 210]:
        p.line(X(z), 41, X(z), 42, GRAY, 0.15)
        p.text(
            X(z),
            45.4,
            {-210: "入口 −210", 210: "出口 210", 0: "中面 0"}.get(z, str(z)),
            2.78,
            GRAY,
            "c",
        )
    p.text(X(107), 45.4, "z / mm", 2.8, INK, "c")
    for name in ["出口空段", "中部空段", "入口空段", "环浆完整"]:
        series = [
            (float(x["z"]), float(x["peak"]))
            for x in rows
            if x["case"] == name and int(x["level"]) == q["full"]["levels"]
        ]
        col = colors[name]
        pts = [(X(x), Y(y)) for x, y in series]
        p.pathline(pts, col, 0.44, dash=[1.6, 1] if name == "环浆完整" else None)
        if name == "环浆完整":
            continue
        a, b = max(series, key=lambda t: t[1])
        p.dot(X(a), Y(b), 0.93, col, WHITE, 0.15)
        p.lab(
            X(a) + (3 if a < 0 else -3) if abs(a) > 10 else X(0),
            Y(b) - 2.55,
            f"{b:.3f}",
            2.86,
            col,
            ("l" if a < 0 else "r") if abs(a) > 10 else "c",
        )
    p.finish()


if __name__ == "__main__":
    for fn in (stressmap, narrow, loads, sensor, convergence, full_width):
        fn()
