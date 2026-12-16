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
    ly=doc.layouts.get('S-01 A3')
    ly.page_setup(size=PLAN_SIZE,margins=(0,0,0,0),units='mm',scale=(1,1),name='ISO_A3')
    for vp in ly.query('VIEWPORT'):
        vp.dxf.layer='DEFPOINTS'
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
    def cad_dx(self,x1,x2,y,ref,txt=None,*,scale=1.0,sz=2.25,ext=True,outside=False,tx=None,ty=None,dec=0,col=AUX):
        """工程黑白水平尺寸标注：PDF 绘矢量尺寸，DXF 写关联 DIMENSION 实体。"""
        span=abs(x2-x1)
        if x1>x2: x1,x2=x2,x1
        p=self.pdf
        if ext:
            sign=1 if y>ref else -1
            for pos in (x1,x2):
                p.setStrokeColor(HexColor(SUB));p.setLineWidth(.13);p.setDash([])
                p.line(pos,self.h-(ref+sign*.65),pos,self.h-(y+sign*1.1))
        p.setStrokeColor(HexColor(SUB));p.setLineWidth(.15);p.setDash([])
        if outside or span<4.2:
            p.line(x1-2.2,self.h-y,x2+2.2,self.h-y)
            self.arrow(x1,y,0,1.45,SUB,dxf=False)
            self.arrow(x2,y,180,1.45,SUB,dxf=False)
        else:
            p.line(x1,self.h-y,x2,self.h-y)
            asz=min(1.8,span*.22)
            self.arrow(x1,y,180,asz,SUB,dxf=False)
            self.arrow(x2,y,0,asz,SUB,dxf=False)
        label_txt=f'{span*scale:.{dec}f}' if txt is None else str(txt)
        lx=(x1+x2)/2 if tx is None else tx
        ly_pos=(y-(sz*.66+.22)) if ty is None else ty
        self.text(lx,ly_pos,label_txt,sz,'c',col,ly='dim',dxf=False)
        if self.lo is not None:
            ov=dict(dimlfac=float(scale),dimtxt=sz*.76,dimasz=min(1.65,max(1.0,span*.22)) if not outside else 1.35,
                    dimexe=1.0,dimexo=.65,dimgap=.48,dimdec=dec,dimzin=8,dimdsep=ord('.'),dimtad=1,dimtih=0,dimtoh=0)
            kw=dict(base=self.xy(((x1+x2)/2,y)),p1=self.xy((x1,ref)),p2=self.xy((x2,ref)),
                    dimstyle='TBEAM_MM',override=ov,dxfattribs=attr('dim',.15))
            if txt is not None: kw['text']=str(txt)
            if tx is not None or ty is not None: kw['location']=self.xy((lx,ly_pos))
            self.lo.add_linear_dim(**kw).render()
    def cad_dy(self,y1,y2,x,ref,txt=None,*,scale=1.0,sz=2.25,side=-1,ext=True,outside=False,tx=None,ty=None,dec=0,col=AUX,rot=90):
        """工程黑白竖向尺寸标注：PDF 绘矢量尺寸，DXF 写关联 DIMENSION 实体。"""
        if y1>y2: y1,y2=y2,y1
        span=abs(y2-y1)
        p=self.pdf
        if ext:
            sign=1 if x>ref else -1
            for pos in (y1,y2):
                p.setStrokeColor(HexColor(SUB));p.setLineWidth(.13);p.setDash([])
                p.line(ref+sign*.65,self.h-pos,x+sign*1.1,self.h-pos)
        p.setStrokeColor(HexColor(SUB));p.setLineWidth(.15);p.setDash([])
        if outside or span<4.2:
            p.line(x,self.h-(y1-2.0),x,self.h-(y2+2.0))
            self.arrow(x,y1,90,1.4,SUB,dxf=False)
            self.arrow(x,y2,-90,1.4,SUB,dxf=False)
        else:
            p.line(x,self.h-y1,x,self.h-y2)
            asz=min(1.8,span*.22)
            self.arrow(x,y1,-90,asz,SUB,dxf=False)
            self.arrow(x,y2,90,asz,SUB,dxf=False)
        label_txt=f'{span*scale:.{dec}f}' if txt is None else str(txt)
        lx=(x+side*(sz*.72+.22)) if tx is None else tx
        ly_pos=(y1+y2)/2 if ty is None else ty
        self.text(lx,ly_pos,label_txt,sz,'c',col,angle=rot,ly='dim',dxf=False)
        if self.lo is not None:
            ov=dict(dimlfac=float(scale),dimtxt=sz*.76,dimasz=min(1.65,max(1.0,span*.22)) if not outside else 1.3,
                    dimexe=1.0,dimexo=.65,dimgap=.48,dimdec=dec,dimzin=8,dimdsep=ord('.'),dimtad=1,dimtih=0,dimtoh=0)
            kw=dict(base=self.xy((x,(y1+y2)/2)),p1=self.xy((ref,y1)),p2=self.xy((ref,y2)),angle=90,
                    dimstyle='TBEAM_MM',override=ov,dxfattribs=attr('dim',.15))
            if txt is not None: kw['text']=str(txt)
            if tx is not None or ty is not None: kw['location']=self.xy((lx,ly_pos))
            self.lo.add_linear_dim(**kw).render()
    def lead(self,pt,elbow,x,txt,sz=2.5,align='l',col=K,dot=False):
        ex,ey=elbow;px,py=pt
        self.poly([pt,elbow,(x,ey)],.15,col,'dim',dxf_fill=False)
        if dot:
            self.circle(px,py,.35,.06,col,col,'dim')
        else:
            self.arrow(px,py,math.degrees(math.atan2(py-ey,px-ex)),1.45,col)
        if align=='l': tx=min(ex,x)+.7
        elif align=='r': tx=max(ex,x)-.7
        else: tx=(ex+x)/2
        self.text(tx,ey-sz*.64,txt,sz,align,col=col,ly='text')
    def heading(self,x,y,num,t,sc=''):
        self.text(x,y,num,3.05,'l',BL,True)
        width=self.text(x+7.5,y,t,3.28,'l',DK,True)
        if sc:self.text(x+7.5+width+3,y,sc,2.52,'l',MUT)
    def view_title(self,xc,y,title,scale_txt=''):
        """公路桥梁施工图标准图名：居中图名 + 粗细双下划线 + 比例。"""
        w=self.text(xc-(4.5 if scale_txt else 0),y,title,3.0,'c',INK,True,ly='text')
        x0=xc-(4.5 if scale_txt else 0)-w/2-1.0
        x1=xc-(4.5 if scale_txt else 0)+w/2+1.0
        if scale_txt:
            sw=self.text(x1+2.2,y+.15,scale_txt,2.35,'l',AUX,ly='text')
            x1=x1+2.2+sw+.6
        self.line(x0,y+2.05,x1,y+2.05,.38,INK,ly='text')
        self.line(x0,y+2.75,x1,y+2.75,.14,AUX,ly='text')
    def sym_mark(self,x,y_top,y_bot):
        """GB/T 50001 对称符号：在对称轴上下两端绘平行短细线。"""
        for yy in (y_top,y_bot):
            for dy in (-.6,.6):
                self.line(x-1.8,yy+dy,x+1.8,yy+dy,.15,AUX,ly='axis')
    def cut_mark(self,x,y_top,y_bot,lbl,direction=1,*,bot_clear=0.0):
        """GB 50162 剖切符号：粗剖切位置线 + 垂直投射方向线 + 编号。"""
        s=1 if direction>=0 else -1
        # 上部剖切符
        self.line(x,y_top-1.0,x,y_top-4.4,.55,INK,ly='section')
        self.line(x,y_top-4.4,x+s*2.6,y_top-4.4,.55,INK,ly='section')
        self.text(x+s*4.1,y_top-4.4,lbl,2.65,'c',INK,True,ly='section')
        # 下部剖切符（支座处避开支座三角）
        yb=y_bot+1.0+bot_clear
        self.line(x,yb,x,yb+3.4,.55,INK,ly='section')
        self.line(x,yb+3.4,x+s*2.6,yb+3.4,.55,INK,ly='section')
        self.text(x+s*4.1,yb+3.4,lbl,2.65,'c',INK,True,ly='section')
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

