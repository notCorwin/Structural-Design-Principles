#import "版式.typ": *
#set document(title:"钢筋混凝土简支 T 梁主梁设计 | 设计计算书",author:"万崇文",description:"长沙理工大学 结构设计原理课程设计 B，第 2 组，手写精简版")
#show: layout
#align(center)[
 #v(10mm)
 #text(font:("Kaiti SC","Songti SC"),size:28pt,weight:"bold",tracking:4pt)[长沙理工大学]
 #v(7mm)
 #sans("土木与环境工程学院",sz:14pt,color:gray)
 #v(26mm)
 #text(size:28pt,tracking:6pt,weight:"bold")[课程设计计算书]
 #v(9mm)
 #line(length:87%,stroke:.95pt+accent)
 #v(6mm)
 #sans("钢筋混凝土简支 T 梁主梁设计",sz:18pt,b:true,color:accent)
 #v(4mm)
 #sans("结构设计原理课程设计 B　　标准跨径 20 m　　参数序号 2",sz:10.6pt,color:gray)
 #v(23mm)
 #block(width:122mm)[
   #row("学生姓名","万崇文")
   #v(4mm)
   #row("学　　号","202401150107")
   #v(4mm)
   #row("专　　业","道路桥梁与渡河工程")
   #v(4mm)
   #row("班　　级","道桥渡 2401 班")
   #v(4mm)
   #row("指导教师","罗颖")
 ]
 #v(1fr)
 #text(size:13pt)[二〇二六年十二月]
 #v(4mm)
 #sans("手写精简版　　仅供课程设计",sz:9.8pt,color:gray)
 #v(6mm)
]
#pagebreak()
#head("目录")
#entry("课程设计任务书","Ⅰ—Ⅳ",<task>,primary:true)
#entry("课程设计指导书","Ⅴ—Ⅵ",<guide>,primary:true)
#v(3mm)
#let item(title,num,target,main:false)={
 entry(title,num,target,primary:main)
 v(2.25mm)
}
#item("1　设计资料与作用效应组合","1",<brief1>,main:true)
#v(1.5mm)
#item("2.1　正截面设计与纵筋布置","2",<brief2>,main:true)
#item("2.2　正截面复核与构造钢筋","3",<brief3>,main:false)
#v(1.5mm)
#item("3.1　剪力分配与箍筋设计","4",<brief4>,main:true)
#item("3.2　弯起钢筋与专设斜筋","5",<brief5>,main:false)
#item("3.3　弯矩包络与抵抗弯矩","6",<brief6>,main:false)
#item("3.4　弯起位置与斜截面抗弯","7",<brief7>,main:false)
#item("3.5　斜截面抗剪复核","8",<brief8>,main:false)
#v(1.5mm)
#item("4.1　吊装内力与跨中换算截面","9",<brief9>,main:true)
#item("4.2　施工阶段应力验算","10",<brief10>,main:false)
#item("5　最大裂缝宽度验算","11",<brief11>,main:true)
#v(1.5mm)
#item("6.1　挠度计算的截面特性","12",<brief12>,main:true)
#item("6.2　主梁挠度与预拱度","13",<brief13>,main:false)
#item("7　一片主梁材料数量","14",<brief14>,main:true)
#item("8　设计总结与参考文献","15",<brief15>,main:true)
#v(1fr)
#mini[手写成册后按实际页码填写目录。计算草图用铅笔绘制，弯矩图另绘于 4 开米格纸。]
#include "前置资料.typ"

#import "参数.typ": *
#let fmt(x,n:2)=value(x,nd:n)
#set text(size:11.8pt)
#show math.equation: set text(size:12.05pt)
#let F=data.at("正截面")
#let V=data.at("斜截面")
#let B=data.at("弯筋")
#let main=B.filter(r=>r.layer>0)
#let W=data.at("裂缝")
#let bars=data.at("钢筋")
#set par(leading:8.4pt,spacing:8pt)
#show math.equation.where(block:true): set block(above:8pt,below:8pt)

#pagebreak()
#head("1　设计资料与作用效应组合") <brief1>

第 2 组，20 m 简支 T 形内梁，工厂预制，焊接骨架。二级，$gamma_0=1.0$，Ⅱ类环境，100 年。预制长 19.96 m，计算跨径 19.60 m，支座外伸 $(19960-19600)/2=180$ mm。
#art("01-geometry","图 1　主梁截面及左半跨坐标（mm）",w:76%)
#tab((30mm,1fr,1fr,1fr),(
 ("材料","标准值 / MPa","设计值 / MPa","弹性模量 / MPa"),
 ("C35 混凝土",[$f_(c k)=23.4$，$f_(t k)=2.20$],[$f_(c d)=16.1$，$f_(t d)=1.52$],[$3.15 times 10^4$]),
 ("HRB400",[$f_(s k)=400$],[$f_(s d)=330$],[$2.00 times 10^5$]),
 ("HPB300",[$f_(s k)=300$],[$f_(s v)=250$],[$2.10 times 10^5$])
),pad:6.3pt,sz:9.3pt)

