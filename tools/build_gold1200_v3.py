"""Сборка договорного набора v3 с гармонизацией границ C1.

Источники: artifacts/gold.jsonl (train/val), artifacts/mfava_train_v2.jsonl,
artifacts/gold1200_v2.jsonl (1200 пар, test/extra).>Co rule C1 из convert_labels_v3.
Старые версии не удаляются. Проверяется doc_overlap с held-out = 0.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from convert_labels_v3 import convert_all
from spanver.evaluate import load_split, read_jsonl
from tools.data_quality import document_keys
from tools.protocol_common import log_access


def write(path, rows):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return hashlib.sha256(target.read_bytes()).hexdigest(), target.stat().st_size


def remove_protected_training(rows, held):
    protected = set().union(*(document_keys(pair) for pair in held)) if held else set()
    return [pair for pair in rows if pair.get("split") not in {"train", "train_extra"} or not (document_keys(pair) & protected)]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--reason", required=True)
    args = parser.parse_args(argv)
    log_access(ROOT / "out/acceptance/access.jsonl", [ROOT / "artifacts/gold1200_v2.jsonl", ROOT / "artifacts/gold.jsonl"], args.reason, "legacy-v3-structural-rebuild")
    base = load_split(str(ROOT / "artifacts/gold.jsonl"), "train") + load_split(str(ROOT / "artifacts/gold.jsonl"), "val")
    mfava = read_jsonl(str(ROOT / "artifacts/mfava_train_v2.jsonl"))
    v2 = read_jsonl(str(ROOT / "artifacts/gold1200_v2.jsonl"))
    held = [p for p in v2 if p.get("split") in ("test", "extra")]
    held_docs = set().union(*(document_keys(pair) for pair in held))
    filtered_mfava = remove_protected_training(mfava, held)
    excluded = sorted({pair["pair_id"] for pair in mfava} - {pair["pair_id"] for pair in filtered_mfava})
    mfava = filtered_mfava
    # Both the standalone training file AND its embedded copy must be filtered.
    v2 = remove_protected_training(v2, held)
    base = remove_protected_training(base, held)
    shas = {}
    shas["gold_v3.jsonl"] = write("artifacts/gold_v3.jsonl", convert_all(base))
    shas["mfava_train_v3.jsonl"] = write("artifacts/mfava_train_v3.jsonl", convert_all(mfava))
    shas["gold1200_v3.jsonl"] = write("artifacts/gold1200_v3.jsonl", convert_all(v2))
    train_v3 = read_jsonl(str(ROOT / "artifacts/gold_v3.jsonl"))
    mfava_v3 = read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))
    v3 = read_jsonl(str(ROOT / "artifacts/gold1200_v3.jsonl"))
    combined_train = [pair for pair in v3 if pair.get("split") in {"train", "train_extra"}]
    docs_train = set().union(*(document_keys(pair) for pair in train_v3 + mfava_v3 + combined_train))
    docs_held_v3 = set().union(*(document_keys(pair) for pair in v3 if pair.get("split") in ("test", "extra")))
    if docs_train & docs_held_v3:
        raise ValueError("training/held document keys still overlap")
    manifest = {
        "rule": "C1_min_containing_clause from tools/convert_labels_v3.py",
        "sources": {
            "gold.jsonl_sha256": hashlib.sha256((ROOT / "artifacts/gold.jsonl").read_bytes()).hexdigest(),
            "gold1200_v2_sha256": hashlib.sha256((ROOT / "artifacts/gold1200_v2.jsonl").read_bytes()).hexdigest(),
            "mfava_train_v2_sha256": hashlib.sha256((ROOT / "artifacts/mfava_train_v2.jsonl").read_bytes()).hexdigest(),
        },
        "outputs": shas,
        "counts": {
            "gold_v3_pairs": len(train_v3),
            "mfava_train_v3_pairs": len(mfava_v3),
            "gold1200_v3_pairs": len(v3),
            "v3_held_pairs": sum(1 for p in v3 if p.get("split") in ("test", "extra")),
            "v3_train_spans": sum(len(p.get("spans") or []) for p in train_v3),
            "v3_mfava_spans": sum(len(p.get("spans") or []) for p in mfava_v3),
            "v3_held_spans": sum(len(p.get("spans") or []) for p in v3 if p.get("split") in ("test", "extra")),
        },
        "excluded_train_pairs_due_to_doc_overlap": excluded,
        "doc_overlap_train_vs_held": len(docs_train & docs_held_v3),
        "doc_overlap_held_v2_vs_v3": len(held_docs & docs_held_v3),
        "old_versions_kept": ["artifacts/gold.jsonl", "artifacts/gold1200_v2.jsonl", "artifacts/mfava_train_v2.jsonl"],
    }
    (ROOT / "artifacts/gold1200_v3_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
