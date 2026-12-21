# Direct 02 readiness • 21 December 2026

> [!CAUTION]
> **Do not order Direct 02.** The two mounting slots for the volume encoder (ENC1) are too far apart. The encoder may not seat on the PCB. This affects all Direct 02 fabrication files, including the R25 update. Hold any saved quote and wait for a corrected revision.

The [ALPS EC11N1525404 mounting drawing](https://tech.alpsalpine.com/e/products/detail/EC11N1525404/) gives 12.5 mm across the two outer edges. With two 1.5 mm wide openings, the centers are 11.0 mm apart. Direct 02 used 12.5 mm between centers, an offset of 0.75 mm on each side. The drill file and copper pads need to change together. Passing electrical checks did not verify the fit.

The dial underside also needs more clearance for the full push stroke. Hold off on printing the dial. The display attachment, complete factory soldering and powered operation remain unverified.

**Hold the batch.** The electronic design, firmware and manufacturing data were revised and checked. No powered results or assembler acceptance are on file. PCB `b68f96476384`, schematic `cc9d8c38f1d9`, placement R3.

The 21 December 2026 JLCPCB quote included all 28 part numbers and 76 placements per board. R25 now matches the selected UNI-ROYAL 1206W4F1300T5E (C17914, 130 Ω, 1%, 250 mW). Routing, drill files and placement are unchanged. Stock was available at the time of the quote. The OLED still requires special handling and factory approval.

| Finding on Direct 01 | Change in Direct 02 | Before batch release |
|---|---|---|
| USB removal could collapse the display logic rail too early | D1 isolates C18/C19 from USB5. R25 limits charging. U6 senses USB5 independently of firmware. It asserts reset and U7 turns off the pump switch and bus pull-ups on undervoltage. | Capture reset, VDD, VBAT and VCC on active unplug, slow voltage loss and quick reconnect. Confirm discharge timing with the panel supplier. |
| Divider voltage at the reset pin had limited margin | D2 now requests release at U6 MR. R22 pulls the open-drain reset directly to the OLED rail. | Measure reset at R22 pad 1. Verify high ≥ 0.8 × VDD and low ≤ 0.2 × VDD. |
| Display blanking left the pump enabled, and diagnostics could relight during suspend | Both modes now send display-off and pump-disable commands, wait at least 120 ms and turn off the bias supply. Wake restarts initialization. | Check suspend current on a real host, both modes and repeated wakeups. |
| Flex attachment required special handling | Prepared a [factory approval sheet](assembly-review.pdf) requiring factory installation of all 76 components. | Confirm tail orientation, contact face, retention method and the solder process before ordering. |

## What passed

- Fresh [layout and parity](../hardware/checks/drc.rpt) and [electrical checks](../hardware/checks/erc.rpt) returned zero errors, warnings, unconnected pads or schematic differences. Default ignored checks are listed in the reports.
- [Board and CAM verification](../hardware/checks/verification.txt) covered 234 pin checks, 31 contact groups, 261 drill features, 395 copper probes, ten supply-pad proximity checks and all 11 manufacturing files. No opens, shorts or missing probes were reported.
- [Firmware simulations](../hardware/checks/simulation.txt) exercised 45 slots, diagnostic HID suppression, missing-display operation, idle, long and rapid suspension, held keys and interrupted startup. [Enclosure checks](../hardware/checks/fit-print.txt) include both new capacitor envelopes.
- The [power calculation](../hardware/checks/power.txt) estimates 162 ms to the 3.0 V reservoir threshold at 1 mA in the lowest modeled starting-voltage case. At 1.5 mA the estimate falls to 108 ms. These are reservoir estimates. Actual panel discharge time and allowable current must be measured.

An unexpected cable pull cannot rely on firmware to finish an I²C transaction. Hardware reset forces the panel off as the pump supply is disconnected. This emergency path differs from orderly command shutdown. Confirm it with the [panel maker's guidance](https://atta.szlcsc.com/upload/public/pdf/source/20231103/46D2C64E8B6339907535582F5378E168.pdf#page=20) and [first-board tests](testing.md). Check supply sequencing, inrush, data-line leakage, USB compliance, real mounting and mechanical tolerances. Return paths, EMC, solder yield and service life are unqualified.
