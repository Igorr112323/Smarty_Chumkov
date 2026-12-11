"""Synthetic same-stat/membership changes must not survive a warm cache hit."""
import hashlib
import json
from pathlib import Path

import pytest

from spanver import ensemble, model_features, model_runtime, model_score, pair_verifier
from tests.test_model_runtime_cache import artifacts  # authored fake encoder only


def frozen_signature(paths):
    """Deterministic reproduction of a coalesced filesystem timestamp quantum."""
    return tuple((str(Path(path).absolute()), 1, 1, 1, 1, 1) for path in paths)


def test_same_stat_head_rewrite_cannot_reuse_previous_good_predictor(artifacts, monkeypatch):
    directory, path, head, loads, _ = artifacts
    monkeypatch.setattr(model_runtime, 'signature', frozen_signature)
    model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    head['weights_sha256'] = '0'*64
    path.write_text(json.dumps(head))
    with pytest.raises(model_score.HeadInvalid, match='SHA-256 mismatch'):
        model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    assert len(loads) == 1


@pytest.mark.parametrize('mutation', ['model.pt', 'tokenizer.json', 'config.json', 'extra', 'hardlink'])
def test_same_stat_auxiliary_or_membership_change_is_checked_on_every_request(
        artifacts, monkeypatch, tmp_path, mutation):
    directory, path, head, loads, _ = artifacts
    folder = tmp_path/'paired'; folder.mkdir()
    for name in pair_verifier.FILES:
        (folder/name).write_bytes(b'authored fixture bytes')
    head['pair_verifier'] = {
        'schema': pair_verifier.SCHEMA, 'directory': folder.name, 'beta': .1,
        'files_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}}
    path.write_text(json.dumps(head))
    class FakeVerifier:
        def __init__(self, *_): pass
        def apply(self, table, *_): return table, {}
    monkeypatch.setattr(pair_verifier, 'Verifier', FakeVerifier)
    monkeypatch.setattr(model_runtime, 'signature', frozen_signature)
    model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    model_score.verify_model('Другой ответ.', 'Документ.', directory, path)
    assert len(loads) == 1
    if mutation == 'extra':
        (folder/'unexpected.json').write_text('{}')
    elif mutation == 'hardlink':
        (tmp_path/'alias').hardlink_to(folder/'model.pt')
    else:
        target = folder/mutation
        target.write_bytes(b'X'*target.stat().st_size)
    with pytest.raises(model_features.ModelUnavailable, match='SHA|membership|non-aliased'):
        model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    assert len(loads) == 1  # reject before another encoder allocation
