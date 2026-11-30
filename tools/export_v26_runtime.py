"""V29: экспорт обученной модели v26 (52 признака) в чистый Python для shipped-продукта.

Зачем: `spanver` 0.2.0 содержит только 37-признаковый линейный ранкер и на val даёт Span 0.2712
при дефолтных порогах. Модель v26 (37 признаков + 15 вопросных, HGB, Span 0.4248) в продукт не
заложена. Скрипт обучает её тем же кодом и параметрами, что и цикл v26, экспортирует деревья
компактными массивами и проверяет паритет чистого Python против sklearn.

```
python tools/export_v26_runtime.py            # записать spanver/ranker_weights_v26.zlib
python tools/export_v26_runtime.py --check    # только паритет и размер
```
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.metrics import roc_auc_score  # до заглушек torch: scipy проверяет наличие torch

sys.path.insert(0, str(ROOT))
from spanver import tree_model  # noqa: E402

CACHE = ROOT / "artifacts/cache_v29"
PARAMS_V26 = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12}
CONFIG_V26 = {"mode_cut": 0.7, "gate": 0.5, "threshold": 0.15, "max_spans": 2,
              "local_threshold": 0.3, "local_max_spans": 1, "nms_iou": 0.1}


def load_pipeline():
    """Импорт тренировочного пайплайна v26 (torch/transformers нужны только по цепочке импортов)."""
    import types
    torch = types.ModuleType("torch")
    nn = types.ModuleType("torch.nn")

    class _NoGrad:
        def __init__(self, *args, **kwargs):
            pass

        def __call__(self, function):
            return function

    torch.no_grad = _NoGrad
    nn.Module = type("Module", (), {})
    nn.BCEWithLogitsLoss = type("BCE", (), {"__init__": lambda self, *a, **k: None})
    torch.nn = nn
    torch.from_numpy = lambda *a, **k: None
    sys.modules.setdefault("torch", torch)
    sys.modules.setdefault("torch.nn", nn)
    transformers = types.ModuleType("transformers")
    transformers.BertConfig = transformers.BertModel = transformers.BertTokenizerFast = type("X", (), {})
    sys.modules.setdefault("transformers", transformers)

    import question_aware_v26 as Q
    import sweep_v16 as S
    import train_rank_v27 as R
    import v11_lab as L
    return Q, S, R, L


def train():
    Q, S, R, L = load_pipeline()
    CACHE.mkdir(parents=True, exist_ok=True)
    gold_train, val_gold = R.load_gold()
    weights = L.weights()
    tables_train = S.build_tables(gold_train, weights, CACHE / "gold_train_tables.json")
    tables_val = S.build_tables(val_gold, weights, CACHE / "val_tables.json")
    matrix_train, _, labels_train, keys_train = Q.build(gold_train, tables_train)
    matrix_val, _, labels_val, keys_val = Q.build(val_gold, tables_val)
    model = Q.fit(matrix_train, labels_train, PARAMS_V26)
    return model, (matrix_train, labels_train, keys_train), (matrix_val, labels_val, keys_val)


def export(model):
    """Деревья компактными массивами: feature_idx, threshold, left, right, value."""
    trees = []
    for predictor in model._predictors:
        nodes = predictor[0].nodes
        # лист кодируется left = -1: sklearn кладёт в листья 0, и проверка `left != -1` зацикливается
        leaves = [bool(value) for value in nodes["is_leaf"]]
        trees.append({
            "f": [int(value) for value in nodes["feature_idx"]],
            "t": [float(value) for value in nodes["num_threshold"]],  # полная точность: округление ломает паритет
            "l": [-1 if leaves[index] else int(value) for index, value in enumerate(nodes["left"])],
            "r": [int(value) for value in nodes["right"]],
            "v": [float(value) for value in nodes["value"]],
        })
    baseline = float(np.ravel(model._baseline_prediction)[0])
    return {"baseline": baseline, "trees": trees,
            "params": {key: value for key, value in model.get_params().items() if key != "verbose"},
            "feature_count": 52, "n_features": 52}


def predict_raw(payload, row):
    """Скор сырого логита чистым Python — так же, как это будет делать рантайм."""
    total = payload["baseline"]
    for tree in payload["trees"]:
        node = 0
        while tree["l"][node] != -1:
            if row[tree["f"][node]] <= tree["t"][node]:
                node = tree["l"][node]
            else:
                node = tree["r"][node]
        total += tree["v"][node]
    return total


def local_model():
    """local-ветка каскада v11: ровно те веса, что видел тренировочный декодер."""
    weights = json.loads((ROOT / "artifacts/ranker_weights_v3.json").read_text(encoding="utf-8"))["local_hgb"]
    trees = []
    for nodes in weights["trees"]:
        trees.append({
            "f": [int(node["f"]) for node in nodes],
            "t": [float(node["t"]) for node in nodes],
            "l": [-1 if node["leaf"] else int(node["l"]) for node in nodes],
            "r": [int(node["r"]) for node in nodes],
            "v": [float(node["v"]) for node in nodes],
        })
    return {"baseline": float(weights["baseline"]), "n_features": int(weights.get("n_features", 37)),
            "trees": trees}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="spanver/ranker_weights_v26.zlib")
    parser.add_argument("--check", action="store_true", help="только паритет и размер")
    args = parser.parse_args(argv)

    model, (matrix_train, labels_train, _), (matrix_val, labels_val, _) = train()
    sklearn_prob = model.predict_proba(matrix_val)[:, 1]
    print(f"sklearn: AUC {roc_auc_score(labels_val, sklearn_prob):.4f}, "
          f"деревьев {len(model._predictors)}", flush=True)

    payload = export(model)
    raw = [predict_raw(payload, row) for row in matrix_val]
    probs = [1.0 / (1.0 + np.exp(-value)) for value in raw]
    delta = float(np.max(np.abs(np.asarray(probs) - sklearn_prob)))
    print(f"паритет массивов vs sklearn: max|Δp| = {delta:.3e}")
    if delta > 1e-12:
        raise SystemExit("паритет не сошёлся — интеграция невозможна без отладки")

    payload["config"] = {key: value for key, value in CONFIG_V26.items()
                         if key in ("threshold", "max_spans", "nms_iou")}
    payload["mode_cut"] = CONFIG_V26["mode_cut"]
    gate_weights = json.loads((ROOT / "artifacts/ranker_weights_v3.json").read_text(encoding="utf-8"))
    payload["gates"] = {key: gate_weights[key] for key in ("cand", "pair", "mode")}
    payload["gates_source"] = ("artifacts/ranker_weights_v3.json — те же веса, что использовал тренировочный "
                               "пайплайн для mode/pair-гейтов; local_hgb берётся из поставки (см. note)")
    payload["local_config"] = {"threshold": CONFIG_V26["local_threshold"],
                               "max_spans": CONFIG_V26["local_max_spans"],
                               "nms_iou": CONFIG_V26["nms_iou"]}
    payload["question_features"] = 15
    payload["source"] = ("v26 question-aware: 37 признаков v11 + 15 вопросных; HGB 250 деревьев, "
                         "depth 4, lr 0.06, leaf 12, обучено на 549 gold-парах кодом tools/question_aware_v26.py")
    payload["val"] = {"span": 0.4248, "token": 0.6338, "pair": 0.5581, "fpr": 0.1538, "auc": 0.7748}

    meta = {key: value for key, value in payload.items() if key not in ("trees", "baseline")}
    models = {"v26": payload, "local": local_model()}
    blob = tree_model.pack(models, meta)
    print(f"размер весов: {len(blob)} байт ({len(blob) / 1024:.1f} КиБ)")

    # паритет после round-trip: float32 в значениях листьев даёт ~1e-7, пороги float64 точные
    meta_back, models_back = tree_model.unpack(blob)
    packed_probs = [1.0 / (1.0 + np.exp(-tree_model.predict(models_back["v26"], [float(v) for v in row])))
                    for row in matrix_val]
    delta_packed = float(np.max(np.abs(np.asarray(packed_probs) - sklearn_prob)))
    print(f"паритет после упаковки: max|Δp| = {delta_packed:.3e}")
    if delta_packed > 1e-6:
        raise SystemExit("упаковка разрушила паритет")

    if args.check:
        return 0
    target = ROOT / args.out
    target.write_bytes(blob)
    print(f"записано: {target} ({target.stat().st_size} байт)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
