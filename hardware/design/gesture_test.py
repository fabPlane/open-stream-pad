"""Sample physical press windows across bus transactions, allowing fractional scan times."""
from contextlib import redirect_stdout
from unittest.mock import patch
from types import SimpleNamespace as NS
import runpy,io,sys,os,math
from pathlib import Path
from simulate import firm
import rgb,screen
class Done(BaseException):pass

def trial(index,start,duration,locked,delay,offset,bounce=False):
    # Time in microseconds. The inputs can change DURING an expander read.
    us=offset
    edge=start*1000
    last=edge+duration*1000
    detector=[]
    regs=bytearray(20)
    sent=[]
    awake=[]
    def held(button):
        if button!=index:return False
        return ((index>0 and 680000<=us<800000) or
            (locked and 1000000<=us<1850000) or edge<=us<last or
            (bounce and last+5000<=us<last+11000))
    class Pin:
        def __init__(self,n):self.n=n
        def switch_to_input(self):pass
        def switch_to_output(self,value):self.out=value
        @property
        def value(self):
            if self.n in (2,3):return self.out
            return self.n==10 or not held(0 if self.n==7 else 1)
        @value.setter
        def value(self,x):
            if self.n==3 and x and not self.out:awake.append(us)  # display supply turned on
            self.out=x
    class Bus:
        def __init__(self,scl,sda,frequency):self.locked=False
        def try_lock(self):
            assert not self.locked
            self.locked=True
            return True
        def unlock(self):self.locked=False
        def deinit(self):assert not self.locked
        def writeto_then_readfrom(self,a,data,buf):
            nonlocal us
            if a==0x14:buf[:]=regs
            else:
                assert a==0x20
                us+=delay
                buf[:]=bytes((254 if held(2) else 255,255))
        def writeto(self,a,data):
            if a==0x14:regs[data[0]:data[0]+len(data)-1]=data[1:]
    def sleep(seconds):
        nonlocal us
        us+=round(seconds*1e6)
        if us>=last+2700000:
            g=sys._getframe(1).f_globals
            if 'pad' in g:
                detector.append((g['pad'].bank,g['pad'].locked))
                raise Done()
    time=NS(monotonic_ns=lambda:us*1000,sleep=sleep)
    hid=NS(devices=[NS(usage_page=a,usage=b,send_report=sent.append) for a,b in [(1,6),(12,1)]])
    env=dict(time=time,supervisor=NS(runtime=NS(usb_connected=True)),usb_hid=hid,
        board=NS(**{'D'+str(i):i for i in range(11)}),digitalio=NS(DigitalInOut=Pin),
        busio=NS(I2C=Bus),rotaryio=NS(IncrementalEncoder=lambda *a,**k:NS(position=0)))
    wd=Path.cwd()
    try:
        os.chdir(firm)
        with patch.dict(sys.modules,env),patch.object(screen,'time',time),patch.object(rgb,'time',time),redirect_stdout(io.StringIO()):
            try:runpy.run_path('code.py')
            except Done:pass
    finally:os.chdir(wd)
    expected=(index,not locked if duration==850 else locked)
    assert not sent and detector==[expected] and len(awake)==(2 if duration==3000 else 1),(index,start,duration,locked,delay,offset,bounce,sent,awake,detector,expected)

if __name__=='__main__':
    count=0
    for index in (0,1,2):
        for locked in (False,True):
            for ms in (2500,2501,2502,2504):
                for period in (500,0,1075,2173):
                    for length in (3000,850,100,2700):
                        for bounce in (False,True):
                            trial(index,ms,length,locked,period,801,bounce)
                            count+=1
    print('PASS',count,'timed button cases. All banks, locked and unlocked, 0.801 ms start offset.')
    print('Injected 0, 0.500, 1.075 and 2.173 ms expander transactions. Short tap, lock, no-op and refresh, with and without release bounce.')
