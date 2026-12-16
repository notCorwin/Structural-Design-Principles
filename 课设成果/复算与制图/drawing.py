"""复画主梁配筋图、米格底图及计算书插图。依赖 reportlab、ezdxf。
A3 布局以纸面毫米绘制，模型空间用原尺寸。PDF 使用本机可嵌入的中文 TTF。
"""
from __future__ import annotations
import os
import math
from math import cos, radians, hypot, sin, tan, pi, sqrt
from pathlib import Path
from types import SimpleNamespace
from project import ROOT, MOMENT, PLAN, CAD, MOMENT_SIZE, PLAN_SIZE, read_data, envelope_factor, layer_count

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from ezdxf import units as EU

# 两张图、CAD 模型及插图均读取本次计算书的同一份结果。
data = read_data()
info = SimpleNamespace(**data['项目'])
geo = SimpleNamespace(**data['几何'])
bar = SimpleNamespace(**data['构造'])
coef = SimpleNamespace(**data['计算系数'])
scheme = SimpleNamespace(**data['布置选择'])
load = SimpleNamespace(**data['题设与组合'])
shear = SimpleNamespace(**data['抗剪设计'])
hoist = SimpleNamespace(**data['起吊主拉'])
L0, L, H, a, h, b, bi = geo.L0, geo.L, geo.H, geo.a, geo.h, geo.b, geo.bi
d, z, rise, top, d9, zaux = bar.d, bar.z, bar.rise, bar.top, bar.d9, bar.zaux
stR, hook_tail, endxc, endyc = bar.stR, bar.hook_tail, bar.endxc, bar.endyc
endtop, r1, r2 = bar.endtop, bar.r1, bar.r2
bottom, half_tie = h - bar.a1, bar.stW / 2
left_bar, right_bar = bar.first - a, L + a - bar.first
V0, Vc, Md = load.V0, load.Vc, load.Md
Vprime, Vcs0, Vlim, usplit, ucon = shear.Vprime, shear.Vcs0, shear.Vlim, shear.usplit, shear.ucon
sec = {int(k): r for k, r in data['正截面'].items()}
mid, end = sec[max(sec)], sec[min(sec)]
bends = [SimpleNamespace(**r) for r in data['弯筋']]
primary = [i for i in bends if i.layer]
extras = [i for i in bends if not i.layer]
checks, bent, stirrups = data['斜截面'], data['弯点检查'], data['箍筋站位']
waist_y, extra_y, extra_end = (data['腹板侧筋'][key] for key in ('N11', 'N14', '端段终点'))
deform, steel, qty = data['挠度'], data['钢筋'], data['数量']
mass, total, vol = qty['分级质量kg'], qty['总kg'], qty['混凝土m3']
HR, HP = info.main, info.tie
drawing_title = info.title.removesuffix('设计') + '配筋图'
def layers(u,physical=False):return layer_count(u,primary,physical)
def shape(u):return envelope_factor(u,L)
def moment(u):return Md*shape(u)
def main_spec(u):return f'{scheme.columns*layers(u,True)}Φ{d:g}'
def spec(no):
    row=steel[no-1]
    symbol='Φ' if row['mat']==HR else 'φ'
    return f"{row['num']}{symbol}{row['d']}"
def span_points():
    return (L*j/280 for j in range(281))
def locations(values):return '、'.join(f'{v:g}' for v in values)
sections=[(0,'1-1','支座',f'{main_spec(0)} + 2Φ{bar.d7:g} 弯弧'),
          (H/2,'2-2','四分点',f'{main_spec(H/2)} + 2Φ{d:g} 斜段'),
          (H,'3-3','跨中',main_spec(H))]

OUT=ROOT.parent
FIG=ROOT/'插图'
FIG.mkdir(exist_ok=True)
def fontpath(env,files):
    for q in [os.environ.get(env,''),*(str(Path.home()/'Library'/'Fonts'/f) for f in files),
              '/System/Library/Fonts/Supplemental/Arial Unicode.ttf','C:/Windows/Fonts/msyh.ttc',
              '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc']:
        if q and Path(q).is_file():return q
    raise RuntimeError('请用 BEAM_FONT、BEAM_BOLD 指定可用中文 TrueType 文件。')
pdfmetrics.registerFont(TTFont('m',fontpath('BEAM_FONT',['HarmonyOS_SansSC_Regular.ttf','MiSans_0.ttf'])))
pdfmetrics.registerFont(TTFont('b',fontpath('BEAM_BOLD',['MiSans Medium.ttf','HarmonyOS_SansSC_Regular.ttf'])))
K='#141F29'; DK='#0B1722'; BL='#104D73'; CY='#086972'; RED='#9F402D'
MUT='#526877'; ST='#637786'; LT='#9EAFB7'; FILL='#EBF1F3'; WHITE='#FFFFFF'
LAYER={'border':('S-FRAME',7),'rebar':('S-BAR',7),'slant':('S-DIAG',5),'axis':('S-AXIS',3),
       'text':('S-TEXT',7),'dim':('S-DIMS',7),'mesh':('S-MESH',8),'line':('S-EDGE',7),
       'stirrup':('S-TIES',4),'section':('S-SECT',7),'barref':('S-REF',5),'table':('S-TABLE',7)}
WIDTHS=[0,5,9,13,15,18,20,25,30,35,40,50,53,60,70,80,90,100,106,120,140,158,200,211]
def attr(layer,wt):
    return dict(layer=LAYER[layer][0],lineweight=min(WIDTHS,key=lambda v:abs(wt*100-v)))
def paperdoc():
    doc=ezdxf.new('R2013',setup=True,units=EU.MM)
    doc.header['$MEASUREMENT']=1
    doc.header['$LWDISPLAY']=1
    doc.header['$PDMODE']=0
    doc.styles.new('CHINESE',dxfattribs={'font':'simhei.ttf'})
    for key,(name,col) in LAYER.items():
        doc.layers.add(name,color=col,lineweight=25)
    doc.layouts.rename('Layout1','S-01 A3')
    ly=doc.layouts.get('S-01 A3')
    ly.page_setup(size=PLAN_SIZE,margins=(0,0,0,0),units='mm',scale=(1,1),name='ISO_A3')
    return doc,ly

# 绘图输入坐标原点位于纸张左上，各线宽单位为纸面 mm。
class Sheet:
    def __init__(self,file,w,h,title,layout=None,*,actual_size=False):
        self.w,self.h,self.file,self.lo=w,h,file,layout
        self.pdf=canvas.Canvas(str(file),pagesize=(w*mm,h*mm),pageCompression=1,invariant=1,
                               pdfVersion=(1,6) if actual_size else None)
        if actual_size:self.pdf.setViewerPreference('PrintScaling','None')
        self.pdf.setTitle(title); self.pdf.setAuthor(f'{info.name} · {info.student}')
        self.pdf.scale(mm,mm);self.pdf.setLineCap(1);self.pdf.setLineJoin(1)
        self.labels=[]
    def xy(self,p):return (p[0],self.h-p[1])
    def line(self,x1,y1,x2,y2,wt=.2,col=K,dash=(),ly='line'):
        if hypot(x2-x1,y2-y1)<.001:return
        p=self.pdf
        p.setStrokeColor(HexColor(col));p.setLineWidth(wt);p.setDash(dash)
        p.line(x1,self.h-y1,x2,self.h-y2)
        if self.lo is not None:
            if dash:
                length=hypot(x2-x1,y2-y1)
                def point(j): return self.xy((x1+(x2-x1)*j/length,y1+(y2-y1)*j/length))
                q=i=0
                while q<length:
                    e=min(length,q+dash[i%len(dash)])
                    if not i%2:self.lo.add_line(point(q),point(e),dxfattribs=attr(ly,wt))
                    q=e;i+=1
            else:self.lo.add_line(self.xy((x1,y1)),self.xy((x2,y2)),dxfattribs=attr(ly,wt))
    def poly(self,pts,wt=.2,col=K,ly='line',close=False,fill=None):
        if len(pts)<2:return
        p=self.pdf; path=p.beginPath();path.moveTo(*self.xy(pts[0]))
        for pt in pts[1:]:path.lineTo(*self.xy(pt))
        if close:path.close()
        p.setLineWidth(max(.01,wt));p.setStrokeColor(HexColor(col));p.setDash([])
        if fill:p.setFillColor(HexColor(fill))
        p.drawPath(path,stroke=int(wt>0),fill=int(bool(fill)))
        if self.lo is not None:
            if wt:self.lo.add_lwpolyline([self.xy(v) for v in pts],close=close,dxfattribs=attr(ly,wt))
            if fill and fill not in (FILL,WHITE):
                ha=self.lo.add_hatch(color=256,dxfattribs=attr(ly,.13))
                ha.paths.add_polyline_path([self.xy(v) for v in pts],is_closed=True)
    def rect(self,x,y,w,h,wt=.2,col=K,fill=None,ly='line'):
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],wt,col,ly,True,fill)
    def circle(self,x,y,r,wt=.2,col=K,fill=None,ly='line'):
        p=self.pdf;p.setLineWidth(max(.01,wt));p.setDash([]);p.setStrokeColor(HexColor(col))
        if fill:p.setFillColor(HexColor(fill))
        p.circle(x,self.h-y,r,stroke=int(wt>0),fill=int(bool(fill)))
        if self.lo is not None:
            if fill==WHITE:self.lo.add_wipeout([self.xy((x+r*cos(j*pi/8),y+r*sin(j*pi/8))) for j in range(16)],dxfattribs=attr(ly,.13))
            if wt:self.lo.add_circle(self.xy((x,y)),r,dxfattribs=attr(ly,wt))
            if fill and fill not in (WHITE,FILL):
                ha=self.lo.add_hatch(color=256,dxfattribs=attr(ly,.13))
                ha.paths.add_edge_path().add_arc(self.xy((x,y)),r,0,360)
    def text(self,x,y,t,sz=2.8,align='c',col=K,bold=False,angle=0,bg=False,limit=None,ly='text'):
        t=str(t);f='b' if bold else 'm'
        for ch in t:
            if ord(ch) not in pdfmetrics.getFont(f).face.charWidths and not ch.isspace():
                raise ValueError('缺字 '+ch+' '+t)
        w=pdfmetrics.stringWidth(t,f,sz)
        if limit and w>limit:sz*=limit/w;w=limit
        shift={'l':0,'c':-.5,'r':-1}[align]*w
        p=self.pdf; p.saveState();p.translate(*self.xy((x,y)));p.rotate(angle)
        if bg:
            p.setFillColor(HexColor(WHITE if bg is True else bg))
            p.rect(shift-.45,-.58*sz,w+.9,1.13*sz,stroke=0,fill=1)
        p.setFillColor(HexColor(col));p.setFont(f,sz)
        p.drawString(shift,-.355*sz,t);p.restoreState()
        self.labels.append((x,y,t,sz,shift,w,angle))
        if self.lo is not None:
            if bg:
                v=radians(angle)
                mask=[(x+s*cos(v)-d0*sin(v),self.h-y+s*sin(v)+d0*cos(v)) for s,d0 in
                      ((shift-.35,-sz*.56),(shift+w+.35,-sz*.56),(shift+w+.35,sz*.56),(shift-.35,sz*.56))]
                self.lo.add_wipeout(mask,dxfattribs=attr(ly,.09))
            v=self.lo.add_text(t,height=sz*.76,rotation=angle,dxfattribs={**attr(ly,.18),'style':'CHINESE','width':.90})
            v.set_placement(self.xy((x,y)),align={'l':TA.MIDDLE_LEFT,'c':TA.MIDDLE_CENTER,'r':TA.MIDDLE_RIGHT}[align])
        return w
    def finish(self):
        self.pdf.showPage();self.pdf.save()
        for x,y,s,sz,l,w,a0 in self.labels:
            if not (0<=x<=self.w and 0<=y<=self.h): raise ValueError((s,x,y))
        print(self.file.name,len(self.labels),'labels')
    def arrow(self,x,y,angle=0,size=1.8,col=MUT):
        ca=cos(radians(angle));sa=sin(radians(angle))
        self.poly([(x,y),(x-size*(ca-.16*sa),y-size*(sa+.16*ca)),
                   (x-size*(ca+.16*sa),y-size*(sa-.16*ca))],.06,col,'dim',True,col)
    def dx(self,x1,x2,y,ref,txt,sz=2.65,ext=True,inside=True):
        if ext:
            for pos in [x1,x2]:
                sign=1 if y>ref else -1
                self.line(pos,ref+sign*.7,pos,y+sign*1.1,.13,MUT,ly='dim')
        self.line(x1,y,x2,y,.16,MUT,ly='dim')
        size=min(2.25,(x2-x1)*.2)
        for x,ang in [(x1,180),(x2,0)]:self.arrow(x,y,ang,size)
        if txt:self.text((x1+x2)/2,y-(sz*.67+.16) if inside else y,txt,sz,col=K,bg=not inside,ly='dim')
    def dy(self,y1,y2,x,ref,txt,sz=2.6,side=-1):
        sign=1 if x>ref else -1
        for y in [y1,y2]:self.line(ref+sign*.65,y,x+sign*1.1,y,.13,MUT,ly='dim')
        self.line(x,y1,x,y2,.16,MUT,ly='dim')
        for y,ang in [(y1,-90),(y2,90)]: self.arrow(x,y,ang,min(2.2,.2*(y2-y1)))
        self.text(x+side*(sz*.72+.15),(y1+y2)/2,txt,sz,col=K,angle=90,ly='dim')
    def lead(self,pt,elbow,x,txt,sz=2.5,align='l',col=K):
        ex,ey=elbow;px,py=pt
        self.poly([pt,elbow,(x,ey)],.16,col,'dim')
        self.arrow(px,py,math.degrees(math.atan2(py-ey,px-ex)),1.5,col)
        self.text(x,ey-sz*.67,txt,sz,align,col=col)
    def heading(self,x,y,num,t,sc=''):
        self.text(x,y,num,3.05,'l',BL,True)
        width=self.text(x+7.5,y,t,3.28,'l',DK,True)
        if sc:self.text(x+7.5+width+3,y,sc,2.52,'l',MUT)
    def pin(self,x,y,s=1.):
        self.poly([(x,y),(x-2.4*s,y+3.2*s),(x+2.4*s,y+3.2*s)],.22,K,'dim',True,WHITE)
        self.line(x-3*s,y+3.6*s,x+3*s,y+3.6*s,.18,K,ly='dim')
        for j in [-2,-.7,.6,1.9]:self.line(x+j*s,y+3.6*s,x+(j-.9)*s,y+4.45*s,.13,K,ly='dim')
    def cl(self,x,y1,y2,wt=.15):
        self.line(x,y1,x,y2,wt,MUT,(4,1,.7,1),'axis')
    def zigzag(self,x,y1,y2):
        ym=(y1+y2)/2
        self.poly([(x,y1),(x,ym-2.6),(x+1.25,ym-1),(x-1.25,ym+1),(x,ym+2.6),(x,y2)],.22,K,'dim')

