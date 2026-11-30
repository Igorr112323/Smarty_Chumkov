"""V26 шаг 3: claim-level постановка — сначала «подтверждено/не подтверждено» на уровне claim,
потом локализация внутри неподтверждённых claim.

Схема (отличается от выбора из пула кандидатов):

  1. ответ режется на claim-единицы (предложения, а длинные — на клаузы по пунктуации);
  2. для каждого claim считаются признаки «подтверждённости» документом и вопросом: BM25 в обе
     стороны, доля слов claim, найденных в документе, длина самого длинного дословного совпадения,
     расхождение чисел, длина, позиция, тип вопроса;
  3. GBDT на train-парах предсказывает P(claim не подтверждён); gold-метка claim — есть ли в нём
     gold-спан (пересечение ≥ 30 % длины claim или ≥ 50 % длины спана);
  4. локализация: кандидаты пула, попадающие в claim, получают риск
     `(1 - w) * risk_cand + w * P_claim`; пороги декадера и вес w выбираются на val;
  5. честный OOF: модель claim переучивается без документов фолда.

Выход: `artifacts/claim_level_v26.json`.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

import cand_train_v25 as T
import sweep_v16 as S
import v11_lab as L
from spanver.evaluate import iou

CACHE = ROOT / "artifacts/cache_v25"
SENTENCE_RE = re.compile(r"[^.!?…]+[.!?…]*")
CLAUSE_CUT = re.compile(r"[,;:]\s+|,\s+а\s+|,\s+но\s+")
WORD_RE = re.compile(r"[0-9a-zA-Zа-яё]+", re.IGNORECASE)
STOP = {"и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то", "все", "она",
        "так", "его", "но", "да", "к", "у", "же", "вы", "за", "бы", "по", "от", "из", "о", "для"}


def words(text):
    return [word.lower() for word in WORD_RE.findall(text or "")]


def content(text):
    return [word for word in words(text) if word not in STOP and len(word) > 2]


def claims(text):
    """Claim-единицы с точными offsets: предложения, длинные — на клаузы."""
    text = text or ""
    result = []
    for sentence in SENTENCE_RE.finditer(text):
        body, base = sentence.group(0), sentence.start()
        if not body.strip():
            continue
        pieces, positions = [], [0]
        for match in CLAUSE_CUT.finditer(body):
            positions.append(match.end())
        positions.append(len(body))
        for left, right in zip(positions, positions[1:]):
            chunk = body[left:right]
            stripped = chunk.strip()
            if len(stripped) < 15:
                continue
            offset = base + left + (len(chunk) - len(chunk.lstrip()))
            pieces.append((offset, offset + len(stripped), stripped))
        if not pieces:
            stripped = body.strip()
            if stripped:
                offset = base + (len(body) - len(body.lstrip()))
                pieces.append((offset, offset + len(stripped), stripped))
        result.extend(pieces)
    return result


def bm25(query, document, k1=1.2, b=0.75):
    query_tokens = content(query)
    doc_tokens = words(document)
    if not query_tokens or not doc_tokens:
        return 0.0
    freq = {}
    for token in doc_tokens:
        freq[token] = freq.get(token, 0) + 1
    average = len(doc_tokens)
    score = 0.0
    for token in set(query_tokens):
        if token not in freq:
            continue
        idf = math.log(1 + (average - freq[token] + 0.5) / (freq[token] + 0.5))
        score += idf * (freq[token] * (k1 + 1)) / (
            freq[token] + k1 * (1 - b + b * len(doc_tokens) / max(average, 1)))
    return score / max(len(set(query_tokens)), 1)


def longest_common_run(claim_words, doc_words):
    """Длина самого длинного дословного совпадения подряд (грубая оценка подтверждённости)."""
    doc = " ".join(doc_words)
    target = " ".join(claim_words)
    best = 0
    for size in (10, 8, 6, 5, 4, 3, 2):
        if best:
            break
        for index in range(len(claim_words) - size + 1):
            fragment = " ".join(claim_words[index:index + size])
            if fragment and fragment in doc:
                best = size
                break
    del target
    return best


def claim_features(pair, start, end, text):
    question = pair.get("query_text") or ""
    answer = pair.get("model_output") or ""
    document = pair.get("document_text") or ""
    doc_words = words(document)
    claim_words = words(text)
    content_words = content(text)
    in_doc = sum(1 for word in content_words if word in set(doc_words))
    doc_numbers = set(re.findall(r"\d+", document))
    claim_numbers = re.findall(r"\d+", text)
    missing_numbers = sum(1 for number in claim_numbers if number not in doc_numbers) / max(
        len(claim_numbers), 1)
    return [
        len(content_words) and in_doc / len(content_words) or 0.0,
        bm25(question, text),
        bm25(text, document),
        bm25(question, document),
        math.log1p(len(text)),
        start /	max(len(answer), 1),
        len(claim_numbers),
        missing_numbers,
        longest_common_run(claim_words, doc_words),
        float(text.count(",") == 0),
        float(any(char.isdigit() for char in text)),
        len(content_words),
    ]


def build_claim_rows(pairs):
    matrix, labels, groups, spans = [], [], [], []
    for pair in pairs:
        answer = pair.get("model_output") or ""
        gold = pair.get("spans") or []
        doc_key = L.doc_key(pair)
        for start, end, text in claims(answer):
            overlap = 0.0
            for span in gold:
                left = max(start, span["start"])
                right = min(end, span["end"])
                if right > left:
                    overlap = max(overlap, (right - left) / max(end - start, 1),
                                  (right - left) / max(span["end"] - span["start"], 1))
            matrix.append(claim_features(pair, start, end, text))
            labels.append(1 if overlap >= 0.3 else 0)
            groups.append((pair["pair_id"], start, end))
            spans.append(doc_key)
    return (np.asarray(matrix, dtype=np.float64), np.asarray(labels, dtype=np.int64),
            groups, np.asarray(spans))


def apply_claim_risk(tables, groups, claim_prob, weight, key="risk_claim"):
    """Риск кандидата = (1-w)*risk_cand + w*P(claim не подтверждён) для claim, содержащего кандидата."""
    by_pair = {}
    for (pair_id, start, end), probability in zip(groups, claim_prob):
        by_pair.setdefault(pair_id, []).append((start, end, float(probability)))
    for table in tables:
        entries = by_pair.get(table["pair_id"], [])
        for row in table["rows"]:
            probability = 0.0
            for start, end, value in entries:
                if start <= row["start"] and row["end"] <= end:
                    probability = max(probability, value)
            base = row.get("risk_cand", 0.0)
            row[key] = (1 - weight) * base + weight * probability


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/claim_level_v26.json")
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args(argv)

    train_pairs, val_pairs, _ = L.load_all()
    tables_val = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    matrix_train, labels_train, groups_train, docs_train = build_claim_rows(train_pairs)
    matrix_val, labels_val, groups_val, docs_val = build_claim_rows(val_pairs)
    print(f"claims: train {matrix_train.shape}, positives {int(labels_train.sum())} "
          f"({labels_train.mean():.1%}); val {matrix_val.shape}, positives {int(labels_val.sum())}",
          flush=True)

    params = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 15}
    cv = []
    for train_index, test_index in GroupKFold(n_splits=3).split(matrix_train, labels_train,
                                                                docs_train):
        probe = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
        probe.fit(matrix_train[train_index], labels_train[train_index])
        cv.append(float(roc_auc_score(labels_train[test_index],
                                      probe.predict_proba(matrix_train[test_index])[:, 1])))
    model = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
    model.fit(matrix_train, labels_train)
    prob_val = model.predict_proba(matrix_val)[:, 1]
    claim_auc = float(roc_auc_score(labels_val, prob_val)) if len(set(labels_val)) > 1 else None
    print(f"claim-модель: CV AUC {np.mean(cv):.4f}, val AUC {claim_auc}", flush=True)

    sweep = []
    for weight in np.round(np.arange(0.0, 1.0001, 0.1), 2):
        apply_claim_risk(tables_val, groups_val, prob_val, float(weight))
        cell = T.sweep_best(val_pairs, tables_val, "risk_claim")
        sweep.append({"weight": float(weight), **{key: cell[key] for key in
                                                  ("span", "token", "pair", "fpr")},
                      "config": cell["config"]})
        print(f"  claim-вес {weight}: Span {cell['span']}, Token {cell['token']}, "
              f"Pair {cell['pair']}, FPR {cell['fpr']}", flush=True)
    best = max(sweep, key=lambda row: (row["span"], -row["fpr"]))

    # OOF: claim-модель переучивается без документов фолда
    docs = sorted(set(docs_train))
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
    folds = []
    for fold in range(args.folds):
        held = {doc for doc, index in fold_of.items() if index == fold}
        held_positions = [index for index, doc in enumerate(docs_train) if doc in held]
        train_positions = [index for index, doc in enumerate(docs_train) if doc not in held]
        probe = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
        probe.fit(matrix_train[train_positions], labels_train[train_positions])
        fold_prob = probe.predict_proba(matrix_train[held_positions])[:, 1]
        groups_held = [groups_train[index] for index in held_positions]
        held_pair_ids = {group[0] for group in groups_held}
        held_pairs = [pair for pair in train_pairs if pair["pair_id"] in held_pair_ids]
        held_tables = S.build_tables(held_pairs, L.weights(), CACHE / f"oof_tables_fold{fold}.json")
        apply_claim_risk(held_tables, groups_held, fold_prob, best["weight"])
        cell = T.V.evaluate(held_pairs, held_tables, best["config"], "risk_claim")
        folds.append({"fold": fold, "pairs": len(held_pairs), "claims": len(groups_held),
                      "claim": cell,
                      "claim_auc": round(float(roc_auc_score(labels_train[held_positions],
                                                             fold_prob)), 4)
                      if len(set(labels_train[held_positions])) > 1 else None})
        print(f"  oof {fold}: Span {cell['span']} (claim AUC {folds[-1]['claim_auc']})", flush=True)
    mean = {key: round(float(np.mean([row["claim"][key] for row in folds])), 4)
            for key in ("span", "token", "pair", "fpr")}

    report = {
        "rule": ("claim-level: ответ режется на claim-единицы, GBDT предсказывает P(claim не "
                 "подтверждён) по лингвистическим признакам, затем риск кандидата смешивается с "
                 "вероятностью его claim; вес и пороги — на val, OOF — по документам"),
        "dataset": {"train_claims": int(matrix_train.shape[0]),
                    "train_positives": int(labels_train.sum()),
                    "val_claims": int(matrix_val.shape[0]),
                    "val_positives": int(labels_val.sum())},
        "claim_model": {"cv_auc": round(float(np.mean(cv)), 4),
                        "cv_folds": [round(value, 4) for value in cv],
                        "val_auc": round(claim_auc, 4) if claim_auc else None,
                        "features": ["doc_coverage", "bm25_question_claim", "bm25_claim_document",
                                     "bm25_question_document", "log_len", "position",
                                     "claim_numbers", "missing_numbers_share", "longest_run",
                                     "no_commas", "has_digits", "content_words"]},
        "weight_sweep": sweep,
        "best": best,
        "oof": {"folds": folds, "mean": mean, "required": 0.2637,
                "pass": bool(mean["span"] >= 0.2637)},
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("итог:", json.dumps({"claim_auc": report["claim_model"]["val_auc"],
                               "best_weight": best["weight"], "val_span": best["span"],
                               "oof": mean["span"]}, ensure_ascii=False), flush=True)
    return report


if __name__ == "__main__":
    main()
