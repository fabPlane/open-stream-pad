#!/bin/bash
# Runs every offline test on a temporary copy arranged like the Fabdesk project. Needs hardware/design/requirements.txt.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cp -R "$here/hardware" "$work/pad"
cp -R "$here/manufacturing" "$work/pad/JLCPCB"
cp -R "$here/enclosure/stl" "$work/pad/Print"
cp -R "$here/firmware/CIRCUITPY" "$work/pad/firmware"
cp -R "$here/firmware/runtime" "$work/pad/usb"
rm "$work/pad/JLCPCB/README.md"
bash "$work/pad/tools/check.sh" "$@"
