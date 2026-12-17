"""生成专项复核 PDF。依赖 ReportLab 和 ~/Library/Fonts 下的 MiSans 字体。
在课设根目录执行 python3 -B output/复核/生成报告.py。同步重算 JSON，仅读取保留的旧版基准。
"""
from pathlib import Path
import math
import re
import os
from datetime import datetime, timezone
import 验算 as m
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

data=m.run()
m.save_data(data)
fdir=Path.home()/"Library/Fonts"
for tag,fn in [('r','MiSans_0.ttf'),('m','MiSans Medium.ttf'),('b','MiSans Heavy.ttf')]:
    pdfmetrics.registerFont(TTFont(tag,str(fdir/fn)))
out=m.HERE.parent/"pdf"/"旧版试算-N7共面折返方案专项复核.pdf"
out.parent.mkdir(exist_ok=True)
W,H=A4
L=44
R=W-L
D=R-L
os.environ.setdefault("SOURCE_DATE_EPOCH",str(int(datetime(2026,12,17,8,0,tzinfo=timezone.utc).timestamp())))
c=pdfcanvas.Canvas(str(out),pagesize=A4,pageCompression=1,invariant=1)
c.setCreator("结构设计原理课程设计 B · 复核程序")
c.setTitle("N7 共面折返方案专项复核 | 第 2 组简支 T 梁")
c.setAuthor("结构设计原理课程设计 B · 方案复核")
c.setSubject("公路钢筋混凝土简支 T 梁 · 端部钢筋与纵向受力复核")
ink="#132E3A"
gray="#475D68"
mute="#536E76"
teal="#006C67"
amber="#994416"
cool="#245992"
red="#A9382A"
pale="#EFF6F5"
sand="#FCF1E8"
light="#F3F6F7"
linecol="#CFDADC"
white="#FFFFFF"
npage=11
page=0
urls={
"J":"https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf",
"S":"https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020200630665628060420.pdf",
"G":"https://www.mohurd.gov.cn/gongkai/zc/wjk/art/2021/art_17339_762454.html",
"B":"https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020230628577830212881.pdf",
"D":"https://xxgk.mot.gov.cn/2020/jigou/glj/202006/P020240327350422059754.pdf",
"index":"https://xxgk.mot.gov.cn/jigou/glj/202607/P020260714390832074827.pdf"}
names={"J":"JTG 3362—2018","S":"JTG/T 3650—2020","G":"GB 55008—2021",
       "B":"JTG B01—2014","D":"JTG D60—2015","index":"交通运输部行业标准目录"}
def color(v):
    return colors.HexColor(v)
def width(txt,fs,face='r'):
    return pdfmetrics.stringWidth(str(txt),face,fs)
def put(x,y,txt,fs=10.6,face='r',col=ink,align='l',cap=None):
    # y 是字行上缘，所有图元使用与计算一致的向下坐标。
    txt=str(txt)
    missing=[z for z in txt if not pdfmetrics.getFont(face).face.charToGlyph.get(ord(z))]
    if missing:
        raise ValueError((page,missing,txt))
    w=width(txt,fs,face)
    if cap is not None and w>cap+.1:
        raise ValueError((page,'过宽',txt,round(w,2),round(cap,2)))
    if align=='r': x-=w
    if align=='c': x-=w/2
    if x<15 or x+w>W-15 or y<10 or y+fs>H-10:
        raise ValueError((page,'页面越界',x,y,w,txt))
    c.setFont(face,fs)
    c.setFillColor(color(col))
    c.drawString(x,H-y-fs*.86,txt)
    return w
def rule(x1,y1,x2,y2,col=linecol,th=.65,dash=None):
    c.saveState()
    c.setLineWidth(th)
    c.setLineCap(0)
    c.setStrokeColor(color(col))
    if dash:
        c.setDash(dash)
    c.line(x1,H-y1,x2,H-y2)
    c.restoreState()
def box(x,y,w,h,fill,stroke=None):
    c.setFillColor(color(fill))
    if stroke:
        c.setStrokeColor(color(stroke))
        c.setLineWidth(.6)
    c.rect(x,H-y-h,w,h,stroke=int(bool(stroke)),fill=1)
def dot(x,y,r,col):
    c.setFillColor(color(col))
    c.circle(x,H-y,r,stroke=0,fill=1)
def path(pts,col=ink,th=1.3,dashed=None):
    c.saveState()
    p=c.beginPath()
    p.moveTo(pts[0][0],H-pts[0][1])
    for x,y in pts[1:]:
        p.lineTo(x,H-y)
    c.setLineJoin(1)
    c.setLineCap(1)
    c.setLineWidth(th)
    c.setStrokeColor(color(col))
    if dashed: c.setDash(dashed)
    c.drawPath(p,fill=0,stroke=1)
    c.restoreState()
def wrap(txt,w,fs,face='r'):
    # 小数、单位、标号与标点作为整体换行。
    parts=re.findall(r'[（《【“「(±−]*(?:[a-zA-Z0-9ΦφαβγρξσθπΔτ₀-₉]+(?:[.·—～][0-9a-zA-Z]+)*'
                     r'(?:[²³₀-₉°%])?(?: (?:kN·m|kN/mm|kN/m|kN|MPa|mm²|mm|m))?|.)'
                     r'[）、。！？，】》”％)°]*',txt)
    lines=[]
    buf=''
    for p in parts:
        if width(buf+p,fs,face)>w and buf:
            lines.append(buf.rstrip())
            buf=p.lstrip()
        else:
            buf+=p
    if buf.strip(): lines.append(buf.rstrip())
    return lines
def para(y,txt,x=L,w=D,fs=10.8,lh=17.8,col=ink,face='r',limit=None):
    lines=wrap(txt,w,fs,face)
    if limit and len(lines)>limit:
        raise ValueError((page,'过长',lines))
    for t in lines:
        put(x,y,t,fs,face,col,cap=w+.1)
        y+=lh
    return y
def head(y,title,ref=''):
    box(L,y+2,3,12,teal)
    put(L+10,y,title,14,'b')
    if ref: put(R,y+3,ref,9.1,'m',mute,'r')
    return y+24
def note(y,txt,warning=False,fs=10.4,lh=16,w=D,x=L):
    bg,cc=(sand,amber) if warning else (pale,teal)
    n=len(wrap(txt,w-26,fs,'m'))
    ht=n*lh+15
    box(x,y,w,ht,bg)
    box(x,y,2,ht,cc)
    para(y+9,txt,x+13,w-26,fs,lh,cc,'m')
    return y+ht
def formula(y,items,fs=10.6,lead=18):
    sz=lead*len(items)+12
    box(L,y,D,sz,light)
    for i,t in enumerate(items):
        put(L+12,y+8+i*lead,t,fs,'m',ink,cap=D-24)
    return y+sz
def table(y,heads,rows,widths,align=None,ht=24,fs=9.9,accent=None,hot=(),x=L,wide=D):
    fac=wide/sum(widths)
    ws=[v*fac for v in widths]
    if not align:align='l'+'r'*(len(ws)-1)
    assert len(ws)==len(heads)==len(align)
    for j,rr in enumerate([heads]+rows):
        assert len(rr)==len(heads)
        fc=ink if j==0 else (sand if j-1 in hot else white if j%2 else light)
        box(x,y,wide,ht,fc)
        ox=x
        for i,(cell,w,al) in enumerate(zip(rr,ws,align)):
            cur=fs-.35 if j==0 else fs
            face='m' if (not j or (accent is not None and i==accent)) else 'r'
            co=white if not j else (amber if j-1 in hot else teal if i==accent else ink)
            xx=ox+(7 if al=='l' else w-7 if al=='r' else w/2)
            put(xx,y+(ht-cur)/2-.5,cell,cur,face,co,al,w-11)
            ox+=w
        y+=ht
    rule(x,y,x+wide,y)
    return y
