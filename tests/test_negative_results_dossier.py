"""Frozen public CI receipt integrity only; NO corpus/model/quality computation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / 'docs/reports/negative-results-evidence'


def read(name): return json.loads((ARCHIVE / name).read_text())


def matrices(raw):
    # Some original public archives deliberately retain only the four matrices.
    # Do not fabricate an n_pairs key or rewrite their source bytes for this test.
    if 'n_pairs' in raw:
        assert raw['n_pairs'] == 150
    assert sum(raw['pair_existence'][k] for k in ('tp', 'fp', 'fn', 'tn')) == 150
    for level in ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level'):
        assert {'tp', 'fp', 'fn', 'tn', 'precision', 'recall', 'f1', 'fpr', 'denominators'} <= set(raw[level])
    assert raw['span_level']['tn'] is None and raw['span_level']['fpr'] is None
    assert raw['span_level']['tp']+raw['span_level']['fn'] == 49
    assert raw['token_level']['tp']+raw['token_level']['fn'] == 1519
    assert raw['token_level']['fp']+raw['token_level']['tn'] == 3445


def test_index_binds_six_original_public_reports_without_new_measurement():
    ix = read('index.json')
    assert len(ix['reports']) == 6
    assert ix['new_model_inference_or_fitting_performed_for_archive'] is False and ix['held_opened'] is False
    assert sum(r['bytes'] for r in ix['reports']) == 4781023
    for r in ix['reports']:
        p = ARCHIVE / r['file']; d = read(r['file'])
        assert p.stat().st_size == r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']
        assert str(d['provenance']['run_id']) == str(r['source_run']) and d['provenance']['sha'] == r['source_sha']
        assert r['run_attempt'] == 1 and d['all_pass'] is True


def test_adapter_and_177M_are_not_falsely_called_base_encoder_finetunes_or_promotions():
    adapter, encoder = read('adapter-training.json'), read('encoder-comparison.json')
    assert adapter['base_encoder_finetuned'] is False and adapter['independent_repeat_exact_match'] is True
    assert len(adapter['cells']) == 4 and adapter['selected']['adapter_weight'] == 0.
    assert adapter['promotable'] is False and adapter['runtime_promoted'] is False
    for c in adapter['cells']: matrices(c['val'])
    assert len(encoder['selection_cells']) == 9
    assert encoder['encoder_source']['parameters'] == 177853440
    assert encoder['encoder_source']['license_metadata'] is None
    assert encoder['promotable'] is False
    assert encoder['integration_checks']['gain_ge_002_vs_best_old_control'] is False
    for c in encoder['selection_cells']: matrices(c['val'])


def test_registry_preserves_all45cells_and_explains_native_reference_correction():
    original = read('head-registry-original.json'); corrected = read('native-lexical-correction.json')
    assert len(original['workers']) == 12 and sum(len(w['cells']) for w in original['workers']) == 45
    assert original['inherited_floor_used'] is False and original['dev_used_in_objective'] is False
    old = next(w for w in original['workers'] if w['group'] == 'lexical')
    assert old['selected']['val']['span_level']['f1'] == .4166666666666667
    assert corrected['group'] == 'lexical' and corrected['selected']['val']['span_level']['f1'] == .4406779661016949
    assert str(corrected['provenance']['run_id']) == '47484708744'
    for w in original['workers']:
        for c in w['cells']: matrices(c['val'])
    matrices(corrected['selected']['val'])


def test_genuine_joint_training_changed_last_block_but_active_quality_did_not_pass():
    d = read('paired-training.json')
    assert d['fit']['trainable_parameters'] == 767497 and d['fit']['last_block_changed'] is True
    assert d['fit']['frozen_tensors_unchanged'] is True and d['independent_repeat_exact_match'] is True
    assert d['fit']['learned_tensors_sha256'] == '5fd4fa82ac37f34881a91809228c7b7c82cb8a719ee931c541c7a6f247e5b47e'
    assert len(d['cells']) == 15 and d['selected']['beta'] == 0.
    assert d['best_positive']['beta'] > 0 and d['quality_gain_ge_0015'] is False
    assert d['input_counts']['conflicting_encoded_inputs_quarantined'] == 126
    for c in d['cells']: matrices(c['val'])


def test_all106_selective_policy_matrices_and_zero_FN_recovery_are_present():
    d = read('selective-recall-all106.json')
    assert set(d['backends']) == {'retained-ensemble', 'paired-positive'}
    assert sum(len(b['cells']) for b in d['backends'].values()) == 106
    assert not d['held_read'] and not d['blind_read'] and not d['runtime_promoted']
    for b in d['backends'].values():
        assert len(b['cells']) == b['unique_cells'] == 53
        for c in b['cells']:
            matrices(c['val'])
            assert c['val_transition_vs_control']['FN_recovered'] == 0


def test_chapter_links_existing_raw_evidence_and_discloses_uncertainty_and_human_absence():
    p = ROOT / 'docs/reports/negative-results.md'; s = p.read_text()
    import re
    for href in re.findall(r'\]\(([^)]+)\)', s):
        if href.startswith(('http://', 'https://', '#')): continue
        rel = href.split('#')[0]
        if rel: assert (p.parent / rel).resolve().is_file(), href
    assert '0/11' in s and 'Holm' in s and 'эквивалентность' in s
    assert '767' in s and '106' in s and 'held' in s.lower()
    assert 'agreementnull' in s and 'Human labels0' in s
