"""课程设计独立复核。不导入 beam 或 drawing。
python3 verify.py --numbers  仅用标准库复算题设工况
python3 verify.py            增验 PDF 与 DXF 实体（需 PyMuPDF、ezdxf）
刻意使用不同算法校验变形、应力、钢筋切点和包络。仅针对本题，不判断实际工程合规性。
"""
from collections import Counter
from math import ceil, floor, dist, hypot, isclose, pi, radians, sqrt, sin, cos
from types import SimpleNamespace
import argparse
from pathlib import Path

from project import (ROOT, BOOK, CAD, MOMENT, PLAN, SCORE, GUIDE, AUDIT, TASK,
                     PLAN_SIZE, read_data, select, check_archive, release_files)
from guide import guide, audit_record, book_sections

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

def automation():
    """独立核对选筋、构造坐标、放样选择、自动判定和正文使用的控制值。"""
    import operator
    ops = {">":operator.gt, ">=":operator.ge, "<":operator.lt, "<=":operator.le}
    checks = db['自动验算']
    for key, test in checks.items():
        check(test['ok'] is True and ops[test['op']](test['value'],test['limit']), '判定不符 '+key)
    plan = SimpleNamespace(**db['布置选择'])
    ctrl = db['控制值']
    trial = db['初选']
    cover = db['题设与组合']['cover_min']
    h0 = depth - (cover+cfg.dt+.07*depth)
    x = zero(lambda y:mat.fcd*effective*y*(h0-y/2)-Mu0*1e6,0,hf0)
    eq(trial['x'],x);eq(trial['As'],Mu0*1e6/(mat.fs*(h0-x/2)))
    eq(trial['limit'],mat.fcd*effective*hf0*(h0-hf0/2)*1e-6)
    work = cover + plan.allowance
    valid = []
    for row in db['试配']:
        od, dia, k = row['od'],row['d'],row['k']
        axis = ceil(work+cfg.dt+od/2)
        qty = 2*k
        area = qty*pi*(dia/2)**2
        h0 = depth - sum(axis+j*od for j in range(k))/k
        ratio = max(.01,min(.1,area/(2*web*(depth-h0))))
        width = (Mf+.5*Mq)*1e6*(axis-od/2+1.3*dia)/(.87*h0*area*mat.Es*(.36+1.7*ratio))
        stress_area = mat.fs*area
        mu = stress_area*(h0-stress_area/(2*mat.fcd*effective))*1e-6
        gap = web-2*(work+cfg.dw+cfg.dt+od)
        for key,val in [('bars',qty),('As',area),('a',axis),('h0',h0),('Mu',mu),('w',width),('gap',gap)]:
            eq(row[key],val,'试配 '+key)
        nominal = width*(axis+.8*dia)/(axis-od/2+1.3*dia)
        eq(row['nom'],nominal,'试配公称直径裂缝')
        ok = mu>=Mu0 and max(width,nominal)<=.20 and gap>=max(40,1.25*dia)
        check(row['ok']==ok,'试配可行性')
        if ok and k==plan.support_layers+len(plan.lower_targets):
            valid.append(row)
    chosen=db['选筋']['chosen']
    check(valid and chosen==min(valid,key=lambda r:r['As']),'试配未选中可行方案中面积最小的一组')
    check((chosen['d'],chosen['od'],chosen['a'],chosen['k'])==(cfg.d,cfg.do,cfg.a1,len(cfg.rise)),'选筋未同步至布置')
    eq(cfg.side_z,web/2-work-cfg.dw/2)
    eq(cfg.z,web/2-work-cfg.dw-cfg.dt/2-cfg.stR)
    eq(cfg.wing_top,ceil(work+cfg.od10/2))
    eq(cfg.wing_long,ceil((cfg.wing_top+(cfg.od10+cfg.od8)/2)*10)/10)
    eq(cfg.extra_len,sv.uchange+projection-cfg.first+plan.end_extension)
    eq(cfg.wing_first,(length0-(len(cfg.wing_stations)-1)*cfg.wing_pitch)/2)
    for item in db['弯点范围']:
        bar=next(b for b in db['弯筋'] if b['id']==item['id'])
        at=bar['low'] if bar['layer'] else bar['up']
        step=plan.setout_step
        choices=range(ceil(item['lower']/step),floor(item['upper']/step)+1)
        eq(item['station'],at)
        target=item['target'] if item['target'] is not None else (item['lower']+item['upper'])/2
        eq(abs(at-target),min(abs(j*step-target) for j in choices))
        if bar['layer']:
            check(at<=item['crack_limit'],'弯点超过裂缝控制位置')
        check(item['lower']<=at<=item['upper'] and isclose(at/step,round(at/step)),'弯点放样范围')
    for key,field in [('crack','w'),('nominal','nom')]:
        peak=max(db['裂缝'],key=lambda r:r[field])
        check(ctrl[key]==peak,'裂缝控制截面')
        eq(checks[key]['value'],peak[field])
    check(ctrl['weakest']==min(db['弯点检查'],key=lambda r:r['reserve']),'抗弯控制截面')
    eq(checks['reserve']['value'],ctrl['weakest']['reserve'])
    eq(checks['overlap']['value'],min(r['overlap'] for r in db['剪力分配'][1:]))
    eq(checks['flex']['value'],capacity(chosen['k']));eq(checks['flex']['limit'],Mu0)
    eq(checks['deflection']['value'],db['挠度']['wq'])
    results.append(f"自动计算  {len(db['试配'])} 组试配、{len(db['弯点范围'])} 个弯点、{len(checks)} 项数值判定及控制截面")


def end_distance(tip,center,radius,first,last):
    """分别在 N7 的 45° 圆弧和有限斜直段上搜索到 N3 端头的最近点。"""
    x,y=tip
    cx,cy=center
    def nearest(point):
        lo,hi=0.,1.
        for _ in range(80):
            left,right=(2*lo+hi)/3,(lo+2*hi)/3
            if dist(tip,point(left)) <= dist(tip,point(right)):
                hi=right
            else:
                lo=left
        return dist(tip,point((lo+hi)/2))
    def arc(t):
        return cx+radius*sin(t*pi/4),cy-radius*cos(t*pi/4)
    eq(dist(arc(1),first),0,'N7 弧线与斜段连接')
    check(x>cx and cy-radius<y<last[1],'梁端两筋相对位置异常')
    # N3 直段必须从 N7 立面投影的跨中侧起始，否则二者最小投影距离为零。
    entry=cy-sqrt(radius**2-(x-cx)**2) if x<first[0] else first[1]+x-first[0]
    check(entry>y,'N3 上直段与 N7 投影相交')
    diagonal=nearest(lambda t:(first[0]+t*(last[0]-first[0]),first[1]+t*(last[1]-first[1])))
    return hypot(cfg.z-cfg.z7,min(nearest(arc),diagonal))


