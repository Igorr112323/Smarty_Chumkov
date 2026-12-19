"""Source-pinned final V6 numerics. Real inputs/fits/quality are manual CI only.

The closed SELECT/QC runners are never called. Their pure extraction, estimator,
export and fixed-evaluator helpers are reused with pinned bytes. A new exclusion
DAG, not pooled in-sample meta scoring, defines every supervised operation.
"""
import argparse
import ast
import hashlib
import copy
from contextlib import contextmanager
import gc
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as j, final_campaign_v6 as core, oof_v6 as oof
from tools.data_quality import inspect_strict, pair_key, text_hash
from tools.protocol_common import provenance, sha256, write_json as _write_json
from tools.review_gold_v6 import digest

PLAN = 'data/v6_final_numerical_plan.json'
BASES = ('winner', 'silver', 'baseline')
COMBINERS = ('average', 'logistic', 'gbm')
PREREQUISITES = {'silver-preflight': ('arbitrate',), 'silver': ('silver-preflight',),
                 'stack': ('silver',), 'freeze': ('silver', 'stack'), 'val': ('freeze',)}
SILVER_SOURCE = 'v6_ai_assisted_silver250'
STAGES = {'numerical-fixtures', *PREREQUISITES}


def write_json(path, value):
    """Portable evidence: never serialize local sets as an unstable repr."""
    def plain(v):
        if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
        if isinstance(v, (tuple, list)): return [plain(x) for x in v]
        if isinstance(v, (set, frozenset)): return [plain(x) for x in sorted(v)]
        return v
    _write_json(path, plain(value))


def read(path):
    return j.strict_json(j.regular(path).read_bytes())


def portable_meta_predictor(model):
    if model.get('kind') == 'linear':
        from spanver.local_ranker import logistic
        return lambda vector: logistic(vector, model['params'], model['n_features'])
    from tools.boosting_v6_next import predictor
    return predictor(model)


def plan(*, root=ROOT):
    root = Path(root); p = core.read(PLAN, root=root)
    if (p.get('schema') != 'v6-final-numerical-plan-v1' or p.get('base_families') != list(BASES)
            or p.get('combiners') != list(COMBINERS) or p.get('silver_weight') != .2
            or p.get('outer_folds') != 3 or p.get('meta_folds') != 3
            or p.get('resamples') != 20000 or p.get('seed') != 20261203
            or p.get('final_margin') != {'hard_FPR': .4, 'preferred_FPR': .38, 'maximum_F1_loss': .005}
            or p.get('held_authorized') is not False or p.get('intermediate_VAL_authorized') is not False
            or p.get('dispatches_per_corpus_stage') != 1
            or p.get('silver_new_base_bundles') != 18 or p.get('stack_new_base_bundles') != 54
            or p.get('stack_new_meta_bundles') != 12
            or p.get('final_annotation_sha256') != 'ed57c3d02548e730239876f9315a23c18779a2fc74b0478f1494c5b081977ce3'):
        raise ValueError('registered final numerical scope, DAG, budgets and margin required')
    required = {'tools/final_numeric_v6.py', 'tests/test_final_numeric_v6.py', core.AUTHORITY,
                'data/v6_final_campaign/arbitrate-receipt.json', 'data/v6_ai250/final.jsonl',
                'tools/run_contract40_v6.py', 'tools/run_oof_v6.py', 'tools/levers_learning_v6.py',
                'tools/bootstrap_v6.py', 'spanver/evaluate.py', '.github/workflows/v6-final-campaign.yml'}
    pins = p.get('files_sha256', {})
    if not required <= set(pins): raise ValueError('complete independent numerical source pins required')
    for name, expected in pins.items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(j.regular(root / rel)) != expected:
            raise ValueError('final numerical source pin differs: ' + name)
    serialization_amendment(p, root=root)
    return p


