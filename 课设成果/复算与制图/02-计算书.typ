#import "版式.typ": *
#import "参数.typ": *
#set document(title:info.title+" | 设计计算书",author:info.name,description:info.school+" "+info.course+"，第 "+str(info.group)+" 组")
#show: layout
#align(center)[
 #v(8mm)
 #text(font:("Kaiti SC","Songti SC"),size:28pt,weight:"bold",tracking:4pt)[#info.school]
 #v(6mm)
 #sans(info.department,sz:14pt,color:gray)
 #v(17mm)
 #text(size:28pt,tracking:6pt,weight:"bold")[课程设计计算书]
 #v(8mm)
 #line(length:87%,stroke:.95pt+accent)
 #v(5mm)
 #sans(info.title,sz:18pt,b:true,color:accent)
 #v(4mm)
 #sans(info.course+"　　标准跨径 "+str(g.std)+" m　　参数序号 "+str(info.group),sz:10.6pt,color:gray)
 #v(15mm)
 #block(width:123mm)[
   #row("学生姓名",info.name)
   #v(4mm)
   #row("学　　号",info.student)
   #v(4mm)
   #row("专　　业",info.major)
   #v(4mm)
   #row("班　　级",info.className)
   #v(4mm)
   #row("授课学院",info.teaching)
   #v(4mm)
   #row("指导教师",info.teacher)
 ]
 #v(1fr)
 #let date=info.date.split(".")
 #let year=date.first().clusters().map(c=>"〇一二三四五六七八九".clusters().at(int(c))).join()
 #text(size:13pt)[#(year)年#numbering("一",int(date.last()))月]
 #v(4mm)
 #sans("第二组　　二级　　C35　　HRB400　　Ⅱ类环境　　100 年",sz:9.8pt,color:gray)
 #v(6mm)
]
#pagebreak()
#heading(numbering:none,outlined:false)[目录]
#context {
  let body-p = query(<body>).first().location().page()
  let topics = query(heading.where(outlined:true)).filter(it=>it.level<=2)
  let split = topics.position(it => it.at("label",default:none) == <make>)
  if split==none {split=topics.len()}
  grid(columns:(1fr,1fr),column-gutter:8mm,
    contents-column(topics.slice(0,split),body-p),
    contents-column(topics.slice(split),body-p))
}
#v(1fr)
#note[本书采用第 2 组设计资料。第 1 章汇总设计参数与计算结果。M-01 用于核对弯起位置，S-01 为主梁配筋图，S-02 补充梁端和骨架的放样尺寸。]
#mini[正文页码从任务书开始。目录条目可点击。手写成册时按实际页码重编目录，草图用铅笔，弯矩图另绘于 4 开米格纸。]
#pagebreak()
#include "前置资料.typ"
#pagebreak()
#let f(x,n)=if x==none {"—"} else {value(x,nd:n)}
#let v2(x)=f(x,2)
#let v1(x)=f(x,1)
#let v3(x)=f(x,3)
#let v4(x)=f(x,4)
#let s0(x)=f(x,0)
#let sci(x,n,p) = $#f(x/calc.pow(10,p),n) times 10^#p$
#let refn(no,pg,it)=text(fill:accent,link(no+"#page="+str(pg),it))
#let jt(pg,t)=refn(code1,pg,t)
#let jm(pg,t)=refn(code2,pg,t)
#let dur(pg,t)=refn(code4,pg,t)
#let sec(it)=block(sticky:true,inset:(top:5pt,bottom:2pt),above:15pt,below:9pt)[#sans(it,sz:12pt,b:true,color:accent)]
#let small(t)=block(width:100%,inset:(y:3pt),above:9pt,below:9pt)[#set text(size:11.55pt);#set par(leading:10.8pt,spacing:10pt);#t]
#let key(t)=sans(t,sz:10pt,b:true,color:accent)
#let list2(arr)=arr.map(x=>v2(x)).join("、")
#set text(size:11.75pt)
#show math.equation.where(block:true):set block(above:13pt,below:13pt)
#set par(leading:10.5pt,spacing:10pt)
= 设计依据与适用条件 <design>

== 设计对象与基本参数
设计一片装配式钢筋混凝土简支 T 形内主梁。主梁采用两片多层焊接钢筋骨架，按纵桥向平面内的弯曲与剪切受力计算。除另注外，长度用 mm，力用 kN，弯矩用 kN·m，应力用 MPa。
#tab((31mm,1fr,1fr,1fr),(
 ([设计项目],[取值],[设计项目],[取值]),
 ([标准跨径],[#g.std m],[计算跨径],[#g.L mm]),
 ([主梁预制长度],[#g.L0 mm],[主梁间距],[#g.bi mm]),
 ([设计安全等级],[#info.grade],[结构重要性系数],[$gamma_0=1.0$]),
 ([梁体混凝土],[#P.grade],[纵向主筋],[#info.main]),
 ([钢筋骨架],[焊接],[双肢箍筋],[#info.tie]),
 ([设计使用年限],[#info.life 年],[环境类别],[#info.env 类]),
),sz:9.55pt,pad:4.85pt)
#note[计算跨径取两端支座中心线间距。支座至端面距离为 $(#g.L0 - #g.L)/2=#g.a$。标准跨径用于桥梁分类，预制长度用于工程量及起吊自重计算。]

== 截面尺寸与计算模型
#small[
*横断面。* 梁高 #g.h，腹板宽 #g.b，翼板总宽取 #g.bi。翼缘悬臂端厚 #P.edge，根部厚 #g.root。单侧悬出 $(2100-200)/2=950$，板底自腹板边缘向外按 $80/950$ 直线升高。腹板净高 $1500-160=1340$，小于 $15b=3000$。翼根厚 $160>=h/10$，梁肋宽 $200>=160$。纵横向尺寸见图 1。

*作用与支承。* 按 #jm(5,[JTG D60 表 1.0.5]) 和 #refn(code3,26,[JTG B01 表 6.0.2])，单孔标准跨径 20 m 按中桥处理，公路等级暂取一级。使用阶段按简支体系计算，采用已分配至内主梁的作用效应。梁端支承按局部平衡模型另核。

*制作与环境。* 取工厂预制、全强度后兜底起吊，吊点与支座中心线重合。按 #dur(20,[JTG/T 3310 表 4.4.2]) 取微冻、中度饱水、无盐环境，裂缝宽度按Ⅱ-C 控制。
]
#sec[跨中控制结果与单片梁用量]
#cap[跨中弯矩用 kN·m，裂缝、挠度和预拱度用 mm]
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([基本组合],[正截面抗力],[最大裂缝],[可变挠度],[预拱度],[混凝土 / m³]),
 (v2(P.Md),v2(sa.Mu),v4(A.f.widths.last().w),v2(A.w.wq),v1(A.w.adopt),f(P.vol,5))
),sz:9.2pt,pad:4.5pt)
#small[钢筋按轴线净长汇总，每片梁 HRB400 为 #v2(g.steel.by.HRB400) kg，HPB300 为 #v2(g.steel.by.HPB300) kg。纵桥向坐标 $u$ 从左支座中心向跨中量，$y$ 从梁顶向下，$z$ 自腹板中心向右。截面尺寸见 S-01，梁端弯弧和焊缝定位见 S-02。]
#mini[下文以 3362 指 JTG 3362—2018，以 D60 指 JTG D60—2015。蓝色条文链接可打开规范相应 PDF 页。]

#pagebreak()
= 作用效应组合
== 题给作用与截面面积
取跨中恒载 $G$、汽车计冲击 $Q_I$、不计冲击 $Q$ 及人群 $P$。支点、跨中剪力为题给基本组合设计值，约定尚未乘 $gamma_0$，不再分项放大。以一级公路中桥为计算假设，设计使用年限 100 年，$gamma_L=1.0$。
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$G$],[$Q_I$],[$Q$],[$P$],[$V'_0$],[$V'_(L/2)$]),
 (v2(g.G),v2(g.Qi),v2(g.Q),v2(g.P),v2(g.V0),v2(g.Vh))
),pad:5pt)
肋外翼板厚度线性变化，平均厚度 $h'_f=(160+80)/2=120$。按腹板和两侧梯形面积求主梁的混凝土毛面积。
$ A_c &= b h+(b_i-b) h'_f \
    &=200 times 1500+1900 times 120 \
    &=#s0(P.A) " mm"^2 $
按预制长求单片梁体积。梁上的附加永久作用已包含在任务书给定的恒载弯矩内，使用阶段不再另加主梁自重。
$ V_c=0.528 times 19.96=#f(P.vol,5) " m"^3 $
#mini[汽车冲击系数按表内两数反算为 $mu=963.47/808.60-1 approx #v4(g.Qi/g.Q - 1)$。基本组合直接用已含冲击的 963.47。]

== 跨中弯矩和端部剪力
按 #jm(23,[D60 第 4.1.5 条])、#jm(25,[第 4.1.6 条])。主梁采用车道荷载，汽车为主导可变作用。记 $M_*$、$V_*$ 为包含重要性系数的验算需求。后续作图和验算均只计一次。
#block[
#set par(leading:5.4pt)
$ M_* &= gamma_0 [1.2G + 1.4(Q_I + 0.75 P)] \
     &=1.0 times [1.2 times #v2(g.G)+1.4 times (#v2(g.Qi)+0.75 times #v2(g.P))] \
     &= #v4(P.Md) " kN·m" \
 M_s &= G+0.7Q+0.4P \
     &= #v2(g.G)+0.7 times #v2(g.Q)+0.4 times #v2(g.P) \
     &= #v2(P.Ms) " kN·m" \
 M_l &= G+0.4(Q+P) \
     &= #v2(g.G)+0.4 times (#v2(g.Q)+#v2(g.P)) \
     &= #v2(P.Ml) " kN·m" $
]

#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([所在截面],[$M_d$],[$M_*$],[频遇 $M_s$],[准永久 $M_l$],[$V_*$ / kN]),
 ([支点],[0],[0],[0],[0],v2(P.V0)),
 ([跨中],v2(P.m0),v2(P.Md),v2(P.Ms),v2(P.Ml),v2(P.Vh)),
),sz:9.6pt,pad:5pt)
#mini[理想简支模型支点弯矩为零。支点及跨中 $V_*=gamma_0 V'$，重要性系数按二级取 1.0。频遇和准永久组合的汽车荷载均不计冲击，人群系数均为 0.4。]

#pagebreak()
== 支座至跨中的效应包络
左支座中心为 $u=0$，跨中为 $H=L/2=9800$。左端面 $u=-180$。右半跨以 $L-u$ 镜像。全梁正弯矩向下作图，剪力取相应半跨的幅值。题设给出两条独立包络。
$ phi(u)=u(19600-u)/9800^2 =1-(1-u/9800)^2 $
$ M_*(u)=M_* phi(u), wide V_*(u)=V_*(0)-[V_*(0)-V_*(H)] u/H $
频遇及准永久弯矩也用 $phi$ 插值。以四分点为例，$phi(4900)=0.75$，得 $M_*=#v2(P.Md*0.75)$，$V_*=#v2((P.V0+P.Vh)/2)$。
#let factor(u)=u*(g.L - u)/calc.pow(g.H,2)
#let force(p,u)=p.V0 + (p.Vh - p.V0)*u/g.H
#let stations=(0,750,..g.bends.map(t=>t.T),4900,7350,9800)
#cap[半跨控制截面　弯矩单位 kN·m，剪力单位 kN]
#tab((1fr,.92fr,1fr,1fr,1fr,1fr,1fr),(
 ([$u$ / mm],[$phi(u)$],[$M_*$],[$M_s$],[$M_l$],[$V_*$],[$V_"eq"$]),
 ..stations.map(u=>(v2(u),v4(factor(u)),v2(P.Md*factor(u)),v2(P.Ms*factor(u)),v2(P.Ml*factor(u)),v2(force(P,u)),v2(A.node.R*(1 - u/g.H)))),
),sz:9.6pt,pad:4.4pt,accent-row:9)
#art("03-shear","图 2　半跨剪力。点划线为等效均布工况，虚线为仅计混凝土和箍筋的抗力下界。",w:94%)
#small[以相同跨中弯矩构造补充均布工况，求导得 $V_"eq"=2000M_* (1-u/H)/H$。支点处为 #v2(A.node.R) kN。设计采用表 2 剪力，另以两条曲线的较大值核对箍筋和梁端。二者代表不同工况，不叠加。]

#pagebreak()
= 正截面设计与复核
== 材料和有效翼缘
按 #jt(14,[3362 第 3 章])。$f_("ck")$、$f_("tk")$ 为混凝土轴心抗压及抗拉强度标准值，$f_("cd")$、$f_("td")$ 为相应设计值。$E$ 为弹性模量，均以 MPa 计。
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([等级],[$f_("ck")$],[$f_("tk")$],[$f_("cd")$],[$f_("td")$],[$E_c$]),
 (P.grade,v1(P.fck),v2(P.ftk),v1(P.fcd),v2(P.ftd),s0(P.E))
),pad:5pt)
HRB400 主筋 $f_("sk")=400$，$f_("sd")=330$，$E_s=2.00 times 10^5$。HPB300 箍筋 $f_("sk")=300$，$f_("sv")=250$。普通钢筋混凝土受弯构件，不计受压钢筋的有利贡献。

