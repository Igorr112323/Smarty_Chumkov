# SPDX-License-Identifier: MIT
"""End-to-end authored-only selection fold, not real corpus/model/artifact IO."""
from copy import deepcopy

import numpy as np
import pytest

from tools import v7_wave7_selection as w,v7_selection_calibration as calibration,v7_selection_fit as fit
from tools.protocol_common import write_json
from tools.auto_v6_evidence import no_plaintext
from spanver import v7_selection_repair as repair
from spanver.v7_inputs import digest
from test_v7_selection_repair import fixture
from test_v7_wave2 import population,scores


def test_actual_authored_fold_heads_and_gate_remain_identical_when_outer_T_gold_changes(tmp_path,monkeypatch):
    pytest.importorskip('torch')
    from tools import v7_common_collect as old_audit,v7_learning as learning
    own,records,chain=fixture();by_id={r['pair_id']:r for r in population()}
    by_id.update({r['pair_id']:r for r in own});gold=list(by_id.values())
    refit={'inner_fold':None,'node':chain['refit_A'],
        'fit_gold_ids':{key:chain['A_fit_ids'] for key in ('encoder','lexical','idf')},
        'shared_pretrain_gold_labels_used':False,'scores':{'encoder':{},'lexical':{}},'native_lexical':{}}
    for pid in chain['refit_A']['predict_ids']:
        encoded,native=scores(by_id[pid]);refit['scores']['encoder'][pid]=encoded;refit['scores']['lexical'][pid]=deepcopy(encoded);refit['native_lexical'][pid]=native
    source=tmp_path/'authored-source';source.mkdir();matrix,_=repair.design(own,records)
    # The real CI reader independently authenticates/reconstructs the FULL saved
    # fusion matrix. This fixture substitutes only its transport/audit boundary.
    np.savez_compressed(source/'A-inner-matrix.npz',**{k:matrix[k] for k in ('vectors','labels','weights','coordinates','pair_offsets')})
    write_json(source/'raw-view-records.json',{'small':{'refit-A':refit,**{f'inner-{i}':r for i,r in enumerate(records)}}})
    write_json(source/'fold-result.json',{'all_pass':True,'AUTHORED':True})
    monkeypatch.setattr(old_audit,'audit_fold',lambda *args,**kwargs:({'all_pass':True},{},{},{}))
    monkeypatch.setattr(w.saved,'downloaded',lambda spec:source)
    monkeypatch.setattr(w.c,'artifacts',lambda _: {})
    staged=[];published=[]
    monkeypatch.setattr(w.c,'seal',lambda plan,path,name:staged.append((path,name)))
    def publish(report,name):no_plaintext(report);published.append(report)
    monkeypatch.setattr(w.c,'publish',publish)
    monkeypatch.setenv('GITHUB_RUN_ID','123');monkeypatch.setenv('GITHUB_SHA','a'*40);monkeypatch.setenv('GITHUB_RUN_ATTEMPT','1')
    monkeypatch.setenv('SPANVER_SOURCE_SHA','a'*40)  # Authored fixture only; keep both synthetic provenance SHAs aligned.
    for kind in ('ranker','gate'):monkeypatch.setitem(repair.CONFIG[kind],'updates',4)
    # A smaller AUTHORED threshold vector saves test time; production registration
    # still fixes all102 entries and tests the full factorized grid separately.
    monkeypatch.setattr(learning,'THRESHOLDS',(.25,.5,.75,None))
    plan={'saved_mixed_emissions':{'0':{'artifact':{'id':123},'run_id':12,'head_sha':'a'*40}},
          'frozen_profiles':{name:{'0':{'AUTHORED':name}} for name in ('frozen-TV0-e6','lexical-native-frozen')}}
    def frozen(spec,chain,by_id):
        from spanver.v7_candidate_stacking import decode_policy,CONFIGS
        policy={'threshold':.5,'decoder':CONFIGS[0]}
        values=refit['native_lexical'];predicted={pid:decode_policy(by_id[pid]['model_output'],values[pid],policy) for pid in chain['outer_target_ids']}
        return values,CONFIGS[0],{'AUTHORED':True},predicted
    monkeypatch.setattr(w.saved,'fold_inputs',frozen)
    results=[];heads=[]
    for index in range(2):
        root=tmp_path/f'authored-run-{index}';monkeypatch.setattr(w,'OUT',root)
        if index:
            gold=deepcopy(gold)
            for row in gold:
                if row['pair_id'] in chain['outer_target_ids']:row['spans']=[]
        monkeypatch.setattr(w,'load_gold',lambda plan:(gold,{'contract':{'AUTHORED':True}}))
        result=w.fold(plan,0);results.append(result)
        heads.append({kind:(root/'selection-fold'/f'{kind}-fit/head.json').read_bytes() for kind in ('ranker','gate')})
        assert result['actual_new_head_fits']['ranker']['actual_updates']==4
        assert result['actual_new_head_fits']['gate']['actual_updates']==4
        assert result['new_encoder_lexical_IDF_teacher_or_old_meta_fits']==0
        for kind in ('ranker','gate'):assert fit.audit(root/'selection-fold'/f'{kind}-fit')[0]['complete_schedule']
        actual_audit=w.audit_selection_fold(plan,root/'selection-fold',0,gold)
        assert actual_audit['all_pass'] and actual_audit['C_grid_audit']['all_original_C_counts_reconstructed']
        assert actual_audit['new_fits_or_threshold_fallbacks']==0
        if index==0:
            import json
            packet=root/'selection-fold'
            for filename,value,reason in (
                ('A-pair-order.json',list(reversed(chain['A_fit_ids'])),'own-A examples'),
                ('C-T-gate-probabilities.json',{pid:0. if probability>.5 else 1. for pid,probability in json.loads((packet/'C-T-gate-probabilities.json').read_text()).items()},'portable committed heads'),
                ('C-selected-policies.json',{},'saved own-C order/policies'),
                ('metrics/row-order.json',list(reversed(chain['outer_target_ids'])),'own-T per-pair')):
                path=packet/filename;unchanged=path.read_bytes();write_json(path,value)
                with pytest.raises(ValueError,match=reason):w.audit_selection_fold(plan,packet,0,gold)
                path.write_bytes(unchanged)
        assert set(result['arms'])==set(calibration.specs())|{'frozen-TV0-e6','lexical-native-frozen'}
    assert heads[0]==heads[1]
    assert results[0]['actual_new_head_fits']['ranker']['final_tensor_sha256']==results[1]['actual_new_head_fits']['ranker']['final_tensor_sha256']
    assert results[0]['arms']['frozen-TV0-e6']['metrics']!=results[1]['arms']['frozen-TV0-e6']['metrics']
    assert len(published)==2 and len(staged)==2