def serialization_amendment(p, *, root=ROOT):
    root = Path(root)
    if (p.get('serialization_amendment') != 'data/v6_final_numerical_serialization_amendment.json'
            or p.get('compatible_prior_numerical_plan_sha256') != 'a3b9864df3f4cba7dd4fffe0fc77128d4870b9fbe02cde2a8b4e209be4591e80'):
        raise ValueError('explicit input-only serialization amendment required, not a protocol reset')
    a = core.read(p['serialization_amendment'], root=root)
    if (a['schema'] != 'v6-final-numeric-serialization-technical-amendment-v1'
            or a['parent_numerical_plan_path'] != 'data/v6_final_numerical_initial_plan.json'
            or a['parent_numerical_plan_sha256'] != p['compatible_prior_numerical_plan_sha256']
            or sha256(j.regular(root / a['parent_numerical_plan_path'])) != a['parent_numerical_plan_sha256']):
        raise ValueError('immutable exact parent numerical registration required')
    parent = core.read(a['parent_numerical_plan_path'], root=root)
    if (a['parent_numerical_source_sha256'] != parent['files_sha256']['tools/final_numeric_v6.py']
            or any(p.get(k) != v for k, v in parent.items() if k != 'files_sha256')):
        raise ValueError('serialization repair may not change the parent scientific protocol or parameters')
    tree = ast.parse(j.regular(root / 'tools/final_numeric_v6.py').read_bytes())
    current = {n.name: hashlib.sha256(ast.dump(n, include_attributes=False).encode()).hexdigest()
               for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    if any(current.get(k) != v for k, v in a['unchanged_AST_sha256'].items()):
        raise ValueError('model/exclusion/estimator/calibration/metric function changed in serialization-only repair')
    return a


def compatible_prior(stage, body, p):
    if body.get('numerical_plan_sha256') == sha256(ROOT / PLAN): return True
    a = serialization_amendment(p)
    expected = a['compatible_parent_stage_heads'].get(stage)
    if (not expected or body.get('numerical_plan_sha256') != a['parent_numerical_plan_sha256']
            or body['provenance']['sha'] != expected or body['TRAIN_admitted_pairs'] != 250
            or body['evaluation_reference_sha256'] != '3f4a86cea1f8c32cd8cb3a1d528a56707abfdb099e45d12d0e85e812117736b8'):
        return False
    if stage == 'silver-preflight': return body['model_fits_performed'] is False and body['prefit_base_populations'] == 18
    if stage == 'silver': return body['all_refits_exact'] is True and body['new_base_fit_bundles'] == 18
    return False


def guard(stage):
    if stage not in STAGES: raise ValueError('registered numerical stage required')
    core.context(stage); p = plan()
    if stage == 'numerical-fixtures': return p
    _, fixture = core.verify_live_receipt('data/v6_final_campaign/numerical-fixtures-receipt.json')
    if (fixture['numerical_plan_sha256'] != sha256(ROOT / PLAN) or fixture['corpus_opened'] is not False
            or fixture['tests'] < 1 or any(fixture[k] for k in ('failures', 'errors', 'skipped'))):
        raise ValueError('same-plan corpus-free zero-skip numerical CI fixtures required')
    for previous in PREREQUISITES[stage]:
        _, body = core.verify_live_receipt('data/v6_final_campaign/' + previous + '-receipt.json')
        if previous == 'arbitrate':
            if body['final_sha256'] != p['final_annotation_sha256'] or body['complete_pairs'] != 250:
                raise ValueError('all250 exact successful arbitration required')
        elif not compatible_prior(previous, body, p):
            raise ValueError('same scientific numerical plan, or exact serialization-unaffected parent stage, required')
    if stage == 'silver':
        _, body = core.verify_archive('data/v6_final_campaign/silver-preflight-receipt.json')
        if body['model_fits_performed'] is not False or body['TRAIN_admitted_pairs'] != 250:
            raise ValueError('actual successful no-fit silver admission required')
    for source in p['sources'].values(): verify_source(source)
    return p


def verify_source(s):
    r = j.gh('actions/runs/' + str(s['run_id']))
    a = j.gh('actions/artifacts/' + str(s['artifact_id']))
    if (r['id'] != s['run_id'] or r['status'] != 'completed' or r['conclusion'] != s['conclusion']
            or r['head_sha'] != s['head_sha'] or r['run_attempt'] != 1 or r['event'] != s['event']
            or a['id'] != s['artifact_id'] or a['expired'] or a['name'] != s['artifact_name']
            or a['digest'] != s['artifact_digest'] or a['workflow_run']['id'] != r['id']
            or a['workflow_run']['head_sha'] != r['head_sha']):
        raise ValueError('exact successful original numerical source identity required')
    return r, a


def source_specs(stage, p):
    names = ('front', 'features') if stage == 'val' else tuple(p['sources'])
    result = {name: p['sources'][name] for name in names}
    predecessors = {'silver-preflight': (), 'silver': ('silver-preflight',),
                    'stack': ('silver',), 'freeze': ('silver', 'stack'), 'val': ('freeze',)}[stage]
    for previous in predecessors:
        r, _ = core.verify_archive('data/v6_final_campaign/' + previous + '-receipt.json')
        a = next(x for x in r['all_artifacts'] if x['name'] == 'v6-final-' + previous + '-raw')
        result[previous] = {'run_id': r['run_id'], 'head_sha': r['head_sha'], 'event': r['event'],
                           'conclusion': 'success', 'artifact_id': a['id'], 'artifact_name': a['name'],
                           'artifact_digest': a['digest']}
    return result


def download_sources(stage, p):
    # Only metadata is read in the workspace; this entry point requires real CI.
    core.source_guard(stage)
    out = ROOT / 'out/final-sources'; out.mkdir(parents=True, exist_ok=False)
    receipts = {}
    for name, s in source_specs(stage, p).items():
        r, a = verify_source(s); folder = out / name
        subprocess.run(['gh', 'run', 'download', str(s['run_id']), '--name', s['artifact_name'],
                        '--dir', str(folder)], check=True)
        receipts[name] = {'run': r, 'artifact': a}
    write_json(out / '_authenticated-sources.json', receipts)


def source_folder(name): return ROOT / 'out/final-sources' / name


def component_partition(rows, n=3):
    """Label/prediction-blind connected-component partition for nested meta fits."""
    if type(n) is not int or n < 2 or not rows or any(p.get('split') != 'train' for p in rows):
        raise ValueError('nonempty TRAIN and at least two subfolds required')
    if len({p['pair_id'] for p in rows}) != len(rows): raise ValueError('unique partition IDs required')
    lineage = oof.lineage_index(rows)
    parent, owners = list(range(len(rows))), {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, row in enumerate(rows):
        for key in sorted(lineage[row['pair_id']]):
            if key in owners: parent[find(i)] = find(owners[key])
            else: owners[key] = i
    groups = {}
    for i in range(len(rows)): groups.setdefault(find(i), []).append(i)
    if len(groups) < n: raise ValueError('not enough independent components for nested cross-fit')
    ordered = sorted(groups.values(), key=lambda g: (-len(g), digest(sorted(rows[i]['pair_id'] for i in g))))
    assignment, sizes = {}, [0] * n
    for group in ordered:
        f = min(range(n), key=lambda k: (sizes[k], k))
        for i in group: assignment[rows[i]['pair_id']] = f
        sizes[f] += len(group)
    return assignment, sorted(ordered, key=lambda g: g[0])


def exclusion_graph(gold):
    """Six chains: out-of-chain calibration and disjoint outer evaluation."""
    outer, groups, info = oof.fold_assignment(gold)
    universe = set(outer); chains = []
    for f in range(3):
        test = {pid for pid in outer if outer[pid] == f}
        calibration = {pid for pid in outer if outer[pid] == (f + 1) % 3}
        for suffix, excluded, targets in (('-inner', test | calibration, calibration), ('', test, test)):
            train = universe - excluded
            nested, _ = component_partition([p for p in gold if p['pair_id'] in train])
            tasks = []
            for k in range(3):
                held = {pid for pid in train if nested[pid] == k}
                tasks.append({'slot': k, 'predict_ids': sorted(held), 'excluded_ids': sorted(excluded | held),
                              'fit_gold_ids': sorted(train - held)})
            chains.append({'name': f'outer-{f}' + suffix, 'outer_fold': f,
                           'excluded_ids': sorted(excluded), 'fit_gold_ids': sorted(train),
                           'predict_ids': sorted(targets), 'outer_test_ids': sorted(test),
                           'policy_calibration_ids': sorted(calibration), 'meta_crossfits': tasks})
    validate_graph(chains, universe)
    return chains, outer, groups, info


def validate_graph(chains, universe):
    universe = set(universe)
    if len({c['name'] for c in chains}) != len(chains): raise ValueError('duplicate chain')
    for c in chains:
        excluded, train, target = (set(c[k]) for k in ('excluded_ids', 'fit_gold_ids', 'predict_ids'))
        if train != universe - excluded or not target <= excluded or train & target:
            raise ValueError('chain evaluation/calibration must be excluded before every fit')
        seen = set()
        for t in c['meta_crossfits']:
            held, own, blocked = (set(t[k]) for k in ('predict_ids', 'fit_gold_ids', 'excluded_ids'))
            if (not held or own != train - held or blocked != excluded | held or seen & held
                    or own & (target | held) or not own):
                raise ValueError('entire base chain meta cross-fit exclusions violated')
            seen |= held
        if seen != train: raise ValueError('exactly one base-OOF meta row per chain training input required')
    return True


def lineage_join(parent, sources, silver):
    index = {}
    for p in parent + sources + silver:
        pid = p['pair_id']
        if pid in index and oof.identity(index[pid]) != oof.identity(p):
            raise ValueError('conflicting lineage identity')
        index[pid] = p
    return oof.lineage_index(list(index.values()))


def isolate(rows, excluded, lineage):
    """Full available source/donor/ancestor closure on both sides of a fit.

    Unlike a one-hop ID filter, a sibling sharing any upstream document/donor
    with a target is excluded too. Auxiliary bridges are dropped from fits, not
    used to silently merge/reallocate the frozen human-origin gold folds.
    """
    if any(q['pair_id'] not in lineage for q in rows + excluded):
        raise ValueError('complete source/ancestor graph required before exclusion')
    blocked = set().union(*(lineage[q['pair_id']] for q in excluded)) if excluded else set()
    kept = [q for q in rows if not lineage[q['pair_id']] & blocked]
    return kept, {'considered': len(rows), 'retained': len(kept),
                  'excluded_source_lineage': len(rows) - len(kept),
                  'retained_pair_order_sha256': digest([q['pair_id'] for q in kept]),
                  'excluded_ancestor_keys_sha256': digest(sorted(blocked)),
                  'known_parent_document_donor_overlap_after_exclusion': 0,
                  'transitive_closure_on_fit_and_target_sides': True}


def remove_duplicates(rows, silver):
    """Exact raw input replacement only, not fuzzy document or label selection."""
    exact = {(p['document_text'], p['model_output']) for p in silver}
    normalized_keys = {pair_key(p) for p in silver}
    kept, removed = [], []
    for p in rows:
        key = (p['document_text'], p['model_output'])
        if key in exact:
            if p.get('source_dataset') in {'gold_v3', 'mfava_train_v3'}:
                raise ValueError('silver cannot overwrite existing human-origin observation')
            removed.append(p['pair_id'])
        elif pair_key(p) in normalized_keys:
            raise ValueError('nonexact normalized duplicate needs explicit resolution, not automatic relabel')
        else: kept.append(p)
    return kept, removed


def admit_silver(items, final, records, originals):
    """Join only after both passes/arbitration. Weak labels never decide silver."""
    item_map = {p['annotation_id']: p for p in items}
    labels = {p['annotation_id']: p for p in final}
    lineage = {p['annotation_id']: p for p in records}
    if (len(item_map) != 250 or set(item_map) != set(labels) or set(item_map) != set(lineage)
            or len(records) != 250 or len(final) != 250):
        raise ValueError('every and only the complete original250 needs labels and lineage')
    core.h.validate_rows(final, item_map, complete_required=True)
    rows, natural_retired = [], []
    for aid in sorted(item_map):
        item, lab, rec = item_map[aid], labels[aid], lineage[aid]
        if rec['source_pair_id'] not in originals: raise ValueError('missing explicit silver source ancestor')
        src = originals[rec['source_pair_id']]
        if (src.get('split') != 'train' or item['document_text'] != src['document_text']
                or rec['source_document_sha256'] != text_hash(src['document_text'])):
            raise ValueError('silver input/source document or TRAIN role differs')
        natural = rec['origin'] == 'natural_upstream_generated_RAG_answer_after_MT'
        if natural:
            if (src.get('supervision_role') != 'MT_weak_TRAIN_only_never_evaluation_gold'
                    or item['model_output'] != src['model_output']):
                raise ValueError('natural observation must exactly replace its prior weak answer')
            natural_retired.append(src['pair_id'])
        elif rec['origin'] != 'controlled_new_answer' or src.get('source_dataset') != 'gold_v3':
            raise ValueError('unregistered controlled source rights/origin')
        row = copy.deepcopy(src)
        for key in ('weak_pair_label', 'weak_fact_units', 'annotation_reconciliation'):
            row.pop(key, None)
        row.update(pair_id=aid, split='train', document_text=item['document_text'], model_output=item['model_output'],
                   query_text=item['question_text'], spans=copy.deepcopy(lab['spans']), clean=not lab['spans'],
                   source_dataset=SILVER_SOURCE, source_pair_id=src['pair_id'],
                   supervision_role='ai_assisted_silver_TRAIN_only_never_evaluation',
                   boundary_gold_available=False, label_method='same_AI_A_B_sealed_then_reasoned_arbitration',
                   relative_gold_weight=.2, annotation_input_sha256=item['input_sha256'])
        rows.append(row)
    if len(natural_retired) != 125 or len(set(natural_retired)) != 125 or not inspect_strict(rows)['ok']:
        raise ValueError('exact125 natural plus125 controlled silver and strict geometry required')
    return rows, sorted(natural_retired)


def protected_exclusion(rows):
    # Opaque fingerprints only: no protected references/labels or VAL payloads.
    frozen, _ = __import__('tools.training_registry', fromlist=['load_approved_freeze']).load_approved_freeze()
    path = ROOT / 'data/protected_fingerprints.json'
    if sha256(path) != frozen['protected_fingerprints_sha256']: raise ValueError('opaque protection bytes differ')
    fp = read(path)
    keys = {k for role in fp['roles'].values() for k in role['document_keys']}
    ids = {i for role in fp['roles'].values() for i in role['pair_ids']}
    for p in rows:
        if p['pair_id'] in ids or oof.input_keys(p) & keys:
            raise ValueError('TRAIN source touches opaque evaluation component')
    return True


class Population:
    """Retained winning training recipe, unchanged QC gold-only evaluation.

    Winner/baseline retain their original front labels, as selected by closed QC.
    This is not a claim that reverting a QC correction improved a fresh test.
    New silver trains the lexical scorer and gate; no invented neural channels
    are substituted for unencoded silver. The five-channel head uses parent only.
    """
    def __init__(self, front, gold, silver, sources, cached):
        self.gold, self.silver, self.cached = gold, silver, cached
        self.parent, self.excluded = oof.eligible_parent(front['train.jsonl'])
        if not {q['pair_id'] for q in gold} <= {q['pair_id'] for q in self.parent}:
            raise ValueError('conservative source exclusions may not remove human-origin reference rows')
        self.lineage = lineage_join(self.parent, sources, silver)
        self.memo = None
        protected_exclusion(self.parent + sources + silver)

    def pools(self, excluded_ids):
        from spanver import lexical_v6
        from tools.detector_augmentation import generate
        from tools.levers_learning_v6 import build_pool
        key = tuple(sorted(excluded_ids)); universe = {p['pair_id'] for p in self.gold}
        if not set(key) <= universe: raise ValueError('unknown excluded gold ID')
        if self.memo is not None and self.memo[0] == key: return self.memo[1]
        self.memo = None; gc.collect()
        excluded = [p for p in self.gold if p['pair_id'] in excluded_ids]
        parent, parent_audit = isolate(self.parent, excluded, self.lineage)
        silver, silver_audit = isolate(self.silver, excluded, self.lineage)
        micro, augmentation = generate(parent, limit=1400)
        micro_lineage = oof.lineage_index(parent + micro)
        if oof.isolated(micro, excluded, micro_lineage)[0] != micro:
            raise ValueError('fit-only microclaim source/donor isolation failed')
        ordinary = parent + micro
        augmented, duplicates = remove_duplicates(ordinary, silver)
        augmented += silver
        if len({p['pair_id'] for p in augmented}) != len(augmented): raise ValueError('duplicate augmented ID')
        idf = lexical_v6.fit_idf(parent)  # Same fit-local parent-only IDF for matched arms.
        parent_cache = {q['pair_id']: self.cached[q['pair_id']] for q in parent}
        base = build_pool(ordinary, idf, cached=parent_cache, extended=True)
        plus = build_pool(augmented, idf, cached=parent_cache, extended=True)
        for pair, (left, right) in zip(plus.pairs, plus.offsets):
            if pair.get('source_dataset') == SILVER_SOURCE: plus.weights[left:right] *= .2
        hp = build_pool(parent, idf, cached=self.cached, extended=True)
        ledger = {'excluded_gold_ids': sorted(excluded_ids), 'parent': parent_audit, 'silver': silver_audit,
                  'parent_ids': [p['pair_id'] for p in parent], 'micro_ids': [p['pair_id'] for p in micro],
                  'silver_ids': [p['pair_id'] for p in silver], 'duplicate_weak_ids_removed': duplicates,
                  'augmentation': augmentation, 'fit_local_IDF_parent_ids': [p['pair_id'] for p in parent],
                  'head_generated_or_silver_channels_invented': False,
                  'head_silver_pairs': 0, 'silver_lexical_and_gate_weight_relative_to_gold': .2}
        result = (base, plus, hp, idf, ledger)
        self.memo = key, result
        return result


def load_population(p):
    from tools import contract40_completion_inputs_v6 as inp, run_qc_ordinary_v6 as qc
    from tools.registry_v6_next import load as load_prepared
    from tools.training_registry import load_auxiliary_registry
    front = inp.front_train(source_folder('front'))
    prepared, _ = load_prepared(source_folder('prepared'), front)
    fixed = qc.read_plain_TRAIN(source_folder('qc'))
    # Admission only, not a re-execution of the closed replay/QC/no-fit runners.
    from tools.qc_ablation_inputs_v6 import admit
    admission = admit(front, prepared, fixed)
    aux, _ = load_auxiliary_registry(source_folder('auxiliary') / 'registry', purpose='isolated_silver_experiment')
    old_weak = aux['silver_train.jsonl']
    originals = {row['pair_id']: row for row in front['train.jsonl'] + old_weak}
    if len(originals) != len(front['train.jsonl']) + len(old_weak):
        raise ValueError('unique approved parent and original weak lineage IDs required')
    if sha256(ROOT / 'data/v6_ai250/final.jsonl') != p['final_annotation_sha256']:
        raise ValueError('exact successful final250 SHA required')
    final = core.load_rows(ROOT / 'data/v6_ai250/final.jsonl')
    source_records = read(source_folder('prepared') / 'curator-only-source-lineage.json')['records']
    silver, retired = admit_silver(core.load_blind()['items'], final, source_records, originals)
    remaining, removed = remove_duplicates(old_weak, silver)
    if sorted(removed) != retired or len(remaining) != 625:
        raise ValueError('exact natural125 weak observations must be retired, not duplicated')
    cached = inp.cache_train(source_folder('features'), p, set(originals) - {q['pair_id'] for q in old_weak})
    pop = Population(front, fixed['gold-qc'], silver, old_weak, cached)
    chains, folds, groups, info = exclusion_graph(pop.gold)
    summary = {'TRAIN_admitted_pairs': 250, 'positive_silver_pairs': sum(bool(x['spans']) for x in silver),
               'silver_spans': sum(len(x['spans']) for x in silver), 'genuine_human_new_labels': 0,
               'old_natural_weak_observations_retired': len(retired), 'old_weak_625_added_to_winner': False,
               'exact_replacement_retired_ids_sha256': digest(retired),
               'silver_is_not_evaluation_gold': True, 'same_AI_correlation_acknowledged': True,
               'human_origin_reference_pairs': len(pop.gold), 'human_origin_reference_spans': sum(len(x['spans']) for x in pop.gold),
               'reference_sha256': digest(pop.gold), 'QC_admission': admission,
               'retained_winner_training_labels': 'original approved front labels, as retained by closed QC selection',
               'parent_sources_excluded_for_incomplete_lineage': pop.excluded}
    return pop, chains, folds, groups, info, summary


def recipe(family):
    if family not in BASES: raise ValueError('registered base family required')
    return {'architecture': 'common_base', 'training': 'parent_hgb', 'pretraining_sources': [],
            'gold_weight': 1., 'families': [] if family == 'baseline' else ['fuzzy_entities'], 'alpha': .1}


def prepare_base(pop, excluded, family):
    from tools import run_contract40_v6 as num, levers_learning_v6 as learn
    base, plus, hp, idf, ledger = pop.pools(excluded)
    pool = plus if family == 'silver' else base
    r = recipe(family)
    matrix, _ = learn.candidate_matrix([pool], tuple(r['families']))
    channels = num.shared.token_channels(hp, pop.cached)
    return pool, hp, idf, ledger, matrix, channels


def matrix_identity(matrix):
    from tools.qc_ablation_inputs_v6 import matrix_fingerprint
    return matrix_fingerprint(matrix)


def validate_matrix(matrix):
    import numpy as np
    x, y, w = (matrix[n] for n in ('vectors', 'labels', 'weights'))
    if (x.ndim != 2 or y.ndim != 1 or w.ndim != 1 or len(y) != len(x) or len(w) != len(y)
            or not np.isfinite(x).all() or not np.isfinite(y).all()
            or not np.isfinite(w).all() or (w < 0).any() or set(np.unique(y[w > 0])) != {0, 1}):
        raise ValueError('finite aligned pre-fit features, nonnegative weights and two classes required')
    if 'quality' in matrix:
        q = matrix['quality']
        if q.shape != y.shape or not np.isfinite(q).all() or ((q < 0) | (q > 1)).any():
            raise ValueError('finite aligned IoU targets in the unit interval required')
    return True


def base_signature(pool, hp, idf, lm, channels):
    return {'lexical': matrix_identity(dict(lm, coords=pool.coords)), 'head_input': matrix_identity({'vectors': hp.base, 'labels': hp.labels,
             'quality': hp.quality, 'weights': hp.weights, 'channels': channels, 'coords': hp.coords}),
            'lexical_pair_ids_sha256': digest([p['pair_id'] for p in pool.pairs]),
            'head_pair_ids_sha256': digest([p['pair_id'] for p in hp.pairs]), 'IDF_sha256': digest(idf)}


@contextmanager
def no_fit_guard():
    """Fail before estimator, inference, decoding, metrics or bootstrap in preflight."""
    from tools import run_contract40_v6 as num, run_oof_v6 as old, levers_learning_v6 as learn
    from tools import train_detector_ranker as train, train_model_head as head, bootstrap_v6 as boot
    from spanver import ensemble
    from spanver import evaluate
    import sklearn.linear_model, sklearn.ensemble
    from unittest.mock import patch
    from contextlib import ExitStack
    def refuse(*args, **kwargs):
        raise AssertionError('silver no-fit attempted estimator/inference/metrics/selection/bootstrap')
    bindings = [(num, n) for n in ('score', 'probabilities', 'execute', 'fit_bundle', 'exact_refit')]
    bindings += [(old, n) for n in ('execute_spec', 'summarize_comparisons')]
    bindings += [(learn, n) for n in ('fit_one', 'predictions')]
    bindings += [(train, n) for n in ('fit', 'fit_pair_matrix')]
    bindings += [(head, 'fit'), (ensemble, 'decode'), (evaluate, 'metrics'), (boot, 'weights')]
    bindings += [(sklearn.linear_model.LogisticRegression, 'fit'),
                 (sklearn.ensemble.HistGradientBoostingClassifier, 'fit'),
                 (sklearn.ensemble.HistGradientBoostingRegressor, 'fit')]
    bindings += [(sys.modules[__name__], n) for n in ('fit_base', 'fit_meta', 'fit_components',
                  'score_base', 'measured', 'select_policy', 'uncertainty', 'exact_fit')]
    with ExitStack() as stack:
        for obj, name in bindings: stack.enter_context(patch.object(obj, name, refuse))
        yield


def preflight(pop, chains, raw, p):
    import numpy as np
    signatures = {}
    for chain in chains:
        signatures[chain['name']] = {}
        for family in BASES:
            pool, hp, idf, ledger, lm, channels = prepare_base(pop, chain['excluded_ids'], family)
            validate_matrix(lm)
            validate_matrix({'vectors': np.concatenate((hp.base, channels), axis=1),
                             'labels': hp.labels, 'quality': hp.quality, 'weights': hp.weights})
            own = raw / 'prefit' / chain['name'] / family
            own.mkdir(parents=True, exist_ok=False)
            np.savez_compressed(own / 'lexical.npz', **lm, coords=pool.coords)
            np.savez_compressed(own / 'head-input.npz', base=hp.base, channels=channels,
                                labels=hp.labels, quality=hp.quality, weights=hp.weights, coords=hp.coords)
            write_json(own / 'identities-and-exclusions.json', {'lexical_ids': [x['pair_id'] for x in pool.pairs],
                'lexical_offsets': pool.offsets, 'head_ids': [x['pair_id'] for x in hp.pairs],
                'head_offsets': hp.offsets, 'IDF': idf, 'isolation': ledger})
            signatures[chain['name']][family] = base_signature(pool, hp, idf, lm, channels)
        print('FINAL NO-FIT admitted matrices', chain['name'], flush=True)
    # Validate every later stack/final population's source graph now, without
    # feature extraction, labels-as-fold-keys or any estimator/inference call.
    graphs = []
    for c in chains:
        for task in c['meta_crossfits']:
            excluded = [q for q in pop.gold if q['pair_id'] in task['excluded_ids']]
            for rows in (pop.parent, pop.silver): isolate(rows, excluded, pop.lineage)
            graphs.append({'chain': c['name'], **task})
    write_json(raw / 'prefit-signatures.json', signatures)
    write_json(raw / 'exclusion-DAG.json', chains)
    return {'all_input_pools_validated': True, 'model_fits_performed': False,
            'model_inference_performed': False, 'OOF_metrics_or_bootstrap_performed': False,
            'prefit_base_populations': 18, 'future_stack_crossfit_populations': len(graphs),
            'all_future_meta_base_exclusions_validated_before_first_fit': True,
            'prefit_signature_sha256': sha256(raw / 'prefit-signatures.json'),
            'exclusion_DAG_sha256': sha256(raw / 'exclusion-DAG.json')}


def require_numeric_ci():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')
            or os.environ.get('GITHUB_REF') != 'refs/heads/' + core.evidence.BRANCH):
        raise ValueError('fits/inference/quality only in explicit first-attempt current-branch manual CI')


def fit_components(folder, specs, p):
    from tools import run_oof_v6 as old
    models = {}
    for key, spec in specs.items():
        if spec['kind'] == 'meta_gbm':
            from tools.levers_learning_v6 import fit_one
            if spec['parameters'] != p['meta_gbm_parameters']: raise ValueError('unregistered meta GBM parameters')
            matrix = old.read_matrix(folder, spec)
            estimator, models[key] = fit_one('lexical', matrix, p['meta_gbm_parameters'])
            import numpy as np
            ix = np.unique(np.linspace(0, len(matrix['vectors'])-1, min(1000, len(matrix['vectors'])), dtype=int))
            x = matrix['vectors'][ix]; fn = portable_meta_predictor(models[key])
            if np.max(np.abs(estimator.predict_proba(x)[:, 1] - np.asarray([fn(v) for v in x]))) > 1e-10:
                raise ValueError('meta GBM sklearn/export probability parity failed')
        elif spec['kind'] == 'meta_logistic':
            if spec['parameters'] != p['meta_logistic_parameters']: raise ValueError('unregistered meta logistic parameters')
            from tools.train_detector_ranker import fit_pair_matrix
            m = old.read_matrix(folder, spec)
            models[key] = {'kind': 'linear', 'params': fit_pair_matrix(m['vectors'], m['labels'], m['weights']), 'n_features': 3}
        else:
            models[key], _ = old.execute_spec(folder, spec, p)
    return models


def exact_fit(folder, specs, p):
    require_numeric_ci()
    models = fit_components(folder, specs, p)
    proof = folder / 'refit-proof.json'
    write_json(proof, {'schema': 'v6-final-numeric-refit-v1', 'source_sha': provenance()['sha'],
                      'numerical_plan_sha256': sha256(ROOT / PLAN), 'components': specs})
    target = folder / 'independent-repeat'
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--repeat', str(proof.resolve()),
                    '--repeat-out', str(target.resolve())], check=True)
    if j.canonical(models) != j.canonical(read(target / 'models.json')):
        raise ValueError('independent-process exact numerical refit mismatch')
    write_json(folder / 'models.json', models)
    return models


