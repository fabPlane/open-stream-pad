# Value 07 hardware

Open this directory in [Fabdesk](https://github.com/fabPlane/fabdesk) or open the board and schematic in a compatible KiCad version. Keep the local symbol and footprint libraries beside them. The project was checked on Fabdesk main at `4e7c4b55` using KiCad 10.99. Work in a copy. Rebuilding the circuit alone can replace the routed board.

The board has two copper layers, 57 parts and 17 part numbers. [Fabdesk result](checks/fabdesk-final.txt) · [DRC](reports/drc.json) · [ERC](reports/erc.json) · [All offline tests](checks/recheck.txt) · [Display bus and sleep current model](checks/bus.txt) · [Ground estimate](checks/ground.txt)

`reports/copper-drc.json` is the step check from before the labels were placed. Fabdesk notes that J1 and DS1 share one position. That is intended, since the display module sits on its header.

Use [manufacturing](../manufacturing/) for the factory. The raw position export here lacks the library rotation adjustments.

## Reproduce the checks

Use Python 3.13 in an isolated environment. From the top folder of the full download:

```sh
python -m pip install -r hardware/design/requirements.txt
bash check.sh
# Adds the ground mesh and the long process sweeps
bash check.sh --extended
```

The script copies the files to a temporary folder and runs 20 tests there, so your download stays unchanged. From this folder, `python design/gesture_sweep.py` repeats the [56,736 timing cases](checks/gesture-sweep.txt) and `python design/endurance.py /path/to/an/empty/output --days 1` runs a simulated day.

## Measured against published limits

The tightest copper gap is 0.210 mm against a 0.10 mm limit. Vias are 0.35 mm holes in 0.70 mm lands. Component holes keep a 0.30 mm ring against 0.18 mm. Limits come from JLCPCB’s [PCB](https://jlcpcb.com/capabilities/pcb-capabilities) and [assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) pages, read on 22 December 2026. Run `python design/jlc_limits.py` to repeat it.

The [process sweeps](checks/stress.txt) and [ring limits](checks/cam-limits.txt) shift, enlarge and shrink the copper and holes in software. No manufactured board has been inspected.
