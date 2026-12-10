# SPDX-License-Identifier: MIT
"""One frozen bounded-OOF candidate on unchanged VAL; no fit/search/held IO.

Five saved outer models form a fixed document-hash-routed candidate: one model
per document, not five duplicated evaluations or a newly tuned ensemble. This
measures the frozen OOF-sized fits, NOT an unperformed full551 refit. Routing,
heads, thresholds and decoder families are sealed before opening any VAL byte.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_learning as l, v7_wave3 as v3, v7_wave3_budget40 as budget
from tools.protocol_common import provenance, sha256, write_json, require_acceptance, _append_access_record
from spanver.v7_inputs import strict_json

OUT = ROOT / 'out/v7-frozen-VAL'


def frozen(wave):
    name = f'v7-{wave}-VAL-freeze'
    path = budget.download(name, OUT / wave / 'freeze') / 'VAL-freeze.json'
    freeze = l.read(path); point = freeze['winner']
    if (not freeze['complete_wave3'] or not freeze['VAL_authorized'] or point is None
            or point['SpanF1'] <= .372 or point['tokenFPR'] > .40
            or point['specification']['objective'] != 'fpr_budget' or freeze['held_authorized']):
        raise ValueError('VAL remains closed: full OOF SpanF1>.372 at actual tokenFPR<=.40 required')
    return freeze, sha256(path)


def val_rows(directory, freeze_sha):
    """Only the already-approved corrected150/49 VAL member, no sibling readers."""
    require_acceptance('User: only winner>.372@actualFPR<=.40 goes to unchanged VAL; held closed')
    approval = l.read(ROOT / 'data/levers_v6_registry_approval.json')
    directory.mkdir(parents=True, exist_ok=True)
    journal = directory / 'VAL-access.jsonl'
    _append_access_record(journal, {'phase': 'intent_before_VAL_download', **provenance(),
        'frozen_candidate_sha256': freeze_sha, 'member': 'registry/val.jsonl',
        'expected_sha256': approval['outputs_sha256']['val.jsonl'],
        'source_run_id': approval['run_id'], 'source_artifact_id': approval['artifact_id'], 'held_to_be_opened': False})
    run = l.gh(f"actions/runs/{approval['run_id']}")
    artifact = l.gh(f"actions/artifacts/{approval['artifact_id']}")
    if (run['conclusion'] != 'success' or run['head_sha'] != approval['head_sha'] or artifact['expired']
            or artifact['workflow_run']['id'] != approval['run_id']):
        raise ValueError('unchanged approved VAL source required')
    packet = directory / 'source.zip'
    with packet.open('xb') as target:
        subprocess.run(['gh', 'api', f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{approval['artifact_id']}/zip"], stdout=target, check=True)
    with zipfile.ZipFile(packet) as archive:
        matches = [i for i in archive.infolist() if i.filename == 'registry/val.jsonl']
        if len(matches) != 1 or matches[0].file_size > 2_000_000:
            raise ValueError('one exact bounded VAL member required')
        with archive.open(matches[0]) as handle:
            raw = handle.read(2_000_001)
    packet.unlink()
    if hashlib.sha256(raw).hexdigest() != approval['outputs_sha256']['val.jsonl']:
        raise ValueError('unchanged VAL bytes required; no relabelling/rebuild')
    rows = [strict_json(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    if len(rows) != 150 or sum(len(r['spans']) for r in rows) != 49 or any(r['split'] != 'val' for r in rows):
        raise ValueError('entire original corrected VAL150/49 required')
    _append_access_record(journal, {'phase': 'authorized', **provenance(), 'frozen_candidate_sha256': freeze_sha,
        'VAL_sha256': hashlib.sha256(raw).hexdigest(), 'pairs': 150, 'gold_span_count': 49, 'held_opened': False})
    return rows


def route(row):
    # Document-only rule, fixed before any VAL labels; all answers for the same
    # exact document use the same model. No labels, scores or model selection.
    return int(hashlib.sha256(row['document_text'].encode('utf-8')).hexdigest(), 16) % 5


def apply_lexical(rows, encoder, directory):
    from spanver import lexical_v6, fresh_ranker
    from spanver.claims import candidate_spans
    from spanver.exact_forests import compile_forest
    predict = compile_forest(l.read(directory / 'model.json')); idf = l.read(directory / 'idf.json')
    projected = {}; native = {}
    for row in rows:
        answer = row['model_output']; pid = row['pair_id']; scored = encoder[pid]
        base = fresh_ranker.Context(answer, row['document_text'])
        extra = lexical_v6.Context(answer, row['document_text'], idf)
        values = [0.] * len(scored['offsets']); coordinates = []; probabilities = []
        for start, end, fragment in candidate_spans(answer):
            risk = predict(list(base.vector(fragment, start, end)[0]) + extra.vector(fragment, start, end))
            coordinates.append([start, end]); probabilities.append(risk)
            for i, (a, b) in enumerate(scored['offsets']):
                if a <= end and b > start:
                    values[i] = max(values[i], risk)
        projected[pid] = {'offsets': scored['offsets'], 'probabilities': values}
        native[pid] = {'coordinates': coordinates, 'probabilities': probabilities}
    return projected, native


def model_sources(wave, freeze, outer, directory):
    run = freeze['source_run_id']; lane = freeze['winner']['lane']; source = freeze['winner']['specification']['source']
    if wave == 'wave4':
        base = budget.download(f'v7-wave4-base-{outer}-refit-A', directory / 'base', run=run)
        meta = budget.download(f'v7-wave4-outer-{outer}', directory / 'meta', run=run)
        return base, meta, source + '-head.json' if source.startswith('stack_native') else 'token-meta-head.json'
    if lane == 'gold-e6':
        legacy_run = v3.WAVE2_RUN if outer == 1 else v3.WAVE2_INITIALIZER_RUN
        legacy = budget.download(f'v7-wave2-wave2-ce-w2-e6-goldstyle-outer-{outer}', directory / 'legacy', run=legacy_run)
        base = legacy / 'refit-A'
    else:
        base = budget.download(f'v7-wave3-{lane}-base-{outer}-refit-A', directory / 'base', run=run)
        legacy = None
    if source == 'stack_native_stronger_inner_OOF':
        meta = budget.download(f'v7-wave3-meta-{lane}-outer-{outer}', directory / 'meta', run=run)
        return base, meta, 'stronger-native-head.json'
    if source.startswith('stack_'):
        if legacy is not None:
            return base, legacy, source + '-meta-head.json' if source.startswith('stack_native') else 'token-meta-head.json'
        phase = 'tv' if lane == 'gold-e6-tv0' else 'depth' if lane == 'pretrain3-best' else 'cheap'
        meta = budget.download(f'v7-wave3-{phase}-{lane}-outer-{outer}', directory / 'meta', run=run)
        return base, meta, source + '-head.json' if source.startswith('stack_native') else 'token-meta-head.json'
    return base, base, None


def fold(wave, outer):
    if wave == 'wave4-fusion':
        from tools.v7_wave4_fusion import frozen_val_fold
        return frozen_val_fold(outer)
    from safetensors.torch import load_file
    from tools.v7_engineering_pilot import offline
    from spanver import v7_candidate_stacking as native
    from spanver.v7_stacking import apply_meta
    from spanver.v7_decoding import decode_policy
    freeze, freeze_sha = frozen(wave); directory = OUT / wave / f'fold-{outer}'; directory.mkdir(parents=True)
    spec = freeze['winner']['specification']; source = spec['source']; policy = freeze['policies'][str(outer)]
    # Weights/heads/policy are fixed and downloaded BEFORE VAL bytes are opened.
    base, meta, head_file = model_sources(wave, freeze, outer, directory / 'models')
    if wave == 'wave3':
        decision = l.read(budget.download('v7-wave3-decision', directory / 'decision', run=freeze['source_run_id']) / 'result.json')
        l.RECIPE = decision['lanes'][freeze['winner']['lane']]['recipe']
    else:
        l.RECIPE = freeze['recipe']
    l.OUT = directory
    model, tokenizer, _ = l.provision_small()
    model.load_state_dict(load_file(str(base / 'refit-model.safetensors'), device='cpu'), strict=True)
    fit = l.read(base / 'fit/fit.json')
    if not fit['complete_schedule'] or l.tensor_sha(model.state_dict()) != fit['final_model_sha256']:
        raise ValueError('same completed frozen refit-A weights required; no replacement fit')
    rows = val_rows(directory / 'inputs', freeze_sha)
    targets = [row for row in rows if route(row) == outer]
    encoded = l.Encoded(targets, tokenizer, directory / 'inference')
    with offline():
        encoder = l.infer(model, encoded, targets) if targets else {}
    lexical, native_lexical = apply_lexical(targets, encoder, base / 'lexical')
    if source == 'lexical_native_only':
        scored = native_lexical
    elif source == 'stack_token_inner_OOF':
        scored = apply_meta(encoder, lexical, l.read(meta / head_file))
    elif source.startswith('stack_native'):
        head = l.read(meta / head_file); original = native.PARAMETERS
        try:
            native.PARAMETERS = v3.STRONGER if source == 'stack_native_stronger_inner_OOF' else original
            scored = native.apply_meta(targets, encoder, native_lexical, head) if targets else {}
        finally:
            native.PARAMETERS = original
    else:
        weight = spec['lexical_weight']
        scored = {pid: {'offsets': score['offsets'], 'probabilities': [(1-weight)*a+weight*b for a, b in
            zip(score['probabilities'], lexical[pid]['probabilities'])]} for pid, score in encoder.items()}
    decode = decode_policy if spec['geometry'] == 'token' else native.decode_policy
    predictions = {row['pair_id']: decode(row['model_output'], scored[row['pair_id']], policy) for row in targets}
    write_json(directory / 'predictions.json', predictions)
    write_json(directory / 'result.json', {'wave': wave, 'outer_model': outer, 'VAL_subset_pairs': len(targets),
        'frozen_candidate_sha256': freeze_sha, 'policy': policy, 'new_fits_or_policy_search': 0,
        'VAL_opened': True, 'held_opened': False})


def collect(wave):
    from spanver.evaluate import metrics
    from tools.v7_diagnostics import fast_counts
    import numpy as np
    freeze, freeze_sha = frozen(wave); directory = OUT / wave / 'result'; directory.mkdir(parents=True)
    rows = val_rows(directory / 'inputs', freeze_sha); predictions = {}
    for outer in range(5):
        path = budget.download(f'v7-{wave}-VAL-fold-{outer}', directory / f'fold-{outer}')
        own = l.read(path / 'predictions.json')
        if set(predictions) & set(own):
            raise ValueError('one routed prediction per VAL pair, never duplicated fivefold metrics')
        predictions.update(own)
    if set(predictions) != {row['pair_id'] for row in rows}:
        raise ValueError('all150VAL pairs required, never a partial VAL claim')
    point = metrics(rows, lambda row: predictions[row['pair_id']])
    np.savez_compressed(directory / 'seven-counts.npz', counts=np.asarray([fast_counts(row, predictions[row['pair_id']]) for row in rows]))
    write_json(directory / 'predictions.json', predictions)
    report = {'schema': 'v7-frozen-VAL-result-v1', 'provenance': provenance(), 'wave': wave,
        'winner_OOF': freeze['winner'], 'frozen_candidate_sha256': freeze_sha, 'VAL': point,
        'candidate_configurations_evaluated': 1, 'VAL_pairs': len(rows), 'VAL_spans': sum(len(row['spans']) for row in rows),
        'deployment_rule': freeze['routing'], 'full551_refit_claimed': False,
        'new_fits_or_VAL_policy_search': 0, 'VAL_used_for_wave4_selection': False,
        'VAL_opened': True, 'held_opened': False, 'runtime_promoted': False, 'all_pass': True,
        'limitation': 'Previously used unchanged VAL is descriptive confirmation, not a fresh independent test. Hash-routed saved OOF-sized models, not a fullTRAIN refit.'}
    write_json(directory / 'result.json', report); l.OUT = directory; l.public(report, f'{wave}-frozen-VAL')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', choices=('fold', 'collect'), required=True)
    p.add_argument('--wave', choices=('wave3', 'wave4', 'wave4-fusion'), required=True)
    p.add_argument('--fold', type=int, choices=range(5)); args = p.parse_args()
    try:
        return fold(args.wave, args.fold) if args.stage == 'fold' else collect(args.wave)
    except BaseException:
        (OUT / 'failure').mkdir(parents=True, exist_ok=True)
        (OUT / 'failure/traceback.txt').write_text(traceback.format_exc()); raise


if __name__ == '__main__':
    main()
