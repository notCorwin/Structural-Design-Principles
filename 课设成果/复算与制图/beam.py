"""万崇文｜结构设计原理 B，第 2 组。用 python3 beam.py 在本目录重建校核数据。
仅需标准库。力 N，长度 mm，截面应力 MPa；对外弯矩 kN·m，剪力 kN。
u 从左支座指向跨中，y 从梁顶向下，z 从腹板中心横向量。右半镜像。
本模型适用于本题内梁，使用给定的弯矩和剪力包络；不替代整桥、桥面板和吊具设计。
"""
from __future__ import annotations
from dataclasses import dataclass
from math import pi, sin, tan, sqrt, isclose
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
# 任务书表 1、表 2。V0、Vc 是剪力设计值，γ0 在主算为 1。
L0, L, h, bi, b, edge, root = 19960, 19600, 1500, 2100, 200, 80, 160
a, H = (L0 - L)/2, L/2
G, Qp, Qi, Q, V0, Vc = 1132.83, 139.25, 963.47, 808.60, 489.25, 131.81
g0, gs, dyn, lift = 1., 26., 1.2, 400.
# 材料、规格与几何。主筋按公称截面计面积，按教材外径计构造。
fck, ftk, fcd, ftd, fcu, Ec = 23.4, 2.20, 16.1, 1.52, 35., 31500.
Es, fs, fsk, fv, fvk, xi_b = 200000., 330., 400., 250., 300., .53
n = Es/Ec
d, do, a1, z, top, first, tail = 28., 31.6, 50., 44., 67.6, 30., 280.
dh, dt, dw = 10., 8., 6.
d9,od9 = 25.,28.4                   # N9 架立筋的公称直径、排布外径
zaux, aux_top, aux_rise = 26., 76.2, 11.9
upper_main = top + (od9+do)/2        # N3~6 上肢中心距顶
c = a1-do/2
cnom = a1-d/2
hef = (edge+root)/2
bf = min(L/3, bi, b+12*hef)
A = b*h + (bi-b)*hef
vol = A*L0*1e-9
g = gs*A*1e-6
M0 = 1.2*G + 1.4*Qi + .75*1.4*Qp
Md = g0*M0
Ms, Ml = G + .7*Q + .4*Qp, G + .4*(Q+Qp)
C2 = 1+.5*Ml/Ms
Abar = lambda dia: pi*dia*dia/4
As2, Asv = 2*Abar(d), 2*Abar(dt)
rise = [a1+i*do for i in range(6)]  # 各层距底
def shape(u): return u*(L-u)/H**2
def moment(u,peak=Md): return peak*shape(u)
def shear(u): return V0-(V0-Vc)*u/H
def meet(Mu,peak=Md):
    return H*(1-sqrt(1-Mu/peak)) if Mu<=peak else None

# 试配与各层截面。只计完整、水平的受拉主筋。
def size(h0,peak=Md,F=fcd,Bf=bf,Hf=hef):
    bound = F*Bf*Hf*(h0-Hf/2)/1e6
    assert peak < bound
    x = h0-sqrt(h0*h0-2*peak*1e6/(F*Bf))
    return dict(h0=h0,limit=bound,x=x,As=F*Bf*x/fs)
trial = size(h-(25+dt+.07*h))
def section(k,F=fcd,Bf=bf,Hf=hef):
    As = k*As2
    ac = sum(rise[:k])/k
    h0 = h-ac
    x = fs*As/(F*Bf)
    assert 0 < x <= min(Hf,xi_b*h0)
    mu = fs*As*(h0-x/2)*1e-6
    p = 100*As/b/h0
    return dict(k=k,As=As,ac=ac,h0=h0,x=x,xi=x/h0,p=p,pc=min(2.5,p),Mu=mu,inter=meet(mu))
