"""原始题设的唯一入口。交付包脱离课程目录时使用随计算结果保存的题设快照。"""

import hashlib
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
DATA = "校核与坐标.json"
SNAPSHOT = "题设快照.json"
LAUNCH = "一键复算.command"
GUIDE = "00 使用与打印说明.md"
SCORE = "01 课程设计评分表.pdf"
BOOK = "02 设计计算书.pdf"
INSERT = "02 任务书与指导书（装订附件）.pdf"
MOMENT = "03 弯矩包络图与抵抗弯矩图（4开）.pdf"
PLAN = "04 主梁配筋图（A3）.pdf"
CAD = "04 主梁配筋图（可编辑）.dxf"
HAND = "手绘辅助"
PAPER = f"{HAND}/课程设计用纸（A4）.pdf"
BLANK = f"{HAND}/空白米格纸（4开）.pdf"
DOTS = f"{HAND}/米格图厘米定位底稿（4开）.pdf"
TILES = f"{HAND}/米格图厘米定位底稿（A4拼印）.pdf"
PLOT = f"{HAND}/米格图手绘定位表（A4）.pdf"
RULERS = f"{HAND}/米格图纸尺与曲线板（A4）.pdf"
STEPS = f"{HAND}/米格图分步画法.html"
MOMENT_SIZE = (500, 350)  # 横向 4 开整张米格纸，单位 mm
PLAN_SIZE = (420, 297)  # A3 纸空间和 PDF 共用
TASK = "钢筋混凝土简支T梁主梁设计任务书.md"
SLIDES = "结构设计原理课程设计.md"
AUDIT = "课设成果核查记录.md"


def assignment(folder=ROOT.parent.parent):
    student, task, slides = folder / "AGENTS.md", folder / TASK, folder / SLIDES
    if not student.exists() and not task.exists():
        return json.loads((ROOT / SNAPSHOT).read_text(encoding="utf-8"))
    # 缺一份文件、表头改动、行号重复时均停止，避免混用旧题设。
    for path in (student, task, slides):
        if not path.is_file():
            raise ValueError(f"课程目录缺少 {path.name}，无法和另一份原件配套读取")
    fields = (
        "姓名",
        "学号",
        "所属学院",
        "所属班级",
        "授课教师",
        "授课学院",
        "参数序号",
        "结构重要性等级",
        "砼等级",
        "钢筋级别",
        "设计使用年限",
        "环境类别",
    )
    person = {}
    for line in student.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("：")
        key = key.strip()
        if key in fields:
            if key in person or not value.strip():
                raise ValueError(f"{student.name} 中的 {key} 为空或重复")
            person[key] = value.strip()
    missing = set(fields) - set(person)
    if missing:
        raise ValueError(f"{student.name} 缺少 {'、'.join(sorted(missing))}")
    text = task.read_text(encoding="utf-8")
    meta = {
        key: value.strip()
        for key, value in re.findall(
            r"^(指导老师|学生专业|学生班级|设计时间)：(.+)$", text, re.MULTILINE
        )
    }

    meta["course"] = re.findall(r"^# (.+) 任务书$", text, re.MULTILINE)[0]
    meta["title"] = re.findall(r"^\*\*\((.+)\)\*\*", text, re.MULTILINE)[0]
    meta["shortTitle"] = re.findall(r"^\*\*(.+设计)\*\*", text, re.MULTILINE)[0]
    meta["tie"] = re.findall(r"箍筋采用\s*(HPB[0-9]+)", text)[0]
    org = re.search(r"^(\S+大学)\s+(\S+学院)\s*$", slides.read_text(encoding="utf-8"), re.MULTILINE)
    if not org:
        raise ValueError(f"无法从 {slides.name} 读取学校和学院名称")
    meta["school"], meta["department"] = org.group(1), org.group(2)
    if (meta["指导老师"], meta["department"]) != (person["授课教师"], person["授课学院"]):
        raise ValueError("授课教师或授课学院与课件不一致，请核对")

    def rows(header, expected):
        start = text.index("| " + header)
        table = text[start:].split("\n\n", 1)[0].splitlines()
        cols = [s.strip() for s in table[0].strip("|").split("|")]
        if len(cols) != len(expected) or any(not s.startswith(k) for s, k in zip(cols, expected)):
            raise ValueError(f"请核对任务书表头和列顺序：{cols}")
        result = []
        for line in table[2:]:
            cells = [s.strip() for s in line.strip("|").split("|")]
            if len(cells) != len(cols) or not cells[0].isdigit():
                raise ValueError(f"无法读取任务书行：{line}")
            result.append(cells)
        if len({row[0] for row in result}) != len(result):
            raise ValueError(f"任务书 {header} 重复")
        return result

    sections = rows("标准跨径", ("标准跨径", "预制", "计算跨径", "h ", "bᵢ", "b ", "h₁", "h₂"))
    groups = rows(
        "序号 | 跨径",
        (
            "序号",
            "跨径",
            "跨中弯矩标准值·恒载",
            "人群",
            "汽车·考虑",
            "汽车·不考虑",
            "支点",
            "跨中",
            "材料",
            "主筋",
        ),
    )
    for row in groups:
        row[4] = re.sub(r"^\$\\underline\{([\d.]+)\}\$$", r"\1", row[4])
        row[8:] = [s.split("<br>") for s in row[8:]]
    guide = (folder / "结构设计原理课程设计指导书.md").read_text(encoding="utf-8")
    return {
        "person": person,
        "meta": meta,
        "sections": sections,
        "groups": groups,
        "task": text,
        "guide": guide,
    }