def link(x,y,what,src,pg=None,fs=9.05):
    w=put(x,y,what,fs,'m',teal)
    rule(x,y+fs+1,x+w,y+fs+1,teal,.35)
    c.linkURL(urls[src]+(f"#page={pg}" if pg else ""),(x,H-y-fs-3,x+w,H-y+2),relative=0,thickness=0)
    return x+w
def begin(section,title,subtitle):
    global page
    page+=1
    name='a'+str(page)
    c.bookmarkPage(name)
    c.addOutlineEntry(f"{page:02d}  {title}",name,0,False)
    put(L,26,'结构设计原理课程设计 B    /    简支 T 梁',9,'m',teal)
    put(R,26,f'第 {m.info["group"]} 组     {m.info["name"]}     {m.info["student"]}',9,'m',gray,'r')
    rule(L,43,R,43)
    put(L,57,section,10.3,'m',teal)
    put(L,77,title,22.6,'b',ink,cap=D)
    put(L,112,subtitle,10.2,'r',gray,cap=D)
    return 141
def end(y,*refs):
    print(page,round(y,1))
    if y>759:
        raise ValueError((page,'下缘越界',y))
    if refs:
        xx=L
        for sym,pg,cl in refs:
            xx=link(xx,773,names[sym]+'  '+cl,sym,pg,8.55)+17
        assert xx<=R+18,(page,xx)
    rule(L,794,R,794)
    put(L,804,'2026.12.17     /     旧版试算存档     ·     与当前课设成果编号无关',8.6,'m',mute)
    put(R,803,f'{page:02d}   /   {npage:02d}',9.3,'m',teal,'r')
    c.showPage()

N=m.n7
bars=m.bars
dt=data['折弯锚固焊接']
g=data['名义间隙']
trial=data['竖段条件反算']
shr=data['抗剪']
mb=data['斜截面抗弯下界']
near,far=data['斜截面抗弯投影复核']
eq=data['斜截面抗弯平衡示例']
fl=data['正截面与裂缝']
sens=data['裂缝敏感性']
li=data['吊装']
df,df2=data['挠度']
critical=fl[0]
def fmt(v,nd=2):
    return f'{v:.{nd}f}'.replace('-','−')
def loc(v):
    return fmt(v,1).removesuffix('.0')
def span(a,b):
    return '～'.join(fmt(z,2).rstrip('0').rstrip('.') for z in (a,b))
def pair(v):
    return f'({fmt(v[0])}, {fmt(v[1])})'
def vec(t):
    return '、'.join(map(str,t))

y=begin('01   /   审查结论','N7 共面折返方案专项复核','每端两根 Φ8 HRB400，上端向跨中折返，取消 N8。主算保留老师分配的第 2 组数据。')
box(L,y,D,83,pale)
put(L+14,y+12,'不能认定为全部合规，建议暂缓按此节点定稿。',16,'b',teal)
para(y+40,'主梁纵向受力在题设模型下有余量。N7 上端的有效锚固和异径侧焊仍缺传力依据，且题设有三处与公路桥梁规范冲突。即使补齐节点证明，整梁结论也不会自动改变。',L+14,D-28,10.6,16.8)
y=head(y+102,'四项待核问题的结果','下列页码可从 PDF 书签进入')
for j,(tag,res,ex,pg,col) in enumerate([
    ('上端锚固','未证实',f'直段各 {loc(m.leg)} mm。若从斜段入弧处按入筋方向量取，上端最大投影 {fmt(dt["projection"])} mm，短于受拉弯钩端的 {dt["hooked"]} mm 对照值。',3,red),
    ('折弯与传力','局部模型未通过',f'单个弯折的内径均达 20d。按附录 B 验算梁端，最密处表面纵筋率仅 {fmt(data["局部拉压杆条件复核"]["web_long"][0]["pct"],3)}%，低于 0.30%。首排位置及局部受力见第 2～5 页。',5,amber),
    ('骨架焊接','位置可排，工艺待核',f'中心线共面。若按 Φ8 取 5d，双面各 {dt["weld_length"]} mm 有布置空间。仍须明确与 Φ25、Φ28 连接的适用工艺、焊缝截面和试验依据。',4,amber),
    ('斜截面抗弯','有条件通过',f'以主筋锚固可靠为前提，不计 N7。两种筛选下最小计算余量分别为 {fmt(mb["minimum"])} 和 {fmt(min(near["minimum"],far["minimum"]))} kN·m。未采用构造免算。',6,teal)]):
    put(L,y+4,tag,11.8,'b')
    put(L+105,y+4,res,11.2,'m',col)
    put(R,y+4,f'见第 {pg} 页',9.4,'m',teal,'r')
    c.linkRect('',f'a{pg}',(R-55,H-y-18,R,H-y),relative=0,thickness=0)
    para(y+23,ex,L+105,D-105,10.05,15.7,gray,limit=2)
    rule(L,y+59,R,y+59)
    y+=66
y=head(y+8,'其余受影响的验算','第 8～10 页')
y=table(y,['验算项','计算结果','对照值或余量'],[
    ['正截面抗弯',f'跨中 {fmt(fl[-1]["Mu"])} kN·m',f'需求 {fmt(m.Mu0)} kN·m'],
    ['不计弯起筋的抗剪',f'一般段下界 {fmt(shr["lower_normal"])} kN',f'最小分区余量 {fmt(shr["margin_normal"])} kN'],
    ['N3 下切点裂缝',f'按公称直径 {fmt(critical["crack"]["w"],5)} mm','限值 0.20 mm，余量小'],
    ['可变作用长期挠度',f'等刚度 {fmt(df["constant"]["wq"])} mm',f'限值 {fmt(df["limit"])} mm'],
    ['起吊压应力、钢筋拉应力',f'{fmt(li["max_sc"])}、{fmt(li["max_ss"])} MPa',f'限值 {fmt(li["sc_lim"])}、{loc(li["ss_lim"])} MPa']
],[154,180,173],'lll',ht=22.5,fs=9.6,hot=(2,))
y=para(y+12,'复核对象限定为该候选方案。弯点与正式稿不同，数值不能直接移填至现有配筋图或计算书。第 11 页列明题设差异和采用条件。',fs=10.2,lh=16.4,col=gray)
end(y,('J',39,'5.2.14'),('J',105,'9.1.4'),('J',113,'9.3.10'),('S',35,'4.4.5'))


