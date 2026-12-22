# Enclosure E for Value 07

Print the fit samples before a full set. Enclosure E has a new screen window and two posts that support the display module. Use its tray and cover together. The caps and dial are unchanged from Direct 03. A physical print and an assembled board still need to be tried together. See the [project status](../docs/status.md).

![Case and board separated](../renders/assembly.jpg)

## Start with the right files

Use the [3MF plates](plates/) for the correct count and orientation, or the [individual STLs](stl/) for custom placement. The plates contain geometry only. Choose a profile for your own printer. The virtual bed is 180 × 180 mm.

| Plate | Print | Material |
|---|---|---|
| 00 | Fit samples, ten objects | Use the intended material for each group |
| 01 | One tray, flat side down | Opaque |
| 02 | One cover, outer face down | Opaque |
| 03 | Fifteen main caps, faces down | Opaque |
| 04 | One dial, marked face down | Opaque |
| 05 | Three mode caps, faces down | Translucent |

For square keys use **both** Alt-02 and Alt-03 in place of 02 and 03. Each STL is a single part even when its filename ends in x15 or x3. The optional [display sample](stl/Fit-Display-off-board.stl) is a separate off-board window test. Keep it off the actual glass.

Use millimeters and 100% scale. A reasonable test profile is 0.4 mm nozzle, 0.16 mm layers, three perimeters, five top and bottom layers, no supports and 20% gyroid infill. Flatness and first-layer expansion matter. Expect roughly 135 g of PLA for a round set, before samples and waste. The case is 148 × 114 mm and about 33.7 mm high including the dial and optional feet.

## Read plate 00

Print the [fit sheet](../docs/fit-and-test.pdf) at 100% for a socket guide, a life-size outline of the screen, a test record and a full-size mounting template on page 3.

Viewed from above in the slicer, the back of the bed is at the top. Keep the pieces in order after removal.

| Back to front | Left | Center, default | Right |
|---|---:|---:|---:|
| Main socket across flats | 3.85 mm | 3.95 mm | 4.05 mm |
| Dial bore | 6.10 mm | 6.16 mm | 6.26 mm |
| RGB socket allowance | 0.12 mm | 0.25 mm | 0.38 mm |

The separate piece at the far right fits an M3 nut. Start with the loosest socket. Choose one that seats without force, returns freely and stays on the stem. The RGB socket is rectangular. Align it with the actuator. Keep the dial flat aligned with the shaft. If the center sample is unsuitable, replace the corresponding production part with the selected variant. Retest square caps separately.

[Print labels](labels/Stream-labels.svg) on thin sticker stock at actual size. See [hardware and assembly](../docs/assembly.md) for screws, feet and fitting order. The [fit results](../hardware/checks/recheck.txt) are virtual checks.

The caps, dial and other test pieces keep their earlier [slicer records](../hardware/checks/slice-checks.csv). The new tray, both covers and the display sample have been checked as closed solids without new overhangs. They have not been run through a slicer yet, so look at the preview before printing.


## Check the full span

Measure the six screw centers on the printed parts. The two columns are **130 mm** apart. The rows are **48 mm** apart, or **96 mm** from front to back. The outer keys are 92 mm apart across one row. Use calipers with two equal pins to check the pitch. Paper can stretch.

The scale check in [the test log](../hardware/checks/recheck.txt) tests independent ±0.10% size changes along X and Y. It assumes centered parts and straight screws. A simulated 0.8% shrink made a screw bind. Check each screw and nut without force. If a print is off, check the slicer units, material shrinkage, flatness and hole compensation before reprinting.
