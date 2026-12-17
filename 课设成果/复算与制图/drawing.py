"""复画主梁配筋图、米格底图及计算书插图。依赖 reportlab、ezdxf。
A3 布局以纸面毫米绘制，模型空间用原尺寸。PDF 使用本机可嵌入的中文 TTF。
"""
from __future__ import annotations
import os
import math
from math import cos, radians, hypot, sin, tan, pi, sqrt
from pathlib import Path
from types import SimpleNamespace
from project import ROOT, MOMENT, PLAN, PLAN_A1, CAD, MOMENT_SIZE, PLAN_SIZE, PLAN_A1_SIZE, read_data, envelope_factor, layer_count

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
# S-01 施工图采用纯工程黑白墨色，靠国标线宽分级体现主次层次。
INK='#000000'; AUX='#1A1A1A'; SUB='#333333'; FINE='#4D4D4D'
LAYER={
    'border':  ('S-FRAME', 7, 'Continuous', 50),
    'conc':    ('S-CONC',  7, 'Continuous', 35),
    'hidden':  ('S-HIDDEN',8, 'DASHED2',    15),
    'axis':    ('S-AXIS',  8, 'CENTER2',    13),
    'rebar':   ('S-BAR',   2, 'Continuous', 50),
    'slant':   ('S-DIAG',  6, 'Continuous', 35),
    'stirrup': ('S-TIES',  4, 'Continuous', 18),
    'mesh':    ('S-MESH',  3, 'Continuous', 18),
    'section': ('S-SECT',  7, 'Continuous', 35),
    'dim':     ('S-DIMS',  3, 'Continuous', 15),
    'text':    ('S-TEXT',  7, 'Continuous', 18),
    'barref':  ('S-REF',   5, 'Continuous', 18),
    'table':   ('S-TABLE', 7, 'Continuous', 25),
    'line':    ('S-CONC',  7, 'Continuous', 30),
}
WIDTHS=[0,5,9,13,15,18,20,25,30,35,40,50,53,60,70,80,90,100,106,120,140,158,200,211]
def attr(layer,wt,lt=None,ltscale=None):
    name,_,_,_=LAYER[layer]
    d=dict(layer=name,lineweight=min(WIDTHS,key=lambda v:abs(wt*100-v)))
    if lt:d['linetype']=lt
    if ltscale is not None:d['ltscale']=ltscale
    return d
def paperdoc():
    doc=ezdxf.new('R2013',setup=True,units=EU.MM)
    doc.header['$MEASUREMENT']=1
    doc.header['$LWDISPLAY']=1
    doc.header['$PDMODE']=0
    doc.header['$LTSCALE']=1.0
    doc.header['$PSLTSCALE']=1
    doc.header['$TILEMODE']=0
    doc.styles.new('CHINESE',dxfattribs={'font':'simhei.ttf','width':0.82})
    doc.header['$TEXTSTYLE']='CHINESE'
    # 自定义毫米标注样式（dimlfac=1.0），避免 EZDXF 默认 100 倍换算导致模型标注失真。
    ds=doc.dimstyles.new('TBEAM_MM')
    ds.dxf.dimlfac=1.0
    ds.dxf.dimtxsty='CHINESE'
    ds.dxf.dimtxt=2.2
    ds.dxf.dimasz=1.5
    ds.dxf.dimexe=1.0
    ds.dxf.dimexo=0.7
    ds.dxf.dimgap=0.55
    ds.dxf.dimdec=1
    ds.dxf.dimzin=8
    ds.dxf.dimdsep=ord('.')
    ds.dxf.dimtad=1
    ds.dxf.dimtih=0
    ds.dxf.dimtoh=0
    ds.dxf.dimclrd=256
    ds.dxf.dimclre=256
    ds.dxf.dimclrt=256
    doc.dimstyles.get('EZDXF').dxf.dimlfac=1.0
    doc.dimstyles.get('EZDXF').dxf.dimdsep=ord('.')
    doc.dimstyles.get('EZDXF').dxf.dimtxsty='CHINESE'
    seen=set()
    for name,col,ltype,lw in LAYER.values():
        if name not in seen:
            seen.add(name)
            doc.layers.add(name,color=col,linetype=ltype,lineweight=lw)
    doc.layouts.rename('Layout1','S-01 A3')
    ly3=doc.layouts.get('S-01 A3')
    ly3.page_setup(size=PLAN_SIZE,margins=(0,0,0,0),units='mm',scale=(1,1),name='ISO_A3')
    ly3.dxf_layout.dxf.taborder=1
    for vp in ly3.query('VIEWPORT'):
        vp.dxf.layer='DEFPOINTS'
    ly1=doc.layouts.new('S-01 A1')
    ly1.page_setup(size=PLAN_A1_SIZE,margins=(0,0,0,0),units='mm',scale=(1,1),name='ISO_A1')
    ly1.dxf_layout.dxf.taborder=2
    for vp in ly1.query('VIEWPORT'):
        vp.dxf.layer='DEFPOINTS'
    return doc,ly3,ly1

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
    def line(self,x1,y1,x2,y2,wt=.2,col=K,dash=(),ly='line',lt=None,ltscale=None):
        if hypot(x2-x1,y2-y1)<.001:return
        p=self.pdf
        p.setStrokeColor(HexColor(col));p.setLineWidth(wt);p.setDash(dash)
        p.line(x1,self.h-y1,x2,self.h-y2)
        if self.lo is not None:
            if lt:
                self.lo.add_line(self.xy((x1,y1)),self.xy((x2,y2)),dxfattribs=attr(ly,wt,lt,ltscale))
            elif dash:
                ltype='CENTER2' if len(dash)>=4 else 'DASHED2'
                self.lo.add_line(self.xy((x1,y1)),self.xy((x2,y2)),dxfattribs=attr(ly,wt,ltype,0.28))
            else:
                self.lo.add_line(self.xy((x1,y1)),self.xy((x2,y2)),dxfattribs=attr(ly,wt))
    def poly(self,pts,wt=.2,col=K,ly='line',close=False,fill=None,dxf_fill=True):
        if len(pts)<2:return
        p=self.pdf; path=p.beginPath();path.moveTo(*self.xy(pts[0]))
        for pt in pts[1:]:path.lineTo(*self.xy(pt))
        if close:path.close()
        p.setLineWidth(max(.01,wt));p.setStrokeColor(HexColor(col));p.setDash([])
        if fill:p.setFillColor(HexColor(fill))
        p.drawPath(path,stroke=int(wt>0),fill=int(bool(fill)))
        if self.lo is not None:
            if wt:self.lo.add_lwpolyline([self.xy(v) for v in pts],close=close,dxfattribs=attr(ly,wt))
            if dxf_fill and fill and fill not in (FILL,WHITE):
                ha=self.lo.add_hatch(color=256,dxfattribs=attr(ly,.13))
                ha.paths.add_polyline_path([self.xy(v) for v in pts],is_closed=True)
    def rect(self,x,y,w,h,wt=.2,col=K,fill=None,ly='line'):
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],wt,col,ly,True,fill)
    def circle(self,x,y,r,wt=.2,col=K,fill=None,ly='line',dxf_fill=True):
        p=self.pdf;p.setLineWidth(max(.01,wt));p.setDash([]);p.setStrokeColor(HexColor(col))
        if fill:p.setFillColor(HexColor(fill))
        p.circle(x,self.h-y,r,stroke=int(wt>0),fill=int(bool(fill)))
        if self.lo is not None:
            if wt:self.lo.add_circle(self.xy((x,y)),r,dxfattribs=attr(ly,wt))
            if dxf_fill and fill and fill not in (WHITE,FILL):
                ha=self.lo.add_hatch(color=256,dxfattribs=attr(ly,.13))
                ha.paths.add_edge_path().add_arc(self.xy((x,y)),r,0,360)
    def text(self,x,y,t,sz=2.8,align='c',col=K,bold=False,angle=0,bg=False,limit=None,ly='text',dxf=True):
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
        if dxf and self.lo is not None:
            v=self.lo.add_text(t,height=sz*.76,rotation=angle,dxfattribs={**attr(ly,.18),'style':'CHINESE','width':.82})
            v.set_placement(self.xy((x,y)),align={'l':TA.MIDDLE_LEFT,'c':TA.MIDDLE_CENTER,'r':TA.MIDDLE_RIGHT}[align])
        return w
    def finish(self):
        self.pdf.showPage();self.pdf.save()
        for x,y,s,sz,l,w,a0 in self.labels:
            if not (0<=x<=self.w and 0<=y<=self.h): raise ValueError((s,x,y))
        print(self.file.name,len(self.labels),'labels')
    def arrow(self,x,y,angle=0,size=1.8,col=MUT,dxf=True):
        ca=cos(radians(angle));sa=sin(radians(angle))
        pts=[(x,y),(x-size*(ca-.16*sa),y-size*(sa+.16*ca)),
             (x-size*(ca+.16*sa),y-size*(sa-.16*ca))]
        p=self.pdf; path=p.beginPath(); path.moveTo(*self.xy(pts[0]))
        for pt in pts[1:]:path.lineTo(*self.xy(pt))
        path.close()
        p.setLineWidth(.06);p.setStrokeColor(HexColor(col));p.setFillColor(HexColor(col));p.setDash([])
        p.drawPath(path,stroke=1,fill=1)
        if dxf and self.lo is not None:
            self.lo.add_solid([self.xy(pts[0]),self.xy(pts[1]),self.xy(pts[2]),self.xy(pts[2])],dxfattribs=attr('dim',.09))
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
    def cad_dx(self,x1,x2,y,ref,txt=None,*,scale=1.0,sz=2.25,ext=True,outside=False,tx=None,ty=None,dec=0,col=AUX,k=1.0):
        """工程黑白水平尺寸标注：PDF 绘矢量尺寸，DXF 写关联 DIMENSION 实体。"""
        span=abs(x2-x1)
        if x1>x2: x1,x2=x2,x1
        p=self.pdf
        if ext:
            sign=1 if y>ref else -1
            for pos in (x1,x2):
                p.setStrokeColor(HexColor(SUB));p.setLineWidth(.13*min(1.3,k));p.setDash([])
                p.line(pos,self.h-(ref+sign*.65*k),pos,self.h-(y+sign*1.1*k))
        p.setStrokeColor(HexColor(SUB));p.setLineWidth(.15*min(1.3,k));p.setDash([])
        if outside or span<4.2*k:
            p.line(x1-2.2*k,self.h-y,x2+2.2*k,self.h-y)
            self.arrow(x1,y,0,1.45*k,SUB,dxf=False)
            self.arrow(x2,y,180,1.45*k,SUB,dxf=False)
        else:
            p.line(x1,self.h-y,x2,self.h-y)
            asz=min(1.8*k,span*.22)
            self.arrow(x1,y,180,asz,SUB,dxf=False)
            self.arrow(x2,y,0,asz,SUB,dxf=False)
        label_txt=f'{span*scale:.{dec}f}' if txt is None else str(txt)
        lx=(x1+x2)/2 if tx is None else tx
        ly_pos=(y-(sz*.66+.22*k)) if ty is None else ty
        self.text(lx,ly_pos,label_txt,sz,'c',col,ly='dim',dxf=False)
        if self.lo is not None:
            ov=dict(dimlfac=float(scale),dimtxt=sz*.76,dimasz=min(1.65*k,max(1.0*k,span*.22)) if not outside else 1.35*k,
                    dimexe=1.0*k,dimexo=.65*k,dimgap=.48*k,dimdec=dec,dimzin=8,dimdsep=ord('.'),dimtad=1,dimtih=0,dimtoh=0)
            kw=dict(base=self.xy(((x1+x2)/2,y)),p1=self.xy((x1,ref)),p2=self.xy((x2,ref)),
                    dimstyle='TBEAM_MM',override=ov,dxfattribs=attr('dim',.15))
            if txt is not None: kw['text']=str(txt)
            if tx is not None or ty is not None: kw['location']=self.xy((lx,ly_pos))
            self.lo.add_linear_dim(**kw).render()
    def cad_dy(self,y1,y2,x,ref,txt=None,*,scale=1.0,sz=2.25,side=-1,ext=True,outside=False,tx=None,ty=None,dec=0,col=AUX,rot=90,k=1.0):
        """工程黑白竖向尺寸标注：PDF 绘矢量尺寸，DXF 写关联 DIMENSION 实体。"""
        if y1>y2: y1,y2=y2,y1
        span=abs(y2-y1)
        p=self.pdf
        if ext:
            sign=1 if x>ref else -1
            for pos in (y1,y2):
                p.setStrokeColor(HexColor(SUB));p.setLineWidth(.13*min(1.3,k));p.setDash([])
                p.line(ref+sign*.65*k,self.h-pos,x+sign*1.1*k,self.h-pos)
        p.setStrokeColor(HexColor(SUB));p.setLineWidth(.15*min(1.3,k));p.setDash([])
        if outside or span<4.2*k:
            p.line(x,self.h-(y1-2.0*k),x,self.h-(y2+2.0*k))
            self.arrow(x,y1,90,1.4*k,SUB,dxf=False)
            self.arrow(x,y2,-90,1.4*k,SUB,dxf=False)
        else:
            p.line(x,self.h-y1,x,self.h-y2)
            asz=min(1.8*k,span*.22)
            self.arrow(x,y1,-90,asz,SUB,dxf=False)
            self.arrow(x,y2,90,asz,SUB,dxf=False)
        label_txt=f'{span*scale:.{dec}f}' if txt is None else str(txt)
        lx=(x+side*(sz*.72+.22*k)) if tx is None else tx
        ly_pos=(y1+y2)/2 if ty is None else ty
        self.text(lx,ly_pos,label_txt,sz,'c',col,angle=rot,ly='dim',dxf=False)
        if self.lo is not None:
            ov=dict(dimlfac=float(scale),dimtxt=sz*.76,dimasz=min(1.65*k,max(1.0*k,span*.22)) if not outside else 1.3*k,
                    dimexe=1.0*k,dimexo=.65*k,dimgap=.48*k,dimdec=dec,dimzin=8,dimdsep=ord('.'),dimtad=1,dimtih=0,dimtoh=0)
            kw=dict(base=self.xy((x,(y1+y2)/2)),p1=self.xy((ref,y1)),p2=self.xy((ref,y2)),angle=90,
                    dimstyle='TBEAM_MM',override=ov,dxfattribs=attr('dim',.15))
            if txt is not None: kw['text']=str(txt)
            if tx is not None or ty is not None: kw['location']=self.xy((lx,ly_pos))
            self.lo.add_linear_dim(**kw).render()
    def lead(self,pt,elbow,x,txt,sz=2.5,align='l',col=K,dot=False,k=1.0):
        ex,ey=elbow;px,py=pt
        self.poly([pt,elbow,(x,ey)],.15*min(1.3,k),col,'dim',dxf_fill=False)
        if dot:
            self.circle(px,py,.35*k,.06,col,col,'dim')
        else:
            self.arrow(px,py,math.degrees(math.atan2(py-ey,px-ex)),1.45*k,col)
        if align=='l': tx=min(ex,x)+.7*k
        elif align=='r': tx=max(ex,x)-.7*k
        else: tx=(ex+x)/2
        self.text(tx,ey-sz*.64,txt,sz,align,col=col,ly='text')
    def heading(self,x,y,num,t,sc=''):
        self.text(x,y,num,3.05,'l',BL,True)
        width=self.text(x+7.5,y,t,3.28,'l',DK,True)
        if sc:self.text(x+7.5+width+3,y,sc,2.52,'l',MUT)
    def view_title(self,xc,y,title,scale_txt='',k=1.0):
        """公路桥梁施工图标准图名：居中图名 + 粗细双下划线 + 比例。"""
        shift=4.5*k if scale_txt else 0
        w=self.text(xc-shift,y,title,3.0*k,'c',INK,True,ly='text')
        x0=xc-shift-w/2-1.0*k
        x1=xc-shift+w/2+1.0*k
        if scale_txt:
            sw=self.text(x1+2.2*k,y+.15*k,scale_txt,2.35*k,'l',AUX,ly='text')
            x1=x1+2.2*k+sw+.6*k
        self.line(x0,y+2.05*k,x1,y+2.05*k,.38*min(1.4,k),INK,ly='text')
        self.line(x0,y+2.75*k,x1,y+2.75*k,.14*min(1.4,k),AUX,ly='text')
    def sym_mark(self,x,y_top,y_bot,k=1.0):
        """GB/T 50001 对称符号：在对称轴上下两端绘平行短细线。"""
        for yy in (y_top,y_bot):
            for dy in (-.6*k,.6*k):
                self.line(x-1.8*k,yy+dy,x+1.8*k,yy+dy,.15*min(1.3,k),AUX,ly='axis')
    def cut_mark(self,x,y_top,y_bot,lbl,direction=1,*,bot_clear=0.0,k=1.0):
        """GB 50162 剖切符号：粗剖切位置线 + 垂直投射方向线 + 编号。"""
        s=1 if direction>=0 else -1
        wt=.55*min(1.35,k)
        # 上部剖切符
        self.line(x,y_top-1.0*k,x,y_top-4.4*k,wt,INK,ly='section')
        self.line(x,y_top-4.4*k,x+s*2.6*k,y_top-4.4*k,wt,INK,ly='section')
        self.text(x+s*4.1*k,y_top-4.4*k,lbl,2.65*k,'c',INK,True,ly='section')
        # 下部剖切符（支座处避开支座三角）
        yb=y_bot+1.0*k+bot_clear
        self.line(x,yb,x,yb+3.4*k,wt,INK,ly='section')
        self.line(x,yb+3.4*k,x+s*2.6*k,yb+3.4*k,wt,INK,ly='section')
        self.text(x+s*4.1*k,yb+3.4*k,lbl,2.65*k,'c',INK,True,ly='section')
    def pin(self,x,y,s=1.,col=K):
        self.poly([(x,y),(x-2.2*s,y+2.9*s),(x+2.2*s,y+2.9*s)],.22,col,'dim',True,WHITE,dxf_fill=False)
        self.line(x-2.8*s,y+3.3*s,x+2.8*s,y+3.3*s,.18,col,ly='dim')
        for j in [-2,-.7,.6,1.9]:self.line(x+j*s,y+3.3*s,x+(j-.85)*s,y+4.1*s,.13,col,ly='dim')
    def cl(self,x,y1,y2,wt=.14,col=MUT):
        self.line(x,y1,x,y2,wt,col,(4,1,.7,1),'axis',lt='CENTER2',ltscale=.28)
    def zigzag(self,x,y1,y2,col=K):
        ym=(y1+y2)/2
        self.poly([(x,y1),(x,ym-2.2),(x+1.1,ym-.85),(x-1.1,ym+.85),(x,ym+2.2),(x,y2)],.20,col,'dim',dxf_fill=False)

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

