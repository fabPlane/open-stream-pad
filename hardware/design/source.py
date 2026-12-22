"""Write Open Stream Pad Direct Fabdesk circuit_build input and local KiCad libraries."""
from pathlib import Path
import sys,json
from layout import *
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'firmware'))

lib=root/'One.pretty'
lib.mkdir(exist_ok=True)
symbols={}
def rect(x1,y1,x2,y2,layer='F.SilkS',width=.15):
    return f'(fp_rect (start {x1} {y1})(end {x2} {y2})(stroke(width {width})(type default))(fill none)(layer "{layer}"))'
# JLCPCB prints characters from 1.0 mm high with 0.15 mm lines.
def label(t,x,y,back=False,s=1.0,w=None):
    return f'(fp_text user "{t}"(at {x} {y})(layer "{"B" if back else "F"}.SilkS")(effects(font(size {s} {w or s})(thickness 0.15)){"(justify mirror)" if back else ""}))'
def part(name,prefix,pins,pads,box,refat,silk='',back=False):
    side='B' if back else 'F'
    courtyard=rect(*box,side+'.CrtYd',.05)
    text=f"""(footprint "{name}"(version 20240108)(generator "one")(layer "F.Cu")
(property "Reference" "REF**" (at {refat[0]} {refat[1]})(layer "{side}.SilkS")(effects(font(size 1 1)(thickness 0.16)){"(justify mirror)" if back else ""}))
(property "Value" "{name}" (at 0 0)(layer "{side}.Fab") hide (effects(font(size 1 1)(thickness 0.15))))
(attr {"smd" if not pads[0][4] else "through_hole"})
{courtyard}
{silk}"""
    if name.endswith('0805'):
        text=text.replace('(at 0 -1.62)','(at 0 -1.34)').replace('(at 0 -2.7)','(at 0 -2.15)')
    text=text.replace('(size 1 1)(thickness 0.16)','(size 1 1)(thickness 0.15)')
    for num,x,y,size,drill in pads:
        if drill=='lug':
            text+=f'\n(pad "{num}" thru_hole oval(at {x} {y})(size 2.8 4.9)(drill oval 1.9 4.2)(layers "*.Cu" "*.Mask"))'
            continue
        if not drill:
            text+=f'\n(pad "{num}" smd roundrect(at {x} {y})(size {size[0]} {size[1]})(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio 0.14))'
            continue
        kind='thru_hole'  if num else 'np_thru_hole'
        shape='rect' if str(num)=='1' and name!='MX5' else 'circle'
        text+=f'\n(pad "{num}" {kind} {shape}(at {x} {y})(size {size} {size})(drill {drill})(layers "*.Cu" "*.Mask"))'
    # Enable heat relief for through-hole soldering on both layers.
    # SMD returns use routed traces to nearby ground vias, keeping solid planar
    # copper away from fine-pitch flex pads and small two-terminal SMT lands.
    lines=text.splitlines()
    for j,line in enumerate(lines):
        if line.startswith('(pad "') and ' thru_hole ' in line:
            lines[j]=line[:-1]+' (zone_connect 1)(thermal_gap 0.28)(thermal_bridge_width 0.36))'
        elif line.startswith('(pad "') and ' smd ' in line:
            lines[j]=line[:-1]+' (zone_connect 0))'
    text='\n'.join(lines)
    (lib/(name+'.kicad_mod')).write_text(text+')\n')
    count=(len(pins)+1)//2
    h=1.27*(count+1)
    w=8.89 if count>3 else 5.08
    sym=f"""(symbol "{name}" (pin_names(offset 0.7))(in_bom yes)(on_board yes)
(property "Reference" "{prefix}" (at 0 {h+2} 0)(effects(font(size 1.27 1.27))))
(property "Value" "{name}" (at 0 {-h-2} 0)(effects(font(size 1.27 1.27))))
(property "Footprint" "One:{name}" (at 0 0 0)(effects(font(size 1 1)) hide))
(symbol "{name}_0_1"(rectangle(start {-w} {h})(end {w} {-h})(stroke(width 0.254)(type default))(fill(type background))))
(symbol "{name}_1_1" """
    for i,(num,pn) in enumerate(pins.items()):
        side=-1 if i<count else 1
        y=1.27*(count-1)-2.54*(i if side==-1 else len(pins)-1-i)
        typ='power_out' if pn in ('3V3','OUT','VOUT','VBUS') and prefix=='U' else 'power_in' if pn in ('VDD','VIN','VCC') and prefix=='U' else 'bidirectional' if pn.startswith(('GP','P0','P1')) or (name.startswith('XIAO') and pn.startswith('D')) else 'passive'
        if name=='OLED_4PIN' and pn=='VCC':
            typ='power_in'
        if name=='TPS22917_DBV' and pn=='ON':typ='input'
        sym+=f'\n(pin {typ} line (at {side*(w+2.54)} {y} {0 if side==-1 else 180})(length 2.54)(name "{pn}"(effects(font(size 1 1))))(number "{num}"(effects(font(size 1 1)))))'
    symbols[name]=sym+'))'
