# SPDX-License-Identifier: MIT
"""Authored text/probabilities only, not a claim about campaign quality."""
from copy import deepcopy
import re
import pytest
from spanver import v7_decoding as d
from spanver import v7_candidate_stacking as native
from tools.v7_diagnostics import policy_predictions


def scored(answer,values):return {'offsets':[m.span() for m in re.finditer(r'\S+',answer)],'probabilities':values}


def config(scope='clause',*,gap=4,minimum=3,boundary='none',cap=64):
    return {'pooling':'word_mean','min_span_tokens':minimum,'merge_gap_tokens':gap,
            'merge_scope':scope,'boundary_scope':boundary,'max_span_tokens':cap}


def test_clause_scale_merge_reduces_authored_fragmentation_but_short_candidate_remains():
    answer='А Б В Г Д Е Ж';s=scored(answer,[.9,.1,.1,.9,.1,.1,.9])
    raw=d.decode_policy(answer,s,{'threshold':.5,'decoder':dict(d.BASE_DECODER)})
    merged=d.decode_policy(answer,s,{'threshold':.5,'decoder':config()})
    assert len(raw)==3 and all(len(x['text'].split())==1 for x in raw)
    assert len(merged)==1 and merged[0]['text']==answer
    assert dict(d.BASE_DECODER) in d.DECODER_GRID and d.BASE_DECODER['min_span_tokens']==1


def test_explicit_scopes_control_comma_sentence_and_paragraph_crossings():
    answer='А, Б. В\nГ\n\nД';s=scored(answer,[.9]*5)
    spans=[{'start':m.start(),'end':m.end()-1,'text':m.group()} for m in re.finditer(r'\S+',answer)]
    # Direct per-token inputs: a raw contiguous positive run would already span
    # all units; new merges never invent a prohibition on an existing long run.
    clause=d.postprocess_spans(answer,spans,config(minimum=1))
    sentence=d.postprocess_spans(answer,spans,config('sentence',minimum=1))
    paragraph=d.postprocess_spans(answer,spans,config('paragraph',minimum=1))
    assert [x['text'] for x in clause]==['А,','Б.','В','Г','Д']
    assert [x['text'] for x in sentence]==['А, Б.','В','Г','Д']
    assert [x['text'] for x in paragraph]==['А, Б. В\nГ','Д']


def test_input_only_sentence_expansion_keeps_unicode_and_honors_A_size_guard():
    answer='Верно. 📎 А Б В Г Д. После.';values=scored(answer,[.1,.1,.1,.9,.1,.1,.1,.1])
    policy={'threshold':.5,'decoder':config('sentence',minimum=3,boundary='sentence')}
    got=d.decode_policy(answer,values,policy)
    assert [s['text'] for s in got]==['📎 А Б В Г Д.']
    assert all(s['text']==answer[s['start']:s['end']+1] for s in got)
    policy['decoder']['max_span_tokens']=3
    assert d.decode_policy(answer,values,policy)==[]


def test_A_grid_uses_no_T_statistics_and_optimized_C_grid_matches_exact_decoder():
    text=' '.join(['Авторское']*48)
    row_A={'pair_id':'authored-A','split':'train','model_output':text,'spans':[{'start':0,'end':len(text)-1,'text':text}]}
    configs,audit=d.goldstyle_decoder_grid([row_A]);assert len(configs)<=44
    assert audit['input_unit_size_cap_words']==48 and audit['A_p25_half_minimum_candidate']==20
    assert not audit['C_T_or_global551_used_for_style_fit'] and audit['raw_min1_candidate_preserved']
    answer='А 12, Б В. Г Д Е Ж';row={'model_output':answer};s=scored(answer,[.9,.1,.9,.1,.9,.1,.9,.1])
    candidates=[{'threshold':t,'decoder':dict(c)} for c in configs for t in (0.,.5,1.,None)]
    assert list(policy_predictions(row,s,candidates))==[d.decode_policy(answer,s,p) for p in candidates]
    assert any(c.get('merge_scope')=='paragraph' for c in configs)
    with pytest.raises(ValueError):d.goldstyle_decoder_grid([{**row_A,'split':'val'}])


def test_native_candidates_can_expand_merge_then_apply_clause_minimum():
    text='А Б В Г Д Е Ж';A={'pair_id':'authored-A','split':'train','model_output':text,
                         'spans':[{'start':0,'end':len(text)-1,'text':text}]}
    configs,audit=native.goldstyle_decoder_grid([A]);assert len(configs)<=32
    config_one=next(c for c in configs if 'unit_decoder' in c and c['unit_decoder']['boundary_scope']=='sentence'
                    and c['unit_decoder']['min_span_tokens']==6)
    assert native.decode_policy(text,{'coordinates':[[4,4]],'probabilities':[.9]}, {'threshold':.5,'decoder':config_one})[0]['text']==text
    untouched=deepcopy(native.CONFIGS)
    assert all(c in configs for c in untouched) and audit['original_native_NMS_grid_retained']


@pytest.mark.parametrize('bad',[{'merge_gap_tokens':9},{'min_span_tokens':True},{'merge_scope':'gold-boundary'},
                                 {'max_span_tokens':300},{'boundary_scope':'gold-type-router'}])
def test_no_silent_scope_or_bounds_fallback(bad):
    c={**config(),**bad}
    with pytest.raises(ValueError):d.decode_policy('А',scored('А',[.9]),{'threshold':.5,'decoder':c})
