#!/bin/sh
# Warped images through the Cairo host, from C and saved IR.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$repo/tests/toolchain.sh"
work="$repo/build/scratch/cairo-mesh"
mkdir -p "$work/fixtures"
unset DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS SESSION_MANAGER
export HARMONY_DESKTOP_RECOVERY=0 YUE_DESKTOP_RECOVERY=0
python3 - "$work/fixtures" <<'PY'
from pathlib import Path
from PIL import Image
import sys
image = Image.new('RGBA', (2, 2))
image.putdata([(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255)])
image.save(Path(sys.argv[1]) / 'mesh.png')
Image.new('RGBA', (6, 1), (255, 255, 255, 128)).save(Path(sys.argv[1]) / 'sampling.png')
feather = Image.new('RGBA', (6, 1))
feather.putdata([(81, 143, 103, alpha) for alpha in (0, 255, 255, 255, 255, 0)])
feather.save(Path(sys.argv[1]) / 'feather.png')
PY
libs="$(pkg-config --libs cairo freetype2 pangocairo fontconfig glib-2.0) -ldl -lm -lpthread"
source="$repo/tests/cairo_mesh_test.zi"
"$ziran" ir --project --root "$repo/tests" -o "$work/ir" "$source"
for form in source saved; do
    input=$source; root=$repo/tests
    if test "$form" = saved; then input=$work/ir/cairo_mesh_test.zir; root=$work/ir; fi
    output=$work/c-$form
    rm -f "$output/entry.c"
    "$ziran" build --project --root "$root" --target=c \
        --entry cairo_mesh_test:main --prune-stale -o "$output" "$input"
    "${CC:-cc}" -std=c11 -O2 -I"$ziran_root/include" -I"$output" \
        "$output"/*.c $libs -o "$output/test"
    timeout 3s "$output/test" "$work/fixtures"
done
