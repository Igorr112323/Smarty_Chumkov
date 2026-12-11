"""No-fit, read-only independent target oracle for the registered all6000 QC contrast.

A valid proof-bound span correction may map to identical binary candidate
labels. Never modify a source/target/weight/feature to manufacture a difference.
All actual corpus work is called only by separately authorized manual CI.
"""
import ast
import math
from pathlib import Path

from spanver.claims import candidate_spans
from tools import qc_ablation_inputs_v6 as inputs, label_qc_auto_v6 as qc
from tools.protocol_common import sha256, write_json
from tools.review_gold_v6 import digest
from tools.synthetic_front_v6 import SOURCE
from tools.train_model_head import canonical

ROOT = Path(__file__).resolve().parent.parent


def derive_targets(pool):
    """Independent inclusive-interval derivation, not target_arrays/relabel/iou.

    Match the frozen IoU>=.5 convention and original synthetic.35/positive4
    numerical weight formula. AFTER's computed class weights are NOT adopted:
    both actual arms must retain the independently derived BEFORE weights.
    """
    import numpy as np
    labels, qualities, weights, cursor = [], [], [], 0
    if len(pool.pairs) != len(pool.offsets): raise ValueError('target oracle pair/offset alignment differs')
    for pair, offset in zip(pool.pairs, pool.offsets):
        if (pair.get('split') != 'train' or pair.get('source_dataset') != SOURCE
                or 'supervision_role' in pair):
            raise ValueError('only original controlled synthetic TRAIN supervision allowed')
        start, stop = map(int, offset)
        expected = [(s, e) for s, e, _ in candidate_spans(pair['model_output'])]
        actual = [tuple(map(int, c)) for c in pool.coords[start:stop]]
        if start != cursor or stop - start != len(expected) or actual != expected:
            raise ValueError('independent input-only candidate geometry/order differs')
        cursor = stop
        factor = .35 / math.sqrt(max(1, stop - start))
        for lo, hi in expected:
            best = 0.
            for truth in pair['spans']:
                overlap = max(0, min(hi, truth['end']) - max(lo, truth['start']) + 1)
                union = (hi - lo + 1) + (truth['end'] - truth['start'] + 1) - overlap
                score = overlap / union if overlap else 0.
                best = max(best, score)
            target = int(best >= .5)
            labels.append(target); qualities.append(best); weights.append(factor * (4. if target else 1.))
    if cursor != len(pool.coords): raise ValueError('target oracle unassigned candidate rows')
    return {'labels': np.asarray(labels, dtype=np.int32), 'quality': np.asarray(qualities, dtype=float),
            'weights': np.asarray(weights, dtype=float)}


def consumed_channels(*, root=ROOT):
    """Pin and inspect the frozen sequential learner's actual matrix interface."""
    path = Path(root) / 'tools/boosting_v6_next.py'
    module = ast.parse(path.read_text())
    function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'arrays')
    tuples = [tuple(n.value for n in node.elts) for node in ast.walk(function)
              if isinstance(node, ast.Tuple) and all(isinstance(n, ast.Constant) for n in node.elts)]
    if ('vectors', 'labels', 'weights') not in tuples or any(
            isinstance(n, ast.Constant) and n.value == 'quality' for n in ast.walk(function)):
        raise ValueError('frozen sequential consumed-channel scope differs')
    return {'pretraining_consumed_channels': ['vectors', 'labels', 'weights'],
            'synthetic_IoU_quality_consumed_by_sequential_learner': False,
            'gate_and_head_TRAIN_scope': 'same QC gold only in both synthetic arms; no synthetic quality head',
            'source_sha256': sha256(path), 'arrays_AST_sha256': digest(ast.dump(function, include_attributes=False))}


def matrix(pool):
    import numpy as np
    return {'vectors': pool.base, 'labels': pool.labels, 'quality': pool.quality, 'weights': pool.weights,
            'coordinates': pool.coords, 'offsets': np.asarray(pool.offsets, dtype=np.int64)}


