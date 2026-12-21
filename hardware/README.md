# Hardware

> [!CAUTION]
> **Do not order Direct 02.** The two mounting slots for the volume encoder (ENC1) are too far apart. The encoder may not seat on the PCB. This affects all Direct 02 fabrication files, including the R25 update. Hold any saved quote and wait for a corrected revision. [Read the engineering notice.](../docs/status.md)

Open this folder in [Fabdesk](https://github.com/fabPlane/fabdesk), or open [board.kicad_pro](board.kicad_pro) in KiCad. These files were checked with KiCad 10.99.0. Keep the local footprint and symbol libraries beside the project.

| Top | Bottom |
| --- | --- |
| ![Direct 02 component side](../renders/top.png) | ![Direct 02 underside](../renders/bottom.png) |

The 140 × 106 mm board has two copper layers. A Seeed XIAO nRF52840 sends keyboard and media commands over USB-C. A TCA9555 reads the keys and an LP5012 drives the mode lights. The 0.96″ OLED has a 128 × 64 pixel display and a 30-contact soldered flex.

- [Fabdesk project](fabdesk.json) and [circuit](circuit.netlist.json)
- [Routed PCB](board.kicad_pcb) and [schematic](board.kicad_sch)
- [Design scripts](design/) and [verification results](checks/)
- [Placement drawing](../docs/placement.svg) and [schematic PDF](../docs/schematic.pdf)

Use the [manufacturing folder](../manufacturing/) for the matching Direct 02 files. The raw CAD exports here use a different rotation convention.

## Run the checks

Run these commands from this folder in a virtual environment. The scripts were tested with Python 3.13. The review compares the saved Fabdesk results with the PCB, fabrication files and parts data. The simulation exercises the actual firmware with simulated pins and USB.

```sh
python -m pip install -r design/requirements.txt
python design/review.py
python design/power_check.py
python design/simulate.py
```

To rebuild and check the 14 printable parts, run `python design/case_one.py` in a clean copy. It overwrites the STL files in [enclosure](../enclosure/).

For fresh KiCad checks, run the following from this folder.

```sh
kicad-cli pcb drc --schematic-parity --all-track-errors --exit-code-violations -o drc-local.rpt board.kicad_pcb
kicad-cli sch erc --exit-code-violations -o erc-local.rpt board.kicad_sch
```

See the [design notes](../docs/design.md) for how to regenerate the board in a separate project. The checked-in PCB is already routed.