# Derived from Seeed's XIAO nRF52840 SMD drawing, datum (8.89, -10.5).
# Omit optional test, battery and NFC pads. Do not stencil over those contacts.
pin_names=['D'+str(i) for i in range(11)]+['3V3','GND','VBUS']
pads=[(n,x,round(-7.62+2.54*i,3),(2.75,2.0),0) for i in range(7) for n,x in [(1+i,-8.055),(14-i,8.11)]]
part('XIAO_NRF52840','U',dict(enumerate(pin_names,1)),pads,(-9.8,-10.55,9.8,10.7),(0,11.8),
     rect(-8.89,-10.537,8.89,10.418,'F.Fab')+label('1',-10.52,-7.62)+label('USB',0,-9))
# HS96L03W2C03 four-pin I2C OLED module, data sheet page 6. The datum is the middle of the pin row.
# PCB 27.30 x 27.80 mm, pins 1.44 mm below its top edge, GND VCC SCL SDA from the left.
# 1.00 mm finished holes for the 0.64 mm square pins of J1 (0.91 mm across corners).
part('OLED_4PIN','DS',{1:'GND',2:'VCC',3:'SCL',4:'SDA'},
     [(i+1,round((i-1.5)*2.54,2),0,1.8,1.0) for i in range(4)],
     (-13.9,-1.69,13.9,26.61),(-10.4,1.9),''.join(f'(fp_line (start {a} {b})(end {c} {d})(stroke(width 0.15)(type default))(layer "F.SilkS"))'
     for a,b,c,d in ((-13.65,-1.44,13.65,-1.44),(-13.65,-1.44,-13.65,26.36),(13.65,-1.44,13.65,26.36),(-6.4,26.36,6.4,26.36),(-13.65,26.36,-12,26.36),(12,26.36,13.65,26.36)))+rect(-13.65,-1.44,13.65,26.36,'F.Fab')+
     ''.join(label(t,round((i-1.5)*2.54,2),1.75,s=1.0,w=.8) for i,t in enumerate(('GND','VCC','SCL','SDA')))+
     rect(-12.37,3.43,12.37,20.33,'F.Fab')+rect(-10.87,4.93,10.87,15.79,'F.Fab'))
