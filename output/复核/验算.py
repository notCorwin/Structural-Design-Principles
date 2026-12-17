"""N7 共面折返候选方案专项复算。Python 3.10+，仅用标准库。

在课设目录运行 python3 -B output/复核/验算.py。读取原始任务与经校验的布置，
只向本文件所在目录写出数值。与正式版的 N7、N8 计算和出图流程相互独立。
单位为 mm、MPa、kN、kN·m。y 自梁顶向下，u 自左支座向跨中，右端镜像。
"""
import json
import math
import sys
from dataclasses import asdict, dataclass
from math import cos, sin, tan, radians, degrees, sqrt, hypot, pi, isclose
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "课设成果" / "复算与制图"
sys.path.insert(0, str(BASE))
import project

# 任务书与校验码必须配套。仅复用不变的题设、材料和原稿基本布置。
ref = project.read_data()
info, geom, loads = project.select(project.assignment())
a0, p, mat = ref["构造"], ref["题设与组合"], ref["材料"]
L0, L = (round(float(v)*1000) for v in geom[1:3])
h, bi, b, ef, rt = map(int, geom[3:])
G, P, QI, Q, V0, VH = map(float, loads[2:8])
H, a = L/2, (L0-L)/2
hf = (ef+rt)/2
bf = min(bi, L/3, b+12*hf)
fs, fv, fcd, ftd, Ec, Es, fck, ftk, fcu = (mat[key] for key in
    ("fs", "fv", "fcd", "ftd", "Ec", "Es", "fck", "ftk", "fcu"))
d, od, d9, od9, dt, z = (a0[key] for key in ("d","do","d9","od9","dt","z"))
y9, a1 = a0["top"], a0["a1"]
g0, gammaL = p["g0"], p["gammaL"]
Mu0 = g0*(1.2*G+1.4*gammaL*(QI+.75*P))
Ms, Ml = G+.7*Q+.4*P, G+.4*(Q+P)
c2 = 1+.5*Ml/Ms
c_nom, c_rib = a1-d/2, a1-od/2
As2, Asv = pi*d*d/2, pi*dt*dt/2
Y = [h-a1-j*od for j in range(6)]
top = y9+(od+od9)/2
ties = ref["箍筋站位"]
split = ref["抗剪设计"]["uchange"]
dense, normal = ref["抗剪设计"]["sv1"], ref["抗剪设计"]["sv2"]
assert (d,d9,z,dt,L,L0,b,h,ef,rt,g0,gammaL)==(28,25,44,8,19600,19960,200,1500,80,160,1,1)
assert (dense,normal,split,len(ties))==(100,150,1550,145)
assert all(isclose(i,j) for i,j in zip((Mu0,Ms,Ml), (p["Md"],p["Ms"],p["Ml"])))
assert all(isclose(v-u, dense if u<split or u>=L-split else normal)
           for u,v in zip(ties,ties[1:]))

def M(u, peak=Mu0):
    return peak*u*(L-u)/H**2

def V(u):
    return g0*(V0+(VH-V0)*u/H)

def where(cap, peak=Mu0):
    return None if cap>peak else H*(1-sqrt(1-cap/peak))

def root(f, left, right):
    fl = f(left)
    assert fl*f(right)<=0, (fl,f(right),left,right)
    if fl==0:
        return left
    for _ in range(75):
        mid = (left+right)/2
        if fl*f(mid)>0:
            left = mid
        else:
            right = mid
    return (left+right)/2

def section(k):
    area = k*As2
    h0 = sum(Y[:k])/k
    x = fs*area/(fcd*bf)
    assert x<hf and x<mat["xi_b"]*h0
    mu = fs*area*(h0-x/2)/1e6
    assert isclose(mu,ref["正截面"][str(k)]["Mu"])
    return dict(k=k, area=area, h0=h0, x=x, Mu=mu, full=where(mu),
                P=min(2.5,100*area/(b*h0)), percent=100*area/(b*h0))

sec = {k:section(k) for k in range(2,7)}

# 几何用圆弧中心、半径及始末角记录，正角在纸上顺时针。
def line(a,b):
    return dict(kind="line", start=a, end=b, length=math.dist(a,b))

def arc(u,y,r,i,j):
    def point(theta):
        return (u+r*cos(radians(theta)), y+r*sin(radians(theta)))
    return dict(kind="arc", center=(u,y), radius=r, begin=i, finish=j,
                start=point(i), end=point(j), length=r*abs(radians(j-i)))

def link(*parts):
    for p1,p2 in zip(parts,parts[1:]):
        assert math.dist(p1["end"],p2["start"])<1e-7
    return list(parts)

def samples(parts, angle=.25):
    points = [parts[0]["start"]]
    for item in parts:
        if item["kind"]=="arc":
            i,j=item["begin"],item["finish"]
            n=math.ceil(abs(i-j)/angle)
            for k in range(1,n):
                t=radians(i+(j-i)*k/n)
                points.append((item["center"][0]+item["radius"]*cos(t),
                               item["center"][1]+item["radius"]*sin(t)))
        points.append(item["end"])
    return points

