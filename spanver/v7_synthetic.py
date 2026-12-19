"""Original, deterministic V7 fact-world curriculum; no corpus or model IO.

A source world yields six error arms and six supported counterfactuals. Each
contrast has the SAME answer, a different grounding context and opposite labels.
Inclusive Unicode spans are constructed while appending text, never relocated.

These guarantees concern a restricted typed world and renderer. They are NOT a
claim of human-verified, universally noise-free natural-language annotations.
Bulk generation/admission belongs to the guarded manual-CI preparation tool.
"""
from collections import Counter, defaultdict
import copy
import hashlib
import json
import random

VERSION = "v7-constructed-facts-v1"
SCHEMA = "v7-constructed-pair-v1"
COORDINATES = "unicode_character_end_inclusive"
ARMS = ("number", "entity", "contradiction", "omission", "invention", "multi_error")
FIELDS = ("number", "date", "owner", "status", "permission", "extra")
VARIANTS = ("unsupported", "supported_counterfactual")
DIFFICULTIES = ("minimal", "distractor", "boundary", "mixed")
DOMAINS = (
    {"id": "logistics", "title": "Логистика", "object": "поставка", "metric": "масса партии, кг", "action": "вскрытие упаковки", "states": ["принята", "отклонена"]},
    {"id": "science", "title": "Исследования", "object": "серия опытов", "metric": "число измерений, ед.", "action": "повторный запуск", "states": ["завершена", "приостановлена"]},
    {"id": "finance", "title": "Учёт", "object": "заявка", "metric": "сумма в учёте, руб.", "action": "досрочное исполнение", "states": ["одобрена", "отклонена"]},
    {"id": "education", "title": "Обучение", "object": "группа", "metric": "численность, чел.", "action": "дистанционное участие", "states": ["сформирована", "расформирована"]},
    {"id": "culture", "title": "Культура", "object": "выставка", "metric": "число экспонатов, ед.", "action": "фотографирование", "states": ["открыта", "закрыта"]},
    {"id": "software", "title": "Программные системы", "object": "сборка", "metric": "лимит соединений, ед.", "action": "внешнее подключение", "states": ["опубликована", "отозвана"]},
    {"id": "sport", "title": "Спортивные события", "object": "команда", "metric": "число очков, ед.", "action": "дополнительная заявка", "states": ["допущена", "дисквалифицирована"]},
    {"id": "municipal", "title": "Городские службы", "object": "бригада", "metric": "число участков, ед.", "action": "ночная работа", "states": ["назначена", "отстранена"]},
)
NAMES = ("Ладога", "Янтарь", "Семь мостов", "Ёлка", "Гранит", "Клён", "Север–Юг", "Каскад")
ORGANIZATIONS = ("центр «Вектор»", "бюро «Ритм»", "объединение «Исток»", "служба «Маяк»", "центр «Спектр»", "бюро «Кварц»")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _integer(value, name, maximum=2**63 - 1):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{name}: nonnegative bounded integer required")
    return value


class AppendText:
    """Append-only character cursor. Repeated text/emoji never affect offsets."""

    def __init__(self):
        self.parts = []
        self.length = 0
        self.spans = []

    def add(self, text, *, kind=None, claim_id=None):
        if not isinstance(text, str) or (kind is not None and (not text or not text.strip())):
            raise ValueError("nonempty labelled text required")
        if kind is not None and kind not in {"number", "temporal", "entity", "contradiction", "omission", "unsupported_addition"}:
            raise ValueError("registered span type required")
        start = self.length
        self.parts.append(text)
        self.length += len(text)
        if kind is not None:
            self.spans.append({"start": start, "end": self.length - 1, "text": text, "type": kind, "claim_id": claim_id})
        return start, self.length - 1

    @property
    def text(self):
        return "".join(self.parts)


