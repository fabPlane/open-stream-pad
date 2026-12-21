"""Open Stream Pad Direct 03, enclosure D, printable parts in mm. Z=0 is the top copper. Positive Y is toward USB."""
from pathlib import Path
import manifold3d as mf, numpy as np, trimesh as tr,math,json
import layout as pcb
from supports import supports,feet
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
    path=root.parent/'enclosure/stl'/(name+'.stl')
    m=tm(s)
    m.export(path)
    test=tr.load_mesh(path)
    assert test.body_count==1 and test.is_volume and test.is_watertight,(name,test.is_volume,test.body_count)
    print(name,' '.join(map(str,test.extents.round(3))),'mm, watertight')
def key_socket(bore,lower,stop):
    # Lead-in at the open end of the inverted print. The socket stop bears on the plunger.
    w,h=bore
    core=box(0,0,w,h,lower-.3,stop)
    mouth=M.batch_hull([box(0,0,w+.46,h+.46,lower-.3,lower),
                        box(0,0,w,h,lower+.23,lower+.26)])
    return core+mouth
def main_socket(bore):
    # B3F-4055 p6 square tip 1.8 +/-0.2 high. The shoulder is nominally 7.1 mm across.
    # Recess the socket mouth by 0.15 mm to retain clearance at minimum tip height.
    return key_socket((bore,bore),5.90,7.30)+cyl(0,0,4.28,5.45,5.90,96)
def key(bore):
    # Socket depth 1.40 mm above the circular relief. Keep the lower lip below the lid even when seated high.
    lip=M.batch_hull([rr(0,0,19.82,19.82,6.30,5.75,6.72),rr(0,0,16.6,16.6,4.69,8.33,8.43)])
    top=M.batch_hull([rr(0,0,16.6,16.6,4.69,8.33,11.10),rr(0,0,15,15,3.89,11.9,11.92)])
    return (lip+top)-main_socket(bore)
def round_key(bore):
    lip=M.batch_hull([cyl(0,0,10,5.75,6.62,144),cyl(0,0,8.30,8.32,8.42,144)])
    top=M.batch_hull([cyl(0,0,8.30,8.32,11.10,144),cyl(0,0,7.50,11.90,11.92,144)])
    return (lip+top)-main_socket(bore)
def bank_cap(extra=.25):
    lip=M.batch_hull([cyl(0,0,7.50,5.6,6.52,112),cyl(0,0,5.95,8.07,8.17,112)])
    top=M.batch_hull([cyl(0,0,5.95,8.07,11.42,112),cyl(0,0,5.30,12.08,12.1,112)])
    socket=key_socket((5.4+extra,3.7+extra),5.60,7.00)
    # 1.0 mm translucent diffuser. The plunger bears against a continuous shoulder.
    optical=M.batch_hull([rr(0,0,3.55,2.0,.55,6.80,7.03),cyl(0,0,4.28,11.03,11.10,96)])
    return (lip+top)-(socket+optical)
def dial(bore):
    body=M.batch_hull([cyl(0,0,9.45,13,13.02),cyl(0,0,10,13.55,22.1,144),cyl(0,0,9.4,22.68,22.7,144)])
    body-=union(cyl(10.24*math.cos(q*pi/24),10.24*math.sin(q*pi/24),.59,13.29,22.49,16)for q in range(48))
    flat=bore/2-1.5
    # EC11N1525404 drawing: only the last 5 mm of the 19.5 mm shaft are flat.
    # Allow 0.6 mm axial margin at the transition. Keep 4.4 mm D engagement.
    # The bushing is fixed to the encoder. The knob moves up to 2 mm.
    # A full-depth D hole would foul the bushing. Keep its mouth open
    # to 8.40 mm, then lead into the round shaft before the flat starts.
    neck=bore/2+.07
    entry=cyl(0,0,4.20,12,14.20,144)
    entry+=M.cylinder(.86,4.20,neck,quality=144).translate([0,0,14.20])
    entry+=cyl(0,0,neck,15.04,15.10,144)
    socket=cyl(0,0,bore/2,12,19.5,128)-box(0,flat+3,10,6,10,21)
    # Recessed witness mark on the grip. Optional paint fill.
    return body-(entry+socket)-rr(0,6.28,1.12,4.65,.53,22.14,23.4)
