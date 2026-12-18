"""Artifact cache invalidation and no user-response cache; no real model/fit."""
import json
from pathlib import Path

import pytest
from tools.windows_test_support import make_test_link
from spanver import ensemble, fast_features, model_features, model_runtime, model_score


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    model_runtime.clear()
    directory = tmp_path/'encoder'; directory.mkdir()
    (directory/'config.json').write_text('{}')
    (directory/'model.safetensors').write_bytes(b'synthetic tensors not allocated')
    (directory/'vocab.txt').write_text('synthetic tokenizer')
    root = Path(ensemble.__file__).parent
    head = {'schema': ensemble.SCHEMA, 'feature_schema_version': model_features.FEATURE_SCHEMA_VERSION,
            'features': list(ensemble.FEATURE_NAMES), 'lexical_sha256': ensemble.file_sha(root/'ranker_weights.json'),
            'precision_sha256': ensemble.file_sha(root/'precision_config.json'),
            'weights_sha256': model_features.weights_sha(directory),
            'policy': {'alpha': .1, 'margin': .01, 'thresholds': dict.fromkeys(ensemble.FAMILIES, .5),
                       'gate': 0., 'max_spans': 1, 'secondary_threshold': 1., 'nms_iou': .1}}
    path = tmp_path/'head.json'; path.write_text(json.dumps(head))
    loads, inputs = [], []
    def load(weights):
        loads.append(str(weights))
        return {'sha': model_features.weights_sha(weights)}
    def table(bundle, answer, document):
        inputs.append((answer, document))
        return {'rows': [], 'gate_probability': 0.}, []
    monkeypatch.setattr(model_features, 'load_model', load)
    monkeypatch.setattr(fast_features, 'feature_table', table)
    monkeypatch.setattr(ensemble.precision, 'apply', lambda table, *_: table)
    yield directory, path, head, loads, inputs
    model_runtime.clear()


def test_warm_runtime_reuses_artifacts_but_evaluates_each_user_pair(artifacts):
    directory, path, _, loads, inputs = artifacts
    for answer in ('Первый учебный ответ.', 'Другой учебный ответ.', 'Первый учебный ответ.'):
        assert model_score.verify_model(answer, 'Учебный документ.', directory, path)['spans'] == []
    assert len(loads) == 1
    assert [a for a, _ in inputs] == ['Первый учебный ответ.', 'Другой учебный ответ.', 'Первый учебный ответ.']


@pytest.mark.parametrize('name', ['vocab.txt', 'config.json', 'model.safetensors', 'added_tokens.json'])
def test_warm_cache_does_not_hide_changed_encoder_or_new_tokenizer_asset(artifacts, name):
    directory, path, _, loads, _ = artifacts
    model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    (directory/name).write_text('changed or added asset')
    with pytest.raises(model_score.HeadInvalid, match='SHA-256 mismatch'):
        model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    assert len(loads) == 1  # reject BEFORE allocating incompatible weights


def test_changed_head_is_revalidated_and_cannot_reuse_a_good_previous_head(artifacts):
    directory, path, head, loads, _ = artifacts
    model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    head['weights_sha256'] = '0'*64
    path.write_text(json.dumps(head))
    with pytest.raises(model_score.HeadInvalid, match='SHA-256 mismatch'):
        model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    assert len(loads) == 1


def test_same_path_atomic_replacement_invalidates_warm_cache(artifacts, tmp_path):
    directory, path, head, loads, _ = artifacts
    model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    other = tmp_path/'new-head.json'
    other.write_text(json.dumps(dict(head, weights_sha256='0'*64)))
    other.replace(path)
    with pytest.raises(model_score.HeadInvalid, match='SHA-256 mismatch'):
        model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    assert len(loads) == 1


def test_symlink_invalidates_warm_cache(artifacts, tmp_path, make_test_link):
    directory, path, head, loads, _ = artifacts
    model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    original = tmp_path/'source.json'
    original.write_text(json.dumps(head))
    path.unlink()
    make_test_link(path, original)
    with pytest.raises(model_score.HeadInvalid, match='symlink'):
        model_score.verify_model('Учебный ответ.', 'Документ.', directory, path)
    assert len(loads) == 1


def test_hf_mask_guard_is_instance_local_preserves_no_mask_warning_and_inference_math():
    from contextlib import contextmanager
    events=[]
    class Torch:
        @staticmethod
        @contextmanager
        def inference_mode():
            events.append('inference')
            yield
    class Model:
        training=False
        def warn_if_padding_and_no_attention_mask(self, ids, mask):
            events.append(('original_warning',mask))
    original=Model();other=Model()
    def forward(ids):
        original.warn_if_padding_and_no_attention_mask(ids,[1]*len(ids))
        return tuple(2*i+1 for i in ids)
    bundle={'model':original,'torch':Torch,'kind':'hf','forward':forward}
    prepared=model_runtime.prepare_frozen_hf(bundle)
    assert prepared['forward']([1,2,3])==(3,5,7)
    assert events==['inference']  # skip only the explicitly inapplicable warning
    other.warn_if_padding_and_no_attention_mask([1],[1])
    original.warn_if_padding_and_no_attention_mask([1],None)
    assert events==['inference',('original_warning',[1]),('original_warning',None)]
    assert Model.warn_if_padding_and_no_attention_mask.__name__=='warn_if_padding_and_no_attention_mask'


def test_hf_inference_setup_refuses_training_mode_and_keeps_non_hf_path():
    class Training:
        training=True
    bundle={'model':Training(),'kind':'hf'}
    with pytest.raises(model_features.ModelUnavailable,match='eval'):
        model_runtime.prepare_frozen_hf(bundle)
    for other in ({'sha':'synthetic'}, {'kind':'local','model':Training()}):
        assert model_runtime.prepare_frozen_hf(other) is other