# J1 is the 1 x 4 pin header that joins DS1 to the board. It shares the four DS1 holes, so it
# has a BOM line and a placement but no copper, courtyard or pins of its own.
(lib/'HDR_1X4_DS1.kicad_mod').write_text('''(footprint "HDR_1X4_DS1"(version 20240108)(generator "one")(layer "F.Cu")
(property "Reference" "REF**" (at 0 -2.6)(layer "F.Fab")(effects(font(size 1 1)(thickness 0.15))))
(property "Value" "HDR_1X4_DS1" (at 0 0)(layer "F.Fab") hide (effects(font(size 1 1)(thickness 0.15))))
(attr through_hole allow_missing_courtyard)
'''+rect(-5.08,-1.27,5.08,1.27,'F.Fab',.1)+')\n')
symbols['HDR_1X4_DS1']='''(symbol "HDR_1X4_DS1" (pin_names(offset 0.7))(in_bom yes)(on_board yes)
(property "Reference" "J" (at 0 4 0)(effects(font(size 1.27 1.27))))
(property "Value" "HDR_1X4_DS1" (at 0 -4 0)(effects(font(size 1.27 1.27))))
(property "Footprint" "One:HDR_1X4_DS1" (at 0 0 0)(effects(font(size 1 1)) hide))
(symbol "HDR_1X4_DS1_0_1"(rectangle(start -5.08 2.54)(end 5.08 -2.54)(stroke(width 0.254)(type default))(fill(type background)))))'''
# SOT-23-5 lands, 3.60 mm outer, 1.60 mm gap. Used by the TLV75801PDBVR.
part('SOT23_5','U',{1:'VIN',2:'GND',3:'EN',4:'ADJ',5:'OUT'},
     [(i,x,y,(1.00,.70),0) for i,x,y in [(1,-1.30,-.95),(2,-1.30,0),(3,-1.30,.95),(4,1.30,.95),(5,1.30,-.95)]],
     (-2.05,-1.77,2.05,1.77),(0,-2.35),rect(-1.6,-1.66,-1.1,-1.55))
part('Cap0805','C',{1:'1',2:'2'},[(1,-.96,0,(1.08,1.44),0),(2,.96,0,(1.08,1.44),0)],(-1.8,-.97,1.8,.97),(0,-1.64))
part('B3F_4055','SW',{1:'B',2:'B',3:'A',4:'A'},
    [(1,6.25,2.5,2.15,1.2),(2,-6.25,2.5,2.15,1.2),(3,6.25,-2.5,2.15,1.2),(4,-6.25,-2.5,2.15,1.2),
     ('',0,4.5,1.85,1.85),('',0,-4.5,1.85,1.85)],(-7.65,-6.4,7.65,6.4),(0,-7.32),rect(-4.65,-5.9,4.65,5.9))
# ALPS EC11N1525404 drawing 7, page 264. Outside span 12.5 mm, openings 1.5 x 2.6.
# Slot pitch = 12.5 - 1.5 = 11.0 mm. Allow radiused slot ends and plating tolerance.
# Since Value 05. 1.90 x 4.20 slots and 1.40 mm lead holes, 0.10 mm over Value 04.
# 1.40 mm finished holes allow for rectangular leads, splay and drilling tolerance.
def enc_outline():
    # Leave 0.8 mm above and below the mounting lands clear of linework.
    def edge(x1,y1,x2,y2):
        return f'(fp_line (start {x1} {y1})(end {x2} {y2})(stroke(width 0.15)(type default))(layer "F.SilkS"))'
    return ''.join(edge(-4.5,y,4.5,y)+edge(-4.5,y,-4.5,tip)+edge(4.5,y,4.5,tip)
                   for y,tip in ((-5.3,-3.2),(5.6,3.2)))
part('EC11N','ENC',{'A':'A','B':'B','C':'C','D':'D','E':'E','L':'TAB','R':'TAB'},
     [('A',-2.5,7.5,2.0,1.4),('C',0,7.5,2.0,1.4),('B',2.5,7.5,2.0,1.4),('D',-2.5,-7,2.0,1.4),('E',2.5,-7,2.0,1.4),('L',-5.5,0,None,'lug'),('R',5.5,0,None,'lug')],
     (-7.98,-8.6,7.98,9),(0,-9.7),enc_outline()+label('A',-4.45,7.5))
