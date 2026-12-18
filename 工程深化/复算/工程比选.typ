#import "工程版式.typ": *
#import "../../课设成果/复算与制图/参数.typ": code1,code2,code3,code4,code5,code6
#let cc=json("../../课设成果/复算与制图/校核与坐标.json")
#let au=cc.at("项目")
#let ca=cc.A
#let d=json("../数据/工程方案.json")
#let models=json("../数字交付/IFC回读结果.json")
#let cad=json("../数字交付/DXF回读结果.json")
#let checks=csv("../数据/E20-计算判据.csv")
#assert(checks.len()==d.nchecks+1 and checks.slice(1).all(r=>r.last()=="符合"))
#assert(models.at(1).pieces==d.bill.n and models.at(2).pieces==d.cross.n)
#let space=json("../独立复核/端区空间复核.json")
#let hot(name)=space.test.find(r=>r.case==name)
#let a=d.actions
#let f=d.flex
#let g=d.geo
#let s=d.sec
#let t=d.web
#let toe=d.toe
#let slab=d.slab
#let k=d.bearing
#let q=d.C50
#let z=d.endFE
#let st=d.sectional
#let i=d.inclined
#let w=d.crack
#let r=d.diaphragm
#let b=d.bill
#let cb=d.cross
#let n=d.node
#let l=d.lift
#let la=d.lateral
#let e=d.deflect
#let y=d.drying
#let a0=ca.f.sec.last()
#let cw=ca.f.widths.last()
#let sec=r.sections
#let code7="https://xxgk.mot.gov.cn/jigou/glj/202203/P020220328538769678827.pdf"
#let code8="https://xxgk.mot.gov.cn/jigou/glj/202108/P020240129349058736824.pdf"
#let code9="https://std.samr.gov.cn/hb/search/stdHBDetailed?id=8BBCBD84A6D25C1AE05397BE0A0AEE30"
#let catalog="https://xxgk.mot.gov.cn/jigou/glj/202607/P020260714390832074827.pdf"
#let mc="https://shop.fib-international.org/publications/model-code-2020"
#let sl="https://www.fhwa.dot.gov/bridge/preservation/docs/hif22052.pdf"
#let bs="https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/"
#let stbl="https://www.fhwa.dot.gov/bridge/pubs/nhi15044.pdf"
#let carb="https://link.springer.com/article/10.1617/s11527-025-02914-4"
#let epd="https://committee.iso.org/standard/61694.html"
#let picked(key)={
  let tag=if key in ("Ms","Msn") {"ms"} else if key in ("Ml","Mln") {"ml"} else {"uls"}
  d.trace.filter(r=>r.metric==key).sorted(key:r=>r.at(tag)).last()
}
#let winner=picked("Md")
#set document(title:"20 m 钢筋混凝土简支 T 梁｜工程比选与构造验证",author:au.name,description:"内梁、湿接缝与横隔梁接口的方案设计和试验条件")
#show: publication.with(au,"工程比选")
#let title0="钢筋混凝土简支 T 梁"
#block(width:100%)[
 #words(au.school+"　"+au.department,sz:11pt,c:head,bold:true)
 #h(1fr)
 #words("桥梁工程　/　设计研究",sz:10.2pt,c:muted)
 #v(4mm)
 #line(length:100%,stroke:1.2pt+head)
 #v(12mm)
 #words("20 m　"+title0,sz:25pt,bold:true)
 #v(4mm)
 #words("工程比选与构造验证",sz:22pt,c:pine,bold:true)
 #v(5.4mm)
 #words("内梁　　桥面湿接缝　　横隔梁　　支承及施工阶段",sz:11pt,c:muted)
]
#v(13mm)
#pic("F01-梁端轴测","梁端钢筋剖开轴测图，混凝土切去一段，显露闭合箍、横隔弦筋与交错 U 筋。")
#v(1fr)
#line(length:100%,stroke:.7pt+div)
#v(2mm)
#grid(columns:(1fr,1fr),gutter:8mm,
 [#words(au.name+"　"+au.student,sz:12pt,bold:true)#v(2mm)#words(au.className,sz:10pt,c:muted)],
 align(right)[#words("结构设计原理 B　·　拓展研究",sz:10.8pt,bold:true)#v(2mm)#words(au.date+"　　方案评审版",sz:10pt,c:muted)])
#v(5mm)
#words("本册在第 2 组课程设计之外，另设桥面、支承及施工条件。仅供方案比选、复算和首件试验策划。",sz:9.2pt,c:rust)
#pagebreak()
#words("阅读索引",sz:18pt,bold:true)
#v(2mm)
#guide[正文采用 PDF 实际页码。点击标题可跳转。工程图按图号查找，数据表按 E 加两位数字查找。]
#context {
 let topics=query(heading.where(level:1))
 let mid=calc.ceil(topics.len()/2)
 let column(items)={
   for t in items{
    let pos=t.location()
    let serial=counter(heading).at(pos).first()
    link(pos,block(width:100%,height:9.55mm,above:0pt,below:0pt)[
     #words(two(serial),sz:9.3pt,c:pine,bold:true)
     #h(1.2mm)
     #words(t.body,sz:9.6pt)
     #h(1fr)
     #words(two(pos.page()),sz:9.5pt,c:muted)
    ])
   }
 }
 grid(columns:(1fr,1fr),gutter:10mm,column(topics.slice(0,mid)),column(topics.slice(mid)))
}
#part[会审图　/　点击表内任一行转到原图]
#tb((18%,41%,41%),(
 ("图号","会审图内容","对应的检查资料"),
 ("E-01","总体布置及施工阶段","支承反力、施工稳定与标高"),
 ("E-02","内梁横断面及梁端骨架","E1～E13 钢筋、端部锚固"),
 ("E-03","湿接缝与穿筋孔定位","E12～E15、E19 空间及孔位表"),
 ("E-04","横隔梁及端锚接口","D1～D3 钢筋、E24～E29 复核"),
))
#ref[本册各设计值均取未舍入数据运算。C 表示课程单梁，E 表示工程内梁及一侧整缝，D 表示全幅三道横隔梁组件。]

#pg[推荐截面与使用边界]
#call[在本册假定的直线正交桥上，建议将梁高 #d.h mm、腹板宽 #d.b mm、板厚 #d.t mm 的预制内梁作为下一轮足尺试验对象。裂缝与构造控制截面选择，正截面抗弯抗力尚有 #pc(f.Mu/a.Md - 1) 的计算余量。]
#part[1.1　先看决定选型的四项结果]
#tb((30%,24%,24%,22%),(
  ("指标","本次结果","限值或需求","判断"),
  ("正弯矩抗力 / kN·m",num(f.Mu),num(a.Md),"满足"),
  ("最大正弯裂缝 / mm",val(w.w,4),"0.1600","接近目标"),
  ("联合不利裂缝 / mm",val(d.choice.w_plus,4),"0.1800","满足"),
  ("全裂活载挠度 / mm",num(e.fullq),num(e.lim),"满足"),
),focus:2)
以 #d.attempted 种截面和配筋组合初筛，#d.options.len() 种满足所列约束。按同一内梁带的混凝土毛量从小到大排序，首选截面的预制毛体积为 #num(b.vpc) m³。按 27 kN/m³ 试算，单片起运质量 #num(d.choice.weight) t。运输路线不能容纳 #num(d.length) m 长、1.90 m 高的构件时，先改变施工方案再定截面。
#part[1.2　哪些条件会推翻选择]
#tb((25%,40%,35%),(
 ("条件","本版依赖","变更后的动作"),
 ("桥址及用途","微冻、无盐、中度饱水，直桥","有盐、斜交或交通变化时重建作用及耐久性模型"),
 ("场地与供应","通长钢材、双端兜底、桥外穿筋","无直线作业区时改做接头方案并复验疲劳"),
 ("力的传递","湿接缝整体连接，孔道密实，端锚全强传力","有效刚度、界面或端锚未验证时，暂停使用相应构造"),
 ("运营保障","排水通畅，支座可检查和更换","落实检修通道与更换顶升专项设计"),
),al:(left,left,left))
#call([本册完成内梁和关键接口的方案计算。桥址勘察、下部结构、边梁详设、抗震抗风与车辆碰撞、端锚产品试验、施工专项和审签仍未完成。不得据此下料、架设或开放交通。],bad:true)
#part[1.3　使用顺序]
先核实桥址环境与支承条件，再用荷载和位置记录复核选型。重点看第 10、16、19、20 节的裂缝、临时支承、横隔梁和预留孔。涉及封闭的部位，须在下道工序前留存原始证据。
#ref[计算筛查共 #d.nchecks 项，见 E20。其中特别标明的研究目标高于本册选定的最低条件。检验记录尚待实测。]

#pg[课程单梁与工程内梁的分界]
#part[2.1　第 2 组单梁保留的设计依据]
课程设计采用 #au.grade 安全等级、#au.concrete 混凝土、#au.main 主筋及 #au.tie 箍筋，环境类别 #au.env，设计使用年限 #au.life 年。内梁计算跨径 #val(cc.g.L/1000,2) m。钢筋按两片六层焊接骨架制作，焊位、弯起、抵抗弯矩图和手绘坐标均按 C 方案查阅。
#tb((32%,31%,37%),(
 ("课程设计复核","计算结果","意义"),
 ("正截面 / kN·m",num(a0.Mu)+" ≥ "+num(ca.p.Md),"压区深 "+num(a0.x)+" mm"),
 ("斜截面抗剪 / kN",num(ca.s.lower.first().cap)+" ≥ "+num(ca.p.V0),"下界不计弯起钢筋"),
 ("斜截面抗弯 / kN·m","最小余量 "+num(ca.j.margin),"按实际穿越箍筋计入"),
 ("裂缝宽度 / mm",val(cw.w,4)+" ≤ 0.2000","联合扰动 "+val(cw.plus5,4)),
 ("活载长期挠度 / mm",num(ca.w.wq)+" ≤ "+num(ca.w.limit),"跨中预拱 "+val(ca.w.adopt,1)+" mm"),
))
#pic("F17-截面比较","同尺度下的课程单梁与工程内梁。工程内梁两侧浅色为各半道后浇缝。")
#part[2.2　实物应检查的窄处]
#let cp=ca.spatial
按钢筋外包直径，C 方案将 #cp.parallel.lines 段直线按空间方向分组，检查 #cp.parallel.cases 对轴向重合的组合。设计焊接接触另列。最小非贴焊平行净距 #val(cp.parallel.gap,3) mm，粗集料选 5～10 mm 单粒级。净距合计再损失 2 mm 后约为 #val(cp.parallel.gap - 2,3) mm。
#call([焊缝试拼包络至邻筋的最小保守余隙只有 #val(cp.weld.net,3) mm。它不能直接作为加工允许偏差。须先做同材同径弯焊试件、复套箍、量规试插和足尺试浇。],bad:true)
#part[2.3　工程方案重新建立荷载]
E 方案采用另设的六梁桥、#val(d.span,2) m 支承跨径、C50 自密实混凝土和一级安全等级。桥面作用由梁格计算。两套方案的作用、尺寸与安全等级均不同，混凝土和用钢量不能相减后宣称节材或减碳。课程提交材料始终只取 C 方案。
#guide[对 C 方案应重点检查近端箍筋、下弯焊位及端模内的净空。对 E 方案先查吊装与压浆，二者均要核实现场适用的环境分级。各方案的验收记录须分件保存。]
#ref[课程计算书及图号 M-01、S-01、S-02。几何证据见 C 焊位与母筋表、逐根轴线表。全桥设计另按 #src(code1,"JTG 3362") 和 #src(code2,"JTG D60") 建模。]

