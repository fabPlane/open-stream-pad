"""Open Stream Pad Direct 03, preview and assembly model in mm.
Geometry for printing comes from the supplied STL solids. Purchased parts and solder
are representative envelopes. Do not print this assembled GLB or manufacture from it.
"""
from pathlib import Path
import collections,json,math,sys,io,argparse
import numpy as np,trimesh as tr,manifold3d as mf,sexpdata as sx
from trimesh.visual.material import PBRMaterial
from trimesh.transformations import rotation_matrix
from PIL import Image
parser=argparse.ArgumentParser()
parser.add_argument('project',type=Path)
parser.add_argument('dest',type=Path)
parser.add_argument('--square',action='store_true')
args=parser.parse_args()
project=args.project.resolve()
out=args.dest.resolve()
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(project/'design'))
from case_one import pt,ks,ds,ls,hs,box,rr,cyl,M,pi,union,tm,hexagon
from fit_verify import read,positions
from supports import feet
firmware=project/'firmware'
if not firmware.exists():firmware=project.parent/'firmware/CIRCUITPY'
sys.path.insert(0,str(firmware))
import screen,controls
src=project/'Build/parts.json'
if not src.exists():src=project/'design/parts.json'
parts=json.loads(src.read_text())
kicad=sx.loads((project/'board.kicad_pcb').read_text())
def many(o,k):return [e for e in o if type(e)==list and str(e[0])==k]
def one(o,k):return next((e[1:]for e in many(o,k)),[])
fps={one(f,'property')[1]:f for f in many(kicad,'footprint')}
assert set(fps)==set(parts)==set(positions) and len(parts)==97
for ref,f in fps.items():
 t=one(f,'transform');assert one(t,'rotate')==[0] and math.dist(one(t,'translate'),parts[ref]['xy'])<.0001
assert ks==[positions['SW'+str(i)]for i in range(1,16)] and ls==[positions['SW'+str(i)]for i in range(16,19)]
assert ds==[positions['ENC1']]
charcoal='20232A';grey='393D45';coal='0E1118';ivory='E7E4DA';sun='FF6321';silver='B2BAC0';steel='717985';gold='D7A652';green='185440'
table=collections.defaultdict(list)
def piece(k,c,solid):
 assert solid.status()==mf.Error.NoError and not solid.is_empty(),(k,c)
 table[k+'_'+c].append(solid)
def rounded(x,y,w,d,r,a,b,n=8):
 return M.batch_hull([cyl(x+i*(w/2-r),y+j*(d/2-r),r,a,b,n)for i in (-1,1)for j in (-1,1)])
def slot(x,y,w,d,a,b,n=24):
 r=min(w,d)/2
 if w==d:return cyl(x,y,r,a,b,n)
 return M.batch_hull([cyl(x+i*(w/2-r),y+i*(d/2-r),r,a,b,n)for i in (-1,1)])
def stroke(a,b,width,z0,z1):
 h=math.dist(a,b)
 return box(0,0,h,width,z0,z1).rotate([0,0,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))]).translate([.5*(a[0]+b[0]),.5*(a[1]+b[1]),0])
