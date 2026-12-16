"""第 2 组独立复核。不导入 beam 或 drawing。
python3 verify.py --numbers  仅用标准库复算题设工况
python3 verify.py            增验 PDF 与 DXF 实体（需 PyMuPDF、ezdxf）
刻意使用不同算法校验变形、应力、钢筋切点和包络。仅针对本题，不判断实际工程合规性。
"""
from collections import Counter
from itertools import groupby
import json
from math import dist, hypot, isclose, pi, radians, sqrt, atan, sin, cos
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
OUT = BASE.parent
db = json.loads((BASE / '校核与坐标.json').read_text(encoding='utf-8'))
steel = db['钢筋']
results = []

def check(ok, message):
    if not ok:
        raise ValueError(message)

def eq(a,b,name="数值",rt=2e-9,ab=1e-7):
    check(isclose(a,b,rel_tol=rt,abs_tol=ab), f'{name} 不一致，实际 {a}，期望 {b}')

def zero(f,a,b):
    check(f(a)<=0<=f(b),'方程未包根')
    for _ in range(76):
        mid=(a+b)/2
        if f(mid)<0: a=mid
        else: b=mid
    return (a+b)/2

def integrate(f,a,b,pieces=200):
    # Simpson 1/3 复合公式
    h=(b-a)/pieces
    return h/3*(f(a)+f(b)+sum(f(a+i*h)*(4 if i%2 else 2) for i in range(1,pieces)))

def concrete(width,t,extent,f):
    return (integrate(lambda y:f(y)*width,0,min(t,extent),4) +
            (integrate(lambda y:200*f(y),t,extent,4) if extent>t else 0))

def transformed(width,t,As,h0,E=31500):
    # 按深度积分，用压区和钢筋的一阶矩求根，不使用二次方程显式解。
    equiv=200000*As/E
    residual=lambda x:concrete(width,t,x,lambda y:x-y)-equiv*(h0-x)
    x=zero(residual,0,h0)
    I=concrete(width,t,x,lambda y:(x-y)**2)+equiv*(h0-x)**2
    return x,I

span=19600
base,people,traffic,traffic0=1132.83,139.25,963.47,808.60
Mu0=base*1.2+(traffic+0.75*people)*1.4
Mf=base+0.7*traffic0+0.4*people
Mq=base+0.4*(traffic0+people)
A1=pi*14**2
def M(u,peak=Mu0):return peak*(1-(1-u/9800)**2)
def V(u):return 131.81+(1-u/9800)*357.44
def As(k):return 2*k*A1
def height(k):return (1450+(1450-31.6*(k-1)))/2
def capacity(k,F=16.1,B=1640):
    depth=330*As(k)/(F*B)
    return F*B*depth*(height(k)-depth/2)*1e-6

def resistance():
    p=db['题设与组合']
    for key,v in zip(('Md','Ms','Ml','V0','Vc'),(Mu0,Mf,Mq,489.25,131.81)):
        eq(p[key],v,key)
    for k in range(2,7):
        r=db['正截面'][str(k)]
        eq(r['As'],As(k));eq(r['h0'],height(k))
        eq(r['x']*1640*16.1,As(k)*330)
        eq(r['Mu'],capacity(k))
        if r['inter'] is not None: eq(M(r['inter']),capacity(k))
        else: check(capacity(k)>Mu0,'缺少理论交点')
    change=[1720,2760,3800,5550]
    tangent=[b+294*(sqrt(2)-1) for b in change]
    # 只计已完全水平的主筋。包络单调，核对每段右端极限即可。
    flex=[]
    for k,t in enumerate(tangent+[9800.],start=2):
        r=capacity(k)-M(t)
        check(r>0,'水平主筋抗力不足')
        flex.append(r)
        if k==6:break
        bc=db['弯点检查'][k-2]
        eq(r,bc['reserve'])
        eq(t,db['裂缝'][k-2]['u'])
        eq(t,db['起吊正弯矩'][k-2]['t'])
        check(bc['un']>change[k-2]-height(1)+750+k*31.6,'轴交点位置错误')
        check((bc['uf'] or 9800)-t>height(k+1)/2,'弯起距离不足')
    for row in db['画图坐标']:
        u=row['u']
        eq(row['Md'],M(u));eq(row['Ms'],M(u,Mf));eq(row['Ml'],M(u,Mq))
        eq(row['V'],V(u));eq(row['X'],u/25);eq(row['Yd'],row['Md']/20)
        eq(row['Yr'],row['Mr']/20)
        check(row['Mr']>=row['Mu_only']-1e-5>=row['Md']-1e-5,'抵抗弯矩图不包络')
    results.append(f'内力与抗弯  5 级抗力、4 个交点。只计水平筋的最小余量 {min(flex):.2f} kN·m')

