"""Exact val score-breakpoint sweep using the frozen evaluator and real decoder.

Train/held/semantic labels are NEVER used for threshold selection. Curves retain
all raw TP/FP/FN/TN, including the abstaining endpoint. A selected point must
maximize span F1 subject to token FPR <= .35; targets are never relaxed.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ranker
from spanver.evaluate import metrics, PROTOCOL_VERSION, FORMULAS
from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.training_registry import load_registry

MAX_TOKEN_FPR = .35
LEVELS = ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level')
CONFIG_KEYS = ('score_family', 'gate_policy', 'threshold')
SCORE_FAMILIES = ('ranker', 'shared_lexical')
GATE_POLICIES = ('fitted', 'none')


def compact(result):
    return {level: {key: result[level][key] for key in ('tp', 'fp', 'fn', 'tn', 'f1', 'fpr')} for level in LEVELS}


def objective(row):
    raw = row['raw']
    return (raw['span_level']['f1'], raw['token_level']['f1'], raw['pair_existence']['f1'],
            -raw['token_level']['fpr'], -raw['pair_existence']['fpr'], row['threshold'])


def sweep(pairs, tables, *, families=SCORE_FAMILIES, policies=GATE_POLICIES, max_token_fpr=MAX_TOKEN_FPR, decode_options=None):
    curves, summaries, best = [], [], None
    decode_options = decode_options or {}
    for family in families:
        scored = {pid: ranker.rescore_table(table, family) for pid, table in tables.items()}
        # Inclusive >= threshold: predictions can change ONLY at these exact
        # scores (plus 0/1 endpoints). No guessed .60/.98 or coarse 19-point grid.
        thresholds = sorted({0.0, 1.0} | {item['risk'] for table in scored.values() for item in table['rows']})
        for policy in policies:
            last_coordinates, last_metrics = None, None
            family_best = None
            for threshold in thresholds:
                predicted = {pair['pair_id']: ranker.decode_candidates(scored[pair['pair_id']], threshold=threshold,
                             gate=-1.0 if policy == 'none' else None, **decode_options) for pair in pairs}
                coordinates = tuple(tuple((s['start'], s['end']) for s in predicted[pair['pair_id']]) for pair in pairs)
                if coordinates != last_coordinates:
                    # This IS the unmodified frozen evaluator, not copied or
                    # approximated counts. Reuse only identical predictions.
                    last_metrics = metrics(pairs, lambda pair: predicted[pair['pair_id']])
                    last_coordinates = coordinates
                row = {'score_family': family, 'gate_policy': policy, 'threshold': threshold, 'raw': compact(last_metrics)}
                curves.append(row)
                if row['raw']['token_level']['fpr'] <= max_token_fpr:
                    if family_best is None or objective(row) > objective(family_best):
                        family_best = row
                    if best is None or objective(row) > objective(best):
                        best = row
            summaries.append({'score_family': family, 'gate_policy': policy, 'points': len(thresholds), 'best_feasible': family_best})
    if best is None:
        raise ValueError('no exact val operating point satisfies token FPR <= .35')
    config = {key: best[key] for key in CONFIG_KEYS}
    config.update(decode_options)
    chosen_tables = {pid: ranker.rescore_table(table, config['score_family']) for pid, table in tables.items()}
    result = metrics(pairs, lambda pair: ranker.decode_candidates(chosen_tables[pair['pair_id']], threshold=config['threshold'],
                     gate=-1.0 if config['gate_policy'] == 'none' else None, **decode_options))
    if compact(result) != best['raw']:
        raise ValueError('chosen real-decoder recheck differs from full curve')
    return config, result, curves, summaries


def svg(curves, config):
    rows = [row for row in curves if all(row.get(k) == config[k] for k in ('score_family', 'gate_policy', 'mode_policy') if k in config)]
    width, height, left, top = 900, 480, 70, 40
    def points(level, key):
        return ' '.join(f"{left + row['threshold']*750:.3f},{top + (1-row['raw'][level][key])*370:.3f}" for row in rows)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            '<rect width="100%" height="100%" fill="white"/>'
            f'<text x="70" y="24" font-family="sans-serif">Exact val sweep: {config["score_family"]} / {config["gate_policy"]}</text>'
            '<path d="M70 40 V410 H820" stroke="#111" fill="none"/>'
            f'<polyline points="{points("span_level", "f1")}" stroke="#1769aa" stroke-width="1.5" fill="none"/>'
            f'<polyline points="{points("token_level", "fpr")}" stroke="#bf360c" stroke-width="1.5" fill="none"/>'
            f'<path d="M70 {top + .65*370} H820" stroke="#bf360c" stroke-dasharray="5 5"/>'
            f'<path d="M{left + config["threshold"]*750} 40 V410" stroke="#333" stroke-dasharray="3 3"/>'
            '<text x="70" y="440" font-family="sans-serif">Threshold 0 → 1; blue: SpanF1, orange: tokenFPR; dashed FPR limit .35</text>'
            f'<text x="70" y="464" font-family="sans-serif">Selected threshold {config["threshold"]:.12g}; all exact points and raw counts in threshold-curve.json</text></svg>\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default=None)
    parser.add_argument('--out', default='out/threshold')
    parser.add_argument('--write-config', help='Explicit development export, to be reviewed and checked in CI')
    parser.add_argument('--verify-config', help='Fail if committed product config is not the val optimum')
    args = parser.parse_args(argv)
    _train, val, data = load_registry(args.registry, with_provenance=True)
    out = Path(args.out)
    curve, summaries, selected = [], [], None
    for mode_policy in ('fitted', 'global'):
        tables = {pair['pair_id']: ranker.score_candidates(pair['model_output'], pair['document_text'], use_mode=mode_policy == 'fitted') for pair in val}
        config, result, rows, cells = sweep(val, tables)
        for row in rows:
            row['mode_policy'] = mode_policy
        for cell in cells:
            cell['mode_policy'] = mode_policy
        curve.extend(rows)
        summaries.extend(cells)
        chosen_row = {'threshold': config['threshold'], 'raw': compact(result)}
        if selected is None or objective(chosen_row) > selected[0]:
            selected = (objective(chosen_row), {**config, 'mode_policy': mode_policy}, result)
    _key, config, result = selected
    payload = {'protocol_version': PROTOCOL_VERSION, 'selection_split': 'val', 'max_token_fpr': MAX_TOKEN_FPR,
               'parameters': config, 'training_data_sha256': data['training_data_sha256']}
    if args.write_config:
        write_json(args.write_config, payload)
    verified = None
    if args.verify_config:
        saved = json.loads(Path(args.verify_config).read_text(encoding='utf-8'))
        verified = saved == payload
    write_json(out / 'threshold-curve.json', {'provenance': provenance(), 'protocol_version': PROTOCOL_VERSION,
               'formulas': FORMULAS, 'rows': curve})
    (out / 'threshold-curve.svg').write_text(svg(curve, config), encoding='utf-8')
    report = {'provenance': provenance(), 'source_sha256': source_manifest(), **data, 'protocol_version': PROTOCOL_VERSION,
              'selection': {'split': 'val', 'constraint': 'token_level.fpr <= .35', 'max_token_fpr': MAX_TOKEN_FPR,
                            'objective': 'max span F1; token F1, pair F1, lower token/pair FPR, higher threshold break ties',
                            'full_exact_score_breakpoints': True, 'semantic_used': False, 'held_used': False},
              'chosen': config, 'val': result, 'curves': summaries, 'total_points': len(curve),
              'curve_file': 'threshold-curve.json', 'curve_sha256': sha256(out / 'threshold-curve.json'),
              'committed_config_verified': verified}
    write_json(out / 'threshold-selection.json', report)
    print(json.dumps({'chosen': config, 'span': result['span_level'], 'token': result['token_level'],
                      'total_points': len(curve), 'committed_config_verified': verified}, ensure_ascii=False, indent=2))
    return 1 if verified is False else 0


if __name__ == '__main__':
    raise SystemExit(main())
