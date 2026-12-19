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
RUNNER_PARENT = 'b46f94500796ba4678a46c734a5d35bb94b0f276'
SCIENTIFIC_REFERENCE = '1199c2a73f8f0f01206076cea2bc6d33e8fbe006'
AGGREGATE_SCHEMA_SHA256 = 'd84e69bb2b462336615a57297439c5d539ed768be1b5eeba0fa9a97228d38b6b'
BRANCH = reader.BRANCH
REPOSITORY = reader.REPOSITORY
WORKFLOW = '.github/workflows/ci.yml'
WORKFLOW_ID = 418451279
JOB = 'p1a3-ac-evidence'
PLAN = 'data/p1a3_ac_evidence_plan.json'
PUBLIC = ROOT / 'out/p1a3-ac/public'
CONTROL = ROOT / 'out/p1a3-ac/control.json'
TEST_RECEIPT = ROOT / 'out/p1a3-ac/tests.json'
FAILURE = ROOT / 'out/p1a3-ac/failure.json'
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
P2A_ROWS = []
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


def p4_filter_c(gold_items, emissions, c_order):
    """Read-then-filter: inspect only IDs before admitting C records.

    The caller must authenticate both sources and the C order before calling.
    This pure helper performs no IO and is not by itself a CI measurement.
    """
    if (not isinstance(c_order, list) or not c_order
            or any(not isinstance(x, str) or not x for x in c_order)
            or len(set(c_order)) != len(c_order)
            or not isinstance(gold_items, list) or not isinstance(emissions, dict)):
        raise ValueError('invalid C registration')
    allowed = set(c_order)
    picked = {}
    dropped = 0
    for row in gold_items:
        if not isinstance(row, dict) or not isinstance(row.get('pair_id'), str):
            raise ValueError('invalid gold identity')
        pid = row['pair_id']
        if pid not in allowed:
            dropped += 1
            continue
        if pid in picked:
            raise ValueError('duplicate C identity')
        picked[pid] = row
    if set(picked) != allowed or not allowed <= set(emissions):
        raise ValueError('incomplete C identity')
    # The first value/field access on emissions occurs only after the C gate.
    only_emissions = {pid: emissions[pid] for pid in c_order}
    return {'gold': {pid: picked[pid] for pid in c_order},
            'emissions': only_emissions, 'C_pairs': len(c_order),
            'gold_records_dropped': dropped,
            'emission_records_dropped': sum(1 for pid in emissions if pid not in allowed)}


def p4_c_row(filtered, c_order, pid):
    """Reject any non-C identity before retrieving a row for a calculation."""
    if pid not in set(c_order) or pid not in filtered['gold'] or pid not in filtered['emissions']:
        raise ValueError('non-C identity')
    return filtered['gold'][pid], filtered['emissions'][pid]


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
    p2 = os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:')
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
            if p2:
                expected['if'] += " && !startsWith(inputs.evidence_run, 'p2-ac:')"
        else:
            require(job['if'] == "inputs.evidence_run == ''", 'ordinary_job_condition')
        require(after['jobs'][name] == expected, 'old_job_semantics_changed')
    new = after['jobs'][JOB]
    expected_collector = expected_job()
    if p2:
        expected_collector['if'] = "github.event_name == 'workflow_dispatch' && (startsWith(inputs.evidence_run, 'p1a3-ac:') || startsWith(inputs.evidence_run, 'p2-ac:')) && inputs.evidence_artifact == ''"
        expected_collector['steps'][0]['with']['fetch-depth'] = "${{ startsWith(inputs.evidence_run, 'p2-ac:') && '0' || '5' }}"
    require(new == expected_collector, 'collector_job_not_exact')
    # These are the exact old predicates, not a general GitHub expression eval.
    def active(doc, event, evidence, artifact):
        result = set()
        for name in doc['jobs']:
            if name == JOB:
                if event == 'workflow_dispatch' and (evidence.startswith('p1a3-ac:') or p2 and evidence.startswith('p2-ac:')) and artifact == '':
                    result.add(name)
            elif name == 'public-evidence':
                if event == 'workflow_dispatch' and evidence and (JOB not in doc['jobs'] or not (evidence.startswith('p1a3-ac:') or p2 and evidence.startswith('p2-ac:'))):
                    result.add(name)
            elif evidence == '':
                result.add(name)
        return result
    for event, value, artifact in (('pull_request', '', ''), ('push', '', ''),
                                    ('workflow_dispatch', '', ''),
                                    ('workflow_dispatch', '49431068465', 'ci-py3.11-clean')):
        require(active(before, event, value, artifact) == active(after, event, value, artifact),
                'legacy_activation_changed')
    sentinel = ('p2-ac:' if p2 else 'p1a3-ac:') + '0' * 64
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
    scientific_guard(root=root)
    return True


def validate_plan(root=ROOT):
    root = Path(root)
    require_base_history(root)
    p2 = os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:')
    raw = regular_bytes(root / ('data/p2_ac_evidence_plan.json' if p2 else PLAN), 256 * 1024)
    plan = reader.strict_json(raw)
    require(plan['schema'] == 'p1a3-ac-evidence-plan-v1' and plan['base_commit'] == BASE
            and plan['branch'] == BRANCH and plan['workflow'] == WORKFLOW
            and plan['workflow_id'] == WORKFLOW_ID and plan['job'] == JOB
            and (not p2 or plan.get('wave_id') in ('P2-ac', 'P3-fp-accounting', 'P4-ceiling', 'P4-final', 'P5', 'P6', 'P6b', 'P7C', 'P7T', 'P8', 'P9', 'P10') and type(plan.get('p2_history')) is list
                 and len(plan['p2_history']) == (21 if plan.get('wave_id') == 'P10' else 20 if plan.get('wave_id') == 'P9' else 19 if plan.get('wave_id') == 'P8' else 17 if plan.get('wave_id') == 'P7T' else 16 if plan.get('wave_id') == 'P7C' else 15 if plan.get('wave_id') == 'P6b' else 11 if plan.get('wave_id') == 'P6' else 10 if plan.get('wave_id') == 'P5' else 9 if plan.get('wave_id') == 'P4-final' else 8 if plan.get('wave_id') == 'P4-ceiling' else 5 if plan.get('wave_id') == 'P3-fp-accounting' else 4)), 'plan_identity')
    expected = [binding_record(b) for b in prior.committed_bindings(root)]
    require(plan['artifacts'] == expected, 'plan_source_bindings')
    require(plan['allowlist'] == {'W7': list(reader.W7_REQUIRED), 'W8': list(reader.W8_REQUIRED)},
            'plan_allowlist')
    require(plan['test_nodes'] == list(TEST_NODES), 'plan_test_nodes')
    require((p2 and plan['checkout_fetch_depth'] == 0 and re.fullmatch(r'[0-9a-f]{40}', plan['runner_parent']) is not None) or (not p2 and plan['runner_parent'] == RUNNER_PARENT and plan['checkout_fetch_depth'] == 5), 'plan_runner_parent_depth')
    require(plan['pre_payload_infrastructure_attempts'] == PRE_PAYLOAD_ATTEMPTS, 'plan_pre_payload_exception')
    require((p2 or (plan['scientific_reference'] == SCIENTIFIC_REFERENCE
            and plan['scientific_ast_sha256'] == SCIENTIFIC_AST_SHA256))
            and prior.digest(PUBLIC_SCHEMA) == (plan['aggregate_schema_sha256'] if p2 else AGGREGATE_SCHEMA_SHA256), 'scientific_schema_changed')
    scientific_guard(root=root)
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


def basic_context(env, head, parent, plan_sha, plan):
    """Pure exact sentinel/parent validator; raw event files are not consulted."""
    context = actions_identity(env, head)
    p2 = env.get('P1A3_DISPATCH', '').startswith('p2-ac:')
    require(parent == plan['runner_parent'] and (p2 or parent == RUNNER_PARENT), 'runner_commit_binding')
    require(type(plan_sha) is str and re.fullmatch(r'[0-9a-f]{64}', plan_sha) is not None,
            'plan_digest_format')
    require(env.get('P1A3_DISPATCH') == ('p2-ac:' if p2 else 'p1a3-ac:') + plan_sha
            and env.get('P1A3_EVIDENCE_ARTIFACT') == '', 'dispatch_sentinel_binding')
    context['plan_sha256'] = plan_sha
    return context


def runner_context():
    require(sys.version_info[:3] == (3, 11, 18), 'runner_python_pin')
    require(all(os.environ.get(k) == '1' for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE',
                                                   'HF_DATASETS_OFFLINE')), 'runner_offline_flags')
    plan, plan_sha = validate_plan()
    head = str(git_bytes('rev-parse', 'HEAD').strip(), 'ascii')
    parent = str(git_bytes('rev-parse', 'HEAD^').strip(), 'ascii')
    require(str(git_bytes('show', '-s', '--format=%P', 'HEAD').strip(), 'ascii') == parent,
            'runner_commit_binding')
    context = basic_context(os.environ, head, parent, plan_sha, plan)
    p2 = os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:')
    if p2:
        # The registration commit must change only its bound plan; all executable
        # files are separately digest-pinned by validate_plan.
        plan_path = 'data/p2_ac_evidence_plan.json'
        changed = set(str(git_bytes('diff', '--name-only', parent, 'HEAD'), 'utf-8').splitlines())
        require(changed == {plan_path}, 'runner_commit_scope')
        require(not git_bytes('diff', 'HEAD', '--', plan_path, *sorted(plan['files_sha256'])),
                'runner_source_modified')
    else:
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

    def request(self, method, path, body=None, *, timeout=90):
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
            with opener.open(req, timeout=timeout) as response:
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


def check_run_context(api, context, *, check_id=None, probe_context=None):
    run = api.request('GET', 'actions/runs/' + str(context['run_id']))
    require(run.get('id') == context['run_id'] and run.get('head_sha') == context['head_sha']
            and run.get('head_branch') == BRANCH and run.get('path') == WORKFLOW
            and run.get('workflow_id') == WORKFLOW_ID and run.get('event') == 'workflow_dispatch'
            and run.get('run_attempt') == 1 and run.get('name') == 'ci', 'actual_run_binding')
    await_sibling_quiescence(api, context, check_id=check_id, probe_context=probe_context)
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
    check_id = check_id_from_env()
    actual = api.request('GET', 'check-runs/' + str(check_id))
    verify_probe(actual, diagnostic_context(context), check_id)
    check_run_context(api, context, check_id=check_id, probe_context=diagnostic_context(context))
    audit_dispatch_history(api, plan, context)
    authenticate_sources(api, plan)
    # Bind the initially minimal probe to the fully verified plan. Collect's
    # unchanged verifier will require this exact full-context probe before IO.
    api.request('PATCH', 'check-runs/' + str(check_id), {'output': probe_request(context)['output']})
    verify_probe(api.request('GET', 'check-runs/' + str(check_id)), context, check_id)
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