def board():
 holes=[cyl(x,y,1.65,-2,.4,48)for x,y in hs]
 n=0
 for ref,f in fps.items():
  x,y=positions[ref]
  for a in many(f,'pad'):
   px,py=one(a,'at')[:2];w,h=one(a,'size')[:2];X=x+px;Y=y-py
   dr=one(a,'drill')
   if dr:
    aa,bb=dr[-2:] if len(dr)>1 else (dr[0],dr[0])
    hole=slot(X,Y,aa,bb,-2,.42)
    holes.append(hole)
    if not a[1]:continue
    if str(a[3])=='rect':land=box(X,Y,w,h,-1.635,.045)
    else:land=slot(X,Y,w,h,-1.635,.045)
    piece('Lands',gold,land-hole)
    # Underside fillets and the rectangular tails are illustrative.
    solder=slot(X,Y,.86*w,.86*h,-1.855,-1.639,16)
    piece('Solder',silver,solder)
    if ref=='ENC1':
     w,h=(.45,2.4) if aa!=bb else (.76,.3)
    elif ref in ('SW16','SW17','SW18'):w,h=(.48,.22)if aa>=1 else(.37,.20)
    else:w,h=.30,.78
    piece('Hardware',silver,box(X,Y,w,h,-3.5,1.0))
   else:
    piece('Lands',gold,rounded(X,Y,w,h,min(.10,min(w,h)/5),.005,.045))
   n+=1
 assert n==365
 v=many(kicad,'via')
 for a in v:
  x,y=pt(one(a,'at'));r=one(a,'drill')[0]/2;od=one(a,'size')[0]/2
  holes.append(cyl(x,y,r,-2,.47,12))
  piece('Annuli','22644C',cyl(x,y,od,.001,.013,14)-cyl(x,y,r,-.1,.1,12))
 if v:
  for t in many(kicad,'segment'):
   side=one(t,'layer')[0]
   if side not in ('F.Cu','B.Cu'):continue
   p1=pt(one(t,'start'));p2=pt(one(t,'end'));z=.004 if side=='F.Cu'else -1.61
   piece('Tracks','25674E',stroke(p1,p2,one(t,'width')[0],z,z+.006))
 piece('PCB',green,box(0,0,140,106,-1.6,0)-union(holes))
 print(n,'numbered contacts',len(holes)-len(v),'mechanical and land openings',len(v),'vias')
def discretes():
 done=set()
 for ref,f in fps.items():
  x,y=positions[ref]
  def single(c,s):piece('Discretes',c,s)
  if ref in ('C18','C19','C26'):
   single(charcoal,rounded(x,y,6.6,6.6,.72,.055,.7))
   single(silver,cyl(x,y,3.15,.7,5.38,48))
   single(steel,cyl(x,y,2.88,5.38,5.43,48))
   single(coal,cyl(x,y,2.87,5.43,5.46,48)^box(x+2.35,y,1.8,6,5.427,5.48))
   single(ivory,box(x+2.08,y,.25,1.43,5.46,5.48))
   for sign in (-1,1):single(silver,box(x+sign*2.98,y,1.34,1.1,.05,.26))
  elif ref=='D1':
   single(coal,rounded(x,y,2.7,1.6,.18,.16,1.18))
   single(silver,box(x-.88,y,.29,1.6,1.18,1.2))
   for sign in (-1,1):single(silver,box(x+sign*1.55,y,.74,.6,.05,.31))
  elif ref[0]in 'RC':
   w,h,z=(3.2,1.6,.6)if ref=='R25' else (2,1.25,1.17)if '0805'in parts[ref]['footprint'] else (1.6,.8,.52 if ref[0]=='R'else .8)
   single('AD8052' if ref[0]=='C' else coal,box(x,y,w-.38,h,.105,z))
   for sign in (-1,1):single(silver,box(x+sign*(w/2-.1),y,.24,h+.015,.05,z+.009))
  elif ref[0]=='U'and ref!='U1':
   big=ref in ('U2','U3')
   w,h,z=(4.4,7.8,1.15) if big else (1.6,2.9,1.25)
   single(coal,rounded(x,y,w,h,.12,.19,z))
   single(steel,cyl(x-w/2+.37,y+h/2-.37,.17,z,z+.012,16))
   for pad in many(f,'pad'):
    dx,dy=one(pad,'at')[:2]
    lead=.23 if big else .34;foot=.50 if big else .37
    s=1 if dx>0 else -1
    a=box(x+dx,y-dy,foot,lead,.05,.19)
    b=box(x+dx-s*foot*.6,y-dy,.14,lead,.1,.55)
    c=box(x+s*w/2,y-dy,.14,lead,.48,.62)
    single(silver,M.batch_hull([a,box(x+dx-s*foot*.6,y-dy,.14,lead,.1,.22)])+b+M.batch_hull([c,box(x+dx-s*foot*.6,y-dy,.14,lead,.43,.57)]))
  else:continue
  done.add(ref)
 assert len(done)==76,(len(done),set(fps)-done)