def plan_half(S,x,y,scale,web=False):
    """S-01 专用半跨纵图（左半跨，右半对称）：纯黑白工程线宽分级，国标对称符号，零 WIPEOUT。"""
    def xy(pt):return (x+pt[0]/scale,y+pt[1]/scale)
    xm=x+H/scale; xe=x-a/scale; yb=y+h/scale
    # 混凝土轮廓（中粗实线）、翼板外缘投影（细实线）、翼板根部投影（虚线）
    S.poly([(xm,y),(xe,y),(xe,yb),(xm,yb)],.35,INK,'conc')
    S.line(xe,y+geo.edge/scale,xm,y+geo.edge/scale,.16,AUX,ly='conc')
    S.line(xe,y+geo.root/scale,xm,y+geo.root/scale,.14,SUB,(2.4,1.2),'hidden',lt='DASHED2',ltscale=.25)
    # 支座中心线、跨中对称轴（含国标对称符号）及梁水平中轴线
    S.cl(x,y-2.0,yb+4.2,.14,SUB)
    S.cl(xm,y-2.8,yb+3.2,.14,SUB)
    S.sym_mark(xm,y-1.6,yb+1.6)
    S.line(xe,y+h/(2*scale),xm,y+h/(2*scale),.12,FINE,(4.5,1.0,.6,1.0),'axis',lt='CENTER2',ltscale=.28)
    if web:
        for v in stirrups:
            if v<=H+1e-6:
                S.line(x+v/scale,y+(top-stR)/scale,x+v/scale,y+(bottom+stR)/scale,.12,FINE,ly='stirrup')
        for Y in waist_y:
            m=y+Y/scale
            S.line(xe+bar.first/scale,m,xm,m,.11,FINE,ly='mesh')
        for Y in extra_y:
            m=y+Y/scale
            S.line(xe+bar.first/scale,m,x+extra_end/scale,m,.20,SUB,ly='mesh')
        S.line(xe+bar.first/scale,y+bar.wing_long/scale,xm,y+bar.wing_long/scale,.14,AUX,ly='mesh')
        for station in bar.wing_stations:
            if station-a>H:break
            S.circle(x+(station-a)/scale,y+bar.wing_top/scale,.10,.08,SUB,SUB,'mesh')
    # 受力主筋与架立筋（粗实线）
    S.line(xe+bar.first/scale,y+top/scale,xm,y+top/scale,.34,INK,ly='rebar')
    for R in (r1,r2):
        S.poly([xy(p) for p in straightmain(R)],.42 if web else .46,INK,'rebar',dxf_fill=False)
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
        wt=(.40 if web else .46) if i.layer else (.28 if web else .32)
        col=INK if i.layer else AUX
        S.poly([xy(p) for p in profile(i)],wt,col,'rebar' if i.layer else 'slant',dxf_fill=False)
        if not web:
            ny,ox,oy=label_cfg.get(i.no,(750,-1.7,1.7))
            nx=i.up+ny-i.ytop
            S.text(x+nx/scale+ox,y+ny/scale+oy,'2'+i.id,2.25,'c',col,True,angle=-45,ly='barref')
            # 弯折焊接处短横线表示双面侧焊
            for X,Y,sign in [(i.up-i.cut,i.ytop,-1),(i.tang,i.y,1)]:
                for j in range(4):
                    xx=x+(X+sign*((j+.5)/4)*i.diameter*coef.weld_factor)/scale
                    S.line(xx,y+Y/scale-.42,xx,y+Y/scale+.42,.14,col,ly='rebar')
    S.pin(x,yb,.74,INK)
    return xm