#pg[桥面分配与设计条件]
#pic("F02-体系","桥面横断面、六片梁、两道人行道和正弯矩控制车位。")
#part[3.1　桥面宽度与纵向分段]
按一级公路单幅同向两车道、直线正交、标准跨径 20 m 的中桥试算。行车道宽 8.50 m，向两侧各接防撞设施 0.45 m、人行道 1.50 m 和外栏 0.10 m。六条主梁轴线的全幅坐标从 −5.25 m 起，每隔 2.10 m 一道。利用横向对称，比较 G2、G3 及其镜像。边梁只参加体系计算。
#tb((26%,30%,44%),(
 ("项目","采用值","对计算的影响"),
 ("梁体全长 / 支距","19.96 / 18.84 m","两端悬臂各 0.56 m，保留负弯矩"),
 ("内梁 / 边梁预制翼宽","1540 / 1820 mm","边梁外缘伸至桥侧，内梁分担整缝"),
 ("五道湿接缝","560 × 280 mm","预制、整体两阶段分开计刚度"),
 ("三排横隔梁","320 × 1250 mm","净格 1680 mm，梁肋体积只计一次"),
 ("结构服役目标","主体 100 年","支座和伸缩装置按 15 年级考虑更换"),
),al:(left,center,left))
#part[3.2　材料与坐标]
普通 HRB400 的 $f_(s d)=330$ MPa，$E_s=200000$ MPa。C50 取 $f_(c d)=22.4$、$f_(t d)=1.83$、$f_(c k)=32.4$、$f_(t k)=2.65$ MPa。考虑引气，$E_c=0.95 times 34500=32775$ MPa，$G=0.4 E_c$。弹性参数仍需同条件试验确认。
#guide[梁局部坐标 u 自左支点向右，y 自板顶向下，z 从腹板中心向 G6。图中两条车道是本次控制荷位之一，橙色标记不代表实际车道划线。]
支座、横隔梁及钢筋定位均采用水平基准。铺装厚度按 100 mm 的等效恒载考虑。纵横坡、调平和排水应随实际线形重新确定。
#ref[#src(code3,"JTG B01")　#src(code6,"JTG 2120 表 3.4.2")　#src(code2,"JTG D60 §3、§4")　#src(code1,"JTG 3362 §3、§9")　｜　E-01]

#pg[永久作用与可变作用]
#part[4.1　形成横向联系前后的恒载]
按预制混凝土、湿接缝与横隔梁毛体积取重，等效容重 #val(d.rc,0) kN/m³，包含钢材影响。内梁预制宽度用于吊装阶段。浇筑接缝及横隔梁时，预制梁独立承担湿重。成桥后铺装和附属设施按桥面横向位置加载。
$
 A_("pc") &= b (h-t) + b_("pc") t \
           &= 0.42 (1.90 - 0.28) + 1.54 times 0.28 = #val(d.pre.first(),4) " m"^2 , \
 g_1 &= 27 (A_("pc") + 0.56 times 0.28) = #val(d.dead,4) " kN/m" , \
 P_("横隔") &= 27 times 0.32 times 1.25 times 1.68 = #val(d.point,3) " kN" .
$
每个内梁支承线分担一个净格的横隔梁湿重，边梁分半格。每排横隔梁另在两外侧各留 2 kN 给端板及防护。铺装按全宽 2.40 kN/m²。每侧防撞设施、步道构造、外栏依次在距桥轴 4.475、5.450、6.250 m 处施加 8、3、1 kN/m。全幅重力 #num(d.modal.weight) kN，与集中质量求和相符。
#part[4.2　公路Ⅰ级与人群]
#tb((24%,32%,44%),(
 ("模型","取值","用途及限制"),
 ("车道荷载","10.5 kN/m，"+num(d.pk)+" kN","主梁、横隔梁。剪力与支反力的集中项乘 1.2"),
 ("车辆荷载","五轴合计 550 kN","板采用 70 kN 后轮，横隔梁另作整车核对"),
 ("人群","3.00 × 1.15 = 3.45 kPa","两侧步道分别在不利区段加载"),
 ("冲击系数","主梁 "+num(d.mu)+"，桥面板 0.30","频遇、准永久组合不计冲击"),
),al:(left,center,left))
#part[4.3　组合规则]
主梁基本组合取 $gamma_0=1.1$。对选定方向，一、二期恒载各按不利 1.2、有利 1.0。汽车含冲击与人群均作为主导作用轮换，分别乘 1.4 和 $1.4 times 0.75$，取大值。频遇值为恒载加 $0.7 Q_"车"+0.4 Q_"人"$，准永久值为恒载加 $0.4 (Q_"车"+Q_"人")$。
#part[4.4　一个可独立核对的永久作用总量]
#let bg=d.dead*d.length*6
#let bd=d.point*15
#let bp=2.4*d.width*d.length
#let ba=2*(8+3+1)*d.length+2*3*2
#assert(calc.abs(bg+bd+bp+ba - d.modal.weight)<.001)
#tb((22%,20%,19%,21%,18%),(
 ("六片含接缝","横隔梁","铺装","设施及端板","合计 kN"),
 (num(bg),num(bd),num(bp),num(ba),num(d.modal.weight))
),pad:4pt)
#guide[按水平投影统计面积，边梁外侧各多出的半缝与内侧共分的一道接缝合计，折算全幅仍为六个 2.10 m 梁带。梁端外伸计入自重。]
#ref[#src(code2,"JTG D60 §4.1～4.3")　#src(code6,"JTG 2120 作用组合")　｜　E02、E03、E11。气温、制动与施工工况在后文分别复核。]

#pg[梁格模型与移动荷载]
#part[5.1　节点和刚度]
纵桥向各梁按 Euler–Bernoulli 梁建模，节点保留竖向位移和两个方向的斜率。纵向弯曲采用全宽 #val(d.spacing,2) m T 形截面，形心距顶 #num(d.full.at(1)*1000) mm，惯性矩 #val(d.full.last(),6) m⁴。横向按节点分担的板带宽度建单元，在三排横隔梁处并入板底矩形梁的弯扭刚度，不计截面偏心产生的附加刚度。
$
 I_z &= (Delta u t^3 + b_d h_d^3)/12, quad
 J_u = J_("腹") + (2.10 t^3)/6, quad
 J_z = J_d + (Delta u t^3)/6 .
$
其中 $J_d$ 和 $J_("腹")$ 用矩形 Saint-Venant 级数。无横隔梁处 $b_d=0$、$J_d=0$。板扭转刚度沿纵、横两个方向各分一半。支点只约束竖向，另用 3 组竖向弹簧比较支承柔度。荷载按预制梁独立承重和全幅共同工作分阶段计入。
#pic("F05-车道扫查","基准梁格下，横移一条车道对两片内梁跨中作用效应的影响。")
#part[5.2　逐个切口搜索不利位置]
对每个切口的内力向量 $c$，解 $K^T lambda=c$，单位荷载 $p$ 的效应为 $lambda^T p$。轮迹横向采用三次形函数，外挑段按力与力矩等效。沿桥向把同号影响线的面积与峰值分别乘均布项、集中项。同一车道两轮相隔 1.80 m，中心在 ±2.85 m 范围内以 25 mm 步长移动。
#call[单车道乘 1.20。两车道中心至少相隔 3.10 m，集中项可沿纵向各取不利位置。图上单条曲线未乘 1.20 和冲击系数。支点、横隔梁与切口两侧都保留单侧极限。]
#ref[六条主梁，支点间 160 段，两端另设悬臂节点。E06 为逐切口效应，E18 为单车道横向扫描。车辆模型与车道模型分别取包络。]

#pg[平衡、收敛与偏位]
#part[6.1　不依赖钢筋和材料强度的检查]
对同一单位竖力，六梁左右反力和分别应为 $1-x/L$ 与 $x/L$，六梁跨中弯矩和应为 $min(x,L-x)/2$。还要检查四分点剪力突变、横向镜像及全桥力矩。上述检验含落在两端悬臂与翼缘外侧的力。基准和加密组的最大数值残差为 #val(d.numerr,8)。
#part[6.2　先改变纵向网格，再加密车道位置]
#tb((12%,17%,18%,17%,17%,19%),(
 ("分段","横步 / mm","M / kN·m","V / kN","T / kN·m","R / kN"),
 ..d.conv.map(j=>(j.n,val(1000*j.dz,1),num(j.Md),num(j.V),num(j.T),num(j.R)))
),focus:6)
#let coarse=d.conv.at(2)
#let fine=d.conv.last()
上表为刚支承基准模型，未加研究性放大系数。由 160 段、50 mm 至 320 段、12.5 mm，正弯矩绝对变化 #num(calc.abs(fine.Md - coarse.Md)) kN·m。剪力与扭矩的相对变化分别为 #pc(calc.abs(fine.V/coarse.V - 1),n:2) 和 #pc(calc.abs(fine.T/coarse.T - 1),n:2)。切口增密还会改变采到的极值，固定切口结果另列于 E05。
#part[6.3　刚度与横隔梁偏位]
基本组之外分别改变横梁刚度、纵梁开裂、扭转折减、横向分荷和同步折减，配合刚支点与三组弹簧，共 #d.sens.len() 组。横向软化组的横向弯曲乘 0.25，扭转再乘 0.30。另设纵向弯曲乘 0.45、扭转乘 0.20 的开裂组。在总包络上，正弯矩乘 1.03，负弯矩、剪力和最大反力乘 1.05，扭矩乘 1.10。
#call[实际中横隔梁轴线 u = 9428 mm。把中心节点分别移至跨中两侧 8 mm，按 #d.offset.n 个算例复算。主梁正弯矩变化 #pc(calc.abs(d.offset.changes.Md),n:3)，未放大的效应最大占原设计包络 #pc(d.offset.util)。此项复核仅覆盖所列模型。]
#ref[数据 E02、E05、E30、E31。调整系数用于覆盖本次离散与位置误差，未改变规范规定的分项系数，亦不代表统计可靠指标。]

