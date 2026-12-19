"""Synthetic checks: automated disagreement is never a human annotation ceiling."""
from copy import deepcopy
import pytest
from spanver import v7_annotation_diagnostics as d
from tools.v7_wave6_diagnostics import document_variant


def row():
    return {'pair_id':'authored-only','split':'train','document_text':'В вымышленной заметке указано только 15 единиц условного груза.',
        'model_output':'Итог 16 единиц.','spans':[{'start':5,'end':6,'text':'16','type':'number'}]}


def test_rule_is_gold_blind_and_reports_literal_not_entailment():
    r=row(); original=deepcopy(r)
    predicted=d.rule_predictions(r)
    assert predicted==r['spans']
    assert d.rule_predictions({**r,'spans':[]})==predicted and r==original
    assert 'NOT_entailment' in d.CONFIG['rules'] and not d.CONFIG['gold_relabeling']


def test_exact_automated_agreement_cannot_be_called_human_human_or_ceiling():
    r=row(); values={r['pair_id']:r['spans']}
    result=d.summary([r],values,values,changed={r['pair_id']:True})
    assert result['gold_vs_rule']['span_IoU_0_5_F1']==1
    assert result['gold_vs_rule']['token_Cohen_kappa_automated_views_only']==1
    assert result['human_human_agreement'] is result['proven_annotation_ceiling'] is None
    assert not result['ceiling_0_45_to_0_50_supported_by_this_analysis']
    assert result['original_gold_spans_retained']==1


def test_missing_coverage_or_changed_gold_coordinates_fails_not_navigation_to_relabeling():
    r=row()
    with pytest.raises(ValueError,match='coverage'): d.agreement([r],{}, {})
    with pytest.raises(ValueError,match='coordinates'): d.agreement([r],{r['pair_id']:[{'start':5,'end':7,'text':'16'}]},{r['pair_id']:[]})


def test_document_only_perturbation_preserves_answer_and_gold_without_using_gold_to_choose_unit():
    r=row(); calls=[]
    def rewrite(text):
        calls.append(text);return [text.replace('вымышленной','условной')]
    variant,audit=document_variant(r,rewrite)
    other,other_audit=document_variant({**r,'spans':[]},rewrite)
    assert audit['changed'] and variant['model_output']==r['model_output'] and variant['spans']==r['spans']
    assert variant['document_text']==other['document_text'] and audit==other_audit
    assert not audit['gold_spans_used_for_unit_selection'] and not audit['semantic_validity_human_reviewed']


def test_failed_paraphrase_is_visible_as_unchanged_not_as_fake_agreement_coverage():
    r=row(); variant,audit=document_variant(r,lambda _:[])
    assert variant==r and not audit['changed']
    result=d.summary([r],{r['pair_id']:[]},{r['pair_id']:[]},changed={r['pair_id']:False})
    assert result['paraphrase_changed_pairs']==0 and result['paraphrase_unchanged_pairs']==1
    assert result['gold_vs_frozen_model']['span_IoU_0_5_F1']==0