def repeat(path, out, p):
    require_numeric_ci(); proof = read(path); out = Path(out)
    if (proof['schema'] != 'v6-final-numeric-refit-v1' or proof['source_sha'] != provenance()['sha']
            or proof['numerical_plan_sha256'] != sha256(ROOT / PLAN)
            or out.resolve() != Path(path).resolve().parent / 'independent-repeat'):
        raise ValueError('exact source/plan and independent numeric-only proof layout required')
    write_json(out / 'models.json', fit_components(Path(path).parent, proof['components'], p))


def fit_base(pop, excluded, family, folder, p, expected=None):
    import numpy as np
    from tools import run_contract40_v6 as num, run_oof_v6 as old, levers_learning_v6 as learn
    pool, hp, idf, ledger, lm, channels = prepare_base(pop, excluded, family)
    signature = base_signature(pool, hp, idf, lm, channels)
    if expected is not None and signature != expected: raise ValueError('prefit matrix identity changed before fit')
    validate_matrix(lm); folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    np.save(folder / 'lexical-coordinates.npy', pool.coords, allow_pickle=False)
    np.save(folder / 'head-coordinates.npy', hp.coords, allow_pickle=False)
    # Scorer must precede gate/head input construction. Each fit component has
    # its own independent subprocess exact refit, including the scorer.
    lm_spec = old.spec_matrix(folder, 'lexical', lm, 'lexical', p['lexical_parameters'])
    lexical = exact_fit(folder, {'lexical': lm_spec}, p)['lexical']
    r = recipe(family); lp = num.probabilities(pool, r, {}, lexical)
    gm = learn.gate_matrix([pool], lp)
    for i, pair in enumerate(pool.pairs):
        if pair.get('source_dataset') == SILVER_SOURCE: gm['weights'][i] *= .2
    hm, _ = learn.candidate_matrix([hp], ())
    hm['vectors'] = np.concatenate((hp.base, channels, num.probabilities(hp, r, {}, lexical)[:, None]), axis=1)
    tail = folder / 'gate-and-head'; tail.mkdir()
    specs = {'gate': old.spec_matrix(tail, 'gate', gm, 'gate', {}),
             'head': old.spec_matrix(tail, 'head', hm, 'head', p['head_parameters'])}
    other = exact_fit(tail, specs, p)
    models = dict(lexical=lexical, **other)
    write_json(folder / 'base-models.json', models); write_json(folder / 'idf.json', idf)
    write_json(folder / 'identities-and-exclusions.json', {'isolation': ledger,
        'lexical_ids': [q['pair_id'] for q in pool.pairs], 'lexical_offsets': pool.offsets,
        'head_ids': [q['pair_id'] for q in hp.pairs], 'head_offsets': hp.offsets})
    bundle = {'family': family, 'recipe': r, 'model_sha256': sha256(folder / 'base-models.json'),
              'idf_sha256': sha256(folder / 'idf.json'), 'signature': signature,
              'independent_process_all3_components_exact': True,
              'lexical_matrix': old.matrix_stats(lm), 'gate_matrix': old.matrix_stats(gm), 'head_matrix': old.matrix_stats(hm)}
    write_json(folder / 'fit-result.json', bundle)
    return models, idf, bundle


