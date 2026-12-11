"""Final V6 sequence: exact blind input, honest AI strategies, then CI-only numerics.

No key/sealer/ciphertext gate. The original human infrastructure is immutable;
these passes are explicitly same-AI correlated strategies, never human review.
Later numerical stages must supply their own source-pinned numerical module.
"""
import argparse
from collections import Counter
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as j, new_human_v6 as h
from tools import final_campaign_evidence_v6 as evidence
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import digest

PLAN = 'data/v6_final_campaign_plan.json'
AUTHORITY = 'data/v6_final_campaign_authorization.json'
FIXTURES = 'data/v6_final_campaign/fixtures-receipt.json'
BLIND = 'data/v6_ai250/blind-input.json'
QC = 'data/v6_qc_ablation_receipt.json'
WORKFLOW = 'v6-final-campaign.yml'
COHORT = '704ba536e67a170b5154afcb659d9b5cf692ff72ad0199b450148ffea839425e'
GUIDE = 'd7d60d367542b80467fa0749d34504f793f2d58d5d0f66233b7a1c87fca9db38'
INPUT_SHA = 'fa3901d217b10bcf97e8365be3afa11715a34d1803928fee0dcde63ea087a947'
INPUT_BYTES = 1716125
NUMERICAL = {'numerical-fixtures', 'silver-preflight', 'silver', 'stack', 'freeze', 'val'}


def read(name, *, root=ROOT):
    return j.strict_json(j.regular(Path(root) / name).read_bytes())


def verify_archive(name, *, root=ROOT):
    root = Path(root); r = read(name, root=root)
    path = Path(r['report_path'])
    if (path.is_absolute() or '..' in path.parts or not path.as_posix().startswith('docs/reports/')
            or r['conclusion'] != 'success' or r['run_attempt'] != 1 or r['all_pass'] is not True
            or r['event'] not in {'push', 'workflow_dispatch'} or sha256(j.regular(root / path)) != r['report_sha256']):
        raise ValueError('successful exact-source archived prerequisite required')
    b = read(path, root=root)
    if (b['all_pass'] is not True or b['provenance']['sha'] != r['head_sha']
            or str(b['provenance']['run_id']) != str(r['run_id'])):
        raise ValueError('prerequisite body source/status differs')
    return r, b


def verify_live_receipt(name):
    r, b = verify_archive(name)
    run = j.gh('actions/runs/' + str(r['run_id']))
    artifact = j.gh('actions/artifacts/' + str(r['artifact_id']))
    if (run['id'] != r['run_id'] or run['status'] != 'completed' or run['conclusion'] != 'success'
            or run['head_sha'] != r['head_sha'] or run['event'] != r['event'] or run['run_attempt'] != 1
            or run['path'] != evidence.WORKFLOW or run['head_branch'] != evidence.BRANCH
            or artifact['id'] != r['artifact_id'] or artifact['expired']
            or artifact['workflow_run']['id'] != r['run_id'] or artifact['workflow_run']['head_sha'] != r['head_sha']
            or artifact['name'] != r['artifact_name'] or artifact['digest'] != r['artifact_digest_from_GitHub']):
        raise ValueError('prerequisite actual run/artifact identity differs')
    return r, b


