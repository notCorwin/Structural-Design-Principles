"""课程设计独立复核。不导入 beam 或 drawing。
python3 verify.py --numbers  仅用标准库复算题设工况
python3 verify.py            增验 PDF 与 DXF 实体（需 PyMuPDF、ezdxf）
刻意使用不同算法校验变形、应力、钢筋切点和包络。仅针对本题，不判断实际工程合规性。
"""
from collections import Counter
from itertools import groupby
from math import dist, hypot, isclose, pi, radians, sqrt
from types import SimpleNamespace
import argparse
from pathlib import Path

from project import ROOT, BOOK, CAD, MOMENT, PLAN, SCORE, GUIDE, read_data, select, check_archive, release_files
from guide import guide

OUT = ROOT.parent
db = read_data()
info, raw_geo, raw_load = select(db["原始资料"])
# 完全从原表回算组合值、截面和跨度，独立于主算算法。
length0, span = [round(float(v)*1000) for v in raw_geo[1:3]]
depth, flange, web, edge, root = map(int,raw_geo[3:])
half, projection = span/2, (length0-span)/2
hf0 = (edge+root)/2
effective = min(flange,web+12*hf0,span/3)
base,people,traffic,traffic0,vend,vmid = map(float,raw_load[2:8])
mat = SimpleNamespace(**db["材料"])
cfg = SimpleNamespace(**db["构造"])
sv = SimpleNamespace(**db["抗剪设计"])
lift = SimpleNamespace(**db["起吊主拉"])
geo = SimpleNamespace(**db['几何'])
steel = db['钢筋']
main = [v for v in db['弯筋'] if v['layer']]
change = [v["low"] for v in main]
bottom = depth - cfg.a1
covers = (cfg.a1-cfg.do/2, cfg.a1-cfg.d/2)
atie = 2*pi*(cfg.dt/2)**2
results: list[str] = []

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
            (integrate(lambda y:web*f(y),t,extent,4) if extent>t else 0))

def transformed(width,t,As,h0,E=mat.Ec):
    # 按深度积分，用压区和钢筋的一阶矩求根，不使用二次方程显式解。
    equiv=mat.Es*As/E
    residual=lambda x:concrete(width,t,x,lambda y:x-y)-equiv*(h0-x)
    x=zero(residual,0,h0)
    I=concrete(width,t,x,lambda y:(x-y)**2)+equiv*(h0-x)**2
    return x,I

Mu0=base*1.2+(traffic+0.75*people)*1.4
Mf=base+0.7*traffic0+0.4*people
Mq=base+0.4*(traffic0+people)
A1=pi*(cfg.d/2)**2
def M(u,peak=Mu0):return peak*(1-(1-u/half)**2)
def V(u):return vmid+(1-u/half)*(vend-vmid)
def As(k):return 2*k*A1
def height(k):return (bottom+(bottom-cfg.do*(k-1)))/2
def capacity(k,F=mat.fcd,B=effective):
    x=mat.fs*As(k)/(F*B)
    return F*B*x*(height(k)-x/2)*1e-6