def seq(cx,cy,r,a0,a1,m=24):
    return [(cx+r*cos(radians(a0+(a1-a0)*j/m)),cy+r*sin(radians(a0+(a1-a0)*j/m))) for j in range(m+1)]
def profile(i,whole=False):
    # 全部中心线。y 轴向下。折点按规范 D>=20d 处理成精确圆弧。
    left=[(i.start,i.ytop)]+seq(i.up-i.cut,i.ytop+i.R,i.R,-90,-45)
    left+=seq(i.tang,i.y-i.R,i.R,135,90)
    if i.layer:
        return left+([(L-x,y) for x,y in reversed(left)] if whole else [(H,i.y)])
    return left+[(i.stop,i.y)]
def straightmain(R,whole=False):
    left=[(endxc-R,endtop)]+seq(endxc,endyc,R,180,90,32)
    return left+([(L-x,y) for x,y in reversed(left)] if whole else [(H,endyc+R)])
def Tshape():
    w=bi/2; e=geo.edge; t=geo.root
    return [(-w,0),(w,0),(w,e),(b/2,t),(b/2,h),(-b/2,h),(-b/2,t),(-w,e)]
def hoop():
    # 双肢 U 箍展开投影。上端两只 135° 钩包住 N9，成形后两尾沿梁长错开。
    k=stR/sqrt(2);v=hook_tail/sqrt(2)
    return ([(-z+k+v,top-k+v)]+seq(-z,top,stR,315,180)+
             seq(-z,bottom,stR,180,90)+seq(z,bottom,stR,90,0)+
             seq(z,top,stR,0,-135)+[(z-k-v,top-k+v)])
def getsection(u):
    pts=[]
    for i in range(layers(u,True)):
        for side in [-1,1]: pts.append((side*z,h-rise[i],d,i+1))
    for side in [-1,1]:
        pts.append((side*z,top,d9,9))
        for Y in waist_y:pts.append((side*bar.side_z,Y,bar.dw,11))
        if min(u,L-u)<=extra_end:
            for Y in extra_y:pts.append((side*bar.side_z,Y,bar.dw,14))
        for zz in bar.wing_z:pts.append((side*zz,bar.wing_long,bar.d13,13))
        for i in bends:
            x1,x2=i.up+i.cut/sqrt(2),i.low-i.cut/sqrt(2)
            zx=z if i.layer else (bar.z7 if i.no==7 else zaux)
            if x1<u<x2:
                pts.append((side*zx,i.ytop+u-i.up,i.diameter,i.no))
            elif i.start<=u<=i.up-i.cut:
                pts.append((side*zx,i.ytop,i.diameter,i.no))
            elif not i.layer and i.tang<=u<=i.stop:
                pts.append((side*zx,i.y,i.diameter,i.no))
            elif i.up-i.cut<u<=x1:
                pts.append((side*zx,i.ytop+i.R-sqrt(i.R**2-(u-i.up+i.cut)**2),i.diameter,i.no))
    return pts
def half(S,x,y,scale,web=False,grid=False):
    def xy(pt):return (x+pt[0]/scale,y+pt[1]/scale)
    xm=x+H/scale;xe=x-a/scale
    S.poly([(xm,y),(xe,y),(xe,y+h/scale),(xm,y+h/scale)],.3,K,'line')
    S.cl(x,y-2,y+h/scale+4)
    S.cl(xm,y-2,y+h/scale+4)
    S.line(xe,y+h/scale/2,xm,y+h/scale/2,.13,ST,(5,1,.6,1),'axis')
    if web:
        for v in stirrups:
            if v<=H:S.line(x+v/scale,y+(top-stR)/scale,x+v/scale,y+(bottom+stR)/scale,.135,ST,ly='stirrup')
        for Y in waist_y:
            m=y+Y/scale
            S.line(xe+bar.first/scale,m,xm,m,.1,LT,ly='mesh')
        for Y in extra_y:
            m=y+Y/scale
            S.line(xe+bar.first/scale,m,x+extra_end/scale,m,.23,CY,ly='mesh')
        S.line(xe+bar.first/scale,y+bar.wing_long/scale,xm,y+bar.wing_long/scale,.14,K,ly='mesh')
        for station in bar.wing_stations:
            if station-a>H:break
            S.circle(x+(station-a)/scale,y+bar.wing_top/scale,.108,.08,ST,ST,'mesh')
    S.line(xe+bar.first/scale,y+top/scale,xm,y+top/scale,.47 if grid else .35,DK,ly='rebar')
    for R in [r1,r2]:S.poly([xy(p) for p in straightmain(R)],.64 if grid else .44,DK,'rebar')
    for i in bends:
        wt=(.67 if grid else .45) if i.layer else (.5 if grid else .32)
        col=DK if i.layer else CY
        S.poly([xy(p) for p in profile(i)],wt,col,'rebar' if i.layer else 'slant')
        if not web:
            ny=(i.ytop+i.y)/2 if grid else 700
            if grid:ny=520 if i.no in (3,4,5,6) else 550
            nx=i.up+ny-i.ytop
            S.text(x+nx/scale-1.2,y+ny/scale+1.3,'2'+i.id,3.25 if grid else 2.55,
                   angle=-45,bg=True,col=col,bold=True,ly='barref')
            # 焊接处用短线，表示双面焊缝位置。
            for X,Y,sign in [(i.up-i.cut,i.ytop,-1),(i.tang,i.y,1)]:
                for j in range(4):
                    xx=x+(X+sign*((j+.5)/4)*i.diameter*coef.weld_factor)/scale
                    S.line(xx,y+Y/scale-.42,xx,y+Y/scale+.42,.15,col,ly='rebar')
    S.pin(x,y+h/scale,1.1 if grid else .76)
    return xm
def table(S,x,y,widths,heights,rows,head=True,font=2.55,align=None,shade=True,boldlast=False):
    W=sum(widths);T=sum(heights);yc=y
    if head and shade:S.rect(x,y,W,heights[0],0,fill=FILL)
    S.rect(x,y,W,T,.24,ly='table')
    for j,(r,hh) in enumerate(zip(rows,heights)):
        xx=x
        for k,(txt,ww) in enumerate(zip(r,widths)):
            if j==0 and k:S.line(xx,y,xx,y+T,.14,MUT,ly='table')
            alg='c' if (j==0 and head) or not align else align[k]
            tc=xx+{'c':ww/2,'l':1.45,'r':ww-1.45}[alg]
            S.text(tc,yc+hh/2,txt,font,alg,DK if j or not head else BL,
                   bold=bool((head and j==0) or (boldlast and j==len(rows)-1)),limit=ww-(1.55 if alg=='c' else 2.1),ly='table')
            xx+=ww
        yc+=hh
        if j<len(rows)-1:S.line(x,yc,x+W,yc,.22 if j==0 else .13,MUT if j else K,ly='table')

