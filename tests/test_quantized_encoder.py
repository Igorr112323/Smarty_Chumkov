"""Small synthetic architecture mechanics only, no pretrained/task-data fitting."""
import json
from pathlib import Path

import pytest

from spanver import quantized_encoder
from tools import provision_encoder_swap


def test_provision_refuses_local_before_network_or_model_io(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(SystemExit) as error:
        provision_encoder_swap.main([])
    assert error.value.code == 2


def test_quantized_marker_is_explicit_and_old_bundle_unaffected(tmp_path):
    assert not quantized_encoder.marked(tmp_path)
    (tmp_path/'config.json').write_text('{}')
    assert not quantized_encoder.marked(tmp_path)
    (tmp_path/'config.json').write_text(json.dumps({'spanver_dynamic_int8': {'schema': quantized_encoder.SCHEMA}}))
    assert quantized_encoder.marked(tmp_path)


def test_synthetic_quantized_bert_safe_reload_and_five_token_channels(tmp_path):
    torch = pytest.importorskip('torch')
    transformers = pytest.importorskip('transformers')
    from spanver import model_features, fast_features
    torch.set_num_threads(1)
    torch.manual_seed(0)
    torch.backends.quantized.engine = 'fbgemm'
    vocab = ['[PAD]','[UNK]','[CLS]','[SEP]','[MASK]','учебный','завод','выпустил','детали','.']
    (tmp_path/'vocab.txt').write_text('\n'.join(vocab)+'\n',encoding='utf-8')
    tokenizer = transformers.BertTokenizerFast(vocab_file=str(tmp_path/'vocab.txt'))
    tokenizer.save_pretrained(tmp_path)
    config = transformers.BertConfig(vocab_size=len(vocab), hidden_size=8, num_hidden_layers=1,
                                    num_attention_heads=2, intermediate_size=16)
    config.spanver_dynamic_int8 = {'schema':quantized_encoder.SCHEMA, 'engine':'fbgemm',
                                  'modules':['Linear'], 'dtype':'qint8', 'source_model':'synthetic'}
    config.to_json_file(tmp_path/'config.json')
    model = transformers.BertModel(config).eval()
    quantized = torch.ao.quantization.quantize_dynamic(model,{torch.nn.Linear},dtype=torch.qint8)
    quantized_encoder.write_state(torch,quantized.state_dict(),tmp_path/quantized_encoder.WEIGHTS)
    assert torch.load(tmp_path/quantized_encoder.WEIGHTS,weights_only=True)['format']==quantized_encoder.STATE_FORMAT
    bundle = quantized_encoder.load(tmp_path)
    first = model_features.answer_token_features(bundle,'Учебный завод выпустил детали.','Учебный завод.')
    second = fast_features.answer_token_features(bundle,'Учебный завод выпустил детали.','Учебный завод.')
    assert first == second and first and all(len(r['values'])==5 for r in first)
    assert bundle['sha'] == model_features.weights_sha(tmp_path)
    old = bundle['sha']
    config.spanver_dynamic_int8['source_model'] = 'different-source'
    config.to_json_file(tmp_path/'config.json')
    assert model_features.weights_sha(tmp_path) != old
