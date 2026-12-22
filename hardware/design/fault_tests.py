"""Host-side firmware regression. No USB reports are sent to a real computer."""
from pathlib import Path
from types import SimpleNamespace as NS
from contextlib import redirect_stdout
from unittest.mock import patch
from random import Random
import json,sys,io,os,runpy,argparse,collections
from simulate import firm,pin,pins,profiles,colors
import screen,rgb,controls
class Clock:
    def __init__(self):
        self.t=864000000
    def monotonic_ns(self):return self.t*1000000
    def sleep(self,s):self.t+=round(s*1000)
class Device:
    def __init__(self):self.lock=False
    def try_lock(self):
        assert not self.lock
        self.lock=True
        return True
    def unlock(self):
        assert self.lock
        self.lock=False
def oled_fault(n=None,post=False,delay=None):
    c=Clock()
    writes=blanks=go=shutdown=0
    powered=None
    last_off=enable=disabled=None
    state=(1,'STUDIO')
    start=c.t
    last=[]
    class Enable:
        def __init__(self):self.active=False
        @property
        def value(self):return self.active
        @value.setter
        def value(self,v):
            nonlocal powered,last_off,disabled,enable,blanks
            if not self.active and not v:return  # cancelled before the supply rose
            assert self.active!=v
            if v:
                if last_off is not None:assert c.t-last_off>=120
                powered=c.t
                enable=disabled=None
                blanks=0
            else:
                if enable is not None:
                    assert disabled is not None and c.t-disabled>=120
                powered=None
                last_off=c.t
            self.active=v
    class Bus(Device):
        def deinit(self):assert not self.lock
        def writeto(self,addr,data):
            nonlocal enabled,blanks,go,writes,shutdown,enable,disabled
            assert self.lock and addr==0x3c and powered is not None and c.t-powered>=200
            if data==bytes([0,0xe3]):
                assert enable is not None and go>0
                return  # Probed separately, outside the 133 transition transfers.
            writes+=1
            if n==writes and not post:raise OSError('injected NACK')
            if data[0]==64 and enable is None:
                assert not any(data[1:])
                blanks+=len(data)-1
            if data==bytes([0,0x8d,0x14]):
                assert blanks==1024
                enable=c.t
            if data==bytes([0,0xaf]):
                assert c.t-enable>=120
                go+=1
            if data==bytes([0,0x8d,0x10]):
                if not disabled:disabled=c.t
                shutdown+=1
            if n==writes and post:raise RuntimeError('lost ACK')
    enabled=False
    with patch.object(screen,'time',c),redirect_stdout(io.StringIO()):
        dev=screen.DisplayPower(Enable(),Bus)
        # Stop after a full first frame, or during any requested transition.
        stop=2200 if delay is None else delay
        def move(val,duration):
            for _ in range(duration):
                dev.update(val)
                c.t+=1
        move(state,stop)
        move(None,1 if delay is not None else 400)
        if delay is None:
            assert dev.can_sleep() and powered is None
        # A return from host sleep must not short-circuit the drain delay.
        move(state,2610)
        assert dev.phase=='ready' and dev.visible==state and dev.panel.offset==1024 and go>0
        move(None,500)
        assert dev.can_sleep() and powered is None and not dev.panel
    return writes
def panel_edges():
    # 1 setup, 32 pairs of blank writes, 2 pump/display commands,
    # 32 pairs for the first visible frame, 2 shutdown commands.
    first=1+64+2+64+2
    assert oled_fault()==2*first
    for i in range(1,first+1):
        for sent in (False,True):oled_fault(i,sent)
    print('PASS OLED at all 133 transfer positions, before acceptance and after lost ACK, including sleep.')
    for i in range(0,901):oled_fault(delay=i)
    print('PASS 901 one-millisecond suspend and wake offsets through startup and the first frame.')
