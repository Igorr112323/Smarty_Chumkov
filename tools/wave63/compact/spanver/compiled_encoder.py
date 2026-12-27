"""SHA-bound, CI-exported TorchScript of the SAME frozen encoder.

Only trusted, head-bound CI artifacts are supported. This is not a sandbox for
arbitrary untrusted TorchScript programs. No torch.load/pickle fallback and no
Transformers/AutoModel import on this path. All config/tokenizer/compiled bytes
are covered by the existing encoder-bundle-v1 identity and cache invalidation.
"""
import hashlib
import json
from pathlib import Path

from . import model_features

MARKER = 'spanver_compiled_runtime'
SCHEMA = 'spanver-torchscript-token-five-v1'
WEIGHTS = 'pytorch_model.bin'
ACCELERATORS = {'specialized-forests', 'equal-length-batches'}


def marked(directory):
    path = Path(directory)/'config.json'
    if not path.is_file():
        return False
    try:
        return MARKER in json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, TypeError, OSError):
        return False  # Original loader retains its established fail-closed error.


def metadata(directory):
    files = model_features.weights_files(directory)  # regular files/parents, no symlinks
    folder = Path(directory)
    try:
        config = json.loads((folder/'config.json').read_text(encoding='utf-8'))
        marker = config[MARKER]
        if (config.get('model_type') != 'bert' or marker['schema'] != SCHEMA
                or marker['feature_schema_version'] != model_features.FEATURE_SCHEMA_VERSION
                or marker['weight_file'] != WEIGHTS or marker['tokenizer_file'] != 'tokenizer.json'
                or marker['strategy'] not in ('traced','frozen') or marker['optimized_execution'] is not False):
            raise ValueError('unknown compiled encoder format or execution semantics')
        accelerators=marker.get('exact_accelerators', [])
        if not isinstance(accelerators,list) or any(not isinstance(a,str) for a in accelerators) or len(set(accelerators))!=len(accelerators) or set(accelerators)-ACCELERATORS:
            raise ValueError('unknown/duplicate compiled exact accelerator')
        for key in ('weight_sha256','tokenizer_sha256','source_encoder_sha256'):
            value=marker[key]
            if not isinstance(value,str) or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):
                raise ValueError('invalid compiled artifact digest')
        if {p.name for p in files if p.suffix in ('.bin','.safetensors')} != {WEIGHTS}:
            raise ValueError('compiled bundle must have exactly one explicit weight archive')
        for name,key in ((WEIGHTS,'weight_sha256'),('tokenizer.json','tokenizer_sha256')):
            digest=hashlib.sha256()
            with (folder/name).open('rb') as handle:
                for block in iter(lambda:handle.read(1024*1024),b''):digest.update(block)
            if digest.hexdigest()!=marker[key]:raise ValueError('compiled artifact SHA mismatch: '+name)
        if not isinstance(marker.get('torch_version'),str) or not marker['torch_version']:
            raise ValueError('compiled artifact requires an explicit exact Torch version')
        if any(type(marker[k]) is not int or marker[k] < 0 for k in ('cls_token_id','sep_token_id')):
            raise ValueError('compiled tokenizer special ids must be nonnegative integers')
        return marker
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise model_features.ModelUnavailable('invalid compiled encoder: '+str(error)) from error


class Tokenizer:
    """Same serialized tokenizers backend, without the heavy HF Python wrapper.

    Separate immutable backend instances prevent per-call truncation settings
    from leaking between answer and document tokenization. No user-text cache.
    """
    def __init__(self, path, marker, engine=None):
        if engine is None:
            from tokenizers import Tokenizer as Engine
            engine=Engine
        self.full=engine.from_file(str(path));self.full.no_padding();self.full.no_truncation()
        self.document=engine.from_file(str(path));self.document.no_padding()
        self.document.enable_truncation(max_length=model_features.SEGMENT_TOKENS)
        self.cls_token_id,self.sep_token_id=marker['cls_token_id'],marker['sep_token_id']

    def __call__(self, text, *, add_special_tokens=False, return_offsets_mapping=False,
                 truncation=False, max_length=None):
        if add_special_tokens:
            raise model_features.ModelUnavailable('compiled extractor adds its own exact special tokens')
        if truncation and max_length != model_features.SEGMENT_TOKENS:
            raise model_features.ModelUnavailable('unexpected compiled document token budget')
        encoded=(self.document if truncation else self.full).encode(text,add_special_tokens=False)
        result={'input_ids':encoded.ids}
        if return_offsets_mapping:result['offset_mapping']=encoded.offsets
        return result


def load(directory):
    marker=metadata(directory)  # check all declared component hashes before code allocation
    folder=Path(directory)
    import torch
    tokenizer=Tokenizer(folder/'tokenizer.json',marker)
    if torch.__version__ != marker['torch_version']:
        raise model_features.ModelUnavailable('compiled encoder requires its exact CI Torch version')
    try:
        model=torch.jit.load(str(folder/WEIGHTS),map_location='cpu')
        model.eval()
    except (RuntimeError, ValueError, OSError) as error:
        raise model_features.ModelUnavailable('compiled encoder cannot be loaded') from error

    def forward(ids):
        tensor=torch.tensor([ids],dtype=torch.long)
        # Public scoped execution context, not a Torch/HF monkeypatch or a
        # hidden warmup. Avoid first-request graph reoptimization; retain the
        # exact exported aten operations and all attention/hidden computation.
        with torch.inference_mode(),torch.jit.optimized_execution(False):
            hidden,attentions,_pooler=model(tensor)
        return attentions,hidden[0]

    def forward_batch(items):
        if not items or len(items)>8 or len({len(ids) for ids in items})!=1:
            raise model_features.ModelUnavailable('exact batch requires1to8same-length unpadded joint inputs')
        tensor=torch.tensor([list(ids) for ids in items],dtype=torch.long)
        with torch.inference_mode(),torch.jit.optimized_execution(False):
            hidden,attentions,_pooler=model(tensor)
        return [([layer[i:i+1] for layer in attentions],hidden[i]) for i in range(len(items))]

    return {'kind':'compiled','model':model,'torch':torch,'tokenizer':tokenizer,
            **({'forward_batch':forward_batch} if 'equal-length-batches' in marker.get('exact_accelerators',[]) else {}),
            'forward':forward,'sha':model_features.weights_sha(directory),
            'encoder_id_version':model_features.ENCODER_ID_VERSION,
            'source_encoder_sha256':marker['source_encoder_sha256'],
            'compiled_marker':marker,'directory':str(directory)}
