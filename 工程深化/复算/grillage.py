"""纵横梁格，桥面向下为正，节点自由度 w, ∂w/∂x, ∂w/∂z。单位 kN, m, s。
独立工程比选 E，未读取课程主梁的作用效应。仅用于上部结构线弹性概念设计。
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from functools import cached_property

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu

SPAN = 18.84
END = 0.56
LENGTH = SPAN + 2 * END
STEP = 2.10
Z = np.arange(-2.5, 3.0) * STEP
WIDTH = STEP * len(Z)
WALK = 1.5
CROWD = 3 * 1.15
HARDWARE = 2.0  # 每道、每侧预留端板和防护件自重 kN
BARRIER = 12.0  # 每侧附属构造合计，kN/m
E = 0.95 * 34.5e6
G = 0.4 * E
RC = 27.0
PAVE = 0.10 * 24
QK = 10.5
PK = 2 * (SPAN + 130)
GR = 1.1
AT = (0, 1 / 8, 1 / 4, 3 / 8, 1 / 2)


def rectangle_j(a, b):
    """Saint-Venant 矩形抗扭常数，奇数级数。"""
    a, b = max(a, b), min(a, b)
    corr = sum(math.tanh(n * math.pi * a / (2 * b)) / n**5 for n in range(1, 80, 2))
    return a * b**3 / 3 * (1 - 192 / math.pi**5 * b / a * corr)


def section(h, b, t, width):
    a = b * (h - t) + width * t
    y = (b * (h * h - t * t) + width * t * t) / (2 * a)
    i = (b * (h**3 - t**3) + width * t**3) / 3 - a * y * y
    return a, y, i


@dataclass(frozen=True)
class Bridge:
    h: float = 1.90
    b: float = 0.42
    t: float = 0.28
    pc: float = 1.54
    rib_end: float = -0.176  # 端横隔梁中心距支点，向跨内为正
    rib_shift: float = 0.0  # 仅用于检验中横隔梁实际偏位
    diaph_b: float = 0.32
    diaph_h: float = 1.25  # 板底以下的高度

    @property
    def gap(self):
        return STEP - self.pc

    @property
    def pre(self):
        return section(self.h, self.b, self.t, self.pc)

    @property
    def full(self):
        return section(self.h, self.b, self.t, STEP)

    @property
    def point(self):
        return self.diaph_b * self.diaph_h * (STEP - self.b) * RC

    @property
    def g1(self):
        return self.full[0] * RC

    @property
    def weight(self):
        return (
            self.g1
            + STEP * PAVE
            + 2 * BARRIER / 6
            + 3 * (self.point * 5 + 2 * HARDWARE) / (6 * LENGTH)
        )

    @property
    def frequency(self):
        return (
            math.pi / (2 * SPAN**2) * math.sqrt(E * self.full[2] * 9.81 / self.weight)
        )

    @property
    def raw_impact(self):
        f = self.frequency
        return 0.05 if f < 1.5 else (0.45 if f > 14 else 0.1767 * math.log(f) - 0.0157)

    @property
    def impact(self):
        return math.ceil(self.raw_impact * 100) / 100

    def steel_stages(self, x, minus=False):
        """内梁共同受力前的弯、剪。同一排横隔梁分摊的重量为 point。
        支座和横隔梁允许不重合。剪力在集中力左、右侧取不同的极限值。
        """
        r = self.g1 * LENGTH / 2 + 1.5 * self.point - self.point * self.rib_shift / SPAN
        m = -self.g1 * (x + END) ** 2 / 2
        v = -self.g1 * (x + END)
        for xx, load in (
            (0, r),
            (SPAN, r + 2 * self.point * self.rib_shift / SPAN),
            (self.rib_end, -self.point),
            (SPAN / 2 + self.rib_shift, -self.point),
            (SPAN - self.rib_end, -self.point),
        ):
            m += load * max(x - xx, 0.0)
            if x > xx + 1e-8 or (abs(x - xx) < 1e-8 and not minus):
                v += load
        return m, v, r


def element(dx, ei, gj):
    d = dx
    mat = np.zeros((6, 6))
    idx = [0, 1, 3, 4]
    mat[np.ix_(idx, idx)] = (
        ei
        / d**3
        * np.array(
            [
                [12, 6 * d, -12, 6 * d],
                [6 * d, 4 * d * d, -6 * d, 2 * d * d],
                [-12, -6 * d, 12, -6 * d],
                [6 * d, 2 * d * d, -6 * d, 4 * d * d],
            ]
        )
    )
    mat[np.ix_([2, 5], [2, 5])] = gj / d * np.array([[1, -1], [-1, 1]])
    return mat


def dofs(i, j):
    k = 3 * (i * 6 + j)
    return np.array([k, k + 1, k + 2])


def line(z, cubic=True):
    """横向单位竖力 → 同一断面 6 组三自由度结点荷载。悬臂作力矩等效。"""
    p = np.zeros((6, 3))
    if z <= Z[0] or z >= Z[-1]:
        j = 0 if z <= Z[0] else 5
        p[j, [0, 2]] = [1, z - Z[j]]
    else:
        j = int(np.searchsorted(Z, z)) - 1
        s = (z - Z[j]) / STEP
        if cubic:
            p[j, [0, 2]] = [1 - 3 * s * s + 2 * s**3, STEP * s * (1 - s) ** 2]
            p[j + 1, [0, 2]] = [3 * s * s - 2 * s**3, STEP * s * s * (s - 1)]
        else:
            p[j, 0] = 1 - s
            p[j + 1, 0] = s
    return p.ravel()


def patch(lo, hi):
    """对每个横向单元分段作两点高斯积分，三次形函数精确。"""
    xs = [lo, *[z for z in Z if lo < z < hi], hi]
    v = np.zeros(18)
    for a, b in itertools.pairwise(xs):
        for sign in (-1, 1):
            v += line((a + b) / 2 + sign * (b - a) / (2 * math.sqrt(3))) * (b - a) / 2
    return v


WALKS = np.stack((patch(-6.2, -4.7), patch(4.7, 6.2))) * CROWD
SURFACE = patch(-WIDTH / 2, WIDTH / 2) * PAVE
# 两侧附属设施每侧 12 kN/m，护栏 8、步道构造 3、外栏 1。
FITTINGS = sum(
    8 * line(s * 4.475) + 3 * line(s * 5.45) + line(s * 6.25) for s in [-1, 1]
)
DEAD = SURFACE + FITTINGS


def tracks(cubic=True, grid=0.05):
    """车道中心离行车道边 1.40 m，车道间距至少 3.10 m。"""
    z = np.linspace(-2.85, 2.85, round(5.7 / grid) + 1)
    p = np.stack([0.5 * (line(t - 0.9, cubic) + line(t + 0.9, cubic)) for t in z])
    la, lb = np.where(z[np.newaxis, :] - z[:, np.newaxis] >= 3.1 - 1e-8)
    return z, p, la, lb


@dataclass(frozen=True)
class Mesh:
    bridge: Bridge
    n: int = 80
    cross: float = 1.0
    twist: float = 1.0
    beam: float = 1.0
    cubic: bool = True
    grid: float = 0.05
    spring: float = 0.0  # 0 表示竖向刚性约束，正数为每座竖向刚度 kN/m

    @property
    def dx(self):
        return SPAN / self.n

    @cached_property
    def extension(self):
        r = self.bridge.rib_end
        if not -END < r <= 0:
            raise ValueError("端隔梁应位于梁端与支点之间")

        def seq(a, b):
            return np.linspace(a, b, math.ceil((b - a) / self.dx) + 1)[:-1]

        return np.r_[seq(-END, r), seq(r, 0.0)]

    @property
    def ne(self):
        return len(self.extension)

    @cached_property
    def ribs(self):
        i = int(np.argmin(abs(self.x - self.bridge.rib_end))) - self.ne
        return (i, self.n // 2, self.n - i)

    @cached_property
    def x(self):
        xs = np.linspace(0, SPAN, self.n + 1)
        xs[self.n // 2] += self.bridge.rib_shift
        if any(np.diff(xs) <= 0):
            raise ValueError("横隔偏置超过网格宽度")
        return np.r_[self.extension, xs, SPAN - self.extension[::-1]]

    @cached_property
    def w(self):
        d = np.diff(self.x)
        a = (np.r_[0, d] + np.r_[d, 0]) / 2
        return a

    @cached_property
    def lanes(self):
        return tracks(self.cubic, self.grid)

    @cached_property
    def system(self):
        if self.n % 8:
            raise ValueError("n 必须是 8 的倍数")
        # 板的等效扭转刚度两个方向各取一半，避免重复计入。
        b = self.bridge
        jl = rectangle_j(b.h - b.t, b.b) + STEP * b.t**3 / 6
        m = [
            element(d, E * b.full[2] * self.beam, G * jl * self.twist)
            for d in np.diff(self.x)
        ]
        rows, cols, data = [], [], []

        def add(idx, k):
            rows.append(np.repeat(idx, 6))
            cols.append(np.tile(idx, 6))
            data.append(k.ravel())

        for i, w in enumerate(self.w):
            rib = i - self.ne in self.ribs
            # 横隔板按板底以下矩形单独计弯曲、扭转，忽略偏心附加刚度。
            it = w * b.t**3 / 12 + (b.diaph_b * b.diaph_h**3 / 12 if rib else 0)
            jt = w * b.t**3 / 6 + (rectangle_j(b.diaph_b, b.diaph_h) if rib else 0)
            t = element(STEP, E * it * self.cross, G * jt * self.twist * self.cross)
            for j in range(6):
                if i < len(m):
                    add(np.r_[dofs(i, j), dofs(i + 1, j)], m[i])
                if j < 5:
                    add(np.r_[dofs(i, j), dofs(i, j + 1)][[0, 2, 1, 3, 5, 4]], t)
        size = 18 * len(self.x)
        K = coo_matrix(
            (np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))),
            shape=(size, size),
        ).tocsc()
        fixed = (
            18 * self.ne
            + np.r_[np.arange(0, 18, 3), np.arange(18 * self.n, 18 * self.n + 18, 3)]
        )
        if self.spring < 0:
            raise ValueError("支座刚度不可为负")
        if self.spring > 0:
            extra = np.zeros(size)
            extra[fixed] = self.spring
            K = (K + diags(extra)).tocsc()
            fixed = np.array([], dtype=int)
        free = np.setdiff1d(np.arange(size), fixed)
        lu = splu(K[free, :][:, free])
        return K, m, fixed, free, lu

    def influence(self, items):
        """单位荷载影响线的伴随解。V/T 为切口内力，R 为支座合反力。"""
        K, m, fixed, free, lu = self.system
        obs = np.zeros((K.shape[0], len(items)))
        for c, (mode, i, j) in enumerate(items):
            i += self.ne
            if mode == "R":
                k = dofs(i, j)[0]
                if i not in (self.ne, self.ne + self.n):
                    raise ValueError("非支座节点")
                if self.spring:
                    obs[k, c] = self.spring
                else:
                    obs[:, c] = -K.getrow(k).toarray().ravel()
                    obs[fixed, c] = 0
                    obs[k, c] = 1
            elif mode == "w":
                obs[dofs(i, j)[0], c] = 1
            else:
                idk = {"M": 1, "V": 0, "T": 2}[mode[0]]
                if mode.endswith("-"):
                    idx = np.r_[dofs(i - 1, j), dofs(i, j)]
                    row = m[i - 1][3 + idk]
                else:
                    idx = np.r_[dofs(i, j), dofs(i + 1, j)]
                    row = -m[i][idk]
                obs[idx, c] = -row if idk == 1 else row
                obs[fixed, c] = 0
        obs[free] = lu.solve(obs[free], trans="T")
        return obs.T.reshape(len(items), len(self.x), 18)

    def check(self):
        n = self.n
        a = self.influence(
            [
                (mo, i, j)
                for mo, i in (("R", 0), ("R", n), ("M", n // 2), ("V", n // 4))
                for j in range(6)
            ]
        )
        p = np.stack([line(z) for z in (-6.2, -3.75, -1.3, 0, 1.83, 3.75, 6.2)])
        v = a.reshape(4, 6, len(self.x), 18).sum(axis=1) @ p.T
        x = self.x[:, None]
        cut = SPAN / 2 + self.bridge.rib_shift
        expected = (
            1 - x / SPAN,
            x / SPAN,
            np.minimum(x, cut) - x * cut / SPAN,
            1 - x / SPAN - (x <= SPAN / 4 + 1e-8),
        )
        err = {
            k: float(np.max(abs(v[i] - q)))
            for i, (k, q) in enumerate(zip(("Rl", "Rr", "M", "V"), expected))
        }
        err["sym"] = float(
            np.max(
                abs(
                    a[1, :, :] @ p.T
                    - a[4, :, :]
                    @ np.stack(
                        [line(-z) for z in (-6.2, -3.75, -1.3, 0, 1.83, 3.75, 6.2)]
                    ).T
                )
            )
        )
        return {"err_" + key: val for key, val in err.items()}

    def road(self, g, mode):
        z, p, la, lb = self.lanes
        v = np.maximum(g @ p.T, 0.0)
        # 每条车道分别布置同号 q 和单峰 P，纵向允许各自错开。
        fac = 1.2 if mode[0] in "VR" else 1.0
        udl = QK * (self.w @ v)
        point = PK * fac * v.max(axis=0)
        e = udl + point
        one = int(e.argmax())
        pair = int((e[la] + e[lb]).argmax())
        ids = [la[pair], lb[pair]]
        oneval = 1.2 * e[one]
        twoval = e[ids].sum()
        if oneval > twoval:
            ids = [one]
        facz = 1.2 if len(ids) == 1 else 1
        return {
            "car": max(oneval, twoval),
            "one": oneval,
            "two": twoval,
            "z": [round(z[i], 4) for i in ids],
            "xp": [self.x[v[:, i].argmax()] for i in ids],
            "udl": facz * udl[ids].sum(),
            "point": facz * point[ids].sum(),
        }

    def effects(self, items):
        b = self.bridge
        for (mode, i, j), g in zip(items, self.influence(items)):
            x = self.x[i + self.ne]
            stage = b.steel_stages(x, mode.endswith("-"))
            first = {"M": stage[0], "V": stage[1], "R": stage[2], "T": 0.0}[mode[0]]
            if mode[0] == "R" and j in (0, 5):
                first += 1.5 * HARDWARE - 0.75 * b.point
            second = self.w @ (g @ DEAD)
            for sign in (1.0, -1.0):
                r = self.road(g * sign, mode)
                walk = self.w @ np.maximum(g @ WALKS.T * sign, 0).sum(axis=1)
                dead = sign * (first + second)
                car = r["car"]
                qi = car * (1 + b.impact)
                # 一期与二期重力效应异号时分开取不利的分项系数。
                factored = sum(max(v, 1.2 * v) for v in (sign * first, sign * second))
                yield dict(
                    mode=mode,
                    i=i,
                    x=x,
                    j=j + 1,
                    sign=int(sign),
                    g1=sign * first,
                    g2=sign * second,
                    dead=dead,
                    **r,
                    walk=walk,
                    qi=qi,
                    uls=GR * (factored + 1.4 * (qi + walk) - 0.35 * min(qi, walk)),
                    ms=dead + 0.7 * car + 0.4 * walk,
                    ml=dead + 0.4 * (car + walk),
                )

    def study(self, allcuts=False):
        n = self.n
        items = []
        # 直桥、对称恒载，利用横向对称只求 2、3 号梁，纵向取半跨两侧。
        stations = (
            range(-self.ne, n // 2 + 1)
            if allcuts
            else sorted({self.ribs[0], *[round(r * n) for r in AT]})
        )
        for j in (1, 2):
            items.append(("R", 0, j))
            for i in stations:
                items.extend((mo, i, j) for mo in ("M", "V", "T"))
                if i > -self.ne:
                    items.extend((mo, i, j) for mo in ("M-", "V-", "T-"))
        out = []
        for k in range(0, len(items), 32):
            out.extend(self.effects(items[k : k + 32]))
        return out


def pick(effects, mode, key="uls", sign=None):
    return max(
        (
            r
            for r in effects
            if r["mode"][0] == mode and (sign is None or r["sign"] == sign)
        ),
        key=lambda r: r[key],
    )
