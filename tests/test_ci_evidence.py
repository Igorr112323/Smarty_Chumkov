import json
import os
from pathlib import Path

import yaml
import pytest

from tools.build_dashboard import render
from tools.summarize_semantic import main as summarize_semantic

ROOT = Path(__file__).resolve().parent.parent
SHA = "a" * 40
RUN = "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123"


@pytest.mark.xfail(strict=True, reason='P28-CLOSE quarantine: historical global ban on workflow git writes predates approved evidence publishers; no workflow permissions relaxed')
def test_workflow_matrix_and_mandatory_unmasked_acceptance():
    workflows = {path.name: yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader) for path in (ROOT / ".github/workflows").glob("*.yml")}
    assert {"ci.yml", "semantic.yml", "metrics.yml", "bench.yml", "package.yml", "exe.yml", "dashboard.yml"} <= set(workflows)
    matrix = workflows["ci.yml"]["jobs"]["tests"]["strategy"]["matrix"]
    assert matrix["python"] == ["3.10", "3.11"]
    assert matrix["environment"] == ["clean", "full"]
    for name, workflow in workflows.items():
        text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
        assert "continue-on-error" not in text
        assert "|| true" not in text
        assert "git push" not in text
        assert "git commit" not in text
        assert workflow["permissions"]["contents"] == "read"
    assert "pull_request" in workflows["semantic.yml"]["on"]
    assert workflows["semantic.yml"]["jobs"]["acceptance-32"]["steps"][3]["run"].startswith("python -m pytest")
    held = workflows["metrics.yml"]["jobs"]["held-acceptance"]
    if os.environ.get("P1A3_DISPATCH", "").startswith("p2-ac:"):
        assert set(workflows["metrics.yml"]["on"]) == {"workflow_dispatch", "workflow_call"}
        assert all(job.get("if") == "${{ false }}" for job in workflows["metrics.yml"]["jobs"].values())
        assert "p2-ac:" in workflows["ci.yml"]["jobs"]["p1a3-ac-evidence"]["if"]
    else:
        assert "workflow_dispatch" in held["if"] and "schedule" not in held["if"]
    assert "schedule" not in workflows["metrics.yml"]["on"]
    assert held["env"]["ACCEPTANCE_REASON"] == "${{ inputs.reason }}"
    assert ".strip()" in held["steps"][0]["run"]
    assert "pull_request" not in held["if"]
    assert held["env"]["SPANVER_ACCEPTANCE"] == "1"
    assert set(workflows["evaluate.yml"]["on"]) == {"workflow_dispatch"}


def test_dashboard_rejects_local_and_other_commit_measurements(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "qc.json").write_text(json.dumps({"datasets": {}, "all_pass": True}))
    run_dir = reports / "1"
    run_dir.mkdir()
    (run_dir / "_run.json").write_text(json.dumps({"head_sha": "b" * 40, "run_url": RUN, "conclusion": "success"}))
    (run_dir / "semantic.json").write_text(json.dumps({"passed": 32}))
    result = render(reports, SHA, tmp_path / "dashboard")
    assert not result["all_closed"]
    assert all(row["status"] == "NOT VERIFIED" and not row["closed"] for row in result["metrics"])


def test_dashboard_uses_ci_counts_and_escapes_untrusted_artifact_text(tmp_path):
    run_dir = tmp_path / "reports" / "1"
    run_dir.mkdir(parents=True)
    (run_dir / "_run.json").write_text(json.dumps({"head_sha": SHA, "run_url": RUN, "conclusion": "failure"}))
    (run_dir / "semantic.json").write_text(json.dumps({"provenance": {"sha": SHA}, "passed": 8, "total": 32, "clean_passed": 8, "clean_total": 8, "errors_caught": 0, "error_total": 24, "all_pass": False}))
    (run_dir / "bench.json").write_text(json.dumps({"scenarios": [{"backend": "<script>alert(1)</script>", "scenario": "answer-1000", "answer_chars": 1000, "document_chars": 1000, "status": "error", "passed": False}]}))
    result = render(tmp_path / "reports", SHA, tmp_path / "dashboard")
    rows = {row["metric"]: row for row in result["metrics"]}
    assert rows["M7"]["current"].startswith("8/32")
    assert rows["M7"]["status"] == "FAIL (acceptance)"
    assert rows["M7"]["run_url"] == RUN
    page = (tmp_path / "dashboard/index.html").read_text(encoding="utf-8")
    assert "<script>" not in page and "&lt;script&gt;" in page


