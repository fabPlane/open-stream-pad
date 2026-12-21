"""Open Stream Pad Direct 03. Electrical design screens, not measured voltages.
Use the same circuit_build netlist that drives the board. Python 3.10+.
"""
from pathlib import Path
from itertools import product
import math,json,statistics
root=Path(__file__).resolve().parents[1]
doc=json.loads((root/'circuit.netlist.json').read_text())['netlist']
nets={(n['ref'],n['pin']):net['name'] for net in doc['nets'] for n in net['nodes']}
nc={(n['ref'],n['pin'])for n in doc['noConnects']}
part={c['ref']:c['value'] for c in doc['components']}
sku={c['ref']:c['fields']['LCSC']for c in doc['components']}
by_net={net['name']:{n['ref']+'.'+n['pin']for n in net['nodes']}for net in doc['nets']}
assert len(part)==97 and len(set(sku.values()))==30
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
L='OLED_LOGIC'
check('U4','VKEEP','GND','VKEEP','FB1',L)
check('U5','DISPLAY5','GND','DISPLAY5','FB2','VRAW')
check('U6','BIAS_OK','GND',L,None,'VSENSE',L)
check('U7','GND','GND','PANEL_ON','PUMP_EN',L,'BIAS_OK')
# TI SN74LVC1G97 Table 7-1 in C,B,A order. Pin 1 (B) must be grounded.
table=(0,0,1,1,0,1,0,1)
for c,a in product((0,1),repeat=2):assert table[4*c+a]==(a & c)
check('U11',L,'GND','PUMP_EN',None,None,'IO_PULL')
assert by_net['IO_PULL']=={'R6.2','R7.2','U11.6','C34.2'}
assert by_net['PUMP_EN']=={'U7.4','U8.3','U9.3','U11.3','R15.1'}
check('U8','OLED_RST','GND','PUMP_EN','RST_DELAY','VBAT',L)
check('U12','V3V3','GND','DISPLAY_EN','KEY_RAMP','KEY_3V','KEY_3V')
assert by_net['KEY_3V']=={'U3.24','U2.8','U12.5','U12.6','C10.1','C29.1',*('R%d.2'%n for n in (1,2,3,4,16,17,19,20,21))}
assert by_net['V3V3']=={'U1.12','U2.4','U12.1','C17.1','C3.2','C28.1','C30.1'}
assert by_net['DISPLAY_EN']=={'R8.2','R9.1','U10.3','U12.3'}
assert by_net['KEY_RAMP']=={'U12.4','C30.2'}
check('R28','SDA','GND')
check('R29','SCL','GND')
check('C31','USB5','GND')
check('C32','GND','VBAT')
check('C33','DISPLAY5','GND')
check('C34','GND','IO_PULL')
assert abs(capacitance(32)/capacitance(7)-.01)<.0001
assert .5*(ohms(6)+ohms(28))*capacitance(34)<.0002
check('U9','VRAW','GND','PUMP_EN','BIAS_RAMP',None,'VBAT')
check('U10','USB5','GND','DISPLAY_EN','INPUT_RAMP',None,'DISPLAY5')
assert all(sku['U'+str(i)]=='C2681320' for i in (9,10,11,12))
assert all(sku['U'+str(i)]=='C19653' for i in (6,8))and sku['U7']=='C128411'
assert nets['U1','3']=='ARM_CTL' and nets['U1','4']=='PANEL_ON' and nets['U1','14']=='USB5'
check('D1','VKEEP','CHARGE')
check('R25','CHARGE','DISPLAY5')
check('R30','GND','VRAW')
assert sku['R30']=='C22975' and ohms(30)==2000
assert sku['U4']=='C2877852' and sku['U5']=='C96343'
assert sku['R10']=='C22956' and sku['R11']=='C23162'
assert abs(ohms(10)-21000)<.001 and abs(ohms(11)-4700)<.001
assert sku['R25']=='C17914' and ohms(25)==130
# Deliberately no discharge resistor across the switch output, as required by the OLED manufacturer.
assert by_net['VBAT']=={'U9.6','U8.5','DS1.6','C7.1','C32.2'}
assert by_net['PUMP']=={'DS1.28','C8.1'}
assert by_net['VCOMH']=={'DS1.27','C9.2'}
assert by_net['ISCREEN']=={'DS1.26','R5.2'}
check('C9','GND','VCOMH')
check('R5','GND','ISCREEN')
assert by_net['OLED_RST']=={'U8.1','DS1.14','R26.1'}
assert by_net['CHARGE']=={'R25.1','D1.2'}
assert by_net['BIAS_RAMP']=={'U9.4','C23.2'} and by_net['INPUT_RAMP']=={'U10.4','C24.2'}
for ref,p1,p2 in [
 ('C5','USB5','GND'),('C7','VBAT','GND'),('C11','GND','VKEEP'),('C12',L,'GND'),('C13',L,'FB1'),
 ('C14','GND','DISPLAY5'),('C15','VRAW','GND'),('C16','VRAW','FB2'),('C23','VRAW','BIAS_RAMP'),('C24','USB5','INPUT_RAMP'),('C25','GND','VRAW'),
 ('R6','SDA','IO_PULL'),('R7','SCL','IO_PULL'),('R8','ARM_CTL','DISPLAY_EN'),('R9','DISPLAY_EN','GND'),
 ('R10',L,'FB1'),('R11','FB1','GND'),('R12','VRAW','FB2'),('R13','FB2','GND'),
 ('R14','PANEL_ON','GND'),('R15','PUMP_EN','GND'),('R22','BIAS_OK',L),('R23','USB5','VSENSE'),
 ('R24','VSENSE','GND'),('R26','OLED_RST',L),('R27','RST_DELAY',L)]:check(ref,p1,p2)