def shape_fig(y):
    box(L,y,D,237,light)
    sc=.137
    def xy(u,v):return (L+13+(u+m.a)*sc,y+13+v*sc)
    def draw(parts,col,th):
        pts=m.samples(parts)
        if pts[-1][0]>2000:
            pts=pts[:-1]+[(2000,pts[-1][1])]
        path([xy(*v) for v in pts],col,th)
    xa,ya=xy(-m.a,0)
    xb,yb=xy(2000,m.h)
    box(xa,ya,xb-xa,yb-ya,white)
    path([(xb,ya),(xa,ya),(xa,yb),(xb,yb)],mute,.65)
    rule(*xy(0,-40),*xy(0,1520),gray,.6,(3,2))
    rule(*xy(-180,750),*xy(2000,750),linecol,.55,(3,2))
    rule(*xy(-150,m.y9),*xy(2000,m.y9),mute,1.6)
    for j,r in enumerate((m.a0["r1"],m.a0["r2"])):
        turn=m.arc(m.a0['endxc'],m.a0['endyc'],r,180,90)
        path([xy(turn['start'][0],m.a0['endtop'])]+[xy(*v) for v in m.samples([turn])]+[xy(2000,m.Y[j])],mute,1.55)
    pts=m.samples(bars[1]['shape'][:2])
    path([xy(*v) for v in pts]+[xy(2000,m.top+2000-bars[1]['U'])],"#93A8AE",1.65)
    draw(bars[0]['shape'],cool,2.35)
    draw(N['shape'],teal,2.15)
    for bar,col in [(N,teal),(bars[0],cool)]:
        dot(*xy(bar['T'],bar['yl'] if bar==N else bar['y']),2.15,col)
    for u,v,tag,cc in [(120,257,"u = 0",gray),(110,780,"N7   45°",teal),
                       (1205,353,"N3   60°",cool),(1750,220,"N4",gray),
                       (1310,1290,"T7",teal),(1810,1255,"T3",cool),
                       (1570,666,"梁高中心线",mute),(305,1252,"N1、N2",gray)]:
        put(*xy(u,v),tag,8.75,'m',cc)
    x0=L+330
    put(x0,y+13,'左端骨架中心线',12,'b')
    para(y+37,f'梁高 {m.h}，腹板宽 {m.b}。支座中心 u＝0，向跨中为正。y 从梁顶向下量，右端镜像。',x0,D-342,9.85,15.5,gray)
    for k,(a0,a1,cc) in enumerate([('N7','每端 2Φ8，向跨中折返',teal),('N3','2Φ28，改为 60°',cool),('N9','2Φ25，上部架立筋',mute)]):
        yy=y+101+k*22
        rule(x0,yy+5,x0+16,yy+5,cc,2)
        put(x0+22,yy,a0+'   '+a1,9.1,'m',cc,cap=D-358)
    para(y+175,f'两片骨架在 z＝±{loc(m.z)}。N7 上、下直段中心分别在 y＝{loc(m.yt)}、{loc(m.yl)}。图中线宽仅用于辨识。',x0,D-342,9.65,15.6,gray)
    return y+237
y=begin('02   /   折弯与净距','弯折点能衔接，直斜段有两处空档','单位均为 mm。U、B 是上下直线延长后的理论弯点，T 是下圆弧与水平筋的实际切点。')
y=shape_fig(y)
y=head(y+15,'逐排里程与搭接投影','前一排 B 减本排 U，正值为理论搭叠')
rows=[]
for v in [N]+bars:
    rows.append([v['name'],f'{v["angle"]:.0f}°',fmt(v['U']),fmt(v['cross']),fmt(v['B']),fmt(v['T']),
                 fmt(v['overlap']) if v!=N else '—',fmt(v['straight_overlap']) if v!=N else '—'])
y=table(y,['编号','倾角','U','梁轴交点','B','T','理论搭叠','直斜段搭叠'],rows,
        [45,43,64,72,64,65,73,81],ht=21.5,fs=9.45,accent=6)
y=para(y+9,'第 9.3.10 条按弯折点规定相邻排的位置。末两项负值表示扣除弧段后的直线投影有间隔，该条未另设直斜段重叠限值。N6 在四分点仍为直斜段，距下弧起点还有 '+fmt(g['N6_quarter'])+' mm。',fs=10.2,lh=16.3)
y=head(y+10,'改用 60° 的几何理由','第 9.3.10 条推荐 45°')
alt=m.Bent(3,bars[0]['B'],45).geometry()
y=para(y,f'若 N3 保持 45°，上直段从 u＝{fmt(alt["tip"])} 开始，和 N7 在同一平面相撞。改为 60° 后，端头移至 {fmt(bars[0]["tip"])}，与 N7 端头纵向错开 {fmt(g["N7_N3_tip_du"])}，按外径扣除后的最小净距为 {fmt(g["N7_N3_tip"])}。',fs=10.35,lh=16.5)
y=para(y+6,f'按 Φ8、Φ25、Φ28 外包径 {loc(m.od7)}、{loc(m.od9)}、{loc(m.od)} 核对，N7 至 N2 竖肢净距 {fmt(g["N7_N2_upright"])}，至侧箍 {fmt(g["N7_N10_side"])}，至箍钩不小于 {fmt(g["N7_N10_hook"])}。主筋两列净距 {loc(g["main_transverse"])}，大于 40。',fs=10.35,lh=16.5)
y=note(y+8,f'贴焊段按骨架侧焊处理。若按独立层检查，竖向零净距不满足一般分层要求。主筋外包与箍肢名义间隙仅 {fmt(g["main_N10_side"])} mm，尚未计入焊瘤、肋形偏差和加工误差。',True,9.9,15.4)
end(y,('J',112,'9.3.3'),('J',113,'9.3.10'),('J',114,'9.3.11'),('S',28,'表 4.2.4'))

def projection_fig(y):
    box(L,y,D,184,light)
    sc=.345
    def xy(u,v): return L+79+u*sc,y+13+v*sc
    for u in (-m.a,0):
        rule(*xy(u,0),*xy(u,444),mute,.5,(3,2))
    rule(*xy(-m.a,0),*xy(505,0),mute,.5)
    rule(*xy(-150,m.y9),*xy(505,m.y9),mute,1.55)
    path([xy(*v) for v in m.samples(N['shape'][:4])]+[xy(132,132+m.y0)],teal,2.8)
    p,q=dt['start'],dt['maximum']
    e=(p[0]-dt['projection']/math.sqrt(2),p[1]-dt['projection']/math.sqrt(2))
    path([xy(*p),xy(*e)],amber,1.8)
    path([xy(*q),xy(*e)],amber,.9,(3,2))
    path([xy(*q),xy(*p)],mute,.5,(2.5,2.5))
    for pt,label,dx,dy in [(e,'E',-14,-8),(p,'P',9,-7),(q,'Q',10,0)]:
        x1,y1=xy(*pt)
        dot(x1,y1,2.5,amber)
        put(x1+dx,y1+dy,label,10,'b',amber)
    put(*xy(-121,355),'支座',8.4,'m',gray)
    put(*xy(-125,392),'u = 0',8.4,'m',gray)
    path([xy(-47,375),xy(0,375)],mute,.6)
    put(*xy(68,197),f'竖段 {loc(m.vertical)}',8.8,'m',teal)
    put(*xy(154,111),f'向跨中折返 {loc(m.leg)}',9.2,'m',teal)
    put(*xy(153,375),'45° 斜段',9.3,'m',teal)
    xx=L+272
    put(xx,y+13,'上端投影的量取方法',12.3,'b')
    put(xx,y+40,'P  斜直段进入首道圆弧',10.1,'m',teal)
    put(xx,y+59,pair(p),10.5,'m')
    put(xx,y+83,'Q  上方圆弧投影最远处',10.1,'m',teal)
    put(xx,y+101,pair(q),10.5,'m')
    put(xx,y+126,'E  为 Q 在入筋切线上的垂足',9.65,'r',gray)
    put(xx,y+147,f'PE = R + v/√2 = {fmt(dt["projection"])} mm',12,'b',amber)
    return y+184
