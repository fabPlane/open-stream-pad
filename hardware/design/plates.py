"""Build print trays without printer presets. Reuses the exported STL solids without reducing facets.
Run as python plates.py <directory of STLs> <directory for 3MFs>. Default virtual bed 180 mm square.
"""
from pathlib import Path
import sys,zipfile,hashlib
import numpy as np
import trimesh as tr
import xml.etree.ElementTree as ET
from itertools import combinations
meshdir,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
core='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
pkg='http://schemas.openxmlformats.org/package/2006'
modelrel='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'
types='<Types xmlns="'+pkg+'/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
relations='<Relationships xmlns="'+pkg+'/relationships"><Relationship Target="/3D/3dmodel.model" Id="r1" Type="'+modelrel+'"/></Relationships>'
def xml(data):return b'<?xml version="1.0" encoding="UTF-8"?>\n'+data.encode()
def load(name):
 f=meshdir/(name+'.stl')
 o=tr.load_mesh(f)
 assert o.is_volume and o.is_watertight and o.body_count==1 and np.allclose(o.bounds[0],0,atol=.0001)
 return o
def mesh(i,name,solid):
 # Nine significant digits round trip the 32-bit coordinates in binary STL.
 verts=''.join('<vertex x="%.9g" y="%.9g" z="%.9g"/>'%tuple(v) for v in solid.vertices)
 faces=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(face)for face in solid.faces)
 return f'<object id="{i}" type="model" name="{name}"><mesh><vertices>{verts}</vertices><triangles>{faces}</triangles></mesh></object>'
def assemble(name,positions):
 geo={};library=[];items=[];bounds=[];target=0;facets=0
 for ref,x,y in positions:
  if ref not in geo:
   obj=load(ref);idx=len(geo)+1
   library.append(mesh(idx,ref,obj));geo[ref]=(idx,obj)
  i,obj=geo[ref];w,h,z=obj.extents
  l,b=x-w/2,y-h/2
  assert l>=10 and b>=10 and l+w<=170 and b+h<=170
  bounds.append([l,b,l+w,b+h])
  items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {l:.7f} {b:.7f} 0"/>')
  target+=obj.volume;facets+=len(obj.faces)
 for a,b in combinations(bounds,2):
  assert max(b[0]-a[2],a[0]-b[2],b[1]-a[3],a[1]-b[3])>=4,(a,b)
 document=f'<model unit="millimeter" xml:lang="en-US" xmlns="{core}"><metadata name="Title">Open Stream Pad Direct 03 / {name}</metadata><resources>'+''.join(library)+'</resources><build>'+''.join(items)+'</build></model>'
 path=out/(name+'.3mf')
 with zipfile.ZipFile(path,'w') as z:
  for filename,data in [('[Content_Types].xml',types),('_rels/.rels',relations),('3D/3dmodel.model',document)]:
   meta=zipfile.ZipInfo(filename,(2026,12,21,0,0,0));meta.compress_type=zipfile.ZIP_DEFLATED
   z.writestr(meta,xml(data))
 with zipfile.ZipFile(path)as z:
  for item in z.namelist():ET.fromstring(z.read(item))
 imported=tr.load_scene(path)
 copies=imported.dump()
 assert len(copies)==len(items) and sum(len(m.faces)for m in copies)==facets
 assert all(m.is_volume and m.is_watertight and abs(m.bounds[0,2])<1e-4 for m in copies)
 assert abs(sum(m.volume for m in copies)-target)<.005
 observed=np.array(sorted([m.bounds[:,0:2].reshape(-1).tolist() for m in copies],key=lambda q:tuple(round(t,3)for t in q)))
 expected=np.array(sorted(bounds,key=lambda q:tuple(round(t,3)for t in q)))
 assert np.allclose(observed,expected,atol=.0001)
 print(name,len(items),'items',facets,'facets',round(target/1000,2),'cm3 solids',hashlib.sha256(path.read_bytes()).hexdigest()[:12])
 return len(items)
one=lambda n:[(n,90,90)]
keys=lambda n:[(n,90+(c-2)*26,90+(1-r)*26)for r in range(3) for c in range(5)]
n=assemble('01-Tray',one('01-Tray'))
n+=assemble('02-Round-cover',one('02-Direct-round'))
n+=assemble('03-Round-keys',keys('03-Round-x15'))
n+=assemble('04-Dial',one('04-Dial-x1'))
n+=assemble('05-Translucent-banks',[('05-Translucent-bank-x3',90+k*22,90)for k in (-1,0,1)])
assert n==21
assert assemble('Alt-02-Square-cover',one('Alt-OLED-square'))+assemble('Alt-03-Square-keys',keys('Alt-Square-x15'))==16
tests=[('Fit-Key-3.85','03-Round-x15','Fit-Key-4.05'),('Fit-Dial-6.10','04-Dial-x1','Fit-Dial-6.26'),('Fit-Bank-0.12','05-Translucent-bank-x3','Fit-Bank-0.38')]
assert assemble('00-Check-fit',[(k,64+26*c,116-26*r)for r,row in enumerate(tests) for c,k in enumerate(row)]+[('Fit-M3-nut',142,90)])==10
