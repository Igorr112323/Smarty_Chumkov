from pathlib import Path

from .packed import load_json

SPLITS_FILE = Path(__file__).with_name("splits.json")


def load_splits(path=None):
    target = Path(path) if path else SPLITS_FILE
    return load_json(target)


def split_ids(name, path=None):
    data = load_splits(path)
    if name not in data:
        raise KeyError(f"нет сплита {name}")
    return list(data[name])


def ordered_pairs(pairs, ids):
    by_id = {}
    for pair in pairs:
        by_id[pair.get("pair_id")] = pair
    return [by_id[pair_id] for pair_id in ids if pair_id in by_id]


def canonical_assignment(path=None):
    try:
        data = load_splits(path)
    except (OSError, ValueError, KeyError):
        return {}
    mapping = {}
    for name in ("test", "val", "train"):
        for pair_id in data.get(name, []):
            mapping[pair_id] = name
    return mapping
