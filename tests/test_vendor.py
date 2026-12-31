#!/usr/bin/env python3
"""vendor/hUGEDriver against its SHA256SUMS, and its library against one built again: python3 tests/test_vendor.py
The second needs RGBASM, an rgbasm of RGBDS 0.7.0, and GBDK_HOME."""
import hashlib, os, subprocess, sys, tempfile
from pathlib import Path

AT = Path(__file__).resolve().parent.parent / "vendor/hUGEDriver"
OURS = {"README.md", "SHA256SUMS", "build.sh"}

if __name__ == "__main__":
    sums = dict(reversed(line.split("  ", 1)) for line in (AT / "SHA256SUMS").read_text().splitlines())
    here = {str(p.relative_to(AT)) for p in AT.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    assert here - OURS == set(sums), here - OURS ^ set(sums)
    for name, want in sums.items(): assert hashlib.sha256((AT / name).read_bytes()).hexdigest() == want, f"{name} was changed"
    if "RGBASM" not in os.environ: sys.exit("vendor: the files are hUGEDriver's own. The library was NOT built again: set RGBASM")
    out = Path(tempfile.mkdtemp())
    subprocess.run(["sh", AT / "build.sh", out], check=True, capture_output=True)
    assert (out / "hUGEDriver.lib").read_bytes() == (AT / "lib/hUGEDriver.lib").read_bytes(), "the library built again is another"
    print(f"vendor: {len(sums)} files as recorded, and the library built again is the same")
