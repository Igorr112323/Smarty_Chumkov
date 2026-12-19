"""Explicit auxiliary adapters. Converted coordinates are inclusive, never gold by implication."""
import json
import re

from tools.auxiliary_census_v6 import document_pair
from tools.span_coordinates import CoordinateError, EXCLUSIVE, INCLUSIVE, from_start_and_text, to_inclusive

# Primary upstream evaluation_script.py defines all six as hallucination types.
MFAVA_TAGS = {"entity", "relation", "invented", "contradictory", "unverifiable", "subjective"}
MFAVA_ALIASES = {"unverified": "unverifiable", "conradictory": "contradictory",
                 "unvented": "invented", "unverifiabe": "unverifiable"}
TAG_RE = re.compile(r"<(/?)([a-zA-Z_]+)>")
RAG_TYPES = {"Evident Conflict": "contradiction", "Subtle Conflict": "contradiction",
             "Evident Baseless Info": "unsupported_addition", "Subtle Baseless Info": "unsupported_addition"}


class AdapterError(ValueError):
    pass


def parse_mfava_annotation(annotation, answer):
    """Walk source markup positions; stripped markup must equal the raw answer.

    All six upstream hallucination types are retained, including entity,
    relation and subjective. No minimum-three-character filter, first-match
    fallback, whitespace normalization or clause expansion. Source ontology is
    retained, so human/model type accuracy must NOT be claimed comparable.
    """
    if not isinstance(annotation, str) or not isinstance(answer, str):
        raise AdapterError("mFAVA annotation and generated_text must be strings")
    plain, cursor, offset, stack, spans = [], 0, 0, [], []
    for match in TAG_RE.finditer(annotation):
        chunk = annotation[cursor:match.start()]
        plain.append(chunk)
        offset += len(chunk)
        tag = match.group(2).lower()
        canonical = MFAVA_ALIASES.get(tag, tag)
        if canonical not in MFAVA_TAGS:
            raise AdapterError("mFAVA unknown source tag")
        if match.group(1):
            if not stack or stack[-1][0] != tag:
                raise AdapterError("mFAVA unbalanced or crossing source tags")
            _, start = stack.pop()
            if start == offset:
                raise AdapterError("mFAVA empty tagged range")
            spans.append({"start": start, "end": offset - 1, "type": canonical,
                          "type_src": tag, "source_ontology": "MFAVA-six",
                          "original_annotation_text_present": True})
        else:
            stack.append((tag, offset))
        cursor = match.end()
    plain.append(annotation[cursor:])
    if stack:
        raise AdapterError("mFAVA unclosed source tag")
    if "".join(plain) != answer:
        raise AdapterError("mFAVA untagged annotation differs from raw generated_text")
    for span in spans:
        span.update(to_inclusive(answer, span["start"], span["end"], source_convention=INCLUSIVE))
    return sorted(spans, key=lambda s: (s["start"], s["end"], s["type"]))


def mfava(row, index):
    pair, _, _ = document_pair(row, index, "Dataset/mFAVA_ru/test.json")
    if row.get("language") != "russian":
        raise AdapterError("mFAVA adapter only accepts Russian subset")
    spans = parse_mfava_annotation(row.get("gold_annotations"), pair["model_output"])
    return dict(pair, spans=spans, clean=not spans, split="train", source_dataset="mfava_human_v6",
                label_origin="original Russian human gold_annotations; source identity pinned separately",
                source_coordinate_convention="xml_tagged_unicode_characters", coordinate_convention=INCLUSIVE,
                supervision_role="human_original_boundaries_not_C1", source_index=index)


def fact_list(value):
    if value is None or value == "":
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError as error:
            raise AdapterError("RuFacts fact field is non-JSON string") from error
    if isinstance(value, dict):
        return [value[k] for k in sorted(value)]
    if isinstance(value, list):
        return value
    raise AdapterError("RuFacts facts must be dictionary, list, null or JSON string")


def fact_units(value, text):
    units = []
    for fact in fact_list(value):
        if not isinstance(fact, dict) or not isinstance(fact.get("range"), (list, tuple)) or len(fact["range"]) != 2:
            raise AdapterError("RuFacts fact missing two-element range")
        if not isinstance(fact.get("span"), str):
            raise AdapterError("RuFacts fact missing original annotation text")
        start, end = fact["range"]
        try:
            converted = to_inclusive(text, start, end, source_convention=EXCLUSIVE, annotated_text=fact["span"])
        except CoordinateError as error:
            raise AdapterError("RuFacts invalid fact coordinate/text: " + str(error)) from error
        units.append(dict(converted, type="fact_unit", source_range=[start, end]))
    return units


