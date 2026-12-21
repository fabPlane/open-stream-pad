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
    terminals=[('A',-2.5,7.5,name+'_A'),('C',0,7.5,'GND'),('B',2.5,7.5,name+'_B'),('D',-2.5,-7,name+'_SW'),('E',2.5,-7,'GND'),('L',-6.25,0,'GND'),('R',6.25,0,'GND')]
    drawing('ENC'+str(i),[(a,x+b,20+c)for a,b,c,n in terminals])
    for j,dx,dy,net in terminals:pad(f'ENC{i}.{j}',net,x+dx,20+dy)
for i,x in enumerate((12,28,44),1):
    ref='SW'+str(i+15)
    b='BANK'+str(i)
    data=[(1,-3.1,-2.25,b),(2,3.1,-2.25,b),(3,-3.1,2.25,'GND'),(4,3.1,2.25,'GND'),('L1',.9,3.1,'USB5'),('L2',.9,-3.1,b+'_B'),('L3',-.9,3.1,b+'_G'),('L4',-.9,-3.1,b+'_R')]
    drawing(ref,[(n,x+dx,19+dy)for n,dx,dy,k in data])
    for n,dx,dy,k in data:pad(ref+'.'+str(n),k,x+dx,19+dy)

for j,n in enumerate(['GND','GND','GND','V3V3','RGB_SDA','GND','RGB_SCL','V3V3','IREF','VCAP',None,'BANK1_R','BANK1_G','BANK1_B','BANK2_R','BANK2_G','BANK2_B','GND','BANK3_R','BANK3_G','BANK3_B'],1):
    if n:pad('U2.'+str(j),n,20.1 if j<=12 else 25.9,29.425+(.65*(j-1 if j<=12 else 24-j)))
def test(ref,terms):
    drawing(ref,[(i,x,y) for i,x,y,n in terms])
    for i,x,y,n in terms:
        if n!='NC':pad(ref+'.'+str(i),n,x,y)
test('U1',[(i,94.445 if i<=7 else 110.61,3.18+2.54*min(i-1,14-i),n)for i,n in enumerate(
  'SDA SCL RST_CTL PANEL_ON RGB_SDA RGB_SCL BANK2 BANK1 RIGHT_B RIGHT_A RIGHT_SW V3V3 GND USB5'.split(),1)])
test('DS1',[(i,59.85+.7*(i-1),35.52,n) for i,n in enumerate(
  'GND FLY2_HI FLY2_LO FLY1_HI FLY1_LO VBAT NC GND OLED_LOGIC GND OLED_LOGIC GND GND OLED_RST GND GND GND SCL SDA SDA GND GND GND GND GND ISCREEN VCOMH PUMP GND GND'.split(),1)])
test('U3',[(i,93.6 if i<=12 else 99.4,30.425+.65*min(i-1,24-i),n) for i,n in enumerate(
 'KEY_IRQ GND GND BANK3 KEY01 KEY02 KEY06 KEY11 KEY12 KEY07 KEY13 GND KEY14 KEY15 KEY10 KEY09 KEY08 KEY05 KEY04 KEY03 GND RGB_SCL RGB_SDA V3V3'.split(),1)])
for r,y,fb,rail in [('U4',38,'FB1','OLED_LOGIC'),('U5',28.4,'FB2','VRAW')]:
    v='VKEEP' if r=='U4' else 'USB5'
    test(r,[(1,48.86,y-.95,v),(2,48.86,y,'GND'),(3,48.86,y+.95,v),(4,51.14,y+.95,fb),(5,51.14,y-.95,rail)])
test('Q1',[(1,52.38,18.85,'GATE'),(2,52.38,20.75,'VRAW'),(3,54.62,19.8,'VBAT')])
test('Q2',[(1,51.78,11.85,'PUMP_EN'),(2,51.78,13.75,'GND'),(3,54.02,12.8,'GATE')])
for i in range(15):
    x,y=24+(i%5)*23,51+(i//5)*21
    test('SW'+str(i+1),[(n,x+dx,y+dy,'KEY%02d'%(i+1)if n<3 else 'GND') for n,dx,dy in [(1,6.25,2.5),(2,-6.25,2.5),(3,6.25,-2.5),(4,-6.25,-2.5)]])
test('U6',[(1,84.41,7.05,'OLED_RST'),(2,84.41,8,'GND'),(3,84.41,8.95,'MANUAL_N'),
           (4,86.69,8.95,'NC'),(5,86.69,8,'VSENSE'),(6,86.69,7.05,'OLED_LOGIC')])
test('U7',[(1,84.41,22.55,'OLED_RST'),(2,84.41,23.5,'PANEL_ON'),(3,84.41,24.45,'GND'),
           (4,86.69,24.45,'PUMP_EN'),(5,86.69,22.55,'OLED_LOGIC')])
test('D1',[(1,39,26.85,'VKEEP'),(2,42.3,26.85,'CHARGE')])
test('C18',[(1,29.48,34.15,'VKEEP'),(2,34.98,34.15,'GND')])
test('C19',[(1,4.75,34.15,'VKEEP'),(2,10.25,34.15,'GND')])
for ref,x,y,n1,n2 in [
    ('R6',85.55,15.1,'SDA','PUMP_EN'),('R7',85.55,18.4,'SCL','PUMP_EN'),
    ('R8',90.35,7,'RST_CTL','MANUAL_N'),('R9',90.35,10.25,'MANUAL_N','GND'),
    ('R14',90.35,18.4,'PANEL_ON','GND'),('R22',85.55,3.6,'OLED_RST','OLED_LOGIC'),
    ('R23',90.35,13.5,'USB5','VSENSE'),('R24',85.55,11.8,'VSENSE','GND'),
    ('R25',40.65,39.45,'CHARGE','USB5'),('C11',45.75,37.3,'GND','VKEEP'),
    ('C20',89.7,3.8,'OLED_LOGIC','GND'),('C21',90.35,22.55,'OLED_LOGIC','GND')]:
    dx=1.55 if ref=='R25' else .86
    pad(ref+'.1',n1,x-dx,y)
    pad(ref+'.2',n2,x+dx,y)
base=dict(erc=True,drc=True,drcSeverity='project',parity=True,drillProfile='jlcpcb-2layer-1oz',railAmps={'V3V3':.12,'USB5':.10,'OLED_LOGIC':.03,'VRAW':.05,'VBAT':.05,'VKEEP':.045,'CHARGE':.045},camDir='checks/cam-review')
print(len(pins),len(mating))
for i in range((len(pins)+31)//32):
    check={**base,'pinChecks':pins[i*32:i*32+32],'mating':mating[i*4:i*4+4]}
    if i:check=dict(drc=False,pinChecks=check['pinChecks'],mating=check['mating'])
    (out/('fixture'+str(i+1)+'.json')).write_text(json.dumps(check,indent=2))
