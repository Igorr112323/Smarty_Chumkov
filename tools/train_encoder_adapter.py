"""CI-only Plan B: fresh neural adapter on the exact frozen base encoder.

Original approved train candidates only. No historical fitted adapters, held,
blind semantic suite, early stopping or val-dependent training sampling.
"""
import argparse
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import encoder_adapter, ensemble, model_features, precision, multispan
from spanver.evaluate import iou, metrics
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry
from tools.select_multispan import development, search
from tools.tune_type_thresholds import objective
from tools.sweep_detector import compact

PARAMETERS = {'hidden_layer_sizes': (16,), 'activation': 'relu', 'solver': 'adam',
              'alpha': 1., 'batch_size': 128, 'learning_rate_init': .001,
              'max_iter': 120, 'random_state': 0, 'early_stopping': False}
BETAS = (0., .1, .25, .5)


def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n').encode()


def fit(path):
    import numpy as np
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    cache = np.load(path, allow_pickle=False)
    x, y = cache['train_x'], cache['train_y']
    if set(y.tolist()) != {0, 1}:
        raise ValueError('adapter requires both approved training classes')
    positive = np.flatnonzero(y)
    indices = np.concatenate((np.arange(len(y)), positive, positive))
    scaler = StandardScaler().fit(x[indices])
    model = MLPClassifier(**PARAMETERS).fit(scaler.transform(x[indices]), y[indices])
    payload = {'schema': encoder_adapter.SCHEMA, 'input_width': x.shape[1],
               'mean': scaler.mean_.tolist(), 'scale': scaler.scale_.tolist(),
               'layers': [{'weights': w.tolist(), 'bias': b.tolist()} for w, b in zip(model.coefs_, model.intercepts_)]}
    return payload, model, scaler


