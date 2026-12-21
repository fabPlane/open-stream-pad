"""Approximate DC sheet losses in the actual saved In1 ground pour. No credit for In2.
mm, ohms, mA, mV. The grounded USB castellation is the single sink for carrier return current.
Not a field solver or compliance report.
"""
import os,sys,math,json,heapq
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy import sparse as sp
from scipy.sparse import csgraph
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
import shapely as sh
from trace_budget import all_of,one,xy,coords
import sexpdata as sx
def read(project):
 doc=sx.loads((Path(project)/'board.kicad_pcb').read_text())
 inner=[z for z in all_of(doc,'zone')if one(z,'layer')=='In1.Cu' and one(z,'net')=='GND']
 assert len(inner)==1
 fills=[]
 for v in all_of(inner[0],'filled_polygon'):
  q=sh.Polygon([a[1:3]for a in all_of(all_of(v,'pts')[0],'xy')])
  if not q.is_valid:q=q.buffer(0)
  fills.append(q)
 plane=sh.union_all(fills)
 local=defaultdict(dict)
 # Limit to the actual top tracks and connected ground vias.
 links={}
 for v in all_of(doc,'via'):
  if one(v,'net')!='GND':continue
  key=xy(coords(v,'at'))
  links[key]=coords(v,'at')
 pos={}
 for f in all_of(doc,'footprint'):
  ref=all_of(f,'property')[0][2];t=all_of(f,'transform')[0]
  assert one(t,'rotate')==0
  x,y=coords(t,'translate')
  for p in all_of(f,'pad'):
   if not all_of(p,'net')or one(p,'net')!='GND':continue
   dx,dy=coords(p,'at');a,b=x+dx,y+dy
   pos[ref+'.'+str(p[1])]=(a,b)
 for t in all_of(doc,'segment'):
  if one(t,'net')!='GND' or one(t,'layer')!='F.Cu': continue
  p=xy(coords(t,'start'));q=xy(coords(t,'end'))
  d=max(abs(i-j)for i,j in zip(p,q));r=math.dist(p,q)/8/one(t,'width')*.0007/d
  for k in range(d):
   a,b=[tuple(round(i+(j-i)*s/d)for i,j in zip(p,q))for s in (k,k+1)]
   local[a][b]=r;local[b][a]=r
 def nearest(k):
  node=xy(pos[k])
  todo=[(0.,node)];memo=set()
  while todo:
   cost,cur=heapq.heappop(todo)
   if cur in memo:continue
   memo.add(cur)
   if cur in links:return tuple(links[cur]),cost+2.1e-8*.0016/(math.pi*.00035*18e-6)
   for a,r in local[cur].items():heapq.heappush(todo,(cost+r,a))
  raise RuntimeError(('No top ground connection to direct via',k,node))
 # Main currents grouped into a conservative simultaneous operating test. 85 mA total.
 # PGND takes the three RGB channels. Panel VLSS takes full bias return.
 # Use the TCA return and key rail ground as the remaining aggregate.
 loads={'U2.6':25.,'U2.18':6.,'DS1.29':32.,'DS1.8':.25,'U3.12':3.0,'U5.2':.25,
        'U4.2':.25,'U12.2':9.,'U7.2':.75,'U9.2':2.5,'U10.2':2.5,'U11.2':3.5}
 if 'R30.1'in pos:
  loads['R30.1']=2;loads['U9.2']-=2
 if 'R31.1'in pos:
  loads['R31.1']=1.34;loads['U9.2']-=1.34
 assert abs(sum(loads.values())-85)<.001
 loads['U1.13']=-sum(loads.values())
 paths={k:nearest(k) for k in loads}
 return plane,loads,paths
def estimate(pour,loads,paths,h):
 # Conductive cells only, and omit tiny islands. A resistor per square edge.
 # Verify convergence by changing the cell size. No exact model of the annular rings.
 xs=np.arange(h/2,140,h);ys=np.arange(h/2,106,h)
 sh.prepare(pour)
 inside=sh.contains_xy(pour,xs[None,:],ys[:,None])
 ids=np.full(inside.shape,-1,dtype='i')
 n=inside.sum();ids[inside]=np.arange(n)
 near=cKDTree(np.column_stack((xs[inside.nonzero()[1]],ys[inside.nonzero()[0]])))
 p,q=np.hstack((ids[1:,:].ravel(),ids[:,1:].ravel())),np.hstack((ids[:-1,:].ravel(),ids[:,:-1].ravel()))
 use=(p>=0)&(q>=0);p=p[use];q=q[use]
 # Ignore any extra return planes or surface paths.
 A=sp.csr_matrix((np.ones(len(p)),(p,q)),shape=(n,n));A=A+A.T
 labels=csgraph.connected_components(A,directed=False)[1]
 keys={k:near.query(v)for k,(v,r)in paths.items()}
 ref=keys['U1.13'][1]
 assert max(v[0]for v in keys.values())<h*1.15
 assert all(labels[i]==labels[ref]for d,i in keys.values())
 connected=(labels==labels[ref]);connected[ref]=False
 rhs=np.zeros(n)
 for k,(_,i) in keys.items():rhs[i]+=loads[k]
 lap=csgraph.laplacian(A).tocsr()
 r=np.zeros(n);r[connected]=spsolve(lap[connected][:,connected],rhs[connected]*.0014,permc_spec='MMD_AT_PLUS_A')
 datum=-paths['U1.13'][1]*loads['U1.13']
 vals={k:r[i]+loads[k]*paths[k][1]+datum for k,(_,i)in keys.items()}
 print('%.3f mm cells, %d linked. U1.13 trace %.4f mV. Sheet high %.4f mV. Largest combined %.4f mV at %s.'%(h,connected.sum()+1,datum,r.max(),max(vals.values()),max(vals,key=vals.get)),flush=True)
 return vals
if __name__=='__main__':
 data=read(Path(sys.argv[1]))
 print('Estimated ground rises from U1.13, 85 mA simultaneous return. Copper 30/15 um. In1 plane only.')
 values=[estimate(*data,float(h)) for h in (sys.argv[2:]or[.60,.40,.28])]
 for ref in data[1]:print('%8s %6.2f mA'% (ref,data[1][ref]),' '.join('%7.3f mV'%v[ref] for v in values))
