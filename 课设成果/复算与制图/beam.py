"""第 2 组原题，20 m 预制 T 形内梁。仅需标准库。
保留题给安全等级、混凝土强度和翼缘几何。
正截面、服务性能和施工应力不计架立筋等有利作用，弯筋从下部水平切点起计。
"""

import itertools
from math import asin, ceil, degrees, isfinite, sqrt

import design as d
from design import (
    L0,
    OD,
    As,
    D,
    Es,
    H,
    L,
    Y,
    a,
    area,
    av,
    b,
    bends,
    bi,
    dt,
    dyn,
    edge0,
    factor,
    fs,
    fv,
    gs,
    h,
    layers,
    require,
    root,
    split,
    sv1,
    sv2,
)
from project import ROOT, write_data
from spatial import survey


def bisect(f, left, right):
    require(f(left) <= 1e-6 and f(right) >= -1e-6, "求解区间没有包住根")
    for _ in range(70):
        mid = (left + right) / 2
        if f(mid) < 0:
            left = mid
        else:
            right = mid
    return (left + right) / 2


def meet(cap, peak):
    return H * (1 - sqrt(1 - cap / peak)) if cap <= peak else None


def loads():
    edge, grade, gamma, name = edge0, d.info["concrete"], 1.0, d.info["grade"]
    hf = (root + edge) / 2
    # 4.3.3：全宽线性承托，计入的单侧承托长度不超过根部增厚的3倍。
    haunch = min((bi - b) / 2, 3 * (root - edge))
    bf = min(L / 3, bi, b + 2 * haunch + 12 * edge)
    A = b * h + (bi - b) * hf
    G = d.G0
    gammaL = 1.0  # 100 年设计使用年限对应的汽车、人群荷载调整系数
    m0 = 1.2 * G + 1.4 * gammaL * (d.Qi + 0.75 * d.P)
    Md = gamma * m0
    Ms = G + 0.7 * d.Q + 0.4 * d.P
    Ml = G + 0.4 * (d.Q + d.P)
    Vd0 = d.V0
    require(0 < Ml < Ms < Md, "组合顺序错误")
    return dict(
        edge=edge,
        grade=grade,
        gamma=gamma,
        gammaL=gammaL,
        name=name,
        fcu=int(grade[1:]),
        hf=hf,
        bf=bf,
        haunch=haunch,
        A=A,
        vol=A * L0 / 1e9,
        G=G,
        m0=m0,
        Md=Md,
        Ms=Ms,
        Ml=Ml,
        C2=1 + 0.5 * Ml / Ms,
        Vd0=Vd0,
        V0=gamma * Vd0,
        Vh=gamma * d.Vh,
        **d.material,
    )


def shear_at(p, u):
    return p["V0"] + (p["Vh"] - p["V0"]) * u / H


def trapezoid(p, w, x):
    """实际截面在 [0,x] 的 0、1、2 阶面积矩；翼板等效宽度以外不计。"""
    e = p["edge"]
    start = root - (root - e) * (w - b) / (bi - b)
    slope = (bi - b) / (root - e)
    out = []
    for n in range(3):
        l = min(x, start)
        r = min(x, root)
        wing = (w - b) * l ** (n + 1) / (n + 1)
        wing += slope * (
            root * (r ** (n + 1) - l ** (n + 1)) / (n + 1) - (r ** (n + 2) - l ** (n + 2)) / (n + 2)
        )
        out.append(b * x ** (n + 1) / (n + 1) + wing)
    return out


def rectangle(w, hf, x):
    return [(b * x**k + (w - b) * min(hf, x) ** k) / k for k in (1, 2, 3)]


def crack(p, k, u, ds=D, shift=0, nominal=True):
    bars = ds[:k]
    y = d.ordinates(ds)[:k]
    A = sum(2 * area(v) for v in bars)
    h0 = sum(2 * area(v) * t for v, t in zip(bars, y)) / A - shift
    ate = 2 * b * (h - h0)
    rho = A / ate
    rho0 = min(0.1, max(0.01, rho))
    de = sum(v * v for v in bars) / sum(bars)
    ms = p["Ms"] * factor(u)
    sig = ms * 1e6 / (0.87 * A * h0)
    c = d.a1 + shift - (bars[0] if nominal else OD[bars[0]]) / 2
    w = p["C2"] * sig / Es * (min(50, c) + 1.3 * de) / (0.36 + 1.7 * rho0)
    return {
        "k": k,
        "u": u,
        "As": A,
        "h0": h0,
        "de": de,
        "ms": ms,
        "ss": sig,
        "c": c,
        "ate": ate,
        "rho": rho,
        "rho0": rho0,
        "w": w,
    }