def resistance():
    p=db['题设与组合']
    for key,v in zip(('Md','Ms','Ml','V0','Vc','G','Qp','Qi','Q','cover','nominal'),
                     (Mu0,Mf,Mq,vend,vmid,base,people,traffic,traffic0,*covers)):
        eq(p[key],v,key)
    for key,v in zip(('L0','L','H','a','h','bi','b','edge','root','hef','bf'),
                     (length0,span,half,projection,depth,flange,web,edge,root,hf0,effective)):
        eq(db['几何'][key],v,key)
    clear=db['保护层与净距']
    eq(clear['side']+cfg.dw+cfg.dt+clear['tie_gap']+cfg.do/2+cfg.z,web/2)
    eq(clear['main_side'],web/2-cfg.z-cfg.do/2)
    eq(clear['tie_gap'],cfg.stR-cfg.dt/2-cfg.do/2)
    eq(clear['bottom'],covers[0]-cfg.dt)
    eq(clear['net'],2*cfg.z-cfg.do)
    check(clear['tie_gap']>=0,'主筋与箍筋相交')
    for k in range(2,7):
        r=db['正截面'][str(k)]
        eq(r['As'],As(k));eq(r['h0'],height(k))
        eq(r['x']*effective*mat.fcd,As(k)*mat.fs)
        eq(r['Mu'],capacity(k))
        if r['inter'] is not None: eq(M(r['inter']),capacity(k))
        else: check(capacity(k)>Mu0,'缺少理论交点')
    tangent=[b+10.5*cfg.d*(sqrt(2)-1) for b in change]
    # 只计已完全水平的主筋。包络单调，核对每段右端极限即可。
    flex=[]
    for k,t in enumerate(tangent+[half],start=2):
        r=capacity(k)-M(t)
        check(r>0,'水平主筋抗力不足')
        flex.append(r)
        if k==6:break
        bc=db['弯点检查'][k-2]
        eq(r,bc['reserve'])
        eq(t,db['裂缝'][k-2]['u'])
        eq(t,db['起吊正弯矩'][k-2]['t'])
        check(bc['un']>change[k-2]-height(1)+depth/2+k*cfg.do,'轴交点位置错误')
        check((bc['uf'] or half)-t>height(k+1)/2,'弯起距离不足')
    for row in db['画图坐标']:
        u=row['u']
        eq(row['Md'],M(u));eq(row['Ms'],M(u,Mf));eq(row['Ml'],M(u,Mq))
        eq(row['V'],V(u));eq(row['X'],u/geo.xscale);eq(row['Yd'],row['Md']/geo.mscale)
        eq(row['Yr'],row['Mr']/geo.mscale)
        check(row['Mr']>=row['Mu_only']-1e-5>=row['Md']-1e-5,'抵抗弯矩图不包络')
    results.append(f'内力与抗弯  5 级抗力、4 个交点。只计水平筋的最小余量 {min(flex):.2f} kN·m')

def shear():
    bds=db['弯筋']
    cs=sorted([(depth/2,'h/2'),(sv.uchange,'变箍')]+[(r['low'],r['id']) for r in bds])
    eq(sv.Vprime,V(depth/2));eq(sv.Vcs0,V(depth/2)*sv.xi)
    eq(sv.Vchange,V(sv.uchange));eq(sv.rho,atie/(web*sv.sv2))
    check([r['id'] for r in bds]==['N7','N3','N4','N5','N8','N6'],'斜筋顺序')
    for i,(r,ss) in enumerate(zip(bds,db['剪力分配'])):
        if i:
            eq(ss['overlap'],bds[i-1]['low']-r['up'])
            check(ss['overlap']>=0,'斜筋空档')
        eq(r['low']-r['up'],r['y']-r['ytop'])
        eq(r['cross'],r['low']-r['y']+depth/2)
        demand=max(0,V(depth/2 if not i else bds[i-1]['low'])-V(depth/2)*sv.xi)
        eq(ss['need'],demand*1000*sqrt(2)/(.75*mat.fs))
        check(ss['need']<=ss['have'],'斜筋面积不足')
    eq(db['抗剪设计']['Vmax'],.51e-3*sqrt(mat.fcu)*web*height(6))
    eq(db['抗剪设计']['Vlim'],.50e-3*mat.ftd*web*height(6))
    check(len(db['斜截面'])==8,'斜截面数量')
    def vc(h0,p,pitch):
        return (.45e-3*1.1*web*h0)*sqrt((2+.6*p)*atie*mat.fv*sqrt(mat.fcu)/(pitch*web))
    for i,r in enumerate(db['斜截面']):
        a,label=cs[i];t=r['t'];eq(a,r['s']);check(label==r['label'],'斜截面标号')
        kt=2+sum(t>=v for v in change)
        kb=2+sum(a>v for v in change)
        eq(r['h0'],height(kt))
        eq(t-a,.6*min(1000*M(t)/V(t),3*height(kt)))
        eq(r['M'],M(t));eq(r['V'],V(t))
        p=min(2.5,100*As(kb)/(web*height(kb)))
        eq(p,r['p']);eq(r['Vcs'],vc(height(kt),p,sv.sv2))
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
        eq(area,r['Asb']);eq(r['Vsb'],.75*mat.fs*area/sqrt(2)*.001)
        eq(r['Vu'],r['Vcs']+r['Vsb']);check(r['Vcs']>V(t),'单独混凝土及箍筋复核')
    floor=100*As(2)/(web*height(2))
    for u,pitch,limit in ((0,sv.sv1,sv.dense),(sv.uchange,sv.sv2,sv.Vfloor)):
        eq(vc(height(6),floor,pitch),limit)
        check(limit>V(u),'区段抗力下界')
    results.append('斜截面  8 个投影方程及斜段相交、两区段抗剪下限均通过')