def check_plan(*, root=ROOT):
    root = Path(root); p = read(PLAN, root=root); a = read(AUTHORITY, root=root)
    if (p.get('schema') != 'v6-final-campaign-core-plan-v1'
            or p.get('cohort_sha256') != COHORT or p.get('guide_sha256') != GUIDE
            or p.get('blind_input_sha256') != INPUT_SHA or p.get('blind_input_bytes') != INPUT_BYTES
            or p.get('silver_weight_relative_to_gold') != 0.2
            or p.get('held_access_authorized') is not False or p.get('intermediate_VAL_authorized') is not False
            or p.get('new_scientific_levers') != ['silver250', 'nested_stacking']
            or a.get('transport_layer_cancelled_permanently') is not True
            or a.get('held_access_authorized') is not False or a.get('suppress_automatic_legacy_draft_PR_CI') is not True):
        raise ValueError('exact250/guide, permanent ordinary transport and final sequence authority required')
    required = {'tools/final_campaign_v6.py', 'tools/final_campaign_evidence_v6.py',
        'tests/test_final_campaign_v6.py', '.github/workflows/' + WORKFLOW, AUTHORITY, QC,
        'docs/annotation/new-gold-v6-guide.md', 'docs/annotation/ai-silver-v6.md',
        'tools/new_human_v6.py', 'tools/review_gold_v6.py', 'tools/auto_v6_evidence.py',
        'data/v6_next_preparation_approval.json', 'data/v6_auto_label_qc_receipt.json'}
    pins = p.get('files_sha256', {})
    if not required <= set(pins): raise ValueError('complete core source pins required')
    for name, expected in pins.items():
        if sha256(j.regular(root / name)) != expected: raise ValueError('final core source pin differs: ' + name)
    q, b = verify_archive(QC, root=root)
    if (q['run_id'] != 47638961113 or q['new_fresh_bundles'] != 18 or q['new_independent_refit_bundles'] != 18
            or b['all_refits_exact'] is not True or b['original_completed_models_refitted'] != 0
            or b['VAL_inference_performed'] is not False or b['held_opened'] is not False):
        raise ValueError('completed mandatory original QC18+18 required before silver')
    old = read('data/v6_auto_label_qc_receipt.json', root=root)
    if old['AI_blind_input_plaintext_sha256'] != INPUT_SHA or old['AI_blind_input_plaintext_bytes'] != INPUT_BYTES:
        raise ValueError('original blind packet contract changed')
    return p


def blind_bytes(raw):
    if len(raw) != INPUT_BYTES or j.sha(raw) != INPUT_SHA:
        raise ValueError('original whole blind payload SHA/bytes mismatch: STOP, no substitution')
    value = j.strict_json(raw)
    j.blind_payload(value, cohort_sha256=COHORT, guide_sha256=GUIDE)
    if j.canonical(value) != raw: raise ValueError('original canonical blind bytes required')
    return value


def load_blind(*, root=ROOT):
    return blind_bytes(j.regular(Path(root) / BLIND).read_bytes())


def ordered_ids(items, slot):
    if slot not in {'A', 'B'}: raise ValueError('explicit AI strategy A/B required')
    return sorted(items, key=lambda key: digest({'order_salt': 'v6-ai-strategy-' + slot + '-v1', 'id': key}))


def pass_path(slot):
    if slot not in {'A', 'B'}: raise ValueError('explicit A/B required')
    return 'data/v6_ai250/pass-' + slot + '.jsonl'


def seal_path(slot): return 'data/v6_ai250/seal-' + slot + '.json'


def load_rows(path):
    raw = j.regular(path).read_bytes()
    if not raw.endswith(b'\n'): raise ValueError('canonical JSONL must end in newline')
    rows = [j.strict_json(line) for line in raw.splitlines()]
    if raw != b''.join(j.canonical(row) + b'\n' for row in rows): raise ValueError('canonical JSONL rows required')
    return rows


def validate_pass(rows, items, slot, *, complete=False):
    ids = ordered_ids(items, slot)
    if [r['annotation_id'] for r in rows] != ids[:len(rows)]:
        raise ValueError('each strategy must follow its fixed order without holes/duplicates')
    validated = h.validate_rows(rows, {k: items[k] for k in ids[:len(rows)]}, complete_required=complete)
    if complete and len(validated) != 250: raise ValueError('complete resolved250 required, not a reduced cohort')
    for row in rows:
        if row['status'] == 'complete' and len(row['rationale'].strip()) < 24:
            raise ValueError('explicit substantive AI rationale required even for clean cases')
    return validated


def prepare_export(directory):
    index, pa = h.load_packet(Path(directory) / 'human-packets/A')
    other, pb = h.load_packet(Path(directory) / 'human-packets/B')
    if index != other or any(p['cohort_sha256'] != COHORT or p['guide_sha256'] != GUIDE for p in (pa, pb)):
        raise ValueError('both original sealed blind packets and guide must match')
    payload = {'schema': 'v6-ai250-blind-inputs-v1', 'cohort_sha256': COHORT,
               'guide_sha256': GUIDE, 'items': [index[k] for k in sorted(index)]}
    raw = j.canonical(payload); blind_bytes(raw)
    return raw


