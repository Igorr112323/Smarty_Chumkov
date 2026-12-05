"""Single aggregate-only post-freeze candidate control; never selection/training.

Manifest/source/head/bundle/val parity and offline delivery must pass BEFORE
evaluating this frozen candidate on the semantic fixture. Held data are never opened by this tool.
"""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import model_features, pair_verifier
from spanver.evaluate import metrics
from spanver.model_score import verify_model
from tools.build_package import build
from tools.evaluate_ensemble import semantic
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry

SCHEMA = 'model-session-v5-freeze-v1'
TYPES = {'contradiction', 'entity', 'number', 'omission', 'scope', 'temporal', 'unsupported_addition'}


def artifact_path(root, relative):
    if not isinstance(relative, str): raise ValueError('frozen artifact path must be a string')
    path = Path(relative)
    if path.is_absolute() or not path.parts or '..' in path.parts or '\\' in relative:
        raise ValueError('frozen artifact path must be relative and contained')
    target = Path(root)/path
    if target.is_symlink() or any(parent.is_symlink() for parent in target.parents):
        raise ValueError('frozen artifact path/parents must not be symlinks')
    return target


def runtime_sources():
    paths = sorted(path for path in (ROOT/'spanver').rglob('*') if path.is_file() and path.suffix in {'.py', '.json', '.zlib'})
    paths += [ROOT/name for name in (
        'tools/benchmark_protocol.py', 'tools/evaluate_ensemble.py', 'tools/control_session_v5.py',
        'tools/build_package.py', 'tools/campaign_fnfp.py', 'tools/training_registry.py',
        'tools/protocol_common.py', 'tools/freeze_data.py',
        '.github/workflows/train.yml', '.github/workflows/session-v5-control.yml')]
    return {str(path.relative_to(ROOT)): sha256(path) for path in paths}


def validate_payload(result, answer):
    for span in result['spans']:
        if (type(span.get('start')) is not int or type(span.get('end')) is not int
                or not 0 <= span['start'] <= span['end'] < len(answer) or span.get('type') not in TYPES):
            raise ValueError('candidate payload schema failed')
        for field in ('risk', 'confidence'):
            value = span.get(field)
            if type(value) not in (int, float) or not math.isfinite(value) or not 0. <= value <= 1.:
                raise ValueError('candidate payload schema failed')
    value = result.get('ai_share')
    if type(value) not in (int, float) or not math.isfinite(value) or not 0. <= value <= 1.:
        raise ValueError('candidate payload schema failed')
    return result


def offline_smoke(package, weights, head, predictor):
    answer, document = 'Завод изготовил 84 прибора.', 'Завод изготовил 39 приборов.'
    expected = predictor(answer, document)
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        with zipfile.ZipFile(package) as archive: archive.extractall(directory)
        (directory/'weights').mkdir()
        for source in model_features.weights_files(weights): shutil.copyfile(source, directory/'weights'/source.name)
        candidate = directory/'candidate'; candidate.mkdir()
        shutil.copyfile(head, candidate/'model_head.json')
        payload = json.loads(head.read_text())
        if 'pair_verifier' in payload:
            for source in pair_verifier.verify_files(head, payload['pair_verifier']):
                target = candidate/payload['pair_verifier']['directory']/source.name
                target.parent.mkdir(exist_ok=True); shutil.copyfile(source, target)
        code = """import runpy,socket,sys
from pathlib import Path
def denied(*args,**kwargs):raise RuntimeError('network forbidden in offline frozen-candidate smoke')
socket.socket.connect=denied;socket.socket.connect_ex=denied;socket.create_connection=denied
sys.argv=['spanver','verify','--backend','model','--weights','weights','--head','candidate/model_head.json','--answer',sys.argv[1],'--document',sys.argv[2]]
runpy.run_module('spanver',run_name='__main__')
"""
        environment = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
        result = subprocess.run([sys.executable, '-c', code, answer, document], cwd=directory, env=environment,
                                text=True, capture_output=True, timeout=120)
        actual = json.loads(result.stdout) if result.returncode == 0 else {}
        return {'outside_checkout': True, 'network_denied': True, 'returncode': result.returncode,
                'same_spans_and_ai_share': actual.get('spans') == expected['spans'] and actual.get('ai_share') == expected['ai_share'],
                'all_pass': result.returncode == 0 and actual.get('spans') == expected['spans'] and actual.get('ai_share') == expected['ai_share']}