def plan_half(S,x,y,scale,web=False,*,k=1.0,show_camber=False):
    """S-01 专用半跨纵图（左半跨，右半对称）：纯黑白工程线宽分级，国标对称符号，零 WIPEOUT。"""
    def xy(pt):return (x+pt[0]/scale,y+pt[1]/scale)
    xm=x+H/scale; xe=x-a/scale; yb=y+h/scale
    wt_k=min(1.4,k)
    # 混凝土轮廓（中粗实线）、翼板外缘投影（细实线）、翼板根部投影（虚线）
    S.poly([(xm,y),(xe,y),(xe,yb),(xm,yb)],.35*wt_k,INK,'conc')
    S.line(xe,y+geo.edge/scale,xm,y+geo.edge/scale,.16*wt_k,AUX,ly='conc')
    S.line(xe,y+geo.root/scale,xm,y+geo.root/scale,.14*wt_k,SUB,(2.4*k,1.2*k),'hidden',lt='DASHED2',ltscale=.25*k)
    # 支座中心线、跨中对称轴（含国标对称符号）及梁水平中轴线
    S.cl(x,y-2.0*k,yb+4.2*k,.14*wt_k,SUB)
    S.cl(xm,y-2.8*k,yb+3.2*k,.14*wt_k,SUB)
    S.sym_mark(xm,y-1.6*k,yb+1.6*k,k=k)
    S.line(xe,y+h/(2*scale),xm,y+h/(2*scale),.12*wt_k,FINE,(4.5*k,1.0*k,.6*k,1.0*k),'axis',lt='CENTER2',ltscale=.28*k)
    if web:
        for v in stirrups:
            if v<=H+1e-6:
                S.line(x+v/scale,y+(top-stR)/scale,x+v/scale,y+(bottom+stR)/scale,.12*wt_k,FINE,ly='stirrup')
        for Y in waist_y:
            m=y+Y/scale
            S.line(xe+bar.first/scale,m,xm,m,.11*wt_k,FINE,ly='mesh')
        for Y in extra_y:
            m=y+Y/scale
            S.line(xe+bar.first/scale,m,x+extra_end/scale,m,.20*wt_k,SUB,ly='mesh')
        S.line(xe+bar.first/scale,y+bar.wing_long/scale,xm,y+bar.wing_long/scale,.14*wt_k,AUX,ly='mesh')
        for station in bar.wing_stations:
            if station-a>H:break
            S.circle(x+(station-a)/scale,y+bar.wing_top/scale,.11*k,.08,SUB,SUB,'mesh')
        if show_camber:
            # A1 大图在纵剖面下部清晰叠加预拱度二次抛物线示意（竖向放大 5 倍，文字注于图名旁避免压箍筋线）
            cam_y=yb-7.5*k
            cam_pts=[(x+u/scale,cam_y-deform['adopt']*shape(u)*5.0/scale) for u in range(0,int(H)+1,100)]
            S.poly(cam_pts,.24*wt_k,SUB,'hidden',dxf_fill=False)
    # 受力主筋与架立筋（粗实线）
    S.line(xe+bar.first/scale,y+top/scale,xm,y+top/scale,.34*wt_k,INK,ly='rebar')
    for R in (r1,r2):
        S.poly([xy(p) for p in straightmain(R)],(.42 if web else .46)*wt_k,INK,'rebar',dxf_fill=False)
    # 弯起主筋与焊接斜筋（斜段编号偏移至斜线外侧，不遮挡钢筋线，无需 WIPEOUT）
    label_cfg={
        7:(920,-1.7,1.7),
        3:(580,1.65,-1.65),
        4:(760,-1.7,1.7),
        5:(760,-1.7,1.7),
        8:(820,-1.7,1.7),
        6:(760,1.65,-1.65),
    }
    for i in bends:
        wt=((.40 if web else .46) if i.layer else (.28 if web else .32))*wt_k
        col=INK if i.layer else AUX
        S.poly([xy(p) for p in profile(i)],wt,col,'rebar' if i.layer else 'slant',dxf_fill=False)
        if not web:
            ny,ox,oy=label_cfg.get(i.no,(750,-1.7,1.7))
            nx=i.up+ny-i.ytop
            S.text(x+nx/scale+ox*k,y+ny/scale+oy*k,'2'+i.id,2.25*k,'c',col,True,angle=-45,ly='barref')
            # 弯折焊接处短横线表示双面侧焊
            for X,Y,sign in [(i.up-i.cut,i.ytop,-1),(i.tang,i.y,1)]:
                for j in range(4):
                    xx=x+(X+sign*((j+.5)/4)*i.diameter*coef.weld_factor)/scale
                    S.line(xx,y+Y/scale-.42*k,xx,y+Y/scale+.42*k,.14*wt_k,col,ly='rebar')
    S.pin(x,yb,.74*k,INK)
    return xm

def eng_table(S,x,y,widths,heights,rows,align=None,font=2.25,k=1.0):
    """纯黑白工程钢筋明细表：外框中粗线，表头底线次粗，内分隔细线。"""
    W=sum(widths);T=sum(heights);yc=y
    wt_k=min(1.4,k)
    S.rect(x,y,W,T,.35*wt_k,INK,ly='table')
    for j,(r,hh) in enumerate(zip(rows,heights)):
        xx=x
        if len(r)==1:
            # 合并通栏汇总行
            S.text(x+1.8*k,yc+hh/2,r[0],font+.05*k,'l',INK,bold=True,limit=W-3.6*k,ly='table')
        else:
            for k_c,(txt,ww) in enumerate(zip(r,widths)):
                if k_c:S.line(xx,yc,xx,yc+hh,.13*wt_k,SUB,ly='table')
                alg='c' if (j==0 or not align) else align[k_c]
                tc=xx+{'c':ww/2,'l':1.2*k,'r':ww-1.2*k}[alg]
                S.text(tc,yc+hh/2,txt,font,alg,INK,bold=(j==0),limit=ww-(1.2 if alg=='c' else 1.8)*k,ly='table')
                xx+=ww
        yc+=hh
        if j<len(rows)-1:
            strong=(j==0 or len(rows[j+1])==1)
            S.line(x,yc,x+W,yc,(.26 if strong else .13)*wt_k,INK if strong else SUB,ly='table')

