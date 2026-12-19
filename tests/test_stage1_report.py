"""Authored editorial tests; no corpus, model, training, or new measurement."""
import ast
import copy
from pathlib import Path
import pytest
from tools import stage1_report as r


def metric():
    return {'span_level':{'tp':2,'fp':1,'fn':1,'tn':None,'f1':.6,'precision':.6,'recall':.6,'fpr':None},
            'token_level':{'tp':2,'fp':1,'fn':1,'tn':4,'f1':.6,'fpr':.2}}


def stats():
    return {'SpanF1':{'point':.6,'CI95_percentile':[.4,.8]},'tokenFPR':{'point':.2,'CI95_percentile':[.1,.4]}}


def synthetic_sources():
    s={'noise':{'pair_bootstrap':{'arms':{}}}}
    for group in ('phaseS','curriculum','oof','contract','qc','final_silver','final_stack'):
        names=[f'authored-{i}' for i in range(50)] if group=='phaseS' else ['fresh_common_control'] if group=='curriculum' else ['authored']
        key='arms' if group in {'phaseS','curriculum','final_silver','final_stack'} else 'OOF_arms'
        s[group]={key:{name:{'val' if group in {'phaseS','curriculum'} else 'OOF':metric()} for name in names}}
        if group=='phaseS':s['noise']['pair_bootstrap']['arms']={name:stats() for name in names}
        elif group=='curriculum':s[group]['uncertainty']={'control':stats()}
        else:s[group]['primary_uncertainty' if group=='qc' else 'uncertainty']={'primary_document_source_components':{'arms':{name:stats() for name in names}}}
    s['adapter']={'cells':[{'adapter_weight':0.,'val':metric()},{'adapter_weight':.1,'val':metric()}]}
    s['encoder177']={'val':metric()};s['paired']={'best_positive':{'val':metric()}}
    return s


def test_catalog_copies_metrics_without_recomputing_them():
    s=synthetic_sources();before=copy.deepcopy(s);rows=r.catalog(s)
    assert len(rows)>=50 and s==before
    assert rows[0]['metric']==metric()
    assert rows[0]['F1_CI']==[.4,.8] and rows[0]['FPR_CI']==[.1,.4]
    assert all('refit' not in row['unit'] for row in rows)


def test_zero_weight_adapter_not_an_active_success():
    rows=r.catalog(synthetic_sources())
    active=[row for row in rows if row['group']=='V2 adapter']
    assert len(active)==1 and 'beta=0.1' in active[0]['configuration']
    assert active[0]['F1_CI'] is None


def test_own_historical_CI_not_invented_from_noise_control():
    rows=r.catalog(synthetic_sources())
    for row in rows:
        if row['group'] in {'V2 adapter','V3 encoder','V5 genuine CE'}:
            assert row['F1_CI'] is None and row['FPR_CI'] is None


def test_less_than50_measured_configurations_is_not_padded():
    s=synthetic_sources();s['phaseS']['arms']={'authored-0':{'val':metric()}}
    with pytest.raises(ValueError,match='50'):r.catalog(s)


def test_complete_matrix_and_scoped_closures():
    text,items=r.matrix({}, {15:{'state':'closed'},26:{'state':'closed'},25:{'state':'open'}})
    assert len(items)==54
    names={i['id'] for i in items}
    assert {f'M{i}' for i in range(1,21)}<=names
    assert {f'D{i}' for i in range(1,13)}<=names
    assert {f'I{i}' for i in range(1,11)}<=names
    assert {f'ТЗ{i}' for i in range(1,10)}<=names
    assert 'CLOSED SCOPED' in text and 'CLOSED STRUCTURAL' in text
    assert 'ЖДЁТ PERMISSIONS' in text
    assert next(i for i in items if i['id']=='M8')['tracker_state']=='closed'
    assert next(i for i in items if i['id']=='M19')['tracker_state']=='closed'


def test_all_requirement_evidence_names_are_registered():
    registry=r.load(r.ROOT/'data/stage1_requirements.json')
    for item in registry['items']:
        assert item['evidence_sources']
        assert set(item['evidence_sources'])<=set(r.SOURCES)|{'modern'}
        assert item['scope_and_remaining']


def test_technical_spec_not_replaced_by_pair_F1():
    registry=r.load(r.ROOT/'data/stage1_requirements.json')
    item=next(i for i in registry['items'] if i['id']=='ТЗ6')
    assert 'Span F1' in item['requirement'] and 'tokenFPR' in item['requirement']
    assert item['status']=='FAIL / NOT ACCEPTED'


