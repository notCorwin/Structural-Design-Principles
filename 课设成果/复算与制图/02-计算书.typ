#import "版式.typ": *
#import "参数.typ": *
#set document(title:info.title+" | 设计计算书",author:info.name,description:info.school+" "+info.course+"，第 "+str(info.group)+" 组")
#show: layout
#align(center)[
 #v(10mm)
 #text(font:("Kaiti SC","Songti SC"),size:28pt,weight:"bold",tracking:4pt)[#info.school]
 #v(7mm)
 #sans(info.department,sz:14pt,color:gray)
 #v(26mm)
 #text(size:28pt,tracking:6pt,weight:"bold")[课程设计计算书]
 #v(9mm)
 #line(length:87%,stroke:.95pt+accent)
 #v(6mm)
 #sans(info.title,sz:18pt,b:true,color:accent)
 #v(4mm)
 #sans(info.course+"　　标准跨径 "+str(geo.standard)+" m　　参数序号 "+str(info.group),sz:10.6pt,color:gray)
 #v(23mm)
 #block(width:122mm)[
   #row("学生姓名",info.name)
   #v(4mm)
   #row("学　　号",info.student)
   #v(4mm)
   #row("专　　业",info.major)
   #v(4mm)
   #row("班　　级",info.className+" 班")
   #v(4mm)
   #row("指导教师",info.teacher)
 ]
 #v(1fr)
 #let date=info.date.split(".")
 #let year=date.first().clusters().map(c=>"〇一二三四五六七八九".clusters().at(int(c))).join()
 #text(size:13pt)[#(year)年#numbering("一",int(date.last()))月]
 #v(4mm)
 #sans("仅供课程设计",sz:9.8pt,color:gray)
 #v(6mm)
]
#pagebreak()
#head("目录")
#entry("课程设计任务书","Ⅰ—Ⅳ",<task>,primary:true)
#entry("课程设计指导书","Ⅴ—Ⅵ",<guide>,primary:true)
#v(3mm)
#context {
 let topics=query(heading.where(level:1)).filter(it=>it.location().page()>=9)
 for topic in topics {
   let first=topic.body.text.split("　").first()
   if first in ("2.1","3.1","4.1","6.1") { v(1.5mm) }
   let page=topic.location().page() - 8
   entry(topic.body,str(page),topic.location(),primary:not first.contains(".") or first.ends-with(".1"))
   v(2.25mm)
 }
}
#v(1fr)
#mini[手写成册后按实际页码填写目录。计算草图用铅笔绘制，弯矩图另绘于 4 开米格纸。]
#include "前置资料.typ"

#let f(x,n)=value(x,nd:n)
#let fmt(x,n:2)=f(x,n)
#set text(size:11.8pt)
#show math.equation: set text(size:12.05pt)
#let V=data.at("斜截面")
#let B=data.at("弯筋")
#let main=B.filter(r=>r.layer>0)
#let W=data.at("裂缝")
#let bars=data.at("钢筋")
#let trial=data.at("初选")
#let n3=main.first()
#let n6=main.last()
#let n7=B.find(r=>r.id=="N7")
#let gap=ctrl.gap
#let through=steel-spec(scheme.columns*support.k)
#let full=steel-spec(pick.chosen.bars)
#let side=data.at("腹板侧筋")
#let lifts=data.at("起吊正弯矩")
#let liftmid=lifts.last()
#let inc=V.find(r=>r.label=="h/2")
#let change=V.find(r=>r.label=="变箍")
#let crack=W.last()
#let amount=data.at("数量")
#let test=pick.comparison
#set par(leading:8.4pt,spacing:8pt)
#show math.equation.where(block:true): set block(above:8pt,below:8pt)

#pagebreak()
#head("1　设计资料与作用效应组合")