for name,prefix,ps,spacing,land,court,mark in [
 ('Res_0603','R',{1:'1',2:'2'},.86,(1.02,1.0),1.67,False),
 ('Cap_0603','C',{1:'1',2:'2'},.86,(1.02,1.05),1.67,False),

 ]:
    h=.84
    bar=rect(-court+.08,-.65,-court+.18,.65) if mark else ''
    part(name,prefix,ps,[(n,spacing*i,0,land,0) for n,i in zip(ps,(-1,1))],(-court,-h,court,h),(0,-h-.7),bar)

# Khon page 10 top view. Upper-left L4 is red, lower-right L1 common anode.
part('TSL06151_RGB','SW',{1:'A',2:'A',3:'B',4:'B','L1':'COM_A','L2':'BLUE_K','L3':'GREEN_K','L4':'RED_K'},
    [(1,-3.1,-2.25,1.8,1.0),(2,3.1,-2.25,1.8,1.0),(3,-3.1,2.25,1.8,1.0),(4,3.1,2.25,1.8,1.0),
    ('L1',.9,3.1,1.4,.8),('L2',.9,-3.1,1.4,.8),('L3',-.9,3.1,1.4,.8),('L4',-.9,-3.1,1.4,.8)],(-4.45,-4.25,4.45,4.25),(0,-5.02),rect(-3.45,-1,3.45,1)+label('R',-2.45,-3.91)+label('A',2.45,3.91))
pn=['ADDR0','AGND','ADDR1','VCC','SDA','PGND','SCL','EN','IREF','VCAP','NC','OUT0','OUT1','OUT2','OUT3','OUT4','OUT5','DGND','OUT6','OUT7','OUT8','NC22','NC23','NC24']
# TI TSSOP pitch and row spacing. 0.43 mm width leaves a 0.22 mm nominal gap.
part('PW0024A','U',dict(enumerate(pn,1)),
    [(j,a,round(-3.575+.65*i,4),(1.5,.43),0)for i in range(12) for j,a in ((i+1,-2.9),(24-i,2.9))],
    (-3.95,-4.24,3.95,4.24),(0,-5.12),rect(-1.72,-4.02,1.72,4.02)+rect(-3.55,-4.3,-2.9,-4.18))
pn='INT A1 A2 P00 P01 P02 P03 P04 P05 P06 P07 GND P10 P11 P12 P13 P14 P15 P16 P17 A0 SCL SDA VCC'.split()
part('TCA9555PW','U',dict(enumerate(pn,1)),
    [(j,a,round(-3.575+.65*i,4),(1.5,.43),0)for i in range(12) for j,a in ((i+1,-2.9),(24-i,2.9))],
    (-3.95,-4.24,3.95,4.24),(0,-5.12),rect(-1.72,-4.02,1.72,4.02)+rect(-3.55,-4.3,-2.9,-4.18))
# DBV pin 1 at upper left, looking at the assembled board.
for name,pins,lands in [
    # TI DBV0006A example 4214840/G. 1.10 by 0.60, 2.60 between rows.
    ('TPS22917_DBV',['VIN','GND','ON','CT','QOD','VOUT'],[(1,-1.30,-.95),(2,-1.30,0),(3,-1.30,.95),(4,1.30,.95),(5,1.30,0),(6,1.30,-.95)])]:
    part(name,'U',dict(enumerate(pins,1)),[(i,x,y,(1.10,.60),0)for i,x,y in lands],(-2.05,-1.77,2.05,1.77),(0,-2.35),rect(-1.6,-1.66,-1.1,-1.55))
(root/'One.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "one")\n'+'\n'.join(symbols.values())+')')
nets={};components=[];nc=[];placements=[];parts={}
electrical={'C25819':'47k','C1588':'1nF','C15849':'1uF','C126591':'2.2uF','C25804':'10k','C23162':'4.7k','C22975':'2k'}
def place(ref,name,value,sku,at,node):
    components.append(dict(fields=dict(LCSC=sku,MPN=value),ref=ref,value=electrical.get(sku,value),footprint='One:'+name,libSource=dict(lib='One',part=name)))
    placements.append(dict(ref=ref,position=dict(x=at[0],y=at[1])))
    parts[ref]=dict(mpn=value,label=electrical.get(sku,value),sku=sku,xy=at,footprint=name)
    for pin,n in node.items():
        item=dict(ref=ref,pin=str(pin))
        if n:nets.setdefault(n,[]).append(item)
        else:nc.append(item)
