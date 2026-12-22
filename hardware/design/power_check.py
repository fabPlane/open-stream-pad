"""Open Stream Pad Value 07. Electrical design screens, not measured voltages.
Use the same circuit_build netlist that drives the board. Python 3.10+.
Sources: TI TLV758P SBVS351, TI TPS22917, HS96L03W2C03 module data sheet pages 9, 10 and 14.
"""
from pathlib import Path
from itertools import product
import math,json
root=Path(__file__).resolve().parents[1]
doc=json.loads((root/'circuit.netlist.json').read_text())['netlist']
nets={(n['ref'],n['pin']):net['name'] for net in doc['nets'] for n in net['nodes']}
nc={(n['ref'],n['pin'])for n in doc['noConnects']}
part={c['ref']:c['value'] for c in doc['components']}
sku={c['ref']:c['fields']['LCSC']for c in doc['components']}
by_net={net['name']:{n['ref']+'.'+n['pin']for n in net['nodes']}for net in doc['nets']}
assert len(part)==57 and len(set(sku.values()))==17
def check(ref,*pins):
 for j,net in enumerate(pins,1):
  key=(ref,str(j))
  assert nets.get(key)==net and (key in nc)==(net is None),(key,nets.get(key),net)
def ohms(r):
 v=part['R'+str(r)]
 if v.endswith('R'):return float(v[:-1])
 return float(v[:-1] if v.endswith('k') else v.replace('k','.'))*1000
def capacitance(n):
 v=part['C'+str(n)].split()[0].replace('uF','u').replace('nF','n')
 units='un'
 u=next(c for c in units if c in v)
 return float(v[:-1] if v.endswith(u) else v.replace(u,'.'))*{'u':1e-6,'n':1e-9}[u]
L='OLED_3V'
# One regulator runs the display straight from USB. No reservoir, supervisor, reset chip or bias switch.
check('U4','USB5','GND','PANEL_ON','FB1',L)
check('DS1','GND',L,'SCL','SDA')
check('U12','V3V3','GND','KEY_EN','KEY_RAMP','KEY_3V','KEY_3V')
assert sku['DS1']=='C5248080' and sku['J1']=='C492403' and sku['U4']=='C2877852' and sku['U12']=='C2681320'
assert not any(ref=='J1' for ref,_ in nets)  # the header only joins DS1 to its own four holes
assert by_net[L]=={'U4.5','DS1.2','C12.1','C13.1','R6.1','R7.1','R10.1'}
assert by_net['PANEL_ON']=={'U1.4','U4.3','R14.1'} and by_net['ARM_CTL']=={'U1.3','R8.1'}
assert by_net['KEY_EN']=={'R8.2','R9.2','U12.3'}
assert by_net['USB5']=={'U1.14','U4.1','C5.1','C11.2','C31.1',*('SW%d.L1'%i for i in (16,17,18))}
assert by_net['KEY_3V']=={'U3.24','U2.8','U12.5','U12.6','C10.1','C29.1',*('R%d.2'%n for n in (1,2,3,4,16,17,19,20,21))}
assert by_net['V3V3']=={'U1.12','U2.4','U12.1','C17.1','C3.2','C28.1','C30.1'}
assert by_net['KEY_RAMP']=={'U12.4','C30.2'}
for ref,p1,p2 in [
 ('C5','USB5','GND'),('C11','GND','USB5'),('C31','USB5','GND'),('C12',L,'GND'),('C13',L,'FB1'),
 ('R6',L,'SDA'),('R7',L,'SCL'),('R28','GND','SDA'),('R29','GND','SCL'),
 ('R8','ARM_CTL','KEY_EN'),('R9','GND','KEY_EN'),('R14','PANEL_ON','GND'),
 ('R10',L,'FB1'),('R11','FB1','GND')]:check(ref,p1,p2)
assert ohms(10)==47000 and ohms(11)==10000 and sku['R10']==sku['R28']==sku['R29']=='C25819'
assert sku['U2']=='C2866302' and all(sku['C'+str(i)]=='C1588' for i in (13,30))
assert all(('U2',str(i)) in nc for i in (11,22,23,24))
assert [nets['U2',str(i)] for i in (12,13,14,15,16,17,19,20,21)]==['BANK%d_%s'%(b,k)for b in (1,2,3)for k in 'RGB']
def limits(seq):
 a=list(seq);return (min(a),max(a))