def service():
    area=concrete(flange,hf0,depth,lambda y:1)
    eq(db["数量"]["混凝土m3"],area*length0*1e-9)
    over=lift.lift/1000
    w=lift.gs*area*1e-6*lift.dyn
    react=w*length0/2000
    eq(geo.A,area);eq(lift.qk,w);eq(lift.R,react);eq(lift.Vt,react-w*over)
    pos=db['起吊正弯矩']; neg=db['起吊负弯矩']
    peakstress=0
    for k,r in enumerate(pos+[neg],2):
        if r is neg:
            ht=depth-cfg.top
            x,I=transformed(web,0,2*pi*(cfg.d9/2)**2,ht)
            ytip=ht
            z=over
        else:
            ht=height(k)
            x,I=transformed(effective,hf0,As(k),ht)
            ytip=bottom
            z=(r['t']+projection)/1000
        Mt=react*(z-over)-w*z*z/2
        eq(r['M'],Mt);eq(r['x'],x);eq(r['I'],I)
        eq(r['sc'],abs(Mt)*1e6*x/I)
        eq(r['ss'],abs(Mt)*1e6*(ht-x)/I*mat.Es/mat.Ec)
        eq(r['sb'],abs(Mt)*1e6*(ytip-x)/I*mat.Es/mat.Ec)
        peakstress=max(peakstress,r['sb'])
        check(r['sc']<.8*mat.fck and r['sb']<.75*mat.fsk,'短暂状态应力')
    tau=db['起吊主拉']
    eq(tau['tau'],(react-w*over)*1000/(web*(height(6)-pos[-1]['x']/3)))
    eq(tau['taus'],atie*.75*mat.fvk/(web*sv.sv2))
    check(tau['tau']<min(tau['taus'],mat.ftk),'中性轴处主拉应力')
    results.append(f'吊装  积分求开裂截面，6 个控制点。底层钢筋最大 {peakstress:.2f} MPa，吊点 N9 拉应力 {neg["ss"]:.4f} MPa')

    def cracks(k,u,delta,c):
        af=As(k)
        rho=af/(2*web*(depth-height(k)))
        mm=M(u,Mf+delta)
        return ((mm+.5*M(u,Mq+delta))*1e6/(.87*af*height(k)*mat.Es)
                *(c+1.3*cfg.d)/(.36+1.7*max(.01,min(.1,rho))))
    for k,r in enumerate(db['裂缝'],2):
        eq(r['ms'],M(r['u'],Mf));eq(r['Ate'],2*web*(depth-height(k)))
        for cover,key in zip(covers,('w','nom')):
            eq(r[key],cracks(k,r["u"],0,cover))
            check(r[key]<.2,'题设裂缝')
    # 全截面和开裂截面按深度积分。挠度用跨中施加单位力后的虚功积分，
    # 不调用主算的等效均布荷载挠度公式。
    for r in [db['挠度']]+db['对照']:
        basic='edge' not in r
        E,ft,eta=(mat.Ec,mat.ftk,db["挠度"]["eta"]) if basic else (32500,2.4,1.45)
        hf=(r.get('edge',edge)+root)/2
        dg=(hf-hf0)*(flange-web)*1e-6*lift.gs
        deltam=dg*(span/1000)**2/8
        add=(mat.Es/E-1)*As(6)
        prop=lambda f:concrete(flange,hf,depth,f)+add*f(height(6))
        y=zero(lambda y:prop(lambda z:y-z),0,depth)
        I0=prop(lambda z:(z-y)**2)
        S=concrete(flange,hf,y,lambda z:y-z)
        x,Icr=transformed(flange,hf,As(6),height(6),E)
        Mcr=2*ft*S/1e6
        rr=(Mcr/(Mf+deltam))**2
        invB=rr/(.95*E*I0)+(1-rr)/(E*Icr)
        disp=lambda peak:2*eta*integrate(lambda x:M(x,peak)*1e6*x/2*invB,0,half)
        dq=disp(Mf-base);dG=disp(base+deltam)
        eq(r['wq'],dq);eq(r['cam'],dG+.5*dq)
        if basic:
            for key,val in [('y',y),('x',x),('I0',I0),('I',Icr),('Mcr',Mcr),
                            ('S0',S),('B',1/invB),('wl',dq+dG),('wg',dG)]:
                eq(r[key],val,key)
            check(dq<span/600 and dq+dG>span/1600,'挠度或预拱度')
            results.append(f'正常使用  5 段裂缝、虚功积分核挠度。活载 {dq:.3f} mm，计算预拱度 {r["cam"]:.3f} mm')
        else:
            eq(r['M'],1.1*(Mu0+1.2*deltam));eq(r['Mu'],capacity(6,18.4,web+12*hf))
            eq(r['Vcon'],length0/1000*concrete(flange,hf,depth,lambda z:1)*1e-6)
            for cc,key in zip(covers,('w','wn')):
                eq(r[key],max(cracks(ck['k'],ck['u'],deltam,cc) for ck in db['裂缝']))
    check(db['对照'][1]['wn']>.2,'对照工况裂缝超限应单列')
    results.append('对照  两组增量工况均复现，单独保存，不计入主算')


