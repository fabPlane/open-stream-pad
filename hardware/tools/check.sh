#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONPATH="$PWD/firmware${PYTHONPATH:+:$PYTHONPATH}"
python -c 'import sys; sys.exit(0 if __debug__ else "Enable Python assertions to run these checks")'
(cd JLCPCB && shasum -a 256 -c SHA256SUMS)
for item in review clearance cam_network cam_faults cam_corners cam_variation cam_limits power_check bus_check trace_budget fit_verify registration assembly_fit screen_fit usb_check simulate gesture_test display_reset_test jlc_limits; do
  echo "Running $item"
  python -u "design/$item.py"
done
python -u design/fault_tests.py --hours 1
if [ "${1:-}" = "--extended" ]; then
  python -u design/ground_plane.py .
  python -u design/cam_corners.py --sweep
  python -u design/cam_variation.py --sweep
fi
echo 'Offline checks finished. What a real board still has to show is in docs/status.md.'
