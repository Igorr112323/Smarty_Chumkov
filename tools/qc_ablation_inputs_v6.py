"""TRAIN-only sealed QC input admission and matched before/after fit populations.

No raw mixed-role source is parsed, no QC preparation is rerun, and no VAL/held
reference is opened. Existing encrypted TRAIN outputs are admitted only by the
new separately registered QC OOF study, not by changing an old approval.
"""
import copy
import hashlib
from pathlib import Path

from spanver import lexical_v6
from tools import contract40_completion_inputs_v6 as inputs, label_qc_auto_v6 as qc
from tools import oof_v6 as oof, run_oof_v6 as old
from tools.data_quality import inspect_strict
from tools.levers_learning_v6 import build_pool, relabel
from tools.prepare_v6_next import GOLD_SOURCES
from tools.protocol_common import sha256
from tools.registry_v6_next import load as load_prepared
from tools.review_gold_v6 import digest
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file


ENDPOINT = 'winner_endpoint_QC'
BEFORE = 'synthetic6000_before_R4'
AFTER = 'synthetic6000_after_R4'
RETAINED = 'retained_SELECT_winner'
NEW_ARMS = (ENDPOINT, BEFORE, AFTER)
ALL_ARMS = (RETAINED,) + NEW_ARMS
CANDIDATES = (RETAINED, ENDPOINT, AFTER)  # BEFORE is a declared faulty-label counterfactual.


def unchanged_inputs(before, after):
    if [oof.identity(p) for p in before] != [oof.identity(p) for p in after]:
        raise ValueError('QC may not change TRAIN membership/order/input identities')
    if any({k: v for k, v in a.items() if k not in {'spans', 'clean'}} !=
           {k: v for k, v in b.items() if k not in {'spans', 'clean'}} for a, b in zip(before, after)):
        raise ValueError('QC may not change TRAIN roles, weights, lineage or other row metadata')
    if not inspect_strict(after)['ok']:
        raise ValueError('sealed QC TRAIN geometry/clean/duplicate checks failed')
    return sum(qc.label_signature(a) != qc.label_signature(b) for a, b in zip(before, after))


def admit(front, prepared, datasets, *, endpoint_changes=9, synthetic_changes=1300, filtered_changes=200):
    if set(datasets) != {'train-qc', 'gold-qc', 'authored6000-qc', 'filtered800-qc'}:
        raise ValueError('only four sealed TRAIN QC datasets admitted')
    n = unchanged_inputs(front['train.jsonl'], datasets['train-qc'])
    if n != endpoint_changes:
        raise ValueError('sealed nine endpoint changes not reproduced')
    unchanged_inputs(prepared['gold-only.jsonl'], datasets['gold-qc'])
    expected_gold = [p for p in datasets['train-qc'] if p['source_dataset'] in GOLD_SOURCES]
    if canonical(expected_gold) != canonical(datasets['gold-qc']):
        raise ValueError('QC gold must be the exact same human-origin TRAIN subset')
    if unchanged_inputs(front['synthetic6000.jsonl'], datasets['authored6000-qc']) != synthetic_changes:
        raise ValueError('all1300 controlled synthetic changes required, not just frozen800 subset')
    # Retain the original formal proof and refusal logic, not a newly invented
    # clipping rule or model vote. Full audit used the same source-pinned helper.
    for before, after in zip(front['synthetic6000.jsonl'], datasets['authored6000-qc']):
        expected, events = qc.repair_controlled(before)
        if canonical(expected) != canonical(after) or any(
                e['reason_codes'] != ['R4b_controlled_entity_false_first_conjunct_only'] for e in events):
            raise ValueError('sealed R4b exact false-conjunct proof differs')
    if unchanged_inputs(prepared['filtered800.jsonl'], datasets['filtered800-qc']) != filtered_changes:
        raise ValueError('frozen800 diagnostic subset identity/changes differ')
    index = {p['pair_id']: p for p in datasets['authored6000-qc']}
    if canonical([index[p['pair_id']] for p in prepared['filtered800.jsonl']]) != canonical(datasets['filtered800-qc']):
        raise ValueError('do not re-filter corrected synthetic labels')
    return {'endpoint_changed_TRAIN_pairs': n, 'all6000_synthetic_changed_pairs': synthetic_changes,
            'frozen800_subset_changed_pairs': filtered_changes,
            'membership_input_roles_weights_and_lineage_unchanged': True,
            'R4b_proof_rechecked_for_all6000': True,
            'source_rules_and_private_before_after_reason_ledger_preserved': True}