def seal_pass(root, slot, *, sealing_run=None):
    root = Path(root); payload = load_blind(root=root); items = {r['annotation_id']: r for r in payload['items']}
    if (root / seal_path(slot)).exists(): raise ValueError('pass already sealed; immutable, do not reseal')
    if slot == 'A':
        if any((root / n).exists() for n in (pass_path('B'), seal_path('B'), 'data/v6_ai250/final.jsonl')):
            raise ValueError('A must be sealed before B exists')
    else:
        a = read(seal_path('A'), root=root)
        if a['pass_sha256'] != sha256(j.regular(root / pass_path('A'))) or a['complete_pairs'] != 250:
            raise ValueError('original A seal differs before B seal')
        if (root / 'data/v6_ai250/final.jsonl').exists(): raise ValueError('B must be sealed before arbitration')
    rows = load_rows(root / pass_path(slot)); validate_pass(rows, items, slot, complete=True)
    result = {'schema': 'v6-ai-assisted-strategy-seal-v1', 'strategy': slot,
        'method': 'ai_assisted', 'same_assistant_as_other_strategy': True,
        'human_independence_or_human_kappa_claimed': False, 'cognitive_independence_proven': False,
        'strategy_description': 'document-first full-document entailment' if slot == 'A' else 'answer-first adversarial evidence search in a different salted order; A file not reopened',
        'complete_pairs': 250, 'pass_sha256': sha256(root / pass_path(slot)),
        'blind_input_sha256': INPUT_SHA, 'cohort_sha256': COHORT, 'guide_sha256': GUIDE,
        'order_sha256': digest(ordered_ids(items, slot)), 'seal_run': sealing_run,
        'positive_pairs': sum(bool(r['spans']) for r in rows),
        'span_count': sum(len(r['spans']) for r in rows),
        'types': dict(sorted(Counter(s['type'] for r in rows for s in r['spans']).items())),
        'no_model_predictions_old_labels_or_curator_lineage_in_inputs': True,
        'same_AI_memory_may_correlate_strategies': True}
    return result


def discrepancy_ids(a, b):
    if set(a) != set(b): raise ValueError('complete identical cohort required')
    return sorted(k for k in a if j.canonical(a[k]['spans']) != j.canonical(b[k]['spans']))


def adjudicate(root):
    root = Path(root); payload = load_blind(root=root); items = {x['annotation_id']: x for x in payload['items']}
    passes = []
    for slot in ('A', 'B'):
        seal = read(seal_path(slot), root=root)
        if seal['pass_sha256'] != sha256(root / pass_path(slot)) or seal['method'] != 'ai_assisted':
            raise ValueError('both immutable same-AI seals required')
        passes.append(validate_pass(load_rows(root / pass_path(slot)), items, slot, complete=True))
    a, b = passes; differences = discrepancy_ids(a, b)
    decisions = read('data/v6_ai250/arbitration.json', root=root)
    if set(decisions) != {'schema', 'before_A_sha256', 'before_B_sha256', 'decisions'} or decisions['schema'] != 'v6-ai-silver-arbitration-v1':
        raise ValueError('explicit all-discrepancy arbitration required')
    if decisions['before_A_sha256'] != sha256(root / pass_path('A')) or decisions['before_B_sha256'] != sha256(root / pass_path('B')):
        raise ValueError('arbitration cannot overwrite original strategy files')
    rows = decisions['decisions']
    if sorted(r['annotation_id'] for r in rows) != differences: raise ValueError('every and only discrepancy needs arbitration')
    index = {}
    for r in rows:
        if set(r) != {'annotation_id', 'spans', 'reason_code', 'explanation', 'evidence'} or len(r['explanation'].strip()) < 24 or not r['reason_code']:
            raise ValueError('reasoned arbitration required for every discrepancy')
        key = r['annotation_id']
        index[key] = {'annotation_id': key, 'input_sha256': items[key]['input_sha256'], 'status': 'complete',
            'spans': h.spans(r['spans'], items[key]['model_output']), 'rationale': r['explanation'],
            'evidence': h.evidence(r['evidence'], items[key]['document_text'])}
    final = [copy.deepcopy(index.get(k, a[k])) for k in sorted(items)]
    h.validate_rows(final, items, complete_required=True)
    return final, differences, passes


def context(stage):
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('GITHUB_REPOSITORY') != j.REPO
            or os.environ.get('GITHUB_REF') != 'refs/heads/' + evidence.BRANCH
            or os.environ.get('SPANVER_FINAL_STAGE') != stage or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('manual first-attempt final campaign CI on the current branch, without held context required')