#sub("1.1　跨中弯矩与剪力")

#tab((1.75fr,1.05fr,1.35fr,1.35fr,1.05fr),(
  ("作用","永久作用","汽车计冲击","汽车不计冲击","人群"),
  ("跨中弯矩 / (kN·m)","1132.83","963.47","808.60","139.25")
),pad:7pt)
支点、跨中剪力设计值分别为 489.25、131.81 kN。

#sub("1.2　基本组合、频遇组合与准永久组合")

按 JTG D60—2015 第 4.1.5、4.1.6 条，基本组合计冲击，后两项不计冲击。
$ M_d &= gamma_0 (1.2 M_(G k) + 1.4 M_(Q 1 k)^"+" + 0.75 times 1.4 M_(Q 2 k)) \
    &= 1.0 times (1.2 times 1132.83 + 1.4 times 963.47 + 1.05 times 139.25) \
    &= 1359.396 + 1348.858 + 146.2125 = 2854.4665 " kN·m"。 $
$ M_s &=1132.83+0.7 times 808.60+0.4 times 139.25 = 1754.55 " kN·m"。 \
  M_l &=1132.83+0.4 times 808.60+0.4 times 139.25 = 1511.97 " kN·m"。 $

#sub("1.3　半跨内力包络")

自支座向跨中量 $u$（mm），弯矩按抛物线、剪力按直线变化。
$ M(u)=2854.4665 lambda(u), quad V(u)=489.25-357.44 u/9800。 $
$ lambda(u)=1-(1-u/9800)^2, quad 0<=u<=9800。 $

#pagebreak()
#head("2.1　正截面设计与纵筋布置") <brief2>

#sub("1　有效翼缘宽度")

按 JTG 3362—2018 第 4.3.3 条，$b_h=0$，$h'_f=(80+160)/2=120$ mm。
$ b'_f &= min(L/3, b_i, b + 2b_h + 12h'_f) \
      &= min(6533.33,2100,200+12 times 120)=1640 " mm"。 $

#sub("2　截面类型及所需钢筋面积")

暂按工厂预制取最外层保护层 25 mm，初估
$ a_s^((0)) = 25+8+0.07 times 1500=138 " mm", quad h_0^((0))=1500-138=1362 " mm"。 $
$ M_f=16.1 times 1640 times 120 times (1362-60) times 10^(-6)=4125.36 " kN·m"。 $
$M_d=2854.47$ kN·m $<M_f$，属第一类 T 形截面。
$ M_d = f_(c d) b'_f x (h_0 - x/2), quad f_(s d) A_s = f_(c d) b'_f x。 $
$ x = 1362-sqrt(1362^2 - (2 times 2854.4665 times 10^6)/(16.1 times 1640))=81.832 " mm"。 $
$ A_(s,"需") = (16.1 times 1640 times 81.8323)/330 = 6547.58 " mm²"。 $

#sub("3　实配 12Φ28，两列六层")

#art("02-section","图 2　跨中下部钢筋布置（mm）",w:85%)
$ A_s=12 times (pi times 28^2)/4=7389.03 " mm²"。 $
$ a_s=(50+81.6+113.2+144.8+176.4+208)/6=129 " mm"。 $
$ h_0=1500-129=1371 " mm"。 $

#pagebreak()
#head("2.2　正截面复核与构造钢筋") <brief3>

#sub("1　保护层与净距")

主筋外径取 31.6 mm。底部 $50-31.6/2-8=26.2$ mm，侧面 $100-71-3=26$ mm，均大于 25 mm。
$ s_n=88-31.6=56.4 " mm" > max(40,1.25 times 28)=40 " mm"。 $

#sub("2　跨中抗弯承载力")

$ f_(s d) A_s=2438.38 " kN" < f_(c d) b'_f h'_f=3168.48 " kN"。 $
$ x = (330 times 7389.026)/(16.1 times 1640)=92.35 " mm" < 120 " mm"。 $
$ xi = x/h_0 = 0.0674 < xi_b = 0.53。 $
$ M_u = 330 times 7389.026 times (1371-92.349/2) times 10^(-6)=3230.43 " kN·m"。 $
#note[$M_u=3230.43>M_d=2854.47$ kN·m，跨中抗弯满足要求。]

#sub("3　最小配筋率")

$ rho_min = max(45 f_(t d)/f_(s d),0.20)% = max(45 times 1.52/330,0.20)% = 0.2073%。 $
$ rho_("跨中") = 7389.03/(200 times 1371) times 100% = 2.6948%。 $
支座保留 4Φ28，$h_0=1500-(50+81.6)/2=1434.2$ mm。
$ rho_("支点")=2463.01/(200 times 1434.2) times 100%=0.8587%>rho_min。 $