def section(p, k, ds=D):
    rows = ds[:k]
    heights = d.ordinates(ds)[:k]
    A = sum(2 * area(v) for v in rows)
    h0 = sum(2 * area(v) * y for v, y in zip(rows, heights)) / A
    bf, fcd = p["bf"], p["fcd"]
    x = fs * A / (fcd * bf)
    mu = fs * A * (h0 - x / 2) / 1e6
    tx = bisect(lambda z: trapezoid(p, bf, z)[0] - fs * A / fcd, 0, h)
    at, sy, _ = trapezoid(p, bf, tx)
    tm = fs * A * (h0 - sy / at) / 1e6
    pct = 100 * A / (b * h0)
    return {
        "k": k,
        "As": A,
        "ac": h - h0,
        "h0": h0,
        "x": x,
        "xi": x / h0,
        "topXi": x / heights[-1],
        "Mu": mu,
        "P": pct,
        "pc": min(2.5, pct),
        "full": meet(mu, p["Md"]),
        "trueX": tx,
        "trueMu": tm,
        "force": fs * A * 0.001,
    }


def flexure(p):
    h0 = h - (25 + dt + 0.07 * h)
    M = p["Md"]
    bf, fcd, hf = p["bf"], p["fcd"], p["hf"]
    limit = fcd * bf * hf * (h0 - hf / 2) / 1e6
    require(limit > M, "需求超过第一类 T 形截面试算范围")
    x = h0 - sqrt(h0 * h0 - 2 * M * 1e6 / (bf * fcd))
    req = bf * fcd * x / fs
    trial = []
    for bars in [[28] * 5, [28] * 6, [32] * 5, D]:
        q = section(p, len(bars), bars)
        w = crack(p, len(bars), H, bars)["w"]
        trial.append(
            {
                "ds": bars,
                "As": q["As"],
                "Mu": q["Mu"],
                "w": w,
                "ok": w <= 0.2 and q["Mu"] >= M and q["x"] <= hf,
            }
        )
    secs = [section(p, k) for k in range(2, 7)]
    for si, s in enumerate(secs):
        s["delta"] = s["Mu"] - (secs[si - 1]["Mu"] if si else 0)
    minp = max(0.2, 45 * p["ftd"] / fs)
    tests = []
    widths = []
    for j, s in enumerate(secs):
        u = bends[j]["T"] if j < 4 else H
        key = f"N{j + 3}" if j < 4 else "跨中"
        m = M * factor(u)
        w = crack(p, j + 2, u)
        w.update(
            name=key,
            rib=crack(p, j + 2, u, nominal=False)["w"],
            move=crack(p, j + 2, min(H, u + 20), shift=2)["w"],
            plus5=crack(p, j + 2, min(H, u + 20), shift=5)["w"],
        )
        widths.append(w)
        test = {
            "name": key,
            "u": u,
            "k": j + 2,
            "M": m,
            "Mu": s["Mu"],
            "reserve": s["Mu"] - m,
            "trueReserve": s["trueMu"] - m,
        }
        if j < 4:
            v = bends[j]
            un = s["full"]
            uf = secs[j + 1]["full"]
            half = secs[j + 1]["h0"] / 2
            prev = bends[j - 1] if j else None
            test.update(
                un=un,
                uf=uf,
                half=half,
                s1=None if uf is None else uf - v["B"],
                clear=None if uf is None else uf - u - half,
                out=None if un is None else un - v["C"],
                overlap=prev["B"] - v["U"] if prev else None,
                overlapLine=prev["Tb"] - v["Ta"] if prev else None,
                horiz=(uf or H) - (0 if j == 0 else v["anchor"]),
                la=p["la"] * v["d"],
                wa=meet(0.2, crack(p, j + 2, H)["w"]),
            )
        tests.append(test)
    return {
        "guess": h0,
        "limit": limit,
        "x": x,
        "req": req,
        "minP": minp,
        "sec": secs,
        "trial": trial,
        "tests": tests,
        "widths": widths,
        "tol": bisect(
            lambda up: (
                max(
                    crack(p, j + 2, min(H, w["u"] + 20), shift=up)["w"]
                    for j, w in enumerate(widths)
                )
                - 0.2
            ),
            0,
            30,
        ),
        "mainRatio": secs[0]["As"] / secs[-1]["As"],
        "effectiveTop": root - (root - p["edge"]) * (bf - b) / (bi - b),
    }


def projection(p, sec, s):
    """式 5.2.10，先迭代，跨越阶跃时按有效高度分段解。保留初值和回代残差。"""

    def calc(t):
        ht = sec[layers(t) - 2]["h0"]
        M, V = p["Md"] * factor(t), shear_at(p, t)
        m = M * 1000 / (V * ht)
        c = 0.6 * min(3, m) * ht
        return {"t": t, "h0": ht, "m": m, "M": M, "V": V, "C": c, "res": t - s - c}

    t = s + sec[layers(s) - 2]["h0"]
    trace = []
    for _ in range(80):
        r = calc(t)
        trace.append(r)
        if abs(r["res"]) < 1e-7:
            return trace
        t = s + r["C"]
    cuts = [s] + [v["T"] for v in bends if v["T"] > s] + [H]
    for lo, hi in itertools.pairwise(cuts):
        hi -= 1.0e-7
        if calc(lo)["res"] <= 0 <= calc(hi)["res"]:
            trace.append(calc(bisect(lambda t: calc(t)["res"], lo, hi)))
            return trace
    raise ValueError(f"投影方程在起点 {s} 无根，应检查跨越弯点的分段")


