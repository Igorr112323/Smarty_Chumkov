"""Synthetic evidence tests; never import real development/protected corpora."""
import copy
import json

import pytest

from tools import collect_ci, fetch_ci_evidence
from tools.build_dashboard import FEATURE_NAMES, MEANING_TESTS, render

SHA = "a" * 40
BASE_URL = "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"


def save_report(root, run_id, name, payload, *, conclusion="success"):
    directory = root / str(run_id)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "_run.json").write_text(json.dumps({
        "head_sha": SHA, "run_url": BASE_URL + str(run_id),
        "run_id": run_id, "conclusion": conclusion,
    }))
    (directory / name).write_text(json.dumps(dict(payload, provenance={"sha": SHA})))


def feature_report():
    return {"all_pass": True, "feature_schema_version": "token-five-v2",
            "features": FEATURE_NAMES, "transformer_channels": FEATURE_NAMES[:3],
            "lexical_per_token_channels": FEATURE_NAMES[3:],
            "meaning_tests": dict.fromkeys(MEANING_TESTS, True)}


def delivery_report():
    return {"all_pass": True, "returncode": 0, "backend": "ensemble",
            "same_as_runtime": True, "outside_checkout": True, "network_denied": True,
            "source_package_sha256": "1" * 64, "head_sha256": "2" * 64,
            "weights_sha256": "3" * 64}


def rows_for(tmp_path):
    result = render(tmp_path / "reports", SHA, tmp_path / "dashboard")
    return {row["metric"]: row for row in result["metrics"]}


def test_collector_retains_each_manual_component_but_only_latest_policy_run(tmp_path, monkeypatch):
    def run(run_id, name="clean-training", event="workflow_dispatch", **extra):
        return dict(id=run_id, name=name, event=event, head_sha=SHA, status="completed", **extra)
    runs = [run(9), run(10), run(11), run(12, event="pull_request"),
            run(13, event="pull_request"), run(14, "model-delivery-verification"),
            run(15, "source-mixture-calibration"), run(16, "model-head"),
            run(17, "unrelated"), dict(run(18), status="in_progress"),
            dict(run(19), head_sha="b" * 40)]
    monkeypatch.setattr(collect_ci, "gh_json", lambda *_: {"workflow_runs": runs})
    fetched = []
    monkeypatch.setattr(fetch_ci_evidence, "fetch", lambda run_id, out: fetched.append(run_id))
    collect_ci.collect(SHA, tmp_path)
    assert set(fetched) == {9, 10, 11, 13, 14, 15, 16}


def test_real_feature_and_delivery_fields_are_required_not_just_all_pass(tmp_path):
    reports = tmp_path / "reports"
    save_report(reports, 9, "feature-semantics.json", {"all_pass": True})
    save_report(reports, 9, "model-delivery.json", {"all_pass": True})
    rows = rows_for(tmp_path)
    assert rows["M9"]["status"].startswith("FAIL") and not rows["M9"]["closed"]
    assert rows["M17"]["status"].startswith("FAIL") and not rows["M17"]["closed"]
    save_report(reports, 10, "feature-semantics.json", feature_report())
    save_report(reports, 10, "model-delivery.json", delivery_report())
    rows = rows_for(tmp_path)
    assert rows["M9"]["closed"] and rows["M17"]["closed"]
    assert rows["M9"]["run_url"].endswith("/10")  # numeric, not lexicographic order
    assert rows["M1"]["status"] == "NOT VERIFIED"  # delivery is not detector quality


@pytest.mark.parametrize("change", ["skip_meaning", "fragment_constant", "wrong_schema", "false_channel_claim"])
def test_m9_cannot_pass_width_only_or_wrong_meaning_evidence(tmp_path, change):
    report = copy.deepcopy(feature_report())
    if change == "skip_meaning":
        report["meaning_tests"].pop(next(iter(MEANING_TESTS)))
    elif change == "fragment_constant":
        report["meaning_tests"]["test_subwords_receive_their_own_word_support_not_a_fragment_constant"] = False
    elif change == "wrong_schema":
        report["feature_schema_version"] = "legacy-aggregate-v1-unaccepted"
    else:
        report["transformer_channels"] = FEATURE_NAMES
    save_report(tmp_path / "reports", 9, "feature-semantics.json", report)
    assert not rows_for(tmp_path)["M9"]["closed"]


@pytest.mark.parametrize("field,value", [("network_denied", False), ("outside_checkout", False),
                                         ("same_as_runtime", False), ("returncode", 1),
                                         ("returncode", False), ("head_sha256", "missing"),
                                         ("backend", "lexical")])
def test_m17_rejects_partial_or_fallback_delivery(tmp_path, field, value):
    report = delivery_report()
    report[field] = value
    save_report(tmp_path / "reports", 9, "model-delivery.json", report)
    assert not rows_for(tmp_path)["M17"]["closed"]


def test_m8_failed_source_validation_cannot_be_hidden_by_pass_flag(tmp_path):
    backend = {"val_max_error": .48, "loo_max_error": .08,
               "source_group_loo_max_error": .09, "all_pass": True}
    report = {"all_pass": True, "scope": "synthetic source fractions only; NOT AI origin",
              "backends": {"lexical": backend, "model": backend}}
    save_report(tmp_path / "reports", 9, "share-calibration.json", report)
    row = rows_for(tmp_path)["M8"]
    assert row["status"].startswith("FAIL") and not row["closed"]
    assert "max=0.480000" in row["current"] and "LOO=0.080000" in row["current"]


