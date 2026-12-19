"""Load only the successful-CI new preparation; never admits human labels."""
from pathlib import Path
import json

from tools.data_quality import inspect_strict
from tools.filter_synthetic_v6_next import select
from tools.prepare_v6_next import GOLD_SOURCES
from tools.protocol_common import ROOT, sha256
from tools.training_registry import _object, _regular_file, _unique_object, _invalid_constant
from tools.train_model_head import canonical

APPROVAL = 'data/v6_next_preparation_approval.json'


def load(directory, front, *, root=ROOT):
    root, directory = Path(root), Path(directory)
    a = _object(root / APPROVAL)
    if (a.get('schema') != 'v6-next-preparation-approval-v1' or a.get('conclusion') != 'success'
            or a.get('event') != 'workflow_dispatch' or a.get('run_attempt') != 1
            or a.get('held_opened') is not False or a.get('product_changed') is not False
            or a.get('repeat_authorized') is not False or a.get('new_human_labels_received') != 0
            or a.get('human_AB_agreement') is not None or a.get('cohort_pairs') != 250
            or a.get('run_url') != f"https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/{a.get('run_id')}"):
        raise ValueError('separate successful-CI new preparation approval required')
    path = _regular_file(directory / 'registry/manifest.json')
    if sha256(path) != a['manifest_sha256']: raise ValueError('new prepared registry manifest SHA differs')
    manifest = _object(path)
    if (manifest.get('schema') != 'v6-next-prepared-registry-v1' or manifest.get('all_pass') is not True
            or manifest.get('held_opened') is not False or manifest.get('source_lock') != a['source_lock']
            or manifest.get('cohort_sha256') != a['cohort_sha256']
            or manifest.get('provenance', {}).get('sha') != a['head_sha']
            or manifest.get('provenance', {}).get('run_id') != str(a['run_id'])):
        raise ValueError('new prepared registry source/role differs')
    output = {}
    for name in ('gold-only.jsonl', 'filtered800.jsonl'):
        path = _regular_file(directory / 'registry' / name)
        entry = a['outputs'][name]
        if sha256(path) != entry['sha256'] or path.stat().st_size != entry['bytes'] or manifest['outputs'][name] != entry:
            raise ValueError('new prepared dataset bytes/SHA differ: ' + name)
        with path.open(encoding='utf-8') as f:
            rows = [json.loads(line, object_pairs_hook=_unique_object, parse_constant=_invalid_constant) for line in f if line.strip()]
        if len(rows) != entry['pairs'] or any(p.get('split') != 'train' for p in rows) or not inspect_strict(rows)['ok']:
            raise ValueError('new prepared rows lack complete TRAIN/QC identity')
        output[name] = rows
    expected = [p for p in front['train.jsonl'] if p['source_dataset'] in GOLD_SOURCES]
    if canonical(expected) != canonical(output['gold-only.jsonl']): raise ValueError('gold-only is not the exact approved human-origin TRAIN subset')
    expected, _ = select(front['synthetic6000.jsonl'])
    if canonical(expected) != canonical(output['filtered800.jsonl']): raise ValueError('purified800 is not the predeclared source-only filter')
    return output, a
