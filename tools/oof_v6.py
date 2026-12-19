"""Pure, corpus-free mechanics for the separately registered gold551 OOF study.

No old task-trained risk, head, pair gate or full-TRAIN IDF is an input. Frozen
pretrained encoder statistics may be reused; every supervised component is new.
Actual corpus access, fits and uncertainty measurements require the CI runner.
"""
from collections import Counter
import copy

from tools.data_quality import document_keys
from tools.prepare_v6_next import GOLD_SOURCES
from tools.review_gold_v6 import digest

ARMS = ('common_control', 'rufacts_before_endpoints_w1', 'rufacts_endpoints_w1',
        'plus_filtered800', 'plus_gold_weight4')
PARENT_SOURCES = set(GOLD_SOURCES) | {'rushallu_style_v26_regenerated'}
PARENT_FIELDS = ('derived_from_pair_id', 'source_pair_id', 'source_pair', 'base_pair_id', 'donor_pair_id')


def identity(pair):
    return (pair['pair_id'], pair['document_text'], pair['model_output'])


def signatures(pair):
    return [(s['start'], s['end'], s['type']) for s in pair['spans']]


def input_keys(pair):
    keys = document_keys(pair) | {'pair:' + pair['pair_id']}
    for field in ('donor_document_sha256', 'source_document_sha256'):
        if pair.get(field): keys.add('raw:' + pair[field])
    return keys


def lineage_index(rows):
    """Transitive available source lineage, including fragment→whole parents.

    Unknown explicit parent IDs and cycles fail closed. Missing historical v19
    donor-document lineage is NOT inferred from a donor corpus name: the whole
    v19 source is excluded from this new study, including the control.
    """
    index = {p['pair_id']: p for p in rows}
    if len(index) != len(rows): raise ValueError('unique lineage population required')
    memo, active = {}, set()
    def resolve(pid):
        if pid in memo: return memo[pid]
        if pid not in index: raise ValueError('unresolved explicit source lineage: ' + pid)
        if pid in active: raise ValueError('cyclic source lineage')
        active.add(pid); p = index[pid]; keys = input_keys(p)
        for field in PARENT_FIELDS:
            parent = p.get(field)
            if parent:
                if not isinstance(parent, str): raise ValueError('source parent ID must be text')
                keys |= resolve(parent)
        active.remove(pid); memo[pid] = keys
        return keys
    for pid in index: resolve(pid)
    return memo


def eligible_parent(rows):
    """Conservative OOF control population; no opaque historical donors."""
    by_id = {p['pair_id']: p for p in rows}
    kept, excluded = [], Counter()
    for p in rows:
        source = p.get('source_dataset')
        if source not in PARENT_SOURCES:
            excluded['incomplete_historical_donor_lineage:' + str(source)] += 1
            continue
        if any(p.get(f) and p[f] not in by_id for f in PARENT_FIELDS):
            excluded['explicit_parent_absent_from_approved_TRAIN'] += 1
            continue
        if source == 'rushallu_style_v26_regenerated' and not (p.get('source_pair') and p.get('donor_document_sha256')):
            excluded['synthetic_requires_parent_and_donor'] += 1
            continue
        kept.append(p)
    # A child of a removed parent is also excluded, even through several hops.
    while True:
        ids = {p['pair_id'] for p in kept}
        orphan = [p for p in kept if any(p.get(f) and p[f] not in ids for f in PARENT_FIELDS)]
        if not orphan: break
        bad = {p['pair_id'] for p in orphan}; kept = [p for p in kept if p['pair_id'] not in bad]
        excluded['transitive_parent_excluded'] += len(orphan)
    lineage_index(kept)
    return kept, dict(excluded)


