"""Preregistered one-pass M7, original predicate and aggregate statistics only."""
from ops63 import *
from functional62 import m7_counters
import importlib.util
import recount63
import pytest
TEST='03dee2fe2a8cdb77d4586b7a01a454def4f0cab378561b3306a9ddda43cb574a'
FIXTURE='d1609096e8d5cc03b9073f114dd6ba0e50ba35d7a14a91de17011f0c2be6f32e'
ORIGINAL_COUNTERS='414bbd2a158d2fa7c7b29fc1ba26d7a60f46f3ba7f5483a5219b4d2267d74fe9'
PREDICATE=ROOT/'tests/test_semantic_acceptance.py'
REFERENCE=BASELINE/'evidence/functional.json'
START=FUNCTION/'m7.begin.json'
FINISH=FUNCTION/'m7.json'
def pin():
    previous=read(REFERENCE)
    assert sha(ROOT/'tools/wave62/functional62.py')==ORIGINAL_COUNTERS
    assert sha(PREDICATE)==TEST==previous['test_sha'] and FIXTURE==previous['fixture_sha']
    assert not os.environ.get('SEMANTIC_RESULTS_DIR')
    assert __debug__
    return dict(reference=sha(REFERENCE),test=TEST,fixture=FIXTURE,checker=ORIGINAL_COUNTERS,pytest=pytest.__version__,
         evaluator=sha(ROOT/'spanver/evaluate.py'),metrics=sha(ROOT/'tools/rule39.py'),independent=sha(CODE/'recount63.py'))
def load(directory,raw):
    t=directory/'tests'
    fixture=t/'fixtures/semantic_acceptance.json'
    script=t/'test_semantic_acceptance.py'
    fixture.parent.mkdir(parents=True,exist_ok=False)
    with fixture.open('xb') as f:f.write(raw)
    with script.open('xb') as f:f.write(PREDICATE.read_bytes())
    assert sha(script)==TEST and fixture.read_bytes()==raw
    spec=importlib.util.spec_from_file_location('check_original_m7',script)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
def check(module,folder,name,n):
    assert len(module.CASES)==n
    rows=[dict(model_output=c['answer'],document_text=c['document'],spans=c['oracle_spans'],
               pair_id=str(i)) for i,c in enumerate(module.CASES)]
    r=run_process(folder,name,'semantic',run_rows(rows))
    assert r['python']=='3.10.11' and r['count']==n and r['version']=='0.4.0'
    result=m7_counters(module,r['records'],rows)
    summary=result['counts']
    assert summary['passed']+summary['failed']==summary['rows']==n
    a=result['metrics']
    coords=[x['spans'] for x in r['records']]
    v=recount63.total(recount63.matrix(rows,coords))
    recount63.verify_levels(a,v)
    types,total=recount63.type_correct(rows,coords)
    assert types==a['type_correct'] and total==a['span_strict']['tp']
    assert a['n_pairs']==n
    result.update(positive=n-summary['clean'],positive_pass=summary['passed']-summary['clean_pass'],
     strict_type_correct=types,strict_matched=total,counters=list(v),all_pass=(summary['passed']==n),
     worker_version=r['python'],application=r['version'])
    return result
def synthetic():
    import tempfile
    from compat63 import catalog
    pin()
    it=catalog('AG')[0]
    a='Сегодня записано шестнадцать сообщений.'
    d='Три проводника прошли подготовку.'
    sample=[dict(id=i,name='dry'+str(i),document=d,answer=(d if i==0 else a),
                 oracle_spans=([] if i!=2 else [dict(start=0,end=len(a)-1,type='number')])) for i in range(3)]
    with tempfile.TemporaryDirectory(dir=OP,prefix='m7-procedure-') as tmp:
        module=load(Path(tmp),jbytes(dict(protocol_version='1.0.0',cases=sample)))
        outcome=check(module,unpacked(it),it['name'],3)
    assert outcome['counts']['rows']==3
    print('Original assertion and independent counters on three artificial pairs OK. No M7 fixture accessed.')
def actual():
    proof,info,z,folder=identity('semantic63')
    proof.update(pin())
    if FINISH.exists():
        result=read(FINISH)
        assert result['start']==sha(START) and read(START)['runtime']==proof['runtime']
        print('Existing M7:',result['counts'])
        return
    if START.exists():raise RuntimeError('an earlier M7 start exists, no second attempt')
    assert proof['binary'] and proof['release']==sha(z)
    assert sha(EXE)==proof['binary'] and (OP/'identity.json').is_file()
    path=Path(os.environ['COPYFROM63'])/'work/repo/tests/fixtures/semantic_acceptance.json'
    assert path.is_file()
    recording=new_marker(START,dict(proof,utc=now(),procedure='1.0.0',only_synthetic_m7=True))
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==FIXTURE
    test=load(FUNCTION/'single_semantic',raw)
    result=check(test,folder,info['name'],32)
    obj=lock(FINISH,dict(result,utc=now(),start=recording,test=TEST,fixture=FIXTURE,zip=sha(z),method=info['name'],
       scope='Synthetic M7, all 32, original predicate. Only aggregated scores retained.',contract_approval=False))
    print('M7',info['name'],obj['counts'],'positive_pass',obj['positive_pass'],now(),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['synthetic']:synthetic()
    elif sys.argv[1:]==['once']:
        try:actual()
        except Exception as e:
            import traceback
            locations=[(Path(frame.filename).name,frame.lineno) for frame in traceback.extract_tb(e.__traceback__)]
            raise SystemExit('M7 aborted. No case data released. %s %s'%(type(e).__name__,locations)) from None
    else:raise SystemExit('Choose synthetic or once')
