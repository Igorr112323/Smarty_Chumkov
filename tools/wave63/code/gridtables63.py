"""Create auditable fraction tables and verify every retained open fold, independent of fitting."""
import sys,os,json,hashlib,csv,io,math,itertools
from pathlib import Path
from fractions import Fraction as Fr
from collections import Counter
from exact63 import *
REFS={'raw':'ref61-raw','p0_N':'ref61-rule53','p5_N':'ref61-p5_N','D-P-25858':'D-P-25858'}
VAL={'compact':'zip-0.2.3','rule53':'zip-0.2.3+rule53','D-P-25858':'D-P-25858'}
def register(stats,identity,group,kind,scope,opt,aggregate,reference):
    s,role=scope.split('.')
    fold=aggregate['folds']
    vals=aggregate['total']
    assert len(fold)==5 and vals==add(fold)
    check_totals(vals,551)
    passed=sum(ok(x) for x in fold)
    assert passed==aggregate['passed_folds']
    for k,v in enumerate(fold+[vals]):
        index=opt[k] if type(opt)==list and k<5 else ('variable' if type(opt)==list else opt)
        if k<5:check_totals(v,(111 if (k+int(role=='C'))%5==0 else 110))
        row=dict(method=identity,family=group,policy=kind,scheme=s,part=role,fold='micro' if k==5 else str(k),
              option=index,pairs=sum(v[16:20]),passed_folds=passed if k==5 else None,reference=reference)
        key=(identity,scope,k)
        assert key not in stats
        stats[key]=[row,v]
def validation(stats,identity,stage,policy,opt,entry,reference):
    values=entry['total']
    check_totals(values,150)
    key=(identity,'val',5)
    assert key not in stats
    row=dict(method=identity,family=stage,policy=policy,scheme='public',part='val',fold='micro',option=opt,
             pairs=150,passed_folds=None,reference=reference)
    stats[key]=[row,values]
def base(stage,work):
    d=work/stage
    locked=read(d/'lock.json')
    t=read(d/'results.json')
    assert t['lock']==filehash(d/'lock.json')
    n,fetch=loadgrid(d/'grid.g63')
    assert n==locked['size']
    return locked,t['metrics'],fetch
def procedure(work,order,development=None,include_nested=True):
    stats={};choices={}
    previous='certificates/controls.json'
    legacy=read(work/previous)['metrics']
    for sc in ('v7.T','gkf.T','v7.C','gkf.C'):
        for k,label in REFS.items():
            register(stats,label,'reference','retrained',sc,'pinned',legacy[sc][k],previous)
    previous='certificates/open150_previous.json'
    for k,q in read(work/previous)['metrics'].items():
        validation(stats,VAL[k],'reference','historical','pinned',q,previous)
    for stage in order:
        locked,metrics,fetch=base(stage,work)
        reference=stage+'/results.json'
        for x in [*locked['frozen'],'nested']:
            kind='nested' if x=='nested' else '+'.join(k for k,j in locked['chosen'].items() if j==x) or 'diagnostic'
            identity=stage+'-'+str(x)
            if x!='nested':choices[identity]=dict(stage=stage,option=x,policy=kind)
            for scope in ('v7.T','gkf.T','v7.C','gkf.C'):
                s,role=scope.split('.')
                opt=locked['nested'][s] if x=='nested' else x
                out=metrics[scope][str(x)]
                if role=='C':
                    for k in range(5):
                        actual=fetch(s,k,opt[k] if x=='nested' else opt)
                        assert actual==out['folds'][k],(identity,scope,k)
                register(stats,identity,stage,kind,scope,opt,out,reference)
            if x!='nested' and development is not None:
                ref='validation/receipts/'+identity+'/verified.json'
                rec=read(work/ref)
                assert filehash(work/ref)==development['receipts'][identity]
                validation(stats,identity,stage,kind,x,rec,ref)
    if include_nested:
        source='certificates/nested.json'
        sequential=read(work/source)
        chosen=read(work/'certificates/nested_lock.json')
        assert sequential['lock']==filehash(work/'certificates/nested_lock.json')
        for s,scope in itertools.product(SCHEMES,['C','T']):
            candidates=[q['stage']+'-'+str(q['option']) for q in chosen['winners'][s]]
            key=s+'.'+scope
            for k,tag in enumerate(candidates):
                fam=tag.partition('-')[0]
                row,v=stats[fam+'-nested',key,k]
                assert row['option']==chosen['winners'][s][k]['option'] and v==sequential['metrics'][key]['folds'][k]
                options=[(family,stats[family+'-nested',s+'.C',k][1]) for family in order]
                winner=max(options,key=lambda z:ranks([z[1]])['S'])
                assert winner[0]==fam
            register(stats,'cross-family','all','nested',key,candidates,sequential['metrics'][key],source)
    return stats,choices