#sub("4　腹板与翼板构造")

$ A_("侧") = (0.001 tilde.op 0.002)b h = 300 tilde.op 600 " mm²"。 $
腹板每侧 8φ6，合计 452.39 mm²。支点每侧另加 2φ6，合计 565.49 mm²。架立筋 2Φ25，翼板横筋 Φ10＠200，纵筋每侧 7Φ8。

翼板每侧超宽 $(2100-1640)/2=230$ mm，内缘厚 99.37 mm。
$ A_("需") = 0.004 times 230 times (80+99.37)/2=82.51 " mm²"。 $
$ A_("实") =2 times pi times 8^2/4=100.53 " mm²" >82.51 " mm²"。 $
#mini[翼板仅按构造配筋。题设未给局部轮载及接缝条件。]

#pagebreak()
#head("3.1　剪力分配与箍筋设计") <brief4>

#sub("1　截面尺寸及配箍区段")

按 JTG 3362—2018 第 5.2.11～5.2.13 条，取最小有效高度 1371 mm。
$ V_max = 0.51 times 10^(-3) sqrt(35) times 200 times 1371 = 827.32 " kN" > 489.25 " kN"。 $
$ V_("限") = 0.50 times 10^(-3) times 1.52 times 200 times 1371 = 208.392 " kN"。 $
令 $V(u_c)=V_("限")$，得
$ u_c=9800 times (489.25-208.392)/(489.25-131.81)=7700.34 " mm"。 $
距跨中 $9800-7700.34=2099.66$ mm 内可按构造配箍。

#sub("2　距支点 h/2 处的剪力分配")

梁端外伸仅 180 mm，首排斜筋锚固空间有限。加密箍筋，混凝土与箍筋合担 95%。
$ V' = 489.25 - 357.44 times 750/9800 = 461.895 " kN"。 $
$ V'_(c s) = 0.95 V' = 438.80 " kN", quad V'_(s b) = 0.05 V' = 23.09 " kN"。 $
#art("03-shear","图 3　剪力包络与分配（阴影为斜筋分担部分）",w:80%)

#sub("3　双肢 φ8 箍筋")

$A_(s v)=2 times pi times 8^2/4=100.53$ mm²，$P=100 A_s/(b h_0)=0.8587$，$xi=0.95$。
$ s_v &= (0.2 times 10^(-6) alpha_1^2 alpha_3^2 (2+0.6P) sqrt(f_(c u,k)) A_(s v) f_(s v) b h_0^2)/(xi gamma_0 V')^2 \
 &= (0.2 times 10^(-6) times 1.1^2 (2+0.6 times 0.85867) sqrt(35) times 100.531 times 250 times 200 times 1434.2^2)/(0.95 times 461.895)^2 \
 &= 193.37 " mm"。 $
梁端至支座内侧 1550 mm 取 100 mm，其余取 150 mm。
$ rho_(s v,"疏")=100.53/(200 times 150)=0.3351% > 0.14%。 $
首箍距端面 30 mm。$30+17 times 100+55 times 150=9980$ mm，全梁 $2(17+55)+1=145$ 道。

#pagebreak()
#head("3.2　弯起钢筋与专设斜筋") <brief5>

#sub("1　各排面积")

首排取 $u=750$ mm，后排取前排下折点。$V_(s b,i)=max(0,V(u)-438.8002)$ kN。
$ A_(s b,i)=V_(s b,i)/(0.75 times 10^(-3) times 330 sin 45 degree)。 $
#tab((.85fr,1.25fr,1.1fr,1.25fr,1fr,1.33fr),(
 ("钢筋","读数 u / mm","剪力 / kN","所需 / mm²","配置","实配 / mm²"),
 ..data.at("剪力分配").map(r=>(r.id,fmt(r.read,n:1),fmt(r.V,n:3),fmt(r.need),if r.have < 200 {"2Φ10"}else{"2Φ28"},fmt(r.have)))
),al:(center,right,right,right,center,right),pad:4.45pt)

#sub("2　弯起位置")