def sectionview(S,x,y,u,scale=50,notes=True,*,show_height=False,show_flange=False,k=1.0):
    """主梁横断面配筋图：按标准比例 1:50（A3）或 1:25（A1）绘制，与左侧纵剖面严格高平齐。"""
    def mmxy(p):return x+p[0]/scale,y+p[1]/scale
    wt_k=min(1.4,k)
    bw_h=bi/(2*scale); wb_h=b/(2*scale); bh=h/scale
    S.poly([mmxy(v) for v in Tshape()],.34*wt_k,INK,'section',True,dxf_fill=False)
    S.poly([mmxy(v) for v in hoop()],.18*wt_k,AUX,'stirrup',dxf_fill=False)
    S.line(x-(bi/2-bar.first)/scale,y+bar.wing_top/scale,x+(bi/2-bar.first)/scale,y+bar.wing_top/scale,.15*wt_k,SUB,ly='mesh')
    for zz,yy,dia,num in getsection(u):
        r=max(dia*.5/scale,.14*k)
        S.circle(*mmxy((zz,yy)),r,.06,INK,INK,'rebar' if dia>=20 else 'mesh')
    if notes:
        # 翼板总宽 2100、腹板宽 200（真实关联标注）
        S.cad_dx(x-bw_h,x+bw_h,y-3.4*k,y,str(bi),scale=scale,sz=2.2*k,k=k)
        S.cad_dx(x-wb_h,x+wb_h,y+bh+2.3*k,y+bh,str(b),scale=scale,sz=2.2*k,outside=True,
                 tx=x,ty=y+bh+4.7*k,k=k)
        if show_height:
            # 梁高 1500 引出在左侧翼板外侧，绝不穿过翼板！
            hx=x-bw_h-3.4*k
            S.line(x-bw_h-.65*k,y,hx-1.1*k,y,.13*wt_k,SUB,ly='dim')
            S.line(x-wb_h-.65*k,y+bh,hx-1.1*k,y+bh,.13*wt_k,SUB,ly='dim')
            S.cad_dy(y,y+bh,hx,x-bw_h,str(h),scale=scale,sz=2.25*k,side=-1,ext=False,k=k)
        if show_flange:
            # 翼板外缘厚 80 与根部厚 160 引出在右侧翼板外侧，绝不穿过截面实体！
            rx=x+bw_h
            fx1=rx+2.8*k
            S.line(rx+.65*k,y,fx1+5.8*k,y,.13*wt_k,SUB,ly='dim')
            S.line(rx+.65*k,y+geo.edge/scale,fx1+1.1*k,y+geo.edge/scale,.13*wt_k,SUB,ly='dim')
            S.cad_dy(y,y+geo.edge/scale,fx1,rx,str(geo.edge),scale=scale,sz=2.0*k,side=1,ext=False,outside=True,
                     tx=fx1+1.5*k,ty=y-2.3*k,rot=0,k=k)
            fx2=rx+7.6*k
            S.line(x+wb_h+.65*k,y+geo.root/scale,fx2+1.1*k,y+geo.root/scale,.13*wt_k,SUB,ly='dim')
            S.cad_dy(y,y+geo.root/scale,fx2,rx,str(geo.root),scale=scale,sz=2.0*k,side=1,ext=False,outside=True,
                     tx=fx2-.4*k,ty=y+geo.root/scale+3.6*k,rot=0,k=k)
        lsz=2.1*k
        if u==0:
            S.lead((x-half_tie/scale,y+520/scale),(x-0.34*bw_h,y+0.32*bh),x-0.88*bw_h,'N10',lsz,'l',AUX,k=k)
            S.lead((x-bar.side_z/scale,y+extra_y[-1]/scale),(x-0.36*bw_h,y+0.64*bh),x-0.88*bw_h,'N14',lsz,'l',AUX,k=k)
            S.lead((x-z/scale,y+(h-rise[0])/scale),(x-0.30*bw_h,y+0.90*bh),x-0.92*bw_h,'N1、N2',lsz,'l',AUX,k=k)
            S.lead((x+z/scale,y+top/scale),(x+0.44*bw_h,y+0.28*bh),x+0.94*bw_h,'N9、N7',lsz,'r',AUX,k=k)
        if u==H/2:
            y_n6=primary[-1].ytop+(H/2-primary[-1].up)
            S.lead((x-z/scale,y+y_n6/scale),(x-0.36*bw_h,y+0.36*bh),x-0.96*bw_h,'2N6 斜段',lsz,'l',AUX,k=k)
            S.lead((x-bar.side_z/scale,y+waist_y[4]/scale),(x-0.38*bw_h,y+0.78*bh),x-0.92*bw_h,'N11',lsz,'l',AUX,k=k)
        if u==H:
            S.lead((x-0.65*bw_h,y+bar.wing_top/scale),(x-0.65*bw_h,y+0.28*bh),x-0.14*bw_h,'N12、N13',lsz,'l',AUX,k=k)
            S.lead((x-z/scale,y+(h-rise[2])/scale),(x-0.34*bw_h,y+0.80*bh),x-0.92*bw_h,'N1~N6',lsz,'l',AUX,k=k)

def hoop_bottom(depth):
    return ([(-half_tie,h-depth)]+seq(-z,bottom,stR,180,90)+
            seq(z,bottom,stR,90,0)+[(half_tie,h-depth)])

def lowerdetail(S,x,y,k_layers,*,show_layers=False,show_stirrup_note=False,ht=22.0,k=1.0):
    """下缘钢筋排列局部详图 1:10（y 为梁底面）：实尺外径与箍筋线宽，补齐 56|88|56、200、50、层距 31.6 及编号。"""
    sc=10.0
    w=b/(2*sc)
    wt_k=min(1.25,k)
    S.poly([(x-w,y-ht),(x-w,y),(x+w,y),(x+w,y-ht)],.32*wt_k,INK,'section',dxf_fill=False)
    # 顶部折断线（标准工程折断符）
    S.poly([(x-w-.8,y-ht),(x-2.0,y-ht),(x-.8,y-ht-1.1),(x+.8,y-ht+1.1),(x+2.0,y-ht),(x+w+.8,y-ht)],.15*wt_k,SUB,'dim',dxf_fill=False)
    S.poly([(x+xx/sc,y+(yy-h)/sc) for xx,yy in hoop_bottom(ht*sc - bar.dt/2)],bar.dt/sc,AUX,'stirrup',dxf_fill=False)
    for sign in (-1,1):
        S.circle(x+sign*bar.side_z/sc,y-(h-waist_y[-1])/sc,bar.dw/(2*sc)-.03,.08,INK,INK,'mesh')
        for j in range(k_layers):
            S.circle(x+sign*z/sc,y-rise[j]/sc,bar.do/(2*sc)-.03,.08,INK,INK,'rebar')
    # 闭合横向尺寸链：56 | 88 | 56 及总宽 200
    side_m=b/2-z
    dsz=1.95*k
    S.cad_dx(x-w,x-z/sc,y+3.2*k,y,f'{side_m:g}',scale=sc,sz=dsz,k=min(1.15,k))
    S.cad_dx(x-z/sc,x+z/sc,y+3.2*k,y-bar.a1/sc,f'{2*z:g}',scale=sc,sz=dsz,k=min(1.15,k))
    S.cad_dx(x+z/sc,x+w,y+3.2*k,y,f'{side_m:g}',scale=sc,sz=dsz,k=min(1.15,k))
    S.cad_dx(x-w,x+w,y+7.2*k,y,str(b),scale=sc,sz=2.05*k,k=min(1.15,k))
    # 底层主筋中心距底 50
    S.cad_dy(y-bar.a1/sc,y,x+w+2.8*k,x+z/sc,f'{bar.a1:g}',scale=sc,sz=2.0*k,side=1,k=min(1.15,k))
    if show_stirrup_note:
        S.text(x-w-4.2*k,y-14.2,f'N10 φ{bar.dt:g}',1.9*k,'r',AUX,ly='text')
        S.line(x-half_tie/sc-.4,y-14.2,x-w-3.7*k,y-14.2,.13*wt_k,SUB,ly='dim')
    if show_layers:
        # 跨中详图补充层距 31.6 及 N1~N6、N11 标注
        S.cad_dy(y-rise[k_layers-1]/sc,y-rise[0]/sc,x-w-2.8*k,x-z/sc,f'{k_layers-1}×{bar.do:g}',scale=sc,sz=1.9*k,side=-1,k=min(1.15,k))
        S.text(x+w+5.4*k,y-13.2,f'N1~N{k_layers}',1.95*k,'l',AUX,ly='text')
        S.line(x+z/sc+1.6,y-rise[3]/sc,x+w+5.0*k,y-13.2,.13*wt_k,SUB,ly='dim')
        S.text(x+w+5.4*k,y-19.6,f'N11 φ{bar.dw:g}',1.9*k,'l',AUX,ly='text')
        S.line(x+bar.side_z/sc+.3,y-(h-waist_y[-1])/sc,x+w+5.0*k,y-19.6,.13*wt_k,SUB,ly='dim')

def end_anchor_detail_a1(S,x0,y0,sc=10.0):
    """A1 专用 1:10 梁端支座锚固局部详图（竖向截断，纯工程黑白线宽，按真实外包直径绘制，零 WIPEOUT）。"""
    # 显示范围 u ∈ [-180, 520]（宽 70 mm）；上段 y ∈ [0, 220]（22 mm）+ 截断带（7 mm）+ 下段 y ∈ [1280, 1500]（22 mm），总高 51 mm。
    x_sup=x0+a/sc
    x_end=x0
    x_cut=x_sup+520.0/sc
    top_h=220.0/sc; gap_h=7.0; bot_h=220.0/sc
    y_b0=y0+top_h+gap_h
    y_bot=y_b0+bot_h
    def X(u): return x_sup+u/sc
    def Y(yy): return y0+yy/sc if yy<=250 else y_bot-(h-yy)/sc
    def bar_band(pts,od,wt=.26,ly='rebar'):
        """纯黑白工程双线钢筋画法（真实外径轮廓 + CENTER2 中心线），无色块无遮罩，CAD 同样完全可编辑。"""
        half_r=od/(2*sc)
        if len(pts)==2:
            (x1,y1),(x2,y2)=pts
            Lseg=hypot(x2-x1,y2-y1)
            nx,ny=-(y2-y1)/Lseg*half_r,(x2-x1)/Lseg*half_r
            for sgn in (-1,1):
                S.line(x1+sgn*nx,y1+sgn*ny,x2+sgn*nx,y2+sgn*ny,wt,INK,ly=ly)
            S.line(x1+nx,y1+ny,x1-nx,y1-ny,wt,INK,ly=ly)
            S.line(x1,y1,x2,y2,.12,FINE,(2.5,.8,.5,.8),'axis',lt='CENTER2',ltscale=.22)
        else:
            S.poly(pts,wt,INK,ly,dxf_fill=False)

    # 混凝土外框（顶部、左侧、底部）与右侧、中部折断线
    S.poly([(x_cut,y0),(x_end,y0),(x_end,y0+top_h)],.40,INK,'conc',dxf_fill=False)
    S.poly([(x_end,y_b0),(x_end,y_bot),(x_cut,y_bot)],.40,INK,'conc',dxf_fill=False)
    S.line(x_end,Y(geo.edge),x_cut,Y(geo.edge),.18,AUX,ly='conc')
    S.line(x_end,Y(geo.root),x_cut,Y(geo.root),.15,SUB,(2.6,1.2),'hidden',lt='DASHED2',ltscale=.26)
    # 竖向截断双折断线（x_end-2 .. x_cut+2）
    for yb_z in (y0+top_h,y_b0):
        xm_z=(x_end+x_cut)/2
        S.poly([(x_end-2.0,yb_z),(xm_z-3.5,yb_z),(xm_z-1.5,yb_z-1.4),(xm_z+1.5,yb_z+1.4),(xm_z+3.5,yb_z),(x_cut+2.0,yb_z)],
               .16,SUB,'dim',dxf_fill=False)
    # 右侧竖向截断线
    for ya,yb_s in ((y0-1.5,y0+top_h),(y_b0,y_bot+1.5)):
        ym_s=(ya+yb_s)/2
        S.poly([(x_cut,ya),(x_cut,ym_s-2.4),(x_cut+1.2,ym_s-.9),(x_cut-1.2,ym_s+.9),(x_cut,ym_s+2.4),(x_cut,yb_s)],
               .16,SUB,'dim',dxf_fill=False)
    # 支座中心线与支座符号
    S.cl(x_sup,y0-3.0,y_bot+5.0,.15,SUB)
    S.pin(x_sup,y_bot,.95,INK)
    # 首道箍筋 N10（u = -150，距梁端 30 mm）
    x_st=X(left_bar)
    S.line(x_st,Y(top-stR),x_st,y0+top_h,.24,AUX,ly='stirrup')
    S.line(x_st,y_b0,x_st,Y(bottom+stR),.24,AUX,ly='stirrup')
    # N9 架立筋（顶部通长，实外径 od9）
    bar_band([(X(left_bar),Y(top)),(x_cut,Y(top))],bar.od9,.24,'rebar')
    # N3 上直段端头（u = 49.02 起至右边界，实外径 do）
    n3=primary[0]
    bar_band([(X(n3.start),Y(n3.ytop)),(x_cut,Y(n3.ytop))],bar.do,.28,'rebar')
    # N1、N2 两端 90° 同心上弯（上段竖肢 + 下段 90° 同心弯弧与底直段）
    for rr,lbl_no in ((r1,1),(r2,2)):
        xu=X(endxc-rr)
        S.line(xu,Y(endtop),xu,y0+top_h,.44,INK,ly='rebar')
        pts_b=[(xu,y_b0)]+[(X(px),Y(py)) for px,py in seq(endxc,endyc,rr,180,90,20)]+[(x_cut,Y(endyc+rr))]
        S.poly(pts_b,.44,INK,'rebar',dxf_fill=False)
    # N7 内侧焊接斜筋（上直段 120 + R63 弯弧 + 斜段至上段底缘）
    n7=extras[0]
    n7_pts=[(X(px),Y(py)) for px,py in profile(n7)[:26]]+[(X(n7.up+(218-n7.ytop)),Y(218))]
    S.poly(n7_pts,.34,AUX,'slant',dxf_fill=False)
    # 关联标注：首箍 30、支座外伸 180、N3 端头 49.02
    S.cad_dx(x_end,x_sup,y0-6.2,y0,f'{a:g}',scale=sc,sz=2.4,k=1.1)
    S.cad_dx(x_end,x_st,y_bot+5.6,y_bot,f'{bar.first:g}',scale=sc,sz=2.2,outside=True,tx=x_end-4.2,ty=y_bot+4.0,k=1.05)
    S.cad_dx(x_sup,X(n3.start),y0-6.2,y0,f'{n3.start:.2f}',scale=sc,sz=2.2,outside=True,tx=X(n3.start)+6.4,ty=y0-7.7,k=1.05)
    # 清晰的右侧及内部工程引出标注
    tx_r=x_cut+6.0
    S.lead((X(220),Y(top)),(x_cut+2.5,y0+4.2),tx_r+26.0,f'N9  {spec(9)} 架立筋',2.45,'l',INK,k=1.1)
    S.lead((X(240),Y(n3.ytop)),(x_cut+2.5,y0+11.5),tx_r+38.0,f'N3 端头（距支座 {n3.start:.2f}）',2.45,'l',INK,k=1.1)
    S.lead((X(95),Y(n7.ytop+95)),(x_cut+2.5,y0+19.5),tx_r+40.0,f'N7 内侧 2Φ{n7.diameter:g} R{n7.R:g} 上直{n7.legs:g}',2.45,'l',AUX,k=1.1)
    S.lead((X(endxc-r2),y_b0+6.0),(x_cut+2.5,y_b0+4.0),tx_r+38.0,f'N2 / N1 同心上弯 R{r2:g} / R{r1:g}',2.45,'l',INK,k=1.1)
    S.lead((X(260),Y(h-rise[1])),(x_cut+2.5,y_b0+12.2),tx_r+34.0,f'N1、N2 切点支座外 {-endxc:g}',2.45,'l',AUX,k=1.1)
    S.lead((x_st,y_b0+15.5),(x_cut+2.5,y_b0+20.2),tx_r+32.0,f'首箍 N10（距端 {bar.first:g}）',2.45,'l',AUX,k=1.1)
    S.text(x_end-4.2,y0+11.0,'梁端',2.35,'c',SUB,angle=90,ly='text')
    S.view_title((x_end+x_cut+42.0)/2,y_bot+12.5,'梁端支座锚固局部详图（竖向截断）','1:10',k=1.1)