def models(stats,choices,slate,rankfile):
    rows=[];orderbook={};summaries={};leader={}
    for i,item in enumerate(slate['candidates']):
        name=item['name']
        meta=choices[name]
        assert (meta['stage'],meta['option'])==(item['stage'],item['index'])
        details=rankfile['items'][name]
        rows3=[stats[name,s,5][1] for s in ('v7.T','gkf.T','val')]
        assert details['rows']==rows3
        folds=sum(int(ok(stats[name,s,k][1])) for s in ('v7.T','gkf.T') for k in range(5))
        assert folds==details['folds']
        scores=ranks(rows3)
        val=ranks([rows3[-1]])['S']
        keys=dict(scores,val=val,iou=(scores['S'][3],)+scores['S'],val_iou=(val[3],)+val)
        final={k:v+(folds,-item['bytes'],-i) for k,v in keys.items()}
        assert {k:list(map(str,v)) for k,v in final.items()}==details['scores']
        orderbook[name]=final
        outcomes=[compare(v) for v in rows3]
        yes={k:all(q[k] for q in outcomes) for k in outcomes[0] if k.startswith('pass_')}
        assert yes['pass_D']==details['valid']
        vals=dict(method=name,**meta,position=i,bytes=item['bytes'],zip_ok=item['zip_ok'],semantic=item['semantic'],
              folds_D=folds,**yes,min_D=str(scores['S'][1]),min_M=str(scores['M'][2]),zip_sha256=item['sha256'],
              model_sha256=item['model_sha256'],config_sha256=item['config'],weights_sha256=item['raw_weights'],
              theta_sha256=item['theta'],precompiled=item['precompiled'],omitted='|'.join(item['omitted']))
        for label,v in zip(('v7','gkf','val'),rows3):
            parts=four(v)
            vals[label+'_D']=ok(v)
            for level,metric in [('coverage','f1'),('one','f1'),('iou','f1'),('tokens','f1'),('tokens','fpr'),
                                 ('answers','f1'),('answers','fpr'),('audit','fpr')]:
                vals[label+'_'+level+'_'+metric]=string(counts(parts[level])[metric])
        rows.append(vals)
        summaries[name]=vals
    for kind,prior in rankfile['ranks'].items():
        allowed=lambda v:True
        if kind=='package':allowed=lambda v:v['zip_ok']
        if kind in ('plain','facts','plain_zip','facts_zip'):
            allowed=lambda v:(not kind.endswith('_zip') or v['zip_ok']) and v['semantic']==kind.startswith('facts')
        if kind=='filtered':
            def allowed(v):
                metrics=[fractions(stats[v['method'],x,5][1]) for x in ('v7.T','gkf.T','val')]
                return all(q['tokens.fpr']<=Fr(7,20) and q['answers.fpr']<=Fr(3,10) for q in metrics)
        available=[k for k,q in summaries.items() if allowed(q)]
        strategy=kind if kind in ('S','M','W','val','iou','val_iou') else 'S'
        ordered=sorted(available,key=lambda k:orderbook[k][strategy],reverse=True)
        assert ordered==prior
        leader[kind]=ordered[0] if ordered else None
        for rank,model in enumerate(ordered):summaries[model]['rank_'+kind]=rank+1
        for model in summaries:summaries[model].setdefault('rank_'+kind,None)
    assert leader==rankfile['winners']
    return sorted(rows,key=lambda q:q['rank_S'])
def get_history(p):
    items=list(csv.DictReader(Path(p).read_text('utf-8-sig').splitlines()))
    assert len(items)==116
    seen=set()
    for r in items:
        key=(r['source'],r['model'],r['level'])
        assert key not in seen
        seen.add(key)
        t=[int(r[k]) if r[k]!='' else None for k in ('TP','FP','FN','TN')]
        for k,z in counts(t).items():
            assert ratio(z)==(Fr(r[k]) if r[k] else None),(r,k)
        if r['level']=='answers':assert sum(t)==351
    return items
def files(stats,rows,primary):
    broad=[];all_levels=[];comparison=[];pinned=[]
    labels={primary,'cross-family',primary.partition('-')[0]+'-nested',*REFS.values(),*VAL.values()}
    for key,(meta,v) in stats.items():
        lines=list(long(meta,v))
        all_levels.extend(lines)
        row=wide(meta,v)
        broad.append(row)
        if meta['method'] in labels and meta['part']!='C':
            comparison.append(row)
            if meta['method']==primary:pinned.extend(lines)
    return {'folds-wide.csv':broad,'metrics.csv':all_levels,'comparison.csv':comparison,
            'selected.csv':pinned,'models.csv':rows}
def preview(work):
    order=sorted(p.parent.name for p in work.glob('*/grid.g63'))
    assert len(order)==39
    stats,choices=procedure(work,order,None,False)
    assert len(choices)==253
    assert len(stats)==(253+39+4)*24+3
    n=0
    for k,(row,v) in stats.items():
        m=list(long(row,v));assert len(m)==6
        check=wide(row,v)
        n+=len(m)
    print('OPEN TABLES',len(stats),n,'selection indices verified on C, totals from integer sums',flush=True)
    h=get_history(Path(os.environ['BASE62'])/'evidence/history.csv')
    print('Historical counters',len(h),'confirmed without access to protected datasets',flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['preview']:preview(Path(os.environ['WORK63']))
    else:raise SystemExit('Choose preview')
