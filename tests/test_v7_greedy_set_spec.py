"""Synthetic-only reference and committed aggregate assertions; no model IO."""
import json, hashlib, math, subprocess
from pathlib import Path
import pytest
from spanver import v7_greedy_set_spec as s
from spanver.evaluate import iou as contractual_iou, match_spans
from spanver.v7_candidate_stacking import decode_policy, CONFIGS
from spanver.v7_decoding import postprocess_spans

ROOT=Path(__file__).resolve().parents[1]
F='bbf084c323af0e5dbfc00e743b84e25b6fcd1b1e'
def pinned_bytes(name):
    path=ROOT/name
    return path.read_bytes() if path.is_file() else subprocess.check_output(['git','show',F+':'+name],cwd=ROOT)
def span(a,b): return {'start':a,'end':b,'type':'unsupported_addition'}
def test_source_and_w8_pinned_arithmetic():
    raw=pinned_bytes('docs/reports/v7-evidence/p1a3-ac-saved-evidence.json')
    assert len(raw)==96061 and hashlib.sha256(raw).hexdigest()=='974e43fe8063fd9640b9de11ea042d05a83aef9656c3c3bc81f982dc1ea5b5ea'
    m=json.loads(raw)['measurements']; expected=[(10,21,25,17,14,15,64,14),(12,12,39,16,8,31,55,8),(12,19,29,16,15,19,60,15),(14,14,34,20,8,25,57,8),(20,20,18,25,15,11,60,15)]
    rows=[]; tf=tn=0
    for fold,e in zip(m['C_fold_arm_aggregates'],expected):
        a=next(x for x in fold['arms'] if x['arm']=='W8');c=a['counts'];p=a['pair_existence']
        z=tuple(c[k] for k in ('TP','FP','FN'))+tuple(p[k] for k in ('TP','FP','FN','TN'))+(a['clean_FP_spans'],)
        assert z==e; rows.append(z); tf+=c['tFP'];tn+=c['tTN']
        assert all(a['predicted_span_histogram'][k]==0 for k in ('2','3','4','5_9','10_plus'))
    assert tuple(map(sum,zip(*rows)))==(68,86,145,94,60,101,296,60)
    assert 94+101==195 and 60+296==356 and 195+356==551
    assert 94+60+101+296==551
    assert sum(f['gold_spans'] for f in m['C_fold_arm_aggregates'])==213
    assert s.micro((68,86,145))==0.37057220708446864 and tf/(tf+tn)==0.32083333333333336
    assert s.micro((68,26,145))==0.44299674267100975
    a=m['A_fold_occurrence_summary']; assert [a[k] for k in ('unique_pairs','unique_candidates','unique_gold_spans','unique_exact_gold','unique_representable_gold','unique_unrepresentable_gold')]==[551,10085,213,201,210,3]

@pytest.mark.parametrize('fp,tp',[(86,100),(60,91),(40,85),(26,80)])
def test_required_tp_table(fp,tp):
    assert tp==math.ceil((213+fp)/3) and s.micro((tp,fp,213-tp))>=.5
    assert s.micro((tp-1,fp,214-tp))<.5

def test_iou_inclusive_and_boundary():
    assert s.iou((0,9),(5,9))==.5==contractual_iou(0,9,5,9)
    assert s.greedy_match([(5,9)],[(0,9)])==(1,0,0)

def test_greedy_order_not_maximum():
    gold=[(0,9),(0,4)]; a=(0,9);b=(5,9)
    assert s.greedy_match([a,b],gold)==(1,1,1)
    assert s.greedy_match([b,a],gold)==(2,0,0)
    assert match_spans([span(*a),span(*b)],[span(*x) for x in gold])[0]==1
    assert match_spans([span(*b),span(*a)],[span(*x) for x in gold])[0]==2

def test_gold_index_tie_and_duplicate():
    gold=[span(0,9),span(0,9)]; assert match_spans([span(0,9)],gold)[1]=={0}
    assert s.greedy_match([(0,9),(0,9)],[(0,9)])==(1,1,0)

def test_native_probability_order_and_postprocess_sort_merge():
    answer='one two three four five'
    native={'coordinates':[(0,2),(8,12)],'probabilities':[.6,.9]}
    decoded=decode_policy(answer,native,{'threshold':.1,'decoder':CONFIGS[4]})
    assert [x['start'] for x in decoded]==[8,0]
    config={'pooling':'word_mean','min_span_tokens':1,'merge_gap_tokens':0,'merge_scope':'sentence','boundary_scope':'none','max_span_tokens':32}
    result=postprocess_spans(answer,decoded,config)
    assert [x['start'] for x in result]==[0,8]
    merged=postprocess_spans(answer,[span(0,6),span(4,8)],config)
    assert len(merged)==1
    native2={'coordinates':[(0,2)],'probabilities':[.9]}
    assert decode_policy(answer,native2,{'threshold':.1,'decoder':{'max_spans':3,'nms_iou':.1,'min_span_tokens':2}})==[]

