"""Electrical estimates for Direct 03. Check actual levels, current and waveforms on a sample.
Every component value is read from the pin-checked Fabdesk netlist. See ../docs/testing.md.
"""
import math,json
from itertools import product
from power_check import root,ohms,by_net,display_values,capacitance,check,sku
vmin,vmax,pmin,pmax,fall,fall_high=display_values()
controller=(3.3*.95,3.3*1.05)
panel=(vmin-.015,vmax+.015)
def r(i):
    return (ohms(i)*.99,ohms(i)*1.01)
def branches():
    assert by_net['SDA']=={'U1.1','R6.1','R28.1','DS1.19','DS1.20'}
    assert by_net['SCL']=={'U1.2','R7.1','R29.1','DS1.18'}
    assert by_net['RGB_SCL']=={'U1.6','U2.7','U3.22','R17.1'}
    assert by_net['RGB_SDA']=={'U1.5','U2.5','U3.23','R16.1'}
    assert r(6)==r(7)==r(16)==r(17) and r(28)==r(29)
    # nRF52840 GPIO spec. CircuitPython 10.3.1 uses TWIM with the internal
    # 11..16 kohm pull-up enabled on both buses. Probe even if at 100 kHz.
    oled=[];peripheral=[];plain=[]
    for uv,pv,r1,r2,rn,leak in product(controller,panel,r(6),r(28),(11000,16000),(-5e-6,5e-6)):
        # +/- 5 uA assumed leakage, 5 mV loss on each supply switch and distribution.
        inv=1/r1+1/r2+1/rn
        v=((pv-.005)/r1+uv/rn+leak)/inv
        low=.4
        high=max(.8*pv,.7*uv)
        assert high<v<min(pv,uv) and low<min(.2*pv,.3*uv)
        # Calculate 30%..70% of each domain and time from zero to stricter VIH.
        ratio=max(math.log((v-.3*x)/(v-.7*x))for x in (pv,uv))
        maximum=300e-9*inv/ratio
        assumed_c=42e-12
        oled.append((v,v-high,min(pv,uv)-v,ratio/inv*assumed_c,maximum,-math.log1p(-high/v)*assumed_c/inv))
        plain.append((pv/r1+uv/rn+leak)/(1/r1+1/rn)-pv)
        v=((uv-.005)/r1+uv/rn+leak)/(1/r1+1/rn)
        high=max(1.4,.7*uv)
        ratio=math.log((v-.3*uv)/(v-.7*uv))
        maximum=300e-9*(1/r1+1/rn)/ratio
        assert v>high and (uv/r1+uv/rn)<.003
        peripheral.append((v,v-high,maximum,ratio*75e-12/(1/r1+1/rn)))
    def span(z,idx,a=1):
        values=[row[idx]*a for row in z]
        return min(values),max(values)
    print('Internal pull-up bus model. Seeed 3V3 +/-5 percent, TLV758P divider corners +/-15 mV, +/-5 uA per line.')
    print('R28/R29 removed would put the high level up to %.3f V above OLED logic.'%max(plain))
    print('R28/R29 included. OLED high %.3f..%.3f V. %d corners.'%(*span(oled,0),len(oled)))
    print('Worst high margin %.3f V. Minimum distance below either supply %.3f V.'%(span(oled,1)[0],span(oled,2)[0]))
    print('OLED limit %.1f pF for 300 ns 30-70 percent (both domains). At 42 pF, maximum %.0f ns. Time from 0 to VIH %.0f ns.'%(span(oled,4,1e12)[0],span(oled,3,1e9)[1],span(oled,5,1e9)[1]))
    print('Key/LED bus limit %.1f pF at 300 ns. At 75 pF, maximum %.0f ns.'%(span(peripheral,2,1e12)[0],span(peripheral,3,1e9)[1]))
    assert span(oled,3,1e9)[1]<300 and span(peripheral,3,1e9)[1]<300
    print('Check actual bus capacitance, overshoot, ACK level, timing and startup at DS1 and U2/U3.')
    print('LP5012 and nRF low threshold screen uses 0.4 V. Verify margin under real pulsed current.')