@dataclass(frozen=True)
class Bent:
    k: int
    B: float
    angle: float

    @property
    def alpha(self):
        return radians(self.angle)

    def geometry(self):
        k,B,A=self.k,self.B,self.alpha
        y=Y[k-1]
        r=10.5*d
        cut=r*tan(A/2)
        U=B-(y-top)/tan(A)
        tip=U-cut-10*d
        T=B+cut
        c=B-(y-h/2)/tan(A)
        upper=arc(U-cut,top+r,r,-90,self.angle-90)
        lower=arc(T,y-r,r,self.angle+90,90)
        shape=link(line((tip,top),upper["start"]),upper,
                   line(upper["end"],lower["start"]),lower,line(lower["end"],(H,y)))
        assert abs(math.atan2(lower["start"][1]-upper["end"][1],
                              lower["start"][0]-upper["end"][0])-A)<1e-10
        return dict(**asdict(self), name=f"N{k}", y=y, U=U, tip=tip, T=T, cross=c,
                    radius=r, cut=cut, top_tan=U-cut, straight_start=upper["end"][0],
                    straight_end=lower["start"][0], shape=shape, length=2*sum(it["length"] for it in shape))

bars=[Bent(3,1700,60).geometry(),Bent(4,2760,45).geometry(),
      Bent(5,3920,45).geometry(),Bent(6,5050,45).geometry()]
d7, od7, vertical, leg, alpha7 = 8, a0["od8"], 100.,360.,45.
assert a0["d13"]==d7 and od7==9.2
R=10.5*d7
yt,yl=y9+(od9+od7)/2, Y[1]-(od+od7)/2
yy=yt+R+vertical
cut7=R*tan(pi/8)
y0=yy+cut7
B7=yl-y0
T7=B7+cut7
A7=arc(R,yt+R,R,-90,-180)
C7=arc(R,yy,R,180,135)
D7=arc(T7,yl-R,R,135,90)
shape7=link(line((R+leg,yt),A7["start"]), A7,
            line(A7["end"],C7["start"]), C7, line(C7["end"],D7["start"]),
            D7, line(D7["end"],(T7+leg,yl)))
n7=dict(name="N7",diameter=d7,outer=od7,z=z,yt=yt,yl=yl,y0=y0,vertical=vertical,leg=leg,
        U=0.,B=B7,T=T7,cross=h/2-y0,upper_start=R,upper_end=R+leg,lower_end=T7+leg,
        radius=R,angle=alpha7,straight_start=C7["end"][0],straight_end=D7["start"][0],
        shape=shape7,length=sum(i["length"] for i in shape7))
assert isclose(n7["length"],2*leg+vertical+pi*R+sqrt(2)*B7-2*cut7)
for prev,bar in zip([n7]+bars,bars):
    bar["overlap"]=prev["B"]-bar["U"]
    bar["straight_overlap"]=prev["straight_end"]-bar["straight_start"]
    assert bar["overlap"]>=0


def point_segment(p,q,r):
    x,y=p
    a,b=q
    i,j=r[0]-a,r[1]-b
    t=max(0,min(1,((x-a)*i+(y-b)*j)/(i*i+j*j)))
    return hypot(x-a-t*i,y-b-t*j)

def clearances():
    # 竖肢和上端分别检查，N7 与 N2、N9 的设计焊接位置允许沿直段贴靠。
    n3=bars[0]
    gap73=hypot(n3["tip"]-(R+leg),top-yt)-(od+od7)/2
    gap72=-a0["endxc"]+a0["r2"]-(od+od7)/2
    toe=hypot(n3["T"]-T7-leg,yl-(Y[2]-n3["radius"]))-n3["radius"]-(od+od7)/2
    sr=a0["stR"]
    # 对 N10 的弯钩段，先投影到横截面。N7 在 y>=yt，弯钩直尾朝梁心下降。
    q=(z-sr/sqrt(2),y9-sr/sqrt(2))
    tail=a0["hook_tail"]/sqrt(2)
    r=(q[0]-tail,q[1]+tail)
    hk=point_segment((z,yt),q,r)-(dt+od7)/2
    # 弯钩圆弧在 y<=y9，N7 到 (z,y9) 的下方，最近弧点在外端。
    arc_gap=hypot(sr,yt-y9)-(dt+od7)/2
    assert h-yl> a1+sr and yt>y9 and z>q[0]>r[0]>-z
    # N7 位于 z=±44。侧箍净距对任意里程都成立，N11、N14 用横向投影下界。
    gaps=dict(N7_N3_tip=gap73, N7_N3_tip_du=n3["tip"]-R-leg,
              N7_N3_toe=toe, N7_N2_upright=gap72,
              N7_N1_upright=-a0["endxc"]+a0["r1"]-(od+od7)/2,
              N7_N9=yt-y9-(od7+od9)/2, N7_N2=Y[1]-yl-(od+od7)/2,
              N7_transverse=2*z-od7, main_transverse=2*z-od,
              N7_N10_side=sr-(dt+od7)/2,
              N7_N10_hook=min(arc_gap,hk),N7_N10_bottom=h-a1+sr-yl-(dt+od7)/2,
              N7_N11_N14=a0["side_z"]-z-(a0["dw"]+od7)/2,
              N7_N12=yt-a0["wing_top"]-(a0["od10"]+od7)/2,
              N7_N13=min(a0["wing_z"])-z-(a0["od8"]+od7)/2,
              main_N10_side=sr-(dt+od)/2, N7_cover=min(a-od7/2, b/2-z-od7/2,
                                                     yt-od7/2,h-yl-od7/2),
              N6_quarter=bars[-1]["straight_end"]-H/2)
    assert min(gaps.values())>-1e-8 and n3["tip"]>R+leg
    assert bars[-1]["straight_start"]<H/2<bars[-1]["straight_end"]
    return {k:0. if abs(v)<1e-10 else v for k,v in gaps.items()}

