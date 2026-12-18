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
  let topics = query(heading.where(outlined:true)).filter(it => it.level <= 4)
  contents-column(topics, query(<design>).first().location().page())
}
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
#let det = A.det
#let lift = A.c
#let wa = A.f.widths.last()
#let r = A.w
#let steel = g.steel
#let bar(i) = steel.rows.at(i - 1)
#let spec(i) = [#(bar(i).num)Φ#(bar(i).d)]
#let pos = lift.rows.last()
#let bend = g.bends.first()
#let share = sh.shares.first()
#let moment(j) = g.As.zip(g.Y).map(((area, y)) => area * calc.pow(y, j)).sum()
#set par(spacing:13pt)

= 设计资料与作用效应组合 <design>
== 主梁与材料
按第 #info.group 组参数，设计一片标准跨径为 #g.std~m 的预制简支 T 形内主梁。

预制梁长 $L_0=#g.L0 " mm"$，计算跨径 $L=#g.L " mm"$，半跨 $H=#g.H " mm"$。\
梁高 $h=#g.h " mm"$，腹板宽 $b=#g.b " mm"$，翼板宽取梁间距 $b_i=#g.bi " mm"$。\
翼板端厚 $h'_1=#P.edge " mm"$，根厚 $h'_2=#g.root " mm"$，取二者平均值计算截面面积。
#pair(
  ($h'_f$, $(h'_1+h'_2)/2$, $(#P.edge + #g.root)/2$, $#P.hf " mm"$),
  ($A_c$, $b h+(b_i-b) h'_f$, $#g.b times #g.h+(#g.bi - #g.b) times #P.hf$, $#f(P.A,0) " mm"^2$),
)
按 #jt(22,[JTG 3362 第 4.3.3 条])，将翼板增厚部分作为承托，求单侧计入宽度及受压翼缘有效宽度。
#pair(
  ($b_h$, $min((b_i-b)/2,3(h'_2-h'_1))$, $min((#g.bi - #g.b)/2,3(#g.root - #P.edge))$, $#P.haunch " mm"$),
  ($b'_f$, $min(L/3,b_i,b+2b_h+12h'_1)$, $min(#v2(g.L/3),#g.bi,#g.b+2 times #P.haunch+12 times #P.edge)$, $#P.bf " mm"$),
)
材料的强度和弹性模量按 #jt(15,[JTG 3362 第 3 章]) 取值。
#tab((1fr,1.12fr,1.12fr,1fr),(
  ([材料],unit-head([强度标准值],[MPa]),unit-head([强度设计值],[MPa]),unit-head([弹性模量],[MPa])),
  ([#P.grade 混凝土],[$f_("ck")=#v1(P.fck)$\ $f_("tk")=#v2(P.ftk)$],
    [$f_("cd")=#v1(P.fcd)$\ $f_("td")=#v2(P.ftd)$],[$E_c=#f(P.E,0)$]),
  ([#info.main 主筋],[$f_("sk")=400$],[$f_("sd")=#g.fs$],[$E_s=#g.Es$]),
  ([#info.tie 箍筋],[$f_("sk")=300$],[$f_("sv")=#g.fv$],[—]),
),sz:10.5pt)

#(info.env)类环境按微冻、中度饱水、无盐取Ⅱ-C（#dur(20,[JTG/T 3310 表 4.4.2])）。按工厂预制布筋，最外层保护层以 25~mm 控制，各筋净厚不小于公称直径（参照 #jt(104,[JTG 3362 表 9.1.1])）。

#mini[中间量按未舍入值计算。]

#pagebreak(weak:true)
== 跨中弯矩
按 #jm(23,[JTG D60 第 4.1.5 条])，结构重要性等级为#info.grade，取结构重要性系数 $gamma_0=#v1(P.gamma)$。设计使用年限为 #info.life 年，参照 #box[#refn(code3,28,[JTG B01 表 6.0.11])]，取可变作用的荷载调整系数 $gamma_L=#v1(P.gammaL)$。

跨中恒载弯矩 $G=#v2(g.G) " kN·m"$，人群荷载弯矩 $P=#v2(g.P) " kN·m"$。汽车荷载为主导可变作用，计入冲击时弯矩 $Q_I=#v2(g.Qi) " kN·m"$，不计冲击时弯矩 $Q=#v2(g.Q) " kN·m"$。

基本组合及 #jm(25,[JTG D60 第 4.1.6 条])的频遇组合、准永久组合依次为
#steps($M_*$, $gamma_0 [1.2G+1.4 gamma_L (Q_I+0.75P)]$,
  $#v1(P.gamma) times [1.2 times #v2(g.G)+1.4 times #v1(P.gammaL) times (#v2(g.Qi)+0.75 times #v2(g.P))]$, $#v4(P.Md) " kN·m"$)
#pair(
  ($M_s$, $G+0.7Q+0.4P$, $#v2(g.G)+0.7 times #v2(g.Q)+0.4 times #v2(g.P)$, $#v2(P.Ms) " kN·m"$),
  ($M_l$, $G+0.4(Q+P)$, $#v2(g.G)+0.4 times (#v2(g.Q)+#v2(g.P))$, $#v2(P.Ml) " kN·m"$),
)
正截面抗弯验算采用 $M_*$，挠度验算采用 $M_s$，裂缝宽度验算采用 $M_s$ 和 $M_l$。

== 弯矩与剪力包络 <envelope>
$u$（mm）自支座中心向跨中量，$y$（mm）自梁顶向下量。弯矩由支点的零值按抛物线增至跨中最大值 $M(H)$，剪力设计值由支点的 $V_0=#v2(g.V0) " kN"$ 线性减至跨中的 $V_H=#v2(g.Vh) " kN"$。
#pair(
  ($M(u)$, $M(H) u(L-u)/H^2$, $M(H) u(#g.L - u)/#g.H^2$, $M(H) u(#g.L - u)/#f(g.H*g.H,0) " (kN·m)"$),
  ($V_* (u)$, $gamma_0 [V_0-(V_0-V_H) u/H]$, $#v1(P.gamma) times [#v2(g.V0) - (#v2(g.V0) - #v2(g.Vh)) u/#g.H]$, $(#v2(P.V0) - #v2(P.V0 - P.Vh) u/#g.H) " kN"$),
)

#pagebreak()
= 跨中正截面设计与复核 <flexure>
== 所需纵筋面积
选 φ#g.dt 光圆箍筋（#link(plain-steel)[GB 1499.1—2024]）。按保护层厚度 $c_min$、箍径 $d_v$ 和梁高初估受拉钢筋重心位置。
#pair(
  ($a_(s,0)$, $c_min+d_v+0.07h$, $25+#g.dt+0.07 times #g.h$, $#f(g.h - A.f.guess,0) " mm"$),
  ($h_(0,0)$, $h-a_(s,0)$, $#g.h - #f(g.h - A.f.guess,0)$, $#A.f.guess " mm"$),
)
按 #jt(31,[JTG 3362 第 5.2.1～5.2.3 条])，以初估有效高度计算界限弯矩。
#steps($M_f$, $f_("cd") b'_f h'_f (h_(0,0)-h'_f/2) times 10^(-6)$,
  $#v1(P.fcd) times #P.bf times #P.hf times (#A.f.guess - #P.hf/2) times 10^(-6)$,
  $#v2(A.f.limit) " kN·m" > M_*$)
属第一类 T 形截面，按单筋矩形截面求受压区高度和所需纵筋面积。
#pair(
  ($x$, $h_(0,0)-sqrt(h_(0,0)^2-(2 times 10^6 M_*)/(f_("cd") b'_f))$,
    $#A.f.guess - sqrt(#A.f.guess^2-(2 times 10^6 times #v4(P.Md))/(#v1(P.fcd) times #P.bf))$, $#v3(A.f.x) " mm"$),
  ($A_("s,req")$, $(f_("cd") b'_f x)/f_("sd")$, $(#v1(P.fcd) times #P.bf times #v4(A.f.x))/#g.fs$, $#v2(A.f.req) " mm"^2$),
)

#pagebreak(weak:true)
== 纵筋配置与净距
=== 纵筋布置
#let trial = A.f.trial.at(1)
试配 12Φ28（外包径 31.6~mm）时，跨中抗弯承载力 #v2(trial.Mu)~kN·m 已大于 $M_*$，但按第 #section-link(<crack>) 节算得的裂缝宽度 #v4(trial.w)~mm 超过 0.20~mm。故改配 8Φ32、2Φ25、2Φ22。N2 用 Φ25 留出端部箍肢净距，N3 用 Φ22 弯入翼板。

两片焊接骨架每排共两根，最下排轴线距底 $a_1=#g.a1 " mm"$。按 #link(ribbed-steel)[GB 1499.2—2024 表 3] 取内径加两倍横肋高度为外包径 $D$，同片各排贴合。以 N2 为例，计算各排轴线距顶距离和面积。
#pair(
  ($y_i$, $y_(i-1)-(D_(i-1)+D_i)/2$, $#v1(g.Y.first()) - (#v1(g.OD.first())+#v1(g.OD.at(1)))/2$, $#v2(g.Y.at(1)) " mm"$),
  ($A_i$, $(pi d_i^2)/2$, $(pi times #g.D.at(1)^2)/2$, $#v2(g.As.at(1)) " mm"^2$),
)
#tab((33mm,..(1fr,)*6),(
 ([自下向上],..range(1,7).map(i=>"N"+str(i))),
 ([公称直径 $d$ (mm)],..g.D),
 ([外包径 $D$ (mm)],..g.OD.map(v1)),
 ([距顶 $y_i$ (mm)],..g.Y.map(v2)),
 ([每排面积 $A_i$ (mm²)],..g.As.map(v2)),
),sz:9.8pt,pad:5.5pt)
每片骨架 #g.D.len() 层，最大直径 #g.D.first()~mm。两片骨架共配纵筋 #v2(sa.As)~mm²，大于抗弯所需的 #v2(A.f.req)~mm²。

梁顶通长架立筋 N7 取 #spec(7)，每片骨架一根，供 N8 箍钩包绕并与 N4～N6 上直段贴焊。起吊时 N7 承受吊点负弯矩产生的拉力，按第 #section-link(<negative>) 节复核。

本梁按无扭矩、无计算受压筋设计。N8 用双肢 U 箍，两端 135° 弯钩包住 N7，单侧偏转 #g.yaw° 使钩尾错开，偏转侧逐道交替（S-02）。

=== 净距与保护层
两片骨架轴线距腹板中心均为 $z=#v2(g.z) " mm"$，N8 弯曲半径 $R_v=#v2(g.R) " mm"$（S-02）。按 #jt(112,[第 9.3.3 条])和#jt(114,[第 9.3.11 条])验算最小净距及底部保护层。
#pair(
  ($s_min$, $max(40,1.25d_1)$, $max(40,1.25 times #g.D.first())$, $40 " mm"$),
  ($s$, $2z-D_1$, $2 times #v2(g.z) - #v1(g.OD.first())$, $#v1(g.gap) " mm" > s_min$),
)
#pair(
  ($c_("N1")$, $a_1-D_1/2$, $#g.a1 - #v1(g.OD.first())/2$, $#v1(g.a1 - g.OD.first()/2) " mm" > #g.D.first() " mm"$),
  ($c_("N8")$, $a_1-R_v-d_v/2$, $#g.a1 - #v2(g.R) - #g.dt/2$, $#v2(g.bottomCover) " mm" > 25 " mm"$),
)
两片骨架的横向净距及 N1 主筋、N8 箍筋的底部保护层厚度均满足要求。

#pagebreak(weak:true)
== 承载力与配筋率 <resistance>
跨中计入 N1～N6 共六排纵筋。由各排面积及其对梁顶的一次矩求有效高度。
#pair(
  ($A_s$, $sum A_i$, $4 times #v4(g.As.first())+#v4(g.As.at(1))+#v4(g.As.at(2))$, $#v2(sa.As) " mm"^2$),
  ($h_0$, $(sum A_i y_i)/A_s$, $#v2(moment(1))/#v4(sa.As)$, $#v3(sa.h0) " mm"$),
)
#pair(
  ($a_s$, $h-h_0$, $#g.h - #v3(sa.h0)$, $#v3(sa.ac) " mm"$),
  ($x$, $(f_("sd") A_s)/(f_("cd") b'_f)$, $(#g.fs times #v4(sa.As))/(#v1(P.fcd) times #P.bf)$, $#v4(sa.x) " mm" < h'_f$),
)
#pair(
  ($xi$, $x/h_0$, $#v4(sa.x)/#v3(sa.h0)$, $#f(sa.xi,5) < 0.53$),
  ($M_u$, $f_("sd") A_s (h_0-x/2) times 10^(-6)$,
    $#g.fs times #v4(sa.As) times (#v3(sa.h0) - #v4(sa.x)/2) times 10^(-6)$,
    $#v2(sa.Mu) " kN·m" > M_*$),
)
实配后受压区仍在翼缘内，$xi<xi_b=0.53$，跨中抗弯承载力满足要求。按 #jt(108,[第 9.1.12 条]) 验算最小配筋率，支点仅计 N1、N2。
#pair(
  ($rho_min$, $max(0.2%,0.45 f_("td")/f_("sd"))$, $max(0.2%,0.45 times #v2(P.ftd)/#g.fs)$, $#v4(A.f.minP)%$),
  ($A_(s,"支")$, $A_1+A_2$, $#v4(g.As.first())+#v4(g.As.at(1))$, $#v2(end.As) " mm"^2$),
)
#pair(
  ($rho_"跨中"$, $A_s/(b h_0)$, $#v4(sa.As)/(#g.b times #v3(sa.h0))$, $#v3(sa.P)% > rho_min$),
  ($rho_"支点"$, $A_(s,"支")/(b h_(0,"支"))$, $#v4(end.As)/(#g.b times #v3(end.h0))$, $#v4(end.P)% > rho_min$),
)
支点配筋率较低，仍高于 #v4(A.f.minP)%，跨中和支点均满足最小配筋率要求。

#pagebreak()
= 腹筋与构造钢筋设计 <web>
== 截面尺寸与剪力分配
按 #jt(36,[JTG 3362 第 5.2.11～5.2.13 条])，取跨中有效高度 $h_(0,min)=#v3(sa.h0) " mm"$，翼缘系数 $alpha_3=1.1$。
#pair(
  ($V_max$, $0.51 times 10^(-3) sqrt(f_("cu,k")) b h_(0,min)$,
    $0.51 times 10^(-3) sqrt(#str(P.fcu)) times #g.b times #v3(sa.h0)$, $#v2(sh.cap) " kN" > V_* (0)$),
  ($V_lim$, $0.50 times 10^(-3) f_("td") b h_(0,min)$,
    $0.50 times 10^(-3) times #v2(P.ftd) times #g.b times #v3(sa.h0)$, $#v2(sh.lim) " kN"$),
)
支点剪力为 #v2(P.V0)~kN，截面尺寸满足要求。按第 #section-link(<envelope>) 节的剪力包络，求构造配箍起点及距支座半个梁高处的剪力。
#pair(
  ($u_lim$, $H (V_* (0)-V_lim)/(V_* (0)-V_* (H))$,
    $#g.H times (#v2(P.V0) - #v4(sh.lim))/(#v2(P.V0) - #v2(P.Vh))$, $#v1(sh.ulim) " mm"$),
  ($V_* (h/2)$, $V_* (0)-(V_* (0)-V_* (H)) h/(2 H)$,
    $#v2(P.V0) - #v2(P.V0 - P.Vh) times #g.h/(2 times #g.H)$, $#v2(sh.Vprime) " kN"$),
)
$u>=u_lim$ 时 $V_* (u)<=V_lim$，可按构造配箍。取混凝土和箍筋分担比例 $xi_v=#f(sh.xi*100,0)%$（下限 60%），以分担的剪力 $V_c$ 作图 1 的水平分割线。
#steps($V_c$, $xi_v V_* (h/2)$, $#v2(sh.xi) times #f(sh.Vprime,5)$, $#v2(sh.share) " kN"$)
#art("03-shear","图 1　半跨剪力包络与弯起钢筋的剪力分配",w:87%)

#pagebreak(weak:true)
== 箍筋间距与数量 <ties>
=== 箍筋间距计算
支点 $h_0=#v3(end.h0) " mm"$，按支点纵筋配筋率及双肢 φ8 箍筋计算。
#pair(
  ($p$, $min(100rho_"支点",2.5)$, $min(100 times #f(end.P/100,8),2.5)$, $#v4(end.P)$),
  ($A_("sv")$, $(2 pi d_v^2)/4$, $(2 times pi times #g.dt^2)/4$, $#v3(g.av) " mm"^2$),
)
#steps($s_v$, $(0.2 times 10^(-6) alpha_3^2 (2+0.6p) sqrt(f_("cu,k")) A_("sv") f_("sv") b h_0^2)/V_c^2$,
  $(0.2 times 10^(-6) times 1.1^2 (2+0.6 times #f(end.P,5)) sqrt(#str(P.fcu)) times #v3(g.av) times #g.fv times #g.b times #v3(end.h0)^2)/#v4(sh.share)^2$,
  $#v2(sh.svmax) " mm"$)
=== 箍筋布置与配箍率
按 #jt(114,[第 9.3.12 条])，箍筋直径 $#g.dt " mm" >= max(8 " mm", d_1 slash 4)$。从支座向跨中的加密段长 $#g.split " mm" > h$，该段最大箍距为 $#g.sv1 " mm" < 100 " mm"$。其余跨内取 $#g.sv2 " mm" < min(h slash 2,400 " mm")$，按最大箍距验算配箍率。
#steps($rho_("sv")$, $A_("sv")/(b s_(v,max))$, $#v3(g.av)/(#g.b times #g.sv2)$, $#v3(100*sh.lower.last().rho)% > 0.14%$)
最大实配箍距 #g.sv2~mm 小于按分担剪力算得的上限 #v2(sh.svmax)~mm，最小配箍率也满足要求。

// 从一侧的实际箍筋坐标合并连续等距段，档数和代入式共用同一组数据。
#let half-ties = g.ties.filter(u => u <= g.H)
#let runs = {
  let segments = ()
  for (u,v) in half-ties.slice(0,-1).zip(half-ties.slice(1)) {
    let pitch = v - u
    if segments.len() == 0 or segments.last().pitch != pitch {
      segments.push((pitch:pitch, count:1, end:v))
    } else {
      segments.last().count += 1
      segments.last().end = v
    }
  }
  segments
}
首箍距梁端 #(g.a+half-ties.first())~mm，按下表向跨中布置。各段末箍位置 $u_i$ 从支座中心量起，向跨中为正。两侧在跨中共用一道箍筋。
#tab((37mm,..(1fr,)*runs.len()),(
  ([自梁端起],..range(1,runs.len()+1).map(i=>[第 #i 段])),
  ([间距 $s_v$ (mm)],..runs.map(v=>v.pitch)),
  ([档数 $n_i$],..runs.map(v=>v.count)),
  ([末箍 $u_i$ (mm)],..runs.map(v=>f(v.end,0))),
),sz:9.8pt,pad:5.5pt)
#steps($N$, $2(1+sum n_i)-1$, $2(1+#runs.map(v=>[#v.count]).join($+$))-1$, $#g.ties.len() "道"$)

#pagebreak(weak:true)
== 弯起钢筋面积与位置
N3～N6 成对弯起 45°。以 N3 为例，折点为 $(U,y_t)$、$(B,y_i)$，梁轴交点、下切点横坐标为 $C$、$T$。
#pair(
  ($R$, $10.5d+6$, $10.5 times #bend.d+6$, $#bend.R " mm"$),
  ($B$, $U+y_i-y_t$, $#bend.U+#v2(bend.y) - #bend.yt$, $#v2(bend.B) " mm"$),
)
#pair(
  ($C$, $U+h/2-y_t$, $#bend.U+#g.h/2 - #bend.yt$, $#v2(bend.C) " mm"$),
  ($T$, $B+R tan 22.5 degree$, $#v2(bend.B)+#bend.R times tan 22.5 degree$, $#v2(bend.T) " mm"$),
)
按 #jt(39,[式 5.2.13-2])，首排取 $s=#share.s " mm"$，其余取前排的 $B$。
#pair(
  ($V_("sb")$, $max(0,V_* (s)-V_c)$, $max(0,#f(sh.Vprime,5) - #f(sh.share,5))$, $#v2(share.Vs) " kN"$),
  ($A_("sb,req")$, $V_("sb")/(0.75 times 10^(-3) f_("sd") sin 45 degree)$,
    $#f(share.Vs,5)/(0.75 times 10^(-3) times #g.fs times sin 45 degree)$, $#v2(share.req) " mm"^2$),
)
#tab((.67fr,.7fr,.8fr,1fr,1fr,1fr,.83fr,.9fr,1fr),(
 ([弯筋],unit-head($U$,[mm]),unit-head($y_t$,[mm]),unit-head($C$,[mm]),unit-head($B$,[mm]),
  unit-head($T$,[mm]),unit-head($V_("sb")$,[kN]),unit-head([所需面积],[mm²]),unit-head([实配面积],[mm²])),
 ..g.bends.enumerate().map(pair=>{
   let (i,v)=pair
   let w=sh.shares.at(i)
   (v.id,v.U,v1(v.yt),v2(v.C),v2(v.B),v2(v.T),v2(w.Vs),v2(w.req),v2(w.have))
 }),
),sz:9.8pt,pad:5.5pt)
N3、N4 实配面积均满足要求。自 N5 起剪力低于分割线，N5、N6 按构造弯起，无需另设斜筋。

== 腹板与翼板构造钢筋 <detailing>
按 #jt(112,[第 9.3.7 条])，每侧通长腰筋 N9 取 #g.waist.len()Φ#(bar(9).d)，间距 #det.deck.sideMax~mm，两侧共 #v2(g.sideArea)~mm²，在 $(0.001～0.002)b h$ 范围内。支点向跨内 #g.endshort~mm 剪力较大，每侧加设 N10 #g.extra.len()Φ#(bar(10).d)，与 N9 错开 #det.deck.denseMax~mm。腰筋绑在箍肢外侧以避让弯起筋，侧面保护层厚 #f(g.waistCover,0)~mm。

按 #jt(112,[第 9.3.4、9.3.6 条])及#jt(109,[第 9.2.2、9.2.4 条])，翼板上层横筋 N11 取 #spec(11)，其下纵向分布筋 N12 取 #spec(12)，最大间距分别为 #det.cross~mm、#det.spacing~mm。每米 N12 至少 #v2(det.wingArea)~mm²，大于翼根面积的 0.1%（#g.root~mm²）。有效翼宽外每侧 #f(det.width,0)~mm 配 #det.n 根 N12，共 #v2(det.avail)~mm²，大于该区面积的 0.4%（#v2(det.need)~mm²）。

每个支点设 1 根 Φ#(bar(13).d) 横筋 N13，与 N3 等径，长 #(bar(13).length)~mm，与两侧 N3 横直段贴焊，焊位见 S-02。

#pagebreak()
= 沿梁正截面与斜截面抗弯复核 <bending>
== 抵抗弯矩图
按第 #section-link(<resistance>) 节求 $k$ 排水平筋的抗力。以 N4 下切点支座侧为例，计入三排水平筋。
#let t4 = A.f.tests.at(1)
#let b4 = g.bends.at(1)
#let governing = A.f.tests.sorted(key:v=>v.reserve).first()
#pair(
  ($u_k$, $H (1-sqrt(1-M_(u,k)/M_*))$,
    $#g.H times (1-sqrt(1-#v4(t4.Mu)/#v4(P.Md)))$, $#v2(t4.un) " mm"$),
  ($M_* (u)$, $M_* (u (L-u))/H^2$,
    $#v4(P.Md) times (#v3(t4.u) (#g.L - #v3(t4.u)))/#g.H^2$, $#v2(t4.M) " kN·m"$),
)
#tab((.5fr,1fr,1fr,.76fr,1fr,1fr,1fr,1fr),(
 ([$k$],unit-head($A_s$,[mm²]),unit-head($h_0$,[mm]),unit-head($x$,[mm]),
  unit-head($M_(u,k)$,[kN·m]),unit-head($u_k$,[mm]),unit-head([段末 $u$],[mm]),unit-head($M_* (u)$,[kN·m])),
 ..A.f.sec.enumerate().map(pair=>{
   let (i,v)=pair
   let t=A.f.tests.at(i)
   (v.k,v2(v.As),v2(v.h0),v2(v.x),v2(v.Mu),v2(v.full),v2(t.u),v2(t.M))
 }),
),sz:9.8pt,pad:5.5pt)
各段正截面抗弯均满足要求。#governing.name 下切点支座侧仅 #governing.k 排水平筋，余量最小，为 #box[#v2(governing.reserve)~kN·m]。

图~M-01 由 $C_i$ 处的 $M_(u,i-1)$ 斜连至 $B_i$ 处的 $M_(u,i)$，排间水平连接，虚线按 $T_i$ 分段。

#pagebreak(weak:true)
== 弯起位置与锚固
按 #jt(113,[JTG 3362 第 9.3.8～9.3.10 条])，首排上折点位于支座中心，其余各排 $U_i<=B_(i-1)$，逐排搭叠。$C_i$ 应在不需要点 $u_(i-1)$ 的支座侧，切点 $T_i$ 距充分利用点 $u_i$ 至少 $h_(0,i) slash 2$。以 N4 为例。
#pair(
  ($Delta u$, $u_(i-1)-C_i$, $#v3(t4.un) - #v2(b4.C)$, $#v2(t4.out) " mm" > 0$),
  ($s_1$, $u_i-T_i$, $#v3(t4.uf) - #v3(b4.T)$, $#v2(t4.uf - b4.T) " mm" > #v2(t4.half) " mm"$),
)
#tab((.8fr,1fr,1fr,1.1fr,1fr,1fr),(
 ([弯筋],unit-head($Delta u$,[mm]),unit-head($s_1$,[mm]),unit-head($h_(0,i) slash 2$,[mm]),
  unit-head([锚固投影],[mm]),unit-head([所需 $33d$],[mm])),
 ..A.f.tests.slice(0,4).map(t=>(t.name,v2(t.out),v2(if t.uf!=none {t.uf - t.u}),v2(t.half),v2(t.horiz),t.la)),
),sz:9.8pt,pad:5.5pt)
“—”表示抗力大于跨中弯矩，无交点。按 #jt(105,[表 9.1.4])，锚固投影自充分利用点量至自由端，无交点时自跨中量。各排弯起位置均满足要求，锚固投影均大于 $33d$。

起吊时梁端上缘受拉，尾长按 $20d$ 控制。支点距梁端 #g.a~mm。N3 在支点转 90° 伸入同侧翼板，横直段长 #box[$#bend.tail " mm" > #(20*bend.d) " mm"$]，与 N13 双面贴焊，每面 #(5*bend.d)~mm。N4～N6 的上直段与 N7 贴焊，直段长 #box[$#b4.tail " mm" > #(20*b4.d) " mm"$]。

N1、N2 共 4 根通过支点，不少于 2 根及总数的 1/5，锚固投影均大于 $u_2=#v2(end.full) " mm" > 28d_1$。按 #jt(106,[表 9.1.5])，支点外 90° 弯钩内径 187.2~mm、130~mm 均不小于 $5d$，竖直段 #v1(g.yc - g.endtop)~mm 大于 $10d$。同片两竖肢相互侧焊，端头抵 N7 下缘绑扎定位，不计绑丝传力。

梁端钢筋拉力由钢筋与混凝土的黏结和弯弧内侧的局部承压传递，锚固验算不计焊缝的附加抗力。按 #jt(114,[第 9.3.11 条])，弯折处直段每面焊长 $5d$，纵向短缝每面 $2.5d$，中心距 #g.seams.pitch~mm，$d$ 取相邻较大直径。

#let inclined = A.j.intervals.sorted(key:v=>v.gap).first()
按 #jt(40,[第 5.2.14 条])，纵筋与箍筋符合第 9.1.4、9.3.8～9.3.12 条时可免算斜截面抗弯。另按锚固投影分段复核，不计箍筋和 N3 横锚段。首次计入 N3 时，自 P 点（S-02）量得可用斜直长 #box[$#v2(A.j.straight3) " mm" > #(P.la*bend.d) " mm"$]。剪压端在 #v2(inclined.t)~mm 的支座侧时控制，抗弯余量下限为 #v2(A.j.margin)~kN·m。

#pagebreak()
= 斜截面抗剪复核 <shear>
== 斜截面水平投影
#let ex = sh.checks.find(v=>v.name=="h/2")
按 #jt(34,[JTG 3362 第 5.2.8～5.2.10 条])，起点 $s$ 取距支座 $h/2$ 处、变箍处及各排的 $B$、$T$ 点。在剪压端 $t$ 处取弯矩和剪力包络值，按分段配筋更新 $h_0 (t)$。以 $s=#ex.s " mm"$ 为例，先取起点有效高度试算，再按水平投影回代至剪压端坐标稳定。
#pair(
  ($t_0$, $s+h_0 (s)$, $#ex.s+#v3(end.h0)$, $#v2(ex.trace.first().t) " mm"$),
  ($t$, $s+c(t)$, $#ex.s+#v3(ex.C)$, $#v2(ex.t) " mm"$),
)
首次回代得 $t_1=#v2(ex.trace.at(1).t) " mm"$，收敛时剪压端计入 4 排水平筋。求投影 $c$ 时，剪跨比 $m$ 上限取 3。
#pair(
  ($m$, $(10^3 M_* (t))/(V_* (t) h_0 (t))$, $(10^3 times #v3(ex.M))/(#v3(ex.V) times #v3(ex.h0))$, $#v3(ex.m) > 3$),
  ($c$, $0.6 min(m,3) h_0 (t)$, $0.6 times min(#v3(ex.m),3) times #v3(ex.h0)$, $#v2(ex.C) " mm"$),
)
== 抗剪承载力
#let critical = sh.checks.at(sh.uniformIndex)
#let local = sh.checks.at(sh.localIndex)
#let dense = sh.checks.filter(v=>v.svLocal < g.sv2)
纵筋配筋百分率 $p$ 取起点靠支座侧的值，上限 2.5。按最大箍距 #g.sv2~mm 取 $rho_("sv")=#f(sh.lower.last().rho,8)$。不计弯起筋，按 #jt(35,[式 5.2.9-2]) 计算混凝土和箍筋的抗剪承载力。以 $s=#critical.s " mm"$ 的变箍处为例。
#steps($V_("cs")$, $0.45 times 10^(-3) alpha_3 b h_0 (t) sqrt((2+0.6p) sqrt(f_("cu,k")) rho_("sv") f_("sv"))$,
  $0.45 times 10^(-3) times 1.1 times #g.b times #v3(critical.h0) sqrt((2+0.6 times #f(critical.P,5)) sqrt(#str(P.fcu)) times #f(sh.lower.last().rho,8) times #g.fv)$,
  $#v2(critical.vcs) " kN" > #v2(critical.V) " kN"$)
#pagebreak(weak:true)
#cap[斜截面抗剪验算结果（箍距 #g.sv2~mm，不计弯起钢筋）]
#tab((.8fr,.93fr,.89fr,.93fr,.92fr,.93fr,.68fr,.68fr,.86fr,.86fr),(
 ([位置],unit-head($s$,[mm]),unit-head($c$,[mm]),unit-head($t$,[mm]),unit-head($h_0 (t)$,[mm]),
  unit-head($M_* (t)$,[kN·m]),[$m$],[$p$],unit-head($V_* (t)$,[kN]),unit-head($V_("cs")$,[kN])),
 ..sh.checks.map(v=>(if v.name.starts-with("变箍") {"变箍"} else {v.name},v2(v.s),v2(v.C),v2(v.t),v2(v.h0),v2(v.M),v3(v.m),v3(v.P),v2(v.V),v2(v.vcs))),
),sz:9.4pt,pad:5.5pt)
统一按 #g.sv2~mm 箍距时，$s=#critical.s " mm"$ 变箍处控制，剪压端 $t=#v2(critical.t) " mm"$。

改取各投影段 $[s,t]$ 内最大实配箍距，$s=#dense.first().s " mm"$、#dense.last().s~mm 两处取 #dense.first().svLocal~mm，$V_("cs")$ 均增至 #v2(dense.first().vcsLocal)~kN，其余仍取 #g.sv2~mm，改由 $s=#f(local.s,0) " mm"$ 处控制。两种取法的最小抗剪余量分别为
#pair(
  ($Delta V_125$, $V_("cs") - V_* (t)$, $#v2(critical.vcs) - #v2(critical.V)$, $#v2(critical.margin) " kN"$),
  ($Delta V_"loc"$, $V_("cs") - V_* (t)$, $#v2(local.vcsLocal) - #v2(local.V)$, $#v2(local.marginLocal) " kN"$),
)
以上 #sh.checks.len() 处斜截面在两种取法下均满足抗剪要求。

#pagebreak()
= 施工阶段应力验算 <construction>
== 起吊内力
主梁脱模并达到设计强度及弹性模量后，在两支座中心兜底起吊。吊点间距 $L=#v2(g.L/1000) " m"$，每端悬出 $a=#v2(g.a/1000) " m"$，截面面积 $A_c=#v3(P.A/1e6) " m"^2$。按 #jm(26,[JTG D60 第 4.1.10 条及表 4.2.1]) 取 $gamma_c=#g.gs " kN/m"^3$，$mu=#v2(g.dyn)$。
#pair(
  ($q$, $mu gamma_c A_c$, $#v2(g.dyn) times #g.gs times #v3(P.A/1e6)$, $#v4(lift.q) " kN/m"$),
  ($V(0^+)$, $(q L)/2$, $(#v4(lift.q) times #v2(g.L/1000))/2$, $#v2(lift.V) " kN"$),
)
#pair(
  ($M(0)$, $-(q a^2)/2$, $-(#v4(lift.q) times #v2(g.a/1000)^2)/2$, $#v4(lift.mn) " kN·m"$),
  ($M(H)$, $(q L^2)/8+M(0)$, $(#v4(lift.q) times #v2(g.L/1000)^2)/8 - #f(-lift.mn,6)$, $#v2(lift.mp) " kN·m"$),
)
起吊时跨中承受正弯矩，梁底受拉。吊点处承受负弯矩，梁顶受拉。

#pagebreak(weak:true)
== 换算截面与正应力 <transformed>
=== 正弯矩区
按 #jt(78,[JTG 3362 第 7.2.4 条])，正弯矩区取 $w=b'_f$。以跨中为例，按中性轴位于腹板内计算。由开裂换算截面对中性轴的面积矩平衡得 $b x_0^2/2+K x_0-J=0$。
#let F = (P.bf - g.b)*P.hf
#let K = F + pos.n*sa.As
#let J = F*P.hf/2 + pos.n*sa.As*sa.h0
#pair(
  ($n$, $E_s/E_c$, $#g.Es/#f(P.E,0)$, $#v4(pos.n)$),
  ($K$, $(w-b) h'_f+n A_s$, $(#P.bf - #g.b) times #P.hf+#f(pos.n,6) times #v4(sa.As)$, $#v2(K) " mm"^2$),
)
#pair(
  ($J$, $((w-b) (h'_f)^2)/2+n sum A_i y_i$,
    $#f(F*P.hf/2,0)+#g.Es/#f(P.E,0) times #v3(moment(1))$, $#v2(J) " mm"^3$),
  ($x_0$, $(sqrt(K^2+2 b J)-K)/b$,
    $(sqrt(#v2(K)^2+#(2*g.b) times #v2(J)) - #v2(K))/#g.b$, $#v2(pos.x) " mm" > h'_f$),
)
#steps($I_("cr")$, $(w x_0^3-(w-b)(x_0-h'_f)^3)/3+n sum A_i (y_i-x_0)^2$,
  $(#P.bf times #v4(pos.x)^3-(#P.bf - #g.b) times (#v4(pos.x) - #P.hf)^3)/3 + #f(pos.n,6) times #v2(pos.Is/pos.n)$,
  $#v3(pos.Icr/1e9) times 10^9 " mm"^4$)
跨中混凝土上缘压应力与最下排钢筋拉应力分别为
#pair(
  ($sigma_c$, $(10^6 abs(M) x_0)/I_("cr")$, $(10^6 times #v4(pos.M) times #v4(pos.x))/(#f(pos.Icr/1e9,6) times 10^9)$, $#v3(pos.sc) " MPa"$),
  ($sigma_s (y_1)$, $n sigma_c (y_1-x_0)/x_0$,
    $#f(pos.n,6) times #f(pos.sc,6) times (#v1(g.Y.first()) - #v4(pos.x))/#v4(pos.x)$, $#v2(pos.sb) " MPa"$),
)
第 #section-link(<bending>) 章各段末端的弯矩按 $M(u)=M(0)+q u(L-u)/(2 times 10^6)$ 计算，其中 $u$、$L$ 以 mm 计。
#tab((.54fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ([$k$],unit-head($u$,[mm]),unit-head($M$,[kN·m]),unit-head($x_0$,[mm]),
  unit-head($I_("cr")$,[10⁹ mm⁴]),unit-head($sigma_c$,[MPa]),unit-head($sigma_s (y_1)$,[MPa])),
 ..lift.rows.map(v=>(v.k,v2(v.u),v2(v.M),v2(v.x),v3(v.Icr/1e9),v3(v.sc),v2(v.sb))),
),sz:9.8pt,pad:5.5pt)
#let neg=lift.neg

#pagebreak(weak:true)
=== 吊点负弯矩区 <negative>
从梁底向上量，取 $w=b$，受拉筋 N7 为 #spec(7)，$h_0=#neg.h0 " mm"$。同理可得
#let nAs = neg.n*neg.As
#pair(
  ($n A_s$, $n (pi d_7^2)/2$, $#f(neg.n,6) times (pi times #(bar(7).d)^2)/2$, $#v3(nAs) " mm"^2$),
  ($x_0$, $(sqrt((n A_s)^2+2 b n A_s h_0)-n A_s)/b$,
    $(sqrt(#v3(nAs)^2+2 times #g.b times #v3(nAs) times #neg.h0) - #v3(nAs))/#g.b$, $#v2(neg.x) " mm"$),
)
#steps($I_("cr")$, $(b x_0^3)/3+n A_s (h_0-x_0)^2$,
  $(#g.b times #v4(neg.x)^3)/3+#v3(nAs) times (#neg.h0 - #v4(neg.x))^2$, $#v3(neg.Icr/1e9) times 10^9 " mm"^4$)
梁底压应力 #v4(neg.sc)~MPa，N7 拉应力 #v4(neg.sb)~MPa。N12 轴线距梁顶 $a_12=#g.ydeck " mm"$，其拉应力为
#steps($sigma_s (y_12)$, $n (10^6 abs(M(0)) (h-a_12-x_0))/I_("cr")$,
  $#f(neg.n,6) times (10^6 times #f(-lift.mn,7) times (#g.h - #g.ydeck - #v4(neg.x)))/(#f(neg.Icr/1e9,6) times 10^9)$, $#v4(neg.deck) " MPa"$)
起吊正应力由跨中控制。混凝土压应力 #v3(pos.sc)~MPa 小于限值 #v2(lift.concrete)~MPa（$0.8 f_("ck")$），最下排钢筋拉应力 #v2(pos.sb)~MPa 小于限值 #f(lift.steel,0)~MPa（$0.75 f_("sk")$）。吊点处相应应力更小，两处均满足要求。

== 中性轴主拉应力
按 #jt(79,[第 7.2.5、7.2.6 条])，内力臂取各段最小值，剪力取吊点内侧值。
#pair(
  ($z_min$, $min(h_0-x_0/3)$, $#v3(sa.h0) - #v4(pos.x)/3$, $#v2(lift.zmin) " mm"$),
  ($sigma_("tp")$, $(10^3 V(0^+))/(b z_min)$, $(10^3 times #f(lift.V,5))/(#g.b times #v3(lift.zmin))$, $#v4(lift.tau) " MPa" < f_("tk")$),
)
主拉应力小于 $f_("tk")$（#v2(P.ftk)~MPa），但大于 $0.25 f_("tk")$（#v2(lift.threshold)~MPa），按最大箍距验算。
#steps($tau_v$, $(A_("sv") times 0.75 f_("sk"))/(b s_(v,max))$, $(#v3(g.av) times 0.75 times 300)/(#g.b times #g.sv2)$, $#v4(lift.tie) " MPa" > sigma_("tp")$)
现有双肢 φ8 箍筋可承担全部主拉应力，无需为起吊另加箍筋。

#pagebreak()
= 正常使用极限状态验算 <service>
== 最大裂缝宽度 <crack>
按 #jt(69,[JTG 3362 第 6.4.2～6.4.5 条])，带肋钢筋、非板式受弯构件取 $C_1$、$C_3$ 均为 1。以跨中为例，按 N1 公称直径取保护层厚度 $c$，焊接骨架按换算直径 $d$ 计算。
#pair(
  ($C_2$, $1+0.5 M_l/M_s$, $1+0.5 times #v2(P.Ml)/#v2(P.Ms)$, $#v4(P.C2)$),
  ($c$, $a_1-d_1/2$, $#g.a1 - #g.D.first()/2$, $#v1(wa.c) " mm"$),
)
#steps($d$, $1.3 (sum n_i d_i^2)/(sum n_i d_i)$,
  $1.3 times (8 times 32^2+2 times 25^2+2 times 22^2)/(8 times 32+2 times 25+2 times 22)$,
  $#v3(1.3*wa.de) " mm"$)
#pair(
  ($A_("te")$, $2a_s b$, $2 times #f(sa.ac,6) times #g.b$, $#v2(wa.ate) " mm"^2$),
  ($rho_("te")$, $min(A_s/A_("te"),0.10)$, $min(#v4(sa.As)/#v2(wa.ate),0.10)$, $#v2(wa.rho0)$),
)
#pair(
  ($sigma_("ss")$, $(10^6 M_s)/(0.87 A_s h_0)$, $(10^6 times #v2(P.Ms))/(0.87 times #v3(sa.As) times #v3(sa.h0))$, $#v3(wa.ss) " MPa"$),
  ($W_("cr")$, $C_1 C_2 C_3 sigma_("ss")/E_s (c+d)/(0.36+1.7 rho_("te"))$,
    $1 times #v4(P.C2) times 1 times #v3(wa.ss)/#g.Es times (#v1(wa.c)+#v3(1.3*wa.de))/(0.36+1.7 times #v2(wa.rho0))$,
    $#v4(wa.w) " mm" < 0.20 " mm"$),
)
按第 #section-link(<bending>) 章分段验算，前四段末端裂缝宽度依次为 #A.f.widths.slice(0,4).map(t=>[#v4(t.w)~mm]).join([、])。跨中最大，改配后各段均满足 #dur(41,[JTG/T 3310 表 6.3.1]) 的Ⅱ-C 限值。

#pagebreak(weak:true)
== 挠度与预拱度 <camber>
按 #jt(72,[第 6.5.1、6.5.2 条]) 取全宽 $w=#g.bi " mm"$，由开裂前后的截面刚度求频遇组合下的长期挠度。
=== 等效刚度 <stiffness>
==== 换算截面特性
按第 #section-link(<transformed>) 节计算得 $x_0=#v2(r.x) " mm"$，$I_("cr")=#v3(r.Icr/1e9) times 10^9 " mm"^4$。未开裂截面特性如下。
#pair(
  ($A_0$, $A_c+(n-1) A_s$, $#f(P.A,0)+#f(r.n - 1,6) times #v3(sa.As)$, $#v1(r.A0) " mm"^2$),
  ($y_0$, $(b h^2+(w-b)(h'_f)^2+2(n-1) sum A_i y_i)/(2 A_0)$,
    $(#f(g.b*g.h*g.h+(g.bi - g.b)*P.hf*P.hf,0)+2 times #f(r.n - 1,6) times #v2(moment(1)))/(2 times #v2(r.A0))$, $#v2(r.y0) " mm"$),
)
#steps($I_0$, $(b h^3+(w-b)(h'_f)^3)/3+(n-1) sum A_i y_i^2-A_0 y_0^2$,
  $(#g.b times #g.h^3+#(g.bi - g.b) times #P.hf^3)/3+#f(r.n - 1,6) times #v2(moment(2)) - #v2(r.A0) times #f(r.y0,5)^2$,
  $#v3(r.I0/1e9) times 10^9 " mm"^4$)
==== 开裂弯矩与刚度
#pair(
  ($S_0$, $(b y_0^2)/2+(w-b) h'_f (y_0-h'_f/2)$,
    $#(g.b/2) times #f(r.y0,5)^2+#((g.bi - g.b)*P.hf) times (#f(r.y0,5) - #(P.hf/2))$, $#v3(r.S0/1e6) times 10^6 " mm"^3$),
  ($M_("cr")$, $2 f_("tk") S_0 times 10^(-6)$,
    $2 times #v2(P.ftk) times #f(r.S0,0) times 10^(-6)$, $#v2(r.Mcr) " kN·m" < M_s$),
)
跨中频遇弯矩超过开裂弯矩，挠度计算应计入开裂引起的刚度降低。
#pair(
  ($B_0$, $0.95 E_c I_0$, $0.95 times #f(P.E,0) times #f(r.I0/1e9,6) times 10^9$, $#v4(r.B0/1e15) times 10^15 " N·mm"^2$),
  ($B_("cr")$, $E_c I_("cr")$, $#f(P.E,0) times #f(r.Icr/1e9,6) times 10^9$, $#v4(r.Bcr/1e15) times 10^15 " N·mm"^2$),
)
#pair(
  ($r$, $(M_("cr")/M_s)^2$, $(#v4(r.Mcr)/#v2(P.Ms))^2$, $#v4(r.r)$),
  ($B$, $(r/B_0+(1-r)/B_("cr"))^(-1)$,
    $(#f(r.r,7)/(#f(r.B0/1e15,7) times 10^15)+(1-#f(r.r,7))/(#f(r.Bcr/1e15,7) times 10^15))^(-1)$,
    $#f(r.B/1e15,5) times 10^15 " N·mm"^2$),
)

#pagebreak(weak:true)
=== 挠度验算
按 #jt(73,[第 6.5.3～6.5.5 条])，C35 取 $eta=#v2(P.eta)$，结构重力弯矩按恒载弯矩 $G$ 计。
#pair(
  ($f_s$, $eta (5 times 10^6 M_s L^2)/(48 B)$,
    $#v2(P.eta) times (5 times 10^6 times #v2(P.Ms) times #g.L^2)/(48 times #f(r.B/1e15,7) times 10^15)$, $#v3(r.wl) " mm"$),
  ($f_G$, $f_s G/M_s$, $#f(r.wl,5) times #v2(g.G)/#v2(P.Ms)$, $#v3(r.wg) " mm"$),
)
#pair(
  ($f_Q$, $f_s-f_G$, $#v3(r.wl) - #v3(r.wg)$, $#v2(r.wq) " mm"$),
  ($f_lim$, $L/600$, $#g.L/600$, $#v2(r.limit) " mm" > f_Q$),
)
扣除结构重力引起的挠度后，可变作用长期挠度小于跨径的 1/600，满足要求。

=== 预拱度设置
#pair(
  ($f_0$, $L/1600$, $#g.L/1600$, $#v2(r.threshold) " mm" < f_s$),
  ($v_0$, $f_G+f_Q/2$, $#v3(r.wg)+#v3(r.wq)/2$, $#v2(r.cam) " mm"$),
)
总挠度超过跨径的 1/1600，须设预拱度。跨中向上预拱 #v1(r.adopt)~mm，按抛物线求四分点预拱度。
#steps($v(u)$, $v(H) (u (L-u))/H^2$, $#v1(r.adopt) times (#(g.L/4) times (#g.L - #(g.L/4)))/#g.H^2$, $#v1(r.quarter) " mm"$)
两支点预拱度为零，两侧四分点均向上预拱 #v1(r.quarter)~mm，关于跨中对称放样。

#pagebreak()
= 单片主梁材料用量 <quantity>
== 钢筋展开长度
按 S-01、S-02 沿轴线计长。N1、N2 端弯 90°，半径分别为 #v1(g.r1)~mm、#v1(g.r2)~mm。圆心在支点外 $e=#v1(-g.xc) " mm"$，距顶 $y_c=#g.yc " mm"$，端头距顶 $y_e=#g.endtop " mm"$。N7 距顶 $y_7=#g.top " mm"$，N8 钩尾直长 $l_h=#g.hook " mm"$。以 N1、N8 为例。
#pair(
  ($l_1$, $L+2e+pi R_1+2(y_c-y_e)$,
    $#g.L+2 times #v1(-g.xc)+#v1(g.r1) pi+2 times #v1(g.yc - g.endtop)$, $#v1(steel.rows.first().length) " mm"$),
  ($l_8$, $2(y_1-y_7)+2z+2.5 pi R_v+2 l_h$,
    $2 times #v1(g.Y.first() - g.top)+#v1(2*g.z)+2.5 pi times #v2(g.R)+2 times #g.hook$, $#v1(steel.rows.at(7).length) " mm"$),
)
N3～N6 下、上弧切线长为 $a=R tan 22.5 degree$、$a_t=R tan(theta slash 2)$。上弧转角 $theta$ 和尾长 $l_t$ 分别取 #box[$(pi slash 2 " rad",#bend.tail " mm")$]（N3）、#box[$(pi slash 4 " rad",#b4.tail " mm")$]（N4～N6）。以 N3 为例。
#steps($l_i$, $L-2T+2[sqrt(2)(y_i-y_t)-a-a_t+R(pi/4+theta)+l_t]$,
  $#g.L - 2 times #v4(bend.T)+2[sqrt(2) times #v2(bend.y - bend.yt) - #v4(bend.cut) - #bend.topCut+#bend.R times (3 pi)/4+#bend.tail]$,
  $#v2(bend.length) " mm"$)
== 钢筋质量与混凝土体积
按钢种和直径 $d$（mm）汇总长度 $L_d$（m），取 $rho_s=#g.density " kg/m"^3$，以 φ8 箍筋为例计算理论质量。
#let hoops = steel.sizes.last()
#pair(
  ($m_d$, $(rho_s pi d^2 L_d)/(4 times 10^6)$,
    $(#g.density times pi times #hoops.d^2 times #v3(hoops.lm))/(4 times 10^6)$, $#v2(hoops.kg) " kg"$),
  ($V$, $A_c L_0 times 10^(-9)$, $#f(P.A,0) times #g.L0 times 10^(-9)$, $#f(P.vol,5) " m"^3$),
)
#tab((25mm,..(1fr,)*8),(
 ([规格 (mm)],..steel.sizes.map(t=>(if t.mat=="HPB300" {"φ"} else {"Φ"})+str(t.d))),
 ([$L_d$ (m)],..steel.sizes.map(t=>v3(t.lm))),
 ([$m_d$ (kg)],..steel.sizes.map(t=>v2(t.kg))),
),sz:9.8pt,pad:5.5pt)
每片梁用 HRB400 钢筋 #v2(steel.by.HRB400)~kg、HPB300 箍筋 #v2(steel.by.HPB300)~kg，按未舍入值合计 #v2(steel.total)~kg。#P.grade 混凝土按毛体积计，共 #f(P.vol,5)~m³。

#pagebreak(weak:true)
#heading(numbering:none)[设计总结] <summary>
跨中配筋由裂缝宽度控制，采用 8Φ32、2Φ25、2Φ22。全梁设 #g.ties.len() 道双肢 φ8 箍筋。

各段正截面抗弯满足要求。#governing.name 下切点支座侧抗弯余量最小，为 #box[#v2(governing.reserve)~kN·m]。斜截面抗弯分段复核通过。统一按 #g.sv2~mm 箍距，最小抗剪余量为 #v2(critical.margin)~kN（距支座 #critical.s~mm）。按各投影段最大实配箍距，最小余量为 #v2(local.marginLocal)~kN（距支座 #f(local.s,0)~mm）。

起吊正应力和主拉应力均满足要求。最大裂缝宽度 #v4(wa.w)~mm、可变作用长期挠度 #v2(r.wq)~mm 均小于相应限值。跨中向上预拱 #v1(r.adopt)~mm。

#heading(numbering:none)[参考文献] <refs>
#block[
#set enum(spacing:14pt)
+ #link(code1)[公路钢筋混凝土及预应力混凝土桥涵设计规范（JTG 3362—2018）.]
+ #link(code2)[公路桥涵设计通用规范（JTG D60—2015）.]
+ #link(code3)[公路工程技术标准（JTG B01—2014）.]
+ #link(code4)[公路工程混凝土结构耐久性设计规范（JTG/T 3310—2019）.]
+ #link(plain-steel)[钢筋混凝土用钢　第 1 部分　热轧光圆钢筋（GB 1499.1—2024）.]
+ #link(ribbed-steel)[钢筋混凝土用钢　第 2 部分　热轧带肋钢筋（GB 1499.2—2024）.]
+ 叶见曙. 结构设计原理. 北京，人民交通出版社，2021.
]
