"""Contract 0117812, one local session authorized by owner for release 0.2.3.

The original manual CI workflow and its legacy provenance rules are independent.
Never substitute a local result for a GitHub Actions run. No per-pair output.
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from tools.data_quality import (inspect_strict, split_integrity,
                                repair_text_and_union, reconcile_positive_annotations)

DIR = Path("docs/reports/release37")
LOCK = DIR / "freeze.json"
INTENT = DIR / "opened.json"
RECEIPT = DIR / "result.json"
ARCHIVE = Path("out/portable37/spanver-0.2.3.zip")
EXE = Path("out/final37/spanver.exe")
REGISTRY = Path("data/frozen_manifest.json")
REGISTRY_ID = "902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb"
PIN = "a6b026490c53656b232cc400e41268e3d3535ba7"
SOURCE = "artifacts/gold1200_v3.jsonl"
OBJECT = "f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c"
HELD = "held351_v4.jsonl"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content):
    return hashlib.sha256(content).hexdigest()


def checked(condition, name):
    if not condition:
        raise ValueError(name)


def save_new(path, data):
    b = (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with path.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    return sha(b)


def lines(content):
    return [json.loads(line) for line in content.split(b"\n") if line.strip()]


def canonical(rows):
    return b"".join((json.dumps(r, ensure_ascii=False, sort_keys=True, allow_nan=False)
                     + "\n").encode() for r in rows)


def reconstruct(source):
    selected = [dict(repair_text_and_union(r), split="held", original_split=r["split"])
                for r in source if r.get("split") in ("test", "extra")]
    return reconcile_positive_annotations(selected)


def verify_split(data, registry, name):
    expected = registry["outputs"][name]
    checked(sha(data) == expected["sha256"] and len(data) == expected["bytes"], name)
    return lines(data)


def manifest():
    checked(sha(REGISTRY.read_bytes()) == REGISTRY_ID, "data registry")
    registry = json.loads(REGISTRY.read_bytes())
    checked(registry["all_pass"], "frozen QC")
    dev = {k: verify_split(Path("out/data", k + ".jsonl").read_bytes(), registry, k + ".jsonl")
           for k in ("train", "val")}
    # Inspect only tree metadata. Do not request the blob during preparation.
    tree = subprocess.check_output(["git", "ls-tree", PIN, "--", SOURCE], text=True)
    checked(tree.split()[2] == OBJECT, "object metadata")
    items = [REGISTRY, EXE, ARCHIVE, Path("tools/contract37.py"), Path("tools/data_quality.py"),
             Path("tools/build_package.py"), Path("tools/exe_entry.py"), Path("package.sha256"),
             DIR / "plan.md", DIR / "lock.json", DIR / "series.json", DIR / "portable-oof.json",
             DIR / "calibration.json"]
    with zipfile.ZipFile(ARCHIVE) as z:
        for name in z.namelist():
            if name.startswith("spanver/"):
                checked(Path(name).read_bytes() == z.read(name), "packaged code " + name)
                items.append(Path(name))
    checked(sha(ARCHIVE.read_bytes()) in Path("package.sha256").read_text(), "pin")
    checked(EXE.read_bytes() == Path("out/first37/spanver.exe").read_bytes(), "second build")
    return registry, dev, dict(
        package="0.2.3", python=platform.python_version(), os=platform.platform(),
        sha256={p.as_posix(): sha(p.read_bytes()) for p in items},
        protocol="1.0.0", evaluator="spanver.evaluate.metrics", iou=0.5,
        predictor="spanver.product.verify(answer, document, backend='compact') from ZIP",
        selection="val, fixed shipped ranker and adaptive decoder. No prediction archive.",
        source_tree=PIN, source_blob=OBJECT, source=SOURCE,
        source_sha256=registry["source_sha256"][SOURCE], expected=registry["outputs"][HELD],
        development={k: registry["outputs"][k + ".jsonl"] for k in dev},
        rule="one owner-authorized local session, no retry, no changes after freeze",
        ci_acceptance=False)


def score(groups, target, predictor, metrics):
    rows = groups[target]
    qc = inspect_strict(rows, preserve_evaluation_membership=True)
    integrity = split_integrity(groups)
    checked(qc["ok"] and integrity["ok"], "integrity")
    counter = 0
    def predict(r):
        nonlocal counter
        counter += 1
        return predictor(r["model_output"], r["document_text"], backend="compact")["spans"]
    result = metrics(rows, predict, iou_threshold=0.5)
    checked(counter == len(rows), "call count")
    checked(result["span_level"]["tp"] + result["span_level"]["fn"] == qc["spans"], "total")
    return dict(qc={k: qc[k] for k in ("pairs", "spans", "normalized_input_repeats", "ok")},
                integrity=integrity, predictor_calls=counter, results=result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("dry", "freeze", "once"))
    parser.add_argument("--sha256")
    opts = parser.parse_args()
    checked(not INTENT.exists() and not RECEIPT.exists(), "consumed")
    registry, dev, params = manifest()
    if opts.mode == "freeze":
        dry = json.loads((DIR / "preflight.json").read_bytes())
        checked(dry["config"] == params and dry["measurement"]["predictor_calls"] == 150, "preflight")
        print("FREEZE", save_new(LOCK, dict(utc=now(), config=params,
                                           preflight_sha256=sha((DIR / "preflight.json").read_bytes()))))
        return
    with tempfile.TemporaryDirectory() as work:
        with zipfile.ZipFile(ARCHIVE) as archive:
            archive.extractall(work)
        sys.path.insert(0, work)
        from spanver.product import verify
        from spanver.evaluate import metrics
        from spanver.evidence34 import WEIGHTS
        checked(not WEIGHTS.exists(), "unexpected research weights")
        checked(all(Path(sys.modules[k].__file__).resolve().is_relative_to(Path(work).resolve())
                    for k in sys.modules if k == "spanver" or k.startswith("spanver.")), "ZIP import")
        if opts.mode == "dry":
            # Exercise the same conversion exclusively on disposable copies of validation.
            test = reconstruct([dict(r, split="test") for r in dev["val"]])
            checked(inspect_strict(lines(canonical(test)), preserve_evaluation_membership=True)["ok"], "dry QC")
            result = score(dev, "val", verify, metrics)
            save_new(DIR / "preflight.json", dict(utc=now(), config=params, measurement=result))
            print("DRY", result["results"]["span_level"], result["results"]["token_level"])
            return
        sealed = LOCK.read_bytes()
        checked(opts.sha256 == sha(sealed) and json.loads(sealed)["config"] == params, "sealed files")
        checked(json.loads(sealed)["preflight_sha256"] == sha((DIR / "preflight.json").read_bytes()), "trial")
        intent = save_new(INTENT, dict(utc=now(), freeze_sha256=sha(sealed), blob=OBJECT,
                                      source=SOURCE, method="local-contract-0117812", attempts_allowed=1))
        print("BEGIN", intent, flush=True)
        # Exactly one git object read, no checkout and no raw dataset file.
        raw = subprocess.check_output(["git", "-c", "credential.interactive=false",
                                       "cat-file", "blob", OBJECT])
        checked(sha(raw) == params["source_sha256"], "source digest")
        source = lines(raw)
        n = len(source)
        b = canonical(reconstruct(source))
        del source, raw
        rows = verify_split(b, registry, HELD)
        result = score(dict(**dev, held=rows), "held", verify, metrics)
        digest = save_new(RECEIPT, dict(utc=now(), freeze_sha256=sha(sealed),
                           intent_sha256=intent, source_rows=n, source_sha256=params["source_sha256"],
                           split_sha256=sha(b), split_bytes=len(b), data_version=registry["version"],
                           method="local-contract-0117812", ci_acceptance=False, **result))
        print("END", digest, result["predictor_calls"])


if __name__ == "__main__":
    main()
