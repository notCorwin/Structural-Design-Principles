"""结构设计原理 B。用 python3 beam.py 在本目录重建校核数据。
仅需标准库。力 N，长度 mm，截面应力 MPa；对外弯矩 kN·m，剪力 kN。
u 从左支座指向跨中，y 从梁顶向下，z 从腹板中心横向量。右半镜像。
本模型适用于本题内梁，使用给定的弯矩和剪力包络；不替代整桥、桥面板和吊具设计。
"""
from __future__ import annotations
from dataclasses import dataclass
from math import pi, sin, tan, sqrt, hypot, isclose, ceil, floor, isfinite
from project import write_data, ROOT, assignment, select, envelope_factor, layer_count
from design import (CONCRETE, STEEL, OUTER, IMPORTANCE, layout, rule, require,
                    area as Abar, clamp_rho, crack_width, screen, cage, mesh, stirrup_plan)

source = assignment()
info, section_row, load_row = select(source)
standard = int(section_row[0])
L0, L = (round(float(m) * 1000) for m in section_row[1:3])
h, bi, b, edge, root = map(int, section_row[3:])
a, H = (L0-L)/2, L/2
G, Qp, Qi, Q, V0, Vc = map(float, load_row[2:8])
require(all(isfinite(v) and v > 0 for v in (G,Qp,Qi,Q,V0,Vc)) and V0 > Vc and Qi >= Q,
        "请检查表 2 的荷载、计冲击列与支点及跨中剪力")
require(0 < L < L0 and 0 < b < bi and 0 < edge <= root < h and 0 < layout.lift < L0/4,
        "请检查表 1 的跨度、截面尺寸及吊点位置")
HR, HP = info['main'], info['tie']
g0, gs, dyn, lift = IMPORTANCE[info['grade']], rule.gs, rule.dyn, layout.lift
gammaG, gammaQ, gammaL, psi, frequent, quasi = (
    rule.gammaG, rule.gammaQ, rule.gammaL, rule.psi, rule.frequent, rule.quasi)
cover_min, steel_density = rule.cover_min, rule.density
xscale, mscale = layout.xscale, layout.mscale
concrete = CONCRETE[info['concrete']]
fck, ftk, fcd, ftd, Ec, eta = (concrete[k] for k in ('fck','ftk','fcd','ftd','Ec','eta'))
fcu = float(info['concrete'][1:])
Es, fs, xi_b = STEEL[HR]
Ev, fv = STEEL[HP]
fsk, fvk = float(HR[3:]), float(HP[3:])
n = Es/Ec
hef = (edge+root)/2
bf = min(L/3, bi, b+rule.flange_factor*hef)
A = b*h + (bi-b)*hef
vol = A*L0*1e-9
g = gs*A*1e-6
components = (gammaG*G, gammaL*gammaQ*Qi, psi*gammaL*gammaQ*Qp)
M0 = sum(components)
Md = g0*M0
Ms, Ml = G + frequent*Q + quasi*Qp, G + quasi*(Q+Qp)
C2 = 1+rule.long_ratio*Ml/Ms
require(0 < Ml < Ms < Md, "荷载组合顺序异常，请检查题设")
require(0 < b < bf < bi, "截面超出本题有效翼缘及翼板超宽的布筋模型")

# 先试配，后布置。以下主筋规格、层数、外径和轴线全部来自选中的同一行。
work_cover = cover_min + layout.allowance
trials, chosen, comparison = screen(h=h,b=b,bf=bf,hef=hef,fcd=fcd,fs=fs,Es=Es,xi_b=xi_b,
                                    Md=Md,Ms=Ms,C2=C2,cover=work_cover)
d, do, a1 = chosen['d'], chosen['od'], chosen['a']
k0, km, cols = layout.support_layers, chosen['k'], layout.columns
require((k0,km,cols)==(2,6,2),"本题图号与钢筋表要求两列、六层、两排通长筋")
levels = range(k0,km+1)
top, first, tail = layout.top, layout.first, rule.top_leg*d
dh, dt, dw, d9, d12, d13 = layout.dh, layout.dt, layout.dw, layout.d9, layout.d12, layout.d13
od9, od10, od8, od_aux = OUTER[d9], OUTER[d12], OUTER[d13], OUTER[dh]
stR, side_z, z, zaux, aux_top, aux_rise, wing_top, wing_long = cage(b,do,work_cover)
# N7 与 N8 分别放样。Φ6 按 GB 1499.2—2024 表 3 的公称内径 5.8 与横肋高 0.6 计外包直径 7.0 mm。
d7, od7, z7 = layout.d7, OUTER[layout.d7], layout.z7
d7_max = (a - cover_min) / (rule.low_leg + rule.bend_factor * tan(pi/8))
require(0 < z-z7 < min(od9+od7,do+od7)/2,"N7 与 N9 或 N2 无法贴靠")
require(rule.shear_share_min<=rule.shear_share<=1.0,"剪力分担比例超出第 5.2.13 条范围")
y7=ceil(10*(top+sqrt(((od9+od7)/2)**2-(z-z7)**2)))/10
rise7=ceil(10*sqrt(((do+od7)/2)**2-(z-z7)**2))/10
wing_pitch, long_pitch = layout.wing_pitch, layout.long_pitch
wing_first, wing_stations, wing_z, waist_y, extra_y = mesh(L0,bi,b,h,work_cover)
upper_main = top + (od9+do)/2
c, cnom = a1-do/2, a1-d/2
As2, Asv = cols*Abar(d), 2*Abar(dt)
rise = [a1+i*do for i in range(km)]
def shape(u): return envelope_factor(u,L)
def moment(u,peak=Md): return peak*shape(u)
def shear(u): return V0-(V0-Vc)*u/H
def meet(Mu,peak=Md):
    return H*(1-sqrt(1-Mu/peak)) if Mu<=peak else None

# 试配与各层截面。只计完整、水平的受拉主筋。
def size(h0,peak=Md,F=fcd,Bf=bf,Hf=hef):
    bound = F*Bf*Hf*(h0-Hf/2)/1e6
    require(peak < bound, "预估内力超过第一类 T 形截面适用范围，请复核截面")
    x = h0-sqrt(h0*h0-2*peak*1e6/(F*Bf))
    return dict(ac=h-h0,h0=h0,limit=bound,x=x,As=F*Bf*x/fs)
