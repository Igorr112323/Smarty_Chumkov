"""F-only lineage and training entrypoint for the rule53 study."""
import sys,os,hashlib,re,json,zlib,zipfile,datetime,io
from pathlib import Path
U=Path(__file__).resolve().parent
F=U.parents[1]
V=F/'work/w63'
W=F/'work/w64'
P=F/'work/repo'
O=F/'outputs/wave65'
OR=U/'original'
S60=Path(os.environ['W61_PREV'])
S61=Path(os.environ['W61_CODE'])
DATA=Path(os.environ['OLD_DEV'])/'out/data/train.jsonl'
ZIP=U/'baseline85.zip'
PLAN='c0241f4b6e5c70e94237b9ca7df17176a10b4d0ea91c811d8c605f8e0e81d8f3'
ORIGINAL='ec5c98703838db6eb2ae441f64a6aed208af921750481897cdd430a8c4c497f6'
SOURCE='d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'
LOCK='fa18c3be69b40023a4b23793b788be723612fcec83008f61d0377d090b081c8d'
assert U==Path('F:/Smarty_Chumkov_work/work/w65')==Path(os.environ['WORK65']) and __debug__
assert Path(os.environ['OUT65'])==O and Path(os.environ['TEMP']).drive=='F:' and sys.dont_write_bytecode
assert P==Path(os.environ['ROOT_PROJECT']) and W==Path(os.environ['WORK64']) and V==Path(os.environ['WORK63'])
def barrier(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)):
        t=os.fsdecode(args[0]).replace('\\','/').lower()
        if t.endswith(('.jsonl','.parquet')) and t!=DATA.as_posix().lower():raise RuntimeError('only approved train')
        if any(i in t for i in ('/splits.json','/semantic_acceptance.json','/held351','/test301','/extra/','/held/','protected_fingerprints','/open150/','/validation/','/m7/','old_open_150','/spanver-0.2.3.zip')):raise RuntimeError('not a training input')
        if (args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)) and not (t.startswith('f:/') or t in ('nul','nul:')):
            raise RuntimeError('outputs on F only')
    elif event in ('socket.connect','socket.getaddrinfo','socket.bind','os.system'):raise RuntimeError('offline')
sys.addaudithook(barrier)
from flow64 import source_train,sha,read,digest,jbytes,now,role,write_json,save_bytes
import numpy as np
from admission63 import admission,keys
from common62 import v7
from common63 import unpack
from collections import Counter
FOLDNAMES=[s+str(i) for s in ('v7','gkf') for i in range(5)]
RESOURCES=['boundary_config.json','decoder_config.json','model_head.json','multispan_config.json','precision_config.json',
 'ranker_weights.json','ranker_weights_v26.zlib','share_calibration.json','span_confidence.json','type_thresholds.json']
def once(path,obj):
    assert path.resolve()==path and U in path.parents
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write(jbytes(obj)+b'\n');f.flush();os.fsync(f.fileno())
    return sha(path)
def original():
    assert sha(OR/'proof.json')==ORIGINAL and sha(U/'plan.md')==PLAN
    assert sha(W/'qualification/release-lock.json')==LOCK
    r=read(OR/'proof.json')
    assert r['head']=='735172a0af234c1379d8635ccd96041cb58d3e12' and r['zip']==SOURCE
    assert not r['held_authorized'] and r['previous_release']==LOCK
    return r
