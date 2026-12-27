"""Build a self-contained preview with local ad-hoc signing on Apple Silicon."""

import argparse
import platform
import plistlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from build_runtime import copy_runtime

ROOT = Path(__file__).resolve().parent
LAUNCHER = """#!/bin/sh
R=$(cd "${0%/*}/../Resources" && pwd) || exit 1
case "${1-}" in
    ''|--demo|--check|-psn_*|-Apple*) entry=main ;;
    *) entry=usage ;;
esac
exec "$R/runtime/bin/python3.13" -IB "$R/$entry.py" "$@"
"""


def build(app, python_root, deps):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise SystemExit("Use an Apple Silicon Mac.")
    if app.exists() or app.suffix != ".app":
        raise SystemExit("Choose a new output path ending in .app")
    contents = app / "Contents"
    res = contents / "Resources"
    res.mkdir(parents=True)
    launcher = contents / "MacOS/AIQuota"
    launcher.parent.mkdir()
    launcher.write_text(LAUNCHER)
    launcher.chmod(0o755)
    info = dict(
        CFBundleName="AI Quota",
        CFBundleDisplayName="AI Quota",
        CFBundleExecutable="AIQuota",
        CFBundleIdentifier="org.aiquota.mac",
        CFBundleVersion="3",
        CFBundleShortVersionString="0.1.2",
        CFBundleDevelopmentRegion="en",
        CFBundleLocalizations=["en", "zh-Hans"],
        CFBundlePackageType="APPL",
        CFBundleIconFile="Quota",
        NSHighResolutionCapable=True,
        LSUIElement=True,
        LSMultipleInstancesProhibited=True,
        LSMinimumSystemVersion="13.0",
        NSPrincipalClass="NSApplication",
        CFBundleAllowMixedLocalizations=True,
    )
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    for file in ("usage.py", "bridge.py", "main.py", "drawing.py", "Quota.icns", "marks.json", "LICENSE", "BRANDS.md"):
        shutil.copyfile(ROOT / file, res / file)
    (res / "GeminiUsage").mkdir()
    for file in ("manifest.json", "read.js", "values.js", "return.js"):
        shutil.copyfile(ROOT / "GeminiUsage" / file, res / "GeminiUsage" / file)
    interpreter = copy_runtime(python_root, deps, res)
    subprocess.run([interpreter, "-IB", "-c", "import AppKit, Quartz, objc, zoneinfo"], check=True)
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", app], check=True)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", app], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--python-root", required=True, type=Path)
    ap.add_argument("--deps", required=True, type=Path)
    ap.add_argument("--output", default=Path("build/AI-Quota-macOS-arm64-preview.zip"), type=Path)
    args = ap.parse_args()
    out = args.output.resolve()
    if out.exists() or out.suffix != ".zip":
        raise SystemExit("Choose a new output path ending in .zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    # Build outside cloud-backed folders so macOS Finder metadata does not
    # interfere with signing. Keep executable modes in the final archive.
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / "AI Quota.app"
        build(app, args.python_root, args.deps)
        subprocess.run(["/usr/bin/zip", "-qrX", out, app.name], cwd=temp, check=True)
    print(out)
