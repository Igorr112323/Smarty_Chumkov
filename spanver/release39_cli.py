"""Command line interface for the frozen series 39 detector.

The runtime itself (`spanver.final39`) is byte-frozen: this module only reads
input, calls the detector and writes JSON. It adds no model, no threshold and no
post-processing, so the frozen configuration digest published in
`docs/reports/release39/` still describes exactly what runs here.

Usage
-----
    python -m spanver.release39_cli version
    python -m spanver.release39_cli verify --input items.jsonl --output out.jsonl

Input: one JSON object per line with `id`, `answer`, `document` and optional
`question`. Output: one JSON object per line with the answer risk, the binary
"answer contains an error" decision at the frozen answer threshold and the
candidate fragments.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import zlib
from pathlib import Path

from .final39 import Detector, PAYLOAD


def weights_digest():
    data = (Path(__file__).resolve().parent / PAYLOAD).read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def version():
    digest, size = weights_digest()
    detector = Detector()
    payload = json.loads(zlib.decompress(
        (Path(__file__).resolve().parent / PAYLOAD).read_bytes()))
    return dict(runtime="spanver-final39", weights_sha256=digest, weights_bytes=size,
                settings=payload["settings"], features=len(payload["features"]),
                answer_threshold=detector.settings["pair_threshold"],
                note="candidate fragments only; no proof of falsity, no authorship claim")


def verify(lines):
    detector = Detector()
    threshold = detector.settings["pair_threshold"]
    for line in lines:
        if not line.strip():
            continue
        item = json.loads(line)
        risk, spans = detector.score(item.get("answer") or "", item.get("document") or "",
                                     item.get("question") or "")
        fragments = detector.predict(item.get("answer") or "", item.get("document") or "",
                                     item.get("question") or "")
        yield dict(id=item.get("id"), risk=round(float(risk), 6),
                   answer_has_error=bool(risk >= threshold), fragments=fragments)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="spanver.release39_cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("version")
    run = sub.add_parser("verify")
    run.add_argument("--input", default="-")
    run.add_argument("--output", default="-")
    args = parser.parse_args(argv)
    if args.command == "version":
        print(json.dumps(version(), ensure_ascii=False, indent=1))
        return 0
    source = sys.stdin if args.input == "-" else open(args.input, encoding="utf-8")
    target = sys.stdout if args.output == "-" else open(args.output, "w", encoding="utf-8")
    try:
        for record in verify(source):
            target.write(json.dumps(record, ensure_ascii=False) + "\n")
    finally:
        if source is not sys.stdin:
            source.close()
        if target is not sys.stdout:
            target.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
