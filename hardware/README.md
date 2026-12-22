# Direct 03 hardware

Open this directory in [Fabdesk](https://github.com/fabPlane/fabdesk) or open the board and schematic in a compatible KiCad version. Keep the local symbol and footprint libraries beside them. The project was checked on Fabdesk main at `4e7c4b55` using KiCad 10.99. Work in a copy. Rebuilding the circuit alone can replace the routed board.

The final four-layer board is [board.kicad_pcb](board.kicad_pcb). The initial circuit build reported a layer mismatch before the two inner layers were created. That intermediate record is preserved in [checks](checks/initial-build-before-stack.json). The final routed project and manufacturing archive both contain four copper layers. [ERC](checks/erc.rpt) · [DRC](checks/drc.rpt) · [Copper spacing](checks/copper-gap.txt) · [Routed voltage estimates](checks/traces.txt) · [Ground plane estimate](checks/ground.txt).

Use [manufacturing](../manufacturing/) for the exact quote inputs. The raw export is for comparison only. The checked drill files describe plated slots as routed lines. The manufacturing positions include the library rotation adjustments. The remaining physical checks are in the [project status](../docs/status.md).

## Reproduce checks on a desktop

Use Python 3.13 in an isolated environment. From this folder run the following commands with assertions enabled.

```sh
python -m pip install -r design/requirements.txt
python design/review.py
python design/cam_network.py
python design/cam_faults.py
python design/cam_corners.py
python design/cam_variation.py
python design/cam_limits.py
python design/flex_fit.py
python design/hole_audit.py ../manufacturing/Gerber_Direct03.zip
python design/fit_verify.py
python design/registration.py
python design/assembly_fit.py ../manufacturing/Gerber_Direct03.zip
python design/power_check.py
python design/bus_check.py
python design/usb_check.py
python design/simulate.py
python design/display_reset_test.py
python design/gesture_test.py
python design/fault_tests.py --hours 1
```

The optional `--sweep` argument to cam_corners.py runs 192 correlated stress cases. [Read the assumptions](checks/cam-corners.txt). Run `python design/endurance.py /path/to/an/empty/output --days 1` for a seeded virtual day. Run `python design/gesture_sweep.py` for the [56,736 timing cases](checks/gesture-sweep.txt). Use `--days 120` to replay the [full day set](checks/endurance/days.csv). For an independent single session through two millisecond clock boundaries use `python design/extended_session.py`. These are long desktop tests with simulated inputs. The CAD generators and placement scripts can overwrite outputs, so use a separate copy if exploring changes.


## Via tooling and the limits of the model

The drill file calls for 219 vias with 0.35 mm drills in nominal 0.70 mm lands. [JLCPCB distinguishes vias from component holes](https://jlcpcb.com/help/article/difference-and-tolerance-explanation-between-via-and-pad-holes). Its controlled component hole tolerances cannot predict the finished via diameter.

The [correlated sweep](checks/cam-corners.txt) uses a radial shift of 0.075 mm. The [independent sweep](checks/cam-variation.txt) moves individual holes by 0.075 mm on **each** axis, or 0.106 mm radially. It assumes 0.35 or 0.40 mm via holes. Use `python design/cam_variation.py --sweep` to repeat it.

The [limit test](checks/cam-limits.txt) also considers a hypothetical 0.48 mm via hole with 0.106 mm radial shift and 0.022 mm copper loss per edge. Under those combined assumptions some rings break. This is a stress case. No manufactured board has been inspected. Confirm finished rings and tooling with the factory before approval.