def shear():
    bds=db['弯筋']
    cs=[750,1330.3,1550,1720,2760,3800,4535.5,5550]
    check([r['id'] for r in bds]==['N7','N3','N4','N5','N8','N6'],'斜筋顺序')
    for i,(r,ss) in enumerate(zip(bds,db['剪力分配'])):
        if i:
            eq(ss['overlap'],bds[i-1]['low']-r['up'])
            check(ss['overlap']>=0,'斜筋空档')
        eq(r['low']-r['up'],r['y']-r['ytop'])
        eq(r['cross'],r['low']-r['y']+750)
        demand=max(0,V(750 if not i else bds[i-1]['low'])-V(750)*.95)
        eq(ss['need'],demand*1000*sqrt(2)/(.75*330))
        check(ss['need']<=ss['have'],'斜筋面积不足')
    eq(db['抗剪设计']['Vmax'],.51e-3*sqrt(35)*200*1371)
    eq(db['抗剪设计']['Vlim'],.50e-3*1.52*200*1371)
    check(len(db['斜截面'])==8,'斜截面数量')
    def vc(h0,p,sv,fcu=35):
        return (.45e-3*1.1*200*h0)*sqrt((2+.6*p)*2*pi*16*250*sqrt(fcu)/(sv*200))
    for i,r in enumerate(db['斜截面']):
        a=cs[i];t=r['t'];eq(a,r['s'])
        kt=2+sum(t>=v for v in (1720,2760,3800,5550))
        kb=2+sum(a>v for v in (1720,2760,3800,5550))
        eq(r['h0'],height(kt))
        eq(t-a,.6*min(1000*M(t)/V(t),3*height(kt)))
        eq(r['M'],M(t));eq(r['V'],V(t))
        p=min(2.5,100*As(kb)/(200*height(kb)))
        eq(p,r['p']);eq(r['Vcs'],vc(height(kt),p,150))
        # 以两线段端点的相对高程判别相交，排除弯弧。
        hits=[];area=0
        for v in bds:
            left=max(a,v['up']+v['cut']/sqrt(2))
            right=min(t,v['low']-v['cut']/sqrt(2))
            dy=lambda u:v['ytop']+u-v['up']-(t-u)*height(kb)/(t-a)
            if left<right and dy(left)<0<dy(right):
                hits.append(v['id'])
                eq(r['hits'][v['id']],zero(dy,left,right))
                area+=pi*v['diameter']**2/2
        check(set(hits)==set(r['hits']),'相交斜筋不符')
        eq(area,r['Asb']);eq(r['Vsb'],.75*330*area/sqrt(2)*.001)
        eq(r['Vu'],r['Vcs']+r['Vsb']);check(r['Vcs']>V(t),'单独混凝土及箍筋复核')
    floor=100*As(2)/(200*height(2))
    for u,s in ((0,100),(1550,150)):
        check(vc(1371,floor,s)>V(u),'区段抗力下界')
    results.append('斜截面  8 个投影方程及斜段相交、两区段抗剪下限均通过')


