"""Check the exported print meshes against the Fabdesk source positions and independent fit limits.
Uses millimetres, a top-copper datum and USB at +Y. No STEP library or generator functions needed.
"""
from pathlib import Path
from itertools import product
import os,math,json,sys,hashlib
import numpy as np
import trimesh as tr
import manifold3d as mf
M=mf.Manifold
project=Path(__file__).resolve().parents[1]
src=json.loads((project/'circuit.netlist.json').read_text())
positions={r['ref']:(r['position']['x']-70,53-r['position']['y'])for r in src['board']['placements']}
holes=[(r['x']-70,53-r['y'])for r in src['board']['holes'] if r['diameterMm']==3.3]
props=[(r['x']-70,53-r['y'],r['diameterMm'])for r in src['board']['holes'] if r['diameterMm']!=3.3]
assert len(holes)==6 and len(props)==2 and len(positions)==57
def to_mf(mesh):
 assert mesh.body_count==1 and mesh.is_watertight and mesh.is_volume
 solids=M(mf.Mesh64(np.array(mesh.vertices,dtype=np.float64),np.array(mesh.faces,dtype=np.uint64)))
 assert solids.status()==mf.Error.NoError and solids.volume()>0
 return solids
def read(name,z0=0,flip=True):
 path=project/'Print'/(name+'.stl')
 mesh=tr.load_mesh(path)
 assert mesh.bounds[0].min()>-1e-4
 solid=to_mf(mesh)
 # Move the exported part back from its printing pose to the assembly pose.
 dx,dy,dz=mesh.bounds[1]
 solid=solid.translate([-dx/2,-dy/2,0])
 if flip:solid=solid.rotate([180,0,0])
 return solid.translate([0,0,z0])
def box(x,y,w,d,a,b):return M.cube([w,d,b-a]).translate([x-w/2,y-d/2,a])
def cyl(x,y,r,a,b,n=96):return M.cylinder(b-a,r,quality=n).translate([x,y,a])
def shift(a,x=0,y=0,z=0):return a.translate([x,y,z])
def display(lift=0,grow=0):
 """HS96L03W2C03, data sheet page 6, on a 2.50 mm header body. Module board, glass, rear parts."""
 x,y=positions['DS1'];top=y+1.44
 return (box(x,top-13.9,27.3+grow,27.8+grow,2.5,3.7+lift)+box(x-.04,top-4.87-8.45,24.74+grow,16.9+grow,3.6,5.1+lift)
         +box(x,top-10.5,24.2,11.0,1.5,2.6))
def header(lift=0):
 """Both possible directions of the 1 x 4 header J1 at once. Long side 6.10, short side 3.00."""
 x,y=positions['J1']
 pins=[cyl(x-3.81+2.54*i,y,.95,-6.20,8.60+lift,40) for i in range(4)]
 return M.batch_boolean([box(x,y,10.40,2.70,0,2.5),*pins],mf.OpType.Add)
def clear(a,b,note):
 v=(a^b).volume()
 assert v<.00005,(note,'interference',v)
