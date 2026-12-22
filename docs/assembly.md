# Assemble the case

**Direct 03 prototype.** Start with a tested, completely soldered board. If the screen, controller, switches or encoder arrive loose, stop and resolve it with the assembler. The [factory drawing](assembly-review.pdf) identifies the intended positions. See the [project status](status.md).

## What to make and buy

| Quantity | Item |
|---:|---|
| 1 | Direct 03 board with all 97 parts installed, including the display and USB-C controller |
| 1 each | Printed tray, matching cover and dial grip |
| 15 | Printed round or square keycaps matched to the cover |
| 3 | Translucent printed mode caps |
| 6 each | M3 × 18 mm button-head machine screws, 2 mm hex drive, and standard M3 nuts, 5.5 mm across flats and 2.4 mm thick |
| 6 optional | Adhesive silicone feet, 8 mm diameter and 1.6 mm thick |
| 1 | USB-C data cable with a plug body no larger than 16 × 9 mm |

Use a 2 mm hex key, a ruler or calipers and the [fit samples](../enclosure/). The round keys are printed parts. The soldered Omron switches sit underneath. There are no individual LCD keycaps. The three buttons with RGB LEDs sit to the left of the shared OLED.

## Fit the parts

1. Inspect the soldering and finish the [open-board tests](testing.md) first. Disconnect USB. Measure protruding leads under the PCB. The model assumes at most 3.40 mm including solder. Check the tray for warping and remove print debris.
2. Test an M3 nut in the sample pocket. Fit all six nuts into the hex pockets on the desk side of the tray. Temporarily hold them with removable tape if needed.
3. Put the cover face down on supports at the edges. Leave clear space under the keys and at least 12 mm below the dial hole for the shaft. Insert the caps from the inside with their sockets up. The wider retaining lips stay under the cover.
4. Lower the disconnected board component-side down. Align the USB port with the rear opening, the dial shaft with its hole and each switch with its socket. Keep all pressure off the glass and flex. If anything resists, lift the board and realign it. The screws must never pull a misaligned part into place.
5. Fit the tray over the back of the board. Check the six holes and the USB slot. Hold the stack by the edges and turn it upright. Start the six screws from the top. Tighten a little at a time on opposite sides, stopping when seated. Check the threads reach the nuts and the board stays flat. Remove any tape.
6. Align the D-shaped dial grip. Seat it gently without loading the board. It must rotate, push and spring back without touching the lid. Test every cap for free travel. Add the six feet in the shallow recesses.
7. Check that the cable seats fully. Run [test mode](../firmware/) again with the lid fitted. Look for stuck keys, blocked OLED pixels or a tight USB opening. Unplug before making adjustments.

[Exploded view](../renders/assembly.jpg) · [USB opening](../renders/port.jpg) · [Square option](../renders/square.jpg)
