"""Bounded reuse of verified immutable model artifacts, NEVER of user text.

Every call rechecks bundle membership, symlinks and regular-file stat identity.
Small head bytes and optional paired-component bytes are checked every time.
A changed/new/replaced tokenizer, weight, head or component invalidates reuse
and triggers the original full content-SHA validation before allocating a
model. Concurrent hostile file replacement remains outside the artifact trust
model; deployed artifact directories must be immutable.
"""
from functools import lru_cache
import hashlib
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


@lru_cache(maxsize=2)
def _paired_dependencies(head_path, _identity):
    """Artifact metadata only; parse once per changed head, never cache text."""
    from .model_score import load_head
    payload=load_head(head_path)
    return payload.get('pair_verifier')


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
    head_identity=signature([Path(head_path)])
    # Small head metadata can be rewritten within a filesystem timestamp
    # quantum. Bind its bytes as well as stat identity on EVERY request.
    head_digest=hashlib.sha256(Path(head_path).read_bytes()).hexdigest()
    head_identity=(head_identity,head_digest)
    specification=_paired_dependencies(str(Path(head_path).absolute()),head_identity)
    if specification is not None:
        # Validate directory membership and content on EVERY call, including
        # same-stat rewrites; cached metadata must never bypass auxiliary SHA.
        from .pair_verifier import verify_files
        files += verify_files(head_path,specification)
    identity = (signature(files),head_digest)
    return _load(str(Path(weights).absolute()), str(Path(head_path).absolute()), identity)


def prepare_frozen_hf(bundle):
    """Exact inference-only runtime setup, without patching global HF/Torch.

    HF4.44's padding WARNING checks torch._dynamo before noticing that our
    explicit attention_mask makes that warning inapplicable. Short-circuit
    only the mask-present no-op on this frozen instance; keep the full original
    diagnostic if called without a mask. Model tensors/forward math unchanged.
    """
    model = bundle.get('model')
    if bundle.get('kind') != 'hf' or model is None:
        return bundle
    if model.training:
        raise model_features.ModelUnavailable('runtime optimization requires a frozen eval encoder')
    warning = getattr(model, 'warn_if_padding_and_no_attention_mask', None)
    if callable(warning):
        def mask_present_no_warning(input_ids, attention_mask):
            if attention_mask is not None:
                return None
            return warning(input_ids, attention_mask)
        model.warn_if_padding_and_no_attention_mask = mask_present_no_warning
    forward, torch = bundle['forward'], bundle['torch']
    def infer(ids):
        with torch.inference_mode():
            return forward(ids)
    return dict(bundle, forward=infer)


def load_bundle(weights):
    """Dispatch SHA-covered experimental formats; the original HF path is unchanged."""
    model_features.weights_files(weights)
    from . import compiled_encoder
    if compiled_encoder.marked(weights):
        return compiled_encoder.load(weights)
    from . import quantized_encoder
    if quantized_encoder.marked(weights):
        return prepare_frozen_hf(quantized_encoder.load(weights))
    return prepare_frozen_hf(model_features.load_model(weights))


def clear():
    _load.cache_clear()
    _paired_dependencies.cache_clear()