def service():
    area=concrete(2100,120,1500,lambda y:1)
    eq(db["数量"]["混凝土m3"],area*19960*1e-9)
    w=26*area*1e-6*1.2
    react=w*9.98
    eq(db["起吊主拉"]["Vt"],react-w*.4)
    pos=db['起吊正弯矩']; neg=db['起吊负弯矩']
    peakstress=0
    for k,r in enumerate(pos+[neg],2):
        if r is neg:
            ht=1432.4
            x,I=transformed(200,0,2*pi*12.5**2,ht)
            ytip=ht
            z=.40
        else:
            ht=height(k)
            x,I=transformed(1640,120,As(k),ht)
            ytip=1450
            z=(r['t']+180)/1000
        Mt=react*(z-.4)-w*z*z/2
        eq(r['M'],Mt);eq(r['x'],x);eq(r['I'],I)
        eq(r['sc'],abs(Mt)*1e6*x/I)
        eq(r['ss'],abs(Mt)*1e6*(ht-x)/I*200000/31500)
        eq(r['sb'],abs(Mt)*1e6*(ytip-x)/I*200000/31500)
        peakstress=max(peakstress,r['sb'])
        check(r['sc']<.8*23.4 and r['sb']<300,'短暂状态应力')
    tau=db['起吊主拉']
    eq(tau['tau'],(react-w*.40)*1000/(200*(1371-pos[-1]['x']/3)))
    eq(tau['taus'],2*pi*16*225/(200*150))
    check(tau['tau']<min(tau['taus'],2.2),'中性轴处主拉应力')
    results.append(f'吊装  积分求开裂截面，6 个控制点。底层钢筋最大 {peakstress:.2f} MPa，吊点 N9 拉应力 {neg["ss"]:.4f} MPa')

    def cracks(k,u,delta,c):
        af=As(k)
        rho=af/(400*(1500-height(k)))
        mm=M(u,Mf+delta)
        return ((mm+.5*M(u,Mq+delta))*1e6/(.87*af*height(k)*200000)
                *(c+36.4)/(.36+1.7*max(.01,min(.1,rho))))
    for k,r in enumerate(db['裂缝'],2):
        eq(r['ms'],M(r['u'],Mf));eq(r['Ate'],400*(1500-height(k)))
        for cover,key in [(34.2,'w'),(36,'nom')]:
            eq(r[key],cracks(k,r["u"],0,cover))
            check(r[key]<.2,'题设裂缝')
    # 全截面和开裂截面按深度积分。挠度用跨中施加单位力后的虚功积分，
    # 不调用主算的等效均布荷载挠度公式。
    for r in [db['挠度']]+db['对照']:
        basic='edge' not in r
        E,ft,eta=(31500,2.2,1.6) if basic else (32500,2.4,1.45)
        hf=(r.get('edge',80)+160)/2
        dg=(hf-120)*1900*1e-6*26
        deltam=dg*19.6**2/8
        add=(200000/E-1)*As(6)
        prop=lambda f:concrete(2100,hf,1500,f)+add*f(1371)
        y=zero(lambda y:prop(lambda z:y-z),0,1500)
        I0=prop(lambda z:(z-y)**2)
        S=concrete(2100,hf,y,lambda z:y-z)
        x,Icr=transformed(2100,hf,As(6),1371,E)
        Mcr=2*ft*S/1e6
        rr=(Mcr/(Mf+deltam))**2
        invB=rr/(.95*E*I0)+(1-rr)/(E*Icr)
        disp=lambda peak:2*eta*integrate(lambda x:M(x,peak)*1e6*x/2*invB,0,9800)
        dq=disp(Mf-base);dG=disp(base+deltam)
        eq(r['wq'],dq);eq(r['cam'],dG+.5*dq)
        if basic:
            for key,val in [('y',y),('x',x),('I0',I0),('I',Icr),('Mcr',Mcr),
                            ('S0',S),('B',1/invB),('wl',dq+dG),('wg',dG)]:
                eq(r[key],val,key)
            check(dq<span/600 and dq+dG>span/1600,'挠度或预拱度')
            results.append(f'正常使用  5 段裂缝、虚功积分核挠度。活载 {dq:.3f} mm，计算预拱度 {r["cam"]:.3f} mm')
        else:
            eq(r['M'],1.1*(Mu0+1.2*deltam));eq(r['Mu'],capacity(6,18.4,200+12*hf))
            eq(r['Vcon'],19.96*concrete(2100,hf,1500,lambda z:1)*1e-6)
            for cc,key in [(34.2,'w'),(36,'wn')]:
                eq(r[key],max(cracks(ck['k'],ck['u'],deltam,cc) for ck in db['裂缝']))
    check(db['对照'][1]['wn']>.2,'对照工况裂缝超限应单列')
    results.append('附录  两组增量工况均复现。140 mm 端厚且 c=36 mm 的对照裂缝超限已保留')


