"""Serialization guards/adapter mechanics only; no real weights or timings."""
import hashlib
import json
from pathlib import Path
import pytest
from spanver import compiled_encoder, model_features
from tools import compare_compiled_runtime


def bundle(tmp_path):
    folder=tmp_path/'compiled';folder.mkdir()
    (folder/'pytorch_model.bin').write_bytes(b'trusted CI artifact placeholder')
    (folder/'tokenizer.json').write_text('{}')
    marker={'schema':compiled_encoder.SCHEMA,'feature_schema_version':model_features.FEATURE_SCHEMA_VERSION,
        'weight_file':'pytorch_model.bin','tokenizer_file':'tokenizer.json','strategy':'traced','optimized_execution':False,
        'weight_sha256':hashlib.sha256((folder/'pytorch_model.bin').read_bytes()).hexdigest(),
        'tokenizer_sha256':hashlib.sha256((folder/'tokenizer.json').read_bytes()).hexdigest(),
        'source_encoder_sha256':'0'*64,'cls_token_id':2,'sep_token_id':3,'torch_version':'pinned-fixture-only'}
    (folder/'config.json').write_text(json.dumps({'model_type':'bert',compiled_encoder.MARKER:marker}))
    return folder,marker


def test_marker_is_explicit_and_component_corruption_fails_before_torch(tmp_path):
    folder,marker=bundle(tmp_path)
    assert compiled_encoder.marked(folder)
    assert compiled_encoder.metadata(folder)==marker
    (folder/'pytorch_model.bin').write_bytes(b'changed code')
    with pytest.raises(model_features.ModelUnavailable,match='SHA mismatch'):
        compiled_encoder.metadata(folder)


def test_compiled_code_and_tokenizer_are_covered_by_existing_bundle_sha(tmp_path):
    folder,_=bundle(tmp_path)
    first=model_features.weights_sha(folder)
    (folder/'tokenizer.json').write_text('{"changed":true}')
    assert model_features.weights_sha(folder)!=first
    with pytest.raises(model_features.ModelUnavailable,match='tokenizer.json'):
        compiled_encoder.metadata(folder)


def test_unknown_compiled_format_cannot_fall_back_to_hf_or_pickle(tmp_path):
    folder,marker=bundle(tmp_path);marker['schema']='untrusted-format'
    (folder/'config.json').write_text(json.dumps({'model_type':'bert',compiled_encoder.MARKER:marker}))
    assert compiled_encoder.marked(folder)
    with pytest.raises(model_features.ModelUnavailable,match='unknown compiled'):
        compiled_encoder.metadata(folder)


def test_missing_torch_version_is_rejected_before_import_or_code_load(tmp_path):
    folder,marker=bundle(tmp_path);del marker['torch_version']
    (folder/'config.json').write_text(json.dumps({'model_type':'bert',compiled_encoder.MARKER:marker}))
    with pytest.raises(model_features.ModelUnavailable,match='explicit exact Torch version'):
        compiled_encoder.metadata(folder)


def test_direct_tokenizer_uses_separate_fixed_full_and_document_backends():
    instances=[]
    class Engine:
        @classmethod
        def from_file(cls,path):
            item=cls();instances.append(item);return item
        def no_padding(self):self.padding=False
        def no_truncation(self):self.limit=None
        def enable_truncation(self,max_length):self.limit=max_length
        def encode(self,text,add_special_tokens):
            assert add_special_tokens is False
            class Encoded:
                ids=[7,8];offsets=[(0,1),(1,2)]
            return Encoded()
    adapter=compiled_encoder.Tokenizer('never-opened',{'cls_token_id':2,'sep_token_id':3},engine=Engine)
    assert instances[0].limit is None
    assert instances[1].limit==model_features.SEGMENT_TOKENS
    assert adapter('ab',return_offsets_mapping=True)=={'input_ids':[7,8],'offset_mapping':[(0,1),(1,2)]}
    assert adapter('ab',truncation=True,max_length=256)=={'input_ids':[7,8]}
    assert instances[0].limit is None
    with pytest.raises(model_features.ModelUnavailable):adapter('ab',add_special_tokens=True)
    with pytest.raises(model_features.ModelUnavailable):adapter('ab',truncation=True,max_length=13)


@pytest.mark.parametrize('protected',[False,True])
def test_compiled_experiment_refuses_before_export_or_registry(monkeypatch,protected):
    monkeypatch.setenv('GITHUB_ACTIONS','true' if protected else 'false')
    if protected:monkeypatch.setenv('SPANVER_ACCEPTANCE','1')
    else:monkeypatch.delenv('SPANVER_ACCEPTANCE',raising=False)
    monkeypatch.setattr(compare_compiled_runtime,'export',lambda *a:pytest.fail('forbidden export'))
    monkeypatch.setattr(compare_compiled_runtime,'load_registry',lambda *a,**k:pytest.fail('forbidden IO'))
    with pytest.raises(SystemExit) as error:compare_compiled_runtime.main([])
    assert error.value.code==2


@pytest.mark.parametrize('flags', [['unknown'], ['specialized-forests', 'specialized-forests'], 'equal-length-batches', [1]])
def test_compiled_accelerators_require_known_unique_explicit_flags(tmp_path, flags):
    folder, marker = bundle(tmp_path)
    marker['exact_accelerators'] = flags
    (folder/'config.json').write_text(json.dumps({'model_type':'bert', compiled_encoder.MARKER:marker}))
    with pytest.raises(model_features.ModelUnavailable, match='accelerator'):
        compiled_encoder.metadata(folder)


def test_known_accelerators_are_explicitly_bound_by_config_and_bundle_sha(tmp_path):
    folder, marker = bundle(tmp_path); before = model_features.weights_sha(folder)
    marker['exact_accelerators'] = ['specialized-forests', 'equal-length-batches']
    (folder/'config.json').write_text(json.dumps({'model_type':'bert', compiled_encoder.MARKER:marker}))
    assert compiled_encoder.metadata(folder) == marker
    assert model_features.weights_sha(folder) != before
