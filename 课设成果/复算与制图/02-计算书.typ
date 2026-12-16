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
// 正文统一用直立单位，数值与单位之间留窄空。仅在显示时舍入。
#let q(x,n,unit) = $#f(x,n) thin #unit$
#let sci(x,n,p,unit) = $#f(x/calc.pow(10,p),n) times 10^#p thin #unit$
#let result(x,n,unit:none) = {
  let sign = if calc.abs(x - calc.round(x,digits:n)) < 1e-9 {$=$}else{$approx$}
  let shown = if unit==none {f(x,n)}else{q(x,n,unit)}
  $#sign #shown$
}

#set text(size:11.5pt)
#show math.equation.where(block:true): set text(size:11.65pt)
// 同一条结论涉及多个检查项时，按各项未舍入的验算结果判定。
#let met(..tests) = if tests.pos().all(t=>t.ok) {"满足"}else{"不满足"}
#let V=data.at("斜截面")
#let shear-start = V.sorted(key:r=>r.Vu - r.V).first()
#let shear-pos = if shear-start.label=="h/2" {[$h/2$ 处起算]}else if shear-start.label=="变箍" {"变箍处起算"}else{shear-start.label+" 下折点起算"}
#let B=data.at("弯筋")
#let main=B.filter(r=>r.layer>0)
#let W=data.at("裂缝")
#let bars=data.at("钢筋")
#let trial=data.at("初选")
#let n3=main.first()
#let n6=main.last()
#let n7=B.find(r=>r.id=="N7")
#let n8=B.find(r=>r.id=="N8")
#let code3="https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020200630665628060420.pdf"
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
#set par(leading:8pt,spacing:7.5pt)
#show math.equation.where(block:true): set par(leading:6pt)

// 分式较多的页只收紧间距，保持公式字号与正文其他页相同。
#let snug-heading(it) = block(above:11pt,below:7pt)[#sans(it.body,sz:12pt,b:true,color:accent)]
#let dense(body) = {
  set par(leading:6pt,spacing:5pt)
  show math.equation.where(block:true): set block(above:5pt,below:5pt)
  show math.equation.where(block:true): set par(leading:4.5pt)
  body
}

#pagebreak()
#head("1　设计资料与作用效应组合")

第 #info.group 组，#q(geo.standard,0,"m") 工厂预制简支 T 形内梁，焊接骨架。#info.grade，$gamma_0 = #f(load.g0,1)$，#(info.env)类环境，#info.life 年。

