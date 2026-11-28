"""V26 шаг 1: question-aware признаки без обучения (BM25, тип вопроса vs тип сущности).

Идея: 37 признаков v11 и 50 признаков v24 не смотрят на вопрос. Здесь добавляется лингвистика,
которую не надо размечать:

  * BM25(вопрос → кандидат) и BM25(вопрос → окно документа вокруг кандидата);
  * покрытие вопроса кандидатом и окном, доля слов вопроса, найденных в кандидате;
  * тип вопроса (кто/где/когда/сколько/почему/как/какой) и эвристический тип сущности кандидата
    (лицо/организация/место/дата/число/прочее) + флаг совпадения типов;
  * длины: кандидат/ответ, кандидат/вопрос, позиция кандидата в ответе, номер предложения.

Проверка: GBDT на 37 признаках v11 (контроль) против 37 + question-aware; val AUC/Span и честный
3-fold OOF по документам (признаки детерминированные, поэтому утечки нет по построению).

Выход: `artifacts/question_aware_v26.json`.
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
WORD_RE = re.compile(r"[0-9a-zA-Zа-яё]+", re.IGNORECASE)
SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")

QUESTION_TYPES = {
    "person": ("кто", "кем", "кого", "кому", "чей", "чья", "чьи", "какой человек", "какая женщина"),
    "place": ("где", "куда", "откуда", "в каком городе", "в какой стране", "в каком регионе"),
    "date": ("когда", "в каком году", "в каком веке", "какого года", "с какого года"),
    "number": ("сколько", "какова", "каков", "какой процент", "какая доля", "какая численность"),
    "reason": ("почему", "зачем", "по какой причине", "по каким причинам"),
    "how": ("как", "каким образом", "каким способом"),
    "org": ("какая организация", "какая компания", "какой орган", "какое учреждение", "какой вуз"),
}
STOP = {"и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то", "все", "она",
        "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за", "бы", "по", "только", "ее",
        "мне", "было", "вот", "от", "меня", "еще", "нет", "о", "из", "ему", "теперь", "когда",
        "даже", "ну", "вдруг", "ли", "если", "уже", "или", "ни", "быть", "был", "него", "до",
        "вас", "нибудь", "опять", "уж", "вам", "ведь", "там", "потом", "себя", "ничего", "ей",
        "может", "они", "тут", "где", "есть", "надо", "ней", "для", "мы", "тебя", "их", "чем",
        "была", "сам", "чтоб", "без", "будто", "чего", "раз", "тоже", "себе", "под", "будет",
        "ж", "тогда", "кто", "этот", "того", "потому", "этого", "какой", "совсем", "ним", "здесь",
        "этом", "один", "почти", "мой", "тем", "чтобы", "нее", "сейчас", "были", "куда", "зачем",
        "всех", "никогда", "можно", "при", "наконец", "два", "об", "другой", "хоть", "после",
        "над", "больше", "тот", "через", "эти", "нас", "про", "всего", "них", "какая", "много",
        "разве", "три", "эту", "моя", "впрочем", "хорошо", "свою", "этой", "перед", "иногда",
        "лучше", "чуть", "том", "нельзя", "такой", "им", "более", "всегда", "конечно", "всю",
        "между"}


def words(text):
    return [word.lower() for word in WORD_RE.findall(text or "")]


def content(text):
    return [word for word in words(text) if word not in STOP and len(word) > 2]


def sentences(text):
    parts = [part.strip() for part in SENT_SPLIT.split(text or "") if part.strip()]
    return parts or [text or ""]


def bm25(query, document, k1=1.2, b=0.75):
    query_tokens = content(query)
    if not query_tokens or not document:
        return 0.0
    doc_tokens = words(document)
    if not doc_tokens:
        return 0.0
    freq = {}
    for token in doc_tokens:
        freq[token] = freq.get(token, 0) + 1
    average = max(len(doc_tokens), 1)
    score = 0.0
    for token in set(query_tokens):
        if token not in freq:
            continue
        idf = math.log(1 + (average - freq[token] + 0.5) / (freq[token] + 0.5))
        score += idf * (freq[token] * (k1 + 1)) / (freq[token] + k1 * (1 - b + b * len(doc_tokens) / average))
    return score / max(len(set(query_tokens)), 1)


def question_type(question):
    lowered = (question or "").lower().strip()
    for name, patterns in QUESTION_TYPES.items():
        for pattern in patterns:
            if lowered.startswith(pattern) or f" {pattern} " in f" {lowered} ":
                return name
    return "what"


def entity_type(candidate):
    text = (candidate or "").strip()
    lowered = text.lower()
    if re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", lowered) or re.search(r"\bгод", lowered):
        return "date"
    if re.search(r"\d", lowered):
        return "number"
    if re.search(r"[«\"]", text):
        return "org"
    tokens = [token for token in text.split() if token[:1].isupper()]
    if len(tokens) >= 2:
        return "person"
    if len(tokens) == 1 and len(tokens[0]) > 2:
        return "org"
    if lowered.startswith(("в ", "на ", "под ")):
        return "place"
    return "what"


def window_text(document, candidate, size=400):
    target = words(candidate)
    best, best_hit = "", 0
    for sentence in sentences(document):
        sentence_words = set(words(sentence))
        hit = len(set(target) & sentence_words)
        if hit > best_hit:
            best, best_hit = sentence, hit
    return (best or (document or ""))[:size]


def features(pair, row):
    question = pair.get("query_text") or ""
    answer = pair.get("model_output") or ""
    document = pair.get("document_text") or ""
    candidate = row.get("text") or ""
    window = window_text(document, candidate)
    q_content = set(content(question))
    c_words = set(words(candidate))
    w_words = set(words(window))
    overlap_candidate = len(q_content & c_words) / max(len(q_content), 1)
    overlap_window = len(q_content & w_words) / max(len(q_content), 1)
    q_type = question_type(question)
    e_type = entity_type(candidate)
    return [
        bm25(question, candidate),
        bm25(question, window),
        bm25(candidate, window),
        overlap_candidate,
        overlap_window,
        float(q_type == e_type),
        float(q_type == "what" or e_type == "what"),
        float(q_type == "number" and e_type == "number"),
        float(q_type == "date" and e_type == "date"),
        float(q_type == "person" and e_type == "person"),
        len(candidate) / max(len(answer), 1),
        len(candidate) / max(len(question), 1),
        math.log1p(len(candidate)),
        len(q_content),
        row["start"] / max(len(answer), 1),
    ]


def build(pairs, tables):
    by_id = {pair["pair_id"]: pair for pair in pairs}
    matrix, base37, labels, keys = [], [], [], []
    for table in tables:
        pair = by_id[table["pair_id"]]
        gold = pair.get("spans") or []
        for row in table["rows"]:
            extra = features(pair, row)
            matrix.append(list(row["features"]) + extra)
            base37.append(list(row["features"]))
            labels.append(1 if any(iou(row["start"], row["end"], span["start"], span["end"]) >= 0.5
                                   for span in gold) else 0)
            keys.append((table["pair_id"], row["start"], row["end"]))
    return (np.asarray(matrix, dtype=np.float64), np.asarray(base37, dtype=np.float64),
            np.asarray(labels, dtype=np.int64), keys)


def apply_scores(tables, keys, probability, key="risk_qa"):
    mapping = {}
    for key_tuple, value in zip(keys, probability):
        mapping.setdefault(key_tuple[0], {})[(key_tuple[1], key_tuple[2])] = float(value)
    for table in tables:
        rows = mapping.get(table["pair_id"], {})
        for row in table["rows"]:
            row[key] = rows.get((row["start"], row["end"]), 0.0)


def fit(matrix, labels, params):
    model = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
    model.fit(matrix, labels)
    return model


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/question_aware_v26.json")
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args(argv)

    train_pairs, val_pairs, _ = L.load_all()
    tables_train = S.build_tables(train_pairs, L.weights(), CACHE / "train_tables.json")
    tables_val = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")

    matrix_train, base_train, labels_train, keys_train = build(train_pairs, tables_train)
    matrix_val, base_val, labels_val, keys_val = build(val_pairs, tables_val)
    doc_of = {pair["pair_id"]: L.doc_key(pair) for pair in train_pairs}
    docs_train = np.asarray([doc_of[key[0]] for key in keys_train])
    print(f"QA: train {matrix_train.shape} (37 + {matrix_train.shape[1] - 37} новых), "
          f"val {matrix_val.shape}", flush=True)

    params = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12}
    cv_rows = []
    for name, matrix in (("control_37", base_train), ("plus_question_aware", matrix_train)):
        scores = []
        for train_index, test_index in GroupKFold(n_splits=3).split(matrix, labels_train, docs_train):
            probe = fit(matrix[train_index], labels_train[train_index], params)
            scores.append(float(roc_auc_score(labels_train[test_index],
                                              probe.predict_proba(matrix[test_index])[:, 1])))
        cv_rows.append({"variant": name, "cv_auc": round(float(np.mean(scores)), 4),
                        "folds": [round(value, 4) for value in scores]})
        print(f"  {name}: CV AUC {cv_rows[-1]['cv_auc']}", flush=True)

    results = {}
    for name, matrix_train_used, matrix_val_used in (
            ("control_37", base_train, base_val),
            ("plus_question_aware", matrix_train, matrix_val)):
        model = fit(matrix_train_used, labels_train, params)
        prob_val = model.predict_proba(matrix_val_used)[:, 1]
        auc = float(roc_auc_score(labels_val, prob_val))
        apply_scores(tables_val, keys_val, prob_val, "risk_qa")
        single = T.sweep_best(val_pairs, tables_val, "risk_qa")
        v11 = np.asarray([next(row["risk_cand"] for row in table["rows"]
                               if (table["pair_id"], row["start"], row["end"]) == key)
                          for key in keys_val for table in [next(t for t in tables_val
                                                                 if t["pair_id"] == key[0])]])
        blends = {}
        for weight in np.round(np.arange(0.0, 1.0001, 0.05), 2):
            apply_scores(tables_val, keys_val, (1 - weight) * v11 + weight * prob_val, "risk_mix")
            blends[float(weight)] = T.sweep_best(val_pairs, tables_val, "risk_mix")
        best_weight = max(blends, key=lambda weight: (blends[weight]["span"],
                                                      -blends[weight]["fpr"]))
        results[name] = {"auc": round(auc, 4), "single": single,
                         "blend_best_weight": best_weight, "blend_best": blends[best_weight]}
        print(f"  {name}: val AUC {auc:.4f}, single Span {single['span']}, "
              f"blend w={best_weight} Span {blends[best_weight]['span']}", flush=True)

    # OOF: обучаем на 2/3 документов, оцениваем на отложенной трети (признаки детерминированные).
    # Для каждого варианта считаем и одиночный скор, и смесь с v11 с весом, выбранным на val.
    docs = sorted(set(docs_train))
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
    oof = {}
    for name, matrix_used in (("control_37", base_train), ("plus_question_aware", matrix_train)):
        weight = results[name]["blend_best_weight"]
        config_single = results[name]["single"]["config"]
        config_blend = results[name]["blend_best"]["config"]
        folds = []
        for fold in range(args.folds):
            held = {doc for doc, index in fold_of.items() if index == fold}
            held_positions = [index for index, doc in enumerate(docs_train) if doc in held]
            train_positions = [index for index, doc in enumerate(docs_train) if doc not in held]
            probe = fit(matrix_used[train_positions], labels_train[train_positions], params)
            prob = probe.predict_proba(matrix_used[held_positions])[:, 1]
            keys_held = [keys_train[index] for index in held_positions]
            held_records = [{"pair_id": key[0], "start": key[1], "end": key[2]}
                            for key in keys_held]
            held_pairs = [pair for pair in train_pairs
                          if pair["pair_id"] in {key[0] for key in keys_held}]
            held_tables = S.build_tables(held_pairs, L.weights(),
                                         CACHE / f"oof_tables_fold{fold}.json")
            apply_scores(held_tables, keys_held, prob, "risk_qa")
            v11_held = T.aligned_risk(held_tables, held_records, "risk_cand")
            cell_single = T.V.evaluate(held_pairs, held_tables, config_single, "risk_qa")
            mixed = (1 - weight) * v11_held + weight * prob
            apply_scores(held_tables, keys_held, mixed, "risk_mix")
            cell_blend = T.V.evaluate(held_pairs, held_tables, config_blend, "risk_mix")
            folds.append({"fold": fold, "pairs": len(held_pairs), "qa": cell_single,
                          "blend": cell_blend,
                          "auc": round(float(roc_auc_score(labels_train[held_positions], prob)), 4)})
            print(f"  oof {name} {fold}: single {cell_single['span']}, blend {cell_blend['span']} "
                  f"(AUC {folds[-1]['auc']})", flush=True)
        mean = {key: round(float(np.mean([row["qa"][key] for row in folds])), 4)
                for key in ("span", "token", "pair", "fpr")}
        mean_blend = {key: round(float(np.mean([row["blend"][key] for row in folds])), 4)
                      for key in ("span", "token", "pair", "fpr")}
        oof[name] = {"fold_weight": weight, "folds": folds, "mean_single": mean,
                     "mean_blend": mean_blend, "required": 0.2637,
                     "pass": bool(max(mean["span"], mean_blend["span"]) >= 0.2637)}

    report = {
        "rule": ("question-aware признаки без разметки: BM25(вопрос, кандидат/окно), покрытие вопроса, "
                 "тип вопроса против типа сущности, длины; GBDT на 37 признаках v11 против 37+15; "
                 "пороги — val, OOF — по документам"),
        "feature_count": {"v11": 37, "new": int(matrix_train.shape[1] - 37),
                          "total": int(matrix_train.shape[1])},
        "new_features": ["bm25_question_candidate", "bm25_question_window", "bm25_candidate_window",
                         "question_overlap_candidate", "question_overlap_window", "type_match",
                         "type_neutral", "type_number_match", "type_date_match", "type_person_match",
                         "len_candidate_over_answer", "len_candidate_over_question",
                         "log_len_candidate", "question_content_words", "position_in_answer"],
        "cv": cv_rows,
        "val": results,
        "auc_delta": round(results["plus_question_aware"]["auc"] - results["control_37"]["auc"], 4),
        "oof": oof,
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("итог:", json.dumps({"auc_delta": report["auc_delta"],
                               "qa_single": results["plus_question_aware"]["single"]["span"],
                               "ctrl_blend": results["control_37"]["blend_best"]["span"],
                               "oof_single": oof["plus_question_aware"]["mean_single"]["span"],
                               "oof_blend": oof["plus_question_aware"]["mean_blend"]["span"],
                               "oof_ctrl_blend": oof["control_37"]["mean_blend"]["span"]},
                              ensure_ascii=False), flush=True)
    return report


if __name__ == "__main__":
    main()
