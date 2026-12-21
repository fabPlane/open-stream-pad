# Direct 02 • test one assembly first

Keep the lid off. Do not connect a visibly damaged board. An electronics technician should inspect the 30 flex joints, glass retention, XIAO seating, polarity, switch joints and dial tabs. Check for power-to-ground shorts with power disconnected. Never probe adjacent flex contacts with a live, uninsulated tip.

Check that the D1 stripe and both electrolytic positive pads face left with USB at the rear. Allow C18/C19 to discharge before handling the board. Measure residual voltage at C11 pad 2. Avoid shorting charged capacitors.

## Load the firmware over USB

1. Use a current-limited USB data test setup. Connect a data-capable USB-C cable. Check the 3.3 V module supply and screen logic rail near 3.04 V. Stop on unexpected heating, a short or unstable power.
2. Double-tap the XIAO reset button to enter its UF2 bootloader. Verify the actual device and bootloader before copying anything. See [Seeed’s instructions](https://wiki.seeedstudio.com/XIAO-BLE_CircutPython/). The [CircuitPython build](https://circuitpython.org/board/Seeed_XIAO_nRF52840_Sense/) uses the family name **Sense**. The purchased board is the standard XIAO nRF52840. Confirm compatibility with the shipped revision. Do not install the old Waveshare UF2.
3. Copy [XIAO.uf2](../firmware/runtime/XIAO.uf2) to the boot drive. Wait for CIRCUITPY. Copy all files from [firmware](../firmware/CIRCUITPY/) to its root, with code.py last. Safely eject. Use the matching Direct 02 files. Older firmware releases reset too briefly for U6.
4. Hold down the volume dial while reconnecting USB. Release when **TEST MODE** appears. This mode suppresses keyboard and media reports until the next boot. Press keys 01–15, row by row. Check all three bank lights, the matching screen indicator, both turn directions and the dial click. The screen should sleep after 60 seconds. Reconnect without pressing the dial to leave test mode.
5. Verify USB enumeration and all 45 shortcuts in a safe test application with no live stream or recording active. A bank tap selects it. Holding the active bank for at least 0.75 seconds and releasing toggles bank lock. Turning controls host volume and pressing toggles host audio mute. A shortcut such as F13 needs a corresponding app binding.
6. Measure the switched OLED supply at C7 after startup. Target roughly 3.79 V, within 3.5–4.2 V. Check OLED reset, pump startup, image retention, both USB-C orientations, maximum current, inrush, reconnect, unplug, suspend and resume. Verify actual USB current limits and every mechanical fit before accepting additional boards. A screen that stays blank is a failed test even if the keyboard works.

Keep a record for each unit. The expected commands are in [banks.json](../firmware/CIRCUITPY/banks.json). The screen reports the command sent, not the state of the host app.

## Record the display sequence

Use high-impedance probes on component pads referenced to board ground. Connect them while unpowered. Do not probe the flex directly.

| Point | Expected behavior |
|---|---|
| C11 pad 2 | VKEEP charges through R25 and D1. Verify it stays above 3.0 V for at least 100 ms after pump cutoff, and record actual panel discharge. |
| C6 pad 1 and R22 pad 1 | OLED logic near 3.04 V. Reset stays low through boot, then reaches at least 0.8 × logic voltage. Low must be at most 0.2 × logic voltage. |
| C7 pad 1 and C8 pad 1 | VBAT near 3.79 V when enabled. Capture both VBAT and generated VCC collapsing after pump disable. The panel must discharge before loss of VDD. |
| R6 and R7 pad 1 | Check I²C levels and rise times during operation. Look for backfeeding on power loss. |

1. Capture power-up and a 60-second idle transition. Decode AE followed by 8D 10 at address 0x3C, then verify at least 120 ms before the switch turns off. Check wake on the next action.
2. Suspend and resume the host in normal and test modes. Verify that the screen and lamps stay off throughout extended suspension and the first press after resume works. Check rapid transitions and a key held across resume.
3. With the panel active, unplug USB and repeat with a controlled slow voltage ramp. Trigger on falling reset. Check cut-off, logic hold-up, residual VCC/VBAT, replug behavior and reset timing. The hardware trip is nominally 4.265 V. Try a weak cable and record the minimum reliable restart voltage.
4. Confirm current at insertion, enumeration, worst-case operation, idle and USB suspension. The new branch alone can briefly draw up to about 41 mA under the 5.25 V model. Check the actual host descriptor and USB limits. Hold release if any waveform, operation or mechanical check fails.