y=begin('03   /   N7 锚固','决定有效长度的是起算截面和传力路径','图示沿入筋方向的条件筛查。规范给出了弯钩投影原则，未指定这种两道弧折返的唯一投影起点。')
y=projection_fig(y)
y=head(y+14,'三个长度不能互换','C35  ·  HRB400  ·  d = 8 mm')
y=table(y,['核对项目','依据与条件','尺寸比较'],[
    ['弯起筋末端直段','受拉区 20d，受压区 10d',f'各 {loc(m.leg)} ≥ {dt["tension_20d"]}、{dt["compression_10d"]}，满足留长'],
    ['充分利用时受拉直锚','一般 33d，适用增幅时另加 25%',f'{dt["straight"]} 或 {loc(dt["disturbed"])}，直段长度足够'],
    ['充分利用时受拉弯钩端','表 9.1.4 注 5，含钩的投影长度',f'上端 {fmt(dt["projection"])} < 28d = {dt["hooked"]}'],
    ['受拉锚固最小值','GB 55008 第 4.4.5 条',f'按图示起算 {fmt(dt["projection"])} < 200']
],[128,186,193],'lll',ht=22.5,fs=9.5,hot=(2,3))
y=para(y+10,f'沿斜段向左上的单位方向为 (−1, −1)/√2。取上部中心线全部点的最大投影，末端本身反投影为 {fmt(dt["projection_tip"])} mm。即使加外包半径也仅 {fmt(dt["projection_outer"])} mm。按相同假设，下端可达 {fmt(dt["lower_projection"])} mm。',fs=10.45,lh=16.8)
y=para(y+7,f'若从 P 沿斜段下移 {fmt(dt["needHook"])} mm 至 u＝{fmt(dt["critical_u"])}，同一投影就达到 {dt["hooked"]} mm。从 u＝750 处量取则有 {fmt(dt["at_screening"])} mm。必须先明确需要发展拉力的位置。',fs=10.45,lh=16.8)
y=para(y+7,'本方案按 ξ＝1 分配抗剪，无须从 N7 取得计算抗剪力。该选择不能免除构造锚固要求，也未说明钢筋在 P 处必须发挥全部抗拉强度。故本页只能否定以 360 mm 直接证明锚固合格的推断。',fs=10.45,lh=16.8,col=teal,face='m')
y=head(y+9,'只改变竖段长度的条件反算','保持层位、R 和 N3 不变')
y=para(y,f'令 v 为竖段长度。由 R＋v/√2 ≥ {dt["hooked"]} 与 B7 ≥ U3 得 {fmt(trial["lower224"])} ≤ v ≤ {fmt(trial["maxVertical"])} mm。试取 v＝{loc(trial["v"])}，投影 {fmt(trial["proj"])}，理论搭叠 {fmt(trial["overlap"])}，直斜段投影反而间隔 {fmt(-trial["straight_overlap"])} mm。',fs=10.35,lh=16.4)
y=note(y+9,f'本页未将复合折返直接认作标准弯钩。25% 增幅仅在环氧涂层或凝固中易受扰动等适用条件下考虑。若需 {loc(1.25*dt["hooked"])} mm，保持理论衔接的最大投影为 {fmt(trial["maxProjection"])} mm，单改竖段也不够。',True,9.9,15.3)
end(y,('J',105,'表 9.1.4'),('J',113,'9.3.10'),('G',None,'1.0.3、4.4.5'))


def weld_fig(y):
    box(L,y,D,64,light)
    for i,w in enumerate(dt["welds"]):
        x=L+i*D/2+11
        u,v=w["region"]
        X=lambda z:x+59+(z-u)*.465
        put(x,y+7,'上端贴合 N9' if i==0 else '下端贴合 N2',9.4,'m')
        put(x+83,y+7,'竖线为箍筋轴线',8.55,'r',mute)
        for z in m.ties:
            if u<=z<=v:
                rule(X(z),y+21,X(z),y+56,mute,.65,(2,2))
        for j,(tag,key,col) in enumerate([('切点起排','at_bend',amber),('错开箍筋','weld',teal)]):
            yr=y+31+17*j
            put(x,yr-4.4,tag,8.8,'m',col)
            rule(X(u),yr,X(v),yr,'#ACC1C5',1.6)
            lo,hi=w[key]
            rule(X(lo),yr,X(hi),yr,col,4)
            for z in w["intersect_u"]:
                if j==0:
                    dot(X(z),yr,2.15,red)
    rule(L+D/2,y+7,L+D/2,y+57)
    return y+64
y=begin('04   /   N7 节点传力','弯曲直径、局部受力与异径侧焊','骨架层数最多 6 层，最大单筋直径 28 mm。按 JTG 3362 第 9.3.11 条核对多层焊接骨架。')
y=head(y,'折弯尺寸与首排位置','JTG 3362 表 9.1.5、第 9.3.10 条')
y=para(y,f'N7 按 45°、90° 两次转向逐弯检查，内径 D＝2R−d＝{loc(2*m.R-m.d7)} mm。N3～N6 中间弯折 D＝{loc(2*bars[0]["radius"]-m.d)} mm，均等于 20d。N7 复合转向合计 135°，两弧之间还有 {loc(m.vertical)} mm 竖段。')
y=para(y+7,f'两处上部理论转角均在 u＝0，水平切点在 u＝{loc(m.R)}。若将斜直线直接延长至上水平线，交点 u＝{fmt(dt["virtual_u"])}，已越过梁端 u＝−{loc(m.a)}。按分段理论转角可对中，常规单弯图示无法直接证明此折返等效。',fs=10.5,lh=16.7)
y=head(y+11,'单根 N7 充分受拉时的节点需求','仅作受力筛查，非实测值')
y=formula(y,[f'F = 330 × π × {m.d7}² / 4 / 1000 = {fmt(dt["force"],3)} kN        转向合力 = 2F sin(Δθ/2)',
             f'45° 弧为 {fmt(dt["force45"],3)} kN     90° 弧为 {fmt(dt["force90"],3)} kN     两弧矢量合力为 {fmt(dt["force135"],3)} kN',
             f'径向线荷载 F/R = {fmt(dt["radial_N_per_mm"])} N/mm       名义均压 F/(Rd) = {fmt(dt["nominal_MPa"],3)} MPa'])
y=para(y+9,'以上按沿弧拉力不衰减计算。名义均压与混凝土单轴抗压强度的受力条件不同。尚需给出局部有效承压宽度、横向约束及防劈裂配筋，并说明黏结与焊缝各承担多少力。',fs=10.3,lh=16.4)
y=head(y+11,'两种焊缝位置的空间检查','两端均按斜筋直径取双面各 5d，单位 mm')
y=table(y,['连接','贴合区间','从切点起试排','另一试排位置','距切点','距最近箍肢'],[
    [f'N7 与 {w["target"]}',span(*w['region']),span(*w['at_bend']),span(*w['weld']),loc(w['from_arc']),loc(w['clear_to_stirrup'])] for w in dt['welds']
],[76,105,109,95,52,70],ht=23,fs=9.15)
y=weld_fig(y+5)
y=para(y+8,'右两列对应另一试排位置。按骨架弯折点处设侧焊，下端首选区间与 u＝1150 的箍筋纵向投影相交，须核对横向空间与施焊顺序。另一位置可避箍，但不能直接等同于弯折点处的焊缝。',fs=10.2,lh=16.2)
y=para(y+7,f'直径组合为 Φ8 与 Φ25、Φ28。若由双面各 {dt["weld_length"]} mm 焊缝均匀传递全部 F，每侧需要 {fmt(dt["weld_line_N_per_mm"])} N/mm。若仅由 {loc(m.leg)} mm 直段黏结，平均需求为 {fmt(dt["anchor_average_MPa"],3)} MPa。两者均为需求值，不能相加作为抗力。',fs=10.2,lh=16.2)
y=para(y+7,f'普通电弧焊接头另有距弯曲处至少 10d 等规定。按 Φ8 试排需留 {dt["compression_10d"]} mm。若将 N3 上端也作普通接长处理，10d＋5d 需 {dt["straight_needed_if_splice_main"]} mm，超过实留 {dt["main_top_length"]} mm。须区分骨架侧焊与接长接头。',fs=10.2,lh=16.2)
y=note(y+9,'工艺未定。需明确可用于该异径组合的接头形式、焊材、有效厚度与宽度、焊长取径及施工顺序。按适用工艺完成同条件试焊、外观和力学检查后，才具备验收依据。',True,10.1,15.6)
end(y,('J',114,'9.3.11'),('S',30,'4.3.3'),('S',35,'4.4.5'),('S',398,'附录 A.3'))

