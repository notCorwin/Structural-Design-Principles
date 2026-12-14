#import "版式.typ": *
#import "参数.typ": *

// 纵横用不同缩尺，骨架和弯矩图共用支座起算里程。
#block(width:100%,height:103mm,above:12pt,below:3pt,breakable:false)[
 #{
  let bars=data.at("弯筋")
  let levels=data.at("正截面")
  let peak=data.at("题设与组合").Md
  let X(u)=10mm + 128mm * u / 9800
  let Y(m)=34mm + 61mm * m / 3300
  let H(v)=4mm + 19mm * v / 1500
  let seg(x,y,xx,yy,pen: .7pt+ink)=place(top+left,line(start:(x,y),end:(xx,yy),stroke:pen))
  let tag(x,y,s,col:gray,size:8.7pt)=place(top+left,dx:x,dy:y,box(sans(s,sz:size,color:col)))
  let faint=(paint:rule,thickness:.5pt,dash:"dashed")
  let curvepen=1.4pt+accent
  let resist=1.25pt+ink
  for h in (0,1500) {seg(X(0),H(h),X(9800),H(h),pen:.6pt+gray)}
  for u in (0,9800) {seg(X(u),H(0),X(u),Y(3320),pen:faint)}
  seg(X(0),H(750),X(9800),H(750),pen:faint)
  for h in (1418.4,1450) {seg(X(0),H(h),X(9800),H(h),pen:.55pt+ink)}
  let prev=0
  for r in bars {
    let steel=if r.layer>0 {.95pt+ink}else{(paint:accent,dash:"dashed",thickness:.85pt)}
    seg(X(r.up),H(r.ytop),X(r.low),H(r.y),pen:steel)
    if r.layer>0 {
      seg(X(r.low),H(r.y),X(9800),H(r.y),pen:.55pt+ink)
      let ma=levels.at(str(r.layer - 1)).Mu
      let mb=levels.at(str(r.layer)).Mu
      seg(X(r.cross),H(750),X(r.cross),Y(ma),pen:faint)
      seg(X(r.low),H(r.y),X(r.low),Y(mb),pen:faint)
      seg(X(prev),Y(ma),X(r.cross),Y(ma),pen:resist)
      seg(X(r.cross),Y(ma),X(r.low),Y(mb),pen:resist)
      prev=r.low
    }
    tag(X(r.up) - 2.3mm,0mm,r.id,col:if r.layer>0 {ink}else{accent},size:8.2pt)
  }
  seg(X(prev),Y(levels.at("6").Mu),X(9800),Y(levels.at("6").Mu),pen:resist)
  seg(X(0),Y(0),X(9800),Y(0))
  tag(6mm,27mm,"支座")
  tag(128mm,27mm,"跨中")
  tag(85mm,27mm,"9800 mm")
  tag(140mm,32mm,"M / kN·m")
  for (k,f) in levels {
    if f.inter!=none {
      seg(X(f.inter),Y(f.Mu),X(9800),Y(f.Mu),pen:faint)
      seg(X(bars.filter(r=>r.layer==f.k + 1).first().cross),Y(f.Mu),X(f.inter),Y(f.Mu),pen:faint)
      place(top+left,dx:X(f.inter) - .78mm,dy:Y(f.Mu) - .78mm,circle(radius:.78mm,fill:accent))
    }
    tag(140mm,Y(f.Mu) - 1.5mm,value(f.Mu))
  }
  let M(u)=peak*(1-calc.pow(1-u/9800,2))
  for i in range(140) {
    let u=i*70
    seg(X(u),Y(M(u)),X(u+70),Y(M(u+70)),pen:curvepen)
  }
  tag(118mm,Y(peak) + 1.0mm,value(peak),col:accent)
  seg(91mm,43mm,101mm,43mm,pen:curvepen)
  tag(104mm,41.4mm,"弯矩包络",col:accent)
  seg(91mm,49mm,101mm,49mm,pen:resist)
  tag(104mm,47.4mm,"抵抗弯矩",col:ink)
  tag(108mm,7.2mm,"12Φ28",col:ink)
 }
]
