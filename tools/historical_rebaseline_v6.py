"""Join archived public rows and newly measured OOF, never evaluate a corpus."""
import copy


def join(inventory, selection):
    if (inventory.get('schema') != 'v6-historical-rebaseline-inventory-v1'
            or selection.get('schema') != 'v6-contract40-selection-v1' or selection.get('VAL_used_for_selection') is not False):
        raise ValueError('explicit historical inventory and honest-selection report required')
    primary = selection['uncertainty']['primary_document_source_components']['arms']
    result = copy.deepcopy(inventory)
    for r in result['rows']:
        name = r['reconstruction_arm']
        if name is None:
            r['honest_rebaseline_status'] = 'NOT_MEASURED_no_substituted_score'
            continue
        if name not in selection['OOF_arms'] or name not in primary:
            raise ValueError('missing registered historical reconstruction arm: '+name)
        r['honest_rebaseline_result'] = {'arm':name, 'population':'TRAIN gold551 honest outer OOF; not historical VAL150',
            'metrics':selection['OOF_arms'][name]['OOF'], 'uncertainty':primary[name],
            'policy_selection':'disjoint inner TRAIN calibration; hard tokenFPR .40, .35 only tie preference',
            'exact_historical_model_reproduced':False, 'threshold_only_bias_estimate':None}
        r['honest_rebaseline_status'] = 'measured_conservative_recipe_reconstruction_NOT_matched_bias_ablation'
    result['selection_run'] = selection['provenance']['run_id']
    result['all_requested_historical_candidates_honestly_rebaselined'] = all(r['honest_rebaseline_result'] is not None for r in result['rows'])
    return result


def _ci(stats, level):
    s = stats[level]
    return f"{s['point']:.6f} [{s['CI95_percentile'][0]:.6f}; {s['CI95_percentile'][1]:.6f}]"


def markdown(report):
    lines = ['# Исторический re-baseline: честный OOF — основной, VAL-selected — selection-inflated', '',
        '**Не matched threshold-only ablation.** Old VAL150 и новый OOF551 различаются выборкой, TRAIN population, '
        'augmentation, head scope, бюджетом и recipe. Разность чисел не измеряет причинный размер selection bias.', '',
        '| Историческая строка | Основной honest OOF F1 [document95%CI] | Honest tokenFPR [95%CI] | Исторический VAL F1 [доступный CI], selection-inflated | Ограничение |',
        '|---|---|---|---|---|']
    for r in report['rows']:
        honest = r['honest_rebaseline_result']; historical = f"{r['historical_SpanF1']:.6f}"
        if r['historical_CI']:
            historical = _ci(r['historical_CI'], 'SpanF1')
        else: historical += ' [CI отсутствует для точной строки]'
        f1 = _ci(honest['uncertainty'],'SpanF1') if honest else '**не измерено**'
        fpr = _ci(honest['uncertainty'],'tokenFPR') if honest else '—'
        lines.append('| '+ ' | '.join((r['historical_id'],f1,fpr,historical,r['comparability_limit'].replace('|','/'))) +' |')
    lines += ['', f"Честно измеренные recipe-reconstruction rows: {sum(r['honest_rebaseline_result'] is not None for r in report['rows'])}/{len(report['rows'])}. "
              '**Не объявлять весь исторический re-baseline завершённым**, пока missing rows не имеют допустимого протокола/данных. '
              'Frozen full-TRAIN supervised model нельзя подставить вместо OOF refit.', '',
              'CI условны на fixed fits/policies/labels; не включают annotation noise или повторный model/recipe selection. '
              'Контрольные старые studies не перезапускались. Held не открыт; product/speed status не изменён.', '']
    return '\n'.join(lines)