for i in (18,19,26):
 check('C'+str(i),'VKEEP','GND')
 assert sku['C'+str(i)]=='C7469982' and math.isclose(capacitance(i),220e-6)
for i in (20,21,22,27):check('C'+str(i),L,'GND')
assert 40e3<ohms(27)*.99<ohms(27)*1.01<200e3
def limits(seq):
 a=list(seq);return (min(a),max(a))
def rail(upper,lower):
 return limits(.8*z*(1+ohms(upper)*x/(ohms(lower)*y))for x,y in product((.99,1.01),repeat=2)for z in (.98,1.02))
def display_values():
 # TLV75801PDBVR. Include 1.5 percent feedback error and 0.1 uA FB current either sign.
 vmin,vmax=limits(.55*z*(1+ohms(10)*x/(ohms(11)*y))+i*ohms(10)*x for x,y in product((.99,1.01),repeat=2)for z in (.985,1.015)for i in (-1e-7,1e-7))
 pmin,pmax=rail(12,13)
 # TPS3808G01 adjustable grade has its own 2% accuracy line, not the 1.5% fixed part row.
 fallmin,fallmax=limits(.405*z*(1+ohms(23)*x/(ohms(24)*y))+i*ohms(23)*x for x,y in product((.99,1.01),repeat=2)for z in (.98,1.02)for i in (-25e-9,25e-9))
 return vmin,vmax,pmin,pmax,fallmin,fallmax