预制长 $L_0 = #q(geo.L0/1000,2,"m")$，计算跨径 $L = #q(geo.L/1000,2,"m")$。支座外伸量为 $a_"端"$，半跨长为 $H$。
$ a_"端" = (L_0 - L)/2 = (#geo.L0 - #geo.L)/2 = #q(geo.a,0,"mm"), quad H = L/2 = #geo.L/2 = #q(geo.H,0,"mm") $
#art("01-geometry","图 1　主梁截面及左半跨坐标（mm）",w:70%)
#tab((30mm,1fr,1fr,1fr),(
 ("材料","标准值 / MPa","设计值 / MPa","弹性模量 / MPa"),
 (info.concrete+" 混凝土",[$f_(c k) = #f(mat.fck,1)$，$f_(t k) = #f(mat.ftk,2)$],[$f_(c d) = #f(mat.fcd,1)$，$f_(t d) = #f(mat.ftd,2)$],[$E_c = #f(mat.Ec/1e4,2) times 10^4$]),
 (info.main,[$f_(s k) = #f(mat.fsk,0)$],[$f_(s d) = #f(mat.fs,0)$],[$E_s = #f(mat.Es/1e5,2) times 10^5$]),
 (info.tie,[$f_(s v k) = #f(mat.fvk,0)$],[$f_(s v) = #f(mat.fv,0)$],[$E_(s v) = #f(mat.Ev/1e5,2) times 10^5$])
),pad:5.3pt,sz:9.3pt)

#sub("1.1　跨中弯矩与剪力")

#tab((1.6fr,1.2fr,1.4fr,1.45fr,1.1fr),(
  ("作用",[永久作用 $M_(G k)$],[汽车计冲击 $M_(Q 1 k)^"+"$],[汽车不计冲击 $M_(Q 1 k)$],[人群 $M_(Q 2 k)$]),
  ("跨中弯矩 / (kN·m)",fmt(load.G),fmt(load.Qi),fmt(load.Q),fmt(load.Qp))
),pad:5.5pt,sz:9.1pt)
支点剪力设计值 $V_0 = #q(load.V0,2,"kN")$，跨中剪力设计值 $V_c = #q(load.Vc,2,"kN")$。

#sub("1.2　基本组合、频遇组合与准永久组合")

按 JTG D60—2015 第 4.1.5、4.1.6 条，设计使用年限荷载调整系数取 $gamma_L = #f(load.gammaL,1)$；基本组合计冲击，后两项不计冲击。
$ M_d &= gamma_0 (#f(load.gammaG,1) M_(G k) + #f(load.gammaQ,1) gamma_L M_(Q 1 k)^"+" + #f(load.psi,2) times #f(load.gammaQ,1) gamma_L M_(Q 2 k)) \
      &= #f(load.g0,1) times (#f(load.gammaG,1) times #f(load.G,2) + #f(load.gammaQ,1) times #f(load.gammaL,1) times #f(load.Qi,2) + #f(load.people_factor,2) times #f(load.Qp,2)) \
      &= #f(load.dead,3) + #f(load.vehicle,3) + #f(load.people,4) = #q(load.Md,4,"kN·m") \
  M_s &= M_(G k) + #f(load.frequent,1) M_(Q 1 k) + #f(load.quasi,1) M_(Q 2 k) \
      &= #f(load.G,2) + #f(load.frequent,1) times #f(load.Q,2) + #f(load.quasi,1) times #f(load.Qp,2) = #q(load.Ms,2,"kN·m") \
  M_l &= M_(G k) + #f(load.quasi,1) M_(Q 1 k) + #f(load.quasi,1) M_(Q 2 k) \
      &= #f(load.G,2) + #f(load.quasi,1) times #f(load.Q,2) + #f(load.quasi,1) times #f(load.Qp,2) = #q(load.Ml,2,"kN·m") $

#sub("1.3　半跨内力包络")

里程 $u$ 自支座向跨中量，$0 <= u <= H$。长度用 mm，弯矩用 kN·m，剪力用 kN。
$ lambda(u) &= 1 - (1 - u/H)^2 = 1 - (1 - u/#f(geo.H,0))^2 \
  M(u) &= M_d lambda(u) = #f(load.Md,4) lambda(u) \
  V(u) &= V_0 - (V_0 - V_c) u/H = #f(load.V0,2) - #f(load.delta_v,2) times u/#f(geo.H,0) $
#mini[代入式中的中间值按所示位数列出，后续计算与限值比较均用未舍入值。]

#pagebreak()
#head("2.1　正截面设计与纵筋布置")
#dense[

#sub("1　有效翼缘宽度")

按 JTG 3362—2018 第 4.3.3 条，取 $b_h = #q(0,0,"mm")$，$h'_f = (h'_1 + h'_2)/2 = (#geo.edge + #geo.root)/2 = #q(geo.hef,0,"mm")$。
$ b'_f &= min(L/3, b_i, b + 2 b_h + #coef.flange_factor h'_f) \
       &= min(#geo.L/3, #geo.bi, #geo.b + #coef.flange_factor times #f(geo.hef,0)) = #q(geo.bf,0,"mm") $

#sub("2　截面类型及所需钢筋面积")

按工厂预制暂取 $c_min = #q(load.cover_min,0,"mm")$，箍筋直径 $d_(s v) = #q(bar.dt,0,"mm")$。初估
$ a_s^((0)) &= c_min + d_(s v) + #f(coef.trial_ratio,2) h = #f(load.cover_min,0) + #f(bar.dt,0) + #f(coef.trial_ratio,2) times #geo.h = #q(trial.ac,0,"mm") \
  h_0^((0)) &= h - a_s^((0)) = #geo.h - #f(trial.ac,0) = #q(trial.h0,0,"mm") $
$ M_f &= f_(c d) b'_f h'_f (h_0^((0)) - h'_f/2) \
      &= #f(mat.fcd,1) times #f(geo.bf,0) times #f(geo.hef,0) times (#f(trial.h0,0) - #f(geo.hef/2,0)) times 10^(-6) #result(trial.limit,2,unit:"kN·m") $
$M_d = #q(load.Md,4,"kN·m") #cmp(load.Md,trial.limit) M_f$，#if checks.first_type.ok [按第一类 T 形截面计算。]由弯矩平衡和轴力平衡得
$ M_d = f_(c d) b'_f x (h_0^((0)) - x/2), quad f_(s d) A_(s,"需") = f_(c d) b'_f x $
$ x &= h_0^((0)) - sqrt((h_0^((0)))^2 - (2 M_d)/(f_(c d) b'_f)) \
    &= #f(trial.h0,0) - sqrt(#f(trial.h0,0)^2 - (2 times #f(load.Md,4) times 10^6)/(#f(mat.fcd,1) times #f(geo.bf,0))) #result(trial.x,4,unit:"mm") \
  A_(s,"需") &= (f_(c d) b'_f x)/f_(s d) = (#f(mat.fcd,1) times #f(geo.bf,0) times #f(trial.x,4))/#f(mat.fs,0) #result(trial.As,2,unit:"mm²") $

#sub("3　实配 "+full+"，"+stack)

#art("02-section","图 2　跨中下部钢筋布置（mm）",w:79%)
$ A_s &= (n_s pi d^2)/4 = (#pick.chosen.bars times pi times #f(bar.d,0)^2)/4 #result(middle.As,3,unit:"mm²") #cmp(middle.As,trial.As) A_(s,"需") \
  a_s &= (sum_(i=1)^#middle.k a_i)/#middle.k = (#(bar.rise.map(v=>f(v,if v==int(v) {0}else{1})).join($+$)))/#middle.k = #q(middle.ac,0,"mm") \
  h_0 &= h - a_s = #geo.h - #f(middle.ac,0) = #q(middle.h0,0,"mm") $

#note[实配 #full 的面积#if middle.As>=trial.As [满足]else[不满足]初算要求。按实际有效高度 $h_0 = #q(middle.h0,0,"mm")$ 复核跨中抗弯承载力。]
]

#pagebreak()
#head("2.2　正截面复核与构造钢筋")
#dense[
#show heading.where(level:2): snug-heading

#sub("1　保护层与净距")

主筋外径 $d_"外" = #q(bar.do,1,"mm")$。主筋与侧筋轴线至腹板中线的距离分别记作 $z_s$ 和 $z_"侧"$。
$ c_"底" &= a_1 - d_"外"/2 - d_(s v) = #f(bar.a1,0) - #f(bar.do,1)/2 - #f(bar.dt,0) = #q(detail.bottom,1,"mm") #cmp(detail.bottom,load.cover_min) c_min = #q(load.cover_min,0,"mm") \
  c_"侧" &= b/2 - z_"侧" - d_"侧"/2 = #f(geo.b/2,0) - #f(bar.side_z,0) - #f(bar.dw/2,0) = #q(detail.side,0,"mm") #cmp(detail.side,load.cover_min) c_min = #q(load.cover_min,0,"mm") \
  s_n &= 2 z_s - d_"外" = 2 times #f(bar.z,0) - #f(bar.do,1) = #q(detail.net,1,"mm") #cmp(detail.net,detail.net_min) max(#f(coef.clear_min,0), #f(coef.clear_factor,2) times #f(bar.d,0)) = #q(detail.net_min,0,"mm") $

按 JTG 3362—2018 第 9.3.3 条，梁底和梁侧保护层均不小于暂取的 #q(load.cover_min,0,"mm")，主筋横向净距#pass-text(checks.clear)要求。

#sub("2　跨中抗弯承载力") <flexure>

$ f_(s d) A_s = #f(mat.fs,0) times #f(middle.As,3) times 10^(-3) #result(ctrl.force,2,unit:"kN") #cmp(ctrl.force,ctrl.flange_force) f_(c d) b'_f h'_f = #f(mat.fcd,1) times #f(geo.bf,0) times #f(geo.hef,0) times 10^(-3) #result(ctrl.flange_force,2,unit:"kN") $
$ x &= (f_(s d) A_s)/(f_(c d) b'_f) = (#f(mat.fs,0) times #f(middle.As,3))/(#f(mat.fcd,1) times #f(geo.bf,0)) #result(middle.x,3,unit:"mm") #cmp(middle.x,geo.hef) h'_f = #q(geo.hef,0,"mm") \
  xi &= x/h_0 = #f(middle.x,3)/#f(middle.h0,0) #result(middle.xi,4) #cmp(middle.xi,mat.xi_b) xi_b = #f(mat.xi_b,2) \
  M_u &= f_(s d) A_s (h_0 - x/2) \
      &= #f(mat.fs,0) times #f(middle.As,3) times (#f(middle.h0,0) - #f(middle.x,3)/2) times 10^(-6) #result(middle.Mu,2,unit:"kN·m") $
#note[受压区位于翼缘内，$xi #cmp(middle.xi,mat.xi_b) xi_b$。$M_u #result(middle.Mu,2,unit:"kN·m") #cmp(middle.Mu,load.Md) M_d #result(load.Md,2,unit:"kN·m")$，跨中抗弯#met(checks.neutral,checks.depth_ratio,checks.flex)要求。]

#sub("3　最小配筋率")

支座保留 #through（$A_s #result(support.As,2,unit:"mm²")$），$h_0 = h - (a_1 + a_2)/2 = #geo.h - (#f(bar.a1,0) + #f(bar.rise.at(1),1))/2 = #q(support.h0,1,"mm")$。
$ rho_min &= max(#coef.min_factor f_(t d)/f_(s d), #f(coef.min_pct,2))% = max(#coef.min_factor times #f(mat.ftd,2)/#f(mat.fs,0), #f(coef.min_pct,2))% approx #f(bar.rho_min,4)% \
  rho_"跨中" &= A_s/(b h_0) times 100% = #f(middle.As,3)/(#geo.b times #f(middle.h0,0)) times 100% approx #f(middle.p,4)% #cmp(middle.p,bar.rho_min) rho_min \
  rho_"支点" &= A_s/(b h_0) times 100% = #f(support.As,2)/(#geo.b times #f(support.h0,1)) times 100% approx #f(support.p,4)% #cmp(support.p,bar.rho_min) rho_min $

支点配筋率较小，仍高于 $rho_min$，故跨中和支点均#pass-text(checks.ratio)最小配筋率要求。

#sub("4　腹板与翼板构造")

按第 9.3.6、9.3.7 条配置腹板侧筋与翼板构造筋：
$ A_"侧" = (#f(coef.side_min,3) tilde.op #f(coef.side_max,3)) b h = (#f(coef.side_min,3) tilde.op #f(coef.side_max,3)) times #geo.b times #geo.h = #f(detail.side_min,0) tilde.op #q(detail.side_max,0,"mm²") $
腹板每侧 #side.N11.len()φ#int(bar.dw)，合计 #q(detail.waist,2,"mm²")。支点每侧另加 #side.N14.len()φ#int(bar.dw)，合计 #q(detail.waist_end,2,"mm²")。架立筋 #steel-spec(2,d:bar.d9)，翼板横筋 Φ#int(bar.d12)＠#bar.wing_pitch，纵筋每侧 #steel-spec(bar.wing_z.len(),d:bar.d13)。

翼板每侧超宽 $Delta b = (b_i - b'_f) slash 2 = (#geo.bi - #f(geo.bf,0)) slash 2 = #q(detail.overwidth,0,"mm")$。超宽区内缘厚度为
$ h_"内" = h'_1 + (h'_2 - h'_1) (b_i - b'_f)/(b_i - b) = #geo.edge + (#geo.root - #geo.edge) times (#geo.bi - #f(geo.bf,0))/(#geo.bi - #geo.b) #result(detail.inner,2,unit:"mm") $
$ A_"需" &= #f(coef.wing_min,3) Delta b (h'_1 + h_"内")/2 = #f(coef.wing_min,3) times #f(detail.overwidth,0) times (#geo.edge + #f(detail.inner,2))/2 #result(detail.required,2,unit:"mm²") \
  A_"实" &= (n_"N13" pi d_"N13"^2)/4 = (#detail.outer_count times pi times #f(bar.d13,0)^2)/4 #result(detail.extra,2,unit:"mm²") #cmp(detail.extra,detail.required) A_"需" $
#note[一般段及支点处的腹板侧筋总面积均在规定范围内，翼板超宽区纵筋面积#pass-text(checks.extra)构造要求。题设未给局部轮载及接缝条件，翼板仅按构造配筋。]
]

#pagebreak()
#head("3.1　剪力分配与箍筋设计")
#dense[
#show heading.where(level:2): snug-heading

#sub("1　截面尺寸及配箍区段")

按 JTG 3362—2018 第 5.2.11～5.2.13 条，取最小有效高度 $h_0 = #q(middle.h0,0,"mm")$。
$ V_max &= #f(coef.shear_size,2) times 10^(-3) sqrt(f_(c u,k)) b h_0 \
       &= #f(coef.shear_size,2) times 10^(-3) times sqrt(#f(mat.fcu,0)) times #geo.b times #f(middle.h0,0) #result(shear.Vmax,2,unit:"kN") #cmp(shear.Vmax,load.V0) V_0 = #q(load.V0,2,"kN") \
  V_"限" &= #f(coef.shear_limit,2) times 10^(-3) f_(t d) b h_0 = #f(coef.shear_limit,2) times 10^(-3) times #f(mat.ftd,2) times #geo.b times #f(middle.h0,0) #result(shear.Vlim,3,unit:"kN") $
$ V(u_c) = V_"限" quad => quad u_c = H (V_0 - V_"限")/(V_0 - V_c) = #f(geo.H,0) times (#f(load.V0,2) - #f(shear.Vlim,3))/(#f(load.V0,2) - #f(load.Vc,2)) #result(shear.ucon,2,unit:"mm") $
腹板尺寸#pass-text(checks.size)抗剪要求。距跨中 $H - u_c = #f(geo.H,0) - #f(shear.ucon,2) #result(geo.H - shear.ucon,2,unit:"mm")$ 以内可按构造配箍。

#sub("2　距支点半个梁高处的剪力分配")

为留足首排斜筋锚固长度，按#link(code1+"#page=37")[第 5.2.13 条]试取混凝土与箍筋分担比例 $xi_v = #f(shear.xi,2) >= #f(coef.shear_share_min,2)$。
$ V' &= V(h/2) = #f(load.V0,2) - #f(load.delta_v,2) times #f(geo.h/2,0)/#f(geo.H,0) #result(shear.Vprime,3,unit:"kN") \
  V'_(c s) &= xi_v V' = #f(shear.xi,2) times #f(shear.Vprime,3) #result(shear.Vcs0,3,unit:"kN") \
  V'_(s b) &= (1 - xi_v) V' = #f(1 - shear.xi,2) times #f(shear.Vprime,3) #result(shear.Vsb0,3,unit:"kN") $
#art("03-shear","图 3　剪力包络与分配（阴影为斜筋分担部分）",w:68%)

#sub("3　双肢 φ"+str(int(bar.dt))+" 箍筋")

取支点 $h_0 = #q(support.h0,1,"mm")$，$P = 100 A_s slash (b h_0) #result(support.pc,4)$，$alpha = alpha_1 alpha_3 = #f(shear.alpha,1)$。由式（5.2.9-2）反求（$#f(coef.shear_conc,2)^2 = #f(coef.sv_factor,4)$）：
$ A_(s v) &= (2 pi d_(s v)^2)/4 = (2 times pi times #f(bar.dt,0)^2)/4 #result(bar.Asv,3,unit:"mm²") \
  s_(v,max) &= (#f(coef.sv_factor,4) times 10^(-6) alpha^2 (2 + #f(coef.shear_slope,1) P) sqrt(f_(c u,k)) A_(s v) f_(s v) b h_0^2)/(gamma_0 V'_(c s))^2 \
    &= (#f(coef.sv_factor,4) times 10^(-6) times #f(shear.alpha,1)^2 times (2 + #f(coef.shear_slope,1) times #f(support.pc,4)) times sqrt(#f(mat.fcu,0)) times #f(bar.Asv,3) times #f(mat.fv,0) times #geo.b times #f(support.h0,1)^2)/(#f(load.g0,1) times #f(shear.Vcs0,3))^2 \
    & #result(shear.svmax,2,unit:"mm") $
按第 9.3.12 条，首箍距端 #q(bar.first,0,"mm")（端面净保护层 #q(detail.stirrup_end,0,"mm")）；支座内侧 #q(shear.uchange,0,"mm")（$> h$）内取 $s_v = #q(shear.sv1,0,"mm")$，一般区取 #q(shear.sv2,0,"mm")。
$ rho_(s v) = A_(s v)/(b s_v) times 100% = #f(bar.Asv,3)/(#geo.b times #f(shear.sv2,0)) times 100% approx #f(shear.rho*100,4)% #cmp(shear.rho,coef.sv_min) #f(coef.sv_min*100,2)% $
$ L_0/2 = #f(bar.first,0) + #shear.n1 times #f(shear.sv1,0) + #shear.n2 times #f(shear.sv2,0) = #q(geo.L0/2,0,"mm"), quad N = 2 times (#shear.n1 + #shear.n2) + 1 = #data.at("箍筋站位").len() thin "道" $

#note[箍筋直径下限为 $max(#q(coef.sv_dmin,0,"mm"), d/4) = #q(checks.tie_d.limit,0,"mm")$。两区箍筋直径、间距及配箍率均#met(checks.tie_d,checks.spacing,checks.ties)要求。]
]

#pagebreak()
#head("3.2　弯起钢筋与专设斜筋")
#dense[
#show heading.where(level:2): snug-heading

#sub("1　各排面积")

#mini[首排上折点在支座中心，按吊装受拉端留足 #f(coef.low_leg,0)d：$d_7 <= (#f(geo.a,0) - #f(load.cover_min,0)) slash (#f(coef.low_leg,0) + #f(coef.bend_factor,1) tan 22.5 degree) #result(bar.d7_max,2,unit:"mm")$，故 N7 每端取 #steel-spec(2,d:n7.diameter)（GB 1499.2—2024 表 3 外包径 #q(bar.od7,1,"mm")）。]
#let shares = data.at("剪力分配")
#let first-share = shares.first()
#let least-area = shares.sorted(key:r=>r.have - r.need).first()
首排取 $u_1 = h/2 = #q(first-share.read,0,"mm")$，其余各排取前一排下折点里程。以 #first-share.id 为例，
$ V_(s b,i) &= max(0, V(u_i) - V'_(c s)) \
  V_(s b,1) &= max(0, #f(shear.Vprime,3) - #f(shear.Vcs0,3)) #result(first-share.V,3,unit:"kN") $
$ A_(s b,i) &= V_(s b,i)/(#f(coef.shear_bar,2) times 10^(-3) f_(s d) sin 45 degree) \
  A_(s b,1) &= #f(first-share.V,3)/(#f(coef.shear_bar,2) times 10^(-3) times #f(mat.fs,0) times sin 45 degree) #result(first-share.need,2,unit:"mm²") $
#tab((.85fr,1.25fr,1.1fr,1.25fr,1fr,1.33fr),(
 ("钢筋",[$u_i$ / mm],[$V_(s b,i)$ / kN],[$A_(s b,i)$ / mm²],"配置","实配 / mm²"),
 ..shares.map(r=>(r.id,fmt(r.read,n:1),fmt(r.V,n:3),fmt(r.need),steel-spec(2,d:B.find(v=>v.id==r.id).diameter),fmt(r.have)))
),al:(center,right,right,right,center,right),pad:3.1pt)

各排斜筋实配面积均#pass-text(checks.area)要求，#least-area.id 的余量最小，为 #q(checks.area.value,2,"mm²")。N7、N8 横向净距分别为 #q(checks.n7.value,1,"mm")、#q(checks.aux_clear.value,1,"mm")，均不小于 #q(checks.aux_clear.limit,0,"mm")。

#sub("2　弯起位置")

#art("04-bend","图 4　上折点 U、梁轴交点 C、下折点 B 与下切点 T",w:64%)
以 N3 为例，下直段距底 $a_3 = #f(bar.a1,0) + 2 times #f(bar.do,1) = #q(bar.rise.at(2),1,"mm")$。上下直段的纵坐标均自梁顶向下量。
$ y_t &= #f(bar.top,1) + (#f(bar.od9,1) + #f(bar.do,1))/2 = #q(n3.ytop,1,"mm"), quad y_b = h - a_3 = #geo.h - #f(bar.rise.at(2),1) = #q(n3.y,1,"mm") \
  Delta h &= y_b - y_t = #f(n3.y,1) - #f(n3.ytop,1) = #q(n3.D,1,"mm") \
  U &= B - Delta h = #f(n3.low,0) - #f(n3.D,1) = #q(n3.up,1,"mm") \
  C &= U + h/2 - y_t = #f(n3.up,1) + #f(geo.h/2,0) - #f(n3.ytop,1) = #q(n3.cross,1,"mm") $
#cap("左半跨定位与相邻斜段搭叠量（mm）")
#tab((.85fr,1fr,1fr,1.14fr,1.1fr,1.1fr,1.1fr,1fr),(
  ("编号",[$y_t$],[$y_b$],[$Delta h$],[$U$],[$C$],[$B$],"搭叠量"),
  ..B.enumerate().map(k=>{let i=k.at(0);let r=k.at(1);
   (r.id,fmt(r.ytop,n:1),fmt(r.y,n:1),fmt(r.D,n:1),fmt(r.up,n:1),fmt(r.cross,n:1),fmt(r.low,n:1),
   if i==0 {"—"}else{fmt(shares.at(i).overlap,n:1)})})
),pad:3.5pt,al:(center,right,right,right,right,right,right,right))
#note[搭叠量为前排 $B$ 减本排 $U$。#if gap>0 [N5、N6 间空段为 $U_6 - B_5 = #f(n6.up,1) - #f(main.at(-2).low,0) = #q(gap,1,"mm")$，增设 N8 后]相邻斜段均有搭叠，最小搭叠量为 #q(checks.overlap.value,1,"mm")。]
]

#pagebreak()
#head("3.3　弯矩包络与抵抗弯矩")

#sub("1　分段抗弯承载力")

水平主筋共 $k$ 层，每层 #steel-spec(scheme.columns)。当 $M_(u,k) <= M_d$ 时，由 $M(u_k) = M_(u,k)$ 求交点。
$ A_(s,k) &= k (2 pi d^2)/4 approx #f(bar.As2,4) k, quad h_(0,k) = h - a_1 - (k - 1) d_"外"/2 = #f(geo.h - bar.a1,0) - #f(bar.do/2,1) (k - 1) \
  x_k &= (f_(s d) A_(s,k))/(f_(c d) b'_f) = (#f(mat.fs,0) A_(s,k))/(#f(mat.fcd,1) times #f(geo.bf,0)) \
  M_(u,k) &= f_(s d) A_(s,k) (h_(0,k) - x_k/2) times 10^(-6) = #f(mat.fs,0) A_(s,k) (h_(0,k) - x_k/2) times 10^(-6) $
$ u_k = H (1 - sqrt(1 - M_(u,k)/M_d)) = #f(geo.H,0) times (1 - sqrt(1 - M_(u,k)/#f(load.Md,4))) $
#tab((.95fr,1.18fr,1.03fr,.85fr,1.2fr,1.2fr,1.12fr),(
 ("主筋", [$A_(s,k)$ / mm²], [$h_(0,k)$ / mm], [$x_k$ / mm],[$M_(u,k)$ / (kN·m)],[$Delta M_u$ / (kN·m)],[$u_k$ / mm]),
 ..flex.values().enumerate().map(p=>{let r=p.at(1);let j=p.at(0);
   (steel-spec(scheme.columns*r.k),fmt(r.As),fmt(r.h0,n:1),fmt(r.x),fmt(r.Mu),
   if j==0 {"—"}else{fmt(r.increment)},if r.inter==none {"无交点"}else{fmt(r.inter)})})
),sz:9.1pt,pad:5.4pt,al:(center,right,right,right,right,right,right))

#sub("2　弯起钢筋与抗力对应关系")

各排从梁轴交点 $C$ 处的前一级抗力连至下折点 $B$ 处的本级抗力。N7、N8 仅作斜筋。
#include "半跨简图.typ"
#cap("图 5　左半跨弯起布置、弯矩包络及抵抗弯矩（详见 M-01）")
#note[跨中 $M_u #result(middle.Mu,2,unit:"kN·m") #cmp(middle.Mu,load.Md) M_d #result(load.Md,2,unit:"kN·m")$，#full 对应的水平线与弯矩包络线#if middle.inter==none [无交点。]else [交于 #q(middle.inter,2,"mm") 处。]#if data.at("画图坐标").all(r=>r.Mr>=r.Md) [全跨各截面的抵抗弯矩均不小于相应的设计弯矩。]else[存在抵抗弯矩小于设计弯矩的截面，需调整配筋。]]

#pagebreak()
#head("3.4　弯起位置与斜截面抗弯")
#dense[
#show heading.where(level:2): snug-heading

#sub("1　充分利用点和不需要点")

按第 9.3.10 条，弯起点距充分利用点至少半个有效高度，梁轴交点在不需要点靠支座侧。
$ s_1 = u_k - B_k >= h_(0,k)/2, quad u_(k-1) - C_k >= 0 $
#let bc=data.at("弯点检查")
#cap("各排纵筋弯起位置（mm）")
#tab((.73fr,1.16fr,1.13fr,.92fr,1.1fr,1.08fr,1.12fr),(
 ("编号","不需要点","充分利用点",[下折点 $B_k$],[$s_1$],[$h_(0,k)/2$],"轴交点外移"),
 ..bc.enumerate().map(p=>{let r=p.at(1);let i=main.at(p.at(0));
 (r.id,fmt(r.un),if r.uf==none {"—"}else{fmt(r.uf)},fmt(i.low,n:1),if r.uf==none {"—"}else{fmt(r.s1)},fmt(r.half,n:1),fmt(r.outside))})
),al:(center,right,right,right,right,right,right),pad:4.6pt)
N3 的 $s_1 = #f(bc.first().uf,2) - #f(n3.low,0) #result(bc.first().s1,2,unit:"mm") #cmp(bc.first().s1,bc.first().half) #q(bc.first().half,1,"mm")$。N6 距跨中 $#q(bc.last().s1,0,"mm") #cmp(bc.last().s1,bc.last().half) #q(bc.last().half,1,"mm")$。

#sub("2　下切点抗弯复核") <bends>

切点前仅计前一级水平主筋。切线扣长 $l_t = R tan 22.5 degree = #f(n3.R,0) times tan 22.5 degree #result(n3.cut,2,unit:"mm")$。
$ T_k = B_k + l_t, quad Delta M_k = M_(u,k-1) - M(T_k) $
#cap("下切点处的抗弯余量（长度 mm，弯矩 kN·m）")
#tab((.8fr,1fr,1.2fr,1.16fr,1fr,1fr),(
 ("编号",[切点 $T_k$],"扣圆弧后净余¹",[$M_(u,k-1)$],[$M(T_k)$],[余量 $Delta M_k$]),
 ..bc.enumerate().map(p=>{let r=p.at(1);let i=main.at(p.at(0));
 (r.id,fmt(i.tang),fmt(r.arc_clear),fmt(r.before),fmt(r.applied),fmt(r.reserve))})
),al:(center,right,right,right,right,right),pad:4.6pt)
#mini[¹ 净余为充分利用点至切点的距离减半个有效高度。N6 以跨中作参照。]
#let weakest=ctrl.weakest

#note[弯起位置及梁轴交点均#met(checks.arc,checks.outside)要求。#weakest.id 下切点控制，斜截面抗弯#pass-text(checks.reserve)要求。\
最小抗弯余量 $Delta M_min = #fmt(weakest.before) - #fmt(weakest.applied) #result(weakest.reserve,2,unit:"kN·m") #cmp(weakest.reserve,0) 0$。]

#sub("3　支座锚固及焊接")

#art("05-anchor","图 6　支座弯锚及 N3、N7 梁端定位（mm）",w:72%)
通长筋占 $#(scheme.columns*support.k)/#pick.chosen.bars #cmp(checks.through.value,checks.through.limit) 1/#int(1/coef.through_fraction)$，#pass-text(checks.through)要求。N7、N8 上端焊至 N9，下端分别焊至 N2、N5，双面焊每面 $#coef.weld_factor d$。
$ D_min = 2 R_2 - d = 2 times #f(bar.r2,0) - #f(bar.d,0) = #q(2*bar.r2 - bar.d,0,"mm") = #f(ctrl.inner,0) d, quad c_"端" = #f(geo.a,0) - #f(bar.r1 - bar.endxc,1) - #f(bar.do/2,1) = #q(detail.face,1,"mm") $
N3 端点 $u_"端" = U_3 - l_t - #coef.top_leg d = #f(n3.up,1) - #fmt(n3.cut) - #f(n3.legs,0) #result(n3.start,2,unit:"mm")$。与 N7 的最小轴距和净距为
#let dx=n3.start - n7.up + n7.cut
#let dy=n7.ytop + n7.R - n3.ytop
#let plane=if dx>dy {
  $(#fmt(n3.start - n7.up) + #f(n7.ytop,1) - #f(n3.ytop,1))^2/2$
}else{
  $(sqrt(#fmt(dx)^2 + #f(dy,1)^2) - #f(n7.R,0))^2$
}
$ D = sqrt((#f(bar.z,0) - #f(bar.z7,1))^2 + #plane) #result(detail.end_axis,2,unit:"mm"), quad s_"净" = D - (#f(bar.do,1) + #f(bar.od7,1))/2 #result(checks.end_gap.value,2,unit:"mm") $

#mini[按 #link(code1+"#page=113")[第 9.3.10、9.3.11 条]，N7 上直段 #q(n7.legs,0,"mm")（#f(coef.low_leg,0)d，端距 #q(geo.a+n7.start,2,"mm")），N3 上直段 #q(n3.legs,0,"mm")（#f(coef.top_leg,0)d，受力分区见 4.1）。N3 与 N9 双面侧焊每面 #q(n3.diameter*coef.weld_factor,0,"mm")，不折抵直锚。三维校核得 N7 与 N3、N1/N2 上弯端及箍筋弯钩外径净余分别为 #q(checks.end_gap.value,2,"mm")、#q(checks.upturn.value,2,"mm")、#q(detail.hook_n7,2,"mm")，N1 与首箍净距 #q(detail.upturn_tie,1,"mm")，均无碰撞。]
]

#pagebreak()
#head("3.5　斜截面抗剪复核")
#dense[
#show heading.where(level:2): it => block(above:8.5pt,below:5pt)[#sans(it.body,sz:11.8pt,b:true,color:accent)]
#show math.equation.where(block:true): set block(above:3.8pt,below:3.8pt)
#let steps=inc.trace
#let start=steps.first()
#let stop=steps.last()
#let bisected=stop.at("bisected",default:false)
#let crossed=main.filter(r=>start.t < r.low and r.low <= stop.t)
#let factor=f(coef.proj_factor,1)
#let limit=int(coef.m_cap)
#let used(r)=if r.m>=coef.m_cap {limit}else{f(r.m,4)}
#let iteration(r) = [
  $ m = (10^3 times #f(r.M,4))/(#f(r.V,4) times #f(r.h0,1)) #result(r.m,4) #cmp(r.m,coef.m_cap) #limit,
    quad C = #factor times #used(r) times #f(r.h0,1) #result(r.C,2,unit:"mm") $
]

#sub("1　斜截面水平投影长度反算")

下端 B 距支座 $s = h/2 = #q(inc.s,0,"mm")$。由第 1.3 节取上端里程 $t$ 处的内力，按 #link(code1+"#page=36")[式（5.2.10）] 计算。
$ m = (10^3 M(t))/(V(t) h_(0)(t)), quad C = #factor min(m,#limit) h_(0)(t), quad s' = t - C, quad t_"新" = s + C $
初取 $C' = h_(0)(s) = #q(inc.initial,1,"mm")$，$t_0 = s + C' = #f(inc.s,0) + #f(inc.initial,1) = #q(inc.t0,1,"mm")$。首轮反算 $M(t_0) #result(start.M,4,unit:"kN·m")$、$V(t_0) #result(start.V,4,unit:"kN")$：
#iteration(start)
$ s' = t - C approx #fmt(start.t) - #fmt(start.C) = #q(start.back,2,"mm") #cmp(start.back,inc.s) #q(inc.s,0,"mm"), quad t_1 = #f(inc.s,0) + #fmt(start.C) #result(inc.s+start.C,2,unit:"mm") $
逐轮重取 $M$、$V$ 和 $h_0$，用未舍入值算至 $s' = s$。右表列出 $m$ 的原值，长度以 mm 计。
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
#if bisected [后续按有效高度分段，用二分法求解。末行终值 $M(t) #result(stop.M,4,unit:"kN·m")$、$V(t) #result(stop.V,4,unit:"kN")$：]else if crossed.len()==1 [
  #let bar-at-step=crossed.first()
  第 #(steps.position(r=>r.t>=bar-at-step.low)+1) 轮越过 #bar-at-step.id（#q(bar-at-step.low,0,"mm")），$h_0$ 变为 #q(stop.h0,1,"mm")。第 #steps.len() 轮 $M(t) #result(stop.M,4,unit:"kN·m")$、$V(t) #result(stop.V,4,unit:"kN")$：
]
#iteration(stop)
回代得 $s' = t - C = #fmt(inc.t) - #fmt(inc.C) = #q(stop.back,2,"mm") = s$。AB 与 #inc.hits.keys().join("、") 相交。

#sub("2　抗剪承载力") <shear>

斜截面跨过变箍分界时偏保守按一般区箍距 $s_v = #q(shear.sv2,0,"mm")$ 计算。$P$ 取下端靠支座侧的配筋百分率，上限为 #f(coef.pct_cap,1)。
$ V_(c s) &= #f(coef.shear_conc,2) times 10^(-3) alpha b h_0 sqrt((2 + #f(coef.shear_slope,1) P) sqrt(f_(c u,k)) rho_(s v) f_(s v)) \
    &= #f(coef.shear_conc,2) times 10^(-3) times #f(shear.alpha,1) times #geo.b times #f(inc.h0,1) times sqrt((2 + #f(coef.shear_slope,1) times #f(inc.p,4)) times sqrt(#f(mat.fcu,0)) times #f(shear.rho,6) times #f(mat.fv,0)) \
    & #result(inc.Vcs,2,unit:"kN") \
  V_(s b) &= #f(coef.shear_bar,2) times 10^(-3) f_(s d) sum A_(s b) sin 45 degree = #f(coef.shear_bar,2) times 10^(-3) times #f(mat.fs,0) times #f(inc.Asb,2) times sin 45 degree #result(inc.Vsb,2,unit:"kN") \
  V_u &= V_(c s) + V_(s b) = #fmt(inc.Vcs) + #fmt(inc.Vsb) #result(inc.Vu,2,unit:"kN") #cmp(inc.Vu,inc.V) gamma_0 V(t) #result(load.g0*inc.V,2,unit:"kN") $
变箍处 $s = #q(change.s,0,"mm")$，$V_u = #fmt(change.Vcs) + #fmt(change.Vsb) #result(change.Vu,2,unit:"kN") #cmp(change.Vu,change.V) #q(change.V,2,"kN")$。
#cap(numbering("一",V.len())+"个控制截面（长度 mm，面积 mm²，剪力 kN）")
#tab((.85fr,.85fr,1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ("起算处",[$s$],[$C$],[$t$],[$sum A_(s b)$],[$V_(c s)$],[$V_(s b)$],[$V_u$],[$V(t)$]),
 ..V.map(r=>
  (if r.label=="h/2" {[$h/2$]}else{r.label},fmt(r.s,n:1),fmt(r.C),fmt(r.t),fmt(r.Asb),fmt(r.Vcs),fmt(r.Vsb),fmt(r.Vu),fmt(r.V)))
),sz:9pt,pad:2.85pt,al:(center,right,right,right,right,right,right,right,right))
#note[#V.len() 处均有 $V_u > gamma_0 V(t)$，斜截面抗剪#pass-text(checks.inclined)要求。从 #shear-pos，抗剪余量最小，为 #q(checks.inclined.value,2,"kN")。\
题设未给同一布载的成对内力。取 $h_0 = #q(middle.h0,0,"mm")$、$P #result(support.pc,4)$，不计斜筋时两区仍#met(checks.dense,checks.normal,checks.without)抗剪要求。\
端部 $V_(c s) >= #q(shear.dense,2,"kN") #cmp(shear.dense,load.V0) #q(load.V0,2,"kN")$，一般区 $V_(c s) >= #q(shear.Vfloor,2,"kN") #cmp(shear.Vfloor,shear.Vchange) #q(shear.Vchange,2,"kN")$。]
]

// 起吊与成桥采用相同的换算截面公式。翼宽符号、取值及计算结果随工况传入。
#let cracked-section(width,flange,row,show-balance:true) = [
  $ (#flange x_1^2)/2 = n A_s (h_0 - x_1) quad => quad x_1 #result(row.xp,2,unit:"mm") #cmp(row.xp,geo.hef) h'_f = #q(geo.hef,0,"mm") $
  #if row.xp>geo.hef [
    #if show-balance [$ (b x_0^2)/2 + (#flange - b) h'_f (x_0 - h'_f/2) = n A_s (h_0 - x_0) $]
    $ a &= (n A_s + (#flange - b) h'_f)/b
         = (#f(ctrl.transformed,2) + #f(width - geo.b,0) times #f(geo.hef,0))/#geo.b #result(row.aa,3,unit:"mm") \
      b_1 &= (2 n A_s h_0 + (#flange - b) (h'_f)^2)/b
           = (2 times #f(ctrl.transformed,2) times #f(middle.h0,0) + #f(width - geo.b,0) times #f(geo.hef,0)^2)/#geo.b #result(row.bb,2,unit:"mm²") \
      x_0 &= sqrt(a^2 + b_1) - a = sqrt(#f(row.aa,3)^2 + #f(row.bb,2)) - #f(row.aa,3) #result(row.x,3,unit:"mm") $
    $ I_(c r) &= (#flange x_0^3 - (#flange - b) (x_0 - h'_f)^3)/3 + n A_s (h_0 - x_0)^2 \
              &= (#f(width,0) times #f(row.x,3)^3 - #f(width - geo.b,0) times (#f(row.x,3) - #f(geo.hef,0))^3)/3
                 + #f(ctrl.transformed,2) times (#f(middle.h0,0) - #f(row.x,3))^2 \
              &approx #sci(row.I,5,10,"mm⁴") $
  ]else[
    $ x_0 &= x_1 #result(row.x,3,unit:"mm") \
      I_(c r) &= (#flange x_0^3)/3 + n A_s (h_0 - x_0)^2 \
              &= (#f(width,0) times #f(row.x,3)^3)/3 + #f(ctrl.transformed,2) times (#f(middle.h0,0) - #f(row.x,3))^2 approx #sci(row.I,5,10,"mm⁴") $
  ]
]

#pagebreak()
#head("4.1　吊装内力与跨中换算截面")
#dense[
#show heading.where(level:2): it => block(above:8pt,below:4.5pt)[#sans(it.body,sz:11.8pt,b:true,color:accent)]
#show math.equation.where(block:true): set block(above:3.8pt,below:3.8pt)
#sub("1　吊装荷载")

#let e = hoist.lift/1000
任务书未指定吊点。参照 #link(code3+"#page=221")[JTG/T 3650—2020 第 17.2.6 条] 按支座位置对称布设，取吊点距两端各 $e = #q(hoist.lift,0,"mm")$，起吊时混凝土已达 #info.concrete 设计强度。仅计预制梁自重。按 #link(code2+"#page=26")[JTG D60—2015 第 4.1.10 条及表 4.2.1] 取动力系数 #f(hoist.dyn,1)、重度 $gamma_c = #q(hoist.gs,0,"kN/m³")$。
$ A &= b h + (b_i - b) h'_f = #f(geo.b/1000,2) times #f(geo.h/1000,2) + (#f(geo.bi/1000,2) - #f(geo.b/1000,2)) times (#f(geo.edge/1000,2) + #f(geo.root/1000,2))/2 = #q(geo.A/1e6,3,"m²") \
  g &= gamma_c A = #f(hoist.gs,0) times #f(geo.A/1e6,3) = #q(hoist.g,3,"kN/m"), quad G_1 = g L_0 = #f(hoist.g,3) times #f(geo.L0/1000,2) #result(hoist.weight,3,unit:"kN") \
  q &= #f(hoist.dyn,1) g = #f(hoist.dyn,1) times #f(hoist.g,3) = #q(hoist.qk,4,"kN/m"), quad R = (q L_0)/2 = (#f(hoist.qk,4) times #f(geo.L0/1000,2))/2 #result(hoist.R,3,unit:"kN") $
#art("07-lifting","图 8　起吊简图、全跨弯矩及端段放大（mm、kN·m）",w:84%)

#sub("2　控制内力")

两吊点间距 $l = L_0 - 2 e = #f(geo.L0/1000,2) - 2 times #f(e,3) = #q(hoist.span,3,"m")$。悬臂自重合力 $q e = #q(hoist.qk*e,6,"kN")$，力臂 $e/2$。
$ M_"吊" &= - (q e) times e/2 = - (#f(hoist.qk,4) times #f(e,3)) times #f(e/2,3) #result(hoist.Mneg,6,unit:"kN·m") \
  M_"中" &= (q l^2)/8 + M_"吊" = (#f(hoist.qk,4) times #f(hoist.span,3)^2)/8 - #f(calc.abs(hoist.Mneg),6) #result(hoist.Mpos,3,unit:"kN·m") \
  V_"吊内" &= (q l)/2 = (#f(hoist.qk,4) times #f(hoist.span,3))/2 #result(hoist.Vt,3,unit:"kN") $
#mini[自梁端量 $s$，吊点内侧 $M(s) = R(s - e) - q s^2 slash 2$，内侧零点 $s_0 = (L_0 - sqrt(L_0^2 - 4 L_0 e)) slash 2 = (#geo.L0 - sqrt(#geo.L0^2 - 4 times #geo.L0 times #f(hoist.lift,0))) slash 2 #result(hoist.zero,2,unit:"mm")$。N3 端头距端 #q(geo.a+n3.start,2,"mm")，越过零点 #q(hoist.margin,2,"mm")，上直段全程受压（#f(coef.top_leg,0)d 满足要求）；N7 上直段距端 #fmt(geo.a+n7.start)～#q(geo.a+n7.up - n7.cut,2,"mm")，已按受拉端 #f(coef.low_leg,0)d 构造。]

#sub("3　跨中开裂换算截面")

取 $b'_f = #q(geo.bf,0,"mm")$，$n = E_s/E_c = #f(mat.Es,0)/#f(mat.Ec,0) #result(mat.n,6)$，$n A_s = #f(mat.n,6) times #f(middle.As,3) #result(ctrl.transformed,2,unit:"mm²")$。
#cracked-section(geo.bf,$b'_f$,liftmid)
]

#pagebreak()
#head("4.2　施工阶段应力验算") <lifting>
#let neg = data.at("起吊负弯矩")
#let lift-loc(field) = {
  let row = lifts.sorted(key:r=>r.at(field)).last()
  if neg.at(field) > row.at(field) {"吊点"}else if row.t==geo.H {"跨中"}else{main.find(v=>v.tang==row.t).id+" 下切点"}
}
#dense[
#show heading.where(level:2): it => block(above:7.5pt,below:4.5pt)[#sans(it.body,sz:11.6pt,b:true,color:accent)]
#show math.equation.where(block:true): set block(above:3.4pt,below:3.4pt)
#show math.equation.where(block:true): set text(size:10.9pt)
#set text(size:10.8pt)
#set par(leading:5.2pt,spacing:3.8pt)

#sub("1　跨中上缘、钢筋合力点及最低排钢筋")

按 #link(code1+"#page=78")[JTG 3362—2018 第 7.2.4 条] 验算短暂状况正应力。最低排 N1 距梁顶 $h_"N1" = h - a_1 = #q(ctrl.height,0,"mm")$，钢筋拉应力限值 $#f(coef.steel_stress,2) f_(s k) = #q(checks.steel.limit,0,"MPa")$。
$ sigma_c &= (M_"中" x_0)/I_(c r) = (#f(hoist.Mpos,3) times 10^6 times #f(liftmid.x,3))/(#f(liftmid.I/1e10,5) times 10^10) #result(liftmid.sc,2,unit:"MPa") #cmp(liftmid.sc,checks.concrete.limit) #f(coef.conc_stress,2) f'_(c k) = #q(checks.concrete.limit,2,"MPa") \
  sigma_s &= (n M_"中" (h_0 - x_0))/I_(c r) = (#f(mat.n,6) times #f(hoist.Mpos,3) times 10^6 times (#f(middle.h0,0) - #f(liftmid.x,3)))/(#f(liftmid.I/1e10,5) times 10^10) #result(liftmid.ss,2,unit:"MPa") \
  sigma_"N1" &= (n M_"中" (h_"N1" - x_0))/I_(c r) = (#f(mat.n,6) times #f(hoist.Mpos,3) times 10^6 times (#f(ctrl.height,0) - #f(liftmid.x,3)))/(#f(liftmid.I/1e10,5) times 10^10) #result(liftmid.sb,2,unit:"MPa") #cmp(liftmid.sb,checks.steel.limit) #q(checks.steel.limit,0,"MPa") $

#sub("2　吊点负弯矩区")

虽 $abs(M_"吊") << M_(c r,"顶") #result(neg.Mcr_top,2,unit:"kN·m")$（实际未开裂），仍按第 7.2.4 条保守不计受拉混凝土。$x_0$、$h_0$ 自受压梁底量起，$b = #q(geo.b,0,"mm")$。N3 未过吊点，忽略受压主筋 N1、N2 与 N13 刚度，仅计通长架立筋 N9（#steel-spec(bars.at(8).num,d:bar.d9)），另按同曲率估算最外排 N13（$h_"N13" = #q(neg.h13,1,"mm")$）。
$ A_s &= (#bars.at(8).num times pi times #f(bar.d9,0)^2)/4 #result(bar.As9,3,unit:"mm²"), quad n A_s = #f(mat.n,6) times #f(bar.As9,3) #result(neg.nAs,2,unit:"mm²"), quad h_0 = #geo.h - #f(bar.top,1) = #q(ctrl.top_height,1,"mm") \
  x_0 &= sqrt(((n A_s)/b)^2 + (2 n A_s h_0)/b) - (n A_s)/b = sqrt((#f(neg.nAs,2)/#geo.b)^2 + (2 times #f(neg.nAs,2) times #f(ctrl.top_height,1))/#geo.b) - #f(neg.nAs,2)/#geo.b \
      & #result(neg.x,2,unit:"mm") < h - h'_2 = #q(geo.h - geo.root,0,"mm") quad "(压区位于腹板内)" \
  I_(c r) &= (b x_0^3)/3 + n A_s (h_0 - x_0)^2 = (#geo.b times #f(neg.x,2)^3)/3 + #f(neg.nAs,2) times (#f(ctrl.top_height,1) - #f(neg.x,2))^2 approx #sci(neg.I,4,9,"mm⁴") \
  sigma_c &= (abs(M_"吊") x_0)/I_(c r) = (#f(calc.abs(neg.M),6) times 10^6 times #f(neg.x,2))/(#f(neg.I/1e9,4) times 10^9) #result(neg.sc,4,unit:"MPa") #cmp(neg.sc,checks.concrete.limit) #q(checks.concrete.limit,2,"MPa") \
  sigma_"N9" &= (n abs(M_"吊") (h_0 - x_0))/I_(c r) = (#f(mat.n,6) times #f(calc.abs(neg.M),6) times 10^6 times (#f(ctrl.top_height,1) - #f(neg.x,2)))/(#f(neg.I/1e9,4) times 10^9) #result(neg.ss,4,unit:"MPa") #cmp(neg.ss,checks.steel.limit) #q(checks.steel.limit,0,"MPa") \
  sigma_"N13" &approx (n abs(M_"吊") (h_"N13" - x_0))/I_(c r) = (#f(mat.n,6) times #f(calc.abs(neg.M),6) times 10^6 times (#f(neg.h13,1) - #f(neg.x,2)))/(#f(neg.I/1e9,4) times 10^9) #result(neg.sb,4,unit:"MPa") #cmp(neg.sb,checks.steel.limit) #q(checks.steel.limit,0,"MPa") $

#sub("3　正弯矩区分段复核")

#let shift = hoist.lift - geo.a
令 $u' = #if shift==0 [$u slash 1000$]else if shift>0 [$(u - #f(shift,0)) slash 1000$]else [$(u + #f(-shift,0)) slash 1000$]$（m），取 $M = M_"吊" + q u' (l - u') slash 2$，验算各下切点及跨中。
#cap("各段最不利正弯矩和应力（长度 mm，弯矩 kN·m，应力 MPa）")
#tab((.8fr,1fr,1fr,.97fr,1.4fr,.8fr,.8fr,.9fr),(
 ("主筋",[$u$],[$M$],[$x_0$],[$I_(c r)$ / (10¹⁰ mm⁴)],[$sigma_c$],[$sigma_s$],[$sigma_"N1"$]),
 ..lifts.map(r=>(steel-spec(scheme.columns*r.k),fmt(r.t),fmt(r.M),fmt(r.x),fmt(r.I/1e10,n:4),fmt(r.sc),fmt(r.ss),fmt(r.sb)))
),pad:3.2pt,sz:8.65pt,al:(center,right,right,right,right,right,right,right),accent-row:1 + lifts.position(r=>r.sb==calc.max(..lifts.map(i=>i.sb))))

#if lift-loc("sc")==lift-loc("sb") [混凝土压应力和钢筋拉应力均由#lift-loc("sb")控制。]else[混凝土压应力由#lift-loc("sc")控制，钢筋拉应力由#lift-loc("sb")控制。]正、负弯矩区的正应力均#met(checks.concrete,checks.steel)限值要求。

#sub("4　腹板主拉应力") <lifting-shear>

按 #link(code1+"#page=78")[JTG 3362—2018 第 7.2.5、7.2.6 条] 取全梁保守内力臂验算中性轴主拉应力：
$ z_min &= min(h_0 - x_0/3) = #f(ctrl.arm.h0,if ctrl.arm.h0==int(ctrl.arm.h0) {0}else{1}) - #f(ctrl.arm.x,3)/3 #result(hoist.zmin,2,unit:"mm") \
  sigma_(t p) &<= V_"吊内"/(b z_min) = (#f(hoist.Vt,3) times 10^3)/(#geo.b times #f(hoist.zmin,2)) #result(hoist.tau,3,unit:"MPa") #cmp(hoist.tau,mat.ftk) f'_(t k) = #q(mat.ftk,2,"MPa") $
#if ctrl.tie_check [
 主拉应力上界低于 $f'_(t k)$，但超过 $#f(coef.tau_trigger,2) f'_(t k) = #q(hoist.trigger,2,"MPa")$，按一般区箍距复核箍筋：
$ tau_(s v) = (#f(coef.steel_stress,2) f_(s v k) A_(s v))/(b s_v) = (#f(coef.steel_stress*mat.fvk,0) times #f(bar.Asv,3))/(#geo.b times #f(shear.sv2,0)) #result(hoist.taus,3,unit:"MPa") #cmp(hoist.taus,hoist.tau) #q(hoist.tau,3,"MPa") $
#note[腹板主拉应力#pass-text(checks.tension)限值要求；箍筋可承担全部剪应力，抗剪#pass-text(checks.tie_stress)要求。吊点处于端区（$e < h$），上述验算仅反映主梁整体受力，局部承压、冲切、吊具及侧向稳定另核。]
]else[#note[主拉应力上界不超过 $#f(coef.tau_trigger,2) f'_(t k) = #q(hoist.trigger,2,"MPa")$，#pass-text(checks.tension)限值要求，无需另验箍筋。]]
]

#pagebreak()
#head("5　最大裂缝宽度验算")

#sub("5.1　计算参数")

按 JTG 3362—2018 第 6.4.3 条，带肋钢筋受弯主梁取 $C_1 = C_3 = 1.0$。
$ W_(c r) &= (C_1 C_2 C_3 sigma_(s s) (c + d_e))/(E_s (#f(coef.crack_const,2) + #f(coef.crack_slope,1) rho_(t e))) \
  C_2 &= 1 + #f(coef.long_ratio,1) M_l/M_s = 1 + #f(coef.long_ratio,1) times #f(load.Ml,2)/#f(load.Ms,2) #result(load.C2,5) $
焊接骨架按主筋公称直径 $d$ 计算等效直径，按外径 $d_"外"$ 量取主筋保护层。
$ d_e &= #f(coef.crack_de,1) d = #f(coef.crack_de,1) times #f(bar.d,0) = #q(ctrl.diameter,1,"mm") \
  c &= a_1 - d_"外"/2 = #f(bar.a1,0) - #f(bar.do,1)/2 = #q(load.cover,1,"mm") $

#sub("5.2　跨中验算")

#let width-calc(row,cover,width) = {
  let ratio = f(row.rho_used,if row.rho_used==row.rho {5}else{2})
  $(#f(load.C2,5) times #f(row.sig,3) times (#f(cover,1) + #f(ctrl.diameter,1)))/(#f(mat.Es,0) times (#f(coef.crack_const,2) + #f(coef.crack_slope,1) times #ratio)) #result(width,5,unit:"mm")$
}
$ A_(t e) &= 2 a_s b = 2 times #f(middle.ac,0) times #geo.b = #q(crack.Ate,0,"mm²") \
  rho_(t e) &= A_s/A_(t e) = #f(middle.As,3)/#f(crack.Ate,0) #result(crack.rho,5) $
计算裂缝宽度时，$rho_(t e)$ 限于 #f(coef.rho_lo,2)～#f(coef.rho_hi,2)。跨中#if crack.rho>coef.rho_hi [按上限取]else if crack.rho < coef.rho_lo [按下限取]else [取] $#f(crack.rho_used,if crack.rho_used==crack.rho {5}else{2})$。
$ sigma_(s s) &= M_s/(#f(coef.crack_lever,2) A_s h_0) = (#f(load.Ms,2) times 10^6)/(#f(coef.crack_lever,2) times #f(middle.As,3) times #f(middle.h0,0)) #result(crack.sig,3,unit:"MPa") \
  W_(c r) &= #width-calc(crack,load.cover,crack.w) #cmp(crack.w,coef.crack_max) #q(coef.crack_max,2,"mm") $
跨中裂缝宽度满足限值要求。弯起钢筋后，水平主筋面积减少，尚需分段复核。

#sub("5.3　分段验算") <cracking>

各段取下切点靠支座侧及跨中。按半跨包络计算频遇弯矩，另按公称直径量取保护层作对照。
$ M_(s)(u) = M_s lambda(u), quad c_"公称" = a_1 - d/2 = #f(bar.a1,0) - #f(bar.d,0)/2 = #q(load.nominal,1,"mm") $
#cap("各段裂缝宽度（长度 mm，面积 mm²，弯矩 kN·m，应力 MPa）")
#tab((.81fr,.96fr,.97fr,.92fr,.92fr,.99fr,1fr,1fr),(
 ("主筋",[$u$],[$M_(s)(u)$],[$A_(t e)$],[$rho_(t e)$],[$sigma_(s s)$],[$c = #f(load.cover,1)$],[$c = #f(load.nominal,1)$]),
 ..W.map(r=>(steel-spec(scheme.columns*r.k),fmt(r.u),fmt(r.ms),fmt(r.Ate,n:0),fmt(r.rho,n:5),fmt(r.sig,n:3),fmt(r.w,n:5),fmt(r.nom,n:5)))
),pad:5.1pt,sz:8.8pt,al:(center,right,right,right,right,right,right,right),accent-row:1 + W.position(r=>r.u==ctrl.crack.u))
#mini[表中 $rho_(t e)$ 为限幅前的数值。末两列分别列出按主筋外径、公称直径取保护层时的 $W_(c r)$。]
#let crack-pos=if ctrl.crack_at_mid {"跨中"}else{main.find(i=>i.tang==ctrl.crack.u).id+" 下切点靠支座侧"}
#(crack-pos)控制，$u #result(ctrl.crack.u,2,unit:"mm")$。该处两种取值的验算结果为
$ W_(c r,"外径") &= #width-calc(ctrl.crack,load.cover,checks.crack.value) #cmp(checks.crack.value,coef.crack_max) #q(coef.crack_max,2,"mm") \
  W_(c r,"公称") &= #width-calc(ctrl.nominal,load.nominal,checks.nominal.value) #cmp(checks.nominal.value,coef.crack_max) #q(coef.crack_max,2,"mm") $
#note[两种保护层取值下，最大裂缝宽度分别为 #q(checks.crack.value,5,"mm") 和 #q(checks.nominal.value,5,"mm")，均#met(checks.crack,checks.nominal) #q(coef.crack_max,2,"mm") 的限值要求。]

#pagebreak()
#head("6.1　挠度计算的截面特性")

#dense[
按 JTG 3362—2018 第 6.5.2 条，成桥后取全宽 $b_i = #q(geo.bi,0,"mm")$，等效翼厚 $h'_f = #q(geo.hef,0,"mm")$。形心坐标自梁顶向下量。

#sub("1　全截面换算特性")

#let web = geo.b * geo.h
#let wing = (geo.bi - geo.b)*geo.hef
#let y = f(defl.y,3)
$ A_b &= b h = #geo.b times #geo.h = #q(web,0,"mm²"), quad A_f = (b_i - b) h'_f = #f(geo.bi - geo.b,0) times #f(geo.hef,0) = #q(wing,0,"mm²") \
  Delta A_s &= (n - 1) A_s = (#f(mat.n,6) - 1) times #f(middle.As,3) #result(defl.steel,2,unit:"mm²") \
  A_0 &= A_b + A_f + Delta A_s = #f(web,0) + #f(wing,0) + #f(defl.steel,2) #result(defl.area,2,unit:"mm²") $
$ y_0 &= (A_b h/2 + A_f h'_f/2 + Delta A_s h_0)/A_0 \
      &= (#f(web,0) times #f(geo.h/2,0) + #f(wing,0) times #f(geo.hef/2,0) + #f(defl.steel,2) times #f(middle.h0,0))/#f(defl.area,2) #result(defl.y,3,unit:"mm") $
$ I_0 &= (b h^3)/12 + A_b (h/2 - y_0)^2 + ((b_i - b) (h'_f)^3)/12 + A_f (y_0 - h'_f/2)^2 + Delta A_s (h_0 - y_0)^2 \
      &= (#geo.b times #geo.h^3)/12 + #f(web,0) times (#f(geo.h/2,0) - #y)^2 + (#f(geo.bi - geo.b,0) times #f(geo.hef,0)^3)/12 \
      &quad + #f(wing,0) times (#y - #f(geo.hef/2,0))^2 + #f(defl.steel,2) times (#f(middle.h0,0) - #y)^2 \
      &approx #sci(defl.I0,6,11,"mm⁴") $
$ S_0 &= (b_i y_0^2 - (b_i - b) (y_0 - h'_f)^2)/2 \
      &= (#geo.bi times #y^2 - #f(geo.bi - geo.b,0) times (#y - #f(geo.hef,0))^2)/2 approx #sci(defl.S0,5,8,"mm³") $
$ W_0 = I_0/(h - y_0) = (#f(defl.I0/1e11,6) times 10^11)/(#geo.h - #y) approx #sci(defl.W0,5,8,"mm³"), quad gamma = (2 S_0)/W_0 = (2 times #f(defl.S0/1e8,5))/#f(defl.W0/1e8,5) #result(defl.gamma,5) $

#sub("2　开裂截面换算特性")

取 $n A_s #result(ctrl.transformed,2,unit:"mm²")$。按第 4.1 节的方法试算，翼缘宽度改用 $b_i$。
#cracked-section(geo.bi,$b_i$,defl,show-balance:false)

#sub("3　开裂弯矩")

$ M_(c r) = gamma f_(t k) W_0 = #f(defl.gamma,5) times #f(mat.ftk,2) times #f(defl.W0/1e8,5) times 10^8 times 10^(-6) #result(defl.Mcr,2,unit:"kN·m") $
#note[$M_s = #q(load.Ms,2,"kN·m") #cmp(load.Ms,defl.Mcr) M_(c r) #result(defl.Mcr,2,unit:"kN·m")$，#if defl.cracked [按开裂构件计算等效刚度。]else [采用未开裂截面刚度。]]
]

#pagebreak()
#head("6.2　主梁挠度与预拱度")

#sub("1　等效抗弯刚度")

$ B_0 &= #f(coef.stiffness,2) E_c I_0 = #f(coef.stiffness,2) times #f(mat.Ec,0) times #f(defl.I0/1e11,6) times 10^11 approx #sci(defl.B0,5,15,"N·mm²") \
  B_(c r) &= E_c I_(c r) = #f(mat.Ec,0) times #f(defl.I/1e10,5) times 10^10 approx #sci(defl.Bcr,5,15,"N·mm²") \
  r &= min(1, (M_(c r)/M_s)^2) = min(1, (#f(defl.Mcr,2)/#f(load.Ms,2))^2) #result(defl.r,5) $
$ B &= B_0 / (r + (1 - r) B_0 / B_(c r)) \
    &= (#f(defl.B0/1e15,5) times 10^15) / (#f(defl.r,5) + #f(defl.one_minus_r,5) times #f(defl.B0/1e15,5)/#f(defl.Bcr/1e15,5)) approx #sci(defl.B,5,15,"N·mm²") $

#sub("2　跨中长期挠度") <deflection>

按 JTG 3362—2018 第 6.5.3、6.5.5 条，以等效均布荷载计算，#info.concrete 长期增长系数取 $eta_theta = #f(defl.eta,2)$。
$ w_l &= (5 M_s L^2 eta_theta)/(48 B) = (5 times #f(load.Ms,2) times 10^6 times #geo.L^2 times #f(defl.eta,2))/(48 times #f(defl.B/1e15,5) times 10^15) #result(defl.wl,3,unit:"mm") \
  w_G &= w_l M_(G k)/M_s = #f(defl.wl,3) times #f(load.G,2)/#f(load.Ms,2) #result(defl.wg,3,unit:"mm") \
  w_Q &= w_l - w_G = #f(defl.wl,3) - #f(defl.wg,3) #result(defl.wq,3,unit:"mm") #cmp(defl.wq,defl.limit) L/#coef.deflection_divisor #result(defl.limit,3,unit:"mm") $
#note[扣除恒载后，活载长期挠度 #q(defl.wq,2,"mm")，#pass-text(checks.deflection)限值要求。]

#sub("3　预拱度")

总挠度 $w_l #result(defl.wl,3,unit:"mm") #cmp(defl.wl,defl.threshold) L/#coef.camber_divisor #result(defl.threshold,2,unit:"mm")$，#if defl.need [需设预拱度。]else [无需设预拱度。]
#if defl.need [
$ f_0 = w_G + #f(coef.camber_live,1) w_Q = #f(defl.wg,3) + #f(coef.camber_live,1) times #f(defl.wq,3) #result(defl.cam,3,unit:"mm") $
跨中取 $f_"取" = #q(defl.adopt,1,"mm")$。沿全跨按二次抛物线分配，$u$ 与 $f(u)$ 均以 mm 计。
$ f(u) &= (4 f_"取" u (L - u))/L^2 = (4 times #f(defl.adopt,1) times u (#geo.L - u))/#geo.L^2 \
  f(L/4) &= #f(defl.quarter_factor,2) f_"取" = #f(defl.quarter_factor,2) times #f(defl.adopt,1) #result(defl.quarter_factor*defl.adopt,1,unit:"mm") $
]
#art("08-camber",if defl.need {"图 9　预拱度沿跨径按二次抛物线布置（mm）"}else{"图 9　预拱度（mm）"},w:97%)
#if defl.need [
#note[支点取零，四分点取 #q(defl.quarter,1,"mm")，跨中取 #q(defl.adopt,1,"mm")。]
]else[#note[全跨预拱度取零。]]

#pagebreak()
#head("7　一片主梁材料数量")

#sub("7.1　钢筋展开长度（mm）")

按钢筋中心线计算单根长度，N1、N2 分别记为 $L_1$、$L_2$。两者的底直段与竖肢尺寸相同。
$ l_"底" &= L + 2 e_"端" = #geo.L + 2 times #f(calc.abs(bar.endxc),0) = #q(bar.zerox,0,"mm") \
  l_"竖" &= y_"圆心" - y_"上端" = #f(bar.endyc,1) - #f(bar.endtop,1) = #q(bar.endleg,1,"mm") $
$ L_1 &= l_"底" + 2 l_"竖" + pi R_1 = #f(bar.zerox,0) + 2 times #f(bar.endleg,1) + pi times #f(bar.r1,1) #result(bars.at(0).length,2,unit:"mm") \
  L_2 &= l_"底" + 2 l_"竖" + pi R_2 = #f(bar.zerox,0) + 2 times #f(bar.endleg,1) + pi times #f(bar.r2,0) #result(bars.at(1).length,2,unit:"mm") $

N3～N8 的弯曲半径 $R = #f(coef.bend_factor,1) d$。每端的切线扣长、斜直段长和两段圆弧总长分别为
$ l_t = R tan 22.5 degree, quad l_s = sqrt(2) Delta h - 2 l_t, quad l_a = (pi R)/2 $
$ L_i &= L - 2 (B_i + l_t) + 2 (#f(bar.tail,0) + l_s + l_a), quad i = 3, 4, 5, 6 \
  L_7 &= #f(n7.legs,0) + l_s + l_a + #f(n7.straight,0), quad L_8 = #f(n8.legs,0) + l_s + l_a + #f(n8.straight,0) $
弯起筋以 N3 为例，$l_t = #f(n3.R,0) tan 22.5 degree #result(n3.cut,4,unit:"mm")$，$l_s = sqrt(2) times #f(n3.D,1) - 2 times #f(n3.cut,4) #result(n3.oblique,3,unit:"mm")$，$l_a = pi times #f(n3.R,0) slash 2 #result(n3.arcs,3,unit:"mm")$。双肢 U 形箍筋 N10 的中心线高、宽分别为 #q(bar.stH,1,"mm")、#q(bar.stW,0,"mm")，弯曲半径 $R_(10) = #q(bar.stR,0,"mm")$，每端钩尾长 $l_"钩" = #q(bar.hook_tail,0,"mm")$。
$ L_3 &= #geo.L - 2 times (#f(n3.low,0) + #f(n3.cut,4)) + 2 times (#f(n3.legs,0) + #f(n3.oblique,3) + #f(n3.arcs,3)) #result(n3.length,2,unit:"mm") \
  L_(10) &= 2 (h_"箍" - 2 R_(10)) + (b_"箍" - 2 R_(10)) + 2.5 pi R_(10) + 2 l_"钩" \
         &= 2 times #f(bar.stH - 2*bar.stR,1) + #f(bar.stW - 2*bar.stR,0) + 2.5 times pi times #f(bar.stR,0) + 2 times #f(bar.hook_tail,0) #result(bars.at(9).length,2,unit:"mm") $

#sub("7.2　钢筋净量")

钢筋密度取 $rho_"钢" = #q(mat.density,0,"kg/m³")$，直径 $d$ 和单长 $L_i$ 均以 mm 计。根数 $n_i$ 及单长见配筋图 S-01。按 $m_i = (n_i L_i g_d)/1000$ 计算每个编号的总质量。以 N3 为例，
$ g_d &= rho_"钢" (pi d^2)/4 times 10^(-6) = #f(mat.density,0) times (pi times #f(bar.d,0)^2)/4 times 10^(-6) #result(bars.at(2).unit,6,unit:"kg/m") \
  m_3 &= (n_3 L_3 g_d)/1000 = (#bars.at(2).num times #f(bars.at(2).length,2) times #f(bars.at(2).unit,6))/1000 #result(bars.at(2).kg,2,unit:"kg") $
#tab((1.22fr,.92fr,.98fr,1.52fr,.98fr),(
 ("钢筋级别","直径 / mm","总长 / m","单位质量 / (kg/m)","质量 / kg"),
 ..amount.at("分规格").map(r=>(r.mat,str(r.d),fmt(r.lm,n:3),fmt(r.unit,n:6),fmt(r.kg)))
),al:(center,right,right,right,right),pad:3.9pt)

#let kg=amount.at("分级质量kg")
#tab((1fr,1fr,1fr,1.2fr),(
 (info.main+" / kg",info.tie+" / kg","合计 / kg","折合含钢量 / (kg/m³)"),
 (fmt(kg.at(info.main)),fmt(kg.at(info.tie)),fmt(amount.at("总kg")),fmt(amount.at("含钢量")))
),accent-row:1,pad:5.0pt)

#sub("7.3　混凝土体积")

$ V_"混凝土" &= A L_0 = [b h + (b_i - b) h'_f] L_0 \
  &= [#f(geo.b/1000,2) times #f(geo.h/1000,2) + (#f(geo.bi/1000,2) - #f(geo.b/1000,2)) times (#f(geo.edge/1000,2) + #f(geo.root/1000,2))/2] times #f(geo.L0/1000,2) = #q(amount.at("混凝土m3"),5,"m³") $
#note[单片梁净用 #info.concrete 混凝土 #q(amount.at("混凝土m3"),5,"m³")、钢筋 #q(amount.at("总kg"),2,"kg")，不含横隔梁、湿接缝、接长增量及损耗。]

#pagebreak()
#head("8　设计总结与参考文献")
#set par(leading:7.2pt,spacing:5.8pt)
#show heading.where(level:2): it => block(above:10.5pt,below:6.5pt)[#sans(it.body,sz:12pt,b:true,color:accent)]

#sub("8.1　设计总结")

#if test!=none [试配 #steel-spec(test.bars,d:test.d) 时，跨中抗弯承载力 #q(test.Mu,2,"kN·m") 满足要求，但跨中裂缝宽度 #q(test.w,4,"mm") 超过 #q(coef.crack_max,2,"mm") 的限值。]最终采用 #full，按#stack 布置，其中 #through 通至支座。#if gap>0 [N5 与 N6 之间原有 #q(gap,1,"mm") 空段，增设 N8 后相邻斜段均有搭叠。]else[相邻斜段最小搭叠量为 #q(checks.overlap.value,1,"mm")。]

// 汇总沿用正文的控制截面和判定值。节号直接链接到对应计算页。
#let summary-row(name,location,test,actual,limit,section,target) = (
  name,location,
  if test.limit==0 {[余量 $#q(test.value,actual,test.unit) #cmp(test.value,0) 0$]}
  else {[$#q(test.value,actual,test.unit) #cmp(test.value,test.limit) #q(test.limit,limit,test.unit)$]},
  pass-text(test),link(target,sans(section,sz:9.2pt,color:accent))
)
#cap("主要验算结论（按题设参数）")
#tab((1.36fr,1.45fr,2.22fr,.5fr,.46fr),(
 ("验算项目","控制位置或工况","数值比较","结论","详见"),
 summary-row("正截面抗弯","跨中",checks.flex,2,2,"2.2",<flexure>),
 summary-row("斜截面抗弯",ctrl.weakest.id+" 下切点",checks.reserve,2,0,"3.4",<bends>),
 summary-row("斜截面抗剪",shear-pos,checks.inclined,2,0,"3.5",<shear>),
 summary-row("起吊混凝土压应力",lift-loc("sc"),checks.concrete,2,2,"4.2",<lifting>),
 summary-row("起吊钢筋拉应力",lift-loc("sb")+if lift-loc("sb")=="吊点" {" N13"}else{" N1"},checks.steel,2,0,"4.2",<lifting>),
 summary-row("腹板主拉应力","起吊时取上界",checks.tension,3,2,"4.2",<lifting-shear>),
 ..(if ctrl.tie_check {(summary-row("起吊箍筋抗剪","一般区箍距",checks.tie_stress,3,3,"4.2",<lifting-shear>),)}else{()}),
 summary-row("最大裂缝宽度",[$c = #q(load.cover,1,"mm")$（外径）],checks.crack,5,2,"5.3",<cracking>),
 summary-row("裂缝宽度对照",[$c = #q(load.nominal,1,"mm")$（公称）],checks.nominal,5,2,"5.3",<cracking>),
 summary-row("活载长期挠度","跨中",checks.deflection,2,2,"6.2",<deflection>),
),pad:4.6pt,sz:9.35pt)
按题设参数，主梁正、斜截面承载力、起吊阶段整体应力、裂缝宽度及活载长期挠度均满足本计算书采用的验算条件。最大裂缝宽度由 #(crack-pos)控制。#if defl.need [跨中总挠度超过 $L slash #coef.camber_divisor$，需设预拱度。跨中取 #q(defl.adopt,1,"mm")，四分点取 #q(defl.quarter,1,"mm")，支点取零。]else[全跨无需设预拱度。]

#sub("8.2　题设条件说明")

#note(hot:true)[本题按指定参数计算，仅供课程设计。#(info.env)类环境、#info.life 年上部梁的最低混凝土等级为 #coef.min_grade，题设为 #info.concrete。最外层保护层按工厂预制暂取 #q(load.cover_min,0,"mm")，不能据此判定耐久性合格。]

#if ctrl.short_edge [题给翼缘端厚 #q(geo.edge,0,"mm") 低于一般预制 T 梁的 #q(coef.edge_min,0,"mm") 要求。]标准跨径 #q(geo.standard,0,"m")#if ctrl.higher_grade [ 按中桥对应一级]#if ctrl.long_span [，超过普通装配式钢筋混凝土 T 梁建议跨径 #q(coef.ordinary_span,0,"m")]。主算仍按题定#info.grade。
#mini[依据　JTG 3362—2018 表 4.5.3、表 9.1.1、第 4.1.4、9.3.2 条及 JTG D60—2015 表 1.0.5、表 4.1.5-1。]

吊点取距梁端 #q(hoist.lift,0,"mm")，使 N3 上直段全程位于受压区，N7（每端 #steel-spec(2,d:n7.diameter)）按受拉端 #f(coef.low_leg,0)d 构造且与邻筋三维无干涉。吊点负弯矩换算截面保守仅计 N9；起吊验算仅适用主梁整体受力，未验算吊点局部承压与冲切、吊具锚固、侧向稳定及异径侧焊工艺。

#sub("8.3　参考文献")

#set enum(numbering:"[1]",indent:0pt,body-indent:.7em,spacing:5.0pt,tight:false)
#block[
 #set text(size:10.1pt)
 #set par(leading:5.8pt)
 + 中华人民共和国交通运输部. #link(code1)[公路钢筋混凝土及预应力混凝土桥涵设计规范（JTG 3362—2018）]. 北京，人民交通出版社，2018.
 + 中华人民共和国交通运输部. #link(code2)[公路桥涵设计通用规范（JTG D60—2015）]. 北京，人民交通出版社，2015.
 + 中华人民共和国交通运输部. 公路工程技术标准（JTG B01—2014）. 北京，人民交通出版社，2014.
 + 中华人民共和国交通运输部. #link(code3)[公路桥涵施工技术规范（JTG/T 3650—2020）]. 北京，人民交通出版社，2020.
 + 国家市场监督管理总局，国家标准化管理委员会. 钢筋混凝土用钢 第 2 部分：热轧带肋钢筋#box[（GB 1499.2—2024）]. 北京，中国标准出版社，2024.
 + 叶见曙. 结构设计原理. 北京，人民交通出版社，2021.
 + #(info.school). #info.course 任务书、指导书、课件及例题.
]