def quantities():
    check(len(steel)==14,'材料编号遗漏')
    count=[2,2,2,2,2,2,4,4,2,145,16,100,14,8]
    ds=[28]*6+[10,10,25,8,6,10,8,6]
    bases={v['id']:v for v in db['弯筋']}
    length=[19624+2505.2+pi*rr for rr in (115.6,84)]
    for j in range(3,9):
        r=bases[f'N{j}']
        # 先累计未倒圆的理论路径，再一次扣除所有圆角的折线弧差。
        rr=10.5*ds[j-1]
        cut=rr*(sqrt(2)-1)
        b=r['low'];u=r['up'];t=b+cut
        nsides=2 if j<7 else 1
        net=(280 if j<7 else 100)+cut + hypot(b-u,r['y']-r['ytop'])
        net=(net+rr*pi/2-4*cut)*nsides
        net+=span-2*b if j<7 else 200+cut
        length.append(net)
        eq(r['length'],net);eq(r['tang'],t)
    length.extend([19900,1382.4*2+88+(135+90)*2*pi/180*20+2*56,19900,2040,19900,2200])
    masses=Counter()
    for i,(bar,qty,diam,ll) in enumerate(zip(steel,count,ds,length),1):
        check((bar['no'],bar['num'],bar['d'])==(i,qty,diam),'钢筋表规格与根数')
        eq(bar['length'],ll);eq(bar['lm'],ll*qty/1000)
        mass=qty*ll*pi*(diam/2)**2*7.85e-6
        eq(bar['kg'],mass)
        masses['HPB300' if i in (10,11,14) else 'HRB400']+=mass
    for mat,mass in masses.items(): eq(db['数量']['分级质量kg'][mat],mass)
    eq(sum(masses.values()),db['数量']['总kg'])
    stations=db['箍筋站位']
    check(stations[0]==-150 and stations[-1]==19750,'首箍位置')
    check([v-u for u,v in zip(stations,stations[1:])]==[100]*17+[150]*110+[100]*17,'箍筋布置')
    results.append(f'材料  14 号钢筋及 145 道箍筋站位相符。质量 {sum(masses.values()):.2f} kg，C35 {db["数量"]["混凝土m3"]:.5f} m³')
    return length