def projection_pitch(start, end):
    """取与斜截面水平投影有正长度交集的箍筋间隔，排除仅在端点相接的间隔。"""
    require(0 <= start < end <= H, "斜截面水平投影超出半跨")
    return max(v - u for u, v in itertools.pairwise(d.one_ties) if u < end and v > start)


def shear(p, flex):
    sec = flex["sec"]
    end, mid = sec[0], sec[-1]

    def vcs(height, pct, step):
        return (
            0.45e-3
            * 1.1
            * b
            * height
            * sqrt((2 + 0.6 * min(2.5, pct)) * sqrt(p["fcu"]) * av * fv / (b * step))
        )

    Vprime = shear_at(p, h / 2)
    xi = 0.90
    share = xi * Vprime
    cap = 0.51e-3 * sqrt(p["fcu"]) * b * mid["h0"]
    lim = 0.50e-3 * p["ftd"] * b * mid["h0"]

    def pos(V):
        return max(0, min(H, H * (p["V0"] - V) / (p["V0"] - p["Vh"])))

    svmax = (
        0.2e-6
        * 1.1**2
        * (2 + 0.6 * end["pc"])
        * sqrt(p["fcu"])
        * av
        * fv
        * b
        * end["h0"] ** 2
        / share**2
    )
    shares = []
    coef = 0.75e-3 * fs / sqrt(2)
    for i, v in enumerate(bends):
        s = bends[i - 1]["B"] if i else h / 2
        demand = max(0, shear_at(p, s) - share)
        shares.append(
            {
                "id": v["id"],
                "s": s,
                "Vs": demand,
                "req": demand / coef,
                "have": As[i + 2],
                "cap": As[i + 2] * coef,
            }
        )
    # 斜截面剪压端落在加密区时整段均加密。其余各段统一取大箍距，纵筋率与高度取各自下限。
    lower = []
    for pos0, step in [(0, sv1), (split, sv2)]:
        force = vcs(mid["h0"], end["pc"], step)
        lower.append(
            {
                "start": pos0,
                "sv": step,
                "rho": av / (b * step),
                "cap": force,
                "V": shear_at(p, pos0),
                "margin": force - shear_at(p, pos0),
            }
        )
    checks = []
    points = [(h / 2, "h/2"), (split, "变箍")] + [
        (v[tag], v["id"] + "·" + tag) for v in bends for tag in ("B", "T")
    ]
    changes = [
        v
        for u, v, w in zip(d.one_ties, d.one_ties[1:], d.one_ties[2:])
        if 0 < v < split and abs((v - u) - (w - v)) > 1e-8
    ]
    points.extend((x, "变箍" + str(x)) for x in changes)
    for s, title in sorted(points):
        trace = projection(p, sec, s)
        r = trace[-1]
        foot = sec[layers(s - 1e-6) - 2]
        # 课程作图按钢筋合力点和上缘连接；只统计与45°直段相交的钢筋。
        hits = []
        for v in bends:
            u = (r["t"] * foot["h0"] + r["C"] * (v["U"] - v["yt"])) / (foot["h0"] + r["C"])
            if s < u < r["t"] and v["Ta"] < u < v["Tb"]:
                # 按 5.2.9，先确定是否相交，再在剪压端对应正截面取该筋的切线角。
                # 此时 t>u>Ta，只可能在斜直段、下弧或下部水平段。
                sn = min(1 / sqrt(2), max(0.0, (v["T"] - r["t"]) / v["R"]))
                hits.append(
                    {
                        "id": v["id"],
                        "u": u,
                        "A": As[v["i"] - 1],
                        "sn": sn,
                        "angle": degrees(asin(sn)),
                    }
                )
        sbarea = sum(row["A"] for row in hits)
        vsb = 0.75e-3 * fs * sum(row["A"] * row["sn"] for row in hits)
        vc = vcs(r["h0"], foot["pc"], sv2)
        local_step = projection_pitch(s, r["t"])
        local_vc = vcs(r["h0"], foot["pc"], local_step)
        require(local_vc >= vc, "投影内实配箍距超过统一验算箍距")
        checks.append(
            dict(
                name=title,
                s=s,
                trace=trace,
                P=foot["pc"],
                hits=hits,
                area=sbarea,
                vcs=vc,
                graphic=coef * sbarea,
                vsb=vsb,
                vu=vc + vsb,
                margin=vc - r["V"],
                svLocal=local_step,
                vcsLocal=local_vc,
                marginLocal=local_vc - r["V"],
                **r,
            )
        )
    # 等效均布荷载下 M、V 来自同一自由体。分段穷举所有二次根及达到 m=3 的限幅根。
    # 每个候选必须落在产生它的钢筋区段内，并满足原式。只计混凝土与箍筋。
    paired = []
    for row in checks:
        start = row["s"]
        linear = 0.4 * H + start
        disc = linear**2 - 2.8 * start * H
        roots = [(linear + sign * sqrt(disc)) / 1.4 for sign in [-1, 1]] if disc >= 0 else []
        possible = roots + [start + 1.8 * section["h0"] for section in sec]
        cases = []
        for t in sorted(set(possible)):
            if not start < t < H:
                continue
            height = sec[layers(t) - 2]["h0"]
            moment = p["Md"] * factor(t)
            force = 2000 * p["Md"] / H * (1 - t / H)
            m = moment * 1000 / (force * height)
            residual = t - start - 0.6 * min(m, 3) * height
            if abs(residual) > 1e-6:
                continue
            spacing = sv1 if t <= split else sv2
            resistance = vcs(height, row["P"], spacing)
            cases.append(
                dict(
                    name=row["name"],
                    s=start,
                    c=t - start,
                    t=t,
                    h0=height,
                    m=m,
                    M=moment,
                    V=force,
                    res=residual,
                    sv=spacing,
                    cap=resistance,
                    margin=resistance - force,
                )
            )
        require(cases, f"同工况投影无解，起点 {start}")
        paired.extend(cases)
    return {
        "paired": paired,
        "cap": cap,
        "lim": lim,
        "ulim": pos(lim),
        "Vprime": Vprime,
        "xi": xi,
        "share": share,
        "usplit": pos(share),
        "svmax": svmax,
        "svminBound": av / (0.0014 * b),
        "allShare": svmax * xi**2,
        "shares": shares,
        "lower": lower,
        "checks": checks,
        "uniformIndex": min(range(len(checks)), key=lambda i: checks[i]["margin"]),
        "localIndex": min(range(len(checks)), key=lambda i: checks[i]["marginLocal"]),
        "strong": min(r["margin"] for r in lower),
    }


