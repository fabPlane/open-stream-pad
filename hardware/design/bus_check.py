"""Electrical estimates for Value 07. Check actual levels, current and waveforms on a sample.
Every component value is read from the pin-checked Fabdesk netlist. See Build/Review.md.
"""
import math,json
from itertools import product
from power_check import root,ohms,by_net,rail,capacitance,check,sku,PANEL_MA
controller=(3.3*.95,3.3*1.05)
panel=rail()
# The HS96L03W2C03 schematic shows its own two pull-ups without a value. Other modules use 4.7k or 10k, a few none.
modules=(1e9,10000,4700)
def r(i):
    return (ohms(i)*.99,ohms(i)*1.01)
def branches():
    assert by_net['SDA']=={'U1.1','R6.2','R28.2','DS1.4'}
    assert by_net['SCL']=={'U1.2','R7.2','R29.2','DS1.3'}
    assert by_net['RGB_SCL']=={'U1.6','U2.7','U3.22','R17.1'}
    assert by_net['RGB_SDA']=={'U1.5','U2.5','U3.23','R16.1'}
    assert r(6)==r(7) and r(16)==r(17) and r(28)==r(29)
    # nRF52840 GPIO spec. CircuitPython 10.3.1 uses TWIM with the internal
    # 11..16 kohm pull-up enabled on both buses. Probe even if at 100 kHz.
    oled=[];peripheral=[];plain=[]
    for uv,pv,r1,r2,rn,rm,leak in product(controller,panel,r(6),r(28),(11000,16000),modules,(-5e-6,5e-6)):
        # +/- 5 uA assumed leakage. Module pull-ups run from the same U4 supply.
        inv=1/r1+1/r2+1/rn+1/rm
        drive=pv/r1+pv/rm+uv/rn+leak
        v=drive/inv
        high=max(.8*pv,.7*uv)
        assert high<v<pv,(uv,pv,rn,rm,v,high)
        # Worst nRF52840 standard drive is 1 mA at 0.4 V, so model the output as 400 ohms.
        sink=drive
        low=(400*sink)/(1+400*inv)
        assert low<min(.2*pv,.3*uv),(low,.2*pv)
        # Calculate 30%..70% of each domain and time from zero to stricter VIH.
        ratio=max(math.log((v-.3*x)/(v-.7*x))for x in (pv,min(uv,pv)))
        maximum=300e-9*inv/ratio
        assumed_c=42e-12
        oled.append((v,v-high,pv-v,ratio/inv*assumed_c,maximum,-math.log1p(-high/v)*assumed_c/inv,sink,.2*pv-low))
        plain.append((drive/(1/r1+1/rm+1/rn))-pv)
    for uv,r1,rn,leak in product(controller,r(16),(11000,16000),(-5e-6,5e-6)):
        v=((uv-.005)/r1+uv/rn+leak)/(1/r1+1/rn)
        high=max(1.4,.7*uv)
        ratio=math.log((v-.3*uv)/(v-.7*uv))
        maximum=300e-9*(1/r1+1/rn)/ratio
        assert v>high and (uv/r1+uv/rn)<.003
        peripheral.append((v,v-high,maximum,ratio*75e-12/(1/r1+1/rn)))
    def span(z,idx,a=1):
        values=[row[idx]*a for row in z]
        return min(values),max(values)
    print('Internal pull-up bus model. Seeed 3V3 +/-5 percent, U4 at its corners, module pull-ups none, 10k and 4.7k, +/-5 uA per line.')
    print('R28/R29 removed would put the high level up to %.3f V above the display supply.'%max(plain))
    print('R28/R29 included. OLED high %.3f..%.3f V. %d corners.'%(*span(oled,0),len(oled)))
    print('Worst high margin %.3f V. Minimum distance below the display supply %.3f V.'%(span(oled,1)[0],span(oled,2)[0]))
    print('Controller sinks up to %.2f mA for a low. Worst low margin %.3f V with the weakest nRF52840 output.'%(span(oled,6,1e3)[1],span(oled,7)[0]))
    print('OLED limit %.1f pF for 300 ns 30-70 percent (both domains). At 42 pF, maximum %.0f ns. Time from 0 to VIH %.0f ns.'%(span(oled,4,1e12)[0],span(oled,3,1e9)[1],span(oled,5,1e9)[1]))
    print('Key/LED bus limit %.1f pF at 300 ns. At 75 pF, maximum %.0f ns.'%(span(peripheral,2,1e12)[0],span(peripheral,3,1e9)[1]))
    assert span(oled,3,1e9)[1]<300 and span(peripheral,3,1e9)[1]<300
    print('Check actual bus capacitance, overshoot, ACK level, timing and startup at DS1 and U2/U3.')
    print('LP5009 and nRF low threshold screen uses 0.4 V. Verify margin under real pulsed current.')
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
    lo,hi=rail()
    def ma(rnum):return 1000*v/r(rnum)[0]
    enc=3*ma(1)+2*v/11
    bank=3*ma(19)+ma(4)
    expander=1.6+.04
    keybus=2*(ma(16)+v/11)
    control=ma(14)+1000*v/(r(8)[0]+r(9)[0])
    base=enc+bank+expander+keybus+control+.01
    # Display: every pixel lit, logic, both bus lines low with 4.7k on the module, divider, U4 itself.
    screen=PANEL_MA+.30+2*(1000*hi*(1/r(6)[0]+1/(4700*.95))+v/11)+1000*hi/(r(10)[0]+r(11)[0])+.05
    # LP5009 electrical table at 10 mA LED current gives IVCC <= 6 mA.
    # Stack the two 5 percent LED errors at 25 C and allow 1 percent RIREF.
    led=105*.7*1000/r(18)[0]*1.05**2
    led_avg=led*384/255
    nominal_load=6+led_avg
    settings=root/'firmware/colors.json'
    if not settings.exists():settings=root.parent/'firmware/CIRCUITPY/colors.json'
    colors=json.loads(settings.read_text())
    assert max(sum(c) for c in colors)<=384
    steady=base+screen+nominal_load
    pulse=steady-led_avg+3*led
    print('Per-board USB budget excluding XIAO core, charger, flash, indicator and USB circuitry.')
    print('Keys, held contacts and serial bus low %.2f mA. Display up to %.2f mA. RGB capped average %.2f mA, peak %.2f mA.'%(base,screen,led_avg,3*led))
    print('Active average %.2f mA, peak %.2f mA. Remaining for the XIAO within 100 mA %.2f mA at peak.'%(steady,pulse,100-pulse))
    # Host suspend from a working, lit panel. At entry the firmware sends AE and 8D 10, drops D2 (keys, lights
    # and dial) at once, and drops D3 121 ms later. Nominal values, XIAO excluded.
    vn=.55*(1+ohms(10)/ohms(11))
    drain=.025+1000*(vn/(ohms(10)+ohms(11))+2*vn/(ohms(6)+ohms(28))+3.3/ohms(14))+.010
    # Everything off: LP5009 shutdown and its nine outputs, two disabled regulators or switches, 3 uA allowance.
    off=.002+.009+.002+.003
    print('USB 2.0 sections 7.1.7.6, 7.2.3 + Suspend Current ECN. The limit is 2.5 mA averaged over 1 s, after 10 ms entry.')
    print('While the display drains the board draws %.3f mA. After D3 falls %.3f mA. No permanent load on USB 5 V.'%(drain,off))
    # First 1 s window. 10 ms at the active average before the firmware acts, then the drain, then off.
    # A bus fault at that very moment can hold the display on for one 40 ms transfer timeout.
    for busy,name in ((.010,'Normal entry'),(.050,'With a 40 ms bus timeout at entry')):
        total=busy*steady+.121*drain+(1-.121-busy)*off
        print('%s. Board %.2f mA averaged over the first 1 s. Later seconds %.3f mA.'%(name,total,off))
        if busy==.010:assert total<.8
    # XIAO nRF52840 on its 5 V pin, from its v1.2 schematic and data sheets. The BQ25101
    # charger is always enabled (TS has a fixed 10 k, no GPIO), 100 k sits across VBUS, and
    # stock CircuitPython keeps the 32 MHz crystal on. Range from the parts and from other
    # people's sleep measurements on the 5 V pin. Nobody has published a true USB suspend figure.
    low,high=1.8,4.0
    print('XIAO module estimate %.1f to %.1f mA, not measured. Whole pad asleep %.1f to %.1f mA after the first second.'%(low,high,low+off,high+off))
    print('HOLD. The 2.5 mA limit is likely to be exceeded because of the XIAO module, not the carrier. Measure the whole board.')
    print('Bench gates include plug-in charge, RGB pulses, full panel, XIAO current and timing throughout suspend. No USB compliance result.')
    assert pulse<100
if __name__=='__main__':
    branches()
    key_power()
    current()
