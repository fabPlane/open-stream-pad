"""Exercise silent OLED resets and cut the bus at different screen states. No hardware I/O."""
from unittest.mock import patch
from contextlib import redirect_stdout
from types import SimpleNamespace
from fault_tests import Clock,Device
import io,screen
class Glass(Device):
    def __init__(self,c):
        super().__init__()
        self.c=c
        self.power=SimpleNamespace(value=False)
        self.awake=False
        self.until=0
        self.reset()
        self.frame=bytearray(1024)
        self.pings=[]
        self.ok=0
        self.misses=0
        self.last=0
        self.last_disable=None
    def reset(self,ms=0):
        # Forget hardware setup while the XIAO's DisplayPower remains intact.
        self.program=False
        self.converter=None
        self.awake=False
        self.until=self.c.t+ms
        self.address=0
    def deinit(self):
        assert not self.lock
    def writeto(self,a,data):
        assert self.power.value and self.lock and a==0x3c
        if self.c.t<self.until:
            self.misses+=1
            raise OSError('supervisor holds display')
        if data[0]==64:
            self.frame[self.address:self.address+32]=data[1:]
        elif data[1]==0xe3:
            self.pings.append(self.c.t)
        elif data[1]==0xae:
            self.awake=False
            if len(data)>3:
                self.program=True
                self.frame[:]=bytes([255])*1024
        elif 0xb0<=data[1]<=0xb7:
            self.address=128*(data[1]-0xb0)+data[2]+16*(data[3]&15)
        elif data[1]==0x8d:
            if data[2]==0x14:
                if self.program:
                    assert not any(self.frame)
                    self.converter=self.c.t
            else:
                self.converter=None
                self.last_disable=self.c.t
        elif data[1]==0xaf:
            if self.program and self.converter is not None:
                assert self.c.t-self.converter>=120
                self.awake=True
                self.ok+=1
        else:raise AssertionError(data)
def scenario(offset,blind=False,interval=3):
    clock=Clock()
    glass=Glass(clock)
    p=screen.DisplayPower(glass.power,lambda:glass)
    first=(0,'STREAM')
    second=(1,'EDIT')
    def run(state,total):
        end=clock.t+total
        while clock.t<end:
            p.update(state)
            clock.t+=interval
    with patch.object(screen,'time',clock),redirect_stdout(io.StringIO()):
        run(first,2460+offset)
        assert glass.awake and len(glass.pings)>1
        assert max(y-x for x,y in zip(glass.pings,glass.pings[1:]))<=80+interval
        glass.reset(0 if blind else 180)
        # Simulate an unchanged frame at the instant of the dip.
        run(first,210)
        if blind:
            run(second,570)
            assert not glass.awake and glass.misses==0 and p.visible==second
            p.restart() # button path tested through code.py in simulate.py
            run(second,3000)
        else:
            assert glass.misses and not glass.awake
            run(second,6320)
        assert glass.ok==2 and glass.awake and p.visible==second
        assert glass.frame==p.panel.buf[1:] and any(glass.frame)
        run(None,700)
        assert p.can_sleep() and not glass.power.value and not glass.awake
if __name__=='__main__':
    for dt in (1,3,7,10):
        for offset in range(100):
            for silent in (False,True):
                scenario(offset,silent,dt)
    print('PASS 400 resets with a 180 ms NACK window and 400 silent resets with deliberate screen restart.')
    print('Verified pump sequencing and all 1024 bytes returned. An ACK cannot prove the panel is lit.')