#pg[控制车位与设计包络]
#pic("F04-弯剪扭","主梁支点至跨中正弯矩、剪力和扭矩包络。")
#let ctrl=(("Md","正弯"),("Mn","负弯"),("Ms","频遇"),("Ml","准永久"),("V","剪力"),("T","扭矩"),("R","支反力"))
#tb((14%,11%,14%,24%,20%,17%),(
 ("效应","梁线","u / m","控制组","车道中心 / m","设计值"),
 ..ctrl.map(pair=>{
    let x=picked(pair.at(0))
    (pair.at(1),"G"+str(x.j),val(x.x,3),x.case,x.z.map(t=>val(t,3)).join("，"),num(a.at(pair.at(0))))
 })
),pad:3.2pt,sz:9.1pt,focus:1)
#guide[表中弯矩与扭矩单位为 kN·m，剪力与反力为 kN。负向按绝对值列出。曲线从支点画起，端悬臂的扭矩峰值见表。]
#part[7.1　按正弯矩控制行回代]
#let m=winner
$ M_d &= 1.03 times 1.1 [1.2 G + 1.4 (1 + mu) Q_"车" + 1.05 Q_"人"] \
      &= 1.133 [1.2 times #num(m.dead) + 1.89 times #num(m.car) + 1.05 times #num(m.walk)] \
      &= #num(a.Md) " kN·m" . $
集中项位于 #m.xp.map(u=>val(u,5)).dedup().join("、") m。均布与集中项的效应分别为 #num(m.udl)、#num(m.point) kN·m。基本、频遇和准永久组合分别搜索。剪扭先按两个峰值合并，再按同一单元分配箍筋。不同效应的峰值不一定来自同一车位。
#ref[E03 为各组合的梁号、车位及分项，E04 为半跨曲线，E06 保留两侧切口和正负方向。横隔梁在同一车位的内力另见第 19 节。]


#pg[截面初筛与复选]
#part[8.1　先排除不能同时满足条件的组合]
梁高从 1700 到 2200 mm 每次加 50 mm，腹板宽度选 400、420、440 mm。主筋直径在 28、32 mm 中选，层数 3～5，每层 4 根。预制翼宽和板厚固定。首轮在 80 段、50 mm 横步及 8 种刚支承模型上筛查，仅对最小毛体积的入围项细化布筋及弹性支承。
#pic("F03-选型","198 组组合的混凝土毛量及计算裂缝宽度。相同截面按钢筋直径和层数分列点位。")
#tb((20%,13%,17%,16%,17%,17%),(
 ("梁高 × 腹宽","质量 / t","毛量 / m³","抗弯倍数","裂缝 / mm","扰动 / mm"),
 ..d.options.map(t=>(str(t.h)+" × "+str(t.b),num(t.weight),val(t.volume,3),val(t.reserve,3),val(t.w,4),val(t.w_plus,4)))
),focus:1,pad:4pt)
#guide[每行均为五层，每层 4Φ32。质量指单片起运值。毛量包括本梁、一道整缝和三格横隔梁，用于比较方案。]
#part[8.2　入围门槛与取舍]
正弯矩抗力至少为需求的 1.15 倍，抗剪与分区抗扭至少保留 10%，单片起运不超过 70 t。几何门槛包括主筋净距 44 mm、名义外皮保护层 45 mm，并检查箍筋率和腹板宽度。裂缝按原状 0.16 mm、联合扰动 0.18 mm 控制。
#call[选用 #d.h × #d.b mm。精算后最大正弯裂缝 #val(w.w,4) mm，仍满足初筛目标。若试验或设计条件改变，先复算入围项，再决定是否加高。此比较不覆盖预应力梁、其他材料或全桥经济最优解。]
#ref[E01 逐行列出淘汰原因。首轮指标用于排序，后文全部采用选定截面的加密结果。控制值与规范限值分列。]

#pg[抗弯承载力与端部锚固]
#part[9.1　主梁正弯与端部负弯]
跨中只计 E1 的 20 根 Φ32。五层中心距梁顶依次为 #d.perimeter.main.rev().map(str).join("、") mm，取 $h_0=#val(f.h0,1)$ mm。压区只用预制宽度 1540 mm，忽略湿接缝和其他受压钢筋的有利贡献。
$
 A_s &= 20 times pi 32^2 / 4 = #num(f.As) " mm"^2 , \
 x &= (f_(s d) A_s)/(f_(c d) b'_f)
    = (330 times #num(f.As))/(22.4 times 1540) = #num(f.x) " mm" , \
 M_u &= 10^(-6) f_(s d) A_s (h_0-x/2) \
     &= 10^(-6) times 330 times #num(f.As) times (#val(f.h0,1) - #num(f.x)/2) \
     &= #num(f.Mu) " kN·m" > #num(a.Md) " kN·m" .
$
压区未越过 280 mm 板底。按极限压应变 0.0033、等效压区系数 0.80 逐层求平衡，最小钢筋拉应力达到 #val(st.ultimate.minsig,0) MPa，分层结果与上式相符。负弯只取 E11 的 11Φ16 和 420 mm 腹板。
#tb((20%,14%,17%,15%,17%,17%),(
 ("受拉侧","配筋率","h₀ / mm","x / h₀","需求 / kN·m","抗力 / kN·m"),
 ("梁底主筋",pc(f.rho,n:3),val(f.h0,1),val(f.x/f.h0,3),num(a.Md),num(f.Mu)),
 ("梁顶 E11",pc(d.neg.rho,n:3),val(d.neg.h0,1),val(d.neg.x/d.neg.h0,3),num(a.Mn),num(d.neg.Mu))
))
#part[9.2　支点与横隔梁内缘分别量长]
E1 全部通长并伸出支点 365 mm，大于 10d = 320 mm。支点内 595 mm 处可得完整 30d。最下层另配 E2、E3，外角 E2 伸出支点 430 mm 后向上弯，扎至 E4 角筋。全长供货无法实现时须重新布置接头及复核疲劳。
#call[端横隔梁内缘 u = −16 mm。从该面量起，E2 弯端投影 414 ≥ 400 mm，E3、E4、E10、E12 直端 487 ≥ 480 mm，E6 为 344 ≥ 240 mm。7 mm 是最小计算余长。端横隔梁内的扭矩输入和局部粘结另作节点验证。]
#let ebars=csv("../数字交付/E-逐根钢筋.csv",row-type:dictionary)
#let ebar(q)=ebars.find(e=>e.mark==q)
#let side=d.perimeter.side
#let through=(side+d.perimeter.main).sorted()
#let dymax(s)=calc.max(..range(1,s.len()).map(j=>s.at(j)-s.at(j - 1)))
#assert(dymax(through)==d.perimeter.side_pitch)
#part[9.3　侧面纵筋与端弯连接]
每侧 E6 从梁顶下 #val(side.at(1),0) 至 #val(side.at(-3),0) mm 按 100 mm 排列，支点附近另加 #d.perimeter.me 根 E7。进入主筋区后，#val(side.at(-2),0) mm 处再设 E6。两侧 E6 合计占腹板毛面积 #pc(d.perimeter.waist,n:3)。按 E4、E6、外列 E1 和 E2 排序，支点至跨中的最大竖向间距为 #val(dymax(through),0) mm。抗扭不计 E1，最大竖距 #val(d.perimeter.web_projection,0) mm，计入横向错位后中心距 #num(d.perimeter.web_max) mm。

从支点向跨内一倍梁高，E5 最大间距 #val(d.perimeter.zone_pitch,0) mm。三道横隔梁六个交接面至最近 E5 轴线的距离为 #val(calc.min(..d.perimeter.joint_offsets),0)～#val(calc.max(..d.perimeter.joint_offsets),0) mm。端外首档另核，见第 11、25 节。
#v(3pt)
#guide[E2 上弯端与 E4 外角纵筋的外包净隙为 #val(g.pairs.find(r=>r.pair=="E2/E4").gap,1) mm。用样筋试绑，逐端核查连接、弯折起点和钢筋外肋，固定后再复测。]
#ref[#src(code1,"JTG 3362 §5.1、§5.2、§9.1.4、§9.3.7、§9.3.9、§9.3.12～13")　｜　E-02。配筋率下限 #pc(f.rho_min,n:3)，受压区相对高度上限 0.53。]

#pg[裂缝宽度与施工偏差]
#part[10.1　频遇作用控制的梁底裂缝]
按钢筋混凝土受弯构件计算，带肋钢筋取 1.0。E1 采用绑扎成笼，直径不乘焊接骨架系数。受力性质系数对主梁取 1.0，对桥面板取 1.15。主筋等效直径 32 mm，保护层参数按式取至 50 mm。有效配筋率 $rho_("te")=A_s/[2 b (h-h_0)]$，按 0.01～0.10 限幅。
$
 sigma_s &= (M_s times 10^6)/(0.87 A_s h_0)
    = (#num(a.Ms) times 10^6)/(0.87 times #num(f.As) times #val(f.h0,1)) = #num(w.sig) " MPa" , \
 W_("cr") &= (1 + 0.5 M_l/M_s) sigma_s/E_s (c+d_e)/(0.36+1.7 rho_("te")) \
    &= #val(w.coef,4) times #num(w.sig)/200000 times (50+32)/(0.36+1.7 times #val(w.rho,5)) \
    &= #val(w.w,4) " mm" .
$
#pic("F06-裂缝敏感性","频遇和准永久弯矩随同一比例变化，三条线分别代表原位、联合偏差一、联合偏差二。")
#part[10.2　预留量应当如何用]
组合Ⅰ为有效面积减少 2%，主筋向上偏 5 mm。两种弯矩同时放大 5% 时，裂缝宽度为 #val(d.choice.w_plus,4) mm。组合Ⅱ将面积减少量加至 4%、上偏加至 10 mm。作用再增至基准的 115% 时，宽度达到 #val(d.extremes.w,4) mm。以上均为敏感性试算，不能作为材料或施工允许偏差。
#call[正弯裂缝距 0.16 mm 自定目标只余 #val(.16 - w.w,5) mm。端部负弯裂缝为 #val(d.wneg.w,4) mm。复核实测筋位、材料和荷载后，超目标即重算截面与工艺。]
#ref[#src(code1,"JTG 3362 §6.4")　#src(code4,"JTG/T 3310 表 6.3.1")　｜　E17 共 60 个组合。Ⅱ-C 条件下以 0.20 mm 为对照。]


#pg[腹板剪扭与翼缘抗扭]
#part[11.1　腹板承受剪力，扭矩按塑性抵抗矩分配]
腹板取全高矩形，板取两侧外伸部分。$b_f = min(2100,420+6 times 280)=2100$ mm。按总截面验算斜压上限，抗扭钢筋只利用预制范围内闭合箍和纵筋。以两个独立峰值组合检验。
$
 W_w &= b^2 (3h-b)/6 = #val(t.Ww/1e6,3) times 10^6 " mm"^3 , \
 W_f &= t^2 (b_f-b)/2 = #val(t.Wf/1e6,3) times 10^6 " mm"^3 , \
 T_w &= T W_w/(W_w+W_f) = #num(t.Tw) " kN·m", quad T_f = #num(t.Tf) " kN·m" , \
 V/(b h_0) + T/(W_w+W_f) &= #val(t.s0,3) " MPa" < 0.51 sqrt(50) = #val(t.fu,3) " MPa" .
$
#part[11.2　先按正弯与完整截面复核]
由 $beta_t=1.5/(1+0.5 V W_w/(T_w b h_0))$ 得 $beta_t=#val(t.beta,4)$。对全域 $0.5 lt.eq beta_t lt.eq 1$，抗剪取 1，腹板抗扭取 0.5，翼缘按纯扭。腹板 E5 采用双肢 Φ12，$P=#val(t.P,4)$，$A_("sv1")=113.10$ mm²。抗剪按式（5.5.4-1），抗扭钢筋以箍内皮围成的面积 $A_"cor"$ 计。
$
 V_u &= 0.5 times 10^(-4) times 1.1 times 8 b h_0 sqrt((2+0.6P) sqrt(50) rho_("sv") f_("sv")) , \
 T_u &= 10^(-6) (0.35 beta_t f_(t d) W + 1.2 sqrt(zeta) f_("sv") A_("sv1") A_"cor"/s) .
$
#tb((23%,14%,16%,16%,16%,15%),(
 ("部位","间距","箍筋率","强度比 ζ","抗剪 kN","抗扭 kN·m"),
 ("腹板常规段",98,pc(t.rho,n:3),val(t.ze,3),num(t.Vu),num(t.Tu)),
 ("端面首档",val(d.perimeter.first_pitch,0),pc(toe.rho,n:3),val(toe.ze,3),num(toe.Vu),num(toe.Tu)),
 ("预制翼缘",196,pc(t.rho_f,n:3),val(t.zf,3),"—",num(t.Tfu)),
),pad:4.1pt)
#guide[ζ 超过 1.7 时按 1.7 计算。另按翼缘箍半间距核对下限。腹板专用纵筋 #num(t.Ast) mm²，翼缘 #num(t.al) mm²，E1 和 E11 不重复计入抗扭。]
#let sh=d.sharing
#part[11.3　把箍筋用量分给剪力和扭矩]
将同一单元的左端右切口与右端左切口配对。支点处保留剪力突变，正弯、负弯分别核对。负弯按 E11 与矩形腹板，下缘在支点以内另按可用锚长折减 $P$。支点外舍去 $P$，系数乘积取 0.90。过孔单元按每列孔数扣减抗剪有效高度。
#tb((20%,21%,21%,19%,19%),(
 ("区段","受拉侧","剪力份额","扭矩份额","合计"),
 ..sh.control.map(o=>(o.zone,o.side+"缘",pc(o.shear),pc(o.torsion),pc(o.need)))
),sz:9.3pt,pad:2.75pt,focus:4)
#ref[#src(code1,"JTG 3362 §5.5、§9.3.13")　｜　量纲换算为 N、mm、MPa 后代入。净截面折减不能代替开孔区应力分析。]

