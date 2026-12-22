# Inside Value 07

The Seeed Studio XIAO nRF52840 module is the computer on this board. Its USB-C socket carries power and data. The firmware reads buttons, looks up shortcuts in banks.json and sends standard USB keyboard or media reports. The pad cannot tell whether your application acted on the command.

![Value 07 component side](../renders/top.jpg)

## Signal paths

| Part | Function |
|---|---|
| U1 | XIAO 102010448. D0 and D1 for the display bus. D4 and D5 for the key and light bus. D2 turns on the key and light supply and D3 the display supply. |
| U3 | TCA9555 at 0x20. Reads 15 main keys and the third mode button. The first two mode buttons connect directly to D7 and D6. |
| U2 | LP5009 at 0x14. Drives the RGB LEDs. Firmware reads the configuration and channel registers back before dispatching a macro. |
| ENC1 | EC11N1525404. D9 and D8 read rotation. D10 reads push. Both metal tabs are soldered. |
| DS1 on J1 | 0.96-inch 128 × 64 OLED module, SSD1315 at 0x3C, on a four-pin header. |

The two-layer PCB has all components on top and ground on both sides. The [3D model](../renders/Value-07.glb) is for visualization. Use the [factory map](assembly-review.pdf) and actual footprints for placement.

## Why a display module

Direct 03 used a bare panel with a 30-contact flex tail. It needed careful hand soldering, glass retention and its own supply, reset and monitoring parts. The module carries those parts itself, costs less to assemble and can be bought and soldered by anyone.

DS1 is [JLCPCB C5248080](https://jlcpcb.com/partdetail/C5248080), HS96L03W2C03, with the pin order GND, VCC, SCL, SDA. Modules with VCC first are not compatible.

## Power

U4 makes 3.135 V for the display from USB 5 V. Resistor and regulator tolerances keep it between 3.018 and 3.255 V, inside the module’s 2.8 to 3.3 V range. U12 switches the key and light supply. On USB sleep the firmware shuts the display down, drops D2 at once and drops D3 about 121 ms later. Nothing on the carrier loads USB 5 V permanently.

R6 and R7 pull the display bus up to the display supply. R28 and R29 keep its high level below that supply when the controller’s own pull-ups are on. This is why the board tolerates modules with different pull-up resistors.

The XIAO’s own sleep current is still an open question. The [test plan](testing.md) separates estimated values from required measurements.

## Design references

- [Seeed XIAO nRF52840 schematic](https://files.seeedstudio.com/wiki/XIAO-BLE/Res/260828_XIAO_nRF52840.pdf) and [Seeed KiCad footprints](https://files.seeedstudio.com/wiki/XIAO-KiCad-Library/New_XIAO_Series_Footprints.zip)
- [CircuitPython XIAO runtime](https://circuitpython.org/board/Seeed_XIAO_nRF52840_Sense/) and [source at 10.3.1](https://github.com/adafruit/circuitpython/tree/10.3.1)
- [Display module](https://jlcpcb.com/partdetail/C5248080), [header](https://jlcpcb.com/partdetail/C492403) and [SSD1315 command reference](https://files.waveshare.com/upload/f/f0/SSD1315_1.1.pdf)
- [Omron B3F](https://datasheet.lcsc.com/datasheet/pdf/9be52e592702e0fadbb2cd2dc347ed83.pdf), [illuminated switches](https://datasheet.lcsc.com/datasheet/pdf/4d975f10e6310acdaccc6eefb76df761.pdf) and [EC11N1525404](https://jlcpcb.com/partdetail/ALPSALPINE-EC11N1525404/C470748)
- [LP5009](https://www.ti.com/lit/ds/symlink/lp5009.pdf), [TCA9555](https://www.ti.com/lit/ds/symlink/tca9555.pdf), [TLV758P](https://www.ti.com/lit/ds/symlink/tlv758p.pdf) and [TPS22917](https://www.ti.com/lit/ds/symlink/tps22917.pdf)
- [JLCPCB fabrication limits](https://jlcpcb.com/capabilities/pcb-capabilities), [assembly services](https://jlcpcb.com/help/article/jlcpcb-supported-personalized-services) and [USB-IF electrical updates](https://compliance.usb.org/index.asp?UpdateFile=Electrical)