def properties(p, k, w, real=False, rev=False):
    """正截面应力与刚度；分层计入各受拉排。反弯时从梁底量，只取 N7。"""
    n = Es / p["E"]
    if rev:
        y, areas = [h - d.top], [2 * area(d.d7)]

        def moments(x):
            return rectangle(b, 0, x)
    else:
        y, areas = Y[:k], As[:k]

        def moments(x):
            return trapezoid(p, w, x) if real else rectangle(w, p["hf"], x)

    steel = sum(areas)
    h0 = sum(a * v for a, v in zip(areas, y)) / steel

    def eq(x):
        A, S, _ = moments(x)
        return x * A - S - n * steel * (h0 - x)

    x = bisect(eq, 0, min(y))
    A, S, I = moments(x)
    Ic = I - 2 * x * S + x * x * A
    Is = n * sum(a * (v - x) ** 2 for v, a in zip(y, areas))
    Icr = Ic + Is
    require(not rev or x < h - root, "负弯矩压区不能再按腹板矩形计算")
    result = {
        "k": k,
        "n": n,
        "x": x,
        "h0": h0,
        "As": steel,
        "y": y,
        "areas": areas,
        "Ic": Ic,
        "Is": Is,
        "Icr": Icr,
        "Sc": x * A - S,
        "Ss": n * steel * (h0 - x),
        "z": h0 - x / 3,
        "xa": (I - x * S) / (S - x * A),
        "Bcr": p["E"] * Icr,
    }
    if rev:
        return result
    A0, S, I = moments(h)
    A0 += (n - 1) * steel
    y0 = (S + (n - 1) * steel * h0) / A0
    I0 = I + (n - 1) * sum(a * v * v for a, v in zip(areas, y)) - A0 * y0**2
    W0 = I0 / (h - y0)
    A, S, _ = moments(y0)
    St = y0 * A - S
    gamma = 2 * St / W0
    Mcr = gamma * p["ftk"] * W0 / 1e6
    B0 = 0.95 * p["E"] * I0
    return dict(**result, y0=y0, A0=A0, I0=I0, W0=W0, S0=St, gamma=gamma, Mcr=Mcr, B0=B0)


