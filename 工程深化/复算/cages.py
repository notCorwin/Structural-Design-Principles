"""C 为第 2 组焊接骨架，E 为独立工程比选内梁。解析圆弧与直线共用 (u,y,z)。
所有长度为 mm。E 的钢筋用于构造协调和理论数量，不含横隔梁、预埋件或工艺加筋。
"""

from __future__ import annotations

import itertools
import sys
from collections import Counter
from dataclasses import dataclass
from functools import cached_property
from math import acos, atan, ceil, cos, dist, pi, sin, sqrt

import numpy as np

import layout as g
from analysis import OD, ROOT, L, area

COURSE = ROOT.parent / "课设成果" / "复算与制图"


def course_modules():
    if not (COURSE / "design.py").is_file():
        raise FileNotFoundError("将课设成果和工程深化解压到同一父目录后运行。")
    if str(COURSE) not in sys.path:
        sys.path.insert(0, str(COURSE))
    import design
    import spatial

    return design, spatial


def circular(p, m, q):
    p, m, q = map(np.asarray, (p, m, q))
    a = m - p
    b = q - p
    n = np.cross(a, b)
    c = p + (np.dot(a, a) * np.cross(b, n) + np.dot(b, b) * np.cross(n, a)) / (
        2 * np.dot(n, n)
    )
    r = np.linalg.norm(c - p)
    x = (p - c) / r
    y = np.cross(n / np.linalg.norm(n), x)
    ang = np.arctan2(np.dot(q - c, y), np.dot(q - c, x))
    if ang <= 0:
        ang += 2 * pi
    if ang > pi + 1e-7:
        raise ValueError(("长弧需拆分", ang))
    return c, r, x, y, ang


class Path3:
    """一段直线只存终点，弧段依次存中间点与终点，首点单独保存。"""

    def __init__(self, start):
        self.start = tuple(map(float, start))
        self.parts = []

    @property
    def last(self):
        return self.parts[-1][-1] if self.parts else self.start

    def line(self, end):
        if dist(end, self.last) > 1e-7:
            self.parts.append((tuple(map(float, end)),))
        return self

    def arc(self, middle, end):
        self.parts.append((tuple(map(float, middle)), tuple(map(float, end))))
        return self

    def segments(self):
        start = self.start
        for item in self.parts:
            yield (start, *item)
            start = item[-1]

    @cached_property
    def prepared(self):
        return [(s, circular(*s) if len(s) == 3 else None) for s in self.segments()]

    def sample(self, step=5, eps=None):
        pts = [self.start]
        for seg, data in self.prepared:
            if data is not None:
                c, r, x, y, a = data
                delta = step * pi / 180 if eps is None else 2 * acos(1 - eps / r)
                n = max(2, ceil(a / delta - 1e-8))
                t = (a * np.arange(1, n) / n)[:, None]
                pts.extend(
                    map(tuple, (c + r * (x * np.cos(t) + y * np.sin(t))).tolist())
                )
            pts.append(seg[-1])
        return pts

    @cached_property
    def length(self):
        return sum(dist(*s) if d is None else d[1] * d[4] for s, d in self.prepared)

    def translated(self, dx=0, dy=0, dz=0):
        def tr(p):
            return (p[0] + dx, p[1] + dy, p[2] + dz)

        path = Path3(tr(self.start))
        path.parts = [tuple(map(tr, i)) for i in self.parts]
        return path


@dataclass
class Bar:
    ident: str
    mark: str
    name: str
    d: int
    od: float
    mat: str
    key: str
    path: Path3

    @property
    def length(self):
        return self.path.length

    @property
    def mass(self):
        return self.length * area(self.d) * 7.85e-6