def eng_table(S,x,y,widths,heights,rows,align=None,font=2.25):
    """纯黑白工程钢筋明细表：外框中粗线 0.35 mm，表头底线 0.25 mm，内分隔细线 0.13 mm。"""
    W=sum(widths);T=sum(heights);yc=y
    S.rect(x,y,W,T,.35,INK,ly='table')
    for j,(r,hh) in enumerate(zip(rows,heights)):
        xx=x
        if len(r)==1:
            # 合并通栏汇总行
            S.text(x+1.8,yc+hh/2,r[0],font+.05,'l',INK,bold=True,limit=W-3.6,ly='table')
        else:
            for k,(txt,ww) in enumerate(zip(r,widths)):
                if k:S.line(xx,yc,xx,yc+hh,.13,SUB,ly='table')
                alg='c' if (j==0 or not align) else align[k]
                tc=xx+{'c':ww/2,'l':1.2,'r':ww-1.2}[alg]
                S.text(tc,yc+hh/2,txt,font,alg,INK,bold=(j==0),limit=ww-(1.2 if alg=='c' else 1.8),ly='table')
                xx+=ww
        yc+=hh
        if j<len(rows)-1:
            S.line(x,yc,x+W,yc,.26 if j==0 or len(rows[j+1])==1 else .13,INK if j==0 or len(rows[j+1])==1 else SUB,ly='table')

def sectionview(S,x,y,u,scale=45,notes=True,*,show_height=False,show_flange=False):
    def mmxy(p):return x+p[0]/scale,y+p[1]/scale
    S.poly([mmxy(v) for v in Tshape()],.34,INK,'section',True,dxf_fill=False)
    S.poly([mmxy(v) for v in hoop()],.18,AUX,'stirrup',dxf_fill=False)
    S.line(x-(bi/2-bar.first)/scale,y+bar.wing_top/scale,x+(bi/2-bar.first)/scale,y+bar.wing_top/scale,.15,SUB,ly='mesh')
    for zz,yy,dia,num in getsection(u):
        r=max(dia*.5/scale,.13)
        S.circle(*mmxy((zz,yy)),r,.06,INK,INK,'rebar' if dia>=20 else 'mesh')
    if notes:
        # 翼板总宽 2100、腹板宽 200（真实关联标注）
        S.cad_dx(x-bi/(2*scale),x+bi/(2*scale),y-3.4,y,str(bi),scale=scale,sz=2.2)
        S.cad_dx(x-b/(2*scale),x+b/(2*scale),y+h/scale+2.2,y+h/scale,str(b),scale=scale,sz=2.2,outside=True,
                 tx=x,ty=y+h/scale+4.5)
        if show_height:
            # 梁高 1500 引出在左侧翼板外侧，绝不穿过翼板！
            hx=x-bi/(2*scale)-3.2
            S.line(x-bi/(2*scale)-.65,y,hx-1.1,y,.13,SUB,ly='dim')
            S.line(x-b/(2*scale)-.65,y+h/scale,hx-1.1,y+h/scale,.13,SUB,ly='dim')
            S.cad_dy(y,y+h/scale,hx,x-bi/(2*scale),str(h),scale=scale,sz=2.25,side=-1,ext=False)
        if show_flange:
            # 翼板外缘厚 80 与根部厚 160 引出在右侧翼板外侧，绝不穿过截面实体！
            rx=x+bi/(2*scale)
            fx1=rx+2.6
            S.line(rx+.65,y,fx1+5.6,y,.13,SUB,ly='dim')
            S.line(rx+.65,y+geo.edge/scale,fx1+1.1,y+geo.edge/scale,.13,SUB,ly='dim')
            S.cad_dy(y,y+geo.edge/scale,fx1,rx,str(geo.edge),scale=scale,sz=2.0,side=1,ext=False,outside=True,
                     tx=fx1+1.4,ty=y-2.3,rot=0)
            fx2=rx+7.2
            S.line(x+b/(2*scale)+.65,y+geo.root/scale,fx2+1.1,y+geo.root/scale,.13,SUB,ly='dim')
            S.cad_dy(y,y+geo.root/scale,fx2,rx,str(geo.root),scale=scale,sz=2.0,side=1,ext=False,outside=True,
                     tx=fx2-.4,ty=y+geo.root/scale+3.6,rot=0)
        if u==0:
            S.lead((x-half_tie/scale,y+12.0),(x-7.5,y+9.5),x-17.5,'N10',2.15,'l',AUX)
            S.lead((x-bar.side_z/scale,y+25.5),(x-8.0,y+21.0),x-17.5,'N14',2.15,'l',AUX)
            S.lead((x-z/scale,y+(h-rise[0])/scale),(x-6.5,y+29.0),x-17.5,'N1、N2',2.15,'l',AUX)
            S.lead((x+z/scale,y+top/scale),(x+11.5,y+8.5),x+20.5,'N9、N7',2.15,'r',AUX)
        if u==H/2:
            S.lead((x-z/scale,y+14.2),(x-8.0,y+11.5),x-20.5,'2N6 斜段',2.15,'l',AUX)
            S.lead((x-bar.side_z/scale,y+23.5),(x-9.5,y+25.5),x-20.5,'N11',2.15,'l',AUX)
        if u==H:
            S.lead((x-14.5,y+bar.wing_top/scale),(x-14.5,y+8.5),x-3.5,'N12、N13',2.15,'l',AUX)
            S.lead((x-z/scale,y+28.5),(x-7.5,y+25.5),x-19.5,'N1~N6',2.15,'l',AUX)

