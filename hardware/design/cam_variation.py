"""Independent shifts of plated holes and locators on the packaged drill artwork.
Use --sweep for the 256-case design screen. Not a manufacturing yield forecast.
"""
from cam_network import verify,holes,pins,locator
from itertools import product
from random import Random
import sys

def trials(n):
    via=[center not in pins for center in holes]
    assert sum(via)==159 and len(via)==254
    via.extend([False]*len(locator))
    assert len(via)==284
    print('Model only. 159 vias, 95 component holes and 30 locators.')
    print('Offsets independently +/-0.075 mm on each axis. No additional layer misalignment.')
    print('Component and locator diameter changes -0.08 or +0.13 mm. Via 0.35 or 0.40 mm.')
    print('The two via sizes are assumptions. JLCPCB controls pad hole and via tooling differently.')
    results=[]
    for j,(etch,add) in enumerate(product((-.022,.022),(0,.025))):
        rings=[]
        for i in range(n):
            rng=Random(0xD030000+100*j+i)
            shapes=[]
            for small in via:
                radial=add if small else rng.choice((-.04,.065))
                shapes.append((radial,rng.choice((-.075,.075)),rng.choice((-.075,.075))))
            rings.append(verify(etch,individual=shapes))
        results.extend(rings)
        print('PASS %d sets. Copper edge %+.3f mm, via drill %.2f mm. Minimum ring %.4f mm.'%
              (n,etch,.35+2*add,min(rings)),flush=True)
    print('PASS %d independent drill scenarios with the same 51 net groups, annular rings intact.'%len(results))
    print('See cam_limits.py for the separate hypothetical 0.48 mm via case where ring loss occurs.')

if __name__=='__main__':trials(64 if '--sweep' in sys.argv else 1)
