# Direct 03 status

Direct 03 is the current prototype design. The file checks are complete. Factory assembly, physical fit and USB power still need to be confirmed on a real board.

## First-board checklist

Complete these checks before making a batch.

- [ ] The factory agrees to deliver **five fully soldered boards**. No loose OLED, controller, switches, encoder, tabs or headers for the buyer to solder. Confirm the flex attachment, adhesive thickness, controller edge joints and USB rail clearance on the [assembly drawing](assembly-review.pdf).
- [ ] The factory checks DS1 at the contact row, U1 at its edge lands, every polarity mark, ENC1 and the IC rotations. Confirm tool compensation and a real EC11N1525404 test fit. The tab envelope has about 0.005 mm of clearance in a conservative drill stress case before component variation.
- [ ] Confirm finished copper around all 219 vias. The [ring stress check](../hardware/checks/cam-limits.txt) found that enough drill enlargement, XY movement and copper loss together can break the ring. The factory needs to check its actual tooling and registration.
- [ ] Verify USB current and sequencing on a powered sample, including suspend, rapid reconnection and sudden power loss. The carrier alone can exceed the 2.5 mA design target during the sleep transition. [Electrical details](testing.md).
- [ ] Test the firmware with a real host. Check all 45 assignments, three lights, OLED, encoder and wake behavior. Measure the finished case, USB plug, lead lengths and every key with the actual prints.
- [ ] Recheck quantities, substitutions, tax, freight and any manual assembly surcharge. Stock can change. The [estimate](costs.csv) includes rail removal and excludes case hardware and programming.

Go ahead only with a manufacturer that can return the complete assembly. If the measured USB current or sequencing fails, revise the design before making a batch.

## Checks completed on files

| Check | Result |
|---|---|
| Four-layer Fabdesk board | 140 × 106 mm, 879 routed segments, 219 vias. [DRC](../hardware/checks/drc.rpt) and [ERC](../hardware/checks/erc.rpt) clean. |
| Schematic and fabrication | [365 contacts](../hardware/checks/cam-network.txt) including 10 isolated pins. 68 routed nets. Connectivity reconstructed from drilled copper on all four layers. |
| Assembly data | 30 order codes, 97 positions per board, all top. 456 CAM probes and 19 supply checks. [Design audit](../hardware/checks/design-review.txt). |
| Printed enclosure D | [15 closed STLs](../hardware/checks/fit-meshes-D.txt), 120 individual slices, 32 plate slices. The [fit model](../hardware/checks/assembly-fit.txt) checks nominal and shifted parts. |
| Controls | [Host simulation](../hardware/checks/simulate.txt) and [fault injection](../hardware/checks/stress.txt) exercise the application with simulated buses and HID. [120 independent virtual days](../hardware/checks/endurance/totals.json) returned equal press and release counts. |

These results concern the files and models. No production approval, USB compliance result or working sample is claimed.

## Revision history

| Revision | Notes |
|---|---|
| Direct 03 | Current. The encoder slots have an 11 mm center distance. The dial socket is relieved and R25 is 130 Ω. |
| Direct 02 | Replaced by Direct 03. The mounting slots on that PCB are too far apart for the two encoder tabs. Replace any saved links or manufacturing selections with the Direct 03 files. |