def select(source):
    p, meta = source["person"], source["meta"]
    group = int(p["参数序号"])

    def lookup(rows, key, name):
        matches = [row for row in rows if row[0] == str(key)]
        if len(matches) != 1:
            raise ValueError(f"任务书中应恰有一行{name}为 {key}")
        return matches[0]

    loads = lookup(source["groups"], group, "序号")
    section = lookup(source["sections"], loads[1], "标准跨径")
    if p["砼等级"] not in loads[8] or p["钢筋级别"] not in loads[9]:
        raise ValueError("分配材料不在任务书本组范围内")
    # 本项目的材料特性、焊接骨架和构造说明只适用于这一组。
    if meta["tie"] != "HPB300" or (
        group,
        section[0],
        p["结构重要性等级"],
        p["砼等级"],
        p["钢筋级别"],
        p["设计使用年限"],
        p["环境类别"],
    ) != (2, "20", "二级", "C35", "HRB400", "100", "II"):
        raise ValueError("分配条件改变，请重新设计截面、材料和配筋后再出图")
    student = p["学号"]
    info = {
        "name": p["姓名"],
        "student": student,
        "group": group,
        "grade": p["结构重要性等级"],
        "concrete": p["砼等级"],
        "main": p["钢筋级别"],
        "tie": meta["tie"],
        "life": int(p["设计使用年限"]),
        "env": p["环境类别"].replace("II", "Ⅱ"),
        "teacher": meta["指导老师"],
        "major": meta["学生专业"],
        "cohort": meta["学生班级"],
        "week": meta["设计时间"],
        "className": p["所属班级"],
        "school": meta["school"],
        "department": p["所属学院"],
        "teaching": p["授课学院"],
        "course": meta["course"],
        "subject": meta["course"].split("课程设计")[0],
        "title": meta["title"],
        "shortTitle": meta["shortTitle"],
        "date": "2026.12",
    }
    return info, section, loads


def signature(data, folder):
    """核对原始输入、演算程序与全量结果，避免手改一处后仍能直接出图。"""
    digest = hashlib.sha256()
    for name in ("project.py", "design.py", "beam.py", "spatial.py", "inclined.py", "detailing.py"):
        digest.update((folder / name).read_text(encoding="utf-8").encode())
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    digest.update(payload.encode())
    return digest.hexdigest()


def write_data(folder, data):
    # 题设快照只在脱离课程目录时提供输入。任何时候均不从旧计算结果反推题设。
    payload = {**data, "计算校验码": signature(data, folder)}
    for filename, item in ((SNAPSHOT, data["原始资料"]), (DATA, payload)):
        content = json.dumps(item, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        path = folder / filename
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue
        with NamedTemporaryFile(dir=folder, mode="w", encoding="utf-8", delete=False) as temp:
            temp.write(content)
        Path(temp.name).chmod(0o644)
        Path(temp.name).replace(path)


def read_data(folder=ROOT):
    data = json.loads((folder / DATA).read_text(encoding="utf-8"))
    source = assignment()
    if (
        data["原始资料"] != source
        or data["项目"] != select(source)[0]
        or json.loads((folder / SNAPSHOT).read_text(encoding="utf-8")) != source
    ):
        raise ValueError("人员、任务书或题设快照已变化，请重新执行一键复算")
    stamp = data.pop("计算校验码", None)
    if signature(data, folder) != stamp:
        raise ValueError("计算程序或结果已变化，请执行一键复算，不要直接改动结果文件")
    return data


def envelope_factor(u, span):
    return u * (span - u) / (span / 2) ** 2


DETAIL = "05 梁端及骨架放样详图（A3）.pdf"
DOCUMENTS = {"01-评分表.typ": SCORE, "02-计算书.typ": BOOK, "前置资料.typ": INSERT}
SOURCES = (
    LAUNCH,
    *DOCUMENTS,
    "参数.typ",
    "版式.typ",
    "project.py",
    "design.py",
    "beam.py",
    "spatial.py",
    "inclined.py",
    "detailing.py",
    "drawing.py",
    "handplot.py",
    "plotguide.py",
    "分步画法.html.in",
    "sheet.py",
    "figures.py",
    "guide.py",
    "verify.py",
    "papercheck.py",
    "rebuild.py",
    "test_auto.py",
    "requirements.txt",
)
FIGURES = [
    "01-geometry",
    "02-section",
    "03-shear",
    "04-bend",
    "05-anchor",
    "06-inclined",
    "07-lifting",
    "08-camber",
    "09-node",
    "10-projection",
    "11-stress",
    "12-clearance",
    "13-wing",
    "14-end",
]


def release_files(folder):
    src = folder / ROOT.name
    files = [folder / name for name in (GUIDE, *DOCUMENTS.values(), DETAIL)]
    files += [
        folder / name for name in (MOMENT, PLAN, CAD, PAPER, BLANK, DOTS, TILES, PLOT, RULERS, STEPS)
    ]
    files.extend(src / name for name in (*SOURCES, SNAPSHOT, DATA))
    files.extend(src / "插图" / f"{tag}.pdf" for tag in FIGURES)
    return {f"课设成果/{path.relative_to(folder).as_posix()}": path for path in files}


def check_archive(folder, archive):
    from zipfile import ZipFile

    files = release_files(folder)
    with ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(files):
            raise ValueError("压缩包文件清单不符或有重名文件")
        for name, path in files.items():
            if z.read(name) != path.read_bytes():
                raise ValueError(f"压缩包与成果目录不同步，文件 {name}")
    return len(files)
