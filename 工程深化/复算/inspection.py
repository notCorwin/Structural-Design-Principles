"""首件记录的空表和校对器。只依赖 Python 标准库。
检测依据来自已发布的计算资料和台账，不信任录入表中填写的限值。
不修改受检文件，不生成签名，不把筛查结果作为工程放行指令。
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from decimal import Decimal
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT.parent / "课设成果" / "复算与制图" / "校核与坐标.json"
DATA = ROOT / "数据"
DOCS = ROOT / "数字交付"
BLANK = ROOT / "实测与移交" / "空表"
READONLY = [
    "编号",
    "阶段",
    "对象及位置",
    "检查内容",
    "单位",
    "下限",
    "上限",
    "开区间",
    "依据",
]
INPUT = ["实测", "构件号", "批号", "记录人", "复核人", "时间", "证据相对路径", "备注"]
HEAD = READONLY + INPUT
STATE = ["待检", "记录不完整", "超限", "数值在限内"]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def write(path, header, rows, *, force=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w" if force else "x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def blank(path, header, rows):
    # 命令只创建缺少的空表或验证已有空表。逐字节比对可同时发现改过的基准列、增删行和空格。
    buf = StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=header)
    w.writeheader()
    w.writerows(rows)
    expected = buf.getvalue().encode("utf-8-sig")
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.is_symlink():
        raise ValueError(f"{path.name} 不可使用符号链接")
    if path.exists():
        if path.read_bytes() != expected:
            raise ValueError(f"{path.name} 已有录入或与新版不符，未覆盖")
        return
    with path.open("xb") as f:
        f.write(expected)


def fmt(v):
    if v is None:
        return ""
    return f"{v:.8f}".rstrip("0").rstrip(".") if isinstance(v, (float, int)) else v


def criteria(key):
    if key not in ("C", "E"):
        raise ValueError("应指定 C 或 E")
    C = key == "C"
    d = json.loads(
        (COURSE if C else DATA / "工程方案.json").read_text(encoding="utf-8")
    )
    m = d["g"]["mix"] if C else d["C50"]
    res = {}

    def add(group, where, what, unit="mm", lo=None, hi=None, src="", code=None, op=""):
        ident = key + "-" + (code or f"Q{len(res) + 1:04d}")
        if ident in res:
            raise ValueError("编号重复 " + ident)
        if (lo is None and hi is None) or not src:
            raise ValueError(what)
        res[ident] = dict(
            zip(
                READONLY,
                map(fmt, (ident, group, where, what, unit, lo, hi, op, src)),
                strict=True,
            )
        )

    def proof(group, where, note, src, code=None):
        add(group, where, note, "是1否0", 1, 1, src, code)

    mix = "C 校核与坐标.json 的 g.mix" if C else "E 试配方案"
    label = "C35 预制试配" if C else "C50 自密实试配"

    def trial(what, unit, lo=None, hi=None, op=""):
        add("试配", label, what, unit, lo, hi, mix, op=op)

    proof("前置", "项目条件", "环境分级、供料、试验方案及适用范围完成书面确认", mix)
    proof("前置", "模板与钢筋", "专项施工方案和试拼图经相应审查", mix)
    proof("试配", label, "粗细集料均无碱活性", mix)
    trial("胶凝材料", "kg/m³", m["binder_min"], m["binder_max"])
    trial("实际水胶比", "比值", 0, m["wb_max"], "下")
    trial(
        "磨细矿渣占胶凝材料质量",
        "%",
        0 if C else 100 * m["slag_min"],
        100 * m["slag_max"],
    )
    trial("游离氯离子占胶凝材料质量", "%", 0, m["cl"])
    trial("硫化物及硫酸盐合量折 SO₃", "%", 0, m["sulphate"])
    trial("总碱量折 Na₂O", "kg/m³", 0, m["alkali"])
    trial("快冻 300 次 DF", "%", m["df"], 100)
    if C:
        trial("胶凝材料浆体体积分数", "%", 0, m["paste"], "下")
        for aperture, lo, hi in m["sieve"]:
            trial(f"{aperture:.2f} mm 方孔筛累计筛余", "%", lo, hi)
    else:
        trial("单位净用水", "kg/m³", m["water_min"], m["water_max"])
        trial("浆体绝对体积分数（不含气相）", "%", 0, m["paste_max"], "下")
        trial("56 d 电通量", "C", 0, m["charge"], "下")
        trial("各阶段最短搅拌时间", "s", m["phase_sec"])
        trial("较常规混凝土延长搅拌时间", "s", m["extension"])
        proof(
            "试配",
            label,
            "集料、水泥内含掺合料已折算，收缩、抗裂、抗渗及冻融已对比",
            mix,
        )
        proof("试配", label, "称量偏差、气泡稳定、温度及投料顺序已复核", mix)
        for tag in ("侧面", "底面"):
            add("胎架", tag + "专用垫块", "每平方米最少数量", "个/m²", 4, None, mix)
        add(
            "试浇",
            "分区布料",
            "实测最长水平流动距离",
            "m",
            0,
            m["distance"],
            mix,
            "FLOW",
            "下",
        )
        add("试浇", "分区布料", "自由落差最大值", "m", 0, m["drop"], mix)
        add("试浇", "浇筑温差", "新拌与既有混凝土最大温差", "℃", 0, m["temp_diff"], mix)
        add("试浇", "浇筑温差", "表面与接触物最大温差", "℃", 0, m["contact_diff"], mix)
        trial("砂率", "%", 46, 52)
        trial("粗集料 16 mm 筛上累计筛余（专项控制）", "%", 0, 0)
        trial("搅拌时间", "s", m["duration"])
        for tag in ["出机", "入模", f"{m['hold']} min 保持"]:
            trial(tag + "扩展度", "mm", m["sf_low"], m["sf_high"])
            trial(tag + "扩展时间 T500", "s", 0, m["t500"], "双")
            trial(tag + "扩展度与 J 环差值", "mm", 0, m["pa"])
            trial(tag + "筛析离析率", "%", 0, m["sr"])
            trial(tag + "粗集料振动离析率", "%", 0, m["fm"])
        trial(
            "不含钢筋的实测密度",
            "kg/m³",
            0,
            math.floor(d["bill"]["density_limit"]),
            "下",
        )
    proof("试配", label, "原材含水、吸水与外加剂引水已计入净用水，实配经确认", mix)
    for node in ("出机", "入模", "成型后复测"):
        add("试浇", node, "含气量", "%", m["air_min"], m["air_max"], mix)
    add("试浇", "入模", "混凝土温度", "℃", 5, m["temp"], mix)
    add("养护", "全梁", "常温有效保湿养护", "d", m["cure"], None, mix)
    for tag in [
        "全梁同条件抗压强度",
        "同条件静力弹模",
        "密实度、外观及缺陷处置",
        "封锚、阻水和排水",
    ]:
        proof("成品", tag, "专项检验与设计要求相符", mix)
    where = "S-01 / S-02" if C else "E-02 / E-03"
    for side in ("左支点", "右支点", "跨中", "L/4", "3L/4"):
        add(
            "胎架",
            side,
            "平行非贴焊钢筋净距最小值（E 含孔模）",
            lo=2 * m["D"],
            src=where,
        )
        add("胎架", side, "主筋净距最小值（C 含焊缝）", lo=40, src=where)
        for tag in ("钢筋定位后", "拆模后"):
            add(
                "保护层",
                side + " · " + tag,
                "全测区外层净厚最小值",
                lo=25 if C else m["nominal"],
                src=where,
            )
            proof(
                "保护层",
                side + " · " + tag,
                "按各筋外包径及设计值逐点检验偏差，无反向越界",
                where,
            )
    for kind, limit in [("预制", 5)] if C else [("预制", 5), ("现浇", 10)]:
        add(
            "保护层",
            kind,
            "相对各位置设计净保护层的最小偏差",
            lo=0,
            hi=limit,
            src=where,
        )
        add(
            "保护层",
            kind,
            "相对各位置设计净保护层的最大偏差",
            lo=0,
            hi=limit,
            src=where,
        )
    proof(
        "胎架",
        "最窄交叉、弯部及局部加筋",
        "三维外包、弯模与定位夹具足尺试拼，无非设计接触",
        where,
    )
    if C:
        p = d["A"]["spatial"]["probe"]
        add("胎架", "N7 两端", "两端保护层最小值", lo=28, src=where)
        proof("焊接", "同材同径同工艺", "焊工资质、工艺评定及试件强度合格", where)
        proof("焊接", "逐处双面", "焊脚、咬边、焊缝占位和复套箍检查完成", where)
        for r in read(DOCS / "C-焊位与母筋.csv"):
            for i in range(1, int(r["faces"]) + 1):
                add(
                    "焊接",
                    f"{r['id']}  {r['first']} × {r['second']}",
                    f"第{i}面有效焊长",
                    lo=float(r["length"]),
                    src=where,
                    code=f"{r['id'][2:]}-{i}",
                )
        for i, u in enumerate(p["axes"], 1):
            proof(
                "试拼",
                f"u={u}  z=0",
                f"Φ{p['diameter']} 量规竖插 {p['depth']} mm 且有余隙",
                where,
                f"P-{i:03}",
            )
        add(
            "试浇",
            "腹板",
            "实测有效振捣半径",
            lo=d["A"]["spatial"]["limits"]["radius"],
            src=where,
        )
        proof("试浇", "端模、翼根、梁底", "附着振捣配合足尺试件剖切验证", where)
    else:
        h = d["diaphragm"]
        add(
            "横隔",
            "预制梁与后浇整体连接混凝土",
            "龄期差（另核日历月，取项目上限 85 天）",
            "d",
            0,
            85,
            "JTG 3362 9.3.15",
        )
        for r in d["perimeter"]["dev"]:
            add(
                "锚固",
                r["mark"] + " 端横隔梁内缘",
                "沿梁向有效投影最小值（双端）",
                lo=r["need"],
                src=where,
            )
        add(
            "胎架",
            "抗扭钢筋布置",
            "专用周边纵向钢筋最大中心距",
            lo=0,
            hi=300,
            src=where,
            op="下",
        )
        proof(
            "安装",
            "摘钩前",
            "临时横联、双向支撑、抗滑和监测经复核及现场确认，已签认",
            where,
        )
        proof(
            "压浆",
            "横隔成形前",
            "本片全部孔列的通长实穿、稳压、出浆和复验已签认",
            where,
        )
        proof(
            "供货",
            "长材与弯模",
            "实测钢材、取直及运输长度满足无接头方案或经专项复核",
            where,
        )
        for r in read(DATA / "E19-穿筋孔表.csv"):
            pos = f"{r['id']}  u={float(r['u']):g}  y={float(r['y']):g}"
            w = r["id"][2:]
            add(
                "穿孔",
                pos,
                "净内径最小值",
                lo=h["hmin"],
                hi=h["hmax"],
                src=where,
                code=w + "-D",
            )
            add(
                "穿孔",
                pos,
                "净内径最大值",
                lo=h["hmin"],
                hi=h["hmax"],
                src=where,
                code=w + "-W",
            )
            add(
                "穿孔",
                pos,
                "两口轴线相对理论孔位最大径向偏差",
                lo=0,
                hi=h["displacement"],
                src=where,
                code=w + "-R",
            )
            proof("穿孔", pos, f"Φ{h['proof']} 硬通规整列贯通", where, w + "-T")
            proof(
                "压浆", pos, "出浆、稳压、体积复核及密实性检测记录齐全", where, w + "-G"
            )
        add("穿孔", "贯通钢筋含横肋", "直条最大外径", lo=32, hi=h["dmax"], src=where)
        add(
            "接缝",
            "两排 U 筋",
            "交错直段最小值",
            lo=d["slab"]["min_overlap"],
            src=where,
        )
        add(
            "接缝",
            "两排 U 筋",
            "相邻交错中心最大间距",
            lo=0,
            hi=100,
            src=where,
            op="下",
        )
        proof("接缝", "两侧结合面", "凿毛、饱和面干、剪切试验及界面抗裂复核", where)
        for tag in (
            "横隔梁端锚、承压和劈裂",
            "穿孔削弱、角隅裂缝和反复荷载",
            "相邻 U 筋错列吊入及接缝芯筋穿装",
            "三段足尺试浇与剖切或无损检测",
            "橡胶支座型检、转角与抗滑",
            "单梁抗倾覆、临时横联和吊装工况",
        ):
            proof("专项", tag, "试验报告及专项计算审查通过", where)
        k = d["bearing"]
        add(
            "支座",
            "分级加载实测",
            "等效抗压弹性模量（其他试算输入不变）",
            "MPa",
            math.ceil(k["emin"]),
            math.floor(k["emax"]),
            where,
        )
        add(
            "支座",
            "设计温度范围",
            "剪切模量（其他试算输入不变）",
            "MPa",
            math.ceil(k["g_lo"] * 100) / 100,
            math.floor(k["g_hi"] * 100) / 100,
            where,
        )
        proof(
            "支座",
            "实测参数及温度范围",
            "联立试算转角、压缩、滑移、制动与安装偏位符合要求",
            where,
        )
    if not C:
        proof(
            "压浆",
            "填孔材料与界面",
            "按实测有效刚度复核孔边应力、粘结和裂缝，完成型式验证",
            "独立复核 §7",
            code="J-00",
        )
        for j in (8, 24):
            proof(
                "压浆",
                f"D-H-{j:02d} 近支点下孔",
                "孔口两端与中段分别检测，孔底及斜下部无未闭合异常",
                "独立复核 §8",
                code=f"J-{j:02d}",
            )
        add(
            "胎架",
            "支点至跨内一倍梁高",
            "E5 轴线最大间距",
            lo=0,
            hi=100,
            op="下",
            src="工程卷 §9.3",
            code="L-01",
        )
        add(
            "胎架",
            "三道横隔梁六个交接面",
            "交接面到最近 E5 轴线最大距离",
            lo=0,
            hi=50,
            src="工程卷 §9.3",
            code="L-02",
        )
        add(
            "胎架",
            "支点至跨中两侧",
            "腹板侧面纵筋最大竖距，主筋区计最外列 E1",
            lo=0,
            hi=150,
            op="下",
            src="工程卷 §9.3",
            code="L-03",
        )
        add(
            "胎架",
            "腹板及翼缘",
            "专用受扭纵筋周边最大中心距，不计 E1 和 E11",
            lo=0,
            hi=300,
            op="下",
            src="工程卷 §9.3、§11.2",
            code="L-04",
        )
        proof(
            "锚固",
            "E2 与 E4",
            "两端外角逐根试绑，已查弯端、外肋、连接和定位",
            "工程卷 §9.3",
            code="L-05",
        )
        proof(
            "专项",
            "厚保护层",
            "同条件纤维对照、成型、抗冻、反复加载后裂缝与剥落复核，防护措施审定",
            "工程卷 §25.1",
            code="L-06",
        )
    proof(
        "起运",
        "首吊前",
        "同条件强度与弹模满足设计取值，吊具、支点、试吊及防倾验收",
        where,
    )
    return res


def filehash(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def evidence(row, base, cache):
    for col in INPUT[1:-1]:
        value = row[col].strip()
        if (
            not value
            or value.startswith(("=", "+", "-", "@"))
            or value in ("未填", "待定", "无", "0", "待检", "待补")
        ):
            return "缺少或无效的" + col, ""
    if row["记录人"].strip() == row["复核人"].strip():
        return "需另一人复核", ""
    try:
        dt = datetime.fromisoformat(row["时间"].strip())
        if not dt.tzinfo or dt > datetime.now(dt.tzinfo):
            return "时间须含时区且不晚于当前时刻", ""
    except (ValueError, OverflowError):
        return "时间格式有误", ""
    p = Path(row["证据相对路径"].strip())
    try:
        root = (base / "证据").resolve(strict=True)
        loc = (base / p).resolve(strict=True)
        if (
            p.is_absolute()
            or not p.parts
            or p.parts[0] != "证据"
            or ".." in p.parts
            or (base / "证据").is_symlink()
            or (base / p).is_symlink()
            or root.parent != base.resolve()
            or not loc.is_relative_to(root)
            or not loc.is_file()
            or not loc.stat().st_size
        ):
            return "证据应为同批证据目录内非空文件", ""
        if loc not in cache:
            cache[loc] = filehash(loc)
        return "", cache[loc]
    except (OSError, ValueError, RuntimeError):
        return "证据文件不可读", ""


def examine(path, key):
    ref = criteria(key)
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != HEAD:
            raise ValueError("列名或列序与空表不符")
        data = list(reader)
    seen = set()
    result = []
    cache = {}
    for i, row in enumerate(data, 2):
        if None in row or None in row.values():
            raise ValueError(f"第 {i} 行列数不符")
        name = row["编号"]
        if name in seen or name not in ref:
            raise ValueError(f"重复或未知编号 {name!r}")
        seen.add(name)
        standard = ref[name]
        if any(standard[k] != row[k] for k in READONLY):
            raise ValueError(name + " 非录入列有变动")
        state = STATE[0]
        why = ""
        digest = ""
        if any(row[k].strip() for k in INPUT):
            raw = row["实测"].strip()
            state = STATE[1]
            if len(raw) > 40 or not re.fullmatch(
                r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", raw, re.ASCII
            ):
                why = "需十进制有限数值"
            else:
                v = Decimal(raw)
                lo = Decimal(standard["下限"] or "-inf")
                hi = Decimal(standard["上限"] or "inf")
                kind = standard["开区间"]
                off = (
                    v < lo
                    or v > hi
                    or (kind in ("下", "双") and v == lo)
                    or (kind in ("上", "双") and v == hi)
                )
                why, digest = evidence(row, path.parent, cache)
                if off:
                    state = STATE[2]
                    why = "越界，隔离并复验。" + why
                elif not why:
                    state = STATE[3]
        result.append({"编号": name, "状态": state, "说明": why, "证据SHA256": digest})
    if len({r["构件号"].strip() for r in data if r["构件号"].strip()}) > 1:
        raise ValueError("单表须对应同一构件，分件建档")
    # 在独立比对限值以外，还要拒绝自相矛盾的上下极值。
    index = {r["编号"]: v for r, v in zip(data, result, strict=True)}
    pairs = {}
    for row in data:
        words = row["检查内容"]
        if words not in (
            "净内径最小值",
            "净内径最大值",
            "相对各位置设计净保护层的最小偏差",
            "相对各位置设计净保护层的最大偏差",
        ):
            continue
        k = row["对象及位置"]
        pairs.setdefault(k, {})["lo" if "最小" in words else "hi"] = row
    for pair in pairs.values():
        x, y = pair["lo"], pair["hi"]
        a, b = index[x["编号"]], index[y["编号"]]
        if a["状态"] == b["状态"] == STATE[3] and Decimal(x["实测"]) > Decimal(
            y["实测"]
        ):
            for obj in (a, b):
                obj.update(状态=STATE[1], 说明="最小值大于最大值，核查同一测区原始记录")
    if len(seen) != len(ref):
        raise ValueError("缺项 " + ",".join(sorted(ref.keys() - seen)[:8]))
    return result


def templates(folder=BLANK):
    for name in ("C", "E"):
        rows = list(criteria(name).values())
        path = folder / (name + "-首件点检.csv")
        blank(path, HEAD, rows)
        print(path.name, len(rows), "项，全部待检")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=("C", "E", "生成空表"))
    parser.add_argument("input", nargs="?", type=Path)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    if a.key == "生成空表":
        templates()
        return 0
    p = a.input or BLANK / (a.key + "-首件点检.csv")
    result = examine(p, a.key)
    if a.out:
        write(a.out, result[0].keys(), result)
    stats = Counter(r["状态"] for r in result)
    print("　".join(f"{t} {stats[t]}" for t in STATE))
    print("受检文件 SHA-256", filehash(p))
    print("数值与记录完整性筛查。实际证据、签名、工序放行仍须相应责任人审查。")
    return 1 if stats[STATE[3]] != len(result) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, csv.Error) as e:
        print("无法判定，停止校对。", e, file=sys.stderr)
        sys.exit(2)