G='GND';V='V3V3';K='KEY_3V'
# D0-3 stay on the OLED bus and power controls, D4/5 are 3V3 I2C.
place('U1','XIAO_NRF52840','102010448','C17209540',module,dict(enumerate(
    ['SDA','SCL','ARM_CTL','PANEL_ON','RGB_SDA','RGB_SCL','BANK2','BANK1','RIGHT_B','RIGHT_A','RIGHT_SW',V,G,'USB5'],1)))
for i,(x,y) in enumerate(keys):
    key=f'KEY{i+1:02d}'
    place('SW'+str(i+1),'B3F_4055','B3F-4055','C84931',(x,y),{1:key,2:key,3:G,4:G})
# P00 is the third bank, P01..P17 are the 15 independent switch closures.

order=[1,2,6,11,12,7,13,14,15,10,9,8,5,4,3]
tca={1:'KEY_IRQ',2:G,3:G,4:'BANK3',12:G,21:G,22:'RGB_SCL',23:'RGB_SDA',24:K}
for j,k in zip([*range(5,12),*range(13,21)],order): tca[j]=f'KEY{k:02d}'
place('U3','TCA9555PW','TCA9555PWR','C465732',(96.5,34),tca)
r=0
def resistor(n,m,x,y,value='2k'):
    global r
    r+=1
    mpn,sku={'47k':('0603WAF4702T5E','C25819'),'2k':('0603WAF2001T5E','C22975'),
             '4k7':('0603WAF4701T5E','C23162'),'10k':('0603WAF1002T5E','C25804')}[value]
    place('R'+str(r),'Res_0603',mpn,sku,(x,y),{1:n,2:m})
def cap(i,p,n,x,y,v='1uF'):
    mpn,sku={'1uF':('CL10A105KB8NNNC','C15849'),'1nF':('CL10B102KB8NNNC','C1588'),
             '2u2':('GCM21BR71E225KA73L','C126591')}[v]
    place('C'+str(i),'Cap0805' if v=='2u2' else 'Cap_0603',mpn,sku,(x,y),{1:p,2:n})
for i,(x,y) in enumerate(dials):
    a,b,sw=['RIGHT_'+v for v in ('A','B','SW')]
    place('ENC'+str(i+1),'EC11N','EC11N1525404','C470748',(x,y),{'A':a,'B':b,'C':G,'D':sw,'E':G,'L':G,'R':G})
    for j,n in enumerate([a,b,sw]):resistor(n,K,x-5+5*j,34)
# DS1 is a ready-made SSD1315 module, address 0x3C. Its data sheet gives 2.8 to 3.3 V on VCC and
# the bus lines, with no regulator on board. J1 is its pin header, see the footprint above.
L='OLED_3V'
place('DS1','OLED_4PIN','HS96L03W2C03','C5248080',display,{1:G,2:L,3:'SCL',4:'SDA'})
place('J1','HDR_1X4_DS1','PZ254V-11-04P','C492403',display,{})
# Local USB 5 V capacitor for the bank lights.
cap(5,'USB5',G,52.7,3.45)
cap(17,V,G,115.2,8.25)
cap(10,K,G,102.25,31.1)
resistor('KEY_IRQ',K,90.7,31.25,'10k')
# The bus pull-ups hang on the switched display supply, so they are off whenever DS1 is off.
r=5
resistor(L,'SDA',86.2,4.5,'10k')
resistor(L,'SCL',86.2,9.6,'10k')
# D2 requests the key supply only after USB enumeration. R9 defaults it off.
resistor('ARM_CTL','KEY_EN',90.35,6.75,'2k')
resistor(G,'KEY_EN',90.35,4.9,'10k')
# One 3.135 V supply runs DS1 straight from USB 5 V. D3 drives its enable pin, R14 defaults it off.
# TLV75801P soft-starts into the module and discharges it when disabled, so D3 low then high is a
# true power-on reset for DS1. 3.135 V also leaves room for DIY modules with their own 3.3 V regulator.
place('U4','SOT23_5','TLV75801PDBVR','C2877852',(50,38),{1:'USB5',2:G,3:'PANEL_ON',4:'FB1',5:L})
cap(11,G,'USB5',45.75,37.3)
cap(12,L,G,54.25,37,'2u2')
resistor(L,'FB1',54.25,40.1,'47k')
resistor('FB1',G,50,41.55,'10k')
cap(13,L,'FB1',54.25,34,'1nF')
r=13
resistor('PANEL_ON',G,90.35,34.55,'10k')
r=15
resistor('RGB_SDA',K,39,31,'4k7')
resistor('RGB_SCL',K,39,35,'4k7')
resistor(G,'IREF',16.7,34.95,'10k')

