# SPDX-License-Identifier: MIT
"""Controlled legal quotation distortions. Pure functions; NO corpus/model IO.

The constructive oracle is exact quotation fidelity to a supplied source unit,
NOT a legal entailment oracle. In particular, obligation->permission is NOT
labelled false as a free-standing legal proposition. Every answer explicitly
claims to reproduce the given wording verbatim. Do not remove that task frame
and reuse these labels for legal inference.

Edit coordinates and annotation-unit coordinates are separate. An omitted
qualification has a zero-width *edit anchor*, never a zero-length positive
span: the surviving, incorrectly attributed quotation unit is labelled.
Source-unit labels may contain supported words. Their policy is fixed before
own-A histogram selection; no clipping, padding or T-derived reannotation.
"""
from collections import Counter, deque
from copy import deepcopy
import re

from spanver.v7_inputs import canonical, digest, isolate_fit, valid_sha
from spanver.v7_span_style import BINS, compare_statistics, length_bin, length_statistics
from tools.data_quality import inspect_strict, normalized, pair_key, text_hash

VERSION = "v7-legal-verbatim-distortions-v1"
COORDINATES = "unicode_character_end_inclusive"
TRUTH_SCOPE = "verbatim_source_quotation_fidelity_NOT_legal_entailment"
PREFIX = "Дословная формулировка приведённого фрагмента: «"
SUFFIX = "»"
KINDS = ("day_basis", "bound_quantifier", "relative_time", "modality",
         "exception_omission", "deadline", "article_reference", "amount")
SPAN_TYPES = {"day_basis": "temporal", "bound_quantifier": "scope",
              "relative_time": "temporal", "modality": "contradiction",
              "exception_omission": "omission", "deadline": "temporal",
              "article_reference": "scope", "amount": "number"}
SCOPES = ("edited_literal", "quantity_phrase", "source_unit")
MAX_UNIT_CHARS = 16000
MAX_CANDIDATES_PER_ACT = 8
BASIS_PAIRS = (("рабочих", "календарных"), ("рабочие", "календарные"),
               ("рабочий", "календарный"), ("рабочего", "календарного"),
               ("рабочим", "календарным"), ("рабочими", "календарными"),
               ("рабочем", "календарном"), ("рабочему", "календарному"))
_MASCULINE = r"(?:заказчик|работник|участник|исполнитель|заявитель|страхователь|орган|оператор|руководитель|арендатор|наниматель)"
_MODAL = re.compile(r"\b(?:допускается|запрещается)\b|\b" + _MASCULINE +
                    r"\s+(?P<personal>вправе|обязан|может|должен)\b", re.I)
_DEADLINE = re.compile(r"\b(?P<number>[1-9]\d{0,3})(?P<rest>\s+(?:(?:рабочих|календарных)\s+)?(?:дней|суток|месяцев|лет|часов|минут))\b", re.I)
_ARTICLE = re.compile(r"\bстать(?:я|и|е|ю|ей|ёй)\s+(?P<number>[1-9]\d{0,3}(?:\.\d{1,3})*)\b", re.I)
_AMOUNT = re.compile(r"(?<![\w.,])(?P<number>(?:[1-9]\d{0,2}(?:[ \u00a0]\d{3})+|[1-9]\d{0,9}))(?P<fraction>[,.]\d{2})?(?P<rest>\s+(?:рублей|рубля|рубль|руб\.))(?=\W|$)", re.I)
_EXCEPTION = re.compile(r",\s*(?:за исключением\s+[^,;.!?\n]+|если иное не установлено\s+[^,;.!?\n]+)(?=[.;]?$)", re.I)
_AMENDMENT = re.compile(r"\b(?:слова?\b.{0,200}\bзаменить|изложить\s+в\s+следующей|дополнить\s+словами|исключить\s+слова)", re.I | re.S)


def document(identifier, text, *, title, payload_sha256, family_id=None):
    """An in-memory source record, not evidence of source approval or CI access."""
    if (not isinstance(identifier, str) or not identifier or not isinstance(title, str)
            or not isinstance(text, str) or not text.strip() or not valid_sha(payload_sha256)
            or (family_id is not None and (not isinstance(family_id, str) or not family_id))):
        raise ValueError("explicit source identity, original text and payload SHA-256 required")
    family = family_id or identifier
    return {"schema": "v7-legal-source-document-v1", "id": identifier, "family_id": family,
            "title": title, "text": text, "payload_sha256": payload_sha256,
            "document_sha256": text_hash(text)}


