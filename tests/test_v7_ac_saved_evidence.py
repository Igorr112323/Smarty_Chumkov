# SPDX-License-Identifier: MIT
"""P1A tests: synthetic ZIPs/counts only; never real payloads or model work."""
from copy import deepcopy
import io
import os
from pathlib import Path
import stat
import warnings
import zipfile

import numpy as np
import pytest

from tools import v7_ac_evidence_reader as r

A = 'A-pair-order.json'
C = 'own-C/C-row-order.json'


def packet(entries, compression=zipfile.ZIP_DEFLATED):
    data = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        with zipfile.ZipFile(data, 'w', compression=compression) as archive:
            for name, raw in entries:
                archive.writestr(name, raw)
    return data.getvalue()


def synthetic_binding(raw):
    b = r.Binding(r.W7_RUN, r.W7_SHA, 16738244324,
                  'v7-wave7-selection-fold-0', len(raw), r.sha(raw))
    meta = {'id': b.artifact_id, 'name': b.name, 'size_in_bytes': b.size,
            'digest': 'sha256:' + b.digest, 'expired': False,
            'workflow_run': {'id': b.run, 'head_sha': b.head, 'head_branch': r.BRANCH}}
    return b, meta


def download_bytes(raw, seen):
    def write(binding, target):
        seen.append(target)
        assert stat.S_IMODE(target.parent.stat().st_mode) == 0o700
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(raw)
    return write


@pytest.mark.parametrize('prefix', ['', 'one-wrapper/'])
def test_only_A_C_canaries_reach_zip_open_and_cleanup(prefix, monkeypatch):
    raw = packet([(prefix+A, b'["AUTHORED-A"]'), (prefix+C, b'["AUTHORED-C"]'),
                  (prefix+'C-T-emissions.json', b'AUTHORED-MIXED-CANARY'),
                  (prefix+'T-predictions.json', b'AUTHORED-T-CANARY')])
    b, meta = synthetic_binding(raw); seen = []; opened = []
    original = zipfile.ZipFile.open
    def spy(self, info, *args, **kwargs):
        assert isinstance(info, zipfile.ZipInfo)
        opened.append(info.filename)
        assert info.filename in (prefix+A, prefix+C)
        return original(self, info, *args, **kwargs)
    monkeypatch.setattr(zipfile.ZipFile, 'open', spy)
    members, receipt = r.read_bound(b, (A, C), {A: r.sha(b'["AUTHORED-A"]')},
        metadata=meta, downloader=download_bytes(raw, seen))
    assert set(members) == {A, C} and len(opened) == 2
    assert sum(e['published_digest_verified'] for e in receipt) == 1
    assert all(not p.parent.exists() for p in seen)


@pytest.mark.parametrize('name', ['../escape', '/absolute', 'bad\\..\\escape',
                                 'a/../escape', 'a//escape', './escape', 'C:/escape'])
def test_traversal_fails_before_any_payload_open(name, monkeypatch):
    raw = packet([(A, b'[]'), (name, b'AUTHORED-UNOPENED')])
    def forbidden(*args, **kwargs):
        pytest.fail('unsafe archive payload opened')
    monkeypatch.setattr(zipfile.ZipFile, 'open', forbidden)
    with pytest.raises(r.ProtocolError, match='unsafe_zip_entry'):
        r.select_members(io.BytesIO(raw), (A,))


@pytest.mark.parametrize('damage', ['duplicate', 'symlink', 'special', 'unsupported',
                                   'missing', 'extra-alias', 'two-wrappers', 'file-parent'])
def test_ambiguous_or_special_archives_fail_before_open(damage, monkeypatch):
    entries = [(A, b'[]')]
    if damage == 'duplicate': entries.append((A, b'[]'))
    elif damage in ('symlink', 'special'):
        info = zipfile.ZipInfo('unopened'); info.create_system = 3
        info.external_attr = ((stat.S_IFLNK if damage == 'symlink' else stat.S_IFIFO) | 0o600) << 16
        entries.append((info, b'AUTHORED-NOT-READ'))
    elif damage == 'missing': entries = [('T-predictions.json', b'AUTHORED-T')]
    elif damage == 'extra-alias': entries.append(('alias/'+A, b'[]'))
    elif damage == 'two-wrappers': entries = [('outer/inner/'+A, b'[]')]
    elif damage == 'file-parent': entries += [('parent', b''), ('parent/child', b'')]
    raw = packet(entries, zipfile.ZIP_BZIP2 if damage == 'unsupported' else zipfile.ZIP_STORED)
    def forbidden(*args, **kwargs): pytest.fail('invalid archive opened')
    monkeypatch.setattr(zipfile.ZipFile, 'open', forbidden)
    with pytest.raises(r.ProtocolError): r.select_members(io.BytesIO(raw), (A,))


@pytest.mark.parametrize('damage', ['member', 'total', 'ratio', 'entries', 'encrypted', 'strong-encryption'])
def test_fixed_resource_limits_and_encryption(damage, monkeypatch):
    raw = packet([(A, b'x'*512)])
    if damage == 'member': monkeypatch.setattr(r, 'MAX_MEMBER', 511)
    if damage == 'total': monkeypatch.setattr(r, 'MAX_TOTAL', 511)
    if damage == 'ratio': monkeypatch.setattr(r, 'MAX_RATIO', 1)
    if damage == 'entries': monkeypatch.setattr(r, 'MAX_ENTRIES', 0)
    if damage in ('encrypted', 'strong-encryption'):
        # Synthetic central-directory flag; no encrypted payload is decrypted.
        data = bytearray(raw); i = data.index(b'PK\x01\x02')
        data[i+8] |= 1 if damage == 'encrypted' else 64
        raw = bytes(data)
    def forbidden(*args, **kwargs): pytest.fail('resource-rejected payload opened')
    monkeypatch.setattr(zipfile.ZipFile, 'open', forbidden)
    with pytest.raises(r.ProtocolError): r.select_members(io.BytesIO(raw), (A,))


def test_forbidden_names_cannot_be_requested():
    raw = packet([('C-T-emissions.json', b'AUTHORED-MIXED')])
    with pytest.raises(r.ProtocolError, match='non_allowlisted_request'):
        r.select_members(io.BytesIO(raw), ('C-T-emissions.json',))


@pytest.mark.parametrize('damage', ['member-hash', 'outer-hash', 'outer-size', 'mode', 'download'])
def test_failures_cleanup_and_never_return_partial_members(damage):
    raw = packet([(A, b'[]')]); b, meta = synthetic_binding(raw); seen = []
    expected = {A: '0'*64} if damage == 'member-hash' else None
    if damage == 'outer-hash':
        b = r.Binding(b.run, b.head, b.artifact_id, b.name, b.size, '0'*64)
        meta['digest'] = 'sha256:' + b.digest
    if damage == 'outer-size':
        b = r.Binding(b.run, b.head, b.artifact_id, b.name, b.size+1, b.digest)
        meta['size_in_bytes'] = b.size
    def downloader(binding, target):
        download_bytes(raw, seen)(binding, target)
        if damage == 'mode': target.chmod(0o644)
        if damage == 'download': raise r.AccessBlocked('authenticated_zip_transport_failed')
    with pytest.raises((r.ProtocolError, r.AccessBlocked)):
        r.read_bound(b, (A,), expected, metadata=meta, downloader=downloader)
    assert seen and all(not p.parent.exists() for p in seen)


def test_cleanup_failure_is_terminal(monkeypatch):
    original = r.tempfile.TemporaryDirectory.cleanup
    seen = []
    def denied(self):
        seen.append(self); raise OSError('AUTHORED cleanup failure')
    monkeypatch.setattr(r.tempfile.TemporaryDirectory, 'cleanup', denied)
    with pytest.raises(r.ProtocolError, match='cleanup_failed'):
        with r.private_area(): pass
    for area in seen: original(area)


@pytest.mark.parametrize('field', ['id', 'name', 'size_in_bytes', 'digest', 'expired', 'workflow_run'])
def test_binding_rejected_before_downloader(field):
    raw = packet([(A, b'[]')]); b, meta = synthetic_binding(raw); meta[field] = None
    if field == 'workflow_run': meta[field] = {}
    def forbidden(*args): pytest.fail('download before binding')
    with pytest.raises(r.ProtocolError): r.read_bound(b, (A,), metadata=meta, downloader=forbidden)


def test_strict_JSON_rejects_duplicate_and_nonfinite():
    for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'not-json'):
        with pytest.raises(r.ProtocolError): r.strict_json(raw)

# Offline science-shaped audits use tiny authored counts, not campaign data.
from tools import v7_ac_saved_evidence as d


def C_fixture():
    config = {'max_spans':1,'nms_iou':.1,'min_span_tokens':1}
    base_grid = [{'threshold':.5,'decoder':config}, {'threshold':None,'decoder':config}]
    empty = np.asarray([[0,0,1,0,0,2,10],[0,0,0,0,0,0,10]],dtype=np.int64)
    baseline = np.asarray([[1,0,0,2,0,0,10],[0,1,0,0,2,0,8]],dtype=np.int64)
    base = np.stack([baseline,empty]); gate = np.asarray([.8,.15])
    original = dict(base_grid[0])
    grid = [{**original,'gate_threshold':t,'original_policy_sha256':d.digest(original)} for t in d.GATES]
    counts = np.asarray([np.where((np.ones(2,dtype=bool) if t is None else gate>=t)[:,None],baseline,empty)
                         for t in d.GATES])
    from spanver.v7_budget_selection import select_policy
    policy = select_policy(grid,counts.sum(axis=1),geometry='native',family='no_unit_merge',budget=.40)
    return {'w7_order':['AUTHORED-C-0','AUTHORED-C-1'],'w8_order':['AUTHORED-C-0','AUTHORED-C-1'],
            'base_orders':[['AUTHORED-C-0','AUTHORED-C-1']]*2,
            'frozen_grid':base_grid,'frozen_counts':base,'empty':empty,'gate':gate,
            'original':original,'w8_grid':grid,'w8_counts':counts,'saved_policy':policy}


def test_count_identities_and_cross_bound_ten_choice_parity():
    f = C_fixture(); assert d.count_identities(f['frozen_counts'],f['empty'])
    result = d.cross_bound_C(**f)
    assert result['equality'] and result['winner_index'] == 2
    assert result['decisive_component'] == 'earlier_grid_index'
    assert len(result['choices']) == 10
    assert all(type(x['TP']) is int for x in result['choices'])