def nodal_scheme(y,b):
    box(L,y,D,134,light)
    Q,P=b["nodes"][1],b["nodes"][0]
    C=b["merge"]
    def xy(p):return (L+33+.34*p[0],y+19+.34*(p[1]-m.yt))
    line_end=(C[0]+127,C[1]+127*math.tan(math.pi/8))
    path([xy((275,m.yt)),xy(Q),xy(P),xy((81,m.y0+81))],teal,2.15)
    for v in [P,Q]:path([xy(v),xy(C)],amber,2.1)
    path([xy(C),xy(line_end)],amber,1.85,(2.7,2.4))
    for k,label,dx,dy in [(Q,'A',-15,-5),(P,'B',-15,-5),(C,'C',5,-8)]:
        dot(*xy(k),2.7,ink)
        put(xy(k)[0]+dx,xy(k)[1]+dy,label,9.5,'b')
    put(L+53,y+26,'45°',8.7,'m',amber)
    put(L+45,y+69,'67.5°',8.7,'m',amber)
    put(L+77,y+110,'拉杆',9.2,'m',teal)
    put(L+108,y+48,'压杆',9.2,'m',amber)
    xx=L+155
    put(xx,y+11,'按两处转向分别取压杆与两根拉杆平衡',11.6,'b')
    para(y+34,'取单根 N7 全拉力，两侧等拉力夹角为 180°−Δθ。压杆沿两拉力合力的轴线，最小夹角为 (180°−Δθ)/2。A、B 按压拉拉节点（CTT）试算，C 为两压杆延长线的交点。',xx,D-169,9.8,15.2)
    para(y+87,f'若直接合并成 135° 转角，夹角仅 {loc(b["combined_angle"])}°，低于式 B.3.3-3 的 25° 适用下限。图中虚线仅示合力方向，未假定支承。',xx,D-169,9.8,15.2,amber,'m')
    return y+134

y=begin('05   /   梁端局部模型','按拉压杆模型核查，现有表面纵筋不足','JTG 3362 附录 B 的条件验算。将支座附近一倍梁高作为应力扰动区，按两侧腹板布筋复核。')
stm=data['局部拉压杆条件复核']
y=nodal_scheme(y,stm)
y=head(y+13,'两个角点所需的压杆和节点面积','单根 Φ8，F 为设计拉力上限')
y=formula(y,[f'εs = fsd/Es = {fmt(stm["eps"],5)}      ε₁ = εs + (εs + 0.002) cot²θs      βc = {fmt(stm["beta_c"])}',
             'fce,d = min{βc fcd / (0.8 + 170ε₁), 0.85βc fcd}      CTT 界面限值 = 0.65βc fcd',
             '压杆力 C = 2F sin(Δθ/2)        Acs ≥ 1000C/fce,d        An ≥ 1000C/(0.65βc fcd)'],fs=9.9,lead=16.5)
y=table(y+8,['节点与转向','夹角 θs','C / kN','fce,d / MPa','Acs / mm²','An / mm²'],[
    [tag,loc(r["angle"])+'°',fmt(r['F'],3),fmt(r['fce'],3),fmt(r['Acs']),fmt(r['An'])]
    for tag,r in zip(('A    90°','B    45°'),reversed(stm["checks"]))
],[97,70,75,90,90,85],ht=21.5,fs=9.45)
y=para(y+8,f'An 为受压界面需求。按同一界面限值 {fmt(stm["fnode"],4)} MPa，传递单根拉力 F 需对应面积 {fmt(stm["Tface"])} mm²。还须根据实际传力边界确定压杆能否延续、相邻扩散区域是否重叠，核定有效面积并检查劈裂。',fs=10.15,lh=16.1)
y=para(y+6,f'图中 A、B、C 坐标依次为 {pair(stm["nodes"][1])}、{pair(stm["nodes"][0])}、{pair(stm["merge"])}。此处只将钢筋转向力分解成压杆作用，整片梁端的支反力及外部边界力仍需另行平衡。',fs=10.1,lh=16.1,col=gray)
y=head(y+9,'表面正交钢筋网的独立检查','附录 B.3.5    各方向 ≥ 0.30%，间距 ≤ 300 mm')
long=stm["web_long"]
vert=stm["web_vert"]
y=table(y,['表面网方向','计入钢筋','间距 / mm','两侧合计配筋率','数量核对'],[
    ['纵向，最密处','N11、N14    φ6',loc(long[0]['pitch']),fmt(long[0]['pct'],4)+'%','不足'],
    ['纵向，中部','N11    φ6',loc(long[1]['pitch']),fmt(long[1]['pct'],4)+'%','不足'],
    ['竖向，端部','N10    双肢 φ8',loc(vert[0]['pitch']),fmt(vert[0]['pct'],4)+'%','达到']
],[113,112,79,113,90],'llrrc',ht=20.8,fs=9.35,hot=(0,1))
y=para(y+7,f'取 200 mm 厚腹板，两面合计 ρ＝2(πd²/4)/(200s)。只计表面分布筋，φ6 的间距需不大于 {fmt(stm["smax"])} mm。按端部全高另算，现有 {fmt(stm["area"])} mm² 小于 0.003bh＝{loc(stm["gross_area_needed"])} mm²。',fs=10.15,lh=16)
y=note(y+8,'按本页模型，表面纵向配筋不通过。第 B.3.5 条专用于采用拉压杆模型设计的应力扰动区，不能据此直接否定按一般梁构造设计的所有截面。节点整体传力也不能由面积需求反推为合格。',True,9.95,15.3)
end(y,('J',130,'B.1～B.2'),('J',131,'B.3.3～B.3.4'),('J',132,'B.3.5'),('J',251,'附录 B 说明'))


y=begin('06   /   斜截面抗弯  1 / 2','按受压端弯矩检查连续截面','JTG 3362 第 5.2.14 条。主筋充分锚固、强度能发挥为前提。左右对称，只计算左半跨。')
y=head(y,'采用的截面和力臂','长度 mm，力 kN，弯矩 kN·m')
y=para(y,'令直斜截面从受拉边 (s, h) 延伸至受压区边界 (t, x)，0 ≤ s ≤ t ≤ 9800。按压区合力点 O＝(t, x/2) 取矩。按式 5.2.14-1 计算抗力，式 5.2.14-2 用于竖向平衡，示例见下页。',fs=10.6,lh=17)
y=formula(y+7,[f'每排两根 Φ28 取 F = {fmt(mb["force"],3)} kN     X = x最大/2 = {fmt(mb["max_x"],3)}/2 = {fmt(mb["max_x"]/2,3)} mm',
             '交点 (u, y) 处切线与水平夹角为 θ，力臂 Z = (y − x/2) cosθ + (t − u) sinθ',
             '水平筋取 Z ≥ yi − X。弯起筋仅在 t ≥ Ti 且通过端部筛选后计入。',
             'Z下界 = min{ yi − X,  (yi − X) cosαi + (t − Bi) sinαi }'],fs=10.45)
