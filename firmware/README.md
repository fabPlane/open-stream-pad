# Firmware

The pad sends USB keyboard and media commands. Each mode has 15 keys. The display shows the last command sent. Your apps control what happens next.

1. [Check the first board](../docs/testing.md) and confirm the shipped XIAO revision and bootloader work with the supplied [CircuitPython runtime](runtime/).
2. After installing CircuitPython, copy the **contents** of [CIRCUITPY](CIRCUITPY/) to the drive with that name. Copy `code.py` last.
3. To test without sending shortcuts, hold the dial while connecting USB. Release it when the screen shows **TEST MODE**. Reconnect normally to exit.

## Customize

- [banks.json](CIRCUITPY/banks.json) lists Stream, Edit and Studio in that order. Keys run left to right, starting at the top. Change `action` for the screen label and `send` for the shortcut.
- [colors.json](CIRCUITPY/colors.json) sets the red, green and blue values of each mode light.
- [controls.py](CIRCUITPY/controls.py) lists supported shortcuts and media commands. The default Stream mic key sends F13. Bind F13 to microphone mute in your streaming app.

Tap a mode button to switch. Hold the active button for at least 0.75 seconds and release it to lock or unlock the mode. Turn the dial for volume. Clicking it toggles computer audio mute.
