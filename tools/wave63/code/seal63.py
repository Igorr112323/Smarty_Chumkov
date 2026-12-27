"""Reconcile open training, numerical selection, exported artifacts, and replay checksums."""
from review63 import *
import delivery63 as delivery
import typed63
import zipfile,io,zlib
import auditgrid63
def sealed_item(it,stage):
    s=it['stage']
    assert s==stage
    name=it['name']
    assert name==s+'-'+str(it['index'])
    p=delivery.archive(it)
    raw=p.read_bytes()
    comp=typed63 if s in ('E','PE') else delivery
    comp.verify_bytes(it,raw)
    path=delivery.unpacked(it)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert set(z.namelist())=={f.relative_to(path).as_posix() for f in path.rglob('*') if f.is_file()}
        for n in z.namelist():assert z.read(n)==(path/n).read_bytes()
    trial=delivery.smoke(it)
    t=read(trial)
    assert t['name']==name and t['plan']==plan('preflight') and t['sha256']==it['sha256']
    assert t['worker']==sha(CODE/'technical63.py') and t['code']==sha(Path(comp.__file__))
    assert t['equal']['tokens'] and t['equal']['coord']
    assert [rec['version'] for rec in t['measurements']]==['3.10.11','3.12.14']
    assert all(v['inputs']==12 and max(v['errors'])<1.e-9 and v['name']==name for v in t['measurements'])
    assert it['semantic']==(s not in tuple('ABCDEF'))
    return dict(technical=sha(trial),equal=t['equal'],tests=sum(v['inputs'] for v in t['measurements']),
            tokens=sum(v['tokens'] for v in t['measurements']),tokens5=True)
def export_checks(s):
    d=RUN/s
    p=delivery.index(s)
    index=read(p)
    assert index['stage']==s and index['source']==sha(CODE/'ship63.py')
    lock_=p.parent/'start.json' if s not in delivery.FIRSTBATCH else RUN/'ship/start.json'
    pins=read(lock_)
    if s in delivery.FIRSTBATCH:
        assert pins['locked'][s]==sha(d/'lock.json')
        a=delivery.check_base()
        a['utc']=pins['utc']
        assert jbytes(pins)==jbytes(a)
    else:
        assert pins['frozen']==sha(d/'lock.json') and pins['plan']==plan('package')
        assert pins['full']==sha(d/'full.json') and read(d/'full.json')['repeat']
        assert all(sha(CODE/k)==v for k,v in pins['kernel'].items())
    extra={}
    if s in ('AF','AH','AI'):
        link=p.parent/'linkage.json'
        record=read(link)
        assert record['plan']==plan('constant') and record['sha']==sha(CODE/'constant63.py')
        assert record['old']==sha(CODE/'temporal63.py')
        extra['linkage']=sha(link)
    else:assert not (p.parent/'linkage.json').exists()
    return dict(export=sha(p),build=sha(lock_),**extra)
def compare(s):
    base=delivery.verification(s)
    result=read(base/'status.json')
    assert result['stage']==s and result['mismatches']==0
    assert set(result['versions'])=={'3.10.11','3.12.14'}
    assert result['identical_between_versions']['spans'] and result['identical_between_versions']['calls']
    rd=RUN/s/'results.json'
    metrics=read(rd)['metrics']
    calls=checked=0
    for version,checksum in result['versions'].items():
        p=base/(version+'.json')
        rec=read(p)
        assert sha(p)==checksum and rec['stage']==s and rec['version']==version
        assert rec['packages']==sha(delivery.index(s)) and rec['open_results']==sha(rd)
        assert rec['code']==sha(CODE/'cross63.py') and rec['worker']==sha(CODE/'projector63.py')
        assert not rec['verified']['coordinate_errors']
        mapping=rec['verified']['checked']
        n=0
        for scope,group in metrics.items():
            for key,m in group.items():
                a=mapping[scope+'.'+key]
                assert a['coordinates']==m['coords'] and a['counters']==digest(m)
                assert a['pairs']==551 and a['mismatches']==0 and a['measures_equal']
                n+=1
        assert n==len(mapping) and rec['verified']['rows']==551*n
        checked+=n*551
        calls+=sum(r['calls'] for r in rec['export_runs'])
    assert checked==result['compared']
    return dict(versions=result['versions'],cross=sha(base/'status.json'),identical=result['identical_between_versions'],
                actual_calls=calls,rows=checked,differences=result['mismatches'])
def certify(s,receipt,with_grid=True):
    d=RUN/s
    initial=checksources(s,receipt)
    old=REVIEW/'counts'/(s+'.json')
    rec=read(old)
    assert all(rec[k]==v for k,v in initial.items())
    if not s.startswith('P'):
        assert hashlib.sha256(zlib.decompress((d/'signals.z').read_bytes())).hexdigest()==read(d/'training.json')['signals']
    pins=dict(export_checks(s),**compare(s),independent=sha(old),code=sha(Path(__file__)))
    assert pins['rows']==rec['independently_verified']*2
    candidates=delivery.catalog(s)
    smoke={it['name']:sealed_item(it,s) for it in candidates}
    if with_grid:
        g=REVIEW/'grids'/(s+'.json')
        assert g.exists()
        assert auditgrid63.validate(s)['decision']==initial['checksums']['lock.json']
        complete=lock(REVIEW/'packages'/(s+'.json'),dict(pins,stage=s,utc=now(),grid=sha(g),checks=smoke))
    else:complete=dict(pins,stage=s,checks=smoke)
    print('verified',s,len(candidates),pins['actual_calls'],pins['rows'],all(pins['identical'].values()),now(),flush=True)
    return candidates,complete
def diagnostic():
    from continuity63 import isolation
    rec=isolation()
    for s in bytime():
        if (delivery.verification(s)/'status.json').is_file() and (REVIEW/'counts'/(s+'.json')).is_file():
            items=delivery.catalog(s)
            if all(delivery.smoke(it).exists() for it in items):certify(s,rec,False)
if __name__=='__main__':diagnostic()