def test_speed_reads_actual_cold_and_worst_samples_not_init_or_median():
    source={'bases':{'retained-ensemble':{'variants':{
        'authored':{'benchmark':{'backend':'model','scenarios':[
          {'scenario':'answer-1000','max_seconds':.048,'median_seconds':.001,'cold_seconds':1.,'initialization':.9},
          {'scenario':'answer-50000','max_seconds':.32,'cold_seconds':1.82,'median_seconds':.01}]}}
    }}},'provenance':{'run_id':'123','run_url':'https://github.com/example/actions/runs/123'}}
    text=r.speed_markdown({'v5_repair':source})
    assert '1.820000' in text and '0.048000' in text and '0.320000' in text
    assert '0.001000' not in text and '0.010000' not in text
    assert '.025/.8/45' in text and '.03/1/60' in text and 'cold50k≤1' in text


def test_speed_missing_scenario_is_not_filled_with_zero():
    source={'bases':{'retained-ensemble':{'variants':{'authored':{'benchmark':{'backend':'model','scenarios':[]}}}}}}
    with pytest.raises(StopIteration):r.speed_markdown({'v5_repair':source})


def test_no_corpus_model_or_bootstrap_imports_in_editorial_generator():
    tree=ast.parse((r.ROOT/'tools/stage1_report.py').read_text())
    forbidden=('torch','numpy','sklearn','transformers','spanver.evaluate','tools.final_numeric_v6','tools.bootstrap_v6','tools.freeze_data')
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):assert all(not any(a.name.startswith(x) for x in forbidden) for a in node.names)
        if isinstance(node,ast.ImportFrom):assert not any((node.module or '').startswith(x) for x in forbidden)


def test_reporting_language_does_not_claim_independent_studies():
    s=synthetic_sources();text=r.catalog_markdown(r.catalog(s),s)
    assert 'не** столько независимых' in text or 'не** столько' in text
    assert 'exact process refits не добавляются' in text
    assert 'не рассчитан' in text


def test_publication_is_not_a_reporting_side_effect():
    source=(r.ROOT/'tools/stage1_report.py').read_text()
    assert 'gh release' not in source and 'gh pr merge' not in source
    assert 'release_operations_performed' in source


def authored_modern(measured=False):
    candidates={slot:{'slot':slot,'model_id':'authored/'+slot,'status':'technical_infeasible',
        'quality':None,'upstream_commit_sha':'a'*40,'research_inclusion':False} for slot in ('small','base')}
    if measured:
        u=stats()
        for stat in u.values():stat.update(delta_vs_control=.001,paired_delta_CI95_percentile=[-.1,.1],Holm_p_family2=.9)
        candidates['small'].update(status='measured',quality=metric(),
            uncertainty={'document_source_components':u},maximum_actual_combined_weight_bytes=123456,
            all_actual_int8_weight_budgets_met=True,fit_invocations_completed=12,fit_invocations_started=12,
            fresh_fit_bundles=6,independent_process_refits=6,all_refits_exact=True)
    return {'schema':'stage1-modern-encoder-result-v1','candidates':candidates,'fixed_candidates':2,
        'all_candidates_terminal':True,'selected_research_candidate':None,
        'provenance':{'run_id':'123','run_url':'https://github.com/example/actions/runs/123','sha':'a'*40}}


def test_infeasible_modern_outcomes_not_counted_as_zero_F1_experiments():
    s=synthetic_sources();n=len(r.catalog(s));s['modern']=authored_modern()
    assert len(r.catalog(s))==n
    text=r.modern_markdown(s)
    assert 'Ни один кандидат не имеет task quality measurement' in text
    assert 'F1/FPR/CI не выдумываются' in text
    assert 'F1=0' in r.modern_summary(s)


def test_measured_modern_arm_copies_own_conditional_CI_and_not_six_refits():
    s=synthetic_sources();n=len(r.catalog(s));s['modern']=authored_modern(True)
    rows=r.catalog(s);assert len(rows)==n+1
    assert rows[-1]['F1_CI']==[.4,.8] and rows[-1]['metric']==metric()
    text=r.modern_markdown(s)
    assert 'fresh fits=6' in text and 'independent-process refits=6' in text
    assert '0.001000 [-0.100000; 0.100000]' in text


def test_terminal_modern_status_updates_only_limited_additional_requirements():
    s={'modern':authored_modern(True)};text,items=r.matrix(s)
    assert next(i for i in items if i['id']=='Э2')['status']=='COMPLETED LIMITED TRACK / NO INCLUSION'
    assert next(i for i in items if i['id']=='Э3')['status']=='ACTUAL WEIGHTS CHECKED / SCOPED'
    assert next(i for i in items if i['id']=='ТЗ6')['status']=='FAIL / NOT ACCEPTED'
    assert next(i for i in items if i['id']=='ТЗ7')['status']=='FAIL'
    assert 'ЖДЁТ PERMISSIONS' in text