def legacy(r):
    files={n[7:]:t for n,t in r['files'].items() if n.startswith('zip023/spanver/') and n.endswith('.py')}
    assert len(files)==74
    for n in ['spanver/'+z for z in RESOURCES]+['README.txt']:
        files[n]=r['files']['zip023/'+n]
    assert len(files)==85
    data={}
    for n,h in sorted(files.items()):
        p=OR/'zip023'/n
        assert p.resolve()==p and (OR/'zip023') in p.parents and sha(p)==h
        data[n]=p.read_bytes()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as out:
        for n,v in data.items():
            x=zipfile.ZipInfo(n,(2026,12,25,0,0,0));x.create_system=3;x.external_attr=0o100644<<16
            out.writestr(x,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    value=save_bytes(ZIP,buf.getvalue())
    with zipfile.ZipFile(ZIP) as z:
        assert z.testzip() is None and len(z.namelist())==85
        assert {n:z.read(n) for n in z.namelist()}==data
    return value,files
def pins(r):
    d={}
    for n,h in r['files'].items():
        if not n.startswith(('work/','resources/')):continue
        assert (F/n).resolve()==F/n and sha(F/n)==h==sha(OR/n),n
        d[n]=h
    extra={W/'controls/control.json':'a29c9487bbc730c8488cd71e46de24c7f1d0f3e64970a91cd5340f048bab4da3',
        V/'oldref/train.in.z':'4fbe6b67e2fd3e3c6101305961c6f84e45cc3cf1f6d5715acfd4893234ce8cd5',
        V/'oldref/v7.fits.json':'fc5766d32a6257ef89136c1a4ba6fe8d38d1fc483941a62ac578da28e08cf768',
        V/'oldref/gkf.fits.json':'bafdd686b4a39bdf18b2b00a9b1e588815d189ba19bd389976e5f72cf2f7d76c',
        V/'oldref/full.fits.json':'321c6e8fe16f01a58ce13634b48ab6272f6ba82eb4baf65f46c68dfaf946b62d',
        V/'audit/reference.json':'bff1996aa76d155ed7e997e903b58fa8305e0be45f0b40a55443c6896f9731d1',
        V/'audit/isolation.json':'d2768bcba4c6e1ea8e17606cc1329770dee97b3b8a291049732af38a0c56e7f5',
        S61/'proof.json':'4c1d1256710ec32058fd3b9902e105f2dc44882af1c12c55914e0b413fbd5456',
        V/'audit/v7_control.z':'0e27dcf4a143ca333a1d7fa4ce79ab05200faa3e33d605ab324736515b3fedaf',
        V/'audit/gkf_control.z':'23ee85c3d4e772041c161a5e64fb56069b1fe62812eab5619c7b386a073d8791',
        Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py':'10402e675043fe09ea52a62137c4ad51785ce4d2f44adbcd4b0448755934ff90'}
    for p in [U/'plan.md',U/'layout.md',Path(__file__).resolve(),W/'review/Session64.ps1',V/'code/lean63.py',
              V/'code/review63.py',P/'spanver/fresh_ranker.py',P/'spanver/measurement.py',P/'spanver/claims.py']:
        extra[p]=sha(p)
    for p,v in extra.items():
        assert sha(p)==v,p
        d[p.relative_to(F).as_posix()]=v
    return d
def registered():
    r=original()
    a=read(U/'registration.json')
    assert a['pins']==pins(r) and sha(ZIP)==a['zip85']
    assert a['original']==ORIGINAL and a['plan']==PLAN
    return a
def train_only():
    gold,none,train,folds,groups,meta=source_train()
    assert none==[] and meta['schemes']==read(W/'registration.json')['schemes']
    assert len(train)==2584 and len(gold)==551 and len(groups)==533
    assert sum(len(x['spans']) for x in gold)==213 and all(t['split']=='train' for t in train)
    assert meta['receipt']['training_data_sha256']['train.jsonl']=='9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a'
    return gold,train,folds,groups,meta
def selection(s,k,f,g,t):
    a,c,test=role(f[s],k) if s!='full' else (list(range(len(g))),[],[])
    pairs,source=admission(g,[],t,a,s,k)
    assert source['crossings']==0 and source['rejected_v19']==1218
    forbidden=set().union(*(keys(g[i]) for i in c+test))
    assert not forbidden.intersection(set().union(*(keys(row) for row in pairs)))
    return a,c,test,pairs,source
def setup():
    r=original();p=pins(r)
    h,files=legacy(r)
    g,t,f,groups,meta=train_only()
    doc=dict(version='65.1',utc=now(),plan=PLAN,previous=LOCK,original=ORIGINAL,pins=p,zip85=h,items=files,
        versions=meta['versions'],schemes=meta['schemes'],training=meta['receipt']['training_data_sha256']['train.jsonl'],
        groups=len(groups),train=len(t),core=len(g),gold=sum(len(i['spans']) for i in g),folds=FOLDNAMES,
        protocol_version='1.0.0',held_authorized=False,val=False,m7=False,external=False)
    print('Registered',once(U/'registration.json',doc),len(p),len(files),h,doc['versions'])
if __name__=='__main__':
    assert sys.argv[1:]==['setup'];setup()
