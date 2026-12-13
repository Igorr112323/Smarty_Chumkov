"""Synthetic raw matrices, artifact lists and journals, no campaign/corpus IO."""
from copy import deepcopy
from pathlib import Path
import json
import numpy as np
import pytest
from spanver import v7_common_meta as m, v7_system_fusion as fusion
from tools import v7_common_collect as c, v7_next_common_wave as io
from tools.protocol_common import write_json,sha256
from test_v7_wave2 import records_fixture,scores
from test_v7_wave5 import fixture as fusion_fixture


@pytest.mark.parametrize('lane',m.LANES)
def test_actual_authored240_meta_fits_only_excluded_inner_A_and_portable_json(lane):
    rows,chain,records=records_fixture();by_id={r['pair_id']:r for r in rows};fitting=[by_id[i] for i in chain['A_fit_ids']]
    head,matrix=m.fit(fitting,records,lane)
    assert head['iterations_completed']==240 and head['parameters']==fusion.PARAMETERS
    assert matrix['weights'].sum()==pytest.approx(len(fitting)) and not head['C_or_T_used_for_fit']
    encoder={r['pair_id']:scores(r)[0] for r in fitting};lexical={r['pair_id']:scores(r)[1] for r in fitting}
    result=m.apply(fitting,encoder,lexical,json.loads(json.dumps(head)))
    assert set(result)==set(encoder)
    bad=deepcopy(records);bad[0]['fit_gold_ids']['idf'].append(bad[0]['node']['predict_ids'][0])
    with pytest.raises(ValueError): m.fit(fitting,bad,lane)


def test_saved_mixed_head_is_adoptable_without_any_fit_and_matrix_tampering_fails(tmp_path):
    variant='mixed-gbm-base-boundary';fitting,views,system=fusion_fixture(variant)
    head,matrix=fusion.fit_meta(fitting,views,system,variant)
    write_json(tmp_path/'head.json',head);np.savez_compressed(tmp_path/'A-inner-matrix.npz',**matrix)
    witness={'outer_fold':0,'phase':'actual_meta_fit_completed','iterations_completed':240,'C_or_T_used_for_fit':False,
        'head_sha256':sha256(tmp_path/'head.json'),'matrix_sha256':sha256(tmp_path/'A-inner-matrix.npz')}
    write_json(tmp_path/'actual-meta-fit.json',witness)
    actual,restored=c.verify_existing_mixed(tmp_path,variant,0,complete=False)
    assert actual==witness and restored==head
    (tmp_path/'A-inner-matrix.npz').write_bytes(b'AUTHORED-TAMPER')
    with pytest.raises(ValueError,match='head/matrix'):c.verify_existing_mixed(tmp_path,variant,0,complete=False)


def test_prefix_availability_is_not_a_completed_fit_or_permission_to_refit(tmp_path,monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID','101')
    available={io.fit_name('legal',0,'inner-0',0):{}}
    monkeypatch.setattr(io,'artifacts',lambda _:available)
    write_json(tmp_path/'stage-result.json',{'complete_schedule':False,'section':0})
    monkeypatch.setattr(io,'current_artifact',lambda *_:tmp_path)
    with pytest.raises(ValueError,match='completed schedules'):c.completed_fit({},'legal',0,'inner-0',tmp_path)
    available[io.fit_name('legal',0,'inner-0',2)]={}
    with pytest.raises(ValueError,match='contiguous'):c.completed_fit({},'legal',0,'inner-0',tmp_path)


def test_inherit_every_raw_journal_and_manifest_but_never_duplicate_checkpoint_tensors(tmp_path):
    before=tmp_path/'before';after=tmp_path/'after'
    for file in c.HISTORY_FILES:
        p=before/'fit'/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(('AUTHORED-'+file).encode())
    (before/'fit/checkpoint/state.pt').write_bytes(b'AUTHORED-STATE-MUST-STAY-IN-ORIGINAL-ARTIFACT')
    c.inherit_history(before,after,0)
    assert sorted(p.relative_to(after/'history/0/fit').as_posix() for p in (after/'history/0/fit').rglob('*') if p.is_file())==sorted(c.HISTORY_FILES)
    assert not list(after.rglob('state.pt'))


def test_rebuilt_fusion_matrix_matches_frozen_fit_without_an_estimator_refit():
    from tools.v7_common_science import fusion_design
    variant='mixed-gbm-small-base-boundary';fitting,views,system=fusion_fixture(variant)
    _,matrix=fusion.fit_meta(fitting,views,system,variant)
    records={view:{f'inner-{i}':r for i,r in enumerate(values)} for view,values in views.items()}
    systems={f'inner-{i}':r for i,r in enumerate(system)}
    expected=fusion_design(fitting,records,systems,variant)
    assert set(expected)==set(matrix)
    for k in expected:np.testing.assert_array_equal(matrix[k],expected[k])
