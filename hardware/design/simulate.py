"""Exercise the production code.py on the host using the saved Fabdesk pin assignments."""
import json,sys,os,runpy
from types import SimpleNamespace as Obj
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
firm=root.parent/'firmware/CIRCUITPY'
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
    wheel=Obj(position=0)
    assigned=set()
    def assign(*p):
        for n in p:
            assert n not in assigned
            assigned.add(n);touched.add(n)
    def rot(a,b,divisor):
        assign(a,b);assert (pin(a),pin(b),divisor)==('RIGHT_A','RIGHT_B',2)
        return wheel
    class IO:
        def __init__(self,n):
            assign(n);self.net=pin(n)
        def switch_to_output(self,value):
            outputs[self.net]=value
        def switch_to_input(self):
            inputs[self.net]=not (diagnostic and self.net=="RIGHT_SW")
        @property
        def value(self):
            return inputs[self.net]
        @value.setter
        def value(self,v):
            if v and self.net=='PANEL_ON':assert outputs['RST_CTL']
            events.append((clock.t,self.net,v))
            outputs[self.net]=v
    def hid(page,usage):return Obj(usage_page=page,usage=usage,send_report=lambda data:sent.append((page,bytes(data))))
    class I2C:
        def __init__(self,scl,sda,frequency):
            assign(scl,sda);self.kind=pin(scl);self.lock=False
            assert (pin(scl),pin(sda)) in [('SCL','SDA'),('RGB_SCL','RGB_SDA')] and frequency==100000
        def deinit(self):
            assert self.kind=='SCL' and not self.lock
            assigned.remove(0);assigned.remove(1)
        def try_lock(self):
            assert not self.lock
            self.lock=True;return True
        def unlock(self):
            assert self.lock
            self.lock=False
        def writeto_then_readfrom(self,a,o,i):
            assert self.lock and a==32 and self.kind=='RGB_SCL' and o==bytes(1)
            value=sum(1<<j for j,n in enumerate(pins) if inputs.get(n,True))
            i[:]=bytes((value&255,value>>8))
        def writeto(self,a,data):
            assert self.lock
            if self.kind=='RGB_SCL':
                assert a==0x14
                if data[0]==11:light.append(bytes(data[1:]))
                return
            assert a==0x3c and outputs['PANEL_ON'] and outputs['RST_CTL']
            if not connected:raise OSError('absent')
            if data[0]==64:frames.append(bytes(data[1:]))
            else:
                actions.append(bytes(data[1:]))
                events.append((clock.t,'cmd',actions[-1]))
    def expect(cmd):
        p,d=controls.report(cmd)
        expected.extend([(p,d),(p,bytes(len(d)))])
    def run():
        inputs["RIGHT_SW"]=True
        for n in range(170):yield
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
        for _ in range(55):yield
        assert not outputs['PANEL_ON'] and not outputs['RST_CTL']
        if not connected:return
        assert actions[-2:]==[b'\xae',b'\x8d\x10']
        # Wake on an already selected bank. Check an ordinary suspend, a short
        # suspend and suspend during startup. No key held on resume may fire.
        yield from press('BANK2')
        for _ in range(220):yield
        assert actions[-1]==b'\xaf' and outputs['PANEL_ON']
        usb=fake['supervisor'].runtime
        for pause in (180,2):
            usb.usb_connected=False
            for _ in range(pause):yield
            assert actions[-2:]==[b'\xae',b'\x8d\x10'] and not any(light[-1])
            if pause==180:
                assert not outputs['PANEL_ON'] and not outputs['RST_CTL']
            inputs['KEY03']=False
            usb.usb_connected=True
            for _ in range(250):yield
            inputs['KEY03']=True
            for _ in range(10):yield
            assert actions[-1]==b'\xaf' and outputs['PANEL_ON'] and any(light[-1])
        usb.usb_connected=False
        for _ in range(18):yield
        usb.usb_connected=True
        for _ in range(24):yield
        usb.usb_connected=False
        for _ in range(18):yield
        assert not outputs['PANEL_ON'] and not outputs['RST_CTL']
        assert not any(light[-1])
        on=disabled=reset=enabled=None
        stops=0
        for t,net,v in events:
            if net=='RST_CTL' and v:reset=t
            if net=='PANEL_ON' and v:
                assert t-reset>=.049
                on=t
            if net=='cmd' and v==b'\x8d\x14':
                assert t-on>=.119
                enabled=t
            if net=='cmd' and v==b'\xaf':
                assert enabled is not None and t-enabled>=.119
            if net=='cmd' and v==b'\x8d\x10':disabled=t
            if net=='PANEL_ON' and not v and enabled is not None:
                assert disabled is not None and t-disabled>=.119
                enabled=disabled=None
                stops+=1
        assert stops==4 and enabled is None
        print('PASS timed OLED shutdown and wake, extended and rapid USB suspend, suspend during startup, held-key suppression, diagnostic',diagnostic)
    clock=Obj(t=1.)
    gen=run()
    def sleep(s):
        clock.t+=s
        if s in (.003,.02):
            try:next(gen)
            except StopIteration:raise Done()
    fake=dict(board=Obj(**{'D'+str(i):i for i in range(11)}),digitalio=Obj(DigitalInOut=IO),rotaryio=Obj(IncrementalEncoder=rot),busio=Obj(I2C=I2C),usb_hid=Obj(devices=[hid(1,6),hid(12,1)]),supervisor=Obj(runtime=Obj(usb_connected=True)),time=Obj(monotonic=lambda:clock.t,sleep=sleep))
    cwd=Path.cwd()
    try:
        os.chdir(firm)
        with patch.dict(sys.modules,fake):
            try:runpy.run_path('code.py')
            except Done:pass
    finally:os.chdir(cwd)
    assert touched==set(range(11)) and assigned==set(range(2,11)) and sent==([] if diagnostic else expected) and len(expected)==100
    assert all(sum(any(v[k:k+3]) for k in (0,3,6,9))<=1 for v in light)
    for i,c in enumerate(colors):
        assert bytes([0]*3*i+c+[0]*(9-3*i)) in light
    if connected:
        assert b'\x8d\x14' in actions and b'\xaf' in actions and actions[-1]==b'\x8d\x10'
        assert len(frames)>45*32 and any(any(f)for f in frames)
        assert [len(f)for f in frames[:8]]==[128]*8
    else:assert not frames and not outputs['PANEL_ON']
    if diagnostic:
        print('PASS diagnostics with volume knob held at boot. Zero USB HID reports.')
        return
    print('PASS simulated OLED',connected,'| all 45 slots, bank lock, debounce, RGB, encoder, mute, 50 HID actions and releases, idle timeout')
trial(True)
trial(False)
trial(True,True)
