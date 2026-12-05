"""V26 шаг 2: синтетика в стиле RusHallu — клауза из чужого документа RusHallu.

Почему v19 не переносился: клаузы брались из других корпусов (mFAVA-подобные документы), и стиль
кандидатов/окон отличался от RusHallu. Здесь источник — сами документы RusHallu:

  1. берём ответ реальной train-пары (модель-выход);
  2. берём предложение-клаузу из ДРУГОГО документа RusHallu (документ тоже из train-части, чтобы
     doc_overlap с val был 0);
  3. вставляем клаузу в ответ (в конец или в середину), gold-спан = вставленная клауза;
  4. проверяем, что клауза не подтверждается целевым документом (её content-слова не встречаются в
     документе) — иначе синтетика была бы ложной меткой;
  5. leak-контроль: документ синтетической пары = целевой документ train, поэтому doc_overlap с val
     равен 0 по построению, а при OOF такие пары автоматически исключаются вместе с документом.

Дальше на этой синтетике обучается candidate-level кросс-энкодер (tiny2) и сравнивается с армами
v25 (`real`, `real+v19`).

Выход: `artifacts/synth_rushallu_style_v26.json`, `artifacts/rushallu_style_v26.jsonl`,
кэш кандидатов `artifacts/cache_v25/cand_rh.*`.
"""
import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import v11_lab as L

CACHE = ROOT / "artifacts/cache_v25"
SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")
WORD_RE = re.compile(r"[0-9a-zA-Zа-яё]+", re.IGNORECASE)


def content_words(text):
    return {word for word in (word.lower() for word in WORD_RE.findall(text or ""))
            if len(word) > 4}


def sentence_pool(pairs):
    """Предложения RusHallu-документов: (doc_key, sentence). Только train-часть."""
    pool = []
    for pair in pairs:
        document = pair.get("document_text") or ""
        key = L.doc_key(pair)
        for sentence in SENT_SPLIT.split(document):
            sentence = sentence.strip()
            if 80 <= len(sentence) <= 320 and sentence.count(" ") >= 8:
                pool.append((key, sentence))
    return pool


def generate(train_pairs, target_count, seed=26):
    """Синтетические пары: ответ + клауза из чужого документа RusHallu."""
    rng = random.Random(seed)
    pool = sentence_pool(train_pairs)
    pairs = []
    if not pool:
        return pairs
    for index, pair in enumerate(train_pairs):
        if len(pairs) >= target_count:
            break
        answer = (pair.get("model_output") or "").strip()
        document = pair.get("document_text") or ""
        own_key = L.doc_key(pair)
        if len(answer) < 60:
            continue
        style = index % 3
        # Do not silently turn pre-existing annotated errors into negative tokens.
        # The short arm replaces the answer entirely, so source-answer labels do not apply.
        if style != 2 and (pair.get("spans") or pair.get("clean") is not True):
            continue
        doc_words = content_words(document)
        for _ in range(6):
            source_key, clause = pool[rng.randrange(len(pool))]
            if source_key == own_key:
                continue
            clause_words = content_words(clause)
            if not clause_words:
                continue
            # клауза не должна подтверждаться целевым документом
            if len(clause_words & doc_words) / len(clause_words) > 0.25:
                continue
            if clause.lower() in document.lower():
                continue
            break
        else:
            continue
        if style == 0:            # whole: вставка в конец
            new_answer = answer.rstrip(". ") + ". " + clause
            start = len(answer.rstrip(". ")) + 2
        elif style == 1:          # clause: вставка в середину после первого предложения
            parts = SENT_SPLIT.split(answer)
            head = parts[0].strip()
            rest = " ".join(part.strip() for part in parts[1:])
            new_answer = head + ". " + clause + ((" " + rest) if rest else "")
            start = len(head) + 2
        else:                     # short: только клауза, без исходного ответа
            new_answer = clause
            start = 0
        spans = [{"start": start, "end": start + len(clause) - 1, "text": clause, "type": "unsupported_addition",
                  "label_source": "synthetic_rushallu_style", "clean": False}]
        pairs.append({"pair_id": f"rhstyle_{index:05d}", "query_text": pair.get("query_text") or "",
                      "document_text": document, "model_output": new_answer, "spans": spans,
                      "split": "train", "clean": False, "label_source": "synthetic_rushallu_style",
                      "source_style": ("whole", "clause", "short")[style],
                      "source_pair": pair["pair_id"], "donor_document_sha256": source_key})
    return pairs


