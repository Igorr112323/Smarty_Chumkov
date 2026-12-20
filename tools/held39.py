"""Series 39: separate counters-only measurement of the frozen 0.2.3 configuration.

This is NOT a new independent acceptance trial. The single owner-authorized
session that counts as the contract measurement is release 37
(docs/reports/release37/). The protected slice was already opened there and is
re-measured here only to confirm that the unchanged frozen configuration
reproduces those counters. No per-pair output is printed or written.

Modes:
  dry   measure the same frozen configuration on the open val split (150 pairs)
        and compare the counters with docs/reports/release37/preflight.json;
  once  reconstruct the held351 slice in memory from the pinned git blob, check
        both SHA-256 digests, measure, and write only aggregate counters to
        docs/reports/release39/held.json plus a compare block against
        docs/reports/release37/result.json.

The predictor is spanver.product.verify(answer, document, backend='compact')
loaded from the rebuilt deterministic package out/tmpbuild/spanver-0.2.3.zip
(extracted to a temporary directory), and the evaluator is
spanver.evaluate.metrics (protocol 1.0.0).
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from tools.data_quality import (inspect_strict, split_integrity,
                                repair_text_and_union, reconcile_positive_annotations)

DIR = Path("docs/reports/release39")
ARCHIVE = Path("out/tmpbuild/spanver-0.2.3.zip")
REGISTRY = Path("data/frozen_manifest.json")
REGISTRY_ID = "902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb"
PIN = "a6b026490c53656b232cc400e41268e3d3535ba7"
SOURCE = "artifacts/gold1200_v3.jsonl"
OBJECT = "f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c"
SOURCE_ID = "910398513413d8a2896fdc8e1d13b716220ce0199a81c29cd39472e87951a9e5"
HELD = "held351_v4.jsonl"
PACKAGE_SHA = "d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec"
LEVELS = ("span_level", "token_level", "pair_existence", "fragment_candidate_level")
REFERENCE = {"dry": Path("docs/reports/release37/preflight.json"),
             "once": Path("docs/reports/release37/result.json")}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content):
    return hashlib.sha256(content).hexdigest()


def checked(condition, name):
    if not condition:
        raise ValueError(name)


def save(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    encoded = text.encode("utf-8")
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(encoded)
    os.replace(tmp, path)
    return sha(encoded)


def lines(content):
    return [json.loads(line) for line in content.split(b"\n") if line.strip()]


def canonical(rows):
    return b"".join((json.dumps(r, ensure_ascii=False, sort_keys=True, allow_nan=False)
                     + "\n").encode("utf-8") for r in rows)


def reconstruct(source):
    selected = [dict(repair_text_and_union(r), split="held", original_split=r["split"])
                for r in source if r.get("split") in ("test", "extra")]
    return reconcile_positive_annotations(selected)


def manifest():
    checked(sha(REGISTRY.read_bytes()) == REGISTRY_ID, "data registry")
    registry = json.loads(REGISTRY.read_bytes())
    checked(registry["all_pass"], "frozen QC")
    checked(sha(ARCHIVE.read_bytes()) == PACKAGE_SHA, "package pin")
    checked(PACKAGE_SHA in Path("package.sha256").read_text(encoding="utf-8"), "package.sha256")
    dev = {}
    for key in ("train.jsonl", "val.jsonl"):
        data = Path("out/data", key).read_bytes()
        expected = registry["outputs"][key]
        checked(sha(data) == expected["sha256"] and len(data) == expected["bytes"], key)
        dev[key.split(".")[0]] = lines(data)
    # Resolve the pinned tree when the clone has it; in a shallow clone require
    # instead that HEAD's tree entry for the source points at the same blob.
    try:
        tree = subprocess.check_output(["git", "ls-tree", PIN, "--", SOURCE],
                                       text=True, stderr=subprocess.DEVNULL)
        ref = PIN
    except subprocess.CalledProcessError:
        tree = subprocess.check_output(["git", "ls-tree", "HEAD", "--", SOURCE], text=True)
        ref = "HEAD (shallow clone; pinned tree unavailable locally)"
    checked(tree.split()[2] == OBJECT, "object metadata")
    return registry, dev, ref


def score(groups, target, predictor, metrics):
    rows = groups[target]
    qc = inspect_strict(rows, preserve_evaluation_membership=True)
    integrity = split_integrity(groups)
    checked(qc["ok"] and integrity["ok"], "integrity")
    counter = 0

    def predict(pair):
        nonlocal counter
        counter += 1
        return predictor(pair["model_output"], pair["document_text"], backend="compact")["spans"]

    result = metrics(rows, predict, iou_threshold=0.5)
    checked(counter == len(rows), "call count")
    checked(result["span_level"]["tp"] + result["span_level"]["fn"] == qc["spans"], "total")
    return dict(qc={k: qc[k] for k in ("pairs", "spans", "normalized_input_repeats", "ok")},
                integrity=integrity, predictor_calls=counter, results=result)


def compare(result, reference):
    counts = ("tp", "fp", "fn", "tn")
    out = {"reference": reference.as_posix(), "reference_sha256": sha(reference.read_bytes())}
    ref = json.loads(reference.read_bytes())
    ref_result = ref["measurement"]["results"] if "measurement" in ref else ref["results"]
    out["all_counters_equal"] = all(
        result[key][field] == ref_result[key][field]
        for key in LEVELS for field in counts)
    out["f1_fpr_equal"] = all(
        result[key][field] == ref_result[key][field]
        for key in LEVELS for field in ("f1", "fpr"))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("dry", "once"))
    opts = parser.parse_args()
    registry, dev, tree_ref = manifest()
    work = tempfile.TemporaryDirectory()
    try:
        with zipfile.ZipFile(ARCHIVE) as archive:
            archive.extractall(work.name)
        sys.path.insert(0, work.name)
        from spanver.product import verify
        from spanver.evaluate import metrics
        from spanver.evidence34 import WEIGHTS
        import spanver.product as product
        checked(not WEIGHTS.exists(), "unexpected research weights")
        checked(Path(product.__file__).resolve().is_relative_to(Path(work.name).resolve()),
                "ZIP import")
        base = dict(
            package="0.2.3", package_sha256=PACKAGE_SHA, package_bytes=ARCHIVE.stat().st_size,
            registry_sha256=REGISTRY_ID, python=platform.python_version(), os=platform.platform(),
            protocol="1.0.0", evaluator="spanver.evaluate.metrics",
            predictor="spanver.product.verify(answer, document, backend='compact') from ZIP",
            predictor_environment=dict(product_file=product.__file__, imported_from_zip=True),
            source_tree=PIN, tree_resolved_via=tree_ref, source_blob=OBJECT, source=SOURCE,
            source_sha256=registry["source_sha256"][SOURCE],
            expected=registry["outputs"][HELD], ci_acceptance=False,
            note="repeat confirmation of the unchanged release-37 configuration; "
                 "not a new independent trial and not a substitute for release-37 result.json")
        if opts.mode == "dry":
            result = score(dev, "val", verify, metrics)
            reference = REFERENCE["dry"]
            saved = save(DIR / "val-recheck.json", dict(
                utc=now(), config=base, measurement=result,
                comparison=compare(result["results"], reference)))
            print("VAL", saved, result["predictor_calls"],
                  result["results"]["span_level"]["tp"], result["results"]["span_level"]["fp"],
                  result["results"]["span_level"]["fn"],
                  round(result["results"]["token_level"]["f1"], 6),
                  round(result["results"]["token_level"]["fpr"], 6),
                  "equal", compare(result["results"], reference)["all_counters_equal"])
            return
        opened = DIR / "opened-recheck.json"
        checked(not opened.exists(), "already measured in this series")
        intent = save(opened, dict(utc=now(), source=SOURCE, blob=OBJECT, source_sha256=SOURCE_ID,
                                   method="held39-local-recheck",
                                   purpose="confirm frozen counters",
                                   new_acceptance_trial=False))
        print("BEGIN", intent, flush=True)
        raw = subprocess.check_output(["git", "-c", "credential.interactive=false",
                                       "cat-file", "blob", OBJECT])
        checked(sha(raw) == base["source_sha256"] == SOURCE_ID, "source digest")
        source = lines(raw)
        n = len(source)
        b = canonical(reconstruct(source))
        del source, raw
        expected = registry["outputs"][HELD]
        checked(sha(b) == expected["sha256"] and len(b) == expected["bytes"], HELD)
        rows = lines(b)
        result = score(dict(**dev, held=rows), "held", verify, metrics)
        digest = save(DIR / "held.json", dict(
            utc=now(), intent_sha256=intent, source_rows=n, split_sha256=sha(b),
            split_bytes=len(b), data_version=registry["version"], config=base,
            comparison=compare(result["results"], REFERENCE["once"]), **result))
        print("END", digest, result["predictor_calls"], result["results"]["span_level"]["tp"],
              result["results"]["span_level"]["fp"], result["results"]["span_level"]["fn"],
              "equal", compare(result["results"], REFERENCE["once"])["all_counters_equal"])
    finally:
        work.cleanup()


if __name__ == "__main__":
    main()
