#!/usr/bin/env python3
"""Do the addresses of the list still answer?   python3 links.py models.json

One header request per address: the code and the announced size, never the file. The checksum is verified by the app on every download.
Exit code 1 if an address is dead or a size differs. Run every day by `.github/workflows/links.yml`."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

TIMEOUT_S = 30
TRIES, WAIT_S = 3, 20
AGENT = "link-check/1"


def fault(url: str, size: int, opener=urllib.request.urlopen) -> str | None:
    """What is wrong with this address, or None."""
    try:
        with opener(urllib.request.Request(url, method="HEAD", headers={"User-Agent": AGENT}), timeout=TIMEOUT_S) as r:
            announced = r.headers.get("Content-Length")
    except urllib.error.HTTPError as e:
        return f"answers {e.code}"
    except OSError as e:                    # URLError, timeout
        return f"unreachable ({e})"
    return None if announced == str(size) else f"announces {announced} bytes, {size} expected"


def lasting_fault(url: str, size: int, opener=urllib.request.urlopen, sleep=time.sleep) -> str | None:
    """Like `fault`, but a passing outage does not count: only a fault seen on every try is returned."""
    for n in range(TRIES):
        if n:
            sleep(WAIT_S)
        if not (f := fault(url, size, opener)):
            return None
    return f


def addresses(models: Path) -> dict[str, tuple[str, int]]:
    """{address: (model, expected size)}; a shared address is requested once."""
    weights = json.loads(models.read_text(encoding="utf-8"))["weights"]
    return {f["url"]: (i, f["size"]) for i, p in weights.items() for f in p["files"]}


def report(every: dict[str, tuple[str, int]]) -> int:
    faults = 0
    for url, (ident, size) in every.items():
        if f := lasting_fault(url, size):
            faults += 1
            print(f"{ident}: {f}: {url}")
    print(f"{len(every)} addresses, {faults} to fix")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(report(addresses(Path(sys.argv[1]))))
