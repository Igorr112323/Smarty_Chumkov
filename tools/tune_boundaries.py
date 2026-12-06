"""Val-only boundary selection AFTER the frozen D1.2 threshold operating point."""
import argparse
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import boundaries, ranker
from spanver.evaluate import metrics, PROTOCOL_VERSION, FORMULAS
from tools.sweep_detector import compact, objective
from tools.training_registry import load_registry
from tools.protocol_common import provenance, sha256, source_manifest, write_json

# Include the no-merge control, but exact ties prefer the requested two-token
# gap and simpler none-snap, then fewer spans. All minimums are ONE token.
CONFIGS = tuple(itertools.product((1, 2, 3, 5), ('none', 'nearest', 'expand', 'shrink'), (2, 3, 0)))


def tune(val, tables, decoder):
    grid, best = [], None
    for max_spans, snap_mode, merge_gap in CONFIGS:
        options = {'max_spans': max_spans, 'snap_mode': snap_mode, 'merge_gap_tokens': merge_gap, 'min_tokens': 1}
        def predict(pair):
            spans = ranker.decode_candidates(tables[pair['pair_id']], threshold=decoder['threshold'], max_spans=max_spans,
                                            gate=-1.0 if decoder['gate_policy'] == 'none' else None)
            return boundaries.apply(spans, pair['model_output'], snap_mode=snap_mode, merge_gap_tokens=merge_gap, min_tokens=1)
        result = metrics(val, predict)
        row = {'parameters': options, 'raw': compact(result), 'threshold': decoder['threshold']}
        grid.append(row)
        if result['token_level']['fpr'] <= .35 and (best is None or objective(row) > best[0]):
            best = (objective(row), options, result)
    if best is None:
        raise ValueError('no val boundary config satisfies tokenFPR <= .35')
    return best[1], best[2], grid


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default=None)
    parser.add_argument('--decoder', default='spanver/decoder_config.json')
    parser.add_argument('--out', default='out/boundaries')
    parser.add_argument('--write-config')
    parser.add_argument('--verify-config')
    args = parser.parse_args(argv)
    _train, val, data = load_registry(args.registry, with_provenance=True)
    decoder = json.loads(Path(args.decoder).read_text(encoding='utf-8'))['parameters']
    tables = {p['pair_id']: ranker.rescore_table(ranker.score_candidates(p['model_output'], p['document_text'],
              use_mode=decoder['mode_policy'] == 'fitted'), decoder['score_family']) for p in val}
    chosen, result, grid = tune(val, tables, decoder)
    payload = {'protocol_version': PROTOCOL_VERSION, 'selection_split': 'val', 'parameters': chosen,
               'decoder_sha256': sha256(args.decoder), 'training_data_sha256': data['training_data_sha256']}
    if args.write_config:
        write_json(args.write_config, payload)
    verified = None
    if args.verify_config:
        verified = json.loads(Path(args.verify_config).read_text(encoding='utf-8')) == payload
    report = {'provenance': provenance(), 'source_sha256': source_manifest(), **data, 'protocol_version': PROTOCOL_VERSION,
              'formulas': FORMULAS, 'selection_split': 'val', 'semantic_used': False, 'held_used': False,
              'fixed_decoder': decoder, 'chosen': chosen, 'val': result, 'grid': grid,
              'constraint': 'token_level.fpr <= .35', 'committed_config_verified': verified}
    write_json(Path(args.out) / 'boundary-selection.json', report)
    print(json.dumps({'chosen': chosen, 'span': result['span_level'], 'token': result['token_level'],
                      'committed_config_verified': verified}, ensure_ascii=False, indent=2))
    return 1 if verified is False else 0


if __name__ == '__main__':
    raise SystemExit(main())