def sectionview(S,x,y,u,scale=50,notes=True):
    def mmxy(p):return x+p[0]/scale,y+p[1]/scale
    S.poly([mmxy(v) for v in Tshape()],.30,K,'section',True)
    S.poly([mmxy(v) for v in hoop()],.19,BL,'stirrup')
    S.line(x-(bi/2-bar.first)/scale,y+bar.wing_top/scale,x+(bi/2-bar.first)/scale,y+bar.wing_top/scale,.15,ST,ly='mesh')
    for zz,yy,dia,num in getsection(u):
        fg=CY if num in (7,8,6) and yy<1100 else K
        r=max(dia*.5/scale,.12)
        S.circle(*mmxy((zz,yy)),r,.06,fg,fg,'rebar' if dia>=20 else 'mesh')
    if notes:
        S.dx(x-bi/2/scale,x+bi/2/scale,y-3.6,y,str(bi),2.38)
        S.dy(y,y+h/scale,x+9.5,x+b/2/scale,str(h),2.38,1)
        S.line(x-7,y+h/scale+2.3,x+7,y+h/scale+2.3,.13,MUT,ly='dim')
        for d0,ang in [(-1,0),(1,180)]:
            xx=x+d0*b/2/scale
            S.line(xx,y+h/scale+.4,xx,y+h/scale+3.35,.13,MUT,ly='dim')
            S.arrow(xx,y+h/scale+2.3,ang,1.6)
        S.text(x,y+h/scale+4.7,str(b),2.38)
        if u==0:
            S.lead((x-1.6,y+11),(x-8,y+8.5),x-18,'N10',2.4)
            S.lead((x-1.42,y+24),(x-9,y+19.6),x-18,'N14',2.35)
            S.lead((x-1.0,y+28.1),(x-7,y+26.2),x-18,'N1、2',2.35)
            S.lead((x+1.1,y+1.45),(x+13,y+6),x+20,'N9、N7',2.32,'r')
        if u==H/2:
            S.lead((x-1.2,y+12.84),(x-8,y+11),x-20,'2N6 斜段',2.36)
            S.lead((x-1.42,y+22),(x-10,y+25),x-20,'N11',2.4)
        if u==H:
            S.lead((x-17,y+.65),(x-17,y+8),x-4.5,'N12、13',2.32,'r')
            S.lead((x-1,y+27),(x-7,y+24),x-19.7,'N1~N6',2.4)
def hoop_bottom(depth):
    return ([(-half_tie,h-depth)]+seq(-z,bottom,stR,180,90)+
            seq(z,bottom,stR,90,0)+[(half_tie,h-depth)])
def lowerdetail(S,x,y,k):
    # 下缘局部，1:10。y 为底面。外径与箍筋线宽均按 1:10 实尺绘制。
    sc=10
    w=b/(2*sc)
    S.poly([(x-w,y-24),(x-w,y),(x+w,y),(x+w,y-24)],.3,K,'section')
    S.line(x-w,y-24,x+w,y-24,.13,LT,(2,1),'axis')
    S.poly([(x+xx/sc,y+(yy-h)/sc) for xx,yy in hoop_bottom(24*sc - bar.dt/2)],bar.dt/sc,BL,'stirrup')
    for sign in [-1,1]:
        S.circle(x+sign*bar.side_z/sc,y-(h-waist_y[-1])/sc,bar.dw/(2*sc)-.04,.08,K,K,'mesh')
        for j in range(k): S.circle(x+sign*z/sc,y-rise[j]/sc,bar.do/(2*sc)-.04,.08,DK,DK,'rebar')
    S.dx(x-z/sc,x+z/sc,y+3.5,y-bar.a1/sc,f'{2*z:g}',2.25)
    S.dy(y-bar.a1/sc,y,x+14,x+5.8,f'{bar.a1:g}',2.25,1)

def paper():
    doc,lo=paperdoc()
    S=Sheet(OUT/PLAN,*PLAN_SIZE,'S-01  '+drawing_title,lo)
    S.rect(20,8,393,281,.65,DK,ly='border')
    def ls(x1,y1,x2,y2,w=.27,col=K):S.line(x1,y1,x2,y2,w,col,ly='border')
    ls(249,8,249,269,.44)
    for yy in [55,119,182,229]:ls(20,yy,249,yy)
    for yy in [103,204]:ls(249,yy,413,yy)
    ls(101,182,101,269);ls(152,229,152,269)
    ls(20,269,413,269,.52)
    # 01 正立面
    S.heading(24,13,'01','主梁模板立面','1:100')
    S.text(244,13,f'标准跨径 {geo.standard} m    梁端至支座中心各 {a:g}    翼板外缘厚 {geo.edge}、根部厚 {geo.root}',2.65,'r',MUT)
    x=35.; y=26.6
    left=x+a/100; right=left+L/100; centre=(left+right)/2
    S.dx(x,x+L0/100,21.8,y,str(L0),2.8)
    S.rect(x,y,L0/100,h/100,.35,DK)
    S.line(x,y+geo.edge/100,x+L0/100,y+geo.edge/100,.2)
    S.line(x,y+geo.root/100,x+L0/100,y+geo.root/100,.13,ST,(2.7,1.2))
    S.dy(y,y+h/100,241,x+L0/100,str(h),2.55,1)
    for ux in (left,right):
        S.cl(ux,y-2.2,y+h/100+5)
        S.pin(ux,y+h/100,.8)
    S.dx(left,right,50.3,42.7,f'{L}   支座中心距',2.7)
    S.cl(centre,y-2.4,y+h/100+1.8)
    S.line(left,38.3,right,38.3,.14,ST,(4,.9,.6,.9),'axis')
    S.poly([(left+m/100,38.3-deform['adopt']*shape(m)/10) for m in span_points()],.25,BL,'barref')
    S.text(centre,31.65,f"预拱 {deform['adopt']:.1f}   二次抛物线（竖向示意放大 10 倍）",2.56,col=BL,bg=True)
    for num in (1,3):
        S.text(left+num*L/400,39.8,f"{num}/4 跨 {deform['quarter']:.1f}",2.32,col=BL)

    # 02 纵剖面
    S.heading(24,60,'02','主梁纵剖面配筋','1:50   左半跨，右半对称')
    S.text(244,60,f'N10 双肢 U 箍，每端首箍中心距端面 {bar.first:g}，跨中共用一箍',2.68,'r',MUT)
    x,y=39.,72.
    xm=half(S,x,y,50,True)
    for pos,t in [(x,'1'),(x+H/100,'2'),(xm,'3')]:
        S.line(pos,y-1,pos,y-5,.42,DK,ly='section')
        if pos!=x:S.line(pos,y+h/50+.4,pos,y+h/50+3.6,.42,DK,ly='section')
        S.text(pos,y-6.7,t,2.88,bold=True)
        S.text(pos+(3.95 if pos==x else 1.9),y+h/50+2.35,t,2.55,bold=True)
    S.text(79,67.1,f'2N9 Φ{d9:g}   架立',2.65,col=K)
    S.line(79,68.9,85,73.2,.18,K,ly='dim')
    S.text(184,67.1,f'N12 Φ{bar.d12:g} @{bar.wing_pitch}   N13 Φ{bar.d13:g} 纵向',2.65)
    S.line(180,68.9,185,72.7,.18,K,ly='dim')
    S.text(186,85,f'N11   每侧 {len(waist_y)}φ{bar.dw:g} 通长',2.9,bg=True,bold=True)
    S.text(90.5,84.7,'N14',2.63,bg=True,bold=True,col=CY)
    S.text(95.0,89,f'每侧加 {len(extra_y)}φ{bar.dw:g}',2.5,bg=True,bold=True,col=CY)
    S.line(80,78,87,84.6,.22,CY,ly='dim')
    S.dy(y,y+h/50,28,x-a/50,str(h))
    split=x+shear.uchange/50
    S.dx(x+left_bar/50,split,112.7,104,f'{shear.n1}×{shear.sv1:g} = {shear.n1*shear.sv1:g}',2.55)
    S.dx(split,xm,112.7,104,f'{shear.n2}×{shear.sv2:g} = {shear.n2*shear.sv2:g}',2.65)

    S.text(244,88,'跨中',2.5,angle=90,col=MUT)
    # 03 同一纵轴的弯起骨架
    S.heading(24,124,'03','弯起筋及焊接斜筋定位','1:50   详见 05、06')
    S.text(244,124,'斜段均为 45°    尺寸以切线交点计    支座中心为 u = 0',2.6,'r',MUT)
    y=132.
    half(S,x,y,50)
    S.text(197,139,f'2N9 Φ{d9:g}',2.65,bg=True)
    S.text(197,154.3,f'{main_spec(H)}   {scheme.columns} 列 {len(rise)} 层',2.7,bg=True)
    S.text(29.8,145,'支座',2.6,angle=90,col=MUT)
    S.dy(y,y+h/50,27.3,x-a/50,str(h),2.4)
    s=0
    for i in primary+[None]:
        endpos=i.low if i else H
        S.dx(x+s/50,x+endpos/50,170.8,162.6,str(round(endpos-s)),2.5)
        s=endpos
    S.dx(x,xm,178.3,170.8,f'{H:g}   半计算跨径',2.6)
    # 04 竖弯通长钢筋
    S.heading(24,187,'04','N1、N2 通长主筋','示意')
    S.poly([(29,195),(29,206)]+seq(32,206,3,180,90)+[(56,209),(57,208),(58,210),(59,209),(89,209)]
           +seq(89,206,3,90,0)+[(92,195)],.52,DK,'rebar')
    S.poly([(31,195),(31,205)]+seq(33,205,2,180,90)+[(56,207),(57,206),(58,208),(59,207),(88,207)]
           +seq(88,205,2,90,0)+[(90,195)],.4,BL,'rebar')
    S.text(60.5,195.2,f'直段 {bar.zerox:g}    两端同心上弯 90°',2.62)
    S.text(60.5,200.8,f'N1  R{r1:g}      N2  R{r2:g}',2.7,bold=True)
    S.text(60.5,215.1,f'竖直段各 {bar.endleg:g}    顶端接 N9',2.68)
    S.text(60.5,222.3,f'起弧切点在支座外 {-endxc:g}，R 为中心线半径',2.49,col=MUT)
    # 05 主弯筋
    S.heading(105,187,'05','N3~N6 弯起主筋','每号 2 根，左右对称')
    S.poly([(106,197),(114,197)]+seq(114,201,4,-90,-45)+seq(134,209.7,4,135,90)+[(153,213.7)],.5,K,'rebar')
    S.zigzag(153,211,216)
    S.dx(106,114,193.6,197,f'{bar.tail:g}',2.22)
    S.text(119,206.8,'45°',2.6,bg=True)
    S.text(136,199.4,f'R{primary[0].R:g}',2.7,bold=True)
    S.text(129,219.1,'下部直段长度取两圆弧切点间距',2.45)
    S.text(129,224.1,f'上直 {coef.top_leg:g}d，焊 N9，每面 {d*coef.weld_factor:g}',2.44,col=MUT)
    rows=[['编号','上折 u','下折 u','斜直段','底直段']]
    for i in primary:rows.append([i.id,f'{i.up:.1f}',f'{i.low:.0f}',f'{i.oblique:.1f}',f'{i.straight:.1f}'])
    table(S,156,192,[12,18,17,19,22],[6.3]*5,rows,font=2.52,align='crrrr')
    # 06 斜筋
    S.heading(24,234,'06','N7、N8 专设斜筋','每端各 2 根，45°')
    r06=2.5; c06=r06*tan(pi/8)
    S.poly([(24.5,240.6)]+seq(33-c06,240.6+r06,r06,-90,-45)+seq(41+c06,248.6-r06,r06,135,90)+[(53,248.6)],.45,CY,'slant')
    S.text(28,243,'上直',2.25,col=MUT)
    S.text(48,246.2,'下直',2.25,col=MUT)
    S.text(56,241.5,'上焊 N9，下焊 N2、N5 内侧',2.42,'l',limit=41)
    S.text(56,246.8,f'双面焊每面 {extras[0].diameter*coef.weld_factor:g}、{extras[1].diameter*coef.weld_factor:g}，按编号顺序',2.35,'l',limit=41)
    rows=[['编号','上折 u','下折 u','R','上直','下直','距轴','上/下距顶']]
    for i in extras:
        rows.append([i.id,f'{i.up:g}',f'{i.low:.1f}',f'{i.R:g}',f'{i.legs:g}',f'{i.straight:g}',
                     f'{bar.z7 if i.no==7 else zaux:g}',f'{i.ytop:.1f} / {i.y:.1f}'])
    table(S,23.7,251.3,[7.5,9.3,10.4,6.4,7,7,7,19.8],[5.2]*3,rows,font=2.33)
    # 07 双肢 U 箍
    S.heading(105,234,'07','N10 U 箍',f'φ{bar.dt:g}')
    S.poly([(112,245.3),(115.4,241.9)]+seq(117.3,243.8,2.7,225,360)+
           seq(117.3,259.3,2.7,0,90)+seq(111.7,259.3,2.7,90,180)+
           seq(111.7,243.8,2.7,180,315)+[(117,245.3)],.39,BL,'stirrup')
    S.dx(109,120,265.3,262,f'{bar.stW:g}',2.25)
    S.dy(241,262,105.5,109,f'{bar.stH:g}',2.3)
    for j,t in enumerate(['中心线尺寸',f'R{stR:g}，内径 {2*stR-bar.dt:g}','两端 135°',f'直尾各 {hook_tail:g}','钩尾纵向错开']):
        S.text(124,241+j*5.25,t,2.52,'l',K if j else BL)
    # 08 直筋
    S.heading(156,234,'08','纵向直筋与翼板横筋','中心线长度')
    spacing=waist_y[2]-waist_y[1]
    waist_note=locations(waist_y)
    if all(math.isclose(v-u,spacing) for u,v in zip(waist_y[1:-2],waist_y[2:-1])):
        waist_note=f"{locations(waist_y[:2])} 至 {waist_y[-2]:g} @{spacing:g}、{waist_y[-1]:g}"
    straight={
        9:f"顶距 {top:g}",
        11:f"顶距 {waist_note}",
        12:f"梁端 {bar.wing_first:g} 起，纵距 {bar.wing_pitch}",
        13:f"距肋轴 ±({bar.wing_z[0]:g}+{bar.long_pitch}i)，i=0~{len(bar.wing_z)-1}",
        14:f"顶距 {locations(extra_y)}"}
    for j,(no,detail) in enumerate(straight.items()):
        name=f'N{no}   {spec(no)}'
        desc=f"{steel[no-1]['length']:g}，{detail}"
        if no==14:desc=f'端部各侧 {len(extra_y)} 根，长 {desc}'

        yy=240+j*5.6
        S.text(156,yy,name,2.58,'l',bold=True)
        S.line(178,yy,188,yy,.38,DK,ly='rebar')
        S.text(190,yy,desc,2.51,'l',limit=56)
    # 09 横断面与放大
    S.heading(253,13,'09','主梁横断面配筋','1:50   下缘局部 1:10')
    S.text(409,13,'单位  mm',2.65,'r',MUT)
    for j,(ux,number,title,t2) in enumerate(sections):
        t1=f'{number}  {title}'
        xx=277+j*54
        sectionview(S,xx,25,ux)
        S.text(xx,64.9,t1,2.77,bold=True)
        lowerdetail(S,xx-1.1,93.1,layers(ux,True))
        S.text(xx,99.8,t2,2.52,col=BL,bold=True)
    # 10 明细表
    S.heading(253,108,'10','一片主梁钢筋明细表','直径 mm    单长、总长 m    质量 kg')
    rows=[['编号','部位','级别','直径','根数','单长','总长','质量']]
    for r in steel:
        rows.append([r['id'],r['name'],r['mat'],r['d'],r['num'],f"{r['length']/1000:.3f}",f"{r['lm']:.3f}",f"{r['kg']:.2f}"])
    table(S,253,112.5,[12,23,21,13,13,24,25,25],[5.9]+[5.08]*len(steel),rows,font=2.59,align='clccrrrr')
    S.text(253,193.5,f'{HR}  {mass[HR]:.2f} kg       {HP}  {mass[HP]:.2f} kg       钢筋合计  {total:.2f} kg',2.82,'l',bold=True)
    S.text(253,199.4,f'{info.concrete} 混凝土  {vol:.5f} m³    净量按未舍入中心线长计，未含损耗、接头增量及横隔梁。',2.56,'l',MUT)
    # 11 设计说明
    S.heading(253,209,'11','设计说明')
    notes=[f'本图为第 {info.group} 组课设图。预制内梁，{info.env}类环境，{info.life} 年，安全等级{info.grade}。',
           f'Φ 为 {HR}，φ 为 {HP}。焊接骨架。主筋两列中心距 {2*z:g}，层距 {bar.do:g}。',
           f"最外层保护层不小于 {load.cover_min:g}。N11、N14 置箍外，N1 中心距底 {bar.a1:g}，箍底净保护层 {data['保护层与净距']['bottom']:.1f}。",
           f'N12、N13 距顶 {bar.wing_top:g}、{bar.wing_long:g}，均为构造筋。侧筋距肋轴 {bar.side_z:g}，距梁端 {bar.first:g} 起。',

           f'弯折处双面侧焊，每面 {coef.weld_factor:g}d（d 为斜筋直径）。纵筋间短焊缝 {coef.weld_short_factor:g}d，单面加倍。异径侧焊工艺另核。',
           '纵向接长优先闪光对焊，避开高应力区。同段 35d 且不小于 500，受拉接头 ≤50%。',
           f'N1、N2 伸过支座上弯。N3 上端距支座中心 {primary[0].start:.2f}（向跨中），N7 上直 {extras[0].legs:g}。弯点见 05、06，两端对称。禁止浮筋。',
           f'吊装按距两端 {hoist.lift:g} 的对称吊点验算整体受力，达到设计强度后起吊。吊具及局部受力另核。支点预拱为零。',
           f'题设 {info.concrete}、翼缘端厚 {geo.edge} 等与规范有差异，详计算书第 8.2 节。本图仅供课程设计。']
    for j,t in enumerate(notes):
        S.text(253,215+5.87*j,str(j+1),2.58,'l',BL,True)
        S.text(258.4,215+5.87*j,t,2.61,'l',RED if j==8 else K,bold=(j==8),limit=150)
    # 图签
    for xx in [83,240,285,355,380]:ls(xx,269,xx,289,.3)
    S.text(51.5,275.2,info.school,4.15,bold=True)
    S.text(51.5,283.1,info.department,2.74)
    S.text(161.5,275.9,drawing_title,4.85,bold=True)
    S.text(161.5,284.1,f'{info.course}    {info.major}    第 {info.group} 组',2.8,col=BL)
    ls(240,279,413,279,.22)
    for xx,tt,dd in [(262.5,f'设计   {info.name}',f'指导   {info.teacher}'),(320,f'学号  {info.student}',f'班级  {info.className}'),
                     (367.5,'比例','图示'),(396.5,'图号  S-01',info.date)]:
        S.text(xx,274.1,tt,2.83,bold=True);S.text(xx,284.1,dd,2.76)
    S.finish()
    model(doc)
    doc.saveas(OUT/CAD)

