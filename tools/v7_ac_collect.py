# SPDX-License-Identifier: MIT
"""P1A3 zero-fit A/C saved-evidence collector; Checks REST is the return path.

No production reader, model, evaluator, candidate decoder, or training module is
imported here. The historical reader authenticates outer bytes before opening
its unchanged exact physical A/C allowlist. Only saved counts, masks, features,
and design facts are audited. A scores are never reconstructed. All online CLI
stages require genuine first-attempt Actions context; offline tests use pure
functions, not a fabricated Actions environment.
"""
import argparse
import ast
import base64
from collections import Counter
from copy import deepcopy
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import v7_ac_evidence_reader as reader
from tools import v7_ac_saved_evidence as prior

BASE = '82c2cf73b55481208c7ce92297345ffe7b03215c'
BRANCH = reader.BRANCH
REPOSITORY = reader.REPOSITORY
WORKFLOW = '.github/workflows/ci.yml'
WORKFLOW_ID = 418451279
JOB = 'p1a3-ac-evidence'
PLAN = 'data/p1a3_ac_evidence_plan.json'
PUBLIC = ROOT / 'out/p1a3-ac/public'
CONTROL = ROOT / 'out/p1a3-ac/control.json'
TEST_RECEIPT = ROOT / 'out/p1a3-ac/tests.json'
JSON_NAME = 'p1a3-ac-saved-evidence.json'
MD_NAME = 'p1a3-ac-saved-evidence.md'
BASE_CI_SHA = 'f8b35babba6b22ca43a8f641a12e2c04744558fcf49daad360162f0564e81ab0'
MAX_RAW = 96 * 1024
MAX_B64 = 132000
PART_CHARS = 48000
SCHEMA = 'p1a3-ac-saved-evidence-v1'
STATUS = 'COLLECTED / NO NEW FIT AUTHORIZED'
PROBE_NAME = 'P1A3 AC Evidence API'
PROBE_MARKER = 'P1A3_API_RETURN_CHANNEL_PROBE_OK'
STOP_MARKER = 'P1A3_NO_COMPLETE_MEASUREMENT'
STOP_STATES = ('GUARD_FAILED', 'PROBE_FAILED', 'TESTS_FAILED', 'SOURCE_READ_FAILED',
               'ANALYSIS_FAILED', 'SCHEMA_FAILED', 'PUBLISH_FAILED', 'NO_COMPLETE_MEASUREMENT')
FEATURES = ('lexical_probability', 'lexical_logit', 'log_characters', 'log_words',
            'answer_length_fraction', 'start_fraction', 'end_fraction', 'whole_answer',
            'DL_mean', 'DL_max', 'DL_min', 'DL_start', 'DL_end', 'DL_std',
            'DL_above_half_fraction', 'DL_mean_minus_lexical')
CONFIGS = tuple({'max_spans': m, 'nms_iou': n, 'min_span_tokens': k}
                for m in (1, 3, None) for n in (.1, .5) for k in (1, 2))
GATES = prior.GATES
ARMS = ('frozen', 'ranker', 'joint_gate', 'ranker_gate', 'W8')
SOURCES = {'ranker': 'pairwise-localization', 'joint_gate': 'frozen-plus-clean-gate',
           'ranker_gate': 'pairwise-plus-clean-gate'}
COUNT_KEYS = ('TP', 'FP', 'FN', 'tTP', 'tFP', 'tFN', 'tTN')
HIST_KEYS = ('0', '1', '2', '3', '4', '5_9', '10_plus')
COMPONENTS = ('SpanF1', 'preference_0_38', 'lower_tokenFPR',
              'candidate_threshold_is_None', 'earlier_grid_index')
NULLS = (
    ('A_document_coverage_profiles', 'not_physically_opened', 'optional_A_records_not_allowlisted'),
    ('A_genuine_head_OOF_scores_ranks_margins_stage', 'not_genuine_head_oof',
     'head_fitted_on_all_A_no_nested_head_oof_saved'),
    ('C_candidate_quantiles_AUROC_AUPRC_ranks_margins', 'not_physically_saved',
     'candidate_scores_only_in_forbidden_mixed_member'),
    ('C_all_candidates_high_or_low', 'not_physically_saved',
     'zero_emission_does_not_imply_all_candidates_low'),
    ('C_universe_absence_and_full_per_gold_first_loss', 'not_physically_saved',
     'seven_counts_do_not_identify_candidate_or_gold_stages'),
    ('C_paired_span_identity_transitions', 'not_physically_saved',
     'seven_counts_do_not_identify_span_identity'),
    ('A_C_four_gold_type_breakdowns', 'not_physically_opened', 'type_labels_only_mixed_gold'),
    ('A_C_candidate_score_calibration_shift', 'not_genuine_head_oof',
     'A_head_OOF_absent_and_C_scores_mixed'),
)
ALLOWED_R = frozenset((WORKFLOW, PLAN, 'tools/v7_ac_collect.py',
                       'tests/test_v7_ac_saved_evidence.py', 'tools/v7_ac_evidence_reader.py'))
TEST_NODES = (
    'tests/test_v7_ac_saved_evidence.py',
    'tests/test_v7_span_mechanism_diagnostic.py',
    'tests/test_v7_selection_repair.py::test_fixed_C_grid_and_gate_factorization_match_every_frozen_decoder_on_authored_inputs',
    'tests/test_v7_wave8_fixed_policy_gate.py::test_only_gate_threshold_changes_and_every_C_pair_count_is_retained',
    'tests/test_v7_wave8_fixed_policy_gate.py::test_whole_answer_subset_and_per_pair_FP_tokenFP_monotonicity',
    'tests/test_v7_wave8_fixed_policy_gate.py::test_all_ties_keep_no_gate_and_exact_original_predictions',
    'tests/test_v7_wave8_fixed_policy_gate.py::test_T_gold_cannot_change_the_C_choice_or_the_target_decisions',
    'tests/test_v7_wave8_fixed_policy_gate.py::test_C_order_scope_and_finite_gate_guards',
    'tests/test_v7_wave8_fixed_policy_gate.py::test_base_recalibration_is_prohibited',
    'tests/test_ci_evidence.py',
)


def fail(code):
    raise reader.ProtocolError(code)


def require(condition, code):
    if not condition:
        fail(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False).encode('ascii')


def regular_bytes(path, maximum):
    path = Path(path)
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'regular_path_required')
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_size <= maximum,
            'regular_file_bound')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        now = os.fstat(fd)
        require((s.st_dev, s.st_ino, s.st_size) == (now.st_dev, now.st_ino, now.st_size),
                'regular_file_race')
        with os.fdopen(fd, 'rb', closefd=False) as handle:
            raw = handle.read(maximum + 1)
        require(len(raw) == s.st_size, 'regular_file_size_changed')
        return raw
    finally:
        os.close(fd)


def git_bytes(*args, root=ROOT):
    import subprocess
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True,
                            timeout=60, env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
    require(result.returncode == 0, 'git_read_failed')
    return result.stdout


def structural_equivalence(original, current):
    """Deep equality of the entire old control plane, not a text allowlist."""
    import yaml
    require(len(original) == 30437 and reader.sha(original) == BASE_CI_SHA, 'base_ci_pin')
    before = yaml.load(original, Loader=yaml.BaseLoader)
    after = yaml.load(current, Loader=yaml.BaseLoader)
    require(set(before) == set(after), 'workflow_top_level_keys')
    require({k: v for k, v in before.items() if k != 'jobs'} ==
            {k: v for k, v in after.items() if k != 'jobs'}, 'workflow_top_level_changed')
    require(set(after['jobs']) == set(before['jobs']) | {JOB}, 'workflow_job_set')
    for name, job in before['jobs'].items():
        expected = deepcopy(job)
        if name == 'public-evidence':
            expected['if'] += " && !startsWith(inputs.evidence_run, 'p1a3-ac:')"
        else:
            require(job['if'] == "inputs.evidence_run == ''", 'ordinary_job_condition')
        require(after['jobs'][name] == expected, 'old_job_semantics_changed')
    new = after['jobs'][JOB]
    require(new == expected_job(), 'collector_job_not_exact')
    # These are the exact old predicates, not a general GitHub expression eval.
    def active(doc, event, evidence, artifact):
        result = set()
        for name in doc['jobs']:
            if name == JOB:
                if event == 'workflow_dispatch' and evidence.startswith('p1a3-ac:') and artifact == '':
                    result.add(name)
            elif name == 'public-evidence':
                if event == 'workflow_dispatch' and evidence and (JOB not in doc['jobs'] or not evidence.startswith('p1a3-ac:')):
                    result.add(name)
            elif evidence == '':
                result.add(name)
        return result
    for event, value, artifact in (('pull_request', '', ''), ('push', '', ''),
                                    ('workflow_dispatch', '', ''),
                                    ('workflow_dispatch', '49431068465', 'ci-py3.11-clean')):
        require(active(before, event, value, artifact) == active(after, event, value, artifact),
                'legacy_activation_changed')
    sentinel = 'p1a3-ac:' + '0' * 64
    require(active(after, 'workflow_dispatch', sentinel, '') == {JOB}, 'sentinel_activation')
    for event, artifact in (('push', ''), ('pull_request', ''), ('workflow_dispatch', 'nonempty')):
        require(active(after, event, sentinel, artifact) == set(), 'sentinel_wrong_event_or_artifact')
    return True


def expected_job():
    """Parsed BaseLoader representation; mirrored by focused workflow tests."""
    import yaml
    return yaml.load(COLLECTOR_JOB_YAML, Loader=yaml.BaseLoader)[JOB]


def source_guard(root=ROOT):
    original = git_bytes('show', BASE + ':' + WORKFLOW, root=root)
    structural_equivalence(original, (Path(root) / WORKFLOW).read_bytes())
    # Original exporter is executed in memory, never rewrites historical files.
    require(prior.encode(prior.build(root)) == (Path(root) / prior.OUT).read_bytes(),
            'old_exporter_json_identity')
    require(prior.render_markdown(prior.build(root)).encode() == (Path(root) / prior.MD).read_bytes(),
            'old_exporter_md_identity')
    require(prior.static_guard(root), 'historical_static_guard')
    old_tests = git_bytes('show', BASE + ':tests/test_v7_ac_saved_evidence.py', root=root)
    new_tests = (Path(root) / 'tests/test_v7_ac_saved_evidence.py').read_bytes()
    require(new_tests.startswith(old_tests), 'original_74_test_semantics_changed')
    names = [n.name for n in ast.parse(new_tests).body if isinstance(n, ast.FunctionDef)]
    require(len(names) == len(set(names)), 'overridden_original_test')
    tree = ast.parse((Path(root) / 'tools/v7_ac_collect.py').read_bytes())
    banned = {'fit', 'probabilities', 'scored', 'decode_policy', 'downloaded', 'fetch',
              'extract_archive', 'extractall', 'extract', 'open_registered_parent', 'fold_inputs',
              'load_gold', 'backward', 'step', 'make_model', 'train', 'apply_meta', 'initial_logits',
              'eval', 'exec', 'compile', '__import__'}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            require(getattr(node.func, 'attr', getattr(node.func, 'id', None)) not in banned,
                    'forbidden_collector_call')
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or '']
            require(not any(m.startswith(('torch', 'transformers', 'sklearn', 'spanver', 'tools.v7_wave'))
                            for m in modules), 'forbidden_collector_import')
    return True


def validate_plan(root=ROOT):
    root = Path(root)
    raw = regular_bytes(root / PLAN, 256 * 1024)
    plan = reader.strict_json(raw)
    require(plan['schema'] == 'p1a3-ac-evidence-plan-v1' and plan['base_commit'] == BASE
            and plan['branch'] == BRANCH and plan['workflow'] == WORKFLOW
            and plan['workflow_id'] == WORKFLOW_ID and plan['job'] == JOB, 'plan_identity')
    expected = [binding_record(b) for b in prior.committed_bindings(root)]
    require(plan['artifacts'] == expected, 'plan_source_bindings')
    require(plan['allowlist'] == {'W7': list(reader.W7_REQUIRED), 'W8': list(reader.W8_REQUIRED)},
            'plan_allowlist')
    require(plan['test_nodes'] == list(TEST_NODES), 'plan_test_nodes')
    require(plan['parent_runs'] == PARENT_RUNS, 'plan_parent_runs')
    require(plan['protocol'] == PROTOCOL, 'plan_protocol')
    require(set(plan['files_sha256']) == PLAN_FILES, 'plan_executable_set')
    for path, digest in plan['files_sha256'].items():
        require(reader.sha(regular_bytes(root / path, 4 * 1024 * 1024)) == digest, 'plan_file_pin')
    require(plan['base_ci'] == {'bytes': 30437, 'sha256': BASE_CI_SHA}, 'plan_base_workflow')
    require(plan['historical_sha256'] == HISTORICAL_PINS, 'plan_historical_pins')
    for path, digest in HISTORICAL_PINS.items():
        require(reader.sha(regular_bytes(root / path, 4 * 1024 * 1024)) == digest, 'historical_pin')
    return plan, reader.sha(raw)


