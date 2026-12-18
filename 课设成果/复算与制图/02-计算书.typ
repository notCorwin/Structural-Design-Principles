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
 #v(10mm)
]
#pagebreak()
#heading(numbering:none,outlined:false)[目录]
#context {
  let topics = query(heading.where(outlined:true)).filter(it => it.level <= 2)
  contents-column(topics, query(<body>).first().location().page())
}
#pagebreak()
#include "前置资料.typ"
#pagebreak()

#let f(x,n) = if x == none {"—"} else {value(x,nd:n)}
#let v1(x) = f(x,1)
#let v2(x) = f(x,2)
#let v3(x) = f(x,3)
#let v4(x) = f(x,4)
#let refn(no,pg,it) = text(fill:accent,link(no+"#page="+str(pg),it))
#let jt(pg,t) = refn(code1,pg,t)
#let jm(pg,t) = refn(code2,pg,t)
#let dur(pg,t) = refn(code4,pg,t)
#let end = A.f.sec.first()
#let sh = A.s
#let lift = A.c
#let wa = A.f.widths.last()
#let r = A.w
#let steel = g.steel
#set text(size:11.75pt)
#set par(leading:8.6pt,spacing:9pt)
#show math.equation.where(block:true): set block(above:10.5pt,below:10.5pt)

= 设计资料与作用效应组合 <design>
== 主梁与材料
按表 1 的 20 m 跨径及表 2 第 #info.group 组设计一片预制简支 T 形内主梁。长度用 mm，力用 kN，弯矩用 kN·m，应力用 MPa。预制长 $L_0=#g.L0$，计算跨径 $L=#g.L$，半跨 $H=#g.H$。$u$ 自支座中心向跨中量，$y$ 自梁顶向下量。

梁高 $h=#g.h$，腹板宽 $b=#g.b$，翼板宽取梁间距 $b_i=#g.bi$。翼板按平均厚度计算。
$ h'_f=(#g.root+#P.edge)/2=#P.hf, quad A_c=b h+(b_i-b)h'_f=#f(P.A,0) " mm"^2 $
按 #jt(22,[JTG 3362 第 4.3.3 条])，将翼板超过端厚 $h'_1=80$ 的部分视为承托。单侧悬出 950，计入宽度 $b_h=min(950,3 times (160-80))=#P.haunch$。受压翼缘有效宽度为
$ b'_f=min(L/3,b_i,b+2b_h+12h'_1)=min(6533.33,2100,1640)=#P.bf $

按 #jt(14,[JTG 3362 第 3 章])，#P.grade 混凝土 $f_("ck")=#v1(P.fck)$，$f_("tk")=#v2(P.ftk)$，$f_("cd")=#v1(P.fcd)$，$f_("td")=#v2(P.ftd)$，$E_c=#f(P.E,0)$。#info.main 主筋 $f_("sk")=400$，$f_("sd")=#g.fs$，$E_s=#g.Es$。#info.tie 箍筋 $f_("sk")=300$，$f_("sv")=#g.fv$。

设计使用年限 #info.life 年。#(info.env)类环境按微冻、中度饱水、无盐取Ⅱ-C（#dur(20,[JTG/T 3310 表 4.4.2])）。工厂预制，最外层保护层按 #jt(104,[JTG 3362 表 9.1.1]) 取 $30-5=25$，各筋净厚还须不小于公称直径。