#pg[斜截面与支点传力]
#part[12.1　斜截面抗弯下界]
单道完整双肢箍的竖向抗力 $2 A_("sv1") f_("sv") = #num(i.resist)$ kN。#(i.n - 1) 道共 #num(i.Vprev) kN，小于剪力峰值，#i.n 道可达 #num(i.Vn) kN。由支点向跨中逐点移动，最大投影取 #val(i.cmax,0) mm。

直筋贯通，按各斜截面压端可能所在断面中的最大正弯矩取需求，不利用箍筋力矩。正弯下界余量 #num(i.full) kN·m，负弯下界余量 #num(i.top) kN·m。另将直端不足 30d 的区段按现有长度线性折减，最小敏感性余量 #num(i.threat.margin) kN·m。此项只比较锚固敏感性。
#pic("F10-支点传力","梁端 CCT 与 CCC 节点，向上反力经斜压杆向内传递并由下缘拉杆平衡。",scale:86%)
#part[12.2　支承下节点取两压一拉，上节点取三压]
取支承面积 340 × 360 mm，上节点高 200 mm，水平力臂 950 mm，竖向力臂 #val(n.z,1) mm。按反力及力矩平衡
$
 T &= R times 950/#val(n.z,1) = #num(n.tension) " kN" , quad
 C = R/(sin(#num(n.theta) degree)) = #num(n.strut) " kN" .
$
两节点承压面及水平、斜向接触面共六项，最大应力比为 #pc(n.worst)。斜压杆折减后取小端宽 #num(n.w2) mm。水平、竖向网配筋率 #pc(n.ph,n:3)、#pc(n.pv,n:3)，均超过 0.30%。
#guide[支座外缘至 E1 端部 #val(n.la,0) mm。平均粘结需求 #num(n.bond) MPa，按 30d 反算的对照值 #num(n.bond_ref) MPa。孔口离散、劈裂与锚固滑移仍须结合节点试验。]
#part[12.3　最不利区段回代]
钢筋项按全量记为 $K sqrt(zeta)$，分给扭矩的箍筋份额为 $p$ 时变为 $K p sqrt(min(1.7,zeta/p))$。令 $b_T=max(0,(T_w-T_c)/K)$，其中 $T_c$ 为混凝土抗扭下界。求得
$
 p_V+p_T &= (V/V_u)^2 + max(b_T^2/zeta,b_T/sqrt(1.7)) \
 &= #val(sh.max.shear,4)+#val(sh.max.torsion,4)=#val(sh.max.need,4) lt 1 .
$
#guide[E35 共 #sh.count 组，最大值位于支点内第一个单元上缘受拉时。此为额外分摊试算。端外短段仅作需求筛查，需用局部节点验证钢筋锚固和传力。]
#ref[#src(code1,"JTG 3362 §5.2、附录 B")　｜　E23 为 #i.N 个起点区间的覆盖计算。力学简图省去孔洞和非受力钢筋。]

#pg[桥面振型、挠度与疲劳]
#part[13.1　核对冲击系数]
按每片均摊永久作用 #num(d.mass) kN/m，用简支梁公式估计竖向频率。另把质量分到六条梁线，计入横隔梁及端板，竖向平动质量集总，转角自由度静力凝聚。两法的一阶频率相差 #pc(calc.abs(d.modal.fm.first()/d.modal.f - 1),n:2)。
$
 f &= pi/(2L^2) sqrt((E_c I)/m) = #val(d.modal.f,3) " Hz" , quad f_1 = #val(d.modal.fm.first(),3) " Hz" , \
 mu &= 0.1767 ln(f_1) - 0.0157 = #val(d.modal.mu1,4) , quad "取" #num(d.mu) .
$
#pic("F07-模态与曲率","以 G3 跨中为一的竖向一阶振型，及支点至跨中刚度分布。两图横轴均为距支点的米数。")
#part[13.2　按沿梁刚度积分]
取预制断面和 E1，换算开裂中和轴 #num(s.xcr) mm，$M_("cr")=#num(s.Mcr)$ kN·m。分别取恒载与活载频遇弯矩的逐点上界，叠加后计算 $eta=min(1,(M_("cr")/M)^2)$，以 $1/B=eta/B_0+(1-eta)/B_("cr")$ 在半跨积分。
$
 f_j &= 1.425 integral_0^(L/2) (u M_j(u))/(B(u)) dif u , quad
 f_"恒" = #num(e.g) " mm" , quad f_"活" = #num(e.q) " mm" .
$
两项合计 #num(e.total) mm，大于 $L/1600=#val(e.trigger,3)$ mm，跨中上拱取 #val(e.cam,1) mm，沿跨抛物线放样。全裂下界复核的活载挠度为 #num(e.fullq) mm，小于 $L/600=#num(e.lim)$ mm。图中横轴均为距支点的米数。
#part[13.3　疲劳单车筛查]
按模型Ⅲ的 4 个 120 kN 车轴、间距 1.2 / 6.0 / 1.2 m、轮距 2.0 m 单车移动。三个刚度工况、两片梁、四个切口中，最大钢筋应力幅 #num(d.fatigue.ds) MPa，位于 G#d.fatigue.j 的 u = #val(d.fatigue.u,4) m。未另加冲击。交通谱、细节类别、端锚与循环次数尚未确定，不能据此确认疲劳寿命。
#ref[#src(code2,"JTG D60 §4.3")　#src(code1,"JTG 3362 §6.5")　｜　E07～E09。模态计算忽略转动惯量及下部结构参与。]


#pg[分阶段受力与温度梯度]
#part[14.1　湿接缝从成形时开始受力]
取跨中真实穿截面的 #st.count 根纵向钢筋。预制截面先承受混凝土、横隔梁和接缝湿重。以截面中点应变和曲率为未知量，施加轴力为零与弯矩平衡条件。混凝土拉区退出，压区按线弹性计算，同时扣除钢筋置换的混凝土。按应变变号位置和温度折点分段积分。
后浇区混凝土和芯筋取成形瞬间为零应力参考。保持原有弯矩激活新材料，核对原截面应力不突变，然后加二期恒载和活载。长期敏感性用 $E_c/(1+phi)$ 近似，不能代替随龄期递推的全过程分析。
#pic("F08-温度与分层","板顶起向下的正反温度梯度、自平衡轴向应力和按真实层位得到的钢筋应力。")
#part[14.2　以层位检查规范简式的应力量级]
#tb((28%,19%,17%,18%,18%),(
 ("阶段","弯矩 kN·m","混凝土压","E1 最大拉","全筋最大拉"),
 ..(("接缝成形前",st.before),("无温差频遇",st.base),("长期参考",st.long),("压应力最大",st.minc),("拉应力最大",st.maxs)).map(t=>{
   let o=t.last()
   (t.first(),num(o.M),num(o.sc),num(o.s1),num(o.smax))
 })
),pad:3.65pt,focus:2)
#guide[应力单位 MPa。右图橙色点为 E1，其余纵筋用深色表示。正号为拉，表内压应力用绝对值。]
#call[频遇、准永久和长期参考各组合三种温差、三种相对收缩，共 #st.n 组。E1 最大拉应力 #num(st.max_t) MPa，裂缝简式采用 #num(w.sig) MPa。计算裂缝仍用第 10 节的简式。]
#ref[数据 E21、E22。截面残差分别以 kN、kN·m 度量，最大值小于 0.000001。按平截面且无相对滑移计算。]

#pg[收缩、徐变与伸缩余量]
#part[15.1　自由温差和自平衡应力]
按 100 mm 沥青铺装正梯度，在 y = 0、100、400 mm 处取 14、5.5、0 ℃，其下为零。反梯度为正梯度的 −0.5 倍。取线膨胀系数 $alpha=10^(-5)$ /℃。将温度场投影到均匀和线性两部分，以残余温差求自由梁的截面自平衡应力。
#let temp=d.thermal
$
 bar(T) &= (integral_A T dif A)/A = #val(temp.mean,3) degree "C" , quad
 g_T = (integral_A (y-y_c) T dif A)/I = #val(temp.grad,3) degree "C/m" , \
 sigma_T(y) &= E_c alpha [bar(T) + g_T (y-y_c) - T(y)] .
