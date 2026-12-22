"""Exercise the production code.py on the host using the saved Fabdesk pin assignments."""
import json,sys,os,runpy
from types import SimpleNamespace as Obj
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
firm=root/'firmware'
if not (firm/'banks.json').is_file():firm=root.parent/'firmware/CIRCUITPY'
sys.path.insert(0,str(firm))
import controls
profiles=json.loads((firm/'banks.json').read_text())
colors=json.loads((firm/'colors.json').read_text())
nets={v['ref']+'.'+v['pin']:n['name'] for n in json.loads((root/'circuit.netlist.json').read_text())['netlist']['nets'] for v in n['nodes']}
def pin(d):return nets['U1.'+str(d+1)]
pins=[nets['U3.'+str(i)] for i in [*range(4,12),*range(13,21)]]
class Done(Exception):pass

def trial(connected,diagnostic=False):
    sent=[];expected=[];frames=[];light=[];inputs={};outputs={};actions=[]
    events=[]; touched=set()
    def release_wheel():
        assigned.remove(8)
        assigned.remove(9)
    wheel=Obj(position=0,deinit=release_wheel)
    def key_power():
        assert outputs['ARM_CTL']
        up=next(t for t,k,v in reversed(events) if k=='ARM_CTL' and v)
        assert clock.t-up>=.019
    assigned=set()
    def assign(*p):
        for n in p:
            assert n not in assigned
            assigned.add(n);touched.add(n)
    def rot(a,b,divisor):
        key_power()
        assign(a,b);assert (pin(a),pin(b),divisor)==('RIGHT_A','RIGHT_B',2)
        return wheel
    class IO:
        def __init__(self,n):
            assign(n);self.net=pin(n);self.n=n
        def deinit(self):assigned.remove(self.n)
        def switch_to_output(self,value):
            outputs[self.net]=value
        def switch_to_input(self):
            key_power()
            inputs.setdefault(self.net,not (diagnostic and self.net=="RIGHT_SW"))
        @property
        def value(self):
            return inputs[self.net]
        @value.setter
        def value(self,v):
            if v and self.net=='PANEL_ON':assert outputs['ARM_CTL']
            # The display drains on its own supply while the key supply drops.
            if not v and self.net=='ARM_CTL':assert assigned-{0,1}=={2,3}
            events.append((clock.t,self.net,v))
            outputs[self.net]=v
    def hid(page,usage):return Obj(usage_page=page,usage=usage,send_report=lambda data:sent.append((page,bytes(data))))
    class I2C:
        def __init__(self,scl,sda,frequency):
            assign(scl,sda);self.kind=pin(scl);self.lock=False;self.reg=bytearray(20)
            if self.kind=='RGB_SCL':key_power()
            assert (pin(scl),pin(sda)) in [('SCL','SDA'),('RGB_SCL','RGB_SDA')] and frequency==100000
        def deinit(self):
            assert not self.lock
            start=0 if self.kind=='SCL' else 4
            assigned.remove(start);assigned.remove(start+1)
        def try_lock(self):
            assert not self.lock
            self.lock=True;return True
        def unlock(self):
            assert self.lock
            self.lock=False
        def writeto_then_readfrom(self,a,o,i):
            if a==0x14:
                assert self.lock and self.kind=='RGB_SCL' and o==bytes(1) and len(i)==20
                i[:]=self.reg
                return
            assert self.lock and a==32 and self.kind=='RGB_SCL' and o==bytes(1)
            value=sum(1<<j for j,n in enumerate(pins) if inputs.get(n,True))
            i[:]=bytes((value&255,value>>8))
        def writeto(self,a,data):
            assert self.lock
            if self.kind=='RGB_SCL':
                assert a==0x14
                self.reg[data[0]:data[0]+len(data)-1]=data[1:]
                if data==bytes((0,0)):
                    events.append((clock.t,'standby',True))
                    light.append(bytes(9))  # effective outputs in standby
                if data[0]==11:light.append(bytes(data[1:]))
                return
            assert a==0x3c and outputs['PANEL_ON']
            # Allow U4 to start and the module to finish its own reset after D3.
            enabled_at=next(t for t,k,v in reversed(events) if k=='PANEL_ON' and v)
            assert clock.t-enabled_at>=.199,('transaction during reset',clock.t-enabled_at)
            if not connected:raise OSError('absent')
            if data[0]==64:
                frames.append(bytes(data[1:]))
                events.append((clock.t,'data',bytes(data[1:])))
            else:
                actions.append(bytes(data[1:]))
                events.append((clock.t,'cmd',actions[-1]))
    def lit():
        # Display-on must follow the latest rise of its supply.
        rise=max(t for t,k,v in events if k=='PANEL_ON' and v)
        return outputs['PANEL_ON'] and any(k=='cmd' and v==b'\xaf' and t>rise for t,k,v in events)
    def expect(cmd):
        p,d=controls.report(cmd)
        expected.extend([(p,d),(p,bytes(len(d)))])
    def run():
        for n in range(680):yield
        inputs["RIGHT_SW"]=True
        def press(net,steps=8):
            inputs[net]=False
            for n in range(steps):yield
            inputs[net]=True
            for n in range(8):yield
        yield from press('KEY01',2)
        assert not sent
        for b in range(3):
            yield from press('BANK'+str(b+1))
            for i in range(15):
                expect(profiles[b][i]['send'])
                yield from press(nets[f'SW{i+1}.1'])
                assert sent==([] if diagnostic else expected),(b,i,sent[-2:],expected[-2:])
                for n in range(32):yield
        yield from press('BANK3',275)
        # Simulate an OLED that still ACKs, but silently lost its pump/RAM.
        # A three-second hold of the lit key must not unlock the bank.
        if connected:
            before=len(sent)
            starts=sum(k=='PANEL_ON' and v for _,k,v in events)
            assert b'\xe3' in actions
            yield from press('BANK3',1050)
            for _ in range(800):yield
            assert sum(k=='PANEL_ON' and v for _,k,v in events)==starts+1
            assert len(sent)==before and outputs['PANEL_ON'] and outputs['ARM_CTL']
            assert any(any(f)for f in frames[-32:])
        yield from press('BANK1')
        yield from press('KEY01')
        expect(profiles[2][0]['send'])
        yield from press('BANK3',275)
        yield from press('BANK2')
        yield from press('KEY01')
        expect(profiles[1][0]['send'])
        wheel.position=1;expect('Volume Up');yield
        wheel.position=0;expect('Volume Down');yield
        yield from press('RIGHT_SW');expect('Mute')
        for n in range(46):yield
        clock.t+=61
        for _ in range(100):yield
        # Display idle leaves the key supply up. Host sleep releases both.
        assert not outputs['PANEL_ON'] and outputs['ARM_CTL']
        if not connected:
            fake['supervisor'].runtime.usb_connected=False
            for _ in range(40):yield
            return
        assert actions[-2:]==[b'\xae',b'\x8d\x10']
        # Wake on an already selected bank. Check an ordinary suspend, a short
        # suspend and suspend during startup. No key held on resume may fire.
        yield from press('BANK2')
        for _ in range(675):yield
        assert lit()
        usb=fake['supervisor'].runtime
        for pause in (180,2):
            usb.usb_connected=False
            for _ in range(pause):yield
            assert actions[-2:]==[b'\xae',b'\x8d\x10'] and not any(light[-1])
            if pause==180:
                assert not outputs['PANEL_ON'] and not outputs['ARM_CTL']
                t0=max(t for t,n,v in events if n=='cmd' and v==bytes((0x8d,0x10)))
                t1=max(t for t,n,v in events if n=='PANEL_ON' and not v)
                t2=max(t for t,n,v in events if n=='ARM_CTL' and not v)
                assert .120<=t1-t0<=.125 and 0<=t2-t0<=.005,(t1,t2,t0)
                print('PASS simulated USB suspend. From pump off, key supply off after %.3f ms, display supply off after %.3f ms'%((t2-t0)*1000,(t1-t0)*1000))
            inputs['KEY03']=False
            usb.usb_connected=True
            for _ in range(780):yield
            inputs['KEY03']=True
            for _ in range(10):yield
            assert lit() and any(light[-1])
        usb.usb_connected=False
        for _ in range(18):yield
        usb.usb_connected=True
        for _ in range(24):yield
        usb.usb_connected=False
        for _ in range(18):yield
        assert not outputs['PANEL_ON'] and not outputs['ARM_CTL']
        assert not any(light[-1])
        assert sum(net=='standby' for _,net,_ in events)>=3
        visible_at=on=disabled=reset=enabled=None
        stops=0
        for t,net,v in events:
            if net=='ARM_CTL' and v:reset=t
            if net=='PANEL_ON' and v:
                assert t-reset>=.019
                on=t
                visible_at=None
                clear_bytes=0
            if net=='data':
                if visible_at is None:
                    assert not any(v)
                    clear_bytes+=len(v)
                else:
                    assert t-visible_at>=.120
            if net=='cmd' and v==b'\x8d\x14':
                assert t-on>=.199 and clear_bytes==1024
                enabled=t
            if net=='cmd' and v==b'\xaf':
                assert enabled is not None and t-enabled>=.120
                if visible_at is None:visible_at=t  # later ones are renewals of a lit panel
            if net=='cmd' and v==b'\x8d\x10':disabled=t
            if net=='PANEL_ON' and not v and enabled is not None:
                assert disabled is not None and t-disabled>=.120
                enabled=disabled=None
                stops+=1
        assert stops==5 and enabled is None
        # The settings and picture repeat in service, without a power cycle.
        renewals=[t for t,net,v in events if net=='cmd' and v[:2]==b'\x20\x02' and v[-2:]==b'\x8d\x14']
        assert len(renewals)>1,len(renewals)
        print('PASS 3-second active bank recovery, lock preserved, complete OLED restart, no extra HID. %d screen renewals in service'%len(renewals))
        print('PASS timed USB arm, display supply and reset, OLED shutdown and wake, extended and rapid USB suspend, suspend during startup, held-key suppression, diagnostic',diagnostic)
    clock=Obj(t=864000. if diagnostic else 1.)
    gen=run()
    def sleep(s):
        clock.t+=s
        if s!=.002:
            try:next(gen)
            except StopIteration:raise Done()
    fake=dict(board=Obj(**{'D'+str(i):i for i in range(11)}),digitalio=Obj(DigitalInOut=IO),rotaryio=Obj(IncrementalEncoder=rot),busio=Obj(I2C=I2C),usb_hid=Obj(devices=[hid(1,6),hid(12,1)]),supervisor=Obj(runtime=Obj(usb_connected=True)),time=Obj(monotonic=lambda:clock.t,monotonic_ns=lambda:round(clock.t*1e9),sleep=sleep))
    cwd=Path.cwd()
    try:
        os.chdir(firm)
        with patch.dict(sys.modules,fake):
            try:runpy.run_path('code.py')
            except Done:pass
    finally:os.chdir(cwd)
    assert touched==set(range(11)) and assigned=={2,3} and sent==([] if diagnostic else expected) and len(expected)==100
    assert all(sum(any(v[k:k+3]) for k in (0,3,6))<=1 for v in light)
    for i,c in enumerate(colors):
        assert bytes([0]*3*i+c+[0]*(6-3*i)) in light
    if connected:
        assert b'\x8d\x14' in actions and b'\xaf' in actions and actions[-1]==b'\x8d\x10'
        assert len(frames)>45*32 and any(any(f)for f in frames)
        assert all(len(f)==32 for f in frames)
        assert len(frames)>=32 and all(not any(f) for f in frames[:32])
    else:assert not frames and not outputs['PANEL_ON']
    if diagnostic:
        print('PASS diagnostics with volume knob held at boot. Zero USB HID reports.')
        return
    print('PASS simulated OLED',connected,'| all 45 slots, bank lock, debounce, RGB, encoder, mute, 50 HID actions and releases, idle timeout')
if __name__=='__main__':
    trial(True)
    trial(False)
    trial(True,True)