y=para(y+8,f'压区最深值按全部 12Φ28 水平受拉取值，小于等效翼缘厚度 {loc(m.hf)}。第 i 排下圆弧半径 R＝{loc(bars[0]["radius"])}，底部中心深度为 yi，直斜段倾角为 αi。代入圆弧坐标得到下式。',fs=10.4,lh=16.7)
y=formula(y+5,['Z ≥ R + (t − Ti) sinθ + (yi − R − X) cosθ      0 ≤ θ ≤ αi'],fs=10.65)
y=para(y+6,'两项系数均非负，最小值出现在弧端。下水平段、直斜段的力臂分别等于两个端部表达式，故可统一取较小值。',fs=10.2,lh=16.2)
y=head(y+10,'筛选一    不计 N7 及全部箍筋的抗弯贡献','仅取保证切中的 N1 至 Nk')
y=para(y,'先沿中心线从上端向下量 33d＝924 mm 得点 (u*, y*)，以避开上弧和近端部分。截线上 u ≥ t(1−y/h)，故 t ≥ max{Ti, u*/(1−y*/h)} 时才计该排。这只是排除近端的几何条件。',fs=10.35,lh=16.6)
y=table(y+8,['受压端 t 范围','k','控制 t','抗力下界','需求 M(t)','最小余量'],[
    [span(v['left'],v['right']),v['k'],fmt(v['t']),fmt(v['Mlow']),fmt(v['M']),fmt(v['margin'])] for v in mb['intervals']
],[124,36,84,91,88,84],ht=22.7,fs=9.65,accent=5)
y=para(y+9,'M(t)＝Md·t(19600−t)/9800²。每段内以各排力臂由斜线变为常数处再分段，计算 ΣFZ/1000−M(t) 的端点和内部驻点。表中边界按单侧极限核查，显示值经过舍入。',fs=10.2,lh=16.2)
y=note(y+10,f'最小余量 {fmt(mb["minimum"])} kN·m。这个下界覆盖题设半跨内满足竖向平衡的直斜截面，不需要假定最不利投影等于抗剪的 0.6mh₀。按更长的投影范围排除近端后，见下页复核。',False,10.4,16.3)
y=para(y+10,'边界条件包括 N1、N2 在支座内可靠锚固，N3～N6 在计入处能发展设计拉力，翼缘有效宽度成立。若这些条件不成立，不能使用上述下界证明实际梁端安全。',fs=10.15,lh=16.1,col=gray)
end(y,('J',39,'式 5.2.14-1、-2'),('J',40,'压区平衡及免算条件'),('J',35,'图 5.2.9'))


y=begin('07   /   斜截面抗弯  2 / 2','再按投影筛选，并独立校核竖向平衡','筛选二沿主筋斜直段方向投影 33d，额外排除端部区段。只在近支座组计入已确认穿过的箍筋。')
y=para(y,'从上部自由端量取，至斜直段起点的投影为 280cosα＋294sinα。由此沿斜直段补足 924 mm 得 (u*, y*)。每组以足点最小值 s₀ 计算计入门槛 t ≥ max{Ti, (u*−s₀y*/h)/(1−y*/h)}。',fs=10.4,lh=16.8)
rows=[]
for j in range(6):
    a=near['intervals'][j]
    b=far['intervals'][j-1 if j>1 else 0] if j!=1 else None
    rows.append([span(a['left'],a['right']),a['k'],len(a['stations']),fmt(a['margin']),
                 span(b['left'],b['right']) if b else '—',b['k'] if b else '—',fmt(b['margin']) if b else '—'])
y=table(y+9,['s ≤ 750 的 t 范围','排数','箍数','余量','s ≥ 750 的 t 范围','排数','余量'],rows,[117,42,43,67,123,45,70],ht=21,fs=9.3)
y=para(y+8,f'余量单位 kN·m。近端组 9 道箍筋取 u＝850～1550 每 100 一道及 1700，6 道由 1150 起计。各道交点 y＝x＋(h−x)(t−u)/(t−s) 均在竖肢直段内。远端组不计箍筋，两组最小余量均为 {fmt(near["minimum"])} kN·m。',fs=10.1,lh=16.3)
y=head(y+13,'按式 5.2.14-2 反求四组平衡截面','保留至当排，不计 N7 及后续排')
y=formula(y,[f'V(t) = F sinθ + nW      W = fsv Asv / 1000 = {fmt(mb["W"],3)} kN     n 为斜截面穿过的箍筋道数',
             'x = 1000F (k − 1 + cosθ) / (fcd bf)      MR = [ΣFZ + W Σ(t − uj)] / 1000'],fs=10.15)
y=table(y+9,['相交弧段','足点 s','压端 t','C = t−s','局部角 θ','x','n','V / kN','MR','M(t)'],[
    [r["name"],fmt(r["s"]),loc(r['t']),fmt(r['C']),fmt(r['theta'])+'°',fmt(r['x']),r['n'],fmt(r['V']),fmt(r['rhs']),fmt(r['lhs'])] for r in eq
],[57,57,42,57,54,40,25,55,60,60],ht=21.8,fs=8.85,accent=8)
e=eq[0]
y=para(y+9,f'以 N3 为例，截线与下弧交于 {pair((e["u"],e["y"]))}，穿过 {vec([int(v) for v in e["positions"]])} 的箍筋。弯起筋和箍筋竖向分力为 {fmt(e["Fsb"],3)}＋{fmt(e["Fsv"],3)}＝{fmt(e["V"],3)} kN。',fs=10.2,lh=16.4)
y=para(y+6,f'按未舍入值，水平筋、弯起筋和箍筋的抗力矩分别为 {fmt(e["Ms"],3)}、{fmt(e["Msb"],3)} 和 {fmt(e["Msv"],3)} kN·m，合计 {fmt(e["rhs"],3)} kN·m，大于 {fmt(e["lhs"],3)} kN·m。四组均满足轴向和竖向平衡。',fs=10.2,lh=16.4)
y=note(y+9,'任务书分别给弯矩和剪力包络，缺少同一布载的对应内力。上表把两条课程曲线配用来验证求解过程，不能据此认定唯一最不利截面。数值判断以前述连续区间下界为依据。',True,10.15,15.9)
y=para(y+8,'独立程序复核了 10 万组抽样及各分段边界，另逐一回算上表的轴力、竖向分力和抗力矩。',fs=9.7,lh=14.5,col=gray)
end(y,('J',39,'5.2.14'),('J',40,'纵轴投影平衡'),('J',105,'表 9.1.4'))

y=begin('08   /   抗剪','取消 N8 后，混凝土和箍筋能否承担剪力','按题设剪力设计值计算。取 ξ＝1.00，不计 N7 及 N3～N6 的抗剪贡献，沿用双肢 HPB300 φ8。')
y=head(y,'箍距和截面上限','JTG 3362 第 5.2.9～5.2.13 条')
y=formula(y,[f'V(u) = {m.V0} − {fmt(m.V0-m.VH)}u / {loc(m.H)}      V(h/2) = {fmt(shr["Vp"],3)} kN      Asv = {fmt(m.Asv,3)} mm²',
             'sv = 0.2 × 10⁻⁶ × 1.1² (2 + 0.6P) √35 Asv fsv b h₀² / [ξ γ₀ V(h/2)]²',
             'Vcs = 0.45 × 10⁻³ × 1.1 b h₀ √[(2 + 0.6P) √35 Asv fsv / (b sv)]'],fs=10.45)