$
积分所得轴力、弯矩残差均接近零。截面最大拉应力 #num(temp.tension) MPa，正梯度自由挠曲量 #num(temp.camber) mm，端部附加转角 #val(temp.rot*1000,3) mrad。此项未计相邻梁温差及支座水平约束引起的次内力。
#part[15.2　用参考和边界工况同时检查收缩]
按附录 C，名义厚度取 $2A/u$，其中 $u$ 为暴露周长。预制状态按周边干燥，成桥时按铺装封顶、腹板两侧及下缘暴露试算。相对湿度 50%、65%、80%、90%，收缩起算龄期 7 d，加载龄期 28、60、90 d，在 180、365、3650、36525 d 计算，共 96 行。
#tb((20%,13%,18%,15%,16%,18%),(
 ("状态","湿度","厚度 mm","徐变系数","剩余 με","缩短 mm"),
 ..(y.ref,y.bound).map(u=>(u.section,pc(u.rh,n:0),num(u.h),val(u.phi,3),num(u.remain*1e6),num(u.dl)))
))
#part[15.3　为安装和支座留出行程]
全长均匀温变按 ±35 ℃ 设定，支座偏位另留 2 mm。保守按单端承担全跨温度与收缩位移，再叠加梁端转动引起的底缘平移。
$
 Delta u &= #num(k.deltaT)+#num(k.deltaS)+#num(k.deltaA)+2 = #num(k.du) " mm" , \
 Delta_0 &= sqrt(Delta u^2+Delta z^2) = #num(k.free) " mm" .
$
#call[以初始梁端净距 40 mm 试算，两侧同时受热伸长、计入端转及偏位后尚余 #num(k.clear) mm。现场温度、收缩起点和实际约束确定后须重选伸缩装置，并校核低温最大开口。]
#ref[#src(code2,"JTG D60 §4.3.12")　#src(code1,"JTG 3362 附录 C")　｜　E10。温度区间和湿度为研究边界，未引用实测气象数据。]

#pg[起吊、架设与临时稳定]
#part[16.1　兜底横抬梁在永久支点处承托]
按设计强度与弹模达到后起吊，预制自重 #num(l.weight) kN。动力系数取 1.20。下表在两吊点对称且同步条件下比较不同吊距，负弯矩用绝对值。单端再计 10% 不均匀预留，竖向力为 #num(l.rig) kN，350 × 400 mm 承托面平均压应力 #num(l.saddle) MPa。
#tb((17%,17%,17%,16%,16%,17%),(
 ("距端 / m","正弯 kN·m","负弯 kN·m","剪力 kN","砼压 MPa","筋拉 MPa"),
 ..l.cases.slice(1).map(u=>(num(u.a),num(u.mp),num(u.mn),num(u.V),num(u.cp),num(u.sp)))
),pad:3.55pt,focus:1)
混凝土及钢筋应力分别小于 #num(l.tc) 和 #val(l.ts,0) MPa。剪应力最大 #val(calc.max(..l.cases.map(h=>h.tau)),3) MPa，小于箍筋折算值 #val(l.tie,3) MPa。以 2.5 kPa 预留施工及模板附加荷载，独立内梁受湿重时正弯矩设计值 #num(l.wetMd) kN·m，未超过预制断面抗力。
#pic("F11-临时横联","摘钩前的单梁临时支承及水平惯性力，右图比较不同压力和加速度下合力偏心。")
#part[16.2　摘钩前验收临时横撑]
按横向初偏 30 mm，压力 0.50 kPa 和 0.05g 水平加速度作组合情景。侧力 #num(la.ref.H) kN、倾覆矩 #num(la.ref.M) kN·m，合力偏心 #num(la.ref.ex) mm。360 mm 有效宽度的全压核心半宽仅 60 mm。按高 1.50 m、两端各一组横撑、不计摩擦且分配加 20%，每端侧向约束需求约 #num(la.ref.brace) kN。
#call([先安装并验收独立临时支撑，再摘钩。上述假定不能作为允许风速、吊具选型或锚栓承载力。现场另核地基、接触、侧扭、吊索偏角与不同步、失撑及风荷载。],bad:true)
#ref[#src(code1,"JTG 3362 §7")　#src(code5,"JTG/T 3650")　#src(stbl,"FHWA 施工稳定手册")　｜　E32 仅为静力情景筛查，未完成临时工程设计。]

#pg[板式橡胶支座与更换条件]
#part[17.1　从支反力反求材料试验窗口]
内梁试算外形 350 × 370 mm，短边沿桥向，加劲板有效面积 #val(k.ae,0) mm²，橡胶层总厚 #val(k.te,0) mm。先按 $E_e=200$、$E_b=2000$、$G_e=1.0$ MPa 试算，水平找平。标准反力计汽车冲击，人群按不利侧计入，最大值加 5%，最小值下调 5%。
#tb((28%,35%,37%),(
 ("检查内容","需求或结果","比较依据"),
 ("最大平均压应力",num(k.rk)+" kN → "+num(k.pmax)+" MPa","自定不超过 9.0 MPa"),
 ("压缩量上限",num(k.large)+" mm","0.07 倍胶厚 = "+num(k.maxpress)+" mm"),
 ("小反力转角",num(k.rmin)+" kN → "+val(k.small,3)+" mm","边缘抬升 "+val(k.opening,3)+" mm"),
 ("胶层厚度",num(k.required)+" ≤ 68 ≤ "+val(k.stability,0)+" mm","自由位移与制动分别核对"),
 ("加劲板厚",num(k.plate)+" mm，暂取 3 mm","相邻胶层各按 15 mm 预估"),
 ("抗滑",num(k.fr)+" ≥ "+num(k.slip2)+" kN","混凝土接触面，摩擦系数试取 0.30")
),al:(left,center,left),pad:4.8pt)
#part[17.2　组合位移与抗滑]
每方向两车道合计制动力按 #k.brake kN。假定分到 12 个支座，单座另放大 25%，取 #val(k.fb,3) kN。按毛面积 $A$ 得
$
 Delta_1 &= Delta_0 + (F_b t_e)/(G_e A) = #num(k.plus) " mm" , \
 t_e &>= max(2 Delta_0,1.43 Delta_1,350/10) = #num(k.required) " mm" .
$
抗滑取自重与自重加半车不利反力的较小者，抵抗 $1.4 G_e A Delta_0/t_e$ 和单座制动力。未计制动力时也满足。各梁线基本组合最小反力为 #num(k.edge) kN。支座间制动力实际分配受墩台和约束刚度影响。
#part[17.3　提交产品资料后再联立复算]
单独改变压缩或剪切模量时，可行区间约为 #num(k.emin)～#num(k.emax) MPa 和 #val(k.g_lo,3)～#val(k.g_hi,3) MPa。该区间没有同时改变其他参数。须核对产品层厚、形状系数、低温性能、压缩、转角和滑移，并按实测参数重算反力。
#call[更换时应有独立顶升受力路径及同步位移监测。垫石、限位、顶升点局压和净空尚需下部结构资料。不得在孔群投影内直接增设顶升点。]
#ref[#src(code1,"JTG 3362 §8.7.2～8.7.4")　#src(code9,"JT/T 4—2019 目录")　｜　E11。正式选型应采用合格产品及其型式检验结果。]


#pg[桥面板与交错湿接缝]
#part[18.1　局部轮载的计算宽度]
取 1 m 板带，板净跨 #num(slab.ls) m，弯矩计算跨径 #num(slab.lm) m。单侧后轮 70 kN，接触面经铺装扩散后横向 0.80 m、纵向 0.40 m。跨中有效宽度上限 1.307 m，小于后轴间距 1.40 m。近支承宽度从 0.68 m 随轮位增加。横移轮迹，同时搜索板带内剪力过零处，车轮进入板跨的部分按实际长度积分。
单车道两轮间距 1.80 m 并乘 1.20，双车道最近两轮间距 1.30 m。步长 1 mm 再细化至 0.5 mm，弯剪峰值另加 2%。车辆分项 1.8，局部冲击 0.30。单向板简支弯矩为
$
 M_0 &= 1.1 (1.2 times #val(slab.mg,3) + 1.8 times 1.30 times #val(slab.q,3)) \
     &= #num(slab.md) " kN·m/m" .
$
#tb((24%,23%,23%,30%),(
 ("检查项","需求","抗力","配筋或范围"),
 ("跨内正弯 kN·m/m",num(.5*slab.md),num(slab.plus.Mu),"单侧 Φ16 @196"),
 ("腹板负弯 kN·m/m",num(.7*slab.md),num(slab.minus.Mu),"两向合计 Φ16 @98"),
 ("板抗剪 kN/m",num(slab.vd),num(slab.vu),"按板净跨"),
 ("单轮冲切 kN",num(slab.pd),num(slab.pu),"内区周长 2500 mm"),
),pad:3.75pt)
#pic("F13-闭合接缝","错站的两道 U 形筋及接缝两层穿芯筋。")
#part[18.2　接缝靠钢筋贯通传力]
U 筋弯曲半径 85 mm，接缝宽 560 mm，交错间距不大于 98 mm。直段交错 294 mm，大于 $max(240,3 times 85)=255$ mm。E13 两层共 8Φ16，单侧界面按不计黏结反算 $V_d/(2 A_s f_(s d))=#val(slab.mu_needed,3)$。需用界面剪切和反复受载试验核实。
#ref[#src(code1,"JTG 3362 §4.2、§5.2、§5.6、§9.3")　#src(code7,"JTG/T 3365-05 §5.2.7")　｜　正、负弯裂缝 #val(slab.wp.w,3)、#val(slab.wn.w,3) mm。边板悬臂、接缝局部和桥端另核。]

#pg[横隔梁分区与贯通弦筋]
#part[19.1　保持车位一致，分别包络弯矩和剪力]
对三排横隔梁取对称半幅，采用三次横向分荷的 28 组模型。以单元端力扣回等效结点荷载，结合相同车位在单格内的简支效应，按两种符号和 21 个截面形成 #r.evaluated 行记录。整车模型以轴距 3.0、1.4、7.0、1.4 m 和轴重 30、120、120、140、140 kN 沿影响面移动，正向和反向行驶均扫描。
#pic("F12-横隔弯矩","横隔梁同一车位端矩及格内弯矩包络。横坐标为两梁轴线间的距离。")
#guide[图中取两套荷载模型较大值并放大 7%。逐格另作采样点之间的上界修正，端面另用不利自重包络，两项取大。]
#part[19.2　端部每弦四根，跨中每弦六根]
截面只按板下 320 × 1250 mm 计算，上、下受拉均按不利的较小有效高度。D2 取闭合双肢 Φ12，间距 99 mm，计算取整至 100。水平网 D3 为每格 8 道闭合 Φ12，双向网配筋率分别为 #pc(cb.sw,n:3)、#pc(cb.sh,n:3)。
#tb((14%,15%,16%,17%,19%,19%),(
 ("位置","每弦","弦距 mm","裂缝 mm","弯矩 kN·m","剪力 kN"),
 ..sec.enumerate().map(pair=>{
  let j=pair.at(0)
  let x=pair.at(1)
  (x.kind+"横隔",str(x.n)+"Φ32",num(x.zbar),val(x.wk.w,4),val(x.md,1)+" / "+val(x.sec.Mu,1),val(x.vd,1)+" / "+val(calc.min(x.vcs,x.vlim),1))
 })
),focus:2,pad:4pt)
#guide[最后两列按“需求 / 抗力”排列。中横隔逐格加密后弯矩由 #num(r.conv.first().md) 降至 #num(r.conv.last().md) kN·m，端部复核值 #num(r.end_m_all) kN·m 控制。]
#call[以弦距反算中横隔拉力 #num(cb.tie) kN。若与端横隔同配 4Φ32，按原弦距仅有 #val(sec.first().force*sec.first().zbar/(r.md*1000),3) 倍储备。改用 6Φ32 并按实际层位重算后为 #val(sec.last().force/cb.tie,3) 倍。端、中两种布置均需端锚试验。]
#ref[E16、E26 分别保留端力与格内包络。车道与车辆两套效应分别验算，不相加。横向单元中剪力另按端部外包值控制。]