== 跨中弯矩
结构重要性等级#info.grade，$gamma_0=1.0$。按一级公路中桥设计（#jm(5,[JTG D60 表 1.0.5])），$gamma_L=1.0$。按 #jm(23,[第 4.1.5、4.1.6 条])，汽车为主导可变作用。承载能力极限状态的基本组合计汽车冲击，正常使用极限状态的频遇、准永久组合不计冲击。
$ "基本组合" quad M_* &= gamma_0 [1.2 times #v2(g.G)+1.4 times (#v2(g.Qi)+0.75 times #v2(g.P))] = #v4(P.Md) \
  "频遇组合" quad M_s &= #v2(g.G)+0.7 times #v2(g.Q)+0.4 times #v2(g.P) = #v2(P.Ms) \
  "准永久组合" quad M_l &= #v2(g.G)+0.4 times (#v2(g.Q)+#v2(g.P)) = #v2(P.Ml) $
== 弯矩与剪力包络
支点弯矩为零。各组合弯矩按抛物线分布，$M(H)$ 取相应的跨中值。表 2 的剪力已为设计值，沿半跨线性插值。
$ phi(u)=u(L-u)/H^2, quad M(u)=M(H) phi(u) $
$ V_* (u)=gamma_0 [#v2(g.V0)-(#v2(g.V0)-#v2(g.Vh)) u/#g.H] $

#pagebreak()
= 跨中正截面设计与复核 <flexure>
== 所需纵筋面积
焊接骨架选 φ8 箍筋，初估 $a_s=25+8+0.07h=138$，$h_0=h-a_s=#A.f.guess$。按 #jt(31,[JTG 3362 第 5.2.1～5.2.3 条]) 计算界限弯矩。
$ M_f=f_("cd") b'_f h'_f (h_0-h'_f/2) times 10^(-6)=#v2(A.f.limit)>M_* $
属第一类 T 形截面，按单筋矩形截面求解。
$ x=h_0-sqrt(h_0^2-(2 times 10^6 M_*)/(f_("cd") b'_f))=#v3(A.f.x), quad A_("s,req")=(f_("cd") b'_f x)/f_("sd")=#v2(A.f.req) " mm"^2 $

== 纵筋配置与净距
两片焊接骨架每排共两根，最下排轴线距底 $a_1=53.5$。按 GB 1499.2—2024 表 3 取内径加两倍横肋高度为外包径 $D$，同片各排贴合。

试配 12Φ28（$D=31.6$），按第 #section-link(<crack>) 节算得跨中裂缝宽度 #v4(A.f.trial.at(1).w) mm，超过 0.20 mm。改配 8Φ32、2Φ25、2Φ22。N2 用 Φ25 留出端部箍肢净距，N3 用 Φ22 弯入翼板。
$ a_i=a_(i-1)+(D_(i-1)+D_i)/2, quad y_i=h-a_i, quad A_i=pi d_i^2/2 $
#tab((31mm,..(1fr,)*6),(
 ([自下向上],..range(1,7).map(i=>"N"+str(i))),
 ([公称直径 $d$],..g.D),
 ([外包径 $D$],..g.OD.map(v1)),
 ([距顶 $y_i$],..g.Y.map(v2)),
),sz:9.6pt,pad:4.6pt)
N8 弯曲半径 22.75（S-02）。按 #jt(112,[第 9.3.3、9.3.11 条]) 验算净距与保护层。
$ 78.5-35.8=42.7>=max(40,1.25 times 32)=40 $
$ c_("N1")=53.5-35.8/2=35.6>32, quad c_("N8")=53.5-22.75-4=#v2(g.bottomCover)>25 $

== 承载力与配筋率
$ A_s=sum A_i=#v2(sa.As) " mm"^2, quad h_0=(sum A_i y_i)/A_s=#v3(sa.h0), quad a_s=#v3(sa.ac) $
$ x=(f_("sd") A_s)/(f_("cd") b'_f)=#v3(sa.x)<h'_f, quad xi=x/h_0=#f(sa.xi,5)<xi_b=0.53 $
$ M_u=f_("sd") A_s (h_0-x/2) times 10^(-6)=#v2(sa.Mu)>M_*=#v2(P.Md) $
跨中抗弯满足要求。按 #jt(108,[第 9.1.12 条]) 验算最小配筋率，支点仅计 N1、N2。
$ rho_min=max(0.2%,0.45 f_("td")/f_("sd"))=#v4(A.f.minP)%, quad rho=A_s/(b h_0) $
跨中 $rho=#v3(sa.P)%$，支点 $rho=#v4(end.P)%$，均大于 $rho_min$。

#pagebreak()
= 腹筋设计 <web>
== 截面尺寸与剪力分配
按 #jt(36,[JTG 3362 第 5.2.11～5.2.13 条])，取 $h_(0,min)=#v2(sa.h0)$。简支 T 梁翼缘系数取 1.1。
$ V_max &= 0.51 times 10^(-3) sqrt(35) b h_(0,min)=#v2(sh.cap)>V_* (0)=#v2(P.V0) \
  V_lim &= 0.50 times 10^(-3) f_("td") b h_(0,min)=#v2(sh.lim) $
截面尺寸满足要求。$u>=#v1(sh.ulim)$ 时 $V_*<=V_lim$，可按构造配箍。距支座半个梁高处 $V_* (750)=#v2(sh.Vprime)$，混凝土和箍筋分担 90%（下限 60%），分割线取 $V_c=#v2(sh.share)$。
#art("03-shear","图 2　半跨剪力包络与弯起钢筋的剪力分配",w:94%)
== 箍筋间距与数量
支点 $h_0=#v2(end.h0)$，$p=min(100rho,2.5)=#v4(end.P)$。双肢 φ8 箍筋 $A_("sv")=2 times pi 8^2/4=#v3(g.av) " mm"^2$。
$ s_v=(0.2 times 10^(-6) times 1.1^2 (2+0.6p)sqrt(35) A_("sv") f_("sv") b h_0^2)/V_c^2=#v2(sh.svmax) $
按 #jt(114,[第 9.3.12 条])，箍径 $8>=max(8,32/4)$。支座向跨中加密 $2300>h$，箍距最大 $95<100$。其余跨内取 $125<min(h/2,400)$，$rho_("sv")=A_("sv")/(125b)=#v3(100*sh.lower.last().rho)%>0.14%$。

首箍距梁端 31，至跨中依次布置 $105+2 times 95+74+26 times 80+60 times 125$。跨中共用一道，全梁 $2 times 91-1=#g.ties.len()$ 道。
== 弯起钢筋面积与位置
N3～N6 成对弯起 45°，轴线半径 $R=10.5d+6$。记上、下折点为 $(U,y_t)$、$(B,y_i)$，梁轴交点及下弧水平切点横坐标为 $C$、$T$。
$ B=U+y_i-y_t, quad C=U+750-y_t, quad T=B+R tan 22.5 degree $
按 #jt(39,[式 5.2.13-2])，首排取 $s=750$，其余取前排的 $B$。所需与实配面积用 mm²。
$ V_("sb")=max(0,V_* (s)-V_c), quad A_("sb,req")=V_("sb")/(0.75 times 10^(-3) f_("sd") sin 45 degree) $
#tab((.67fr,.7fr,.8fr,1fr,1fr,1fr,.83fr,.9fr,1fr),(
 ([弯筋],[$U$],[$y_t$],[$C$],[$B$],[$T$],[$V_("sb")$],[所需],[实配]),
 ..g.bends.enumerate().map(pair=>{
   let (i,v)=pair
   let w=sh.shares.at(i)
   (v.id,v.U,v1(v.yt),v2(v.C),v2(v.B),v2(v.T),v2(w.Vs),v2(w.req),v2(w.have))
 }),
),sz:9.4pt,pad:4pt)
N3、N4 配筋足够，N5、N6 按构造弯起，无需另设斜筋。

#pagebreak()
= 沿梁正截面与斜截面抗弯复核 <bending>
== 抵抗弯矩图
从支座向跨中，按第 #section-link(<flexure>) 章计算已转入水平段的 $k$ 排钢筋的抗力。弯矩沿半跨递增，每段取下一排下切点靠支座侧或跨中复核。抵抗弯矩水平线与包络线的交点满足
$ M_* (u_k)=M_(u,k), quad u_k=H(1-sqrt(1-M_(u,k)/M_*)) $
#tab((.5fr,1fr,1fr,.76fr,1fr,1fr,1fr,1fr),(
 ([$k$],[$A_s$ / mm²],[$h_0$],[$x$],[$M_(u,k)$],[$u_k$],[段末 $u$],[$M_* (u)$]),
 ..A.f.sec.enumerate().map(pair=>{
   let (i,v)=pair
   let t=A.f.tests.at(i)
   (v.k,v2(v.As),v2(v.h0),v2(v.x),v2(v.Mu),v2(v.full),v2(t.u),v2(t.M))
 }),
),sz:9.5pt,pad:4pt)
沿梁各段正截面抗弯均满足要求。弯矩包络图与抵抗弯矩图（M-01）以 $u$ 为共用横坐标，自 $C_i$ 处的 $M_(u,i-1)$ 斜连至 $B_i$ 处的 $M_(u,i)$，相邻两排间水平连接。虚线按 $T_i$ 分段。