def support():
    n3,n7=main[0],db['弯筋'][0]
    eq(n7['up'],0,'N7 顶部弯折点应在支座中心')
    r=10.5*cfg.d7
    offset=r*(1-1/sqrt(2))
    tip=n3['low']-(bottom-2*cfg.do-n3['ytop'])-10.5*cfg.d*(sqrt(2)-1)-10*cfg.d
    eq(n3['start'],tip,'N3 端头里程')
    eq(n3['ytop'],cfg.top+(cfg.od9+cfg.do)/2,'N3 上直段高度')
    eq(n7['ytop'],cfg.top7,'N7 上直段高度')
    axis=end_distance((tip,n3['ytop']),(-r*(sqrt(2)-1),cfg.top7+r),r,
                      (offset,cfg.top7+offset),(n7['low']-offset,n7['y']-offset))
    radii=(cfg.do+cfg.od7)/2
    detail=db['保护层与净距']
    eq(detail['end_axis'],axis,'梁端最小轴距')
    eq(detail['end_radii'],radii,'梁端外半径之和')
    eq(detail['end_gap'],axis-radii,'梁端外径包络余量')
    eq(db['自动验算']['end_gap']['value'],axis-radii,'N3 与 N7 判定')
    eq(cfg.d7,n7["diameter"],"首排斜筋直径")
    eq(cfg.top7,n7["ytop"],"N7 距顶")
    eq(n7["y"],bottom-cfg.do-cfg.rise7,"N7 下端与 N2 相对位置")
    eq(hypot(cfg.z-cfg.z7,cfg.top7-cfg.top),(cfg.od9+cfg.od7)/2,"N7 与 N9 贴靠",ab=.06)
    eq(hypot(cfg.z-cfg.z7,cfg.rise7),(cfg.do+cfg.od7)/2,"N7 与 N2 贴靠",ab=.10)
    check(2*cfg.z7-cfg.od7>=40,"N7 横向净距不足")
    # 分别取 N1、N2 的上端，在 N7 上直段搜索对应的最近投影点。
    top_end=n7['up']-n7['cut']
    for radius in (cfg.r1,cfg.r2):
        axis_u=cfg.endxc-radius
        check(n7['start']<=axis_u<=top_end and top_end-axis_u>radii,"N7 与竖筋位置需另行复核")
        g=dist((axis_u,cfg.z,cfg.endtop),(axis_u,cfg.z7,n7['ytop']))-radii
        eq(g,db['自动验算']['upturn']['value'],"N7 至竖筋端头包络")
        check(g>=0,"N7 与竖筋端部外径包络重叠")
    # 独立校验箍筋 135° 弯钩直尾与 N7、N8、N3~N6、N9 的净距及首箍与 N1 竖肢净距。
    hk0=(-cfg.z+cfg.stR/sqrt(2),cfg.top-cfg.stR/sqrt(2))
    hk1=(hk0[0]+cfg.hook_tail/sqrt(2),hk0[1]+cfg.hook_tail/sqrt(2))
    def seg_dist(pt):
        dx,dy=hk1[0]-hk0[0],hk1[1]-hk0[1]
        t=max(0.,min(1.,((pt[0]-hk0[0])*dx+(pt[1]-hk0[1])*dy)/(dx*dx+dy*dy)))
        return dist(pt,(hk0[0]+t*dx,hk0[1]+t*dy))
    g_hk_n7=seg_dist((-cfg.z7,cfg.top7))-(cfg.dt+cfg.od7)/2
    g_hk_n8=seg_dist((-cfg.zaux,cfg.aux_top))-(cfg.dt+cfg.od_aux)/2
    g_hk_main=seg_dist((-cfg.z,cfg.upper_main))-(cfg.dt+cfg.do)/2
    g_hk_n9=cfg.stR-cfg.dt/2-cfg.od9/2
    eq(detail['hook_n7'],g_hk_n7,'箍钩与 N7 净距')
    eq(detail['hook_n8'],g_hk_n8,'箍钩与 N8 净距')
    eq(detail['hook_min'],min(g_hk_n7,g_hk_n8,g_hk_main,g_hk_n9),'箍钩最小净距')
    check(detail['hook_min']>=0,'箍筋弯钩与上部钢筋相碰')
    eq(detail['stirrup_end'],cfg.first-cfg.dt/2,'首箍端面保护层')
    eq(detail['upturn_tie'],(projection-cfg.first-cfg.dt/2)-(-cfg.endxc+cfg.r1+cfg.do/2),'N1 竖肢与首箍净距')
    check(detail['upturn_tie']>=0,'N1 竖直段与首道箍筋相碰')
    # 从端部自由体计算 M(s)，二分求内侧零点，独立于主算显式公式。
    def Mlift(s):
        return lift.R*max(s-lift.lift,0)/1000-lift.qk*(s/1000)**2/2
    zero_s=zero(Mlift,lift.lift,length0/2)
    eq(cfg.d7_max, (projection - db["题设与组合"]["cover_min"]) / (20 + 10.5 * (sqrt(2) - 1)), "N7 最大允许直径")
    eq(lift.zero,zero_s,"起吊弯矩零点")
    for branch in ("full", "end"):
        pts = db["起吊弯矩曲线"][branch]
        check(len(pts) >= 50, f"起吊弯矩曲线 {branch} 采样点不足")
        for s_mm, mval in pts:
            eq(mval, Mlift(min(s_mm, length0 - s_mm)), f"起吊弯矩曲线 {branch} s={s_mm}")
    eq(lift.margin,projection+tip-zero_s,"N3 上直段正弯矩区余量")
    check(Mlift(projection+tip)>0,"N3 端头进入负弯矩区")
    check(len(db["端部锚固"])==len(db["弯筋"]),"弯筋锚固记录不全")
    for v,w in zip(db["弯筋"],db["端部锚固"]):
        check(v["id"]==w["id"],"锚固编号")
        D=v["diameter"]
        u=projection+v["start"]
        t=projection+v["up"]-v["R"]*(sqrt(2)-1)
        eq(w["tip"],u);eq(w["tangent"],t);eq(w["leg"],t-u);eq(w["Mtip"],Mlift(u))
        eq(w["margin"],u-zero_s)
        k=20 if v["id"]=="N7" or Mlift(u)<=0 else 10
        eq(w["factor"],k);eq(w["required"],k*D)
        check(t-u+1e-8>=k*D and u>=db["题设与组合"]["cover_min"],"上直段锚固或端面距离不足")
        check(2*v["R"]-D>=20*D,"弯曲内径不足")
        if not v["layer"]:check(v["stop"]-v["tang"]+1e-8>=20*D,"下直段锚固不足")
        eq(w["weld"],5*D);eq(w["overlap"],t-max(u,cfg.first))
        check(min(w["overlap"],v["straight"])>=5*D,"侧焊布置长度不足")
    results.append(f'上直段  零点距端 {zero_s:.2f} mm，N3 余量 {lift.margin:.2f} mm，逐排核对端部长度、弯径、焊缝及箍钩净距')
    check(axis>=radii,'N3 与 N7 外径包络重叠')
    results.append(f'梁端  N3 上端距支座 {tip:.2f} mm，N7 与 N3、N1/N2、箍钩净余 {axis-radii:.2f}、{detail["upturn_gap"]:.2f}、{g_hk_n7:.2f} mm')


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

def projection_trace(r,s):
    """从控制里程和弯点分段独立计算每轮投影，核对反算下端及上端更新。"""
    steps=r['trace']
    check(bool(steps),'缺少斜截面反算记录')
    eq(r['initial'],height(2+sum(s>=x for x in change)),'初估投影长度')
    expected=s+r['initial']
    eq(r['t0'],expected,'试定上端')
    for i,row in enumerate(steps,1):
        t=row['t']
        if row.get('bisected'):
            check(i==len(steps) and r['iterations']>=i-1,'分段求根应单列终值')
        else:
            eq(t,expected,'第 %d 轮上端'%i)
        h0=height(2+sum(t>=x for x in change))
        m=M(t)/(V(t)*h0/1000)
        c=.6*min(m,3)*h0
        for key,value in (('M',M(t)),('V',V(t)),('h0',h0),('m',m),('C',c),('back',t-c)):
            eq(row[key],value,f"{r['label']} 第 {i} 轮 {key}")
        expected=s+c
    if not steps[-1].get('bisected'):
        check(r['iterations']==len(steps),'迭代轮数与反算记录不符')
    eq(steps[-1]['t'],r['t'],'最终上端')
    eq(steps[-1]['C'],r['C'],'最终投影长度')
    eq(steps[-1]['back'],s,'回代下端',rt=0,ab=1e-8)

