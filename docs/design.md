# Inside Direct 03

The Seeed Studio XIAO nRF52840 module is the computer on this board. Its USB-C socket carries power and data. The firmware reads buttons, looks up shortcuts in banks.json and sends standard USB keyboard or media reports. The pad cannot tell whether your application acted on the command.

![Direct 03 component side](../renders/top.jpg)

## Signal paths

| Part | Function |
|---|---|
| U1 | XIAO 102010448. D0 and D1 for the OLED bus. D4 and D5 for the key and light bus. D2 arms the rails and D3 requests display bias. |
| U3 | TCA9555 at 0x20. Reads 15 main keys and the third mode button. The first two mode buttons connect directly to D7 and D6. |
| U2 | LP5012 at 0x14. Drives the RGB LEDs. Firmware reads the configuration and channel registers back before dispatching a macro. |
| ENC1 | EC11N1525404. D9 and D8 read rotation. D10 reads push. Both metal tabs are soldered. |
| DS1 | 0.96 inch 128 × 64 OLED, SSD1315 at 0x3C. A 30-contact flex tail solders directly to the board. |

The four-layer PCB has components on the top and two inner ground fills. The shortest display and key signal names are indexed by net in the [schematic](schematic.pdf). The [3D model](../renders/Direct-03.glb) is for visualization. Use the [factory map](assembly-review.pdf) and actual footprints for placement.

## Matching the screen

[JLCPCB C18723026](https://jlcpcb.com/partdetail/Newvisio-X096_2864KSWPG01H30/C18723026) lists Newvisio. The PDF linked by the supplier says Wisevision. Both specify **X096-2864KSWPG01-H30**. The supplier PDF matched the [drawing used for DS1](https://datasheet.lcsc.com/datasheet/pdf/cd98e387b838369a14c7d2a4054d6afb.pdf#page=5) byte for byte. Require that exact flex, pin sequence and panel orientation.

## Power

D2 enables the U10 display input and U12 key supply together. D3, U6 and U7 control bias through U9 and the pull-ups through U11. U8 holds display reset. R25, a 130 Ω 1206, limits charging of C18, C19 and C26. D1 isolates stored energy when the input falls. U4 supplies OLED logic. U5 supplies bias. R30 loads its output.

D2 stays asserted during controlled OLED shutdown. That creates an open USB current question, even with the light driver in standby. The [test plan](testing.md) separates estimated values from required measurements.

## Design references

- [Seeed XIAO nRF52840 schematic](https://files.seeedstudio.com/wiki/XIAO-BLE/Res/260828_XIAO_nRF52840.pdf) and [Seeed KiCad footprints](https://files.seeedstudio.com/wiki/XIAO-KiCad-Library/New_XIAO_Series_Footprints.zip)
- [CircuitPython XIAO runtime](https://circuitpython.org/board/Seeed_XIAO_nRF52840_Sense/) and [source at 10.3.1](https://github.com/adafruit/circuitpython/tree/10.3.1)
- [Wisevision panel and flex drawing](https://datasheet.lcsc.com/datasheet/pdf/cd98e387b838369a14c7d2a4054d6afb.pdf#page=5) and [SSD1315 command reference](https://files.waveshare.com/upload/f/f0/SSD1315_1.1.pdf)
- [Omron B3F](https://datasheet.lcsc.com/datasheet/pdf/9be52e592702e0fadbb2cd2dc347ed83.pdf), [illuminated switches](https://datasheet.lcsc.com/datasheet/pdf/4d975f10e6310acdaccc6eefb76df761.pdf) and [EC11N1525404](https://jlcpcb.com/partdetail/ALPSALPINE-EC11N1525404/C470748)
- [R25 series](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf?productCode=C17914), [LP5012](https://www.ti.com/lit/ds/symlink/lp5012.pdf), [TCA9555](https://www.ti.com/lit/ds/symlink/tca9555.pdf), [TLV758P](https://www.ti.com/lit/ds/symlink/tlv758p.pdf), [AP2127](https://www.diodes.com/datasheet/download/AP2127.pdf), [TPS22917](https://www.ti.com/lit/ds/symlink/tps22917.pdf) and [TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf)
- [JLCPCB fabrication tolerances](https://jlcpcb.com/capabilities/pcb-capabilities), [manual OLED soldering](https://jlcpcb.com/help/article/jlcpcb-supported-personalized-services) and [USB-IF electrical updates](https://compliance.usb.org/index.asp?UpdateFile=Electrical)
