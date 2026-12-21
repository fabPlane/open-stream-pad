"""TI LP5012PW on the 3.3 V key and lighting bus. OUT0..8 are three independent R,G,B groups."""
import time
class Lamps:
    addr=0x14
    def __init__(self,bus,colors):
        self.bus=bus
        self.colors=colors
        if len(colors)!=3 or any(len(c)!=3 or not any(c) or any(type(v)!=int or v<0 or v>255 for v in c) for c in colors):
            raise ValueError('Use three non-black RGB triples in colors.json')
        self.write(0x00,[0x40])
        time.sleep(.002)
        # Linear PWM, power saving, auto-increment, dithering, 25.5 mA range.
        self.write(1,[0x1c,0])
        self.write(7,[255]*4)
        self.show(None)
    def write(self,start,data):
        if not self.bus.try_lock():raise OSError('Bank I2C busy')
        try:
            self.bus.writeto(self.addr,bytes([start]+data))
        finally:
            self.bus.unlock()
    def show(self,index,dim=False):
        data=[0]*12
        if index is not None:
            data[3*index:3*index+3]=[max(1,x//5) if dim and x else x for x in self.colors[index]]
        self.write(0x0b,data)