def score_base(rows, models, idf, family, cached):
    from tools import run_contract40_v6 as num
    return num.score(num.evaluation_pool(rows, recipe(family), cached, idf), recipe(family), cached, models)


def measured(rows, tables, policy):
    from spanver.evaluate import metrics
    from tools.levers_learning_v6 import predictions
    pred = predictions(rows, tables, policy)
    return metrics(rows, lambda q: pred[q['pair_id']]), pred


def point_key(raw):
    s, t = raw['span_level'], raw['token_level']
    return (s['f1'], -t['fpr'], s['recall'], s['precision'], -s['fp'])


def choose_margin(cells, margin=None):
    margin = margin or {'hard_FPR': .4, 'preferred_FPR': .38, 'maximum_F1_loss': .005}
    hard = [c for c in cells if c['metrics']['token_level']['fpr'] <= margin['hard_FPR']]
    if not hard: raise ValueError('at least an all-empty feasible point required')
    best = max(hard, key=lambda c: point_key(c['metrics']))
    preferred = [c for c in hard if c['metrics']['token_level']['fpr'] <= margin['preferred_FPR']]
    safer = max(preferred, key=lambda c: point_key(c['metrics'])) if preferred else None
    take = safer is not None and best['metrics']['span_level']['f1'] - safer['metrics']['span_level']['f1'] <= margin['maximum_F1_loss'] + 1e-12
    return (safer if take else best), {'hard_best_F1': best['metrics']['span_level']['f1'],
        'preferred_best_F1': safer['metrics']['span_level']['f1'] if safer else None,
        'preferred_selected': take, 'margin_rule': margin,
        'loss_for_margin': best['metrics']['span_level']['f1'] - safer['metrics']['span_level']['f1'] if safer else None}


