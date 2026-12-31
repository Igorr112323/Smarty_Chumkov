"""Restore exact optional-backend resources to new V packages. Existing archives and logs remain unchanged."""
from pathlib import Path
import json,sys,zipfile,io
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import *
from budget128 import task_limits
import speed64 as v
import universalexe64 as exe
import fusion64
ART=HOME/'speed-restored'
OLD=HOME/'speed-artifacts'
def restore():
    fusion64.require()
    v.check_plan()
    assert not ART.exists()
    record=json.loads(read(OLD/'report.json'))
    source=initial(SOURCE)
    failed=json.loads(read(HOME/'technical-06-speed/complete.json'))
    assert len(failed['errors'])==14
    assert all('multispan decoder component changed: ranker_weights.json' in e['error'] for e in failed['errors'])
    summary={}
    for mode in v.MODES:
        old=OLD/'XS'/mode/'standard'
        before=read(old/PACKED)
        info=json.loads(read(old/'receipt.json'))
        assert info['zip']==record['cases'][mode]['zip']==sha(before)
        with zipfile.ZipFile(io.BytesIO(before)) as z:
            files={n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.txt'}
        previous={}
        for n in v.TRIM:
            assert v.codec64.exact_json(json.loads(files[n]))==v.codec64.exact_json(json.loads(source[n]))
            previous[n]=dict(before=sha(files[n]),actual=sha(source[n]))
            files[n]=source[n]
        assert sha(files[v.TRIM[0]])==json.loads(files['spanver/multispan_config.json'])['ranker_sha256']
        assert files['README.txt'].count(v.NOTICE)==1
        files['README.txt']=files['README.txt'].replace(v.NOTICE,b'')
        archive1,contents=archive(files)
        archive2,again=archive(files)
        assert archive1==archive2 and contents==again
        assert all(files['spanver/'+n]==source['spanver/'+n] for n in RESOURCES)
        info['legacy_json']={n:dict(source=sha(files[n]),target=sha(files[n])) for n in v.TRIM}
        info.update(manifest=sha(contents['SHA256SUMS.txt']),count=len(contents),expanded=sum(map(len,contents.values())),
              correction=fusion64.NOTE,restore_program=shafile(Path(__file__).resolve()),restored=previous,
              prior_zip=info['zip'],zip=sha(archive1),zip_bytes=len(archive1),zip_pass=len(archive1)<=CAP,
              attempts=[dict(bytes=len(archive1),omitted=['splits.json'],bytecode=info['bytecode'])])
        destination=ART/'XS'/mode
        emit(destination/'standard',archive1,info)
        exe.validate(destination/'standard',info['zip'])
        if mode in ('V2','V3'):
            for n,b in files.items():
                if not n.endswith('.pyc'):write(destination/'portable/app'/n,b)
        summary[mode]={k:info[k] for k in ('zip','zip_pass','zip_bytes','prior_zip','correction')}
        print('Preserved code',mode,info['zip_bytes'],info['zip_pass'],flush=True)
    write(ART/'report.json',receipt(dict(plan=v.e2.PLAN,cases=summary,corrected=fusion64.NOTE)))
if __name__=='__main__':
    cap=task_limits()
    restore()
    print('Done',cap())
