"""独立数值交叉校验。Python 3.10+ 标准库。先运行验算.py，再运行本文件。
仅读取验算数据.json，按线段、圆弧与斜截面的实际相交结果复查解析下界。
离散抽查仅用于检查程序，不替代报告中的连续区间判别、构造及实体试验。
"""
import json
from pathlib import Path
from math import cos, sin, radians, pi, sqrt, hypot, degrees, acos
from random import Random
from bisect import bisect_left
d=json.loads(Path(__file__).with_name('验算数据.json').read_text(encoding='utf-8'))
a=d["构造"]
bars=a["主弯筋"]
n7=a["N7"]
ys=a["主筋轴线"]
st=a["箍筋站位"]
h=d["几何"]["h"]
H=d["几何"]["H"]
A=d["材料"]
F=A["fs"]*pi*28**2/2000
W=A["fv"]*pi*8**2/2000
xmax=6*F*1000/A["fcd"]/d["几何"]["bf"]
primary=d["斜截面抗弯下界"]
near,far=d["斜截面抗弯投影复核"]
peak=d["组合"]["Md"]

def close(a,b,eps=1e-6):
    assert abs(a-b)<eps,(a,b)

def point(p,q,t):
    return p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])

def intersect(bar,s,t,x):
    # 用有符号距离筛选线段/弧段，圆弧以二分法反解角度，不采用报告的力臂表达式。
    def delta(p):
        return (p[0]-t)*(h-x)+(t-s)*(p[1]-x)
    for j,p in enumerate(bar["shape"]):
        f,g=delta(p["start"]),delta(p["end"])
        if g<-1e-6 or f>1e-6:
            continue
        if p["kind"]=="line":
            u,y=point(p["start"],p["end"],-f/(g-f))
            alpha=radians(bar["angle"]) if j==2 else 0.
        else:
            a,b=radians(p["begin"]),radians(p["finish"])
            m,n=p["center"]
            for _ in range(40):
                r=(a+b)*.5
                u,y=m+p["radius"]*cos(r),n+p["radius"]*sin(r)
                if delta((u,y))<0:
                    a=r
                else:
                    b=r
            alpha=r+pi/2 if j==1 else r-pi/2
        return (u,y,alpha,j)
    raise ValueError((bar["name"],s,t,x))

def check_bound(proof,s,t,x,hits):
    ix=bisect_left([k["right"] for k in proof["intervals"]],t)
    row=proof["intervals"][ix]
    assert row['left']-1e-7<=t<=row['right']+1e-7
    result=F*(ys[0]+ys[1]-x)
    for k in range(3,row["k"]+1):
        bar=bars[k-3]
        if k not in hits:
            hits[k]=intersect(bar,s,t,x)
        u,y,theta,j=hits[k]
        assert j>=2 and u<=t+1e-6 and y>x
        if proof["mode"]!="path":
            chord=(u-bar["tip"])*cos(theta)+(y-bar["shape"][0]["start"][1])*sin(theta)
            assert chord>=33*28-1e-6,(k,chord)
        result+=F*((t-u)*sin(theta)+(y-x/2)*cos(theta))
    for j in row["stations"]:
        assert s<j<t and a["架立筋轴线"]<h-(h-x)*(j-s)/(t-s)<ys[0]
        result+=W*(t-j)
    margin=result/1000-peak*(1-((H-t)/H)**2)
    assert margin>=row["margin"]-1e-6, (s,t,x,margin,row)
    return margin

def test_cases():
    for example,bar in zip(d["斜截面抗弯平衡示例"],bars):
        t,s,x=example["t"],example["s"],example["x"]
        u,y,theta,j=intersect(bar,s,t,x)
        assert j==3
        close(u,example["u"])
        close(y,example["y"])
        vertical=F*sin(theta)
        moment=F*((t-u)*sin(theta)+(y-x/2)*cos(theta))
        for k in range(1,bar["k"]):
            if k>2:
                assert intersect(bars[k-3],s,t,x)[3]==4
            moment+=F*(ys[k-1]-x/2)
        pos=[i for i in st if s<i<t and a["架立筋轴线"]<h-(h-x)*(i-s)/(t-s)<ys[0]]
        assert pos==example["positions"]
        close(vertical+len(pos)*W,489.25-(489.25-131.81)*t/H)
        close((moment+W*sum(t-i for i in pos))*.001,example["rhs"])
        close(F*(bar["k"]-1+cos(theta)),x*d["几何"]["bf"]*A["fcd"]/1000)