def model(doc):
    """1:1 模型。每根展开大样都是带圆弧凸度的多段线，写入钢筋编号和净长。"""
    M=doc.modelspace()
    doc.appids.add('TBEAM')
    doc.dimstyles.get('EZDXF').dxf.dimtxsty='CHINESE'
    def label(x,y,txt,sz=94,align=TA.MIDDLE_LEFT,ly='text'):
        M.add_text(txt,height=sz,dxfattribs={'layer':LAYER[ly][0],'style':'CHINESE'}).set_placement((x,y),align=align)
    def dim(x1,y1,x2,y2,at,angle=0,k=1.):
        ov=dict(dimtxt=86*k,dimasz=84*k,dimexe=42*k,dimexo=28*k,dimgap=33*k,dimdec=1,dimzin=8,dimscale=1)
        M.add_linear_dim(base=at,p1=(x1,y1),p2=(x2,y2),angle=angle,override=ov,
                         dxfattribs={'layer':LAYER['dim'][0]}).render()
    def line(x1,y1,x2,y2,ly='line',w=.25):
        M.add_line((x1,y1),(x2,y2),dxfattribs=attr(ly,w))
    def pl(pts,org=(0,0),ly='line',weight=.3,close=False,num=0,bend=False):
        X,Y=org
        pts3=[(X+p[0],Y-p[1],(-1 if bend else 1)*(p[2] if len(p)>2 else 0)) for p in pts]
        ent=M.add_lwpolyline(pts3,format='xyb',close=close,dxfattribs=attr(ly,weight))
        if num:ent.set_xdata('TBEAM',[(1000,f'N{num}'),(1040,float(steel[num-1]['length']))])
        return ent
    def curved(i):
        q=tan(pi/16);delta=i.cut/sqrt(2)
        pts=[(i.start,i.ytop,0),(i.up-i.cut,i.ytop,-q),(i.up+delta,i.ytop+delta,0),
             (i.low-delta,i.y-delta,q),(i.tang,i.y,0)]
        if i.layer:
            pts+=[(L-pts[j][0],pts[j][1],pts[j-1][2] if j>0 else 0) for j in range(4,-1,-1)]
        else:pts.append((i.stop,i.y,0))
        return pts
    def lower(rr):
        q=tan(pi/8)
        return [(endxc-rr,endtop,0),(endxc-rr,endyc,q),(endxc,endyc+rr,0),
                (L-endxc,endyc+rr,q),(L-endxc+rr,endyc,0),(L-endxc+rr,endtop,0)]
    def tiebars():
        R=stR;v=hook_tail/sqrt(2);j=R/sqrt(2);q=tan(pi/8);p=tan(3*pi/16)
        return [(-z+j+v,top-j+v,0),(-z+j,top-j,p),(-half_tie,top,0),(-half_tie,bottom,q),(-z,bottom+R,0),
                (z,bottom+R,q),(half_tie,bottom,0),(half_tie,top,p),(z-j,top-j,0),(z-j-v,top-j+v,0)]
    label(-a,1550,f'{drawing_title}   /   {geo.standard} m   /   {info.name}   {info.student}',220)
    label(-a,1130,f'模型单位 mm，尺寸 1:1。按图幅打印请切换至 S-01 A3 布局。第 {info.group} 组题设，仅供课设。',115)
    label(-a,780,'01   预制梁立面',148)
    def outline(y):
        pl([(-a,0),(L+a,0),(L+a,h),(-a,h)],(0,y),'line',.43,True)
        for xx in (0,H,L):line(xx,y+150,xx,y-h-150,'axis',.13)
    outline(0)
    for v in (geo.edge,geo.root):line(-a,-v,L+a,-v,'line',.18)
    dim(-a,0,L+a,0,(0,380));dim(0,-h,L,-h,(0,-1900))
    dim(L+a,0,L+a,-h,(20100,0),90)
    label(-a,-2440,f'02   主梁纵剖面   /   N10 端部 {shear.n1}x{shear.sv1:g}，一般区 {2*shear.n2}x{shear.sv2:g}，两端对称',135)
    label(-a,-4980,'03   钢筋骨架   /   直径及焊接要求见 A3 布局',135)
    for y in (-2850,-5450):
        outline(y)
        if y==-2850:
            for u in stirrups:line(u,y-(top-stR),u,y-bottom-stR,'stirrup',.13)
            for y0 in waist_y:
                line(left_bar,y-y0,right_bar,y-y0,'mesh',.13)
            for y0 in extra_y:
                line(left_bar,y-y0,extra_end,y-y0,'mesh',.24)
                line(L-extra_end,y-y0,right_bar,y-y0,'mesh',.24)
            for station in bar.wing_stations:
                M.add_circle((station-a,y-bar.wing_top),bar.d12/2,dxfattribs=attr('mesh',.15))
            line(left_bar,y-bar.wing_long,right_bar,y-bar.wing_long,'mesh',.15)
        for ii,rr in enumerate([r1,r2],1):pl(lower(rr),(0,y),'rebar',.55,num=ii)
        for i in bends:
            pl(curved(i),(0,y),'rebar' if i.layer else 'slant',.52 if i.layer else .36,num=i.no)
            if not i.layer:pl([(L-x1,y1,w) for x1,y1,w in curved(i)],(0,y),'slant',.36,num=i.no,bend=True)
            if y==-5450:
                for xx in [i.cross,L-i.cross]:
                    label(xx-90,y-890,i.id,83,TA.MIDDLE_RIGHT,'barref')
        pl([(left_bar,top),(right_bar,top)],(0,y),'rebar',.5,num=9)
    us=[0]+[i.low for i in primary]+[H]+[L-i.low for i in reversed(primary)]+[L]
    for x0,x1 in zip(us,us[1:]): dim(x0,-6950,x1,-6950,(0,-7300))
    for j,(u,number,pos,desc) in enumerate(sections):
        title=f'{number} {pos}   {desc}'
        cx=900+j*4050;cy=-8500
        label(cx-bi/2,cy+670,title,128)
        pl(Tshape(),(cx,cy),'section',.43,True)
        pl(tiebars(),(cx,cy),'stirrup',.25,num=10)
        for zz,yy,dd,num in getsection(u):
            M.add_circle((cx+zz,cy-yy),dd/2,dxfattribs=attr('rebar' if dd>=20 else 'mesh',.4 if dd>=20 else .2))
        line(cx-bi/2+bar.first,cy-bar.wing_top,cx+bi/2-bar.first,cy-bar.wing_top,'mesh',.2)
        dim(cx-bi/2,cy,cx+bi/2,cy,(cx,cy+300));dim(cx+b/2,cy,cx+b/2,cy-h,(cx+480,cy),90)
        dim(cx-b/2,cy-h,cx+b/2,cy-h,(cx,cy-h-200),0,.65)
    label(12200,-7980,'断面控制尺寸与构造',145)
    for j,s in enumerate([
        f'翼缘端厚 {geo.edge}，根厚 {geo.root}，翼宽 {bi}，肋宽 {b}，梁高 {h}。',
        f'焊接主筋列距 {2*z:g}，层距 {bar.do:g}，底层中心距梁底 {bar.a1:g}。',
        f'每侧 {len(waist_y)}φ{bar.dw:g}，端部各加 {len(extra_y)}φ{bar.dw:g}。架立筋 {spec(9)}，顶距 {top:g}。',
        f'U 箍 {bar.stW:g}x{bar.stH:g}，R{stR:g}，135° 钩，直尾 {hook_tail:g}，沿梁长错开。',
        f'N7、N8 距肋轴 {bar.z7:g}、{zaux:g}，分别下焊至 N2、N5，均上焊 N9。',
        f'图中 Φ 为 {HR}，φ 为 {HP}。最外层保护层不小于 {load.cover_min:g}。',
        f'距两端 {hoist.lift:g} 的对称吊点仅验算主梁整体受力。N3 上直 {bar.tail:g}，焊至 N9，每面 {d*coef.weld_factor:g}。',
        f'N14 每端每侧 {len(extra_y)} 根，长 {bar.extra_len:g}，距顶 {locations(extra_y)}，距梁端 {bar.first:g} 起。',
        '题设尺寸和等级存在规范差异，详见计算书第 8.2 节。']):

        label(12200,-8440-j*245,s,104)
    label(-a,-11000,'04   钢筋大样     /     采用中心线绘制。弯曲段为真圆弧，每号单根，单位 mm。',145)
    for idx in range(len(rise)):
        y=-11400-idx*1970
        shapepts=lower([r1,r2][idx]) if idx<2 else curved(primary[idx-2])
        pl(shapepts,(0,y),'rebar',.5,num=idx+1)
        r=steel[idx]
        label(7000,y-620,f"{r['id']}    {spec(idx+1)}    L = {r['length']:.1f}",145)
        if idx>=2:
            u=primary[idx-2]
            label(7000,y-910,f'R{u.R:g}   上直 {u.legs:g}   斜直 {u.oblique:.1f}   下直 {u.straight:.1f}',106)
            if u.no==3:
                label(7000,y-1160,f'N3 上端距支座中心 {u.start:.2f}（向跨中）。两端对称。',106)
        else:
            label(7000,y-910,f'R{[r1,r2][idx]:g}    竖直 {bar.endleg:g}     底直 {bar.zerox:g}',106)
    for j,i in enumerate(extras):
        X=500+4450*j-i.start
        pl(curved(i),(X,-23400),'slant',.4,num=i.no)
        label(2100+4450*j,-23730,f'上直 {i.legs:g}，下直 {i.straight:g}，双面侧焊每面 {i.diameter*coef.weld_factor:g}',86)
        label(440+4450*j,-23150,f'{i.id}   {spec(i.no)}   L = {i.length:.1f}   R{i.R:g}',120)
    pl(tiebars(),(9500,-23400),'stirrup',.38,num=10)
    label(9890,-24000,f'N10   {spec(10)}    L = {steel[9]["length"]:.1f}',128)
    for j,idx in enumerate([9,11,12,13,14]):
        sy=-25800-j*580
        r=steel[idx-1]
        pl([(0,0),(r['length'],0)],(left_bar,sy),'rebar' if idx==9 else 'mesh',.44,num=idx)
        label(left_bar,sy+220,f"{r['id']}   {r['name']}   {r['mat']}   d{r['d']} x {r['num']}    L = {r['length']:.0f}",107)
    doc.header['$EXTMIN']=(-570,-28500,0);doc.header['$EXTMAX']=(20700,2000,0)
    doc.set_modelspace_vport(height=32200,center=(9850,-13200))
    # 仅在图纸空间按原图幅展示主图；模型空间保留可编辑的实际尺寸图。
    doc.layouts.get('S-01 A3').dxf_layout.dxf.taborder=1

