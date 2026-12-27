"""Компактный бинарный формат деревьев v26 и чистый Python-инференс.

Зачем бинарный формат: пакет собирается `ZIP_STORED` и упирается в лимит 600 КиБ
(`tools/build_package.py`, LIMIT_BYTES = 614400). Текстовый JSON с 250 деревьями весит 260 КиБ и
не влезает; сжатые массивы — 64 КиБ. Формат без зависимостей: struct + json + zlib из stdlib,
рантайм распаковывает его при первом обращении.

Раскладка (`MAGIC` + u32 длина заголовка + заголовок + секции):

```
MAGIC  b"SV26\\x01"
u32    длина JSON-заголовка
JSON   {"models": {имя: {"baseline": float, "n_features": int, "trees": int}}, "meta": {...}}
секции по порядку из заголовка:
  на каждое дерево: u32 n, int16 f[n], int16 l[n], int16 r[n], float64 t[n], float32 v[n]
```

Порог `t` хранится в float64 без округления: условие `x <= t` решает, куда идти, и округление
порога меняет лист (проверено: round(6) в экспорте давал max|Δp| 5.4e-02). Значение листа `v` —
float32: оно только складывается в логит, ошибка на дерево ~1e-7.
"""

import json
import struct
import zlib

MAGIC = b"SV26\x01"


def pack(models, meta=None):
    """models: {имя: {"baseline": float, "n_features": int, "trees": [ {f,l,r,t,v} ]}} -> bytes."""
    header = {"meta": meta or {}, "models": {}}
    for name, model in models.items():
        header["models"][name] = {
            "baseline": float(model["baseline"]),
            "n_features": int(model.get("n_features", 0)),
            "trees": len(model["trees"]),
        }
    blob = json.dumps(header, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    parts = [MAGIC, struct.pack("<I", len(blob)), blob]
    for name in sorted(models):
        for tree in models[name]["trees"]:
            features = list(tree["f"])
            left = list(tree["l"])
            right = list(tree["r"])
            thresholds = list(tree["t"])
            values = list(tree["v"])
            count = len(features)
            parts.append(struct.pack("<I", count))
            parts.append(struct.pack("<%dh" % count, *features))
            parts.append(struct.pack("<%dh" % count, *left))
            parts.append(struct.pack("<%dh" % count, *right))
            parts.append(struct.pack("<%dd" % count, *thresholds))
            parts.append(struct.pack("<%df" % count, *values))
    return zlib.compress(b"".join(parts), 9)


def unpack(data):
    """bytes -> (meta, models); trees предстают списками (f, l, r, t, v) на дерево."""
    raw = zlib.decompress(data)
    if not raw.startswith(MAGIC):
        raise ValueError("tree_model: не тот файл весов")
    offset = len(MAGIC)
    (size,) = struct.unpack_from("<I", raw, offset)
    offset += 4
    header = json.loads(raw[offset:offset + size].decode("utf-8"))
    offset += size
    models = {}
    for name in sorted(header["models"]):
        info = header["models"][name]
        trees = []
        for _ in range(info["trees"]):
            (count,) = struct.unpack_from("<I", raw, offset)
            offset += 4
            features = list(struct.unpack_from("<%dh" % count, raw, offset))
            offset += 2 * count
            left = list(struct.unpack_from("<%dh" % count, raw, offset))
            offset += 2 * count
            right = list(struct.unpack_from("<%dh" % count, raw, offset))
            offset += 2 * count
            thresholds = list(struct.unpack_from("<%dd" % count, raw, offset))
            offset += 8 * count
            values = list(struct.unpack_from("<%df" % count, raw, offset))
            offset += 4 * count
            trees.append((features, left, right, thresholds, values))
        models[name] = {"baseline": info["baseline"], "n_features": info["n_features"], "trees": trees}
    return header.get("meta", {}), models


def predict(model, features):
    """Сырой логит: baseline + листья деревьев. Лист помечен left == -1."""
    total = model["baseline"]
    for tree in model["trees"]:
        index_features, left, right, thresholds, values = tree
        node = 0
        while left[node] != -1:
            node = left[node] if features[index_features[node]] <= thresholds[node] else right[node]
        total += values[node]
    return total