def rgb_edges():
    class Bus(Device):
        def __init__(self):
            super().__init__()
            self.saved=bytearray(24)
            self.budget=None
        def writeto_then_readfrom(self,addr,command,buf):
            assert self.lock and addr==0x14 and command==bytes(1) and len(buf)==20
            buf[:]=self.saved[:20]
        def writeto(self,addr,value):
            assert self.lock and addr==0x14
            for k,v in enumerate(value[1:],value[0]):
                if self.budget==0:raise OSError('injected')
                if self.budget is not None:self.budget-=1
                self.saved[k]=v
                assert sum(any(self.saved[j:j+3])for j in (11,14,17,20))<=1
                assert not any(self.saved[20:]) and self.saved[10]==0
    checked=0
    with patch.object(rgb,'time',Clock()):
        for a in range(3):
            for b in range(3):
                if a==b:continue
                for cut in range(19):
                    bus=Bus()
                    leds=rgb.Lamps(bus,colors)
                    assert bus.saved[:3]==b'\x40\x1c\x00'
                    assert bus.saved[7:10]==bytes([255]*3)
                    leds.show(a)
                    bus.budget=cut
                    try:
                        leds.show(b)
                        assert cut==18
                    except OSError:
                        assert cut<18 and not bus.lock
                        bus.budget=None
                        leds=rgb.Lamps(bus,colors)
                        leds.show(b)
                    assert bus.saved[11+3*b:14+3*b]==bytes(colors[b])
                    checked+=1
        for x in ([],[[0,0,0]]*3,[[256,2,3]]*3,[['255',0,1]]*3,[[0,1]]*3):
            try:rgb.Lamps(Bus(),x)
            except ValueError:pass
            else:raise AssertionError(x)
        assert rgb.Lamps(Bus(),[[255]*3]*3).colors==[[128]*3]*3
    print('PASS',checked,'RGB bank-transfer cuts. No two groups enabled, invalid settings rejected, full-white bounded.')