def draw_straight_list(S,x0,y0,dy,bx_off,bar_w,desc_w,font=1.88,k=1.0):
    """绘 N9、N11、N12、N13、N14 直筋独立大样及下料长标注。"""
    spacing=waist_y[2]-waist_y[1]
    waist_note=locations(waist_y)
    if all(math.isclose(v-u,spacing) for u,v in zip(waist_y[1:-2],waist_y[2:-1])):
        waist_note=f'{locations(waist_y[:2])}~{waist_y[-2]:g}@{spacing:g}、{waist_y[-1]:g}'
    straight_info={
        9:f'架立，顶距{top:g}',
        11:f'肋侧，顶距{waist_note}',
        12:f'翼横，端{bar.wing_first:g}起@{bar.wing_pitch}',
        13:f'翼纵，±({bar.wing_z[0]:g}+{bar.long_pitch}i)',
        14:f'端侧，顶距{locations(extra_y)}',
    }
    wt_k=min(1.4,k)
    for j,(no,desc) in enumerate(straight_info.items()):
        yy=y0+j*dy
        r_st=steel[no-1]
        S.text(x0,yy,f'N{no} {spec(no)}',font,'l',INK,True,ly='text')
        bx0=x0+bx_off; bx1=bx0+bar_w
        S.line(bx0,yy+.8*k,bx1,yy+.8*k,.34*wt_k,INK,ly='rebar' if no==9 else 'mesh')
        S.line(bx0,yy+.1*k,bx0,yy+1.5*k,.14*wt_k,INK,ly='dim')
        S.line(bx1,yy+.1*k,bx1,yy+1.5*k,.14*wt_k,INK,ly='dim')
        S.text((bx0+bx1)/2,yy-1.15*k,f'{r_st["length"]:.0f}',font*.94,'c',AUX,ly='dim')
        S.text(bx1+1.5*k,yy,desc,font*.96,'l',AUX,limit=desc_w,ly='text')

def draw_aligned_details(S,x_sup,x_mid,sc,cfg,*,k=1.0):
    """按真实比例 1:sc（A3 为 1:50，A1 为 1:25）严格与上方纵图“长对正”展开 N1～N8 钢筋大样！"""
    wt_k=min(1.4,k)
    # 跨中公共对称轴贯穿 N6～N1，与上方纵剖面及骨架图跨中线同轴对齐
    S.cl(x_mid,cfg['sym_y0'],cfg['sym_y1'],.14*wt_k,SUB)
    S.sym_mark(x_mid,cfg['sym_y0']+1.4*k,cfg['sym_y1']-1.4*k,k=k)
    # 右上空白区（N6 底直段正上方）标注弯起主筋通用说明
    nx_note,ny_note=cfg['note_xy']
    S.text(nx_note,ny_note,f'N3~N6 弯起主筋（每号2根，左右对称，弯弧 R{primary[0].R:g}）',2.05*k,'l',INK,True,ly='text')
    S.text(nx_note,ny_note+3.9*k,f'上直 {bar.tail:g}（{coef.top_leg:g}d），焊N9每面 {d*coef.weld_factor:g}；底直段取两切点间距',1.92*k,'l',SUB,ly='text')
    S.text(nx_note,ny_note+7.6*k,f'N3 上端距支座中心 {primary[0].start:.2f}（向跨中）；N1~N8 均按 1:{sc:g} 长对正',1.92*k,'l',SUB,ly='text')

    # 1) N6 -> N5 -> N4 -> N3 按真实 1:sc 阶梯展开（右端齐平于公共跨中对称轴 x_mid）
    for i,yt in zip(reversed(primary),cfg['main_ys']):
        pts=[(x_sup+px/sc,yt+(py-i.ytop)/sc) for px,py in profile(i)]
        S.poly(pts,.44*wt_k,INK,'rebar',dxf_fill=False)
        xt0=x_sup+i.start/sc; xt1=x_sup+(i.up-i.cut)/sc
        xb=x_sup+i.low/sc; yb_bar=yt+(i.y-i.ytop)/sc
        # 上直段 280 标注（A1 用关联 DIMENSION，A3 用精简尺寸线防 5.6mm 过挤）
        if cfg['assoc_legs']:
            S.cad_dx(xt0,xt1,yt-3.2*k,yt,f'{bar.tail:g}',scale=sc,sz=1.95*k,outside=True,
                     tx=(xt0+xt1)/2,ty=yt-5.0*k,k=k*.9)
        else:
            S.line(xt0,yt-.4,xt0,yt-2.2,.12,SUB,ly='dim')
            S.line(xt1,yt-.4,xt1,yt-2.2,.12,SUB,ly='dim')
            S.line(xt0,yt-1.6,xt1,yt-1.6,.13,SUB,ly='dim')
            S.text((xt0+xt1)/2,yt-2.8,f'{bar.tail:g}',1.82,'c',AUX,ly='dim')
        # 135° 内角弧标注
        S.poly(seq(xb,yb_bar,3.4*k,225,360,12),.13*wt_k,SUB,'dim',dxf_fill=False)
        S.text(xb+1.8*k,yb_bar-3.4*k,'135°',1.8*k,'l',AUX,ly='dim')
        # 斜段平行标注：编号 + 斜直段长
        mx=x_sup+(i.up+i.low)/(2*sc); my=yt+(i.y-i.ytop)/(2*sc)
        S.text(mx-1.75*k,my+1.55*k,f'2{i.id}',2.1*k,'c',INK,True,angle=-45,ly='barref')
        S.text(mx+1.65*k,my-1.45*k,f'{i.oblique:.1f}',1.9*k,'c',AUX,angle=-45,ly='dim')
        # 底部直段 + 上下折点 u + 单根全长 L
        mid_bot=(xb+x_mid)/2+2.0*k
        S.text(mid_bot,yb_bar-2.0*k,f'底直 {i.straight:.1f}   (u={i.up:.1f} / {i.low:.0f})   L={i.length:.0f}',
               1.98*k,'c',INK,limit=x_mid-xb-8.0*k,ly='dim')

    # 2) N7、N8 焊接斜筋按真实 1:sc 与上方骨架严格长对正！
    for i,yt_e,tx_off,side_lbl in zip(extras,cfg['extra_ys'],cfg['extra_tx'],cfg['extra_side']):
        pts=[(x_sup+px/sc,yt_e+(py-i.ytop)/sc) for px,py in profile(i)]
        S.poly(pts,.36*wt_k,INK,'slant',dxf_fill=False)
        xt0=x_sup+i.start/sc; xt1=x_sup+(i.up-i.cut)/sc
        xb=x_sup+i.low/sc; xstop=x_sup+i.stop/sc; ybb=yt_e+(i.y-i.ytop)/sc
        S.text((xt0+xt1)/2,yt_e-1.9*k,f'{i.legs:g}',1.82*k,'c',AUX,ly='dim')
        S.text((xb+xstop)/2,ybb+2.0*k,f'{i.straight:g}',1.82*k,'c',AUX,ly='dim')
        mx=x_sup+(i.up+i.low)/(2*sc); my=yt_e+(i.y-i.ytop)/(2*sc)
        S.text(mx-1.6*k,my+1.4*k,f'{i.oblique:.1f}',1.8*k,'c',AUX,angle=-45,ly='dim')
        S.poly(seq(xb,ybb,2.8*k,225,360,10),.12*wt_k,SUB,'dim',dxf_fill=False)
        S.text(xb+1.5*k,ybb-2.8*k,'135°',1.72*k,'l',AUX,ly='dim')
        tx=tx_off; alg=side_lbl
        lines_e=[
            (f'{i.id}  {spec(i.no)}  R{i.R:g}  L={i.length:.1f}',True,INK),
            (f'u={i.up:g} / {i.low:.1f}，距轴 {bar.z7 if i.no==7 else zaux:g}',False,AUX),
            (f'顶距 {i.ytop:.1f} / {i.y:.1f}，焊每面 {i.diameter*coef.weld_factor:g}',False,SUB),
            ('上焊N9，下焊'+('N2' if i.no==7 else 'N5')+'内侧',False,SUB),
        ]
        for jj,(txt_e,bld_e,col_e) in enumerate(lines_e):
            S.text(tx,yt_e+cfg.get('extra_y0',1.2*k)+jj*cfg.get('extra_dy',3.9*k),
                   txt_e,(1.95 if jj==0 else 1.82)*k,alg,col_e,bld_e,limit=cfg['extra_lim'],ly='text')

    # 3) N2、N1 通长主筋按真实 1:sc 半跨对称展开（90° 同心上弯，右端齐平 x_mid）
    for (no,rr,y_top_s,dim_x) in cfg['straight_mains']:
        row_s=steel[no-1]
        pts=[(x_sup+px/sc,y_top_s+(py-endtop)/sc) for px,py in straightmain(rr)]
        S.poly(pts,.46*wt_k,INK,'rebar',dxf_fill=False)
        x_v=x_sup+(endxc-rr)/sc
        y_b=y_top_s+(endyc+rr-endtop)/sc
        y_arc_top=y_top_s+(endyc-endtop)/sc
        # 左侧竖直段 1252.6 关联竖向标注（N2 靠外、N1 稍错开或同轴）
        if dim_x is not None:
            S.cad_dy(y_top_s,y_arc_top,dim_x,x_v,f'{bar.endleg:g}',scale=sc,sz=1.95*k,side=-1,dec=1,k=k*.92)
        S.text((x_v+x_mid)/2+3.0*k,y_b-2.2*k,
               f'2{row_s["id"]}  Φ{d:g}   R{rr:g}   底直 {bar.zerox:g}（半长 {bar.zerox/2:g}）   L={row_s["length"]:.1f}（切点支座外{-endxc:g}，两端90°上弯接N9）',
               1.95*k,'c',INK,limit=x_mid-x_v-10.0*k,ly='text')

def build_notes(unified_scale_txt):
    return [
        f'本图主体视图（模板与纵剖面、弯起骨架、N1~N8 大样及三处横断面）统一按 {unified_scale_txt} 比例“长对正、高平齐”绘制；尺寸除注明外均以毫米（mm）计；预制内梁，Ⅱ类环境，100年，安全等级二级。',
        f'主梁采用 {info.concrete} 混凝土；钢筋 Φ 为 {HR}，φ 为 {HP}；主筋采用焊接钢筋骨架。',
        f"最外层净保护层不小于 {load.cover_min:g}；主筋两列中心距 {2*z:g}，层距 {bar.do:g}，N1中心距底 {bar.a1:g}（箍底净保护层 {data['保护层与净距']['bottom']:.1f}）。",
        f'N11、N14 置于箍筋外侧（距肋轴 {bar.side_z:g}，距梁端 {bar.first:g} 起）；N12、N13 距梁顶 {bar.wing_top:g}、{bar.wing_long:g}，均为构造筋。',
        f'弯折处双面侧焊，每面 {coef.weld_factor:g}d（d为斜筋直径）；纵筋间短焊缝 {coef.weld_short_factor:g}d（单面加倍）；异径侧焊工艺另核。',
        '纵向接长优先闪光对焊并避开高应力区；35d 且不小于 500 区段内受拉接头截面面积 ≤50%。',
        f'N1、N2 伸过支座上弯；N3 上端距支座中心 {primary[0].start:.2f}（向跨中），N7 上直 {extras[0].legs:g}；两端对称，严禁浮筋。',
        f'起吊按距两端 {hoist.lift:g} 对称吊点验算整体受力，达设计强度后起吊，支点预拱为零；题设 {info.concrete} 及翼缘端厚 {geo.edge} 与规范差异详计算书第 8.2 节（本图仅供课设）。',
    ]