按 #jt(22,[第 4.3.3 条])，悬臂宽 950。将端厚以上的线性加厚视为承托，根部增厚 $h_h=160-h'_1$，计入长度 $b_h=min(950,3 h_h)$。中梁取
$ b'_f=min(L/3,b_i,b+2 b_h+12 h'_1). $
$ b_h=min(950,3 times 80)=#P.haunch $
$ b'_f=min(6533.33,2100,200+2 times 240+12 times 80)=#P.bf $
#mini[承载力和应力验算按受压翼缘有效宽度。材料数量按梁体全宽 2100 计算。]
== 试求跨中所需钢筋面积
先估 $a_s=25+8+0.07 times 1500=138$，$h_0=1362$。取等厚翼板 $h'_f$ 作初算。按 #jt(31,[第 5.2.2、5.2.3 条])，界限弯矩 $M_f=f_("cd") b'_f h'_f (h_0-h'_f/2) times 10^(-6)$。若 $M_* <= M_f$，先按宽度为 $b'_f$ 的矩形求解。
$ x = h_0 - sqrt(h_0^2 - (2 times 10^6 M_*)/(f_("cd") b'_f)), wide A_("s,req")=(f_("cd") b'_f x)/f_("sd") $
$ M_f=16.1 times 1640 times 120 times (1362-60) times 10^(-6)=#v2(A.f.limit)>#v2(P.Md) $
$ x=1362-sqrt(1362^2-2 times #v4(P.Md) times 10^6/(16.1 times 1640))=#v3(A.f.x) $
$ A_("s,req")=16.1 times 1640 times #v3(A.f.x)/330 approx #v2(A.f.req) " mm"^2 $
#small[该面积是基于估算有效高度的抗弯需求。实际选筋还要兼顾裂缝宽度、弯起顺序和端部空间，试配后按各排实配位置重算。]

#pagebreak()
== 纵向主筋试配
在腹板内布置两片焊接骨架，每片各排钢筋轴线均在同一纵竖平面。先比较四种跨中正截面。试配统一取最下排轴线距底 53.5，用各自的带肋外径排布，以相同的裂缝公式复核。
#tab((1.3fr,1.1fr,1fr,1.13fr,1fr,1.25fr),(
 ([跨中试配],[$A_s$ / mm²],[$M_u$],[$M_u-M_*$],[裂缝 / mm],[判别]),
 ..("10Φ28","12Φ28","10Φ32","混合 12 根").enumerate().map(k=>{
  let t=A.f.trial.at(k.at(0))
  (k.at(1),v2(t.As),v2(t.Mu),v2(t.Mu - P.Md),f(t.w,6),("抗弯不足","裂缝超限","名义值满足","采用").at(k.at(0)))
 })
),sz:9.3pt,pad:4.7pt,accent-row:4)
#small[12Φ28 的裂缝为 #f(A.f.trial.at(1).w,6) mm，超过 0.20 mm。10Φ32 的名义余量仅 #f(0.20 - A.f.trial.at(2).w,5) mm。采用混合 12 根。第二排用 Φ25，给梁端箍肢留出净距。第三排用 Φ22，使空间转弯能置于翼板内。]
#art("02-section","图 3　跨中截面和梁底放大图。两片焊接骨架的中心距为 78.5 mm。")
#cap[两片骨架共同计算，每排两根。$a_i$ 自梁底量，$y_i$ 自梁顶量。]
#tab((1fr,1fr,1fr,1fr,1fr,1.42fr,1.45fr),(
 ([编号],[直径],[外包径],[$a_i$],[$y_i$],[$A_i$ / mm²],[$A_i a_i$ / mm³]),
 ..range(6).map(i=>{
   let ar=g.As.at(i)
   let y=g.Y.at(i)
   ("N"+str(i+1),g.D.at(i),v1(g.OD.at(i)),v2(g.h - y),v2(y),v2(ar),s0(ar*(g.h - y)))
 })
),sz:9.35pt,pad:4.3pt)
#mini[公称直径用于受力与计重。按 GB 1499.2—2024 表 3 的公称内径加两倍横肋高度定位，实际产品须按实测外包径试拼。]

#pagebreak()
== 跨中正截面与适筋条件
共配 8Φ32、2Φ25、2Φ22，总面积与合力点为
$ A_s &= pi/4 sum n_i d_i^2 \
    &=pi/4 (8 times 32^2+2 times 25^2+2 times 22^2) \
    &=#v2(sa.As) " mm"^2 $
$ a_s=(sum A_i a_i)/(sum A_i)=#v3(sa.ac), wide h_0=1500-a_s=#v3(sa.h0). $
按单筋截面计算，拉力 $F_s=10^(-3) f_("sd") A_s=#v2(sa.force)$ kN。压力平衡 $f_("cd") b'_f x=10^3 F_s$，对受压合力点取矩，得
$ x &= (f_("sd") A_s)/(f_("cd") b'_f) \
  &= (330 times #v2(sa.As))/(16.1 times 1640) \
  &=#v3(sa.x) " mm"<120 " mm" $
$ M_u &= f_("sd") A_s (h_0 - x/2) times 10^(-6) \
    &=330 times #v2(sa.As) times (#v3(sa.h0)-#v3(sa.x)/2) times 10^(-6) \
    &approx #v2(sa.Mu) " kN·m" $
#tab((1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$x$],[$x/h_0$],[$x/y_6$],[$xi_b$],[$M_u$],[$M_*$],[余量]),
 (v2(sa.x),v4(sa.xi),v4(sa.topXi),[0.53],v2(sa.Mu),v2(P.Md),v2(sa.Mu - P.Md))
),pad:5pt)
#small[按 #jt(30,[第 5.2.1 条])，HRB400 取 $xi_b=0.53$。即使按最靠近受压边缘的第 6 排 $y_6=#v1(g.Y.last())$ 复核，仍有 $x / y_6 < xi_b$。钢筋分层不同，不将各排一概放在重心处判断屈服。]
#sec[最小配筋率]
按 #jt(108,[第 9.1.12 条])，百分数按腹板宽计算。$P=100A_s/(b h_0)$，$P_min=max(0.2,45 f_("td")/f_("sd"))$。下限为 #v4(A.f.minP)%。跨中实配 #v3(sa.P)%，支点仅计 N1、N2 时为 #v3(A.f.sec.first().P)%，两者均高于下限。
#sec[线性变厚翼板的实际压区]
#small[有效宽度内最薄处 $t_e=160-80 times (1640-200)/1900=#v2(A.f.effectiveTop)$，略小于等厚法的 $x$。故另按实际轮廓积分。设 $a=x-t_e$，在 $t_e$ 以下从矩形扣掉两侧三角形，其合计面积为 $A_t=1900a^2/(2 times 80)$。]
$ 16.1 (1640 x - A_t) = 330 A_s, wide y_c=(1640x^2/2-A_t (t_e+2a/3))/(1640x-A_t) $
#small[解得 $x=#v3(sa.trueX)$，$y_c=#v4(sa.h0 - sa.trueMu*1000/sa.force)$。故 $M_u=F_s (h_0-y_c)/1000=#v3(sa.trueMu)$ kN·m。]
#note[等厚翼板与实际斜底均满足跨中抗弯。米格图按课程等厚法标注，实际抗力比图示值低 #v3(sa.Mu - sa.trueMu) kN·m。]

#pagebreak()
= 抗剪配筋设计
== 截面尺寸与剪力分配
按 #jt(36,[第 5.2.11 条])，取全梁最小有效高度 $h_(0,min)=#v2(sa.h0)$ 和腹板宽 200。按 #jt(37,[第 5.2.12、5.2.13 条])，本梁为钢筋混凝土简支梁，异号弯矩系数及预应力系数均取 1，受压翼缘影响系数取 1.1。
$ V_max=0.51 times 10^(-3) sqrt(f_("cu,k")) b h_(0,min), quad V_lim=0.50 times 10^(-3) f_("td") b h_(0,min) $
#tab((1fr,1fr,1fr,1fr,1fr,1.25fr),(
 ([$V_*(0)$],[$V_max$],[$V_lim$],[$u_"lim"$],[$V_*(750)$],[$0.90 V_*(750)$]),
 (v2(P.V0),v2(A.s.cap),v2(A.s.lim),v1(A.s.ulim),v2(A.s.Vprime),v2(A.s.share))
),sz:9.65pt,pad:5.3pt)
$V_*(0)<V_max$，截面尺寸足够。解 $V_*(u_"lim")=V_lim$。从该点向跨中可按构造配置，但本梁保留通长箍筋。分配起算位置为 $h/2=750$，令混凝土与箍筋承担 90%，大于 60% 下限。其余 10% 由弯起钢筋承担。
#sec[试算箍筋间距]
采用 HPB300 双肢 φ8，$A_("sv")=2 times pi 8^2/4=#v3(g.av)$ mm²。$h_0(750)=#v2(A.f.sec.first().h0)$，$P= #v4(A.f.sec.first().P)$。令 $V_c=0.90 V_*(750)$，$P_c=min(P,2.5)$，按式（5.2.13-1）
$ S_v=(0.2 times 10^(-6) times 1.1^2(2+0.6P_c) sqrt(f_("cu,k")) A_("sv") f_("sv") b h_0^2)/V_c^2. $
#tab((1.03fr,1fr,1fr,1.47fr,1.47fr),(
 ([$A_("sv")$ / mm²],[$V_c$ / kN],[$S_v$ / mm],[按 100% 分担时],[分割线交点 $u$]),
 (v3(g.av),v2(A.s.share),v2(A.s.svmax),v2(A.s.allShare),v2(A.s.usplit))
),pad:5pt)
#small[从支座向跨中 2300 内按最大间距 95 控制，其余 125。较大间距处 $rho_("sv")=#v3(g.av)/(200 times 125)=#v3(100*A.s.lower.last().rho)%$，大于 HPB300 的 0.14%。由最小配箍率得 $S_v <= #v2(A.s.svminBound)$，同时 $S_v <= min(h/2,400)$。箍筋直径 $8 >= max(8,32/4)$。]
#sec[代入算例与数量]
$ S_v=(0.2 times 10^(-6) times 1.1^2(2+0.6 times #v4(A.f.sec.first().P)) sqrt(35) times #v3(g.av) times 250 times 200 times #v2(A.f.sec.first().h0)^2)/#v3(A.s.share)^2 approx #v2(A.s.svmax) $
#small[距端面 31 设首箍，净保护层 27。依次排 $105+2 times 95+74+26 times 80+60 times 125$，连首距共 9980。前两箍在支座外，$u=-149,-44$。半梁 91 道，跨中共用，全梁 $2 times 91-1=#g.ties.len()$ 道。]
#note[一般区即使按最不利分配 100% 试算，125 仍小于计算间距 #v2(A.s.allShare)。加密长度 2300 大于一倍梁高，且间距小于 100。]

#pagebreak()
== 弯起钢筋的面积与位置
按 #jt(39,[式（5.2.13-2）])，取 $alpha=45 degree$，HRB400。首排取 $s=h/2$，以后的排取前一排的理论下折点 $B$。在剪力包络图上扣去水平分割线，负值取零。
$ V_("sb")=max(0,V_*(s)-V_c), wide A_("sb,req")=V_("sb")/(0.75 times 10^(-3) f_("sd") sin alpha) $
#tab((16mm,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([主筋],[$s$],[$V_*(s)$],[$V_("sb")$],[所需面积],[实配面积],[抗剪力]),
 ..A.s.shares.map(r=>(r.id,v2(r.s),v2(force(P,r.s)),v2(r.Vs),v2(r.req),v2(r.have),v2(r.cap)))
),pad:4.65pt,sz:9.2pt)
#small[首排所需面积为 $#v3(A.s.shares.first().Vs)/(0.75 times 10^(-3) times 330 times sin 45 degree)=#v2(A.s.shares.first().req)$ mm²，实配 2Φ22。N5、N6 按弯矩变化和骨架布置弯起。不增设专用斜筋，不设浮筋。]
#art("04-bend","图 4　弯起布置与半跨包络示意。绿色阶梯为水平主筋计算下界。",w:96%)
#sec[上、下折点及实际下切点]
记 $U$ 为上折点，$B=U+y_i-y_t$ 为下折点，$C=U+750-y_t$ 为主筋与梁轴的交点。斜段转入底部水平段的圆弧切点 $T=B+R tan(22.5 degree)$，$R=10.5d+6$。各数均为自支座向跨中量取的横坐标。
#tab((14mm,1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([编号],[$y_t$],[$y_i$],[$R$],[$U$],[$C$],[$B$],[$T$]),
 ..g.bends.map(r=>(r.id,v1(r.yt),v2(r.y),s0(r.R),s0(r.U),v2(r.C),v2(r.B),v2(r.T)))
),pad:4.3pt,sz:9.2pt)
#mini[N3 顶部由斜向转至横桥向，纵剖面上端投影落在支座中心。N4～N6 顶部转为纵向，与 N7 在一直线上下贴合。]

#pagebreak()
= 沿梁抗弯与弯起位置
== 各级抵抗弯矩
由支座向跨中，计入的底部主筋由两排逐步增至六排。每排两根。对各排重新计算合力点，避免将弯起钢筋的贡献按总面积简单均摊。设保留 $k$ 排，
$ A_(s,k)=sum_(i=1)^k A_i, quad h_(0,k)=(sum_(i=1)^k A_i y_i)/A_(s,k), quad x_k=(330 A_(s,k))/(f_("cd") b'_f), $
$ M_(u,k)=330 A_(s,k)(h_(0,k)-x_k/2) times 10^(-6). $
#tab((.65fr,1.1fr,1.12fr,1fr,1fr,1fr,1.1fr,1.1fr),(
 ([$k$],[$A_(s,k)$],[$h_(0,k)$],[$P$ / %],[$x_k$],[$M_u$],[$Delta M_u$],[$u_k$]),
 ..A.f.sec.map(r=>(r.k,v2(r.As),v2(r.h0),v3(r.P),v2(r.x),v2(r.Mu),v2(r.delta),v2(r.full)))
),pad:5.6pt,sz:9.3pt)
#sec[水平段分区下界]
半跨内 $M_*(u)$ 递增。为避免在圆弧内高估抗力，从支座起只数已经到达下部水平切点的钢筋。取每段的右端左极限，后续切入的钢筋在这一点仍不计。最后一段取跨中。
#tab((.7fr,1.08fr,1.12fr,1fr,1fr,1fr,1fr),(
 ([$k$],[左端],[右端],[$phi$],[需求],[抗力],[余量]),
 ..A.f.tests.enumerate().map(pair=>{let (i,r)=pair;(r.k,v2(if i==0 {0}else{A.f.tests.at(i - 1).u}),v2(r.u),v4(factor(r.u)),v2(r.M),v2(r.Mu),v2(r.reserve))})
),pad:5.6pt,sz:9.38pt,accent-row:2)
#let control(r)=r.f.tests.sorted(key:t=>t.reserve).first()
#small[最小余量出现在 N4 下切点靠支座的一侧。此时仍只计 N1～N3，$M_u=#v2(control(A).Mu)$。取 $u=#v2(control(A).u)$，$M_* = #v2(P.Md) phi(u)=#v2(control(A).M)$，余量 #v2(control(A).reserve) kN·m。四分点 4900 已越过最后一个下切点，故其截面与跨中相同。]
#sec[四开米格图的画法]
#small[用共同横坐标，横向比例 1∶25，纵向每毫米为 20 kN·m。以左支座为原点，将各 $C_i$ 和 $B_i$ 向下投影，分别落在 $M_(u,i-1)$ 和 $M_(u,i)$ 水平线上。两点连成斜线，再用水平线连接相邻排。图中同时标出 $T_i$ 所控制的阶梯下界，包络不得越过任一抗力线。]

