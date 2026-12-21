"""Write Open Stream Pad Direct Fabdesk circuit_build input and local KiCad libraries."""
from pathlib import Path
import sys,json
from layout import *
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'firmware/CIRCUITPY'))

lib=root/'One.pretty'
lib.mkdir(exist_ok=True)
symbols={}
def rect(x1,y1,x2,y2,layer='F.SilkS',width=.15):
    return f'(fp_rect (start {x1} {y1})(end {x2} {y2})(stroke(width {width})(type default))(fill none)(layer "{layer}"))'
def label(t,x,y,back=False,s=.85):
    return f'(fp_text user "{t}"(at {x} {y})(layer "{"B" if back else "F"}.SilkS")(effects(font(size {s} {s})(thickness 0.14)){"(justify mirror)" if back else ""}))'
def part(name,prefix,pins,pads,box,refat,silk='',back=False):
    side='B' if back else 'F'
    courtyard=rect(*box,side+'.CrtYd',.05)
    text=f"""(footprint "{name}"(version 20240108)(generator "one")(layer "F.Cu")
(property "Reference" "REF**" (at {refat[0]} {refat[1]})(layer "{side}.SilkS")(effects(font(size 1 1)(thickness 0.16)){"(justify mirror)" if back else ""}))
(property "Value" "{name}" (at 0 0)(layer "{side}.Fab") hide (effects(font(size 1 1)(thickness 0.15))))
(attr {"smd" if not pads[0][4] else "through_hole"})
{courtyard}
{silk}"""
    if name.endswith('0805') or name in ('Limit6','Sense5','DBV6'):
        text=text.replace('(size 1 1)(thickness 0.16)','(size 0.8 0.8)(thickness 0.13)').replace('(at 0 -1.62)','(at 0 -1.34)').replace('(at 0 -2.7)','(at 0 -2.15)')
    text=text.replace('(size 1 1)(thickness 0.16)','(size .8 .8)(thickness .13)')
    for num,x,y,size,drill in pads:
        if drill=='lug':
            text+=f'\n(pad "{num}" thru_hole oval(at {x} {y})(size 2.7 4.8)(drill oval 1.8 4.1)(layers "*.Cu" "*.Mask"))'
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
        typ='power_out' if name=='SOD123' and num==1 else 'power_in' if name=='Shunt0805' else 'power_out' if pn in ('3V3','OUT','VOUT','VBUS') and prefix=='U' else 'power_in' if pn in ('VDD','VIN','VCC') and prefix=='U' else 'bidirectional' if pn.startswith(('GP','P0','P1')) or (name.startswith('XIAO') and pn.startswith('D')) else 'passive'
        if name=='X096_H30' and pn in ('VDD','VBAT'):
            typ='power_in'
        if name in ('TPS3808_DBV','AND_DBV','TPS22917_DBV'):
            if pn=='RESET_N':typ='open_collector'
            if pn=='Y':typ='output'
            if pn in ('MR_N','ON','SENSE','A','B','C'):typ='input'
        sym+=f'\n(pin {typ} line (at {side*(w+2.54)} {y} {0 if side==-1 else 180})(length 2.54)(name "{pn}"(effects(font(size 1 1))))(number "{num}"(effects(font(size 1 1)))))'
    symbols[name]=sym+'))'
# Derived from Seeed's XIAO nRF52840 SMD drawing, datum (8.89, -10.5).
# Omit optional test, battery and NFC pads. Do not stencil over those contacts.
pin_names=['D'+str(i) for i in range(11)]+['3V3','GND','VBUS']
pads=[(n,x,round(-7.62+2.54*i,3),(2.75,2.0),0) for i in range(7) for n,x in [(1+i,-8.055),(14-i,8.11)]]
part('XIAO_NRF52840','U',dict(enumerate(pin_names,1)),pads,(-9.8,-10.55,9.8,10.7),(0,11.8),
     rect(-8.89,-10.537,8.89,10.418,'F.Fab')+label('1',-10.52,-7.62)+label('USB',0,-9))
