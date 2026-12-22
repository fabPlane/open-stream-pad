"""Reconstruct connectivity from delivered Gerber solids and drills, independent of X2 net labels.
Value 07 apertures only. Check nominal and optional process offsets, in mm.
"""
import math, sys, collections, json, warnings
from pathlib import Path
from zipfile import ZipFile
import gerbonara as gb
import numpy as np
import shapely as s
from shapely import Point, LineString, box
from functools import lru_cache
from itertools import combinations

here=Path(__file__).resolve().parents[1]
pack=here/'JLCPCB'
if not pack.exists():pack=here.parent/'manufacturing'
with ZipFile(pack/'Gerber_Value07.zip') as z:
    files={k:z.read(k).decode() for k in z.namelist()}

def layer(name):
    data=files['board-'+name]
    if name.endswith('.drl'):
        assert 'METRIC' in data and 'G90' in data and 'G91' not in data
        # KiCad places the absolute-mode command just below the header.
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='.*"G90": G90 header statement found after end of header',category=SyntaxWarning)
            return gb.ExcellonFile.from_string(data).objects
    assert '%MOMM*%' in data
    return gb.GerberFile.from_string(data).objects

def xy(o):
    if hasattr(o,'x'):return (o.x,o.y)
    return (round((o.x1+o.x2)/2,6),round((o.y1+o.y2)/2,6))

def figure(o):
    assert o.polarity_dark
    k=type(o).__name__
    if k=='Region':
        assert not any(o.arc_centers)
        # KiCad links holes in the fill with retraced cuts of zero width.
        return s.Polygon(o.outline).buffer(0)
    a=o.aperture
    if k=='Line':
        return LineString([(o.x1,o.y1),(o.x2,o.y2)]).buffer(a.diameter/2,quad_segs=32)
    assert k=='Flash'
    x,y=xy(o)
    t=type(a).__name__
    if t in ('ExcellonTool','CircleAperture'):
        return Point(x,y).buffer(a.diameter/2,quad_segs=32)
    assert not getattr(a,'hole_dia',None)
    if t=='RectangleAperture':
        return box(x-a.w/2,y-a.h/2,x+a.w/2,y+a.h/2)
    if t=='ObroundAperture':
        r=min(a.w,a.h)/2
        return LineString([(x+i*(a.w/2-r),y+i*(a.h/2-r))for i in [-1,1]]).buffer(r,quad_segs=32)
    assert t=='ApertureMacroInstance' and len(a.parameters)==10
    r,*corners,rotation=a.parameters
    assert r>0 and rotation==0
    return s.Polygon([(x+u,y+v)for u,v in zip(corners[::2],corners[1::2])]).buffer(r,quad_segs=32)

def solids(geom):
    if geom.geom_type=='Polygon':
        if not geom.is_empty:yield geom
    else:
        for p in getattr(geom,'geoms',[]):yield from solids(p)

front,back=(layer(x) for x in ('F_Cu.gtl','B_Cu.gbl'))
vias=layer('PTH.drl')
locators=layer('NPTH.drl')
assert len(vias)==254 and len(locators)==30
holes={xy(o):figure(o)for o in vias}
assert len(holes)==254
drills=np.array(list(holes.values()))
locator=np.array([figure(o) for o in locators])
pins={xy(o):'.'.join(o.attrs['.P'][:2]) for o in front if type(o).__name__=='Flash' and '.P' in o.attrs}
assert len(set(pins.values()))==len(pins)==230
pads={xy(o):figure(o) for o in front if type(o).__name__=='Flash' and '.P' in o.attrs}
schematic=json.loads((here/'circuit.netlist.json').read_text())['netlist']['nets']
expected={n['name']:frozenset(q['ref']+'.'+q['pin']for q in n['nodes']) for n in schematic}
used=set().union(*expected.values())
assert len(used)==226 and used<=set(pins.values())
for nc in sorted(set(pins.values())-used):expected['NC '+nc]=frozenset([nc])
assert len(expected)==51 and sum(map(len,expected.values()))==230
outline=layer('Edge_Cuts.gm1')
rings=collections.Counter(tuple(round(x,5)for x in q.center)for q in outline if type(q).__name__=='Arc')
screws={(x,y):1.65 for x in (5,135)for y in (-5,-53,-101)}
posts={(60.8,-26.9):2.10,(79.2,-26.9):2.10}  # case posts that back the display module
cutouts={**screws,**posts}
assert rings==collections.Counter({k:2 for k in cutouts})
assert all(math.isclose(math.hypot(a.cx,a.cy),cutouts[tuple(round(x,5)for x in a.center)]) for a in outline if type(a).__name__=='Arc')
frame=box(0,-106,140,0)
edges=[LineString([(o.x1,o.y1),(o.x2,o.y2)])for o in outline if type(o).__name__=='Line']
assert s.union_all(edges).equals(frame.boundary)
for p,r in cutouts.items():frame=frame.difference(Point(p).buffer(r,quad_segs=64))
arts=[np.array([figure(o) for o in items]) for items in (front,back)]
def solder():
    for side in ('F','B'):
        suffix='t' if side=='F' else 'b'
        mask=layer(side+'_Mask.g'+suffix+'s')
        paste=layer(side+'_Paste.g'+suffix+'p')
        silk=layer(side+'_Silkscreen.g'+suffix+'o')
        stations={k for k in pins if side=='F' or k in holes}
        assert len(mask)==len(stations)+30
        ms={xy(o):figure(o)for o in mask}
        assert set(ms)==stations|set(map(xy,locators))
        cuts={xy(o):figure(o)for o in paste}
        need={k for k in stations if k not in holes and not pins[k].startswith('DS1.')}
        assert set(cuts)==need and len(cuts)==(135 if side=='F' else 0)
        for k in stations:
            assert ms[k].hausdorff_distance(pads[k])<.00001
            if k in need:assert cuts[k].hausdorff_distance(pads[k])<.00001
        apertures=np.array(list(ms.values()))
        i,j=s.STRtree(apertures).query(apertures,predicate='dwithin',distance=2)
        bridge=s.distance(apertures[i[i<j]],apertures[j[i<j]]).min()
        print(side,'mask openings',len(ms),'paste',len(cuts),'smallest mask web %.4f mm'%bridge)
        assert bridge>.09
        if silk:
            ink=np.array([figure(q)for q in silk])
            im=s.STRtree(apertures).query(ink,predicate='intersects')
            print('Silk primitives',len(ink),'touching openings',len(im[0]))
            assert not len(im[0])