def hoop_bottom(depth):
    return ([(-half_tie,h-depth)]+seq(-z,bottom,stR,180,90)+
            seq(z,bottom,stR,90,0)+[(half_tie,h-depth)])

def lowerdetail(S,x,y,k,*,show_layers=False,show_stirrup_note=False):
    # 下缘局部，1:10。y 为底面。外径与箍筋线宽均按 1:10 实尺绘制，补全 56|88|56、200、50、层距 31.6 及钢筋编号。
    sc=10
    w=b/(2*sc)
    ht=23.0
    S.poly([(x-w,y-ht),(x-w,y),(x+w,y),(x+w,y-ht)],.32,INK,'section',dxf_fill=False)
    # 顶部折断线（标准工程折断符）
    S.poly([(x-w-.8,y-ht),(x-2.0,y-ht),(x-.8,y-ht-1.1),(x+.8,y-ht+1.1),(x+2.0,y-ht),(x+w+.8,y-ht)],.15,SUB,'dim',dxf_fill=False)
    S.poly([(x+xx/sc,y+(yy-h)/sc) for xx,yy in hoop_bottom(ht*sc - bar.dt/2)],bar.dt/sc,AUX,'stirrup',dxf_fill=False)
    for sign in (-1,1):
        S.circle(x+sign*bar.side_z/sc,y-(h-waist_y[-1])/sc,bar.dw/(2*sc)-.03,.08,INK,INK,'mesh')
        for j in range(k):
            S.circle(x+sign*z/sc,y-rise[j]/sc,bar.do/(2*sc)-.03,.08,INK,INK,'rebar')
    # 闭合横向尺寸链：56 | 88 | 56 及总宽 200
    side_m=b/2-z
    S.cad_dx(x-w,x-z/sc,y+3.2,y,f'{side_m:g}',scale=sc,sz=1.95)
    S.cad_dx(x-z/sc,x+z/sc,y+3.2,y-bar.a1/sc,f'{2*z:g}',scale=sc,sz=1.95)
    S.cad_dx(x+z/sc,x+w,y+3.2,y,f'{side_m:g}',scale=sc,sz=1.95)
    S.cad_dx(x-w,x+w,y+7.2,y,str(b),scale=sc,sz=2.05)
    # 底层主筋中心距底 50
    S.cad_dy(y-bar.a1/sc,y,x+w+2.8,x+z/sc,f'{bar.a1:g}',scale=sc,sz=2.0,side=1)
    if show_stirrup_note:
        S.text(x-w-4.5,y-14.5,f'N10 φ{bar.dt:g}',1.9,'r',AUX,ly='text')
        S.line(x-half_tie/sc-.4,y-14.5,x-w-4.0,y-14.5,.13,SUB,ly='dim')
    if show_layers:
        # 跨中详图补充层距 31.6 及 N1~N6、N11 标注（与 5×31.6 互不干扰）
        S.cad_dy(y-rise[k-1]/sc,y-rise[0]/sc,x-w-2.8,x-z/sc,f'{k-1}×{bar.do:g}',scale=sc,sz=1.9,side=-1)
        S.text(x+w+5.8,y-13.5,f'N1~N{k}',1.95,'l',AUX,ly='text')
        S.line(x+z/sc+1.6,y-rise[3]/sc,x+w+5.4,y-13.5,.13,SUB,ly='dim')
        S.text(x+w+5.8,y-20.0,f'N11 φ{bar.dw:g}',1.9,'l',AUX,ly='text')
        S.line(x+bar.side_z/sc+.3,y-(h-waist_y[-1])/sc,x+w+5.4,y-20.0,.13,SUB,ly='dim')