#pg[端区开孔与灌浆敏感性]
#part[20.1　反力经腹板传递时，哪一排孔最敏感]
截取左端至 u = 3800 mm，板厚方向按 1540 mm 宽、腹板按 420 mm 宽建立平面应力模型。在支承宽 340 mm 内施加反力，右界施加自平衡剪力和弯矩。取泊松比 0.20。最细背景网格 16 mm，孔边每圆 56 段，共 #z.cases.first().triangles 个常应变三角形。
先在空孔下施加一期反力 #num(1000*z.rb) kN，再按不同填孔刚度施加标准反力增量至 #num(1000*z.rs) kN。主拉应力以孔心 90 mm 内混凝土单元为统计区。下图放大端部下方四孔，白区表示剔除的孔内材料，点为控制单元。
#pic("F09-孔周应力","左端下部四孔的主拉应力。相同荷载下填孔等效模量越低，控制孔下缘的拉应力越大。")
#part[20.2　移孔的代价与选择]
#tb((19%,22%,17%,22%,20%),(
 ("中心 u","离主筋端","首吊峰值","半刚度填孔","持续空孔"),
 ..d.hole_choice.map(t=>(val(t.centre,0),val(t.face,0),num(t.lifting),num(t.half),num(t.open)))
),focus:2,pad:3.5pt)
#guide[表内距离为 mm，应力为 MPa，移孔比较用同一 24 mm 网格。中心 −274 mm 距筋端仅 15 mm，未满足自定 3d 隔离带。选 −176 mm，最近孔缘至主筋端投影 #val(d.hole_choice.at(1).face,0) mm。]
#call([三维复核中，半刚度填孔峰值 #num(hot("标准半模").peak) MPa，超过 #num(space.benchmark) MPa 预警值。以有效刚度比 #val(space.assumed,2) 试验，计算约 #num(hot("九成模").peak) MPa。核实 D-H-08、24 孔口和中段密实度，见独立复核第 7～10 节。],bad:true)
#ref[E27～E29。各孔按面积加权的第 95 百分位，网格细化与远界移至 5700 mm 的最大变化为 #pc(z.mesh_change,n:2)、#pc(z.end_change,n:2)。本模型未表示钢筋、粘结与三维劈裂。]

#pg[端板传力与逐孔试装]
#part[21.1　由弦筋全强度反求端锚要求]
每根 D1 为通长 Φ32，钢筋抗拉设计值对应单根 #num(r.tie) kN。按全强度试算群锚承压，端板宽 280 mm、厚 95 mm，端横隔高度 250 mm，中横隔高度 360 mm。钢板净质量扣除直径 42 mm 的螺栓孔，混凝土承压面积扣除直径 56 mm 的隔离区。
#tb((21%,16%,16%,17%,15%,15%),(
 ("检查量","单位","端横隔","中横隔","依据","性质"),
 ..(("弦筋拉力","kN","tie","M / z","需求"),("斜压杆力","kN","diag","平衡","需求"),("压杆净宽","mm","need","折减压强","需求"),("净承压应力","MPa","q","全强传力","需求"),("板带弯应力","MPa","stress","悬出 100","估算"),("角点距离","mm","far","扩散 131","几何")).map(q=>(q.first(),q.at(1),num(cb.groups.first().at(q.at(2))),num(cb.groups.last().at(q.at(2))),q.at(3),q.at(4)))
),pad:4pt)
压杆按半格 840 mm 水平投影与实配弦距取角度。取 $0.60 times 1.3 f_(c d)$ 反算压杆净宽。端板带试估 $3 q l^2/t^2$。按承压环外径 72 mm、工具外径 84 mm，工具名义最小间隙为 #cb.tool_gap mm。须试装核实套筒、扳手、端丝和封护空间。
#part[21.2　六片一列的装配顺序]
#tb((20%,42%,38%),(
 ("工序","应核实的条件","留存资料"),
 ("就位","同网复测孔口，先定位闭合箍和支架","两端坐标、直线度和梁线号"),
 ("穿筋","净孔 53～55，径偏不大于 2，Φ46 硬通规","实穿记录，通长筋最大外包 36"),
 ("封端","找平层暂取 20，端板、螺母和出浆管试装","螺纹净面积、滑移和密封验证"),
 ("压浆","最小理论环隙 6.5，逐孔排气、稳压和复验","净留量、试件、密实度和复验号")
),al:(left,left,left),pad:4.4pt)
#call([全幅 #g.holes 列、#(g.holes*6) 个腹板孔。名义环隙合计 #num(cb.grout) L。须分别检验两口和中段。任一孔未确认，暂停对应整列。未定型端锚不得按图采购。],bad:true)
#part[21.3　端锚试验应保留的测点]
试件覆盖端部四筋组和中部六筋组。在板面四角、锚孔间、主梁孔口及背面布点，分级记录端滑移、板翘曲、裂缝宽度和卸载残余变形。分别检查单筋偏载、群锚同步性、反复加载和封护后进水。端板承压环下局部平均压强约 #num(cb.head) MPa，须另核实际接触面与材料强度。
#ref[E19、E24、E25，E-04。现场另验板件弯剪、承压、角隅劈裂、外侧局部加筋、低周滑移与高周疲劳。端板模型只表示占用空间。]


#pg[钢筋净距和装配偏差]
#let epar(name)=g.para.find(x=>x.pair==name).gap
#let hh=epar("H/H z")
#part[22.1　分开检查平行净距和交叉占位]
以肋顶外包直径作为实体直径。将本梁钢筋、邻梁伸入侧的 #g.extra 根钢筋及 #g.holes 个孔模放在同一坐标系，剔除两根均属邻梁的组合，检查 #g.checked 对。直段按方向分组，轴向投影重合时求两线间垂距，再扣两根外包半径。另用弦高不大于 #g.eps mm 的折线逼近弯段，每对再扣 #val(2*g.eps,2) mm。
#tb((25%,24%,23%,28%),(
 ("部位","名义净隙 mm","取值方式","复核重点"),
 ("E1 / E1",num(d.choice.gap),"平行直段","按 40 控制主筋"),
 ("E1 / E6",val(epar("E1/E6 u"),3),"平行直段","腰筋定位"),
 ("孔模 / 孔模",num(hh),"平行直段","孔径、孔心耦合"),
 ("E5 / E6",num(g.pairs.first().lower),"交叉下界","绑丝、肋顶和垫块"),
 ("D1 / D3",num(cb.parallel.first().gap),"平行直段","穿筋时的线形"),
 ("D2 回头",num(calc.min(..cb.checks.map(x=>x.lower))),"同筋非相邻段","折弯后弹回")
),al:(left,center,center,left),pad:4pt)
#guide[共检查 #g.parallel 对重叠直段。D 另取端、中各一格及穿过该格的全部弦筋复核。排布相同的格按平移复用。]
#part[22.2　按最不利成对偏差控制]
最大粒径 #q.D mm，取两倍粒径作为本方案平行净距下限。E1 与 E6 合计损失 2 mm 后，仍有 #val(epar("E1/E6 u") - 2,3) mm。故应将这两类钢筋之间的相对偏差控制在 2 mm 内，并实测肋顶间距。
端、中横隔梁的弦内竖距统一为 #r.port_pitch mm。两孔均放大到 #r.hmax mm 并各向内偏 #r.displacement mm 后，孔间余距为 #r.port_pitch − #r.hmax − 2 × #r.displacement = #(r.port_pitch - r.hmax - 2*r.displacement) mm。计两孔相向偏差，工具之间还剩 #(cb.tool_gap - 2*r.displacement) mm。
#call([交叉处只有约 1.9 mm 余隙。封闭前用外包样筋和专用夹具复套，避开紧邻区绑扎。若有接触或有效高度、保护层偏离设计，须调整胎架并重新检查。不得现场割筋或缩小弯曲半径。],bad:true)
#pic("F14-孔距与环隙","左侧为两孔同向挤近时的净距，右侧为钢筋与孔壁之间最不利的径向间隙。")
#part[22.3　竖向通道只作几何复核]
#tb((18%,16%,17%,17%,16%,16%),(
 ("横坐标 z","试棒直径","插入深度","位置数","最大间隔","最小余隙"),
 ..d.probe.map(p=>(str(p.z),val(p.diameter,0),if p.z==1050 {"230"}else{"1850"},str(p.n),val(p.gap,0),num(p.clear)))
),pad:3.4pt,sz:9.5pt)
#ref[E12～E15、E24，尺寸均为 mm。表中试棒点由轴线投影反求。自密实混凝土另做流动、通过性和密实度验证。]


#pg[C50 自密实混凝土试配]
#part[23.1　每立方米的试验起点]
环境按微冻、中度饱水且无盐处理。强度、抗冻、工作性和体积稳定性同时控制。试用硅酸盐水泥、磨细矿渣粉、中砂、5～16 mm 连续级配碎石及相容的减水引气体系，矿渣占胶凝材料 #pc(q.slag,n:0)，含气量暂按 #pc(q.air)。集料按饱和面干基准。
#let mixrows=(("水泥",q.cement,q.cement_density),("磨细矿渣粉",q.slag_mass,q.slag_density),("单独加水",q.free,q.water_density),("外加剂商品液",q.adm,q.adm_density),("中砂",q.ss,q.sand_density),("碎石",q.rock,q.rock_density))
#tb((27%,23%,24%,26%),(
 ("材料","质量 kg","密度 kg/m³","绝对体积 L"),
 ..mixrows.map(o=>(o.first(),num(o.at(1)),val(o.last(),0),num(1000*o.at(1)/o.last()))),
 ("气相","—","—",num(1000*q.air)),
 ("合计",num(q.rho),"—",num(mixrows.map(o=>1000*o.at(1)/o.last()).sum()+1000*q.air))
),focus:8,pad:3.55pt)
#part[23.2　先扣商品液引入的水，再校正集料含水]
商品液掺量暂取 #pc(q.admixture)，固含量按 #pc(q.solid,n:0)。胶凝材料 #val(q.binder,0) kg，砂率 #pc(q.sand,n:0)。净用水和单独加水分别为
$
 m_w &= #val(q.wb,3) times #val(q.binder,0) = #num(q.water) " kg" , \
 m_(w,0) &= #num(q.water) - #num(q.adm) times (1-#num(q.solid)) = #num(q.free) " kg" .