def audit_synthetic_targets(before, after, *, expected_pairs=6000, expected_changes=1300, private_out=None):
    """Verify exact source proof and arrays, allowing an honestly disclosed no-op.

    Never fit, predict, measure detector quality or mutate either Pool. Raw
    target matrices/order are private CI evidence; only counts/hashes leave it.
    """
    import numpy as np
    if len(before.pairs) != expected_pairs or len(after.pairs) != expected_pairs:
        raise ValueError('exact all6000 target audit population required')
    if inputs.unchanged_inputs(before.pairs, after.pairs) != expected_changes:
        raise ValueError('all1300 original proof-bound span changes required even if binary labels match')
    for old, new in zip(before.pairs, after.pairs):
        proven, _ = qc.repair_controlled(old)
        if canonical(proven) != canonical(new):
            raise ValueError('independent source-level R4b proof differs; no target inequality substitute')
    original = {'before': inputs.matrix_fingerprint(matrix(before)), 'after': inputs.matrix_fingerprint(matrix(after))}
    if any(original['before'][name] != original['after'][name]
           for name in ('vectors', 'weights', 'coordinates', 'offsets')):
        raise ValueError('target-aware guard may not change feature/weight/candidate membership/order')
    expected_before, expected_after = derive_targets(before), derive_targets(after)
    # This comparison is deliberately against BEFORE's exact numerical weights
    # for BOTH arms, not target-dependent reweighting of the corrected arm.
    expected_after['weights'] = expected_before['weights']
    raw = None
    if private_out is not None:
        folder = Path(private_out); folder.mkdir(parents=True, exist_ok=False)
        for name, value in [('before-actual', matrix(before)), ('after-actual', matrix(after)),
                            ('before-oracle', expected_before), ('after-oracle', expected_after)]:
            np.savez_compressed(folder / (name + '.npz'), **value)
        write_json(folder / 'row-order.json', {'pair_ids_in_order': [p['pair_id'] for p in before.pairs],
                    'offsets': before.offsets, 'source_span_changed_pairs': expected_changes})
        raw = {p.name: sha256(p) for p in sorted(folder.iterdir())}
    for name, pool, expected in [('before', before, expected_before), ('after', after, expected_after)]:
        for field in ('labels', 'quality', 'weights'):
            actual = np.asarray(getattr(pool, field))
            if actual.dtype != expected[field].dtype or not np.array_equal(actual, expected[field]):
                raise ValueError('independently derived ' + name + ' ' + field + ' differs')
    binary = np.asarray(before.labels) != np.asarray(after.labels)
    quality = np.asarray(before.quality) != np.asarray(after.quality)
    def affected(mask): return sum(bool(mask[a:b].any()) for a, b in before.offsets)
    if original != {'before': inputs.matrix_fingerprint(matrix(before)), 'after': inputs.matrix_fingerprint(matrix(after))}:
        raise AssertionError('read-only independent target audit mutated the numerical input')
    return {'schema': 'v6-QC-independent-target-audit-v1', 'all_pass': True,
        'controlled_pairs': expected_pairs, 'proof_bound_span_changed_pairs': expected_changes,
        'source_proof_rechecked_for_every_pair': True, 'candidate_rows': len(before.labels),
        'binary_label_changed_candidate_rows': int(binary.sum()), 'binary_label_changed_pairs': affected(binary),
        'IoU_quality_changed_candidate_rows': int(quality.sum()), 'IoU_quality_changed_pairs': affected(quality),
        'independent_binary_and_quality_oracles_match_both_arms': True,
        'exact_pre_QC_numerical_weight_oracle_matches_both_arms': True,
        'feature_weight_coordinate_order_identity_preserved': True, 'input_pools_mutated': False,
        'pair_order_sha256': digest([p['pair_id'] for p in before.pairs]), 'array_fingerprints': original,
        'learner_interface': consumed_channels(),
        'effective_pretraining_interface_identical': not bool(binary.any()),
        'nonidentical_binary_labels_required': False, 'OOF_effect_measured': False,
        'raw_private_evidence': raw,
        'warning': 'Target mapping statistics, not detector F1 or an OOF null effect. Boundary corrections need not cross IoU>=.5. Do not alter targets/weights/learner or invent an effect. Synthetic IoU quality is not consumed by this frozen pretraining classifier.'}


def audit_identity(value):
    """Array SHA/count/interface identity, not nondeterministic archive container bytes."""
    return {k: v for k, v in value.items() if k != 'raw_private_evidence'}
