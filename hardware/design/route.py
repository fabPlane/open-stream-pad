"""Create a two-layer Fabdesk pcb_copper candidate. Build router.cpp using a C++17 compiler."""
import math,subprocess,sys,json,random
from pathlib import Path
import sexpdata as sex
from layout import *
root=Path(__file__).resolve().parents[1]
def subs(a,k):return [n for n in a if isinstance(n,list) and str(n[0])==k]
def sub(a,k):return subs(a,k)[0]
board=sex.loads((root/'board.kicad_pcb').read_text())
names=[''];commands=[];pins={};nets={}
def emit(op,n,*args):
    if n not in names:names.append(n)
    commands.append(' '.join(map(str,[op,names.index(n),*args])))
for f in sorted(subs(board,'footprint'),key=lambda f:sub(f,'property')[2]):
    trans=sub(f,'transform');_,x0,y0=sub(trans,'translate')
    assert sub(trans,'rotate')[1]==0
    ref=sub(f,'property')[2]
    for p in subs(f,'pad'):
        side=0 if str(p[2])=='smd' else 2
        n=sub(p,'net')[1] if subs(p,'net') else 'drill'
        _,u,v=sub(p,'at')[:3]
        x,y=round(x0+u,5),round(y0+v,5)
        pt=(x,y,side)
        if ref=='U3' and (n.startswith('KEY') and n!='KEY_IRQ' or n=='BANK3'):
            number=int(p[1])
            # Alternate inner/outer escapes from TSSOP pads. Each starts on its own land.
            if (ref=='U3' and number in (4,6,8,10,13,15,17,19,22)) or (ref=='U2' and number in (2,5,8,13,15,17,19,21)):
                outer=False
            else:outer=True
            shift=1.7 if outer else -1.65
            u0=round((x+(1 if u>0 else -1)*shift)*8)/8
            v0=round(y*8)/8
            emit('T',n,0,round(x*8)/8,v0,u0,v0,.22)
            pt=(u0,v0,0)
        if n!='drill':nets.setdefault(n,[]).append(pt)
        w,h=sub(p,'size')[1:]
        emit('O',n,side,x,y,w,h,min(w,h)/2 if str(p[3]) in ('circle','oval') else 0)
for hs,r in [(holes,3.25),(posts,2.30)]:
    for x,y in hs:emit('O','drill',2,x,y,r*2,r*2,r)
# Leave the antenna region clear. No vias against flat underside contacts or glass.
emit('O','drill',2,100.75,22,7.7,6.4,0)
emit('H','drill',2,102.5,11,13.6,21.7,0)
emit('H','drill',2,70,14.35,25.4,17.2,0)
tasks=[]
for n,pts in nets.items():
    todo=pts[1:];done=[pts[0]]
    while todo:
        d,a,b=min((math.dist(a[:2],b[:2]),a,b) for a in done for b in todo)
        done.append(b);todo.remove(b)
        tasks.append((d,n,a,b))
base=commands[:]
priority={n:1.0 for n in nets}
for seed in range(240):
    r=random.Random(seed);commands=base[:]
    def rank(t):
        d,n,a,b=t
        if n in ('IREF','VCAP','FLY1_HI','FLY1_LO','FLY2_HI','FLY2_LO','PUMP','VCOMH','FB1','FB2','VSENSE','MANUAL_N'):return .0001
        weight=.43 if n in ('V3V3','RGB_SDA','RGB_SCL') else 1.
        if any(p[0] in (20.1,25.9) for p in (a,b)):weight*=.48
        return (min(d,60)+2)*priority[n]*weight*(.75+.5*r.random())
    if seed==0 or seed%45==0: seq=sorted(tasks,key=rank)
    for d,n,a,b in seq:
        emit('R',n,a[2],a[0],a[1],*b)
    res=subprocess.run([sys.argv[1]],input='\n'.join(commands)+'\n',text=True,capture_output=True,check=True)
    if not res.stderr:break
    bad=[int(line.split()[2]) for line in res.stderr.splitlines()]
    print(seed,[(i,seq[i][1])for i in bad],flush=True)
    for i in sorted(bad):
        t=seq.pop(i)
        seq.insert(max(0,i-r.randint(5,23)),t)
else:raise RuntimeError(res.stderr)
def pt(x,y):return dict(x=x,y=y)
tracks=[];vias=[]
for t in res.stdout.splitlines():
    op,i,*args=t.split();n=names[int(i)];args=list(map(float,args))
    if op=='T':
        z,x,y,u,v,w=args
        tracks.append(dict(start=pt(x,y),end=pt(u,v),net=n,width=w,layer=['F.Cu','B.Cu'][int(z)]))
    else:
        x,y,d=args;vias.append(dict(net=n,position=pt(x,y),diameter=d,drill=.35,layers=['F.Cu','B.Cu']))
# Stitch the back copper beside the SW3 ground pad to the front plane.
vias.append(dict(net='GND',position=pt(78.5,46.5),diameter=.7,drill=.35,layers=['F.Cu','B.Cu']))
print(len(tracks),'tracks',len(vias),'vias')
(root/'design/candidate.json').write_text(json.dumps(dict(tracks=tracks,vias=vias),indent=1)+'\n')
zones=[dict(points=[pt(.1,.1),pt(96.6,.1),pt(96.6,25.6),pt(104.9,25.6),pt(104.9,.1),pt(W-.1,.1),pt(W-.1,H-.1),pt(.1,H-.1)],layers=[side+'.Cu'],net='GND',name='Ground '+side,clearance=.25,minThickness=.25) for side in 'FB']
texts=[dict(text=t,position=pt(x,y),size=s,thickness=.16,layer='F.SilkS')for t,x,y,s in [('OPEN STREAM PAD   /   DIRECT',28,4,1.1),('LEVEL',124,5,1.2),('01',12,26,.9),('02',28,26,.9),('03',44,24.75,.9),('USB-C',102.5,26.6,1),('OLED  /  SSD1315',70,3.2,.94),('DIRECT   02',111,40,1)]]
(root/'design/apply.json').write_text(json.dumps(dict(candidateFile='design/candidate.json',zones=zones,texts=texts,checkDrc=True),indent=2)+'\n')
