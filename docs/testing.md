# Value 07 first board tests

Physical tests are still to be done. Have a technician check a real sample with this plan before production. Use the [record sheet](fit-and-test.pdf). Keep the cover off for electrical testing. Do not connect a damaged assembly.

## 1. Inspect without power

- Compare the [assembly drawing](assembly-review.pdf) with the actual board. Check all 57 positions.
- Read the display module’s printed pin names. From the left they must be GND, VCC, SCL, SDA. Check that the module is level and its four pins are soldered on both boards.
- Inspect U1 flush seating, its 14 edge joints and USB shell clearance. Check IC pin 1 marks, the RGB common anodes and both encoder tabs.
- Check USB 5 V, 3.3 V, KEY_3V and OLED_3V for shorts to ground.

## 2. Measure complete USB input current

Use a protected, current-monitored USB data connection. Capture plug-in, startup, all banks, simultaneous held inputs, steady use, host sleep, rapid wake and disconnect. Repeat for both USB-C orientations and a low-voltage cable.

| Quantity | Model or target | Measurement needed |
|---|---|---|
| USB configuration | 100 mA in the supplied UF2 template | Read the live descriptor and measure total draw. |
| Active carrier | 65.2 mA average, 77.4 mA peak in the model | 22.6 mA remains for the XIAO at that peak. |
| First second of sleep | 0.73 mA average from the carrier. 3.34 mA if the display bus hangs at that moment | Time the host sleep signal and the D2 and D3 drops. |
| Settled sleep | 0.016 mA from the carrier, 1.8 to 4 mA estimated for the XIAO module | Measure the whole device against the applicable [USB suspend requirements](https://compliance.usb.org/index.asp?UpdateFile=Electrical), including the 2.5 mA target. |

The XIAO module is the main open question. Its battery charger is always powered from USB. If the complete device fails, revise the design before production.

## 3. Capture the supplies

| Probe | Check |
|---|---|
| U4.5 and U4.3 | D3 turns the display supply on. Expect 3.02 to 3.26 V, inside the module’s 2.8 to 3.3 V range. Check the rise, full-brightness load and discharge. |
| U12.6 and U1.3 | D2 enables the key and light supply after USB is configured. Check settling, discharge and backfeed. |
| R6.2 and R7.2 | Display bus levels, acknowledge, rise time and absence of backfeed with the supply off. |
| R16.1 and R17.1 | Key and light bus levels, overshoot and rise time. |

Check the display on a port as low as 4.40 V, through a slow supply dip and after a sudden unplug. The firmware keeps the display supply off for at least 120 ms before a restart.

## 4. Exercise the controls

1. Follow the [firmware guide](../firmware/). Start in test mode. Check keys 1–15 in row order in all three banks, the RGB indication, dial direction, push, mode lock and display sleep after 60 seconds.
2. Verify waking, held inputs across resume and a long hold of an active bank to restart the display.
3. Reconnect in normal mode. Use a safe HID event viewer. Compare every press and release to [the map](../firmware/CIRCUITPY/banks.json). Test volume, mute and simultaneous keys.
4. Check the [case](assembly.md) with the actual board and repeat the control and USB tests after closing it. Stop for any rubbing, blocked pixels, forced connection or heat.

## What the host tests cover

The [test log](../hardware/checks/recheck.txt) runs the application with mock USB, pins, clock and buses. It injects lost replies, stale lights, delayed keys, suspend, retry and 400 silent display resets. A [separate sweep](../hardware/checks/gesture-sweep.txt) checks 56,736 presses at 10-microsecond steps. [24 simulated days](../hardware/checks/endurance/days.csv) ran the same firmware with different inputs. They produced **502,654,510 scans** and **5,178,426 matched press and release pairs**. No simulation proves physical solder quality, bus timing, current, optical alignment or long-term reliability.