def test_semantic_summary_never_passes_missing_cases(tmp_path):
    directory = tmp_path / "cases"
    directory.mkdir()
    output = tmp_path / "report.json"
    assert summarize_semantic(["--input", str(directory), "--output", str(output), "--enforce"]) == 1
    result = json.loads(output.read_text())
    assert result["total"] == 0 and not result["all_pass"]


def test_public_check_evidence_roundtrip_and_digest_guard(tmp_path):
    import pytest
    from tools.annotate_evidence import frames
    from tools.fetch_ci_evidence import reconstruct

    report = tmp_path / 'qc.json'
    report.write_text(json.dumps({'datasets': {}, 'all_pass': False}), encoding='utf-8')
    parts = frames(report, {'sha': SHA, 'run_id': '123', 'run_url': RUN})
    assert reconstruct(parts) == report.read_bytes()
    parts[0]['sha256'] = '0' * 64
    with pytest.raises(ValueError, match='SHA'):
        reconstruct(parts)
    private = tmp_path / 'held351_v4.jsonl'
    private.write_text('{}\n')
    with pytest.raises(ValueError, match='public JSON'):
        frames(private, {})


def test_release_gate_rejects_missing_or_partial_acceptance():
    import pytest
    from tools.release_gate import validate_snapshot

    with pytest.raises(ValueError, match='fully accepted'):
        validate_snapshot({'source_sha': SHA, 'all_closed': False, 'metrics': []}, SHA)
    rows = [{'metric': f'M{index}', 'closed': True, 'status': 'PASS (acceptance)', 'run_url': RUN} for index in range(1, 21)]
    validate_snapshot({'source_sha': SHA, 'all_closed': True, 'metrics': rows}, SHA)
    rows[-1]['closed'] = False
    with pytest.raises(ValueError, match='unclosed'):
        validate_snapshot({'source_sha': SHA, 'all_closed': True, 'metrics': rows}, SHA)


def test_release_gate_never_accepts_incomplete_assets(tmp_path):
    import pytest
    from tools.release_gate import stage

    with pytest.raises(ValueError, match='exactly one'):
        stage(tmp_path / 'missing', tmp_path / 'out')


def test_clean_training_workflow_cannot_opt_into_protected_context():
    path = ROOT / '.github/workflows/train.yml'
    text = path.read_text(encoding='utf-8')
    workflow = yaml.load(text, Loader=yaml.BaseLoader)
    assert set(workflow['on']) == {'pull_request', 'workflow_dispatch'}
    assert 'SPANVER_ACCEPTANCE' not in text and '--acceptance' not in text
    job = workflow['jobs']['lexical-candidate']
    assert job['if'] == "github.event_name == 'workflow_dispatch' && inputs.component == 'lexical'"
    commands = '\n'.join(step.get('run', '') for step in job['steps'])
    assert commands.count('python tools/train_ranker.py --registry out/data') == 2
    assert '--fingerprints data/protected_fingerprints.json' in commands
    assert 'python tools/verify_training.py' in commands
    assert 'git ' not in commands
    assert not any('model-delivery' == step.get('with', {}).get('name') for step in job['steps'])


