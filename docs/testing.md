# Direct 03 first article

Physical tests are still to be done. Have a technician check a real sample with this plan before production. Use the [record sheet](fit-and-test.pdf). Record the assembly lot, board ID, firmware hashes, cable, host, instruments and results. Keep the cover off for electrical testing. Do not connect a damaged assembly.

## 1. Inspect without power

- Compare the [assembly drawing](assembly-review.pdf) with the actual board. Check all 97 positions. Inspect the OLED contact side, pin 1, all 30 joints, insulation, retention and glass height under magnification. No flex creasing or panel pressure.
- Inspect U1 flush seating, 14 castellated joints, isolated underside and USB shell clearance. Check D1 cathode, positive capacitor terminals, IC pin 1 marks, RGB common anodes, R25 C17914 and the two soldered encoder tabs. Check supply-to-ground resistance for shorts. Account for the reservoir charging.
- Plan probe access on the component pads with power off. Use high-impedance probes and a short ground reference. Avoid probing the OLED flex.

## 2. Measure complete USB input current

Use a protected, current-monitored USB data connection. Keep the host clear of live recording or streaming shortcuts. Capture plug-in, enumeration, display startup, all banks, simultaneous held inputs, steady use, host suspend, rapid resume and disconnect. Repeat for both USB-C orientations and a low-voltage cable. Record voltage at U1 pin 14.

| Quantity | Model or target | Measurement needed |
|---|---|---|
| USB configuration | 100 mA in the supplied UF2 template | Read the live descriptor and measure total draw including XIAO, LEDs, charger and transient loads. |
| Active carrier | 68.69 mA average, 80.92 mA peak in the model | Only 19.08 mA remains against the template at that peak. Check the XIAO and combined load. |
| Suspend entry | R30 and held dial push alone draw an estimated 3.546 mA while D2 stays high | Time the host suspend indication, actual load and D2 drop. Repeat with the dial held and with the RGB bus unavailable. |
| After D2 falls | About 0.067 mA from the modeled carrier | Measure the whole device against the applicable [USB suspend requirements](https://compliance.usb.org/index.asp?UpdateFile=Electrical), including the 2.5 mA target. |

The initial transition exceeds the instantaneous design target in the held-dial model. A steady reading after shutdown cannot clear this issue. If the complete device fails, revise the design before production. Do not shorten the OLED delays to obtain a lower reading.

## 3. Capture the rails

| Probe | Check |
|---|---|
| U1.3 and U12.6 | D2 enables the key supply only after host configuration. Check settle, discharge and backfeed on both buses. |
| C18 positive and U4.5 | Check reservoir startup, display logic and loss of USB. The modeled logic range is 2.912–3.105 V. |
| U1.4, C7.1, U8.1 | D3 requests bias after at least 750 ms. Check actual VBAT in the panel operating range, the reset edge and time before the first OLED command. |
| C8.1, C7.1 and U4.5 | Check display-off and pump-off, then at least 120 ms to bias removal and another 120 ms before releasing D2 when shutting down from active. Capture actual discharge. |
| R6.1, R7.1, R16.1 and R17.1 | Confirm bus logic levels, ACK, overshoot, rise times and absence of backfeed with power removed. Test actual U2 register readback. |

The [power model](../hardware/checks/power_check.txt) gives about 94 ms to 3.0 V at one low-input corner, versus about 186 ms under the alternate load assumption. Abrupt unplug is different from software shutdown. Check the [panel power sequence](https://datasheet.lcsc.com/datasheet/pdf/cd98e387b838369a14c7d2a4054d6afb.pdf#page=20) and [charge pump sequence](https://files.waveshare.com/upload/f/f0/SSD1315_1.1.pdf#page=24) on an oscilloscope.

## 4. Exercise the controls

1. Follow the [firmware guide](../firmware/). Start in test mode. Check keys 1–15 in row order in all three banks, the RGB indication, dial direction, push, mode lock and OLED sleep after 60 seconds.
2. Verify waking, held inputs across resume and a long hold of an active bank to refresh the display. A reset between I²C checks can leave the OLED dark even when it acknowledges commands.
3. Reconnect in normal mode. Use a safe HID event viewer. Compare every press and release to [the map](../firmware/CIRCUITPY/banks.json). Test volume, mute and simultaneous keys. No stuck reports or unexpected shortcuts are acceptable.
4. Check the [case](assembly.md) with the actual board and repeat the control and USB tests after closing it. Stop for any rubbing, blocked pixels, forced connection or heat.

## What the host tests cover

The [simulation](../hardware/checks/simulate.txt) runs the application with mock USB, pins, clock and buses. [Injected faults](../hardware/checks/stress.txt) include lost replies, stale mode indications, delayed keys, suspend and retry. The [timing tests](../hardware/checks/gesture_test.txt) exercise release bounce and varied bus latency. A [separate sweep](../hardware/checks/gesture-sweep.txt) checks 56,736 presses at 10-microsecond phase increments. The [OLED reset tests](../hardware/checks/display_reset_test.txt) compare full frame buffers. A simulated day exercises an accelerated clock. No simulation proves physical solder quality, bus timing, current, optical alignment or long-term reliability.

The [120 independent virtual days](../hardware/checks/endurance/days.csv) ran the same firmware with different input sequences. They produced **2,690,007,055 scans** and **26,284,472 matched press and release pairs**. This checks report balance and recovery. It cannot demonstrate the host recognized every shortcut or predict a physical failure rate. [Totals](../hardware/checks/endurance/totals.json) · [Code fingerprints](../hardware/checks/endurance/hashes.json).