def quantities():
    check(len(steel)==14,'材料编号遗漏')
    stations=db['箍筋站位']
    waist=db["腹板侧筋"]
    n1=round((sv.uchange+projection-cfg.first)/sv.sv1)
    n2=round((half-sv.uchange)/sv.sv2)
    eq(sv.n1,n1);eq(sv.n2,n2)
    wing=list(range(cfg.wing_first,length0,cfg.wing_pitch))
    check(cfg.wing_stations==wing,'翼板横筋站位')
    count=[2]*6+[4,4,2,2*(n1+n2)+1,2*len(waist['N11']),len(wing),2*len(cfg.wing_z),4*len(waist['N14'])]
    ds=[cfg.d]*6+[cfg.dh,cfg.dh,cfg.d9,cfg.dt,cfg.dw,cfg.d12,cfg.d13,cfg.dw]
    bases={v['id']:v for v in db['弯筋']}
    leg=bottom-cfg.do-3*cfg.d-cfg.top-cfg.od9/2
    length=[span-2*cfg.endxc+2*leg+pi*rr for rr in (3*cfg.d+cfg.do,3*cfg.d)]
    for j in range(3,9):
        r=bases[f'N{j}']
        # 先累计未倒圆的理论路径，再一次扣除所有圆角的折线弧差。
        rr=10.5*ds[j-1]
        cut=rr*(sqrt(2)-1)
        b=r['low'];u=r['up'];t=b+cut
        nsides=2 if j<7 else 1
        net=(cfg.tail if j<7 else 10*cfg.dh)+cut + hypot(b-u,r['y']-r['ytop'])
        net=(net+rr*pi/2-4*cut)*nsides
        net+=span-2*b if j<7 else 20*cfg.dh+cut
        length.append(net)
        eq(r['length'],net);eq(r['tang'],t)
    straight=length0-2*cfg.first
    tie=2*(bottom-cfg.top)+2*cfg.z+(135+90)*2*pi/180*cfg.stR+2*cfg.hook_tail
    length.extend([straight,tie,straight,flange-2*cfg.first,straight,cfg.extra_len])
    groups={}

    masses=Counter()
    for i,(bar,qty,diam,ll) in enumerate(zip(steel,count,ds,length),1):
        check((bar['no'],bar['num'],bar['d'])==(i,qty,diam),'钢筋表规格与根数')
        eq(bar['length'],ll);eq(bar['lm'],ll*qty/1000)
        mass=qty*ll*pi*(diam/2)**2*mat.density*1e-9
        eq(bar['kg'],mass)
        grade=info['tie'] if i in (10,11,14) else info['main']
        check(bar['mat']==grade and bar['id']==f'N{i}','材料牌号或编号')
        masses[grade]+=mass
        group=groups.setdefault((grade,diam),Counter())
        group['kg']+=mass
        group['lm']+=ll*qty/1000
    for grade,mass in masses.items():eq(db['数量']['分级质量kg'][grade],mass)
    eq(sum(masses.values()),db['数量']['总kg'])
    for row in db['数量']['分规格']:
        group=groups.pop((row['mat'],row['d']))
        eq(group['kg'],row['kg']);eq(group['lm'],row['lm']);eq(group['kg']/group['lm'],row['unit'])
    check(not groups,'计算书分规格汇总有遗漏')
    eq(stations[0],cfg.first-projection);eq(stations[-1],span+projection-cfg.first)
    check([v-u for u,v in zip(stations,stations[1:])]==[sv.sv1]*n1+[sv.sv2]*(2*n2)+[sv.sv1]*n1,'箍筋布置')
    results.append(f'材料  {len(steel)} 个编号、{len(db["数量"]["分规格"])} 种规格及 {len(stations)} 道箍筋。质量 {sum(masses.values()):.2f} kg，{info["concrete"]} {db["数量"]["混凝土m3"]:.5f} m³')
    return length