def source_guard(stage):
    context(stage); check_plan()
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() != os.environ['SPANVER_SOURCE_SHA']:
        raise ValueError('checkout must be the exact dispatched source, not a later branch revision')
    run = j.gh('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (run['id'] != int(os.environ['GITHUB_RUN_ID']) or run['path'] != evidence.WORKFLOW
            or run['event'] != 'workflow_dispatch' or run['run_attempt'] != 1
            or run['head_sha'] != os.environ['SPANVER_SOURCE_SHA'] or run['head_branch'] != evidence.BRANCH
            or run['display_title'] != 'V6 final / ' + stage):
        raise ValueError('exact live source recipient required')
    if stage not in {'fixtures', 'numerical-fixtures'}:
        prior = j.gh('actions/workflows/' + WORKFLOW + '/runs?event=workflow_dispatch&per_page=100')
        own = [r for r in prior['workflow_runs'] if r['head_branch'] == evidence.BRANCH and r['display_title'] == run['display_title']]
        if prior['total_count'] > 100 or len(own) != 1 or own[0]['id'] != run['id']:
            raise ValueError('one prospective first-attempt dispatch per stage; no silent rerun')
        fixture, body = verify_live_receipt(FIXTURES)
        if body['core_plan_sha256'] != sha256(ROOT / PLAN) or any(body[k] for k in ('failures', 'errors', 'skipped')):
            raise ValueError('successful same-plan zero-skip core CI fixtures required')
        for name in (f'data/v6_final_campaign/{stage}-execution.json', f'data/v6_final_campaign/{stage}-receipt.json'):
            if (ROOT / name).exists(): raise ValueError('stage already dispatched or closed; do not repeat')
    q, _ = verify_archive(QC)
    live = j.gh('actions/runs/' + str(q['run_id']))
    if live['conclusion'] != 'success' or live['head_sha'] != q['head_sha'] or live['run_attempt'] != 1:
        raise ValueError('mandatory QC exact successful origin required')
    if stage == 'export':
        source = read('data/v6_next_preparation_approval.json')
        r = j.gh('actions/runs/' + str(source['run_id'])); a = j.gh('actions/artifacts/' + str(source['artifact_id']))
        expected = read('data/v6_auto_label_qc_plan.json')['source_artifact_digests'][str(source['artifact_id'])]
        if (r['conclusion'] != 'success' or r['head_sha'] != source['head_sha'] or r['run_attempt'] != 1
                or a['expired'] or a['workflow_run']['id'] != r['id'] or a['workflow_run']['head_sha'] != r['head_sha']
                or a['name'] != source['artifact_name'] or a['digest'] != expected):
            raise ValueError('original sealed blind source run/artifact identity differs')
    elif stage not in {'fixtures', 'numerical-fixtures'}:
        load_blind()
        verify_live_receipt('data/v6_final_campaign/export-receipt.json')
        if stage == 'seal-B': verify_live_receipt('data/v6_final_campaign/seal-A-receipt.json')
        if stage == 'arbitrate': verify_live_receipt('data/v6_final_campaign/seal-B-receipt.json')
    if stage in NUMERICAL:
        from tools import final_numeric_v6
        final_numeric_v6.guard(stage)


def commit_ordinary_file(name, message):
    """Only the current branch; explicit skip-ci, no force and no other files."""
    branch = subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if branch != evidence.BRANCH or head != os.environ['SPANVER_SOURCE_SHA']:
        raise ValueError('ordinary export writes only the current exact-source branch')
    dirty = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], text=True).splitlines()
    if dirty != ['?? ' + name]: raise ValueError('export must create exactly one new ordinary TRAIN file')
    subprocess.run(['git', 'config', 'user.name', 'github-actions[bot]'], check=True)
    subprocess.run(['git', 'config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com'], check=True)
    subprocess.run(['git', 'add', '--', name], check=True)
    subprocess.run(['git', 'commit', '-m', message + ' [skip ci]'], check=True)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    subprocess.run(['git', 'push', 'origin', evidence.BRANCH], check=True)
    return commit