def millimetre_grid(S):
    # 网格从纸边起算。两端边线均计入，500 × 350 格需要 501 条竖线和 351 条横线。
    for j in range(max(S.w,S.h)+1):
        wt,col=(.15,'#D9A390') if j%10==0 else ((.095,'#E9C0AE') if j%5==0 else (.053,'#F3DDD2'))
        if j<=S.w:S.line(j,0,j,S.h,wt,col)
        if j<=S.h:S.line(0,j,S.w,j,wt,col)
    # 上、左两边按纸面毫米标注，与蓝色的弯矩及里程坐标区分。
    ink='#99533F'
    S.text(3.9,3.9,'0',2.85,col=ink,bold=True)
    for j in range(10,S.w,10):
        S.line(j,0,j,1.95 if j%50==0 else 1,.24,ink)
        if j%50==0:S.text(j,4.1,j,2.85,col=ink,bold=True)
    for j in range(10,S.h,10):
        S.line(0,j,1.95 if j%50==0 else 1,j,.24,ink)
        if j%50==0:S.text(4.1,j,j,2.85,col=ink,bold=True,angle=90)
    S.text(S.w-1.6,4.1,f'{S.w} mm',2.85,'r',ink,True)
    S.text(4.1,S.h-1.6,f'{S.h} mm',2.85,'l',ink,True,angle=90)