def cad(length):
    import ezdxf
    doc=ezdxf.readfile(OUT/CAD)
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
                eq(e.dxf.radius, {1:cfg.r1,2:cfg.r2,7:10.5*cfg.dh,8:10.5*cfg.dh,10:cfg.stR}.get(idx,10.5*cfg.d))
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
    check(any(f"{db['数量']['总kg']:.2f} kg" in z for z in labels),'CAD 质量合计')
    for layout in (m,page):
        content=' '.join(t.dxf.text for t in layout.query('TEXT'))
        for word in (info['student'],info['name'],info['main'],info['tie'],'第 8.2 节'):
            check(word in content,'CAD 题签或说明缺少 '+word)
    mesh=sorted(ent.dxf.center.x for ent in m.query("CIRCLE")
                if ent.dxf.layer=='S-MESH' and abs(ent.dxf.center.y+2850+cfg.wing_top)<1e-5)
    check(mesh==[x-projection for x in cfg.wing_stations],'DXF 翼板横筋站位')
    results.append(f'DXF  {sum(ids.values())} 条带编号中心线，含所有 14 种大样。最大净长差 {maxerror:.1e} mm，审计无错误或修复')
    results.append(f'DXF  1∶1 毫米模型、{len(ties)} 道箍筋、A3 1∶1 布局和材料表均已核对')