def _check_document(doc):
    expected = document(doc["id"], doc["text"], title=doc["title"],
                        payload_sha256=doc["payload_sha256"], family_id=doc["family_id"])
    if expected != doc:
        raise ValueError("unaltered source document binding required")


def source_parent(doc):
    _check_document(doc)
    ident = "v7legal-source-" + digest([doc["id"], doc["document_sha256"]])
    return {"pair_id": ident, "split": "train", "document_text": doc["text"],
            "model_output": doc["text"], "spans": [], "clean": True,
            "doc_id": doc["family_id"], "doc_ids": [doc["family_id"]],
            "source_group": "v7legal-family-" + digest(doc["family_id"]),
            "source_document_sha256": doc["document_sha256"],
            "source_only_NOT_a_training_example": True}


def source_units(text):
    """Exact nonempty paragraphs/complete physical lines; never truncate a tail.

    A blank-line block whose nonempty lines all terminate a statement can be
    split along those *existing* line boundaries. Otherwise retain the block.
    This is a quotation unit policy, not an inferred legal-claim parser.
    """
    result = []
    for block in re.finditer(r"[^\n]+(?:\n(?![ \t]*\n)[^\n]+)*", text):
        lines = list(re.finditer(r"[^\n]+", block.group()))
        parts = lines if len(lines) > 1 and all(m.group().rstrip().endswith((".", ";", "!", "?")) for m in lines) else [None]
        for part in parts:
            a, b = (block.start(), block.end()) if part is None else (block.start() + part.start(), block.start() + part.end())
            while a < b and text[a].isspace():
                a += 1
            while b > a and text[b - 1].isspace():
                b -= 1
            unit = text[a:b]
            if (unit and len(unit) <= MAX_UNIT_CHARS and unit.endswith((".", ";", "!", "?"))
                    and not _AMENDMENT.search(unit)):
                result.append((a, b))
    return result


def _case(original, replacement):
    return replacement.upper() if original.isupper() else replacement.capitalize() if original[:1].isupper() else replacement


def _number_class(n):
    return "many" if 11 <= n % 100 <= 14 else "one" if n % 10 == 1 else "few" if 2 <= n % 10 <= 4 else "many"


def _other_number(text):
    """Nearest different positive integer in the same Russian agreement class."""
    space = "\u00a0" if "\u00a0" in text else " " if " " in text else ""
    n = int(text.replace(" ", "").replace("\u00a0", ""))
    for distance in range(1, 101):
        for other in (n + distance, n - distance):
            if other > 0 and _number_class(other) == _number_class(n):
                return f"{other:,}".replace(",", space) if space else str(other)
    raise ValueError("no agreement-preserving numeric replacement")


def _edit(kind, a, b, replacement, *, phrase=None):
    return {"kind": kind, "start": a, "end_exclusive": b, "replacement": replacement,
            "quantity_phrase": list(phrase) if phrase is not None else None}


def discover_edits(unit):
    """Enumerate known wording edits, NOT independently verified legal errors.

    Narrow syntax guards avoid double negation, non-temporal 'до', day-basis
    changes outside days and indiscriminate changes to arbitrary identifiers.
    All reverse modality directions require the explicit verbatim task frame.
    """
    edits = []
    for first, second in BASIS_PAIRS:
        for before, after in ((first, second), (second, first)):
            for m in re.finditer(r"\b" + before + r"(?=\s+(?:дней|день|дня|днём|дням|днями|днях)\b)", unit, re.I):
                edits.append(_edit("day_basis", m.start(), m.end(), _case(m.group(), after)))
    for m in re.finditer(r"\bне\s+(?:менее|более)\b", unit, re.I):
        after = "не более" if m.group().casefold().split()[-1] == "менее" else "не менее"
        edits.append(_edit("bound_quantifier", m.start(), m.end(), _case(m.group(), after)))
    for m in re.finditer(r"\b(?:до|после)(?=\s+(?:\d{1,2}[.\-/]|дня\b|даты\b|подписания\b|поступления\b|получения\b|окончания\b|вступления\b|истечения\b|начала\b))", unit, re.I):
        edits.append(_edit("relative_time", m.start(), m.end(), _case(m.group(), "после" if m.group().casefold() == "до" else "до")))
    modal_pairs = {"вправе": "обязан", "обязан": "вправе", "может": "должен", "должен": "может",
                   "допускается": "запрещается", "запрещается": "допускается"}
    for m in _MODAL.finditer(unit):
        a, b = m.span("personal") if m.group("personal") else m.span()
        if re.search(r"\bне\s*$", unit[:a], re.I):
            continue
        before = unit[a:b]
        edits.append(_edit("modality", a, b, _case(before, modal_pairs[before.casefold()])))
    for m in _EXCEPTION.finditer(unit):
        if unit[:m.start()].strip(" .;\t\n"):
            edits.append(_edit("exception_omission", m.start(), m.end(), ""))
    for m in _DEADLINE.finditer(unit):
        if re.search(r"\b(?:срок\w*|течение|позднее|ранее|после|до|составляет)\b", unit[max(0, m.start() - 100):m.start()], re.I):
            a, b = m.span("number")
            edits.append(_edit("deadline", a, b, _other_number(m.group("number")), phrase=m.span()))
    for m in _ARTICLE.finditer(unit):
        a, b = m.span("number")
        parts = m.group("number").split(".")
        parts[-1] = str(int(parts[-1]) + 1)
        edits.append(_edit("article_reference", a, b, ".".join(parts), phrase=m.span()))
    for m in _AMOUNT.finditer(unit):
        # Do not corrupt an identifier tail, scientific exponent or date.
        a, b = m.span("number")
        if a and (unit[a - 1].isalnum() or unit[a - 1] in ".,/−-"):
            continue
        edits.append(_edit("amount", a, b, _other_number(m.group("number")), phrase=m.span()))
    return sorted(edits, key=lambda e: (KINDS.index(e["kind"]), e["start"], canonical(e)))


