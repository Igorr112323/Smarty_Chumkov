# SPDX-License-Identifier: MIT
"""Classify teacher-score failures before confidence admission; never repair.

Only nonfinite probabilities or explicitly incomplete/truncated score streams
are whole-row quarantine classes. Unknown/non-numeric, unordered/invalid offsets
and finite out-of-range scores are diagnosed separately and remain fatal. The
frozen teacher-mask/confidence/window readers are not weakened or substituted.
"""
from collections import Counter
import math

NONFINITE='QC_TEACHER_NONFINITE_PROBABILITY'
INCOMPLETE='QC_TEACHER_INCOMPLETE_OR_TRUNCATED_SCORE_STREAM'
FATAL=('TEACHER_SCORE_SCHEMA_INVALID','TEACHER_OFFSET_NOT_INTEGER_OR_OUT_OF_BOUNDS',
       'TEACHER_OFFSETS_OVERLAP_OR_UNORDERED','TEACHER_PROBABILITY_NONNUMERIC',
       'TEACHER_FINITE_PROBABILITY_OUT_OF_RANGE')
POLICY={'schema':'v7-wave7-self-explicit-score-QC-v1','quarantine_classes':[NONFINITE,INCOMPLETE],
    'whole_original_row_for_either_teacher':True,'finite_out_of_range_clipping':False,
    'imputation_normalization_truncation_or_invented_scores':False,
    'unclassified_or_non_score_errors_swallowed':False,'fatal_diagnoses':list(FATAL),
    'minimum_pool_confidence_agreement_class_drift_and_selected_own_A_minima_unchanged':True,
    'exact_raw_score_values_and_examples_native_CI_only':True,
    'frozen_teacher_mask_decoder_evaluator_tokenizer_windows_and_checkpoint_readers_changed':False}


def diagnose(answer,score):
    """Complete diagnostic, not the old compound error message guessed as NaN."""
    if not isinstance(answer,str) or not answer.strip():raise ValueError('unchanged substantive original answer required')
    classes=Counter();examples=[]
    def event(kind,**extra):
        classes[kind]+=1
        if sum(e['class']==kind for e in examples)<3:examples.append({'class':kind,**extra})
    if not isinstance(score,dict) or not {'offsets','probabilities'}<=set(score) or not isinstance(score['offsets'],(list,tuple)) or not isinstance(score['probabilities'],(list,tuple)):
        event(FATAL[0]);return _result(classes,examples)
    offsets,probabilities=score['offsets'],score['probabilities']
    if not offsets or len(offsets)!=len(probabilities):event(INCOMPLETE,offset_count=len(offsets),probability_count=len(probabilities))
    previous=0;coverage=set();confident_tokens=0
    for i,offset in enumerate(offsets):
        if (not isinstance(offset,(list,tuple)) or len(offset)!=2 or any(type(x) is not int for x in offset)
                or not 0<=offset[0]<offset[1]<=len(answer)):
            event(FATAL[1],token_index=i);continue
        a,b=offset
        if a<previous:event(FATAL[2],token_index=i,left=a,right=b,previous_right=previous)
        previous=b;coverage.update(j for j in range(a,b) if not answer[j].isspace());confident_tokens+=bool(answer[a:b].strip())
    for i,value in enumerate(probabilities):
        if isinstance(value,bool) or not isinstance(value,(int,float)):event(FATAL[3],token_index=i,value_type=type(value).__name__)
        elif not math.isfinite(value):event(NONFINITE,token_index=i,nonfinite_kind='NaN' if math.isnan(value) else 'positive_infinity' if value>0 else 'negative_infinity')
        elif not 0<=value<=1:event(FATAL[4],token_index=i,value=value)
    missing={i for i,ch in enumerate(answer) if not ch.isspace()}-coverage
    if missing or not confident_tokens:event(INCOMPLETE,uncovered_nonspace_count=len(missing),first_positions=sorted(missing)[:3])
    return _result(classes,examples)


def _result(classes,examples):
    names=set(classes);fatal=bool(names&set(FATAL))
    return {'class_counts':dict(sorted(classes.items())),'quarantine':bool(names&{NONFINITE,INCOMPLETE}) and not fatal,
            'fatal':fatal,'eligible_unchanged_scores':not names,'native_diagnostic_examples':examples}


def row_decision(row,teacher_scores,teachers):
    if row.get('split')!='train' or row.get('label_source')!='unlabeled' or row.get('unlabeled_NOT_negative') is not True or row.get('spans')!=[]:
        raise ValueError('QC may exclude only original unannotated TRAIN, never gold or pseudo rows')
    if set(teacher_scores)!=set(teachers):raise ValueError('both actual saved-teacher score streams required')
    values={teacher:diagnose(row['model_output'],teacher_scores[teacher]) for teacher in teachers}
    fatal=any(v['fatal'] for v in values.values());quarantine=not fatal and any(v['quarantine'] for v in values.values())
    return {'decision':'FATAL_UNAUTHORIZED_TEACHER_SCORE_CLASS' if fatal else 'WHOLE_ROW_SCORE_QC_QUARANTINE' if quarantine else 'eligible_unchanged_original_teacher_scores',
            'fatal':fatal,'quarantine':quarantine,'teachers':values}
