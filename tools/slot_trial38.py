"""Independent feature ablation. Run python -m tools.slot_trial38 from repo root."""
from collections import Counter
from hashlib import sha256
from math import floor, log1p, sqrt
from pathlib import Path

from spanver.evaluate import FORMULAS, iou
from spanver.fact38 import Bag, segments, trim
from spanver.protocol_candidates import candidate_spans
from spanver.slots38 import signals
from tools.replay34 import development
from tools.corpus38 import get
from tools.scoreboard38 import REPORT, concise, export, report


LEXICAL = ("intercept", "whole", "sentence", "share", "terms", "word_gap", "short_gap",
           "bigram_gap", "name_gap", "number_gap", "new_number", "new_name", "verbatim")
PRESENCE = ("slot_count", "slot_missing", "slot_num_count", "slot_date_count", "slot_name_count",
            "slot_num_missing", "slot_date_missing", "slot_name_missing")
LOCAL = ("slot_risk", "slot_conflict", "slot_mass", "slot_support", "slot_swap",
         "slot_num_risk", "slot_date_risk", "slot_name_risk",
         "slot_num_swap", "slot_date_swap", "slot_name_swap")
ARMS = {
    "lexical": LEXICAL,
    "normalized": LEXICAL + PRESENCE,
    "contextual": LEXICAL + PRESENCE + LOCAL,
}
PENALTY = 4.
MAX_FPR = .30


def probe():
    """Executable invariants on invented pairs, separate from evaluation."""
    checks = Counter()
    for doc, ans in (
        ("Курс начинается 5 мая 2022 года.", "Курс начинается 05.05.2022."),
        ("Курс начинается 5 мая 2022 года.", "Курс начинается 2022-05-05."),
        ("Для ремонта выделено 1,5 млн руб.", "Для ремонта выделено 1 500 000 рублей."),
        ("Протяжённость дороги 1,5 км.", "Протяжённость дороги 1500 метров."),
        ("Рост на 3 процента.", "Рост на 3%."),
        ("Курс начинается 05.05.2022.", "Курс начинается в мае 2022 года."),
    ):
        assert signals(ans, doc, [(0, len(ans)-1)])[0]["slot_risk"] == 0
        checks["equivalence"] += 1
    for doc, ans, kind in (
        ("План утвердил Иванов. Ответ подписал Петров.", "План утвердил Петров.", "name"),
        ("Занятия начались в 2019 году. Каникулы начались в 2022 году.", "Занятия начались в 2022 году.", "date"),
        ("В 2020 году продано 85 станков. В 2021 году продано 100 станков.", "В 2020 году продано 100 станков.", "num"),
    ):
        f = signals(ans, doc, [(0, len(ans)-1)])[0]
        assert f["slot_" + kind + "_swap"] > 0 and f["slot_" + kind + "_missing"] == 0
        checks["context_swap"] += 1
    ans = "Курс длится 12 дней. Срок оплаты 3 дня."
    p = ans.index("12")
    f = signals(ans, ans.replace("12", "16"), [(p+1, p+1), (0, p-1), (p, p)])
    assert f[0] == f[2] and f[0]["slot_num_missing"] == 1 and f[1]["slot_num_missing"] == 0
    checks["inclusive_offset"] += 1
    assert set(PRESENCE + LOCAL) == set(f[0])
    assert signals("", "", []) == []
    assert all(isinstance(x, float) for row in f for x in row.values())
    checks["schema"] += 1
    return checks


def gap(items, known):
    return sum(t not in known for t in items) / max(1, len(items))


def proposals(row):
    a, d = row["model_output"], row["document_text"]
    entire = trim(a, 0, len(a))
    whole = entire[0], entire[1]-1
    units = {(i, j-1) for i, j in segments(a) if j-i >= 6}
    boxes = sorted({(i, j) for i, j, _ in candidate_spans(a)} | units | {whole})
    boxes = [(i, j) for i, j in boxes if i <= j]
    cache = {}
    doc = Bag(d, cache)
    normalized = d.casefold()
    result = []
    for box, flags in zip(boxes, signals(a, d, boxes), strict=True):
        l, r = box
        text = a[l:r+1]
        q = Bag(text, cache)
        features = dict(
            intercept=1., whole=float(box == whole), sentence=float(box in units),
            share=len(text)/len(a), terms=log1p(len(q.terms))/4,
            word_gap=gap(q.terms, doc.bag), short_gap=gap(q.keys, doc.short),
            bigram_gap=gap(q.pairs, doc.pairs), name_gap=gap(q.names, doc.bag),
            number_gap=gap(q.nums, doc.nums), new_number=float(bool(q.nums-doc.nums)),
            new_name=float(bool(q.names-doc.bag)), verbatim=float(text.casefold() in normalized))
        for key, value in flags.items():
            features[key] = log1p(value)/2 if key.endswith("_count") else value
        label = float(any(iou(l, r, s["start"], s["end"]) >= .5 for s in row["spans"]))
        result.append((box, tuple(features[k] for k in ARMS["contextual"]), label))
    return result


def statistics(rows, folds):
    """Once per document fold, the unregularized normal equations X'WX | X'Wy."""
    p = len(ARMS["contextual"])
    result = {k: [[0.] * (p+1) for _ in range(p)] for k in sorted(set(folds))}
    for items, fold in zip(rows, folds, strict=True):
        matrix = result[fold]
        weight = 1 / sqrt(max(1, len(items)))
        for _, x, y in items:
            for j, value in enumerate(x):
                if not value:
                    continue
                mul = value * weight
                for h, term in enumerate(x):
                    matrix[j][h] += mul * term
                matrix[j][-1] += mul * y
    return result


