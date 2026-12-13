"""Forward recorder. Append-only evidence even when an asset drops out."""

from market import Feed
import time,json
import sys


def collect(path, until):
    feed = Feed()
    with open(path, "x", buffering=1) as out:
        while time.time() < until:
            start = time.time()
            frame = feed.frame()
            out.write(json.dumps(frame, separators=(",", ":")) + "\n")
            print(
                int(time.time()),
                list(frame["quotes"]),
                list(frame["outcomes"]),
                flush=True,
            )
            time.sleep(max(0.5, 6 - time.time() + start))


if __name__ == "__main__":
    collect(sys.argv[1], int(sys.argv[2]))
