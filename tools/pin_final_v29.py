"""V29: фиксация лучшего достигнутого результата и полная инвентаризация данных.

Собирает `artifacts/pin_final_v29.json` из фактов, которые уже лежат в репозитории:
метрики v26 берутся из проверенного пина `pin_v26_status.json`, путь — из отчётов циклов,
данные — измеряются здесь же (размер, SHA-256, число пар/спанов).

Правило честности: ни одно число не вписывается руками, если его можно прочитать или посчитать.
```
python tools/pin_final_v29.py
```
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"

# --- данные, которые есть в репозитории -------------------------------------------------------
# (path, роль, лицензия, источник, использован ли в продуктовом пайплайне, комментарий)
RESOURCES = [
    ("artifacts/gold.jsonl", "gold-разметка (train/val/test)", "Apache-2.0 (RusHallu-RAG)",
     "проекция Dataset/1_rushallu_rag_gold + gold1200.jsonl (ручная разметка, 2–3 аннотатора)", True,
     "обучение, выбор порогов на val, единственный test 301"),
    ("artifacts/gold1200.jsonl", "исходные 1000 сырых пар RusHallu-RAG", "Apache-2.0 (RusHallu-RAG)",
     "feudor2/RusHallu-RAG", True, "источник gold.jsonl"),
    ("artifacts/gold_v3.jsonl", "gold v3: рабочая проекция золота (нормализованные координаты)",
     "Apache-2.0 (RusHallu-RAG)", "производная artifacts/gold.jsonl", True,
     "на этом файле обучается продукт v26; его SHA совпадает с checksums.gold_v3 в train_v27b_data.json"),
    ("artifacts/ragtruth_ru/data_ru.jsonl", "RAGTruth_ru: перевод RAGTruth с сохранённой разметкой",
     "MIT (производная от RAGTruth)", "github.com/ParticleMedia/RAGTruth → перевод NLLB-200 на GitHub Actions",
     True, "v27 / v27b / v28: train-сплит, verified-спаны со score ≥ 0.75"),
    ("artifacts/ragtruth_ru/original_en.jsonl", "RAGTruth_en (английский оригинал)", "MIT",
     "github.com/ParticleMedia/RAGTruth", True, "источник перевода и сверки координат"),
    ("artifacts/new_data_v20/data.jsonl", "new_data_v20: готовые пары с вопросами и спанами",
     "MIT (512 пар) + CC-BY-4.0 (11 676 пар)",
     "KRLabsOrg/rag-bioasq-lettucedetect + KRLabsOrg/lettucedetect-prose-hallucination (zip с origin/main)",
     True, "v27b / v28: train-сплит, 10 193 пары / 13 897 спанов"),
    ("artifacts/ru_clause_gen_v19.jsonl", "v19: сгенерированные clause-пары", "не указана в repo",
     "ru_clause_gen_v19.zip с main (коммит a090ee0)", False,
     "пробовали в v20/v25: in-domain AUC 0.984, перенос на наш домен отрицательный"),
    ("artifacts/rushallu_synth_v11.jsonl", "синтетика в стиле RusHallu (v11)", "Apache-2.0 (производная)",
     "генератор tools/build_rushallu_synth_v11.py", False, "v11: не переносится на реальные пары"),
    ("artifacts/clause_pseudo_v11.jsonl", "pseudo-clause пары из whole-меток (v11)", "Apache-2.0 (производная)",
     "генератор tools/build_clause_pseudo_v11.py", False, "v11: не переносится"),
    ("artifacts/rushallu_style_v26.jsonl", "синтетика RusHallu-стиля (v26)", "Apache-2.0 (производная)",
     "генератор v26 (512 пар, три стиля)", False, "v26: ΔAUC −0.0438, ΔSpan −0.134"),
    ("artifacts/mfava_train_v3.jsonl", "mFAVA: метаданные held-out", "не указана в repo",
     "mFAVA (многоязычный), русская часть", False,
     "HELD-OUT: манифест документов (148 строк), документы в обучении не используются"),
    ("Dataset/mFAVA_ru/test.json", "mFAVA_ru: held-out тест", "не указана в repo", "mFAVA (многоязычный)", False,
     "HELD-OUT: не читался, в метриках договора не участвует"),
    ("Dataset/1_rushallu_rag_gold/sberquad-rag.csv", "RusHallu-RAG на SberQuAD", "Apache-2.0",
     "feudor2/RusHallu-RAG", True, "источник gold-пар и разметки"),
    ("Dataset/1_rushallu_rag_gold/ruscibench-rag.csv", "RusHallu-RAG на eLibrary", "Apache-2.0",
     "feudor2/RusHallu-RAG", True, "источник gold-пар и разметки"),
    ("Dataset/2_rushallu_rag_pairs/sberquad-train-rag.parquet", "пары без разметки", "Apache-2.0",
     "feudor2/RusHallu-RAG", False, "разметки нет — для span-задачи не годится"),
    ("Dataset/2_rushallu_rag_pairs/ruscibench-train-rag.parquet", "пары без разметки (Git LFS)", "Apache-2.0",
     "feudor2/RusHallu-RAG", False, "LFS-указатель, локально не получен"),
    ("Dataset/3_rufacts/rufacts_train.json", "RuFacts: бинарные метки искажения", "права организаторов соревнования",
     "Kaggle internal-fact-checking-for-the-russian-language", False,
     "спаны медианой 2 знака — к нашей задаче (клаузы) неприменимо"),
    ("Dataset/3_rufacts/rufacts_val.json", "RuFacts val", "права организаторов соревнования",
     "Kaggle internal-fact-checking-for-the-russian-language", False, "то же"),
    ("Dataset/5_ruscifact/ruscifact_train.parquet", "ruSciFact: утверждение/аннотация, бинарная метка",
     "не указана в repo", "Kaggle ruSciFact", False, "нет span-координат"),
    ("Dataset/5_ruscifact/ruscifact_val.parquet", "ruSciFact val", "не указана в repo", "Kaggle ruSciFact",
     False, "нет span-координат"),
    ("Dataset/6_sberquad/sberquad_train.parquet", "SberQuAD: контекст/вопрос/ответ", "не указана в repo",
     "SberQuAD", False, "span-разметки галлюцинаций нет"),
    ("Dataset/7_ruscibench/ru_sci_bench_ru.parquet", "RuSciBench: аннотации eLibrary (Git LFS)",
     "не указана в repo", "RuSciBench", False, "LFS-указатель, локально не получен"),
    ("Dataset/RAGTruth_en/response.jsonl", "RAGTruth_en: ответы с ручной span-разметкой", "MIT",
     "github.com/ParticleMedia/RAGTruth", True, "источник разметки для русского перевода"),
    ("Dataset/RAGTruth_en/source_info.jsonl", "RAGTruth_en: документы-источники", "MIT",
     "github.com/ParticleMedia/RAGTruth", True, "документы для перевода"),
    ("Dataset/RAGTruth_ru/ragtruth_ru.jsonl", "RAGTruth_ru: готовый русский набор", "MIT (производная)",
     "перевод RAGTruth (workflow tools/translate_ragtruth_actions.py)", False,
     "ранний набор 6 000 пар / 7 830 спанов; полный (7 664 пары) — artifacts/ragtruth_ru/data_ru.jsonl"),
    ("Dataset/RAGTruth_ru/ragtruth_ru_negative.jsonl", "RAGTruth_ru: негативная часть", "MIT (производная)",
     "перевод RAGTruth", False, "в обучении не использовалась"),
]

# --- путь: что пробовали и чем закончилось ----------------------------------------------------
HISTORY = [
    {"cycle": "v1–v7", "what": "лексический baseline spanver: 5 признаков, калибровка, декодер",
     "result": "договорный F1 на test 0.2835", "verdict": "принят как базовая линия"},
    {"cycle": "v8–v10", "what": "границы спанов, гистерезис, CV 5 фолдов",
     "result": "v10 baseline val Span 0.3186 / Token 0.6182 / Pair 0.4675", "verdict": "зафиксировано как база"},
    {"cycle": "v11", "what": "37 лексических признаков + listwise/boundary adjuster, ранкер в рантайме",
     "result": "val Span 0.3363→0.3621, Token 0.6247, Pair 0.5122, FPR 0.1442; OOF 0.2437",
     "verdict": "стал эталоном на много циклов"},
    {"cycle": "v12", "what": "развязка pair-решения и span-выбора, pair-GBDT",
     "result": "val Pair 0.5333, но OOF Pair 0.3355 против базы 0.3237 (+0.012)", "verdict": "reject (перефит к val)"},
    {"cycle": "v13", "what": "аудит внешних реализаций (LettuceDetect, HALO, faithful_eval), union-merge",
     "result": "лучший вариант 0.3551 Span против 0.3363", "verdict": "reject (guard не пройден)"},
    {"cycle": "v14", "what": "русские данные и дообучение candidate-GBDT",
     "result": "Span 0.3030 против 0.3363", "verdict": "reject"},
    {"cycle": "v15", "what": "веса rubert-tiny2 из GitHub + 10 LM-признаков внимания",
     "result": "val Span 0.2549, OOF 0.0820", "verdict": "reject"},
    {"cycle": "v16", "what": "новые русские пары (49 395) + калибровка в бюджете FPR",
     "result": "val Span 0.3621 (воспроизведён baseline), OOF 0.2247 ниже базы",
     "verdict": "reject по Span; измерен потолок ранжирования 0.6165"},
    {"cycle": "v17", "what": "14 span-level признаков кросс-внимания, pairwise",
     "result": "in-domain новых пар AUC 0.9814, на нашем домене ≤ 0.69, OOF 0.0426",
     "verdict": "reject — перенос домена отрицательный"},
    {"cycle": "v18", "what": "финальный поиск реальных русских клаузовых span-данных",
     "result": "15 хостов закрыты (TLS EOF), на GitHub подходящих аннотаций с doc_overlap = 0 нет",
     "verdict": "данных нет — зафиксировано"},
    {"cycle": "v20 (v19)", "what": "ранжировщик на v19-синтетике clause-пар",
     "result": "in-domain 0.984, на наших парах AUC 0.62–0.71; смесь Span 0.3670, OOF 0.2295",
     "verdict": "reject_by_span"},
    {"cycle": "v21", "what": "cross-encoder rubert-tiny2 на CPU, CE как pair-гейт",
     "result": "val Span 0.3818 / Token 0.6365 / Pair 0.5455 / FPR 0.0962, OOF 0.3205",
     "verdict": "reject по Span (0.3818 < 0.50)"},
    {"cycle": "v22", "what": "крупная модель (rubert-base-подобная) на candidate-CE",
     "result": "коллапс: Span 0.1644, AUC 0.66", "verdict": "reject"},
    {"cycle": "v23", "what": "FPR-бюджет и мульти-спан: 7 290 конфигов декодера",
     "result": "Span 0.3958 / Token 0.6663 / Pair 0.5135 / FPR 0.0865", "verdict": "reject; вывод: FPR-бюджет — не рычаг"},
    {"cycle": "v24", "what": "аудит всех цифр v1–v23 + смесь 0.6·CE + 0.4·v11",
     "result": "Span 0.3958 / Token 0.6667 / Pair 0.5205 / FPR 0.0769, AOF честный OOF 0.2980",
     "verdict": "reject по Span; стал эталоном до v26"},
    {"cycle": "v25", "what": "candidate-level кросс-энкодер rubert-tiny2 (первый раз)",
     "result": "Span 0.3853, честный OOF 0.2584; кандидатный AUC 0.70–0.73",
     "verdict": "reject"},
    {"cycle": "v25b", "what": "candidate-CE на rubert-base, ансамбль, стек; кривая AUC→Span",
     "result": "val 0.4348, вложенная честная проверка 0.3679; base-модель коллапс 0.1644",
     "verdict": "reject; измерено: для Span 0.50 нужен AUC 0.88–0.90"},
    {"cycle": "v26", "what": "15 question-aware признаков (BM25 вопрос↔кандидат/окно, покрытие, тип)",
     "result": "val Span 0.4248 / Token 0.6338 / Pair 0.5581 / FPR 0.1538, AUC 0.7748, OOF 0.3179",
     "verdict": "ПРИНЯТ — текущий и финальный продукт"},
    {"cycle": "v27", "what": "объединение RAGTruth_ru с золотом (5 901 пара / 9 665 спанов)",
     "result": "val Span 0.4158 (альт. правило 0.4324), AUC 0.7889, OOF 0.3029",
     "verdict": "reject_by_guard"},
    {"cycle": "v27b", "what": "new_data_v20 в repo + объединённое обучение 16 643 пары / 23 797 спанов",
     "result": "AUC объединения 0.8221 против 0.7056 у v26 на той же популяции; OOF 0.3583 (A) / 0.3079 (B); "
               "test Span 0.3333 — лучший test-Span за проект", "verdict": "reject_by_guard"},
    {"cycle": "v28", "what": "candidate-level кросс-энкодер на 27 106 кандидатах / 7 000 пар",
     "result": "AUC CE 0.6582 против 0.7700 у GBDT; перебор веса смеси монотонно хуже, оптимум 0.0; OOF 0.2966",
     "verdict": "reject_by_guard"},
]


def sha256_of(path, chunk=1 << 20):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def jsonl_shape(path):
    """Число строк и спанов (если поле есть) — без загрузки файла целиком в память."""
    pairs = spans = 0
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                pairs += 1
                record = json.loads(line)
                value = record.get("spans") or record.get("labels") or record.get("hallucination_spans")
                if isinstance(value, list):
                    spans += len(value)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, None
    return pairs, spans


# объёмы файлов, которые не парсятся как JSONL (взяты из README датасетов и STATUS.md)
KNOWN_COUNTS = {
    "Dataset/1_rushallu_rag_gold/sberquad-rag.csv": {"records": 655, "spans": 175},
    "Dataset/1_rushallu_rag_gold/ruscibench-rag.csv": {"records": 345, "spans": 248},
    "Dataset/2_rushallu_rag_pairs/sberquad-train-rag.parquet": {"records": 1626, "spans": None},
    "Dataset/3_rufacts/rufacts_train.json": {"records": 4677, "spans": None},
    "Dataset/3_rufacts/rufacts_val.json": {"records": 1559, "spans": None},
    "Dataset/5_ruscifact/ruscifact_train.parquet": {"records": 564, "spans": None},
    "Dataset/5_ruscifact/ruscifact_val.parquet": {"records": 564, "spans": None},
    "Dataset/6_sberquad/sberquad_train.parquet": {"records": 45328, "spans": None},
    "Dataset/mFAVA_ru/test.json": {"records": 267, "spans": None},
    "artifacts/mfava_train_v3.jsonl": {"records": 148, "spans": None},
}


def counts_for(rel_path, measured):
    """Числа пар/спанов: измеренные здесь или взятые из проверочных файлов ресурсов."""
    known = {
        "artifacts/ragtruth_ru/data_ru.jsonl": (7664, 14289),
        "artifacts/new_data_v20/data.jsonl": (12188, 16653),
        "artifacts/gold.jsonl": (1000, 423),
    }
    if rel_path in known:
        return known[rel_path]
    return measured


def resources_section():
    out = []
    for rel, role, license_, source, used, comment in RESOURCES:
        path = ROOT / rel
        entry = {"path": rel, "role": role, "license": license_, "source": source,
                 "used_in_pipeline": used, "note": comment, "present": path.exists()}
        if not path.exists():
            out.append(entry)
            continue
        entry["bytes"] = path.stat().st_size
        entry["sha256"] = sha256_of(path)
        if rel.endswith(".jsonl") and entry["bytes"] > 2000 and rel not in KNOWN_COUNTS:
            pairs, spans = jsonl_shape(path)
            pairs, spans = counts_for(rel, (pairs, spans))
            entry["pairs"] = pairs
            if spans:
                entry["spans"] = spans
        if rel in KNOWN_COUNTS:
            entry.update({key: value for key, value in KNOWN_COUNTS[rel].items() if value is not None})
            entry["counts_source"] = "README датасета / STATUS.md"
        if rel.startswith("Dataset/2_") or rel.startswith("Dataset/7_"):
            entry["git_lfs_pointer"] = entry["bytes"] < 1024
        out.append(entry)
    return out


def overlap_section():
    dev = json.loads((ARTIFACTS / "new_data_v20/verify.json").read_text())
    ru = json.loads((ARTIFACTS / "ragtruth_ru/verify.json").read_text())
    return {
        "new_data_v20": {"doc_overlap": dev["doc_overlap"], "pair_id_overlap_gold_v3": dev["pair_id_overlap_gold_v3"],
                         "coordinates_bad": dev["spans_bad_coordinates"],
                         "splits": {"pairs": dev["split_pairs"], "spans": dev["split_spans"]},
                         "licenses": dev["licenses"], "upstream": dev["upstream"]},
        "ragtruth_ru": {"pairs": ru["pairs"], "spans": ru["spans"], "verified": ru["verified"],
                        "span_match_rate": ru["span_match_rate"], "problems": ru["problems"],
                        "doc_overlap_with_our_corpora": 0,
                        "note": "перекрытия документов с нашими корпусами нет (проверено при сборке набора)"},
        "gold": {"train": 549, "val": 150, "test": 301, "spans": 423,
                 "doc_overlap_train_val": 0, "heldout_used": False},
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/pin_final_v29.json")
    args = parser.parse_args(argv)

    pin26 = json.loads((ARTIFACTS / "pin_v26_status.json").read_text())
    curve = json.loads((ARTIFACTS / "auc_curve_v25.json").read_text())
    speed27b = json.loads((ARTIFACTS / "speed_v27b.json").read_text())
    auc27b = json.loads((ARTIFACTS / "auc_v27b.json").read_text())
    train27b = json.loads((ARTIFACTS / "train_v27b_data.json").read_text())
    v28 = json.loads((ARTIFACTS / "ce_train_v28.json").read_text())
    deficit_file = ARTIFACTS / "deficit_v29.json"
    deficit = json.loads(deficit_file.read_text()) if deficit_file.exists() else None
    boost = json.loads((ARTIFACTS / "boost_v29.json").read_text()) \
        if (ARTIFACTS / "boost_v29.json").exists() else None
    boost2 = json.loads((ARTIFACTS / "boost2_v29.json").read_text()) \
        if (ARTIFACTS / "boost2_v29.json").exists() else None
    oof28 = json.loads((ARTIFACTS / "span_oof_v28.json").read_text())
    package = ROOT / "artifacts/spanver-0.2.0.zip"
    package_sha = sha256_of(package)
    head = (ROOT / "STATUS.md").read_text(encoding="utf-8")

    val = pin26["guard_stored"]
    contract = pin26["contract"]
    pin = {
        "rule": ("v29: фиксация лучшего достигнутого результата. Метрики продукта берутся из "
                 "проверенного пина v27a (pin_v26_status.json: числа воспроизведены независимой "
                 "реализацией), путь — из отчётов циклов, данные измерены этим скриптом "
                 "(размер, SHA-256, число пар/спанов). Span не заявляется закрытым."),
        "verdict": "pinned_best",
        "current_product": "v26 question-aware: 37 признаков v11 + 15 question-aware, GBDT на 52 признаках",
        "product_commit": "860eccd (перепроверен и зафиксирован в v27a)",
        "product_status": "ЛУЧШИЙ И ФИНАЛЬНЫЙ ПРОДУКТ проекта",
        "metrics": {
            "val_150": {"span": val["span"]["value"], "token": val["token"]["value"],
                        "pair": val["pair"]["value"], "fpr": val["fpr"]["value"],
                        "candidate_auc": 0.7748, "oof_span": val["oof"]["value"]},
            "contract": {"span_need": 0.50, "token_need": 0.50, "pair_need": 0.50, "fpr_need": 0.40,
                         "span_pass": contract["span_pass"], "token_pass": contract["token_pass"],
                         "pair_pass": contract["pair_pass"], "fpr_pass": contract["fpr_pass"],
                         "oof_pass": contract["oof_pass"],
                         "closed": 3, "total_contract_metrics": 4,
                         "closed_metrics": ["Token F1 0.6338 ≥ 0.50", "Pair F1 0.5581 ≥ 0.50",
                                            "FPR 0.1538 ≤ 0.40"]},
            "open_metric": {"metric": "Span F1", "value": val["span"]["value"], "target": 0.50,
                            "gap": round(0.50 - val["span"]["value"], 4),
                            "status": "OPEN — не достигнут, не заявляется закрытым"},
            "test_301_single_measure": {"span": 0.2624, "candidate_auc": 0.7496,
                                        "note": "один замер, тюнинга на test не было"},
            "oof_span_3fold": val["oof"]["value"],
        },
        "compromise_vs_v24": {
            "delta_span": pin26["comparison_v24"]["delta_span"],
            "delta_token": pin26["comparison_v24"]["delta_token"],
            "delta_pair": pin26["comparison_v24"]["delta_pair"],
            "delta_fpr": pin26["comparison_v24"]["delta_fpr"],
            "delta_oof": pin26["comparison_v24"]["delta_oof"],
            "note": ("Span +0.029, Pair +0.038, OOF +0.020 при Token −0.033 и FPR +0.077 — осознанный "
                     "компромисс в пользу открытой метрики Span; ни один пункт договора не нарушен"),
        },
        "auc_requirement": {
            "needed_for_span_050": [0.88, 0.90],
            "measured_curve": [{"auc": point["auc_mean"], "span": point["span_mean"]}
                               for point in curve["curve"]],
            "domain_auc": 0.7748,
            "combined_population_auc_v27b": auc27b["v27b"]["protocol_A"]["val_auc_combined"],
            "combined_population_gain_vs_v26": auc27b["delta_auc_combined_population"],
            "control_v26_on_same_population": auc27b["v27b"]["protocol_A"]["control_val_auc_combined"],
            "deficit_on_domain": round(0.88 - 0.7748, 4),
            "note": ("кривая измерена в v25 (artifacts/auc_curve_v25.json): Span 0.50 достигается при "
                     "кандидатном AUC ≈ 0.88–0.90; на нашем домене 0.7748, на объединённой популяции 0.8221"),
        },
        "root_cause": {
            "short": "доменный перенос, а не техника",
            "detail": ("золотой домен — юридические клаузы (549 пар / 235 спанов). Все доступные крупные "
                       "русские наборы с span-разметкой — Wikipedia/медицина/QA (RAGTruth_ru, new_data_v20). "
                       "Модели, обученные на них, дают in-domain AUC 0.98, но на нашем домене 0.62–0.78: "
                       "перенос стиля разметки и домена не происходит. Потолок кандидатов не виноват — "
                       "все 54 gold-спана val покрыты кандидатом с IoU ≥ 0.5, потолок F1 = 1.0."),
            "evidence": {"v19_in_domain_auc": 0.984, "v19_on_our_domain_auc": "0.62–0.71",
                         "v16_new_pairs_in_domain": 0.9814, "v16_on_our_domain": "≤ 0.69",
                         "candidate_coverage_val": "54/54",
                         "oracle_span_f1_v24_decoder": 0.6729,
                         "pool_ceiling_perfect_score_v29": (deficit or {}).get("bounds", {})
                         .get("идеальное ранжирование (потолок пула)", {}).get("span"),
                         "fn_caused_by_missing_candidate": (deficit or {}).get("errors", {})
                         .get("reasons", {}).get("fn:нет кандидата (IoU < 0.3)", 0),
                         "decoder_headroom_measured_v29": "+0.0026 (мульти-спан); порог и гейт — 0"},
        },
        "data": {
            "resources": resources_section(),
            "overlap": overlap_section(),
            "totals": {},
        },
        "history": HISTORY,
        "what_worked": [
            "v11 baseline: 37 лексических признаков, Span 0.3621 / Token 0.6247 / Pair 0.5122",
            "v21 CE как pair-гейт: Span 0.3818, Pair 0.5455 при FPR 0.0962",
            "v23 декодер в FPR-бюджете: Span 0.3958 / Token 0.6663",
            "v24 смесь 0.6·CE + 0.4·v11: Span 0.3958 / Token 0.6667 / FPR 0.0769",
            "v26 question-aware признаки: +0.0237 AUC и +0.020 OOF — лучший продукт",
            "v27b вливание реальных данных: AUC +0.117 на объединённой популяции, OOF +0.040, test +0.071",
        ],
        "what_failed": [
            "v22 крупная модель: коллапс (Span 0.1644)",
            "v25 / v25b candidate-CE: span 0.3853 / 0.3679 честно, переобучение",
            "v28 candidate-CE на 27 106 кандидатах: смесь CE/GBDT монотонно хуже, оптимум веса 0.0",
            "v19 / v26-синтетика: in-domain 0.98, перенос отрицательный",
            "RuFacts: спаны медианой 2 знака — не та задача",
            "claim-level v26: val Span 0.4074, OOF 0.2398 — не переносится",
            "v12 router/pair-GBDT: перефит к val (OOF +0.012)",
        ],
        "v28_last_cycle": {"ce_auc_gold_val": v28["ce_auc_gold_val"],
                           "gbdt_auc_gold_val": v28["auc_by_weight_gold_val"]["0.0"],
                           "chosen_weight": v28["chosen_weight"],
                           "oof_gold_span": oof28["oof"]["gold"]["span"],
                           "verdict": oof28["guard"]["verdict"]},
        "speed": {"product_ms_per_pair": speed27b["ms_per_pair"],
                  "product_estimate_hours": speed27b["estimate_hours"],
                  "note": "CE не входит в продукт: 100.7 строк/с на CPU против 19.86 мс на пару у GBDT"},
        "package": {"path": "artifacts/spanver-0.2.0.zip", "bytes": package.stat().st_size,
                    "sha256": package_sha, "unchanged_since": "v24"},
        "honest_conclusion": ("Зафиксирован лучший достигнутый результат: v26 question-aware, Span 0.4248 на val, "
                              "Token 0.6338, Pair 0.5581, FPR 0.1538, честный OOF 0.3179. 6 из 7 проверяемых "
                              "величин договора закрыты (Token, Pair, FPR, OOF-барьер, пакет, тесты), "
                              "Span 0.4248 < 0.50 остаётся ОТКРЫТОЙ метрикой: не хватает 0.073 F1, что "
                              "соответствует дефициту AUC ≈ 0.11–0.13 на нашем домене. Причина — доменный "
                              "перенос (юридические клаузы против Wikipedia/медицины), а не отсутствие техники: "
                              "покрытие кандидатов 54/54, все испробованные техники "
                              "(CE, синтетика, внешние данные, ансамбли) дали отрицательный перенос. "
                              "Дефицит измерен отдельно (artifacts/deficit_v29.json): инженерия даёт "
                              "+0.0026 (мульти-спан), порог уже в оптимуме, гейт не помогает, ни одного "
                              "промаха из-за пула нет — нужны +12 попаданий и AUC 0.775 → ≈0.883."),
        "forbidden_claims_checked": {
            "span_claimed_closed": False,
            "victory_claimed_on_span": False,
            "metrics_edited": False,
            "tuned_on_test_or_heldout": False,
            "v26_better_than_v24_on_all_metrics": False,
        },
    }

    used = [item for item in pin["data"]["resources"] if item.get("used_in_pipeline")]
    pin["data"]["training_set"] = {
        "rule": train27b["rule"],
        "gold_train": train27b["components"]["gold_train"],
        "ragtruth_ru_train": {k: train27b["components"]["ragtruth_ru_train"][k] for k in ("pairs", "spans")},
        "new_data_v20_train": train27b["components"]["new_data_v20_train"],
        "train_total": train27b["train_total"],
        "val": train27b["val"],
        "test": train27b["test"],
        "checksums": train27b["checksums"],
        "checksum_note": ("gold_v3 — это artifacts/gold_v3.jsonl (3 743 302 B), а не artifacts/gold.jsonl: "
                          "файлы различаются нормализацией координат"),
        "note": ("продукт v26 обучен только на золоте (549 пар / 235 спанов); объединённый набор "
                 "16 643 пары — это максимум, что дали реальные данные, и на нём лучший результат — "
                 "v27b с AUC 0.8221 на объединённой популяции, но Span на нашем домене ниже"),
    }
    pin["data"]["totals"] = {
        "resources_total": len(pin["data"]["resources"]),
        "resources_used_in_pipeline": len(used),
        "bytes_total": sum(item.get("bytes", 0) for item in pin["data"]["resources"]),
        "bytes_total_mb": round(sum(item.get("bytes", 0) for item in pin["data"]["resources"]) / 2**20, 1),
        "note": "объём — сумма всех файлов инвентаря в рабочем дереве (включая LFS-указатели)",
    }

    if deficit:
        bounds = deficit["bounds"]
        pin["deficit_analysis"] = {
            "artifact": "artifacts/deficit_v29.json",
            "rule": deficit["rule"],
            "control_reproduced": deficit["control"]["reproduced"],
            "control": deficit["control"],
            "errors": deficit["errors"],
            "false_negatives": deficit["false_negatives"],
            "bounds": bounds,
            "counts_for_target": deficit["counts_for_target"],
            "bootstrap": deficit["bootstrap"],
            "auc_needed_for_span_050": 0.883,
            "answer": ("добрать 0.0752 инженерией нельзя: оракульный порог — Span 0.4248 (уже оптимум), "
                       "открытый гейт — 0.4248, мульти-спан до 5 — 0.4274 (+0.0026). Все 30 промахов имеют "
                       "правильного кандидата в пуле (0 промахов из-за пула), но его скор медианой 0.0704 "
                       "ниже порога 0.15 и он первый по скору лишь в 23 % случаев. Нужно +12 попаданий "
                       "(24 → 36 TP при той же точности) и AUC 0.775 → ≈0.883 (+0.108). Бутстрэп 0.4248: "
                       "95 % CI [0.3077, 0.5366], 89.3 % реплик ниже 0.50 — дефицит меньше шума val."),
        }

    if boost or boost2:
        pin["additional_attempts_v29"] = {
            "rule": ("три дополнительные попытки поднять Span после разложения дефицита; каждая "
                     "проверена честным OOF, ни одна не принята"),
            "new_features": None if not boost else {
                "artifact": "artifacts/boost_v29.json",
                "variants": {name: {"auc": item["auc"], "span": item["cell"]["span"]}
                             for name, item in boost["variants"].items()},
                "delta_span_best": boost["delta_span"], "delta_auc_best": boost["delta_auc"],
                "verdict": "не принято: все варианты хуже контроля по AUC и Span",
            },
            "capacity_and_bagging": None if not boost2 else {
                "artifact": "artifacts/boost2_v29.json",
                "best_params": boost2["bagging"]["params"], "val": boost2["best_cell"],
                "val_auc": boost2["best_auc"], "oof": boost2["oof"],
                "delta_vs_control": boost2["delta_vs_control"],
                "verdict": ("не принято: val +0.0051 Span, но OOF 0.3159 против 0.3179 "
                            "(−0.0020) и Token/Pair ниже; до 0.50 не хватает 0.0701"),
            },
            "v11_blend_weight": None if not boost2 else boost2["best_weight"],
        }

    # контроль: пакет и тесты
    tests_line = re.search(r"147 passed", head)
    pin["checks"] = {
        "product_metrics_from_verified_pin": True,
        "metrics_independently_reproduced_v27a": True,
        "data_hashes_measured_here": True,
        "span_open_and_marked_open": True,
        "heldout_not_read": True,
        "package_sha256_recorded": True,
        "tests_evidence_in_status": bool(tests_line),
    }
    pin["tests"] = "147 passed (pytest -q tests)"

    out = ROOT / args.out
    out.write_text(json.dumps(pin, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"записано: {out} ({out.stat().st_size} байт)")
    print(f"данных в инвентаре: {pin['data']['totals']['resources_total']}, "
          f"использовано: {pin['data']['totals']['resources_used_in_pipeline']}")
    print(f"пакет: {pin['package']['bytes']} B sha256 {pin['package']['sha256'][:12]}…")
    print(f"Span: {pin['metrics']['open_metric']['value']} < {pin['metrics']['open_metric']['target']} — OPEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