def construction(p, flex):
    g = gs * p["A"] / 1e6
    q = g * dyn
    mn = -q * (a / 1000) ** 2 / 2
    V = q * H / 1000
    R = q * L0 / 2000

    def m(u):
        return mn + q * u * (L - u) / 2e6

    def stresses(t, M):
        r = abs(M) * 1e6 / t["Icr"]
        stress = [t["n"] * (v - t["x"]) * r for v in t["y"]]
        return dict(
            **t, M=M, sc=t["x"] * r, ss=(t["h0"] - t["x"]) * t["n"] * r, sig=stress, sb=stress[0]
        )

    rows = []
    for trial in flex["tests"]:
        k, u = trial["k"], trial["u"]
        eq = stresses(properties(p, k, p["bf"]), m(u))
        exact = stresses(properties(p, k, p["bf"], True), m(u))
        rows.append(dict(name=trial["name"], u=u, real=exact, **eq))
    neg = stresses(properties(p, 0, b, rev=True), mn)
    neg["deck"] = neg["n"] * abs(mn) * 1e6 * (h - d.ydeck - neg["x"]) / neg["Icr"]
    zmin = min([t["z"] for t in rows] + [t["real"]["z"] for t in rows] + [neg["z"]])
    tau = V * 1000 / (b * zmin)
    pts = rows + [t["real"] for t in rows] + [neg]
    # 1.2 动力系数涵盖相同支承位置的自重静置。模板吸力、架桥设备附加荷载均未加入。
    return {
        "g": g,
        "q": q,
        "R": R,
        "V": V,
        "mn": mn,
        "mp": m(H),
        "zero": H - sqrt(H**2 - a**2),
        "concrete": 0.80 * p["fck"],
        "steel": 0.75 * 400,
        "rows": rows,
        "neg": neg,
        "zmin": zmin,
        "tau": tau,
        "threshold": 0.25 * p["ftk"],
        "tie": av * 225 / (b * sv2),
        "sc": max(t["sc"] for t in pts),
        "sb": max([t["sb"] for t in pts] + [neg["deck"]]),
        "trigger": max(0, H - 0.25 * p["ftk"] * b * zmin / q),
        "pad": R * 1000 / (200 * 300),
    }


def rigidity(t, m):
    r = min(1.0, (t["Mcr"] / m) ** 2) if m > 0 else 1.0
    return 1 / (r / t["B0"] + (1 - r) / t["Bcr"])


def deflection(p):
    base = properties(p, 6, bi)
    B = rigidity(base, p["Ms"])
    coeff = 5 / 48 * 1e6 * L**2 * p["eta"] / B
    wl = coeff * p["Ms"]
    wg = coeff * p["G"]
    wq = wl - wg
    need = wl > L / 1600
    cam = wg + wq / 2 if need else 0.0
    adopt = round(cam, 1)
    # 对实际翼板分层计刚度。单位荷载法积分，用开裂转折点和下切点划分。
    cases = []
    for width in [bi, p["bf"]]:
        f = fc = 0
        ends = [0] + [v["T"] for v in bends] + [H]
        intervals = []
        for k, (lo, hi) in enumerate(itertools.pairwise(ends), 2):
            t = properties(p, k, width, True)
            onset = meet(t["Mcr"], p["Ms"])
            cuts = [lo] + ([onset] if onset and lo < onset < hi else []) + [hi]
            inc = bound = 0
            for x1, x2 in itertools.pairwise(cuts):
                # 辛普森复合积分，左半跨单位荷载弯矩 u/2，乘2后为 u。
                n = 80
                step = (x2 - x1) / n
                for j in range(n + 1):
                    u = x1 + step * j
                    M = p["Ms"] * factor(u)
                    val = (
                        (1 if j in (0, n) else 4 if j % 2 else 2)
                        * step
                        / 3
                        * M
                        * 1e6
                        * u
                        * p["eta"]
                    )
                    inc += val / rigidity(t, M)
                    bound += val / t["Bcr"]
            f += inc
            fc += bound
            intervals.append(
                {
                    "lo": lo,
                    "hi": hi,
                    "k": k,
                    "inc": inc,
                    "bound": bound,
                    "Mcr": t["Mcr"],
                    "Bcr": t["Bcr"],
                    "B0": t["B0"],
                }
            )
        ratio = 1 - p["G"] / p["Ms"]
        cases.append(
            {
                "width": width,
                "wl": f,
                "wq": f * ratio,
                "cam": f * (1 - ratio / 2),
                "full": fc * ratio,
                "parts": intervals,
            }
        )
    return dict(
        **base,
        B=B,
        r=(base["Mcr"] / p["Ms"]) ** 2,
        wl=wl,
        wg=wg,
        wq=wq,
        threshold=L / 1600,
        limit=L / 600,
        need=need,
        cam=cam,
        adopt=adopt,
        quarter=round(0.75 * adopt, 1),
        cases=cases,
        table=[{"u": H * i / 10, "v": adopt * factor(H * i / 10)} for i in range(11)],
    )


def strip_count(points, start, end):
    """任意完整米带 [t,t+1000) 内的最少根数。仅在左边界越过轴线后可能减少。"""
    from bisect import bisect_left, bisect_right

    last = end - 1000
    require(start <= last and points == sorted(set(points)), "米带宽度、钢筋重复或排序不符")
    counts = [bisect_left(points, start + 1000) - bisect_left(points, start)]
    counts += [
        bisect_right(points, x + 1000) - bisect_right(points, x)
        for x in points
        if start <= x < last
    ]
    return min(counts)


