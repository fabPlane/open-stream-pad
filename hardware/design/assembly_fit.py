"""Mechanical screen on the actual case meshes and exported CAM. Dimensions in mm.
Part bodies are clearance envelopes, not tolerance guarantees. Top copper Z0, USB faces +Y.
Run from any directory with optional path to a checked CAM directory or uploaded ZIP.
"""
from itertools import combinations,product
from math import hypot,cos,sin,radians
from pathlib import Path
from fit_verify import M,project,positions,holes,box,cyl,read,shift,clear,display,header
from supports import supports,feet
from hole_audit import holes as parse_drills
import json,sys
import manifold3d as mf
parts=json.loads((project/'Build/parts.json').read_text())
assert len(parts)==57 and set(parts)==set(positions)
for ref,(x,y) in positions.items():
 assert hypot(x+70-parts[ref]['xy'][0],53-y-parts[ref]['xy'][1])<.001
# Nominal package envelopes with an allowance for the body, leads and mounting height.
# All installed at 0 degrees in the PCB source. The manufacturer uses its own library rotations.
dims={'Res_0603':(1.97,1.23,.9),'Cap_0603':(2.04,1.28,1.35),
 'Cap0805':(2.48,1.83,1.85),'PW0024A':(6.95,8.15,1.50),'TCA9555PW':(6.95,8.15,1.50),
 'B3F_4055':(12.65,12.65,4.6),'TSL06151_RGB':(7.95,7.95,4.90)}
for fp in ('TPS22917_DBV','SOT23_5'):dims[fp]=(3.48,3.40,1.75)
def envelope(ref):
 x,y=positions[ref]
 if ref=='DS1':
  # Header pins pass through the module holes. They belong to J1.
  return display()-header()
 if ref=='J1':return header()
 if ref=='U1':
  return box(x,42.26346,18.38,21.56,0,5.05)+box(x-.0073,50.6179,9.54,7.90,0,5.05)
 if ref=='ENC1':
  return box(x,y,12.4,12.55,0,7.55)+cyl(x,y,3.58,4.35,11.75)
 w,d,h=dims[parts[ref]['footprint']]
 return box(x,y,w,d,0,h)
def join(sols):return M.batch_boolean(list(sols),mf.OpType.Add)
def contact_set():
 return [(x-70,53-y)for x,y in supports]
