"""整套移交文件的核对与重建。无参数时只读，以本文件定位工程目录。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

BASE = Path(__file__).resolve().parents[2]
E = Path("工程深化")
C = Path("课设成果")
R, I = E / "复算", E / "独立复核"
S = C / "复算与制图"
AUDIT = Path("课设成果核查记录.md")
MANIFEST = E / "校验清单.sha256"
# 明列可发布的源文件，排除实际工作副本、个人记录、用户临时程序和证据。
CALC = [
    "analysis",
    "art",
    "blind",
    "cages",
    "clearance",
    "components",
    "crossbeam",
    "diaphragm",
    "drafting",
    "endzone",
    "engineering",
    "engineering_cad",
    "grillage",
    "handover",
    "ifc",
    "inspection",
    "layout",
    "mix",
    "panelspan",
    "plates",
    "ports_check",
    "rebuild",
    "report",
    "rolling",
    "sectional",
    "supplement",
    "test_inspection",
    "test_records",
    "test_blind",
    "test_delivery",
    "validation_art",
    "verify_ifc",
    "viewer",
]
REVIEW = [
    "bridge_review",
    "course_review",
    "geometry_review",
    "full_review",
    "full_width",
    "prism",
    "publish",
    "section_review",
    "sources",
    "verify",
]
INPUTS = [
    E / "00 使用与复算说明.md",
    E / "实测与移交/记录使用说明.md",
    R / "requirements.txt",
    R / "viewer.html.in",
    R / "工程版式.typ",
    R / "工程比选.typ",
    I / "复核.typ",
    *(R / (x + ".py") for x in CALC),
    *(I / (x + ".py") for x in REVIEW),
]
NEEDED = [
    *INPUTS,
    AUDIT,
    C / "02 设计计算书.pdf",
    C / "02 任务书与指导书（装订附件）.pdf",
    C / "03 弯矩包络图与抵抗弯矩图（4开）.pdf",
    C / "手绘辅助/米格图厘米定位底稿（4开）.pdf",
    C / "手绘辅助/米格图厘米定位底稿（A4拼印）.pdf",
    S / "plotguide.py",
    S / "题设快照.json",
    S / "校核与坐标.json",
    S / "rebuild.py",
    E / "01 工程比选与构造验证.pdf",
    E / "02 独立复核与试验计划.pdf",
    I / "复核数据.json",
    I / "端区空间复核.json",
    E / "数字交付/梁段与钢筋浏览器.html",
    E / "数据/工程方案.json",
]


def need(ok, msg):
    if not ok:
        raise ValueError(str(msg))


def sha(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def obj(path):
    return json.loads(path.read_text(encoding="utf-8"))


def single(folder, pattern):
    (file,) = folder.glob(pattern)
    return file


def entry(name):
    """平台无关的清单路径，排除绝对路径、反斜杠、父目录和别名。"""
    x = PurePosixPath(name)
    need(
        name == x.as_posix()
        and ".." not in x.parts
        and not x.is_absolute()
        and not any(c in name for c in "\\:\r\n\x00")
        and (name == AUDIT.as_posix() or x.parts[:1] in [(E.name,), (C.name,)])
        and name != MANIFEST.as_posix(),
        f"清单路径无效 {name}",
    )
    return Path(x)


def check_files(base):
    base = base.resolve()
    record = base / MANIFEST
    need(record.resolve() == record and record.is_file(), "找不到原始校验清单")
    result = {}
    for line in record.read_text(encoding="utf-8").splitlines():
        key, _, name = line.partition("  ")
        path = entry(name)
        need(
            re.fullmatch("[0-9a-f]{64}", key) and path not in result,
            "清单重复或摘要格式错误",
        )
        p = base / path
        need(
            p.resolve() == p and p.is_file() and sha(p) == key,
            f"文件改变、链接或缺失 {path}",
        )
        result[path] = key
    need(set(NEEDED).issubset(result), f"清单缺项 {set(NEEDED) - set(result)}")
    for folder, pattern, count in [
        (C, "**/*", 55),
        (E / "数据", "E*.csv", 35),
        (R / "图件", "*.pdf", 27),
        (E / "数字交付", "*.ifc", 3),
        (E / "实测与移交/空表", "*.csv", 10),
    ]:
        n = sum(
            folder in p.parents
            and (pattern == "**/*" or (p.parent == folder and p.match(pattern)))
            for p in result
        )
        need(n == count, f"{folder} 清单应含 {count} 份 {pattern}，实有 {n} 份")
    return result


def crosscheck(base):
    """从发布的表格、模型回读记录和离线查看页检查对应关系。"""
    f, d, b = (base / E / sub for sub in ("数字交付", "数据", "实测与移交/空表"))
    i = base / I
    design = obj(d / "工程方案.json")
    independent = obj(i / "复核数据.json")
    for k in range(1, 36):
        single(d, f"E{k:02}-*.csv")
    checks = read(single(d, "E20-*.csv"))
    need(
        len(checks) == design["nchecks"] == independent["ne"]
        and all(t["result"] == "符合" for t in checks),
        "E20 项目",
    )
    need(
        len(read(i / "逐项复核.csv"))
        == independent["total"]
        == sum(independent["tests"].values()),
        "独立复核漏项",
    )
    need(
        len(obj(base / S / "校核与坐标.json")["A"]["checks"]) == independent["nc"],
        "C 核验数",
    )
    space = obj(i / "端区空间复核.json")
    need(len(read(single(i, "P01-*.csv"))) == space["cases"], "棱柱工况")
    for prefix, field in (("P03", "cases"), ("P04", "slices"), ("P05", "plans")):
        total = independent["full"][field]
        need(
            len(read(single(i, prefix + "-*.csv")))
            == (len(total) if isinstance(total, list) else total),
            prefix + " 行数",
        )
    viewer = (f / "梁段与钢筋浏览器.html").read_text(encoding="utf-8")
    marker = '<script type="application/json" id="models">'
    need(viewer.count(marker) == 1, "离线模型数据入口")
    model = json.loads(viewer.split(marker, 1)[1].split("</script>", 1)[0])
    sweep = model["axial"]
    names = ["环浆完整", "入口空段", "中部空段", "出口空段", "两口空段"]
    need([q["name"] for q in sweep["groups"]] == names, "分材组顺序")
    level = independent["full"]["levels"]
    zone = {
        r["case"]: r for r in read(single(i, "P03-*.csv")) if int(r["level"]) == level
    }
    through = read(single(i, "P04-*.csv"))
    span = design["endFE"]["rs"] - design["endFE"]["rb"]
    need(abs(sweep["force"] - 1000 * span) < 1e-7, "分材增量")
    for item in sweep["groups"]:
        name = item["name"]
        current = zone[name]
        track = sorted(
            (float(t["z"]), float(t["peak"]))
            for t in through
            if t["case"] == name and int(t["level"]) == level
        )
        need(
            len(track) == len(sweep["z"]) == len(item["peak"])
            and all(
                z == coordinate and abs(value - ref) < 0.00000051
                for (z, ref), coordinate, value in zip(
                    track, sweep["z"], item["peak"], strict=True
                )
            ),
            "全宽工况分层 " + name,
        )
        need(
            abs(float(current["peak"]) - max(item["peak"])) < 0.00000051
            and abs(float(current["q95"]) - item["q"]) < 1e-9
            and abs(1000 * float(current["loss_l"]) - item["loss"]) < 1e-8,
            "全宽统计 " + name,
        )
        for face, direction in (("in_vertical", "left"), ("out_vertical", "right")):
            need(
                abs(
                    abs(float(current[face]) - float(zone[names[0]][face])) * span
                    - item[direction]
                )
                < 1e-8,
                "标距变化 " + name,
            )
    areas = model["local"]["fields"]
    need(
        len(areas) > 0
        and Counter(p["code"] for p in areas)
        == Counter(q["case"] for q in space["test"]),
        "孔缘工况",
    )
    samples = read(single(i, "P02-*.csv"))
    samples.sort(key=lambda p: (-float(p["z"]), float(p["angle"])))
    need(len(samples) == space["ns"], "孔缘场行数")
    for case in areas:
        values = [x for row in case["values"] for x in row]
        need(
            len(values) == len(samples)
            and all(
                abs(float(p[case["code"]]) - v) <= 5.01e-6
                for p, v in zip(samples, values, strict=True)
            ),
            "孔缘值 " + case["code"],
        )
    handover = read(b / "逐根交接.csv")
    ids = {row["编号"]: row for row in handover}
    guids = {row["设计GUID"] for row in handover}
    need(len(ids) == len(guids) == len(handover), "移交编号或 GUID 重复")
    steel = {}
    drawing = obj(f / "IFC回读结果.json")
    need(Counter(k["key"] for k in drawing) == Counter("CED"), "IFC 数量")
    for m in drawing:
        k = m["key"]
        need(
            m["express"] == 0 and sha(single(f, k + "-*.ifc")) == m["sha256"],
            k + " 模型摘要",
        )
        bars = read(f / (k + "-逐根钢筋.csv"))
        need(
            m["pieces"] == len(bars)
            and abs(math.fsum(float(r["mass_kg"]) for r in bars) - m["mass"]) < 0.0001,
            k + " 料表",
        )
        for v in bars:
            key = v["id"]
            h = ids[key]
            need(
                key not in steel
                and h["设计GUID"] == v["guid"]
                and h["范围"] == k
                and h["钢号"] == v["mark"]
                and float(h["设计展开长mm"]) == float(v["length_mm"]),
                key,
            )
            steel[key] = v
    need(ids.keys() == steel.keys(), "交接表与模型钢筋不一致")
    shown = {
        row[0]: row
        for k in "CE"
        for row in model[k]["bars"]
        if row[1] not in ("W", "H")
    }
    need(
        shown.keys() == ids.keys()
        and sum(row[1] not in ("W", "H") for k in "CE" for row in model[k]["bars"])
        == len(steel),
        "离线浏览器筋号",
    )
    for key, v in steel.items():
        need(
            shown[key][1] == v["mark"]
            and abs(shown[key][8] - float(v["length_mm"])) < 0.000501,
            key + " 离线展开长",
        )
    holelist = read(single(d, "E19-*.csv"))
    holes = {row["id"]: row for row in holelist}
    need(
        len(holes) == len(holelist) == design["geo"]["holes"]
        and Counter(row[0] for row in model["E"]["bars"] if row[1] == "H")
        == Counter(holes.keys()),
        "离线穿孔编号",
    )
    ports = read(b / "穿孔与压浆.csv")
    need(
        Counter((r["梁线"], r["孔号"]) for r in ports)
        == Counter((f"G{j}", k) for j in range(1, 7) for k in holes),
        "穿孔记录不完整",
    )
    for row in ports:
        h = holes[row["孔号"]]
        chord = steel[row["弦筋"]]
        need(
            chord["mark"] == "D1"
            and all(
                float(row["理论" + name]) == float(h[name]) == float(chord[name + "0"])
                for name in ("u", "y")
            ),
            row["孔号"] + " 弦筋",
        )
        need(float(row["理论孔径"]) == float(h["dia"]), "孔径")
    spots = read(b / "孔口重点测区.csv")
    need(
        Counter((v["梁线"], v["孔号"]) for v in spots)
        == Counter(
            {(f"G{j}", key): 6 for j in range(1, 7) for key in ("D-H-08", "D-H-24")}
        ),
        "孔口复测位置",
    )
    labels = {"孔底": 0, "向跨内下侧": 1, "向端面下侧": -1}
    sides = {"正侧": 1, "负侧": -1}
    need(
        len({(row["梁线"], row["孔号"], row["侧面"], row["观察区"]) for row in spots})
        == len(spots),
        "重复测区",
    )
    for row in spots:
        h = holes[row["孔号"]]
        sign = 1 if float(h["u"]) < 0 else -1
        du = (float(row["参考u_mm"]) - float(h["u"])) * sign
        dy = float(row["参考y_mm"]) - float(h["y"])
        direction = labels[row["观察区"]]
        need(
            abs(math.hypot(du, dy) - float(h["dia"]) / 2) < 1e-7
            and dy > 0
            and abs(du - 0.3 * float(h["dia"]) * direction) < 1e-7
            and float(row["孔口z_mm"]) * sides[row["侧面"]] == float(h["len"]) / 2,
            "重点测区坐标",
        )
    print(
        f"课程 {independent['nc']} 项，方案 {len(checks)} 项，独立复核 {independent['total']} 项。{len(steel)} 根钢筋，{len(ports)} 孔，{len(spots)} 个重点测区，{len(areas)} 组孔缘图，{len(names)} 组全宽剖面。"
    )


def verify(base):
    files = check_files(base)
    crosscheck(base)
    print(f"已核对 {len(files)} 份清单文件及模型、图表与记录的关联。")
    return files


def write_manifest(base):
    """仅在本次生成的临时输出树中调用。"""
    files = sorted(
        p.relative_to(base)
        for p in base.rglob("*")
        if p.is_file() and p.name != ".DS_Store" and "__pycache__" not in p.parts
    )
    with (base / MANIFEST).open("x", encoding="utf-8", newline="\n") as out:
        for path in files:
            entry(path.as_posix())
            out.write(sha(base / path) + "  " + path.as_posix() + "\n")


def archive(base, target):
    files = verify(base)
    files[MANIFEST] = sha(base / MANIFEST)
    target.parent.mkdir(parents=True, exist_ok=True)
    with (
        target.open("xb") as stream,
        ZipFile(stream, "w", compression=ZIP_DEFLATED, compresslevel=8) as z,
    ):
        for p in sorted(files):
            z.write(base / p, p.as_posix())
    with ZipFile(target) as z:
        need(sorted(z.namelist()) == sorted(p.as_posix() for p in files), "ZIP 名单")
        for p, key in files.items():
            need(
                hashlib.sha256(z.read(p.as_posix())).hexdigest() == key,
                "ZIP 字节 " + str(p),
            )
    print(f"归档 {len(files)} 个文件并逐一回读。")


def run(directory, *cmd):
    print("→", directory.name, *cmd, flush=True)
    subprocess.run(
        [sys.executable, *cmd],
        cwd=directory,
        check=True,
        env={
            **os.environ,
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
            "PYTHONUNBUFFERED": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
        },
    )


def calculate(work):
    for name in INPUTS:
        target = work / name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(BASE / name, target)
    # 课程发布器自行重算并验证，原目录有完整原件时读取原件，单独解包时采用快照。
    run(BASE / S, "rebuild.py", "--out", str(work / C))
    run(
        work / S,
        "-c",
        "from project import AUDIT,BOOK,ROOT,read_data;from guide import audit_record;d=ROOT.parent;(d.parent/AUDIT).write_text(audit_record(read_data(),ROOT,d/BOOK),encoding='utf-8')",
    )
    for sub in ("数据", "数字交付"):
        (work / E / sub).mkdir()
    r, i = work / R, work / I
    for script in (
        "engineering",
        "ifc",
        "art",
        "plates",
        "engineering_cad",
        "verify_ifc",
    ):
        run(r, script + ".py")
    run(r, "inspection.py", "生成空表")
    run(r, "handover.py")
    run(r, "blind.py", "样本量")
    run(r, "-m", "unittest", "-q", "test_records", "test_inspection", "test_blind")
    run(i, "prism.py")
    run(i, "full_width.py")
    run(i, "verify.py", "--write")
    for script in ("validation_art", "viewer", "report"):
        run(r, script + ".py")
    run(i, "publish.py")
    run(r, "-m", "unittest", "-q", "test_delivery")
    write_manifest(work)
    verify(work)


def build(out, zipfile=None):
    need(not out.exists() and not out.is_symlink(), "输出目录必须是新路径")
    if zipfile:
        need(
            not zipfile.exists()
            and not zipfile.is_symlink()
            and zipfile.suffix.lower() == ".zip"
            and out not in zipfile.parents
            and zipfile not in out.parents
            and out != zipfile,
            "请指定输出目录之外尚不存在的 ZIP",
        )
    need(shutil.which("typst"), "请先安装 Typst 和所需中文字体")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".tbeam-", dir=out.parent) as tmp:
        work = Path(tmp) / "复算成果"
        calculate(work)
        need(not out.exists() and not out.is_symlink(), "输出路径被占用，另选新目录")
        work.rename(out)
    print("已另存", out)
    if zipfile:
        archive(out, zipfile)
        print("已核对", zipfile)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    choice = ap.add_mutually_exclusive_group()
    choice.add_argument(
        "--verify", action="store_true", help="只读核对已解包文件及跨表关联，默认执行"
    )
    choice.add_argument(
        "--out", type=Path, help="在新目录重建两套设计、重新求解三维端块并生成记录空表"
    )
    ap.add_argument("--zip", type=Path, help="重建后另存新 ZIP 文件，仅配合 --out 使用")
    opt = ap.parse_args()
    if opt.out is None:
        if opt.zip:
            ap.error("--zip 需配合 --out")
        verify(BASE)
    else:
        build(
            opt.out.expanduser().absolute(),
            opt.zip.expanduser().absolute() if opt.zip else None,
        )


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        csv.Error,
        subprocess.CalledProcessError,
    ) as error:
        sys.exit(f"核对或重建停止，原资料保持不变。{error}")