def detail():
    f=fs*pi*d7*d7/4000
    lt=33*d7
    weld=5*d7
    checks=[]
    # 仅用于验证位置可排，不代表焊接工艺。每侧给一条连续焊缝的投影范围。
    for name,u,v,center in [("N9",R,R+leg,200),("N2",T7,T7+leg,1300)]:
        i,j=center-weld/2, center+weld/2
        gap=min(abs(center-t) for t in ties)-weld/2-dt/2
        assert j<v and i-u>=10*d7 and gap>0
        # 另按 9.3.11 的骨架侧焊示意，从切点起试排。标记投影穿过的箍筋。
        checks.append(dict(target=name,region=[u,v],weld=[i,j],from_arc=i-u,
                           remaining=v-j,clear_to_stirrup=gap,
                           at_bend=[u,u+weld],intersect_u=[x for x in ties if u-dt/2<x<u+weld+dt/2]))
    # 若整段按弯钩计，取入弧点为投影起点，沿斜筋向左上方的单位切向量投影。
    # 上部 90° 圆弧在圆心角 225° 处取得最大值，不能把回头段全长沿入筋方向相加。
    p0=C7["end"]
    pmax=(R-R/sqrt(2),yt+R-R/sqrt(2))
    def projection(p):
        return ((p0[0]-p[0])+(p0[1]-p[1]))/sqrt(2)
    proj=projection(pmax)
    assert isclose(proj,R+vertical/sqrt(2))
    assert isclose(proj,max(map(projection,samples(shape7[:4]))))
    lower_proj=sum(T-D for T,D in zip(shape7[-1]["end"],D7["start"]))/sqrt(2)
    assert isclose(lower_proj,(R+leg)/sqrt(2))
    # 入筋方向下把起算截面从入弧点沿斜直段向下游移动 δ，投影会增加 δ。
    critical_u=p0[0]+(28*d7-proj)/sqrt(2)
    screening=h/2
    assert p0[0]<critical_u<screening<n7["straight_end"]
    return dict(straight=lt, tension_20d=20*d7, compression_10d=10*d7,
                minGB=200, normal=max(200,lt), disturbed=lt*1.25,
                reserve=leg-max(200,lt), reserve25=leg-1.25*lt,
                hooked=28*d7, along_vertical=R+vertical, virtual_u=yt-y0,
                projection=proj,projection_outer=proj+od7/2,start=p0,maximum=pmax,
                critical_u=critical_u,screening_u=screening,at_screening=proj+(screening-p0[0])*sqrt(2),
                projection_tip=projection(shape7[0]["start"]),
                needGB=200-proj,needHook=28*d7-proj,lower_projection=lower_proj,
                weld_length=weld, welds=checks, force=f, weld_line_N_per_mm=f*1000/(2*weld),
                radial_N_per_mm=f*1000/R, nominal_MPa=f*1000/(R*d7),
                force45=2*f*sin(pi/8),force90=2*f*sin(pi/4),force135=2*f*sin(3*pi/8),
                anchor_average_MPa=f*1000/(pi*d7*leg),
                straight_needed_if_splice_main=15*d, main_top_length=10*d)

def trial_range():
    """仅作条件反算。固定上下层位和 N3，按等半径、斜入筋方向投影筛选竖段长度。"""
    n3=bars[0]
    limit=yl-yt-sqrt(2)*R-n3["U"]
    trial=210.
    bt=yl-yt-sqrt(2)*R-trial
    ut=bt+cut7
    proj=R+trial/sqrt(2)
    pt=arc(R,yt+R+trial,R,180,135)["end"]
    pmax=detail()["maximum"]
    assert isclose(proj, sum(m-n for m,n in zip(pt,pmax))/sqrt(2))
    assert isclose(bt,yl-pt[1]+pt[0])
    assert proj>=28*d7 and bt>n3["U"] and ut+leg>1320 and 1280-ut>=10*d7
    return dict(lower200=(200-R)*sqrt(2),lower224=(28*d7-R)*sqrt(2),
                lower280=(1.25*28*d7-R)*sqrt(2),maxVertical=limit,
                maxProjection=R+limit/sqrt(2),v=trial,proj=proj,overlap=bt-n3["U"],
                B=bt,T=ut,tip=ut+leg,straight_overlap=bt-cut7/sqrt(2)-n3["straight_start"])