#art("04-bend","图 4　上折点 U、梁轴交点 C、下折点 B 与下切点 T",w:76%)
$ Delta h=y_b-y_t, quad U=B-Delta h, quad C=U+(750-y_t)。 $
以 N3 为例，距底 $50+2 times 31.6=113.2$ mm，上直段距顶 $67.6+14.2+15.8=97.6$ mm。
$ Delta h=1500-113.2-97.6=1289.2 " mm"。 $
$ U=1720-1289.2=430.8 " mm", quad C=430.8+750-97.6=1083.2 " mm"。 $
#cap("左半跨定位与相邻斜段搭叠量（mm）")
#tab((.85fr,1fr,1fr,1.14fr,1.1fr,1.1fr,1.1fr,1fr),(
  ("编号",[$y_t$],[$y_b$],[$Delta h$],[$U$],[$C$],[$B$],"搭叠量"),
  ..B.enumerate().map(k=>{let i=k.at(0);let r=k.at(1);
   (r.id,fmt(r.ytop,n:1),fmt(r.y,n:1),fmt(r.D,n:1),fmt(r.up,n:1),fmt(r.cross,n:1),fmt(r.low,n:1),
   if i==0 {"—"}else{fmt(B.at(i - 1).low - r.up,n:1)})})
),pad:5.35pt,al:(center,right,right,right,right,right,right,right))
#note[搭叠量为前排 $B$ 减本排 $U$。N5、N6 间空段为 $4355.6-3800=555.6$ mm，增设 N8 后各排均有搭叠。]

#pagebreak()
#head("3.3　弯矩包络与抵抗弯矩") <brief6>

#sub("1　分段抗弯承载力")

设水平主筋共 $k$ 层，每层 2Φ28。令 $M(u_k)=M_(u k)$，求理论交点。
$ A_(s k)=k times 1231.504, quad h_(0k)=1500-[50+15.8(k-1)]。 $
$ x_k=(330 A_(s k))/(16.1 times 1640), quad M_(u k)=330 A_(s k) (h_(0k)-x_k/2) times 10^(-6)。 $
$ u_k = 9800(1-sqrt(1-M_(u k)/2854.4665))。 $
#tab((.95fr,1.18fr,1.03fr,.85fr,1.2fr,1.2fr,1.12fr),(
 ("主筋", "面积 / mm²", "有效高 / mm", "x / mm","承载力 / kN·m","增量 / kN·m","交点 / mm"),
 ..F.values().enumerate().map(p=>{let r=p.at(1);let j=p.at(0);
   (str(2*r.k)+"Φ28",fmt(r.As),fmt(r.h0,n:1),fmt(r.x),fmt(r.Mu),
   if j==0 {"—"}else{fmt(r.Mu - F.values().at(j - 1).Mu)},if r.inter==none {"无交点"}else{fmt(r.inter)})})
),sz:9.1pt,pad:6pt,al:(center,right,right,right,right,right,right))

#sub("2　弯起钢筋与抗力对应关系")

各排从梁轴交点 $C$ 处的前一级抗力连至下折点 $B$ 处的本级抗力。N7、N8 仅作斜筋。
#include "半跨简图.typ"
#cap("图 5　左半跨弯起布置、弯矩包络及抵抗弯矩（详见 M-01）")
#note[跨中抗力 3230.43 kN·m 大于包络峰值 2854.47 kN·m，故 12Φ28 对应的水平线无交点。]

#pagebreak()
#head("3.4　弯起位置与斜截面抗弯") <brief7>

#sub("1　充分利用点和不需要点")

按第 9.3.10 条，弯起点距充分利用点至少 $h_0/2$，梁轴交点在不需要点靠支座侧。
$ s_1=u_k-B_k >= h_(0k)/2, quad u_(k-1)-C_k >= 0。 $
#let bc=data.at("弯点检查")
#cap("各排纵筋弯起位置（mm）")
#tab((.73fr,1.16fr,1.13fr,.92fr,1.1fr,1.08fr,1.12fr),(
 ("编号","不需要点","充分利用点","下折点 B",[$s_1$],[$h_0/2$],"轴交点外移"),
 ..bc.enumerate().map(p=>{let r=p.at(1);let i=main.at(p.at(0));
 (r.id,fmt(r.un),if r.uf==none {"—"}else{fmt(r.uf)},fmt(i.low,n:1),if r.uf==none {"—"}else{fmt(r.s1)},fmt(r.half,n:1),fmt(r.outside))})
),al:(center,right,right,right,right,right,right),pad:6pt)
N3 的 $s_1=3570.72-1720=1850.72>709.2$ mm。N6 无充分利用点，取跨中作参照，$9800-5550=4250>685.5$ mm。

#sub("2　下切点抗弯复核")

取 $T=B+294 tan 22.5 degree=B+121.78$ mm，切点前仅计上一级水平主筋。
#cap("下切点处的抗弯余量（长度 mm，弯矩 kN·m）")
#tab((.8fr,1fr,1.2fr,1.16fr,1fr,1fr),(
 ("编号","切点 T","扣圆弧后净余¹","前一级抗力","M(T)","抗弯余量"),
 ..bc.enumerate().map(p=>{let r=p.at(1);let i=main.at(p.at(0));let f=F.at(str(i.layer - 1)).Mu;
 (r.id,fmt(i.tang),fmt(r.arc_clear),fmt(f),fmt(f - r.reserve),fmt(r.reserve))})
),al:(center,right,right,right,right,right),pad:5.5pt)
#mini[¹ 净余为充分利用点至切点的距离减半个有效高度。N6 以跨中作参照。]
#note[各排弯起位置满足要求，最小抗弯余量 $1153.20-972.10=181.10$ kN·m。]

