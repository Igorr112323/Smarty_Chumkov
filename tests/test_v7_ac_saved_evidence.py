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