== 弯起位置与锚固
按 #jt(113,[JTG 3362 第 9.3.8～9.3.10 条])，首排上折点位于支座中心，其余各排 $U_i<=B_(i-1)$，弯筋逐排搭叠。$C_i$ 应在不需要点 $u_(i-1)$ 的支座侧，弯起点距充分利用点 $u_i$ 至少 $h_(0,i)/2$。按较靠近跨中的切点 $T_i$ 复核。
#tab((.8fr,1fr,1fr,1.1fr,1fr,1fr),(
 ([弯筋],[$u_(i-1)-C_i$],[$s_1=u_i-T_i$],[$h_(0,i)/2$],[锚固投影],[所需 $33d$]),
 ..A.f.tests.slice(0,4).map(t=>(t.name,v2(t.out),v2(if t.uf!=none {t.uf - t.u}),v2(t.half),v2(t.horiz),t.la)),
),pad:4pt)
“—”表示抗力大于跨中弯矩，无交点。按 #jt(105,[表 9.1.4])，锚固投影自充分利用点量至自由端，无交点时自跨中量。起吊时梁端上缘受拉，尾长按 $20d$ 控制。

N3 在支座横向弯入翼板贴焊 N13，尾长 $480>20 times 22$。N4～N6 贴焊 N7，尾长 $680>20 times 32$，自由端横坐标 $U-R tan 22.5 degree-680$。