def cad(length):
    import ezdxf
    doc=ezdxf.readfile(next(OUT.glob('04*.dxf')))
    auditor=doc.audit()
    check(not auditor.errors and not auditor.fixes,'CAD 文件需修复')
    check(doc.units==4,'模型未使用 mm')
    page=doc.layouts.get('S-01 A3')
    props=page.dxf_layout.dxf
    eq(props.paper_width,420);eq(props.paper_height,297)
    eq(props.scale_numerator,props.scale_denominator)
    m=doc.modelspace()
    ids=Counter()
    maxerror=0.
    for q in m:
        if not q.has_xdata('TBEAM'): continue
        label,ldata=q.get_xdata('TBEAM')
        idx=int(label.value[1:])
        check(q.dxftype()=='LWPOLYLINE','大样应为可编辑多段线')
        along=0
        sweep=[]
        for e in q.virtual_entities():
            if e.dxftype()=='LINE':
                along+=dist(e.dxf.start,e.dxf.end)
            else:
                check(e.dxftype()=='ARC','非圆弧弯折')
                arc=(e.dxf.end_angle-e.dxf.start_angle)%360
                along+=radians(arc)*e.dxf.radius
                sweep.append(round(arc))
                eq(e.dxf.radius, {1:115.6,2:84,7:105,8:105,10:20}.get(idx,294))
        expect=([90,90] if idx<3 else [45]*4 if idx<=6 else [45]*2 if idx<=8
                else [135,90,90,135] if idx==10 else [])
        check(sweep==expect,f'N{idx} 圆弧角度')
        ids[idx]+=1
        eq(ldata.value,along);eq(length[idx-1],along)
        maxerror=max(maxerror,abs(length[idx-1]-along))
    check(set(ids)==set(range(1,15)),'CAD 钢筋编号不全')
    ties=sorted(e.dxf.start.x for e in m.query('LINE') if e.dxf.layer=='S-TIES')
    check(ties==db['箍筋站位'],'DXF 箍筋站位')
    labels=Counter(t.dxf.text for t in page.query('TEXT'))
    for r in steel:
        for s in (r['id'],f"{r['kg']:.2f}",f"{r['lm']:.3f}",f"{r['length']/1000:.3f}"):
            check(s in labels,'CAD 钢筋表缺少 '+s)
    check(any('1742.45 kg' in z for z in labels),'CAD 质量合计')
    results.append(f'DXF  {sum(ids.values())} 条带编号中心线，含所有 14 种大样。最大净长差 {maxerror:.1e} mm，审计无错误或修复')
    results.append('DXF  1∶1 毫米模型、145 道箍筋、A3 1∶1 布局和材料表均已核对')