sec = {k:section(k) for k in range(2,7)}
mid, end = sec[6],sec[2]
rho_min = max(45*ftd/fs,.2)
# 9.3.7 腹板两侧通长纵筋，端部另设短筋，使支点段加密并增加截面面积。
waist_y = (200,400,540,680,820,960,1100,1300)
extra_y = (300,1200)
extra_len = 2200
extra_end = -a+first+extra_len
clearance = dict(bottom=c-dt,side=100-71-dw/2,net=2*z-do,top=32-11.5/2,
                 flange_bottom=edge-42.4-9.2/2,waist=2*len(waist_y)*Abar(dw),waist_end=2*(len(waist_y)+len(extra_y))*Abar(dw),extra=2*Abar(8))
# a1 为 N1 轴线距底，N1/N2 在同一竖面内按同心圆上弯，顶端接 N9。
endxc, r2 = -12.,3*d
r1 = r2+do
endyc = h-rise[1]-r2
endtop = top+od9/2
endleg = endyc-endtop
zerox = L-2*endxc

@dataclass(frozen=True)
class Bend:
    no: int
    layer: int             # 主筋层号，0 表示专设、焊于主筋内侧的斜筋
    y: float               # 下部水平段 y
    up: float              # 上部两切线理论交点的 u
    @property
    def id(self): return f'N{self.no}'
    @property
    def ytop(self): return upper_main if self.layer else aux_top
    @property
    def diameter(self): return d if self.layer else dh
    @property
    def R(self): return 10.5*self.diameter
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
    def legs(self): return tail if self.layer else 10*dh
    @property
    def start(self): return self.up-self.cut-self.legs
    @property
    def stop(self): return L-self.start if self.layer else self.tang+20*dh
    @property
    def oblique(self): return self.D*sqrt(2)-2*self.cut
    @property
    def arcs(self): return self.R*pi/2
    @property
    def straight(self): return L-2*self.tang if self.layer else 20*dh
    @property
    def length(self):
        return self.straight+(2 if self.layer else 1)*(self.legs+self.oblique+self.arcs)
    def record(self):
        return {key:getattr(self,key) for key in ('id','layer','diameter','y','ytop','up','low','cross',
                    'D','R','cut','tang','start','stop','oblique','arcs','legs','straight','length')}
def mainbend(k,low):
    y=h-rise[k-1]
    return Bend(k,k,y,low-(y-upper_main))
primary=[mainbend(k,u) for k,u in enumerate([1720,2760,3800,5550],3)]
extras=[Bend(7,0,h-rise[1]-aux_rise,0.),Bend(8,0,h-rise[4]-aux_rise,3300.)]
bends=sorted(primary+extras,key=lambda s:s.up)
def layers(u,physical=False):
    return 2+sum(u>=(v.tang if physical else v.low)-1e-8 for v in primary)
def resist(u,sections=sec):
    result=sections[2]['Mu']
    for i in primary:
        result+=(sections[i.layer]['Mu']-sections[i.layer-1]['Mu'])*max(0,min(1,(u-i.cross)/(i.low-i.cross)))
    return result
def bentcheck(i,sections=sec,peak=Md):
    p,q=sections[i.layer-1],sections[i.layer]
    un, uf=meet(p['Mu'],peak),meet(q['Mu'],peak)
    # 无交点意味着整跨不需要该排或不能充分利用，跨中只作距离参照。
    return dict(id=i.id,un=un,uf=uf,s1=(uf or H)-i.low,half=q['h0']/2,
                outside=(un or H)-i.cross,arc_clear=(uf or H)-i.tang-q['h0']/2,
                reserve=p['Mu']-moment(i.tang,peak))
bent=[bentcheck(i) for i in primary]

# 剪力设计，按 5.2.13 法用 95% 的混凝土与箍筋份额。
xi = .95
Vprime = shear(h/2)
Vcs0=xi*Vprime
Vlim=.5e-3*ftd*b*mid['h0']
Vmax=.51e-3*sqrt(fcu)*b*mid['h0']
ucon=(V0-Vlim)/(V0-Vc)*H
usplit=(V0-Vcs0)/(V0-Vc)*H
svmax=(.2e-6*1.1**2*(2+.6*end['pc'])*sqrt(fcu)*Asv*fv*b*end['h0']**2/Vcs0**2)
sv1, sv2, uchange = 100.,150.,1550.
stirrups = [-a+first+j*sv1 for j in range(18)]+[uchange+j*sv2 for j in range(1,56)]
stirrups=stirrups+[L-x for x in reversed(stirrups[:-1])]
def vcs(h0,p,sv=sv2,strength=fcu):
    return .45e-3*1.1*b*h0*sqrt((2+.6*p)*sqrt(strength)*Asv/(b*sv)*fv)