N1、N2 共 4 根通过支点，满足至少 2 根且不少于总数 1/5 的要求。两列主筋均在支点外直角上弯至 N7，受拉区无截断。两排锚固投影均大于 $u_2=#v2(end.full)>28 times 32$。按 #jt(106,[表 9.1.5])，端弯内径分别为 187.2、130，均不小于 $5d$，竖直段 1235.1 大于 $10d$。

每片骨架 6 层，最大直径 32，采用双面侧焊。按相邻较大直径取弯折处直段每面焊长 $5d$、纵向短缝每面 $2.5d$，短缝中心距 875。本梁按无扭矩、无计算受压筋设计，N8 采用双肢 U 箍，两端以 135° 弯钩包住 N7（S-02）。

纵筋与箍筋符合第 9.1.4、9.3.8～9.3.12 条，按 #jt(40,[第 5.2.14 条]) 可免算斜截面抗弯承载力。

#pagebreak()
= 斜截面抗剪复核 <shear>
== 斜截面水平投影
按 #jt(34,[JTG 3362 第 5.2.8～5.2.10 条])，起点 $s$ 取距支座 $h/2$ 处、变箍处及各排的 $B$、$T$ 点。剪压端 $t=s+c$，在同一位置取弯矩和剪力包络值。以 $t_0=s+h_0 (s)$ 试算，按分段配筋更新 $h_0 (t)$，回代至 $t$ 稳定。
$ m=(10^3 M_* (t))/(V_* (t) h_0 (t)), quad c=0.6 min(m,3) h_0 (t) $
#let ex = sh.checks.at(2)
以 $s=750$ 为例，$t_0=#v2(ex.trace.first().t)$，$t_1=#v2(ex.trace.at(1).t)$，回代得 $t=#v2(ex.t)$，计入 4 排水平筋。
$ m=(10^3 times #v2(ex.M))/(#v2(ex.V) times #v3(ex.h0))=#v3(ex.m)>3, quad c=1.8 h_0 (t)=#v2(ex.C) $

== 抗剪承载力
纵筋配筋百分率 $p$ 取起点靠支座侧的值，上限 2.5。按最大箍距 125 取 $rho_("sv")=#f(sh.lower.last().rho,8)$。不计弯起钢筋的有利作用，按 #jt(35,[式 5.2.9-2]) 计算混凝土和箍筋的抗剪承载力。
#let factor=0.45e-3*1.1*g.b*calc.sqrt(calc.sqrt(35)*sh.lower.last().rho*g.fv)
$ V_("cs")=0.45 times 10^(-3) times 1.1 b h_0 (t) sqrt((2+0.6p) sqrt(35) rho_("sv") f_("sv"))=#f(factor,6) h_0 (t) sqrt(2+0.6p) $
#tab((.8fr,.93fr,.89fr,.93fr,.92fr,.93fr,.68fr,.68fr,.86fr,.86fr),(
 ([位置],[$s$],[$c$],[$t$],[$h_0 (t)$],[$M_* (t)$],[$m$],[$p$],[$V_* (t)$],[$V_("cs")$]),
 ..sh.checks.map(v=>(if v.name.starts-with("变箍") {"变箍"} else {v.name},v2(v.s),v2(v.C),v2(v.t),v2(v.h0),v2(v.M),v3(v.m),v3(v.P),v2(v.V),v2(v.vcs))),
),sz:9.2pt,pad:4.7pt)
#let critical = sh.checks.sorted(key:v=>v.margin).first()
$s=#critical.s$ 处控制，代入该段的 $h_0$ 与 $p$ 得
$ V_("cs")=#f(factor,6) times #v3(critical.h0) sqrt(2+0.6 times #f(critical.P,5))=#v2(critical.vcs)>V_* (t)=#v2(critical.V) $
#sh.checks.len() 处斜截面抗剪均满足要求，最小余量为 #v2(critical.margin) kN。

