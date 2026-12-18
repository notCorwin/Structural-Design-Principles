"""检查同一孔列的实测基准、通规、计量和记录来源。不代替压浆专项验收。"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from itertools import combinations
from pathlib import Path

from handover import grout_schedule
from inspection import BLANK, DATA, evidence, filehash, write


def hypot(x, y):
    return (x * x + y * y).sqrt()


def nearest_axes(a, b, thickness):
    """两个直孔段。入口为 0，出口为 1。返回最短轴距、两点深度、同深最短轴距。"""
    h = Decimal(thickness)
    if h <= 0:
        raise ValueError("腹板厚度应为正")
    x, y = (u - v for u, v in zip(a[0], b[0], strict=True))
    ux, uy = (u - v for u, v in zip(a[1], a[0], strict=True))
    vx, vy = (u - v for u, v in zip(b[1], b[0], strict=True))
    # 相对向量 (x,y,0) + t (ux,uy,h) - s (vx,vy,h)，t、s 相互独立。
    aa = ux * ux + uy * uy + h * h
    bb = vx * vx + vy * vy + h * h
    ab = ux * vx + uy * vy + h * h
    ad, bd = ux * x + uy * y, vx * x + vy * y
    zero, one = Decimal(0), Decimal(1)

    def unit(c):
        return min(one, max(zero, c))

    # 四边上的投影含端点情况。平行时最短解必接触边界。
    pts = [
        (zero, unit(bd / bb)),
        (one, unit((ab + bd) / bb)),
        (unit(-ad / aa), zero),
        (unit((ab - ad) / aa), one),
    ]
    dx, dy = ux - vx, uy - vy
    # 用叉积模的平方避免近乎平行时大数相减。
    n2 = dx * dx + dy * dy
    det = h * h * n2 + (ux * vy - uy * vx) ** 2
    if det:
        t, s = (ab * bd - bb * ad) / det, (aa * bd - ab * ad) / det
        if zero <= t <= one and zero <= s <= one:
            pts.append((t, s))
    q = unit(-(x * dx + y * dy) / n2) if n2 else zero
    same = hypot(x + q * dx, y + q * dy)

    def sq(t, s):
        return (
            (x + t * ux - s * vx) ** 2 + (y + t * uy - s * vy) ** 2 + (h * (t - s)) ** 2
        )

    d2, t, s = min((sq(t, s), t, s) for t, s in pts)
    return d2.sqrt(), h * t, h * s, same


def inspect(path):
    # 输入最多 25 个字符。放大精度，临界值按未舍入十进制数判别。
    with localcontext() as ctx:
        ctx.prec = 120
        return assess(path)


def assess(path):
    fixed, inputs = grout_schedule()
    columns = list(fixed[0]) + inputs
    basis = json.loads(
        (DATA / "工程方案.json").read_text(encoding="utf-8"), parse_float=Decimal
    )
    detail = basis["diaphragm"]
    required = 2 * basis["C50"]["D"]
    centres = defaultdict(list)
    objects = defaultdict(set)
    sizes = defaultdict(set)

    def flag(result, why):
        result.update(
            状态="需查证", 原因="、".join(filter(None, (result["原因"], why)))
        )

    def convert(r):
        return (r["梁线"], r["孔号"])

    ref = {convert(r): r for r in fixed}
    with path.open(encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, strict=True)
        if rd.fieldnames != columns:
            raise ValueError("表头或列序改变")
        rows = list(rd)
    if any(None in r or None in r.values() for r in rows):
        raise ValueError("缺列或额外列")
    if len(rows) != len(ref) or {convert(r) for r in rows} != set(ref):
        raise ValueError("缺孔、重号或错号")
    out = []
    cache = {}
    lines = defaultdict(list)
    for r in rows:
        original = ref[convert(r)]
        if any(str(original[k]) != r[k] for k in original):
            raise ValueError("基准或弦筋改变 " + str(convert(r)))
        result = {k: r[k] for k in ("梁线", "孔号", "弦筋", "测区")}
        result.update(
            最大径偏mm="",
            最小环隙mm="",
            直孔间最小净距mm="",
            邻孔号="",
            本孔入深mm="",
            邻孔入深mm="",
            同深最小净距mm="",
            同深邻孔号="",
            理论轴通规余量mm="",
            径偏余量mm="",
            净留浆L="",
            与设计毛量差L="",
            状态="待检",
            原因="",
            证据SHA256="",
        )
        out.append(result)
        lines[r["弦筋"]].append(result)
        if not any(r[k].strip() for k in inputs):
            continue

        def get(k, r=r):
            raw = r[k].strip()
            if len(raw) > 25 or not re.fullmatch(
                r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", raw, flags=re.ASCII
            ):
                raise ValueError("缺少或无效的" + k)
            return Decimal(raw)

        try:
            # 入口与出口均用同一梁列全桥基准，坐标含就位误差。
            dr = max(
                hypot(
                    get(side + "实测u") - get("理论u"),
                    get(side + "实测y") - get("理论y"),
                )
                for side in ("入口", "出口")
            )
            db = get("钢筋外径")
            bore = get("净内径")
            big = get("最大内径")
            centres[r["梁线"]].append(
                (
                    result,
                    big,
                    [
                        (get(side + "实测u"), get(side + "实测y"))
                        for side in ("入口", "出口")
                    ],
                )
            )
            sizes[r["弦筋"]].add(db)
            if r["实物号"].strip():
                objects[r["梁线"]].add(r["实物号"].strip())
            ann = (bore - db) / 2 - dr
            gauge = get("通规直径")
            gauge_margin = (bore - gauge) / 2 - dr
            inc, rec, pipe = map(get, ("入浆L", "回收L", "管留L"))
            void = inc - rec - pipe
            result.update(
                最大径偏mm=f"{dr:.5f}",
                最小环隙mm=f"{ann:.5f}",
                理论轴通规余量mm=f"{gauge_margin:.5f}",
                径偏余量mm=f"{detail['displacement'] - dr:.5f}",
                净留浆L=f"{void:.5f}",
                与设计毛量差L=f"{void - get('理论环隙L'):.5f}",
            )
            reasons = []
            if not detail["hmin"] <= bore <= big <= detail["hmax"]:
                reasons.append("内径")
            if not 32 <= db <= detail["dmax"]:
                reasons.append("钢筋外径")
            if dr > detail["displacement"] or ann < detail["minAnnulus"]:
                reasons.append("偏位或环隙")
            if not detail["proof"] <= gauge <= bore:
                reasons.append("通规")
            if gauge_margin < 0:
                reasons.append("理论轴通规余量不足，复核通规实际轨迹")
            if min(rec, pipe) < 0 or void <= 0:
                reasons.append("体积收支")
            if min(get("稳压MPa"), get("稳压秒")) <= 0:
                reasons.append("稳压")
            for k in (
                "通规结果",
                "实穿复核",
                "体积复核",
                "端部出浆",
                "入口密实",
                "中段密实",
                "出口密实",
                "刚度与粘结复核",
                "异常处置闭合",
                "复核结论",
            ):
                if r[k].strip() != "1":
                    reasons.append(k)
            for k in (
                "实物号",
                "炉批或批次",
                "设备及校准号",
                "批准工艺号",
                "起止时刻",
                "试件编号",
                "浆体批次",
            ):
                if r[k].strip() in ("", "未填", "待定", "无", "0", "待检", "待补") or r[
                    k
                ].strip().startswith(("=", "+", "-", "@")):
                    reasons.append("缺少或无效的" + k)
            why, sha = evidence(
                dict(
                    r,
                    构件号=r["实物号"],
                    批号=r["浆体批次"],
                    时间=r["测量时间"],
                    证据相对路径=r["证据"],
                ),
                path.parent,
                cache,
            )
            if why:
                reasons.append(why)
            result.update(
                状态="需查证" if reasons else "待人工复核",
                原因="、".join(reasons),
                证据SHA256=sha,
            )
        except ValueError as err:
            result.update(状态="记录不完整", 原因=str(err))
    for beam, items in centres.items():
        # 以设计腹板厚度作直孔估计。两个最近点用各自从入口量起的深度。
        nearest = {}
        equal_depth = {}
        for (v, d1, a), (w, d2, b) in combinations(items, 2):
            distance, s, t, same = nearest_axes(a, b, basis["b"])
            radii = (d1 + d2) / 2
            for obj, other, i, j in ((v, w, s, t), (w, v, t, s)):
                k = obj["孔号"]
                pair = (distance - radii, other["孔号"], i, j)
                planar = (same - radii, other["孔号"])
                if k not in nearest or pair < nearest[k]:
                    nearest[k] = pair
                if k not in equal_depth or planar < equal_depth[k]:
                    equal_depth[k] = planar
        for obj, _, _ in items:
            if obj["孔号"] in nearest:
                value, ident, i, j = nearest[obj["孔号"]]
                same, equal_id = equal_depth[obj["孔号"]]
                obj.update(
                    直孔间最小净距mm=f"{value:.5f}",
                    邻孔号=ident,
                    本孔入深mm=f"{i:.5f}",
                    邻孔入深mm=f"{j:.5f}",
                    同深最小净距mm=f"{same:.5f}",
                    同深邻孔号=equal_id,
                )
                if value < required:
                    flag(obj, "孔模成对净距")
            if len(objects[beam]) > 1 or any(
                objects[beam] & ids for key, ids in objects.items() if key != beam
            ):
                flag(obj, "梁线与实物号未一一对应")
            if len(sizes[obj["弦筋"]]) > 1:
                flag(obj, "同根钢筋需统一记录全长最大外径")
    for group in lines.values():
        valid = all(r["状态"] == "待人工复核" for r in group)
        for r in group:
            r["孔列"] = "六片记录齐备" if valid else "整列暂停"
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="?", type=Path, default=BLANK / "穿孔与压浆.csv")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    rows = inspect(a.file)
    if a.out:
        write(a.out, rows[0].keys(), rows)
    print(
        "逐孔筛查",
        dict(Counter(r["状态"] for r in rows)),
        "暂停孔列",
        sum(r["孔列"] == "整列暂停" for r in rows) // 6,
    )
    print("受检文件 SHA-256", filehash(a.file))
    print("必须按批准工艺人工复核稳压、留浆体积、试件、密实度和实穿证据。")
    return int(any(r["孔列"] == "整列暂停" for r in rows))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, csv.Error) as e:
        print("停止评估。", e, file=sys.stderr)
        sys.exit(2)