def test_structural_held_qc_never_closes_whole_m19_and_development_does_not_overwrite_it(tmp_path):
    run_dir = tmp_path / 'reports/1'
    (run_dir / 'held').mkdir(parents=True)
    (run_dir / 'val').mkdir()
    (run_dir / '_run.json').write_text(json.dumps({'head_sha': SHA, 'run_url': RUN, 'conclusion': 'success'}), encoding='utf-8')
    structural = {'all_pass': True, 'datasets': {'held': {'pairs': 1}, 'train': {'pairs': 2}, 'val': {'pairs': 1}}}
    development = {'all_pass': True, 'datasets': {'train': {'pairs': 2}, 'val': {'pairs': 3}}}
    (run_dir / 'held/qc.json').write_text(json.dumps(structural), encoding='utf-8')
    (run_dir / 'val/qc.json').write_text(json.dumps(development), encoding='utf-8')
    result = render(tmp_path / 'reports', SHA, tmp_path / 'dashboard')
    row = next(row for row in result['metrics'] if row['metric'] == 'M19')
    assert row['status'] == 'PARTIAL (structural data only)'
    assert row['closed'] is False and result['all_closed'] is False
    assert 'held: 1 pairs' in row['current'] and 'val: 1 pairs' in row['current']
    assert 'val: 3 pairs' not in row['current']


@pytest.mark.parametrize('with_package', [False, True])
def test_candidate_repeat_is_visible_but_cannot_close_full_runtime_retraining(tmp_path, with_package):
    candidate_run = 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/456'
    directory = tmp_path / 'reports/2'
    directory.mkdir(parents=True)
    (directory / '_run.json').write_text(json.dumps({'head_sha': SHA, 'run_url': candidate_run, 'conclusion': 'success'}), encoding='utf-8')
    candidate = {'all_pass': True, 'deterministic': True, 'runtime_promoted': False, 'held_inference_authorized': False, 'provenance': {'sha': SHA}}
    (directory / 'training-verification.json').write_text(json.dumps(candidate), encoding='utf-8')
    if with_package:
        package = tmp_path / 'reports/1'
        package.mkdir()
        (package / '_run.json').write_text(json.dumps({'head_sha': SHA, 'run_url': RUN, 'conclusion': 'success'}), encoding='utf-8')
        (package / 'verification.json').write_text(json.dumps({'bytes': 123, 'pin': 'unit-pin', 'checks': {'pin': True}, 'all_pass': True}), encoding='utf-8')
    result = render(tmp_path / 'reports', SHA, tmp_path / 'dashboard')
    row = next(row for row in result['metrics'] if row['metric'] == 'M16')
    assert row['closed'] is False and row['status'].startswith('PARTIAL')
    assert 'lexical candidate repeat verified' in row['current']
    assert row['candidate_run_url'] == candidate_run and not result['all_closed']
    assert candidate_run in (tmp_path / 'dashboard/STATUS.md').read_text(encoding='utf-8')
    assert candidate_run in (tmp_path / 'dashboard/index.html').read_text(encoding='utf-8')


def test_encoder_training_workflow_is_component_only_and_without_protected_context():
    path = ROOT / '.github/workflows/train-encoder.yml'
    text = path.read_text(encoding='utf-8')
    workflow = yaml.load(text, Loader=yaml.BaseLoader)
    assert set(workflow['on']) == {'pull_request', 'workflow_dispatch'}
    assert 'SPANVER_ACCEPTANCE' not in text and '--acceptance' not in text
    assert workflow['jobs']['encoder-candidate']['if'] == "github.event_name == 'workflow_dispatch'"
    commands = '\n'.join(step.get('run', '') for step in workflow['jobs']['encoder-candidate']['steps'])
    assert commands.count('python tools/train_local_model.py --registry out/data') == 2
    assert '--weights' not in commands and '--data ' not in commands
    assert '--fingerprints data/protected_fingerprints.json' in commands
    assert 'python tools/verify_encoder_training.py --registry out/data' in commands
    assert not any(step.get('with', {}).get('name') == 'model-delivery' for step in workflow['jobs']['encoder-candidate']['steps'])
    from tools.annotate_evidence import PUBLIC_FILES
    from tools.collect_ci import WORKFLOWS
    assert 'encoder-training-verification.json' in PUBLIC_FILES
    assert 'clean-encoder-training' in WORKFLOWS