def run(args):
    import numpy as np
    import sklearn, scipy, torch
    from threadpoolctl import threadpool_info
    train, val, data = load_registry(args.registry, with_provenance=True)
    head = ensemble.load_head(weights=args.weights)
    cached, cache_report = load_cache(args.feature_cache, data, head['weights_sha256'])
    if set(cached['val']) != {p['pair_id'] for p in val} or not {p['pair_id'] for p in train} <= set(cached['train']):
        raise ValueError('adapter cache membership mismatch')
    bundle = model_features.load_model(args.weights)
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    dev = development()
    raw_tables = {p['pair_id']: cached[split][p['pair_id']] for split, pairs in (('train', train), ('val', val)) for p in pairs}
    for p in dev:
        raw_tables[p['pair_id']] = ensemble.feature_table(bundle, p['model_output'], p['document_text'])[0]
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    vectors, labels, encoded, coordinates = [], [], {}, []
    for split, pairs in (('train', train), ('val', val), ('dev', dev)):
        for index, p in enumerate(pairs):
            pid = p['pair_id']; rows = raw_tables[pid]['rows']
            if split == 'train':
                grouped = {0: [], 1: []}
                for r in rows:
                    label = int(any(iou(r['start'], r['end'], g['start'], g['end']) >= .5 for g in p['spans']))
                    grouped[label].append(r)
                def order(r):
                    return hashlib.sha256(f"{pid}|{r['start']}|{r['end']}".encode()).hexdigest()
                rows = [r for label in (0, 1) for r in sorted(grouped[label], key=order)[:2]]
            pieces, stems = model_features.index_chunks(p['document_text'])
            per_text = {}
            encoded[pid] = {}
            for r in rows:
                fragment = p['model_output'][r['start']:r['end']+1]
                if fragment not in per_text:
                    per_text[fragment] = encoder_adapter.representation(bundle, fragment, pieces, stems)
                vector = per_text[fragment]
                key = (r['start'], r['end'])
                encoded[pid][key] = vector
                if split == 'train':
                    vectors.append(vector)
                    labels.append(int(any(iou(*key, g['start'], g['end']) >= .5 for g in p['spans'])))
                    coordinates.append([pid, *key])
            if index % 100 == 0:
                print('adapter frozen encoder features', split, index, '/', len(pairs), flush=True)
    matrix_path = out/'train-vectors.npz'
    np.savez_compressed(matrix_path, train_x=np.asarray(vectors, dtype=np.float64), train_y=np.asarray(labels, dtype=np.int32))
    write_json(out/'train-coordinates.json', coordinates)
    # Preserve validation/development vectors, not just a claimed cache hash.
    with (out/'evaluation-vectors.jsonl').open('w', encoding='utf-8') as handle:
        for p in val + dev:
            for (left, right), vector in encoded[p['pair_id']].items():
                handle.write(json.dumps({'pair_id': p['pair_id'], 'start': left, 'end': right, 'vector': vector})+'\n')
    adapter, model, scaler = fit(matrix_path)
    (out/'adapter-first.json').write_bytes(canonical(adapter))
    subprocess.run([sys.executable, __file__, '--repeat', str(matrix_path), '--out', str(out/'repeat')], check=True)
    if (out/'adapter-first.json').read_bytes() != (out/'repeat/adapter.json').read_bytes():
        raise ValueError('independent fresh encoder adapter fits differ')
    flat = [v for p in val for v in encoded[p['pair_id']].values()]
    expected = model.predict_proba(scaler.transform(np.asarray(flat, dtype=np.float64)))[:, 1]
    actual = np.asarray([encoder_adapter.probability(v, adapter) for v in flat])
    parity = float(np.max(np.abs(expected-actual)))
    if parity > 1e-10:
        raise ValueError('encoder adapter export parity failed')
    base_tables = {p['pair_id']: multispan.with_units(precision.apply(ensemble.score_table(raw_tables[p['pair_id']], head, head['policy']['alpha']), p['model_output'], p['document_text']), p['model_output']) for p in val + dev}
    risks = {pid: {coords: encoder_adapter.probability(v, adapter) for coords, v in entries.items()} for pid, entries in encoded.items() if pid in base_tables}
    cells, chosen = [], None
    for beta in BETAS:
        tables = {pid: dict(table, rows=[dict(r, risk=(1-beta)*r['risk']+beta*risks[pid][(r['start'], r['end'])]) for r in table['rows']]) for pid, table in base_tables.items()}
        (key, policy, selected, dev_passed), selection = search(val, dev, tables, head['policy'])
        predictions = {p['pair_id']: ensemble.decode(tables[p['pair_id']], policy) for p in val}
        raw = metrics(val, lambda p: predictions[p['pair_id']])
        if compact(raw) != compact(selected):
            raise ValueError('adapter policy selection differs from frozen evaluator')
        cell = {'adapter_weight': beta, 'policy': policy, 'val': raw, 'dev_passed': dev_passed,
                'dev_total': len(dev), 'feasible': bool(key[0]), 'selection': selection}
        cells.append(cell)
        order = key + (-beta,)
        if chosen is None or order > chosen[0]:
            chosen = order, cell
        print('adapter val', beta, raw['span_level'], raw['token_level']['fpr'], 'dev', dev_passed, flush=True)
    selected = chosen[1]; baseline = cells[0]
    gain = selected['val']['span_level']['f1'] - baseline['val']['span_level']['f1']
    promotable = selected['adapter_weight'] > 0 and gain >= .02 and selected['feasible']
    adapter.update(weights_sha256=bundle['sha'], training_data_sha256=data['training_data_sha256'],
                   parameters=PARAMETERS, training_source=provenance(), base_encoder_finetuned=False)
    write_json(out/'encoder_adapter.json', adapter)
    report = {'provenance': provenance(), **data, 'scope': 'CI task-trained frozen-encoder adapter; val/development only; blind suite not read',
              'base_encoder_sha256': bundle['sha'], 'base_encoder_finetuned': False, 'base_head_sha256': sha256(ensemble.DEFAULT_HEAD),
              'feature_cache_source': cache_report['provenance'], 'parameters': PARAMETERS, 'adapter_schema': encoder_adapter.SCHEMA,
              'training_candidates': len(labels), 'positive_candidates': sum(labels), 'positive_replication': 3,
              'train_matrix_sha256': sha256(matrix_path), 'coordinates_sha256': sha256(out/'train-coordinates.json'),
              'evaluation_vectors_sha256': sha256(out/'evaluation-vectors.jsonl'), 'independent_repeat_exact_match': True,
              'independent_repeat_process': True, 'fitted_weights_sha256': sha256(out/'adapter-first.json'),
              'repeat_weights_sha256': sha256(out/'repeat/adapter.json'), 'adapter_sha256': sha256(out/'encoder_adapter.json'),
              'export_parity_max_abs': parity, 'baseline': baseline, 'selected': selected, 'cells': cells,
              'span_f1_gain': gain, 'promotable': promotable, 'runtime_promoted': False,
              'environment': {'numpy': np.__version__, 'sklearn': sklearn.__version__, 'scipy': scipy.__version__,
                              'torch': torch.__version__, 'threadpools': threadpool_info(), 'openblas_coretype': os.environ.get('OPENBLAS_CORETYPE')},
              'all_pass': True}
    write_json(out/'adapter-training.json', report)
    write_json(out/'adapter-candidate.json', {'provenance': provenance(), 'sha256': report['adapter_sha256'],
        'encoding': 'zlib-base64', 'data': base64.b64encode(zlib.compress((out/'encoder_adapter.json').read_bytes(), 9)).decode()})
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--feature-cache'); p.add_argument('--out', default='out/adapter'); p.add_argument('--repeat')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('encoder adapter fits are CI-only, never protected context')
    if a.repeat:
        payload, _, _ = fit(a.repeat)
        target = Path(a.out)/'adapter.json'; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(canonical(payload))
        return 0
    if not a.feature_cache:
        p.error('--feature-cache exact CI artifact required')
    return run(a)


if __name__ == '__main__':
    raise SystemExit(main())