#pagebreak()
== 不需要点、充分利用点与弯起控制
各级水平线与包络在半跨内的交点
$ u_k=9800(1-sqrt(1-M_(u,k)/M_*)), wide 0<=M_(u,k)<=M_*. $
对于第 $i$ 排，$u_(i-1)$ 是不需要点，$u_i$ 是充分利用点。若抗力高于跨中最大需求，则相应方程无实交点。表中以“—”表示，全段仍按前页验算。
#sec[按第 9.3.10 条复核]
采用支座向跨中为正。梁轴交点应位于不需要点的支点一侧，即 $C_i<=u_(i-1)$。理论折点的 $s_1=u_i-B_i$ 应不小于 $h_(0,i)/2$。再以离支座更远的切点 $T_i$ 复算，表中末列为 $u_i-T_i-h_(0,i)/2$。
#tab((.72fr,.92fr,1.04fr,1.04fr,1.15fr,1.02fr,1fr,1.12fr),(
 ([弯筋],[$C_i$],[不需要],[充分利用],[$u_(i-1)-C_i$],[$s_1$],[$h_0/2$],[切点余量]),
 ..A.f.tests.slice(0,4).enumerate().map(pair=>{let (i,t)=pair;(t.name,v2(g.bends.at(i).C),v2(t.un),v2(t.uf),v2(t.out),v2(t.s1),v2(t.half),v2(t.clear))})
),sz:9.25pt,pad:6pt)
#small[例如 N3，$C_3=709 < #v2(A.f.tests.first().un)$。由 $u_3=#v2(A.f.tests.first().uf)$ 减 $B_3=#v2(g.bends.first().B)$，得 $s_1=#v2(A.f.tests.first().s1)$。改用实际切点尚余 #v2(A.f.tests.first().clear) mm。]
#small[保留 5 排时抗力已高于跨中需求，故 N5 无充分利用点，N6 无需靠抗弯交点定位。两者仍须符合剪力和锚固构造，并按沿梁裂缝复核结果约束下切点。]
#sec[逐排搭叠]
#tab((1fr,1fr,1fr,1.18fr,1.23fr),(
 ([相邻两排],[前排 $B$],[后排 $U$],[理论搭叠],[斜直段投影搭叠]),
 ..range(1,4).map(i=>{let t=A.f.tests.at(i);let r=g.bends.at(i);let prev=g.bends.at(i - 1);(prev.id+"、"+r.id,v2(prev.B),s0(r.U),v2(t.overlap),v2(t.overlapLine))})
),sz:9.4pt,pad:4.6pt)
#small[首排上弯位于 $u=0$。后排 $U$ 均未越过前排 $B$。把圆弧剔除后，用前排斜直段终点减后排斜直段起点，最小仍有 #v2(A.f.tests.at(3).overlapLine) mm。弯筋均由主筋弯起。]

#pagebreak()
= 斜截面抗剪复核
== 水平投影长度
按 #jt(34,[第 5.2.8 条])，检查支座内 $h/2$、弯起点及变箍处。本梁腹板等宽，受拉区无截断点。各弯筋查 $B$ 与 $T$，另查 $s=146、220、2300$ 三处变箍点，半跨共 12 处。令 $s$ 为起点，$t=s+c$ 为剪压端。从 $t_0=s+h_0(s)$ 开始计算，按 #jt(36,[式（5.2.10）]) 回代。
$ m_i=(1000 M_*(t_i))/(V_*(t_i) h_0(t_i)), quad c_i=0.6 min(m_i,3) h_0(t_i), quad t_(i+1)=s+c_i $
#small[每轮按剪压端已进入水平段的钢筋重算 $h_0$。下表列出 $s=750$ 全部试算。两包络按相同位置配对用于课程计算。再用分区抗力下界复核，逐段检查最不利剪力。]
#let ex=A.s.checks.at(2)
#tab((.7fr,1fr,1fr,1fr,1fr,.88fr,1fr,1fr),(
 ([轮次],[$t_i$],[$h_0$],[$M_*$],[$V_*$],[$m_i$],[$c_i$],[残差]),
 ..ex.trace.enumerate().map(pair=>{let r=pair.at(1);(pair.at(0),v2(r.t),v2(r.h0),v2(r.M),v2(r.V),v3(r.m),v2(r.C),v2(r.res))})
),sz:9pt,pad:4.05pt,accent-row:ex.trace.len())
#mini[残差 $t_i-s-c_i$，长度均用 mm。到 $m_i >=3$ 后取 3，最终 $c=#v2(ex.C)$，$t=#v2(ex.t)$。前两个变箍点按实际 $m$，其余 10 处取 3。]
#sec[抗力取值]
#small[按 #jt(35,[第 5.2.9 条])。取斜截面范围内纵筋率下限 $P_c$，箍距统一按不利的 125。$rho_("sv")=A_("sv")/(b S_v)$。无预应力，$V_u=V_("cs")+V_("sb")$。]
$ V_("cs")=0.45 times 10^(-3) times 1.1 b h_0(t) sqrt((2+0.6P_c) sqrt(f_("cu,k")) rho_("sv") f_("sv")) $
$ V_("sb")=0.75 times 10^(-3) f_("sd") sum A_("sb") sin theta $
#mini[下页的 $m$ 列列出限幅前数值。先找与斜截面相交的弯起筋，再在剪压端对应正截面取切线角，最后按弯起筋零贡献复核。]

#pagebreak()
== 十二处起点的计算结果
#let numbers(t)=if t.hits.len()==0 {"—"} else {t.hits.map(z=>z.id).join("、")}
#cap[投影长度迭代终值及相交钢筋　长度用 mm，内力用 kN·m、kN]
#tab((.94fr,1fr,1fr,1fr,1fr,1fr,.8fr,1.65fr),(
 ([起点],[$s$],[$c$],[$t$],[$h_0(t)$],[$M_* (t)$],[$m$],[相交斜直段]),
 ..A.s.checks.map(t=>(t.name,v2(t.s),v2(t.C),v2(t.t),v2(t.h0),v2(t.M),v3(t.m),numbers(t)))
),sz:9.1pt,pad:3.25pt)
#small[从 $(s,h_0(s^-))$ 连至 $(t,0)$，只统计斜直段内的交点。按第 5.2.9 条，在 $t$ 处已水平的钢筋取 $theta=0$。仍在斜直段上的取 45°，落在下弯弧上的按圆弧切线角计算。]
#cap[斜截面抗剪承载力　末列不计弯筋贡献，所有剪力均用 kN]
#tab((1fr,1fr,1fr,1fr,1fr,1fr,1.08fr,1.18fr),(
 ([起点],[$P_c$],[$V_*$],[$V_("cs")$],[$V_("sb")$],[$V_u$],[$V_u-V_*$],[$V_("cs")-V_*$]),
 ..A.s.checks.map(t=>(t.name,v3(t.P),v2(t.V),v2(t.vcs),v2(t.vsb),v2(t.vu),v2(t.vu - t.V),v2(t.margin)))
),sz:9.22pt,pad:3.25pt)
#note[十二处起点的 $V_("cs")-V_*$ 最小值为 #v2(calc.min(..A.s.checks.map(t=>t.margin))) kN。仅计混凝土和箍筋也能承担表中剪力。]

#pagebreak()
== 交点核对与连续区段复核
#art("10-projection","图 5　距支座 750 mm 处的抗剪斜截面。圆点表示与斜直段的有效交点。",w:88%)
以 $s=750$ 为例，剪压端 $t=#v2(ex.t)$。受拉端 $h_("0s")=#v2(A.f.sec.first().h0)$。不计钢筋弧段对抗剪的贡献，按下式求各排斜直段与斜截面的横坐标。
$ u_i=(t h_("0s")+c (U_i-y_t))/(h_("0s")+c) $
#tab((1fr,1fr,1fr,1fr,1fr),(
 ([钢筋],[斜段起点],[交点 $u_i$],[斜段终点],[计入面积]),
 ..g.bends.enumerate().map(pair=>{
    let r=pair.at(1)
    let t=(ex.t*A.f.sec.first().h0 + ex.C*(r.U - r.yt))/(A.f.sec.first().h0 + ex.C)
    (r.id,v2(r.Ta),v2(t),v2(r.Tb),if t > r.Ta and t < r.Tb and t < ex.t and t > ex.s {v2(g.As.at(r.i - 1))} else {"0"})
 })
),pad:5.1pt)
#small[交点在 45° 直段上。到 $t$ 处 N3、N4 已水平，N5 在下弧，$sin theta_5=(T_5-t)/342=#v4(ex.hits.last().sn)$，$theta_5=#v2(ex.hits.last().angle) degree$。N6 不计。]
$ V_("sb")=0.75 times 10^(-3) times 330 times #v2(ex.hits.last().A) times #f(ex.hits.last().sn,6) approx #v2(ex.vsb) " kN" $
#sec[不依赖弯筋的分区比较]
对任意剪压端 $t$，取 $h_0>=#v2(sa.h0)$、$P>=#v4(A.f.sec.first().P)$。若 $t<=2300$，斜截面全在加密区，按最大值取 95。其余即使部分穿过加密区也按 125。由于两种剪力函数均随 $t$ 递减，各区起点控制。
#tab((1fr,.9fr,1fr,1fr,1fr,1fr,1fr),(
 ([起点],[$S_v$],[$V_("cs,min")$],[$V_*$],[$V_"eq"$],[题给余量],[取大余量]),
 ..A.s.lower.map(row=>{
   let q=A.node.R*(1 - row.start/g.H)
   (s0(row.start),row.sv,v2(row.cap),v2(row.V),v2(q),v2(row.margin),v2(row.cap - calc.max(row.V,q)))
 })
),sz:9.4pt,pad:5.1pt)
#small[一般区的抗力下界为]
$ 0.45 times 10^(-3) times 1.1 times 200 times #v2(sa.h0) sqrt((2+0.6 times #v4(A.f.sec.first().P)) sqrt(35) (#v3(g.av) times 250)/(200 times 125)) approx #v2(A.s.lower.last().cap). $
#note[题给剪力包络的分区最小余量为 #v2(A.s.strong) kN。兼顾等效均布工况时为 #v2(A.node.margin) kN。实桥还须按实际布载求对应内力。]

#pagebreak()
== 同一荷载下的弯剪复核
#small[弯矩与剪力包络的峰值可能对应不同布载。另取使跨中基本弯矩相同的全跨均布荷载，用同一次布载的弯矩与剪力求投影，再以不计弯筋的抗力复核。$H=9800$ mm，$t=s+c$。]
$ M(t)=M_* t(2H-t)/H^2, quad V(t)=(2000 M_*)/H (1-t/H) $
#small[当 $m<3$ 时，有 $c=600 M(t)/V(t)$。代入 $c=t-s$ 并约去 $M_*$，得]
$ 0.7t^2-(0.4H+s)t+s H=0. $
#small[逐段检验两根及限幅候选 $t=s+1.8 h_0$。只保留落在相应配筋区、满足原投影式的解。表中各力取自同一 $t$，$t<=2300$ 取箍距 95，否则取 125。]
#cap[同工况斜截面　长度用 mm，弯矩用 kN·m，剪力用 kN]
#tab((.92fr,1fr,1fr,1fr,1fr,.84fr,.92fr,1fr,1fr),(
 ([起点],[$s$],[$c$],[$t$],[$M(t)$],[$m$],[$V(t)$],[$V_("cs")$],[余量]),
 ..A.s.paired.map(t=>(t.name,v1(t.s),v2(t.c),v2(t.t),v1(t.M),v3(t.m),v2(t.V),v2(t.cap),v2(t.margin)))
),sz:8.96pt,pad:4pt,accent-row:3)
#let eq=A.s.paired.at(2)
#sec[距支座半个梁高处]
#small[取 $s=750$。解得 $t=#v2(eq.t)$，$m=#v3(eq.m)<3$，$c=#v2(eq.c)$。另将两条包络在同一位置代入，得 $c=#v2(ex.C)$。此处的几何差异会改变斜截面所穿过的钢筋，故两次均另查混凝土与箍筋的抗力。]
#note[本组 12 处不计弯筋的最小余量为 #v2(calc.min(..A.s.paired.map(t=>t.margin))) kN。全区段下界见前页。均布工况用于补充核对，实桥须按车道布载与横向分配求对应效应。]
#pagebreak()
= 斜截面抗弯与梁端受力
== 斜截面的弯矩平衡
按 #jt(39,[第 5.2.14 条])，构造满足第 9.1.4 及 9.3.8～9.3.12 条时可免算斜截面抗弯。为核实弯起位置，仍做连续下界和斜切平衡两项补充检查。
#small[令斜截面由梁底 $(s,h)$ 延至受压端 $(t,x)$。受压合力点至上缘深度取包络上限 $X=max(x_"等厚",x_"实际")/2$，得 #v3(A.j.X)。对本算例，压区宽度沿深度非增，形心不深于半高。各排拉力 $F_i=330 A_i/1000$。]
#sec[计入条件]
N3 从上切点量起，不计上弧和横直段，取 $p_3=0$。N4～N6 的上端沿斜直段轴的投影为 $p_i=(680+R)/sqrt(2)$。以直端锚长 $l_a$ 再筛选，沿斜直段补足 $l_a-p_i$，到达点 $(u_a,y_a)$。当 $t>=u_a/(1-y_a/h)$ 时，从 $(0,h)$ 至 $(t,0)$ 的不利直线仍在该点下方。将此条件与 $t>=T_i$ 同时满足的位置作为计入起点。
#tab((15mm,.97fr,1fr,1fr,1fr,1fr,1fr),(
 ([钢筋],[$p_i$],[$l_a-p_i$],[$u_a$],[$y_a$],[$T_i$],[计入起点]),
 ..A.j.stations.enumerate().map(pair=>{let (i,r)=pair;(r.id,v2(r.proj),v2(r.left),v2(r.u),v2(r.y),v2(g.bends.at(i).T),v2(r.start))})
),pad:4.9pt,sz:9.36pt)
#sec[力臂下界]
#small[设 $a=y_i-X$。水平段力臂为 $a$，45° 直段为 $(a+t-B_i)/sqrt(2)$。下弧局部倾角 $theta$ 从 0 至 45°。代入 $u=T_i-R sin theta$、$y=y_i-R+R cos theta$，得]
$ Z(theta)=(a-R) cos theta+(t-T_i) sin theta+R. $
#small[在计入区间 $t>=T_i$，上式关于 $theta$ 为凹函数，故最小值在两个端点。N1、N2 为通过支座的下弦，计入其水平段，并按后文端部构造锚固。下界不计任何箍筋力矩。]
$ M_R (t)=(sum_(i=1)^2 F_i (y_i-X)+sum_(i=3)^k F_i min(a,(a+t-B_i)/sqrt(2)))/1000 $
#mini[只考察常规跨内直斜截面。梁端扰动区和靠近弯钩的位置另作节点与锚固检查，不将上式外推到支点以外。]

