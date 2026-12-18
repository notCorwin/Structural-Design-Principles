#let data = json("校核与坐标.json")
#let info = data.at("项目")
#let src = data.at("原始资料")
#let g = data.g
#let A = data.A
#let P = A.p
#let sa = A.f.sec.last()
#let code1="https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf"
#let code2="https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020240327350422059754.pdf"
#let code3="https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020230628577830212881.pdf"
#let code4="https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020200623699149151377.pdf"
#let plain-steel="https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=47B1573A1FBA680A92EF49BC33BEA59F"
#let ribbed-steel="https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=B54C4769E4CA87CFF4F0E6D00C20AFF8"
#let code5="https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020200630665628060420.pdf"
#let code6="https://xxgk.mot.gov.cn/jigou/glj/202006/P020200623699555118073.pdf"
#assert(A.checks.len()>0 and A.checks.all(q=>q.ok),message:"计算有超限项，停止排版")
#assert(info.group==2 and P.name=="二级" and P.grade=="C35" and P.edge==80 and P.gamma==1.0 and P.gammaL==1.0,message:"本图文仅适用于第 2 组设计参数")