第 #info.group 组，#geo.standard m 简支 T 形内梁，工厂预制，焊接骨架。#info.grade，$gamma_0=#f(load.g0,1)$，#(info.env)类环境，#info.life 年。预制长 #f(geo.L0/1000,2) m，计算跨径 #f(geo.L/1000,2) m，支座外伸 $(#(geo.L0)-#(geo.L))/2=#f(geo.a,0)$ mm。
#art("01-geometry","图 1　主梁截面及左半跨坐标（mm）",w:76%)
#tab((30mm,1fr,1fr,1fr),(
 ("材料","标准值 / MPa","设计值 / MPa","弹性模量 / MPa"),
 (info.concrete+" 混凝土",[$f_(c k)=#f(mat.fck,1)$，$f_(t k)=#f(mat.ftk,2)$],[$f_(c d)=#f(mat.fcd,1)$，$f_(t d)=#f(mat.ftd,2)$],[$#f(mat.Ec/1e4,2) times 10^4$]),
 (info.main,[$f_(s k)=#f(mat.fsk,0)$],[$f_(s d)=#f(mat.fs,0)$],[$#f(mat.Es/1e5,2) times 10^5$]),
 (info.tie,[$f_(s k)=#f(mat.fvk,0)$],[$f_(s v)=#f(mat.fv,0)$],[$#f(mat.Ev/1e5,2) times 10^5$])
),pad:6.3pt,sz:9.3pt)

#sub("1.1　跨中弯矩与剪力")

#tab((1.75fr,1.05fr,1.35fr,1.35fr,1.05fr),(
  ("作用","永久作用","汽车计冲击","汽车不计冲击","人群"),
  ("跨中弯矩 / (kN·m)",fmt(load.G),fmt(load.Qi),fmt(load.Q),fmt(load.Qp))
),pad:7pt)
支点、跨中剪力设计值分别为 #f(load.V0,2)、#f(load.Vc,2) kN。

#sub("1.2　基本组合、频遇组合与准永久组合")

按 JTG D60—2015 第 4.1.5、4.1.6 条，基本组合计冲击，后两项不计冲击。
$ M_d &= gamma_0 (#f(load.gammaG,1) M_(G k) + #f(load.gammaQ,1) M_(Q 1 k)^"+" + #f(load.psi,2) times #f(load.gammaQ,1) M_(Q 2 k)) \
    &= #f(load.g0,1) times (#f(load.gammaG,1) times #f(load.G,2) + #f(load.gammaQ,1) times #f(load.Qi,2) + #f(load.people_factor,2) times #f(load.Qp,2)) \
    &= #f(load.dead,3) + #f(load.vehicle,3) + #f(load.people,4) = #f(load.Md,4) " kN·m"。 $
$ M_s &=#f(load.G,2)+#f(load.frequent,1) times #f(load.Q,2)+#f(load.quasi,1) times #f(load.Qp,2) = #f(load.Ms,2) " kN·m"。 \
  M_l &=#f(load.G,2)+#f(load.quasi,1) times #f(load.Q,2)+#f(load.quasi,1) times #f(load.Qp,2) = #f(load.Ml,2) " kN·m"。 $

#sub("1.3　半跨内力包络")

自支座向跨中量 $u$（mm），弯矩按抛物线、剪力按直线变化。
$ M(u)=#f(load.Md,4) lambda(u), quad V(u)=#f(load.V0,2)-#f(load.delta_v,2) u/#f(geo.H,0)。 $
$ lambda(u)=1-(1-u/#f(geo.H,0))^2, quad 0<=u<=#f(geo.H,0)。 $

#pagebreak()
#head("2.1　正截面设计与纵筋布置")

#sub("1　有效翼缘宽度")

按 JTG 3362—2018 第 4.3.3 条，$b_h=0$，$h'_f=(#f(geo.edge,0)+#f(geo.root,0))/2=#f(geo.hef,0)$ mm。
$ b'_f &= min(L/3, b_i, b + 2b_h + #coef.flange_factor h'_f) \
      &= min(#f(geo.L/3,2),#f(geo.bi,0),#f(geo.b,0)+#coef.flange_factor times #f(geo.hef,0))=#f(geo.bf,0) " mm"。 $

#sub("2　截面类型及所需钢筋面积")

暂按工厂预制取最外层保护层 #f(load.cover_min,0) mm，初估
$ a_s^((0)) = #f(load.cover_min,0)+#f(bar.dt,0)+#f(coef.trial_ratio,2) times #f(geo.h,0)=#f(trial.ac,0) " mm", quad h_0^((0))=#f(geo.h,0)-#f(trial.ac,0)=#f(trial.h0,0) " mm"。 $
$ M_f=#f(mat.fcd,1) times #f(geo.bf,0) times #f(geo.hef,0) times (#f(trial.h0,0)-#f(geo.hef/2,0)) times 10^(-6)=#f(trial.limit,2) " kN·m"。 $
$M_d=#f(load.Md,2)$ kN·m $#cmp(load.Md,trial.limit) M_f$，#if checks.first_type.ok [属第一类 T 形截面。]
$ M_d = f_(c d) b'_f x (h_0 - x/2), quad f_(s d) A_s = f_(c d) b'_f x。 $
$ x = #f(trial.h0,0)-sqrt(#f(trial.h0,0)^2 - (2 times #f(load.Md,4) times 10^6)/(#f(mat.fcd,1) times #f(geo.bf,0)))=#f(trial.x,3) " mm"。 $
$ A_(s,"需") = (#f(mat.fcd,1) times #f(geo.bf,0) times #f(trial.x,4))/#f(mat.fs,0) = #f(trial.As,2) " mm²"。 $

#sub("3　实配 "+full+"，"+stack)

#art("02-section","图 2　跨中下部钢筋布置（mm）",w:85%)
$ A_s=#f(pick.chosen.bars,0) times (pi times #f(bar.d,0)^2)/4=#f(middle.As,2) " mm²"。 $
$ a_s=(#(bar.rise.map(x=>if x==int(x) {str(int(x))}else{f(x,1)}).join("+")))/#middle.k=#f(middle.ac,0) " mm"。 $
$ h_0=#f(geo.h,0)-#f(middle.ac,0)=#f(middle.h0,0) " mm"。 $

#pagebreak()
#head("2.2　正截面复核与构造钢筋")

#sub("1　保护层与净距")

主筋外径取 #f(bar.do,1) mm。底部 $#f(bar.a1,0)-#f(bar.do,1)/2-#f(bar.dt,0)=#f(detail.bottom,1)$ mm，侧面 $#f(geo.b/2,0)-#f(bar.side_z,0)-#f(bar.dw/2,0)=#f(detail.side,0)$ mm，均不小于 #f(load.cover_min,0) mm。
$ s_n=#f(2*bar.z,0)-#f(bar.do,1)=#f(detail.net,1) " mm" #cmp(detail.net,detail.net_min) max(#f(coef.clear_min,0),#f(coef.clear_factor,2) times #f(bar.d,0))=#f(detail.net_min,0) " mm"。 $

#sub("2　跨中抗弯承载力")

$ f_(s d) A_s=#f(ctrl.force,2) " kN" #cmp(ctrl.force,ctrl.flange_force) f_(c d) b'_f h'_f=#f(ctrl.flange_force,2) " kN"。 $
$ x = (#f(mat.fs,0) times #f(middle.As,3))/(#f(mat.fcd,1) times #f(geo.bf,0))=#f(middle.x,2) " mm" #cmp(middle.x,geo.hef) #f(geo.hef,0) " mm"。 $
$ xi = x/h_0 = #f(middle.xi,4) #cmp(middle.xi,mat.xi_b) xi_b = #f(mat.xi_b,2)。 $
$ M_u = #f(mat.fs,0) times #f(middle.As,3) times (#f(middle.h0,0)-#f(middle.x,3)/2) times 10^(-6)=#f(middle.Mu,2) " kN·m"。 $
#note[$M_u=#f(middle.Mu,2) #cmp(middle.Mu,load.Md) M_d=#f(load.Md,2)$ kN·m，跨中抗弯#pass-text(checks.flex)要求。]

#sub("3　最小配筋率")

$ rho_min = max(#coef.min_factor f_(t d)/f_(s d),#f(coef.min_pct,2))% = max(#coef.min_factor times #f(mat.ftd,2)/#f(mat.fs,0),#f(coef.min_pct,2))% = #f(bar.rho_min,4)%。 $
$ rho_("跨中") = #f(middle.As,2)/(#f(geo.b,0) times #f(middle.h0,0)) times 100% = #f(middle.p,4)%。 $
支座保留 #through，$h_0=#f(geo.h,0)-(#f(bar.a1,0)+#f(bar.rise.at(1),1))/2=#f(support.h0,1)$ mm。
$ rho_("支点")=#f(support.As,2)/(#f(geo.b,0) times #f(support.h0,1)) times 100%=#f(support.p,4)% #cmp(support.p,bar.rho_min) rho_min。 $

#sub("4　腹板与翼板构造")

$ A_("侧") = (#f(coef.side_min,3) tilde.op #f(coef.side_max,3)) b h = #f(detail.side_min,0) tilde.op #f(detail.side_max,0) " mm²"。 $
腹板每侧 #side.N11.len()φ#int(bar.dw)，合计 #fmt(detail.waist) mm²。支点每侧另加 #side.N14.len()φ#int(bar.dw)，合计 #fmt(detail.waist_end) mm²。架立筋 #steel-spec(2,d:bar.d9)，翼板横筋 Φ#int(bar.d12)＠#bar.wing_pitch，纵筋每侧 #steel-spec(bar.wing_z.len(),d:bar.d13)。

翼板每侧超宽 $(#f(geo.bi,0)-#f(geo.bf,0))/2=#f(detail.overwidth,0)$ mm，内缘厚 #f(detail.inner,2) mm。
$ A_("需") = #f(coef.wing_min,3) times #f(detail.overwidth,0) times (#f(geo.edge,0)+#f(detail.inner,2))/2=#f(detail.required,2) " mm²"。 $
$ A_("实") =#detail.outer_count times pi times #f(bar.d13,0)^2/4=#f(detail.extra,2) " mm²" #cmp(detail.extra,detail.required) #f(detail.required,2) " mm²"。 $
#mini[翼板仅按构造配筋。题设未给局部轮载及接缝条件。]

#pagebreak()
#head("3.1　剪力分配与箍筋设计")

#sub("1　截面尺寸及配箍区段")

按 JTG 3362—2018 第 5.2.11～5.2.13 条，取最小有效高度 #f(middle.h0,0) mm。
$ V_max = #f(coef.shear_size,2) times 10^(-3) sqrt(#f(mat.fcu,0)) times #f(geo.b,0) times #f(middle.h0,0) = #f(shear.Vmax,2) " kN" #cmp(shear.Vmax,load.V0) #f(load.V0,2) " kN"。 $
$ V_("限") = #f(coef.shear_limit,2) times 10^(-3) times #f(mat.ftd,2) times #f(geo.b,0) times #f(middle.h0,0) = #f(shear.Vlim,3) " kN"。 $
令 $V(u_c)=V_("限")$，得
$ u_c=#f(geo.H,0) times (#f(load.V0,2)-#f(shear.Vlim,3))/(#f(load.V0,2)-#f(load.Vc,2))=#f(shear.ucon,2) " mm"。 $
距跨中 $#f(geo.H,0)-#f(shear.ucon,2)=#f(geo.H - shear.ucon,2)$ mm 内可按构造配箍。

#sub("2　距支点 h/2 处的剪力分配")

梁端外伸仅 #f(geo.a,0) mm，首排斜筋锚固空间有限。加密箍筋，混凝土与箍筋合担 #f(shear.xi*100,0)%。
$ V' = #f(load.V0,2) - #f(load.delta_v,2) times #f(geo.h/2,0)/#f(geo.H,0) = #f(shear.Vprime,3) " kN"。 $
$ V'_(c s) = #f(shear.xi,2) V' = #f(shear.Vcs0,2) " kN", quad V'_(s b) = #f(1 - shear.xi,2) V' = #f(shear.Vsb0,2) " kN"。 $
#art("03-shear","图 3　剪力包络与分配（阴影为斜筋分担部分）",w:80%)

#sub("3　双肢 φ"+str(int(bar.dt))+" 箍筋")

$A_(s v)=2 times pi times #f(bar.dt,0)^2/4=#f(bar.Asv,2)$ mm²，$P=100 A_s/(b h_0)=#f(support.pc,4)$，$xi=#f(shear.xi,2)$。
$ s_v &= (#f(coef.sv_factor,1) times 10^(-6) alpha_1^2 alpha_3^2 (2+#f(coef.shear_slope,1) P) sqrt(f_(c u,k)) A_(s v) f_(s v) b h_0^2)/(xi gamma_0 V')^2 \
 &= (#f(coef.sv_factor,1) times 10^(-6) times #f(shear.alpha,1)^2 (2+#f(coef.shear_slope,1) times #f(support.pc,5)) sqrt(#f(mat.fcu,0)) times #f(bar.Asv,3) times #f(mat.fv,0) times #f(geo.b,0) times #f(support.h0,1)^2)/(#f(shear.xi,2) times #f(shear.Vprime,3))^2 \
 &= #f(shear.svmax,2) " mm"。 $
梁端至支座内侧 #f(shear.uchange,0) mm 取 #f(shear.sv1,0) mm，其余取 #f(shear.sv2,0) mm。
$ rho_(s v,"疏")=#f(bar.Asv,2)/(#f(geo.b,0) times #f(shear.sv2,0))=#f(shear.rho*100,4)% #cmp(shear.rho,coef.sv_min) #f(coef.sv_min*100,2)%。 $
首箍距端面 #f(bar.first,0) mm。$#f(bar.first,0)+#f(shear.n1,0) times #f(shear.sv1,0)+#f(shear.n2,0) times #f(shear.sv2,0)=#f(geo.L0/2,0)$ mm，全梁 $2(#f(shear.n1,0)+#f(shear.n2,0))+1=#f(data.at("箍筋站位").len(),0)$ 道。

#pagebreak()
#head("3.2　弯起钢筋与专设斜筋")

#sub("1　各排面积")

首排取 $u=#f(geo.h/2,0)$ mm，后排取前排下折点。$V_(s b,i)=max(0,V(u)-#f(shear.Vcs0,4))$ kN。
$ A_(s b,i)=V_(s b,i)/(#f(coef.shear_bar,2) times 10^(-3) times #f(mat.fs,0) sin 45 degree)。 $
#tab((.85fr,1.25fr,1.1fr,1.25fr,1fr,1.33fr),(
 ("钢筋","读数 u / mm","剪力 / kN","所需 / mm²","配置","实配 / mm²"),
 ..data.at("剪力分配").map(r=>(r.id,fmt(r.read,n:1),fmt(r.V,n:3),fmt(r.need),steel-spec(2,d:B.find(v=>v.id==r.id).diameter),fmt(r.have)))
),al:(center,right,right,right,center,right),pad:4.45pt)

#sub("2　弯起位置")

#art("04-bend","图 4　上折点 U、梁轴交点 C、下折点 B 与下切点 T",w:76%)
$ Delta h=y_b-y_t, quad U=B-Delta h, quad C=U+(#f(geo.h/2,0)-y_t)。 $
以 N3 为例，距底 $#f(bar.a1,0)+2 times #f(bar.do,1)=#f(bar.rise.at(2),1)$ mm，上直段距顶 $#f(bar.top,1)+#f(bar.od9/2,1)+#f(bar.do/2,1)=#f(n3.ytop,1)$ mm。
$ Delta h=#f(geo.h,0)-#f(bar.rise.at(2),1)-#f(n3.ytop,1)=#f(n3.D,1) " mm"。 $
$ U=#f(n3.low,0)-#f(n3.D,1)=#f(n3.up,1) " mm", quad C=#f(n3.up,1)+#f(geo.h/2,0)-#f(n3.ytop,1)=#f(n3.cross,1) " mm"。 $
#cap("左半跨定位与相邻斜段搭叠量（mm）")
#tab((.85fr,1fr,1fr,1.14fr,1.1fr,1.1fr,1.1fr,1fr),(
  ("编号",[$y_t$],[$y_b$],[$Delta h$],[$U$],[$C$],[$B$],"搭叠量"),
  ..B.enumerate().map(k=>{let i=k.at(0);let r=k.at(1);
   (r.id,fmt(r.ytop,n:1),fmt(r.y,n:1),fmt(r.D,n:1),fmt(r.up,n:1),fmt(r.cross,n:1),fmt(r.low,n:1),
   if i==0 {"—"}else{fmt(data.at("剪力分配").at(i).overlap,n:1)})})
),pad:5.35pt,al:(center,right,right,right,right,right,right,right))
#note[搭叠量为前排 $B$ 减本排 $U$。#if gap>0 [N5、N6 间空段为 $#f(n6.up,1)-#f(main.at(-2).low,0)=#f(gap,1)$ mm，增设 N8 后]各排最小搭叠量为 #f(checks.overlap.value,1) mm。]

#pagebreak()
#head("3.3　弯矩包络与抵抗弯矩")

#sub("1　分段抗弯承载力")

设水平主筋共 $k$ 层，每层 #steel-spec(scheme.columns)。令 $M(u_k)=M_(u k)$，求理论交点。
$ A_(s k)=k times #f(bar.As2,3), quad h_(0k)=#f(geo.h,0)-[#f(bar.a1,0)+#f(bar.do/2,1) (k-1)]。 $
$ x_k=(#f(mat.fs,0) A_(s k))/(#f(mat.fcd,1) times #f(geo.bf,0)), quad M_(u k)=#f(mat.fs,0) A_(s k) (h_(0k)-x_k/2) times 10^(-6)。 $
$ u_k = #f(geo.H,0) (1-sqrt(1-M_(u k)/#f(load.Md,4)))。 $
#tab((.95fr,1.18fr,1.03fr,.85fr,1.2fr,1.2fr,1.12fr),(
 ("主筋", "面积 / mm²", "有效高 / mm", "x / mm","承载力 / kN·m","增量 / kN·m","交点 / mm"),
 ..flex.values().enumerate().map(p=>{let r=p.at(1);let j=p.at(0);
   (steel-spec(scheme.columns*r.k),fmt(r.As),fmt(r.h0,n:1),fmt(r.x),fmt(r.Mu),
   if j==0 {"—"}else{fmt(r.increment)},if r.inter==none {"无交点"}else{fmt(r.inter)})})
),sz:9.1pt,pad:6pt,al:(center,right,right,right,right,right,right))

#sub("2　弯起钢筋与抗力对应关系")

各排从梁轴交点 $C$ 处的前一级抗力连至下折点 $B$ 处的本级抗力。N7、N8 仅作斜筋。
#include "半跨简图.typ"
#cap("图 5　左半跨弯起布置、弯矩包络及抵抗弯矩（详见 M-01）")
#note[跨中抗力 #f(middle.Mu,2) kN·m，包络峰值 #f(load.Md,2) kN·m。#full 对应的水平线#if middle.inter==none [无交点。]else [交点位于 #fmt(middle.inter) mm。]]

#pagebreak()
#head("3.4　弯起位置与斜截面抗弯")

#sub("1　充分利用点和不需要点")

按第 9.3.10 条，弯起点距充分利用点至少 $h_0/2$，梁轴交点在不需要点靠支座侧。
$ s_1=u_k-B_k >= h_(0k)/2, quad u_(k-1)-C_k >= 0。 $
#let bc=data.at("弯点检查")
#cap("各排纵筋弯起位置（mm）")
#tab((.73fr,1.16fr,1.13fr,.92fr,1.1fr,1.08fr,1.12fr),(
 ("编号","不需要点","充分利用点","下折点 B",[$s_1$],[$h_0/2$],"轴交点外移"),
 ..bc.enumerate().map(p=>{let r=p.at(1);let i=main.at(p.at(0));
 (r.id,fmt(r.un),if r.uf==none {"—"}else{fmt(r.uf)},fmt(i.low,n:1),if r.uf==none {"—"}else{fmt(r.s1)},fmt(r.half,n:1),fmt(r.outside))})
),al:(center,right,right,right,right,right,right),pad:5.2pt)
N3 的 $s_1=#f(bc.first().uf,2)-#f(n3.low,0)=#f(bc.first().s1,2) #cmp(bc.first().s1,bc.first().half) #f(bc.first().half,1)$ mm。N6 距跨中 $#f(bc.last().s1,0) #cmp(bc.last().s1,bc.last().half) #f(bc.last().half,1)$ mm。

#sub("2　下切点抗弯复核")

取 $T=B+#f(n3.R,0) tan 22.5 degree=B+#f(n3.cut,2)$ mm，切点前仅计上一级水平主筋。
#cap("下切点处的抗弯余量（长度 mm，弯矩 kN·m）")
#tab((.8fr,1fr,1.2fr,1.16fr,1fr,1fr),(
 ("编号","切点 T","扣圆弧后净余¹","前一级抗力","M(T)","抗弯余量"),
 ..bc.enumerate().map(p=>{let r=p.at(1);let i=main.at(p.at(0));
 (r.id,fmt(i.tang),fmt(r.arc_clear),fmt(r.before),fmt(r.applied),fmt(r.reserve))})
),al:(center,right,right,right,right,right),pad:5.2pt)
#mini[¹ 净余为充分利用点至切点的距离减半个有效高度。N6 以跨中作参照。]
#let weakest=ctrl.weakest

#note[各排弯起位置#pass-text(checks.arc)要求，最小抗弯余量 $#fmt(weakest.before)-#fmt(weakest.applied)=#fmt(weakest.reserve)$ kN·m。]

#sub("3　支座锚固及焊接")

#art("05-anchor","图 6　支座弯锚及 N3、N7 梁端定位（mm）",w:76%)
通长筋 $#(scheme.columns*support.k)/#pick.chosen.bars #cmp(checks.through.value,checks.through.limit) 1/#int(1/coef.through_fraction)$，最小内弯直径 $2 times #f(bar.r2,0)-#f(bar.d,0)=#f(ctrl.inner,0)d$。端面保护层 $#f(geo.a,0)-#f(bar.r1 - bar.endxc,1)-#f(bar.do/2,1)=#f(detail.face,1)$ mm。N7、N8 上端焊至 N9，下端分别焊至 N2、N5。双面焊长 $#coef.weld_factor d$。

N3 上端距支座中心 $#f(n3.up,1)-#fmt(n3.cut)-#f(n3.legs,0)=#fmt(n3.start)$ mm。与 N7 的最小轴距及外径余量为
#let dx=n3.start - n7.up + n7.cut
#let dy=n7.ytop + n7.R - n3.ytop
#let plane=if dx>dy {
  $(#fmt(n3.start - n7.up)+#f(n7.ytop,1)-#f(n3.ytop,1))^2/2$
}else{
  $(sqrt(#fmt(dx)^2+#f(dy,1)^2)-#f(n7.R,0))^2$
}
$ D=sqrt((#f(bar.z,0)-#f(bar.zaux,0))^2+#plane)=#fmt(detail.end_axis) " mm", quad s=D-(#f(bar.do,1)+#f(bar.od_aux,1))/2=#fmt(checks.end_gap.value) " mm"。 $

#pagebreak()
#head("3.5　斜截面抗剪复核")
#[
#set par(leading:6pt,spacing:5.5pt)
#show math.equation.where(block:true): set block(above:5.4pt,below:5.4pt)
#let steps=inc.trace
#let start=steps.first()
#let stop=steps.last()
#let bisected=stop.at("bisected",default:false)
#let crossed=main.filter(r=>start.t < r.low and r.low <= stop.t)
#let factor=f(coef.proj_factor,1)
#let limit=int(coef.m_cap)
#let used(r)=if r.m>=coef.m_cap {limit}else{f(r.m,4)}

#sub("1　斜截面水平投影长度反算")

下端 B 距支座 $s=h/2=#f(inc.s,0)$ mm。由第 1.3 节取上端（里程 $t$）的内力，按 #link(code1+"#page=36")[式（5.2.10）] 计算。
$ m=(1000 M(t))/(V(t) h_0(t)), quad C=#factor min(m,#limit) h_0(t), quad s'=t-C, quad t_("新")=s+C。 $
初取 $C'=h_0(s)=#f(inc.initial,1)$ mm，$t_0=#f(inc.s,0)+#f(inc.initial,1)=#f(inc.t0,1)$ mm。首轮反算得
$ m=(1000 times #f(start.M,4))/(#f(start.V,4) times #f(start.h0,1)) approx #f(start.m,4) #cmp(start.m,coef.m_cap) #limit, quad C=#factor times #used(start) times #f(start.h0,1) approx #fmt(start.C) " mm"。 $
$ s'=#fmt(start.t)-#fmt(start.C)=#fmt(start.back) " mm" #cmp(start.back,inc.s) #f(inc.s,0) " mm", quad t_1=#f(inc.s,0)+#fmt(start.C)=#fmt(inc.s+start.C) " mm"。 $
逐轮重取 $M$、$V$ 和 $h_0$，用未舍入值算至 $s'=s$。右表列出 $m$ 的原值，长度以 mm 计。
#let rows=steps.enumerate().map(pair=>{
  let (i,r)=pair
  (if r.at("bisected",default:false) {"解"}else{str(i+1)},fmt(r.t),f(r.m,4),fmt(r.C),fmt(r.back))
})
#let visible=if rows.len()<=11 {rows}else{rows.slice(0,5)+(("…","…","…","…","…"),)+rows.slice(-5)}
#grid(columns:(1fr,64mm),column-gutter:3mm,align:horizon,
 [
  #art("06-inclined","图 7　首轮反算 A′B′（虚线）与最终斜截面 AB（实线）")
 ],[
  #tab((.57fr,1.18fr,.97fr,1.18fr,1.06fr),(
   ("轮",[$t$],[$m$],[$C$],[$s'$]),..visible
  ),sz:8.6pt,pad:2.45pt,accent-row:visible.len(),al:(center,right,right,right,right))
 ])
#if bisected [后续按有效高度分段，用二分法求解。末行列出终值。]else if crossed.len()==1 [
  #let bar-at-step=crossed.first()
  第 #(steps.position(r=>r.t>=bar-at-step.low)+1) 轮，上端越过 #bar-at-step.id 下折点（#f(bar-at-step.low,0) mm），$h_0$ 由 #f(start.h0,1) 变为 #f(stop.h0,1) mm。第 #steps.len() 轮得
]
$ m=(1000 times #f(inc.M,2))/(#f(inc.V,2) times #f(inc.h0,1)) approx #f(inc.m,4) #cmp(inc.m,coef.m_cap) #limit, quad C=#factor times #used(stop) times #f(inc.h0,1) #if inc.m>=coef.m_cap {$=$}else{$approx$} #fmt(inc.C) " mm"。 $
回代得 $s'=t-C=#fmt(inc.t)-#fmt(inc.C)=#fmt(stop.back) " mm"=s$。AB 与 #inc.hits.keys().join("、") 相交。

#sub("2　抗剪承载力")

按较疏箍距 #f(shear.sv2,0) mm 计算。$P$ 取下端靠支座侧配筋百分率，上限为 #f(coef.pct_cap,1)。
$ V_(c s) = #f(coef.shear_conc,2) times 10^(-3) times #f(shear.alpha,1) b h_0 sqrt((2+#f(coef.shear_slope,1) P) sqrt(#f(mat.fcu,0)) rho_(s v) f_(s v))。 $
$ V_(s b) = #f(coef.shear_bar,2) times 10^(-3) f_(s d) sum A_(s b) sin 45 degree, quad gamma_0 V(t) <= V_u = V_(c s) + V_(s b)。 $
$ V_(c s)=#f(coef.shear_conc,2) times 10^(-3) times #f(shear.alpha,1) times #f(geo.b,0) times #f(inc.h0,1) sqrt((2+#f(coef.shear_slope,1) times #f(inc.p,4)) sqrt(#f(mat.fcu,0)) times #f(shear.rho,6) times #f(mat.fv,0)) $
$ =#f(inc.Vcs,2) " kN", quad V_(s b)=#f(coef.shear_bar,2) times 10^(-3) times #f(mat.fs,0) times #f(inc.Asb,2) sin 45 degree=#f(inc.Vsb,2) " kN"。 $
变箍处 $s=#f(change.s,0)$ mm，$V_u=#f(change.Vcs,2)+#f(change.Vsb,2)=#f(change.Vu,2) #cmp(change.Vu,change.V) #f(change.V,2)$ kN。
#cap(numbering("一",V.len())+"个控制截面（长度 mm，面积 mm²，剪力 kN）")

#tab((.85fr,.85fr,1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ("起算处","s","C","t",[$sum A_(s b)$],[$V_(c s)$],[$V_(s b)$],[$V_u$],[$V(t)$]),
 ..V.map(r=>
  (r.label,fmt(r.s,n:1),fmt(r.C),fmt(r.t),fmt(r.Asb),fmt(r.Vcs),fmt(r.Vsb),fmt(r.Vu),fmt(r.V)))
),sz:9pt,pad:4.2pt,al:(center,right,right,right,right,right,right,right,right))
#note[经 #V.len() 处验算，均有 $V_u>V(t)$。题设未给同一布载的成对内力。另取 $h_0=#f(middle.h0,0)$ mm、$P=#f(support.pc,4)$，不计斜筋，端部 $V_(c s)>=#f(shear.dense,2) #cmp(shear.dense,load.V0) #f(load.V0,2)$ kN，一般区 $V_(c s)>=#f(shear.Vfloor,2) #cmp(shear.Vfloor,shear.Vchange) #f(shear.Vchange,2)$ kN。]
]

#pagebreak()
#head("4.1　吊装内力与跨中换算截面")

#sub("1　吊装荷载")

#let e=hoist.lift/1000
参照例 9-1，假定两吊点各距梁端 $e=#f(hoist.lift,0)$ mm，起吊时混凝土已达到 #info.concrete 设计强度。仅计预制梁自重，按 #link(code2+"#page=26")[JTG D60—2015 第 4.1.10 条及表 4.2.1] 取动力系数 #f(hoist.dyn,1)、重度 #f(hoist.gs,0) kN/m³。
$ A=#f(geo.b/1000,2) times #f(geo.h/1000,2)+(#f(geo.bi/1000,2)-#f(geo.b/1000,2)) times (#f(geo.edge/1000,2)+#f(geo.root/1000,2))/2=#f(geo.A/1e6,3) " m²"。 $
$ g=#f(hoist.gs,0) times #f(geo.A/1e6,3)=#f(hoist.g,3) " kN/m", quad G_1=#f(hoist.g,3) times #f(geo.L0/1000,2)=#f(hoist.weight,3) " kN"。 $
$ q=#f(hoist.dyn,1)g=#f(hoist.qk,4) " kN/m", quad R=q L_0/2=#f(hoist.R,3) " kN"。 $
#art("07-lifting","图 8　起吊简图及弯矩图（尺寸 mm，弯矩 kN·m）",w:74%)

#sub("2　控制内力")

两吊点间距 $l=#f(geo.L0/1000,2)-2 times #f(e,3)=#f(hoist.span,3)$ m。取吊点外侧悬臂为隔离体。吊点反力的力臂为零，悬臂自重合力为 $q e=#f(hoist.qk*e,5)$ kN，作用在悬臂中点。
$ M_("吊")=-(q e) dot e/2=-(#f(hoist.qk,4) times #f(e,3)) times #f(e/2,3)=#f(hoist.Mneg,6) " kN·m"。 $
$ M_("中")=q l^2/8+M_("吊")=#f(hoist.Mpos,3) " kN·m", quad V_("吊内")=q l/2=#f(hoist.Vt,3) " kN"。 $
#mini[按 #link(code1+"#page=78")[JTG 3362—2018 第 7.2.4 条] 验算正应力。计算吊点应力大小时取 $abs(M_("吊"))=#f(calc.abs(hoist.Mneg),6) times 10^6 " N·mm"$。]

#sub("3　跨中开裂换算截面")

取 $b'_f=#f(geo.bf,0)$ mm，$n=#f(mat.Es,0)/#f(mat.Ec,0)=#f(mat.n,4)$，$n A_s=#f(ctrl.transformed,2)$ mm²。
$ b'_f x_1^2/2=n A_s (h_0-x_1) quad => quad x_1=#f(liftmid.xp,2) " mm" #cmp(liftmid.xp,geo.hef) #f(geo.hef,0) " mm"。 $
#if ctrl.upper_case [
$ b x_0^2/2+(b'_f-b)h'_f dot (x_0-h'_f/2)=n A_s dot (h_0-x_0)。 $
$ a=(#f(ctrl.transformed,2)+#f(geo.bf - geo.b,0) times #f(geo.hef,0))/#f(geo.b,0)=#f(liftmid.aa,3) " mm"。 $
$ b_1=(2 times #f(ctrl.transformed,2) times #f(middle.h0,0)+#f(geo.bf - geo.b,0) times #f(geo.hef,0)^2)/#f(geo.b,0)=#f(liftmid.bb,2) " mm²"。 $
$ x_0=sqrt(a^2+b_1)-a=#f(liftmid.x,3) " mm"。 $
$ I_(c r) &= (#f(geo.bf,0) x_0^3-#f(geo.bf - geo.b,0) (x_0-#f(geo.hef,0))^3)/3+#f(ctrl.transformed,2) (#f(middle.h0,0)-x_0)^2 \
 &= #f(liftmid.I/1e10,5) times 10^10 " mm⁴"。 $
]else[
 $ x_0=#f(liftmid.x,3) " mm", quad I_(c r)=b'_f x_0^3/3+n A_s (h_0-x_0)^2=#f(liftmid.I/1e10,5) times 10^10 " mm⁴"。 $
]

#pagebreak()
#head("4.2　施工阶段应力验算")
#[
#show math.equation.where(block:true): set block(above:5.8pt,below:5.8pt)
#set par(leading:7.6pt,spacing:6pt)

#sub("1　跨中上缘及最低排钢筋")

$ sigma_c=(#f(hoist.Mpos,3) times 10^6 times #f(liftmid.x,3))/(#f(liftmid.I/1e10,5) times 10^10)=#f(liftmid.sc,2) " MPa" #cmp(liftmid.sc,checks.concrete.limit) #f(coef.conc_stress,2) f'_(c k)=#f(checks.concrete.limit,2) " MPa"。 $
钢筋合力点 $sigma_s=n M(h_0-x_0)/I_(c r)=#f(liftmid.ss,2)$ MPa。最低排距梁顶 #f(ctrl.height,0) mm。
$ sigma_(s 1)=(#f(mat.n,4) times #f(hoist.Mpos,3) times 10^6 (#f(ctrl.height,0)-#f(liftmid.x,3)))/(#f(liftmid.I/1e10,5) times 10^10)=#f(liftmid.sb,2) " MPa" #cmp(liftmid.sb,checks.steel.limit) #f(coef.steel_stress,2) f_(s k)=#f(checks.steel.limit,0) " MPa"。 $

#sub("2　吊点负弯矩区")

#let neg=data.at("起吊负弯矩")
翼板受拉，梁底受压，$x_0$ 和 $h_0$ 均从梁底量起。压区取腹板宽 $b=#geo.b$ mm。换算时仅计通长架立筋 N9（#steel-spec(bars.at(8).num,d:bar.d9)），忽略弯起筋、翼板纵筋及其他钢筋的刚度贡献。
$ A_s=#bars.at(8).num times (pi times #f(bar.d9,0)^2)/4=#f(bar.As9,2) " mm²", quad h_0=#geo.h - #f(bar.top,1)=#f(ctrl.top_height,1) " mm"。 $
$ (b x_0^2)/2=n A_s (h_0-x_0) quad => quad x_0=sqrt(((n A_s)/b)^2+(2 n A_s h_0)/b)-(n A_s)/b=#f(neg.x,2) " mm"。 $
$ I_(c r)=(b x_0^3)/3+n A_s (h_0-x_0)^2 =#f(neg.I/1e9,5) times 10^9 " mm⁴"。 $
$ sigma_c=(abs(M_("吊")) x_0)/I_(c r)=(#f(calc.abs(neg.M),6) times 10^6 times #f(neg.x,2))/I_(c r)=#f(neg.sc,4) " MPa" #cmp(neg.sc,checks.concrete.limit) #f(checks.concrete.limit,2) " MPa"。 $
$ sigma_("N9")=(n abs(M_("吊")) (h_0-x_0))/I_(c r)=(abs(M_("吊")))/(A_s (h_0-x_0/3))=(#f(calc.abs(neg.M),6) times 10^6)/(#f(bar.As9,2) times #f(neg.z9,2))=#f(neg.ss,4) " MPa" #cmp(neg.ss,checks.steel.limit) #f(checks.steel.limit,0) " MPa"。 $
翼板纵筋 N13 距顶 #f(bar.wing_long,1) mm，距底 #f(neg.h13,1) mm。按同一曲率估算其拉应力。
$ sigma_("N13") approx sigma_("N9") dot (#f(neg.h13,1)-x_0)/(#f(ctrl.top_height,1)-x_0)=#f(neg.sb,4) " MPa" #cmp(neg.sb,checks.steel.limit) #f(checks.steel.limit,0) " MPa"。 $

#sub("3　正弯矩区分段复核")

令 $z=(u-#f(hoist.lift - geo.a,0))/1000$ m，取 $M=M_("吊")+q z(l-z)/2$，验算下切点及跨中。
#v(4pt)
#cap("各段最不利正弯矩和应力（长度 mm，弯矩 kN·m，应力 MPa）")
#tab((.8fr,1fr,1fr,.97fr,1.15fr,.89fr,.89fr,1fr),(
 ("主筋","u","M",[$x_0$],"I / 10¹⁰ mm⁴","混凝土","筋合力点","最下层"),
 ..lifts.map(r=>(steel-spec(scheme.columns*r.k),fmt(r.t),fmt(r.M),fmt(r.x),fmt(r.I/1e10,n:4),fmt(r.sc),fmt(r.ss),fmt(r.sb)))
),pad:4.3pt,sz:8.8pt,al:(center,right,right,right,right,right,right,right),accent-row:1 + lifts.position(r=>r.sb==calc.max(..lifts.map(i=>i.sb))))

#sub("4　腹板主拉应力")

$ z_min = min(h_0-x_0/3)=#f(ctrl.arm.h0,if ctrl.arm.h0==int(ctrl.arm.h0) {0}else{1})-#f(ctrl.arm.x,2)/3=#f(hoist.zmin,2) " mm"。 $
$ sigma_(t p) <= (#f(hoist.Vt,3) times 10^3)/(#f(geo.b,0) times #f(hoist.zmin,2))=#f(hoist.tau,3) " MPa" #cmp(hoist.tau,mat.ftk) f'_(t k)=#f(mat.ftk,2) " MPa"。 $
#if ctrl.tie_check [
 上界大于 $#f(coef.tau_trigger,2) f'_(t k)=#f(hoist.trigger,2)$ MPa，按箍筋承担全部剪应力复核。
$ tau_(s v)=(#f(bar.Asv,2) times #f(coef.steel_stress*mat.fvk,0))/(#f(geo.b,0) times #f(shear.sv2,0))=#f(hoist.taus,3) " MPa" #cmp(hoist.taus,hoist.tau) #f(hoist.tau,3) " MPa"。 $
]else[上界不超过 $#f(coef.tau_trigger,2) f'_(t k)=#f(hoist.trigger,2)$ MPa。]
]

#pagebreak()
#head("5　最大裂缝宽度验算")
#set par(leading:10.8pt,spacing:10pt)
#show math.equation.where(block:true): set block(above:11pt,below:11pt)

#sub("5.1　计算参数")

按 JTG 3362—2018 第 6.4.3 条，带肋钢筋受弯主梁取 $C_1=C_3=1.0$。
$ W_(c r)=C_1 C_2 C_3 (sigma_(s s))/E_s dot (c+d_e)/(#f(coef.crack_const,2)+#f(coef.crack_slope,1) rho_(t e))。 $
$ C_2=1+#f(coef.long_ratio,1) M_l/M_s=1+#f(coef.long_ratio,1) times #f(load.Ml,2)/#f(load.Ms,2)=#f(load.C2,5)。 $
焊接骨架 $d_e=#f(coef.crack_de,1) times #f(bar.d,0)=#f(ctrl.diameter,1)$ mm。按主筋外径量取 $c=#f(bar.a1,0)-#f(bar.do,1)/2=#f(load.cover,1)$ mm。

#sub("5.2　跨中验算")

$ A_(t e)=2 a_s b=2 times #f(middle.ac,0) times #f(geo.b,0)=#f(crack.Ate,0) " mm²"。 $
$ rho_(t e)=A_s/A_(t e)=#f(middle.As,2)/#f(crack.Ate,0)=#f(crack.rho,4)，quad #if crack.rho>coef.rho_hi {"按上限取 "}else if crack.rho < coef.rho_lo {"按下限取 "}else{"采用 "} #f(crack.rho_used,if crack.rho_used==crack.rho {4}else{2})。 $
$ sigma_(s s)=M_s/(#f(coef.crack_lever,2) A_s h_0)=(#f(load.Ms,2) times 10^6)/(#f(coef.crack_lever,2) times #f(middle.As,3) times #f(middle.h0,0))=#f(crack.sig,2) " MPa"。 $
$ W_(c r)=#f(load.C2,5) times #f(crack.sig,3)/#f(mat.Es,0) times (#f(load.cover,1)+#f(ctrl.diameter,1))/(#f(coef.crack_const,2)+#f(coef.crack_slope,1) times #f(crack.rho_used,if crack.rho_used==crack.rho {4}else{2}))=#f(crack.w,5) " mm"。 $

#sub("5.3　分段验算")

取各段下切点靠支座侧及跨中，$rho_(t e)$ 按 #f(coef.rho_lo,2)～#f(coef.rho_hi,2) 限幅。
#cap("各段裂缝宽度（长度 mm，弯矩 kN·m，应力 MPa）")
#tab((.83fr,.97fr,1fr,.96fr,.85fr,.97fr,1fr,1fr),(
("主筋","u",[$M_(s)(u)$],"面积 / mm²",[$rho$],[$sigma_(s s)$],"c = "+f(load.cover,1),"c = "+f(load.nominal,1)),
 ..W.map(r=>(steel-spec(scheme.columns*r.k),fmt(r.u),fmt(r.ms),fmt(r.Ate,n:0),fmt(r.rho,n:4),fmt(r.sig),fmt(r.w,n:5),fmt(r.nom,n:5)))
),pad:5.1pt,sz:8.85pt,al:(center,right,right,right,right,right,right,right),accent-row:1 + W.position(r=>r.u==ctrl.crack.u))
#mini[表中 ρ 为限幅前数值。末列按公称直径取保护层 $c=#f(bar.a1,0)-#f(bar.d,0)/2=#f(load.nominal,0)$ mm。]
#let crack-pos=if ctrl.crack_at_mid {"跨中"}else{main.find(i=>i.tang==ctrl.crack.u).id+" 下切点靠支座侧"}
#note[#crack-pos 控制（$u=#fmt(ctrl.crack.u)$ mm）。按外径、公称直径量取保护层，最大裂缝宽度分别为 #f(checks.crack.value,5)、#f(checks.nominal.value,5) mm，均不超过 #f(coef.crack_max,2) mm。]

#pagebreak()
#head("6.1　挠度计算的截面特性")

成桥后按全宽 #f(geo.bi,0) mm、等效翼厚 #f(geo.hef,0) mm 计算。形心坐标自梁顶向下量。

#sub("1　全截面换算特性")

钢筋换算增量 $(n-1)A_s=#f(defl.steel,2)$ mm²。
$ A_0=#f(geo.b,0) times #f(geo.h,0)+#f(geo.bi - geo.b,0) times #f(geo.hef,0)+#f(defl.steel,2)=#f(defl.area,2) " mm²"。 $
$ y_0=(#f(geo.b,0) times #f(geo.h,0) times #f(geo.h/2,0)+#f(geo.bi - geo.b,0) times #f(geo.hef,0) times #f(geo.hef/2,0)+#f(defl.steel,2) times #f(middle.h0,0))/#f(defl.area,2)=#f(defl.y,2) " mm"。 $
$ I_0 &= (#f(geo.b,0) times #f(geo.h,0)^3)/12+#f(geo.b,0) times #f(geo.h,0) (#f(geo.h/2,0)-y_0)^2 \
 & quad + (#f(geo.bi - geo.b,0) times #f(geo.hef,0)^3)/12 + #f(geo.bi - geo.b,0) times #f(geo.hef,0) (y_0-#f(geo.hef/2,0))^2 \
 & quad +#f(defl.steel,2) (#f(middle.h0,0)-y_0)^2=#f(defl.I0/1e11,5) times 10^11 " mm⁴"。 $
$ W_0=I_0/(#f(geo.h,0)-y_0)=#f(defl.W0/1e8,5) times 10^8 " mm³"。 $
$ S_0=(#f(geo.bi,0) y_0^2-#f(geo.bi - geo.b,0) (y_0-#f(geo.hef,0))^2)/2=#f(defl.S0/1e8,5) times 10^8 " mm³"。 $
$ gamma=(2 S_0)/W_0=#f(defl.gamma,5)。 $

#sub("2　开裂截面换算特性")

取 $n A_s=#f(ctrl.transformed,2)$ mm²。按矩形试算 $x_1=#f(defl.xp,2) #cmp(defl.xp,geo.hef) #f(geo.hef,0)$ mm，#if defl.xp>geo.hef [改按 T 形计算。]else [按矩形计算。]
#if defl.xp>geo.hef [
$ a=(#f(ctrl.transformed,2)+#f(geo.bi - geo.b,0) times #f(geo.hef,0))/#f(geo.b,0)=#f(defl.aa,3) " mm"。 $
$ b_1=(2 times #f(ctrl.transformed,2) times #f(middle.h0,0)+#f(geo.bi - geo.b,0) times #f(geo.hef,0)^2)/#f(geo.b,0)=#f(defl.bb,2) " mm²"。 $
$ x=sqrt(a^2+b_1)-a=#f(defl.x,2) " mm"。 $
$ I_(c r)=(#f(geo.bi,0) x^3-#f(geo.bi - geo.b,0) (x-#f(geo.hef,0))^3)/3+#f(ctrl.transformed,2) (#f(middle.h0,0)-x)^2=#f(defl.I/1e10,5) times 10^10 " mm⁴"。 $
]else[
 $ x=#fmt(defl.x) " mm", quad I_(c r)=b_i x^3/3+n A_s (h_0-x)^2=#f(defl.I/1e10,5) times 10^10 " mm⁴"。 $
]

#sub("3　开裂弯矩")

$ M_(c r) = gamma f_(t k) W_0 times 10^(-6) = #f(defl.gamma,5) times #f(mat.ftk,2) times #f(defl.W0/1e6,3)=#f(defl.Mcr,2) " kN·m"。 $
#note[$M_s=#f(load.Ms,2) #cmp(load.Ms,defl.Mcr) M_(c r)=#f(defl.Mcr,2)$ kN·m，#if defl.cracked [按开裂构件计算等效刚度。]else [采用未开裂截面刚度。]]

#pagebreak()
#head("6.2　主梁挠度与预拱度")

#sub("1　等效抗弯刚度")

$ B_0=#f(coef.stiffness,2) E_c I_0=#f(defl.B0/1e15,5) times 10^15 " N·mm²"。 $
$ B_(c r)=E_c I_(c r)=#f(defl.Bcr/1e15,5) times 10^15 " N·mm²", quad r=min(1,(M_(c r)/M_s)^2)=#f(defl.r,5)。 $
$ B=B_0/(r+(1-r)B_0/B_(c r))=(#f(defl.B0/1e15,5) times 10^15)/(#f(defl.r,5)+#f(defl.one_minus_r,5) times #f(defl.B0/1e15,5)/#f(defl.Bcr/1e15,5))=#f(defl.B/1e15,5) times 10^15 " N·mm²"。 $

#sub("2　跨中长期挠度")

按等效均布荷载计算，#info.concrete 长期增长系数取 $eta_theta=#f(defl.eta,2)$。
$ w_l=5/48 (M_s L^2)/B eta_theta=5/48 times (#f(load.Ms,2) times 10^6 times #f(geo.L,0)^2)/(#f(defl.B/1e15,5) times 10^15) times #f(defl.eta,2)=#f(defl.wl,3) " mm"。 $
$ w_G=w_l times #f(load.G,2)/#f(load.Ms,2)=#f(defl.wg,3) " mm"。 $
$ w_Q=w_l-w_G=#f(defl.wq,3) " mm" #cmp(defl.wq,defl.limit) L/#coef.deflection_divisor=#f(defl.limit,3) " mm"。 $
#note[扣除恒载后，活载长期挠度 #f(defl.wq,2) mm，#pass-text(checks.deflection)限值要求。]

#sub("3　预拱度")

总挠度 $w_l=#f(defl.wl,3)$ mm $#cmp(defl.wl,defl.threshold) L/#coef.camber_divisor=#f(defl.threshold,2)$ mm，#if defl.need [需设预拱度。]else [无需设预拱度。]
#if defl.need [
$ f_0=w_G+#f(coef.camber_live,1)w_Q=#f(defl.wg,3)+#f(coef.camber_live,1) times #f(defl.wq,3)=#f(defl.cam,3) " mm"。 $
$ f(u)=4 times #f(defl.adopt,1) times (u(#f(geo.L,0)-u))/#f(geo.L,0)^2。 $
]
#art("08-camber",if defl.need {"图 9　预拱度沿跨径按二次抛物线布置（mm）"}else{"图 9　预拱度（mm）"},w:97%)
#if defl.need [
#note[支点取零，四分点取 $0.75 times #f(defl.adopt,1) approx #f(defl.quarter,1)$ mm，跨中取 #f(defl.adopt,1) mm。]
]else[#note[全跨预拱度取零。]]

#pagebreak()
#head("7　一片主梁材料数量")

#sub("7.1　钢筋展开长度（mm）")

N1、N2 底直段长 $#f(geo.L,0)+2 times #f(calc.abs(bar.endxc),0)=#f(bar.zerox,0)$，竖肢长 $#f(bar.endyc,1)-#f(bar.endtop,1)=#f(bar.endleg,1)$。
$ L_1=#f(bar.zerox,0)+2 times #f(bar.endleg,1)+pi times #f(bar.r1,1)=#f(bars.at(0).length,2) " mm"。 $
$ L_2=#f(bar.zerox,0)+2 times #f(bar.endleg,1)+pi times #f(bar.r2,0)=#f(bars.at(1).length,2) " mm"。 $
N3～N8 的弯曲半径 $R=#f(coef.bend_factor,1)d$，切线扣长 $q=R tan 22.5 degree$。每端斜直段 $l_s=sqrt(2) Delta h-2q$，两段弧长之和 $l_a=pi R/2$。
$ L_("主弯")=#f(geo.L,0)-2(B+q)+2(#f(bar.tail,0)+l_s+l_a)。 $
$ L_("专设")=#f(n7.legs,0)+l_s+l_a+#f(n7.straight,0)。 $
$ L_(10)=2 times #f(bar.stH - 2*bar.stR,1)+#f(bar.stW - 2*bar.stR,0)+2.5 pi times #f(bar.stR,0)+2 times #f(bar.hook_tail,0)=#f(bars.at(9).length,2) " mm"。 $

#sub("7.2　钢筋净量")

单长 $L_i$ 以 mm 计。各钢筋的根数与单长见配筋图 S-01。
$ g_d=#f(mat.density,0) times pi d^2/4 times 10^(-6) " kg/m", quad m_i=n_i L_i g_d / 1000。 $
$ m_("N3")=#f(bars.at(2).num,0) times #f(bars.at(2).length/1000,6) times #f(bars.at(2).unit,6)=#f(bars.at(2).kg,2) " kg"。 $
#tab((1.5fr,1fr,1fr,1fr,1fr),(
 ("钢筋级别","直径 / mm","总长 / m","kg/m","质量 / kg"),
 ..amount.at("分规格").map(r=>(r.mat,str(r.d),fmt(r.lm,n:3),fmt(r.unit,n:4),fmt(r.kg)))
),al:(center,right,right,right,right),pad:5pt)

#let kg=amount.at("分级质量kg")
#tab((1fr,1fr,1fr,1.2fr),(
 (info.main+" / kg",info.tie+" / kg","合计 / kg","折合含钢量 / (kg/m³)"),
 (fmt(kg.at(info.main)),fmt(kg.at(info.tie)),fmt(amount.at("总kg")),fmt(amount.at("含钢量")))
),accent-row:1,pad:6.2pt)

#sub("7.3　混凝土体积")

$ V_c=[#f(geo.b/1000,2) times #f(geo.h/1000,2)+2 times #f((geo.bi - geo.b)/2000,2) times (#f(geo.edge/1000,2)+#f(geo.root/1000,2))/2] times #f(geo.L0/1000,2)=#f(amount.at("混凝土m3"),5) " m³"。 $
#mini[按单片主梁净量计，不含横隔梁、湿接缝、接长增量及损耗。]

#pagebreak()
#head("8　设计总结与参考文献")
#set par(leading:13pt,spacing:12pt)

#sub("8.1　设计总结")

本梁采用#stack #full，保留 #through 通过支座。#if test!=none [试配 #steel-spec(test.bars,d:test.d) 时，抗弯承载力已达到 #f(test.Mu,2) kN·m，但跨中裂缝宽度为 #f(test.w,4) mm，超过限值。]else[本方案跨中抗弯承载力为 #fmt(middle.Mu) kN·m。]采用 #full 后，#crack-pos 控制，最大裂缝宽度为 #f(checks.crack.value,5) mm（按外径量取保护层）。

#if gap>0 [N5 与 N6 之间有 #f(gap,1) mm 空段，增设 N8 后各排均有搭叠。]else[各排相邻斜段的最小搭叠量为 #f(checks.overlap.value,1) mm。]

#sub("8.2　题设条件说明")

#note(hot:true)[本题按指定参数计算，仅供课程设计。#(info.env)类环境、#info.life 年上部梁的最低混凝土等级为 #coef.min_grade，题设为 #info.concrete。最外层保护层按工厂预制暂取 #f(load.cover_min,0) mm，不能据此判定耐久性合格。]

#if ctrl.short_edge [题给翼缘端厚 #f(geo.edge,0) mm 低于一般预制 T 梁的 #coef.edge_min mm 要求。]标准跨径 #f(geo.standard,0) m#if ctrl.higher_grade [ 按中桥对应一级]#if ctrl.long_span [，超过普通装配式钢筋混凝土 T 梁建议跨径 #coef.ordinary_span m]。主算仍按题定#info.grade。
#mini[依据　JTG 3362—2018 表 4.5.3、表 9.1.1、第 4.1.4、9.3.2 条及 JTG D60—2015 表 1.0.5、表 4.1.5-1。]

#sub("8.3　参考文献")

#set enum(numbering:"[1]",indent:0pt,body-indent:.7em,spacing:7.8pt,tight:false)
#block[
 #set text(size:10.8pt)
 #set par(leading:7.3pt)
 + 中华人民共和国交通运输部. #link(code1)[公路钢筋混凝土及预应力混凝土桥涵设计规范（JTG 3362—2018）]. 北京，人民交通出版社，2018.
 + 中华人民共和国交通运输部. #link(code2)[公路桥涵设计通用规范（JTG D60—2015）]. 北京，人民交通出版社，2015.
 + 中华人民共和国交通运输部. 公路工程技术标准（JTG B01—2014）. 北京，人民交通出版社，2014.
 + 叶见曙. 结构设计原理. 北京，人民交通出版社，2021.
 + #(info.school). #info.course 任务书、指导书、课件及例题.
]