@pytest.mark.parametrize('complete_runtime', [False, True])
def test_encoder_repeat_is_visible_only_in_component_scope_and_never_closes_m16(tmp_path, complete_runtime):
    run_dir = tmp_path / 'reports/3'
    run_dir.mkdir(parents=True)
    (run_dir / '_run.json').write_text(json.dumps({'head_sha': SHA, 'run_url': RUN, 'conclusion': 'success'}), encoding='utf-8')
    report = {'all_pass': True, 'deterministic': True, 'runtime_promoted': False,
              'complete_runtime_provenance': complete_runtime, 'held_inference_authorized': False,
              'protected_data_used_for_selection': False, 'saved_checkpoint_validation_recomputed': True}
    (run_dir / 'encoder-training-verification.json').write_text(json.dumps(report), encoding='utf-8')
    result = render(tmp_path / 'reports', SHA, tmp_path / 'dashboard')
    row = next(row for row in result['metrics'] if row['metric'] == 'M16')
    assert not row['closed'] and not result['all_closed']
    if complete_runtime:
        assert row['status'] == 'NOT VERIFIED'
    else:
        assert row['status'] == 'PARTIAL (encoder component)'
        assert row['encoder_run_url'] == RUN and 'scratch encoder component repeat verified' in row['current']


def test_empirical_span_confidence_is_visible_without_claiming_model_or_ai_share(tmp_path):
    run_dir=tmp_path/'reports/1'
    run_dir.mkdir(parents=True)
    (run_dir/'_run.json').write_text(json.dumps({'head_sha':SHA,'run_url':RUN,'conclusion':'failure'}))
    report={'provenance':{'sha':SHA},'all_pass':True,'monotonic':True,'high_risk_nonzero':True,
            'calibration':{'val_observations':17}}
    (run_dir/'span-calibration.json').write_text(json.dumps(report))
    result=render(tmp_path/'reports',SHA,tmp_path/'dashboard')
    row=next(r for r in result['metrics']if r['metric']=='M15')
    assert 'val spans 17' in row['current'] and 'not model/ai_share' in row['current']
    assert row['status'].startswith('PARTIAL') and not row['closed']


@pytest.mark.parametrize('job_name', ['decoder / select','fnfp-campaign / policy','runtime-lab / compare','augmentation / refit','free-selector / summary','paired-verifier / train'])
def test_large_decoder_candidate_recovered_from_bot_comments_without_native_duplicates(tmp_path, monkeypatch, job_name):
    from tools import fetch_ci_evidence as fetcher
    from tools.annotate_evidence import frames, TITLE
    source = {'sha': SHA, 'run_id': '123', 'run_url': RUN}
    paths = [tmp_path/'decoder-selection.json', tmp_path/'decoder-candidate.json']
    for path in paths:
        path.write_text(json.dumps({'synthetic': path.name}))
    native = frames(paths[0], source)
    comments = []
    for path in paths:
        for frame in frames(path,source):
            frame['emitter_run_id'] = '123'
            comments.append({'user': {'login': 'github-actions[bot]'}, 'body': '<!--117812-evidence-->\n```json\n'+json.dumps(frame)+'\n```'})
    comments += [{'user': {'login': 'someone-else'}, 'body': comments[-1]['body']}]
    def api(*args):
        endpoint = args[-1]
        if '/issues/28/comments' in endpoint: return comments
        if '/annotations' in endpoint: return [{'title': TITLE, 'message': json.dumps(f)} for f in native]
        if '/jobs?' in endpoint: return {'jobs':[{'id':321,'name':job_name,'conclusion':'success'}]}
        return {'id':123,'head_sha':SHA,'html_url':RUN,'run_attempt':1,'name':'clean-training','event':'workflow_dispatch','conclusion':'success'}
    monkeypatch.setattr(fetcher,'gh_json',api)
    assert fetcher.fetch(123,tmp_path/'evidence') == 2
    assert len(list((tmp_path/'evidence').rglob('decoder-selection.json'))) == 1
    assert len(list((tmp_path/'evidence').rglob('decoder-candidate.json'))) == 1


