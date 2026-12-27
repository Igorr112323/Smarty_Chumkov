"""Select only five inputs for the historical full fit, after verifying the fixed TRAIN registry."""
import os,sys,json,hashlib,zipfile,re
from pathlib import Path
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C))
from arithmetic63 import W,ROOT,read,sha,store,now,check,envblock
REG='809fe1601ccc573ebcb36e0551f3c58075a3e84295b854147f9734d99a21422d'
def prepare(name):
    assert __debug__ and re.fullmatch('audit[0-9]{2}',name)
    assert sys.version_info[:3]==(3,12,14)
    home=Path(os.environ['LINUX63']).resolve()
    p=W/'publication/jammy'
    assert home.drive==W.drive==Path(os.environ['TEMP']).drive=='F:'
    assert home==W.parents[1]/'resources/linux-matrix'
    assert sha(p/'registration.json')==REG
    m=read(p/'registration.json')
    assert sha(p/'plan.md')==m['plan']
    for key,h in m['checks'].items():assert sha(W/key)==h
    for key,h in m['sources'].items():assert sha(ROOT/key)==h
    for key,h in m['comparison'].items():assert sha(W.parent/'win311-02'/(key+'.json'))==h
    for key,h in m['arithmetic'].items():assert sha(W.parent/'precision63-01'/(key+'.json'))==h
    for key,h in m['tests'].items():assert sha(home/'lab01/smoke01'/key)==h
    assert sha(home/'lab01/environment.json')==m['env'] and sha(home/'files.json')==m['metadata']
    assert sha(ROOT/'.github/workflows/metrics.yml')==m['workflow']
    assert sha(Path(os.environ['W61_ZIP']))==m['baseline']
    assert sha(Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py')==m['aug']
    sys.addaudithook(envblock)
    from continuity63 import isolation
    from tools.training_registry import load_registry
    import parity63 as orig
    assert [v.__version__ for v in (orig.np,orig.scipy,orig.sklearn,orig.joblib,orig.threadpoolctl)]==orig.PINS
    inf=isolation()
    train,other,receipt=load_registry(Path(os.environ['OLD_DEV'])/'out/data',root=ROOT,with_provenance=True)
    assert receipt==inf['receipt'] and inf['val_intersections']==0
    assert len(train)==2584 and len(other)==150
    keys=set().union(*(orig.data_keys(x) for x in other))
    assert not keys & set().union(*(orig.data_keys(x) for x in train))
    with zipfile.ZipFile(os.environ['W61_ZIP']) as z:
        raw=z.read('spanver/ranker_weights.json')
    assert check(raw)==m['sources']['spanver/ranker_weights.json']
    baseline=json.loads(raw)
    assert receipt['training_data_sha256']==baseline['training']['training_data_sha256']
    fields=m['fields']
    assert fields==['pair_id','document_text','model_output','spans','source_dataset']
    rows=[]
    for example in train:
        row={name:example.get(name) for name in fields}
        row['spans']=[dict(start=s['start'],end=s['end']) for s in row['spans'] or []]
        rows.append(row)
    aug,desc=orig.functions().generate(rows)
    assert desc==read(W/'parity/pinned_archive.json')['augmented']
    assert len(aug)==6973 and not keys&set().union(*(orig.data_keys(x) for x in aug))
    assert desc['sha256']==baseline['training']['augmentation_sha256']
    del other,keys,train,aug
    dest=home/name
    dest.mkdir()
    data=json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    with (dest/'train.json').open('xb') as f:f.write(data)
    store(dest/'start.json',dict(utc=now(),script=sha(Path(__file__)),reg=REG,sha256=check(data),
         rows=len(rows),train=receipt['training_data_sha256'],synth=desc['sha256'],count=desc['pairs'],
         val_train_ancestor_overlap=0,held_access=False,added_fields=fields,val_in_guest=0,guessed_parameters=False))
    print('Prepared local archive TRAIN',len(rows),desc['pairs'],sha(dest/'start.json'),now(),flush=True)
if __name__=='__main__':prepare(sys.argv[1])