def select_policy(rows, tables, p):
    """Bounded fresh TRAIN-only risk/type/gate search, never VAL or inherited cuts."""
    from spanver import ensemble
    from tools.campaign_fnfp import Evaluator
    if not rows or any(q.get('split') != 'train' for q in rows): raise ValueError('TRAIN-only policy calibration')
    base = copy.deepcopy(p['base_policy']); opts = p['selector']
    evaluator = Evaluator(rows, [], tables, base); cells = {}; order = []
    def evaluate(policy, stage):
        key = digest(policy)
        if key not in cells:
            result = evaluator.measure(policy)['val']
            cells[key] = {'policy': copy.deepcopy(policy), 'metrics': result, 'stage': stage}; order.append(key)
        return cells[key]
    def grid(values, cap):
        values = sorted(set(float(v) for v in values))
        if len(values) > cap: values = [values[round(i * (len(values) - 1) / (cap - 1))] for i in range(cap)]
        return sorted({0., 1. + 1e-10, *(max(0., v-1e-10) for v in values), *(min(1.+1e-10, v+1e-10) for v in values)})
    def proposal(policy, **changes):
        own = copy.deepcopy(policy); own.update(changes); return own
    values = [r['risk'] for q in rows for r in tables[q['pair_id']]['rows']]
    global_cells = []
    evaluate(base, 'fresh initialization')
    for cut in grid(values, opts['global_cap']):
        global_cells.append(evaluate(proposal(base, thresholds=dict.fromkeys(ensemble.FAMILIES, cut-base['margin'])), 'global'))
    gates = grid([tables[q['pair_id']]['gate_probability'] for q in rows], opts['gate_cap'])
    type_grids = {f: grid([r['risk'] for q in rows for r in tables[q['pair_id']]['rows'] if r['precision_type'] == f], opts['class_cap']) for f in ensemble.FAMILIES}
    for budget in (.4, .38):
        def rank(cell):
            raw = cell['metrics']; return (raw['span_level']['f1'] - 2. * max(0., raw['token_level']['fpr'] - budget), *point_key(raw))
        feasible = [c for c in global_cells if c['metrics']['token_level']['fpr'] <= budget]
        seeds = [max(global_cells, key=rank), max(feasible, key=lambda c: point_key(c['metrics']))]
        for seed in {digest(c['policy']): c for c in seeds}.values():
            current = seed
            for iteration in range(opts['passes']):
                before = digest(current['policy'])
                for family in ensemble.FAMILIES:
                    trials = [current]
                    for cut in type_grids[family]:
                        po = copy.deepcopy(current['policy']); po['thresholds'][family] = cut - po['margin']
                        trials.append(evaluate(po, 'type:' + family))
                    current = max(trials, key=rank)
                current = max([current] + [evaluate(proposal(current['policy'], gate=cut), 'gate') for cut in gates], key=rank)
                if digest(current['policy']) == before: break
    chosen, receipt = choose_margin(list(cells.values()), p['final_margin'])
    return chosen['policy'], chosen['metrics'], {**receipt, 'cells': [cells[k] for k in order],
        'calibration_ids_sha256': digest([q['pair_id'] for q in rows]), 'VAL_used': False,
        'bounded_not_exhaustive': True, 'legacy_val_field_is_TRAIN_calibration': True}


