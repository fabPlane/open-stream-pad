"""Independent manufacturing geometry review of the saved two-layer board. Dimensions in mm.
Also checks same-net edge pairs that ordinary DRC need not cover. Use alongside review.py and CAM probes.
"""
import sys,json,math,itertools
from pathlib import Path
from collections import Counter,defaultdict
import shapely as sh, numpy as np
from shapely.geometry import LineString,Point,box
import sexpdata as sx
from trace_budget import all_of as many,one,coords
def get(a,k,default=''):
 return one(a,k) if many(a,k) else default
def edges(a,k):return [r[1:3]for r in many(many(a,k)[0],'xy')]
def profile(x,y,w,h):
 r=min(w,h)/2
 if w==h:return Point(x,y).buffer(r,quad_segs=32)
 return LineString([(x+t*(w/2-r),y+t*(h/2-r))for t in (-1,1)]).buffer(r,quad_segs=32)
def fshape(x,y,w,h,s,pad):
 if s=='rect':return box(x-w/2,y-h/2,x+w/2,y+h/2)
 if s=='roundrect':
  r=one(pad,'roundrect_rratio')*min(w,h)
  return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=24)
 assert s in ('circle','oval'),s
 return profile(x,y,w,h)
def survey(project):
 doc=sx.loads((project/'board.kicad_pcb').read_text());setup=many(doc,'setup')[0]
 assert one(setup,'pad_to_mask_clearance')==0
 assert str(one(many(setup,'tenting')[0],'front'))==str(one(many(setup,'tenting')[0],'back'))=='yes'
 pads={};paste={};holes={};signals={};vias={};npth={};planes={};pots={};ring=[];face=box(0,0,140,106)
 antenna=box(96.9,18.80,104.6,25.20)
 # Reserve around the 3.2 x 1.6 mm antenna at X=100.69, Y=20.14. Not an RF certification.
 for z in many(doc,'zone'):
  layer=one(z,'layer')
  areas=[]
  for f in many(z,'filled_polygon'):
   p=sh.Polygon(edges(f,'pts'))
   if not p.is_valid:p=p.buffer(0.)
   areas.extend(list(sh.get_parts(p)))
  assert len(areas)>0 and one(z,'net')=='GND'
  planes[layer]=sh.union_all(areas)
 assert set(planes)=={'F.Cu','B.Cu'}
 for i,t in enumerate(many(doc,'segment')):
  name=one(t,'net')+'#'+str(i)
  signals[name]=LineString([coords(t,'start'),coords(t,'end')]).buffer(one(t,'width')/2,quad_segs=12)
 for f in many(doc,'footprint'):
  ref=many(f,'property')[0][2]
  tr=many(f,'transform')[0];assert one(tr,'rotate')==0
  x,y=coords(tr,'translate')
  for j,p in enumerate(many(f,'pad')):
   dx,dy=coords(p,'at');w,h=coords(p,'size');typ,shape=str(p[2]),str(p[3]);k=ref+'.'+(p[1]or 'locator'+str(j))
   assert k not in pads
   g=fshape(x+dx,y+dy,w,h,shape,p)
   layers=many(p,'layers')[0][1:]
   assert 'F.Mask'in layers or '*.Mask' in layers
   if 'F.Paste'in layers:paste[k]=g
   if many(p,'drill'):
    drill=many(p,'drill')[0][1:]
    a,b=drill[-2:] if len(drill)>1 else (drill[0],drill[0])
    holes[k]=profile(x+dx,y+dy,a,b)
    if typ=='np_thru_hole':npth[k]=holes[k];continue
    assert sh.contains(g,holes[k])
    ring.append((round(g.boundary.distance(holes[k]),4),k))
   else:assert typ=='smd'
   pads[k]=g
 for i,v in enumerate(many(doc,'via')):
  key='V'+str(i)
  at=Point(*coords(v,'at'));w,d=one(v,'size'),one(v,'drill')
  vias[key]=at.buffer(d/2,quad_segs=24)
  pots[key]=at.buffer(w/2,quad_segs=24)
  assert (w-d)/2>=.17
 for i,p in enumerate(many(doc,'gr_circle')):
  ctr=Point(*coords(p,'center'))
  radius=math.dist(coords(p,'center'),coords(p,'end'))
  assert min(abs(radius-1.65),abs(radius-2.10))<.0001
  holes['M'+str(i)]=ctr.buffer(radius,quad_segs=32)
 assert (len(pads),len(paste),len(holes),len(npth),len(ring))==(230,135,133,30,95)
 assert len([k for k in paste if k.startswith('U1.')])==14 and not any(k.startswith('DS1.') for k in paste)
 def minimum(a,b=None):
  second=b if b is not None else a
  pts=list(a.values());geo=list(second.values())
  hits=sh.STRtree(geo).query(pts,predicate='dwithin',distance=2)
  if b is None:hits=hits[:,hits[0]<hits[1]]
  if not hits.shape[1]:return (2.,'outside','search')
  dist=sh.distance(np.asarray(pts)[hits[0]],np.asarray(geo)[hits[1]])
  i=dist.argmin()
  return (round(float(dist[i]),4),list(a)[hits[0][i]],list(second)[hits[1][i]])
 area={**pads,**pots,**signals,**planes}
 tests={'antenna':minimum({'RF':antenna},area),'land_web':minimum(pads),'paste_web':minimum(paste),'via_to_pad':minimum(vias,pads),'via_to_paste':minimum(vias,paste),'drill_web':minimum({**holes,**vias}),'pth_ring':min(ring),'edge':minimum({'outline':face.boundary},area),'no_mask':minimum(npth,pads)}
 print('Pads',len(pads),'paste',len(paste),'drills + routed holes',len(holes)+len(vias),'tracks',len(signals),'vias',len(vias))
 for k,v in tests.items():print('%15s  %7.4f  '%(k,v[0]),*v[1:])
 assert tests['antenna'][0]>0 and tests['land_web'][0]>=.180 and tests['via_to_pad'][0]>.05 and tests['drill_web'][0]>.24
 assert tests['pth_ring'][0]>.25 and tests['edge'][0]>=.4
 return tests
if __name__=='__main__':survey(Path(sys.argv[1] if len(sys.argv)>1 else '.'))