trial = size(h-(cover_min+dt+rule.trial_ratio*h))
def section(k,F=fcd,Bf=bf,Hf=hef):
    As = k*As2
    ac = sum(rise[:k])/k
    h0 = h-ac
    x = fs*As/(F*Bf)
    require(0 < x <= min(Hf,xi_b*h0),f'{k} 层主筋的受压区高度超出适用范围')
    mu = fs*As*(h0-x/2)*1e-6
    p = 100*As/b/h0
    return dict(k=k,As=As,ac=ac,h0=h0,x=x,xi=x/h0,p=p,pc=min(rule.pct_cap,p),Mu=mu,inter=meet(mu))
sec = {k:section(k) for k in levels}
mid, end = sec[km],sec[k0]
for k,row in sec.items():
    row['increment']=row['Mu']-sec[k-1]['Mu'] if k>k0 else None
rho_min = max(rule.min_factor*ftd/fs,rule.min_pct)
# 9.3.7 腹板两侧通长纵筋，端部另设短筋，使支点段加密并增加截面面积。
overwidth=(bi-bf)/2
inner=edge+(root-edge)*(bi-bf)/(bi-b)
clearance = dict(bottom=c-dt,side=b/2-side_z-dw/2,net=2*z-do,top=wing_top-od10/2,
                 flange_bottom=edge-wing_long-od8/2,overwidth=overwidth,inner=inner,
                 main_side=b/2-z-do/2,tie_gap=side_z-dw/2-dt-z-do/2,
                 net_min=max(rule.clear_min,rule.clear_factor*d),side_min=rule.side_min*b*h,side_max=rule.side_max*b*h,
                 required=rule.wing_min*overwidth*(edge+inner)/2,waist=2*len(waist_y)*Abar(dw),
                 waist_end=2*(len(waist_y)+len(extra_y))*Abar(dw))
outer_count=sum(zz>=bf/2 for zz in wing_z)
clearance.update(outer_count=outer_count,extra=outer_count*Abar(d13))
# a1 为 N1 轴线距底，N1/N2 在同一竖面内按同心圆上弯，顶端接 N9。
endxc, r2 = -layout.corner_offset,(rule.inner_factor+1)*d/2
r1 = r2+do
endyc = h-rise[1]-r2
endtop = top+od9/2
endleg = endyc-endtop
zerox = L-2*endxc
clearance['face']=a+endxc-r1-do/2

@dataclass(frozen=True)
class Bend:
    no: int
    layer: int             # 主筋层号，0 表示专设、焊于主筋内侧的斜筋
    y: float               # 下部水平段 y
    up: float              # 上部两切线理论交点的 u
    @property
    def id(self): return f'N{self.no}'
    @property
    def ytop(self): return upper_main if self.layer else (y7 if self.no==7 else aux_top)
    @property
    def diameter(self): return d if self.layer else (d7 if self.no==7 else dh)
    @property
    def R(self): return rule.bend_factor*self.diameter
    @property
    def cut(self): return self.R*tan(pi/8)
    @property
    def D(self): return self.y-self.ytop
    @property
    def low(self): return self.up+self.D
    @property
    def cross(self): return self.up+h/2-self.ytop
    @property
    def tang(self): return self.low+self.cut
    @property
    def legs(self): return tail if self.layer else (layout.upper7 if self.no==7 else rule.top_leg*dh)
    @property
    def start(self): return self.up-self.cut-self.legs
    @property
    def stop(self): return L-self.start if self.layer else self.tang+self.straight
    @property
    def oblique(self): return self.D*sqrt(2)-2*self.cut
    @property
    def arcs(self): return self.R*pi/2
    @property
    def straight(self): return L-2*self.tang if self.layer else (layout.lower7 if self.no==7 else rule.low_leg*dh)
    @property
    def length(self):
        return self.straight+(2 if self.layer else 1)*(self.legs+self.oblique+self.arcs)
    def record(self):
        return {key:getattr(self,key) for key in ('id','no','layer','diameter','y','ytop','up','low','cross',
                    'D','R','cut','tang','start','stop','oblique','arcs','legs','straight','length')}
def mainbend(k,low):
    y=h-rise[k-1]
    return Bend(k,k,y,low-(y-upper_main))

# N3 上直段与 N7 上弯弧及相邻斜段。左右两端、两列骨架对称。
end_radii = (do+od7)/2

def end_axis(n3,n7):
    """上直段向跨中延伸，越过 N7 的投影后，端头至 N7 的轴距单调增加。"""
    dx = n3.start - (n7.up-n7.cut)
    dy = n7.ytop+n7.R - n3.ytop
    require(0 < dy < n7.R, "N3 上直段超出 N7 上弯弧的定位范围")
    if dx <= dy:  # 最近点在圆弧上，按圆心距扣除弯曲半径
        planar = hypot(max(0,dx),dy)-n7.R
    else:  # 最近点转至 45° 斜直段
        planar = (n3.start-n7.up+n7.ytop-n3.ytop)/sqrt(2)
    # 立面投影仍相交时，只能计入两筋所在平面的横向间隔。
    return hypot(z-z7,max(0,planar))

def end_lower_limit(lo,hi,n7):
    """在抗弯和裂缝许可范围内，反求 N3 端头避开 N7 外径包络的最小下折里程。"""
    def clear_at(u):
        return end_axis(mainbend(3,u),n7) >= end_radii
    require(lo <= hi and clear_at(hi), "N3 与 N7 梁端外径包络无法避让，请调整布置")
    if clear_at(lo):
        return lo
    for _ in range(56):
        mid=(lo+hi)/2
        if clear_at(mid):
            hi=mid
        else:
            lo=mid
    return hi

def crack(k,u,cover=c,ms=Ms,ml=Ml):
    p=sec[k]
    Ate=2*b*p['ac']
    rho=p['As']/Ate
    ss=moment(u,ms)*1e6/(rule.crack_lever*p['As']*p['h0'])
    w=crack_width(1+rule.long_ratio*ml/ms,ss,Es,cover,d,rho)
    return dict(k=k,u=u,Ate=Ate,rho=rho,rho_used=clamp_rho(rho),sig=ss,w=w,ms=moment(u,ms))