#pagebreak()
== 区间最小值与弧上平衡
以各排计入点、两力臂相等处 $t=B_i+(y_i-X)(sqrt(2)-1)$ 为界。每小段 $M_R=m t+n$，则 $M_R-M_* phi(t)$ 是凸二次式。逐段比较两端和区间内的驻点 $t=H-m H^2/(2M_*)$，不用等距采样代替最小值。
#tab((12mm,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$k$],[起点],[终点],[控制 $t$],[$M_R$],[$M_*$],[余量]),
 ..A.j.intervals.map(r=>(r.k,v2(r.lo),v2(r.hi),v2(r.t),v2(r.mr),v2(r.m),v2(r.gap)))
),pad:5.6pt,sz:9.4pt)
#mini[端点按较少配筋的一侧列值。最小余量 #v2(A.j.margin) kN·m，出现在 $t=#v2(A.j.intervals.at(1).t)$ 左侧。各界限按未舍入长度判断。]
#small[以 N3 已计入、N4 尚未计入的一段为例。$t$ 超过 #v2(A.j.stations.first().sat) 后，N3 的力臂由水平段控制。此时三排共同提供 #v2(A.j.intervals.at(1).mr) kN·m，段内最大需求为 #v2(A.j.intervals.at(1).m) kN·m。]
#sec[截面平衡算例]
#small[再取 4 个与下弧相交的截面。弯筋以交点局部倾角 $theta$ 受拉，箍筋每道力 $W=f_("sv") A_("sv")/1000=#v3(A.j.W)$ kN。迭代斜截面，使穿过的箍筋竖肢数与竖向平衡一致，弧段、钩头不作有效竖肢。]
$ V_*(t)=F_i sin theta+n W, wide x=1000 (sum_(j<i) F_j + F_i cos theta)/(f_("cd") b'_f) $
$ s=t-(t-u)(h-x)/(y-x), wide Z_i=(y-x/2) cos theta+(t-u) sin theta $
$ M_R=(sum_(j<i) F_j (y_j-x/2)+F_i Z_i+W sum_(r=1)^n (t-u_r))/1000 $
#mini[在给定 $t$ 试取整数 $n$，反求 $theta$。由下弧方程求 $(u,y)$，再算 $x$ 和 $s$。仅当斜截面穿过的实际箍筋道数与试值相等时采用。只计指定弯筋、其下各排水平钢筋和有效箍筋，其余相交钢筋的有利作用均舍去。结果见下页。]

#pagebreak()
== 有效竖肢与弯筋局部角度
#let js=A.j.samples.at(1)
#art("06-inclined","图 6　N4 下弧交点与有效箍筋。横、竖比例相同。",w:97%)
#tab((.81fr,1fr,.89fr,.97fr,.65fr,.9fr,.96fr,1fr,1fr,1fr),(
 ([排号],[$s$],[$t$],[$theta$ / °],[$n$],[$x$],[$V_*$],[$M_R$],[$M_*$],[余量]),
 ..A.j.samples.map(r=>(r.id,v1(r.s),r.t,v2(r.theta),r.n,v2(r.x),v2(r.V),v2(r.mr),v2(r.m),v2(r.gap)))
),pad:5.9pt,sz:9.1pt,accent-row:2)
#sec[图 6 代入过程]
#small[第 4 排 $F_4=#v3(A.j.forces.at(3))$ kN。取 $t=#js.t$、$n=#js.n$，被截各箍位置为 #js.hits.map(x=>s0(x)).join("、")，均落在竖肢而非弯钩上。]
$ sin theta=(#v3(js.V)-#js.n times #v3(A.j.W))/#v3(A.j.forces.at(3)), quad theta approx #v3(js.theta) degree $
$ u=#v2(g.bends.at(1).T)-342 sin theta=#v2(js.u), quad y=1357.2-342(1-cos theta)=#v2(js.y) $
$ x=#v2(js.x), wide s=#v2(js.s), wide c=t-s=#v2(js.c) $
#small[此处 $x$ 小于有效翼宽内最薄处 #v2(A.f.effectiveTop)。水平主筋、弯筋与箍筋所供的力矩分别为 #v2(js.straight)、#v2(js.diagonal)、#v2(js.links) kN·m。]
$ M_R=#v2(js.mr)>M_*(#js.t)=#v2(js.m) " kN·m" $
#let je=A.j.samples.last()
#small[表中按等厚翼板求解。N6 的 $x=#v2(je.x)$ 超过 $t_e$，再按第 3 章的斜底公式保持压区面积不变，得 $x'= #v3(je.trueX)$，合力点深度 #v4(je.trueY)，$s'= #v2(je.trueS)$。仍穿过 #je.n 道箍筋，修正后抗力 #v3(je.trueMr) kN·m，大于 #v2(je.m) kN·m。]
#note[抗剪用第 5.2.10 条的广义剪跨比，斜截面抗弯的这个算例用第 5.2.14 条的力平衡。两种水平投影长度的确定条件不同。]

#pagebreak()
== 梁端节点补充验算
#small[按 #jt(130,[附录 B]) 建立局部平衡模型。为估计端部力流，假设梁底承压面沿梁 300、横向 200，居中无偏压。将 $u=750$ 处截面作用简化为竖向力和弦力。取 $R=max(V_*(0),2000M_* / H)$，上弦有效高度暂取 150，下弦约束高度 $h_a=2 a_(s,2)$。]
#art("09-node","图 7　支承与梁端的局部平衡模型。力值取包络上限。",w:91%)
#let n=A.node
$ z=h_(0,2)-150/2=#v2(n.z), wide theta=arctan(z/750)=#v2(n.angle) degree > 25 degree $
$ T=750 R/z, quad C=R/(sin theta), quad w_1=300 sin theta+h_a cos theta, quad w_2=300 sin theta+150 cos theta $
#small[拉杆限值 $R_T=330 A_(s,2)/1000=#v2(n.Rt)$ kN。压杆取 $epsilon_s=T times 1000/(E_s A_(s,2))$，$epsilon_1=epsilon_s+(epsilon_s+0.002) cot^2 theta$。按式（B.3.3），$f_("ce,d")=1.30 f_("cd") min(0.85,1/(0.8+170epsilon_1))$。再把 $epsilon_s$ 增大至 $330/E_s$，压杆按较小强度 $f_"低"$ 与较小宽度 #v2(n.w1) 计算。]
#tab((15mm,1fr,1fr,1fr,1fr,1fr,1.05fr),(
 ([$R$],[$T$],[$C$],[$w_1$],[$f_("ce,d")$],[$f_"低"$],[压杆抗力]),
 (v2(n.R),v2(n.T),v2(n.C),v2(n.w1),v2(n.fce),v2(n.fmin),v2(n.Sc))
),sz:9.25pt,pad:4.6pt)
#tab((1.1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([界面],..n.interfaces.map(r=>r.name)),
 ([宽度 / mm],..n.interfaces.map(r=>v2(r.width))),
 ([力 / kN],..n.interfaces.map(r=>v2(r.force))),
 ([应力 / MPa],..n.interfaces.map(r=>v2(r.stress))),
 ([限值 / MPa],..n.interfaces.map(r=>v2(r.limit)))
),sz:9.1pt,pad:4pt)
#mini[各面应力取 $1000F/(200w)$，$w$ 为对应受压宽度。下部 CCT、上部 CCC 分别取 $0.75 times 1.30 f_("cd")$、$0.85 times 1.30 f_("cd")$。端区双向表面网见下章。该模型不代替实际支座偏心、接触、垫石及局部劈裂设计。]

#pagebreak()
= 构造与放样 <make>
== 支点纵筋、端弯和锚固
按 #jt(113,[第 9.3.9 条])，支点至少通过 2 根且不少于总根数的 1/5。跨中共 12 根，须不少于 3 根。两外列 N1、N2 共 4 根均越过支点，面积比为 #v2(100*A.f.mainRatio)%。左右外列均弯成直角至顶层，与 N7 相连，不在受拉区截断。
#sec[同心端弯]
#small[上排 N2 轴线半径 77.5，下排 N1 半径 $77.5+(35.8+28.4)/2=109.6$。圆心 $(u,y)=(-1.5,#v1(g.yc))$。竖肢位于 $u=-111.1$ 和 $-79$，延伸至 N7 下缘 $y=86+31.6/2=101.8$，平切头与 N7 绑牢。按 #jt(106,[表 9.1.5]) 核查弯钩。]
#tab((.9fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([钢筋],[公称 $d$],[轴线 $R$],[内径],[下限 $5d$],[竖直段],[下限 $10d$]),
 ..range(2).map(i=>{let r=(g.r1,g.r2).at(i);let d=g.D.at(i);("N"+str(i+1),d,v1(r),v1(2*r - d),5*d,v1(g.yc - g.endtop),10*d)})
),sz:9.4pt,pad:5.5pt)
#small[梁端外伸 180。N1 靠端处净保护层 $180-1.5-109.6-35.8/2=#v1(g.endCover)$，仍大于 32。两根主筋的外包面在同心端弧上相切，采用同心弯曲模具，不在弯弧上焊接。]
#sec[充分利用截面至自由端的锚固投影]
按 #jt(105,[表 9.1.4])，C35 中 HRB400 受拉直端取 33d，弯钩端取 28d，后者包括弯钩在内按投影量。以仅保留 N1、N2 的抗力达到包络的 $u_2$ 截面为起算点。
#tab((.85fr,1fr,1fr,1fr,1fr,1.03fr),(
 ([钢筋],[$u_2$],[竖肢 $u$],[投影长度],[所需 $28d$],[余长]),
 ..range(2).map(i=>{
   let u=A.f.sec.first().full
   let t=g.xc - (g.r1,g.r2).at(i)
   let need=g.D.at(i)*P.hook
   ("N"+str(i+1),v2(u),v1(t),v2(u - t),need,v2(u - t - need))
 })
),sz:9.65pt,pad:6pt)
#small[对支点附近，用 $u$ 较小时的实际需求理解锚固。弯钩所需投影按充分利用截面检查，不能把 180 mm 当成全部受拉锚固长度。按第 9.3.9 条，处于两外侧之间的其他未弯起钢筋另须伸出 10d。本构造只有两个外侧平面，两列均全部上弯，无中间直伸主筋。]

#pagebreak()
== N3 横锚与连续弯筋
N3 的理论上折点位于支座中心线上。为使上端直段在梁内充分展开，采用空间弯折，将两根 Φ22 分别弯向两侧翼板。主斜段和下弧仍在 $z=plus.minus 39.25$ 的纵向骨架平面内。
#art("05-anchor","图 8　N3 的平面投影与上弯真形。详细下料坐标见 S-02。")
#small[以右侧为例，理论交点 $O=(0,41,39.25)$。斜向单位矢量 $(1,1,0)/sqrt(2)$ 与横向 $(0,0,1)$ 正交。以 $R=237$ 作四分之一圆，两切点 $P=(237/sqrt(2),41+237/sqrt(2),39.25)$、$Q=(0,41,276.25)$。横直段至 $z=756.25$。N13 轴线 $u=-25.1$、$y=41$，两端至 $|z|=765$。N3 与 N13 在 $|z|=310～420$ 内双面侧焊。]
#sec[弯曲内径、末端直段与锚固]
N3～N6 中间弯折按 $2R-d=20d+12$。按第 9.3.10 条，受压端直段至少 10d，受拉端至少 20d。考虑吊装时的梁端上缘受拉，所有上端统一按 20d 控制。
#tab((.9fr,.85fr,.9fr,.88fr,1fr,1fr,1fr,1fr),(
 ([编号],[$2R-d$],[尾长],[$20d$],[起算 $u$],[投影],[$l_a$],[余长]),
 ..range(4).map(i=>{let v=g.bends.at(i);let a=A.f.tests.at(i);(v.id,s0(2*v.R - v.d),v.tail,20*v.d,v1(if a.uf==none {g.H}else{a.uf}),v1(a.horiz),a.la,v1(a.horiz - a.la))})
),sz:9.13pt,pad:4.95pt)
#small[投影自充分利用点量至自由端。无交点的排取跨中作为最大需求的核对截面，N3 横直段不计入纵向投影。首排按分配剪力折算每根斜向拉力 $F=V_("sb")/(2 times 0.75 sin 45 degree)$，得 #v2(n.n3Force) kN。按 $1000F/(R d)$ 估算弯内平均径向压应力 #v2(n.n3R) MPa。此为平均值，横锚须试制并核对局部约束与劈裂，不能用此数替代节点试验。]
#sec[首排斜直段的独立核对]
#small[在前章计入 N3 的区间内，最靠支座的交点由直线 $(0,h)$ 至 $(T_3,0)$ 给出。联立 $y=h(1-u/T_3)$ 和 $y=u+41$，得]
$ u_0=((1500-41) T_3)/(1500+T_3)=#v2(A.j.firstHit), quad l=(u_0-237/sqrt(2)) sqrt(2)=#v2(A.j.straight3). $
#small[从该交点到上切点 P 的斜直长已大于 $33 times 22=726$，尚余 #v2(A.j.straight3 - 726)。此处未把上弯圆弧、横向直段或与 N13 的侧焊计入可用长度。]

