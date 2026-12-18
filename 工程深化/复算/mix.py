"""E 方案的自密实混凝土试配起点与首件控制值。非试验数据，不可作生产配合比。"""

from grillage import LENGTH, RC

TARGET = {
    "binder": 450.0,
    "slag": 0.30,
    "wb": 0.345,
    "air": 0.055,
    "sand": 0.49,
    "admixture": 0.012,
    "solid": 0.25,
    "cement_density": 3150,
    "slag_density": 2900,
    "sand_density": 2650,
    "rock_density": 2700,
    "adm_density": 1060,
    "water_density": 1000,
    "temp": 28,
    "sf_low": 770,
    "sf_high": 820,
    "t500": 2,
    "pa": 20,
    "sr": 10,
    "fm": 8,
    "df": 80,
    "cl": 0.05,
    "alkali": 1.6,
    "sulphate": 3.0,
    "cure": 14,
    "hold": 90,
    "duration": 90,
    "cover": 40,
    "nominal": 45,
    "D": 16,
    "binder_min": 400,
    "binder_max": 450,
    "water_min": 150,
    "water_max": 160,
    "wb_max": 0.36,
    "slag_min": 0.20,
    "slag_max": 0.40,
    "paste_max": 35,
    "charge": 900,
    "rate": 22,
    "phase_sec": 30,
    "extension": 40,
    "temp_diff": 20,
    "contact_diff": 15,
    "drop": 2,
    "distance": 3,
}


def design(b):
    mix = TARGET.copy()
    binder = mix["binder"]
    slag = binder * mix["slag"]
    cement = binder - slag
    water = binder * mix["wb"]
    adm = binder * mix["admixture"]
    # 按饱和面干材料。外加剂以商品液计，自带水扣回。
    free = water - adm * (1 - mix["solid"])
    fine = mix["sand"]
    rem = (
        1
        - mix["air"]
        - cement / mix["cement_density"]
        - slag / mix["slag_density"]
        - free / mix["water_density"]
        - adm / mix["adm_density"]
    )
    aggregates = rem / (fine / mix["sand_density"] + (1 - fine) / mix["rock_density"])
    ss = aggregates * fine
    rock = aggregates - ss
    density = aggregates + free + adm + binder
    d = RC * b.h
    # 模板流体压力为静压力，下式只计侧面竖直投影，不代替模板强度、刚度与对拉验算。
    loads = RC * b.h * b.h / 2
    # 五个沿梁布料区，各区左右两线，先验证覆盖最远点至浇筑源的几何距离。
    points = [(i + 0.5) * LENGTH / 5 for i in range(5)]
    far = ((LENGTH / 10) ** 2 + (b.pc / 2) ** 2) ** 0.5
    return dict(
        **mix,
        cement=cement,
        slag_mass=slag,
        water=water,
        adm=adm,
        free=free,
        ss=ss,
        rock=rock,
        rho=density,
        air_min=5,
        air_max=6.0,
        peak=d,
        force=loads,
        points=points,
        far=far,
        paste=100 * (1 - mix["air"] - rem),
        trial_hours=b.pre[0] * LENGTH / mix["rate"],
        limit_water=mix["wb_max"] * binder - water,
        limited_by_water=mix["water_max"] - water,
        wet_delta=0.01 * ss,
        wet_wb=(water + 0.01 * ss) / binder,
    )
