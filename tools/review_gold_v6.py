"""V6 Part1 CI-only, prediction-free external review import; never self-annotates.

Preflight opens public metadata only. Compare/propose require two sealed passes,
original guide/cohort locks and the approved TRAIN/VAL registry. No predictor,
trainer, held loader or acceptance fixture is imported. Declarations of reviewer
independence are recorded, not cryptographically certified by this tool.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import _regular_file, load_approved_freeze, load_registry

BUNDLE_SCHEMA = 'v6-blind-gold-review-bundle-v1'
PLAN_SCHEMA = 'v6-data-campaign-plan-v1'
TYPES = {'contradiction', 'entity', 'number', 'omission', 'scope', 'temporal', 'unsupported_addition'}
STRATA = {'short_span', 'boundary', 'source_overlap', 'random_control', 'census', 'blind_manual_flag'}
BASIS = {'gold_geometry', 'uniform_random', 'census', 'blind_manual_uncertainty'}
REASONS = {'boundary', 'type', 'semantic_add', 'semantic_remove', 'mixed', 'retain_after_disagreement'}
METHODS = {'human', 'model_assisted', 'automated'}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def input_sha(row):
    return digest({key: row[key] for key in ('document_text', 'model_output')})


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value: raise ValueError('duplicate review JSON key')
        value[key] = item
    return value


def reject_constant(_):
    raise ValueError('nonfinite review JSON value')


def parse(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)


def obj(path):
    value = parse(_regular_file(path).read_text(encoding='utf-8'))
    if not isinstance(value, dict): raise ValueError('review metadata must be an object')
    return value


def jsonl(path):
    return [parse(line) for line in _regular_file(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def text(value, field):
    if not isinstance(value, str) or not value.strip(): raise ValueError('missing review '+field)
    return value


def valid_sha(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
        raise ValueError('review requires a real lowercase SHA256')
    return value


def pinned_file(directory, entry):
    if not isinstance(entry, dict): raise ValueError('missing review file metadata')
    name = entry.get('file')
    if not isinstance(name, str): raise ValueError('review filename must be relative')
    path = Path(name)
    if not path.parts or path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError('review filename must be relative and contained')
    target = _regular_file(Path(directory)/path)  # reject symlink/hardlink before SHA IO
    if sha256(target) != valid_sha(entry.get('sha256')): raise ValueError('review file SHA differs')
    return target


def spans(value, answer):
    """Canonical review intervals; never clip/merge/drop a bad annotation."""
    if not isinstance(value, list): raise ValueError('review spans must be a list')
    result = []
    for span in value:
        if not isinstance(span, dict) or set(span) != {'start', 'end', 'text', 'type'}:
            raise ValueError('review span must contain only start/end/text/type')
        start, end = span['start'], span['end']
        if type(start) is not int or type(end) is not int or not 0 <= start <= end < len(answer):
            raise ValueError('review coordinates must be inclusive Unicode code-point integers')
        if not isinstance(span['type'], str) or span['type'] not in TYPES or span['text'] != answer[start:end+1]:
            raise ValueError('review type/text does not match immutable answer')
        result.append(dict(span))
    result.sort(key=lambda s: (s['start'], s['end'], s['type']))
    if any(a['end'] >= b['start'] for a, b in zip(result, result[1:])):
        raise ValueError('review has duplicate/overlapping spans; explicit arbitration required')
    return result


def old_spans(row):
    value = [{key: s[key] for key in ('start', 'end', 'type', 'text')} for s in row['spans']]
    return spans(value, row['model_output'])


def validate_metadata(manifest, directory, expected_source):
    if set(manifest) != {'schema', 'source_registry', 'guide', 'cohort', 'selection', 'reviewers', 'arbitration'}:
        raise ValueError('unexpected review manifest fields; predictions are not an input')
    if manifest.get('schema') != BUNDLE_SCHEMA: raise ValueError('unknown review bundle schema')
    if manifest.get('source_registry') != expected_source: raise ValueError('review source is not the approved before-freeze')
    for field in ('guide', 'cohort'):
        entry = manifest.get(field)
        if not isinstance(entry, dict) or entry.get('locked_before_review') is not True:
            raise ValueError('original guide/cohort must be locked BEFORE review; no retrospective preregistration')
        text(entry.get('lock_reference'), field+' lock_reference')
    selection = manifest.get('selection', {})
    basis = selection.get('basis')
    if (selection.get('same_rule_train_val') is not True or selection.get('uses_model_predictions') is not False
            or not isinstance(basis, list) or not basis or any(not isinstance(b, str) or b not in BASIS for b in basis)):
        raise ValueError('same TRAIN/VAL blind selection rule is required, not model-error mining')
    text(selection.get('rule_definition'), 'selection rule_definition')
    reviewers = manifest.get('reviewers')
    if not isinstance(reviewers, list) or len(reviewers) != 2:
        raise ValueError('exactly two external independent passes are required')
    identities, names = set(), set()
    for reviewer in reviewers:
        if not isinstance(reviewer, dict): raise ValueError('invalid reviewer metadata')
        identity = text(reviewer.get('reviewer_id'), 'reviewer_id')
        if identity in identities: raise ValueError('two passes by the same reviewer are not independent')
        identities.add(identity)
        if (reviewer.get('independent') is not True or reviewer.get('saw_model_predictions') is not False
                or reviewer.get('saw_other_pass') is not False or reviewer.get('completed_before_arbitration') is not True
                or reviewer.get('guide_sha256') != manifest['guide'].get('sha256')
                or not isinstance(reviewer.get('method'), str) or reviewer.get('method') not in METHODS):
            raise ValueError('reviewer method/blindness/guide/seal declarations are incomplete or incompatible')
        text(reviewer.get('attestation_reference'), 'reviewer attestation_reference')
        name = reviewer.get('file')
        if not isinstance(name, str) or name in names: raise ValueError('two separately supplied pass files are required')
        names.add(name)
    arbitration = manifest.get('arbitration')
    if arbitration is not None:
        if (not isinstance(arbitration, dict) or arbitration.get('used_model_predictions') is not False
                or arbitration.get('after_independent_passes') is not True
                or not isinstance(arbitration.get('method'), str) or arbitration.get('method') not in METHODS
                or arbitration.get('sealed_passes_sha256') != [r['sha256'] for r in reviewers]):
            raise ValueError('arbitration must follow and pin both sealed independent passes without predictions')
        text(arbitration.get('arbiter_id'), 'arbiter_id')
        text(arbitration.get('attestation_reference'), 'arbitration attestation_reference')
    # Validate every path/alias/digest before parsing any annotation labels.
    files = {key: pinned_file(directory, manifest[key]) for key in ('guide', 'cohort')}
    files['passes'] = [pinned_file(directory, r) for r in reviewers]
    if len({p.resolve() for p in files['passes']}) != 2: raise ValueError('review passes alias the same file')
    if arbitration is not None: files['arbitration'] = pinned_file(directory, arbitration)
    return files


def cohort_index(records, source):
    if not isinstance(records, list) or not records: raise ValueError('review cohort is empty')
    index = {}
    for entry in records:
        if not isinstance(entry, dict) or set(entry) != {'pair_id', 'split', 'input_sha256', 'before_gold_sha256', 'stratum'}:
            raise ValueError('cohort must explicitly pin pair/split/input/before_gold/stratum')
        pid = entry['pair_id']
        if not isinstance(pid, str) or pid not in source or pid in index:
            raise ValueError('cohort contains duplicate or unapproved pair ID')
        row = source[pid]
        if (entry['split'] != row['split'] or (not isinstance(entry['stratum'], str) or entry['stratum'] not in STRATA)
                or entry['input_sha256'] != input_sha(row) or entry['before_gold_sha256'] != digest(old_spans(row))):
            raise ValueError('cohort text/gold/split identity differs from before-freeze')
        index[pid] = entry
    if {e['split'] for e in index.values()} != {'train', 'val'}:
        raise ValueError('review must include TRAIN and VAL under the same rule')
    selected_inputs = {entry['input_sha256'] for entry in index.values()}
    if any(input_sha(row) in selected_inputs and pid not in index for pid, row in source.items()):
        raise ValueError('review cohort must include every observation of selected identical inputs')
    return index


def pass_index(rows, source, cohort):
    index = {}
    for entry in rows:
        if (not isinstance(entry, dict) or set(entry) - {'pair_id', 'input_sha256', 'status', 'spans', 'rationale'}
                or not {'pair_id', 'input_sha256', 'status', 'spans'} <= set(entry)):
            raise ValueError('unexpected/incomplete pass fields; explicit format adapter required')
        pid = entry['pair_id']
        if not isinstance(pid, str) or pid not in cohort or pid in index: raise ValueError('pass cohort membership/duplicate differs')
        if entry['status'] != 'complete': raise ValueError('abstain/incomplete annotation is not clean; resolve before completion')
        if entry['input_sha256'] != cohort[pid]['input_sha256']: raise ValueError('pass input identity differs')
        index[pid] = spans(entry['spans'], source[pid]['model_output'])
    if set(index) != set(cohort): raise ValueError('both passes must cover the entire locked cohort, no dropped cases')
    return index


def binary_agreement(counts):
    n = sum(counts.values())
    if not n: return {'matrix_A_by_B': dict(counts), 'n': 0, 'observed_agreement': None, 'expected_agreement': None,
                      'cohen_kappa': None, 'undefined_reason': 'empty universe'}
    both0, a0b1, a1b0, both1 = (counts.get(k, 0) for k in ('0/0', '0/1', '1/0', '1/1'))
    observed = (both0+both1)/n
    expected = ((both0+a0b1)*(both0+a1b0)+(a1b0+both1)*(a0b1+both1))/(n*n)
    return {'matrix_A_by_B': {key: counts.get(key, 0) for key in ('0/0', '0/1', '1/0', '1/1')}, 'n': n,
            'observed_agreement': observed, 'expected_agreement': expected,
            'cohen_kappa': (observed-expected)/(1-expected) if expected < 1 else None,
            'undefined_reason': None if expected < 1 else 'expected agreement equals one'}


def iou(a, b):
    overlap = max(0, min(a['end'], b['end'])-max(a['start'], b['start'])+1)
    return overlap/(a['end']-a['start']+1+b['end']-b['start']+1-overlap)


def maximum_matches(left, right, *, threshold=.5, typed=False):
    """Symmetric maximum-cardinality agreement, NOT the product evaluator."""
    edges = [[j for j, b in enumerate(right) if (not typed or a['type'] == b['type']) and iou(a, b) >= threshold] for a in left]
    assigned = {}
    def augment(i, seen):
        for j in edges[i]:
            if j in seen: continue
            seen.add(j)
            if j not in assigned or augment(assigned[j], seen): assigned[j] = i; return True
        return False
    return sum(augment(i, set()) for i in range(len(left)))


def agreement(ids, source, left, right):
    pair, token = Counter(), Counter()
    totals = Counter()
    for pid in ids:
        a, b = left[pid], right[pid]; totals['spans_A'] += len(a); totals['spans_B'] += len(b)
        pair[f'{int(bool(a))}/{int(bool(b))}'] += 1
        for match in re.finditer(r'\S+', source[pid]['model_output']):
            def covered(rows):
                return any(s['start'] <= match.start() <= s['end'] or s['start'] <= match.end()-1 <= s['end'] for s in rows)
            token[f'{int(covered(a))}/{int(covered(b))}'] += 1
        for typed in (False, True):
            for threshold in (.5, 1.):
                totals[f'matched_iou_{threshold}_typed_{typed}'] += maximum_matches(a, b, threshold=threshold, typed=typed)
    denominator = totals['spans_A']+totals['spans_B']
    span = {key: {'matched': value, 'symmetric_f1': 2*value/denominator if denominator else None}
            for key, value in totals.items() if key.startswith('matched_')}
    return {'pairs': len(ids), 'spans_A': totals['spans_A'], 'spans_B': totals['spans_B'],
            'span_denominator': denominator, 'span_agreement': span,
            'pair_binary': binary_agreement(pair), 'token_binary': binary_agreement(token),
            'scope': 'inter-annotation agreement only; not product quality; product matcher unchanged'}


def arbitrate(rows, source, cohort, left, right):
    required = {pid for pid in cohort if left[pid] != right[pid] or left[pid] != old_spans(source[pid])}
    decisions = {}
    for entry in rows:
        if not isinstance(entry, dict) or set(entry) != {'pair_id', 'input_sha256', 'before_gold_sha256', 'spans', 'reason_code', 'reason'}:
            raise ValueError('arbitration must provide pinned before/after and an explicit reason')
        pid = entry['pair_id']
        if not isinstance(pid, str) or pid not in cohort or pid in decisions: raise ValueError('arbitration membership/duplicate differs')
        if (entry['input_sha256'] != cohort[pid]['input_sha256']
                or entry['before_gold_sha256'] != cohort[pid]['before_gold_sha256']
                or not isinstance(entry['reason_code'], str) or entry['reason_code'] not in REASONS):
            raise ValueError('arbitration source/reason differs')
        text(entry['reason'], 'arbitration reason')
        final = spans(entry['spans'], source[pid]['model_output'])
        if pid not in required and final != old_spans(source[pid]):
            raise ValueError('new arbiter-only edits outside disagreement/change set require another locked review')
        if final == old_spans(source[pid]) and entry['reason_code'] not in {'retain_after_disagreement', 'mixed'}:
            raise ValueError('unchanged final decision needs a retain-after-disagreement reason')
        decisions[pid] = dict(entry, spans=final)
    return required, decisions


def proposed_rows(source_groups, cohort, decisions):
    groups, changes = {}, []
    for role, rows in source_groups.items():
        result = []
        for original in rows:
            row = copy.deepcopy(original); pid = row['pair_id']; before = old_spans(row)
            final = decisions[pid]['spans'] if pid in decisions else before
            if final != before:
                row['pre_v6_review_spans'] = copy.deepcopy(row['spans'])
                row['spans'], row['clean'] = copy.deepcopy(final), not final
                row['v6_review'] = {'before_gold_sha256': digest(before), 'after_gold_sha256': digest(final),
                                    'stratum': cohort[pid]['stratum'], 'reason_code': decisions[pid]['reason_code']}
                changes.append({'pair_id': pid, 'split': role, 'stratum': cohort[pid]['stratum'],
                                'before': before, 'after': final, 'before_gold_sha256': digest(before),
                                'after_gold_sha256': digest(final), 'reason_code': decisions[pid]['reason_code'],
                                'reason': decisions[pid]['reason']})
            result.append(row)
        groups[role] = result
    seen = {}
    for rows in groups.values():
        for row in rows:
            key, value = input_sha(row), digest(old_spans(row))
            if key in seen and seen[key] != value: raise ValueError('proposed labels conflict for identical immutable inputs')
            seen[key] = value
    return groups, changes


def change_counts(changes):
    removed = added = unchanged = 0
    for change in changes:
        old = {canonical(s) for s in change['before']}; new = {canonical(s) for s in change['after']}
        removed += len(old-new); added += len(new-old); unchanged += len(old & new)
    return {'pairs_changed': len(changes), 'old_spans_removed_or_changed': removed,
            'new_spans_added_or_changed': added, 'exact_spans_unchanged_inside_changed_pairs': unchanged,
            'by_split': {role: sum(c['split'] == role for c in changes) for role in ('train', 'val')},
            'span_deltas_by_split': {role: {
                'old_spans_removed_or_changed': sum(len({canonical(s) for s in c['before']}-{canonical(s) for s in c['after']}) for c in changes if c['split'] == role),
                'new_spans_added_or_changed': sum(len({canonical(s) for s in c['after']}-{canonical(s) for s in c['before']}) for c in changes if c['split'] == role)} for role in ('train', 'val')},
            'by_reason': dict(Counter(c['reason_code'] for c in changes))}


def write_jsonl(path, rows):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b''.join(canonical(row)+b'\n' for row in rows))


def compare_bundle(bundle_path, registry, out, *, propose=False, root=ROOT, plan_sha=None):
    manifest = obj(bundle_path)
    # Approval metadata is verified before annotation labels; load_registry
    # independently checks before-data bytes/roles/non-symlink/non-hardlink IO.
    frozen, approved = load_approved_freeze(root=root)
    expected = {'approved_data_manifest_sha256': approved['approved_data_manifest_sha256'],
                'training_data_sha256': {role+'.jsonl': frozen['outputs'][role+'.jsonl']['sha256'] for role in ('train', 'val')}}
    files = validate_metadata(manifest, Path(bundle_path).parent, expected)
    train, val, data = load_registry(registry, root=root, with_provenance=True)
    groups = {'train': train, 'val': val}; source = {}
    for rows in groups.values():
        for row in rows:
            if row['pair_id'] in source: raise ValueError('approved registry contains duplicate review pair ID')
            source[row['pair_id']] = row
    cohort = cohort_index(obj(files['cohort']).get('records'), source)
    left, right = [pass_index(jsonl(path), source, cohort) for path in files['passes']]
    required, decisions = arbitrate(jsonl(files['arbitration']) if 'arbitration' in files else [], source, cohort, left, right)
    pending = required-set(decisions)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    report = {'provenance': provenance(), 'mode': 'propose' if propose else 'compare', **data,
              'plan_sha256': plan_sha, 'bundle_manifest_sha256': sha256(bundle_path), 'guide_sha256': manifest['guide']['sha256'],
              'cohort_sha256': manifest['cohort']['sha256'], 'passes_sha256': [r['sha256'] for r in manifest['reviewers']],
              'reviewers': [{k: r[k] for k in ('reviewer_id', 'method', 'independent', 'saw_model_predictions', 'saw_other_pass')}
                            for r in manifest['reviewers']],
              'independence_scope': 'external pre-existing declarations; CI does not certify reviewer identity/access history',
              'coordinator_prior_val_error_exposure': True, 'selection': manifest['selection'],
              'cohort_by_split_stratum': {role: dict(Counter(e['stratum'] for e in cohort.values() if e['split'] == role)) for role in groups},
              'coverage': {role: {'reviewed_pairs': sum(e['split'] == role for e in cohort.values()), 'registry_pairs': len(rows)}
                           for role, rows in groups.items()},
              'agreement': {role: agreement([pid for pid in cohort if source[pid]['split'] == role], source, left, right) for role in groups},
              'arbitration_required_pairs': len(required), 'arbitration_provided_pairs': len(decisions),
              'arbitration_pending_pairs': len(pending), 'review_approved': False, 'training_authorized': False,
              'proposal_written': False, 'held_read': False, 'model_predictions_used': False, 'integrity_passed': True,
              'next_parts_blocked': [2, 3, 4, 5, 6],
              'byte_identical_pass_files': manifest['reviewers'][0]['sha256'] == manifest['reviewers'][1]['sha256'],
              'human_review_declared': all(r['method'] == 'human' for r in manifest['reviewers'])
                  and (manifest['arbitration'] is None or manifest['arbitration']['method'] == 'human'),
              'all_pass': False, 'all_pass_scope': 'mechanical review proposal completion, NOT certified independence/model quality/approved registry'}
    report['agreement']['pooled'] = agreement(list(cohort), source, left, right)
    write_json(out/'v6-gold-review.json', report)
    write_json(out/'pending-arbitration.json', {'pair_ids': sorted(pending), 'scope': 'TRAIN/VAL review tasks, never predictions'})
    if propose:
        if pending: raise ValueError('arbitration incomplete; no proposed dataset or approval written')
        proposed, changes = proposed_rows(groups, cohort, decisions)
        outputs = {}
        for role, rows in proposed.items():
            path = out/'proposal'/(role+'.jsonl'); write_jsonl(path, rows)
            outputs[path.name] = {'sha256': sha256(path), 'pairs': len(rows), 'spans': sum(len(r['spans']) for r in rows)}
        write_jsonl(out/'changes.jsonl', changes)
        before_manifest = {'source_registry': expected, 'membership_and_texts_unchanged': True}
        write_json(out/'before-manifest.json', before_manifest)
        after_manifest = {'schema': 'v6-reviewed-train-val-proposal-v1', 'parent': expected, 'outputs': outputs,
                          'bundle_manifest_sha256': sha256(bundle_path), 'change_log_sha256': sha256(out/'changes.jsonl'),
                          'cohort_sha256': manifest['cohort']['sha256'], 'source_tool_sha256': sha256(Path(__file__)),
                          'approved': False, 'training_authorized': False, 'held_read': False,
                          'all_registry_rows_manually_verified': False, 'reviewed_pairs': len(cohort)}
        write_json(out/'after-manifest.json', after_manifest)
        report.update(proposal_written=True, change_counts=change_counts(changes), all_pass=True,
                      before_manifest_sha256=sha256(out/'before-manifest.json'), after_manifest_sha256=sha256(out/'after-manifest.json'),
                      change_log_sha256=sha256(out/'changes.jsonl'))
        write_json(out/'v6-gold-review.json', report)
    return report


def checked_plan(plan_path, *, root=ROOT):
    plan = obj(plan_path)
    if plan.get('schema') != PLAN_SCHEMA:
        raise ValueError('unknown V6 review plan schema')
    frozen, approved = load_approved_freeze(root=root)
    if plan['before_registry'] != {'approved_data_manifest_sha256': approved['approved_data_manifest_sha256'],
                                   'training_data_sha256': {k: frozen['outputs'][k]['sha256'] for k in ('train.jsonl', 'val.jsonl')}}:
        raise ValueError('V6 parent registry pin differs')
    for name, expected in plan['protocol_files_sha256'].items():
        pinned_file(root, {'file': name, 'sha256': expected})
    return plan


def registered_bundle(plan_path, bundle_path, *, root=ROOT):
    plan = checked_plan(plan_path, root=root)
    if plan.get('state') != 'registered_existing_review_bundle':
        raise ValueError('existing guide/cohort/sealed-pass metadata must be registered BEFORE label import')
    text(plan.get('registration_reference'), 'published review metadata registration_reference')
    if sha256(_regular_file(bundle_path)) != valid_sha(plan.get('review_bundle_manifest_sha256')):
        raise ValueError('supplied review bundle differs from pre-import registered metadata SHA')
    return sha256(plan_path)


def preflight(plan_path, out, *, root=ROOT):
    plan = checked_plan(plan_path, root=root)
    if plan.get('state') != 'awaiting_external_review_bundle':
        raise ValueError('Part1 preflight requires an explicit pending-review plan, not invented completion')
    report = {'provenance': provenance(), 'mode': 'preflight', 'plan_sha256': sha256(plan_path),
              'before_registry': plan['before_registry'], 'integrity_passed': True,
              'review_approved': False, 'gold_review_completed': False, 'proposal_written': False,
              'training_authorized': False, 'next_parts_blocked': [2, 3, 4, 5, 6],
              'agreement': None, 'gold_changes': None, 'held_read': False, 'corpus_text_read': False,
              'all_pass': False, 'all_pass_scope': 'campaign blocked on absent A/B/original guide/cohort/arbitration, not a negative quality result'}
    write_json(Path(out)/'v6-gold-review.json', report)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('preflight', 'compare', 'propose'), default='preflight')
    p.add_argument('--plan', default='data/model_session_v6_plan.json')
    p.add_argument('--bundle-manifest'); p.add_argument('--registry', default='out/data')
    p.add_argument('--out', default='out/v6-gold-review'); a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('V6 review is CI workflow_dispatch only; refuse before local/protected IO')
    out = Path(a.out).absolute()
    if ('..' in out.parts or not out.is_relative_to(ROOT/'out') or out == ROOT/'out' or out == (ROOT/'out/data')
            or out.is_symlink() or any(parent.is_symlink() for parent in out.parents)):
        p.error('review output must be a distinct non-symlink directory under out/, never the approved registry')
    registry = Path(a.registry).absolute()
    if a.mode != 'preflight' and ('..' in registry.parts or registry != ROOT/'out/data'):
        p.error('review source is the original approved out/data registry, never arbitrary/held paths')
    if out == registry or out in registry.parents or registry in out.parents:
        p.error('review output must not overlap the approved registry')
    if any((out/name).exists() for name in ('v6-gold-review.json', 'proposal', 'changes.jsonl', 'before-manifest.json', 'after-manifest.json')):
        p.error('fresh review output required; refuse stale proposal/report reuse')
    if a.mode == 'preflight' and a.bundle_manifest: p.error('preflight does not accept review data')
    if a.mode != 'preflight' and not a.bundle_manifest: p.error('existing independent review bundle required; never synthesize annotators')
    if a.bundle_manifest:
        bundle = Path(a.bundle_manifest).absolute()
        allowed = (ROOT/'data/reviews/v6', ROOT/'out/v6-review-inputs')
        if '..' in bundle.parts or bundle.name != 'manifest.json' or not any(bundle.is_relative_to(folder) for folder in allowed):
            p.error('review manifest must be under data/reviews/v6 or out/v6-review-inputs; never arbitrary/held IO')
    if a.bundle_manifest and out in Path(a.bundle_manifest).absolute().parents:
        p.error('review output must not contain the sealed review inputs')
    if a.mode == 'preflight': report = preflight(a.plan, out)
    else:
        plan_sha = registered_bundle(a.plan, a.bundle_manifest)
        report = compare_bundle(a.bundle_manifest, a.registry, out, propose=a.mode == 'propose', plan_sha=plan_sha)
    print(json.dumps({k: report[k] for k in ('mode', 'integrity_passed', 'review_approved', 'training_authorized', 'proposal_written', 'all_pass')}, ensure_ascii=False))
    return 0  # campaign status is explicit in JSON; CLI success is mechanics only


if __name__ == '__main__': raise SystemExit(main())
