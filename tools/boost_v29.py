"""V29: попытка поднять Span новыми признаками — «дословность против документа» и парные сравнения.

Почему именно это: `artifacts/deficit_v29.json` показал, что весь дефицит — в ранжировании
внутри пары: правильный кандидат есть в пуле у всех 30 промахов, но он первый по скору лишь
в 23 % случаев. Значит нужны сигналы, которых нет в 52 признаках v26:

1) абсолютные признаки сравнения с документом: наиболее похожее окно документа для кандидата,
   LCS-доля, правка SequenceMatcher, расхождение цифр/чисел/заглавных, переворот отрицания,
   доля клаузовых маркеров;
2) парные признаки: ранг внутри пары, z-отклонение от среднего по паре и зазор до лучшего
   для шести ключевых сигналов — ровно то, что нужно для выбора top-1 в паре.

Всё оценивается на val (150 пар) с перебором конфигов в бюджете FPR ≤ 0.40 и честным OOF
по документам для лучшего варианта. Test не используется, метрики не правятся.
"""
import argparse
import difflib
import json
import math
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.metrics import roc_auc_score

import fpr_sweep_v23 as V
import question_aware_v26 as Q
import train_rank_v27 as R
import v11_lab as L

CACHE = ROOT / "artifacts/cache_v28"
PARAMS = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12}
WORD_RE = re.compile(r"[0-9a-zа-яё]+", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d+[.,]?\d*")
NEGATIONS = ("не ", "нет ", "нельзя", "запрещ", "не допуска", "не менее", "не позднее")
CLAUSE_MARKERS = ("обязан", "вправе", "должен", "в течение", "не позднее", "не менее", "запрещ",
                  "допускается", "считается", "признаётся", "утрачивает", "прекраща", "ответствен",
                  "возмещ", "уплат", "штраф", "срок")


def tokens(text):
    return [word.lower() for word in WORD_RE.findall(text or "")]


def grams(text, size=4):
    text = (text or "").lower()
    return {text[index:index + size] for index in range(max(0, len(text) - size + 1))}


class DocCache:
    """Один проход по документу на пару: множества токенов/грамм/чисел считаются один раз."""

    def __init__(self):
        self.items = {}

    def get(self, document):
        key = id(document)
        if key not in self.items:
            self.items[key] = {
                "tokens": set(tokens(document)),
                "grams4": grams(document, 4),
                "numbers": set(NUMBER_RE.findall(document or "")),
                "lower": (document or "").lower(),
            }
        return self.items[key]


def support_features(text, document, cache):
    """Абсолютные признаки «насколько кандидат дословно поддержан документом»."""
    info = cache.get(document)
    candidate_tokens = tokens(text)
    unique = set(candidate_tokens)
    candidate_grams = grams(text, 4)
    numbers = NUMBER_RE.findall(text or "")
    capitals = [token for token in WORD_RE.findall(text or "") if token[:1].isupper()]

    matcher = difflib.SequenceMatcher(None, (text or "").lower(), info["lower"], autojunk=False)
    block = matcher.find_longest_match(0, len((text or "").lower()), 0, len(info["lower"]))
    window = info["lower"][max(0, block.b - 80): block.b + block.size + 80]
    ratio = difflib.SequenceMatcher(None, (text or "").lower(), window, autojunk=False).ratio()

    lower_text = (text or "").lower()
    negation_candidate = any(marker in lower_text for marker in NEGATIONS)
    negation_document = any(marker in info["lower"] for marker in NEGATIONS)
    markers = sum(1 for marker in CLAUSE_MARKERS if marker in lower_text)

    return [
        block.size / max(1, len(text or "")),                                  # lcs-доля
        ratio,                                                                 # похожесть на лучшее окно
        len(candidate_grams & info["grams4"]) / max(1, len(candidate_grams)),   # покрытие 4-грамм
        sum(1 for number in numbers if number not in info["numbers"]) / max(1, len(numbers)),
        sum(1 for token in capitals if token.lower() not in info["tokens"]) / max(1, len(capitals)),
        float(negation_candidate and not negation_document),                   # отрицание без опоры
        float(negation_document and not negation_candidate),
        markers / max(1, len(candidate_tokens)),
        len(unique) / max(1, len(candidate_tokens)),
        block.b / max(1, len(info["lower"])),                                  # где в документе нашёлся
    ]


PAIR_SIGNALS = ("support", "covered_five", "missing_ratio", "exact_in_doc", "lcs", "seq_ratio")


def pair_relative(signals):
    """Ранг в паре, z-отклонение и зазор до лучшего — то, что нужно для выбора top-1."""
    out = []
    for signal in PAIR_SIGNALS:
        column = np.asarray(signals[signal], dtype=float)
        if len(column) == 1:
            out.extend([1.0, 0.0, 0.0, float(column[0])])
            continue
        order = column.argsort().argsort() / (len(column) - 1)
        out.extend([float(order.max()),                                  # ранг лучшего в паре
                    float((column.max() - column.mean()) / (column.std() + 1e-9)),  # z лучшего
                    float(column.max() - np.sort(column)[-2]),            # зазор top1-top2
                    float(np.std(column))])                               # разброс в паре
    return out


def pair_aggregates(table):
    risks = np.asarray([row.get("risk_cand", 0.0) for row in table["rows"]], dtype=float)
    if risks.size == 0:
        risks = np.zeros(1)
    ordered = np.sort(risks)
    top2_gap = float(ordered[-1] - ordered[-2]) if len(ordered) > 1 else 0.0
    return [float(len(risks)), float(risks.max()), float(risks.std()), top2_gap,
            float(table["mode_prob"]), float(table["pair_prob"])]


def build_matrices(pairs, tables, cache):
    by_id = {pair["pair_id"]: pair for pair in pairs}
    base, absolute, relative, labels, keys = [], [], [], [], []
    for table in tables:
        pair = by_id[table["pair_id"]]
        gold = pair.get("spans") or []
        document = pair.get("document_text") or ""
        rows = table["rows"]
        signals = {name: [] for name in PAIR_SIGNALS}
        per_row_extra = []
        for row in rows:
            extra = support_features(row["text"], document, cache)
            per_row_extra.append(extra)
            features = row["features"]
            signals["support"].append(float(features[0]))
            signals["covered_five"].append(float(features[28]) if len(features) > 28 else 0.0)
            signals["missing_ratio"].append(float(features[25]) if len(features) > 25 else 0.0)
            signals["exact_in_doc"].append(float(features[26]) if len(features) > 26 else 0.0)
            signals["lcs"].append(extra[0])
            signals["seq_ratio"].append(extra[1])
        relative_rows = pair_relative(signals) if rows else []
        aggregates = pair_aggregates(table)
        for index, row in enumerate(rows):
            base.append(list(row["features"]))
            absolute.append(per_row_extra[index])
            relative.append(relative_rows + aggregates)
            labels.append(1 if any(
                max(0, min(row["end"], span["end"]) - max(row["start"], span["start"]) + 1)
                / max(1, (row["end"] - row["start"] + 1) + (span["end"] - span["start"] + 1)
                      - max(0, min(row["end"], span["end"]) - max(row["start"], span["start"]) + 1)) >= 0.5
                for span in gold) else 0)
            keys.append((table["pair_id"], row["start"], row["end"]))
    return base, absolute, relative, np.asarray(labels), keys


def sweep_gold(pairs, tables, risk_key):
    best = None
    orders = V.build_orders(tables, risk_key)
    for config in V.configs():
        stats = V.fast_stats(pairs, orders, config)
        if stats["fpr"] <= 0.40 and (best is None or (stats["span"], stats["pair"]) > (best["span"], best["pair"])):
            best = {**stats, "config": config}
    return best


def evaluate(name, pairs, tables, risk_key, prob, keys, labels):
    Q.apply_scores(tables, keys, prob, risk_key)
    auc = float(roc_auc_score(labels, prob))
    picked = sweep_gold(pairs, tables, risk_key)
    cell = R.cell_of(pairs, tables, picked["config"], risk_key)["independent"]
    print(f"  {name}: AUC {auc:.4f} | Span {cell['span']} / Token {cell['token']} / "
          f"Pair {cell['pair']} / FPR {cell['fpr']}", flush=True)
    return {"variant": name, "auc": round(auc, 4), "cell": cell, "config": picked["config"]}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/boost_v29.json")
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args(argv)
    started = time.perf_counter()

    gold_train, val_gold = R.load_gold()
    val_ids = {pair["pair_id"] for pair in val_gold}
    tables_train = json.loads((CACHE / "gold_train_tables.json").read_text())
    tables_val = [table for table in json.loads((CACHE / "val_tables.json").read_text())
                  if table["pair_id"] in val_ids]
    print(f"train {len(gold_train)} пар, val {len(val_gold)} пар", flush=True)

    matrix_train, _, labels_train, keys_train = Q.build(gold_train, tables_train)
    matrix_val, _, labels_val, keys_val = Q.build(val_gold, tables_val)

    cache = DocCache()
    base_train, abs_train, rel_train, y_train, _ = build_matrices(gold_train, tables_train, cache)
    print(f"признаки train: {len(abs_train)} строк, {time.perf_counter() - started:.0f} c", flush=True)
    base_val, abs_val, rel_val, y_val, _ = build_matrices(val_gold, tables_val, cache)
    print(f"признаки val: {len(abs_val)} строк, {time.perf_counter() - started:.0f} c", flush=True)

    def stack(base_part, abs_part, rel_part):
        return np.asarray([list(b) + list(a) + list(r) for b, a, r in zip(base_part, abs_part, rel_part)],
                          dtype=float)

    variants = {
        "v26 (контроль, 52)": (matrix_train, matrix_val),
        "v26 + абсолютные (62)": (stack(base_train, abs_train, [[0.0] * len(rel_train[0])] * len(rel_train)),
                                  stack(base_val, abs_val, [[0.0] * len(rel_val[0])] * len(rel_val))),
        "v26 + парные (52+30)": (stack(base_train, [[0.0] * len(abs_train[0])] * len(abs_train), rel_train),
                                 stack(base_val, [[0.0] * len(abs_val[0])] * len(abs_val), rel_val)),
        "v26 + всё (52+40)": (stack(base_train, abs_train, rel_train), stack(base_val, abs_val, rel_val)),
    }

    results = {}
    models = {}
    for name, (train_matrix, val_matrix) in variants.items():
        model = Q.fit(train_matrix, labels_train, PARAMS)
        prob = model.predict_proba(val_matrix)[:, 1]
        results[name] = evaluate(name, val_gold, tables_val, "risk_boost", prob, keys_val, labels_val)
        models[name] = (model, train_matrix, val_matrix)

    best_name = max(results, key=lambda key: (results[key]["cell"]["span"], results[key]["auc"]))
    print(f"лучший вариант: {best_name}", flush=True)

    # честный OOF по документам для лучшего варианта: обучение без документов фолда
    docs = sorted({L.doc_key(pair) for pair in gold_train})
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
    gold_train_ids = {pair["pair_id"] for pair in gold_train}
    fold_cells, fold_aucs = [], []
    matrix_full = variants[best_name][0]
    table_of = {table["pair_id"]: table for table in tables_train}
    doc_of_pair = {pair["pair_id"]: L.doc_key(pair) for pair in gold_train}
    index_of_key = {key: index for index, key in enumerate(keys_train)}
    for fold in range(args.folds):
        train_index = [index for index, key in enumerate(keys_train)
                       if fold_of[doc_of_pair[key[0]]] != fold]
        held_pairs = [pair for pair in gold_train if fold_of[doc_of_pair[pair["pair_id"]]] == fold]
        held_index = [index_of_key[key] for key in keys_train
                      if fold_of[doc_of_pair[key[0]]] == fold]
        if not held_pairs:
            continue
        model = Q.fit(matrix_full[train_index], labels_train[train_index], PARAMS)
        held_tables = [table_of[pair["pair_id"]] for pair in held_pairs]
        held_matrix = matrix_full[held_index]
        prob = model.predict_proba(held_matrix)[:, 1]
        held_keys = [keys_train[index] for index in held_index]
        Q.apply_scores(held_tables, held_keys, prob, "risk_boost")
        cell = R.cell_of(held_pairs, held_tables, results[best_name]["config"], "risk_boost")["independent"]
        auc = float(roc_auc_score(labels_train[held_index], prob))
        fold_cells.append(cell)
        fold_aucs.append(round(auc, 4))
        print(f"  OOF фолд {fold}: {len(held_pairs)} пар, Span {cell['span']}, AUC {auc:.4f}", flush=True)

    oof = {key: round(float(np.mean([cell[key] for cell in fold_cells])), 4)
           for key in ("span", "token", "pair", "fpr")} if fold_cells else {}
    oof["folds"] = args.folds if fold_cells else 0
    oof["fold_auc"] = fold_aucs
    oof["fold_span"] = [cell["span"] for cell in fold_cells]

    report = {
        "rule": ("v29: попытка поднять Span новыми признаками. Вход — 52 признака v26 плюс "
                 "(1) абсолютные признаки сравнения кандидата с документом (LCS, SequenceMatcher против "
                 "лучшего окна, покрытие 4-грамм, расхождение цифр/заглавных, переворот отрицания, "
                 "клаузовые маркеры) и (2) парные признаки (ранг/z/зазор/разброс шести сигналов + "
                 "агрегаты пары) — они нужны, чтобы выбирать top-1 внутри пары. Пороги — перебор "
                 "конфигов на val в бюджете FPR ≤ 0.40, OOF — по документам, test не использовался"),
        "variants": {name: {"auc": item["auc"], "cell": item["cell"], "config": item["config"]}
                     for name, item in results.items()},
        "best": best_name,
        "best_cell": results[best_name]["cell"],
        "best_auc": results[best_name]["auc"],
        "oof": oof,
        "control": results["v26 (контроль, 52)"]["cell"],
        "delta_span": round(results[best_name]["cell"]["span"]
                            - results["v26 (контроль, 52)"]["cell"]["span"], 4),
        "delta_auc": round(results[best_name]["auc"] - results["v26 (контроль, 52)"]["auc"], 4),
        "guard": {
            "span_pass": results[best_name]["cell"]["span"] >= 0.50,
            "token_pass": results[best_name]["cell"]["token"] >= 0.50,
            "pair_pass": results[best_name]["cell"]["pair"] >= 0.50,
            "fpr_pass": results[best_name]["cell"]["fpr"] <= 0.40,
            "oof_pass": bool(oof and oof["span"] >= 0.3379),
            "verdict": ("KEEP" if (results[best_name]["cell"]["span"] >= 0.50
                                   and oof and oof["span"] >= 0.3379
                                   and results[best_name]["cell"]["fpr"] <= 0.40) else "reject_by_guard"),
        },
        "runtime_seconds": round(time.perf_counter() - started, 1),
    }
    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("best", "best_cell", "best_auc", "delta_span",
                                                   "delta_auc", "oof", "guard")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