def sensitivity(C, source, policy, fold=None):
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
    if os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:') and source == 'frozen':
        gate_threshold = policy.get('gate_threshold')
        mask = np.ones(len(C['empty']), dtype=bool) if gate_threshold is None else C['gate'] >= gate_threshold
        print('P2A DEV, НЕ РЕЗУЛЬТАТ | fold | grid | decoder | threshold | gate | TP | FP | FN | SpanF1 | tokenFPR')
        for i in indices:
            total = np.where(mask[:, None], counts[i], C['empty']).sum(axis=0)
            f1, fpr = prior.rates(total)
            print(f"P2A | {fold} | {i} | {grid[i]['decoder']} | {threshold} | {gate_threshold} | "
                  f"{int(total[0])} | {int(total[1])} | {int(total[2])} | {f1:.9f} | {fpr:.9f}")
            P2A_ROWS.append({'fold': fold, 'decoder_index': CONFIGS.index(grid[i]['decoder']),
                             'threshold': threshold, 'gate_threshold': gate_threshold,
                             'counts': [int(v) for v in total], 'SpanF1': f1, 'tokenFPR': fpr})
        print('P2A count-cap CONFIGS[0..4]: represented when present in decoder rows; otherwise N/A')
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
        sensitivities.append({'fold': fold, 'scorers': [sensitivity(C, 'frozen', original, fold),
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
    if (os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:')
            and reader.strict_json(regular_bytes(ROOT / 'data/p2_ac_evidence_plan.json', 256 * 1024)).get('wave_id') == 'P4-ceiling'):
        P2A_ROWS.clear()
        for fold in range(5):
            values = [signatures[pid] for pid in Cs[fold]['order']]
            P2A_ROWS.append({'fold': fold, 'pairs': len(values), 'gold': sum(v[1] for v in values),
                             'representable': sum(v[2] for v in values), 'exact': sum(v[3] for v in values),
                             'unrepresentable': sum(v[1] - v[2] for v in values)})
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

# P2 records the three historical xfails explicitly; P1A3 remains unchanged.
if os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:'):
    PUBLIC_SCHEMA['tests']['xfails'] = enum(0, 3)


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
    require(report['tests']['collected'] == report['tests']['passed'] + report['tests']['xfails']
            and report['tests']['passed'] == sum(report['tests']['groups'].values()), 'aggregate_test_receipt')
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
        f"Authored regression: {report['tests']['passed']}/{report['tests']['collected']} passed; groups `{canonical(report['tests']['groups']).decode('ascii')}`; skips {report['tests']['skips']}, xfails {report['tests']['xfails']}, deselection {report['tests']['deselected']}.",
        'Two independent aggregate builds use identical verified selected bytes and are byte-identical. The recursive public schema permits only fixed keys/enums/hashes/scalars and bounded aggregate distributions. JSON ≤96 KiB; MD ≤300 lines. All old P1/P1A reports/exporter remain byte-identical.',
        '**NO NEW FIT AUTHORIZED. No FULL5 execution, VAL/held, inference, reselection, rerun or successor. Full STOP.**', '']
    require(len(lines) <= 300, 'aggregate_MD_limit')
    return '\n'.join(lines).encode('utf-8')


def p4_member(binding, name):
    """Authenticated CI-only member open; raw archive is private and ephemeral."""
    actual = reader.gh_json('actions/artifacts/' + str(binding.artifact_id))
    binding.check(actual)
    with reader.private_area() as area:
        archive = area / 'packet.zip'
        reader.gh_zip(binding, archive)
        require(archive.stat().st_size == binding.size and reader.file_sha(archive) == binding.digest,
                'outer_zip_digest_or_size_mismatch')
        with zipfile.ZipFile(archive) as packet:
            entries = packet.infolist()
            require(0 < len(entries) <= reader.MAX_ENTRIES, 'zip_entry_limit')
            names = [reader._name(info) for info in entries]
            require(len(names) == len(set(names)), 'duplicate_zip_entry')
            found = [info for info in entries if info.filename == name or info.filename.endswith('/' + name)]
            require(len(found) == 1 and not found[0].is_dir(), 'missing_or_ambiguous_member')
            with packet.open(found[0]) as handle:
                raw = handle.read(found[0].file_size + 1)
            require(len(raw) == found[0].file_size, 'member_size_mismatch')
    return raw


def p4_iou(a, b):
    intersection = min(a[1], b[1]) - max(a[0], b[0]) + 1
    return max(0, intersection) / (max(a[1], b[1]) - min(a[0], b[0]) + 1) if intersection > 0 else 0.0


def p4_measure(filtered, order):
    """Maximize evaluator TP with ordered-greedy matching; token cost is achieved, not minimal."""
    out = dict(pairs=0, gold=0, positive_pairs=0, top1_tp=0, joint_tp=0,
               best_half_to_07=0, best_ge_07=0, below_half=0, no_candidates=0,
               token_fp=0, token_neg=0)
    for pid in order:
        row, source = p4_c_row(filtered, order, pid)
        answer, spans, coords = row['model_output'], row['spans'], source['coordinates']
        require(type(answer) is str and type(spans) is list and type(coords) is list,
                'A_candidate_alignment')
        gs = [(s['start'], s['end']) for s in spans]
        require(all(type(a) is int and type(b) is int and 0 <= a <= b < len(answer)
                    for a,b in gs + [tuple(x) for x in coords]), 'A_candidate_alignment')
        edges = [[p4_iou(tuple(c), g) for g in gs] for c in coords]
        out['pairs'] += 1; out['gold'] += len(gs); out['positive_pairs'] += bool(gs)
        for j in range(len(gs)):
            best = max((r[j] for r in edges), default=0.)
            if not coords: out['no_candidates'] += 1
            if best >= .7: out['best_ge_07'] += 1
            elif best >= .5: out['best_half_to_07'] += 1
            else: out['below_half'] += 1
        if any(v >= .5 for r in edges for v in r): out['top1_tp'] += 1
        # Enumerate ordered subsets; the state retains both used gold and used
        # candidates, matching the protocol's predicted-order greedy matcher.
        require(len(gs) <= 16, 'A_candidate_alignment')
        stack = [(0, ())]; seen = set(); best_mask, best_path = 0, ()
        while stack:
            mask, path = stack.pop()
            key = (mask, tuple(sorted(path)))
            if key in seen: continue
            seen.add(key)
            if mask.bit_count() > best_mask.bit_count(): best_mask, best_path = mask, path
            if mask.bit_count() == len(gs): break
            for i, q in enumerate(edges):
                if i in path: continue
                options = [(v, -j, j) for j, v in enumerate(q) if not (mask >> j) & 1 and v >= .5]
                if not options: continue
                j = max(options)[2]
                stack.append((mask | (1 << j), path + (i,)))
        out['joint_tp'] += best_mask.bit_count()
        pred = [coords[i] for i in best_path]
        tokens = [(m.start(), m.end()-1) for m in re.finditer(r'\S+', answer)]
        def covered(intervals):
            return {i for i,(a,b) in enumerate(tokens)
                    if any(x <= a <= y or x <= b <= y for x,y in intervals)}
        gt, pr = covered(gs), covered(pred)
        out['token_fp'] += len(pr - gt); out['token_neg'] += len(tokens) - len(gt)
    out['joint_f1'] = 2*out['joint_tp']/(out['joint_tp']+out['gold']) if out['gold'] else 0
    out['top1_f1'] = 2*out['top1_tp']/(out['top1_tp']+out['gold']) if out['gold'] else 0
    out['top1_pair_fraction'] = out['top1_tp']/out['pairs'] if out['pairs'] else 0
    out['token_fpr'] = out['token_fp']/out['token_neg'] if out['token_neg'] else 0
    return out


def p4_collect(api, plan, context, check_id):
    require(read_control(context)['phase'] == 'guarded', 'single_payload_attempt')
    tests = reader.strict_json(regular_bytes(TEST_RECEIPT, 4096))
    check_schema(tests, PUBLIC_SCHEMA['tests'])
    check_run_context(api, context)
    verify_probe(api.request('GET', 'check-runs/' + str(check_id)), context, check_id)
    authenticate_sources(api, plan)
    config_raw = regular_bytes(ROOT / 'data/v7_parallel_product_sweep_plan.json', 4*1024*1024)
    require(reader.sha(config_raw) == 'c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9', 'member_digest_mismatch')
    configs = reader.strict_json(config_raw)['profiles']['frozen-TV0-e6']
    gold_binding = reader.Binding(47636261727, '9f9bf647c0a74290b06246b9034d86f071cab37d',
        15981936605, 'v6-QC-original-canonical-TRAIN-plaintext', 4175718,
        '0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    rows, journal, forbidden_ids = [], [], set()
    write_control(context, 'collecting', 0)
    for fold, b in enumerate(prior.committed_bindings()[:5]):
        selected, _ = reader.read_bound(b, ('own-C/C-row-order.json',))
        order = row_order(selected['own-C/C-row-order.json'])
        raw_gold = p4_member(gold_binding, 'registry/gold-qc.json')
        require(reader.sha(raw_gold) == '346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9',
                'member_digest_mismatch')
        gold = reader.strict_json(raw_gold); del raw_gold
        spec = configs[str(fold)]; source = spec['emissions_artifact']; artifact = source['artifact']
        eb = reader.Binding(source['run_id'], source['head_sha'], artifact['id'], artifact['name'],
                            artifact['size_in_bytes'], artifact['digest'].removeprefix('sha256:'))
        raw = p4_member(eb, spec['emissions_file']); member_sha = reader.sha(raw)
        body = reader.strict_json(raw); del raw
        values = body[spec['score_source']]
        # Save only identity strings for the final no-T-ID publication check;
        # no non-C value is accessed before the filter.
        forbidden_ids.update(pid for pid in values if pid not in set(order))
        filtered = p4_filter_c(gold['items'], values, order)
        del values, body, gold
        result = p4_measure(filtered, order); result['fold'] = fold
        require(result['pairs'] == [110,110,110,110,111][fold]
                and result['gold'] == [35,51,41,48,38][fold], 'C_gate_shape_range')
        journal.append({'fold':fold, 'gold_member_sha256':'346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9',
                        'emissions_member_sha256':member_sha, 'C_pairs':result['pairs'],
                        'T_emission_records_dropped':filtered['emission_records_dropped'],
                        'non_C_gold_records_dropped':filtered['gold_records_dropped']})
        rows.append(result)
        del filtered, selected
    totals = {k:sum(r[k] for r in rows) for k in ('pairs','gold','positive_pairs','top1_tp','joint_tp',
              'best_half_to_07','best_ge_07','below_half','no_candidates','token_fp','token_neg')}
    totals.update(joint_f1=2*totals['joint_tp']/(totals['joint_tp']+totals['gold']),
                  top1_f1=2*totals['top1_tp']/(totals['top1_tp']+totals['gold']),
                  top1_pair_fraction=totals['top1_tp']/totals['pairs'],
                  token_fpr=totals['token_fp']/totals['token_neg'])
    result = {'scope':'C-only dev', 'run_id':context['run_id'], 'head_sha':context['head_sha'],
              'folds':rows, 'pooled':totals, 'journal':journal,
              'joint_definition':'exact maximum TP under evaluator greedy prediction order; no FP; token price of a deterministic maximum-TP selection, not minimum',
              'top1_definition':'oracle one matching candidate per pair if any; abstain otherwise; fraction is over all pairs',
              'tests':tests}
    raw = canonical(result)
    require(all(canonical(pid) not in raw for pid in forbidden_ids), 'aggregate_schema_keys')
    PUBLIC.mkdir(parents=True, exist_ok=False)
    (PUBLIC / JSON_NAME).write_bytes(raw)
    (PUBLIC / MD_NAME).write_text('C-only dev. Aggregate in Checks output.\n',encoding='ascii')
    write_control(context, 'complete', 6)


def p4_publish(api, context, check_id):
    full = reader.strict_json(regular_bytes(CONTROL, 4096))
    require(full['phase'] == 'complete', 'control_state')
    raw = regular_bytes(PUBLIC / JSON_NAME, 48*1024)
    data = reader.strict_json(raw)
    require(data['run_id'] == context['run_id'] and data['head_sha'] == context['head_sha'], 'aggregate_current_context')
    api.request('PATCH', 'check-runs/' + str(check_id), {'status':'completed','conclusion':'neutral',
        'output':{'title': 'P5 FULL5 adaptive development aggregate' if data.get('scope','').startswith('TRAIN FULL5') else 'P6 first-loss C-only dev aggregate' if data.get('scope','').startswith('C-only dev,') else 'P4 filtered C-only dev aggregate', 'summary':reader.sha(raw), 'text':raw.decode('ascii')}})
    return True



def p5_twohead_fit(matrix, *, outer):
    """P5 preregistered own-A pair-normalized binary + best-IoU MLP.

    NumPy float64 Adam, one fixed seed/schedule. No data IO or policy selection.
    """
    import numpy as np
    x=np.asarray(matrix['vectors'],dtype=np.float64)
    y=np.asarray(matrix['labels'],dtype=np.float64)
    q=np.asarray(matrix['qualities'],dtype=np.float64)
    weights=np.asarray(matrix['weights'],dtype=np.float64)
    offsets=np.asarray(matrix['pair_offsets'],dtype=np.int64)
    if (x.ndim != 2 or x.shape[1] != 16 or any(v.shape != (len(x),) for v in (y,q,weights))
            or len(offsets)<2 or offsets[0]!=0 or offsets[-1]!=len(x)
            or (np.diff(offsets)<=0).any() or not np.isfinite(x).all()
            or not np.isfinite(q).all() or (q<0).any() or (q>1).any()
            or not np.array_equal(y,(q>=.5).astype(float)) or (weights<=0).any()
            or not np.allclose(np.add.reduceat(weights,offsets[:-1]),1.,rtol=0,atol=1e-12)
            or type(outer) is not int or outer not in range(5)):
        raise ValueError('P5 requires exact aligned pair-normalized own-A matrix')
    w0=weights/weights.sum(); mean=(x*w0[:,None]).sum(axis=0)
    scale=np.sqrt(((x-mean)**2*w0[:,None]).sum(axis=0));scale[scale<1e-12]=1
    z=(x-mean)/scale;stats={'mean':mean.tolist(),'scale':scale.tolist()}
    rng=np.random.RandomState(20261203+outer)
    p=[rng.uniform(-.25,.25,(16,24)),np.zeros(24),
       rng.uniform(-1/np.sqrt(24),1/np.sqrt(24),(24,2)),np.zeros(2)]
    m=[np.zeros_like(v) for v in p];v=[np.zeros_like(v) for v in p]
    n=len(offsets)-1; w=weights/n
    for step in range(1,401):
        hidden=np.tanh(z@p[0]+p[1]); logits=hidden@p[2]+p[3]
        probability=np.exp(-np.logaddexp(0.,-logits))
        grad=np.empty_like(probability)
        grad[:,0]=w*(probability[:,0]-y)
        grad[:,1]=w*2*(probability[:,1]-q)*probability[:,1]*(1-probability[:,1])
        dh=(grad@p[2].T)*(1-hidden*hidden)
        grads=[z.T@dh,dh.sum(axis=0),hidden.T@grad,grad.sum(axis=0)]
        if any(not np.isfinite(g).all() for g in grads):raise ValueError('P5 nonfinite gradient')
        for i,g in enumerate(grads):
            m[i]=.9*m[i]+.1*g;v[i]=.999*v[i]+.001*g*g
            p[i]-=.01*(m[i]/(1-.9**step))/(np.sqrt(v[i]/(1-.999**step))+1e-8)
    return {'schema':'p5-twohead-own-A-v1','outer':outer,'updates':400,
            'statistics':stats,'parameters':[v.tolist() for v in p],
            'pair_count':n,'candidate_count':len(x),'C_T_used_for_fit':False}


def p5_twohead_score(vectors, head):
    """Apply only the registered binary head; quality output is not used."""
    import numpy as np
    if head.get('schema')!='p5-twohead-own-A-v1' or head.get('updates')!=400:
        raise ValueError('complete P5 head required')
    mean=np.asarray(head['statistics']['mean']); scale=np.asarray(head['statistics']['scale'])
    z=(np.asarray(vectors,dtype=np.float64)-mean)/scale
    p=[np.asarray(v,dtype=np.float64) for v in head['parameters']]
    if [v.shape for v in p] != [(16,24),(24,),(24,2),(2,)]:
        raise ValueError('P5 architecture differs')
    logit=(np.tanh(z@p[0]+p[1])@p[2]+p[3])[:,0]
    result=np.exp(-np.logaddexp(0.,-logit))
    if not np.isfinite(result).all():raise ValueError('P5 nonfinite score')
    return result


def p5_predict(row, coords, scores, policy):
    threshold=policy['threshold'];cfg=policy['decoder']
    if threshold is None:return []
    chosen=[]
    for (a,b),score in sorted(zip(coords,scores),key=lambda z:(-z[1],z[0][0],z[0][1])):
        if score < threshold or len(re.findall(r'\S+',row['model_output'][a:b+1])) < cfg['min_span_tokens']:continue
        if any(p4_iou((a,b),(s['start'],s['end'])) > cfg['nms_iou'] for s in chosen):continue
        chosen.append({'start':int(a),'end':int(b)})
        if cfg['max_spans'] is not None and len(chosen)>=cfg['max_spans']:break
    return chosen


def p5_counts(row,pred):
    gold=row['spans'];used=set();tp=0
    for span in pred:
        candidates=[(p4_iou((span['start'],span['end']),(g['start'],g['end'])),-i,i)
                    for i,g in enumerate(gold) if i not in used]
        if candidates:
            q,_,i=max(candidates)
            if q>=.5:tp+=1;used.add(i)
    answer=row['model_output'];tokens=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',answer)]
    def covered(spans):
        return {i for i,(a,b) in enumerate(tokens) if any(s['start']<=a<=s['end'] or s['start']<=b<=s['end'] for s in spans)}
    t,p=covered(gold),covered(pred)
    return [tp,len(pred)-tp,len(gold)-tp,len(t&p),len(p-t),len(t-p),len(tokens)-len(t|p)]


def p5_features(packet, order, wanted):
    """Slice only explicitly supplied identities before scoring."""
    import numpy as np
    offsets=packet['pair_offsets']; indices={pid:i for i,pid in enumerate(order)}
    require(len(indices)==len(order) and set(wanted)<=set(indices) and len(offsets)==len(order)+1,
            'private_order_schema')
    return {pid:(packet['vectors'][int(offsets[indices[pid]]):int(offsets[indices[pid]+1])],
                 packet['coordinates'][int(offsets[indices[pid]]):int(offsets[indices[pid]+1])].tolist())
            for pid in wanted}


def p5_choose(rows, scored):
    """Select only on original C, keeping original 12 decoder configs and .40 budget."""
    policies=[{'threshold':i/100,'decoder':cfg} for cfg in CONFIGS for i in range(101)]+[{'threshold':None,'decoder':CONFIGS[0]}]
    best=None
    for index,policy in enumerate(policies):
        total=[0]*7
        for row in rows:
            coords,scores=scored[row['pair_id']]
            counts=p5_counts(row,p5_predict(row,coords,scores,policy))
            total=[a+b for a,b in zip(total,counts)]
        span,fpr=prior.rates(total)
        if fpr<=.40:
            rank=(span,fpr<=.38,-fpr,policy['threshold'] is None,-index)
            if best is None or rank>best[0]:best=(rank,policy,total,index)
    require(best is not None,'W7_no_eligible_saved_policy')
    return best[1],best[2],best[3]


def p5_collect(api, plan, context, check_id):
    import numpy as np
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan)
    config_raw=regular_bytes(ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024)
    require(reader.sha(config_raw)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9','member_digest_mismatch')
    configs=reader.strict_json(config_raw)['profiles']['frozen-TV0-e6']
    gold_binding=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,
        'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gold_binding,'registry/gold-qc.json')
    require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch')
    items=reader.strict_json(raw)['items'];del raw
    allgold={r['pair_id']:r for r in items};require(len(allgold)==551,'private_order_schema')
    rank_bins={'1':0,'2_3':0,'4_10':0,'over_10':0,'unrepresentable':0}
    fold_predictions=[];selected_policies=[];source_receipts=[];preflight=[]
    write_control(context,'collecting',0)
    # Authenticate every required source before the first optimizer step. T
    # control bytes remain opaque until all A fits and C policies are frozen.
    control=reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,
        'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291')
    control_raw=p4_member(control,'OOF-predictions.json')
    for fold,b in enumerate(prior.committed_bindings()[:5]):
        a_keys=('vectors','labels','weights','coordinates','pair_offsets','qualities','exact','answer_labels','answer_lengths')
        matrix=npz_arrays(p4_member(b,'A-inner-matrix.npz'),a_keys)
        a_order=row_order(p4_member(b,'A-pair-order.json'))
        c_order=row_order(p4_member(b,'own-C/C-row-order.json'))
        chain=reader.strict_json(p4_member(b,'executed-DAG.json'))
        t_order=chain['outer_target_ids'];ct_order=chain['refit_A']['predict_ids']
        require(a_order==chain['A_fit_ids'] and c_order==chain['C_calibration_ids']
                and not (set(a_order)&set(c_order) or set(a_order)&set(t_order) or set(c_order)&set(t_order))
                and set(ct_order)==set(c_order)|set(t_order) and set(a_order)|set(c_order)|set(t_order)==set(allgold),
                'private_order_schema')
        packet=npz_arrays(p4_member(b,'C-T-unlabelled-design.npz'),('vectors','pair_offsets','coordinates','answer_lengths'))
        spec=configs[str(fold)];src=spec['emissions_artifact'];art=src['artifact']
        eb=reader.Binding(src['run_id'],src['head_sha'],art['id'],art['name'],art['size_in_bytes'],art['digest'].removeprefix('sha256:'))
        body=reader.strict_json(p4_member(eb,spec['emissions_file']))
        frozen_c={pid:body[spec['score_source']][pid] for pid in c_order};del body
        preflight.append((b,matrix,a_order,c_order,t_order,ct_order,packet,frozen_c))
    for fold,(b,matrix,a_order,c_order,t_order,ct_order,packet,frozen_c) in enumerate(preflight):
        head=p5_twohead_fit(matrix,outer=fold)
        c_features=p5_features(packet,ct_order,c_order)
        scored_c={pid:(coords,p5_twohead_score(x,head).tolist()) for pid,(x,coords) in c_features.items()}
        c_rows=[allgold[pid] for pid in c_order]
        policy,ccounts,cindex=p5_choose(c_rows,scored_c)
        selected_policies.append({'fold':fold,'policy':policy,'C_counts':ccounts,'grid_index':cindex,'updates':head['updates'],
                                  'A_pairs':head['pair_count'],'A_candidates':head['candidate_count']})
        # Frozen C ranks are a fixed diagnostic and do not select or fit the head.
        for row in c_rows:
            score=frozen_c[row['pair_id']];coords=score['coordinates'];prob=score['probabilities']
            ranked=sorted(range(len(coords)),key=lambda i:(-prob[i],coords[i][0],coords[i][1]))
            for g in row['spans']:
                positions=[rank+1 for rank,i in enumerate(ranked) if p4_iou(tuple(coords[i]),(g['start'],g['end']))>=.5]
                rank=min(positions,default=None)
                key='unrepresentable' if rank is None else '1' if rank==1 else '2_3' if rank<=3 else '4_10' if rank<=10 else 'over_10'
                rank_bins[key]+=1
        # Only after the C-only choice is frozen do we score T.
        t_features=p5_features(packet,ct_order,t_order)
        predicted={}
        for pid,(x,coords) in t_features.items():
            scores=p5_twohead_score(x,head).tolist()
            predicted[pid]=p5_predict(allgold[pid],coords,scores,policy)
        fold_predictions.append((list(t_order),predicted))
        source_receipts.append({'fold':fold,'source_artifact_id':b.artifact_id,'source_zip_sha256':b.digest,
                                'A_pairs':len(a_order),'C_pairs':len(c_order),'T_pairs':len(t_order)})
        del head,matrix,packet,c_features,t_features,scored_c,frozen_c
    require([len(ids) for ids,_ in fold_predictions] and len(set().union(*(set(ids) for ids,_ in fold_predictions)))==551,
            'private_order_schema')
    # Open saved controls only after all five head fits and C policy choices.
    allcontrols=reader.strict_json(control_raw);del control_raw
    names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5')
    result_rows=[]
    for fold,(ids,pred) in enumerate(fold_predictions):
        arms={'P5':pred,**{name:{pid:allcontrols[name][pid] for pid in ids} for name in names}}
        values={}
        for name,outputs in arms.items():
            rows=[p5_counts(allgold[pid],outputs[pid]) for pid in ids]
            total=[sum(x[i] for x in rows) for i in range(7)]
            existence=[sum(bool(allgold[pid]['spans']) and bool(outputs[pid]) for pid in ids),
                       sum(not allgold[pid]['spans'] and bool(outputs[pid]) for pid in ids),
                       sum(bool(allgold[pid]['spans']) and not outputs[pid] for pid in ids),
                       sum(not allgold[pid]['spans'] and not outputs[pid] for pid in ids)]
            span,fpr=prior.rates(total)
            values[name]={'counts':total,'pair_counts':existence,'span_f1':span,'token_fpr':fpr}
        result_rows.append({'fold':fold,'pairs':len(ids),'arms':values})
    pooled={}
    for name in ('P5',*names):
        counts=[sum(r['arms'][name]['counts'][i] for r in result_rows) for i in range(7)]
        pair=[sum(r['arms'][name]['pair_counts'][i] for r in result_rows) for i in range(4)]
        span,fpr=prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pair,'span_f1':span,'token_fpr':fpr}
    require(sum(r['pairs'] for r in result_rows)==551 and sum(pooled['P5']['counts'][i] for i in (0,2))==213,
            'C_gate_shape_range')
    require(abs(pooled[names[0]]['span_f1']-.36923076923076925)<1e-12
            and abs(pooled[names[1]]['span_f1']-.36649214659685864)<1e-12,'aggregate_primary_policy_parity')
    differences={name:{'span_f1_delta':pooled['P5']['span_f1']-pooled[name]['span_f1'],
                        'token_fpr_delta':pooled['P5']['token_fpr']-pooled[name]['token_fpr']}
                 for name in names}
    report={'scope':'TRAIN FULL5 adaptive development, no held/VAL','run_id':context['run_id'],'head_sha':context['head_sha'],
            'folds':result_rows,'pooled':pooled,'paired_point_differences':differences,'frozen_C_rank_bins':rank_bins,
            'selected_C_policies':selected_policies,'sources':source_receipts,'tests':tests,
            'method':'twohead binary BCE plus best-IoU MSE; pair-normalized; fixed 400 Adam updates; no T tuning',
            'control_artifact_id':control.artifact_id}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False)
    (PUBLIC/JSON_NAME).write_bytes(raw);(PUBLIC/MD_NAME).write_text('P5 aggregate in Checks.\n',encoding='ascii')
    write_control(context,'complete',6)


