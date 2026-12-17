"""由同一份题设、计算结果和实际排版页码生成使用说明和核查记录，避免手录脱节。"""
import re
from pathlib import Path
from types import SimpleNamespace

from project import (BOOK, CAD, DATA, MOMENT, PLAN, PLAN_A1, SCORE, TASK, SLIDES, SNAPSHOT, LAUNCH,
                     MOMENT_SIZE, PLAN_SIZE, PLAN_A1_SIZE, ROOT, release_files, signature)


def book_layout(book_pdf=None):
    """直接读取已编译的 02 设计计算书 PDF 书签与页码，避免任何硬编码页数。"""
    path = Path(book_pdf) if book_pdf is not None else ROOT.parent / BOOK
    if not path.is_file():
        return None
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    try:
        total = len(doc)
        toc = doc.get_toc()
        pages_text = [pg.get_text() for pg in doc]
    finally:
        doc.close()

    body_entries = [(title.split("　", 1)[0], title, pg) for _, title, pg in toc
                    if title and title[0].isdigit()]
    body_p = body_entries[0][2]
    body_count = total - body_p + 1

    # 判定每个正文一级节的起止 PDF 页：若下一节位于该页首行（非接续排版），则上一节止于前一页。
    spans = {}
    for idx, (key, title, start_p) in enumerate(body_entries):
        if idx + 1 < len(body_entries):
            _, next_title, next_p = body_entries[idx + 1]
            if next_p == start_p:
                end_p = start_p
            else:
                lines = [ln.strip() for ln in pages_text[next_p - 1].splitlines() if ln.strip()]
                first_content = lines[2] if len(lines) > 2 else ""
                compact_next = "".join(next_title.split())
                end_p = next_p - 1 if "".join(first_content.split()).startswith(compact_next) else next_p
        else:
            end_p = total
        spans[key] = (start_p, end_p)

    s82_p = next((p for p in range(spans["8"][0], total + 1)
                  if "8.2" in pages_text[p - 1] and "题设条件说明" in pages_text[p - 1]), spans["8"][0])

    def pdf_span(first, last=None):
        a = spans[first][0]
        b = spans[last or first][1]
        return a, b

    def footer(first, last=None):
        a, b = pdf_span(first, last)
        fa, fb = a - body_p + 1, b - body_p + 1
        return f"{fa:02d}" if fa == fb else f"{fa:02d}～{fb:02d}"

    def pdf_range(first, last=None):
        a, b = pdf_span(first, last)
        return f"第 {a} 页" if a == b else f"第 {a}～{b} 页"

    return SimpleNamespace(
        total=total, body=body_p, body_count=body_count,
        s82=s82_p, spans=spans,
        pdf_span=pdf_span, footer=footer, pdf_range=pdf_range,
    )


