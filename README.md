# Open Stream Pad

An open-source USB-C shortcut pad with 15 keys, three RGB mode buttons, one OLED and a push dial for volume. 
See 3d models, videos and more details on [fabPlane](https://fabplane.com/team/open-stream-pad/)

Edit the 45 shortcuts in a [browser](https://claude.ai/artifact/FGnbiLGNkh1FTLCgxxZKTJ) or in [banks.json](firmware/CIRCUITPY/banks.json).

![Value 07 computer rendering with round caps](renders/open-stream-pad.jpg)

[See the board](renders/top.jpg) · [See the display](renders/screen.jpg) · [Open the circuit](docs/schematic.pdf) · [Check assembly](docs/assembly-review.pdf) · [Watch the simulation](renders/demo.mp4)

| Folder | What’s inside |
|---|---|
| [hardware](hardware/) | Fabdesk project, KiCad board, schematic and checks |
| [manufacturing](manufacturing/) | The three Value 07 factory files |
| [enclosure](enclosure/) | Printable case, buttons, dial, test pieces and 3MF plates |
| [firmware](firmware/) | USB keyboard firmware, display driver and editable shortcuts |
| [docs](docs/) | Assembly steps, parts, costs and test plan |
| [renders](renders/) | 3D models, pictures and demo |

The controller sends keyboard and media commands. Assign matching shortcuts in your apps. For example, bind F13 to microphone mute in OBS. The OLED shows the last command. It cannot read the actual mic state.

## Factory-soldered or by hand

Value 07 uses a common 0.96-inch OLED module with four pins. The factory can fit it with everything else, or you can [solder that one part yourself](docs/assembly.md#solder-the-display-yourself) with a normal iron.

Value 07 is the current prototype. It has passed its file checks and simulations and has not been built yet. The [project status](docs/status.md) lists what a first board still has to show.

From the full download, run `python verify.py` to check the board, parts, price arithmetic, firmware and case files offline.

[Fit sheet](docs/fit-and-test.pdf) · [Build guide](docs/assembly.md) · [Design notes](docs/design.md) · [License](LICENSE.md) · [Credits](docs/credits.md)
