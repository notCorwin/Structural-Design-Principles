#import "参数.typ": info
// A4 版式。正文从第 01 页起编，图示为矢量 PDF。
#let ink = rgb("15252e")
#let accent = rgb("174c64")
#let gray = rgb("4b606b")
#let rule = rgb("abbec6")
#let pale = rgb("eaf1f3")
#let warn = rgb("913827")
#let sf = ("Source Han Sans","PingFang SC","Arial")
#let bodyface = ("STIX Two Text","Songti SC","Source Han Sans")
#let sans(it,sz:11pt,b:false,color:ink) = text(font:sf,size:sz,weight:if b {"bold"}else{"regular"},fill:color,it)
#let section-number(it) = numbering(it.numbering, ..counter(heading).at(it.location()))
#let heading-text(it) = if it.numbering == none {it.body} else {
  [#section-number(it)#h(.7em)#it.body]
}
#let section-link(target) = context link(target,section-number(query(target).first()))
#let page-number(n) = if n < 10 {"0"+str(n)}else{str(n)}
#let layout(body, insert:false) = {
 set page(paper:"a4",margin:(left:24mm,right:19mm,top:23mm,bottom:21mm),
  header-ascent:30%,footer-descent:24%,
  header:context {
    let p=here().page()
    if insert or p>1 {
      let cat=if insert {
        if p < query(<guide>).first().location().page() {"任务书"} else {"指导书"}
      } else if p < query(<design>).first().location().page() {"目录"} else {"设计计算书"}
      set text(font:sf,size:9pt,fill:gray)
      [#info.school　#info.course #h(1fr) #cat]
      v(2.25mm)
      line(length:100%,stroke:.55pt+rule)
    }
  },
  footer:context {
    let p=here().page()
    if insert or p>1 {
      let body-p=if insert {1} else {query(<design>).first().location().page()}
      set text(font:sf,size:8.8pt,fill:gray)
      line(length:100%,stroke:.5pt+rule)
      v(1.9mm)
      [#info.name　#info.student #h(1fr) #info.title #h(1fr)
      #if insert {[附件 #page-number(p)]} else if p < body-p {[目 录]} else {
        page-number(p - body-p + 1)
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
 set heading(numbering:"1.1.1.1",bookmarked:true)
 show heading: it => {
   let title = heading-text(it)
   let (size, color, above, below) = (
     if it.has("label") and it.label in (<summary>, <refs>) {(16pt, ink, 14pt, 8pt)} else {(17pt, ink, 24pt, 12pt)},
     (12.5pt, accent, 18pt, 9.5pt),
     (11.5pt, ink, 13pt, 6pt),
     (10.6pt, gray, 10pt, 5pt),
   ).at(it.level - 1)
   block(above:above,below:below,sticky:true,inset:(bottom:3pt))[#sans(title,sz:size,b:true,color:color)]
 }
 body
}
// 每项计算共用一个等号列。原式、代入式和结果作为整体分页。
#let calculation(body) = block(width:100%,breakable:false,above:13pt,below:13pt)[
  #show math.equation.where(block:true): set par(leading:8.5pt)
  #body
]
#let steps(lhs, formula, numbers, result) = calculation($
  #lhs &= #formula \
       &= #numbers \
       &= #result
$)

// 并列时两式共用行基线。按实际宽度分配间距，过宽时改为上下排列。
#let pair(left, right) = calculation(std.layout(size => {
  let (x, formula, numbers, result) = left
  let (y, formula2, numbers2, result2) = right
  let both(gap) = $ #x &= #formula & #h(gap) #y &= #formula2 \
                       &= #numbers &            &= #numbers2 \
                       &= #result  &            &= #result2 $
  let gap = (size.width - measure(both(0pt)).width)/2
  if gap >= 5pt {
    both(calc.max(gap,10pt))
  } else {
    steps(..left)
    steps(..right)
  }
}))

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
// 窄列的量名和单位分行，单位与列名在同一个表头单元格内。
#let unit-head(name, unit) = [
  #set par(leading:3.8pt)
  #name#linebreak()#text(size:.92em,weight:"regular")[(#unit)]
]
#let tab(cols,rows,sz:9.6pt,pad:6pt,al:auto,accent-row:-1,tabhead:true)=block(width:100%,above:9.5pt,below:9.5pt,breakable:rows.len() > 8)[
  #set text(font:sf,size:sz,fill:ink)
  #set par(leading:4.8pt,justify:false)
  #let styled(i,row) = row.map(cell=>{
    if (i==0 and tabhead) or i==accent-row {text(weight:"bold",fill:accent)[#cell]}else{[#cell]}
  })
  #table(columns:cols,
    stroke:(x,y)=>(top:if y==0 {.7pt+accent}else{none},bottom:if y==rows.len()-1 {.65pt+accent}else{.38pt+rule}),
    inset:(x:3pt,y:pad + 1pt),
    align:(x,y)=> (if y==0 and tabhead {center} else if al==auto {center} else {al.at(x)})+horizon,
    fill:(x,y)=>if (y==0 and tabhead) {pale} else if y==accent-row {rgb("f2f6f8")}else{none},
    ..(if tabhead {(table.header(..styled(0,rows.first())),)} else {()}),
    ..rows.enumerate().slice(if tabhead {1} else {0}).map(p=>styled(p.at(0),p.at(1))).flatten()
  )
]
#let row(a,b)=grid(columns:(35mm,1fr),inset:0pt,align:horizon,
 [#sans(a,sz:11.7pt,color:gray)],block(width:100%,inset:(bottom:2.1mm,left:2mm),stroke:(bottom:.55pt+gray))[#text(size:13.1pt,weight:"bold",b)])
// 目录与正文共用标题计数器，页码与正文页脚一致。
#let contents-column(topics, body-p) = {
  set par(leading:0pt,spacing:0pt,justify:false)
  for (i, topic) in topics.enumerate() {
    let level = topic.level
    let target = topic.location()
    let pg = page-number(target.page() - body-p + 1)
    let title = heading-text(topic)
    let styled = if level == 1 {sans(title,sz:11pt,b:true,color:accent)}
      else if level == 2 {sans(title,sz:10pt,b:true)}
      else {sans(title,sz:9.5pt,color:if level==3 {ink} else {gray})}
    if i > 0 and level == 1 {v(.8mm)}
    link(target,block(width:100%,above:0pt,below:0pt,height:(5.95mm,5.1mm,4.85mm,4.8mm).at(level - 1))[
      #align(left+horizon)[
        #h((level - 1) * 4.5mm)#styled
        #box(width:1fr)[#line(length:100%,stroke:(paint:rule,thickness:.65pt,dash:"dotted"))]
        #sans(pg,sz:9.2pt,b:level == 1,color:if level == 1 {accent} else {gray})
      ]
    ])
  }
}
#let value(v,nd:2)={
  let m=calc.pow(10,nd)
  let num=int(calc.round(calc.abs(v)*m))
  let raw=str(num)
  let s=if raw.len()<=nd {"0"*(nd + 1 - raw.len())+raw}else{raw}
  let neg=if v < 0 {"−"}else{""}
  if nd==0 {neg+s}else{neg+s.slice(0,-nd)+"."+s.slice(-nd)}
}