def paper():
    doc,lo=paperdoc()
    S=Sheet(OUT/PLAN,*PLAN_SIZE,'S-01  '+drawing_title,lo)
    # 严格按 GB 50162 / GB/T 50001 A3（3 号图幅）：外图幅 420×297，内图框左装订边 25、上右下各 5。
    S.rect(.15,.15,PLAN_SIZE[0]-.3,PLAN_SIZE[1]-.3,.14,SUB,ly='border')
    S.rect(25,5,390,287,.70,INK,ly='border')

    # ==================== 1. 主梁模板立面图 1:100 ====================
    x0=39.0; y1=16.5; sc1=100.0
    left1=x0+a/sc1; right1=left1+L/sc1; mid1=(left1+right1)/2
    S.rect(x0,y1,L0/sc1,h/sc1,.35,INK,ly='conc')
    S.line(x0,y1+geo.edge/sc1,x0+L0/sc1,y1+geo.edge/sc1,.18,AUX,ly='conc')
    S.line(x0,y1+geo.root/sc1,x0+L0/sc1,y1+geo.root/sc1,.14,SUB,(2.4,1.2),'hidden',lt='DASHED2',ltscale=.25)
    for ux in (left1,right1):
        S.cl(ux,y1-2.0,y1+h/sc1+4.5,.13,SUB)
        S.pin(ux,y1+h/sc1,.72,INK)
    S.cl(mid1,y1-2.2,y1+h/sc1+2.0,.13,SUB)
    # 预拱度抛物线示意（居中置于腹板下部，线型虚线与模板实线区分）
    cam_base=y1+12.2
    S.line(left1,cam_base,right1,cam_base,.12,FINE,(3.5,1.0,.6,1.0),'axis',lt='CENTER2',ltscale=.25)
    S.poly([(left1+m/sc1,cam_base-deform['adopt']*shape(m)/10) for m in span_points()],.20,SUB,'hidden',dxf_fill=False)
    S.text(mid1,y1+5.6,f"预拱度：跨中 {deform['adopt']:.1f}，1/4跨 {deform['quarter']:.1f}（二次抛物线，支点为0，竖向放大10倍）",
           2.15,'c',AUX,ly='text')
    # 模板图闭合尺寸标注：19960 / 180 + 19600 + 180 / 1500
    S.cad_dx(x0,x0+L0/sc1,y1-4.8,y1,str(L0),scale=sc1,sz=2.3)
    S.cad_dx(x0,left1,y1+h/sc1+6.2,y1+h/sc1,f'{a:g}',scale=sc1,sz=2.05,outside=True,tx=x0-3.2,ty=y1+h/sc1+4.4)
    S.cad_dx(left1,right1,y1+h/sc1+6.2,y1+h/sc1,f'{L}（计算跨径）',scale=sc1,sz=2.25)
    S.cad_dx(right1,x0+L0/sc1,y1+h/sc1+6.2,y1+h/sc1,f'{a:g}',scale=sc1,sz=2.05,outside=True,tx=x0+L0/sc1+3.2,ty=y1+h/sc1+4.4)
    S.cad_dy(y1,y1+h/sc1,x0+L0/sc1+4.5,x0+L0/sc1,str(h),scale=sc1,sz=2.25,side=1)
    S.view_title(mid1,y1+h/sc1+11.2,'主梁模板立面图','1:100')

    # ==================== 2. 主梁纵剖面配筋图（左半跨，右半对称） 1:50 ====================
    x2=39.0+a/50; y2=62.5; sc2=50.0
    xm2=plan_half(S,x2,y2,sc2,web=True)
    # 规范剖切符号 1-1（支座）、2-2（四分点）、3-3（跨中），含投射方向折线
    S.cut_mark(x2,y2,y2+h/sc2,'1',1,bot_clear=2.2)
    S.cut_mark(x2+H/(2*sc2),y2,y2+h/sc2,'2',1)
    S.cut_mark(xm2,y2,y2+h/sc2,'3',-1)
    # 全部钢筋引出标注均置于梁顶空白带，互不遮挡箍筋或斜筋
    S.lead((x2+900/sc2,y2+top/sc2),(x2+650/sc2,y2-4.3),x2+1900/sc2,f'2N9 Φ{d9:g}架立',2.0,'l',AUX)
    S.lead((x2+1850/sc2,y2+extra_y[0]/sc2),(x2+2250/sc2,y2-4.3),x2+3550/sc2,f'N14 每侧加{len(extra_y)}φ{bar.dw:g}',2.0,'l',AUX)
    S.lead((x2+3700/sc2,y2+420/sc2),(x2+3900/sc2,y2-4.3),x2+4680/sc2,f'N10 φ{bar.dt:g}U箍',2.0,'l',AUX)
    S.lead((x2+5650/sc2,y2+waist_y[0]/sc2),(x2+5500/sc2,y2-4.3),x2+7050/sc2,f'N11 每侧{len(waist_y)}φ{bar.dw:g}通长',2.0,'l',AUX)
    S.lead((x2+7500/sc2,y2+bar.wing_top/sc2),(x2+7350/sc2,y2-4.3),x2+9350/sc2,
           f'N12 Φ{bar.d12:g}@{bar.wing_pitch}  N13 {spec(13)}',2.0,'l',AUX)
    # 纵剖面闭合尺寸链：顶部半梁长 9980；左侧梁高 1500；底部首箍 30 + 17×100=1700 + 55×150=8250（=9980）
    S.cad_dx(x2-a/sc2,xm2,y2-9.5,y2,f'{L0//2}（半梁长，右半对称）',scale=sc2,sz=2.25)
    S.cad_dy(y2,y2+h/sc2,x2-a/sc2-5.8,x2-a/sc2,str(h),scale=sc2,sz=2.25,side=-1)
    first_x=x2+left_bar/sc2
    split_x=x2+shear.uchange/sc2
    y2_dim=y2+h/sc2+10.2
    S.cad_dx(x2-a/sc2,first_x,y2_dim,y2+h/sc2,f'{bar.first:g}',scale=sc2,sz=2.0,outside=True,
             tx=x2-a/sc2-3.2,ty=y2_dim-1.6)
    S.cad_dx(first_x,split_x,y2_dim,y2+h/sc2,f'{shear.n1}×{shear.sv1:g}={shear.n1*shear.sv1:g}',scale=sc2,sz=2.15)
    S.cad_dx(split_x,xm2,y2_dim,y2+h/sc2,f'{shear.n2}×{shear.sv2:g}={shear.n2*shear.sv2:g}',scale=sc2,sz=2.2)
    S.view_title((x2-a/sc2+xm2)/2,y2_dim+4.8,'主梁纵剖面配筋图（左半跨）','1:50')

    # ==================== 3. 弯起钢筋及斜筋布置图（与纵剖面严格上下对齐） 1:50 ====================
    y3=118.5
    xm3=plan_half(S,x2,y3,sc2,web=False)
    S.text(x2+7600/sc2,y3+4.0,f'2N9  Φ{d9:g} 架立筋',2.15,'c',INK,ly='text')
    S.text(x2+7700/sc2,y3+20.2,f'N1、N2  4Φ{d:g} 通长（两端90°上弯）',2.1,'c',AUX,ly='text')
    S.text(x2+7700/sc2,y3+24.2,f'跨中主筋 {main_spec(H)}（{scheme.columns}列{len(rise)}层）',2.15,'c',INK,True,ly='text')
    # 45° 弯起角度示意
    n6=primary[-1]
    ax6=x2+n6.low/sc2; ay6=y3+n6.y/sc2
    S.poly(seq(ax6,ay6,4.2,180,225,12),.14,SUB,'dim',dxf_fill=False)
    S.text(ax6-5.2,ay6-1.8,'45°',2.0,'r',AUX,ly='dim')
    S.text(xm3-4.8,y3-2.5,'斜段均45°，弯点尺寸按切线交点计，支座中心 u=0',2.05,'r',SUB,ly='text')
    S.cad_dy(y3,y3+h/sc2,x2-a/sc2-5.8,x2-a/sc2,str(h),scale=sc2,sz=2.25,side=-1)
    y3_d1=y3+h/sc2+6.2; y3_d2=y3_d1+5.6
    S.cad_dx(x2-a/sc2,x2,y3_d1,y3+h/sc2,f'{a:g}',scale=sc2,sz=2.0,outside=True,tx=x2-a/sc2-3.0,ty=y3_d1-1.6)
    s=0
    for i in primary+[None]:
        endpos=i.low if i else H
        S.cad_dx(x2+s/sc2,x2+endpos/sc2,y3_d1,y3+h/sc2,str(round(endpos-s)),scale=sc2,sz=2.15)
        s=endpos
    S.cad_dx(x2,xm3,y3_d2,y3_d1,f'{H:g}（半计算跨径）',scale=sc2,sz=2.25)
    S.view_title((x2-a/sc2+xm3)/2,y3_d2+5.0,'主梁弯起钢筋及斜筋布置图（左半跨）','1:50')

    # ==================== 4. 钢筋大样图（N1～N14 逐号独立展开并直接标注尺寸） ====================
    # 4.1 左侧主筋区（x=28..175，y=177..282）：阶梯展开 N6、N5、N4、N3（半跨对称）及通长上弯 N2、N1
    x_sym=173.5
    S.cl(x_sym,180.5,240.5,.13,SUB)
    S.sym_mark(x_sym,181.5,239.5)
    S.text(28.5,181.5,f'N3~N6 弯起主筋（每号2根，左右对称，弯弧 R{primary[0].R:g}）',2.15,'l',INK,True,ly='text')
    S.text(28.5,185.6,f'上直 {bar.tail:g}（{coef.top_leg:g}d），焊N9每面 {d*coef.weld_factor:g}；底直段取两切点间距',2.0,'l',SUB,ly='text')
    S.text(28.5,189.6,f'N3 上端距支座中心 {primary[0].start:.2f}（向跨中）',2.0,'l',SUB,ly='text')

    # 按 N6 -> N5 -> N4 -> N3 自上而下、自右向左错落阶梯展开（严格参照范图布局）
    for idx_rev,i in enumerate(reversed(primary)):
        xt0=92.0-idx_rev*19.5
        yt=184.5+idx_rev*13.0
        drop=11.0; tail_l=6.8; r_arc=2.0; c_arc=r_arc*tan(pi/8)
        xt1=xt0+tail_l
        xb=xt1+drop; yb_bar=yt+drop
        pts=[(xt0,yt)]+seq(xt1-c_arc,yt+r_arc,r_arc,-90,-45,10)+seq(xb+c_arc,yb_bar-r_arc,r_arc,135,90,10)+[(x_sym,yb_bar)]
        S.poly(pts,.44,INK,'rebar',dxf_fill=False)
        # 上直段 280 标注（首排 N6 与末排 N3 标尺寸线，其余直注 280 保持清爽）
        S.line(xt0,yt-.5,xt0,yt-2.4,.12,SUB,ly='dim')
        S.line(xt1,yt-.5,xt1,yt-2.4,.12,SUB,ly='dim')
        S.line(xt0,yt-1.8,xt1,yt-1.8,.13,SUB,ly='dim')
        S.text((xt0+xt1)/2,yt-3.1,f'{bar.tail:g}',1.85,'c',AUX,ly='dim')
        # 135° 内角弧标注
        S.poly(seq(xb,yb_bar,3.4,225,360,12),.13,SUB,'dim',dxf_fill=False)
        S.text(xb+1.8,yb_bar-3.3,'135°',1.8,'l',AUX,ly='dim')
        # 沿斜段平行标注：编号 + 斜直段长
        mx=(xt1+xb)/2; my=(yt+yb_bar)/2
        S.text(mx-1.7,my+1.5,f'2{i.id}',2.1,'c',INK,True,angle=-45,ly='barref')
        S.text(mx+1.6,my-1.4,f'{i.oblique:.1f}',1.9,'c',AUX,angle=-45,ly='dim')
        # 下部底直段 + 上下折点 u + 单根全长 L
        mid_bot=(xb+x_sym)/2
        S.text(mid_bot,yb_bar-2.0,f'底直 {i.straight:.1f}   (u={i.up:.1f} / {i.low:.0f})   L={i.length:.0f}',
               1.95,'c',INK,limit=x_sym-xb-7.0,ly='dim')

    # N2、N1 通长主筋独立大样（两端同心 90° 上弯，标齐竖直段 1252.6、底直段 19624、R84 / R115.6）
    for idx_s,(no,rr,y_top_s) in enumerate([(2,r2,245.5),(1,r1,264.0)]):
        row_s=steel[no-1]
        leg_h=10.0; xL=38.0; xR=170.0; rc=1.9 if no==2 else 2.5
        yB=y_top_s+leg_h
        pts=[(xL,y_top_s)]+seq(xL+rc,yB-rc,rc,180,90,10)+seq(xR-rc,yB-rc,rc,90,0,10)+[(xR,y_top_s)]
        S.poly(pts,.46,INK,'rebar',dxf_fill=False)
        # 左侧竖直段 1252.6 尺寸标注
        S.line(xL-.5,y_top_s,xL-4.8,y_top_s,.12,SUB,ly='dim')
        S.line(xL-.5,yB,xL-4.8,yB,.12,SUB,ly='dim')
        S.line(xL-3.8,y_top_s,xL-3.8,yB,.13,SUB,ly='dim')
        S.arrow(xL-3.8,y_top_s,-90,1.2,SUB); S.arrow(xL-3.8,yB,90,1.2,SUB)
        S.text(xL-5.4,(y_top_s+yB)/2,f'{bar.endleg:g}',1.9,'c',AUX,angle=90,ly='dim')
        # 底部直段 19624 标注及规格信息
        S.text((xL+xR)/2,yB-5.8,f'2{row_s["id"]}  Φ{d:g}   R{rr:g}   L={row_s["length"]:.1f}（起弧切点支座外{-endxc:g}，两端90°上弯接N9）',
               2.0,'c',INK,bold=False,limit=xR-xL-8,ly='text')
        S.text((xL+xR)/2,yB+2.4,f'底直段 {bar.zerox:g}',2.0,'c',AUX,ly='dim')

    # 4.2 右侧大样区（x=179..247，y=179..282）：N7、N8 独立斜筋大样 + N10 U箍大样 + N9/N11~N14 直筋大样
    for j,i in enumerate(extras):
        yb0=182.5+j*20.5
        xt0=180.5; tail_u=5.5; drop_e=9.0; tail_l=7.5; re=1.8; ce=re*tan(pi/8)
        xt1=xt0+tail_u; xb=xt1+drop_e; ybb=yb0+drop_e
        pts=[(xt0,yb0)]+seq(xt1-ce,yb0+re,re,-90,-45,10)+seq(xb+ce,ybb-re,re,135,90,10)+[(xb+tail_l,ybb)]
        S.poly(pts,.36,INK,'slant',dxf_fill=False)
        S.text(xt0+tail_u/2,yb0-2.0,f'{i.legs:g}',1.85,'c',AUX,ly='dim')
        S.text(xb+tail_l/2,ybb+2.1,f'{i.straight:g}',1.85,'c',AUX,ly='dim')
        S.text((xt1+xb)/2-1.5,(yb0+ybb)/2+1.4,f'{i.oblique:.1f}',1.8,'c',AUX,angle=-45,ly='dim')
        S.poly(seq(xb,ybb,2.8,225,360,10),.12,SUB,'dim',dxf_fill=False)
        S.text(xb+1.5,ybb-2.8,'135°',1.7,'l',AUX,ly='dim')
        # 旁注精确参数（保持与计算书逐项一致）
        tx=205.5
        S.text(tx,yb0+.5,f'{i.id}  {spec(i.no)}  R{i.R:g}  L={i.length:.1f}',2.05,'l',INK,True,limit=41.5,ly='text')
        S.text(tx,yb0+4.5,f'u={i.up:g} / {i.low:.1f}，距轴 {bar.z7 if i.no==7 else zaux:g}',1.9,'l',AUX,limit=41.5,ly='text')
        S.text(tx,yb0+8.4,f'顶距 {i.ytop:.1f} / {i.y:.1f}，焊每面 {i.diameter*coef.weld_factor:g}',1.9,'l',SUB,limit=41.5,ly='text')
        S.text(tx,yb0+12.2,'上焊N9，下焊' + ('N2' if i.no==7 else 'N5') + '内侧',1.85,'l',SUB,limit=41.5,ly='text')

    # N10 双肢 U 箍独立大样
    y_u0=225.0; y_u1=245.5; x_u0=186.0; x_u1=197.0; ru=2.4
    S.poly([(189.0,y_u0+4.3),(192.2,y_u0+1.1)]+seq(x_u1-ru,y_u0+ru,ru,225,360,10)+
           seq(x_u1-ru,y_u1-ru,ru,0,90,10)+seq(x_u0+ru,y_u1-ru,ru,90,180,10)+
           seq(x_u0+ru,y_u0+ru,ru,180,315,10)+[(194.0,y_u0+4.3)],.34,INK,'stirrup',dxf_fill=False)
    # 标注宽 128 与高 1422.4
    S.line(x_u0,y_u1+.6,x_u0,y_u1+5.0,.12,SUB,ly='dim')
    S.line(x_u1,y_u1+.6,x_u1,y_u1+5.0,.12,SUB,ly='dim')
    S.line(x_u0,y_u1+4.0,x_u1,y_u1+4.0,.13,SUB,ly='dim')
    S.arrow(x_u0,y_u1+4.0,180,1.2,SUB); S.arrow(x_u1,y_u1+4.0,0,1.2,SUB)
    S.text((x_u0+x_u1)/2,y_u1+2.5,f'{bar.stW:g}',1.9,'c',AUX,ly='dim')
    S.line(x_u0-.6,y_u0,x_u0-4.4,y_u0,.12,SUB,ly='dim')
    S.line(x_u0-.6,y_u1,x_u0-4.4,y_u1,.12,SUB,ly='dim')
    S.line(x_u0-3.4,y_u0,x_u0-3.4,y_u1,.13,SUB,ly='dim')
    S.arrow(x_u0-3.4,y_u0,-90,1.2,SUB); S.arrow(x_u0-3.4,y_u1,90,1.2,SUB)
    S.text(x_u0-5.0,(y_u0+y_u1)/2,f'{bar.stH:g}',1.9,'c',AUX,angle=90,ly='dim')
    for j,t in enumerate([f'N10  {spec(10)}  L={steel[9]["length"]:.1f}',
                          f'中心线尺寸，R{stR:g}（内径 {2*stR-bar.dt:g}）',
                          f'两端 135° 弯钩，直尾各 {hook_tail:g}',
                          '钩尾沿梁长前后错开']):
        S.text(202.0,y_u0+2.5+j*5.2,t,2.0 if j==0 else 1.92,'l',INK if j==0 else AUX,bold=(j==0),limit=43.5,ly='text')

    # N9、N11、N12、N13、N14 直筋独立大样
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
    for j,(no,desc) in enumerate(straight_info.items()):
        yy=256.5+j*5.4
        r_st=steel[no-1]
        S.text(179.0,yy,f'N{no} {spec(no)}',1.92,'l',INK,True,ly='text')
        # 直筋大样及两端起止短线 + 长度标注
        bx0,bx1=195.0,206.0
        S.line(bx0,yy+.8,bx1,yy+.8,.34,INK,ly='rebar' if no==9 else 'mesh')
        S.line(bx0,yy+.1,bx0,yy+1.5,.14,INK,ly='dim')
        S.line(bx1,yy+.1,bx1,yy+1.5,.14,INK,ly='dim')
        S.text((bx0+bx1)/2,yy-1.2,f'{r_st["length"]:.0f}',1.8,'c',AUX,ly='dim')
        S.text(207.5,yy,desc,1.86,'l',AUX,limit=38.0,ly='text')

    S.view_title(138.0,287.2,'钢筋大样图（中心线尺寸，单位：mm）')

    # ==================== 5. 主梁横断面配筋图 1:45 及下缘详图 1:10 ====================
    sc_s=45.0; y_sec=16.5
    sec_xs=(277.5,329.0,380.5)
    for j,((ux,number,title,t2),xx) in enumerate(zip(sections,sec_xs)):
        sectionview(S,xx,y_sec,ux,scale=sc_s,show_height=(j==0),show_flange=(j==2))
        # 断面编号带标准双横线
        tw=S.text(xx,59.2,f'{number}  {title}',2.55,'c',INK,True,ly='text')
        S.line(xx-tw/2-.8,61.0,xx+tw/2+.8,61.0,.32,INK,ly='text')
        S.line(xx-tw/2-.8,61.6,xx+tw/2+.8,61.6,.12,AUX,ly='text')
        lowerdetail(S,xx,88.8,layers(ux,True),show_layers=(j==2),show_stirrup_note=(j==1))
        S.text(xx,99.6,t2,2.15,'c',INK,True,ly='text')
    S.text(330.0,103.6,'横断面配筋 1:45　　下缘钢筋排列局部详图 1:10（单位：mm）',2.15,'c',SUB,ly='text')

    # ==================== 6. T 形主梁钢筋明细表 ====================
    S.text(332.5,109.2,'T 形主梁钢筋明细表',2.9,'c',INK,True,ly='text')
    S.text(412.5,109.4,'直径 mm  长度 m  质量 kg',1.95,'r',SUB,ly='text')
    t_rows=[['编号','部位','级别','直径','根数','单长','总长','单位重','总质量']]
    for r in steel:
        t_rows.append([r['id'],r['name'],r['mat'],str(r['d']),str(r['num']),
                       f"{r['length']/1000:.3f}",f"{r['lm']:.3f}",f"{r['unit']:.4f}",f"{r['kg']:.2f}"])
    t_rows.append([f'分级小计：{HR}  {mass[HR]:.2f} kg　　{HP}  {mass[HP]:.2f} kg'])
    t_rows.append([f'一片主梁钢筋合计：{total:.2f} kg　　{info.concrete} 混凝土净量：{vol:.5f} m³'])
    eng_table(S,252.0,111.8,[11,20,18,10,10,20,22,25,25],[5.2]+[4.65]*len(steel)+[4.8,5.0],
              t_rows,align='clccrrrrr',font=2.15)
    S.text(252.0,194.2,'注：钢筋净量按未舍入中心线长计，未含接头增量、损耗及横隔梁。',2.0,'l',SUB,ly='text')

    # ==================== 7. 设计说明 ====================
    S.text(252.0,200.8,'设计说明',2.75,'l',INK,True,ly='text')
    S.line(252.0,202.6,264.5,202.6,.34,INK,ly='text')
    S.line(252.0,203.2,264.5,203.2,.12,AUX,ly='text')
    notes=[
        '本图尺寸除注明外均以毫米（mm）计，各视图比例见图名；预制内梁，Ⅱ类环境，100年，安全等级二级。',
        f'主梁采用 {info.concrete} 混凝土；钢筋 Φ 为 {HR}，φ 为 {HP}；主筋采用焊接钢筋骨架。',
        f"最外层净保护层不小于 {load.cover_min:g}；主筋两列中心距 {2*z:g}，层距 {bar.do:g}，N1中心距底 {bar.a1:g}（箍底净保护层 {data['保护层与净距']['bottom']:.1f}）。",
        f'N11、N14 置于箍筋外侧（距肋轴 {bar.side_z:g}，距梁端 {bar.first:g} 起）；N12、N13 距梁顶 {bar.wing_top:g}、{bar.wing_long:g}，均为构造筋。',
        f'弯折处双面侧焊，每面 {coef.weld_factor:g}d（d为斜筋直径）；纵筋间短焊缝 {coef.weld_short_factor:g}d（单面加倍）；异径侧焊工艺另核。',
        '纵向接长优先闪光对焊并避开高应力区；35d 且不小于 500 区段内受拉接头截面面积 ≤50%。',
        f'N1、N2 伸过支座上弯；N3 上端距支座中心 {primary[0].start:.2f}（向跨中），N7 上直 {extras[0].legs:g}；两端对称，严禁浮筋。',
        f'起吊按距两端 {hoist.lift:g} 对称吊点验算整体受力，达设计强度后起吊，支点预拱为零；题设 {info.concrete} 及翼缘端厚 {geo.edge} 与规范差异详计算书第 8.2 节（本图仅供课设）。',
    ]
    for j,t in enumerate(notes):
        yy=207.2+j*6.6
        S.text(252.0,yy,f'{j+1}.',2.15,'l',INK,True,ly='text')
        S.text(256.2,yy,t,2.15,'l',AUX,limit=157.0,ly='text')

    # ==================== 8. 标准工程标题栏（右下角 164 × 28 mm） ====================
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
        ('设计',info.name,'比例','图示'),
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