def write_raw_manifest(raw):
    entries = []
    for path in sorted(Path(raw).rglob('*')):
        if path.is_symlink(): raise ValueError('numerical evidence may not contain links')
        if path.is_file() and path.name != 'numerical-files.json':
            entries.append({'path': path.relative_to(raw).as_posix(), 'sha256': sha256(path), 'bytes': path.stat().st_size})
    write_json(Path(raw) / 'numerical-files.json', entries)
    return {'raw_manifest_sha256': sha256(Path(raw) / 'numerical-files.json'),
            'raw_file_count': len(entries), 'raw_total_bytes': sum(q['bytes'] for q in entries)}


def prior_source(stage):
    _, body = core.verify_archive('data/v6_final_campaign/' + stage + '-receipt.json')
    directory = source_folder(stage); manifest = directory / 'numerical-files.json'
    if sha256(manifest) != body['raw_manifest_sha256']: raise ValueError('prior raw file-manifest SHA differs')
    entries = read(manifest)
    for entry in entries:
        rel = Path(entry['path'])
        if rel.is_absolute() or '..' in rel.parts: raise ValueError('contained numerical evidence path required')
        path = j.regular(directory / rel)
        if path.stat().st_size != entry['bytes'] or sha256(path) != entry['sha256']:
            raise ValueError('prior numerical raw file bytes differ')
    return directory, body


def uncertainty(gold, predictions, groups, comparisons, p, directory):
    from tools.run_oof_v6 import summarize_comparisons
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    return summarize_comparisons(gold, predictions, groups, comparisons, p, directory)


def bundle_models(directory, chain, family):
    folder = Path(directory) / 'fits' / chain / family
    result = read(folder / 'fit-result.json')
    if (result['model_sha256'] != sha256(folder / 'base-models.json')
            or result['idf_sha256'] != sha256(folder / 'idf.json')
            or result['independent_process_all3_components_exact'] is not True):
        raise ValueError('retained same-plan base model/IDF identity differs')
    return read(folder / 'base-models.json'), read(folder / 'idf.json')


def silver_stage(pop, chains, folds, groups, raw, p):
    source, _ = prior_source('silver-preflight')
    if read(source / 'exclusion-DAG.json') != chains: raise ValueError('exclusion DAG changed after preflight')
    expected = read(source / 'prefit-signatures.json')
    scored = {}
    for chain in chains:
        rows = [q for q in pop.gold if q['pair_id'] in chain['predict_ids']]
        scored[chain['name']] = {}
        for family in BASES:
            models, idf, _ = fit_base(pop, chain['excluded_ids'], family,
                                      raw / 'fits' / chain['name'] / family, p, expected[chain['name']][family])
            tables = score_base(rows, models, idf, family, pop.cached)
            scored[chain['name']][family] = tables
            write_json(raw / 'scores' / chain['name'] / (family + '.json'), tables)
            print('FINAL silver base bundle exact', chain['name'], family, flush=True)
            del models; gc.collect()
    results, all_pred, oof_tables = {}, {}, {}
    for family in BASES:
        pred, tables, policies = {}, {}, []
        for f in range(3):
            outer, inner = f'outer-{f}', f'outer-{f}-inner'
            cal = [q for q in pop.gold if folds[q['pair_id']] == (f + 1) % 3]
            policy, _, search = select_policy(cal, scored[inner][family], p)
            write_json(raw / 'policies' / family / (outer + '.json'), policy)
            write_json(raw / 'policies' / family / (outer + '-search.json'), search)
            rows = [q for q in pop.gold if folds[q['pair_id']] == f]
            own = scored[outer][family]; _, pp = measured(rows, own, policy)
            pred.update(pp); tables.update(own)
            policies.append({'outer_fold': f, 'calibration_fold': (f+1) % 3, 'policy_sha256': digest(policy)})
        if set(pred) != set(folds): raise ValueError('one honest outer prediction per reference row required')
        from spanver.evaluate import metrics
        results[family] = {'OOF': metrics(pop.gold, lambda q: pred[q['pair_id']]), 'fold_policies': policies}
        all_pred[family] = pred; oof_tables[family] = tables
        write_json(raw / 'predictions' / (family + '.json'), pred)
        write_json(raw / 'OOF-scores' / (family + '.json'), tables)
    comparisons = [('silver', 'winner'), ('silver', 'baseline'), ('winner', 'baseline')]
    ci = uncertainty(pop.gold, all_pred, groups, comparisons, p, raw / 'uncertainty')
    write_json(raw / 'exclusion-DAG.json', chains)
    return {'arms': results, 'uncertainty': ci, 'principal_increment': 'silver__vs__winner',
            'model_fits_performed': True,
            'new_base_fit_bundles': 18, 'independent_base_refit_bundles': 18, 'all_refits_exact': True,
            'closed_original_SELECT_or_QC_runs_executed': False, 'full_TRAIN_retrain_performed': False,
            'head_silver_channels_invented': False, 'silver_updates_lexical_and_gate_only': True,
            'policy_margin_applied_on_disjoint_TRAIN_calibration': True}


def aligned_features(rows, tables_by_family):
    import numpy as np
    if set(tables_by_family) != set(BASES): raise ValueError('all registered base families required')
    records, vectors, offsets = [], [], []
    for q in rows:
        pid = q['pair_id']; own = [tables_by_family[f][pid]['rows'] for f in BASES]
        coordinates = [[(r['start'], r['end']) for r in rr] for rr in own]
        if any(c != coordinates[0] for c in coordinates[1:]):
            raise ValueError('same input-only candidate/filter membership required for stacking')
        left = len(vectors)
        for index, (start, end) in enumerate(coordinates[0]):
            vector = [float(rr[index]['risk']) for rr in own]
            if not all(math.isfinite(v) and 0 <= v <= 1 for v in vector):
                raise ValueError('finite aligned base probabilities required')
            vectors.append(vector); records.append({'pair_id': pid, 'start': start, 'end': end})
        offsets.append((left, len(vectors)))
    return np.asarray(vectors, dtype=float).reshape((-1, 3)), records, offsets


def meta_matrix(rows, tables):
    import numpy as np
    from spanver.evaluate import iou
    if not rows or any(q.get('split') != 'train' for q in rows): raise ValueError('meta TRAIN only')
    x, records, offsets = aligned_features(rows, tables)
    qualities, weights = [], []
    for q, (left, right) in zip(rows, offsets):
        for r in records[left:right]:
            quality = max((iou(r['start'], r['end'], g['start'], g['end']) for g in q['spans']), default=0.)
            qualities.append(quality)
            weights.append((4. if quality >= .5 else 1.) / math.sqrt(max(1, right-left)))
    quality = np.asarray(qualities, dtype=float)
    return {'vectors': x, 'labels': (quality >= .5).astype(np.int32), 'quality': quality,
            'weights': np.asarray(weights, dtype=float)}, records


def fit_meta(folder, matrix, records, method, p, graph):
    from tools import run_oof_v6 as old
    import numpy as np
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    if method not in {'logistic', 'gbm'}: raise ValueError('only registered learned meta estimators')
    validate_matrix(matrix)
    spec = old.spec_matrix(folder, 'meta', matrix, 'meta_' + method,
                           p['meta_gbm_parameters'] if method == 'gbm' else p['meta_logistic_parameters'])
    model = exact_fit(folder, {'meta': spec}, p)['meta']
    fn = portable_meta_predictor(model)
    values = np.asarray([fn(v) for v in matrix['vectors']])
    if not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError('invalid exported meta probabilities')
    write_json(folder / 'row-identities-and-exclusions.json', {'records': records, 'chain': graph,
               'meta_features': ['winner_risk', 'silver_risk', 'baseline_risk'],
               'meta_training_features_are_further_base_crossfit': True})
    return model