def local_nodes():
    """JTG 3362 附录 B 的条件核对。按单根等拉力、分开两转角做局部平衡。
    只反算压杆和节点界面有效面积需求，不以整片腹板代替实际节点界面。
    """
    det=detail()
    F=det["force"]
    beta=1.30
    eps=fs/Es
    node_stress=.65*beta*fcd
    checks=[]
    for delta in (45,90):
        angle=(180-delta)/2
        assert angle>=25
        cforce=det[f"force{delta}"]
        et=eps+(eps+.002)/tan(radians(angle))**2
        ce=min(.85*beta*fcd,beta*fcd/(.8+170*et))
        checks.append(dict(turn=delta,angle=angle,F=cforce,eps1=et,fce=ce,
                           Acs=g0*cforce*1000/ce,An=g0*cforce*1000/node_stress))
    # 由两侧拉杆矢量和确定压杆轴线。两条压杆延长线交于 merge。
    merge_x=(y0-yt)/(1+tan(pi/8))
    merge=(merge_x,yt+merge_x)
    nodes=[(0,y0),(0,yt)]
    assert isclose(merge[1],y0-merge_x*tan(pi/8))
    for (u,y),r,dx,dy in zip(nodes,checks,[1/sqrt(2),1],[1/sqrt(2)-1,1]):
        assert isclose(hypot(dx,dy)*F,r["F"]) and isclose((merge[1]-y)/(merge[0]-u),dy/dx)
    # 表面网只计实际分布钢筋。按两面合计的条带核查，不计内部主筋和斜筋。
    side=ref["腹板侧筋"]
    rows=sorted(side["N11"]+side["N14"])
    assert side["端段终点"]>=h and rows[0]>rt and a0["dw"]==6
    pitches=sorted(set(v-u for u,v in zip(rows,rows[1:])))
    Aw=pi*a0["dw"]**2/2
    sx=[dict(pitch=s,pct=100*Aw/(b*s)) for s in pitches]
    sy=[dict(pitch=s,pct=100*Asv/(b*s)) for s in (dense,normal)]
    assert max(w["pct"] for w in sx)<.30<=min(w["pct"] for w in sy)
    return dict(F=F,eps=eps,beta_c=beta,beta_n=.65*beta,fnode=node_stress,checks=checks,
                Tface=F*1000*g0/node_stress,combined_angle=(180-135)/2,merge=merge,nodes=nodes,
                levels=rows,web_long=sx,web_vert=sy,area=Aw*len(rows),pct=100*Aw*len(rows)/(b*h),
                smax=Aw/(b*.003),gross_area_needed=b*h*.003)

def crack(k,u,cover=c_nom,move=0.,ms=Ms,ml=Ml):
    g=sec[k]
    h0=g["h0"]-move
    area=g["area"]
    rho=area/(2*(h-h0)*b)
    ss=M(u,ms)*1e6/(.87*area*h0)
    w=(1+.5*ml/ms)*ss/Es*(cover+move+1.3*d)/(.36+1.7*max(.01,min(.10,rho)))
    return dict(u=u,As=area,h0=h0,rho=rho,ss=ss,cover=cover+move,w=w)

def flexure():
    ret=[]
    for k,mark in enumerate(bars+[None],2):
        t=mark["T"] if mark else H
        p=sec[k]
        item=dict(name=mark["name"] if mark else "跨中",k=k,u=t,Mu=p["Mu"],Md=M(t),
                  margin=p["Mu"]-M(t), crack=crack(k,t), rib=crack(k,t,c_rib)["w"])
        if mark:
            full=sec[k+1]["full"]
            item.update(un=p["full"],uf=full,half=sec[k+1]["h0"]/2,
                        outside=p["full"]-mark["cross"],
                        measured=(full or H)-mark["B"],
                        offset=(full or H)-t-sec[k+1]["h0"]/2)
        ret.append(item)
    return ret

def sensitivity():
    t=bars[0]["T"]
    q={}
    for name,cover in [("nom",c_nom),("rib",c_rib)]:
        f=lambda move:crack(2,t,cover,move)["w"]
        limit=where(.2,crack(2,H,cover)["w"])
        q[name]=dict(w0=f(0.),w1=f(1.),w2=f(2.),tol_y=root(lambda x:f(x)-.2,0,8),
                     limit_u=limit,margin_u=limit-t)
    return q

def alternatives():
    """不改题设。仅对照 C40、一级且翼缘加厚时，原纵筋下的裂缝和初估箍距。"""
    rows=[]
    for edge in (100,140):
        dq=(edge-ef)*(bi-b)/2*1e-6*26
        dg=dq*(L/1000)**2/8
        peak=1.1*(Mu0+1.2*dg)
        vp=1.1*(V(h/2)+1.2*dq*(H-h/2)/1000)
        t=sec[2]
        pitch=.2e-6*1.1**2*(2+.6*t["P"])*sqrt(40)*Asv*fv*b*t["h0"]**2/(vp**2)
        cracks=[]
        for r in flexure():
            def wc(c):
                return crack(r["k"],r["u"],cover=c,ms=Ms+dg,ml=Ml+dg)["w"]
            cracks.append(dict(name=r["name"],u=r["u"],nominal=wc(c_nom),outer=wc(c_rib)))
        rows.append(dict(edge=edge,dq=dq,dG=dg,Md=peak,Vp=vp,pitch=pitch,
                         critical=max(cracks,key=lambda v:v["nominal"]),cracks=cracks))
    return rows


