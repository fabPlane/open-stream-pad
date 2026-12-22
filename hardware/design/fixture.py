"""Independent board_check target definitions for Fabdesk main."""
from pathlib import Path
import json
out=Path(__file__).resolve().parent
mating=[];pins=[]
def drawing(ref,pads):
    mating.append(dict(ref=ref,side='F.Cu',toleranceMm=.01,pads=[dict(pad=str(i),x=x,y=y)for i,x,y in pads]))
def pad(ref,n,x,y):
    pins.append(dict(pad=ref,net=n,position=dict(x=x,y=y,side='F.Cu',toleranceMm=.015)))
for i,x in [(1,124)]:
    name='RIGHT'
    terminals=[('A',-2.5,7.5,name+'_A'),('C',0,7.5,'GND'),('B',2.5,7.5,name+'_B'),('D',-2.5,-7,name+'_SW'),('E',2.5,-7,'GND'),('L',-5.5,0,'GND'),('R',5.5,0,'GND')]
    drawing('ENC'+str(i),[(a,x+b,20+c)for a,b,c,n in terminals])
    for j,dx,dy,net in terminals:pad(f'ENC{i}.{j}',net,x+dx,20+dy)
for i,x in enumerate((12,28,44),1):
    ref='SW'+str(i+15)
    b='BANK'+str(i)
    data=[(1,-3.1,-2.25,b),(2,3.1,-2.25,b),(3,-3.1,2.25,'GND'),(4,3.1,2.25,'GND'),('L1',.9,3.1,'USB5'),('L2',.9,-3.1,b+'_B'),('L3',-.9,3.1,b+'_G'),('L4',-.9,-3.1,b+'_R')]
    drawing(ref,[(n,x+dx,19+dy)for n,dx,dy,k in data])
    for n,dx,dy,k in data:pad(ref+'.'+str(n),k,x+dx,19+dy)

drawing('U2',[(n,20.1 if n<=12 else 25.9,29.425+.65*(n-1 if n<=12 else 24-n))for n in range(1,25)])
for j,n in enumerate(['GND','GND','GND','V3V3','RGB_SDA','GND','RGB_SCL','KEY_3V','IREF','VCAP',None,'BANK1_R','BANK1_G','BANK1_B','BANK2_R','BANK2_G','BANK2_B','GND','BANK3_R','BANK3_G','BANK3_B'],1):
    if n:pad('U2.'+str(j),n,20.1 if j<=12 else 25.9,29.425+(.65*(j-1 if j<=12 else 24-j)))
def test(ref,terms):
    drawing(ref,[(i,x,y) for i,x,y,n in terms])
    for i,x,y,n in terms:
        if n!='NC':pad(ref+'.'+str(i),n,x,y)
test('U1',[(i,94.445 if i<=7 else 110.61,3.18+2.54*min(i-1,14-i),n)for i,n in enumerate(
  'SDA SCL ARM_CTL PANEL_ON RGB_SDA RGB_SCL BANK2 BANK1 RIGHT_B RIGHT_A RIGHT_SW V3V3 GND USB5'.split(),1)])
test('DS1',[(i,66.19+2.54*(i-1),2.5,n) for i,n in enumerate(('GND','OLED_3V','SCL','SDA'),1)])
test('U3',[(i,93.6 if i<=12 else 99.4,30.425+.65*min(i-1,24-i),n) for i,n in enumerate(
 'KEY_IRQ GND GND BANK3 KEY01 KEY02 KEY06 KEY11 KEY12 KEY07 KEY13 GND KEY14 KEY15 KEY10 KEY09 KEY08 KEY05 KEY04 KEY03 GND RGB_SCL RGB_SDA KEY_3V'.split(),1)])
test('U4',[(1,48.70,37.05,'USB5'),(2,48.70,38,'GND'),(3,48.70,38.95,'PANEL_ON'),(4,51.30,38.95,'FB1'),(5,51.30,37.05,'OLED_3V')])
for i in range(15):
    x,y=24+(i%5)*23,51+(i//5)*21
    test('SW'+str(i+1),[(n,x+dx,y+dy,'KEY%02d'%(i+1)if n<3 else 'GND') for n,dx,dy in [(1,6.25,2.5),(2,-6.25,2.5),(3,6.25,-2.5),(4,-6.25,-2.5)]])
test('U12',[(1,107.80,30.05,'V3V3'),(2,107.80,31,'GND'),(3,107.80,31.95,'KEY_EN'),
            (4,110.40,31.95,'KEY_RAMP'),(5,110.40,31,'KEY_3V'),(6,110.40,30.05,'KEY_3V')])
for ref,x,y,n1,n2 in [
    ('C31',115.20,3.60,'USB5','GND'),('C5',52.7,3.45,'USB5','GND'),
    ('C28',106.6,26.95,'V3V3','GND'),('C29',113.65,30.05,'KEY_3V','GND'),
    ('C30',108.95,34.70,'V3V3','KEY_RAMP'),
    ('R1',119,34,'RIGHT_A','KEY_3V'),('R2',124,34,'RIGHT_B','KEY_3V'),('R3',129,34,'RIGHT_SW','KEY_3V'),
    ('R4',90.70,31.25,'KEY_IRQ','KEY_3V'),
    ('R6',86.2,4.5,'OLED_3V','SDA'),('R7',86.2,9.6,'OLED_3V','SCL'),
    ('R28',86.2,6.2,'GND','SDA'),('R29',86.2,11.3,'GND','SCL'),
    ('R8',90.35,6.75,'ARM_CTL','KEY_EN'),('R9',90.35,4.9,'GND','KEY_EN'),
    ('R10',54.25,40.10,'OLED_3V','FB1'),('R11',50,41.55,'FB1','GND'),('R14',90.35,34.55,'PANEL_ON','GND'),
    ('C11',45.75,37.3,'GND','USB5'),('C12',54.25,37,'OLED_3V','GND'),('C13',54.25,34,'OLED_3V','FB1'),
    ('R16',39,31,'RGB_SDA','KEY_3V'),('R17',39,35,'RGB_SCL','KEY_3V'),('R18',16.7,34.95,'GND','IREF'),
    ('R19',12,10,'BANK1','KEY_3V'),('R20',28,10,'BANK2','KEY_3V'),('R21',44,10,'BANK3','KEY_3V'),
    ('C3',16.7,30.5,'GND','V3V3'),('C4',16.7,38.25,'GND','VCAP'),
    ('C10',102.25,31.10,'KEY_3V','GND'),('C17',115.20,8.25,'V3V3','GND')]:
    dx=.96 if ref in ('C12','C29') else .86
    test(ref,[(1,x-dx,y,n1),(2,x+dx,y,n2)])
assert len({row['pad'] for row in pins})==len(pins)==226
assert len({row['ref']for row in mating})==len(mating)==56  # J1 has no pads of its own
assert sum(len(entry['pads'])for entry in mating)==230
base=dict(erc=True,drc=True,drcSeverity='project',parity=True,drillProfile='jlcpcb-2layer-1oz',railAmps={'KEY_3V':.04,'V3V3':.12,'USB5':.15,'OLED_3V':.05},camDir='checks/cam-review')
print(len(pins),len(mating))
for i in range(9):
    check={**base,'pinChecks':pins[i*28:i*28+28],'mating':mating[i*8:i*8+8]}
    if i:check=dict(drc=False,pinChecks=check['pinChecks'],mating=check['mating'])
    check={k:v for k,v in check.items() if v or k not in ('mating','pinChecks')}
    (out/('fixture'+str(i+1)+'.json')).write_text(json.dumps(check,indent=2))