def combine_tables(rows, tables, method, model=None):
    import numpy as np
    from spanver import multispan
    x, _, offsets = aligned_features(rows, tables)
    if method == 'average': values = x.mean(axis=1)
    elif method in {'logistic', 'gbm'} and model is not None:
        fn = portable_meta_predictor(model); values = np.asarray([fn(v) for v in x])
    else: raise ValueError('registered combiner and frozen meta model required')
    result = {}
    for q, (left, right) in zip(rows, offsets):
        pid = q['pair_id']; source = tables['winner'][pid]
        rr = [dict(row, risk=float(value)) for row, value in zip(source['rows'], values[left:right])]
        gate = sum(tables[f][pid]['gate_probability'] for f in BASES) / 3.
        # The input-only precision filter is identical in all three bases; it
        # neither depends on labels nor risk and is not weakened/re-applied.
        result[pid] = multispan.with_units(dict(source, rows=rr, gate_probability=gate), q['model_output'])
    return result


def stack_stage(pop, chains, folds, groups, raw, p):
    source, _ = prior_source('silver')
    if read(source / 'exclusion-DAG.json') != chains: raise ValueError('same exclusion graph required')
    scored = {}; new_bases, new_metas = 0, 0
    for chain in chains:
        train = [q for q in pop.gold if q['pair_id'] in chain['fit_gold_ids']]
        meta_tables = {f: {} for f in BASES}
        for task in chain['meta_crossfits']:
            rows = [q for q in train if q['pair_id'] in task['predict_ids']]
            for family in BASES:
                models, idf, _ = fit_base(pop, task['excluded_ids'], family,
                    raw / 'fits' / chain['name'] / ('meta-fold-' + str(task['slot'])) / family, p)
                own = score_base(rows, models, idf, family, pop.cached)
                if set(meta_tables[family]) & set(own): raise ValueError('repeated meta-training observation')
                meta_tables[family].update(own); new_bases += 1
                del models; gc.collect()
        if any(set(t) != set(chain['fit_gold_ids']) for t in meta_tables.values()):
            raise ValueError('complete further cross-fitted base predictions required for meta training')
        write_json(raw / 'meta-training-OOF-scores' / (chain['name'] + '.json'), meta_tables)
        matrix, records = meta_matrix(train, meta_tables)
        models = {method: fit_meta(raw / 'meta' / chain['name'] / method, matrix, records, method, p, chain)
                  for method in ('logistic', 'gbm')}; new_metas += 2
        target = [q for q in pop.gold if q['pair_id'] in chain['predict_ids']]
        final_base = {f: read(source / 'scores' / chain['name'] / (f + '.json')) for f in BASES}
        scored[chain['name']] = {method: combine_tables(target, final_base, method, models.get(method)) for method in COMBINERS}
        for method in COMBINERS:
            write_json(raw / 'scores' / chain['name'] / (method + '.json'), scored[chain['name']][method])
        print('FINAL entire base-to-meta chain exact', chain['name'], 'out-of-chain target excluded', flush=True)
        del matrix, meta_tables, models; gc.collect()
    if (new_bases, new_metas) != (54, 12): raise ValueError('registered nested fit budget differs')
    all_pred, results = {}, {}
    from spanver.evaluate import metrics
    for method in COMBINERS:
        pred, tables, policies = {}, {}, []
        for f in range(3):
            outer, inner = f'outer-{f}', f'outer-{f}-inner'
            cal = [q for q in pop.gold if folds[q['pair_id']] == (f+1) % 3]
            policy, _, search = select_policy(cal, scored[inner][method], p)
            write_json(raw / 'policies' / method / (outer + '.json'), policy)
            write_json(raw / 'policies' / method / (outer + '-search.json'), search)
            rows = [q for q in pop.gold if folds[q['pair_id']] == f]
            own = scored[outer][method]; _, pp = measured(rows, own, policy)
            pred.update(pp); tables.update(own)
            policies.append({'outer_fold': f, 'policy_sha256': digest(policy),
                             'calibration_entire_chain_excludes_target': True})
        name = 'stack_' + method
        all_pred[name] = pred; results[name] = {'OOF': metrics(pop.gold, lambda q: pred[q['pair_id']]), 'fold_policies': policies}
        write_json(raw / 'predictions' / (name + '.json'), pred)
        write_json(raw / 'OOF-scores' / (name + '.json'), tables)
    for family in BASES: all_pred[family] = read(source / 'predictions' / (family + '.json'))
    comparisons = [('stack_' + m, f) for m in COMBINERS for f in BASES]
    ci = uncertainty(pop.gold, all_pred, groups, comparisons, p, raw / 'uncertainty')
    write_json(raw / 'exclusion-DAG.json', chains)
    return {'arms': results, 'uncertainty': ci, 'model_fits_performed': True, 'new_base_fit_bundles': new_bases,
            'independent_base_refit_bundles': new_bases, 'new_meta_fit_bundles': new_metas,
            'independent_meta_refit_bundles': new_metas, 'retained_silver_base_bundles_refitted': 0,
            'all_refits_exact': True, 'pooled_in_sample_meta_scoring_used': False,
            'meta_training_has_further_base_crossfits': True, 'calibration_has_entire_chain_crossfits': True,
            'full_TRAIN_retrain_performed': False}


def restore_input_units(rows, tables):
    """Restore tuple-set membership after JSON, using the SAME input-only helper.

    JSON arrays cannot retain tuple/set types. Recomputing these annotations
    adds no candidates/scores/labels and preserves the frozen decoder's original
    meaning; consuming arrays directly would silently suppress split/secondary
    units. Labels are deliberately not read here.
    """
    from spanver import multispan
    if len(rows) != len(tables) or set(tables) != {q['pair_id'] for q in rows}:
        raise ValueError('complete scored input membership required')
    return {q['pair_id']: multispan.with_units(tables[q['pair_id']], q['model_output']) for q in rows}


def freeze_stage(pop, chains, folds, groups, raw, p):
    from spanver.evaluate import metrics
    silver, silver_body = prior_source('silver'); stack, stack_body = prior_source('stack')
    tables = {f: read(silver / 'OOF-scores' / (f + '.json')) for f in BASES}
    tables.update({'stack_' + m: read(stack / 'OOF-scores' / ('stack_' + m + '.json')) for m in COMBINERS})
    tables = {name: restore_input_units(pop.gold, own) for name, own in tables.items()}
    choices, global_cells = [], []; honest = {**silver_body['arms'], **stack_body['arms']}
    for name, own in tables.items():
        policy, raw_point, search = select_policy(pop.gold, own, p)
        write_json(raw / 'OOF-development-policy-search' / (name + '.json'), search)
        choices.append({'configuration': name, 'policy': policy, 'metrics': raw_point})
        global_cells.extend({'configuration': name, 'policy': c['policy'], 'metrics': c['metrics']} for c in search['cells'])
    # The final policy and configuration maximize the registered OOF-only
    # development objective. These are NOT honest disjoint-policy OOF metrics.
    chosen, margin = choose_margin(global_cells, p['final_margin'])
    name, policy = chosen['configuration'], chosen['policy']
    selected_point, pred = measured(pop.gold, tables[name], policy)
    ci = uncertainty(pop.gold, {'selected_OOF_development_point': pred}, groups, [], p, raw / 'OOF-development-uncertainty')
    write_json(raw / 'OOF-development-predictions.json', pred)
    configuration = {'schema': 'v6-final-frozen-configuration-v1', 'configuration': name, 'policy': policy,
                     'numerical_plan_sha256': sha256(ROOT / PLAN), 'final_annotation_sha256': p['final_annotation_sha256'],
                     'policy_and_configuration_selected_on_OOF_only': True, 'model_operations_on_VAL': False,
                     'prior_VAL_reuse_and_selection_exposure_acknowledged': True,
                     'selected_OOF_development_metrics_NOT_unbiased_outer_OOF': selected_point,
                     'honest_disjoint_policy_outer_OOF': honest[name]['OOF'], 'margin': margin, 'base_models': {}}
    if name.startswith('stack_'):
        method = name.removeprefix('stack_')
        matrix, records = meta_matrix(pop.gold, {f: tables[f] for f in BASES})
        if method != 'average':
            fit_meta(raw / 'final-meta', matrix, records, method, p,
                     {'scope': 'single final chain meta training on original three outer base-OOF folds',
                      'fit_gold_ids': sorted(folds), 'excluded_ids': [], 'VAL_used': False})
            configuration['meta_model'] = {'path': 'final-meta/models.json', 'sha256': sha256(raw / 'final-meta/models.json')}
        families = BASES
    else: families = (name,)
    for family in families:
        _, _, bundle = fit_base(pop, [], family, raw / 'final-bases' / family, p)
        configuration['base_models'][family] = {'folder': 'final-bases/' + family,
            'model_sha256': bundle['model_sha256'], 'idf_sha256': bundle['idf_sha256']}
    write_json(raw / 'frozen-configuration.json', configuration)
    write_json(raw / 'policy.json', policy)
    return {'configuration': name, 'policy_sha256': sha256(raw / 'policy.json'),
            'frozen_configuration_sha256': sha256(raw / 'frozen-configuration.json'),
            'single_final_TRAIN_retrain_completed': True, 'model_fits_performed': True, 'full_TRAIN_base_bundles': len(families),
            'full_TRAIN_meta_bundles': int(name in {'stack_logistic', 'stack_gbm'}),
            'independent_process_all_final_refits_exact': True, 'all_refits_exact': True,
            'margin': margin, 'OOF_development_selected_point': selected_point,
            'OOF_development_conditional_CI_NOT_selection_corrected': ci,
            'honest_disjoint_policy_outer_OOF': honest[name]['OOF'],
            'all6_configuration_points': {c['configuration']: c['metrics'] for c in choices},
            'warning': 'Final OOF development point and its conditional CI use the same OOF labels for configuration/threshold selection. Honest disjoint-policy outer OOF is reported separately. No VAL inference until separate once-only stage.'}


