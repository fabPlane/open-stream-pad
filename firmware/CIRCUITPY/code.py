"""Open Stream Pad Value 07. CircuitPython 10.3.1, stock keyboard and consumer HID."""
import time
import json
import board
import digitalio
import busio
import usb_hid
import supervisor
from controls import Controls
import rotaryio
from rgb import Lamps
from screen import DisplayPower

devices = {d.usage_page:d for d in usb_hid.devices
           if (d.usage_page,d.usage) in ((1,6),(12,1))}
def millis():
    # Avoid the loss of subsecond resolution in CircuitPython floating-point
    # monotonic() after a long streaming session. The XIAO build includes MPZ.
    return time.monotonic_ns() // 1000000


class HidOutput:
    """Nonblocking hold timing. Releases take priority and survive a failed transfer."""
    def __init__(self):
        self.waiting=[]
        self.release=None
        self.deadline=0
        self.dropped=0

    def cancel(self):
        # Never replay queued commands after a suspend, transfer fault or power loss.
        self.waiting.clear()
        if self.release is None:
            self.deadline=0

    def emit(self,page,data,bank=None):
        if test_only is not False or not supervisor.runtime.usb_connected:
            return
        if len(self.waiting)>=24:
            self.dropped+=1
            return
        self.waiting.append((page,data,millis(),bank))

    def service(self,now):
        if not supervisor.runtime.usb_connected:
            self.cancel()
            return
        if self.release is not None:
            if now<self.deadline:
                return
            page,data=self.release
            devices[page].send_report(data)
            if supervisor.runtime.usb_connected:
                self.release=None
            return
        while self.waiting:
            page,data,when,bank=self.waiting.pop(0)
            if now-when>500:
                self.dropped+=1
                continue
            if bank is not None:
                # Each queued macro, including consumer keys, must still
                # match the bank at send time. Never gate a key-up report.
                if bank!=pad.bank or lights is None or lights.active!=bank:
                    self.cancel()
                    return
                lights.verify()
                if not supervisor.runtime.usb_connected or millis()-when>500:
                    self.cancel()
                    return
            # If the host accepted the down event but the transport returned
            # an error, retry only the release. Never repeat a shortcut.
            self.release=(page,bytes(len(data)))
            self.deadline=0
            devices[page].send_report(data)
            self.deadline=millis()+12
            return


hid=HidOutput()
with open('banks.json') as f:
    pad = Controls(json.load(f), hid.emit, lambda page,data:hid.emit(page,data,pad.bank))

# TCA9555 P00 = bank 3, P01..P17 = key numbers in physical pad order.
ORDER=(1,2,6,11,12,7,13,14,15,10,9,8,5,4,3)
def output(pin):
    item=digitalio.DigitalInOut(pin)
    item.switch_to_output(value=False)
    return item

def switch(pin):
    item=digitalio.DigitalInOut(pin)
    item.switch_to_input()  # external pull-ups
    return item

arm=output(board.D2)
power=output(board.D3)
# U12 supplies the direct switch pull-ups, I2C pull-ups and the TCA9555.
# Leave the Nordic internal pull-ups disabled until KEY_3V is stable.
test_only=None
keys=wheel=local=None
rail_ready=0
wake_after=0
retry_input=0
data=bytearray(2)
def read_inputs():
    if not keys.try_lock():
        raise OSError('Key bus busy')
    try:
        keys.writeto_then_readfrom(0x20,b'\x00',data)
    finally:
        keys.unlock()
    value=(data[0]|data[1]<<8)^65535
    return value|direct_bits|(0 if local[2].value else 1<<18)

# Keep both power branches off until the host is configured and awake.
display=DisplayPower(power,lambda: busio.I2C(board.D1,board.D0,frequency=100000))
def release_inputs():
    global keys,wheel,local,lights,last_light,direct_start,direct_end
    # Both hardware I2C and rotaryio configure internal pull-ups on nRF52840.
    # Release them before U12 disconnects and discharges the key supply.
    if keys is not None:
        try:
            Lamps.standby(keys)
        except (OSError,RuntimeError):
            # U12 still pulls EN down when D2 falls. Do not block USB sleep.
            pass

    direct_start=[-1,-1]
    direct_end=[None,None]
    lights=last_light=None
    if keys is not None:
        keys.deinit()
        keys=None
    if wheel is not None:
        wheel.deinit()
        wheel=None
    if local is not None:
        for pin in local:
            pin.deinit()
        local=None