def graph():
    width,height=MOMENT_SIZE
    S=Sheet(OUT/MOMENT,width,height,
            f'M-01  弯起钢筋布置、弯矩包络图及抵抗弯矩图  {width} × {height} mm',actual_size=True)
    millimetre_grid(S)
    # 图文单独留边，纸面网格不随图文留边缩小。
    left,right,axis_end=10,S.w-10,287
    x,y,Y=30,30,120
    def X(u):return x+u/geo.xscale
    def P(m):return Y+m/geo.mscale
    S.text(left,11.8,info.shortTitle.removesuffix('设计'),5.95,'l',DK,True)
    S.text(77,11.8,'弯起钢筋布置、弯矩包络图与抵抗弯矩图',4.6,'l',BL,True)
    S.text(259,11.8,f'{info.course}    {info.name}    {info.student}    第 {info.group} 组    {info.date}',3.48,'l',K)
    S.text(right,11.8,'M-01    左半跨  /  右半跨对称',3.9,'r',DK,True)
    S.text(x,y-5.5,'支座中心',3.12,bold=True,bg=True)
    S.text(X(H),y-5.5,'跨中',3.15,bold=True,bg=True)
    S.text(X(H/2),y-5.5,f'A    焊接骨架纵剖面    1:{geo.xscale}',3.4,col=BL,bold=True,bg=True)
    half(S,x,y,geo.xscale,grid=True)
    S.dy(y,y+h/geo.xscale,x-14,x-a/geo.xscale,str(h),3.13)
    S.text(315,y+8.4,f'N9   {spec(9)}   架立筋',3.3,bg=True)
    S.text(315,y+43.4,f'N1~N6   {main_spec(H)}   焊接骨架',3.4,bg=True)

    for i in primary:
        S.line(X(i.cross),y+h/(2*geo.xscale),X(i.cross),P(sec[i.layer-1]['Mu']),.19,MUT,(3,.9,.6,.9))
        S.line(X(i.low),y+i.y/geo.xscale,X(i.low),P(sec[i.layer]['Mu']),.18,ST,(2.5,1.25))
        S.circle(X(i.cross),y+h/(2*geo.xscale),.87,.2,DK,WHITE)
        S.text(X(i.cross)-1.75,y+h/(2*geo.xscale)+4.4,str(i.no-2)+'′',2.85,'r',DK,bg=True)
        S.circle(X(i.low),y+i.y/geo.xscale,.72,.19,DK,DK)
        S.text(X(i.low)+1.3,y+h/geo.xscale+2.75,str(i.no-2),2.92,'l',K,True,bg=True)
    S.line(x,y+65,x,Y,.2,MUT,(4,1,.6,1))
    S.line(X(H),y+59,X(H),Y,.2,MUT,(4,1,.6,1))
    last=0.
    for i in primary+[None]:
        u=i.low if i else H
        S.dx(X(last),X(u),Y-20,Y-29,str(round(u-last)),3.15)
        last=u
    S.dx(x,X(H),Y-11.3,Y-20,f'{H:g}',3.22)
    S.text(x+1.6,Y-5.5,f'B    正弯矩向下    纵向 1 mm = {geo.mscale} kN·m',3.17,'l',BL,True,bg=True)
    S.text(X(H)-.5,Y-5.5,f'横向 1 mm = {geo.xscale} mm    u 由支座指向跨中',3.16,'r',K,bg=True)
    # 坐标，向下为正弯矩
    S.line(x,Y,X(H)+8.5,Y,.38,DK);S.arrow(X(H)+8.5,Y,0,3,DK)
    S.line(x,Y,x,axis_end,.38,DK);S.arrow(x,axis_end,90,3,DK)
    S.text(left+1.4,Y-3.9,'M / (kN·m)',3.32,'l',K,bold=True)
    S.text(X(H)+9.8,Y+5.1,'u/mm',2.91,'r',DK,bg=True)
    # 四分点和跨中单独标注，避免同整米刻度重叠。
    ticks={u for u in range(0,int(H),1000) if min(abs(H/2-u),H-u)>500}
    for u in sorted(ticks | {H/2,H}):
        S.line(X(u),Y-1,X(u),Y+1.1,.26,DK)
        S.text(X(u) if u not in (0,H) else X(u)-4.5,Y+3.65,f'{u:g}',2.72,bg=True)
    for m in range(200,int((axis_end-Y)*geo.mscale),200):
        S.line(x-1,P(m),x+1.35,P(m),.24,DK)
        S.text(x-3.2,P(m),m,2.85,'r',K,bg=True)
    S.line(X(H/2),Y+6,X(H/2),P(moment(H/2)),.2,MUT,(4,.85,.75,.85))
    S.line(X(H),Y+6,X(H),P(mid['Mu']),.23,DK,(5,1,.6,1))
    for k,q in sec.items():
        xstart=X(0 if k==2 else primary[k-3].low)
        level=P(q['Mu'])
        S.line(xstart,level,X(H)+10,level,.24,MUT,(3.6,1.6))
        S.text(436,level,'%.2f'%q['Mu'],3.3,'l',DK,True,bg=True)
        S.text(457,level,f'{k*2}Φ{d:g}',3.1,'l',DK,bg=True)
        if q['inter'] is not None:
            S.circle(X(q['inter']),level,1.,.35,BL,WHITE)
            S.text(X(q['inter'])+2.8,level-3.5,chr(65+k-2),3.28,'l',BL,True,bg=True)
    crv=[(x,Y),(x,P(end['Mu']))]
    for i in primary:
        crv.extend([(X(i.cross),P(sec[i.layer-1]['Mu'])),(X(i.low),P(sec[i.layer]['Mu']))])
    crv.append((X(H),P(mid['Mu'])))
    S.poly(crv,.68,DK)
    for j,(xx,yy) in enumerate(crv[2:-1]):
        S.circle(xx,yy,.76,.23,DK,DK)
        S.text(xx+(1 if j%2 else -1.8),yy+(3.64 if j%2 else -3.65),str(1+j//2)+('' if j%2 else '′'),3.2,bold=True,bg=True)
    S.poly([(X(u),P(moment(u))) for u in [*range(0,math.ceil(H),10),H]],.66,BL)
    for k,q in sec.items():
        if q['inter'] is not None:S.circle(X(q['inter']),P(q['Mu']),.94,.33,BL,WHITE)
    for u in (H/2,H):
        S.circle(X(u),P(moment(u)),1.07,.25,BL,BL)
    S.text(X(H/2)+3.5,P(moment(H/2))-3.75,f'L/4    {moment(H/2):.2f}',3.15,'l',BL,bg=True,bold=True)
    S.line(X(H),P(Md),X(H)+10,P(Md),.28,BL)
    S.text(436,P(Md),f'{Md:.2f}   跨中设计弯矩',3.05,'l',BL,True,bg=True)
    S.text(315,Y+62.5,f'M(u) = {Md:.4f} [1 − (1 − u/{H:g})²]',4.05,col=BL,bold=True,bg=True)
    S.poly([(330,Y+67),(340,Y+83),(X(7750),P(moment(7750))-.2)],.26,BL)
    S.arrow(X(7750),P(moment(7750))-.2,90,2.8,BL)
    S.text(115.1,Y+148.9,'抵抗弯矩图',3.85,col=DK,bold=True,bg=True)
    S.poly([(127,Y+148.9),(178,Y+148.9),(209,P(sec[5]['Mu']))],.27,DK)
    S.arrow(209,P(sec[5]['Mu']),-21,2.8,DK)
    # 侧栏图例
    S.rect(435,y,51,67,.24,ST)
    S.text(438,y+5.7,'线型与定位',3.65,'l',DK,True)
    for j,(name,coll,dsh,th) in enumerate([('主筋 / 抵抗弯矩',DK,(),.62),('弯矩包络',BL,(),.62),
                              ('焊接斜筋',CY,(),.46),('弯起点投影',MUT,(2.5,1.25),.2),('梁轴交点投影',MUT,(3,.9,.6,.9),.2)]):
        yy=y+14+7.95*j; S.line(438,yy,449,yy,th,coll,dsh)
        S.text(452,yy,name,2.94,'l')
    S.text(438,y+54.2,'1~4 对应 N3~N6 下弯点',2.83,'l')
    S.text(438,y+61.4,'1′~4′ 为相应梁轴交点',2.83,'l')
    S.text(436,Y-9,'承载力与截面纵筋',3.36,'l',bold=True,bg=True)
    S.text(436,Y-1,'水平虚线为各级承载力延长线',2.81,'l',MUT,bg=True)
    S.text(436,Y+9,'A~D 为延长线与包络交点',2.81,'l',MUT,bg=True)
    # 下方数据表
    S.heading(left,296.2,'C','弯点与折线控制坐标','u 自支座起算，长度单位 mm，弯矩单位 kN·m')
    rows=[['钢筋','上折点 u','梁轴交点 u′','下折点 u','弯后 Mu','弯前 Mu','不需要点 u','充分利用点 u']]
    for i,j in zip(primary,bent):
        r=i.layer
        rows.append([f'2{i.id}',f'{i.up:.1f}',f'{i.cross:.1f}',f'{i.low:.0f}',f"{sec[r-1]['Mu']:.2f}",f"{sec[r]['Mu']:.2f}",
                     f"{j['un']:.1f}",(f"{j['uf']:.1f}" if j['uf'] else '无交点')])
    table(S,left,301.5,[22,26,32,26,29,29,33,35],[7.7]*5,rows,font=3.08,shade=False)
    S.heading(254,296.2,'D','复画与校尺','按实际尺寸 100% 打印，关闭适应纸张')
    for j,tt in enumerate([
        f"支座至跨中 {H/geo.xscale:g} mm，梁高 {h/geo.xscale:g} mm。上下两图竖向对齐，共用里程。跨中包络深 {Md/geo.mscale:.2f} mm，最高抵抗弯矩深 {mid['Mu']/geo.mscale:.2f} mm。",
        f'N7 上、下折点里程为 {extras[0].up:g}、{extras[0].low:.1f} mm，N8 为 {extras[1].up:g}、{extras[1].low:.1f} mm。斜段均为 45°，折点按切线交点计，弯弧及锚固详见 S-01。',
        '从梁轴交点到下弯点以直线连接相邻两级抵抗弯矩。N7、N8 只参与抗剪。仅计水平主筋的复核见计算书第 3.4 节。']):

        S.text(254,304.6+7.25*j,tt,3.16,'l',K,limit=236)
    # 独立的 100 mm 校尺，供核对打印比例。
    S.line(254,332,354,332,.35,DK)
    for j in range(11):
        S.line(254+10*j,332-(2.7 if j%5==0 else 1.4),254+10*j,332+.6,.25,DK)
        if j%5==0:S.text(254+10*j,337.2,f'{10*j}',2.95)
    S.text(360,332,'mm',3.2,'l',MUT)
    S.text(right,330.2,f'{info.school}    {info.department}',3.55,'r',DK,True)
    S.text(right,338,f'图幅 {S.w} × {S.h} mm    网格 1 mm × 1 mm    第 1 张 / 共 1 张',3.02,'r',MUT)
    S.finish()

def bookfigures():
    def new(tag,ht,title):
        return Sheet(FIG/(tag+'.pdf'),166,ht,title)
    S=new('01-geometry',65,'主梁与标准断面')
    x=38;y=10;sc=32
    S.poly([(x+p/sc,y+q/sc) for p,q in Tshape()],.4,K,'line',True,FILL)
    S.cl(x,7,58.5);S.dx(x-bi/2/sc,x+bi/2/sc,y-4,y,bi,2.85)
    S.dy(y,y+h/sc,18,x-b/2/sc,str(h),2.82)
    S.dx(x-b/2/sc,x+b/2/sc,62,y+h/sc,str(b),2.6)
    rx=x+bi/2/sc
    S.line(rx+.4,y,rx+6.2,y,.14,K);S.line(rx+.4,y+geo.edge/sc,rx+6.2,y+geo.edge/sc,.14,K)
    S.line(rx+4.2,5,rx+4.2,17,.16,K)
    S.arrow(rx+4.2,y,90,1.48,K);S.arrow(rx+4.2,y+geo.edge/sc,-90,1.48,K)
    S.text(rx+5.6,17.7,str(geo.edge),2.75)
    S.lead((x+b/2/sc,y+geo.root/sc),(53,25),66,f'根厚 {geo.root}',2.84,'r')
    S.text(63,54,'单位 mm',2.8,col=MUT)
    x0=86;w=76;y0=13;sc_l=L0/w
    hl,al,el,rl=h/sc_l,a/sc_l,geo.edge/sc_l,geo.root/sc_l
    S.rect(x0,y0,w,hl,.33,DK,fill=FILL)
    S.line(x0,y0+el,x0+w,y0+el,.14,K)
    S.line(x0,y0+rl,x0+w,y0+rl,.11,ST,(2.2,1.0))
    S.dx(x0,x0+w,8,y0,f'预制长 {L0}',2.93)
    S.pin(x0+al,y0+hl,.78);S.pin(x0+w-al,y0+hl,.78)
    S.dx(x0+al,x0+w-al,28,y0+hl+3.2,f'计算跨径 {L}',2.95)
    S.text(x0+w/2,34,f'支座中心距梁端 {a:g}（按真比例绘制）',2.95,col=MUT)
    S.text(x0,44,'左支座',3.05,'l',BL,True)
    S.text(x0+w-1,44,'跨中',3.05,'r',BL,True)
    S.line(x0+1,50,x0+w,50,.28,K);S.arrow(x0+w,50,0,2.5)
    for i,tt in enumerate(f'{j*H/4:g}' for j in range(5)):
        xx=x0+1+18*i;S.line(xx,48.8,xx,51.2,.28,K)
        S.text(xx,55.4,tt,2.9)
    S.text(x0+w/2,62,'计算坐标 u 向跨中为正',3.04,col=MUT)
    S.finish()
    S=new('02-section',67,'跨中下缘焊接骨架与侧向保护层')
    x=35;y=54;sc=5
    w=b/2/sc
    S.poly([(x-w,5),(x-w,y),(x+w,y),(x+w,5)],.4,K)
    S.line(x-w,5,x+w,5,.15,ST,(3,.8))
    pts=hoop_bottom((y-5)*sc - bar.dt/2)

    S.poly([(x+xx/sc,y+(yy-h)/sc) for xx,yy in pts],bar.dt/sc,BL)
    for side in [-1,1]:
        for j in range(len(rise)):
            S.circle(x+side*z/sc,y-rise[j]/sc,bar.do/(2*sc),0,DK,DK)
        S.circle(x+side*bar.side_z/sc,y-(h-waist_y[-1])/sc,bar.dw/(2*sc),0,CY,CY)
    for j in range(len(rise)):S.text(x,y-rise[j]/sc,'N'+str(j+1),2.7,bold=True)
    S.dx(x-w,x+w,63,y,str(b),2.94)
    S.dx(x-z/sc,x+z/sc,8.4,12,f'{2*z:g}',2.6)
    S.dy(y-bar.a1/sc,y,9,x-w,f'{bar.a1:g}',2.75)
    S.lead((x+(bar.side_z+bar.dw/2)/sc,y-(h-waist_y[-1])/sc),(59,16),73,'N11',2.83,'r',CY)
    S.lead((x+(half_tie+bar.dt/2)/sc,40),(59,44),73,'N10',2.83,'r',BL)
    S.text(84,6,'A    自下向上逐层叠焊',3.7,'l',BL,True)
    S.text(84,14,f'两列轴线距肋中线各 {z:g}，层距取带肋外径 {bar.do:g}。',3.04,'l',limit=81)
    S.text(84,21,'N1、N2 通至两端，N3~N6 在不同断面弯起。',3.04,'l')
    S.text(84,32,'B    侧面构造顺序',3.7,'l',BL,True)
    X=84
    cover=data['保护层与净距']
    vals=[cover['side'],bar.dw,bar.dt,bar.do,z-bar.do/2]
    names=['净保护层',f'φ{bar.dw:g}',f'φ{bar.dt:g}',f'Φ{d:g} 外径','至中线']
    for j,(v0,title) in enumerate(zip(vals,names)):
        if j==3:X+=cover['tie_gap']*.78
        ww=v0*.78
        S.rect(X,39,ww,9,.2,DK,[WHITE,'#BCDED9','#B5CEDB','#DCE4EA',WHITE][j])
        S.text(X+ww/2,43.5,title,2.8,limit=ww-.38)
        S.text(X+ww/2,52.4,f'{v0:g}',2.8)
        X+=ww
    S.text(84,62,f"箍筋与主筋间隙 {cover['tie_gap']:.1f} mm，主筋外缘距侧面 {cover['main_side']:.1f} mm。",3.05,'l',MUT,limit=81)
    S.finish()

    S=new('03-shear',69,'剪力包络及水平分配')
    def sx(u):return 13+140*u/H
    def sy(val):return 58-val/10
    S.poly([(13,sy(V0)),(sx(H),sy(Vc)),(sx(H),58),(13,58)],.18,LT,fill='#EFF4F5',close=True)
    S.poly([(sx(h/2),sy(Vprime)),(sx(usplit),sy(Vcs0)),(sx(h/2),sy(Vcs0))],.23,RED,fill='#DB9482',close=True)
    S.line(13,58,161,58,.27,DK);S.arrow(161,58,0,2)
    S.line(13,58,13,2.5,.25,DK);S.arrow(13,2.5,-90,2)
    S.line(13,sy(V0),sx(H),sy(Vc),.46,BL)
    S.text(1,3.8,'V / kN',2.96,'l',DK,True)
    S.text(14.5,4.8,f'{V0:.2f}',2.98,'l',DK)
    for uu,yy in [(h/2,Vprime),(usplit,Vcs0),(ucon,Vlim),(H,Vc)]:S.line(sx(uu),sy(yy),sx(uu),58,.18,ST,(2,.8))
    for val,st in [(Vcs0,usplit),(Vlim,ucon)]:
        S.line(13,sy(val),sx(st),sy(val),.23,CY,(3,.7))
    S.text(sx(H)+1.2,sy(Vc)-4.5,f'{Vc:.2f}',2.92,'r',BL)
    S.text(sx(h/2)-1.6,13.8,'V′',3.06,'r',RED,bg=True)
    S.lead((sx(h/2+.3*(usplit-h/2)),sy(Vcs0+.44*(Vprime-Vcs0))),(39,5.7),77,f'分给斜筋 {Vprime-Vcs0:.3f} kN',2.96,'r',RED)
    # 分配值 V′ 的 cs 下标与计算书一致，区别于斜截面抗力 V_cs。
    S.lead((sx(usplit),sy(Vcs0)),(44,29.5),53,'',2.5,'l',CY)
    x_label=55+S.text(55,29.5,'V′',3.25,'l',CY)
    x_label+=S.text(x_label-.4,30.45,'cs',2.38,'l',CY)
    S.text(x_label+.6,29.5,f'= {Vcs0:.3f} kN',3.13,'l',CY)
    S.text(81,sy(Vlim),f'构造界限 {Vlim:.3f} kN',3.1,col=CY,bg=WHITE)
    S.text(133.5,52,'可按构造配箍',2.88,col=MUT)
    for pos in (0,h/2,usplit,H/2,ucon,H):
        t=f'{pos:.1f}' if pos in (usplit,ucon) else f'{pos:g}'
        S.text(sx(pos),66.2 if pos==usplit else 62.3,t,2.63)
    S.text(164,66.6,'u / mm',2.65,'r')
    S.finish()

    S=new('04-bend',55,'弯折点、切点与梁轴定位')
    n3=primary[0]
    sc4=36.; y04=6.2
    def X4(u):return 78.+(u-n3.cross)/sc4
    def Y4(yy):return y04+yy/sc4
    S.poly([(6,Y4(0)),(158,Y4(0)),(158,Y4(h)),(6,Y4(h))],.22,ST,close=True)
    S.line(6,Y4(h/2),158,Y4(h/2),.17,ST,(3,.7,.6,.7))
    S.line(9,Y4(top),154,Y4(top),.65,K)
    S.line(9,Y4(bottom),154,Y4(bottom),.65,K)
    pts4=[(X4(u),Y4(yy)) for u,yy in profile(n3) if X4(u)<=154]
    pts4.append((154,Y4(n3.y)))
    S.poly(pts4,.67,BL)
    S.poly([(X4(n3.start),Y4(n3.ytop)),(X4(n3.up),Y4(n3.ytop)),(X4(n3.low),Y4(n3.y)),(X4(n3.tang)+5,Y4(n3.y))],.15,MUT)
    for u1,y1 in [(n3.up-n3.cut,n3.ytop),(n3.up,n3.ytop),(n3.cross,h/2),(n3.low,n3.y),(n3.tang,n3.y)]:
        S.circle(X4(u1),Y4(y1),.68,.14,DK,WHITE)
    S.text(X4((n3.start+n3.up-n3.cut)/2)-12,Y4(n3.ytop)+4.5,'上部直锚段',2.84)
    S.lead((X4(n3.up),Y4(n3.ytop)),(X4(n3.up)+5,3.5),X4(n3.up)+26,'上折点 U',2.75,'r')
    S.lead((X4(n3.low),Y4(n3.y)),(X4(n3.low)-10,51.8),X4(n3.low)-32,'下折点 B',2.75)
    S.lead((X4(n3.tang),Y4(n3.y)),(X4(n3.tang)+7,51.8),X4(n3.tang)+29,'实切点 T',2.75,'r',BL)
    S.lead((X4(n3.cross),Y4(h/2)),(X4(n3.cross)+12,19.7),X4(n3.cross)+38,'梁轴交点 C',2.85,'r')
    S.text(X4(n3.cross)-8,Y4(h/2)+3.2,'45°',2.84)
    S.text(12,Y4(h/2)-2.5,'h/2',2.82,'l',MUT)
    S.text(142,23,'上、下中心',2.93)
    S.text(142,32,'高差 Δh',2.93)
    S.dy(Y4(n3.ytop),Y4(n3.y),125,121,'',2.7)
    S.finish()

    S=new('05-anchor',67,'支座弯锚及 N3、N7 梁端定位')
    # 端部纵向截断放大（1:6），竖向省略一段。钢筋均按 1:6 实际外包直径绘制。
    sc5=6.
    def X(u):return 36+u/sc5
    def Y(yy):return 7+yy/sc5 if yy<500 else 60-(h-yy)/sc5
    def tube_path(pts,od,edge,fill_col):
        p=S.pdf; p.saveState(); p.setLineCap(0); p.setLineJoin(1)
        path=p.beginPath(); path.moveTo(*S.xy(pts[0]))
        for pt in pts[1:]: path.lineTo(*S.xy(pt))
        p.setDash([])
        p.setStrokeColor(HexColor(edge)); p.setLineWidth(od/sc5); p.drawPath(path,stroke=1,fill=0)
        inner=max(.22,od/sc5-.38)
        p.setStrokeColor(HexColor(fill_col)); p.setLineWidth(inner); p.drawPath(path,stroke=1,fill=0)
        p.setStrokeColor(HexColor(edge)); p.setLineWidth(.15); p.setDash([1.6,.8]); p.drawPath(path,stroke=1,fill=0)
        p.restoreState()
    def tube_rect(x1,x2,ym,od,edge,fill_col):
        r=od/(2*sc5)
        S.rect(x1,ym-r,x2-x1,2*r,.20,edge,fill_col)
        S.line(x1,ym,x2,ym,.15,edge,(1.6,.8))
    S.poly([(77,7),(X(-a),7),(X(-a),60),(77,60)],.4,K)
    S.cl(X(0),6.2,63)
    tube_rect(X(left_bar),77,Y(top),bar.od9,BL,'#CFE2EE')
    for rr in (r1,r2):
        pts5=[(X(xx),Y(yy)) for xx,yy in straightmain(rr)[:-1]]+[(77,Y(endyc+rr))]
        tube_path(pts5,bar.do,DK,'#DCE4EA')
    # 竖向截断波折，遮罩仅覆梁底至 N1/N2 竖肢，不遮挡 N7。
    S.rect(8,29.5,24,3.5,0,fill=WHITE)
    for zz in (29.5,33.0):S.poly([(8,zz),(15,zz),(17,zz-1.2),(19,zz+1),(21,zz),(32,zz)],.24,ST)
    n7=extras[0]
    n7_pts=[(X(xx),Y(yy)) for xx,yy in profile(n7)[:26]]+[(X(95),Y(n7.ytop+95))]
    tube_path(n7_pts,bar.od7,CY,'#C8E8E6')
    tube_rect(X(n3.start),77,Y(n3.ytop),bar.do,DK,'#E5EBEF')
    S.text(68,Y(n3.ytop)+4.7,'N3',2.85,'l',DK,bold=True)
    S.text(50,11.8,f'N9  {spec(9)}',2.75,'l',BL,bold=True,bg=True)
    S.text(53,35.6,f'N7 内侧 2Φ{n7.diameter:g}',2.85,'l',CY,bold=True)
    S.text(39.5,41.5,f'R{r2:g} / R{r1:g}',2.82,'l')
    S.text(50.5,Y(h-rise[1]),'N2',2.55,'c',DK,bold=True,bg='#DCE4EA')
    S.text(62.5,Y(h-rise[0])+bar.do/(2*sc5)+2.1,'N1',2.6,'c',DK,bold=True)
    S.text(3.0,21,'梁端',2.74,angle=90)
    S.text(39,35.6,'支座线',2.62,'l',MUT)
    S.dx(X(-a),X(0),4.7,7,f'{a:g}',2.75)
    S.text(83,6,f'支座外伸仅 {a:g} mm（图示 1:6 实外径）',3.45,'l',BL,True)
    notes=[f'N1、N2 下部直段均伸过支座 {-endxc:g} mm 后起弧，',
           f'两道圆弧同心，竖肢中心到支座分别为 {r1-endxc:.1f}、',
           f'{r2-endxc:.1f} mm。竖肢上伸至 N9 下缘，并与 N9 连接。',
           f'N7（每端 2Φ{n7.diameter:g}）在内侧焊接，上折点在支座中心，',
           f'弧切距 {n7.cut:.1f} mm，上直段 {n7.legs:g} mm（{coef.low_leg:g}d），距端',
           f'仍有 {a+n7.start:.1f} mm；下直段 {n7.straight:g} mm，焊至 N2。',
           f'N3 上端距支座中心 {n3.start:.2f} mm（向跨中）。']
    for j,t in enumerate(notes):S.text(83,15+j*7.3+(j>=3)*4.1,t,3.06,'l',limit=81)
    S.finish()

    S=new('06-inclined',65,'距支座半梁高处斜截面')
    s=next(r for r in checks if r['label']=='h/2')
    sc6=31.; umax=148*sc6
    def X(u):return 10+u/sc6
    def Y(r):return 8+r/sc6
    def clip_u(pts,lo,hi):
        out=[]
        for (u1,y1),(u2,y2) in zip(pts,pts[1:]):
            if (u1<lo and u2<lo) or (u1>hi and u2>hi): continue
            a1,b1,a2,b2=u1,y1,u2,y2
            if a1!=a2:
                if a1<lo: b1=y1+(y2-y1)*(lo-u1)/(u2-u1); a1=lo
                elif a1>hi: b1=y1+(y2-y1)*(hi-u1)/(u2-u1); a1=hi
                if a2<lo: b2=y1+(y2-y1)*(lo-u1)/(u2-u1); a2=lo
                elif a2>hi: b2=y1+(y2-y1)*(hi-u1)/(u2-u1); a2=hi
            if not out or hypot(out[-1][0]-a1,out[-1][1]-b1)>1e-6: out.append((a1,b1))
            out.append((a2,b2))
        return out
    S.rect(10,8,148,h/sc6,.32,DK)
    S.line(X(0),Y(h/2),X(umax),Y(h/2),.15,ST,(4,.9,.7,.9))
    S.line(X(0),Y(top),X(umax),Y(top),.42,DK)
    for v in bends:
        if v.no==6:continue
        seg6=clip_u(profile(v),0,umax)
        if seg6: S.poly([(X(u),Y(r)) for u,r in seg6],.45,K if v.layer else CY)
        labelpos=780 if v.no in (4,5) else 255
        S.text(X(v.up+labelpos)-2.8,Y(v.ytop+labelpos)+2.6,v.id,3.8,col=K,angle=-45,bg=True)
    S.line(X(0),Y(bottom),X(umax),Y(bottom),.52,DK)
    S.line(X(0),Y(h-rise[1]),X(umax),Y(h-rise[1]),.52,DK)
    # 首轮 A′B′ 用反算下端，实线 AB 用选定的控制点。仅在最终斜截面上标出相交钢筋。
    trial=s['trace'][0]
    trial_y=Y(sec[layers(trial['back'])]['h0'])
    S.line(X(trial['t']),8,X(trial['back']),trial_y,.5,BL,(2.4,1.35))
    S.circle(X(trial['back']),trial_y,.58,.08,BL,BL)
    # 两个试算位置接近时，将标注各放在点位外侧。
    left=trial['t']<s['t']
    S.text(X(trial['t']),4.1,f"A′   {trial['t']:.2f}",3.8,'r' if left else 'l',BL,True)
    S.text(X(s['t']),4.1,f"A   {s['t']:.2f}",3.8,'l' if left else 'r',RED,True)
    S.line(X(s['s']),Y(end['h0']),X(s['t']),8,.7,RED)
    S.circle(X(s['s']),Y(end['h0']),.58,.08,RED,RED)
    for i,U in s['hits'].items():
        v=next(t for t in bends if t.id==i)
        S.circle(X(U),Y(v.ytop+U-v.up),1.,.25,RED,WHITE)
    if abs(X(s['s'])-X(trial['back']))>6.5:
        S.text(X(trial['back'])-.5,50,'B′',3.9,'r',BL,True)
        S.text(X(s['s'])+2.5,49.8,'B',3.9,'c',RED,True)
    else:
        S.text(X(trial['back'])+(-.5 if left else 7),50,'B′',3.9,'r' if left else 'l',BL,True)
        S.text(X(s['s'])+(10 if left else -.5),50,'B',3.9,'l' if left else 'r',RED,True)
    S.dx(X(0),X(s['s']),63,56.7,f"s = {s['s']:g}",3.78)
    S.dx(X(s['s']),X(s['t']),63,56.7,f"C = {s['C']:.2f}",3.78)
    S.text(10,4.1,'左支座',3.8,'l',K)
    S.text(138,42,'相交点',3.65,col=RED,bg=True)
    S.circle(129.5,42,1.,.25,RED,WHITE)
    S.finish()

    S=new('07-lifting',48,'对称双吊点、全跨弯矩与端段放大')
    lcurve=data['起吊弯矩曲线']
    n7_anc=data['端部锚固'][0]; n3_anc=next(r for r in data['端部锚固'] if r['id']=='N3')
    # 左图：全跨真比例（x ∈ [6.5, 100.5]）
    bx,bw=6.5,94.; sc_f=L0/bw
    def XF(s_mm):return bx+s_mm/sc_f
    for j in range(17):
        xx=bx+bw*j/16
        S.line(xx,6.0,xx,10.6,.14,ST)
        S.arrow(xx,10.6,90,1.25,ST)
    S.line(bx,6.0,bx+bw,6.0,.18,ST)
    S.text(bx+bw/2,2.9,f'q = {hoist.qk:.4f} kN/m',2.9,col=BL,bold=True)
    S.rect(bx,10.6,bw,2.8,.32,K,FILL)
    for sx_pos in (hoist.lift,L0-hoist.lift): S.pin(XF(sx_pos),13.4,.78)
    S.dx(XF(hoist.lift),XF(L0-hoist.lift),20.6,16.8,f'l = {hoist.span*1000:g}（两端各外伸 {hoist.lift:g}）',2.45)
    yM=25.6; msc=hoist.Mpos/15.0
    S.line(bx,yM,bx+bw,yM,.2,MUT)
    full_pts=[(XF(s_mm),yM+mval/msc) for s_mm,mval in lcurve['full']]
    S.poly(full_pts,.48,BL)
    S.text(bx+bw/2,yM+9.0,f'+{hoist.Mpos:.3f} kN·m',3.05,col=BL,bold=True)
    S.text(bx,45.2,'全跨真比例弯矩图（正弯矩向下，两端对称）',2.5,'l',MUT)
    # 标示右端对称放大区并就近引向右侧插图，避免引线穿过全跨文字与曲线。
    S.rect(bx+bw-2.6,yM-2.2,3.4,4.4,.22,RED)
    S.line(bx+bw+.8,yM-2.2,107.5,2.8,.18,RED,(2.0,1.0))
    S.line(bx+bw+.8,yM+2.2,107.5,45.0,.18,RED,(2.0,1.0))
    # 右图：梁端真实放大（s ∈ [0, end_max]）
    ix,iw,iy,ih=107.5,56.5,2.8,42.2
    S.rect(ix,iy,iw,ih,.26,RED,WHITE)
    S.text(ix+iw/2,iy+3.2,f'端段放大（s = 0～{lcurve["end_max"]:g} mm）',2.52,col=RED,bold=True)
    ex0,ew=ix+5.5,46.5; emax=lcurve['end_max']
    def XE(s_mm):return ex0+ew*s_mm/emax
    ey0=28.6; m_neg_peak=abs(hoist.Mneg); esc=11.4/m_neg_peak
    m_pos_clip=.12
    def YE(mval):return ey0+mval*esc
    # 负弯矩受拉区淡红底纹（s ∈ [0, s0]）
    neg_poly=[(XE(0),ey0)]+[(XE(s_mm),YE(mval)) for s_mm,mval in lcurve['end'] if s_mm<=hoist.zero]+[(XE(hoist.zero),ey0)]
    S.poly(neg_poly,0,RED,fill='#F7E6E2',close=True)
    S.line(ex0,ey0,ex0+ew,ey0,.22,MUT)
    S.line(ex0,iy+6.2,ex0,iy+ih-4.0,.18,MUT)
    # 绘制真实抛物线并在正弯矩区截断引出
    end_pts=[]
    for s1,m1 in lcurve['end']:
        if m1<=m_pos_clip:
            end_pts.append((XE(s1),YE(m1)))
        else:
            if end_pts:
                s0p,m0p=prev_pt
                sc_cut=s0p+(s1-s0p)*(m_pos_clip-m0p)/(m1-m0p)
                end_pts.append((XE(sc_cut),YE(m_pos_clip)))
            break
        prev_pt=(s1,m1)
    S.poly(end_pts,.48,BL)
    if len(end_pts)>=2:
        S.arrow(end_pts[-1][0],end_pts[-1][1],85,1.45,BL)
    # N7 上直段（受拉区）与 N3 端头（受压区）真实里程
    S.line(XE(n7_anc['tip']),ey0-1.7,XE(n7_anc['tangent']),ey0-1.7,.64,CY)
    n7_mid=(n7_anc['tip']+n7_anc['tangent'])/2
    S.line(XE(n7_mid),ey0-1.7,XE(68),ey0-7.5,.14,CY)
    S.text(XE(68),ey0-9.2,f'N7 上直 {n7_anc["leg"]:g}',2.16,col=CY,bold=True)
    S.line(XE(hoist.lift),ey0,XE(hoist.lift),YE(hoist.Mneg),.18,RED,(1.6,.8))
    S.circle(XE(hoist.lift),YE(hoist.Mneg),.66,.16,RED,RED)
    S.text(XE(hoist.lift)-1.2,YE(hoist.Mneg)-2.6,f'−{m_neg_peak:.6f}',2.26,'r',RED,bold=True)
    S.circle(XE(hoist.zero),ey0,.64,.2,DK,WHITE)
    S.text(XE(hoist.zero)+1.3,ey0-3.0,f's₀={hoist.zero:.2f}',2.12,'l',DK)
    S.line(XE(n3_anc['tip']),ey0-.9,XE(n3_anc['tip']),ey0+7.2,.2,BL,(1.5,.8))
    S.circle(XE(n3_anc['tip']),ey0,.64,.18,BL,BL)
    S.text(XE(n3_anc['tip'])+3.0,ey0+9.0,f'N3 端头 {n3_anc["tip"]:.2f}',2.1,'r',BL,bold=True)
    S.text(XE(n3_anc['tip'])+3.0,ey0+12.3,f'M = +{n3_anc["Mtip"]:.2f}（受压）',2.05,'r',BL)
    S.line(XE(0),ey0-.6,XE(0),ey0+.7,.18,DK)
    S.text(XE(0)-1.1,ey0+2.6,'0',2.08,'r',MUT)
    for pos,lbl in [(hoist.lift,f'{hoist.lift:g}'),(emax,f'{emax:g}')]:
        S.line(XE(pos),ey0-.6,XE(pos),ey0+.7,.18,DK)
        S.text(XE(pos),ey0+2.6,lbl,2.08,col=MUT)
    S.text(ex0+1,iy+7.6,'−（上拉）',2.08,'l',RED)
    S.text(ex0+1,ey0+8.6,'+（上压）',2.08,'l',BL)
    S.finish()

    S=new('08-camber',38,'预拱度放样')
    def xx(u):return 7+152*u/L
    def yy(u):return 29-deform['adopt']*shape(u)*.52
    S.line(7,29,159,29,.3,K)
    S.poly([(xx(u),yy(u)) for u in span_points()],.5,BL)
    for u in (L*j/8 for j in range(9)):
        S.line(xx(u),yy(u),xx(u),29,.18,MUT,(1.5,.9))
        S.circle(xx(u),yy(u),.63,.12,BL,BL)
        S.text(xx(u),yy(u)-3.7,f"{deform['adopt']*shape(u):.1f}",3.03,col=BL,bold=True)
        S.text(xx(u),33.4,f'{u:g}',2.71)
    S.text(6,5,'上拱 / mm',2.95,'l',MUT)
    S.text(159,5,'里程 / mm',2.95,'r',MUT)
    S.finish()
if __name__=='__main__':
    paper();graph();bookfigures()
