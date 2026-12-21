"""Small 128 x 64 SSD1315 I2C driver. All fonts are local five-column bitmaps."""
import time

FONT = {
 'A':'7e1111117e','B':'7f49494936','C':'3e41414122','D':'7f4141221c',
 'E':'7f49494941','F':'7f09090901','G':'3e41415172','H':'7f0808087f',
 'I':'00417f4100','J':'204040403f','K':'7f08142241','L':'7f40404040',
 'M':'7f020c027f','N':'7f0408107f','O':'3e4141413e','P':'7f09090906',
 'Q':'3e4151215e','R':'7f09192946','S':'2649494932','T':'01017f0101',
 'U':'3f4040403f','V':'1f2040201f','W':'7f2018207f','X':'6314081463',
 'Y':'0304780403','Z':'6151494543','/':'2010080402','-':'0808080808',
 '0':'3e5149453e','1':'00427f4000','2':'6251494946','3':'2241494936',
 '4':'1814127f10','5':'2745454539','6':'3e49494932','7':'0161090503',
 '8':'3649494936','9':'264949493e',' ':'0000000000'}
class Panel:
    def __init__(self,bus):
        self.bus=bus
        if not bus.try_lock():
            raise OSError('I2C busy')
        try:
            self.address=0x3c
            self.buf=bytearray(1025)
            self.buf[0]=64
            self.offset=1024
            self.on=False
            # Page mode. Wisevision 4.4.2, reduced contrast.
            self.cmd(0xae,0x20,2,0x00,0x10,0x40,0xb0,0x81,0x45,0xa1,0xa4,
                     0xa6,0xa8,63,0xc8,0xd3,0,0xd5,0x90,0xd9,0x22,0xda,18,0xdb,0x30)
            for page in range(8):
                self.cmd(0xb0+page,0,0x10)
                self.bus.writeto(self.address,b'\x40'+bytes(128))
            self.cmd(0x8d,0x14)
        finally:
            bus.unlock()

    def cmd(self,*items):
        self.bus.writeto(self.address,bytes((0,)+items))

    def point(self,x,y):
        if 0<=x<128 and 0<=y<64:
            self.buf[1+x+128*(y//8)]|=1<<(y%8)

    def text(self,word,x,y,scale):
        for char in word:
            glyph=FONT.get(char,FONT[' '])
            for col in range(5):
                bits=int(glyph[col*2:col*2+2],16)
                for row in range(7):
                    if bits & (1<<row):
                        for i in range(scale):
                            for j in range(scale):
                                self.point(x+col*scale+i,y+row*scale+j)
            x+=6*scale

    def shutdown(self):
        # SSD1315 §6.9.2, internal pump. The caller retains VBAT for 120 ms.
        if not self.bus.try_lock():
            raise OSError('OLED bus busy')
        try:
            self.cmd(0xae)
            self.cmd(0x8d,0x10)
            self.offset=1024
            self.on=False
        finally:
            self.bus.unlock()

    def draw(self,bank,word):
        if not self.bus.try_lock():
            return
        try:
            self.buf[1:]=bytes(1024)
            for j in range(3):
                for x in range(5+j*15,16+j*15):
                    for y in range(7,13):
                        if j==bank or x in (5+j*15,15+j*15) or y in (7,12):
                            self.point(x,y)
            self.text('0'+str(bank+1)+' / 03',81,6,1)
            for x in range(5,123):self.point(x,20)
            size=3 if len(word)<=7 else 2
            self.text(word,(128-(6*len(word)-1)*size)//2,42-7*size//2,size)
            self.offset=0
        finally:
            self.bus.unlock()

    def service(self):
        # One short 32-byte burst per poll, even while a large label is changing.
        if self.offset>=1024 or not self.bus.try_lock():
            return
        try:
            i=self.offset
            col=i%128
            self.cmd(0xb0+i//128,col&15,0x10+(col>>4))
            self.bus.writeto(self.address,b'\x40'+self.buf[i+1:i+33])
            self.offset+=32
            if self.offset==1024 and not self.on:
                self.cmd(0xaf)
                self.on=True
        finally:
            self.bus.unlock()


class DisplayPower:
    """Keep scanning keys throughout rail settling, shutdown and rapid wake requests."""
    def __init__(self, reset, power, open_bus):
        self.reset=reset
        self.power=power
        self.open_bus=open_bus
        self.bus=self.panel=self.visible=None
        self.phase='off'
        self.deadline=0
        self.fault=False

    def cut_power(self):
        # Release the peripheral before U7 drops the pull-ups.
        if self.bus is not None:
            self.bus.deinit()
            self.bus=None
        self.power.value=False
        self.reset.value=False
        self.panel=self.visible=None
        self.phase='off'
        self.deadline=time.monotonic()+.12

    def update(self, state):
        now=time.monotonic()
        if state is None:
            self.fault=False
        try:
            if self.phase=='drain':
                # Finish shutdown even if the host has already resumed.
                if now>=self.deadline:
                    self.cut_power()
                return
            if state is None:
                if self.phase=='off':
                    return
                if self.panel is not None:
                    self.panel.shutdown()
                    self.deadline=time.monotonic()+.12
                    self.phase='drain'
                else:
                    # The internal converter has never been enabled.
                    self.cut_power()
                return
            if self.fault or now<self.deadline:
                return
            if self.phase=='off':
                self.reset.value=True
                self.phase='release'
                self.deadline=now+.05  # U6 open CT, maximum specified delay 28 ms
            elif self.phase=='release':
                self.power.value=True
                self.phase='bias'
                self.deadline=now+.12
            elif self.phase=='bias':
                self.bus=self.open_bus()
                self.panel=Panel(self.bus)
                self.phase='ready'
                self.deadline=time.monotonic()+.12
            elif self.phase=='ready':
                if state!=self.visible:
                    self.panel.draw(*state)
                    self.visible=state
                self.panel.service()
        except (OSError,ValueError,RuntimeError) as err:
            # A missing or failed display must leave the keyboard usable. Hold
            # reset on a failed transaction and retry only after sleep/resume.
            self.cut_power()
            self.fault=True
            print('Check OLED and power',err)
