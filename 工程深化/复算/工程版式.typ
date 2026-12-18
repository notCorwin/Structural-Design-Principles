#import "../../课设成果/复算与制图/版式.typ": value,tab
#let ink=rgb("172f3b")
#let pine=rgb("007672")
#let head=rgb("154c61")
#let light=rgb("d1dfe1")
#let muted=rgb("4b626c")
#let rust=rgb("a83b23")
#let sf=("Source Han Sans","PingFang SC","Arial")
#let body-font=("STIX Two Text","Songti SC","Source Han Sans")
#let num(u,t:2)=value(u,nd:t)
#let val(x,n)=num(x,t:n)
#let pc(u,n:1)=val(u*100,n)+"%"
#let words(x,sz:10pt,c:ink,bold:false)=text(font:sf,size:sz,fill:c,weight:if bold {"bold"}else{"regular"},x)
#let two(u)=if u < 10 {"0"+str(u)}else{str(u)}
#let div=rgb("a8bfc4")
#let guide(x)=block(above:5pt,below:7pt,width:100%)[
 #set par(leading:4.7pt,justify:false)
 #words(x,sz:9.1pt,c:muted)
]
#let part(t)=block(width:100%,sticky:true,above:20pt,below:11.5pt)[#words(t,sz:12pt,c:head,bold:true)]
#let call(x,bad:false)=block(width:100%,above:14pt,below:11pt,breakable:false,inset:(left:11pt,right:6pt,y:5pt),stroke:(left:1.9pt+if bad {rust} else {pine}))[
 #set par(leading:7.7pt,justify:false)
 #words(x,sz:10.7pt,c:if bad {rust}else{head})
]
#let src(url,title)=link(url,words(title,sz:9.1pt,c:pine,bold:true))
#let ref(text0)={
  v(1fr)
  block(width:100%,inset:(top:5pt),stroke:(top:.45pt+light),above:6pt,below:0pt)[
    #set par(leading:4pt,justify:false)
    #words(text0,sz:8.9pt,c:muted)
  ]
}
#let pic(name,desc,scale:100%)=block(width:100%,above:12pt,below:12pt)[
 #align(center,image("图件/"+name+".pdf",width:scale,alt:desc))
]
#let tb(cols,rows,focus:-1,pad:7.1pt,sz:10pt,al:auto)=tab(cols,rows,accent-row:focus,sz:sz,pad:pad + .65pt,al:al)
#let pg(title)={pagebreak();heading(level:1,title)}
#let publication(au,category,body)=[
#set text(font:body-font,size:12.1pt,lang:"zh",region:"CN",fill:ink)
#set par(leading:11.15pt,spacing:11pt,justify:true,linebreaks:"optimized")
#set page(paper:"a4",margin:(top:22mm,left:23mm,right:21mm,bottom:21mm),header-ascent:28%,footer-descent:23%,header:context {
 if here().page() > 1{
   [#words("桥梁结构设计　/　"+category,sz:9pt,c:head,bold:true)#h(1fr)#words("20 m 简支 T 梁　　设计研究",sz:9pt,c:muted)]
   v(2.25mm)
   line(length:100%,stroke:.55pt+div)
 }
},footer:context{
 if here().page() > 1{
   line(length:100%,stroke:.55pt+div)
   v(1.65mm)
   [#words(au.name+"　"+au.student,sz:9pt,c:muted)#h(1fr)#words("方案评审用　·　不得据此施工",sz:8.8pt,c:muted)#h(1fr)#words(two(here().page()),sz:9.8pt,c:head,bold:true)]
 }
})
#set heading(numbering:"1.1.1.1",bookmarked:true)
#show heading: it=>context block(width:100%,above:0pt,below:19pt,sticky:true)[
  #words(two(counter(heading).at(it.location()).first()),sz:17pt,c:pine,bold:true)
  #h(3mm)
  #words(it.body,sz:17pt,c:ink,bold:true)
]
#show math.equation: set text(font:("STIX Two Math","Source Han Sans"))
#show math.equation.where(block:true): set block(above:13pt,below:13pt)
#show math.equation.where(block:true): set par(leading:4.7pt)
#body
]

#let cal="https://dot.ca.gov/-/media/dot-media/programs/engineering/documents/bridge-design-practices/202406bdpchapter51concretedesigntheorya11y.pdf#page=12"