#pagebreak()
= 施工阶段应力验算 <construction>
== 起吊内力
主梁脱模并达到设计强度及弹性模量后，在两支座中心处兜底起吊，每端悬出 $a=0.18$ m。按 #jm(26,[JTG D60 第 4.1.10 条及表 4.2.1])，重度取 26 kN/m³，动力系数取 1.20。
$ q=1.20 times 26 times 0.528=#v4(lift.q) " kN/m", quad V(0^+)=q times 19.60/2=#v2(lift.V) $
$ M(0)=-q a^2/2=#v4(lift.mn), quad M(H)=q times 19.60^2/8+M(0)=#v2(lift.mp) $
== 换算截面与正应力 <transformed>
按 #jt(78,[JTG 3362 第 7.2.4 条])，$n=E_s/E_c=#v4(lift.rows.last().n)$。正弯矩区取 $w=b'_f$，开裂换算截面按 $x_0>h'_f$ 计算。
$ (b x_0^2)/2+(w-b)h'_f (x_0-h'_f/2)=n A_s (h_0-x_0) $
$ I_("cr")=(w x_0^3-(w-b)(x_0-h'_f)^3)/3+n sum A_i (y_i-x_0)^2 $
$ sigma_c=(10^6 abs(M) x_0)/I_("cr"), quad sigma_s (y)=n (10^6 abs(M)(y-x_0))/I_("cr") $
取第 #section-link(<bending>) 章各段末端，$M=M(0)+q u(L-u)/(2 times 10^6)$。表中 $I_("cr")$ 用 $10^9$ mm⁴。
#tab((.54fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$k$],[$u$],[$M$],[$x_0$],[$I_("cr")$],[$sigma_c$],[$sigma_s (y_1)$]),
 ..lift.rows.map(v=>(v.k,v2(v.u),v2(v.M),v2(v.x),v3(v.Icr/1e9),v3(v.sc),v2(v.sb))),
),sz:9.45pt,pad:4.35pt)
#let neg=lift.neg
吊点负弯矩区从梁底向上量，取 $w=b$，受拉筋 N7 为 2Φ28，$h_0=1414$。解得 $x_0=#v2(neg.x)$，$I_("cr")=#v3(neg.Icr/1e9) times 10^9 " mm"^4$。梁底压应力 #v4(neg.sc)，N7 拉应力 #v4(neg.sb)，N12 拉应力 #box[$sigma_s (1500-58.2)=#v4(neg.deck)$]。

