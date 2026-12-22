# Open Stream Pad

An open-source USB-C shortcut pad with 15 keys, three RGB mode buttons, one OLED and a push dial for volume. Edit the 45 shortcuts in a [browser](https://claude.ai/artifact/FGnbiLGNkh1FTLCgxxZKTJ) or in [banks.json](firmware/CIRCUITPY/banks.json).

![Direct 03 computer rendering with round caps](renders/open-stream-pad.jpg)

[Watch the simulation](renders/demo.mp4) · [See the board](renders/top.jpg) · [Open the circuit](docs/schematic.pdf) · [Check assembly](docs/assembly-review.pdf)

| Folder | What’s inside |
|---|---|
| [hardware](hardware/) | Fabdesk project, KiCad board, schematic and checks |
| [manufacturing](manufacturing/) | The three Direct 03 files used for the five-board estimate |
| [enclosure](enclosure/) | Printable case, buttons, dial, test pieces and 3MF plates |
| [firmware](firmware/) | USB keyboard firmware, display driver and editable shortcuts |
| [docs](docs/) | Assembly steps, parts, costs and test plan |
| [renders](renders/) | 3D models, pictures and demo |

The controller sends keyboard and media commands. Assign matching shortcuts in your apps. For example, bind F13 to microphone mute in OBS. The OLED shows the last command. It cannot read the actual mic state.

Direct 03 is the current prototype. The [project status](docs/status.md) lists the completed file checks and the physical checks still to do on a first board.

From the full download, run `python verify.py` to check the board, parts, price arithmetic, firmware and case files offline.

[Fit sheet](docs/fit-and-test.pdf) · [Build guide](docs/assembly.md) · [Design notes](docs/design.md) · [License](LICENSE.md) · [Credits](docs/credits.md)