def matrix_fingerprint(matrix):
    import numpy as np
    result = {}
    for name, value in sorted(matrix.items()):
        a = np.ascontiguousarray(value)
        result[name] = {'shape': list(a.shape), 'dtype': str(a.dtype),
                        'sha256': hashlib.sha256(a.tobytes()).hexdigest()}
    return result


def matched_target_relabel(pool, rows):
    fixed = relabel(pool, rows)
    # Fixed pre-QC numerical weights, not corrected-target class reweighting.
    fixed.weights = pool.weights
    if not all(getattr(pool, field) is getattr(fixed, field)
               for field in ('base', 'extra', 'coords', 'support', 'offsets', 'weights')):
        raise AssertionError('matched6000 relabeling changed candidate inputs/weights')
    return fixed


class Population(old.Population):
    def __init__(self, front, prepared, datasets, cache):
        fixed_front = dict(front, **{'train.jsonl': datasets['train-qc']})
        fixed_prepared = dict(prepared, **{'gold-only.jsonl': datasets['gold-qc'],
                                          'filtered800.jsonl': datasets['filtered800-qc']})
        super().__init__(datasets['train-qc'], fixed_front, fixed_prepared, cache)
        self.old_gold = prepared['gold-only.jsonl']
        self.synthetic_before = front['synthetic6000.jsonl']
        self.synthetic_after = datasets['authored6000-qc']
        self.synthetic_lineage = oof.lineage_index(self.parent + self.weak + self.synthetic_before)
        self.synthetic_pool = None
        self.synthetic_fixed_pool = None
        self.extended = {}
        self.idfs = {}

    def fit_pools(self, excluded_ids, *, extended=False, synthetic_state=None):
        if not excluded_ids or not set(excluded_ids) <= {p['pair_id'] for p in self.gold}:
            raise ValueError('QC OOF fits require explicit nonempty known gold exclusion; no full-TRAIN fit')
        if synthetic_state not in {None, 'before', 'after'} or (extended and synthetic_state):
            raise ValueError('only registered endpoint-fuzzy or matched base6000 populations')
        key = tuple(sorted(excluded_ids))
        pools, ledger = super().fit_pools(excluded_ids)
        idf = None
        if extended:
            if key not in self.extended:
                idf = lexical_v6.fit_idf(pools['control_head'].pairs)
                self.extended[key] = {name: build_pool(pools[name].pairs, idf, cached=self.cache, extended=True)
                                      for name in ('control', 'control_head')}
                self.idfs[key] = idf
            pools = dict(pools, **self.extended[key]); idf = self.idfs[key]
        if synthetic_state:
            excluded = [p for p in self.gold if p['pair_id'] in excluded_ids]
            kept, isolation = oof.isolated(self.synthetic_before, excluded, self.synthetic_lineage)
            if len(kept) != 6000 or [p['pair_id'] for p in kept] != [p['pair_id'] for p in self.synthetic_before]:
                raise ValueError('fixed6000 must be independently isolated; no resampling/resizing')
            if self.synthetic_pool is None:
                self.synthetic_pool = build_pool(self.synthetic_before, None, extended=False)
                self.synthetic_fixed_pool = matched_target_relabel(self.synthetic_pool, self.synthetic_after)
            pools = dict(pools, authored6000=self.synthetic_pool if synthetic_state == 'before' else self.synthetic_fixed_pool)
            ledger = dict(ledger, authored6000=isolation)
        return pools, ledger, idf


def load(args, numerical_plan, datasets):
    front = inputs.front_train(args.front_registry)
    prepared, _ = load_prepared(args.prepared_registry, front)
    admission = admit(front, prepared, datasets)
    cached = inputs.cache_train(args.feature_cache, numerical_plan, {p['pair_id'] for p in front['train.jsonl']})
    pop = Population(front, prepared, datasets, cached)
    folds, groups, info = oof.fold_assignment(pop.gold)
    old_folds = _object(_regular_file(Path(args.original_select) / 'gold-folds.json'))
    if folds != old_folds['assignment'] or groups != old_folds['groups']:
        raise ValueError('QC must retain the original label-blind gold fold assignment')
    closed = _object(Path(__file__).resolve().parent.parent / 'docs/reports/v6-contract40-evidence/completed-selection.json')
    if info != closed['folds'] or closed['winner'] != 'lexical_fuzzy_entities':
        raise ValueError('successful prior SELECT identity/complete19arm winner required')
    retained = _object(_regular_file(Path(args.original_select) / 'predictions/lexical_fuzzy_entities.json'))
    if set(retained) != set(folds):
        raise ValueError('exact retained OOF prediction identities required')
    # No quality calculation here: this loader is also used by the no-fit,
    # no-metrics preflight. Raw retained-point reproduction happens in select.
    return pop, cached, folds, groups, info, retained, admission
