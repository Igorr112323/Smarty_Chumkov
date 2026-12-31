"""A single M7 pass. Read the real cases only under the release lock, report aggregates."""
from qpaths64 import *
from functional62 import m7_counters
import semantic63 as semantic
def pin():
    assert 'SEMANTIC_RESULTS_DIR' not in os.environ
    assert sha(ROOT/'tests/test_semantic_acceptance.py')==semantic.TEST
    assert sha(ROOT/'tools/wave62/functional62.py')==semantic.ORIGINAL_COUNTERS
    return dict(test=semantic.TEST,oracle=semantic.FIXTURE,check=semantic.ORIGINAL_COUNTERS,
      source=sha(Path(__file__)),driver=sha(V/'code/funcworker63.py'),loader=sha(V/'code/semantic63.py'))
def invented():
    cases=[]
    for i,(a,d,z) in enumerate([
          ('Первые яблони цветут весной.','Первые яблони цветут весной.',0),
          ('Весной расцветают яблони.','Яблони распускаются весной.',0),
          ('Кладовщик принял 37 рулонов ткани.','Кладовщик принял 15 рулонов ткани.',1),
          ('Участвовать в соревновании запрещено.','Участвовать в соревновании разрешается.',1)]):
        cases.append(dict(id=i,name='rehearsal-'+str(i),answer=a,document=d,
          oracle_spans=[dict(start=0,end=len(a)-1,type='number' if i==2 else 'contradiction')] if z else []))
    return jbytes(dict(protocol_version='1.0.0',cases=cases))
def measure(raw,folder,tag,work,n,clean,mode):
    mod=semantic.load(work,raw)
    assert len(mod.CASES)==n
    rows=[dict(model_output=r['answer'],document_text=r['document'],spans=r['oracle_spans'],pair_id=str(i))
      for i,r in enumerate(mod.CASES)]
    assert sum(not row['spans'] for row in rows)==clean
    run=run_process(folder,tag,'semantic',run_rows(rows))
    assert run['count']==n and run['version']=='0.4.1' and run['python']=='3.10.11'
    given=run['records']
    stats=m7_counters(mod,given,rows)
    report,mat=counters(rows,given,tag)
    audit.verify_levels(stats['metrics'],report['total'])
    sums=stats['counts']
    assert sums['rows']==sums['passed']+sums['failed']==n and sums['clean']==clean
    assert sums['passed']<=min(sums['schema'],sums['semantic'])
    report.update(summary=sums,positives=n-clean,positive_pass=sums['passed']-sums['clean_pass'],
              target=n,missing=n-sums['passed'],passed=sums['passed']==n,
              mode=mode,version=run['version'],python=run['python'])
    return report
def actual(file,h):
    cfg=qualified(file,h)
    item=cfg['products'][0]
    flags=dict(pins=pin(),release=h,product=item['name'],zip=item['zip_sha256'])
    dir=D/'m7'
    start=begin_once(dir/'start.json',flags)
    p=Path(os.environ['COPYFROM63'])/'work/repo/tests/fixtures/semantic_acceptance.json'
    assert p.resolve(strict=True)==p and p.is_file() and not p.is_symlink()
    raw=p.read_bytes()
    assert H(raw)==semantic.FIXTURE
    result=measure(raw,D/item['folder'],item['name'],dir/'original',32,8,'original-M7')
    dest=dir/'result.json'
    lock(dest,dict(utc=now(),start=start,result=result,**flags))
    print('M7 original',result['summary'],result['total'],sha(dest),flush=True)
if __name__=='__main__':
    assert len(sys.argv)==4 and sys.argv[1]=='confirm' and __debug__
    actual(Path(sys.argv[2]),sys.argv[3])
