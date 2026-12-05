"""Authored policy/metric mechanics; no corpus or real model quality runs."""
import copy
import pytest
from spanver import ensemble
from tools import operating_point, reassess_heads
from tools.campaign_fnfp import Evaluator


def record(f1=.42,fpr=.2,old=0,multi=0):
    return {'val':{'span_level':{'f1':f1,'recall':.5,'precision':.4,'tp':20,'fp':10,'fn':20},
                   'token_level':{'fpr':fpr}},
            'dev':{'old':{'passed':old,'total':28},'multi':{'passed':multi,'total':20}}}


def test_val_objective_has_no_inherited_f1_or_dev_feasibility_bit():
    low=record(.42,old=28,multi=20);higher=record(.44,old=0,multi=0)
    evaluator=object.__new__(Evaluator);evaluator.floor=record(.9)
    assert evaluator.key(higher)>evaluator.key(low)
    assert evaluator.feasible(low) and evaluator.feasible(higher)
    assert operating_point.objective(record(.6,.36))>operating_point.objective(low)


def test_budget_does_not_stop_a_search_trajectory_and_is_still_final():
    good=record(.48,.34);over=record(.6,.8)
    assert operating_point.objective(over,0)>operating_point.objective(good,0)
    evaluator=object.__new__(Evaluator)
    assert not evaluator.feasible(over) and evaluator.feasible(good)


def test_grid_represents_both_sides_and_all_types_even_near_zero():
    p={'margin':.01,'thresholds':dict.fromkeys(ensemble.FAMILIES,.3)}
    tables={'toy':{'rows':[{'risk':.4,'precision_type':'number'},
                           {'risk':0.,'precision_type':'entity'}]}}
    values=operating_point.score_grid([{'pair_id':'toy'}],tables,p,'number')
    assert min(values)+p['margin']==0
    assert any(c+p['margin']<.4 for c in values)
    assert any(c+p['margin']>.4 for c in values)
    assert max(values)+p['margin']>1


@pytest.mark.parametrize('protected',[False,True])
def test_archived_head_lab_refuses_before_any_io(monkeypatch,protected):
    monkeypatch.setenv('GITHUB_ACTIONS','true'if protected else'false')
    monkeypatch.setenv('GITHUB_EVENT_NAME','workflow_dispatch')
    if protected:monkeypatch.setenv('SPANVER_ACCEPTANCE','1')
    else:monkeypatch.delenv('SPANVER_ACCEPTANCE',raising=False)
    monkeypatch.setattr(reassess_heads,'run',lambda a:pytest.fail('forbidden IO'))
    with pytest.raises(SystemExit)as error:
        reassess_heads.main(['--group','original','--feature-cache','never-read'])
    assert error.value.code==2


def test_multistart_search_returns_budget_winner_without_reading_dev_or_legacy_floor(monkeypatch):
    from tools import campaign_fnfp
    class Toy:
        def __init__(self,val,dev,tables,base):self.calls=0
        def measure(self,p):
            self.calls+=1
            score=.3+.1*(p['thresholds']['number']<.2)+.12*(p['thresholds']['entity']<.2)
            return record(score,.3,old=0,multi=0)
    monkeypatch.setattr(campaign_fnfp,'Evaluator',Toy)
    base={'margin':.01,'thresholds':dict.fromkeys(ensemble.FAMILIES,.9)}
    original=copy.deepcopy(base)
    tables={'toy':{'rows':[{'risk':.1,'precision_type':f}for f in ensemble.FAMILIES]}}
    policy,result,receipt=operating_point.search([{'pair_id':'toy'}],[],tables,base,cap=2,global_cap=2)
    assert result['val']['span_level']['f1']==pytest.approx(.52)
    assert result['dev']['old']['passed']==0
    assert receipt['inherited_floor_used'] is False and receipt['dev_used_in_objective'] is False
    assert receipt['pareto_curve'] and len(receipt['threshold_stability'])==6
    assert base==original