def verify_origin(freeze, directory):
    """Completed CI origin plus receipt/head/bundle pins, never filename trust."""
    candidate = freeze['candidate']
    run_id, artifact_id = candidate['artifact_run'], candidate['artifact_id']
    run = json.loads(subprocess.check_output([
        'gh', 'api', f'repos/Igorr112323/Smarty_Chumkov/actions/runs/{run_id}'], text=True))
    if (run.get('id') != run_id or run.get('status') != 'completed' or run.get('conclusion') != 'success'
            or run.get('head_sha') != freeze['runtime_measurement_source_sha']):
        raise ValueError('frozen repair origin must be the completed successful CI source')
    artifact = json.loads(subprocess.check_output([
        'gh', 'api', f'repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{artifact_id}'], text=True))
    if (artifact.get('id') != artifact_id or artifact.get('name') != candidate['artifact_name']
            or artifact.get('expired') is not False or artifact.get('workflow_run', {}).get('id') != run_id):
        raise ValueError('frozen artifact identity/origin differs')
    receipt_path = artifact_path(directory, 'runtime-repair.json')
    if sha256(receipt_path) != freeze['runtime_repair_receipt_sha256']:
        raise ValueError('downloaded completed repair receipt differs from frozen SHA')
    receipt = json.loads(receipt_path.read_text())
    if (str(receipt.get('provenance', {}).get('run_id')) != str(run_id)
            or receipt['provenance'].get('sha') != freeze['runtime_measurement_source_sha']
            or receipt.get('all_pass') is not True or receipt.get('blind_read') is not False
            or receipt.get('held_read') is not False):
        raise ValueError('repair receipt must be completed, pre-blind and no-held')
    measured = receipt['bases']['retained-ensemble']['variants']['combined']
    if (measured['head_sha256'] != candidate['head_sha256']
            or measured['bundle_sha256'] != candidate['weights_sha256']
            or measured.get('actual_val_exact') is not True
            or not all(measured['proof'].get(key) is True for key in (
                'feature_byte_exact', 'scored_table_byte_exact', 'every_unique_original_neural_input_present'))):
        raise ValueError('frozen full repair requires all measured exactness/coverage/val checks')


def refuse_duplicate_control():
    current = os.environ.get('GITHUB_RUN_ID')
    source = os.environ['GITHUB_SHA']
    # REST filters work with the repository's older gh CLI as well as hosted CI;
    # do not depend on newer `gh run list --commit/--event` flags.
    runs = json.loads(subprocess.check_output([
        'gh', 'api', 'repos/Igorr112323/Smarty_Chumkov/actions/workflows/train.yml/runs'
        +'?head_sha='+source+'&event=workflow_dispatch&per_page=100'], text=True))['workflow_runs']
    for run in runs:
        if run.get('head_sha') != source or str(run['id']) == current: continue
        jobs = json.loads(subprocess.check_output([
            'gh', 'api', 'repos/Igorr112323/Smarty_Chumkov/actions/runs/'+str(run['id'])+'/jobs?per_page=100'], text=True))['jobs']
        if any('session-v5-control' in job['name'] and job.get('conclusion') != 'skipped' for job in jobs):
            raise ValueError('this frozen source already has a candidate-control attempt; no repeat/blind tuning')


