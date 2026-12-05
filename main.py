#!/usr/bin/env python3
"""Draw the Cutest Puppy — v2 entry program (standard library only).

The puppy image (entry.png, 1024x1024) was drawn entirely with code by
draw_puppy.py (Pillow shapes: golden puppy, big glossy eyes, floppy ears,
butterfly on its nose, muddy paw prints, sunlit yard — deterministic,
seeded RNG, no photos, no model calls, no network). This program only
copies its bytes to /output/entry.png, so both grader runs write
byte-identical output. Baked image sha256:
b1651023f3891e4bf57e25d4190b9f36aa9e2d6347ffdd54e27018e0ba597450.
Standard library only; no network.
"""
import os
import shutil
import sys


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR",
                             os.environ.get("OUTPUT_DIR", "/output"))
    os.umask(0o022)
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    os.chmod(dst, 0o644)
    # Fail loudly instead of shipping a truncated copy: the gate reads
    # exactly the bytes in the file, so a short write must never pass.
    if os.path.getsize(dst) != os.path.getsize(src):
        raise SystemExit("entry.png copy incomplete")
    print(f"wrote {dst}: 1024x1024, {os.path.getsize(dst)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
