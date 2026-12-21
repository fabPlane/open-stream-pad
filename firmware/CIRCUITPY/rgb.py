"""TI LP5012PW on the 3.3 V key and lighting bus. OUT0..8 are three independent R,G,B groups."""
import time
class Lamps:
    addr=0x14
    def __init__(self,bus,colors):
        self.bus=bus
        if len(colors)!=3 or any(len(c)!=3 or not any(c) or any(type(v)!=int or v<0 or v>255 for v in c) for c in colors):
            raise ValueError('Use three non-black RGB triples in colors.json')
        # Bound the average PWM duty even for a user-supplied full-white color.
        # The complete RGB pulse current must still be budgeted on the board.
        self.colors=[[v*384//max(384,sum(c)) for v in c] for c in colors]
        self.write(0x00,[0x40])
        time.sleep(.002)
        # Linear PWM, power saving, auto-increment, dithering, 25.5 mA range.
        self.write(1,[0x1c,0])
        self.write(7,[255]*4)
        self.active=None
        self.show(None)
    def write(self,start,data):
        if not self.bus.try_lock():raise OSError('Bank I2C busy')
        try:
            self.bus.writeto(self.addr,bytes([start]+data))
        finally:
            self.bus.unlock()
    @staticmethod
    def standby(bus):
        # Even after a failed LED burst the controller may still be driving
        # its last group. Put it in standby while the display finishes draining.
        if not bus.try_lock():
            raise OSError('Bank I2C busy')
        try:
            bus.writeto(0x14,b'\x00\x00')
        finally:
            bus.unlock()

    def show(self,index,dim=False):
        data=[0]*12
        if index is not None:
            data[3*index:3*index+3]=[max(1,x//5) if dim and x else x for x in self.colors[index]]
        # Clear the old group before switching. A NACK partway through a burst
        # must never leave two banks illuminated at the same time.
        if self.active is not None and index is not None and self.active!=index:
            self.write(0x0b,[0]*12)
        self.write(0x0b,data)
        self.active=index
        self.expected=bytes(data)
        self.verify()

    def verify(self):
        # LP5012 datasheet 8.5.1.6-7 and table 8-4. Combined I2C read,
        # auto-increment from 00h through OUT11_COLOR. Ignore reserved bits
        # and the unused bank brightness/colors. This cannot test the LED die.
        actual=bytearray(23)
        if not self.bus.try_lock():
            raise OSError('Bank I2C busy')
        try:
            self.bus.writeto_then_readfrom(self.addr,b'\x00',actual)
        finally:
            self.bus.unlock()
        if (not actual[0]&0x40 or actual[1]&0x3f!=0x1c or actual[2]&15 or
                actual[7:11]!=b'\xff'*4 or actual[11:]!=self.expected):
            raise OSError('Bank driver readback failed')