def setout(target, lower, upper, name):
    """在可行闭区间内取距原放样目标最近的整步里程。"""
    target=(upper+lower)/2 if target is None else target
    step=layout.setout_step
    lo,hi=ceil(lower/step)*step, floor(upper/step)*step
    require(lo<=hi, f'{name} 没有可用的整步弯点，计算范围 {lower:.1f}～{upper:.1f} mm')
    return max(lo,min(hi,round(target/step)*step))

def arrange():
    # 抗力交点、下切点、充分利用点和上一排衔接共同限制下折点。
    n7=Bend(7,0,h-rise[1]-rise7,0.)
    rows=[]
    limits=[]
    for k,target in enumerate(layout.lower_targets,k0+1):
        probe=mainbend(k,0.)
        un,uf=sec[k-1]['inter'],sec[k]['inter']
        require(un is not None, f'N{k} 前一级抗力已覆盖跨中，需重新确定弯起排数')
        prev=rows[-1] if rows else n7
        lo=max(probe.D+probe.cut+probe.legs-a+cover_min,prev.up+probe.D)
        hi=min(un-probe.cut, (uf if uf is not None else H)-sec[k]['h0']/2-probe.cut)
        # 裂缝与该处的弯矩包络成正比。对前一级水平筋，在下切点反求允许里程。
        peak_width=crack(k-1,H,max(c,cnom))['w']
        crack_at=meet(rule.crack_max,peak_width)
        crack_limit=(H if crack_at is None else crack_at)-probe.cut
        hi=min(hi,crack_limit)
        if rows:
            lo=max(lo, prev.low + probe.y-h/2)
        if k<km:
            hi=min(hi, prev.low + probe.D)
        else:
            # 四分点落在最后一排的斜直段，和 S-01 的截面编号一致。
            lo=max(lo,H/2+probe.cut/sqrt(2))
            hi=min(hi,H/2+probe.D-probe.cut/sqrt(2))
        if not rows:
            lo=end_lower_limit(lo,hi,n7)
        station=setout(target,lo,hi,probe.id)
        rows.append(mainbend(k,station))
        limits.append(dict(id=probe.id,lower=lo,upper=hi,crack_limit=crack_limit,target=target,station=station))
    n8=Bend(8,0,h-rise[km-2]-aux_rise,0.)
    lo=max(rows[-2].up,rows[-1].up-n8.D)
    hi=min(rows[-2].low,rows[-1].up)
    up=setout(layout.aux_upper,lo,hi,n8.id)
    limits.append(dict(id=n8.id,lower=lo,upper=hi,target=layout.aux_upper,station=up))
    return rows,[n7,Bend(8,0,n8.y,up)],limits

primary,extras,setout_limits=arrange()
bends=sorted(primary+extras,key=lambda s:s.up)
clearance['end_axis']=end_axis(primary[0],extras[0])
clearance['end_radii']=end_radii
clearance['end_gap']=clearance['end_axis']-end_radii
def layers(u,physical=False):
    return layer_count(u,primary,physical)
def resist(u,sections=sec):
    result=sections[k0]['Mu']
    for i in primary:
        result+=(sections[i.layer]['Mu']-sections[i.layer-1]['Mu'])*max(0,min(1,(u-i.cross)/(i.low-i.cross)))
    return result
def bentcheck(i,sections=sec,peak=Md):
    p,q=sections[i.layer-1],sections[i.layer]
    un, uf=meet(p['Mu'],peak),meet(q['Mu'],peak)
    # 无交点意味着整跨不需要该排或不能充分利用，跨中只作距离参照。
    return dict(id=i.id,before=p['Mu'],applied=moment(i.tang,peak),un=un,uf=uf,s1=(uf or H)-i.low,half=q['h0']/2,
                outside=(un or H)-i.cross,arc_clear=(uf or H)-i.tang-q['h0']/2,
                reserve=p['Mu']-moment(i.tang,peak))
bent=[bentcheck(i) for i in primary]

# 由间距上限、支座加密长度、抗剪下限和全梁对称条件求整道箍筋。
xi = rule.shear_share
alpha = rule.alpha1*rule.alpha3
Vprime = shear(h/2)
Vcs0=xi*Vprime
Vlim=rule.shear_limit*1e-3*ftd*b*mid['h0']
Vmax=rule.shear_size*1e-3*sqrt(fcu)*b*mid['h0']
require(Vc<Vlim<V0, "构造配箍界限不在半跨内，需复核配箍分区")
ucon=(V0-Vlim)/(V0-Vc)*H
usplit=(V0-Vcs0)/(V0-Vc)*H
svmax=(rule.sv_factor*1e-6*alpha**2*(2+rule.shear_slope*end['pc'])*sqrt(fcu)
       *Asv*fv*b*end['h0']**2/(g0*Vcs0)**2)
sv_bound=min(svmax,h/2,rule.sv_abs_max,Asv/(b*rule.sv_min))
def vcs(h0,p,sv,strength=fcu):
    return rule.shear_conc*1e-3*alpha*b*h0*sqrt((2+rule.shear_slope*p)*sqrt(strength)*Asv/(b*sv)*fv)
def floor_strength(pitch):
    return vcs(mid['h0'],end['pc'],pitch)
sv1,sv2,uchange,n1,n2=stirrup_plan(start=first-a,half=H,h=h,max_pitch=sv_bound,
                                    shear=shear,resistance=floor_strength)
stirrups = [-a+first+j*sv1 for j in range(n1+1)]+[uchange+j*sv2 for j in range(1,n2+1)]
stirrups=stirrups+[L-x for x in reversed(stirrups[:-1])]
extra_end=uchange+layout.end_extension
extra_len=extra_end+a-first
Vfloor=floor_strength(sv2)
sbmult=rule.shear_bar*1e-3*fs*sin(pi/4)
shares=[]
for j,i in enumerate(bends):
    pos=h/2 if not j else bends[j-1].low
    vsb=max(0,shear(pos)-Vcs0)
    shares.append(dict(id=i.id,read=pos,V=vsb,need=vsb/sbmult,have=2*Abar(i.diameter),
                       overlap=(bends[j-1].low-i.up if j else 0)))
