"""Synthetic-only MX65 controller tests. No product import and no persisted generated strings."""
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace
import io
import json
import platform
import sys
import zipfile


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import mix65 as m
import run65 as runner
from reference65 import arithmetic_reference, REGISTRATION, sha, verify_local


def phantom(answer,document,*,backend):
    # Substitute for testing the adapter, never a product score.
    assert backend=='compact' and type(answer) is str and type(document) is str
    import re
    import unicodedata
    def units(s):
        return [' '.join(unicodedata.normalize('NFKC',item.group()).casefold().split())
                for item in re.finditer(r'[^.!?\n]+[.!?]?',s) if item.group().strip()]
    origin=set(units(document))
    reply=units(answer)
    value=sum(q not in origin for q in reply)/len(reply)
    return dict(ai_share=round(value,4),meta=dict(ai_share_raw=value,
                ai_share_estimator='lexical',ai_share_definition='noncopy_sentence_fraction',
                ai_share_validation_accepted=True,ai_share_calibrated=True,ai_authorship_verified=False,
                ai_share_signal_schema='sentence-copy-novelty-v1',backend=backend,
                answer_len=len(answer),doc_len=len(document)))


def fail(label, fn, *args, **kw):
    try:
        fn(*args,**kw)
    except m.CheckFailure as exc:
        assert str(exc)==label
        return 1
    raise AssertionError('accepted invalid specification')


