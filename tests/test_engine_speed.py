"""Synthetic equivalence/performance plumbing tests; no corpus or timings gate here."""
import json
from pathlib import Path
import random
import zipfile

import pytest
import yaml

from spanver.locate import STEPS, _apply
from spanver.module import candidate_spans, document_context, normalize
from spanver.ranker import FeatureContext, features


def test_fast_normalization_preserves_per_character_audited_semantics():
    rng = random.Random(1)
    alphabet = 'АбвГДёж123\t\n  \u00a0\u200b\u2060\u00ad«»—–ΣΟΣİe\u0301\ufb03\u202e\u0640'
    samples = ['ΟΣ', 'e\u0301', 'Ｆｏｏ １２３', '\u00a0A\u200d B\u202eC', '  а\t\nб  ']
    samples += [''.join(rng.choice(alphabet) for _ in range(rng.randrange(100))) for _ in range(200)]
    for text in samples:
        assert normalize(text) == _apply(text, len(STEPS))[0]


def test_per_pair_precomputation_preserves_every_feature_at_every_position():
    document = 'На верфи построили 17 катеров. Лес зелёный, море синее.'
    answer = 'На верфи построили 29 катеров. Лес зелёный, море синее. На верфи построили 29 катеров.'
    context = document_context(document)
    cached = FeatureContext(answer, document, context)
    for start, end, text in candidate_spans(answer):
        assert cached.vector(text, start, end) == features(text, start, end, answer, document, context[0], context[2])
    # Caller mutation must not poison the cached sufficient statistics.
    first = cached.vector('Лес зелёный', 3, 13)
    first[0] = 999
    assert cached.vector('Лес зелёный', 3, 13)[0] == 1


def test_speed_workflow_has_independent_unmasked_jobs_and_original_limits():
    from tools.benchmark_protocol import LIMITS, scenarios
    root = Path(__file__).resolve().parents[1]
    workflow = yaml.load((root / '.github/workflows/bench.yml').read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
    assert set(workflow['jobs']) == {'lexical-speed', 'model-speed'}
    for backend in ('lexical', 'model'):
        job = workflow['jobs'][backend + '-speed']
        assert 'needs' not in job
        assert any('--backend ' + backend in step.get('run', '') and '--enforce' in step['run'] for step in job['steps'])
    assert LIMITS == {1000: 0.025, 10000: None, 50000: 0.8, 2000000: 45.0}
    assert len(scenarios()) == 12


def test_missing_model_head_is_an_immediate_explicit_product_defect(tmp_path, monkeypatch):
    from tools import benchmark_protocol as bench
    monkeypatch.setattr(bench, 'source_manifest', lambda: {})
    monkeypatch.setattr(bench.platform, 'platform', lambda: 'synthetic')
    monkeypatch.setattr(bench.platform, 'processor', lambda: 'synthetic')
    monkeypatch.setattr(bench.subprocess, 'run', lambda *_args, **_kwargs: pytest.fail('missing head must not launch workers or time out'))
    output = tmp_path / 'bench.json'
    assert bench.main(['--backend', 'model', '--head', str(tmp_path / 'missing-head.json'), '--output', str(output), '--enforce']) == 1
    report = json.loads(output.read_text(encoding='utf-8'))
    assert not report['all_pass'] and len(report['scenarios']) == 6
    assert all(row['status'] == 'missing_or_incompatible_artifact' and row['error_type'] == 'HeadMissing'
               and 'samples_seconds' not in row and 'timeout_seconds' not in row for row in report['scenarios'])


def test_zip_inventory_proves_presence_not_model_quality(tmp_path):
    from tools.package_inventory import REQUIRED, compare, markdown
    from spanver.model_features import ATTENTION_FEATURES
    old, new = tmp_path / 'old.zip', tmp_path / 'new.zip'
    files = {}
    for _label, (name, symbol) in REQUIRED.items():
        files.setdefault(name, '')
        files[name] += f'def {symbol}(): pass\n'
    files['spanver/model_features.py'] += 'ATTENTION_FEATURES = ' + repr(ATTENTION_FEATURES) + '\n'
    for path, method in ((old, zipfile.ZIP_STORED), (new, zipfile.ZIP_DEFLATED)):
        with zipfile.ZipFile(path, 'w', compression=method) as archive:
            for name, text in files.items():
                archive.writestr(name, text)
    result = compare(new, old)
    assert result['all_pass'] and result['removed_entries'] == []
    assert not result['M9_quality_accepted'] and not result['accepted_head_available']
    assert all(row['method'] == 'DEFLATE' for row in result['current']['entries'])
    assert all(row['method'] == 'STORED' for row in result['baseline']['entries'])
    assert all(name in markdown(result) for name in files)