def test_stop_probability_clean_loss_and_distribution():
    assert s.list_probability([],0,())==1.
    assert s.list_probability([2],0,()) < s.list_probability([-2],0,())
    c=[((0,1),1,.5)]
    assert s.objective([(c,[2.],0.,[],())])>s.objective([(c,[-2.],0.,[],())])
    assert sum(s.distribution([.2,.3,.4],0).values())==pytest.approx(1)

@pytest.mark.parametrize('n',[2,3])
def test_multigold_oracle(n):
    c=[((10*i,10*i+4),1,1-i*.1) for i in range(n)]
    gold=[x[0] for x in c]
    assert len(s.oracle(c,gold))==n and s.greedy_match(s.postprocess([(x[0],1) for x in c]),gold)==(n,0,0)

def test_absent_and_nonexact_gold():
    assert s.oracle([((0,4),1,.5)],[(20,24)])==()
    assert s.greedy_match([(0,4)],[(0,9)])==(1,0,0)
    assert s.iou((0,4),(0,9))!=1

def test_permutation_invariant_shortlist_and_ties():
    c=[((10,12),1,.5),((0,2),1,.5),((0,2),1,.5)]
    assert s.shortlist(c)==s.shortlist(list(reversed(c)))
    assert s.oracle(c,[(0,2),(10,12)])==s.oracle(list(reversed(c)),[(0,2),(10,12)])

def test_micro_not_mean_pair_f1():
    assert s.micro((1,1,2))==.4 and (s.micro((1,0,0))+s.micro((0,1,2)))/2==.5

def test_decoder_stop_and_cap():
    c=[((10*i,10*i+1),1,1-i*.01) for i in range(4)]
    assert s.decode(c,[-1]*4,0,[],0.)==()
    assert len(s.decode(c,[4,3,2,1],0,[],0.))==3
    with pytest.raises(ValueError):s.decode(c,[1]*4,0,[],.3)

def test_decoder_controlled_order_and_token_union():
    c=[((0,9),1,1),((5,9),1,.9)]
    # NMS is applied, so use greedy directly to demonstrate order effects;
    # ordered choice with disjoint spans retains ranked order.
    d=[((0,2),1,1),((10,12),1,.9)]
    assert s.decode(d,[2,3],0,[],0.)==((10,12),(0,2))
    assert s.token_fp_proxy([(0,9),(5,14)],[.5,.5],[(6,7)])==.25
    candidates=[((0,4),1,1),((4,9),1,.9)]; gold=[(0,8),(1,7)]
    output=s.decode(candidates,[2,3],0,[],0.)
    assert output==((4,9),(0,4)) and s.greedy_match(output,gold)==(2,0,0)
    assert s.greedy_match(list(reversed(output)),gold)==(1,1,1)

def test_objective_finite_difference():
    c=[((0,1),1,.7),((10,11),1,.6)]; gold=[(0,1)]; target=(0,)
    def f(z):return s.objective([(c,[z,.1],0.,gold,target)])
    h=1e-5; derivative=(f(.2+h)-f(.2-h))/(2*h)
    assert math.isfinite(derivative) and derivative<0

def test_public_and_split_canaries():
    valid={'schema':'p1b-structured-set-aggregate-v1','counts':{'TP':1,'FP':0,'FN':2},'fit_authorized':False,'full_STOP':True}
    manifest={'A':{'a'*64},'C':{'c'*64},'T':{'f'*64}}
    assert s.validate_public(valid) and s.check_split('C','C',['c'*64],manifest)
    for expected,actual,rows in [('C','C',['f'*64]),('A','A',['c'*64]),('C','T',['f'*64])]:
        with pytest.raises(ValueError):s.check_split(expected,actual,rows,manifest)
    for extra in ({'pair_id':'AUTHORED'}, {'text':'AUTHORED'}, {'rows':[1,2]}):
        with pytest.raises(ValueError):s.validate_public({**valid,**extra})
    with pytest.raises(ValueError):s.validate_public({**valid,'counts':{'TP':[1],'FP':0,'FN':2}})


def test_machine_readable_design_pins_and_authorizations():
    p=ROOT/'docs/reports/v7-evidence/p1b-structured-set-design.json'
    v=json.loads(p.read_bytes())
    for k in ('fit_authorized','VAL_authorized','held_authorized','FULL5_authorized'): assert v[k] is False
    assert v['full_STOP'] is True and v['ceiling']['simultaneous_contractual_ceiling'] is None
    assert v['facts']['total_pairs']==551
    for name,digest in v['source_sha256'].items():
        assert hashlib.sha256(pinned_bytes(name)).hexdigest()==digest
    assert len(v['members'])==19 and v['public_export']['max_raw_bytes']==98304

def test_nested_and_duplicate_candidates():
    assert s.postprocess([((0,9),1),((2,5),1)])==((0,9),)
    assert s.greedy_match([(0,9),(0,9)],[(0,9),(20,29)])==(1,1,1)