def p10_fit(matrix, order, gold):
    import numpy as np
    off=matrix['pair_offsets'];coords=matrix['coordinates'];vec=np.asarray(matrix['vectors']);lab=np.asarray(matrix['labels']);qual=np.asarray(matrix['qualities']);weight=np.asarray(matrix['weights'])
    extra=np.concatenate([p8_grounded(gold[pid],coords[int(off[i]):int(off[i+1])]) for i,pid in enumerate(order)])
    x=np.concatenate([vec,extra],axis=1);w=weight/weight.sum();mean=(x*w[:,None]).sum(axis=0);scale=np.sqrt(((x-mean)**2*w[:,None]).sum(axis=0));scale[scale<1e-12]=1;z=(x-mean)/scale
    diffs=[];weights=[]
    for i in range(len(order)):
        lo,hi=int(off[i]),int(off[i+1]);pos=[j for j in range(lo,hi) if lab[j]>0];neg=[j for j in range(lo,hi) if not lab[j]]
        pos=sorted(pos,key=lambda j:(-qual[j],j))[:4];neg=sorted(neg,key=lambda j:(-vec[j,0],j))[:8]
        n=len(pos)*len(neg)
        for a in pos:
            for b in neg:diffs.append(z[a]-z[b]);weights.append(1/n)
    require(bool(diffs),'A_feature_shape');d=np.asarray(diffs);ww=np.asarray(weights);ww/=ww.sum();coef=np.zeros(x.shape[1]);m=np.zeros_like(coef);v=np.zeros_like(coef)
    for step in range(1,401):
        q=np.exp(-np.logaddexp(0.,d@coef));g=-(d.T@(ww*q))+.001*coef
        m=.9*m+.1*g;v=.999*v+.001*g*g;coef-=.01*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8)
    return mean,scale,coef


def p10_logits(row,vectors,coords,head,probabilities,beta):
    import numpy as np
    require(len(coords)==len(probabilities),'A_coordinate_alignment')
    p=np.clip(np.asarray(probabilities),1e-6,1-1e-6);mean,scale,w=head
    if beta:
        z=(np.concatenate([vectors,p8_grounded(row,coords)],axis=1)-mean)/scale;logit=np.log(p/(1-p))+beta*(z@w)
        return np.exp(-np.logaddexp(0.,-logit)).tolist()
    return list(probabilities)


def p10_choose(rows,features,sources,head):
    import numpy as np
    best=None;cfg=CONFIGS[0];index=0
    for beta in (0.,.25,.5,1.):
        pre=[]
        for row in rows:
            pid=row['pair_id'];vec,coords=features[pid];source=sources[pid];require(coords==source['coordinates'],'A_coordinate_alignment')
            probs=p10_logits(row,vec,coords,head,source['probabilities'],beta)
            # At max1, all threshold policies are exactly the top candidate or empty.
            pred=p5_predict(row,coords,probs,{'threshold':0.,'decoder':cfg})
            if pred:
                bestscore=max(probs[i] for i,co in enumerate(coords) if co==[pred[0]['start'],pred[0]['end']])
            else:bestscore=-1.
            pre.append((bestscore,p5_counts(row,pred),p5_counts(row,[])))
        for threshold in [i/100 for i in range(101)]+[None]:
            total=np.zeros(7,dtype=np.int64)
            for score,one,empty in pre:total+=one if threshold is not None and score>=threshold else empty
            result=[int(v) for v in total];f1,fpr=prior.rates(result);key=(f1,-beta,-fpr,threshold is None,-index)
            if fpr<=.4 and (best is None or key>best[0]):best=(key,beta,threshold,result,index)
            index+=1
    require(best is not None,'W7_no_eligible_saved_policy');return best[1:]