for i,(x,y) in enumerate(lamps,1):
    n='BANK'+str(i)
    place('SW'+str(15+i),'TSL06151_RGB','TSL06151-070D831DE-RGB','C50395957',(x,y),{1:n,2:n,3:G,4:G,'L1':'USB5','L2':n+'_B','L3':n+'_G','L4':n+'_R'})
    resistor(n,K,x,10,'10k')
u={1:G,2:G,3:G,4:V,5:'RGB_SDA',6:G,7:'RGB_SCL',8:K,9:'IREF',10:'VCAP',11:None,18:G,22:None,23:None,24:None}
for i,j in enumerate((12,13,14,15,16,17,19,20,21)):
    u[j]='BANK'+str(i//3+1)+'_'+'RGB'[i%3]
place('U2','PW0024A','LP5009PWR','C2866302',(23,33),u)
place('C3','Cap_0603','CL10A105KB8NNNC','C15849',(16.7,30.5),{1:G,2:V})
place('C4','Cap_0603','CL10A105KB8NNNC','C15849',(16.7,38.25),{1:G,2:'VCAP'})
# Drop the three 2k encoder loads and key logic when the host sleeps.
# LP5009 stays supplied by V3V3 with EN low. The XIAO releases D4..D10
# before D2 goes low. U12 discharges KEY_3V through QOD.
place('U12','TPS22917_DBV','TPS22917DBVR','C2681320',(109.10,31.00),
      {1:V,2:G,3:'KEY_EN',4:'KEY_RAMP',5:K,6:K})
cap(28,V,G,106.60,26.95)
cap(29,K,G,113.65,30.05,'2u2')
cap(30,V,'KEY_RAMP',108.95,34.7,'1nF')
# nRF52840 TWIM also enables internal pull-ups to V3V3. These two hold both display
# bus lines inside the DS1 supply window, even at rail corners.
r=27
resistor(G,'SDA',86.2,6.2,'47k')
resistor(G,'SCL',86.2,11.3,'47k')
cap(31,'USB5',G,115.2,3.60)
obj=dict(netlist=dict(components=components,nets=[dict(name=k,nodes=v) for k,v in nets.items()],noConnects=nc),
    board=dict(widthMm=W,heightMm=H,copperLayers=2,rules=dict(clearanceMm=.2,trackWidthMm=.22,viaDiameterMm=.7,viaDrillMm=.35),placements=placements,
    holes=[dict(x=x,y=y,diameterMm=3.3)for x,y in holes]+[dict(x=x,y=y,diameterMm=post_hole)for x,y in posts]),
    libraries=[dict(kind=k,nickname='One',uri='${KIPRJMOD}/One.'+ext)for k,ext in [('symbol','kicad_sym'),('footprint','pretty')]])
(root/'circuit.netlist.json').write_text(json.dumps(obj,indent=2)+'\n')
(root/'Build/parts.json').write_text(json.dumps(parts,indent=2)+'\n')