def projection_step(t,h0):
    """在试定上端读取内力，用本轮投影长度反算下端。全程保留未舍入值。"""
    M,V=moment(t),shear(t)
    m=M*1000/V/h0
    C=rule.proj_factor*min(M*1000/V,rule.m_cap*h0)
    return dict(t=t,h0=h0,M=M,V=V,m=m,C=C,back=t-C)

def projection(s,initial):
    """固定下端，逐轮修正上端。慢收敛或跨排振荡时，逐段固定有效高度求根。"""
    def target(t,h0):
        return s+projection_step(t,h0)['C']
    trace=[]
    t=s+initial
    for count in range(1,17):
        if t>H:
            break
        step=projection_step(t,sec[layers(t)]['h0'])
        trace.append(step)
        nxt=s+step['C']
        if abs(nxt-t)<1e-8:
            return trace,count
        t=nxt
    cuts=[s]+[v.low for v in primary if v.low>s]+[H]
    for lo,hi in zip(cuts,cuts[1:]):
        k=layers(lo)
        height=sec[k]['h0']
        hi=min(hi,s+rule.proj_factor*rule.m_cap*height)
        if hi<lo or target(lo,height)<lo or target(hi,height)>hi:
            continue
        while hi-lo>1e-9:
            count+=1
            t=(lo+hi)/2
            if target(t,height)>t: lo=t
            else: hi=t
        if layers(hi)==k and abs(hi-target(hi,height))<1e-8:
            # 二分求根不再按 t' = s + C 递推，单列其终值。
            trace.append(dict(**projection_step(hi,height),bisected=True))
            return trace,count
    raise ValueError(f"斜截面起点 {s:g} mm 在半跨内没有满足投影方程和分段有效高度的解")

def inclined(s):
    # B 为控制点、A 为剪压区上端。任务书未给同载弯矩，另用 Vcs 下界独立核对。
    initial=sec[layers(s)]['h0']
    trace,iterations=projection(s,initial)
    last=trace[-1]
    t,ht,m=last['t'],last['h0'],last['m']
    foot=sec[layers(s-1e-5)]
    C=t-s
    # 按教材，从上缘 A 连至起点钢筋合力附近；只计直斜段内的交点。
    hits={}
    for v in bends:
        meetu=(t*foot['h0']+C*(v.up-v.ytop))/(C+foot['h0'])
        off=v.cut/sqrt(2)
        if s<meetu<t and v.up+off<meetu<v.low-off: hits[v.id]=meetu
    area=sum(2*Abar(v.diameter) for v in bends if v.id in hits)
    vc=vcs(ht,foot['pc'],sv2)
    return dict(s=s,t=t,h0=ht,m=m,m_used=min(m,rule.m_cap),initial=initial,t0=s+initial,
                iterations=iterations,trace=trace,C=C,V=last['V'],M=last['M'],p=foot['pc'],hits=hits,Asb=area,
                Vcs=vc,Vsb=sbmult*area,Vu=vc+sbmult*area)
controls=sorted([(h/2,'h/2'),(uchange,'变箍')]+[(v.low,v.id) for v in bends])
checks=[dict(label=label,**inclined(s)) for s,label in controls]

def cracked(Bf,Hf,As,h0,ratio):
    alpha=ratio*As
    xp=sqrt((alpha/Bf)**2+2*alpha*h0/Bf)-alpha/Bf
    aa=(alpha+(Bf-b)*Hf)/b
    bb=(2*alpha*h0+(Bf-b)*Hf**2)/b
    x=xp if xp<=Hf else sqrt(aa**2+bb)-aa
    I=(Bf*x**3-(Bf-b)*max(0,x-Hf)**3)/3+alpha*(h0-x)**2
    return dict(xp=xp,aa=aa,bb=bb,x=x,I=I)
def stresses(M,cr,h0,h_outer,ratio=n):
    # 均自受压边缘量起。ss 为计入换算截面的钢筋合力点应力，sb 为最外层纵筋应力。
    val=abs(M)*1e6/cr['I']
    return dict(M=M,sc=val*cr['x'],ss=ratio*val*(h0-cr['x']),sb=ratio*val*(h_outer-cr['x']))
liftspan=(L0-2*lift)/1000
over=lift/1000
qk=g*dyn
Mneg=-qk*over**2/2
Mpos=qk*liftspan**2/8+Mneg
Vt=qk*liftspan/2
def hoistM(u):
    x=(u+a-lift)/1000
    return Mneg+qk*x*(liftspan-x)/2 if x>=0 else -qk*((u+a)/1000)**2/2
# 梁端 s=0，s0 为靠近该端的内侧弯矩零点。上直段跨零点时从严按受拉端核查。
s0=2*lift/(1+sqrt(1-4*lift/L0))
anchors=[]
for row in bends:
    tip=row.start+a
    tangent=tip+row.legs
    # 第一排专设筋即使在假设吊点改变时也保留受拉端构造。
    ratio=rule.low_leg if row.no==7 or tip<=s0 else rule.top_leg
    weld=rule.weld_factor*row.diameter
    anchors.append(dict(id=row.id,tip=tip,tangent=tangent,margin=tip-s0,factor=ratio,
                        required=ratio*row.diameter,leg=row.legs,weld=weld,
                        overlap=tangent-max(tip,first),Mtip=hoistM(row.start)))
n3_anchor=next(r for r in anchors if r['id']=='N3')
# 起吊弯矩曲线同时供正文图 8 按真实坐标绘制，避免示意图失真。
lift_full_s=sorted({0.,lift,s0,L0/2,L0-s0,L0-lift,float(L0),*(L0*j/200 for j in range(201))})
lift_end_max=max(260., ceil((n3_anchor['tip']+25)/10)*10)
lift_end_s=sorted({0.,anchors[0]['tip'],anchors[0]['tangent'],lift,s0,n3_anchor['tip'],lift_end_max,
                   *(lift*j/60 for j in range(1,60)),
                   *(lift+(lift_end_max-lift)*j/60 for j in range(1,60))})
def hoistM_end(s):
    return hoistM(min(s,L0-s)-a)
lift_curve=dict(full=[[s,hoistM_end(s)] for s in lift_full_s],
                end=[[s,hoistM_end(s)] for s in lift_end_s],
                end_max=lift_end_max)