def load_val(p):
    from tools.levers_registry_v6 import approval
    from tools import contract40_completion_inputs_v6 as inp
    a = approval(); front = source_folder('front')
    manifest_path = front / 'registry/manifest.json'
    if sha256(manifest_path) != a['manifest_sha256']: raise ValueError('exact original front manifest required')
    manifest = read(manifest_path); entry = manifest['outputs']['val.jsonl']
    path = j.regular(front / 'registry/val.jsonl')
    if sha256(path) != a['outputs_sha256']['val.jsonl'] or path.stat().st_size != entry['bytes']:
        raise ValueError('same original reused VAL bytes required')
    rows = [j.strict_json(line) for line in path.read_bytes().splitlines() if line]
    if len(rows) != 150 or sum(len(q['spans']) for q in rows) != 49 or any(q['split'] != 'val' for q in rows):
        raise ValueError('unchanged original150/49 VAL required')
    # Validate opaque cache SHA/header/extraction AST using the TRAIN reader,
    # discard its TRAIN tables, then deserialize only the authorized VAL rows.
    inp.cache_train(source_folder('features'), p, set())
    files = list(source_folder('features').rglob('features.jsonl'))
    if len(files) != 1: raise ValueError('one exact cached input file required')
    cached = {}
    with files[0].open(encoding='utf-8') as f:
        for line in f:
            if not line.strip(): continue
            header = inp.cached_record_header(line)
            if header['split'] != 'val': continue
            value = j.strict_json(line)
            if value['pair_id'] in cached: raise ValueError('duplicate VAL cached ID')
            cached[value['pair_id']] = value['table']
    if set(cached) != {q['pair_id'] for q in rows}: raise ValueError('VAL channels/membership differ')
    return rows, oof.sanitized_cache(cached)


def val_stage(raw, p):
    from tools.noise_v6 import components
    frozen, body = prior_source('freeze')
    config_path = frozen / 'frozen-configuration.json'
    if sha256(config_path) != body['frozen_configuration_sha256']: raise ValueError('exact sealed final configuration required')
    config = read(config_path)
    if (config['numerical_plan_sha256'] != sha256(ROOT / PLAN) or sha256(frozen / 'policy.json') != body['policy_sha256']
            or config['policy'] != read(frozen / 'policy.json')):
        raise ValueError('frozen model/policy configuration changed')
    rows, cached = load_val(p)
    tables = {}
    for family, entry in config['base_models'].items():
        folder = frozen / entry['folder']
        if sha256(folder / 'base-models.json') != entry['model_sha256'] or sha256(folder / 'idf.json') != entry['idf_sha256']:
            raise ValueError('final TRAIN model/IDF bytes differ')
        tables[family] = score_base(rows, read(folder / 'base-models.json'), read(folder / 'idf.json'), family, cached)
    name = config['configuration']
    if name.startswith('stack_'):
        model = None
        if name != 'stack_average':
            entry = config['meta_model']; path = frozen / entry['path']
            if sha256(path) != entry['sha256']: raise ValueError('final meta model differs')
            model = read(path)['meta']
        scored = combine_tables(rows, tables, name.removeprefix('stack_'), model)
    else: scored = tables[name]
    raw_metrics, pred = measured(rows, scored, config['policy'])
    ci = uncertainty(rows, {'final_frozen': pred}, components(rows), [], p, raw / 'uncertainty')
    write_json(raw / 'predictions.json', pred); write_json(raw / 'scores.json', scored)
    return {'configuration': name, 'VAL': raw_metrics, 'uncertainty': ci,
            'frozen_configuration_sha256': body['frozen_configuration_sha256'], 'policy_sha256': body['policy_sha256'],
            'VAL_reference_opened': True, 'VAL_inference_performed': True, 'model_fits_performed': False,
            'distinct_frozen_configurations_evaluated': 1, 'VAL_fit_search_or_rescue_performed': False,
            'VAL_reference_changed': False, 'VAL_is_historically_reused_not_untouched': True,
            'span_F1_target': .5, 'hard_token_FPR_limit': .4,
            'point_targets_met': raw_metrics['span_level']['f1'] >= .5 and raw_metrics['token_level']['fpr'] <= .4,
            'curator_branch': 'A_VAL_at_least_045_held_plan_only' if raw_metrics['span_level']['f1'] >= .45 else 'B_VAL_below_045_honest_Fund_wording',
            'held_opened': False, 'product_or_runtime_promotion': False,
            'warning': 'One final evaluation on historical reused VAL. Conditional component/pair bootstrap excludes model/annotation/selection uncertainty; not a clean independent test and not a held result.'}


def execute(stage, args, raw):
    require_numeric_ci(); p = plan(); raw = Path(raw)
    if stage == 'val': result = val_stage(raw, p)
    else:
        pop, chains, folds, groups, info, admission = load_population(p)
        write_json(raw / 'admitted-TRAIN-silver.json', pop.silver)
        write_json(raw / 'gold-folds.json', {'assignment': folds, 'groups': groups})
        if stage == 'silver-preflight':
            with no_fit_guard(): result = preflight(pop, chains, raw, p)
        elif stage == 'silver': result = silver_stage(pop, chains, folds, groups, raw, p)
        elif stage == 'stack': result = stack_stage(pop, chains, folds, groups, raw, p)
        elif stage == 'freeze': result = freeze_stage(pop, chains, folds, groups, raw, p)
        else: raise ValueError('explicit final numerical corpus stage required')
        result.update(admission=admission, TRAIN_admitted_pairs=250, gold_folds=info,
                      evaluation_reference_sha256=admission['reference_sha256'])
    result.update(numerical_plan_sha256=sha256(ROOT / PLAN), **write_raw_manifest(raw))
    return result


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--stage', choices=sorted(STAGES)); a.add_argument('--download-sources', action='store_true')
    a.add_argument('--repeat'); a.add_argument('--repeat-out')
    args = a.parse_args(); p = plan()
    if args.repeat:
        repeat(j.regular(args.repeat), args.repeat_out, p)
    elif args.download_sources and args.stage in PREREQUISITES:
        download_sources(args.stage, p)
    else: raise ValueError('use source-guarded core stage runner, not a free numerical entrypoint')


if __name__ == '__main__': main()
