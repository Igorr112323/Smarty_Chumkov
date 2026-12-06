import pytest
from spanver import ensemble
from tools import train_model_head as trainer


def policy(max_spans=2):
    return {'thresholds': {f:.5 for f in ensemble.FAMILIES}, 'margin': .01, 'gate':0.,
            'max_spans':max_spans,'secondary_threshold':.8,'nms_iou':.1,'alpha':.25}


def test_multiple_independent_high_score_candidates_are_not_capped_at_one():
    rows=[{'start':0,'end':15,'risk':.95,'precision_type':'entity'},
          {'start':20,'end':35,'risk':.9,'precision_type':'number'},
          {'start':40,'end':55,'risk':.7,'precision_type':'scope'}]
    assert len(ensemble.decode({'rows':rows,'gate_probability':1.},policy()))==2
    assert len(ensemble.decode({'rows':rows,'gate_probability':1.},policy(1)))==1


def test_type_thresholds_filter_before_nms_without_scalar_fallthrough():
    p=policy();p['thresholds']['entity']=.99
    rows=[{'start':0,'end':10,'risk':.95,'precision_type':'entity'},
          {'start':0,'end':10,'risk':.9,'precision_type':'number'}]
    assert ensemble.decode({'rows':rows,'gate_probability':1.},p)[0]['type']=='number'


def test_each_token_channel_is_aggregated_from_only_overlapping_tokens():
    rows=[{'start':0,'end':4,'values':[.2,.8,-.4,1.,0.]},
          {'start':6,'end':10,'values':[.6,.2,.4,0.,1.]}]
    first=ensemble.token_summary(rows,0,4)
    assert first[:4]==[.2,.2,.2,0.]
    assert first[12:]==[1.,1.,1.,0.,0.,0.,0.,0.]
    assert ensemble.token_summary(rows,6,10)[-4:]==[1.,1.,1.,0.]


def test_training_entrypoint_refuses_local_before_any_registry_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(trainer,'load_registry',lambda *a,**k:pytest.fail('must not read data locally'))
    with pytest.raises(SystemExit) as e:
        trainer.main([])
    assert e.value.code==2
