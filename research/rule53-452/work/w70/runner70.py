"""Волна 70: измерение вариантов W1–W3 на открытой train-части (документно-изолированные фолды).

Все варианты — постобработка замороженного выхода поставки (спаны 0.2.3 + rule53).
Готовый выход кэшируется в out/raw_cache.json (создаётся work/w69/baseline69.py).
Параметры и критерий приёмки зафиксированы в work/w70/plan.md ДО запуска.
Закрытая часть не читается; val 150 считается только как контроль после выбора.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c

OUT = c.ROOT / "research/rule53-452/outputs/wave70"
OUT.mkdir(parents=True, exist_ok=True)

import re

TOKEN = re.compile(r"\S+")
SENTENCE_END = ".!?;:"
SUPPORT_THRESHOLD = 0.60   # зафиксировано в plan.md


# ---------------------------------------------------------------- леммы/стемы
def stems_of(text, stem):
    return [stem(tok) for tok in TOKEN.findall(text)]


def doc_stem_set(document, stem):
    return set(stems_of(document, stem))


def clause_bounds(text, base):
    """Границы клауз: по концам предложений [.!?;:] и по базовому интервалу."""
    cuts = [i for i, ch in enumerate(text) if ch in SENTENCE_END]
    bounds, start = [], 0
    for i in cuts:
        bounds.append((start, i))
        start = i + 1
    if start <= len(text) - 1:
        bounds.append((start, len(text) - 1))
    return bounds


def trim(text, start, end):
    while start <= end and text[start].isspace():
        start += 1
    while end >= start and text[end].isspace():
        end -= 1
    return start, end


def merge(spans):
    if not spans:
        return []
    spans = sorted(spans)
    out = [list(spans[0])]
    for s, e in spans[1:]:
        if s <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


def widen_to_clause(spans, answer, gate=None, stem=None, document=None):
    bounds = clause_bounds(answer, None)
    widened = []
    for span in spans:
        s, e = span["start"], span["end"]
        target = None
        best = -1
        for cs, ce in bounds:
            overlap = min(e, ce) - max(s, cs) + 1
            if overlap > best:
                best, target = overlap, (cs, ce)
        if target is None or best <= 0:
            widened.append((s, e))
            continue
        cs, ce = target
        if gate in ("support", "support_x1") and document is not None:
            limit = SUPPORT_THRESHOLD if gate == "support" else 0.40
            clause = answer[cs:ce + 1]
            st = stems_of(clause, stem)
            if not st:
                widened.append((s, e))
                continue
            present = len(set(st) & doc_stem_set(document, stem))
            if present / len(set(st)) >= limit:
                widened.append((s, e))
                continue
        ts, te = trim(answer, cs, ce)
        widened.append((ts, te))
    return merge(widened)


def core_of_span(span, answer, document, stem):
    """W3: максимальный непрерывный участок токенов, чьих стемов нет в документе."""
    doc = doc_stem_set(document, stem)
    tokens = [(m.start(), m.end() - 1, stem(m.group())) for m in TOKEN.finditer(answer)
              if m.start() <= span["end"] and m.end() - 1 >= span["start"]]
    tokens = [t for t in tokens if t[0] >= span["start"] - 0 and t[1] <= span["end"] + 0]
    if not tokens:
        return (span["start"], span["end"])
    runs, run = [], []
    for tok in tokens:
        if tok[2] not in doc:
            run.append(tok)
        else:
            if run:
                runs.append(run)
            run = []
    if run:
        runs.append(run)
    if not runs:
        return None
    best = max(runs, key=len)
    return (best[0][0], best[-1][1])


def make_variant(name, stem, kind):
    if kind == "span":
        return lambda spans, answer, document: spans
    if kind == "clause":
        return lambda spans, answer, document: widen_to_clause(spans, answer)
    if kind == "clause_support":
        return lambda spans, answer, document: widen_to_clause(
            spans, answer, gate="support", stem=stem, document=document)
    if kind == "core":
        def transform(spans, answer, document):
            out = []
            for span in spans:
                piece = core_of_span(span, answer, document, stem)
                if piece:
                    out.append(piece)
            return merge(out)
        return transform
    raise ValueError(kind)


def to_spans(pieces, base_spans):
    """Кортежи (start,end) -> спаны формата продукта (границы, тип, риск, уверенность)."""
    out = []
    defaults = dict(risk=0.6, type="unsupported_addition", confidence=0.6)
    for piece in pieces:
        if isinstance(piece, dict):
            out.append(dict(piece))
            continue
        s, e = piece
        ref, best = None, -1
        for span in base_spans:
            overlap = min(e, span["end"]) - max(s, span["start"]) + 1
            if overlap > best:
                best, ref = overlap, span
        src = dict(defaults)
        if ref:
            src.update(risk=ref.get("risk", defaults["risk"]),
                       type=ref.get("type", defaults["type"]),
                       confidence=ref.get("confidence", defaults["confidence"]))
        out.append(dict(start=s, end=e, **src))
    return out


def run(rows, base_spans, transform):
    """Один проход: predictor отдаёт подготовленные спаны для любой строки."""
    prepared = [to_spans(transform(base_spans[i], rows[i]["model_output"], rows[i]["document_text"]),
                         base_spans[i]) for i in range(len(rows))]
    index = {r["pair_id"]: i for i, r in enumerate(rows)}
    return prepared, lambda pair: prepared[index[pair["pair_id"]]]


def measure(rows, prepared_call, schemes):
    out = {}
    for scheme, folds in schemes.items():
        folds_out, acc = [], {}
        for k in range(5):
            sub = [rows[i] for i in range(len(rows)) if folds[i] == k]
            m = c.r39.metrics(sub, prepared_call)
            counter = c.collections.Counter()
            c.add_counts(counter, m)
            folds_out.append(c.finish(counter))
            for key, part in counter.items():
                slot = acc.setdefault(key, c.collections.Counter())
                for field, value in part.items():
                    slot[field] += value
        out[scheme] = dict(sum=c.finish(acc), folds=folds_out)
    return out


def counters(block):
    return {k: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
            for k, v in block.items()}


def main():
    core = c.load_core()
    raw_cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert raw_cache["train_sha"] == c.TRAIN_SHA and raw_cache["package_sha"] == c.PACKAGE_SHA
    raws = raw_cache["raws"]
    assert len(raws) == len(core) == 551
    schemes = c.schemes(core)
    from spanver.russian_stem import russian_stem as stem
    base = [c.r53.transform(raws[i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]

    variants = {"E0": "span", "W1": "clause", "W2": "clause_support", "W3": "core"}
    result = dict(
        utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        wave="70",
        provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                        verifier="spanver/product.py:verify(backend='compact')",
                        rule="tools/rule53.py:transform"),
        frozen=dict(variants={k: v for k, v in variants.items()},
                    support_threshold=SUPPORT_THRESHOLD,
                    sentence_end=SENTENCE_END,
                    selection="plan.md §4 (до измерения)"),
        core=dict(n_pairs=len(core), n_gold=sum(len(r["spans"]) for r in core), variants={}),
        val150=dict(variants={}),
    )

    for name, kind in variants.items():
        transform = make_variant(name, stem, kind)
        prepared, call = run(core, base, transform)
        result["core"]["variants"][name] = dict(
            kind=kind,
            schemes={sch: dict(sum=counters(v["sum"]),
                               folds=[counters(f) for f in v["folds"]])
                     for sch, v in measure(core, call, schemes).items()},
            predicted_spans=sum(len(p) for p in prepared),
        )
        print(f"core {name} ({kind}) готов", flush=True)

    # val 150 — только контроль после выбора (см. plan.md §1)
    val = [json.loads(line) for line in (c.ROOT / "out/data/val.jsonl").open(encoding="utf-8")
           if line.strip()]
    raw, tmp = c.raw_predictor()
    val_raw = [raw(p) for p in val]
    base_val = [c.r53.transform(val_raw[i], val[i]["model_output"], val[i]["document_text"])
                for i in range(len(val))]
    for name, kind in variants.items():
        transform = make_variant(name, stem, kind)
        prepared, call = run(val, base_val, transform)
        m = c.r39.metrics(val, call)
        counter = c.collections.Counter()
        c.add_counts(counter, m)
        result["val150"]["variants"][name] = dict(
            kind=kind, sum=counters(c.finish(counter)), n_pairs=len(val),
            predicted_spans=sum(len(p) for p in prepared))
        print(f"val150 {name} готов", flush=True)
    tmp.cleanup()

    (OUT / "result70.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("записано", OUT / "result70.json")


if __name__ == "__main__":
    main()
