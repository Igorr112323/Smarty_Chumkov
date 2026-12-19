"""Fake registries/metadata only: gates must fail BEFORE any corpus operation."""
import copy
import json
from pathlib import Path

import pytest

from tools import run_auto_label_qc_v6 as runner
from tools.protocol_common import sha256


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False))


@pytest.fixture
def registered(tmp_path):
    pins = {}
    for name in runner.REQUIRED:
        path = tmp_path/name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('authored source placeholder, not corpus\n'); pins[name] = sha256(path)
    plan = {'schema':'v6-automatic-label-QC-plan-v1','cohort_pairs':250,'rule_codes':['R1','R2','R3','R4a','R4b'],
        'corpus_stages':['prepare'],'prepare_attempts':1,'annotation_provenance':'ai_assisted',
        'cohort_sha256':'a'*64,'guide_sha256':'b'*64,'files_sha256':pins,
        'transport_public_key':'data/v6_auto_transport.pub.pem','transport_public_key_sha256':pins['data/v6_auto_transport.pub.pem'],
        **{k:False for k in ('held_authorized','model_operations_authorized','VAL_quality_evaluation_authorized',
                            'human_annotation_claimed','TRAIN_admission_authorized')}}
    dump(tmp_path/runner.PLAN, plan)
    dump(tmp_path/'data/v6_next_preparation_approval.json', {'cohort_sha256':'a'*64,'guide_sha256':'b'*64})
    return tmp_path, plan


def fixtures_receipt(root):
    report = root/'docs/reports/v6-auto-evidence/fixtures.json'; dump(report, {'invented_tests_only':True})
    receipt = {'schema':'v6-automatic-QC-fixtures-receipt-v1','conclusion':'success','run_attempt':1,
        'plan_sha256':sha256(root/runner.PLAN),'corpus_opened':False,'tests':11,'failures':0,'errors':0,'skipped':0,
        'repeat_authorized':False,'report_path':report.relative_to(root).as_posix(),'report_sha256':sha256(report)}
    dump(root/runner.FIXTURES, receipt)
    return receipt


def test_registered_fixtures_allowed_but_missing_successful_test_receipt_blocks_corpus(registered):
    root, plan = registered
    assert runner.check_plan('fixtures', root=root) == plan
    with pytest.raises((ValueError, FileNotFoundError)): runner.check_plan('prepare', root=root)
    fixtures_receipt(root)
    assert runner.check_plan('prepare', root=root) == plan


@pytest.mark.parametrize('field,value', [('schema','human-v1'), ('cohort_pairs',249), ('annotation_provenance','human'),
    ('held_authorized',True), ('TRAIN_admission_authorized',True), ('model_operations_authorized',True),
    ('VAL_quality_evaluation_authorized',True), ('prepare_attempts',2), ('rule_codes',['R1']),
    ('cohort_sha256','c'*64), ('guide_sha256','d'*64)])
def test_unregistered_scope_and_cohort_substitution_refused_before_input_loading(registered, field, value):
    root, plan = registered
    own = copy.deepcopy(plan); own[field] = value; dump(root/runner.PLAN, own)
    with pytest.raises(ValueError): runner.check_plan('fixtures', root=root)


def test_plan_cannot_implicitly_hash_open_corpus_or_private_files(registered):
    root, plan = registered
    for forbidden in ('artifacts/invented.jsonl', 'Dataset/invented.json', '.private/key.pem', '../escape'):
        own = copy.deepcopy(plan); own['files_sha256'][forbidden] = '0'*64; dump(root/runner.PLAN, own)
        with pytest.raises(ValueError): runner.check_plan('fixtures', root=root)


def test_changed_rule_or_test_requires_new_successful_fixtures(registered):
    root, plan = registered; fixtures_receipt(root)
    path = root/'tools/label_qc_auto_v6.py'; path.write_text('changed authored rule')
    with pytest.raises(ValueError, match='pin changed'): runner.check_plan('prepare', root=root)


@pytest.mark.parametrize('field,value', [('failures',1), ('errors',1), ('skipped',1), ('tests',0),
    ('conclusion','failure'), ('plan_sha256','0'*64), ('corpus_opened',True), ('run_attempt',2)])
def test_unsuccessful_skipped_or_stale_fixture_evidence_blocks_corpus(registered, field, value):
    root, _ = registered; receipt = fixtures_receipt(root); receipt[field] = value; dump(root/runner.FIXTURES, receipt)
    with pytest.raises(ValueError): runner.check_plan('prepare', root=root)


def test_completed_or_dangling_terminal_receipt_cannot_be_repeated(registered):
    root, _ = registered; fixtures_receipt(root)
    target = root/runner.RECEIPT
    target.symlink_to(root/'does-not-exist')
    with pytest.raises(ValueError, match='repeated'): runner.check_plan('prepare', root=root)


def test_wrong_event_and_local_corpus_context_refused(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError): runner.context()
    monkeypatch.setenv('GITHUB_ACTIONS','true'); monkeypatch.setenv('GITHUB_EVENT_NAME','push')
    with pytest.raises(ValueError): runner.context()


def test_normalized_membership_inputs_and_splits_must_not_change():
    row = {'pair_id':'authored-only','split':'train','document_text':'Документ.', 'model_output':'Ответ.', 'spans':[]}
    assert runner.normalized_diff([row],[copy.deepcopy(row)],'train') == []
    for field, value in [('pair_id','changed'),('document_text','Изменено'),('model_output','Изменено'),('split','val')]:
        changed = dict(row); changed[field] = value
        with pytest.raises(ValueError): runner.normalized_diff([row],[changed],'train')


def test_exact_duplicate_conflicts_are_counted_not_resolved_or_voted():
    a = {'pair_id':'authored-a','document_text':'Д.', 'model_output':'Ответ.', 'spans':[]}
    b = dict(a, pair_id='authored-b', spans=[{'start':0,'end':4,'text':'Ответ','type':'unsupported_addition'}])
    before = copy.deepcopy([a,b]); result = runner.duplicate_audit([a,b])
    assert [a,b] == before and result['counts']['clean_positive_conflict_groups_UNCHANGED'] == 1
    assert result['new_automatic_conflict_resolution'] is False and result['model_voting_used'] is False


def test_workflow_exposes_no_unsealed_private_directory_and_has_a_fixture_gate():
    import yaml
    root = Path(__file__).resolve().parent.parent
    text = (root/'.github/workflows/v6-auto-label-qc.yml').read_text()
    workflow = yaml.safe_load(text)
    assert set(workflow['jobs']) == {'fixtures','prepare'}
    prepared = workflow['jobs']['prepare']
    assert 'workflow_dispatch' in prepared['if'] and "'prepare'" in prepared['if']
    commands = [step.get('run','') for step in prepared['steps']]
    guard = next(i for i,c in enumerate(commands) if '--stage guard' in c)
    assert all('--fingerprints' not in c for c in commands[:guard+1])
    uploads = [s['with']['path'] for s in prepared['steps'] if s.get('uses','').startswith('actions/upload-artifact@')]
    assert uploads == ['out/v6-auto-public/\nout/v6-auto-failure/\n']
    assert 'unsafe-eval' not in text


def test_actual_prospective_source_plan_matches_committed_files_without_corpus():
    assert runner.check_plan('fixtures')['annotation_provenance'] == 'ai_assisted'
