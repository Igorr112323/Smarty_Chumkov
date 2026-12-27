"""Decide once by the registered orders and pin artifacts before operational testing."""
from common63 import *
import slate63,validation63,order63,recount63
import compat63 as delivery63
from review63 import REVIEW
LOCKED=RUN/'frozen.json'
RANK=RUN/'rankings.json'
def stats(rows,folds,package,position,verified=True):
    rational=order63.order(rows)
    if verified:
        for k,value in rational.items():
            assert value==rank63([unvec(x) for x in rows],k)
    val=order63.order([rows[-1]])['S']
    if verified:assert val==rank63([unvec(rows[-1])],'S')
    tie=(folds,-package,-position)
    return {k:rank+tie for k,rank in dict(rational,val=val,
        iou=(rational['S'][3],)+rational['S'],val_iou=(val[3],)+val).items()}
def data(slate,receipt):
    assert receipt['slate']==sha(slate63.SLATE) and receipt['roster']==slate['roster']
    cohort=slate['candidates']
    assert receipt['n']==len(cohort) and receipt['calls']==150*len(cohort)
    details={}
    current={}
    full={}
    for position,it in enumerate(cohort):
        s=it['stage'];name=it['name'];n=str(it['index'])
        if s not in current:
            audit=read(REVIEW/'counts'/(s+'.json'))
            assert sha(RUN/s/'results.json')==audit['checksums']['results.json']
            current[s]=read(RUN/s/'results.json')['metrics']
            full[s]=read(REVIEW/'packages'/(s+'.json'))
        src=validation63.location(it)/'verified.json'
        assert sha(src)==receipt['receipts'][name]
        dev=read(src)
        assert dev['item']==digest(it) and dev['name']==name
        technical=full[s]['checks'][name]
        assert technical['tokens5'] and technical['equal']['coord']
        assert len(dev['features_max'])==6 and max(dev['features_max'])<1.e-9
        assert dev['one_call_per_request'] and dev['total']==list(total25(dev['metrics']))
        tt=[current[s][scheme+'.T'][n] for scheme in SCHEMES]
        rows=[entry['total'] for entry in tt]+[dev['total']]
        folds=sum(v['passed_folds'] for v in tt)
        keys=stats(rows,folds,it['bytes'],position)
        assert all(passes(unvec(v))==recount63.passes(v) for v in rows)
        details[name]=dict(position=position,scores=keys,zip_ok=it['zip_ok'],semantic=it['semantic'],rows=rows,
                 valid=all(recount63.passes(v) for v in rows),folds=folds,bytes=it['bytes'])
    return details
def ranking(items):
    def sort(metric,predicate=lambda x:True):
        return sorted((name for name,e in items.items() if predicate(e)),key=lambda n:items[n]['scores'][metric],reverse=True)
    lists={k:sort(k) for k in ('S','W','M','val','iou','val_iou')}
    lists['package']=sort('S',lambda x:x['zip_ok'])
    lists['facts']=sort('S',lambda x:x['semantic'])
    lists['plain']=sort('S',lambda x:not x['semantic'])
    lists['facts_zip']=sort('S',lambda x:x['zip_ok'] and x['semantic'])
    lists['plain_zip']=sort('S',lambda x:x['zip_ok'] and not x['semantic'])
    lists['filtered']=sort('S',lambda x:x['scores']['S'][6]>=-F(7,20) and x['scores']['S'][7]>=-F(3,10))
    return lists
def leading(slate,report):
    items=data(slate,report)
    ranks=ranking(items)
    winners={k:v[0] if v else None for k,v in ranks.items()}
    names={it['name']:it for it in slate['candidates']}
    score={name:dict(rec,scores={k:[str(u) for u in table] for k,table in rec['scores'].items()}) for name,rec in items.items()}
    out=lock(RANK,dict(utc=now(),ranks=ranks,items=score,winners=winners,open_pass_count=sum(int(x['valid']) for x in items.values()),
              selection=plan('selection'),slate=sha(slate63.SLATE),reports=sha(validation63.COMPLETE),code=sha(Path(__file__))))
    for k,v in winners.items():
        if v:assert sha(delivery63.archive(names[v]))==names[v]['sha256']
    item=names[winners['package']]
    assert item['zip_ok'] and item['bytes']<=600000
    final=lock(LOCKED,dict(utc=now(),code=sha(Path(__file__)),procedure=plan('selection'),protocol_version='1.0.0',
                definition='S over v7.T, gkf.T, val. CPU ZIP <=600000. All 5 features checked.',
                slate=sha(slate63.SLATE),complete=sha(validation63.COMPLETE),ranks=sha(RANK),labels=winners,
                primary=item['name'],item=item,open=score[item['name']],scope='open-only',authorization_for_final_test=False))
    return final
def read_final():
    x=read(LOCKED)
    assert x['ranks']==sha(RANK) and x['slate']==sha(slate63.SLATE) and x['complete']==sha(validation63.COMPLETE)
    assert x['code']==sha(Path(__file__)) and x['primary']==x['item']['name']
    assert sha(delivery63.archive(x['item']))==x['item']['sha256']
    assert read(RANK)['winners']['package']==x['primary']
    return x
def main():
    if LOCKED.exists():return read_final()
    slate=slate63.ensure()
    report=read(validation63.COMPLETE)
    record=leading(slate,report)
    print('frozen',record['utc'],record['primary'],sha(LOCKED))
    print('winners',record['labels'])
    print('three open sets',record['open']['rows'])
    return record
if __name__=='__main__':main()