def compare_ref(ref, prepared):
    obs,source=prepared
    roles=m.fictional_sources()
    docs=lambda r:{r['document_text']}
    keys=lambda r:(r['document_text'],r['model_output'])
    keyer=SimpleNamespace(document_keys=docs,pair_key=keys)
    def calibration(answer,document):
        r=phantom(answer,document,backend='compact')
        return r['ai_share'],r['meta']
    substitute=SimpleNamespace(estimate=calibration)
    assert source['separation']==ref.separation(roles,keyer)
    compared=0
    for role,pool in roles.items():
        with redirect_stdout(io.StringIO()):
            expected=ref.mixtures(pool,role)
        assert list(m.mixtures(pool,role))==expected==list(m.mixtures(list(reversed(pool)),role))
        for index,(old,row) in enumerate(zip(expected,obs[role],strict=True)):
            answer='\n'.join(q['text'] for q in old['components'])
            target=F(old['n_response'],old['n_response']+old['n_document'])
            assert ref.observe(role,index//5,target,answer,old['document'],substitute)==row
            compared+=1
        assert m.repetition(obs[role])==ref.repetitions(obs[role])
    assert compared==90
    assert ref.leaveouts(obs['train'])==source['calibration_observations']
    count=0
    measured={k:[] for k in obs}
    for role,rows in obs.items():
        for r in rows:
            assert m.units(r['answer'])==ref.units(r['answer'])
            assert m.units(r['document'])==ref.units(r['document'])
            response=phantom(r['answer'],r['document'],backend='compact')
            flags=ref.output(response,r['answer'],r['document'])
            # A synthetic positive integer satisfies the old checker's timing
            # schema only. No product, benchmark or timer is used here.
            ref.check_one(r,dict(flags,verify_ns=1))
            measured[role].append(m.check_public(r,response))
            count+=1
    assert count==330
    assert m.assess(measured)==ref.assess(measured,{},False)
    return m.assess(measured)


def verify_protocol(prepared, expected):
    observed=Counter()
    def stub(answer,document,*,backend):
        observed['calls']+=1
        return phantom(answer,document,backend=backend)
    result=m.measure(stub,prepared)
    assert result['metrics']==expected and result['official_m8'] is False
    assert result['calls']==observed['calls']==330
    assert result['diagnostic_max_and_loo'] and result['diagnostic_group']
    assert expected['protocol_passed'] is None and expected['all_ci_gates'] is None
    assert expected['authorship_verified'] is False and expected['confusion_matrix'] is None
    assert expected['limit']=='3/20'
    proof=result['source']['calibration_observations']
    assert proof['distinct_subsets']==73 and proof['complete']['n']==60
    assert len(proof['single'])==60 and len(proof['groups'])==12
    for item in [proof['complete'],*proof['single'],*proof['groups']]:
        assert F(item['determinant'])>0 and item['SSE']==item['sum_residuals']==item['sum_x_residuals']=='0'
    for name,panel in expected['mechanical'].items():
        assert set(panel['steps'])==set(map(str,m.GRID))
        assert panel['total']['n']==(30 if name=='validation' else 60)
        assert all(s['n']==(6 if name=='validation' else 12) for s in panel['steps'].values())
        if name=='validation':
            assert F(panel['total']['max_error'])==F(833,10000)
            assert F(panel['total']['max_signal_error'])==F(1,12)
        else:
            assert panel['total']['max_error']=='0' and panel['total']['above']==0
    assert expected['mechanical'][m.NAMES[1]]==expected['mechanical'][m.NAMES[2]]
    for name,panel in expected['synthetic_only'].items():
        assert panel['groups']==12 and panel['total']['n']==60
        assert panel['constant_groups']==(12 if name=='quotation' else 0)
        assert panel['mean_end_delta']=={'quotation':'0','reverse':'-1'}.get(name,'1')
        assert panel['total']['max_error']==('1' if name in ('quotation','reverse') else '0')
    assert expected['synthetic_collisions']==dict(distinct_inputs=120,conflicting_input_classes=48,
            records_in_conflict=156,necessary_max_error_at_least='1/2')
    encoded=runner.encode(result)
    assert all(r[k].encode('utf8') not in encoded for group in prepared[0].values() for r in group
               for k in ('answer','document'))
    return sha(encoded)


def verify_inputs(prepared):
    denied=0
    roles=m.fictional_sources()
    train,second=roles.values()
    keys=dict(document_keys=lambda r:{r['document_text']},pair_key=lambda r:(r['document_text'],r['model_output']))
    denied+=fail('explicit_caller_required',m.from_authorized_lists,train,second,**keys)
    rows,rec=m.from_authorized_lists(train,second,**keys,authorized=True)
    assert rows==prepared[0] and rec==dict(prepared[1],protocol_source='caller-rows-unverified')
    denied+=fail('overlapping_sources',m.from_authorized_lists,train,
                 [dict(second[0],pair_id=train[0]['pair_id']),*second[1:]],**keys,authorized=True)
    denied+=fail('overlapping_sources',m.from_authorized_lists,train,
                 [dict(second[0],document_text=train[0]['document_text']),*second[1:]],**keys,authorized=True)
    denied+=fail('duplicate_source_id',m.from_authorized_lists,
                 [train[0],train[0],*train[2:]],second,**keys,authorized=True)
    denied+=fail('source_split',m.from_authorized_lists,train,
                 [dict(second[0],split='train'),*second[1:]],**keys,authorized=True)
    denied+=fail('insufficient_candidates',list,m.mixtures([dict(x,model_output='?') for x in train],'train'))
    denied+=fail('zero_signal_variance',m.identity,[rows['train'][0]]*3)
    corrupt=list(rows['train'])
    corrupt[0]=dict(corrupt[0],raw=F(1,1000))
    denied+=fail('nonidentity_leaveout',m.leaveouts,corrupt)
    row=rows['train'][0]
    valid=phantom(row['answer'],row['document'],backend='compact')
    denied+=fail('signal_range',m.check_public,row,dict(valid,ai_share=True))
    denied+=fail('signal_range',m.check_public,row,dict(valid,ai_share=float('nan')))
    denied+=fail('signal_disagreement',m.check_public,row,dict(valid,ai_share=0.2))
    for field, tag in (('ai_share_validation_accepted','accepted'),('ai_share_calibrated','calibrated'),
                       ('ai_authorship_verified','non_authorship'),('ai_share_estimator','lexical'),
                       ('ai_share_signal_schema','schema'),('ai_share_definition','unit'),
                       ('backend','backend'),('answer_len','lengths')):
        meta=dict(valid['meta'])
        del meta[field]
        denied+=fail('metadata_'+tag,m.check_public,row,dict(valid,meta=meta))
    denied+=fail('non_deterministic_estimate',m.collisions,[dict(row,estimate=F(x)) for x in (0,1)])
    return denied


def verify_boundary(ref):
    # The old rule checks the maximum on exact and floating-point scales.
    for q,h in ((F(0),0.15),(F(1,4),0.4),(F(0),0.1501),(F(1),0.85)):
        raw=F(str(h))
        rows=[dict(estimate=raw,raw=raw,number=h,target=q,total=1,new=0)]
        stats=m.summarize(rows)
        assert stats==ref.summarize(rows)
        assert stats['within']==(abs(raw-q)<=F(3,20) and abs(h-float(q))<=.15)
    assert m.units('  Йо\u0301та\u00a0\u202fXＡ.  \nРегИстр?')==ref.units('  Йо\u0301та\u00a0\u202fXＡ.  \nРегИстр?')
    assert m.candidates('а'*39+'.\n'+'б'*219+'!')==['а'*39+'.','б'*219+'!']
    assert not m.candidates('а'*38+'.\n'+'я'*220+'!')


def verify_empty_containers():
    # Archive parsing only. Every byte is created here. No executable source,
    # unpacking, application import, filesystem archive or product call.
    names=('spanver/__init__.py','spanver/product.py','spanver/share_calibration.json','spanver/share_calibration.py')
    body={k:b'' for k in names}
    def packed(entries, prefix=''):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w') as z:
            for path,value in entries.items():
                z.writestr(prefix+path,value)
        return buffer.getvalue()
    manifest=''.join(sha(v)+'  '+k+'\n' for k,v in body.items()).encode('ascii')
    good=dict(body,**{'SHA256SUMS.txt':manifest})
    for prefix in ('','fictional/'):
        data=packed(good,prefix)
        assert runner.contents(data,sha(data))==good
    plain=packed(body)
    assert runner.contents(plain,sha(plain))==body
    denied=fail('package_hash',runner.contents,data,'a'*64)
    for name,tag in [('../outside','zip_path'),('spanver/../outside','zip_path'),
                     ('spanver/a\\b','zip_member'),('spanver/CON','zip_path'),
                     ('other/item.md','unexpected_zip_file'),('spanver/PRODUCT.py','duplicate_lower')]:
        if '\\' in name:
            info=zipfile.ZipInfo(name)
            assert info.orig_filename==name
            denied+=fail(tag,runner.safe_member,info)
            continue
        blob=packed(dict(body,**{name:b''}))
        denied+=fail(tag,runner.contents,blob,sha(blob))
    broken=packed(dict(body,**{'SHA256SUMS.txt':b''}))
    denied+=fail('manifest_mismatch',runner.contents,broken,sha(broken))
    return denied


def main():
    assert platform.python_version() in ('3.10.11','3.12.14') and __debug__
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert HERE==Path.cwd() and HERE.drive.upper()=='F:'
    verify_local()
    ref=arithmetic_reference()
    prepared=m.fictional()
    expected=compare_ref(ref,prepared)
    signature=verify_protocol(prepared,expected)
    denied=verify_inputs(prepared)
    verify_boundary(ref)
    denied+=verify_empty_containers()
    assert not any(name=='spanver' or name.startswith('spanver.') for name in sys.modules)
    return dict(result='pass',purpose='controller self-tests only',official_m8=False,product_calls=0,
                python=platform.python_version(),registration=sha(REGISTRATION.read_bytes()),
                reference_mixtures=90,reference_observations=330,reference_estimator='synthetic stub',
                withheld_sets=72,complete_plus_exclusions=73,negative_checks=denied,
                same_reference_statistics=True,archive_from_filesystem=False,
                synthetic_result_sha256=signature,fictional_sources_only=True)


if __name__=='__main__':
    try:
        report=main()
    except Exception as e:
        tb=e.__traceback__
        trace=[]
        while tb:
            trace.append((tb.tb_frame.f_code.co_name,tb.tb_lineno))
            tb=tb.tb_next
        print(json.dumps(dict(result='failed',type=type(e).__name__,trace=trace)))
        sys.exit(1)
    print(json.dumps(report,sort_keys=True,separators=(',',':')))