#sub("3　支座锚固及焊接")

#art("05-anchor","图 6　支座弯锚与首排斜筋（mm）",w:76%)
通长筋 $4/12>1/5$，最小内弯直径 $2 times 84-28=5d$。端面保护层 $180-127.6-15.8=36.6$ mm。N7、N8 上端焊至 N9，下端分别焊至 N2、N5。双面焊长 $5d$。

#pagebreak()
#head("3.5　斜截面抗剪复核") <brief8>

#sub("1　斜截面投影长度")

下端里程为 $s$，上端为 $t$，投影长度为 $C$。同里程读取弯矩和剪力。
$ m=(1000 M(t))/(V(t) h_(0)(t)), quad C=0.6 min(m,3) h_(0)(t), quad t=s+C。 $
距支点 750 mm 处，初取 $C=1434.2$ mm，$t=2184.2$ mm。迭代得
$ m=(1000 times 1588.92)/(369.81 times 1402.6)=3.063>3, quad C=0.6 times 3 times 1402.6=2524.68 " mm"。 $
#art("06-inclined","图 7　斜截面 AB 与 N7、N3、N4、N5 相交",w:72%)

#sub("2　抗剪承载力")

按较疏箍距 150 mm 计算。$P$ 取下端靠支座侧配筋百分率，上限为 2.5。
$ V_(c s) = 0.45 times 10^(-3) times 1.1 b h_0 sqrt((2+0.6 P) sqrt(35) rho_(s v) f_(s v))。 $
$ V_(s b) = 0.75 times 10^(-3) f_(s d) sum A_(s b) sin 45 degree, quad gamma_0 V(t) <= V_u = V_(c s) + V_(s b)。 $
$ V_(c s)=0.45 times 10^(-3) times 1.1 times 200 times 1402.6 sqrt((2+0.6 times 0.8587) sqrt(35) times 0.003351 times 250) $
$ =490.27 " kN", quad V_(s b)=0.75 times 10^(-3) times 330 times 3851.59 sin 45 degree=674.06 " kN"。 $
变箍处 $s=1550$ mm，$V_u=484.74+458.54=943.28>341.67$ kN。
#cap("八个控制截面（长度 mm，面积 mm²，剪力 kN）")
#let where=("h/2","N7","变箍","N3","N4","N5","N8","N6")
#tab((.85fr,.85fr,1fr,1fr,1fr,1fr,1fr,1fr,1fr),(
 ("起算处","s","C","t",[$sum A_(s b)$],[$V_(c s)$],[$V_(s b)$],[$V_u$],[$V(t)$]),
 ..V.enumerate().map(p=>{let r=p.at(1)
  (where.at(p.at(0)),fmt(r.s,n:1),fmt(r.C),fmt(r.t),fmt(r.Asb),fmt(r.Vcs),fmt(r.Vsb),fmt(r.Vu),fmt(r.V))})
),sz:9pt,pad:4.7pt,al:(center,right,right,right,right,right,right,right,right))
#note[各处均有 $V_u>V(t)$。题设未给同一布载的成对内力。另取 $h_0=1371$ mm、$P=0.8587$，不计斜筋，端部 $V_(c s)>=586.92>489.25$ kN，一般区 $V_(c s)>=479.22>432.72$ kN。]

#pagebreak()
#head("4.1　吊装内力与跨中换算截面") <brief9>

#sub("1　吊装荷载")

按例 9-1 假定两吊点距梁端各 400 mm，起吊时达到 C35 设计取值。仅计预制梁自重，重度取 26 kN/m³，动力系数取 1.2。
$ A=0.20 times 1.50+(2.10-0.20) times (0.08+0.16)/2=0.528 " m²"。 $
$ g=26 times 0.528=13.728 " kN/m", quad G_1=13.728 times 19.96=274.011 " kN"。 $
$ q=1.2g=16.4736 " kN/m", quad R=q L_0/2=164.407 " kN"。 $
#art("07-lifting","图 8　起吊简图及弯矩图（尺寸 mm，弯矩 kN·m）",w:74%)

#sub("2　控制内力")

$ l=19.96-2 times 0.40=19.16 " m", quad M_("吊")=-q times 0.4^2/2=-1.318 " kN·m"。 $
$ M_("中")=q l^2/8+M_("吊")=754.626 " kN·m", quad V_("吊内")=q l/2=157.817 " kN"。 $

#sub("3　跨中开裂换算截面")

