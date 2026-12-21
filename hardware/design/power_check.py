"""Direct 02 DC and hold-up screening. Run from project root. No measured inputs."""
from pathlib import Path
from itertools import product
import math,json
doc=json.loads(Path('circuit.netlist.json').read_text())['netlist']
nets={(n['ref'],n['pin']):net['name'] for net in doc['nets'] for n in net['nodes']}
part={c['ref']:c['value'] for c in doc['components']}
def check(ref,*pins):
    for i,net in enumerate(pins,1):
        assert nets.get((ref,str(i)))==net,(ref,i,net)
check('U6','OLED_RST','GND','MANUAL_N',None,'VSENSE','OLED_LOGIC')
check('U7','OLED_RST','PANEL_ON','GND','PUMP_EN','OLED_LOGIC')
check('Q2','PUMP_EN','GND','GATE')
check('Q1','GATE','VRAW','VBAT')
check('D1','VKEEP','CHARGE')
check('R25','CHARGE','USB5')
check('U4','VKEEP','GND','VKEEP','FB1','OLED_LOGIC')
for c in ('C18','C19'):
    check(c,'VKEEP','GND')
    assert part[c]=='220uF 10V'
for ref,x,y in [('R23','USB5','VSENSE'),('R24','VSENSE','GND'),('R22','OLED_RST','OLED_LOGIC'),
                ('R6','SDA','PUMP_EN'),('R7','SCL','PUMP_EN'),('R8','RST_CTL','MANUAL_N'),
                ('R9','MANUAL_N','GND'),('R14','PANEL_ON','GND')]:
    check(ref,x,y)
assert nets['DS1','14']=='OLED_RST'
def ohms(r):
    v=part['R'+str(r)]
    return float(v[:-1])*{'R':1,'k':1000}[v[-1]]
def extremes(a):
    return min(a),max(a)
def rail(upper,lower):
    return extremes([.8*z*(1+ohms(upper)*x/(ohms(lower)*y)) for x,y in product((.99,1.01),repeat=2)for z in (.98,1.02)])
lo,hi=rail(10,11)
assert 1.65<lo<hi<3.3
a,b=rail(12,13)
assert 3.5<a<b<4.2
print('Nominal component model. Verify against instrumented samples.')
print('Logic and pump input bounds at reference and divider corners (V)',round(lo,3),round(hi,3),round(a,3),round(b,3))
# 25 nA input current, 1.5% sense threshold, 1% resistors, up to 3% hysteresis.
thresholds=[.405*z*(1+ohms(23)*x/(ohms(24)*y))+i*ohms(23)*x for x,y in product((.99,1.01),repeat=2)for z in (.985,1.015)for i in (-25e-9,25e-9)]
fall=min(thresholds)
print('VBUS falling thresholds %.3f to %.3f V, upper rising estimate %.3f V'%(fall,max(thresholds),max(thresholds)*1.03))
# Ignore beneficial MR pull-up for high level, include its strongest 70k value at boot.
mr_hi=(3.3*.95-.4)*ohms(9)*.99/(ohms(9)*.99+ohms(8)*1.01)
mr_float=hi*(ohms(9)*1.01)/(70000+ohms(9)*1.01)
# Assume total worst high leakage of 20 uA on RESET (U6, U7, panel and PCB).
vhi_margin=.2*lo-20e-6*ohms(22)*1.01
vlo_margin=.2*lo-.4
assert mr_hi>.7*hi and mr_float<.3*lo and min(vhi_margin,vlo_margin)>0
print('MR high %.3f V vs %.3f V required, undriven %.3f V vs %.3f V low limit'%(mr_hi,.7*hi,mr_float,.3*lo))
print('RESET margins +%.3f V high and +%.3f V low at 20 uA high leakage budget and 0.4 V low'%(vhi_margin,vlo_margin))
# Both capacitors at -20%. Assume 2 mA before loss, 1 mA after reset.
# The 3.0 V endpoint allows up to 0.3 V of LDO drop while logic remains above 2.7 V.
# This is a survival threshold, not a prediction of tight regulation during decay.
cmin=2*220e-6*.8
rmax=ohms(25)*1.01
tau=2*220e-6*1.2*rmax
print('At 5.25 V, initial branch limit %.2f mA, R25 %.3f W, slowest nominal RC %.1f ms'%(5250/(ohms(25)*.99),5.25**2/(ohms(25)*.99),tau*1000))
assert .75>5*tau
for vin in (5.,4.4,fall):
    initial=vin-.4-rmax*.002
    duration=cmin*(initial-3.)/.001
    print('At %.3f V before loss, VKEEP %.3f V, %.1f ms to 3.0 V at 1 mA, %.1f ms at 1.5 mA'%(vin,initial,1000*duration,1000*duration/1.5))
    assert duration/1.5>.10
print('PASS model at declared load only. Measure actual VKEEP, VDD, VBAT, VCC and reset decay.')
