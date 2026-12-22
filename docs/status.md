# Value 07 status

Value 07 is the current prototype design. The file checks and simulations are complete. No board has been built, so factory assembly, physical fit and USB power still need to be confirmed.

## First-board checklist

Complete these checks before making a batch.

- [ ] The factory confirms that it will solder header J1 and then display module DS1 at the same position, and quotes the price. No loose parts for the buyer to solder.
- [ ] The factory checks the [assembly drawing](assembly-review.pdf), every IC rotation, U1 at its edge pads and a real EC11N1525404 dial. The dial slots leave about 0.055 mm of clearance at the published hole limits, before component variation.
- [ ] The rail beside the USB connector is removed without touching the connector.
- [ ] Measure USB current at plug-in, at peak and asleep. The carrier settles at an estimated 0.016 mA. The XIAO module is estimated at 1.8 to 4 mA asleep, which may exceed the 2.5 mA USB suspend limit. [Electrical details](testing.md).
- [ ] Confirm that the display starts, sleeps, wakes and recovers, including on a weak USB port.
- [ ] Test the firmware with a real host. Check all 45 assignments, three lights, the dial and wake behavior. Check the finished case, USB plug, lead lengths and every key with the actual prints.
- [ ] Get a real quote with current stock, freight and tax. The [estimate](costs.csv) is not one. ALPS lists the dial as not recommended for new designs, so check its supply.

If the measured USB current or display behavior fails, revise the design before making a batch.

## Checks completed on files

| Check | Result |
|---|---|
| Two-layer Fabdesk board | 140 × 106 mm, 574 routed segments, 159 vias. [No errors, warnings, unconnected pads or schematic differences](../hardware/checks/fabdesk-final.txt). |
| Factory files | 325 copper probes and 284 holes match the design. No opens or shorts. |
| Assembly data | 17 order codes and 57 positions per board, all on top. |
| Printed enclosure E | 15 closed solids. The fit model covers nominal and shifted parts, both header directions and the support posts. |
| Offline tests | [All 20 pass](../hardware/checks/recheck.txt), including 400 simulated display resets and one hour of injected faults. |
| Firmware endurance | [24 simulated days](../hardware/checks/endurance/totals.json) with equal press and release counts. |

These results concern the files and models. No production approval, USB compliance result or working sample is claimed.

## Revision history

| Revision | Notes |
|---|---|
| Value 07 | Current. Four-pin display module instead of the bare 30-contact panel. Two copper layers instead of four, 57 parts instead of 97, and an estimated $203 instead of $306 for five boards. |
| Direct 03 | Previous. [Files at commit 8751ab2](https://github.com/fabPlane/open-stream-pad/tree/8751ab2). |
| Direct 02 | Replaced by Direct 03. Its mounting slots are too far apart for the two encoder tabs. |

Never combine files from different revisions.