def encoder_shaft():
    return cyl(0,0,3,11.5,19.5,128)-box(0,4,10,5,14.5,21)
def encoder_collar():
    # Deliberately larger than the STEP, including a bushing height allowance.
    return cyl(0,0,3.58,4.35,11.75,144)
def hexagon(x,y,af,a,b):
    # A vertex faces +X. Top and bottom flats are parallel to the long edge.
    return cyl(x,y,af/math.sqrt(3),a,b,6)
def fastener_cut(x,y):
    # 5.85 mm flat-to-flat nut socket opens towards the desk. First 0.4 mm is flared.
    # Two 0.20 mm shoulders bridge the hexagon to the circular through bore.
    mouth=M.batch_hull([hexagon(x,y,6.60,-10.5,-10),hexagon(x,y,5.85,-9.60,-9.50)])
    pocket=hexagon(x,y,5.85,-9.65,-5.20)
    # Narrow the opening first in X, then in Y. The first layer spans the two Y flats
    # through strips at the sides of the X-wide rectangular slot.
    bridge1=box(x,y,3.66,5.86,-5.31,-5.0) ^ hexagon(x,y,5.85,-5.34,-4.98)
    bridge2=box(x,y,3.66,3.66,-5.04,-4.80)
    return union([mouth,pocket,bridge1,bridge2,cyl(x,y,1.805,-5.1,0)])
def screw_test():
    return (rr(0,0,15,15,3,-10,-7.6)+cyl(0,0,4.78,-7.9,-1.6))-fastener_cut(0,0)
def cable_cut():
    # Rear U slot. The bottom two corners are radiused and the entry has a lead-in.
    def collar(y,r):
        ends=[M.cylinder(.05,r,quality=64).rotate([90,0,0]).translate([32.5+i*7.7,y,-1.38])for i in (-1,1)]
        return M.batch_hull(ends+[box(32.5,y-.025,2*(7.7+r),.05,8.0,11.0)])
    return M.batch_hull([collar(49,1.80),collar(56.10,1.80)])+M.batch_hull([collar(56.05,1.80),collar(57.2,2.95)])
def tray():
    shell=M.batch_hull([rr(0,0,143,109,4.5,-10,-9.98),rr(0,0,148,114,7,-7.38,6.7),rr(0,0,146.60,112.60,6.3,7.36,7.4)])
    # Leave room for the diagonally displaced sharp FR-4 corner even
    # with a +0.20 mm profile allowance on each edge. Outer shell unchanged.
    shell-=rr(0,0,141.6,107.6,.50,-7.6,9)
    for x,y in hs:
        shell+=cyl(x,y,4.78,-7.8,-1.6,88)
        shell-=fastener_cut(x,y)
    # Ribs on the floor distribute key loads to the feet. All stay below the lead keep-out.
    for x,y in feet:shell-=cyl(x,y,4.45,-11,-9.4)
    for x in (-53,0,53):shell+=rr(x,0,2.2,96,.97,-7.74,-5.80)
    for y in (-40,-19,2,27.5):shell+=rr(0,y,109,2.2,.97,-7.74,-5.80)
    # Match the mounting posts on the same print layer. No foam or adhesive on the solder mask.
    for x,y in map(pt,supports):
        shell+=M.batch_hull([cyl(x,y,3.80,-7.75,-7.55),cyl(x,y,1.86,-5.60,-5.57)])
        shell+=M.batch_hull([cyl(x,y,1.86,-5.64,-1.92),
                             cyl(x,y,1.60,-1.62,-1.6)])
    return shell-cable_cut()