# D7 and D6 remain readable during a shared key-bus fault. A long
# hold and release of either can restart a blank OLED without U2 or U3.
# A negative start disarms a switch held at boot or across suspend.
# Record the first down and first up sample, then debounce the release.
direct_start=[-1,-1]
direct_end=[None,None]
def finish_hold(i,duration,now,certain):
    global hold
    # One decision per release. Allow 50 ms of scan jitter when a user
    # holds for three seconds. A refresh can never also change the lock.
    tracked=hold is not None and hold[0]==i
    if duration>=2950:
        refresh()
    elif tracked and 750<=duration<2500 and hold[2] and pad.bank==i and certain:
        pad.guard(now)
    if tracked:
        hold=None

def poll_modes(now):
    # Sample both local inputs once, before any expander transfer. Share
    # that value with the key debounce loop, even if U3 is slow.
    bits=0
    for i in range(2):
        if not local[i].value:
            bits|=1<<(16+i)
            if direct_start[i] is None:
                direct_start[i]=now
            direct_end[i]=None
        elif direct_start[i] is not None:
            if direct_end[i] is None:
                direct_end[i]=now
            if now-direct_end[i]>=12:
                if direct_start[i]>=0:
                    finish_hold(i,direct_end[i]-direct_start[i],now,lights is not None)
                direct_start[i]=None
                direct_end[i]=None
    return bits

def refresh():
    global idle
    display.restart()
    idle=millis()+60000
    pad.message('REFRESH',millis())

def indicate(index,dim,now,check=False):
    global lights,colors,last_light,retry_light,verify_at
    if colors is None:
        return False
    same=last_light==(index,dim) and lights is not None
    if same and not check and now<verify_at:
        return True
    if lights is None and now<retry_light:
        return False
    try:
        if lights is None:
            lights=Lamps(keys,colors)
        if same:
            lights.verify()
        else:
            lights.show(index,dim)
        verify_at=now+1000
        last_light=(index,dim)
        return True
    except (TypeError,ValueError) as err:
        colors=None
        print('Check colors.json',err)
    except (OSError,RuntimeError):
        print('Bank lights unavailable')
    # A partially accepted burst may leave the OLD or NEW light on.
    # Never dispatch an action or retry a stale key against that indicator.
    hid.cancel()
    lights=last_light=None
    retry_light=millis()+500
    pad.message('RGB ERROR',now)
    return False

lights=None
colors=None
retry_light=0
verify_at=0
try:
    with open('colors.json') as f:
        colors=json.load(f)
except (OSError,ValueError) as err:
    print('Check colors.json',err)