@pytest.mark.parametrize('damage',['shape','float','negative','nonfinite','span-gold','token-gold','token-negative','empty'])
def test_invalid_seven_count_units_fail_closed(damage):
    f = C_fixture(); c = f['frozen_counts'].copy(); e = f['empty'].copy()
    if damage == 'shape': c = c[:,:,:6]
    elif damage == 'float': c = c.astype(float)
    elif damage == 'negative': c[0,0,1] = -1
    elif damage == 'nonfinite': c = c.astype(float); c[0,0,0] = np.nan
    elif damage == 'span-gold': c[0,0,2] += 1
    elif damage == 'token-gold': c[0,0,5] += 1
    elif damage == 'token-negative': c[0,0,6] += 1
    elif damage == 'empty': e[0,1] = 1
    with pytest.raises(r.ProtocolError): d.count_identities(c,e)


@pytest.mark.parametrize('damage',['order','base-order','duplicate','gate-nan','gate-range','base-nonunique',
    'base-empty','grid','base-threshold','count-mask','saved-index','saved-hash','saved-F1'])
def test_cross_binding_or_selector_mismatch_never_repairs_history(damage):
    f = deepcopy(C_fixture())
    if damage == 'order': f['w8_order'].reverse()
    elif damage == 'base-order': f['base_orders'][0] = list(reversed(f['w7_order']))
    elif damage == 'duplicate': f['w7_order'] = ['AUTHORED-duplicate']*2
    elif damage == 'gate-nan': f['gate'][0] = np.nan
    elif damage == 'gate-range': f['gate'][0] = 1.1
    elif damage == 'base-nonunique': f['frozen_grid'][1] = dict(f['frozen_grid'][0])
    elif damage == 'base-empty': f['original']['threshold'] = None
    elif damage == 'grid': f['w8_grid'][-1]['gate_threshold'] = .95
    elif damage == 'base-threshold': f['w8_grid'][0]['threshold'] = .7
    elif damage == 'count-mask': f['w8_counts'][2,1] = f['w8_counts'][0,1]
    elif damage == 'saved-index': f['saved_policy']['grid_index'] = 0
    elif damage == 'saved-hash': f['saved_policy']['grid_sha256'] = '0'*64
    elif damage == 'saved-F1': f['saved_policy']['calibration_SpanF1'] = .999
    before = deepcopy(f)
    with pytest.raises(r.ProtocolError): d.cross_bound_C(**f)
    for key in f:
        if isinstance(f[key],np.ndarray): np.testing.assert_equal(f[key],before[key])
        else: assert f[key] == before[key]


@pytest.mark.parametrize('mode,expected', [('F1','SpanF1'),('FPR','lower_tokenFPR'),('index','earlier_grid_index')])
def test_synthetic_disabled_gate_reason_is_exact_not_historical_fold4(mode,expected):
    f = C_fixture()
    grid = f['w8_grid']
    # Aggregate selector test only. All base candidate thresholds remain .5.
    totals = np.repeat(np.asarray([[2,2,2,0,20,0,80]],dtype=np.int64),10,axis=0)
    if mode == 'F1': totals[0,:3] = [3,1,1]
    if mode == 'FPR': totals[1:,4] = 30; totals[1:,6] = 70
    from spanver.v7_budget_selection import select_policy
    policy = select_policy(grid,totals,geometry='native',family='no_unit_merge',budget=.40)
    audit = d.audit_selector(grid,totals,policy)
    assert policy['gate_threshold'] is None and audit['decisive_component'] == expected
    assert audit['decisive_component'] != 'candidate_threshold_is_None'
    assert d.build()['measurements']['W8_fold4_null_reason'] is None


def test_exact_source_tie_preference38_then_lowerFPR_then_index():
    f = C_fixture(); grid = f['w8_grid']
    totals = np.repeat(np.asarray([[2,2,2,0,39,0,61]],dtype=np.int64),10,axis=0)
    totals[3,4:7:2] = [38,62]
    from spanver.v7_budget_selection import select_policy
    policy = select_policy(grid,totals,geometry='native',family='no_unit_merge',budget=.40)
    audit = d.audit_selector(grid,totals,policy)
    assert audit['winner_index'] == 3 and audit['decisive_component'] == 'preference_0_38'
    assert audit['survivors_after_each_component'] == [10,10,1,1,1,1]
    totals[5,4:7:2] = [37,63]
    policy = select_policy(grid,totals,geometry='native',family='no_unit_merge',budget=.40)
    assert d.audit_selector(grid,totals,policy)['decisive_component'] == 'lower_tokenFPR'
    totals[7,:3] = [4,0,0];totals[7,4:7:2] = [41,59]
    policy = select_policy(grid,totals,geometry='native',family='no_unit_merge',budget=.40)
    assert d.audit_selector(grid,totals,policy)['winner_index'] == 5


@pytest.mark.parametrize('leak',['ID','text','coordinates','per-pair-scores','arbitrary-string','aligned-numbers','local-path','URL'])
def test_recursive_public_guard_rejects_canaries(leak):
    report = d.build()
    if leak == 'ID': report['pair_id'] = 'AUTHORED-LEAK-ID'
    elif leak == 'text': report['measurements']['document_text'] = 'AUTHORED LEAK TEXT'
    elif leak == 'coordinates': report['measurements']['coordinates'] = [[1,2],[3,4]]
    elif leak == 'per-pair-scores': report['measurements']['C_gate_statistics'] = [.1,.2,.3]
    elif leak == 'arbitrary-string': report['status'] = 'AUTHORED private text'
    elif leak == 'aligned-numbers': report['access']['downloaded_bytes'] = list(range(110))
    elif leak == 'local-path': report['base_commit'] = '/AUTHORED/private/path'
    elif leak == 'URL': report['access']['attempts'][0]['outcome'] = 'https://example.invalid/?auth=AUTHORED-CANARY'
    with pytest.raises(r.ProtocolError): d.encode(report)
    with pytest.raises(r.ProtocolError): d.render_markdown(report)


def test_residual_null_provenance_and_no_proxy_substitution():
    report = d.build(); d.guard(report)
    values = {x['request']:x for x in report['residual_nulls']}
    assert all(x['value'] is None for x in values.values())
    assert values['A_genuine_head_OOF_scores_ranks_margins_stage']['reason'] == 'head_fitted_on_all_A_no_nested_head_oof_saved'
    assert values['W8_fold4_null_reason']['status'] == 'access_blocked'
    assert values['C_candidate_quantiles_AUROC_AUPRC_ranks_margins']['status'] == 'not_physically_saved'
    report['residual_nulls'][0]['status'] = 'measured'
    with pytest.raises(r.ProtocolError,match='residual_null_semantics'): d.encode(report)


def test_offline_export_determinism_bounds_and_zero_claims():
    a,b = d.build(),d.build(); assert d.encode(a) == d.encode(b)
    assert len(d.encode(a)) <= 131072
    assert len(d.render_markdown(a).splitlines()) <= 300
    assert a['status'] == d.STATUS and not a['measurements']['real_data_audit_executed']
    assert a['access']['downloaded_bytes'] is None
    assert a['access']['measured_member_receipts'] == []
    assert all(v == 0 for v in a['safety'].values())
    assert all(not x['verified_outer_zip'] and x['measured_zip_sha256'] is None for x in a['artifacts'])
    assert a['next_research_GO']['new_separate_direct_GO_required']
    assert d.static_guard()


def test_no_online_or_training_imports_or_calls_in_offline_test_path():
    import ast
    names = ('tools/v7_ac_evidence_reader.py','tools/v7_ac_saved_evidence.py')
    for path in names:
        tree = ast.parse((d.ROOT/path).read_bytes())
        for node in tree.body:
            if isinstance(node,ast.Import):
                assert all(not a.name.startswith(('subprocess','urllib','requests','torch','transformers')) for a in node.names)
            if isinstance(node,ast.ImportFrom):
                assert node.module in ('contextlib','dataclasses','pathlib','tools')
        assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
            and n.func.id in ('exec','eval','__import__','compile') for n in ast.walk(tree))
    assert r.ALLOWED == frozenset((*r.W7_REQUIRED,*r.W8_REQUIRED))
    assert len(r.W7_REQUIRED) == 18 and len(r.W8_REQUIRED) == 25

# P1A3S additive cases below. The original 74 cases above are byte-preserved.
# All campaign-shaped inputs below are authored in memory, NOT genuine evidence.
import base64
import gzip
import hashlib
import json
import random
import zlib

from tools import v7_ac_collect as ac


def authored_npz(**values):
    handle = io.BytesIO()
    np.savez_compressed(handle, **values)
    return handle.getvalue()