def make_world(seed, index):
    _integer(seed, "seed")
    _integer(index, "world index", 1000000)
    rng = random.Random(int(digest([VERSION, seed, index]), 16))
    domain = copy.deepcopy(DOMAINS[index % len(DOMAINS)])
    code = digest(["world", seed, index])[:12]
    subject = f'{domain["object"]} «{rng.choice(NAMES)}-{code}»'
    distractor = f'{domain["object"]} «{rng.choice(NAMES)}-{code}-Д»'
    owners = rng.sample(ORGANIZATIONS, 2)
    number = rng.randrange(12, 9000)
    # A one-digit change remains distinct; half of numeric arms instead use the
    # distractor's value already present in the context under ANOTHER subject.
    wrong_number = str(number + (1 if number % 10 != 9 else -1))
    day, month, year = rng.randrange(1, 27), rng.randrange(1, 13), rng.randrange(2017, 2026)
    first = {"number": str(number), "date": f"{day:02d}.{month:02d}.{year}", "owner": owners[0],
             "status": rng.choice(domain["states"]), "permission": False, "extra": None}
    other = {"number": wrong_number, "date": f"{day + 1:02d}.{month:02d}.{year}", "owner": owners[1],
             "status": next(s for s in domain["states"] if s != first["status"]),
             "permission": True, "extra": f"сертификат «Эталон-{code}-Д»"}
    return {"version": VERSION, "seed": seed, "index": index, "group_id": f"v7s-{seed}-{index:06d}",
            "domain": domain, "focus": subject, "distractor": distractor,
            "records": {subject: first, distractor: other}, "doc_style": (index // 8) % 6,
            "answer_style": int(digest(["answer-style", seed, index])[:8], 16) % 6,
            "difficulty": DIFFICULTIES[int(digest(["difficulty", seed, index])[:8], 16) % 4]}


def field_label(domain, field):
    return {"number": domain["metric"], "date": "дата записи", "owner": "ответственная организация",
            "status": "состояние", "permission": f'действие «{domain["action"]}»',
            "extra": "дополнительный документ"}[field]


def surface(field, value):
    if field == "permission":
        if type(value) is not bool:
            raise ValueError("permission is true/false, never a null-to-false conversion")
        return "разрешено" if value else "не разрешено"
    if value is None:
        if field != "extra":
            raise ValueError("only the unmentioned extra field may be unknown")
        return "не указано"
    if not isinstance(value, str) or not value:
        raise ValueError("typed nonempty literal value required")
    return value


def render_document(world, records):
    """Every subject/field is explicit; None is visibly 'not specified'."""
    out = AppendText()
    out.add(f'Реестр «{world["domain"]["title"]}».\n')
    style = world["doc_style"]
    if type(style) is not int or style not in range(6):
        raise ValueError("registered document style required")
    if style == 2:
        out.add("| Объект | Поле | Значение |\n| --- | --- | --- |\n")
    order = [(subject, field) for subject in (world["focus"], world["distractor"]) for field in FIELDS]
    # Distractor-first and interleaved formats are determined before labels.
    rng = random.Random(int(digest(["document-order", world["seed"], world["index"]]), 16))
    if world["difficulty"] in {"distractor", "mixed"}:
        rng.shuffle(order)
    anchors = []
    for number, (subject, field) in enumerate(order, 1):
        label, value = field_label(world["domain"], field), surface(field, records[subject][field])
        prefix, suffix = (
            (f"В записи {subject} поле «{label}»: ", ".\n"),
            (f"- {subject}; {label}: ", ".\n"),
            (f"| {subject} | {label} | ", " |\n"),
            (f"{number}) {subject}; {label} = ", ".\n"),
            (f"Справка ({subject}). {label}?\nУказано: ", ".\n"),
            (f"{label} ({subject}) — ", ".\n"),
        )[style]
        out.add(prefix)
        start, end = out.add(value)
        out.add(suffix)
        anchors.append({"subject": subject, "field": field, "start": start, "end": end, "text": value})
    return out.text, anchors


def mutation(world, arm):
    if arm not in ARMS:
        raise ValueError("registered error arm required")
    base = world["records"][world["focus"]]
    other = world["records"][world["distractor"]]
    numeric = "number" if (world["index"] // 8) % 2 == 0 else "date"
    choices = {"number": other["number"], "date": other["date"], "owner": other["owner"],
               "status": next(s for s in world["domain"]["states"] if s != base["status"]),
               "permission": True, "extra": f'сертификат «Сигнал-{digest([world["group_id"], arm])[:10]}»'}
    selected = {"number": [numeric], "entity": ["owner"], "contradiction": ["status"],
                "omission": ["permission"], "invention": ["extra"]}
    if arm == "multi_error":
        rng = random.Random(int(digest(["multi", world["seed"], world["index"]]), 16))
        fields = rng.sample(list(FIELDS), 2 + world["index"] % 2)
    else:
        fields = selected[arm]
    return {field: choices[field] for field in fields}


def claim_kind(field, arm):
    if field == "permission" and arm == "omission":
        return "omission"
    return {"number": "number", "date": "temporal", "owner": "entity", "status": "contradiction",
            "permission": "contradiction", "extra": "unsupported_addition"}[field]


def support_status(records, subject, field, value):
    """Relational truth: a value on some OTHER record does not support a claim."""
    if subject not in records or field not in records[subject]:
        raise ValueError("unknown subject/field in constructed world")
    reference = records[subject][field]
    if reference is None:
        return "unmentioned"
    return "supported" if type(reference) is type(value) and reference == value else "contradicted"


def _assertion_parts(world, field, value, form):
    subject = world["focus"]
    label = field_label(world["domain"], field)
    forms = (
        (f"В записи {subject} {label}: ", "."),
        ("", f" — {label} в записи {subject}."),
        (f"{subject}: {label} — ", "."),
        (f"Для объекта {subject} значение поля «{label}» равно «", "»."),
        (f"В справке ({subject}) указано: {label} = ", "."),
        (f"По реестру, {label} ({subject}): ", "."),
    )
    if type(form) is not int or form not in range(len(forms)):
        raise ValueError("registered answer form required")
    return forms[form][0], surface(field, value), forms[form][1]


def render_answer(world, arm, changes):
    values = copy.deepcopy(world["records"][world["focus"]])
    values.update(changes)
    fields = [f for f in FIELDS if values[f] is not None]
    rng = random.Random(int(digest(["answer-order", world["seed"], world["index"], arm]), 16))
    rng.shuffle(fields)
    if world["difficulty"] == "minimal":
        fields = [field for field in fields if field in changes]
    # Boundary samples put an edited VALUE at position zero, not merely close
    # to the beginning of a sentence. Other samples have variable error order.
    form = world["answer_style"]
    if world["difficulty"] == "boundary":
        first = next(field for field in fields if field in changes)
        fields.remove(first)
        fields.insert(0, first)
        form = 1
    out = AppendText()
    claims = []
    for index, field in enumerate(fields):
        if index:
            out.add("\n" if world["answer_style"] % 2 else " ")
        statement_start = out.length
        prefix, value, suffix = _assertion_parts(world, field, values[field], form)
        out.add(prefix)
        ident = f"claim-{index}"
        start, end = out.add(value, kind=claim_kind(field, arm) if field in changes else None, claim_id=ident)
        out.add(suffix)
        claims.append({"claim_id": ident, "subject": world["focus"], "field": field, "value": values[field],
                       "start": start, "end": end, "statement_start": statement_start,
                       "statement_end": out.length - 1, "form": form})
    omitted = [field for field in FIELDS if world["records"][world["focus"]][field] is not None and field not in fields]
    return out.text, out.spans, claims, omitted


def world_pairs(seed, index, *, split="train"):
    if split not in {"train", "synthetic_dev"}:
        raise ValueError("only new synthetic TRAIN/development roles; never VAL/held")
    world = make_world(seed, index)
    original, _ = render_document(world, world["records"])
    rows = []
    for arm in ARMS:
        changes = mutation(world, arm)
        answer, spans, claims, omissions = render_answer(world, arm, changes)
        for variant in VARIANTS:
            context = copy.deepcopy(world["records"])
            if variant == "supported_counterfactual":
                context[world["focus"]].update(changes)
            document, anchors = render_document(world, context)
            own_spans = copy.deepcopy(spans) if variant == "unsupported" else []
            doc_id = f'{world["group_id"]}-{digest(document)[:16]}'
            rows.append({"schema": SCHEMA, "pair_id": f'{world["group_id"]}-{arm}-{variant}',
                         "doc_id": doc_id, "doc_ids": [doc_id], "source_group": world["group_id"],
                         "split": split, "language": "ru", "document_text": document, "model_output": answer,
                         "coordinate_convention": COORDINATES, "spans": own_spans, "clean": not own_spans,
                         "boundary_gold_available": True,
                         "provenance": {"generator": VERSION, "seed": seed, "world_index": index,
                             "domain": world["domain"]["id"], "arm": arm, "variant": variant,
                             "doc_style": world["doc_style"], "answer_style": world["answer_style"],
                             "difficulty": world["difficulty"], "context_facts": context,
                             "document_value_anchors": anchors, "answer_claims": copy.deepcopy(claims),
                             "mutations": changes, "original_context_sha256": digest(original),
                             "coverage_omissions_not_hallucination_spans": omissions,
                             "omission_operation": "delete_negation_and_label_surviving_false_value" if arm == "omission" else None,
                             "semantic_labels_manually_verified": False,
                             "semantic_guarantee_scope": "restricted_typed_fact_world_not_universal_language_truth"}})
    return rows


def validate_pair(row):
    """Fail closed on ALL claims, coordinates and visible context; never repair.

    Truth is recomputed from subject/field/value, independently of the mutation
    list's choice of positive fields. Renderer checks are not independent human
    semantic annotation; that additional before-training barrier stays explicit.
    """
    if not isinstance(row, dict) or row.get("schema") != SCHEMA:
        raise ValueError("constructed schema required")
    p = row["provenance"]
    world = make_world(p["seed"], p["world_index"])
    arm, variant = p["arm"], p["variant"]
    if arm not in ARMS or variant not in VARIANTS or row.get("split") not in {"train", "synthetic_dev"}:
        raise ValueError("registered source role/arm/variant required")
    if (p.get("generator") != VERSION or p.get("semantic_labels_manually_verified") is not False
            or row.get("source_group") != world["group_id"] or row.get("language") != "ru"
            or row.get("boundary_gold_available") is not True or row.get("coordinate_convention") != COORDINATES
            or row.get("pair_id") != f'{world["group_id"]}-{arm}-{variant}'):
        raise ValueError("generator/lineage/annotation identity differs")
    for key in ("doc_style", "answer_style", "difficulty"):
        if p.get(key) != world[key]:
            raise ValueError("label-independent rendering identity differs")
    if p.get("domain") != world["domain"]["id"] or p.get("mutations") != mutation(world, arm):
        raise ValueError("registered fact mutation differs")
    original, _ = render_document(world, world["records"])
    context = copy.deepcopy(world["records"])
    if variant == "supported_counterfactual":
        context[world["focus"]].update(mutation(world, arm))
    document, anchors = render_document(world, context)
    if (p.get("context_facts") != context or row.get("document_text") != document
            or p.get("document_value_anchors") != anchors or p.get("original_context_sha256") != digest(original)
            or row.get("doc_id") != f'{world["group_id"]}-{digest(document)[:16]}'
            or row.get("doc_ids") != [row.get("doc_id")]):
        raise ValueError("visible grounding and typed context differ")
    answer, _, claims, omissions = render_answer(world, arm, mutation(world, arm))
    if row.get("model_output") != answer or p.get("answer_claims") != claims or p.get("coverage_omissions_not_hallucination_spans") != omissions:
        raise ValueError("visible answer and complete claim trace differ")
    expected, statuses = [], Counter()
    for claim in claims:
        field, value = claim["field"], claim["value"]
        status = support_status(context, claim["subject"], field, value)
        statuses[status] += 1
        start, end = claim["start"], claim["end"]
        if type(start) is not int or type(end) is not int or not 0 <= start <= end < len(answer) or answer[start:end + 1] != surface(field, value):
            raise ValueError("claim is not the exact visible Unicode slice")
        if status != "supported":
            expected.append({"start": start, "end": end, "text": answer[start:end + 1],
                             "type": claim_kind(field, arm), "claim_id": claim["claim_id"]})
    spans = row.get("spans")
    if spans != expected or row.get("clean") is not (not expected):
        raise ValueError("labels disagree with relational support of one or more claims")
    if any(type(s.get("start")) is not int or type(s.get("end")) is not int for s in spans):
        raise ValueError("boolean/noninteger coordinates are forbidden")
    if any(a["end"] >= b["start"] for a, b in zip(spans, spans[1:])):
        raise ValueError("overlapping constructed spans are forbidden")
    if (variant == "unsupported" and not expected) or (variant == "supported_counterfactual" and expected):
        raise ValueError("counterfactual support did not change as registered")
    if arm == "omission" and (p.get("omission_operation") != "delete_negation_and_label_surviving_false_value"
                               or any(s["text"] != "разрешено" for s in spans)):
        raise ValueError("omission must label surviving false text, never an absent string")
    return dict(statuses)


def validate_collection(rows, *, expected_worlds=None):
    if not isinstance(rows, list) or not rows:
        raise ValueError("nonempty constructed collection required")
    ids, inputs, worlds, contrasts = set(), set(), defaultdict(list), defaultdict(list)
    dimensions = {key: Counter() for key in ("split", "domain", "arm", "variant", "difficulty", "doc_style", "answer_style")}
    semantic_counts, span_types = Counter(), Counter()
    for row in rows:
        semantic_counts.update(validate_pair(row))
        signature = digest([row["document_text"], row["model_output"]])
        if row["pair_id"] in ids or signature in inputs:
            raise ValueError("duplicate ID or exact document/answer input; no silent drop")
        ids.add(row["pair_id"])
        inputs.add(signature)
        worlds[row["source_group"]].append(row)
        p = row["provenance"]
        contrasts[(row["source_group"], p["arm"])].append(row)
        dimensions["split"][row["split"]] += 1
        for key in dimensions.keys() - {"split"}:
            dimensions[key][p[key]] += 1
        span_types.update(s["type"] for s in row["spans"])
    if expected_worlds is not None and len(worlds) != expected_worlds:
        raise ValueError("exact registered source-world count required")
    for group in worlds.values():
        if len(group) != len(ARMS) * 2 or len({r["split"] for r in group}) != 1:
            raise ValueError("all twelve source variants must stay in one role")
        if {(r["provenance"]["arm"], r["provenance"]["variant"]) for r in group} != {(a, v) for a in ARMS for v in VARIANTS}:
            raise ValueError("balanced six-arm two-state curriculum required")
    for pair in contrasts.values():
        if (len(pair) != 2 or pair[0]["model_output"] != pair[1]["model_output"]
                or pair[0]["document_text"] == pair[1]["document_text"] or {r["clean"] for r in pair} != {False, True}):
            raise ValueError("same-answer different-context opposite-label contrast required")
    return {"pairs": len(rows), "source_worlds": len(worlds), "contrasts": len(contrasts),
            "spans": sum(span_types.values()), "span_types": dict(sorted(span_types.items())),
            "dimensions": {k: dict(sorted(v.items(), key=lambda item: str(item[0]))) for k, v in dimensions.items()},
            "claim_support_counts": dict(sorted(semantic_counts.items())), "duplicate_inputs": 0,
            "coordinate_errors": 0, "relational_truth_table_errors": 0, "contrast_errors": 0,
            "semantic_labels_manually_verified": False, "independent_semantic_review_completed": False,
            "universal_semantic_zero_noise_proven": False, "structural_and_constructed_truth_QC_pass": True}


def sample_packet(rows):
    """One source-bound example per domain x arm x support state, without labels.

    Packets contain no arm, variant, claim trace, mutation, spans or clean flag.
    The separate key is NOT an independent annotation and cannot approve itself.
    """
    buckets = defaultdict(list)
    for row in rows:
        validate_pair(row)
        p = row["provenance"]
        buckets[(p["domain"], p["arm"], p["variant"])].append(row)
    expected = {(d["id"], a, v) for d in DOMAINS for a in ARMS for v in VARIANTS}
    if set(buckets) != expected:
        raise ValueError("all 96 prespecified sample strata required")
    selected = [min(buckets[k], key=lambda r: digest(["blind-review", r["pair_id"]])) for k in sorted(buckets)]
    selected.sort(key=lambda r: digest(["blind-order", r["pair_id"]]))
    packet, key = [], []
    for row in selected:
        ident = digest(["blind-id", row["pair_id"]])[:24]
        packet.append({"review_id": ident, "document_text": row["document_text"], "model_output": row["model_output"]})
        key.append({"review_id": ident, "pair_id": row["pair_id"], "domain": row["provenance"]["domain"],
                    "arm": row["provenance"]["arm"], "variant": row["provenance"]["variant"],
                    "spans": copy.deepcopy(row["spans"]), "clean": row["clean"]})
    return packet, key


def model_input(row):
    """Explicit allowlist: no source IDs, latent labels or generator metadata."""
    if not all(isinstance(row.get(name), str) and row[name] for name in ("document_text", "model_output")):
        raise ValueError("nonempty document and answer required")
    return {"document_text": row["document_text"], "model_output": row["model_output"]}
