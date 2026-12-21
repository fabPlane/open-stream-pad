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
            self.offset=0
            self.on=False
            # Page mode. Wisevision 4.4.2, reduced contrast.
            self.cmd(0xae,0x20,2,0x00,0x10,0x40,0xb0,0x81,0x45,0xa1,0xa4,
                     0xa6,0xa8,63,0xc8,0xd3,0,0xd5,0x90,0xd9,0x22,0xda,18,0xdb,0x30)
            # Clear display RAM in small bursts in the main loop, with the pump off.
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

    def enable(self, display_on):
        if not self.bus.try_lock():
            raise OSError('OLED bus busy')
        try:
            if display_on:
                self.cmd(0xaf)
                self.on=True
            else:
                self.cmd(0x8d,0x14)
        finally:
            self.bus.unlock()

    def check_bus(self):
        # SSD1315 1.2.21. NOP leaves a working panel and its RAM untouched.
        # A missing ACK during a supervisor reset enters the normal retry path.
        # ACK alone cannot tell us whether the OLED is actually illuminated.
        if not self.bus.try_lock():
            raise OSError('OLED bus busy')
        try:
            self.cmd(0xe3)
        finally:
            self.bus.unlock()

    def shutdown(self):
        # SSD1315 §6.9.2, internal pump. The caller retains VBAT for 120 ms.
        if not self.bus.try_lock():
            raise OSError('OLED bus busy')
        try:
            try:
                self.cmd(0xae)
            finally:
                # A lost acknowledgement of display-off must not prevent
                # an independent attempt to turn off the charge pump.
                self.cmd(0x8d,0x10)
            self.offset=1024
            self.on=False
        finally:
            self.bus.unlock()

    def draw(self,bank,word):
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

    def service(self):
        # One short 32-byte burst per poll, even while a large label is changing.
        if self.offset>=1024:
            return
        if not self.bus.try_lock():
            raise OSError('OLED bus busy')
        try:
            i=self.offset
            col=i%128
            self.cmd(0xb0+i//128,col&15,0x10+(col>>4))
            self.bus.writeto(self.address,b'\x40'+self.buf[i+1:i+33])
            self.offset+=32
        finally:
            self.bus.unlock()


class DisplayPower:
    """Keep scanning keys throughout rail settling, shutdown and rapid wake requests."""
    def __init__(self, power, open_bus):
        self.power=power
        self.open_bus=open_bus
        self.bus=self.panel=self.visible=None
        self.phase='off'
        # Add one tick to minimum rail delays. The clock is floored to ms.
        self.deadline=0
        self.fault=False
        self.failures=0
        self.retry=0
        self.check_at=0

    def cut_power(self):
        # Release the peripheral before U11 opens the pull-up supply and U9 opens.
        if self.bus is not None:
            self.bus.deinit()
            self.bus=None
        self.power.value=False
        self.panel=self.visible=None
        # U9 is now open. Keep U10 and the display logic powered for 120 ms
        # more before allowing the host to drop the shared D2 supply.
        self.phase='hold_logic'
        self.deadline=time.monotonic_ns()//1000000+121

    def restart(self):
        # Explicit recovery for a silent reset between transfers. The serial
        # interface has no display-status read. Complete both off delays even
        # when a fresh frame is requested immediately after the button release.
        self.update(None)

    def can_sleep(self):
        # Only the host power manager releases D2, which also feeds the key circuit.
        return self.phase=='off'

    def update(self, state):
        now=time.monotonic_ns()//1000000
        if state is None:
            self.fault=False
            self.failures=0
        if self.fault and self.failures<3 and now>=self.retry:
            self.fault=False
        try:
            if self.phase=='hold_logic':
                if now>=self.deadline:
                    self.phase='off'
                    self.deadline=time.monotonic_ns()//1000000+121
                return
            if self.phase=='drain':
                # Finish shutdown even if the host has already resumed.
                if now>=self.deadline:
                    self.cut_power()
                return
            if state is None:
                if self.phase=='armed':
                    # Bias never rose and any prior logic hold is complete.
                    self.phase='off'
                    self.deadline=0
                if self.phase=='off':
                    return
                if self.panel is not None:
                    self.panel.shutdown()
                    self.deadline=time.monotonic_ns()//1000000+121
                    self.phase='drain'
                else:
                    # The internal converter has never been enabled.
                    self.cut_power()
                return
            if self.fault or now<self.deadline:
                return
            if self.phase=='off':
                self.phase='armed'
                # D2 is already high. Allow for R25, U4 and U6 settling.
                # The rest of the keyboard is live throughout this delay.
                self.deadline=time.monotonic_ns()//1000000+751
            elif self.phase=='armed':
                self.power.value=True
                # U8 holds RES# low until after actual VBAT and PUMP_EN.
                # CT to VDD via R27 gives 180..420 ms. Allow 100 ms extra.
                self.phase='bias'
                self.deadline=time.monotonic_ns()//1000000+521
            elif self.phase=='bias':
                self.bus=self.open_bus()
                self.panel=Panel(self.bus)
                self.phase='clear'
            elif self.phase=='clear':
                self.panel.service()
                if self.panel.offset==1024:
                    self.panel.enable(False)
                    self.phase='pump'
                    self.deadline=time.monotonic_ns()//1000000+121
            elif self.phase=='pump':
                self.panel.enable(True)
                self.phase='ready'
                self.deadline=time.monotonic_ns()//1000000+121
            elif self.phase=='ready':
                if state!=self.visible:
                    self.panel.draw(*state)
                    self.visible=state
                if self.panel.offset<1024:
                    self.panel.service()
                    self.check_at=now+80
                elif now>=self.check_at:
                    self.panel.check_bus()
                    self.check_at=now+80
                if self.panel.offset==1024:
                    self.failures=0
        except (OSError,ValueError,RuntimeError) as err:
            # A missing or failed display must leave the keyboard usable. Hold
            # reset on a failed transaction. Allow at most two powered retries
            # until a successful frame or a sleep/resume cycle.
            if self.panel is not None:
                # A lost ACK does not prove the last command failed. Try to send
                # AE and pump-off, then wait before cutting VBAT even on a NACK.
                try:
                    self.panel.shutdown()
                except (OSError,ValueError,RuntimeError):
                    pass
                self.phase='drain'
                self.deadline=time.monotonic_ns()//1000000+121
            else:
                self.cut_power()
            self.fault=True
            self.failures+=1
            self.retry=time.monotonic_ns()//1000000+3000
            print('Check OLED and power',err)