def authored_campaign():
    """Ten invented pairs; each C once / A three times. Never a corpus."""
    w7, w8 = {}, {}
    grid = ac.base_grid()
    from spanver.v7_budget_selection import select_policy
    for fold in range(5):
        order = [f'AUTHORED-ONLY-{fold}-positive', f'AUTHORED-ONLY-{fold}-clean']
        empty = np.asarray([[0, 0, 2, 0, 0, 2, 10], [0, 0, 0, 0, 0, 0, 10]], dtype=np.int64)
        frozen = np.asarray([[1, 1, 1, 1, 1, 1, 9], [0, 1, 0, 0, 1, 0, 9]], dtype=np.int64)
        ranker = np.asarray([[2, 0, 0, 2, 0, 0, 10], [0, 1, 0, 0, 1, 0, 9]], dtype=np.int64)
        counts = {}
        for source, base, cutoff in (('frozen', frozen, .50), ('ranker', ranker, .70)):
            values = []
            for p in grid:
                if p['threshold'] is None or p['threshold'] > cutoff:
                    values.append(empty)
                else:
                    v = base.copy()
                    if source == 'ranker' and p['threshold'] > .50:
                        v[1] = empty[1]
                    values.append(v)
            counts[source] = np.asarray(values)
        gate = np.asarray([.8, .8 if fold == 4 else .15])
        members = {'own-C/C-row-order.json': ac.canonical(order),
                   'own-C/C-answer-gate-and-empty-counts.npz': authored_npz(gate=gate, empty=empty)}
        for source in ('ranker', 'frozen'):
            prefix = 'own-C/calibration/' + source + '/'
            members[prefix + 'C-counts.npz'] = authored_npz(counts=counts[source])
            members[prefix + 'C-grid.json'] = ac.canonical(grid)
            members[prefix + 'C-row-order.json'] = ac.canonical(order)
        policies, receipts = {}, {}
        for short, source in ac.SOURCES.items():
            key = 'frozen' if short == 'joint_gate' else 'ranker'
            candidates, totals, masks = ac.expand_counts(grid, counts[key], empty, gate, short != 'ranker')
            expanded_raw = authored_npz(totals=totals, masks=masks)
            if short != 'ranker_gate':
                prefix = 'own-C/' + source + '/'
                members[prefix + 'C-grid.json'] = ac.canonical(candidates)
                members[prefix + 'C-expanded-totals-and-masks.npz'] = expanded_raw
            prefix = 'own-C/calibration/' + key + '/'
            receipts[source] = {'base_source': key,
                'base_grid_hashes': {name: r.sha(members[prefix + name])
                    for name in ('C-counts.npz', 'C-grid.json', 'C-row-order.json')},
                'expanded_grid_sha256': d.digest(candidates), 'grid_size': len(candidates),
                'answer_gate_thresholds': list(ac.GATES if short != 'ranker' else (None,)),
                'expanded_totals_file_sha256': r.sha(expanded_raw)}
            for budget in (.35, .38, .40, None):
                name = source + ('__max_span_f1' if budget is None else '__fpr_budget' +
                    ('' if budget == .40 else '__C' + f'{budget:.2f}'.replace('.', '_')))
                policies[name] = select_policy(candidates, totals, geometry='native', family='no_unit_merge', budget=budget)
        members['own-C/C-grid-bindings.json'] = ac.canonical(receipts)
        members['C-selected-policies.json'] = members['own-C/C-selected-policies.json'] = ac.canonical(policies)
        A_order = [f'AUTHORED-ONLY-{j}-{label}' for j in range(5) if j not in (fold, (fold + 1) % 5)
                   for label in ('positive', 'clean')]
        vectors, labels, qualities, exact, weights, anchors, answer_labels = [], [], [], [], [], [], []
        for pid in A_order:
            positive = pid.endswith('positive')
            vectors.extend([np.arange(16, dtype=float) / 20 + .1, np.arange(16, dtype=float) / 30 + .05])
            labels.extend([int(positive), 0]); qualities.extend([1. if positive else 0., 0.])
            exact.extend([int(positive), 0]); weights.extend([.8, .2] if positive else [.5, .5])
            answer_labels.append(int(positive))
            anchors.append([{'gold_index': 0, 'candidate_index': 0, 'exact': True,
                             'negative_indices': [1], 'localization_indices': [1]},
                            {'gold_index': 1, 'candidate_index': 0, 'exact': False,
                             'negative_indices': [1], 'localization_indices': []}] if positive else [])
        n = len(A_order)
        members['A-pair-order.json'] = ac.canonical(A_order)
        members['A-hard-positive-and-competitor-design.json'] = ac.canonical(anchors)
        members['A-inner-matrix.npz'] = authored_npz(vectors=np.asarray(vectors), labels=np.asarray(labels),
            weights=np.asarray(weights), qualities=np.asarray(qualities), exact=np.asarray(exact),
            pair_offsets=np.arange(n + 1, dtype=np.int64) * 2,
            coordinates=np.tile(np.asarray([[0, 0], [1, 1]], dtype=np.int64), (n, 1)),
            answer_labels=np.asarray(answer_labels), answer_lengths=np.full(n, 2, dtype=np.int64))
        assert set(members) == set(r.W7_REQUIRED)
        w7[fold] = members
        original = select_policy(grid, counts['frozen'].sum(axis=1), geometry='native', family='no_unit_merge', budget=.40)
        w8_grid = [{**{k: original[k] for k in ('threshold', 'decoder')}, 'gate_threshold': t,
                    'original_policy_sha256': d.digest(original)} for t in ac.GATES]
        all_counts = np.asarray([np.where(mask[:, None], counts['frozen'][original['grid_index']], empty)
                                 for mask in ac.gate_masks(gate)])
        policy = select_policy(w8_grid, all_counts.sum(axis=1), geometry='native', family='no_unit_merge', budget=.40)
        prefix = f'folds/{fold}/'
        for name, value in (('C-order.json', order), ('C-gate-grid.json', w8_grid),
                            ('original-frozen-policy.json', original), ('C-policy.json', policy)):
            w8[prefix + name] = ac.canonical(value)
        w8[prefix + 'C-all-gate-seven-counts.npz'] = authored_npz(counts=all_counts)
    assert set(w8) == set(r.W8_REQUIRED)
    return w7, w8


@pytest.fixture(scope='module')
def authored_measurements():
    w7, w8 = authored_campaign()
    return ac.analyze_campaign(w7, w8)


@pytest.fixture(scope='module')
def authored_public_report(authored_measurements):
    # A schema-shaped test value only; its receipts are NOT real ZIP observations.
    sources = []
    for b in d.committed_bindings():
        required = r.W8_REQUIRED if b.run == r.W8_RUN else r.W7_REQUIRED
        sources.append({'recovery_kind': 'outer_zip_sha256', 'binding': ac.binding_record(b),
            'authenticated_metadata_matched': True, 'outer_size_sha256_verified': True,
            'measured_zip_sha256': b.digest, 'measured_folds': list(range(5)) if b.run == r.W8_RUN else [int(b.name[-1])],
            'selected_opens': len(required), 'forbidden_opens': 0,
            'members': [[name, 1, '1' * 64] for name in sorted(required)]})
    context = {'run_id': 123, 'head_sha': 'a' * 40, 'plan_sha256': 'b' * 64,
               'branch': ac.BRANCH, 'workflow': ac.WORKFLOW, 'attempt': 1}
    return ac.make_report(authored_measurements, sources, context, {
        'collected': 214, 'passed': 214, 'groups': {'P1A': 164, 'P1': 14, 'W7': 1, 'W8': 10, 'CI_evidence': 25},
        'skips': 0, 'xfails': 0, 'deselected': 0})


def test_p1a3_authored_real_analyzer_not_blocked_exporter(authored_measurements):
    m = authored_measurements
    assert len(m['W8_fifty_choice_table']) == 50
    assert all(p['count_mask_equal'] and p['saved_selector_equal'] for p in m['W7_W8_parity'])
    assert m['W8_fold4_null_reason']['gate_disabled']
    assert m['W8_fold4_null_reason']['decisive_component'] == 'earlier_grid_index'
    u = m['A_fold_occurrence_summary']
    assert (u['unique_pairs'], u['A_pair_occurrences'], u['unique_gold_spans']) == (10, 30, 10)
    assert all(a['pairs_with_reused_anchor'] == 3 for a in m['A_fold_aggregates'])
    assert all(len(p['policies']) == 12 for p in m['C_saved_policy_audits'])
    assert all(g['AUROC'] == 1. for g in m['C_gate_statistics'][:4])
    assert m['C_gate_statistics'][4]['AUROC'] == .5
    assert m['C_gate_statistics'][4]['AUPRC_average_precision_tie_grouped'] == .5
    assert all(e['delta']['counts']['FP'] == -1 for e in m['W8_ungated_vs_gated'][:4])
    assert m['W8_ungated_vs_gated'][4]['delta']['counts']['FP'] == 0
    assert all(len(f['groups']['exact_anchor_occurrences']['features']) == 16 for f in m['A_feature_profiles'])


@pytest.mark.parametrize('damage', ['missing-fold', 'W8-order', 'W8-count', 'C-gate', 'C-receipt',
                                   'A-label', 'A-design', 'A-order', 'C-policy'])
def test_p1a3_authored_bad_bindings_fail_without_repair(damage):
    w7, w8 = authored_campaign()
    if damage == 'missing-fold': del w7[4]
    elif damage == 'W8-order': w8['folds/0/C-order.json'] = ac.canonical(['AUTHORED-WRONG'])
    elif damage == 'W8-count':
        v = ac.npz_arrays(w8['folds/0/C-all-gate-seven-counts.npz'], ('counts',))['counts']; v[0, 0, 0] += 1
        w8['folds/0/C-all-gate-seven-counts.npz'] = authored_npz(counts=v)
    elif damage == 'C-gate':
        w7[0]['own-C/C-answer-gate-and-empty-counts.npz'] = authored_npz(gate=np.asarray([float('nan'), .2]), empty=np.zeros((2, 7), dtype=int))
    elif damage == 'C-receipt':
        v = r.strict_json(w7[0]['own-C/C-grid-bindings.json']); v[ac.SOURCES['ranker']]['grid_size'] += 1
        w7[0]['own-C/C-grid-bindings.json'] = ac.canonical(v)
    elif damage == 'A-label':
        v = ac.npz_arrays(w7[0]['A-inner-matrix.npz'], ('vectors', 'labels', 'weights', 'coordinates', 'pair_offsets', 'qualities', 'exact', 'answer_labels', 'answer_lengths'))
        v['labels'][0] = 0
        w7[0]['A-inner-matrix.npz'] = authored_npz(**v)
    elif damage == 'A-design':
        v = r.strict_json(w7[0]['A-hard-positive-and-competitor-design.json']); v[0][0]['negative_indices'] = [0]
        w7[0]['A-hard-positive-and-competitor-design.json'] = ac.canonical(v)
    elif damage == 'A-order': w7[0]['A-pair-order.json'] = w7[0]['own-C/C-row-order.json']
    elif damage == 'C-policy':
        v = r.strict_json(w7[0]['C-selected-policies.json']); next(iter(v.values()))['grid_index'] = 999
        w7[0]['C-selected-policies.json'] = w7[0]['own-C/C-selected-policies.json'] = ac.canonical(v)
    with pytest.raises((r.ProtocolError, KeyError)):
        ac.analyze_campaign(w7, w8)


def test_p1a3_offline_structural_guard_and_original_74_byte_prefix():
    assert ac.source_guard()
    original = ac.git_bytes('show', ac.BASE + ':tests/test_v7_ac_saved_evidence.py')
    assert (ac.ROOT / 'tests/test_v7_ac_saved_evidence.py').read_bytes().startswith(original)
    assert len(r.W7_REQUIRED) == 18 and len(r.W8_REQUIRED) == 25


@pytest.mark.parametrize('change', ['trigger', 'env', 'permission', 'concurrency', 'old-step', 'old-if',
                                   'matrix', 'remove', 'extra', 'new-permission', 'new-token'])