# Display datum is at the solder line, with the unbent glass to the north.
# The 0.4 x 2.0 mm fingers are joined after reflow. Do not print solder paste.
oled='GND C2P C2N C1P C1N VBAT NC VSS VDD BS0 BS1 BS2 CS_N RES_N DC WR_N RD_N D0 D1 D2 D3 D4 D5 D6 D7 IREF VCOMH VCC VLSS GND'.split()
part('X096_H30','DS',dict(enumerate(oled,1)),
     [(i+1,round((i-14.5)*.7,3),0,(.4,3.15),0) for i in range(30)],
     (-12.7,-29.85,12.7,1.92),(-11.8,0),rect(-12.37,-29.52,12.37,-12.92,'F.Fab')+
     rect(-10.87,-28.32,10.87,-17.145,'F.Fab')+label('1',-10.15,2.34)+label('30',10.15,2.34))
fp=lib/'X096_H30.kicad_mod'
fp.write_text(fp.read_text().replace('"F.Paste" ',''))
# AP2127 SOT-23-5 suggested lands on page 22. 3.60 mm outer, 1.60 mm gap.
part('SOT23_5','U',{1:'VIN',2:'GND',3:'EN',4:'ADJ',5:'OUT'},
     [(i,x,y,(1.00,.70),0) for i,x,y in [(1,-1.30,-.95),(2,-1.30,0),(3,-1.30,.95),(4,1.30,.95),(5,1.30,-.95)]],
     (-2.05,-1.77,2.05,1.77),(0,-2.35),rect(-1.6,-1.66,-1.1,-1.55))
part('Cap0805','C',{1:'1',2:'2'},[(1,-.96,0,(1.08,1.44),0),(2,.96,0,(1.08,1.44),0)],(-1.8,-.97,1.8,.97),(0,-1.64))
part('B3F_4055','SW',{1:'B',2:'B',3:'A',4:'A'},
    [(1,6.25,2.5,2.15,1.2),(2,-6.25,2.5,2.15,1.2),(3,6.25,-2.5,2.15,1.2),(4,-6.25,-2.5,2.15,1.2),
     ('',0,4.5,1.85,1.85),('',0,-4.5,1.85,1.85)],(-7.65,-6.4,7.65,6.4),(0,-7.32),rect(-4.65,-5.9,4.65,5.9))
# ALPS EC11N1525404 drawing 7, page 264. Outside span 12.5 mm, openings 1.5 x 2.6.
# Slot pitch = 12.5 - 1.5 = 11.0 mm. Allow radiused slot ends and plating tolerance.
# 1.30 mm finished holes allow for rectangular leads, splay and drilling tolerance.
def enc_outline():
    # Leave 0.8 mm above and below the mounting lands clear of linework.
    def edge(x1,y1,x2,y2):
        return f'(fp_line (start {x1} {y1})(end {x2} {y2})(stroke(width 0.15)(type default))(layer "F.SilkS"))'
    return ''.join(edge(-4.5,y,4.5,y)+edge(-4.5,y,-4.5,tip)+edge(4.5,y,4.5,tip)
                   for y,tip in ((-5.3,-3.2),(5.6,3.2)))
part('EC11N','ENC',{'A':'A','B':'B','C':'C','D':'D','E':'E','L':'TAB','R':'TAB'},
     [('A',-2.5,7.5,2.0,1.3),('C',0,7.5,2.0,1.3),('B',2.5,7.5,2.0,1.3),('D',-2.5,-7,2.0,1.3),('E',2.5,-7,2.0,1.3),('L',-5.5,0,None,'lug'),('R',5.5,0,None,'lug')],
     (-7.98,-8.6,7.98,9),(0,-9.7),enc_outline()+label('A',-4.45,7.5))
for name,prefix,ps,spacing,land,court,mark in [
 ('Res_0603','R',{1:'1',2:'2'},.86,(1.02,1.0),1.67,False),
 ('Cap_0603','C',{1:'1',2:'2'},.86,(1.02,1.05),1.67,False),

 ]:
    h=1.2 if prefix=='D' else .84
    bar=rect(-court+.08,-.65,-court+.18,.65) if mark else ''
    part(name,prefix,ps,[(n,spacing*i,0,land,0) for n,i in zip(ps,(-1,1))],(-court,-h,court,h),(0,-h-.7),bar)

