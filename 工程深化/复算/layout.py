"""E 方案内梁的共同定位与试算输入，单位 mm、MPa。"""

from dataclasses import dataclass

from grillage import END, LENGTH, SPAN, STEP, Bridge

L = round(SPAN * 1000)
H = round(Bridge().h * 1000)
B = round(Bridge().b * 1000)
T = round(Bridge().t * 1000)
PC = round(Bridge().pc * 1000)
A = round(END * 1000)
TRANS = round(STEP * 1000)
FULL = round(LENGTH * 1000)
U0 = -A
U1 = L + A
DMAIN = 32
NROW = 5
ZMAIN = (-120, -40, 40, 120)
YBASE = 145
PITCH = 80
# 在下三层上方加宽一格，供腹板周边的专用纵向抗扭钢筋穿过。
SUPP = 24
YTOE = 1826


def main_y(h, count):
    return tuple(h - YBASE - i * PITCH - (SUPP if i >= 3 else 0) for i in range(count))


def side_y():
    yy = main_y(H, NROW)
    return (*range(420, 1321, 100), (yy[2] + yy[3]) / 2)


PROLONG = 365
HOOP_D = 12
HOOP_R = 37.5
HOOP_Z = 156
HOOP_Y = 300
END_COVER_AXIS = 52
DENSE = 98
TOE = 128
DECK_Z = 718
DECK_Y = 86
FLANGE_Y = 55
UPPER_Y = 105
LOWER_Y = 175
START_U = -448
TIP_ALLOWANCE = 48
HOLE_D = 54
# 同一上下弦内统一孔距，给孔径、孔心两侧同时偏差留量。
PORT_STEP = 96
HOLE_MID = tuple(base + PORT_STEP * i for base in (380, 1168) for i in range(3))
HOLE_Y = (*HOLE_MID[:2], *HOLE_MID[-2:])
HMAX = 55
RIB = round(1000 * Bridge().rib_end)
HOLE_U = (
    RIB - DENSE // 2,
    RIB + DENSE // 2,
    L // 2 + 8 - DENSE // 2,
    L // 2 + 8 + DENSE // 2,
    L - RIB - DENSE // 2,
    L - RIB + DENSE // 2,
)
HOPEN = 53
PASS = 46
AXIS_ERROR = 2
BAR_MAX = 36
AUX_END = 503


@dataclass(frozen=True)
class Pad:
    long: float = 350.0
    wide: float = 370.0
    reduce: float = 10.0
    te: float = 68.0
    shear: float = 1.0
    eb: float = 2000.0
    e: float = 200.0
    trial: tuple = (125.0, 200.0, 238.0)

    @property
    def ae(self):
        return (self.long - self.reduce) * (self.wide - self.reduce)

    def stiffness(self, ec):
        return self.ae / (self.te * (1 / ec + 1 / self.eb))


PAD = Pad()