def test_p1a3_structural_guard_rejects_any_unapproved_ci_change(change):
    import yaml
    original = ac.git_bytes('show', ac.BASE + ':' + ac.WORKFLOW)
    new = yaml.load((ac.ROOT / ac.WORKFLOW).read_bytes(), Loader=yaml.BaseLoader)
    if change == 'trigger': new['on']['push']['branches'] = ['*']
    elif change == 'env': new['env']['HF_HUB_OFFLINE'] = '0'
    elif change == 'permission': new['permissions']['contents'] = 'write'
    elif change == 'concurrency': new['concurrency']['cancel-in-progress'] = 'false'
    elif change == 'old-step': new['jobs']['tests']['steps'][0]['with']['lfs'] = 'true'
    elif change == 'old-if': new['jobs']['tests']['if'] = 'true'
    elif change == 'matrix': new['jobs']['tests']['strategy']['matrix']['python'] = ['3.11']
    elif change == 'remove': del new['jobs']['tests']
    elif change == 'extra': new['jobs']['unauthorized'] = new['jobs'][ac.JOB]
    elif change == 'new-permission': new['jobs'][ac.JOB]['permissions']['contents'] = 'write'
    elif change == 'new-token': new['jobs'][ac.JOB]['env']['GH_TOKEN'] = '${{ github.token }}'
    with pytest.raises(r.ProtocolError):
        ac.structural_equivalence(original, yaml.safe_dump(new).encode())


def authored_context_inputs():
    # Pure values only. No os.environ mutation and no online guard invocation.
    context = {'run_id': 123, 'head_sha': 'a' * 40, 'plan_sha256': 'b' * 64,
               'branch': ac.BRANCH, 'workflow': ac.WORKFLOW, 'attempt': 1}
    env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_REPOSITORY': ac.REPOSITORY,
           'GITHUB_REF': 'refs/heads/' + ac.BRANCH, 'GITHUB_REF_NAME': ac.BRANCH, 'GITHUB_RUN_ATTEMPT': '1',
           'GITHUB_RUN_ID': '123', 'GITHUB_SHA': 'a' * 40,
           'GITHUB_WORKFLOW_REF': ac.REPOSITORY + '/' + ac.WORKFLOW + '@refs/heads/' + ac.BRANCH,
           'P1A3_DISPATCH': 'p1a3-ac:' + 'b' * 64, 'P1A3_EVIDENCE_ARTIFACT': ''}
    event = {'inputs': {'evidence_run': env['P1A3_DISPATCH'], 'evidence_artifact': ''}}
    return context, env, event


@pytest.mark.parametrize('change', ['event', 'branch', 'ref', 'SHA', 'parent', 'attempt', 'missing-sentinel',
                                   'malformed', 'wrong-plan', 'artifact', 'missing-artifact', 'run-id'])
def test_p1a3_sentinel_context_fail_closed_without_fake_actions_environment(change):
    context, env, event = authored_context_inputs()
    head, parent = context['head_sha'], ac.RUNNER_PARENT
    if change == 'event': env['GITHUB_EVENT_NAME'] = 'push'
    elif change == 'branch': env['GITHUB_REF_NAME'] = 'main'
    elif change == 'ref': env['GITHUB_REF'] = 'refs/heads/main'
    elif change == 'SHA': env['GITHUB_SHA'] = 'c' * 40
    elif change == 'parent': parent = ac.BASE
    elif change == 'attempt': env['GITHUB_RUN_ATTEMPT'] = '2'
    elif change == 'missing-sentinel': del env['P1A3_DISPATCH']
    elif change == 'malformed': env['P1A3_DISPATCH'] = 'p1a3-ac:not-a-hash'
    elif change == 'wrong-plan': env['P1A3_DISPATCH'] = 'p1a3-ac:' + 'c' * 64
    elif change == 'artifact': env['P1A3_EVIDENCE_ARTIFACT'] = 'nonempty'
    elif change == 'missing-artifact': del env['P1A3_EVIDENCE_ARTIFACT']
    elif change == 'run-id': env['GITHUB_RUN_ID'] = '-1'
    with pytest.raises(r.ProtocolError):
        ac.basic_context(env, head, parent, context['plan_sha256'], {'runner_parent': ac.RUNNER_PARENT})


def test_p1a3_pure_valid_context_and_probe_bounded_metadata():
    context, env, event = authored_context_inputs()
    assert ac.basic_context(env, context['head_sha'], ac.RUNNER_PARENT, context['plan_sha256'],
                            {'runner_parent': ac.RUNNER_PARENT}) == context
    body = ac.probe_request(context)
    assert set(body) == {'head_sha', 'name', 'external_id', 'status', 'output'}
    assert body['status'] == 'in_progress' and 'annotations' not in body['output']
    assert body['output']['text'] == ac.PROBE_MARKER
    summary = json.loads(body['output']['summary'])
    assert summary == {'phase': 'probe', 'run_id': 123, 'head_sha': 'a' * 40, 'plan_sha256': 'b' * 64}
    assert len(ac.canonical(body)) < 1024
    context['pair_id'] = 'AUTHORED-RAW-ID-CANARY'
    with pytest.raises(r.ProtocolError): ac.probe_request(context)


def authored_checks(report):
    result = []
    for i, body in enumerate(ac.transport_requests(report), 1):
        result.append({'id': i, 'head_sha': report['runner']['head_sha'],
            'name': ac.PROBE_NAME if i == 1 else body['name'],
            'external_id': f"p1a3-ac-{report['runner']['run_id']}-{i}",
            'status': body['status'], 'conclusion': body['conclusion'], 'output': body['output'],
            'app': {'slug': 'github-actions'}})
    return result


def test_p1a3_checks_roundtrip_neutral_no_annotations_and_determinism(authored_public_report):
    report = deepcopy(authored_public_report)
    raw1, raw2 = ac.encode(report), ac.encode(deepcopy(report))
    assert raw1 == raw2 and len(raw1) <= ac.MAX_RAW
    assert len(ac.render_markdown(report).splitlines()) <= 300
    bodies = ac.transport_requests(report)
    assert all(body['conclusion'] == 'neutral' and body['status'] == 'completed'
               and 'annotations' not in body and 'annotations' not in body['output'] for body in bodies)
    checks = authored_checks(report)
    reconstructed, receipt = ac.reconstruct_checks(checks, report['runner'])
    assert ac.encode(reconstructed) == raw1
    assert receipt['md_sha256'] == r.sha(ac.render_markdown(report))
    assert ac.deterministic_gzip(raw1) == ac.deterministic_gzip(raw1)
    assert ac.deterministic_gzip(raw1)[4:8] == b'\0' * 4
    print('authored-only-schema-bytes', len(raw1))


@pytest.mark.parametrize('raw_bytes,parts', [(1024, 1), (40000, 2), (80000, 3)])
def test_p1a3_exact_1_2_3_chunk_reconstruction_pure_transport(raw_bytes, parts):
    # Authored non-corpus bytes exercise chunk boundaries independently of the
    # public publisher, which refuses bytes until the aggregate schema passes.
    values = bytes(random.Random(17).randrange(256) for _ in range(raw_bytes))
    encoded = str(base64.b64encode(values), 'ascii')
    chunks = ac.split_base64(encoded)
    assert len(chunks) == parts and all(len(c) <= 48000 for c in chunks)
    assert base64.b64decode(''.join(chunks), validate=True) == values


@pytest.mark.parametrize('change', ['duplicate', 'missing', 'head', 'run', 'plan', 'receipt-SHA', 'part-index',
                                   'extra-part', 'app', 'conclusion', 'base64', 'md-SHA'])
def test_p1a3_checks_bad_parts_fail_closed(authored_public_report, change):
    checks = authored_checks(authored_public_report)
    context = authored_public_report['runner']
    if change == 'duplicate': checks.append(deepcopy(checks[0]))
    elif change == 'missing': checks.clear()
    elif change == 'head': checks[0]['head_sha'] = 'f' * 40
    elif change == 'run': checks[0]['external_id'] = 'p1a3-ac-124-1'
    elif change == 'plan':
        v = json.loads(checks[0]['output']['summary']); v['plan_sha256'] = 'f' * 64
        checks[0]['output']['summary'] = json.dumps(v)
    elif change == 'receipt-SHA':
        v = json.loads(checks[0]['output']['summary']); v['raw_json_sha256'] = 'f' * 64
        checks[0]['output']['summary'] = json.dumps(v)
    elif change == 'part-index':
        v = json.loads(checks[0]['output']['summary']); v['part_index'] = 2
        checks[0]['output']['summary'] = json.dumps(v)
    elif change == 'extra-part': checks.append({**checks[0], 'external_id': 'p1a3-ac-123-4'})
    elif change == 'app': checks[0]['app']['slug'] = 'not-github-actions'
    elif change == 'conclusion': checks[0]['conclusion'] = 'success'
    elif change == 'base64': checks[0]['output']['text'] = '*' + checks[0]['output']['text'][1:]
    elif change == 'md-SHA':
        v = json.loads(checks[0]['output']['summary']); v['md_sha256'] = 'f' * 64
        checks[0]['output']['summary'] = json.dumps(v)
    with pytest.raises(r.ProtocolError): ac.reconstruct_checks(checks, context)