def shear():
    bds=db['弯筋']
    cs=sorted([(depth/2,'h/2'),(sv.uchange,'变箍')]+[(r['low'],r['id']) for r in bds])
    check(.6<=sv.xi<=1,"剪力分配比例异常")
    eq(sv.Vprime,V(depth/2));eq(sv.Vcs0,V(depth/2)*sv.xi)
    eq(sv.Vchange,V(sv.uchange));eq(sv.rho,atie/(web*sv.sv2))
    eq(V(sv.usplit),sv.Vcs0);eq(V(sv.ucon),sv.Vlim)
    pct=min(2.5,100*As(2)/(web*height(2)))
    svmax=(.45**2)*(1.1*height(2)/1000/sv.Vcs0)**2*(2+.6*pct)*sqrt(mat.fcu)*atie*mat.fv*web
    eq(sv.svmax,svmax)
    eq(sv.spacing_limit,min(svmax,depth/2,400,atie/(web*.0014)))
    check(0<sv.sv1<sv.sv2<=sv.spacing_limit and sv.uchange>=depth,'配箍分区及间距')
    check([r['id'] for r in bds]==['N7','N3','N4','N5','N8','N6'],'斜筋顺序')
    for i,(r,ss) in enumerate(zip(bds,db['剪力分配'])):
        if i:
            eq(ss['overlap'],bds[i-1]['low']-r['up'])
            check(ss['overlap']>=0,'斜筋空档')
        eq(r['low']-r['up'],r['y']-r['ytop'])
        eq(r['cross'],r['low']-r['y']+depth/2)
        demand=max(0,V(depth/2 if not i else bds[i-1]['low'])-V(depth/2)*sv.xi)
        eq(ss['need'],demand*1000*sqrt(2)/(.75*mat.fs))
        eq(ss['have'],2*pi*(r['diameter']/2)**2,'斜筋实配面积')
        check(ss['need']<=ss['have'],'斜筋面积不足')
    eq(db['抗剪设计']['Vmax'],.51e-3*sqrt(mat.fcu)*web*height(6))
    eq(db['抗剪设计']['Vlim'],.50e-3*mat.ftd*web*height(6))
    check(len(db['斜截面'])==8,'斜截面数量')
    def vc(h0,p,pitch):
        return (.45e-3*1.1*web*h0)*sqrt((2+.6*p)*atie*mat.fv*sqrt(mat.fcu)/(pitch*web))
    for i,r in enumerate(db['斜截面']):
        a,label=cs[i];t=r['t'];eq(a,r['s']);check(label==r['label'],'斜截面标号')
        projection_trace(r,a)
        kt=2+sum(t>=v for v in change)
        kb=2+sum(a>v for v in change)
        eq(r['h0'],height(kt))
        eq(r['m'],1000*M(t)/V(t)/height(kt))
        eq(r['m_used'],min(3,r['m']))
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
    results.append(f"斜截面  8 处共 {sum(len(r['trace']) for r in db['斜截面'])} 条反算记录、下端回代、斜段相交及两区段抗剪下限均通过")


def service():
    area=concrete(flange,hf0,depth,lambda y:1)
    eq(db["数量"]["混凝土m3"],area*length0*1e-9)
    over=lift.lift/1000
    w=lift.gs*area*1e-6*lift.dyn
    react=w*length0/2000
    eq(geo.A,area);eq(lift.qk,w);eq(lift.R,react);eq(lift.Vt,react-w*over)
    pos=db['起吊正弯矩']; neg=db['起吊负弯矩']
    eq(lift.Mneg,neg['M'],'吊点负弯矩')
    eq(lift.Mpos,pos[-1]['M'],'起吊跨中弯矩')
    peakstress=0
    arms=[]
    for k,r in enumerate(pos+[neg],2):
        if r is neg:
            ht=depth-cfg.top
            A9=2*pi*(cfg.d9/2)**2
            x,I=transformed(web,0,A9,ht)
            ytip=depth-cfg.wing_long
            check(0 < x <= depth-root and x < ht < ytip,'吊点压区或 N9、N13 层位异常')
            eq(neg['h13'],ytip,'N13 距梁底高度')
            eq(neg['nAs'],mat.Es/mat.Ec*A9,'N9 换算面积')
            eq(neg['web_clear'],depth-root-x,'吊点压区距翼板根余量')
            y_plain=zero(lambda y0:concrete(flange,hf0,depth,lambda yy:y0-yy),0,depth)
            S_plain=concrete(flange,hf0,y_plain,lambda yy:y_plain-yy)
            eq(neg['Mcr_top'],2*mat.ftk*S_plain/1e6,'吊点顶缘素混凝土开裂弯矩')
            # 从悬臂合力、三角形压应力图独立反算，不依赖 Icr 或弯矩单位换算。
            arm=ht-x/3
            eq(neg['z9'],arm,'吊点内力臂')
            force=w*lift.lift*(lift.lift/2)/arm  # 1 kN/m = 1 N/mm
            eq(neg['ss']*A9,force,'N9 拉力')
            eq(neg['sc']*web*x/2,force,'梁底压区合力')
            eq(neg['sb'],neg['ss']*(ytip-x)/(ht-x),'N13 同曲率估算')
            z=over
        else:
            ht=height(k)
            x,I=transformed(effective,hf0,As(k),ht)
            ytip=bottom
            z=(r['t']+projection)/1000
        arms.append(ht-x/3)
        Mt=react*(z-over)-w*z*z/2
        eq(r['M'],Mt);eq(r['x'],x);eq(r['I'],I)
        eq(r['sc'],abs(Mt)*1e6*x/I)
        eq(r['ss'],abs(Mt)*1e6*(ht-x)/I*mat.Es/mat.Ec)
        eq(r['sb'],abs(Mt)*1e6*(ytip-x)/I*mat.Es/mat.Ec)
        peakstress=max(peakstress,r['sb'])
        check(r['sc']<.8*mat.fck and r['sb']<.75*mat.fsk,'短暂状态应力')
    eq(db['自动验算']['steel']['value'],peakstress,'起吊最大拉应力')
    tau=db['起吊主拉']
    eq(tau['zmin'],min(arms))
    eq(tau['tau'],(react-w*over)*1000/(web*min(arms)))
    eq(tau['taus'],atie*.75*mat.fvk/(web*sv.sv2))
    trigger=tau['tau']>.25*mat.ftk
    check(db['控制值']['tie_check']==trigger==('tie_stress' in db['自动验算']),'起吊箍筋触发条件')
    check(tau['tau']<mat.ftk and (not trigger or tau['tau']<=tau['taus']),'中性轴处主拉应力')
    results.append(f'吊装  6 个截面，最大拉应力 {peakstress:.2f} MPa。吊点内力平衡，N9 为 {neg["ss"]:.4f} MPa，N13 同曲率估算 {neg["sb"]:.4f} MPa')

    def cracks(k,u,delta,c):
        af=As(k)
        rho=af/(2*web*(depth-height(k)))
        mm=M(u,Mf+delta)
        return ((mm+.5*M(u,Mq+delta))*1e6/(.87*af*height(k)*mat.Es)
                *(c+1.3*cfg.d)/(.36+1.7*max(.01,min(.1,rho))))
    for k,r in enumerate(db['裂缝'],2):
        eq(r['ms'],M(r['u'],Mf));eq(r['Ate'],2*web*(depth-height(k)))
        eq(r['rho'],As(k)/r['Ate']);eq(r['rho_used'],max(.01,min(.1,r['rho'])))
        for cover,key in zip(covers,('w','nom')):
            eq(r[key],cracks(k,r["u"],0,cover))
            check(r[key]<=.2,'题设裂缝')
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
        rr=min(1.,(Mcr/(Mf+deltam))**2)
        invB=rr/(.95*E*I0)+(1-rr)/(E*Icr)
        disp=lambda peak:2*eta*integrate(lambda x:M(x,peak)*1e6*x/2*invB,0,half)
        dq=disp(Mf-base);dG=disp(base+deltam)
        need=dq+dG>span/1600
        eq(r['wq'],dq);eq(r['cam'],dG+.5*dq if need else 0.)
        if basic:
            for key,val in [('y',y),('x',x),('I0',I0),('I',Icr),('Mcr',Mcr),
                            ('S0',S),('B',1/invB),('wl',dq+dG),('wg',dG)]:
                eq(r[key],val,key)
            eq(r['r'],rr);eq(r['limit'],span/600);eq(r['threshold'],span/1600)
            eq(r['quarter_factor'], 0.75, '四分点抛物线系数')
            eq(r['adopt'],round(r['cam'],1));eq(r['quarter'],round(r['quarter_factor']*r['adopt'],1))
            check(dq<=span/600 and need==r['need'] and r['cracked']==(Mf>Mcr),'挠度或预拱度')
            results.append(f'正常使用  5 段裂缝、虚功积分核挠度。活载 {dq:.3f} mm，计算预拱度 {r["cam"]:.3f} mm')
        else:
            width=min(flange,web+12*hf,span/3)
            eq(r['M'],1.1*(Mu0+1.2*deltam));eq(r['Mu'],capacity(6,18.4,width))
            reserve=[capacity(i,18.4,width)-M(u,r['M']) for i,u in
                     enumerate([v['tang'] for v in main]+[half],start=2)]
            eq(r['minFlex'],min(reserve))
            for point,key in [(0,'Va'),(depth/2,'V'),(sv.uchange,'Vb')]:
                eq(r[key],1.1*(V(point)+1.2*dg*(half-point)/1000))
            for key,ratio in [('Ra',sv.dense),('Rb',sv.Vfloor)]:
                eq(r[key],ratio*(40/mat.fcu)**.25)
            eq(r['Vcon'],length0/1000*concrete(flange,hf,depth,lambda z:1)*1e-6)
            for cc,key in zip(covers,('w','wn')):
                eq(r[key],max(cracks(ck['k'],ck['u'],deltam,cc) for ck in db['裂缝']))
    above=sum(max(r['w'],r['wn'])>.2 for r in db['对照'])
    results.append(f"对照  复算 {len(db['对照'])} 组增量工况，裂缝超限 {above} 组，单独保存，不计入主算")