def course():
    d, sp = course_modules()
    schedule = d.schedule()["rows"]
    bars = []
    seq = Counter()
    for i, index, od, points in sp.paths(22.5, True):
        cuts = {
            1: [1, 4, 1, 4, 1],
            2: [1, 4, 1, 4, 1],
            3: [1, 4, 1, 2, 1, 2, 1, 4, 1],
            4: [1, 2, 1, 2, 1, 2, 1, 2, 1],
            8: [1, 6, 1, 4, 1, 4, 1, 6, 1],
        }.get(4 if i in (5, 6) else i, [1])
        if sum(cuts) + 1 != len(points):
            raise ValueError((i, index))
        p = Path3(points[0])
        j = 0
        for k in cuts:
            if k == 1:
                p.line(points[j + 1])
            else:
                p.arc(points[j + k // 2], points[j + k])
            j += k
        spec = schedule[i - 1]
        if abs(p.length - spec["length"]) > 1e-5:
            raise ArithmeticError((i, index, p.length, spec["length"]))
        seq[i] += 1
        ident = f"C-N{i:02d}-{seq[i]:03d}"
        if i <= 7:
            label = "z=" + str(index * d.z)
        elif i in (8, 11, 13):
            label = f"u={index}"
        elif i in (9, 10):
            label = (
                "y="
                + str(abs(index) % 1500)
                + " z"
                + ("+" if index > 0 else "−")
                + (" 右端" if abs(index) > 1500 else " 左端" if i == 10 else "")
            )
        else:
            label = f"z={index}"
        bars.append(
            Bar(ident, "N" + str(i), spec["name"], spec["d"], od, spec["mat"], label, p)
        )
    return sorted(bars, key=lambda x: x.ident)


def hoop(u, w, top, bot, side, plate=False, step=16):
    """闭合箍。接头一角错层，以相切反弧完成回位，弯钩对角交替。"""
    r = g.HOOP_R
    tail = 60.0 if plate else 72.0
    z = w - r
    y = top + r
    orient = 1 if plate or u <= L / 2 + 200 else -1
    x = u - orient * 8 if plate else u
    dx = orient * step

    def pt(v, h, t):
        return (v, h, side * t)

    def roundpoint(v, yy, zz, theta):
        a = theta * pi / 180
        return pt(v, yy + r * sin(a), zz + r * cos(a))

    def bent(path, v, yy, zz, a, b):
        if dist(path.last, roundpoint(v, yy, zz, a)) > 1e-6:
            raise ValueError("弧不连续")
        return path.arc(roundpoint(v, yy, zz, (a + b) / 2), roundpoint(v, yy, zz, b))

    t = tail / sqrt(2)
    p = Path3(pt(x + dx, y + r / sqrt(2) + t, z + r / sqrt(2) - t))
    p.line(roundpoint(x + dx, y, z, 45))
    bent(p, x + dx, y, z, 45, -90)
    # 反向两圆弧在顶部中点精确相切。每弧转角 2 atan(step/run)。
    run = min(240.0, 2 * z)
    p.line(pt(x + dx, top, run / 2))
    angle = 2 * atan(step / run)
    rad = (run * run + step * step) / (4 * step)
    offset = orient * rad * (1 - cos(angle / 2))
    reach = run / 2 - rad * sin(angle / 2)
    p.arc(pt(x + dx - offset, top, reach), pt(x + dx / 2, top, 0))
    p.arc(pt(x + offset, top, -reach), pt(x, top, -run / 2))
    p.line(pt(x, top, -z))
    bent(p, x, y, -z, -90, -180)
    p.line(pt(x, bot - r, -w))
    bent(p, x, bot - r, -z, 180, 90)
    p.line(pt(x, bot, z))
    bent(p, x, bot - r, z, 90, 0)
    p.line(pt(x, y, w))
    bent(p, x, y, z, 0, -135)
    p.line(pt(x, y - r / sqrt(2) + t, z - r / sqrt(2) - t))
    return p


def web_stations():
    first = g.U0 + g.END_COVER_AXIS
    half = [first, *range(first + g.TOE, L // 2 + 1, g.DENSE)]
    if half[-1] != L // 2:
        raise ValueError("跨中腹板箍位置错误")
    return half + [int(L - u) for u in reversed(half[:-1])]


def slab_stations():
    group = web_stations()
    group = group.copy()
    group[0], group[-1] = g.START_U, L - g.START_U
    step = g.DENSE // 2
    mid = len(group) // 2
    left = [group[0] - step] + [u + step for u in group[1:mid:2]]
    rings = left + [group[mid] - step] + [int(L - u) for u in left[::-1]]
    # 跨中交替相位，桥面最后一对间距不大于 2 倍基本节距。
    if max(b - a for a, b in itertools.pairwise(rings)) > g.DENSE * 2:
        raise ValueError("翼缘箍间距")
    return group, rings


def ports():
    # Φ54 预留孔模板，不作钢筋计重。右端按左端镜像，三道横隔梁可由桥外同向穿筋。
    out = []
    for i, u in enumerate(g.HOLE_U):
        for y in g.HOLE_MID if i in (2, 3) else g.HOLE_Y:
            out.append(
                Bar(
                    f"D-H-{len(out) + 1:02d}",
                    "H",
                    "横隔梁穿筋预留孔",
                    g.HOLE_D,
                    g.HOLE_D,
                    "预留",
                    f"u={u} y={y}",
                    Path3((u, y, -g.B / 2)).line((u, y, g.B / 2)),
                )
            )
    return out


def engineering():
    bars = []
    seq = Counter()

    def add(i, name, d, key, p):
        seq[i] += 1
        bars.append(
            Bar(f"E-E{i:02d}-{seq[i]:03d}", f"E{i}", name, d, OD[d], "HRB400", key, p)
        )

    def long(i, name, d, lo, hi, y, z):
        add(
            i,
            name,
            d,
            f"y={y:g} z={z:g} u={lo:g}..{hi:g}",
            Path3((lo, y, z)).line((hi, y, z)),
        )

    for y in g.main_y(g.H, g.NROW):
        for z in g.ZMAIN:
            long(1, "正弯矩主筋", g.DMAIN, -g.PROLONG, L + g.PROLONG, y, z)
    for z in (-130, 130):
        r = 80
        dy = r / sqrt(2)
        p = (
            Path3((-430, 344.5, z))
            .line((-430, (g.YTOE - r), z))
            .arc((-350 - dy, (g.YTOE - r) + dy, z), (-350, g.YTOE, z))
        )
        p.line((L + 350, g.YTOE, z)).arc(
            (L + 350 + dy, (g.YTOE - r) + dy, z), (L + 430, (g.YTOE - r), z)
        ).line((L + 430, 344.5, z))
        add(2, "下角附加主筋兼端弯筋", 16, f"z={z}", p)
    for z in (-44, 44):
        long(3, "下缘抗扭筋", 16, -g.AUX_END, L + g.AUX_END, g.YTOE, z)
    for z in (-130, -44, 44, 130):
        long(4, "上缘抗扭筋", 16, -g.AUX_END, L + g.AUX_END, 324, z)
    for j, u in enumerate(web_stations()):
        add(
            5,
            "腹板闭合箍",
            g.HOOP_D,
            f"u={u}",
            hoop(u, g.HOOP_Z, g.HOOP_Y, g.H - g.END_COVER_AXIS, (-1) ** j),
        )
    for q in (-1, 1):
        ys = np.array(g.side_y())
        for y in ys:
            long(6, "腹板腰筋", 8, -360, L + 360, y, 142.5 * q)
        for y in (ys[1:10] + ys[:9])[1:-1] / 2:
            long(7, "左端表面网", 12, -360, 2650, y, 140 * q)
            long(7, "右端表面网", 12, L - 2650, L + 360, y, 140 * q)
    U, F = slab_stations()
    root = g.PC // 2 - 50
    tip = g.TRANS - g.PC // 2 - g.TIP_ALLOWANCE
    r = g.T // 2 - g.FLANGE_Y
    for j, u in enumerate(U):
        q = (-1) ** j
        p = (
            Path3((u, g.FLANGE_Y, -root * q))
            .line((u, g.FLANGE_Y, (tip - r) * q))
            .arc((u, g.T / 2, tip * q), (u, g.T - g.FLANGE_Y, (tip - r) * q))
            .line((u, g.T - g.FLANGE_Y, -root * q))
        )
        add(8, "桥面交错U筋", 16, f"u={u} 伸向z" + ("+" if q == 1 else "−"), p)
    for j, u in enumerate(F):
        add(
            9,
            "翼缘闭合箍",
            g.HOOP_D,
            f"u={u}",
            hoop(u, g.DECK_Z, g.DECK_Y, g.T - g.DECK_Y, (-1) ** j, True),
        )
    top = [-686, *range(-610, 611, 61), 686]
    for j, z in enumerate(top):
        long(
            10 if j % 2 == 0 else 11,
            "翼缘上抗扭筋" if j % 2 == 0 else "梁端负弯矩筋",
            16,
            -g.AUX_END,
            L + g.AUX_END,
            g.UPPER_Y,
            z,
        )
    for z in [-654, *range(-540, 541, 120), 654]:
        long(12, "翼缘下抗扭筋", 16, -g.AUX_END, L + g.AUX_END, g.LOWER_Y, z)
    for z in (850, 980, 1120, 1250):
        for y in (110, 170):
            long(13, "右侧整道湿接缝芯筋", 16, -g.AUX_END, L + g.AUX_END, y, z)
    return sorted(bars, key=lambda b: b.ident)
