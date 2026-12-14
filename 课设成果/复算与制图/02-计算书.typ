#import "版式.typ": *
#set document(title:"钢筋混凝土简支 T 梁主梁设计 | 设计计算书",author:"万崇文",description:"长沙理工大学 结构设计原理课程设计 B，第 2 组，手写参考稿")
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
 #sans("手写参考稿　　仅供课程设计",sz:9.8pt,color:gray)
 #v(6mm)
]
#pagebreak()
#head("目录")
#entry("课程设计任务书","Ⅰ—Ⅳ",<task>,primary:true)
#entry("课程设计指导书","Ⅴ—Ⅵ",<guide>,primary:true)
#entry("1　设计资料与计算约定","1",<part1>,primary:true)
#entry("2　作用效应组合与内力包络","2",<part2>,primary:true)
#entry("3　正截面强度设计与验算","3—5",<part3>,primary:true)
#entry("3.1　有效翼缘宽度与纵筋试配","3",<part3>)
#entry("3.2　焊接骨架与跨中承载力复核","4",<part32>)
#entry("3.3　腹板、翼板与构造钢筋","5",<part33>)
#entry("4　斜截面设计与全梁复核","6—13",<part4>,primary:true)
#entry("4.1　截面尺寸、剪力包络与分配","6",<part4>)
#entry("4.2　箍筋间距与弯起钢筋面积","7",<part42>)
#entry("4.3　弯起钢筋与焊接斜筋定位","8",<part43>)
#entry("4.4　支座弯锚与焊接构造","9",<part44>)
#entry("4.5　抵抗弯矩图与理论分界点","10",<part45>)
#entry("4.6　弯起位置与斜截面抗弯","11",<part46>)
#entry("4.7　斜截面投影长度与相交钢筋","12",<part47>)
#entry("4.8　八个控制截面的抗剪承载力","13",<part48>)
#entry("5　吊装施工阶段应力验算","14—16",<part5>,primary:true)
#entry("5.1　自重、吊点与施工内力","14",<part5>)
#entry("5.2　跨中换算截面与钢筋应力","15",<part52>)
#entry("5.3　吊点负弯矩、主拉应力及分段复核","16",<part53>)
#entry("6　最大裂缝宽度验算","17",<part6>,primary:true)
#entry("7　主梁挠度与预拱度","18—19",<part7>,primary:true)
#entry("8　钢筋展开长度与一片梁材料数量","20—21",<part8>,primary:true)
#entry("9　设计总结与参考文献","22",<part9>,primary:true)
#entry("附录 A　题设与规范差异、调整条件复核","23—24",<appa>,primary:true)
#entry("附录 B　米格纸放样坐标与图纸索引","25",<appb>,primary:true)
#v(1fr)
#mini[前置资料据课程发放内容重排。正文页码只对应本稿，手写成册时按实际页次填写目录。]

#include "前置资料.typ"
#include "正文.typ"

