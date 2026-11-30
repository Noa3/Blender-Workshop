#!/bin/sh
# Run from anywhere. Each material/camera pass uses its own clean Blender process.
set -eu
cd "$(dirname "$0")/.."
sh evidence/blender_probe.sh check_api.py
sh evidence/blender_probe.sh daymark.py smooth 0 registration
for variant in smooth panel untuned; do
    for yaw in -12 0 12; do
        for mode in beauty ids; do
            sh evidence/blender_probe.sh daymark.py "$variant" "$yaw" "$mode"
        done
    done
done
sh evidence/blender_probe.sh daymark.py panel 0 no-hull
sh evidence/blender_probe.sh daymark.py panel 0 two-ids
sh evidence/blender_probe.sh reopen.py