@lru_cache(maxsize=5)
def surfaces(etch):
    layers=[]
    for i,a in enumerate(arts):
        raw=s.union_all(a)
        if etch:raw=raw.buffer(etch,quad_segs=12)
        assert raw.is_valid and frame.contains(raw)
        layers.append(raw)
    return layers

# Even a drill surrounded by a large ground pour must land inside its own pad.
# Check each annulus independently, before copper union can hide a shifted hole.
flashes={xy(o):figure(o) for o in front if type(o).__name__=='Flash'}
annuli=[]
for center in holes:
    k,=[k for k in flashes if math.dist(center,k)<.0008]
    annuli.append(flashes[k])
@lru_cache(maxsize=8)
def local_lands(etch):
    return s.buffer(annuli,etch,quad_segs=16) if etch else np.array(annuli)
def verify(etch=0,extra=0,dx=0,dy=0,report=False,*,individual=None):
    from shapely.affinity import translate
    # Positive etch adds copper. extra is a radial drill change.
    def shift(shapes):
        if extra:shapes=s.buffer(shapes,extra,quad_segs=16)
        if dx or dy:shapes=np.array([translate(a,dx,dy)for a in shapes])
        return shapes
    if individual is None:
        plated=shift(drills)
        unplated=shift(locator)
    else:
        assert extra==dx==dy==0 and len(individual)==len(drills)+len(locator)
        items=np.concatenate([drills,locator])
        sized=s.buffer(items,[row[0] for row in individual],quad_segs=16)
        cuts=np.array([translate(a,x,y)for a,(_,x,y)in zip(sized,individual)])
        plated,unplated=cuts[:len(drills)],cuts[len(drills):]
        assert len(plated)==254 and len(unplated)==30
    assert np.all(s.contains(local_lands(etch),plated)),('breakout of named land',etch,extra,dx,dy)
    cutters=s.union_all(np.concatenate([plated,unplated]))
    combined={}
    def root(x):
        while x!=combined[x]:
            combined[x]=combined[combined[x]]
            x=combined[x]
        return x
    def join(a,b):
        for x in [a,b]:combined.setdefault(x,x)
        combined[root(b)]=root(a)
    n_islands=[]
    edge_dist=[]
    ring=[]
    for i,raw in enumerate(surfaces(etch)):
        edge_dist.append(s.distance(raw,frame.boundary))
        assert not np.any(s.intersects(raw,unplated)),('NPTH cuts copper',i)
        assert np.all(s.contains(raw,plated)),('breakout',i,etch,extra,dx,dy)
        ring.append(s.distance(raw.boundary,plated).min())
        actual=list(solids(raw.difference(cutters)))
        n_islands.append(len(actual))
        index=s.STRtree(actual)
        # Every barrel must meet exactly one piece of copper on every layer.
        d,u=index.query(plated,predicate='dwithin',distance=.000001)
        assert len(d)==len(plated)==len(set(d)),(i,len(d),len(set(d)))
        for a,b in zip(d,u):join(('barrel',int(a)),(i,int(b)))
        if i==0:
            ids,ix=index.query(list(pads.values()),predicate='intersects')
            assert len(ix)==len(pins)==len(set(ids))
            labels=list(pins.values())
            for a,b in zip(ids,ix):join(labels[a],(i,int(b)))
        for j in range(len(actual)):
            assert (i,j) in combined or actual[j].area<1e-6,('isolated copper',i,j,actual[j].bounds,actual[j].area)
    groups=collections.defaultdict(set)
    for ref in pins.values():groups[root(ref)].add(ref)
    assert set(map(frozenset,groups.values()))==set(expected.values()),('net mismatch',etch,extra,dx,dy)
    assert all(root(('barrel',n)) in groups for n in range(len(plated)))
    if report:
        print('Drilled copper islands F, B',n_islands)
        print('Minimum copper to profile incl. eight cutouts %.4f mm'%min(edge_dist))
        print('Minimum annular margin %.4f mm'%min(ring))
        print('Reconstructed 47 routed nets and 4 isolated pins. All 230 contacts and 254 barrels match.')
    return float(min(ring))

if __name__=='__main__':
    solder()
    verify(report=True)
    if '--corners' in sys.argv:
        values=[]
        for offset in [-.04,.04]:
            for dx in [-.05,.05]:
                for dy in [-.05,.05]:
                    for radial in [-.04,.04]:
                        values.append(verify(offset,radial,dx,dy))
                        print('Offset, drill radius, X, Y',offset,radial,dx,dy,'minimum ring %.4f'%values[-1],flush=True)
        print('Pass',len(values),'global process stress cases. Smallest simulated ring %.4f mm'%min(values))
    print('Geometry only. No process capability, fabrication or functional guarantee.')
