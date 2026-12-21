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
test('DS1',[(i,59.85+.7*(i-1),35.52,n) for i,n in enumerate(
  'GND FLY2_HI FLY2_LO FLY1_HI FLY1_LO VBAT NC GND OLED_LOGIC GND OLED_LOGIC GND GND OLED_RST GND GND GND SCL SDA SDA GND GND GND GND GND ISCREEN VCOMH PUMP GND GND'.split(),1)])
test('U3',[(i,93.6 if i<=12 else 99.4,30.425+.65*min(i-1,24-i),n) for i,n in enumerate(
 'KEY_IRQ GND GND BANK3 KEY01 KEY02 KEY06 KEY11 KEY12 KEY07 KEY13 GND KEY14 KEY15 KEY10 KEY09 KEY08 KEY05 KEY04 KEY03 GND RGB_SCL RGB_SDA KEY_3V'.split(),1)])
for r,y,fb,rail in [('U4',38,'FB1','OLED_LOGIC'),('U5',28.4,'FB2','VRAW')]:
    v='VKEEP' if r=='U4' else 'DISPLAY5'
    test(r,[(1,48.70,y-.95,v),(2,48.70,y,'GND'),(3,48.70,y+.95,v),(4,51.30,y+.95,fb),(5,51.30,y-.95,rail)])
test('U9',[(1,52.15,17.30,'VRAW'),(2,52.15,18.25,'GND'),(3,52.15,19.20,'PUMP_EN'),
           (4,54.75,19.20,'BIAS_RAMP'),(5,54.75,18.25,'NC'),(6,54.75,17.30,'VBAT')])
test('U10',[(1,51.70,6.55,'USB5'),(2,51.70,7.50,'GND'),(3,51.70,8.45,'DISPLAY_EN'),
            (4,54.30,8.45,'INPUT_RAMP'),(5,54.30,7.50,'NC'),(6,54.30,6.55,'DISPLAY5')])
