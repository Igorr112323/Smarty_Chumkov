"""Build the active v4 registry without model inference or metric tuning.

Manual acceptance: --acceptance --reason '...' creates protected fingerprints
and a separate held artifact. Development reads ONLY train/val sources plus
those opaque fingerprints; it never opens held/gold1200 files.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.data_quality import document_keys, inspect_strict, pair_key, repair_text_and_union, split_integrity, reconcile_positive_annotations
from tools.protocol_common import log_access, sha256, source_manifest, write_json
from tools.synth_rushallu_v26 import generate

VERSION = "data-v4.1.0"
DEVELOPMENT_SOURCES = ["artifacts/gold_v3.jsonl", "artifacts/mfava_train_v3.jsonl", "artifacts/ru_clause_gen_v19.jsonl"]
PROTECTED_SOURCES = ["artifacts/gold1200.jsonl", "artifacts/gold1200_v2.jsonl", "artifacts/gold1200_v3.jsonl"]


def read_jsonl(path):
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path, rows):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")


def fingerprint(groups, source_shas):
    return {
        "version": VERSION,
        "policy": "exclude train documents/pair IDs present in ANY historical held or current validation; raw+normalized+component+doc_id keys; no held predictions",
        "sources_sha256": source_shas,
        "roles": {
            role: {
                "document_keys": sorted(set().union(*(document_keys(pair) for pair in pairs)) if pairs else set()),
                "pair_ids": sorted({pair["pair_id"] for pair in pairs}),
            }
            for role, pairs in sorted(groups.items())
        },
    }


def prepare_development(sources, fingerprints):
    if fingerprints.get("version") != VERSION:
        raise ValueError("unknown protected fingerprint version")
    gold, mfava, clauses = sources
    if any(pair.get("split") not in {"train", "val"} for pair in gold):
        raise ValueError("development gold source must contain train/val ONLY")
    if any(pair.get("split") != "train_extra" for pair in mfava):
        raise ValueError("mFAVA development source must contain train_extra ONLY")
    if any(pair.get("split") != "train" for pair in clauses):
        raise ValueError("synthetic development source must contain train ONLY")
    val = reconcile_positive_annotations([repair_text_and_union(pair) for pair in gold if pair["split"] == "val"])
    base_train = [pair for pair in gold if pair["split"] == "train"]
    synthetic = generate(base_train, target_count=1200)
    training_sources = [("gold_v3", base_train), ("mfava_train_v3", mfava), ("ru_clause_gen_v19", clauses), ("rushallu_style_v26_regenerated", synthetic)]
    blocked_keys = set()
    blocked_ids = set()
    for role in fingerprints["roles"].values():
        blocked_keys.update(role["document_keys"])
        blocked_ids.update(role["pair_ids"])
    # Always include CURRENT val as well as the frozen validation fingerprint.
    for pair in val:
        blocked_keys.update(document_keys(pair))
        blocked_ids.add(pair["pair_id"])
    train = []
    quarantine = []
    seen_ids, seen_content = set(), set()
    for source_name, pairs in training_sources:
        for pair in pairs:
            reasons = []
            if document_keys(pair) & blocked_keys:
                reasons.append("document_in_protected_or_val")
            donor_sha = pair.get("donor_document_sha256")
            if donor_sha and "raw:" + donor_sha in blocked_keys:
                reasons.append("donor_in_protected_or_val")
            if pair["pair_id"] in blocked_ids:
                reasons.append("pair_id_in_protected_or_val")
            signature = pair_key(pair)
            if reasons:
                quarantine.append({"pair_id": pair["pair_id"], "source": source_name, "reasons": reasons})
                continue
            repaired = repair_text_and_union(pair)
            repaired.update(split="train", original_split=pair["split"], source_dataset=source_name)
            train.append(repaired)
    train = reconcile_positive_annotations(train)
    unique_train = []
    for pair in train:
        signature = pair_key(pair)
        if pair["pair_id"] in seen_ids or signature in seen_content:
            quarantine.append({"pair_id": pair["pair_id"], "source": pair["source_dataset"], "reasons": ["duplicate_training_pair"]})
            continue
        seen_ids.add(pair["pair_id"])
        seen_content.add(signature)
        unique_train.append(pair)
    return unique_train, val, quarantine


def frozen_integrity(root, outputs, fingerprint_sha, *, acceptance):
    path = root / "data/frozen_manifest.json"
    if not path.exists():
        if not acceptance:
            return {"ok": False, "errors": ["approved data/frozen_manifest.json missing; run manual acceptance first"]}
        return {"ok": True, "bootstrap": True, "checked_outputs": []}
    frozen = json.loads(path.read_text(encoding="utf-8"))
    errors = []
    if frozen.get("all_pass") is not True or frozen.get("version") != VERSION:
        errors.append("unapproved or stale freeze version")
    if frozen.get("protected_fingerprints_sha256") != fingerprint_sha:
        errors.append("protected fingerprint SHA differs from approved freeze")
    for name, info in outputs.items():
        if frozen.get("outputs", {}).get(name, {}).get("sha256") != info["sha256"]:
            errors.append(f"frozen output SHA mismatch: {name}")
    return {"ok": not errors, "errors": errors, "approved_manifest_sha256": sha256(path), "checked_outputs": sorted(outputs)}


def build(out, *, acceptance=False, fingerprint_path=None, reason="", access_log=None, root=ROOT):
    out = Path(out)
    development_paths = [root / name for name in DEVELOPMENT_SOURCES]
    protected_paths = [root / name for name in PROTECTED_SOURCES]
    if acceptance:
        log_access(access_log or out / "access.jsonl", protected_paths, reason, "structural-data-freeze-no-inference")
    elif fingerprint_path is None:
        raise SystemExit("development requires --fingerprints from a successful manual acceptance data-freeze")
    sources = [read_jsonl(path) for path in development_paths]
    source_shas = {name: sha256(root / name) for name in DEVELOPMENT_SOURCES}
    held = None
    if acceptance:
        protected_sets = [read_jsonl(path) for path in protected_paths]
        historical_held = [pair for pairs in protected_sets for pair in pairs if pair.get("split") in {"test", "extra"}]
        current_held = [pair for pair in protected_sets[-1] if pair.get("split") in {"test", "extra"}]
        held = [dict(repair_text_and_union(pair), split="held", original_split=pair["split"]) for pair in current_held]
        held = reconcile_positive_annotations(held)
        # Held membership is immutable. Fail rather than dropping difficult examples.
        if len(held) != 351 or len({pair["pair_id"] for pair in held}) != 351:
            raise ValueError("held351 membership changed")
        source_shas.update({name: sha256(root / name) for name in PROTECTED_SOURCES})
        fingerprints = fingerprint({"historical_held": historical_held, "validation": [pair for pair in sources[0] if pair["split"] == "val"]}, source_shas)
    else:
        fingerprints = json.loads(Path(fingerprint_path).read_text(encoding="utf-8"))
        for name, value in source_shas.items():
            if fingerprints["sources_sha256"].get(name) != value:
                raise ValueError(f"stale data-freeze fingerprint for {name}; rerun manual acceptance, not held locally")
    train, val, quarantine = prepare_development(sources, fingerprints)
    groups = {"train": train, "val": val}
    if held is not None:
        groups["held"] = held
    qc = {"datasets": {role: inspect_strict(pairs, preserve_evaluation_membership=role in {"val", "held"}) for role, pairs in groups.items()}, "isolation": split_integrity(groups)}
    qc["all_pass"] = all(result["ok"] for result in qc["datasets"].values()) and qc["isolation"]["ok"]
    if not train or not val:
        qc["all_pass"] = False
    outputs = {}
    for role, pairs in groups.items():
        name = "held351_v4.jsonl" if role == "held" else f"{role}.jsonl"
        write_jsonl(out / name, pairs)
        outputs[name] = {"sha256": sha256(out / name), "bytes": (out / name).stat().st_size, "pairs": len(pairs), "spans": sum(len(pair["spans"]) for pair in pairs)}
    write_json(out / "quarantine.json", {"pairs": quarantine, "count": len(quarantine)})
    write_json(out / "protected_fingerprints.json", fingerprints)
    qc["frozen_output_integrity"] = frozen_integrity(root, outputs, sha256(out / "protected_fingerprints.json"), acceptance=acceptance)
    qc["all_pass"] = qc["all_pass"] and qc["frozen_output_integrity"]["ok"]
    write_json(out / "qc.json", qc)
    manifest = {
        "version": VERSION,
        "protocol_version": "1.0.0",
        "label_policy": "C1U+P1: exact inclusive slices; union intersections; pool complementary positive annotations for EXACT identical inputs in ALL splits. Clean-positive conflicts always block. All observations/provenance retained.",
        "positive_annotation_reconciliations": {role: sum("annotation_reconciliation" in pair for pair in pairs) for role, pairs in groups.items()},
        "split_policy": fingerprints["policy"],
        "mode": "manual_acceptance_data_freeze" if acceptance else "development_no_held_access",
        "source_sha256": source_shas,
        "builder_source_sha256": source_manifest(),
        "outputs": outputs,
        "quarantine_count": len(quarantine),
        "quarantine_by_reason": dict(Counter(reason for row in quarantine for reason in row["reasons"])),
        "protected_fingerprints_sha256": sha256(out / "protected_fingerprints.json"),
        "qc_sha256": sha256(out / "qc.json"),
        "all_pass": qc["all_pass"],
        "semantic_labels_manually_verified": False,
        "evaluation_repeats_policy": "Keep immutable source observations/weights and publish repeat counts; conflicting annotations for exact identical input always fail QC. Training repeats are quarantined.",
        "historical_data": "v1/v2/v3 retained for audit only; never valid training inputs outside this registry",
        "prior_models_contaminated": True,
        "prior_models_note": "All legacy heads/checkpoints must be retrained on this registry before acceptance; filtering data cannot untrain weights.",
    }
    write_json(out / "manifest.json", manifest)
    if not qc["all_pass"]:
        print(json.dumps(qc, ensure_ascii=False, indent=2))
        raise SystemExit("strict data QC failed; outputs quarantined, not frozen")
    print(json.dumps({"version": VERSION, "outputs": outputs, "quarantine_count": len(quarantine), "all_pass": True}, ensure_ascii=False, indent=2))
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="out/data")
    parser.add_argument("--acceptance", action="store_true")
    parser.add_argument("--reason", default="")
    parser.add_argument("--access-log", default="out/acceptance/access.jsonl")
    parser.add_argument("--fingerprints", default=None)
    args = parser.parse_args(argv)
    build(args.out, acceptance=args.acceptance, fingerprint_path=args.fingerprints, reason=args.reason, access_log=args.access_log)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