def trial_cuts():
    # 包含所有分段边界、圆弧转折及其单侧邻点，并用固定种子抽取一般截面。
    for proof in (primary,near,far):
        for row in proof["intervals"]:
            for t0 in row["points"]:
                for offset in (-.0001,0.,.0001):
                    t=min(H,max(0.,t0+offset))
                    for s in (0.,min(h/2,t),min(h/2+.001,t),t*.8,t):
                        for x in (0.,xmax):
                            yield s,t,x
    rng=Random(20261217)
    for _ in range(100000):
        t=H*rng.random()
        s=(min(h/2,t) if rng.random()<.4 else t)*rng.random()
        yield s,t,xmax*rng.random()

def test_geometry():
    for bar in [n7]+bars:
        segments=bar["shape"]
        for seg,after in zip(segments,segments[1:]):
            close(seg["end"][0],after["start"][0])
            close(seg["end"][1],after["start"][1])
        close(sum(p["length"] for p in segments)*(1 if bar==n7 else 2),bar["length"])
    # 仅对上端两弧、竖段及折返段扫描，单独验证投影最大值与方向。
    start=n7["shape"][4]["start"]
    proj=[]
    for p in n7["shape"][:4]:
        for j in range(1001):
            if p["kind"]=="arc":
                a=radians(p["begin"]+(p["finish"]-p["begin"])*j/1000)
                pt=(p["center"][0]+p["radius"]*cos(a),p["center"][1]+p["radius"]*sin(a))
            else:
                pt=point(p["start"],p["end"],j/1000)
            proj.append((sum(start)-sum(pt))/sqrt(2))
    close(max(proj),d["折弯锚固焊接"]["projection"])
    n3=bars[0]["shape"][0]["start"]
    end=n7["shape"][0]["start"]
    close(hypot(end[0]-n3[0],end[1]-n3[1])-20.4,d["名义间隙"]["N7_N3_tip"])

def test_local_nodes():
    local=d["局部拉压杆条件复核"]
    cx,cy=local["merge"]
    force=A["fs"]*pi*n7["diameter"]**2/4000
    close(force,local["F"])
    resultant=[0.,0.]
    for i,((u,y),r) in enumerate(zip(local["nodes"],local["checks"])):
        l=hypot(cx-u,cy-y)
        nx,ny=(cx-u)/l,(cy-y)/l
        dx,dy=nx*r["F"],ny*r["F"]
        close(dx,force if i else force/sqrt(2))
        close(dy,force if i else force*(1/sqrt(2)-1))
        angle=acos(abs(ny))
        close(degrees(angle),r["angle"])
        resultant[0]+=dx
        resultant[1]+=dy
        eps=force*1000/(pi*16*A["Es"])
        t=eps+(eps+.002)*(cos(angle)/sin(angle))**2
        close(t,r["eps1"])
        close(r["Acs"]*min(.85*1.3,1.3/(.8+170*t))*A["fcd"]/1000,r["F"])
        close(r["An"]*.65*1.3*A["fcd"]/1000,r["F"])
    close(hypot(*resultant),d["折弯锚固焊接"]["force135"])
    close(local["pct"],100*len(local["levels"])*pi*18/(200*1500))
    for bar_d,k in [(6,"web_long"),(8,"web_vert")]:
        for row in local[k]:
            close(row["pct"]*row["pitch"]*200/100,pi*bar_d**2/2)
    for pt in d["抗剪"]["hits"]:
        ctrl=d["抗剪"]["rows"][0]
        close(pt["y"],h-(pt["u"]-ctrl["s"])*(h-pt["x"])/(ctrl["t"]-ctrl["s"]))
        close(pt["y"]-pt["u"],n7["y0"])
        close(pt["to_top_tangent"]+pt["to_bottom_tangent"],n7["shape"][4]["length"])

if __name__=="__main__":
    test_geometry()
    test_cases()
    test_local_nodes()
    for i,(s,t,x) in enumerate(trial_cuts(),1):
        hits={}
        check_bound(primary,s,t,x,hits)
        check_bound(near if s<=h/2 else far,s,t,x,hits)
    print(f"核对通过。{i} 组直斜截面，4 组竖向及水平平衡，N7 投影、端头净距、转向力、表面配筋及抗剪截面交点。")