def rail():
 # TLV75801PDBVR. Include 1.5 percent feedback error, 1 percent resistors and 0.1 uA FB current
 # either way, then 15 mV for load and line regulation.
 a,b=limits(.55*z*(1+ohms(10)*x/(ohms(11)*y))+i*ohms(10)*x for x,y in product((.99,1.01),repeat=2)for z in (.985,1.015)for i in (-1e-7,1e-7))
 return a-.015,b+.015
MODULE=(2.80,3.30)      # VCC range, page 9 gives the same numbers as absolute limits
PANEL_MA=32.0           # page 10, every pixel lit, upper limit
MODULE_UF=3.1           # capacitors on the module input, read from its schematic
def report():
 print('Value 07 electrical screen. All values below are estimates. No instrument data.')
 lo,hi=rail()
 assert MODULE[0]+.1<lo<hi<MODULE[1]
 print('Display supply U4 %.3f nominal, %.3f..%.3f V at the corners. DS1 allows %.2f..%.2f V.'%(.55*(1+ohms(10)/ohms(11)),lo,hi,*MODULE))
 # Input headroom. The lowest valid USB port is 4.40 V. Allow 100 mV for the plug and copper.
 # TI gives 130 mV dropout at 500 mA. Allow the same figure at our 33 mA.
 for port in (5.,4.40):
  head=port-.100-.130-hi
  print('At a %.2f V port U4 keeps %.0f mV above its dropout.'%(port,1000*head));assert head>.8
 print('U4 regulates down to %.2f V on its input. The XIAO 3.3 V supply fails in the same region.'%(hi+.130))
 assert ohms(10)+ohms(11)<lo/(100*1e-7)
 flo,fhi=limits(1/(2*math.pi*ohms(10)*r*capacitance(13)*c)for r,c in product((.99,1.01),(.9,1.1)))
 assert 700<flo<fhi<15000 and capacitance(12)>2e-6
 print('U4 output capacitor %.1f uF plus %.1f uF on the module. Feed-forward pole %.0f..%.0f Hz.'%(capacitance(12)*1e6,MODULE_UF,flo,fhi))
 heat=(5.50-lo)*(PANEL_MA+1.5)/1000
 print('U4 heat at 5.50 V %.0f mW, about %.0f C rise at 200 C/W.'%(heat*1000,heat*200));assert heat<.15
 # EN: high 1.0 V, low 0.3 V. D3 has a 10k pull-down. XIAO pins float during its own reset.
 en_hi=3.3*.95-.4;en_lo=1e-6*ohms(14)*1.01
 assert en_hi>1.5 and en_lo<.05
 print('U4 enable. D3 high at least %.2f V. Unpowered or booting XIAO leaves %.0f mV, so the display stays off.'%(en_hi,en_lo*1000))
 # TPS22917 U12 ON high >=1 V and low <=0.35 V, 10 nA max specified leakage.
 arm_hi=en_hi*ohms(9)*.99/(ohms(9)*.99+ohms(8)*1.01)-20e-9*ohms(8)*1.01
 arm_float=20e-9*ohms(9)*1.01
 assert arm_hi>1 and arm_float<.35
 print('U12 enable %.2f V high, %.4f V low.'%(arm_hi,arm_float))
 # Soft start 0.5 ms typical. Screen 0.3 ms. Inrush through the pass device, no inrush switch needed.
 c=(capacitance(12)*1.2+MODULE_UF*1.2e-6)
 inrush=c*hi/.0003
 print('Display inrush at a 0.3 ms ramp %.0f mA for that time only.'%(inrush*1000));assert inrush<.100
 # USB 2.0 7.2.4.1 allows 10 uF across VBUS at attach. The XIAO v1.2 board adds about 1 uF.
 bulk=sum(capacitance(i) for i in (5,11,31))*1e6
 print('Capacitance on USB 5 V at attach %.0f uF on this board. The limit including the XIAO is 10 uF.'%bulk);assert bulk<=3.001
 # Output discharge in the disabled TLV75801P, about 100 ohms. Firmware keeps D3 low for 121 ms.
 off=c*150*math.log(hi/.1)
 print('Display supply falls below 0.1 V in %.1f ms. Firmware waits 121 ms before a restart.'%(off*1000));assert off<.02
 # TI LP5009 sink programming. 5 percent current estimate allowance beyond R18 tolerance.
 iref=105*.70/ohms(18)
 assert iref*1.05/.99<.020
 print('Single selected bank, three channels. Nominal peak %.2f mA/channel. Sum %.2f mA.'%(iref*1000,iref*3000))
 print('PASS declared assumptions. Bench-check DS1 supply at full brightness, inrush, USB current, start and recovery.')
if __name__=='__main__':report()