Vfloor=vcs(mid['h0'],end['pc'])
sbmult=.75e-3*fs*sin(pi/4)
shares=[]
for j,i in enumerate(bends):
    pos=h/2 if not j else bends[j-1].low
    vsb=max(0,shear(pos)-Vcs0)
    shares.append(dict(id=i.id,read=pos,V=vsb,need=vsb/sbmult,have=2*Abar(i.diameter),
                       overlap=(bends[j-1].low-i.up if j else 0)))
def inclined(s):
    # B 为控制点、A 为剪压区上端。反复更新 A，直至 c=0.6 min(m,3) h0(A)。
    # 任务书没有另给剪力同载弯矩，主表只作包络配对；再独立用 Vcs 下界。
    t=s+sec[layers(s)]['h0']
    for it in range(100):
        at=sec[layers(t)]
        m=moment(t)*1000/shear(t)/at['h0']
        tnew=s+.6*min(m,3)*at['h0']
        if abs(tnew-t)<1e-7: break
        t=tnew
    else: raise ValueError('投影长度未收敛')
    assert t<=H
    foot=sec[layers(s-1e-5)]
    ht=at['h0']
    C=t-s
    # 按教材，从上缘 A 连至起点钢筋合力附近；只计直斜段内的交点。
    hits={}
    for v in bends:
        meetu=(t*foot['h0']+C*(v.up-v.ytop))/(C+foot['h0'])
        off=v.cut/sqrt(2)
        if s<meetu<t and v.up+off<meetu<v.low-off: hits[v.id]=meetu
    area=sum(2*Abar(v.diameter) for v in bends if v.id in hits)
    vc=vcs(ht,foot['pc'])
    return dict(s=s,t=t,h0=ht,m=m,C=C,V=shear(t),M=moment(t),p=foot['pc'],hits=hits,Asb=area,
                Vcs=vc,Vsb=sbmult*area,Vu=vc+sbmult*area)
controls=sorted([h/2,uchange]+[v.low for v in bends])
checks=[inclined(s) for s in controls]

def cracked(Bf,Hf,As,h0,ratio):
    alpha=ratio*As
    xp=sqrt((alpha/Bf)**2+2*alpha*h0/Bf)-alpha/Bf
    aa=(alpha+(Bf-b)*Hf)/b
    bb=(2*alpha*h0+(Bf-b)*Hf**2)/b
    x=xp if xp<=Hf else sqrt(aa**2+bb)-aa
    I=(Bf*x**3-(Bf-b)*max(0,x-Hf)**3)/3+alpha*(h0-x)**2
    return dict(xp=xp,aa=aa,bb=bb,x=x,I=I)
def stresses(M,cr,h0,hbot,ratio=n):
    val=abs(M)*1e6/cr['I']
    return dict(M=M,sc=val*cr['x'],ss=ratio*val*(h0-cr['x']),sb=ratio*val*(hbot-cr['x']))
liftspan=(L0-2*lift)/1000
over=lift/1000
qk=g*dyn
Mt=g*L0/1000*(L0-4*lift)/1000/8
Mpos=Mt*dyn
Mneg=-qk*over**2/2
Vt=qk*liftspan/2
def hoistM(u):
    x=(u+a-lift)/1000
    return Mneg+qk*x*(liftspan-x)/2 if x>=0 else -qk*((u+a)/1000)**2/2
liftrows=[]
for k,t in zip(range(2,7),[v.tang for v in primary]+[H]):
    p=sec[k]
    cr=cracked(bf,hef,p['As'],p['h0'],n)
    liftrows.append(dict(k=k,t=t,**cr,**stresses(hoistM(t),cr,p['h0'],h-a1)))