#pagebreak()
== 钢筋净距与三维放样
#sec[工厂预制保护层]
保护层取钢筋外缘至最近混凝土表面的法向距离。参照 #jt(104,[表 9.1.1]) 和 #dur(39,[JTG/T 3310 表 6.2.1]) 的工厂预制条件，布筋时最外层几何净厚按 $30-5=25$ 控制，并逐根复核净厚不小于钢筋公称直径。
#let covers(a)=a.spatial.covers
#tab((1fr,..(1fr,)*7),(
 ([编号],..range(1,8).map(i=>"N"+str(i))),
 ([公称径],..g.steel.rows.slice(0,7).map(r=>r.d)),
 ([净厚],..covers(A).slice(0,7).map(r=>v2(r.c))),
 ([编号],..range(8,14).map(i=>"N"+str(i)),[最小]),
 ([公称径],..g.steel.rows.slice(7).map(r=>r.d),[—]),
 ([净厚],..covers(A).slice(7).map(r=>v2(r.c)),v2(A.spatial.minCover)),

),sz:9.2pt,pad:4.8pt)
#small[按带肋外包径计。N1 底净厚 $53.5-35.8/2=35.6$，N8 底净厚 $53.5-22.75-4=26.75$。N9、N10 外侧 $100-69.5-7/2=27$。翼板同时检查外端、斜底和腹板根部凹角。]
#sec[相邻骨架和同片焊接]
#small[两片中心间距 78.5，最小净距为 $78.5-35.8=42.7 >= max(40,1.25 times 32)=40$。按 #jt(114,[第 9.3.11 条]) 及课程多层焊接骨架例题，片内各排在侧焊位置贴合，同片最多 6 层，单根直径不大于 32。片内以相邻外包半径之和控制焊位轴距，片间预留浇筑通道。按 #jt(112,[第 9.3.3 条]) 控制独立钢筋净距，不得将成片侧焊主筋改作分层散筋。]
#sec[空间检查和制作边界]
#small[对实体轴线按两两有限线段最短距离扣除外包半径。圆弧以 0.5° 分段核算，最大弦高小于 0.004 mm，同心相切弧另作解析校验。N3 与最近的 N8 净隙 #v2(A.spatial.pairs.at("N3-N8").first())，N8 两钩净隙 #v2(A.spatial.hookGap)。N1 与 N8 的最近间隙仅 #v2(A.spatial.pairs.at("N1-N8").first())，应按实际肋高、钢模定位和试拼结果复核，严禁硬扳入位。]
#let gap=A.spatial.upper
#art("12-clearance","图 9　N3 与 N8 的局部俯视及公法线尺寸。截圆仅用于表示沿公法线的外包半径。",w:96%)
#mini[对正 $z$ 侧上弧取参数 $alpha$，$u=237 (1-sin alpha)/sqrt(2)$，$y=u+41$，$z=276.25-237 cos alpha$。将竖肢在俯视图中投影为 $(146,62)$。令 $(u-146)^2+(z-62)^2$ 对 $alpha$ 的导数为零，得 $alpha=#v3(gap.theta) degree$，$u=#v2(gap.u)$，$y=#v2(gap.y)$，$z=#v2(gap.z)$。由轴距扣除半径可复核净距。]

#pagebreak()
== 密筋区净距与集料通过条件
#small[按 #dur(30,[JTG/T 3310 第 5.2.2 条]) 及 #refn(code5,54,[JTG/T 3650 第 6.4.4 条])，两层及多层密布钢筋处，粗集料最大粒径不得超过最小净距的一半。取公称上限 10 mm，故独立平行直段净距按 20 mm 控制。两片主筋间仍按 40 mm。]
#art("14-end","图 10　支座外端肢与箍肢的实际投影。纵向 u 从支座中心量，图示一侧。")
#let parq=A.spatial.parallel
#let pairgap(key)=parq.rows.find(r=>r.name==key)
#small[两根钢筋在共同轴向上有重叠时，取其法平面内轴距，扣两外包半径。N1 端肢与第一道 N8 的净距为]
$ e &=sqrt((u_1-u_8)^2+(z_1-z_8)^2)-(D_1+D_8)/2 \
    &=sqrt((149-111.1)^2+(62-39.25)^2)-(35.8+8)/2 \
    &=#v3(parq.gap) " mm" . $
#tab((1.28fr,1fr,1fr,1fr,1fr,1fr),(
 ([平行段],[轴距],[半径和],[净距],[扣减 2 后],[共同长度]),
 ..("N1/N8·y","N2/N8·y","N6/N9·u","N4/N9·u","N3/N9·u","N4/N10·u").map(key=>{let a=pairgap(key);(key,v2(a.center),v2(a.deduction),v2(a.gap),v2(a.gap - 2),v1(a.hi - a.lo))})
),sz:9.1pt,pad:3.6pt,accent-row:1)
#mini[全梁 #parq.lines 个直段，#parq.cases 对有共同投影的非贴焊直段。另有 #parq.welded 对指定贴焊接触，按焊接骨架整体处理。交叉点、转弯与钩头单独查实体相交及试插通道，不用其局部缝隙代替平行净距。]
#note[轴距偏差与肋高合计按净距损失 2 mm 试算，剩余 #v3(parq.gap - 2) mm。合模时逐处实测，平行净距验收目标不小于 20.3 mm，焊后片间净宽不小于 40.5 mm。弯曲内径、保护层另验。]
#pagebreak()
== 箍筋、腰筋与翼板构造
#sec[箍钩及腰筋]
#small[按 #jt(106,[第 9.1.6 条])、#jt(114,[第 9.3.12 条])，无计算受压纵筋、扭矩或抗震加严要求时用双肢 U 箍。N8 两钩 135° 包住 N7，$R=22.75$，内径 $37.5>max(32,2.5 times 8)$，尾直 $48>=5 times 8$。自左端起，奇数道正 $z$ 侧钩、偶数道负 $z$ 侧钩向跨中偏 16°，第 91 道沿 $+u$。]
#mini[钩尾水平投影 $p=22.75+(22.75+48)/sqrt(2)$，纵移 $p sin 16 degree$。最小轴距 74 处相邻钩净隙为 $sqrt((74-p sin 16 degree)^2+p^2 (1-cos 16 degree)^2/2)-8=#v2(A.spatial.pairs.at("N8-N8").first())$。]
#small[按第 9.3.7 条，每侧 N9 通长 9Φ6，$y=190～1230$，间距 130。每端每侧再插 N10 共 9Φ6，$y=255～1295$，至支座内侧 2800。通长筋两侧 $A=18 times pi 6^2/4=#v2(g.sideArea)$ mm²，落在 $300～600$ mm² 内。端部增至 #v2(g.denseArea) mm²。]
#small[按附录 B.3.5 设计端部表面网，纵向 $100 A/(b h)=#v3(n.pH)%$，竖向保守取 $100A_("sv")/(105b)=#v3(n.pV)%$，均大于 0.3%。端部竖向间距加密至 65，最大网格 65×105。]
#sec[翼板钢筋]
#small[按 #jt(112,[第 9.3.4、9.3.6 条])、#jt(109,[第 9.2.2、9.2.4 条])。N11 Φ12，$y=46.6$，左端 $u=-86,100,210$，从 300 至 19300 每 100 一根，右端镜像，共 197 根。N12 在内侧，$y=58.2$，每侧 7Φ8。]
#tab((1fr,1.04fr,1.17fr,1.15fr,1.04fr,1.22fr),(
 ([单侧宽度],[内边厚],[超宽区面积],[所需面积],[配入根数],[实配面积]),
 (v1(A.det.width),v2(A.det.inner),v2(A.det.need/0.004),v2(A.det.need),A.det.n,v2(A.det.avail))
),sz:9.4pt,pad:5pt)
#small[超出有效宽度部分按单侧梯形面积的 0.4% 配置。N12 每侧 $|z|=100,290,430,560,700,850,920$。末两根落在 $|z|>820$ 范围。最大间距 200，$A_(1 "m")=1000(pi 8^2/4)/200=#v2(A.det.wingArea) >= 160$ mm²。]
#art("13-wing","图 11　单侧翼板配筋与超出有效宽度的构造区。纵筋以圆点表示，另一侧对称。",w:93%)
#small[N11 端面距板外缘 30，平切头下缘至斜底净厚 #v2(A.spatial.covers.at(10).c)。末根 N12 处板厚 $t=80+80 times 130/950=90.95$，至板底的法向净厚 $c=(t-58.2)/sqrt(1+(80/950)^2)-9.3/2=#v2(A.spatial.covers.at(11).c)$ mm。]
#note[端部、跨中设横隔梁，刚接间距 9.80 m 小于 10 m。按题设主梁效应计算，翼板只核构造配筋。实桥需按横向连接、铺装和车轮位置计算桥面板局部受力，连接预埋件、横隔梁及其用量另计。]

#pagebreak()
== 焊缝定位与下料工序
#small[按 #jt(114,[第 9.3.11 条]) 采用双面侧缝。弯折处在相切直线段施焊，弯筋与相邻钢筋每面长 5d，平行纵筋间的短缝每面 2.5d。本设计对异径接触按较大公称直径确定焊长。两端、左右两片对称。]
#tab((15mm,1.1fr,1.6fr,1fr,1.18fr,1.55fr,1fr),(
 ([弯筋],[下段贴筋],[下段 $u$],[每面长],[上段贴筋],[上段 $u$ 或 $|z|$],[每面长]),
 ..g.bends.enumerate().map(pair=>{
   let i=pair.at(0)
   let r=pair.at(1)
   let l=if i==0 {125}else{160}
   let pos=r.U - r.cut
   (r.id,"N"+str(i+2),v1(r.T)+"～"+v1(r.T+l),l,if i==0 {"N13"}else{"N7"},if i==0 {"310～420"}else{v1(pos - 160)+"～"+v1(pos)},if i==0 {110}else{160})
 })
),sz:9pt,pad:5.4pt)
#mini[焊位按切点控制，表中数字四舍五入。N3 上段为横向绝对坐标，其余列均为纵向。表列长缝只布置在贴合直段，弯弧上不施焊。]
#let sw=g.seams
#sec[纵向短缝中心定位]
#tab((1.1fr,1fr,.8fr,1fr,1fr,1fr,1fr),(
 ([相贴两排],[首点],[间距],[半跨处数],[末点],[跨中间隔],[每面长]),
 ..sw.short.map(r=>(r.id,v1(r.centers.first()),s0(sw.pitch),r.centers.len(),v1(r.centers.last()),v1(r.midgap),v1(r.len)))
),sz:9.12pt,pad:4.1pt)
#mini[N1、N2 相贴竖肢在 $y=340,740,1140$ 各施双面 80。右端镜像。相邻层短缝错开 #v1(sw.gap)。共短缝 #sw.shortCount 处、长缝 #sw.longCount 处，双面净长 #v2(sw.totalMetres) m。$u=460,1340,1740,2220$ 处须试套箍筋。]
#sec[定尺与接头]
#small[按 GB 1499.2—2024 第 5.4.1 条指定交货长度。最长 N1 的轴线展开长 #v1(g.steel.rows.first().length) mm，采用整根定尺，订料预留切头和试弯修正量。须核实供应、场内运输和设备能力。骨架侧焊不作为同一根钢筋的轴向接长。]
#small[若受供料限制必须接长，应另行审批接头图。优先在低应力区用闪光对焊，接头中心在 $max(35d,500)$ 范围内错开，同一钢筋不得有两个接头，受拉接头面积不宜超过 50%。若另用电弧焊接长，接头距弯曲处不小于 10d，避开最大弯矩处。见第 9.1.7～9.1.8 条和 #refn(code5,29,[JTG/T 3650 第 4.3 节])。]
#sec[装配顺序]
#small[
+ 按 S-02 放足尺样，试弯 N3 上端空间弧和 N1、N2 同心弯。核实成型回弹、肋高与外包径，焊前做工艺试验。
+ 按 #refn(code5,35,[JTG/T 3650 第 4.4.5 条])，在刚性台架按片定位。异径筋垫平，先下后上，由中部向两端分区对称跳焊。检验外观、尺寸和力学性能。
+ 预穿 U 箍，落片就位并校正间距。用专用工装一次成形钩头，避免反复弯折。焊装 N13，绑扎腰筋及翼板网。控制焊瘤和绑丝，检查各部净距，再支模浇筑。
]

#pagebreak()
= 施工阶段应力 <construction>
== 兜底吊装的作用与边界
取工厂预制，达到相应设计强度及计算所用弹模后起吊，模板已经脱离。吊具采用平衡梁和竖直兜底支承，作用中心与两永久支座重合。存梁和运输按同一支点布置，单层平放。按 #jt(78,[第 7.2.1～7.2.4 条])、#jm(26,[D60 第 4.1.10 条])，自重标准值乘不利动力系数 1.20。
#art("07-lifting","图 12　兜底、运输和存梁采用相同支承位置。")
#small[沿整个预制长度施加自重。设 $a=(19.96-19.60)/2=0.18$ m。下式 $L$、$L_0$ 和 $a$ 用 m，$q$ 用 kN/m，反力和剪力用 kN。]
$ g=26 A_c times 10^(-6), wide q=1.2g, wide R=q L_0/2, wide V(0^+)=R-q a=q L/2 $
$ M(0)=-q a^2/2, wide M(L/2)=q L^2/8-q a^2/2 $
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$g$],[$q$],[$R$],[$V(0^+)$],[$M(0)$],[$M(L/2)$]),
 (v3(A.c.g),v4(A.c.q),v2(A.c.R),v2(A.c.V),v4(A.c.mn),v2(A.c.mp))
),pad:5.8pt,sz:9.6pt)
#small[每米重 $26 times 0.528=#v3(A.c.g)$，故 $q=1.20 times #v3(A.c.g)=#v4(A.c.q)$。单点反力 $R=#v4(A.c.q) times 19.96/2=#v2(A.c.R)$，扣除悬出段自重即得跨内支点剪力。]
$ M(L/2)=#v4(A.c.q) times (19.60^2/8-0.18^2/2)=#v2(A.c.mp) $
#mini[求解 $M=0$，跨内反弯点距支座中心仅 #v3(A.c.zero) mm。两侧支承反力之和等于整片梁的动力自重。]
#sec[支承压力及实施限制]
#small[按 300×200 mm 的兜底垫板全接触估计，平均压力 $1000 times #v2(A.c.R)/(300 times 200) approx #v3(A.c.pad)$ MPa。吊点处应均匀承压，设防侧倾支撑、软垫和限位，不得以架立筋代作吊环。]
#note[本节核算吊运自重下的梁体弯剪应力。未给定的脱模吸附、斜索水平分力、堆载、运输制动、临时侧向稳定和吊具本身均须由专项方案核定。吊点移位时应重新计算。]

