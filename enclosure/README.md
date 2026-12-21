# Print the Direct 02 case (enclosure B)

> [!CAUTION]
> **Do not order Direct 02.** The two mounting slots for the volume encoder (ENC1) are too far apart. The encoder may not seat on the PCB. This affects all Direct 02 fabrication files, including the R25 update. Hold any saved quote and wait for a corrected revision. [Read the engineering notice.](../docs/status.md)

Start with [the fit tests](fit-tests/), then print the [round case and caps](round/). The [square lid and keys](square/) are optional. [Label sheets](labels/) print at 100%.

Use millimeters. The 148 × 114 mm enclosure fits the 140 × 106 mm Direct 02 design in CAD. The tray and lid are 20 mm high together, or 32.7 mm to the top of the dial. Each STL contains one physical piece. The default round version requires the following quantities.

| File | One device | Five devices |
|---|---:|---:|
| [01-Tray.stl](round/01-Tray.stl) | 1 | 5 |
| [02-Direct-round.stl](round/02-Direct-round.stl) | 1 | 5 |
| [03-Round-x15.stl](round/03-Round-x15.stl) | 15 | 75 |
| [04-Dial-x1.stl](round/04-Dial-x1.stl) | 1 | 5 |
| [05-Translucent-bank-x3.stl](round/05-Translucent-bank-x3.stl) | 3 | 15 |

Use tough opaque resin or PETG for the enclosure. Use translucent neutral material for the bank caps. The 14 STL meshes passed volume and watertightness checks. Print one set of socket samples and a lid first. The optional square caps go with the Alt-OLED-square lid. The default keys have 3.95 mm square sockets for the Omron stems. The dial has a relieved D bore. Fit-Bank suffixes give extra clearance over the 5.4 × 3.7 mm head. Static labels in Stream-labels.svg are optional.

Allow six M3 × 16 mm button-head screws suited to plastic, up to four 8 mm adhesive feet and a slim USB-C data cable per device. Test the nominal 2.56 mm plastic pilots in the bare tray and match the thread to the print. Do not force screws, caps or the dial. Verify the case with one physical board before duplicating.

Flash and test the board while it is accessible. Unplug USB. Place the board on the six bosses with the USB connector at the rear. Verify pin clearance under the PCB, seat the lid, then tighten evenly by hand. The cover must not touch the OLED. Fit the keys, bank caps and dial after the lid. Test every control for free return. Check the screen from the actual desk viewing angle, cable fit, light spread and dial travel. These parts and the installation are outside the PCB quote.

The two new capacitors C18 and C19 fit both lids within a 7.4 × 7.4 × 6.2 mm envelope each. Check actual installed height before tightening the lid.

## Check the new lid before printing the whole case

1. Print [Fit-Display-off-board.stl](fit-tests/Fit-Display-off-board.stl) and the [Display-check.svg](fit-tests/Display-check.svg) card at 100% scale. Verify its 50 mm line. The sample uses the same flared window as both lids. Set the narrow bevel toward the rear and align the sample with the dotted outline. Use two 1.35 mm shims under its bottom rim on paper only. Check the full green rectangle from your normal desk angle. Keep this loose part off the PCB and glass.
2. The integrated light well stops 2.60 mm above the board. The assumed glass and adhesive envelope is 1.70 mm, giving 0.90 mm nominal clearance. Check the actual height and flatness before closing. The CAD sight test assumed a 1.25 mm image plane and 0.25 mm placement allowance. It cleared 40° toward the front and 28° to either side, measured separately from perpendicular. This tests geometry only.
3. For filament printing, keep the tray floor on the bed. The lid, caps and dial are exported face down. Start with 0.16–0.20 mm layers and three perimeter lines. Review the slicer preview at the screen slope, socket ceilings, recessed dial mark and foot pockets. Adjust bridging and supports for your printer. Do not let support residue or first-layer spread narrow the holes.
4. The three light buttons share a shallow engraved outline. The round lid includes deeper rims below the key holes. Use a matte, opaque finish around the display. Apply a contrasting paint dot or line in the dial recess if desired. Keep paint away from sockets and moving clearances.
5. The assembled preview is for appearance. Print the individual STLs. Production is on hold pending electrical, assembly and powered tests.
