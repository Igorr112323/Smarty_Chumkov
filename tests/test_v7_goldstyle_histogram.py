# SPDX-License-Identifier: MIT
"""Fabricated fact worlds + authored A strings only; no campaign payload IO."""
from copy import deepcopy
import re
import pytest
from spanver import v7_goldstyle as m
from spanver.v7_synthetic import world_pairs
from spanver.v7_span_style import length_statistics,combine_statistics,compare_statistics,span_statistics


def fitting_rows(lengths=(1,2,4,8,16,28,52,96,180)):
    result=[]
    for i,n in enumerate(lengths):
        fragment=' '.join(f'слово{j}' for j in range(n));left='' if i%2 else 'Верно. '
        answer=left+fragment+(' После верно.' if i%3 else '')
        result.append({'pair_id':f'authored-style-{i}','doc_id':f'authored-style-doc-{i}','split':'train',
            'document_text':f'Самостоятельный авторский контекст {i}.','model_output':answer,
            'spans':[{'start':len(left),'end':len(left)+len(fragment)-1,'text':fragment,'type':'contradiction'}]})
    return result


def replay(worlds=10):return [r for i in range(worlds) for r in world_pairs(771,i)]


def test_explicit_histogram_quotas_exact_lengths_and_both_error_scales_are_admission_criteria():
    own=fitting_rows();base=replay();rows,audit=m.adapt_replay(base,own,admitted_gold=own,excluded_ids=[])
    assert len(rows)==len(base)==120
    assert audit['length_acceptance_pass'] and not audit['donor_tail_clipped']
    criteria=audit['length_acceptance_criteria'];observed=audit['matched_output_span_words']['bins']
    assert criteria['matched_stratum_target_integer_quotas']=={k:observed[k] for k in criteria['matched_stratum_target_integer_quotas']}
    for mode in ('minimal_substitution','wholly_unsupported_10plus','partly_unsupported_10plus','multi_sentence'):
        assert audit['coverage_counts'][mode]>0
    assert audit['matched_output_span_words']['max']>96  # old donor cap removed, not silently clipped
    assert audit['matched_vs_own_A_style']['histogram_total_variation']<=criteria['quantization_total_variation_upper_bound']+1e-12
    assert not audit['minimal_control_included_in_gold_matching_claim']
    modes=set();has_independent_false_atoms=False
    for row in rows:
        m.validate_style_pair(row)
        if row['clean']:continue
        for unit in row['provenance']['style_units']:
            modes.add(unit['support_mode'])
            assert len(re.findall(r'\S+',row['model_output'][unit['start']:unit['end']+1]))==unit['target_words']==unit['actual_words']
            has_independent_false_atoms |= unit['support_mode']=='wholly_unsupported' and len({a['field'] for a in unit['atoms']})>=2
    assert has_independent_false_atoms and modes=={'minimal_substitution','wholly_unsupported','partly_unsupported'}


def test_no_global_C_T_or_outer_A_statistics_can_leak_into_an_inner_A_profile():
    own=fitting_rows();excluded=fitting_rows((400,500))
    for i,r in enumerate(excluded):
        r['pair_id']=f'authored-EXCLUDED-{i}';r['doc_id']=f'authored-EXCLUDED-doc-{i}'
        r['document_text']=f'Полностью отдельный исключённый авторский контекст {i}.'
    base=replay(2);all_rows=own+excluded;ids=[r['pair_id'] for r in excluded]
    result=m.adapt_replay(base,own,admitted_gold=all_rows,excluded_ids=ids)
    changed=deepcopy(excluded)
    for r in changed:r['spans']=[];r['model_output']='Иное НЕИСПОЛЬЗУЕМОЕ C/T содержание.'
    assert result==m.adapt_replay(base,own,admitted_gold=own+changed,excluded_ids=ids)
    with pytest.raises(ValueError,match='excluded C/T/inner'):
        m.adapt_replay(base,own+excluded,admitted_gold=all_rows,excluded_ids=ids)


def test_target_criteria_reject_a_short_only_corpus_instead_of_claiming_long_goldstyle():
    own=fitting_rows((1,2,2,1))
    with pytest.raises(ValueError,match='acceptance failed'):
        m.adapt_replay(replay(),own,admitted_gold=own,excluded_ids=[])


def test_independent_truth_check_rejects_supported_fake_error_and_wrong_counterfactual():
    own=fitting_rows();rows,_=m.adapt_replay(replay(2),own,admitted_gold=own,excluded_ids=[])
    bad=next(r for r in rows if not r['clean']);damaged=deepcopy(bad)
    damaged['provenance']['context_facts'][next(iter(damaged['provenance']['context_facts']))]['number']='AUTHORED-TAMPER'
    with pytest.raises(ValueError,match='grounding differs'):m.validate_style_pair(damaged)
    clean=deepcopy(next(r for r in rows if r['clean']));clean['spans']=[{'start':0,'end':0,'text':clean['model_output'][0],'type':'number'}]
    with pytest.raises(ValueError,match='labels differ'):m.validate_style_pair(clean)


def test_quantiles_are_exactly_aggregatable_with_empty_and_extreme_lengths():
    a=length_statistics([1,2,10]);b=length_statistics([12,180,200])
    merged=combine_statistics([a,b]);assert merged==length_statistics([1,2,10,12,180,200])
    assert merged['quantiles']['p50']==11 and merged['quantiles']['p90']==190
    assert merged['one_two_word_count']==2 and merged['ten_plus_word_count']==4
    assert length_statistics([])['quantiles']['p50'] is None
    assert compare_statistics(length_statistics([]),a)['histogram_total_variation'] is None
    with pytest.raises(ValueError):length_statistics([True])


def test_word_touch_vs_contract_endpoints_are_not_conflated_in_fragment_diagnostics():
    row={'pair_id':'authored-subword','model_output':'АБВГ','spans':[]}
    out=span_statistics([row],{'authored-subword':[{'start':1,'end':2,'text':'БВ'}]})
    assert out['FP']['word_tokens_touched']['mean']==1
    assert out['FP']['contract_covered_tokens']['mean']==0