def quantities():
    check(len(steel)==14,'材料编号遗漏')
    stations=db['箍筋站位']
    waist=db["腹板侧筋"]
    n1=round((sv.uchange+projection-cfg.first)/sv.sv1)
    n2=round((half-sv.uchange)/sv.sv2)
    eq(sv.n1,n1);eq(sv.n2,n2)
    wing=[cfg.wing_first+j*cfg.wing_pitch for j in range(1+round((length0-2*cfg.wing_first)/cfg.wing_pitch))]
    eq(wing[0]+wing[-1],length0)
    check(cfg.wing_stations==wing,'翼板横筋站位')
    count=[2]*6+[4,4,2,2*(n1+n2)+1,2*len(waist['N11']),len(wing),2*len(cfg.wing_z),4*len(waist['N14'])]
    ds=[cfg.d]*6+[cfg.d7,cfg.dh,cfg.d9,cfg.dt,cfg.dw,cfg.d12,cfg.d13,cfg.dw]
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
        net=(cfg.tail if j<7 else (db["布置选择"]["upper7"] if j==7 else 10*cfg.dh))+cut + hypot(b-u,r['y']-r['ytop'])
        net=(net+rr*pi/2-4*cut)*nsides
        net+=span-2*b if j<7 else (db["布置选择"]["lower7"] if j==7 else 20*cfg.dh)+cut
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