def controls_3d():
 def part(c,s):piece('Hardware',c,s)
 for x,y in ks:
  part(coal,rounded(x,y,12,12,1,0,3.46,12))
  part(silver,rounded(x,y,11.8,11.8,.7,3.46,3.63,12))
  part(charcoal,cyl(x,y,3.55,3.63,4.3,32))
  part(coal,cyl(x,y,2.15,4.29,5.5,24))
  part(grey,rounded(x,y,3.8,3.8,.12,5.5,7.3))
  for sign in (-1,1):
   part(coal,cyl(x,y+sign*4.50,.8,-1.6,0,16))
   for sign2 in (-1,1):
    part(coal,cyl(x+sign*4.21,y+sign2*4.21,.64,3.63,3.92,12))
    part(silver,box(x+sign*6.02,y+sign2*2.5,.78,.80,.34,1.19))
 for x,y in ls:
  part(coal,rounded(x,y,6.8,7.2,.42,.05,3.10))
  part(silver,rounded(x,y,6.72,7.0,.42,3.10,3.32))
  part('B8C3C6',box(x,y,3.92,3.01,3.32,6.28))
  part(ivory,box(x,y,5.4,3.7,6.28,7))
  for a in (-2.55,2.55):
   for b in (-2.72,2.72):part(steel,cyl(x+a,y+b,.52,3.32,3.63,12))
 x,y=ds[0]
 part(steel,rounded(x,y,11.7,12.4,1,0,5.1,16))
 part(coal,rounded(x,y,11.1,11.6,.9,5.1,6.04,16))
 part(silver,cyl(x,y,4.55,6.04,7.32))
 part(steel,cyl(x,y,3.49,7.32,11.48))
 for j in range(8):part(silver,cyl(x,y,3.52,7.5+j*.50,7.62+j*.50,48))
 stem=cyl(x,y,3,11.48,19.48)-box(x,y+4,10,5,14.48,21)
 part(steel,stem)
 for sign in (-1,1):
  part(silver,box(x+sign*5.5,y,.48,2.4,.9,4.7))
  for a in ((-2.5,2.5)if sign==1 else(-2.5,0,2.5)):part(gold,box(x+a,y+(7 if sign==1 else -7.5),.75,.32,.2,1.2))
def module():
 def add(color,s):piece('USB',color,s)
 x,y=positions['U1']
 # Reconstructed component envelopes from the controller datums, with 0.10 mm nominal solder.
 plate=rounded(x,42.2635,17.78,20.955,1.05,.10,1.35,24)
 for a in many(fps['U1'],'pad'):
  dx,dy=one(a,'at')[:2]
  X=x+8.89*(1 if dx>0 else -1);Y=y-dy
  cut=cyl(X,Y,.47,-.13,1.53,22)
  plate-=cut
  add(gold,(cyl(X,Y,.87,.06,1.39,20)-cut)^box(x,Y,17.78,2.04,0,1.4))
  add(silver,M.batch_hull([box(X,Y,1.02,1.2,.04,.15),box(X,Y,.13,.72,.9,.96)]))
 add('162635',plate)
 def socket(w,h,r,near,far):
  return rounded(0,0,w,h,r,-far,-near,36).rotate([90,0,0]).translate([32.4927,0,2.46])
 shield=socket(8.94,4.20,2,46.968,54.268)-socket(8.34,3.60,1.78,48.9,54.48)
 add(silver,shield)
 add(coal,socket(8.26,3.52,1.73,48.84,49.01))
 add(coal,rounded(32.4927,51.24,6.70,4.65,.23,2.61,3.24,16))
 for i in range(12):
  for z in (2.585,3.241):add(gold,box(32.4927+(i-5.5)*.50,51.25,.24,3.82,z,z+.023))
 add(steel,rounded(x,40.506,12.60,10.6,.48,1.35,3.32,24))
 add('A4ACAF',rounded(x,40.506,12.23,10.23,.35,3.32,3.35,24))
 add(steel,rounded(26.785,50.86,1.60,2.60,.22,1.35,1.98))
 add(ivory,cyl(26.785,50.86,.62,1.98,2.42,20))
 add(ivory,box(37.087,33.334,3.50,2.65,1.35,2.29))
 add(steel,box(30.692,32.862,3.20,1.6,1.35,1.85))
 for i in range(5):
  add(gold,box(25.78+i*.67,33.43,.41,1.16,1.35,1.65))
  add(coal,box(35.35+(i-2)*.88,46.25,.63,.54,1.35,1.89))