stable=None
last=0
since=[0]*19
hold=None
inhibit=0
last_light=None
armed=False
position=0
idle=0
while True:
    now=millis()
    if not supervisor.runtime.usb_connected:
        hid.cancel()
        stable=hold=None
        # Start the OLED drain interval before a potentially slow U2 write.
        display.update(None)
        if armed:
            release_inputs()
            # The display has its own supply, so the key supply can drop at once.
            arm.value=False
            armed=False
            # Allow U12 QOD to discharge KEY_3V before a new power cycle.
            wake_after=millis()+121
        # Keep serving the display until D3 is low, and stop at its deadline.
        if display.can_sleep():
            time.sleep(.1)
        else:
            remaining=display.deadline-millis()
            time.sleep(max(1,min(20,remaining))/1000)
        continue
    if not armed:
        if now<wake_after:
            time.sleep(.01)
            continue
        arm.value=True
        armed=True
        rail_ready=millis()+21
        retry_input=0
        # Let the key supply and the display settle before the bank lights start.
        retry_light=millis()+550
    if local is not None:
        direct_bits=poll_modes(now)
    if now<retry_input:
        # Do not let a failed expander stall an in-progress display restart.
        display.update(pad.display(now) if now<idle else None)
        time.sleep(.003)
        continue
    if now<rail_ready:
        time.sleep(.003)
        continue
    try:
        if hid.release is not None:
            hid.service(now)
        if local is None:
            local=(switch(board.D7),switch(board.D6),switch(board.D10))
            direct_bits=poll_modes(now)
            if test_only is None:
                test_only=not local[2].value or 1 not in devices or 12 not in devices
                if test_only:
                    print('TEST MODE. No keyboard or volume reports until reboot.')
                    pad.message('TEST MODE',now)
            idle=now+60000
        if wheel is None:
            wheel=rotaryio.IncrementalEncoder(board.D9,board.D8,divisor=2)
            position=wheel.position
        if keys is None:
            keys=busio.I2C(board.D5,board.D4,frequency=100000)
        raw=read_inputs()
        if stable is None:
            stable=last=raw
            inhibit=raw&0x3ffff
        pressed=released=0
        changes=(raw^last)|(raw^stable)
        if changes:
            for i in range(19):
                mask=1<<i
                if (raw^last)&mask:
                    since[i]=now
                elif (raw^stable)&mask and now-since[i]>=12:
                    stable^=mask
                    if raw&mask:
                        pressed|=mask
                    else:
                        released|=mask
            last=raw
        if pressed:
            idle=now+60000
        # Confirm the RGB write before committing a new mapping. If an ACK
        # is lost, keep the old mapping and inhibit macros until it is restored.
        dim=(now>=idle) != (pad.locked and now%1600<160)
        # Latch the first sample, not just the end of debounce. A key
        # already down when a retry succeeds must be released before use.
        if lights is None or last_light is None:
            inhibit|=raw&0x3ffff
        if inhibit:
            for j in range(18):
                mask=1<<j
                if inhibit&mask and not (raw|stable)&mask and now-since[j]>=12:
                    inhibit&=~mask
        certain=indicate(pad.bank,dim,now,pressed&0xfffe)
        for i,bit in enumerate((16,17,0)):
            if pressed&(1<<bit) and not inhibit&(1<<bit):
                active=(pad.bank==i)
                if certain and not active and not pad.locked:
                    hid.cancel()
                    certain=indicate(i,False,now)
                if certain:
                    pad.select(i,now)
                elif now>=rail_ready+530:
                    pad.message('RGB ERROR',now)
                hold=(i,now,active)
            # The direct switches already classified their release above.
            if i==2 and released&1 and hold and hold[0]==2:
                finish_hold(i,now-hold[1],now,certain)
        if not certain:
            inhibit|=raw&0x3ffff
        for i,key in enumerate(ORDER):
            if pressed&(2<<i):
                if test_only:
                    pad.message('KEY %02d' % key,now)
                    print('Bank',pad.bank+1,'key',key)
                else:
                    if certain and not inhibit&(2<<i):
                        pad.press(key-1,now)
                    else:
                        pad.message('RGB ERROR' if now>=rail_ready+530 else 'WAIT',now)
        if pressed&(1<<18):
            pad.volume(0,True,now)
        current=wheel.position
        delta=current-position
        position=current
        if delta:
            pad.volume(delta,False,now)
            idle=now+60000
        if hid.release is None:
            hid.service(millis())
    except (OSError,RuntimeError) as err:
        hid.cancel()
        stable=hold=None
        if wheel is not None:
            position=wheel.position
        if hid.release is not None and supervisor.runtime.usb_connected:
            try:
                hid.service(millis())
            except (OSError,RuntimeError):
                pass
        print('Check USB or key bus',err)
        # Recover bus initialization and transfer failures without replaying
        # a button held during recovery. Keep servicing OLED shutdown and USB.
        if keys is not None:
            keys.deinit()
            keys=lights=last_light=None
        retry_input=millis()+50
    state=None
    if supervisor.runtime.usb_connected and now<idle:
        state=(pad.bank,'TEST MODE') if test_only and now>=pad.until else pad.display(now)
    display.update(state)
    time.sleep(.003)
