"""Рантайм ранжировщика v32/v33 на чистом Python.

Формат весов: JSON вида ``{"v32": {"model": {...}, "config": {...}}}``,
где ``model`` — экспорт HistGradientBoostingClassifier (baseline + деревья).
Тот же экспорт читает `spanver/tree_model.py` для v26, поэтому логика
обхода дерева не дублируется.
"""

import json
from pathlib import Path

V32_FILE = "ranker_weights_v32.json"
V33_FILE = "ranker_weights_v33.json"

_CACHE = {}


def available(path=None):
    target = Path(path) if path else Path(__file__).resolve().with_name(V32_FILE)
    return target.is_file()


def load(path=None):
    """Загружает веса v32 (или v33, если v32 нет). Возвращает None, если нет файла."""
    key = str(path or V32_FILE)
    if key in _CACHE:
        return _CACHE[key]
    candidates = [Path(path)] if path else [
        Path(__file__).resolve().with_name(V32_FILE),
        Path(__file__).resolve().with_name(V33_FILE),
    ]
    for target in candidates:
        if not target.is_file():
            continue
        data = json.loads(target.read_text(encoding="utf-8"))
        for name in ("v32", "v33"):
            if name in data:
                payload = data[name]
                payload["_source"] = str(target)
                _CACHE[key] = payload
                return payload
    _CACHE[key] = None
    return None


def reset():
    _CACHE.clear()
