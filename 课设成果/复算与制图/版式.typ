#import "参数.typ": info
// A4 版式。前置资料与正文分别编号，图示为矢量 PDF。
#let ink = rgb("15252e")
#let accent = rgb("174c64")
#let gray = rgb("4b606b")
#let rule = rgb("abbec6")
#let pale = rgb("eaf1f3")
#let warn = rgb("913827")
#let sf = ("Source Han Sans","PingFang SC","Arial")
#let bodyface = ("STIX Two Text","Songti SC","Source Han Sans")
#let sans(it,sz:11pt,b:false,color:ink) = text(font:sf,size:sz,weight:if b {"bold"}else{"regular"},fill:color,it)
#let layout(body) = {
 set page(paper:"a4",margin:(left:24mm,right:19mm,top:23mm,bottom:21mm),
  header-ascent:30%,footer-descent:24%,
  header:context {
    let p=here().page()
    if p>1 {
      let guide-p=query(<guide>).first().location().page()
      let body-p=query(<body>).first().location().page()
      let cat=if p == 2 {"目录"} else if p < guide-p {"课程设计任务书"} else if p < body-p {"课程设计指导书"} else {"设计计算书"}
      set text(font:sf,size:9pt,fill:gray)
      [#info.school　#info.course #h(1fr) #cat]
      v(2.25mm)
      line(length:100%,stroke:.55pt+rule)
    }
  },
  footer:context {
    let p=here().page()
    if p>1 {
      let task-p=query(<task>).first().location().page()
      let body-p=query(<body>).first().location().page()
      set text(font:sf,size:8.8pt,fill:gray)
      line(length:100%,stroke:.5pt+rule)
      v(1.9mm)
      [#info.name　#info.student #h(1fr) #info.title #h(1fr)
      #if p == 2 {[目 录]} else if p < body-p {[#numbering("I", p - task-p + 1)]} else {
        let n = p - body-p + 1
        [#if n < 10 {"0"+str(n)}else{str(n)}]
      }]
    }
  })
 set text(font:bodyface,lang:"zh",region:"CN",size:11.5pt,fill:ink)
 set par(leading:10.5pt,spacing:10pt,justify:true,linebreaks:"optimized")
 set enum(indent:.1em,body-indent:.6em,spacing:7.5pt)
 set list(indent:.1em,body-indent:.6em,spacing:7.5pt)
 show math.equation: set text(font:("STIX Two Math","Source Han Sans"))
 show math.equation.where(block:true): set block(above:10pt,below:10pt)
 show math.equation.where(block:true): set par(leading:7.5pt)
 show heading.where(level:1): it => block(above:24pt,below:12pt,sticky:true)[#sans(it.body,sz:17pt,b:true)]
 show heading.where(level:2): it => block(above:18pt,below:9.5pt,sticky:true)[#sans(it.body,sz:12.5pt,b:true,color:accent)]
 show heading.where(level:3): it => block(above:14pt,below:7.5pt,sticky:true)[#sans(it.body,sz:11pt,b:true)]
 body
}
#let head(title)=heading(level:1,outlined:true,bookmarked:true,title)
#let sub(title)=heading(level:2,outlined:false,bookmarked:false,title)
#let minor(title)=heading(level:3,outlined:false,bookmarked:false,title)
#let cap(label)=block(width:100%,above:8.5pt,below:5.5pt,sticky:true)[#align(center,sans(label,sz:9.6pt,color:gray))]
#let art(name,caption,w:100%)={
  block(width:100%,breakable:false,above:12pt,below:12pt)[
    #align(center,image("插图/"+name+".pdf",width:w,alt:caption))
    #block(width:100%,above:6pt,below:0pt)[#align(center,sans(caption,sz:9.6pt,color:gray))]
  ]
}
#let note(body,hot:false)=block(width:100%,inset:(left:10pt,right:6pt,y:5pt),
    stroke:(left:1.5pt+if hot {warn}else{accent}),above:11pt,below:11pt,breakable:false)[
  #set par(leading:6.8pt,justify:false)
  #sans(body,sz:10pt,color:if hot {warn}else{accent})
]
#let mini(body)=block(above:7.5pt,below:7.5pt)[
  #set text(size:9.8pt,fill:gray)
  #set par(leading:6.5pt,justify:false)
  #body
]
#let tab(cols,rows,sz:9.6pt,pad:6pt,al:auto,accent-row:-1,tabhead:true)=block(width:100%,above:9.5pt,below:9.5pt,breakable:rows.len() > 8)[
  #set text(font:sf,size:sz,fill:ink)
  #set par(leading:4.8pt,justify:false)
  #let styled(i,row) = row.map(cell=>{
    if (i==0 and tabhead) or i==accent-row {text(weight:"bold",fill:accent)[#cell]}else{[#cell]}
  })
  #table(columns:cols,
    stroke:(x,y)=>(top:if y==0 {.7pt+accent}else{none},bottom:if y==rows.len()-1 {.65pt+accent}else{.38pt+rule}),
    inset:(x:3pt,y:pad),
    align:(x,y)=> (if y==0 and tabhead {center} else if al==auto {center} else {al.at(x)})+horizon,
    fill:(x,y)=>if (y==0 and tabhead) {pale} else if y==accent-row {rgb("f2f6f8")}else{none},
    ..(if tabhead {(table.header(..styled(0,rows.first())),)} else {()}),
    ..rows.enumerate().slice(if tabhead {1} else {0}).map(p=>styled(p.at(0),p.at(1))).flatten()
  )
]
#let row(a,b)=grid(columns:(35mm,1fr),inset:0pt,align:horizon,
 [#sans(a,sz:11.7pt,color:gray)],block(width:100%,inset:(bottom:2.1mm,left:2mm),stroke:(bottom:.55pt+gray))[#text(size:13.1pt,weight:"bold",b)])
#let entry(title,pg,target,primary:false)=block(width:100%,above:0pt,below:0pt,height:if primary {8.95mm}else{8.1mm})[
  #link(target)[#if primary {sans(title,sz:10.65pt,b:true,color:accent)}else{h(4.5mm);text(size:10.7pt,title)}
  #box(width:1fr)[#repeat(gap:3pt)[#text(size:8pt,fill:rule)[.]]]
  #sans(pg,sz:9.7pt,color:gray)]
]
#let value(v,nd:2)={
  let m=calc.pow(10,nd)
  let num=int(calc.round(calc.abs(v)*m))
  let raw=str(num)
  let s=if raw.len()<=nd {"0"*(nd + 1 - raw.len())+raw}else{raw}
  let neg=if v < 0 {"−"}else{""}
  if nd==0 {neg+s}else{neg+s.slice(0,-nd)+"."+s.slice(-nd)}
}