y=para(y+8,f'α₁＝α₂＝1，α₃＝1.1，fsv＝{loc(m.fv)} MPa，P＝min{{100As/(bh₀), 2.5}}。支座段 h₀＝{loc(m.sec[2]["h0"])}、P＝{fmt(shr["Pmin"],5)}，式 5.2.13-1 给出 {fmt(shr["sv_limit"])} mm。实取 100、150 mm。一般段配箍率 {fmt(shr["pct"],3)}% ≥ 0.14%。截面抗剪上限 {fmt(shr["upper"])} kN，大于支点 {fmt(m.V0)} kN。',fs=10.3,lh=16.5)
y=head(y+10,'全梁分区下界','取 h₀ 与 P 的各自最小值，保守组合')
y=table(y,['按受压端 t 分区','箍距','h₀ 下限','P 下限','Vcs 下界','V 最大值','余量'],[
    ['0～1550',loc(m.dense),loc(shr["hmin"]),fmt(shr["Pmin"],5),fmt(shr["lower_dense"],3),fmt(shr["top"],3),fmt(shr["margin_dense"],3)],
    ['1550～9800',loc(m.normal),loc(shr["hmin"]),fmt(shr["Pmin"],5),fmt(shr["lower_normal"],3),fmt(shr["Vsplit"],3),fmt(shr["margin_normal"],3)]
],[112,54,62,70,73,74,62],ht=22,fs=9.5,accent=6)
y=para(y+7,'当 t ≤ 1550，截面只穿过加密段。其余位置一律按较疏的 150 mm 计算。两段均有余量，故结果不依赖所采用的剪跨比或某一根弯起筋。表中长度为 mm、力为 kN。',fs=10,lh=15.9)
y=head(y+9,'十三个控制位置的投影试算','按两条课设包络同里程配用，力为 kN')
y=para(y,'按式 5.2.10 分段解 t−s＝0.6 min{1000M(t)/V(t), 3h₀(t)}。P 取足点靠支座侧，h₀ 取受压端，箍距均按 150 mm。含五处理论下折点 B、五处实际下切点 T 及下列三处附加位置。',fs=10.05,lh=15.95)
v=shr['rows']
y=table(y+7,['位置','s','t','Vcs−V','位置','s','t','Vcs−V'],[
    sum(([v[i]['name'],fmt(v[i]['s']),fmt(v[i]['t']),fmt(v[i]['margin'])] if i<len(v) else ['—']*4 for i in (j,j+7)),[])
    for j in range(7)],[63,65,65,60]*2,'lrrrlrrr',ht=19.8,fs=9.05,accent=3)
y=para(y+8,f'控制位置为距支座 h/2 处，Vcs＝{fmt(v[0]["Vcs"],3)}，V＝{fmt(v[0]["V"],3)}。分区下界的最小余量为 {fmt(shr["margin_normal"])} kN，作为不依赖包络配对的判断。',fs=10.1,lh=16,col=teal,face='m')
lo,hi=shr["hits"]
y=para(y+6,f'该处取截线 (s, h) 至 (t, x)，令 x 从 0 变到 {fmt(hi["x"])}，与 N7 斜直段交于 u＝{fmt(lo["u"])}～{fmt(hi["u"])}。交点至上端入弧点沿直筋至少 {fmt(lo["to_top_tangent"])} mm。此处远离第 3 页所示的 P，不能把 P 处的投影短缺推及全段。',fs=10.15,lh=16.2)
end(y,('J',34,'5.2.8'),('J',36,'5.2.10'),('J',37,'5.2.13'),('J',114,'9.3.12'))


y=begin('09   /   正截面与裂缝','N3 下切点控制裂缝，名义余量很小','在每道下圆弧结束前，均只计先前已经水平的主筋。N1、N2 通长，跨中共 12Φ28。')
y=head(y,'荷载与正截面','频遇、准永久弯矩均不含汽车冲击')
y=formula(y,[f'Md = 1.2 × {m.G} + 1.4 × ({m.QI} + 0.75 × {m.P}) = {fmt(m.Mu0,4)} kN·m',
             f'Ms = {m.G} + 0.7 × {fmt(m.Q)} + 0.4 × {m.P} = {fmt(m.Ms)} kN·m',
             f'Ml = {m.G} + 0.4 × ({fmt(m.Q)} + {m.P}) = {fmt(m.Ml)} kN·m       γ₀ = γL = 1.0'],fs=10.25)
y=para(y+8,f'有效翼缘宽 {loc(m.bf)} mm，等效厚 {loc(m.hf)} mm。x＝fsd As/(fcd bf)，Mu＝fsd As(h₀−x/2)/10⁶。取 fsd＝{loc(m.fs)}、fcd＝{loc(m.fcd)} MPa，均为第一类 T 形截面。各段弯矩按同一抛物线缩放。',fs=10.4,lh=16.5)
y=table(y+7,['位置','里程','根数','h₀','x','Mu','Md(u)','余量'],[
    [r['name'],fmt(r['u']),r['k']*2,loc(m.sec[r['k']]['h0']),fmt(m.sec[r['k']]['x']),fmt(r['Mu']),fmt(r['Md']),fmt(r['margin'])]
    for r in fl],[58,73,43,63,52,75,73,70],ht=21.8,fs=9.55,accent=7)
y=para(y+8,f'用 T 代替 B 从严核查弯起位置，距充分利用点扣除 h₀/2 后，N3～N5 最小余量 {fmt(min(r["offset"] for r in fl[:3]))} mm。N6 无充分利用点，另按跨中校核。梁轴交点均位于不需要该排的截面以外，最少外移 {fmt(min(r["outside"] for r in fl[:-1]))} mm。',fs=10.1,lh=16)
y=head(y+10,'焊接骨架的裂缝宽度','第 6.4.2～6.4.5 条，Ⅱ类限值 0.20 mm')
y=formula(y,[f'σss = Ms(u) × 10⁶ / (0.87As h₀)     ρ = As / [2(h−h₀)b]，按 0.01～0.10 限幅',
             f'w = (1 + 0.5Ml/Ms) σss (c + 1.3d) / [Es (0.36 + 1.7ρ)]      C₂ = {fmt(m.c2,5)}'],fs=10.1)
y=table(y+8,['位置','As / mm²','σss / MPa','ρ 计算值','c = 36 mm','c = 34.2 mm'],[
    [r['name'],fmt(r['crack']['As']),fmt(r['crack']['ss']),fmt(r['crack']['rho'],5),fmt(r['crack']['w'],5),fmt(r['rib'],5)] for r in fl
],[62,87,91,79,90,98],ht=20.5,fs=9.5,hot=(0,))
y=para(y+7,'c 量至最外排受拉纵筋。按公称直径取 50−28/2＝36 mm，按现稿外包径取 50−31.6/2＝34.2 mm。两列均按 d＝28 mm 乘焊接骨架系数 1.3，钢筋弹性模量取 200000 MPa。',fs=9.95,lh=15.9)
y=note(y+8,f'敏感性试算固定 T3，两排通长筋向上移 1 mm，联动重算 h₀、c 和 ρ。两列分别为 {fmt(sens["nom"]["w1"],5)} 和 {fmt(sens["rib"]["w1"],5)} mm。公称口径已越限。这项扰动仅用于显示余量，并非允许施工偏差。',True,10,15.6)
end(y,('J',33,'5.2.3～5.2.5'),('J',69,'表 6.4.2'),('J',72,'6.4.5'),('J',113,'9.3.10'))

y=begin('10   /   施工阶段与正常使用','起吊时上直段避开负弯矩区','假定达到 C35 设计强度后起吊，两吊点位于支座中心，距梁端 180 mm。仅检查梁体整体效应。')
y=head(y,'吊装应力及中性轴处主拉应力','按开裂换算截面分层计算')
y=formula(y,[f'q = 1.2 × 26 × 0.528 = {fmt(li["q"],4)} kN/m     吊点反力 {fmt(li["reaction"],3)} kN     内侧剪力 {fmt(li["V"],3)} kN',
             f'M(u) = −qe²/2 + q u (L−u)/2      e = 0.18 m，L = 19.60 m，本式 u 以 m 计',
             f'吊点弯矩 {fmt(li["neg"],6)} kN·m       内侧零点 u = {fmt(li["zero"],3)} mm       跨中 {fmt(li["pos"],3)} kN·m'],fs=10.3)
