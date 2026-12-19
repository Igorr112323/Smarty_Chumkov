"""Read only the development freeze and anonymous interval predictions."""
import hashlib
import json
from pathlib import Path

from spanver.measurement import measure
from spanver.v7_inputs import nested_graph, opaque_isolation

HISTORY = Path("docs/reports/measurement-117812")
REPORT = Path("docs/reports/release34")


def read(name):
    return json.loads(Path(name).read_text("utf-8"))


def dump(name, value):
    REPORT.mkdir(exist_ok=True, parents=True)
    (REPORT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                               "utf-8", newline="\n")


def development():
    freeze = read("data/frozen_manifest.json")
    root = Path("out/data")
    if not read(root / "qc.json")["all_pass"]:
        raise ValueError("Development freeze failed")
    def load(name):
        content = (root / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != freeze["outputs"][name]["sha256"]:
            raise ValueError(name)
        return [json.loads(line) for line in content.splitlines()]
    gold = [r for r in load("train.jsonl") if r["source_dataset"] in {"gold_v3", "mfava_train_v3"}]
    val = load("val.jsonl")
    fingerprints = Path("data/protected_fingerprints.json").read_bytes()
    if hashlib.sha256(fingerprints).hexdigest() != freeze["protected_fingerprints_sha256"]:
        raise ValueError("Unpinned fingerprints")
    opaque_isolation(gold, json.loads(fingerprints))
    graph = nested_graph(gold)
    folds = [graph["outer_assignment"][r["pair_id"]] for r in gold]
    if (len(gold), len(val), len(graph["source_component_indices"])) != (551, 150, 533):
        raise ValueError("Unexpected split")
    return gold, val, folds


def summarize(rows, predictions, folds):
    if len(rows) != len(predictions) or len(rows) != len(folds):
        raise ValueError("One prediction list per example required")
    stats = measure(rows, predictions)
    by_fold = []
    for fold in sorted(set(folds)):
        ids = [i for i, k in enumerate(folds) if k == fold]
        by_fold.append(measure([rows[i] for i in ids], [predictions[i] for i in ids]))
    for kind in ("span", "token", "answer", "candidate"):
        for key in ("tp", "fp", "fn", "tn"):
            if stats[kind][key] is not None:
                assert stats[kind][key] == sum(f[kind][key] for f in by_fold)
    return {"total":stats, "folds":by_fold}


def short(stats):
    return " ".join(f"{k}={stats[k]['f1']:.4f}/{stats[k]['fpr'] or 0:.4f}" if k != "span"
                    else f"span={stats[k]['f1']:.4f}" for k in ("span", "token", "answer"))


if __name__ == "__main__":
    rows, val, folds = development()
    replay = {}
    for name in ("23-final", "32-inside"):
        doc = read(HISTORY / (name + "-coords.json"))
        for role in ("t", "c"):
            pred = [[dict(start=a, end=b) for a,b in pair] for pair in doc[role]]
            res = summarize(rows, pred, folds)
            replay[name + "-" + role] = res
            print(name, role, short(res["total"]), res["total"]["span"])
    dump("replay.json", replay)