取 $b'_f=1640$ mm，$n=200000/31500=6.3492$，$n A_s=46914.45$ mm²。
$ b'_f x_1^2/2=n A_s (h_0-x_1) quad => quad x_1=252.92 " mm">120 " mm"。 $
$ b x_0^2/2+(b'_f-b)h'_f dot (x_0-h'_f/2)=n A_s dot (h_0-x_0)。 $
$ a=(46914.45+1440 times 120)/200=1098.572 " mm"。 $
$ b_1=(2 times 46914.45 times 1371+1440 times 120^2)/200=746877.11 " mm²"。 $
$ x_0=sqrt(a^2+b_1)-a=299.190 " mm"。 $
$ I_(c r) &= (1640 x_0^3-1440(x_0-120)^3)/3+46914.45(1371-x_0)^2 \
 &= 6.57733 times 10^10 " mm⁴"。 $

#pagebreak()
#head("4.2　施工阶段应力验算") <brief10>

#sub("1　跨中上缘及最低排钢筋")

$ sigma_c=(754.626 times 10^6 times 299.190)/(6.57733 times 10^10)=3.43 " MPa" < 0.80 f_(c k)=18.72 " MPa"。 $
钢筋合力点 $sigma_s=n M(h_0-x_0)/I_(c r)=78.08$ MPa。最低排距梁顶 1450 mm。
$ sigma_(s 1)=(6.3492 times 754.626 times 10^6 (1450-299.190))/(6.57733 times 10^10)=83.83 " MPa"。 $
#note[最低排控制，$83.83<0.75 f_(s k)=300$ MPa。]

#sub("2　吊点负弯矩区")

#let neg=data.at("起吊负弯矩")
上部 N9 受拉，$A_s=981.75$ mm²，$h_0=1432.4$ mm。中性轴从梁底量起。
$ x_0=sqrt(((n A_s)/b)^2+(2 n A_s h_0)/b)-(n A_s)/b=269.26 " mm"。 $
$ I_(c r)=200 x_0^3/3+n A_s dot (1432.4-x_0)^2 =9.73446 times 10^9 " mm⁴"。 $
$ sigma_c=(1.317888 times 10^6 times 269.26)/I_(c r)=#fmt(neg.sc,n:4) " MPa" <18.72 " MPa"。 $
$ sigma_s=(6.3492 times 1.317888 times 10^6 (1432.4-269.26))/I_(c r)=#fmt(neg.ss,n:4) " MPa" <300 " MPa"。 $

#sub("3　正弯矩区分段复核")

令 $z=(u-220)/1000$ m，取 $M=M_("吊")+q z(l-z)/2$，验算下切点及跨中。
#let lifts=data.at("起吊正弯矩")
#cap("各段最不利正弯矩和应力（长度 mm，弯矩 kN·m，应力 MPa）")
#tab((.8fr,1fr,1fr,.97fr,1.15fr,.89fr,.89fr,1fr),(
 ("主筋","u","M",[$x_0$],"I / 10¹⁰ mm⁴","混凝土","筋合力点","最下层"),
 ..lifts.map(r=>(str(r.k*2)+"Φ28",fmt(r.t),fmt(r.M),fmt(r.x),fmt(r.I/1e10,n:4),fmt(r.sc),fmt(r.ss),fmt(r.sb)))
),pad:5pt,sz:8.8pt,al:(center,right,right,right,right,right,right,right),accent-row:5)

#sub("4　腹板主拉应力")

$ z_min = min(h_0-x_0/3)=1371-299.19/3=1271.27 " mm"。 $
$ sigma_(t p) <= (157.817 times 10^3)/(200 times 1271.27)=0.621 " MPa" < f_(t k)=2.20 " MPa"。 $
上界大于 $0.25 f_(t k)=0.55$ MPa，按箍筋承担全部剪应力复核。
$ tau_(s v)=(100.53 times 225)/(200 times 150)=0.754 " MPa" >0.621 " MPa"。 $

#pagebreak()
#head("5　最大裂缝宽度验算") <brief11>
#set par(leading:10.8pt,spacing:10pt)
#show math.equation.where(block:true): set block(above:11pt,below:11pt)

#sub("5.1　计算参数")

按 JTG 3362—2018 第 6.4.3 条，带肋钢筋受弯主梁取 $C_1=C_3=1.0$。
$ W_(c r)=C_1 C_2 C_3 (sigma_(s s))/E_s dot (c+d_e)/(0.36+1.7 rho_(t e))。 $
$ C_2=1+0.5 M_l/M_s=1+0.5 times 1511.97/1754.55=1.43087。 $
焊接骨架 $d_e=1.3 times 28=36.4$ mm。按主筋外径量取 $c=50-31.6/2=34.2$ mm。

#sub("5.2　跨中验算")

