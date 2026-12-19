"""CI-only V6 adapters/QC, conservative quarantine and research-registry proposal.

No protected file is opened. Corpus labels on VAL/historical-held overlapping
auxiliary records are skipped before calling an annotation adapter. The new
JSONL files are NOT admitted until a separate committed successful-CI approval
pins their exact manifest in the supported training registry loader.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.auxiliary_adapters_v6 import AdapterError, adapt
from tools.auxiliary_census_v6 import deny_protected_opens, document_pair, records, overlap, lfs_pointer
from tools.data_quality import document_keys, normalized, pair_key, text_hash
from tools.protocol_common import provenance, sha256, write_json
from tools.span_coordinates import CoordinateError, INCLUSIVE, inspect_pairs, length_summary, from_start_and_text
from tools.training_registry import load_registry, load_approved_freeze

VERSION = "v6-auxiliary-research-1"
SILVER_PATHS = {"Dataset/RAGTruth_ru/ragtruth_ru.jsonl", "Dataset/RAGTruth_ru/ragtruth_ru_negative.jsonl"}
OUTPUTS = ("silver_train.jsonl", "mfava_human_train_ready.jsonl", "mfava_probe.jsonl",
           "mfava_paired_human.jsonl", "mfava_paired_our_gold.jsonl")


def write_jsonl(path, pairs):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for pair in pairs:
            handle.write(json.dumps(pair, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")


def index(registry):
    train, val, parent = load_registry(registry, with_provenance=True)
    frozen, _ = load_approved_freeze()
    path = ROOT / "data/protected_fingerprints.json"
    if sha256(path) != frozen["protected_fingerprints_sha256"]:
        raise ValueError("unapproved protected fingerprints")
    protected = json.loads(path.read_text())
    keys = {k: set(v["document_keys"]) for k, v in protected["roles"].items()}
    ids = {k: set(v["pair_ids"]) for k, v in protected["roles"].items()}
    keys["approved_train"] = set().union(*(document_keys(p) for p in train))
    ids["approved_train"] = {p["pair_id"] for p in train}
    history = {}
    for name in ("mfava_train_extra", "mfava_train_v2", "mfava_train_v3"):
        history[name] = list(records(ROOT / "artifacts" / (name + ".jsonl")))
        keys[name] = set().union(*(document_keys(p) for p in history[name]))
        ids[name] = {p["pair_id"] for p in history[name]}
    return train, val, parent, keys, ids, history


def blocked(pair, keys, ids):
    hits, detail = overlap(pair, keys, ids)
    return [r for r in ("historical_held", "validation") if hits.get(r)], hits, detail


def choose_silver(pairs, *, positive_limit=600, negative_limit=150):
    """SHA-ranked unique inputs/documents; never choose using VAL performance."""
    chosen, seen_inputs, seen_docs, rejected = [], set(), set(), []
    counts = Counter()
    for p in sorted(pairs, key=lambda p: hashlib.sha256(p["pair_id"].encode()).hexdigest()):
        kind = "positive" if p["spans"] else "negative"
        limit = positive_limit if p["spans"] else negative_limit
        reason = None
        if pair_key(p) in seen_inputs:
            reason = "duplicate_silver_input"
        elif text_hash(normalized(p["document_text"])) in seen_docs:
            reason = "duplicate_selected_silver_document"
        elif counts[kind] >= limit:
            reason = "fixed_preregistered_source_limit"
        if reason:
            rejected.append({"pair_id": p["pair_id"], "source": p["source_path"], "reason": reason})
            continue
        chosen.append(p)
        counts[kind] += 1
        seen_inputs.add(pair_key(p))
        seen_docs.add(text_hash(normalized(p["document_text"])))
    return chosen, rejected, dict(counts)


def qc_view(pair):
    if "weak_fact_units" in pair:
        return dict(pair, spans=pair["weak_fact_units"])
    return pair


def paired_reference(human, train):
    ours = {p["pair_id"]: p for p in train}
    left, right = [], []
    for pair in human:
        old = ours.get(pair["pair_id"])
        if old is not None and (old["document_text"], old["model_output"]) == (pair["document_text"], pair["model_output"]):
            left.append(pair)
            right.append(dict(old, split="train", supervision_role="approved_parent_C1_gold_training_diagnostic"))
    return left, right


def exposure_for(pair, train, keys, ids):
    _, hits, _ = blocked(pair, keys, ids)
    document = normalized(pair["document_text"])
    exact_donor_fragments, answer_fragments = [], []
    for p in train:
        if p.get("source_dataset") == "ru_clause_gen_v19":
            for s in p.get("spans", []):
                value = normalized(s.get("text", ""))
                if s.get("donor_corpus") == "mfava_ru" and len(value) >= 12 and value in document:
                    exact_donor_fragments.append(p["pair_id"])
        value = normalized(p["model_output"])
        if len(value) >= 30 and value in document:
            answer_fragments.append(p["pair_id"])
    return {"direct_training_or_document_exposure": {r: hits.get(r, False) for r in
                ("approved_train", "mfava_train_extra", "mfava_train_v2", "mfava_train_v3")},
            "approved_v19_matching_donor_pair_ids": sorted(set(exact_donor_fragments)),
            "approved_training_answer_in_reference_pair_ids": sorted(set(answer_fragments)),
            "historical_v19_candidate_donor_pool": True,
            "historical_pool_source": "tools/gen_ru_clause_v19.py load_corpora: all Russian references considered for donors; legacy per-source donor ledger incomplete",
            "independence_established": False,
            "independence_reason": "historical source-pool exposure and incomplete full legacy donor provenance; absence of an exact match is not proof of no training exposure"}


def source_scan(spec, expected_sha, keys, ids, english_sources):
    path = ROOT / spec["path"]
    report = {"path": spec["path"], "source_coordinate_convention": spec["coordinate_convention"],
              "output_coordinate_convention": INCLUSIVE, "source_annotation": spec["annotation"],
              "rights": spec["rights"], "previous_use": spec["previous_use"]}
    if spec["admission"] == "protected_metadata_only_no_open":
        return dict(report, status="existing_public_metadata_only_no_open_no_fresh_QC"), [], [], []
    if not path.exists():
        return dict(report, status="missing_no_QC_no_admission"), [], [], []
    digest = sha256(path)
    if expected_sha != digest:
        raise ValueError("source changed after census: " + spec["path"])
    report["sha256"] = digest
    pointer = lfs_pointer(path)
    if pointer:
        return dict(report, status="LFS_pointer_not_data", lfs=pointer), [], [], []
    counts, reasons, kinds = Counter(), Counter(), Counter()
    overlap_counts = {r: Counter() for r in keys}
    overlap_docs = {r: set() for r in keys}
    kept, quarantine, mapping = [], [], []
    seen_ids, seen_pairs, seen_doc = set(), set(), set()
    original_text_missing = original_text_present = source_spans = 0
    qa_lengths, claim_unit_lengths, evidence_unit_lengths = [], [], []
    for n, raw in enumerate(records(path)):
        counts["raw_records"] += 1
        if not isinstance(raw, dict):
            reasons["non_object_record"] += 1
            continue
        if "mFAVA_ru" in spec["path"] and raw.get("language") != "russian":
            counts["other_language_not_in_scope"] += 1
            continue
        if spec["path"] == "Dataset/RAGTruth_en/response.jsonl":
            source = english_sources.get(str(raw.get("source_id")))
            if source:
                value = source.get("source_info")
                document = json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, dict) else value
                identity_row = dict(raw, document_text=document)
            else:
                identity_row = raw
        else:
            identity_row = raw
        identity, _, _ = document_pair(identity_row, n, spec["path"])
        identity["donor_document_sha256"] = raw.get("donor_document_sha256")
        counts["scoped_records"] += 1
        if not identity["document_text"]:
            reasons["unmapped_document_not_admissible"] += 1
            quarantine.append({"source": spec["path"], "source_row": n, "pair_id": identity["pair_id"], "reason": "unmapped_document"})
            continue
        reject, hits, detail = blocked(identity, keys, ids)
        doc_hash = text_hash(normalized(identity["document_text"]))
        for role, hit in hits.items():
            if hit:
                overlap_counts[role]["pairs"] += 1
                overlap_counts[role]["pair_id_matches"] += detail[role]["pair_id"]
                overlap_counts[role]["document_matches"] += detail[role]["document"]
                overlap_docs[role].add(doc_hash)
        if "mFAVA_ru" in spec["path"]:
            ident = identity["pair_id"]
            in_any_gold = ident in ids["historical_held"] or ident in ids["mfava_train_v2"] or ident in ids["mfava_train_v3"]
            mapping.append({"pair_id": ident, "source_row": n, "document_fingerprint": doc_hash,
                            "gold1200_v1_extra200_pair_member": ident in ids["historical_held"],
                            "gold1200_v2_train_pair_member": ident in ids["mfava_train_v2"],
                            "gold1200_v3_train_pair_member": ident in ids["mfava_train_v3"],
                            "train_extra48_pair_member": ident in ids["mfava_train_extra"],
                            "outside_union_of_all_gold1200_versions": not in_any_gold,
                            "current_extra50_pair_member": False if not in_any_gold or ident in ids["mfava_train_v2"] else None,
                            "extra50_mapping_note": "null means union-only public fingerprints do not identify current held membership; never reopen held to fill it",
                            "overlap_roles": hits, "quarantined": bool(reject)})
        if reject:
            counts["protected_annotations_not_parsed"] += 1
            quarantine.append({"source": spec["path"], "source_row": n, "pair_id": identity["pair_id"],
                               "reason": "auxiliary_document_or_pair_in_" + "+".join(reject), "annotation_adapter_called": False})
            continue
        counts["unprotected_records"] += 1
        if not identity["model_output"]:
            # QA answers are offsets in the context, NOT hallucinations in an answer.
            answers = raw.get("answers")
            if isinstance(answers, dict):
                starts, texts = answers.get("answer_start", []), answers.get("text", [])
                if len(starts) != len(texts):
                    reasons["extractive_QA_answer_array_mismatch"] += 1
                for start, text in zip(starts, texts):
                    try:
                        unit = from_start_and_text(identity["document_text"], start, text)
                        qa_lengths.append(unit["end"] - unit["start"] + 1)
                    except (CoordinateError, TypeError):
                        reasons["extractive_QA_coordinate_or_text_error"] += 1
            counts["document_or_extractive_QA_only_NOT_hallucination_gold"] += 1
            continue
        if isinstance(raw.get("spans"), list):
            source_spans += len(raw["spans"])
        try:
            p = adapt(raw, n, spec, english_sources=english_sources)
            p.update(source_path=spec["path"], source_row=n)
            view = qc_view(p)
            check = inspect_pairs([view], source_convention=INCLUSIVE)
            if not check["coordinate_text_ok"] or check["duplicate_spans"]:
                raise AdapterError("converted pair failed coordinate/text/duplicate-span QC")
            if p.get("weak_evidence_fact_units"):
                evidence_check = inspect_pairs([dict(p, model_output=p["document_text"], spans=p["weak_evidence_fact_units"])], source_convention=INCLUSIVE)
                if not evidence_check["coordinate_text_ok"]:
                    raise AdapterError("RuFacts evidence-fact QC failed")
            signature = pair_key(p)
            if p["pair_id"] in seen_ids or signature in seen_pairs:
                raise AdapterError("duplicate_source_pair_id_or_normalized_input")
            if "weak_fact_units" in p:
                claim_unit_lengths.extend(s["end"] - s["start"] + 1 for s in p["weak_fact_units"])
                evidence_unit_lengths.extend(s["end"] - s["start"] + 1 for s in p["weak_evidence_fact_units"])
            for s in p.get("spans", []):
                kinds[str(s.get("type_src", s.get("type")))] += 1
                original_text_missing += s.get("original_annotation_text_present") is False
                original_text_present += s.get("original_annotation_text_present") is True
            counts["repeated_documents_among_passed_rows"] += doc_hash in seen_doc
            seen_doc.add(doc_hash)
            seen_ids.add(p["pair_id"])
            seen_pairs.add(signature)
            kept.append(p)
        except (AdapterError, CoordinateError, ValueError, TypeError, KeyError) as error:
            # Reasons only; never serialize raw texts, snippets or annotations.
            reason = str(error)
            allowed_prefixes = ("mFAVA ", "RuFacts ", "RusHallu ", "RAGTruth ", "unverified ", "explicit ", "span ", "annotated ", "empty,", "converted ", "duplicate_", "string ")
            if not reason.startswith(allowed_prefixes):
                reason = type(error).__name__ + "_source_adapter_rejected_record"
            reasons[reason] += 1
            quarantine.append({"source": spec["path"], "source_row": n, "pair_id": identity["pair_id"], "reason": reason})
    qc = inspect_pairs([qc_view(p) for p in kept], source_convention=INCLUSIVE)
    report.update(status="scanned_QC_failed_rows_quarantined_NOT_automatic_admission", counts=dict(counts),
                  rejection_reasons=dict(sorted(reasons.items())), source_spans_on_unprotected_rows=source_spans,
                  passed_rows_qc=qc, original_independent_span_text_missing=original_text_missing,
                  original_independent_span_text_present=original_text_present, span_source_types=dict(kinds),
                  extractive_QA_span_lengths_NOT_hallucination=length_summary(qa_lengths),
                  weak_claim_fact_unit_lengths_NOT_boundary_gold=length_summary(claim_unit_lengths),
                  weak_evidence_fact_unit_lengths_NOT_boundary_gold=length_summary(evidence_unit_lengths),
                  overlap={r: {**dict(c), "documents": len(overlap_docs[r])} for r, c in overlap_counts.items()},
                  annotations_on_protected_overlaps_skipped=True)
    return report, kept, quarantine, mapping


def run(args):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("SPANVER_ACCEPTANCE"):
        raise ValueError("auxiliary corpus QC is CI-only; no held/acceptance context")
    deny_protected_opens()
    train, val, parent, keys, ids, history = index(args.registry)
    census = json.loads(Path(args.census).read_text())
    if census["provenance"]["run_id"] != "47501895534" or census["provenance"]["sha"] != "7a04b173b751436d10834ba471d0e437537a1d1c":
        raise ValueError("requires original preregistered successful census identity")
    original_shas = {s["path"]: s.get("sha256") for s in census["sources"]}
    source_path = ROOT / args.sources
    specs = json.loads(source_path.read_text())["sources"]
    english_sources = {str(s["source_id"]): s for s in records(ROOT / "Dataset/RAGTruth_en/source_info.jsonl")}
    reports, quarantine, mappings, human, silver = [], [], [], [], []
    for spec in specs:
        report, kept, excluded, mapping = source_scan(spec, original_shas.get(spec["path"]), keys, ids, english_sources)
        reports.append(report)
        quarantine.extend(excluded)
        mappings.extend(mapping)
        if "mFAVA_ru" in spec["path"]:
            human.extend(kept)
        if spec["path"] in SILVER_PATHS:
            silver.extend(p for p in kept if p["supervision_role"] == "MT_weak_TRAIN_only_never_evaluation_gold")
        print(spec["path"], report["status"], "passed", len(kept), "quarantined", len(excluded), flush=True)
    silver, capped, silver_counts = choose_silver(silver)
    quarantine.extend(capped)
    by_id = {p["pair_id"]: p for p in human}
    for m in mappings:
        p = by_id.get(m["pair_id"])
        if p is not None:
            m["exposure"] = exposure_for(p, train, keys, ids)
            m["qc_passed"] = True
        else:
            m["qc_passed"] = False
    outside_ids = {m["pair_id"] for m in mappings if m["outside_union_of_all_gold1200_versions"] and not m["quarantined"]}
    probe = [p for p in human if p["pair_id"] in outside_ids]
    paired_human, paired_ours = paired_reference(human, train)
    groups = {"silver_train.jsonl": silver, "mfava_human_train_ready.jsonl": human,
              "mfava_probe.jsonl": probe, "mfava_paired_human.jsonl": paired_human,
              "mfava_paired_our_gold.jsonl": paired_ours}
    out = ROOT / args.out
    private = out / "registry"
    outputs, output_checks = {}, {}
    for name, pairs in groups.items():
        check = inspect_pairs(pairs, source_convention=INCLUSIVE)
        prohibited = sum(bool(blocked(p, keys, ids)[0]) for p in pairs)
        if not check["deduplicated_admission_ok"] or prohibited:
            raise ValueError("proposed auxiliary output failed QC/isolation: " + name)
        write_jsonl(private / name, pairs)
        outputs[name] = {"sha256": sha256(private / name), "bytes": (private / name).stat().st_size,
                         "pairs": len(pairs), "spans": sum(len(p["spans"]) for p in pairs),
                         "role": "train" if name == "silver_train.jsonl" else "diagnostic_or_future_human_augmentation_not_this_experiment",
                         "coordinate_convention": INCLUSIVE}
        output_checks[name] = {"qc": check, "prohibited_overlap_pairs": prohibited}
    mfava_v2 = next(r for r in reports if r["path"] == "artifacts/mfava_train_v2.jsonl")
    v19 = next(r for r in reports if r["path"] == "artifacts/ru_clause_gen_v19.jsonl")
    regression = {"held_v1_pair_ids_in_mfava_v2_train": mfava_v2["overlap"]["historical_held"]["pair_id_matches"],
                  "expected_historical_held_v1_pair_ids": 102,
                  "held_v1_102_regression_passed": mfava_v2["overlap"]["historical_held"]["pair_id_matches"] == 102,
                  "v19_documents_in_historical_held_union": v19["overlap"]["historical_held"]["documents"],
                  "current_held_v19_document_count": None,
                  "reported_current_held_3_regression_status": "version-specific public fingerprints unavailable; exact 3 cannot be independently verified without prohibited held reads. Every union overlap is quarantined, a strict superset of current held.",
                  "current_held_covered_by_historical_union": True}
    if not regression["held_v1_102_regression_passed"]:
        raise ValueError("known held-v1 training contamination regression changed")
    probe_lock = {"schema": "v6-mfava-probe-lock-v1", "created_before_any_probe_inference": True,
                  "parent_registry": parent, "input_source_sha256": original_shas["Dataset/mFAVA_ru/test.json"],
                  "head_sha256": sha256(ROOT / "spanver/model_head.json"),
                  "evaluator_sha256": sha256(ROOT / "spanver/evaluate.py"),
                  "candidate_universe_sha256": sha256(ROOT / "spanver/protocol_candidates.py"),
                  "adapter_sha256": sha256(ROOT / "tools/auxiliary_adapters_v6.py"),
                  "cohorts": {name: outputs[name] for name in OUTPUTS if name.startswith("mfava_")},
                  "outside_all_gold1200_pair_ids": [p["pair_id"] for p in probe],
                  "paired_historical_training_pair_ids": [p["pair_id"] for p in paired_human],
                  "independent_probe_pairs": 0,
                  "independence_limitation": "legacy v19 harvested this source pool; complete historical per-example donor nonexposure cannot be established. All reported model-human results are exposure-qualified diagnostics, never fresh independent evaluation.",
                  "type_accuracy_comparable": False, "gold_review_AB_agreement": None,
                  "provenance": provenance()}
    report = {"schema": "auxiliary-QC-isolation-v6-v1", "version": VERSION, "provenance": provenance(),
              "parent": parent, "sources_manifest_sha256": sha256(source_path),
              "sources": reports, "outputs": outputs, "output_checks": output_checks,
              "quarantine_records": len(quarantine), "quarantine_by_reason": dict(Counter(q["reason"] for q in quarantine)),
              "historical_regressions": regression, "silver_selection_counts": silver_counts,
              "mfava_total_Russian_mapped": len(mappings), "mfava_human_QC_unprotected_ready_pairs": len(human),
              "mfava_outside_all_gold1200_probe_pairs": len(probe), "mfava_historical_paired_reference_pairs": len(paired_human),
              "protected_files_opened": [], "auxiliary_protected_overlaps_fingerprinted_but_not_annotated_or_inferred": True,
              "source_QC_scope": "available unprotected records; mixed protected/archive files are not reopened. Missing/LFS/no-boundary-label data are explicitly not admitted.",
              "normalization_scope": "existing full/component raw/NFC-casefold-whitespace hashes and supplied document/pair IDs; no semantic paraphrase detection",
              "source_priority_after_review": ["reviewed_gold", "mFAVA_human", "silver", "synthetic"],
              "final_campaign_retrain_authorized": False, "human_review_completed": False,
              "proposal_only_until_separate_pinned_CI_approval": True,
              "all_proposed_outputs_QC_isolated": True, "all_pass": bool(silver) and len(mappings) == 267}
    write_json(out / "auxiliary-qc.json", report)
    write_json(out / "auxiliary-mapping.json", {"provenance": provenance(), "mfava": mappings})
    write_json(out / "auxiliary-quarantine.json", {"provenance": provenance(), "records": quarantine})
    write_json(private / "probe-lock.json", probe_lock)
    manifest = {"schema": "v6-auxiliary-research-registry-v1", "version": VERSION,
                "purpose": "authorized_parallel_A-E_research_only_not_final_campaign_retrain",
                "coordinate_convention": INCLUSIVE, "parent_approved_manifest_sha256": parent["approved_data_manifest_sha256"],
                "parent_training_data_sha256": parent["training_data_sha256"], "outputs": outputs,
                "protected_fingerprints_sha256": sha256(ROOT / "data/protected_fingerprints.json"),
                "source_sha256": {r["path"]: r["sha256"] for r in reports if r.get("sha256")},
                "sources_manifest_sha256": sha256(source_path), "qc_sha256": sha256(out / "auxiliary-qc.json"),
                "quarantine_sha256": sha256(out / "auxiliary-quarantine.json"),
                "probe_lock_sha256": sha256(private / "probe-lock.json"),
                "source_priority_after_review": report["source_priority_after_review"],
                "supervision_role": "MT_weak_TRAIN_only_never_evaluation_gold",
                "all_pass": report["all_pass"], "final_campaign_training_authorized": False,
                "provenance": provenance()}
    write_json(private / "auxiliary-manifest.json", manifest)
    write_json(out / "auxiliary-registry-receipt.json", {"provenance": provenance(), "manifest_sha256": sha256(private / "auxiliary-manifest.json"),
                "manifest": manifest, "probe_lock": probe_lock, "protected_files_opened": []})
    return 0 if report["all_pass"] else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="out/data")
    parser.add_argument("--census", required=True)
    parser.add_argument("--sources", default="data/auxiliary_sources_v6.json")
    parser.add_argument("--out", default="out/v6-auxiliary-qc")
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
