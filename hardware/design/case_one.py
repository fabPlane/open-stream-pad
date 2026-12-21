"""Open Stream Pad Direct 02, enclosure B, printable parts in mm. Z=0 is the top copper. Positive Y is toward USB."""
from pathlib import Path
import manifold3d as mf, numpy as np, trimesh as tr,math,json
import layout as pcb
import sys
root=Path(__file__).resolve().parents[1]
M=mf.Manifold
pi=math.pi
def pt(p):return (p[0]-70,53-p[1])
ks=list(map(pt,pcb.keys))
ds=list(map(pt,pcb.dials))
hs=list(map(pt,pcb.holes))
ls=list(map(pt,pcb.lamps))
def cyl(x,y,r,a,b,n=64):return M.cylinder(b-a,r,quality=n).translate((x,y,a))
def box(x,y,w,h,a,b):return M.cube([w,h,b-a]).translate([x-w/2,y-h/2,a])
def rr(x,y,w,h,r,a,b):
    return M.batch_hull([cyl(x+i*(w/2-r),y+j*(h/2-r),r,a,b,40)for i in (-1,1)for j in (-1,1)])
def union(items):return M.batch_boolean(list(items),mf.OpType.Add)
def clear(a,b):assert (a^b).volume()<.00001
def tm(a):
    s=a.to_mesh64()
    return tr.Trimesh(s.vert_properties[:,:3],s.tri_verts)
def save(s,name,flip=False):
    assert len(s.decompose())==1 and s.volume()>0,(name,s.status())
    if flip:s=s.rotate([180,0,0])
    s=s.translate([-i for i in s.bounding_box()[:3]])
    folder='fit-tests' if name.startswith('Fit-') else 'square' if name.startswith('Alt-') else 'round'
    path=root.parent/'enclosure'/folder/(name+'.stl')
    path.parent.mkdir(parents=True,exist_ok=True)
    m=tm(s)
    m.export(path)
    test=tr.load_mesh(path)
    assert test.body_count==1 and test.is_volume and test.is_watertight,(name,test.is_volume,test.body_count)
    print(name,' '.join(map(str,test.extents.round(3))),'mm, watertight')
def key(bore):
    body=M.batch_hull([rr(0,0,15.6,15.6,2,5.65,5.7),rr(0,0,16.6,16.6,2.5,6.2,11.15),rr(0,0,15.2,15.2,1.8,11.85,11.9)])
    return body-box(0,0,bore,bore,4,7.30)
def round_key(bore):
    body=M.batch_hull([cyl(0,0,7.8,5.65,5.7),cyl(0,0,8.3,6.2,11.15,100),cyl(0,0,7.6,11.85,11.9,100)])
    return body-box(0,0,bore,bore,4,7.30)
def bank_cap(extra=.25):
    body=M.batch_hull([cyl(0,0,5.3,5.6,5.65,88),cyl(0,0,5.95,6.3,11.5,88),cyl(0,0,5.35,12.05,12.1,88)])
    return body-box(0,0,5.4+extra,3.7+extra,4,7)
def dial(bore):
    body=M.batch_hull([cyl(0,0,9.45,13,13.02),cyl(0,0,10,13.55,22.1,144),cyl(0,0,9.4,22.68,22.7,144)])
    body-=union(cyl(10.24*math.cos(q*pi/24),10.24*math.sin(q*pi/24),.59,13.29,22.49,16)for q in range(48))
    flat=bore/2-1.5
    # EC11N1525404 drawing: only the last 5 mm of the 19.5 mm shaft are flat.
    # Allow 0.6 mm axial margin at the transition. Keep 4.4 mm D engagement.
    entry=cyl(0,0,bore/2+.07,12,15.1,128)
    socket=cyl(0,0,bore/2,12,19.5,128)-box(0,flat+3,10,6,10,21)
    # Recessed witness mark on the grip. Optional paint fill.
    return body-(entry+socket)-rr(0,6.28,1.12,4.65,.53,22.14,23.4)
