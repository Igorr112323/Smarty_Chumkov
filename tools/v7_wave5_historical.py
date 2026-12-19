# SPDX-License-Identifier: MIT
"""NEW own-A emissions from the historical full stack_gbm procedure.

Reuses only source-pinned pure V6 recipe/extraction/estimator helpers. Never
calls a closed V6 campaign main, exact-refit subprocess, selector, VAL or held.
Old 3-fold scores CANNOT satisfy new V7 5x3 exclusions, so none are features.
"""
import gc
from pathlib import Path

from spanver.v7_inputs import digest
from tools import final_numeric_v6 as n, levers_learning_v6 as learn, run_contract40_v6 as num
from tools.protocol_common import provenance, sha256, write_json


def component(kind, matrix, parameters, folder, *, context):
    import numpy as np
    folder = Path(folder); folder.mkdir(parents=True)
    n.validate_matrix(matrix); np.savez_compressed(folder/'matrix.npz', **matrix)
    fitted, model = learn.fit_one(kind, matrix, parameters)
    write_json(folder/'model.json', model)
    if fitted is not None:
        predictor = n.portable_meta_predictor(model)
        ix = np.unique(np.linspace(0, len(matrix['vectors'])-1, min(256, len(matrix['vectors'])), dtype=int))
        x = matrix['vectors'][ix]
        # The historical identity-link head's RUNTIME deliberately clips IoU
        # regression into[0,1]; compare that same prediction, not raw overshoot.
        expected = np.clip(fitted.predict(x), 0., 1.) if model.get('link') == 'identity' else fitted.predict_proba(x)[:, 1]
        if np.max(np.abs(expected - np.asarray([predictor(v) for v in x]))) > 1e-10:
            raise ValueError('historical component exported/fitted estimator parity failed')
    witness = {'schema': 'v7-wave5-historical-component-post-fit-v1', 'provenance': provenance(),
        'phase': 'actual_estimator_fit_completed', 'kind': kind, 'context': context,
        'matrix_sha256': sha256(folder/'matrix.npz'), 'model_sha256': sha256(folder/'model.json'),
        'actual_iterations': int(fitted.n_iter_) if fitted is not None and hasattr(fitted, 'n_iter_') else None,
        'matrix': {'rows': len(matrix['labels']), 'features': matrix['vectors'].shape[1],
                   'positive_rows': int((matrix['labels'] == 1).sum()),
                   'effective_weight': float(matrix['weights'].sum())},
        'parameters': parameters, 'C_or_T_used_for_fit': False, 'VAL_opened': False, 'held_opened': False}
    write_json(folder/'actual-fit.json', witness)
    return model, witness


def base(population, excluded, family, folder, parameters):
    import numpy as np
    folder = Path(folder); folder.mkdir(parents=True)
    pool, head_pool, idf, ledger, lexical_matrix, channels = n.prepare_base(population, excluded, family)
    # Same historical full-parent/microclaim/silver source weights and original
    # frozen five-channel head. Do NOT replace this with V7 lexical-only GBM.
    model, lexical_fit = component('lexical', lexical_matrix, parameters['lexical_parameters'], folder/'lexical', context=family)
    probabilities = num.probabilities(pool, n.recipe(family), {}, model)
    gate_matrix = learn.gate_matrix([pool], probabilities)
    for i, pair in enumerate(pool.pairs):
        if pair.get('source_dataset') == n.SILVER_SOURCE: gate_matrix['weights'][i] *= .2
    head_matrix, _ = learn.candidate_matrix([head_pool], ())
    head_matrix['vectors'] = np.concatenate((head_pool.base, channels,
        num.probabilities(head_pool, n.recipe(family), {}, model)[:, None]), axis=1)
    gate, gate_fit = component('gate', gate_matrix, {}, folder/'gate', context=family)
    head, head_fit = component('head', head_matrix, parameters['head_parameters'], folder/'head', context=family)
    if (ledger['parent']['known_parent_document_donor_overlap_after_exclusion'] != 0
            or ledger['silver']['known_parent_document_donor_overlap_after_exclusion'] != 0
            or ledger['excluded_gold_ids'] != sorted(excluded)):
        raise ValueError('all historical lexical/head/gate/IDF ancestors must exclude this node targets')
    models = {'lexical': model, 'gate': gate, 'head': head}
    write_json(folder/'base-models.json', models); write_json(folder/'idf.json', idf)
    write_json(folder/'identities-and-exclusions.json', ledger)
    write_json(folder/'fit-result.json', {'family': family, 'model_sha256': sha256(folder/'base-models.json'),
        'idf_sha256': sha256(folder/'idf.json'), 'excluded_gold_ids': sorted(excluded),
        'actual_component_fits': [lexical_fit, gate_fit, head_fit], 'new_independent_repeat_performed': False})
    return models, idf


