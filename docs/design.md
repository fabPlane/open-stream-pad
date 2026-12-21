# Open Stream Pad Direct 02 • engineering review

**Prototype, pending factory review and bench validation.** The board outline and control positions are unchanged. See [readiness](status.md), [schematic](schematic.pdf) and [assembly drawing](placement.svg).

## Power and reset

- **Stored power.** USB5 feeds R25 (130 Ω, 250 mW), D1 (BAT54W) and two [220 µF, 10 V capacitors](https://jlcpcb.com/partdetail/FOSAN-FVH010ADA221M0654/C7469982). VKEEP feeds U4. D1 limits reverse current toward USB to diode leakage. U5 still takes USB5 directly. The [AP2127](https://www.diodes.com/datasheet/download/AP2127.pdf) divider targets remain 3.04 V for logic and 3.792 V at the pump input. The full regulation tolerance at the very light logic load needs measurement.
- **Power loss.** U6, a [TPS3808G01](https://www.ti.com/lit/ds/symlink/tps3808.pdf), monitors USB5 through R23/R24. The calculated falling range is 4.123–4.410 V, with an upper restart estimate of 4.542 V. Low USB voltage may leave the display off. An undervoltage forces RESET low even if the MCU is stalled. U7, an [SN74LVC1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf), requires both RESET high and D3 high before driving Q2 and the OLED bus pull-ups. Low RESET disconnects Q1 and stops the pull-ups sourcing the MCU from the reserve.
- **Reset voltage.** D2 drives the supervisor's manual reset input through R8 (1 kΩ) with R9 (10 kΩ) to ground. U6 has an open-drain output with R22 (10 kΩ) to OLED_LOGIC. With a 5% low MCU rail and [0.4 V GPIO drop](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html), the manual reset high estimate is 2.482 V against a 2.203 V requirement. The modeled panel reset margins are +0.385 V high and +0.187 V low allowing 20 µA total high leakage and 0.4 V low. Verify at R22 on the assembled board.
- **Controlled sleep.** After enumeration the firmware waits 750 ms for reservoir charging. On wake it allows 50 ms for reset release, 120 ms for VBAT and 120 ms after enabling the charge pump before drawing. On idle and USB suspension it sends display-off and charge-pump-disable, retains bias for 120 ms, releases the bus, lowers D3, then asserts reset. It finishes shutdown before a rapid wake. See [SSD1315 §6.9.2](https://files.waveshare.com/upload/f/f0/SSD1315_1.1.pdf#page=24) and [panel §4.2–4.4](https://atta.szlcsc.com/upload/public/pdf/source/20231103/46D2C64E8B6339907535582F5378E168.pdf#page=20).
- **Immediate loss of USB.** U6 supplies hardware reset in place of a final I²C transaction. The panel's reset state is display-off. This path cannot send the two shutdown commands or guarantee the same delay before pump cutoff as controlled sleep. Validate the fault sequence and discharge on actual hardware. A short dip can reset only the OLED, so also check recovery after marginal power.

## What the model covers

The [calculation](../hardware/design/power_check.py) uses ±1% resistor and ±2% reference corners, ±1.5% supervisor threshold variation, a 0.4 V Schottky drop, 352 µF minimum capacitance, 2 mA before loss and 1 mA or 1.5 mA after reset. It uses a 3.0 V reservoir endpoint, allowing up to 0.3 V dropout while keeping logic above 2.7 V. At the lowest modeled trip voltage the reserve lasts 162 ms or 108 ms respectively. This estimate assumes the reservoir has charged and includes a load budget for the display, feedback, reset pull-up, logic, regulator and leakage. It excludes actual capacitor aging, bias, temperature, transient response and panel dynamics. [Results](../hardware/checks/power.txt) do not establish panel discharge, USB compliance or immunity to repeated brownouts.

## Carrier and controls

- The [Seeed XIAO nRF52840](https://wiki.seeedstudio.com/XIAO_BLE/) has a flat underside and USB-C. Its 14 edge pads use the dimensions of [Seeed’s SMT footprint](https://files.seeedstudio.com/wiki/XIAO-KiCad-Library/New_XIAO_Series_Footprints.zip). The optional bottom test, NFC and battery pads are omitted. The board under the module is continuous. The original controller window and its thin bridge are gone. No radio or battery feature is assumed.
- The [0.96-inch SSD1315 panel](https://datasheet.lcsc.com/datasheet/pdf/cd98e387b838369a14c7d2a4054d6afb.pdf) uses a flat 30-contact tail in place of the stacked module and pin header. See sheets 5 and 19 for mechanical and I²C wiring. The display carrier, connector and second set of header joints are gone. The 128 × 64 pixel count is unchanged. The panel needs local flex soldering and adhesive retention. The previous quote flagged this part as high difficulty.
- [TCA9555](https://www.ti.com/lit/ds/symlink/tca9555.pdf) reads 15 individual keys and bank 3. Internal pull-ups are used on the keys. A diode matrix is unnecessary with one input per key. Banks 1 and 2 and the dial connect directly to the XIAO. U2 [LP5012](https://www.ti.com/lit/ds/symlink/lp5012.pdf) and U3 share a 3.3 V bus at 0x14 and 0x20. The OLED uses 0x3C on separate D0/D1 lines with pull-ups powered by the U7 output.

## Verification

The final build has 76 components on 61 named nets, 1,061 routed segments and 140 vias. [KiCad checks](../hardware/checks/drc.rpt) and [ERC](../hardware/checks/erc.rpt) pass. [Fabrication checks](../hardware/checks/verification.txt) include 234 pin assertions, 31 mating groups, 395 probes and 261 drills. Minimum screened track width and copper spacing are both 0.22 mm. The original automatic G85 slot preview could not read the encoder slots. The order ZIP uses route-mode Excellon, checked with Fabdesk and compared against a fresh KiCad export. The [rail estimate](../hardware/checks/rails.json) assumes 35 µm copper and 20 °C rise.

The [firmware tests](../hardware/checks/simulation.txt) use simulated pins and USB. [Enclosure B](../hardware/checks/fit-print.txt) retains all 14 meshes and the same stack height. No supplier approval or measured operating results are implied.

## Reproduce the checks

Run `python design/review.py`, `python design/power_check.py` and `python design/simulate.py` from the `hardware/` folder with the dependencies in design/requirements.txt. To reconstruct in a fresh project, generate libraries and the netlist with design/source.py, run circuit_build and apply design/apply.json through pcb_copper once. The saved candidate already includes the ground stitch beside SW3. Recheck all eight design/fixture inputs against the route-mode CAM. A routing or placement change requires fresh checks, exports and supplier review.

## Design references

- [Seeed XIAO nRF52840 schematic](https://files.seeedstudio.com/wiki/XIAO-BLE/Res/260828_XIAO_nRF52840.pdf) and [CircuitPython 10.3.1 UF2](https://downloads.circuitpython.org/bin/Seeed_XIAO_nRF52840_Sense/en_US/adafruit-circuitpython-Seeed_XIAO_nRF52840_Sense-en_US-10.3.1.uf2). See the [runtime license](../firmware/runtime/CircuitPython-LICENSE.txt).
- [Khon RGB switch drawing](https://datasheet.lcsc.com/datasheet/pdf/4d975f10e6310acdaccc6eefb76df761.pdf#page=10), [Omron button](https://datasheet.lcsc.com/datasheet/pdf/9be52e592702e0fadbb2cd2dc347ed83.pdf#page=6) and [Alps dial](https://tech.alpsalpine.com/e/products/detail/EC11N1525404/).
- [AO3401A P-channel](https://datasheet.lcsc.com/datasheet/pdf/fee353dd1e9e0bc90b295f14f381aa4c.pdf) and [2N7002 N-channel](https://datasheet.lcsc.com/datasheet/pdf/a141b8bd86b14475955ac8c4d3eea0a8.pdf) switches.