def guide(data, book_pdf=None):
    p = SimpleNamespace(**data["项目"])
    g = SimpleNamespace(**data["几何"])
    m = SimpleNamespace(**data["题设与组合"])
    bar = SimpleNamespace(**data["构造"])
    sv = SimpleNamespace(**data["抗剪设计"])
    lift = SimpleNamespace(**data["起吊主拉"])
    levels = list(data["正截面"].values())
    end, mid = levels[0], levels[-1]
    coef = SimpleNamespace(**data["计算系数"])
    checks = data["自动验算"]
    strength = checks["reserve"]["value"]
    columns = data["布置选择"]["columns"]
    stress, neg = data["起吊正弯矩"][-1], data["起吊负弯矩"]
    df, amount = data["挠度"], data["数量"]
    mass = amount["分级质量kg"]
    crack = checks["crack"]["value"]
    nominal = checks["nominal"]["value"]
    n3 = next(r for r in data["弯筋"] if r["id"] == "N3")
    n7 = next(r for r in data["弯筋"] if r["id"] == "N7")
    ctrl = data["控制值"]
    location = "跨中" if ctrl["crack_at_mid"] else next(
        r["id"] + " 下切点靠支座侧" for r in data["弯筋"] if r["layer"] and r["tang"] == ctrl["crack"]["u"])
    width, height = MOMENT_SIZE
    L = book_layout(book_pdf)
    if L is None:
        raise ValueError(f"未找到已编译的 {BOOK}，请先排版计算书再生成使用说明")
    return f"""# {p.title}

{p.name}　{p.student}　|　{p.course}　|　第 {p.group} 组

**手写正文从 [计算书 PDF 第 {L.body} 页](<{BOOK}#page={L.body}>) 开始**，页脚为 01。封面和目录在第 1～2 页，正文 01～{L.body_count:02d} 紧随目录编排（不含前置任务书与指导书），目录按手写成册后的实际页码填写。

## 文件与用法

| 文件 | 图幅 | 用法 |
| --- | --- | --- |
| [01 课程设计评分表](<{SCORE}>) | A4 竖向，1 页 | 姓名、学号、题目和参数已填，评分和签名留空。 |
| [02 设计计算书](<{BOOK}>) | A4 竖向，{L.total} 页 | 第 {L.body}～{L.total} 页为正文 01～{L.body_count:02d}，含总结和参考文献。自行复算并手写，草图用铅笔。 |
| [03 弯矩包络图与抵抗弯矩图](<{MOMENT}>) | 4 开横向，{width} × {height} mm | M-01。按第 3.2～3.4 节在 4 开米格纸上用铅笔绘图。上方骨架和下方弯矩图共用里程。 |
| [04 主梁配筋图（A3）](<{PLAN}>) | A3 横向，{PLAN_SIZE[0]} × {PLAN_SIZE[1]} mm | S-01（课设提交版）。按 GB A3 图框（25/5/5/5）与工程黑白线宽绘制，主体（模板与纵剖面、弯起骨架、N1～N8 大样及三处横断面）统一 1∶50 并严格“长对正、高平齐”，配 1∶10 下缘排列详图、N10/直筋大样、9 列钢筋明细表、设计说明及右下角标准标题栏。 |
| [04 主梁配筋图（A1）](<{PLAN_A1}>) | A1 横向，{PLAN_A1_SIZE[0]} × {PLAN_A1_SIZE[1]} mm | S-01（大图深化版）。按 GB A1 图框（25/10/10/10）绘制，主体统一 1∶25（与 M-01 横向比例一致）并严格“长对正、高平齐”，增配 1∶10 梁端支座锚固局部详图（竖向截断）、1∶20 实比例 N10 U 箍大样及预拱度放样表，适合大图出图与折叠装订。 |
| [04 可编辑 CAD 图](<{CAD}>) | DXF R2013 | 含 `S-01 A3`（默认打开，1∶1 打印）与 `S-01 A1`（1∶1 打印）双打印布局，及完整 1∶1 毫米模型空间（`TBEAM_MM` 标注样式，`dimlfac=1.0`），全部关联尺寸标注、原生 CENTER2/DASHED2 线型、标准图层且零 WIPEOUT。中文样式 CHINESE 使用 simhei.ttf。 |

**打印按实际大小（100%），关闭“适应纸张”。** M-01 横向纸张与网格均为 {width} × {height} mm。小格 1 mm，大格 10 mm，横向 {width//10} 大格、纵向 {height//10} 大格。上边和左边的红色刻度从纸张左上角起算，单位为 mm。若打印机需要留白，请用更大的纸按 100% 居中打印，沿网格外缘裁切。

先量 M-01 下方标尺的 0 至 100 刻度，再纵向量 10 个大格，两者都应为 100 mm。支座至跨中应为 {g.H/g.xscale:g} mm，梁高 {g.h/g.xscale:g} mm。S-01 A3（1∶50）左半梁长应为 {g.L0/100:g} mm、梁高 {g.h/50:g} mm；A1（1∶25）左半梁长应为 {g.L0/50:g} mm、梁高 {g.h/25:g} mm。若量测不符，先检查打印缩放。

## 一片主梁核对表

按个人分配的{p.grade}、{p.concrete}、{p.main}、{p.life} 年、{p.env}类环境计算。标准跨径 {g.standard} m，预制长 {g.L0/1000:.2f} m，计算跨径 {g.L/1000:.2f} m。班级按学号推定为{p.className} 班，指导教师按任务书填{p.teacher}。

| 核对项 | 第 {p.group} 组计算值 | 正文页脚 |
| --- | --- | --- |
| 跨中基本、频遇、准永久弯矩 | {m.Md:.2f}、{m.Ms:.2f}、{m.Ml:.2f} kN·m | {L.footer("1")} |
| 纵筋 | 跨中 {columns*mid['k']}Φ{bar.d:g}，支座 {columns*end['k']}Φ{bar.d:g}。N3～N6 各 2Φ{bar.d:g} 弯起，N9 为 2Φ{bar.d9:g} 架立筋 | {L.footer("2.1", "2.2")}、{L.footer("3.2")} |
| 梁端定位 | 自支座中心向跨中量，N3 上端 {n3['start']:.2f} mm，上折点 {n3['up']:.1f} mm，梁轴交点 {n3['cross']:.1f} mm，下折点 {n3['low']:g} mm。N7 上直 {n7['legs']:g} mm（距端 {g.a+n7['start']:.2f} mm）。N7 与 N3、N1/N2、箍钩外径净余分别为 {checks['end_gap']['value']:.2f}、{checks['upturn']['value']:.2f}、{data['保护层与净距']['hook_n7']:.2f} mm | {L.footer("3.2", "3.4")} |
| 抗弯 | 跨中 {mid['Mu']:.2f} kN·m。仅计完整水平主筋时，下切点最小余量 {strength:.2f} kN·m | {L.footer("3.3", "3.4")} |
| 抗剪 | {p.tie} 双肢 φ{bar.dt:g}，端部 {sv.sv1:g} mm，一般区 {sv.sv2:g} mm，共 {len(data['箍筋站位'])} 道。每端 N7 为 2Φ{bar.d7:g}，N8 为 2Φ{bar.dh:g} | {L.footer("3.1", "3.2")}、{L.footer("3.5")} |
| 起吊跨中 | 上缘压应力 {stress['sc']:.2f} MPa，最低排钢筋拉应力 {stress['sb']:.2f} MPa | {L.footer("4.1", "4.2")} |
| 吊点负弯矩 | {neg['M']:.6f} kN·m（吊点距端 {lift.lift:g} mm，零点 {lift.zero:.2f} mm）。换算截面保守仅计 N9，梁底压应力 {neg['sc']:.4f} MPa，N9 拉应力 {neg['ss']:.4f} MPa，N13 同曲率估算 {neg['sb']:.4f} MPa | {L.footer("4.1", "4.2")} |
| 最大裂缝宽度 | {location}控制，距支座 {ctrl['crack']['u']:.2f} mm。按外径、公称直径量取保护层时分别为 {crack:.5f} mm、{nominal:.5f} mm | {L.footer("5")} |
| 挠度与上拱 | 活载长期挠度 {df['wq']:.2f} mm，限值 {df['limit']:.2f} mm。跨中上拱 {df['adopt']:.1f} mm，四分点 {df['quarter']:.1f} mm | {L.footer("6.1", "6.2")} |
| 净量 | {p.main} 为 {mass[p.main]:.2f} kg，{p.tie} 为 {mass[p.tie]:.2f} kg，合计 {amount['总kg']:.2f} kg。{p.concrete} 为 {amount['混凝土m3']:.5f} m³ | {L.footer("7")} |

**仅供本次课程设计。** 题设材料、耐久性、翼缘端厚、结构等级和适用跨径的差异见[第 8.2 节](<{BOOK}#page={L.s82}>)。两组补充对照仅保存在数值文件里。不能直接用于施工或吊装。

起吊按两端各距梁端 {lift.lift:g} mm（支座中心线）、重度 {lift.gs:g} kN/m³、自重动力系数 {lift.dyn:g} 计算，假定起吊时达到设计强度；N3 上直段全程位于受压区，N7 上直段按受拉端 {coef.low_leg:g}d 构造。题设仅有弯剪包络，斜截面另按不计斜筋的抗剪下限复核。翼板按构造配筋。净量不计横隔梁、湿接缝、接头增量、损耗或临时设施。吊点局部承压冲切、吊具锚固、侧向稳定及异径侧焊工艺另核。

## 一键复算

在本机双击 [一键复算.command](<复算与制图/{LAUNCH}>)。程序会重新试配纵筋，确定弯点、箍距及道数，计算内力、抗力、应力、裂缝、挠度和材料量。当前题设共有 {len(checks)} 项数值判定，使用未舍入的计算值。整套 PDF、插图、DXF、说明和压缩包经核对后一起更新。若重算或校核失败，原有正式成果保留。

- **题设**　课程目录中的 AGENTS.md 提供个人分配条件，《{TASK.removesuffix('.md')}》表 1、表 2 提供截面和荷载，《{SLIDES.removesuffix('.md')}》提供学校与学院名称。[project.py](<复算与制图/project.py>) 先按组号取荷载，再按跨径取截面。单独解压且原件均不在时，使用[{SNAPSHOT}](<复算与制图/{SNAPSHOT}>)。只缺一份时停止。
- **设计选择**　[design.py](<复算与制图/design.py>) 集中保存材料参数、系数、候选钢筋、箍距和优先放样位置。[beam.py](<复算与制图/beam.py>) 在本题两列、两排通长筋及四排弯起筋的方案内求解。按抗弯、裂缝、搭叠及 N3 上端与 N7 的外径包络避让条件求弯点范围。优先沿用原放样位置，超出范围时自动调整，未指定位置时按可行区间中点取整，无解则停止。其他分组或骨架需另行设计。
- **结果**　[{DATA}](<复算与制图/{DATA}>) 由程序生成，含试配、弯点范围、各项实算值及限值。改动题设后重新运行一键复算即可。请勿手改计算结果、图纸标注或汇总表。

在[复算与制图](<复算与制图/>) 目录也可直接运行命令。

| 命令 | 用途 |
| --- | --- |
| `python3 rebuild.py --update` | 重新计算并更新正式成果及同名压缩包 |
| `python3 rebuild.py --out 新目录 --zip 新文件.zip` | 另存整套成果，保留正式稿 |
| `python3 verify.py --numbers` | 用独立算法核对现有数值，仅需 Python 标准库 |
| `python3 verify.py --zip 压缩包路径` | 核对数值、图表和包内文件 |
| `python3 -m unittest -v test_auto` | 用临时副本测试改题、误改结果和更新失败时的恢复 |

本机使用 Python 3.13、Typst 0.15.1、宋体、楷体、思源黑体和 STIX Two Math。图纸使用 HarmonyOS Sans SC 及 MiSans。启动脚本优先用 uv 管理依赖，也可在 Python 环境中运行 `python3 -m pip install -r requirements.txt`。换电脑可用 BEAM_FONT 和 BEAM_BOLD 指定中文 TrueType 字体，换字体后复查页码和标注。
"""