def check(archive):
 tray=read('01-Tray',-10,False)
 lid=read('02-Direct-round',10)
 alt=read('Alt-OLED-square',10)
 caps=read('03-Round-x15',11.92),read('Alt-Square-x15',11.92)
 bank=read('05-Translucent-bank-x3',12.10)
 mounts=join(cyl(x,y,3.03,9.999,11.98)for x,y in holes)
 bodies={ref:envelope(ref) for ref in parts}
 for (na,a),(nb,b)in combinations(bodies.items(),2):
  a0=a.bounding_box();b0=b.bounding_box()
  if any(a0[k+3]<=b0[k] or b0[k+3]<=a0[k] for k in (0,1)):continue
  clear(a,b,'adjacent bodies '+na+' '+nb)
 whole=join(bodies.values())
 for part in (tray,lid,alt):
  clear(whole,part,'all packages against bare case')
  for dx,dy in product((-.28,.28),repeat=2):
   clear(whole,shift(part,dx,dy),'all packages vs shifted case')
 print('57 part envelopes agree with Fabdesk. No body overlaps or case clashes in either lid at nominal and +/-0.28 XY.')
 drills=parse_drills(archive)
 plated=[a for a in drills if a.width>.55 and a.plated]
 other=[a for a in drills if not a.plated]
 vias=[a for a in drills if a.width<.55]
 assert len(plated)==95 and len(other)==30 and len(vias)>0
 # Solder envelopes include exposed pad corners, allowance for a fillet, and registration.
 # Maximum height below the carrier is 3.40 including terminal and solder. Gauge real PCBA.
 def radius(a):
  if a.width==.35:return .35
  if not a.plated:return 1.10
  return {1.20:1.72,1.00:1.48,.8:1.24,1.40:1.64,1.90:1.67}[a.width]
 def gap(x,y,a):
  dx=abs(x-a.x);dy=max(0.,abs(y-a.y)-(a.height-a.width)/2)
  return hypot(dx,dy)-radius(a)
 def fillet(a):
  x,y=a.x-70,53-a.y
  if a.height>a.width:return box(x,y,3.44,5.6,-5,-1.6)
  if abs(a.y-2.5)<.001:return cyl(x,y,.95,-6.20,-1.6,40)  # J1, long pin side down
  return cyl(x,y,radius(a),-5 if a.plated else -3.75,-1.6,40)
 underside=join(fillet(a)for a in plated+other)
 for dx,dy in product((-.28,.28),repeat=2):
  clear(shift(tray,dx,dy),underside,'tray vs lead and locator envelopes')
 # Each bearing land is at the same height as the mount. Check actual exported solid.
 for x,y in contact_set()+holes:
  bearing=cyl(x,y,1.48,-1.71,-1.605)if (x,y)in contact_set()else (cyl(x,y,3.7,-1.71,-1.605)-cyl(x,y,2.45,-1.8,-1.5))
  assert (bearing-tray).volume()<.001,('missing contact',x,y)
  clear(cyl(x,y,2.10,-1.598,-1.20),tray,'high support')
 for x,y in feet:
  clear(cyl(x,y,4.21,-11,-9.42),tray,'8 mm foot pocket')
  assert (cyl(x,y,4.20,-9.38,-9.2)-tray).volume()<.001
 # Require the entire bearing face plus both-axis offset to miss every via annulus.
 # The six independent screw seats have a larger radius. Check those separately.
 for sts,r,name in [(supports,1.60,'interior rests'),([(x+70,53-y) for x,y in holes],4.78,'screw seats')]:
  vgap=min((gap(x,y,a)-r,x,y,a.x,a.y)for x,y in sts for a in vias)
  lgap=min((gap(x,y,a)-r,x,y,a.x,a.y)for x,y in sts for a in plated+other)
  print('%s  nearest via copper %.3f  solder or locator envelope %.3f.'%(name,vgap[0],lgap[0]))
  assert vgap[0]>.40,(name,vgap)
  assert lgap[0]>.40,(name,lgap)
 print('95 solder joints and 30 locator pins clear the ribbed tray down to 3.40 mm lead protrusion, 4.60 mm at the display header. Six 8 mm foot pockets.')
 # Independent main switch projected tip heights 1.8 +/-0.2. Check nominal bore, shortest shoulder, full travel.
 for a in caps:
  clear(a,cyl(0,0,3.84,4.3,5.70),'shoulder under key socket')
 for cap,cover,ref,z,pitch,offset in [(caps[0],lid,'SW1',11.92,21,.55),(caps[1],alt,'SW1',11.92,21,.55),(bank,lid,'SW16',12.1,16,.45)]:
  x,y=positions[ref];upper=cover^box(x,y,21,21,6.80,10.21)
  lo,hi=0.,3.2
  for _ in range(13):
   m=(lo+hi)*.5
   if (upper^shift(cap,x,y,m)).volume()>1e-5:hi=m
   else:lo=m
  assert .86<hi<1.195,('nominal lift',hi)
  print('Cap height %.2f width %.2f. Centered free lift to retainer %.3f mm.'%(z,cap.bounding_box()[3]*2,hi))
  for ang in (-4,0,4):
   turn=cap.rotate([0,0,ang])
   for t in range(0,360,45):
    clear(upper,shift(turn,x+offset*cos(radians(t)),y+offset*sin(radians(t)),.25),'flange twist')
   a=shift(turn,x,y+(.22 if pitch==21 else 0))
   b=shift(cap.rotate([0,0,-ang]),x+(pitch-.44 if pitch==16 else 0),y+(pitch-.22 if pitch==21 else 0))
   clear(a,b,'closing adjacent gap')
 # Full press plus plunger height error. Do not combine arbitrary worst offsets as if independently measured.
 for style in (0,1):
  for i in range(1,19):
   ref='SW'+str(i);x,y=positions[ref]
   pressed=shift(caps[style] if i<=15 else bank,x,y,-.70 if i<=15 else -.55)
   clear(pressed,mounts,'cap vs screw')
   clear(pressed,whole,'pressed key vs fixed bodies '+ref)
 print('Both cap sets checked at all 18 stations. Tested +/-4 degrees at +0.25 Z with radial offset 0.55 main / 0.45 bank.')
 print('Simulated fit only. Measure actual flatness, socket fit, caps, solder tails and feet before installing.')
if __name__=='__main__':
 check(Path(sys.argv[1]) if len(sys.argv)>1 else project/'checks/cam-review')
