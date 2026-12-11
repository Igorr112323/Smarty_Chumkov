"""Local-only HTTP route adapter: authenticated /user, never /repos/OWNER/REPO/user.

No CI/numerical/source/crypto changes. Continue an existing live one-shot
recipient after source-bound authored regressions; preserve actor comparison.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as t, complete_qc_preflight_v6 as c
from tools.protocol_common import sha256

PLAN = 'data/v6_qc_forward_global_actor_plan.json'
FIXTURES = 'data/v6_qc_forward_global_actor_fixtures_receipt.json'


def route_api(repository_api, path):
    if path == 'user':
        # /user is a GLOBAL GitHub REST endpoint; do not prefix with a repository.
        return t.strict_json(subprocess.check_output(['gh', 'api', 'user']))
    return repository_api(path)


def routed_engine():
    engine = c.scoped_transport()
    repository_api = engine.api
    engine.api = lambda path: route_api(repository_api, path)
    return engine


def check_plan():
    p = t.strict_json(t.regular(ROOT / PLAN).read_bytes())
    if (p.get('schema') != 'v6-QC-global-actor-route-only-plan-v1'
            or p.get('before') != 'GET /repos/Igorr112323/Smarty_Chumkov/user ->404'
            or p.get('after') != 'GET /user, unchanged dispatch-actor equality'
            or p.get('CI_redispatch_authorized') is not False or p.get('crypto_or_numerical_changes_authorized') is not False):
        raise ValueError('local authenticated-user route-only scope required')
    for name, digest in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(t.regular(ROOT / rel)) != digest:
            raise ValueError('local route-only source pin differs')
    return p


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=int); parser.add_argument('--challenge-comment', required=True, type=int)
    parser.add_argument('--stage', required=True, choices=('preflight', 'select')); parser.add_argument('--scratch', required=True)
    args = parser.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') == 'true': raise ValueError('source private key forwarding stays local only')
    check_plan(); c.check_plan('fixtures'); c.prerequisite(c.FIXTURES)
    if args.stage == 'select': c.prerequisite(c.PREFLIGHT, preflight=True)
    r = t.strict_json(t.regular(ROOT / FIXTURES).read_bytes())
    if (r.get('all_pass') is not True or r.get('conclusion') != 'success' or r.get('tests', 0) < 1
            or r.get('skipped') != 0 or r.get('failures') != 0 or r.get('errors') != 0
            or r.get('route_plan_sha256') != sha256(ROOT / PLAN) or r.get('corpus_opened') is not False):
        raise ValueError('successful source-bound zero-skip local-route regressions required')
    run = c.keys.api('actions/runs/' + str(r['run_id']))
    if (run['head_sha'] != r['head_sha'] or run['conclusion'] != 'success' or run['run_attempt'] != 1
            or run['event'] != 'push' or run['path'] != '.github/workflows/v6-qc-forward-global-actor.yml'):
        raise ValueError('actual authored route CI identity differs')
    marker = 'data/v6_qc_ablation_preflight_completion_execution.json' if args.stage == 'preflight' else 'data/v6_qc_ablation_execution.json'
    execution = t.strict_json(t.regular(ROOT / marker).read_bytes())
    if execution['run_id'] != args.run: raise ValueError('continue only the recorded existing live recipient')
    engine = routed_engine()
    engine.forward(args.run, args.challenge_comment, args.stage,
                   private_key=ROOT / '.private/v6-auto/transport-private.pem', scratch=args.scratch)
    return 0


if __name__ == '__main__': raise SystemExit(main())
