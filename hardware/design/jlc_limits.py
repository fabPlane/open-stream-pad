"""Measure the board against JLCPCB's published limits (pages read 22 Dec 2026)."""
import re,sys,math
from pathlib import Path
from collections import defaultdict
from shapely.geometry import Point,LineString,Polygon,box
from shapely.affinity import rotate,translate
from shapely.strtree import STRtree
t=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'board.kicad_pcb').read_text()
def parse(s):
    out=[[]];i=0
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|\(|\)|[^\s()"]+',s):
        k=m.group(0)
        if k=='(':n=[];out[-1].append(n);out.append(n)
        elif k==')':out.pop()
        else:out[-1].append(m.group(1) if m.group(1) is not None else k)
    return out[0][0]
b=parse(t)
def g(n,k):return [x for x in n if isinstance(x,list) and x and x[0]==k]
def one(n,k):
    r=g(n,k);return r[0] if r else None
fl=lambda a:[float(v) for v in a]
def shape(kind,w,h):
    if kind=='circle':return Point(0,0).buffer(w/2,64)
    if kind=='oval':
        r=min(w,h)/2;d=(max(w,h)/2-r)
        return (LineString([(-d,0),(d,0)]) if w>h else LineString([(0,-d),(0,d)])).buffer(r,64) if d>1e-9 else Point(0,0).buffer(r,64)
    return box(-w/2,-h/2,w/2,h/2)
items=[];holes=[];pads=[];text=[]
for f in g(b,'footprint'):
    ref=[p[2] for p in g(f,'property') if p[1]=='Reference'][0];tf=one(f,'transform');at=(fl(one(tf,'translate')[1:])+[float(one(tf,'rotate')[1])]) if tf else fl(one(f,'at')[1:]);a=at[2] if len(at)>2 else 0
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for p in g(f,'pad'):
        num,typ,kind=p[1],p[2],p[3];pa=fl(one(p,'at')[1:]);w,h=fl(one(p,'size')[1:])
        x=at[0]+pa[0]*c+pa[1]*s;y=at[1]-pa[0]*s+pa[1]*c;ang=pa[2] if len(pa)>2 else 0
        pl=lambda q:translate(rotate(q,-ang,origin=(0,0)),x,y)
        net=(one(p,'net') or ['','',''])[-1];lay=one(p,'layers')[1:];poly=pl(shape(kind,w,h))
        d=one(p,'drill')
        if d:
            q=d[1:];q=[v for v in q if not isinstance(v,list)]
            hw=(float(q[1]),float(q[2])) if q[0]=='oval' else (float(q[0]),)*2
            holes.append((f'{ref}.{num}',typ,net,pl(shape('oval' if hw[0]!=hw[1] else 'circle',*hw)),poly,hw))
        cu=[l for l in ('F.Cu','B.Cu') if l in lay or '*.Cu' in lay]
        if typ!='np_thru_hole':
            for l in cu:items.append((l,net,f'{ref}.{num}',poly,'pth' if d else 'smd'))
        pads.append((ref,num,net,poly,lay,d is not None))
vias=[]
for v in g(b,'via'):
    x,y=fl(one(v,'at')[1:]);dd=float(one(v,'size')[1]);h=float(one(v,'drill')[1]);n=one(v,'net')[-1]
    vias.append((x,y,dd,h,n));holes.append((f'via@{x},{y}','via',n,Point(x,y).buffer(h/2,64),Point(x,y).buffer(dd/2,64),(h,h)))
    for l in('F.Cu','B.Cu'):items.append((l,n,f'via@{x},{y}',Point(x,y).buffer(dd/2,64),'via'))
ws=defaultdict(int)
for v in g(b,'segment'):
    a0=fl(one(v,'start')[1:]);a1=fl(one(v,'end')[1:]);w=float(one(v,'width')[1]);ws[w]+=1
    items.append((one(v,'layer')[1],one(v,'net')[-1],f'track{a0}',LineString([a0,a1]).buffer(w/2,32),'track'))
R=[]
def rep(name,val,lim,who=''):R.append((name,val,lim,who))
rep('track width',min(ws),.10)
for l in('F.Cu','B.Cu'):
    it=[i for i in items if i[0]==l];tr=STRtree([i[3] for i in it]);best={}
    for k,i in enumerate(it):
        for j in tr.query(i[3].buffer(.6)):
            if j<=k:continue
            o=it[j]
            if o[1]==i[1] and i[1]:continue
            key='-'.join(sorted((i[4],o[4])));d=i[3].distance(o[3])
            if d<best.get(key,(9,))[0]:best[key]=(d,i[2]+' / '+o[2])
    lim={'track-track':.10,'pth-track':.10,'smd-track':.10,'track-via':.10,'smd-smd':.15,'smd-via':.10,'via-via':.10,'pth-via':.10,'pth-smd':.10,'pth-pth':.10}
    for k,v in sorted(best.items()):rep(f'{l} copper gap {k}',v[0],lim.get(k,.1),v[1])
    # hole wall to other-net copper
    cop=it
    for typ,limit in(('via',.2),('thru_hole',.28),('np_thru_hole',.2)):
        m=(9,'')
        for h in holes:
            if h[1]!=typ:continue
            for j in tr.query(h[3].buffer(1)):
                o=it[j]
                if o[2]==h[0] or (o[1]==h[2] and h[2]):continue
                d=h[3].distance(o[3])
                if d<m[0]:m=(d,h[0]+' / '+o[2])
        if m[0]<9:rep(f'{l} {typ} hole wall to other-net copper',m[0],limit,m[1])
def ring(h):return h[4].exterior.distance(h[3].exterior) if h[4].contains(h[3]) else -1
for typ,limit in(('via',.05),('thru_hole',.18)):
    m=min((ring(h),h[0]) for h in holes if h[1]==typ);rep(f'{typ} annular ring',m[0],limit,m[1])
rep('via hole',min(v[3] for v in vias),.15);rep('via diameter',min(v[2] for v in vias),.25)
print('via sizes',sorted({(v[2],v[3]) for v in vias}),'track widths',dict(ws))
for h in holes:
    if h[5][0]!=h[5][1]:rep(f'slot {h[0]} width',min(h[5]),.5);rep(f'slot {h[0]} length/width',max(h[5])/min(h[5]),2)
tr=STRtree([h[3] for h in holes]);m={}
for k,h in enumerate(holes):
    for j in tr.query(h[3].buffer(1.5)):
        if j<=k:continue
        o=holes[j];key='via-via' if h[1]==o[1]=='via' else 'pad/other';d=h[3].distance(o[3])
        if d<m.get(key,(9,))[0]:m[key]=(d,h[0]+' / '+o[0])
for k,v in m.items():rep('hole to hole '+k,v[0],.2 if k=='via-via' else .45,v[1])
# solder mask web between openings (mask 1:1)
mk=[(f'{p[0]}.{p[1]}',p[3]) for p in pads if any(x in p[4] for x in('F.Mask','*.Mask'))]
tr=STRtree([x[1] for x in mk]);m=(9,'')
for k,x in enumerate(mk):
    for j in tr.query(x[1].buffer(.5)):
        if j<=k:continue
        d=x[1].distance(mk[j][1])
        if d<m[0]:m=(d,x[0]+' / '+mk[j][0])
rep('front mask web',m[0],.10,m[1])
# via hole relative to SMD pads (solder wicking) and edge
sm=[(f'{p[0]}.{p[1]}',p[3]) for p in pads if not p[5] and any(x in p[4] for x in('F.Mask',))]
m=min((Point(v[0],v[1]).buffer(v[3]/2).distance(q[1]),f'via@{v[0]},{v[1]} / {q[0]}') for v in vias for q in sm);rep('via hole to SMD mask opening',m[0],.0,m[1])
edge=[]
for k in('gr_line','gr_rect','gr_arc','gr_circle'):
    for e in g(b,k):
        if one(e,'layer')[1]=='Edge.Cuts':edge.append((k,e))
xs=[];ys=[]
for k,e in edge:
    for q in('start','end','mid','center'):
        if one(e,q):v=fl(one(e,q)[1:]);xs.append(v[0]);ys.append(v[1])
E=box(min(xs),min(ys),max(xs),max(ys));print('edge',[k for k,_ in edge],E.bounds)
for l in('F.Cu','B.Cu'):
    m=min((i[3].distance(E.exterior),i[2]) for i in items if i[0]==l);rep(l+' copper to board edge',m[0],.2,m[1])
for fn in('F.SilkS','F.Silkscreen'):
    for k in('gr_text',):
        for e in g(b,k):
            if one(e,'layer')[1]==fn:
                f=one(one(e,'effects'),'font');sz=fl(one(f,'size')[1:]);th=one(f,'thickness');text.append((sz[0],float(th[1]) if th else 0,e[1]))
    for f in g(b,'footprint'):
        for p in g(f,'fp_text'):
            if one(p,'layer')[1]==fn:
                ft=one(one(p,'effects'),'font');text.append((float(one(ft,'size')[1]),float(one(ft,'thickness')[1]),p[2]))
        for p in g(f,'property'):
            if (one(p,'layer') or [0,''])[1]==fn and not (one(p,'hide') and one(p,'hide')[1]=='yes'):
                ft=one(one(p,'effects'),'font');sz=fl(one(ft,'size')[1:]);th=one(ft,'thickness');text.append((sz[0],float(th[1]) if th else 0,p[2]))
if text:
    rep('legend text height',min(text)[0],1.0,f'{sum(x[0]<.999 for x in text)} of {len(text)} under 1.0');q=min(text,key=lambda x:x[1]);rep('legend line width',q[1],.15,q[2])
bad=0
for n,v,l,w in R:
    ok=v>=l-1e-6;bad+=not ok;print(('ok   ' if ok else 'UNDER'),f'{n:50s}{v:8.3f}  limit {l:.2f}  {w}')
print(bad,'under the published limit')
assert not bad
