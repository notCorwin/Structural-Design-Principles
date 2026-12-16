"""由同一份题设和计算结果生成使用说明，避免再次手录表格与图纸数据。"""
from types import SimpleNamespace

from project import BOOK, CAD, DATA, MOMENT, PLAN, SCORE, TASK, MOMENT_SIZE, PLAN_SIZE


def guide(data):
    p = SimpleNamespace(**data["项目"])
    g = SimpleNamespace(**data["几何"])
    m = SimpleNamespace(**data["题设与组合"])
    bar = SimpleNamespace(**data["构造"])
    sv = SimpleNamespace(**data["抗剪设计"])
    lift = SimpleNamespace(**data["起吊主拉"])
    mid, end = data["正截面"]["6"], data["正截面"]["2"]
    strength = min(row["reserve"] for row in data["弯点检查"])
    stress, neg = data["起吊正弯矩"][-1], data["起吊负弯矩"]
    df, amount = data["挠度"], data["数量"]
    mass = amount["分级质量kg"]
    crack = max(row["w"] for row in data["裂缝"])
    nominal = max(row["nom"] for row in data["裂缝"])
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
| 纵筋 | 跨中 {2*mid['k']}Φ{bar.d:g}，支座 {2*end['k']}Φ{bar.d:g}。N3～N6 各 2Φ{bar.d:g} 弯起，N9 为 2Φ{bar.d9:g} 架立筋 | 02～03、05 |
| 抗弯 | 跨中 {mid['Mu']:.2f} kN·m。仅计完整水平主筋时，下切点最小余量 {strength:.2f} kN·m | 06～07 |
| 抗剪 | {p.tie} 双肢 φ{bar.dt:g}，端部 {sv.sv1:g} mm，一般区 {sv.sv2:g} mm，共 {len(data['箍筋站位'])} 道。N7、N8 每端各 2Φ{bar.dh:g} | 04～05、08 |
| 吊装 | 上缘压应力 {stress['sc']:.2f} MPa，最低排拉应力 {stress['sb']:.2f} MPa，吊点 N9 拉应力 {neg['ss']:.4f} MPa | 09～10 |
| 最大裂缝宽度 | 按主筋外径量取为 {crack:.5f} mm，按公称直径量取为 {nominal:.5f} mm | 11 |
| 挠度与上拱 | 活载长期挠度 {df['wq']:.2f} mm，限值 {g.L/600:.2f} mm。跨中上拱 {df['adopt']:.1f} mm，四分点 {df['quarter']:.1f} mm | 12～13 |
| 净量 | {p.main} 为 {mass[p.main]:.2f} kg，{p.tie} 为 {mass[p.tie]:.2f} kg，合计 {amount['总kg']:.2f} kg。{p.concrete} 为 {amount['混凝土m3']:.5f} m³ | 14 |

**仅供本次课程设计。** 题设材料、耐久性、翼缘端厚、结构等级和适用跨径的差异见[第 8.2 节](<{BOOK}#page=23>)。两组补充对照仅保存在数值文件里。不能直接用于施工或吊装。

起吊按两端各距梁端 {lift.lift:g} mm、重度 {lift.gs:g} kN/m³、自重动力系数 {lift.dyn:g} 计算，假定起吊时达到设计取值。题设仅有弯剪包络，斜截面另按不计斜筋的抗剪下限复核。翼板按构造配筋。净量不计横隔梁、湿接缝、接头增量、损耗或临时设施。

## 数据来源与复算

- 课程目录的 AGENTS.md 提供个人信息、分组和分配条件。《{TASK.removesuffix('.md')}》表 1、表 2 提供截面与荷载，指导教师及专业等取自同一任务书。评分表和前置资料依照课程原件排版。
- [project.py](<复算与制图/project.py>) 按组号选取荷载，再按跨径选截面。[beam.py](<复算与制图/beam.py>) 统一计算并生成[校核与坐标.json](<复算与制图/{DATA}>)。评分表、计算书、插图、M-01、S-01、DXF 和本说明都读取该文件。请从上游修改并整套重建。
- 解压后若没有上述两份原始文件，重建会使用数值文件中保存的“原始资料”。缺少其中一份、题设与结果过期或分配条件超出本方案范围时，校核会提示。请勿把本方案直接套用于其他分组。

在[复算与制图](<复算与制图/>) 目录运行以下命令。数值核对只用 Python 标准库。完整重建在同级新目录输出，并自动校验 PDF 和 DXF。

```sh
python3 verify.py --numbers
python3 -m pip install -r requirements.txt
python3 verify.py
python3 rebuild.py
```

重建时可用 `--out 新目录` 指定输出位置，另加 `--zip 新文件.zip` 可打包并逐文件核对。独立核验压缩包用 `python3 verify.py --zip 压缩包路径`。

本次使用 Python 3.13、Typst 0.15.1、宋体、楷体、思源黑体和 STIX Two Math。图纸使用 HarmonyOS Sans SC 及 MiSans。换电脑可用 BEAM_FONT 和 BEAM_BOLD 指定中文 TrueType 字体，换字体后复查页码和标注。
"""