def candidate(doc, unit_bounds, edit, *, scope):
    """Construct a positive quotation and its exact, separately audited edit."""
    _check_document(doc)
    ua, ub = unit_bounds
    if (type(ua) is not int or type(ub) is not int or not 0 <= ua < ub <= len(doc["text"])
            or (ua, ub) not in source_units(doc["text"]) or scope not in SCOPES):
        raise ValueError("complete original bounded source quotation unit required")
    unit = doc["text"][ua:ub]
    if edit not in discover_edits(unit):
        raise ValueError("a registered independently recomputable edit is required")
    a, b, after, kind = edit["start"], edit["end_exclusive"], edit["replacement"], edit["kind"]
    changed = unit[:a] + after + unit[b:]
    if normalized(changed) == normalized(unit):
        raise ValueError("normalized no-op cannot be a known quotation distortion")
    if kind == "exception_omission":
        if scope != "source_unit":
            raise ValueError("omission labels the surviving quotation unit, never its deleted characters")
        lo, hi = 0, len(changed)
    elif scope == "source_unit":
        lo, hi = 0, len(changed)
    elif scope == "quantity_phrase":
        if edit["quantity_phrase"] is None:
            raise ValueError("no grammatical quantity phrase registered for this edit")
        lo, right = edit["quantity_phrase"]
        hi = right + len(after) - (b - a)
    else:
        lo, hi = a, a + len(after)
    if not 0 <= lo < hi <= len(changed):
        raise ValueError("nonempty surviving answer annotation required")
    parent = source_parent(doc)
    ident = "v7legal-" + digest([VERSION, doc["id"], doc["payload_sha256"], ua, ub, edit, scope])
    answer = PREFIX + changed + SUFFIX
    span = {"start": len(PREFIX) + lo, "end": len(PREFIX) + hi - 1,
            "text": changed[lo:hi], "type": SPAN_TYPES[kind], "distortion_type": kind}
    return {"schema": "v7-legal-distortion-candidate-v1", "pair_id": ident, "split": "train",
            "doc_id": doc["family_id"], "doc_ids": [doc["family_id"]],
            "source_group": parent["source_group"], "source_document_sha256": doc["document_sha256"],
            "source_pair_ids": [parent["pair_id"]], "document_text": unit,
            "model_output": answer, "spans": [span], "clean": False,
            "provenance": {"generator": VERSION, "truth_scope": TRUTH_SCOPE,
                "source_id": doc["id"], "source_payload_sha256": doc["payload_sha256"],
                "source_unit_start": ua, "source_unit_end_exclusive": ub,
                "source_unit_sha256": text_hash(unit), "distortion_type": kind,
                "edit": deepcopy(edit), "source_edit_start": ua + a, "source_edit_end_exclusive": ua + b,
                "answer_edit_start": len(PREFIX) + a, "answer_edit_end_exclusive": len(PREFIX) + a + len(after),
                "annotation_scope": scope, "annotation_unit_can_include_supported_words": scope != "edited_literal",
                "exact_quotation_mismatch_known_by_construction": True,
                "free_standing_legal_proposition_truth_proven": False,
                "human_semantic_review_completed": False, "task_frame_may_be_removed": False}}