def layers(u,physical=True):
    return 2+sum(u>=v["T" if physical else "B"] for v in bars)

def Vcs(h0,pct,pitch):
    return .45e-3*1.1*b*h0*sqrt((2+.6*pct)*sqrt(fcu)*Asv*fv/(b*pitch))

def shear():
    # 同时按最小有效高度和最小纵筋率估计抗剪下界。弯起钢筋贡献全部取零。
    vp=V(h/2)
    k0=sec[2]
    hmin=sec[6]["h0"]
    xi=1.
    svmax=.2e-6*1.1**2*(2+.6*k0["P"])*sqrt(fcu)*Asv*fv*b*k0["h0"]**2/(xi*vp)**2
    floor1=Vcs(hmin,k0["P"],dense)
    floor2=Vcs(hmin,k0["P"],normal)
    rows=[]
    # 以 5.2.10 的剪切投影检查下折点及实际下切点两种控制里程。
    # 上端 t 遍历每一段 h0，找出所有相容解。这里只做课程包络试算，结论另据两区下界。
    cuts=[0.]+[v["T"] for v in bars]+[H]
    controls=[("h/2",h/2),("变箍",split),("N7 下端",T7+leg)]
    for v in [n7]+bars:
        controls.extend([(v["name"]+" B",v["B"]),(v["name"]+" T",v["T"])])
    for label,s in sorted(controls,key=lambda x:x[1]):
        mode=[]
        for k,(l,r) in enumerate(zip(cuts,cuts[1:]),2):
            l=max(s,l)
            if l>r:
                continue
            h0=sec[k]["h0"]
            def residual(t):
                return t-s-.6*min(M(t)*1000/V(t),3*h0)
            if residual(l)*residual(r)>0:
                continue
            t=root(residual,l,r)
            if k!=layers(t):
                continue
            assert abs(residual(t))<1e-6
            foot=sec[layers(s-1e-6)]
            p=foot["P"]
            cap=Vcs(h0,p,normal)
            mode.append(dict(name=label,s=s,t=t,C=t-s,h0=h0,P=p,m=M(t)*1000/V(t)/h0,
                             M=M(t),V=V(t),Vcs=cap,margin=cap-V(t),bound=floor2-V(t)))
        assert len(mode)==1,(label,mode)
        rows+=mode
    # 首条 h/2 试算截面与 N7 实际斜段相交。在两种压区深度间进行几何检查。
    def intersection(x):
        s,t=rows[0]["s"],rows[0]["t"]
        r=(h-x)/(t-s)
        u=(h-y0+r*s)/(1+r)
        assert n7["straight_start"]<u<n7["straight_end"]
        return dict(x=x,u=u,y=u+y0,to_top_tangent=(u-n7["straight_start"])*sqrt(2),
                    to_bottom_tangent=(n7["straight_end"]-u)*sqrt(2))
    hits=[intersection(x) for x in (0.,sec[6]["x"])]
    return dict(xi=xi,Vp=vp,sv_limit=svmax,Asv=Asv,pct=100*Asv/(b*normal),hits=hits,
                lower_dense=floor1,lower_normal=floor2,Vsplit=V(split),top=V(0),
                margin_dense=floor1-V(0),margin_normal=floor2-V(split),
                upper=.51e-3*sqrt(fcu)*b*hmin,no_need=.5e-3*ftd*b*hmin,
                Pmin=k0["P"],hmin=hmin,rows=rows,
                gamma11_spacing=svmax/1.1**2, gamma11_margin=floor2-1.1*V(split),
                gamma11_max_M=Mu0*1.1,gamma11_mid_margin=sec[6]["Mu"]-Mu0*1.1)

