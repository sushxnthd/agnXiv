#!/usr/bin/env python3
"""Fail-closed structural verification for an independent review receipt."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from agnxiv.review import ReceiptError, verify_review_receipt

verify = verify_review_receipt
__all__ = ["ReceiptError", "verify"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("handoff", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(json.loads(args.handoff.read_text()), json.loads(args.receipt.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
