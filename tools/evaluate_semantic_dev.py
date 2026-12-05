"""Separate synthetic semantic DEV. Never reads or rewrites acceptance-32."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.evaluate import metrics, match_spans, FORMULAS
from spanver.module import verify
from tools.protocol_common import provenance, sha256, write_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='out/semantic-dev/semantic-dev.json')
    parser.add_argument('--enforce', action='store_true')
    args = parser.parse_args(argv)
    fixture = ROOT / 'tests/fixtures/semantic_dev_v1.json'
    cases = json.loads(fixture.read_text(encoding='utf-8'))['cases']
    pairs, results, outcomes = [], {}, []
    for case in cases:
        pid = str(case['id'])
        predicted = verify(case['answer'], case['document'])['spans']
        gold = case['oracle_spans']
        matched, _, _ = match_spans(predicted, gold)
        passed = not predicted if not gold else matched == len(gold) == len(predicted)
        results[pid] = predicted
        pairs.append({'pair_id': pid, 'model_output': case['answer'], 'document_text': case['document'], 'spans': gold})
        outcomes.append({'id': case['id'], 'family': case['family'], 'passed': passed,
                         'gold': len(gold), 'predicted': len(predicted), 'matched': matched})
    clean = [row for row in outcomes if not row['gold']]
    errors = [row for row in outcomes if row['gold']]
    report = {'provenance': provenance(), 'scope': 'synthetic semantic DEV only; not acceptance32 or human-gold corpus',
              'fixture_sha256': sha256(fixture), 'total': len(cases), 'passed': sum(row['passed'] for row in outcomes),
              'clean_passed': sum(row['passed'] for row in clean), 'clean_total': len(clean),
              'errors_caught': sum(row['passed'] for row in errors), 'error_total': len(errors),
              'all_pass': all(row['passed'] for row in outcomes), 'formulas': FORMULAS,
              'raw': metrics(pairs, lambda pair: results[pair['pair_id']]), 'cases': outcomes}
    write_json(args.output, report)
    print(json.dumps({key: report[key] for key in ('total', 'passed', 'clean_passed', 'errors_caught', 'all_pass')}, indent=2))
    return int(args.enforce and not report['all_pass'])


if __name__ == '__main__':
    raise SystemExit(main())
