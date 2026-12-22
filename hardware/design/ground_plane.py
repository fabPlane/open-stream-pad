"""Estimate DC common ground rise from the shipped two-sided Gerber.
This is a mesh sensitivity check. Nominal, solid pads, one point per plated barrel.
Distances in mm, currents mA, results mV. Not a field solver or a compliance test.
"""
from pathlib import Path
import sys, math
import numpy as np
import shapely as sh
from scipy import sparse as sp
from scipy.sparse import csgraph
import pyamg
import cam_network as cam
LOAD=78.55

def ground():
    # Identify pours on each side by geometric connectivity from U1.13.
    cam.verify()
    pins={k:pt for pt,k in cam.pins.items() if k in cam.expected['GND']}
    parts=[list(cam.solids(raw)) for raw in cam.surfaces(0)]
    trees=[sh.STRtree(a) for a in parts]
    def net(side,p):
        n,=trees[side].query(sh.Point(p),predicate='within')
        return side,int(n)
    joints=[(net(0,k),net(1,k),k) for k in cam.holes]
    seen={net(0,pins['U1.13'])}
    while True:
        size=len(seen)
        for a,b,_ in joints:
            if a in seen or b in seen:seen.update((a,b))
        if size==len(seen):break
    assert {k for xy,k in cam.pins.items() if net(0,xy) in seen}==set(pins)
    pours=[sh.union_all([parts[i][n] for i,n in seen if i==side]) for side in (0,1)]
    vias=[k for a,b,k in joints if a in seen]
    # Display with every pixel lit, U2 with a lit bank, keys and dial held, U4 bias and pull-downs.
    loads={'U2.6':25.,'U2.18':6.,'DS1.1':35.,'U3.12':3.,'U4.2':.25,'U12.2':9.,'R14.2':.30}
    assert abs(sum(loads.values())-LOAD)<.001 and loads.keys()<=pins.keys()
    print('%.1f mA aggregated return, 30 um outer copper, 18 um barrels. %d ground pins, %d links.'%(LOAD,len(pins),len(vias)),flush=True)
    return pours,pins,vias,loads

def estimate(pours,pins,vias,loads,h):
    xs=np.arange(h/2,140,h)
    ys=np.arange(-106+h/2,0,h)
    def plate(p):
        sh.prepare(p)
        return sh.contains_xy(p,xs[None,:],ys[:,None])
    ok=np.array([plate(p) for p in pours])
    nodes=np.full(ok.shape,-1,dtype='i')
    n=ok.sum()
    nodes[ok]=np.arange(n,dtype='i')
    def idx(side,pt):
        k=nodes[side,int((pt[1]+106)/h),int(pt[0]/h)]
        assert k>=0,(side,pt)
        return k
    a=np.concatenate((nodes[:,1:,:].ravel(),nodes[:,:,1:].ravel()))
    b=np.concatenate((nodes[:,:-1,:].ravel(),nodes[:,:,:-1].ravel()))
    use=(a>=0)&(b>=0)
    a=np.r_[a[use],[idx(0,p) for p in vias]]
    b=np.r_[b[use],[idx(1,p) for p in vias]]
    g=np.full(len(a),1/.0007)
    # Bound each barrel with a 0.35 mm diameter at full board depth.
    g[-len(vias):]=math.pi*.00035*18e-6/(2.1e-8*.0016)
    edges=sp.csr_matrix((g,(a,b)),shape=(n,n))
    edges=edges+edges.T
    labels=csgraph.connected_components(edges,directed=False)[1]
    ref=idx(0,pins['U1.13'])
    include=labels==labels[ref]
    assert all(include[idx(0,xy)] for xy in pins.values())
    include[ref]=False
    src=np.zeros(n)
    for pin,ma in loads.items():src[idx(0,pins[pin])]+=ma
    lap=csgraph.laplacian(edges).tocsr()[include][:,include]
    v=np.zeros(n)
    solver=pyamg.ruge_stuben_solver(lap)
    v[include]=solver.solve(src[include],tol=1e-10,accel='cg',maxiter=150)
    assert np.linalg.norm(lap @ v[include]-src[include])<1e-6
    assert np.isfinite(v).all() and v.min()>-1e-7 and abs(edges[ref].dot(v)[0]-LOAD)<1e-5
    print('%.3f mm grid, %d nodes, max %.4f mV, DS1.1 %.4f mV, U2.6 %.4f mV.'%
          (h,include.sum()+1,v.max(),v[idx(0,pins['DS1.1'])],v[idx(0,pins['U2.6'])]),flush=True)
if __name__=='__main__':
    data=ground()
    for h in sys.argv[2:] or [.16,.125,.10]:estimate(*data,float(h))
