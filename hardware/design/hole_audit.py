"""Independent dimensional fixture for the fabrication output. All coordinates in mm.
Read the delivered Excellon drill files, with X right and board Y down.
ALPS EC11N1525404 drawing 7 p264, Omron B3F-4055 p6, Khon TSL06151-070D831DE-RGB p10.
"""
from dataclasses import dataclass
from pathlib import Path
from math import hypot,isclose
import sys,re,io,zipfile,os
@dataclass
class Aperture:
 x:float
 y:float
 width:float
 height:float
 plated:bool
def parse(raw,plated):
 lines=raw.splitlines()
 assert 'METRIC' in lines and 'G90' in lines and 'M30' in lines
 assert ('TF.FileFunction,Plated,' in raw)==plated
 assert 'G85' not in raw,'Use routed format with explicit start and end'
 tools={name:float(val)for name,val in re.findall(r'^(T\d+)C(\d+\.\d+)',raw,re.M)}
 active=pending=None
 for i,line in enumerate(lines):
  if line in tools:active=tools[line];continue
  if not line or line.startswith(';') or line in ('M48','G05','M30','G90','FMAT,2','METRIC','%','M15','M16')or line.startswith(tuple(k+'C'for k in tools)):continue
  m=re.fullmatch(r'(G00|G01)?X(-?\d+(?:\.\d+)?)Y(-?\d+(?:\.\d+)?)',line)
  assert m and active is not None,line
  route=m[1]
  x,y=float(m[2]),-float(m[3])
  if route=='G00':
   assert pending is None and lines[i+1]=='M15'
   pending=x,y
  elif route=='G01':
   assert pending and lines[i-1]=='M15' and lines[i+1]=='M16'
   assert abs(pending[0]-x)<1e-6,'Expected a vertical slot'
   yield Aperture(x,(pending[1]+y)/2,active,active+abs(pending[1]-y),plated)
   pending=None
  else:
   assert pending is None
   yield Aperture(x,y,active,active,plated)
 assert pending is None
def holes(cam):
 def load(name):
  if cam.is_dir():return (cam/name).read_text()
  with zipfile.ZipFile(cam)as z:
   entry,=[n for n in z.namelist() if Path(n).name==name]
   return z.read(entry).decode('utf-8')
 return list(parse(load('board-PTH.drl'),True))+list(parse(load('board-NPTH.drl'),False))
def corner(hole,x,y,w,h,undersize=0,mis=0):
 """Worst rectangular corner wrt a Y-oriented capsule with independent XY registration bounds."""
 dx=abs(hole.x-x)+w/2+mis
 dy=max(0,abs(hole.y-y)+h/2+mis-(hole.height-hole.width)/2)
 return (hole.width-undersize)/2-hypot(dx,dy)
def readout(cam,report=True):
 rows=holes(cam)
 # Remove via hits only. These drills are named by diameter and also checked in CAM.
 through=[h for h in rows if h.plated and h.width>.55]
 dowels=[h for h in rows if not h.plated]
 assert len(through)==60+24+7+4 and len(dowels)==30,(len(through),len(dowels))
 def pop(items,x,y,width):
  h,=[v for v in items if abs(v.x-x)<.002 and abs(v.y-y)<.002]
  items.remove(h)
  assert abs(h.width-width)<.002 and h.height==h.width,(x,y,h,width)
 # Display header J1 and module DS1, 2.54 mm pitch.
 for i in range(4):pop(through,66.19+2.54*i,2.5,1.0)
 # Omron terminal drawing top view. Locating bosses are separate non-plated holes.
 for y in (51,72,93):
  for x in (24,47,70,93,116):
   for s in (-1,1):
    pop(dowels,x,y+s*4.5,1.85)
    for dx in (-6.25,6.25):pop(through,x+dx,y+s*2.5,1.20)
 for x in (12,28,44):
  for sign in (-1,1):
   for t in (-1,1):
    pop(through,x+3.1*sign,19+2.25*t,1.)
    pop(through,x+.90*sign,19+3.1*t,.80)
 slots=sorted([h for h in through if h.height>h.width],key=lambda h:h.x)
 leads=sorted([h for h in through if h.height==h.width],key=lambda h:(h.y,h.x))
 assert len(leads)==5 and len(slots)==2
 # The factory drawing gives an outside span, not a centre distance.
 pitch=12.5-1.5
 target=[(124+s*pitch/2,20)for s in (-1,1)]
 margins=lambda us,mis:min(corner(h,*p,1.5,2.6,us,mis)for h,p in zip(slots,target))
 lead_xy=[(121.5,13),(126.5,13),(121.5,27.5),(124,27.5),(126.5,27.5)]
 # ALPS 3D CAD section through z = -0.15, leads are slightly splayed in the y direction.
 pinmargin=lambda us,mis:min(corner(h,x,y+(-.075 if y<20 else .075),.90,.30,us,mis)for h,(x,y) in zip(leads,lead_xy))
 assert all(abs(h.x-x)<.002 and abs(h.y-y)<.002 for h,(x,y) in zip(leads,lead_xy))
 checks=[
   ('Slot pitch 11.00, centered on shaft',all(abs(h.x-x)<.002 and abs(h.y-y)<.002 for h,(x,y) in zip(slots,target))),
   ('Slot length at least twice tool width',all(h.height>=2*h.width for h in slots)),
   ('ALPS rectangular openings fit nominal capsules',margins(0,0)>0),
   ('ALPS rectangular openings fit with drill undersize and location bounds',margins(.08,.075)>0),
   ('Five lead solids fit nominal holes',pinmargin(0,0)>0),
   ('Five lead solids fit undersize and independent XY location bounds',pinmargin(.08,.075)>0)]
 if report:
  print('Excellon check on',cam.name)
  print('60 main key holes, 30 NPTH locators, 24 bank button holes and 4 display header holes checked.')
  print('ENC1 tabs at',[(h.x,h.y)for h in slots],'width x length',[(round(h.width,3),round(h.height,3))for h in slots])
  print('Rectangular corner margin nominal %.4f mm, drill stress %.5f mm' %(margins(0,0),margins(.08,.075)))
  print('Lead diameter %.3f mm. Nominal corner margin %.4f mm, drill stress %.5f mm' %(leads[0].width,pinmargin(0,0),pinmargin(.08,.075)))
  for name,result in checks:print('PASS'if result else 'HOLD',name)
  print('Stress screen uses -0.08 mm on diameter, ±0.075 mm on both axes. Part variation and elastic deformation need real samples.')
 return checks
if __name__=='__main__':
 args=sys.argv[1:]
 if not args:args=[str(Path(__file__).resolve().parents[1]/'checks/cam-review')]
 for path in args:
  if not all(ok for _,ok in readout(Path(path))):sys.exit(1)