# Khon page 10 top view. Upper-left L4 is red, lower-right L1 common anode.
part('TSL06151_RGB','SW',{1:'A',2:'A',3:'B',4:'B','L1':'COM_A','L2':'BLUE_K','L3':'GREEN_K','L4':'RED_K'},
    [(1,-3.1,-2.25,1.8,1.0),(2,3.1,-2.25,1.8,1.0),(3,-3.1,2.25,1.8,1.0),(4,3.1,2.25,1.8,1.0),
    ('L1',.9,3.1,1.4,.8),('L2',.9,-3.1,1.4,.8),('L3',-.9,3.1,1.4,.8),('L4',-.9,-3.1,1.4,.8)],(-4.45,-4.25,4.45,4.25),(0,-5.02),rect(-3.45,-1,3.45,1)+label('R',-2.45,-3.91,s=.82)+label('A',2.45,3.91,s=.82))
pn=['ADDR0','AGND','ADDR1','VCC','SDA','PGND','SCL','EN','IREF','VCAP','NC','OUT0','OUT1','OUT2','OUT3','OUT4','OUT5','DGND','OUT6','OUT7','OUT8','OUT9','OUT10','OUT11']
# TI TSSOP pitch and row spacing. 0.43 mm width leaves a 0.22 mm nominal gap.
part('PW0024A','U',dict(enumerate(pn,1)),
    [(j,a,round(-3.575+.65*i,4),(1.5,.43),0)for i in range(12) for j,a in ((i+1,-2.9),(24-i,2.9))],
    (-3.95,-4.24,3.95,4.24),(0,-5.12),rect(-1.72,-4.02,1.72,4.02)+rect(-3.55,-4.3,-2.9,-4.18))
pn='INT A1 A2 P00 P01 P02 P03 P04 P05 P06 P07 GND P10 P11 P12 P13 P14 P15 P16 P17 A0 SCL SDA VCC'.split()
part('TCA9555PW','U',dict(enumerate(pn,1)),
    [(j,a,round(-3.575+.65*i,4),(1.5,.43),0)for i in range(12) for j,a in ((i+1,-2.9),(24-i,2.9))],
    (-3.95,-4.24,3.95,4.24),(0,-5.12),rect(-1.72,-4.02,1.72,4.02)+rect(-3.55,-4.3,-2.9,-4.18))
# Direct 03. DBV pin 1 at upper left, looking at the assembled board.
for name,pins,lands in [
    # TI DBV0006A example 4214840/G. 1.10 by 0.60, 2.60 between rows.
    ('TPS22917_DBV',['VIN','GND','ON','CT','QOD','VOUT'],[(1,-1.30,-.95),(2,-1.30,0),(3,-1.30,.95),(4,1.30,.95),(5,1.30,0),(6,1.30,-.95)]),
    ('TPS3808_DBV',['RESET_N','GND','MR_N','CT','SENSE','VDD'],[(1,-1.30,-.95),(2,-1.30,0),(3,-1.30,.95),(4,1.30,.95),(5,1.30,0),(6,1.30,-.95)]),
    ('AND_DBV',['B','GND','A','Y','VCC','C'],[(1,-1.30,-.95),(2,-1.30,0),(3,-1.30,.95),(4,1.30,.95),(5,1.30,0),(6,1.30,-.95)])]:
    part(name,'U',dict(enumerate(pins,1)),[(i,x,y,(1.10,.60),0)for i,x,y in lands],(-2.05,-1.77,2.05,1.77),(0,-2.35),rect(-1.6,-1.66,-1.1,-1.55))
part('SOD123','D',{1:'K',2:'A'},[(1,-1.65,0,(1.2,1.3),0),(2,1.65,0,(1.2,1.3),0)],
     (-2.55,-1.15,2.55,1.15),(0,-1.72),rect(-.82,-.77,-.65,.77))
