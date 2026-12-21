# Open Stream Pad

> [!CAUTION]
> **Do not order Direct 02.** The two mounting slots for the volume encoder (ENC1) are too far apart. The encoder may not seat on the PCB. This affects all Direct 02 fabrication files, including the R25 update. Hold any saved quote and wait for a corrected revision. [Read the engineering notice.](docs/status.md)

A 15-key USB-C macropad for streaming, editing and music, designed in [Fabdesk](https://github.com/fabPlane/fabdesk). Three RGB buttons switch between Stream, Edit and Studio, with 15 shortcuts per mode. The OLED shows the last command. Turn the dial for volume or press it to mute.

![Open Stream Pad with round keys, three mode buttons, a shared OLED and a volume dial](renders/open-stream-pad.png)

[Simulated demo](renders/demo.mp4) · [Schematic](docs/schematic.pdf) · [PCB layout](renders/top.png) · [Printable case](enclosure/)

## Project files

| Folder | What’s inside |
| --- | --- |
| [Hardware](hardware/) | Fabdesk and KiCad project, schematic and routed PCB |
| [Firmware](firmware/) | CircuitPython files, shortcuts and mode colors |
| [Enclosure](enclosure/) | Printable case, keycaps, dial and fit tests |
| [Manufacturing](manufacturing/) | Matching Gerbers, parts list and placement file |
| [Docs](docs/) | Assembly drawings, design notes and first-board tests |
| [Renders](renders/) | Product preview, both sides of the PCB and a 14-second simulation |

Open the [hardware folder](hardware/) in Fabdesk. To change a shortcut, edit [banks.json](firmware/CIRCUITPY/banks.json) and assign the same shortcut in your app. For example, the first Stream key sends F13.

[Credits](docs/credits.md) · [Licenses](LICENSE.md)