def lid_register():
    lip=rr(0,0,140.5,106.5,1.8,6.55,8.03)-rr(0,0,137.9,103.9,.7,6,9)
    return lip-box(32.5,53.0,21.8,5,5,9)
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
    plate+=lid_register()
    for x,y in hs:
        plate+=cyl(x,y,3.18,0,8)
        plate-=cyl(x,y,1.75,-1,12)
    # The undercut allows the retaining lip to travel. A narrow waist captures it.
    for x,y in ks:
        if circles:
            low=M.batch_hull([cyl(x,y,9.98,7.0,7.80,128),cyl(x,y,9.30,8.48,8.56,128)])
            high=M.batch_hull([cyl(x,y,9.3,8.48,9.58,128),cyl(x,y,9.72,10,10.2,128)])
        else:
            low=M.batch_hull([rr(x,y,19.96,19.96,3.6,7,7.80),rr(x,y,18.6,18.6,2.92,8.48,8.56)])
            high=M.batch_hull([rr(x,y,18.6,18.6,2.92,8.48,9.58),rr(x,y,19.44,19.44,3.34,10,10.2)])
        plate-=low+high
    for x,y in ds:plate-=cyl(x,y,4.8,7,12)
    for x,y in ls:
        low=M.batch_hull([cyl(x,y,7.34,7.0,7.80,112),cyl(x,y,6.78,8.36,8.45,112)])
        high=M.batch_hull([cyl(x,y,6.78,8.36,9.58,112),cyl(x,y,7.20,10,10.2,112)])
        plate-=low+high
    # One, two and three dimples index the RGB banks, including with the LEDs off.
    # Each mark spans under two millimetres on the bed-facing surface.
    for i,(x,y) in enumerate(ls):
        for n in range(i+1):
            plate-=M.cylinder(.60,.56,1.02,quality=48).translate([x+(n-i/2)*2.72,y+9.64,9.60])
    if oled:plate=display_window(plate)
    return plate
def assemble():
    trayM,lid,plain,cap,kn=tray(),cover(),cover(False),round_key(3.95),dial(6.16)
    for d in (6.10,6.16,6.26):
        grip=dial(d)
        clear(encoder_shaft(),grip)
        for press in (0,1,1.5,2):
            clear(encoder_collar(),grip.translate([.25,0,-press-.3]))
    print('EC11N1525404 shaft seats in all three grip sizes. Relief to Z 15.1 mm, D profile 4.4 mm.')
    for part,name in [(trayM,'01-Tray'),(lid,'02-Direct-round'),(cap,'03-Round-x15'),(kn,'04-Dial-x1')]:save(part,name,part is not trayM)
    for b in (3.85,4.05):save(round_key(b),'Fit-Key-'+str(b),True)
    for b in (6.10,6.26):save(dial(b),'Fit-Dial-'+format(b,'.2f'),True)
    save(bank_cap(),'05-Translucent-bank-x3',True)
    for extra in (.12,.38):save(bank_cap(extra),'Fit-Bank-'+str(extra),True)
    save(screw_test(),'Fit-M3-nut')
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
    print('Three translucent RGB caps clear faceplate bore by 0.83 mm per side. Checked to 0.35 mm press.')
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
        for xcap,ycap in ((32.23,34.15),(7.5,34.15),(36,6.25)):
            clear(plate,box(*pt((xcap,ycap)),7.4,7.4,0,6.2))
        # Upper envelope for nearby passives, SOTs and logic, outside switch and module areas.
        clear(plate,box(0,24.75,40,55,0,2.05))
        clear(plate,trayM)
        clear(plate,board)
        clear(plate,box(32.5,61,16,16,-2.1,7.16))
        clear(plate,box(32.5,42.2,17.8,21,0,6.0))
    print('C18, C19 and C26 clear both lids in a 7.4 x 7.4 x 6.2 mm envelope per capacitor.')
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
    print('Nominal travel envelopes pass. Key clearance 1.00 mm per side. Dial-to-lid gap 1.0 mm at 2.0 mm stroke.')
    print('Shaft, spring force, socket and plug fit require a sample. Press fits depend on printer calibration.')
    return trayM,lid,plain,cap,kn
if __name__=='__main__':assemble()
