"""Series 39 acceptance: one frozen configuration, aggregate counters only.

Modes
  freeze   validation (150 open pairs) only; records the frozen configuration
  gate     one assessment on the protected 351-pair slice
  confirm  a second, separately logged assessment of the same frozen configuration

Nothing per-record is written or printed: only TP/FP/FN/TN per level, the six
pass bits, and the digests of the frozen inputs.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
os.chdir(ROOT)

from tools import contract37 as protocol  # noqa: E402
from tools.data_quality import inspect_strict, split_integrity  # noqa: E402
from tools.final39_lab import coverage_metrics, quality, read, strict_metrics  # noqa: E402
from spanver.final39 import Detector  # noqa: E402

BASE = Path("docs/reports/release39")
RECORD = BASE / "exam" / "final"
JOURNAL = BASE / "access.jsonl"
REGISTRY = Path("data/frozen_manifest.json")
SOURCE = "artifacts/gold1200_v3.jsonl"
BLOB = "f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c"
LEVELS = ("span", "token", "answer", "candidate")
FIELDS = ("tp", "fp", "fn", "tn", "precision", "recall", "f1", "fpr")


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha(Path(path).read_bytes())


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1, allow_nan=False) + "\n").encode()


def write_new(path, obj, mode=0o644):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical(obj)
    with path.open("xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return sha(data)


def journal(entry):
    line = (json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n").encode()
    with JOURNAL.open("ab") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def configuration():
    """Everything that defines the frozen detector, by digest."""
    registry_bytes = REGISTRY.read_bytes()
    if sha(registry_bytes) != protocol.REGISTRY_ID:
        raise SystemExit("data registry digest mismatch")
    registry = json.loads(registry_bytes)
    if not registry["all_pass"]:
        raise SystemExit("registry QC is not accepted")
    development = {name: JSON.read(f"out/data/{name}") for name in ("train.jsonl", "val.jsonl")}
    for name in development:
        expected = registry["outputs"][name]
        data = Path("out/data", name).read_bytes()
        if sha(data) != expected["sha256"] or len(data) != expected["bytes"]:
            raise SystemExit("development split digest mismatch: " + name)
    weights = Path("spanver/final39.zlib").read_bytes()
    payload = json.loads(__import__("zlib").decompress(weights))
    source = {path: digest(path) for path in (
        "spanver/final39.py", "spanver/final39_feat.py", "spanver/protocol_candidates.py",
        "spanver/evaluate.py", "tools/final39_exam.py", "tools/final39_lab.py",
        "tools/final39_blocks.py", "tools/final39_train.py", "tools/contract37.py")}
    fixed = dict(
        protocol="1.0.0", series="39", id="final", weights_sha256=sha(weights),
        payload_sha256=sha(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()),
        settings=payload["settings"], features=payload["features"],
        source=source, registry=sha(registry_bytes),
        data={name: digest(f"out/data/{name}") for name in development},
        held_source_sha256=registry["source_sha256"][SOURCE],
        held_source_blob=BLOB, held_expected=registry["outputs"][protocol.HELD],
        evaluator="spanver.evaluate.metrics (IoU>=0.5) and coverage>=0.5 one-to-one matching",
        rule="one aggregate-only assessment per mode, no per-pair output, no retries after failure",
        python=platform.python_version(), machine=platform.machine(),
    )
    fixed["configuration_sha256"] = sha(json.dumps(fixed, sort_keys=True, ensure_ascii=False).encode())
    return fixed, registry, development


def measure(rows, detector, label):
    def predict(row):
        return [dict(start=span["start"], end=span["end"])
                for span in detector.predict(row["model_output"], row["document_text"],
                                             row.get("query_text"))]
    cover = coverage_metrics(rows, predict)
    strict = strict_metrics(rows, predict)
    selected = {}
    for rule, table in (("coverage>=0.5", cover), ("iou>=0.5", strict)):
        selected[rule] = {
            level: {key: (round(table[level][key], 6) if isinstance(table[level][key], float) else table[level][key])
                    for key in FIELDS} for level in LEVELS}
        selected[rule]["gates"] = quality(table)
        selected[rule]["passed"] = all(selected[rule]["gates"].values())
    return dict(pairs=len(rows), label=label, rules=selected,
                passed=selected["coverage>=0.5"]["passed"])


def freeze():
    fixed, _registry, development = configuration()
    detector = Detector()
    if json.loads(__import__("zlib").decompress(Path("spanver/final39.zlib").read_bytes()))["settings"] != detector.settings:
        raise SystemExit("settings mismatch")
    result = measure(development["val.jsonl"], detector, "validation")
    if result["pairs"] != 150:
        raise SystemExit("validation size")
    record = dict(utc=now(), config=fixed, validation=result,
                  note="Validation is development data. Passing it does not qualify the held slice.")
    if (RECORD / "freeze.json").exists():
        raise SystemExit("already frozen")
    _digest = write_new(RECORD / "freeze.json", record)
    journal(dict(utc=record["utc"], action="freeze", configuration=fixed["configuration_sha256"],
                 receipt=_digest, held_opened=False))
    print("FROZEN", fixed["configuration_sha256"], _digest, flush=True)
    print(json.dumps(result["rules"]["coverage>=0.5"]["gates"], ensure_ascii=False), flush=True)


def held_rows(fixed, registry):
    """Reconstruct the protected slice from the pinned source, verifying both digests."""
    raw = Path(SOURCE).read_bytes()
    if sha(raw) != fixed["held_source_sha256"]:
        raise SystemExit("held source digest mismatch")
    blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    if blob != fixed["held_source_blob"]:
        raise SystemExit("held source is not the pinned git object")
    canonical_rows = protocol.canonical(protocol.reconstruct(protocol.lines(raw)))
    expected = registry["outputs"][protocol.HELD]
    if sha(canonical_rows) != expected["sha256"] or len(canonical_rows) != expected["bytes"]:
        raise SystemExit("held split digest mismatch")
    rows = protocol.verify_split(canonical_rows, registry, protocol.HELD)
    quality_check = inspect_strict(rows, preserve_evaluation_membership=True)
    if not quality_check["ok"] or quality_check["pairs"] != 351 or quality_check["spans"] != 248:
        raise SystemExit("held structural QC mismatch")
    return rows


def assess(mode):
    frozen = json.loads((RECORD / "freeze.json").read_bytes())
    fixed, registry, _development = configuration()
    if frozen["config"]["configuration_sha256"] != fixed["configuration_sha256"]:
        raise SystemExit("configuration changed after freeze")
    if (RECORD / f"{mode}.json").exists():
        raise SystemExit("this assessment already exists")
    # log intent before the protected slice is opened
    intent = write_new(RECORD / f"{mode}-intent.json", dict(utc=now(), mode=mode,
                       configuration=fixed["configuration_sha256"], freeze=digest(RECORD / "freeze.json"),
                       scope="one aggregate-only assessment"))
    journal(dict(utc=now(), action=mode, configuration=fixed["configuration_sha256"],
                 intent=intent, opened=True))
    rows = held_rows(fixed, registry)
    detector = Detector()
    result = measure(rows, detector, "held351_v4")
    if result["pairs"] != 351:
        raise SystemExit("held size")
    if result["rules"]["coverage>=0.5"]["span"]["tp"] + result["rules"]["coverage>=0.5"]["span"]["fn"] != 248:
        raise SystemExit("fragment conservation")
    record = dict(utc=now(), mode=mode, configuration=fixed["configuration_sha256"],
                  freeze=digest(RECORD / "freeze.json"), intent=intent, **result)
    receipt = write_new(RECORD / f"{mode}.json", record)
    print(json.dumps({rule: record["rules"][rule]["passed"] for rule in record["rules"]}), flush=True)
    for rule in record["rules"]:
        print(rule, json.dumps({level: [record["rules"][rule][level][key]
                                       for key in ("tp", "fp", "fn", "tn", "f1", "fpr")]
                                for level in LEVELS}, ensure_ascii=False), flush=True)
    print("COMPLETE", mode, "PASS" if record["passed"] else "NO PASS", receipt, flush=True)
    return record


def confirm():
    gate = json.loads((RECORD / "gate.json").read_bytes())
    confirm_record = assess("confirm")
    same = gate["rules"] == confirm_record["rules"]
    print("IDENTICAL" if same else "INCONSISTENT", flush=True)
    payload = dict(utc=now(), configuration=gate["configuration"], gate=digest(RECORD / "gate.json"),
                   confirm=digest(RECORD / "confirm.json"), identical=same,
                   passed=bool(gate["passed"] and confirm_record["passed"] and same),
                   rules=gate["rules"] if same else None)
    receipt = write_new(RECORD / "decision.json", payload)
    print("DECISION", "PASS" if payload["passed"] else "NO PASS", receipt, flush=True)
    if not same:
        raise SystemExit(2)


class JSON:
    @staticmethod
    def read(path):
        return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    global RECORD
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["freeze", "gate", "confirm"])
    parser.add_argument("--trial", default="final", help="record directory under exam/")
    args = parser.parse_args()
    if not args.trial.replace("-", "").isalnum():
        raise SystemExit("trial name")
    RECORD = BASE / "exam" / args.trial
    RECORD.mkdir(parents=True, exist_ok=True)
    if args.mode == "freeze":
        freeze()
    elif args.mode == "gate":
        assess("gate")
    else:
        confirm()


if __name__ == "__main__":
    main()
