"""Find the limits of the copper-ring model on the delivered drill file.
These are synthetic combinations. They are not the supplier's process distribution.
"""
import math, itertools
import numpy as np
import shapely as s
from shapely.affinity import translate
from cam_network import drills,surfaces,pins,holes

def retained():
    is_via=np.array([center not in pins for center in holes])
    assert is_via.sum()==219 and len(is_via)==310
    # 0.35 mm via drills. Test a hypothetical +0.13 mm diameter change
    # on every plated hole, even the small vias, for comparison only.
    enlarged=s.buffer(drills,.065,quad_segs=32)
    for name,axis,etch in [
        ('Nominal, no growth',0,0),
        ('Radial limit and etch loss',.075/math.sqrt(2),-.022),
        ('Independent axes, no etch loss',.075,0),
        ('Independent axes and etch loss',.075,-.022)]:
        seen=[];via_rings=[];component_rings=[]
        for sx,sy in itertools.product((-1,1),repeat=2):
            group=drills if not axis else enlarged
            moved=np.array([translate(z,sx*axis,sy*axis) for z in group])
            counts=[]
            for raw in surfaces(etch):
                missing=~s.contains(raw,moved)
                counts.append(int(missing.sum()))
                assert not missing[~is_via].any()
                gaps=s.distance(raw.boundary,moved)
                via_rings.append(min(gaps[is_via]))
                component_rings.append(min(gaps[~is_via]))
            seen.append(tuple(counts))
        print('%s. XY per axis %.5f, copper edge %+.3f mm.'%(name,axis,etch))
        print('Minimum hole-to-edge distance, mm. Component %.4f, via %.4f.'%(min(component_rings),min(via_rings)))
        print('Maximum via ring breaks per layer, F/In1/In2/B.',*[max(col) for col in zip(*seen)])
        if axis==.075 and etch<0:
            assert max(map(max,seen))>0
            print('LIMIT. Simultaneous 0.075 mm errors on both axes move a drill 0.106 mm radially.')
            print('At +0.13 mm diameter and 0.022 mm loss per copper edge this exceeds some via lands.')
            print('A broken ring in this model does not by itself prove an electrical open.')
        else:assert not max(map(max,seen))
    print('Confirm actual via tooling, etch allowance and registration with fabrication review.')
if __name__=='__main__':retained()
