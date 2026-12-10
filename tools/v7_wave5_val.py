# SPDX-License-Identifier: MIT
"""Exactly one assembled, frozen wave5 configuration; no VAL tuning/fitting.

The existing frozen() gate, val_rows byte reader, document routing, evaluator
and complete150/49 collector are reused UNCHANGED. The winning composition's
encoders/system/head/thresholds are all loaded and verified before VAL bytes.
"""
from pathlib import Path
import json

from tools import v7_learning as l, v7_frozen_val as val
from tools.protocol_common import sha256, write_json
from spanver import v7_system_fusion as fusion


def original_feature_cache(directory, rows):
    """Only AFTER strict freeze gate: original frozen INPUT statistics for VAL.

    Old supervised risks/head/gate scores are thrown away by the original
    sanitizer. No model or feature/IDF is fitted on VAL or any new population.
    """
    from tools import final_numeric_v6 as n, contract40_completion_inputs_v6 as inputs
    import subprocess
    p = l.read(l.ROOT/'data/v6_final_numerical_plan.json'); spec = p['sources']['features']
    n.verify_source(spec)
    subprocess.run(['gh', 'run', 'download', str(spec['run_id']), '--name', spec['artifact_name'], '--dir', str(directory)], check=True)
    paths = list(Path(directory).rglob('features.jsonl'))
    if len(paths) != 1 or sha256(paths[0]) != p['feature_cache_sha256']:
        raise ValueError('same original frozen encoder INPUT feature-cache bytes required')
    wanted = {r['pair_id'] for r in rows}; cache = {}
    with paths[0].open() as handle:
        for line in handle:
            if not line.strip(): continue
            header = inputs.cached_record_header(line)
            if header['split'] != 'val' or header['pair_id'] not in wanted: continue
            row = json.loads(line)
            if row['pair_id'] in cache: raise ValueError('duplicate routed VAL input cache')
            cache[row['pair_id']] = row['table']
    if set(cache) != wanted: raise ValueError('complete routed frozen input-only feature cache required')
    return n.oof.sanitized_cache(cache)


