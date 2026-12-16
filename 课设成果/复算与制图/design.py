"""本题的材料表、计算系数和布置选择。原始尺寸、荷载和分组只从任务书读取。
保留课设已选的钢筋品种、弯起排数和放样偏好，尺寸、根数、控制截面和验算由程序求出。
"""
from math import ceil, floor, isclose, pi, sqrt
from types import SimpleNamespace

# 本题采用的材料取值，单位 MPa。C40 只用于原有的补充对照。
CONCRETE = {
    "C35": dict(fck=23.4, ftk=2.20, fcd=16.1, ftd=1.52, Ec=31500., eta=1.60),
    "C40": dict(ftk=2.40, fcd=18.4, Ec=32500., eta=1.45),
}
STEEL = {"HRB400": (200000., 330., .53), "HPB300": (210000., 250.)}
OUTER = {6: 7.0, 8: 9.2, 10: 11.5, 25: 28.4, 28: 31.6, 32: 35.8}
IMPORTANCE = {"二级": 1., "一级": 1.1}

# 沿用本题的计算口径。百分数名称以 pct 结尾，其他配筋率用小数。
rule = SimpleNamespace(
    gammaG=1.2, gammaQ=1.4, gammaL=1.0, psi=.75, frequent=.7, quasi=.4,
    cover_min=25., density=7850., gs=26., dyn=1.2, flange_factor=12, trial_ratio=.07,
    clear_min=40., clear_factor=1.25, min_factor=45, min_pct=.20, pct_cap=2.5,
    side_min=.001, side_max=.002, wing_min=.004, side_pitch=200, end_min=100, end_max=150,
    through_fraction=.2, inner_factor=5, bend_factor=10.5, top_leg=10, low_leg=20,
    weld_factor=5, weld_short_factor=2.5,
    shear_share=.98, shear_share_min=.60, shear_size=.51, shear_limit=.50, shear_conc=.45, shear_bar=.75,
    alpha1=1., alpha3=1.1, shear_slope=.6, sv_factor=.45**2, sv_min=.0014,
    sv_abs_max=400, sv_dmin=8, proj_factor=.6, m_cap=3.,
    conc_stress=.80, steel_stress=.75, tau_trigger=.25,
    crack_max=.20, rho_lo=.01, rho_hi=.10, crack_lever=.87, crack_de=1.3,
    crack_const=.36, crack_slope=1.7, long_ratio=.5, stiffness=.95,
    deflection_divisor=600, camber_divisor=1600, camber_live=.5,
    min_grade="C40", edge_min=100, edge_joint=140, ordinary_span=16, grade_span=20,
)
# 这里均为设计选择，不填入由它们推导出的长度、配筋面积、箍筋道数及质量。
layout = SimpleNamespace(
    lift=180., d7=6, z7=26.5, upper7=120., lower7=200., allowance=1., first=30., top=67.6, support_layers=2, columns=2,
    main_diameters=(25, 28, 32), layer_choices=(4, 5, 6),
    d9=25, dt=8, dw=6, dh=10, d12=10, d13=8, wing_pitch=200, long_pitch=150,
    hook_radius_factor=2.5, hook_tail_factor=7, corner_offset=12., end_extension=500.,
    general_pitches=(150, 125, 100, 75), dense_pitches=(100, 75, 50),
    # 原稿弯点仅作可行域内的放样偏好。任一项改为 None，自动按可行区间中点放样。
    lower_targets=(1740, 2760, 3800, 5550), aux_upper=3300, setout_step=10,
    xscale=25, mscale=20,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def area(diameter):
    return pi * diameter**2 / 4


def clamp_rho(rho):
    return min(rule.rho_hi, max(rule.rho_lo, rho))


def crack_width(c2, stress, modulus, cover, dia, rho):
    return c2 * stress / modulus * (cover + rule.crack_de * dia) / (
        rule.crack_const + rule.crack_slope * clamp_rho(rho))


def screen(*, h, b, bf, hef, fcd, fs, Es, xi_b, Md, Ms, C2, cover):
    """先按实际外径、根数和截面试配，按面积由小到大挑选，后续仍须逐段复核。"""
    rows = []
    for dia in layout.main_diameters:
        od = OUTER[dia]
        cy = ceil(cover + layout.dt + od / 2)
        gap = b - 2 * (cover + layout.dw + layout.dt) - 2 * od
        minimum = max(rule.clear_min, rule.clear_factor * dia)
        for k in layout.layer_choices:
            h0 = h - cy - (k - 1) * od / 2
            count = k * layout.columns
            As = count * area(dia)
            x = fs * As / (fcd * bf)
            if x > min(hef, xi_b * h0):
                continue  # 已不属于这里使用的第一类截面计算模型
            mu = As * fs * (h0 - x / 2) * 1e-6
            rho = As / (2 * (h - h0) * b)
            stress = Ms * 1e6 / (rule.crack_lever * h0 * As)
            w = crack_width(C2, stress, Es, cy - od / 2, dia, rho)
            nominal = crack_width(C2, stress, Es, cy - dia / 2, dia, rho)
            rows.append(dict(d=dia, od=od, k=k, bars=count, a=cy, As=As, h0=h0, x=x,
                             Mu=mu, w=w, nom=nominal, gap=gap, gap_min=minimum,
                             ok=mu >= Md and max(w, nominal) <= rule.crack_max and gap >= minimum))
    rows.sort(key=lambda r: r['As'])
    # 正式图的 N3～N6 分别对应一排弯起主筋。只在这一骨架的可行方案中择优。
    layers = layout.support_layers + len(layout.lower_targets)
    best = next((r for r in rows if r['ok'] and r['k'] == layers), None)
    require(best is not None, "没有兼顾抗弯、裂缝、净距和现有弯起排数的纵筋方案，请复核题设和布置")
    comparison = next((r for r in rows if r['Mu'] >= Md and r['w'] > rule.crack_max), None)
    return rows, best, comparison


def mesh(L0, bi, b, h, cover):
    """翼板横筋等距居中。腹板端段在两处最大间隔中增配短筋。"""
    pitch = layout.wing_pitch
    count = floor((L0 - 2 * (cover + OUTER[layout.d12]/2)) / pitch) + 1
    start = (L0 - (count - 1) * pitch) / 2
    lateral = floor((bi/2 - cover - OUTER[layout.d13]/2 - b/2) / layout.long_pitch) + 1
    require(count > 1 and lateral > 0, "翼板宽度或长度不足以布筋")
    stations = [start + j*pitch for j in range(count)]
    zs = [b/2 + j*layout.long_pitch for j in range(lateral)]
    # N11 上下各留一个最大节距，外侧首末两格由 N14 对分，内部按加密段上限均分。
    step = min(b, rule.side_pitch)
    centre = h - 4*step
    spaces = ceil(centre/rule.end_max)
    require(spaces > 0, "梁高不足以按现有腹板分区排筋")
    ys = [step] + [round(2*step + j*centre/spaces, 1) for j in range(spaces+1)] + [h-step]
    extra = [(ys[0]+ys[1])/2, (ys[-2]+ys[-1])/2]
    return start, stations, zs, ys, extra


def cage(b, od, cover):
    """由外向内推算两列中心线；斜筋与架立筋、主筋按外径相切定位。"""
    radius = layout.hook_radius_factor * layout.dt
    side = b/2 - cover - layout.dw/2
    z = side - layout.dw/2 - layout.dt/2 - radius
    aux = ceil((rule.clear_min + OUTER[layout.dh])/2)
    def vertical(outside):
        distance = (outside + OUTER[layout.dh])/2
        require(0 < z-aux < distance, "专设斜筋与主筋或架立筋无法按外径相切")
        return sqrt(distance**2 - (z-aux)**2)
    # 上端按 0.1 mm 就近放样，下端向上取整到 0.1 mm，避免挤入下层骨架。
    aux_top = round(layout.top + vertical(OUTER[layout.d9]), 1)
    aux_rise = ceil(10*vertical(od))/10
    wing_top = ceil(cover + OUTER[layout.d12]/2)
    wing_long = ceil(10*(wing_top + (OUTER[layout.d12]+OUTER[layout.d13])/2))/10
    return radius, side, z, aux, aux_top, aux_rise, wing_top, wing_long


def stirrup_plan(*, start, half, h, max_pitch, shear, resistance):
    """枚举两区箍距，先保证加密范围、两区下界和整跨对称，再选道数最少的布置。"""
    plans = []
    for normal in layout.general_pitches:
        if normal > max_pitch:
            continue
        for dense in layout.dense_pitches:
            if dense >= normal or resistance(dense) <= shear(0):
                continue
            for n1 in range(ceil((h-start)/dense), ceil((half-start)/dense)):
                split = start + n1*dense
                n2 = round((half-split)/normal)
                if n2 < 1 or not isclose(split+n2*normal, half, abs_tol=1e-8):
                    continue
                if resistance(normal) > shear(split):
                    plans.append((n1+n2, split, dense, normal, n1, n2))
                    break
    require(plans, "无法在首箍与跨中之间按整间距排布且满足抗剪下界，请复核箍距、梁长或荷载")
    _, split, dense, normal, n1, n2 = min(plans)
    return dense, normal, split, n1, n2