crmid=liftrows[-1]
crneg=cracked(b,0,2*Abar(d9),h-top,n)
stneg=stresses(Mneg,crneg,h-top,h-top)
# 用三角形压应力时合力深度不超过 x/3（上宽下窄），取全梁保守力臂。
zmin=min([sec[r['k']]['h0']-r['x']/3 for r in liftrows]+[h-top-crneg['x']/3])
tau=Vt*1000/(b*zmin)
taus=Asv*.75*fvk/(b*sv2)

def crack(k,u,cover=c,ms=Ms,ml=Ml):
    p=sec[k]
    Ate=2*b*p['ac']
    rho=p['As']/Ate
    ss=moment(u,ms)*1e6/(.87*p['As']*p['h0'])
    w=(1+.5*ml/ms)*ss/Es*(cover+1.3*d)/(.36+1.7*max(.01,min(.1,rho)))
    return dict(k=k,u=u,Ate=Ate,rho=rho,sig=ss,w=w,ms=moment(u,ms))
cracks=[dict(**crack(k,u),nom=crack(k,u,cnom)['w'])
        for k,u in zip(range(2,7),[i.tang for i in primary]+[H])]
def deflect(E=Ec,ft=ftk,eta=1.60,hf=hef,mg=G,ms=Ms,As=mid['As'],h0=mid['h0']):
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
    B0=.95*E*I0
    r=min(1.,(Mcr/ms)**2)
    B=B0/(r+(1-r)*B0/Bcr)
    factor=5/48*1e6*L**2*eta/B
    wl,wg,wq=factor*ms,factor*mg,factor*(ms-mg)
    cam=wg+.5*wq if wl>L/1600 else 0.
    return dict(**cr,area=area,y=y,I0=I0,S0=S0,W0=W0,gamma=gamma,Mcr=Mcr,B0=B0,Bcr=Bcr,r=r,
                B=B,wl=wl,wg=wg,wq=wq,cam=cam,adopt=round(cam,1))
deform=deflect()


# 数量均按中心线总长计，不含接头增量、损耗、临时吊具、湿接缝和横隔梁。
# 仅计纵向弯剪，不按扭转或计算需压筋的封闭箍情形。双肢 U 箍上钩前后错开。
stR=20.
stW,stH=128.,(h-a1+stR)-(top-stR)
hook_tail = 56.
stL=2*(stH-2*stR)+(stW-2*stR)+2.5*pi*stR+2*hook_tail
def bar(i,title,grade,dia,pieces,length):
    lm=pieces*length/1000
    mass_m=7850*Abar(dia)*1e-6
    return dict(no=i,id=f'N{i}',name=title,mat=grade,d=dia,num=pieces,
                length=length,lm=lm,unit=mass_m,kg=mass_m*lm)
HR,HP='HRB400','HPB300'
steel=[bar(1,'底层通长',HR,28,2,zerox+pi*r1+2*endleg),
       bar(2,'二层通长',HR,28,2,zerox+pi*r2+2*endleg)]
steel += [bar(i.no,'主弯筋' if i.layer else '焊接斜筋',HR,int(i.diameter),2 if i.layer else 4,i.length) for i in primary+extras]
steel += [bar(9,'架立筋',HR,int(d9),2,L0-60),bar(10,'双肢U箍',HP,8,len(stirrups),stL),
          bar(11,'肋侧纵筋',HP,6,2*len(waist_y),L0-60),bar(12,'翼板横筋',HR,10,100,bi-60),
          bar(13,'翼板纵筋',HR,8,14,L0-60),
          bar(14,'端部侧筋',HP,6,4*len(extra_y),extra_len)]
mass={i:sum(v['kg'] for v in steel if v['mat']==i) for i in (HR,HP)}
total=sum(mass.values())
# 左半跨每隔 200 mm 布点，追加弯点、交点等特征位置。
def stations():
    return sorted({*range(0,int(H)+1,200),0,H,H/2,h/2,uchange,usplit,ucon,
             *(v[key] for v in sec.values() if v['inter'] is not None for key in ['inter']),
             *(u for v in bends for u in (v.up,v.cross,v.low,v.tang))})