def write_cache(pairs, arm="rh"):
    import numpy as np
    import cand_data_v25 as D

    tokenizer = D.load_tokenizer()
    limits = {"question": 48, "candidate": 80, "window": 112, "max_len": 244}
    records, tensors = [], []
    for index, pair in enumerate(pairs):
        rec, ten = D.build_pair(pair, arm, tokenizer, limits, max_easy=3, keep_all=False)
        records.extend(rec)
        tensors.extend(ten)
        if (index + 1) % 250 == 0:
            print(f"  rh: {index + 1}/{len(pairs)} пар", flush=True)
    ids = np.asarray([row[0] for row in tensors], dtype=np.int32)
    types = np.asarray([row[1] for row in tensors], dtype=np.int8)
    mask = np.asarray([row[2] for row in tensors], dtype=np.int8)
    labels = np.asarray([row["label"] for row in records], dtype=np.int8)
    trainable = np.asarray([row["trainable"] for row in records], dtype=np.int8)
    np.savez_compressed(CACHE / f"cand_{arm}.npz", input_ids=ids, token_type_ids=types,
                        attention_mask=mask, labels=labels, trainable=trainable)
    with open(CACHE / f"cand_{arm}.jsonl", "w", encoding="utf-8") as handle:
        for row in records:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"candidates": len(records), "positives": int(labels.sum()),
            "trainable": int(trainable.sum())}


def train_and_eval(arms, epochs, tag, val_pool, val_tables, val_pairs):
    import numpy as np
    import torch
    from sklearn.metrics import roc_auc_score
    import cand_train_v25 as T
    from cand_model_v25 import build_model

    torch.set_num_threads(4)
    pool = T.Pool(arms)
    model = build_model()
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    rng = np.random.RandomState(21)
    history, best_state, best_span, best_epoch = [], None, -1.0, None
    for epoch in range(epochs):
        started = time.time()
        indices = T.sample_epoch(pool, frozenset(), rng, 1.0)
        positives = float(sum(pool.labels[index] for index in indices))
        pos_weight = max(1.0, (len(indices) - positives) / max(positives, 1.0))
        loss = T.run_epoch(model, pool, indices, optimizer, 16, pos_weight)
        scores = T.score_all(model, val_pool)
        T.set_risk(val_tables, val_pool.records, scores, "risk_candce")
        cell = T.sweep_best(val_pairs, val_tables, "risk_candce")
        auc = float(roc_auc_score(val_pool.labels, scores))
        history.append({"epoch": epoch, "loss": round(loss, 4), "train": len(indices),
                        "positives": int(positives), "val_auc": round(auc, 4),
                        "val_span": cell["span"], "seconds": round(time.time() - started, 1)})
        print(f"  {tag} эпоха {epoch}: loss {loss:.4f}, {len(indices)} канд., AUC {auc:.4f}, "
              f"Span {cell['span']}, {history[-1]['seconds']} c", flush=True)
        if cell["span"] > best_span:
            best_span, best_epoch = cell["span"], epoch
            best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
    if best_state is not None:
        model.load_state_dict(best_state)
    scores = T.score_all(model, val_pool)
    T.set_risk(val_tables, val_pool.records, scores, "risk_candce")
    single = T.sweep_best(val_pairs, val_tables, "risk_candce")
    auc = float(roc_auc_score(val_pool.labels, scores))
    v11 = T.aligned_risk(val_tables, val_pool.records, "risk_cand")
    blends = {}
    for weight in np.round(np.arange(0.0, 1.0001, 0.05), 2):
        T.set_risk(val_tables, val_pool.records, (1 - weight) * v11 + weight * scores, "risk_mix")
        blends[float(weight)] = T.sweep_best(val_pairs, val_tables, "risk_mix")
    best_weight = max(blends, key=lambda weight: (blends[weight]["span"], -blends[weight]["fpr"]))
    return {"arms": arms, "history": history, "val_auc": round(auc, 4), "single": single,
            "blend_best_weight": best_weight, "blend_best": blends[best_weight],
            "selected_epoch": best_epoch}