def details(p):
    zlist = d.wing_z
    width = (bi - p["bf"]) / 2
    inner = p["edge"] + (root - p["edge"]) * (bi - p["bf"]) / (bi - b)
    n = sum(zz >= p["bf"] / 2 for zz in zlist)
    zfull = [-z for z in reversed(zlist)] + zlist
    pitches = [v - u for u, v in itertools.pairwise(d.wing_x)]
    along = [v - u for u, v in itertools.pairwise(zfull)]
    cross, spacing = max(pitches), max(along)
    pair = min(abs(x - u) for x in d.wing_x for u in (d.u13, L - d.u13))
    # N3 从左支座转入翼板的上弧满足 y=u+y3。沿 z 的横筋在 u-y 平面投影为一点。
    x11 = min(x for x in d.wing_x if x > 0)
    foot = (x11 + d.ytie - d.y3) / 2
    require(0 <= foot <= bends[0]["Ta"], "N11 投影垂足超出 N3 圆弧")
    axis = sqrt((x11 - foot) ** 2 + (foot + d.y3 - d.ytie) ** 2)
    main_area = 1000 * area(12) / cross
    deck = {
        "count": strip_count(d.wing_x, -a, L + a),
        "distCount": strip_count(zfull, -bi / 2, bi / 2),
        "area": main_area,
        "rho": 100 * main_area / (1000 * (root - d.ytie)),
        "crossMin": min(pitches),
        "longMin": min(along),
        "supportMin": pair,
        "crossGap": min(pitches) - OD[12],
        "longGap": min(along) - OD[8],
        "supportGap": pair - (OD[12] + OD[22]) / 2,
        "arcFoot": foot,
        "arcGap": axis - (OD[12] + OD[22]) / 2,
        "sideMax": max(y - x for x, y in itertools.pairwise(d.side_y)),
        "denseMax": max(y - x for x, y in itertools.pairwise(sorted(d.side_y + d.extra_y))),
        # 假定 Φ6 腰筋改贴箍肢内侧，在 N4 斜直段穿过同一高度处的横向净距。
        "insideGap": d.leg - dt / 2 - OD[6] - d.z - OD[D[3]] / 2,
    }
    return {
        "deck": deck,
        "zs": zlist,
        "width": width,
        "inner": inner,
        "need": 0.004 * width * (p["edge"] + inner) / 2,
        "avail": n * area(8),
        "n": n,
        "cross": cross,
        "spacing": spacing,
        "wingArea": 1000 * area(8) / spacing,
        "kgm": d.schedule()["total"] / p["vol"],
    }


def node(p, f, s):
    # 额外校核：独立弯矩包络导出的等效简支均布荷载。与题给剪力包络取大，不把两者相加。
    # 选 300×200 全腹板支承面；近支点 750 mm 范围按一根斜压杆平衡。
    from math import atan, cos, degrees, sin

    react = max(p["V0"], p["Md"] * 2000 / H)
    margin = min(
        st["cap"] - max(st["V"], p["Md"] * 2000 / H * (1 - st["start"] / H)) for st in s["lower"]
    )
    Lb = 300.0
    hs = 150.0
    ha = 2 * f["sec"][0]["ac"]
    z = f["sec"][0]["h0"] - hs / 2
    run = h / 2
    theta = atan(z / run)
    tension = react * run / z
    strut = react / sin(theta)
    w1 = Lb * sin(theta) + ha * cos(theta)
    w2 = Lb * sin(theta) + hs * cos(theta)
    at = f["sec"][0]["As"]
    eps = tension * 1000 / (at * Es)
    # 按设计拉力求拉应变，同时以屈服应变做偏安全比较。
    emax = fs / Es

    def stress(e):
        e1 = e + (e + 0.002) * (run / z) ** 2
        return min(0.85 * 1.30, 1.30 / (0.8 + 170 * e1)) * p["fcd"]

    cct = 0.75 * 1.3 * p["fcd"]
    ccc = 0.85 * 1.3 * p["fcd"]
    interfaces = []
    for lab, limit, wt, value in [
        ("支承面", cct, Lb, react),
        ("下弦", cct, ha, tension),
        ("下斜面", cct, w1, strut),
        ("上等效面", ccc, Lb, react),
        ("上弦", ccc, hs, tension),
        ("上斜面", ccc, w2, strut),
    ]:
        interfaces.append(
            {
                "name": lab,
                "limit": limit,
                "width": wt,
                "force": value,
                "stress": value * 1000 / (b * wt),
            }
        )
    return {
        "R": react,
        "margin": margin,
        "Lb": Lb,
        "hs": hs,
        "ha": ha,
        "z": z,
        "run": run,
        "angle": degrees(theta),
        "T": tension,
        "C": strut,
        "w1": w1,
        "w2": w2,
        "eps": eps,
        "fce": stress(eps),
        "fmin": stress(emax),
        "Sc": stress(emax) * min(w1, w2) * b / 1000,
        "Rt": at * fs / 1000,
        "interfaces": interfaces,
        "pV": 100 * av / (b * max(d.sv0, sv1)),
        "pH": 100 * d.common()["denseArea"] / (b * h),
        "n3Force": s["shares"][0]["Vs"] / (0.75 * sqrt(2)),
        "n3R": s["shares"][0]["Vs"] * 1000 / (0.75 * sqrt(2) * bends[0]["R"] * D[2]),
    }


