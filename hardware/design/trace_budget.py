"""Path-by-path copper voltage and bus loading estimates for the assembled PCB.
Read the actual Fabdesk save. Use mm and milliamps. No SIP, contacts or USB cable in this model.
"""
from pathlib import Path
from math import pi,hypot,dist,log,sqrt
from collections import defaultdict,Counter
import argparse,heapq,sys,json
import sexpdata as sx
def all_of(a,n):return [t for t in a if type(t)==list and str(t[0])==n]
def one(a,n):return all_of(a,n)[0][1]
def coords(a,n):return all_of(a,n)[0][1:3]
def xy(pos):return tuple(round(float(x)*8)for x in pos)
rails=('V3V3','USB5','KEY_3V','DISPLAY5','CHARGE','VKEEP','VRAW','VBAT','OLED_LOGIC','IO_PULL')
buses=('SDA','SCL','RGB_SDA','RGB_SCL')
class Network:
 def __init__(self,project,heat=1.,etch=0.):
  self.p=Path(project)
  self.body=sx.loads((self.p/'board.kicad_pcb').read_text())
  self.nodes={};self.edges=defaultdict(dict);self.spans=defaultdict(list);self.vias=Counter();self.pads=defaultdict(list)
  self.heat=heat
  def edge(a,b,r):
   assert r>0
   if b in self.edges[a]:r=min(self.edges[a][b],r)
   self.edges[a][b]=r
   self.edges[b][a]=r
  for item in all_of(self.body,'footprint'):
   ref=all_of(item,'property')[0][2];t=all_of(item,'transform')[0]
   assert one(t,'rotate')==0
   x,y=coords(t,'translate')
   for pad in all_of(item,'pad'):
    if not all_of(pad,'net'):continue
    n=one(pad,'net')
    if n not in (*rails,*buses):continue
    ix,iy=coords(pad,'at')
    a,b=xy((x+ix,y+iy))
    self.nodes[ref+'.'+str(pad[1])]=(n,a,b,'F.Cu')
    self.pads[n].append((ref+'.'+str(pad[1]),*coords(pad,'size')))
    if str(pad[2])=='thru_hole':
     for level in ['B.Cu','In2.Cu']:edge((n,a,b,'F.Cu'),(n,a,b,level),.001*heat)
  # Use rho 2.10e-8 ohm m and 30 um external, 15 um internal. Not a fabrication guarantee.
  for item in all_of(self.body,'segment'):
   n=one(item,'net')
   if n not in (*rails,*buses):continue
   layer=one(item,'layer')
   assert layer in ['F.Cu','B.Cu','In2.Cu']
   w=one(item,'width')
   start,end=xy(coords(item,'start')),xy(coords(item,'end'))
   dx,dy=[j-i for i,j in zip(start,end)]
   steps=max(abs(dx),abs(dy))
   assert steps and abs(dx)in(steps,0) and abs(dy)in(steps,0)
   r=dist(start,end)/8/(w*(1-etch))*(.0014 if layer=='In2.Cu' else .0007)*heat
   self.spans[n].append((dist(start,end)/8,w,layer))
   a,b=start
   for k in range(steps):
    u,v=a+dx//steps,b+dy//steps
    edge((n,a,b,layer),(n,u,v,layer),r/steps)
    a,b=u,v
  for item in all_of(self.body,'via'):
   n=one(item,'net')
   if n not in (*rails,*buses):continue
   a,b=xy(coords(item,'at'))
   # 18 micron via wall, full board depth on either transition.
   r=2.1e-8*.0016/(pi*one(item,'drill')*.001*18e-6)*heat
   self.vias[n]+=1
   z=('F.Cu','B.Cu','In2.Cu')
   for i,lev in enumerate(z):
    for other in z[i+1:]:edge((n,a,b,lev),(n,a,b,other),r)
  self.table={}
 def resistance(self,src):
  if src in self.table:return self.table[src]
  origin=self.nodes[src]
  queue=[(0.,origin)];seen={}
  while queue:
   d,p=heapq.heappop(queue)
   if p in seen:continue
   seen[p]=d
   for q,r in self.edges[p].items():
    if q not in seen:heapq.heappush(queue,(d+r,q))
  values={}
  for tag,pos in self.nodes.items():
   if pos[0]!=origin[0]:continue
   assert pos in seen,(src,tag,pos,'graph needs manual review')
   values[tag]=seen[pos]
  self.table[src]=values
  return values
 def drop(self,src,dst,loads):
  # A positive load on a resistive net cannot contribute more to a probe's
  # voltage loss than its own path drop or the probe's path drop at that current.
  # Sum both-port upper limits. This does not assume disjoint or series branches.
  r=self.resistance(src)
  return sum(ma*min(r[d],r[dst])for d,ma in loads.items())
 def check(self):
  def bound(bank):
   # U1.14 is the carrier USB5 boundary. Do not count cable or module drop here.
   # Single lit bank. Allow 25 mA instantaneous light and 3 or 4 mA at VKEEP.
   logic=3 if len(all_of(self.body,'footprint'))==97 else 4
   pump=34.5
   feed=logic+pump
   source=self.drop('U1.14','U10.1',{'U10.1':feed,'SW%d.L1'%bank:25,'R23.1':.06})
   sw10=.16*feed
   in5=self.drop('U10.6','U5.1',{'U5.1':pump,'R25.2':logic})
   charge=self.drop('U10.6','R25.2',{'U5.1':pump,'R25.2':logic})
   charge+=self.drop('R25.1','D1.2',{'D1.2':logic})
   hold=self.drop('D1.1','U4.1',{'U4.1':logic})
   raw=self.drop('U5.5','U9.1',{'U9.1':32,**{'R%d.2'%k:2.0 for k in (30,31) if self.nodes.get('R%d.2'%k,('',))[0]=='VRAW'}})
   sw9=.16*32
   bias=self.drop('U9.6','DS1.6',{'DS1.6':32})
   logic_out=self.drop('U4.5','DS1.9',{'U7.5':.70,'U11.1':1.40,'DS1.9':.22,'R22.2':.28,'R26.2':.28,'R10.1':.13,**({'R30.1':1.07} if self.nodes.get('R30.1',('',))[0]=='OLED_LOGIC' else {})})
   # Named loads guard ground-referenced setpoints. The explicit positive lead estimates are not loop drops.
   ctl=self.drop('U1.12','U12.1',{'U12.1':13,'U2.4':6})
   led=self.drop('U1.14','SW%d.L1'%bank,{'U10.1':feed,'SW%d.L1'%bank:25,'R23.1':.06})
   start=self.drop('U1.14','U10.1',{'U10.1':52,'R23.1':.06})
   return dict(USBtoGate=source,Gate=sw10,toR25andD1=charge,diodeToU4=hold,
        totalU4=source+sw10+charge+hold,totalU5=source+sw10+in5,
        U5toPanel=raw+sw9+bias,U4toPanel=logic_out,USBtoBank=led,sourceToKeyGate=ctl,chargeToGate=start)
  return {str(i):bound(i)for i in (16,17,18)}
 def capacitance(self):
  # Approximate outer-layer line capacitance from quasi-static microstrip.
  # Add 25 percent to the bare line for fringe/coupling, 0.65 pF per via,
  # and fringe-enhanced parallel-plate area for pads. In2 conservatively as 0.18 pF/mm.
  # Terminal and module inputs must fit the residual budget, including flex.
  c={}
  for name in buses:
   wire=0.
   for length,width,z in self.spans[name]:
    h=.2104;er=4.4;u=(width+.035)/h
    eff=(er+1)/2+(er-1)/2/sqrt(1+12/u)
    zo=60/sqrt(eff)*log(8/u+.25*u)if u<1 else 120*pi/(sqrt(eff)*(u+1.393+.667*log(u+1.444)))
    rate=1e9*sqrt(eff)/(zo*299792458.)
    wire+=length*(.18 if z=='In2.Cu' else rate)*1.25
   via=.65*self.vias[name]
   surface=sum(8.854e-3*4.4*w*h/.2104*1.55 for pad,w,h in self.pads[name])
   cap=wire+via+surface
   c[name]=dict(mm=sum(k for k,_,_ in self.spans[name]),vias=self.vias[name],wire_pF=wire,via_pF=via,pads_pF=surface,carrier_pF=cap)
  return c