def fit(stats, selected, features):
    """Ridge with a free intercept, fitted on the indicated folds only."""
    p = len(features)
    m = [[sum(stats[k][j][h] for k in selected) + PENALTY * int(j == h and j > 0)
          for h in (*range(p), -1)] for j in range(p)]
    for k in range(p):
        divisor = m[k][k]
        assert divisor > 0
        m[k] = [v / divisor for v in m[k]]
        for j in range(p):
            if j != k:
                m[j] = [v - m[j][k] * u for v, u in zip(m[j], m[k])]
    return [row[-1] for row in m]


def predict(items, weights):
    # Single non-overlapping top prediction. The decoder cannot recover two
    # disjoint errors in one answer. This constraint is identical in all arms.
    if not items:
        return -1e6, None
    score = lambda x: sum(w * v for w, v in zip(weights, x))
    return max((score(x), box) for box, x, _ in items)


def study(rows, folds, data, stats, features):
    order = tuple(sorted(set(folds)))
    train, val, authored = data
    preds = [None] * len(rows)
    calibration = []
    for held in (*order, None):
        available = tuple(k for k in order if k != held)
        # Inner out-of-fold negative scores determine the cutoff. No labels of
        # the outer fold, validation set, or authored set enter this operation.
        negatives = []
        for inner in available:
            w = fit(stats, tuple(k for k in available if k != inner), features)
            negatives.extend(predict(train[i], w)[0] for i, k in enumerate(folds)
                             if k == inner and not rows[i]["spans"])
        cutoff = sorted(negatives, reverse=True)[floor(MAX_FPR * len(negatives))]
        weights = fit(stats, available, features)
        calibration.append(dict(outer=held, fit_folds=available, threshold=cutoff,
                                clean=len(negatives), above=sum(v > cutoff for v in negatives),
                                weights=dict(zip(features, weights))))

        def choose(items):
            score, box = predict(items, weights)
            return [box] if box is not None and score > cutoff else []

        if held is None:
            validation = [choose(t) for t in val]
            challenge = [choose(t) for t in authored]
        else:
            for i, fold in enumerate(folds):
                if fold == held:
                    preds[i] = choose(train[i])
    assert all(y is not None for y in preds)
    return calibration, (preds, validation, challenge)


def main():
    checks = probe()
    rows, val, folds = development()
    authored = get("authored")
    samples = (rows, val, authored)
    names = ("train_document_oof", "validation", "authored")
    data = [[proposals(row) for row in sample] for sample in samples]
    stats = statistics(data[0], folds)
    result = dict(
        scope="Development only. Validation and authored rows never enter fitting or calibration.",
        reproduce="python -m tools.slot_trial38",
        hashes={p: sha256(Path(p).read_bytes()).hexdigest() for p in
                ("spanver/slots38.py", "tools/slot_trial38.py")},
        probes=checks, protocol="1.0.0 via tools.scoreboard38.report and spanver.evaluate.metrics",
        formulas={**FORMULAS, "iou": "inclusive intersection / inclusive union",
                  "span": "greedy one-to-one IoU >= 0.5, TN and FPR undefined",
                  "token": "non-whitespace token covered when either endpoint is inside an interval",
                  "answer": "positive iff any interval", "candidate": "audit-candidates-v1, exact selection, gold IoU >= 0.5"},
        model=dict(
            detector="One highest ridge-scoring interval from audit candidates, sentences and whole answer",
            target="binary IoU >= 0.5 with any reference interval",
            loss="sum squared errors weighted by 1/sqrt(proposals per answer) + 4*sum(nonintercept weights squared)",
            threshold="strictly above descending OOF negative answer score at zero-based floor(0.30*n)",
            folds="Each outer training set uses its own inner document folds to calibrate. Full training OOF for other splits.",
            arms=ARMS),
        results={}, deltas={},
        limitations=[
            "Standalone feature study. Not a full verifier or acceptance evaluation.",
            "At most one prediction per answer. Whole-sentence and clause errors compete.",
            "Title case at a sentence boundary is weak evidence. No full name resolution or coreference.",
            "Unit conversion and month forms are finite. A matching context is evidence, not proof.",
            "Authored variants share a small number of source documents. No independent sample claim.",
        ])
    for arm, features in ARMS.items():
        calibration, predictions = study(rows, folds, data, stats, features)
        entries = dict(calibration=calibration)
        for name, sample, boxes in zip(names, samples, predictions, strict=True):
            entries[name] = report(sample, boxes, folds if name == names[0] else None,
                                   domains=(name == "authored"))
            print(arm, name, concise(entries[name]["total"]))
        result["results"][arm] = entries
    for before, after in (("lexical", "normalized"), ("normalized", "contextual"), ("lexical", "contextual")):
        delta = {}
        for name in names:
            x, y = [result["results"][arm][name]["total"] for arm in (before, after)]
            delta[name] = dict(
                span_net_tp=y["span"]["tp"] - x["span"]["tp"],
                span_net_fp_removed=x["span"]["fp"] - y["span"]["fp"],
                f1_change={k: y[k]["f1"]-x[k]["f1"] for k in ("span", "token", "answer")},
                fpr_change={k: y[k]["fpr"]-x[k]["fpr"] for k in ("candidate", "token", "answer")},
                no_span_gain=y["span"]["f1"] <= x["span"]["f1"])
        result["deltas"][before + "_to_" + after] = delta
    export(REPORT / "slot-study.json", result)


if __name__ == "__main__":
    main()
