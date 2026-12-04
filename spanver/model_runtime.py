"""Bounded reuse of verified immutable model artifacts, NEVER of user text.

Every call rechecks bundle membership, symlinks and regular-file stat identity.
A changed/new/replaced tokenizer, weight, head or component invalidates reuse
and triggers the original full content-SHA validation before allocating a
model. Concurrent hostile file replacement remains outside the artifact trust
model; deployed artifact directories must be immutable.
"""
from functools import lru_cache
from pathlib import Path

from . import model_features


def signature(paths):
    from .model_score import HeadInvalid, HeadMissing
    result = []
    for path in paths:
        path = Path(path).absolute()
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise HeadInvalid('inference artifact/parents must not be symlinks')
        if not path.is_file():
            raise HeadMissing('inference artifact missing: ' + str(path))
        stat = path.stat()
        result.append((str(path), stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns))
    return tuple(result)


@lru_cache(maxsize=2)
def _load(weights, head_path, _identity):
    from .model_score import load_head
    pack = load_head(head_path)
    if 'ensemble_head' not in pack:
        return None  # historical schemas keep their original fail-closed path
    from .ensemble import Predictor
    return Predictor(weights, head_path)


def ensemble_predictor(weights, head_path):
    from . import share_calibration
    files = model_features.weights_files(weights)
    if not Path(head_path).is_file():
        # Keep the established controlled CLI error for a missing/broken head.
        from .model_score import load_head
        load_head(head_path)
    root = Path(__file__).parent
    files += [Path(head_path), root/'ranker_weights.json', root/'precision_config.json']
    if share_calibration.FILE.exists() or share_calibration.FILE.is_symlink():
        files.append(share_calibration.FILE)
    identity = signature(files)
    return _load(str(Path(weights).absolute()), str(Path(head_path).absolute()), identity)


def load_bundle(weights):
    """Dispatch only an explicitly SHA-covered int8 marker; old path unchanged."""
    model_features.weights_files(weights)
    from . import quantized_encoder
    if quantized_encoder.marked(weights):
        return quantized_encoder.load(weights)
    return model_features.load_model(weights)


def clear():
    _load.cache_clear()