def wysiwyg_closure():
    """逐项核对计算书书面代入值：仅用正文印出的中间位数代入书面公式，结果须与印出终值末位一致。"""
    def match(val, exact, nd, name):
        a, b = f"{val:.{nd}f}", f"{exact:.{nd}f}"
        check(a == b, f"书面公式闭合偏差 {name}：印出中间值代入得 {a}，终值为 {b}")
    R = round
    tr, mid, sup = db["初选"], db["正截面"]["6"], db["正截面"]["2"]
    det, df, neg = db["保护层与净距"], db["挠度"], db["起吊负弯矩"]
    lmid = db["起吊正弯矩"][-1]
    inc = next(r for r in db["斜截面"] if r["label"] == "h/2")
    n3 = main[0]
    As6_3 = R(mid["As"], 3)
    n6 = R(mat.n, 6)
    # 2.1 & 2.2
    tx = tr["h0"] - sqrt(tr["h0"]**2 - 2*R(Mu0, 4)*1e6/(mat.fcd*effective))
    match(tx, tr["x"], 4, "2.1 试配 x")
    match(mat.fcd*effective*R(tr["x"], 4)/mat.fs, tr["As"], 2, "2.1 试配 As")
    match(mat.fs*As6_3*1e-3, db["控制值"]["force"], 2, "2.2 fsd*As")
    match(mat.fs*As6_3/(mat.fcd*effective), mid["x"], 3, "2.2 x")
    match(R(mid["x"], 3)/mid["h0"], mid["xi"], 4, "2.2 xi")
    match(mat.fs*As6_3*(mid["h0"] - R(mid["x"], 3)/2)*1e-6, mid["Mu"], 2, "2.2 Mu")
    match(As6_3/(web*mid["h0"])*100, mid["p"], 4, "2.2 rho_跨中")
    match(R(sup["As"], 2)/(web*R(sup["h0"], 1))*100, sup["p"], 4, "2.2 rho_支点")
    match(0.004*det["overwidth"]*(edge + R(det["inner"], 2))/2, det["required"], 2, "2.2 A_需")
    # 3.1 & 3.2
    Vp3, Vcs3 = R(sv.Vprime, 3), R(sv.Vcs0, 3)
    Asv3 = R(cfg.Asv, 3)
    match(sv.xi*Vp3, sv.Vcs0, 3, "3.1 V'_cs")
    match((1 - sv.xi)*Vp3, sv.Vsb0, 3, "3.1 V'_sb")
    sv_calc = (db["计算系数"]["sv_factor"]*1e-6*sv.alpha**2*(2 + 0.6*R(sup["pc"], 4))*sqrt(mat.fcu)
               *Asv3*mat.fv*web*R(sup["h0"], 1)**2 / (db["题设与组合"]["g0"]*Vcs3)**2)
    match(sv_calc, sv.svmax, 2, "3.1 s_{v,max}")
    match(Asv3/(web*sv.sv2)*100, sv.rho*100, 4, "3.1 rho_sv")
    sh0 = db["剪力分配"][0]
    match(max(0, Vp3 - Vcs3), sh0["V"], 3, "3.2 V_{sb,1}")
    match(R(sh0["V"], 3)/(0.75e-3*mat.fs*sin(pi/4)), sh0["need"], 2, "3.2 A_{sb,1}")
    # 3.4 & 3.5
    match(R(n3["up"], 1) - R(n3["cut"], 2) - n3["legs"], n3["start"], 2, "3.4 N3 u_端")
    match(R(det["end_axis"], 2) - (cfg.do + cfg.od7)/2, det["end_gap"], 2, "3.4 s_净")
    for tag, step in (("首轮", inc["trace"][0]), ("终轮", inc["trace"][-1])):
        m_c = 1e3*R(step["M"], 4)/(R(step["V"], 4)*R(step["h0"], 1))
        match(m_c, step["m"], 4, f"3.5 {tag} m")
        match(0.6*min(3, R(step["m"], 4))*R(step["h0"], 1), step["C"], 2, f"3.5 {tag} C")
    vcs_c = 0.45e-3*sv.alpha*web*R(inc["h0"], 1)*sqrt((2 + 0.6*R(inc["p"], 4))*sqrt(mat.fcu)*R(sv.rho, 6)*mat.fv)
    match(vcs_c, inc["Vcs"], 2, "3.5 V_cs")
    match(0.75e-3*mat.fs*R(inc["Asb"], 2)*sin(pi/4), inc["Vsb"], 2, "3.5 V_sb")
    match(R(inc["Vcs"], 2) + R(inc["Vsb"], 2), inc["Vu"], 2, "3.5 V_u")
    # 4.1 & 4.2
    match(n6*As6_3, db["控制值"]["transformed"], 2, "4.1 n*As")
    nAs2 = R(db["控制值"]["transformed"], 2)
    match((nAs2 + (effective - web)*hf0)/web, lmid["aa"], 3, "4.1 a")
    match((2*nAs2*mid["h0"] + (effective - web)*hf0**2)/web, lmid["bb"], 2, "4.1 b_1")
    match(sqrt(R(lmid["aa"], 3)**2 + R(lmid["bb"], 2)) - R(lmid["aa"], 3), lmid["x"], 3, "4.1 x_0")
    xmid3 = R(lmid["x"], 3)
    Imid_c = (effective*xmid3**3 - (effective - web)*(xmid3 - hf0)**3)/3 + nAs2*(mid["h0"] - xmid3)**2
    match(Imid_c/1e10, lmid["I"]/1e10, 5, "4.1 I_cr")
    Imid_p = R(lmid["I"]/1e10, 5)*1e10
    Mpos3 = R(lift.Mpos, 3)
    match(Mpos3*1e6*xmid3/Imid_p, lmid["sc"], 2, "4.2.1 sigma_c")
    match(n6*Mpos3*1e6*(mid["h0"] - xmid3)/Imid_p, lmid["ss"], 2, "4.2.1 sigma_s")
    match(n6*Mpos3*1e6*(bottom - xmid3)/Imid_p, lmid["sb"], 2, "4.2.1 sigma_N1")
    As9_3 = R(cfg.As9, 3)
    match(n6*As9_3, neg["nAs"], 2, "4.2.2 n*As9")
    nAs9_2 = R(neg["nAs"], 2)
    htop = R(depth - cfg.top, 1)
    match(sqrt((nAs9_2/web)**2 + 2*nAs9_2*htop/web) - nAs9_2/web, neg["x"], 2, "4.2.2 x_0")
    xneg2 = R(neg["x"], 2)
    Ineg_c = web*xneg2**3/3 + nAs9_2*(htop - xneg2)**2
    match(Ineg_c/1e9, neg["I"]/1e9, 4, "4.2.2 I_cr")
    Ineg_p = R(neg["I"]/1e9, 4)*1e9
    Mneg6 = R(abs(neg["M"]), 6)
    match(Mneg6*1e6*xneg2/Ineg_p, neg["sc"], 4, "4.2.2 sigma_c")
    match(n6*Mneg6*1e6*(htop - xneg2)/Ineg_p, neg["ss"], 4, "4.2.2 sigma_N9")
    match(n6*Mneg6*1e6*(R(neg["h13"], 1) - xneg2)/Ineg_p, neg["sb"], 4, "4.2.2 sigma_N13")
    match(mid["h0"] - xmid3/3, lift.zmin, 2, "4.2.4 z_min")
    match(R(lift.Vt, 3)*1e3/(web*R(lift.zmin, 2)), lift.tau, 3, "4.2.4 tau")
    match(0.75*mat.fvk*Asv3/(web*sv.sv2), lift.taus, 3, "4.2.4 tau_sv")
    # 5.1 - 5.3
    C2_5 = R(db["题设与组合"]["C2"], 5)
    for row in db["裂缝"]:
        rho_u = R(row["rho_used"], 5) if row["rho_used"] == row["rho"] else R(row["rho_used"], 2)
        sig3 = R(row["sig"], 3)
        for cov, key in zip(covers, ("w", "nom")):
            wc = C2_5*sig3*(R(cov, 1) + R(1.3*cfg.d, 1))/(mat.Es*(0.36 + 1.7*rho_u))
            match(wc, row[key], 5, f"5.3 k={row['k']} {key}")
    # 6.1 & 6.2
    match((n6 - 1)*As6_3, df["steel"], 2, "6.1 dAs")
    dAs2 = R(df["steel"], 2)
    A_b, A_f = web*depth, (flange - web)*hf0
    match(A_b + A_f + dAs2, df["area"], 2, "6.1 A_0")
    A02 = R(df["area"], 2)
    match((A_b*depth/2 + A_f*hf0/2 + dAs2*mid["h0"])/A02, df["y"], 3, "6.1 y_0")
    y3 = R(df["y"], 3)
    I0_c = web*depth**3/12 + A_b*(depth/2 - y3)**2 + (flange - web)*hf0**3/12 + A_f*(y3 - hf0/2)**2 + dAs2*(mid["h0"] - y3)**2
    match(I0_c/1e11, df["I0"]/1e11, 6, "6.1 I_0")
    S0_c = (flange*y3**2 - (flange - web)*(y3 - hf0)**2)/2
    match(S0_c/1e8, df["S0"]/1e8, 5, "6.1 S_0")
    I0_p, S0_p = R(df["I0"]/1e11, 6)*1e11, R(df["S0"]/1e8, 5)*1e8
    match(I0_p/(depth - y3)/1e8, df["W0"]/1e8, 5, "6.1 W_0")
    W0_p = R(df["W0"]/1e8, 5)*1e8
    match(2*S0_p/W0_p, df["gamma"], 5, "6.1 gamma")
    match(R(df["gamma"], 5)*mat.ftk*W0_p*1e-6, df["Mcr"], 2, "6.1 M_cr")
    match(0.95*mat.Ec*I0_p/1e15, df["B0"]/1e15, 5, "6.2 B_0")
    Icr6_p = R(df["I"]/1e10, 5)*1e10
    match(mat.Ec*Icr6_p/1e15, df["Bcr"]/1e15, 5, "6.2 B_cr")
    match((R(df["Mcr"], 2)/R(Mf, 2))**2, df["r"], 5, "6.2 r")
    B0_p, Bcr_p, r5 = R(df["B0"]/1e15, 5), R(df["Bcr"]/1e15, 5), R(df["r"], 5)
    match(B0_p/(r5 + R(df["one_minus_r"], 5)*B0_p/Bcr_p), df["B"]/1e15, 5, "6.2 B")
    B_p = R(df["B"]/1e15, 5)*1e15
    match(5*R(Mf, 2)*1e6*span**2*df["eta"]/(48*B_p), df["wl"], 3, "6.2 w_l")
    wl3 = R(df["wl"], 3)
    match(wl3*base/R(Mf, 2), df["wg"], 3, "6.2 w_G")
    wg3 = R(df["wg"], 3)
    match(wl3 - wg3, df["wq"], 3, "6.2 w_Q")
    match(wg3 + 0.5*R(df["wq"], 3), df["cam"], 3, "6.2 f_0")
    # 7.1 & 7.2
    lt4, ls3, la3 = R(n3["cut"], 4), R(n3["oblique"], 3), R(n3["arcs"], 3)
    match(sqrt(2)*R(n3["D"], 1) - 2*lt4, n3["oblique"], 3, "7.1 N3 l_s")
    match(span - 2*(n3["low"] + lt4) + 2*(n3["legs"] + ls3 + la3), n3["length"], 2, "7.1 N3 L_3")
    match(2*R(n3["length"], 2)*R(steel[2]["unit"], 6)/1000, steel[2]["kg"], 2, "7.2 m_3")
    for row in db["数量"]["分规格"]:
        match(R(row["lm"], 3)*R(row["unit"], 6), row["kg"], 2, f"7.2 分规格 {row['mat']} d{row['d']}")
    results.append("书面闭合  第 2～7 节全部书面公式与表格按印出中间位数代入均逐位闭合")


def cad_support(bars):
    """检查 DXF 纵剖面和骨架的两端，平移整根钢筋也不能绕过长度校验。"""
    for level in (-2850,-5450):
        def local(v,right):
            return (span-v.x if right else v.x,level-v.y)
        def row(i):
            return [q for q in bars[i] if level-depth<q[0][1]<level]
        check(len(row(3))==1 and len(row(7))==2,'DXF 梁端钢筋数量')
        mainsegs=list(row(3)[0].virtual_entities())
        for right,n7 in enumerate(sorted(row(7),key=lambda q:q[0][0])):
            end=mainsegs[-1 if right else 0].dxf
            tip=local(end.end if right else end.start,right)
            eq(tip[0],main[0]['start'],'DXF N3 端头里程')
            eq(tip[1],main[0]['ytop'],'DXF N3 端头距顶')
            segs=list(n7.virtual_entities())
            left=local(segs[0].dxf.start,right)
            eq(left[0]+projection,db['端部锚固'][0]['tip'],'DXF N7 端面距离')
            eq(dist(segs[0].dxf.start,segs[0].dxf.end),db['布置选择']['upper7'],'DXF N7 上直段')
            eq(dist(segs[-1].dxf.start,segs[-1].dxf.end),db['布置选择']['lower7'],'DXF N7 下直段')
            eq(dist(end.start,end.end),cfg.tail,'DXF N3 上直段')
            arc,line=segs[1:3]
            center=local(arc.dxf.center,right)
            first=local(line.dxf.start,right)
            last=local(line.dxf.end,right)
            eq(first[1]-first[0],cfg.top7,'DXF N7 上折点')
            eq(last[1]-last[0],cfg.top7,'DXF N7 斜段方向')
            axis=end_distance(tip,center,arc.dxf.radius,first,last)
            eq(axis,db['保护层与净距']['end_axis'],'DXF 两端 N3 与 N7 轴距')
    results.append('DXF  纵剖面与骨架左右两端的 N3 端头、N7 弯弧及斜段位置一致')