@pytest.mark.parametrize('damage', ['bomb', 'trailing', 'two-streams', 'truncated', 'oversize-encoded'])
def test_p1a3_gzip_bombs_trailing_and_oversize_fail_closed(damage):
    gz = ac.deterministic_gzip(b'{}')
    if damage == 'bomb': gz = ac.deterministic_gzip(b'x' * (ac.MAX_RAW + 1))
    elif damage == 'trailing': gz += b'CANARY-TRAILING'
    elif damage == 'two-streams': gz += ac.deterministic_gzip(b'{}')
    elif damage == 'truncated': gz = gz[:-1]
    elif damage == 'oversize-encoded': gz = b'x' * (ac.MAX_B64 * 3 // 4 + 1)
    with pytest.raises(r.ProtocolError): ac.decode_gzip_bounded(gz)


@pytest.mark.parametrize('leak', ['ID', 'text', 'coordinate', 'per-pair-vector', 'exception', 'receipt', 'arbitrary-key'])
def test_p1a3_raw_canaries_cannot_reach_checks_text_or_summary(authored_public_report, leak):
    report = deepcopy(authored_public_report)
    if leak == 'ID': report['runner']['run_id'] = 'AUTHORED-RAW-ID-CANARY'
    elif leak == 'text': report['status'] = 'AUTHORED RAW DOCUMENT CANARY'
    elif leak == 'coordinate': report['measurements']['A_fold_aggregates'][0]['coordinates'] = [[1, 9]]
    elif leak == 'per-pair-vector': report['measurements']['C_gate_statistics'][0]['AUROC'] = [.1, .2]
    elif leak == 'exception': report['safety']['raw_error'] = 'AUTHORED EXCEPTION CANARY'
    elif leak == 'receipt': report['sources'][0]['members'][0][0] = 'AUTHORED-RAW-ID-CANARY'
    elif leak == 'arbitrary-key': report['measurements']['AUTHORED-RAW-KEY'] = 1
    with pytest.raises(r.ProtocolError): ac.transport_requests(report)
    with pytest.raises(r.ProtocolError): ac.render_markdown(report)


@pytest.mark.parametrize('state', ac.STOP_STATES)
def test_p1a3_failure_publisher_only_fixed_enum(state):
    context, _, _ = authored_context_inputs()
    request = ac.failure_request(context, state, 0, 403)
    assert request['status'] == 'completed' and request['conclusion'] == 'neutral'
    assert request['output']['text'] == ac.STOP_MARKER
    assert 'annotations' not in request['output']
    summary = json.loads(request['output']['summary'])
    assert set(summary) == {'phase', 'status', 'run_id', 'head_sha', 'plan_sha256', 'verified_artifacts', 'code', 'api_status'}
    assert summary['status'] == state and summary['api_status'] == 403
    assert summary['phase'] == 'api-publish' and summary['code'] == 'checks_or_actions_api_failed'
    with pytest.raises(r.ProtocolError): ac.failure_request(context, 'AUTHORED-RAW-ERROR-CANARY', 0)


def test_p1a3_return_code_has_no_storage_or_log_dependency():
    import inspect
    public_path = '\n'.join(inspect.getsource(f) for f in (ac.API, ac.api_probe, ac.probe_request,
        ac.api_publish, ac.transport_requests, ac.reconstruct_checks, ac.failure_request))
    assert 'Location' not in public_path and 'blob.core.windows.net' not in public_path
    assert 'actions.githubusercontent.com' not in public_path and '/logs' not in public_path
    assert 'api.github.com' in inspect.getsource(ac.API)
    assert 'redirect_request' in inspect.getsource(ac.API)
    workflow = ac.COLLECTOR_JOB_YAML
    assert 'emit-log' not in workflow and 'B64_BEGIN' not in workflow
    assert 'checks: write' in workflow
    assert 'contents: write' not in workflow and 'issues: write' not in workflow


def test_p1a3_cli_online_stages_are_context_guarded_without_invoking_them():
    import inspect
    source = inspect.getsource(ac.main)
    assert source.index('context = minimal_probe_context()') < source.index("api = API(os.environ.get('GH_TOKEN', ''))")
    assert source.index("if args.stage == 'api-probe':") < source.index('plan, context = runner_context()')
    assert 'online_guard(api, plan, context)' in source
    context_source = inspect.getsource(ac.runner_context)
    assert 'basic_context(os.environ, head, parent, plan_sha, plan)' in context_source
    assert 'GITHUB_EVENT_PATH' not in context_source and 'GITHUB_WORKFLOW_REF' not in context_source

@pytest.mark.parametrize('parts', [1, 2, 3])
def test_p1a3_checks_full_schema_multipart_roundtrip(authored_public_report, monkeypatch, parts):
    raw = ac.encode(authored_public_report)
    size = len(base64.b64encode(ac.deterministic_gzip(raw)))
    # Smaller authored-only boundaries exercise all integration branches. The
    # production 48000-char boundaries are independently covered above.
    monkeypatch.setattr(ac, 'PART_CHARS', (size + parts - 1) // parts)
    checks = authored_checks(authored_public_report)
    assert len(checks) == parts
    result, receipt = ac.reconstruct_checks(list(reversed(checks)), authored_public_report['runner'])
    assert ac.encode(result) == raw and receipt['part_count'] == parts
    if parts > 1:
        with pytest.raises(r.ProtocolError):
            ac.reconstruct_checks(checks[:-1], authored_public_report['runner'])
        wrong = deepcopy(checks)
        value = json.loads(wrong[-1]['output']['summary'])
        value['gzip_sha256'] = 'f' * 64
        wrong[-1]['output']['summary'] = json.dumps(value)
        with pytest.raises(r.ProtocolError): ac.reconstruct_checks(wrong, authored_public_report['runner'])


@pytest.mark.parametrize('code', [302, 401, 403, 500, None])
def test_p1a3_api_rejects_redirects_and_never_reveals_raw_errors(monkeypatch, code):
    import urllib.error
    import urllib.request
    captured = []
    class AuthoredTransport:
        def open(self, req, timeout):
            captured.append(req)
            if code is None:
                raise urllib.error.URLError('AUTHORED-RAW-TRANSPORT-ERROR-CANARY')
            raise urllib.error.HTTPError(req.full_url, code,
                'AUTHORED-RAW-API-ERROR-CANARY', {}, io.BytesIO(b'AUTHORED-RAW-BODY-CANARY'))
    def opener(*handlers):
        reject = [h for h in handlers if hasattr(h, 'redirect_request')][0]
        assert reject.redirect_request(None, None, 302, None, None, None) is None
        return AuthoredTransport()
    monkeypatch.setattr(urllib.request, 'build_opener', opener)
    with pytest.raises(ac.APIError) as error:
        ac.API('AUTHORED-NOT-A-REAL-TOKEN').request('GET', 'check-runs/123')
    assert error.value.status == code and str(error.value) == 'checks_or_actions_api_failed'
    assert len(captured) == 1 and captured[0].full_url.startswith('https://api.github.com/repos/')
    assert 'CANARY' not in str(error.value)


@pytest.mark.parametrize('change', ['rate', 'existence', 'tuple', 'policy-duplicate', 'profile-null', 'quantile'])
def test_p1a3_aggregate_semantic_invariants_fail_closed(authored_public_report, change):
    report = deepcopy(authored_public_report)
    m = report['measurements']
    if change == 'rate': m['C_fold_arm_aggregates'][0]['arms'][0]['SpanF1'] = .987654
    elif change == 'existence': m['C_fold_arm_aggregates'][0]['arms'][0]['pair_existence']['TP'] += 1
    elif change == 'tuple': m['W8_fifty_choice_table'][0]['selector_tuple'][3] = True
    elif change == 'policy-duplicate': m['C_saved_policy_audits'][0]['policies'][1] = deepcopy(m['C_saved_policy_audits'][0]['policies'][0])
    elif change == 'profile-null': m['A_feature_profiles'][0]['groups']['exact_anchor_occurrences']['features'][ac.FEATURES[0]][0] = None
    elif change == 'quantile': m['C_gate_statistics'][0]['quantiles']['clean']['q0'] = 1.
    with pytest.raises(r.ProtocolError): ac.transport_requests(report)


def test_p1a3_outer_verification_precedes_even_central_directory(monkeypatch):
    raw = packet([(A, b'[]')]); b, meta = synthetic_binding(raw)
    bad = r.Binding(b.run, b.head, b.artifact_id, b.name, b.size, '0' * 64)
    meta['digest'] = 'sha256:' + bad.digest
    seen = []
    monkeypatch.setattr(r, 'select_members', lambda *a, **k: pytest.fail('central directory before outer hash'))
    with pytest.raises(r.ProtocolError, match='outer_zip_digest_or_size_mismatch'):
        r.read_bound(bad, (A,), metadata=meta, downloader=download_bytes(raw, seen))
    assert all(not p.parent.exists() for p in seen)


def test_p1a3_workflow_probe_order_and_publisher_has_no_raw_paths():
    import inspect,yaml
    doc = yaml.load(ac.COLLECTOR_JOB_YAML, Loader=yaml.BaseLoader)[ac.JOB]
    steps = doc['steps']
    probe = next(i for i,s in enumerate(steps) if s.get('id') == 'probe')
    collector = next(i for i,s in enumerate(steps) if s.get('id') == 'collect')
    assert probe < collector
    for step in steps[:probe]:
        assert '/zip' not in step.get('run', '') and 'read_bound' not in step.get('run', '')
    source = inspect.getsource(ac.collect)
    assert source.index('verify_probe(probe, context, check_id)') < source.index('reader.read_bound(')
    publisher = next(s for s in steps if '--stage api-publish' in s.get('run', ''))
    assert 'always()' in publisher['if']
    assert set(publisher['env']) == {'GH_TOKEN','P1A3_CHECK_RUN_ID','P1A3_COLLECT_OUTCOME','P1A3_PROBE_OUTCOME',
                                     'P1A3_GUARD_OUTCOME','P1A3_DEPENDENCIES_OUTCOME','P1A3_TESTS_OUTCOME','P1A3_VERIFY_OUTCOME'}
    assert publisher['run'] == 'python tools/v7_ac_collect.py --stage api-publish'
    assert ac.PUBLIC.as_posix().endswith('/out/p1a3-ac/public')


def test_p1a3_w7_linear_equality_audit_matches_original_pure_audit():
    f = C_fixture()
    totals = f['w8_counts'].sum(axis=1)
    assert d.audit_selector(f['w8_grid'], totals, f['saved_policy'])['equality']
    assert ac.audit_saved_policy(f['w8_grid'], totals, f['saved_policy'], .40, d.digest(f['w8_grid']))
    changed = deepcopy(f['saved_policy']); changed['gate_threshold'] = None
    with pytest.raises(r.ProtocolError):
        ac.audit_saved_policy(f['w8_grid'], totals, changed, .40, d.digest(f['w8_grid']))


# P1A3S-R2: authored transport/guard regressions only. The original 74-test
# prefix and all R scientific assertions above are retained. No Actions env is
# fabricated, no online CLI stage is executed, and every API below is a stub.
import ast
import re

def authored_probe(context=None, check_id=901):
    context = context or ac.diagnostic_context(authored_context_inputs()[0])
    body = ac.probe_request(context)
    return {'id': check_id, 'head_sha': body['head_sha'], 'name': body['name'],
            'external_id': body['external_id'], 'status': body['status'],
            'output': body['output'], 'app': {'slug': 'github-actions'}}


def test_p1a3_r2_minimal_probe_posts_before_every_full_guard(monkeypatch, tmp_path):
    context, env, _ = authored_context_inputs()
    # Missing/stale sentinel, parent/plan/event-file values are intentionally
    # irrelevant to this pure probe identity validator, not to the later guard.
    env.pop('P1A3_DISPATCH'); env.pop('P1A3_EVIDENCE_ARTIFACT')
    env['GITHUB_WORKFLOW_REF'] = 'AUTHORED-IRRELEVANT'
    for name in ('validate_plan', 'basic_context', 'runner_context', 'online_guard',
                 'authenticate_sources', 'audit_dispatch_history', 'require_base_history'):
        monkeypatch.setattr(ac, name, lambda *a, **k: pytest.fail('full guard before minimal probe'))
    minimal = ac.probe_context_values(env, context['head_sha'], 'AUTHORED-NOT-A-REAL-TOKEN')
    assert minimal == ac.diagnostic_context(context) and minimal['plan_sha256'] is None
    calls = []
    class ProbeAPI:
        def request(self, method, path, body=None):
            calls.append((method, path, body))
            if method == 'POST':
                assert body == ac.probe_request(minimal) and body['head_sha'] == env['GITHUB_SHA']
                return {'id': 901}
            assert method == 'GET' and path == 'check-runs/901'
            return authored_probe(minimal)
    output = tmp_path/'authored-step-output'
    ac.api_probe(ProbeAPI(), minimal, output_path=output)
    assert [(m,p) for m,p,_ in calls] == [('POST','check-runs'),('GET','check-runs/901')]
    assert output.read_text() == 'check_run_id=901\n'
    assert 'AUTHORED' not in ac.canonical([body for _,_,body in calls]).decode()


@pytest.mark.parametrize('token', ['', None, 'AUTHORED\nCANARY', 'AUTHORED CANARY', 'x' * 8193])
def test_p1a3_r2_minimal_probe_requires_header_safe_nonempty_token(token):
    context, env, _ = authored_context_inputs()
    with pytest.raises(r.ProtocolError, match='^api_auth_unavailable$'):
        ac.probe_context_values(env, context['head_sha'], token)


def test_p1a3_r2_minimal_context_reads_only_real_env_and_head(monkeypatch):
    import inspect, os
    called = []
    def git_stub(*args):
        assert args == ('rev-parse','HEAD')
        return b'a' * 40 + b'\n'
    def values_stub(env, head, token):
        assert env is os.environ and head == 'a' * 40 and token == os.environ.get('GH_TOKEN', '')
        called.append(True)
        return 'AUTHORED-STUB-RESULT'
    monkeypatch.setattr(ac, 'git_bytes', git_stub)
    monkeypatch.setattr(ac, 'probe_context_values', values_stub)
    assert ac.minimal_probe_context() == 'AUTHORED-STUB-RESULT' and called == [True]
    src = inspect.getsource(ac.minimal_probe_context)
    assert all(name not in src for name in ('validate_plan','runner_context','basic_context','online_guard',
                                           'authenticate_sources','audit_dispatch_history','GITHUB_EVENT_PATH'))


def test_p1a3_r2_stale_sentinel_is_rejected_only_by_full_pure_context():
    context, env, event = authored_context_inputs()
    env['P1A3_DISPATCH'] = 'p1a3-ac:' + 'c' * 64
    assert ac.probe_context_values(env, context['head_sha'], 'AUTHORED-TOKEN')['plan_sha256'] is None
    with pytest.raises(r.ProtocolError, match='^dispatch_sentinel_binding$'):
        ac.basic_context(env, context['head_sha'], ac.RUNNER_PARENT, context['plan_sha256'],
                         {'runner_parent': ac.RUNNER_PARENT})
    env['P1A3_DISPATCH'] = 'p1a3-ac:' + context['plan_sha256']
    env.pop('GITHUB_WORKFLOW_REF')
    env['GITHUB_EVENT_PATH'] = 'AUTHORED-MUST-NOT-BE-OPENED'
    event['inputs'] = {'evidence_run': 'AUTHORED-IGNORED-RAW-EVENT'}
    assert ac.basic_context(env, context['head_sha'], ac.RUNNER_PARENT, context['plan_sha256'],
                            {'runner_parent': ac.RUNNER_PARENT}) == context


def test_p1a3_r2_parent_R_depth_three_and_full_stage_order():
    import inspect,yaml
    plan = r.strict_json((ac.ROOT/ac.PLAN).read_bytes())
    assert plan['base_commit'] == ac.BASE == '82c2cf73b55481208c7ce92297345ffe7b03215c'
    assert plan['runner_parent'] == ac.RUNNER_PARENT == '1199c2a73f8f0f01206076cea2bc6d33e8fbe006'
    assert plan['checkout_fetch_depth'] == 3
    original = ac.git_bytes('show', ac.BASE + ':' + ac.WORKFLOW)
    assert ac.structural_equivalence(original, (ac.ROOT/ac.WORKFLOW).read_bytes())
    workflow = yaml.load((ac.ROOT/ac.WORKFLOW).read_bytes(), Loader=yaml.BaseLoader)
    job = workflow['jobs'][ac.JOB]
    assert job == ac.expected_job()
    steps = job['steps']
    assert steps[0]['with']['fetch-depth'] == '3'
    assert steps[1]['with']['python-version'] == '3.11.18'
    stages = [s.get('run','').split('--stage ',1)[1] for s in steps if '--stage ' in s.get('run','')]
    assert stages == ['api-probe','guard','dependencies','tests','verify','run','api-publish']
    publisher = next(s for s in steps if '--stage api-publish' in s.get('run',''))
    assert publisher['if'] == "always() && steps.probe.outputs.check_run_id != ''"
    assert set(job['permissions'].items()) == {('contents','read'),('actions','read'),('checks','write')}
    for s in steps:
        if 'GH_TOKEN' in s.get('env',{}):
            assert s['run'].split('--stage ',1)[1] in ('api-probe','guard','run','api-publish')
    assert 'GH_TOKEN' not in job['env']
    src = inspect.getsource(ac.runner_context)
    assert "git_bytes('rev-parse', 'HEAD^')" in src and 'basic_context(os.environ' in src


def test_p1a3_r2_missing_base_is_diagnostic_before_plan_or_payload(monkeypatch, tmp_path):
    calls = []
    def unavailable(*args, **kwargs):
        calls.append(args)
        raise r.ProtocolError('git_read_failed')
    monkeypatch.setattr(ac, 'git_bytes', unavailable)
    monkeypatch.setattr(ac, 'regular_bytes', lambda *a, **k: pytest.fail('plan read before BASE diagnosis'))
    monkeypatch.setattr(r, 'read_bound', lambda *a, **k: pytest.fail('payload before BASE diagnosis'))
    with pytest.raises(r.ProtocolError, match='^base_commit_unavailable$'):
        ac.validate_plan(tmp_path)
    assert calls == [('cat-file','-e',ac.BASE+'^{commit}')]


def test_p1a3_r2_science_golden_ast_schema_and_reference_are_exact():
    reference = ac.git_bytes('show', ac.RUNNER_PARENT + ':tools/v7_ac_collect.py')
    current = (ac.ROOT/'tools/v7_ac_collect.py').read_bytes()
    assert ac.scientific_guard(reference, current)
    assert ac.scientific_snapshot(current) == ac.scientific_snapshot(reference)
    assert r.sha(ac.canonical(ac.scientific_snapshot(reference))) == ac.SCIENTIFIC_AST_SHA256
    assert d.digest(ac.PUBLIC_SCHEMA) == ac.AGGREGATE_SCHEMA_SHA256 == 'd84e69bb2b462336615a57297439c5d539ed768be1b5eeba0fa9a97228d38b6b'
    assert len(ac.SCIENTIFIC_FUNCTIONS) == 51 and len(ac.SCIENTIFIC_VARIABLES) == 33
    assert {'point','delta','load_C','A_facts','gate_statistics','analyze_campaign','guard_public','encode',
            'make_report','render_markdown','selector_table','audit_saved_policy'} <= set(ac.SCIENTIFIC_FUNCTIONS)
    assert d.encode(d.build()) == (ac.ROOT/d.OUT).read_bytes()
    assert d.render_markdown(d.build()).encode() == (ac.ROOT/d.MD).read_bytes()


@pytest.mark.parametrize('node_name', ['point','selector_table','A_facts','gate_statistics','PUBLIC_SCHEMA','COUNT_KEYS'])
def test_p1a3_r2_science_ast_mutations_fail_closed(node_name):
    reference = ac.git_bytes('show', ac.RUNNER_PARENT + ':tools/v7_ac_collect.py')
    tree = ast.parse((ac.ROOT/'tools/v7_ac_collect.py').read_bytes())
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name == node_name:
            n.body.append(ast.Expr(value=ast.Constant(value='AUTHORED-SCIENCE-MUTATION')))
            break
        if isinstance(n, ast.Assign) and any(isinstance(t,ast.Name) and t.id == node_name for t in n.targets):
            n.value = ast.Constant(value='AUTHORED-SCHEMA-MUTATION')
            break
    else:
        pytest.fail('missing protected scientific node')
    changed = ast.unparse(ast.fix_missing_locations(tree)).encode()
    with pytest.raises(r.ProtocolError, match='^scientific_ast_changed$'):
        ac.scientific_guard(reference, changed)


def authored_sibling_jobs(context, queued=False):
    jobs = [{'id': 1000+i, 'name': name, 'run_id': context['run_id'],
             'status': 'queued' if queued else 'completed', 'conclusion': None if queued else 'skipped', 'steps': []}
            for i,name in enumerate(ac.expected_old_jobs())]
    return jobs + [{'id': 2000, 'name': ac.JOB, 'run_id': context['run_id'],
                    'status': 'in_progress', 'conclusion': None, 'steps': []}]


@pytest.mark.parametrize('pending', ['queued','missing','own-queued'])
def test_p1a3_r2_jobs_wait_for_all_twelve_skips(pending):
    context,_,_ = authored_context_inputs()
    first = authored_sibling_jobs(context, queued=pending=='queued')
    if pending == 'missing': first.pop(0)
    if pending == 'own-queued': first[-1]['status'] = 'queued'
    final = authored_sibling_jobs(context)
    calls, pauses, now = [], [], [0.]
    class JobsAPI:
        def request(self, method, path, body=None, *, timeout):
            assert method == 'GET' and path == 'actions/runs/123/jobs?filter=latest&per_page=100'
            assert 0 < timeout <= 10
            calls.append(path)
            jobs = first if len(calls) == 1 else final
            return {'jobs': jobs, 'total_count': len(jobs)}
    def pause(seconds):
        pauses.append(seconds); now[0] += seconds
    assert ac.await_sibling_quiescence(JobsAPI(), context, clock=lambda:now[0], pause=pause) == final
    assert len(calls) == 2 and pauses == [1] and now[0] == 1


@pytest.mark.parametrize('step', [
    {'status':'in_progress','conclusion':None}, {'status':'completed','conclusion':'success'},
    {'status':'completed','conclusion':'failure'}, {'status':'completed','conclusion':'cancelled'}])
def test_p1a3_r2_any_executed_legacy_step_stops_immediately(step):
    context,_,_ = authored_context_inputs()
    jobs = authored_sibling_jobs(context, queued=True)
    jobs[0]['steps'] = [{'name':'AUTHORED-LEGACY-RUN-STEP', **step}]
    class JobsAPI:
        def request(self, *a, **k): return {'jobs': jobs, 'total_count': 13}
    with pytest.raises(r.ProtocolError, match='^legacy_job_executed$'):
        ac.await_sibling_quiescence(JobsAPI(), context, clock=lambda:0,
                                   pause=lambda n:pytest.fail('wait after actual legacy execution'))


def test_p1a3_r2_sibling_timeout_is_bounded_ninety_seconds():
    context,_,_ = authored_context_inputs()
    jobs = authored_sibling_jobs(context, queued=True)
    now, calls, waits = [0.], [], []
    class JobsAPI:
        def request(self, method, path, body=None, *, timeout):
            calls.append(timeout)
            return {'jobs':jobs,'total_count':13}
    def pause(seconds):
        waits.append(seconds); now[0] += seconds
    with pytest.raises(r.ProtocolError, match='^sibling_jobs_not_quiescent$'):
        ac.await_sibling_quiescence(JobsAPI(), context, clock=lambda:now[0], pause=pause)
    assert now[0] == 90 and len(calls) == len(waits) == 90
    assert all(x == 1 for x in waits) and all(0 < x <= 10 for x in calls)


@pytest.mark.parametrize('change,code', [('duplicate','sibling_job_set_mismatch'),('extra','sibling_job_set_mismatch'),
    ('run','sibling_run_binding'),('legacy-result','legacy_job_executed'),('own-result','only_collector_may_execute')])
def test_p1a3_r2_sibling_set_and_run_are_exact(change,code):
    context,_,_ = authored_context_inputs(); jobs = authored_sibling_jobs(context)
    if change == 'duplicate': jobs.append(deepcopy(jobs[0]))
    elif change == 'extra': jobs[0]['name'] = 'AUTHORED-EXTRA-JOB'
    elif change == 'run': jobs[0]['run_id'] += 1
    elif change == 'legacy-result': jobs[0]['conclusion'] = 'success'
    elif change == 'own-result': jobs[-1].update(status='completed', conclusion='success')
    with pytest.raises(r.ProtocolError, match='^'+code+'$'): ac.inspect_siblings(jobs,context)


@pytest.mark.parametrize('field,wrong', [('id',124),('head_sha','c'*40),('head_branch','main'),
    ('path','.github/workflows/AUTHORED.yml'),('workflow_id',1),('event','push'),('run_attempt',2),('name','AUTHORED')])
def test_p1a3_r2_actions_api_run_binding_stays_exact(field,wrong,monkeypatch):
    context,_,_ = authored_context_inputs()
    run = {'id':123,'head_sha':context['head_sha'],'head_branch':ac.BRANCH,'path':ac.WORKFLOW,
           'workflow_id':ac.WORKFLOW_ID,'event':'workflow_dispatch','run_attempt':1,'name':'ci'}
    run[field] = wrong
    class RunAPI:
        def request(self, method, path, body=None):
            assert method == 'GET' and path == 'actions/runs/123'
            return run
    monkeypatch.setattr(ac,'await_sibling_quiescence',lambda *a,**k:pytest.fail('job IO after bad run binding'))
    with pytest.raises(r.ProtocolError, match='^actual_run_binding$'): ac.check_run_context(RunAPI(),context)


class AuthoredDispatchHistory:
    """Offline JSON responses for the exact historical exception and pagination."""
    def __init__(self, context, extra_runs=()):
        exception = ac.PRE_PAYLOAD_ATTEMPT
        self.context, self.calls = context, []
        self.run = deepcopy(exception['run'])
        self.jobs = authored_sibling_jobs({'run_id':self.run['id']})
        self.jobs[-1] = {**deepcopy(exception['job']), 'steps':deepcopy(exception['step_sequence'])}
        self.checks, self.artifacts = [], []
        self.runs = [deepcopy(self.run), {'id':context['run_id'], 'event':'workflow_dispatch',
                    'head_branch':ac.BRANCH, 'head_sha':context['head_sha'], 'run_attempt':1}, *extra_runs]
        self.other_jobs = {}
    def request(self, method, path, body=None, **kwargs):
        self.calls.append((method,path))
        assert method == 'GET' and body is None and '/logs' not in path and '/zip' not in path
        if path == 'actions/runs/49563242863': return self.run
        if path.startswith('actions/runs/49563242863/jobs?'):
            return {'jobs':self.jobs,'total_count':len(self.jobs)}
        if path.startswith('commits/'+ac.RUNNER_PARENT+'/check-runs?'):
            return {'check_runs':self.checks,'total_count':len(self.checks)}
        if path.startswith('actions/runs/49563242863/artifacts?'):
            return {'artifacts':self.artifacts,'total_count':len(self.artifacts)}
        if path.startswith('actions/workflows/'):
            assert path.startswith(ac.DISPATCH_HISTORY_PATH+'&per_page=100&page=')
            page = int(path.rsplit('=',1)[1]); start = (page-1)*100
            return {'workflow_runs':self.runs[start:start+100], 'total_count':len(self.runs)}
        if path.startswith('actions/runs/') and '/jobs?filter=all&per_page=100&page=1' in path:
            jobs = self.other_jobs.get(int(path.split('/')[2]), [])
            return {'jobs':jobs,'total_count':len(jobs)}
        pytest.fail('unexpected authored API path')


def test_p1a3_r2_history_uses_only_dispatch_endpoint_and_exact_exception():
    context,_,_ = authored_context_inputs()
    # More than one page is authored here; no real history scan is performed.
    extras = [{'id':10000+i,'event':'workflow_dispatch','head_branch':ac.BRANCH} for i in range(99)]
    api = AuthoredDispatchHistory(context,extras)
    plan = {'pre_payload_infrastructure_attempt':deepcopy(ac.PRE_PAYLOAD_ATTEMPT)}
    assert ac.audit_dispatch_history(api,plan,context)
    listings = [p for _,p in api.calls if p.startswith('actions/workflows/')]
    assert listings == [ac.DISPATCH_HISTORY_PATH+'&per_page=100&page='+str(i) for i in (1,2)]
    assert 'event=workflow_dispatch&branch=arena%2Fa09b0669-smarty-chumkov' in ac.DISPATCH_HISTORY_PATH
    assert (ac.ROOT/ac.PLAN).read_bytes() and r.strict_json((ac.ROOT/ac.PLAN).read_bytes())['pre_payload_infrastructure_attempt'] == ac.PRE_PAYLOAD_ATTEMPT


@pytest.mark.parametrize('change', ['head','run-id','attempt','event','run-result','job-id','job-run','guard',
    'api-probe','tests','collect','legacy-step','legacy-result','legacy-run','custom-check','artifact',
    'duplicate-job','extra-step','dependencies'])
def test_p1a3_r2_pre_payload_exception_accepts_nothing_else(change):
    context,_,_ = authored_context_inputs(); api = AuthoredDispatchHistory(context)
    if change == 'head': api.run['head_sha'] = 'c'*40
    elif change == 'run-id': api.run['id'] += 1
    elif change == 'attempt': api.run['run_attempt'] = 2
    elif change == 'event': api.run['event'] = 'push'
    elif change == 'run-result': api.run['conclusion'] = 'success'
    elif change == 'job-id': api.jobs[-1]['id'] += 1
    elif change == 'job-run': api.jobs[-1]['run_id'] += 1
    elif change in ('guard','api-probe','tests','collect'):
        name = ac.PRE_PAYLOAD_ATTEMPT['steps'][change]['name']
        next(s for s in api.jobs[-1]['steps'] if s['name'] == name)['conclusion'] = 'success'
    elif change == 'legacy-step': api.jobs[0]['steps'] = [{'status':'completed','conclusion':'success'}]
    elif change == 'legacy-result': api.jobs[0]['conclusion'] = 'success'
    elif change == 'legacy-run': api.jobs[0]['run_id'] += 1
    elif change == 'custom-check': api.checks = [{'external_id':'p1a3-ac-49563242863-1'}]
    elif change == 'artifact': api.artifacts = [{'id':1}]
    elif change == 'duplicate-job': api.jobs.append(deepcopy(api.jobs[-1]))
    elif change == 'extra-step': api.jobs[-1]['steps'].append({'name':'AUTHORED-EXTRA','status':'completed','conclusion':'success'})
    elif change == 'dependencies': api.jobs[-1]['steps'][6]['conclusion'] = 'success'
    with pytest.raises(r.ProtocolError, match='^prior_collector_job_exists$'):
        ac.verify_pre_payload_attempt(api,ac.PRE_PAYLOAD_ATTEMPT)


@pytest.mark.parametrize('other_id',[1,49563242864,99999999999])
def test_p1a3_r2_any_other_past_or_future_collector_is_rejected(other_id):
    context,_,_ = authored_context_inputs()
    api = AuthoredDispatchHistory(context,[{'id':other_id,'event':'workflow_dispatch','head_branch':ac.BRANCH}])
    api.other_jobs[other_id] = [{'name':ac.JOB,'status':'queued','conclusion':None}]
    with pytest.raises(r.ProtocolError, match='^prior_collector_job_exists$'):
        ac.audit_dispatch_history(api,{'pre_payload_infrastructure_attempt':ac.PRE_PAYLOAD_ATTEMPT},context)


def test_p1a3_r2_exception_plan_pin_and_new_run_id_are_not_optional():
    context,_,_ = authored_context_inputs(); api = AuthoredDispatchHistory(context)
    exception = deepcopy(ac.PRE_PAYLOAD_ATTEMPT); exception['job']['id'] += 1
    with pytest.raises(r.ProtocolError, match='^plan_pre_payload_exception$'):
        ac.verify_pre_payload_attempt(api,exception)
    context['run_id'] = ac.PRE_PAYLOAD_ATTEMPT['run']['id']
    with pytest.raises(r.ProtocolError, match='^prior_collector_job_exists$'):
        ac.audit_dispatch_history(api,{'pre_payload_infrastructure_attempt':ac.PRE_PAYLOAD_ATTEMPT},context)
    assert not api.calls


@pytest.mark.parametrize('phase,error,code,status', [
    ('guard',r.ProtocolError('dispatch_sentinel_binding'),'dispatch_sentinel_binding',None),
    ('guard',r.ProtocolError('base_commit_unavailable'),'base_commit_unavailable',None),
    ('guard',r.ProtocolError('plan_file_pin'),'plan_file_pin',None),
    ('guard',r.ProtocolError('parent_run_binding'),'parent_run_binding',None),
    ('guard',r.ProtocolError('prior_collector_job_exists'),'prior_collector_job_exists',None),
    ('guard',ac.APIError(403),'checks_or_actions_api_failed',403),
    ('dependencies',r.ProtocolError('dependency_install_failed'),'dependency_install_failed',None),
    ('tests',r.ProtocolError('complete_authored_suite_required'),'complete_authored_suite_required',None),
    ('verify',r.ProtocolError('scientific_ast_changed'),'scientific_ast_changed',None),
    ('collect',r.ProtocolError('outer_zip_digest_or_size_mismatch'),'outer_zip_digest_or_size_mismatch',None),
    ('collect',RuntimeError('AUTHORED TOKEN URL BODY PATH MEMBER ID CANARY'),'internal_stage_error',None),
    ('api-probe',ac.APIError(302),'checks_or_actions_api_failed',302)])
def test_p1a3_r2_post_probe_failures_reach_checks_without_reentering_guard(monkeypatch,tmp_path,phase,error,code,status):
    import stat
    context = ac.diagnostic_context(authored_context_inputs()[0])
    failure = tmp_path/'private'/'failure.json'
    monkeypatch.setattr(ac,'FAILURE',failure)
    monkeypatch.setattr(ac,'CONTROL',tmp_path/'absent-control.json')
    for name in ('runner_context','validate_plan','online_guard','source_guard','authenticate_sources',
                 'check_run_context','audit_dispatch_history'):
        monkeypatch.setattr(ac,name,lambda *a,**k:pytest.fail('failed full guard reentered by publisher'))
    saved = ac.record_stage_failure(phase,error,context)
    assert set(saved) == {'phase','code','api_status','run_id','head_sha'}
    assert saved == {'phase':phase,'code':code,'api_status':status,'run_id':123,'head_sha':'a'*40}
    assert len(failure.read_bytes()) <= 1024
    assert stat.S_IMODE(failure.stat().st_mode) == 0o600
    assert stat.S_IMODE(failure.parent.stat().st_mode) == 0o700
    calls = []
    class FailureAPI:
        def request(self,method,path,body=None):
            calls.append((method,path,body))
            assert path == 'check-runs/901'
            if method == 'GET': return authored_probe(context)
            assert method == 'PATCH'
            return {}
    assert not ac.api_publish(FailureAPI(),context,901,'failure','failure' if phase=='api-probe' else 'success')
    assert [(m,p) for m,p,_ in calls] == [('GET','check-runs/901'),('PATCH','check-runs/901')]
    body = calls[-1][2]; summary = r.strict_json(body['output']['summary'])
    assert summary['phase'] == phase and summary['code'] == code and summary['api_status'] == status
    assert summary['run_id'] == 123 and summary['head_sha'] == 'a'*40 and summary['plan_sha256'] is None
    assert body['status'] == 'completed' and body['conclusion'] == 'neutral'
    assert body['output']['text'] == ac.STOP_MARKER and 'annotations' not in body['output']
    assert all(word not in (ac.canonical(body)+failure.read_bytes()).decode() for word in
               ('AUTHORED','TOKEN','URL','BODY','PATH','MEMBER','CANARY'))


@pytest.mark.parametrize('error', [RuntimeError('plan_file_pin'),ValueError('dispatch_sentinel_binding'),
    OSError('AUTHORED https://secret.invalid/?token=CANARY /private/path ID'),
    r.ProtocolError('AUTHORED-RAW-CORPUS-ID'),r.ProtocolError('authored_corpus_id_canary'),
    r.ProtocolError('x'*65),r.ProtocolError(''),r.ProtocolError('api_path','AUTHORED-EXTRA-ARG')])
def test_p1a3_r2_failure_code_never_serializes_arbitrary_error_text(error):
    context = ac.diagnostic_context(authored_context_inputs()[0])
    value = ac.failure_value('collect',error,context)
    assert value['code'] == 'internal_stage_error' and value['api_status'] is None
    assert re.fullmatch('[a-z0-9_]{1,64}',value['code'])
    assert not any(x in ac.canonical(value).decode() for x in ('AUTHORED','secret','/private','CANARY','https'))


def test_p1a3_r2_unknown_exception_is_not_stringified_or_duck_typed():
    class NeverStringify(Exception):
        status = 403
        def __str__(self): pytest.fail('exception text evaluated')
    context = ac.diagnostic_context(authored_context_inputs()[0])
    assert ac.failure_value('guard',NeverStringify(),context)['code'] == 'internal_stage_error'
    assert ac.failure_value('guard',NeverStringify(),context)['api_status'] is None


@pytest.mark.parametrize('code',sorted(ac.READER_TRANSPORT_CODES))
def test_p1a3_r2_collect_reader_transport_failure_uses_only_fixed_code(code):
    context = ac.diagnostic_context(authored_context_inputs()[0])
    error = r.AccessBlocked(code,exit_code=99,detail_sha256='AUTHORED-PRIVATE-DETAIL-CANARY')
    value = ac.failure_value('collect',ac.collector_transport_error(error),context)
    assert value['code'] == code and value['api_status'] is None
    assert 'AUTHORED' not in ac.canonical(value).decode()


@pytest.mark.parametrize('damage',['extra-key','code','status','context','permissions','oversize','symlink','invalid-json'])
def test_p1a3_r2_invalid_private_failure_receipt_is_sanitized(tmp_path,damage):
    import os
    context = ac.diagnostic_context(authored_context_inputs()[0]); path = tmp_path/'private'/'failure.json'
    value = ac.record_stage_failure('guard',r.ProtocolError('dispatch_sentinel_binding'),context,path=path)
    if damage == 'extra-key': value['AUTHORED-RAW-ID'] = 'CANARY'
    elif damage == 'code': value['code'] = 'AUTHORED-RAW-CANARY'
    elif damage == 'status': value['api_status'] = 'https://AUTHORED.invalid/TOKEN'
    elif damage == 'context': value['run_id'] += 1
    if damage in ('extra-key','code','status','context'): path.write_bytes(ac.canonical(value))
    elif damage == 'permissions': os.chmod(path,0o644)
    elif damage == 'oversize': path.write_bytes(b'AUTHORED-CANARY'*100)
    elif damage == 'invalid-json': path.write_bytes(b'AUTHORED-CANARY')
    elif damage == 'symlink':
        target = path.with_name('authored-target'); path.rename(target); path.symlink_to(target)
    result = ac.read_stage_failure(context,path=path)
    assert result['code'] == 'failure_receipt_invalid' and result['phase'] == 'api-publish'
    assert 'AUTHORED' not in ac.canonical(result).decode()


@pytest.mark.parametrize('field,value,code',[
    ('GITHUB_ACTIONS','false','actions_context'),('GITHUB_REPOSITORY','AUTHORED/OTHER','actions_context'),
    ('GITHUB_EVENT_NAME','push','actions_context'),('GITHUB_REF_NAME','main','actions_context'),
    ('GITHUB_RUN_ATTEMPT','2','actions_context'),('GITHUB_RUN_ID','1e2','actions_run_id'),
    ('GITHUB_RUN_ID','0','actions_run_id'),('GITHUB_SHA','b'*40,'runner_commit_binding')])
def test_p1a3_r2_minimal_probe_still_requires_genuine_identity_values(field,value,code):
    context,env,_ = authored_context_inputs(); env[field] = value
    with pytest.raises(r.ProtocolError,match='^'+code+'$'):
        ac.probe_context_values(env,context['head_sha'],'AUTHORED-NOT-A-REAL-TOKEN')


@pytest.mark.parametrize('verified',[1,5])
def test_p1a3_r2_partial_failure_publishes_only_bounded_progress(monkeypatch,tmp_path,verified):
    full,_,_ = authored_context_inputs(); context = ac.diagnostic_context(full)
    monkeypatch.setattr(ac,'CONTROL',tmp_path/'private'/'control.json')
    monkeypatch.setattr(ac,'FAILURE',tmp_path/'private'/'failure.json')
    ac.write_control(full,'SOURCE_READ_FAILED',verified)
    ac.record_stage_failure('collect',r.ProtocolError('outer_zip_digest_or_size_mismatch'),context)
    for name in ('runner_context','check_run_context','validate_plan','authenticate_sources'):
        monkeypatch.setattr(ac,name,lambda *a,**k:pytest.fail('partial failure entered full guard'))
    bodies = []
    class PartialAPI:
        def request(self,method,path,body=None):
            assert path == 'check-runs/901'
            if method == 'GET': return authored_probe(context)
            assert method == 'PATCH'; bodies.append(body); return {}
    assert not ac.api_publish(PartialAPI(),context,901,'failure','success')
    assert len(bodies) == 1 and bodies[0]['output']['text'] == ac.STOP_MARKER
    summary = r.strict_json(bodies[0]['output']['summary'])
    assert summary['verified_artifacts'] == verified
    assert summary['code'] == 'outer_zip_digest_or_size_mismatch' and summary['phase'] == 'collect'
    assert 'members' not in summary and 'measurements' not in summary


def test_p1a3_r2_only_skipped_legacy_steps_are_nonexecuted():
    context,_,_ = authored_context_inputs(); jobs = authored_sibling_jobs(context)
    jobs[0]['steps'] = [{'status':'completed','conclusion':'skipped'}]
    assert ac.inspect_siblings(jobs,context)
    jobs[0]['status'] = 'queued'; jobs[0]['conclusion'] = None
    assert not ac.inspect_siblings(jobs,context)