class End(BaseException):pass
def system_test(hours=0,seed=53509):
    rng=Random(seed)
    t=Clock()
    stats=collections.Counter()
    held=set()
    led=bytes(9)
    registers=bytearray(20)
    user=NS(usb_connected=False)
    dial=NS(position=0)
    assigned=set()
    values={}
    failures={}
    lost_bus=False
    latency=0
    fault_time=[]
    suspend=[]
    sent=[]
    start=t.t
    def require_on():
        assert values['ARM_CTL'] and t.t-up>=20
    def trigger(which):
        count=failures.get(which,0)
        if count>0:
            failures[which]-=1
            stats[which]+=1
            raise OSError(which)
    up=down=t.t-10000
    class IO:
        def __init__(self,n):
            assert n not in assigned
            self.n=n
            self.name=pin(n)
            assigned.add(n)
        def switch_to_output(self,value):values[self.name]=value
        def switch_to_input(self):require_on()
        def deinit(self):assigned.remove(self.n)
        @property
        def value(self):return self.name not in held
        @value.setter
        def value(self,v):
            nonlocal up,down,led
            if self.name=='ARM_CTL':
                if v:
                    assert t.t-down>=120 and user.usb_connected
                    up=t.t
                else:
                    assert assigned-{0,1}=={2,3}
                    led=bytes(9)
                    suspend.append(('D2',t.t))
                    stats['off']+=1
                    down=t.t
            if not v and values.get('PANEL_ON') and self.name=='PANEL_ON':suspend.append(('D3',t.t))
            if v and self.name=='PANEL_ON':
                assert t.t-up>=20
                stats['awake']+=1
            values[self.name]=v
    class Bus(Device):
        def __init__(self,a,b,frequency):
            nonlocal up
            super().__init__()
            assert (a,b) in ((5,4),(1,0)) and frequency==100000
            require_on()
            self.pair={a,b}
            self.display=a==1
            if self.display:trigger('oled-init')
            else:trigger('key-init')
            assert not assigned.intersection(self.pair)
            assigned.update(self.pair)
        def deinit(self):
            assert not self.lock and self.pair<=assigned
            assigned.difference_update(self.pair)
        def writeto_then_readfrom(self,addr,command,buf):
            if lost_bus:raise OSError('U3 blocked')
            if addr==0x14:
                assert self.lock and not self.display and command==bytes(1) and len(buf)==20
                trigger('readback')
                buf[:]=registers
                stats['checks']+=1
                return
            assert self.lock and not self.display and addr==0x20 and command==bytes(1)
            trigger('key')
            stats['scans']+=1
            m=sum(1<<i for i,s in enumerate(pins) if s in held)
            buf[:]=int(65535^m).to_bytes(2,'little')
        def writeto(self,addr,data):
            nonlocal led
            assert self.lock and values['PANEL_ON' if self.display else 'ARM_CTL']
            if self.display:
                assert addr==0x3c and values['PANEL_ON']
                if data==b'\x00\xae':
                    trigger('off-lost')
                trigger('oled')
                if data==b'\x00\xaf':stats['lit']+=1
                if data==b'\x00\x8d\x10':suspend.append(('off',t.t))
                if data[0]==64:
                    assert len(data)==33
                    stats['chunks']+=1
                    t.t+=3
            else:
                assert addr==0x14
                t.t+=latency
                trigger('rgb')
                registers[data[0]:data[0]+len(data)-1]=data[1:]
                if data==bytes((0,0)):
                    led=bytes(9)
                    stats['standby']+=1
                if data[0]==11:
                    led=bytes(data[1:])
                    assert len(led)==9 and sum(any(led[i:i+3])for i in range(0,9,3))<=1
                    if any(led) and failures.get('after-color',0):
                        fault_time.append(t.t)
                        trigger('after-color')
                trigger('rgb-lost')
    def wheel(a,b,divisor):
        require_on()
        assert (a,b,divisor)==(9,8,2)
        assert not assigned.intersection({8,9})
        assigned.update({8,9})
        dial.deinit=lambda: assigned.difference_update({8,9})
        return dial
    shortcuts=[{controls.report(r["send"]) for r in rows} for rows in profiles]
    pending=None
    def hid(page,usage):
        def send(data):
            nonlocal pending
            assert user.usb_connected and len(data)==(8 if page==1 else 2)
            if any(data):
                assert pending is None
                if page==1 or bytes(data) not in (b'\xe2\0',b'\xe9\0',b'\xea\0'):
                    assert registers[11:]==led
                    active=[i for i in range(3) if any(led[3*i:3*i+3])]
                    assert len(active)==1 and registers[0]&0x40
                    assert (page,bytes(data)) in shortcuts[active[0]],(active,data)
                trigger('down-before')
                pending=(page,t.t)
                sent.append((page,bytes(data)))
                stats['down']+=1
                trigger('down-after')
            else:
                trigger('release-before')
                if pending is not None:
                    assert pending[0]==page
                    pending=None
                    stats['up']+=1
                trigger('release-after')
        return NS(usage_page=page,usage=usage,send_report=send)
    def step(ms):
        end=t.t+ms
        while t.t<end:yield
    def press(names):
        held.update(names)
        yield from step(30)
        held.difference_update(names)
        yield from step(150)
    def schedule():
        nonlocal lost_bus,latency,led
        for _ in range(5):
            assert not values['ARM_CTL'] and assigned=={2,3}
            yield
        held.add('KEY03')
        failures['key-init']=2
        failures['key']=2
        failures['rgb']=1
        failures['oled-init']=1
        user.usb_connected=True
        yield from step(6200)
        assert not sent and any(led) and stats['chunks']>=64
        held.clear()
        yield from step(40)
        for key in ('down-before','down-after','release-before','release-after'):
            failures[key]=1
            before=len(sent)
            yield from press(('KEY01',))
            assert pending is None and len(sent)-before==int(key!='down-before')
        # A failed release can outlive suspend, but a queued second press may not.
        failures['release-before']=8
        before=len(sent)
        held.update(('KEY01','KEY02'))
        yield from step(50)
        assert len(sent)==before+1 and pending
        user.usb_connected=False
        yield from step(750)
        assert not values['ARM_CTL'] and not any(led)
        failures['release-before']=0
        user.usb_connected=True
        yield from step(2800)
        assert not pending and len(sent)==before+1 and any(led)
        held.clear()
        yield from step(80)
        # Simultaneous bank and key select the new profile.
        yield from press(('BANK2','KEY01'))
        assert sent[-1]==controls.report(profiles[1][0]['send'])
        # Simulate NACKs throughout the change from Edit to Stream. No old
        # or new key may fire while uncertain, including simultaneous presses.
        for fault in ('rgb','rgb-lost','readback'):
            before=len(sent)
            failures[fault]=25
            yield from press(('BANK1','KEY01'))
            yield from press(('KEY01',))
            yield from step(1000)
            yield from press(('KEY01',))
            assert len(sent)==before
            failures.clear()
            yield from step(700)
            assert any(led[3:6]) and len(sent)==before
            yield from press(('KEY01',))
            assert len(sent)==before+1 and sent[-1]==controls.report(profiles[1][0]['send'])
        # An acknowledged device can silently reset or corrupt a channel.
        # Interlock each key on the actual registers, not the cached selection.
        for reg in (0,1,2,7,8,9,*range(11,20)):
            before=len(sent)
            registers[reg]^={0:64,1:8}.get(reg,1)
            yield from press(('KEY01',))
            yield from step(700)
            assert len(sent)==before and any(led[3:6])
        # Both direct switches can request a restart while U3 is inaccessible.
        for button in ('BANK1','BANK2'):
            before=len(sent)
            awake=stats['awake']
            lost_bus=True
            yield from step(160)
            held.add(button)
            yield from step(3100)
            held.clear()
            yield from step(2900)
            assert stats['awake']==awake+1 and len(sent)==before
            lost_bus=False
            yield from step(700)
        # Standby may fail slowly. Start OLED drain before this bus attempt.
        suspend.clear()
        latency=40
        failures['rgb']=2
        user.usb_connected=False
        yield from step(400)
        assert [x[0] for x in suspend]==['off','D2','D3'],suspend
        first,logic,bias=(x[1] for x in suspend)
        assert logic-first<=41 and 120<=bias-first<=161,suspend
        failures.clear()
        latency=0
        user.usb_connected=True
        yield from step(3000)
        # The device accepts the NEW bank, but its acknowledgement is lost.
        # A trailing press cannot cross the point where the old bank is relit.
        for offset in (11,6,1,0):
            before=len(sent)
            failures['after-color']=1
            yield from press(('BANK1',))
            assert any(led[:3]) and len(fault_time)
            yield from step(fault_time[-1]+500-offset-t.t)
            held.add('KEY05')
            yield from step(90)
            assert any(led[3:6]) and len(sent)==before,(offset,led)
            held.clear()
            yield from step(90)
            yield from press(('KEY05',))
            assert len(sent)==before+1 and sent[-1]==controls.report(profiles[1][4]['send'])
        # Repeat in Stream, dropping a second queued macro even for consumer
        # controls after a silent LP5009 reset or silent change to bank 2.
        yield from press(('BANK1',))
        for second in ('KEY05','KEY11'):
            for corrupt in (0,1):
                before=len(sent)
                held.update(('KEY01',second))
                for _ in range(16):
                    yield
                    if pending is not None:break
                assert pending and len(sent)==before+1
                held.clear()
                led=bytes(3)+bytes(colors[1])+bytes(3) if corrupt else bytes(9)
                registers[11:]=led
                yield from step(800)
                assert not pending and len(sent)==before+1 and any(led[:3])
        # Exactly three seconds from sampled down to up. Restore OLED once
        # on release without locking, and never trigger on held-across-wake.
        for name in ('BANK1','BANK2'):
            yield from press((name,))
            yield from step(300)
            awake=stats['awake']
            held.add(name)
            yield from step(3000)
            held.clear()
            yield from step(2800)
            assert stats['awake']==awake+1
            failures['off-lost']=2
            suspend.clear()
            held.add(name)
            user.usb_connected=False
            yield from step(600)
            assert failures['off-lost']==0
            assert [k for k,_ in suspend]==['off','off','D2','D3'],suspend
            assert suspend[3][1]-suspend[1][1]>=120
            user.usb_connected=True
            yield from step(4000)
            held.clear()
            yield from step(2900)
            assert stats['awake']==awake+2
        # More dial changes than queue capacity: bound backlog and drop stale commands.
        before=len(sent)
        for _ in range(90):
            dial.position+=8
            yield
        yield from step(1000)
        assert not pending and 0<len(sent)-before<360
        last=len(sent)
        yield from step(950)
        assert len(sent)==last
        failures['oled']=1
        yield from press(('KEY02',))
        yield from step(6500)
        assert values['PANEL_ON'] and stats['oled']==1
        # Deterministic workload, with an imaginary clock, starting ten days after boot.
        end=t.t+round(hours*3600000)
        while t.t<end:
            q=rng.randrange(100)
            if q<5:
                user.usb_connected=False
                yield from step(rng.randrange(1,900))
                user.usb_connected=True
            elif q<15:
                failures[rng.choice(['key','rgb','oled','down-before','down-after','release-before','readback','rgb-lost'])]=rng.randrange(1,4)
            elif q<40:
                dial.position+=rng.choice((-3,-1,1,1,2,4))
            elif q<50:
                yield from press(('BANK'+str(rng.randint(1,3)),))
            elif q<80:
                yield from press(('KEY%02d'%rng.randint(1,15),))
            else:
                yield from step(rng.randrange(15,800))
            yield from step(rng.randrange(10,150))
            if len(sent)>2000:sent.clear()
        failures.clear()
        held.clear()
        user.usb_connected=True
        yield from step(1200)
        user.usb_connected=False
        yield from step(1500)
        assert assigned=={2,3} and not values['PANEL_ON'] and not values['ARM_CTL']
        assert not pending and stats['down']==stats['up']
    gen=schedule()
    def sleep(s):
        t.t+=round(s*1000)
        if s!=.002:
            try:next(gen)
            except StopIteration:raise End()
    t.sleep=sleep
    devices=[hid(1,6),hid(12,1)]
    fake=dict(board=NS(**{'D'+str(i):i for i in range(11)}),digitalio=NS(DigitalInOut=IO),rotaryio=NS(IncrementalEncoder=wheel),busio=NS(I2C=Bus),usb_hid=NS(devices=devices),supervisor=NS(runtime=user),time=t)
    old=Path.cwd()
    try:
        os.chdir(firm)
        with patch.dict(sys.modules,fake),patch.object(screen,'time',t),patch.object(rgb,'time',t),open(os.devnull,'w') as sink,redirect_stdout(sink):
            try:runpy.run_path('code.py')
            except End:pass
    finally:os.chdir(old)
    print('PASS retry edge holds, dispatch recheck for queued keyboard and media, direct hold timing, held resume and double shutdown NACK.')
    assert stats['lit']>stats['awake']/2
    print('PASS RGB interlock on NACK, lost ACK and corrupt registers. Direct OLED restart during U3 failure. Slow standby within drain.')
    print('PASS HID loss and release retries, unplug with queued chord, simultaneous bank+key, stuck inputs, expander and OLED recovery, high-rate encoder.')
    print('Virtual elapsed %.2f hours.'%((t.t-start)/3600000),'Seed',seed,dict(stats))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--hours',type=float,default=0)
    p.add_argument('--seed',type=int,default=53509)
    p.add_argument('--system-only',action='store_true')
    args=p.parse_args()
    if not args.system_only:
        rgb_edges()
        panel_edges()
    system_test(args.hours,args.seed)