liftrows=[]
for k,t in zip(levels,[v.tang for v in primary]+[H]):
    p=sec[k]
    cr=cracked(bf,hef,p['As'],p['h0'],n)
    liftrows.append(dict(k=k,t=t,**cr,**stresses(hoistM(t),cr,p['h0'],h-a1)))
crmid=liftrows[-1]
# 吊点梁底受压。按 JTG 3362—2018 第 7.2.4 条保守采用开裂换算截面，仅计通长 N9 的刚度，
# 忽略梁底受压筋 N1、N2 与翼板纵筋 N13 的刚度贡献，另按同一曲率估算 N13 拉应力。
require(first < lift and 0 < wing_long < top < h, "请核对吊点处 N9、N13 的范围及层位")
nAs9=n*2*Abar(d9)
crneg=cracked(b,0,2*Abar(d9),h-top,n)
require(crneg['x'] <= h-root, "吊点压区已伸入翼板，不能按腹板宽度计算")
stneg=stresses(Mneg,crneg,h-top,h-wing_long)
y_plain=(b*h*h/2+(bi-b)*hef*hef/2)/A
S_top_plain=(bi*y_plain**2-(bi-b)*(y_plain-hef)**2)/2
Mcr_top=2*ftk*S_top_plain/1e6
stneg.update(h13=h-wing_long,z9=h-top-crneg['x']/3,nAs=nAs9,web_clear=h-root-crneg['x'],Mcr_top=Mcr_top)
# 用三角形压应力时合力深度不超过 x/3（上宽下窄），取全梁保守力臂。
zmin=min([sec[r['k']]['h0']-r['x']/3 for r in liftrows]+[stneg['z9']])
tau=Vt*1000/(b*zmin)
taus=Asv*rule.steel_stress*fvk/(b*sv2)

cracks=[dict(**crack(k,u),nom=crack(k,u,cnom)['w'])
        for k,u in zip(levels,[i.tang for i in primary]+[H])]
def deflect(E=Ec,ft=ftk,eta=eta,hf=hef,mg=G,ms=Ms,As=mid['As'],h0=mid['h0']):
    ratio=Es/E
    cr=cracked(bi,hf,As,h0,ratio)
    Bcr=E*cr['I']
    wing=(bi-b)*hf
    steel=(ratio-1)*As
    area=b*h+wing+steel
    y=(b*h*h/2+wing*hf/2+steel*h0)/area
    I0=b*h**3/12+b*h*(h/2-y)**2+wing*(hf**2/12+(y-hf/2)**2)+steel*(h0-y)**2
    W0=I0/(h-y)
    S0=(bi*y*y-(bi-b)*(y-hf)**2)/2
    gamma=2*S0/W0
    Mcr=gamma*ft*W0/1e6
    B0=rule.stiffness*E*I0
    r=min(1.,(Mcr/ms)**2)
    B=B0/(r+(1-r)*B0/Bcr)
    factor=5/48*1e6*L**2*eta/B
    wl=factor*ms
    wg=wl*mg/ms
    wq=wl-wg
    need=wl>L/rule.camber_divisor
    cam=wg+rule.camber_live*wq if need else 0.
    adopt=round(cam,1)
    quarter_factor=shape(H/2)
    return dict(**cr,area=area,y=y,I0=I0,S0=S0,W0=W0,gamma=gamma,Mcr=Mcr,B0=B0,Bcr=Bcr,r=r,
                B=B,wl=wl,wg=wg,wq=wq,cam=cam,adopt=adopt,quarter_factor=quarter_factor,
                quarter=round(quarter_factor*adopt,1),eta=eta,
                cracked=ms>Mcr,steel=steel,one_minus_r=1-r,limit=L/rule.deflection_divisor,
                threshold=L/rule.camber_divisor,need=need)
deform=deflect()


# 数量均按中心线总长计，不含接头增量、损耗、临时吊具、湿接缝和横隔梁。
# 仅计纵向弯剪，不按扭转或计算需压筋的封闭箍情形。双肢 U 箍上钩前后错开。
stW,stH=2*(z+stR),(h-a1+stR)-(top-stR)
hook_tail = layout.hook_tail_factor*dt
stL=2*(stH-2*stR)+(stW-2*stR)+2.5*pi*stR+2*hook_tail
def bar(i,title,grade,dia,pieces,length):
    lm=pieces*length/1000
    mass_m=steel_density*Abar(dia)*1e-6
    return dict(no=i,id=f'N{i}',name=title,mat=grade,d=int(dia),num=pieces,
                length=length,lm=lm,unit=mass_m,kg=mass_m*lm)
steel=[bar(1,'底层通长',HR,d,2,zerox+pi*r1+2*endleg),
       bar(2,'二层通长',HR,d,2,zerox+pi*r2+2*endleg)]
steel += [bar(i.no,'主弯筋' if i.layer else '焊接斜筋',HR,int(i.diameter),2 if i.layer else 4,i.length) for i in primary+extras]
steel += [bar(9,'架立筋',HR,d9,2,L0-2*first),bar(10,'双肢U箍',HP,dt,len(stirrups),stL),
          bar(11,'肋侧纵筋',HP,dw,2*len(waist_y),L0-2*first),bar(12,'翼板横筋',HR,d12,len(wing_stations),bi-2*first),
          bar(13,'翼板纵筋',HR,d13,2*len(wing_z),L0-2*first),
          bar(14,'端部侧筋',HP,dw,4*len(extra_y),extra_len)]
mass={i:sum(v['kg'] for v in steel if v['mat']==i) for i in (HR,HP)}
total=sum(mass.values())
by_size = []
for grade in (HR, HP):
    for dia in sorted({r['d'] for r in steel if r['mat']==grade}, reverse=True):
        group = [r for r in steel if r['mat']==grade and r['d']==dia]
        by_size.append(dict(mat=grade,d=dia,unit=group[0]['unit'],
                            lm=sum(r['lm'] for r in group),kg=sum(r['kg'] for r in group)))
# 左半跨每隔 200 mm 布点，追加弯点、交点等特征位置。
def stations():
    return sorted({*range(0,int(H)+1,200),0,H,H/2,h/2,uchange,usplit,ucon,
             *(v[key] for v in sec.values() if v['inter'] is not None for key in ['inter']),
             *(u for v in bends for u in (v.up,v.cross,v.low,v.tang))})
