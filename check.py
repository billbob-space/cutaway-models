#!/usr/bin/env python3
"""Checks a proposal for the official list: `python3 check.py models.json [--before current_models.json]`.

No dependency, no network access. Returns 0 if the list is acceptable, 1 otherwise, with one line per refusal. `--before` compares with the
list in place: a "gray" model can no longer enter, nor change in any way; only the address of its files can be corrected."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from model_list import ListRefused, Refusal, read


def new_gray(models: dict, before: dict) -> list[Refusal]:
    def without_url(p: dict) -> dict:
        return {**p, "files": [{k: v for k, v in f.items() if k != "url"} for f in p["files"]]}

    refusals = []
    for ident, p in models["weights"].items():
        old = before["weights"].get(ident)
        if p["status"] == "gray" and (old is None or old["status"] != "gray" or without_url(p) != without_url(old)):
            refusals.append(Refusal("new_gray", f"weights.{ident}",
                                    "a new model must be \"safe\": it needs a license by the author that covers the weights"))
    return refusals


def check(data: bytes, before: bytes | None = None) -> list[Refusal]:
    try:
        models = read(data, official=True)
        return new_gray(models, read(before, official=True)) if before is not None else []
    except ListRefused as e:
        return e.refusals


def main() -> int:
    a = argparse.ArgumentParser(description="Checks a list of models.")
    a.add_argument("models", type=Path)
    a.add_argument("--before", type=Path, help="the list in place, to refuse a new \"gray\" model")
    args = a.parse_args()
    refusals = check(args.models.read_bytes(), args.before.read_bytes() if args.before else None)
    for r in refusals:
        print(r)
    print(f"{len(refusals)} refusal(s): see FORMAT.md" if refusals else "List accepted")
    return 1 if refusals else 0


if __name__ == "__main__":
    sys.exit(main())