def cad_n8_detail(page):
    """核对 N8 大样的放大弯弧。下料长仍由 1:1 模型校验。"""
    bars=[e for e in page.query('LWPOLYLINE[layer=="S-DIAG"]') if e.has_arc and len(e)==6]
    check(len(bars)==1,'A3 缺少 N8 斜筋圆弧大样')
    n8=next(i for i in db['弯筋'] if i['no']==8)
    bar=bars[0]
    top,first,slope,last,foot=bar.virtual_entities()
    for arc in (first,last):
        check(arc.dxftype()=='ARC','N8 大样上下端均应为圆弧')
        eq(arc.dxf.radius*10,n8['R'],'N8 大样弯弧 1:10')
        eq((arc.dxf.end_angle-arc.dxf.start_angle)%360,45,'N8 弯弧转角')
    check(bar[1][4]<0<bar[3][4],'N8 大样弯弧方向')
    eq(dist(top.dxf.start,top.dxf.end)*50,n8['legs'],'N8 上直段')
    eq(dist(foot.dxf.start,foot.dxf.end)*50,n8['straight'],'N8 下直段')
    diag=slope.dxf.end-slope.dxf.start
    eq(diag.x,-diag.y,'N8 斜段方向')
    eq((top.dxf.end.y-foot.dxf.start.y)*50,n8['y']-n8['ytop'],'N8 折点高差')
    check(any('弯弧 1:10' in t.dxf.text for t in page.query('TEXT')),'N8 大样未标注弯弧比例')
    results.append('DXF  N8 展开大样两端弯弧 1∶10，斜段方向、折点高差和两端直段均已核对')