def gridrecord(u):
    return dict(u=u,R=L-u,X=u/xscale,Yd=moment(u)/mscale,Yr=resist(u)/mscale,Md=moment(u),Mr=resist(u),
                Mu_only=sec[layers(u,True)]['Mu'],V=shear(u),Ms=moment(u,Ms),Ml=moment(u,Ml),
                cam=deform['adopt']*shape(u))

# 条件变化的独立比较。保留题给汽、人作用，不改正稿。加厚引起的增量按简支均布估计。
def option(newedge,grade1=IMPORTANCE['一级']):
    alt=CONCRETE[rule.min_grade]
    hf=(newedge+root)/2
    width=min(b+rule.flange_factor*hf,bi,L/3)
    dq=(bi-b)*(hf-hef)*1e-6*gs
    dg=dq*(L/1000)**2/8
    mm=grade1*(M0+gammaG*dg)
    ss=Ms+dg
    table={k:section(k,alt['fcd'],width,hf) for k in levels}
    bent2=[bentcheck(i,table,mm) for i in primary]
    vx=grade1*(Vprime+gammaG*dq*(H-h/2)/1000)
    w=max(crack(row['k'],row['u'],c,ss,Ml+dg)['w'] for row in cracks)
    wn=max(crack(row['k'],row['u'],cnom,ss,Ml+dg)['w'] for row in cracks)
    df=deflect(alt['Ec'],alt['ftk'],alt['eta'],hf,G+dg,ss)
    # 按当前变箍里程分段比较抗剪下界。
    v1=grade1*(V0+gammaG*dq*H/1000)
    v2=grade1*(shear(uchange)+gammaG*dq*(H-uchange)/1000)
    return dict(edge=newedge,hef=hf,bf=width,dq=dq,dG=dg,M=mm,V=vx,Mu=table[km]['Mu'],
                minFlex=min([i['reserve'] for i in bent2]+[table[km]['Mu']-mm]),
                Va=v1,Vb=v2,Ra=vcs(mid['h0'],end['pc'],sv1,float(rule.min_grade[1:])),Rb=vcs(mid['h0'],end['pc'],sv2,float(rule.min_grade[1:])),
                w=w,wn=wn,wq=df['wq'],cam=df['cam'],Vcon=(A+dq*1e6/gs)*L0*1e-9)
options=[option(rule.edge_min),option(rule.edge_joint)]

# 箍筋 135° 弯钩直尾与上部纵筋、专设斜筋的横断面外径包络净距。
def seg_point_dist(ax,ay,bx,by,px,py):
    abx,aby=bx-ax,by-ay
    t=max(0.,min(1.,((px-ax)*abx+(py-ay)*aby)/(abx*abx+aby*aby)))
    return hypot(px-(ax+t*abx),py-(ay+t*aby))
hk_x0,hk_y0=-z+stR/sqrt(2),top-stR/sqrt(2)
hk_x1,hk_y1=hk_x0+hook_tail/sqrt(2),hk_y0+hook_tail/sqrt(2)
hook_gaps={
    'N7':seg_point_dist(hk_x0,hk_y0,hk_x1,hk_y1,-z7,y7)-(dt+od7)/2,
    'N8':seg_point_dist(hk_x0,hk_y0,hk_x1,hk_y1,-zaux,aux_top)-(dt+od_aux)/2,
    'main':seg_point_dist(hk_x0,hk_y0,hk_x1,hk_y1,-z,upper_main)-(dt+do)/2,
    'N9':stR-dt/2-od9/2,
}
clearance['hook_n7']=hook_gaps['N7']
clearance['hook_n8']=hook_gaps['N8']
clearance['hook_min']=min(hook_gaps.values())
clearance['stirrup_end']=first-dt/2
clearance['upturn_tie']=(a-first-dt/2)-(-endxc+r1+do/2)
nearby=extras[0]
clearance['upturn_gap']=min(hypot(z-z7,max(0,endtop-y7)),nearby.up-nearby.cut-(endxc-r2))-(do+od7)/2

