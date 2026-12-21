"""Open Stream Pad Direct. CircuitPython 10.3.1, stock keyboard and consumer HID."""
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
pending = {}


def release():
    for page in tuple(pending):
        devices[page].send_report(pending[page])
        del pending[page]


def emit(page, data):
    if test_only or not supervisor.runtime.usb_connected:
        return
    release()
    pending[page] = bytes(len(data))
    try:
        devices[page].send_report(data)
        time.sleep(.012)
    finally:
        release()


with open('banks.json') as f:
    pad = Controls(json.load(f), emit)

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

reset=output(board.D2)
power=output(board.D3)
local=(switch(board.D7),switch(board.D6),switch(board.D10))
# Hold the dial while connecting USB to test assembled hardware without PC actions.
test_only=not local[2].value
if test_only:
    print('TEST MODE. No keyboard or volume reports until reboot.')
    pad.message('TEST MODE',time.monotonic())
wheel=rotaryio.IncrementalEncoder(board.D9,board.D8,divisor=2)
keys=busio.I2C(board.D5,board.D4,frequency=100000)
data=bytearray(2)
def read_inputs():
    if not keys.try_lock():
        raise OSError('Key bus busy')
    try:
        keys.writeto_then_readfrom(0x20,b'\x00',data)
    finally:
        keys.unlock()
    value=(data[0]|data[1]<<8)^65535
    for i,pin in enumerate(local):
        if not pin.value:
            value|=1<<(16+i)
    return value

# Do not emit a command from a switch held while plugging the board in.
while not supervisor.runtime.usb_connected:
    time.sleep(.1)
# Allow the current-limited reservoir to charge before requesting reset release.
time.sleep(.75)
display=DisplayPower(reset,power,lambda: busio.I2C(board.D1,board.D0,frequency=100000))
lights=None
try:
    with open('colors.json') as f:
        lights=Lamps(keys,json.load(f))
except (OSError,ValueError,RuntimeError) as err:
    print('Bank lights unavailable',err)
stable=None
last=0
since=[0]*19
hold=None
last_light=None
suspended=False
position=wheel.position
idle=time.monotonic()+60
while True:
    now=time.monotonic()
    if not supervisor.runtime.usb_connected:
        # Handle USB loss ahead of the keyboard bus and TEST MODE overrides.
        display.update(None)
        if not suspended and lights:
            try:
                lights.show(None)
            except (RuntimeError,OSError):
                lights=None
        suspended=True
        time.sleep(.02)
        continue
    if suspended:
        suspended=False
        stable=hold=last_light=None
        position=wheel.position
        idle=now+60
    try:
        if pending:
            release()
        raw=read_inputs()
        if stable is None:
            stable=last=raw
        pressed=released=0
        changes=(raw^last)|(raw^stable)
        if changes:
            for i in range(19):
                mask=1<<i
                if (raw^last)&mask:
                    since[i]=now
                elif (raw^stable)&mask and now-since[i]>=.012:
                    stable^=mask
                    if raw&mask:
                        pressed|=mask
                    else:
                        released|=mask
            last=raw
        if pressed:
            idle=now+60
        # Process all banks first so a simultaneous key uses the new profile.
        for i,bit in enumerate((16,17,0)):
            if pressed&(1<<bit):
                active=(pad.bank==i)
                pad.select(i,now)
                hold=(i,now) if active else None
            if released&(1<<bit) and hold and hold[0]==i:
                if now-hold[1]>=.75 and pad.bank==i:
                    pad.guard(now)
                hold=None
        for i,key in enumerate(ORDER):
            if pressed&(2<<i):
                if test_only:
                    pad.message('KEY %02d' % key,now)
                    print('Bank',pad.bank+1,'key',key)
                else:
                    pad.press(key-1,now)
        if pressed&(1<<18):
            pad.volume(0,True,now)
        current=wheel.position
        delta=current-position
        position=current
        if delta:
            pad.volume(delta,False,now)
            idle=now+60
        light=(pad.bank if supervisor.runtime.usb_connected else None,pad.locked and now%1.6<.16)
        if lights and light!=last_light:
            try:
                lights.show(*light)
                last_light=light
            except (RuntimeError,OSError):
                lights=None
                print('Bank lights unavailable')
    except (OSError,RuntimeError) as err:
        print('Check USB or key bus',err)
        time.sleep(.05)
    state=None
    if supervisor.runtime.usb_connected and now<idle:
        state=(pad.bank,'TEST MODE') if test_only and now>=pad.until else pad.display(now)
    display.update(state)
    time.sleep(.003)