$ A_(t e)=2 a_s b=2 times 129 times 200=51600 " mm²"。 $
$ rho_(t e)=A_s/A_(t e)=7389.03/51600=0.1432>0.10, quad "按上限取 " 0.10。 $
$ sigma_(s s)=M_s/(0.87 A_s h_0)=(1754.55 times 10^6)/(0.87 times 7389.026 times 1371)=199.08 " MPa"。 $
$ W_(c r)=1.43087 times 199.077/200000 times (34.2+36.4)/(0.36+1.7 times 0.10)=0.18972 " mm"。 $

#sub("5.3　分段验算")

取各段下切点靠支座侧及跨中，$rho_(t e)$ 按 0.01～0.10 限幅。
#cap("各段裂缝宽度（长度 mm，弯矩 kN·m，应力 MPa）")
#tab((.83fr,.97fr,1fr,.96fr,.85fr,.97fr,1fr,1fr),(
("主筋","u",[$M_(s)(u)$],"面积 / mm²",[$rho$],[$sigma_(s s)$],"c = 34.2","c = 36.0"),
 ..W.map(r=>(str(2*r.k)+"Φ28",fmt(r.u),fmt(r.ms),fmt(r.Ate,n:0),fmt(r.rho,n:4),fmt(r.sig),fmt(r.w,n:5),fmt(r.nom,n:5)))
),pad:5.1pt,sz:8.85pt,al:(center,right,right,right,right,right,right,right),accent-row:5)
#mini[表中 ρ 为限幅前数值。末列按公称直径取保护层 $c=50-28/2=36$ mm。]
#note[跨中控制。按主筋外径和公称直径计算分别为 0.18972、0.19456 mm，均小于 0.20 mm。]

#pagebreak()
#head("6.1　挠度计算的截面特性") <brief12>

成桥后按全宽 2100 mm、等效翼厚 120 mm 计算。形心坐标自梁顶向下量。

#sub("1　全截面换算特性")

钢筋换算增量 $(n-1)A_s=39525.42$ mm²。
$ A_0=200 times 1500+1900 times 120+39525.42=567525.42 " mm²"。 $
$ y_0=(200 times 1500 times 750+1900 times 120 times 60+39525.42 times 1371)/567525.42=516.05 " mm"。 $
$ I_0 &= (200 times 1500^3)/12+200 times 1500(750-y_0)^2 \
 & quad + (1900 times 120^3)/12 + 1900 times 120(y_0-60)^2 \
 & quad +39525.42(1371-y_0)^2=1.49254 times 10^11 " mm⁴"。 $
$ W_0=I_0/(1500-y_0)=1.51688 times 10^8 " mm³"。 $
$ S_0=(2100 y_0^2-1900(y_0-120)^2)/2=1.30609 times 10^8 " mm³"。 $
$ gamma=(2 S_0)/W_0=1.72207。 $

#sub("2　开裂截面换算特性")

取 $n A_s=46914.45$ mm²。按矩形试算 $x_1=226.17>120$ mm，改按 T 形计算。
$ a=(46914.45+1900 times 120)/200=1374.572 " mm"。 $
$ b_1=(2 times 46914.45 times 1371+1900 times 120^2)/200=779997.11 " mm²"。 $
$ x=sqrt(a^2+b_1)-a=259.27 " mm"。 $
$ I_(c r)=(2100 x^3-1900(x-120)^3)/3+46914.45(1371-x)^2=6.84727 times 10^10 " mm⁴"。 $

#sub("3　开裂弯矩")

$ M_(c r) = gamma f_(t k) W_0 times 10^(-6) = 1.72207 times 2.20 times 151.688=574.68 " kN·m"。 $
#note[$M_s=1754.55>M_(c r)=574.68$ kN·m，按开裂构件计算等效刚度。]

#pagebreak()
#head("6.2　主梁挠度与预拱度") <brief13>

#sub("1　等效抗弯刚度")

$ B_0=0.95 E_c I_0=4.46642 times 10^15 " N·mm²"。 $
$ B_(c r)=E_c I_(c r)=2.15689 times 10^15 " N·mm²", quad r=(M_(c r)/M_s)^2=0.10728。 $
$ B=B_0/(r+(1-r)B_0/B_(c r))=(4.46642 times 10^15)/(0.10728+0.89272 times 4.46642/2.15689)=2.28357 times 10^15 " N·mm²"。 $

#sub("2　跨中长期挠度")

按等效均布荷载计算，C35 长期增长系数取 $eta_theta=1.60$。
$ w_l=5/48 (M_s L^2)/B eta_theta=5/48 times (1754.55 times 10^6 times 19600^2)/(2.28357 times 10^15) times 1.60=49.194 " mm"。 $
$ w_G=w_l times 1132.83/1754.55=31.762 " mm"。 $
$ w_Q=w_l-w_G=17.432 " mm" < L/600=32.667 " mm"。 $
#note[扣除恒载后，活载长期挠度 17.43 mm，满足限值要求。]