def analyze(folder):
 c=Network(folder)
 nom=c.check()
 stress=Network(folder,heat=1.10,etch=.20).check()
 return {'feed_mV':nom,'stress_mV':stress,'capacitance':c.capacitance()}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('project',nargs='?',default=str(Path(__file__).resolve().parents[1]))
 p.add_argument('--json',action='store_true')
 args=p.parse_args()
 v=analyze(args.project)
 if args.json:print(json.dumps(v,indent=2));sys.exit(0)
 print('Copper estimate from routed board. mV, positive lead only. Internal 15 um, outer 30 um, via wall 18 um.')
 print('USB5 begins at U1.14. Switch estimate 160 milliohms per U9/U10. Excludes USB cable, controller, local pads and ground.')
 for f in ('feed_mV','stress_mV'):
  print(f,'upper estimates across the three selectable banks')
  for k in v[f]['16']:print('  %-19s %7.3f'%(k,max(d[k]for d in v[f].values())))
 print('Stress assumes 20 percent width loss plus 10 percent resistivity increase. Capacitance is estimated, excluding device pins and flex.')
 for k,a in v['capacitance'].items():
  print('%s %.2f mm, %d vias and %.1f pF on the carrier.'%(k,a['mm'],a['vias'],a['carrier_pF']))