def cad(length):
    import ezdxf
    doc=ezdxf.readfile(OUT/CAD)
    auditor=doc.audit()
    check(not auditor.errors and not auditor.fixes,'CAD 文件需修复')
    check(doc.units==4,'模型未使用 mm')
    check(doc.header.get('$TILEMODE')==0,'DXF 应默认打开 S-01 A3 打印布局')
    ds=doc.dimstyles.get('TBEAM_MM')
    eq(ds.dxf.dimlfac,1.0,'TBEAM_MM 标注比例因子')
    check(ds.dxf.dimdsep==ord('.'),'TBEAM_MM 小数点分隔符')
    page=doc.layouts.get('S-01 A3')
    cad_n8_detail(page)
    props=page.dxf_layout.dxf
    eq(props.paper_width,PLAN_SIZE[0]);eq(props.paper_height,PLAN_SIZE[1])
    eq(props.scale_numerator,props.scale_denominator)
    m=doc.modelspace()
    for name,lo in (('Model',m),('S-01 A3',page)):
        check(len(list(lo.query('WIPEOUT')))==0,f'DXF {name} 不应含 WIPEOUT 遮罩')
        ltypes={e.dxf.linetype for e in lo.query('LINE') if e.dxf.hasattr('linetype')}
        check({'CENTER2','DASHED2'}<=ltypes,f'DXF {name} 应使用原生 CENTER2/DASHED2 线型')
    # 核验 S-01 A3 内图框严格满足 GB 50162 / GB/T 50001 A3（左 25、上右下各 5 -> 390×287 mm）
    frame_ok=False
    for pl in page.query('LWPOLYLINE'):
        if pl.dxf.layer=='S-FRAME' and pl.closed:
            xs=sorted({round(pt[0],2) for pt in pl.get_points()})
            ys=sorted({round(pt[1],2) for pt in pl.get_points()})
            if xs==[25.0,415.0] and ys==[5.0,292.0]:
                frame_ok=True
    check(frame_ok,'DXF S-01 A3 内图框未符合 GB A3（25/5/5/5）')
    # 核验模型空间与 A3 布局空间全部关联 DIMENSION 实体文本：无 100 倍误差、无逗号小数点、关键尺寸齐全
    def dim_texts(lo):
        out=[]
        for dim in lo.query('DIMENSION'):
            blk=doc.blocks.get(dim.dxf.geometry)
            out.extend(e.dxf.text for e in blk if e.dxftype() in ('TEXT','MTEXT'))
        return out
    m_dims=dim_texts(m); p_dims=dim_texts(page)
    check(len(m_dims)>=50 and len(p_dims)>=40,'DXF 关联尺寸标注数量不足')
    check(all(',' not in t for t in m_dims+p_dims),'DXF 尺寸标注不应含欧洲逗号小数点')
    for bad in (str(length0*100),str(depth*100),str(flange*100),str(web*100)):
        check(bad not in m_dims and bad not in p_dims,f'DXF 尺寸标注存在 100 倍换算错误：{bad}')
    check(str(length0) in m_dims,'DXF 模型缺少预制全长标注')
    for req in (str(depth),str(flange),str(web),str(edge),str(root),f'{projection:g}',f'{cfg.first:g}',f'{cfg.endleg:g}'):
        check(req in m_dims and req in p_dims,f'DXF 缺少关联尺寸标注：{req}')
    check(any(str(length0//2) in t and str(length0) in t for t in p_dims),'DXF S-01 A3 缺少半梁长/全长关联标注')
    check(any(f'{half:g}' in t and str(span) in t for t in p_dims),'DXF S-01 A3 缺少半跨/全跨关联标注')
    for req in (f'{web/2-cfg.z:g}',f'{2*cfg.z:g}',f'{cfg.a1:g}'):
        check(req in p_dims,f'DXF S-01 A3 下缘详图缺少关联尺寸标注：{req}')
    for req in (f'{cfg.zerox:g}',f'{cfg.stH:g}',f'{cfg.stW:g}'):
        check(req in m_dims,f'DXF 模型大样缺少关联尺寸标注：{req}')
    ids=Counter()
    end_bars={3:[],7:[]}
    maxerror=0.
    for q in m:
        if not q.has_xdata('TBEAM'): continue
        label,ldata=q.get_xdata('TBEAM')
        idx=int(label.value[1:])
        check(q.dxftype()=='LWPOLYLINE','大样应为可编辑多段线')
        if idx in end_bars:
            end_bars[idx].append(q)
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
                eq(e.dxf.radius, {1:cfg.r1,2:cfg.r2,7:10.5*cfg.d7,8:10.5*cfg.dh,10:cfg.stR}.get(idx,10.5*cfg.d))
        expect=([90,90] if idx<3 else [45]*4 if idx<=6 else [45]*2 if idx<=8
                else [135,90,90,135] if idx==10 else [])
        check(sweep==expect,f'N{idx} 圆弧角度')
        ids[idx]+=1
        eq(ldata.value,along);eq(length[idx-1],along)
        maxerror=max(maxerror,abs(length[idx-1]-along))
    check(set(ids)==set(range(1,15)),'CAD 钢筋编号不全')
    cad_support(end_bars)
    ties=sorted(e.dxf.start.x for e in m.query('LINE') if e.dxf.layer=='S-TIES')
    check(ties==db['箍筋站位'],'DXF 箍筋站位')
    labels=Counter(t.dxf.text for t in page.query('TEXT'))
    for r in steel:
        for s in (r['id'],f"{r['kg']:.2f}",f"{r['lm']:.3f}",f"{r['length']/1000:.3f}",f"{r['unit']:.4f}"):
            check(s in labels,'CAD 钢筋表缺少 '+s)
    for g_kg in (*db['数量']['分级质量kg'].values(),db['数量']['总kg']):
        check(f"{g_kg:.2f}" in labels,f'CAD 钢筋表缺少汇总质量 {g_kg:.2f}')
    for layout in (m,page):
        content=' '.join(t.dxf.text for t in layout.query('TEXT'))
        for word in (info['student'],info['name'],info['main'],info['tie'],'第 8.2 节',
                     f"N3 上端距支座中心 {main[0]['start']:.2f}"):
            check(word in content,'CAD 题签或说明缺少 '+word)
    mesh=sorted(ent.dxf.center.x for ent in m.query("CIRCLE")
                if ent.dxf.layer=='S-MESH' and abs(ent.dxf.center.y+2850+cfg.wing_top)<1e-5)
    check(mesh==[x-projection for x in cfg.wing_stations],'DXF 翼板横筋站位')
    results.append(f'DXF  {sum(ids.values())} 条带编号中心线，含所有 14 种大样。最大净长差 {maxerror:.1e} mm，审计无错误或修复')
    results.append(f'DXF  1∶1 模型（{len(m_dims)} 处关联标注）与 A3 布局（{len(p_dims)} 处关联标注、GB 图框、零 WIPEOUT）及 {len(ties)} 道箍筋均已核对')

def check_contents(doc, pages):
    """按书签层级独立推算编号，逐行核对印刷目录、页脚、跳转坐标和正文标题。"""
    toc = doc.get_toc(simple=False)
    check(toc[0][:3] == [1, '目录', 2] and toc[1][2] == 3, '目录与正文书签顺序异常')
    check(not any('任务书' in t or '指导书' in t for _, t, _, _ in toc), '计算书不应包含前置任务书或指导书')
    body_p = toc[1][2]
    contents = doc[1]
    links = contents.get_links()
    check(len(links) == len(toc) - 1, '目录条目与正文书签数量不符')
    numbers = []
    section_pages = {}
    for (level, title, pg, dest), link in zip(toc[1:], links):
        check(1 <= level <= min(4, len(numbers) + 1), f'书签层级跳级或越界 {title}')
        numbers = numbers[:level - 1] + [numbers[level - 1] + 1 if level <= len(numbers) else 1]
        key = '.'.join(map(str, numbers))
        check(title.split(maxsplit=1)[0] == key, f'标题编号应为 {key}，实际为 {title}')
        marker = ''.join(title.split())
        check(marker in ''.join(pages[pg - 1].split()), f'书签所在页缺少正文标题 {title}')
        printed = ''.join(contents.get_textbox(link['from']).split())
        check(printed == marker + f'{pg - body_p + 1:02d}', f'目录标题或页码有误 {title}')
        check(link.get('page') == pg - 1, f'目录跳转页有误 {title}')
        # PyMuPDF 读取命名目标时的纵坐标以 PDF 左下角为原点。
        y = link['to'].y
        if link.get('nameddest'):
            y = doc[pg - 1].rect.height - y
        eq(y, dest['to'].y, f'目录跳转位置 {title}', ab=.1)
        section_pages[key] = pg
    check([k for k in section_pages if '.' not in k] == list('12345678'), '正文章号不符')
    check({k.count('.') for k in section_pages} == {0, 1, 2, 3}, '目录未覆盖四级标题')
    check(list(section_pages.values()) == sorted(section_pages.values()), '书签页码未单调递增')
    results.append(f'计算书目录  四级编号、{len(links)} 条目录与正文标题、页码和书签跳转位置一致')

    # 父节的数值及结论可以位于子节内，切分时保留子节内容。
    sections = book_sections([item[:3] for item in toc])
    joined = ''.join(''.join(p.split()) for p in pages[body_p - 1:])
    sec = {}
    pos = 0
    indices = []
    for key, title, _, _ in sections:
        marker = ''.join(title.split())
        idx = joined.find(marker, pos)
        check(idx >= 0, f'计算书正文缺少标题 {marker}')
        indices.append(idx)
        pos = idx + len(marker)
    indices.append(len(joined))
    for i, (key, _, _, stop) in enumerate(sections):
        sec[key] = joined[indices[i]:indices[stop]]
    sec['cover'] = ''.join(pages[0].split())
    return body_p, section_pages, sec


def check_conclusions(doc, section_pages, sec):
    """正文各节要写出判定。总结表逐项核对比较式、判定及其动态回链目标。"""
    statements = {
        '2.1': ('满足初算要求',),
        '2.2': ('主筋横向净距满足要求', '跨中抗弯满足要求', '满足最小配筋率要求', '满足构造要求'),
        '3.1': ('腹板尺寸满足抗剪要求', '间距及配箍率均满足要求'),
        '3.2': ('各排斜筋实配面积均满足要求', '相邻斜段均有搭叠'),
        '3.3': ('抵抗弯矩均不小于相应的设计弯矩',),
        '3.4': ('斜截面抗弯满足要求', '均无碰撞'),
        '3.5': ('斜截面抗剪满足要求', '不计斜筋时两区仍满足抗剪要求'),
        '4.2': ('正应力均满足限值要求', '腹板主拉应力满足限值要求', '抗剪满足要求')
            if db['控制值']['tie_check'] else ('正应力均满足限值要求', '无需另验箍筋'),
        '5': ('跨中裂缝宽度满足限值要求', f"均满足{db['自动验算']['crack']['limit']:.2f}mm的限值要求"),
        '6.2': ('满足限值要求',),
        '8': ('主要验算结论', '不能据此判定耐久性合格', '未验算吊点局部承压与冲切'),
    }
    for key, phrases in statements.items():
        for phrase in phrases:
            check(phrase in sec[key], f'计算书第 {key} 节缺少结论或适用条件 {phrase}')

    # 校验打印出的判定，不用取整后的差值推断结论。
    rows = [('flex', 2, 2, '2.2.2'), ('reserve', 2, 0, '3.4.2'),
            ('inclined', 2, 0, '3.5.2'), ('concrete', 2, 2, '4.2'),
            ('steel', 2, 0, '4.2'), ('tension', 3, 2, '4.2.4')]
    if db['控制值']['tie_check']:
        rows.append(('tie_stress', 3, 3, '4.2.4'))
    rows.extend([('crack', 5, 2, '5.3'), ('nominal', 5, 2, '5.3'), ('deflection', 2, 2, '6.2.2')])
    targets = [link['page'] + 1 for p in range(section_pages['8'], len(doc) + 1)
               for link in doc[p - 1].get_links() if link.get('page', -1) >= 0]
    expected_pages = [section_pages[row[-1]] for row in rows]
    check(targets == expected_pages, f'主要验算结论的节号跳转错误：实际 {targets}，期望 {expected_pages}')
    summary = sec['8'].split('主要验算结论', 1)[1].split('8.2题设条件说明', 1)[0]
    for key, digits, places, section in rows:
        item = db['自动验算'][key]
        value, limit, unit = item['value'], item['limit'], item['unit']
        op = '>' if value > limit else '<' if value < limit else '='
        bound = f'{limit:.{places}f}{unit}' if limit else '0'
        expected = f'{value:.{digits}f}{unit}{op}{bound}满足{section}'
        _, found, summary = summary.partition(expected)
        check(found, f'设计总结中的{item["name"]}与复算判定不符')
    results.append(f'计算书结论  正文判定、汇总表 {len(rows)} 项比较及节号跳转均已核对')


def documents():
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    mm=25.4/72
    read={}
    book_sec=None
    sizes={SCORE:(210,297,1),BOOK:(210,297,None),MOMENT:(500,350,1),PLAN:(*PLAN_SIZE,1)}
    check({p.name for p in OUT.glob('*.pdf')}==set(sizes),'成果目录需要且仅需要四份正式 PDF')
    for no,(name,(w,h,count)) in enumerate(sizes.items(),1):
        doc=fitz.open(OUT/name)
        if count is not None:
            check(len(doc)==count,'页数')
        else:
            check(len(doc)>=15,'计算书页数异常')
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
        if no==4:
            check(doc.xref_get_key(doc.pdf_catalog(),'ViewerPreferences/PrintScaling')==('name','/None'),
                  'S-01 未指定按原尺寸打印')
        if no==2:
            body_p,section_pages,book_sec=check_contents(doc,pages)
            body_n=len(pages)-body_p+1
            expected=[f'{n:02}' for n in range(1,body_n+1)]
            check([s.strip().splitlines()[-1] for s in pages[body_p - 1:]]==expected,'正文编页')
            check(all(len(s.strip())>150 for s in pages[2:]),'正文出现意外空页')
            check_conclusions(doc, section_pages, book_sec)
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
            mline=next(o for o in objects if len(o['items'])==ceil(half/10))
            rline=next(o for o in objects if len(o['items'])==10)
            # 对真正绘出的矢量折线反算全部顶点（相对原点与缩放量）。
            for j,item in enumerate(mline['items'],1):
                check(item[0]=='l','包络折线')
                u=min(j*10,half)
                eq(item[2].x*mm,origin_x+u/geo.xscale,ab=.001)
                eq(item[2].y*mm,origin_y+M(u)/geo.mscale,ab=.001)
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
    cr=db['控制值']['crack']
    nominal=db['控制值']['nominal']
    location='跨中' if db['控制值']['crack_at_mid'] else next(
        r['id']+'下切点靠支座侧' for r in main if r['tang']==cr['u'])
    amount=db['数量']
    neg=db['起吊负弯矩']
    def contains(text,values,where):
        text=''.join(text.split())
        for v in values:
            check(''.join(str(v).split()) in text,f'{where} 缺少 {v}')
    def fmt(*values):
        return [f'{v:.2f}' for v in values]
    inc=next(r for r in db['斜截面'] if r['label']=='h/2')
    steps=inc['trace']
    first,last=steps[0],steps[-1]
    contains(book_sec['3.5'],['首轮反算',f"{first['M']:.4f}",f"{first['V']:.4f}",
                              f"{first['t']:.2f}−{first['C']:.2f}={first['back']:.2f}",
                              '回代得',f"{last['t']:.2f}−{inc['C']:.2f}={inc['s']:.2f}"],
             '计算书第 3.5 节')
    for i,row in enumerate(steps,1):
        if 6<i<=len(steps)-6 and len(steps)>14:
            continue  # 较长的试算表只印首尾各六行
        label='解' if row.get('bisected') else str(i)
        spec=f"{label}{row['t']:.2f}{row['M']:.2f}{row['V']:.2f}{row['h0']:.1f}{row['m']:.4f}{row['C']:.2f}{row['back']:.2f}"
        contains(book_sec['3.5'],[spec],'第 3.5 节投影反算表')
    for key,values in {
        'cover':[info['title'],info['teacher'],info['className'],info['major'],info['course']],
        '1':[*raw_load[2:8],f'{Mu0:.4f}',*fmt(Mf,Mq),info['main'],info['concrete'],info['grade'],info['env']],
        '2.1':[*fmt(db['初选']['As']),f"{As(6):.3f}",f"{cover['tie_gap']:.1f}",f'{cfg.z-cfg.do/2:.1f}',int(effective)],
        '2.2':[*fmt(capacity(6),cover['waist'],cover['waist_end']),f"{cover['net']:.1f}"],
        '3.1':[*fmt(sv.Vmax,sv.svmax),f"{sv.Vcs0:.3f}",len(db['箍筋站位'])],
        '3.2':[f"{r['low']:.1f}" for r in db['弯筋']]+[f"{db['自动验算']['overlap']['value']:.1f}",f"{cfg.d7_max:.2f}"],
        '3.3':fmt(Mu0,*[capacity(k) for k in range(2,7)]),
        '3.4':fmt(*[r['reserve'] for r in db['弯点检查']],main[0]['start'],cover['end_axis'],cover['end_gap']),
        '3.5':fmt(sv.Vfloor,sv.dense,*[r['Vu'] for r in db['斜截面']]),
        '4.1':[f'{lift.qk:.4f}',f'−{abs(lift.Mneg):.6f}',f'{lift.Mpos:.3f}',f'{lift.Vt:.3f}',f'{lift.zero:.2f}',f'{lift.margin:.2f}',f'{mat.n:.6f}'],
        '4.2':[*fmt(db['起吊正弯矩'][-1]['sb'],neg['x'],neg['nAs'],neg['Mcr_top']),f"{cfg.As9:.3f}",f"{neg['I']/1e9:.4f}",
            'N9','N13',f"{neg['h13']:.1f}",f"{depth-root}",*[f"{neg[key]:.4f}" for key in ('sc','ss','sb')],
            f'{lift.tau:.3f}']+([f'{lift.taus:.3f}'] if db['控制值']['tie_check'] else []),
        '5':[f"{cr['w']:.5f}",f"{nominal['nom']:.5f}",location+'控制',*fmt(cr['u']),f"{cr['sig']:.3f}"],
        '6.1':[*fmt(df['Mcr'],df['x']),f"{df['y']:.3f}"],
        '6.2':[f"{df['wq']:.3f}"]+([f"{df['cam']:.3f}",df['adopt'],df['quarter']] if df['need'] else ['无需设预拱度']),
        '7':[*fmt(amount['总kg'],*amount['分级质量kg'].values()),f"{amount['混凝土m3']:.5f}"],
        '8':[f"{cr['w']:.5f}",location+'控制','8.2','8.3',info['grade'],info['concrete']]
    }.items():
        contains(book_sec[key],values,f'计算书第 {key} 节')
    contains(read[1][0],[info['grade'],info['concrete'],info['main'],f"序号 {info['group']}"],'评分表')
    for row in amount['分规格']:
        spec=f"{row['mat']}{row['d']}{row['lm']:.3f}{row['unit']:.6f}{row['kg']:.2f}"
        contains(book_sec['7'],[spec],'计算书钢筋规格汇总')
    for r in steel:
        row=(f"{r['id']}{r['name']}{r['mat']}{r['d']}{r['num']}"
             f"{r['length']/1000:.3f}{r['lm']:.3f}{r['unit']:.4f}{r['kg']:.2f}")
        contains(read[4][0],[row],'S-01 钢筋明细表')
    for r in main:
        contains(read[4][0],[f"2{r['id']}",f"{r['oblique']:.1f}",f"底直{r['straight']:.1f}(u={r['up']:.1f}/{r['low']:.0f})"],'S-01 弯筋大样')
    contains(read[4][0],[f"N3 上端距支座中心 {main[0]['start']:.2f}"],'S-01 梁端尺寸')
    contains(read[4][0],['弯弧 1:10','第 8.2 节',f"4Φ{cfg.d:g} + 2Φ{cfg.d7:g} 弯弧",'N9、N7',df['adopt'],df['quarter'],
                         *fmt(*amount['分级质量kg'].values(),amount['总kg']),f"{amount['混凝土m3']:.5f}",
                         str(edge),str(root),f'{projection:g}',f'{cfg.first:g}',f'{web/2-cfg.z:g}',f'{2*cfg.z:g}',str(web),
                         '1:50','横断面配筋 1:50',info['className'],info['teacher'],info['grade'],info['concrete']],'S-01')
    for no in (3,4):
        contains(read[no][0],[f"{r['low']:.1f}" if not r['layer'] else f"{r['low']:.0f}"
                              for r in db['弯筋']],'两图弯点里程')
    for r in main:
        contains(read[3][0],[f"2{r['id']}{r['up']:.1f}{r['cross']:.1f}{r['low']:.0f}"],'M-01 弯点表')
    contains(read[3][0],['第 3.4 节',f'{Mu0:.4f}',*fmt(Mu0,M(half/2),Mu0/geo.mscale,capacity(6)/geo.mscale)],'M-01')
    results.append(f'PDF  {len(read)} 份共 {sum(map(len,read.values()))} 页（计算书 {len(read[2])} 页），身份、幅面、目录、书签、各节关键值和钢筋表一致')
    results.append(f'M-01  图幅与网格均为 500 × 350 mm，逐格 1 mm。校准尺 100 mm，半跨 {half/geo.xscale:g} mm，梁高 {depth/geo.xscale:g} mm')
    results.append(f'M-01  逐点检查纸面弯矩包络 {ceil(half/10)} 段和抵抗弯矩 10 段，坐标误差小于 0.001 mm')

def main_check():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numbers",action="store_true",help="只复核数值，使用标准库")
    parser.add_argument("--zip",type=Path,help="额外核对指定压缩包与当前成果目录")
    args=parser.parse_args()
    automation()
    support()
    resistance()
    shear()
    service()
    length=quantities()
    if not args.numbers:
        wysiwyg_closure()
        cad(length)
        documents()
        check((OUT/GUIDE).read_text(encoding="utf-8")==guide(db, OUT/BOOK),"使用说明需要重新生成")
        course_dir = OUT.parent
        if (course_dir / "AGENTS.md").is_file() and (course_dir / TASK).is_file():
            # 临时核查记录不随正式成果提交。保留记录时仍逐字核对重排后的页码。
            record = course_dir / AUDIT
            expected_record = audit_record(db, ROOT, OUT/BOOK)
            if record.exists():
                check(record.read_text(encoding="utf-8") == expected_record, "课设成果核查记录需要重新生成")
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
