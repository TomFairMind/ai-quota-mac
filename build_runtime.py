"""Bundle CPython 3.13 and its PyObjC wheels from local build inputs."""

import ast
import shutil
from pathlib import Path

_MODULES = ("objc", "Foundation", "CoreFoundation", "AppKit", "Cocoa", "Quartz", "PyObjCTools")
_EXCLUDE = shutil.ignore_patterns(
    "site-packages",
    "config-*",
    "EXTERNALLY-MANAGED",
    "__pycache__",
    "*.pyc",
    "fetch_macholib*",
    "mypy.ini",
    ".empty",
    "*.dSYM",
    ".DS_Store",
    "__hello__.py",
    "__phello__",
    "antigravity.py",
    "ensurepip",
    "venv",
    "idlelib",
    "tkinter",
    "_tkinter.*",
    "turtle*",
    "test",
    "tests",
    "TestSupport.py",
    "unittest",
    "doctest.py",
    "_xxtest*",
    "xxsubtype*",
)


def _copy_file(src, dst):
    src, dst = Path(src), Path(dst)
    if src.name.startswith("_sysconfigdata_") and src.suffix == ".py":
        # Keep the zoneinfo search path and ABI, omit absolute build paths.
        assignment = ast.parse(src.read_bytes()).body[0]
        values = ast.literal_eval(assignment.value)
        keys = (
            "VERSION",
            "ABIFLAGS",
            "EXT_SUFFIX",
            "SOABI",
            "PYTHONFRAMEWORK",
            "MULTIARCH",
            "MACOSX_DEPLOYMENT_TARGET",
            "Py_ENABLE_SHARED",
            "TZPATH",
        )
        runtime = {key: values[key] for key in keys if key in values}
        dst.write_text(f"build_time_vars = {runtime!r}\n", encoding="utf-8")
    elif src.suffix == ".py":
        data = src.read_bytes()
        dst.write_bytes(data.partition(b"\n")[2] if data.startswith(b"#!") else data)
    else:
        shutil.copyfile(src, dst)
    dst.chmod(0o755 if src.suffix in (".so", ".dylib") or src.name == "python3.13" else 0o644)
    return str(dst)


def copy_runtime(python_root: Path, deps: Path, resources: Path) -> Path:
    """Copy a standalone CPython install and unpacked wheels to a fresh Resources folder.

    Returns the location of the bundled interpreter. Launch it with -IB.
    """
    root = resources / "runtime"
    stdlib = root / "lib/python3.13"
    interpreter = root / "bin/python3.13"
    interpreter.parent.mkdir(parents=True)
    _copy_file(python_root / "bin/python3.13", interpreter)
    shutil.copytree(
        python_root / "lib/python3.13", stdlib, ignore=_EXCLUDE, copy_function=_copy_file
    )
    library = "lib/libpython3.13.dylib"
    _copy_file(python_root / library, root / library)
    for name in _MODULES:
        shutil.copytree(
            deps / name, stdlib / "site-packages" / name, ignore=_EXCLUDE, copy_function=_copy_file
        )
    shutil.copytree(
        Path(__file__).with_name("notices"),
        root / "notices",
        ignore=_EXCLUDE,
        copy_function=_copy_file,
    )
    return interpreter