def gridrecord(u):
    return dict(u=u,R=L-u,X=u/25,Yd=moment(u)/20,Yr=resist(u)/20,Md=moment(u),Mr=resist(u),
                Mu_only=sec[layers(u,True)]['Mu'],V=shear(u),Ms=moment(u,Ms),Ml=moment(u,Ml),
                cam=deform['adopt']*shape(u))

# 条件变化的独立比较。保留题给汽、人作用，不改正稿。加厚引起的增量按简支均布估计。
def option(newedge,grade1=1.1):
    hf=(newedge+root)/2
    width=min(b+12*hf,bi,L/3)
    dq=(bi-b)*(hf-hef)*1e-6*gs
    dg=dq*(L/1000)**2/8
    mm=grade1*(M0+1.2*dg)
    ss=Ms+dg
    table={k:section(k,18.4,width,hf) for k in range(2,7)}
    bent2=[bentcheck(i,table,mm) for i in primary]
    vx=grade1*(Vprime+1.2*dq*(H-h/2)/1000)
    w=max(crack(row['k'],row['u'],c,ss,Ml+dg)['w'] for row in cracks)
    wn=max(crack(row['k'],row['u'],cnom,ss,Ml+dg)['w'] for row in cracks)
    df=deflect(32500,2.40,1.45,hf,G+dg,ss)
    # 分段比较下界。A<=1550 全段加密；A>1550 时用一般区最疏间距。
    v1=grade1*(V0+1.2*dq*H/1000)
    v2=grade1*(shear(uchange)+1.2*dq*(H-uchange)/1000)
    return dict(edge=newedge,hef=hf,bf=width,dq=dq,dG=dg,M=mm,V=vx,Mu=table[6]['Mu'],
                minFlex=min([i['reserve'] for i in bent2]+[table[6]['Mu']-mm]),
                Va=v1,Vb=v2,Ra=vcs(mid['h0'],end['pc'],sv1,40),Rb=vcs(mid['h0'],end['pc'],sv2,40),
                w=w,wn=wn,wq=df['wq'],cam=df['cam'],Vcon=(A+dq*1e6/gs)*L0*1e-9)
options=[option(100),option(140)]
def screening():
    """统一控制量筛选双列、同径焊接骨架。候选只筛跨中，主案再作各区段详算。"""
    out=[]
    for dia,od in [(25,28.4),(28,31.6),(32,35.8)]:
        for k in (4,5,6):
            # 按底部最外层约 26 mm 的相同工艺控制，轴线取整至上毫米。
            cy=float(int(26+dt+od/2+.99999))
            h0=h-cy-(k-1)*od/2
            area=k*2*Abar(dia)
            x=fs*area/(fcd*bf)
            if x>hef: continue
            mu=area*fs*(h0-x/2)/1e6
            rho=min(.1,max(.01,area/(2*(h-h0)*b)))
            w=C2*Ms*1e6/(.87*h0*area*Es)*(cy-od/2+1.3*dia)/(.36+1.7*rho)
            gap=b-2*(26+dw+dt)-2*od
            out.append(dict(d=dia,bars=2*k,a=cy,As=area,Mu=mu,w=w,gap=gap,
                            ok=(mu>=Md and w<=.20 and gap>=max(40,1.25*dia))))
    return sorted(out,key=lambda r:r['As'])
trials=screening()