def run(a):
    freeze = json.loads(Path(a.freeze).read_text())
    if freeze.get('schema') != SCHEMA or freeze.get('held_read') is not False or freeze.get('candidate_blind_read') is not False:
        raise ValueError('explicit pre-blind, no-held freeze required')
    if freeze['runtime_sources_sha256'] != runtime_sources(): raise ValueError('runtime/evaluator/timer source differs from frozen manifest')
    if sha256(ROOT/'docs/protocol.md') != freeze['protocol_sha256']:
        raise ValueError('protocol differs from frozen manifest')
    candidate = freeze['candidate']
    if str(candidate['artifact_run']) != str(a.artifact_run): raise ValueError('downloaded artifact run differs from freeze')
    verify_origin(freeze, a.artifact_directory)
    head = artifact_path(a.artifact_directory, candidate['head_relative_path'])
    weights = artifact_path(a.artifact_directory, candidate['weights_relative_path'])
    if sha256(head) != candidate['head_sha256'] or model_features.weights_sha(weights) != candidate['weights_sha256']:
        raise ValueError('frozen head/encoder bundle SHA differs')
    # Same public entry point as the real CLI/unchanged benchmark: retain
    # every-call head/auxiliary guards rather than bypassing the runtime cache.
    def predictor(answer, document): return verify_model(answer, document, weights, head)
    _, val, data = load_registry(a.registry, with_provenance=True)
    if data['training_data_sha256'] != freeze['training_data_sha256']: raise ValueError('TRAIN/val registry differs from freeze')
    measured = metrics(val, lambda p: predictor(p['model_output'], p['document_text'])['spans'])
    if measured != freeze['expected_val']: raise ValueError('actual frozen candidate val differs from selection, no blind read')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    package = build(out/'package')
    expected_package = (ROOT/'package.sha256').read_text().split()[0]
    if sha256(package) != expected_package or expected_package != freeze['package_sha256']:
        raise ValueError('source package differs from committed/frozen pin')
    offline = offline_smoke(package, weights, head, predictor)
    report = {'provenance': provenance(), 'scope': 'one aggregate-only post-freeze candidate semantic control; no selection/training/held',
              'freeze_sha256': sha256(a.freeze), 'candidate': candidate, 'val': measured,
              'package_sha256': sha256(package), 'offline_delivery': offline, 'held_read': False,
              'candidate_blind_read': False, 'all_pass': False, 'runtime_promoted': False}
    write_json(out/'session-v5-control.json', report)
    if not offline['all_pass']: raise ValueError('offline candidate CLI delivery failed, no blind read')
    refuse_duplicate_control()
    # This is the ONLY frozen-candidate semantic evaluation. Existing unit
    # tests may check authored fixture structure/reachability, not this model. No case IDs,
    # texts, predictions, outcomes or debugging traceback leave this function.
    report['candidate_blind_read'] = True
    write_json(out/'session-v5-control.json', report)
    try:
        fixture = ROOT/'tests/fixtures/semantic_acceptance.json'
        if sha256(fixture) != freeze['semantic_fixture_sha256']:
            raise ValueError('blind fixture identity differs from prior CI pin')
        def checked(answer, document): return validate_payload(predictor(answer, document), answer)
        aggregate = {k: v for k, v in semantic(checked, fixture).items() if k != 'cases'}
        report.update(semantic=aggregate, semantic_schema_passed=True,
                      all_pass=aggregate['passed'] == aggregate['total'] == 32
                      and aggregate['clean_passed'] == 8 and aggregate['errors_caught'] == 24)
    except Exception as error:
        report.update(semantic_schema_or_inference_error_type=type(error).__name__, all_pass=False)
    write_json(out/'session-v5-control.json', report)
    print(json.dumps({k: v for k, v in report.items() if k in ('scope', 'semantic', 'all_pass', 'held_read', 'candidate_blind_read')}, ensure_ascii=False))
    return int(not report['all_pass'])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--freeze', required=True); p.add_argument('--artifact-directory', required=True); p.add_argument('--artifact-run', required=True)
    p.add_argument('--registry', default='out/data'); p.add_argument('--out', default='out/session-v5-control'); a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('single post-freeze control is CI workflow_dispatch only, before any local/protected IO')
    if os.environ.get('GITHUB_RUN_ATTEMPT') != '1': p.error('blind candidate control must not be rerun')
    return run(a)


if __name__ == '__main__': raise SystemExit(main())