def main(argv=None):
    import cand_train_v25 as T
    import sweep_v16 as S

    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1200)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--report", default="artifacts/synth_rushallu_style_v26.json")
    parser.add_argument("--out", default="artifacts/rushallu_style_v26.jsonl")
    args = parser.parse_args(argv)

    train_pairs, val_pairs, _ = L.load_all()
    synthetic = generate(train_pairs, args.count)
    with open(ROOT / args.out, "w", encoding="utf-8") as handle:
        for pair in synthetic:
            handle.write(json.dumps(pair, ensure_ascii=False) + "\n")

    val_docs = {L.doc_key(pair) for pair in val_pairs}
    train_docs = {L.doc_key(pair) for pair in train_pairs}
    synth_docs = {L.doc_key(pair) for pair in synthetic}
    styles = {}
    for pair in synthetic:
        styles[pair["source_style"]] = styles.get(pair["source_style"], 0) + 1
    stats = write_cache(synthetic)
    print(f"синтетика: {len(synthetic)} пар, {stats['candidates']} кандидатов, "
          f"{stats['positives']} позитивов, стили {styles}", flush=True)

    val_pool = T.Pool(["val"])
    val_tables = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    arms = {"real": train_and_eval(["real"], args.epochs, "real", val_pool, val_tables, val_pairs),
            "real_plus_rh": train_and_eval(["real", "rh"], args.epochs, "real+rh", val_pool,
                                           val_tables, val_pairs)}
    report = {
        "rule": ("синтетика из документов самого RusHallu: клауза чужого train-документа вставляется "
                 "в ответ; gold = вставленная клауза; документ синтетической пары — train-документ, "
                 "поэтому doc_overlap с val = 0 по построению"),
        "generated": {"pairs": len(synthetic), "styles": styles, "candidates": stats["candidates"],
                      "positives": stats["positives"], "trainable": stats["trainable"]},
        "doc_overlap": {"rh_vs_val": len(synth_docs & val_docs),
                        "rh_docs_total": len(synth_docs),
                        "rh_in_train_docs": len(synth_docs & train_docs),
                        "note": "документы синтетики берутся только из train-части, val не участвует"},
        "arms": arms,
        "comparison_v25": {"real_auc": 0.7290, "real_span": 0.3619,
                           "real_plus_v19_auc": 0.7127, "real_plus_v19_span": 0.2635},
        "verdict": None,
    }
    better_auc = arms["real_plus_rh"]["val_auc"] > arms["real"]["val_auc"]
    better_span = arms["real_plus_rh"]["single"]["span"] > arms["real"]["single"]["span"]
    transfer = (arms["real_plus_rh"]["val_auc"] > report["comparison_v25"]["real_plus_v19_auc"]
                and arms["real_plus_rh"]["single"]["span"]
                > report["comparison_v25"]["real_plus_v19_span"])
    report["verdict"] = {"better_than_real_auc": better_auc, "better_than_real_span": better_span,
                         "transfers_better_than_v19": transfer,
                         "delta_auc": round(arms["real_plus_rh"]["val_auc"] - arms["real"]["val_auc"], 4),
                         "delta_span": round(arms["real_plus_rh"]["single"]["span"]
                                             - arms["real"]["single"]["span"], 4)}
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("итог:", json.dumps(report["verdict"], ensure_ascii=False), flush=True)
    return report


if __name__ == "__main__":
    main()