$
搅拌前测含水与吸水，换算到同一质量基准，逐仓修正称量并复核净用水。若遗漏相当于面干砂质量 1% 的表面水，额外带入 #num(q.wet_delta) kg，超过到达 0.36 前仅有的 #num(q.limit_water) kg 余量，水胶比将升至 #val(q.wet_wb,4)。
#call[试配以水胶比 #val(q.wb,3) 为中心。围绕含气量、浆体体积、减水剂相容性和保持性能作成组试验。强度等级、弹模与抗冻均须实测。拌合物实测密度超过 #val(calc.floor(b.density_limit),0) kg/m³ 时复核自重。]
#part[23.3　取两组材料要求的交集]
胶凝材料按 #q.binder_min～#q.binder_max kg/m³、净水按 #q.water_min～#q.water_max kg/m³ 控制。先达到的是单位用水上限，只余 #num(q.limited_by_water) kg/m³。胶凝材料浆体计入外加剂液体、不计气相，绝对体积占 #pc(q.paste/100,n:2)，低于 #q.paste_max%。矿物掺合料按水泥内含量与外掺量合计，单掺矿渣控制在 #pc(q.slag_min,n:0)～#pc(q.slag_max,n:0)。试配还需校核含气损失、泌水、收缩、抗裂及骨料适应性。
#ref[#src(code4,"JTG/T 3310 §5.3")　#src(code5,"JTG/T 3650 §6.13.5、§6.15.9")　｜　表内为绝对体积法起算值。试验室按原材料批次及实测密度重算。禁止直接用作生产配合比。]


#pg[从试拌到首片梁]
#part[24.1　用最窄实物验证流动性]
取端部孔群、跨中多层主筋及两梁湿接缝三段足尺样件。钢筋用实测外包，垫块、绑丝、端模和孔模按拟用工艺装入。孔下、回钩背面、夹层和翼根设可检查断面。骨料净通过距离小于 60 mm，J 环试验不能代替实物试浇。
#tb((31%,33%,36%),(
 ("控制项目","参考分级或条件","本方案首件目标"),
 ("坍落扩展度 / mm","SF3　750～850",str(q.sf_low)+"～"+str(q.sf_high)),
 ("扩展时间 T500 / s","VS2　小于 2","0 ＜ T500 ＜ "+str(q.t500)),
 ("J 环扩展差 / mm","PA2　0～25","不大于 "+str(q.pa)+" 并试浇"),
 ("筛析 / 振动离析率","SR2 ≤ 15%，fm ≤ 10%",str(q.sr)+"% / "+str(q.fm)+"% 以内"),
 ("含气量","按粒径、泵送方式复验",str(q.air_min)+"%～"+val(q.air_max,0)+"%"),
 ("入模温度 / ℃","测新旧界面及表面温差","5～"+str(q.temp)+"，温差 ≤ 20 / 15"),
),pad:4pt,sz:9.65pt)
#guide[在出机、入模及 #q.hold min 保持节点复测工作性。另验含气量损失。按三阶段搅拌各不少于 #q.phase_sec s，合计不少于 #q.duration s，且比常规工艺延长不少于 #q.extension s。]
#part[24.2　供料、侧压力与中断处置]
沿预制长分五区，布料断面距端面依次为 #q.points.map(x=>val(x,3)).join("、") m。由各区中点到最远投影角点 #num(q.far) m，试浇实测水平流路不超过 #q.distance m，自由落差控制在 #q.drop m 内。按 #q.rate m³/h 连续供料，一片需约 #val(q.trial_hours*60,1) min，运输和等待另计。
模板按流体侧压，底部 #num(q.peak) kPa，按每米竖向投影合力 #num(q.force) kN，作用点距底 #num(d.h/3000) m。另算翼缘、端模、孔模上浮、泵送冲击及对拉。中断超过试验窗口时停止浇筑，按经审查的施工缝预案处理。
#pic("F15-布料与侧压力","五区进料的平面示意以及按流体计算的侧压力分布。")
#part[24.3　拆模前后都要查]
#call[浇筑中追踪流动前缘和离析，严禁现场加水。终凝后连续湿养不少于 #q.cure d。拆模、起吊各自核验同条件强度和弹模。首件用剖切校准无损检测，存在贯通缺陷、孔底空腔或未经评估裂纹时暂停批产。]
#ref[#src(code5,"JTG/T 3650 §6.13.3、§6.13.5、§6.15.9～15")　｜　自密实按专门工艺试验成型。另选高性能混凝土有关材料、温控和养护要求作为附加控制。]


#pg[百年使用目标与复测阈值]
#part[25.1　冻融按材料和构造同时设防]
主体结构按 100 年、Ⅱ-C 试算。最冷月平均气温 −3～2.5 ℃、日温差超过 10 ℃，偶尔受水且无盐。梁端设截水、滴水与排水路径，泄水不得冲刷支座及端锚。桥址调查应覆盖冬季养护用盐、冻融频次、滞水与渗漏。环境变化后重新分区。
#tb((26%,27%,47%),(
 ("项目","本条件下的依据","工程方案及验证"),
 ("梁体强度","最低 C40","目标 C50，验抗压强度及弹模"),
 ("外层保护层","表列 30 mm，不折减","名义 ≥ 45，实算最小 "+num(g.cover)+" mm"),
 ("计算裂缝","0.20 mm","正弯 "+val(w.w,4)+" mm，另查温差、收缩和约束"),
 ("快冻 300 次","DF ≥ 60%","试配目标 DF ≥ "+str(q.df)+"%，留取同批样"),
 ("56 d 电通量","附加参照 ≤ 1000 C","项目目标 ≤ "+str(q.charge)+" C，另验抗渗及气泡体系"),
),pad:3.8pt,al:(left,left,left),sz:9.6pt)
#guide[核对主筋直径要求。各处按设计净厚实测，预制偏差取 0～+5，现浇取 0～+10 mm。侧、底各不少于 4 个专用垫块/m²。游离氯、硫化物及硫酸盐折 SO₃ 分别控制在胶凝材料的 #num(q.cl)%、#val(q.sulphate,1)% 内。采用无碱活性集料，等效总碱量 ≤ #val(q.alkali,1) kg/m³。]
#let cmain=d.h - d.perimeter.main.first() - float(ebar("E1").od_mm)/2
#let e5=ebars.filter(e=>e.mark=="E5").map(e=>float(e.u1)).sorted()
#let sfirst=e5.at(1)-e5.at(0)
#assert(sfirst==dymax(e5) and sfirst==d.perimeter.first_pitch)
#v(4pt)
E1 底缘距梁底 #val(cmain,1) mm。E2、E3 与闭合箍拉结，端面首档 #val(sfirst,0) mm，不能按全长间距 ≤ 100 mm 的防剥落网片计。厚保护层拟用纤维混凝土。用同批基材制作掺纤维和不掺纤维的对照梁段，比较流动性、含气量、抗冻性能和反复受载后的开裂、剥落。计算不计纤维贡献。
#part[25.2　从剩余保护层反算碳化前缘]
再设一项独立的调查指标。设自然暴露年数为 $t$，实测有效保护层为 $c$，留量 5 mm。按 #box[$x_c=k sqrt(t)$] 估算，100 年后仍有留量要求 #box[$k <= (c-5)/10$]。图内 40 mm 是局部损失情景，不能作为新梁交工值。
#pic("F16-碳化深度","假定留量五毫米，三种保护层条件下由百年终点倒推的深度界线。")
#call[以已有损失的 40 mm 情景为例，10 年前缘达到 #num(d.exposure.at(2).depth) mm 时启动复查。现场须按多龄期数据重新拟合。加速试验不能直接换算为自然年，碳化模型也不能推断抗冻寿命或失效概率。]
#ref[#src(code1,"JTG 3362 §9.1.2")　#src(code4,"JTG/T 3310 表 4.4.2、5.3.2-1、5.3.5、6.2.1、6.3.1")　#src(code5,"JTG/T 3650 §6.15")　#src(carb,"Materials and Structures 2025")　｜　E33]


#pg[受拉层间距与国际方法对照]
#let cr=d.spacing_ref.first()
#part[26.1　保持作用不变，另查钢筋布置]
取 #src(cal,"Caltrans Bridge Design Practice 5.1（2024 年 6 月）") 第 5.1.4.2.2 节所列间距式。国内作用模型下，将恒载、含冲击汽车和不利人群按同一切口叠加，在全部工况取极值再乘 #num(d.factors.Ms)。控制点为 G#cr.beam，$u=#val(cr.u,4)$ m，工况为#cr.case。
$
 M_("对照") &= #num(d.factors.Ms) (#num(cr.g)+#num(cr.car)+#num(cr.walk)) \
    &= #num(cr.moment) " kN·m" .
$
按预制宽开裂换算截面计算应力，抗弯刚度只计 E1，取距梁底 $d_c$ 处的钢筋应变。取偏严的暴露系数 0.75，这一系数只用于本页的间距比较。取 $d_c$、$h$、$s$ 为 mm，$f_(s s)$ 为 MPa。由英寸、ksi 换算得
$
 beta_s &= 1 + d_c/(0.7(h - d_c)), quad f_(s s) = (E_s M_("对照") (h - d_c - x_("cr")))/(E_c I_("cr")), \
 s_("lim") &= (700 times 0.75 times 25.4 times 6.894757)/(beta_s f_(s s)) - 2d_c .
$
#tb((15%,12%,15%,21%,18%,19%),(
 ("钢筋","中心距底","系数 β","应力 MPa","允许间距","实配间距"),
 ..d.spacing_ref.map(o=>(o.mark,val(o.dc,0),val(o.beta,4),num(o.sig),num(o.allow),val(o.pitch,0)))
),pad:4pt)
#guide[最外层 E2 仅按两角处受弯筋计，未将中间两根抗扭筋计入有效间距。E1 取最下排，另作复查。弯矩进入应力式前由 kN·m 乘 10⁶ 转为 N·mm。]
#call[两排间距均小于对照值，且应力低于 0.6 × 400 = 240 MPa。该比较仅涉及受拉层间距。未采用美国荷载谱、材料体系和完整组合，不能作境外规范合格声明。]
#part[26.2　从首次建档到维修后重新评估]
#tb((27%,35%,38%),(
 ("依据","采用的做法","对应交付与后续条件"),
 ("fib MC2020  §10.2","把建造状态与维修后状态分档","逐根交接及事件编号，实测后建立基线"),
 ("FHWA  HIF-22-052","识别劣化途径和可换构件","冻融、渗水、支座更换与孔端复检"),
 ("IFC 4.3.2.0","交换构件身份、位置与几何","模型回读和工程软件试导入")
),pad:4pt,sz:9.3pt,al:(left,left,left))
#ref[#src(cal,"Caltrans §5.1.4.2.2")　#src(mc,"fib MC2020 §10.2.1.4、10.2.2.3")　#src(sl,"FHWA Service Life Design")　#src(bs,"buildingSMART")　｜　E34]


