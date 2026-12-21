# Open Stream Pad

An open-source USB-C shortcut pad with 15 keys, three RGB mode buttons, one OLED and a push dial for volume. Edit the 45 shortcuts in a [browser](https://open-stream-pad.voxly-8518.chatgpt.site/) or in [banks.json](firmware/CIRCUITPY/banks.json).

> [!CAUTION]
> **Do not order Direct 02.** Its encoder slots are too far apart. **Direct 03 is a prototype on hold.** The slots are corrected. Factory soldering, encoder insertion, enclosure fit and USB power still need confirmation. [Read the open checks](docs/status.md).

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

From the full download, run `python verify.py` to check the board, parts, price arithmetic, firmware and case files offline.

[Fit sheet](docs/fit-and-test.pdf) · [Build guide](docs/assembly.md) · [Design notes](docs/design.md) · [License](LICENSE.md) · [Credits](docs/credits.md)