#pagebreak()
== 开裂换算截面
#small[施工应力取有效翼缘宽度 $w=b'_f$。只计相应位置的水平受拉主筋，受拉混凝土退出工作。由中性轴两侧的面积矩相等求 $x_0$，不能将承载力计算的等效矩形压区高度直接代入。]
#art("11-stress","图 13　跨中开裂换算截面及拉应力分布示意",w:93%)
令 $n=E_s/E_c$，$v=min(x_0,h'_f)$。以腹板加两侧外挑翼板分块。对任意压区高度均有
$ (b x_0^2)/2+(w-b) v (x_0-v/2)=n A_s (h_0-x_0), $
$ I_("cr")=(b x_0^3)/3+(w-b) (v^3/12+v(x_0-v/2)^2)+n sum A_i (y_i-x_0)^2. $
#let midc(a)=a.c.rows.last()
#let ca=midc(A)

#small[跨中，试得 $x_0>120$，在方程中取 $v=120$，则]
$ 100x_0^2+1440 times 120(x_0-60)=#f(ca.n,6) times #v2(sa.As) (#v3(sa.h0)-x_0). $
#tab((1fr,1fr,1fr,1.15fr,1.1fr,1.1fr,1.1fr),(
 ([翼板],[$n$],[$x_0$],[$S_c=S_s$],[$I_c$],[$I_s$],[$I_("cr")$]),
 ..(ca,ca.real).enumerate().map(pair=>{let (i,r)=pair;(("等厚","斜底").at(i),v4(r.n),v3(r.x),v4(r.Sc/1e6),v4(r.Ic/1e9),v4(r.Is/1e9),v4(r.Icr/1e9))})
),pad:5.7pt,sz:9.3pt)
#mini[面积矩用 $10^6$ mm³，惯性矩用 $10^9$ mm⁴。$I_s$ 已包括模量比以及每排相对中性轴的不同距离。]
$ sigma_c=(M times 10^6 x_0)/I_("cr"), wide sigma_(s,i)=n (M times 10^6 (y_i-x_0))/I_("cr") $
#small[受压混凝土限值为 $0.80 f_("ck")$。受拉钢筋逐层与 $0.75 f_("sk")=300$ MPa 比较。等厚法最下排取 $y_1=1446.5$，另核合力点 $h_0$，得 $sigma_(s,1)=#v3(ca.sb)$ MPa。]

#pagebreak()
== 逐段正应力与上缘负弯矩
跨内自支座量取 $u$（mm），$M(u)=M(0)+q u(19600-u)/(2 times 10^6)$。单个钢筋段内弯矩随 $u$ 递增，取其右端的外侧截面。另对实际变厚翼板用宽度函数 $b(y)$ 积分复核。
#tab((.94fr,.6fr,1fr,.94fr,.94fr,1fr,.9fr,.9fr,.9fr),(
 ([翼板],[$k$],[$u$],[$M$],[$x_0$],[$I_("cr")$],[$sigma_c$],[$sigma_s$],[$sigma_(s,1)$]),
 ..(0,1).map(i=>A.c.rows.map(row=>{let r=if i==0 {row}else{row.real};(("等厚","斜底").at(i),r.k,v1(row.u),v2(r.M),v2(r.x),v3(r.Icr/1e9),v3(r.sc),v2(r.ss),v2(r.sb))})).flatten().chunks(9)
),sz:9.2pt,pad:4.6pt)
#mini[表中 $I_("cr")$ 用 $10^9$ mm⁴，$sigma_s$ 为受拉钢筋重心处应力，$sigma_(s,1)$ 为最下排钢筋应力。]
#cap[跨中各排钢筋拉应力 / MPa]
#tab((1fr,..(1fr,)*6),(
 ([翼板],..range(1,7).map(i=>"N"+str(i))),
 ([等厚],..ca.sig.map(v2)),([斜底],..ca.real.sig.map(v2))
),sz:9.5pt,pad:4.8pt)
#small[两种截面取较大值，最大压应力为 #v3(A.c.sc) MPa，小于 #v2(A.c.concrete) MPa。最下排钢筋拉应力最大为 #v3(A.c.sb) MPa，小于 300 MPa。]
#sec[吊点负弯矩]
#small[由梁底向上量 $x_0$。只计 N7 顶层 2Φ28 受拉，$h_0=1500-86=1414$，按 $b x_0^2/2=n A_7(1414-x_0)$ 求解。满足 $x_0<1340$。再用同一曲率估计更靠近顶面的 N12 受拉应力。]
#let neg=A.c.neg
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$M(0)$],[$x_0$],[$I_("cr")$],[底压],[N7 拉],[N12 拉]),
 (v4(neg.M),v2(neg.x),v3(neg.Icr/1e9),v4(neg.sc),v4(neg.sb),v4(neg.deck))
),sz:9.4pt,pad:5pt)
#mini[悬出段按梁端自由的短悬臂计算，负弯矩绝对值在支承点最大。该处与跨中应力符号相反。]

#pagebreak()
== 中性轴主拉应力
按 #jt(79,[第 7.2.5～7.2.6 条])，取各截面中较小内力臂 $z=h_0-x_0/3$。变宽压区的受压合力点不深于同高度矩形三角应力图的 $x_0/3$，采用此式偏于安全。正、负弯矩及实际和等厚翼板均纳入比较。
$ tau_max=(1000 V(0^+))/(b z_min), wide tau_"界"=0.25 f_("tk") $
#cap[各段内力臂的比较　单位 mm]
#tab((1.02fr,..(1fr,)*5,1.03fr),(
 ([翼板],..range(2,7).map(k=>str(k)+" 排"),[反弯段]),
 ([等厚],..A.c.rows.map(r=>v2(r.z)),v2(neg.z)),
 ([斜底],..A.c.rows.map(r=>v2(r.real.z)),v2(neg.z))
),sz:9.4pt,pad:5.1pt)
$ tau_max=1000 times #v3(A.c.V)/(200 times #v2(A.c.zmin))=#v4(A.c.tau) " MPa" $
#small[取全梁最大剪力和最小力臂组合。结果虽小于 $f_("tk")=#v2(P.ftk)$ MPa，仍大于 $0.25 f_("tk")=#v2(A.c.threshold)$ MPa，必须继续验算抗剪钢筋。]
#sec[需要由钢筋承担的区段]
用跨内剪力 $V(u)=q(H-u)/1000$，令 $1000V(u)/(b z_min)=0.25 f_("tk")$，得
$ u_b=H-(0.25 f_("tk") b z_min)/q. $
由支座向跨中量，算得 $u_b=#v2(A.c.trigger)$，位于 2300 的加密区内。向端面一侧悬出段的最大剪力为 $0.18 q$，小于跨内控制值。按施工应力限值 $[sigma_("sv")]=0.75 times 300=225$ MPa，采用较大的箍距 125，完全不计弯筋，取
$ tau_"箍"=(2 times pi times 8^2/4 times 225)/(200 times 125)=#v4(A.c.tie) " MPa". $
#note[计算得 $tau_max <= tau_"箍"$。即使按一般区的较疏间距，箍筋也足以单独承担此处的施工主拉应力。不得只与 $f_("tk")$ 比较而漏掉 $0.25 f_("tk")$ 的触发条件。]
#sec[吊运前检查]
#small[依据 #refn(code5,218,[JTG/T 3650 第 17 章])，本设计要求达到 100% 设计强度并验证弹模。检查支点标记、竖向兜带、均压垫、防倾撑与临时横联，先试吊。吊点不对称、改变悬出长度或另有吊装荷载时，不直接沿用本节数值。]

#pagebreak()
= 正常使用裂缝验算
== 跨中最大裂缝宽度
按 #jt(69,[第 6.4.2～6.4.5 条]) 和 #dur(41,[JTG/T 3310 表 6.3.1])，Ⅱ-C 钢筋混凝土梁的裂缝限值为 0.20 mm。HRB400 为带肋钢筋，取 $C_1=1.0$，普通 T 梁受弯取 $C_3=1.0$。$C_2=1+0.5 M_l/M_s$。

#sec[换算直径和保护层]
混合直径按实际根数换算。焊接骨架的系数 1.3 只乘直径项，不乘保护层厚度。最外一排纵向受拉钢筋为 N1，裂缝公式先按公称直径取 $c=53.5-32/2=37.5$，再按实际外包径对应的 35.6 复核。二者均小于 50。
#let wa=A.f.widths.last()

$ d_e &=(sum n_i d_i^2)/(sum n_i d_i) \
    &=(8 times 32^2+2 times 25^2+2 times 22^2)/(8 times 32+2 times 25+2 times 22) \
    &=#v4(wa.de) " mm" $
$ 1.3 d_e=#v4(1.3*wa.de), quad A_("te")=2 a_s b=2 times #v3(sa.ac) times 200 approx #v2(wa.ate) " mm"^2 $
$ rho_("te")=A_s/A_("te")=#f(wa.rho,5)>0.10, wide "故取 " rho_("te")=0.10 $
#sec[钢筋应力与代入]
按作用频遇组合求开裂截面受拉纵筋应力。换算单位后
$ sigma_("ss") &=(10^6 M_s)/(0.87 A_s h_0) \
    &=(10^6 times #v2(P.Ms))/(0.87 times #v2(sa.As) times #v3(sa.h0)) \
    &approx #v3(wa.ss) " MPa" $
$ W_("cr") &= C_1 C_2 C_3 (sigma_("ss"))/E_s (c+1.3d_e)/(0.36+1.7rho_("te")) \
    &= #f(P.C2,6) times #v3(wa.ss)/200000 times (37.5+#v4(1.3*wa.de))/(0.36+1.7 times 0.10) \
    &approx #f(wa.w,6) " mm" $
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$M_s$],[$M_l$],[$C_2$],[$sigma_("ss")$],[$c=37.5$],[$c=35.6$]),
 (v2(P.Ms),v2(P.Ml),f(P.C2,5),v2(wa.ss),f(wa.w,5),f(wa.rib,5))
),pad:5.3pt)
#note[采用两个结果中的较大值，距 0.20 mm 尚余 #f(0.2 - wa.w,5) mm。本项按Ⅱ-C 环境作用等级验算。下页进一步考虑保护层及弯起位置对裂缝宽度的影响。]

#pagebreak()
== 沿梁检查和偏差敏感性
#small[在每一个钢筋段，$C_2$ 为常数，截面和有效配筋率固定。裂缝计算值随频遇弯矩增大，故检查该段最靠近跨中的截面。弯起筋在下切点外侧不计。]
#tab((.66fr,1fr,.98fr,1fr,1fr,1fr,1fr,1fr),(
 ([$k$],[$u$],[$d_e$],[$rho_("te")$ 原值],[$M_s (u)$],[应力],[裂缝],[余量]),
 ..A.f.widths.map(r=>(r.k,v2(r.u),v3(r.de),v4(r.rho),v2(r.ms),v2(r.ss),v4(r.w),v4(0.2 - r.w)))
),sz:9.18pt,pad:5.45pt,accent-row:5)
#small[当 $k=3$ 时，$A_s=#v2(A.f.widths.at(1).As)$ mm²，$d_e=#v3(A.f.widths.at(1).de)$ mm，$M_s=#v2(A.f.widths.at(1).ms)$ kN·m，得 #f(A.f.widths.at(1).w,5) mm。这一处虽不是跨中，也可能控制弯起位置。]
#sec[反求裂缝允许的最远下切点]
假定保留 $k$ 排直到跨中，以该排数的跨中裂缝 $W_k (H)$ 为基准，解 $W_k (H) phi(u)=0.20$。出现实交点时，实际 $T$ 不得越过该位置。
#tab((.8fr,1fr,1fr,1fr,1fr,1fr),(
 ([弯筋],[$T$],[$W_k (H)$],[允许 $u$],[余距],[核对]),
 ..A.f.tests.slice(0,4).enumerate().map(pair=>{let (i,r)=pair;(r.name,v2(r.u),v4(A.f.widths.at(i).w/factor(r.u)),v2(r.wa),v2(r.wa - r.u),if r.wa>r.u {"满足"}else{"超限"})})
),pad:5pt)
#sec[保护层与切点的联合偏差]
#small[将各排轴线整体向上移动 $delta$，则 $c'=37.5+delta$，$h'_0=h_0-delta$，$a'_s=a_s+delta$。另将每个下切点向跨中推 20，跨中取值不变。重算 $rho_("te")$、$sigma_("ss")$、$W_("cr")$。该假设用于灵敏度分析，不能放宽图纸公差。]
#tab((1fr,1fr,1fr,1fr,1.22fr),(
 ([控制点],[名义最大],[$delta=2$],[$delta=5$],[触限 $delta$ / mm]),
 ([跨中],f(wa.w,5),f(wa.move,5),f(wa.plus5,5),v3(A.f.tol))
),pad:5.1pt)
#note[联合偏差下的最不利裂缝为 #f(wa.plus5,6) mm。施工应控制底部钢筋位置并逐处验收，不能把本项试算扩展到钢筋错排、偏位或焊缝过大等情况。]