def design():
    import inclined

    p = loads()
    f = flexure(p)
    s = shear(p, f)
    j = inclined.check(p, f)
    c = construction(p, f)
    w = deflection(p)
    det = details(p)
    local = node(p, f, s)
    spatial = survey(p["edge"], 0.5)
    checks = []

    def at_least(title, value, limit, unit="mm", *, strict=False):
        checks.append(
            {
                "name": title,
                "value": value,
                "op": ">" if strict else "≥",
                "limit": limit,
                "unit": unit,
                "ok": isfinite(value) and (value > limit if strict else value >= limit - 1e-9),
            }
        )

    def at_most(title, value, limit, unit="mm"):
        checks.append(
            {
                "name": title,
                "value": value,
                "op": "≤",
                "limit": limit,
                "unit": unit,
                "ok": isfinite(value) and value <= limit + 1e-9,
            }
        )

    at_least("受力钢筋总面积", f["sec"][-1]["As"], f["req"], "mm²")
    at_most("压区高度", f["sec"][-1]["x"], p["hf"])
    at_most("相对压区高度", max(r["xi"] for r in f["sec"]), d.xi_b, "")
    at_most("最上排屈服条件", max(r["topXi"] for r in f["sec"]), d.xi_b, "")
    at_least("最小配筋百分率", min(r["P"] for r in f["sec"]), f["minP"], "%")
    at_least("跨中抗弯", f["sec"][-1]["Mu"], p["Md"], "kN·m")
    at_least("等效截面分段抗弯余量", min(r["reserve"] for r in f["tests"]), 0, "kN·m")
    at_least("实际翼板分段抗弯余量", min(r["trueReserve"] for r in f["tests"]), 0, "kN·m")
    for key, name in [
        ("clear", "切点至充分利用点扣半有效高度"),
        ("out", "梁轴交点外移"),
        ("overlap", "理论搭叠"),
        ("overlapLine", "斜直线投影搭叠"),
    ]:
        at_least(
            name, min((r[key] for r in f["tests"][:-1] if r.get(key) is not None), default=0.0), 0
        )
    at_least("锚固投影余量", min(r["horiz"] - r["la"] for r in f["tests"][:-1]), 0)
    at_least("主筋上直段余量", min(r["tail"] - max(20 * r["d"], 200) for r in bends), 0)
    at_least("中间弯内径余量", min(2 * r["R"] - 21 * r["d"] for r in bends), 0)
    at_least("支点通过根数", 2 * layers(0), max(2, ceil(2 * len(D) / 5)), "根")
    at_least("端弯钩内径余量", min(2 * r - 6 * dd for r, dd in zip([d.r1, d.r2], D[:2])), 0)
    at_least("端竖肢", d.yc - d.endtop, 10 * max(D[:2]))
    at_least("首排起计斜截面可用斜直长", j["straight3"], p["la"] * D[2])
    at_least("实际翼板弧上平衡", min(r["trueMr"] - r["m"] for r in j["samples"]), 0, "kN·m")
    at_least("斜截面抗弯下界", j["margin"], 0, "kN·m")
    at_least("弧上平衡截面", min(r["gap"] for r in j["samples"]), 0, "kN·m")
    at_most("抗剪截面尺寸", p["V0"], s["cap"], "kN")
    at_most("选用一般箍距", sv2, min(s["allShare"], 400, h / 2, s["svminBound"]))
    at_least("最小配箍率", av / (sv2 * b) * 100, 0.14, "%")
    at_least("各排弯起筋面积余量", min(q["have"] - q["req"] for q in s["shares"]), 0, "mm²")
    at_least("分区不计弯筋抗剪余量", s["strong"], 0, "kN")
    at_least("斜截面抗剪余量（统一箍距）", s["checks"][s["uniformIndex"]]["margin"], 0, "kN")
    at_most("投影方程残差", max(abs(row["res"]) for row in s["checks"]), 1e-6)
    at_least("均布同工况投影不计弯筋最小余量", min(x["margin"] for x in s["paired"]), 0, "kN")
    at_most("均布同工况投影方程残差", max(abs(x["res"]) for x in s["paired"]), 1e-6)
    at_least("加密长度", split, h)
    at_most("加密间距", sv1, 100)
    at_least("箍筋直径", dt, max(8, max(D) / 4))
    at_least("箍钩尾直长", d.hooklen, 5 * dt)
    at_least("箍钩内径余量", 2 * d.stR - dt - max(max(D), 2.5 * dt), 0, strict=True)
    at_least("焊接骨架横向净距", 2 * d.z - max(OD[x] for x in D), max(40, 1.25 * max(D)))
    at_least("最外钢筋几何保护层", spatial["minCover"], 25)
    at_least(
        "各编号保护层超公称直径",
        min(t["c"] - r["d"] for t, r in zip(spatial["covers"], d.schedule()["rows"])),
        0,
    )
    # 弦长离散时两同心圆弦的最小距离比半径差略小；解析差恰为 (35.8+28.4)/2。
    at_least("同心端弯轴线半径差", d.r1 - d.r2, (OD[D[0]] + OD[D[1]]) / 2)
    at_least(
        "其余编号配对最小净余", min(x[0] for k, x in spatial["pairs"].items() if k != "N1-N2"), 0
    )
    at_least("首排上弯与箍肢公法线净距", spatial["upper"]["gap"], 0)
    at_least("同片相邻层侧缝沿梁错开量", d.seam_layout()["gap"], 0)
    gauge = spatial["weld"]
    at_least("焊位试拼外包至非母筋净隙下界", gauge["net"], 0, strict=True)
    at_least("焊位试拼外包至混凝土表面净厚", gauge["minCover"], 25)
    at_least("不同焊位试拼外包间净距", gauge["mutual"], 0, strict=True)
    at_least("两箍钩错开净距", spatial["hookGap"], 0)
    at_least("相邻箍筋偏钩净距", spatial["pairs"]["N8-N8"][0], 0, strict=True)
    at_least("腹板纵筋总面积", 2 * len(d.side_y) * area(6), 0.001 * b * h, "mm²")
    at_most("腹板纵筋一般区面积", 2 * len(d.side_y) * area(6), 0.002 * b * h, "mm²")
    at_least("腹板端区纵向面积", d.common()["denseArea"], 0.003 * b * h, "mm²")
    at_least("翼缘单侧超宽区纵筋", det["avail"], det["need"], "mm²")
    at_least("翼板每米分布筋", det["wingArea"], 0.001 * root * 1000, "mm²")
    at_most("翼板横筋间距", det["cross"], 200)
    at_most("翼板全宽纵向分布筋间距", det["spacing"], 200)
    deck = det["deck"]
    at_most("腹板通长腰筋间距", deck["sideMax"], min(200, b))
    at_most("端部腰筋合成间距（上限核对）", deck["denseMax"], 150)
    at_least("翼板横筋公称直径", d.schedule()["rows"][10]["d"], 10)
    at_least("翼板分布筋公称直径", d.schedule()["rows"][11]["d"], 8)
    at_least("翼板横筋间净距（加严）", deck["crossGap"], 40)
    at_least("翼板横筋至支点横筋投影净距（加严）", deck["supportGap"], 40)
    at_least("翼板分布筋间净距（自定控制）", deck["longGap"], 40)
    at_least("N3 上弧至 N11 净距（加严）", deck["arcGap"], 40)
    at_least("翼根负弯矩侧构造配筋百分率", deck["rho"], f["minP"], "%")
    at_least("翼板任一米带内通长横筋", deck["count"], 1000 / det["cross"], "根")
    at_least("翼板任一米带内纵向分布筋", deck["distCount"], 1000 / det["spacing"], "根")
    probe = spatial["probe"]
    at_least("焊缝外包计入后两片间通道", probe["width"], max(40, 1.25 * max(D)))
    at_least("试插量规径向预留（自定控制）", probe["clear"], probe["allowance"])
    at_most("施工正应力", c["sc"], c["concrete"], "MPa")
    at_most("施工钢筋应力", c["sb"], c["steel"], "MPa")
    at_most("中性轴主拉应力", c["tau"], p["ftk"], "MPa")
    at_most("施工箍筋承受主拉", c["tau"], c["tie"], "MPa")
    at_most("最大裂缝", max(r["w"] for r in f["widths"]), 0.2)
    at_most("外包径裂缝", max(r["rib"] for r in f["widths"]), 0.2)
    at_most("保护层增加 5、切点后移 20 的裂缝", max(r["plus5"] for r in f["widths"]), 0.2)
    at_most("可变作用长期挠度", w["wq"], w["limit"])
    at_most("全开裂分段活载挠度", max(r["full"] for r in w["cases"]), w["limit"])
    at_least("等效均布工况全段剪力余量", local["margin"], 0, "kN")
    at_least("梁端受力模型最小夹角", local["angle"], 25, "°")
    at_least("梁端受拉弦杆", local["Rt"], local["T"], "kN")
    at_least("梁端斜压杆", local["Sc"], local["C"], "kN")
    at_least(
        "梁端界面最小余量", min(r["limit"] - r["stress"] for r in local["interfaces"]), 0, "MPa"
    )
    at_least("两向端区表面网", min(local["pV"], local["pH"]), 0.3, "%")
    import detailing

    detailing.checks(spatial, at_least, at_most)
    for check in checks:
        require(check["ok"], f"原题验算超限 {check}")
    return {
        "p": p,
        "f": f,
        "s": s,
        "j": j,
        "c": c,
        "w": w,
        "det": det,
        "node": local,
        "spatial": spatial,
        "checks": checks,
    }


def compute():
    return {"原始资料": d.source, "项目": d.info, "g": d.common(), "A": design()}


def save(folder=ROOT):
    data = compute()
    write_data(folder, data)
    q = data["A"]
    print("第 2 组原题，完成", len(q["checks"]), "项数值核对。")
    return data


if __name__ == "__main__":
    save()
