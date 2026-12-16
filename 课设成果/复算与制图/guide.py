"""由同一份题设和计算结果生成使用说明，避免再次手录表格与图纸数据。"""
from types import SimpleNamespace

from project import BOOK, CAD, DATA, MOMENT, PLAN, SCORE, TASK, SNAPSHOT, LAUNCH, MOMENT_SIZE, PLAN_SIZE


def guide(data):
    p = SimpleNamespace(**data["项目"])
    g = SimpleNamespace(**data["几何"])
    m = SimpleNamespace(**data["题设与组合"])
    bar = SimpleNamespace(**data["构造"])
    sv = SimpleNamespace(**data["抗剪设计"])
    lift = SimpleNamespace(**data["起吊主拉"])
    levels = list(data["正截面"].values())
    end, mid = levels[0], levels[-1]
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
    return f"""# {p.title}

{p.name}　{p.student}　|　{p.course}　|　第 {p.group} 组

**手写正文从 [计算书 PDF 第 9 页](<{BOOK}#page=9>) 开始**，页脚为 01。第 3～8 页（Ⅰ～Ⅵ）是任务书和指导书，装订时放在正文前。封面和目录在第 1～2 页，目录按手写成册后的实际页码填写。

## 文件与用法

| 文件 | 图幅 | 用法 |
| --- | --- | --- |
| [01 课程设计评分表](<{SCORE}>) | A4 竖向，1 页 | 姓名、学号、题目和参数已填，评分和签名留空。 |
| [02 设计计算书](<{BOOK}>) | A4 竖向，23 页 | 第 9～23 页为正文 01～15，含总结和参考文献。自行复算并手写，草图用铅笔。 |
| [03 弯矩包络图与抵抗弯矩图](<{MOMENT}>) | 4 开横向，{width} × {height} mm | M-01。按第 3.2～3.4 节在 4 开米格纸上用铅笔绘图。上方骨架和下方弯矩图共用里程。 |
| [04 主梁配筋图](<{PLAN}>) | A3 横向，{PLAN_SIZE[0]} × {PLAN_SIZE[1]} mm | S-01。允许 CAD 出图。钢筋明细按编号列出，对应计算书第 7 节按级别和直径汇总的净量。 |
| [04 可编辑 CAD 图](<{CAD}>) | DXF R2013 | 模型以 mm 为单位，按 1∶1 绘制。打印选 S-01 A3 布局，比例 1∶1。中文样式 CHINESE 使用 simhei.ttf。 |

**打印按实际大小（100%），关闭“适应纸张”。** M-01 横向纸张与网格均为 {width} × {height} mm。小格 1 mm，大格 10 mm，横向 {width//10} 大格、纵向 {height//10} 大格。上边和左边的红色刻度从纸张左上角起算，单位为 mm。若打印机需要留白，请用更大的纸按 100% 居中打印，沿网格外缘裁切。

先量 M-01 下方标尺的 0 至 100 刻度，再纵向量 10 个大格，两者都应为 100 mm。支座至跨中应为 {g.H/g.xscale:g} mm，梁高 {g.h/g.xscale:g} mm。S-01 模板图上的预制全长应为 {g.L0/100:g} mm。若量测不符，先检查打印缩放。

## 一片主梁核对表

按个人分配的{p.grade}、{p.concrete}、{p.main}、{p.life} 年、{p.env}类环境计算。标准跨径 {g.standard} m，预制长 {g.L0/1000:.2f} m，计算跨径 {g.L/1000:.2f} m。班级按学号推定为{p.className} 班，指导教师按任务书填{p.teacher}。

| 核对项 | 第 {p.group} 组计算值 | 正文页脚 |
| --- | --- | --- |
| 跨中基本、频遇、准永久弯矩 | {m.Md:.2f}、{m.Ms:.2f}、{m.Ml:.2f} kN·m | 01 |
| 纵筋 | 跨中 {columns*mid['k']}Φ{bar.d:g}，支座 {columns*end['k']}Φ{bar.d:g}。N3～N6 各 2Φ{bar.d:g} 弯起，N9 为 2Φ{bar.d9:g} 架立筋 | 02～03、05 |
| 梁端定位 | 自支座中心向跨中量，N3 上端 {n3['start']:.2f} mm，上折点 {n3['up']:.1f} mm，梁轴交点 {n3['cross']:.1f} mm，下折点 {n3['low']:g} mm。N7 上直 {n7['legs']:g} mm（距端 {g.a+n7['start']:.2f} mm）。N7 与 N3、N1/N2、箍钩外径净余分别为 {checks['end_gap']['value']:.2f}、{checks['upturn']['value']:.2f}、{data['保护层与净距']['hook_n7']:.2f} mm | 05～07 |
| 抗弯 | 跨中 {mid['Mu']:.2f} kN·m。仅计完整水平主筋时，下切点最小余量 {strength:.2f} kN·m | 06～07 |
| 抗剪 | {p.tie} 双肢 φ{bar.dt:g}，端部 {sv.sv1:g} mm，一般区 {sv.sv2:g} mm，共 {len(data['箍筋站位'])} 道。每端 N7 为 2Φ{bar.d7:g}，N8 为 2Φ{bar.dh:g} | 04～05、08 |
| 起吊跨中 | 上缘压应力 {stress['sc']:.2f} MPa，最低排钢筋拉应力 {stress['sb']:.2f} MPa | 09～10 |
| 吊点负弯矩 | {neg['M']:.6f} kN·m（吊点距端 {lift.lift:g} mm，零点 {lift.zero:.2f} mm）。换算截面保守仅计 N9，梁底压应力 {neg['sc']:.4f} MPa，N9 拉应力 {neg['ss']:.4f} MPa，N13 同曲率估算 {neg['sb']:.4f} MPa | 09～10 |
| 最大裂缝宽度 | {location}控制，距支座 {ctrl['crack']['u']:.2f} mm。按外径、公称直径量取保护层时分别为 {crack:.5f} mm、{nominal:.5f} mm | 11 |
| 挠度与上拱 | 活载长期挠度 {df['wq']:.2f} mm，限值 {df['limit']:.2f} mm。跨中上拱 {df['adopt']:.1f} mm，四分点 {df['quarter']:.1f} mm | 12～13 |
| 净量 | {p.main} 为 {mass[p.main]:.2f} kg，{p.tie} 为 {mass[p.tie]:.2f} kg，合计 {amount['总kg']:.2f} kg。{p.concrete} 为 {amount['混凝土m3']:.5f} m³ | 14 |

**仅供本次课程设计。** 题设材料、耐久性、翼缘端厚、结构等级和适用跨径的差异见[第 8.2 节](<{BOOK}#page=23>)。两组补充对照仅保存在数值文件里。不能直接用于施工或吊装。

起吊按两端各距梁端 {lift.lift:g} mm（支座中心线）、重度 {lift.gs:g} kN/m³、自重动力系数 {lift.dyn:g} 计算，假定起吊时达到设计强度；N3 上直段全程位于受压区，N7 上直段按受拉端 20d 构造。题设仅有弯剪包络，斜截面另按不计斜筋的抗剪下限复核。翼板按构造配筋。净量不计横隔梁、湿接缝、接头增量、损耗或临时设施。吊点局部承压冲切、吊具锚固、侧向稳定及异径侧焊工艺另核。

## 一键复算

在本机双击 [一键复算.command](<复算与制图/{LAUNCH}>)。程序会重新试配纵筋，确定弯点、箍距及道数，计算内力、抗力、应力、裂缝、挠度和材料量。当前题设共有 {len(checks)} 项数值判定，使用未舍入的计算值。整套 PDF、插图、DXF、说明和压缩包经核对后一起更新。若重算或校核失败，原有正式成果保留。

- **题设**　课程目录中的 AGENTS.md 提供个人分配条件，《{TASK.removesuffix('.md')}》表 1、表 2 提供截面和荷载。[project.py](<复算与制图/project.py>) 先按组号取荷载，再按跨径取截面。单独解压且两份原件均不在时，使用[{SNAPSHOT}](<复算与制图/{SNAPSHOT}>)。只缺一份时停止。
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