#pagebreak()
= 挠度与预拱度
== 全截面换算与开裂刚度
#small[按 #jt(72,[第 6.5.1～6.5.2 条])。以课程常用的全宽等厚翼板、跨中等刚度模型定预拱，另用实际变厚翼板及有效宽度分段积分。换算宽度 $w=2100$，模量比 $n=E_s/E_c$，坐标自顶面向下。]
#sec[未开裂换算截面]
令 $A_c=b h+(w-b) h'_f$。因受拉区混凝土已计入，钢筋仅增加 $(n-1)A_s$。忽略钢筋自身微小的形心惯性矩，保留各排平行轴项。
$ A_0=A_c+(n-1)A_s, quad y_0=(b h^2/2+(w-b)(h'_f)^2/2+(n-1)A_s h_0)/A_0 $
$ I_0=(b h^3)/3+((w-b)(h'_f)^3)/3+(n-1) sum A_i y_i^2-A_0 y_0^2 $
$ W_0=I_0/(h-y_0), wide S_0=b y_0^2/2+(w-b) h'_f (y_0-h'_f/2) $
#let r=A.w
#tab((1.14fr,1fr,1fr,1fr,1fr,1fr),(
 ([$A_0$],[$y_0$],[$I_0/10^9$],[$W_0/10^6$],[$S_0/10^6$],[$gamma$]),
 (v1(r.A0),v2(r.y0),v3(r.I0/1e9),v3(r.W0/1e6),v3(r.S0/1e6),v4(r.gamma))
),pad:5.4pt,sz:9.3pt)
#sec[开裂与等效刚度]
按施工阶段的面积矩平衡式，改用 $w=2100$，重求 $x_0$ 与 $I_("cr")$。此处 $x_0$ 不沿用有效翼缘宽度的施工应力计算值。
$ gamma=2 S_0/W_0, quad M_("cr")=gamma f_("tk") W_0/10^6, quad r=(M_("cr")/M_s)^2 $
$ B_0=0.95 E_c I_0, quad B_("cr")=E_c I_("cr"), quad B=1/(r/B_0+(1-r)/B_("cr")) $
#tab((1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$x_0$],[$I_("cr")/10^9$],[$M_("cr")$],[$r$],[$B_0$],[$B_("cr")$],[$B$]),
 (v2(r.x),v3(r.Icr/1e9),v2(r.Mcr),v4(r.r),v4(r.B0/1e15),v4(r.Bcr/1e15),v4(r.B/1e15))
),sz:9pt,pad:5.3pt)
#mini[长度均以 mm 为基础单位。表中刚度单位 $10^15$ N·mm²，开裂弯矩用 kN·m。本梁 $M_s>M_("cr")$，开裂后的等效刚度介于 $B_("cr")$ 和 $B_0$ 之间。]
#small[代入  $gamma=2 times #v3(A.w.S0/1e6)/#v3(A.w.W0/1e6) approx #v4(A.w.gamma)$，$M_("cr")=#v4(A.w.gamma) times 2.20 times #v3(A.w.W0/1e6) approx #v2(A.w.Mcr)$ kN·m。]

#pagebreak()
== 挠度限值和预拱度放样
跨中单位力在左半跨的弯矩为 $u/2$。用 $M(u)=10^6 M_s phi(u)$（N·mm）合并两半跨的位移积分，按 #jt(73,[第 6.5.3 条]) 取长期增长系数 $eta=1.60$。
$ f_0=integral_0^H (u M(u))/B dif u=(5 M(H)L^2)/(48B) $
$ f_G=f_s G/M_s, quad f_Q=f_s-f_G $
$ f_s &= eta (5 times 10^6 M_s L^2)/(48B) \
    &=1.60 times (5 times #v2(P.Ms) times 10^6 times 19600^2)/(48 times #f(A.w.B/1e15,6) times 10^15) \
    &approx #v2(A.w.wl) " mm" $
#tab((.8fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$eta$],[$f_s$],[$f_G$],[$f_Q$],[$L/600$],[$L/1600$],[预拱值]),
 (v2(P.eta),v2(r.wl),v2(r.wg),v2(r.wq),v2(r.limit),v2(r.threshold),v2(r.cam))
),sz:9.5pt,pad:5.1pt)

#small[可变作用单独引起的长期挠度 $f_Q=#v2(r.wq) < L/600=#v2(r.limit)$，满足限值。按 #jt(74,[第 6.5.5 条])，总挠度超过 $L/1600$，须设预拱。取题给恒载代表结构重力，跨中预拱 $f_G+f_Q/2=#v2(r.cam)$，放样取 #v1(r.adopt) mm。以两支座连线为基准，向上为正，按 $v(u)=v(H) phi(u)$ 放样。]
#art("08-camber","图 14　全跨预拱曲线。横坐标从左支座中心起算。",w:93%)
#let levels=(0,1,2,3,4,5,6,7,8,9,10)
#tab((12mm,..(1fr,)*11),(
 ([$u$],..levels.map(i=>s0(A.w.table.at(i).u))),
 ([$v$],..levels.map(i=>v1(A.w.table.at(i).v)))
),sz:8.45pt,pad:4.4pt)
#mini[表列半跨等分点，另一半按镜像取值。四分点取 $0.75v(H)$，放样值为 #v1(A.w.quarter) mm。两端悬出段与支承垫面按端模顺接，不把预拱计入钢筋中心线长度。]

#pagebreak()
== 变刚度分段验证
按 5 个主筋区段和真实斜底再算一遍。先取翼缘全宽，再取有效宽度。任一钢筋区段按真实宽度函数求面积矩，解 $x_0$、$I_("cr")$、$I_0$ 和 $M_("cr")$。以 $M_s phi(u)=M_("cr")$ 的根进一步划分未开裂段与开裂段。
$ r(u)=min(1,(M_("cr")/(M_s phi(u)))^2),quad 1/B(u)=r(u)/B_0+(1-r(u))/B_("cr") $
$ f_s=eta times 10^6 integral_0^H (M_s phi(u) u)/(B(u)) dif u $
#small[支点弯矩为零时取 $r=1$。每小段等分 80 份，采用复合辛普森公式。下表按有效宽度列出各段对跨中挠度的贡献。刚度单位 $10^15$ N·mm²。]
#tab((.64fr,1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$k$],[段起点],[段终点],[开裂矩],[$B_0$],[$B_("cr")$],[挠度],[全开裂]),
 ..A.w.cases.last().parts.map(q=>(q.k,v1(q.lo),v1(q.hi),v2(q.Mcr),v3(q.B0/1e15),v3(q.Bcr/1e15),v3(q.inc),v3(q.bound)))
),pad:5.4pt,sz:9.2pt)
#sec[模型对比]
#tab((1.24fr,1fr,1fr,1.12fr,1.27fr,1.1fr),(
 ([计算模型],[翼缘宽],[总挠度],[可变挠度],[全开裂可变],[计算预拱]),
 ([等厚等刚度],g.bi,v2(r.wl),v2(r.wq),v2(r.wq*r.B/r.Bcr),v2(r.cam)),
 ..A.w.cases.map(q=>([斜底分段],q.width,v2(q.wl),v2(q.wq),v2(q.full),v2(q.cam)))
),sz:9.4pt,pad:5.4pt)
#small[三种模型均用同一比例 $f_Q/f_s=(M_s-G)/M_s=#v4((P.Ms - P.G)/P.Ms)$ 提取可变作用分量。再令各段始终采用 $B_("cr")$，忽略受拉混凝土在裂缝之间的贡献。分段模型的可变挠度最大为 #v2(A.w.cases.last().full) mm，仍小于 #v2(A.w.limit) mm。]
#note[变刚度计算用于检查挠度结论对截面近似的敏感性。主图采用等刚度法的 #v1(A.w.adopt) mm，几种算法的挠度不能叠加。预制厂仍应依据首件实测变形校调。]