def moment_bound(mode="path"):
    """校核 5.2.14-1 的保守下界。涵盖按式 -2 能成立的任意直斜截面。
    t 为受压端里程。足点在跨内，按一条直线由受拉边向跨中切至压区。
    不计 N7、箍筋的正力矩，只沿用能保证切中下部区段的主筋。
    为规避上弯及锚固端，直到截线不可能经过从端头沿筋 33d 的范围，才计该排。
    这一附加筛选服务于几何下界，并非用曲线展长替代规范对弯钩的投影规定。
    """
    # path 为沿筋距离筛选、完全不计箍筋。near / far 均按斜向投影筛选。
    # near 覆盖 s<=h/2，far 覆盖 s>=h/2。仅在 near 中使用确认穿过的竖肢。
    assert mode in ("path","near","far")
    F=As2*fs/1000
    W=Asv*fv/1000
    smin=h/2 if mode=="far" else 0.
    # 仅计 N1～N6。压区位置取全部主筋均为水平的最深值，对力臂不利。
    ymax=sec[6]["x"]/2
    assert 2*ymax<hf and top>2*ymax
    intervals=[]
    limits=[0.]
    details=[]
    for v in bars:
        theta=radians(v["angle"])
        u,vv=v["shape"][1]["end"]
        if mode=="path":
            left=33*d-10*d-v["radius"]*theta
        else:
            left=33*d-10*d*cos(theta)-v["radius"]*sin(theta)
            # 下弧及水平段沿任一局部切线的投影不短于两端角的较小值。
            xi,yi=v["shape"][3]["start"]
            assert min(xi-v["tip"],(xi-v["tip"])*cos(theta)+(yi-top)*sin(theta))>33*d
        assert 0<left<v["shape"][2]["length"]
        u,vv=u+left*cos(theta),vv+left*sin(theta)
        # 从(s,h)到(t,x)的截线，有 u_cut(y)>=t*(1-y/h)+smin*y/h。
        if mode!="path":
            assert isclose((u-v["tip"])*cos(theta)+(vv-top)*sin(theta),33*d)
        start=max(v["T"],(u-smin*vv/h)/(1-vv/h))
        limits.append(start)
        details.append(dict(name=v["name"],u=u,y=vv,threshold=start,
                            saturated=v["B"]+(v["y"]-ymax)*tan(theta/2)))
    limits.append(H)
    assert limits==sorted(limits)

    def arm(t,i):
        y=Y[i-1]-ymax
        if i<=2:
            return y
        v=bars[i-3]
        A=radians(v["angle"])
        return min(y, y*cos(A)+(t-v["B"])*sin(A))
    pieces=[(k,a,b) for k,(a,b) in enumerate(zip(limits,limits[1:]),2)]
    if mode=="near":
        pieces[:1]=[(2,0.,bars[0]["T"]),(2,bars[0]["T"],limits[1])]
    for k,left,right in pieces:
        # 只取指定子集。在 s∈[0,h/2]、t∈[left,right]、x∈[0,xmax] 上
        # 对所有角点检查穿越高度的上下界。高度在这三个变量上分别单调增加。
        stations=[]
        if mode=="near" and left>0:
            stations=[j for j in ties if (850 if k==2 else 1150)<=j<=1700]
            for j in stations:
                low=h*(1-j/left)
                high=2*ymax+(h-2*ymax)*(right-j)/(right-h/2)
                assert h/2<j<left and y9<low<=high<Y[0]
        # min(常数,一次式) 在折点之间为线性。扣去抛物线后为凸二次式，验两端及驻点。
        knots=sorted({left,right,*[row["saturated"] for row in details[:k-2]
                                   if left<row["saturated"]<right]})
        def capacity(t):
            return (F*sum(arm(t,i) for i in range(1,k+1))+W*sum(t-j for j in stations))/1000
        candidates=list(knots)
        for u,v in zip(knots,knots[1:]):
            slope=(capacity(v)-capacity(u))/(v-u)
            vertex=H-slope*H**2/(2*Mu0)
            if u<vertex<v:
                candidates.append(vertex)
        t=min(candidates,key=lambda q:capacity(q)-M(q))
        intervals.append(dict(k=k,left=left,right=right,t=t,Mlow=capacity(t),M=M(t),
                              margin=capacity(t)-M(t),points=candidates,stations=stations))
    return dict(mode=mode,force=F,W=W,max_x=2*ymax,limits=details,intervals=intervals,
                minimum=min(r["margin"] for r in intervals))


def moment_examples():
    """式 5.2.14-2 的可复算平衡例，不拿剪切投影代替抗弯投影。
    依次只保留 N1 至当排及实际穿过的竖直箍肢。设斜面切到当排下圆弧，
    由竖向平衡反求局部切角，再由轴向平衡和交点反推足点，回查实际箍筋根数。
    """
    out=[]
    F=fs*As2/1000
    W=fv*Asv/1000
    for mark,t in zip(bars,(2500.,3700.,4220.,5400.)):
        k=mark["k"]
        valid=[]
        for n in range(1,math.ceil(V(t)/W)+1):
            v=(V(t)-n*W)/F
            if not 0<v<sin(radians(mark["angle"])):
                continue
            alpha=math.asin(v)
            x=1000*F*(k-1+cos(alpha))/(fcd*bf)
            u=mark["T"]-mark["radius"]*v
            y=mark["y"]-mark["radius"]*(1-cos(alpha))
            s=t-(t-u)*(h-x)/(y-x)
            if s<0 or (k>3 and s<bars[k-4]["T"]):
                continue
            stations=[j for j in ties if s<j<t]
            if len(stations)!=n:
                continue
            heights=[x+(h-x)*(t-j)/(t-s) for j in stations]
            if not all(y9<i<Y[0] for i in heights):
                continue
            arm=(y-x/2)*cos(alpha)+(t-u)*v
            horiz=F*sum(yi-x/2 for yi in Y[:k-1])/1000
            bent=F*arm/1000
            stir=W*sum(t-j for j in stations)/1000
            vu=F*v+len(stations)*W
            mu=horiz+bent+stir
            assert abs(vu-V(t))<1e-8 and abs((t-u)*(h-x)-(t-s)*(y-x))<1e-5
            assert abs(x*fcd*bf-(k-1+cos(alpha))*F*1000)<1e-6 and mu>M(t)
            valid.append(dict(name=mark["name"],s=s,t=t,C=t-s,theta=degrees(alpha),x=x,
                              u=u,y=y,positions=stations,heights=heights,n=n,Fsb=F*v,Fsv=n*W,
                              V=V(t),lhs=M(t),Ms=horiz,Msb=bent,Msv=stir,rhs=mu,margin=mu-M(t)))
        assert valid
        out.append(min(valid,key=lambda r:r["margin"]))
    return out

