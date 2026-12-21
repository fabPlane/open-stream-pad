"""Inject five in-memory errors to check that the CAM inspection rejects bad artwork."""
import cam_network as cam
import numpy as np
from contextlib import redirect_stdout
from unittest.mock import patch
from shapely import LineString
import io

def must_reject(name,check):
    try:
        with redirect_stdout(io.StringIO()):
            check()
    except AssertionError:
        print('Detected',name)
    else:raise AssertionError('Missed '+name)

def test():
    cam.verify()
    f0=cam.arts[0]
    points={ref:k for k,ref in cam.pins.items()}
    line=LineString([points['U1.1'],points['U1.2']]).buffer(.13)
    try:
        cam.arts[0]=np.append(f0,line)
        cam.surfaces.cache_clear()
        must_reject('a short across U1.1 and U1.2',cam.verify)
        cut=next(j for j,q in enumerate(cam.front) if type(q).__name__=='Line' and q.attrs.get('.N')==('KEY01',) and f0[j].length>4)
        cam.arts[0]=np.delete(f0,cut)
        cam.surfaces.cache_clear()
        must_reject('an open KEY01 trace',cam.verify)
    finally:
        cam.arts[0]=f0
        cam.surfaces.cache_clear()
    from shapely.affinity import translate
    drills=cam.drills.copy()
    drills[0]=translate(drills[0],.25,0)
    with patch.object(cam,'drills',drills):must_reject('a displaced via drill',cam.verify)
    original=cam.layer
    for name,label in [('F_Paste.gtp','a missing top paste aperture'),('F_Mask.gts','a missing top mask opening')]:
        def missing(n):
            items=original(n)
            if n==name:items.pop()
            return items
        with patch.object(cam,'layer',missing):must_reject(label,cam.solder)
    print('All negative tests used temporary geometry. No fabrication files modified.')
if __name__=='__main__':test()