def test_no_automatic_completion_for_missing_modern_result():
    assert 'Не завершён' in r.modern_markdown({})
    assert 'не завершён' in r.modern_summary({})


@pytest.fixture
def final_archives(tmp_path, monkeypatch):
    """Four invented aggregates only. No corpus, execution guard or API access."""
    from tools import final_campaign_v6 as archive
    from tools.protocol_common import write_json, sha256
    for i, stage in enumerate(('silver', 'stack', 'freeze', 'val')):
        path = r.SOURCES['final_' + stage]
        body = {'all_pass': True, 'provenance': {'run_id': str(123 + i), 'sha': 'a' * 40}}
        write_json(tmp_path / path, body)
        write_json(tmp_path / f'data/v6_final_campaign/{stage}-receipt.json', {
            'report_path': path, 'report_sha256': sha256(tmp_path / path),
            'conclusion': 'success', 'event': 'workflow_dispatch', 'run_attempt': 1,
            'all_pass': True, 'run_id': 123 + i, 'head_sha': 'a' * 40})
    def forbidden(*args, **kwargs):
        pytest.fail('editorial receipt validation must not call network or execution guards')
    monkeypatch.setattr(r.transport, 'gh', forbidden)
    monkeypatch.setattr(archive, 'check_plan', forbidden)
    return tmp_path


@pytest.mark.parametrize('stage', ['silver', 'stack', 'freeze', 'val'])
def test_any_changed_final_report_bytes_are_rejected(final_archives, stage):
    path = final_archives / r.SOURCES['final_' + stage]
    path.write_bytes(path.read_bytes() + b'\n')
    with pytest.raises(ValueError, match='archived prerequisite'):
        r.validate_final_archives(root=final_archives)


@pytest.mark.parametrize('stage', ['silver', 'stack', 'freeze', 'val'])
@pytest.mark.parametrize('field', ['run_id', 'sha'])
def test_rehashed_body_cannot_swap_historical_run_or_source(final_archives, stage, field):
    from tools.protocol_common import write_json, sha256
    path = final_archives / r.SOURCES['final_' + stage]
    body = r.load(path); body['provenance'][field] = '999' if field == 'run_id' else 'b' * 40
    write_json(path, body)
    receipt_path = final_archives / f'data/v6_final_campaign/{stage}-receipt.json'
    receipt = r.load(receipt_path); receipt['report_sha256'] = sha256(path); write_json(receipt_path, receipt)
    with pytest.raises(ValueError, match='body source/status'):
        r.validate_final_archives(root=final_archives)


def test_valid_receipt_cannot_point_to_another_valid_final_report(final_archives):
    from tools.protocol_common import write_json
    receipt = r.load(final_archives / 'data/v6_final_campaign/stack-receipt.json')
    write_json(final_archives / 'data/v6_final_campaign/silver-receipt.json', receipt)
    with pytest.raises(ValueError, match='another report'):
        r.validate_final_archives(root=final_archives)


def test_post_V6_protocol_change_is_not_an_editorial_execution_pin(final_archives, monkeypatch):
    protocol = final_archives / 'docs/protocol.md'; protocol.write_text('AUTHORED later V7 addendum')
    allowed = {final_archives / r.SOURCES['final_' + s] for s in ('silver', 'stack', 'freeze', 'val')}
    allowed |= {final_archives / f'data/v6_final_campaign/{s}-receipt.json' for s in ('silver', 'stack', 'freeze', 'val')}
    original = Path.read_bytes; opened = []
    def aggregate_only(path):
        assert path in allowed, 'only authored receipt/report bytes may be opened'
        opened.append(path)
        return original(path)
    monkeypatch.setattr(Path, 'read_bytes', aggregate_only)
    r.validate_final_archives(root=final_archives)
    assert set(opened) == allowed and protocol not in opened


def test_scoped_byte_outcome_is_not_quality_acceptance():
    text, _ = r.matrix({'modern': authored_modern(True)})
    assert '123456 B' in text and 'не означает прохождение качества, tokenFPR' in text


def test_editorial_templates_expose_scope_ledger_and_required_acknowledgement():
    readme = (r.ROOT / 'docs/templates/stage1-readme.md.in').read_text()
    report = (r.ROOT / 'docs/templates/stage1-technical-report.md.in').read_text()
    for text in (readme, report):
        assert '06.12.2026' in text and '07–14.12.2026' in text and 'post-stage1 V7 addendum' in text
        assert 'current-research-ledger.md' in text and 'не описывает весь текущий HEAD как V6' in text
    assert 'Работа выполняется при финансовой поддержке Федерального государственного бюджетного учреждения „Фонд содействия развитию малых форм предприятий в научно-технической сфере“ (Фонд содействия инновациям) по договору № 20478ГУ/2026 от 13.10.2026, программа „УМНИК“, проект № 117812' in readme