def panel():
 def add(c,s):piece('OLED',c,s)
 # 0.15 mm mounting allowance, 1.3 mm glass stack and optical surface.
 add(charcoal,box(0,38.70,24.74,16.60,.04,.15))
 add('060B12',rounded(0,38.70,24.74,16.60,.25,.15,1.45,18))
 add('121820',box(0,40.2125,22.74,12.175,1.45,1.475))
 add('181919',box(0,31.85,22.6,1.37,1.45,1.476))
 add('A4652C',box(0,27.7,8,6,.11,.2))
 add('A4652C',M.batch_hull([box(0,25.1,8,.2,.11,.2),box(0,21,22,.2,.11,.2)]))
 add('A4652C',box(0,19.83,22,2.76,.11,.2))
 for i in range(30):
  a=(i-14.5)*.7
  add(gold,box(a,17.48,.4,2.05,.045,.21))
  add('B97939',stroke((a,18.4),(a,21.04),.115,.201,.219))
  add('BD833D',stroke((a,21.04),(a*.35,25.20),.12,.201,.216))
  add('B97939',stroke((a*.35,25.2),(a*.35,30.55),.10,.201,.219))
 class SimBus:
  def try_lock(self):return True
  def unlock(self):pass
  def scan(self):return [60]
  def writeto(self,*args):pass
 d=screen.Panel(SimBus());d.draw(0,controls.BANKS[0])
 for y in range(64):
  start=None
  for x in range(129):
   lit=x<128 and d.buf[1+x+128*(y//8)]&(1<<(y%8))
   if lit and start is None:start=x
   if start is not None and not lit:
    add('D9FAFF',box((start+x-128)*21.74/256,40.2125+(31.5-y)*11.175/64,(x-start)*21.74/128,.165,1.485,1.505))
    start=None
def shell():
 piece('Tray','20232A',read('01-Tray',-10,False))
 piece('Cover',grey,read('Alt-OLED-square' if args.square else '02-Direct-round',10))
 key=read('Alt-Square-x15' if args.square else '03-Round-x15',11.92)
 bank=read('05-Translucent-bank-x3',12.10)
 for i,(x,y) in enumerate(ks):
  piece('Keys',sun if i==4 else ivory if i<10 else charcoal,key.translate([x,y,0]))
 for i,(x,y)in enumerate(ls):piece('Banks','FF450F' if i==0 else '828791',bank.translate([x,y,0]))
 x,y=ds[0]
 piece('Dials',silver,read('04-Dial-x1',22.70).translate([x,y,0]))
 piece('Dials',coal,rr(x,y+6.28,1.03,4.55,.49,22.145,22.21))
 for x,y in hs:
  head=M.batch_hull([cyl(x,y,2.85,10,10.38,48),cyl(x,y,2.58,10.9,11,48),cyl(x,y,1.84,11.61,11.65,48)])-hexagon(x,y,2.0,10.60,11.93)
  piece('Fixings',charcoal,head)
  piece('Fixings',steel,cyl(x,y,1.445,-8,10,24))
  nut=hexagon(x,y,5.50,-7.6,-5.2)-cyl(x,y,1.50,-8,-5,24)
  piece('Tray',steel,nut)
 for x,y in feet:piece('Tray',coal,cyl(x,y,4,-11.0,-9.4,36))
def make():
 board();discretes();controls_3d();module();panel();shell()
 scene=tr.Scene()
 for k,items in table.items():
  c=k.split('_')[-1]
  # Each color is a separate mesh. Keep device subgroups for the browser assembly animation.
  meshes=[]
  for solid in items:
   m=solid.to_mesh64()
   meshes.append(tr.Trimesh(m.vert_properties[:,:3],m.tri_verts,process=False))
  g=tr.util.concatenate(meshes)
  if k.startswith(('Tray','Cover','Banks','Keys','Dials','Fixings','PCB','USB','OLED','Hardware','Discretes','Solder','Lands')):
   g=tr.graph.smooth_shade(g,angle=math.radians(37),facet_minarea=None)
  g.apply_transform(rotation_matrix(-pi/2,[1,0,0]))
  g.apply_scale(.001)
  alloy=c in [silver,steel,gold,'A4ACAF']
  color=[max(1,round(255*(v/255)**2.15)) for v in bytes.fromhex(c)]+[255]
  material=PBRMaterial(name=k,baseColorFactor=color,roughnessFactor=.34 if alloy else .47,metallicFactor=.75 if alloy else .035,doubleSided=False)
  if c=='D9FAFF':material.emissiveFactor=[.67,.98,1.]
  if c=='FF450F':material.emissiveFactor=[.90,.09,.01]
  g.visual=tr.visual.TextureVisuals(material=material)
  scene.add_geometry(g,node_name=k,geom_name=k)
 # Flat legends are removable 1:1 decals. Keep separate from STL geometry.
 import pymupdf
 icons=json.loads((Path(__file__).parent/'icons.json').read_text())
 for i,(x,y)in enumerate(ks):
  ink='#181C20' if i<10 and i!=4 else '#F5F5ED'
  svg=("<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24'><g fill='none' stroke='"+ink+"' stroke-width='2.1' stroke-linecap='round' stroke-linejoin='round'>"+icons[i].replace('currentColor',ink)+"</g></svg>")
  with pymupdf.open(stream=svg.encode(),filetype='svg')as d:
   pix=d[0].get_pixmap(alpha=True,matrix=pymupdf.Matrix(8,8))
   image=Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGBA')
   assert image.getchannel(3).getbbox()
  verts=np.array([[x+a,11.946,-y+b]for a,b in [(-4.2,-4.2),(-4.2,4.2),(4.2,4.2),(4.2,-4.2)]])*.001
  mat=PBRMaterial(name='Legend'+str(i+1),baseColorTexture=image,metallicFactor=.0,roughnessFactor=.67,alphaMode='BLEND',doubleSided=False)
  label=tr.Trimesh(verts,[[0,1,2],[2,3,0]],process=False)
  label.visual=tr.visual.TextureVisuals(uv=np.array([[0,1],[0,0],[1,0],[1,1]],float),material=mat)
  name='Legend_'+str(i+1).zfill(2)
  scene.add_geometry(label,node_name=name,geom_name=name)
 glb=out/('Direct-03-square.glb' if args.square else 'Direct-03.glb')
 glb.write_bytes(tr.exchange.gltf.export_glb(scene,include_normals=True))
 check=tr.load_scene(glb)
 assert np.allclose(check.extents*1e3,[148,33.70,114],atol=.015)
 assert len(check.geometry)==len(table)+15
 print(glb.name,len(check.geometry),'submeshes',sum(len(m.faces)for m in check.geometry.values()),'triangles',glb.stat().st_size,'bytes',np.round(check.extents*1e3,3))
if __name__=='__main__':make()
