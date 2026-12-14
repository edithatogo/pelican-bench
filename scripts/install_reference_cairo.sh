#!/usr/bin/env bash
# Build the reviewed native renderer separately from the host's Homebrew Cairo.
set -euo pipefail
if [[ "$#" != 2 || "$(uname -s)" != Darwin ]]; then
  printf '%s\n' 'Usage on macOS: install_reference_cairo.sh NEW_ABSOLUTE_PREFIX EVIDENCE_DIRECTORY' >&2
  exit 2
fi
PB_CAIRO_PREFIX="$1"
PB_CAIRO_EVIDENCE="$2"
if [[ "$PB_CAIRO_PREFIX" != /* || -e "$PB_CAIRO_PREFIX" || -L "$PB_CAIRO_PREFIX" ]]; then
  printf '%s\n' 'Choose a new absolute Cairo prefix.' >&2
  exit 2
fi
PB_CAIRO_BUILD="$(mktemp -d -t pelicanbench-cairo-XXXXXX)"
trap 'rm -rf "$PB_CAIRO_BUILD"' EXIT
mkdir -p "$PB_CAIRO_EVIDENCE"
PB_CAIRO_ARCHIVE="$PB_CAIRO_BUILD/cairo-1.18.4.tar.xz"
PB_CAIRO_SHA256=445ed8208a6e4823de1226a74ca319d3600e83f6369f99b14265006599c32ccb
# Published at https://cairographics.org/news/cairo-1.18.4/ and corroborated by
# Homebrew/core revision 4fa76f6198c9a5e8e7a59e074bc69c6bbb30aba4.
curl --fail --location --proto '=https' --tlsv1.2 \
  https://cairographics.org/releases/cairo-1.18.4.tar.xz --output "$PB_CAIRO_ARCHIVE"
python - "$PB_CAIRO_ARCHIVE" "$PB_CAIRO_SHA256" <<'PYHASH'
import hashlib
import sys
from pathlib import Path

actual = hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
if actual != sys.argv[2]:
    raise SystemExit('Cairo source archive hash mismatch')
print(f'Verified Cairo source SHA256: {actual}')
PYHASH
tar -xf "$PB_CAIRO_ARCHIVE" -C "$PB_CAIRO_BUILD"
uv venv "$PB_CAIRO_BUILD/tools" --python "$(command -v python)"
uv pip install --python "$PB_CAIRO_BUILD/tools/bin/python" meson==1.10.0 ninja==1.13.0
export PATH="$PB_CAIRO_BUILD/tools/bin:$PATH"
CC="$(xcrun --sdk macosx --find clang)"
SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
PB_CAIRO_SDK_VERSION="$(xcrun --sdk macosx --show-sdk-version)"
if [[ "$SDKROOT" != /* || ! -d "$SDKROOT" ]]; then
  printf '%s\n' 'Selected macOS SDK is unavailable.' >&2
  exit 2
fi
PB_CAIRO_LZO_PREFIX="$(brew --prefix lzo)"
PB_CAIRO_LZO_INCLUDE="$PB_CAIRO_LZO_PREFIX/include"
if [[ ! -f "$PB_CAIRO_LZO_INCLUDE/lzo/lzo2a.h" || ! -f "$PB_CAIRO_LZO_INCLUDE/lzo/lzoconf.h" ]]; then
  printf '%s\n' 'Selected LZO headers are unavailable.' >&2
  exit 2
fi
export CC SDKROOT PB_CAIRO_SDK_VERSION
export PB_CAIRO_LZO_INCLUDE
export PKG_CONFIG_PATH="$PB_CAIRO_LZO_PREFIX/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
# lzo2.pc supplies include/lzo, while its headers also include <lzo/lzoconf.h>.
export CFLAGS="${CFLAGS:+$CFLAGS }-isysroot \"$SDKROOT\" -I\"$PB_CAIRO_LZO_INCLUDE\""
export LDFLAGS="${LDFLAGS:+$LDFLAGS }-isysroot \"$SDKROOT\""
printf 'Selected macOS SDK: %s (%s)\n' "$SDKROOT" "$PB_CAIRO_SDK_VERSION"
meson setup "$PB_CAIRO_BUILD/build" "$PB_CAIRO_BUILD/cairo-1.18.4" \
  --prefix "$PB_CAIRO_PREFIX" --libdir lib --buildtype release \
  --default-library shared --wrap-mode nofallback \
  -Dfontconfig=enabled -Dfreetype=enabled -Dpng=enabled -Dquartz=enabled -Dlzo=enabled \
  -Dxlib=disabled -Dxcb=disabled -Dglib=disabled -Dtests=disabled -Dgtk_doc=false
meson compile -C "$PB_CAIRO_BUILD/build"
meson install -C "$PB_CAIRO_BUILD/build"
cp "$PB_CAIRO_BUILD/build/meson-logs/meson-log.txt" "$PB_CAIRO_EVIDENCE/meson-log.txt"
for PB_CAIRO_INFO in buildoptions compilers dependencies; do
  cp "$PB_CAIRO_BUILD/build/meson-info/intro-$PB_CAIRO_INFO.json" "$PB_CAIRO_EVIDENCE/$PB_CAIRO_INFO.json"
done
python - "$PB_CAIRO_PREFIX" "$PB_CAIRO_EVIDENCE" "$PB_CAIRO_SHA256" <<'PYRECEIPT'
import ctypes
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

prefix, evidence, source_hash = sys.argv[1:]
library = (Path(prefix) / 'lib/libcairo.2.dylib').resolve(strict=True)
cairo = ctypes.CDLL(str(library))
cairo.cairo_version_string.restype = ctypes.c_char_p
actual = cairo.cairo_version_string().decode('ascii')
if actual != '1.18.4':
    raise SystemExit(f'Built Cairo runtime mismatch: {actual}')
record = {
    'schema_version': '1.0.0',
    'status': 'native-build-verified',
    'observed_at': datetime.now(UTC).isoformat().replace('+00:00', 'Z'),
    'platform': platform.platform(),
    'machine': platform.machine(),
    'source_url': 'https://cairographics.org/releases/cairo-1.18.4.tar.xz',
    'source_sha256': source_hash,
    'builders': {name: importlib.metadata.version(name) for name in ('meson', 'ninja')},
    'sdk': {'path': os.environ['SDKROOT'], 'version': os.environ['PB_CAIRO_SDK_VERSION']},
    'lzo_include': os.environ['PB_CAIRO_LZO_INCLUDE'],
    'cairo_version': actual,
    'library_path': str(library),
    'library_sha256': hashlib.sha256(library.read_bytes()).hexdigest(),
    'dynamic_dependencies': subprocess.run(
        ['otool', '-L', str(library)], check=True, capture_output=True, text=True
    ).stdout,
    'benchmark_qualified': False,
}
output = Path(evidence) / 'receipt.json'
with output.open('x', encoding='utf-8') as stream:
    json.dump(record, stream, indent=2, sort_keys=True)
    stream.write('\n')
print(json.dumps(record, sort_keys=True))
PYRECEIPT