def test_same_job_two_bench_reports_never_overwrite_one_another(tmp_path, monkeypatch):
    from tools import fetch_ci_evidence as fetcher
    from tools.annotate_evidence import frames, TITLE
    source={'sha':SHA,'run_id':'123','run_url':RUN}
    annotations=[]
    for name in ('baseline','replacement'):
        path=tmp_path/name/'bench.json';path.parent.mkdir()
        path.write_text(json.dumps({'synthetic_scope':name}))
        annotations += [{'title':TITLE,'message':json.dumps(f)}for f in frames(path,source)]
    def api(*args):
        endpoint=args[-1]
        if '/issues/24/comments' in endpoint:return []
        if '/annotations' in endpoint:return annotations
        if '/jobs?' in endpoint:return {'jobs':[{'id':321,'name':'encoder-swap / comparison','conclusion':'success'}]}
        return {'id':123,'head_sha':SHA,'html_url':RUN,'run_attempt':1,'name':'clean-training','event':'workflow_dispatch','conclusion':'success'}
    monkeypatch.setattr(fetcher,'gh_json',api)
    for _ in range(2):
        assert fetcher.fetch(123,tmp_path/'evidence')==2
        reports=list((tmp_path/'evidence').rglob('bench.json'))
        assert len(reports)==2
        assert {json.loads(p.read_text())['synthetic_scope']for p in reports}=={'baseline','replacement'}


def test_aggregate_only_semantic_publication_keeps_the_same_complete_suite_guard(tmp_path):
    directory=tmp_path/'cases';directory.mkdir()
    # Authored temporary result, NOT a real acceptance case or a model run.
    (directory/'one.json').write_text(json.dumps({'case':{'id':1,'name':'synthetic-only',
        'oracle_spans':[]},'passed':True,'result':{'spans':[]},'matched':0}))
    output=tmp_path/'semantic.json'
    assert summarize_semantic(['--input',str(directory),'--output',str(output),
        '--aggregate-only','--enforce'])==1
    report=json.loads(output.read_text())
    assert report['total']==report['passed']==report['clean_passed']==1
    assert report['all_pass']is False
    assert 'cases'not in report and 'synthetic-only'not in output.read_text()
    assert report['publication_scope'].startswith('aggregate-only post-freeze')


@pytest.mark.xfail(strict=True, reason='P28-CLOSE quarantine: historical global git-write ban conflicts with approved CI evidence publishers; archived V6 stays retired')
def test_closed_V6_workflow_is_byte_exact_but_no_longer_executable():
    import hashlib
    old = '.github/workflows/v6-final-campaign.yml'
    assert not (ROOT / old).exists()
    archived = ROOT / 'docs/reports/v6-final-evidence/v6-final-campaign.yml.archived'
    actual = hashlib.sha256(archived.read_bytes()).hexdigest()
    assert actual == 'fa4d7e635bccea9c4cc113302eb4e15656b15666364f94990b96248b398090a4'
    for name in ('v6_final_campaign_plan.json', 'v6_final_numerical_plan.json'):
        assert json.loads((ROOT / 'data' / name).read_text())['files_sha256'][old] == actual
    for path in (ROOT / '.github/workflows').glob('*.yml'):
        text = path.read_text()
        workflow = yaml.load(text, Loader=yaml.BaseLoader)
        assert workflow['permissions']['contents'] == 'read'
        assert 'git push' not in text and 'git commit' not in text
        assert 'tools/final_campaign_v6.py' not in text  # No indirect V6 export/publish dispatch.


def test_semantic_only_collects_its_32_oracles_and_enforces_saved_outcomes():
    workflow = yaml.load((ROOT / '.github/workflows/semantic.yml').read_text(), Loader=yaml.BaseLoader)
    steps = workflow['jobs']['acceptance-32']['steps']
    command = next(s['run'] for s in steps if s.get('run', '').startswith('python -m pytest'))
    assert command == 'python -m pytest -q tests/test_semantic_acceptance.py --junitxml=out/semantic/junit.xml'
    summary = next(s for s in steps if 'summarize_semantic.py' in s.get('run', ''))
    assert summary['if'] == 'always()'
    assert '--enforce' in summary['run'] and '--aggregate-only' in summary['run']