def check():
 tray=read('01-Tray',-10,False)
 lid=read('02-Direct-round',10)
 alt=read('Alt-OLED-square',10)
 key=read('03-Round-x15',11.92)
 square=read('Alt-Square-x15',11.92)
 lights=read('05-Translucent-bank-x3',12.10)
 grip=read('04-Dial-x1',22.7)
 assert len(list((project/'Print').glob('*.stl')))==15
 for f in (project/'Print').glob('*.stl'):to_mf(tr.load_mesh(f))
 print('15 individual STL solids read back as closed and positively oriented. No embedded assembly mesh.')
 # 1.60 mm nominal carrier, +/-10 percent thickness and 0.20 mm dimensional budget per edge.
 # The cover sits on the board. The tray shifts vertically with the actual board thickness.
 for dz in (-.16,0,.16):
  lower=shift(tray,z=dz)
  openings=M.batch_boolean([cyl(x,y,d/2,-3,1) for x,y,d in props],mf.OpType.Add)
  board=box(0,0,140.40,106.4,-1.6+dz+.0001,-.0001)-openings
  clear(lower,board,'tray vs board')
  # Check profile growth and XY displacement together. Increase the
  # effective envelope by another 0.10 mm per edge for print error.
  for dx,dy in product((-.28,.28),repeat=2):
   expanded=box(dx,dy,140.60,106.60,-1.6+dz+.0001,-.0001)-shift(openings,dx,dy)
   clear(lower,expanded,'tray vs maximum off-center square PCB corner')
   for lift in (0.4,3.0,7.8):
    clear(lower,shift(expanded,z=lift),'board insertion past tray rim')
  for cover in (lid,alt):
   clear(cover,board,'cover vs board')
   for dx,dy in product((-.28,.28),repeat=2):
    clear(shift(cover,dx,dy),lower,'cover registration with tray')
  for x,y in holes:
   shaft=cyl(x,y,1.52,-8.40,10.09)
   head=cyl(x,y,2.95,10.001,11.85)
   # 5.5 AF, 2.4 thick M3 nut, 0.15 mm printer/root side budget on AF, 2.5 including thickness budget.
   nut=cyl(x,y,5.65/math.sqrt(3),-7.701+dz,-5.201+dz,6)
   clear(lower,nut,'nut vs pocket')
   clear(lower,shaft,'screw vs tray')
   clear(lid,shaft+head,'screw vs cover')
   clear(alt,shaft+head,'screw vs alternative cover')
   # 18 mm under-head screw with +/-0.35 mm length screen, nominal 2.4 nut.
   for length in (17.65,18.35):
    engagement=min(2.4,(-5.2+dz)-(10-length))
    assert engagement>=2.28 and 10-length>-10+dz+1.40
 print('Sharp PCB corners clear with +0.20 mm profile per edge, 0.10 mm print allowance per edge and +/-0.28 mm XY together.')
 print('Tray, rim, PCB and six nut traps. PCB 1.44 to 1.76 mm, lid XY offsets +/-0.28 mm per axis.')
 print('M3 x 18 mm hardware. Nominal thread overlap 2.4 mm. Short-screw stack >=2.28 mm before thread chamfers.')
 # A cylinder covering the entire static shaft collar. Rotation of the ribbed outer profile is bounded by R10.
 x,y=positions['ENC1']
 collar=cyl(x,y,3.58,4.35,11.75)
 encbody=box(x,y,12.4,12.55,0,7.55)
 for part in (lid,alt):
  clear(part,collar+encbody,'ALPS static body')
  clear(part,cyl(x,y,10.35,10.59,22.95),'dial rotation at full push')
 for name in ('04-Dial-x1','Fit-Dial-6.10','Fit-Dial-6.26'):
  kn=read(name,22.70)
  for press in (0,1,2.30):
   clear(shift(kn,x+.25,y,-press),collar,'pressed grip against fixed bushing')
 # Check the round and square lip against all 15 holes, and verify positive retention on lifting.
 for i in range(1,16):
  x,y=positions['SW'+str(i)]
  for cap,cover in ((key,lid),(square,alt)):
   for z in (-.5,0):
    body=shift(cap,x,y,z)
    clear(body,cover,'seated/pressed key vs aperture')
    clear(body,box(x,y,12.4,12.4,0,4.60),'key vs fixed shell')
   assert (shift(cap,x,y,2.48)^cover).volume()>8,'key could pass through closed plate'
 for i in range(16,19):
  x,y=positions['SW'+str(i)]
  for cover in (lid,alt):
   for z in (-.35,0):
    band=shift(lights,x,y,z)
    clear(band,cover,'RGB stem travel vs aperture')
    clear(band,box(x,y,7.8,7.8,0,4.90),'RGB stem travel vs shell')
   assert (shift(lights,x,y,2.62)^cover).volume()>6
 # Test nominal stem dimensions across the socket lead-in and shoulder. A fit coupon is still essential.
 for stem,w,d,a,b in ((key,3.8,3.8,5.50,7.30),(square,3.8,3.8,5.5,7.3),(lights,5.4,3.7,5.20,7.0)):
  clear(stem,box(0,0,w,d,a,b-.0001),'switch stem')
  assert (stem^box(0,0,w,d,b+.01,b+.11)).volume()>.7
 clear(lights,cyl(0,0,.90,5,11.09),'RGB optical path')
 assert (lights^cyl(0,0,.90,11.12,12.09)).volume()>2
 # Conservative enveloping tests on representative apertures. A 0.20 mm inward error is consumed
 # together with a 0.45 mm radial misalignment (main caps) or 0.35 mm (bank).
 for cap,part,i,offset in ((key,lid,1,.65),(square,alt,1,.65),(lights,lid,16,.55)):
  x,y=positions['SW'+str(i)]
  cut=part^box(x,y,22,20.6,7.6,10.1)
  for t in range(0,360,45):
   dx,dy=offset*math.cos(math.radians(t)),offset*math.sin(math.radians(t))
   for z in (-.82,0,.45):
    clear(shift(cap,x+dx,y+dy,z),cut,'travel under combined lateral and height allowance')
 print('All 15 keys in each style and three bank controls captured in CAD. Nominal stems seat and controls depress.')
 print('Main apertures cleared 0.65 mm radial displacement, banks 0.55 mm, with eight directions and three heights.')
 print('RGB central light path ends at the 1.0 mm translucent face. Dial clears the bushing at 2.30 mm effective travel.')
 # Controller vendor STEP envelope at the midpoint of the 14 mounting castellations.
 # PCB and USB bounding boxes include placement tolerance and up to 0.30 mm solder lift.
 x,y=positions['U1']
 assert abs(x-32.5)<.001 and abs(y-42.20)<.001
 usb=box(x-.0073,50.6179,9.54,7.90,0,5.05)
 module=box(x,42.26346,18.38,21.56,0,5.05)
 for piece in (lid,alt,tray):clear(usb+module,piece,'XIAO and USB shell')
 # 16 x 9 mm plug. Sweep +/-0.60 lateral, 0 to 0.30 solder and vertical stack allowance.
 for piece in (lid,alt,shift(tray,z=.16),shift(tray,z=-.16)):
  clear(box(x,62,17.22,16.4,-2.39,7.51),piece,'customer overmould')
 print('XIAO with overhanging USB passes. Use a plug no larger than 16 x 9 mm.')
 # Display module on its header, nominal and with 0.50 mm extra stack height, moved +/-0.35 mm in X and Y.
 for part in (lid,alt):
  for lift,dx,dy in product((0,.5),(-.35,.35),(-.35,.35)):
   clear(shift(display(lift,.2),dx,dy),part,'display module')
   clear(shift(header(.3),dx,dy),part,'header pins')
  area=positions['DS1'][1]+1.44-11.87
  for ax,ay in ((0,-37),(0,26),(-25,0),(25,0),(-18,-28),(18,-28)):
   def surface(z):
    return box((z-4.4)*math.tan(math.radians(ax)),area+(z-4.4)*math.tan(math.radians(ay)),21.74+1.,10.86+1.,z,z+.001)
   clear(part,M.batch_hull([surface(4.4),surface(10.22)]),'OLED optical box plus 0.50 mm registration budget')
 # The two tray posts pass through the board and stop below the module, never touching it at rest.
 for dz in (-.16,0,.16):
  lower=shift(tray,z=dz)
  clear(lower,shift(header(),z=0),'header tails vs tray')
  for dx,dy in product((-.28,.28),repeat=2):
   clear(shift(lower,dx,dy),display(0,.2),'display module vs tray posts')
   for x,y,d in props:clear(shift(lower,dx,dy),cyl(x,y,3.2,-1.6+dz,0)-cyl(x,y,d/2,-3,1),'post vs board hole')
  for x,y,d in props:
   assert ((cyl(x,y,.4,-2,1.4)-lower).volume()<.001 and (cyl(x,y-.55,.9,1.5+dz,2.19+dz)-lower).volume()<.001),'missing post'
   assert .1<2.5-(2.2+dz)<.5
   # Module rear flex, seen on the supplier photo, reaches 0.15 mm below the module near the post shoulder.
   clear(lower,box(x,y+1.65,4,2.0,2.2,2.5),'post shoulder vs rear flex')
 print('Screen window at +/-0.50 mm registration budget, image plane Z4.40. Clear 37 deg front, 26 rear, 25 sides.')
 print('Display module, both header directions and two tray posts pass. Post to module gap 0.14 to 0.46 mm.')
 print('These are geometric checks on the meshes. Real fit, printer variation, nut engagement, optical quality and click force need samples.')
if __name__=='__main__':check()