def documents():
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    mm=25.4/72
    read={}
    sizes={SCORE:(210,297,1),BOOK:(210,297,23),MOMENT:(500,350,1),PLAN:(420,297,1)}
    check({p.name for p in OUT.glob('*.pdf')}==set(sizes),'成果目录需要且仅需要四份正式 PDF')
    for no,(name,(w,h,count)) in enumerate(sizes.items(),1):
        doc=fitz.open(OUT/name)
        check(len(doc)==count,'页数')
        pages=[]
        for page in doc:
            eq(page.rect.width*mm,w,ab=.001)
            eq(page.rect.height*mm,h,ab=.001)
            s=page.get_text()
            check(info['name'] in s and info['student'] in s,'姓名 / 学号')
            check('�' not in s and 'TEMP' not in s,'缺字或占位页')
            for box in page.get_text('blocks'):
                check(page.rect.contains(fitz.Rect(box[:4])),'文字超出图幅')
            pages.append(s)
        read[no]=pages
        if no==2:
            expected=['I','II','III','IV','V','VI']+[f'{n:02}' for n in range(1,16)]
            check([s.strip().splitlines()[-1] for s in pages[2:]]==expected,'正文编页')
            check([row[2] for row in doc.get_toc()]==list(range(2,count+1)),'书签页码')
            destinations=[i for i,_ in groupby(link['page']+1 for link in doc[1].get_links())]
            check(destinations==[3,7]+list(range(9,count+1)),'目录实际跳转目标')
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
            check((30,108.7,round(30+half/geo.xscale,3),108.7) in lines,'M-01 半跨长度')
            x0=round(30-projection/geo.xscale,3)
            check((x0,30,x0,round(30+depth/geo.xscale,3)) in lines,'M-01 梁高')
            origin_x,origin_y=30,120
            mline=next(o for o in objects if len(o['items'])==int(half/10))
            rline=next(o for o in objects if len(o['items'])==10)
            # 对真正绘出的矢量折线反算全部顶点（相对原点与缩放量）。
            for j,item in enumerate(mline['items'],1):
                check(item[0]=='l','包络折线')
                eq(item[2].x*mm,origin_x+j*10/geo.xscale,ab=.001)
                eq(item[2].y*mm,origin_y+M(j*10)/geo.mscale,ab=.001)
            pts=[(0,capacity(2))]
            for k,bar in enumerate([v for v in db['弯筋'] if v['layer']],3):
                pts.extend([(bar['cross'],capacity(k-1)),(bar['low'],capacity(k))])
            pts.append((half,capacity(6)))
            for item,(u,v) in zip(rline['items'],pts):
                eq(item[2].x*mm,origin_x+u/geo.xscale,ab=.001)
                eq(item[2].y*mm,origin_y+v/geo.mscale,ab=.001)
        doc.close()
    cover=db['保护层与净距']
    df=db['挠度']
    cr=db['裂缝'][-1]
    amount=db['数量']
    def contains(text,values,where):
        text=''.join(text.split())
        for v in values:
            check(''.join(str(v).split()) in text,f'{where} 缺少 {v}')
    def fmt(*values):
        return [f'{v:.2f}' for v in values]
    for p,values in {
        1:[info['title'],info['teacher'],info['className'],info['major'],info['course']],
        3:[info['teacher'],info['week'],info['cohort'].replace('-','—'),*raw_geo[1:]],
        4:[*raw_load[2:8],info['main'],info['concrete'],info['grade'],info['env']],
        9:[*raw_load[2:8],f'{Mu0:.4f}',*fmt(Mf,Mq)],
        10:[*fmt(db['初选']['As'],As(6)),f"{cover['tie_gap']:.1f}",f'{cfg.z-cfg.do/2:.1f}',int(effective)],
        11:[*fmt(capacity(6),cover['waist'],cover['waist_end']),f"{cover['net']:.1f}"],
        12:[*fmt(sv.Vmax,sv.Vcs0,sv.svmax),len(db['箍筋站位'])],
        13:[f"{r['low']:.1f}" for r in db['弯筋']],
        14:fmt(Mu0,*[capacity(k) for k in range(2,7)]),
        15:fmt(*[r['reserve'] for r in db['弯点检查']]),
        16:fmt(sv.Vfloor,sv.dense,*[r['Vu'] for r in db['斜截面']]),
        17:[f'{lift.qk:.4f}',f'{lift.Mpos:.3f}',f'{lift.Vt:.3f}'],
        18:[*fmt(db['起吊正弯矩'][-1]['sb']),f"{db['起吊负弯矩']['ss']:.4f}",f'{lift.tau:.3f}',f'{lift.taus:.3f}'],
        19:[f"{cr['w']:.5f}",f"{cr['nom']:.5f}"],
        20:fmt(df['Mcr'],df['y'],df['x']),
        21:[f"{df['wq']:.3f}",f"{df['cam']:.3f}",df['adopt'],df['quarter']],
        22:[*fmt(amount['总kg'],*amount['分级质量kg'].values()),f"{amount['混凝土m3']:.5f}"],
        23:[f"{cr['w']:.5f}",'8.2','8.3',info['grade'],info['concrete']]
    }.items():
        contains(read[2][p-1],values,f'计算书 PDF 第 {p} 页')
    contains(read[1][0],[info['grade'],info['concrete'],info['main'],f"序号 {info['group']}"],'评分表')
    for row in amount['分规格']:
        spec=f"{row['mat']}{row['d']}{row['lm']:.3f}{row['unit']:.4f}{row['kg']:.2f}"
        contains(read[2][21],[spec],'计算书钢筋规格汇总')
    for r in steel:
        row=(f"{r['id']}{r['name']}{r['mat']}{r['d']}{r['num']}"
             f"{r['length']/1000:.3f}{r['lm']:.3f}{r['kg']:.2f}")
        contains(read[4][0],[row],'配筋图钢筋明细表')
    for no in (3,4):
        contains(read[no][0],[f"{r['low']:.1f}" if not r['layer'] else f"{r['low']:.0f}"
                              for r in db['弯筋']],'两图弯点里程')
    contains(read[3][0],['第 3.4 节',f'{Mu0:.4f}',*fmt(Mu0,M(half/2),Mu0/geo.mscale,capacity(6)/geo.mscale)],'M-01')
    contains(read[4][0],['第 8.2 节',df['adopt'],df['quarter'],*fmt(amount['总kg']),
                         info['className'],info['teacher'],info['grade'],info['concrete']],'S-01')
    results.append(f'PDF  {len(read)} 份共 {sum(map(len,read.values()))} 页，身份、幅面、目录、书签、各页关键值和钢筋表一致')
    results.append(f'M-01  图幅与网格均为 500 × 350 mm，逐格 1 mm。校准尺 100 mm，半跨 {half/geo.xscale:g} mm，梁高 {depth/geo.xscale:g} mm')
    results.append(f'M-01  逐点检查纸面弯矩包络 {int(half/10)} 段和抵抗弯矩 10 段，坐标误差小于 0.001 mm')

def main_check():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numbers",action="store_true",help="只复核数值，使用标准库")
    parser.add_argument("--zip",type=Path,help="额外核对指定压缩包与当前成果目录")
    args=parser.parse_args()
    resistance()
    shear()
    service()
    length=quantities()
    if not args.numbers:
        cad(length)
        documents()
        check((OUT/GUIDE).read_text(encoding="utf-8")==guide(db),"使用说明需要重新生成")
        manifest=set(release_files(OUT).values())
        for folder,pattern in ((ROOT,"*.typ"),(ROOT/"插图","*.pdf"),(OUT,"*.dxf")):
            check(set(folder.glob(pattern))=={p for p in manifest if p.parent==folder and p.match(pattern)},
                  f"{folder.name} 缺少文件或含有多余的 {pattern} 文件")
        results.append("使用说明、正式排版源文件与插图清单一致")
    if args.zip:
        count=check_archive(OUT,args.zip.expanduser())
        results.append(f"压缩包内 {count} 个文件与正式成果逐字节一致")
    print("\n".join('通过　'+s for s in results))
    print('以上核对仅确认课程模型及图表一致性。题设与规范差异详见计算书第 8.2 节。')


if __name__=='__main__':
    main_check()