def execute(stage, args):
    source_guard(stage)
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens()
    raw = Path(args.out) / 'raw'; public = Path(args.out) / 'public'
    raw.mkdir(parents=True, exist_ok=False); public.mkdir(parents=True, exist_ok=False)
    code = 0
    try:
        if stage == 'export':
            data = prepare_export(args.prepared)
            path = ROOT / BLIND
            if path.exists(): raise ValueError('original blind export already exists')
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
            (raw / 'blind-input.json').write_bytes(data)
            commit = commit_ordinary_file(BLIND, 'Preserve exact original prediction-free250 for AI strategies')
            result = {'ordinary_payload_commit_sha': commit, 'blind_input_sha256': j.sha(data), 'blind_input_bytes': len(data),
                'pair_count': 250, 'cohort_sha256': COHORT, 'guide_sha256': GUIDE,
                'predictions_old_labels_and_source_lineage_exported': False,
                'original_whole_payload_matches': True, 'model_operations_performed': False,
                'annotation_decisions_performed': False, 'source_packet_replaced_or_resampled': False}
        elif stage in {'seal-A', 'seal-B'}:
            slot = stage[-1]; result = seal_pass(ROOT, slot, sealing_run=int(os.environ['GITHUB_RUN_ID']))
            write_json(raw / ('seal-' + slot + '.json'), result)
        elif stage == 'arbitrate':
            final, diff, passes = adjudicate(ROOT)
            h.write_jsonl(raw / 'final.jsonl', final)
            # Descriptive same-AI cross-strategy agreement, not human kappa or detector quality.
            a, b = passes
            exact = 250 - len(diff)
            items = {r['annotation_id']: r for r in load_blind()['items']}
            agreement = h.agreement(sorted(items), items, {k:r['spans'] for k,r in a.items()}, {k:r['spans'] for k,r in b.items()})
            for key in ('pair_binary', 'token_binary'): agreement[key].pop('cohen_kappa', None)
            agreement['scope'] = 'descriptive correlated same-AI cross-strategy agreement, not independent human agreement or annotation accuracy'
            result = {'complete_pairs': 250, 'method': 'ai_assisted', 'genuine_human_labels': 0,
                'same_assistant_correlated_strategies': True, 'human_kappa': None,
                'same_AI_cross_strategy_agreement': agreement,
                'exact_full_span_set_agreement_pairs': exact, 'discrepant_pairs': len(diff),
                'all_discrepancies_arbitrated': True, 'final_sha256': sha256(raw / 'final.jsonl'),
                'positive_pairs': sum(bool(r['spans']) for r in final), 'span_count': sum(len(r['spans']) for r in final),
                'types': dict(sorted(Counter(s['type'] for r in final for s in r['spans']).items())),
                'independent_annotation_quality_established': False,
                'silver_TRAIN_only_NOT_evaluation': True, 'gold_reference_overwritten': False}
        elif stage in NUMERICAL:
            from tools import final_numeric_v6
            result = final_numeric_v6.execute(stage, args, raw)
        else: raise ValueError('explicit executable stage required')
        result.update(all_pass=True)
    except Exception as error:
        (raw / 'failure-trace.txt').write_text(traceback.format_exc())
        result = {'all_pass': False, 'error_type': type(error).__name__, 'error': str(error)[:1200],
                  'trace_file': 'failure-trace.txt', 'silent_retry_authorized': False}
        code = 1
    result.update(schema='v6-final-campaign-stage-receipt-v1', stage=stage, provenance=provenance(),
        core_plan_sha256=sha256(ROOT / PLAN), held_opened=False, transport_layer_used=False)
    if stage != 'val': result.update(VAL_reference_opened=False, VAL_inference_performed=False)
    write_json(raw / '_stage-receipt.json', result)
    j.no_plaintext(result); write_json(public / (stage + '.json'), result); evidence.publish(stage, result)
    print('Final campaign', stage, 'SUCCESS' if not code else 'FAIL; preserve evidence, no silent retry', flush=True)
    return code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', required=True, choices=sorted(evidence.STAGES)); p.add_argument('--guard', action='store_true')
    p.add_argument('--prepared', default='out/next-source'); p.add_argument('--out', default='out/v6-final')
    a = p.parse_args()
    if a.stage == 'fixtures':
        check_plan(); print('Final sequence/core source pins verified without corpus; permanent no-transport route.'); return 0
    if a.guard:
        source_guard(a.stage); print('Final stage exact-source/sequential guard accepted before corpus.'); return 0
    return execute(a.stage, a)


if __name__ == '__main__': raise SystemExit(main())