def steel_table_rows():
    t_rows=[['编号','部位','级别','直径','根数','单长','总长','单位重','总质量']]
    for r in steel:
        t_rows.append([r['id'],r['name'],r['mat'],str(r['d']),str(r['num']),
                       f"{r['length']/1000:.3f}",f"{r['lm']:.3f}",f"{r['unit']:.4f}",f"{r['kg']:.2f}"])
    t_rows.append([f'分级小计：{HR}  {mass[HR]:.2f} kg　　{HP}  {mass[HP]:.2f} kg'])
    t_rows.append([f'一片主梁钢筋合计：{total:.2f} kg　　{info.concrete} 混凝土净量：{vol:.5f} m³'])
    return t_rows

def paper_a3(lo):
    """S-01 A3（420 × 297 mm）：左半跨主体统一 1:50（长对正 + 高平齐）+ 1:10 下缘局部详图。"""
    S=Sheet(OUT/PLAN,*PLAN_SIZE,'S-01  '+drawing_title+'（A3）',lo)
    # 严格按 GB 50162 / GB/T 50001 A3（3 号图幅）：外图幅 420×297，内图框左装订边 25、上右下各 5。
    S.rect(.15,.15,PLAN_SIZE[0]-.3,PLAN_SIZE[1]-.3,.14,SUB,ly='border')
    S.rect(25,5,390,287,.70,INK,ly='border')

    # ==================== 1. 主梁模板及纵剖面配筋图（左半跨，右半对称） 1:50 ====================
    sc=50.0
    x_end=39.0; x_sup=x_end+a/sc; y1=25.0
    xm1=plan_half(S,x_sup,y1,sc,web=True)
    # 规范剖切符号 1-1（支座）、2-2（四分点）、3-3（跨中）
    S.cut_mark(x_sup,y1,y1+h/sc,'1',1,bot_clear=2.2)
    S.cut_mark(x_sup+H/(2*sc),y1,y1+h/sc,'2',1)
    S.cut_mark(xm1,y1,y1+h/sc,'3',-1)
    # 顶部钢筋引出标注（位于梁顶与顶部尺寸链之间，互不干涉）
    S.lead((x_sup+900/sc,y1+top/sc),(x_sup+650/sc,y1-4.2),x_sup+1900/sc,f'2N9 Φ{d9:g}架立',1.95,'l',AUX)
    S.lead((x_sup+1850/sc,y1+extra_y[0]/sc),(x_sup+2250/sc,y1-4.2),x_sup+3550/sc,f'N14 每侧加{len(extra_y)}φ{bar.dw:g}',1.95,'l',AUX)
    S.lead((x_sup+3700/sc,y1+420/sc),(x_sup+3900/sc,y1-4.2),x_sup+4680/sc,f'N10 φ{bar.dt:g}U箍',1.95,'l',AUX)
    S.lead((x_sup+5650/sc,y1+waist_y[0]/sc),(x_sup+5500/sc,y1-4.2),x_sup+7050/sc,f'N11 每侧{len(waist_y)}φ{bar.dw:g}通长',1.95,'l',AUX)
    S.lead((x_sup+7500/sc,y1+bar.wing_top/sc),(x_sup+7350/sc,y1-4.2),x_sup+9350/sc,
           f'N12 Φ{bar.d12:g}@{bar.wing_pitch}  N13 {spec(13)}',1.95,'l',AUX)
    # 顶部模板闭合尺寸链（两道）：180 + 9800（全跨19600）；外层 9980（全长19960，右半对称）
    S.cad_dx(x_end,x_sup,y1-9.2,y1,f'{a:g}',scale=sc,sz=1.95,outside=True,tx=x_end-3.0,ty=y1-10.8)
    S.cad_dx(x_sup,xm1,y1-9.2,y1,f'{H:g}（半计算跨径，全跨{L}）',scale=sc,sz=2.15)
    S.cad_dx(x_end,xm1,y1-14.2,y1-9.2,f'{L0//2}（半梁长，全长{L0}，右半对称）',scale=sc,sz=2.2)
    S.cad_dy(y1,y1+h/sc,x_end-5.8,x_end,str(h),scale=sc,sz=2.25,side=-1)
    # 底部闭合箍距链：30 + 17×100=1700 + 55×150=8250
    first_x=x_sup+left_bar/sc; split_x=x_sup+shear.uchange/sc; y1_dim=y1+h/sc+9.6
    S.cad_dx(x_end,first_x,y1_dim,y1+h/sc,f'{bar.first:g}',scale=sc,sz=1.95,outside=True,tx=x_end-3.0,ty=y1_dim-1.5)
    S.cad_dx(first_x,split_x,y1_dim,y1+h/sc,f'{shear.n1}×{shear.sv1:g}={shear.n1*shear.sv1:g}',scale=sc,sz=2.1)
    S.cad_dx(split_x,xm1,y1_dim,y1+h/sc,f'{shear.n2}×{shear.sv2:g}={shear.n2*shear.sv2:g}',scale=sc,sz=2.15)
    S.view_title((x_end+xm1)/2-20.0,y1_dim+4.6,'主梁模板及纵剖面配筋图（左半跨）','1:50')
    S.text(xm1,y1_dim+4.8,f"预拱度：跨中 {deform['adopt']:.1f}，1/4跨 {deform['quarter']:.1f}（二次抛物线）",1.95,'r',SUB,ly='text')

    # ==================== 2. 主梁弯起钢筋及斜筋布置图（左半跨，与上图 1:50 长对正） ====================
    y2=78.5
    xm2=plan_half(S,x_sup,y2,sc,web=False)
    S.text(x_sup+7600/sc,y2+4.0,f'2N9  Φ{d9:g} 架立筋',2.15,'c',INK,ly='text')
    S.text(x_sup+7700/sc,y2+20.2,f'N1、N2  4Φ{d:g} 通长（两端90°上弯）',2.1,'c',AUX,ly='text')
    S.text(x_sup+7700/sc,y2+24.2,f'跨中主筋 {main_spec(H)}（{scheme.columns}列{len(rise)}层）',2.15,'c',INK,True,ly='text')
    n6=primary[-1]
    ax6=x_sup+n6.low/sc; ay6=y2+n6.y/sc
    S.poly(seq(ax6,ay6,4.2,180,225,12),.14,SUB,'dim',dxf_fill=False)
    S.text(ax6-5.2,ay6-1.8,'45°',2.0,'r',AUX,ly='dim')
    S.text(xm2-4.8,y2-2.4,'斜段均45°，弯点尺寸按切线交点计，支座中心 u=0',2.0,'r',SUB,ly='text')
    S.cad_dy(y2,y2+h/sc,x_end-5.8,x_end,str(h),scale=sc,sz=2.25,side=-1)
    y2_d1=y2+h/sc+6.0; y2_d2=y2_d1+5.4
    S.cad_dx(x_end,x_sup,y2_d1,y2+h/sc,f'{a:g}',scale=sc,sz=1.95,outside=True,tx=x_end-3.0,ty=y2_d1-1.5)
    s=0
    for i in primary+[None]:
        endpos=i.low if i else H
        S.cad_dx(x_sup+s/sc,x_sup+endpos/sc,y2_d1,y2+h/sc,str(round(endpos-s)),scale=sc,sz=2.1)
        s=endpos
    S.cad_dx(x_sup,xm2,y2_d2,y2_d1,f'{H:g}（半计算跨径）',scale=sc,sz=2.2)
    S.view_title((x_end+xm2)/2,y2_d2+4.8,'主梁弯起钢筋及斜筋布置图（左半跨）','1:50')

    # ==================== 3. 钢筋大样图（N1～N8 按 1:50 与上方纵图严格长对正） ====================
    a3_det_cfg=dict(
        sym_y0=132.5,sym_y1=245.5,
        note_xy=(152.5,134.5),
        main_ys=[133.5,149.8,166.5,180.5],  # N6, N5, N4, N3（与 N7 留足 3.8 mm 净距，零重叠）
        assoc_legs=False,
        extra_ys=[131.5,249.5],             # N7 上左 1:50 对正，N8 下中 1:50 对正！
        extra_tx=[57.5,139.5],
        extra_side=['l','l'],
        extra_lim=34.0,
        extra_y0=0.8,
        extra_dy=3.35,
        straight_mains=[
            (2,r2,207.2,None),              # N2：207.2..233.9
            (1,r1,216.2,35.2),              # N1：216.2..243.6，左侧关联标注 1252.6
        ],
    )
    draw_aligned_details(S,x_sup,xm1,sc,a3_det_cfg,k=1.0)

    # 下方左右空档：左 N10 双肢 U 箍大样，右 N9/N11~N14 直筋独立大样（与中间 1:50 对正的 N8 互不干扰）
    y_u0=249.5; y_u1=271.5; x_u0=36.0; x_u1=47.0; ru=2.4
    S.poly([(39.0,y_u0+4.3),(42.2,y_u0+1.1)]+seq(x_u1-ru,y_u0+ru,ru,225,360,10)+
           seq(x_u1-ru,y_u1-ru,ru,0,90,10)+seq(x_u0+ru,y_u1-ru,ru,90,180,10)+
           seq(x_u0+ru,y_u0+ru,ru,180,315,10)+[(44.0,y_u0+4.3)],.34,INK,'stirrup',dxf_fill=False)
    S.line(x_u0,y_u1+.6,x_u0,y_u1+5.0,.12,SUB,ly='dim')
    S.line(x_u1,y_u1+.6,x_u1,y_u1+5.0,.12,SUB,ly='dim')
    S.line(x_u0,y_u1+4.0,x_u1,y_u1+4.0,.13,SUB,ly='dim')
    S.arrow(x_u0,y_u1+4.0,180,1.2,SUB); S.arrow(x_u1,y_u1+4.0,0,1.2,SUB)
    S.text((x_u0+x_u1)/2,y_u1+2.5,f'{bar.stW:g}',1.85,'c',AUX,ly='dim')
    S.line(x_u0-.6,y_u0,x_u0-4.4,y_u0,.12,SUB,ly='dim')
    S.line(x_u0-.6,y_u1,x_u0-4.4,y_u1,.12,SUB,ly='dim')
    S.line(x_u0-3.4,y_u0,x_u0-3.4,y_u1,.13,SUB,ly='dim')
    S.arrow(x_u0-3.4,y_u0,-90,1.2,SUB); S.arrow(x_u0-3.4,y_u1,90,1.2,SUB)
    S.text(x_u0-5.0,(y_u0+y_u1)/2,f'{bar.stH:g}',1.85,'c',AUX,angle=90,ly='dim')
    for j,t in enumerate([f'N10  {spec(10)}  L={steel[9]["length"]:.1f}',
                          f'中心线尺寸，R{stR:g}（内径 {2*stR-bar.dt:g}）',
                          f'两端 135° 弯钩，直尾各 {hook_tail:g}',
                          '钩尾沿梁长前后错开']):
        S.text(51.5,y_u0+2.5+j*5.2,t,1.92 if j==0 else 1.82,'l',INK if j==0 else AUX,bold=(j==0),limit=46.0,ly='text')

    draw_straight_list(S,180.5,252.0,5.6,15.5,10.5,37.0,font=1.84,k=1.0)
    S.view_title((x_end+xm1)/2,286.6,'钢筋大样图（N1～N8 按 1:50 长对正，中心线尺寸，单位：mm）')

    # ==================== 4. 主梁横断面配筋图 1:50（与左侧纵剖面严格高平齐）及下缘详图 1:10 ====================
    y_sec=y1  # 与左上 1:50 纵剖面严格高平齐（y=25.0..55.0）！
    sec_xs=(277.5,329.5,381.5)
    for j,((ux,number,title,t2),xx) in enumerate(zip(sections,sec_xs)):
        sectionview(S,xx,y_sec,ux,scale=sc,show_height=(j==0),show_flange=(j==2))
        tw=S.text(xx,63.2,f'{number}  {title}',2.55,'c',INK,True,ly='text')
        S.line(xx-tw/2-.8,65.0,xx+tw/2+.8,65.0,.32,INK,ly='text')
        S.line(xx-tw/2-.8,65.6,xx+tw/2+.8,65.6,.12,AUX,ly='text')
        lowerdetail(S,xx,90.2,layers(ux,True),show_layers=(j==2),show_stirrup_note=(j==1),ht=20.6)
        S.text(xx,100.5,t2,2.1,'c',INK,True,ly='text')
    S.text(330.0,104.2,'横断面配筋 1:50（与左侧纵剖面高平齐）　　下缘钢筋排列局部详图 1:10（单位：mm）',2.1,'c',SUB,ly='text')

    # ==================== 5. T 形主梁钢筋明细表 ====================
    S.text(332.5,109.6,'T 形主梁钢筋明细表',2.85,'c',INK,True,ly='text')
    S.text(412.5,109.8,'直径 mm  长度 m  质量 kg',1.95,'r',SUB,ly='text')
    eng_table(S,252.0,112.2,[11,20,18,10,10,20,22,25,25],[5.2]+[4.6]*len(steel)+[4.8,5.0],
              steel_table_rows(),align='clccrrrrr',font=2.12)
    S.text(252.0,194.0,'注：钢筋净量按未舍入中心线长计，未含接头增量、损耗及横隔梁。',1.98,'l',SUB,ly='text')

    # ==================== 6. 设计说明 ====================
    S.text(252.0,200.4,'设计说明',2.7,'l',INK,True,ly='text')
    S.line(252.0,202.2,264.5,202.2,.34,INK,ly='text')
    S.line(252.0,202.8,264.5,202.8,.12,AUX,ly='text')
    for j,t in enumerate(build_notes('1:50')):
        yy=206.8+j*6.6
        S.text(252.0,yy,f'{j+1}.',2.12,'l',INK,True,ly='text')
        S.text(256.2,yy,t,2.12,'l',AUX,limit=157.0,ly='text')

    # ==================== 7. 标准工程标题栏（右下角 164 × 28 mm） ====================
    tx0,ty0,tw_b,th_b=251.0,264.0,164.0,28.0
    S.rect(tx0,ty0,tw_b,th_b,.45,INK,ly='border')
    for vx in (291.0,353.0): S.line(vx,ty0,vx,ty0+th_b,.30,INK,ly='border')
    for vx in (364.0,386.0,397.0): S.line(vx,ty0,vx,ty0+th_b,.18,INK,ly='border')
    for r in range(1,4): S.line(353.0,ty0+r*7.0,tx0+tw_b,ty0+r*7.0,.18,INK,ly='border')
    S.line(251.0,ty0+14.0,291.0,ty0+14.0,.18,INK,ly='border')
    S.line(291.0,ty0+18.0,353.0,ty0+18.0,.18,INK,ly='border')
    S.text(271.0,ty0+7.0,info.school,3.55,'c',INK,True,ly='text')
    S.text(271.0,ty0+18.8,info.department,2.25,'c',INK,ly='text')
    S.text(271.0,ty0+24.0,info.major,2.0,'c',AUX,ly='text')
    S.text(322.0,ty0+9.2,drawing_title,3.35,'c',INK,True,limit=58.5,ly='text')
    S.text(322.0,ty0+23.0,f'{info.course}   第 {info.group} 组',2.15,'c',AUX,limit=58.5,ly='text')
    tb_rows=[
        ('设计',info.name,'比例','1:50 / 1:10'),
        ('学号',info.student,'图号','S-01'),
        ('班级',info.className,'日期',info.date),
        ('指导',info.teacher,'张次','第1张 共1张'),
    ]
    for r,(k1,v1,k2,v2) in enumerate(tb_rows):
        ym=ty0+r*7.0+3.5
        S.text(358.5,ym,k1,2.1,'c',INK,True,ly='text')
        S.text(375.0,ym,v1,2.05,'c',INK,limit=20.5,ly='text')
        S.text(391.5,ym,k2,2.1,'c',INK,True,ly='text')
        S.text(406.0,ym,v2,2.05,'c',INK,limit=16.5,ly='text')
    S.finish()

