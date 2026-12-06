from spanver.span_confidence import fit, probability
from tools.tune_type_thresholds import decoded


def test_isotonic_blocks_are_pooled_observed_precision_not_handwritten_points():
    observed=[(.3,1),(.3,0),(.5,1),(.7,0),(.9,1)]
    payload=fit(observed,.75)
    assert sum(b['total']for b in payload['blocks'])==len(observed)
    assert sum(b['correct']for b in payload['blocks'])==sum(y for _,y in observed)
    for block in payload['blocks']:
        assert block['empirical_precision']==block['correct']/block['total']
        assert block['confidence']==(len(observed)*block['empirical_precision']+.75)/(len(observed)+1)
    values=[probability(i/1000,payload)for i in range(1001)]
    assert values==sorted(values)
    assert min(values[700:])>0


def test_sparse_zero_hit_bin_is_explicitly_smoothed_with_measured_train_prior():
    payload=fit([(.8,0),(.9,0)],.6)
    assert payload['blocks'][0]['empirical_precision']==0
    assert 0<probability(.85,payload)<.3
    assert payload['total_prior_observations']==1 and payload['prior_split']=='train'


def test_type_plus_margin_is_applied_before_greedy_selection(monkeypatch):
    from spanver import ranker,boundaries
    monkeypatch.setattr(ranker,'decoder_config',lambda:{'gate':0})
    monkeypatch.setattr(boundaries,'config',lambda:{'max_spans':1,'snap_mode':'none','merge_gap_tokens':2,'min_tokens':1})
    pair={'model_output':'Сумма равна 200 рублей.'}
    def row(start,end,risk,family):
        return {'start':start,'end':end,'risk':risk,'precision_type':family,'text':pair['model_output'][start:end+1],'features':[0]*17}
    high=row(0,len(pair['model_output'])-1,.60,'entity')
    low=row(12,14,.50,'number')
    table={'rows':[high,low],'config':{},'gate':0,'gate_probability':1}
    result=decoded(pair,table,{'entity':.59,'number':.45},.02)
    assert len(result)==1 and result[0]['start']==12
    assert table['rows']==[high,low]


def test_calibration_labels_follow_the_frozen_greedy_matcher(monkeypatch):
    from tools import calibrate_span_confidence as tool
    monkeypatch.setattr(tool.ranker,'score_candidates',lambda *a:{})
    monkeypatch.setattr(tool.precision,'apply',lambda *a:{})
    spans=[{'start':0,'end':7,'risk':.8,'type':'number'}, {'start':0,'end':7,'risk':.7,'type':'number'}]
    monkeypatch.setattr(tool,'decoded',lambda *a:spans)
    pair={'pair_id':'unit','model_output':'200 слов в строке.','document_text':'Документ.',
          'spans':[{'start':0,'end':7,'type':'number'}]}
    observations,report=tool.observe([pair],{'thresholds':{},'margin':.01})
    assert observations==[(.8,1),(.7,0)]
    assert report['span_level']['tp']==1 and report['span_level']['fp']==1


def test_runtime_decoder_has_no_shared_threshold_fallthrough():
    import pytest
    from spanver.ranker import decode_candidates
    rows=[{'start':0,'end':6,'text':'Сумма.','risk':.99,'precision_type':'entity','features':[0]*17},
          {'start':8,'end':10,'text':'200','risk':.5,'precision_type':'number','features':[0]*17}]
    table={'rows':rows,'config':{},'gate':0,'gate_probability':1}
    result=decode_candidates(table,threshold=.999,type_thresholds={'entity':.99,'number':.4},margin=.01)
    assert len(result)==1 and result[0]['start']==8
    with pytest.raises(ValueError,match='missing decision threshold'):
        decode_candidates(table,type_thresholds={'number':.4},margin=.01)


def test_default_fresh_outputs_empirical_confidence():
    from spanver.module import verify,confidence
    from spanver.span_confidence import probability
    result=verify('Мастерская изготовила 430 рам.', 'Мастерская изготовила 340 рам.')
    assert result['spans']
    for span in result['spans']:
        assert span['confidence']==probability(span['risk'])>0
    assert confidence(.8)==.8  # explicit historical fallback is no longer anchored at .98


def test_current_joint_decoder_observations_use_its_selected_coordinates_not_max1(monkeypatch):
    from tools import calibrate_span_confidence as tool
    from spanver import ensemble, multispan
    answer = 'Первый учебный блок. Второй учебный блок.'
    from spanver.module import sentence_spans
    units = sentence_spans(answer)
    evidence = {'content_words': 4, 'aligned_content_recall': .8, 'operator_difference': True,
                'role_difference': False, 'explicit_kind': 'contradiction'}
    rows = [{'start': 0, 'end': len(answer)-1, 'risk': .99, 'precision_type':'contradiction','precision_evidence':evidence}]
    rows += [{'start':l,'end':r,'risk':.95,'precision_type':'contradiction','precision_evidence':evidence} for l,r in units]
    monkeypatch.setattr(tool.ranker,'score_candidates',lambda *_:{'rows':rows,'gate_probability':1.})
    monkeypatch.setattr(tool.precision,'apply',lambda table,*_:table)
    policy = {'decoder':multispan.EVIDENCE3, 'primary_length_power':0., 'split_coverage':.8,
              'split_min_alignment':.5,'split_risk_drop':.15,'secondary_strength':1.,'minimum_novel_words':2.,
              'minimum_content_words':2,'addition_support_cutoff':.9,'gate':0.,'margin':.01,
              'thresholds':dict.fromkeys(ensemble.FAMILIES,.3)}
    pair = {'pair_id':'unit','model_output':answer,'document_text':'Учебный документ.',
            'spans':[{'start':l,'end':r} for l,r in units]}
    observations, report = tool.observe([pair],policy)
    assert observations == [(.95,1),(.95,1)]
    assert report['span_level']['tp']==2 and report['span_level']['fp']==report['span_level']['fn']==0