def test_clean_fp_fn_and_wrong_localization():
    assert s.greedy_match([],[])==(0,0,0)
    assert s.greedy_match([(0,2)],[])==(0,1,0)
    assert s.greedy_match([],[(10,12)])==(0,0,1)
    assert s.greedy_match([(0,2)],[(10,12)])==(0,1,1)
    assert s.micro((10,0,1))>s.micro((10,1,1))


@pytest.mark.parametrize('parts',[1,2,3])
def test_postpublication_synthetic_pipeline_keeps_genuine_evidence(monkeypatch,tmp_path,parts):
    """Run unchanged legacy body; replace only its obsolete last assertion.

    Its final assert is expected to fail with published MD. Check that exact
    line, then enforce stronger no-write and byte identity invariants. In an R3
    tree, the F publication is staged only in a private temporary fixture.
    """
    import builtins, io, linecache, os, socket
    import test_v7_ac_saved_evidence as legacy
    paths=('docs/reports/p1a3-ac-saved-evidence.md',
           'docs/reports/v7-evidence/p1a3-ac-saved-evidence.json')
    expected=('9e897a6576e915741f307755a455d8599c8b802eefe5d024213d42b97428add1',
              '974e43fe8063fd9640b9de11ea042d05a83aef9656c3c3bc81f982dc1ea5b5ea')
    genuine=[pinned_bytes(name) for name in paths]
    assert [hashlib.sha256(x).hexdigest() for x in genuine]==list(expected)
    if all((ROOT/name).exists() for name in paths):
        publication_root=ROOT
    else:
        publication_root=tmp_path/'F-fixture'
        for name,data in zip(paths,genuine):
            target=publication_root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    protected={(publication_root/name).resolve() for name in paths}
    real_open=os.open;real_builtin=builtins.open;real_io=io.open
    real_unlink=os.unlink;real_remove=os.remove;real_rename=os.rename;real_replace=os.replace
    def is_protected(path):
        return isinstance(path,(str,bytes,os.PathLike)) and Path(os.fsdecode(path)).resolve() in protected
    def checked_open(path,flags,*a,**kw):
        assert not (is_protected(path) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        return real_open(path,flags,*a,**kw)
    def checked_builtin(path,mode='r',*a,**kw):
        assert not (is_protected(path) and any(c in mode for c in 'wax+'))
        return real_builtin(path,mode,*a,**kw)
    def checked_io(path,mode='r',*a,**kw):
        assert not (is_protected(path) and any(c in mode for c in 'wax+'))
        return real_io(path,mode,*a,**kw)
    def checked_unlink(path,*a,**kw):
        assert not is_protected(path);return real_unlink(path,*a,**kw)
    def checked_remove(path,*a,**kw):
        assert not is_protected(path);return real_remove(path,*a,**kw)
    def checked_rename(src,dst,*a,**kw):
        assert not is_protected(src) and not is_protected(dst);return real_rename(src,dst,*a,**kw)
    def checked_replace(src,dst,*a,**kw):
        assert not is_protected(src) and not is_protected(dst);return real_replace(src,dst,*a,**kw)
    def deny_network(*a,**kw):raise AssertionError('synthetic pipeline attempted network')
    monkeypatch.setattr(os,'open',checked_open);monkeypatch.setattr(builtins,'open',checked_builtin)
    monkeypatch.setattr(io,'open',checked_io);monkeypatch.setattr(os,'unlink',checked_unlink)
    monkeypatch.setattr(os,'remove',checked_remove);monkeypatch.setattr(os,'rename',checked_rename)
    monkeypatch.setattr(os,'replace',checked_replace);monkeypatch.setattr(socket,'socket',deny_network)
    monkeypatch.setattr(legacy.ac,'ROOT',publication_root)
    with pytest.raises(AssertionError) as error:
        legacy.test_p1a3_r3_full_authored_guard_collect_publish_reconstruct_rehearsal(monkeypatch,tmp_path,parts)
    tb=error.value.__traceback__
    while tb.tb_next is not None:tb=tb.tb_next
    assert tb.tb_frame.f_code.co_name=='test_p1a3_r3_full_authored_guard_collect_publish_reconstruct_rehearsal'
    assert "assert not (ac.ROOT/'docs/reports/p1a3-ac-saved-evidence.md').exists()" in linecache.getline(tb.tb_frame.f_code.co_filename,tb.tb_lineno)
    assert [(publication_root/name).read_bytes() for name in paths]==genuine
    synthetic_json=(tmp_path/'authored-public'/legacy.ac.JSON_NAME).read_bytes()
    synthetic_md=(tmp_path/'authored-public'/legacy.ac.MD_NAME).read_bytes()
    assert synthetic_json!=genuine[1] and synthetic_md!=genuine[0]
    assert not (tmp_path/'authored-private'/'download').exists()