#pagebreak()
= 耐久性与施工控制
== 环境作用分级
本梁按Ⅱ类冻融环境考虑。采用 #dur(20,[JTG/T 3310 表 4.4.2]) 的微冻情形，最冷月平均气温 $-3 degree "C" <= t <= 2.5 degree "C"$，日温差大于 10 ℃，受冻前偶尔受水，中度饱水，无盐及其他侵蚀介质叠加。按 #box[Ⅱ-C] 确定本次裂缝验算与几何布置的控制值。
#tab((1.26fr,1fr,1.02fr,1fr),(
 ([检验部位],[控制值 / mm],[计算值 / mm],[余量 / mm]),
 ([腹板外侧 N9、N10],[$>=25.00$],v2(g.waistCover),v2(g.waistCover - 25)),
 ([梁底箍筋 N8],[$>=25.00$],v2(g.bottomCover),v2(g.bottomCover - 25)),
 ([跨中受拉边裂缝],[$<= 0.20$],f(wa.w,6),f(0.2 - wa.w,6))
),sz:9.55pt,pad:5.85pt)
#mini[保护层按工厂预制几何尺寸核对，见 #dur(39,[表 6.2.1 及表注])。使用阶段裂缝限值见 #dur(41,[表 6.3.1])。]
#note[外层保护层由梁底箍筋控制。合模前量取底部、梁端及翼根保护层，拆模后在原截面复测。N7 端面另按其直径 28 验收。]
== 材料试配与检验
#let mix=g.mix
#small[采用 C35 引气混凝土。以下为试配指标。每批须按实测含水率修正拌合水，计入外加剂带入的水，不得以加水恢复流动性。]
#tab((33mm,1fr),(
 ([项目],[试配目标及判定依据]),
 ([胶凝材料],[#s0(mix.binder_min)～#s0(mix.binder_max) kg/m³，先取 #mix.binder kg/m³。用硅酸盐水泥 #v2(mix.cement) kg/m³、磨细矿渣 #v2(mix.slag_mass) kg/m³，单掺 #s0(mix.slag * 100)%，控制上限 #s0(mix.slag_max * 100)%。]),
 ([水胶比],[不大于 #v2(mix.wb_max)。首轮取 #v2(mix.wb)，净水量 #v1(mix.water) kg/m³。校核胶凝材料浆体体积不大于混凝土体积的 #mix.paste%。]),
 ([粗集料与含气量],[5～10 mm 单粒粒级，专项筛分见下页。含气量 #mix.air_min%～#mix.air_max%，泵送时为 5%～7%。记录出机、入模及振捣后的含气量。]),
 ([抗冻性能],[微冻、中度饱水， #mix.cycle 次快冻后 DF 不小于 60%。首件试配目标提高至 #mix.df%，同步检验强度、弹模和抗裂性能。]),
 ([游离氯离子],[以胶凝材料质量计，不大于 0.10%，试配目标不大于 #v2(mix.cl)%。]),
 ([硫化物及硫酸盐],[按 SO₃ 计，合量不超过胶凝材料质量的 4%，试配目标不超过 #v1(mix.sulphate)%。]),
 ([集料与碱含量],[粗、细集料均须检验并采用无碱活性材料，检出活性即换料。等效 Na₂O 总碱量限值 3.0 kg/m³，试配目标不大于 #v1(mix.alkali) kg/m³。])
),sz:9.35pt,pad:4.1pt,al:(center,left))
#mini[按 JTG/T 3310 #dur(30,[第 5.2.2 条])、#dur(34,[表 5.3.3～5.3.4])、#dur(35,[表 5.3.5])、#dur(36,[第 5.3.7～5.3.9 条]) 和 JTG/T 3650 #refn(code5,69,[表 6.13.3-2])、#refn(code5,77,[第 6.15.9 条])。加严值为本梁试配目标。]
#pagebreak()
== 集料筛分与浇筑通道
#sec[由净距确定粒径]
#small[板端最小边长 80，平行直段最小净距按外包径量取，再扣除轴距、肋高等造成的 2 mm 综合损失。密筋处按下式控制。]
$ D_max &<=min(80/4, 0.75 e, e/2,75) \
       &=min(20,0.75 times #v3(parq.gap - 2),#v3(parq.gap - 2)/2,75) \
       &=#v3(A.spatial.limits.maxSize) " mm" $
#small[取公称上限 10 mm，非泵送入模。按 #refn(code5,53,[JTG/T 3650 表 6.4.3]) 选用 5～10 mm 单粒粒级，并将 9.50 mm 筛上累计筛余加严到零。过筛后隔仓存料，筛余按质量百分率计。]
#tab((1.4fr,1fr,1fr,1fr,1fr),(
 ([方孔筛 / mm],[2.36],[4.75],[9.50],[16.0]),
 ([表列累计筛余 / %],[95～100],[80～100],[0～15],[0]),
 ([试配控制 / %],..mix.sieve.map(v=>if v.at(1)==v.at(2){str(v.at(1))}else{str(v.at(1))+"～"+str(v.at(2))}))
),pad:5.3pt,accent-row:2)
#small[采用小粒径单粒级粗集料，应以筛分、紧密空隙率、砂率及减水剂掺量联合试验检查浆体需求。比较泌水、离析、坍落度保持、收缩和冻融结果，合格后确定完整配合比。更换泵送方案时另校核管径与输送损失。]
#sec[首件停止条件]
#small[
+ 在梁端、N3 空间弧、短焊缝、N4 下弯及跨中设置复测断面。按实测外径和成型轴线复算，弯模、焊缝包络和保护层须同时通过。
+ 在两端量取端模至试插轴线距离。沿腹板中线试穿带余隙量规，翼根和端模侧布置附着式振动器。端区足尺试浇后检查钢筋背面及梁底密实度。
+ 超粒径、净距或保护层不足、试插受阻、窝气或局部离析时停用该方案。调整后重新试配、试拼和试浇，保留批次、测点和复验记录。
]

#let mesh=A.det.deck
#sec[合模前检查翼板钢筋网]
#small[N11 跨支点间距 186，随后为 110、90，普通段 100。完整米带边界只计一侧，N11 最少 #mesh.count 根，N12 最少 #mesh.distCount 根，不计 N3、N13。]
#tab((1.25fr,.76fr,1fr,1fr,1fr,1.12fr),(
 ([检查对象],[方向],[最小轴距],[半径之和],[投影净距],[控制值 / mm]),
 ([N11 与 N11],[$u$],v1(mesh.crossMin),[13.9],v1(mesh.crossGap),[$>=40$]),
 ([N11 与 N13],[$u$],v1(mesh.supportMin),[19.5],v1(mesh.supportGap),[$>=40$]),
 ([N12 与 N12],[$z$],v1(mesh.longMin),[9.3],v1(mesh.longGap),[$>=40$])
),sz:9.3pt,pad:4.1pt)
#mini[N11、N12 直径 12、8，分别不小于 10、8。表内平行筋净距统一加严至 40。另由 N3 上弧 $y=u+41$，求至 N11（100，46.6）的净距 $(100+41-46.6)/sqrt(2)-19.5=#v2(mesh.arcGap)>40$。]
#small[按最疏间距折算，翼根上缘横筋每米 $A_s=(1000/186) times pi 12^2/4=#v2(mesh.area)$ mm²。按 #jt(108,[第 9.1.12 条])，配筋百分率 $100 A_s/(1000 times (160-46.6))=#v3(mesh.rho)>#v3(A.f.minP)$，满足构造下限。]

#pagebreak()
== 浇筑、养护与维护
#sec[预制前复核]
#small[端区两箍肢轴距 124，两侧各计净保护层、N10 外径及半个箍筋直径。腹板总宽 #box[$2 times (27+7+4)+124=200.0$]。按实测外径调整胎架，复核保护层、片间距及弯部净空。各项正偏差不能同时取满，超限须调整后重新验收。]
#let weld=A.spatial.weld
#sec[侧焊处试拼净空]
#small[以 S-02 表列焊长和相贴接触线为基准，沿线检查焊后外形。纵缝试拼范围为接触线两侧 $z$ 各 18、$y$ 各 14。端肢缝为 $u$ 各 14、$z$ 各 18。横锚缝为 $u$ 各 11、$y$ 各 14。尺寸仅限制占用空间，焊缝有效厚度、宽度及施焊工艺另由试焊检验。]
#tab((1fr,1fr,1fr,1fr,1fr,1fr),(
 ([位置],..weld.groups.keys()),
 ([全梁处数],..weld.groups.values().map(r=>r.n)),
 ([相邻钢筋],..weld.groups.values().map(r=>"N"+str(r.at.at(3)))),
 ([最小净隙],..weld.groups.values().map(r=>v2(r.gap))),
),sz:9.15pt,pad:3.6pt)
#small[纵缝至箍肢净隙 $62-4-39.25-18=0.75$。横缝至 N12 轴线的净投影为 #box[$430-420=10$]、#box[$58.2-41-14=3.2$]，故净隙为 $sqrt(10^2+3.2^2)-4.65=#v2(weld.groups.at("横锚长缝").gap)$。扣除弦高后全梁净隙下界 #v4(weld.net)，外包至梁面最小 #v1(weld.minCover)。允许偏差另行控制，首件须试套箍筋。]
#let probe=A.spatial.probe
#sec[腹板中线试插与浇筑]
#small[计入纵缝外包后，片间净宽为 $78.5-2 times 18=#v1(probe.width)$。取直径 #probe.diameter 的圆柱量规，从梁顶沿 $z=0$ 试插至距梁底 50。将 N8（含偏钩）、N11、N13 的外包投影到 $u$ 轴，两侧各留 #v1(probe.allowance)，取空档中点并按整毫米复核。全梁 #probe.axes.len() 处，最小单侧净隙 #v2(probe.clear)。]
#mini[DXF 的 3D-PROBE 层标示各轴线。最大步距 #probe.step，按 #refn(code5,63,[JTG/T 3650 第 6.11.4 条]) 要求有效作用半径至少 #v2(probe.minRadius)，试验目标不小于 80。首末轴线距端面 #s0(probe.end.first())，在 50～100 范围内。]
#small[
+ 按 #refn(code5,34,[JTG/T 3650 第 4.4.4 条]) 及 #refn(code5,78,[第 6.15.12～6.15.14 条])，参照高性能混凝土要求采用专用垫块，侧面、底面各不少于 4 个/m²，错开布设。严禁使用普通砂浆垫块，绑丝头向内。预制件净保护层控制为 0～+5 mm。
+ 按实测棒径、作用范围和侧模距离确定振点。腹板中线距侧模 100。梁端、密箍及翼根先做足尺试验，采用高频振捣，配合附着式振捣，防止漏振、过振及骨架漂移。
+ 入模温度宜不高于 #mix.temp ℃。连续浇筑，防止沉降和塑性收缩裂缝。终凝后持续保湿，常温不少于 #mix.cure d，低温适当延长。检测强度、弹模、含气量、抗冻指标、外观及实体保护层。
]
#sec[阻水、排水与全寿命检查]
#small[按 #dur(42,[第 6.4.4 条])，桥面铺装与防水层连续并可靠收头，横坡不宜小于 1.5%。排水应引离梁体和支座，避免伸缩缝渗漏与端部积水。桥梁外侧翼缘另设滴水构造，不能在本片薄弱区事后凿槽。]
#small[保留梁端、支座及横隔梁的检修空间。建立初始裂缝和挠度记录，重点观察支点斜裂缝、跨中竖缝、翼下渗水、剥蚀和露筋。除冰盐使用或排水条件变化时重判环境作用等级。]
#mini[按梁号记录浇筑批次、试件、预拱测点和裂缝位置。]

#pagebreak()
= 工程数量与制图
== 钢筋展开长度
按钢筋中心线计算理论净长。斜长扣除上下圆弧占用的切线长，圆弧按实际弧长计。下列长度以 mm 为单位，成品计量不另加任意搭接或经验弯曲增量。
#sec[N1 与 N2]
$ l=L-2u_c+pi R+2(y_c-y_"端"), wide u_c=-1.5, quad y_c=#v1(g.yc), quad y_"端"=101.8 $
#small[两端各一段 90° 弧，中央直段为 19603。N1 取 $R=109.6$，得 #v2(g.steel.rows.at(0).length)。N2 取 $R=77.5$，得 #v2(g.steel.rows.at(1).length)。]
#sec[N3～N6]
设 $a=R tan(22.5 degree)$。N3 的上切距 $a_t=R$，其他为 $a$。实际斜直段 $l_d=sqrt(2)(y_i-y_t)-a-a_t$，中间直段 $l_m=19600-2 T$。上弧圆心角 N3 为 $pi/2$，其余为 $pi/4$。
$ l=l_m+2(l_d+R pi/4+R theta_t+l_t) $
#tab((14mm,1.2fr,1fr,1fr,1fr,1fr,1.25fr),(
 ([编号],[中段 $l_m$],[斜直段],[下弧],[上弧],[尾直段],[单根长]),
 ..g.bends.map(r=>(r.id,v2(r.midL),v2(r.diag),v2(r.botArc),v2(r.topArc),r.tail,v2(r.length)))
),pad:5.6pt,sz:9.3pt)
#sec[N8 箍筋]
#small[两条竖直肢各 $1446.5-86=1360.5$，底部水平段 78.5。两端 135° 与底部两个 90° 的弧角和为 450°，转动一侧钩平面不影响展开长度。]
$ l_8 &= 2 (y_1-y_7) + 2 |z_1| + (5 pi)/2 R + 2 l_"尾" \
    &=2 times 1360.5+78.5+2.5 pi times 22.75+2 times 48 \
    &approx #v2(g.steel.rows.at(7).length) " mm" $
#sec[其余直筋与混凝土]
#small[N7 两端留 29，N9 留 27，N12 留 30。N10 每根 $180-27+2800=2953$。N11 横向两端各留 30，长 2040。N13 长 1530，每端 1 根。混凝土按外形毛体积计，不扣钢筋。]
$ V_c &= [b h+(b_i-b) h'_f] L_0 times 10^(-9) \
    &=(200 times 1500+1900 times 120) times 19960 times 10^(-9) \
    &=#f(P.vol,5) " m"^3 $

#pagebreak()
== 单片梁钢筋明细与汇总
单位理论质量 $q_d=7850 times pi d^2/(4 times 10^6)$ kg/m，总质量按未舍入净长计算。N8 为 HPB300，其余为 HRB400。按两片骨架和全梁汇总，跨中箍筋只计一次。
#tab((.65fr,1.4fr,.68fr,.68fr,1.19fr,1.06fr,1.05fr,1fr),(
 ([编号],[用途],[$d$],[根数],[单长 / mm],[总长 / m],[kg/m],[合计 / kg]),
 ..g.steel.rows.map(r=>(r.id,r.name,r.d,r.num,v1(r.length),v3(r.lm),v4(r.unit),v2(r.kg)))
),sz:9.24pt,pad:4.6pt)
#cap[按钢种和公称直径汇总]
#tab((1.1fr,.76fr,1fr,1fr,1fr),(
 ([钢种],[直径],[总长 / m],[kg/m],[质量 / kg]),
 ..g.steel.sizes.map(r=>(r.mat,r.d,v3(r.lm),v4(r.unit),v2(r.kg)))
),sz:9.3pt,pad:4.15pt)
#let steel=g.steel
#note[HRB400 共 #v2(steel.by.HRB400) kg，HPB300 共 #v2(steel.by.HPB300) kg，单片净计 #v2(steel.total) kg。含钢量 #v2(A.det.kgm) kg/m³。均不计损耗、焊材、支座及单独设计的连接构件。]
#mini[理论质量按公称面积与密度统一计算。若采购按产品标准中的圆整单位质量结算，合计会有小幅差别。明细表与主图使用同一口径。]

#pagebreak()
#heading(numbering:none)[设计总结] <summary>
#sec[第 2 组的计算结论]
采用两片焊接骨架。由梁底向上各排为 2Φ32、2Φ25、2Φ22、2Φ32、2Φ32、2Φ32。N1、N2 通过支点后上弯至 N7。N3～N6 依次弯起，首排在支点转向翼板。每片梁配 #g.ties.len() 道双肢 φ8 箍筋，支座内侧 2300 范围最大间距 95，一般段 125。
#tab((1.86fr,1.06fr,1.22fr,.95fr),(
 ([验算项目],[计算值],[控制值或条件],[结论]),
 ([跨中抗弯 / kN·m],v2(sa.Mu),[$>= #v2(P.Md)$],[满足]),
 ([沿梁正截面最小余量 / kN·m],v2(control(A).reserve),[$>=0$],[满足]),
 ([斜截面抗弯下界余量 / kN·m],v2(A.j.margin),[$>=0$],[满足]),
 ([混凝土与箍筋最小余量 / kN],v2(A.s.strong),[$>=0$],[满足]),
 ([施工最大压应力 / MPa],v3(A.c.sc),[$<= #v2(A.c.concrete)$],[满足]),
 ([施工最下排拉应力 / MPa],v2(A.c.sb),[$<=300$],[满足]),
 ([施工主拉应力 / MPa],v4(A.c.tau),[$<= #v4(A.c.tie)$],[箍筋足够]),
 ([最大裂缝宽度 / mm],f(wa.w,6),[$<=0.20$],[按Ⅱ-C 满足]),
 ([可变作用挠度 / mm],v2(A.w.wq),[$<= #v2(A.w.limit)$],[满足]),
 ([预拱度 / mm],v1(A.w.adopt),[总挠度超 $L/1600$],[跨中向上])
),sz:9.3pt,pad:4.74pt,al:(left,center,center,center))
#small[12Φ28 虽满足抗弯，裂缝却略超限。混合直径排布兼顾了最下排位置、裂缝余量和首排弯起筋的锚固空间。考虑弯弧后，沿梁正截面最小余量出现在 N4 下切点靠支座的一侧。平行直段最小净距 #v2(parq.gap) mm，扣除 2 mm 后可选 5～10 mm 单粒级。]
#sec[设计适用范围]
#small[本设计按第 2 组给定效应完成一片内主梁的纵向弯剪设计、施工阶段应力和正常使用验算。按预制长 #g.L0 mm 计，混凝土 #f(P.vol,5) m³，钢筋 #v2(g.steel.total) kg。焊缝试拼外包至邻筋的净隙下界仅 #v3(weld.net) mm，首件须核对外包、套箍和试浇密实度。]
#small[结论限于所列荷载、环境及支承条件，材料指标须经试验确认。计算书和图纸仅供课程设计使用。工程应用另据桥址复核耐久性、横向连接、局部轮载、支座及施工工况。]
#note[配套图纸　M-01 为四开米格图，S-01 为 A3 主梁配筋图，含规定视图和钢筋明细。S-02 为 A3 补充放样详图。]

#pagebreak()
#heading(numbering:none)[参考文献与条文索引] <refs>
#let cite(i,url,title,extra)=block(width:100%,above:11pt,below:10pt,inset:(y:3.5pt),breakable:false)[
  #grid(columns:(9mm,1fr),align:(left, left),sans("["+str(i)+"]",sz:10.2pt,b:true,color:accent),[
    #if url!=none {link(url,sans(title,sz:10.4pt,b:true,color:accent))}else{sans(title,sz:10.4pt,b:true)}
    #block(above:9pt,inset:(top:3pt))[#set text(size:11pt);#set par(leading:8.6pt);#extra]
  ])
]
#cite(1,code1,[公路钢筋混凝土及预应力混凝土桥涵设计规范　JTG 3362—2018],[
第 3 章材料，第 4.1、4.3、4.5 节跨径与耐久性，第 5.2 节受弯构件，第 6.4、6.5 节裂缝和挠度，第 7.2 节施工应力，第 9.1～9.3 节构造，附录 B 拉压杆模型。])
#cite(2,code2,[公路桥涵设计通用规范　JTG D60—2015],[
表 1.0.4、1.0.5 使用年限和分类，第 4.1.5、4.1.6 条作用组合及安全等级，第 4.1.10 条吊装动力系数，表 4.2.1 重度。])
#cite(3,code3,[公路工程技术标准　JTG B01—2014],[
第 6.0.2 条桥涵分类和第 6.0.11 条设计使用年限。])
#cite(4,code4,[公路工程混凝土结构耐久性设计规范　JTG/T 3310—2019],[
第 4.4 节冻融分级，第 5.2～5.3 节集料、混凝土，第 6.2～6.4 节保护层、裂缝及构造防护。])
#cite(5,code5,[公路桥涵施工技术规范　JTG/T 3650—2020],[
第 4 章钢筋加工与拼装，附录 A 焊接质量，第 6.4、6.11、6.13、6.15 节集料、振捣及混凝土，第 17 章预制构件吊装。])
#cite(6,code6,[公路工程结构可靠性设计统一标准　JTG 2120—2020],[
第 3.2 节安全等级及结构重要性。])
#cite(7,none,[钢筋混凝土用钢　第 2 部分　热轧带肋钢筋　GB 1499.2—2024],[
表 3 公称尺寸和横肋高度，第 5.4 条交货型式。光圆钢筋另按 GB 1499.1—2024。焊接与验收配合使用 JGJ 18。])
#cite(8,none,[长沙理工大学　结构设计原理课程设计 B　课程文件],[
钢筋混凝土简支 T 梁主梁设计任务书、指导书、课程设计课件、评分表和第 2 组分配资料。另参照课程设计涉及例题中焊接骨架、抗剪、抵抗弯矩图和正常使用计算。])
#cite(9,none,[叶见曙　结构设计原理],[北京，人民交通出版社，2021。])
#cite(10,none,[道路工程制图标准　GB 50162—92],[第 2 章图幅、图标、字高、图线与视图，第 4.2 节钢筋混凝土结构制图。])
#mini[点击上方蓝色文献名称可查交通运输部公开文本。表格与图纸按显示精度圆整，判定和汇总使用未舍入数值。]
