"""Signed aggregate ledger for the separate ordered experiment."""
import sys,hashlib,json,re
from pathlib import Path
B=Path(__file__).resolve().parent
assert B==Path('F:/Smarty_Chumkov_work/work/w66/report') and not (B/'__pycache__').exists()
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
LEDGER='ba39a5784edbf0adb910844d386d919ccdce361587e0fa9e63d6f8a17073b21b'
assert hashlib.sha256((B/'ledger66.py').read_bytes()).hexdigest()==LEDGER
sys.path.insert(0,str(B))
import ledger66 as l
assert Path(l.__file__)==B/'ledger66.py'
LOCK='520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d'
DRIVER='f028c42e85667f7989123db077f34f1c9e2b3154249e8da395900ef588c7fe7b'
W=l.A/'ordered'
def collect(selected,done):
    r=l.get(W/'before.json',LOCK)
    assert r['program']['program']==DRIVER and r['program']['n']==914
    l.stamped(l.A/'orderstudy66.py',DRIVER)
    grid=l.get(W/'menu.json',r['menu'])
    assert len(grid['positions'])==914
    d=l.get(W/'decision.json',selected)
    assert d['registration']==LOCK and d['program']==r['program'] and not d['T_used']
    comparison=d['assembly']
    assert comparison['choice']==d['fixed']['all']
    assert comparison['build']==(comparison['choice']>=2 and (all(comparison['improvement'].values()) or comparison['complete_on_C']))
    t=l.get(W/'complete.json',done)
    assert t['selection']==selected and t['pairs']==551 and t['groups']==533
    assert t['program']==r['program']and not any(t[x]for x in ('val','held','M7','M8'))
    source=l.get(W/'start-T.json',t['start']);assert source['selection']==selected and source['extra']==t['reference']
    study=l.get(W/'C.json',d['C'])
    summary=[];counts=[];targets=[];choices=[];weights=[];ci=[]
    for key,sig in d['weights'].items():
        obj=l.get(W/'weights'/(key+'.json'),sig)
        assert obj['parameters']==l.hash_bytes(l.encode(obj['weights'])) and obj['partition']['intersections']==0
        assert obj['selection']==LOCK and obj['start']==d['start']
        sizes=obj['partition']['sizes']
        assert sum(sizes)==551
        weights.append(dict(fold=key,A=sizes[0],C=sizes[1],T=sizes[2],trained=obj['info']['fitted'],
           excluded=obj['info']['excluded'],rank_examples=obj['info']['rank']['documents'],
           rank_candidates=obj['info']['rank']['candidates'],weights=obj['parameters'],receipt=sig,train=obj['partition']['A']))
    for part in l.ROLES:
        refdir=l.D/'counts'/part
        previous=l.get(refdir/'complete.json',d['control']if part=='C'else t['reference'])
        assert previous['part']==part and previous['freeze']==d['core']
        for s in l.SCHEMES:
            old=l.get(refdir/(s+'.json'),previous['scheme'][s])['reports']
            sig=d['C']if part=='C'else t['reports'][s]
            name='C.json'if part=='C'else s+'-T.json'
            block=study[s]if part=='C'else l.get(W/name,sig)
            assert block['standalone']>=551
            methods=block['reports']
            assert len(methods)==19 and len(block['parameters'])==17
            for label in ('rule53','rule53-vessel-2','fixed-statement'):assert old[label]==methods[label]
            margins={}
            for method,report in methods.items():
                ids=block['parameters'].get(method)
                if ids is not None:
                    assert len(ids)==5
                    if method.startswith('nested-'):assert ids==d['nested'][s][method[7:]]
                    if method.startswith('fixed-'):assert ids==[d['fixed'][method[6:]]]*5
                for k,row in l.expand(report):
                    v=row['total']
                    marker=l.margins(v)
                    assert margins.setdefault(k,marker)==marker
                    point=''if ids is None else (','.join(map(str,ids))if k=='sum'else ids[k])
                    info=dict(part=part,scheme=s,fold=k,method=method,choice=point,pairs=row['pairs'])
                    summary.append(dict(**info,**l.detail(v,row['pairs'],row),source='ordered/'+name,sha256=sig))
                    counts.extend(l.axes(v,info));targets.extend(l.targets(v,info))
                    if ids is not None and k!='sum':
                        j,guide,w,mode,th,h=grid['positions'][point]
                        choices.append(dict(**info,head='control'if j<0 else ['R','E','P','mix'][j],anchor=guide,b=w,
                                            mode=mode,threshold=th,variant=h,weights=d['weights'][s+str(k)]))
            if part=='T':
                for base in ('rule53','rule53-vessel-2','fixed-statement'):
                    label=s+'-'+base
                    path=W/'uncertainty'/(label+'.json')
                    entry=l.get(path,t['intervals'][label])
                    ci.extend(l.validate_interval(entry,s,methods,base,path.relative_to(l.A).as_posix()))
    assert len(summary)==456 and len(counts)==2736 and len(targets)==6384 and len(weights)==10 and len(ci)==1824
    return dict(folds=summary,counts=counts,targets=targets,weights=weights,choices=choices,bootstrap=ci),comparison
def main(tag,sig,complete):
    assert re.fullmatch('e[0-9]+',tag)
    place=l.Z/'ordered'/tag;assert not place.exists()
    reports,comparison=collect(sig,complete)
    index={stem+'.csv':dict(sha256=l.write(place/(stem+'.csv'),l.csvb(rows)),rows=len(rows))for stem,rows in reports.items()}
    receipt=dict(utc=l.now(),program=l.hash_bytes(Path(__file__).read_bytes()),ledger=LEDGER,registration=LOCK,
              selection=sig,study=complete,assembly=comparison,reports=index)
    print('Ordered ledger',l.write(place/'complete.json',l.encode(receipt)+b'\n'))
    for row in reports['folds']:
        if row['part']=='T'and row['fold']=='sum'and row['method']in ('fixed-all','nested-all','nested-direct','fixed-statement','nested-token11'):
            print(row['scheme'],row['method'],*[row[k]for k in ('coverage','iou','tokens','tokens_fpr','answers','answers_fpr','D','M')])
if __name__=='__main__':
    if sys.argv[1:]==['static']:
        x=l.get(W/'before.json',LOCK)
        assert x['program']['program']==DRIVER
        print('Registered',len(l.get(W/'menu.json',x['menu'])['positions']))
    else:main(*sys.argv[1:])