part('Res_1206','R',{1:'1',2:'2'},[(1,-1.55,0,(1.4,1.8),0),(2,1.55,0,(1.4,1.8),0)],
     (-2.55,-1.17,2.55,1.17),(0,-1.82))
# FOSAN FVH land pattern for 6.3 mm diameter, 1.9 mm gap, 3.5 x 1.6 lands. Positive electrode left, negative stripe right.
part('Al_6x5','C',{1:'POS',2:'NEG'},[(1,-2.7,0,(3.5,1.6),0),(2,2.7,0,(3.5,1.6),0)],
     (-4.83,-3.65,4.83,3.65),(0,-4.14),label('+',-3.88,-2.24,s=1.1)+rect(-3.3,-3.3,3.3,3.3,'F.Fab'))
(root/'One.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "one")\n'+'\n'.join(symbols.values())+')')
nets={};components=[];nc=[];placements=[];parts={}
electrical={'C22956':'21k','C1589':'10nF','C7469982':'220uF 10V','C269518':'95.3k','C17914':'130R','C22790':'12k','C1588':'1nF','C15849':'1uF','C14663':'100nF','C33546011':'4.7uF','C126591':'2.2uF','C310283':'620k','C25804':'10k','C23162':'4.7k','C22989':'28k','C2933211':'37.4k','C22975':'2k'}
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
    mpn,sku={'21k':('0603WAF2102T5E','C22956'),'12k':('0603WAF1202T5E','C22790'),'2k':('0603WAF2001T5E','C22975'),'28k':('0603WAF2802T5E','C22989'),
             '37k4':('FRC0603F3742TS','C2933211'),'620k':('RS-03K6203FT','C310283'),
             '4k7':('0603WAF4701T5E','C23162'),'10k':('0603WAF1002T5E','C25804')}[value]
    place('R'+str(r),'Res_0603',mpn,sku,(x,y),{1:n,2:m})
def cap(i,p,n,x,y,v='1uF'):
    mpn,sku={'1uF':('CL10A105KB8NNNC','C15849'),'1nF':('CL10B102KB8NNNC','C1588'),'10nF':('CL10B103KB8NNNC','C1589'),
             '100nF':('CC0603KRX7R9BB104','C14663'),'2u2':('GCM21BR71E225KA73L','C126591'),
             '4u7':('HGC0805R7475K350NSLJ','C33546011')}[v]
    place('C'+str(i),'Cap0805' if v in ('2u2','4u7') else 'Cap_0603',mpn,sku,(x,y),{1:p,2:n})
for i,(x,y) in enumerate(dials):
    a,b,sw=['RIGHT_'+v for v in ('A','B','SW')]
    place('ENC'+str(i+1),'EC11N','EC11N1525404','C470748',(x,y),{'A':a,'B':b,'C':G,'D':sw,'E':G,'L':G,'R':G})
    for j,n in enumerate([a,b,sw]):resistor(n,K,x-5+5*j,34)