def binding_record(b):
    return {'run_id': b.run, 'head_sha': b.head, 'artifact_id': b.artifact_id,
            'name': b.name, 'zip_bytes': b.size, 'zip_sha256': b.digest}


def basic_context(env, event, head, parent, plan_sha):
    """Pure validator. Online CLI supplies real files/env/git; tests do not."""
    require(env.get('GITHUB_ACTIONS') == 'true' and env.get('GITHUB_EVENT_NAME') == 'workflow_dispatch'
            and env.get('GITHUB_REPOSITORY') == REPOSITORY and env.get('GITHUB_REF') == 'refs/heads/' + BRANCH
            and env.get('GITHUB_REF_NAME') == BRANCH and env.get('GITHUB_RUN_ATTEMPT') == '1', 'actions_context')
    require(re.fullmatch(r'[1-9][0-9]{0,14}', env.get('GITHUB_RUN_ID', '')) is not None,
            'actions_run_id')
    require(re.fullmatch(r'[0-9a-f]{40}', head) is not None and head == env.get('GITHUB_SHA')
            and parent == BASE, 'runner_commit_binding')
    require(env.get('GITHUB_WORKFLOW_REF') == REPOSITORY + '/' + WORKFLOW + '@refs/heads/' + BRANCH,
            'workflow_ref_binding')
    inputs = event.get('inputs', {})
    sentinel = 'p1a3-ac:' + plan_sha
    require(re.fullmatch(r'p1a3-ac:[0-9a-f]{64}', env.get('P1A3_DISPATCH', '')) is not None
            and env['P1A3_DISPATCH'] == sentinel and inputs.get('evidence_run') == sentinel
            and inputs.get('evidence_artifact') == '' and env.get('P1A3_EVIDENCE_ARTIFACT') == '',
            'dispatch_sentinel_binding')
    return {'run_id': int(env['GITHUB_RUN_ID']), 'head_sha': head, 'plan_sha256': plan_sha,
            'branch': BRANCH, 'workflow': WORKFLOW, 'attempt': 1}


def runner_context():
    require(sys.version_info[:3] == (3, 11, 18), 'runner_python_pin')
    require(all(os.environ.get(k) == '1' for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE',
                                                   'HF_DATASETS_OFFLINE')), 'runner_offline_flags')
    plan, plan_sha = validate_plan()
    head = str(git_bytes('rev-parse', 'HEAD').strip(), 'ascii')
    parent = str(git_bytes('rev-parse', 'HEAD^').strip(), 'ascii')
    env = os.environ
    require(env.get('GITHUB_EVENT_PATH') is not None, 'missing_real_event_file')
    event = reader.strict_json(regular_bytes(env['GITHUB_EVENT_PATH'], 4 * 1024 * 1024))
    context = basic_context(env, event, head, parent, plan_sha)
    changed = set(str(git_bytes('diff', '--name-only', BASE, 'HEAD'), 'utf-8').splitlines())
    require(changed <= ALLOWED_R and {WORKFLOW, PLAN, 'tools/v7_ac_collect.py',
            'tests/test_v7_ac_saved_evidence.py'} <= changed, 'runner_commit_scope')
    require(not git_bytes('diff', 'HEAD', '--', *sorted(ALLOWED_R)), 'runner_source_modified')
    return plan, context


class APIError(reader.ProtocolError):
    def __init__(self, status):
        super().__init__('checks_or_actions_api_failed')
        self.status = status if type(status) is int and 100 <= status <= 599 else None