def paper_a1(lo):
    """S-01 A1（841 × 594 mm）：左半跨主体统一 1:25（长对正 + 高平齐）+ 1:10 下缘/梁端锚固 + 1:20 U箍大样。"""
    S=Sheet(OUT/PLAN_A1,*PLAN_A1_SIZE,'S-01  '+drawing_title+'（A1）',lo)
    # 严格按 GB 50162 / GB/T 50001 A1（1 号图幅）：外图幅 841×594，内图框左装订边 25、上右下各 10（806×574 mm）。
    S.rect(.2,.2,PLAN_A1_SIZE[0]-.4,PLAN_A1_SIZE[1]-.4,.20,SUB,ly='border')
    S.rect(25,10,806,574,1.00,INK,ly='border')

    # ==================== 1. 主梁模板及纵剖面配筋图（左半跨，右半对称） 1:25 ====================
    sc=25.0; K1=1.45
    x_end=52.0; x_sup=x_end+a/sc; y1=48.0
    xm1=plan_half(S,x_sup,y1,sc,web=True,k=K1,show_camber=True)
    # 规范剖切符号 1-1（支座）、2-2（四分点）、3-3（跨中）
    S.cut_mark(x_sup,y1,y1+h/sc,'1',1,bot_clear=4.0,k=K1)
    S.cut_mark(x_sup+H/(2*sc),y1,y1+h/sc,'2',1,k=K1)
    S.cut_mark(xm1,y1,y1+h/sc,'3',-1,k=K1)
    # 顶部钢筋引出标注（宽敞清晰，距梁顶 7.5 mm）
    S.lead((x_sup+900/sc,y1+top/sc),(x_sup+650/sc,y1-7.8),x_sup+1950/sc,f'2N9 Φ{d9:g} 架立筋',3.0,'l',AUX,k=K1)
    S.lead((x_sup+1850/sc,y1+extra_y[0]/sc),(x_sup+2250/sc,y1-7.8),x_sup+3650/sc,f'N14 端侧加{len(extra_y)}φ{bar.dw:g}（每侧）',3.0,'l',AUX,k=K1)
    S.lead((x_sup+3750/sc,y1+420/sc),(x_sup+3950/sc,y1-7.8),x_sup+4850/sc,f'N10 φ{bar.dt:g} 双肢U箍',3.0,'l',AUX,k=K1)
    S.lead((x_sup+5650/sc,y1+waist_y[0]/sc),(x_sup+5500/sc,y1-7.8),x_sup+7100/sc,f'N11 每侧{len(waist_y)}φ{bar.dw:g}通长',3.0,'l',AUX,k=K1)
    S.lead((x_sup+7500/sc,y1+bar.wing_top/sc),(x_sup+7350/sc,y1-7.8),x_sup+9450/sc,
           f'N12 Φ{bar.d12:g}@{bar.wing_pitch}   N13 {spec(13)}',3.0,'l',AUX,k=K1)
    # 顶部两道模板闭合尺寸链
    S.cad_dx(x_end,x_sup,y1-17.5,y1,f'{a:g}',scale=sc,sz=3.0,outside=True,tx=x_end-4.8,ty=y1-19.8,k=K1)
    S.cad_dx(x_sup,xm1,y1-17.5,y1,f'{H:g}（半计算跨径，全跨{L}）',scale=sc,sz=3.35,k=K1)
    S.cad_dx(x_end,xm1,y1-26.5,y1-17.5,f'{L0//2}（半梁长，全长{L0}，右半对称）',scale=sc,sz=3.45,k=K1)
    S.cad_dy(y1,y1+h/sc,x_end-11.0,x_end,str(h),scale=sc,sz=3.4,side=-1,k=K1)
    # 底部闭合箍距链
    first_x=x_sup+left_bar/sc; split_x=x_sup+shear.uchange/sc; y1_dim=y1+h/sc+15.5
    S.cad_dx(x_end,first_x,y1_dim,y1+h/sc,f'{bar.first:g}',scale=sc,sz=2.9,outside=True,tx=x_end-5.2,ty=y1_dim-2.2,k=K1)
    S.cad_dx(first_x,split_x,y1_dim,y1+h/sc,f'{shear.n1}×{shear.sv1:g}={shear.n1*shear.sv1:g}',scale=sc,sz=3.25,k=K1)
    S.cad_dx(split_x,xm1,y1_dim,y1+h/sc,f'{shear.n2}×{shear.sv2:g}={shear.n2*shear.sv2:g}',scale=sc,sz=3.35,k=K1)
    S.view_title((x_end+xm1)/2-34.0,y1_dim+8.8,'主梁模板及纵剖面配筋图（左半跨）','1:25',k=K1)
    S.text(xm1,y1_dim+9.0,f"预拱度（竖向放大5倍）：跨中 {deform['adopt']:.1f}，1/4跨 {deform['quarter']:.1f}（二次抛物线）",2.75,'r',SUB,ly='text')

    # ==================== 2. 主梁弯起钢筋及斜筋布置图（左半跨，1:25 严格长对正） ====================
    y2=150.0
    xm2=plan_half(S,x_sup,y2,sc,web=False,k=K1)
    S.text(x_sup+7600/sc,y2+8.0,f'2N9  Φ{d9:g} 架立筋',3.3,'c',INK,ly='text')
    S.text(x_sup+7700/sc,y2+40.0,f'N1、N2  4Φ{d:g} 通长（两端90°上弯）',3.2,'c',AUX,ly='text')
    S.text(x_sup+7700/sc,y2+47.5,f'跨中主筋 {main_spec(H)}（{scheme.columns}列{len(rise)}层）',3.35,'c',INK,True,ly='text')
    n6=primary[-1]
    ax6=x_sup+n6.low/sc; ay6=y2+n6.y/sc
    S.poly(seq(ax6,ay6,7.5,180,225,14),.18,SUB,'dim',dxf_fill=False)
    S.text(ax6-9.2,ay6-3.2,'45°',3.0,'r',AUX,ly='dim')
    S.text(xm2-8.0,y2-4.2,'斜段均45°，弯点尺寸按切线交点计，支座中心 u=0（横向比例与 M-01 一致）',3.0,'r',SUB,ly='text')
    S.cad_dy(y2,y2+h/sc,x_end-11.0,x_end,str(h),scale=sc,sz=3.4,side=-1,k=K1)
    y2_d1=y2+h/sc+10.5; y2_d2=y2_d1+9.5
    S.cad_dx(x_end,x_sup,y2_d1,y2+h/sc,f'{a:g}',scale=sc,sz=2.9,outside=True,tx=x_end-4.8,ty=y2_d1-2.2,k=K1)
    s=0
    for i in primary+[None]:
        endpos=i.low if i else H
        S.cad_dx(x_sup+s/sc,x_sup+endpos/sc,y2_d1,y2+h/sc,str(round(endpos-s)),scale=sc,sz=3.25,k=K1)
        s=endpos
    S.cad_dx(x_sup,xm2,y2_d2,y2_d1,f'{H:g}（半计算跨径，全跨{L}）',scale=sc,sz=3.4,k=K1)
    S.view_title((x_end+xm2)/2,y2_d2+8.8,'主梁弯起钢筋及斜筋布置图（左半跨）','1:25',k=K1)

    # ==================== 3. 钢筋大样图（N1～N8 按 1:25 与上方纵图严格长对正） ====================
    a1_det_cfg=dict(
        sym_y0=256.0,sym_y1=490.0,
        note_xy=(280.0,262.0),
        main_ys=[262.0,294.0,327.0,355.0],  # N6, N5, N4, N3（与 N7 留足 7 mm 净距，严格 1:25 投影！）
        assoc_legs=True,
        extra_ys=[255.0,498.0],             # N7 上左 1:25 对正，N8 下中 1:25 对正（完全在 N1 下方！）
        extra_tx=[112.0,258.0],
        extra_side=['l','l'],
        extra_lim=115.0,
        extra_y0=1.2*K1,
        extra_dy=3.8*K1,
        straight_mains=[
            (2,r2,412.0,None),              # N2：412.0..465.5
            (1,r1,431.0,42.5),              # N1：431.0..485.7，左侧关联标注 1252.6
        ],
    )
    draw_aligned_details(S,x_sup,xm1,sc,a1_det_cfg,k=K1)

    # 左下空档（N8 左侧，x=42..176，y=502..552）：简支 T 梁预拱度放样表（二次抛物线）
    S.text(44.0,502.0,'主梁预拱度放样表（二次抛物线，左右对称，单位：mm）',2.8,'l',INK,True,ly='text')
    cam_rows=[
        ['距支座 u','0','L/8 (2450)','L/4 (4900)','3L/8 (7350)','L/2 (9800)'],
        ['上拱值 f']+[f"{deform['adopt']*shape(H*j/4):.1f}" for j in range(5)],
    ]
    eng_table(S,44.0,506.0,[24.0,18.0,24.0,24.0,24.0,24.0],[8.5,8.5],cam_rows,align='cccccc',font=2.65,k=1.2)
    S.text(44.0,528.5,f"计算预拱度 {deform['cam']:.2f} mm，采用跨中上拱 {deform['adopt']:.1f} mm、1/4跨 {deform['quarter']:.1f} mm。",
           2.55,'l',SUB,limit=138.0,ly='text')
    S.text(44.0,536.0,'支点处上拱为零，立模时按二次抛物线顺畅过渡。',2.55,'l',SUB,limit=138.0,ly='text')
    S.view_title((x_end+xm1)/2,571.5,'钢筋大样图（N1～N8 按 1:25 与上方纵图长对正，中心线尺寸，单位：mm）',k=K1)

    # ==================== 4. 右上：三处横断面配筋图 1:25（与左侧纵剖面严格高平齐） ====================
    y_sec=y1  # 精确等于 48.0..108.0（高 60.0 mm），严格高平齐！
    sec_xs=(534.0,646.0,758.0)
    for j,((ux,number,title,t2),xx) in enumerate(zip(sections,sec_xs)):
        sectionview(S,xx,y_sec,ux,scale=sc,show_height=(j==0),show_flange=(j==2),k=K1)
        tw=S.text(xx,121.5,f'{number}  {title}（1:25）',3.45,'c',INK,True,ly='text')
        S.line(xx-tw/2-1.2,124.2,xx+tw/2+1.2,124.2,.45,INK,ly='text')
        S.line(xx-tw/2-1.2,125.1,xx+tw/2+1.2,125.1,.18,AUX,ly='text')
        # 下缘局部详图 1:10 正对各横断面下方！
        lowerdetail(S,xx,174.0,layers(ux,True),show_layers=(j==2),show_stirrup_note=(j==1),ht=25.5,k=1.18)
        S.text(xx,187.8,t2,2.85,'c',INK,True,ly='text')
    S.text(646.0,194.2,'横断面配筋 1:25（与左侧纵剖面高平齐）　　下缘钢筋排列局部详图 1:10（单位：mm）',2.8,'c',SUB,ly='text')

    # ==================== 5. 右上中：1:10 梁端锚固详图 + 1:20 N10 双肢 U 箍大样 + 直筋大样 ====================
    end_anchor_detail_a1(S,488.0,213.0,sc=10.0)

    # N10 双肢 U 箍实比例 1:20 大样（6.4 × 71.1 mm，关联标注 128 × 1422.4！）
    sc_u=20.0
    ux_c=666.0; uy_top=201.5
    ux0=ux_c-half_tie/sc_u; ux1=ux_c+half_tie/sc_u
    uy_t=uy_top+(top-stR)/sc_u; uy_b=uy_top+(bottom+stR)/sc_u
    S.poly([(ux_c+px/sc_u,uy_top+py/sc_u) for px,py in hoop()],.38,INK,'stirrup',dxf_fill=False)
    S.cad_dx(ux0,ux1,uy_b+5.0,uy_b,f'{bar.stW:g}',scale=sc_u,sz=2.45,outside=True,tx=ux_c,ty=uy_b+7.4,k=1.1)
    S.cad_dy(uy_t,uy_b,ux0-5.8,ux0,f'{bar.stH:g}',scale=sc_u,sz=2.45,side=-1,dec=1,k=1.1)
    S.text(ux_c+4.5,uy_top+2.0,'N10 U箍大样 1:20',2.8,'l',INK,True,ly='text')
    for j,t in enumerate([f'N10  {spec(10)}  L={steel[9]["length"]:.1f}',
                          f'中心线尺寸，R{stR:g}（内径 {2*stR-bar.dt:g}）',
                          f'两端 135° 弯钩，直尾各 {hook_tail:g}，钩尾沿梁长前后错开']):
        S.text(682.0,uy_top+8.5+j*5.6,t,2.55 if j==0 else 2.4,'l',INK if j==0 else AUX,bold=(j==0),limit=142.0,ly='text')
    # N9、N11、N12、N13、N14 直筋独立大样（位于 N10 旁下方）
    S.text(682.0,uy_top+29.5,'直筋大样（N9、N11～N14，单位：mm）',2.7,'l',INK,True,ly='text')
    draw_straight_list(S,682.0,uy_top+36.5,8.5,24.0,19.0,96.0,font=2.45,k=1.25)

    # ==================== 6. 右中下：T 形主梁钢筋明细表（宽 346 mm） ====================
    S.text(651.0,298.5,'T 形主梁钢筋明细表',4.1,'c',INK,True,ly='text')
    S.text(824.0,298.8,'直径 mm   长度 m   单位重 kg/m   质量 kg',2.6,'r',SUB,ly='text')
    eng_table(S,478.0,303.0,[22,42,36,22,22,44,48,56,54],[8.2]+[7.15]*len(steel)+[7.6,7.8],
              steel_table_rows(),align='clccrrrrr',font=3.2,k=1.45)
    S.text(478.0,432.5,'注：钢筋净量按未舍入中心线长计，未含接头增量、损耗及横隔梁。',2.65,'l',SUB,ly='text')

    # ==================== 7. 右下：设计说明 ====================
    S.text(478.0,443.5,'设计说明',3.8,'l',INK,True,ly='text')
    S.line(478.0,446.2,498.0,446.2,.48,INK,ly='text')
    S.line(478.0,447.2,498.0,447.2,.18,AUX,ly='text')
    for j,t in enumerate(build_notes('1:25')):
        yy=453.5+j*9.0
        S.text(478.0,yy,f'{j+1}.',2.9,'l',INK,True,ly='text')
        S.text(484.0,yy,t,2.9,'l',AUX,limit=340.0,ly='text')

    # ==================== 8. GB 标准 A1 工程标题栏（右下角 240 × 56 mm） ====================
    tx0,ty0,tw_b,th_b=591.0,528.0,240.0,56.0
    S.rect(tx0,ty0,tw_b,th_b,.65,INK,ly='border')
    for vx in (651.0,741.0): S.line(vx,ty0,vx,ty0+th_b,.40,INK,ly='border')
    for vx in (757.0,789.0,805.0): S.line(vx,ty0,vx,ty0+th_b,.24,INK,ly='border')
    for r in range(1,4): S.line(741.0,ty0+r*14.0,tx0+tw_b,ty0+r*14.0,.24,INK,ly='border')
    S.line(tx0,ty0+28.0,651.0,ty0+28.0,.24,INK,ly='border')
    S.line(651.0,ty0+36.0,741.0,ty0+36.0,.24,INK,ly='border')
    S.text(621.0,ty0+14.0,info.school,5.2,'c',INK,True,ly='text')
    S.text(621.0,ty0+37.5,info.department,3.3,'c',INK,ly='text')
    S.text(621.0,ty0+47.5,info.major,2.85,'c',AUX,ly='text')
    S.text(696.0,ty0+18.0,drawing_title,4.8,'c',INK,True,limit=84.0,ly='text')
    S.text(696.0,ty0+46.0,f'{info.course}   第 {info.group} 组',3.1,'c',AUX,limit=84.0,ly='text')
    tb_rows=[
        ('设计',info.name,'比例','1:25 / 1:10 / 1:20'),
        ('学号',info.student,'图号','S-01'),
        ('班级',info.className,'日期',info.date),
        ('指导',info.teacher,'张次','第1张 共1张'),
    ]
    for r,(k1,v1,k2,v2) in enumerate(tb_rows):
        ym=ty0+r*14.0+7.0
        S.text(749.0,ym,k1,3.0,'c',INK,True,ly='text')
        S.text(773.0,ym,v1,2.9,'c',INK,limit=29.0,ly='text')
        S.text(797.0,ym,k2,3.0,'c',INK,True,ly='text')
        S.text(818.0,ym,v2,2.85,'c',INK,limit=23.5,ly='text')
    S.finish()