for i in range(15):
    x,y=24+(i%5)*23,51+(i//5)*21
    test('SW'+str(i+1),[(n,x+dx,y+dy,'KEY%02d'%(i+1)if n<3 else 'GND') for n,dx,dy in [(1,6.25,2.5),(2,-6.25,2.5),(3,6.25,-2.5),(4,-6.25,-2.5)]])
test('U6',[(1,84.25,7.05,'BIAS_OK'),(2,84.25,8,'GND'),(3,84.25,8.95,'OLED_LOGIC'),
           (4,86.85,8.95,'NC'),(5,86.85,8,'VSENSE'),(6,86.85,7.05,'OLED_LOGIC')])
test('U7',[(1,84.25,22.55,'GND'),(2,84.25,23.5,'GND'),(3,84.25,24.45,'PANEL_ON'),
           (4,86.85,24.45,'PUMP_EN'),(5,86.85,23.5,'OLED_LOGIC'),(6,86.85,22.55,'BIAS_OK')])
test('U11',[(1,88.90,15.45,'OLED_LOGIC'),(2,88.90,16.40,'GND'),(3,88.90,17.35,'PUMP_EN'),
            (4,91.50,17.35,'NC'),(5,91.50,16.40,'NC'),(6,91.50,15.45,'IO_PULL')])
test('U8',[(1,84.25,28.05,'OLED_RST'),(2,84.25,29,'GND'),(3,84.25,29.95,'PUMP_EN'),
           (4,86.85,29.95,'RST_DELAY'),(5,86.85,29,'VBAT'),(6,86.85,28.05,'OLED_LOGIC')])
test('D1',[(1,39,26.85,'VKEEP'),(2,42.3,26.85,'CHARGE')])
test('C18',[(1,29.53,34.15,'VKEEP'),(2,34.93,34.15,'GND')])
test('C19',[(1,4.8,34.15,'VKEEP'),(2,10.2,34.15,'GND')])
test('C26',[(1,33.3,6.25,'VKEEP'),(2,38.7,6.25,'GND')])
test('U12',[(1,107.80,30.05,'V3V3'),(2,107.80,31,'GND'),(3,107.80,31.95,'DISPLAY_EN'),
            (4,110.40,31.95,'KEY_RAMP'),(5,110.40,31,'KEY_3V'),(6,110.40,30.05,'KEY_3V')])
for ref,x,y,n1,n2 in [
    ('C31',115.20,3.60,'USB5','GND'),('C32',53.25,14.35,'GND','VBAT'),
    ('C33',56.35,3.45,'DISPLAY5','GND'),('C34',90.2,12.40,'GND','IO_PULL'),
    ('C28',106.6,26.95,'V3V3','GND'),('C29',113.65,30.05,'KEY_3V','GND'),
    ('C30',108.95,34.70,'V3V3','KEY_RAMP'),('R28',89.15,39.10,'SDA','GND'),
    ('R29',93.65,41.25,'SCL','GND'),
    ('R30',49.45,10.55,'GND','VRAW'),
    ('R1',119,34,'RIGHT_A','KEY_3V'),('R2',124,34,'RIGHT_B','KEY_3V'),('R3',129,34,'RIGHT_SW','KEY_3V'),
    ('R4',90.70,31.25,'KEY_IRQ','KEY_3V'),('R5',73.00,40.95,'GND','ISCREEN'),
    ('R10',54.25,40.10,'OLED_LOGIC','FB1'),('R11',50,41.55,'FB1','GND'),
    ('R12',54.25,30.5,'VRAW','FB2'),('R13',50,31.95,'FB2','GND'),
    ('R16',39,31,'RGB_SDA','KEY_3V'),('R17',39,35,'RGB_SCL','KEY_3V'),('R18',16.7,34.95,'GND','IREF'),
    ('R19',12,10,'BANK1','KEY_3V'),('R20',28,10,'BANK2','KEY_3V'),('R21',44,10,'BANK3','KEY_3V'),
    ('C1',61.8,39.8,'FLY1_HI','FLY1_LO'),('C2',58.3,40.9,'FLY2_HI','FLY2_LO'),
    ('C3',16.7,30.5,'GND','V3V3'),('C4',16.7,38.25,'GND','VCAP'),
    ('C6',69.2,39.65,'OLED_LOGIC','GND'),('C7',65.45,39.65,'VBAT','GND'),
    ('C8',80.70,40.95,'PUMP','GND'),('C9',76.65,40.95,'GND','VCOMH'),
    ('C10',102.25,31.10,'KEY_3V','GND'),('C17',115.20,8.25,'V3V3','GND'),
    ('C12',54.25,37,'OLED_LOGIC','GND'),('C13',54.25,34,'OLED_LOGIC','FB1'),
    ('C14',45.75,27.70,'GND','DISPLAY5'),('C15',54.25,27.40,'VRAW','GND'),('C16',54.25,24.4,'VRAW','FB2'),
    ('R6',85.55,15.1,'SDA','IO_PULL'),('R7',85.55,18.4,'SCL','IO_PULL'),
    ('R8',90.35,6.75,'ARM_CTL','DISPLAY_EN'),('R9',48.85,7.1,'DISPLAY_EN','GND'),
    ('R14',90.35,34.55,'PANEL_ON','GND'),('R22',85.55,3.6,'BIAS_OK','OLED_LOGIC'),
    ('R23',90.35,9.55,'USB5','VSENSE'),('R24',85.55,11.8,'VSENSE','GND'),
    ('R26',85.55,32.55,'OLED_RST','OLED_LOGIC'),('R27',90.35,28.6,'RST_DELAY','OLED_LOGIC'),
    ('C27',90.2,19.97,'OLED_LOGIC','GND'),('C22',89.7,25.65,'OLED_LOGIC','GND'),
    ('R15',50.75,22.45,'PUMP_EN','GND'),('C5',52.7,3.45,'USB5','GND'),
    ('C23',54.6,21.7,'VRAW','BIAS_RAMP'),('C24',53.1,11.1,'USB5','INPUT_RAMP'),('C25',49.45,13.75,'GND','VRAW'),
    ('R25',40.65,39.45,'CHARGE','DISPLAY5'),('C11',45.75,37.3,'GND','VKEEP'),
    ('C20',89.7,3.8,'OLED_LOGIC','GND'),('C21',90.35,22.80,'OLED_LOGIC','GND')]:
    dx=1.55 if ref=='R25' else .96 if ref in ('C8','C9','C12','C15','C29')else .86
    test(ref,[(1,x-dx,y,n1),(2,x+dx,y,n2)])
assert len({row['pad'] for row in pins})==len(pins)==355
assert len({row['ref']for row in mating})==len(mating)==97
assert sum(len(entry['pads'])for entry in mating)==365
base=dict(erc=True,drc=True,drcSeverity='project',parity=True,drillProfile='jlcpcb-multilayer-1oz',railAmps={'IO_PULL':.010,'KEY_3V':.04,'V3V3':.12,'USB5':.15,'DISPLAY5':.09,'OLED_LOGIC':.03,'VRAW':.05,'VBAT':.05,'VKEEP':.045,'CHARGE':.045},camDir='checks/cam-review')
print(len(pins),len(mating))
for i in range(13):
    check={**base,'pinChecks':pins[i*28:i*28+28],'mating':mating[i*8:i*8+8]}
    if i:check=dict(drc=False,pinChecks=check['pinChecks'],mating=check['mating'])
    (out/('fixture'+str(i+1)+'.json')).write_text(json.dumps(check,indent=2))