#sub("3　预拱度")

总挠度 $w_l=49.194$ mm $>L/1600=12.25$ mm，需设预拱度。
$ f_0=w_G+0.5w_Q=31.762+0.5 times 17.432=40.478 " mm"。 $
$ f(u)=4 times 40.5 times (u(19600-u))/19600^2。 $
#art("08-camber","图 9　预拱度沿跨径按二次抛物线布置（mm）",w:97%)
#note[支点取零，四分点取 $0.75 times 40.5 approx 30.4$ mm，跨中取 40.5 mm。]

#pagebreak()
#head("7　一片主梁材料数量") <brief14>

#sub("7.1　钢筋展开长度（mm）")

N1、N2 底直段长 $19600+2 times 12=19624$，竖肢长 $1334.4-81.8=1252.6$。
$ L_1=19624+2 times 1252.6+pi times 115.6=22492.37 " mm"。 $
$ L_2=19624+2 times 1252.6+pi times 84=22393.09 " mm"。 $
N3～N8 的弯曲半径 $R=10.5d$，切线扣长 $q=R tan 22.5 degree$。每端斜直段 $l_s=sqrt(2) Delta h-2q$，两段弧长之和 $l_a=pi R/2$。
$ L_("主弯")=19600-2(B+q)+2(280+l_s+l_a)。 $
$ L_("专设")=100+l_s+l_a+200。 $
$ L_(10)=2 times 1382.4+88+2.5 pi times 20+2 times 56=3121.88 " mm"。 $

#sub("7.2　钢筋净量")

单长 $L_i$ 以 mm 计。各钢筋的根数与单长见配筋图 S-01。
$ g_d=7850 times pi d^2/4 times 10^(-6) " kg/m", quad m_i=n_i L_i g_d / 1000。 $
$ m_("N3")=2 times 20.559364 times 4.833654=198.75 " kg"。 $
#tab((1.5fr,1fr,1fr,1fr,1fr),(
 ("钢筋级别","直径 / mm","总长 / m","kg/m","质量 / kg"),
 ..(("HRB400",28),("HRB400",25),("HRB400",10),("HRB400",8),("HPB300",8),("HPB300",6)).map(pair=>{
 let bytype=bars.filter(r=>r.mat==pair.at(0) and r.d==pair.at(1))
 let total(key)=bytype.map(r=>r.at(key)).sum()
 (pair.at(0),str(pair.at(1)),fmt(total("lm"),n:3),fmt(bytype.first().unit,n:4),fmt(total("kg")))
 })
),al:(center,right,right,right,right),pad:5pt)
#let amount=data.at("数量")
#let kg=amount.at("分级质量kg")
#tab((1fr,1fr,1fr,1.2fr),(
 ("HRB400 / kg","HPB300 / kg","合计 / kg","折合含钢量 / (kg/m³)"),
 (fmt(kg.HRB400),fmt(kg.HPB300),fmt(amount.at("总kg")),fmt(amount.at("总kg")/amount.at("混凝土m3")))
),accent-row:1,pad:6.2pt)

#sub("7.3　混凝土体积")

$ V_c=[0.20 times 1.50+2 times 0.95 times (0.08+0.16)/2] times 19.96=10.53888 " m³"。 $
#mini[按单片主梁净量计，不含横隔梁、湿接缝、接长增量及损耗。]

#pagebreak()
#head("8　设计总结与参考文献") <brief15>
#set par(leading:13pt,spacing:12pt)

#sub("8.1　设计总结")

本梁采用两列六层 12Φ28，保留 4Φ28 通过支座。试配 8Φ32 时，抗弯承载力已达到 2875.03 kN·m，但裂缝宽度为 0.2297 mm，超过限值。改用 12Φ28 后，裂缝宽度降至 0.18972 mm。

弯起位置还受相邻斜段衔接限制。N5 与 N6 之间有 555.6 mm 空段，增设 N8 后，原定弯起点可保持不变。

#sub("8.2　题设条件说明")

#note(hot:true)[本题按指定参数计算，仅供课程设计。Ⅱ类环境、100 年上部梁的最低混凝土等级为 C40，题设为 C35。最外层保护层按工厂预制暂取 25 mm，不能据此判定耐久性合格。]

题给翼缘端厚 80 mm 低于一般预制 T 梁的 100 mm 要求。标准跨径 20 m 按中桥对应一级，且超过普通装配式钢筋混凝土 T 梁建议跨径 16 m。主算仍按题定二级。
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
 + 长沙理工大学. 结构设计原理课程设计 B 任务书、指导书、课件及例题.
]