#pg[工程量、询价与产品阶段碳排放]
#part[27.1　计量先划清边界]
主梁与接缝按几何毛体积，横隔梁只计相邻腹板外表面之间的净段，钢筋按公称截面与轴线展开长度计。试算端板扣除各自的螺栓孔。表中 E 为 G3 内梁和右侧整缝，D 为三排横隔梁全幅，分别建账。
#let stock=csv("../实测与移交/空表/材料询价与碳因子.csv").slice(1)
#tb((13%,29%,32%,15%,11%),(
 ("项号","范围","材料","模型量","单位"),
 ..stock.filter(o=>not o.first().starts-with("C")).map(o=>(o.first(),o.at(1),o.at(2).replace("拌合物投影毛量","毛量").replace("钢筋理论质量","钢筋"),val(float(o.at(4)),4),o.at(3)))
),pad:4pt,al:(center,left,left,right,center),sz:9.45pt)
#guide[单片孔模排开体积 #val(b.bore,5) m³。内梁预制段含钢量 #num(b.pct) kg/m³。钢筋加工、开孔与材料损耗、孔浆、焊材、调平、保护罩、端锚加强、附属设施及临时工程需另计。]
#part[27.2　同一功能范围内比较]
#let edgevol=b.vpc + b.wet/2
全幅有四片内梁、两片边梁和五道缝。边梁先按预制翼宽 #num(b.edge) m 取重。以横隔梁三排各五格合计，梁板混凝土几何毛量为
$
 V &= 4 V_("内") + 2 V_("边") + 5 V_("缝") + 15 V_("格") \
   &= 4 times #val(b.vpc,4) + 2 times #val(edgevol,4) + 5 times #val(b.wet,4) + 15 times #val(b.vd/3,3) \
   &= #val(b.whole_v,4) " m"^3 .
$
同一内梁带中，将入围的 1950 mm 梁高降至 1900 mm，混凝土毛量减少 #val(d.options.at(1).volume - b.volume,4) m³，约为前者的 #pc(1 - b.volume/d.options.at(1).volume,n:2)。主筋配置相同，构造筋、施工难度和周转次数仍需分别核价。边梁钢筋量不可按内梁倍乘。
#part[27.3　按实际下单数量核价]
各材料分别计算 $C_i=Q_i p_i$ 与 $G_i=Q_i e_i$。到场价按同一币种、税费和交货地点比较。碳因子仅取相同产品类别规则和边界下的 A1～A3 资料，并核对每吨与每立方米的声明单位。
#call[当前未取得供应商有效报价、环境产品声明和实订量。保留实物清单和汇算方法，不报总价、全寿命碳排放或节碳率。]
#ref[#src(epd,"ISO 21930:2017 公开范围")　｜　材料询价与碳因子表。比较应覆盖相同的跨径、荷载、服役年限与可维护性。]


#pg[模型、图纸和检验资料的对应]
#part[28.1　从一根钢筋追溯到每段几何]
在 G3 的左支点截面定位 E、D。$u$ 沿桥向，$y$ 自梁顶向下，$z$ 沿梁线编号增大的方向。交换坐标为 $(X,Y,Z)=(u,z,h-y)$，单位 mm，原点在支点截面梁底。C 自成坐标系，不能叠入 E。尚无实桥控制网、坐标参考系和绝对高程。
#tb((14%,14%,15%,15%,19%,23%),(
 ("模型","钢筋","直段","弧段","钢筋 t","其他对象"),
 ..models.map(x=>(x.key,str(x.pieces),str(x.lines),str(x.arcs),val(x.mass/1000,4),if x.key=="C" {str(x.welds)+" 焊位"}else if x.key=="E" {str(x.holes)+" 腹板孔"}else{str(x.holes)+" 板孔"}))
),pad:4.8pt)
#guide[每根钢筋有唯一标识和构件号。实体沿直线、三点圆弧扫掠，半径取肋顶外包。算量按公称直径及钢材密度 7850 kg/m³，禁止将外包实体体积直接乘密度计量。焊位仅为中心线。]
#part[28.2　一次抽查的路径]
#let hbar=csv("../数字交付/D-逐根钢筋.csv").at(8)
在 E19 查 D-H-08。对应 #hbar.first()，在横隔梁组件模型中过滤同名 Tag。按“逐根钢筋”表中的 GlobalId 找回对象，再用“直线与圆弧”表中的序号还原路径。端部两列孔按 E-03 定位，端板用 E-04 对中，最后在“穿孔与压浆”表查同号的六行。
#tb((23%,37%,40%),(
 ("回读对象","已核实","不包含"),
 ("IFC 4.3 ADD2",str(models.map(x=>x.pieces).sum())+" 根钢筋及几何体，EXPRESS 报错 "+str(models.map(x=>x.express).sum())+" 条","螺纹、焊肉、绑丝、垫块及下部结构"),
 ("DXF 工程图",str(cad.segments)+" 段原生线弧、"+str(cad.dimensions)+" 个尺寸对象","完整制作图、加工调整值和现场签发"),
 ("离线浏览器","查看梁段、钢筋、弯矩和孔缘应力","真实变形、验收和加工控制")
),al:(left,left,left),pad:5pt,sz:9.65pt)
#call[曲线离散后的单根钢筋最大相对体积差 #pc(calc.max(..models.map(x=>x.max_mesh_error)),n:3)。E 预制段按解析扣孔体积 #val(models.at(1).pc_ref,5) m³，网格体积 #val(models.at(1).pc_volume,5) m³。交换前还应在接收方软件中抽查坐标、孔道、量纲和编号。]
#part[28.3　原型与实物的身份]
现场每片另赋实物号。记录实测坐标、仪器及校准号、原始证据、时间、记录人和复核人。结构变更后保留原版和前序事件。离线校对不验证证据真伪，也不代替责任人签认。
#ref[#src(bs,"buildingSMART IFC 4.3.2.0")　｜　IFC 与 DXF 回读结果、三套逐根表及记录使用说明。浏览器为辅助抽查视图。]


#pg[方案结论与首件验证顺序]
#part[29.1　推荐进入试验的方案]
选用 1900 × 420 mm 总高与腹板宽度，预制板宽 1540 mm、厚 280 mm，C50，正弯受拉筋 20Φ32 分五层，闭合双肢箍 Φ12。按已研究的作用包络，正截面、斜截面、剪扭、裂缝和挠度满足本册列明的判据。梁端、湿接缝、横隔梁与临时约束的试算给出了首件验证所需的力、几何尺寸和测点。
#call[正弯裂缝相对 0.16 mm 目标只余 #val(.16 - w.w,5) mm。该差值小于材料与构造偏差可能造成的变化。保留 1950 mm 高备选，取得材料试验、桥址和施工数据后整套复算，再决定是否定型。]
#part[29.2　按返工代价安排先后]
#tb((16%,26%,35%,23%),(
 ("时点","责任专业","必须取得的证据","不具备时"),
 ("立项前","业主、勘察、结构","环境、交通谱、限高、运输路径、支座与边梁条件","重定桥型和作用"),
 ("定型前","结构、锚具、试验","单根及群锚承压、疲劳与劈裂，填孔刚度、界面剪切、反复加载与防水","改锚固或改连接后重算"),
 ("预制前","钢筋、模板、混凝土","实筋试穿、回钩试装、三段试浇和剖切、孔模偏移","调整孔模和胎架"),
 ("首吊前","施工、监测、临时结构","同条件强度、吊索和支点、失撑复核、风控阈值和预案","不准起吊或摘钩"),
 ("封闭前","测量、检验、监理","逐孔记录、排气与压浆复验，结合面、温度和湿养证据","暂停对应孔列或浇筑段"),
 ("交工前","设计、检测、管养","成桥荷载试验方案、实测挠度与裂缝、顶升路径和初始档案","查因、复验、审签")
),pad:4pt,sz:9.5pt,al:(left,left,left,left))
#part[29.3　建立可回访的基准]
沿跨长布置 21 个标高点，另在双侧各设 7 个巡检区。交工时记录温度、支点、实测线形和裂缝底图。维修、更换或异常后单列新记录，关联上次位置和原图。发现支座脱空、新斜裂缝、渗水冻损或孔端异常时启动专项评估。
#call([本册可用于方案比较、复算和组织试验。未完成桥址专项、实物检验及工程审签。任何一项记录缺失，不能从模型筛查结果推导现场放行。],bad:true)
#ref[#src(code8,"JTG 5120—2021")　#src(sl,"FHWA HIF-22-052")　｜　交工与运营检查按适用规定和实际风险安排。表内为建议的专业分工。]


#pg[查证依据与复算索引]
#part[30.1　公路桥梁、材料与施工]
#tb((35%,65%),(
 ("文件与公开来源","本册采用的内容"),
 (src(code3,"JTG B01—2014"),"公路工程技术标准，第 6 章桥涵分类、使用年限"),
 (src(code2,"JTG D60—2015"),"公路桥涵设计通用规范，第 1、3、4 章布置与作用"),
 (src(code6,"JTG 2120—2020"),"公路工程结构可靠性设计统一标准，表 3.4.2 与组合"),
 (src(code1,"JTG 3362—2018"),"公路钢筋混凝土及预应力混凝土桥涵设计规范，第 3～9 章、附录 B"),
 (src(code4,"JTG/T 3310—2019"),"公路工程混凝土结构耐久性设计规范，第 4～6 章"),
 (src(code7,"JTG/T 3365-05—2022"),"公路装配式混凝土桥梁设计规范，第 5.2.7 条湿接缝"),
 (src(code5,"JTG/T 3650—2020"),"公路桥涵施工技术规范，第 4、6、17 章"),
 (src(code9,"JT/T 4—2019"),"公路桥梁板式橡胶支座，核对产品标准名称及状态"),
 (src(code8,"JTG 5120—2021"),"公路桥涵养护规范，检查与养护工作衔接"),
),al:(left,left),sz:9.65pt,pad:3.5pt)
#guide[钢筋按 GB 1499.1—2024、GB 1499.2—2024 核对公称规格及供货。试验另核 #src("https://xxgk.mot.gov.cn/jigou/glj/202011/t20201119_3491866.html","JTG 3420—2020")、GB/T 50082 和 JGJ/T 283。实施前查 #src(catalog,"交通运输部标准目录") 及后续公告、当地规定、合同和适用强制性要求。]
#part[30.2　方法与公开文献]
#tb((35%,65%),(
 ("资料","用途"),
 (src(cal,"Caltrans BDP 5.1 · 2024"),"第 5.1.4.2.2 节，受拉层钢筋间距及单位转换"),
 (src(stbl,"FHWA NHI 130102"),"施工中结构稳定的核查思路，支撑受力另算"),
 (src(sl,"FHWA HIF-22-052"),"Service Life Design Reference Guide，劣化与维护"),
 (src(mc,"fib Model Code 2020"),"第 10.2 节目录，建造档案与更新档案的组织"),
 (src(carb,"Materials and Structures"),"2025 年，DOI 10.1617/s11527-025-02914-4，碳化"),
 (src(bs,"IFC 4.3.2.0"),"IFC4X3_ADD2，梁、孔、钢筋、连接及计量"),
 (src(epd,"ISO 21930:2017"),"建筑和土木工程产品环境声明的适用范围")
),al:(left,left),sz:9.6pt,pad:3.5pt)
#part[30.3　沿数据回查图文]
#guide[模型与车位查 E01～E06、E18、E30～E31。应力、变形和支承查 E07～E11、E17、E21～E23、E32、E34～E35。构造查 E12～E16、E19、E24～E29。计算判据查 E20，调查阈值查 E33。接下来的四张会审图按 A3 原尺寸打印，选择实际大小。]
#ref[本册承载力单位为 kN 和 kN·m，应力为 MPa。图示尺寸以 mm 为主。公开资料链接随发布机构变更，以标准编号、名称及版本核实。]