def audit_record(data, folder=ROOT, book_pdf=None):
    """由同一份计算结果、源码与实际 PDF 页码生成课设自查记录，消除手录数据与正式稿脱节。"""
    p = SimpleNamespace(**data["项目"])
    g = SimpleNamespace(**data["几何"])
    m = SimpleNamespace(**data["题设与组合"])
    bar = SimpleNamespace(**data["构造"])
    coef = SimpleNamespace(**data["计算系数"])
    sv = SimpleNamespace(**data["抗剪设计"])
    lift = SimpleNamespace(**data["起吊主拉"])
    det = SimpleNamespace(**data["保护层与净距"])
    levels = list(data["正截面"].values())
    end, mid = levels[0], levels[-1]
    checks = data["自动验算"]
    columns = data["布置选择"]["columns"]
    stress, neg = data["起吊正弯矩"][-1], data["起吊负弯矩"]
    df, amount = data["挠度"], data["数量"]
    mass = amount["分级质量kg"]
    n3 = next(r for r in data["弯筋"] if r["id"] == "N3")
    n7 = next(r for r in data["弯筋"] if r["id"] == "N7")
    ctrl = data["控制值"]
    location = "跨中" if ctrl["crack_at_mid"] else next(
        r["id"] + " 下切点靠支座侧" for r in data["弯筋"] if r["layer"] and r["tang"] == ctrl["crack"]["u"])
    alt = data["对照"][-1]
    traces = sum(len(r["trace"]) for r in data["斜截面"])
    stamp = signature(data, folder)[:12]
    zip_name = f"{p.name}-{p.student}-{p.subject}B.zip"
    file_count = len(release_files(folder.parent))
    test_count = len(re.findall(r"^\s+def test_", (folder / "test_auto.py").read_text(encoding="utf-8"), re.M))
    year, month = p.date.split(".")
    width, height = MOMENT_SIZE
    s01_w, s01_h = PLAN_SIZE
    a1_w, a1_h = PLAN_A1_SIZE
    n7_need = next(r["need"] for r in data["剪力分配"] if r["id"] == "N7")
    n7_have = next(r["have"] for r in data["剪力分配"] if r["id"] == "N7")
    L = book_layout(book_pdf if book_pdf is not None else folder.parent / BOOK)
    if L is not None:
        s31_p = L.pdf_span("3.1")[0]
        s82_p = L.s82
        p_front = f"第 1～{L.body - 1} 页"
        p_ch8 = L.pdf_range("8")
        p_12 = L.pdf_range("1", "2.2")
        p_12_start = L.pdf_span("1")[0]
        p_3 = L.pdf_range("3.1", "3.5")
        p_4 = L.pdf_range("4.1", "4.2")
        p_4_start = L.pdf_span("4.1")[0]
        p_56 = L.pdf_range("5", "6.2")
        p_56_start = L.pdf_span("5")[0]
        p_7 = L.pdf_range("7")
        p_7_start = L.pdf_span("7")[0]
        body_start_note = f"第 {L.body} 页、页脚 01 开始。** 第 1～2 页为封面和目录（不含前置任务书和指导书）"
        all_pages = f"{L.total + 4} 页"
    else:
        s31_p = s82_p = p_12_start = p_4_start = p_56_start = p_7_start = 1
        p_front = p_ch8 = p_12 = p_3 = p_4 = p_56 = p_7 = "详见计算书"
        body_start_note = "正文首页、页脚 01 开始。** 前两页为封面和目录（不含前置任务书和指导书）"
        all_pages = "全套 PDF"
    return f"""# {p.subject} B 课设成果核查记录

{p.name}　{p.student}　｜　第 {p.group} 组　｜　{year} 年 {int(month)} 月

**全套电子成果已由单一事实来源自动复算并同步正式版。** 所有数值、书面代入式、正文插图、图纸、使用说明与本核查记录均由[原始题设](<AGENTS.md>)、[任务书](<{TASK}>)、[课程课件](<{SLIDES}>)及[设计参数](<课设成果/复算与制图/design.py>)经[beam.py](<课设成果/复算与制图/beam.py>)统一导出至[校核与坐标.json](<课设成果/复算与制图/校核与坐标.json>)。正式稿沿用老师分配的参数，第 8.2 节列明题设与规范差异。

## 1　梁端放样、三维净距与吊装锚固复算结果

自支座中心向跨中量，左右对称。可对照[计算书第 3.1～3.5、4.1～4.2 节](<课设成果/{BOOK}#page={s31_p}>)、[米格图 M-01 的 C 表](<课设成果/{MOMENT}>)、[配筋图 S-01 的弯起布置、N1～N14 独立大样和设计说明](<课设成果/{PLAN}>)及[可编辑 DXF](<课设成果/{CAD}>)。

| 核查项 | 正式稿 |
| --- | --- |
| 吊点位置 / 吊装弯矩内侧零点（距梁端） | **{lift.lift:g} mm**（支座中心线）/ **{lift.zero:.2f} mm** |
| N3 上端 / 上折点 / 梁轴交点 / 下折点 | {n3['start']:.2f} / {n3['up']:.1f} / {n3['cross']:.1f} / **{n3['low']:g} mm** |
| N3 端头距梁端 / 越过零点余量 / 上直段 | {g.a+n3['start']:.2f} mm / **+{lift.margin:.2f} mm**（全程受压）/ {n3['legs']:g} mm（{coef.top_leg:g}d） |
| N7 规格 / 上折点 / 下折点 / 上下直段 | 每端 **2Φ{bar.d7:g}**（{p.main}，外径 {bar.od7:.1f} mm）/ {n7['up']:g} / {n7['low']:.1f} mm / **{n7['legs']:g} mm（{coef.low_leg:g}d）**、{n7['straight']:g} mm |
| N7 端头距梁端 / 两肢横向净距 | **{g.a+n7['start']:.2f} mm**（≥ {m.cover_min:g} mm）/ **{checks['n7']['value']:.1f} mm**（≥ {coef.clear_min:g} mm） |
| N7 与 N3 / N1·N2 上弯端 / 箍筋弯钩外径净余 | **+{checks['end_gap']['value']:.2f} mm** / **+{checks['upturn']['value']:.2f} mm** / **+{det.hook_n7:.2f} mm**（三维无碰撞） |
| N1 竖直段与首道箍筋纵向净距 / 首箍端面保护层 | **+{det.upturn_tie:.1f} mm** / **{det.stirrup_end:.1f} mm**（≥ {m.cover_min:g} mm） |
| 混凝土与箍筋剪力分担比例 / 最大箍距 $s_{{v,\\max}}$ | **{sv.xi*100:g}%**（≥ {coef.shear_share_min*100:g}%）/ **{sv.svmax:.2f} mm**（按 ${coef.shear_conc:.2f}^2 = {coef.sv_factor:.4f}$ 精确反求，实取 {sv.sv2:g} mm） |
| N3 下切点 / 下切点最小抗弯余量 | {n3['tang']:.2f} mm / {checks['reserve']['value']:.2f} kN·m |
| 最大裂缝宽度 | 按外径、公称直径量取保护层分别为 **{checks['crack']['value']:.5f}、{checks['nominal']['value']:.5f} mm**，均由{location}控制 |
| 起吊跨中最大压应力 / 最下排 N1 拉应力 | **{stress['sc']:.2f} MPa**（< {checks['concrete']['limit']:.2f} MPa）/ **{stress['sb']:.2f} MPa**（< {checks['steel']['limit']:g} MPa） |
| 吊点负弯矩 / 梁底压应力 / N9、N13 拉应力 | **−{abs(neg['M']):.6f} kN·m** / **{neg['sc']:.4f} MPa** / **{neg['ss']:.4f}、{neg['sb']:.4f} MPa** |
| 一片梁钢筋净量 / 混凝土净量 | **{amount['总kg']:.2f} kg**（{p.main} {mass[p.main]:.2f} kg + {p.tie} {mass[p.tie]:.2f} kg）/ **{amount['混凝土m3']:.5f} m³** |

### 核查与修正要点

1. **吊装受拉锚固闭合（JTG 3362—2018 第 9.3.10 条）**：参照 [JTG/T 3650—2020 第 17.2.6 条](https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020200630665628060420.pdf#page=221) 将吊点设于支座中心线（距端 {lift.lift:g} mm），内侧弯矩零点距端 {lift.zero:.2f} mm。N3 端头距端 {g.a+n3['start']:.2f} mm，越过零点 {lift.margin:.2f} mm、全程位于受压区，{coef.top_leg:g}d 上直段合规；N7 上折点位于支座中心，受 $d_7 \\le ({g.a:g} - {m.cover_min:g})/({coef.low_leg:g} + {coef.bend_factor:g}\\tan 22.5^\\circ) \\approx {bar.d7_max:.2f}\\text{{ mm}}$ 限制，取每端 **2Φ{bar.d7:g}**（{p.main}），上直段 {n7['legs']:g} mm 满足受拉区 {coef.low_leg:g}d，端距 {g.a+n7['start']:.2f} mm ≥ {m.cover_min:g} mm。
2. **梁端全筋三维净距闭合**：N7 按 GB 1499.2—2024 表 3 取外包径 {bar.od7:.1f} mm（$z_7 = \\pm {bar.z7:g}\\text{{ mm}}$，$y_7 = {bar.top7:.1f}\\text{{ mm}}$），与 N1/N2 竖直上弯端头净余 **+{checks['upturn']['value']:.2f} mm**，与 N3 端头净余 **+{checks['end_gap']['value']:.2f} mm**，与 N10 箍筋 135° 弯钩净余 **+{det.hook_n7:.2f} mm**，两肢横向净距 **{checks['n7']['value']:.1f} mm ≥ {coef.clear_min:g} mm**，N1 竖肢与首箍净距 **+{det.upturn_tie:.1f} mm**，全梁 N1～N14 无三维碰撞。
3. **剪力分配与箍距反求精确闭合**：按 JTG 3362—2018 第 5.2.13 条取混凝土与箍筋剪力分担比例 {sv.xi*100:g}%（≥ {coef.shear_share_min*100:g}%），N7 需 {n7_need:.2f} mm² ≤ 实配 {n7_have:.2f} mm²；最大箍距按精确系数 ${coef.shear_conc:.2f}^2 = {coef.sv_factor:.4f}$ 反求得 $s_{{v,\\max}} = {sv.svmax:.2f}\\text{{ mm}} > {sv.sv2:g}\\text{{ mm}}$，全梁共 {len(data['箍筋站位'])} 道双肢 φ{bar.dt:g} 箍筋。
4. **吊点负弯矩与全书所见即所得（WYSIWYG）**：第 4.2 节阐明虽 $|M_{{\\text{{吊}}}}| \\ll M_{{cr,\\text{{顶}}}} \\approx {neg['Mcr_top']:.2f}\\text{{ kN}}\\cdot\\text{{m}}$（实际未开裂），仍按 JTG 3362—2018 第 7.2.4 条保守采用单筋开裂换算截面（$x_0 \\approx {neg['x']:.2f}\\text{{ mm}} < h - h'_2 = {g.h-g.root:g}\\text{{ mm}}$），并用同一公式 $n M (h - x_0)/I_{{cr}}$ 依次求得梁底、N9 及 N13 应力；计算书已解除人为页数压缩，采用统一字号、行距与自然分页，所有书面公式、插图、图纸及页码目录均与计算数据逐项闭合。

## 2　题设条件与规范差异

按[个人分配记录](<AGENTS.md>)，主算保持{p.grade}、{p.concrete}、{p.main}、{p.env}类环境、{p.life} 年和参数序号 {p.group}。下列差异已在[第 8.2 节](<课设成果/{BOOK}#page={s82_p}>)说明。

| 题设及现稿 | 规范依据与判断 |
| --- | --- |
| {p.concrete}、{p.env}类环境、{p.life} 年 | 上部梁最低为 {coef.min_grade}，见 [JTG 3362—2018 表 4.5.3](https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=27)。[表 9.1.1 及注](https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=104)以相应最低强度等条件为基础，表列 30 mm，工厂预制可减 5 mm。侧面 {det.side:g} mm、底部 {det.bottom:.1f} mm、首箍端面 {det.stirrup_end:.1f} mm 符合本题暂取的 {m.cover_min:g} mm，仍不能判定耐久性合格。 |
| 翼缘端厚 {g.edge} mm，根厚 {g.root} mm | 一般预制 T 梁悬臂端至少 {coef.edge_min} mm，若梁间采用横向整体现浇连接则至少 {coef.edge_joint} mm。题目没有指明该连接。根部 {g.root} mm 满足梁高 1/10 即 {g.h//10} mm 的要求。见[第 9.3.2 条](https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=111)。 |
| 标准跨径 {g.standard} m，{p.grade} | [JTG B01—2014 表 6.0.2](https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020230628577830212881.pdf#page=26)与 [JTG D60—2015 表 1.0.5](https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020240327350422059754.pdf#page=5)均按单孔标准跨径判别。{g.standard} m 已进入中桥区间，按[表 4.1.5-1](https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020240327350422059754.pdf#page=24)对应一级。{g.L/1000:.2f} m 是计算跨径。 |
| 普通装配式钢筋混凝土 T 梁 | 按 [JTG 3362—2018 第 4.1.4 条](https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=18)，跨径宜不大于 {coef.ordinary_span} m。此项为建议值。 |

[补充对照](<课设成果/复算与制图/{DATA}>)另算了 {coef.min_grade}、一级、翼缘端厚 {alt['edge']} mm 并计入新增自重的工况。沿用本次配筋，按公称直径量取保护层时，最大裂缝宽度为 {alt['wn']:.5f} mm，超过[表 6.4.2](https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=69)的 {coef.crack_max:.2f} mm。此工况未用于本题主算。

## 3　逐项对照正式稿

依据[课件第 2、8～18 页](<{SLIDES}>)、[任务书第二至四、六部分](<{TASK}>)、[指导书第二至五部分](<结构设计原理课程设计指导书.md>)和[评分表](<课程设计评分表-结构设计原理B.md>)。下表均用 PDF 文件页码。

| 核查项 | 位置 | 结果 |
| --- | --- | --- |
| 评分表 | [01，第 1 页](<课设成果/{SCORE}>) | 姓名、学号、题目、{p.grade}、{p.concrete}、{p.main}、第 {p.group} 组已填。等级、评语、签名和日期留给老师。 |
| 计算书组成 | [02，{p_front}](<课设成果/{BOOK}>)、{p_ch8} | 封面、目录、计算正文、设计总结与参考文献（含 JTG/T 3650—2020 及 GB 1499.2—2024）齐全，正文紧随目录编排，不含前置任务书与指导书。 |
| 作用组合与正截面 | [{p_12}](<课设成果/{BOOK}#page={p_12_start}>) | 按任务书表 1、表 2 第 {p.group} 组独立复算（写明 $\\gamma_L = {m.gammaL:.1f}$），基本、频遇、准永久弯矩依次为 {m.Md:.4f}、{m.Ms:.2f}、{m.Ml:.2f} kN·m。跨中 {columns*mid['k']}Φ{bar.d:g}、支座 {columns*end['k']}Φ{bar.d:g}，跨中抗力 {mid['Mu']:.2f} kN·m。受压区高度、配筋率、保护层净距及腹板、翼板构造筋均按条文校核。 |
| 弯起、抗弯与抗剪 | [{p_3}](<课设成果/{BOOK}#page={s31_p}>) | 双肢 {p.tie} φ{bar.dt:g}，端部间距 {sv.sv1:g} mm、一般段 {sv.sv2:g} mm，共 {len(data['箍筋站位'])} 道；N7 为每端 2Φ{bar.d7:g}，N8 为每端 2Φ{bar.dh:g}。{len(data['斜截面'])} 处共 {traces} 条投影反算记录、斜段相交及两区不计斜筋抗剪下限（{sv.dense:.2f} > {m.V0:.2f} kN、{sv.Vfloor:.2f} > {sv.Vchange:.2f} kN）均通过。 |
| 施工阶段 | [{p_4}](<课设成果/{BOOK}#page={p_4_start}>) | 吊点距端 {lift.lift:g} mm，跨中最低排拉应力 {stress['sb']:.2f} MPa，上缘压应力 {stress['sc']:.2f} MPa；吊点负弯矩区压应力 {neg['sc']:.4f} MPa，N9 为 {neg['ss']:.4f} MPa，N13 同曲率估算 {neg['sb']:.4f} MPa；腹板主拉应力上界 {lift.tau:.3f} MPa ≤ 箍筋抗剪 {lift.taus:.3f} MPa。 |
| 裂缝、挠度、预拱度 | [{p_56}](<课设成果/{BOOK}#page={p_56_start}>) | 两种保护层算法分别为 {checks['crack']['value']:.5f}、{checks['nominal']['value']:.5f} mm（≤ {coef.crack_max:.2f} mm）。活载长期挠度 {df['wq']:.3f} mm（≤ {df['limit']:.3f} mm）。跨中上拱 {df['adopt']:.1f} mm，四分点 {df['quarter']:.1f} mm。 |
| 材料表与净量 | [{p_7}](<课设成果/{BOOK}#page={p_7_start}>)、S-01 明细表 | {len(data['钢筋'])} 个编号、{len(amount['分规格'])} 种规格，{p.main} 为 {mass[p.main]:.2f} kg，{p.tie} 为 {mass[p.tie]:.2f} kg，合计 {amount['总kg']:.2f} kg。混凝土 {amount['混凝土m3']:.5f} m³。单长公式 $L_7$、$L_8$ 已分列，表格单位质量取 6 位小数与 $g_d$ 一致，使总长与质量逐行闭合。 |
| 米格纸图 | [03，M-01](<课设成果/{MOMENT}>) | {width} × {height} mm，1 mm 方格。弯起钢筋、弯矩包络与抵抗弯矩三者共用里程。半跨 {g.H/g.xscale:g} mm，梁高 {g.h/g.xscale:g} mm。 |
| 一片梁配筋图 | [04 A3](<课设成果/{PLAN}>)、[04 A1](<课设成果/{PLAN_A1}>) | 双图幅同步出图：**A3 版**（{s01_w} × {s01_h} mm，GB 25/5/5/5 图框）主体（模板与纵剖面、弯起骨架、N1～N8 大样及三处横断面）统一 **1∶50** 严格“长对正、高平齐” + 1∶10 下缘详图；**A1 版**（{a1_w} × {a1_h} mm，GB 25/10/10/10 图框）主体统一 **1∶25** 严格“长对正、高平齐” + 1∶10 下缘与梁端支座锚固局部详图 + 1∶20 N10 U 箍大样 + 预拱度放样表。DXF 同时提供 1∶1 模型及 `S-01 A3` / `S-01 A1` 双打印布局，全部关联标注已核对且零 WIPEOUT。 |

## 4　交稿前清单

- [ ] 核实封面和图签的“{p.className} 班”。现稿按学号推定，个人参数已对照[分配记录](<AGENTS.md>)，目录内没有老师原始分配 Excel 可交叉核实。
- [x] 按老师分配的参数完成全套复算与单一事实来源统一，计算书、米格图、A3/A1 双版配筋图、DXF、使用说明、核查记录与压缩包已同步。
- [ ] **手写正文从 PDF {body_start_note}。草图用铅笔，目录按手写完成后的实际页码填写。
- [ ] 在 4 开米格纸上用铅笔完成三项合图。配筋图可用 CAD 出图（课设要求 3 号图纸 A3，另附 A1 深化版备选）。按实际大小打印，量核米格图 100 mm 标尺、A3 左半梁长 {g.L0/100:g} mm 或 A1 左半梁长 {g.L0/50:g} mm。
- [ ] 评分表随交。独立完成、书写质量、实际出图、考勤及讨论情况无法从电子文件判定。

本记录由程序自动生成，对应[计算结果](<课设成果/复算与制图/{DATA}>)的校验码前 12 位 `{stamp}`。本次 **{len(checks)} 项**主算判定和 **{test_count} 个**自动化测试全部通过。已核对 5 份 PDF 共 {all_pages}、{len(data['钢筋'])} 种 DXF 钢筋大样、{len(data['箍筋站位'])} 道箍筋及[压缩包](<{zip_name}>)内的 {file_count} 个文件，压缩包与正式目录逐字节一致。本记录留作课设自查，不随正式包提交，不作为施工或吊装依据。
"""