def rufacts(row, index, path):
    pair, _, _ = document_pair(row, index, path)
    label = row.get("label")
    if type(label) is not int or label not in {0, 1}:
        raise AdapterError("RuFacts explicit binary pair label required")
    claim_units = fact_units(row.get("claim_facts"), pair["model_output"])
    evidence_units = fact_units(row.get("evidence_facts"), pair["document_text"])
    return dict(pair, pair_id="rufacts-" + str(row.get("idx", index)), split="train", spans=[],
                source_dataset="rufacts_weak_v6", weak_pair_label=label,
                weak_fact_units=claim_units, weak_evidence_fact_units=evidence_units,
                source_coordinate_convention=EXCLUSIVE, coordinate_convention=INCLUSIVE,
                supervision_role="weak_candidate_classification_only_NOT_boundary_gold",
                label_origin="competition fact units and pair labels; organizer rights restricted")


def canonical(row, index, path, *, source_convention=INCLUSIVE, weak=False):
    pair, _, _ = document_pair(row, index, path)
    spans = []
    raw = row.get("spans")
    if not isinstance(raw, list):
        raise AdapterError("explicit span list required")
    for span in raw:
        if not isinstance(span, dict):
            raise AdapterError("span must be an object")
        if span.get("verified") is False:
            raise AdapterError("unverified transferred span: entire pair quarantined, never made clean")
        source_end = span.get("end_exclusive", span.get("end")) if source_convention == EXCLUSIVE else span.get("end")
        converted = to_inclusive(pair["model_output"], span.get("start"), source_end,
                                 source_convention=source_convention, annotated_text=span.get("text"))
        source_type = span.get("label_type", span.get("type", "unsupported_addition"))
        kind = RAG_TYPES.get(source_type, source_type)
        spans.append(dict(converted, type=kind, type_src=source_type,
                          original_annotation_text_present=isinstance(span.get("text"), str)))
    return dict(pair, spans=spans, clean=not spans, split="train", original_split=row.get("split"),
                source_dataset="ragtruth_ru_silver_v6" if weak else path,
                source_coordinate_convention=source_convention, coordinate_convention=INCLUSIVE,
                supervision_role="MT_weak_TRAIN_only_never_evaluation_gold" if weak else "archival_audit_not_new_admission",
                label_origin="machine translation transferred labels NOT human Russian" if weak else "source derivative; no new semantic verification")


def ragtruth_en(row, index, sources):
    source = sources.get(str(row.get("source_id")))
    if source is None:
        raise AdapterError("RAGTruth response source_id join missing")
    document = source.get("source_info")
    if isinstance(document, dict):
        document = json.dumps(document, ensure_ascii=False, sort_keys=True)
    pair = {"pair_id": "ragtruth-en-" + str(row["id"]), "document_text": document,
            "model_output": row.get("response"), "spans": row.get("labels")}
    converted = canonical(pair, index, "Dataset/RAGTruth_en/response.jsonl", source_convention=EXCLUSIVE)
    converted.update(source_dataset="ragtruth_en_human_v6", original_split=row.get("split"),
                     label_origin="original English human RAGTruth, NOT human Russian",
                     supervision_role="English_domain_initialization_pretraining_only")
    return converted


def rushallu_csv(row, index, path):
    from spanver.answer_json import parse_answer
    pair, _, _ = document_pair(row, index, path)
    spans = []
    for item in parse_answer(row.get("answer"), pair["pair_id"]):
        fragment = item["text"]
        if not isinstance(fragment, str) or not fragment:
            raise AdapterError("RusHallu empty/non-text span")
        first = pair["model_output"].find(fragment)
        if first < 0 or pair["model_output"].find(fragment, first + 1) >= 0:
            raise AdapterError("RusHallu substring absent or ambiguous; no normalized/fuzzy relocation")
        spans.append(dict(from_start_and_text(pair["model_output"], first, fragment),
                          type=item["type"], original_annotation_text_present=True))
    return dict(pair, spans=spans, clean=not spans, split="train", source_dataset=path,
                coordinate_convention=INCLUSIVE, source_coordinate_convention="span_substring_no_offsets",
                supervision_role="human_strings_audit_NOT_new_labels")


def adapt(row, index, spec, *, english_sources=None):
    path, convention = spec["path"], spec["coordinate_convention"]
    if "mFAVA_ru" in path:
        return mfava(row, index)
    if "/RuFacts/" in path or "/3_rufacts/" in path:
        return rufacts(row, index, path)
    if "/1_rushallu_rag_gold/" in path:
        return rushallu_csv(row, index, path)
    if path == "Dataset/RAGTruth_en/response.jsonl":
        return ragtruth_en(row, index, english_sources or {})
    if convention in {INCLUSIVE, EXCLUSIVE}:
        return canonical(row, index, path, source_convention=convention, weak="Dataset/RAGTruth_ru/" in path or path == "artifacts/ragtruth_ru/data_ru.jsonl")
    pair, _, _ = document_pair(row, index, path)
    return dict(pair, spans=[], split="train", source_dataset=path,
                coordinate_convention=INCLUSIVE, source_coordinate_convention=convention,
                supervision_role="NO_hallucination_boundary_labels")