# Wisevision Rev A 3.3.5.2, address 0x3c. Pin 7 is reserved.
L='OLED_LOGIC'
ds=[G,'FLY2_HI','FLY2_LO','FLY1_HI','FLY1_LO','VBAT',None,G,L,G,L,G,G,'OLED_RST',G,G,G,'SCL','SDA','SDA',G,G,G,G,G,'ISCREEN','VCOMH','PUMP',G,G]
place('DS1','X096_H30','X096-2864KSWPG01-H30','C18723026',display,dict(enumerate(ds,1)))
cap(1,'FLY1_HI','FLY1_LO',61.8,39.8)
cap(2,'FLY2_HI','FLY2_LO',58.3,40.9)
cap(5,'USB5',G,52.7,3.45)
cap(17,V,G,115.2,8.25,'100nF')
cap(6,L,G,69.2,39.65)
cap(7,'VBAT',G,65.45,39.65)
cap(8,'PUMP',G,80.70,40.95,'2u2')
cap(9,G,'VCOMH',76.65,40.95,'4u7')
cap(10,K,G,102.25,31.1,'100nF')
resistor('KEY_IRQ',K,90.7,31.25,'10k')
resistor(G,'ISCREEN',73.00,40.95,'620k')
resistor('SDA','IO_PULL',85.55,15.1,'4k7')
resistor('SCL','IO_PULL',85.55,18.4,'4k7')
# D2 requests both input switches only after USB enumeration. R9 defaults it off.
resistor('ARM_CTL','DISPLAY_EN',90.35,6.75,'2k')
resistor('DISPLAY_EN',G,48.85,7.1,'10k')
# Two dedicated USB-powered supplies: 3.007 V logic, 3.792 V switched converter source.
for i,(y,out,hi) in enumerate([(38,L,'21k'),(28.4,'VRAW','37k4')]):
    fb='FB'+str(i+1)
    vin='VKEEP' if i==0 else 'DISPLAY5'
    # Both five-pin DBV top views use IN, GND, EN, FB, OUT. EN follows the input.
    device,code=('TLV75801PDBVR','C2877852') if i==0 else ('AP2127K-ADJTRG1','C96343')
    place('U'+str(4+i),'SOT23_5',device,code,(50,y),{1:vin,2:G,3:vin,4:fb,5:out})
    cap(11+3*i,G,vin,45.75,y-.7)
    cap(12+3*i,out,G,54.25,y-1,'2u2')
    resistor(out,fb,54.25,y+2.1,hi)
    resistor(fb,G,50,y+3.55,'4k7' if i==0 else '10k')
    cap(13+3*i,out,fb,54.25,y-4,'1nF')
# TPS22917 reverse blocking load switches. CT capacitors go to VIN.
# Leave QOD open, including on the display rail which must float when off.
place('U9','TPS22917_DBV','TPS22917DBVR','C2681320',(53.45,18.25),
      {1:'VRAW',2:G,3:'PUMP_EN',4:'BIAS_RAMP',5:None,6:'VBAT'})
place('U10','TPS22917_DBV','TPS22917DBVR','C2681320',(53.0,7.50),
      {1:'USB5',2:G,3:'DISPLAY_EN',4:'INPUT_RAMP',5:None,6:'DISPLAY5'})
cap(23,'VRAW','BIAS_RAMP',54.60,21.70,'1nF')
cap(24,'USB5','INPUT_RAMP',53.10,11.10,'10nF')
# Supply both I2C pull-ups from the logic regulator through a switch.
# They track VDD when enabled and cannot feed the XIAO from VKEEP at USB loss.
# CT and QOD are deliberately open. C34 discharges through both pairs of bus resistors.
place('U11','TPS22917_DBV','TPS22917DBVR','C2681320',(90.2,16.40),
      {1:L,2:G,3:'PUMP_EN',4:None,5:None,6:'IO_PULL'})
cap(27,L,G,90.2,19.97)
cap(25,G,'VRAW',49.45,13.75)
resistor('PANEL_ON',G,90.35,34.55,'10k')
resistor('PUMP_EN',G,50.75,22.45,'4k7')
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
place('U2','PW0024A','LP5012PWR','C1518705',(23,33),u)
place('C3','Cap_0603','CL10A105KB8NNNC','C15849',(16.7,30.5),{1:G,2:V})
place('C4','Cap_0603','CL10A105KB8NNNC','C15849',(16.7,38.25),{1:G,2:'VCAP'})
# D1 blocks discharge toward USB. R25 limits charge current. Store energy BEFORE U4.
place('D1','SOD123','BAT54W','C7502705',(40.65,26.85),{1:'VKEEP',2:'CHARGE'})
place('R25','Res_1206','1206W4F1300T5E','C17914',(40.65,39.45),{1:'CHARGE',2:'DISPLAY5'})
for i,x,y in [(18,32.23,34.15),(19,7.5,34.15),(26,36,6.25)]:
    place('C'+str(i),'Al_6x5','FVH010ADA221M0654','C7469982',(x,y),{1:'VKEEP',2:G})
# U6 monitors the raw USB pin. CT open gives 12–28 ms. MR tied to VDD.
place('U6','TPS3808_DBV','TPS3808G01DBVR','C19653',(85.55,8),
      {1:'BIAS_OK',2:G,3:L,4:None,5:'VSENSE',6:L})