def fold(outer):
    import torch
    from safetensors.torch import load_file
    from tools import v7_wave5 as w
    from tools.v7_engineering_pilot import configure_cpu, offline
    from spanver import v7_candidate_stacking as native
    # The UNCHANGED strict >.372 / actual FPR<=.40 / FULL5 gate is FIRST.
    freeze, frozen_sha = val.frozen('wave5')
    variant = freeze['winner']['lane']; spec = fusion.ALL_VARIANTS[variant]
    if 'aug' in spec['views'] or variant == 'gold-repeat-control': raise ValueError('unreviewed augmentation/repeat control cannot enter VAL')
    directory = val.OUT/'wave5'/f'fold-{outer}'; directory.mkdir(parents=True)
    meta = w.download(f'v7-wave5-{variant}-outer-{outer}', directory/'meta', run=freeze['source_run_id'])
    head = l.read(meta/'head.json'); policy = freeze['policies'][str(outer)]
    if (sha256(meta/'head.json') != freeze['meta_head_sha256_by_fold'][str(outer)]
            or head['variant'] != variant or head['C_or_T_used_for_fit'] or not head['meta_fitted_on_A_inner_OOF_only']
            or policy['calibration_budget'] != .40 or policy['family'] != 'no_unit_merge'):
        raise ValueError('one exact pre-VAL composition/head/Cbudget.40 threshold/decoder required')
    l.RECIPE = freeze['recipes'][spec['views'][0]]; configure_cpu(l.RECIPE['CPU'])
    bases = {}; models = {}; tokenizers = {}
    small_path = w.download(f'v7-wave3-gold-e6-tv0-base-{outer}-refit-A', directory/'lexical-parent', run=w.old.PARENT)
    for view in spec['views']:
        base = small_path if view == 'small' else w.download(f'v7-wave5-{view}-base-{outer}-refit-A', directory/view, run=freeze['source_run_id'])
        l.RECIPE = freeze['recipes'][view]; model, tokenizer, _ = w.provision('base' if view == 'base' else 'small', boundary=view == 'boundary')
        model.load_state_dict(load_file(str(base/'refit-model.safetensors'), device='cpu'), strict=True)
        fit = l.read(base/'fit/fit.json')
        if not fit['complete_schedule'] or l.tensor_sha(model.state_dict()) != fit['final_model_sha256']:
            raise ValueError('exact completed frozen outer encoder weights required BEFORE VAL')
        bases[view], models[view], tokenizers[view] = base, model, tokenizer
    system_path = None; historical_models = {}
    if spec['system']:
        system_path = w.download(f'v7-wave5-historical-{outer}-refit-A', directory/'historical', run=freeze['source_run_id'])
        for family in ('winner', 'silver', 'baseline'):
            path = system_path/'final'/family; proof = l.read(path/'fit-result.json')
            if sha256(path/'base-models.json') != proof['model_sha256'] or sha256(path/'idf.json') != proof['idf_sha256']:
                raise ValueError('frozen whole-system component models/IDF required BEFORE VAL')
            historical_models[family] = (l.read(path/'base-models.json'), l.read(path/'idf.json'))
        system_head = l.read(system_path/'system-meta/model.json')
        system_fit = l.read(system_path/'system-meta/actual-fit.json')
        if sha256(system_path/'system-meta/model.json') != system_fit['model_sha256']:
            raise ValueError('same actually fitted historical system combiner required BEFORE VAL')
    # Lexical/IDF are ALSO fitted parts, not merely inference utilities. Parse
    # and validate their exact source-bound saved files BEFORE opening VAL.
    from spanver.exact_forests import compile_forest
    compile_forest(l.read(small_path/'lexical/model.json'))
    lexical_idf = l.read(small_path/'lexical/idf.json')
    if not isinstance(lexical_idf, dict): raise ValueError('saved own-A lexical IDF required before VAL')
    lexical_identity = {name: sha256(small_path/'lexical'/name) for name in ('model.json', 'idf.json')}
    assembly = {'frozen_candidate_sha256': frozen_sha, 'variant': variant, 'views': spec['views'],
        'historical_full_system': spec['system'], 'head_sha256': sha256(meta/'head.json'), 'policy': policy,
        'lexical_files_sha256': lexical_identity, 'all_parts_verified_before_VAL': True, 'new_fits': 0, 'VAL_used_for_selection_or_tuning': False}
    write_json(directory/'assembled-configuration.json', assembly)
    # First opening of VAL bytes is strictly below all of the checks above.
    rows = val.val_rows(directory/'inputs', frozen_sha); targets = [r for r in rows if val.route(r) == outer]
    encoders = {}
    with offline():
        for view in spec['views']:
            l.RECIPE = freeze['recipes'][view]
            encoded = (w.EndpointEncoded if view == 'boundary' else l.Encoded)(targets, tokenizers[view], directory/'inference'/view)
            encoders[view] = (w.infer_endpoint if view == 'boundary' else l.infer)(models[view], encoded, targets) if targets else {}
    _, lexical = val.apply_lexical(targets, encoders[spec['views'][0]], small_path/'lexical')
    systems = None
    if spec['system']:
        from tools import final_numeric_v6 as n
        from tools.v7_wave5_historical import native_emissions
        cached = original_feature_cache(directory/'historical-inputs', targets)
        tables = {family: n.score_base(targets, model, idf, family, cached) for family, (model, idf) in historical_models.items()}
        systems = native_emissions(targets, n.combine_tables(targets, tables, 'gbm', system_head)) if targets else {}
    scores = fusion.apply_meta(targets, encoders, lexical, systems, head)
    predictions = {r['pair_id']: native.decode_policy(r['model_output'], scores[r['pair_id']], policy) for r in targets}
    write_json(directory/'predictions.json', predictions)
    write_json(directory/'result.json', {'wave': 'wave5', 'outer_model': outer, 'frozen_candidate_sha256': frozen_sha,
        'VAL_subset_pairs': len(targets), 'assembled_configuration': assembly, 'new_fits_or_policy_search': 0,
        'VAL_opened': True, 'held_opened': False})


def collect():
    return val.collect('wave5')