def encoder_shaft():
    return cyl(0,0,3,11.5,19.5,128)-box(0,4,10,5,14.5,21)
def tray():
    shell=M.batch_hull([rr(0,0,141,107,3.5,-10,-9.9),rr(0,0,146.8,112.8,6.4,-8.1,-8),rr(0,0,148,114,7,-7.35,7.08),rr(0,0,146.6,112.6,6.3,7.76,7.8)])
    shell-=rr(0,0,141.6,107.6,1.4,-7.6,9)
    for x,y in hs:
        shell+=cyl(x,y,3.4,-7.75,-1.6)
        shell-=cyl(x,y,1.28,-8.7,0)
    for x,y in [(x,y)for x in (-62,62)for y in (-46,46)]:
        shell-=cyl(x,y,4.55,-11,-9.45)
    # USB plug overmould clearance and through access to the board edge.
    return shell-box(32.5,56,18,12,-2.8,12)
def display_window(plate):
    # A single printed light well. Avoid a separate insert that can fall onto the glass.
    # 2.60 mm lower edge above top copper. The flare opens towards the operator (-Y).
    outer=M.batch_hull([rr(0,39.88,28.0,18.16,2.35,2.60,2.66),
                        rr(0,38.85,35.9,28.60,4.8,7.8,8.12)])
    inner=M.batch_hull([rr(0,39.88,24.2,14.16,.72,2.15,2.60),
                        rr(0,38.60,33.4,27.8,3.55,10,10.5)])
    return (plate+outer)-inner

def display_sample():
    # Intended for an off-board optical mock-up. Flat outer face lies on the print bed.
    return display_window(rr(0,38.6,41,34,4,7.8,10))

def cover(oled=True,circles=True):
    plate=M.batch_hull([rr(0,0,147,113,6.5,7.8,7.84),rr(0,0,148,114,7,8.28,9.28),rr(0,0,146.6,112.6,6.3,9.98,10)])
    for x,y in hs:
        plate+=cyl(x,y,3.18,0,8)
        plate-=cyl(x,y,1.75,-1,12)
    # Thin opaque skirts extend below the key apertures to mask the PCB at an angle.
    for x,y in ks:
        if circles:
            plate+=cyl(x,y,10.32,5.22,7.99,80)
            plate-=M.batch_hull([cyl(x,y,9.1,5.0,9.54),cyl(x,y,9.6,10.04,10.2)])
            continue
        plate-=M.batch_hull([rr(x,y,18.2,18.2,3,7.1,9.54),rr(x,y,19.2,19.2,3.5,10.04,10.2)])
    for x,y in ds:plate-=cyl(x,y,4.8,7,12)
    for x,y in ls:
        plate+=cyl(x,y,7.77,5.26,8.0,80)
        plate-=M.batch_hull([cyl(x,y,6.6,4.96,9.52,80),cyl(x,y,7.1,10.04,10.2,80)])
    # A shallow hairline groups the RGB buttons. It can bridge in one extrusion.
    plate-=rr(-42,34,48.55,16.55,8.24,9.55,10.3)-rr(-42,34,47.15,15.15,7.54,9.2,11)
    if oled:plate=display_window(plate)
    return plate
