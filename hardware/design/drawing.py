"""Top-side reference from the actual Fabdesk footprints and pads."""
from pathlib import Path
import sexpdata as sex
import json
from html import escape
import sys
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
parts=json.loads((root/'Build/parts.json').read_text())
board=sex.loads((root/'board.kicad_pcb').read_text())
def many(a,k):return [v for v in a if isinstance(v,list) and str(v[0])==k]
def one(a,k):return many(a,k)[0]
assert len(parts)==len(many(board,'footprint'))==57
assert len({row['sku'] for row in parts.values()})==17
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 235 158" width="1645" height="1106" font-family="Helvetica,Arial,sans-serif">']
def rect(x,y,w,h,fill,r=0,line='none',sw=.12):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{line}" stroke-width="{sw}"/>')
def circ(x,y,r,fill):svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')
def text(x,y,t,s=2.2,ink='#19352b',weight=400,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{s}" text-anchor="{anchor}" fill="{ink}" font-weight="{weight}">{escape(t)}</text>')
def label(x,y,t,s=1.25,c='#fff'):text(x,y,t,s,c,700,'middle')
dark='#152e28'; green='#86e899';gold='#ffd080';muted='#49665c';white='#fff'
rect(0,0,235,158,'#f1f5f1');rect(0,0,235,25,dark)
text(8,8,'OPEN STREAM PAD     /     VALUE 07                                           ASSEMBLY REVIEW',2.2,green,700)
text(8,19,'Placement and mounting',6.6,white,700)
text(227,10,'TOP SIDE     /     USB-C AT REAR',2.4,white,700,'end')
text(227,18,'140 × 106 mm     /     2 LAYERS     /     57 PARTS',2.5,green,400,'end')
svg.append('<g transform="translate(8,35)">')
rect(0,0,140,106,'#194938')
for g in many(board,'gr_circle'):
    x,y=one(g,'center')[1:];circ(x,y,abs(one(g,'end')[1]-x) or abs(one(g,'end')[2]-y),'#f1f5f1')
for r,v in parts.items():
    x,y=v['xy']
    if r.startswith('SW'):
        if int(r[2:])<16:
            rect(x-6,y-6,12,12,'#102723',.7,'#9eb7a8');circ(x,y,3.85,'#e1ebe3')
            label(x,y+.55,r[2:].zfill(2),1.7,dark)
        else:
            rect(x-3.4,y-3.6,6.8,7.2,'#102723',.3,white);circ(x,y,1.95,green)
            label(x,y+.5,str(int(r[2:])-15),1.5,dark)
            label(x,y-5,r)
            label(x+.9,y+5.3,'+',1.8,gold)
    elif r=='ENC1':
        rect(x-5.7,y-6,11.4,12,'#91a39c',.9);circ(x,y,3.1,dark);label(x,y+.6,'DIAL',1.4)
    elif r=='DS1':
        rect(56.35,1.06,27.30,27.80,'#14507e',.4,green,.24)
        rect(57.63,5.93,24.74,16.9,dark,.4)
        rect(59.13,7.50,21.74,10.86,'#0d1918',.4)
        label(70,12.4,'OLED',2.6,green);label(70,15.6,'128 × 64',1.6)
        for px,py in ((60.8,26.9),(79.2,26.9)):circ(px,py,2.1,'#f1f5f1')
        label(70,27,'DS1 on header J1',1.7)
    elif r=='J1':continue
    elif r=='U1':
        rect(x-8.89,y-10.54,17.78,21,'#102723',1.1,white)
        rect(x-4.5,y-12.05,9,6.9,'#bccfc3',.6)
        label(x,y-8.5,'USB-C',1.55,dark);label(x,y+1,'U1',2.7,green);label(x,y+4,'XIAO',1.7)
    elif r[0] in 'UQ':
        w,h=(4.45,7.8) if r in ('U2','U3') else (1.65,2.9)
        rect(x-w/2,y-h/2,w,h,'#0e201a',.28,'#90aa9e');label(x,y+.19,r,.80) if r not in ('U2','U3') else label(x,y+.4,r,1.65)
    else:
        w,h=(2,1.25) if v['footprint']=='Cap0805' else (1.6,.80)
        rect(x-w/2,y-h/2,w,h,'#bd9562' if r.startswith('C')else '#152524',.06)
for f in many(board,'footprint'):
    x,y=one(one(f,'transform'),'translate')[1:]
    ref=one(f,'property')[2]
    assert [x,y]==parts[ref]['xy'] and one(one(f,'transform'),'rotate')[1]==0
    for a in many(f,'pad'):
        i=a[1];u,v=one(a,'at')[1:3];w,h=one(a,'size')[1:]
        px=x+u;py=y+v
        if ref=='ENC1' and i in ('L','R'):
            assert px=={'L':118.5,'R':129.5}[i] and py==20 and one(a,'drill')[-2:]==[1.9,4.2]
        if ref=='DS1':assert abs(px-(66.19+(int(i)-1)*2.54))<.001 and abs(py-2.5)<.001
        if ref.startswith('SW') and i=='L1':assert abs(u-.90)<.001 and abs(v-3.10)<.001
        color=green if (ref[0] in 'UQ' or ref=='DS1') and i=='1' else gold
        if str(a[2])=='smd':rect(px-w/2,py-h/2,w,h,color,.06)
        else:
            rect(px-w/2,py-h/2,w,h,color if i else '#728e85',w/2)
            d=one(a,'drill')[1:]
            a,b=d[-2:] if len(d)>1 else (d[0],d[0])
            rect(px-a/2,py-b/2,a,b,dark,a/2)
        if ref[0] in 'UQ' and i=='1':
            circ(px,py,.21,dark)
            if ref=='U1':label(px-2.4,py+.6,'1',1.7,green)
assert len(many(board,'gr_circle'))==8
svg.append('</g>')
def note(y,ttl,lines):
    text(156,y,ttl,2.9,dark,700)
    for j,l in enumerate(lines):text(156,y+5+j*3.9,l,2.26,muted)
note(37,'01   /   OLED module',[
    'Fit header J1 first, plastic body on the board.',
    'Put DS1 on top, glass up, pins at the rear edge.',
    'Order from the left: GND, VCC, SCL, SDA.',
    'Solder the four pins on both boards.',
    'Keep the module flat and square to the edge.',
    'Never fit a module marked VCC, GND, SCL, SDA.'])
note(77,'02   /   USB-C controller',[
    'Seat the XIAO flat. Solder all 14 edge pads.',
    'USB-C overhangs the rear edge by 1.27 mm.',
    'Leave the battery and debug pads isolated.',
    'Green pads on U parts indicate pin 1.'])
note(102,'03   /   Check before release',[
    'U2 and U3 use 270° in the JLCPCB file.',
    'U4 and U12 use 180°. Verify every offset.',
    'Bank LED common anode is the lower right',
    'inner lead marked +.',
    'ENC1 slots on 11 mm centers. Solder both.'])
rect(156,131,71,10,'#fce9c8',1)
text(191.5,137.1,'HOLD   /   FACTORY REVIEW + POWER TEST',2.28,'#764008',700,'middle')
text(8,150,'Top left is (0, 0) mm. X increases right. Y increases down. The placement CSV uses negative Y. Component outlines are nominal.',2.38,muted)
svg.append('</svg>')
(root/'Build/Assembly.svg').write_text(''.join(svg))
