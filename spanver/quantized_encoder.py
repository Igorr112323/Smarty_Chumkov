"""Offline dynamic-int8 BERT loader; primitive/tensor state only, never pickle globals.

The marker, source revision and quantizer settings live in config.json and are
therefore covered by the existing full weights/config/tokenizer bundle SHA.
The five token channels and extraction functions are not changed here.
"""
import json
from pathlib import Path

SCHEMA = 'bert-dynamic-int8-v1'
WEIGHTS = 'pytorch_model.int8.bin'
STATE_FORMAT = 'int8-primitives-v1'


def marked(directory):
    path = Path(directory) / 'config.json'
    if not path.is_file():
        return False
    return bool(json.loads(path.read_text(encoding='utf-8')).get('spanver_dynamic_int8'))


def load(directory):
    from . import model_features
    from transformers import AutoConfig, AutoModel, AutoTokenizer
    path = Path(directory)
    model_features.weights_files(path)  # regular-file/symlink checks BEFORE reads
    config = AutoConfig.from_pretrained(str(path), local_files_only=True)
    marker = getattr(config, 'spanver_dynamic_int8', {})
    if (marker.get('schema') != SCHEMA or marker.get('engine') != 'fbgemm'
            or marker.get('modules') != ['Linear'] or marker.get('dtype') != 'qint8'):
        raise model_features.ModelUnavailable('unsupported quantized encoder schema')
    torch = model_features.runtime()
    torch.set_num_threads(1)
    torch.backends.quantized.engine = 'fbgemm'
    base = AutoModel.from_config(config, attn_implementation='eager').eval()
    model = torch.ao.quantization.quantize_dynamic(base, {torch.nn.Linear}, dtype=torch.qint8).eval()
    state = read_state(torch, path / WEIGHTS)
    model.load_state_dict(state, strict=True)
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True, use_fast=True)

    def encode(segment_text, fragment_text, segment_limit, fragment_limit):
        segment = tokenizer(segment_text, truncation=True, max_length=segment_limit, add_special_tokens=False)['input_ids']
        fragment = tokenizer(fragment_text, truncation=True, max_length=fragment_limit, add_special_tokens=False)['input_ids']
        if not segment or not fragment:
            return None
        sequence = [tokenizer.cls_token_id] + segment + [tokenizer.sep_token_id] + fragment + [tokenizer.sep_token_id]
        return {'ids': sequence, 'doc': (1, len(segment)+1), 'ans': (len(segment)+2, len(sequence)-1)}

    def forward(ids):
        tensor = torch.tensor([ids], dtype=torch.long)
        with torch.inference_mode():
            output = model(input_ids=tensor, attention_mask=torch.ones_like(tensor),
                           output_attentions=True, output_hidden_states=True)
        return output.attentions, output.last_hidden_state[0]

    return {'torch': torch, 'model': model, 'tokenizer': tokenizer, 'config': config,
            'sha': model_features.weights_sha(path), 'kind': 'hf',
            'name': 'bert-base-dynamic-int8:' + marker['source_model'],
            'encoder_id_version': model_features.ENCODER_ID_VERSION,
            'directory': str(path), 'encode': encode, 'forward': forward}


def write_state(torch, state, path):
    """Avoid Torch2.2 weights-only's unsupported qint8 dtype pickle global.

    Store ordinary int8 tensors plus affine scale/zero-point, not quantized
    tensor/dtype objects. Reconstruction is exact, with a closed whitelist.
    NEVER fall back to weights_only=False or allow arbitrary pickle globals.
    """
    def pack(value):
        if isinstance(value, torch.Tensor):
            if not value.is_quantized:
                return value.detach().cpu()
            if value.qscheme() not in (torch.per_tensor_affine, torch.per_tensor_symmetric):
                raise ValueError('only exact per-tensor affine qint8 is supported')
            return {'kind':'qweight', 'integers':value.int_repr().cpu(),
                    'scale':value.q_scale(), 'zero_point':value.q_zero_point()}
        if isinstance(value, torch.dtype):
            if value != torch.qint8: raise ValueError('unsupported quantized dtype')
            return {'kind':'qdtype', 'name':'qint8'}
        if isinstance(value, tuple):return {'kind':'tuple', 'items':[pack(v) for v in value]}
        if isinstance(value, list):return [pack(v) for v in value]
        if isinstance(value, dict):return {k:pack(v) for k,v in value.items()}
        if value is None or isinstance(value,(str,int,float,bool)):return value
        raise TypeError('unsupported quantized state type: '+type(value).__name__)
    payload = {'format':STATE_FORMAT, 'state':{k:pack(v) for k,v in state.items()},
               'metadata':dict(getattr(state,'_metadata',{}))}
    torch.save(payload, path)


def read_state(torch, path):
    from collections import OrderedDict
    payload = torch.load(path, map_location='cpu', weights_only=True)
    if payload.get('format') != STATE_FORMAT:raise ValueError('invalid int8 primitive state format')
    def unpack(value):
        if isinstance(value,dict) and value.get('kind') == 'qweight':
            if value['integers'].dtype != torch.int8:raise ValueError('qweight requires signed int8 storage')
            return torch._make_per_tensor_quantized_tensor(value['integers'],value['scale'],value['zero_point'])
        if isinstance(value,dict) and value.get('kind') == 'qdtype':
            if value['name']!='qint8':raise ValueError('unsupported quantized dtype')
            return torch.qint8
        if isinstance(value,dict) and value.get('kind') == 'tuple':return tuple(unpack(v) for v in value['items'])
        if isinstance(value,list):return [unpack(v) for v in value]
        if isinstance(value,dict):return {k:unpack(v) for k,v in value.items()}
        return value
    state = OrderedDict((k,unpack(v)) for k,v in payload['state'].items())
    state._metadata = payload['metadata']
    return state