class API:
    """Bounded API-only JSON client. No redirects, header/URL/error disclosure."""
    def __init__(self, token):
        require(type(token) is str and 0 < len(token) <= 8192
                and all(33 <= ord(c) <= 126 for c in token), 'api_auth_unavailable')
        self._token = token

    def request(self, method, path, body=None):
        import ssl
        import urllib.error
        import urllib.request
        require(method in ('GET', 'POST', 'PATCH') and type(path) is str
                and re.fullmatch(r'[A-Za-z0-9_./?=&%+-]+', path) is not None
                and not path.startswith('/') and '..' not in path, 'api_path')
        class RejectRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        opener = urllib.request.build_opener(RejectRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        headers = {'Authorization': 'Bearer ' + self._token, 'Accept': 'application/vnd.github+json',
                   'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'P1A3-zero-fit-checks'}
        raw = None if body is None else canonical(body)
        if raw is not None:
            require(len(raw) <= 64 * 1024, 'api_request_bound')
            headers['Content-Type'] = 'application/json'
        req = urllib.request.Request('https://api.github.com/repos/' + REPOSITORY + '/' + path,
                                     data=raw, headers=headers, method=method)
        try:
            with opener.open(req, timeout=90) as response:
                require(response.status in (200, 201), 'api_response_status')
                require(response.headers.get_content_type() == 'application/json', 'api_content_type')
                data = response.read(8 * 1024 * 1024 + 1)
            require(len(data) <= 8 * 1024 * 1024, 'api_response_bound')
            return reader.strict_json(data)
        except urllib.error.HTTPError as error:
            status = error.code
            error.close()
            raise APIError(status) from None
        except (OSError, urllib.error.URLError):
            raise APIError(None) from None


def pages(api, path, key, maximum=1000):
    require('per_page=' not in path and 'page=' not in path, 'pagination_path')
    sep = '&' if '?' in path else '?'
    result = []
    for page in range(1, maximum // 100 + 2):
        packet = api.request('GET', path + sep + 'per_page=100&page=' + str(page))
        items = packet[key]
        require(type(items) is list and len(items) <= 100, 'pagination_schema')
        result.extend(items)
        require(len(result) <= maximum and packet.get('total_count', len(result)) <= maximum,
                'pagination_bound')
        if len(items) < 100:
            require(packet.get('total_count', len(result)) == len(result), 'pagination_incomplete')
            return result
    fail('pagination_incomplete')


def check_run_context(api, context):
    run = api.request('GET', 'actions/runs/' + str(context['run_id']))
    require(run.get('id') == context['run_id'] and run.get('head_sha') == context['head_sha']
            and run.get('head_branch') == BRANCH and run.get('path') == WORKFLOW
            and run.get('workflow_id') == WORKFLOW_ID and run.get('event') == 'workflow_dispatch'
            and run.get('run_attempt') == 1 and run.get('name') == 'ci', 'actual_run_binding')
    jobs = pages(api, 'actions/runs/' + str(context['run_id']) + '/jobs?filter=latest', 'jobs', 100)
    live = [j for j in jobs if j.get('conclusion') != 'skipped']
    require(len(live) == 1 and live[0].get('name') == JOB and live[0].get('run_id') == context['run_id']
            and all(j.get('name') in set(expected_old_jobs()) | {JOB} for j in jobs),
            'only_collector_may_execute')
    return run


def expected_old_jobs():
    # Structural guard separately proves these IDs against the pinned YAML.
    return ('ownership-policy', 'tests', 'v7-authored-training-current', 'v7-wave2-authored-current',
            'v7-authored-modern-current', 'v7-integrity-historical-fixtures',
            'v7-training-infrastructure-historical-fixtures', 'v6-historical-fixtures',
            'v7-sealed-source-historical-fixtures', 'v7-wave2-historical-code-gate',
            'annotation-ui-fixtures', 'public-evidence')


def authenticate_sources(api, plan):
    for expected in plan['parent_runs']:
        actual = api.request('GET', 'actions/runs/' + str(expected['id']))
        require(all(actual.get(k) == v for k, v in expected.items()), 'parent_run_binding')
    result = {}
    for b in prior.committed_bindings():
        actual = api.request('GET', 'actions/artifacts/' + str(b.artifact_id))
        b.check(actual)
        result[b.artifact_id] = actual
    return result


def write_control(context, phase, verified):
    require(phase in ('guarded', 'collecting', 'complete', *STOP_STATES)
            and type(verified) is int and 0 <= verified <= 6, 'control_state')
    CONTROL.parent.mkdir(parents=True, exist_ok=True)
    raw = canonical({'context': context, 'phase': phase, 'verified_artifacts': verified})
    CONTROL.write_bytes(raw)


def read_control(context):
    value = reader.strict_json(regular_bytes(CONTROL, 4096))
    require(set(value) == {'context', 'phase', 'verified_artifacts'} and value['context'] == context
            and value['phase'] in ('guarded', 'collecting', 'complete', *STOP_STATES)
            and type(value['verified_artifacts']) is int and 0 <= value['verified_artifacts'] <= 6,
            'control_binding')
    return value


def online_guard(api, plan, context):
    check_run_context(api, context)
    runs = pages(api, 'actions/workflows/ci.yml/runs?branch=arena%2Fa09b0669-smarty-chumkov',
                 'workflow_runs', 1000)
    require(sum(r.get('id') == context['run_id'] for r in runs) == 1, 'history_current_run')
    for run in runs:
        if run['id'] == context['run_id']:
            continue
        jobs = pages(api, 'actions/runs/' + str(run['id']) + '/jobs?filter=all', 'jobs', 500)
        require(not any(j.get('name') == JOB for j in jobs), 'prior_collector_job_exists')
    authenticate_sources(api, plan)
    write_control(context, 'guarded', 0)


def npz_arrays(raw, keys):
    import numpy as np
    require(type(raw) is bytes and 0 < len(raw) <= reader.MAX_MEMBER, 'npz_size')
    with zipfile.ZipFile(io.BytesIO(raw)) as packet:
        infos = packet.infolist()
        require(len(infos) == len(keys) and {i.filename for i in infos} == {k + '.npy' for k in keys}
                and sum(i.file_size for i in infos) <= reader.MAX_TOTAL
                and all(0 <= i.file_size <= reader.MAX_MEMBER and not i.flag_bits & 65
                        and i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        for i in infos), 'npz_inner_schema')
    with np.load(io.BytesIO(raw), allow_pickle=False) as packet:
        require(set(packet.files) == set(keys), 'npz_keys')
        result = {k: packet[k] for k in keys}
    require(all(v.dtype.kind in 'biuf' and v.size <= 16 * 10**6 and np.isfinite(v).all()
                for v in result.values()), 'npz_finite_numeric_only')
    return result


def row_order(raw):
    values = reader.strict_json(raw)
    require(type(values) is list and 1 <= len(values) <= 1000
            and all(type(v) is str and 0 < len(v) <= 256 for v in values)
            and len(set(values)) == len(values), 'private_order_schema')
    return values


def histogram(values):
    result = dict.fromkeys(HIST_KEYS, 0)
    for v in values:
        n = int(v)
        require(n >= 0, 'histogram_negative')
        key = str(n) if n < 5 else '5_9' if n < 10 else '10_plus'
        result[key] += 1
    return result


def count_object(row):
    return {k: int(v) for k, v in zip(COUNT_KEYS, row)}


def point(row):
    f1, fpr = prior.rates(row)
    return {'counts': count_object(row), 'SpanF1': f1, 'tokenFPR': fpr}


def delta(after, before):
    return {'counts': count_object(after - before),
            'SpanF1': prior.rates(after)[0] - prior.rates(before)[0],
            'tokenFPR': prior.rates(after)[1] - prior.rates(before)[1]}


def policy_public(policy):
    return {'t': policy['threshold'], 'd': CONFIGS.index(policy['decoder']),
            'g': policy['gate_threshold'], 'i': policy['grid_index']}


def base_grid():
    return [{'threshold': i / 100, 'decoder': dict(config)} for config in CONFIGS for i in range(101)] + [
        {'threshold': None, 'decoder': dict(CONFIGS[0])}]


def gate_masks(gate):
    import numpy as np
    return np.asarray([np.ones(len(gate), dtype=bool) if t is None else gate >= t for t in GATES])


def expand_counts(grid, counts, empty, gate, gated):
    import numpy as np
    thresholds = GATES if gated else (None,)
    masks = gate_masks(gate) if gated else np.ones((1, len(gate)), dtype=bool)
    candidates = [{**p, 'gate_threshold': t} for t in thresholds for p in grid]
    totals = np.concatenate([np.where(m[None, :, None], counts, empty[None, :, :]).sum(axis=1)
                             for m in masks])
    return candidates, totals, masks


def audit_saved_policy(grid, totals, saved, budget, grid_sha):
    """Linear-time equality audit; no replacement policy or candidate table.

    The historical pure audit emits an O(grid^2) tie table. That table is needed
    for W8's ten choices, not for W7's 12130 choices. The original exact tuple
    and saved dictionary are checked here without a new selection/use path.
    """
    import numpy as np
    require(totals.shape == (len(grid), 7) and totals.dtype.kind in 'iu' and (totals >= 0).all(),
            'W7_selector_totals')
    points = [prior.rates(row) for row in totals]
    eligible = [i for i, (_, fpr) in enumerate(points) if budget is None or fpr <= budget]
    require(bool(eligible), 'W7_no_eligible_saved_policy')
    winner = max(eligible, key=lambda i: (points[i][0], points[i][1] <= .38, -points[i][1],
                                          grid[i]['threshold'] is None, -i))
    expected = {**grid[winner], 'grid_index': winner, 'grid_sha256': grid_sha,
                'family': 'no_unit_merge', 'calibration_budget': budget,
                'calibration_SpanF1': points[winner][0], 'calibration_tokenFPR': points[winner][1],
                'equal_F1_preferred_tokenFPR': .38, 'target_labels_used_for_policy': False,
                'per_type_thresholds': False}
    require(saved == expected, 'W7_saved_selector_equality')
    return True


def saved_policy_rows(members):
    value = reader.strict_json(members['C-selected-policies.json'])
    require(value == reader.strict_json(members['own-C/C-selected-policies.json']),
            'C_selected_copies_mismatch')
    expected = {}
    for short, source in SOURCES.items():
        for budget in (.35, .38, .40, None):
            name = source + ('__max_span_f1' if budget is None else '__fpr_budget' +
                             ('' if budget == .40 else '__C' + f'{budget:.2f}'.replace('.', '_')))
            expected[name] = (short, budget)
    require(type(value) is dict and set(value) == set(expected), 'saved_C_policy_set')
    return [(short, budget, value[name]) for name, (short, budget) in expected.items()]


def load_C(members):
    import numpy as np
    order = row_order(members['own-C/C-row-order.json'])
    raw = npz_arrays(members['own-C/C-answer-gate-and-empty-counts.npz'], ('gate', 'empty'))
    gate, empty = raw['gate'], raw['empty']
    require(gate.shape == (len(order),) and gate.dtype.kind == 'f' and ((gate >= 0) & (gate <= 1)).all(),
            'C_gate_shape_range')
    grids, counts = {}, {}
    receipts = reader.strict_json(members['own-C/C-grid-bindings.json'])
    for source in ('ranker', 'frozen'):
        prefix = 'own-C/calibration/' + source + '/'
        require(row_order(members[prefix + 'C-row-order.json']) == order, 'C_base_order')
        grids[source] = reader.strict_json(members[prefix + 'C-grid.json'])
        require(grids[source] == base_grid(), 'C_frozen_grid_changed')
        counts[source] = npz_arrays(members[prefix + 'C-counts.npz'], ('counts',))['counts']
        prior.count_identities(counts[source], empty)
        require(counts[source].shape == (len(grids[source]), len(order), 7), 'C_counts_shape')
        require(np.array_equal(counts[source][-1], empty), 'C_empty_policy_counts')
    expanded = {}
    for short, source in SOURCES.items():
        key = 'frozen' if short == 'joint_gate' else 'ranker'
        candidates, totals, masks = expand_counts(grids[key], counts[key], empty, gate, short != 'ranker')
        receipt = receipts[source]
        prefix = 'own-C/calibration/' + key + '/'
        hashes = {name: reader.sha(members[prefix + name])
                  for name in ('C-counts.npz', 'C-grid.json', 'C-row-order.json')}
        require(receipt['base_source'] == key and receipt['base_grid_hashes'] == hashes
                and receipt['expanded_grid_sha256'] == prior.digest(candidates)
                and receipt['grid_size'] == len(candidates)
                and receipt['answer_gate_thresholds'] == list(GATES if short != 'ranker' else (None,)),
                'C_grid_receipt_binding')
        if short != 'ranker_gate':
            sub = 'own-C/' + source + '/'
            require(reader.strict_json(members[sub + 'C-grid.json']) == candidates
                    and reader.sha(members[sub + 'C-expanded-totals-and-masks.npz']) == receipt['expanded_totals_file_sha256'],
                    'C_expanded_file_binding')
            packet = npz_arrays(members[sub + 'C-expanded-totals-and-masks.npz'], ('totals', 'masks'))
            require(np.array_equal(packet['totals'], totals) and np.array_equal(packet['masks'], masks),
                    'C_expanded_count_mask_parity')
        expanded[short] = (candidates, totals, receipt['expanded_grid_sha256'])
    policies, audits = {}, []
    for short, budget, saved in saved_policy_rows(members):
        grid, totals, grid_sha = expanded[short]
        audit_saved_policy(grid, totals, saved, budget, grid_sha)
        policies[(short, budget)] = saved
        value = point(totals[saved['grid_index']])
        audits.append({'s': short, 'b': budget, 'p': policy_public(saved),
                       'c': value['counts'], 'f': value['SpanF1'], 'r': value['tokenFPR']})
    return {'order': order, 'gate': gate, 'empty': empty, 'grids': grids,
            'counts': counts, 'policies': policies, 'policy_audits': audits}


def policy_counts(C, source, policy):
    import numpy as np
    key = 'ranker' if source in ('ranker', 'ranker_gate') else 'frozen'
    wanted = {k: policy[k] for k in ('threshold', 'decoder')}
    matches = [i for i, p in enumerate(C['grids'][key]) if p == wanted]
    require(len(matches) == 1, 'policy_base_nonunique')
    threshold = policy.get('gate_threshold')
    require(threshold in GATES, 'policy_gate_not_frozen')
    mask = np.ones(len(C['empty']), dtype=bool) if threshold is None else C['gate'] >= threshold
    return np.where(mask[:, None], C['counts'][key][matches[0]], C['empty']), matches[0]


def arm_metrics(name, policy, counts, empty):
    import numpy as np
    positive = empty[:, 2] > 0
    predicted = counts[:, 0] + counts[:, 1]
    emitting = predicted > 0
    existence = {'TP': int((positive & emitting).sum()), 'FP': int((~positive & emitting).sum()),
                 'FN': int((positive & ~emitting).sum()), 'TN': int((~positive & ~emitting).sum())}
    require((counts[~positive, 0] == 0).all(), 'clean_span_TP')
    return {'arm': name, 'policy': policy_public(policy), **point(counts.sum(axis=0)),
            'pair_existence': existence, 'clean_emitting_pairs': existence['FP'],
            'clean_FP_spans': int(counts[~positive, 1].sum()),
            'predicted_span_histogram': histogram(predicted),
            'clean_FP_multiplicity': histogram(counts[~positive, 1])}


def abstentions(gate, threshold, baseline, empty):
    import numpy as np
    rejected = np.zeros(len(gate), dtype=bool) if threshold is None else gate < threshold
    positive = empty[:, 2] > 0
    emitted = (baseline[:, 0] + baseline[:, 1]) > 0
    return {'clean_rejected': int((rejected & ~positive).sum()),
            'positive_rejected': int((rejected & positive).sum()),
            'clean_emitting_abstained': int((rejected & ~positive & emitted).sum()),
            'positive_emitting_abstained': int((rejected & positive & emitted).sum())}


def gate_statistics(gate, empty):
    import numpy as np
    positive = empty[:, 2] > 0
    clean = ~positive
    require(positive.any() and clean.any(), 'gate_both_classes')
    # AUROC is exact Mann-Whitney with half credit for ties, within ONE fold.
    p, n = gate[positive], gate[clean]
    auc = float(((p[:, None] > n[None, :]) + .5 * (p[:, None] == n[None, :])).mean())
    order = np.argsort(-gate, kind='stable')
    y, scores = positive[order], gate[order]
    tp = fp = 0
    ap = 0.
    start = 0
    while start < len(scores):
        end = start + 1
        while end < len(scores) and scores[end] == scores[start]:
            end += 1
        added = int(y[start:end].sum())
        tp += added
        fp += end - start - added
        ap += (added / int(positive.sum())) * (tp / (tp + fp))
        start = end
    quantiles = {}
    for label, values in (('clean', n), ('positive', p)):
        quantiles[label] = dict(zip(('q0', 'q05', 'q25', 'q50', 'q75', 'q95', 'q100'),
                                   (float(v) for v in np.quantile(values, [0, .05, .25, .5, .75, .95, 1]))))
    confusion = []
    for threshold, mask in zip(GATES, gate_masks(gate)):
        tp, fp = int((mask & positive).sum()), int((mask & clean).sum())
        fn, tn = int(positive.sum()) - tp, int(clean.sum()) - fp
        confusion.append({'gate_threshold': threshold, 'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
                          'positive_pass_rate': tp / (tp + fn), 'clean_pass_rate': fp / (fp + tn)})
    return {'clean_pairs': len(n), 'positive_pairs': len(p), 'quantiles': quantiles,
            'AUROC': auc, 'AUPRC_average_precision_tie_grouped': ap, 'confusion': confusion}


def A_facts(members, C_gold):
    import numpy as np
    order = row_order(members['A-pair-order.json'])
    keys = ('vectors', 'labels', 'weights', 'coordinates', 'pair_offsets', 'qualities',
            'exact', 'answer_labels', 'answer_lengths')
    matrix = npz_arrays(members['A-inner-matrix.npz'], keys)
    x, offsets = matrix['vectors'], matrix['pair_offsets']
    n = len(order)
    require(x.ndim == 2 and x.shape[1] == 16 and 0 < len(x) <= 1000000 and abs(x).max() <= 10**6,
            'A_feature_shape')
    require(offsets.dtype.kind in 'iu' and offsets.shape == (n + 1,) and offsets[0] == 0
            and offsets[-1] == len(x) and (np.diff(offsets) > 0).all(), 'A_offsets')
    for key in ('labels', 'weights', 'qualities', 'exact'):
        require(matrix[key].shape == (len(x),), 'A_candidate_alignment')
    for key in ('answer_labels', 'answer_lengths'):
        require(matrix[key].shape == (n,), 'A_answer_alignment')
    require(matrix['coordinates'].shape == (len(x), 2) and matrix['coordinates'].dtype.kind in 'iu',
            'A_coordinate_alignment')
    require(np.isin(matrix['labels'], [0, 1]).all() and np.isin(matrix['exact'], [0, 1]).all()
            and ((matrix['qualities'] >= 0) & (matrix['qualities'] <= 1)).all()
            and np.array_equal(matrix['labels'], (matrix['qualities'] >= .5).astype(int))
            and np.array_equal(matrix['exact'], (matrix['qualities'] == 1).astype(int)), 'A_BCE_quality_identity')
    anchors = reader.strict_json(members['A-hard-positive-and-competitor-design.json'])
    require(type(anchors) is list and len(anchors) == n, 'A_design_pair_alignment')
    counts = Counter()
    reuse = []
    exact_indices, negative_indices = [], []
    signatures = {}
    for i, (pid, a0, b0, local) in enumerate(zip(order, offsets, offsets[1:], anchors)):
        a, b = int(a0), int(b0)
        gold = C_gold[pid]
        require(type(local) is list and matrix['answer_labels'][i] == int(gold > 0), 'A_C_label_binding')
        labels = matrix['labels'][a:b]
        coords = matrix['coordinates'][a:b]
        require((coords[:, 0] >= 0).all() and (coords[:, 1] >= coords[:, 0]).all()
                and (coords[:, 1] < matrix['answer_lengths'][i]).all(), 'A_native_coordinate_range')
        require(np.allclose(matrix['weights'][a:b], np.where(labels, 4., 1.) /
                            np.where(labels, 4., 1.).sum(), atol=1e-14, rtol=0), 'A_pair_normalized_BCE_weights')
        expected_negatives = np.where(labels == 0)[0].tolist()
        if gold:
            negative_indices.extend(a + j for j in expected_negatives)
        seen_gold = set()
        for anchor in local:
            require(type(anchor) is dict and set(anchor) == {'gold_index', 'candidate_index', 'exact',
                    'negative_indices', 'localization_indices'}, 'A_anchor_schema')
            gi, ci = anchor['gold_index'], anchor['candidate_index']
            require(type(gi) is int and 0 <= gi < gold and gi not in seen_gold
                    and type(ci) is int and 0 <= ci < b - a and labels[ci] == 1
                    and type(anchor['exact']) is bool, 'A_anchor_range')
            seen_gold.add(gi)
            require(anchor['negative_indices'] == expected_negatives, 'A_negative_role_identity')
            loc = anchor['localization_indices']
            require(type(loc) is list and len(set(loc)) == len(loc)
                    and all(type(j) is int and 0 <= j < b - a and j != ci for j in loc)
                    and (anchor['exact'] or not loc), 'A_competitor_scope')
            if anchor['exact']:
                require(matrix['exact'][a + ci] == 1, 'A_exact_anchor_identity')
                exact_indices.append(a + ci)
            counts['pairwise_negative_roles'] += len(expected_negatives)
            counts['localization_competitor_roles'] += len(loc)
            counts['localization_competitor_BCE_positive_roles'] += sum(int(labels[j]) for j in loc)
            counts['exact_anchors'] += int(anchor['exact'])
        multiplicities = Counter(anchor['candidate_index'] for anchor in local)
        reuse.extend(multiplicities.values())
        counts['pairs_with_reused_anchor'] += int(any(v > 1 for v in multiplicities.values()))
        counts['anchors'] += len(local)
        counts['unique_anchor_candidates'] += len(multiplicities)
        counts['gold_spans'] += gold
        # Private comparison only. Neither these digests nor identities are public.
        signatures[pid] = (b - a, gold, len(local), sum(v['exact'] for v in local),
                           reader.sha(coords.tobytes() + matrix['qualities'][a:b].tobytes() + canonical(local)))
    counts['pairs'] = n
    counts['positive_pairs'] = int(matrix['answer_labels'].sum())
    counts['clean_pairs'] = n - counts['positive_pairs']
    counts['candidates'] = len(x)
    counts['BCE_positive_candidates'] = int(matrix['labels'].sum())
    counts['BCE_negative_candidates'] = len(x) - counts['BCE_positive_candidates']
    counts['unrepresentable_gold'] = counts['gold_spans'] - counts['anchors']
    counts['localization_competitor_BCE_negative_roles'] = (counts['localization_competitor_roles'] -
                                                          counts['localization_competitor_BCE_positive_roles'])
    keys = ('pairs', 'positive_pairs', 'clean_pairs', 'candidates', 'gold_spans', 'anchors',
            'exact_anchors', 'unrepresentable_gold', 'unique_anchor_candidates', 'pairs_with_reused_anchor',
            'BCE_positive_candidates', 'BCE_negative_candidates', 'pairwise_negative_roles',
            'localization_competitor_roles', 'localization_competitor_BCE_positive_roles',
            'localization_competitor_BCE_negative_roles')
    public = {key: counts[key] for key in keys}
    public['anchor_reuse_histogram'] = histogram(reuse)
    profiles = {}
    for label, indices in (('exact_anchor_occurrences', exact_indices),
                           ('all_nonmatching_candidates_positive_answers', negative_indices)):
        values = x[np.asarray(indices, dtype=int)]
        profiles[label] = {'n': len(indices), 'features': {
            feature: [round(float(values[:, j].mean()), 6), round(float(values[:, j].std()), 6),
                      round(float(np.median(values[:, j])), 6)] if len(values) else [None, None, None]
            for j, feature in enumerate(FEATURES)}}
    return public, profiles, signatures


def sensitivity(C, source, policy):
    import numpy as np
    grid, counts = C['grids'][source], C['counts'][source]
    base = {k: policy[k] for k in ('threshold', 'decoder')}
    index = grid.index(base)
    threshold = base['threshold']
    neighbors = []
    for offset in (-1, 1):
        target = None if threshold is None else round(threshold + offset / 100, 2)
        wanted = {'threshold': target, 'decoder': base['decoder']}
        if threshold is None or target < 0 or target > 1:
            neighbors.append({'offset': offset, 'threshold': None, 'delta': None})
        else:
            other = grid.index(wanted)
            neighbors.append({'offset': offset, 'threshold': target,
                              'delta': delta(counts[other].sum(axis=0), counts[index].sum(axis=0))})
    indices = [i for i, p in enumerate(grid) if p['threshold'] == threshold]
    rates = [prior.rates(counts[i].sum(axis=0)) for i in indices]
    return {'scorer': source, 'base_index': index, 'threshold_neighbors': neighbors,
            'decoder_count': len(indices), 'decoder_SpanF1_min': min(p[0] for p in rates),
            'decoder_SpanF1_median': float(np.median([p[0] for p in rates])),
            'decoder_SpanF1_max': max(p[0] for p in rates),
            'decoder_tokenFPR_min': min(p[1] for p in rates),
            'decoder_tokenFPR_max': max(p[1] for p in rates), 'new_policy_selected': False}


def selector_table(audit, grid, totals, fold):
    result = []
    for row, candidate, total in zip(audit['choices'], grid, totals):
        i = row['grid_index']
        result.append({'fold': fold, 'index': i, 'gate_threshold': candidate['gate_threshold'],
            **point(total), 'eligible_0_40': row['eligible'], 'tie_preference_0_38': row['preference_0_38'],
            'equal_F1_eligible_competitors': row['equal_F1_eligible_competitors'],
            'selector_tuple': [row['SpanF1'], row['preference_0_38'], -row['tokenFPR'],
                               candidate['threshold'] is None, -i]})
    return result


def analyze_campaign(w7_members, w8_members):
    """Pure, actual-member analyzer; no network/model/decoder/selection calls."""
    import numpy as np
    require(set(w7_members) == set(range(5)), 'all_five_W7_required')
    Cs = {fold: load_C(w7_members[fold]) for fold in range(5)}
    gold_by_id = {}
    for C in Cs.values():
        for pid, gold in zip(C['order'], C['empty'][:, 2]):
            require(pid not in gold_by_id, 'C_folds_not_disjoint')
            gold_by_id[pid] = int(gold)
    A_rows, features, C_rows, gate_rows, policy_rows = [], [], [], [], []
    contrasts, sensitivities, parity, choices, W8_effects = [], [], [], [], []
    signatures, occurrences = {}, Counter()
    fold4 = None
    for fold in range(5):
        C = Cs[fold]
        require(set(row_order(w7_members[fold]['A-pair-order.json'])).isdisjoint(C['order']), 'A_C_overlap')
        a, profile, private = A_facts(w7_members[fold], gold_by_id)
        A_rows.append({'fold': fold, **a})
        features.append({'fold': fold, 'groups': profile})
        for pid, value in private.items():
            require(pid not in signatures or signatures[pid] == value, 'A_geometry_or_design_drift')
            signatures[pid] = value
            occurrences[pid] += 1
        prefix = 'folds/' + str(fold) + '/'
        w8_order = row_order(w8_members[prefix + 'C-order.json'])
        original = reader.strict_json(w8_members[prefix + 'original-frozen-policy.json'])
        w8_grid = reader.strict_json(w8_members[prefix + 'C-gate-grid.json'])
        w8_policy = reader.strict_json(w8_members[prefix + 'C-policy.json'])
        w8_counts = npz_arrays(w8_members[prefix + 'C-all-gate-seven-counts.npz'], ('counts',))['counts']
        audit = prior.cross_bound_C(w7_order=C['order'], w8_order=w8_order,
            base_orders=[C['order'], C['order']], frozen_grid=C['grids']['frozen'],
            frozen_counts=C['counts']['frozen'], empty=C['empty'], gate=C['gate'],
            original=original, w8_grid=w8_grid, w8_counts=w8_counts, saved_policy=w8_policy)
        frozen_policy = {**original, 'gate_threshold': None}
        base_counts, frozen_index = policy_counts(C, 'frozen', frozen_policy)
        rank_policy = C['policies'][('ranker', .40)]
        rank_counts, rank_index = policy_counts(C, 'ranker', rank_policy)
        arms = [arm_metrics('frozen', frozen_policy, base_counts, C['empty'])]
        for short in ('ranker', 'joint_gate', 'ranker_gate'):
            policy = C['policies'][(short, .40)]
            counts, _ = policy_counts(C, short, policy)
            arms.append(arm_metrics(short, policy, counts, C['empty']))
        arms.append(arm_metrics('W8', w8_policy, w8_counts[w8_policy['grid_index']], C['empty']))
        C_rows.append({'fold': fold, 'pairs': len(C['order']), 'clean_pairs': int((C['empty'][:, 2] == 0).sum()),
            'positive_pairs': int((C['empty'][:, 2] > 0).sum()), 'gold_spans': int(C['empty'][:, 2].sum()),
            'gold_span_histogram': histogram(C['empty'][:, 2]), 'arms': arms})
        gate_rows.append({'fold': fold, **gate_statistics(C['gate'], C['empty'])})
        policy_rows.append({'fold': fold, 'policies': C['policy_audits']})
        fixed = []
        for source, baseline, saved in (('frozen', base_counts, C['policies'][('joint_gate', .40)]),
                                        ('ranker', rank_counts, C['policies'][('ranker_gate', .40)])):
            t = saved['gate_threshold']
            mask = np.ones(len(C['empty']), dtype=bool) if t is None else C['gate'] >= t
            gated = np.where(mask[:, None], baseline, C['empty'])
            fixed.append({'scorer': source, 'gate_threshold': t,
                          'delta': delta(gated.sum(axis=0), baseline.sum(axis=0)),
                          'abstentions': abstentions(C['gate'], t, baseline, C['empty'])})
        same_index = []
        for at, index in (('frozen_policy', frozen_index), ('ranker_policy', rank_index)):
            rc, fc = C['counts']['ranker'][index].sum(axis=0), C['counts']['frozen'][index].sum(axis=0)
            same_index.append({'at': at, 'index': index, 'ranker_minus_frozen': delta(rc, fc)})
        contrasts.append({'fold': fold, 'policy_fixed_gate': fixed, 'same_policy_index': same_index,
            'each_arm_own_policy_ranker_minus_frozen': delta(rank_counts.sum(axis=0), base_counts.sum(axis=0)),
            'each_arm_own_policy_joint_gate_minus_frozen': delta(
                policy_counts(C, 'joint_gate', C['policies'][('joint_gate', .40)])[0].sum(axis=0), base_counts.sum(axis=0))})
        sensitivities.append({'fold': fold, 'scorers': [sensitivity(C, 'frozen', original),
                                                       sensitivity(C, 'ranker', rank_policy)]})
        parity.append({'fold': fold, 'C_order_equal': True, 'base_grid_index': frozen_index,
                       'original_policy_sha256': prior.digest(original), 'count_mask_equal': True,
                       'saved_selector_equal': True, 'decisive_component': audit['decisive_component'],
                       'tie_chain': dict(zip(('eligible', 'after_SpanF1', 'after_0_38', 'after_FPR',
                                             'after_candidate_empty', 'after_index'), audit['survivors_after_each_component']))})
        choices.extend(selector_table(audit, w8_grid, w8_counts.sum(axis=1), fold))
        selected = w8_counts[w8_policy['grid_index']]
        W8_effects.append({'fold': fold, 'gate_threshold': w8_policy['gate_threshold'],
                          'delta': delta(selected.sum(axis=0), base_counts.sum(axis=0)),
                          'abstentions': abstentions(C['gate'], w8_policy['gate_threshold'], base_counts, C['empty'])})
        if fold == 4:
            fold4 = {'gate_disabled': w8_policy['gate_threshold'] is None,
                     'winner_index': audit['winner_index'], 'decisive_component': audit['decisive_component'],
                     'tie_chain': parity[-1]['tie_chain']}
    require(set(signatures) == set(gold_by_id) and set(occurrences.values()) == {3}, 'A_occurrence_closure')
    unique = list(signatures.values())
    summary = {'A_pair_occurrences': sum(a['pairs'] for a in A_rows), 'unique_pairs': len(unique),
               'each_pair_occurrences': 3, 'unique_candidates': sum(v[0] for v in unique),
               'unique_gold_spans': sum(v[1] for v in unique), 'unique_representable_gold': sum(v[2] for v in unique),
               'unique_exact_gold': sum(v[3] for v in unique),
               'unique_unrepresentable_gold': sum(v[1] - v[2] for v in unique),
               'C_gold_cardinalities_joined_to_A_only_in_private_memory': True}
    stability = []
    for arm in ARMS:
        policies = [next(a['policy'] for a in fold['arms'] if a['arm'] == arm) for fold in C_rows]
        stability.append({'arm': arm, 'folds': 5,
                          'distinct_thresholds': len({p['t'] for p in policies}),
                          'distinct_decoders': len({p['d'] for p in policies}),
                          'distinct_gate_thresholds': len({p['g'] for p in policies})})
    return {'A_fold_aggregates': A_rows, 'A_fold_occurrence_summary': summary, 'A_feature_profiles': features,
            'C_fold_arm_aggregates': C_rows, 'C_saved_policy_audits': policy_rows,
            'C_gate_statistics': gate_rows, 'C_policy_fixed_contrasts': contrasts,
            'C_threshold_decoder_sensitivity': sensitivities, 'five_fold_policy_stability': stability,
            'W7_W8_parity': parity, 'W8_fifty_choice_table': choices,
            'W8_fold4_null_reason': fold4, 'W8_ungated_vs_gated': W8_effects}


# Closed recursive aggregate schema. Strings are ONLY fixed enums or hashes;
# numeric vectors cannot masquerade as scalars, histograms, feature profiles or
# per-fold records. All list lengths and identifier sets are checked as well.
def enum(*values):
    return ('enum', values)


def integer(lo=0, hi=10**9):
    return ('int', lo, hi)


def number(lo=-10**9, hi=10**9):
    return ('number', lo, hi)


def array(schema, lo, hi=None):
    return ('array', schema, lo, lo if hi is None else hi)


def nullable(schema):
    return ('nullable', schema)


HASH = ('hex', 64)
GIT = ('hex', 40)
S_CONTEXT = {'run_id': integer(1, 10**15), 'head_sha': GIT, 'plan_sha256': HASH,
             'branch': enum(BRANCH), 'workflow': enum(WORKFLOW), 'attempt': enum(1)}
S_COUNTS = {k: integer() for k in COUNT_KEYS}
S_DELTA = {'counts': {k: integer(-10**9, 10**9) for k in COUNT_KEYS},
           'SpanF1': number(-1, 1), 'tokenFPR': number(-1, 1)}
S_POINT = {'counts': S_COUNTS, 'SpanF1': number(0, 1), 'tokenFPR': number(0, 1)}
S_HIST = {k: integer() for k in HIST_KEYS}
S_DECODER = {'max_spans': enum(1, 3, None), 'nms_iou': enum(.1, .5), 'min_span_tokens': enum(1, 2)}
S_POLICY = {'t': enum(None, *(i / 100 for i in range(101))), 'd': enum(*range(12)),
            'g': enum(*GATES), 'i': integer(0, 12129)}
S_ABSTAIN = {k: integer() for k in ('clean_rejected', 'positive_rejected',
                                  'clean_emitting_abstained', 'positive_emitting_abstained')}
S_TIE = {k: integer(1, 12130) for k in ('eligible', 'after_SpanF1', 'after_0_38', 'after_FPR',
                                      'after_candidate_empty', 'after_index')}
S_A_FIELDS = {k: integer() for k in ('pairs', 'positive_pairs', 'clean_pairs', 'candidates', 'gold_spans',
    'anchors', 'exact_anchors', 'unrepresentable_gold', 'unique_anchor_candidates', 'pairs_with_reused_anchor',
    'BCE_positive_candidates', 'BCE_negative_candidates', 'pairwise_negative_roles',
    'localization_competitor_roles', 'localization_competitor_BCE_positive_roles',
    'localization_competitor_BCE_negative_roles')}
S_ARM = {'arm': enum(*ARMS), 'policy': S_POLICY, **S_POINT,
         'pair_existence': {k: integer() for k in ('TP', 'FP', 'FN', 'TN')},
         'clean_emitting_pairs': integer(), 'clean_FP_spans': integer(),
         'predicted_span_histogram': S_HIST, 'clean_FP_multiplicity': S_HIST}
S_GROUP = {'n': integer(), 'features': {f: ('tuple', (nullable(number()), nullable(number()),
                                                   nullable(number()))) for f in FEATURES}}
S_MEASUREMENTS = {
    'A_fold_aggregates': array({'fold': enum(*range(5)), **S_A_FIELDS, 'anchor_reuse_histogram': S_HIST}, 5),
    'A_fold_occurrence_summary': {**{k: integer() for k in ('A_pair_occurrences', 'unique_pairs',
        'unique_candidates', 'unique_gold_spans', 'unique_representable_gold', 'unique_exact_gold',
        'unique_unrepresentable_gold')}, 'each_pair_occurrences': enum(3),
        'C_gold_cardinalities_joined_to_A_only_in_private_memory': enum(True)},
    'A_feature_profiles': array({'fold': enum(*range(5)), 'groups': {k: S_GROUP for k in (
        'exact_anchor_occurrences', 'all_nonmatching_candidates_positive_answers')}}, 5),
    'C_fold_arm_aggregates': array({'fold': enum(*range(5)), 'pairs': integer(), 'clean_pairs': integer(),
        'positive_pairs': integer(), 'gold_spans': integer(), 'gold_span_histogram': S_HIST,
        'arms': array(S_ARM, 5)}, 5),
    'C_saved_policy_audits': array({'fold': enum(*range(5)), 'policies': array({'s': enum(*SOURCES),
        'b': enum(.35, .38, .40, None), 'p': S_POLICY, 'c': S_COUNTS, 'f': number(0, 1),
        'r': number(0, 1)}, 12)}, 5),
    'C_gate_statistics': array({'fold': enum(*range(5)), 'clean_pairs': integer(1), 'positive_pairs': integer(1),
        'quantiles': {k: {q: number(0, 1) for q in ('q0', 'q05', 'q25', 'q50', 'q75', 'q95', 'q100')}
                      for k in ('clean', 'positive')}, 'AUROC': number(0, 1),
        'AUPRC_average_precision_tie_grouped': number(0, 1),
        'confusion': array({'gate_threshold': enum(*GATES), **{k: integer() for k in ('TP', 'FP', 'FN', 'TN')},
                            'positive_pass_rate': number(0, 1), 'clean_pass_rate': number(0, 1)}, 10)}, 5),
    'C_policy_fixed_contrasts': array({'fold': enum(*range(5)),
        'policy_fixed_gate': array({'scorer': enum('frozen', 'ranker'), 'gate_threshold': enum(*GATES),
                                   'delta': S_DELTA, 'abstentions': S_ABSTAIN}, 2),
        'same_policy_index': array({'at': enum('frozen_policy', 'ranker_policy'), 'index': integer(0, 1212),
                                   'ranker_minus_frozen': S_DELTA}, 2),
        'each_arm_own_policy_ranker_minus_frozen': S_DELTA,
        'each_arm_own_policy_joint_gate_minus_frozen': S_DELTA}, 5),
    'C_threshold_decoder_sensitivity': array({'fold': enum(*range(5)), 'scorers': array({
        'scorer': enum('frozen', 'ranker'), 'base_index': integer(0, 1212),
        'threshold_neighbors': array({'offset': enum(-1, 1),
            'threshold': nullable(number(0, 1)), 'delta': nullable(S_DELTA)}, 2),
        'decoder_count': enum(1, 12), 'decoder_SpanF1_min': number(0, 1),
        'decoder_SpanF1_median': number(0, 1), 'decoder_SpanF1_max': number(0, 1),
        'decoder_tokenFPR_min': number(0, 1), 'decoder_tokenFPR_max': number(0, 1),
        'new_policy_selected': enum(False)}, 2)}, 5),
    'five_fold_policy_stability': array({'arm': enum(*ARMS), 'folds': enum(5),
        **{k: integer(1, 5) for k in ('distinct_thresholds', 'distinct_decoders', 'distinct_gate_thresholds')}}, 5),
    'W7_W8_parity': array({'fold': enum(*range(5)), 'C_order_equal': enum(True), 'base_grid_index': integer(0, 1211),
        'original_policy_sha256': HASH, 'count_mask_equal': enum(True), 'saved_selector_equal': enum(True),
        'decisive_component': enum(*COMPONENTS), 'tie_chain': S_TIE}, 5),
    'W8_fifty_choice_table': array({'fold': enum(*range(5)), 'index': integer(0, 9), 'gate_threshold': enum(*GATES),
        **S_POINT, 'eligible_0_40': enum(True, False), 'tie_preference_0_38': enum(True, False),
        'equal_F1_eligible_competitors': integer(0, 9), 'selector_tuple': ('tuple', (
            number(0, 1), enum(True, False), number(-1, 0), enum(False), integer(-9, 0)))}, 50),
    'W8_fold4_null_reason': {'gate_disabled': enum(True, False), 'winner_index': integer(0, 9),
                            'decisive_component': enum(*COMPONENTS), 'tie_chain': S_TIE},
    'W8_ungated_vs_gated': array({'fold': enum(*range(5)), 'gate_threshold': enum(*GATES),
                                 'delta': S_DELTA, 'abstentions': S_ABSTAIN}, 5),
}
SAFETY_KEYS = ('fits', 'optimizer_updates', 'encoder_inference_calls', 'head_inference_calls',
               'scorer_inference_calls', 'fitted_A_scores_reconstructed', 'reselection', 'policy_replacements',
               'T_VAL_held_payloads_opened', 'forbidden_members_opened', 'mixed_archives_persisted',
               'raw_files_remaining', 'signed_storage_downloads_on_return_path', 'reruns', 'FULL5_experiments')
PUBLIC_SCHEMA = {
    'schema': enum(SCHEMA), 'status': enum(STATUS), 'base_commit': enum(BASE), 'runner': S_CONTEXT,
    'sources': array({'recovery_kind': enum('outer_zip_sha256'),
        'binding': {'run_id': enum(reader.W7_RUN, reader.W8_RUN), 'head_sha': enum(reader.W7_SHA, reader.W8_SHA),
                    'artifact_id': enum(16738244324, 16738792885, 16738826149, 16739700438, 16738353893, 16739813923),
                    'name': enum(*('v7-wave7-selection-fold-' + str(i) for i in range(5)),
                                 'v7-wave8-fixed-policy-gate-FULL5'),
                    'zip_bytes': integer(1, reader.MAX_ZIP), 'zip_sha256': HASH},
        'authenticated_metadata_matched': enum(True), 'outer_size_sha256_verified': enum(True),
        'measured_zip_sha256': HASH, 'measured_folds': array(enum(*range(5)), 1, 5),
        'selected_opens': enum(18, 25), 'forbidden_opens': enum(0),
        'members': array(('tuple', (enum(*sorted(reader.ALLOWED)), integer(1, reader.MAX_MEMBER), HASH)), 18, 25)}, 6),
    'tests': {'collected': integer(100, 10000), 'passed': integer(100, 10000),
              'groups': {'P1A': integer(74, 1000), 'P1': enum(14), 'W7': enum(1),
                         'W8': enum(10), 'CI_evidence': integer(1, 1000)},
              'skips': enum(0), 'xfails': enum(0), 'deselected': enum(0)},
    'measurements': S_MEASUREMENTS,
    'residual_nulls': array({'request': enum(*(r[0] for r in NULLS)), 'status': enum(*(r[1] for r in NULLS)),
                             'reason': enum(*(r[2] for r in NULLS)), 'value': enum(None)}, len(NULLS)),
    'safety': {**{k: enum(0) for k in SAFETY_KEYS}, 'artifact_payload_requests': enum(6),
               'allowlisted_outer_members_opened': enum(115), 'private_cleanup_completed': enum(True)},
    'reproducibility': {'verified_input_builds': enum(2), 'byte_identical': enum(True),
        'JSON_limit_bytes': enum(MAX_RAW), 'MD_limit_lines': enum(300),
        'feature_profile_decimal_places': enum(6), 'cross_fold_scores_pooled': enum(False)},
    'semantics': {'feature_statistic_columns': enum(['mean', 'std', 'median']),
        'saved_policy_fields': enum({'s': 'source', 'b': 'original_budget', 'p': 'policy', 'c': 'seven_counts', 'f': 'SpanF1', 'r': 'tokenFPR'}),
        'native_decoders': enum(list(CONFIGS)),
        'policy_fields': enum({'t': 'candidate_threshold', 'd': 'native_decoder_index', 'g': 'gate_threshold', 'i': 'saved_grid_index'}),
        'member_receipt_columns': enum(['member', 'bytes', 'sha256']),
        'selector_tuple_columns': enum(['SpanF1', 'FPR_le_0_38', 'negative_FPR', 'base_candidate_threshold_is_None', 'negative_index']),
        'count_fields': enum({'tTP': 'token_TP', 'tFP': 'token_FP', 'tFN': 'token_FN', 'tTN': 'token_TN'}),
        'gate_null': enum('gate_disabled_original_baseline_not_whole_answer_empty'),
        'selector_component_four': enum('base_candidate_threshold_is_None_not_gate_threshold'),
        'A_features': enum('base_inner_OOF_not_head_OOF'),
        'C_summary': enum('per_fold_C_development_not_T_or_held_quality'),
        'profiles': enum('all_nonmatching_not_strongest_score_negative'),
        'contrasts': enum('same_index_separate_from_each_arm_own_policy_not_causal')},
    'contract': {'diagnostic_only': enum(True), 'product_PASS': enum(False), 'VAL_PASS': enum(False),
                 'held_PASS': enum(False), 'new_fit_authorized': enum(False), 'full_STOP': enum(True)},
}


def check_schema(value, schema):
    if type(schema) is dict:
        require(type(value) is dict and set(value) == set(schema), 'aggregate_schema_keys')
        for k, sub in schema.items():
            check_schema(value[k], sub)
        return
    kind = schema[0]
    if kind == 'nullable':
        if value is not None:
            check_schema(value, schema[1])
    elif kind == 'enum':
        require(any(type(value) is type(v) and value == v for v in schema[1]), 'aggregate_enum')
    elif kind == 'hex':
        require(type(value) is str and len(value) == schema[1] and not set(value) - set('0123456789abcdef'),
                'aggregate_hash')
    elif kind == 'int':
        require(type(value) is int and schema[1] <= value <= schema[2], 'aggregate_integer')
    elif kind == 'number':
        require(type(value) in (int, float) and math.isfinite(value) and schema[1] <= value <= schema[2],
                'aggregate_number')
    elif kind == 'array':
        require(type(value) is list and schema[2] <= len(value) <= schema[3], 'aggregate_table_bound')
        for item in value:
            check_schema(item, schema[1])
    elif kind == 'tuple':
        require(type(value) is list and len(value) == len(schema[1]), 'aggregate_fixed_tuple')
        for item, sub in zip(value, schema[1]):
            check_schema(item, sub)
    else:
        fail('unknown_aggregate_schema')


def guard_public(report, context=None):
    check_schema(report, PUBLIC_SCHEMA)
    if context is not None:
        require(report['runner'] == context, 'aggregate_current_context')
    for actual, b in zip(report['sources'], prior.committed_bindings()):
        required = reader.W8_REQUIRED if b.run == reader.W8_RUN else reader.W7_REQUIRED
        folds = list(range(5)) if b.run == reader.W8_RUN else [int(b.name[-1])]
        require(actual['binding'] == binding_record(b) and actual['measured_zip_sha256'] == b.digest
                and actual['measured_folds'] == folds and actual['selected_opens'] == len(required)
                and {m[0] for m in actual['members']} == set(required)
                and len(actual['members']) == len(required), 'aggregate_source_receipt')
    require(report['tests']['collected'] == report['tests']['passed'] == sum(report['tests']['groups'].values()),
            'aggregate_test_receipt')
    m = report['measurements']
    for key in ('A_fold_aggregates', 'A_feature_profiles', 'C_fold_arm_aggregates', 'C_saved_policy_audits',
                'C_gate_statistics', 'C_policy_fixed_contrasts', 'C_threshold_decoder_sensitivity',
                'W7_W8_parity', 'W8_ungated_vs_gated'):
        require([v['fold'] for v in m[key]] == list(range(5)), 'aggregate_fold_coverage')
    require([(v['fold'], v['index'], v['gate_threshold']) for v in m['W8_fifty_choice_table']] ==
            [(fold, i, t) for fold in range(5) for i, t in enumerate(GATES)], 'aggregate_fifty_coverage')
    require([(r['request'], r['status'], r['reason']) for r in report['residual_nulls']] == list(NULLS),
            'aggregate_null_semantics')
    for fold, policies, gate_stats, profiles, a_row in zip(m['C_fold_arm_aggregates'],
            m['C_saved_policy_audits'], m['C_gate_statistics'], m['A_feature_profiles'], m['A_fold_aggregates']):
        require([a['arm'] for a in fold['arms']] == list(ARMS), 'aggregate_arm_coverage')
        require(sum(fold['gold_span_histogram'].values()) == fold['pairs']
                and fold['clean_pairs'] + fold['positive_pairs'] == fold['pairs'], 'aggregate_pair_units')
        by_arm = {a['arm']: a for a in fold['arms']}
        for arm in fold['arms']:
            row = [arm['counts'][k] for k in COUNT_KEYS]
            existence = arm['pair_existence']
            require((arm['SpanF1'], arm['tokenFPR']) == prior.rates(row), 'aggregate_rates')
            require(row[0] + row[2] == fold['gold_spans']
                    and existence['TP'] + existence['FN'] == fold['positive_pairs']
                    and existence['FP'] + existence['TN'] == fold['clean_pairs']
                    and arm['clean_emitting_pairs'] == existence['FP']
                    and arm['clean_FP_spans'] >= existence['FP'], 'aggregate_span_pair_units')
            require(sum(arm['predicted_span_histogram'].values()) == fold['pairs']
                    and sum(arm['clean_FP_multiplicity'].values()) == fold['clean_pairs'], 'aggregate_histogram_units')
        require([(v['s'], v['b']) for v in policies['policies']] ==
                [(s, b) for s in SOURCES for b in (.35, .38, .40, None)], 'aggregate_policy_coverage')
        for value in policies['policies']:
            require((value['f'], value['r']) == prior.rates([value['c'][k] for k in COUNT_KEYS]),
                    'aggregate_policy_rates')
            if value['b'] == .40:
                arm = by_arm[value['s']]
                require(value['p'] == arm['policy'] and value['c'] == arm['counts'],
                        'aggregate_primary_policy_parity')
        require(gate_stats['clean_pairs'] == fold['clean_pairs']
                and gate_stats['positive_pairs'] == fold['positive_pairs'], 'aggregate_gate_units')
        for quantiles in gate_stats['quantiles'].values():
            values = [quantiles[k] for k in ('q0', 'q05', 'q25', 'q50', 'q75', 'q95', 'q100')]
            require(values == sorted(values), 'aggregate_quantiles')
        require([v['gate_threshold'] for v in gate_stats['confusion']] == list(GATES),
                'aggregate_confusion_grid')
        for v in gate_stats['confusion']:
            require(v['TP'] + v['FN'] == fold['positive_pairs'] and v['FP'] + v['TN'] == fold['clean_pairs']
                    and v['positive_pass_rate'] == v['TP'] / fold['positive_pairs']
                    and v['clean_pass_rate'] == v['FP'] / fold['clean_pairs'], 'aggregate_gate_rates')
        require(profiles['groups']['exact_anchor_occurrences']['n'] == a_row['exact_anchors'],
                'aggregate_feature_role_units')
        for group in profiles['groups'].values():
            for stats in group['features'].values():
                require(all(v is None for v in stats) if group['n'] == 0 else
                        all(v is not None for v in stats) and stats[1] >= 0, 'aggregate_profile_missingness')
    for row in m['W8_fifty_choice_table']:
        counts = [row['counts'][k] for k in COUNT_KEYS]
        require((row['SpanF1'], row['tokenFPR']) == prior.rates(counts)
                and row['eligible_0_40'] == (row['tokenFPR'] <= .40)
                and row['tie_preference_0_38'] == (row['tokenFPR'] <= .38)
                and row['selector_tuple'] == [row['SpanF1'], row['tokenFPR'] <= .38,
                                              -row['tokenFPR'], False, -row['index']], 'aggregate_selector_tuple')
    require([v['arm'] for v in m['five_fold_policy_stability']] == list(ARMS), 'aggregate_stability_coverage')
    return True


def encode(report, context=None):
    guard_public(report, context)
    raw = canonical(report)
    require(len(raw) <= MAX_RAW, 'aggregate_JSON_limit')
    return raw


def make_report(measurements, sources, context, tests):
    report = {'schema': SCHEMA, 'status': STATUS, 'base_commit': BASE, 'runner': context,
        'sources': sources, 'measurements': measurements, 'tests': tests,
        'residual_nulls': [{'request': q, 'status': s, 'reason': r, 'value': None} for q, s, r in NULLS],
        'safety': {**dict.fromkeys(SAFETY_KEYS, 0), 'artifact_payload_requests': 6,
                   'allowlisted_outer_members_opened': 115, 'private_cleanup_completed': True},
        'reproducibility': {'verified_input_builds': 2, 'byte_identical': True, 'JSON_limit_bytes': MAX_RAW,
            'MD_limit_lines': 300, 'feature_profile_decimal_places': 6, 'cross_fold_scores_pooled': False},
        'semantics': {'feature_statistic_columns': ['mean', 'std', 'median'],
            'saved_policy_fields': {'s': 'source', 'b': 'original_budget', 'p': 'policy', 'c': 'seven_counts', 'f': 'SpanF1', 'r': 'tokenFPR'},
            'native_decoders': list(CONFIGS),
            'policy_fields': {'t': 'candidate_threshold', 'd': 'native_decoder_index', 'g': 'gate_threshold', 'i': 'saved_grid_index'},
            'member_receipt_columns': ['member', 'bytes', 'sha256'],
            'selector_tuple_columns': ['SpanF1', 'FPR_le_0_38', 'negative_FPR', 'base_candidate_threshold_is_None', 'negative_index'],
            'count_fields': {'tTP': 'token_TP', 'tFP': 'token_FP', 'tFN': 'token_FN', 'tTN': 'token_TN'},
            'gate_null': 'gate_disabled_original_baseline_not_whole_answer_empty',
            'selector_component_four': 'base_candidate_threshold_is_None_not_gate_threshold',
            'A_features': 'base_inner_OOF_not_head_OOF',
            'C_summary': 'per_fold_C_development_not_T_or_held_quality',
            'profiles': 'all_nonmatching_not_strongest_score_negative',
            'contrasts': 'same_index_separate_from_each_arm_own_policy_not_causal'},
        'contract': {'diagnostic_only': True, 'product_PASS': False, 'VAL_PASS': False,
                     'held_PASS': False, 'new_fit_authorized': False, 'full_STOP': True}}
    guard_public(report, context)
    return report


def render_markdown(report):
    guard_public(report)
    m, context = report['measurements'], report['runner']
    lines = ['# P1A3S API-RETURN / ZERO-FIT — genuine saved A/C evidence', '',
        '**COLLECTED / NO NEW FIT AUTHORIZED. Diagnostic only; no product/VAL/held PASS.**', '',
        '## Source and isolation', '',
        f"Base `{BASE}`; executed SHA `{context['head_sha']}`; run **{context['run_id']}**, attempt 1; plan `{context['plan_sha256']}`.",
        'Six authenticated, unexpired bindings; outer size/SHA256 verified before directory/member IO. Only the unchanged 18/fold W7 and 25 W8 A/C allowlisted outer members were opened (115 total).',
        'Private ZIPs were 0600 in 0700 temporary directories; cleanup finished before publication. Selected bytes lived only in private memory. T/mixed/gold/weights/VAL/held opens, fits, updates, scorer calls and reselection: **0**.',
        'Checks REST API is the return channel: neutral diagnostic checks, no annotations, no storage/log download on the return path. Ordinary CI jobs are unchanged and do not execute for the sentinel.', '',
        '| Source | Artifact | Verified ZIP SHA256 | Members |', '|---|---:|---|---:|']
    for source in report['sources']:
        b = source['binding']
        lines.append(f"|{b['name']}|{b['artifact_id']}|`{b['zip_sha256']}`|{source['selected_opens']}|")
    lines += ['', '## A: native universe and objective facts', '',
        '| Fold | Pairs | Candidates | Gold | Representable | Exact | Absent | Reused-anchor pairs | BCE+ | BCE− | Localization BCE+ roles |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for a in m['A_fold_aggregates']:
        lines.append('|' + '|'.join(str(a[k]) for k in ('fold', 'pairs', 'candidates', 'gold_spans', 'anchors',
            'exact_anchors', 'unrepresentable_gold', 'pairs_with_reused_anchor', 'BCE_positive_candidates',
            'BCE_negative_candidates', 'localization_competitor_BCE_positive_roles')) + '|')
    u = m['A_fold_occurrence_summary']
    lines += [f"\nPrivate cross-fold closure: {u['unique_pairs']} distinct pairs, each in A exactly 3 times; {u['unique_representable_gold']}/{u['unique_gold_spans']} representable gold, {u['unique_exact_gold']} exact, {u['unique_unrepresentable_gold']} absent. C-only empty-count cardinalities are joined to A in memory, not inferred from anchor counts.",
        'Individual representability is not simultaneous injective recovery. Anchor reuse and negative/localization-role counts are in JSON. No fitted-A scores or head-OOF quality were reconstructed.',
        'All 16 excluded feature profiles are reported separately per fold: exact-anchor occurrences versus ALL nonmatching candidates on positive answers (not score-selected strongest negatives). Mean/std/median are rounded to six decimals. No cross-fold score calibration or nonlearnability is claimed.', '',
        '## C: saved primary arms', '',
        '| Fold | Arm | TP | FP | FN | SpanF1 | tokenFPR | Candidate threshold | Gate | Clean emitting pairs / FP spans |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for fold in m['C_fold_arm_aggregates']:
        for a in fold['arms']:
            c, p = a['counts'], a['policy']
            lines.append(f"|{fold['fold']}|{a['arm']}|{c['TP']}|{c['FP']}|{c['FN']}|{a['SpanF1']:.9f}|{a['tokenFPR']:.9f}|{p['t']}|{p['g']}|{a['clean_emitting_pairs']} / {a['clean_FP_spans']}|")
    lines += ['', 'These are own-C development counts, not T, held or unbiased policy-selection-corrected quality. Corpus SpanF1 is 2TP/(2TP+FP+FN), never a mean of pair F1. JSON retains all seven counts, pair existence and predicted/gold/clean-FP histograms.',
        'All 12 saved W7 policies/fold are equality-audited under their ORIGINAL budgets (.35/.38 are historical sensitivity only). Five-fold threshold/decoder/gate stability and fixed-grid ±.01 threshold / all-12-decoder sensitivity summaries do not select or use replacement policies.',
        'Same-policy-index ranker−frozen contrasts are separate from each-arm-own-policy contrasts. The latter mix score and C policy changes and are not causal scorer effects.', '',
        '## C gate and policy-fixed effects', '',
        '| Fold | Clean / positive | AUROC | AUPRC (tie-grouped AP) | W8 ΔTP | ΔFP | ΔFN | Clean / positive emitting abstentions |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g, e in zip(m['C_gate_statistics'], m['W8_ungated_vs_gated']):
        d, a = e['delta']['counts'], e['abstentions']
        lines.append(f"|{g['fold']}|{g['clean_pairs']} / {g['positive_pairs']}|{g['AUROC']:.9f}|{g['AUPRC_average_precision_tie_grouped']:.9f}|{d['TP']}|{d['FP']}|{d['FN']}|{a['clean_emitting_abstained']} / {a['positive_emitting_abstained']}|")
    lines += ['', 'JSON includes within-fold clean/positive quantiles {0,.05,.25,.5,.75,.95,1}, all ten fixed-threshold confusion/pass-rate tables, W7 policy-fixed frozen/ranker gate contrasts, W8 seven-count deltas, and rejected-answer versus changed-emitting-answer counts. Scores from different folds are never pooled.', '',
        '## W7 ↔ W8 parity and original selector', '',
        'All five genuine C orders, frozen base policy indices, all ten whole-answer masks and seven-count matrices agree exactly. Saved policy equality uses (SpanF1, FPR≤.38, −FPR, base candidate threshold is None, −index), restricted to FPR≤.40. Component four is constant for W8’s nonempty fixed base.', '',
        '| Fold | Choice | Gate | TP | FP | FN | SpanF1 | tokenFPR | ≤.40 | ≤.38 | F1-tied eligible competitors |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|']
    for r in m['W8_fifty_choice_table']:
        c = r['counts']
        lines.append(f"|{r['fold']}|{r['index']}|{r['gate_threshold']}|{c['TP']}|{c['FP']}|{c['FN']}|{r['SpanF1']:.9f}|{r['tokenFPR']:.9f}|{r['eligible_0_40']}|{r['tie_preference_0_38']}|{r['equal_F1_eligible_competitors']}|")
    f = m['W8_fold4_null_reason']
    lines += [f"\n**Fold 4:** gate disabled = {f['gate_disabled']}; saved winner index {f['winner_index']}; decisive original selector component **{f['decisive_component']}**. Exact eligible/tie chain: `{canonical(f['tie_chain']).decode('ascii')}`.",
        '`gate_threshold=null` means gate disabled / unchanged original baseline, NOT empty output. Exact selector tuples and all five decisive/tie chains are in JSON.', '',
        '## Residual nulls and scientific limits', '', '| Request | Status | Fixed reason |', '|---|---|---|']
    for r in report['residual_nulls']:
        lines.append(f"|{r['request']}|{r['status']}|{r['reason']}|")
    lines += ['', 'Seven counts cannot identify candidate ranks/margins/probability quantiles, full per-gold first-loss stages or paired span-identity transitions. Zero emission does not mean all candidates score low. Base-inner-OOF features are not genuine head-OOF; proper nested OOF must exclude held head partitions from upstream fits as well.',
        'No objective is declared causally responsible, no fitted-A quality is used as OOF, no automatic scientific successor is authorized. A future structured/set objective must explicitly align with corpus micro SpanF1, define score(∅) and clean loss; per-pair F1 is not equivalent.', '',
        '## Reproducibility and STOP', '',
        f"Authored regression: {report['tests']['passed']}/{report['tests']['collected']} passed; groups `{canonical(report['tests']['groups']).decode('ascii')}`; skips/xfails/deselection 0.",
        'Two independent aggregate builds use identical verified selected bytes and are byte-identical. The recursive public schema permits only fixed keys/enums/hashes/scalars and bounded aggregate distributions. JSON ≤96 KiB; MD ≤300 lines. All old P1/P1A reports/exporter remain byte-identical.',
        '**NO NEW FIT AUTHORIZED. No FULL5 execution, VAL/held, inference, reselection, rerun or successor. Full STOP.**', '']
    require(len(lines) <= 300, 'aggregate_MD_limit')
    return '\n'.join(lines).encode('utf-8')


def collect(api, plan, context, check_id):
    from importlib.metadata import version
    require(all(version(k) == v for k, v in PROTOCOL['numerical_pins'].items()), 'numerical_dependency_pin')
    require(read_control(context)['phase'] == 'guarded', 'single_payload_attempt')
    tests = reader.strict_json(regular_bytes(TEST_RECEIPT, 4096))
    check_schema(tests, PUBLIC_SCHEMA['tests'])
    require(tests['collected'] == tests['passed'] == sum(tests['groups'].values()), 'test_receipt_required')
    check_run_context(api, context)
    probe = api.request('GET', 'check-runs/' + str(check_id))
    verify_probe(probe, context, check_id)
    metadata = authenticate_sources(api, plan)
    packets, sources = {}, []
    verified = 0
    write_control(context, 'collecting', 0)
    try:
        for b in prior.committed_bindings():
            required = reader.W8_REQUIRED if b.run == reader.W8_RUN else reader.W7_REQUIRED
            selected, records = reader.read_bound(b, required, metadata=metadata[b.artifact_id])
            verified += 1
            write_control(context, 'collecting', verified)
            packets[b.artifact_id] = selected
            sources.append({'recovery_kind': 'outer_zip_sha256', 'binding': binding_record(b),
                'authenticated_metadata_matched': True, 'outer_size_sha256_verified': True,
                'measured_zip_sha256': b.digest,
                'measured_folds': list(range(5)) if b.run == reader.W8_RUN else [int(b.name[-1])],
                'selected_opens': len(records), 'forbidden_opens': 0,
                'members': [[r['member'], r['bytes'], r['sha256']] for r in records]})
        bindings = prior.committed_bindings()
        w7 = {fold: packets[bindings[fold].artifact_id] for fold in range(5)}
        w8 = packets[bindings[5].artifact_id]
        one = make_report(analyze_campaign(w7, w8), sources, context, tests)
        two = make_report(analyze_campaign(w7, w8), sources, context, tests)
        raw = encode(one, context)
        require(raw == encode(two, context), 'nondeterministic_genuine_output')
        markdown = render_markdown(one)
    except BaseException:
        write_control(context, 'SOURCE_READ_FAILED' if verified < 6 else 'ANALYSIS_FAILED', verified)
        raise
    finally:
        # No cache/extraction. Reader has already removed each private archive;
        # selected byte dictionaries are dropped before any public file is made.
        packets.clear()
        if 'w7' in locals():
            w7.clear()
        if 'w8' in locals():
            w8.clear()
        if 'selected' in locals():
            selected.clear()
    PUBLIC.mkdir(parents=True, exist_ok=False)
    (PUBLIC / JSON_NAME).write_bytes(raw)
    (PUBLIC / MD_NAME).write_bytes(markdown)
    write_control(context, 'complete', 6)


def compact_metadata(context):
    check_schema(context, S_CONTEXT)
    return {k: context[k] for k in ('run_id', 'head_sha', 'plan_sha256')}


def probe_request(context):
    meta = {'phase': 'probe', **compact_metadata(context)}
    return {'head_sha': context['head_sha'], 'name': PROBE_NAME,
            'external_id': f"p1a3-ac-{context['run_id']}-1", 'status': 'in_progress',
            'output': {'title': 'P1A3 zero-fit collector running',
                       'summary': str(canonical(meta), 'ascii'), 'text': PROBE_MARKER}}


def verify_probe(actual, context, check_id):
    require(actual.get('id') == check_id and actual.get('head_sha') == context['head_sha']
            and actual.get('external_id') == f"p1a3-ac-{context['run_id']}-1"
            and actual.get('name') == PROBE_NAME and actual.get('status') == 'in_progress'
            and actual.get('app', {}).get('slug') == 'github-actions'
            and actual.get('output', {}).get('text') == PROBE_MARKER
            and actual['output']['summary'] == probe_request(context)['output']['summary'], 'probe_roundtrip_binding')


def api_probe(api, context):
    require(read_control(context)['phase'] == 'guarded', 'probe_before_payload')
    check_run_context(api, context)
    created = api.request('POST', 'check-runs', probe_request(context))
    check_id = created.get('id')
    require(type(check_id) is int and 0 < check_id <= 10**15, 'probe_numeric_id')
    # The returned ID is persisted ONLY as this Actions step output.
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='ascii') as output:
        output.write('check_run_id=' + str(check_id) + '\n')
    actual = api.request('GET', 'check-runs/' + str(check_id))
    verify_probe(actual, context, check_id)


def split_base64(encoded):
    require(type(encoded) is str and 0 < len(encoded) <= MAX_B64
            and len(encoded) % 4 == 0 and re.fullmatch(r'[A-Za-z0-9+/]*={0,2}', encoded) is not None,
            'checks_base64_bound')
    chunks = [encoded[i:i + PART_CHARS] for i in range(0, len(encoded), PART_CHARS)]
    require(1 <= len(chunks) <= 3, 'checks_part_bound')
    return chunks


def deterministic_gzip(raw):
    output = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=9, mtime=0) as handle:
        handle.write(raw)
    return output.getvalue()


def transport_requests(report):
    """Only a recursively guarded aggregate can reach a Checks output body."""
    raw = encode(report)
    gz = deterministic_gzip(raw)
    b64 = str(base64.b64encode(gz), 'ascii')
    chunks = split_base64(b64)
    context = report['runner']
    common = {'phase': 'complete', **compact_metadata(context), 'part_count': len(chunks),
        'raw_json_bytes': len(raw), 'raw_json_sha256': reader.sha(raw),
        'gzip_sha256': reader.sha(gz), 'base64_chars': len(b64),
        'base64_sha256': reader.sha(b64.encode('ascii')), 'md_sha256': reader.sha(render_markdown(report))}
    bodies = []
    for i, chunk in enumerate(chunks, 1):
        receipt = {**common, 'part_index': i}
        output = {'title': 'P1A3 genuine A/C evidence ready (diagnostic only)',
                  'summary': str(canonical(receipt), 'ascii'), 'text': chunk}
        body = {'status': 'completed', 'conclusion': 'neutral', 'output': output}
        if i > 1:
            body.update({'head_sha': context['head_sha'], 'name': f'{PROBE_NAME} part {i}/{len(chunks)}',
                         'external_id': f"p1a3-ac-{context['run_id']}-{i}"})
        bodies.append(body)
    return bodies


def failure_request(context, status, verified, api_status=None):
    require(status in STOP_STATES and type(verified) is int and 0 <= verified <= 6,
            'failure_fixed_enum')
    require(api_status is None or type(api_status) is int and 100 <= api_status <= 599,
            'failure_api_status')
    summary = {'phase': 'stopped', 'status': status, **compact_metadata(context),
               'verified_artifacts': verified, 'api_status': api_status}
    return {'status': 'completed', 'conclusion': 'neutral',
            'output': {'title': 'P1A3 diagnostic stopped / no product PASS',
                       'summary': str(canonical(summary), 'ascii'), 'text': STOP_MARKER}}


S_RECEIPT = {'phase': enum('complete'), 'run_id': integer(1, 10**15), 'head_sha': GIT,
    'plan_sha256': HASH, 'part_count': integer(1, 3), 'part_index': integer(1, 3),
    'raw_json_bytes': integer(1, MAX_RAW), 'raw_json_sha256': HASH, 'gzip_sha256': HASH,
    'base64_chars': integer(1, MAX_B64), 'base64_sha256': HASH, 'md_sha256': HASH}


def decode_gzip_bounded(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_B64 * 3 // 4, 'checks_gzip_bound')
    try:
        decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
        decoded = decompressor.decompress(raw, MAX_RAW + 1)
        require(len(decoded) <= MAX_RAW and decompressor.eof and not decompressor.unused_data
                and not decompressor.unconsumed_tail, 'checks_gzip_EOF_or_limit')
    except zlib.error:
        fail('checks_gzip_invalid')
    return decoded


def reconstruct_checks(checks, context):
    check_schema(context, S_CONTEXT)
    prefix = f"p1a3-ac-{context['run_id']}-"
    selected = [c for c in checks if type(c.get('external_id')) is str and c['external_id'].startswith(prefix)]
    require(1 <= len(selected) <= 3, 'checks_exact_part_count')
    require(all(type(c.get('id')) is int and c['id'] > 0 for c in selected)
            and len({c['id'] for c in selected}) == len(selected), 'checks_unique_numeric_ids')
    receipt0, chunks = None, {}
    for c in selected:
        require(re.fullmatch(re.escape(prefix) + r'[1-3]', c['external_id']) is not None
                and c.get('head_sha') == context['head_sha'] and c.get('status') == 'completed'
                and c.get('conclusion') == 'neutral' and c.get('app', {}).get('slug') == 'github-actions'
                and c.get('output', {}).get('title') == 'P1A3 genuine A/C evidence ready (diagnostic only)'
                and c['output'].get('annotations_count', 0) == 0,
                'checks_part_binding')
        r = reader.strict_json(c['output']['summary'])
        check_schema(r, S_RECEIPT)
        require(all(r[k] == v for k, v in compact_metadata(context).items()), 'checks_current_binding')
        i, n = r['part_index'], r['part_count']
        require(c['external_id'] == prefix + str(i) and i <= n and i not in chunks,
                'checks_duplicate_or_extra_part')
        expected_name = PROBE_NAME if i == 1 else f'{PROBE_NAME} part {i}/{n}'
        require(c.get('name') == expected_name, 'checks_part_name')
        common = {k: v for k, v in r.items() if k != 'part_index'}
        if receipt0 is None:
            receipt0 = common
        require(common == receipt0, 'checks_receipts_differ')
        text = c['output']['text']
        require(type(text) is str and 0 < len(text) <= PART_CHARS, 'checks_chunk_bound')
        chunks[i] = text
    n = receipt0['part_count']
    require(set(chunks) == set(range(1, n + 1)), 'checks_missing_part')
    b64 = ''.join(chunks[i] for i in range(1, n + 1))
    require(split_base64(b64) == [chunks[i] for i in range(1, n + 1)]
            and len(b64) == receipt0['base64_chars']
            and reader.sha(b64.encode('ascii')) == receipt0['base64_sha256'], 'checks_base64_integrity')
    try:
        gz = base64.b64decode(b64, validate=True)
    except (ValueError, base64.binascii.Error):
        fail('checks_base64_invalid')
    require(reader.sha(gz) == receipt0['gzip_sha256'], 'checks_gzip_integrity')
    raw = decode_gzip_bounded(gz)
    require(len(raw) == receipt0['raw_json_bytes'] and reader.sha(raw) == receipt0['raw_json_sha256'],
            'checks_raw_integrity')
    report = reader.strict_json(raw)
    require(encode(report, context) == raw, 'checks_canonical_aggregate')
    require(reader.sha(render_markdown(report)) == receipt0['md_sha256'], 'checks_MD_integrity')
    return report, receipt0


def api_publish(api, context, check_id, outcome, probe_outcome):
    """Fixed public input directory only; never accepts a raw artifact path."""
    check_run_context(api, context)
    verified = 0
    try:
        control = read_control(context)
        verified = control['verified_artifacts']
    except (OSError, reader.ProtocolError):
        control = None
    actual = api.request('GET', 'check-runs/' + str(check_id))
    require(actual.get('head_sha') == context['head_sha']
            and actual.get('external_id') == f"p1a3-ac-{context['run_id']}-1"
            and actual.get('app', {}).get('slug') == 'github-actions', 'publish_probe_binding')
    if outcome != 'success' or probe_outcome != 'success' or control is None or control['phase'] != 'complete':
        status = 'PROBE_FAILED' if probe_outcome != 'success' else (
            control['phase'] if control and control['phase'] in STOP_STATES else 'NO_COMPLETE_MEASUREMENT')
        api.request('PATCH', 'check-runs/' + str(check_id), failure_request(context, status, verified))
        return False
    try:
        raw = regular_bytes(PUBLIC / JSON_NAME, MAX_RAW)
        report = reader.strict_json(raw)
        require(encode(report, context) == raw and regular_bytes(PUBLIC / MD_NAME, 128 * 1024) == render_markdown(report),
                'public_files_not_guarded')
        bodies = transport_requests(report)
        for i, body in enumerate(bodies, 1):
            if i == 1:
                api.request('PATCH', 'check-runs/' + str(check_id), body)
            else:
                api.request('POST', 'check-runs', body)
    except Exception as error:
        api.request('PATCH', 'check-runs/' + str(check_id),
                    failure_request(context, 'PUBLISH_FAILED', verified, getattr(error, 'status', None)))
        raise reader.ProtocolError('public_checks_publish_failed') from None
    return True


def run_tests():
    """Exact authored selection, with a same-process no-skip/xfail plugin."""
    import pytest
    class CompleteSuite:
        def __init__(self):
            self.collected = 0
            self.passed = 0
            self.groups = Counter()
            self.bad = False
        def pytest_collection_finish(self, session):
            self.collected = len(session.items)
        def pytest_deselected(self, items):
            self.bad = True
        def pytest_runtest_logreport(self, report):
            if report.skipped or hasattr(report, 'wasxfail'):
                self.bad = True
            if report.when == 'call' and report.passed:
                self.passed += 1
                labels = {'tests/test_v7_ac_saved_evidence.py': 'P1A',
                    'tests/test_v7_span_mechanism_diagnostic.py': 'P1',
                    'tests/test_v7_selection_repair.py': 'W7',
                    'tests/test_v7_wave8_fixed_policy_gate.py': 'W8', 'tests/test_ci_evidence.py': 'CI_evidence'}
                group = labels.get(report.nodeid.split('::')[0])
                if group is None:
                    self.bad = True
                else:
                    self.groups[group] += 1
    plugin = CompleteSuite()
    result = pytest.main(['-q', '--tb=short', '--show-capture=no', *TEST_NODES], plugins=[plugin])
    require(result == 0 and not plugin.bad and plugin.passed == plugin.collected, 'complete_authored_suite_required')
    result = {'collected': plugin.collected, 'passed': plugin.passed, 'groups': dict(plugin.groups),
              'skips': 0, 'xfails': 0, 'deselected': 0}
    check_schema(result, PUBLIC_SCHEMA['tests'])
    TEST_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    TEST_RECEIPT.write_bytes(canonical(result))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=('verify', 'tests', 'guard', 'api-probe', 'run', 'api-publish'))
    args = parser.parse_args(argv)
    try:
        if args.stage == 'verify':
            validate_plan()
            source_guard()
            print('P1A3_OFFLINE_GUARDS_OK')
            return 0
        if args.stage == 'tests':
            print(str(canonical(run_tests()), 'ascii'))
            return 0
        plan, context = runner_context()
        api = API(os.environ.get('GH_TOKEN', ''))
        if args.stage == 'guard':
            online_guard(api, plan, context)
        elif args.stage == 'api-probe':
            api_probe(api, context)
        else:
            raw_id = os.environ.get('P1A3_CHECK_RUN_ID', '')
            require(re.fullmatch(r'[1-9][0-9]{0,14}', raw_id) is not None, 'check_id_required')
            check_id = int(raw_id)
            if args.stage == 'run':
                collect(api, plan, context, check_id)
            else:
                result = api_publish(api, context, check_id, os.environ.get('P1A3_COLLECT_OUTCOME'),
                                     os.environ.get('P1A3_PROBE_OUTCOME'))
                require(result, 'NO_COMPLETE_MEASUREMENT')
        print('P1A3_STAGE_OK')
        return 0
    except Exception as error:
        # No raw exception text, URL, response body, member value, token or path.
        status = getattr(error, 'status', None)
        if args.stage == 'api-probe' and os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='ascii') as output:
                output.write('api_status=' + (str(status) if type(status) is int else 'none') + '\n')
        print(str(canonical({'phase': args.stage, 'status': 'STOPPED', 'api_status': status}), 'ascii'))
        return 1


# Constants below are executable, plan-pinned protocol, not runtime input.
PROTOCOL = {
    'dispatches': 1, 'run_attempt': 1, 'reruns': 0, 'fits': 0, 'inference': 0, 'reselection': 0,
    'VAL_held_T_closed': True, 'JSON_max_bytes': MAX_RAW, 'MD_max_lines': 300,
    'return_channel': 'api.github.com_Checks_REST_no_redirect', 'check_conclusion': 'neutral',
    'check_annotations': False, 'probe_before_artifact_payload': True,
    'sanitized_probe_status_in_job_step_name': True,
    'deterministic_gzip_mtime': 0, 'gzip_filename': '', 'part_chars': PART_CHARS,
    'max_parts': 3, 'base64_max_chars': MAX_B64,
    'feature_profile_groups': ['exact_anchor_occurrences', 'all_nonmatching_candidates_positive_answers'],
    'feature_profile_statistics': ['mean', 'std', 'median'], 'feature_profile_decimal_places': 6,
    'gate_quantiles': [0, .05, .25, .5, .75, .95, 1], 'gate_thresholds': list(GATES),
    'threshold_sensitivity_offsets': [-.01, .01], 'decoder_sensitivity': 'all_original_12_range_only_no_choice',
    'A_cardinality_source': 'cross_bound_disjoint_C_empty_counts_private_join',
    'cross_fold_score_pooling': False, 'two_genuine_builds_byte_identical': True,
    'python': '3.11.18', 'requirements': 'requirements-v7-wave7-selection.txt',
    'numerical_pins': {'numpy': '1.26.4', 'pytest': '8.3.5', 'PyYAML': '6.0.2'},
    'aggregate_schema_sha256': prior.digest(PUBLIC_SCHEMA),
}
PARENT_RUNS = [
    {'id': reader.W7_RUN, 'head_sha': reader.W7_SHA, 'head_branch': BRANCH,
     'path': '.github/workflows/v7-wave7-selection-continue.yml',
     'display_title': 'V7 WAVE7 selection fixture unblock / five unstarted folds / VAL CLOSED',
     'event': 'workflow_dispatch', 'run_attempt': 1, 'status': 'completed', 'conclusion': 'success'},
    {'id': reader.W8_RUN, 'head_sha': reader.W8_SHA, 'head_branch': BRANCH,
     'path': '.github/workflows/v7-wave8-fixed-policy-gate.yml',
     'display_title': 'V7 WAVE8 fixed frozen policy plus saved gate / zero fits / VAL CLOSED',
     'event': 'workflow_dispatch', 'run_attempt': 1, 'status': 'completed', 'conclusion': 'success'},
]
HISTORICAL_PINS = {
    'tools/v7_ac_saved_evidence.py': '44b6922ac8cbd8489ebee9ac0d06f10c9842f9bff8c71c1978e5971b4d1e3775',
    'docs/reports/p1a-ac-saved-evidence.md': '9f30ebf2f09137134dbf70d1c314d7d362ea1388dc5c4463835164af1da24948',
    'docs/reports/v7-evidence/p1a-ac-saved-evidence.json': '1285596864837091724062b0caa91364fcea68483ae30c3fb4d05d786ee29385',
    'docs/reports/v7-evidence/p1-span-mechanism-diagnostic.json': prior.P1_SHA,
}
PLAN_FILES = frozenset((WORKFLOW, 'tools/v7_ac_collect.py', 'tools/v7_ac_evidence_reader.py',
    'tests/test_v7_ac_saved_evidence.py', 'tests/test_v7_span_mechanism_diagnostic.py',
    'tests/test_v7_selection_repair.py', 'tests/test_v7_wave8_fixed_policy_gate.py', 'tests/test_ci_evidence.py',
    'requirements-v7-wave7-selection.txt', 'requirements-v7-wave6-finish.txt', 'requirements-v7-wave6.txt',
    'requirements-v7-wave5.txt', 'requirements-stage1-modern.txt', 'requirements-train-lexical.txt', 'requirements-ci.txt'))

COLLECTOR_JOB_YAML = '''p1a3-ac-evidence:
  if: github.event_name == 'workflow_dispatch' && startsWith(inputs.evidence_run, 'p1a3-ac:') && inputs.evidence_artifact == ''
  runs-on: ubuntu-22.04
  timeout-minutes: 45
  permissions:
    contents: read
    actions: read
    checks: write
  concurrency:
    group: p1a3-ac-evidence-one
    cancel-in-progress: false
  env:
    P1A3_DISPATCH: ${{ inputs.evidence_run }}
    P1A3_EVIDENCE_ARTIFACT: ${{ inputs.evidence_artifact }}
  steps:
    - uses: actions/checkout@v4
      with:
        ref: ${{ github.sha }}
        fetch-depth: 2
        persist-credentials: false
        lfs: false
    - uses: actions/setup-python@v5
      with:
        python-version: '3.11.18'
    - name: Genuine first-attempt event, history, source and executable guard
      id: guard
      env:
        GH_TOKEN: ${{ github.token }}
      run: python tools/v7_ac_collect.py --stage guard
    - name: Checks API roundtrip before any artifact payload IO
      id: probe
      env:
        GH_TOKEN: ${{ github.token }}
      run: python tools/v7_ac_collect.py --stage api-probe
    - name: 'Checks API probe sanitized HTTP status ${{ steps.probe.outputs.api_status }}'
      if: always() && steps.probe.outcome == 'failure'
      run: echo P1A3_API_PROBE_STOPPED_NO_PAYLOAD
    - name: Original locked W7 numerical environment, no new dependency pins
      run: python -m pip install -r requirements-v7-wave7-selection.txt
    - name: Whole P1A, P1, CI evidence and exact authored W7 W8 cases, no skip or deselection
      id: authored
      run: python tools/v7_ac_collect.py --stage tests
    - name: Structural equivalence, scope and byte-identical historical exporter
      run: python tools/v7_ac_collect.py --stage verify
    - name: Genuine saved A C analyzer, two deterministic builds and guaranteed raw cleanup
      id: collect
      env:
        GH_TOKEN: ${{ github.token }}
        P1A3_CHECK_RUN_ID: ${{ steps.probe.outputs.check_run_id }}
      run: python tools/v7_ac_collect.py --stage run
    - name: Guarded API-only neutral diagnostic publication, including fixed failure receipt
      if: always() && steps.probe.outputs.check_run_id != ''
      env:
        GH_TOKEN: ${{ github.token }}
        P1A3_CHECK_RUN_ID: ${{ steps.probe.outputs.check_run_id }}
        P1A3_COLLECT_OUTCOME: ${{ steps.collect.outcome }}
        P1A3_PROBE_OUTCOME: ${{ steps.probe.outcome }}
      run: python tools/v7_ac_collect.py --stage api-publish
    - uses: actions/upload-artifact@v4
      if: success()
      with:
        name: p1a3-ac-evidence-${{ github.run_id }}
        path: |
          out/p1a3-ac/public/p1a3-ac-saved-evidence.json
          out/p1a3-ac/public/p1a3-ac-saved-evidence.md
        retention-days: 90
        if-no-files-found: error
'''

if __name__ == '__main__':
    raise SystemExit(main())
