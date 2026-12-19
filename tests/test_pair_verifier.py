"""Authored joint-input/security mechanics, never real corpus/model quality."""
import copy
import hashlib
import json
from pathlib import Path
import pytest
from spanver import model_features, pair_verifier
from tools import train_pair_verifier


def encode(text):return [ord(c)%100+10 for c in text]


def test_joint_inputs_keep_segment_ids_and_every_claim_window():
    text='А'*205
    builder=pair_verifier.Inputs(encode,1,2,'Документ. ')
    windows=builder.for_fragment(text)
    assert len(windows)==3
    recovered=[]
    for ids,types in windows:
        start=types.index(1)
        assert ids[0]==1 and ids[start-1]==ids[-1]==2
        assert set(types[:start])=={0} and set(types[start:])=={1}
        assert start-2<=pair_verifier.DOC_TOKENS
        recovered+=list(ids[start:-1])
    assert recovered==encode(text)


def test_batch_reuse_preserves_all_original_rows_and_is_only_per_request():
    answer='Учебный ответ.'
    rows=[{'start':0,'end':len(answer)-1}for _ in range(50)]
    calls=[]
    def forward(batch):calls.append(len(batch));return [.7]*len(batch)
    for _ in range(2):
        builder=pair_verifier.Inputs(encode,1,2,'Учебный документ.')
        scores,stats=pair_verifier.score_rows(rows,answer,builder,forward)
        assert scores==[.7]*50 and stats['candidate_rows']==50
        assert stats['unique_joint_inputs_encoded']==1 and stats['unique_tokenizations']==1
    assert calls==[1,1]


def test_blend_is_additional_feature_and_does_not_mutate_other_columns():
    original={'rows':[{'start':0,'end':3,'risk':.8,'precision_type':'number','head_vector':[1,2]}]}
    saved=copy.deepcopy(original);result=pair_verifier.blend(original,[.2],.25)
    assert result['rows'][0]['risk']==pytest.approx(.65)
    assert result['rows'][0]['paired_risk']==.2
    assert result['rows'][0]['head_vector']==[1,2] and original==saved
    with pytest.raises(ValueError):pair_verifier.blend(original,[],.2)


def bound(tmp_path):
    folder=tmp_path/'verifier';folder.mkdir()
    for name in pair_verifier.FILES:(folder/name).write_text('authored-'+name)
    specification={'schema':pair_verifier.SCHEMA,'directory':'verifier','beta':.1,
                   'files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in folder.iterdir()}}
    return folder,specification


def test_auxiliary_hash_and_membership_are_revalidated_before_torch(tmp_path):
    folder,spec=bound(tmp_path)
    pair_verifier.verify_files(tmp_path/'head.json',spec)
    (folder/'model.pt').write_text('tampered same path')
    with pytest.raises(model_features.ModelUnavailable,match='SHA'):
        pair_verifier.verify_files(tmp_path/'head.json',spec)
    (folder/'extra.json').write_text('{}')
    with pytest.raises(model_features.ModelUnavailable,match='membership'):
        pair_verifier.bound_files(tmp_path/'head.json',spec)


@pytest.mark.parametrize('directory',['..','../elsewhere','/tmp/escape','.',''])
def test_auxiliary_cannot_escape_head_artifact_folder(tmp_path,directory):
    folder,spec=bound(tmp_path);spec['directory']=directory
    with pytest.raises(model_features.ModelUnavailable):pair_verifier.bound_files(tmp_path/'head.json',spec)


def test_auxiliary_symlink_never_reaches_code_loading(tmp_path):
    folder,spec=bound(tmp_path)
    target=tmp_path/'external';target.write_text('external')
    (folder/'model.pt').unlink();(folder/'model.pt').symlink_to(target)
    with pytest.raises(model_features.ModelUnavailable,match='non-aliased'):
        pair_verifier.verify_files(tmp_path/'head.json',spec)


def test_candidate_sampling_uses_only_gold_overlap_and_stable_train_ids():
    pair={'pair_id':'authored-train','split':'train','model_output':'abc def ghi',
          'document_text':'authored','spans':[{'start':4,'end':6}]}
    rows=[{'start':i,'end':i+2}for i in (0,4,8)]
    tables={pair['pair_id']:{'rows':rows}}
    selected=train_pair_verifier.select_candidates([pair],tables)
    assert len(selected)==3 and sum(r['label']for r in selected)==1
    assert selected==train_pair_verifier.select_candidates([pair],tables)
    with pytest.raises(ValueError):train_pair_verifier.select_candidates([dict(pair,split='val')],tables)


@pytest.mark.parametrize('protected',[False,True])
def test_pair_training_refuses_local_and_protected_before_any_io(monkeypatch,protected):
    monkeypatch.setenv('GITHUB_ACTIONS','true'if protected else'false')
    monkeypatch.setenv('GITHUB_EVENT_NAME','workflow_dispatch')
    if protected:monkeypatch.setenv('SPANVER_ACCEPTANCE','1')
    else:monkeypatch.delenv('SPANVER_ACCEPTANCE',raising=False)
    monkeypatch.setattr(train_pair_verifier,'run',lambda _:pytest.fail('forbidden corpus IO'))
    with pytest.raises(SystemExit)as e:train_pair_verifier.main(['--feature-cache','not-opened'])
    assert e.value.code==2
