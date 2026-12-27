#!/bin/sh
# Build from a source checkout. uv downloads the local build inputs, not user data.
set -eu
cd "$(dirname "$0")"
command -v uv >/dev/null 2>&1 || { echo "Install uv to build from source." >&2; exit 1; }
[ "$(uname -sm)" = "Darwin arm64" ] || { echo "Use an Apple Silicon Mac." >&2; exit 1; }
export UV_NO_CONFIG=1
dest="$PWD/build"
mkdir -p "$dest"
uv python install --no-bin --install-dir "$dest/python" 3.13.18
py="$dest/python/cpython-3.13.18-macos-aarch64-none"
uv pip install --python "$py/bin/python3" --only-binary :all: --target "$dest/deps" \
  pyobjc-core==12.2.1 pyobjc-framework-Cocoa==12.2.1 pyobjc-framework-Quartz==12.2.1
"$py/bin/python3" -B build.py --python-root "$py" --deps "$dest/deps" "$@"
