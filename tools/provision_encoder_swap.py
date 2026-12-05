"""CI provisioning ONLY: immutable pretrained ruBERT-base, dynamic int8, no task fit.

Resolve the upstream revision once BEFORE any task data/metric access, retain
that revision and every source SHA. A later comparison must reuse these exact
artifact bytes; network is forbidden at feature/training/inference time.
"""
import argparse
import json
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from spanver import model_features, quantized_encoder

MODEL = 'DeepPavlov/rubert-base-cased'
BUDGET = 530_000_000


def run(a):
    import torch
    from huggingface_hub import HfApi, snapshot_download
    from transformers import AutoModel, AutoTokenizer
    torch.set_num_threads(1)
    torch.manual_seed(0)
    torch.use_deterministic_algorithms(True)
    torch.backends.quantized.engine = 'fbgemm'
    info = HfApi().model_info(MODEL, revision=a.revision)
    revision = info.sha
    if not revision or len(revision) != 40:
        raise ValueError('immutable upstream commit is required')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    report = {'provenance': provenance(), 'scope': 'pretrained encoder provisioning only; NO task data or metrics',
              'source_model': MODEL, 'source_revision': revision, 'requested_revision': a.revision,
              'upstream_url': f'https://huggingface.co/{MODEL}/tree/{revision}',
              'license_metadata': (info.cardData.to_dict() if hasattr(info.cardData, 'to_dict') else {}).get('license'),
              'budget_bytes': BUDGET, 'all_pass': False}
    write_json(out / 'encoder-provision.json', report)
    source = Path(snapshot_download(MODEL, revision=revision, local_dir=str(out/'source'),
                    allow_patterns=['config.json', 'pytorch_model.bin', 'tokenizer.json', 'tokenizer_config.json',
                                    'special_tokens_map.json', 'vocab.txt', 'README.md']))
    report['source_files_sha256'] = {p.name: sha256(p) for p in source.iterdir() if p.is_file()}
    write_json(out/'encoder-provision.json', report)
    tokenizer = AutoTokenizer.from_pretrained(str(source), local_files_only=True, use_fast=True)
    model = AutoModel.from_pretrained(str(source), local_files_only=True, attn_implementation='eager').eval()
    for parameter in model.parameters(): parameter.requires_grad_(False)
    report['parameters'] = sum(p.numel() for p in model.parameters())
    report['architecture'] = {'hidden': model.config.hidden_size, 'layers': model.config.num_hidden_layers,
                              'heads': model.config.num_attention_heads, 'vocab': model.config.vocab_size}
    quantized = torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8).eval()
    bundle = out/'bundle'; bundle.mkdir(exist_ok=True)
    marker = {'schema': quantized_encoder.SCHEMA, 'engine': 'fbgemm', 'dtype': 'qint8', 'modules': ['Linear'],
              'source_model': MODEL, 'source_revision': revision, 'torch_version': torch.__version__,
              'source_weights_sha256': sha256(source/'pytorch_model.bin')}
    model.config.spanver_dynamic_int8 = marker
    model.config.to_json_file(bundle/'config.json')
    tokenizer.save_pretrained(str(bundle))
    quantized_encoder.write_state(torch, quantized.state_dict(), bundle/quantized_encoder.WEIGHTS)
    report['quantization'] = marker
    report['files_sha256'] = {p.name: sha256(p) for p in bundle.iterdir() if p.is_file()}
    report['weights_bytes'] = (bundle/quantized_encoder.WEIGHTS).stat().st_size
    report['bundle_bytes'] = sum(p.stat().st_size for p in bundle.iterdir() if p.is_file())
    report['weights_sha256'] = model_features.weights_sha(bundle)
    write_json(out/'encoder-provision.json', report)
    # Actual safe offline reload and all five token channels, not a file-size claim.
    del quantized, model
    loaded = quantized_encoder.load(bundle)
    rows = model_features.answer_token_features(loaded, 'Учебный завод выпустил 84 детали.', 'Учебный завод выпустил 48 деталей.')
    report['offline_safe_reload'] = bool(rows) and all(len(r['values']) == 5 for r in rows)
    report['all_pass'] = report['offline_safe_reload'] and report['bundle_bytes'] <= BUDGET
    write_json(out/'encoder-provision.json', report)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    if not report['all_pass']: raise ValueError('encoder provisioning/budget gate failed')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision', default='4036cab694767a299f2b9e6492909664d9414229'); p.add_argument('--out', default='out/encoder-provision')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('provisioning is CI-only and never protected-data context')
    try: run(a)
    except Exception as error:
        report_path = Path(a.out)/'encoder-provision.json'
        report = json.loads(report_path.read_text()) if report_path.exists() else {'provenance': provenance()}
        report.update(all_pass=False, error_type=type(error).__name__, error=str(error))
        write_json(report_path, report)
        raise
    return 0


if __name__ == '__main__': raise SystemExit(main())
