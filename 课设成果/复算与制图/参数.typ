#let data=json("校核与坐标.json")
#let code1="https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf"
#let code2="https://xxgk.mot.gov.cn/jigou/glj/202006/P020240327350422059754.pdf"
#let source=data.at("原始资料")
#let info=data.at("项目")
#let geo=data.at("几何")
#let mat=data.at("材料")
#let bar=data.at("构造")
#let load=data.at("题设与组合")
#let flex=data.at("正截面")
#let middle=flex.values().last()
#let support=flex.values().first()
#let shear=data.at("抗剪设计")
#let detail=data.at("保护层与净距")
#let hoist=data.at("起吊主拉")
#let defl=data.at("挠度")
#let steel-spec(n,d:bar.d)=str(n)+"Φ"+str(int(d))

// 自动判定只用未舍入的数。计算未通过时，禁止排出带有合格结论的正式稿。
#let coef=data.at("计算系数")
#let scheme=data.at("布置选择")
#let ctrl=data.at("控制值")
#let checks=data.at("自动验算")
#let pick=data.at("选筋")
#assert(checks.len()>0 and checks.values().all(r=>r.ok), message:"验算未通过，请复算后再排版")
#let cmp(x,y)=if x > y {$>$}else if x < y {$<$}else{$=$}
#let pass-text(test)=if test.ok {"满足"}else{"不满足"}
#let layout-name=if scheme.columns==2 {"两列"}else{str(scheme.columns)+"列"}
#let stack=layout-name+numbering("一",middle.k)+"层"