def paper():
    doc,lo3,lo1=paperdoc()
    paper_a3(lo3)
    paper_a1(lo1)
    model(doc)
    doc.saveas(OUT/CAD)

def model(doc):
    """1:1 毫米工程模型空间。全部尺寸标注使用 dimlfac=1.0 的 TBEAM_MM 样式，无 100 倍换算误差。
    含完整模板立面、纵剖面配筋、钢筋骨架、三处横断面、N1~N14 真圆弧大样、明细表、说明与图框标题栏。
    """
    M=doc.modelspace()
    doc.appids.add('TBEAM')
    def label(x,y,txt,sz=100,align=TA.MIDDLE_LEFT,ly='text',rot=0):
        ent=M.add_text(str(txt),height=sz,rotation=rot,
                       dxfattribs={**attr(ly,.18),'style':'CHINESE','width':.82})
        ent.set_placement((x,y),align=align)
        return ent
    def dim(x1,y1,x2,y2,at,angle=0,k=1.,txt=None,dec=0,loc=None):
        ov=dict(dimlfac=1.0,dimtxt=95*k,dimasz=88*k,dimexe=46*k,dimexo=30*k,
                dimgap=35*k,dimdec=dec,dimzin=8,dimdsep=ord('.'),dimscale=1,dimtad=1,dimtih=0,dimtoh=0)
        kw=dict(base=at,p1=(x1,y1),p2=(x2,y2),angle=angle,dimstyle='TBEAM_MM',
                override=ov,dxfattribs=attr('dim',.15))
        if txt is not None: kw['text']=str(txt)
        if loc is not None: kw['location']=loc
        M.add_linear_dim(**kw).render()
    def line(x1,y1,x2,y2,ly='conc',w=.25,lt=None,ltscale=None):
        M.add_line((x1,y1),(x2,y2),dxfattribs=attr(ly,w,lt,ltscale))
    def rect_m(x,y,w,hh,ly='table',wt=.25):
        M.add_lwpolyline([(x,y),(x+w,y),(x+w,y-hh),(x,y-hh)],close=True,dxfattribs=attr(ly,wt))
    def pl(pts,org=(0,0),ly='conc',weight=.35,close=False,num=0,bend=False):
        X,Y=org
        pts3=[(X+p[0],Y-p[1],(-1 if bend else 1)*(p[2] if len(p)>2 else 0)) for p in pts]
        ent=M.add_lwpolyline(pts3,format='xyb',close=close,dxfattribs=attr(ly,weight))
        if num:ent.set_xdata('TBEAM',[(1000,f'N{num}'),(1040,float(steel[num-1]['length']))])
        return ent
    def pin_m(x,y,s=180.0):
        M.add_lwpolyline([(x,y),(x-s,y-1.3*s),(x+s,y-1.3*s)],close=True,dxfattribs=attr('dim',.22))
        line(x-1.3*s,y-1.5*s,x+1.3*s,y-1.5*s,'dim',.18)
    def cut_m(x,y_top,y_bot,lbl,direction=1):
        s=1 if direction>=0 else -1
        line(x,y_top+80,x,y_top+280,'section',.55)
        line(x,y_top+280,x+s*180,y_top+280,'section',.55)
        label(x+s*290,y_top+280,lbl,150,TA.MIDDLE_CENTER,'section')
        line(x,y_bot-60,x,y_bot-240,'section',.55)
        line(x,y_bot-240,x+s*180,y_bot-240,'section',.55)
        label(x+s*290,y_bot-240,lbl,150,TA.MIDDLE_CENTER,'section')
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

    # 模型空间总工程图框（完整包络 1:1 模型视图、大样、明细表与标题栏，互不重叠）
    fx0,fy_top,fw,fh=-1200,2200,23400,37200
    rect_m(fx0,fy_top,fw,fh,'border',.70)
    rect_m(fx0-300,fy_top+300,fw+600,fh+600,'border',.20)
    label(-a,1560,f'{drawing_title}（1:1 毫米模型；按 A3 图幅打印请切换至 S-01 A3 布局）',210)
    label(-a,1160,f'{info.school} {info.department}   设计：{info.name}（{info.student}，{info.className}）   指导：{info.teacher}   第 {info.group} 组',125)

    # 1. 主梁模板立面图（1:1）
    label(-a,780,'主梁模板立面图（1:1）',150)
    def outline(y):
        pl([(-a,0),(L+a,0),(L+a,h),(-a,h)],(0,y),'conc',.40,True)
        for xx in (0,H,L):line(xx,y+180,xx,y-h-180,'axis',.13,'CENTER2',15.0)
    outline(0)
    line(-a,-geo.edge,L+a,-geo.edge,'conc',.18)
    line(-a,-geo.root,L+a,-geo.root,'hidden',.15,'DASHED2',15.0)
    for ux in (0,L): pin_m(ux,-h)
    # 预拱度抛物线（竖向放大 10 倍）
    cam_pts=[(m,-1200+deform['adopt']*shape(m)*10) for m in span_points()]
    M.add_lwpolyline(cam_pts,dxfattribs=attr('hidden',.20,'DASHED2',15.0))
    label(H,-550,f"预拱度：跨中 {deform['adopt']:.1f}，1/4跨 {deform['quarter']:.1f}（二次抛物线，支点为0，竖向放大10倍）",105,TA.MIDDLE_CENTER,'text')
    dim(-a,0,L+a,0,(H,380))
    dim(-a,-h,0,-h,(-90,-1950),k=.85,loc=(-450,-1820))
    dim(0,-h,L,-h,(H,-1950),txt=f'{L}（计算跨径）')
    dim(L,-h,L+a,-h,(L+90,-1950),k=.85,loc=(L+450,-1820))
    dim(L+a,0,L+a,-h,(L+a+450,-h/2),90)

    # 2. 主梁纵剖面配筋图（1:1）
    label(-a,-2360,f'主梁纵剖面配筋图（1:1）   N10 双肢U箍 φ{bar.dt:g}：首箍距端 {bar.first:g}，两端各 {shear.n1}×{shear.sv1:g}，一般区 {2*shear.n2}×{shear.sv2:g}',130)
    label(-a,-5160,'主梁弯起钢筋及斜筋布置图（1:1）   斜段均 45°，弯点尺寸按切线交点计',130)
    for y in (-2850,-5450):
        outline(y)
        line(-a,y-geo.edge,L+a,y-geo.edge,'conc',.16)
        line(-a,y-geo.root,L+a,y-geo.root,'hidden',.13,'DASHED2',15.0)
        line(-a,y-h/2,L+a,y-h/2,'axis',.13,'CENTER2',15.0)
        for ux in (0,L): pin_m(ux,y-h)
        if y==-2850:
            for u in stirrups:line(u,y-(top-stR),u,y-bottom-stR,'stirrup',.14)
            for y0 in waist_y:line(left_bar,y-y0,right_bar,y-y0,'mesh',.13)
            for y0 in extra_y:
                line(left_bar,y-y0,extra_end,y-y0,'mesh',.24)
                line(L-extra_end,y-y0,right_bar,y-y0,'mesh',.24)
            for station in bar.wing_stations:
                M.add_circle((station-a,y-bar.wing_top),bar.d12/2,dxfattribs=attr('mesh',.15))
            line(left_bar,y-bar.wing_long,right_bar,y-bar.wing_long,'mesh',.15)
            cut_m(0,y,y-h,'1',1); cut_m(H/2,y,y-h,'2',1); cut_m(H,y,y-h,'3',-1)
            yd_s=y-h-460
            dim(-a,y-h,left_bar,y-h,(-165,yd_s),k=.8,loc=(-520,yd_s+140))
            dim(left_bar,y-h,shear.uchange,y-h,(700,yd_s),k=.9,txt=f'{shear.n1}×{shear.sv1:g}={shear.n1*shear.sv1:g}')
            dim(shear.uchange,y-h,L-shear.uchange,y-h,(H,yd_s),k=.95,txt=f'{2*shear.n2}×{shear.sv2:g}={2*shear.n2*shear.sv2:g}')
            dim(L-shear.uchange,y-h,right_bar,y-h,(L-700,yd_s),k=.9,txt=f'{shear.n1}×{shear.sv1:g}={shear.n1*shear.sv1:g}')
            dim(right_bar,y-h,L+a,y-h,(L+165,yd_s),k=.8,loc=(L+520,yd_s+140))
        for ii,rr in enumerate([r1,r2],1):pl(lower(rr),(0,y),'rebar',.52,num=ii)
        for i in bends:
            pl(curved(i),(0,y),'rebar' if i.layer else 'slant',.50 if i.layer else .36,num=i.no)
            if not i.layer:pl([(L-x1,y1,w) for x1,y1,w in curved(i)],(0,y),'slant',.36,num=i.no,bend=True)
            if y==-5450:
                for xx in (i.cross,L-i.cross):
                    label(xx-110,y-880,'2'+i.id,90,TA.MIDDLE_RIGHT,'barref')
        pl([(left_bar,top),(right_bar,top)],(0,y),'rebar',.48,num=9)
    dim(-a,-6950,0,-6950,(-90,-7350),k=.8,loc=(-450,-7220))
    us=[0]+[i.low for i in primary]+[H]+[L-i.low for i in reversed(primary)]+[L]
    for x0,x1 in zip(us,us[1:]): dim(x0,-6950,x1,-6950,((x0+x1)/2,-7350),k=.9)
    dim(L,-6950,L+a,-6950,(L+90,-7350),k=.8,loc=(L+450,-7220))
    dim(L+a,-5450,L+a,-6950,(L+a+450,-6200),90)

    # 3. 横断面配筋图（1:1）：1500 引出在翼板外侧，补充翼板厚 80、160 与底层保护层标注
    for j,(u,number,pos,desc) in enumerate(sections):
        title=f'{number} {pos}   {desc}'
        cx=950+j*3750; cy=-8650
        label(cx,cy+560,title,120,TA.MIDDLE_CENTER)
        pl(Tshape(),(cx,cy),'section',.40,True)
        pl(tiebars(),(cx,cy),'stirrup',.22,num=10)
        for zz,yy,dd,num in getsection(u):
            M.add_circle((cx+zz,cy-yy),dd/2,dxfattribs=attr('rebar' if dd>=20 else 'mesh',.40 if dd>=20 else .18))
        line(cx-bi/2+bar.first,cy-bar.wing_top,cx+bi/2-bar.first,cy-bar.wing_top,'mesh',.20)
        dim(cx-bi/2,cy,cx+bi/2,cy,(cx,cy+260),k=.85)
        # 梁高 1500 在翼板右侧外部标注，不穿过翼板；翼板端厚 80、根厚 160 引出标注
        dim(cx+bi/2,cy,cx+b/2,cy-h,(cx+bi/2+380,cy-h/2),90,k=.85)
        if j==2:
            dim(cx+bi/2,cy,cx+bi/2,cy-geo.edge,(cx+bi/2+150,cy-40),90,k=.65,loc=(cx+bi/2+150,cy+140))
            dim(cx+b/2,cy,cx+b/2,cy-geo.root,(cx+bi/2+680,cy-80),90,k=.65,loc=(cx+bi/2+680,cy-320))
        dim(cx-b/2,cy-h,cx+b/2,cy-h,(cx,cy-h-220),0,k=.65)
        label(cx,cy-h-430,f'两列距 {2*z:g}，两边距 {b/2-z:g}，N1距底 {bar.a1:g}',68,TA.MIDDLE_CENTER,'text')

    # 4. 模型空间右侧：T 形主梁钢筋明细表 + 设计说明
    tx,ty=12200,-8100
    label(tx,ty+240,'T 形主梁钢筋明细表（直径 mm，单长/总长 m，单位重 kg/m，质量 kg）',125)
    cols=[600,1150,950,600,600,1050,1150,1300,1200]
    tw_m=sum(cols); rh_m=240
    m_rows=[['编号','部位','级别','直径','根数','单长','总长','单位重','质量']]
    for r in steel:
        m_rows.append([r['id'],r['name'],r['mat'],str(r['d']),str(r['num']),
                       f"{r['length']/1000:.3f}",f"{r['lm']:.3f}",f"{r['unit']:.4f}",f"{r['kg']:.2f}"])
    rect_m(tx,ty,tw_m,rh_m*(len(m_rows)+2),'table',.35)
    for r_idx,row in enumerate(m_rows):
        yy=ty-r_idx*rh_m
        xx=tx
        for c_idx,(cell,cw) in enumerate(zip(row,cols)):
            if c_idx: line(xx,yy,xx,yy-rh_m,'table',.14)
            label(xx+cw/2,yy-rh_m/2,cell,86,TA.MIDDLE_CENTER,'table')
            xx+=cw
        line(tx,yy-rh_m,tx+tw_m,yy-rh_m,'table',.24 if r_idx==0 else .14)
    label(tx+140,ty-(len(m_rows)+.5)*rh_m,f'分级小计：{HR} {mass[HR]:.2f} kg　　{HP} {mass[HP]:.2f} kg　　钢筋合计：{total:.2f} kg',92,TA.MIDDLE_LEFT,'table')
    line(tx,ty-(len(m_rows)+1)*rh_m,tx+tw_m,ty-(len(m_rows)+1)*rh_m,'table',.18)
    label(tx+140,ty-(len(m_rows)+1.5)*rh_m,f'{info.concrete} 混凝土净量：{vol:.5f} m³（按未舍入中心线长计，未含损耗、接头增量及横隔梁）',88,TA.MIDDLE_LEFT,'table')

    ny0=ty-rh_m*(len(m_rows)+2)-380
    label(tx,ny0,'设计说明',135)
    m_notes=[
        f'1. 模型单位为 mm（1:1），按图幅出图请使用 S-01 A3 布局（1:1 打印）。第 {info.group} 组预制内梁，Ⅱ类环境，100年，二级。',
        f'2. {info.concrete} 混凝土；Φ 为 {HR}，φ 为 {HP}，焊接骨架。翼板端厚 {geo.edge}、根厚 {geo.root}、翼宽 {bi}、肋宽 {b}、梁高 {h}。',
        f"3. 最外层保护层 ≥{load.cover_min:g}；主筋列距 {2*z:g}，层距 {bar.do:g}，底层中心距底 {bar.a1:g}（箍底净保护层 {data['保护层与净距']['bottom']:.1f}）。",
        f'4. N11 每侧 {len(waist_y)}φ{bar.dw:g} 通长，N14 端部各侧加 {len(extra_y)}φ{bar.dw:g}（长 {bar.extra_len:g}）；架立筋 {spec(9)}，顶距 {top:g}。',
        f'5. 弯折处双面侧焊每面 {coef.weld_factor:g}d；纵筋短焊缝 {coef.weld_short_factor:g}d；纵向闪光对焊 35d 且 ≥500 区段受拉接头 ≤50%。',
        f'6. N3 上端距支座中心 {primary[0].start:.2f}（向跨中），N7 上直 {extras[0].legs:g}，距两端 {hoist.lift:g} 对称吊点验算整体受力，禁止浮筋。',
        f'7. 题设 {info.concrete} 及翼缘端厚 {geo.edge} 等与规范差异详计算书第 8.2 节（本图仅供课程设计）。',
    ]
    for j,s in enumerate(m_notes): label(tx,ny0-260-j*230,s,86)

    # 5. 钢筋大样图 N1～N14（1:1 真圆弧 LWPOLYLINE + 精确 CAD 尺寸标注，位于明细表与说明下方）
    label(-a,-14600,'钢筋大样图（1:1 中心线真圆弧，单位：mm）',150)
    for idx in range(len(rise)):
        y=-15100-idx*2000
        shapepts=lower([r1,r2][idx]) if idx<2 else curved(primary[idx-2])
        pl(shapepts,(0,y),'rebar',.48,num=idx+1)
        r=steel[idx]
        if idx<2:
            rr=[r1,r2][idx]
            dim(endxc-rr,y-endtop,endxc-rr,y-endyc,(endxc-rr-350,y-(endtop+endyc)/2),90,k=.85,dec=1)
            dim(endxc,y-(endyc+rr),L-endxc,y-(endyc+rr),(H,y-(endyc+rr)-260),k=.9)
            label(H,y-650,f"{r['id']}   {spec(idx+1)}   R{rr:g}   竖直 {bar.endleg:g}   底直 {bar.zerox:g}   L = {r['length']:.1f}",120,TA.MIDDLE_CENTER)
        else:
            u=primary[idx-2]
            dim(u.start,y-u.ytop,u.up-u.cut,y-u.ytop,((u.start+u.up-u.cut)/2,y-u.ytop+220),k=.75)
            dim(u.tang,y-u.y,L-u.tang,y-u.y,(H,y-u.y-260),k=.9,dec=1)
            label(H,y-580,f"{r['id']}   {spec(idx+1)}   R{u.R:g}   上直 {u.legs:g}   斜直 {u.oblique:.1f}   底直 {u.straight:.1f}   L = {r['length']:.1f}",118,TA.MIDDLE_CENTER)
            if u.no==3:
                label(H,y-860,f'N3 上端距支座中心 {u.start:.2f}（向跨中），弯角 135°/45°，两端对称。',100,TA.MIDDLE_CENTER)
    y_ex=-27350
    for j,i in enumerate(extras):
        X=500+5000*j-i.start
        pl(curved(i),(X,y_ex),'slant',.40,num=i.no)
        dim(X+i.start,y_ex-i.ytop,X+i.up-i.cut,y_ex-i.ytop,(X+i.start+i.legs/2,y_ex-i.ytop+240),k=.72)
        dim(X+i.tang,y_ex-i.y,X+i.stop,y_ex-i.y,(X+i.tang+i.straight/2,y_ex-i.y-240),k=.72)
        label(440+5000*j,y_ex+500,f'{i.id}  {spec(i.no)}  R{i.R:g}  斜直 {i.oblique:.1f}  L = {i.length:.1f}',112)
        label(2150+5000*j,y_ex-300,f'u={i.up:g}/{i.low:.1f}，双面侧焊每面 {i.diameter*coef.weld_factor:g}',88)
    pl(tiebars(),(10600,y_ex),'stirrup',.35,num=10)
    dim(10600-half_tie,y_ex-bottom-stR,10600+half_tie,y_ex-bottom-stR,(10600,y_ex-bottom-stR-220),k=.65)
    dim(10600-half_tie,y_ex-(top-stR),10600-half_tie,y_ex-(bottom+stR),(10600-half_tie-260,y_ex-h/2),90,k=.72,dec=1)
    label(11050,y_ex-600,f'N10  {spec(10)}  R{stR:g}（内径 {2*stR-bar.dt:g}）  135°钩尾 {hook_tail:g}  L = {steel[9]["length"]:.1f}',115)
    for j,idx in enumerate([9,11,12,13,14]):
        sy=-29750-j*560
        r=steel[idx-1]
        pl([(0,0),(r['length'],0)],(left_bar,sy),'rebar' if idx==9 else 'mesh',.42,num=idx)
        dim(left_bar,sy,left_bar+r['length'],sy,(left_bar+r['length']/2,sy+180),k=.72)
        label(left_bar+r['length']+260,sy,f"{r['id']}  {r['name']}  {spec(idx)}  L={r['length']:.0f}",95)

    # 模型空间右下角标题栏（位于全部直筋大样下方，与 N1~N14 互不干涉）
    bx0,by0,bw,bh=13800,-32750,8200,2000
    rect_m(bx0,by0,bw,bh,'border',.45)
    line(bx0+4400,by0,bx0+4400,by0-bh,'border',.25)
    line(bx0+4400,by0-1000,bx0+bw,by0-1000,'border',.20)
    label(bx0+2200,by0-650,drawing_title,180,TA.MIDDLE_CENTER,'text')
    label(bx0+2200,by0-1350,f'{info.school} {info.department}   {info.course}   第 {info.group} 组',105,TA.MIDDLE_CENTER,'text')
    label(bx0+6300,by0-500,f'设计：{info.name}   学号：{info.student}   班级：{info.className}',100,TA.MIDDLE_CENTER,'text')
    label(bx0+6300,by0-1500,f'指导：{info.teacher}   比例：1:1 (mm)   图号：S-01   {info.date}',100,TA.MIDDLE_CENTER,'text')

    doc.header['$EXTMIN']=(fx0-400,fy_top-fh-400,0);doc.header['$EXTMAX']=(fx0+fw+400,fy_top+400,0)
    doc.set_modelspace_vport(height=fh+1200,center=(fx0+fw/2,fy_top-fh/2))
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
