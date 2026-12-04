"""Val-only precision evidence selection; raw ranker/acceptance/held untouched."""
import argparse
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ranker, boundaries, precision
from spanver.evaluate import metrics, FORMULAS
from tools.training_registry import load_registry
from tools.protocol_common import provenance, sha256, write_json
from tools.sweep_detector import compact, objective


def predict(pair, table, options, *, annotated=False):
    filtered = (precision.filter_annotated(table, options) if annotated else
                precision.apply(table, pair['model_output'], pair['document_text'], options))
    decoder, boundary = ranker.decoder_config(), boundaries.config()
    spans = ranker.decode_candidates(filtered, threshold=decoder['threshold'], gate=decoder['gate'],
                                     max_spans=boundary['max_spans'], nms_iou=.1)
    return boundaries.apply(spans, pair['model_output'], **{key: boundary[key] for key in ('snap_mode','merge_gap_tokens','min_tokens')})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default='out/data')
    parser.add_argument('--out', default='out/metrics/precision')
    parser.add_argument('--stages', nargs='+')
    parser.add_argument('--write-config')
    parser.add_argument('--verify-config')
    args = parser.parse_args(argv)
    _train, val, data = load_registry(args.registry, with_provenance=True)
    stages = args.stages or precision.config()['stages']
    tables = {pair['pair_id']: ranker.score_candidates(pair['model_output'], pair['document_text']) for pair in val}
    grid, best = [], None
    alignments = (.6, .8, 1.0) if 'contradictions' in stages else (None,)
    for window, overlap, alignment in itertools.product((3, 5, 8), (.35, .5, .75), alignments):
        parameters = {'number_window': window, 'number_context_overlap': overlap}
        if alignment is not None:
            parameters['contradiction_alignment'] = alignment
        base = {'schema': 'precision-v1', 'stages': stages, 'selection_split': 'val',
                'parameters': parameters,
                'training_data_sha256': data['training_data_sha256'], 'ranker_sha256': sha256('spanver/ranker_weights.json')}
        prepared = {pair['pair_id']: precision.annotate(tables[pair['pair_id']], pair['model_output'], pair['document_text'], base) for pair in val}
        cutoffs = (.5, .65, .8, 1.0) if 'unsupported_additions' in stages else (1.0,)
        for cutoff in cutoffs:
            parameters = dict(base['parameters'])
            if 'unsupported_additions' in stages:
                parameters.update(minimum_meaningful_words=2, unsupported_support_cutoff=cutoff)
            options = dict(base, parameters=parameters)
            result = metrics(val, lambda pair: predict(pair, prepared[pair['pair_id']], options, annotated=True))
            cell = {'parameters': parameters, 'raw': compact(result), 'threshold': ranker.decoder_config()['threshold']}
            grid.append(cell)
            key = objective(cell) + (cutoff, alignment or 0, overlap, -window)
            if result['token_level']['fpr'] <= .35 and (best is None or key > best[0]):
                best = key, options, result
    if best is None:
        raise ValueError('no precision configuration satisfies frozen tokenFPR <= .35')
    _, options, result = best
    if args.write_config:
        write_json(args.write_config, options)
    verified = None
    if args.verify_config:
        verified = json.loads(Path(args.verify_config).read_text(encoding='utf-8')) == options
    report = {'provenance': provenance(), 'selection': 'val max spanF1 under tokenFPR<=.35; existing token/pair tie-breaks; no acceptance32 or held',
              'formulas': FORMULAS, 'stages': stages, 'chosen': options, 'val': result, 'grid': grid,
              'committed_config_verified': verified, 'all_pass': verified is not False}
    write_json(Path(args.out)/'precision-selection.json', report)
    print(json.dumps({'chosen': options, 'span': result['span_level'], 'token': result['token_level'], 'verified': verified}, ensure_ascii=False, indent=2))
    return int(verified is False)


if __name__ == '__main__':
    raise SystemExit(main())