def assemble():
    trayM,lid,plain,cap,kn=tray(),cover(),cover(False),round_key(3.95),dial(6.16)
    for d in (6.06,6.16,6.26):
        clear(encoder_shaft(),dial(d))
    print('EC11N1525404 shaft seats in all three grip sizes. Relief to Z 15.1 mm, D profile 4.4 mm.')
    for part,name in [(trayM,'01-Tray'),(lid,'02-Direct-round'),(cap,'03-Round-x15'),(kn,'04-Dial-x1')]:save(part,name,part is not trayM)
    for b in (3.85,4.05):save(round_key(b),'Fit-Key-'+str(b),True)
    for b in (6.06,6.26):save(dial(b),'Fit-Dial-'+str(b),True)
    save(bank_cap(),'05-Translucent-bank-x3',True)
    for extra in (.12,.38):save(bank_cap(extra),'Fit-Bank-'+str(extra),True)
    save(display_sample(),'Fit-Display-off-board',True)
    save(key(3.95),'Alt-Square-x15',True)
    alt=cover(True,False)
    save(alt,'Alt-OLED-square',True)

    for x,y in ls:
        for delta in (0,-.35):
            cap_bank=bank_cap().translate([x,y,delta])
            for part in (lid,plain,alt):clear(part,cap_bank)
            clear(cap_bank,box(x,y,7.6,7.5,0,4.9))
        for u,v in hs:clear(bank_cap().translate([x,y,0]),cyl(u,v,3,10,12))
    print('Three translucent RGB caps clear faceplate bore by 0.65 mm per side. Checked to 0.35 mm press.')
    board=box(0,0,140,106,-1.6,0)
    clear(trayM,board)
    clear(trayM,box(32.5,61,16,16,-2.1,7.16))
    clear(lid,box(0,40.2125,21.74,11.175,0,15))
    clear(lid,box(0,38.7,24.74,16.6,0,1.7))
    clear(lid,box(32.5,42.2,17.8,21,0,6.0))
    # Sight cones include a conservative 0.25 mm registration budget in X and Y.
    # From a nominal low emitting plane at 1.25 mm to Z=10.0.
    for plate in (lid,alt,display_sample()):
        clear(plate,box(0,38.70,25.24,17.1,0,1.70))
        clear(plate,box(0,24.10,22.3,16.4,0,1.10))
        for angx,angy in ((0,-40),(0,29),(28,0),(-28,0),(-20,-31),(20,-31)):
            def plane(z):
                return box((z-1.25)*math.tan(math.radians(angx)),
                           40.2125+(z-1.25)*math.tan(math.radians(angy)),
                           21.74+.50,11.175+.50,z,z+.002)
            clear(plate,M.batch_hull([plane(1.25),plane(10.2)]))
    for plate in (lid,alt):
        # Check 6.3 mm capacitors with placement and height allowance, including base.
        for xcap in (32.23,7.5):
            clear(plate,box(*pt((xcap,34.15)),7.4,7.4,0,6.2))
        # Upper envelope for nearby passives, SOTs and logic, outside switch and module areas.
        clear(plate,box(0,24.75,40,55,0,2.05))
        clear(plate,trayM)
        clear(plate,board)
        clear(plate,box(32.5,61,16,16,-2.1,7.16))
        clear(plate,box(32.5,42.2,17.8,21,0,6.0))
    print('C18 and C19 clear both lids in a 7.4 x 7.4 x 6.2 mm envelope per capacitor.')
    print('Full active area visible in CAD at 40 deg towards operator, 29 rear, 28 either side, plus compound views.')
    print('Well Z2.60, 0.90 mm nominal clearance above Z1.70 glass envelope, no contact with flat tail.')
    for x,y in ks:
        a=cap.translate([x,y,0])
        for delta in (0,-.5):
            k=a.translate([0,0,delta])
            clear(k,lid)
            clear(key(3.95).translate([x,y,delta]),alt)
            clear(k,box(x,y,12.3,12.3,0,4.6))
    for x,y in ds:
        for delta in (0,-1.5,-2):
            k=kn.translate([x,y,delta])
            clear(k,lid)
            clear(k,trayM)
            for u,v in hs:clear(k,cyl(u,v,3,10,12))
        clear(lid,box(x,y,11.9,12.3,0,7.55))
    print('Nominal travel envelopes pass. Key clearance 0.80 mm per side. Dial-to-lid gap 1.0 mm at 2.0 mm stroke.')
    print('Shaft, spring force, socket and plug fit require a sample. Press fits depend on printer calibration.')
    return trayM,lid,plain,cap,kn
if __name__=='__main__':assemble()