def validate_candidate(row):
    """Recompute text, labels, edit anchors and all source-independent bindings."""
    p = row["provenance"]
    unit, e = row["document_text"], p["edit"]
    a, b, after = e["start"], e["end_exclusive"], e["replacement"]
    if (p.get("generator") != VERSION or p.get("truth_scope") != TRUTH_SCOPE
            or p.get("task_frame_may_be_removed") is not False
            or p.get("free_standing_legal_proposition_truth_proven") is not False
            or p.get("human_semantic_review_completed") is not False
            or p.get("exact_quotation_mismatch_known_by_construction") is not True
            or not valid_sha(p.get("source_payload_sha256"))
            or p.get("source_unit_sha256") != text_hash(unit)
            or e not in discover_edits(unit) or p.get("distortion_type") != e["kind"]):
        raise ValueError("registered source-quotation truth scope and unchanged operation required")
    changed = unit[:a] + after + unit[b:]
    if normalized(changed) == normalized(unit) or row["model_output"] != PREFIX + changed + SUFFIX:
        raise ValueError("unaltered explicitly verbatim quotation task required")
    ua, ub = p["source_unit_start"], p["source_unit_end_exclusive"]
    if (type(ua) is not int or type(ub) is not int or ua < 0 or ub - ua != len(unit)
            or p["source_edit_start"] != ua + a or p["source_edit_end_exclusive"] != ua + b
            or p["answer_edit_start"] != len(PREFIX) + a
            or p["answer_edit_end_exclusive"] != len(PREFIX) + a + len(after)):
        raise ValueError("exact source and answer edit coordinates required")
    scope = p["annotation_scope"]
    if e["kind"] == "exception_omission" and scope != "source_unit":
        raise ValueError("no imaginary span for omitted source text")
    if scope == "source_unit":
        lo, hi = 0, len(changed)
    elif scope == "edited_literal" and after:
        lo, hi = a, a + len(after)
    elif scope == "quantity_phrase" and e["quantity_phrase"] is not None:
        lo, right = e["quantity_phrase"]
        hi = right + len(after) - (b - a)
    else:
        raise ValueError("fixed annotation-unit convention required")
    expected = [{"start": len(PREFIX) + lo, "end": len(PREFIX) + hi - 1,
                 "text": changed[lo:hi], "type": SPAN_TYPES[e["kind"]], "distortion_type": e["kind"]}]
    if (not changed[lo:hi].strip() or row["spans"] != expected or row["clean"] is not False
            or row.get("split") != "train" or not valid_sha(row.get("source_document_sha256"))
            or p.get("annotation_unit_can_include_supported_words") is not (scope != "edited_literal")
            or not inspect_strict([row])["ok"]):
        raise ValueError("unchanged exact nonempty annotation geometry/type required")
    base_id = "v7legal-" + digest([VERSION, p["source_id"], p["source_payload_sha256"], ua, ub, e, scope])
    fit_sha = p.get("own_A_style_fit_ids_sha256")
    expected_id = base_id + "-A-" + fit_sha[:16] if valid_sha(fit_sha) else base_id
    parent_id = "v7legal-source-" + digest([p["source_id"], row["source_document_sha256"]])
    if (row["pair_id"] != expected_id or parent_id not in row.get("source_pair_ids", [])
            or row.get("source_group") != "v7legal-family-" + digest(row.get("doc_id"))
            or row.get("doc_ids") != [row.get("doc_id")]
            or (fit_sha is not None and not valid_sha(fit_sha))):
        raise ValueError("exact operation/annotation/source identity binding required")
    return True


def clean_mate(row):
    validate_candidate(row)
    result = deepcopy(row)
    result.update(pair_id=row["pair_id"] + "-clean", model_output=PREFIX + row["document_text"] + SUFFIX,
                  spans=[], clean=True)
    result["provenance"] = {"generator": VERSION, "truth_scope": TRUTH_SCOPE,
        "variant": "verbatim_clean_mate", "contrast_id": row["pair_id"],
        "distortion_type": row["provenance"]["distortion_type"],
        "source_id": row["provenance"]["source_id"],
        "source_payload_sha256": row["provenance"]["source_payload_sha256"],
        "source_unit_sha256": text_hash(row["document_text"]),
        "human_semantic_review_completed": False, "free_standing_legal_proposition_truth_proven": False}
    if "source_attribution" in row["provenance"]:
        result["provenance"]["source_attribution"] = deepcopy(row["provenance"]["source_attribution"])
    return result


