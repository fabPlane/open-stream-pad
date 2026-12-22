# Assemble the case

**Value 07 prototype.** Start with a tested, completely soldered board. The [factory drawing](assembly-review.pdf) identifies the intended positions. See the [project status](status.md).

## Solder the display yourself

Skip this section if the factory fitted the display.

You need a 0.96-inch, 128 × 64, I²C OLED module with four pins and a 4-pin, 2.54 mm header.

1. **Check the pin order.** Glass up and pins at the top, it must read **GND, VCC, SCL, SDA** from the left. Many look-alikes read VCC, GND, SCL, SDA. Those would get power backwards and can be destroyed.
2. Check the size and address. The case is made for a 27.3 × 27.8 mm module such as HS96L03W2C03 with an SSD1315 at address 0x3C. A same-size SSD1306 module at 0x3C should also work. Neither has been tested on a real board yet. 1.3-inch and SH1106 modules do not fit.
3. Unplug USB. Put the header in J1 from the top with its plastic body flat on the board. Solder one pin, check it stands straight, then solder the other three.
4. Put the module on the pins, glass up, level and square to the board edge. Solder one pin, check again, then solder the rest.
5. A standard header fits the case either way round. Trim any pin that sticks out more than 4.6 mm under the board or 4.9 mm above the module. Check that no neighboring pins are bridged before connecting power.

## What to make and buy

| Quantity | Item |
|---:|---|
| 1 | Value 07 board with all 57 parts installed, including the display and USB-C controller |
| 1 each | Printed tray, matching cover and dial grip |
| 15 | Printed round or square keycaps matched to the cover |
| 3 | Translucent printed mode caps |
| 6 each | M3 × 18 mm button-head machine screws, 2 mm hex drive, and standard M3 nuts, 5.5 mm across flats and 2.4 mm thick |
| 6 optional | Adhesive silicone feet, 8 mm diameter and 1.6 mm thick |
| 1 | USB-C data cable with a plug body no larger than 16 × 9 mm |

Use a 2 mm hex key, a ruler or calipers and the [fit samples](../enclosure/). The round keys are printed parts. The soldered Omron switches sit underneath. There are no individual LCD keycaps. The three buttons with RGB LEDs sit to the left of the shared OLED.

## Fit the parts

1. Inspect the soldering and finish the [open-board tests](testing.md) first. Disconnect USB. Measure protruding leads under the PCB. The model assumes at most 3.40 mm including solder, and 4.60 mm at the display header. Check the tray for warping and remove print debris.
2. Test an M3 nut in the sample pocket. Fit all six nuts into the hex pockets on the desk side of the tray. Temporarily hold them with removable tape if needed.
3. Put the cover face down on supports at the edges. Leave clear space under the keys and at least 12 mm below the dial hole for the shaft. Insert the caps from the inside with their sockets up. The wider retaining lips stay under the cover.
4. Lower the disconnected board component-side down. Align the USB port with the rear opening, the dial shaft with its hole and each switch with its socket. Keep all pressure off the glass. If anything resists, lift the board and realign it. The screws must never pull a misaligned part into place.
5. Fit the tray over the back of the board. Check the six holes, the USB slot and the two posts that pass through the board under the display. The posts must not push on the display. Hold the stack by the edges and turn it upright. Start the six screws from the top. Tighten a little at a time on opposite sides, stopping when seated. Check the threads reach the nuts and the board stays flat. Remove any tape.
6. Align the D-shaped dial grip. Seat it gently without loading the board. It must rotate, push and spring back without touching the lid. Test every cap for free travel. Add the six feet in the shallow recesses.
7. Check that the cable seats fully. Run [test mode](../firmware/) again with the lid fitted. Look for stuck keys, blocked OLED pixels or a tight USB opening. Unplug before making adjustments.

[Exploded view](../renders/assembly.jpg) · [USB opening](../renders/port.jpg) · [Square option](../renders/square.jpg)