def p10_collect(api, plan, context, check_id):
    require(read_control(context)['phase']=='guarded','single_payload_attempt');tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id);authenticate_sources(api,plan);write_control(context,'collecting',0)
    gb=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gb,'registry/gold-qc.json');require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch');gold={r['pair_id']:r for r in reader.strict_json(raw)['items']};del raw
    require(len(gold)==551,'private_order_schema');cfg=regular_bytes(ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);require(reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9','member_digest_mismatch');configs=reader.strict_json(cfg)['profiles']['frozen-TV0-e6'];pre=[]
    for fold,b in enumerate(prior.committed_bindings()[:5]):
        keys=('vectors','labels','weights','coordinates','pair_offsets','qualities','exact','answer_labels','answer_lengths');matrix=npz_arrays(p4_member(b,'A-inner-matrix.npz'),keys)
        a=row_order(p4_member(b,'A-pair-order.json'));c=row_order(p4_member(b,'own-C/C-row-order.json'));chain=reader.strict_json(p4_member(b,'executed-DAG.json'));t=chain['outer_target_ids'];ct=chain['refit_A']['predict_ids']
        require(a==chain['A_fit_ids'] and c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(ct)==set(c)|set(t) and set(a)|set(c)|set(t)==set(gold),'private_order_schema')
        packet=npz_arrays(p4_member(b,'C-T-unlabelled-design.npz'),('vectors','pair_offsets','coordinates','answer_lengths'));spec=configs[str(fold)];src=spec['emissions_artifact'];art=src['artifact']
        eb=reader.Binding(src['run_id'],src['head_sha'],art['id'],art['name'],art['size_in_bytes'],art['digest'].removeprefix('sha256:'))
        mixed=reader.strict_json(p4_member(eb,spec['emissions_file']));sources={pid:mixed[spec['score_source']][pid] for pid in c};del mixed
        pre.append((a,c,t,ct,matrix,packet,eb,spec,sources))
    chosen=[]
    for a,c,t,ct,matrix,packet,eb,spec,sources in pre:
        head=p10_fit(matrix,a,gold);features=p5_features(packet,ct,c);beta,threshold,cc,index=p10_choose([gold[pid] for pid in c],features,sources,head)
        chosen.append((head,beta,threshold,cc,index))
    # No outer-T outcomes before every own-C choice is frozen.
    control=reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291');controls=reader.strict_json(p4_member(control,'OOF-predictions.json'))
    names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[];selected=[]
    for fold,(a,c,t,ct,matrix,packet,eb,spec,sources) in enumerate(pre):
        head,beta,threshold,cc,index=chosen[fold];features=p5_features(packet,ct,t);mixed=reader.strict_json(p4_member(eb,spec['emissions_file']));src={pid:mixed[spec['score_source']][pid] for pid in t};del mixed
        pred={}
        for pid in t:
            vec,coords=features[pid];item=src[pid];require(coords==item['coordinates'],'A_coordinate_alignment');scores=p10_logits(gold[pid],vec,coords,head,item['probabilities'],beta)
            pred[pid]=p5_predict(gold[pid],coords,scores,{'threshold':threshold,'decoder':CONFIGS[0]})
        arms={'P10':pred,**{name:{pid:controls[name][pid] for pid in t} for name in names}};values={}
        for name,outputs in arms.items():
            arr=[p5_counts(gold[pid],outputs[pid]) for pid in t];total=[sum(x[i] for x in arr) for i in range(7)]
            pair=[sum(bool(gold[pid]['spans']) and bool(outputs[pid]) for pid in t),sum(not gold[pid]['spans'] and bool(outputs[pid]) for pid in t),sum(bool(gold[pid]['spans']) and not outputs[pid] for pid in t),sum(not gold[pid]['spans'] and not outputs[pid] for pid in t)]
            f1,fpr=prior.rates(total);values[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
        folds.append({'fold':fold,'pairs':len(t),'arms':values});selected.append({'fold':fold,'beta':beta,'threshold':threshold,'C_counts':cc,'grid_index':index,'A_pairs':len(a)})
    pooled={}
    for name in ('P10',*names):
        total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)];pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)];f1,fpr=prior.rates(total);pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
    require(sum(x['pairs'] for x in folds)==551 and sum(pooled['P10']['counts'][i] for i in (0,2))==213 and pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143],'aggregate_primary_policy_parity')
    diff={name:{'span_f1_delta':pooled['P10']['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled['P10']['token_fpr']-pooled[name]['token_fpr']} for name in names};report={'scope':'TRAIN FULL5 P10 adaptive development, no held/VAL','run_id':context['run_id'],'head_sha':context['head_sha'],'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':selected,'fits':5,'tests':tests}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw);(PUBLIC/MD_NAME).write_text('P10 FULL5 aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def p9_features(row, vectors, coords):
    import numpy as np
    x=np.concatenate([vectors,p8_grounded(row,coords)],axis=1)
    require(x.ndim==2 and x.shape[1]==24 and len(x)>0,'A_feature_shape')
    return np.concatenate([x.mean(axis=0),x.max(axis=0),[np.log1p(len(x))]])


def p9_fit(matrix, order, gold):
    import numpy as np
    off=matrix['pair_offsets'];vec=matrix['vectors'];coords=matrix['coordinates']
    x=np.asarray([p9_features(gold[pid],vec[int(off[i]):int(off[i+1])],coords[int(off[i]):int(off[i+1])]) for i,pid in enumerate(order)])
    y=np.asarray([float(bool(gold[pid]['spans'])) for pid in order]);mean=x.mean(axis=0);scale=x.std(axis=0);scale[scale<1e-12]=1
    z=np.column_stack([np.ones(len(x)),(x-mean)/scale]);w=np.zeros(z.shape[1]);m=np.zeros_like(w);v=np.zeros_like(w)
    for step in range(1,401):
        p=np.exp(-np.logaddexp(0.,-(z@w)));g=z.T@(p-y)/len(y);g[1:]+=.001*w[1:]
        m=.9*m+.1*g;v=.999*v+.001*g*g;w-=.01*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8)
    return mean,scale,w


def p9_score(row, vectors, coords, head):
    import numpy as np
    mean,scale,w=head;z=(p9_features(row,vectors,coords)-mean)/scale
    return float(np.exp(-np.logaddexp(0.,-(w[0]+z@w[1:]))))


def p9_collect(api, plan, context, check_id):
    import numpy as np
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan);write_control(context,'collecting',0)
    gb=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,
        'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gb,'registry/gold-qc.json');require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch')
    gold={r['pair_id']:r for r in reader.strict_json(raw)['items']};del raw
    require(len(gold)==551,'private_order_schema');bindings=prior.committed_bindings();w8=bindings[5]
    w8names=tuple('folds/'+str(i)+'/'+n for i in range(5) for n in ('C-order.json','original-frozen-policy.json'))
    meta,_=reader.read_bound(w8,w8names);preflight=[]
    for fold,b in enumerate(bindings[:5]):
        akeys=('vectors','labels','weights','coordinates','pair_offsets','qualities','exact','answer_labels','answer_lengths')
        matrix=npz_arrays(p4_member(b,'A-inner-matrix.npz'),akeys);a=row_order(p4_member(b,'A-pair-order.json'))
        members=('own-C/C-row-order.json','own-C/C-answer-gate-and-empty-counts.npz','own-C/calibration/frozen/C-row-order.json','own-C/calibration/frozen/C-counts.npz','own-C/calibration/frozen/C-grid.json')
        v,_=reader.read_bound(b,members);c=row_order(v[members[0]]);require(c==row_order(v[members[2]])==row_order(meta['folds/'+str(fold)+'/C-order.json']),'C_base_order')
        grid=reader.strict_json(v[members[4]]);require(grid==base_grid(),'C_frozen_grid_changed')
        counts=npz_arrays(v[members[3]],('counts',))['counts'];empty=npz_arrays(v[members[1]],('gate','empty'))['empty']
        orig=reader.strict_json(meta['folds/'+str(fold)+'/original-frozen-policy.json']);policy={k:orig[k] for k in ('threshold','decoder')};base=counts[grid.index(policy)];zero=counts[grid.index({**policy,'threshold':0.0})]
        chain=reader.strict_json(p4_member(b,'executed-DAG.json'));t=chain['outer_target_ids'];ct=chain['refit_A']['predict_ids']
        require(a==chain['A_fit_ids'] and c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(ct)==set(c)|set(t) and set(a)|set(c)|set(t)==set(gold),'private_order_schema')
        packet=npz_arrays(p4_member(b,'C-T-unlabelled-design.npz'),('vectors','pair_offsets','coordinates','answer_lengths'))
        preflight.append((a,c,t,ct,matrix,packet,policy,base,zero,empty))
    selected=[]
    for fold,(a,c,t,ct,matrix,packet,policy,base,zero,empty) in enumerate(preflight):
        head=p9_fit(matrix,a,gold);features=p5_features(packet,ct,c);prob=np.asarray([p9_score(gold[pid],*features[pid],head) for pid in c]);best=None
        for threshold in (None,.1,.2,.3,.4,.5,.6,.7,.8,.9):
            mask=np.zeros(len(c),dtype=bool) if threshold is None else ((base[:,0]+base[:,1])==0)&(prob>=threshold)
            totals=[int(x) for x in np.where(mask[:,None],zero,base).sum(axis=0)];f1,fpr=prior.rates(totals)
            key=(f1,threshold is None,-fpr,threshold or 0)
            if fpr<=.4 and (best is None or key>best[0]):best=(key,threshold,totals,int(mask.sum()))
        require(best is not None,'W7_no_eligible_saved_policy');selected.append((head,best[1],best[2],best[3]))
    # All fold C choices precede T computation and controls.
    cfg=regular_bytes(ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);require(reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9','member_digest_mismatch');configs=reader.strict_json(cfg)['profiles']['frozen-TV0-e6']
    control=reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291')
    controls=reader.strict_json(p4_member(control,'OOF-predictions.json'));names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[];policies=[]
    for fold,(a,c,t,ct,matrix,packet,policy,base,zero,empty) in enumerate(preflight):
        head,threshold,cc,forced_c=selected[fold];features=p5_features(packet,ct,t);spec=configs[str(fold)];src=spec['emissions_artifact'];art=src['artifact']
        eb=reader.Binding(src['run_id'],src['head_sha'],art['id'],art['name'],art['size_in_bytes'],art['digest'].removeprefix('sha256:'))
        body=reader.strict_json(p4_member(eb,spec['emissions_file']));scores={pid:body[spec['score_source']][pid] for pid in t};del body
        pred={};forced=0
        for pid in t:
            source=scores[pid];basepred=p5_predict(gold[pid],source['coordinates'],source['probabilities'],policy);expected=controls[names[0]][pid]
            require([(p['start'],p['end']) for p in basepred]==[(p['start'],p['end']) for p in expected],'aggregate_primary_policy_parity')
            take=not basepred and threshold is not None and p9_score(gold[pid],*features[pid],head)>=threshold
            pred[pid]=p5_predict(gold[pid],source['coordinates'],source['probabilities'],{**policy,'threshold':0.0}) if take else basepred;forced+=int(take and bool(pred[pid]))
        arms={'P9':pred,**{name:{pid:controls[name][pid] for pid in t} for name in names}};values={}
        for name,outputs in arms.items():
            arr=[p5_counts(gold[pid],outputs[pid]) for pid in t];total=[sum(x[i] for x in arr) for i in range(7)]
            pair=[sum(bool(gold[pid]['spans']) and bool(outputs[pid]) for pid in t),sum(not gold[pid]['spans'] and bool(outputs[pid]) for pid in t),sum(bool(gold[pid]['spans']) and not outputs[pid] for pid in t),sum(not gold[pid]['spans'] and not outputs[pid] for pid in t)]
            f1,fpr=prior.rates(total);values[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
        folds.append({'fold':fold,'pairs':len(t),'forced_pairs':forced,'arms':values});policies.append({'fold':fold,'threshold':threshold,'C_counts':cc,'C_forced_pairs':forced_c,'A_pairs':len(a)})
    pooled={}
    for name in ('P9',*names):
        total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)];pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)];f1,fpr=prior.rates(total)
        pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
    require(sum(x['pairs'] for x in folds)==551 and sum(pooled['P9']['counts'][i] for i in (0,2))==213 and pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143],'aggregate_primary_policy_parity')
    diff={name:{'span_f1_delta':pooled['P9']['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled['P9']['token_fpr']-pooled[name]['token_fpr']} for name in names}
    report={'scope':'TRAIN FULL5 P9 adaptive development, no held/VAL','run_id':context['run_id'],'head_sha':context['head_sha'],'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':policies,'fits':5,'tests':tests}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw);(PUBLIC/MD_NAME).write_text('P9 FULL5 aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def p8_grounded(row, coords):
    """Deterministic lexical document/candidate relation, no labels or learned resources."""
    import numpy as np
    from difflib import SequenceMatcher
    def tokens(s):return re.findall(r'[^\W_]+',s.lower().replace('ё','е'),flags=re.UNICODE)
    document=row['document_text'];answer=row['model_output'];doc=' '.join(tokens(document))
    ds=set(tokens(document));sentences=[set(tokens(x)) for x in re.split(r'[.!?\n]+',document) if x.strip()]
    nums={x for x in ds if any(c.isdigit() for c in x)};result=[]
    for a,b in coords:
        text=answer[int(a):int(b)+1];t=tokens(text);words={x for x in t if len(x)>=3 and not x.isdigit()}
        exact=sum(w in ds for w in words)/max(1,len(words))
        # Fixed deterministic prefix comparator, not a fitted fuzzy model.
        fuzzy=sum(any(w==d or len(w)>=5 and len(d)>=5 and w[:5]==d[:5] for d in ds) for w in words)/max(1,len(words))
        numbers={x for x in t if any(c.isdigit() for c in x)}
        j=max((len(words & v)/max(1,len(words | v)) for v in sentences),default=0.)
        recall=max((len(words & v)/max(1,len(words)) for v in sentences),default=0.)
        result.append([exact,fuzzy,1-exact,float(bool(numbers)),len(numbers-nums)/max(1,len(numbers)),j,recall,float(bool(t) and ' '.join(t) in doc)])
    return np.asarray(result,dtype=np.float64).reshape(len(coords),8)


def p8_fit(matrix, order, gold):
    import numpy as np
    x=np.asarray(matrix['vectors'],dtype=np.float64);off=matrix['pair_offsets'];coords=matrix['coordinates'];y=np.asarray(matrix['labels'],dtype=float);w=np.asarray(matrix['weights'],dtype=float)
    require(x.shape==(len(y),16) and len(off)==len(order)+1 and len(coords)==len(y),'A_feature_shape')
    extra=np.concatenate([p8_grounded(gold[pid],coords[int(off[i]):int(off[i+1])]) for i,pid in enumerate(order)])
    x=np.concatenate([x,extra],axis=1);w=w/w.sum();mean=(x*w[:,None]).sum(axis=0);scale=np.sqrt(((x-mean)**2*w[:,None]).sum(axis=0));scale[scale<1e-12]=1
    z=(x-mean)/scale;coef=np.zeros(z.shape[1]+1);design=np.column_stack((np.ones(len(z)),z));m=np.zeros_like(coef);v=np.zeros_like(coef)
    for step in range(1,401):
        prob=np.exp(-np.logaddexp(0.,-(design@coef)));grad=design.T@(w*(prob-y));grad[1:]+=.001*coef[1:]
        m=.9*m+.1*grad;v=.999*v+.001*grad*grad;coef-=.01*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8)
    return mean,scale,coef


def p8_score(row, vectors, coords, head):
    import numpy as np
    mean,scale,coef=head;x=np.concatenate([vectors,p8_grounded(row,coords)],axis=1);z=(x-mean)/scale
    return np.exp(-np.logaddexp(0.,-(coef[0]+z@coef[1:]))).tolist()


def p8_choose(rows, scored):
    best=None;cfg=CONFIGS[0]
    for index,threshold in enumerate([i/100 for i in range(101)]+[None]):
        policy={'threshold':threshold,'decoder':cfg};total=[0]*7
        for row in rows:
            coords,scores=scored[row['pair_id']];c=p5_counts(row,p5_predict(row,coords,scores,policy));total=[x+y for x,y in zip(total,c)]
        f1,fpr=prior.rates(total)
        if fpr<=.4:
            key=(f1,-fpr,threshold is None,-index)
            if best is None or key>best[0]:best=(key,policy,total,index)
    require(best is not None,'W7_no_eligible_saved_policy');return best[1:]


def p8_collect(api, plan, context, check_id):
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan);write_control(context,'collecting',0)
    gold_binding=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,
        'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gold_binding,'registry/gold-qc.json');require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch')
    allgold={r['pair_id']:r for r in reader.strict_json(raw)['items']};del raw
    require(len(allgold)==551,'private_order_schema');preflight=[]
    for fold,b in enumerate(prior.committed_bindings()[:5]):
        akeys=('vectors','labels','weights','coordinates','pair_offsets','qualities','exact','answer_labels','answer_lengths')
        matrix=npz_arrays(p4_member(b,'A-inner-matrix.npz'),akeys);a=row_order(p4_member(b,'A-pair-order.json'));c=row_order(p4_member(b,'own-C/C-row-order.json'))
        chain=reader.strict_json(p4_member(b,'executed-DAG.json'));t=chain['outer_target_ids'];ct=chain['refit_A']['predict_ids']
        require(a==chain['A_fit_ids'] and c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(ct)==set(c)|set(t) and set(a)|set(c)|set(t)==set(allgold),'private_order_schema')
        packet=npz_arrays(p4_member(b,'C-T-unlabelled-design.npz'),('vectors','pair_offsets','coordinates','answer_lengths'))
        preflight.append((a,c,t,ct,matrix,packet))
    plans=[]
    for fold,(a,c,t,ct,matrix,packet) in enumerate(preflight):
        head=p8_fit(matrix,a,allgold);features=p5_features(packet,ct,c)
        scored={pid:(coords,p8_score(allgold[pid],vectors,coords,head)) for pid,(vectors,coords) in features.items()}
        policy,counts,index=p8_choose([allgold[pid] for pid in c],scored)
        plans.append((head,policy,counts,index))
    # All five C decisions are frozen before any T outcome is evaluated.
    control=reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,
        'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291')
    controls=reader.strict_json(p4_member(control,'OOF-predictions.json'));names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[];selection=[]
    for fold,(a,c,t,ct,matrix,packet) in enumerate(preflight):
        head,policy,cc,index=plans[fold];features=p5_features(packet,ct,t)
        pred={pid:p5_predict(allgold[pid],coords,p8_score(allgold[pid],vectors,coords,head),policy) for pid,(vectors,coords) in features.items()}
        arms={'P8':pred,**{name:{pid:controls[name][pid] for pid in t} for name in names}};values={}
        for name,outputs in arms.items():
            arr=[p5_counts(allgold[pid],outputs[pid]) for pid in t];total=[sum(x[i] for x in arr) for i in range(7)]
            pair=[sum(bool(allgold[pid]['spans']) and bool(outputs[pid]) for pid in t),sum(not allgold[pid]['spans'] and bool(outputs[pid]) for pid in t),sum(bool(allgold[pid]['spans']) and not outputs[pid] for pid in t),sum(not allgold[pid]['spans'] and not outputs[pid] for pid in t)]
            f1,fpr=prior.rates(total);values[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
        folds.append({'fold':fold,'pairs':len(t),'arms':values});selection.append({'fold':fold,'C_counts':cc,'policy':policy,'index':index,'A_pairs':len(a),'A_candidates':len(matrix['labels'])})
    pooled={}
    for name in ('P8',*names):
        total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)];pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)]
        f1,fpr=prior.rates(total);pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
    require(sum(x['pairs'] for x in folds)==551 and sum(pooled['P8']['counts'][i] for i in (0,2))==213 and pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143],'aggregate_primary_policy_parity')
    diff={name:{'span_f1_delta':pooled['P8']['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled['P8']['token_fpr']-pooled[name]['token_fpr']} for name in names}
    report={'scope':'TRAIN FULL5 P8 adaptive development, no held/VAL','run_id':context['run_id'],'head_sha':context['head_sha'],'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':selection,'fits':5,'tests':tests}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw)
    (PUBLIC/MD_NAME).write_text('P8 FULL5 aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def p7_full_collect(api, plan, context, check_id):
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan);write_control(context,'collecting',0)
    fixed=(None,.8,None,.6,None);bindings=prior.committed_bindings();w8=bindings[5]
    paths=tuple('folds/'+str(i)+'/'+n for i in range(5) for n in ('C-order.json','original-frozen-policy.json'))
    meta,_=reader.read_bound(w8,paths);orders=[];policies=[]
    for fold,b in enumerate(bindings[:5]):
        order=row_order(p4_member(b,'own-C/C-row-order.json'));require(order==row_order(meta['folds/'+str(fold)+'/C-order.json']),'C_base_order')
        chain=reader.strict_json(p4_member(b,'executed-DAG.json'));require(chain['C_calibration_ids']==order,'C_base_order')
        orders.append(chain['outer_target_ids']);o=reader.strict_json(meta['folds/'+str(fold)+'/original-frozen-policy.json'])
        policies.append({k:o[k] for k in ('threshold','decoder')})
    require(len(set().union(*(set(ids) for ids in orders)))==551 and sum(map(len,orders))==551,'private_order_schema')
    # Fixed thresholds and five original policies now precede all T outcome access.
    cfg=regular_bytes(ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024)
    require(reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9','member_digest_mismatch')
    configs=reader.strict_json(cfg)['profiles']['frozen-TV0-e6']
    gb=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,
        'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gb,'registry/gold-qc.json');require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch')
    gold={r['pair_id']:r for r in reader.strict_json(raw)['items']};del raw
    control=reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,
        'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291')
    controls=reader.strict_json(p4_member(control,'OOF-predictions.json'))
    names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[]
    for fold,ids in enumerate(orders):
        spec=configs[str(fold)];src=spec['emissions_artifact'];a=src['artifact']
        eb=reader.Binding(src['run_id'],src['head_sha'],a['id'],a['name'],a['size_in_bytes'],a['digest'].removeprefix('sha256:'))
        body=reader.strict_json(p4_member(eb,spec['emissions_file']));scores={pid:body[spec['score_source']][pid] for pid in ids};del body
        mixed=reader.strict_json(p4_member(bindings[fold],'C-T-gate-probabilities.json'));gate={pid:mixed[pid] for pid in ids};del mixed
        pred={};forced=0
        for pid in ids:
            row=gold[pid];source=scores[pid];baseline=p5_predict(row,source['coordinates'],source['probabilities'],policies[fold])
            expected=controls[names[0]][pid]
            require([(p['start'],p['end']) for p in baseline]==[(p['start'],p['end']) for p in expected],'aggregate_primary_policy_parity')
            take=not baseline and fixed[fold] is not None and gate[pid]>=fixed[fold]
            pred[pid]=p5_predict(row,source['coordinates'],source['probabilities'],{**policies[fold],'threshold':0.0}) if take else baseline
            forced+=int(take and bool(pred[pid]))
        arms={'P7':pred,**{name:{pid:controls[name][pid] for pid in ids} for name in names}};values={}
        for name,outputs in arms.items():
            arr=[p5_counts(gold[pid],outputs[pid]) for pid in ids];total=[sum(x[i] for x in arr) for i in range(7)]
            pair=[sum(bool(gold[pid]['spans']) and bool(outputs[pid]) for pid in ids),sum(not gold[pid]['spans'] and bool(outputs[pid]) for pid in ids),sum(bool(gold[pid]['spans']) and not outputs[pid] for pid in ids),sum(not gold[pid]['spans'] and not outputs[pid] for pid in ids)]
            f1,fpr=prior.rates(total);values[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
        folds.append({'fold':fold,'pairs':len(ids),'gate_threshold':fixed[fold],'forced_pairs':forced,'arms':values})
    pooled={}
    for name in ('P7',*names):
        total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)]
        pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)]
        f1,fpr=prior.rates(total);pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
    require(pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143],'aggregate_primary_policy_parity')
    differences={name:{'span_f1_delta':pooled['P7']['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled['P7']['token_fpr']-pooled[name]['token_fpr']} for name in names}
    report={'scope':'TRAIN FULL5 P7 adaptive development, no held/VAL','run_id':context['run_id'],'head_sha':context['head_sha'],
        'folds':folds,'pooled':pooled,'paired_point_differences':differences,'fits':0,'tests':tests}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw)
    (PUBLIC/MD_NAME).write_text('P7 FULL5 aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def p7_c_collect(api, plan, context, check_id):
    import numpy as np
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan);write_control(context,'collecting',0)
    w8=prior.committed_bindings()[5]
    paths=tuple('folds/'+str(i)+'/'+n for i in range(5) for n in ('C-order.json','original-frozen-policy.json'))
    meta,_=reader.read_bound(w8,paths);folds=[]
    for fold,b in enumerate(prior.committed_bindings()[:5]):
        names=('own-C/C-row-order.json','own-C/C-answer-gate-and-empty-counts.npz',
            'own-C/calibration/frozen/C-row-order.json','own-C/calibration/frozen/C-counts.npz','own-C/calibration/frozen/C-grid.json')
        v,_=reader.read_bound(b,names);order=row_order(v[names[0]])
        require(order==row_order(v[names[2]])==row_order(meta['folds/'+str(fold)+'/C-order.json']),'C_base_order')
        pkt=npz_arrays(v[names[1]],('gate','empty'));gate=pkt['gate'];empty=pkt['empty']
        grid=reader.strict_json(v[names[4]]);require(grid==base_grid(),'C_frozen_grid_changed')
        counts=npz_arrays(v[names[3]],('counts',))['counts'];require(counts.shape==(len(grid),len(order),7),'C_counts_shape')
        orig=reader.strict_json(meta['folds/'+str(fold)+'/original-frozen-policy.json'])
        policy={k:orig[k] for k in ('threshold','decoder')};idx=grid.index(policy)
        zero=grid.index({**policy,'threshold':0.0});base=counts[idx];force=counts[zero]
        require(np.array_equal((base[:,0]+base[:,1])==0, (base==empty).all(axis=1)),'C_empty_policy_counts')
        require(np.all((force[:,0]+force[:,1])<=1),'C_counts_shape')
        rows=[]
        for threshold in (None,.1,.2,.3,.4,.5,.6,.7,.8,.9):
            mask=np.zeros(len(order),dtype=bool) if threshold is None else ((base[:,0]+base[:,1])==0)&(gate>=threshold)
            total=np.where(mask[:,None],force,base).sum(axis=0);total=[int(x) for x in total]
            f1,fpr=prior.rates(total);rows.append({'threshold':threshold,'counts':total,'span_f1':f1,'token_fpr':fpr,'forced_pairs':int(mask.sum())})
        eligible=[v for v in rows if v['token_fpr']<=.4];require(eligible,'W7_no_eligible_saved_policy')
        chosen=max(eligible,key=lambda v:(v['span_f1'],v['threshold'] is None,-v['token_fpr'],v['threshold'] or 0))
        folds.append({'fold':fold,'pairs':len(order),'baseline_policy':policy,'curve':rows,'selected':chosen})
    require(sum(f['pairs'] for f in folds)==551,'C_folds_not_disjoint')
    report={'scope':'C-only P7 forced-emission, no T/VAL/held','run_id':context['run_id'],'head_sha':context['head_sha'],
            'folds':folds,'fits':0,'T_computations':0,'tests':tests}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw)
    (PUBLIC/MD_NAME).write_text('P7 own-C aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def p6b_collect(api, plan, context, check_id):
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan);write_control(context,'collecting',0)
    chosen=[];orders=[]
    for fold,b in enumerate(prior.committed_bindings()[:5]):
        members=('own-C/C-row-order.json','own-C/calibration/frozen/C-row-order.json','own-C/calibration/frozen/C-counts.npz','own-C/calibration/frozen/C-grid.json')
        val,_=reader.read_bound(b,members)
        order=row_order(val[members[0]]);require(order==row_order(val[members[1]]),'C_base_order')
        grid=reader.strict_json(val[members[3]]);require(grid==base_grid(),'C_frozen_grid_changed')
        c=npz_arrays(val[members[2]],('counts',))['counts'];require(c.shape==(len(grid),len(order),7),'C_counts_shape')
        totals=c.sum(axis=1);best=None
        for i,total in enumerate(totals):
            span,fpr=prior.rates(total)
            if fpr<=.4:
                key=(span,-fpr,-i)
                if best is None or key>best[0]:best=(key,i,[int(v) for v in total])
        require(best is not None,'W7_no_eligible_saved_policy')
        chain=reader.strict_json(p4_member(b,'executed-DAG.json'));require(chain['C_calibration_ids']==order,'C_base_order')
        orders.append(chain['outer_target_ids']);chosen.append({'fold':fold,'grid_index':best[1],
            'policy':grid[best[1]],'C_counts':best[2]})
    require(len(set().union(*(set(ids) for ids in orders)))==551 and sum(map(len,orders))==551,'private_order_schema')
    # All policies are frozen before opening T score values or gold.
    raw=regular_bytes(ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024)
    require(reader.sha(raw)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9','member_digest_mismatch')
    configs=reader.strict_json(raw)['profiles']['frozen-TV0-e6']
    gb=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,
        'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gb,'registry/gold-qc.json');require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch')
    gold={r['pair_id']:r for r in reader.strict_json(raw)['items']};del raw
    control=reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,
        'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291')
    controls=reader.strict_json(p4_member(control,'OOF-predictions.json'))
    names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[]
    for fold,ids in enumerate(orders):
        spec=configs[str(fold)];src=spec['emissions_artifact'];a=src['artifact']
        eb=reader.Binding(src['run_id'],src['head_sha'],a['id'],a['name'],a['size_in_bytes'],a['digest'].removeprefix('sha256:'))
        body=reader.strict_json(p4_member(eb,spec['emissions_file']));scores={pid:body[spec['score_source']][pid] for pid in ids};del body
        pred={pid:p5_predict(gold[pid],scores[pid]['coordinates'],scores[pid]['probabilities'],chosen[fold]['policy']) for pid in ids}
        arms={'P6b':pred,**{name:{pid:controls[name][pid] for pid in ids} for name in names}}
        values={}
        for name,outputs in arms.items():
            arr=[p5_counts(gold[pid],outputs[pid]) for pid in ids];total=[sum(x[i] for x in arr) for i in range(7)]
            pairs=[sum(bool(gold[pid]['spans']) and bool(outputs[pid]) for pid in ids),sum(not gold[pid]['spans'] and bool(outputs[pid]) for pid in ids),sum(bool(gold[pid]['spans']) and not outputs[pid] for pid in ids),sum(not gold[pid]['spans'] and not outputs[pid] for pid in ids)]
            f1,fpr=prior.rates(total);values[name]={'counts':total,'pair_counts':pairs,'span_f1':f1,'token_fpr':fpr}
        folds.append({'fold':fold,'pairs':len(ids),'arms':values})
    pooled={}
    for name in ('P6b',*names):
        total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)]
        pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)]
        f1,fpr=prior.rates(total);pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
    require(pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143],'aggregate_primary_policy_parity')
    differences={name:{'span_f1_delta':pooled['P6b']['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled['P6b']['token_fpr']-pooled[name]['token_fpr']} for name in names}
    report={'scope':'TRAIN FULL5 adaptive development P6b, no held/VAL','run_id':context['run_id'],'head_sha':context['head_sha'],
        'folds':folds,'pooled':pooled,'paired_point_differences':differences,'selected_C_policies':chosen,'fits':0,'tests':tests}
    raw=canonical(report);PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw)
    (PUBLIC/MD_NAME).write_text('P6b aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def p6_matched(row,pred):
    used=set()
    for span in pred:
        options=[(p4_iou((span['start'],span['end']),(g['start'],g['end'])),-i,i)
                 for i,g in enumerate(row['spans']) if i not in used]
        if options:
            q,_,i=max(options)
            if q>=.5:used.add(i)
    return used


def p6_frontier(counts):
    """Exact TP vs token-FP Pareto frontier, ties prefer fewer span FP."""
    best={}
    for i, c in enumerate(counts):
        cost=int(c[4]); v=(int(c[0]),-int(c[1]),i)
        if cost not in best or v[:2]>best[cost][:2]:best[cost]=v
    out=[];maxtp=-1
    for cost,v in sorted(best.items()):
        if v[0]>maxtp:out.append((cost,v[0],-v[1],(v[2],)));maxtp=v[0]
    return out


def p6_global_frontier(fold_counts, budget):
    states=[(0,0,0,())]
    for counts in fold_counts:
        front=p6_frontier(counts);best={}
        for cost,tp,fp,inds in states:
            for c,t,f,i in front:
                price=cost+c
                if price>budget:continue
                key=(tp+t,-(fp+f));old=best.get(price)
                if old is None or key>old[:2]:best[price]=(key[0],key[1],inds+i)
        states=[];maxtp=-1
        for price,(tp,negfp,inds) in sorted(best.items()):
            if tp>maxtp:states.append((price,tp,-negfp,inds));maxtp=tp
    require(bool(states),'W7_no_eligible_saved_policy')
    return max(states,key=lambda x:(x[1],-x[0],-x[2]))


def p6_collect(api, plan, context, check_id):
    import numpy as np
    require(read_control(context)['phase']=='guarded','single_payload_attempt')
    tests=reader.strict_json(regular_bytes(TEST_RECEIPT,4096));check_schema(tests,PUBLIC_SCHEMA['tests'])
    check_run_context(api,context);verify_probe(api.request('GET','check-runs/'+str(check_id)),context,check_id)
    authenticate_sources(api,plan)
    cfg=regular_bytes(ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024)
    require(reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9','member_digest_mismatch')
    configs=reader.strict_json(cfg)['profiles']['frozen-TV0-e6']
    gb=reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,
        'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=p4_member(gb,'registry/gold-qc.json')
    require(reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','member_digest_mismatch')
    gold=reader.strict_json(raw);del raw
    bindings=prior.committed_bindings();w8=bindings[5]
    required=tuple('folds/'+str(i)+'/'+name for i in range(5) for name in ('C-order.json','original-frozen-policy.json'))
    w8_values,_=reader.read_bound(w8,required)
    rows=[];feature_groups={'gold_best_scored':[],'false_leader_positive':[],'clean_leader':[]}
    all_grids=[];totals_list=[];forbidden_ids=set();source_receipts=[]
    write_control(context,'collecting',0)
    for fold,b in enumerate(bindings[:5]):
        required=('own-C/C-row-order.json','own-C/calibration/frozen/C-row-order.json',
                  'own-C/calibration/frozen/C-counts.npz','own-C/calibration/frozen/C-grid.json')
        values,_=reader.read_bound(b,required)
        order=row_order(values[required[0]]);require(order==row_order(values[required[1]])
            and order==row_order(w8_values['folds/'+str(fold)+'/C-order.json']),'C_base_order')
        grid=reader.strict_json(values[required[3]]);require(grid==base_grid(),'C_frozen_grid_changed')
        counts=npz_arrays(values[required[2]],('counts',))['counts']
        require(counts.shape==(len(grid),len(order),7),'C_counts_shape')
        totals=counts.sum(axis=1);all_grids.append(grid);totals_list.append(totals)
        original=reader.strict_json(w8_values['folds/'+str(fold)+'/original-frozen-policy.json'])
        policy={k:original[k] for k in ('threshold','decoder')};base_index=grid.index(policy)
        spec=configs[str(fold)];src=spec['emissions_artifact'];a=src['artifact']
        eb=reader.Binding(src['run_id'],src['head_sha'],a['id'],a['name'],a['size_in_bytes'],a['digest'].removeprefix('sha256:'))
        member=p4_member(eb,spec['emissions_file']);member_sha=reader.sha(member)
        body=reader.strict_json(member);del member
        emissions=body[spec['score_source']];forbidden_ids.update(pid for pid in emissions if pid not in set(order))
        filtered=p4_filter_c(gold['items'],emissions,order);del emissions,body
        chain=reader.strict_json(p4_member(b,'executed-DAG.json'))
        require(order==chain['C_calibration_ids'],'C_base_order')
        ct=chain['refit_A']['predict_ids'];del chain
        matrix=npz_arrays(p4_member(b,'C-T-unlabelled-design.npz'),('vectors','pair_offsets','coordinates','answer_lengths'))
        features=p5_features(matrix,ct,order);del matrix,ct
        stage=Counter();observed=[0]*7;remove_abstain=[0]*7;remove_b=[0]*7
        for pid in order:
            row,source=p4_c_row(filtered,order,pid);coords=source['coordinates'];prob=source['probabilities']
            vectors,feature_coords=features[pid];require(coords==feature_coords,'A_coordinate_alignment')
            predicted=p5_predict(row,coords,prob,policy);base=p5_counts(row,predicted)
            if tuple(base)!=tuple(int(x) for x in counts[base_index][order.index(pid)]):fail('W7_selector_totals')
            observed=[a+b for a,b in zip(observed,base)]
            zero={**policy,'threshold':0.0};released=p5_predict(row,coords,prob,zero)
            rc=p5_counts(row,released);remove_abstain=[a+b for a,b in zip(remove_abstain,rc)]
            matched=p6_matched(row,predicted)
            capcfg={**policy['decoder'],'max_spans':None};unlimited=p5_predict(row,coords,prob,{**policy,'decoder':capcfg})
            unlimited_matched=p6_matched(row,unlimited)
            ranked=sorted(range(len(coords)),key=lambda i:(-prob[i],coords[i][0],coords[i][1]))
            pair_b=False
            for j,g in enumerate(row['spans']):
                qs=[p4_iou(tuple(c),(g['start'],g['end'])) for c in coords]
                good=[i for i,q in enumerate(qs) if q>=.5]
                if good:
                    best=min(good,key=lambda i:(-prob[i],coords[i][0],coords[i][1]))
                    feature_groups['gold_best_scored'].append(vectors[best])
                if j in matched:continue
                if not predicted:category='a_empty'
                elif not good:category='e_unrepresentable'
                elif not any(prob[i]>=policy['threshold'] for i in good):category='b_threshold'
                elif len(row['spans'])>=2 and j in unlimited_matched:category='c_cap_removal_recovers'
                elif predicted and p4_iou((predicted[0]['start'],predicted[0]['end']),(g['start'],g['end']))<.5:category='d_false_leader_or_competition'
                else:category='other_overlap_or_nms'
                stage[category]+=1;pair_b |= category=='b_threshold'
            if ranked:
                lead=ranked[0]
                if not row['spans']:feature_groups['clean_leader'].append(vectors[lead])
                elif all(p4_iou(tuple(coords[lead]),(g['start'],g['end']))<.5 for g in row['spans']):
                    feature_groups['false_leader_positive'].append(vectors[lead])
            candidate=rc if pair_b else base
            remove_b=[a+b for a,b in zip(remove_b,candidate)]
        require(observed==[int(x) for x in totals[base_index]] and sum(stage.values())==observed[2], 'W7_selector_totals')
        rows.append({'fold':fold,'pairs':len(order),'baseline':observed,'stages':dict(stage),
                     'remove_abstain_all_pairs':remove_abstain,'remove_threshold_on_b_pairs_oracle_scope':remove_b,
                     'baseline_policy':policy})
        source_receipts.append({'fold':fold,'C_pairs':len(order),'T_emission_records_dropped':filtered['emission_records_dropped'],
                                'gold_non_C_dropped':filtered['gold_records_dropped'],'emissions_sha256':member_sha})
        del features,filtered,values
    require([r['baseline'][:3] for r in rows]==[[10,22,25],[12,13,39],[12,22,29],[14,16,34],[20,20,18]],'W7_selector_totals')
    pool={k:[sum(r[k][i] for r in rows) for i in range(7)] for k in ('baseline','remove_abstain_all_pairs','remove_threshold_on_b_pairs_oracle_scope')}
    stages={k:sum(r['stages'].get(k,0) for r in rows) for k in ('a_empty','b_threshold','c_cap_removal_recovers','d_false_leader_or_competition','e_unrepresentable','other_overlap_or_nms')}
    require(sum(stages.values())==145,'W7_selector_totals')
    token_neg=pool['baseline'][4]+pool['baseline'][6];choice=p6_global_frontier(totals_list,token_neg*40//100)
    feat={}
    for name,items in feature_groups.items():
        data=np.asarray(items,dtype=float);require(data.ndim==2 and data.shape[1]==16,'A_feature_shape')
        feat[name]={'n':len(data),'features':{key:[round(float(data[:,j].mean()),6),round(float(np.median(data[:,j])),6),round(float(data[:,j].std()),6)] for j,key in enumerate(FEATURES)}}
    policies=[{'fold':i,'index':idx,'policy':all_grids[i][idx],'counts':[int(x) for x in totals_list[i][idx]]} for i,idx in enumerate(choice[3])]
    report={'scope':'C-only dev, NOT outer OOF','run_id':context['run_id'],'head_sha':context['head_sha'],
            'folds':rows,'pooled_counts':pool,'pooled_stages':stages,'features':feat,
            'max_TP_saved_grid_budget':{'TP':choice[1],'span_FP':choice[2],'token_FP':choice[0],
                                        'token_neg':token_neg,'tokenFPR':choice[0]/token_neg,'policies':policies,
                                        'selection_scope':'global pooled own-C exploratory upper bound; not preregistered T policy'},
            'journal':source_receipts,'tests':tests,'fits':0,'T_computations':0}
    raw=canonical(report);require(all(canonical(pid) not in raw for pid in forbidden_ids),'aggregate_schema_keys')
    PUBLIC.mkdir(parents=True,exist_ok=False);(PUBLIC/JSON_NAME).write_bytes(raw)
    (PUBLIC/MD_NAME).write_text('P6 C-only aggregate in Checks.\n',encoding='ascii');write_control(context,'complete',6)


def collect(api, plan, context, check_id):
    from importlib.metadata import version
    require(all(version(k) == v for k, v in PROTOCOL['numerical_pins'].items()), 'numerical_dependency_pin')
    require(read_control(context)['phase'] == 'guarded', 'single_payload_attempt')
    tests = reader.strict_json(regular_bytes(TEST_RECEIPT, 4096))
    check_schema(tests, PUBLIC_SCHEMA['tests'])
    require(tests['collected'] == tests['passed'] + tests['xfails']
            and tests['passed'] == sum(tests['groups'].values()), 'test_receipt_required')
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
        P2A_ROWS.clear()
        one = make_report(analyze_campaign(w7, w8), sources, context, tests)
        first_rows = deepcopy(P2A_ROWS)
        P2A_ROWS.clear()
        two = make_report(analyze_campaign(w7, w8), sources, context, tests)
        second_rows = deepcopy(P2A_ROWS)
        P2A_ROWS.clear()
        raw = encode(one, context)
        require(raw == encode(two, context) and first_rows == second_rows, 'nondeterministic_genuine_output')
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
    if first_rows:
        (PUBLIC / 'p2a-decoder-sweep.json').write_bytes(canonical(first_rows))
    write_control(context, 'complete', 6)


def compact_metadata(context):
    check_schema(context, DIAGNOSTIC_CONTEXT_SCHEMA)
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


def api_probe(api, context, *, output_path=None):
    """Only minimal context precedes POST; no plan, history or source guard."""
    created = api.request('POST', 'check-runs', probe_request(context))
    check_id = created.get('id')
    require(type(check_id) is int and 0 < check_id <= 10**15, 'probe_numeric_id')
    output_path = os.environ['GITHUB_OUTPUT'] if output_path is None else output_path
    with open(output_path, 'a', encoding='ascii') as output:
        output.write('check_run_id=' + str(check_id) + '\n')
    import time
    for attempt in range(6):
        try:
            actual = api.request('GET', 'check-runs/' + str(check_id))
            break
        except APIError as error:
            if getattr(error, 'status', None) != 404 or attempt == 5: raise
            time.sleep(1)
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


def failure_request(context, status, verified, api_status=None, failure=None):
    require(status in STOP_STATES and type(verified) is int and 0 <= verified <= 6, 'failure_fixed_enum')
    require(api_status is None or type(api_status) is int and 100 <= api_status <= 599, 'failure_api_status')
    if failure is None:
        error = APIError(api_status) if api_status is not None else reader.ProtocolError('no_complete_measurement')
        failure = failure_value('api-publish', error, context)
    validate_failure(failure, context)
    summary = {'phase': failure['phase'], 'status': status, **compact_metadata(context),
               'verified_artifacts': verified,
               'code': failure['code'], 'api_status': failure['api_status']}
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
    """Failure publication never re-enters a guard that may have just failed."""
    actual = api.request('GET', 'check-runs/' + str(check_id))
    require(actual.get('id') == check_id and actual.get('name') == PROBE_NAME
            and actual.get('head_sha') == context['head_sha']
            and actual.get('external_id') == f"p1a3-ac-{context['run_id']}-1"
            and actual.get('app', {}).get('slug') == 'github-actions', 'publish_probe_binding')
    verified, control = 0, None
    try:
        candidate = reader.strict_json(regular_bytes(CONTROL, 4096))
        check_schema(candidate['context'], S_CONTEXT)
        require(diagnostic_context(candidate['context']) == diagnostic_context(context), 'control_binding')
        control = read_control(candidate['context'])
        verified = control['verified_artifacts']
    except (OSError, KeyError, reader.ProtocolError):
        pass
    failure = read_stage_failure(context)
    if outcome != 'success' or probe_outcome != 'success' or control is None or control['phase'] != 'complete' or failure:
        if failure is None:
            phase = fallback_failed_phase(probe_outcome)
            failure = failure_value(phase, reader.ProtocolError('no_complete_measurement'), context)
        status = {'api-probe': 'PROBE_FAILED', 'guard': 'GUARD_FAILED', 'tests': 'TESTS_FAILED',
                  'verify': 'SCHEMA_FAILED', 'collect': 'ANALYSIS_FAILED',
                  'dependencies': 'TESTS_FAILED', 'api-publish': 'PUBLISH_FAILED'}[failure['phase']]
        api.request('PATCH', 'check-runs/' + str(check_id), failure_request(context, status, verified, failure=failure))
        return False
    try:
        _, full_context = runner_context()
        require(diagnostic_context(full_context) == diagnostic_context(context), 'publish_current_context')
        check_run_context(api, full_context, check_id=check_id)
        raw = regular_bytes(PUBLIC / JSON_NAME, MAX_RAW)
        report = reader.strict_json(raw)
        require(encode(report, full_context) == raw
                and regular_bytes(PUBLIC / MD_NAME, 128 * 1024) == render_markdown(report), 'public_files_not_guarded')
        for i, body in enumerate(transport_requests(report), 1):
            api.request('PATCH', 'check-runs/' + str(check_id), body) if i == 1 else api.request('POST', 'check-runs', body)
        rows_path = PUBLIC / 'p2a-decoder-sweep.json'
        if os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:') and rows_path.exists():
            rows = regular_bytes(rows_path, 48 * 1024)
            api.request('POST', 'check-runs', {'head_sha': context['head_sha'], 'name': 'P2A C-only decoder table',
                'external_id': f"p2a-table-{context['run_id']}", 'status': 'completed', 'conclusion': 'neutral',
                'output': {'title': 'P2A C-only dev, NOT P2b result', 'summary': reader.sha(rows),
                           'text': rows.decode('ascii')}})
    except Exception as error:
        failure = record_stage_failure('api-publish', error, context)
        api.request('PATCH', 'check-runs/' + str(check_id),
                    failure_request(context, 'PUBLISH_FAILED', verified, failure=failure))
        return False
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
            self.xfails = set()
        def pytest_collection_finish(self, session):
            self.collected = len(session.items)
        def pytest_deselected(self, items):
            self.bad = True
        def pytest_runtest_logreport(self, report):
            if report.skipped or hasattr(report, 'wasxfail'):
                allowed = {f'tests/test_v7_ac_saved_evidence.py::test_p1a3_r3_full_authored_guard_collect_publish_reconstruct_rehearsal[{i}]' for i in (1, 2, 3)}
                if (os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:') and report.skipped
                        and hasattr(report, 'wasxfail') and report.nodeid in allowed
                        and 'EXPECTED_PRE_PUBLICATION_ASSERTION_ON_PUBLISHED_TREE' in report.wasxfail):
                    self.xfails.add(report.nodeid)
                else:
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
    require(result == 0 and not plugin.bad and plugin.passed + len(plugin.xfails) == plugin.collected
            and (len(plugin.xfails) == 3 if os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:') else not plugin.xfails),
            'complete_authored_suite_required')
    result = {'collected': plugin.collected, 'passed': plugin.passed, 'groups': dict(plugin.groups),
              'skips': 0, 'xfails': len(plugin.xfails), 'deselected': 0}
    check_schema(result, PUBLIC_SCHEMA['tests'])
    TEST_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    TEST_RECEIPT.write_bytes(canonical(result))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True,
                        choices=('verify', 'tests', 'dependencies', 'guard', 'api-probe', 'run', 'api-publish'))
    args = parser.parse_args(argv)
    context = None
    try:
        if args.stage == 'verify':
            validate_plan()
            source_guard()
            print('P1A3_OFFLINE_GUARDS_OK')
            return 0
        if args.stage == 'tests':
            print(str(canonical(run_tests()), 'ascii'))
            return 0
        if args.stage == 'dependencies':
            install_dependencies()
            print('P1A3_LOCKED_REQUIREMENTS_OK')
            return 0
        # Probe and failure publisher must not depend on plan/parent/file pins.
        context = minimal_probe_context()
        api = API(os.environ.get('GH_TOKEN', ''))
        if args.stage == 'api-probe':
            api_probe(api, context)
        elif args.stage == 'api-publish':
            if os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:') and reader.strict_json(regular_bytes(ROOT / 'data/p2_ac_evidence_plan.json', 256*1024)).get('wave_id') in ('P4-final','P5','P6','P6b','P7C','P7T','P8','P9','P10') and os.environ.get('P1A3_COLLECT_OUTCOME') == 'success':
                return 0 if p4_publish(api, context, check_id_from_env()) else 1
            complete = api_publish(api, context, check_id_from_env(), os.environ.get('P1A3_COLLECT_OUTCOME'),
                                   os.environ.get('P1A3_PROBE_OUTCOME'))
            print('P1A3_STAGE_OK' if complete else 'P1A3_NO_COMPLETE_MEASUREMENT')
            return 0 if complete else 1
        else:
            plan, context = runner_context()
            if args.stage == 'guard':
                online_guard(api, plan, context)
            else:
                try:
                    if plan.get('wave_id') == 'P10':
                        p10_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P9':
                        p9_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P8':
                        p8_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P7T':
                        p7_full_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P7C':
                        p7_c_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P6b':
                        p6b_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P6':
                        p6_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P5':
                        p5_collect(api, plan, context, check_id_from_env())
                    elif plan.get('wave_id') == 'P4-final':
                        p4_collect(api, plan, context, check_id_from_env())
                    else:
                        collect(api, plan, context, check_id_from_env())
                except reader.AccessBlocked as blocked:
                    # This is the reader's fixed transport enum, not arbitrary
                    # exception text. It must still pass the fixed code guard.
                    raise collector_transport_error(blocked) from None
        print('P1A3_STAGE_OK')
        return 0
    except Exception as error:
        phase = 'collect' if args.stage == 'run' else args.stage
        if context is None:
            try:
                context = actions_identity(os.environ, str(git_bytes('rev-parse', 'HEAD').strip(), 'ascii'))
            except Exception:
                context = None
        failure = failure_value(phase, error, context) if context is not None else None
        if failure is not None:
            try:
                record_stage_failure(phase, error, context)
            except Exception:
                pass
        status = failure['api_status'] if failure else None
        if args.stage == 'api-probe' and os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='ascii') as output:
                output.write('api_status=' + (str(status) if type(status) is int else 'none') + '\n')
        print(str(canonical({'phase': phase, 'status': 'STOPPED', 'api_status': status,
                             'code': failure['code'] if failure else 'internal_stage_error'}), 'ascii'))
        return 1


def actions_identity(env, head):
    """Pure minimal genuine-Actions identity validator; no plan/sentinel IO."""
    require(env.get('GITHUB_ACTIONS') == 'true' and env.get('GITHUB_EVENT_NAME') == 'workflow_dispatch'
            and env.get('GITHUB_REPOSITORY') == REPOSITORY and env.get('GITHUB_REF') == 'refs/heads/' + BRANCH
            and env.get('GITHUB_REF_NAME') == BRANCH and env.get('GITHUB_RUN_ATTEMPT') == '1', 'actions_context')
    require(re.fullmatch(r'[1-9][0-9]{0,14}', env.get('GITHUB_RUN_ID', '')) is not None, 'actions_run_id')
    require(type(head) is str and re.fullmatch(r'[0-9a-f]{40}', head) is not None
            and head == env.get('GITHUB_SHA'), 'runner_commit_binding')
    return {'run_id': int(env['GITHUB_RUN_ID']), 'head_sha': head, 'plan_sha256': None,
            'branch': BRANCH, 'workflow': WORKFLOW, 'attempt': 1}


def probe_context_values(env, head, token):
    context = actions_identity(env, head)
    API(token)  # Constructor validates header-safe token format, no network IO.
    return context


def minimal_probe_context():
    return probe_context_values(os.environ, str(git_bytes('rev-parse', 'HEAD').strip(), 'ascii'),
                                os.environ.get('GH_TOKEN', ''))


def diagnostic_context(context):
    check_schema(context, DIAGNOSTIC_CONTEXT_SCHEMA)
    return {**context, 'plan_sha256': None}


def check_id_from_env():
    raw = os.environ.get('P1A3_CHECK_RUN_ID', '')
    require(re.fullmatch(r'[1-9][0-9]{0,14}', raw) is not None, 'check_id_required')
    return int(raw)


def require_base_history(root=ROOT):
    # Diagnose missing pinned base before attempting to read a registration.
    try:
        git_bytes('cat-file', '-e', BASE + '^{commit}', root=root)
    except reader.ProtocolError:
        fail('base_commit_unavailable')
    p2 = os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:')
    registration = reader.strict_json(regular_bytes(Path(root) / 'data/p2_ac_evidence_plan.json', 256 * 1024)) if p2 else None
    parent = registration['runner_parent'] if p2 else RUNNER_PARENT
    scientific_reference = registration['scientific_reference'] if p2 else SCIENTIFIC_REFERENCE
    expected_sha = registration['collector_reference_sha256'] if p2 else R_COLLECTOR_SHA256
    try:
        git_bytes('cat-file', '-e', parent + '^{commit}', root=root)
        git_bytes('cat-file', '-e', scientific_reference + '^{commit}', root=root)
        reference = git_bytes('show', scientific_reference + ':tools/v7_ac_collect.py', root=root)
        raw = git_bytes('show', BASE + ':' + WORKFLOW, root=root)
    except reader.ProtocolError:
        fail('base_commit_unavailable')
    require(reader.sha(reference) == expected_sha, 'scientific_reference_pin')
    require(len(raw) == 30437 and reader.sha(raw) == BASE_CI_SHA, 'base_ci_pin')


def scientific_snapshot(raw):
    result = {}
    seen = []
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef) and node.name in SCIENTIFIC_FUNCTIONS:
            key = 'function:' + node.name
            seen.append(key)
            result[key] = ast.dump(node, include_attributes=False)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in SCIENTIFIC_VARIABLES:
                    key = 'constant:' + target.id
                    seen.append(key)
                    result[key] = ast.dump(node, include_attributes=False)
    require(len(seen) == len(set(seen)) and len(seen) == len(SCIENTIFIC_FUNCTIONS) + len(SCIENTIFIC_VARIABLES),
            'scientific_node_set_changed')
    return result


def scientific_guard(reference=None, current=None, *, root=ROOT):
    p2 = os.environ.get('P1A3_DISPATCH', '').startswith('p2-ac:')
    registration = reader.strict_json(regular_bytes(Path(root) / 'data/p2_ac_evidence_plan.json', 256 * 1024)) if p2 else None
    ref_commit = registration['scientific_reference'] if p2 else SCIENTIFIC_REFERENCE
    ref_sha = registration['collector_reference_sha256'] if p2 else R_COLLECTOR_SHA256
    ast_sha = registration['scientific_ast_sha256'] if p2 else SCIENTIFIC_AST_SHA256
    reference = git_bytes('show', ref_commit + ':tools/v7_ac_collect.py', root=root) if reference is None else reference
    current = (Path(root) / 'tools/v7_ac_collect.py').read_bytes() if current is None else current
    require(reader.sha(reference) == ref_sha, 'scientific_reference_pin')
    golden = scientific_snapshot(reference)
    require(reader.sha(canonical(golden)) == ast_sha
            and scientific_snapshot(current) == golden, 'scientific_ast_changed')
    require(prior.digest(PUBLIC_SCHEMA) == (registration['aggregate_schema_sha256'] if p2 else AGGREGATE_SCHEMA_SHA256), 'scientific_schema_changed')
    return True


def legacy_steps_executed(job):
    return any(s.get('status') == 'in_progress' or
               s.get('status') == 'completed' and s.get('conclusion') != 'skipped'
               for s in job.get('steps', []))


def inspect_siblings(partition, context):
    """Active-only verifier over authenticated types, never historical jobs."""
    jobs = partition['yaml_jobs']
    expected = set(expected_old_jobs()) | {JOB}
    names = [j['name'] for j in jobs]
    require(len(names) == len(set(names)) and set(names) <= expected, 'sibling_job_set_mismatch')
    for j in jobs:
        require(j['run_id'] == context['run_id'], 'sibling_run_binding')
        if j['name'] != JOB:
            require(j['steps'] == [] and j['runner_id'] is None and j['runner_name'] is None
                    and j.get('conclusion') in (None, 'skipped'), 'legacy_job_executed')
    if set(names) != expected:
        return False
    own = next(j for j in jobs if j['name'] == JOB)
    require(own.get('conclusion') is None and own.get('status') in ACTIVE_JOB_STATUSES
            and type(own['runner_id']) is int and own['runner_id'] > 0, 'only_collector_may_execute')
    checks = partition['checks']
    require(len(checks) <= 1 and all(c['status'] == 'in_progress' and c['conclusion'] is None for c in checks),
            'sibling_job_set_mismatch')
    return own['status'] == 'in_progress' and len(checks) == 1 and all(
        j['name'] == JOB or j['status'] == 'completed' and j['conclusion'] == 'skipped' for j in jobs)


def await_sibling_quiescence(api, context, *, check_id=None, probe_context=None, clock=None, pause=None):
    import time
    check_id = check_id_from_env() if check_id is None else check_id
    clock, pause = clock or time.monotonic, pause or time.sleep
    deadline = clock() + 90
    for _ in range(91):
        remaining = deadline - clock()
        if remaining <= 0:
            break
        packet = api.request('GET', 'actions/runs/' + str(context['run_id']) + '/jobs?filter=latest&per_page=100',
                             timeout=min(10, remaining))
        jobs = packet['jobs']
        remaining = deadline - clock()
        if remaining <= 0:
            break
        partition = typed_jobs_partition(api, jobs, context, phase='probe', check_id=check_id,
                                         probe_context=probe_context, timeout=min(10, remaining))
        ready = inspect_siblings(partition, context)
        total = len(partition['yaml_jobs']) + len(partition['rest_records'])
        require(type(packet.get('total_count')) is int and total <= packet['total_count'] <= 100,
                'sibling_jobs_schema')
        if ready and packet['total_count'] == total and clock() <= deadline:
            return partition
        remaining = deadline - clock()
        if remaining > 0:
            pause(min(1, remaining))
    fail('sibling_jobs_not_quiescent')


def verify_pre_payload_attempt(api, exception):
    """Dedicated terminal verifier: no active-only sibling audit is used."""
    require(exception in PRE_PAYLOAD_ATTEMPTS, 'plan_pre_payload_exception')
    pinned_run = exception['run']
    run_path = 'actions/runs/' + str(pinned_run['id'])
    run = api.request('GET', run_path)
    jobs = pages(api, run_path + '/jobs?filter=all', 'jobs', 100)
    checks = pages(api, 'commits/' + pinned_run['head_sha'] + '/check-runs?filter=all', 'check_runs', 100)
    artifacts = pages(api, run_path + '/artifacts', 'artifacts', 100)
    context = historical_context(pinned_run)
    require(all(run.get(k) == v for k, v in pinned_run.items()), 'historical_run_binding')
    try:
        partition = typed_jobs_partition(api, jobs, context, phase='terminal', check_id=exception['custom_check_id'])
    except APIError:
        raise
    except reader.ProtocolError:
        fail('prior_collector_job_exists')
    yaml_jobs = partition['yaml_jobs']
    require(len(yaml_jobs) == 13 and {j['name'] for j in yaml_jobs} == set(expected_old_jobs()) | {JOB}
            and len(partition['rest_records']) == exception['custom_checks'], 'historical_yaml_job_set')
    own = next(j for j in yaml_jobs if j['name'] == JOB)
    require(all(own.get(k) == v for k, v in exception['job'].items())
            and type(own['runner_id']) is int and own['runner_id'] > 0, 'historical_collector_binding')
    for j in yaml_jobs:
        if j['name'] != JOB:
            require(j['status'] == 'completed' and j['conclusion'] == 'skipped'
                    and j['steps'] == [] and j['runner_id'] is None and j['runner_name'] is None,
                    'prior_collector_job_exists')
    require([{k: step.get(k) for k in ('name', 'status', 'conclusion')}
             for step in own['steps']] == exception['step_sequence'], 'prior_collector_job_exists')
    for spec in exception['steps'].values():
        require(any(s['name'] == spec['name'] and s['status'] == 'completed' and s['conclusion'] == spec['conclusion']
                    for s in own['steps']), 'prior_collector_job_exists')
    custom = [c for c in checks if type(c.get('external_id')) is str and c['external_id'].startswith('p1a3-ac-')]
    require(len(custom) == exception['custom_checks']
            and {c['id'] for c in custom} == {c['id'] for c in partition['checks']}, 'prior_collector_job_exists')
    if custom:
        check = partition['checks'][0]
        require(check['id'] == exception['custom_check_id']
                and reader.strict_json(check['output']['summary']) == exception['failure_summary'],
                'prior_collector_job_exists')
        # Both list and individual endpoints must agree on the whole bounded
        # diagnostic identity/output; no successful or partial payload is valid.
        for c in custom:
            require(all(c.get(k) == check.get(k) for k in
                        ('id', 'head_sha', 'external_id', 'name', 'status', 'conclusion'))
                    and c.get('app', {}).get('slug') == 'github-actions'
                    and all(c.get('output', {}).get(k) == check['output'].get(k)
                            for k in ('title', 'summary', 'text', 'annotations_count')),
                    'prior_collector_job_exists')
    require(not artifacts, 'prior_collector_job_exists')
    return partition


def audit_dispatch_history(api, plan, context):
    exceptions = plan['pre_payload_infrastructure_attempts']
    require(exceptions == PRE_PAYLOAD_ATTEMPTS, 'plan_pre_payload_exception')
    excluded = {e['run']['id'] for e in exceptions}
    require(context['run_id'] not in excluded, 'prior_collector_job_exists')
    for exception in exceptions:
        verify_pre_payload_attempt(api, exception)
    runs = pages(api, DISPATCH_HISTORY_PATH, 'workflow_runs', 1000)
    ids = [r.get('id') for r in runs]
    require(len(ids) == len(set(ids)) and ids.count(context['run_id']) == 1
            and all(ids.count(old) == 1 for old in excluded), 'history_current_run')
    p2 = 'p2_history' in plan
    registered_history = plan['p2_history'] if p2 else []
    registered_ids = {entry['run_id'] for entry in registered_history}
    if p2:
        require(len(registered_history) == (21 if plan.get('wave_id') == 'P10' else 20 if plan.get('wave_id') == 'P9' else 19 if plan.get('wave_id') == 'P8' else 17 if plan.get('wave_id') == 'P7T' else 16 if plan.get('wave_id') == 'P7C' else 15 if plan.get('wave_id') == 'P6b' else 11 if plan.get('wave_id') == 'P6' else 10 if plan.get('wave_id') == 'P5' else 9 if plan.get('wave_id') == 'P4-final' else 8 if plan.get('wave_id') == 'P4-ceiling' else 5 if plan.get('wave_id') == 'P3-fp-accounting' else 4)
                and len(registered_ids) == len(registered_history)
                and all(ids.count(i) == 1 for i in registered_ids)
                and context['run_id'] not in registered_ids, 'history_current_run')
    for run in runs:
        require(run.get('event') == 'workflow_dispatch' and run.get('head_branch') == BRANCH,
                'dispatch_history_binding')
        if run['id'] in excluded | {context['run_id']}:
            continue
        if run['id'] in registered_ids:
            entry = next(e for e in registered_history if e['run_id'] == run['id'])
            full = api.request('GET', 'actions/runs/' + str(run['id']))
            require(full.get('head_sha') == entry['head_sha'] and full.get('status') == 'completed'
                    and full.get('conclusion') == entry['conclusion'] and full.get('run_attempt') == 1
                    and full.get('path') == WORKFLOW and full.get('workflow_id') == WORKFLOW_ID,
                    'historical_run_binding')
            jobs = pages(api, 'actions/runs/' + str(run['id']) + '/jobs?filter=all', 'jobs', 100)
            yaml_jobs = [j for j in jobs if j.get('name') in set(expected_old_jobs()) | {JOB}]
            require(len(yaml_jobs) == 13 and {j['name'] for j in yaml_jobs} == set(expected_old_jobs()) | {JOB},
                    'historical_yaml_job_set')
            own = next(j for j in yaml_jobs if j['name'] == JOB)
            require(own.get('id') == entry['job_id'] and own.get('conclusion') == entry['conclusion']
                    and all(j.get('status') == 'completed' and j.get('conclusion') == 'skipped'
                            and j.get('steps') == [] for j in yaml_jobs if j['name'] != JOB),
                    'historical_collector_binding')
            check = api.request('GET', 'check-runs/' + str(entry['check_id']))
            # P6b attempt 49829266733 stopped in guard before any payload;
            # its failure publisher also failed, leaving the probe in progress.
            # Quarantine exactly this known run, bound to its immutable job steps.
            if run['id'] == 49829764445:
                steps = {step['name']: step['conclusion'] for step in own['steps']}
                receipt=reader.strict_json(check['output']['summary'])
                require(entry['conclusion']=='failure' and check.get('head_sha')==entry['head_sha']
                    and check.get('status')=='completed' and check.get('conclusion')=='neutral'
                    and check.get('external_id')==f"p1a3-ac-{run['id']}-1"
                    and receipt.get('code')=='non_allowlisted_request' and receipt.get('phase')=='collect'
                    and check['output']['text']==STOP_MARKER
                    and steps.get('Genuine saved A C analyzer, two deterministic builds and guaranteed raw cleanup')=='failure'
                    and not pages(api, 'actions/runs/' + str(run['id']) + '/artifacts', 'artifacts', 100),
                    'prior_collector_job_exists')
                continue
            if run['id'] in (49829266733,49831202896,49840723656):
                steps = {step['name']: step['conclusion'] for step in own['steps']}
                require(entry['conclusion']=='failure' and check.get('head_sha')==entry['head_sha']
                    and check.get('status')=='in_progress' and check.get('external_id')==f"p1a3-ac-{run['id']}-1"
                    and check['output']['text']==PROBE_MARKER
                    and steps.get('Genuine first-attempt event, history, source and executable guard')=='failure'
                    and steps.get('Genuine saved A C analyzer, two deterministic builds and guaranteed raw cleanup')=='skipped'
                    and steps.get('Guarded API-only neutral diagnostic publication, including fixed failure receipt')=='failure'
                    and not pages(api, 'actions/runs/' + str(run['id']) + '/artifacts', 'artifacts', 100),
                    'prior_collector_job_exists')
                continue
            require(check.get('head_sha') == entry['head_sha'] and check.get('status') == 'completed'
                    and check.get('conclusion') == 'neutral' and check.get('app', {}).get('slug') == 'github-actions'
                    and check.get('external_id') == f"p1a3-ac-{run['id']}-1", 'historical_collector_binding')
            if entry['conclusion'] == 'failure':
                steps = {step['name']: step['conclusion'] for step in own['steps']}
                pre_payload_failure = (steps.get('Genuine first-attempt event, history, source and executable guard') == 'failure'
                    or (run['id'] == 49820098203
                        and steps.get('Checks API roundtrip before any artifact payload IO') == 'failure'
                        and steps.get('Genuine first-attempt event, history, source and executable guard') == 'skipped'
                        and reader.strict_json(check['output']['summary']).get('api_status') == 404))
                require(pre_payload_failure
                        and steps.get('Genuine saved A C analyzer, two deterministic builds and guaranteed raw cleanup') == 'skipped'
                        and reader.strict_json(check['output']['summary'])['verified_artifacts'] == 0
                        and check['output']['text'] == STOP_MARKER
                        and not pages(api, 'actions/runs/' + str(run['id']) + '/artifacts', 'artifacts', 100),
                        'prior_collector_job_exists')
            continue
        verify_noncollector_dispatch(api, run)
    return True


def historical_context(run):
    require(type(run.get('id')) is int and 0 < run['id'] <= 10**15
            and type(run.get('head_sha')) is str and re.fullmatch(r'[0-9a-f]{40}', run['head_sha']) is not None,
            'dispatch_history_binding')
    return {'run_id': run['id'], 'head_sha': run['head_sha'], 'plan_sha256': None,
            'branch': BRANCH, 'workflow': WORKFLOW, 'attempt': 1}


def jobs_record_identity(record, context):
    require(type(record) is dict and type(record.get('id')) is int and 0 < record['id'] <= 10**15,
            'sibling_job_set_mismatch')
    require(type(record.get('run_id')) is int and record['run_id'] == context['run_id'], 'sibling_run_binding')
    require(type(record.get('run_attempt')) is int and record['run_attempt'] == 1
            and 'status' in record and 'conclusion' in record and record.get('head_sha') == context['head_sha']
            and record.get('workflow_name') == 'ci' and type(record.get('steps')) is list,
            'sibling_job_set_mismatch')


def rest_check_projection(api, record, context, *, timeout=90):
    """Authenticate a REST-shaped jobs projection with an individual Checks GET."""
    require(record.get('html_url') == f"https://github.com/{REPOSITORY}/runs/{record['id']}"
            and record.get('labels') == [] and 'runner_id' in record and record['runner_id'] is None
            and 'runner_name' in record and record['runner_name'] is None and record['steps'] == [],
            'sibling_job_set_mismatch')
    require('app' not in record or type(record['app']) is dict and record['app'].get('slug') == 'github-actions',
            'sibling_job_set_mismatch')
    check = api.request('GET', 'check-runs/' + str(record['id']), timeout=timeout)
    require(type(check) is dict and check.get('id') == record['id'] and check.get('head_sha') == context['head_sha']
            and check.get('html_url') == record['html_url'] and type(check.get('app')) is dict
            and check['app'].get('slug') == 'github-actions' and type(check.get('output')) is dict
            and all(record.get(k) == check.get(k) for k in ('name', 'status', 'conclusion'))
            and ('external_id' not in record or record['external_id'] == check.get('external_id')),
            'sibling_job_set_mismatch')
    return check


def typed_jobs_partition(api, records, context, *, phase, check_id=None, probe_context=None, timeout=90):
    """No name-only/empty-runner allowlist: authenticate both record types.

    probe: the single in-progress own Check, before payload or publication.
    terminal: the exact historical neutral STOP check, if an ID is pinned.
    published: completed own parts, guarded again by full reconstruction.
    noncollector_history: separately bound old jobs/Checks, never p1a3-ac-*.
    """
    require(phase in ('probe', 'terminal', 'published', 'noncollector_history'), 'sibling_job_set_mismatch')
    require(type(records) is list and len(records) <= 100, 'sibling_jobs_schema')
    yaml_jobs, rest_records, checks = [], [], []
    ids, names, indices = set(), set(), set()
    expected_names = set(expected_old_jobs()) | {JOB}
    probe_context = context if probe_context is None else probe_context
    require(diagnostic_context(probe_context) == diagnostic_context(context), 'probe_roundtrip_binding')
    for record in records:
        jobs_record_identity(record, context)
        ident = record['id']
        require(ident not in ids, 'sibling_job_set_mismatch')
        ids.add(ident)
        yaml_url = f"https://github.com/{REPOSITORY}/actions/runs/{context['run_id']}/job/{ident}"
        if record.get('html_url') == yaml_url and record.get('labels') == ['ubuntu-22.04']:
            name = record.get('name')
            require(name in expected_names and name not in names and 'runner_id' in record and 'runner_name' in record,
                    'sibling_job_set_mismatch')
            if phase == 'noncollector_history':
                require(name != JOB, 'prior_collector_job_exists')
            if phase == 'probe' and name != JOB:
                require(record['steps'] == [] and record['runner_id'] is None and record['runner_name'] is None
                        and record.get('conclusion') in (None, 'skipped'), 'legacy_job_executed')
            names.add(name)
            yaml_jobs.append(record)
            continue
        check = rest_check_projection(api, record, context, timeout=timeout)
        external = check.get('external_id')
        if phase == 'noncollector_history':
            require(not (type(external) is str and external.startswith('p1a3-ac-')), 'prior_collector_job_exists')
        else:
            match = re.fullmatch(f"p1a3-ac-{context['run_id']}-([123])", external) if type(external) is str else None
            require(match is not None, 'sibling_job_set_mismatch')
            index = int(match.group(1))
            require(index not in indices and type(check_id) is int and check_id > 0, 'sibling_job_set_mismatch')
            indices.add(index)
            require(index != 1 or ident == check_id, 'sibling_job_set_mismatch')
            require(check.get('output', {}).get('annotations_count') == 0, 'sibling_job_set_mismatch')
            if phase != 'published':
                require(index == 1 and check.get('name') == PROBE_NAME, 'sibling_job_set_mismatch')
                if phase == 'probe':
                    require(record.get('status') == 'in_progress' and record.get('conclusion') is None,
                            'sibling_job_set_mismatch')
                    verify_probe(check, probe_context, check_id)
                else:
                    require(check['status'] == 'completed' and check['conclusion'] == 'neutral'
                            and check['output'].get('text') == STOP_MARKER, 'prior_collector_job_exists')
            else:
                require(check['status'] == 'completed' and check['conclusion'] == 'neutral', 'sibling_job_set_mismatch')
                require(check['name'] == PROBE_NAME if index == 1 else
                        re.fullmatch(re.escape(PROBE_NAME) + f' part {index}/[23]', check['name']) is not None,
                        'sibling_job_set_mismatch')
        rest_records.append(record)
        checks.append(check)
    partition = {'yaml_jobs': yaml_jobs, 'rest_records': rest_records, 'checks': checks}
    if phase == 'published':
        reconstruct_return_channel(checks, context)
    return partition


def verify_noncollector_dispatch(api, run):
    context = historical_context(run)
    jobs = pages(api, 'actions/runs/' + str(run['id']) + '/jobs?filter=all', 'jobs', 100)
    partition = typed_jobs_partition(api, jobs, context, phase='noncollector_history')
    require(not any(j['name'] == JOB for j in partition['yaml_jobs']), 'prior_collector_job_exists')
    return partition


def reconstruct_return_channel(checks, context):
    """Frozen reconstruction plus an explicit deterministic-gzip header check."""
    report, receipt = reconstruct_checks(checks, context)
    prefix = f"p1a3-ac-{context['run_id']}-"
    parts = {int(c['external_id'][-1]): c['output']['text'] for c in checks
             if type(c.get('external_id')) is str and c['external_id'].startswith(prefix)}
    gz = base64.b64decode(''.join(parts[i] for i in range(1, receipt['part_count'] + 1)), validate=True)
    require(gz[:4] == b'\x1f\x8b\x08\x00' and gz[4:8] == b'\0' * 4
            and gz == deterministic_gzip(encode(report, context)), 'checks_gzip_integrity')
    return report, receipt


def get_only_rehearsal(api, plan, origin_head):
    """Explicit pre-dispatch live rehearsal; the adapter cannot issue writes."""
    class GetOnly:
        def __init__(self, underlying):
            self.underlying = underlying
        def request(self, method, path, body=None, **kwargs):
            require(method == 'GET' and body is None and '/zip' not in path and '/logs' not in path,
                    'get_only_preflight_method')
            return self.underlying.request(method, path, **kwargs)
    api = GetOnly(api)
    require(origin_head == RUNNER_PARENT, 'runner_commit_binding')
    branch = api.request('GET', 'branches/arena%2Fa09b0669-smarty-chumkov')
    require(branch.get('commit', {}).get('sha') == RUNNER_PARENT, 'runner_commit_binding')
    require(plan['pre_payload_infrastructure_attempts'] == PRE_PAYLOAD_ATTEMPTS, 'plan_pre_payload_exception')
    terminal = [verify_pre_payload_attempt(api, e) for e in PRE_PAYLOAD_ATTEMPTS]
    require([(len(p['yaml_jobs']), len(p['rest_records'])) for p in terminal] == [(13, 0), (13, 1)],
            'prior_collector_job_exists')
    rejected = None
    try:
        inspect_siblings(terminal[1], historical_context(PRE_PAYLOAD_ATTEMPTS[1]['run']))
    except reader.ProtocolError as error:
        require(error.args == ('only_collector_may_execute',), 'get_only_active_verifier')
        rejected = 'only_collector_may_execute'
    require(rejected is not None, 'get_only_active_verifier')
    runs = pages(api, DISPATCH_HISTORY_PATH, 'workflow_runs', 1000)
    require(len(runs) == 3 and {r['id'] for r in runs} == {49578733193, 49563242863, 47174211396},
            'get_only_history_set')
    ordinary = next(r for r in runs if r['id'] == 47174211396)
    other = verify_noncollector_dispatch(api, ordinary)
    metadata = authenticate_sources(api, plan)
    require(len(metadata) == 6, 'plan_source_bindings')
    return {'phase': 'get_only_preflight', 'status': 'PASS', 'origin_R2': True,
            'historical_yaml_counts': [13, 13], 'historical_return_check_counts': [0, 1],
            'terminal_active_rejection': rejected, 'ordinary_collector_jobs': 0,
            'ordinary_return_checks': len(other['rest_records']), 'dispatch_history_runs': 3,
            'source_parents': 2, 'authenticated_artifacts': 6,
            'payload_requests': 0, 'write_requests': 0, 'log_requests': 0}


def collector_transport_error(error):
    """Reader transport codes only; never propagate exit detail or error text."""
    code = error.code if isinstance(error, reader.AccessBlocked) else None
    return reader.ProtocolError(code if type(code) is str and code in READER_TRANSPORT_CODES
                                else 'internal_stage_error')


def failure_value(phase, error, context):
    check_schema(context, DIAGNOSTIC_CONTEXT_SCHEMA)
    require(phase in FAILURE_PHASES, 'failure_phase_enum')
    code, api_status = 'internal_stage_error', None
    if isinstance(error, APIError):
        code, api_status = 'checks_or_actions_api_failed', error.status
    elif isinstance(error, reader.ProtocolError):
        args = error.args
        candidate = args[0] if len(args) == 1 and type(args[0]) is str else None
        if candidate in FAILURE_CODES and re.fullmatch(r'[A-Za-z0-9_]{1,64}', candidate):
            code = candidate
    return {'phase': phase, 'code': code, 'api_status': api_status,
            'run_id': context['run_id'], 'head_sha': context['head_sha']}


def validate_failure(value, context):
    check_schema(value, FAILURE_SCHEMA)
    require(value['run_id'] == context['run_id'] and value['head_sha'] == context['head_sha'], 'failure_context_binding')
    return value


def record_stage_failure(phase, error, context, *, path=None):
    path = Path(path) if path is not None else FAILURE
    value = failure_value(phase, error, context)
    raw = canonical(value)
    require(len(raw) <= 1024, 'failure_receipt_bound')
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'regular_path_required')
    os.chmod(path.parent, 0o700)
    temporary = path.with_name('.failure.pending')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(raw)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
    return value


def read_stage_failure(context, *, path=None):
    path = Path(path) if path is not None else FAILURE
    if not path.exists():
        return None
    try:
        require(stat.S_IMODE(path.lstat().st_mode) == 0o600, 'failure_receipt_permissions')
        return validate_failure(reader.strict_json(regular_bytes(path, 1024)), context)
    except Exception:
        return failure_value('api-publish', reader.ProtocolError('failure_receipt_invalid'), context)


def fallback_failed_phase(probe_outcome):
    if probe_outcome != 'success':
        return 'api-probe'
    for key, phase in (('P1A3_GUARD_OUTCOME', 'guard'), ('P1A3_DEPENDENCIES_OUTCOME', 'dependencies'),
                       ('P1A3_TESTS_OUTCOME', 'tests'), ('P1A3_VERIFY_OUTCOME', 'verify')):
        if os.environ.get(key) == 'failure':
            return phase
    return 'collect'


def install_dependencies():
    import subprocess
    identity = actions_identity(os.environ, str(git_bytes('rev-parse', 'HEAD').strip(), 'ascii'))
    context = reader.strict_json(regular_bytes(CONTROL, 4096))['context']
    require(diagnostic_context(context) == identity and read_control(context)['phase'] == 'guarded', 'dependency_guard_required')
    try:
        result = subprocess.run([sys.executable, '-m', 'pip', 'install', '-r',
                                 'requirements-v7-wave7-selection.txt'], cwd=ROOT,
                                capture_output=True, timeout=900, check=False)
    except (OSError, subprocess.TimeoutExpired):
        fail('dependency_install_failed')
    require(result.returncode == 0, 'dependency_install_failed')


# Constants below are executable, plan-pinned protocol, not runtime input.
PROTOCOL = {
    'dispatches': 1, 'run_attempt': 1, 'reruns': 0, 'fits': 0, 'inference': 0, 'reselection': 0,
    'VAL_held_T_closed': True, 'JSON_max_bytes': MAX_RAW, 'MD_max_lines': 300,
    'return_channel': 'api.github.com_Checks_REST_no_redirect', 'check_conclusion': 'neutral',
    'check_annotations': False, 'probe_before_artifact_payload': True,
    'sanitized_probe_status_in_job_step_name': True,
    'probe_before_full_guard': True, 'failure_codes_through_checks': True,
    'sibling_quiescence_seconds': 90, 'dispatch_history_only': True,
    'last_infrastructure_attempt': True, 'prior_zero_payload_attempts': 2,
    'current_measurement_dispatches': 1, 'total_collector_dispatches': 3,
    'fix_pushes_this_go': 1, 'publication_pushes_if_complete': 1, 'R4_authorized': False,
    'typed_jobs_checks_partition': True, 'pre_payload_yaml_jobs': 13, 'pre_payload_return_checks': 1,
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
        fetch-depth: 5
        persist-credentials: false
        lfs: false
    - uses: actions/setup-python@v5
      with:
        python-version: '3.11.18'
    - name: Checks API roundtrip before any artifact payload IO
      id: probe
      env:
        GH_TOKEN: ${{ github.token }}
      run: python tools/v7_ac_collect.py --stage api-probe
    - name: Genuine first-attempt event, history, source and executable guard
      id: guard
      env:
        GH_TOKEN: ${{ github.token }}
        P1A3_CHECK_RUN_ID: ${{ steps.probe.outputs.check_run_id }}
      run: python tools/v7_ac_collect.py --stage guard
    - name: Original locked W7 numerical environment, no new dependency pins
      id: dependencies
      run: python tools/v7_ac_collect.py --stage dependencies
    - name: Whole P1A, P1, CI evidence and exact authored W7 W8 cases, no skip or deselection
      id: authored
      run: python tools/v7_ac_collect.py --stage tests
    - name: Structural equivalence, scope and byte-identical historical exporter
      id: verify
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
        P1A3_GUARD_OUTCOME: ${{ steps.guard.outcome }}
        P1A3_DEPENDENCIES_OUTCOME: ${{ steps.dependencies.outcome }}
        P1A3_TESTS_OUTCOME: ${{ steps.authored.outcome }}
        P1A3_VERIFY_OUTCOME: ${{ steps.verify.outcome }}
      run: python tools/v7_ac_collect.py --stage api-publish
    - name: 'Checks API probe sanitized HTTP status ${{ steps.probe.outputs.api_status }}'
      if: always() && steps.probe.outcome == 'failure'
      run: echo P1A3_API_PROBE_STOPPED_NO_PAYLOAD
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


SCIENTIFIC_FUNCTIONS = ('fail', 'require', 'canonical', 'regular_bytes', 'git_bytes', 'structural_equivalence', 'expected_job',
 'binding_record', 'pages', 'expected_old_jobs', 'authenticate_sources', 'write_control', 'read_control',
 'npz_arrays', 'row_order', 'histogram', 'count_object', 'point', 'delta', 'policy_public', 'base_grid',
 'gate_masks', 'expand_counts', 'audit_saved_policy', 'saved_policy_rows', 'load_C', 'policy_counts',
 'arm_metrics', 'abstentions', 'gate_statistics', 'A_facts', 'sensitivity', 'selector_table',
 'analyze_campaign', 'enum', 'integer', 'number', 'array', 'nullable', 'check_schema', 'guard_public',
 'encode', 'make_report', 'render_markdown', 'collect', 'split_base64', 'deterministic_gzip',
 'transport_requests', 'decode_gzip_bounded', 'reconstruct_checks', 'run_tests')
SCIENTIFIC_VARIABLES = ('BASE', 'MAX_RAW', 'MAX_B64', 'PART_CHARS', 'SCHEMA', 'STATUS', 'FEATURES', 'CONFIGS', 'GATES', 'ARMS',
 'SOURCES', 'COUNT_KEYS', 'HIST_KEYS', 'COMPONENTS', 'NULLS', 'HASH', 'GIT', 'S_CONTEXT', 'S_COUNTS',
 'S_DELTA', 'S_POINT', 'S_HIST', 'S_DECODER', 'S_POLICY', 'S_ABSTAIN', 'S_TIE', 'S_A_FIELDS', 'S_ARM',
 'S_GROUP', 'S_MEASUREMENTS', 'SAFETY_KEYS', 'PUBLIC_SCHEMA', 'S_RECEIPT')
SCIENTIFIC_AST_SHA256 = '114c092bf434595b8f9647ceb6b8ddd247daa921952ad933eda90cdae015ce2a'
R_COLLECTOR_SHA256 = '15d5fa9ed6e196ee2e84f38c7b6f1738cbb29835c391cb570c51b3d3278438cb'
DIAGNOSTIC_CONTEXT_SCHEMA = {**S_CONTEXT, 'plan_sha256': nullable(HASH)}
FAILURE_PHASES = ('api-probe', 'guard', 'dependencies', 'tests', 'verify', 'collect', 'api-publish')
DISPATCH_HISTORY_PATH = 'actions/workflows/ci.yml/runs?event=workflow_dispatch&branch=arena%2Fa09b0669-smarty-chumkov'
ACTIVE_JOB_STATUSES = ('queued', 'in_progress', 'waiting', 'pending')
PRE_PAYLOAD_ATTEMPTS = [{'run': {'id': 49563242863,
          'head_sha': '1199c2a73f8f0f01206076cea2bc6d33e8fbe006',
          'run_attempt': 1,
          'event': 'workflow_dispatch',
          'status': 'completed',
          'conclusion': 'failure',
          'head_branch': 'arena/a09b0669-smarty-chumkov',
          'path': '.github/workflows/ci.yml',
          'workflow_id': 418451279,
          'name': 'ci'},
  'job': {'id': 152608440177,
          'name': 'p1a3-ac-evidence',
          'run_id': 49563242863,
          'status': 'completed',
          'conclusion': 'failure'},
  'steps': {'guard': {'name': 'Genuine first-attempt event, history, source and executable guard',
                      'conclusion': 'failure'},
            'api-probe': {'name': 'Checks API roundtrip before any artifact payload IO',
                          'conclusion': 'skipped'},
            'tests': {'name': 'Whole P1A, P1, CI evidence and exact authored W7 W8 cases, no skip or '
                              'deselection',
                      'conclusion': 'skipped'},
            'collect': {'name': 'Genuine saved A C analyzer, two deterministic builds and guaranteed raw '
                                'cleanup',
                        'conclusion': 'skipped'},
            'dependencies': {'name': 'Original locked W7 numerical environment, no new dependency pins',
                             'conclusion': 'skipped'},
            'verify': {'name': 'Structural equivalence, scope and byte-identical historical exporter',
                       'conclusion': 'skipped'},
            'upload': {'name': 'Run actions/upload-artifact@v4', 'conclusion': 'skipped'}},
  'step_sequence': [{'name': 'Set up job', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Run actions/checkout@v4', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Run actions/setup-python@v5', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Genuine first-attempt event, history, source and executable guard',
                     'status': 'completed',
                     'conclusion': 'failure'},
                    {'name': 'Checks API roundtrip before any artifact payload IO',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Checks API probe sanitized HTTP status ',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Original locked W7 numerical environment, no new dependency pins',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Whole P1A, P1, CI evidence and exact authored W7 W8 cases, no skip or '
                             'deselection',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Structural equivalence, scope and byte-identical historical exporter',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Genuine saved A C analyzer, two deterministic builds and guaranteed raw cleanup',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Guarded API-only neutral diagnostic publication, including fixed failure receipt',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Run actions/upload-artifact@v4', 'status': 'completed', 'conclusion': 'skipped'},
                    {'name': 'Post Run actions/setup-python@v5',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Post Run actions/checkout@v4', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Complete job', 'status': 'completed', 'conclusion': 'success'}],
  'legacy_jobs': ['ownership-policy',
                  'tests',
                  'v7-authored-training-current',
                  'v7-wave2-authored-current',
                  'v7-authored-modern-current',
                  'v7-integrity-historical-fixtures',
                  'v7-training-infrastructure-historical-fixtures',
                  'v6-historical-fixtures',
                  'v7-sealed-source-historical-fixtures',
                  'v7-wave2-historical-code-gate',
                  'annotation-ui-fixtures',
                  'public-evidence'],
  'legacy_conclusion': 'skipped',
  'custom_check_prefix': 'p1a3-ac-49563242863-',
  'custom_checks': 0,
  'uploaded_artifacts': 0,
  'custom_check_id': None,
  'failure_summary': None},
 {'run': {'id': 49578733193,
          'head_sha': 'b46f94500796ba4678a46c734a5d35bb94b0f276',
          'run_attempt': 1,
          'event': 'workflow_dispatch',
          'status': 'completed',
          'conclusion': 'failure',
          'head_branch': 'arena/a09b0669-smarty-chumkov',
          'path': '.github/workflows/ci.yml',
          'workflow_id': 418451279,
          'name': 'ci'},
  'job': {'id': 152663940285,
          'name': 'p1a3-ac-evidence',
          'run_id': 49578733193,
          'status': 'completed',
          'conclusion': 'failure'},
  'steps': {'guard': {'name': 'Genuine first-attempt event, history, source and executable guard',
                      'conclusion': 'failure'},
            'api-probe': {'name': 'Checks API roundtrip before any artifact payload IO',
                          'conclusion': 'success'},
            'tests': {'name': 'Whole P1A, P1, CI evidence and exact authored W7 W8 cases, no skip or '
                              'deselection',
                      'conclusion': 'skipped'},
            'collect': {'name': 'Genuine saved A C analyzer, two deterministic builds and guaranteed raw '
                                'cleanup',
                        'conclusion': 'skipped'},
            'dependencies': {'name': 'Original locked W7 numerical environment, no new dependency pins',
                             'conclusion': 'skipped'},
            'verify': {'name': 'Structural equivalence, scope and byte-identical historical exporter',
                       'conclusion': 'skipped'},
            'upload': {'name': 'Run actions/upload-artifact@v4', 'conclusion': 'skipped'}},
  'step_sequence': [{'name': 'Set up job', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Run actions/checkout@v4', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Run actions/setup-python@v5', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Checks API roundtrip before any artifact payload IO',
                     'status': 'completed',
                     'conclusion': 'success'},
                    {'name': 'Genuine first-attempt event, history, source and executable guard',
                     'status': 'completed',
                     'conclusion': 'failure'},
                    {'name': 'Original locked W7 numerical environment, no new dependency pins',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Whole P1A, P1, CI evidence and exact authored W7 W8 cases, no skip or '
                             'deselection',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Structural equivalence, scope and byte-identical historical exporter',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Genuine saved A C analyzer, two deterministic builds and guaranteed raw cleanup',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Guarded API-only neutral diagnostic publication, including fixed failure receipt',
                     'status': 'completed',
                     'conclusion': 'failure'},
                    {'name': 'Checks API probe sanitized HTTP status ',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Run actions/upload-artifact@v4', 'status': 'completed', 'conclusion': 'skipped'},
                    {'name': 'Post Run actions/setup-python@v5',
                     'status': 'completed',
                     'conclusion': 'skipped'},
                    {'name': 'Post Run actions/checkout@v4', 'status': 'completed', 'conclusion': 'success'},
                    {'name': 'Complete job', 'status': 'completed', 'conclusion': 'success'}],
  'legacy_jobs': ['ownership-policy',
                  'tests',
                  'v7-authored-training-current',
                  'v7-wave2-authored-current',
                  'v7-authored-modern-current',
                  'v7-integrity-historical-fixtures',
                  'v7-training-infrastructure-historical-fixtures',
                  'v6-historical-fixtures',
                  'v7-sealed-source-historical-fixtures',
                  'v7-wave2-historical-code-gate',
                  'annotation-ui-fixtures',
                  'public-evidence'],
  'legacy_conclusion': 'skipped',
  'custom_check_prefix': 'p1a3-ac-49578733193-',
  'custom_checks': 1,
  'uploaded_artifacts': 0,
  'custom_check_id': 152664354895,
  'failure_summary': {'phase': 'guard',
                      'status': 'GUARD_FAILED',
                      'run_id': 49578733193,
                      'head_sha': 'b46f94500796ba4678a46c734a5d35bb94b0f276',
                      'plan_sha256': None,
                      'verified_artifacts': 0,
                      'code': 'sibling_job_set_mismatch',
                      'api_status': None}}]
READER_TRANSPORT_CODES = frozenset(('authenticated_metadata_api_failed', 'authenticated_metadata_transport_failed',
 'authenticated_zip_transport_failed', 'authenticated_zip_tls_eof', 'authenticated_zip_api_failed',
 'authentication_unavailable', 'authenticated_redirect_api_failed', 'authenticated_redirect_missing',
 'authenticated_redirect_download_failed', 'authenticated_redirect_tls_eof',
 'authenticated_redirect_transport_failed'))
FAILURE_CODES = frozenset(('actions_context', 'actions_run_id', 'actual_run_binding', 'aggregate_arm_coverage',
 'aggregate_confusion_grid', 'aggregate_current_context', 'aggregate_enum', 'aggregate_feature_role_units',
 'aggregate_fifty_coverage', 'aggregate_fixed_tuple', 'aggregate_fold_coverage', 'aggregate_gate_rates',
 'aggregate_gate_units', 'aggregate_hash', 'aggregate_histogram_units', 'aggregate_integer',
 'aggregate_null_semantics', 'aggregate_number', 'aggregate_pair_units', 'aggregate_policy_coverage',
 'aggregate_policy_rates', 'aggregate_primary_policy_parity', 'aggregate_profile_missingness',
 'aggregate_quantiles', 'aggregate_rates', 'aggregate_schema_keys', 'aggregate_selector_tuple',
 'aggregate_source_receipt', 'aggregate_span_pair_units', 'aggregate_stability_coverage',
 'aggregate_table_bound', 'aggregate_test_receipt', 'ambiguous_committed_artifact',
 'ambiguous_member_alias', 'ambiguous_wrapper', 'api_auth_unavailable', 'api_content_type', 'api_path',
 'api_request_bound', 'api_response_bound', 'api_response_status', 'artifact_binding_mismatch',
 'authenticated_metadata_api_failed', 'authenticated_metadata_transport_failed',
 'authenticated_redirect_api_failed', 'authenticated_redirect_download_failed',
 'authenticated_redirect_missing', 'authenticated_redirect_tls_eof',
 'authenticated_redirect_transport_failed', 'authenticated_zip_api_failed', 'authenticated_zip_tls_eof',
 'authenticated_zip_transport_failed', 'authentication_unavailable', 'base_ci_pin',
 'base_commit_unavailable', 'check_id_required', 'checks_base64_bound', 'checks_base64_integrity',
 'checks_base64_invalid', 'checks_canonical_aggregate', 'checks_chunk_bound', 'checks_current_binding',
 'checks_duplicate_or_extra_part', 'checks_exact_part_count', 'checks_gzip_bound', 'checks_gzip_integrity',
 'checks_gzip_invalid', 'checks_missing_part', 'checks_or_actions_api_failed', 'checks_part_binding',
 'checks_part_bound', 'checks_part_name', 'checks_raw_integrity', 'checks_receipts_differ',
 'checks_unique_numeric_ids', 'cleanup_failed', 'collector_job_not_exact',
 'committed_public_receipt_mismatch', 'committed_receipt_artifact_mismatch',
 'complete_authored_suite_required', 'control_binding', 'control_state', 'dependency_guard_required',
 'dependency_install_failed', 'dispatch_history_binding', 'dispatch_sentinel_binding', 'duplicate_json_key',
 'duplicate_mechanism', 'duplicate_zip_entry', 'failure_api_status', 'failure_context_binding',
 'failure_fixed_enum', 'failure_phase_enum', 'failure_receipt_bound', 'failure_receipt_invalid',
 'failure_receipt_permissions', 'forbidden_call_in_new_code', 'forbidden_collector_call',
 'forbidden_collector_import', 'gate_both_classes', 'get_only_active_verifier', 'get_only_history_set',
 'get_only_preflight_method', 'git_read_failed', 'histogram_negative', 'historical_pin',
 'historical_plan_pin_mismatch', 'historical_static_guard', 'history_current_run', 'internal_stage_error',
 'invalid_json', 'invalid_zip_payload', 'legacy_activation_changed', 'legacy_job_executed',
 'mechanistic_source_pin_mismatch', 'member_digest_mismatch', 'member_size_mismatch',
 'missing_or_ambiguous_member', 'no_complete_measurement', 'W7_no_eligible_saved_policy',
 'non_allowlisted_request', 'nondeterministic_aggregate', 'nondeterministic_genuine_output',
 'nonfinite_json', 'npz_finite_numeric_only', 'npz_inner_schema', 'npz_keys', 'npz_size',
 'numerical_dependency_pin', 'old_exporter_json_identity', 'old_exporter_md_identity',
 'old_job_semantics_changed', 'online_or_training_top_level_import', 'only_collector_may_execute',
 'ordinary_job_condition', 'original_74_test_semantics_changed',
 'original_frozen_policy_nonunique_or_empty', 'outer_zip_digest_or_size_mismatch',
 'overridden_original_test', 'pagination_bound', 'pagination_incomplete', 'pagination_path',
 'pagination_schema', 'parent_run_binding', 'plan_allowlist', 'plan_base_workflow', 'plan_digest_format',
 'plan_executable_set', 'plan_file_pin', 'plan_historical_pins', 'plan_identity', 'plan_parent_runs',
 'plan_pre_payload_exception', 'plan_protocol', 'plan_runner_parent_depth', 'plan_source_bindings',
 'plan_test_nodes', 'policy_base_nonunique', 'policy_gate_not_frozen', 'prior_collector_job_exists',
 'private_archive_permissions', 'private_directory_permissions', 'private_order_schema', 'probe_numeric_id',
 'probe_roundtrip_binding', 'public_artifact_binding', 'public_attempt_counts', 'public_enum',
 'public_files_not_guarded', 'public_hash', 'public_integer', 'public_run_order', 'public_schema_keys',
 'public_table_bound', 'publish_current_context', 'publish_probe_binding', 'regular_file_bound',
 'regular_file_race', 'regular_file_size_changed', 'regular_path_required', 'residual_null_semantics',
 'runner_commit_binding', 'runner_commit_scope', 'runner_offline_flags', 'runner_python_pin',
 'runner_source_modified', 'saved_selector_equality_failed', 'scientific_ast_changed',
 'scientific_node_set_changed', 'scientific_reference_pin', 'scientific_schema_changed',
 'selector_count_shape', 'sentinel_activation', 'sentinel_wrong_event_or_artifact',
 'seven_count_identity_mismatch', 'sibling_job_set_mismatch', 'sibling_jobs_not_quiescent',
 'sibling_jobs_schema', 'sibling_run_binding', 'single_payload_attempt', 'test_receipt_required',
 'unexpected_authenticated_redirect', 'unexpected_member_digest', 'unknown_aggregate_schema',
 'unknown_public_schema', 'unsafe_zip_entry', 'workflow_job_set', 'workflow_top_level_changed',
 'workflow_top_level_keys', 'zip_entry_limit', 'zip_file_directory_collision', 'zip_total_limit'))
FAILURE_CODES = FAILURE_CODES | frozenset(('A_BCE_quality_identity', 'A_C_label_binding', 'A_C_overlap', 'A_anchor_range', 'A_anchor_schema', 'A_answer_alignment', 'A_candidate_alignment', 'A_competitor_scope', 'A_coordinate_alignment', 'A_design_pair_alignment', 'A_exact_anchor_identity', 'A_feature_shape', 'A_geometry_or_design_drift', 'A_native_coordinate_range', 'A_negative_role_identity', 'A_occurrence_closure', 'A_offsets', 'A_pair_normalized_BCE_weights', 'C_base_order', 'C_counts_shape', 'C_empty_policy_counts', 'C_expanded_count_mask_parity', 'C_expanded_file_binding', 'C_folds_not_disjoint', 'C_frozen_grid_changed', 'C_gate_shape_range', 'C_grid_receipt_binding', 'C_selected_copies_mismatch', 'W7_no_eligible_saved_policy', 'W7_saved_selector_equality', 'W7_selector_totals', 'actions_context', 'actions_run_id', 'actual_run_binding', 'aggregate_JSON_limit', 'aggregate_MD_limit', 'aggregate_arm_coverage', 'aggregate_confusion_grid', 'aggregate_current_context', 'aggregate_enum', 'aggregate_feature_role_units', 'aggregate_fifty_coverage', 'aggregate_fixed_tuple', 'aggregate_fold_coverage', 'aggregate_gate_rates', 'aggregate_gate_units', 'aggregate_hash', 'aggregate_histogram_units', 'aggregate_integer', 'aggregate_null_semantics', 'aggregate_number', 'aggregate_pair_units', 'aggregate_policy_coverage', 'aggregate_policy_rates', 'aggregate_primary_policy_parity', 'aggregate_profile_missingness', 'aggregate_quantiles', 'aggregate_rates', 'aggregate_schema_keys', 'aggregate_selector_tuple', 'aggregate_source_receipt', 'aggregate_span_pair_units', 'aggregate_stability_coverage', 'aggregate_table_bound', 'aggregate_test_receipt', 'all_five_W7_required', 'ambiguous_member_alias', 'ambiguous_wrapper', 'api_auth_unavailable', 'api_content_type', 'api_path', 'api_request_bound', 'api_response_bound', 'api_response_status', 'artifact_binding_mismatch', 'base_ci_pin', 'base_commit_unavailable', 'check_id_required', 'checks_MD_integrity', 'checks_base64_bound', 'checks_base64_integrity', 'checks_base64_invalid', 'checks_canonical_aggregate', 'checks_chunk_bound', 'checks_current_binding', 'checks_duplicate_or_extra_part', 'checks_exact_part_count', 'checks_gzip_EOF_or_limit', 'checks_gzip_bound', 'checks_gzip_integrity', 'checks_gzip_invalid', 'checks_missing_part', 'checks_part_binding', 'checks_part_bound', 'checks_part_name', 'checks_raw_integrity', 'checks_receipts_differ', 'checks_unique_numeric_ids', 'clean_span_TP', 'cleanup_failed', 'collector_job_not_exact', 'complete_authored_suite_required', 'control_binding', 'control_state', 'dependency_guard_required', 'dependency_install_failed', 'dispatch_history_binding', 'dispatch_sentinel_binding', 'duplicate_json_key', 'duplicate_zip_entry', 'failure_api_status', 'failure_context_binding', 'failure_fixed_enum', 'failure_phase_enum', 'failure_receipt_bound', 'failure_receipt_permissions', 'forbidden_collector_call', 'forbidden_collector_import', 'gate_both_classes', 'get_only_active_verifier', 'get_only_history_set', 'get_only_preflight_method', 'git_read_failed', 'histogram_negative', 'historical_collector_binding', 'historical_pin', 'historical_run_binding', 'historical_static_guard', 'historical_yaml_job_set', 'history_current_run', 'invalid_json', 'invalid_zip_payload', 'legacy_activation_changed', 'legacy_job_executed', 'member_digest_mismatch', 'member_size_mismatch', 'missing_or_ambiguous_member', 'non_allowlisted_request', 'nondeterministic_genuine_output', 'nonfinite_json', 'npz_finite_numeric_only', 'npz_inner_schema', 'npz_keys', 'npz_size', 'numerical_dependency_pin', 'old_exporter_json_identity', 'old_exporter_md_identity', 'old_job_semantics_changed', 'only_collector_may_execute', 'ordinary_job_condition', 'original_74_test_semantics_changed', 'outer_zip_digest_or_size_mismatch', 'overridden_original_test', 'pagination_bound', 'pagination_incomplete', 'pagination_path', 'pagination_schema', 'parent_run_binding', 'plan_allowlist', 'plan_base_workflow', 'plan_digest_format', 'plan_executable_set', 'plan_file_pin', 'plan_historical_pins', 'plan_identity', 'plan_parent_runs', 'plan_pre_payload_exception', 'plan_protocol', 'plan_runner_parent_depth', 'plan_source_bindings', 'plan_test_nodes', 'policy_base_nonunique', 'policy_gate_not_frozen', 'prior_collector_job_exists', 'private_archive_permissions', 'private_directory_permissions', 'private_order_schema', 'probe_numeric_id', 'probe_roundtrip_binding', 'public_files_not_guarded', 'publish_current_context', 'publish_probe_binding', 'regular_file_bound', 'regular_file_race', 'regular_file_size_changed', 'regular_path_required', 'runner_commit_binding', 'runner_commit_scope', 'runner_offline_flags', 'runner_python_pin', 'runner_source_modified', 'saved_C_policy_set', 'scientific_ast_changed', 'scientific_node_set_changed', 'scientific_reference_pin', 'scientific_schema_changed', 'sentinel_activation', 'sentinel_wrong_event_or_artifact', 'sibling_job_set_mismatch', 'sibling_jobs_not_quiescent', 'sibling_jobs_schema', 'sibling_run_binding', 'single_payload_attempt', 'test_receipt_required', 'unexpected_authenticated_redirect', 'unexpected_member_digest', 'unknown_aggregate_schema', 'unsafe_zip_entry', 'workflow_job_set', 'workflow_top_level_changed', 'workflow_top_level_keys', 'zip_entry_limit', 'zip_file_directory_collision', 'zip_total_limit'))
FAILURE_SCHEMA = {'phase': enum(*FAILURE_PHASES), 'code': enum(*sorted(FAILURE_CODES)),
                  'api_status': nullable(integer(100, 599)), 'run_id': integer(1, 10**15), 'head_sha': GIT}

if __name__ == '__main__':
    raise SystemExit(main())