def catalog(documents):
    """One fixed operation/scope per original unit, <=8 units per whole act.

    Scope is hash-assigned BEFORE any gold profile is supplied. Histogram
    selection cannot enlarge a labelled span to force it into another bin.
    This in-memory function grants no permission to read real source bytes.
    """
    parents, rows, seen_sources, seen_inputs, rejected = [], [], set(), set(), Counter()
    by_family = {}
    for doc in sorted(documents, key=lambda d: digest([VERSION, "source-order", d["id"]])):
        _check_document(doc)
        if doc["id"] in seen_sources:
            raise ValueError("unique source records required; no silent source replacement")
        seen_sources.add(doc["id"])
        parents.append(source_parent(doc))
        local = by_family.setdefault(parents[-1]["source_group"], [])
        for bounds in source_units(doc["text"]):
            unit = doc["text"][bounds[0]:bounds[1]]
            edits = discover_edits(unit)
            if not edits:
                rejected["no_registered_operation"] += 1
                continue
            kinds = sorted({e["kind"] for e in edits})
            kind = min(kinds, key=lambda k: digest([VERSION, "kind", doc["id"], bounds, k]))
            e = min((x for x in edits if x["kind"] == kind), key=lambda x: digest([VERSION, "edit", doc["id"], bounds, x]))
            scopes = ["source_unit"] if kind == "exception_omission" else ["edited_literal", "source_unit"]
            if e["quantity_phrase"] is not None:
                scopes.append("quantity_phrase")
            scope = min(scopes, key=lambda s: digest([VERSION, "scope", doc["id"], bounds, s]))
            local.append(candidate(doc, bounds, e, scope=scope))
    # Multiple portal files/editions of the same issuer+date+number are ONE
    # source act, not a way to evade the per-act cap or diversity minimum.
    for family in sorted(by_family):
        local = by_family[family]
        local.sort(key=lambda r: digest([VERSION, "act-cap", r["pair_id"]]))
        rejected["fixed_per_act_cap"] += max(0, len(local) - MAX_CANDIDATES_PER_ACT)
        for row in local[:MAX_CANDIDATES_PER_ACT]:
            # A clean mate is part of the training/QC design, not optional.
            key = pair_key(clean_mate(row))
            if key in seen_inputs:
                rejected["normalized_source_unit_duplicate"] += 1
                continue
            seen_inputs.add(key)
            rows.append(row)
    if len({r["pair_id"] for r in parents}) != len(parents):
        raise ValueError("distinct source parents required")
    return parents, rows, {"source_documents": len(parents), "candidate_units": len(rows),
        "pre_gold_filter_counts": dict(sorted(rejected.items())), "gold_used_for_catalog": False,
        "annotation_scopes_frozen_before_gold": True, "human_semantic_review_completed": False}


def own_a_profile(admitted_gold, fit_ids, excluded_ids):
    if not fit_ids:
        raise ValueError("nonempty own-A gold population required")
    rows, isolation = isolate_fit(admitted_gold, fit_ids, excluded_ids)
    if len(rows) != len(fit_ids) or not inspect_strict(rows)["ok"]:
        raise ValueError("complete unchanged own-A labels after C/T/inner exclusions required")
    lengths = []
    for row in rows:
        for span in row["spans"]:
            # Exactly the repository's whitespace-token-touch convention.
            lengths.append(sum(m.start() <= span["end"] and m.end() - 1 >= span["start"]
                               for m in re.finditer(r"\S+", row["model_output"])))
    if not lengths or any(n < 1 for n in lengths):
        raise ValueError("positive nonempty own-A spans required for legal length matching")
    return {"fit_ids_sha256": digest(sorted(fit_ids)), "statistics": length_statistics(lengths),
            "isolation": isolation, "C_T_or_inner_target_labels_used": False}


