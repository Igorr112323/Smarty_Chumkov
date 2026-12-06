"""Publish actual CI meaning-test outcomes, not a vector-length quality claim."""
import argparse
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver.model_features import FEATURE_SCHEMA_VERSION, ATTENTION_FEATURES
from tools.protocol_common import provenance, write_json

EXPECTED={
    'test_overlap_is_per_word_not_number_missing_or_substring',
    'test_uncertainty_marks_only_cue_tokens_including_multiword_cues',
    'test_subwords_receive_their_own_word_support_not_a_fragment_constant',
    'test_attention_semantics_uniform_vs_concentrated_and_full_answer_windows',
}


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--junit',required=True);p.add_argument('--out',required=True);a=p.parse_args(argv)
    tree=ET.parse(a.junit);outcomes={};counts={'passed':0,'failed':0,'errors':0,'skipped':0};empty_passed=False
    for case in tree.iter('testcase'):
        state=('errors' if case.find('error') is not None else 'failed' if case.find('failure') is not None
               else 'skipped' if case.find('skipped') is not None else 'passed')
        counts[state]+=1
        if case.attrib.get('name')=='test_empty_answer_remains_zero_even_when_fitted_curve_has_positive_intercept':
            empty_passed=state=='passed'
        if case.attrib.get('name') in EXPECTED:
            outcomes[case.attrib['name']]=state=='passed'
    regressions=dict(counts,total=sum(counts.values()),empty_answer_intercept_passed=empty_passed,
                     at_least_500_executed=sum(counts[k]for k in ('passed','failed','errors'))>=500)
    regressions['all_pass']=regressions['at_least_500_executed'] and empty_passed and not(counts['failed'] or counts['errors'])
    data={'provenance':provenance(),'feature_schema_version':FEATURE_SCHEMA_VERSION,'features':list(ATTENTION_FEATURES),
          'transformer_channels':list(ATTENTION_FEATURES[:3]),'lexical_per_token_channels':list(ATTENTION_FEATURES[3:]),
          'meaning_tests':outcomes,'unit_regressions':regressions,'all_pass':set(outcomes)==EXPECTED and all(outcomes.values()),
          'scope':'Synthetic feature semantics/offset tests only; not hallucination quality or AI-origin acceptance'}
    write_json(a.out,data);return int(not data['all_pass'])


if __name__=='__main__':raise SystemExit(main())
