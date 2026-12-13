"""Read-only archive checks and source-level transport inventory."""

from pathlib import Path
import hashlib

root = Path(__file__).resolve().parent


def check():
    n = 0
    for line in (root / "MANIFEST.sha256").read_text().splitlines():
        h, f = line.split("  ", 1)
        p = root / f
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != h:
            raise SystemExit("Changed or missing: " + f)
        n += 1
    print("Verified", n, "files")


if __name__ == "__main__":
    check()