def documents():
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    mm=25.4/72
    read={}
    for no,(w,h,count) in enumerate([(210,297,1),(210,297,33),(500,350,1),(420,297,1)],1):
        doc=fitz.open(next(OUT.glob(f'{no:02}*.pdf')))
        check(len(doc)==count,'页数')
        pages=[]
        for page in doc:
            eq(page.rect.width*mm,w,ab=.001)
            eq(page.rect.height*mm,h,ab=.001)
            s=page.get_text()
            check('万崇文' in s and '202401150107' in s,'姓名 / 学号')
            check('�' not in s and 'TEMP' not in s,'缺字或占位页')
            for box in page.get_text('blocks'):
                check(page.rect.contains(fitz.Rect(box[:4])),'文字超出图幅')
            pages.append(s)
        read[no]=pages
        if no==2:
            expected=['I','II','III','IV','V','VI']+[f'{n:02}' for n in range(1,26)]
            check([s.strip().splitlines()[-1] for s in pages[2:]]==expected,'正文编页')
            check([row[2] for row in doc.get_toc()]==list(range(2,34)),'书签页码')
            destinations=[i for i,_ in groupby(link['page']+1 for link in doc[1].get_links())]
            check(destinations==[3,7]+list(range(9,27))+[28,30,31,33],'目录实际跳转目标')
            check(all(len(s)>400 for s in pages[2:]),'正文出现意外空页')
        if no==3:
            check('图幅 500 × 350 mm' in pages[0],'M-01 图幅标注')
            check('网格 1 mm × 1 mm' in pages[0],'M-01 网格标注')
            sheet=doc[0]
            for box in (sheet.mediabox,sheet.cropbox,sheet.trimbox):
                for actual,expected in zip(box,(0,0,500,350)):
                    eq(actual*mm,expected,'M-01 纸张边界',ab=.001)
            check(doc.xref_get_key(doc.pdf_catalog(),'ViewerPreferences/PrintScaling')==('name','/None'),
                  'M-01 未指定按原尺寸打印')
            objects=doc[0].get_drawings()
            lines={tuple(round(z*mm,3) for z in (*i[1],*i[2]))
                   for o in objects for i in o['items'] if i[0]=='l'}
            # 直接核验网格线的两端，防止只有页面达到尺寸而网格区被缩小。
            check(all((x,0,x,350) in lines for x in range(501)),'M-01 501 条贯通上下纸边的竖线')
            check(all((0,y,500,y) in lines for y in range(351)),'M-01 351 条贯通左右纸边的横线')
            check((254,332,354,332) in lines,'M-01 100 mm 校准尺')
            check((30,108.7,422,108.7) in lines,'M-01 半跨 392 mm')
            check((22.8,30,22.8,90) in lines,'M-01 梁高 60 mm')
            origin_x,origin_y=30,120
            mline=next(o for o in objects if len(o['items'])==980)
            rline=next(o for o in objects if len(o['items'])==10)
            # 对真正绘出的矢量折线反算全部顶点（相对原点与缩放量）。
            for j,item in enumerate(mline['items'],1):
                check(item[0]=='l','包络折线')
                eq(item[2].x*mm,origin_x+j*10/25,ab=.001)
                eq(item[2].y*mm,origin_y+M(j*10)/20,ab=.001)
            pts=[(0,capacity(2))]
            for k,bar in enumerate([v for v in db['弯筋'] if v['layer']],3):
                pts.extend([(bar['cross'],capacity(k-1)),(bar['low'],capacity(k))])
            pts.append((9800,capacity(6)))
            for item,(u,v) in zip(rline['items'],pts):
                eq(item[2].x*mm,origin_x+u/25,ab=.001)
                eq(item[2].y*mm,origin_y+v/20,ab=.001)
        doc.close()
    for p,values in {
        10:['1132.83','963.47','139.25','808.60','2854.4665','1754.55','1511.97'],
        12:['7389.03','3230.43','56.4'],13:['452.39','565.49','2050'],
        16:['179.9','1330.3','4535.5','40.5'],19:['181.10'],21:['479.22','586.92'],
        23:['83.83'],24:['0.0365','0.9998','0.621','0.754'],25:['0.18972','0.19456'],
        27:['17.432','40.478','40.5'],28:['3121.88','2200'],29:['1742.45','10.53888'],
        30:['1742.45'],31:['C40','140','3139.91'],32:['0.20283'],33:['161.52','142.72','500 mm × 350 mm']}.items():
        for s in values: check(s in read[2][p-1],f'计算书 PDF 第 {p} 页缺少 {s}')
    for s in ('二级','C35','HRB400','序号 2'):
        check(s in read[1][0],'评分表参数')
    for no in (2,4):
        s=read[no][28 if no==2 else 0]
        for bar in steel:
            for v in (bar['id'],f"{bar['kg']:.2f}",f"{bar['lm']:.3f}",f"{bar['length']/1000:.3f}"):
                check(v in s,'PDF 钢筋表缺少 '+v)
    for s in ('1330.3','4535.5','1720','2760','3800','5550'):
        check(s in read[3][0] and s in read[4][0],'两图弯点里程 '+s)
    results.append('PDF  4 份共 36 页，名称、学号、幅面、目录、书签、正文关键值和钢筋表一致')
    results.append('M-01  图幅与网格均为 500 × 350 mm，逐格 1 mm。校准尺 100 mm，半跨 392 mm，梁高 60 mm')
    results.append('M-01  逐点检查纸面弯矩包络 980 段和抵抗弯矩 10 段，坐标误差小于 0.001 mm')

if __name__=='__main__':
    resistance()
    shear()
    service()
    length=quantities()
    if '--numbers' not in sys.argv:
        cad(length)
        documents()
    print('\n'.join('通过　'+s for s in results))
    print('以上核对仅确认课程模型及图表一致性。题设与规范差异详见计算书附录 A。')