def cr_props(width,flange,ys,area,ec=Ec):
    """钢筋分层换算。x 从受压面量，混凝土压区按分块积分。"""
    ratio=Es/ec
    def residual(x):
        return (width*x*x-(width-b)*max(0,x-flange)**2)/2-ratio*area*sum(y-x for y in ys)
    x=root(residual,0,min(ys))
    ic=(width*x**3-(width-b)*max(0,x-flange)**3)/3
    I=ic+ratio*area*sum((y-x)**2 for y in ys)
    yc=(width*min(x,flange)**2*(x-min(x,flange)*2/3)/2 if x<=flange else
        (b*x**3+(width-b)*(3*x*flange**2-2*flange**3))/6)
    # 三角形压应力合力点，翼板较宽时其深度不超过 x/3。
    yc/=((width*x*x-(width-b)*max(0,x-flange)**2)/2)
    assert yc<=x/3+1e-7 and yc>0
    return x,I,yc

def hoist():
    lift=ref["布置选择"]["lift"]
    assert lift==a
    e=lift/1000
    span=L/1000
    q=1.2*26*(b*h+(bi-b)*hf)*1e-6
    neg=-q*e**2/2
    pos=q*span**2/8+neg
    reaction=q*L0/2000
    vmax=q*span/2
    zero=2*lift/(1+sqrt(1-4*lift/L0))-a
    def hm(t):
        return neg+q*t*(L-t)/2e6
    assert abs(hm(zero))<1e-10
    rows=[]
    for k,at in enumerate([v["T"] for v in bars]+[H],2):
        x,I,yc=cr_props(bf,hf,Y[:k],As2)
        v=hm(at)*1e6/I
        # 和原稿一样把钢筋集中在合力点，再给分层精算作独立交叉核对。
        xc,Ic,_=cr_props(bf,hf,[sec[k]["h0"]],k*As2)
        assert isclose(xc,x) and Ic<I
        rows.append(dict(k=k,t=at,M=hm(at),x=x,I=I,z=sec[k]["h0"]-yc,lower_z=sec[k]["h0"]-x/3,
                         sc=v*x,ss=v*Es/Ec*(Y[0]-x),sc0=v*x*I/Ic,ss0=v*Es/Ec*(Y[0]-x)*I/Ic))
    xn,In,ycn=cr_props(b,0,[h-y9],pi*d9*d9/2)
    vn=abs(neg)*1e6/In
    zmin=min([r["lower_z"] for r in rows]+[h-y9-ycn])
    tau=vmax*1e3/(b*zmin)
    tauv=Asv*.75*mat["fvk"]/(b*normal)
    return dict(q=q,neg=neg,pos=pos,V=vmax,reaction=reaction,zero=zero,
                start_M=hm(R),tip_M=hm(R+leg),N3_M=hm(bars[0]["tip"]),rows=rows,
                neg_x=xn,neg_I=In,bottom=vn*xn,top9=vn*Es/Ec*(h-y9-xn),
                top13=vn*Es/Ec*(h-a0["wing_long"]-xn),zmin=zmin,tau=tau,
                tauv=tauv,trigger=.25*ftk,sc_lim=.8*fck,ss_lim=.75*mat["fsk"],
                max_sc=max(v["sc"] for v in rows),max_ss=max(v["ss"] for v in rows),
                max_sc0=max(v["sc0"] for v in rows),max_ss0=max(v["ss0"] for v in rows))