def prove():
    # 用于回归检查。约束冲突单列在表外，不把课题指定的材料等条件判为合规。
    assert all(isclose(v,w) for v,w in [(Md,2854.4665),(Ms,1754.55),(Ml,1511.97),(bf,1640),(A,528000)])
    assert next(v for v in trials if v['ok'])['bars']==12
    assert end['p']>=rho_min and mid['Mu']>Md
    assert min(clearance[j] for j in ('bottom','side','top','flange_bottom'))>=25
    assert 2*z-do >= max(40,1.25*d) and b*h*.001<=clearance['waist']<=b*h*.002
    assert clearance['waist']<clearance['waist_end']<=b*h*.002 and extra_end>uchange
    near=sorted(waist_y+extra_y)
    assert all(100<=v-u<=150 for u,v in zip(near,near[1:]))
    assert all(v-u<=min(b,200) for u,v in zip(waist_y,waist_y[1:]))
    assert clearance['extra']>.004*(bi-bf)/2*(edge+(root-edge)*(bi-bf)/(bi-b)/2)
    assert (2*stR-dt)>d and stH+dt<=h-50 and 4>=12/5
    assert 2*zaux-11.5>=40 and hook_tail>=5*dt
    assert abs(((z-zaux)**2+aux_rise**2)**.5-(do+11.5)/2)<.06
    assert abs(((z-zaux)**2+(aux_top-top)**2)**.5-(od9+11.5)/2)<.06
    assert abs(stirrups[0]+150)<1e-8 and stirrups[-1]==L+150 and len(set(stirrups))==145
    assert len(stirrups)==145 and max(y-x for x,y in zip(stirrups,stirrups[1:]))==sv2
    assert all(isclose(i+j,L) for i,j in zip(stirrups,reversed(stirrups)))
    assert sv2<svmax and Asv/(b*sv2)>.0014 and Vmax>V0 and Vfloor>Vprime
    assert all(x['Vcs']>x['V'] and x['Vu']>x['V'] for x in checks)
    assert all(x['need']<=x['have'] and x['overlap']>=0 for x in shares)
    assert all(x['outside']>0 and x['arc_clear']>0 and x['reserve']>0 for x in bent)
    assert all(i.start>-a+25 and i.legs>=10*i.diameter and i.oblique>0 for i in bends)
    assert all(x['sc']<.8*fck and x['sb']<.75*fsk for x in liftrows+[stneg])
    assert tau < ftk and (tau<=.25*ftk or tau<=taus)
    assert max(x['nom'] for x in cracks)<.20 and deform['wq']<L/600 and deform['wl']>L/1600
    assert all(r['minFlex']>0 and r['Vb']<r['Rb'] and r['Va']<r['Ra'] for r in options)
    # 手工图折线和更低的只计全水平主筋台阶均应包住作用包络。
    for u in range(int(H)+1):
        assert resist(u)>=moment(u) and sec[layers(u,True)]['Mu']>=moment(u)
    assert all(row['no']==num for num,row in enumerate(steel,1))

def save():
    prove()
    results=dict(题设与组合=dict(Md=Md,Ms=Ms,Ml=Ml,V0=V0,Vc=Vc,cover=c,nominal=cnom),
                 试配=trials,初选=trial,正截面=sec,保护层与净距=clearance,腹板侧筋=dict(N11=waist_y,N14=extra_y,端段终点=extra_end),弯筋=[i.record() for i in bends],
                 弯点检查=bent,剪力分配=shares,
                 抗剪设计=dict(Vprime=Vprime,Vcs0=Vcs0,Vlim=Vlim,Vmax=Vmax,svmax=svmax,usplit=usplit,ucon=ucon,Vfloor=Vfloor),
                 斜截面=checks,箍筋站位=stirrups,起吊正弯矩=liftrows,起吊负弯矩={**stneg,**crneg},
                 起吊主拉=dict(Vt=Vt,zmin=zmin,tau=tau,taus=taus),裂缝=cracks,挠度=deform,钢筋=steel,
                 数量=dict(分级质量kg=mass,总kg=total,混凝土m3=vol),对照=options,
                 画图坐标=[gridrecord(u) for u in stations()])
    (ROOT/'校核与坐标.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(f"跨中 Md/Mu = {Md:.2f}/{mid['Mu']:.2f} kN·m，抗剪已核 {len(checks)} 处。")
    print(f"裂缝 {max(x['w'] for x in cracks):.5f} mm，活载长期挠度 {deform['wq']:.2f} mm，预拱 {deform['adopt']:.1f} mm。")
    print(f"一片梁混凝土 {vol:.5f} m³，钢筋 {total:.2f} kg。")
    print("上述数值仅对应题设。环境与材料、翼缘厚度、等级和推荐跨径等差异详见计算书附录。")
if __name__=='__main__': save()