# 同一套判定供计算书、校核与错误提示使用。以全精度比较，只在输出时取舍。
def evaluate():
    verdict = {}
    def test(key, name, value, op, limit, unit=""):
        ok = {">":value>limit, ">=":value>=limit, "<":value<limit, "<=":value<=limit}[op]
        verdict[key]=dict(name=name, value=value, op=op, limit=limit, ok=ok, unit=unit)
    test("first_type","试配截面弯矩",Md,"<",trial['limit'],"kN·m")
    test("flex","跨中抗弯承载力",mid['Mu'],">",Md,"kN·m")
    test("neutral","受压区高度",mid['x'],"<=",hef,"mm")
    test("depth_ratio","相对受压区高度",mid['xi'],"<=",xi_b)
    test("ratio","支座配筋率",end['p'],">=",rho_min,"%")
    test("cover","最外层保护层",min(clearance[j] for j in ('bottom','side','top','flange_bottom','face','stirrup_end')),">=",cover_min,"mm")
    test("clear","主筋净距",clearance['net'],">=",clearance['net_min'],"mm")
    test("aux_clear","专设斜筋横向净距",2*zaux-od_aux,">=",rule.clear_min,"mm")
    test("end_gap","N3 上端与 N7 外径包络余量",clearance['end_gap'],">=",0,"mm")
    test("n3_margin","N3 上直段端头到吊装弯矩零点的距离",n3_anchor["margin"],">",0,"mm")
    test("anchor","弯筋上端直段最小锚固余量",min(r['leg']-r['required'] for r in anchors),">=",0,"mm")
    test("lower_aux","专设斜筋下直段最小锚固余量",min(i.straight-rule.low_leg*i.diameter for i in extras),">=",0,"mm")
    test("weld_space","弯折处双面侧焊缝最小可布长度余量",
         min(min(r["overlap"],i.straight)-r["weld"] for r,i in zip(anchors,bends)),">=",0,"mm")
    test("end_cover","弯筋端头距梁端最小值",min(r["tip"] for r in anchors),">=",cover_min,"mm")
    test("upturn","N7 上端与 N1、N2 竖直段端部外径包络余量",clearance['upturn_gap'],">=",0,"mm")
    test("n7","N7 两筋横向净距",2*z7-od7,">=",rule.clear_min,"mm")
    test("hook_clear","箍筋弯钩与上部纵筋及斜筋最小净距",clearance['hook_min'],">=",0,"mm")
    test("upturn_tie","N1 竖直段与首道箍筋纵向净距",clearance['upturn_tie'],">=",0,"mm")
    test("neg_web","吊点压区位于腹板内余量",stneg['web_clear'],">=",0,"mm")
    test("waist","腹板侧筋面积",clearance['waist'],">=",clearance['side_min'],"mm²")
    test("waist_end","端部侧筋面积",clearance['waist_end'],"<=",clearance['side_max'],"mm²")
    test("extra","翼缘超宽区钢筋面积",clearance['extra'],">=",clearance['required'],"mm²")
    test("through","支座通长筋比例",k0/km,">=",rule.through_fraction)
    test("spacing","箍筋间距",sv2,"<=",sv_bound,"mm")
    test("ties","一般区配箍率",Asv/(b*sv2),">=",rule.sv_min)
    test("tie_d","箍筋直径",dt,">=",max(rule.sv_dmin,d/4),"mm")
    test("size","腹板抗剪上限",Vmax,">",V0,"kN")
    test("dense","端部抗剪下限",floor_strength(sv1),">",V0,"kN")
    test("normal","一般区抗剪下限",Vfloor,">",shear(uchange),"kN")
    test("inclined","斜截面最小抗剪余量",min(r['Vu']-r['V'] for r in checks),">",0,"kN")
    test("without","不计斜筋的最小余量",min(r['Vcs']-r['V'] for r in checks),">",0,"kN")
    test("area","各排斜筋最小面积余量",min(r['have']-r['need'] for r in shares),">=",0,"mm²")
    test("overlap","各排最小搭叠量",min(r['overlap'] for r in shares[1:]),">=",0,"mm")
    test("outside","梁轴交点最小外移量",min(r['outside'] for r in bent),">=",0,"mm")
    test("arc","扣圆弧后最小净余",min(r['arc_clear'] for r in bent),">=",0,"mm")
    test("reserve","下切点最小抗弯余量",min(r['reserve'] for r in bent),">",0,"kN·m")
    test("concrete","起吊最大压应力",max(r['sc'] for r in liftrows+[stneg]),"<",rule.conc_stress*fck,"MPa")
    test("steel","起吊最大拉应力",max(r['sb'] for r in liftrows+[stneg]),"<",rule.steel_stress*fsk,"MPa")
    test("tension","起吊主拉应力上界",tau,"<",ftk,"MPa")
    if tau > rule.tau_trigger*ftk:
        test("tie_stress","起吊箍筋抗剪",taus,">=",tau,"MPa")
    test("crack","按外径量取的最大裂缝",max(x['w'] for x in cracks),"<=",rule.crack_max,"mm")
    test("nominal","按公称直径量取的最大裂缝",max(x['nom'] for x in cracks),"<=",rule.crack_max,"mm")
    test("deflection","活载长期挠度",deform['wq'],"<=",deform['limit'],"mm")
    return verdict


def prove(verdict):
    failed = [f"{v['name']}，实算 {v['value']:.7g} {v['unit']}，要求 {v['op']} {v['limit']:.7g} {v['unit']}"
              for v in verdict.values() if not v['ok']]
    require(not failed,"验算未通过，停止生成正式成果。\n"+"\n".join(failed))
    require(isclose(chosen['Mu'],mid['Mu']) and isclose(chosen['w'],cracks[-1]['w']) and
            isclose(chosen['nom'],cracks[-1]['nom']),"试配与详算不一致")
    require(all(r['inter'] is not None for r in list(sec.values())[:-1]),"缺少逐级抗力交点")
    require(isclose(wing_stations[-1],L0-wing_first) and wing_z[-1]<bi/2,"翼板筋端部或横向尺寸异常")
    require(isclose(sum(r['kg'] for r in by_size),total),"材料分组与钢筋总质量不一致")
    require(clearance['tie_gap']>=0 and isclose(side_z-dw/2,z+stR+dt/2),"箍筋与侧筋或主筋位置冲突")
    require(isclose(clearance['side']+dw+dt+clearance['tie_gap']+do+(z-do/2),b/2),"腹板半宽尺寸链不闭合")
    require(clearance['waist']<clearance['waist_end'] and uchange<extra_end<H,"支点侧筋加密段异常")
    near=sorted(waist_y+extra_y)
    require(all(rule.end_min<=v-u<=rule.end_max for u,v in zip(near,near[1:])),"支点侧筋竖向间距异常")
    require(all(v-u<=min(b,rule.side_pitch) for u,v in zip(waist_y,waist_y[1:])),"通长侧筋竖距过大")
    require(2*stR-dt>d and stH+dt<=h-2*cover_min and hook_tail>=5*dt,"箍筋内径、高度或钩尾不足")
    require(abs(((z-zaux)**2+aux_rise**2)**.5-(do+od_aux)/2)<.06 and
            abs(((z-zaux)**2+(aux_top-top)**2)**.5-(od9+od_aux)/2)<.06,"专设斜筋横向定位异常")
    require(extras[0].up==0 and extras[0].diameter==d7,"首排斜筋定位异常")
    require(all(i.R*2-i.diameter>=20*i.diameter for i in bends),"弯弧内径不足")
    require(-1e-8<=hypot(z-z7,rise7)-(do+od7)/2<.1 and -1e-8<=hypot(z-z7,y7-top)-(od9+od7)/2<.06,"N7 竖向定位异常")
    require(isclose(stirrups[n1],uchange) and isclose(stirrups[n1+n2],H),"变箍处或跨中缺箍")
    require(len(set(stirrups))==len(stirrups)==2*(n1+n2)+1 and
            max(y-x for x,y in zip(stirrups,stirrups[1:]))==sv2,"箍筋重叠或漏排")
    require(all(isclose(i+j,L) for i,j in zip(stirrups,reversed(stirrups))),"箍筋未关于跨中对称")
    require(all(i.start>=-a+cover_min and i.legs>=rule.top_leg*i.diameter and i.oblique>0 for i in bends),
            "弯筋锚固或斜直段长度不足")
    require(all(row['no']==num for num,row in enumerate(steel,1)),"钢筋编号不连续")
    for u in range(int(H)+1):
        require(resist(u)>=moment(u) and sec[layers(u,True)]['Mu']>=moment(u),f"里程 {u} mm 处抗力不足")

