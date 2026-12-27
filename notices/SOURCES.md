# Runtime notices

## CPython 3.13.18

The Apple Silicon build uses [python-build-standalone 20261215](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215).
The interpreter, libpython, and standard library LICENSE.txt match the files in the upstream stripped archive byte for byte.

- Binary distribution [install_only_stripped](https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-aarch64-apple-darwin-install_only_stripped.tar.gz), SHA-256 `d48c41b0e03bb060c3a87e18b00e4b1947671fb0286fa6c9066e1637f40c82c8`
- Notices [pgo+lto full archive](https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-aarch64-apple-darwin-pgo%2Blto-full.tar.zst), SHA-256 `6ad47cac88184b0b23167ac7554c3a11f73f455c0df8420f4c32ec18a992759a`

The original notices correspond to the interpreter and library dependencies identified in the full distribution's PYTHON.json. This app omits Tcl/Tk, development tools, package installers, tests, and unnecessary example files. It removes interpreter directives from importable Python modules and retains only runtime configuration fields in CPython's generated sysconfig data.

## PyObjC 12.2.1

[pyobjc-core 12.2.1 source distribution](https://pypi.org/project/pyobjc-core/12.2.1/#files), SHA-256 `7a7b9b018402342cf32bf1956366896350fbe5c0478cb3ef59778f77abed7f07`

LICENSE.pyobjc.txt is the unmodified License.txt from that distribution. The PyObjC Cocoa and Quartz framework wheels of the same version supply identical license texts. The libffi notice accompanies them here.