def integer_quotas(statistics, total):
    if type(total) is not int or total < 1 or statistics["count"] < 1 or statistics["bins"].get("0", 0):
        raise ValueError("positive target count and nonempty positive own-A histogram required")
    names = [name for name, _, _ in BINS]
    counts = statistics["bins"]
    if sum(counts.get(k, 0) for k in names) != statistics["count"]:
        raise ValueError("complete own-A reference histogram required")
    quotas = {k: total * counts.get(k, 0) // statistics["count"] for k in names}
    order = sorted(names, key=lambda k: (-(total * counts.get(k, 0) % statistics["count"]), names.index(k)))
    for k in order[:total - sum(quotas.values())]:
        quotas[k] += 1
    return quotas


def _balanced_cell_counts(capacities, quotas, per_type):
    """Small integral max-flow: EXACT type balance AND overall length quotas.

    Unlike greedy per-type rounding, this allows omissions to occupy genuine
    long units while other types supply short units. Infeasibility is an error,
    never permission to pad, change labels, drop a type or fit a new seed.
    """
    names = [name for name, _, _ in BINS]
    src, sink = "source", "sink"
    residual, original = {}, {}
    def edge(a, b, cap):
        residual.setdefault(a, {})[b] = cap
        residual.setdefault(b, {})[a] = 0
        original[a, b] = cap
    for kind in KINDS:
        edge(src, "type:" + kind, per_type)
        for name in names:
            edge("type:" + kind, "bin:" + name, capacities.get((kind, name), 0))
    for name in names:
        edge("bin:" + name, sink, quotas[name])
    flow = 0
    while True:
        previous, queue = {src: None}, deque([src])
        while queue and sink not in previous:
            a = queue.popleft()
            for b, cap in residual[a].items():
                if cap > 0 and b not in previous:
                    previous[b] = a
                    queue.append(b)
        if sink not in previous:
            break
        cap, b = len(KINDS) * per_type, sink
        while previous[b] is not None:
            a = previous[b]
            cap = min(cap, residual[a][b])
            b = a
        b = sink
        while previous[b] is not None:
            a = previous[b]
            residual[a][b] -= cap
            residual[b][a] += cap
            b = a
        flow += cap
    if flow != len(KINDS) * per_type:
        raise ValueError("legal type/length quotas infeasible; no reannotation, padding, quota reduction or retry")
    return {(kind, name): original["type:" + kind, "bin:" + name] - residual["type:" + kind]["bin:" + name]
            for kind in KINDS for name in names}


def fit_packet(parents, candidates, admitted_gold, *, fit_ids, excluded_ids,
               per_type=1000, max_tv=0.05, minimum_acts=1000):
    """Fit-local 8k positives + paired clean controls, not a training runner.

    Per-type/TV/resource parameters must be sealed by the future COMMON wave.
    Smaller values are for authored unit fixtures only. This grants neither
    source admission, semantic review, actual fitting nor VAL access.
    """
    if (type(per_type) is not int or per_type < 1 or type(minimum_acts) is not int or minimum_acts < 1
            or type(max_tv) not in (int, float) or not 0 <= max_tv <= 1):
        raise ValueError("explicit finite fixed legal arm parameters required")
    profile = own_a_profile(admitted_gold, fit_ids, excluded_ids)
    if not parents or any(p.get("source_only_NOT_a_training_example") is not True for p in parents):
        raise ValueError("complete explicit source-parent lineage required")
    source_bindings = [r.get("provenance", {}).get("source_attribution") for r in parents + candidates]
    source_binding = next((b for b in source_bindings if b is not None), None)
    if source_binding is not None:
        from spanver.v7_legal_source_policy import attribution
        if not isinstance(source_binding, dict):
            raise ValueError("BOTH source notices required for all source/positive rows")
        expected = attribution(approval_sha256=source_binding.get("source_approval_sha256"),
            resolution_sha256=source_binding.get("scope_resolution_sha256"),
            exclusions_sha256=source_binding.get("named_exclusions_sha256"))
        if any(b != expected for b in source_bindings):
            raise ValueError("BOTH source notices required for all source/positive rows before selection")
    for row in candidates:
        validate_candidate(row)
    if any(v > MAX_CANDIDATES_PER_ACT for v in Counter(r["source_group"] for r in candidates).values()):
        raise ValueError("fixed whole-act candidate cap exceeded")
    population = admitted_gold + parents + candidates
    retained, isolation = isolate_fit(population, [r["pair_id"] for r in candidates], excluded_ids)
    cells = {}
    for row in retained:
        n = len(re.findall(r"\S+", row["spans"][0]["text"]))
        key = row["provenance"]["distortion_type"], length_bin(n)
        cells.setdefault(key, []).append(row)
    quotas = integer_quotas(profile["statistics"], per_type * len(KINDS))
    allocation = _balanced_cell_counts({k: len(v) for k, v in cells.items()}, quotas, per_type)
    selected = []
    for key, count in allocation.items():
        selected.extend(sorted(cells.get(key, []), key=lambda r: digest([VERSION, "selection", r["pair_id"]]))[:count])
    selected.sort(key=lambda r: r["pair_id"])
    if len({r["source_group"] for r in selected}) < minimum_acts:
        raise ValueError("legal source-act diversity below the sealed minimum")
    positive, clean = [], []
    for row in selected:
        result = deepcopy(row)
        result["pair_id"] += "-A-" + profile["fit_ids_sha256"][:16]
        result["source_pair_ids"] = sorted(set(result["source_pair_ids"]) | set(fit_ids))
        result["provenance"]["own_A_style_fit_ids_sha256"] = profile["fit_ids_sha256"]
        validate_candidate(result)
        positive.append(result)
        clean.append(clean_mate(result))
    combined = positive + clean
    qc = inspect_strict(combined)
    if not qc["ok"]:
        raise ValueError("strict merged legal/clean QC failed; no silent label or quota repair")
    kept, final_isolation = isolate_fit(admitted_gold + parents + combined,
                                       [r["pair_id"] for r in combined], excluded_ids)
    if len(kept) != len(combined):
        raise ValueError("selected legal/style ancestor touches excluded C/T or inner targets")
    observed = length_statistics([len(re.findall(r"\S+", r["spans"][0]["text"])) for r in positive])
    comparison = compare_statistics(observed, profile["statistics"])
    if ({k: observed["bins"][k] for k in quotas} != quotas
            or comparison["histogram_total_variation"] > max_tv):
        raise ValueError("actual labelled-span histogram TV exceeds the sealed own-A bound")
    # Controls are schedules over UNIQUE data rows, NOT duplicate JSONL rows.
    legal_draws = [pid for a, b in zip(positive, clean) for pid in (a["pair_id"], b["pair_id"])]
    clean_draws = [r["pair_id"] for r in clean for _ in range(2)]
    order = sorted(fit_ids, key=lambda pid: digest([VERSION, "gold-repeat-control", pid]))
    gold_draws = [order[i % len(order)] for i in range(len(legal_draws))]
    report = {"generator": VERSION, "truth_scope": TRUTH_SCOPE,
        "distorted_pairs": len(positive), "paired_clean_pairs": len(clean),
        "positive_type_counts": dict(sorted(Counter(r["provenance"]["distortion_type"] for r in positive).items())),
        "source_act_groups": len({r["source_group"] for r in positive}),
        "own_A_profile": profile, "target_integer_length_quotas": quotas,
        "actual_annotation_lengths": observed, "annotation_vs_own_A": comparison,
        "actual_inserted_edit_lengths": length_statistics([len(re.findall(r"\S+", r["provenance"]["edit"]["replacement"])) for r in positive]),
        "edit_histogram_is_NOT_annotation_histogram": True,
        "maximum_TV": max_tv, "length_QC_pass": True, "strict_QC": qc,
        "candidate_source_isolation": isolation, "selected_and_style_lineage_isolation": final_isolation,
        "positive_packet_sha256": digest(positive), "clean_packet_sha256": digest(clean),
        "controls": {"legal_draws": len(legal_draws), "clean_domain_control_draws": len(clean_draws),
            "gold_repeat_control_draws": len(gold_draws), "row_draw_counts_matched": True,
            "optimizer_LR_and_gold_draw_matching_must_be_sealed_by_common_runner": True,
            "equal_token_or_window_counts_claimed": False},
        "human_semantic_review_completed": False, "dataset_admitted_for_training": False,
        "free_standing_legal_proposition_truth_proven": False,
        "VAL_or_held_opened": False, "model_fitting_performed": False}
    if source_binding is not None:
        if any(r["provenance"].get("source_attribution") != source_binding for r in combined):
            raise ValueError("BOTH source notices must survive into EVERY legal/clean/control row")
        report["source_attribution"] = deepcopy(source_binding)
    return {"positive": positive, "clean": clean,
            "draws": {"legal": legal_draws, "legal_clean_control": clean_draws, "gold_repeat_control": gold_draws},
            "report": report}


def review_packet(packet, *, contrasts_per_type=6):
    """Balanced blind pairs and a separate private key; neither is public evidence."""
    if type(contrasts_per_type) is not int or contrasts_per_type < 1:
        raise ValueError("positive fixed review count required")
    blind, key = [], []
    clean = {r["provenance"]["contrast_id"]: r for r in packet["clean"]}
    for kind in KINDS:
        rows = sorted((r for r in packet["positive"] if r["provenance"]["distortion_type"] == kind),
                      key=lambda r: digest([VERSION, "review", r["pair_id"]]))
        if len(rows) < contrasts_per_type:
            raise ValueError("not enough real contrasts for exact balanced review quota")
        for row in rows[:contrasts_per_type]:
            for variant in (row, clean[row["pair_id"]]):
                rid = "legal-review-" + digest([VERSION, "blind", variant["pair_id"]])
                blind.append({"review_id": rid, "document_text": variant["document_text"], "model_output": variant["model_output"]})
                key.append({"review_id": rid, "pair_id": variant["pair_id"], "clean": variant["clean"],
                            "spans": deepcopy(variant["spans"]), "distortion_type": kind, "truth_scope": TRUTH_SCOPE})
    return sorted(blind, key=lambda r: r["review_id"]), sorted(key, key=lambda r: r["review_id"])


OOF_COMPARATORS = ("no_legal_frozen", "gold_repeat_control", "legal_clean_control")


def compare_primary_oof(arms):
    """Compare authenticated common-run counts AFTER all FULL5 fits/matrices.

    The common collector, not this pure arithmetic helper, must authenticate
    raw fit journals, matrices, A/C/T identities and frozen files. A passing
    delta is NECESSARY, never sufficient for data/configuration admission.
    No sensitivity budget or unrestricted result is a T-selected fallback.
    """
    if set(arms) != {"legal", *OOF_COMPARATORS}:
        raise ValueError("legal arm and all three predeclared controls required")
    totals, denominators, target_sha = {}, {}, None
    for name, arm in arms.items():
        if (arm.get("primary_C_budget") != 0.40 or arm.get("policy_selected_on") != "own-C"
                or arm.get("completed_folds") != list(range(5))
                or not valid_sha(arm.get("outer_targets_sha256"))
                or not valid_sha(arm.get("raw_evidence_manifest_sha256"))
                or arm.get("unrestricted_or_T_selected_fallback") is not False
                or len(arm.get("folds", [])) != 5):
            raise ValueError("complete fixed primary .40 FULL5 raw-evidence identities required")
        if target_sha is None:
            target_sha = arm["outer_targets_sha256"]
        if arm["outer_targets_sha256"] != target_sha:
            raise ValueError("same unchanged original outer targets required for every control")
        counts = Counter()
        per_fold = []
        for i, fold in enumerate(arm["folds"]):
            if fold.get("outer") != i:
                raise ValueError("exactly once outer folds0-4 required")
            values = {k: fold.get(k) for k in ("spanTP", "spanFP", "spanFN", "tokenTP", "tokenFP", "tokenFN", "tokenTN", "pairs")}
            if any(type(v) is not int or v < 0 for v in values.values()) or values["pairs"] < 1:
                raise ValueError("raw nonnegative confusion counts and nonempty targets required")
            counts.update(values)
            per_fold.append((values["pairs"], values["spanTP"] + values["spanFN"],
                             values["tokenFP"] + values["tokenTN"], values["tokenTP"] + values["tokenFN"]))
        if counts["pairs"] != 551 or counts["spanTP"] + counts["spanFN"] != 213 or counts["tokenFP"] + counts["tokenTN"] == 0:
            raise ValueError("all551 unchanged gold targets/213spans and defined actual FPR required")
        denominators[name] = per_fold
        span_denom = 2 * counts["spanTP"] + counts["spanFP"] + counts["spanFN"]
        totals[name] = {"SpanF1": 2 * counts["spanTP"] / span_denom if span_denom else 0.,
            "actual_tokenFPR": counts["tokenFP"] / (counts["tokenFP"] + counts["tokenTN"]),
            "spanTP_FP_FN": [counts[k] for k in ("spanTP", "spanFP", "spanFN")],
            "raw_counts": dict(counts)}
    if any(v != denominators["legal"] for v in denominators.values()):
        raise ValueError("identical per-fold gold/token denominators required across controls")
    result = totals["legal"]
    deltas = {name: result["SpanF1"] - totals[name]["SpanF1"] for name in OOF_COMPARATORS}
    gain = all(point["actual_tokenFPR"] <= .40 for point in totals.values()) and all(d > 0 for d in deltas.values())
    return {"primary": totals, "delta_SpanF1_vs_controls": deltas,
        "OOF_gain_necessary_condition_pass": gain,
        "strictly_above_0_372": gain and result["SpanF1"] > .372,
        "above_0_45": gain and result["SpanF1"] > .45,
        "actual_FPR_gate_not_just_C_budget": True,
        "raw_evidence_authentication_still_required_by_common_collector": True,
        "passing_arithmetic_is_NOT_final_admission": True,
        "configuration_admitted": False, "VAL_authorized": False, "held_authorized": False}
