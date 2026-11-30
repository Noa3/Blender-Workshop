#!/bin/sh
# Run the documented Blender CLI in a fresh process with all user/cache writes isolated.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)
cd "$ROOT"
export TMPDIR="$ROOT/.runtime/tmp" XDG_CACHE_HOME="$ROOT/.runtime/cache" XDG_CONFIG_HOME="$ROOT/.runtime/config" BLENDER_USER_RESOURCES="$ROOT/.runtime/blender-user" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$BLENDER_USER_RESOURCES"
script=$1
shift
exec blender -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 --python "evidence/$script" -- evidence "$@"