跨中控制，混凝土压应力 $#v3(lift.rows.last().sc)<0.8 f_("ck")=#v2(lift.concrete)$，最下排钢筋拉应力 $#v2(lift.rows.last().sb)<0.75 f_("sk")=300$，正应力满足要求。
== 中性轴主拉应力
按 #jt(79,[第 7.2.5、7.2.6 条])，取最小内力臂 $z_min=min(h_0-x_0/3)=#v2(lift.zmin)$。
$ sigma_("tp")=(10^3 V(0^+))/(b z_min)=#v4(lift.tau)<f_("tk")=#v2(P.ftk) $
因 $sigma_("tp")>0.25 f_("tk")=#v2(lift.threshold)$，按最大箍距验算。$tau_v=A_("sv") times (0.75 times 300)/(b times 125)=#v4(lift.tie)>sigma_("tp")$，箍筋可承担全部主拉应力。

#pagebreak()
= 正常使用极限状态验算 <service>
== 最大裂缝宽度 <crack>
按 #jt(69,[JTG 3362 第 6.4.2～6.4.5 条])，带肋钢筋、非板式受弯构件取 $C_1=C_3=1$。按 N1 公称直径取保护层厚度 $c$，焊接骨架按换算直径 $d$ 计算。
$ C_2=1+0.5 M_l/M_s=#v4(P.C2), quad c=53.5-16=37.5 $
$ d=1.3 (8 times 32^2+2 times 25^2+2 times 22^2)/(8 times 32+2 times 25+2 times 22)=#v3(1.3*wa.de) $
$ A_("te")=2a_s b=#v2(wa.ate) " mm"^2, quad rho_("te")=min(A_s/A_("te"),0.10)=0.10 $
$ sigma_("ss")=(10^6 M_s)/(0.87 A_s h_0)=#v3(wa.ss), quad W_("cr")=C_1 C_2 C_3 (sigma_("ss"))/E_s (c+d)/(0.36+1.7 rho_("te")) $
按第 #section-link(<bending>) 章各段末端的水平筋和频遇弯矩计算，前四段裂缝宽度依次为 #A.f.widths.slice(0,4).map(t=>v4(t.w)).join("、") mm。跨中最大，$W_("cr")=#v4(wa.w)<0.20$ mm，满足 #dur(41,[JTG/T 3310 表 6.3.1]) 的Ⅱ-C 限值。