def deflection(width):
    # 跨中等刚度为课设算法，分段变刚度及全开裂为独立的敏感性复核。
    def properties(k,distributed):
        group=sec[k]
        ys=Y[:k] if distributed else [group["h0"]]
        As=group["area"]/len(ys)
        x,I,_=cr_props(width,hf,ys,As)
        steel=As*(Es/Ec-1)
        parts=[(b*h,h/2,h),(hf*(width-b),hf/2,hf)]+[(steel,y,0) for y in ys]
        y0=sum(w*cy for w,cy,_ in parts)/sum(w for w,cy,_ in parts)
        i0=sum(w*((cy-y0)**2+height**2/12) for w,cy,height in parts)
        s0=(b*y0**2+(width-b)*hf*(2*y0-hf))/2
        return dict(x=x,I=I,y0=y0,I0=i0,Mcr=2*s0*ftk/1e6,B0=.95*Ec*i0,Bcr=Ec*I)
    def inv(g,m):
        f=1. if m<=g["Mcr"] else (g["Mcr"]/m)**2
        return f/g["B0"]+(1-f)/g["Bcr"]
    mid=properties(6,False)
    factor=1.6*1e6
    wl=5/48*factor*L**2*Ms*inv(mid,Ms)
    cuts=[0.]+[v["T"] for v in bars]+[H]
    split_rows=[]
    for k,(l,r) in enumerate(zip(cuts,cuts[1:]),2):
        g=properties(k,True)
        # 左右对称。单位荷载法在左半跨的虚弯矩为 u/2，双侧相加后为 u。
        def integral(u):
            return (L*u**3/3-u**4/4)/H**2
        cracked=factor*Ms*(integral(r)-integral(l))/g["Bcr"]
        def func(u):
            return factor*M(u,Ms)*inv(g,M(u,Ms))*u
        def simpson(steps):
            dx=(r-l)/steps
            return dx/3*(func(l)+func(r)+sum((4 if j%2 else 2)*func(l+j*dx) for j in range(1,steps)))
        value=simpson(1000)
        assert abs(value-simpson(2000))<1e-5 and value<cracked
        split_rows.append(dict(k=k,left=l,right=r,**g,wl=value,fully_cracked=cracked))
    def summary(v):
        wg=v*G/Ms
        return dict(wl=v,wg=wg,wq=v-wg,camber=wg+.5*(v-wg))
    return dict(width=width,limit=L/600,camber_limit=L/1600,mid=mid,
                constant=summary(wl),parts=split_rows,
                piecewise=summary(sum(i["wl"] for i in split_rows)),
                cracked=summary(sum(i["fully_cracked"] for i in split_rows)))

def run():
    data=dict(对象="每端 2Φ8 HRB400 同面向跨中折返，取消 N8，ξ=1.0，仅供课设方案审查",
              原布置校验码=json.loads((BASE/project.DATA).read_text(encoding="utf-8"))["计算校验码"],
              参数=info,几何=ref["几何"],材料=mat,组合=dict(Md=Mu0,Ms=Ms,Ml=Ml,C2=c2,V0=V0,VH=VH),
              构造=dict(N7=n7,主弯筋=bars,主筋轴线=Y,架立筋轴线=y9,箍筋站位=ties),
              名义间隙=clearances(),折弯锚固焊接=detail(),局部拉压杆条件复核=local_nodes(),
              竖段条件反算=trial_range(),正截面=sec,正截面与裂缝=flexure(),
              裂缝敏感性=sensitivity(),非题设对照=alternatives(),抗剪=shear(),斜截面抗弯下界=moment_bound(),
              斜截面抗弯投影复核=[moment_bound("near"),moment_bound("far")],
              斜截面抗弯平衡示例=moment_examples(),吊装=hoist(),
              挠度=[deflection(bi),deflection(bf)],
              结论="课程模型下纵向受力数值通过。N7 上端传力及异径焊接未证实。若用附录 B，现有腹板表面纵筋不足。题设有冲突，不作为施工依据。")
    rows=data["正截面与裂缝"]
    assert all(r["margin"]>0 and r["crack"]["w"]<=.2 and r["rib"]<=.2 for r in rows)
    assert all(r["outside"]>=0 and r["offset"]>=0 for r in rows[:-1])
    assert max(rows,key=lambda r:r["crack"]["w"])["name"]=="N3"
    assert isclose(data["挠度"][0]["constant"]["wq"],ref["挠度"]["wq"])
    assert all(x["cracked"]["wq"]<x["limit"] for x in data["挠度"])
    assert data["斜截面抗弯下界"]["minimum"]>0
    assert min(v["minimum"] for v in data["斜截面抗弯投影复核"])>0
    assert data["折弯锚固焊接"]["projection_outer"]<200<leg
    calc=data["抗剪"]
    assert calc["upper"]>V(0) and calc["sv_limit"]>=normal and calc["pct"]>=.14
    assert min(calc["margin_dense"],calc["margin_normal"])>0 and min(r["margin"] for r in calc["rows"])>0
    lift=data["吊装"]
    assert lift["max_sc0"]<lift["sc_lim"] and lift["max_ss0"]<lift["ss_lim"]
    assert lift["top13"]<lift["ss_lim"] and lift["bottom"]<lift["sc_lim"]
    assert lift["tau"]<min(lift["tauv"],ftk) and lift["zero"]<R
    return data

def save_data(data):
    (HERE/"验算数据.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")

if __name__=="__main__":
    data=run()
    save_data(data)
    print(data["结论"])
    print(f'最大裂缝 {max(r["crack"]["w"] for r in data["正截面与裂缝"]):.6f} mm')
    print(f'斜截面抗弯条件下界最小余量 {data["斜截面抗弯下界"]["minimum"]:.4f} kN·m')
    print(f'投影另核最小余量 {min(r["minimum"] for r in data["斜截面抗弯投影复核"]):.4f} kN·m')

