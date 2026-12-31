"""Re-score the existing approved 61/63 open fold controls through tools.rule39.
A previous product ZIP is never called in place of per-fold retraining.
"""
from data64 import *
from common63 import test_set,slim,unpack,read,digest,unvec,scores,compute,total25
from tools.wave62.audit62 import LEVELS
from fractions import Fraction as F
import csv
T=Path(os.environ['KIT63'])/'tables'
PRE=Path(os.environ['WORK63'])
precheck=read(FOLDER/'registration.json')
def prior_table():
    name=T/'folds-wide.csv'
    assert sha(name)=='b042f893d21ab63e5e93a0fba028433c29b70aef598fcfda8fb7fc77bb363b19'
    with name.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==7384
    return {(r['method'],r['scheme'],r['part'],r['fold']):r for r in rows}
def cf(old,tag,s,part,fold,vector):
    row=old[(tag,s,part,str(fold))]
    for level,c in zip(LEVELS,unvec(vector),strict=True):
        for name,x in zip(('TP','FP','FN','TN'),c):
            v=row[level+'_'+name]
            assert (v=='' if x is None else int(v)==x),(tag,s,part,fold,level,name,x,v)
        for name,x in zip(('precision','recall','f1','fpr'),compute(c)):
            v=row[level+'_'+name]
            assert (v=='' if x is None else F(v)==x),(level,name,x,v)
    assert row['audit_outside']==str(vector[24])
def audit():
    assert sha(FOLDER/'plan.md')==precheck['base_plan']
    assert sha(FOLDER/'data64.py')==precheck['loader']
    g,_,_,splits,groups,receipt=source_train()
    assert receipt['schemes']==precheck['schemes']
    old=prior_table()
    out=FOLDER/'controls'
    sources={'ref61-raw':'raw','ref61-rule53':'p0_N','ref61-p5_N':'p5_N'}
    extra={'Q-18651':('Q','18651'),'AC-123':('AC','123'),'AE-10036':('AE','10036')}
    log=dict(utc=now(),source=sha(Path(__file__)),registration=sha(FOLDER/'registration.json'),protocol_version='1.0.0',splits=splits.keys() and receipt['schemes'],controls={},checked_blocks=0,inputs={})
    checkpoints={'Q','AC','AE'}
    def load(path):
        log['inputs'][path.relative_to(PRE).as_posix()]=sha(path)
        return unpack(path)
    coords={name:load(PRE/name/'coords.z') for name in checkpoints}
    for stage in checkpoints:
        assert read(PRE/stage/'results.json')['lock']==sha(PRE/stage/'lock.json')
    for s,fold in splits.items():
        ctl=load(PRE/'audit'/(s+'_control.z'))
        for part in ['C','T']:
            assigns=[(k-(part=='C'))%5 for k in fold]
            which=s+'.'+part
            runs={u:ctl[which][id] for u,id in sources.items()}
            for u,(j,id) in extra.items():runs[u]=coords[j][which][id]
            for tag,pred in runs.items():
                assert len(g)==len(pred)
                hit=slim(test_set(g,pred,assigns))
                for i,row in enumerate(hit['folds']):cf(old,tag,s,part,i,row)
                cf(old,tag,s,part,'micro',hit['total'])
                if tag in extra:
                    j,id=extra[tag]
                    published=read(PRE/j/'results.json')['metrics'][which][id]
                    assert published['coords']==hit['coords']==digest(pred)
                log['checked_blocks']+=6
                log['controls'].setdefault(tag,{})[which]=hit
                if part=='T':print(tag,which,*map(str,scores(unvec(hit['total']))),hit['passed_folds'],flush=True)
    base=read(PRE/'audit/baseline.json')
    assert base['sha256']==sha(Path(os.environ['W61_ZIP']))=='d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'
    hist={}
    for u,key in [('zip-0.2.3','compact'),('zip-0.2.3+rule53','rule53')]:
        m=base['val'][key]
        assert m['n_pairs']==150
        vector=total25(m)
        cf(old,u,'public','val','micro',vector)
        hist[u]=vector
    log.update(historical_val_counts=hist,actual_zip=base['sha256'],provenance=sha(PRE/'audit/baseline.json'))
    print('Historical val counters checked, no new val inference',len(hist),flush=True)
    print('Verified original fold blocks',log['checked_blocks'])
    assert log['checked_blocks']==144
    lock(out/'control.json',log)
if __name__=='__main__':audit()
