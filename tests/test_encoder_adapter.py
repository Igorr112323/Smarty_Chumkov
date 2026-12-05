"""Synthetic exported-adapter tests; no local fitting or corpus access."""
import math
from pathlib import Path

import pytest
from spanver import encoder_adapter
from tools import train_encoder_adapter


def test_neural_adapter_export_math_uses_scaling_relu_and_sigmoid():
    payload = {'schema': encoder_adapter.SCHEMA, 'input_width': 2, 'mean': [1., 1.], 'scale': [2., 1.],
               'layers': [{'weights': [[1., -2.], [3., 4.]], 'bias': [0., .5]},
                          {'weights': [[2.], [-1.]], 'bias': [-.5]}]}
    assert encoder_adapter.probability([3., 1.], payload) == pytest.approx(1/(1+math.exp(-1.5)))
    with pytest.raises(ValueError, match='schema/width'):
        encoder_adapter.probability([3.], payload)


def test_adapter_fit_and_repeat_refuse_local_before_any_matrix_or_registry_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(train_encoder_adapter, 'fit', lambda *_: pytest.fail('local fit must be refused'))
    monkeypatch.setattr(train_encoder_adapter, 'load_registry', lambda *a, **k: pytest.fail('local data must not open'))
    for args in ([], ['--repeat', 'not-read.npz']):
        with pytest.raises(SystemExit) as error:
            train_encoder_adapter.main(args)
        assert error.value.code == 2


def test_adapter_trainer_and_decoder_selector_cannot_open_blind_suite():
    root = Path(__file__).resolve().parent.parent
    for name in ('train_encoder_adapter.py', 'select_multispan.py'):
        source = (root/'tools'/name).read_text()
        assert 'semantic_acceptance.json' not in source
        assert 'held351' not in source
        assert 'load_registry(' in source


def test_pooled_encoder_interaction_features_have_explicit_mean_difference_product():
    torch = pytest.importorskip('torch')
    def forward(_ids):
        return [], torch.tensor([[0.,0.], [2.,0.], [4.,0.], [0.,0.], [0.,2.], [0.,4.], [0.,0.]])
    bundle = {'torch': torch, 'encode': lambda *_: {'ids': [1]*7, 'doc': (1,3), 'ans': (4,6)}, 'forward': forward}
    vector = encoder_adapter.representation(bundle, 'учебный фрагмент', ['учебный документ'], [{'учебн'}])
    assert vector == [0.,3.,3.,0.,3.,3.,0.,0.]
