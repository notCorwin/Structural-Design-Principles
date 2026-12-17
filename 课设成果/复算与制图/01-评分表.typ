#import "参数.typ": info
#set document(title:info.course+" 评分表",author:info.name)
#set page(paper:"a4",margin:(x:18mm,top:16mm,bottom:13mm))
#set text(font:("Times New Roman","Songti SC","Source Han Sans"),lang:"zh",region:"CN",size:11pt,fill:black)
#set par(leading:6pt,justify:false)
#align(center,text(size:19pt,weight:"bold",tracking:1.8pt)[课程设计评分表])
#v(4.5mm)
#grid(columns:(1fr, 1fr),
  [学生学号　#underline[　#info.student　]], [学生姓名　#underline[　　#info.name　　]])
#v(3.2mm)
#let blank=([],[],[],[],[],[])
#set table(stroke:0.55pt,inset:(x:1.65mm,y:1.35mm),align:(x,y)=>if x==0 or y<=2 {center+horizon}else{left+horizon})
#block[
  #set text(size:10.2pt)
  #set par(leading:4pt)
  #table(
    columns:(23mm,1fr,1fr,1fr,1fr,1fr),
    rows:(17mm,10mm,9mm,22mm,7mm,35mm,7mm,23mm,7mm,26mm,7mm,12mm,48mm),
    table.cell(stroke:.85pt)[*设计题目*\ #text(size:9.5pt)[（参数）]],
    table.cell(colspan:5,align:left+horizon,stroke:.85pt,inset:(x:3mm,y:1mm))[
      #text(size:11pt)[*#info.shortTitle*]#h(4mm)#text(size:10pt)[参数序号 #info.group　 标准跨径 20 m]\
      安全等级#(info.grade)，#info.concrete 混凝土，#info.main 主筋，#info.tie 箍筋，#info.life 年，#(info.env)类环境
    ],
    [*考查内容*],[*优秀*],[*良好*],[*中等*],[*及格*],[*不及格*],
    table.cell(colspan:6)[请在相应等级栏画（√）],
    [完成设计\ 任务],[能圆满完成课题任务，在某方面有独特见解],[能较好完成课题任务],[能完成课题任务],[基本完成课题任务],[没有完成课题任务],
    ..blank,
    [设计书\ 说明书],[设计说明书概念清楚、内容完整、计算正确、层次分明，书写规范],[设计说明书完整、计算及论证基本正确，书写规范],[计算说明书内容基本完整、计算及论证无原则错误，书写规范],[计算说明书质量一般，无大的原则错误],[计算说明书有重大的原则错误],
    ..blank,
    [图纸],[图纸符合要求，质量高，优于规定要求],[图纸符合要求且质量较高，达到规定要求],[图纸质量一般，能达到规定要求],[图纸质量一般，基本能达到规定要求],[图纸不能达到规定要求],
    ..blank,
    [工作态度\ 及能力],[独立工作能力强，工作态度认真、作风严谨],[独立工作能力较强，工作态度认真、作风严谨],[有一定的独立工作能力，工作表现较好],[工作表现一般],[抄袭他人或找他人代做，概念不清，逻辑混乱],
    ..blank,
    [综合等级\ 或评分],table.cell(colspan:5)[],
    table.cell(colspan:6,align:left+top,inset:(x:3mm,y:2.6mm))[
      #text(size:11pt)[*指导教师评语*]
      #v(26mm)
      #align(right)[教师签名　#box(width:32mm,line(length:100%,stroke:.5pt))　　#h(11mm)年　　月　　日　]
    ]
  )
]