resistor('BIAS_OK',L,85.55,3.6,'12k')
place('R23','Res_0603','RMC060395.3K1%N','C269518',(90.35,9.55),{1:'USB5',2:'VSENSE'})
r=23
resistor('VSENSE',G,85.55,11.8,'10k')
cap(20,L,G,89.7,3.8,'100nF')
# USB loss disables the bias switch and the display pull-ups even if the CPU is stuck.
# TI SN74LVC1G97 Table 7-1. Y = C ? A : B. Ground B so Y = C AND A.
# Schmitt inputs accept the supervisor open-drain rise without an edge-rate limit.
place('U7','AND_DBV','SN74LVC1G97DBVR','C128411',(85.55,23.5),
      {1:G,2:G,3:'PANEL_ON',4:'PUMP_EN',5:L,6:'BIAS_OK'})
cap(21,L,G,90.35,22.80,'100nF')
# DS1 requires bias *before* reset release. Independent delay after PUMP_EN
# and actual switched voltage are present. High-impedance SENSE keeps VBAT
# floating after the switch opens. MR follows PUMP_EN to assert immediately.
# Per TI TPS3808 section 7.3.2 use 40–200k from CT to VDD for 180–420 ms.
place('U8','TPS3808_DBV','TPS3808G01DBVR','C19653',(85.55,29),
      {1:'OLED_RST',2:G,3:'PUMP_EN',4:'RST_DELAY',5:'VBAT',6:L})
cap(22,L,G,89.7,25.65,'100nF')
r=25
resistor('OLED_RST',L,85.55,32.55,'12k')
place('R27','Res_0603','RMC060395.3K1%N','C269518',(90.35,28.6),{1:'RST_DELAY',2:L})
# Drop the three 2k encoder loads and key logic when the host sleeps.
# LP5012 stays supplied by V3V3 with EN low. The XIAO releases D4..D10
# before D2 goes low. U12 may discharge KEY_3V through QOD. U9 must not.
place('U12','TPS22917_DBV','TPS22917DBVR','C2681320',(109.10,31.00),
      {1:V,2:G,3:'DISPLAY_EN',4:'KEY_RAMP',5:K,6:K})
cap(28,V,G,106.60,26.95)
cap(29,K,G,113.65,30.05,'2u2')
cap(30,V,'KEY_RAMP',108.95,34.7,'1nF')
# nRF52840 TWIM also enables internal pull-ups to V3V3. Bias both
# display bus lines inside the panel VDD window, even at rail corners.
r=27
resistor('SDA',G,89.15,39.10,'28k')
resistor('SCL',G,93.65,41.25,'28k')
# Local high-frequency decoupling at the USB expansion pad and load switches.
# C32 adds only 1% to C7. VBAT stays high impedance during shutdown.
cap(31,'USB5',G,115.2,3.60,'100nF')
cap(32,G,'VBAT',53.25,14.35,'10nF')
cap(33,'DISPLAY5',G,56.35,3.45,'100nF')
cap(34,G,'IO_PULL',90.2,12.40,'10nF')
# Static AP2127 minimum load. R30 is on the source side of U9.
# Keep the switched VBAT and pump output free of discharge resistors.
resistor(G,'VRAW',49.45,10.55,'2k')
obj=dict(netlist=dict(components=components,nets=[dict(name=k,nodes=v) for k,v in nets.items()],noConnects=nc),
    board=dict(widthMm=W,heightMm=H,copperLayers=4,rules=dict(clearanceMm=.2,trackWidthMm=.22,viaDiameterMm=.7,viaDrillMm=.35),placements=placements,
    holes=[dict(x=x,y=y,diameterMm=3.3)for x,y in holes]+[dict(x=x,y=y,diameterMm=2.45)for x,y in posts]),
    libraries=[dict(kind=k,nickname='One',uri='${KIPRJMOD}/One.'+ext)for k,ext in [('symbol','kicad_sym'),('footprint','pretty')]])
(root/'circuit.netlist.json').write_text(json.dumps(obj,indent=2)+'\n')
(root/'Build/parts.json').write_text(json.dumps(parts,indent=2)+'\n')