== 等效刚度 <stiffness>
按 #jt(72,[第 6.5.1、6.5.2 条]) 取全宽 $w=#g.bi$。由第 #section-link(<transformed>) 节得 $x_0=#v2(r.x)$，$I_("cr")=#v3(r.Icr/1e9) times 10^9 " mm"^4$。
$ A_0=A_c+(n-1)A_s=#v1(r.A0) " mm"^2 $
$ y_0=(b h^2+(w-b)(h'_f)^2+2(n-1)A_s h_0)/(2A_0)=#v2(r.y0) $
$ I_0=(b h^3+(w-b)(h'_f)^3)/3+(n-1)sum A_i y_i^2-A_0 y_0^2=#v3(r.I0/1e9) times 10^9 " mm"^4 $
$ S_0=b y_0^2/2+(w-b)h'_f (y_0-h'_f/2)=#v3(r.S0/1e6) times 10^6 " mm"^3 $
$ M_("cr")=2 f_("tk") S_0 times 10^(-6)=#v2(r.Mcr)<M_s, quad r=(M_("cr")/M_s)^2=#v4(r.r) $
$ B_0=0.95 E_c I_0=#v4(r.B0/1e15) times 10^15, quad B_("cr")=E_c I_("cr")=#v4(r.Bcr/1e15) times 10^15 $
$ B=(r/B_0+(1-r)/B_("cr"))^(-1)=#f(r.B/1e15,5) times 10^15 " N·mm"^2 $

== 挠度与预拱度 <camber>
按 #jt(73,[第 6.5.3～6.5.5 条])，C35 取 $eta=1.60$，结构重力弯矩按恒载弯矩 $G=#v2(g.G)$ 计。
$ f_s=eta (5 times 10^6 M_s L^2)/(48B)=#v3(r.wl), quad f_G=f_s G/M_s=#v3(r.wg) $
可变作用挠度 $f_Q=f_s-f_G approx #v2(r.wq)<L/600=#v2(r.limit)$，满足要求。

总挠度 $f_s>L/1600=#v2(r.threshold)$，应设预拱。跨中 $f_G+f_Q/2=#v2(r.cam)$，取向上 #v1(r.adopt) mm。按 $v(u)=#v1(r.adopt) phi(u)$ 放样，四分点 #box[$v(4900)=#v1(r.quarter)$ mm]。

#pagebreak()
= 单片主梁材料用量 <quantity>
== 钢筋展开长度
按 S-01、S-02 所示钢筋轴线计算。N1、N2 两端各弯 90°，圆心位于支座中心线外 1.5，半径分别为 109.6、77.5。
$ l_(1,2)=19600+2 times 1.5+pi R+2(1336.9-101.8) $
$ l_8=2(1446.5-86)+78.5+2.5 pi times 22.75+2 times 48=#v1(steel.rows.at(7).length) $

N3～N6 下弧切线长 $a=R tan 22.5 degree$，上弧转角 $theta$，上弧切线长 $a_t=R tan(theta/2)$。N3 取 $(theta,l_t)=(pi/2,480)$，其余取 $(pi/4,680)$，$l_t$ 为尾直段长。
$ l=L-2T+2[sqrt(2)(y_i-y_t)-a-a_t+R(pi/4+theta)+l_t] $
其余直筋长度及各编号根数见 S-01 钢筋明细表。

== 钢筋质量与混凝土体积
按钢种及公称直径汇总长度 $L_d$（m），理论质量 $m_d=(7850 pi d^2 L_d)/(4 times 10^6)$ kg。
#tab((25mm,..(1fr,)*8),(
 ([规格],..steel.sizes.map(t=>(if t.mat=="HPB300" {"φ"} else {"Φ"})+str(t.d))),
 ([$L_d$ / m],..steel.sizes.map(t=>v3(t.lm))),
 ([$m_d$ / kg],..steel.sizes.map(t=>v2(t.kg))),
),sz:9.4pt,pad:4.8pt)
按未舍入值合计，HRB400 为 #v2(steel.by.HRB400) kg，HPB300（N8）为 #v2(steel.by.HPB300) kg，钢筋共 #v2(steel.total) kg。

混凝土按毛体积计，$V=A_c L_0 times 10^(-9)=#f(P.vol,5) " m"^3$。

#heading(numbering:none)[设计总结] <summary>
跨中配筋由裂缝宽度控制。N4 下切点靠支座侧仅有三排水平主筋，正截面抗弯余量最小，为 #box[#v2(A.f.tests.at(1).reserve) kN·m]。斜截面抗剪由变箍处控制。

#heading(numbering:none)[参考文献] <refs>
#block[
#set text(size:10.8pt)
#set enum(spacing:5pt)
+ #link(code1)[公路钢筋混凝土及预应力混凝土桥涵设计规范（JTG 3362—2018）.]
+ #link(code2)[公路桥涵设计通用规范（JTG D60—2015）.]
+ #link(code4)[公路工程混凝土结构耐久性设计规范（JTG/T 3310—2019）.]
+ 钢筋混凝土用钢　第 2 部分　热轧带肋钢筋（GB 1499.2—2024）.
+ 叶见曙. 结构设计原理. 北京，人民交通出版社，2021.
]
