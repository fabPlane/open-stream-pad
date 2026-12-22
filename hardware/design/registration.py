"""Check full-span printer scale error against the six fasteners and the exported STL geometry.

These are qualification targets for the printed part. They are not a claim about
the accuracy of any printer or the tolerance of the six routed FR-4 cutouts.
"""
from itertools import product
from math import hypot, sqrt
import csv
from fit_verify import M,project,read,box,shift,holes,clear,cyl,src,positions,props,display,header
import manifold3d as mf

def union(items):
    return M.batch_boolean(list(items),mf.OpType.Add)

def registration():
    tray=read('01-Tray',-10,False)
    covers=[read(k,10) for k in ('02-Direct-round','Alt-OLED-square')]
    assert sorted(holes)==list(product((-65,65),(-48,0,48)))
    assert sorted(h['diameterMm'] for h in src['board']['holes'])==[3.3]*6+[4.2]*2
    assert all(positions[f'SW{i+1}']==(-46+23*(i%5),2-21*(i//5)) for i in range(15))
    assert [positions['SW'+str(n)] for n in (16,17,18)]==[(-58,34),(-42,34),(-26,34)]
    print('6 mount centers, X 130 mm, Y 96 mm with a mid-point at 48 mm. Nominal PCB holes 3.30 mm.')
    print('Main cap center span 92 x 42 mm. Mode buttons on 16 mm centers, total span 32 mm.')

    # Centered shrink/expansion about the PCB datum. Screen each axis separately,
    # including opposite signs between the two shells. Z is independent here.
    scales=list(product((.999,1.001),repeat=2))
    at_scale=lambda solid,f:solid.scale([*f,1])
    r=hypot(65,48)
    radial=r*.001
    gauges=project/'checks/toolpath-gauges.csv'
    if not gauges.exists():gauges=project.parent/'verification/toolpath-gauges.csv'
    with gauges.open(newline='') as source:
        records=list(csv.DictReader(source))
    for component,gauge,radius in [('01-Tray','nut',5.50/sqrt(3)),('01-Tray','screw',1.5),
                                   ('02-Direct-round','screw',1.5),('Alt-OLED-square','screw',1.5)]:
        rows=[a for a in records if a['part']==component and a['gauge']==gauge]
        assert len(rows)==48 and len({(a['x'],a['y'],a['generator'],a['layer_mm']) for a in rows})==48
        gap=min(float(a['gap_mm']) for a in rows)
        margin=(radius+gap)*.999-radius-radial-.05
        assert margin>.015,(component,gauge,margin)
        print('%s %s, nominal path gap %.4f mm, remaining radial budget %.4f mm.'%(component,gauge,gap,margin))

    # Gauge diameter includes 0.05 mm on each side of a 3.0 mm shank, and
    # 0.05 mm per flat on a 5.50 mm nut. No rotation of the hex is assumed.
    shafts=union(cyl(x,y,1.55,-8.36,10.1) for x,y in holes)
    nuts=union(cyl(x,y,5.60/sqrt(3),-7.70,-5.201,6) for x,y in holes)
    pcb=box(0,0,140.60,106.60,-1.599,-.001)-union(cyl(x,y,d/2,-3,1) for x,y,d in props)
    module=box(32.5,42.26,18.38,21.56,.001,5.05)
    cable=box(32.5,62,17.22,16.4,-2.39,7.51)
    shaft=cyl(54,33,3.58,4.35,11.75)
    glass=display(0,.2)+header()
    keep=module+cable+shaft+glass
    lids=[]
    for a in covers:
        for f in scales:
            cover=at_scale(a,f)
            clear(cover,shafts,'M3 shank in cover')
            clear(cover,keep,'module, cable, dial and glass vs cover')
            lids.append(cover)
    for f in scales:
        base=at_scale(tray,f)
        clear(base,shafts,'M3 shank in tray')
        clear(base,nuts,'M3 nut pocket')
        clear(base,keep,'module, cable, dial and glass vs tray')
        for dx,dy in product((-.28,.28),repeat=2):
            clear(base,shift(pcb,dx,dy),'independent maximum shifted PCB outline')
        for plate in lids:
            for dz in (-.16,.16):
                clear(plate,shift(base,z=dz),'cover vs tray')
    print('PASS centered +/-0.10 percent scale on each axis. 64 lid/tray/thickness combinations.')
    print('0.05 mm radial gauge allowance. Centered nominal screws, fixed PCB datum. Shifted outline checked separately.')
    # Overshrink must produce an actual interference. No STL is changed.
    assert (shafts^at_scale(covers[0],(.992,.992))).volume()>.1
    print('Detected screw interference with a simulated 0.8 percent undersized cover.')
    print('Measure all six holes, pocket fit and straight screw insertion. Printer distortion and actual screw fit remain unverified.')

if __name__=='__main__':registration()