def results():
    verdict=evaluate()
    prove(verdict)
    governing=max(cracks,key=lambda r:r['w'])
    nominal=max(cracks,key=lambda r:r['nom'])
    weakest=min(bent,key=lambda r:r['reserve'])
    arm=min([dict(h0=sec[r['k']]['h0'],x=r['x']) for r in liftrows]+[dict(h0=h-top,x=crneg['x'])],
            key=lambda r:r['h0']-r['x']/3)
    return dict(原始资料=source,项目=info,计算系数=vars(rule),布置选择=vars(layout),自动验算=verdict,
                 选筋=dict(chosen=chosen,comparison=comparison),弯点范围=setout_limits,
                 控制值=dict(weakest=weakest,crack=governing,nominal=nominal,arm=arm,
                            gap=primary[-1].up-primary[-2].low,crack_at_mid=governing['u']==H,
                            force=fs*mid['As']/1000,flange_force=fcd*bf*hef/1000,
                            height=h-a1,top_height=h-top,transformed=n*mid['As'],
                            diameter=rule.crack_de*d,inner=(2*r2-d)/d,
                            upper_case=crmid['xp']>hef,tie_check=tau>rule.tau_trigger*ftk,
                            short_edge=edge<rule.edge_min,short_grade=fcu<float(rule.min_grade[1:]),
                            long_span=standard>rule.ordinary_span,higher_grade=standard>=rule.grade_span),
                 几何=dict(standard=standard,L0=L0,L=L,h=h,bi=bi,b=b,edge=edge,root=root,
                         a=a,H=H,hef=hef,bf=bf,A=A,xscale=xscale,mscale=mscale),
                 材料=dict(fck=fck,ftk=ftk,fcd=fcd,ftd=ftd,fcu=fcu,Ec=Ec,Es=Es,Ev=Ev,fs=fs,fsk=fsk,
                         fv=fv,fvk=fvk,xi_b=xi_b,n=n,density=steel_density),
                 题设与组合=dict(G=G,Qp=Qp,Qi=Qi,Q=Q,g0=g0,gammaG=gammaG,gammaQ=gammaQ,gammaL=gammaL,psi=psi,
                              frequent=frequent,quasi=quasi,Md=Md,Ms=Ms,Ml=Ml,V0=V0,Vc=Vc,C2=C2,
                              cover=c,nominal=cnom,cover_min=cover_min,
                              dead=components[0],vehicle=components[1],people=components[2],
                              people_factor=psi*gammaL*gammaQ,delta_v=V0-Vc),
                 构造=dict(d=d,do=do,a1=a1,z=z,top=top,first=first,tail=tail,dh=dh,dt=dt,dw=dw,
                         d9=d9,od9=od9,d12=d12,d13=d13,od10=od10,od8=od8,od_aux=od_aux,side_z=side_z,
                         wing_top=wing_top,wing_long=wing_long,wing_pitch=wing_pitch,wing_first=wing_first,
                         wing_stations=wing_stations,wing_z=wing_z,long_pitch=long_pitch,
                         d7=d7,od7=od7,z7=z7,top7=y7,rise7=rise7,d7_max=d7_max,
                         zaux=zaux,aux_top=aux_top,aux_rise=aux_rise,upper_main=upper_main,rise=rise,
                         stW=stW,stH=stH,stR=stR,hook_tail=hook_tail,zerox=zerox,endxc=endxc,endyc=endyc,
                         r1=r1,r2=r2,endtop=endtop,endleg=endleg,extra_len=extra_len,
                         As2=As2,Asv=Asv,As9=2*Abar(d9),rho_min=rho_min),
                 试配=trials,初选=trial,正截面=sec,保护层与净距=clearance,腹板侧筋=dict(N11=waist_y,N14=extra_y,端段终点=extra_end),弯筋=[i.record() for i in bends],
                 弯点检查=bent,剪力分配=shares,
                 抗剪设计=dict(Vprime=Vprime,Vcs0=Vcs0,Vlim=Vlim,Vmax=Vmax,svmax=svmax,usplit=usplit,ucon=ucon,Vfloor=Vfloor,
                            dense=floor_strength(sv1),spacing_limit=sv_bound,Vsb0=Vprime-Vcs0,alpha=alpha,Vchange=shear(uchange),xi=xi,
                            sv1=sv1,sv2=sv2,uchange=uchange,n1=n1,n2=n2,rho=Asv/(b*sv2)),
                 斜截面=checks,箍筋站位=stirrups,起吊正弯矩=liftrows,起吊负弯矩={**stneg,**crneg},
                 端部锚固=anchors,起吊主拉=dict(zero=s0,margin=n3_anchor["margin"],Vt=Vt,zmin=zmin,tau=tau,taus=taus,gs=gs,lift=lift,dyn=dyn,g=g,
                            weight=g*L0/1000,trigger=rule.tau_trigger*ftk,qk=qk,R=qk*L0/2000,span=liftspan,Mpos=Mpos,Mneg=Mneg),起吊弯矩曲线=lift_curve,裂缝=cracks,挠度=deform,钢筋=steel,
                 数量=dict(分规格=by_size,分级质量kg=mass,总kg=total,混凝土m3=vol,含钢量=total/vol),对照=options,
                 画图坐标=[gridrecord(u) for u in stations()])

def save(folder=ROOT):
    data=results()
    write_data(folder,data)
    print(f"自动试配 {chosen['bars']}Φ{d:g}，加密区至 {uchange:g} mm，箍筋 {len(stirrups)} 道，{len(data['自动验算'])} 项数值验算通过。")
    print(f"跨中 Md/Mu = {Md:.2f}/{mid['Mu']:.2f} kN·m，抗剪已核 {len(checks)} 处。")
    print(f"裂缝 {max(x['w'] for x in cracks):.5f} mm，活载长期挠度 {deform['wq']:.2f} mm，预拱 {deform['adopt']:.1f} mm。")
    print(f"一片梁混凝土 {vol:.5f} m³，钢筋 {total:.2f} kg。")
    print("上述数值仅对应题设。环境与材料、翼缘厚度、等级和推荐跨径等差异详见计算书第 8.2 节。")
if __name__=='__main__': save()