def fold_assignment(gold, n=3):
    """Label-blind grouped gold-only allocation; auxiliaries cannot bridge folds.

    Auxiliaries touching ANY excluded parent/donor component are removed from
    the fit instead of using their bridges to collapse otherwise distinct gold
    documents. Entire gold document/ID components remain in one fold.
    """
    if n != 3 or not gold or any(p.get('split') != 'train' for p in gold):
        raise ValueError('registered three-fold TRAIN-only population required')
    lineage = lineage_index(gold)
    parent, owners = list(range(len(gold))), {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, p in enumerate(gold):
        for key in sorted(lineage[p['pair_id']]):
            if key in owners: parent[find(i)] = find(owners[key])
            else: owners[key] = i
    groups = {}
    for i in range(len(gold)): groups.setdefault(find(i), []).append(i)
    ordered = sorted(groups.values(), key=lambda g: (-len(g), digest(sorted(gold[i]['pair_id'] for i in g))))
    if len(ordered) < n: raise ValueError('fewer independent known-source components than folds')
    folds, sizes = {}, [0] * n
    for group in ordered:
        f = min(range(n), key=lambda j: (sizes[j], j))
        for i in group: folds[gold[i]['pair_id']] = f
        sizes[f] += len(group)
    return folds, sorted(ordered, key=lambda g: g[0]), {'folds': n, 'fold_sizes': sizes,
        'gold_document_source_components': len(ordered), 'largest_component': len(ordered[0]),
        'assignment_uses_labels_or_predictions': False, 'assignment_sha256': digest(folds)}


def isolated(rows, excluded_gold, lineage):
    blocked = set().union(*(input_keys(p) for p in excluded_gold)) if excluded_gold else set()
    kept = [p for p in rows if not lineage[p['pair_id']] & blocked]
    if any(lineage[p['pair_id']] & blocked for p in kept): raise AssertionError('OOF source isolation failed')
    return kept, {'considered': len(rows), 'retained': len(kept), 'excluded_source_lineage': len(rows)-len(kept),
        'retained_pair_order_sha256': digest([p['pair_id'] for p in kept]),
        'known_parent_document_donor_overlap_after_exclusion': 0}


def recipe(corrected=False, synthetic=False, weight=1.):
    if type(corrected) is not bool or type(synthetic) is not bool or weight not in (1., 4.):
        raise ValueError('unregistered aggregate recipe')
    return {'architecture': 'rufacts_then_gold_only', 'endpoint_corrected_training': corrected,
            'filtered800_in_pretraining': synthetic, 'gold_finetune_weight': float(weight)}


def retain(previous, proposed, previous_metrics, proposed_metrics):
    """Strict point improvement, fixed token-FPR budget; a tie keeps simplicity."""
    keep = (proposed_metrics['span_level']['f1'] > previous_metrics['span_level']['f1']
            and proposed_metrics['token_level']['fpr'] <= .35)
    return (copy.deepcopy(proposed) if keep else copy.deepcopy(previous)), keep


def sanitized_cache(raw):
    """Discard ALL cached learned outputs/configs. Keep input-only statistics.

    The 20 channels are the exact frozen pretrained five-channel summaries,
    not predictions of the old task head. The final placeholder is overwritten
    with the newly fitted lexical score before either training or scoring.
    """
    from spanver import ensemble, fresh_ranker
    width = len(fresh_ranker.FEATURE_NAMES)
    out = {}
    for pid, table in raw.items():
        rows = []
        for r in table['rows']:
            if len(r['vector']) != width or len(r['head_vector']) != len(ensemble.FEATURE_NAMES):
                raise ValueError('frozen input feature schema differs')
            if r['head_vector'][:width] != r['vector']: raise ValueError('cached base/encoder prefix differs')
            support = [0.] * 17; support[16] = r['features'][16]
            rows.append({'start': r['start'], 'end': r['end'], 'text': r['text'],
                'vector': list(r['vector']), 'features': support,
                'head_vector': list(r['vector']) + list(r['head_vector'][width:-1]) + [0.]})
        out[pid] = {'rows': rows}
    return out


def select_policy(pairs, tables, plan):
    """TRAIN-side calibration only. Never accepts VAL rows or inherited cuts."""
    from tools.operating_point import search, budget_key
    from tools.campaign_fnfp import Evaluator
    if not pairs or any(p.get('split') != 'train' for p in pairs):
        raise ValueError('only TRAIN calibration/OOF rows may select a policy')
    base = copy.deepcopy(plan['base_policy'])
    if set(base['thresholds'].values()) != {.5} or base['gate'] != 0.:
        raise ValueError('label-independent new cut initialization required')
    opts = plan['selector']; curves, cells = [], []
    policy, result, curve = search(pairs, [], tables, base, cap=opts['class_cap'],
                                 passes=opts['passes'], global_cap=opts['global_cap'])
    curves.append(curve); cells.append((policy, result))
    evaluator = Evaluator(pairs, [], tables, base)
    cuts = {0., 1.+1e-10}
    for p in pairs:
        value = tables[p['pair_id']]['gate_probability']
        cuts.update((max(0., value-1e-10), min(1.+1e-10, value+1e-10)))
    frontier = []
    def gate_frontier(policy, step):
        for cut in sorted(cuts):
            proposal = dict(copy.deepcopy(policy), gate=cut); measured = evaluator.measure(proposal)
            frontier.append({'step': step, 'gate': cut, 'metrics': measured['val']})
            if measured['val']['token_level']['fpr'] <= .35: cells.append((proposal, measured))
    gate_frontier(policy, 1)
    policy, result = max(cells, key=lambda c: budget_key(c[1]))
    policy, result, curve = search(pairs, [], tables, policy, cap=opts['class_cap'],
                                 passes=opts['passes'], global_cap=opts['global_cap'])
    curves.append(curve); cells.append((policy, result)); gate_frontier(policy, 2)
    policy, result = max(cells, key=lambda c: budget_key(c[1]))
    return policy, result['val'], {'selection_population': 'TRAIN only', 'type_curves': curves,
        'gate_curve': frontier, 'calibration_pair_order_sha256': digest([p['pair_id'] for p in pairs]),
        'VAL_used': False, 'bounded_not_exhaustive': True,
        'legacy_helper_field_name_val_is_not_dataset_role': True}
