# SPDX-License-Identifier: MIT
"""Authored teacher score cases, no claim about the old15 actual failures."""
from copy import deepcopy
import math

import pytest

from spanver import v7_self_score_qc as q,v7_self_training as old
from tools.auto_v6_evidence import no_plaintext


def score():return {'offsets':[[0,2],[3,5]],'probabilities':[.99,.99]}
def row():return {'pair_id':'authored-QC','split':'train','label_source':'unlabeled','unlabeled_NOT_negative':True,'spans':[],'model_output':'ab cd'}


def test_valid_original_scores_remain_valid_under_unchanged_teacher_mask():
    value=score();before=deepcopy(value)
    report=q.diagnose('ab cd',value)
    assert report['eligible_unchanged_scores'] and not report['quarantine'] and not report['fatal']
    assert old._teacher_mask('ab cd',value)[1:]==(.99,.99)
    assert value==before


@pytest.mark.parametrize('bad,kind',[(float('nan'),'NaN'),(float('inf'),'positive_infinity'),(-float('inf'),'negative_infinity')])
def test_nonfinite_probability_is_an_explicit_whole_row_quarantine_not_clipping(bad,kind):
    value=score();value['probabilities'][1]=bad
    report=q.diagnose('ab cd',value)
    assert report['class_counts']=={q.NONFINITE:1} and report['quarantine'] and not report['fatal']
    assert report['native_diagnostic_examples'][0]['nonfinite_kind']==kind
    assert not math.isfinite(value['probabilities'][1])
    with pytest.raises(ValueError,match='finite ordered'):old._teacher_mask('ab cd',value)


@pytest.mark.parametrize('mutation',['empty','missing_tail','mismatched_lengths','uncovered_middle'])
def test_all_truncation_shapes_are_accounted_and_no_scores_invented(mutation):
    value=score()
    if mutation=='empty':value={'offsets':[],'probabilities':[]}
    elif mutation=='missing_tail':value={'offsets':[[0,2]],'probabilities':[.99]}
    elif mutation=='mismatched_lengths':value['probabilities'].pop()
    else:value['offsets']=[[0,1],[3,5]]
    before=deepcopy(value);report=q.diagnose('ab cd',value)
    assert report['quarantine'] and not report['fatal'] and q.INCOMPLETE in report['class_counts']
    assert value==before
    with pytest.raises(ValueError):old._teacher_mask('ab cd',value)


@pytest.mark.parametrize('mutation,expected',[
    ('overlap','TEACHER_OFFSETS_OVERLAP_OR_UNORDERED'),('unordered','TEACHER_OFFSETS_OVERLAP_OR_UNORDERED'),
    ('outside','TEACHER_OFFSET_NOT_INTEGER_OR_OUT_OF_BOUNDS'),('bool_offset','TEACHER_OFFSET_NOT_INTEGER_OR_OUT_OF_BOUNDS'),
    ('nonnumeric','TEACHER_PROBABILITY_NONNUMERIC'),('bool_probability','TEACHER_PROBABILITY_NONNUMERIC'),
    ('finite_range','TEACHER_FINITE_PROBABILITY_OUT_OF_RANGE'),('schema','TEACHER_SCORE_SCHEMA_INVALID')])
def test_other_guard_disjuncts_are_diagnosed_NOT_silently_repaired_or_called_NaN(mutation,expected):
    value=score()
    if mutation=='overlap':value['offsets']=[[0,4],[3,5]]
    elif mutation=='unordered':value['offsets'].reverse()
    elif mutation=='outside':value['offsets'][0]=[-1,2]
    elif mutation=='bool_offset':value['offsets'][0]=[False,2]
    elif mutation=='nonnumeric':value['probabilities'][0]='nan'
    elif mutation=='bool_probability':value['probabilities'][0]=True
    elif mutation=='finite_range':value['probabilities'][0]=1.01
    else:del value['offsets']
    report=q.diagnose('ab cd',value)
    assert expected in report['class_counts'] and report['fatal'] and not report['quarantine']
    assert q.NONFINITE not in report['class_counts']


def test_nan_does_not_conceal_unordered_offsets_as_a_quarantinable_row():
    value=score();value['probabilities'][0]=float('nan');value['offsets'].reverse()
    report=q.diagnose('ab cd',value)
    assert report['fatal'] and not report['quarantine'] and q.NONFINITE in report['class_counts']


def test_either_teacher_rejects_whole_parent_and_reports_all_teachers_not_just_first_error():
    values={teacher:score() for teacher in old.CONFIG['teachers']}
    values[old.CONFIG['teachers'][0]]['probabilities'][0]=float('inf')
    values[old.CONFIG['teachers'][1]]['probabilities'].pop()
    report=q.row_decision(row(),values,old.CONFIG['teachers'])
    assert report['quarantine'] and not report['fatal']
    assert set(report['teachers'])==set(old.CONFIG['teachers'])
    assert {key for value in report['teachers'].values() for key in value['class_counts']}=={q.NONFINITE,q.INCOMPLETE}
    no_plaintext(q.POLICY)


@pytest.mark.parametrize('mutation',['val','gold','pseudo','already_labelled','one_teacher'])
def test_no_gold_or_closed_rows_can_be_removed_under_input_score_QC(mutation):
    original=row();values={teacher:score() for teacher in old.CONFIG['teachers']}
    if mutation=='val':original['split']='val'
    elif mutation in ('gold','pseudo'):original['label_source']=mutation
    elif mutation=='already_labelled':original['spans']=[{'start':0,'end':1}]
    else:values.pop(old.CONFIG['teachers'][0])
    with pytest.raises(ValueError):q.row_decision(original,values,old.CONFIG['teachers'])


def test_policy_keeps_every_scientific_minimum_and_no_frozen_reader_or_teacher_fit_change():
    assert q.POLICY['quarantine_classes']==[q.NONFINITE,q.INCOMPLETE]
    assert not q.POLICY['finite_out_of_range_clipping']
    assert not q.POLICY['frozen_teacher_mask_decoder_evaluator_tokenizer_windows_and_checkpoint_readers_changed']
    assert old.CONFIG['minimum_isolated_unlabeled_pool']==2048 and old.CONFIG['minimum_selected_per_own_A']==512
    assert old.CONFIG['minimum_token_confidence']==.90 and old.CONFIG['minimum_mean_token_confidence']==.95