def report():
 print('Direct 03 electrical screen. All values below are estimates. No instrument data.')
 vmin,vmax,pmin,pmax,fall,fall_high=display_values()
 # Take an extra 15 mV regulation allowance and 30 mV for switches and wiring.
 # Screen U5 with 300 mV dropout and U4 with 200 mV. Check margin in the presence of a weak supply.
 assert 1.65<vmin-.015<vmax+.015<3.3
 assert 3.50<min(pmin-.015,fall-.040-.30)-.030<pmax+.015<4.20
 print('TLV758P and AP2127 divider corners. VDD %.3f..%.3f V, bias source %.3f..%.3f V.' %(vmin,vmax,pmin,pmax))
 print('USB falling threshold %.3f..%.3f V, upper rising estimate %.3f V.'%(fall,fall_high,fall_high*1.03))
 print('An input below the rising threshold may leave the OLED disabled. Verify at the pad.')
 assert fall_high*1.03<4.75
 for i,fb,ff,out in ((4,10,13,12),(5,12,16,15)):
  assert capacitance(out)>2e-6
  if i==4:
   assert ohms(fb)+ohms(fb+1)<(vmin-.015)/(100*1e-7)
  else:assert 5000<=ohms(fb+1)<=2e5
  flo,fhi=limits(1/(2*math.pi*ohms(fb)*r*capacitance(ff)*c)for r,c in product((.99,1.01),(.9,1.1)))
  assert 700<flo<fhi<15000
  print('U%d feed-forward pole %.0f..%.0f Hz.'%(i,flo,fhi))
 # TPS22917 U10 ON high >=1 V and low <=0.35 V, 10 nA max specified leakage.
 arm_hi=(3.3*.95-.4)*ohms(9)*.99/(ohms(9)*.99+ohms(8)*1.01)-20e-9*ohms(8)*1.01
 arm_float=20e-9*ohms(9)*1.01
 assert arm_hi>1 and arm_float<.35
 # TPS3808 section 7.3 RESET minimum pull-up applies to BOTH ICs, even at -1%.
 for i in (22,26):
  assert ohms(i)*.99>=10000 and ohms(i)*1.01<=1e6 and sku['R'+str(i)]=='C22790'
 # SN74LVC1G97 uses true Schmitt inputs. No maximum transition rate.
 # Allow 5 uA input current, 300 nA U6 leakage and another 10 uA on the board.
 logic_hi=vmin-.015-ohms(22)*1.01*15.3e-6
 assert .4<.84 and min(logic_hi,3.3*.95-.4)>1.87 and 3.3*1.05<5.5
 # TI 3 V logic table used as a design screen. Verify measured levels across the actual rails.
 load=(vmax+.015)/(.99*ohms(15))+2*10e-9
 assert load<.001 and 2.40>max(.7*(vmax+.015),1.)
 weak=(vmax+.015)*ohms(15)*1.01/(70000+ohms(15)*1.01)
 assert weak<.35 and (vmax+.015)/70000+20e-9<.0001
 sink=2*(vmax+.015)/(.99*ohms(6))
 assert sink<.0015 and ohms(6)==ohms(7)
 print('U10 ON %.3f V low estimate, %.2f V high minimum estimate.'%(arm_float,arm_hi))
 print('U7 input high %.3f V low-case estimate. High load %.3f mA. High-Z default %.3f V.'%(logic_hi,load*1e3,weak))
 print('U11 switched I2C pull-up load with both low %.3f mA.'%(sink*1e3))
 # U8 open drain. Worst modelled input + board leakage 20 uA. 1mA sink rating at 0.4V.
 hi_reset=.2*(vmin-.015)-20e-6*ohms(26)*1.01
 lo_reset=.2*(vmin-.015)-.4
 assert min(hi_reset,lo_reset)>0 and vmax/(ohms(26)*.99)<.001
 print('DS1 reset logic margins %.3f V high, %.3f V low.'%(hi_reset,lo_reset))
 c=sum(capacitance(i)for i in (18,19,26))
 rmin=ohms(25)*.99;rmax=ohms(25)*1.01
 # No credit for diode drop for current and R25 power.
 peak=5.50**2/rmin
 assert peak<.250
 rc_slow=rmax*c*1.20
 start10=4e6*capacitance(24)*1.1
 start9=3.8e6*capacitance(23)*1.1
 print('U10 and U9 turn-on with +10 percent caps and typical slew constants %.1f and %.1f ms.'%(1e3*start10,1e3*start9))
 print('R25 upper estimate %.2f mA, %.3f W. Reservoir %.0f uF. Slow RC %.1f ms.'%(5500/rmin,peak,c*1e6,1000*rc_slow))
 assert start10+5*rc_slow+.028<.75 and start9+.42<.52
 # Discharge uses the full logic load and actual pull-ups even after reset.
 # TPS3808 supply allowance per chip, gate, OLED sleep, TLV758P IQ, R10/R11,
 # U8 MR, R22/R26 pulls, cap leakage (0.01CV per unit), reverse + board leakage.
 off_load=(2*10+15+10+35+126+48+3*22+60)*1e-6 + (vmax+.015)/.99*(1/ohms(22)+1/ohms(26))
 # Minimum load-regulation test currents from TI SBVS351D p6 and Diodes DS36478 p5.
 idle4=(vmin-.015)/(ohms(10)+ohms(11))/1.01-1e-7
 idle5=(pmin-.015)/1.01*(1/ohms(30)+1/(ohms(12)+ohms(13)))
 r30max=(pmax+.015)/(.99*ohms(30))
 print('Minimum passive loads U4 %.3f mA, U5 %.3f mA. R30 maximum %.3f mA.'%(idle4*1000,idle5*1000,r30max*1000))
 assert idle4>.0001 and idle5>.001 and r30max*r30max*ohms(30)*1.01<.010
 # Include both OLED lines low. The VRAW bleed R30 is upstream of U9.
 # The reservoir behind D1 must remain charged longer than the U4 output at power-off.
 after=off_load
 before=after-(vmax+.015)/.99*(1/ohms(22)+1/ohms(26))+sink+load+.00022
 assert after<.0015 and before<.003
 print('Modelled VKEEP draw %.3f mA before loss and %.3f mA after reset.'%(before*1000,after*1000))
 # Keep under the TLV758P 6.0 V operating maximum. Check actual VOUT - VIN
 # stays under 300 mV during startup, shutdown, dropouts and unplug/reconnect.
 # Assume 40 mV switch + distribution and 0.4 V D1 at 25 C. Guard drop 0.20 V
 # based on U4 140 mV dropout at 500 mA. Check dynamic ripple on a sample.
 for vin in (5.,4.4,fall):
  start=vin-.040-.40-rmax*.003
  print('U4 headroom over max setpoint plus 200 mV at %.3f V on U1.14 %.1f mV at 3 mA.'%(vin,1000*(start-vmax-.015-.2)))
  if vin>=4.4:assert start>vmax+.015+.2
  assert start-.2>vmin-.015
  t=(start-3.0)*c*.80/.0015
  t2=(start-2.65)*c*.80/.0015
  print('At %.3f V, VKEEP starts at %.3f V minimum estimate. Hold to 3.0 V %.1f ms, 2.65 V %.1f ms.'%(vin,start,1e3*t,1e3*t2))
  # Also screen the actual estimated load against a stricter 3.0 V endpoint.
  actual=((vin-.040-.40-rmax*before)-3.)*c*.80/after
  print('Hold to 3.0 V at the estimated loads %.1f ms.'%(actual*1e3))
  assert actual>.120 and t2>.120
 assert .2*(2.65-.2)>.4
 # TI LP5012 sink programming. 5% current estimate allowance beyond R18 tolerance.
 iref=105*.70/ohms(18)
 assert iref*1.05/.99<.020
 print('Single selected bank, three channels. Nominal peak %.2f mA/channel. Sum %.2f mA.'%(iref*1000,iref*3000))
 print('PASS declared assumptions. Bench-check light-load VDD and VRAW regulation, MR, actual USB current and inrush, power removal and OLED discharge.')
if __name__=='__main__':report()