def test_model_matrix_and_unmet_targets_visible_in_md_and_html_separately(tmp_path):
    matrix = {"tp": 3, "fp": 5, "fn": 4, "tn": None, "f1": .4, "fpr": None}
    report = {"val": {"span_level": matrix}, "semantic": {"passed": 30, "total": 32},
              "session_targets": {"span_f1_ge_045": False, "token_fpr_le_035": True,
                                  "semantic32": False}}
    save_report(tmp_path / "reports", 9, "model-eval-report.json", report)
    rows = rows_for(tmp_path)
    assert rows["M1"]["status"] == "NOT VERIFIED"  # do not replace lexical/held figures
    for name in ("STATUS.md", "index.html"):
        text = (tmp_path / "dashboard" / name).read_text()
        assert "Explicit model/ensemble backend (not lexical default)" in text
        assert "30/32" in text and "span_f1_ge_045" in text and "false" in text
    markdown = (tmp_path / "dashboard/STATUS.md").read_text()
    assert "| span | 3 | 5 | 4 | None | 0.4 | None |" in markdown
    page = (tmp_path / "dashboard/index.html").read_text()
    assert "<td>3</td><td>5</td><td>4</td><td>None</td>" in page


def test_newer_training_candidate_cannot_replace_delivered_head_metrics(tmp_path):
    reports = tmp_path / 'reports'
    save_report(reports, 9, 'model-eval-report.json',
                {'head_sha256': '2' * 64, 'semantic': {'passed': 30, 'total': 32}})
    save_report(reports, 9, 'model-delivery.json', delivery_report())
    save_report(reports, 10, 'model-eval-report.json',
                {'head_sha256': '4' * 64, 'semantic': {'passed': 31, 'total': 32}})
    result = render(reports, SHA, tmp_path / 'dashboard')
    assert result['model_backend']['delivery_verified'] is True
    assert result['model_backend']['head_sha256'] == '2' * 64
    assert result['model_backend']['semantic']['passed'] == 30
    assert result['model_backend']['run_url'].endswith('/9')


def test_successful_source_curve_experiment_is_not_runtime_delivery(tmp_path):
    backend = {'val_max_error': .1, 'loo_max_error': .1,
               'source_group_loo_max_error': .1, 'all_pass': True}
    report = {'all_pass': True, 'backends': {'lexical': backend, 'model': backend}}
    save_report(tmp_path / 'reports', 9, 'share-calibration.json', report)
    row = rows_for(tmp_path)['M8']
    assert row['status'].startswith('PARTIAL') and not row['closed']


def test_wrong_commit_with_nonnumeric_directory_is_ignored_without_crash(tmp_path):
    directory = tmp_path / 'reports/local'
    directory.mkdir(parents=True)
    (directory / '_run.json').write_text(json.dumps({'head_sha': 'b' * 40, 'run_url': BASE_URL + '9'}))
    assert all(row['status'] == 'NOT VERIFIED' for row in rows_for(tmp_path).values())


def test_model_html_escapes_report_text(tmp_path):
    report = {"semantic": {"passed": "<script>alert(1)</script>", "total": 32}}
    save_report(tmp_path / "reports", 9, "model-eval-report.json", report)
    rows_for(tmp_path)
    page = (tmp_path / "dashboard/index.html").read_text()
    assert "<script>" not in page and "&lt;script&gt;" in page


def contract_report():
    from tools.build_dashboard import CONTRACT_SHARE_CHECKS
    rows = [{'group': f'source-{g}', 'target': quarter, 'raw': quarter, 'lexical': quarter,
             'model_contract': quarter, 'accepted': True, 'model_status': 'experimental_not_shipped'}
            for g in range(6) for quarter in (0., .25, .5, .75, 1.)]
    return {'all_pass': True, 'contract_estimator': 'lexical', 'model_estimator_status': 'experimental_not_shipped',
            'config_sha256': '4'*64, 'checks': dict.fromkeys(CONTRACT_SHARE_CHECKS, True),
            'calibration_source': {'run_id': '8', 'sha': 'b'*40, 'run_url': BASE_URL + '8'},
            'val_max_error': 0., 'model_contract_max_error': 0., 'loo_max_error': 0.,
            'source_group_loo_max_error': 0., 'validation': rows}


def test_restricted_m8_requires_actual_lexical_runtime_in_both_routes_and_independent_proof(tmp_path):
    report = contract_report()
    save_report(tmp_path/'reports', 10, 'contract-share-verification.json', report)
    row = rows_for(tmp_path)['M8']
    assert row['closed'] and 'NOT authorship' in row['status'] and 'model estimator NOT accepted' in row['status']
    assert 'BOTH backends' in row['current']


@pytest.mark.parametrize('change', ['no_repeat', 'model_curve', 'missing_rows', 'drop_hard_group',
                                    'different_routes', 'bad_error', 'no_original_run', 'no_proof'])
def test_restricted_m8_never_closes_from_fit_only_missing_rows_or_misleading_green_flag(tmp_path, change):
    report = contract_report()
    if change == 'no_repeat': report['checks']['independent_fits'] = False
    elif change == 'model_curve': report['model_estimator_status'] = 'accepted'
    elif change == 'missing_rows': report['validation'] = []
    elif change == 'drop_hard_group': report['validation'] = report['validation'][5:]
    elif change == 'different_routes': report['validation'][0]['model_contract'] = .5
    elif change == 'bad_error': report['val_max_error'] = .48
    elif change == 'no_original_run': report['calibration_source'] = {}
    elif change == 'no_proof': report['checks'] = {}
    save_report(tmp_path/'reports', 10, 'contract-share-verification.json', report)
    assert not rows_for(tmp_path)['M8']['closed']
