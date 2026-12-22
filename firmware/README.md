# Set up the shortcut pad

The Seeed XIAO nRF52840 runs CircuitPython and appears as a USB keyboard and media control device. No desktop driver is included. Start in test mode to avoid triggering shortcuts. Check [power and assembly](../docs/testing.md) first.

## Install

1. Use the exact XIAO nRF52840, C17209540, and a USB-C data cable. Confirm bootloader 0.6.1 or newer. Check the [CircuitPython board notes](https://circuitpython.org/board/Seeed_XIAO_nRF52840_Sense/) before flashing. This runtime is shared with the Sense variant. The BOM uses the standard board.
2. With the case open, double-tap the XIAO reset button to enter the bootloader. Back up any existing files. Copy [XIAO.uf2](runtime/XIAO.uf2) to the bootloader drive. Wait for **CIRCUITPY** to appear.
3. Copy the six files **inside** [CIRCUITPY](CIRCUITPY/) to the root of that drive. Copy code.py last. Eject the drive and unplug.
4. Hold the volume dial down, plug in and keep holding through startup. Release once test mode is active. Try each key. The display shows key numbers and the USB serial console prints bank and key numbers. This mode sends no keyboard or media reports. Reconnect with the dial released to exit.

## Use

- Tap a mode button for Stream, Edit or Studio. Wait for the matching light. The 15 keys send that mode’s shortcuts.
- Hold the active mode for about one second and release to lock or unlock it. The light pulses while locked. Holds from 0.75 to under 2.5 seconds toggle the lock. A short gap before the three-second refresh avoids switching the lock accidentally.
- If the OLED goes blank unexpectedly, hold the active mode for more than three seconds and release. Wait for a full restart. The first two mode buttons have a direct recovery path even if the key expander fails. An unlocked pad may select the button you hold.
- Turn the dial for volume. Press for **system mute**. This is separate from the first Stream key, which sends F13 for a microphone shortcut in your app.
- The screen sleeps after a minute. A key press can wake it **and send its action**. Tap the active mode if you only want to wake the screen.
- If the RGB controller does not confirm the requested light, macro keys pause. Release the keys, wait for the light and reselect your mode. A key held during recovery must be pressed again. If the fault persists, disconnect and check the board.

## Edit

Save a layout on the [website](https://claude.ai/artifact/FGnbiLGNkh1FTLCgxxZKTJ) or edit [banks.json](CIRCUITPY/banks.json). Keep three arrays of 15 entries in row order. The action is the label. The send field is a supported HID command. Copy the file to CIRCUITPY, eject and restart. Bind the same shortcuts in OBS, your editor or another app. Avoid duplicate global shortcuts.

Supported names are F1 through F24, Shift F1 through Shift F24, Numpad 0 through Numpad 9, Prev Track, Next Track, Play/Pause, Volume Up, Volume Down, Mute and Stop. Labels use up to ten uppercase letters, digits, spaces, hyphens or slashes. [colors.json](CIRCUITPY/colors.json) contains three RGB triples from 0 to 255. Use at least one nonzero channel per mode. Firmware bounds the total duty.

The OLED shows the last local action, without feedback from the computer. An acknowledged LED register write cannot verify actual light output. The display settings are sent again every five seconds, so a screen that resets by itself should come back. This version has been exercised with simulated devices. A physical test is still required.