y=para(y+8,f'N7 上直段 u＝{span(m.R,m.R+m.leg)} mm，弯矩由 {fmt(li["start_M"])} 增至 {fmt(li["tip_M"])} kN·m，梁顶总体受压。吊点负弯矩下，梁底压应力 {fmt(li["bottom"],5)} MPa，N9、N13 拉应力分别 {fmt(li["top9"],4)}、{fmt(li["top13"],4)} MPa。',fs=10.35,lh=16.4)
y=table(y+8,['截面','弯矩 / kN·m','中性轴深度 / mm','混凝土压应力 / MPa','N1 拉应力 / MPa'],[
    [f['name'],fmt(r['M']),fmt(r['x']),fmt(r['sc'],3),fmt(r['ss'],3)] for f,r in zip(fl,li['rows'])
],[55,97,112,133,110],ht=21.3,fs=9.55,accent=4)
y=para(y+8,f'以受压边为原点，按换算面积矩平衡求 x₀，按 Mx₀/Icr 和 (Es/Ec)M(yi−x₀)/Icr 求应力。另以主筋合力点代替分层，最大值为 {fmt(li["max_sc0"],3)}、{fmt(li["max_ss0"],3)} MPa，仍小于 {fmt(li["sc_lim"])}、{loc(li["ss_lim"])} MPa。',fs=10.1,lh=16.2)
y=para(y+6,f'取保守内力臂 {fmt(li["zmin"])} mm，τ＝V/(bz)＝{fmt(li["tau"],3)} MPa，超过 0.25ftk＝{fmt(li["trigger"])}，低于 ftk＝{fmt(m.ftk)} MPa。仅计 φ8 双肢箍筋 @150，承受值 {fmt(li["tauv"],3)} MPa 足够。吊具与吊点局部承压未由题设给出。',fs=10.1,lh=16.2)
y=head(y+10,'长期挠度与预拱度','可变作用挠度限值 L/600，单位 mm')
y=table(y,['翼缘计算宽度','等刚度','分段刚度','分段全开裂','限值'],[
    [f'{loc(v["width"])} mm',*[fmt(v[a]["wq"]) for a in ('constant','piecewise','cracked')],fmt(v['limit'])] for v in (df,df2)
],[134,90,92,111,80],ht=22,fs=9.7,accent=4)
y=para(y+9,'按式 6.5.2 计算刚度，B₀＝0.95Ec I₀，Bcr＝Ec Icr。开裂区用 (Mcr/Ms)² 加权柔度，长期系数 1.60。主算用全宽跨中等刚度，另按实际 T 分段，以单位荷载法积分，并对照有效宽度。',fs=10.25,lh=16.3)
y=para(y+6,f'主算 Mcr＝{fmt(df["mid"]["Mcr"])} kN·m。按抛物线分布取 f＝1.60 × 5MsL²/(48B)，分段法改用 1.60∫M(u)u/B(u)du 在左半跨积分。单位统一为 N、mm，按 (Ms−G)/Ms 取可变作用部分。',fs=10.1,lh=16.1,col=gray)
fd=df['constant']
y=note(y+8,f'主算总长期挠度 {fmt(fd["wl"])} > L/1600＝{fmt(df["camber_limit"])} mm，需设预拱度。恒载长期挠度 {fmt(fd["wg"])} 加一半可变作用长期挠度 {fmt(fd["wq"])}，得 {fmt(fd["camber"])} mm，取 {loc(round(fd["camber"],1))} mm。',False,10.15,15.9)
end(y,('J',78,'7.2.2～7.2.4'),('J',79,'7.2.5～7.2.6'),('J',72,'6.5.2'),('J',74,'6.5.5'))


y=begin('11   /   适用边界与规范索引','沿用题设时，三处差异无法靠 N7 解决','按公路桥梁标准核查。主算保持第 2 组、二级、C35、HRB400、Ⅱ类环境和 100 年使用年限。')
y=head(y,'与题设直接相关的要求','点击下列条文可打开发布机构原文')
for tag,src,pg,cl,txt in [
    ('混凝土强度','J',27,'表 4.5.3','Ⅱ类环境、100 年的上部梁最低为 C40。C35 低于该值。表 9.1.1 的保护层以相应最低强度等条件为基础，工厂预制减薄不能补足混凝土等级差异。'),
    ('翼缘端厚','J',111,'9.3.2','一般预制 T 梁悬臂端至少 100 mm，横向整体现浇连接时至少 140 mm。题设给 80 mm，低于两者。根厚 160 mm 达到 h/10＝150 mm。'),
    ('设计安全等级','D',24,'表 4.1.5-1','标准跨径 20 m 已进入中桥范围，对应一级。计算跨径 19.60 m 用于求内力。按老师分配的二级主算，取 γ₀＝1.0。')]:
    put(L,y+2,tag,11.05,'b',amber)
    link(L,y+22,cl,src,pg,9.15)
    para(y,txt,L+111,D-111,10.3,16.7,ink,limit=3)
    rule(L,y+54,R,y+54)
    y+=62
y=para(y+1,'另据第 4.1.4 条，普通装配式钢筋混凝土简支梁跨径宜不大于 16 m。此项属于推荐性规定。按题设建立的计算模型不涵盖整桥横向连接、实际施工偏差或桥址专项耐久性设计。',fs=10.15,lh=16.1,col=gray)
y=head(y+10,'若改为一级、C40 并加厚翼缘','仅作对照，未替换题设')
y=table(y,['翼缘端厚','新增自重','跨中增矩','箍距试算值','裂缝 c＝36','裂缝 c＝34.2'],[
    [f'{r["edge"]} mm',fmt(r['dq'],3),fmt(r['dG'],3),fmt(r['pitch']),fmt(r['critical']['nominal'],5),fmt(r['critical']['outer'],5)] for r in data["非题设对照"]
],[79,80,81,88,89,90],ht=23,fs=9.4,hot=(1,))
y=para(y+8,'按均布新增自重 Δq＝26(bi−b)Δh端/2 计算（尺寸折算为 m），跨中标准增矩 ΔG＝ΔqL²/8。前两列增量单位为 kN/m、kN·m，后三列均为 mm。箍距沿用 ξ＝1 的初步分配式。',fs=10.1,lh=16.2)
y=para(y+5,'两种情况均由 N3 下切点控制。端厚 140 mm 时，按公称直径的裂缝超过限值，外包径口径也已接近限值。若转为工程方案，应重定配筋与节点，并以对应荷载重新验算。',fs=10.15,lh=16.2,col=amber,face='m')
y=head(y+12,'核查来源与复算','来源链接指向标准 PDF 或公告')
for src,pg,tag in [('J',1,'混凝土桥涵设计规范    ·    承载力、使用性能及配筋构造'),
                   ('S',1,'公路桥涵施工技术规范    ·    钢筋加工、焊接拼装、检验'),
                   ('B',26,'公路工程技术标准    ·    表 6.0.2，单孔标准跨径分界'),
                   ('D',24,'公路桥涵设计通用规范    ·    设计安全等级及作用组合'),
                   ('G',None,'混凝土结构通用规范    ·    第 1.0.3、4.4.5 条'),
                   ('index',114,'2026 年 7 月一览表，见所附 PDF 第 114～115 页')]:
    link(L,y,names[src],src,pg,9.25)
    put(L+143,y,tag,9.35,'r',gray,cap=D-143)
    y+=17.4
y=para(y+5,'数据来自个人分配记录、任务书表 1 和表 2 及经校验的原梁骨架。附带验算程序、逐项数值和独立交叉校验程序。重算候选方案不会覆盖原计算书、图纸或课程提交包。',fs=9.95,lh=15.8,col=gray)
end(y,('J',18,'4.1.4'),('J',104,'表 9.1.1'),('D',5,'表 1.0.5'),('B',26,'表 6.0.2'))
assert page==npage
c.save()
print(out)