def key_power():
    check('C28','V3V3','GND')
    check('C29','KEY_3V','GND')
    check('C30','V3V3','KEY_RAMP')
    assert r(1)==r(2)==r(3)
    assert all(sku['R%d'%k]=='C22975' for k in (1,2,3))
    assert by_net['RIGHT_A']=={'R1.1','U1.10','ENC1.A'}
    assert by_net['RIGHT_B']=={'R2.1','U1.9','ENC1.B'}
    assert by_net['RIGHT_SW']=={'R3.1','U1.11','ENC1.D'}
    min_i=(controller[0]-.02)/(r(1)[1]+2)
    max_i=controller[1]*(1/r(1)[0]+1/11000)
    assert .001<min_i<max_i<.010
    # Typical at 3.6 V. 150 ohm internal QOD, no external resistor.
    rise=capacitance(30)*1.6e6
    on=capacitance(30)*3.8e6
    ctotal=capacitance(29)+capacitance(10)
    # Allow effective C to fall to 60 percent. The held-input scenario adds
    # the switch loads and a 1.5 mA resistive-equivalent expander load.
    lower_r=1/(1/150+3/r(1)[0]+4/r(19)[0]+.0015/controller[0])
    decay=math.log(9)*lower_r*ctotal*.6
    slow=math.log(controller[1]/.2)*150*ctotal*1.2
    assert min(rise,decay)>.0001 and on*1.1+.0005<.020 and slow<.120
    print('U12 enabled. Encoder contact current %.2f..%.2f mA (including internal rotary pull-ups at maximum).'%(min_i*1e3,max_i*1e3))
    print('KEY_3V. Typical rise %.2f ms, turn-on %.2f ms, loaded fall %.2f ms. Discharge through QOD to 0.2 V %.2f ms.'%(rise*1e3,on*1e3,decay*1e3,slow*1e3))
    print('Test U12 switch and TCA9555 power reset at the rail. 20 ms settle and at least 120 ms restart delay in firmware.')
def current():
    # mA at VBUS. Treat the XIAO 3V3 regulator as linear. This budget excludes
    # the XIAO itself, apart from pull-ups and the two GPIO control loads.
    v=controller[1]
    def ma(rnum):return 1000*v/r(rnum)[0]
    enc=3*ma(1)+2*v/11
    bank=3*ma(19)+ma(4)
    expander=1.6+.04
    bus=2*(ma(16)+v/11)+2*v/11
    control=ma(14)+1000*v/(r(8)[0]+r(9)[0])
    sense=5500/(r(23)[0]+r(24)[0])
    base=enc+bank+expander+bus+control+sense+.01
    # LP5012 electrical table at 10 mA LED current gives IVCC <= 6 mA.
    # Stack the two 5 percent LED errors at 25 C and allow 1 percent RIREF.
    led=105*.7*1000/r(18)[0]*1.05**2
    led_avg=led*384/255
    nominal_load=6+led_avg
    settings=root/'firmware/colors.json'
    if not settings.exists():settings=root.parent/'firmware/CIRCUITPY/colors.json'
    colors=json.loads(settings.read_text())
    assert max(sum(c) for c in colors)<=384
    # Static, charging and steady-on phases do not coincide. Delay lighting
    # until 550 ms, and wait >=750 ms before the OLED starts its bias ramp.
    charge=5500/r(25)[0]
    bias_load=(pmax+.015)*1000/r(30)[0]
    setup=base+charge+1+2.0+6.0+bias_load
    # 32 mA VBAT test point at 100% on, VDD=2.8 and VCC=7.25 V (panel p9).
    # Use 3 mA pre-diode allowance and 1 mA for supervisors and LDO overhead beyond that.
    steady=base+32+3+1+bias_load+nominal_load
    pulse=steady-led_avg+3*led
    print('Per-board USB budget excluding XIAO core, charger, flash, indicator and USB circuitry.')
    print('Carrier, held contacts and both serial buses low %.2f mA. RGB capped average %.2f mA, peak %.2f mA.'%(base,led_avg,3*led))
    print('Charging estimate %.2f mA. Active average %.2f mA, peak %.2f mA. Remaining vs 100 mA template %.2f mA at peak.'%(setup,steady,pulse,100-max(pulse,setup)))
    # Host suspend from a working, lit panel differs from steady state.
    # With D2 high, U10 feeds U5 and R30. R3 and both quadrature pull-ups
    # also stay powered. U2 standby reduces its load if I2C succeeds.
    # R30 + R3 through the linear-supply approximation are a subset only.
    r30=1000*.8*(1+ohms(12)/ohms(13))/ohms(30)
    r3=1000*3.3/ohms(3)
    print('Transition from ready. Clear U2 CHIP_EN. AE and 8D 10 at entry, D3 falls after >=120 ms, D2 after >=240 ms.')
    print('R30 %.3f mA and held dial %.3f mA alone give %.3f mA until D2 drops. Excludes MCU and remaining loads.'%(r30,r3,r30+r3))
    print('All three encoder pull-ups held plus R30, nominal %.3f mA. LP5012 standby allowance 0.010 mA if acknowledged.'%(r30+3*r3))
    print('HOLD. The instantaneous 2.5 mA target is exceeded during this transition. Capture timing and total USB current.')
    # Once both switches are off, no active key/illumination loads. 2 uA total
    # switch leakage + LP5012 shutdown, 9 output leakage terms, 3 uA allowance.
    off=sense+.002+.009+.003
    print('Suspended carrier model %.3f mA after D2 release. Remaining for XIAO vs 2.5 mA %.3f mA.'%(off,2.5-off))
    print('Bench gates include plug-in charge, RGB pulses, full panel, XIAO current and timing throughout suspend. No USB compliance result.')
    assert setup<100 and pulse<100
if __name__=='__main__':
    branches()
    key_power()
    current()
