"""Size-only verification on technical XN builds, with both PEP 552 caches."""
from pathlib import Path
import sys,io,json,zipfile,datetime,functools
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from budget128 import task_limits
import xnpack64 as u
from bundle64 import read,write,shafile,sha,receipt,archive,STAMP,CAP,PACKED
ROOT=HOME/'xn-artifacts'
REPORT=HOME/'technical-17-dual'
CODES=(zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED,zipfile.ZIP_BZIP2,zipfile.ZIP_LZMA)
METHODS=dict(zip(CODES,('STORE','DEFLATE','BZIP2','LZMA')))
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def zipped(content,methods):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for n,raw in sorted(content.items()):
            info=zipfile.ZipInfo(n,STAMP)
            info.compress_type=methods[n]
            info.external_attr=0o100644<<16
            info.create_system=3
            z.writestr(info,raw,compresslevel=9)
    b=out.getvalue()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert sorted(content)==z.namelist() and not z.testzip()
        assert all(z.read(k)==v for k,v in content.items())
        size={i.filename:i.compress_size for i in z.infolist()}
    return b,size
@functools.lru_cache(maxsize=200)
def sizes(raw):
    return {m:zipped({'x':raw},{'x':m})[1]['x'] for m in CODES}
def optimize(content):
    rows={n:sizes(raw) for n,raw in content.items()}
    selected={n:min(r,key=r.get) for n,r in rows.items()}
    best,detail=zipped(content,selected)
    assert all(detail[k]==min(row.values()) for k,row in rows.items())
    standard={n:min(r.keys() & {0,8},key=r.get) for n,r in rows.items()}
    compatible,z=zipped(content,standard)
    return dict(rows={n:{METHODS[k]:s for k,s in r.items()} for n,r in rows.items()},
        standard=dict(zip=sha(compatible),bytes=len(compatible),passes=len(compatible)<=CAP,methods={n:METHODS[m] for n,m in standard.items()}),
        independent=dict(zip=sha(best),bytes=len(best),passes=len(best)<=CAP,methods={n:METHODS[m] for n,m in selected.items()}))
def main():
    cap=task_limits()
    u.check(); u.check_plan()
    assert not REPORT.exists()
    previous=json.loads(read(ROOT/'report.json'))
    assert previous['plan']==u.xm.PLAN
    write(REPORT/'registration.json',receipt(dict(utc=now(),plan=previous['plan'],cap=cap(),
            script=shafile(Path(__file__).resolve()),source=shafile(ROOT/'report.json'),engines=METHODS)))
    answer={}
    for mode in ('W0','W1','W2','W3'):
        work=ROOT/'XN-6229'/mode/'standard'
        meta=json.loads(read(work/'receipt.json'))
        assert shafile(work/PACKED)==meta['zip']==previous['cases'][mode]['zip']
        assert meta['demo'] and meta['identical_rebuild']
        with zipfile.ZipFile(work/PACKED) as z:
            files={n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.txt'}
        original,allfiles=archive(files)
        assert sha(original)==meta['zip']
        caches={n:b for n,b in files.items() if n.endswith('.pyc')}
        code={}
        for k in caches:
            assert k.endswith('.cpython-310.pyc')
            src='spanver/'+Path(k).name.split('.')[0]+'.py'
            code[src]=files[src]
        assert u.bytecode(code,'3.10.11')==caches
        second=u.bytecode(code,'3.12.14')
        assert second==u.bytecode(code,'3.12.14')
        assert len(second)==len(caches) and not (set(second)&set(files))
        if any(n.startswith('spanver/lt/') for n in files):
            graph=u.auditlt64.audit(files)
            before=meta['attempts'][-1]['omitted']
            after=before+list(graph['removed'])
            files={k:v for k,v in files.items() if k not in graph['removed']}
        else:
            graph=meta['training_graph']
            before=after=meta['attempts'][-1]['omitted']
        assert graph['isolated'] and 'spanver/ranker_weights_v26.zlib' in files
        old=u.text_guide(meta['name'],before,['3.10.11'],True)
        new=u.text_guide(meta['name'],after,['3.10.11','3.12.14'],True)
        assert files['README.txt'].startswith(old)
        files['README.txt']=new+files['README.txt'][len(old):]
        files.update(second)
        dual,all_dual=archive(files)
        independent=optimize(all_dual)
        result=dict(source_zip=sha(original),zip_deflate=sha(dual),dual_deflate=len(dual),passed_deflate=len(dual)<=CAP,
          engine='technical only',check=True,compatibility_external=False,graph=graph['graph_sha'],
          contents={n:sha(b) for n,b in all_dual.items()},caches={n:sha(b) for n,b in {**caches,**second}.items()},
          **independent)
        write(REPORT/(mode+'.json'),receipt(result))
        answer[mode]=dict(deflate=len(dual),mixed_compatible=independent['standard']['bytes'],
            mixed_all=independent['independent']['bytes'],raw_cpython312=sum(len(b) for b in second.values()))
        print(mode,answer[mode],flush=True)
    write(REPORT/'complete.json',receipt(dict(utc=now(),technical_only=True,memory=cap(),limit=CAP,sizes=answer)))
    print('Complete',cap())
if __name__=='__main__':main()
