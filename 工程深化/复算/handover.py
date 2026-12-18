"""由模型生成竣工测点索引、逐孔过程记录、询价与 A1–A3 台账。仅使用标准库。
无实测、报价或环境产品声明时不输出捏造的总价或碳排放值。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path

from inspection import BLANK, COURSE, DATA, DOCS, blank, evidence, fmt, read, write

FIN = [
    "实物号",
    "炉批或批次",
    "测量时间",
    "设备及校准号",
    "记录人",
    "复核人",
    "证据",
    "备注",
]
COST = ["项号", "范围", "材料", "计量单位", "模型量", "边界", "声明单位"]
PRICE = [
    "供方及工厂",
    "声明号",
    "PCR与版本",
    "签发日",
    "到期日",
    "A1-A3因子",
    "含税到场单价元",
    "下单数量",
    "证据相对路径",
    "记录人",
    "复核人",
    "时间",
]


def reference():
    c = json.loads(COURSE.read_text(encoding="utf-8"))
    d = json.loads((DATA / "工程方案.json").read_text(encoding="utf-8"))
    return c, d


def stock():
    c, d = reference()

    def steel(key, mark):
        return (
            sum(
                float(x["mass_kg"])
                for x in read(DOCS / f"{key}-逐根钢筋.csv")
                if mark(x)
            )
            / 1000
        )

    res = []

    def append(key, scope, tag, unit, value, decl):
        res.append(
            dict(
                zip(
                    COST,
                    [key, scope, tag, unit, f"{value:.6f}", "A1-A3", decl],
                    strict=True,
                )
            )
        )

    def concret(key, scope, value, grade):
        append(key, scope, grade + " 拌合物投影毛量", "m³", value, "kgCO2e/m³")

    def rod(key, scope, value, grade="HRB400"):
        append(key, scope, grade + " 钢筋理论质量", "t", value, "kgCO2e/t")

    concret("C01", "课程内梁", c["A"]["p"]["vol"], "C35")
    for i, g in enumerate(("HRB400", "HPB300"), 2):
        rod("C0" + str(i), "课程内梁", steel("C", lambda v, g=g: v["grade"] == g), g)
    concret("E01", "工程内梁预制", d["bill"]["vpc"], "C50")
    concret("E02", "右侧完整湿接缝", d["bill"]["wet"], "C50")
    rod("E03", "工程内梁预制", steel("E", lambda r: r["mark"] != "E13"))
    rod("E04", "右侧完整湿接缝", steel("E", lambda r: r["mark"] == "E13"))
    concret("D01", "全幅三道横隔净格", d["bill"]["vd"] * 5, "C50")
    rod("D02", "全幅三道横隔钢筋", steel("D", lambda r: True))
    append(
        "D03",
        "全幅三道横隔端板",
        "试算钢板净质量",
        "t",
        d["cross"]["plate_total"] / 1000,
        "kgCO2e/t",
    )
    return res


def make(name, rows, empty):
    blank(BLANK / name, list(rows[0]) + empty, rows)


def grout_schedule():
    _, d = reference()
    holes = read(DATA / "E19-穿筋孔表.csv")
    return (
        [
            {
                "梁线": f"G{i}",
                "孔号": h["id"],
                "弦筋": f"D-D01-{int(h['id'][-2:]):03d}",
                "理论u": h["u"],
                "理论y": h["y"],
                "理论孔径": h["dia"],
                "测区": ("下缘重点" if h["id"] in ("D-H-08", "D-H-24") else "常规"),
                "理论环隙L": f"{d['diaphragm']['grout'] / len(holes):.4f}",
            }
            for i in range(1, 7)
            for h in holes
        ],
        [
            "入口实测u",
            "入口实测y",
            "出口实测u",
            "出口实测y",
            "净内径",
            "最大内径",
            "钢筋外径",
            "通规直径",
            "通规结果",
            "实穿复核",
            "浆体批次",
            "起止时刻",
            "稳压MPa",
            "稳压秒",
            "批准工艺号",
            "入浆L",
            "回收L",
            "管留L",
            "体积复核",
            "端部出浆",
            "试件编号",
            "入口密实",
            "中段密实",
            "出口密实",
            "刚度与粘结复核",
            "异常处置闭合",
            "复核结论",
            "返工号",
        ]
        + FIN,
    )


def templates():
    c, d = reference()
    make("材料询价与碳因子.csv", stock(), PRICE)
    # 逐构件移交有模型 GUID，实际产品编码由预制场或责任单位分配。
    rows = [
        {
            "范围": k,
            "编号": r["id"],
            "设计GUID": r["guid"],
            "牌号": r["grade"],
            "钢号": r["mark"],
            "轴线位置": r["datum"],
            "设计展开长mm": r["length_mm"],
        }
        for k in "CED"
        for r in read(DOCS / f"{k}-逐根钢筋.csv")
    ]
    make(
        "逐根交接.csv",
        rows,
        ["实测展开长mm", "外包最大径mm", "实测坐标文件", "处置编号"] + FIN,
    )
    make("穿孔与压浆.csv", *grout_schedule())
    points = []
    for i in range(1, 7):
        for h in read(DATA / "E19-穿筋孔表.csv"):
            if h["id"] not in ("D-H-08", "D-H-24"):
                continue
            for face, z in [("负侧", -210), ("正侧", 210)]:
                for pos, dx, dy in [
                    ("孔底", 0, 27),
                    ("向跨内下侧", 16.2, 21.6),
                    ("向端面下侧", -16.2, 21.6),
                ]:
                    points.append(
                        {
                            "梁线": f"G{i}",
                            "孔号": h["id"],
                            "侧面": face,
                            "观察区": pos,
                            "参考u_mm": fmt(
                                float(h["u"]) + (dx if h["id"] == "D-H-08" else -dx)
                            ),
                            "参考y_mm": fmt(float(h["y"]) + dy),
                            "孔口z_mm": z,
                        }
                    )
    make(
        "孔口重点测区.csv",
        points,
        [
            "阶段",
            "检测方法",
            "标距或像素尺寸",
            "实际测点u",
            "实际测点y",
            "实际测点z",
            "温度℃",
            "已知荷载kN",
            "实测值",
            "单位",
            "卸载残余值",
            "孔内影像或层析",
            "处置编号",
        ]
        + FIN,
    )
    forms = []
    for code, span, cam in [
        ("C", c["g"]["L"], c["A"]["w"]["adopt"]),
        ("E", round(1000 * d["span"]), d["deflect"]["cam"]),
    ]:
        for i in range(21):
            forms.append(
                {
                    "方案": code,
                    "点位": f"{code}-L-{i:02}",
                    "u_mm": fmt(span * i / 20),
                    "z_mm": 0,
                    "预拱向上mm": f"{cam * i * (20 - i) / 100:.2f}",
                }
            )
    make(
        "预拱与标高.csv",
        forms,
        [
            "基准点",
            "气温℃",
            "梁温℃",
            "施工阶段",
            "支点左mm",
            "支点右mm",
            "实测高程mm",
            "扣除支点连线mm",
            "处置编号",
        ]
        + FIN,
    )
    base = []
    for k, span in [("C", c["g"]["L"]), ("E", round(1000 * d["span"]))]:
        for j, t in enumerate((0, 0.1, 0.25, 0.5, 0.75, 0.9, 1)):
            for side in ("正侧", "负侧"):
                base.append(
                    {
                        "方案": k,
                        "编号": f"{k}-M-{j + 1}" + ("P" if side == "正侧" else "N"),
                        "u_mm": fmt(span * t),
                        "侧面": side,
                        "重点": "支座、斜缝、渗漏"
                        if t in (0, 1)
                        else "腹板、梁底、翼根及接缝",
                    }
                )
    make(
        "裂缝与巡检.csv",
        base,
        [
            "阶段",
            "温度℃",
            "荷载",
            "病害编号",
            "实际u",
            "实际y",
            "实际z",
            "方向°",
            "宽度mm",
            "长度mm",
            "底图或照片",
            "前次记录号",
            "变化",
            "处置",
            "复验日",
        ]
        + FIN,
    )
    base = [
        {"事件": x}
        for x in (
            "建造初始档案",
            "基线测量",
            "交工检查",
            "常规检查",
            "异常事件",
            "专项检测",
            "维修前评估",
            "维修或更换",
            "复验及新基线",
        )
    ]
    make(
        "全寿命事件.csv",
        base,
        [
            "事件编号",
            "前序编号",
            "图模版次",
            "构件GUID或点号",
            "环境与荷载",
            "缺陷及原因",
            "处置材料与工艺",
            "残余风险",
            "下次复评",
            "责任单位",
        ]
        + FIN,
    )
    make(
        "交流与复核.csv",
        [
            {"议题": x}
            for x in (
                "作用组合与斜截面",
                "骨架试装及焊接",
                "米格图及放样",
                "工程比选边界与试验条件",
            )
        ],
        [
            "实际日期",
            "交流对象",
            "提出的问题",
            "收到的意见",
            "采纳情况及理由",
            "对应页码或图号",
            "复核方式",
            "后续处理",
        ],
    )
    print("交接清单", len(rows), "根。数据项、签名及检验日期留空。")


def totals(path):
    with localcontext() as ctx:
        ctx.prec = 80
        return evaluate(path)


def evaluate(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, strict=True)
        if rd.fieldnames != COST + PRICE:
            raise ValueError("表头与空表不符")
        rows = list(rd)
    ref = {r["项号"]: r for r in stock()}
    if len(rows) != len(ref) or set(ref) != {r["项号"] for r in rows}:
        raise ValueError("材料有缺项、重号或增项")
    out = []
    cache = {}
    for r in rows:
        name = r["项号"]
        if None in r or None in r.values() or any(ref[name][k] != r[k] for k in COST):
            raise ValueError(name + " 边界、单位或模型量变动")
        if any(not r[k].strip() for k in PRICE):
            raise ValueError(name + " 需补齐供方、声明、报价和复核资料")
        for k in ("供方及工厂", "声明号", "PCR与版本"):
            if r[k].strip().startswith(("=", "+", "-", "@")) or r[k].strip() in (
                "未填",
                "待定",
                "无",
                "0",
                "待检",
                "待补",
            ):
                raise ValueError(name + " 需核实 " + k)
        if (
            not date.fromisoformat(r["签发日"])
            <= date.today()
            <= date.fromisoformat(r["到期日"])
        ):
            raise ValueError(name + " 声明不在有效期内")
        check = dict(r, 实测="1", 构件号=name, 批号=r["声明号"])
        why, sha = evidence(check, path.parent, cache)
        if why:
            raise ValueError(name + " " + why)

        def number(key, name=name, r=r):
            raw = r[key]
            if (
                len(raw) > 25
                or not re.fullmatch(r"\d+(?:\.\d+)?", raw, re.ASCII)
                or Decimal(raw) <= 0
            ):
                raise ValueError(name + " 需核实正数 " + key)
            return Decimal(raw)

        n = number("下单数量")
        out.append(
            {
                "项号": name,
                "数量": str(n),
                "模型差量": str(n - Decimal(r["模型量"])),
                "材料到场元": str(n * number("含税到场单价元")),
                "产品阶段kgCO2e": str(n * number("A1-A3因子")),
                "证据SHA256": sha,
            }
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evaluate", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    try:
        if a.out and not a.evaluate:
            p.error("--out 仅用于 --evaluate")
        if a.evaluate:
            if not a.out:
                p.error("请给出 --out 指向新文件")
            rows = totals(a.evaluate)
            write(a.out, rows[0].keys(), rows)
            print("仅按各行边界逐项计量，课程片、工程片和全幅横隔梁三个范围不得相加。")
        else:
            templates()
    except (ValueError, KeyError, OSError, csv.Error) as e:
        print("停止汇算。", e)
        sys.exit(2)
