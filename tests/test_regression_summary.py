"""Mechanical XML-summary tests; numbers here are synthetic, not CI acceptance."""
import json
from tools.summarize_feature_tests import EXPECTED, main


def test_ci_regression_receipt_counts_skips_failures_and_empty_answer_explicitly(tmp_path):
    xml = tmp_path/'unit.xml'; out=tmp_path/'receipt.json'
    names = list(EXPECTED)+['test_empty_answer_remains_zero_even_when_fitted_curve_has_positive_intercept']
    cases = ''.join(f'<testcase name="{name}"/>' for name in names)
    cases += '<testcase name="synthetic_skip"><skipped/></testcase><testcase name="synthetic_fail"><failure/></testcase>'
    xml.write_text('<testsuites><testsuite>'+cases+'</testsuite></testsuites>')
    assert main(['--junit',str(xml),'--out',str(out)]) == 0  # four meaning checks pass, overall pytest suite did NOT
    report=json.loads(out.read_text())
    counts=report['unit_regressions']
    assert counts['passed']==5 and counts['failed']==1 and counts['skipped']==1 and counts['total']==7
    assert counts['empty_answer_intercept_passed'] is True
    assert counts['at_least_500_executed'] is False and counts['all_pass'] is False