def native_emissions(rows, tables):
    """Retain full-system risk/gate AND its original input-only filter flag."""
    from spanver.claims import candidate_spans
    result = {}
    for row in rows:
        pid = row['pair_id']; table = tables[pid]
        coordinates = [[a, b] for a, b, _ in candidate_spans(row['model_output'])]
        values = {(r['start'], r['end']): float(r['risk']) for r in table['rows']}
        if len(values) != len(table['rows']) or not set(values) <= {tuple(c) for c in coordinates}:
            raise ValueError('historical input-only precision filter must only remove original candidates')
        result[pid] = {'coordinates': coordinates, 'probabilities': [values.get(tuple(c), 0.) for c in coordinates],
            'present': [tuple(c) in values for c in coordinates], 'gate_probability': float(table['gate_probability'])}
    return result


def system(population, node, folder, parameters):
    """3 further base-crossfits -> historical system meta; refit bases -> target.

    Exactly12 new base bundles x3 fitted components +1 historical system meta.
    The final downstream fusion head is a DIFFERENT later estimator.
    """
    folder = Path(folder); folder.mkdir(parents=True)
    gold = population.gold; by_id = {r['pair_id']: r for r in gold}
    fitting = [by_id[pid] for pid in node['fit_gold_ids']]
    target = [by_id[pid] for pid in node['predict_ids']]
    if set(node['fit_gold_ids']) != set(by_id) - set(node['excluded_gold_ids']):
        raise ValueError('exact full exclusion complement required for historical system')
    assignments, _ = n.component_partition(fitting)
    tables = {family: {} for family in n.BASES}; graph = []
    for fold in range(3):
        predict = [r for r in fitting if assignments[r['pair_id']] == fold]
        excluded = sorted(set(node['excluded_gold_ids']) | {r['pair_id'] for r in predict})
        graph.append({'fold': fold, 'excluded_gold_ids': excluded, 'predict_ids': [r['pair_id'] for r in predict]})
        for family in n.BASES:
            models, idf = base(population, excluded, family, folder/f'further-{fold}'/family, parameters)
            values = n.score_base(predict, models, idf, family, population.cached)
            if set(tables[family]) & set(values): raise ValueError('historical A-inner row emitted twice')
            tables[family].update(values); del models; gc.collect()
    if any(set(t) != set(node['fit_gold_ids']) for t in tables.values()):
        raise ValueError('complete further-crossfitted historical meta training required')
    matrix, identities = n.meta_matrix(fitting, tables)
    historical_head, post_fit = component('lexical', matrix, parameters['meta_gbm_parameters'], folder/'system-meta', context='historical-stack_gbm')
    write_json(folder/'system-meta/row-identities.json', identities)
    n.write_json(folder/'system-meta/further-crossfit-tables.json', tables)
    final_tables = {}
    for family in n.BASES:
        models, idf = base(population, node['excluded_gold_ids'], family, folder/'final'/family, parameters)
        final_tables[family] = n.score_base(target, models, idf, family, population.cached)
        del models; gc.collect()
    combined = n.combine_tables(target, final_tables, 'gbm', historical_head)
    # n.write_json handles the historical decoder's tuple-set annotations.
    n.write_json(folder/'C-or-inner-full-system-tables.json', combined)
    record = {'schema': 'v7-wave5-historical-system-emissions-v1', 'node': node,
        'system_fit_gold_ids': node['fit_gold_ids'], 'system_scores': native_emissions(target, combined),
        'further_crossfit_complete': True, 'all_component_ancestor_exclusions_checked': True,
        'historical_families': list(n.BASES), 'new_base_bundles': 12, 'new_base_components': 36,
        'new_historical_system_meta_fits': 1, 'system_meta_post_fit': post_fit,
        'further_crossfit_DAG': graph, 'old_whole551_OOF_used_as_feature': False,
        'old3fold_control_not_a_paired5fold_comparison': True}
    write_json(folder/'system-record.json', record)
    return record
